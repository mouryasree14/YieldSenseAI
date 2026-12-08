export interface UserSession {
  sub: string;
  email: string;
  role: "Farmer" | "Admin" | "Agriculture Expert" | string;
  preferred_unit?: "kg/ha" | "tons/ha" | string;
  notifications_enabled?: boolean;
}

export interface FarmerProfile {
  id?: number;
  user_id?: number;
  full_name: string;
  phone: string;
  address: string;
  region?: string;
  experience_years: number;
}

export interface Farm {
  id: number;
  user_id: number;
  farm_name: string;
  location?: string | null;
  latitude: number;
  longitude: number;
  farm_size: number;
  soil_type?: string | null;
  irrigation_type?: string | null;
  crops_grown?: string | null;
  created_at?: string | null;
}

export interface CropRecord {
  id: number;
  farm_id: number;
  crop_name: string;
  variety?: string | null;
  season?: string | null;
  sowing_date?: string | null;
  harvest_date?: string | null;
  area_cultivated: number;
  expected_production?: number | null;
  actual_production?: number | null;
  production_amount?: number | null;
  rainfall?: number | null;
  temperature?: number | null;
  fertilizer_usage?: number | null;
  previous_yield?: number | null;
  created_at?: string | null;
}

export interface SoilRecord {
  id: number;
  farm_id: number;
  soil_type?: string | null;
  ph_value: number;
  nitrogen?: number | null;
  phosphorus?: number | null;
  potassium?: number | null;
  organic_matter?: number | null;
  moisture?: number | null;
  fertility_level?: string | null;
  created_at?: string | null;
}

export interface WeatherRecord {
  id: number;
  farm_id: number;
  rainfall?: number | null;
  average_temperature?: number | null;
  humidity?: number | null;
  climate_condition?: string | null;
  data_source?: "measured" | "external" | "estimated" | string;
  recorded_date?: string | null;
  created_at?: string | null;
}

export interface YieldRecord {
  id: number;
  farm_id: number;
  year: number;
  season?: string | null;
  crop_name: string;
  yield_amount: number;
  expected_yield?: number | null;
  variance_pct?: number | null;
  area_cultivated?: number | null;
  rainfall?: number | null;
  temperature?: number | null;
  notes?: string | null;
}

export interface DatasetUpload {
  id: number;
  filename: string;
  filepath: string;
  file_size: number;
  status: string;
  row_count: number;
  missing_values: number;
  duplicates_removed?: number;
  columns_found?: string | null;
  validation_summary?: Record<string, any>;
  uploaded_at?: string | null;
}

export interface PredictionLog {
  id: number;
  user_id?: number | null;
  farm_id?: number | null;
  crop_name?: string | null;
  area_region?: string | null;
  soil_type?: string | null;
  cultivated_area?: number | null;
  avg_temp?: number | null;
  rainfall?: number | null;
  humidity?: number | null;
  soil_ph?: number | null;
  nitrogen?: number | null;
  phosphorus?: number | null;
  potassium?: number | null;
  predicted_yield?: number | null;
  prediction_unit?: string | null;
  confidence_score?: number | null;
  model_version?: string | null;
  created_at?: string | null;
}

export interface AnalyticsDashboardResponse {
  kpis: {
    total_farms: number;
    total_farm_area_ha: number;
    total_cultivated_area_ha: number;
    crop_records_count: number;
    historical_records_count: number;
    predictions_count: number;
    weather_records_count: number;
    soil_records_count: number;
    historical_total_yield: number;
    avg_historical_yield: number;
    avg_predicted_yield: number;
    latest_predicted_yield: number;
  };
  charts: {
    actual_vs_predicted: Array<{ crop: string; actual_yield: number; predicted_yield: number }>;
    crop_productivity: Array<{ crop: string; productivity: number; records: number }>;
    seasonal_trends: Array<{ season: string; avg_yield: number; count: number }>;
    farm_comparison: Array<{ farm_id: number; farm_name: string; farm_size_ha: number; avg_yield: number; records: number }>;
    weather_vs_productivity: Array<{ source: string; crop: string; temperature: number; rainfall: number; yield: number }>;
    soil_parameters: Array<{ farm_name: string; ph: number; nitrogen: number; phosphorus: number; potassium: number; organic_matter: number }>;
    historical_trends: Array<{ year: string; avg_yield: number; total_yield: number }>;
  };
}
