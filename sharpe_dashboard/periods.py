"""The periods that the dashboard offers."""

from datetime import date

# INFY returns the most and ITC ranks first here. It was chosen because it shows that, so it is
# an illustration and not a typical result. `rolling_winners` measures how typical it is.
EXAMPLE = (date(2020, 4, 1), date(2022, 12, 31))


def years_back(end: date, years: int) -> date:
    try:
        return end.replace(year=end.year - years)
    except ValueError:  # 29 February
        return end.replace(year=end.year - years, day=28)
