import os
import json
import random
import requests

# Topics the bot can choose from. You can add more any time.
TOPICS = [
    "new US Air Force fighter jets and stealth technology",
    "US Navy aircraft carriers and warships",
    "US Army ground forces and modern armored vehicles",
    "military drones and unmanned aircraft around the world",
    "new military innovations from countries around the world",
    "famous military aircraft and how they changed warfare",
    "future military technology and the next generation of weapons",
]

API_KEY = os.environ["GEMINI_API_KEY"]
URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    "gemini-2.0-flash:generateContent?key=" + API_KEY
)


def make_story():
    topic = random.choice(TOPICS)

    # The bot writes its own prompt. You never have to type one.
    prompt = (
        "You write scripts for short TikTok videos for a page called "
        "US Air Force 21st Century. The page covers the Air Force, Navy, "
        "ground forces, and new military innovations worldwide. "
        "Pick one specific, interesting story about this topic: " + topic + ". "
        "Keep it factual and exciting. The whole video is about 40 seconds. "
        "Reply ONLY with JSON in this shape: "
        '{"title": "...", "scenes": [{"narration": "...", "image_search": "..."}]} '
        "Use 5 or 6 scenes. Each narration is one or two short sentences. "
        "Each image_search is a few words to find a matching public domain photo."
    )

    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json"},
    }

    response = requests.post(URL, json=body, timeout=60)
    response.raise_for_status()
    text = response.json()["candidates"][0]["content"]["parts"][0]["text"]
    return json.loads(text)


if __name__ == "__main__":
    story = make_story()
    with open("story.json", "w") as f:
        json.dump(story, f, indent=2)
    print("Title:", story["title"])
    for scene in story["scenes"]:
        print("-", scene["narration"])
