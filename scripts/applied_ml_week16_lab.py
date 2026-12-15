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


def nearest(frame, references):
    features = contrast(frame.grid)

    def distance(reference):
        return sum((a - b) ** 2 for a, b in zip(features, contrast(reference.grid)))

    match = min(references, key=distance)
    return match.surface, match.label, distance(match)


def leakage_demo(parts):
    queries = [frame for frame in parts["test"] if frame.lighting == "dim"]
    twins = [frame for frame in parts["test"] if frame.lighting == "bright"]
    independent = [
        frame for split in ("train", "validation") for frame in parts[split]
        if frame.lighting == "bright" and frame.surface != "T03"
    ]
    for label, references in (("paired", twins), ("disjoint", independent)):
        correct = 0
        for frame in queries:
            match, predicted, distance = nearest(frame, references)
            correct += predicted == frame.label
            print(f"probe {label} {frame.surface}: match={match} d2={distance:.4f} "
                  f"actual={frame.label} predicted={predicted}")
        print(f"probe {label}: correct={correct}/{len(queries)}")


def main():
    parts = fixture()
    print(f"disjoint surfaces={validate_groups(parts)}")
    for name, frames in parts.items():
        print(f"{name}: surfaces={len({f.surface for f in frames})} frames={len(frames)}")
    try:
        sibling = parts["train"][1]
        validate_groups({"train": parts["train"][:1], "test": [sibling]})
    except ValueError as error:
        print(f"cross-split surface rejected: {error}")
    else:
        raise AssertionError("Overlapping surface accepted")

    training = training_rows(parts["train"])
    validation = training_rows(parts["validation"])
    options = []
    for rate in (.2,2):
        weights,bias,_ = fit(training,rate,15)
        score = loss(validation, weights, bias)
        options.append((score, rate, weights, bias))
        print(f"validation rate={rate:g}: loss={score:.6f}")
    _,rate,weights,bias = min(options)
    print(f"frozen rate={rate:g} bias={bias:+.6f} "
          f"w5={weights[5]:+.6f} w6={weights[6]:+.6f} w9={weights[9]:+.6f}")

    def logit(frame):
        return dot(weights, contrast(frame.grid)) + bias

    def predict(frame):
        return int(logit(frame) > 0)

    for name, policy in [("neighbors",lambda f: int(neighbors(f.grid)>0)),("learned",predict)]:
        tp,fp,fn,tn = outcomes(parts["test"],policy)
        print(f"{name}: TP={tp} FP={fp} FN={fn} TN={tn}")
    for frame in parts["test"]:
        print(f"{frame.surface} {frame.lighting}: actual={frame.label} "
              f"pairs={neighbors(frame.grid)} logit={logit(frame):+.6f} "
              f"learned={predict(frame)}")

    # This separate diagnostic runs after the main model and metrics are fixed.
    leakage_demo(parts)


if __name__ == "__main__":
    main()
