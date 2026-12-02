# ©  2008-2021 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
#              Dan Stoica
# See README.rst file on addons root folder for license details

import logging

from odoo.addons.sms.tools.sms_api import SmsApi as BaseSmsApi

_logger = logging.getLogger(__name__)

SEND_ENDPOINT = "/api/sms/3/send"


class SmsApi(BaseSmsApi):
    def _contact_iap(self, local_endpoint, params, timeout=15):
        if local_endpoint != SEND_ENDPOINT or "messages" not in params:
            # account create/verify/update_sender etc.: standard behaviour
            return super()._contact_iap(local_endpoint, params, timeout=timeout)
        account = self.env["iap.account"].get("sms")
        res = []
        for message in params["messages"]:
            for number in message["numbers"]:
                res_value = {"state": "success", "uuid": number["uuid"]}
                response = account.sudo().send_sms(number["number"], message["content"])
                if response["status"] != 200:
                    res_value["state"] = "server_error"
                    message = response.get("message")
                    if isinstance(message, bytes):
                        message = message.decode("utf-8", errors="replace")
                    res_value["failure_reason"] = str(message) if message else ""
                res += [res_value]
        return res
