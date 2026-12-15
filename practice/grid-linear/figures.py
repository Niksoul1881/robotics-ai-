"""Build the five diagrams used in the chapter from forecast.py."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from forecast import POWER, forecast

OUT = Path(__file__).resolve().parent / "figures"
INK, BLUE, ORANGE = "#162e44", "#006e70", "#b74716"
plt.rcParams.update({"font.size": 13, "text.color": INK, "axes.labelcolor": INK,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "svg.fonttype": "path", "svg.hashsalt": "grid-linear-v1"})


def panel(x, y):
    fig, ax = plt.subplots(figsize=(6.1, 4.5), layout="constrained")
    ax.set_xlabel(x)
    ax.set_ylabel(y, fontsize=11 if len(y) > 30 else 13)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#dce6eb")
    return fig, ax


def save(fig, ax, name, loc="best"):
    if loc:
        ax.legend(loc=loc, fontsize=11, framealpha=0.96)
    path = OUT / (name + ".svg")
    fig.savefig(path, metadata={"Date": None})
    lines = path.read_text(encoding="utf8").splitlines()
    path.write_text("\n".join(line.rstrip() for line in lines) + "\n", encoding="utf8")
    plt.close(fig)


def build():
    OUT.mkdir(exist_ok=True)
    model, actual, base, pred = forecast(POWER)
    h = np.arange(6, 12)
    fig, ax = panel("Час, UTC", "Мощность, МВт")
    ax.plot(range(6), POWER[:6], "o-", color=BLUE, lw=2, label="Известно к 05:00")
    ax.plot(h, actual, "s--", color=ORANGE, lw=2, label="Проверка с 06:00")
    ax.axvline(5.5, color=INK, ls=":")
    ax.set_xticks(range(12))
    ax.set_ylim(78, 109)
    save(fig, ax, "timeline", "upper left")
    fig, ax = panel("Предыдущий замер, МВт", "Следующий замер, МВт")
    x = np.arange(79, 99)
    ax.plot(x, x, "--", color=ORANGE, label="Повторить прошлое")
    ax.plot(x, model.predict(x[:, None]), color=BLUE, lw=2, label="Регрессия")
    ax.scatter(POWER[:5], POWER[1:6], s=62, zorder=4, color=INK, label="Пять пар")
    ax.set_xticks(POWER[:5])
    ax.set_ylim(77, 103)
    save(fig, ax, "pairs", "upper left")
    fig, ax = panel("Наклон прямой", "Сумма квадратов, МВт²")
    xx = np.array(POWER[:5])
    yy = np.array(POWER[1:6])
    slopes = np.linspace(0, 1.2, 121)
    loss = np.sum((yy - yy.mean() - slopes[:, None] * (xx - xx.mean()))**2, axis=1)
    j = np.argmin(loss)
    ax.plot(slopes, loss, color=BLUE, lw=3, label="Через среднюю точку")
    ax.scatter(slopes[j], loss[j], color=ORANGE, s=90, zorder=4)
    ax.annotate(f"Минимум при {slopes[j]:.1f}".replace(".", ","), (slopes[j], loss[j]),
                xytext=(0, 34), textcoords="offset points", ha="center",
                arrowprops={"arrowstyle": "->", "color": INK})
    ax.set_ylim(0, 105)
    save(fig, ax, "loss", "upper center")
    fig, ax = panel("Час прогноза, UTC", "Мощность, МВт")
    for a, mark, c, name in [(actual, "o-", INK, "Факт"), (base, "s--", ORANGE, "Правило"),
                              (pred, "^:", BLUE, "Модель")]:
        ax.plot(h, a, mark, lw=2.2, ms=7, color=c, label=name)
    ax.set_ylim(82, 111)
    ax.set_xticks(h)
    save(fig, ax, "test", "upper left")
    fig, ax = panel("Час прогноза, UTC", "Ошибка правила минус ошибка модели, МВт")
    diff = np.abs(actual - base) - np.abs(actual - pred)
    diff[np.abs(diff) < 1e-10] = 0
    bars = ax.bar(h, diff, color=[BLUE if v > 0 else ORANGE for v in diff])
    ax.axhline(0, color=INK, lw=1)
    ax.bar_label(bars, labels=[f"{v:+.1f}".replace(".", ",") if v else "0" for v in diff], padding=4)
    ax.set_ylim(-3.4, 4.4)
    ax.set_xticks(h)
    save(fig, ax, "gain", None)


if __name__ == "__main__":
    build()
