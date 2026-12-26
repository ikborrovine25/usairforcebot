import os
import json
import time
import random
import asyncio
import requests
import edge_tts
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips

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

# The bot tries these models in order if one is busy or unavailable.
MODELS = ["gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]

VOICE = "en-US-GuyNeural"
HEADERS = {"User-Agent": "MilitaryTikTokBot/1.0 (personal project)"}
WIDTH = 1080
HEIGHT = 1920


def ask_gemini(prompt):
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json"},
    }

    for attempt in range(5):
        for model in MODELS:
            url = (
                "https://generativelanguage.googleapis.com/v1beta/models/"
                + model + ":generateContent?key=" + API_KEY
            )
            try:
                response = requests.post(url, json=body, timeout=120)
            except requests.exceptions.RequestException as error:
                print("Problem with", model, ":", type(error).__name__)
                continue

            if response.status_code == 200:
                print("Story written by", model)
                return response.json()["candidates"][0]["content"]["parts"][0]["text"]

            print(model, "answered", response.status_code)

        wait = 15 * (attempt + 1)
        print("All models busy. Waiting", wait, "seconds, then trying again.")
        time.sleep(wait)

    raise SystemExit("Gemini did not answer after several tries.")


def make_story():
    topic = random.choice(TOPICS)
    prompt = (
        "You write scripts for short TikTok videos for a page called "
        "US Air Force 21st Century. The page covers the Air Force, Navy, "
        "ground forces, and new military innovations worldwide. "
        "Pick one specific story about this topic: " + topic + ". "
        "Avoid the most obvious choice. "
        "Use only well established facts. Never invent numbers, dates or quotes, "
        "and do not present anything as breaking news. "
        "The whole video is about 40 seconds, so write 90 to 110 words of narration in total. "
        "The first sentence must be a hook that makes people keep watching. "
        "End with a short question that invites comments. "
        "Reply ONLY with JSON in this shape: "
        '{"title": "...", "scenes": [{"narration": "...", "image_search": "..."}]} '
        "Use 5 or 6 scenes. Each narration is one or two short sentences. "
        "Each image_search is 2 to 4 words naming a real aircraft, ship or vehicle, "
        "for example 'F-22 Raptor' or 'USS Gerald R. Ford'."
    )
    text = ask_gemini(prompt)
    return json.loads(text)


async def make_voice(text, path):
    communicate = edge_tts.Communicate(text, VOICE)
    await communicate.save(path)


def find_photo(search_words, path):
    url = "https://commons.wikimedia.org/w/api.php"
    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": search_words,
        "gsrnamespace": 6,
        "gsrlimit": 8,
        "prop": "imageinfo",
        "iiprop": "url|mime",
        "iiurlwidth": 1080,
    }
    data = requests.get(url, params=params, headers=HEADERS, timeout=60).json()
    pages = data.get("query", {}).get("pages", {})
    for page in pages.values():
        info = page.get("imageinfo", [{}])[0]
        if info.get("mime") in ("image/jpeg", "image/png"):
            image_url = info.get("thumburl") or info.get("url")
            image = requests.get(image_url, headers=HEADERS, timeout=60)
            if image.status_code == 200:
                with open(path, "wb") as f:
                    f.write(image.content)
                return True
    return False


def make_clip(photo_path, voice_path):
    audio = AudioFileClip(voice_path)
    clip = ImageClip(photo_path).set_duration(audio.duration + 0.3)
    clip = clip.resize(height=HEIGHT)
    if clip.w < WIDTH:
        clip = clip.resize(width=WIDTH)
    clip = clip.crop(
        x_center=clip.w / 2,
        y_center=clip.h / 2,
        width=WIDTH,
        height=HEIGHT,
    )
    return clip.set_audio(audio)


async def main():
    story = make_story()
    print("Title:", story["title"])

    os.makedirs("media", exist_ok=True)
    clips = []

    for i, scene in enumerate(story["scenes"]):
        voice_path = f"media/scene_{i}.mp3"
        photo_path = f"media/scene_{i}.jpg"

        await make_voice(scene["narration"], voice_path)

        found = find_photo(scene["image_search"], photo_path)
        if not found:
            found = find_photo("United States military", photo_path)
        if not found:
            print("No photo for scene", i, "- skipping")
            continue

        clips.append(make_clip(photo_path, voice_path))
        print("Scene", i, "done")

    if not clips:
        raise SystemExit("No scenes could be built.")

    video = concatenate_videoclips(clips, method="compose")
    video.write_videofile("final_video.mp4", fps=24, codec="libx264", audio_codec="aac")
    print("Video ready: final_video.mp4")


if __name__ == "__main__":
    asyncio.run(main())
