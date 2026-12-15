from compare import compare, read, score, HERE, FEATURES
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

out = HERE / "figures"
out.mkdir(exist_ok=True)
plt.rcParams.update({"font.size": 13, "axes.spines.top": False, "axes.spines.right": False,
                     "svg.hashsalt": "lags-v1", "svg.fonttype": "path"})
ink, rust, grey = "#00666c", "#ae4012", "#495774"
power = read()
train, valid, model = compare(power)
errors = valid[FEATURES+["linear"]].sub(valid.actual, axis=0).abs()


def panel(x, y):
    fig, ax = plt.subplots(figsize=(6, 4.5), layout="constrained")
    ax.set_xlabel(x)
    ax.set_ylabel(y)
    ax.grid(axis="y", alpha=.28)
    ax.set_axisbelow(True)
    return fig, ax


def save(name):
    ax.legend(fontsize=11, loc="best")
    path = out / (name + ".svg")
    fig.savefig(path, metadata={"Date": None})
    lines = path.read_text(encoding="utf8").splitlines()
    path.write_text("\n".join(line.rstrip() for line in lines) + "\n", encoding="utf8", newline="\n")
    plt.close(fig)


fig, ax = panel("Начало часа, UTC", "Мощность, МВт")
for date, style, color, label in [("2024-02-19","s--",grey,"19 фев · пн"),
                                  ("2024-02-25","^:",rust,"25 фев · вс"),
                                  ("2024-02-26","o-",ink,"26 фев · пн")]:
    day = power.loc[date]
    ax.plot(day.index.hour, day, style, color=color, label=label, ms=4)
ax.set_xticks([0,4,8,12,16,20,23])
ax.set_ylim(16000, 54000)
save("sources")

fig, ax = panel("26 февраля · начало часа, UTC", "Мощность, МВт")
day = valid.iloc[:24]
for col, style, color, label in [("actual","o-",ink,"Факт"),("lag_1","s--",rust,"Час назад"),
                                  ("linear","^:",grey,"Регрессия")]:
    ax.plot(day.index.hour, day[col], style, color=color, label=label, ms=4, lw=2)
ax.set_xticks([0,4,8,12,16,20,23])
ax.set_ylim(16000, 54000)
save("first")

fig, ax = panel("Способ прогноза", "MAE, МВт")
bars = ax.bar(["Час", "Сутки", "Неделя", "Модель"], score(valid),
              color=[grey, grey, grey, ink], label="336 общих часов")
ax.bar_label(bars, fmt="%.1f", padding=4)
ax.set_ylim(0, 2450)
save("mae")

fig, ax = panel("Начало целевого часа, UTC", "MAE, МВт")
profile = errors.groupby(errors.index.hour).mean()
for col, style, color, label in [("lag_1","s--",rust,"Час назад"),("linear","o-",ink,"Регрессия")]:
    ax.plot(profile.index, profile[col], style, color=color, label=label, ms=5, lw=2)
ax.set_xticks([0,4,7,10,13,16,19,22])
ax.set_ylim(0, 5400)
save("hours")

fig, ax = panel("День проверки, начиная с 26 февраля", "Выигрыш в MAE, МВт")
gain = (errors.lag_1-errors.linear).groupby(errors.index.normalize()).mean()
ax.bar(range(1,15), gain, color=ink, label="Повтор часа минус регрессия")
ax.set_xticks([1,3,5,7,9,11,13,14])
ax.set_ylim(0, 1000)
save("gain")
