import {BaseOptionComponent} from "@html_builder/core/base_option_component";
import {registry} from "@web/core/registry";
import {useService} from "@web/core/utils/hooks";

export class CategoryIconGridOption extends BaseOptionComponent {
    static id = "category_icon_grid_option";
    static template = "deltatech_website_category_icon.CategoryIconGridOption";

    setup() {
        super.setup();
        this.website = useService("website");
    }

    get categoryDomain() {
        return [["website_id", "in", [false, this.website.currentWebsiteId]]];
    }
}

registry.category("website-options").add(CategoryIconGridOption.id, CategoryIconGridOption);
