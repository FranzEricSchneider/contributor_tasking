"""
Main entry point for the program.

Setup information should be json with the following structure:

{
  "start": "2026-01-01",
  "end": "2026-12-31",
  "people": {
    "Johnson": {
      "share": 2,
      "weekend_share": 1,
      "preceding_weekends_worked": 0
    },
    "Smith": {
      "share": 3,
      "weekend_share": 2,
      "preceding_weekends_worked": 2
    },
    ...
  },
  "partners": [
    [
      "Johnson",
      "Smith"
    ],
    ...
  ],
  "daysoff": {
    "Johnson": [
      [
        "2026-01-01",
        "2026-01-08"
      ],
      "2026-01-17"
    ],
    ...
  }
}
"""

import argparse
import json
from datetime import date
from pathlib import Path

import dates
import personnel
import rules
import scoring


def validate_setup(setup):
    assert isinstance(setup, dict), "Setup must be a dictionary"
    assert "people" in setup, "Setup must contain 'people'"
    assert "partners" in setup, "Setup must contain 'partners'"
    assert isinstance(setup["people"], dict), "Setup['people'] must be a dictionary"
    assert isinstance(setup["partners"], list), "Setup['partners'] must be a list"

    people = set()
    for person in setup["people"]:
        assert person not in people, f"Person {person} appears multiple times in setup"
        people.add(person)
        assert isinstance(
            setup["people"][person]["share"], int
        ), f"Setup['people'][{person}]['share'] must be an integer"
        assert isinstance(
            setup["people"][person]["weekend_share"], int
        ), f"Setup['people'][{person}]['weekend_share'] must be an integer"
        assert isinstance(
            setup["people"][person]["preceding_weekends_worked"], int
        ), f"Setup['people'][{person}]['preceding_weekends_worked'] must be an integer"

    partnered = set()
    for partners in setup["partners"]:
        assert isinstance(partners, list), "Each partner must be a list"
        assert len(partners) == 2, "Each partner must have two people"
        for person in partners:
            assert person in people, f"Person {person} not found in setup['people']"
            assert (
                person not in partnered
            ), f"Person {person} appears multiple times in partners"
            partnered.add(person)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "setup", type=Path, help="File containing setup information (see docstring)"
    )
    parser.add_argument(
        "--num-tries", "-n", type=int, default=10000, help="Number of tries to run"
    )
    args = parser.parse_args()

    setup = json.load(args.setup.open("r"))
    validate_setup(setup)

    dates = {
        date: None
        for date in dates.date_range(
            date.fromisoformat(setup["start"]), date.fromisoformat(setup["end"])
        )
    }

    team = personnel.Personnel(setup)
    print(team)
    import ipdb

    ipdb.set_trace()

    results = []
    for i in range(args.num_tries):
        order = generate_order(dates, team)
        if order is None:
            continue
        results.append((order, score_order(order, team)))


if __name__ == "__main__":
    main()
