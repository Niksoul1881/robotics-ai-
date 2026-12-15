rows = [
    ("A", 6, 80),
    ("B", 6, 120),
    ("A", 7, 84),
    ("B", 7, 118),
    ("A", 8, 92),
    ("A", 10, 104),
    ("A", 11, 104),
]


def series(records, station):
    points = []
    for name, hour, level in records:
        if name == station:
            points.append((hour, level))
    return points


def rises(points, strict):
    result = []
    for i in range(1, len(points)):
        start, before = points[i - 1]
        end, after = points[i]
        if end <= start:
            raise ValueError("Check timestamps")
        if strict and end - start != 1:
            continue
        result.append((end, after - before))
    return result


if __name__ == "__main__":
    for station in ["A", "B"]:
        points = series(rows, station)
        print(station, points)
        print("all", rises(points, False))
        print("hour", rises(points, True))
