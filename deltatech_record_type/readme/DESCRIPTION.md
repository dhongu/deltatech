# Deltatech Record Type

## Overview

The Deltatech Record Type module provides an enhanced way to manage multiple record types for various Odoo documents
including sales orders, purchase orders, and invoices. This module allows businesses to create and maintain different
types of records with specific default values and routing configurations.

## Key Features

- Define custom record types for sale orders, purchase orders, and invoices
- Limit, on sales orders, which users can pick each type (a selection filter on the order form, not a security rule)
- Set default values for fields when creating new records of a specific type
- Configure stock routes for each record type (applied to sales order lines)
- On draft and sent quotations, keep the values set by the type when Odoo recomputes them (e.g. choosing the
  customer after the type no longer changes the salesperson, the sales team or the warehouse)
- Only displays type field in models that have types defined

## Technical Implementation

The module implements a flexible framework through two main models:

- `record.type`: Defines the type configuration including allowed users and routing
- `record.type.default.values`: Manages default field values for each record type with dynamic field selection

## Integration Points

- Integrates with core Odoo modules: Sale, Purchase, and Accounting
- Extends the standard views of sale orders, purchase orders, and invoices
- Adds a group that allows confirming orders without a type; the configuration menus are visible to application managers

## Business Benefits

- Streamlines document creation with predefined templates
- Enhances user experience by showing only relevant record types to specific users
- Improves business workflow with customized routing per record type
- Reduces data entry errors with automatic default values

## Usage

Record types are configured from the Configuration menu of each application (Sales, Purchase, Invoicing). Each type
can have specific default values for fields, which are automatically applied when the type is selected on a document.
On sales orders, the types can be restricted to specific users, ensuring that users only see and use the appropriate
record types for their role. This module is maintained by Terrabit and is available for Odoo 20.0.
