"""Cross-process serialization for the shared Rocq artifact workspace."""

from __future__ import annotations

from contextlib import contextmanager
import fcntl
import hashlib
from pathlib import Path
import tempfile
from typing import Iterator


@contextmanager
def project_run_lock(project_root: Path) -> Iterator[Path]:
    """Hold an advisory exclusive lock for one complete template run.

    Generated construction modules, dependency files, and kernel artifacts are
    shared below ``project_root``.  Rule-specific filenames prevent semantic
    slot collisions, but they cannot make those shared files safe to rewrite
    concurrently.  The lock therefore covers extraction through final report
    validation rather than only individual writes.
    """

    identity = hashlib.sha256(
        str(project_root.resolve()).encode("utf-8")
    ).hexdigest()[:20]
    path = Path(tempfile.gettempdir()) / (
        f"cris-cpython-specialize-{identity}.lock"
    )
    with path.open("a+") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            yield path
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
