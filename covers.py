
import json
import os
import urllib.request
import urllib.parse

GAMES = {
    "Free Fire": "Garena Free Fire video game",
    "PUBG Mobile": "PUBG Mobile video game",
    "Mobile Legends": "Mobile Legends Bang Bang video game"
}

os.makedirs("covers", exist_ok=True)


def download_cover(game, query):
    params = {
        "action": "query",
        "generator": "search",
        "gsrsearch": query,
        "gsrnamespace": 6,
        "gsrlimit": 15,
        "prop": "imageinfo",
        "iiprop": "url|extmetadata",
        "format": "json"
    }

    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(params)

    request = urllib.request.Request(
        url,
        headers={"User-Agent": "GlobalDonatBot/1.0 contact: global-donat"}
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.loads(response.read().decode("utf-8"))

    pages = data.get("query", {}).get("pages", {})

    for page in pages.values():
        info = page.get("imageinfo", [{}])[0]
        image_url = info.get("url", "")
        metadata = info.get("extmetadata", {})

        license_name = metadata.get("LicenseShortName", {}).get("value", "")

        if not image_url.startswith("https://"):
            continue

        if not license_name:
            continue

        extension = image_url.split("?")[0].rsplit(".", 1)[-1].lower()

        if extension not in ("jpg", "jpeg", "png", "webp"):
            continue

        filename = game.lower().replace(" ", "_") + "." + extension
        filepath = os.path.join("covers", filename)

        image_request = urllib.request.Request(
            image_url,
            headers={"User-Agent": "GlobalDonatBot/1.0"}
        )

        with urllib.request.urlopen(image_request, timeout=30) as response:
            image_data = response.read()

        if len(image_data) < 10000:
            continue

        with open(filepath, "wb") as file:
            file.write(image_data)

        return {
            "file": filepath,
            "license": license_name,
            "source": image_url
        }

    return None


def main():
    result = {}

    for game, query in GAMES.items():
        try:
            result[game] = download_cover(game, query)
            print(game, "OK" if result[game] else "Изображение не найдено")
        except Exception as error:
            print(game, "Ошибка:", error)
            result[game] = None

    with open("covers.json", "w", encoding="utf-8") as file:
        json.dump(result, file, ensure_ascii=False, indent=2)

    print("Проверка обложек завершена")


if __name__ == "__main__":
    main()
