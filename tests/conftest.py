"""Shared pytest configuration for the integration tests."""

import asyncio
import sys

import pytest

pytest_plugins = ["pytest_homeassistant_custom_component"]


if sys.platform == "win32":

    @pytest.fixture
    def event_loop_policy(socket_enabled):
        """Allow Windows' Proactor loop to create its local socket pair."""
        return asyncio.get_event_loop_policy()
