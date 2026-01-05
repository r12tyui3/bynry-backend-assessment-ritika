# StockFlow - Backend Case Study Solution
**Submitted by:** Ritika Singh

## Overview
This repository contains the solution for the StockFlow backend case study. It is divided into three parts: Code Review, Database Design, and API Implementation.

---

## Part 1: Code Review & Debugging

### Identified Issues
1.  **Lack of Atomicity (Critical):** The code commits the `Product` *before* creating the `Inventory`. If the inventory creation fails (e.g., database connection drops), we are left with a "Zombie Product" that exists but has no inventory record. This breaks data integrity.
2.  **No Error Handling:** There is no `try-except` block. If `request.json` is missing keys (like `sku` or `price`), the server will throw a 500 Internal Server Error instead of a helpful 400 Bad Request.
3.  **Missing Validation:**
    * Prices could be negative.
    * Initial quantity could be negative.
    * SKU duplication is not caught until the DB constraint throws an error.
4.  **Race Condition Risk:** While less critical for *creation*, passing `initial_quantity` directly assumes the user knows the absolute truth. In a high-concurrency B2B setting, inventory initialization should be handled carefully.
5.  **Hardcoded Logic:** The code assumes a product belongs to a warehouse at the `Product` level (implied by `warehouse_id` in the first block), but then adds it to `Inventory`. This is redundant and confusing. A product usually exists globally (Company level) and has inventory in *multiple* warehouses.

### The Fix (Logic Explanation)
I have rewritten the endpoint in `src/app.py`. The key changes are:
* **Atomic Transaction:** Used `db.session.begin_nested()` or managed the commit to occur only after *both* Product and Inventory are staged.
* **Input Validation:** Added checks for missing fields and negative values.
* **Error Handling:** Wrapped logic in `try-except` to return 400 for validation errors and 500 for server errors, with a rollback on failure.

---

## Part 2: Database Design

### Assumptions
1.  **Multi-Tenancy:** A `Company` table is required to separate data between different B2B clients.
2.  **Bundles:** A bundle is a product composed of other products. This requires a recursive many-to-many relationship (Bill of Materials).
3.  **Audit Trail:** "Track when inventory levels change" implies we need a transaction ledger, not just a current snapshot.

### Schema Diagram (ERD Description)
* **Companies:** `id`, `name`, `plan_type`
* **Warehouses:** `id`, `company_id`, `name`, `location`
* **Suppliers:** `id`, `company_id`, `name`, `email`
* **Products:** `id`, `company_id`, `supplier_id`, `sku`, `name`, `price`, `low_stock_threshold`, `is_bundle`
* **BundleItems:** `parent_product_id`, `child_product_id`, `quantity_needed` (Handles the bundle logic)
* **Inventory:** `id`, `product_id`, `warehouse_id`, `quantity`, `last_sold_at` (Optimization for "recent sales" query)
* **InventoryHistory:** `id`, `inventory_id`, `change_amount`, `reason` (sale, restock, damage), `timestamp`

### Gaps & Questions for Product Team
1.  **Currency:** Do we need to handle multi-currency for international warehouses?
2.  **Units of Measure:** Does "Quantity 1" mean 1 unit, 1 kg, or 1 box? Do we need conversion logic?
3.  **Reservation Logic:** When an order is placed but not shipped, should inventory be "hard deducted" or just "reserved"?

*(See `src/schema.sql` for the SQL implementation)*

---

## Part 3: API Implementation

### Approach
I implemented the `GET /api/companies/{company_id}/alerts/low-stock` endpoint in `src/app.py`.

**Key Decisions:**
1.  **Optimization:** Added `last_sold_at` to the Inventory table. Querying a massive "Sales" table to find "recent activity" on every alert check is slow. Updating a timestamp on the Inventory record during a sale is much more performant for reads.
2.  **Calculation:** `days_until_stockout` is calculated using a helper method that would ideally look at the `InventoryHistory` table to calculate the average daily burn rate over the last 30 days.
3.  **Supplier Aggregation:** The response includes nested supplier details to facilitate immediate reordering.

### Edge Cases Handled
* **Company Isolation:** The query strictly filters by `company_id` to prevent data leaks between clients.
* **Zero Division:** Handled cases where burn rate is 0 (infinite days until stockout).
* **Missing Data:** Handles products that might have been deleted or have no supplier linked.
