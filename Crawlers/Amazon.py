from typing import List

from .Crawler import Crawler
from .Job import Job

AMAZONURL = "https://www.amazon.jobs/en/search.json?offset={}&result_limit={}&sort=recent"
JOBSPERPAGE = 100
MAX_OFFSET = 10000  # amazon.jobs refuses to page past 10k results


class Amazon(Crawler):
    def get_jobs(self) -> List[Job]:
        jobs = []
        offset = 0
        while offset < MAX_OFFSET:
            page = self.get(AMAZONURL.format(offset, JOBSPERPAGE)).json()
            if not page.get("jobs"):
                break
            for j in page["jobs"]:
                jobs.append(Job(company="amazon", title=j["title"], date=j.get("posted_date"),
                                desc=j.get("description_short"), id=j["id_icims"] if j.get("id_icims") else j["id"],
                                location=j.get("normalized_location") or j.get("location"),
                                url="https://www.amazon.jobs" + j["job_path"] if j.get("job_path")
                                else "https://www.amazon.jobs/en/jobs/{}".format(j["id"])))
            offset += JOBSPERPAGE
            if offset >= page.get("hits", 0):
                break
        return jobs
