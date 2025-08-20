"""
Discord Music Bot - Music Cog
Main music functionality including playback, queue management, and commands
"""

import discord
from discord.ext import commands
import asyncio
import yt_dlp
import random
from collections import deque
from config import BotConfig, SpotifyConfig
from utils import URLValidator, EmbedBuilder, TimeFormatter, TextFormatter


class YTDLSource(discord.PCMVolumeTransformer):
    """YouTube-DL audio source for Discord"""

    def __init__(self, source, *, data, volume=0.5):
        super().__init__(source, volume)
        self.data = data
        self.title = data.get('title')
        self.url = data.get('url')
        self.duration = data.get('duration')
        self.thumbnail = data.get('thumbnail')
        self.uploader = data.get('uploader')

    @classmethod
    async def from_url(cls, url, *, loop=None, stream=False):
        """Create audio source from URL"""
        loop = loop or asyncio.get_event_loop()

        ytdl = yt_dlp.YoutubeDL(BotConfig.YTDL_OPTIONS)

        try:
            data = await loop.run_in_executor(
                None, lambda: ytdl.extract_info(url, download=not stream))

            if data and 'entries' in data:
                # Playlist
                entries = []
                for entry in data['entries']:
                    if entry:
                        entries.append(entry)
                return entries
            elif data:
                # Single video
                return [data]
            else:
                return []

        except Exception as e:
            print(f"Error extracting info from {url}: {e}")
            raise e

    @classmethod
    async def create_source(cls, data, *, loop=None):
        """Create audio source from extracted data"""
        loop = loop or asyncio.get_event_loop()

        try:
            source = discord.FFmpegPCMAudio(
                data['url'],
                before_options=BotConfig.FFMPEG_OPTIONS['before_options'],
                options=BotConfig.FFMPEG_OPTIONS['options'])
            return cls(source, data=data)
        except Exception as e:
            print(f"Error creating audio source: {e}")
            raise e


class MusicQueue:
    """Music queue management"""

    def __init__(self):
        self.queue = deque()
        self.current = None
        self.loop = False
        self.shuffle = False

    def add(self, song):
        """Add song to queue"""
        if len(self.queue) >= BotConfig.MAX_QUEUE_SIZE:
            raise ValueError("Queue is full")
        self.queue.append(song)

    def add_multiple(self, songs):
        """Add multiple songs to queue"""
        for song in songs:
            if len(self.queue) >= BotConfig.MAX_QUEUE_SIZE:
                break
            self.queue.append(song)

    def next(self):
        """Get next song from queue"""
        if self.loop and self.current:
            return self.current

        if self.queue:
            if self.shuffle:
                # Random selection for shuffle
                index = random.randint(0, len(self.queue) - 1)
                song = self.queue[index]
                del self.queue[index]
                return song
            else:
                return self.queue.popleft()
        return None

    def clear(self):
        """Clear the queue"""
        self.queue.clear()
        self.current = None

    def skip(self):
        """Skip current song"""
        self.current = None

    def get_queue_list(self):
        """Get list representation of queue"""
        return list(self.queue)


class MusicControlView(discord.ui.View):
    """Modern Music Control Interface"""

    def __init__(self, music_cog, ctx):
        super().__init__(timeout=600)  # 10 minutes timeout
        self.music_cog = music_cog
        self.ctx = ctx

    # Top Row - Main Controls
    @discord.ui.button(emoji='⏮️', style=discord.ButtonStyle.secondary, row=0)
    async def previous_button(self, interaction: discord.Interaction,
                              button: discord.ui.Button):
        """Previous track (restart current)"""
        if not self.ctx.voice_client:
            await interaction.response.defer()
            return

        if self.ctx.voice_client.is_playing(
        ) or self.ctx.voice_client.is_paused():
            self.ctx.voice_client.stop()  # This will restart current song
            await interaction.response.defer()
        else:
            await interaction.response.defer()

    @discord.ui.button(emoji='⏸️', style=discord.ButtonStyle.primary, row=0)
    async def pause_button(self, interaction: discord.Interaction,
                           button: discord.ui.Button):
        """Pause button"""
        if not self.ctx.voice_client:
            await interaction.response.defer()
            return

        if self.ctx.voice_client.is_playing():
            self.ctx.voice_client.pause()
            await interaction.response.defer()
        else:
            await interaction.response.defer()

    @discord.ui.button(emoji='▶️', style=discord.ButtonStyle.success, row=0)
    async def play_button(self, interaction: discord.Interaction,
                          button: discord.ui.Button):
        """Play/Resume button"""
        if not self.ctx.voice_client:
            await interaction.response.defer()
            return

        if self.ctx.voice_client.is_paused():
            self.ctx.voice_client.resume()
            await interaction.response.defer()
        else:
            await interaction.response.defer()

    @discord.ui.button(emoji='⏭️', style=discord.ButtonStyle.secondary, row=0)
    async def skip_button(self, interaction: discord.Interaction,
                          button: discord.ui.Button):
        """Skip to next track"""
        if not self.ctx.voice_client or not self.ctx.voice_client.is_playing():
            await interaction.response.defer()
            return

        self.ctx.voice_client.stop()  # This will trigger play_next
        await interaction.response.defer()

    @discord.ui.button(emoji='⏹️', style=discord.ButtonStyle.danger, row=0)
    async def stop_button(self, interaction: discord.Interaction,
                          button: discord.ui.Button):
        """Stop and clear queue"""
        if not self.ctx.voice_client:
            await interaction.response.defer()
            return

        # Stop playback and clear queue
        self.ctx.voice_client.stop()
        queue = self.music_cog.get_queue(self.ctx.guild.id)
        queue.clear()

        await interaction.response.defer()

    # Bottom Row - Advanced Controls
    @discord.ui.button(emoji='🔀', style=discord.ButtonStyle.secondary, row=1)
    async def shuffle_button(self, interaction: discord.Interaction,
                             button: discord.ui.Button):
        """Toggle shuffle mode"""
        queue = self.music_cog.get_queue(self.ctx.guild.id)
        queue.shuffle = not queue.shuffle

        await interaction.response.defer()

    @discord.ui.button(emoji='🔁', style=discord.ButtonStyle.secondary, row=1)
    async def loop_button(self, interaction: discord.Interaction,
                          button: discord.ui.Button):
        """Toggle loop mode"""
        queue = self.music_cog.get_queue(self.ctx.guild.id)
        queue.loop = not getattr(queue, 'loop', False)

        await interaction.response.defer()

    @discord.ui.button(emoji='📋', style=discord.ButtonStyle.secondary, row=1)
    async def queue_button(self, interaction: discord.Interaction,
                           button: discord.ui.Button):
        """Show current queue"""
        queue = self.music_cog.get_queue(self.ctx.guild.id)
        current_song = queue.current
        queue_list = queue.get_queue_list()

        embed = EmbedBuilder.create_queue_embed(queue_list, current_song)
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @discord.ui.button(emoji='🔊', style=discord.ButtonStyle.success, row=1)
    async def volume_max_button(self, interaction: discord.Interaction,
                                button: discord.ui.Button):
        """Set volume to maximum"""
        if not self.ctx.voice_client:
            await interaction.response.defer()
            return

        # Set volume to maximum for PCMVolumeTransformer sources
        source = self.ctx.voice_client.source
        if hasattr(source, 'volume'):
            source.volume = 1.0  # Maximum volume
            await interaction.response.defer()
        else:
            await interaction.response.defer()

    @discord.ui.button(emoji='🔇', style=discord.ButtonStyle.danger, row=1)
    async def volume_mute_button(self, interaction: discord.Interaction,
                                 button: discord.ui.Button):
        """Mute volume completely"""
        if not self.ctx.voice_client:
            await interaction.response.defer()
            return

        # Mute volume for PCMVolumeTransformer sources
        source = self.ctx.voice_client.source
        if hasattr(source, 'volume'):
            source.volume = 0.0  # Mute
            await interaction.response.defer()
        else:
            # Stop audio completely as fallback
            self.ctx.voice_client.pause()
            await interaction.response.defer()

    async def on_timeout(self):
        """Called when view times out"""
        try:
            for item in self.children:
                if hasattr(item, 'disabled'):
                    item.disabled = True
        except Exception:
            pass


class MusicCog(commands.Cog):
    """Music commands cog"""

    def __init__(self, bot):
        self.bot = bot
        self.queues = {}  # Guild-specific queues
        self.current_players = {}  # Guild-specific current players

    def get_queue(self, guild_id):
        """Get or create queue for guild"""
        if guild_id not in self.queues:
            self.queues[guild_id] = MusicQueue()
        return self.queues[guild_id]

    async def play_next(self, ctx):
        """Play next song in queue"""
        queue = self.get_queue(ctx.guild.id)
        voice_client = ctx.voice_client

        if not voice_client:
            print("No voice client found")
            return

        next_song = queue.next()
        if next_song:
            try:
                print(f"Trying to play: {next_song['title']}")
                print(f"URL: {next_song['data'].get('url', 'No URL')}")

                # Create audio source with simpler options
                try:
                    # Use FFmpegOpusAudio instead of PCMAudio to avoid opus loading issues
                    source = discord.FFmpegOpusAudio(
                        next_song['data']['url'],
                        before_options=
                        '-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5'
                    )

                    queue.current = next_song
                    self.current_players[ctx.guild.id] = source

                    print("Audio source created successfully")
                except Exception as source_error:
                    print(f"Failed to create audio source: {source_error}")
                    print("Trying fallback PCM audio...")
                    try:
                        # Fallback to PCM if Opus fails
                        source = discord.PCMVolumeTransformer(
                            discord.FFmpegPCMAudio(
                                next_song['data']['url'],
                                before_options=
                                '-reconnect 1 -reconnect_streamed 1',
                                options='-vn -ar 48000 -ac 2'),
                            volume=0.5)
                        queue.current = next_song
                        self.current_players[ctx.guild.id] = source
                        print("Fallback audio source created successfully")
                    except Exception as fallback_error:
                        print(f"Both audio sources failed: {fallback_error}")
                        raise fallback_error

                # Play the song
                def after_playing(error):
                    if error:
                        print(f'FFmpeg error: {error}')
                    else:
                        print('Song finished playing')
                        # Play next song
                        coro = self.play_next(ctx)
                        fut = asyncio.run_coroutine_threadsafe(
                            coro, self.bot.loop)
                        try:
                            fut.result()
                        except Exception as e:
                            print(f'Error in after_playing: {e}')

                voice_client.play(source, after=after_playing)
                print("Started playing audio")

                # Send now playing message with quick control buttons
                try:
                    embed = EmbedBuilder.create_success_embed(
                        "🎵 Now Playing", f"**{next_song['title']}**\n"
                        f"Duration: {TimeFormatter.format_duration(next_song.get('duration'))}\n"
                        f"Requested by: {next_song['requester']}")

                    if next_song.get('thumbnail'):
                        embed.set_thumbnail(url=next_song['thumbnail'])

                    # Create quick control view for current song
                    class NowPlayingView(discord.ui.View):

                        def __init__(self, music_cog, ctx):
                            super().__init__(timeout=120)  # 2 minutes timeout
                            self.music_cog = music_cog
                            self.ctx = ctx

                        @discord.ui.button(label='⏯️',
                                           style=discord.ButtonStyle.primary,
                                           row=0)
                        async def quick_pause(self,
                                              interaction: discord.Interaction,
                                              button: discord.ui.Button):
                            if self.ctx.voice_client and self.ctx.voice_client.is_playing(
                            ):
                                self.ctx.voice_client.pause()
                                await interaction.response.defer()
                            elif self.ctx.voice_client and self.ctx.voice_client.is_paused(
                            ):
                                self.ctx.voice_client.resume()
                                await interaction.response.defer()
                            else:
                                await interaction.response.defer()

                        @discord.ui.button(label='⏭️',
                                           style=discord.ButtonStyle.secondary,
                                           row=0)
                        async def quick_skip(self,
                                             interaction: discord.Interaction,
                                             button: discord.ui.Button):
                            if self.ctx.voice_client and self.ctx.voice_client.is_playing(
                            ):
                                self.ctx.voice_client.stop()
                                await interaction.response.defer()
                            else:
                                await interaction.response.defer()

                        @discord.ui.button(label='📋',
                                           style=discord.ButtonStyle.secondary,
                                           row=0)
                        async def quick_queue(self,
                                              interaction: discord.Interaction,
                                              button: discord.ui.Button):
                            queue = self.music_cog.get_queue(self.ctx.guild.id)
                            current_song = queue.current
                            queue_list = queue.get_queue_list()
                            embed = EmbedBuilder.create_queue_embed(
                                queue_list, current_song)
                            await interaction.response.send_message(
                                embed=embed, ephemeral=True)

                    # Add control description to embed
                    embed.description += "\n\n🎮 **Müzik Kontrolleri**\n"
                    embed.description += "⏮️ Baştan • ⏸️ Duraklat • ▶️ Devam • ⏭️ Geç • ⏹️ Durdur\n"
                    embed.description += "🔀 Karışık • 🔁 Tekrar • 📋 Sıra • 🔊 Ses aç • 🔇 Ses kapat"

                    # Use full control view instead of mini view
                    control_view = MusicControlView(self, ctx)
                    await ctx.send(embed=embed, view=control_view)
                except Exception as msg_error:
                    print(f"Could not send now playing message: {msg_error}")

            except Exception as e:
                print(f"Error playing next song: {type(e).__name__}: {str(e)}")
                try:
                    await ctx.send(f"❌ Error playing song: {str(e)}")
                except:
                    print("Could not send error message to Discord")
                # Try next song after a delay
                await asyncio.sleep(1)
                await self.play_next(ctx)
        else:
            # Queue is empty
            print("Queue is empty")
            queue.current = None
            if ctx.guild.id in self.current_players:
                del self.current_players[ctx.guild.id]

    @commands.command(name='join', aliases=['connect'])
    async def join(self, ctx):
        """Join the user's voice channel"""
        if not ctx.author.voice:
            await ctx.send(BotConfig.ERROR_MESSAGES['not_in_voice'])
            return

        channel = ctx.author.voice.channel

        if ctx.voice_client:
            if ctx.voice_client.channel == channel:
                await ctx.send(f"🎵 Already connected to **{channel.name}**")
                return
            else:
                await ctx.voice_client.move_to(channel)
        else:
            try:
                await channel.connect()
            except discord.ClientException:
                await ctx.send(BotConfig.ERROR_MESSAGES['no_permission'])
                return

        embed = EmbedBuilder.create_success_embed(
            "🎵 Connected", f"Joined voice channel: **{channel.name}**")
        await ctx.send(embed=embed)

    @commands.command(name='leave', aliases=['disconnect'])
    async def leave(self, ctx):
        """Leave the voice channel"""
        if not ctx.voice_client:
            await ctx.send(BotConfig.ERROR_MESSAGES['bot_not_in_voice'])
            return

        # Clear queue
        queue = self.get_queue(ctx.guild.id)
        queue.clear()

        # Disconnect
        await ctx.voice_client.disconnect()

        # Clean up
        if ctx.guild.id in self.current_players:
            del self.current_players[ctx.guild.id]

        embed = EmbedBuilder.create_success_embed(
            "👋 Disconnected", "Left voice channel and cleared queue")
        await ctx.send(embed=embed)

    @commands.command(name='play', aliases=['p'])
    async def play(self, ctx, *, query):
        """Play a song from YouTube, YouTube Music, or add to queue"""
        # Join voice channel if not connected
        if not ctx.voice_client:
            await self.join(ctx)
            if not ctx.voice_client:
                return

        # Send loading message
        loading_msg = await ctx.send("🔍 Searching and processing...")

        try:
            # Handle different types of input
            if URLValidator.is_spotify_url(query):
                await loading_msg.edit(
                    content=
                    "🎵 Spotify linki algılandı! Şarkı bilgileri alınıyor...")

                try:
                    # Convert Spotify URL to search query
                    search_query = await self.convert_spotify_to_search(query)
                    if not search_query:
                        await loading_msg.edit(
                            content=
                            "❌ Spotify linkinden bilgi alınamadı! Lütfen şarkı adını manuel olarak yazın."
                        )
                        return

                    query = f"ytsearch:{search_query}"
                    await loading_msg.edit(
                        content=f"🔍 YouTube'da aranan: {search_query}")
                except Exception as spotify_error:
                    print(f"Spotify conversion error: {spotify_error}")
                    await loading_msg.edit(
                        content=
                        "❌ Spotify linkinde sorun oluştu! Lütfen şarkı adını manuel olarak yazın."
                    )
                    return

            elif URLValidator.is_url(query):
                # Direct URL (YouTube/YouTube Music)
                if not URLValidator.is_supported_platform(query):
                    await loading_msg.edit(
                        content=
                        "❌ Desteklenmeyen platform! Sadece YouTube ve YouTube Music linkleri destekleniyor.\n\n🔗 **Desteklenen linkler:**\n• youtube.com/watch?v=...\n• youtu.be/...\n• music.youtube.com/watch?v=...\n• YouTube playlist linkleri"
                    )
                    return
                # URL is valid, use it directly
                await loading_msg.edit(
                    content="🔗 YouTube linki algılandı! İşleniyor...")
            else:
                # Search query
                query = f"ytsearch:{query}"

            entries = await YTDLSource.from_url(query,
                                                loop=self.bot.loop,
                                                stream=True)

            if not entries:
                await loading_msg.edit(content="❌ No results found!")
                return

            queue = self.get_queue(ctx.guild.id)
            songs_added = 0

            # Process entries
            for entry in entries:
                if songs_added >= 10:  # Limit playlist additions
                    break

                if entry:
                    song_info = {
                        'title':
                        TextFormatter.clean_title(entry.get(
                            'title', 'Unknown')),
                        'duration':
                        entry.get('duration'),
                        'thumbnail':
                        entry.get('thumbnail'),
                        'requester':
                        ctx.author.display_name,
                        'data':
                        entry
                    }

                    try:
                        queue.add(song_info)
                        songs_added += 1
                    except ValueError:
                        await ctx.send(BotConfig.ERROR_MESSAGES['queue_full'])
                        break

            # Update loading message
            if songs_added == 1:
                await loading_msg.edit(
                    content=f"➕ Added to queue: **{songs_added} song**")
            else:
                await loading_msg.edit(
                    content=f"➕ Added to queue: **{songs_added} songs**")

            # Control buttons will be attached to now playing message

            # Start playing if not already playing
            if not ctx.voice_client.is_playing(
            ) and not ctx.voice_client.is_paused():
                await self.play_next(ctx)

        except Exception as e:
            print(f"Error in play command: {e}")
            await loading_msg.edit(
                content=
                f"❌ Müzik çalınırken hata oluştu! Tekrar deneyin.\n\nHata: {str(e)[:100]}"
            )

    @commands.command(name='pause')
    async def pause(self, ctx):
        """Pause the current song"""
        if not ctx.voice_client or not ctx.voice_client.is_playing():
            await ctx.send("❌ Nothing is currently playing!")
            return

        ctx.voice_client.pause()
        embed = EmbedBuilder.create_success_embed("⏸️ Paused",
                                                  "Playback has been paused")
        await ctx.send(embed=embed)

    @commands.command(name='resume')
    async def resume(self, ctx):
        """Resume the current song"""
        if not ctx.voice_client or not ctx.voice_client.is_paused():
            await ctx.send("❌ Nothing is currently paused!")
            return

        ctx.voice_client.resume()
        embed = EmbedBuilder.create_success_embed("▶️ Resumed",
                                                  "Playback has been resumed")
        await ctx.send(embed=embed)

    @commands.command(name='stop')
    async def stop(self, ctx):
        """Stop playback and clear queue"""
        if not ctx.voice_client:
            await ctx.send(BotConfig.ERROR_MESSAGES['bot_not_in_voice'])
            return

        # Stop playback
        ctx.voice_client.stop()

        # Clear queue
        queue = self.get_queue(ctx.guild.id)
        queue.clear()

        # Clean up
        if ctx.guild.id in self.current_players:
            del self.current_players[ctx.guild.id]

        embed = EmbedBuilder.create_success_embed(
            "⏹️ Stopped", "Playback stopped and queue cleared")
        await ctx.send(embed=embed)

    @commands.command(name='skip', aliases=['s'])
    async def skip(self, ctx):
        """Skip the current song"""
        if not ctx.voice_client or not ctx.voice_client.is_playing():
            await ctx.send("❌ Nothing is currently playing!")
            return

        ctx.voice_client.stop()  # This will trigger play_next
        embed = EmbedBuilder.create_success_embed("⏭️ Skipped",
                                                  "Skipped to the next song")
        await ctx.send(embed=embed)

    @commands.command(name='queue', aliases=['q'])
    async def queue_command(self, ctx):
        """Show the current queue"""
        queue = self.get_queue(ctx.guild.id)
        current_song = queue.current
        queue_list = queue.get_queue_list()

        embed = EmbedBuilder.create_queue_embed(queue_list, current_song)
        await ctx.send(embed=embed)

    @commands.command(name='clear')
    async def clear_queue(self, ctx):
        """Clear the queue"""
        queue = self.get_queue(ctx.guild.id)
        queue.clear()

        embed = EmbedBuilder.create_success_embed(
            "🗑️ Queue Cleared", "All songs have been removed from the queue")
        await ctx.send(embed=embed)

    @commands.command(name='shuffle')
    async def shuffle(self, ctx):
        """Toggle shuffle mode"""
        queue = self.get_queue(ctx.guild.id)
        queue.shuffle = not queue.shuffle

        status = "enabled" if queue.shuffle else "disabled"
        embed = EmbedBuilder.create_success_embed("🔀 Shuffle",
                                                  f"Shuffle mode {status}")
        await ctx.send(embed=embed)

    @commands.command(name='loop')
    async def loop(self, ctx):
        """Toggle loop mode for current song"""
        queue = self.get_queue(ctx.guild.id)
        queue.loop = not queue.loop

        status = "enabled" if queue.loop else "disabled"
        embed = EmbedBuilder.create_success_embed("🔁 Loop",
                                                  f"Loop mode {status}")
        await ctx.send(embed=embed)

    @commands.command(name='volume', aliases=['vol'])
    async def volume(self, ctx, volume: int = None):
        """Change the volume (0-100)"""
        if not ctx.voice_client:
            await ctx.send(BotConfig.ERROR_MESSAGES['bot_not_in_voice'])
            return

        if volume is None:
            # Show current volume
            if hasattr(ctx.voice_client.source, 'volume'):
                current_vol = ctx.voice_client.source.volume * 100
                await ctx.send(f"🔊 Current volume: **{int(current_vol)}%**")
            else:
                await ctx.send(f"🔊 Current volume: **50%**")
            return

        if volume < 0 or volume > 100:
            await ctx.send("❌ Volume must be between 0 and 100!")
            return

        if ctx.voice_client.source and hasattr(ctx.voice_client.source,
                                               'volume'):
            ctx.voice_client.source.volume = volume / 100

        embed = EmbedBuilder.create_success_embed(
            "🔊 Volume Changed", f"Volume set to **{volume}%**")
        await ctx.send(embed=embed)

    @commands.command(name='nowplaying', aliases=['np'])
    async def now_playing(self, ctx):
        """Show the currently playing song"""
        if not ctx.voice_client or not ctx.voice_client.is_playing():
            await ctx.send("❌ Nothing is currently playing!")
            return

        queue = self.get_queue(ctx.guild.id)
        current_song = queue.current

        if not current_song:
            await ctx.send("❌ No song information available!")
            return

        embed = EmbedBuilder.create_success_embed(
            "🎵 Now Playing", f"**{current_song['title']}**\n"
            f"Duration: {TimeFormatter.format_duration(current_song.get('duration'))}\n"
            f"Requested by: {current_song['requester']}")

        if current_song.get('thumbnail'):
            embed.set_thumbnail(url=current_song['thumbnail'])

        await ctx.send(embed=embed)

    @commands.command(name='help', aliases=['h'])
    async def help_command(self, ctx):
        """Show help message"""
        embed = discord.Embed(title="🎵 Discord Music Bot - Commands",
                              description="Here are all available commands:",
                              color=discord.Color.blue())

        commands_info = [
            ("**Music Playback**", ""),
            (f"`{BotConfig.COMMAND_PREFIX}play <song/url>`",
             "Play song/YouTube link or add to queue"),
            (f"`{BotConfig.COMMAND_PREFIX}pause`", "Pause the current song"),
            (f"`{BotConfig.COMMAND_PREFIX}resume`", "Resume playback"),
            (f"`{BotConfig.COMMAND_PREFIX}stop`",
             "Stop playback and clear queue"),
            (f"`{BotConfig.COMMAND_PREFIX}skip`", "Skip the current song"),
            ("", ""),
            ("**Queue Management**", ""),
            (f"`{BotConfig.COMMAND_PREFIX}queue`", "Show the current queue"),
            (f"`{BotConfig.COMMAND_PREFIX}clear`", "Clear the queue"),
            (f"`{BotConfig.COMMAND_PREFIX}shuffle`", "Toggle shuffle mode"),
            (f"`{BotConfig.COMMAND_PREFIX}loop`", "Toggle loop mode"),
            ("", ""),
            ("**Voice Channel**", ""),
            (f"`{BotConfig.COMMAND_PREFIX}join`", "Join your voice channel"),
            (f"`{BotConfig.COMMAND_PREFIX}leave`", "Leave the voice channel"),
            ("", ""),
            ("**Other**", ""),
            (f"`{BotConfig.COMMAND_PREFIX}volume <0-100>`", "Change volume"),
            (f"`{BotConfig.COMMAND_PREFIX}nowplaying`", "Show current song"),
            (f"`{BotConfig.COMMAND_PREFIX}help`", "Show this help message"),
        ]

        help_text = "\n".join([f"{cmd} {desc}" for cmd, desc in commands_info])
        embed.description = help_text

        embed.add_field(
            name="📚 Supported Platforms",
            value=
            "• YouTube (links + search)\n• YouTube Music (links + search)\n• YouTube Playlists\n• Spotify (tracks, playlists, albums)\n• Song search by name",
            inline=True)

        embed.add_field(
            name="🎮 Interactive Controls",
            value=
            "• Play/pause/skip buttons\n• Queue management buttons\n• Shuffle and volume controls\n• Quick controls on now playing",
            inline=True),

        embed.add_field(
            name="ℹ️ Notes",
            value=
            "• Bot auto-disconnects after 5min of inactivity\n• Queue limit: 100 songs\n• Full YouTube link support",
            inline=True)

        embed.set_footer(
            text="Discord Music Bot | Use commands in a text channel")
        await ctx.send(embed=embed)

    async def convert_spotify_to_search(self, spotify_url):
        """Convert Spotify URL to YouTube search query"""
        try:
            import spotipy
            from spotipy.oauth2 import SpotifyClientCredentials

            # Check if Spotify credentials are configured
            if not SpotifyConfig.is_configured():
                print("Spotify credentials not configured")
                raise Exception("Spotify API credentials not configured")

            # Extract track ID from URL
            track_id = URLValidator.extract_spotify_id(spotify_url)
            if not track_id:
                print(f"Could not extract ID from Spotify URL: {spotify_url}")
                raise Exception("Could not extract track ID from Spotify URL")

            # Setup Spotify client with cache disabled
            client_credentials_manager = SpotifyClientCredentials(
                client_id=SpotifyConfig.CLIENT_ID,
                client_secret=SpotifyConfig.CLIENT_SECRET,
                cache_handler=None  # Disable cache to avoid file write issues
            )
            sp = spotipy.Spotify(
                client_credentials_manager=client_credentials_manager)

            # Check if it's a track, playlist, or album
            if 'track/' in spotify_url:
                # Get track information
                track = sp.track(track_id)
                if track and 'name' in track and 'artists' in track:
                    title = track['name']
                    artists = ', '.join([
                        artist['name'] for artist in track['artists']
                        if artist and 'name' in artist
                    ])
                    return f"{title} {artists}"
                else:
                    raise Exception("Invalid track data from Spotify API")

            elif 'playlist/' in spotify_url:
                # For playlists, get first track for now
                playlist = sp.playlist(track_id)
                if playlist and 'tracks' in playlist:
                    tracks = playlist['tracks']['items']

                    if tracks and len(tracks) > 0:
                        track_item = tracks[0]
                        if track_item and 'track' in track_item:
                            track = track_item['track']
                            if track and 'name' in track and 'artists' in track:
                                title = track['name']
                                artists = ', '.join([
                                    artist['name']
                                    for artist in track['artists']
                                    if artist and 'name' in artist
                                ])
                                return f"{title} {artists}"
                    raise Exception("No tracks found in playlist")
                else:
                    raise Exception("Invalid playlist data from Spotify API")

            elif 'album/' in spotify_url:
                # For albums, get first track
                album = sp.album(track_id)
                if album and 'tracks' in album:
                    tracks = album['tracks']['items']

                    if tracks and len(tracks) > 0:
                        track = tracks[0]
                        if track and 'name' in track and 'artists' in track:
                            title = track['name']
                            artists = ', '.join([
                                artist['name'] for artist in track['artists']
                                if artist and 'name' in artist
                            ])
                            return f"{title} {artists}"
                    raise Exception("No tracks found in album")
                else:
                    raise Exception("Invalid album data from Spotify API")
            else:
                raise Exception("Unsupported Spotify URL type")

        except Exception as e:
            print(f"Spotify API error: {e}")
            raise e
