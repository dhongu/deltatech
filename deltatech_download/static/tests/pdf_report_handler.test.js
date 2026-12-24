import {afterEach, expect, test} from "@odoo/hoot";
import {defineActions, getService, mountWithCleanup, onRpc, patchWithCleanup} from "@web/../tests/web_test_helpers";
import {download} from "@web/core/network/download";
import {downloadReport} from "@web/webclient/actions/reports/utils";
import {WebClient} from "@web/webclient/webclient";

defineActions([
    {
        id: 7,
        xml_id: "action_7",
        name: "Some Report",
        report_name: "some_report",
        report_type: "qweb-pdf",
        type: "ir.actions.report",
    },
    {
        id: 11,
        xml_id: "action_11",
        name: "Wizard Report",
        report_name: "wizard_report",
        report_type: "qweb-pdf",
        type: "ir.actions.report",
        close_on_report_download: true,
    },
]);

afterEach(() => {
    delete downloadReport.wkhtmltopdfStatusProm;
});

/**
 * Records window.open and the standard download instead of running them.
 * @param {Boolean} popupBlocked window.open returns null, as with a popup blocker
 */
function mockPdfOutputs(popupBlocked = false) {
    patchWithCleanup(window, {
        open: (url) => {
            expect.step(`window.open ${url.split("?")[0]}`);
            return popupBlocked ? null : {document: {}};
        },
    });
    patchWithCleanup(download, {
        _download: (options) => {
            expect.step(`download ${options.url}`);
            return Promise.resolve();
        },
    });
    onRpc("/report/check_wkhtmltopdf", () => "ok");
}

test("a PDF report opens in a new tab and runs onClose once", async () => {
    mockPdfOutputs();
    await mountWithCleanup(WebClient);
    await getService("action").doAction(7, {onClose: () => expect.step("on_close")});
    expect.verifySteps(["window.open /report/pdf/some_report", "on_close"]);
});

test("close_on_report_download runs onClose once", async () => {
    mockPdfOutputs();
    await mountWithCleanup(WebClient);
    await getService("action").doAction(11, {onClose: () => expect.step("on_close")});
    expect.verifySteps(["window.open /report/pdf/wizard_report", "on_close"]);
});

test("a blocked popup falls back to the standard download", async () => {
    mockPdfOutputs(true);
    await mountWithCleanup(WebClient);
    await getService("action").doAction(7, {onClose: () => expect.step("on_close")});
    expect.verifySteps(["window.open /report/pdf/some_report", "download /report/download", "on_close"]);
});
