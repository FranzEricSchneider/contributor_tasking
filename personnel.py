from datetime import date

import dates


class Person:
    def __init__(
        self, name, partners, daysoff, share, weekend_share, preceding_weekends_worked
    ):
        self.name = name
        self.share = share
        self.weekend_share = weekend_share
        self.preceding_weekends_worked = preceding_weekends_worked
        self.partner = self.get_partner(partners)
        self.daysoff = self.get_daysoff(daysoff)

    def get_partner(self, partners):
        for partnership in map(set, partners):
            if self.name in partnership:
                return list(partnership - {self.name})[0]
        return None

    def get_daysoff(self, daysoff):
        vacations = []
        if self.name in daysoff:
            for vacation in daysoff[self.name]:
                if isinstance(vacation, list):
                    vacations.extend(
                        dates.date_range(
                            date.fromisoformat(vacation[0]),
                            date.fromisoformat(vacation[1]),
                        )
                    )
                else:
                    vacations.append(date.fromisoformat(vacation))
        return vacations

    def normalize_shares(self, sum_share, sum_weekend_share):
        self.share = self.share / sum_share
        self.weekend_share = self.weekend_share / sum_weekend_share

    def __str__(self):
        return (
            f"{self.name} (share: {self.share:.2f}, weekend_share: {self.weekend_share:.2f}"
            f", preceding_weekends_worked: {self.preceding_weekends_worked},"
            f" partner: {self.partner}, daysoff: {[str(d) for d in sorted(self.daysoff)]})"
        )


class Personnel:
    def __init__(self, setup):
        self.people = {
            name: Person(
                name, setup["partners"], setup["daysoff"], **setup["people"][name]
            )
            for name in setup["people"]
        }
        sum_share = sum(person.share for person in self.people.values())
        sum_weekend_share = sum(person.weekend_share for person in self.people.values())
        for person in self.people.values():
            person.normalize_shares(sum_share, sum_weekend_share)

    @property
    def names(self):
        return sorted(self.people.keys())

    def __str__(self):
        return "\n".join(str(person) for person in self.people.values())
