# time_interval_splitter.py
from datetime import datetime, timedelta

class TimeIntervalSplitter:
    @staticmethod
    def is_leap_year(year):
        return (year % 4 == 0) and (year % 100 != 0 or year % 400 == 0)

    @staticmethod
    def get_days_in_month(year, month):
        days_in_month = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
        if month == 2 and TimeIntervalSplitter.is_leap_year(year):
            return 29
        return days_in_month[month - 1]

    @staticmethod
    def format_datetime_iso(dt):
        # bewahrt vorhandenen Offset (+01:00/+02:00)
        return dt.strftime("%Y-%m-%dT%H:%M:%S") + dt.strftime("%z")[:3] + ":" + dt.strftime("%z")[3:]

    @staticmethod
    def split_time_range(start_date, end_date):
        """
        Teilt [start_date, end_date] in Monats-Scheiben, respektiert den exakten end_date
       .
        """
        start = datetime.fromisoformat(start_date)
        end = datetime.fromisoformat(end_date)
        intervals = []

        cur = start
        while cur <= end:
            days_in_month = TimeIntervalSplitter.get_days_in_month(cur.year, cur.month)
            # Monatsende 23:59:00 mit gleichem Offset wie cur
            month_end = cur.replace(day=days_in_month, hour=23, minute=59, second=0)
            # begrenzen auf echtes end
            seg_end = month_end if month_end <= end else end

            intervals.append((
                TimeIntervalSplitter.format_datetime_iso(cur),
                TimeIntervalSplitter.format_datetime_iso(seg_end),
            ))

            # nächster Monat 00:00:00
            if cur.month == 12:
                cur = cur.replace(year=cur.year + 1, month=1, day=1, hour=0, minute=0, second=0)
            else:
                cur = cur.replace(month=cur.month + 1, day=1, hour=0, minute=0, second=0)

        return intervals
