"""Application configuration — loads from environment variables / .env file."""
import os
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    """Base configuration shared by all environments."""

    SECRET_KEY = os.getenv('SECRET_KEY', 'change-me-in-production-use-a-real-secret')
    SQLALCHEMY_DATABASE_URI = os.getenv(
        'DATABASE_URL',
        'postgresql://postgres:postgres@localhost:5432/agent_survey',
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # ── PostgreSQL connection pool ────────────────────────
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_size': int(os.getenv('DB_POOL_SIZE', 10)),
        'max_overflow': int(os.getenv('DB_MAX_OVERFLOW', 20)),
        'pool_timeout': int(os.getenv('DB_POOL_TIMEOUT', 30)),
        'pool_recycle': int(os.getenv('DB_POOL_RECYCLE', 1800)),
        'pool_pre_ping': True,  # verify connections before use
    }

    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
    MAX_CONTENT_LENGTH = int(os.getenv('MAX_UPLOAD_MB', 16)) * 1024 * 1024

    # Session / cookie hardening
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_DURATION = 86400  # 1 day in seconds

    # Logging
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')


class DevelopmentConfig(Config):
    """Local development overrides."""
    DEBUG = True
    SESSION_COOKIE_SECURE = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        **Config.SQLALCHEMY_ENGINE_OPTIONS,
        'pool_size': 5,
        'max_overflow': 5,
        'echo': False,  # set True to log all SQL queries
    }


class ProductionConfig(Config):
    """Production-safe defaults."""
    DEBUG = False
    SESSION_COOKIE_SECURE = os.getenv('SECURE_COOKIES', 'true').lower() == 'true'


# Map string names → config classes
config_by_name = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
}


def get_config():
    """Return the config class based on FLASK_ENV env-var."""
    env = os.getenv('FLASK_ENV', 'production').lower()
    return config_by_name.get(env, ProductionConfig)
