from __future__ import annotations
from pathlib import Path
from typing import Callable, Any
import shutil, json

from .engine import EngineConfig
from .paths import PathManager
from .options import PipelineOptions
from .config import validate_settings
from .parallel import ParallelBatchRunner, ProcessingCancelled
from .scanner import scan_folder
from .jobdb import JobStore
from .locking import FileLock
from .validator import StaticStickerValidator
from .packaging import LineStaticPackageBuilder
from .visualqa import VisualQaInspector


class ProductionPipeline:
    def __init__(self, config: EngineConfig | None=None, options: PipelineOptions | None=None):
        self.config=config or EngineConfig(); self.options=options or PipelineOptions()

    @staticmethod
    def _require_unpublished_destination(output_dir: Path) -> None:
        """Never replace a prior export, including exports made in another mode.

        Preflight metadata and interrupted .work data may already exist. Published
        artifacts require a new run folder even if a previous run failed later.
        """
        names = ('frames', 'stickers-370x320', 'stickers-cut', 'package',
                 'production_report.json', 'visual_qa_report.json',
                 'visual_qa_sheet.png', 'visual_qa_cut_sheet.png')
        occupied = [name for name in names
                    if (output_dir / name).exists() or (output_dir / name).is_symlink()]
        if occupied:
            raise FileExistsError(
                'Output folder contains previous results; choose a new run folder '
                'to preserve them: ' + ', '.join(occupied))

    def run_folder(self, input_dir: str|Path, output_dir: str|Path,
                   progress: Callable[[str,float,str],Any]|None=None,
                   should_cancel: Callable[[],bool]|None=None) -> dict:
        validate_settings(self.config, self.options)
        paths = PathManager.job_paths(input_dir, output_dir)
        input_dir, output_dir = paths.source, paths.output
        self._require_unpublished_destination(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        work = paths.work
        work.mkdir(exist_ok=True)
        store = JobStore(paths.database)
        lock = FileLock(paths.lock, stale_seconds=12*3600)
        jobs: dict[str,int]={}
        def cancelled() -> bool: return bool(should_cancel and should_cancel())
        def check_cancel():
            if cancelled(): raise ProcessingCancelled('processing cancelled by user')
        try:
            with lock:
                # A different process may have published after the initial check.
                self._require_unpublished_destination(output_dir)
                check_cancel()
                if progress: progress('SCAN',0,'Scanning input folder')
                scanned=scan_folder(input_dir,recursive=self.options.recursive)
                unique=[x for x in scanned if not x['duplicate']]
                if not unique: raise RuntimeError('no supported input images found')
                for item in unique:
                    jid=store.upsert_discovered(str(item['path']),item['sha256'],str(output_dir/item['path'].stem))
                    store.transition(jid,'READY','QUEUE',0); jobs[str(item['path'])]=jid
                if progress: progress('SCAN',100,f'{len(unique)} unique image(s) ready')
                check_cancel()

                for p,jid in jobs.items(): store.transition(jid,'PROCESSING','FRAME_PROCESSING',5)
                runner=ParallelBatchRunner(self.config,workers=self.options.workers)
                def cb(done,total,src):
                    jid=jobs[src]; pct=5+80*(done/total)
                    store.transition(jid,'QA_PENDING','FRAME_PROCESSING',pct)
                    if progress: progress('PROCESS',pct,f'Processed {done}/{total}: {Path(src).name}')
                results=runner.run([x['path'] for x in unique],paths.processed,progress=cb,should_cancel=cancelled)
                check_cancel()

                output_paths=[]; cut_paths=[]
                for result in results:
                    sheet_dir=Path(result['output_dir'])
                    src=Path(result['source_path'])
                    jid=jobs[str(src)]
                    for item in result['stickers']:
                        output_paths.append(sheet_dir/item['output_file'])
                        if self.config.output_mode == 'line_sticker':
                            cut_paths.append(sheet_dir/item['cut_output_file'])
                    store.transition(jid,'PASSED','FRAME_EXPORT' if self.config.output_mode == 'frame_crop' else 'TECHNICAL_QA',90)

                technical_failures=0
                if self.config.output_mode == 'line_sticker':
                    if progress: progress('QA',90,f'Validating {len(output_paths)} sticker(s)')
                    failed=[v for v in StaticStickerValidator().validate_many(output_paths) if not v.passed]
                    technical_failures=len(failed)
                    if failed:
                        for jid in jobs.values(): store.transition(jid,'FAILED','TECHNICAL_QA',90,error='technical validation failed')
                        raise RuntimeError(f'{len(failed)} sticker(s) failed technical validation')
                    check_cancel()

                if progress: progress('EXPORT',94,'Committing final sticker files')
                output_folder_name='frames' if self.config.output_mode == 'frame_crop' else 'stickers-370x320'
                final_outputs=paths.final(self.config.output_mode); temp_final=paths.staging
                if temp_final.exists(): shutil.rmtree(temp_final)
                temp_final.mkdir(parents=True)
                for idx,p in enumerate(output_paths,1): shutil.copy2(p,temp_final/f'{idx:02d}.png')
                self._require_unpublished_destination(output_dir)
                temp_final.replace(final_outputs)

                cut_output_folder_name=None
                if self.config.output_mode == 'line_sticker':
                    cut_output_folder_name='stickers-cut'
                    temp_cut=paths.staging_cut
                    if temp_cut.exists(): shutil.rmtree(temp_cut)
                    temp_cut.mkdir(parents=True)
                    for idx,p in enumerate(cut_paths,1): shutil.copy2(p,temp_cut/f'{idx:02d}.png')
                    final_cut=paths.final_cut
                    if final_cut.exists() or final_cut.is_symlink():
                        raise FileExistsError('Natural cuts already exist; choose a new run folder')
                    temp_cut.replace(final_cut)

                final_paths=sorted(final_outputs.glob('*.png'))
                cut_contact_sheet=None
                if self.config.output_mode == 'line_sticker':
                    cut_contact_sheet=output_dir/'visual_qa_cut_sheet.png'
                    VisualQaInspector().write_contact_sheet(sorted(paths.final_cut.glob('*.png')),cut_contact_sheet)
                visual_qa=None
                package_blockers=[]
                if self.config.output_mode == 'line_sticker':
                    if progress: progress('VISUAL_QA',96,'Building visual QA report')
                    visual_qa=VisualQaInspector().inspect_many(final_paths,output_dir)
                    if self.options.require_visual_qa_pass_for_package and visual_qa['status'] != 'PASS':
                        package_blockers.append('visual_qa_review_required')
                    if len(final_paths) not in (8,16,24,32,40):
                        package_blockers.append(f'invalid_sticker_count:{len(final_paths)}')
                else:
                    package_blockers.append('frame_crop_mode_not_line_ready')

                package=None
                if self.options.package_when_valid_count and not package_blockers:
                    if progress: progress('PACKAGE',97,'Building LINE submission package')
                    package_dir=paths.package; package_dir.mkdir(exist_ok=True)
                    package=LineStaticPackageBuilder().build(final_paths,package_dir)

                for jid in jobs.values(): store.transition(jid,'COMPLETED','DONE',100)
                report={'input_images':len(unique),'duplicate_images':sum(1 for x in scanned if x['duplicate']),
                        'output_mode':self.config.output_mode,'output_folder':output_folder_name,
                        'cut_output_folder':cut_output_folder_name,'cut_outputs':len(cut_paths),
                        'cut_contact_sheet':str(cut_contact_sheet) if cut_contact_sheet else None,
                        'stickers':len(output_paths),'outputs':len(output_paths),'workers_requested':self.options.workers,
                        'workers_effective':runner.effective_workers,'technical_failures':technical_failures,
                        'visual_qa':visual_qa,'package_blockers':package_blockers,
                        'package':package,'jobs':store.jobs()}
                (output_dir/'production_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
                if progress: progress('DONE',100,f'Completed: {len(output_paths)} {output_folder_name}')
                return report
        except ProcessingCancelled:
            for jid in jobs.values():
                try: store.transition(jid,'CANCELLED','CANCELLED',0,error='cancelled by user')
                except Exception: pass
            if progress: progress('CANCELLED',0,'Processing cancelled')
            raise
        finally:
            store.close()
