from .Eightfold import Eightfold, _day
from .Job import Job

# jobs.netflix.com/api/search now 404s with HTML (that crash-looped the site on 2026-10-23)


class Netflix(Eightfold):
    company = "netflix"
    base = "https://explore.jobs.netflix.net"

    def fetch(self, start):
        return self.get(f"{self.base}/api/apply/v2/jobs?domain=netflix.com&start={start}&num=10").json()

    def to_job(self, p):
        desc = " / ".join(x for x in (p.get("department"), p.get("business_unit"), p.get("work_location_option")) if x)
        return Job(company=self.company, title=p["name"], date=_day(p.get("t_create")), desc=desc,
                   id=p.get("display_job_id") or p["id"], location="; ".join(p.get("locations") or []),
                   url=p.get("canonicalPositionUrl") or f"{self.base}/careers/job/{p['id']}")
