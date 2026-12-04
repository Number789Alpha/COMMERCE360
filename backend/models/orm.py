"""
SQLAlchemy ORM models mirroring database/schema.sql.
"""
from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)

from backend.database import Base


class Industry(Base):
    __tablename__ = "industries"
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(64), nullable=False, unique=True)
    slug = Column(String(64), nullable=False, unique=True)
    description = Column(Text)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class Company(Base):
    __tablename__ = "companies"
    id = Column(Integer, primary_key=True, autoincrement=True)
    industry_id = Column(Integer, ForeignKey("industries.id"), nullable=False, index=True)
    name = Column(String(100), nullable=False, unique=True)
    slug = Column(String(100), nullable=False, unique=True)
    accent_color = Column(String(16), nullable=False, default="#4F8CFF")
    logo_path = Column(String(255))
    primary_data_class = Column(String(32), nullable=False, default="SYNTHETIC_DATA")
    coverage_note = Column(Text)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class Platform(Base):
    __tablename__ = "platforms"
    __table_args__ = (UniqueConstraint("company_id", "name", name="uq_platform_company_name"),)
    id = Column(Integer, primary_key=True, autoincrement=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    name = Column(String(100), nullable=False)
    platform_type = Column(String(50), nullable=False)
    created_at = Column(DateTime, default=func.now())


class Category(Base):
    __tablename__ = "categories"
    __table_args__ = (UniqueConstraint("industry_id", "name", name="uq_category_industry_name"),)
    id = Column(Integer, primary_key=True, autoincrement=True)
    industry_id = Column(Integer, ForeignKey("industries.id"), nullable=False, index=True)
    name = Column(String(100), nullable=False)
    slug = Column(String(100), nullable=False)
    description = Column(Text)
    created_at = Column(DateTime, default=func.now())


class Subcategory(Base):
    __tablename__ = "subcategories"
    __table_args__ = (UniqueConstraint("category_id", "name", name="uq_subcat_cat_name"),)
    id = Column(Integer, primary_key=True, autoincrement=True)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)
    name = Column(String(100), nullable=False)
    slug = Column(String(100), nullable=False)
    created_at = Column(DateTime, default=func.now())


class CategoryMapping(Base):
    __tablename__ = "category_mapping"
    __table_args__ = (UniqueConstraint("industry_id", "source_system", "source_label", name="uq_catmap_source"),)
    id = Column(Integer, primary_key=True, autoincrement=True)
    industry_id = Column(Integer, ForeignKey("industries.id"), nullable=False)
    source_system = Column(String(100), nullable=False)
    source_label = Column(String(160), nullable=False)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)
    subcategory_id = Column(Integer, ForeignKey("subcategories.id"), nullable=True)
    confidence = Column(Float, nullable=False, default=1.0)
    created_at = Column(DateTime, default=func.now())


class Location(Base):
    __tablename__ = "locations"
    __table_args__ = (UniqueConstraint("state_name", "city_name", name="uq_location_state_city"),)
    id = Column(Integer, primary_key=True, autoincrement=True)
    state_name = Column(String(100), nullable=False, index=True)
    state_code = Column(String(10), nullable=False)
    location_type = Column(String(24), nullable=False, default="State")
    region = Column(String(32), nullable=False)
    city_name = Column(String(100), nullable=True, index=True)
    district_name = Column(String(100), nullable=True)
    city_tier = Column(String(16), default="Tier 2")
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    min_sample_threshold = Column(Integer, nullable=False, default=30)
    created_at = Column(DateTime, default=func.now())


class DataSource(Base):
    __tablename__ = "data_sources"
    id = Column(Integer, primary_key=True, autoincrement=True)
    source_key = Column(String(100), nullable=False, unique=True)
    name = Column(String(160), nullable=False)
    source_type = Column(String(48), nullable=False)
    data_class = Column(String(32), nullable=False)
    url_or_ref = Column(Text)
    refresh_frequency = Column(String(64), default="30 minutes")
    status = Column(String(32), default="Active")
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class SourceRecord(Base):
    __tablename__ = "source_records"
    __table_args__ = (UniqueConstraint("data_source_id", "entity_type", "external_record_id", name="uq_source_external"),)
    id = Column(Integer, primary_key=True, autoincrement=True)
    data_source_id = Column(Integer, ForeignKey("data_sources.id"), nullable=False)
    external_record_id = Column(String(128), nullable=False)
    entity_type = Column(String(64), nullable=False)
    data_class = Column(String(32), nullable=False)
    payload_hash = Column(String(64), nullable=False)
    ingested_at = Column(DateTime, default=func.now())


class Restaurant(Base):
    __tablename__ = "restaurants"
    id = Column(Integer, primary_key=True, autoincrement=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False, index=True)
    location_id = Column(Integer, ForeignKey("locations.id"), nullable=False, index=True)
    external_id = Column(String(100))
    name = Column(String(200), nullable=False)
    cuisine_raw = Column(String(255))
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=True)
    avg_cost_for_two = Column(Float)
    rating = Column(Float)
    rating_count = Column(Integer, default=0)
    data_class = Column(String(32), nullable=False)
    created_at = Column(DateTime, default=func.now())


class Product(Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True, autoincrement=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False, index=True)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False, index=True)
    subcategory_id = Column(Integer, ForeignKey("subcategories.id"), nullable=True)
    external_id = Column(String(100))
    name = Column(String(255), nullable=False)
    source_category_label = Column(String(160))
    brand = Column(String(120))
    mrp = Column(Float)
    selling_price = Column(Float)
    discount_pct = Column(Float, default=0.0)
    rating = Column(Float)
    stock_status = Column(String(32), default="in_stock")
    data_class = Column(String(32), nullable=False)
    created_at = Column(DateTime, default=func.now())


class Driver(Base):
    __tablename__ = "drivers"
    id = Column(Integer, primary_key=True, autoincrement=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    location_id = Column(Integer, ForeignKey("locations.id"), nullable=False)
    driver_code = Column(String(64), nullable=False, unique=True)
    vehicle_type = Column(String(64), nullable=False)
    rating = Column(Float, default=4.7)
    is_active = Column(Boolean, default=True)
    data_class = Column(String(32), nullable=False)
    created_at = Column(DateTime, default=func.now())


class Order(Base):
    __tablename__ = "orders"
    id = Column(Integer, primary_key=True, autoincrement=True)
    order_ref = Column(String(80), nullable=False, unique=True)
    industry_id = Column(Integer, ForeignKey("industries.id"), nullable=False)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False, index=True)
    location_id = Column(Integer, ForeignKey("locations.id"), nullable=False, index=True)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False, index=True)
    subcategory_id = Column(Integer, ForeignKey("subcategories.id"), nullable=True)
    customer_anon_id = Column(String(64), nullable=False, index=True)
    order_timestamp = Column(DateTime, nullable=False)
    order_date = Column(Date, nullable=False, index=True)
    gross_amount = Column(Float, nullable=False)
    discount_amount = Column(Float, nullable=False, default=0.0)
    net_amount = Column(Float, nullable=False)
    delivery_fee = Column(Float, nullable=False, default=0.0)
    platform_commission = Column(Float, nullable=False, default=0.0)
    payment_method = Column(String(32), default="UPI")
    order_status = Column(String(40), nullable=False)
    is_cancelled = Column(Boolean, nullable=False, default=False)
    is_returned = Column(Boolean, nullable=False, default=False)
    rating = Column(Float, nullable=True)
    delivery_minutes = Column(Float, nullable=True)
    is_new_customer = Column(Boolean, nullable=False, default=False)
    data_class = Column(String(32), nullable=False)
    source_id = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class OrderItem(Base):
    __tablename__ = "order_items"
    id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(Integer, ForeignKey("orders.id", ondelete="CASCADE"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=True)
    item_name = Column(String(255), nullable=False)
    quantity = Column(Integer, nullable=False, default=1)
    unit_price = Column(Float, nullable=False)
    line_total = Column(Float, nullable=False)
    data_class = Column(String(32), nullable=False)
    created_at = Column(DateTime, default=func.now())


class OrderStatusEvent(Base):
    __tablename__ = "order_status_events"
    id = Column(Integer, primary_key=True, autoincrement=True)
    order_ref = Column(String(80), nullable=False, index=True)
    industry_id = Column(Integer, ForeignKey("industries.id"), nullable=False)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    status = Column(String(48), nullable=False)
    event_timestamp = Column(DateTime, nullable=False)
    notes = Column(String(255))
    data_class = Column(String(32), nullable=False)
    created_at = Column(DateTime, default=func.now())


class Delivery(Base):
    __tablename__ = "deliveries"
    id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(Integer, ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, unique=True)
    promised_minutes = Column(Integer)
    actual_minutes = Column(Float)
    distance_km = Column(Float)
    on_time = Column(Boolean)
    data_class = Column(String(32), nullable=False)
    created_at = Column(DateTime, default=func.now())


class Ride(Base):
    __tablename__ = "rides"
    id = Column(Integer, primary_key=True, autoincrement=True)
    ride_ref = Column(String(80), nullable=False, unique=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False, index=True)
    location_id = Column(Integer, ForeignKey("locations.id"), nullable=False, index=True)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False, index=True)
    driver_id = Column(Integer, ForeignKey("drivers.id"), nullable=True)
    customer_anon_id = Column(String(64), nullable=False, index=True)
    ride_timestamp = Column(DateTime, nullable=False)
    ride_date = Column(Date, nullable=False, index=True)
    distance_km = Column(Float, nullable=False)
    duration_minutes = Column(Float, nullable=False)
    surge_multiplier = Column(Float, default=1.0)
    fare_amount = Column(Float, nullable=False)
    discount_amount = Column(Float, default=0.0)
    net_fare = Column(Float, nullable=False)
    ride_status = Column(String(40), nullable=False)
    is_cancelled = Column(Boolean, nullable=False, default=False)
    rating = Column(Float, nullable=True)
    data_class = Column(String(32), nullable=False)
    created_at = Column(DateTime, default=func.now())


class RideStatusEvent(Base):
    __tablename__ = "ride_status_events"
    id = Column(Integer, primary_key=True, autoincrement=True)
    ride_ref = Column(String(80), nullable=False, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    status = Column(String(48), nullable=False)
    event_timestamp = Column(DateTime, nullable=False)
    notes = Column(String(255))
    data_class = Column(String(32), nullable=False)
    created_at = Column(DateTime, default=func.now())


class WeatherObservation(Base):
    __tablename__ = "weather_observations"
    __table_args__ = (UniqueConstraint("location_id", "obs_date", "obs_hour", name="uq_weather_loc_dt"),)
    id = Column(Integer, primary_key=True, autoincrement=True)
    location_id = Column(Integer, ForeignKey("locations.id"), nullable=False)
    obs_date = Column(Date, nullable=False)
    obs_hour = Column(Integer, nullable=False, default=12)
    temperature_c = Column(Float)
    precipitation_mm = Column(Float)
    weather_code = Column(Integer)
    is_rainy = Column(Boolean, default=False)
    data_class = Column(String(32), nullable=False, default="PUBLIC_DATA")
    created_at = Column(DateTime, default=func.now())


class IndianHoliday(Base):
    __tablename__ = "indian_holidays"
    id = Column(Integer, primary_key=True, autoincrement=True)
    holiday_date = Column(Date, nullable=False, unique=True)
    holiday_name = Column(String(160), nullable=False)
    data_class = Column(String(32), nullable=False, default="PUBLIC_DATA")
    created_at = Column(DateTime, default=func.now())


class DailyKpiSnapshot(Base):
    __tablename__ = "daily_kpi_snapshots"
    __table_args__ = (UniqueConstraint("snapshot_date", "company_id", "location_id", name="uq_dks_key"),)
    id = Column(Integer, primary_key=True, autoincrement=True)
    snapshot_date = Column(Date, nullable=False, index=True)
    industry_id = Column(Integer, ForeignKey("industries.id"), nullable=False)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    location_id = Column(Integer, ForeignKey("locations.id"), nullable=True)
    total_orders = Column(Integer, nullable=False, default=0)
    gross_revenue = Column(Float, nullable=False, default=0.0)
    net_revenue = Column(Float, nullable=False, default=0.0)
    aov = Column(Float, nullable=False, default=0.0)
    avg_rating = Column(Float, nullable=True)
    cancellation_return_rate = Column(Float, default=0.0)
    repeat_rate = Column(Float, default=0.0)
    avg_delivery_or_eta_min = Column(Float, nullable=True)
    data_class = Column(String(32), nullable=False)
    created_at = Column(DateTime, default=func.now())


class CategoryPerformance(Base):
    __tablename__ = "category_performance"
    id = Column(Integer, primary_key=True, autoincrement=True)
    period_date = Column(Date, nullable=False, index=True)
    industry_id = Column(Integer, ForeignKey("industries.id"), nullable=False)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)
    location_id = Column(Integer, ForeignKey("locations.id"), nullable=True)
    total_orders = Column(Integer, nullable=False, default=0)
    revenue = Column(Float, nullable=False, default=0.0)
    order_share_pct = Column(Float, default=0.0)
    aov = Column(Float, default=0.0)
    growth_rate_pct = Column(Float, default=0.0)
    repeat_rate_pct = Column(Float, default=0.0)
    avg_rating = Column(Float, default=4.0)
    return_cancel_rate_pct = Column(Float, default=0.0)
    contribution_margin_pct = Column(Float, default=0.0)
    demand_index = Column(Float, default=0.0)
    data_class = Column(String(32), nullable=False)
    created_at = Column(DateTime, default=func.now())


class CompanyPerformance(Base):
    __tablename__ = "company_performance"
    __table_args__ = (UniqueConstraint("period_date", "company_id", name="uq_compp_date"),)
    id = Column(Integer, primary_key=True, autoincrement=True)
    period_date = Column(Date, nullable=False)
    industry_id = Column(Integer, ForeignKey("industries.id"), nullable=False)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    pricing_score = Column(Float)
    delivery_speed_score = Column(Float)
    availability_score = Column(Float)
    rating_score = Column(Float)
    offers_score = Column(Float)
    coverage_score = Column(Float)
    transactions_score = Column(Float)
    retention_score = Column(Float)
    marketing_efficiency_score = Column(Float)
    financial_contribution_score = Column(Float)
    data_class = Column(String(32), nullable=False)
    created_at = Column(DateTime, default=func.now())


class MarketingCampaign(Base):
    __tablename__ = "marketing_campaigns"
    id = Column(Integer, primary_key=True, autoincrement=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=True)
    campaign_name = Column(String(160), nullable=False)
    channel = Column(String(64), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=True)
    budget = Column(Float, nullable=False)
    data_class = Column(String(32), nullable=False)
    created_at = Column(DateTime, default=func.now())


class CampaignMetric(Base):
    __tablename__ = "campaign_metrics"
    __table_args__ = (UniqueConstraint("campaign_id", "metric_date", name="uq_cm_camp_date"),)
    id = Column(Integer, primary_key=True, autoincrement=True)
    campaign_id = Column(Integer, ForeignKey("marketing_campaigns.id", ondelete="CASCADE"), nullable=False)
    metric_date = Column(Date, nullable=False)
    impressions = Column(Integer, nullable=False, default=0)
    clicks = Column(Integer, nullable=False, default=0)
    conversions = Column(Integer, nullable=False, default=0)
    spend = Column(Float, nullable=False, default=0.0)
    attributed_revenue = Column(Float, nullable=False, default=0.0)
    incremental_revenue = Column(Float, nullable=False, default=0.0)
    new_customers = Column(Integer, nullable=False, default=0)
    repeat_orders = Column(Integer, nullable=False, default=0)
    data_class = Column(String(32), nullable=False)
    created_at = Column(DateTime, default=func.now())


class CostRecord(Base):
    __tablename__ = "cost_records"
    id = Column(Integer, primary_key=True, autoincrement=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=True)
    record_date = Column(Date, nullable=False)
    cost_scope = Column(String(32), nullable=False, default="restaurant_unit")
    cogs_or_food_cost = Column(Float, nullable=False, default=0.0)
    packaging_cost = Column(Float, nullable=False, default=0.0)
    platform_fee = Column(Float, nullable=False, default=0.0)
    promo_discount_cost = Column(Float, nullable=False, default=0.0)
    delivery_logistics_cost = Column(Float, nullable=False, default=0.0)
    other_variable_cost = Column(Float, nullable=False, default=0.0)
    tag_status = Column(String(24), nullable=False, default="estimated")
    data_class = Column(String(32), nullable=False)
    created_at = Column(DateTime, default=func.now())


class ProfitabilitySnapshot(Base):
    __tablename__ = "profitability_snapshots"
    id = Column(Integer, primary_key=True, autoincrement=True)
    period_date = Column(Date, nullable=False)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=True)
    gross_revenue = Column(Float, nullable=False)
    net_revenue = Column(Float, nullable=False)
    gross_margin_pct = Column(Float, nullable=False)
    contribution_margin = Column(Float, nullable=False)
    contribution_margin_pct = Column(Float, nullable=False)
    marketing_roi = Column(Float, nullable=False)
    cost_per_order = Column(Float, nullable=False)
    tag_status = Column(String(24), nullable=False, default="estimated")
    data_class = Column(String(32), nullable=False)
    created_at = Column(DateTime, default=func.now())


class CustomerMetric(Base):
    __tablename__ = "customer_metrics"
    __table_args__ = (UniqueConstraint("customer_anon_id", "company_id", name="uq_custm_id_comp"),)
    id = Column(Integer, primary_key=True, autoincrement=True)
    customer_anon_id = Column(String(64), nullable=False)
    industry_id = Column(Integer, ForeignKey("industries.id"), nullable=False)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    recency_days = Column(Integer, nullable=False)
    frequency = Column(Integer, nullable=False)
    monetary_value = Column(Float, nullable=False)
    rfm_segment = Column(String(48), nullable=False)
    cluster_id = Column(Integer, nullable=False)
    predicted_clv = Column(Float, nullable=False)
    churn_risk = Column(Float, nullable=False)
    data_class = Column(String(32), nullable=False)
    created_at = Column(DateTime, default=func.now())


class Forecast(Base):
    __tablename__ = "forecasts"
    id = Column(Integer, primary_key=True, autoincrement=True)
    industry_id = Column(Integer, ForeignKey("industries.id"), nullable=False)
    company_id = Column(Integer, nullable=True)
    category_id = Column(Integer, nullable=True)
    location_id = Column(Integer, nullable=True)
    model_name = Column(String(64), nullable=False)
    forecast_date = Column(Date, nullable=False)
    predicted_value = Column(Float, nullable=False)
    lower_80 = Column(Float, nullable=False)
    upper_80 = Column(Float, nullable=False)
    lower_95 = Column(Float, nullable=False)
    upper_95 = Column(Float, nullable=False)
    horizon_days = Column(Integer, nullable=False)
    training_start = Column(Date, nullable=False)
    training_end = Column(Date, nullable=False)
    data_class = Column(String(32), nullable=False, default="ESTIMATED_METRIC")
    created_at = Column(DateTime, default=func.now())


class ForecastEvaluation(Base):
    __tablename__ = "forecast_evaluations"
    id = Column(Integer, primary_key=True, autoincrement=True)
    industry_id = Column(Integer, ForeignKey("industries.id"), nullable=False)
    company_id = Column(Integer, nullable=True)
    model_name = Column(String(64), nullable=False)
    mae = Column(Float, nullable=False)
    rmse = Column(Float, nullable=False)
    mape = Column(Float, nullable=False)
    smape = Column(Float, nullable=False)
    eval_date = Column(Date, nullable=False)
    data_class = Column(String(32), nullable=False, default="ESTIMATED_METRIC")
    created_at = Column(DateTime, default=func.now())


class Experiment(Base):
    __tablename__ = "experiments"
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(160), nullable=False, unique=True)
    industry_id = Column(Integer, ForeignKey("industries.id"), nullable=False)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    hypothesis = Column(Text, nullable=False)
    primary_metric = Column(String(64), nullable=False, default="contribution_per_customer")
    status = Column(String(32), nullable=False, default="running")
    start_date = Column(Date, nullable=False)
    planned_days = Column(Integer, nullable=False, default=14)
    alpha = Column(Float, nullable=False, default=0.05)
    power = Column(Float, nullable=False, default=0.80)
    data_class = Column(String(32), nullable=False, default="SYNTHETIC_DATA")
    created_at = Column(DateTime, default=func.now())


class ExperimentVariant(Base):
    __tablename__ = "experiment_variants"
    __table_args__ = (UniqueConstraint("experiment_id", "variant_name", name="uq_ev_name"),)
    id = Column(Integer, primary_key=True, autoincrement=True)
    experiment_id = Column(Integer, ForeignKey("experiments.id", ondelete="CASCADE"), nullable=False)
    variant_name = Column(String(64), nullable=False)
    is_control = Column(Boolean, nullable=False, default=False)
    traffic_split = Column(Float, nullable=False, default=0.5)
    description = Column(String(255))


class ExperimentAssignment(Base):
    __tablename__ = "experiment_assignments"
    __table_args__ = (UniqueConstraint("experiment_id", "customer_anon_id", name="uq_ea_cust"),)
    id = Column(Integer, primary_key=True, autoincrement=True)
    experiment_id = Column(Integer, ForeignKey("experiments.id", ondelete="CASCADE"), nullable=False)
    variant_id = Column(Integer, ForeignKey("experiment_variants.id", ondelete="CASCADE"), nullable=False)
    customer_anon_id = Column(String(64), nullable=False)
    assigned_at = Column(DateTime, nullable=False)
    data_class = Column(String(32), nullable=False, default="SYNTHETIC_DATA")


class ExperimentEvent(Base):
    __tablename__ = "experiment_events"
    id = Column(Integer, primary_key=True, autoincrement=True)
    experiment_id = Column(Integer, ForeignKey("experiments.id", ondelete="CASCADE"), nullable=False)
    variant_id = Column(Integer, ForeignKey("experiment_variants.id", ondelete="CASCADE"), nullable=False)
    customer_anon_id = Column(String(64), nullable=False)
    converted = Column(Boolean, nullable=False, default=False)
    order_value = Column(Float, nullable=False, default=0.0)
    contribution_value = Column(Float, nullable=False, default=0.0)
    event_timestamp = Column(DateTime, nullable=False)
    data_class = Column(String(32), nullable=False, default="SYNTHETIC_DATA")


class ExperimentResult(Base):
    __tablename__ = "experiment_results"
    id = Column(Integer, primary_key=True, autoincrement=True)
    experiment_id = Column(Integer, ForeignKey("experiments.id", ondelete="CASCADE"), nullable=False)
    p_value = Column(Float, nullable=False)
    ci_low = Column(Float, nullable=False)
    ci_high = Column(Float, nullable=False)
    winner_variant = Column(String(64))
    is_significant = Column(Boolean, nullable=False)
    practical_impact_notes = Column(Text)
    computed_at = Column(DateTime, default=func.now())


class IngestionLog(Base):
    __tablename__ = "ingestion_logs"
    id = Column(Integer, primary_key=True, autoincrement=True)
    data_source_id = Column(Integer, ForeignKey("data_sources.id"), nullable=True)
    job_name = Column(String(120), nullable=False)
    status = Column(String(32), nullable=False)
    records_read = Column(Integer, nullable=False, default=0)
    records_inserted = Column(Integer, nullable=False, default=0)
    records_updated = Column(Integer, nullable=False, default=0)
    records_rejected = Column(Integer, nullable=False, default=0)
    message = Column(Text)
    started_at = Column(DateTime, nullable=False)
    finished_at = Column(DateTime, nullable=True)


class DataQualityResult(Base):
    __tablename__ = "data_quality_results"
    id = Column(Integer, primary_key=True, autoincrement=True)
    ingestion_log_id = Column(Integer, ForeignKey("ingestion_logs.id", ondelete="SET NULL"), nullable=True)
    table_name = Column(String(80), nullable=False)
    check_name = Column(String(80), nullable=False)
    passed = Column(Boolean, nullable=False)
    metric_value = Column(Float)
    threshold_value = Column(Float)
    details = Column(Text)
    checked_at = Column(DateTime, default=func.now())


class RefreshHistory(Base):
    __tablename__ = "refresh_history"
    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String(64), nullable=False, unique=True)
    trigger_type = Column(String(32), nullable=False, default="scheduled")
    status = Column(String(32), nullable=False)
    sources_succeeded = Column(Integer, nullable=False, default=0)
    sources_failed = Column(Integer, nullable=False, default=0)
    started_at = Column(DateTime, nullable=False)
    finished_at = Column(DateTime, nullable=True)
    next_scheduled_at = Column(DateTime, nullable=True)
    summary = Column(Text)


class ModelRegistry(Base):
    __tablename__ = "model_registry"
    __table_args__ = (UniqueConstraint("model_name", "version", name="uq_model_ver"),)
    id = Column(Integer, primary_key=True, autoincrement=True)
    model_name = Column(String(80), nullable=False)
    model_type = Column(String(48), nullable=False)
    version = Column(String(32), nullable=False)
    parameters_json = Column(Text)
    is_active = Column(Boolean, default=True)
    registered_at = Column(DateTime, default=func.now())


class ChatbotQuery(Base):
    __tablename__ = "chatbot_queries"
    id = Column(Integer, primary_key=True, autoincrement=True)
    question_hash = Column(String(64), nullable=False)
    intent = Column(String(64), nullable=False)
    extracted_entities_json = Column(Text)
    whitelisted_fn = Column(String(100))
    response_status = Column(String(32), nullable=False)
    created_at = Column(DateTime, default=func.now())


class ReportHistory(Base):
    __tablename__ = "report_history"
    id = Column(Integer, primary_key=True, autoincrement=True)
    report_name = Column(String(160), nullable=False)
    report_format = Column(String(16), nullable=False)
    period_label = Column(String(64))
    file_path = Column(String(255))
    generated_at = Column(DateTime, default=func.now())
