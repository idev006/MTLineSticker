"""Automatic recovery copies of unsaved projects.

Each open window writes its own copy under settings/recovery, never over
the user's project file. A lock file marks a copy as belonging to a running
program, so a second window does not offer work that is still open. The lock
of a crashed program is released by QLockFile, which checks the process.
"""
from dataclasses import dataclass
from datetime import datetime
import json
from pathlib import Path
import shutil
import uuid

from PySide6.QtCore import QLockFile

from .batch_project import BatchProject
from .paths import PathManager

PROJECT_FILE = 'project.json'
INFO_FILE = 'info.json'


@dataclass
class RecoveredWork:
    """A copy left behind by a program that did not close normally."""
    folder: Path
    lock: QLockFile
    saved_at: datetime
    project_path: str = ''
    project: BatchProject | None = None     # None when the copy cannot be read
    error: str = ''

    def original_is_newer(self):
        """The project file was saved after this copy, e.g. in a later session."""
        try: return bool(self.project_path) and Path(self.project_path).stat().st_mtime > self.saved_at.timestamp()
        except OSError: return False

    def delete(self):
        _remove(self.folder); self.lock.unlock()

    def keep(self):
        self.lock.unlock()


def _remove(folder):
    # The project file goes first: without it the rest is never offered.
    (folder/PROJECT_FILE).unlink(missing_ok=True)
    shutil.rmtree(folder,ignore_errors=True)


def _lock(root,name):
    lock=QLockFile(str(root/(name+'.lock')))
    lock.setStaleLockTime(0)                # only a dead process makes a lock stale, not its age
    return lock if lock.tryLock(0) else None


class RecoveryStore:
    def __init__(self,root,old_roots=()):
        self.old_roots=[Path(p) for p in old_roots]     # places of earlier versions, only read and emptied
        self.root=Path(root); self.name=uuid.uuid4().hex
        self.folder=self.root/self.name; self.lock=None

    def write(self,project,project_path=None):
        self.root.mkdir(parents=True,exist_ok=True)
        if self.lock is None:
            self.lock=_lock(self.root,self.name)
            if self.lock is None: raise OSError('Could not lock the recovery copy')
        self.folder.mkdir(exist_ok=True)
        (self.folder/INFO_FILE).write_text(json.dumps(
            {'project_path':PathManager.to_portable(project_path or ''),'folder':str(self.folder.resolve())}),encoding='utf-8')
        project.save(self.folder/PROJECT_FILE)

    def clear(self):
        if self.folder.is_dir(): _remove(self.folder)

    def close(self):
        self.clear()
        if self.lock: self.lock.unlock(); self.lock=None

    def abandoned(self):
        """Copies whose program is gone, newest first. Each one stays locked
        until delete() or keep() is called."""
        found=[]
        roots=[root for root in (self.root,*self.old_roots) if root.is_dir()]
        for folder in (folder for root in roots for folder in root.iterdir()):
            if not folder.is_dir() or folder==self.folder: continue
            lock=_lock(folder.parent,folder.name)
            if lock is None: continue
            path=folder/PROJECT_FILE
            try: saved_at=datetime.fromtimestamp(path.stat().st_mtime)
            except OSError:
                _remove(folder); lock.unlock(); continue
            work=RecoveredWork(folder,lock,saved_at)
            saved_in=None
            try:
                info=json.loads((folder/INFO_FILE).read_text(encoding='utf-8'))
                work.project_path=PathManager.from_portable(str(info['project_path'])); saved_in=info.get('folder')
            except (OSError,ValueError,KeyError,TypeError,AttributeError): pass
            try: work.project=BatchProject.load(path,saved_in if isinstance(saved_in,str) else None)
            except (OSError,ValueError) as exc: work.error=str(exc)
            found.append(work)
        return sorted(found,key=lambda work:work.saved_at,reverse=True)
