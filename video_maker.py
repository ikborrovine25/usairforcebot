import json
from moviepy.editor import (
    ImageClip,
    AudioFileClip,
    concatenate_videoclips,
)

WIDTH = 1080
HEIGHT = 1920


def make_clip(photo_path, voice_path):
    audio = AudioFileClip(voice_path)
    clip = ImageClip(photo_path).set_duration(audio.duration + 0.3)

    # Fill the vertical screen: scale up, then crop the middle.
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


def main():
    with open("story.json") as f:
        story = json.load(f)

    clips = []
    for i in range(len(story["scenes"])):
        try:
            clips.append(make_clip(f"media/scene_{i}.jpg", f"media/scene_{i}.mp3"))
        except Exception as error:
            print("Skipping scene", i, error)

    video = concatenate_videoclips(clips, method="compose")
    video.write_videofile("final_video.mp4", fps=24, codec="libx264", audio_codec="aac")
    print("Video ready: final_video.mp4")


if __name__ == "__main__":
    main()
