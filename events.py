import json
import os
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from urllib.parse import quote

GAMES = {
    "Free Fire": "Free Fire Garena event 2026",
    "PUBG Mobile Global": "PUBG Mobile Global event 2026",
    "Mobile Legends": "Mobile Legends Bang Bang event 2026"
}

NEWS_URL = (
    "https://news.google.com/rss/search?q={}"
    "&hl=en-US&gl=US&ceid=US:en"
)

MAX_AGE_DAYS = 45


def get_news(game, query):
    url = NEWS_URL.format(quote(query))

    request = urllib.request.Request(
        url,
        headers={"User-Agent": "GLOBAL-DONAT/1.0"}
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        root = ET.fromstring(response.read())

    events = []
    now = datetime.now(timezone.utc)

    for item in root.findall(".//item"):
        title = item.findtext("title", "").strip()
        link = item.findtext("link", "").strip()
        pub_date = item.findtext("pubDate", "").strip()

        if not title or not link or not pub_date:
            continue

        try:
            event_date = datetime.strptime(
                pub_date, "%a, %d %b %Y %H:%M:%S %Z"
            ).replace(tzinfo=timezone.utc)
        except ValueError:
            continue

        if now - event_date > timedelta(days=MAX_AGE_DAYS):
            continue

        events.append({
            "game": game,
            "title": title,
            "date": pub_date,
            "link": link,
            "image": ""
        })

        if len(events) == 5:
            break

    return events


def main():
    filename = "events.json"

    old_data = {"updated": "", "events": {}}

    if os.path.exists(filename):
        try:
            with open(filename, "r", encoding="utf-8") as file:
                old_data = json.load(file)
        except Exception:
            pass

    result = {}

    for game, query in GAMES.items():
        try:
            result[game] = get_news(game, query)
            print(game, "Найдено:", len(result[game]))
        except Exception as error:
            result[game] = old_data.get("events", {}).get(game, [])
            print(game, "Ошибка:", error)

    data = {
        "updated": datetime.now(timezone.utc).isoformat(),
        "events": result
    }

    with open(filename, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)

    print("Обновление завершено")


if __name__ == "__main__":
    main()

if __name__ == "__main__":
    main()
