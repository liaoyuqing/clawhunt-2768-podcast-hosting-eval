# -*- coding: utf-8 -*-
"""Hosting-mode configuration for the founder podcast module.

The single switch described in docs/hosting-evaluation.md is read from the
environment only; nothing is hard-coded and no secret is ever placed here.
"""
import os
from dataclasses import dataclass
from enum import Enum

ENV_KEY = "PODCAST_HOSTING_MODE"


class HostingMode(str, Enum):
    SELF = "self_hosted"
    EXTERNAL = "external_hosted"


DEFAULT_MODE = HostingMode.EXTERNAL


class ConfigError(ValueError):
    """Raised when the configured hosting mode is not a known value."""


@dataclass(frozen=True)
class PodcastConfig:
    hosting_mode: HostingMode

    @property
    def player_origin(self):
        """Where playback actually happens for this mode."""
        if self.hosting_mode is HostingMode.SELF:
            return "in_app"
        return "external_platform"

    @property
    def analytics_scope(self):
        """How complete the listening data is for this mode."""
        if self.hosting_mode is HostingMode.SELF:
            return "full"
        return "aggregate_only"


def load_config(env=None):
    """Build a PodcastConfig from the environment (or an explicit mapping)."""
    env = os.environ if env is None else env
    raw = (env.get(ENV_KEY) or "").strip()
    if not raw:
        return PodcastConfig(hosting_mode=DEFAULT_MODE)
    try:
        return PodcastConfig(hosting_mode=HostingMode(raw))
    except ValueError:
        raise ConfigError(
            "%s must be one of %s" % (
                ENV_KEY, ", ".join(m.value for m in HostingMode)))
