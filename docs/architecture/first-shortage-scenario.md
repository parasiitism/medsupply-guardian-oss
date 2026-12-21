# First shortage scenario and data model

Status: proposed design. The tables and detection rule below are not yet implemented.

## Goal

Help a supply analyst identify synthetic medical products at risk of running out
at a single facility. The first version returns a transparent rule result and the
inputs behind it. It does not forecast demand or recommend a purchase.

## Example

For synthetic product `SYN-GLOVE-001`, a facility has 240 boxes available. Its
average demand over the previous 30 complete days is 40 boxes per day, and its
configured replenishment lead time is 7 days. Estimated coverage is
`240 / 40 = 6` days. Because 6 is less than 7, the rule marks it `at_risk`.
These figures are invented for demonstration and are not medical guidance.

## Minimum data

All quantities for a product use the same explicitly defined unit. All dates
and timestamps are in UTC. Use synthetic records only for this first scenario.

| Concept | Proposed fields | Purpose |
| --- | --- | --- |
| Product | `id`, `item_code` (unique), `name`, `unit` | Identify the product and the unit being counted. |
| Facility | `id`, `name` | Identify where stock and demand apply. |
| Inventory | `id`, `product_id`, `facility_id`, `quantity`, `updated_at` | Latest available stock for one product at one facility; one current row per product and facility. |
| Daily demand | `id`, `product_id`, `facility_id`, `demand_date`, `quantity` | Daily units consumed; one row per product, facility, and date. |
| Replenishment policy | `product_id`, `facility_id`, `lead_time_days` | Configured lead time used as the risk threshold, not a prediction. |

Quantities and lead time must be non-negative; references must point to existing
products and facilities. `updated_at` must change when inventory changes.
Daily demand records need explicit zero-quantity days, so missing data is not
mistaken for zero demand.

## First detection rule

For each product and facility, evaluate against an explicit UTC `as_of` time:

1. Require an inventory row, a replenishment policy, and all 30 daily demand
   rows for the 30 complete UTC days before the `as_of` date. If anything is
   missing, return `insufficient_data` and identify what is missing.
2. Calculate average daily demand as the sum of the 30 quantities divided by 30.
3. If average daily demand is zero, return `no_demand` with coverage set to null.
4. Otherwise, calculate coverage as current quantity divided by average daily
   demand. Return `at_risk` when coverage is strictly less than lead time;
   otherwise return `not_at_risk`. Compare unrounded values; display rounding is
   separate from the decision.

The result should expose product, facility, current quantity, demand window,
average daily demand, estimated coverage, lead time, status and evaluation time.
It is a simple screening rule: it does not account for incoming shipments,
supplier delays, safety stock, seasonality or future demand changes.

## Relationship to the current repository

- `docker/postgres/init.sql` currently contains a single synthetic `inventory`
  table with `id`, `item_code`, `quantity` and `updated_at`; it has no facility
  or demand history yet.
- `jobs/extract_inventory.py` extracts that current table into NDJSON. It does
  not load a target database or evaluate shortage risk.
- The FastAPI v1 router exists but has no business endpoints yet.

These are planned changes to the data model, not claims about current behavior.
An implementation should define how the existing inventory rows map to products
and a facility before changing the extractor contract.

## Acceptance criteria for the first implementation

- A reproducible synthetic dataset covers at least `at_risk`, `not_at_risk`,
  `no_demand`, and `insufficient_data` cases.
- The rule is a deterministic function of its inputs and explicit `as_of` time.
- Tests check the example, threshold equality, zero demand, missing demand days,
  and invalid input values.
- An API response includes the inputs and result needed to explain the decision.
- Documentation distinguishes this screening rule from a validated forecast or
  a production healthcare decision system.

## Later stages

After the first scenario works, extend it with supplier and shipment data,
historical validation, demand forecasting, retrieved public evidence, agent
workflows, human approval of simulated actions, and operational monitoring.
