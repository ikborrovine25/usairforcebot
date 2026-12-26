import os
import json
import asyncio
import requests
import edge_tts

VOICE = "en-US-GuyNeural"
HEADERS = {"User-Agent": "MilitaryTikTokBot/1.0 (personal project)"}


async def make_voice(text, path):
    communicate = edge_tts.Communicate(text, VOICE)
    await communicate.save(path)


def find_photo(search_words, path):
    # Searches Wikimedia Commons, which holds many free and public domain images.
    url = "https://commons.wikimedia.org/w/api.php"
    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": search_words + " filetype:bitmap",
        "gsrnamespace": 6,
        "gsrlimit": 5,
        "prop": "imageinfo",
        "iiprop": "url|mime",
        "iiurlwidth": 1080,
    }
    data = requests.get(url, params=params, headers=HEADERS, timeout=60).json()
    pages = data.get("query", {}).get("pages", {})
    for page in pages.values():
        info = page["imageinfo"][0]
        if info["mime"] in ("image/jpeg", "image/png"):
            image_url = info.get("thumburl") or info["url"]
            image = requests.get(image_url, headers=HEADERS, timeout=60)
            with open(path, "wb") as f:
                f.write(image.content)
            return True
    return False


async def main():
    with open("story.json") as f:
        story = json.load(f)

    os.makedirs("media", exist_ok=True)

    for i, scene in enumerate(story["scenes"]):
        voice_path = f"media/scene_{i}.mp3"
        photo_path = f"media/scene_{i}.jpg"

        await make_voice(scene["narration"], voice_path)

        found = find_photo(scene["image_search"], photo_path)
        if not found:
            # Backup: try a simpler search using the title.
            find_photo(story["title"], photo_path)

        print("Scene", i, "done")


if __name__ == "__main__":
    asyncio.run(main())
