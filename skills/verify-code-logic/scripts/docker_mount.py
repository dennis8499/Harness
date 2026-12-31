"""Expose only the disposable input to the unprivileged Docker reader."""
from contextlib import contextmanager
import os
from pathlib import Path
import shutil
import stat
import tempfile


@contextmanager
def readable_source(staged):
    if os.name != "posix":
        yield staged
        return
    if not stat.S_ISDIR(staged.lstat().st_mode):
        raise ValueError("執行副本必須是實體目錄")

    # TemporaryDirectory and atomic writes use 0700 and 0600. The host keeps
    # that boundary on the outer folder. Docker binds only its child, read-only.
    with tempfile.TemporaryDirectory(prefix="vlc-mount-") as tmp:
        source = Path(tmp).resolve() / "input"
        source.mkdir()
        source.chmod(0o755)
        for item in staged.rglob("*"):
            target = source / item.relative_to(staged)
            mode = item.lstat().st_mode
            if stat.S_ISDIR(mode):
                target.mkdir()
                target.chmod(0o755)
            elif stat.S_ISREG(mode):
                shutil.copyfile(item, target)
                target.chmod(0o755 if mode & 0o111 else 0o644)
            else:
                raise ValueError("執行副本只允許一般檔案與目錄")
        yield source
