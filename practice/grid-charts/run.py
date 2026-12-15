from pathlib import Path
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from hourly import audit, pd
from charts import draw_load, draw_errors

HERE = Path(__file__).resolve().parent


def select_day(date):
    path = HERE / "readings.csv"
    raw = pd.read_csv(path, keep_default_na=False, na_values=[""])
    full = audit(raw)
    start = pd.Timestamp(date, tz="UTC")
    if start != start.normalize():
        raise ValueError("Укажи дату без времени")
    day = full.loc[(full.index >= start) & (full.index < start + pd.Timedelta(days=1))]
    if len(day) != 24:
        raise ValueError("Нужен день с 1 января по 25 февраля 2024")
    return day


def render(day, folder):
    date = day.index[0].strftime("%Y-%m-%d")
    for name, draw, title in [("load", draw_load, "Нагрузка и прогноз"),
                              ("errors", draw_errors, "Факт − прогноз")]:
        fig, ax = plt.subplots(figsize=(8, 5), layout="constrained")
        try:
            ax.set_title(f"{title} · {date}")
            ax.set_xlabel("Начало часа, UTC")
            ax.set_ylabel("МВт")
            ax.set_xticks([0, 3, 6, 9, 12, 15, 18, 21, 23])
            ax.set_xlim(-0.7, 23.7)
            ax.set_axisbelow(True)
            ax.grid(axis="y", alpha=.25)
            draw(ax, day)
            ax.legend()
            fig.text(.5, .005, "Учебная копия · Supported by National Energy SO Open Data",
                     ha="center", size=9)
            fig.get_layout_engine().set(rect=(0, .05, 1, .95))
            fig.savefig(folder / f"{date}-{name}.png", dpi=150)
        finally:
            plt.close(fig)


if __name__ == "__main__":
    day = select_day(sys.argv[1] if len(sys.argv) > 1 else "2024-01-05")
    render(day, HERE)
    worst = day.error.abs().idxmax()
    print(f"pairs={day.error.count()}/24 worst={worst} error={day.error.loc[worst]:+.1f} MW")
