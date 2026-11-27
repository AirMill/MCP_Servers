import pytest

from config.settings import Settings
from core.context import build_context


@pytest.fixture
def ctx(tmp_path):
    settings = Settings(db_path=tmp_path / "test.db", use_dummy_apis=True, timezone="UTC")
    return build_context(settings)
