import {Component} from "@odoo/owl";
import {registry} from "@web/core/registry";
import {useService} from "@web/core/utils/hooks";
import {Dialog} from "@web/core/dialog/dialog";
import {ImageField, imageField} from "@web/views/fields/image/image_field";
import {imageUrl} from "@web/core/utils/urls";

// Simple dialog showing the product image at full resolution.
export class ImageZoomDialog extends Component {
    static template = "deltatech_sale_catalog_website.ImageZoomDialog";
    static components = {Dialog};
    static props = {
        close: {type: Function, optional: true},
        src: {type: String},
        title: {type: String, optional: true},
    };
}

// Image field that opens the picture full size when clicked (used in the
// Sales product catalog kanban).
export class ImageCatalogZoomField extends ImageField {
    static template = "deltatech_sale_catalog_website.ImageCatalogZoomField";

    setup() {
        super.setup();
        this.dialogService = useService("dialog");
    }

    get zoomTitle() {
        const {data} = this.props.record;
        return data.display_name || data.name || this.imgAlt || "";
    }

    onImageClick() {
        const {resModel, resId} = this.props.record;
        if (!resId) {
            return;
        }
        this.dialogService.add(ImageZoomDialog, {
            // `unique` (the record write_date, like the standard ImageField) busts
            // the browser cache after the product image is changed.
            src: imageUrl(resModel, resId, "image_1920", {unique: this.rawCacheKey}),
            title: this.zoomTitle,
        });
    }

    onImageKeydown(ev) {
        if (ev.key === "Enter" || ev.key === " ") {
            ev.preventDefault();
            this.onImageClick();
        }
    }
}

export const imageCatalogZoomField = {
    ...imageField,
    component: ImageCatalogZoomField,
};

registry.category("fields").add("image_catalog_zoom", imageCatalogZoomField);
