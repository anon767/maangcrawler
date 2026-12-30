import os
import threading
import time
from datetime import datetime, timezone
from email.utils import format_datetime
from html import escape
from math import ceil
from urllib.parse import urlencode

from flask import *

from Crawlers.Amazon import Amazon
from Crawlers.Anthropic import Anthropic
from Crawlers.Apple import Apple
from Crawlers.Google import Google
from Crawlers.Meta import Meta
from Crawlers.Microsoft import Microsoft
from Crawlers.Netflix import Netflix
from Crawlers.OpenAI import OpenAI
from DB.DBJob import DBjob, DB_PATH, PER_PAGE

JOB_PAGE_CLASSES = {"meta": Meta, "amazon": Amazon, "apple": Apple, "netflix": Netflix, "google": Google,
                    "microsoft": Microsoft, "anthropic": Anthropic, "openai": OpenAI}
UPDATE_EVERY = 24 * 3600
STAMP = os.path.join(os.path.dirname(os.path.abspath(DB_PATH)), "last_update")
DB = DBjob()
BASE_URL = "https://maang.thecout.com"
COMPANIES = ["amazon", "apple", "google", "meta", "microsoft", "netflix", "anthropic", "openai"]

app = Flask("maangsearch")
update_lock = threading.Lock()
status = {}  # company -> last crawl result, shown on /status

# ---- function / region keyword buckets for the landing-page statistics (approximate) ----
CATEGORIES = [
    ("Software Engineering", ("software engineer", "engineer", "developer", "sde", " sre", "devops", "firmware", "security engineer")),
    ("Data, ML & AI", ("machine learning", "data scien", "data engineer", "applied scien", "research scien", "research engineer", " ai ", " ml ", "analytics", "deep learning")),
    ("Research & Science", ("research", "scientist")),
    ("Product & Program", ("product manager", "program manager", "technical program", "product ")),
    ("Design", ("designer", "design ", " ux", "user experience", "content design")),
    ("Sales, Marketing & BD", ("sales", "account ", "marketing", "business development", "go to market", "partner ", "customer success")),
    ("Operations & Logistics", ("operations", "logistics", "supply chain", "warehouse", "fulfillment", "data center", "facilities")),
]
REGIONS = [
    ("India", ("india", "bangalore", "bengaluru", "hyderabad", "chennai", "pune", "gurgaon", "gurugram", "mumbai", "new delhi", "noida", "telangana", "karnataka")),
    ("United States", ("usa", "united states", ", ca", ", wa", ", ny", ", tx", ", va", ", il", ", ga", ", ma", ", or", ", co", ", nj", ", pa", ", fl", ", dc", "seattle", "new york", "san francisco", "sunnyvale", "bellevue", "mountain view", "cupertino", "austin", "redmond")),
    ("Europe", ("united kingdom", "london", "ireland", "dublin", "germany", "berlin", "munich", "france", "paris", "spain", "madrid", "barcelona", "netherlands", "amsterdam", "poland", "warsaw", "italy", "milan", "zurich", "switzerland", "sweden", "stockholm", "europe", "portugal", "lisbon", "romania")),
    ("APAC & Asia", ("japan", "tokyo", "singapore", "china", "shanghai", "beijing", "shenzhen", "korea", "seoul", "taiwan", "taipei", "hong kong", "australia", "sydney", "melbourne", "new zealand", "vietnam", "philippines", "malaysia", "thailand")),
    ("Middle East & Africa", ("emirates", "dubai", "saudi", "israel", "tel aviv", "south africa", "egypt", "nigeria", "kenya")),
    ("Canada & LatAm", ("canada", "toronto", "vancouver", "montreal", "mexico", "brazil", "sao paulo", "costa rica", "colombia", "argentina")),
]

_stats_cache = {"t": 0.0, "v": None}


def _compute_stats():
    pairs = DB.all_pairs()
    area = {k: 0 for k, _ in CATEGORIES}
    area["Other"] = 0
    region = {k: 0 for k, _ in REGIONS}
    region["Other / unspecified"] = 0
    remote = 0
    for title, loc in pairs:
        title = title or ""
        loc = loc or ""
        for k, kws in CATEGORIES:
            if any(w in title for w in kws):
                area[k] += 1
                break
        else:
            area["Other"] += 1
        if "remote" in loc:
            remote += 1
        for k, kws in REGIONS:
            if any(w in loc for w in kws):
                region[k] += 1
                break
        else:
            region["Other / unspecified"] += 1
    area_l = sorted(area.items(), key=lambda x: x[1], reverse=True)
    region_l = sorted(region.items(), key=lambda x: x[1], reverse=True)
    return area_l, region_l, remote


def get_stats():
    if _stats_cache["v"] and time.time() - _stats_cache["t"] < 600:
        return _stats_cache["v"]
    area, region, remote = _compute_stats()
    v = {"area": area, "region": region, "remote": remote,
         "recency": DB.recency(), "trend": DB.trend()}
    _stats_cache.update(t=time.time(), v=v)
    return v


def last_update():
    try:
        return os.path.getmtime(STAMP)
    except OSError:
        return 0


def run_update():
    """Crawl every company and replace its rows. A failed crawler keeps that company's old rows."""
    if not update_lock.acquire(blocking=False):
        return False
    try:
        for name, cls in JOB_PAGE_CLASSES.items():
            started = time.time()
            try:
                stored = DB.replace_company(name, cls().get_jobs())
                status[name] = f"ok, {stored} jobs" if stored else "returned 0 jobs, kept old rows"
            except Exception as e:
                status[name] = f"FAILED, kept old rows: {e!r}"[:300]
            status[name] += f" ({time.time() - started:.0f}s, {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC)"
            print(f"update {name}: {status[name]}", flush=True)
        with open(STAMP, "w") as f:
            f.write(datetime.now(timezone.utc).isoformat())
        try:
            DB.snapshot()
        except Exception as e:
            print("snapshot failed:", e, flush=True)
        _stats_cache["v"] = None  # invalidate
        return True
    finally:
        update_lock.release()


def scheduler():
    # the image's cron entry never ran (the container only starts flask), so schedule in-process
    time.sleep(60)
    while True:
        if time.time() - last_update() > UPDATE_EVERY:
            run_update()
        time.sleep(3600)


def _updated_str():
    return datetime.fromtimestamp(last_update(), timezone.utc).strftime("%Y-%m-%d") if last_update() else None


@app.route("/", methods=['POST', 'GET'])
@app.route("/home", methods=['POST', 'GET'])
def main():
    try:
        page = max(1, int(request.args.get("page", 1)))
    except (TypeError, ValueError):
        page = 1
    has_query = any(request.args.get(k, "").strip() for k in ("desc", "location", "company"))

    if has_query:
        jobs, result_total = DB.search_page(request.args.get("desc"), request.args.get("location"),
                                             request.args.get("company"), page)
    else:
        jobs, result_total = DB.latest_page(page)

    total_pages = max(1, ceil(result_total / PER_PAGE))
    counts = DB.counts()

    params = {k: request.args.get(k, "").strip() for k in ("desc", "location", "company")
              if request.args.get(k, "").strip()}
    base_qs = urlencode(params)
    canonical = BASE_URL + "/"
    if base_qs or page > 1:
        full = dict(params)
        if page > 1:
            full["page"] = page
        canonical = BASE_URL + "/?" + urlencode(full)

    return render_template("home.html", jobs=jobs, updated=_updated_str(),
                           counts=counts, grand_total=sum(counts.values()),
                           result_total=result_total, page=page, total_pages=total_pages,
                           per_page=PER_PAGE, base_qs=base_qs, has_query=has_query,
                           canonical=canonical, companies=COMPANIES,
                           stats=(None if has_query else get_stats()))


@app.route("/status", methods=['GET'])
def update_status():
    return jsonify(counts=DB.counts(), last_crawl=status,
                   last_update=datetime.fromtimestamp(last_update(), timezone.utc).isoformat() if last_update() else None,
                   running=update_lock.locked())


@app.route("/update", methods=['GET'])
def update():
    if request.remote_addr not in ("127.0.0.1", "localhost"):
        return "Update Disabled here"
    if update_lock.locked():
        return "already running"
    threading.Thread(target=run_update, daemon=True).start()
    return "started"


@app.route("/robots.txt")
def robots():
    body = f"User-agent: *\nAllow: /\nSitemap: {BASE_URL}/sitemap.xml\n"
    return Response(body, mimetype="text/plain")


@app.route("/sitemap.xml")
def sitemap():
    urls = [f"{BASE_URL}/"] + [f"{BASE_URL}/?company={c}" for c in COMPANIES]
    body = "".join(f"<url><loc>{escape(u)}</loc><changefreq>daily</changefreq></url>" for u in urls)
    xml = ('<?xml version="1.0" encoding="UTF-8"?>'
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
           f'{body}</urlset>')
    return Response(xml, mimetype="application/xml")


def _rfc822(d):
    try:
        return format_datetime(datetime.strptime(d, "%Y-%m-%d").replace(tzinfo=timezone.utc))
    except Exception:
        return format_datetime(datetime.now(timezone.utc))


@app.route("/rss")
@app.route("/feed.xml")
def rss():
    items = []
    for j in DB.latest(50):
        title = escape(f"{j.title} @ {j.company}")
        bits = [b for b in (j.location, j.desc) if b]
        desc = escape(" — ".join(bits))
        link = escape(j.url or f"{BASE_URL}/")
        items.append(f"<item><title>{title}</title><link>{link}</link>"
                     f"<guid isPermaLink=\"true\">{link}</guid>"
                     f"<pubDate>{_rfc822(j.date)}</pubDate>"
                     f"<description>{desc}</description></item>")
    xml = ('<?xml version="1.0" encoding="UTF-8"?>'
           '<rss version="2.0"><channel>'
           '<title>MAANG Jobs — latest openings</title>'
           f'<link>{BASE_URL}/</link>'
           '<description>Latest job openings from Amazon, Apple, Google, Meta, Microsoft, Netflix, Anthropic and OpenAI, refreshed daily.</description>'
           '<language>en</language>'
           f'<lastBuildDate>{format_datetime(datetime.now(timezone.utc))}</lastBuildDate>'
           f'{"".join(items)}</channel></rss>')
    return Response(xml, mimetype="application/rss+xml")


try:
    DB.snapshot()  # seed today's snapshot at startup
except Exception as _e:
    print("startup snapshot failed:", _e, flush=True)

if os.environ.get("MAANG_SCHEDULER", "1") == "1":
    threading.Thread(target=scheduler, daemon=True).start()

if __name__ == "__main__":
    app.run(debug=False)
