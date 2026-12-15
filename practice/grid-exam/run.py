import csv
from pathlib import Path
from solution import predict, evaluate


def read():
    with Path(__file__).with_name("sensor.csv").open(encoding="utf-8") as f:
        return [tuple(map(int, row)) for row in list(csv.reader(f))[1:]]


if __name__ == "__main__":
    rows = read()
    hours = list(range(9))
    for t in hours:
        print(t, predict(rows, t))
    print("issued, scored, MAE:", evaluate(rows, hours))
