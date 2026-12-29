# ©  2008-2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo.tests import HttpCase, tagged

# The answer to the autocomplete request is delayed, so that the term is deleted before it arrives.
SEARCHBAR_JS = """
(async () => {
    const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
    const deleteTerm = %s;
    let input;
    for (let i = 0; i < 100; i++) {
        input = document.querySelector(".o_searchbar_form .search-query");
        if (input && input.getAttribute("autocomplete") === "off") {
            break;
        }
        await sleep(100);
    }
    if (!input || input.getAttribute("autocomplete") !== "off") {
        console.error("the search bar interaction did not start");
        return;
    }
    const form = input.closest(".o_searchbar_form");
    let answers = 0;
    const {open, send} = XMLHttpRequest.prototype;
    XMLHttpRequest.prototype.open = function (method, url, ...args) {
        this.isAutocomplete = String(url).includes("/website/snippet/autocomplete");
        return open.call(this, method, url, ...args);
    };
    XMLHttpRequest.prototype.send = function (...args) {
        if (!this.isAutocomplete) {
            return send.apply(this, args);
        }
        this.addEventListener("load", () => answers++);
        setTimeout(() => send.apply(this, args), 1500);
    };
    const type = (value) => {
        input.value = value;
        input.dispatchEvent(new Event("input", {bubbles: true}));
    };
    type("abcd");
    await sleep(1000);
    if (deleteTerm) {
        type("");
    }
    for (let i = 0; i < 100 && !answers; i++) {
        await sleep(100);
    }
    await sleep(300);
    if (!answers) {
        console.error("the autocomplete request got no answer");
        return;
    }
    const isOpen = Boolean(form.querySelector(".o_dropdown_menu"));
    if (isOpen === deleteTerm) {
        console.error(`results menu open: ${isOpen}, term deleted: ${deleteTerm}`);
        return;
    }
    console.log("test successful");
})();
"""


@tagged("post_install", "-at_install")
class TestWebsiteSearchbar(HttpCase):
    def test_results_are_shown(self):
        self.browser_js("/", SEARCHBAR_JS % "false", login=None)

    def test_late_answer_after_the_term_was_deleted(self):
        """The answer for a deleted term does not open the results menu again."""
        self.browser_js("/", SEARCHBAR_JS % "true", login=None)
