import pytest

from app.config import Settings


def test_development_default_secret_allowed():
    Settings(environment="development").validate()


def test_production_requires_explicit_secret():
    with pytest.raises(ValueError, match="APP_SECRET_KEY"):
        Settings(environment="production").validate()


def test_production_with_secret_ok():
    Settings(environment="production", secret_key="x" * 32).validate()


def test_unknown_environment_rejected():
    with pytest.raises(ValueError):
        Settings(environment="yolo").validate()
