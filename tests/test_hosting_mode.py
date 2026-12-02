# -*- coding: utf-8 -*-
"""Tests for the hosting-mode switch that the document's step list relies on."""
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from app.config import (  # noqa: E402
    ConfigError, ENV_KEY, HostingMode, PodcastConfig, load_config,
)


def test_default_is_external_hosted():
    cfg = load_config({})
    assert cfg.hosting_mode is HostingMode.EXTERNAL
    assert cfg.player_origin == "external_platform"
    assert cfg.analytics_scope == "aggregate_only"


def test_self_hosted_reads_env():
    env = {ENV_KEY: "self_hosted"}
    cfg = load_config(env)
    assert cfg.hosting_mode is HostingMode.SELF
    assert cfg.player_origin == "in_app"
    assert cfg.analytics_scope == "full"


def test_external_hosted_explicit():
    cfg = load_config({ENV_KEY: "external_hosted"})
    assert cfg.hosting_mode is HostingMode.EXTERNAL


def test_unknown_value_rejected():
    with pytest.raises(ConfigError):
        load_config({ENV_KEY: "managed_elsewhere"})


def test_switch_is_reversible():
    """Documented rollback: flip the env value back, behaviour reverts."""
    self_cfg = load_config({ENV_KEY: "self_hosted"})
    back_cfg = load_config({ENV_KEY: "external_hosted"})
    assert self_cfg.player_origin == "in_app"
    assert back_cfg.player_origin == "external_platform"


def test_api_reflects_mode(monkeypatch):
    from fastapi.testclient import TestClient

    from app.main import app

    client = TestClient(app)
    monkeypatch.setenv(ENV_KEY, "self_hosted")
    body = client.get("/api/podcast/hosting").json()
    assert body["mode"] == "self_hosted"
    assert body["player_origin"] == "in_app"

    monkeypatch.setenv(ENV_KEY, "external_hosted")
    body = client.get("/api/podcast/hosting").json()
    assert body["mode"] == "external_hosted"
    assert body["player_origin"] == "external_platform"
