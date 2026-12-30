# MAANG Jobs

Search every current job opening from **Amazon, Apple, Google, Meta, Microsoft, Netflix, Anthropic and OpenAI** in one place — pulled straight from each company's official careers site and refreshed daily.

**▶ Live: https://maang.thecout.com**

![MAANG Jobs](screenshot.png)

## Features

- **8 employers, one search** — the big-tech "MAANG" set plus the leading AI labs (Anthropic, OpenAI).
- **Refreshed daily** — an in-process scheduler re-crawls every company once a day; if one crawler fails, that company keeps its previous rows.
- **Search & filter** by role/keyword, location and company, with pagination.
- **At-a-glance stats** — openings by function and by region, plus freshness (posted in the last 7 / 30 days).
- **RSS feed** of the latest postings at [`/rss`](https://maang.thecout.com/rss), and an SEO-friendly [`/sitemap.xml`](https://maang.thecout.com/sitemap.xml).
- Every result links to the **official posting** on the company's own careers page.

## How it works

A small Flask app with one crawler per company, hitting each careers site's official endpoint (Greenhouse, Ashby, Eightfold and company-specific APIs) and storing normalised postings in SQLite. `replace_company()` swaps a company's rows atomically on each crawl, so the site always serves a consistent snapshot.

## Run it yourself

```
pip install -r requirements.txt
python3 main.py
```

The same UI is then served locally (default port `5000`). The crawl runs automatically once a day; you can also trigger a refresh from the host itself via `/update` (localhost-only).
