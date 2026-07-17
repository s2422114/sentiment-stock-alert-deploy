# -*- coding: utf-8 -*-
"""
ニュース取得層

- GoogleNewsRSSSource: Google News RSSから銘柄関連ニュースを取得 (本命)
- SampleNewsSource:    JSONスナップショット (オフラインデモ用の保険)
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import json


@dataclass
class NewsItem:
    """ニュース1件を表すデータクラス。"""
    title: str
    published: datetime
    source: str
    url: str = ""

class NewsSource(ABC):
    """ニュース取得の抽象基底クラス。"""

    @abstractmethod
    def get_news(self, query: str, max_items: int = 10) -> list[NewsItem]:
        raise NotImplementedError
    
class GoogleNewsRSSSource(NewsSource):
    """Google News RSS実装 (要ネット接続)。

    認証不要・無料。ポーリングは数分間隔以上にすること (マナー)。
    """

    RSS_URL = "https://news.google.com/rss/search?q={query}&hl=ja&gl=JP&ceid=JP:ja"

    def get_news(self, query: str, max_items: int = 10) -> list[NewsItem]:
        import urllib.parse
        import feedparser  # 遅延import

        url = self.RSS_URL.format(query=urllib.parse.quote(query))
        feed = feedparser.parse(url)
        items = []
        for entry in feed.entries[:max_items]:
            published = datetime(*entry.published_parsed[:6]) if hasattr(entry, "published_parsed") else datetime.now()
            items.append(NewsItem(
                title=entry.title,
                published=published,
                source=getattr(entry, "source", {}).get("title", "不明") if hasattr(entry, "source") else "不明",
                url=entry.link,
            ))
        return items
    
class SampleNewsSource(NewsSource):
    """JSONスナップショットから読む実装 (オフラインデモ用)。"""

    def __init__(self, data_dir: str = "sample_data"):
        self.data_dir = Path(data_dir)

    def get_news(self, query: str, max_items: int = 10) -> list[NewsItem]:
        path = self.data_dir / "news.json"
        if not path.exists():
            raise FileNotFoundError(f"サンプルニュースがありません: {path}")
        with open(path, encoding="utf-8") as f:
            all_news = json.load(f)
        items = []
        for row in all_news.get(query, [])[:max_items]:
            items.append(NewsItem(
                title=row["title"],
                published=datetime.fromisoformat(row["published"]),
                source=row.get("source", "サンプル"),
                url=row.get("url", ""),
            ))
        return items