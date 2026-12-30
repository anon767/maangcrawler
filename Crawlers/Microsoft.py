from .Eightfold import Eightfold, _day
from .Job import Job

# gcsservices.careers.microsoft.com no longer resolves; Microsoft moved to Eightfold.


class Microsoft(Eightfold):
    company = "microsoft"
    base = "https://apply.careers.microsoft.com"

    def fetch(self, start):
        return self.get(f"{self.base}/api/pcsx/search?domain=microsoft.com&query=&location=&start={start}").json()["data"]

    def to_job(self, p):
        desc = " / ".join(x for x in (p.get("department"), p.get("workLocationOption")) if x)
        return Job(company=self.company, title=p["name"], date=_day(p.get("postedTs")), desc=desc,
                   id=p.get("displayJobId") or p["id"], location="; ".join(p.get("locations") or []),
                   url=self.base + p["positionUrl"] if p.get("positionUrl") else self.base)
