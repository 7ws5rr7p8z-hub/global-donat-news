import json
import os
import re
import urllib.request
import xml.etree.ElementTree as ET

from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from urllib.parse import quote, urlparse


GAMES = {
    "Free Fire": [
        '"Free Fire" event',
        '"Free Fire" collaboration',
        '"Free Fire" new mode'
    ],
    "PUBG Mobile Global": [
        '"PUBG MOBILE" global event',
        '"PUBG MOBILE" collaboration',
        '"PUBG MOBILE" new mode'
    ],
    "Mobile Legends": [
        '"Mobile Legends" event skin',
        '"MLBB" collaboration event',
        '"Mobile Legends" free skin event'
    ]
}

NEWS_URL = (
    "https://news.google.com/rss/search?q={}"
    "&hl=en-US&gl=US&ceid=US:en"
)

MAX_AGE_DAYS = 30

BLOCKED_WORDS = [
    "redeem code",
    "redeem codes",
    "esports statistics",
    "most watched",
    "prize pool",
    "tournament results",
    "championship teams",
    "esports tournament"
]


class ImageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.image = ""

    def handle_starttag(self, tag, attrs):
        if tag.lower() != "meta":
            return

        data = dict(attrs)
        key = data.get("property", "").lower()
        name = data.get("name", "").lower()

        if key == "og:image" or name == "twitter:image":
            value = data.get("content", "").strip()

            if value.startswith("https://"):
                self.image = value


def get_image(link):
    try:
        request = urllib.request.Request(
            link,
            headers={
                "User-Agent": "Mozilla/5.0 GLOBAL-DONAT/1.0"
            }
        )

        with urllib.request.urlopen(request, timeout=15) as response:
            html = response.read(1500000).decode(
                "utf-8", errors="ignore"
            )

        parser = ImageParser()
        parser.feed(html)

        return parser.image

    except Exception as error:
        print("Изображение не получено:", error)
        return ""


def get_news(game, queries):
    found = {}
    now = datetime.now(timezone.utc)

    for query in queries:
        url = NEWS_URL.format(quote(query))

        request = urllib.request.Request(
            url,
            headers={"User-Agent": "GLOBAL-DONAT/1.0"}
        )

        with urllib.request.urlopen(request, timeout=30) as response:
            root = ET.fromstring(response.read())

        for item in root.findall(".//item"):
            title = item.findtext("title", "").strip()
            link = item.findtext("link", "").strip()
            pub_date = item.findtext("pubDate", "").strip()

            if not title or not link or not pub_date:
                continue

            if any(word in title.lower() for word in BLOCKED_WORDS):
                continue

            try:
                event_date = parsedate_to_datetime(pub_date)

                if event_date.tzinfo is None:
                    event_date = event_date.replace(tzinfo=timezone.utc)

                event_date = event_date.astimezone(timezone.utc)

            except Exception:
                continue

            if event_date > now:
                continue

            if now - event_date > timedelta(days=MAX_AGE_DAYS):
                continue

            found[link] = {
                "game": game,
                "title": title,
                "date": pub_date,
                "link": link,
                "image": ""
            }

    events = sorted(
        found.values(),
        key=lambda event: event["date"],
        reverse=True
    )[:5]

    for event in events:
        event["image"] = get_image(event["link"])

        if event["image"]:
            print("Изображение найдено:", event["title"])
        else:
            print("Изображения нет:", event["title"])

    return events


def main():
    result = {}

    for game, queries in GAMES.items():
        try:
            result[game] = get_news(game, queries)
            print(game, "Найдено:", len(result[game]))

        except Exception as error:
            result[game] = []
            print(game, "Ошибка:", error)

    data = {
        "updated": datetime.now(timezone.utc).isoformat(),
        "events": result
    }

    with open("events.json", "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)

    print("Обновление игровых событий завершено")


if __name__ == "__main__":
    main()
