import {Store} from "@mail/core/common/store_service";
import {_t} from "@web/core/l10n/translation";
import {patch} from "@web/core/utils/patch";
import {registerMessageAction} from "@mail/core/common/message_actions";

const MOVABLE_TYPES = ["email", "comment", "email_outgoing", "out_of_office"];

patch(Store.prototype, {
    setup() {
        super.setup(...arguments);
        this.canMoveMessages = false;
    },
});

registerMessageAction("deltatech_move", {
    condition: ({message, store, thread}) =>
        store.canMoveMessages &&
        thread?.hasWriteAccess &&
        !["discuss.channel", "mail.box"].includes(thread.model) &&
        MOVABLE_TYPES.includes(message.message_type) &&
        message.trackingValues.length === 0,
    icon: "fa fa-arrow-right",
    name: _t("Move to Another Record"),
    onSelected: ({message, owner, thread}) =>
        owner.env.services.action.doAction("deltatech_mail_routing.mail_message_move_action", {
            additionalContext: {active_ids: [message.id]},
            onClose: (infos) => {
                if (!infos?.moved) {
                    return;
                }
                thread.messages.delete(message);
                thread.fetchNewMessages();
                thread.fetchThreadData(["attachments"]);
            },
        }),
    sequence: 73,
});
