import {registry} from "@web/core/registry";
import {AccountProductCatalogSearchPanel} from "@account/components/product_catalog/search/search_panel/search_panel";
import {productCatalogKanbanView} from "@product/product_catalog/kanban_view";
import {ProductCatalogWebsiteSearchModel} from "./search_model.esm";

// Same catalog kanban as the standard one, but with a SearchModel that lets the
// website-category tree (public_categ_ids, a many2many) cascade with `child_of`.
// The search panel of `account` (order sections) is set explicitly, so the view
// does not depend on the order in which the account patch is applied.
export const productCatalogWebsiteKanbanView = {
    ...productCatalogKanbanView,
    SearchModel: ProductCatalogWebsiteSearchModel,
    SearchPanel: AccountProductCatalogSearchPanel,
};

registry.category("views").add("product_kanban_catalog_website", productCatalogWebsiteKanbanView);
