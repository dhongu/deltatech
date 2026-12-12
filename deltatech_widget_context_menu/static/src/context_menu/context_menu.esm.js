/** @odoo-module **/
// ©  2026 Deltatech
// See README.rst file on addons root folder for license details
import {Component} from "@odoo/owl";
import {usePopover} from "@web/core/popover/popover_hook";

/**
 * The menu shown at the cursor by a right-click in a list: sections of entries, separated by a
 * divider, each with an optional title. An entry closes the menu, then runs its action. An entry
 * with children opens them in a submenu at its side, on hover or on click.
 */
export class ListContextMenu extends Component {
    static template = "deltatech_widget_context_menu.ListContextMenu";
    static props = {
        sections: {type: Array, element: Object},
        close: Function,
        // The submenu closes the whole menu, not only itself.
        closeAll: {type: Function, optional: true},
    };

    setup() {
        this.submenu = usePopover(ListContextMenu, {
            arrow: false,
            position: "right-start",
            popoverClass: "o-dropdown--menu dropdown-menu d-block o_list_context_menu_popover",
            onClose: () => {
                this.submenuItem = null;
            },
        });
        this.submenuItem = null;
    }

    closeAll() {
        this.props.close();
        this.props.closeAll?.();
    }

    select(item, ev) {
        if (item.children) {
            this.openSubmenu(item, ev.currentTarget);
            return;
        }
        this.closeAll();
        item.onSelect();
    }

    onEnter(item, ev) {
        if (item.children) {
            this.openSubmenu(item, ev.currentTarget);
        } else if (this.submenu.isOpen) {
            this.submenu.close();
        }
    }

    openSubmenu(item, target) {
        if (this.submenu.isOpen && this.submenuItem === item) {
            return;
        }
        this.submenuItem = item;
        this.submenu.open(target, {
            sections: [{items: item.children}],
            closeAll: () => this.closeAll(),
        });
    }
}
