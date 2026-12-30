from typing import List

from .Crawler import Crawler
from .Job import Job

# Anthropic publishes via Greenhouse. ?content=true returns the full HTML JD too,
# but we only keep the department as the short desc, like the other crawlers.
BOARD = "https://boards-api.greenhouse.io/v1/boards/anthropic/jobs?content=true"


class Anthropic(Crawler):
    company = "anthropic"

    def get_jobs(self) -> List[Job]:
        data = self.get(BOARD).json()
        jobs = []
        for j in data.get("jobs", []):
            loc = (j.get("location") or {}).get("name") or "N/A"
            depts = ", ".join(d.get("name", "") for d in (j.get("departments") or []) if d.get("name"))
            when = (j.get("updated_at") or j.get("first_published") or "")[:10]
            jobs.append(Job(company=self.company, title=j.get("title"), date=when, desc=depts,
                            id=j.get("id"), location=loc, url=j.get("absolute_url")))
        return jobs
