# -*- coding: utf-8 -*-
"""Minimal read-only API stub exposing the hosting-mode decision.

Only the two fields the document promises are returned: which side plays the
audio, and how complete the listening data is. Everything else in the podcast
module is out of scope for this ticket and stubbed elsewhere.
"""
from fastapi import FastAPI, HTTPException

from .config import ConfigError, load_config

app = FastAPI(title="Podcast hosting mode stub", version="1.0.0")


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.get("/api/podcast/hosting")
def hosting():
    try:
        cfg = load_config()
    except ConfigError as exc:
        raise HTTPException(status_code=500, detail=str(exc))
    return {
        "mode": cfg.hosting_mode.value,
        "player_origin": cfg.player_origin,
        "analytics_scope": cfg.analytics_scope,
    }
