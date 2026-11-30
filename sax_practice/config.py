"""Environment profiles for the practice log."""

import os
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def database_uri(value):
    """Select psycopg for provider-issued PostgreSQL connection strings."""
    if value and value.startswith("postgresql://"):
        return "postgresql+psycopg://" + value[len("postgresql://"):]
    return value


class Config:
    SECRET_KEY = os.environ.get("SAX_SECRET")
    JWT_SECRET_KEY = os.environ.get("SAX_JWT_SECRET") or SECRET_KEY
    JWT_ALGORITHM = "HS256"
    JWT_LIFETIME_SECONDS = int(os.environ.get("SAX_JWT_LIFETIME_SECONDS", "900"))
    SQLALCHEMY_TRACK_MODIFICATIONS = False


class DevelopmentConfig(Config):
    DEBUG = True
    TESTING = False
    SQLALCHEMY_DATABASE_URI = database_uri(os.environ.get("SAX_DATABASE_URI")) or (
        "sqlite:///" + str(PROJECT_ROOT / "practice-dev.db")
    )


class TestingConfig(Config):
    DEBUG = False
    TESTING = True
    SQLALCHEMY_DATABASE_URI = os.environ.get("SAX_TEST_DATABASE_URI") or (
        "sqlite:///" + str(PROJECT_ROOT / "practice-test.db")
    )


class ProductionConfig(Config):
    DEBUG = False
    TESTING = False
    SQLALCHEMY_DATABASE_URI = database_uri(os.environ.get("SAX_DATABASE_URI"))
