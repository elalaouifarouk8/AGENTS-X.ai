from pathlib import Path

BASE_DIR = Path.cwd().resolve()


def _resolve_safe_path(relative_path: str) -> Path:
    target = (BASE_DIR / relative_path).resolve()
    if BASE_DIR not in target.parents and target != BASE_DIR:
        raise PermissionError("Access outside project directory is blocked.")
    return target


def list_project_files(subdir: str = ".") -> dict:
    """List files inside the local repository safely.

    Args:
        subdir: Relative folder path inside the repo (defaults to root).

    Returns:
        Dictionary with matching relative file paths.
    """
    try:
        folder = _resolve_safe_path(subdir)
        files = [
            str(p.relative_to(BASE_DIR))
            for p in folder.rglob("*")
            if p.is_file() and ".git" not in p.parts and ".venv" not in p.parts
        ]
        return {"status": "success", "files": sorted(files)[:100]}
    except Exception as exc:
        return {"status": "error", "error": str(exc)}


def read_text_file(relative_path: str) -> dict:
    """Read a UTF-8 text or code file inside the repository.

    Args:
        relative_path: Path to the file relative to the repo root.

    Returns:
        Dictionary containing file content truncated to 8,000 characters.
    """
    try:
        target = _resolve_safe_path(relative_path)
        content = target.read_text(encoding="utf-8")
        return {
            "status": "success",
            "path": relative_path,
            "content": content[:8000],
        }
    except Exception as exc:
        return {"status": "error", "error": str(exc)}