from odoo.tests.common import TransactionCase, tagged

from odoo.addons.deltatech_widget_log.tools import LogBuilder, bold, code, color, doc


@tagged("post_install", "-at_install")
class TestLogBuilder(TransactionCase):
    def test_segments_and_levels(self):
        """CA1: entries keep level, plain text and styled segments in order."""
        log = LogBuilder()
        log.success("Receipt updated: %s", doc("DEP/IN/00021"))
        log.info("Vendor: %s (%s)", bold("Alumetal"), code("RO123456789"))
        entries = log.to_json()["entries"]
        self.assertEqual([e["level"] for e in entries], ["success", "info"])
        self.assertEqual(
            entries[0]["title"],
            [{"text": "Receipt updated: "}, {"text": "DEP/IN/00021", "style": "doc"}],
        )
        self.assertEqual(entries[1]["title"][1], {"text": "Alumetal", "style": "strong"})

    def test_doc_from_record_links_to_it(self):
        """CA2: a record passed to doc() carries model and res_id for the link."""
        partner = self.env.ref("base.partner_admin")
        seg = doc(partner)
        self.assertEqual((seg["model"], seg["res_id"], seg["style"]), ("res.partner", partner.id, "doc"))

    def test_alias_and_errors(self):
        """CA3: 'danger' is an alias of error; unknown level, style or arity fail loudly."""
        self.assertEqual(LogBuilder().add("danger", "x").entries[0]["level"], "error")
        with self.assertRaises(ValueError):
            LogBuilder().add("fatal", "x")
        with self.assertRaises(ValueError):
            color("x", "purple")
        with self.assertRaises(ValueError):
            LogBuilder().info("%s %s", "a")
        with self.assertRaises(ValueError):
            LogBuilder().info("%s", "a", "b")

    def test_percent_literal(self):
        """CA3: '%%' stays a literal percent sign."""
        self.assertEqual(LogBuilder().info("100%% of %s", "x").to_text(), "🔵 100% of x")

    def test_to_text_and_details(self):
        """CA4: plain text has the emoji and the indented details."""
        log = LogBuilder().error("Bill not created", details="line1\nline2")
        self.assertEqual(log.to_text(), "🔴 Bill not created\n    line1\n    line2")

    def test_to_html_escapes(self):
        """CA5: HTML output escapes text and colors by level."""
        html = str(LogBuilder().warning("<b>%s</b>", doc("P<1>")).to_html())
        self.assertIn("text-warning", html)
        self.assertIn("&lt;b&gt;", html)
        self.assertNotIn("<b>", html)
        self.assertIn("P&lt;1&gt;", html)

    def test_to_html_colors_only_problems_unless_asked(self):
        """CA9: info and success are not colored by default; colored=True colors every level."""
        log = LogBuilder().info("a").success("b").error("c")
        html = str(log.to_html())
        self.assertEqual(html.count("text-"), 1)
        self.assertIn("text-danger", html)
        colored = str(log.to_html(colored=True))
        self.assertIn("text-info", colored)
        self.assertIn("text-success", colored)

    def test_icon_sets(self):
        """CA11: circles (default) and symbols change the emoji; fa falls back to circles; unknown set fails."""
        log = LogBuilder().success("a").error("b")
        self.assertEqual(log.to_text(), "🟢 a\n🔴 b")
        self.assertEqual(log.to_text(icon_set="symbols"), "✅ a\n❌ b")
        self.assertEqual(log.to_text(icon_set="fa"), log.to_text())
        self.assertIn("❌", str(log.to_html(icon_set="symbols")))
        with self.assertRaises(ValueError):
            log.to_text(icon_set="x")

    def test_has_problems(self):
        """CA6: has_problems is true only with warnings or errors."""
        self.assertFalse(LogBuilder().info("a").success("b").has_problems)
        self.assertTrue(LogBuilder().info("a").warning("b").has_problems)
