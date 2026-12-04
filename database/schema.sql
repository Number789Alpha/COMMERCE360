-- Commerce360 MySQL 8.0 Database Schema
-- Rules: primary & foreign keys, unique constraints, indexes, timestamps,
-- shared dimensions, data_class on every fact/record table.

CREATE DATABASE IF NOT EXISTS commerce360 CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE commerce360;

-- =========================================================================
-- 1. MASTER & DIMENSION TABLES
-- =========================================================================

CREATE TABLE IF NOT EXISTS industries (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(64) NOT NULL UNIQUE,
    slug VARCHAR(64) NOT NULL UNIQUE,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS companies (
    id INT AUTO_INCREMENT PRIMARY KEY,
    industry_id INT NOT NULL,
    name VARCHAR(100) NOT NULL UNIQUE,
    slug VARCHAR(100) NOT NULL UNIQUE,
    accent_color VARCHAR(16) NOT NULL DEFAULT '#4F8CFF',
    logo_path VARCHAR(255),
    primary_data_class VARCHAR(32) NOT NULL DEFAULT 'SYNTHETIC_DATA',
    coverage_note TEXT,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_companies_industry FOREIGN KEY (industry_id) REFERENCES industries(id),
    INDEX idx_companies_industry (industry_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS platforms (
    id INT AUTO_INCREMENT PRIMARY KEY,
    company_id INT NOT NULL,
    name VARCHAR(100) NOT NULL,
    platform_type VARCHAR(50) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_platforms_company FOREIGN KEY (company_id) REFERENCES companies(id),
    UNIQUE KEY uq_platform_company_name (company_id, name)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS categories (
    id INT AUTO_INCREMENT PRIMARY KEY,
    industry_id INT NOT NULL,
    name VARCHAR(100) NOT NULL,
    slug VARCHAR(100) NOT NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_categories_industry FOREIGN KEY (industry_id) REFERENCES industries(id),
    UNIQUE KEY uq_category_industry_name (industry_id, name),
    INDEX idx_categories_industry (industry_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS subcategories (
    id INT AUTO_INCREMENT PRIMARY KEY,
    category_id INT NOT NULL,
    name VARCHAR(100) NOT NULL,
    slug VARCHAR(100) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_subcategories_category FOREIGN KEY (category_id) REFERENCES categories(id),
    UNIQUE KEY uq_subcat_cat_name (category_id, name)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS category_mapping (
    id INT AUTO_INCREMENT PRIMARY KEY,
    industry_id INT NOT NULL,
    source_system VARCHAR(100) NOT NULL,
    source_label VARCHAR(160) NOT NULL,
    category_id INT NOT NULL,
    subcategory_id INT NULL,
    confidence DECIMAL(5,2) NOT NULL DEFAULT 1.00,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_catmap_industry FOREIGN KEY (industry_id) REFERENCES industries(id),
    CONSTRAINT fk_catmap_category FOREIGN KEY (category_id) REFERENCES categories(id),
    CONSTRAINT fk_catmap_subcategory FOREIGN KEY (subcategory_id) REFERENCES subcategories(id),
    UNIQUE KEY uq_catmap_source (industry_id, source_system, source_label)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS locations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    state_name VARCHAR(100) NOT NULL,
    state_code VARCHAR(10) NOT NULL,
    location_type VARCHAR(24) NOT NULL DEFAULT 'State', -- State or Union Territory
    region VARCHAR(32) NOT NULL, -- North, South, East, West, Central, Northeast
    city_name VARCHAR(100) NULL,
    district_name VARCHAR(100) NULL,
    city_tier VARCHAR(16) DEFAULT 'Tier 2',
    latitude DECIMAL(9,6) NULL,
    longitude DECIMAL(9,6) NULL,
    min_sample_threshold INT NOT NULL DEFAULT 30,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_location_state_city (state_name, city_name),
    INDEX idx_locations_state (state_name),
    INDEX idx_locations_city (city_name)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS data_sources (
    id INT AUTO_INCREMENT PRIMARY KEY,
    source_key VARCHAR(100) NOT NULL UNIQUE,
    name VARCHAR(160) NOT NULL,
    source_type VARCHAR(48) NOT NULL, -- dataset, simulator, replay, public_api, webhook
    data_class VARCHAR(32) NOT NULL,
    url_or_ref TEXT,
    refresh_frequency VARCHAR(64) DEFAULT '30 minutes',
    status VARCHAR(32) DEFAULT 'Active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS source_records (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    data_source_id INT NOT NULL,
    external_record_id VARCHAR(128) NOT NULL,
    entity_type VARCHAR(64) NOT NULL,
    data_class VARCHAR(32) NOT NULL,
    payload_hash VARCHAR(64) NOT NULL,
    ingested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_srcrec_source FOREIGN KEY (data_source_id) REFERENCES data_sources(id),
    UNIQUE KEY uq_source_external (data_source_id, entity_type, external_record_id)
) ENGINE=InnoDB;

-- =========================================================================
-- 2. TRANSACTION & ENTITY TABLES
-- =========================================================================

CREATE TABLE IF NOT EXISTS restaurants (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    company_id INT NOT NULL,
    location_id INT NOT NULL,
    external_id VARCHAR(100),
    name VARCHAR(200) NOT NULL,
    cuisine_raw VARCHAR(255),
    category_id INT NULL,
    avg_cost_for_two DECIMAL(10,2),
    rating DECIMAL(3,2),
    rating_count INT DEFAULT 0,
    data_class VARCHAR(32) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_rest_company FOREIGN KEY (company_id) REFERENCES companies(id),
    CONSTRAINT fk_rest_location FOREIGN KEY (location_id) REFERENCES locations(id),
    CONSTRAINT fk_rest_category FOREIGN KEY (category_id) REFERENCES categories(id),
    INDEX idx_rest_company_loc (company_id, location_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS products (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    company_id INT NOT NULL,
    category_id INT NOT NULL,
    subcategory_id INT NULL,
    external_id VARCHAR(100),
    name VARCHAR(255) NOT NULL,
    source_category_label VARCHAR(160),
    brand VARCHAR(120),
    mrp DECIMAL(10,2),
    selling_price DECIMAL(10,2),
    discount_pct DECIMAL(5,2) DEFAULT 0,
    rating DECIMAL(3,2),
    stock_status VARCHAR(32) DEFAULT 'in_stock',
    data_class VARCHAR(32) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_prod_company FOREIGN KEY (company_id) REFERENCES companies(id),
    CONSTRAINT fk_prod_category FOREIGN KEY (category_id) REFERENCES categories(id),
    CONSTRAINT fk_prod_subcat FOREIGN KEY (subcategory_id) REFERENCES subcategories(id),
    INDEX idx_prod_company_cat (company_id, category_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS drivers (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    company_id INT NOT NULL,
    location_id INT NOT NULL,
    driver_code VARCHAR(64) NOT NULL UNIQUE,
    vehicle_type VARCHAR(64) NOT NULL,
    rating DECIMAL(3,2) DEFAULT 4.70,
    is_active BOOLEAN DEFAULT TRUE,
    data_class VARCHAR(32) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_drv_company FOREIGN KEY (company_id) REFERENCES companies(id),
    CONSTRAINT fk_drv_location FOREIGN KEY (location_id) REFERENCES locations(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS orders (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    order_ref VARCHAR(80) NOT NULL UNIQUE,
    industry_id INT NOT NULL,
    company_id INT NOT NULL,
    location_id INT NOT NULL,
    category_id INT NOT NULL,
    subcategory_id INT NULL,
    customer_anon_id VARCHAR(64) NOT NULL,
    order_timestamp DATETIME NOT NULL,
    order_date DATE NOT NULL,
    gross_amount DECIMAL(12,2) NOT NULL,
    discount_amount DECIMAL(12,2) NOT NULL DEFAULT 0,
    net_amount DECIMAL(12,2) NOT NULL,
    delivery_fee DECIMAL(10,2) NOT NULL DEFAULT 0,
    platform_commission DECIMAL(10,2) NOT NULL DEFAULT 0,
    payment_method VARCHAR(32) DEFAULT 'UPI',
    order_status VARCHAR(40) NOT NULL,
    is_cancelled BOOLEAN NOT NULL DEFAULT FALSE,
    is_returned BOOLEAN NOT NULL DEFAULT FALSE,
    rating DECIMAL(3,2) NULL,
    delivery_minutes DECIMAL(6,2) NULL,
    is_new_customer BOOLEAN NOT NULL DEFAULT FALSE,
    data_class VARCHAR(32) NOT NULL,
    source_id INT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_ord_industry FOREIGN KEY (industry_id) REFERENCES industries(id),
    CONSTRAINT fk_ord_company FOREIGN KEY (company_id) REFERENCES companies(id),
    CONSTRAINT fk_ord_location FOREIGN KEY (location_id) REFERENCES locations(id),
    CONSTRAINT fk_ord_category FOREIGN KEY (category_id) REFERENCES categories(id),
    CONSTRAINT fk_ord_subcat FOREIGN KEY (subcategory_id) REFERENCES subcategories(id),
    INDEX idx_ord_date_company (order_date, company_id),
    INDEX idx_ord_loc_cat (location_id, category_id),
    INDEX idx_ord_cust (customer_anon_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS order_items (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    order_id BIGINT NOT NULL,
    product_id BIGINT NULL,
    item_name VARCHAR(255) NOT NULL,
    quantity INT NOT NULL DEFAULT 1,
    unit_price DECIMAL(10,2) NOT NULL,
    line_total DECIMAL(12,2) NOT NULL,
    data_class VARCHAR(32) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_oi_order FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
    CONSTRAINT fk_oi_product FOREIGN KEY (product_id) REFERENCES products(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS order_status_events (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    order_ref VARCHAR(80) NOT NULL,
    industry_id INT NOT NULL,
    company_id INT NOT NULL,
    status VARCHAR(48) NOT NULL,
    event_timestamp DATETIME NOT NULL,
    notes VARCHAR(255),
    data_class VARCHAR(32) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_ose_industry FOREIGN KEY (industry_id) REFERENCES industries(id),
    CONSTRAINT fk_ose_company FOREIGN KEY (company_id) REFERENCES companies(id),
    INDEX idx_ose_ref_ts (order_ref, event_timestamp)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS deliveries (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    order_id BIGINT NOT NULL UNIQUE,
    promised_minutes INT,
    actual_minutes DECIMAL(6,2),
    distance_km DECIMAL(6,2),
    on_time BOOLEAN,
    data_class VARCHAR(32) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_del_order FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS rides (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    ride_ref VARCHAR(80) NOT NULL UNIQUE,
    company_id INT NOT NULL,
    location_id INT NOT NULL,
    category_id INT NOT NULL,
    driver_id BIGINT NULL,
    customer_anon_id VARCHAR(64) NOT NULL,
    ride_timestamp DATETIME NOT NULL,
    ride_date DATE NOT NULL,
    distance_km DECIMAL(8,2) NOT NULL,
    duration_minutes DECIMAL(8,2) NOT NULL,
    surge_multiplier DECIMAL(4,2) DEFAULT 1.00,
    fare_amount DECIMAL(10,2) NOT NULL,
    discount_amount DECIMAL(10,2) DEFAULT 0,
    net_fare DECIMAL(10,2) NOT NULL,
    ride_status VARCHAR(40) NOT NULL,
    is_cancelled BOOLEAN NOT NULL DEFAULT FALSE,
    rating DECIMAL(3,2) NULL,
    data_class VARCHAR(32) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_ride_company FOREIGN KEY (company_id) REFERENCES companies(id),
    CONSTRAINT fk_ride_location FOREIGN KEY (location_id) REFERENCES locations(id),
    CONSTRAINT fk_ride_category FOREIGN KEY (category_id) REFERENCES categories(id),
    CONSTRAINT fk_ride_driver FOREIGN KEY (driver_id) REFERENCES drivers(id),
    INDEX idx_ride_date_company (ride_date, company_id),
    INDEX idx_ride_loc_cat (location_id, category_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS ride_status_events (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    ride_ref VARCHAR(80) NOT NULL,
    company_id INT NOT NULL,
    status VARCHAR(48) NOT NULL,
    event_timestamp DATETIME NOT NULL,
    notes VARCHAR(255),
    data_class VARCHAR(32) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_rse_company FOREIGN KEY (company_id) REFERENCES companies(id),
    INDEX idx_rse_ref_ts (ride_ref, event_timestamp)
) ENGINE=InnoDB;

-- =========================================================================
-- 3. ANALYTICS & EXTERNAL FEATURE TABLES
-- =========================================================================

CREATE TABLE IF NOT EXISTS weather_observations (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    location_id INT NOT NULL,
    obs_date DATE NOT NULL,
    obs_hour INT NOT NULL DEFAULT 12,
    temperature_c DECIMAL(5,2),
    precipitation_mm DECIMAL(6,2),
    weather_code INT,
    is_rainy BOOLEAN DEFAULT FALSE,
    data_class VARCHAR(32) NOT NULL DEFAULT 'PUBLIC_DATA',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_weather_loc FOREIGN KEY (location_id) REFERENCES locations(id),
    UNIQUE KEY uq_weather_loc_dt (location_id, obs_date, obs_hour)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS indian_holidays (
    id INT AUTO_INCREMENT PRIMARY KEY,
    holiday_date DATE NOT NULL UNIQUE,
    holiday_name VARCHAR(160) NOT NULL,
    data_class VARCHAR(32) NOT NULL DEFAULT 'PUBLIC_DATA',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS daily_kpi_snapshots (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    snapshot_date DATE NOT NULL,
    industry_id INT NOT NULL,
    company_id INT NOT NULL,
    location_id INT NULL,
    total_orders INT NOT NULL DEFAULT 0,
    gross_revenue DECIMAL(14,2) NOT NULL DEFAULT 0,
    net_revenue DECIMAL(14,2) NOT NULL DEFAULT 0,
    aov DECIMAL(10,2) NOT NULL DEFAULT 0,
    avg_rating DECIMAL(3,2) NULL,
    cancellation_return_rate DECIMAL(6,4) DEFAULT 0,
    repeat_rate DECIMAL(6,4) DEFAULT 0,
    avg_delivery_or_eta_min DECIMAL(6,2) NULL,
    data_class VARCHAR(32) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_dks_industry FOREIGN KEY (industry_id) REFERENCES industries(id),
    CONSTRAINT fk_dks_company FOREIGN KEY (company_id) REFERENCES companies(id),
    CONSTRAINT fk_dks_location FOREIGN KEY (location_id) REFERENCES locations(id),
    UNIQUE KEY uq_dks_key (snapshot_date, company_id, location_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS category_performance (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    period_date DATE NOT NULL,
    industry_id INT NOT NULL,
    company_id INT NOT NULL,
    category_id INT NOT NULL,
    location_id INT NULL,
    total_orders INT NOT NULL DEFAULT 0,
    revenue DECIMAL(14,2) NOT NULL DEFAULT 0,
    order_share_pct DECIMAL(6,2) DEFAULT 0,
    aov DECIMAL(10,2) DEFAULT 0,
    growth_rate_pct DECIMAL(7,2) DEFAULT 0,
    repeat_rate_pct DECIMAL(6,2) DEFAULT 0,
    avg_rating DECIMAL(3,2) DEFAULT 4.00,
    return_cancel_rate_pct DECIMAL(6,2) DEFAULT 0,
    contribution_margin_pct DECIMAL(6,2) DEFAULT 0,
    demand_index DECIMAL(6,2) DEFAULT 0,
    data_class VARCHAR(32) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_cp_industry FOREIGN KEY (industry_id) REFERENCES industries(id),
    CONSTRAINT fk_cp_company FOREIGN KEY (company_id) REFERENCES companies(id),
    CONSTRAINT fk_cp_category FOREIGN KEY (category_id) REFERENCES categories(id),
    INDEX idx_cp_period_ind (period_date, industry_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS company_performance (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    period_date DATE NOT NULL,
    industry_id INT NOT NULL,
    company_id INT NOT NULL,
    pricing_score DECIMAL(5,2),
    delivery_speed_score DECIMAL(5,2),
    availability_score DECIMAL(5,2),
    rating_score DECIMAL(5,2),
    offers_score DECIMAL(5,2),
    coverage_score DECIMAL(5,2),
    transactions_score DECIMAL(5,2),
    retention_score DECIMAL(5,2),
    marketing_efficiency_score DECIMAL(5,2),
    financial_contribution_score DECIMAL(5,2),
    data_class VARCHAR(32) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_compp_ind FOREIGN KEY (industry_id) REFERENCES industries(id),
    CONSTRAINT fk_compp_comp FOREIGN KEY (company_id) REFERENCES companies(id),
    UNIQUE KEY uq_compp_date (period_date, company_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS marketing_campaigns (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    company_id INT NOT NULL,
    category_id INT NULL,
    campaign_name VARCHAR(160) NOT NULL,
    channel VARCHAR(64) NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NULL,
    budget DECIMAL(14,2) NOT NULL,
    data_class VARCHAR(32) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_mc_company FOREIGN KEY (company_id) REFERENCES companies(id),
    CONSTRAINT fk_mc_category FOREIGN KEY (category_id) REFERENCES categories(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS campaign_metrics (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    campaign_id INT NOT NULL,
    metric_date DATE NOT NULL,
    impressions INT NOT NULL DEFAULT 0,
    clicks INT NOT NULL DEFAULT 0,
    conversions INT NOT NULL DEFAULT 0,
    spend DECIMAL(12,2) NOT NULL DEFAULT 0,
    attributed_revenue DECIMAL(14,2) NOT NULL DEFAULT 0,
    incremental_revenue DECIMAL(14,2) NOT NULL DEFAULT 0,
    new_customers INT NOT NULL DEFAULT 0,
    repeat_orders INT NOT NULL DEFAULT 0,
    data_class VARCHAR(32) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_cm_campaign FOREIGN KEY (campaign_id) REFERENCES marketing_campaigns(id) ON DELETE CASCADE,
    UNIQUE KEY uq_cm_camp_date (campaign_id, metric_date)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS cost_records (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    company_id INT NOT NULL,
    category_id INT NULL,
    record_date DATE NOT NULL,
    cost_scope VARCHAR(32) NOT NULL DEFAULT 'restaurant_unit', -- restaurant_unit or platform_estimate
    cogs_or_food_cost DECIMAL(12,2) NOT NULL DEFAULT 0,
    packaging_cost DECIMAL(12,2) NOT NULL DEFAULT 0,
    platform_fee DECIMAL(12,2) NOT NULL DEFAULT 0,
    promo_discount_cost DECIMAL(12,2) NOT NULL DEFAULT 0,
    delivery_logistics_cost DECIMAL(12,2) NOT NULL DEFAULT 0,
    other_variable_cost DECIMAL(12,2) NOT NULL DEFAULT 0,
    tag_status VARCHAR(24) NOT NULL DEFAULT 'estimated', -- actual, estimated, assumed
    data_class VARCHAR(32) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_cr_company FOREIGN KEY (company_id) REFERENCES companies(id),
    CONSTRAINT fk_cr_category FOREIGN KEY (category_id) REFERENCES categories(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS profitability_snapshots (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    period_date DATE NOT NULL,
    company_id INT NOT NULL,
    category_id INT NULL,
    gross_revenue DECIMAL(14,2) NOT NULL,
    net_revenue DECIMAL(14,2) NOT NULL,
    gross_margin_pct DECIMAL(6,2) NOT NULL,
    contribution_margin DECIMAL(14,2) NOT NULL,
    contribution_margin_pct DECIMAL(6,2) NOT NULL,
    marketing_roi DECIMAL(8,2) NOT NULL,
    cost_per_order DECIMAL(10,2) NOT NULL,
    tag_status VARCHAR(24) NOT NULL DEFAULT 'estimated',
    data_class VARCHAR(32) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_ps_company FOREIGN KEY (company_id) REFERENCES companies(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS customer_metrics (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    customer_anon_id VARCHAR(64) NOT NULL,
    industry_id INT NOT NULL,
    company_id INT NOT NULL,
    recency_days INT NOT NULL,
    frequency INT NOT NULL,
    monetary_value DECIMAL(12,2) NOT NULL,
    rfm_segment VARCHAR(48) NOT NULL,
    cluster_id INT NOT NULL,
    predicted_clv DECIMAL(12,2) NOT NULL,
    churn_risk DECIMAL(5,4) NOT NULL,
    data_class VARCHAR(32) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_custm_industry FOREIGN KEY (industry_id) REFERENCES industries(id),
    CONSTRAINT fk_custm_company FOREIGN KEY (company_id) REFERENCES companies(id),
    UNIQUE KEY uq_custm_id_comp (customer_anon_id, company_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS forecasts (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    industry_id INT NOT NULL,
    company_id INT NULL,
    category_id INT NULL,
    location_id INT NULL,
    model_name VARCHAR(64) NOT NULL,
    forecast_date DATE NOT NULL,
    predicted_value DECIMAL(14,2) NOT NULL,
    lower_80 DECIMAL(14,2) NOT NULL,
    upper_80 DECIMAL(14,2) NOT NULL,
    lower_95 DECIMAL(14,2) NOT NULL,
    upper_95 DECIMAL(14,2) NOT NULL,
    horizon_days INT NOT NULL,
    training_start DATE NOT NULL,
    training_end DATE NOT NULL,
    data_class VARCHAR(32) NOT NULL DEFAULT 'ESTIMATED_METRIC',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_fc_industry FOREIGN KEY (industry_id) REFERENCES industries(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS forecast_evaluations (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    industry_id INT NOT NULL,
    company_id INT NULL,
    model_name VARCHAR(64) NOT NULL,
    mae DECIMAL(12,4) NOT NULL,
    rmse DECIMAL(12,4) NOT NULL,
    mape DECIMAL(8,4) NOT NULL,
    smape DECIMAL(8,4) NOT NULL,
    eval_date DATE NOT NULL,
    data_class VARCHAR(32) NOT NULL DEFAULT 'ESTIMATED_METRIC',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- =========================================================================
-- 4. EXPERIMENTS (A/B TESTING LAB)
-- =========================================================================

CREATE TABLE IF NOT EXISTS experiments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(160) NOT NULL UNIQUE,
    industry_id INT NOT NULL,
    company_id INT NOT NULL,
    hypothesis TEXT NOT NULL,
    primary_metric VARCHAR(64) NOT NULL DEFAULT 'contribution_per_customer',
    status VARCHAR(32) NOT NULL DEFAULT 'running',
    start_date DATE NOT NULL,
    planned_days INT NOT NULL DEFAULT 14,
    alpha DECIMAL(5,4) NOT NULL DEFAULT 0.0500,
    power DECIMAL(5,4) NOT NULL DEFAULT 0.8000,
    data_class VARCHAR(32) NOT NULL DEFAULT 'SYNTHETIC_DATA',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_exp_industry FOREIGN KEY (industry_id) REFERENCES industries(id),
    CONSTRAINT fk_exp_company FOREIGN KEY (company_id) REFERENCES companies(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS experiment_variants (
    id INT AUTO_INCREMENT PRIMARY KEY,
    experiment_id INT NOT NULL,
    variant_name VARCHAR(64) NOT NULL,
    is_control BOOLEAN NOT NULL DEFAULT FALSE,
    traffic_split DECIMAL(5,4) NOT NULL DEFAULT 0.5000,
    description VARCHAR(255),
    CONSTRAINT fk_ev_exp FOREIGN KEY (experiment_id) REFERENCES experiments(id) ON DELETE CASCADE,
    UNIQUE KEY uq_ev_name (experiment_id, variant_name)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS experiment_assignments (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    experiment_id INT NOT NULL,
    variant_id INT NOT NULL,
    customer_anon_id VARCHAR(64) NOT NULL,
    assigned_at DATETIME NOT NULL,
    data_class VARCHAR(32) NOT NULL DEFAULT 'SYNTHETIC_DATA',
    CONSTRAINT fk_ea_exp FOREIGN KEY (experiment_id) REFERENCES experiments(id) ON DELETE CASCADE,
    CONSTRAINT fk_ea_var FOREIGN KEY (variant_id) REFERENCES experiment_variants(id) ON DELETE CASCADE,
    UNIQUE KEY uq_ea_cust (experiment_id, customer_anon_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS experiment_events (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    experiment_id INT NOT NULL,
    variant_id INT NOT NULL,
    customer_anon_id VARCHAR(64) NOT NULL,
    converted BOOLEAN NOT NULL DEFAULT FALSE,
    order_value DECIMAL(12,2) NOT NULL DEFAULT 0,
    contribution_value DECIMAL(12,2) NOT NULL DEFAULT 0,
    event_timestamp DATETIME NOT NULL,
    data_class VARCHAR(32) NOT NULL DEFAULT 'SYNTHETIC_DATA',
    CONSTRAINT fk_ee_exp FOREIGN KEY (experiment_id) REFERENCES experiments(id) ON DELETE CASCADE,
    CONSTRAINT fk_ee_var FOREIGN KEY (variant_id) REFERENCES experiment_variants(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS experiment_results (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    experiment_id INT NOT NULL,
    p_value DECIMAL(10,6) NOT NULL,
    ci_low DECIMAL(12,4) NOT NULL,
    ci_high DECIMAL(12,4) NOT NULL,
    winner_variant VARCHAR(64),
    is_significant BOOLEAN NOT NULL,
    practical_impact_notes TEXT,
    computed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_er_exp FOREIGN KEY (experiment_id) REFERENCES experiments(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- =========================================================================
-- 5. SYSTEM, QUALITY, AUTOMATION & AI LOGS
-- =========================================================================

CREATE TABLE IF NOT EXISTS ingestion_logs (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    data_source_id INT NULL,
    job_name VARCHAR(120) NOT NULL,
    status VARCHAR(32) NOT NULL,
    records_read INT NOT NULL DEFAULT 0,
    records_inserted INT NOT NULL DEFAULT 0,
    records_updated INT NOT NULL DEFAULT 0,
    records_rejected INT NOT NULL DEFAULT 0,
    message TEXT,
    started_at DATETIME NOT NULL,
    finished_at DATETIME NULL,
    CONSTRAINT fk_il_source FOREIGN KEY (data_source_id) REFERENCES data_sources(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS data_quality_results (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    ingestion_log_id BIGINT NULL,
    table_name VARCHAR(80) NOT NULL,
    check_name VARCHAR(80) NOT NULL,
    passed BOOLEAN NOT NULL,
    metric_value DECIMAL(12,4),
    threshold_value DECIMAL(12,4),
    details TEXT,
    checked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_dqr_log FOREIGN KEY (ingestion_log_id) REFERENCES ingestion_logs(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS refresh_history (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    run_id VARCHAR(64) NOT NULL UNIQUE,
    trigger_type VARCHAR(32) NOT NULL DEFAULT 'scheduled',
    status VARCHAR(32) NOT NULL,
    sources_succeeded INT NOT NULL DEFAULT 0,
    sources_failed INT NOT NULL DEFAULT 0,
    started_at DATETIME NOT NULL,
    finished_at DATETIME NULL,
    next_scheduled_at DATETIME NULL,
    summary TEXT
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS model_registry (
    id INT AUTO_INCREMENT PRIMARY KEY,
    model_name VARCHAR(80) NOT NULL,
    model_type VARCHAR(48) NOT NULL,
    version VARCHAR(32) NOT NULL,
    parameters_json TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_model_ver (model_name, version)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS chatbot_queries (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    question_hash VARCHAR(64) NOT NULL,
    intent VARCHAR(64) NOT NULL,
    extracted_entities_json TEXT,
    whitelisted_fn VARCHAR(100),
    response_status VARCHAR(32) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS report_history (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    report_name VARCHAR(160) NOT NULL,
    report_format VARCHAR(16) NOT NULL,
    period_label VARCHAR(64),
    file_path VARCHAR(255),
    generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;
