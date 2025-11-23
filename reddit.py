# reddit.py – FINAL STABLE VERSION (2025)
import praw
import os
import json
import random
from dotenv import load_dotenv
load_dotenv()


# ============================
# LOAD SUBREDDITS
# ============================
def load_subreddits(path="subreddits.json"):
    try:
        with open(path, "r", encoding="utf-8") as f:
            subs = json.load(f).get("subreddits", [])
            print(f"[DEBUG] Loaded {len(subs)} subreddits.")
            return subs
    except Exception as e:
        print(f"[ERROR] Could not load subreddits.json: {e}")
        return []


# ============================
# REDDIT CLIENT
# ============================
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


# ============================
# VIDEO EXTRACTOR
# ============================
def extract_video(post):
    """Extract Reddit-hosted video fallback_url."""
    try:
        media = post.media or post.secure_media
        if media and isinstance(media, dict):
            rv = media.get("reddit_video")
            if rv:
                return rv.get("fallback_url")
    except:
        pass

    # fallback: preview video (low quality)
    try:
        preview = post.preview
        if preview and "reddit_video_preview" in preview:
            return preview["reddit_video_preview"].get("fallback_url")
    except:
        pass

    return None


# ============================
# FIND PREVIEW IMAGE
# ============================
def extract_preview(post):
    """Find the best preview image for any Reddit post."""
    try:
        preview = post.preview
        if preview and "images" in preview:
            return preview["images"][0]["source"]["url"]
    except:
        pass

    # Gallery post
    try:
        if hasattr(post, "gallery_data"):
            item = post.media_metadata
            first_key = list(item.keys())[0]
            return item[first_key]["p"][3]["u"]
    except:
        pass

    return None


# ============================
# CHECK IF URL IS AN IMAGE
# ============================
def is_image(url: str):
    if not url:
        return False

    url = url.lower()

    # reddit CDN images
    if "i.redd.it" in url or "preview.redd.it" in url:
        return True

    # external reddit previews
    if "external-preview.redd.it" in url:
        return True

    # imgur images
    if "imgur.com" in url and not url.endswith(".gifv"):
        return True

    # image extensions
    if url.endswith((".jpg", ".jpeg", ".png", ".gif", ".webp")):
        return True

    return False


# ============================
# FIX IMGUR GIFV
# ============================
def fix_imgur(url: str):
    if url.endswith(".gifv"):
        return url.replace(".gifv", ".mp4")
    return url


# ============================
# GET RANDOM POST
# ============================
def get_random_post(reddit, subreddit_name):
    print(f"[DEBUG] Fetching r/{subreddit_name}...")

    try:
        posts = list(reddit.subreddit(subreddit_name).hot(limit=50))
    except Exception as e:
        print(f"[ERROR] Cannot fetch r/{subreddit_name}: {e}")
        return None

    if not posts:
        print("[DEBUG] No posts returned for this subreddit.")
        return None

    random.shuffle(posts)

    # --- ADDED: Fetch Subreddit Icon URL ---
    subreddit_icon_url = "https://www.redditstatic.com/desktop2x/img/favicon/apple-icon-180x180.png" # Fallback icon
    try:
        # Fetch the Subreddit object
        subreddit_obj = reddit.subreddit(subreddit_name)
        # Check for the icon and use it, otherwise use the default icon
        if subreddit_obj.icon_img:
            subreddit_icon_url = subreddit_obj.icon_img
            print(f"[DEBUG] Found custom subreddit icon: {subreddit_icon_url}")
        elif subreddit_obj.community_icon: # Some subreddits use community_icon
            subreddit_icon_url = subreddit_obj.community_icon
            print(f"[DEBUG] Found custom community icon: {subreddit_icon_url}")
    except Exception as e:
        print(f"[ERROR] Failed to fetch subreddit icon for r/{subreddit_name}: {e}")
    # ---------------------------------------

    for post in posts:
        url = fix_imgur(post.url)
        print(f"[DEBUG] Checking {post.id} | URL: {url}")

        # Extract media
        video = extract_video(post)
        preview = extract_preview(post)
        image_ok = is_image(url)

        # Decision rules
        if video:
            print(f"[DEBUG] ✓ Video selected: {video}")
            media_ok = True
        elif image_ok:
            print("[DEBUG] ✓ Image selected")
            media_ok = True
        elif preview:
            print("[DEBUG] ✓ Preview image selected (fallback)")
            media_ok = True
        else:
            print("[DEBUG] ✗ Skipping — no usable media")
            continue

        print(f"[DEBUG] → SELECTED POST {post.id}\n")

        return {
            "id": post.id,
            "title": post.title or "",
            "url": url,
            "video_url": video,
            "image_preview": preview,
            "author": str(post.author) if post.author else "[deleted]",
            "score": getattr(post, "score", 0),
            "upvote_ratio": getattr(post, "upvote_ratio", 0.0),
            "num_comments": getattr(post, "num_comments", 0),
            "subreddit": subreddit_name,
            "nsfw": getattr(post, "over_18", False),
            "permalink": getattr(post, "permalink", ""),
            "subreddit_icon": subreddit_icon_url # ADDED: Subreddit icon URL
        }

    print("[DEBUG] No valid media posts found in this subreddit.")
    return None