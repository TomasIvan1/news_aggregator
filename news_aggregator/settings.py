BOT_NAME = "news_aggregator"

SPIDER_MODULES = ["news_aggregator.spiders"]
NEWSPIDER_MODULE = "news_aggregator.spiders"

# Be polite and respect the site's robots.txt
ROBOTSTXT_OBEY = True

# A small delay reduces the chance of rate limiting.
DOWNLOAD_DELAY = 1.0
RANDOMIZE_DOWNLOAD_DELAY = True

# Conservative concurrency for a public website.
CONCURRENT_REQUESTS = 8
CONCURRENT_REQUESTS_PER_DOMAIN = 4

# Enable AutoThrottle so Scrapy adapts to the site's latency.
AUTOTHROTTLE_ENABLED = True
AUTOTHROTTLE_START_DELAY = 1.0
AUTOTHROTTLE_MAX_DELAY = 15.0
AUTOTHROTTLE_TARGET_CONCURRENCY = 1.0

# Reduce retries; if we get blocked, we prefer failing fast and tuning settings.
RETRY_ENABLED = True
RETRY_TIMES = 2

# Identify ourselves as a browser-like crawler. (Still obey robots.txt.)
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)

DEFAULT_REQUEST_HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-GB,en;q=0.9",
    "Cache-Control": "no-cache",
    "Pragma": "no-cache",
}

ITEM_PIPELINES = {
    "news_aggregator.pipelines.NormalizeItemPipeline": 300,
}

# Export both JSON Lines and CSV to the outputs folder.
FEEDS = {
    "outputs/%(name)s_%(time)s.jsonl": {
        "format": "jsonlines",
        "encoding": "utf8",
        "overwrite": True,
    },
    "outputs/%(name)s_%(time)s.csv": {
        "format": "csv",
        "encoding": "utf8",
        "overwrite": True,
    },
}

LOG_LEVEL = "INFO"
