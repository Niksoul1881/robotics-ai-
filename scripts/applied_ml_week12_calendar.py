"""Verify that missed facts do not change the expected forecast calendar."""

from datetime import timedelta

from applied_ml_forecast import ASSORTMENT, START, evaluate, indexed, report, synthetic_panel


def fact_status(facts, key):
    if key not in facts:
        return "missing_row"
    if facts[key] is None:
        return "unclosed"
    return "known"


def main():
    first = START + timedelta(days=14)
    last = START + timedelta(days=20)
    source = synthetic_panel()
    full = evaluate(source, first, last)
    damaged = [
        row for row in source
        if row.sku != "B" and (row.sku, row.day) != ("A", first + timedelta(days=2))
    ]
    result = evaluate(damaged, first, last)
    full_keys = {row[:2] for row in full}
    expected = {row[:2] for row in result}
    assert full_keys == expected and len(result) == len(expected) == 14
    later_start = {**ASSORTMENT, "B": (first + timedelta(days=2), last)}
    active = evaluate(damaged, first, last, later_start)
    later_keys = {row[:2] for row in active}
    assert full_keys - later_keys == {("B", first), ("B", first + timedelta(days=1))}
    assert later_keys <= full_keys and len(active) == len(later_keys) == 12

    report("original", full)
    report("missing source", result)
    report("B starts later", active)

    facts = indexed(damaged)
    observed = {key for key in facts if first <= key[1] <= last}
    missing = expected - observed
    unexpected = observed - expected
    print(f"key audit: expected={len(expected)} observed={len(observed)} "
          f"missing rows={len(missing)} unexpected rows={len(unexpected)}")
    assert len(missing) == 8 and not unexpected
    facts_driven = [row for row in result if row[:2] in observed]
    report("facts-driven diagnostic", facts_driven)

    assert [fact_status(facts, row[:2]) for row in result[:3]] == [
        "known", "unclosed", "missing_row",
    ]
    for sku, day, forecast, fact in result[:3]:
        print(f"{sku} {day}: forecast={forecast} fact={fact} "
              f"status={fact_status(facts, (sku, day))}")


if __name__ == "__main__":
    main()
