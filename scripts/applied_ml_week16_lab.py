"""Verify surface-level splits and evaluate a simple image classifier."""

from dataclasses import dataclass

from applied_ml_vision import image, neighbors
from applied_ml_week16_dot import contrast, dot
from applied_ml_week16_gradient import loss
from applied_ml_week16_steps import fit


@dataclass(frozen=True)
class Frame:
    surface: str
    lighting: str
    grid: tuple
    label: int


def surface(key, label, positions, delta):
    return [Frame(key,light,image(background,background-delta,positions),label)
            for light,background in [("bright",.85),("dim",.55)]]


def fixture():
    return {
        "train": surface("T01",1,{(1,1),(1,2)},.43)
                 + surface("T02",0,{(0,0),(3,3)},.4)
                 + surface("T03",0,set(),.4),
        "validation": surface("V01",1,{(1,1),(1,2)},.39)
                      + surface("V02",0,{(0,1),(3,2)},.38),
        "test": surface("E01",1,{(1,1),(1,2)},.41)
                + surface("E02",1,{(2,1),(2,2)},.41)
                + surface("E03",0,{(1,1),(1,2)},.29)
                + surface("E04",0,{(0,1),(3,2)},.37),
    }


def validate_groups(parts):
    memberships = {}
    for split, frames in parts.items():
        for frame in frames:
            previous = memberships.setdefault(frame.surface,split)
            if previous != split:
                raise ValueError(f"{frame.surface} appears in {previous} and {split}")
    return len(memberships)


def training_rows(frames):
    return [(contrast(frame.grid),frame.label) for frame in frames]


def outcomes(frames, predict):
    pairs = [(frame.label,predict(frame)) for frame in frames]
    return tuple(pairs.count(item) for item in [(1,1),(0,1),(1,0),(0,0)])


def main():
    parts = fixture()
    print(f"disjoint surfaces={validate_groups(parts)}")
    for name, frames in parts.items():
        print(f"{name}: surfaces={len({f.surface for f in frames})} frames={len(frames)}")
    try:
        validate_groups({**parts,"test": parts["test"]+[parts["train"][0]]})
    except ValueError:
        print("cross-split surface rejected")
    else:
        raise AssertionError("Overlapping surface accepted")

    training = training_rows(parts["train"])
    validation = training_rows(parts["validation"])
    options = []
    for rate in (.2,2):
        weights,bias,_ = fit(training,rate,15)
        options.append((loss(validation,weights,bias),rate,weights,bias))
    _,rate,weights,bias = min(options)
    print(f"frozen rate={rate:g}")
    predict = lambda frame: int(dot(weights,contrast(frame.grid))+bias > 0)
    for name, policy in [("neighbors",lambda f: int(neighbors(f.grid)>0)),("learned",predict)]:
        tp,fp,fn,tn = outcomes(parts["test"],policy)
        print(f"{name}: TP={tp} FP={fp} FN={fn} TN={tn}")
    for key in ("E01","E02"):
        matching = [f for f in parts["test"] if f.surface == key]
        print(f"{key}: learned hits={sum(map(predict,matching))}/{len(matching)}")


if __name__ == "__main__":
    main()
