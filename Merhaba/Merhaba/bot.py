"""
Discord Music Bot - Main Bot Class
Handles bot initialization and command loading
"""

import discord
from discord.ext import commands
import os
import asyncio
from config import BotConfig
from music_cog import MusicCog

# Try to load opus for voice support
try:
    import nacl
    print("✅ PyNaCl is available for voice support")
except ImportError:
    print("⚠️ PyNaCl not found, voice may not work properly")

try:
    if not discord.opus.is_loaded():
        discord.opus.load_opus('opus')
        print("✅ Opus loaded successfully")
except Exception as e:
    print("⚠️ Using FFmpegOpusAudio fallback (this is normal)")

class MusicBot(commands.Bot):
    """Main Discord Music Bot class"""
    
    def __init__(self):
        # Set up bot intents
        intents = discord.Intents.default()
        intents.message_content = True
        intents.voice_states = True
        intents.guilds = True
        
        # Initialize the bot
        super().__init__(
            command_prefix=BotConfig.COMMAND_PREFIX,
            intents=intents,
            help_command=None  # We'll create a custom help command
        )
        
        # Bot state
        self.is_ready = False
        
    async def setup_hook(self):
        """Setup hook called when bot is starting"""
        try:
            # Add the music cog
            await self.add_cog(MusicCog(self))
            print("✅ Music cog loaded successfully")
            
        except Exception as e:
            print(f"❌ Failed to load music cog: {e}")
    
    async def on_ready(self):
        """Called when the bot is ready"""
        self.is_ready = True
        print(f"🎵 {self.user} is now online!")
        print(f"📊 Connected to {len(self.guilds)} server(s)")
        print(f"🔧 Command prefix: {BotConfig.COMMAND_PREFIX}")
        
        # Set modern bot activity with rotating status
        activities = [
            discord.Activity(type=discord.ActivityType.listening, name="🎵 Spotify, YouTube & YT Music"),
            discord.Activity(type=discord.ActivityType.playing, name="🎵 High Quality Music"),
            discord.Activity(type=discord.ActivityType.watching, name="🎵 !help | Modern Music Bot")
        ]
        
        import random
        activity = random.choice(activities)
        await self.change_presence(
            status=discord.Status.online,
            activity=activity
        )
    
    async def on_command_error(self, ctx, error):
        """Global error handler"""
        if isinstance(error, commands.CommandNotFound):
            await ctx.send(f"❌ Command not found. Use `{BotConfig.COMMAND_PREFIX}help` for available commands.")
        elif isinstance(error, commands.MissingRequiredArgument):
            await ctx.send(f"❌ Missing required argument. Use `{BotConfig.COMMAND_PREFIX}help {ctx.command}` for usage.")
        elif isinstance(error, commands.CommandOnCooldown):
            await ctx.send(f"⏰ Command is on cooldown. Try again in {error.retry_after:.2f} seconds.")
        else:
            print(f"Unexpected error in command {ctx.command}: {error}")
            await ctx.send("❌ An unexpected error occurred. Please try again.")
    
    async def on_voice_state_update(self, member, before, after):
        """Handle voice state updates"""
        # If the bot is alone in a voice channel, disconnect after 5 minutes
        if member == self.user:
            return
            
        voice_client = discord.utils.get(self.voice_clients, guild=member.guild)
        if voice_client and voice_client.channel:
            # Check if bot is alone in voice channel
            members_in_channel = [m for m in voice_client.channel.members if not m.bot]
            if len(members_in_channel) == 0:
                # Start a timer to disconnect if still alone
                await asyncio.sleep(300)  # 5 minutes
                # Check again
                members_in_channel = [m for m in voice_client.channel.members if not m.bot]
                if len(members_in_channel) == 0:
                    await voice_client.disconnect()
                    print(f"🔌 Disconnected from {voice_client.channel.name} due to inactivity")
