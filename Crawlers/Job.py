import html
import re
from datetime import datetime

TAG = re.compile('<.*?>', re.S)


def striphtml(text):
    return html.unescape(re.sub(TAG, ' ', text or '')).strip()


def isodate(value):
    """Normalise the companies' date formats to YYYY-MM-DD so results sort by recency."""
    text = " ".join(str(value or "").replace(",", " ").split())
    for fmt in ("%Y-%m-%d", "%B %d %Y", "%b %d %Y"):
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            pass
    return text


class Job:
    def __init__(self, title, desc, company, location, id, date, url=None):
        self.company = company
        # ids are only unique per company, so namespace them
        self.id = f"{company}-{id}"
        self.title = title or ""
        self.desc = striphtml(desc)
        self.location = location or "N/A"
        self.date = isodate(date)
        self.url = url or ""

    def __str__(self):
        return f"Job ID: {self.id}\nTitle: {self.title}\nDescription: {self.desc}\nCompany: {self.company}\nLocation: {self.location}\nDate: {self.date}\nUrl: {self.url}"
