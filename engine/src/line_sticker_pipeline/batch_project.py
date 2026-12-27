"""Independent batch jobs, portable project persistence, and headless execution."""
from concurrent.futures import ProcessPoolExecutor, wait, FIRST_COMPLETED
from copy import deepcopy
from dataclasses import dataclass, field, asdict
from pathlib import Path
import json
import multiprocessing as mp
import os
import tempfile
import uuid
import hashlib

from .config import validate_settings
from .engine import EngineConfig, StickerEngine, sha256_file
from .options import PipelineOptions, default_workers
from .paths import PathManager
from .scanner import scan_folder
from .validator import StaticStickerValidator
from .visualqa import VisualQaInspector

SHEET_SCOPED_CONFIG_FIELDS = frozenset({'analysis_mode', 'ai_mode', 'unframed_pocket_cleanup', 'unframed_shadow_rim'})


def identity():
    return uuid.uuid4().hex

LEFTOVER_WARNING = 'possible sheet colour left inside'


@dataclass
class SheetJob:
    source: str
    source_hash: str
    id: str = field(default_factory=identity)
    enabled: bool = True
    overrides: dict = field(default_factory=dict)
    frames: dict = field(default_factory=dict)
    status: str = 'READY'
    error: str = ''
    outputs: list = field(default_factory=list)
    cut_outputs: list = field(default_factory=list)
    render_keys: dict = field(default_factory=dict)
    reviews: dict = field(default_factory=dict)
    expected_count: int = 0
    history: list = field(default_factory=list)
    manual_frames: list = field(default_factory=list)
    inferred_frames: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    analysis_report: dict = field(default_factory=dict)
    preflight_signature: str = ''
    preflight_mask_sha256: str = ''


@dataclass
class BatchProject:
    defaults: EngineConfig = field(default_factory=lambda:EngineConfig(background_mode='auto',frame_cut_method='inner_edge'))
    workers: int = field(default_factory=default_workers)
    jobs: list[SheetJob] = field(default_factory=list)

    def job(self, job_id):
        return next(job for job in self.jobs if job.id == job_id)

    def effective(self, job, frame=None):
        values=asdict(self.defaults)
        values.update(deepcopy(job.overrides))
        if frame is not None: values.update(deepcopy(job.frames.get(str(frame),{})))
        if set(values) != set(asdict(EngineConfig())):
            raise ValueError('Unknown setting in project')
        result=EngineConfig(**values)
        validate_settings(result,PipelineOptions(workers=self.workers))
        if result.output_mode != 'line_sticker':
            raise ValueError('Batch workspace requires transparent LINE output')
        return result

    def render_key(self,job,frame):
        config=asdict(self.effective(job,frame))
        # Edge unmix only changes Unframed output; keep grid keys (and their
        # reviews) unchanged from before the setting existed.
        if config['analysis_mode']!='unframed':
            for key in ('unframed_edge_unmix','unframed_pocket_cleanup','unframed_shadow_rim'): config.pop(key)
        value={'source':job.source_hash,'config':config}
        return hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()

    def add_files(self, paths):
        existing={str(PathManager.resolve(j.source)) for j in self.jobs}
        for path in paths:
            source=PathManager.resolve(path)
            if str(source) not in existing:
                self.jobs.append(SheetJob(str(source),sha256_file(source)))
                existing.add(str(source))

    def add_folder(self, folder):
        self.add_files([row['path'] for row in scan_folder(folder,recursive=True)])

    def _keys(self, job):
        """What the current results were made with; unchanged keys keep a sheet's status."""
        return [self.render_key(job,frame) for frame in range(1,len(job.outputs)+1)]

    @staticmethod
    def _mark_changed(job, before, after):
        if not job.outputs: job.status='READY'
        elif before!=after: job.status='STALE'

    def update(self, ids, values, frame=None):
        if frame is not None and SHEET_SCOPED_CONFIG_FIELDS.intersection(values):
            raise ValueError('Analysis mode and AI mode apply to a whole sheet, not an individual sticker')
        trial=deepcopy(self)
        for job_id in ids:
            job=trial.job(job_id); before=trial._keys(job)
            target=job.overrides if frame is None else job.frames.setdefault(str(frame),{})
            target.update(deepcopy(values))
            trial.effective(job,frame)
            trial._mark_changed(job,before,trial._keys(job))
            job.error=''
        self.jobs=trial.jobs

    def reset(self, job_id, frame=None):
        job=self.job(job_id)
        if frame is None: job.overrides={}
        else: job.frames.pop(str(frame),None)
        job.status='STALE' if job.outputs else 'READY'

    def set_defaults(self, values):
        trial=deepcopy(self)
        trial.defaults=EngineConfig(**(asdict(trial.defaults)|values))
        trial.validate()
        before=[self._keys(job) for job in self.jobs]
        self.defaults=trial.defaults
        for job,keys in zip(self.jobs,before):
            self._mark_changed(job,keys,self._keys(job))

    def apply_outcomes(self, outcomes):
        for job_id, result in outcomes.items():
            job=self.job(job_id)
            job.status=result['status']; job.error=result['error']
            job.analysis_report=deepcopy(result.get('analysis_report',{}))
            if result['outputs']:
                for frame in range(1,len(job.outputs)+1): self.remember_revision(job,frame)
                job.outputs=list(result['outputs'])
                job.cut_outputs=list(result.get('cut_outputs',[]))
                job.reviews={}
                job.manual_frames=[]
                job.inferred_frames=list(result.get('inferred_frames',[]))
                job.warnings=list(result.get('warnings',[]))
            if result.get('render_keys'): job.render_keys=dict(result['render_keys'])

    @staticmethod
    def leftover_frames(job):
        """Stickers whose last run may still show sheet colour between the parts."""
        return [frame for frame in range(1,len(job.outputs)+1)
                if any(w.startswith(f'Sticker {frame}: {LEFTOVER_WARNING}') for w in job.warnings)]

    def apply_sticker(self,job_id,frame,result):
        job=self.job(job_id)
        if result['render_key'] != self.render_key(job,frame):
            raise ValueError('Settings changed during rendering; result was not applied')
        if not 1 <= frame <= len(job.outputs): raise ValueError('Run the whole sheet first')
        self.remember_revision(job,frame)
        job.outputs[frame-1]=result['output']
        if frame in job.manual_frames: job.manual_frames.remove(frame)
        if result.get('cut_output'):
            if len(job.cut_outputs)!=len(job.outputs): job.cut_outputs=['']*len(job.outputs)
            job.cut_outputs[frame-1]=result['cut_output']
        job.reviews.pop(str(frame),None)
        job.render_keys[str(frame)]=result['render_key']
        job.error=''
        job.status='COMPLETED' if all(job.render_keys.get(str(i))==self.render_key(job,i)
            for i in range(1,len(job.outputs)+1)) else 'STALE'

    def apply_manual_edit(self,job_id,frame,previous,output):
        job=self.job(job_id)
        if not 1<=frame<=len(job.outputs) or job.outputs[frame-1]!=previous:
            raise ValueError('Selected output changed; reopen editor')
        validation=StaticStickerValidator().validate(output)
        if not validation.passed: raise ValueError('Edited output failed validation')
        from .paired_outputs import cut_from_canvas
        cut_output=cut_from_canvas(output)
        self.remember_revision(job,frame)
        job.outputs[frame-1]=str(output)
        if frame not in job.manual_frames: job.manual_frames.append(frame)
        # The user has now looked at and edited this sticker.
        job.warnings=[w for w in job.warnings if not w.startswith(f'Sticker {frame}: {LEFTOVER_WARNING}')]
        if len(job.cut_outputs)!=len(job.outputs): job.cut_outputs=['']*len(job.outputs)
        job.cut_outputs[frame-1]=cut_output
        job.reviews.pop(str(frame),None)

    def is_manual(self,job,frame):
        if frame in job.manual_frames: return True
        if not 1<=frame<=len(job.outputs): return False
        path=Path(job.outputs[frame-1]); metadata=path.parent/'edit.json'
        try:
            record=json.loads(metadata.read_text(encoding='utf-8'))
            return record.get('operation')=='manual-pixel-edit' and record.get('output')==path.name
        except (OSError,ValueError,AttributeError): return False

    def remember_revision(self,job,frame):
        output=job.outputs[frame-1]
        if any(r['frame']==frame and r['output']==output for r in job.history): return
        job.history.append({'frame':frame,'output':output,
            'cut_output':job.cut_outputs[frame-1] if frame<=len(job.cut_outputs) else '',
            'render_key':job.render_keys.get(str(frame),''),'manual':self.is_manual(job,frame)})

    def resume_ids(self):
        return [j.id for j in self.jobs if j.enabled and j.status in
                ('READY','STALE','CANCELLED','INTERRUPTED')]

    def review_state(self,job,frame):
        record=job.reviews.get(str(frame),{})
        if not 1<=frame<=len(job.outputs): return 'UNREVIEWED'
        path=Path(job.outputs[frame-1])
        if record.get('config')!=self.render_key(job,frame) or not path.is_file(): return 'UNREVIEWED'
        if record.get('sha256')!=sha256_file(path): return 'UNREVIEWED'
        return record.get('state','UNREVIEWED')

    def set_review(self,job_id,frame,state):
        if state not in ('UNREVIEWED','NEEDS_FIX','APPROVED'): raise ValueError('Invalid review state')
        job=self.job(job_id)
        if not 1<=frame<=len(job.outputs): raise ValueError('No output to review')
        if state=='UNREVIEWED': job.reviews.pop(str(frame),None); return
        if state=='APPROVED':
            if not StaticStickerValidator().validate(job.outputs[frame-1]).passed: raise ValueError('Technical checks failed')
        job.reviews[str(frame)]={'state':state,'config':self.render_key(job,frame),
                                'sha256':sha256_file(Path(job.outputs[frame-1]))}

    def validate(self):
        ids=set()
        validate_settings(self.defaults,PipelineOptions(workers=self.workers))
        for job in self.jobs:
            if not isinstance(job.id,str) or len(job.id)!=32 or any(c not in '0123456789abcdef' for c in job.id) or job.id in ids:
                raise ValueError('Invalid or duplicate job ID')
            ids.add(job.id)
            if type(job.expected_count) is not int or not 0<=job.expected_count<=999:
                raise ValueError('Expected sticker count must be 0-999')
            if type(job.manual_frames) is not list or any(type(i) is not int or i<1 for i in job.manual_frames):
                raise ValueError('Invalid manual frame list')
            if type(job.history) is not list: raise ValueError('Invalid revision history')
            if (type(job.inferred_frames) is not list
                    or any(type(frame) is not int or not 1<=frame<=999 for frame in job.inferred_frames)
                    or len(set(job.inferred_frames))!=len(job.inferred_frames)):
                raise ValueError('Invalid inferred frame list')
            if type(job.warnings) is not list or any(not isinstance(warning,str) for warning in job.warnings):
                raise ValueError('Invalid batch warning list')
            for record in job.history:
                if not isinstance(record,dict) or set(record)!={'frame','output','cut_output','render_key','manual'}:
                    raise ValueError('Invalid revision history record')
                if type(record['frame']) is not int or record['frame']<1 or type(record['manual']) is not bool:
                    raise ValueError('Invalid revision history frame')
                if any(not isinstance(record[k],str) for k in ('output','cut_output','render_key')):
                    raise ValueError('Invalid revision history path/key')
            if type(job.enabled) is not bool or not isinstance(job.source,str) or not isinstance(job.source_hash,str):
                raise ValueError('Invalid job source/enabled state')
            if len(job.source_hash)!=64 or any(c not in '0123456789abcdef' for c in job.source_hash):
                raise ValueError('Invalid source hash')
            if job.status not in ('READY','QUEUED','RUNNING','STALE','FAILED','COMPLETED','CANCELLED','INTERRUPTED') or not isinstance(job.error,str):
                raise ValueError('Invalid job state')
            if type(job.overrides) is not dict or type(job.frames) is not dict or type(job.outputs) is not list or type(job.cut_outputs) is not list:
                raise ValueError('Invalid job settings/results')
            if type(job.render_keys) is not dict: raise ValueError('Invalid result freshness keys')
            if not isinstance(job.preflight_signature,str): raise ValueError('Invalid preflight signature')
            if (not isinstance(job.preflight_mask_sha256,str) or
                    (job.preflight_mask_sha256 and
                     (len(job.preflight_mask_sha256)!=64 or any(c not in '0123456789abcdef' for c in job.preflight_mask_sha256)))):
                raise ValueError('Invalid preflight mask hash')
            if type(job.reviews) is not dict: raise ValueError('Invalid review records')
            for key,record in job.reviews.items():
                if not isinstance(key,str) or not key.isdigit() or int(key)<1 or not isinstance(record,dict): raise ValueError('Invalid review record')
                if set(record)!={'state','config','sha256'} or record['state'] not in ('NEEDS_FIX','APPROVED'):
                    raise ValueError('Invalid review record')
                if any(not isinstance(record[k],str) or len(record[k])!=64 for k in ('config','sha256')): raise ValueError('Invalid review hashes')
            if not all(isinstance(p,str) for p in job.outputs): raise ValueError('Invalid output path')
            if not all(isinstance(p,str) for p in job.cut_outputs): raise ValueError('Invalid cut output path')
            if job.cut_outputs and len(job.cut_outputs)!=len(job.outputs): raise ValueError('Output pair count mismatch')
            self.effective(job)
            for frame in job.frames:
                if not isinstance(frame,str) or not frame.isdigit() or int(frame)<1 or type(job.frames[frame]) is not dict:
                    raise ValueError('Invalid frame override')
                self.effective(job,int(frame))

    def save(self,path):
        self.validate()
        path=PathManager.resolve(path); path.parent.mkdir(parents=True,exist_ok=True)
        data=asdict(self)
        for job in data['jobs']:
            for key in ('source',):
                try: job[key]=Path(os.path.relpath(job[key],path.parent)).as_posix()
                except ValueError: pass
            result=[]
            for output in job['outputs']:
                try: result.append(Path(os.path.relpath(output,path.parent)).as_posix())
                except ValueError: result.append(output)
            job['outputs']=result
            result=[]
            for output in job['cut_outputs']:
                if not output: result.append(''); continue
                try: result.append(Path(os.path.relpath(output,path.parent)).as_posix())
                except ValueError: result.append(output)
            job['cut_outputs']=result
            for record in job['history']:
                for key in ('output','cut_output'):
                    if record[key]:
                        try: record[key]=Path(os.path.relpath(record[key],path.parent)).as_posix()
                        except ValueError: pass
        temp=None
        try:
            with tempfile.NamedTemporaryFile('w',encoding='utf-8',dir=path.parent,delete=False) as stream:
                temp=Path(stream.name)
                json.dump({'schema_version':1,'project':data},stream,ensure_ascii=False,indent=2)
                stream.flush(); os.fsync(stream.fileno())
            temp.replace(path)
        finally:
            if temp: temp.unlink(missing_ok=True)

    @classmethod
    def load(cls,path,saved_in=None):
        """saved_in: the folder the file was written in. Files that did not move
        with the project file are found from there."""
        path=PathManager.resolve(path)
        def locate(name):
            found=(path.parent/name).resolve()
            if saved_in and not found.exists():
                before=(Path(saved_in)/name).resolve()
                if before.exists(): return str(before)
            return str(found)
        try:
            payload=json.loads(path.read_text(encoding='utf-8'))
            if set(payload) != {'schema_version','project'}: raise ValueError('Invalid project fields')
            if type(payload['schema_version']) is not int or payload['schema_version']!=1:
                raise ValueError('Unsupported project version')
            data=payload['project']
            if set(data) != {'defaults','workers','jobs'}: raise ValueError('Invalid project fields')
            defaults=asdict(EngineConfig())
            saved_defaults=data['defaults']
            if not isinstance(saved_defaults,dict) or set(saved_defaults)-set(defaults):
                raise ValueError('Invalid project defaults')
            # Add fields introduced after older project files were saved.
            migrated_defaults=defaults | saved_defaults
            jobs=[SheetJob(**row) for row in data['jobs']]
            for job in jobs:
                # Prior versions could save all preset fields at sticker scope.
                # Analysis and AI decisions are sheet-level, so migrate them out.
                for frame_key, frame_values in job.frames.items():
                    if isinstance(frame_values,dict):
                        removed=SHEET_SCOPED_CONFIG_FIELDS.intersection(frame_values)
                        for key in removed: frame_values.pop(key,None)
                        if removed:
                            job.warnings.append(f'Sticker {frame_key}: migrated sheet-only settings {", ".join(sorted(removed))}; set these on the whole sheet.')
                job.source=locate(job.source)
                job.outputs=[locate(p) for p in job.outputs]
                job.cut_outputs=[locate(p) if p else '' for p in job.cut_outputs]
                for record in job.history:
                    for key in ('output','cut_output'):
                        if record[key]: record[key]=locate(record[key])
                if job.status in ('RUNNING','QUEUED'): job.status='INTERRUPTED'
            project=cls(EngineConfig(**migrated_defaults),data['workers'],jobs)
            project.validate()
            return project
        except (KeyError,TypeError,AttributeError) as exc:
            raise ValueError('Malformed project file') from exc


def _run_sheet(source, expected_hash, output, config, frames, expected_count=0, expected_mask_sha256=''):
    if sha256_file(Path(source)) != expected_hash:
        raise ValueError('Source changed since import. Remove and re-add the sheet, then resample.')
    engine=StickerEngine(EngineConfig(**config))
    from .engine import read_color_image
    from .sheet_preflight import geometry_report
    image=read_color_image(source)
    if image is None: raise ValueError('Cannot decode source')
    if engine.config.analysis_mode=='unframed':
        rects=[]; inferred_rects=[]
        # The Engine analyzes once, requests an opted-in advisory when triggered,
        # then enforces expected count and its local fail-closed gate.
    else:
        rects,inferred_rects=engine.detect_frame_diagnostics(image)
        preflight=geometry_report(image,rects,lambda i:EngineConfig(**frames.get(str(i),config)),
                                  expected_count,inferred_rects)
        if preflight['errors']: raise ValueError('\n'.join(preflight['errors']))
    report=engine.process_sheet(source,output,frame_configs={int(k):EngineConfig(**v) for k,v in frames.items()},
                                expected_count=expected_count,expected_mask_sha256=expected_mask_sha256)
    outputs=[str(Path(output)/item['output_file']) for item in report['stickers']]
    cut_outputs=[str(Path(output)/item['cut_output_file']) for item in report['stickers']]
    failures=[v for v in StaticStickerValidator().validate_many(outputs) if not v.passed]
    if failures: raise ValueError(f'{len(failures)} stickers failed technical validation')
    VisualQaInspector().inspect_many(outputs,output)
    inferred_frames=[index for index,rect in enumerate(rects,1) if rect in set(inferred_rects)]
    warnings=[f'Sticker {index}: frame reconstructed from neighboring grid evidence; inspect before using.'
              for index in inferred_frames]
    warnings+=[f'Sticker {index}: {LEFTOVER_WARNING} ({pixels} pixels); inspect before approving.'
               for index,pixels in enumerate(report.get('analysis',{}).get('leftover_background',[]),1) if pixels]
    return {'outputs':outputs,'cut_outputs':cut_outputs,
            'inferred_frames':inferred_frames,'warnings':warnings,
            'analysis_report':report.get('analysis',{})}


def run_project(project, destination, ids=None, progress=None, should_cancel=None):
    """Run a project snapshot; return outcomes without mutating UI-owned jobs."""
    project.validate()
    selected=[j for j in project.jobs if j.enabled and (ids is None or j.id in ids)]
    if not selected: raise ValueError('Select at least one enabled sheet')
    root=PathManager.resolve(destination)
    for job in selected: PathManager.job_paths(Path(job.source).parent,root)
    root.mkdir(parents=True,exist_ok=True)
    run_id=identity()
    from collections import deque
    queue=deque(selected); outcomes={}; futures={}
    capacity=min(project.workers,len(selected))
    manifest=root/f'run-{run_id}.json'

    def checkpoint():
        temporary=None
        try:
            with tempfile.NamedTemporaryFile('w',encoding='utf-8',dir=root,delete=False) as stream:
                temporary=Path(stream.name)
                json.dump(outcomes,stream,ensure_ascii=False,indent=2)
                stream.flush(); os.fsync(stream.fileno())
            temporary.replace(manifest)
        finally:
            if temporary: temporary.unlink(missing_ok=True)

    def publish(job_id,outcome):
        outcomes[job_id]=outcome; checkpoint()
        message=outcome['error'] or 'Technical checks passed; visual review required'
        if outcome.get('inferred_frames'):
            indexes=', '.join(f'{index:02d}' for index in outcome['inferred_frames'])
            message=f'Completed; inspect reconstructed frame(s): {indexes}. Visual review required.'
        if progress: progress(job_id,outcome['status'],message)

    for job in selected:
        if progress: progress(job.id,'QUEUED','Waiting for a worker')
    with ProcessPoolExecutor(max_workers=capacity,mp_context=mp.get_context('spawn')) as pool:
        while queue or futures:
            if should_cancel and should_cancel():
                while queue:
                    publish(queue.popleft().id,dict(status='CANCELLED',error='Cancelled before starting; use Resume pending',outputs=[]))
            while queue and len(futures)<capacity:
                if should_cancel and should_cancel(): break
                job=queue.popleft()
                config=project.effective(job)
                frames={k:asdict(project.effective(job,int(k))) for k in job.frames}
                output=root/job.id/run_id
                try:
                    future=pool.submit(_run_sheet,job.source,job.source_hash,str(output),asdict(config),frames,
                                       job.expected_count,job.preflight_mask_sha256)
                    futures[future]=job.id
                    if progress: progress(job.id,'RUNNING','Processing sheet; cancellation waits for this sheet to finish safely')
                except Exception as exc:
                    publish(job.id,dict(status='FAILED',error=str(exc),outputs=[]))
            if not futures: continue
            done,_=wait(futures,timeout=.2,return_when=FIRST_COMPLETED)
            for future in done:
                job_id=futures.pop(future)
                try:
                    paired=future.result(); outputs=paired['outputs']; cut_outputs=paired['cut_outputs']
                    job=project.job(job_id)
                    outcome=dict(status='COMPLETED',error='',outputs=outputs,cut_outputs=cut_outputs,
                                 inferred_frames=paired.get('inferred_frames',[]),warnings=paired.get('warnings',[]),
                                 analysis_report=paired.get('analysis_report',{}),
                                 render_keys={str(i):project.render_key(job,i) for i in range(1,len(outputs)+1)})
                except Exception as exc:
                    outcome=dict(status='FAILED',error=str(exc),outputs=[],
                                 analysis_report=deepcopy(getattr(exc,'analysis_report',{})))
                    if 'OpenRouter review failed:' in str(exc):
                        outcome['analysis_report'].setdefault('ai_review',
                            {'status':'failed','mode':'on','warning':str(exc)})
                publish(job_id,outcome)
    return outcomes
