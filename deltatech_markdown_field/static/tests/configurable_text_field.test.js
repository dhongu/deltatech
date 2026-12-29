import {beforeEach, expect, test} from "@odoo/hoot";
import {Deferred, animationFrame} from "@odoo/hoot-mock";
import {Component, useState, xml} from "@odoo/owl";
import {
    contains,
    defineModels,
    fields,
    models,
    mountView,
    mountWithCleanup,
    onRpc,
} from "@web/../tests/web_test_helpers";
import {
    ConfigurableTextField,
    resetMarkdownConfiguration,
} from "@deltatech_markdown_field/config/configurable_text_field.esm";

class Page extends models.Model {
    _name = "md.page";
    body = fields.Text();
    other = fields.Text();
    line_ids = fields.One2many({relation: "md.page"});
    _records = [{id: 1, body: "**bold**", other: "**plain**", line_ids: [1]}];
}

class MarkdownFieldConfiguration extends models.Model {
    _name = "x_markdown_field";
    x_model_name = fields.Char();
    x_field_name = fields.Char();
    x_min_height = fields.Integer();
    _records = [
        {id: 1, x_model_name: "md.page", x_field_name: "body", x_min_height: 240},
        {id: 2, x_model_name: "another.model", x_field_name: "other", x_min_height: 0},
    ];
}

defineModels([Page, MarkdownFieldConfiguration]);
beforeEach(resetMarkdownConfiguration);

const openForm = (arch) => mountView({type: "form", resModel: "md.page", resId: 1, arch});

test("only the configured field is edited as Markdown, read once", async () => {
    onRpc("x_markdown_field", "*", ({method}) => {
        expect.step(method);
    });
    const arch = `<form><field name="body"/><field name="other"/></form>`;
    await openForm(arch);
    expect(".o_field_widget[name=body] .o_md_editor strong").toHaveText("bold");
    expect(".o_field_widget[name=body] .o_md_editor").toHaveStyle({minHeight: "240px"});
    expect(".o_field_widget[name=other] textarea").toHaveValue("**plain**");
    await openForm(arch);
    expect.verifySteps(["search_read"]);
});

test("the field stays plain text with its own options and in lists", async () => {
    await openForm(`<form>
        <field name="body" options="{'line_breaks': false}"/>
        <field name="line_ids"><list editable="bottom"><field name="body"/></list></field>
    </form>`);
    expect(".o_md_editor").toHaveCount(0);
    expect(".o_field_widget[name=body] textarea").toHaveValue("**bold**");
    await contains(".o_data_row .o_data_cell").click();
    expect(".o_md_editor").toHaveCount(0);
});

test("without access to the configuration the form opens with plain text", async () => {
    onRpc("x_markdown_field", "search_read", () => {
        throw new Error("no access");
    });
    await openForm(`<form><field name="body"/></form>`);
    expect(".o_field_widget[name=body] textarea").toHaveValue("**bold**");
});

test("a field destroyed while the configuration is read does not block the others", async () => {
    const reading = new Deferred();
    onRpc("x_markdown_field", "search_read", () => reading);
    let parent = null;
    class Parent extends Component {
        static components = {ConfigurableTextField};
        static template = xml`<ConfigurableTextField t-if="state.shown" name="'body'" record="record"/>`;
        static props = {};
        setup() {
            this.state = useState({shown: true});
            this.record = {resModel: "md.page", data: {}, fields: {body: {}}};
            parent = this;
        }
    }
    const mounted = mountWithCleanup(Parent);
    await animationFrame();
    parent.state.shown = false;
    await mounted;
    const opened = openForm(`<form><field name="body"/></form>`);
    await animationFrame();
    reading.resolve([{id: 1, x_model_name: "md.page", x_field_name: "body", x_min_height: 0}]);
    await opened;
    expect(".o_field_widget[name=body] .o_md_editor strong").toHaveText("bold");
});
