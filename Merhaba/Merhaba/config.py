"""
Discord Music Bot - Configuration
Contains bot settings and constants
"""

import os

class BotConfig:
    """Bot configuration class"""
    
    # Command prefix
    COMMAND_PREFIX = "!"
    
    # Bot settings
    MAX_QUEUE_SIZE = 100
    DEFAULT_VOLUME = 0.5
    DISCONNECT_TIMEOUT = 300  # 5 minutes
    
    # YouTube-dl options
    YTDL_OPTIONS = {
        'format': 'bestaudio/best',
        'extractaudio': True,
        'audioformat': 'mp3',
        'outtmpl': '%(extractor)s-%(id)s-%(title)s.%(ext)s',
        'restrictfilenames': True,
        'noplaylist': False,
        'nocheckcertificate': True,
        'ignoreerrors': False,
        'logtostderr': False,
        'quiet': True,
        'no_warnings': True,
        'default_search': 'auto',
        'source_address': '0.0.0.0',
        'extract_flat': False,
        'writethumbnail': False,
        'writeinfojson': False,
    }
    
    # FFmpeg options
    FFMPEG_OPTIONS = {
        'before_options': '-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5',
        'options': '-vn'
    }
    
    # Supported platforms
    SUPPORTED_PLATFORMS = [
        'youtube.com',
        'youtu.be',
        'music.youtube.com',
        'spotify.com',
        'open.spotify.com'
    ]
    
    # Error messages
    ERROR_MESSAGES = {
        'not_in_voice': "❌ You need to be in a voice channel to use this command!",
        'bot_not_in_voice': "❌ I'm not connected to a voice channel!",
        'no_permission': "❌ I don't have permission to join that voice channel!",
        'queue_empty': "❌ The queue is empty!",
        'invalid_url': "❌ Invalid URL or unsupported platform!",
        'download_error': "❌ Failed to download audio from the provided URL!",
        'playback_error': "❌ An error occurred during playback!",
        'queue_full': f"❌ Queue is full! Maximum {MAX_QUEUE_SIZE} songs allowed.",
    }
    
    # Success messages
    SUCCESS_MESSAGES = {
        'joined': "🎵 Joined voice channel: **{channel}**",
        'left': "👋 Left voice channel",
        'paused': "⏸️ Playback paused",
        'resumed': "▶️ Playback resumed",
        'stopped': "⏹️ Playback stopped and queue cleared",
        'skipped': "⏭️ Skipped current song",
        'added_to_queue': "➕ Added to queue: **{title}**",
        'now_playing': "🎵 Now playing: **{title}**"
    }

class SpotifyConfig:
    """Spotify API configuration"""
    
    CLIENT_ID = os.getenv('SPOTIFY_CLIENT_ID')
    CLIENT_SECRET = os.getenv('SPOTIFY_CLIENT_SECRET')
    
    @classmethod
    def is_configured(cls):
        """Check if Spotify credentials are configured"""
        return cls.CLIENT_ID and cls.CLIENT_SECRET
