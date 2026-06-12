from __future__ import annotations

import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any, BinaryIO, Dict, List, Optional
from uuid import uuid4


class Storage:
    def __init__(self, root: Path):
        self.root = root
        self.upload_images = root / "data" / "uploads" / "images"
        self.upload_videos = root / "data" / "uploads" / "videos"
        self.result_images = root / "data" / "results" / "images"
        self.result_videos = root / "data" / "results" / "videos"
        self.result_logs = root / "data" / "results" / "logs"
        self.result_captures = root / "data" / "results" / "captures"
        self.records_path = root / "data" / "results" / "records.jsonl"

    def ensure_dirs(self) -> None:
        for path in (
            self.upload_images,
            self.upload_videos,
            self.result_images,
            self.result_videos,
            self.result_logs,
            self.result_captures,
        ):
            path.mkdir(parents=True, exist_ok=True)
        self.records_path.parent.mkdir(parents=True, exist_ok=True)

    def new_task_id(self, prefix: str) -> str:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"{prefix}_{stamp}_{uuid4().hex[:8]}"

    def save_upload(self, file_obj: BinaryIO, filename: Optional[str], kind: str, task_id: str) -> Path:
        suffix = _safe_suffix(filename)
        target_dir = self.upload_images if kind == "image" else self.upload_videos
        path = target_dir / f"{task_id}{suffix}"
        with path.open("wb") as output:
            shutil.copyfileobj(file_obj, output)
        return path

    def image_result_path(self, task_id: str) -> Path:
        return self.result_images / f"{task_id}_result.jpg"

    def video_result_path(self, task_id: str) -> Path:
        return self.result_videos / f"{task_id}_result.mp4"

    def log_path(self, task_id: str) -> Path:
        return self.result_logs / f"{task_id}.jsonl"

    def url_for_result(self, path: Path) -> str:
        relative = path.relative_to(self.root / "data" / "results")
        return "/results/" + relative.as_posix()

    def append_record(self, record: Dict[str, Any]) -> None:
        with self.records_path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")

    def list_records(self, limit: int = 50) -> List[Dict[str, Any]]:
        if not self.records_path.exists():
            return []
        records: List[Dict[str, Any]] = []
        with self.records_path.open("r", encoding="utf-8") as file:
            for line in file:
                line = line.strip()
                if not line:
                    continue
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
        return list(reversed(records[-limit:]))


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _safe_suffix(filename: Optional[str]) -> str:
    if not filename:
        return ".bin"
    suffix = Path(filename).suffix.lower()
    if len(suffix) > 12 or not suffix.startswith("."):
        return ".bin"
    return suffix

