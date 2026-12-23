"""Scraping tools used by the agents (BeautifulSoup + requests)."""

import logging
import re
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup
from langchain.tools import tool

logger = logging.getLogger(__name__)

BASE_URL = "https://www.nature.com"
NEWS_URL = f"{BASE_URL}/news"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; NatureNewsAgent/1.0)"}
# Nature news/feature articles use DOIs like /articles/d41586-026-03618-7
NEWS_LINK_RE = re.compile(
    r"^(?:https://www\.nature\.com)?/articles/d41586-\d{3}-\d{5}-[\dx]$", re.IGNORECASE
)
MAX_ARTICLE_CHARS = 15_000


def _get_soup(url: str) -> BeautifulSoup:
    logger.debug("GET %s", url)
    response = requests.get(url, headers=HEADERS, timeout=20)
    response.raise_for_status()
    return BeautifulSoup(response.text, "html.parser")


@tool
def scrape_nature_news(limit: int = 10) -> list[dict]:
    """Scrape https://www.nature.com/news and return the latest news articles
    as a list of {"title": ..., "url": ...} dicts."""
    logger.info("[tool] Scraping %s (limit=%d)", NEWS_URL, limit)
    soup = _get_soup(NEWS_URL)
    seen: set[str] = set()
    articles: list[dict] = []

    for a in soup.find_all("a", href=True):
        href = a["href"].split("?")[0]
        if not NEWS_LINK_RE.match(href):
            continue
        url = urljoin(BASE_URL, href)
        if url in seen:
            continue
        title = a.get_text(" ", strip=True)
        if not title:  # image-only links; the titled link comes later
            continue
        seen.add(url)
        articles.append({"title": title, "url": url})
        if len(articles) >= limit:
            break

    logger.info("[tool] Scraped %d news links", len(articles))
    return articles


@tool
def read_article(url: str) -> dict:
    """Download a Nature news article and return its title, teaser and body text."""
    logger.info("[tool] Reading article %s", url)
    soup = _get_soup(url)

    title_tag = soup.find("h1")
    teaser_tag = soup.select_one(".c-article-teaser-text")
    title = title_tag.get_text(" ", strip=True) if title_tag else ""
    teaser = teaser_tag.get_text(" ", strip=True) if teaser_tag else ""
    container = soup.select_one("article") or soup

    # Drop sections that are not part of the story itself
    for junk in container.select(
        "header, footer, aside, nav, figure, script, style, "
        ".c-article-references, .c-article-authors-search, "
        ".c-latest-content__container, .div-gpt-ad"
    ):
        junk.decompose()

    paragraphs: list[str] = []
    for p in container.find_all("p"):
        text = p.get_text(" ", strip=True)
        # Skip short fragments and repeated "related article" teasers
        if len(text) > 80 and text not in paragraphs:
            paragraphs.append(text)

    logger.info("[tool] Extracted %d paragraphs from %s", len(paragraphs), url)
    return {
        "url": url,
        "title": title,
        "teaser": teaser,
        "content": "\n\n".join(paragraphs)[:MAX_ARTICLE_CHARS],
    }
