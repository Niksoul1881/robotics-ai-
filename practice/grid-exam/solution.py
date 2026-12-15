def predict(rows, at):
    """Return MW of the latest available measurement, or None."""
    raise NotImplementedError


def evaluate(rows, hours):
    """Return (number of predictions, number scored, MAE or None)."""
    raise NotImplementedError
