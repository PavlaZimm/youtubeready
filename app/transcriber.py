"""
Transcription service - handles YouTube video transcription.
Tries YouTube captions first, falls back to Whisper for audio transcription.
"""

import os
import re
import tempfile
from pathlib import Path
from typing import Optional
from dataclasses import dataclass

import yt_dlp
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    TranscriptsDisabled,
    NoTranscriptFound,
    VideoUnavailable,
)


@dataclass
class TranscriptionResult:
    """Result of a transcription attempt."""
    success: bool
    text: str
    method: str  # 'youtube_captions' or 'whisper'
    language: Optional[str] = None
    error: Optional[str] = None


def extract_video_id(url: str) -> Optional[str]:
    """Extract YouTube video ID from various URL formats."""
    patterns = [
        r'(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/)([a-zA-Z0-9_-]{11})',
        r'^([a-zA-Z0-9_-]{11})$',  # Direct video ID
    ]

    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return None


def get_video_info(url: str) -> dict:
    """Get video metadata using yt-dlp."""
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'extract_flat': False,
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)
        return {
            'title': info.get('title', 'Unknown'),
            'duration': info.get('duration', 0),
            'channel': info.get('channel', 'Unknown'),
            'thumbnail': info.get('thumbnail', ''),
        }


def try_youtube_captions(video_id: str, preferred_languages: list = None) -> TranscriptionResult:
    """
    Try to get existing YouTube captions/subtitles.
    This is faster than Whisper transcription.
    """
    if preferred_languages is None:
        preferred_languages = ['cs', 'en', 'sk']  # Czech, English, Slovak

    try:
        transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)

        # Try to find manually created transcript first
        transcript = None
        language = None

        # First try manually created transcripts
        try:
            for lang in preferred_languages:
                try:
                    transcript = transcript_list.find_manually_created_transcript([lang])
                    language = lang
                    break
                except NoTranscriptFound:
                    continue
        except Exception:
            pass

        # If no manual transcript, try auto-generated
        if transcript is None:
            try:
                for lang in preferred_languages:
                    try:
                        transcript = transcript_list.find_generated_transcript([lang])
                        language = lang
                        break
                    except NoTranscriptFound:
                        continue
            except Exception:
                pass

        # If still no transcript, get any available
        if transcript is None:
            try:
                transcript = transcript_list.find_transcript(preferred_languages)
                language = transcript.language_code
            except NoTranscriptFound:
                # Get first available transcript
                for t in transcript_list:
                    transcript = t
                    language = t.language_code
                    break

        if transcript is None:
            return TranscriptionResult(
                success=False,
                text='',
                method='youtube_captions',
                error='No captions available'
            )

        # Fetch the transcript
        captions = transcript.fetch()

        # Combine all caption segments into text
        full_text = ' '.join([entry['text'] for entry in captions])

        # Clean up the text
        full_text = re.sub(r'\s+', ' ', full_text).strip()

        return TranscriptionResult(
            success=True,
            text=full_text,
            method='youtube_captions',
            language=language
        )

    except TranscriptsDisabled:
        return TranscriptionResult(
            success=False,
            text='',
            method='youtube_captions',
            error='Transcripts are disabled for this video'
        )
    except VideoUnavailable:
        return TranscriptionResult(
            success=False,
            text='',
            method='youtube_captions',
            error='Video is unavailable'
        )
    except Exception as e:
        return TranscriptionResult(
            success=False,
            text='',
            method='youtube_captions',
            error=str(e)
        )


def download_audio(url: str, output_dir: str) -> str:
    """Download audio from YouTube video."""
    output_template = os.path.join(output_dir, '%(id)s.%(ext)s')

    ydl_opts = {
        'format': 'bestaudio/best',
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192',
        }],
        'outtmpl': output_template,
        'quiet': True,
        'no_warnings': True,
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        video_id = info['id']
        audio_path = os.path.join(output_dir, f"{video_id}.mp3")
        return audio_path


def transcribe_with_whisper(audio_path: str, language: str = None) -> TranscriptionResult:
    """Transcribe audio file using OpenAI Whisper."""
    try:
        import whisper

        # Load the model (using 'base' for balance of speed/accuracy)
        # Options: tiny, base, small, medium, large
        model = whisper.load_model("base")

        # Transcribe
        result = model.transcribe(
            audio_path,
            language=language,  # None for auto-detection
            verbose=False
        )

        return TranscriptionResult(
            success=True,
            text=result['text'].strip(),
            method='whisper',
            language=result.get('language', 'unknown')
        )

    except Exception as e:
        return TranscriptionResult(
            success=False,
            text='',
            method='whisper',
            error=str(e)
        )


def transcribe_youtube_video(url: str, use_whisper_fallback: bool = True) -> TranscriptionResult:
    """
    Main function to transcribe a YouTube video.

    1. First tries to get existing YouTube captions (fast)
    2. If no captions available and use_whisper_fallback=True,
       downloads audio and uses Whisper (slower but reliable)
    """
    video_id = extract_video_id(url)
    if not video_id:
        return TranscriptionResult(
            success=False,
            text='',
            method='none',
            error='Invalid YouTube URL'
        )

    # Try YouTube captions first
    result = try_youtube_captions(video_id)
    if result.success:
        return result

    # If no captions and Whisper fallback is enabled
    if use_whisper_fallback:
        with tempfile.TemporaryDirectory() as temp_dir:
            try:
                # Download audio
                audio_path = download_audio(url, temp_dir)

                # Transcribe with Whisper
                result = transcribe_with_whisper(audio_path)
                return result

            except Exception as e:
                return TranscriptionResult(
                    success=False,
                    text='',
                    method='whisper',
                    error=f'Failed to download/transcribe: {str(e)}'
                )

    return result
