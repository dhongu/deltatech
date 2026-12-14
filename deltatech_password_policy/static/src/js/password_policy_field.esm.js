/** @odoo-module **/

import {ConcretePolicy, recommendations} from "@auth_password_policy/password_policy";
import {PasswordField, passwordField} from "@auth_password_policy/password_field";
import {onWillStart, useState} from "@odoo/owl";
import {_t} from "@web/core/l10n/translation";
import {registry} from "@web/core/registry";
import {useInputField} from "@web/views/fields/input_field_hook";
import {useService} from "@web/core/utils/hooks";

/**
 * Same character classes as the server (str.isupper / islower / isdigit / isalnum):
 * accented letters count as letters, anything that is neither a letter nor a digit is special.
 *
 * @param {String} password
 * @returns {Object} number of upper case letters, lower case letters, digits and special characters
 */
export function countClasses(password) {
    const count = (re) => (password.match(re) || []).length;
    return {
        upper: count(/\p{Lu}/gu),
        lower: count(/\p{Ll}/gu),
        digit: count(/\p{Nd}/gu),
        special: count(/[^\p{L}\p{N}]/gu),
    };
}

export class ComplexityPolicy extends ConcretePolicy {
    constructor(info) {
        super(info);
        this.min_upper = info.min_upper || 0;
        this.min_lower = info.min_lower || 0;
        this.min_digit = info.min_digit || 0;
        this.min_special = info.min_special || 0;
    }

    get rules() {
        return [
            ["upper", this.min_upper, _t("at least %s upper case letters", this.min_upper)],
            ["lower", this.min_lower, _t("at least %s lower case letters", this.min_lower)],
            ["digit", this.min_digit, _t("at least %s digits", this.min_digit)],
            ["special", this.min_special, _t("at least %s special characters", this.min_special)],
        ].filter(([, minimum]) => minimum > 0);
    }

    toString() {
        const msgs = [super.toString(), ...this.rules.map(([, , msg]) => msg)];
        return msgs.filter(Boolean).join(", ");
    }

    score(password) {
        const base = super.score(password);
        if (!password || !this.rules.length) {
            return base;
        }
        const counts = countClasses(password);
        const classScore = Math.min(...this.rules.map(([key, minimum]) => Math.min(counts[key] / minimum, 1.0)));
        // A missing class keeps the password under the "required" threshold
        return classScore < 1 ? Math.min(base, classScore) * 0.8 : base;
    }
}

export class ComplexityPasswordField extends PasswordField {
    setup() {
        // Same as PasswordField.setup, with the complexity policy
        this.state = useState({
            required: new ComplexityPolicy({}),
            value: "",
        });
        useInputField({
            getValue: () => this.props.record.data[this.props.name] || "",
        });
        const orm = useService("orm");
        onWillStart(async () => {
            const policy = await orm.call("res.users", "get_password_policy");
            this.state.required = new ComplexityPolicy(policy);
        });
        this.recommendations = recommendations;
    }
}

registry
    .category("fields")
    .add("password_meter", {...passwordField, component: ComplexityPasswordField}, {force: true});
