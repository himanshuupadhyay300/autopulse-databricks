# AutoPulse data contracts

A data contract is the agreement between a source system and the data platform: file location, naming, format, columns, types, keys and rules. Bronze ingestion, DQ checks and the failure scenarios are all tested against this document. The generator (`pipeline/01_data_generator/01_generate_day`) enforces the same column lists in its `SCHEMAS` / `CONTRACT` cell.

## Common rules
| Rule | Value |
| --- | --- |
| Root | `abfss://landing@carsynstorageaccount.dfs.core.windows.net/autopulse/` |
| Folder | `<source_system>/<entity>/load_date=YYYY-MM-DD/` |
| File name | `<entity>_YYYYMMDD_HHmmss.<ext>` (no colons; HHmmss = batch time, UTC) |
| Time zone | All timestamps UTC |
| CSV | Header row, comma delimiter, timestamps `yyyy-MM-dd HH:mm:ss` |
| JSON | One object per line (JSON Lines), timestamps `yyyy-MM-ddTHH:mm:ssZ`, nulls written explicitly |
| Parquet | Snappy, schema embedded |
| Change detection | `updated_at` (or `event_ts`) is the sequence column for MERGE / SCD2 / dedup |
| Hidden paths | Folders or files starting with `_` (e.g. `_staging`) are not data |

## Day 1 baseline volumes
| Entity | Source | Format | Files/day | Day 1 rows | Arrival |
| --- | --- | --- | --- | --- | --- |
| dealers | dms | csv | 1 (02:00) | 200 full, then about 2 changed rows/day | Daily changes |
| customers | dms | csv | 1 (02:00) | 20,000 full, then 100 new + 50 changed/day | Daily changes |
| vehicles | mes | parquet | 1 (03:00) | 13,000 (grows 600/day) | Daily full snapshot |
| sales_orders | dms | csv | up to 24 (hh:59:59) | 926 lines / 565 orders | Hourly |
| warranty_claims | warranty | json | 1 (23:59) | 198 (180-220/day) | Daily |
| telematics_events | telematics | json | 12 (every 2 h) | 120,000 | Micro-batches |

---

## dealers (dms, csv) - SCD Type 2 in silver
Key: `dealer_id`. Tracked for history: `dealer_name`, `city`, `state`, `region`, `dealer_tier`.

| Column | Type | Description / rule |
| --- | --- | --- |
| dealer_id | string | `D0001`-`D0200`, not null, unique per file |
| dealer_name | string | Display name |
| city / state / region | string | region in North, South, East, West |
| dealer_tier | string | Platinum, Gold, Silver |
| opened_date | date | Dealer opening date |
| is_active | boolean | |
| updated_at | timestamp | Sequence column |

## customers (dms, csv) - SCD Type 2 in silver, contains PII
Key: `customer_id`. PII: `email`, `phone` (masked in governance module).

| Column | Type | Description / rule |
| --- | --- | --- |
| customer_id | string | `C0000001`..., not null |
| full_name | string | |
| email | string | Must match `^[^@]+@[^@]+\.[^@]+$` (warn) |
| phone | string | `+91-9XXXXXXXXX` |
| city / state | string | |
| customer_segment | string | Retail, Fleet, Corporate |
| created_at | timestamp | |
| updated_at | timestamp | Sequence column |

## vehicles (mes, parquet) - SCD Type 1 MERGE
Key: `vin`. Each file is a full snapshot at the start of the day.

| Column | Type | Description / rule |
| --- | --- | --- |
| vin | string | Exactly 17 characters: `1AP` + model letter + powertrain letter + model year (2 digits) + plant letter + 9-digit serial |
| model | string | Pulse S, Pulse X, Volt E, Terra 4x4, Metro |
| model_year | int | 2015-2027 (warn outside) |
| trim | string | Base, Plus, Luxury |
| color | string | |
| powertrain | string | ICE, HYBRID, EV |
| plant_code | string | PNQ, CHN, SND |
| build_ts | timestamp | |
| msrp | double | USD |
| inventory_status | string | IN_STOCK, SOLD |
| updated_at | timestamp | Sequence column |

## sales_orders (dms, csv) - MERGE, late arrivals up to 3 days
Key: `order_id` + `order_line_no`. Line 1 is always the vehicle; lines 2-3 are optional add-ons.

| Column | Type | Description / rule |
| --- | --- | --- |
| order_id | string | `SO-YYYYMMDD-NNNNNN`, not null |
| order_line_no | int | 1..3 |
| order_ts / order_date | timestamp / date | |
| dealer_id | string | FK to dealers |
| customer_id | string | FK to customers |
| vin | string | FK to vehicles (vehicle being sold) |
| product_type | string | VEHICLE, ACCESSORY, EXTENDED_WARRANTY |
| product_code | string | e.g. `VEH-PULSE-S-PLUS`, `ACC-DASHCAM` |
| quantity | int | > 0 (quarantine) |
| unit_price | double | |
| discount_pct | double | 0-8 on vehicle lines |
| net_price | double | `quantity * unit_price * (1 - discount_pct/100)`, >= 0 (quarantine) |
| currency | string | USD |
| order_status | string | CREATED, CONFIRMED, CANCELLED (later: DELIVERED) |
| updated_at | timestamp | Sequence column |

## warranty_claims (warranty, json) - MERGE
Key: `claim_id`.

| Column | Type | Description / rule |
| --- | --- | --- |
| claim_id | string | `WC-YYYYMMDD-NNNNN`, not null |
| vin | string | FK to vehicles (sold vehicles only) |
| dealer_id | string | FK to dealers |
| claim_ts / claim_date | timestamp / date | |
| odometer_km | int | |
| fault_code | string | FK to dim_fault_code (10 codes) |
| component | string | Engine, Battery, Brakes ... |
| labor_hours | double | 0.5-8 |
| labor_cost | double | labor_hours * 95 |
| parts_cost | double | |
| total_claim_amount | double | labor_cost + parts_cost, >= 0 (quarantine) |
| claim_status | string | OPEN, APPROVED, REJECTED, PAID |
| updated_at | timestamp | Sequence column |

## telematics_events (telematics, json) - append, streaming
Key: `event_id` (dedupe within watermark of 10 minutes on `event_ts`).

| Column | Type | Description / rule |
| --- | --- | --- |
| event_id | string | md5 hash, unique |
| vin | string | Not null (quarantine); vehicles on the road |
| event_ts | timestamp | Event time (watermark column) |
| event_type | string | HEARTBEAT, TRIP_START, TRIP_END, CHARGING (EV/hybrid), FAULT |
| speed_kmph | double | 0-300 (warn) |
| odometer_km | double | |
| fuel_level_pct | double | null for EV |
| battery_soc_pct | double | null for ICE |
| engine_temp_c | double | null for EV |
| latitude / longitude | double | India bounding box |
| fault_code | string | Only for FAULT events |
| firmware_version | string | v3.2.1, v3.3.0 |

---

## Planned contract violations (scenario calendar)
These are injected later by `12_failure_scenarios`; bronze/silver must handle each without manual fixes.

| Day | Violation | Expected handling |
| --- | --- | --- |
| 5 | Schema drift: new column in sales_orders | `_rescued_data` / schema evolution |
| 7 | Corrupt JSON lines in warranty_claims | Rescued/quarantined, run does not fail |
| 9 | Duplicate rows in telematics | Dedup on `event_id` |
| 10 | Customer and dealer attribute changes | New SCD2 versions |
| 12 | Late sales_orders for day 9-11 | MERGE updates correct dates |
| 14 | Missing hourly sales files | Reconciliation flags the gap |
| 15 | Same file delivered twice | Auto Loader / file log prevents reload |
| 18 | Skewed dealer (one dealer = 40% of orders) | Skew lab |
| 20 | Bad UPDATE in silver | Time travel / RESTORE |
| Big day | About 10M telematics events | Performance and RCA labs |
