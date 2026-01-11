"""
A series of checks to confirm that an ordering is valid. Each function should
check a single rule and return a boolean.
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import List

from dates import is_weekend
from personnel import Personnel


def no_repeats(
    person: str, date: date, this_is_short: bool, assignments: List[Assignment]
) -> bool:
    """
    Check that an existing assignment doesn't already have this person
    before or after the given date. It's okay though for an assignment to
    follow a short assignment.
    """
    for assignment in assignments:
        if assignment.person == person:
            for assign_date in assignment.dates:
                # Check if the assignment date is the same, one day before, or one day after
                if (
                    assign_date == date
                    or (  # It's not okay to come after an assignment if it's not short
                        assign_date == date - timedelta(days=1) and not assignment.short
                    )
                    or (  # It's not okay to come before an assignment if the new one isn't short
                        assign_date == date + timedelta(days=1) and not this_is_short
                    )
                ):
                    return False
    return True


def not_on_vacation(person: str, date: date, team: Personnel) -> bool:
    """
    Check that a person is not on vacation on the given date.
    """
    return date not in team.people[person].daysoff


def no_partner_vacation(
    person: str, date: date, this_is_short: bool, team: Personnel
) -> bool:
    """
    Partner can't be on vacation the following day unless the new assignment
    is short or the following day is a weekend.
    """
    if this_is_short:
        return True

    if is_weekend(date + timedelta(days=1)):
        return True

    person_metadata = team.people[person]
    if person_metadata.partner is None:
        return True

    partner = team.people[person_metadata.partner]
    return date + timedelta(days=1) not in partner.daysoff


def no_triple_weekends(
    person: str, date: date, assignments: List[Assignment], team: Personnel
) -> bool:
    """No more than 2 weekends in a row, including preceding weekends."""
    if not is_weekend(date):
        return True

    # Assuming that all represented weekends have a saturday
    saturdays = [
        date
        for assignment in assignments
        for date in assignment.dates
        if date.weekday() == 5
    ]
    working_weekends = [
        any(
            [
                (
                    (  # Treat this person as working the given date as a check
                        date == saturday or date == saturday + timedelta(days=1)
                    )
                    or (  # Check if this person is already working that weekend
                        assignment.person == person
                        and (
                            saturday in assignment.dates
                            or saturday + timedelta(days=1) in assignment.dates
                        )
                    )
                )
                for assignment in assignments
            ]
        )
        for saturday in saturdays
    ]

    preceding = team.people[person].preceding_weekends_worked
    if preceding > 0:
        working_weekends = [True] * preceding + working_weekends

    return get_longest_run(working_weekends) <= 2


def get_longest_run(values: List[bool]) -> int:
    """Get the longest run of True values in a list."""
    max_run = 0
    current = 0
    for value in values:
        if value:
            current += 1
            max_run = max(max_run, current)
        else:
            current = 0
    return max_run


class Assignment:
    def __init__(self, dates, short):
        self.dates = dates
        self.short = short
        self.person = None
        self.available_people = []

    def check_people_available(
        self, assignments: List[Assignment], team: Personnel
    ) -> List[str]:

        # Reset
        self.available_people = []

        for name, person in team.people.items():

            all_dates_good = True
            for date in self.dates:
                flags = [
                    not_on_vacation(name, date, team),
                    no_repeats(name, date, self.short, assignments),
                    no_partner_vacation(name, date, self.short, team),
                    no_triple_weekends(name, date, assignments, team),
                ]
                if not all(flags):
                    all_dates_good = False

            if all_dates_good:
                self.available_people.append(name)

        return sorted(self.available_people)
