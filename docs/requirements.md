# Commerce360 Technical Documentation

- [Architecture](architecture.md)
- [Database Design](database_design.md)
- [Data Dictionary](data_dictionary.md)
- [Data Sources](data_sources.md)
- [User Guide](user_guide.md)

## Functional Requirements Summary
1. Multi-industry coverage: Food Delivery, Quick Commerce, E-Commerce, Mobility (15 companies total; peer comparisons strictly within industry).
2. Category Intelligence with standardized `Industry -> Category -> Subcategory` taxonomy and configurable Category Demand Index (0-100).
3. Geographic Intelligence covering all 28 States + 8 Union Territories with minimum sample size (`MIN_REGION_SAMPLE_SIZE=30`) flags.
4. 30-minute automated refresh pipeline (`:00` and `:30` IST) via APScheduler or GitHub Actions cron.
5. Honest data classification (`data_class`) on every fact record and UI view.
6. Grounded AI Analyst using whitelisted read-only analytics functions (zero free-form LLM SQL).
