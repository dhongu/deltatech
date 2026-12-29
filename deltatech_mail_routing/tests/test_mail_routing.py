# © 2026 Terrabit
# See README.rst file on addons root folder for license details

import base64

from odoo import Command
from odoo.exceptions import AccessError, UserError
from odoo.tests import Form, tagged, users
from odoo.tools import mute_logger

from odoo.addons.mail.tests.common import MailCommon, mail_new_test_user

EMAIL = """From: "Ana Client" <ana@client.example.com>
To: {to}
Subject: {subject}
Message-Id: {message_id}
Date: Tue, 29 Dec 2026 10:00:00 +0200
{headers}MIME-Version: 1.0
Content-Type: multipart/mixed; boundary="sep"

--sep
Content-Type: text/html; charset=utf-8

<p>Bună ziua</p>
--sep
Content-Type: text/plain; name="oferta.txt"
Content-Disposition: attachment; filename="oferta.txt"

continut
--sep--
"""


@tagged("post_install", "-at_install")
class TestMailRouting(MailCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.router = mail_new_test_user(
            cls.env,
            login="router",
            groups="base.group_user,base.group_partner_manager,deltatech_mail_routing.group_mail_routing_user",
            company_id=cls.company_admin.id,
        )
        cls.partner = cls.env["res.partner"].create({"name": "Ana Client", "email": "ana@client.example.com"})
        cls.other = cls.env["res.partner"].create({"name": "Other Client"})
        cls.catchall = f"{cls.alias_catchall}@{cls.alias_domain}"
        cls.unknown = f"nobody@{cls.alias_domain}"

    def _receive(self, to=None, message_id="<m1@client.example.com>", headers="", model=None, subject="Cerere"):
        source = EMAIL.format(to=to or self.unknown, message_id=message_id, headers=headers, subject=subject)
        with self.mock_mail_gateway(), mute_logger("odoo.addons.mail.models.mail_thread"):
            return self.env["mail.thread"].message_process(model, source.encode())

    def _unassigned(self):
        return self.env["mail.unassigned"].search([("message_id", "like", "client.example.com")])

    def _assign(self, mail, **values):
        wizard = self.env["mail.unassigned.assign"].create({"unassigned_ids": [Command.set(mail.ids)], **values})
        with self.mock_mail_gateway():
            return wizard.action_assign()

    def _set(self, name, value):
        self.env["ir.config_parameter"].sudo().set_param(f"deltatech_mail_routing.{name}", value)

    # Incoming emails

    def test_no_route_is_kept(self):
        self.assertFalse(self._receive())
        mail = self._unassigned()
        self.assertRecordValues(
            mail,
            [
                {
                    "subject": "Cerere",
                    "reason": "no_route",
                    "state": "new",
                    "partner_id": self.partner.id,
                    "email_to": self.unknown,
                }
            ],
        )
        self.assertIn("Bună ziua", mail.body)
        self.assertEqual(mail.attachment_ids.mapped("name"), ["oferta.txt"])
        self.assertEqual(mail.attachment_ids.res_id, mail.id)
        self.assertIn(b"Message-Id: <m1@client.example.com>", base64.b64decode(mail.source))
        # the same email read again from another mailbox
        self._receive()
        self.assertEqual(len(self._unassigned()), 1)

    def test_no_route_setting_off(self):
        self._set("keep_unrouted", False)
        with self.assertRaises(ValueError):
            self._receive()
        self.assertFalse(self._unassigned())

    def test_catchall_is_kept(self):
        self._receive(to=self.catchall)
        self.assertEqual(self._unassigned().reason, "catchall")
        self.assertFalse(self._new_mails, "no bounce is sent")

    def test_catchall_with_unknown_address_is_kept(self):
        self._receive(to=f"{self.catchall}, someone@elsewhere.example.com")
        self.assertEqual(self._unassigned().reason, "catchall")
        self.assertFalse(self._new_mails)

    def test_catchall_setting_off(self):
        self._set("keep_catchall", False)
        self._receive(to=self.catchall)
        self.assertFalse(self._unassigned())
        self.assertEqual(len(self._new_mails), 1, "the standard bounce is sent")

    def test_alias_fallback_and_reply_unchanged(self):
        self.env["mail.alias"].create(
            {
                "alias_name": "contacte",
                "alias_domain_id": self.mail_alias_domain.id,
                "alias_model_id": self.env["ir.model"]._get_id("res.partner"),
                "alias_contact": "everyone",
            }
        )
        by_alias = self._receive(to=f"contacte@{self.alias_domain}", subject="Prin alias")
        self.assertEqual(self.env["res.partner"].browse(by_alias).name, "Prin alias")
        by_default = self._receive(model="res.partner", message_id="<m2@client.example.com>", subject="Implicit")
        self.assertEqual(self.env["res.partner"].browse(by_default).name, "Implicit")
        posted = self.other.message_post(body="Întrebare", subtype_xmlid="mail.mt_comment")
        reply = self._receive(
            to=self.catchall, message_id="<m3@client.example.com>", headers=f"In-Reply-To: {posted.message_id}\n"
        )
        self.assertEqual(reply, self.other.id)
        self.assertFalse(self._unassigned())

    def test_real_bounce_is_not_kept(self):
        self._receive(to=f"{self.alias_bounce}@{self.alias_domain}")
        self.assertFalse(self._unassigned())

    def test_alias_configuration_error_stays_visible(self):
        with self.assertRaises(ValueError):
            self._receive(model="ir.model")
        self.assertFalse(self._unassigned())

    # Assignment

    @users("router")
    def test_assign_to_existing_record(self):
        self._receive(to=self.catchall)
        mail = self._unassigned()
        wizard = Form(self.env["mail.unassigned.assign"].with_context(default_unassigned_ids=mail.ids))
        self.assertEqual(wizard.target_ref, f"res.partner,{self.partner.id}", "the contact of the sender is proposed")
        action = self._assign(mail, target_ref=f"res.partner,{self.other.id}")
        self.assertEqual((action["res_model"], action["res_id"]), ("res.partner", self.other.id))
        message = self.other.message_ids[0]
        self.assertRecordValues(
            message,
            [
                {
                    "author_id": self.partner.id,
                    "message_id": "<m1@client.example.com>",
                    "message_type": "email",
                    "subtype_id": self.env.ref("mail.mt_comment").id,
                }
            ],
        )
        self.assertEqual(message.attachment_ids.res_id, self.other.id)
        self.assertRecordValues(mail, [{"state": "assigned", "res_model": "res.partner", "res_id": self.other.id}])
        self.assertEqual(mail.action_open_record()["res_id"], self.other.id)
        with self.assertRaises(UserError):
            self._assign(mail, target_ref=f"res.partner,{self.partner.id}")
        # the next answer of the customer arrives on the same record
        reply = self._receive(
            to=self.catchall,
            message_id="<m2@client.example.com>",
            headers="References: <m1@client.example.com>\n",
        )
        self.assertEqual(reply, self.other.id)

    @users("router")
    def test_assign_to_new_contact(self):
        self.partner.sudo().email = False
        self._receive()
        mail = self._unassigned()
        action = self._assign(mail, mode="new", new_model="res.partner")
        partner = self.env["res.partner"].browse(action["res_id"])
        self.assertRecordValues(partner, [{"name": "Ana Client", "email": "ana@client.example.com"}])
        message = partner.message_ids.filtered(lambda m: m.message_type == "email")
        self.assertEqual(message.author_id, partner)

    @users("router")
    def test_assign_creates_every_document(self):
        """Lead, ticket and task, when their applications are installed."""
        for index, model in enumerate(["crm.lead", "helpdesk.ticket", "project.task"]):
            if model not in self.env:
                continue
            self.router.sudo().group_ids += self.env.ref(
                {
                    "crm.lead": "sales_team.group_sale_salesman",
                    "helpdesk.ticket": "helpdesk.group_helpdesk_user",
                    "project.task": "project.group_project_user",
                }[model]
            )
            self._receive(message_id=f"<doc{index}@client.example.com>", subject=model)
            mail = self._unassigned().filtered(lambda m, model=model: m.subject == model)
            action = self._assign(mail, mode="new", new_model=model)
            record = self.env[model].browse(action["res_id"])
            self.assertEqual(record.name, model)
            self.assertEqual(record.partner_id, self.partner)
            self.assertIn("email", record.message_ids.mapped("message_type"))

    @users("router")
    def test_ignore_and_restore(self):
        self._receive()
        mail = self._unassigned()
        mail.action_ignore()
        self.assertEqual(mail.state, "ignored")
        mail.action_restore()
        self.assertEqual(mail.state, "new")

    # Access rights

    def test_unassigned_access(self):
        self._receive()
        mail = self._unassigned()
        with self.assertRaises(AccessError):
            mail.with_user(self.user_employee).read(["subject"])
        with self.assertRaises(AccessError):
            mail.with_user(self.router).write({"subject": "altceva"})
        mail.company_id = self.env["res.company"].create({"name": "Altă firmă"})
        self.assertFalse(self.env["mail.unassigned"].with_user(self.router).search([("id", "=", mail.id)]))
        with self.assertRaises(AccessError):
            mail.with_user(self.router).action_ignore()

    def _forbid_write(self, partner):
        self.env["ir.rule"].create(
            {
                "name": "Read only partner",
                "model_id": self.env["ir.model"]._get_id("res.partner"),
                "domain_force": f"[('id', '!=', {partner.id})]",
                "perm_read": False,
            }
        )

    def test_assign_needs_write_access(self):
        self._forbid_write(self.other)
        self._receive()
        with self.with_user("router"), self.assertRaises(AccessError):
            self._assign(self._unassigned(), target_ref=f"res.partner,{self.other.id}")

    # Moving messages

    def _move(self, messages, target):
        return (
            self.env["mail.message.move"]
            .create({"message_ids": [Command.set(messages.ids)], "target_ref": f"{target._name},{target.id}"})
            .action_move()
        )

    @users("router")
    def test_move_message(self):
        origin = self.partner.with_user(self.env.user)
        first = origin.message_post(body="Prima", message_type="comment", subtype_xmlid="mail.mt_comment")
        message = origin.message_post(
            body="Greșit",
            message_type="comment",
            subject="Comandă",
            attachments=[("a.txt", b"a"), ("b.txt", b"b")],
            parent_id=first.id,
            subtype_xmlid="mail.mt_comment",
        )
        shared, own = message.attachment_ids.sorted("name")
        first.sudo().attachment_ids = shared
        self._move(message, self.other)
        self.assertRecordValues(message, [{"model": "res.partner", "res_id": self.other.id, "parent_id": False}])
        self.assertIn(message, self.other.message_ids)
        self.assertEqual(own.res_id, self.other.id)
        self.assertEqual(shared.res_id, origin.id, "still used by a message of the origin")
        self.assertEqual(set(message.attachment_ids.mapped("res_id")), {self.other.id})
        self.assertEqual(sorted(message.attachment_ids.mapped("name")), ["a.txt", "b.txt"])
        note = origin.message_ids[0]
        self.assertIn("Other Client", note.body)
        self.assertIn(f'data-oe-id="{self.other.id}"', note.body)
        with self.assertRaises(UserError):
            self._move(message, self.other)

    @users("router")
    def test_move_refused_messages(self):
        origin = self.partner.with_user(self.env.user)
        notification = origin._message_log(body="Sistem")
        with self.assertRaises(UserError):
            self._move(notification, self.other)
        channel = self.env["discuss.channel"]._create_channel(name="Canal", group_id=False)
        message = channel.message_post(body="Discuss", message_type="comment")
        with self.assertRaises(UserError):
            self._move(message, self.other)

    def test_move_needs_write_access(self):
        message = self.partner.message_post(body="Mesaj", message_type="comment", subtype_xmlid="mail.mt_comment")
        with self.with_user("employee"), self.assertRaises(AccessError):
            self._move(message, self.other)
        third = self.env["res.partner"].create({"name": "Third"})
        for forbidden in (self.other, self.partner):
            self._forbid_write(forbidden)
            with self.with_user("router"), self.assertRaises(AccessError):
                self._move(message, self.other if forbidden == self.other else third)

    @users("router")
    def test_message_list(self):
        self.partner.message_post(body="Mesaj listat", message_type="comment", subtype_xmlid="mail.mt_comment")
        action = self.env.ref("deltatech_mail_routing.mail_message_action").sudo()
        domain = [("message_type", "=", "comment"), ("body", "ilike", "Mesaj listat")]
        self.assertTrue(action.domain)
        self.env.invalidate_all()
        messages = self.env["mail.message"].search(domain)
        self.assertEqual(messages.record_name, "Ana Client")
        groups = self.env["mail.message"].web_read_group(domain, ["model"], ["__count"])
        self.assertEqual(groups["groups"][0]["__count"], 1)
