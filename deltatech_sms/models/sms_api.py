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
                # an error for one recipient must not lose the results of those already sent,
                # otherwise the whole batch fails and a retry sends duplicates
                try:
                    response = account.sudo().send_sms(number["number"], message["content"])
                    if response["status"] != 200:
                        res_value["state"] = "server_error"
                        reason = response.get("message")
                        if isinstance(reason, bytes):
                            reason = reason.decode("utf-8", errors="replace")
                        res_value["failure_reason"] = str(reason) if reason else ""
                except Exception as e:
                    # no exception text or traceback: they may contain the request URL and the secret
                    _logger.warning("SMS %s: sending failed (%s)", number["uuid"], type(e).__name__)
                    res_value["state"] = "server_error"
                    res_value["failure_reason"] = type(e).__name__
                res += [res_value]
        return res
