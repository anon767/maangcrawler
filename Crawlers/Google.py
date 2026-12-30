import json
from datetime import datetime, timezone
from typing import List

from .Crawler import Crawler
from .Job import Job

GOOGLEURL = "https://www.google.com/about/careers/applications/_/HiringCportalFrontendUi/data/batchexecute"
# the 8th element of the inner array is the 1-based page number (20 jobs per page)
FREQ = '[[["r06xKb","[[null,[],[],[],null,null,[],%d,null,null,null,null,null,[],[],null,[2]]]",null,"3"]]]'


class Google(Crawler):
    def parse_job_page(self, i):
        r = self.post(GOOGLEURL, data={"f.req": FREQ % i},
                      headers={"Content-Type": "application/x-www-form-urlencoded"})
        text = "\n".join(r.text.splitlines()[2:])
        return json.loads(json.loads(text)[0][2])

    def get_jobs(self) -> List[Job]:
        jobs = []
        for i in range(1, 500):
            page = self.parse_job_page(i)
            if not page or not page[0]:
                break
            for j in page[0]:
                # j[8] is the locale ("en-US"), the old crawler stored that as location. j[9] is the location list.
                loc = "; ".join(l[0] for l in (j[9] or []) if l) or "N/A"
                desc = (j[10] or [None, ""])[1] or (j[3] or [None, ""])[1]
                posted = datetime.fromtimestamp(j[12][0], timezone.utc).date() if j[12] else None
                jobs.append(Job(company="google", title=j[1], date=posted, desc=desc, id=j[0], location=loc,
                                url="https://www.google.com/about/careers/applications/jobs/results/{}".format(j[0])))
        return jobs
