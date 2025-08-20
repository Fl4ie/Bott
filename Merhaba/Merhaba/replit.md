# Discord Music Bot

## Overview

A Discord music bot that provides audio playback functionality in voice channels with support for multiple platforms including YouTube, YouTube Music, and Spotify. The bot features queue management, volume control, and various music commands through a clean command-based interface.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Bot Framework
- **Discord.py Library**: Uses the discord.py library with commands extension for Discord API interaction
- **Command-Based Architecture**: Implements a cog-based system where music functionality is separated into a dedicated MusicCog class
- **Async/Await Pattern**: Built entirely on asynchronous programming for non-blocking operations

### Audio Processing Pipeline
- **YouTube-DL Integration**: Uses yt-dlp (YouTube-DL fork) for extracting audio streams from supported platforms
- **FFmpeg Audio Transformation**: Leverages FFmpeg for audio processing and format conversion
- **PCM Volume Transformer**: Implements Discord's PCMVolumeTransformer for real-time volume control
- **Stream vs Download**: Supports both streaming and downloading modes for audio playback

### Configuration Management
- **Centralized Config**: All bot settings, YTDL options, and FFmpeg parameters are centralized in a BotConfig class
- **Environment-Based Authentication**: Bot token management through environment variables for security
- **Platform Support**: Configurable list of supported platforms for URL validation

### Music Queue System
- **Deque-Based Queue**: Uses collections.deque for efficient queue operations (add/remove from both ends)
- **Queue Size Limits**: Implements maximum queue size constraints to prevent memory issues
- **State Management**: Tracks playback state, current song, and queue position

### URL Processing and Validation
- **Multi-Platform Support**: Handles URLs from YouTube, YouTube Music, and Spotify
- **URL Validation**: Comprehensive URL validation and platform detection
- **Playlist Processing**: Supports both single tracks and playlist extraction

### Utility Layer
- **Modular Utilities**: Separated utility functions for URL validation, embed building, and text formatting
- **Error Handling**: Structured error handling throughout the application
- **User Feedback**: Rich embed messages for user interaction and status updates

## External Dependencies

### Core Libraries
- **discord.py**: Discord API wrapper for bot functionality
- **yt-dlp**: YouTube-DL fork for media extraction from various platforms
- **asyncio**: Python's asynchronous I/O framework

### Audio Processing
- **FFmpeg**: External binary required for audio processing and format conversion
- **opus**: Audio codec library (typically bundled with discord.py)

### Platform Integrations
- **YouTube API**: Indirect integration through yt-dlp for YouTube content
- **Spotify API**: Configured for Spotify URL processing (SpotifyConfig referenced but not shown)
- **YouTube Music**: Supported through yt-dlp's extraction capabilities

### System Requirements
- **Python 3.8+**: Minimum Python version for discord.py compatibility
- **FFmpeg Binary**: System-level installation required for audio processing
- **Discord Bot Token**: Authentication credential from Discord Developer Portal

### Optional Services
- **Voice Channel Connectivity**: Requires bot to have voice permissions in Discord servers
- **Internet Connectivity**: Required for streaming audio content from external platforms