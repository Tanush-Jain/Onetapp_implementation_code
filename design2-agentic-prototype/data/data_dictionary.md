# Data Dictionary: Beverages Mock Dataset

This document details the structure, column types, and built-in patterns of `data/beverages_mock.csv` for the `design2-agentic-prototype` project.

## File Specifications
*   **Filename**: `beverages_mock.csv`
*   **Path**: `data/beverages_mock.csv`
*   **Rows**: 144
*   **Grain**: Weekly (8 weeks of data, Sundays)
*   **Period**: 2026-05-03 to 2026-06-21

## Column Schema

| Column Name | Data Type | Description | Values / Constraints |
| :--- | :--- | :--- | :--- |
| `date` | `string` (YYYY-MM-DD) | The Sunday representing the weekly sales grain. | `2026-05-03` to `2026-06-21` |
| `region` | `string` | Geographical sales region. | `"South"`, `"North"` |
| `product_category` | `string` | Broad category of beverage sold. | `"Carbonated"`, `"Juice"`, `"Water"` |
| `sku` | `string` | Stock Keeping Unit identifier (3 per category). | See SKU Details table |
| `units_sold` | `integer` | Number of beverage units sold during the week. | Non-negative integer |
| `revenue` | `float` | Weekly sales revenue generated. Equal to `units_sold` * SKU Unit Price. | Non-negative float (2 decimal places) |
| `promotion_flag` | `integer` | Indicates if a promotional campaign was active in that week. | `1` (Weeks 4-6), `0` (otherwise) |
| `inventory_level` | `integer` | Ending inventory stock level for the week. | Non-negative integer |

---

## SKU and Pricing Details

| Product Category | SKU | Product Description | Unit Price ($) | Baseline Capacity |
| :--- | :--- | :--- | :--- | :--- |
| **Carbonated** | `SKU_C1` | Cola | $2.00 | 1000 |
| **Carbonated** | `SKU_C2` | Diet Cola | $2.50 | 800 |
| **Carbonated** | `SKU_C3` | Lemon Lime | $1.50 | 600 |
| **Juice** | `SKU_J1` | Orange Juice | $4.00 | 500 |
| **Juice** | `SKU_J2` | Apple Juice | $3.50 | 400 |
| **Juice** | `SKU_J3` | Cranberry Juice | $3.00 | 300 |
| **Water** | `SKU_W1` | Still Water | $1.00 | 1500 |
| **Water** | `SKU_W2` | Sparkling Water | $1.20 | 700 |
| **Water** | `SKU_W3` | Flavored Water | $1.80 | 500 |

---

## Built-in Analytical Patterns

This dataset includes intentional patterns designed for testing analytical and reasoning capabilities:

### 1. Promotion Period
*   **Active Weeks**: Weeks 4, 5, and 6 (Dates: `2026-05-24`, `2026-05-31`, `2026-06-07`) have `promotion_flag = 1`.
*   All other weeks (Weeks 1-3, and Weeks 7-8) have `promotion_flag = 0`.

### 2. Regional Promotion Lift
The marketing campaign was highly successful in the South region but had a muted response in the North:
*   **South Region**: Shows a promotional lift of **~26.7%** in units sold during promotion weeks vs. baseline weeks.
*   **North Region**: Shows a promotional lift of **~8.7%** in units sold during promotion weeks vs. baseline weeks.

### 3. Inventory Draw-Down and Recovery
*   **Pre-promotion (Weeks 1-3)**: Inventory is healthy, averaging **~85-90%** of baseline capacity minus units sold.
*   **Promotion (Weeks 4-6)**: High demand causes a dramatic draw-down of inventory levels, bottoming out at **~25%** capacity in week 6.
*   **Post-promotion (Weeks 7-8)**: Supply chain shipments replenish inventory back to **~75-85%** capacity.
