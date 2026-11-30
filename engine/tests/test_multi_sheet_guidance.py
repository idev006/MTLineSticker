from copy import deepcopy
from PIL import Image, ImageDraw
from line_sticker_pipeline.config import StudioConfig
from line_sticker_pipeline.guidance_service import GuidanceSession
from line_sticker_pipeline.guidance_catalog import describe_sheets
from line_sticker_pipeline.scanner import scan_folder
from line_sticker_pipeline.parallel import ParallelBatchRunner


def sheets(tmp_path):
    root=tmp_path/'input'
    paths=[]
    for name,color in [('green',(100,210,130)),('pink',(230,100,170))]:
        path=root/name/'sheet.png'; path.parent.mkdir(parents=True)
        im=Image.new('RGB',(300,280),color)
        d=ImageDraw.Draw(im); d.rectangle((10,10,280,260),outline='black',width=4)
        d.rectangle((70,70,210,210),outline='white',width=10)
        im.save(path); paths.append(path)
    return root,paths


def test_two_color_parallel_matches_individual_and_preset(tmp_path):
    root,paths=sheets(tmp_path)
    settings=StudioConfig()
    for path in paths:
        session=GuidanceSession(path,settings.engine)
        session.add(1,100,100,scope='sheet')
        settings.engine=session.config
    settings.save(tmp_path/'preset.json')
    config=StudioConfig.load(tmp_path/'preset.json').engine
    combined=ParallelBatchRunner(config,workers=2).run(paths,tmp_path/'batch')
    for i,path in enumerate(paths):
        local=deepcopy(config)
        sha=GuidanceSession(path,local).sha256
        local.background_guidance=[p for p in local.background_guidance if p['source_sha256']==sha]
        single=ParallelBatchRunner(local,workers=1).run([path],tmp_path/f'single{i}')[0]
        assert combined[i]['stickers'][0]['sha256']==single['stickers'][0]['sha256']
    inventory=describe_sheets(scan_folder(root,True,0),config,root)
    assert [r['state'] for r in inventory['sheets']]==['SAMPLED','SAMPLED']
    assert inventory['sheets'][0]['colors'] != inventory['sheets'][1]['colors']
    assert len({r['display'] for r in inventory['sheets']})==2


def test_undo_clear_never_remove_other_sheet(tmp_path):
    _,paths=sheets(tmp_path)
    first=GuidanceSession(paths[0],StudioConfig().engine); first.add(1,100,100)
    second=GuidanceSession(paths[1],first.config); second.add(1,100,100)
    edit=GuidanceSession(paths[0],second.config)
    edit.undo()
    assert edit.config.background_guidance==second.config.background_guidance[1:]
    edit.undo()
    edit.clear(1)
    assert len(edit.config.background_guidance)==1


def test_catalog_auto_batch_stale_and_absent(tmp_path):
    root,paths=sheets(tmp_path)
    config=StudioConfig().engine
    scanned=scan_folder(root,True,0)
    assert all(r['state']=='AUTO' for r in describe_sheets(scanned,config,root)['sheets'])
    session=GuidanceSession(paths[0],config); session.add(1,100,100,scope='batch')
    assert all(r['state']=='REVIEW' for r in describe_sheets(scanned,session.config,root)['sheets'])
    session.config.background_guidance[0]['scope']='frame'
    session.config.inner_border_crop+=1
    assert describe_sheets(scanned,session.config,root)['sheets'][0]['state']=='REVIEW'
    assert describe_sheets(scanned[1:],session.config,root)['unmatched_sources']==1
