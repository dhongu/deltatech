# © 2025 Deltatech
# See README.rst file on addons root folder for license details

import ipaddress
import logging
import socket
from urllib.parse import urljoin, urlsplit, urlunsplit

from odoo import fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

try:
    import requests
    from lxml import html as lxml_html
    from requests.adapters import HTTPAdapter
except Exception:  # pragma: no cover - optional at runtime
    requests = None
    lxml_html = None
    HTTPAdapter = object  # keeps _PinnedIPAdapter importable; it is never used without requests

# extruct is optional; use it when available to parse JSON-LD/Microdata
try:  # pragma: no cover - optional at runtime
    import extruct
except Exception:  # pragma: no cover - optional at runtime
    extruct = None

MAX_REDIRECTS = 5

# Prefixes under which schema.org types may appear in JSON-LD / Microdata
SCHEMA_ORG_PREFIXES = (
    "https://schema.org/",
    "http://schema.org/",
    "https://www.schema.org/",
    "http://www.schema.org/",
    "schema:",
)


def _schema_org_type_name(value):
    """Return the local schema.org type name (``Product``) for a type value.

    Accepts the compact form (``Product``) and the schema.org full IRI
    (``https://schema.org/Product``, ``schema:Product``). Types from any other
    namespace return None, so they are never mistaken for schema.org types.
    """
    if not isinstance(value, str):
        return None
    value = value.strip()
    for prefix in SCHEMA_ORG_PREFIXES:
        if value.startswith(prefix):
            return value[len(prefix) :]
    if ":" in value or "/" in value:
        return None
    return value


def _is_schema_org_type(obj, wanted):
    """True when the node's @type (string or list) is the schema.org type ``wanted``."""
    if not isinstance(obj, dict):
        return False
    types = obj.get("@type") or obj.get("type")
    if not isinstance(types, list):
        types = [types]
    return any(_schema_org_type_name(t) == wanted for t in types)


class _PinnedIPAdapter(HTTPAdapter):
    """Connect to an already validated IP instead of resolving the host name again.

    The Host header, the TLS SNI and the certificate check keep the original host name,
    so a second DNS answer (DNS rebinding) can never redirect the connection.
    """

    def __init__(self, ip, hostname, **kw):
        self._ip, self._hostname = ip, hostname
        super().__init__(**kw)

    def send(self, request, **kwargs):
        # Overriding send() (not get_connection*) works on every requests version Odoo ships
        # (2.25 / 2.31 pin get_connection(), 2.32+ get_connection_with_tls_context()).
        split = urlsplit(request.url)
        default_port = 443 if split.scheme == "https" else 80
        port = split.port or default_port
        ip = f"[{self._ip}]" if ":" in self._ip else self._ip
        request.url = urlunsplit(split._replace(netloc=f"{ip}:{port}"))
        # Host header without credentials (user:pass@) and without the default port
        host = f"[{split.hostname}]" if ":" in split.hostname else split.hostname
        request.headers["Host"] = host if port == default_port else f"{host}:{port}"
        if split.scheme == "https":
            # TLS SNI and certificate check on the original host name, not on the IP
            self.poolmanager.connection_pool_kw["server_hostname"] = self._hostname
            self.poolmanager.connection_pool_kw["assert_hostname"] = self._hostname
        return super().send(request, **kwargs)


def _resolve_host_ips(host, port):
    """Return every IP address the host name resolves to."""
    infos = socket.getaddrinfo(host, port, proto=socket.IPPROTO_TCP)
    return {info[4][0] for info in infos}


def _check_public_url(env, url):
    """Reject URLs that would make the server reach a non-public address (SSRF).

    Only http/https URLs whose host resolves exclusively to global (public) IP
    addresses are accepted: loopback, private, link-local, multicast and reserved
    ranges are refused.
    """
    try:
        split = urlsplit(url or "")
        port = split.port or (443 if split.scheme == "https" else 80)
    except ValueError as e:
        raise UserError(env._("Invalid product URL: %s", url)) from e
    if split.scheme not in ("http", "https") or not split.hostname:
        raise UserError(env._("The product URL must be an http(s) address: %s", url))
    try:
        ipaddress.ip_address(split.hostname)
        ips = {split.hostname}  # literal IP address, no DNS lookup
    except ValueError:
        ips = None
    try:
        ips = ips or _resolve_host_ips(split.hostname, port)
    except (OSError, UnicodeError) as e:
        raise UserError(env._("Cannot resolve the host of the product URL: %s", split.hostname)) from e
    for ip in ips:
        addr = ipaddress.ip_address(ip.split("%")[0])
        if getattr(addr, "ipv4_mapped", None):
            addr = addr.ipv4_mapped
        if not addr.is_global or addr.is_multicast:
            raise UserError(
                env._(
                    "The product URL points to a non-public address (%(host)s -> %(ip)s).", host=split.hostname, ip=ip
                )
            )
    # prefer IPv4: servers without IPv6 connectivity would fail on dual-stack hosts
    return url, sorted(ips, key=lambda ip: (":" in ip, ip))[0]


class DeltatechCompetitorPrice(models.Model):
    _name = "deltatech.competitor.price"
    _description = "Competitor Price Tracking"
    _order = "competitor_name, id"

    product_tmpl_id = fields.Many2one(
        "product.template",
        string="Product",
        required=True,
        ondelete="cascade",
        index=True,
    )
    competitor_name = fields.Char(string="Competitor", required=True)
    product_url = fields.Char(string="Product URL")

    last_price = fields.Monetary(string="Last Price")
    currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        default=lambda self: self.env.company.currency_id.id,
    )
    last_fetch = fields.Datetime(string="Last Fetch")
    fetch_status = fields.Text(string="Fetch Status")

    auto_fetch = fields.Boolean(string="Auto Fetch", help="Include in scheduled fetch")

    def _extract_price_from_structured_data(self, html_text, base_url=None):
        """
        Use extruct to extract JSON-LD and Microdata and find a product price.
        Returns (price: float|None, currency: str|None)
        """
        if not extruct:
            return None, None
        try:
            data = extruct.extract(html_text, syntaxes=["json-ld", "microdata"], base_url=base_url or "")
        except Exception:
            return None, None

        def as_list(val):
            if val is None:
                return []
            return val if isinstance(val, list) else [val]

        # JSON-LD first (usually richest)
        for item in as_list(data.get("json-ld")):
            # Some pages provide graph
            graph = as_list(item.get("@graph")) if isinstance(item, dict) else []
            nodes = graph or as_list(item)
            for node in nodes:
                if not isinstance(node, dict):
                    continue
                if _is_schema_org_type(node, "Product"):
                    offers = as_list(node.get("offers"))
                    for offer in offers:
                        if not isinstance(offer, dict):
                            continue
                        # Offer or AggregateOffer
                        currency = offer.get("priceCurrency") or node.get("priceCurrency")
                        price = offer.get("price")
                        if price is None and _is_schema_org_type(offer, "AggregateOffer"):
                            price = offer.get("lowPrice") or offer.get("highPrice")
                        if price is not None:
                            try:
                                return float(str(price).replace(",", ".")), currency
                            except Exception:
                                continue
                    # Sometimes price embedded directly on product
                    if node.get("price"):
                        try:
                            return float(str(node.get("price")).replace(",", ".")), node.get("priceCurrency")
                        except Exception:
                            _logger.error("Error parsing price from JSON-LD")

        # Microdata fallback
        for item in as_list(data.get("microdata")):
            props = item.get("properties") if isinstance(item, dict) else None
            if not props:
                continue
            t = item.get("type")
            if isinstance(t, list):
                is_product = any("Product" in x for x in t)
            else:
                is_product = "Product" in (t or "")
            if not is_product:
                continue
            offers = as_list(props.get("offers"))
            for offer in offers:
                if isinstance(offer, dict):
                    oprops = offer.get("properties") or offer
                    currency = oprops.get("priceCurrency") or props.get("priceCurrency")
                    price = oprops.get("price") or oprops.get("lowPrice") or oprops.get("highPrice")
                    if price is not None:
                        try:
                            return float(str(price).replace(",", ".")), currency
                        except Exception:
                            continue
            # Direct price on product
            price = props.get("price")
            if price is not None:
                try:
                    return float(str(price).replace(",", ".")), props.get("priceCurrency")
                except Exception:
                    _logger.error("Error parsing price from Microdata")

        return None, None

    def _first_xpath_value(self, tree, expr):
        for val in tree.xpath(expr):
            txt = (val if isinstance(val, str) else str(val)).strip()
            if txt:
                return txt
        return None

    def _extract_price_from_tree(self, tree):
        """Heuristic HTML parsing.

        Returns (price: float|None, currency: str|None). The currency is taken only from
        metadata that belongs to the same source as the amount (Open Graph product meta,
        schema.org itemprop); the generic class-based heuristic returns no currency.
        """
        # Try common selectors, as (value, currency) pairs
        candidates = []
        # 1) meta price (Open Graph product / og price)
        meta_price = tree.xpath(
            "//meta[@property='product:price:amount']/@content | //meta[@property='og:price:amount']/@content"
        )
        if meta_price:
            meta_currency = self._first_xpath_value(
                tree,
                "//meta[@property='product:price:currency']/@content | //meta[@property='og:price:currency']/@content",
            )
            candidates.extend((val, meta_currency) for val in meta_price)
        # 2) itemprop price
        itemprop_price = tree.xpath("//*[@itemprop='price']/@content | //*[@itemprop='price']/text()")
        if itemprop_price:
            itemprop_currency = self._first_xpath_value(
                tree, "//*[@itemprop='priceCurrency']/@content | //*[@itemprop='priceCurrency']/text()"
            )
            candidates.extend((val, itemprop_currency) for val in itemprop_price)
        # 3) elements with class containing price
        class_price = tree.xpath(
            "//*[contains(translate(@class, 'PRICE', 'price'), 'price')]/@data-price | //*[contains(translate(@class, 'PRICE', 'price'), 'price')]/text()"
        )
        if class_price:
            candidates.extend((val, None) for val in class_price)
        # Clean and parse numbers
        for val, currency in candidates:
            if not val:
                continue
            txt = (val if isinstance(val, str) else str(val)).strip()
            # Remove currency symbols and normalize whitespace
            cleaned = (
                txt.replace("\xa0", " ")
                .replace("RON", "")
                .replace("Lei", "")
                .replace("lei", "")
                .replace("€", "")
                .replace("EUR", "")
                .replace("$", "")
                .strip()
            )
            # Keep only digits and separators to simplify parsing
            keep = "".join(ch for ch in cleaned if ch.isdigit() or ch in ",.")
            # Normalize thousands/decimal separators for common European/US styles
            if "," in keep and "." in keep:
                # If both present, decide which is decimal by the rightmost separator
                last_comma = keep.rfind(",")
                last_dot = keep.rfind(".")
                if last_comma > last_dot:
                    # comma is decimal, dots are thousands → remove dots, turn comma to dot
                    keep = keep.replace(".", "").replace(",", ".")
                else:
                    # dot is decimal, commas are thousands → remove commas
                    keep = keep.replace(",", "")
            elif "," in keep and "." not in keep:
                # Only comma present, treat as decimal
                keep = keep.replace(",", ".")
            # else: only dot present or only digits
            try:
                return float(keep), currency
            except Exception:
                continue
        return None, None

    def _get_public_url(self, url, headers):
        """GET a public URL; redirects are followed manually so each hop is validated
        and the connection is pinned to the validated IP (no DNS rebinding)."""
        for _hop in range(MAX_REDIRECTS + 1):
            url, ip = _check_public_url(self.env, url)
            hostname = urlsplit(url).hostname
            adapter = _PinnedIPAdapter(ip, hostname)
            with requests.Session() as session:
                session.trust_env = False  # environment proxies would bypass the pinned IP
                session.mount("http://", adapter)
                session.mount("https://", adapter)
                resp = session.get(url, headers=headers, timeout=15, allow_redirects=False)
            if not getattr(resp, "is_redirect", False):
                return resp
            url = urljoin(url, resp.headers.get("location") or "")
        raise UserError(self.env._("Too many redirects while fetching %s", self.product_url))

    def _do_fetch(self):
        self.ensure_one()
        if not self.product_url:
            raise UserError(self.env._("No product URL on competitor line."))
        if requests is None or lxml_html is None:
            msg = "Missing requests/lxml libraries; cannot fetch."
            self.write(
                {
                    "fetch_status": msg,
                    "last_fetch": fields.Datetime.now(),
                }
            )
            return False
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
            }
            resp = self._get_public_url(self.product_url, headers)
            resp.raise_for_status()

            # First, try structured data (JSON-LD / Microdata) if extruct is available
            price = None
            currency_code = None
            try:
                price, currency_code = self._extract_price_from_structured_data(resp.text, base_url=self.product_url)
            except Exception:
                # Do not fail the fetch because of structured parsing
                price, currency_code = None, None

            # Fallback: parse HTML heuristically
            if price is None and lxml_html is not None:
                tree = lxml_html.fromstring(resp.content)
                price, currency_code = self._extract_price_from_tree(tree)

            if price is None:
                status = self.env._("Price not found on page")
                self.write(
                    {
                        "fetch_status": status,
                        "last_fetch": fields.Datetime.now(),
                    }
                )
                return False

            vals = {
                "last_price": price,
                "last_fetch": fields.Datetime.now(),
                "fetch_status": self.env._("OK"),
            }
            if currency_code:
                # the page states its currency: never label the amount with another one
                currency_code = str(currency_code).strip().upper()
                currency = (
                    self.env["res.currency"]
                    .with_context(active_test=False)
                    .search([("name", "=", currency_code)], limit=1)
                )
                if not currency:
                    self.write(
                        {
                            "fetch_status": self.env._("Unknown currency on page: %s", currency_code),
                            "last_fetch": fields.Datetime.now(),
                        }
                    )
                    return False
                vals["currency_id"] = currency.id
            self.write(vals)
            return True
        except Exception as e:
            if isinstance(e, UserError):
                # rejected URL (non-public address, bad scheme, redirect loop): no traceback
                _logger.warning("Competitor price not fetched: %s", e)
            else:
                _logger.exception("Error fetching competitor price")
            self.write(
                {
                    "fetch_status": str(e),
                    "last_fetch": fields.Datetime.now(),
                }
            )
            return False

    def action_fetch_price(self):
        """
        Fetch prices for each record and return True only if all fetches succeeded.
        """
        results = []
        for rec in self:
            results.append(rec._do_fetch())
        return all(results)


class ProductTemplate(models.Model):
    _inherit = "product.template"

    competitor_price_ids = fields.One2many(
        "deltatech.competitor.price",
        "product_tmpl_id",
        string="Competitor Prices",
    )

    def action_fetch_competitor_prices(self):
        for tmpl in self:
            tmpl.competitor_price_ids.action_fetch_price()
        return True
