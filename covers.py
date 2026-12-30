import json
import urllib.request
import urllib.parse
import os

GAMES = {
    "Free Fire": "Free Fire Garena latest game artwork",
    "PUBG Mobile": "PUBG Mobile latest game cover",
    "Mobile Legends": "Mobile Legends Bang Bang latest game artwork"
}

def find_images(query):
    url = "https://www.google.com/search?tbm=isch&q=" + urllib.parse.quote(query)

    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0"}
    )

    with urllib.request.urlopen(req, timeout=20) as response:
        page = response.read().decode("utf-8", errors="ignore")

    import re
    images = re.findall(r'https?://[^"& ]+\.(?:jpg|jpeg|png|webp)', page)

    return images

def main():
    result = {}

    for game, query in GAMES.items():
        try:
            images = find_images(query)
            result[game] = images[:5]
        except Exception as error:
            print(game, error)
            result[game] = []

    with open("covers.json", "w", encoding="utf-8") as file:
        json.dump(result, file, ensure_ascii=False, indent=2)

    print("Проверка обложек завершена")

if __name__ == "__main__":
    main()
