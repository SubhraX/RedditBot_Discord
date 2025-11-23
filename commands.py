# commands.py
import discord
from discord import app_commands

def setup_commands(bot):

    @app_commands.command(name="ping", description="Replies with pong")
    async def ping(interaction: discord.Interaction):
        await interaction.response.send_message("Pong!")

    @app_commands.command(name="nextmeme", description="Force next meme now")
    async def nextmeme(interaction: discord.Interaction):
        
        # Check if the bot is currently in a long sleep and cancel it
        if bot.sleep_task and not bot.sleep_task.done():
            bot.sleep_task.cancel()
            await interaction.response.send_message("Posting next meme... **(Forcing immediate post)**")
        else:
            # Set the flag for when the bot is not in a long sleep (e.g., waiting 2s for a retry)
            bot.force_next_meme = True
            await interaction.response.send_message("Posting next meme... (Will post after current operation)")

    bot.tree.add_command(ping)
    bot.tree.add_command(nextmeme)