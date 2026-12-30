import json
import time
from datetime import date
from typing import List

from .Crawler import Crawler
from .Job import Job

METAURL = "https://www.metacareers.com/jobs/"
CHROMEDRIVER = "/usr/bin/chromedriver"  # shipped by the selenium image; selenium-manager can't download one offline


class Meta(Crawler):
    def parse_job_page(self):
        from selenium.webdriver.chrome.service import Service
        from seleniumwire import webdriver
        from seleniumwire.utils import decode

        options = webdriver.ChromeOptions()
        for arg in ('--headless=new', '--disable-gpu', '--no-sandbox', '--disable-dev-shm-usage'):
            options.add_argument(arg)
        driver = webdriver.Chrome(service=Service(CHROMEDRIVER), options=options)
        try:
            driver.get(METAURL)
            best = []
            for _ in range(12):  # up to ~60s for the job list graphql call
                time.sleep(5)
                for request in driver.requests:
                    if not (request.response and "graphql" in request.url):
                        continue
                    body = decode(request.response.body, request.response.headers.get('Content-Encoding', 'identity'))
                    try:
                        data = json.loads(body).get("data") or {}
                    except ValueError:
                        continue
                    found = (data.get("job_search_with_featured_jobs_v2") or {}).get("all_jobs") \
                        or data.get("job_search") or []
                    if len(found) > len(best):
                        best = found
                if best:
                    return best
            raise ValueError("Meta: no job_search graphql response seen")
        finally:
            driver.quit()

    def get_jobs(self) -> List[Job]:
        jobs = []
        for j in self.parse_job_page():
            jobs.append(Job(company="meta", title=j["title"], date=date.today(),
                            desc=", ".join(j.get("teams", []) + j.get("sub_teams", [])),
                            id=j["id"], location="; ".join(j.get("locations") or []) or "N/A",
                            url="https://www.metacareers.com/jobs/{}".format(j["id"])))
        return jobs
