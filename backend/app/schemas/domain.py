from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str


class PasswordUpdateRequest(BaseModel):
    current_password: str = Field(min_length=1)
    new_password: str = Field(min_length=8)


class UserPreferencesUpdateRequest(BaseModel):
    preferred_unit: str = Field(default="kg/ha", pattern="^(kg/ha|tons/ha)$")
    notifications_enabled: bool = True


class UserRoleUpdateRequest(BaseModel):
    role: str = Field(pattern="^(Farmer|Admin|Agriculture Expert)$")


class FarmerProfileRequest(BaseModel):
    full_name: str | None = Field(default=None, max_length=100)
    phone: str | None = Field(default=None, max_length=20)
    address: str | None = None
    region: str | None = Field(default=None, max_length=100)
    experience_years: int | None = Field(default=None, ge=0, le=100)


class FarmCreateRequest(BaseModel):
    farm_name: str = Field(min_length=2, max_length=100)
    location: str | None = Field(default=None, max_length=200)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    farm_size: float = Field(gt=0)
    soil_type: str | None = Field(default=None, max_length=100)
    irrigation_type: str | None = Field(default=None, max_length=100)
    crops_grown: str | None = None


class CropRecordCreateRequest(BaseModel):
    farm_id: int
    crop_name: str = Field(min_length=2, max_length=100)
    variety: str | None = Field(default=None, max_length=100)
    season: str | None = Field(default=None, max_length=50)
    sowing_date: str | None = Field(default=None, max_length=30)
    harvest_date: str | None = Field(default=None, max_length=30)
    area_cultivated: float = Field(gt=0)
    expected_production: float | None = Field(default=None, ge=0)
    actual_production: float | None = Field(default=None, ge=0)
    production_amount: float | None = Field(default=None, ge=0)
    rainfall: float | None = Field(default=None, ge=0)
    temperature: float | None = Field(default=None, ge=-50, le=60)
    fertilizer_usage: float | None = Field(default=None, ge=0)
    previous_yield: float | None = Field(default=None, ge=0)


class SoilRecordCreateRequest(BaseModel):
    farm_id: int
    soil_type: str | None = Field(default=None, max_length=100)
    ph_value: float = Field(ge=0, le=14)
    nitrogen: float | None = Field(default=None, ge=0)
    phosphorus: float | None = Field(default=None, ge=0)
    potassium: float | None = Field(default=None, ge=0)
    organic_matter: float | None = Field(default=None, ge=0, le=100)
    moisture: float | None = Field(default=None, ge=0, le=100)
    fertility_level: str | None = Field(default=None, max_length=50)


class WeatherRecordCreateRequest(BaseModel):
    farm_id: int
    rainfall: float | None = Field(default=None, ge=0)
    average_temperature: float | None = Field(default=None, ge=-50, le=60)
    humidity: float | None = Field(default=None, ge=0, le=100)
    climate_condition: str | None = Field(default=None, max_length=100)
    data_source: str | None = Field(default="measured", pattern="^(measured|external|estimated)$")
    recorded_date: str | None = Field(default=None, max_length=30)


class HistoricalRecordCreateRequest(BaseModel):
    farm_id: int
    year: int = Field(ge=1900, le=2100)
    season: str | None = Field(default=None, max_length=50)
    crop_name: str = Field(min_length=2, max_length=100)
    yield_amount: float = Field(ge=0)
    expected_yield: float | None = Field(default=None, ge=0)
    area_cultivated: float | None = Field(default=None, gt=0)
    rainfall: float | None = Field(default=None, ge=0)
    temperature: float | None = Field(default=None, ge=-50, le=60)
    notes: str | None = None


class YieldPredictionRequest(BaseModel):
    farm_id: int | None = None
    crop_name: str | None = Field(default="Rice", max_length=100)
    area_region: str | None = Field(default="India", max_length=100)
    soil_type: str | None = Field(default="Loamy", max_length=100)
    cultivated_area: float | None = Field(default=1.0, gt=0)
    avg_temp: float = Field(ge=-50, le=60)
    rainfall: float = Field(ge=0)
    humidity: float | None = Field(default=65.0, ge=0, le=100)
    pesticides_tonnes: float | None = Field(default=None, ge=0)
    soil_ph: float = Field(default=6.5, ge=0, le=14)
    nitrogen: float | None = Field(default=None, ge=0)
    phosphorus: float | None = Field(default=None, ge=0)
    potassium: float | None = Field(default=None, ge=0)
    organic_matter: float | None = Field(default=None, ge=0, le=100)
    data_source: str | None = Field(default="measured", pattern="^(measured|external|estimated)$")


class WeatherAnalysisRequest(BaseModel):
    avg_temp: float = Field(ge=-50, le=60)
    rainfall: float = Field(ge=0)
    humidity: float | None = Field(default=65.0, ge=0, le=100)


class SoilAnalysisRequest(BaseModel):
    ph: float | None = Field(default=None, ge=0, le=14)
    soil_ph: float | None = Field(default=None, ge=0, le=14)
    nitrogen: float | None = Field(default=None, ge=0)
    phosphorus: float | None = Field(default=None, ge=0)
    potassium: float | None = Field(default=None, ge=0)
    organic_matter: float | None = Field(default=None, ge=0, le=100)

    def get_ph(self) -> float:
        if self.ph is not None:
            return self.ph
        if self.soil_ph is not None:
            return self.soil_ph
        return 6.5


class FarmAnalyticsRequest(BaseModel):
    farm_id: int | None = None
    prediction_id: int | None = None
    crop_type: str = Field(min_length=2, max_length=100)
    avg_temp: float = Field(ge=-50, le=60)
    rainfall: float = Field(ge=0)
    humidity: float | None = Field(default=65.0, ge=0, le=100)
    soil_type: str | None = Field(default="Loamy", max_length=100)
    soil_ph: float = Field(ge=0, le=14)
    nitrogen: float = Field(ge=0)
    phosphorus: float = Field(ge=0)
    potassium: float = Field(ge=0)
    predicted_yield: float | None = Field(default=None, ge=0)
    historical_avg_yield: float | None = Field(default=None, ge=0)
