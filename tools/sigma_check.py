"""Minimal Sigma rule evaluator used to test the rules in this repo.

Supports field modifiers contains, startswith, endswith, all, and the
conditions 'and', 'or', 'not' over named selections. It is a test aid,
not a replacement for pySigma.
"""
import re
import yaml


def _match_value(event_value, pattern, mods):
    if event_value is None:
        return False
    v, p = str(event_value).lower(), str(pattern).lower()
    if "contains" in mods:
        return p in v
    if "startswith" in mods:
        return v.startswith(p)
    if "endswith" in mods:
        return v.endswith(p)
    return v == p


def _eval_selection(sel, event):
    for key, patterns in sel.items():
        field, *mods = key.split("|")
        if not isinstance(patterns, list):
            patterns = [patterns]
        results = [_match_value(event.get(field), p, mods) for p in patterns]
        ok = all(results) if "all" in mods else any(results)
        if not ok:
            return False
    return True


def _evaluate(condition, names):
    """Evaluate a Sigma condition (and / or / not / parentheses) without eval()."""
    tokens = re.findall(r"\(|\)|[A-Za-z_][A-Za-z0-9_]*", condition)
    pos = 0

    def peek():
        return tokens[pos] if pos < len(tokens) else None

    def take():
        nonlocal pos
        pos += 1
        return tokens[pos - 1]

    def parse_or():
        value = parse_and()
        while peek() == "or":
            take()
            value = parse_and() or value
        return value

    def parse_and():
        value = parse_not()
        while peek() == "and":
            take()
            value = parse_not() and value
        return value

    def parse_not():
        if peek() == "not":
            take()
            return not parse_not()
        if peek() == "(":
            take()
            value = parse_or()
            take()  # closing parenthesis
            return value
        return names[take()]

    return parse_or()


def rule_matches(rule, event):
    det = rule["detection"]
    names = {k: _eval_selection(v, event) for k, v in det.items() if k != "condition"}
    return _evaluate(det["condition"], names)


def load_rule(path):
    with open(path) as f:
        return yaml.safe_load(f)
