import json
from pathlib import Path
from unittest.mock import patch
import pytest
from line_sticker_pipeline.openrouter_client import should_invoke, load_local_settings, review_sheet


@pytest.mark.parametrize('mode,signals,expected', [
    ('off', {}, False),
    ('off', {'local_status':'uncertain_background'}, False),
    ('on', {}, True),
    ('auto', {'local_status':'ok'}, False),
    ('auto', {'local_status':'uncertain_background'}, True),
    ('auto', {'local_status':'ok','uniformity':.89}, True),
    ('auto', {'local_status':'ok','inferred':True}, True),
    ('auto', {'local_status':'ok','ambiguous_pixels':500}, True),
])
def test_openrouter_mode_policy(mode, signals, expected):
    assert should_invoke(mode, **signals) is expected


def test_invalid_mode_is_rejected():
    with pytest.raises(ValueError):
        should_invoke('sometimes', local_status='ok')


def test_key_of_another_program_in_the_environment_is_never_used(tmp_path):
    path = tmp_path / 'openrouter.toml'
    path.write_text('api_key = ""\nmodel = "vendor/vision-model"\n', encoding='utf-8')
    with patch.dict('os.environ', {'OPENROUTER_API_KEY':'test-secret'}):
        with pytest.raises(ValueError, match='API key'):
            load_local_settings(path)
        path.write_text('api_key = "own-key"\nmodel = "vendor/vision-model"\n', encoding='utf-8')
        assert load_local_settings(path) == {'api_key':'own-key','model':'vendor/vision-model'}


def test_review_request_is_advisory_and_never_mutates_image(tmp_path):
    import cv2
    import numpy as np
    import line_sticker_pipeline.openrouter_client as client
    path=tmp_path/'sheet.png'; cv2.imwrite(str(path), np.full((40,60,3),(0,0,255),np.uint8))
    settings=tmp_path/'openrouter.toml'; settings.write_text('api_key="secret"\nmodel="test/vision"\n',encoding='utf-8')
    class Response:
        def __enter__(self): return self
        def __exit__(self,*args): return False
        def read(self): return json.dumps({'choices':[{'message':{'content':'{"count": 1}'}}],
                                           'usage':{'prompt_tokens':10,'completion_tokens':5,
                                                    'total_tokens':15,'cost':0.001}}).encode()
    with patch.object(client,'urlopen',return_value=Response()) as request:
        result=review_sheet(path,'on',settings)
    assert result['status']=='advisory' and result['pixels_changed']==0
    assert result['response']=='{"count": 1}'
    assert result['usage']['total_tokens']==15
    assert result['usage']['cost']==0.001
    assert result['latency_seconds'] >= 0
    assert request.call_args.kwargs['timeout']==45


def test_auto_reviews_uncertain_sheet_before_failing_closed(tmp_path, monkeypatch):
    import numpy as np
    import line_sticker_pipeline.engine as engine_module
    import line_sticker_pipeline.unframed_detection as detector
    import line_sticker_pipeline.openrouter_client as client
    monkeypatch.setattr(engine_module, 'read_color_image', lambda _: np.zeros((40,60,3),np.uint8))
    monkeypatch.setattr(detector, 'detect_unframed_regions',
                        lambda *_, **__: ([],[],{'status':'uncertain_background','uniformity':.2}))
    monkeypatch.setattr(client, 'review_sheet', lambda *_: {'status':'advisory','response':'count unclear'})
    engine=engine_module.StickerEngine(engine_module.EngineConfig(analysis_mode='unframed',ai_mode='auto'))
    with pytest.raises(ValueError, match='OpenRouter advisory: count unclear'):
        engine.process_sheet('ignored.png',tmp_path/'out')


def _make_engine_test_sheet(tmp_path, monkeypatch, *, mode, uniformity=1.0, review):
    import numpy as np
    from PIL import Image
    import cv2
    import line_sticker_pipeline.engine as engine_module
    import line_sticker_pipeline.unframed_detection as detector
    import line_sticker_pipeline.openrouter_client as client

    path = tmp_path / f'{mode}.png'
    Image.new('RGB', (80, 80), 'white').save(path)
    monkeypatch.setattr(detector, 'detect_unframed_regions', lambda *_, **__: (
        [(0, 0, 80, 80)], [np.full((80, 80), 255, np.uint8)],
        {'status': 'ok', 'uniformity': uniformity, 'overlap': False,
         'ambiguous_background_pixels': 0}))
    monkeypatch.setattr(client, 'review_sheet', review)
    engine = engine_module.StickerEngine(engine_module.EngineConfig(
        analysis_mode='unframed', ai_mode=mode, output_mode='frame_crop'))
    return path, engine


def test_ai_off_does_not_call_provider_in_engine(tmp_path, monkeypatch):
    calls = []
    path, engine = _make_engine_test_sheet(
        tmp_path, monkeypatch, mode='off',
        review=lambda *args: calls.append(args))
    engine.process_sheet(path, tmp_path/'off-output')
    assert calls == []


def test_ai_on_provider_failure_fails_closed(tmp_path, monkeypatch):
    def fail(*_):
        raise RuntimeError('provider unavailable')
    path, engine = _make_engine_test_sheet(tmp_path, monkeypatch, mode='on', review=fail)
    with pytest.raises(ValueError, match='OpenRouter review failed: provider unavailable'):
        engine.process_sheet(path, tmp_path/'on-output')


def test_ai_auto_provider_failure_keeps_local_result_and_records_warning(tmp_path, monkeypatch):
    def fail(*_):
        raise RuntimeError('provider unavailable')
    path, engine = _make_engine_test_sheet(
        tmp_path, monkeypatch, mode='auto', uniformity=.5, review=fail)
    report = engine.process_sheet(path, tmp_path/'auto-output')
    assert report['analysis']['ai_review']['status'] == 'unavailable'
    assert 'provider unavailable' in report['analysis']['ai_review']['warning']
    assert report['stickers_exported'] == 1
