from datetime import datetime, timezone
from typing import List

from .Crawler import Crawler
from .Job import Job


def _day(ts):
    return datetime.fromtimestamp(ts, timezone.utc).date() if ts else None


class Eightfold(Crawler):
    """Netflix and Microsoft both moved their careers sites to Eightfold."""
    company = ""
    base = ""
    domain = ""

    def get_jobs(self) -> List[Job]:
        jobs, start = [], 0
        while True:
            data = self.fetch(start)
            positions, total = data["positions"], data["count"]
            if not positions:
                break
            jobs.extend(self.to_job(p) for p in positions)
            start += len(positions)
            if start >= total or start > 20000:
                break
        return jobs
