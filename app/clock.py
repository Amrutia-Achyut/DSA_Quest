from datetime import date, timedelta


class SystemClock:
    """Default clock backed by the local system date."""

    def today(self) -> date:
        return date.today()


class FixedClock:
    """Controllable clock for deterministic tests."""

    def __init__(self, current_date: date):
        if not isinstance(current_date, date):
            raise TypeError("current_date must be a datetime.date instance")
        self._current_date = current_date

    def today(self) -> date:
        return self._current_date

    def set_date(self, new_date: date) -> None:
        if not isinstance(new_date, date):
            raise TypeError("new_date must be a datetime.date instance")
        self._current_date = new_date

    def advance(self, days: int) -> date:
        self._current_date = self._current_date + timedelta(days=days)
        return self._current_date
