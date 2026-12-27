"""Export only reviewed current PNGs into a new, traceable collection."""
from pathlib import Path
import json
import shutil
import tempfile
from .paths import PathManager
from .engine import sha256_file
from .validator import StaticStickerValidator
from .paired_outputs import pair_state


def reviewed_rows(project):
    """Validate the project for export and return the rows to copy."""
    project.validate(); rows=[]
    for job in project.jobs:
        if not job.enabled: continue
        if job.status != 'COMPLETED':
            raise ValueError(f'{Path(job.source).name}: current run is {job.status}; rerun and review before export')
        if not job.outputs: raise ValueError('Run every enabled sheet before export')
        if job.expected_count and len(job.outputs)!=job.expected_count:
            raise ValueError(f'{Path(job.source).name}: expected {job.expected_count} stickers, found {len(job.outputs)}')
        if pair_state(job.outputs,job.cut_outputs)!='SYNCED':
            raise ValueError(f'{Path(job.source).name}: prepared/cut outputs are not synchronized; reprocess the sheet')
        if sha256_file(Path(job.source))!=job.source_hash: raise ValueError('Sheet source changed; reimport and review')
        for frame,(path,cut_path) in enumerate(zip(job.outputs,job.cut_outputs),1):
            if project.review_state(job,frame)!='APPROVED':
                raise ValueError(f'{Path(job.source).name} sticker {frame}: review required')
            if not StaticStickerValidator().validate(path).passed: raise ValueError('Output validation failed')
            rows.append({'job':job.id,'frame':frame,'source':path,'sha256':sha256_file(Path(path)),
                         'cut_source':cut_path,'cut_sha256':sha256_file(Path(cut_path))})
    if not rows: raise ValueError('No enabled reviewed outputs')
    return rows


def export_reviewed(project,destination):
    rows=reviewed_rows(project)
    root=Path(destination).expanduser().resolve(); root.mkdir(parents=True,exist_ok=True)
    target=PathManager.dated_folder(root,'reviewed')
    with tempfile.TemporaryDirectory(prefix='.export-',dir=root) as temporary:
        stage=Path(temporary)/'collection'; stage.mkdir()
        prepared=stage/'stickers-370x320'; prepared.mkdir()
        cut=stage/'stickers-cut'; cut.mkdir()
        for index,row in enumerate(rows,1):
            name=f'{index:02d}.png'
            shutil.copyfile(row['source'],prepared/name)
            shutil.copyfile(row['cut_source'],cut/name)
            if sha256_file(prepared/name)!=row['sha256'] or sha256_file(cut/name)!=row['cut_sha256']:
                raise ValueError('Output pair changed during export')
            row['prepared_file']=f'stickers-370x320/{name}'
            row['cut_file']=f'stickers-cut/{name}'
        (stage/'manifest.json').write_text(json.dumps({'kind':'reviewed-paired-png-collection','items':rows},indent=2),encoding='utf-8')
        stage.rename(target)
    return target
