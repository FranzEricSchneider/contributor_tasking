"""Utility functions for working with dates."""

from datetime import date, timedelta


def date_range(start: date, end: date) -> list[date]:
    """Generate a list of dates from start to end (inclusive)."""
    dates = []
    current_date = start
    while current_date <= end:
        dates.append(current_date)
        current_date += timedelta(days=1)
    return dates


def is_weekend(date: date) -> bool:
    return date.weekday() in [5, 6]
