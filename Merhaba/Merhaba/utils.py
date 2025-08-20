"""
Discord Music Bot - Utility Functions
Helper functions for URL validation, formatting, etc.
"""

import re
import discord
from urllib.parse import urlparse
from config import BotConfig

class URLValidator:
    """URL validation utilities"""
    
    @staticmethod
    def is_url(text):
        """Check if text is a valid URL"""
        try:
            result = urlparse(text)
            return all([result.scheme, result.netloc])
        except:
            return False
    
    @staticmethod
    def is_supported_platform(url):
        """Check if URL is from a supported platform"""
        for platform in BotConfig.SUPPORTED_PLATFORMS:
            if platform in url.lower():
                return True
        return False
    
    @staticmethod
    def is_youtube_url(url):
        """Check if URL is from YouTube"""
        youtube_patterns = [
            r'youtube\.com',
            r'youtu\.be',
            r'music\.youtube\.com'
        ]
        return any(re.search(pattern, url.lower()) for pattern in youtube_patterns)
    
    @staticmethod
    def is_spotify_url(url):
        """Check if URL is from Spotify"""
        spotify_patterns = [
            r'spotify\.com',
            r'open\.spotify\.com'
        ]
        return any(re.search(pattern, url.lower()) for pattern in spotify_patterns)
    
    @staticmethod
    def extract_spotify_id(url):
        """Extract Spotify track/playlist ID from URL"""
        patterns = [
            r'spotify\.com/(?:intl-[a-z]+/)?track/([a-zA-Z0-9]+)',
            r'spotify\.com/(?:intl-[a-z]+/)?playlist/([a-zA-Z0-9]+)',
            r'spotify\.com/(?:intl-[a-z]+/)?album/([a-zA-Z0-9]+)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        return None

class EmbedBuilder:
    """Discord embed utilities"""
    
    @staticmethod
    def create_info_embed(title, description, color=discord.Color.blue()):
        """Create an info embed"""
        embed = discord.Embed(
            title=title,
            description=description,
            color=color
        )
        embed.set_footer(text="Discord Music Bot")
        return embed
    
    @staticmethod
    def create_error_embed(title, description):
        """Create an error embed"""
        return EmbedBuilder.create_info_embed(
            title=title,
            description=description,
            color=discord.Color.red()
        )
    
    @staticmethod
    def create_success_embed(title, description):
        """Create a success embed"""
        return EmbedBuilder.create_info_embed(
            title=title,
            description=description,
            color=discord.Color.green()
        )
    
    @staticmethod
    def create_queue_embed(queue, current_song=None):
        """Create a queue display embed"""
        embed = discord.Embed(
            title="🎵 Music Queue",
            color=discord.Color.blue()
        )
        
        if current_song:
            embed.add_field(
                name="🎵 Now Playing",
                value=f"**{current_song['title']}**\nRequested by: {current_song['requester']}",
                inline=False
            )
        
        if queue:
            queue_text = ""
            for i, song in enumerate(queue[:10], 1):  # Show first 10 songs
                queue_text += f"`{i}.` **{song['title']}** - {song['requester']}\n"
            
            if len(queue) > 10:
                queue_text += f"\n... and {len(queue) - 10} more songs"
            
            embed.add_field(
                name="📋 Up Next",
                value=queue_text,
                inline=False
            )
        else:
            embed.add_field(
                name="📋 Up Next",
                value="*Queue is empty*",
                inline=False
            )
        
        embed.set_footer(text=f"Total songs in queue: {len(queue)}")
        return embed

class TimeFormatter:
    """Time formatting utilities"""
    
    @staticmethod
    def format_duration(seconds):
        """Format duration in seconds to MM:SS or HH:MM:SS"""
        if seconds is None:
            return "Unknown"
        
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        seconds = int(seconds % 60)
        
        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
        else:
            return f"{minutes:02d}:{seconds:02d}"

class TextFormatter:
    """Text formatting utilities"""
    
    @staticmethod
    def truncate_text(text, max_length=100):
        """Truncate text to specified length"""
        if len(text) <= max_length:
            return text
        return text[:max_length - 3] + "..."
    
    @staticmethod
    def clean_title(title):
        """Clean song title for display"""
        # Remove common YouTube suffixes
        patterns = [
            r'\s*\[.*?\]\s*',
            r'\s*\(.*?\)\s*',
            r'\s*-\s*YouTube\s*',
            r'\s*\|\s*.*$'
        ]
        
        cleaned = title
        for pattern in patterns:
            cleaned = re.sub(pattern, '', cleaned, flags=re.IGNORECASE)
        
        return cleaned.strip()
