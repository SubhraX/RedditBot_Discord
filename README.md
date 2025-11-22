# **MemeBot – Automated Reddit Meme Poster for Discord**

MemeBot is a Discord bot that automatically fetches memes from Reddit and posts them into a specified Discord channel.
It supports:

* 🔥 **Automatic meme posting**
* ⚡ **Instant post on startup**
* ⏳ Interval-based posting
* 🎬 **Embedded Reddit video previews** (no downloading needed)
* 🖼 Clean image embeds
* 🔘 Slash commands (`/ping`, `/nextmeme`)
* 🧠 Duplicate-prevention using SQLite
* 📁 Custom subreddit list

---

## **📦 Requirements**

Install dependencies:

```bash
pip install -r requirements.txt
```

Your `requirements.txt` should include:

```
discord.py==2.3.2
praw
aiohttp
aiosqlite
python-dotenv
```

---

## **📝 Setup**

### 1. Create a `.env` file:

```
DISCORD_TOKEN=your_bot_token
TARGET_CHANNEL_ID=1234567890
POST_INTERVAL=600
GUILD_ID=your_server_id   # optional
REDDIT_CLIENT_ID=xxxx
REDDIT_CLIENT_SECRET=xxxx
REDDIT_USER_AGENT=your_app_name
REDDIT_USERNAME=your_reddit_username
REDDIT_PASSWORD=your_reddit_password
```

---

### 2. Add subreddits

Edit `subreddits.json`:

```json
{
  "subreddits": [
    "memes",
    "dankmemes",
    "funny",
    "nextfuckinglevel"
  ]
}
```

---

## **🚀 Running the Bot**

Start the bot with:

```bash
python main.py
```

---

## **🔧 Commands**

### `/ping`

Simple test command — replies with **Pong!**

### `/nextmeme`

Forces the bot to instantly post a meme (ignores timer).

---

## **📸 Embed Features**

* Auto-generated Reddit-style embeds
* Video preview thumbnails (like YouTube embeds)
* NSFW tag support
* Cleaner layout

---

## **📁 Project Structure**

```
project/
├── bot.py
├── reddit.py
├── db.py
├── commands.py
├── main.py
├── subreddits.json
└── .env
```
