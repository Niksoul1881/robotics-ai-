from observations import ROWS
from solution import select_station, hourly_changes


if __name__ == "__main__":
    for station in ["north", "south"]:
        measurements = select_station(ROWS, station)
        print(station, measurements)
        print("changes:", hourly_changes(measurements))
