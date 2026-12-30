import json
import os
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from urllib.parse import quote

GAMES = {
    "Free Fire": [
        '"Free Fire" event',
        '"Free Fire" collaboration',
        '"Free Fire" new mode'
    ],
    "PUBG Mobile Global": [
        '"PUBG MOBILE" global event',
        '"PUBG MOBILE" new mode',
        '"PUBG MOBILE" collaboration'
    ],
    "Mobile Legends": [
        '"Mobile Legends" in-game event',
        '"MLBB" collaboration event',
        '"Mobile Legends" new skin event'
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
    "tournament results"
]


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
                event_date = datetime.strptime(
                    pub_date, "%a, %d %b %Y %H:%M:%S %Z"
                ).replace(tzinfo=timezone.utc)
            except ValueError:
                continue

            if event_date > now or now - event_date > timedelta(days=MAX_AGE_DAYS):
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
    )

    return events[:5]


def main():
    filename = "events.json"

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

    with open(filename, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)

    print("Обновление игровых событий завершено")


if __name__ == "__main__":
    main()
