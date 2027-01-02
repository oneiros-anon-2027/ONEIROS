"""Shared pytest fixtures for Oneiros."""

from __future__ import annotations

from pathlib import Path

import pytest

from oneiros.config import Settings
from oneiros.service import OneirosService


@pytest.fixture
def offline_settings(tmp_path: Path) -> Settings:
    return Settings.offline(tmp_path / "runs")


@pytest.fixture
def service(offline_settings: Settings) -> OneirosService:
    return OneirosService(offline_settings)

import asyncio
import inspect

def pytest_pyfunc_call(pyfuncitem: pytest.Function) -> bool | None:
    if inspect.iscoroutinefunction(pyfuncitem.obj):
        kwargs = {k: pyfuncitem.funcargs[k] for k in pyfuncitem._fixtureinfo.argnames}
        asyncio.run(pyfuncitem.obj(**kwargs))
        return True
    return None
