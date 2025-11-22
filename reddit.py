# reddit.py (FINAL STABLE VERSION)
import praw
import os
import json
import random
from dotenv import load_dotenv
load_dotenv()


def load_subreddits(path="subreddits.json"):
    try:
        with open(path, "r", encoding="utf-8") as f:
            subs = json.load(f).get("subreddits", [])
            print(f"[DEBUG] Loaded {len(subs)} subreddits.")
            return subs
    except Exception as e:
        print(f"[ERROR] Could not load subreddits.json: {e}")
        return []


def create_reddit_client():
    print("[DEBUG] Creating Reddit client...")

    reddit = praw.Reddit(
        client_id=os.getenv("REDDIT_CLIENT_ID"),
        client_secret=os.getenv("REDDIT_CLIENT_SECRET"),
        user_agent=os.getenv("REDDIT_USER_AGENT"),
        username=os.getenv("REDDIT_USERNAME"),
        password=os.getenv("REDDIT_PASSWORD"),
        check_for_async=False
    )

    try:
        me = reddit.user.me()
        print(f"[DEBUG] Reddit login OK as {me}")
    except Exception as e:
        print(f"[ERROR] Reddit login failed: {e}")
        raise

    return reddit


def extract_video(post):
    """Return a fallback mp4 URL if post contains Reddit-hosted video."""
    try:
        media = post.media or post.secure_media
        if media and isinstance(media, dict):
            rv = media.get("reddit_video")
            if rv:
                return rv.get("fallback_url")
    except:
        pass

    try:
        preview = post.preview
        if preview and "reddit_video_preview" in preview:
            return preview["reddit_video_preview"]["fallback_url"]
    except:
        pass

    return None


def get_random_post(reddit, subreddit_name):
    print(f"[DEBUG] Fetching r/{subreddit_name}...")

    try:
        posts = list(reddit.subreddit(subreddit_name).hot(limit=40))
    except Exception as e:
        print(f"[ERROR] Cannot fetch r/{subreddit_name}: {e}")
        return None

    if not posts:
        print("[DEBUG] No posts returned by Reddit!")
        return None

    random.shuffle(posts)

    for post in posts:
        print(f"[DEBUG] Checking {post.id} | URL: {post.url}")

        video = extract_video(post)
        image_ok = post.url.lower().endswith(
            (".jpg", ".jpeg", ".png", ".gif", ".mp4")
        )

        # If video OR image found → good
        if video:
            print(f"[DEBUG] ✓ Video detected: {video}")
        if image_ok:
            print(f"[DEBUG] ✓ Image detected")

        if not (video or image_ok):
            print("[DEBUG] ✗ Skipping — no usable media")
            continue

        print(f"[DEBUG] → SELECTED POST {post.id}\n")
        return {
            "id": post.id,
            "title": post.title or "",
            "url": post.url or "",
            "video_url": video,
            "author": str(post.author) if post.author else "[deleted]",
            "score": getattr(post, "score", 0),
            "upvote_ratio": getattr(post, "upvote_ratio", 0.0),
            "num_comments": getattr(post, "num_comments", 0),
            "subreddit": subreddit_name,
            "nsfw": getattr(post, "over_18", False),
            "permalink": getattr(post, "permalink", "")
        }

    print("[DEBUG] No valid (media) posts found in this subreddit.")
    return None
