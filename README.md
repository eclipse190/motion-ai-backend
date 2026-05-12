# Motion AI Backend

FastAPI backend for Motion AI, an FRC scouting assistant for the completed 2026 REBUILT season.

This backend is designed to be called directly from a Base44 Starter frontend using browser `fetch` requests. Because of that:

- CORS is enabled
- client development mode is allowed by default
- secrets stay in the backend `.env` file only
- no frontend API key handling is required during local development
- Railway environment variables can replace local `.env` values in production

## Tech Stack

- Python 3.12
- FastAPI
- Uvicorn
- Pydantic
- python-dotenv
- yt-dlp
- opencv-python-headless
- requests
- openai

## Project Structure

```text
motion-ai-backend/
  README.md
  requirements.txt
  .env.example
  src/
    __init__.py
    main.py
    config.py
    models.py
    storage.py
    services/
      __init__.py
      analysis_service.py
      tba_service.py
      video_service.py
      openai_service.py
    analyzers/
      __init__.py
      frame_extraction_analyzer.py
      placeholder_analyzer.py
    scoring/
      __init__.py
      rebuilt_2026_final.py
  data/
    jobs/
    reports/
    videos/
    frames/
```

## Environment Variables

Copy `.env.example` to `.env` and adjust as needed.

```env
ALLOW_CLIENT_DEV_MODE=true
ALLOWED_ORIGINS=*
ANALYSIS_MODE=frame_extraction
STORAGE_MODE=local
DATA_DIR=data
OPENAI_API_KEY=
OPENAI_MODEL=gpt-5.5
TBA_API_KEY=your_tba_api_key_here
```

Notes:

- `ALLOW_CLIENT_DEV_MODE=true` means the backend does not require `x-api-key`
- `ALLOWED_ORIGINS=*` allows direct browser calls during development
- Railway environment variables override local `.env` values when deployed
- `STORAGE_MODE=local` keeps the current MVP file-based storage flow
- `DATA_DIR=data` controls the root folder for `jobs`, `reports`, `videos`, and `frames`
- `OPENAI_API_KEY` and `TBA_API_KEY` stay only in the backend environment
- this project does not expose secrets to the frontend

Production warning: For production, move reports/videos/frames to persistent storage such as Railway volume, S3/R2, or a database. Local file storage is okay for MVP testing only.

## Local Setup

Use Python 3.12.

```powershell
py -3.12 -m venv .venv
source .venv/Scripts/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m uvicorn src.main:app --reload
```

Do not commit `.env` or any API keys. Keep `OPENAI_API_KEY` and `TBA_API_KEY` only in your local environment or Railway variables.

## Available Routes

- `GET /`
- `GET /debug/ping`
- `GET /debug/routes`
- `POST /analyze-match`
- `POST /analyze-tba-match`
- `GET /analysis/{analysis_id}`
- `GET /tba/match/{match_key}`
- `GET /reports`
- `GET /reports/{analysis_id}`

## Health Checks

- `GET /` returns backend name, status, and `client_dev_mode`
- `GET /debug/ping` returns a simple reachability response
- `GET /debug/routes` returns all registered routes

Example root response:

```json
{
  "name": "Motion AI Backend",
  "status": "ok",
  "client_dev_mode": true
}
```

Example ping response:

```json
{
  "ok": true,
  "message": "Motion AI backend is reachable"
}
```

## Current Analysis Behavior

The default analysis mode is `frame_extraction`.

Current behavior:

- downloads the YouTube video with `yt-dlp`
- extracts frames at 1 frame per second using OpenCV
- saves frames to `DATA_DIR/frames/{analysis_id}/`
- stores job state in `DATA_DIR/jobs/`
- stores completed reports in `DATA_DIR/reports/`
- creates `DATA_DIR/jobs`, `DATA_DIR/reports`, `DATA_DIR/videos`, and `DATA_DIR/frames` at startup if missing

Current limitations:

- no robot detection yet
- no scoring detection yet
- no fake scouting data is generated
- no fake points, team events, or robot actions are generated

If the download or frame extraction fails, the job is marked as failed and the error is saved.

## Railway Deployment

1. Push the backend project to GitHub.
2. Create a new Railway project.
3. Choose deploy from your GitHub repository.
4. Set the root directory to `motion-ai-backend` if your repo contains other folders.
5. Railway will use `Procfile` and `railway.json` to start:

```text
python -m uvicorn src.main:app --host 0.0.0.0 --port ${PORT:-8000}
```

6. Add these variables in Railway:

```env
ALLOW_CLIENT_DEV_MODE=true
ALLOWED_ORIGINS=*
ANALYSIS_MODE=frame_extraction
STORAGE_MODE=local
DATA_DIR=data
OPENAI_API_KEY=
OPENAI_MODEL=gpt-5.5
TBA_API_KEY=
```

7. Generate a public Railway domain for the service.
8. Copy the Railway public backend URL into Base44 as `MOTION_AI_BACKEND_URL`.

Example:

```text
https://your-motion-ai-backend.up.railway.app
```

Use that Base44 value for direct browser calls such as:

- `https://your-motion-ai-backend.up.railway.app/analyze-match`
- `https://your-motion-ai-backend.up.railway.app/analyze-tba-match`
- `https://your-motion-ai-backend.up.railway.app/tba/match/2026miket_qm6`

## GitHub Notes

- Commit the backend code, `Procfile`, `runtime.txt`, `railway.json`, `.gitignore`, and the `.gitkeep` placeholders
- Do not commit `.env`
- Do not commit `OPENAI_API_KEY` or `TBA_API_KEY`
