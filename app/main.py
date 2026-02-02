"""
YouTube Transcription API - FastAPI application.
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel, HttpUrl
from typing import Optional
import uuid
import asyncio
from concurrent.futures import ThreadPoolExecutor

from .transcriber import (
    transcribe_youtube_video,
    get_video_info,
    extract_video_id,
    TranscriptionResult,
)

app = FastAPI(
    title="YouTube Transcription API",
    description="Transcribe YouTube videos using captions or Whisper AI",
    version="1.0.0"
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Thread pool for CPU-intensive tasks
executor = ThreadPoolExecutor(max_workers=2)

# In-memory storage for transcription jobs (in production, use Redis/database)
jobs: dict = {}


class TranscribeRequest(BaseModel):
    """Request model for transcription."""
    url: str
    use_whisper: bool = True  # Use Whisper as fallback


class TranscribeResponse(BaseModel):
    """Response model for transcription."""
    success: bool
    text: str
    method: str
    language: Optional[str] = None
    error: Optional[str] = None
    video_info: Optional[dict] = None


class JobStatus(BaseModel):
    """Status of a transcription job."""
    job_id: str
    status: str  # 'pending', 'processing', 'completed', 'failed'
    result: Optional[TranscribeResponse] = None


@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve the main HTML page."""
    return FileResponse("static/index.html")


@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "youtube-transcription"}


@app.post("/api/video-info")
async def get_video_information(request: TranscribeRequest):
    """Get video metadata without transcribing."""
    try:
        video_id = extract_video_id(request.url)
        if not video_id:
            raise HTTPException(status_code=400, detail="Invalid YouTube URL")

        loop = asyncio.get_event_loop()
        info = await loop.run_in_executor(executor, get_video_info, request.url)
        return {"success": True, "info": info}

    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/transcribe", response_model=TranscribeResponse)
async def transcribe_video(request: TranscribeRequest):
    """
    Transcribe a YouTube video synchronously.
    For long videos, consider using the async job endpoint instead.
    """
    try:
        video_id = extract_video_id(request.url)
        if not video_id:
            raise HTTPException(status_code=400, detail="Invalid YouTube URL")

        # Get video info
        loop = asyncio.get_event_loop()
        video_info = await loop.run_in_executor(executor, get_video_info, request.url)

        # Perform transcription in thread pool
        result: TranscriptionResult = await loop.run_in_executor(
            executor,
            transcribe_youtube_video,
            request.url,
            request.use_whisper
        )

        return TranscribeResponse(
            success=result.success,
            text=result.text,
            method=result.method,
            language=result.language,
            error=result.error,
            video_info=video_info
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/transcribe/async")
async def transcribe_video_async(request: TranscribeRequest, background_tasks: BackgroundTasks):
    """
    Start an async transcription job.
    Returns a job_id that can be used to check status.
    """
    video_id = extract_video_id(request.url)
    if not video_id:
        raise HTTPException(status_code=400, detail="Invalid YouTube URL")

    job_id = str(uuid.uuid4())
    jobs[job_id] = {"status": "pending", "result": None}

    background_tasks.add_task(process_transcription, job_id, request.url, request.use_whisper)

    return {"job_id": job_id, "status": "pending"}


@app.get("/api/transcribe/status/{job_id}", response_model=JobStatus)
async def get_job_status(job_id: str):
    """Check the status of a transcription job."""
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")

    job = jobs[job_id]
    return JobStatus(
        job_id=job_id,
        status=job["status"],
        result=job.get("result")
    )


async def process_transcription(job_id: str, url: str, use_whisper: bool):
    """Background task to process transcription."""
    jobs[job_id]["status"] = "processing"

    try:
        loop = asyncio.get_event_loop()

        # Get video info
        video_info = await loop.run_in_executor(executor, get_video_info, url)

        # Transcribe
        result = await loop.run_in_executor(
            executor,
            transcribe_youtube_video,
            url,
            use_whisper
        )

        jobs[job_id]["status"] = "completed"
        jobs[job_id]["result"] = TranscribeResponse(
            success=result.success,
            text=result.text,
            method=result.method,
            language=result.language,
            error=result.error,
            video_info=video_info
        )

    except Exception as e:
        jobs[job_id]["status"] = "failed"
        jobs[job_id]["result"] = TranscribeResponse(
            success=False,
            text="",
            method="none",
            error=str(e)
        )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
