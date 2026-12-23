"""Pipeline:
1. News gathering agent scrapes nature.com/news
2. Links already saved in DynamoDB are filtered out
3. Only new links go to the summarize agent and are then saved in DynamoDB
"""

import argparse
import logging
import os

from dotenv import load_dotenv

load_dotenv()

from agents import (  # noqa: E402  (load .env before building the LLM)
    build_news_gathering_agent,
    build_summarize_agent,
    gather_news,
    summarize_news,
)
from storage import get_saved_links, get_table, save_news  # noqa: E402

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
)
# Keep third-party libraries quiet unless something goes wrong
for noisy in ("httpx", "anthropic", "botocore", "boto3", "urllib3"):
    logging.getLogger(noisy).setLevel(logging.WARNING)

logger = logging.getLogger("pipeline")


def main() -> None:
    parser = argparse.ArgumentParser(description="Summarize the latest Nature news")
    parser.add_argument("-n", "--limit", type=int, default=5, help="number of articles")
    args = parser.parse_args()

    gatherer = build_news_gathering_agent()
    summarizer = build_summarize_agent()
    table = get_table()

    # ---- Step 1: get news from web scraping ----
    logger.info("STEP 1/3 - Getting news from nature.com/news")
    links = gather_news(gatherer, args.limit)
    for link in links:
        logger.info("  found: %s | %s", link.url, link.title)

    # ---- Step 2: verify which news already exist in DynamoDB ----
    logger.info("STEP 2/3 - Checking %d links against DynamoDB", len(links))
    saved_links = get_saved_links(table)
    new_links = []
    for link in links:
        if link.url in saved_links:
            logger.info("  already saved, skipping: %s", link.url)
        else:
            logger.info("  new: %s", link.url)
            new_links.append(link)
    logger.info("%d new / %d already saved", len(new_links), len(links) - len(new_links))

    if not new_links:
        logger.info("Nothing new to summarize. Done.")
        return

    # ---- Step 3: summarize only the new news and save them ----
    logger.info("STEP 3/3 - Summarizing and saving %d new news", len(new_links))
    saved, failed = 0, 0
    for i, link in enumerate(new_links, 1):
        logger.info("[%d/%d] %s", i, len(new_links), link.title)
        try:
            news = summarize_news(summarizer, link)
            logger.info("  overview: %s", news.overview)
            save_news(table, link.url, news)
            saved += 1
        except Exception:  # keep going if one article fails
            logger.exception("  failed to process %s", link.url)
            failed += 1

    logger.info(
        "Done. found=%d skipped=%d saved=%d failed=%d",
        len(links), len(links) - len(new_links), saved, failed,
    )


if __name__ == "__main__":
    main()
