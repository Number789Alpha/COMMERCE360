# Commerce360 Data Dictionary

| Table | Key Columns | Description |
|---|---|---|
| `industries` | `id`, `name`, `slug` | 4 commerce verticals |
| `companies` | `id`, `industry_id`, `name`, `accent_color`, `primary_data_class` | 15 tracked platforms |
| `categories` / `subcategories` | `id`, `industry_id`, `name` | Standard consumer taxonomy |
| `category_mapping` | `source_system`, `source_label`, `category_id` | Source-to-standard mapping table |
| `locations` | `state_name`, `state_code`, `location_type`, `city_name`, `min_sample_threshold` | 28 States + 8 UTs + cities |
| `orders` / `rides` | `order_ref`/`ride_ref`, `company_id`, `location_id`, `category_id`, `customer_anon_id`, `net_amount`, `data_class` | Core fact transactions |
| `daily_kpi_snapshots` | `snapshot_date`, `company_id`, `total_orders`, `net_revenue`, `aov` | Immutable daily rollups |
| `experiments` / `experiment_events` | `primary_metric`, `converted`, `contribution_value` | A/B Testing Laboratory records |
| `refresh_history` / `ingestion_logs` / `data_quality_results` | `run_id`, `status`, `passed`, `metric_value` | 30-min automation & data quality audit |
