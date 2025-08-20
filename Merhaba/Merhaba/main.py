#!/usr/bin/env python3
"""
Discord Music Bot - Main Entry Point
Supports YouTube, YouTube Music, and Spotify playback
"""

import asyncio
import os
import sys
from bot import MusicBot

async def main():
    """Main function to start the Discord music bot"""
    try:
        # Get Discord bot token from environment
        bot_token = os.getenv('DISCORD_BOT_TOKEN')
        
        if not bot_token:
            print("Error: DISCORD_BOT_TOKEN environment variable not set!")
            print("Please set your Discord bot token in the environment variables.")
            sys.exit(1)
        
        # Create and start the bot
        bot = MusicBot()
        
        print("Starting Discord Music Bot...")
        print("Bot is connecting to Discord...")
        
        # Start the bot
        await bot.start(bot_token)
        
    except Exception as e:
        print(f"Failed to start bot: {e}")
        sys.exit(1)

if __name__ == "__main__":
    # Run the bot
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nBot stopped by user.")
    except Exception as e:
        print(f"Unexpected error: {e}")
