"""Shared synthetic environment sanitization for BloodyPi verification scripts."""

from __future__ import annotations

import os


def clean_base_env() -> dict[str, str]:
    env = os.environ.copy()
    for k in list(env.keys()):
        if (
            k.endswith("_API_KEY")
            or k.startswith("PI_")
            or k.startswith("BLOODYPI_")
            or k in ("OPENAI_ORG_ID", "ANTHROPIC_AUTH_TOKEN")
        ):
            env.pop(k, None)
    return env
