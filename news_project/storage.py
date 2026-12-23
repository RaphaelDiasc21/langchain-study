"""Persist summarized news in DynamoDB."""

import logging
import os
import uuid
from datetime import datetime, timezone

import boto3

from agents import NewsOverview

logger = logging.getLogger(__name__)

TABLE_NAME = os.getenv("DYNAMODB_TABLE_NAME", "arn:aws:dynamodb:us-east-1:980921714773:table/news")
# Must match the table's partition key name
PARTITION_KEY = os.getenv("DYNAMODB_PARTITION_KEY", "news-id")


def get_table():
    return boto3.resource("dynamodb").Table(TABLE_NAME)


def get_saved_links(table) -> set[str]:
    """Return every news_link already saved in the table (one paginated scan)."""
    logger.info("Loading saved news links from DynamoDB table %s", table.name)
    scan_kwargs = {
        "ProjectionExpression": "news_link",
    }
    saved: set[str] = set()
    pages = 0
    while True:
        response = table.scan(**scan_kwargs)
        pages += 1
        saved.update(item["news_link"] for item in response["Items"] if "news_link" in item)
        if "LastEvaluatedKey" not in response:
            break
        scan_kwargs["ExclusiveStartKey"] = response["LastEvaluatedKey"]
    logger.info("Loaded %d saved links (%d scan page(s))", len(saved), pages)
    return saved


def format_overview(news: NewsOverview) -> str:
    points = "\n".join(f"- {point}" for point in news.key_points)
    return f"{news.overview}\n\n{points}" if points else news.overview


def save_news(table, news_link: str, news: NewsOverview) -> str:
    """Save one summarized news item and return its generated id."""
    news_id = str(uuid.uuid4())
    logger.info("Saving news %s to DynamoDB (%s=%s)", news_link, PARTITION_KEY, news_id)
    table.put_item(
        Item={
            PARTITION_KEY: news_id,
            # Use the scraped link (not the LLM's echo) so duplicate checks always match
            "news_link": news_link,
            "news_overwiew": format_overview(news),
            "news_date": datetime.now(timezone.utc).isoformat(),
        }
    )
    logger.info("Saved news %s", news_id)
    return news_id
