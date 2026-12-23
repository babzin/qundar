import asyncio

import pytest

from app.core.config import get_settings
from app.core.security import InMemorySlidingWindowLimiter
from app.main import app


@pytest.fixture(autouse=True)
def reset_api_security_state():
    settings = get_settings()
    app.state.rate_limiter = InMemorySlidingWindowLimiter(
        max_keys=settings.rate_limit_max_clients
    )
    app.state.investigation_semaphore = asyncio.Semaphore(
        settings.max_concurrent_investigations
    )
    app.dependency_overrides.clear()
    yield
    app.dependency_overrides.clear()
