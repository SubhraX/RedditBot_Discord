# bot.py
import asyncio
import os
import logging
import random
from pathlib import Path
from typing import Optional, Awaitable, Tuple, List, Any

import discord
from discord import Embed, Object, TextChannel
from discord.app_commands import CommandTree
from dotenv import load_dotenv

load_dotenv()

from commands import setup_commands
from db import has_posted, mark_posted, init_db
from reddit import load_subreddits, create_reddit_client, get_random_post

ytdl = None

# --- CONFIGURATION ---
CHANNEL_ID: int = int(os.getenv("TARGET_CHANNEL_ID", "0"))
POST_INTERVAL: int = int(os.getenv("POST_INTERVAL", "600"))
GUILD_ID: Optional[int] = int(os.getenv("GUILD_ID", "0")) if os.getenv("GUILD_ID", "").isdigit() else None

# --- LOGGING SETUP ---
logging.basicConfig(level=logging.INFO, format='[%(asctime)s] [%(levelname)s] %(message)s', datefmt='%Y-%m-%d %H:%M:%S')
log = logging.getLogger("meme-bot")

# --- FFMPEG UTILITIES (Stubs) ---
def ensure_ffmpeg_from_archive() -> None: pass
def find_ffmpeg() -> Optional[str]: return None
async def run_cmd_async(cmd: List[str], timeout: int = 300) -> Tuple[bool, str, int]: return (False, "FFmpeg disabled", -1)


# --- DISCORD BOT CLASS ---

class MemeBot(discord.Client):

    def __init__(self, intents: discord.Intents):
        super().__init__(intents=intents)
        self.tree: CommandTree = CommandTree(self)
        self.reddit = create_reddit_client()
        self.subreddits: List[str] = load_subreddits()
        self.channel: Optional[TextChannel] = None
        self.ffmpeg: Optional[str] = None
        self.force_next_meme: bool = False
        self.sleep_task: Optional[asyncio.Task] = None


    async def setup_hook(self) -> None:
        setup_commands(self)
        if GUILD_ID:
            await self.tree.sync(guild=Object(id=GUILD_ID))
        else:
            await self.tree.sync()

    async def on_ready(self) -> None:
        log.info(f"Bot online as {self.user}")
        try:
            self.channel = await self.fetch_channel(CHANNEL_ID)
            log.info(f"Posting channel set: {self.channel.name}")
        except Exception as e:
            log.error(f"Failed to fetch posting channel: {e}")
            return

        await self.change_presence(activity=discord.Activity(type=discord.ActivityType.watching, name="Reddit 🖼️"))

        asyncio.create_task(self.meme_loop())
        log.info("meme_loop started")

    # --- CORE POSTING LOGIC ---

    async def send_post(self, post: dict) -> bool:
        subreddit: str = post.get("subreddit", "")
        nsfw: bool = post.get("nsfw", False)
        # Dynamic icon URL fetched from reddit.py, with a stable fallback
        subreddit_icon: str = post.get("subreddit_icon", "https://www.redditstatic.com/desktop2x/img/favicon/apple-icon-180x180.png")

        await self.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name=f"Reddit | r/{subreddit}"
            )
        )

        title: str = post.get("title", "")
        reddit_link: str = f"https://reddit.com{post.get('permalink','')}"

        # Determine the color based on NSFW status
        embed_color = discord.Color(0xFF4500) # Reddit Orange
        if nsfw:
            title = f"🔞 NSFW — {title}"
            embed_color = discord.Color.red()

        embed: Embed = Embed(
            title=title,
            url=reddit_link,
            color=embed_color
        )
        
        # Set the author/icon using the dynamic icon URL
        embed.set_author(
            name=f"r/{subreddit}",
            url=f"https://reddit.com/r/{subreddit}",
            icon_url=subreddit_icon 
        )

        video_url: Optional[str] = post.get("video_url")
        image: Optional[str] = post.get("url")
        preview: Optional[str] = post.get("image_preview")
        
        # --- Footer Generation ---
        footer_text = (
            f"u/{post.get('author','[deleted]')} • 👍 {post.get('score',0)} "
            f"📈{int(post.get('upvote_ratio',0.0)*100)}% • 💬 {post.get('num_comments',0)}"
        )
        
        # Add video icon if it's a video post
        if video_url:
            footer_text = f"🎬 VIDEO • {footer_text}"
            
        embed.set_footer(text=footer_text)
        # --- End Footer Generation ---
        
        content: str = ""
        media_url: Optional[str] = None

        if video_url and preview:
            # Use the preview image for the embed (no raw link in content)
            media_url = preview 
            log.info(f"Posting video preview thumbnail: {preview}")
        
        elif image and image.lower().endswith((".jpg", ".jpeg", ".png", ".gif", ".webp")):
            media_url = image
            log.info(f"Posting direct image: {image}")
            
        elif preview:
            media_url = preview
            log.info(f"Posting image preview: {preview}")
            
        else:
            log.info(f"Post {post.get('id')} has no usable media or preview, skipping.")
            return False

        if media_url:
            embed.set_image(url=media_url)

        await self.channel.send(content=content, embed=embed)

        try:
            await mark_posted(post["id"], post["subreddit"], post["title"], post["url"])
        except Exception:
            log.exception("Failed to mark post as posted")

        return True


    # --- LOOP AND EXECUTION ---

    async def meme_loop(self) -> Awaitable[None]:
        await self.wait_until_ready()

        if not self.channel:
            log.error("No posting channel set. Cannot start loop.")
            return

        while True:
            try:
                subreddit: str = random.choice(self.subreddits)
                log.info(f"Selected subreddit: {subreddit}")

                post: Optional[dict] = get_random_post(self.reddit, subreddit)

                if not post:
                    log.info(f"No valid post in r/{subreddit} — retrying in 2s")
                    await asyncio.sleep(2)
                    continue

                if await has_posted(post["id"]):
                    log.info(f"Already posted {post['id']} — retrying in 2s")
                    await asyncio.sleep(2)
                    continue

                post_successful: bool = False
                try:
                    post_successful = await self.send_post(post)
                    if post_successful:
                        log.info("Post sent successfully.")
                except Exception:
                    log.exception("Failed to send post — retrying in 5s")
                    await asyncio.sleep(5)
                    continue
                
                if not post_successful:
                    await asyncio.sleep(2)
                    continue

                if self.force_next_meme:
                    self.force_next_meme = False
                    log.info("Force next meme received. Skipping long wait.")
                    await asyncio.sleep(2)
                else:
                    log.info(f"Waiting {POST_INTERVAL} seconds until next meme...")
                    try:
                        self.sleep_task = asyncio.create_task(asyncio.sleep(POST_INTERVAL))
                        await self.sleep_task
                    except asyncio.CancelledError:
                        log.info("Sleep task cancelled by /nextmeme command.")
                    finally:
                        self.sleep_task = None

            except Exception:
                log.exception("Loop error occurred")
                await asyncio.sleep(5)


if __name__ == "__main__":
    async def main():
        intents: discord.Intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True 

        bot: MemeBot = MemeBot(intents=intents)
        await init_db()

        token: Optional[str] = os.getenv("DISCORD_TOKEN")
        if not token:
            raise Exception("DISCORD_TOKEN missing from environment variables")

        await bot.start(token)

    asyncio.run(main())