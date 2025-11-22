# main.py
import asyncio
import os
from dotenv import load_dotenv
import discord

from bot import MemeBot
from db import init_db

def main():
    load_dotenv()
    token = os.getenv("DISCORD_TOKEN")
    if not token:
        raise Exception("DISCORD_TOKEN missing in .env file!")

    intents = discord.Intents.default()
    intents.message_content = False

    # Start async
    async def start_bot():
        await init_db()
        client = MemeBot(intents=intents)
        await client.start(token)

    asyncio.run(start_bot())

if __name__ == "__main__":
    main()
