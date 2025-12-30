from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional
from urllib.parse import urlparse

import scrapy
from dateutil import parser as dateparser

from news_aggregator.items import BBCNewsItem
from news_aggregator.utils import first_non_empty, parse_json_ld_blocks, pick_newsarticle_json_ld


@dataclass(frozen=True)
class LinkRules:
    # Keep the crawl focused on BBC News pages.
    allowed_domains: tuple[str, ...] = (
        "www.bbc.com",
        "bbc.com",
        "www.bbc.co.uk",
        "bbc.co.uk",
    )

    # Exclude URLs that are not relevant for a news article dataset.
    deny_substrings: tuple[str, ...] = (
        "/news/live/",  # live blogs are very different content
        "/news/av/",  # audio/video pages
        "#",
    )


class BBCNewsSpider(scrapy.Spider):
    """Crawl the BBC News homepage and follow article links.

    Design goals:
    - polite crawling (respect robots.txt + throttling in settings)
    - prefer extracting structured data from article pages (meta tags / JSON-LD)
    - ignore unrelated navigation/ads by focusing on `article` blocks
    """

    name = "bbc_news"
    allowed_domains = ["bbc.com", "www.bbc.com", "bbc.co.uk", "www.bbc.co.uk"]
    start_urls = ["https://www.bbc.com/news"]

    # Basic safety limit so the spider doesn't run forever when section pagination is present.
    max_section_pages = 5

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        Path("outputs").mkdir(parents=True, exist_ok=True)
        self._seen_article_urls: set[str] = set()
        self._rules = LinkRules()

    def parse(self, response: scrapy.http.Response):
        # Extract likely article links from visible article blocks.
        yield from self._schedule_article_requests(self._extract_article_links(response), response)

        # Discover section pages (e.g. /news/world) and crawl a few pages for pagination.
        for href in self._extract_section_links(response):
            url = response.urljoin(href)
            yield scrapy.Request(url, callback=self.parse_section, meta={"section_depth": 1})

    def parse_section(self, response: scrapy.http.Response):
        yield from self._schedule_article_requests(self._extract_article_links(response), response)

        depth = int(response.meta.get("section_depth", 1))
        if depth >= self.max_section_pages:
            return

        next_href = self._extract_next_page_href(response)
        if next_href:
            yield scrapy.Request(
                response.urljoin(next_href),
                callback=self.parse_section,
                meta={"section_depth": depth + 1},
            )

    def parse_article(self, response: scrapy.http.Response):
        # Prefer canonical URL when available.
        canonical_url = first_non_empty(
            response.css('meta[property="og:url"]::attr(content)').get(),
            response.css('link[rel="canonical"]::attr(href)').get(),
            response.url,
        )
        if canonical_url:
            canonical_url = response.urljoin(canonical_url)

        title = first_non_empty(
            response.css('meta[property="og:title"]::attr(content)').get(),
            response.css("h1::text").get(),
        )

        # Summary is best-effort: meta description or JSON-LD description.
        meta_summary = first_non_empty(
            response.css('meta[name="description"]::attr(content)').get(),
            response.css('meta[property="og:description"]::attr(content)').get(),
        )

        # Publication time is best-effort: use common BBC/meta standards.
        published_raw = first_non_empty(
            response.css('meta[property="article:published_time"]::attr(content)').get(),
            response.css('meta[name="article:published_time"]::attr(content)').get(),
            response.css('meta[name="parsely-pub-date"]::attr(content)').get(),
            response.css("time::attr(datetime)").get(),
        )
        published_at = self._normalize_datetime(published_raw)

        # Category/section is best-effort: meta, JSON-LD or breadcrumb.
        category = first_non_empty(
            response.css('meta[property="article:section"]::attr(content)').get(),
            response.css('meta[name="article:section"]::attr(content)').get(),
            response.xpath(
                'string((//nav[@aria-label="Breadcrumb"]//a)[last()])'
            ).get(),
        )

        # JSON-LD can contain both section + description; use it as a secondary source.
        json_ld_blocks = parse_json_ld_blocks(response.css('script[type="application/ld+json"]::text').getall())
        news_ld = pick_newsarticle_json_ld(json_ld_blocks)
        if news_ld:
            meta_summary = first_non_empty(meta_summary, self._safe_str(news_ld.get("description")))
            category = first_non_empty(category, self._safe_str(news_ld.get("articleSection")))
            published_at = first_non_empty(published_at, self._normalize_datetime(self._safe_str(news_ld.get("datePublished"))))

        # Skip items that don't look like proper articles.
        if not title or not canonical_url:
            return

        item = BBCNewsItem(
            title=title,
            url=canonical_url,
            summary=meta_summary,
            published_at=published_at,
            category=category,
            source="bbc",
        )
        yield item

    def _schedule_article_requests(self, urls: Iterable[str], response: scrapy.http.Response):
        for url in urls:
            if url in self._seen_article_urls:
                continue
            self._seen_article_urls.add(url)
            yield scrapy.Request(url, callback=self.parse_article)

    def _extract_article_links(self, response: scrapy.http.Response) -> list[str]:
        hrefs = response.css("article a[href]::attr(href)").getall()

        urls: list[str] = []
        for href in hrefs:
            url = response.urljoin(href)
            if not self._is_allowed(url):
                continue
            if not self._looks_like_article(url):
                continue
            urls.append(url)

        # De-duplicate while preserving order.
        seen: set[str] = set()
        out: list[str] = []
        for u in urls:
            if u in seen:
                continue
            seen.add(u)
            out.append(u)
        return out

    def _extract_section_links(self, response: scrapy.http.Response) -> list[str]:
        # Sections are usually short paths like /news/world or /news/technology.
        hrefs = response.css('a[href^="/news/"]::attr(href)').getall()
        sections: list[str] = []
        for href in hrefs:
            if not href:
                continue
            # Ignore deep article links here.
            parts = href.strip("/").split("/")
            if len(parts) != 2:
                continue
            if parts[0] != "news":
                continue
            # Avoid known non-section areas.
            if parts[1] in {"live", "av"}:
                continue
            sections.append(href)

        seen: set[str] = set()
        out: list[str] = []
        for s in sections:
            if s in seen:
                continue
            seen.add(s)
            out.append(s)
        return out

    def _extract_next_page_href(self, response: scrapy.http.Response) -> Optional[str]:
        # Many sites use rel=next. As a fallback, follow links that look like "?page=2".
        href = response.xpath('//a[@rel="next"]/@href').get()
        if href:
            return href

        candidates = response.css('a[href*="page="]::attr(href)').getall()
        for c in candidates:
            if not c:
                continue
            if "page=" in c:
                return c
        return None

    def _is_allowed(self, url: str) -> bool:
        parsed = urlparse(url)
        if parsed.netloc and parsed.netloc not in self._rules.allowed_domains:
            return False

        for s in self._rules.deny_substrings:
            if s in url:
                return False

        # Keep only BBC News.
        if not parsed.path.startswith("/news"):
            return False

        return True

    def _looks_like_article(self, url: str) -> bool:
        # Heuristic: article pages are usually deeper than /news/<section>
        # and often include digits in the slug.
        parsed = urlparse(url)
        parts = [p for p in parsed.path.split("/") if p]
        if len(parts) < 2:
            return False
        if parts[0] != "news":
            return False

        # Exclude obvious non-article hubs.
        if len(parts) == 2 and parts[1].isalpha():
            return False

        return True

    def _normalize_datetime(self, raw: Optional[str]) -> Optional[str]:
        raw = first_non_empty(raw)
        if not raw:
            return None

        try:
            dt = dateparser.parse(raw)
            if not dt:
                return None
            return dt.isoformat()
        except Exception:
            return raw

    def _safe_str(self, v) -> Optional[str]:
        if v is None:
            return None
        if isinstance(v, str):
            return v
        return str(v)
