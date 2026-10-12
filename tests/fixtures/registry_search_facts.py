"""Test-only offer facts for a synthetic registered Tours agency."""

FILTERS = dict(origin_city='partial', destination='partial', dates='partial',
               duration='partial', price='partial', stars='partial',
               meal_plan='partial', transport='partial', availability='partial',
               live_quote=False)


def origin_city(location):
    return None


def trip_kind(bundle, duration, departures, modes, stays):
    return 'package'


def base_line(line):
    return False
