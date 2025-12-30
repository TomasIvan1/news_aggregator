# news_aggregator

A Scrapy-based news collector that crawls the BBC News homepage and extracts structured article data.

## Project docs

Open `docs/index.html` for a small, human-friendly landing page.

## What it collects

- Title
- URL
- Short description / summary (best effort)
- Publication date (best effort)
- Category / section (best effort)

## How extraction works

- **Homepage/sections:** only links inside `<article>` blocks are considered.
- **Article pages:** fields are extracted from meta tags and JSON-LD (best effort).

## Pagination

The spider discovers `/news/<section>` pages and will follow a limited amount of “next page” links (e.g. `rel="next"` or `page=` URLs).

## Polite crawling

This project is configured to crawl politely:

- `ROBOTSTXT_OBEY = True`
- `AUTOTHROTTLE_ENABLED = True`
- `DOWNLOAD_DELAY = 1.0`
- Browser-like default headers

## Output

Runs produce both JSON Lines and CSV in the `outputs/` folder.

## Project layout

- `news_aggregator/spiders/bbc_news.py`: crawler + parsing logic
- `news_aggregator/items.py`: item schema
- `news_aggregator/pipelines.py`: light normalization
- `news_aggregator/settings.py`: polite crawling + exports

## Quickstart (Windows)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
scrapy crawl bbc_news
```

## Notes

BBC occasionally rate-limits or blocks automated traffic. If you get `403` responses, try:

- running again later
- reducing concurrency
- increasing `DOWNLOAD_DELAY`

See `news_aggregator/settings.py`.
