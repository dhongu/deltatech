import logging

from odoo.http import request, route

from odoo.addons.auth_signup.controllers.main import AuthSignupHome

_logger = logging.getLogger(__name__)

EXPIRED_SESSION_KEY = "deltatech_password_expired"


class PasswordPolicyHome(AuthSignupHome):
    @route()
    def web_login(self, *args, **kw):
        response = super().web_login(*args, **kw)
        if request.httprequest.method != "POST" or not request.params.get("login_success"):
            return response
        uid = request.session.uid or request.session.get("pre_uid")
        if not uid:
            return response
        user = request.env["res.users"].sudo().browse(uid)
        if not user.password_expired:
            request.session.pop(EXPIRED_SESSION_KEY, None)
            return response
        _logger.info("Password expired for login %s, redirected to reset password", user.login)
        url = user._password_expire_redirect_url()
        request.session.logout(keep_db=True)
        request.session[EXPIRED_SESSION_KEY] = True
        return request.redirect(url)

    @route()
    def web_auth_reset_password(self, *args, **kw):
        response = super().web_auth_reset_password(*args, **kw)
        qcontext = getattr(response, "qcontext", None)
        if qcontext is not None and request.session.get(EXPIRED_SESSION_KEY):
            if qcontext.get("message"):
                # the new password is set
                request.session.pop(EXPIRED_SESSION_KEY, None)
            else:
                qcontext["password_expired"] = True
        return response
