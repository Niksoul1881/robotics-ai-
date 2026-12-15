"""Draw the five figures from the same file and audit used in the chapter."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from hourly import HERE, audit, pd

OUT = HERE / "figures"
OUT.mkdir(exist_ok=True)
data = HERE / "readings.csv"
if not data.exists():
    data = HERE.parent / "grid-sql" / "readings.csv"
table = audit(pd.read_csv(data, keep_default_na=False, na_values=[""]))
plt.rcParams.update({"font.size": 13, "axes.spines.top": False, "axes.spines.right": False,
                     "svg.hashsalt": "utc-index", "svg.fonttype": "path"})
ink, rust = "#00666c", "#ae4012"


def panel(label, y="Мощность, МВт"):
    fig, ax = plt.subplots(figsize=(6, 4.5), layout="constrained")
    ax.set_xlabel(label)
    ax.set_ylabel(y)
    ax.grid(axis="y", alpha=.28)
    ax.set_axisbelow(True)
    return fig, ax


def save(name):
    ax.legend(fontsize=11, loc="best")
    path = OUT / (name + ".svg")
    fig.savefig(path, metadata={"Date": None})
    lines = path.read_text(encoding="utf8").splitlines()
    path.write_text("\n".join(line.rstrip() for line in lines) + "\n", encoding="utf8", newline="\n")
    plt.close(fig)


day = table.loc["2024-01-05"].iloc[:6]
fig, ax = panel("5 января · начало часа, UTC")
ax.plot(day.index.hour, day.mw, "o-", color=ink, lw=2.5, label="Получено")
ax.plot([1, 3], day.mw.iloc[[1, 3]], "--", color=rust, lw=2, label="После удаления строки")
ax.axvline(2, color="#586578", linestyle=":")
ax.set_xticks(range(6))
save("gap")

bad = table[table.mw.isna()]
fig, ax = panel("Дата и час, UTC", "Количество")
for shift, col, label, color, hatch in [(-.18, "size", "Сообщения", ink, ""), (.18, "count", "Числа", rust, "//")]:
    bars = ax.bar([i + shift for i in range(len(bad))], bad[col], .34, label=label, color=color, hatch=hatch)
    ax.bar_label(bars, padding=4)
ax.set_xticks(range(3), bad.index.strftime("%d.%m\n%H:%M"))
ax.set_yticks([0, 1, 2])
ax.set_ylim(0, 2.85)
save("counts")

morning = table.loc["2024-01-15"].iloc[4:11]
fig, ax = panel("15 января · начало часа, UTC")
ax.plot(morning.index.hour, morning.mw, "o-", label="Факт", color=ink, lw=2)
ax.plot(morning.index.hour, morning.forecast, "s--", label="Повтор", color=rust, lw=2)
ax.set_xticks(morning.index.hour)
save("morning")

fig, ax = panel("15 января · начало часа, UTC", "Факт − прогноз, МВт")
ax.bar(morning.index.hour, morning.error, color=ink, label="Ошибка со знаком")
ax.axhline(0, color="black", lw=1)
ax.set_xticks(morning.index.hour)
ax.set_ylim(-1800, 8200)
save("signed")

fig, ax = panel("Начало целевого часа, UTC", "Средний модуль ошибки, МВт")
profile = table.error.abs().groupby(table.index.hour).mean()
ax.plot(profile.index, profile, "o-", color=ink, label="По часам суток", lw=2, ms=5)
ax.axhline(table.error.abs().mean(), color=rust, ls="--", label="Все пары")
ax.set_xticks([0, 4, 7, 10, 13, 16, 19, 22])
ax.set_ylim(0, 5600)
save("profile")
