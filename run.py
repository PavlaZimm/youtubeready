#!/usr/bin/env python3
"""
Run the YouTube Transcription application.
"""

import uvicorn

if __name__ == "__main__":
    print("Starting YouTube Transcription Server...")
    print("Open http://localhost:8000 in your browser")
    print("-" * 50)
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
