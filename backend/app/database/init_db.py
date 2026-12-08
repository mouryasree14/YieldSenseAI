from sqlalchemy import inspect, text

from app.database.session import Base, engine
from app.database import orm_models  # noqa: F401 - register models with Base.metadata


_COLUMN_MIGRATIONS: dict[str, list[tuple[str, str]]] = {
    "users": [
        ("preferred_unit", "VARCHAR(20) DEFAULT 'kg/ha'"),
        ("notifications_enabled", "INTEGER DEFAULT 1"),
    ],
    "farmer_profiles": [
        ("region", "VARCHAR(100)"),
        ("updated_at", "TIMESTAMP"),
    ],
    "farms": [
        ("location", "VARCHAR(200)"),
    ],
    "crop_records": [
        ("variety", "VARCHAR(100)"),
        ("sowing_date", "VARCHAR(30)"),
        ("harvest_date", "VARCHAR(30)"),
        ("expected_production", "REAL"),
        ("actual_production", "REAL"),
    ],
    "soil_records": [
        ("soil_type", "VARCHAR(100)"),
        ("moisture", "REAL"),
    ],
    "weather_records": [
        ("data_source", "VARCHAR(30) DEFAULT 'measured'"),
        ("recorded_date", "VARCHAR(30)"),
    ],
    "historical_farming_records": [
        ("season", "VARCHAR(50)"),
        ("expected_yield", "REAL"),
        ("area_cultivated", "REAL"),
    ],
    "dataset_uploads": [
        ("duplicates_removed", "INTEGER DEFAULT 0"),
        ("validation_summary", "TEXT"),
    ],
    "prediction_logs": [
        ("farm_id", "INTEGER"),
        ("area_region", "VARCHAR(100)"),
        ("soil_type", "VARCHAR(100)"),
        ("cultivated_area", "REAL"),
        ("humidity", "REAL"),
        ("organic_matter", "REAL"),
        ("prediction_unit", "VARCHAR(30) DEFAULT 'kg/ha'"),
        ("model_version", "VARCHAR(60)"),
        ("input_summary", "TEXT"),
    ],
}


def apply_schema_migrations(target_engine=None) -> None:
    """Create missing tables and safely add new columns on existing databases."""
    eng = target_engine or engine
    Base.metadata.create_all(bind=eng)
    inspector = inspect(eng)

    with eng.begin() as conn:
        existing_tables = set(inspector.get_table_names())
        for table_name, columns in _COLUMN_MIGRATIONS.items():
            if table_name not in existing_tables:
                continue
            existing_cols = {col["name"] for col in inspector.get_columns(table_name)}
            for col_name, col_def in columns:
                if col_name not in existing_cols:
                    conn.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {col_name} {col_def}"))


def initialize_database() -> None:
    apply_schema_migrations(engine)
