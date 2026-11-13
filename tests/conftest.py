import pytest
from src.config import settings


@pytest.fixture(autouse=True)
def force_mock_providers_in_tests(monkeypatch):
    """Ensures all unit tests execute against local deterministic MOCK providers."""
    monkeypatch.setattr(settings, "DEFAULT_STRATEGIST_PROVIDER", "MOCK")
    monkeypatch.setattr(settings, "DEFAULT_ARCHITECT_PROVIDER", "MOCK")
    monkeypatch.setattr(settings, "DEFAULT_CRITIC_PROVIDER", "MOCK")
