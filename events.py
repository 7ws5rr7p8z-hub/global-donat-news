import json
import os
import urllib.request
import xml.etree.ElementTree as ET

from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from urllib.parse import quote, urljoin


GAMES = {
    "Free Fire": [
        'site:ff.garena.com/en/news Free Fire event',
        'site:ff.garena.com Free Fire collaboration'
    ],
    "PUBG Mobile Global": [
        'site:pubgmobile.com event collaboration',
        'site:pubgmobile.com new X-Suit event'
    ],
    "Mobile Legends": [
        'site:mobilelegends.com event collaboration',
        'site:mobilelegends.com new skin event'
    ]
}

BLOCKED = [
    "esports", "tournament", "prize pool",
    "redeem code", "advance server",
    "most watched", "championship results"
]

EVENT_WORDS = [
    "event", "collaboration", "collab", "skin",
    "festival", "crossover", "x-suit",
    "winterlands", "new mode"
]

NEWS_URL = (
    "https://news.google.com/rss/search?q={}"
    "&hl=en-US&gl=US&ceid=US:en"
)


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

        if key in ("og:image", "og:image:secure_url") or name == "twitter:image":
            self.image = data.get("content", "").strip()


def get_image(link):
    try:
        request = urllib.request.Request(
            link,
            headers={"User-Agent": "Mozilla/5.0"}
        )

        with urllib.request.urlopen(request, timeout=15) as response:
            page_url = response.geturl()
            html = response.read(1500000).decode(
                "utf-8", errors="ignore"
            )

        parser = ImageParser()
        parser.feed(html)

        if parser.image:
            image = urljoin(page_url, parser.image)
            if image.startswith(("https://", "http://")):
                return image

    except Exception as error:
        print("Image error:", error)

    return ""


def get_events(game, queries):
    found = {}
    now = datetime.now(timezone.utc)

    for query in queries:
        try:
            url = NEWS_URL.format(quote(query))
            request = urllib.request.Request(
                url,
                headers={"User-Agent": "Mozilla/5.0"}
            )

            with urllib.request.urlopen(request, timeout=25) as response:
                root = ET.fromstring(response.read())

            for item in root.findall(".//item"):
                title = item.findtext("title", "").strip()
                link = item.findtext("link", "").strip()
                pub_date = item.findtext("pubDate", "").strip()

                if not title or not link or not pub_date:
                    continue

                lower = title.lower()

                if any(word in lower for word in BLOCKED):
                    continue

                if not any(word in lower for word in EVENT_WORDS):
                    continue

                try:
                    date = parsedate_to_datetime(pub_date)
                    if date.tzinfo is None:
                        date = date.replace(tzinfo=timezone.utc)
                    date = date.astimezone(timezone.utc)
                except Exception:
                    continue

                if date > now or now - date > timedelta(days=60):
                    continue

                found[link] = {
                    "game": game,
                    "title": title,
                    "date": pub_date,
                    "link": link,
                    "image": ""
                }

        except Exception as error:
            print(game, "Search error:", error)

    return sorted(
        found.values(),
        key=lambda x: parsedate_to_datetime(x["date"]),
        reverse=True
    )[:5]


def main():
    filename = "events.json"

    old_events = {}

    if os.path.exists(filename):
        try:
            with open(filename, "r", encoding="utf-8") as file:
                old_events = json.load(file).get("events", {})
        except Exception:
            pass

    result = {}

    for game, queries in GAMES.items():
        old = old_events.get(game, [])
        new = get_events(game, queries)

        combined = []
        seen = set()

        for event in old + new:
            link = event.get("link", "")
            if link and link not in seen:
                seen.add(link)
                combined.append(event)

        combined.sort(
            key=lambda x: x.get("date", ""),
            reverse=True
        )

        result[game] = combined[:5]

        for event in result[game]:
            if not event.get("image"):
                event["image"] = get_image(event["link"])

        print(game, "Событий:", len(result[game]))

    data = {
        "updated": datetime.now(timezone.utc).isoformat(),
        "events": result
    }

    with open(filename, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)

    print("GLOBAL DONAT: обновление завершено")


if __name__ == "__main__":
    main()
