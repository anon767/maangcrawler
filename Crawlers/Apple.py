import json
import re
from typing import List

from .Crawler import Crawler
from .Job import Job

# The old /api/role/search + csrfToken API is gone (301 -> pagenotfound).
# The search page now server-renders its results as JSON in the HTML.
APPLEURL = "https://jobs.apple.com/en-us/search?page={}"
HYDRATION = re.compile(r'__staticRouterHydrationData = JSON\.parse\((".*?")\);', re.S)


class Apple(Crawler):
    def parse_job_page(self, i):
        m = HYDRATION.search(self.get(APPLEURL.format(i)).text)
        if not m:
            raise ValueError("Apple search page has no hydration data (layout changed?)")
        return json.loads(json.loads(m.group(1)))["loaderData"]["search"]

    def get_jobs(self) -> List[Job]:
        jobs = []
        first = self.parse_job_page(1)
        pages = -(-first["totalRecords"] // max(len(first["searchResults"]), 1))
        for i in range(1, pages + 1):
            page = first if i == 1 else self.parse_job_page(i)
            if not page["searchResults"]:
                break
            for j in page["searchResults"]:
                loc = ", ".join(l.get("name", "") for l in j.get("locations", [])) or "N/A"
                jobs.append(Job(company="apple", title=j["postingTitle"], date=j.get("postingDate"),
                                desc=j.get("jobSummary"), id=j["positionId"], location=loc,
                                url="https://jobs.apple.com/en-us/details/{}/{}".format(
                                    j["positionId"], j.get("transformedPostingTitle", ""))))
        return jobs
