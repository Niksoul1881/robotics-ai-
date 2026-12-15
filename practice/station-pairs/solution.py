def select_station(rows, name):
    """Return a fresh list of (hour, degrees) for one station in input order."""
    raise NotImplementedError


def hourly_changes(points):
    """Return (end_hour, signed_change) only for consecutive hours."""
    raise NotImplementedError
