from typing import List

from .Crawler import Crawler
from .Job import Job

# OpenAI publishes via Ashby's public posting API.
BOARD = "https://api.ashbyhq.com/posting-api/job-board/openai?includeCompensation=true"


def _loc_str(item):
    if isinstance(item, str):
        return item
    if isinstance(item, dict):
        return item.get("location") or item.get("locationName") or item.get("name")
    return None


class OpenAI(Crawler):
    company = "openai"

    def get_jobs(self) -> List[Job]:
        data = self.get(BOARD).json()
        jobs = []
        for j in data.get("jobs", []):
            if j.get("isListed") is False:
                continue
            locs = [j.get("location")] + [_loc_str(s) for s in (j.get("secondaryLocations") or [])]
            loc = "; ".join(dict.fromkeys(x for x in locs if x)) or "N/A"
            desc = " / ".join(x for x in (j.get("department"), j.get("team")) if x)
            when = (j.get("publishedAt") or "")[:10]
            jobs.append(Job(company=self.company, title=j.get("title"), date=when, desc=desc,
                            id=j.get("id"), location=loc, url=j.get("jobUrl") or j.get("applyUrl")))
        return jobs
