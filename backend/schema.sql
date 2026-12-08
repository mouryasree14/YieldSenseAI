CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(50) DEFAULT 'Farmer' CHECK (role IN ('Farmer', 'Admin', 'Agriculture Expert')),
    preferred_unit VARCHAR(20) DEFAULT 'kg/ha',
    notifications_enabled INT DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS farmer_profiles (
    id SERIAL PRIMARY KEY,
    user_id INT UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    full_name VARCHAR(100),
    phone VARCHAR(20),
    address TEXT,
    region VARCHAR(100),
    experience_years INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP
);

CREATE TABLE IF NOT EXISTS farms (
    id SERIAL PRIMARY KEY,
    user_id INT REFERENCES users(id) ON DELETE CASCADE,
    farm_name VARCHAR(100) NOT NULL,
    location VARCHAR(200),
    latitude DOUBLE PRECISION NOT NULL,
    longitude DOUBLE PRECISION NOT NULL,
    farm_size DOUBLE PRECISION NOT NULL,
    soil_type VARCHAR(100),
    irrigation_type VARCHAR(100),
    crops_grown TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS crop_records (
    id SERIAL PRIMARY KEY,
    farm_id INT REFERENCES farms(id) ON DELETE CASCADE,
    crop_name VARCHAR(100) NOT NULL,
    variety VARCHAR(100),
    season VARCHAR(50),
    sowing_date VARCHAR(30),
    harvest_date VARCHAR(30),
    area_cultivated DOUBLE PRECISION NOT NULL,
    expected_production DOUBLE PRECISION,
    actual_production DOUBLE PRECISION,
    production_amount DOUBLE PRECISION,
    rainfall DOUBLE PRECISION,
    temperature DOUBLE PRECISION,
    fertilizer_usage DOUBLE PRECISION,
    previous_yield DOUBLE PRECISION,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS soil_records (
    id SERIAL PRIMARY KEY,
    farm_id INT REFERENCES farms(id) ON DELETE CASCADE,
    soil_type VARCHAR(100),
    ph_value DOUBLE PRECISION NOT NULL,
    nitrogen DOUBLE PRECISION,
    phosphorus DOUBLE PRECISION,
    potassium DOUBLE PRECISION,
    organic_matter DOUBLE PRECISION,
    moisture DOUBLE PRECISION,
    fertility_level VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS weather_records (
    id SERIAL PRIMARY KEY,
    farm_id INT REFERENCES farms(id) ON DELETE CASCADE,
    rainfall DOUBLE PRECISION,
    average_temperature DOUBLE PRECISION,
    humidity DOUBLE PRECISION,
    climate_condition VARCHAR(100),
    data_source VARCHAR(30) DEFAULT 'measured',
    recorded_date VARCHAR(30),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS historical_farming_records (
    id SERIAL PRIMARY KEY,
    farm_id INT REFERENCES farms(id) ON DELETE CASCADE,
    year INT NOT NULL,
    season VARCHAR(50),
    crop_name VARCHAR(100) NOT NULL,
    yield_amount DOUBLE PRECISION NOT NULL,
    expected_yield DOUBLE PRECISION,
    area_cultivated DOUBLE PRECISION,
    rainfall DOUBLE PRECISION,
    temperature DOUBLE PRECISION,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS dataset_uploads (
    id SERIAL PRIMARY KEY,
    filename VARCHAR(255) NOT NULL,
    filepath VARCHAR(500) NOT NULL,
    file_size INT NOT NULL,
    status VARCHAR(50) DEFAULT 'Uploaded',
    row_count INT DEFAULT 0,
    missing_values INT DEFAULT 0,
    duplicates_removed INT DEFAULT 0,
    columns_found TEXT,
    validation_summary TEXT,
    uploaded_by INT REFERENCES users(id) ON DELETE SET NULL,
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS prediction_logs (
    id SERIAL PRIMARY KEY,
    user_id INT REFERENCES users(id) ON DELETE SET NULL,
    farm_id INT REFERENCES farms(id) ON DELETE SET NULL,
    crop_name VARCHAR(100),
    area_region VARCHAR(100),
    soil_type VARCHAR(100),
    cultivated_area DOUBLE PRECISION,
    avg_temp DOUBLE PRECISION,
    rainfall DOUBLE PRECISION,
    humidity DOUBLE PRECISION,
    soil_ph DOUBLE PRECISION,
    nitrogen DOUBLE PRECISION,
    phosphorus DOUBLE PRECISION,
    potassium DOUBLE PRECISION,
    organic_matter DOUBLE PRECISION,
    predicted_yield DOUBLE PRECISION,
    prediction_unit VARCHAR(30) DEFAULT 'kg/ha',
    confidence_score DOUBLE PRECISION,
    model_version VARCHAR(60),
    input_summary TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS recommendations (
    id SERIAL PRIMARY KEY,
    user_id INT REFERENCES users(id) ON DELETE SET NULL,
    farm_id INT REFERENCES farms(id) ON DELETE SET NULL,
    prediction_id INT REFERENCES prediction_logs(id) ON DELETE SET NULL,
    crop_name VARCHAR(100),
    category VARCHAR(60) NOT NULL,
    title VARCHAR(200) NOT NULL,
    message TEXT NOT NULL,
    evidence_basis TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS risk_assessments (
    id SERIAL PRIMARY KEY,
    user_id INT REFERENCES users(id) ON DELETE SET NULL,
    farm_id INT REFERENCES farms(id) ON DELETE SET NULL,
    prediction_id INT REFERENCES prediction_logs(id) ON DELETE SET NULL,
    crop_name VARCHAR(100),
    overall_risk_level VARCHAR(30) NOT NULL,
    risk_category VARCHAR(100) NOT NULL,
    description TEXT NOT NULL,
    contributing_factors TEXT,
    mitigation_measures TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS revoked_tokens (
    id SERIAL PRIMARY KEY,
    token_jti VARCHAR(128) UNIQUE NOT NULL,
    revoked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
