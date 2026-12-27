"""Portable filesystem policy shared by engines and adapters."""
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath
import hashlib
import os
import sys


class PathManager:
    @staticmethod
    def application_root() -> Path:
        """Resolve installed source-bundle location, never the current directory."""
        return Path(__file__).resolve().parents[3]

    @classmethod
    def resource(cls, *parts: str) -> Path:
        """Resolve a bundle-relative resource on any host OS."""
        for part in parts:
            if Path(part).is_absolute() or PureWindowsPath(part).drive or '..' in part.replace('\\','/').split('/'):
                raise ValueError('Resource paths must stay relative to the application')
        root=cls.application_root().resolve()
        result=root.joinpath(*parts).resolve()
        if not result.is_relative_to(root): raise ValueError('Resource escapes application root')
        return result

    @staticmethod
    def user_document(name: str) -> Path:
        if name not in ('USER_MANUAL_TH','STICKER_PROMPTS_TH'):
            raise ValueError('Unknown user document')
        return PathManager.resource('docs','user',name+'.html')

    @staticmethod
    def resolve(value: str | Path) -> Path:
        return Path(value).expanduser().resolve()

    @staticmethod
    def dated_folder(root: Path, prefix: str) -> Path:
        """A new folder name that sorts by time, e.g. reviewed-2026-12-27_1430."""
        from datetime import datetime
        base = f'{prefix}-{datetime.now():%Y-%m-%d_%H%M}'
        candidate, number = Path(root) / base, 2
        while candidate.exists():
            candidate, number = Path(root) / f'{base}-{number}', number + 1
        return candidate

    @classmethod
    def to_portable(cls, value: str | Path) -> str:
        """Text to store: relative when inside the program folder, so it survives a move."""
        if not str(value): return ''
        path, root = cls.resolve(value), cls.application_root()
        return path.relative_to(root).as_posix() if path.is_relative_to(root) else str(path)

    @classmethod
    def from_portable(cls, text: str) -> str:
        return str(cls.application_root() / text) if text else ''

    @classmethod
    def settings_dir(cls) -> Path:
        """Settings and recovery copies of this copy of the program. The folder may
        be a link to another drive, so it is not checked like a bundled resource."""
        return cls.application_root() / 'settings'

    @staticmethod
    def config_dir() -> Path:
        """Per-user folder of earlier versions; only read for what they left there."""
        if sys.platform == 'win32':
            base = Path(os.environ.get('APPDATA', Path.home() / 'AppData' / 'Roaming'))
        elif sys.platform == 'darwin':
            base = Path.home() / 'Library' / 'Application Support'
        else:
            base = Path(os.environ.get('XDG_CONFIG_HOME', Path.home() / '.config'))
        return base / 'MTLineSticker'

    @classmethod
    def job_paths(cls, source: str | Path, destination: str | Path) -> 'JobPaths':
        source, destination = cls.resolve(source), cls.resolve(destination)
        if not source.is_dir():
            raise ValueError('input folder does not exist')
        if source == destination or source in destination.parents or destination in source.parents:
            raise ValueError('input and output folders must not overlap')
        return JobPaths(source, destination)

    @classmethod
    def sheet_work_dir(cls, output: str | Path, source: str | Path) -> Path:
        source = cls.resolve(source)
        key = hashlib.sha256(str(source).encode('utf-8')).hexdigest()[:16]
        return Path(output) / (source.stem + '-' + key)


@dataclass(frozen=True)
class JobPaths:
    source: Path
    output: Path

    @property
    def work(self) -> Path:
        return self.output / '.work'

    @property
    def database(self) -> Path:
        return self.work / 'jobs.sqlite3'

    @property
    def lock(self) -> Path:
        return self.work / 'project.lock'

    @property
    def processed(self) -> Path:
        return self.work / 'processed'

    @property
    def staging(self) -> Path:
        return self.work / 'final_outputs.tmp'

    @property
    def staging_cut(self) -> Path:
        return self.work / 'cut_outputs.tmp'

    @property
    def package(self) -> Path:
        return self.output / 'package'

    def final(self, mode: str) -> Path:
        if mode not in ('frame_crop', 'line_sticker'):
            raise ValueError('invalid output mode')
        return self.output / ('frames' if mode == 'frame_crop' else 'stickers-370x320')

    @property
    def final_cut(self) -> Path:
        return self.output / 'stickers-cut'
