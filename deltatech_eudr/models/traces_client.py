# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
"""Minimal SOAP client for the EUDR information system (TRACES), V4 verification service.

Built on ``requests`` to avoid an external SOAP dependency. Authentication: WS-Security
UsernameToken with PasswordDigest = Base64(SHA-1(nonce + created + authentication key)).
"""

import base64
import hashlib
import os
from datetime import datetime, timedelta, timezone
from xml.etree import ElementTree

import requests

ENDPOINTS = {
    "acceptance": "https://acceptance.eudr.webcloud.ec.europa.eu/tracesnt/ws/EUDRVerifyDeclarationServiceV4",
    "production": "https://eudr.webcloud.ec.europa.eu/tracesnt/ws/EUDRVerifyDeclarationServiceV4",
}
NS_SOAP = "http://schemas.xmlsoap.org/soap/envelope/"
NS_VERIFY = "http://ec.europa.eu/tracesnt/certificate/eudr/verification/v4"
TIMEOUT = 30

ENVELOPE = """<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/"
 xmlns:verify="http://ec.europa.eu/tracesnt/certificate/eudr/verification/v4"
 xmlns:base="http://ec.europa.eu/sanco/tracesnt/base/v4">
 <soapenv:Header>
  <wsse:Security xmlns:wsse="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-secext-1.0.xsd"
   xmlns:wsu="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-wssecurity-utility-1.0.xsd">
   <wsu:Timestamp wsu:Id="TS-1">
    <wsu:Created>{created}</wsu:Created>
    <wsu:Expires>{expires}</wsu:Expires>
   </wsu:Timestamp>
   <wsse:UsernameToken wsu:Id="UT-1">
    <wsse:Username>{username}</wsse:Username>
    <wsse:Password Type="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-username-token-profile-1.0#PasswordDigest">{digest}</wsse:Password>
    <wsse:Nonce EncodingType="http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-soap-message-security-1.0#Base64Binary">{nonce}</wsse:Nonce>
    <wsu:Created>{created}</wsu:Created>
   </wsse:UsernameToken>
  </wsse:Security>
  <base:WebServiceClientId>{client_id}</base:WebServiceClientId>
 </soapenv:Header>
 <soapenv:Body>
  <verify:VerifyDeclarationRequest>
   <verify:referenceNumber>{reference}</verify:referenceNumber>
   <verify:verificationNumber>{verification}</verify:verificationNumber>
  </verify:VerifyDeclarationRequest>
 </soapenv:Body>
</soapenv:Envelope>"""


class TracesError(Exception):
    pass


def _xml_escape(value):
    return (value or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


class TracesClient:
    def __init__(self, environment, username, auth_key, client_id):
        self.url = ENDPOINTS.get(environment or "acceptance", ENDPOINTS["acceptance"])
        self.username = username
        self.auth_key = auth_key
        # shown in the "Web Services Access" section of the TRACES profile
        self.client_id = client_id

    def _envelope(self, reference, verification, now=None, nonce=None):
        now = now or datetime.now(timezone.utc)
        nonce = nonce or os.urandom(16)
        created = now.strftime("%Y-%m-%dT%H:%M:%S.") + f"{now.microsecond // 1000:03d}Z"
        expires_at = now + timedelta(minutes=1)
        expires = expires_at.strftime("%Y-%m-%dT%H:%M:%S.") + f"{expires_at.microsecond // 1000:03d}Z"
        digest = base64.b64encode(hashlib.sha1(nonce + created.encode() + self.auth_key.encode()).digest())
        return ENVELOPE.format(
            created=created,
            expires=expires,
            username=_xml_escape(self.username),
            digest=digest.decode(),
            nonce=base64.b64encode(nonce).decode(),
            client_id=_xml_escape(self.client_id),
            reference=_xml_escape(reference),
            verification=_xml_escape(verification),
        )

    @staticmethod
    def parse_response(content):
        try:
            root = ElementTree.fromstring(content)
        except ElementTree.ParseError as e:
            raise TracesError(f"unreadable answer ({e})") from e
        fault = root.find(f".//{{{NS_SOAP}}}Fault")
        if fault is not None:
            message = fault.findtext("faultstring") or fault.findtext(f"{{{NS_SOAP}}}faultstring") or "SOAP fault"
            raise TracesError(message.strip())
        result = root.findtext(f".//{{{NS_VERIFY}}}result")
        if not result:
            raise TracesError("the answer contains no verification result")
        return {
            "result": result.strip(),
            "status": (root.findtext(f".//{{{NS_VERIFY}}}status") or "").strip(),
            "date": (root.findtext(f".//{{{NS_VERIFY}}}dateTime") or "").strip(),
        }

    def verify_declaration(self, reference, verification):
        body = self._envelope(reference, verification)
        try:
            response = requests.post(
                self.url,
                data=body.encode(),
                headers={"Content-Type": "text/xml; charset=utf-8", "SOAPAction": ""},
                timeout=TIMEOUT,
            )
        except requests.RequestException as e:
            raise TracesError(f"connection failed ({e})") from e
        if response.status_code in (401, 403):
            raise TracesError(f"authentication refused (HTTP {response.status_code}); check username and key")
        return self.parse_response(response.content)
