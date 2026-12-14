"""Unit tests for YAML config loading and validation against real configs."""

from pathlib import Path

import pytest

from src.config import load_adjudicator, load_config, load_panel


def test_load_real_heterogeneous_panel() -> None:
    panel = load_panel("configs/heterogeneous.yaml")
    assert panel["name"] == "heterogeneous_panel"
    assert len(panel["critics"]) == 3
    assert [c["critic_id"] for c in panel["critics"]] == ["Critic_A", "Critic_B", "Critic_C"]
    assert panel["short_circuit_enabled"] is True


def test_load_real_homogeneous_and_single_panels() -> None:
    homo = load_panel("configs/homogeneous.yaml")
    assert len(homo["critics"]) == 3
    single = load_panel("configs/single_critic.yaml")
    assert len(single["critics"]) == 1


def test_load_real_adjudicator() -> None:
    adj = load_adjudicator("configs/adjudicator.yaml")
    assert adj["anonymize_critics"] is True
    assert adj["randomize_order"] is True
    assert adj["prompt_path"] == "configs/prompts/adjudicator_v1.md"


def test_load_config_missing_file_raises_value_error(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="not found"):
        load_config(tmp_path / "missing.yaml")


def test_malformed_panel_raises_value_error(tmp_path: Path) -> None:
    bad_panel = tmp_path / "bad_panel.yaml"
    bad_panel.write_text("name: broken\ncritics: []\n", encoding="utf-8")
    with pytest.raises(ValueError, match="missing required keys"):
        load_panel(bad_panel)

    empty_critics = tmp_path / "empty_critics.yaml"
    empty_critics.write_text(
        "\n".join(
            [
                "name: test",
                "description: desc",
                "seed: 42",
                "routing_mode: full",
                "confidence_threshold: 0.8",
                "short_circuit_enabled: true",
                "adjudicator_config: configs/adjudicator.yaml",
                "critics: []",
            ]
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="non-empty list"):
        load_panel(empty_critics)


def test_malformed_critic_entry_raises_value_error(tmp_path: Path) -> None:
    bad_critic = tmp_path / "bad_critic.yaml"
    bad_critic.write_text(
        "\n".join(
            [
                "name: test",
                "description: desc",
                "seed: 42",
                "routing_mode: full",
                "confidence_threshold: 0.8",
                "short_circuit_enabled: true",
                "adjudicator_config: configs/adjudicator.yaml",
                "critics:",
                "  - critic_id: Critic_A",
                "    provider: ollama",
            ]
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="critics\\[0\\] missing required keys"):
        load_panel(bad_critic)


def test_malformed_adjudicator_raises_value_error(tmp_path: Path) -> None:
    bad_adj = tmp_path / "bad_adj.yaml"
    bad_adj.write_text("provider: ollama\nmodel: ''\n", encoding="utf-8")
    with pytest.raises(ValueError, match="missing required keys"):
        load_adjudicator(bad_adj)
