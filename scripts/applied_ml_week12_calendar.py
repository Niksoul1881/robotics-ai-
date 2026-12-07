"""Verify that missed facts do not change the expected forecast calendar."""

from datetime import timedelta

from applied_ml_forecast import ASSORTMENT, START, evaluate, synthetic_panel


def main():
    first = START + timedelta(days=14)
    last = START + timedelta(days=20)
    source = synthetic_panel()
    full = evaluate(source, first, last)
    damaged = [row for row in source
               if row.sku == "A" and row.day != first+timedelta(days=2)]
    result = evaluate(damaged, first, last)
    assert [row[:2] for row in full] == [row[:2] for row in result]
    later_start = {**ASSORTMENT, "B": (first+timedelta(days=2), last)}
    active = evaluate(damaged, first, last, later_start)
    assert len(active) == 12

    for name, rows in [("original", full), ("missing source", result),
                       ("B starts later", active)]:
        predictions = sum(r[2] is not None for r in rows)
        known = sum(r[3] is not None for r in rows)
        print(f"{name}: releases={len(rows)} forecasts={predictions} facts={known}")
    a_zero, a_unclosed, a_missing = result[:3]
    assert [r[-1] for r in [a_zero, a_unclosed, a_missing]] == [0, None, None]
    for sku, day, forecast, fact in result[:3]:
        print(f"{sku} {day}: forecast={forecast} fact={fact}")


if __name__ == "__main__":
    main()
