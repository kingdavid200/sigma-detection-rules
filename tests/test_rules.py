import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from sigma_check import load_rule, rule_matches  # noqa: E402

RULES = sorted((ROOT / "rules").glob("*.yml"))
REQUIRED = {"title", "id", "status", "description", "logsource", "detection", "level", "tags"}


@pytest.mark.parametrize("path", RULES, ids=lambda p: p.stem)
def test_rule_has_required_fields(path):
    assert REQUIRED <= set(load_rule(path))


@pytest.mark.parametrize("path", RULES, ids=lambda p: p.stem)
def test_rule_matches_samples(path):
    rule = load_rule(path)
    cases = json.loads((ROOT / "tests" / "logs" / f"{path.stem}.json").read_text())
    for event in cases["should_match"]:
        assert rule_matches(rule, event), f"missed: {event}"
    for event in cases["should_not_match"]:
        assert not rule_matches(rule, event), f"false positive: {event}"


def test_rule_ids_are_unique():
    ids = [load_rule(p)["id"] for p in RULES]
    assert len(ids) == len(set(ids))
