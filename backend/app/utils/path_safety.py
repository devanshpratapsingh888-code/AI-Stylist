import os
from pathlib import Path, PurePosixPath, PureWindowsPath
from fastapi import HTTPException


def validate_single_filename(filename: str) -> str:
    """Validate that a parameter is a plain filename with no traversal or separators."""
    if (
        not filename
        or "/" in filename
        or "\\" in filename
        or ".." in filename
        or ":" in filename
        or os.path.isabs(filename)
        or PureWindowsPath(filename).is_absolute()
        or PurePosixPath(filename).is_absolute()
    ):
        raise HTTPException(status_code=400, detail="Invalid filename.")
    return filename


def resolve_safe_path(base_dir: str | Path, *parts: str) -> Path:
    """Resolve a path from base_dir and parts, rejecting escapes outside base_dir."""
    base_resolved = Path(base_dir).resolve()
    candidate = base_resolved
    for part in parts:
        if (
            not part
            or os.path.isabs(part)
            or PureWindowsPath(part).is_absolute()
            or PurePosixPath(part).is_absolute()
        ):
            raise HTTPException(status_code=400, detail="Invalid path.")
        candidate = candidate / part

    resolved = candidate.resolve()
    if resolved == base_resolved or not resolved.is_relative_to(base_resolved):
        raise HTTPException(status_code=400, detail="Invalid path.")
    return resolved
