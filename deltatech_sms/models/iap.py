# ©  2008-2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

import logging
from urllib.parse import urlsplit

import requests
from requests import RequestException
from unidecode import unidecode

from odoo import fields, models

_logger = logging.getLogger(__name__)

SMS_4PAY_URL = "https://sms.4pay.ro/smscust/api.send_sms"
SMS_WAPI_URL = "https://smswapi.com/api/send/sms"


class IapAccount(models.Model):
    _inherit = "iap.account"

    # endpoint = fields.Char()

    sms_provider = fields.Selection(
        [("4pay", "SMS 4Pay"), ("wapi", "SMS Wapi")], string="SMS Provider", required=True, default="4pay"
    )
    sms_secret = fields.Char(string="SMS Secret", groups="base.group_system")
    sms_gateway = fields.Char(string="SMS Gateway")

    def send_sms(self, phone_number, message):
        """Send SMS using IAP"""
        response = {}
        message = unidecode(message)  # Remove accents
        try:
            if self.sms_provider == "4pay":
                response = self._send_sms_4pay(phone_number, message)
            if self.sms_provider == "wapi":
                response = self._send_sms_wapi(phone_number, message)
        except RequestException as e:
            response = self._sms_connection_error(e)
        return response

    def _sms_connection_error(self, error):
        """Error result for a failed request to the provider.

        The text of a ``requests`` exception contains the full URL, which for 4Pay
        includes the password: only the error type and the host are logged.
        """
        url = SMS_4PAY_URL if self.sms_provider == "4pay" else SMS_WAPI_URL
        error_type = type(error).__name__
        host = urlsplit(url).hostname
        _logger.warning("SMS: connection to %s failed (%s)", host, error_type)
        message = self.env._("Connection to the SMS provider %(host)s failed (%(error)s)", host=host, error=error_type)
        return {"status": 500, "message": message, "data": False}

    def _send_sms_4pay(self, phone_number, message):
        params = {
            "servID": self.sms_gateway,
            "msg_dst": phone_number,
            "msg_text": message,
            "API": "",
            # only administrators can read the secret, but any user may send an SMS
            "password": self.sudo().sms_secret,
            "external_messageID": 1,
        }
        result = requests.get(SMS_4PAY_URL, params=params, timeout=60)
        response = result.content.decode("utf-8")

        if "OK" not in response:
            _logger.error(f"SMS: {response}")
            res = {"status": 500, "message": response, "data": False}
        else:
            res = {"status": 200, "message": "Message has been queued for sending!", "data": False}

        return res

    def _send_sms_wapi(self, phone_number, message):
        # Define the payload
        data = {
            # only administrators can read the secret, but any user may send an SMS
            "secret": self.sudo().sms_secret,
            "mode": "devices",
            "phone": phone_number,
            "message": message,
            "device": self.sms_gateway,
            "sim": 1,
        }

        # Make the POST request
        response = requests.post(SMS_WAPI_URL, data=data, timeout=60)

        if response.status_code == 200:
            try:
                res = response.json()
            except ValueError:
                res = {"status": 500, "message": response.content, "data": False}
        else:
            res = {"status": 500, "message": response.content, "data": False}
        _logger.info(f"SMS: {res}")

        return res
