
import json
import os
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from urllib.parse import quote

GAMES = {
    "Free Fire": "Free Fire Garena new event",
    "PUBG Mobile Global": "PUBG Mobile Global new event",
    "Mobile Legends": "Mobile Legends Bang Bang new event skin"
}

NEWS_URL = "https://news.google.com/rss/search?q={}&hl=en-US&gl=US&ceid=US:en"


def get_news(game, query):
    url = NEWS_URL.format(quote(query))

    request = urllib.request.Request(
        url,
        headers={"User-Agent": "GLOBAL-DONAT/1.0"}
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        root = ET.fromstring(response.read())

    events = []

    for item in root.findall(".//item")[:5]:
        title = item.findtext("title", "").strip()
        link = item.findtext("link", "").strip()
        pub_date = item.findtext("pubDate", "").strip()

        if not title or not link:
            continue

        events.append({
            "game": game,
            "title": title,
            "date": pub_date,
            "link": link,
            "image": ""
        })

    return events


def main():
    filename = "events.json"

    old_data = {
        "updated": "",
        "events": {}
    }

    if os.path.exists(filename):
        try:
            with open(filename, "r", encoding="utf-8") as file:
                old_data = json.load(file)
        except Exception:
            pass

    result = {}

    for game, query in GAMES.items():
        try:
            new_events = get_news(game, query)

            if new_events:
                result[game] = new_events
                print(game, "Найдены новости:", len(new_events))
            else:
                result[game] = old_data.get("events", {}).get(game, [])
                print(game, "Старые события сохранены")

        except Exception as error:
            result[game] = old_data.get("events", {}).get(game, [])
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
