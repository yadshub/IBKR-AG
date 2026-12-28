"""
Thread-safe, atomic JSON persistence helpers for IBKR Portfolio Manager.

Provides:
- Project-root-anchored paths (independent of process CWD)
- Per-file re-entrant locking
- Atomic write via sibling temp file + fsync + os.replace
- Corrupt JSON backup instead of silent history loss
"""

from __future__ import annotations

import json
import logging
import os
import shutil
import tempfile
import threading
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, TypeVar

logger = logging.getLogger(__name__)

T = TypeVar("T")

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DATA_DIR = PROJECT_ROOT / "data"
EXPORTS_DIR = PROJECT_ROOT / "exports"

_LOCKS_GUARD = threading.Lock()
_FILE_LOCKS: Dict[str, threading.RLock] = {}


def get_file_lock(path: Path) -> threading.RLock:
    """Return a stable re-entrant lock for the resolved file path."""
    key = str(Path(path).resolve())
    with _LOCKS_GUARD:
        lock = _FILE_LOCKS.get(key)
        if lock is None:
            lock = threading.RLock()
            _FILE_LOCKS[key] = lock
        return lock


def load_json(path: Path, default_factory: Callable[[], T]) -> T:
    """Load UTF-8 JSON under lock.

    If the file does not exist, returns ``default_factory()``.
    If the file is corrupted JSON, backs it up to ``<stem>.corrupt.<ts><suffix>``
    and returns ``default_factory()`` so data is preserved for inspection.
    """
    target = Path(path)
    lock = get_file_lock(target)
    with lock:
        if not target.exists():
            return default_factory()
        try:
            with open(target, "r", encoding="utf-8") as fh:
                return json.load(fh)
        except json.JSONDecodeError as exc:
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup = target.with_name(f"{target.stem}.corrupt.{ts}{target.suffix}")
            try:
                shutil.copy2(target, backup)
                logger.error(
                    "Corrupt JSON detected in %s (%s). Backed up to %s.",
                    target,
                    exc,
                    backup,
                )
            except OSError as backup_exc:
                logger.error(
                    "Corrupt JSON detected in %s (%s), backup failed: %s",
                    target,
                    exc,
                    backup_exc,
                )
            return default_factory()
        except OSError as exc:
            logger.error("Failed reading %s: %s", target, exc)
            return default_factory()


def save_json_atomic(path: Path, data: Any, indent: int = 2) -> bool:
    """Atomically write UTF-8 JSON to ``path`` under lock.

    Writes to a sibling temp file, flushes + fsyncs, then replaces the target.
    Returns True on success, False on failure (leaving target intact).
    """
    target = Path(path)
    lock = get_file_lock(target)
    tmp_path: str | None = None
    with lock:
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp_path = tempfile.mkstemp(
                prefix=f".{target.stem}.",
                suffix=".tmp",
                dir=str(target.parent),
            )
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(data, fh, indent=indent, ensure_ascii=False)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(tmp_path, target)
            tmp_path = None
            return True
        except Exception as exc:
            logger.error("Atomic save failed for %s: %s", target, exc)
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass
            return False
