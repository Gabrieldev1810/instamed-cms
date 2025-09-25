from pydantic_settings import BaseSettings
from functools import lru_cache
from urllib.parse import quote_plus

class Settings(BaseSettings):
    """
    Configuration settings for InstaMed CMS.
    
    All values below are DEFAULT FALLBACKS only.
    Actual values are read from .env file in this directory.
    Never put real credentials in this config file!
    """
    # Database Configuration - Read from .env file
    DB_TYPE: str = "mysql"
    DB_HOST: str = "localhost"
    DB_PORT: int = 3306
    DB_NAME: str = "database_name"
    DB_USER: str = "username"
    DB_PASSWORD: str = "password"
    
    # JWT Configuration - Read from .env file
    SECRET_KEY: str = "change-this-secret-key-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # API Configuration - Read from .env file
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    DEBUG: bool = True
    
    # CORS Configuration - Read from .env file
    ALLOWED_ORIGINS: str = "http://localhost:3000,http://localhost:5173"
    
    class Config:
        env_file = ".env"
        case_sensitive = True

    @property
    def database_url(self) -> str:
        """Generate database URL based on DB_TYPE"""
        # URL encode the password to handle special characters
        encoded_password = quote_plus(self.DB_PASSWORD) if self.DB_PASSWORD else ""
        
        if self.DB_TYPE.lower() == "postgresql":
            return f"postgresql://{self.DB_USER}:{encoded_password}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
        elif self.DB_TYPE.lower() == "mysql":
            return f"mysql+mysqlconnector://{self.DB_USER}:{encoded_password}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
        elif self.DB_TYPE.lower() == "sqlite":
            return f"sqlite:///{self.DB_NAME}"
        else:
            raise ValueError(f"Unsupported DB_TYPE: {self.DB_TYPE}")

@lru_cache()
def get_settings():
    return Settings()