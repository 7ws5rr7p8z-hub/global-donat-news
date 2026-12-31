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
        "site:ff.garena.com/en/news Free Fire event",
        "site:ff.garena.com Free Fire collaboration"
    ],
    "PUBG Mobile Global": [
        "site:pubgmobile.com event collaboration",
        "site:pubgmobile.com new X-Suit event"
    ],
    "Mobile Legends": [
        "site:mobilelegends.com event collaboration",
        "site:mobilelegends.com new skin event"
    ]
}

# Official event artwork: keep these entries even when search returns nothing.
PINNED_EVENTS = {
    "Free Fire": [
        {
            "game": "Free Fire",
            "title": "FREY / SILVERHEART — Official Event",
            "date": "16 December 2026",
            "link": "https://ff.garena.com/",
            "image": "https://cdn.wildflamestudio.com/common/web_event/official2.ff.garena.all/202612/c195d1fb251be34fd7929fe716cd57a1.jpeg"
        }
    ],
    "PUBG Mobile Global": [
        {
            "game": "PUBG Mobile Global",
            "title": "Miravix X-Suit",
            "date": "1 December 2026 – 28 February 2027",
            "link": "https://www.pubgmobile.com/",
            "image": "https://www.pubgmobile.com/images/event/Miravix_X_Suit/bg2.jpg"
        },
        {
            "game": "PUBG Mobile Global",
            "title": "НОВОЕ СОБЫТИЕ: КОСТЮМ CRYOVEIL WITCH И ВОЗВРАЩЕНИЕ GLACIER M416",
            "date": "18 December 2026 – 26 January 2027",
            "link": "https://www.youtube.com/watch?v=hDPcRS5B-Lc",
            "image": "https://img.youtube.com/vi/hDPcRS5B-Lc/maxresdefault.jpg"
        }
    ],
    "Mobile Legends": [
        {
            "game": "Mobile Legends",
            "title": "НОВЫЙ ПЕРСОНАЖ: ДОРИ — SHEPHERD OF SMILES",
            "date": "16 December 2026",
            "link": "https://www.youtube.com/watch?v=pqOWWR9w03k",
            "image": "https://pbs.twimg.com/media/HQJ5c9xaoAA9Ixj?format=jpg&name=small"
        }
    ]
}

BLOCKED = [
    "esports", "tournament", "prize pool", "redeem code",
    "advance server", "championship results"
]

EVENT_WORDS = [
    "event", "collaboration", "collab", "skin", "festival",
    "crossover", "x-suit", "winterlands", "new mode"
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
        prop = data.get("property", "").lower()
        name = data.get("name", "").lower()
        if prop in ("og:image", "og:image:secure_url") or name == "twitter:image":
            self.image = data.get("content", "").strip()


def parse_date(value):
    try:
        date = parsedate_to_datetime(value)
        if date.tzinfo is None:
            date = date.replace(tzinfo=timezone.utc)
        return date.astimezone(timezone.utc)
    except Exception:
        return datetime.min.replace(tzinfo=timezone.utc)


def get_image(link):
    try:
        request = urllib.request.Request(
            link, headers={"User-Agent": "Mozilla/5.0"}
        )
        with urllib.request.urlopen(request, timeout=15) as response:
            page_url = response.geturl()
            html = response.read(1500000).decode("utf-8", errors="ignore")

        parser = ImageParser()
        parser.feed(html)
        if parser.image:
            image = urljoin(page_url, parser.image)
            # Google News thumbnails are often tiny or duplicated.
            if "googleusercontent.com" in image:
                return ""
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
                url, headers={"User-Agent": "Mozilla/5.0"}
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

                date = parse_date(pub_date)
                if date == datetime.min.replace(tzinfo=timezone.utc):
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
        key=lambda event: parse_date(event["date"]),
        reverse=True
    )


def event_key(event):
    # Deduplicate the pinned official event and its Google News copy.
    title = " ".join(event.get("title", "").lower().split())
    if "miravix" in title:
        return "pubg-miravix-x-suit"
    if "cryoveil" in title or "glacier" in title:
        return "pubg-cryoveil-glacier"
    if "dori" in title:
        return "mlbb-dori"
    if "frey" in title and "silverheart" in title:
        return "ff-frey-silverheart"
    if "dori" in title:
        return "mlbb-dori"
    return event.get("link", "") or title


def main():
    filename = "events.json"
    old_events = {}

    if os.path.exists(filename):
        try:
            with open(filename, "r", encoding="utf-8") as file:
                old_events = json.load(file).get("events", {})
        except Exception as error:
            print("Could not read previous events:", error)

    result = {}

    for game, queries in GAMES.items():
        pinned = list(PINNED_EVENTS.get(game, []))
        combined = []
        seen = {event_key(event) for event in pinned}

        # Keep previously saved events, but never replace pinned artwork.
        for event in old_events.get(game, []):
            key = event_key(event)
            if not key or key in seen:
                continue
            image = event.get("image", "")
            if "googleusercontent.com" in image:
                event["image"] = ""
            combined.append(event)
            seen.add(key)

        # Add newly discovered events.
        for event in get_events(game, queries):
            key = event_key(event)
            if not key or key in seen:
                continue
            event["image"] = get_image(event["link"])
            combined.append(event)
            seen.add(key)

        combined.sort(
            key=lambda event: parse_date(event.get("date", "")),
            reverse=True
        )

        # Pinned official artwork always appears first.
        result[game] = pinned + combined[:max(0, 5 - len(pinned))]
        print(game, "events:", len(result[game]))

    data = {
        "updated": datetime.now(timezone.utc).isoformat(),
        "events": result
    }

    with open(filename, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)

    print("GLOBAL DONAT: event update complete")


if __name__ == "__main__":
    main()
