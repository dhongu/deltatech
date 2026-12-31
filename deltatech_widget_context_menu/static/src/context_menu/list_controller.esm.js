/** @odoo-module **/
// ©  2026 Deltatech
// See README.rst file on addons root folder for license details
import {ConfirmationDialog, deleteConfirmationMessage} from "@web/core/confirmation_dialog/confirmation_dialog";
import {makeContext} from "@web/core/context";
import {_t} from "@web/core/l10n/translation";
import {useService} from "@web/core/utils/hooks";
import {patch} from "@web/core/utils/patch";
import {useSubEnv} from "@web/owl2/utils";
import {ListController} from "@web/views/list/list_controller";

/**
 * The list controller hands the row actions to its renderer: only the controller knows the
 * view's rights (activeActions), the Active field and the actions bound to the model.
 * Every action works on the clicked record only, whatever the selection.
 */
patch(ListController.prototype, {
    setup() {
        super.setup(...arguments);
        this.contextMenuActionService = useService("action");
        useSubEnv({
            listContextMenuRowActions: {
                list: () => this.model.root,
                getItems: (record) => this.getContextMenuRowActions(record),
            },
        });
    },

    getContextMenuRowActions(record) {
        if (!record.resId || this.model.useSampleModel) {
            return [];
        }
        const items = [];
        if (this.activeActions.duplicate) {
            items.push({
                id: "duplicate",
                icon: "content_copy",
                label: _t("Duplicate"),
                onSelect: () => this.model.root.duplicateRecords([record]),
            });
        }
        const activeField = this.contextMenuActiveField;
        if (activeField) {
            const archived = record.data[activeField] === false;
            items.push({
                id: archived ? "unarchive" : "archive",
                icon: archived ? "unarchive" : "archive",
                label: archived ? _t("Unarchive") : _t("Archive"),
                onSelect: () => this.archiveContextMenuRecord(record, !archived),
            });
        }
        if (this.activeActions.delete) {
            items.push({
                id: "delete",
                icon: "delete",
                iconClass: "oi-filled",
                label: _t("Delete"),
                className: "text-danger",
                onSelect: () => this.deleteRecordsWithConfirmation({body: deleteConfirmationMessage}, [record]),
            });
        }
        const actions = (this.props.info.actionMenus?.action || []).map((action) => ({
            id: `action_${action.id}`,
            label: action.name,
            onSelect: () => this.executeContextMenuAction(action, record),
        }));
        if (actions.length) {
            items.push({
                id: "more_actions",
                icon: "settings",
                label: _t("Other actions"),
                children: actions,
            });
        }
        return items;
    },

    get contextMenuActiveField() {
        if (!this.archiveEnabled) {
            return null;
        }
        return "active" in this.props.fields ? "active" : "x_active";
    },

    archiveContextMenuRecord(record, archive) {
        const run = async () => {
            const method = archive ? "action_archive" : "action_unarchive";
            const action = await this.model.orm.call(this.model.root.resModel, method, [[record.resId]], {
                context: this.model.root.context,
            });
            if (action && Object.keys(action).length) {
                return this.contextMenuActionService.doAction(action, {onClose: () => this.model.load()});
            }
            return this.model.load();
        };
        if (!archive) {
            return run();
        }
        this.model.dialog.add(ConfirmationDialog, {
            body: _t("Are you sure that you want to archive this record?"),
            confirmLabel: _t("Archive"),
            confirm: run,
            cancel: () => {
                // Nothing to undo: the dialog only closes.
            },
            ...this.archiveDialogProps,
        });
    },

    executeContextMenuAction(action, record) {
        const context = makeContext([
            this.model.root.context,
            {
                active_id: record.resId,
                active_ids: [record.resId],
                active_model: this.model.root.resModel,
            },
        ]);
        return this.contextMenuActionService.doAction(action.id, {
            additionalContext: context,
            onClose: () => this.model.load(),
        });
    },
});
