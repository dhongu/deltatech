City Extension for Website
===========================

This module enhances the address management system in the Odoo eCommerce and Portal areas by providing structured city selection. It's particularly useful for regions where city names need to be selected from a predefined list rather than being entered as free text.

Key Features
============

1.  **Structured City Selection**:
    *   For every country with **Enforce Cities** and with cities defined, replaces the free-text city input with a city list on the website checkout and portal address pages. In Odoo 20 the standard list is offered only for a few countries (Brazil, Chile, Peru, Colombia, Taiwan).
    *   The city list is loaded with the state, and the state becomes required.
    *   Integrates with the `base_address_extended` module to leverage Odoo's built-in city management.

2.  **Automatic ZIP/Postcode Mapping**:
    *   Fills in the postal code from the selected city, and clears it when no city is selected.
    *   Reduces user entry errors during the checkout process, leading to better delivery accuracy.

3.  **Carrier City Catalog**:
    *   On the delivery address, when the chosen carrier gives its own city catalog (a carrier module that defines `delivery.carrier._get_city_domain()`), the list offers only the cities served by the carrier.

4.  **Frontend and Portal Integration**:
    *   Provides customized JavaScript (ES modules) to handle dynamic city/ZIP interactions in the browser.
    *   Ensures a consistent address entry experience between the public website shop and the private customer portal.

Usage
=====

1.  Navigate to **Contacts > Configuration > Localization > Cities** (requires `base_address_extended`).
2.  Define the list of cities and their corresponding ZIP codes and states.
3.  In **Contacts > Configuration > Localization > Countries**, open the country and enable **Enforce Cities**.
4.  Go to the website shop and proceed to the checkout address page.
5.  After choosing the state, users select the city from the list, and the postal code is filled in from the city.
