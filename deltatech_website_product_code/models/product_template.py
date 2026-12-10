# ©  2015-2023 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

import re

from odoo import api, models
from odoo.fields import Domain
from odoo.tools.sql import escape_like_value

_CODE_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9\-_./]{2,}$")


def _looks_like_code(term):
    return bool(_CODE_RE.match(term)) and any(ch.isdigit() for ch in term)


class ProductTemplate(models.Model):
    _inherit = "product.template"

    @api.model
    def _search_build_domain(self, domain_list, search, fields, extra=None):
        # Drop search terms shorter than the configured minimum length, but only
        # when at least one usable term remains. Short terms (1-2 chars) cannot
        # use the GIN trigram indexes (pg_trgm needs >= 3 chars), so they force
        # sequential scans on product.product / product.alternative while adding
        # almost no selectivity. If every term is short, the search is kept
        # intact to preserve correctness over speed.
        if search:
            min_len = self.env["ir.config_parameter"].sudo().get_int("website_search.min_term_length", 3)
            terms = search.split()
            long_terms = [term for term in terms if len(term) >= min_len]
            if long_terms and len(long_terms) != len(terms):
                search = " ".join(long_terms)
        return super()._search_build_domain(domain_list, search, fields, extra=extra)

    @api.model
    def _search_fetch(self, search_detail, search, offset, limit, order):
        # Codes may contain spaces (OEM part numbers such as "352 030 15 97").
        # The default search splits the term on spaces and matches each piece
        # separately, so searching for one such code returns every product
        # containing "352" or "030" or "15" or "97" - pages of noise with the
        # wanted product buried in the middle. When exact-phrase search is on,
        # the whole term is matched as one string first, and the per-term search
        # is only used as a fallback.
        # Only terms carrying a digit are treated this way. A term made of words
        # alone is somebody describing a product, not quoting a code: matching
        # "Lant CLAAS" as one string would drop "Lant combina agricola CLAAS",
        # while the shopper means every word, in any position. Codes contain
        # digits, which is also what _looks_like_code() requires.
        phrase = " ".join((search or "").split())
        exact_phrase = " " in phrase and any(ch.isdigit() for ch in phrase) and self._exact_phrase_search_enabled()
        if exact_phrase:
            results, count = self._search_fetch_exact_phrase(search_detail, phrase, offset, limit, order)
            if count:
                # website_sale 20.0 passes the term to _search_render_results this way
                return results.with_context(search_term=search), count
        # When someone pastes a list of product codes into the shop search box,
        # the default domain ORs every term against every search field in one
        # WHERE clause. Some fields are plain columns (trigram-indexable) and
        # some are relational (product_variant_ids.*, alternative_ids.*, resolved
        # via subqueries); PostgreSQL can't build one combined bitmap plan across
        # a mix of column and subquery conditions joined by OR, so with
        # ORDER BY website_sequence LIMIT N it falls back to scanning the table
        # in that order and evaluating the whole filter per row - measured at
        # ~10s for 14 pasted codes against ~123k products (EXPLAIN ANALYZE).
        # Searching one field at a time instead (still ORing all terms within
        # each field) lets every branch use its own index; ~500x faster on the
        # same data, same results (still ORed/deduped across all fields).
        # In exact-phrase mode the terms must additionally look like standalone
        # codes rather than the groups of one spaced code. A code such as
        # "999 888 777 666" would otherwise match every product containing any
        # of its four groups - measured at 472 results on a 10k-product
        # catalogue, where the per-term AND fallback returns none.
        terms = [t for t in (search or "").split(" ") if t.strip()]
        min_terms = self._multi_code_min_terms()
        code_test = self._looks_like_standalone_code if exact_phrase else _looks_like_code
        if (
            min_terms
            and len(terms) >= min_terms
            and not search_detail.get("search_extra")
            and all(code_test(t) for t in terms)
        ):
            results, count = self._search_fetch_multi_code(search_detail, terms, offset, limit, order)
            return results.with_context(search_term=search), count
        if exact_phrase:
            # Since 20.0 a search of more than two terms tolerates missing ones (website mixin,
            # _search_get_matching_threshold), so the fallback of a spaced code would again list
            # every product holding most of its groups. The fallback keeps requiring every term.
            strict = self.with_context(website_search_all_terms=True)
            return super(ProductTemplate, strict)._search_fetch(search_detail, search, offset, limit, order)
        return super()._search_fetch(search_detail, search, offset, limit, order)

    @api.model
    def _search_get_matching_threshold(self, number_of_terms):
        if self.env.context.get("website_search_all_terms"):
            return number_of_terms
        return super()._search_get_matching_threshold(number_of_terms)

    def _exact_phrase_search_enabled(self):
        return self.env["ir.config_parameter"].sudo().get_bool("website_search.exact_phrase")

    def _search_fetch_exact_phrase(self, search_detail, phrase, offset, limit, order):
        """Search the whole term as a single string, in any of the search fields."""
        model = self.sudo() if search_detail.get("requires_sudo") else self

        subdomains = [
            Domain(field_name, "ilike", escape_like_value(phrase)) for field_name in search_detail["search_fields"]
        ]
        extra = search_detail.get("search_extra")
        if extra:
            subdomains.append(extra(self.env, phrase))
        domain = Domain.AND(search_detail["base_domain"]) & Domain.OR(subdomains)

        results = model.search(domain, offset=offset, limit=limit, order=search_detail.get("order", order))
        count = model.search_count(domain) if limit and limit == len(results) else len(results)
        return results, count

    def _looks_like_standalone_code(self, term):
        # Tells a pasted list of whole codes apart from the groups of a single
        # code written with spaces. OEM part numbers are split into short
        # groups ("366 200 05 01", "0798 318 0" - one to four characters each),
        # while a code that stands on its own is longer. Measured over the
        # ~6 800 spaced codes of an agricultural-parts catalogue: no single code
        # reached four groups of five characters or more, whereas the rows
        # holding several codes on one line consistently did.
        min_length = self._standalone_code_min_length()
        return _looks_like_code(term) and (not min_length or len(term) >= min_length)

    def _standalone_code_min_length(self):
        param = self.env["ir.config_parameter"].sudo().get_str("website_search.standalone_code_min_length", "5")
        try:
            return int(param)
        except (ValueError, TypeError):
            return 0

    def _multi_code_min_terms(self):
        # False/0/empty/anything non-numeric disables the fast path, falling
        # back to the legacy behavior - int("False") would otherwise raise.
        param = self.env["ir.config_parameter"].sudo().get_str("website_search.multi_code_min_terms", "4")
        try:
            return int(param)
        except (ValueError, TypeError):
            return 0

    def _search_fetch_multi_code(self, search_detail, terms, offset, limit, order):
        base_domain = Domain.AND(search_detail["base_domain"])
        model = self.sudo() if search_detail.get("requires_sudo") else self
        # Each field is searched in its own subquery, so that every branch keeps its own index, and
        # the branches are combined in the database. No branch is capped: the website order, the
        # offset, the page limit and the count all apply to the complete set of matching products.
        branches = []
        for field_name in search_detail["search_fields"]:
            term_domain = Domain.OR([Domain(field_name, "ilike", escape_like_value(term)) for term in terms])
            branches.append(Domain("id", "in", model._search(base_domain & term_domain)))

        final_domain = Domain.OR(branches)
        results = model.search(final_domain, offset=offset, limit=limit, order=search_detail.get("order", order))
        if (limit and len(results) == limit) or (offset and not results):
            count = model.search_count(final_domain)
        else:
            # The page is the last one: everything before it plus what it holds
            count = (offset or 0) + len(results)
        return results, count

    def _search_render_results(self, fetch_fields, mapping, icon, limit):
        fetch_fields += ["default_code", "display_name"]

        results_data = super()._search_render_results(fetch_fields, mapping, icon, limit)

        for _product, data in zip(self, results_data, strict=False):
            if data.get("default_code"):
                data["name"] = "[{}] {}".format(data["default_code"], data["name"])

        return results_data
