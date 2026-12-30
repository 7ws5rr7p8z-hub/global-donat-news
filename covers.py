
import json
import os
import urllib.request
import urllib.parse

GAMES = {
    "Free Fire": {
        "query": "Garena Free Fire",
        "words": ["free fire"]
    },
    "PUBG Mobile": {
        "query": "PUBG Mobile",
        "words": ["pubg", "mobile"]
    },
    "Mobile Legends": {
        "query": "Mobile Legends Bang Bang",
        "words": ["mobile legends"]
    }
}

os.makedirs("covers", exist_ok=True)


def download_cover(game, settings):
    params = {
        "action": "query",
        "generator": "search",
        "gsrsearch": settings["query"],
        "gsrnamespace": 6,
        "gsrlimit": 30,
        "prop": "imageinfo",
        "iiprop": "url|extmetadata|size",
        "format": "json"
    }

    url = (
        "https://commons.wikimedia.org/w/api.php?"
        + urllib.parse.urlencode(params)
    )

    request = urllib.request.Request(
        url,
        headers={"User-Agent": "GlobalDonatBot/1.0"}
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.loads(response.read().decode("utf-8"))

    pages = data.get("query", {}).get("pages", {})

    for page in pages.values():
        title = page.get("title", "").lower()

        if not all(word in title for word in settings["words"]):
            continue

        if "blackpink" in title:
            continue

        info = page.get("imageinfo", [{}])[0]
        image_url = info.get("url", "")
        metadata = info.get("extmetadata", {})

        license_name = metadata.get(
            "LicenseShortName", {}
        ).get("value", "")

        width = info.get("width", 0)
        height = info.get("height", 0)

        if not image_url.startswith("https://"):
            continue

        if not license_name:
            continue

        if width < 800 or height < 450:
            continue

        extension = (
            image_url.split("?")[0].rsplit(".", 1)[-1].lower()
        )

        if extension not in ("jpg", "jpeg", "png", "webp"):
            continue

        filename = game.lower().replace(" ", "_") + "." + extension
        filepath = os.path.join("covers", filename)

        image_request = urllib.request.Request(
            image_url,
            headers={"User-Agent": "GlobalDonatBot/1.0"}
        )

        with urllib.request.urlopen(
            image_request, timeout=30
        ) as response:
            image_data = response.read()

        if len(image_data) < 20000:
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
    old_result = {}

    if os.path.exists("covers.json"):
        try:
            with open("covers.json", "r", encoding="utf-8") as file:
                old_result = json.load(file)
        except Exception:
            old_result = {}

    result = {}

    for game, settings in GAMES.items():
        try:
            new_cover = download_cover(game, settings)

            if new_cover:
                result[game] = new_cover
                print(game, "Новая обложка найдена")
            else:
                result[game] = old_result.get(game)
                print(game, "Старая обложка сохранена")

        except Exception as error:
            result[game] = old_result.get(game)
            print(game, "Ошибка:", error)

    with open("covers.json", "w", encoding="utf-8") as file:
        json.dump(result, file, ensure_ascii=False, indent=2)

    print("Проверка обложек завершена")


if __name__ == "__main__":
    main()
