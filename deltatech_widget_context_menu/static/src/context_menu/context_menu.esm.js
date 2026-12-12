/** @odoo-module **/
// ©  2026 Deltatech
// See README.rst file on addons root folder for license details
import {Component} from "@odoo/owl";

/**
 * The menu shown at the cursor by a right-click in a list: sections of entries, separated by a
 * divider, each with an optional title. An entry closes the menu, then runs its action.
 */
export class ListContextMenu extends Component {
    static template = "deltatech_widget_context_menu.ListContextMenu";
    static props = {
        sections: {type: Array, element: Object},
        close: Function,
    };

    select(item) {
        this.props.close();
        item.onSelect();
    }
}
