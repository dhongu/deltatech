import {FormController} from "@web/views/form/form_controller";
import {patch} from "@web/core/utils/patch";
import {useEffect} from "@odoo/owl";
import {useService} from "@web/core/utils/hooks";

patch(FormController.prototype, {
    setup() {
        super.setup(...arguments);
        // Dialogs and forms embedded in another screen are not places to go back to
        if (this.env.inDialog || this.display.controlPanel === false) {
            return;
        }
        const recentRecords = useService("recent_records");
        useEffect(
            (resModel, resId) => {
                if (!resId) {
                    return;
                }
                recentRecords.visit(resModel, resId);
                return () => recentRecords.leave(resModel, resId);
            },
            () => [this.model.root.resModel, this.model.root.resId]
        );
    },
});
