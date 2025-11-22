# bot.py
import discord
import asyncio
import os
import logging
import random

from dotenv import load_dotenv
load_dotenv()

from commands import setup_commands
from db import has_posted, mark_posted
from reddit import load_subreddits, create_reddit_client, get_random_post


# -------- ENV --------
CHANNEL_ID = int(os.getenv("TARGET_CHANNEL_ID", "0"))
POST_INTERVAL = int(os.getenv("POST_INTERVAL", "600"))

_raw_guild = os.getenv("GUILD_ID", "").strip()
GUILD_ID = int(_raw_guild) if _raw_guild.isdigit() else None


# -------- LOGGING --------
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] [%(levelname)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger("meme-bot")



class MemeBot(discord.Client):
    def __init__(self, intents, *args, **kwargs):
        super().__init__(intents=intents, *args, **kwargs)

        self.tree = discord.app_commands.CommandTree(self)

        self.reddit = create_reddit_client()
        self.subreddits = load_subreddits()
        logger.info(f"Loaded {len(self.subreddits)} subreddits.")

        self.channel = None
        self.force_next_meme = False



    async def setup_hook(self):
        setup_commands(self)

        if GUILD_ID:
            await self.tree.sync(guild=discord.Object(id=GUILD_ID))
            logger.info("Slash commands synced (guild)")
        else:
            await self.tree.sync()
            logger.info("Slash commands synced (global)")



    async def on_ready(self):
        logger.info(f"Bot online as {self.user}")

        try:
            self.channel = await self.fetch_channel(CHANNEL_ID)
            logger.info(f"Posting channel: {self.channel.name}")
        except Exception as e:
            logger.error(f"Failed to load posting channel: {e}")
            return

        await self.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name="Reddit 🤖"
            )
        )

        asyncio.create_task(self.meme_loop())
        logger.info("meme_loop started")



    async def send_post(self, post):
        """Reddit-style embed with clickable video preview like YouTube."""
        reddit_link = f"https://reddit.com{post['permalink']}"

        embed = discord.Embed(
            title=post["title"][:256],
            url=reddit_link,
            color=0xFF4500
        )

        embed.set_author(name=f"u/{post['author']} • r/{post['subreddit']}")
        embed.add_field(name="👍 Upvotes", value=str(post["score"]), inline=True)
        embed.add_field(name="📈 Ratio",
                        value=f"{post['upvote_ratio'] * 100:.0f}%",
                        inline=True)
        embed.add_field(name="💬 Comments",
                        value=str(post["num_comments"]), inline=True)

        embed.set_footer(text="🔞 NSFW • Reddit" if post["nsfw"] else "Reddit")

        # If Reddit video → show video preview thumbnail
        if post["video_url"]:
            # Replace DASH_xxx.mp4 → DASH_96.jpg
            if "DASH_" in post["video_url"]:
                base = post["video_url"].split("DASH_")[0]
                embed.set_image(url=base + "DASH_96.jpg")

        # If image → display directly
        elif post["url"].lower().endswith((".jpg", ".png", ".gif", ".jpeg")):
            embed.set_image(url=post["url"])

        # Send the embed (Discord auto-embeds Reddit videos beautifully)
        await self.channel.send(embed=embed)

        await mark_posted(
            post["id"], post["subreddit"], post["title"], post["url"]
        )

        await self.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name=f"r/{post['subreddit']}"
            )
        )



    async def meme_loop(self):
        """Posts immediately on start, then waits interval."""
        await self.wait_until_ready()

        if not self.channel:
            logger.error("No posting channel loaded!")
            return

        logger.info("meme_loop running...")

        first_run = True

        while True:
            try:
                # Immediate post on startup
                if not first_run:
                    waited = 0
                    while waited < POST_INTERVAL and not self.force_next_meme:
                        await asyncio.sleep(1)
                        waited += 1
                first_run = False

                self.force_next_meme = False

                subreddit = random.choice(self.subreddits)
                post = get_random_post(self.reddit, subreddit)

                if not post:
                    logger.warning(f"No valid post in r/{subreddit}")
                    continue

                if await has_posted(post["id"]):
                    continue

                await self.send_post(post)

            except Exception as e:
                logger.error(f"Loop error: {e}")
                await asyncio.sleep(3)
