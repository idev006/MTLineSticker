import json
from pathlib import Path
import pytest
from test_mask_editor import sample
from line_sticker_pipeline.batch_project import BatchProject
from line_sticker_pipeline.mask_editor import MaskSession
from line_sticker_pipeline.review_export import export_reviewed

def test_review_export_lifecycle(tmp_path):
    path,_=sample(tmp_path); p=BatchProject(); p.add_files([path]); j=p.jobs[0]; j.status='COMPLETED'; j.outputs=[str(path),str(path)]; j.cut_outputs=[str(path),str(path)]
    with pytest.raises(ValueError,match='review required'): export_reviewed(p,tmp_path/'exports')
    for i in (1,2): p.set_review(j.id,i,'APPROVED')
    p.save(tmp_path/'project.json'); p=BatchProject.load(tmp_path/'project.json'); j=p.jobs[0]
    out=export_reviewed(p,tmp_path/'exports')
    assert (out/'stickers-370x320'/'01.png').read_bytes()==path.read_bytes()
    assert (out/'stickers-cut'/'01.png').read_bytes()==path.read_bytes()
    assert len(json.loads((out/'manifest.json').read_text())['items'])==2
    s=MaskSession(path); s.select(70,70,0); s.erase_selection(); revised=s.save()
    p.apply_manual_edit(j.id,1,str(path),revised)
    assert p.review_state(j,1)=='UNREVIEWED' and p.review_state(j,2)=='APPROVED'
    with pytest.raises(ValueError): export_reviewed(p,tmp_path/'exports')
    p.set_review(j.id,1,'APPROVED'); new=export_reviewed(p,tmp_path/'exports')
    assert (new/'stickers-370x320'/'01.png').read_bytes()==Path(revised).read_bytes() and out.exists()
    p.update([j.id],{'bg_tolerance':66},frame=1); j=p.job(j.id)
    assert p.review_state(j,1)=='UNREVIEWED'
    p.set_review(j.id,1,'NEEDS_FIX')
    with pytest.raises(ValueError): export_reviewed(p,tmp_path/'exports')


@pytest.mark.parametrize('status',['FAILED','STALE','CANCELLED','INTERRUPTED'])
def test_review_export_rejects_previous_approved_results(tmp_path,status):
    path,_=sample(tmp_path); project=BatchProject(); project.add_files([path]); job=project.jobs[0]
    job.status='COMPLETED'; job.outputs=[str(path)]; job.cut_outputs=[str(path)]
    project.set_review(job.id,1,'APPROVED')
    assert project.review_state(job,1)=='APPROVED'
    job.status=status
    with pytest.raises(ValueError,match=f'current run is {status}'):
        export_reviewed(project,tmp_path/'exports')
    assert not (tmp_path/'exports').exists()
