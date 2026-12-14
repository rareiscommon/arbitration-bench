"""YAML configuration loading and strict schema validation."""

from pathlib import Path

import yaml

PANEL_REQUIRED_KEYS = frozenset(
    {
        "name",
        "description",
        "seed",
        "routing_mode",
        "confidence_threshold",
        "short_circuit_enabled",
        "adjudicator_config",
        "critics",
    }
)

CRITIC_REQUIRED_KEYS = frozenset(
    {
        "critic_id",
        "provider",
        "model",
        "temperature",
        "max_tokens",
        "timeout_s",
        "max_retries",
        "prompt_path",
        "prompt_variant",
    }
)

ADJUDICATOR_REQUIRED_KEYS = frozenset(
    {
        "provider",
        "model",
        "temperature",
        "max_tokens",
        "timeout_s",
        "max_retries",
        "anonymize_critics",
        "randomize_order",
        "prompt_path",
        "short_circuit_prompt_path",
    }
)


def load_config(path: str | Path) -> dict:
    """Load a YAML file safely without environment-variable substitution."""
    cfg_path = Path(path)
    if not cfg_path.is_file():
        raise ValueError(f"Config file not found: {cfg_path}")
    raw_text = cfg_path.read_text(encoding="utf-8")
    data = yaml.safe_load(raw_text)
    if not isinstance(data, dict):
        raise ValueError(f"Config at {cfg_path} must be a YAML mapping, got {type(data).__name__}")
    return data


def load_panel(path: str | Path) -> dict:
    """Load and validate a critic panel configuration."""
    data = load_config(path)
    missing = sorted(PANEL_REQUIRED_KEYS - set(data.keys()))
    if missing:
        raise ValueError(f"Panel config missing required keys: {missing}")

    if not isinstance(data["seed"], int) or isinstance(data["seed"], bool):
        raise ValueError("Panel config 'seed' must be an integer")

    if not isinstance(data["short_circuit_enabled"], bool):
        raise ValueError("Panel config 'short_circuit_enabled' must be a boolean")

    threshold = data["confidence_threshold"]
    if not isinstance(threshold, (int, float)) or isinstance(threshold, bool) or not (0.0 <= threshold <= 1.0):
        raise ValueError("Panel config 'confidence_threshold' must be a float in [0.0, 1.0]")

    critics = data["critics"]
    if not isinstance(critics, list) or len(critics) == 0:
        raise ValueError("Panel config 'critics' must be a non-empty list")

    for idx, critic in enumerate(critics):
        if not isinstance(critic, dict):
            raise ValueError(f"Panel config critics[{idx}] must be a mapping")
        c_missing = sorted(CRITIC_REQUIRED_KEYS - set(critic.keys()))
        if c_missing:
            raise ValueError(f"Panel config critics[{idx}] missing required keys: {c_missing}")
        if not isinstance(critic["model"], str) or not critic["model"].strip():
            raise ValueError(f"Panel config critics[{idx}]['model'] must be a non-empty string")

    return data


def load_adjudicator(path: str | Path) -> dict:
    """Load and validate an adjudicator configuration."""
    data = load_config(path)
    missing = sorted(ADJUDICATOR_REQUIRED_KEYS - set(data.keys()))
    if missing:
        raise ValueError(f"Adjudicator config missing required keys: {missing}")

    if not isinstance(data["model"], str) or not data["model"].strip():
        raise ValueError("Adjudicator config 'model' must be a non-empty string")

    if not isinstance(data["anonymize_critics"], bool):
        raise ValueError("Adjudicator config 'anonymize_critics' must be a boolean")

    if not isinstance(data["randomize_order"], bool):
        raise ValueError("Adjudicator config 'randomize_order' must be a boolean")

    return data
