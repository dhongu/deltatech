/** @odoo-module **/

import {Component, onWillStart, useProps} from "@odoo/owl";
import {TextField, textField, textFieldProps} from "@web/views/fields/text/text_field";
import {MarkdownField} from "../fields/markdown_field.esm";
import {registry} from "@web/core/registry";

let configuration = null;

/** The configuration is read once, until the page is reloaded. */
export function resetMarkdownConfiguration() {
    configuration = null;
}

async function readConfiguration(orm) {
    const records = await orm.silent.searchRead(
        "x_markdown_field",
        [],
        ["x_model_name", "x_field_name", "x_min_height"]
    );
    return new Map(
        records.map((record) => [`${record.x_model_name}.${record.x_field_name}`, {minHeight: record.x_min_height}])
    );
}

function loadConfiguration(orm) {
    if (!configuration) {
        configuration = readConfiguration(orm).catch(() => {
            // The form must open anyway: the fields stay plain text, and the next form tries again
            configuration = null;
            return new Map();
        });
    }
    return configuration;
}

/**
 * Text field of the forms: the Markdown editor for the fields chosen in Settings, the standard one otherwise.
 *
 * Only for the fields without a widget of their own in the view (or with widget="text").
 */
export class ConfigurableTextField extends Component {
    static template = "deltatech_markdown_field.ConfigurableTextField";
    static components = {MarkdownField, TextField};
    props = useProps(textFieldProps);

    setup() {
        onWillStart(async () => {
            // Not useService: its calls never end once the component is destroyed (a form rendered again
            // while loading), and all the fields wait for the same call
            const fields = await loadConfiguration(this.env.services.orm);
            this.markdown = fields.get(`${this.props.record.resModel}.${this.props.name}`);
        });
    }

    get useMarkdown() {
        // One-line fields and those with dynamic placeholders need the standard editor
        return this.markdown && this.props.lineBreaks !== false && !this.props.dynamicPlaceholder;
    }

    get markdownProps() {
        const {id, name, readonly, record, placeholder} = this.props;
        const props = {id, name, readonly, record, placeholder};
        if (this.markdown.minHeight > 0) {
            props.minHeight = this.markdown.minHeight;
        }
        return props;
    }
}

registry.category("fields").add("form.text", {...textField, component: ConfigurableTextField});
