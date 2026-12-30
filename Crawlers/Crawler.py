import time
from typing import List

import requests

from .Job import Job

USER_AGENT = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/140.0 Safari/537.36")


class Crawler:
    """Base crawler. Subclasses must not touch the network in __init__."""
    delay = 0.3  # seconds between requests, be polite to the careers sites

    def __init__(self):
        self.session = requests.Session()
        self.session.headers["User-Agent"] = USER_AGENT

    def get(self, url, **kw):
        return self._request("GET", url, **kw)

    def post(self, url, **kw):
        return self._request("POST", url, **kw)

    def _request(self, method, url, retries=3, **kw):
        kw.setdefault("timeout", 30)
        for attempt in range(retries):
            try:
                r = self.session.request(method, url, **kw)
                r.raise_for_status()
                time.sleep(self.delay)
                return r
            except requests.RequestException:
                if attempt == retries - 1:
                    raise
                time.sleep(2 * (attempt + 1))

    def get_jobs(self) -> List[Job]:
        return []
