"""Pytest tests for rules.py."""

from datetime import date, timedelta

import pytest

from dates import date_range
from personnel import Personnel
from rules import (
    Assignment,
    get_longest_run,
    no_partner_vacation,
    no_repeats,
    no_triple_weekends,
)


@pytest.fixture
def sample_setup() -> dict:
    """Create a sample setup dictionary for testing."""
    return {
        "people": {
            "Alice": {
                "share": 2,
                "weekend_share": 1,
                "preceding_weekends_worked": 0,
            },
            "Bob": {
                "share": 3,
                "weekend_share": 2,
                "preceding_weekends_worked": 0,
            },
            "Charlie": {
                "share": 2,
                "weekend_share": 1,
                "preceding_weekends_worked": 2,
            },
        },
        "partners": [
            ["Alice", "Bob"],
        ],
        "daysoff": {
            "Alice": ["2026-01-08"],
            "Bob": [["2026-01-10", "2026-01-12"]],
            "Charlie": [],
        },
    }


@pytest.fixture
def sample_team(sample_setup: dict) -> Personnel:
    """Create a sample Personnel object for testing."""
    return Personnel(sample_setup)


@pytest.fixture
def sample_assignments() -> list[Assignment]:
    """Create a sample list of assignments for testing."""
    return [
        Assignment([work_date], short=False)
        for work_date in date_range(date(2026, 1, 1), date(2026, 1, 31))
    ]


@pytest.fixture
def sample_date() -> date:
    """Create a sample date for testing."""
    return date(2026, 1, 15)


class TestNoRepeats:
    """Tests for the no_repeats function."""

    @pytest.mark.parametrize("this_is_short", [True, False])
    def test_with_empty_assignments(self, sample_date: date, this_is_short: bool):
        """Test that no_repeats returns True when there are no assignments."""
        assignments: list[Assignment] = []
        assert no_repeats("Alice", sample_date, this_is_short, assignments) is True

    @pytest.mark.parametrize("this_is_short", [True, False])
    def test_with_different_person(self, sample_date: date, this_is_short: bool):
        """Test that no_repeats returns True when assignment is for different person."""
        assignment = Assignment([sample_date], short=True)
        assignment.person = "Bob"
        assignments = [assignment]
        assert no_repeats("Alice", sample_date, this_is_short, assignments) is True

    @pytest.mark.parametrize("days_offset", [0, -1, 1])
    @pytest.mark.parametrize("existing_short", [True, False])
    @pytest.mark.parametrize("this_is_short", [True, False])
    def test_with_adjacent_dates(
        self,
        sample_date: date,
        days_offset: int,
        existing_short: bool,
        this_is_short: bool,
    ):
        """Test that no_repeats returns False when person is assigned on adjacent dates."""
        assignment_date = sample_date + timedelta(days=days_offset)
        assignment = Assignment([assignment_date], short=existing_short)
        assignment.person = "Alice"
        assignments = [assignment]

        # Expected result based on the new logic:
        # - Same date: always False
        # - Day before: True if existing is short
        # - Day after: True if new is short
        if days_offset == 0:
            expected = False
        elif days_offset == -1:
            expected = existing_short
        else:
            expected = this_is_short

        assert no_repeats("Alice", sample_date, this_is_short, assignments) is expected

    @pytest.mark.parametrize("existing_short", [True, False])
    @pytest.mark.parametrize("this_is_short", [True, False])
    def test_with_two_days_away(
        self,
        sample_date: date,
        existing_short: bool,
        this_is_short: bool,
    ):
        """Test that no_repeats returns True when person is assigned two days away."""
        two_days_away = sample_date + timedelta(days=2)
        assignment = Assignment([two_days_away], short=existing_short)
        assignment.person = "Alice"
        assignments = [assignment]
        assert no_repeats("Alice", sample_date, this_is_short, assignments) is True

    @pytest.mark.parametrize("this_is_short", [True, False])
    def test_with_multiple_dates_in_assignment(
        self, sample_date: date, this_is_short: bool
    ):
        """Test that no_repeats checks all dates in an assignment."""
        assignment = Assignment(
            [sample_date - timedelta(days=2), sample_date + timedelta(days=1)],
            short=True,
        )
        assignment.person = "Alice"
        assignments = [assignment]
        # The assignment has a date one day after sample_date, so it should fail if this_is_short is False
        # (because assign_date == date + 1 and not this_is_short)
        expected = this_is_short  # True if this_is_short, False otherwise
        assert no_repeats("Alice", sample_date, this_is_short, assignments) is expected


class TestNoPartnerVacation:
    """Tests for the no_partner_vacation function."""

    @pytest.mark.parametrize("this_is_short", [True, False])
    def test_when_partner_not_on_vacation(
        self, sample_team: Personnel, sample_date: date, this_is_short: bool
    ):
        """Test that no_partner_vacation returns True when partner is not on vacation."""
        # Alice's partner is Bob, and Bob is not on vacation on sample_date + 1
        # sample_date is 2026-01-15 (Thursday), so next day is Friday (not weekend)
        assert (
            no_partner_vacation("Alice", sample_date, this_is_short, sample_team)
            is True
        )

    def test_when_partner_on_vacation(self, sample_team: Personnel):
        """Test that no_partner_vacation returns False when partner is on vacation for short assignment."""
        # Alice's partner is Bob, who is on vacation from 2026-01-10 to 2026-01-12
        # If Alice works on 2026-01-11 (Sun), Bob will be on vacation next day 2026-01-12 (Mon)
        test_date = date(2026, 1, 11)
        assert no_partner_vacation("Alice", test_date, False, sample_team) is False

        # If the assignment is short, it should return True (no problem with partner being on vacation)
        assert no_partner_vacation("Alice", test_date, True, sample_team) is True

    @pytest.mark.parametrize(
        "check_date", date_range(date(2026, 1, 1), date(2026, 1, 31))
    )
    @pytest.mark.parametrize("this_is_short", [True, False])
    def test_when_no_partner(
        self, sample_team: Personnel, check_date: date, this_is_short: bool
    ):
        """Test that no_partner_vacation returns True when person has no partner."""
        # Charlie has no partner
        assert (
            no_partner_vacation("Charlie", check_date, this_is_short, sample_team)
            is True
        )

    @pytest.mark.parametrize("this_is_short", [True, False])
    def test_when_next_day_is_weekend(
        self, this_is_short: bool, sample_team: Personnel
    ):
        """Test that no_partner_vacation returns True when next day is a weekend."""
        # Friday, January 9, 2026 - next day is Saturday (weekend)
        friday = date(2026, 1, 9)
        # Bob is on vacation on 2026-01-10, but it's allowed because that is a weekend
        assert friday + timedelta(days=1) in sample_team.people["Bob"].daysoff
        assert no_partner_vacation("Alice", friday, this_is_short, sample_team) is True


class TestNoTripleWeekends:
    """Tests for the no_triple_weekends function."""

    def test_empty_assignments(self, sample_team: Personnel):
        """Test that no_triple_weekends allows up to 2 weekends in a row."""
        # Saturday, January 3, 2026
        saturday = date(2026, 1, 3)
        assignments: list[Assignment] = []
        # Alice has 0 preceding weekends, so 2 weekends should be allowed
        assert no_triple_weekends("Alice", saturday, assignments, sample_team) is True

    def test_with_preceding_weekends(
        self,
        sample_team: Personnel,
        sample_assignments: list[Assignment],
    ):
        """Test that no_triple_weekends considers preceding weekends."""
        # Saturday, January 3, 2026
        saturday = date(2026, 1, 3)
        # Charlie has 2 preceding weekends, so adding 1 more would make 3 total
        assert (
            no_triple_weekends("Charlie", saturday, sample_assignments, sample_team)
            is False
        )
        # Alice does not have any preceding weekends
        assert (
            no_triple_weekends("Alice", saturday, sample_assignments, sample_team)
            is True
        )

    def test_with_existing_assignments(
        self,
        sample_team: Personnel,
        sample_assignments: list[Assignment],
    ):
        """Test that no_triple_weekends considers existing weekend assignments."""

        # Set Alice to work on two consecutive weekends: Jan 3-4 and Jan 10-11, 2026
        sat1 = date(2026, 1, 3)
        sat2 = date(2026, 1, 10)
        for assignment in sample_assignments:
            if sat1 in assignment.dates or sat2 in assignment.dates:
                assignment.person = "Alice"

        # Trying to add a third weekend (Jan 17, 2026)
        sat3 = date(2026, 1, 17)
        assert (
            no_triple_weekends("Alice", sat3, sample_assignments, sample_team) is False
        )
        # But Charlie would be fine
        assert (
            no_triple_weekends("Charlie", sat3, sample_assignments, sample_team) is True
        )


class TestGetLongestRun:
    """Tests for the get_longest_run function."""

    def test_run_empty_list(self):
        """Test that get_longest_run returns 0 for empty list."""
        assert get_longest_run([]) == 0

    def test_run_all_false(self):
        """Test that get_longest_run returns 0 when all values are False."""
        assert get_longest_run([False, False, False]) == 0

    def test_run_single_true(self):
        """Test that get_longest_run returns 1 for single True."""
        assert get_longest_run([True]) == 1

    def test_run_single_run(self):
        """Test that get_longest_run returns correct length for single run."""
        assert get_longest_run([True, True, True, False]) == 3

    def test_run_multiple_runs(self):
        """Test that get_longest_run returns longest run when multiple exist."""
        assert get_longest_run([True, True, False, True, True, True, False, True]) == 3


class TestAssignment:
    """Tests for the Assignment class."""

    def test_check_people_available(
        self, sample_team: Personnel, sample_assignments: list[Assignment]
    ):
        """Test that check_people_available returns the correct people."""

        # Set Alice to work on two consecutive weekends: Jan 3-4 and Jan 10-11, 2026
        sat1 = date(2026, 1, 3)
        sat2 = date(2026, 1, 10)
        sat3 = date(2026, 1, 17)
        for assignment in sample_assignments:
            if sat1 in assignment.dates or sat2 in assignment.dates:
                assignment.person = "Alice"

        # Set Bob to work on a Wednesday: Jan 7, 2026
        wed = date(2026, 1, 7)
        for assignment in sample_assignments:
            if wed in assignment.dates:
                assignment.person = "Bob"

        # Alice can't work the first saturday because she is already working it
        # Charlie can't work the first weekend because he has 2 preceding weekends
        assignment = Assignment([sat1], short=False)
        assert assignment.check_people_available(sample_assignments, sample_team) == [
            "Bob"
        ]

        # Same logic for the first sunday
        assignment = Assignment([sat1 + timedelta(days=1)], short=False)
        assert assignment.check_people_available(sample_assignments, sample_team) == [
            "Bob"
        ]

        # Alice can't work the third weekend because she worked the previous two
        assignment = Assignment([sat3, sat3 + timedelta(days=1)], short=True)
        assert assignment.check_people_available(sample_assignments, sample_team) == [
            "Bob",
            "Charlie",
        ]

        # Bob can't work the day before Wednesday because of repeats
        assignment = Assignment([wed - timedelta(days=1)], short=False)
        assert assignment.check_people_available(sample_assignments, sample_team) == [
            "Alice",
            "Charlie",
        ]
        # But both of these are fine if the assignment is short
        assignment = Assignment([wed - timedelta(days=1)], short=True)
        assert assignment.check_people_available(sample_assignments, sample_team) == [
            "Alice",
            "Bob",
            "Charlie",
        ]

        # Alice can't work the 8th because she is on vacation
        # Bob can work the 8th because he worked the day before
        assignment = Assignment([date(2026, 1, 8)], short=False)
        assert assignment.check_people_available(sample_assignments, sample_team) == [
            "Charlie"
        ]
