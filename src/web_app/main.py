from __future__ import annotations

from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from ppe_detection.config import ensure_output_dirs, load_config
from ppe_detection.detector import YoloDetector

from web_app.detection_utils import no_helmet_names
from web_app.services.image_service import process_image
from web_app.services.realtime_service import detect_frame
from web_app.services.video_service import process_video
from web_app.storage import Storage


ROOT = Path(__file__).resolve().parents[2]
STATIC_DIR = ROOT / "src" / "web_app" / "static"
RESULTS_DIR = ROOT / "data" / "results"


class AppState:
    def __init__(self):
        self.config = {}
        self.detector: Optional[YoloDetector] = None
        self.model_error: Optional[str] = None
        self.no_helmet_set = set()
        self.storage = Storage(ROOT)


state = AppState()
app = FastAPI(title="头盔检测")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
app.mount("/results", StaticFiles(directory=str(RESULTS_DIR)), name="results")


@app.on_event("startup")
def startup() -> None:
    state.config = load_config(ROOT / "configs" / "app.yaml")
    ensure_output_dirs(state.config)
    state.storage.ensure_dirs()
    state.no_helmet_set = no_helmet_names(state.config)
    try:
        state.detector = YoloDetector.from_config(state.config)
        state.model_error = None
    except Exception as exc:
        state.detector = None
        state.model_error = str(exc)


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    index_path = STATIC_DIR / "index.html"
    return index_path.read_text(encoding="utf-8")


@app.get("/api/health")
def health():
    return {
        "status": "ok" if state.detector is not None else "model_error",
        "model_loaded": state.detector is not None,
        "model_path": state.config.get("model", {}).get("path"),
        "model_error": state.model_error,
    }


@app.post("/api/realtime/detect")
async def realtime_detect(frame: UploadFile = File(...)):
    detector = _require_detector()
    image_bytes = await frame.read()
    try:
        return detect_frame(image_bytes, detector, state.no_helmet_set)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/images/detect")
async def image_detect(file: UploadFile = File(...)):
    detector = _require_detector()
    task_id = state.storage.new_task_id("img")
    source_path = state.storage.save_upload(file.file, file.filename, "image", task_id)
    try:
        return process_image(source_path, task_id, detector, state.no_helmet_set, state.storage)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/videos/detect")
async def video_detect(file: UploadFile = File(...)):
    detector = _require_detector()
    task_id = state.storage.new_task_id("vid")
    source_path = state.storage.save_upload(file.file, file.filename, "video", task_id)
    try:
        return process_video(source_path, task_id, detector, state.no_helmet_set, state.storage)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/records")
def records(limit: int = 50):
    return {"records": state.storage.list_records(limit=limit)}


def _require_detector() -> YoloDetector:
    if state.detector is None:
        raise HTTPException(status_code=503, detail=state.model_error or "Model is not loaded.")
    return state.detector
