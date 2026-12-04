"""Expand explicitly bounded leave dates before extracting daily claims."""
from datetime import date, timedelta
import re


FULL_RANGE = re.compile(
    r'(?<![\w/])(?P<d1>\d{1,2})/(?P<m1>\d{1,2})(?:/(?P<y1>20\d{2}))?'
    r'\s*(?:[-–—]|đến|tới)\s*'
    r'(?P<d2>\d{1,2})/(?P<m2>\d{1,2})(?:/(?P<y2>20\d{2}))?(?![\w/])', re.I)


def expand_leave_ranges(text, reference_year):
    def expand(match):
        try:
            year = int(match['y1'] or match['y2'] or reference_year)
            start = date(year, int(match['m1']), int(match['d1']))
            end_year = int(match['y2'] or year + (int(match['m2']) < start.month))
            end = date(end_year, int(match['m2']), int(match['d2']))
        except ValueError:
            return match[0]
        count = (end-start).days
        if not 0 <= count <= 62:
            return match[0]
        return ', '.join((start+timedelta(days=i)).strftime('%d/%m/%Y')
                         for i in range(count+1))
    return FULL_RANGE.sub(expand, text)
