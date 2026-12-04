# Database Design & Data Dictionary

See `database/schema.sql` for full MySQL 8.0 DDL across 5 table groups:
1. **Master Dimensions**: `industries`, `companies`, `platforms`, `categories`, `subcategories`, `category_mapping`, `locations` (28 States + 8 UTs), `data_sources`, `source_records`.
2. **Transactions**: `restaurants`, `products`, `drivers`, `orders`, `order_items`, `order_status_events`, `deliveries`, `rides`, `ride_status_events`.
3. **Analytics & External Features**: `weather_observations`, `indian_holidays`, `daily_kpi_snapshots`, `category_performance`, `company_performance`, `marketing_campaigns`, `campaign_metrics`, `cost_records`, `profitability_snapshots`, `customer_metrics`, `forecasts`, `forecast_evaluations`.
4. **Experiments**: `experiments`, `experiment_variants`, `experiment_assignments`, `experiment_events`, `experiment_results`.
5. **System & Governance**: `ingestion_logs`, `data_quality_results`, `refresh_history`, `model_registry`, `chatbot_queries`, `report_history`.

Every fact table stores `data_class`, `created_at`, and `updated_at`.
