import scrapy


class BBCNewsItem(scrapy.Item):
    # Core fields requested in the task
    title = scrapy.Field()
    url = scrapy.Field()
    summary = scrapy.Field()
    published_at = scrapy.Field()
    category = scrapy.Field()

    # Useful debug/provenance fields
    source = scrapy.Field()
