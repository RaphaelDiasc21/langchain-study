"""The two LangChain agents: news gathering and news summarizing."""

import logging
import os

from langchain.agents import create_agent
from langchain_anthropic import ChatAnthropic
from pydantic import BaseModel, Field

from tools import read_article, scrape_nature_news

logger = logging.getLogger(__name__)

MODEL_NAME = os.getenv("MODEL_NAME", "claude-sonnet-5-5")


# ---------- Structured outputs ----------

class NewsLink(BaseModel):
    title: str = Field(description="Headline of the news article")
    url: str = Field(description="Absolute URL of the news article")


class NewsLinks(BaseModel):
    links: list[NewsLink]


class NewsOverview(BaseModel):
    title: str
    url: str
    overview: str = Field(description="3-5 sentence overview of the news")
    key_points: list[str] = Field(description="3-5 bullet-style key takeaways")


# ---------- Agents ----------

def build_llm() -> ChatAnthropic:
    return ChatAnthropic(model=MODEL_NAME)


def build_news_gathering_agent():
    """Agent 1: scrapes nature.com/news and recognises the news links."""
    return create_agent(
        model=build_llm(),
        tools=[scrape_nature_news],
        system_prompt=(
            "You are a news gathering agent. Use the scrape_nature_news tool to "
            "collect the latest news from https://www.nature.com/news. "
            "Return only links that point to actual news articles (not ads, "
            "journals, subscriptions or navigation pages)."
        ),
        response_format=NewsLinks,
    )


def build_summarize_agent():
    """Agent 2: reads a news link and returns an overview of it."""
    return create_agent(
        model=build_llm(),
        tools=[read_article],
        system_prompt=(
            "You are a science news summarizer. Use the read_article tool to read "
            "the article at the given URL, then write a clear, faithful overview "
            "for a general audience. Do not invent facts that are not in the article."
        ),
        response_format=NewsOverview,
    )


def gather_news(agent, limit: int) -> list[NewsLink]:
    logger.info("[news gathering agent] Requesting the latest %d news", limit)
    result = agent.invoke(
        {"messages": [{"role": "user", "content": f"Get the latest {limit} news articles."}]}
    )
    links = result["structured_response"].links[:limit]
    logger.info("[news gathering agent] Returned %d links", len(links))
    return links


def summarize_news(agent, link: NewsLink) -> NewsOverview:
    logger.info("[summarize agent] Summarizing %s", link.url)
    result = agent.invoke(
        {"messages": [{"role": "user", "content": f"Summarize this news article: {link.url}"}]}
    )
    logger.info("[summarize agent] Summary ready for %s", link.url)
    return result["structured_response"]
