from pydantic_settings import BaseSettings , SettingsConfigDict 

class Settings(BaseSettings): 
    redis_host: str = "localhost"
    redis_port: int = 6379 
    redis_db: int = 0
    app_name: str = "API Gateway"

    products_service_url: str = "http://localhost:8001"
    weather_service_url:  str = "http://localhost:8002"

    model_config = SettingsConfigDict(
        env_file = ".env",
        extra="ignore"
    )

settings = Settings()

