import json
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import quote

GAMES = {
    "Free Fire": "Free Fire Garena",
    "PUBG Mobile": "PUBG Mobile",
    "Mobile Legends": "Mobile Legends Bang Bang"
}

def get_news(game, query):
    url = (
        "https://news.google.com/rss/search?q="
        + quote(query)
        + "&hl=ru&gl=RU&ceid=RU:ru"
    )

    request = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0"}
    )

    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            root = ET.fromstring(response.read())

        articles = []

        for item in root.findall(".//item")[:10]:
            title = item.findtext("title", "")
            link = item.findtext("link", "")
            date = item.findtext("pubDate", "")

            articles.append({
                "title": title,
                "link": link,
                "date": date,
                "game": game
            })

        return articles

    except Exception as error:
        print(f"Ошибка {game}: {error}")
        return []


def main():
    result = {
        "updated": datetime.now(timezone.utc).isoformat(),
        "games": {}
    }

    for game, query in GAMES.items():
        print("Проверка:", game)
        result["games"][game] = get_news(game, query)

    with open("news.json", "w", encoding="utf-8") as file:
        json.dump(result, file, ensure_ascii=False, indent=2)

    print("Новости сохранены в news.json")


if __name__ == "__main__":
    main()
