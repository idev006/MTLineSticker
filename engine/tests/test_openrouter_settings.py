"""OpenRouter settings window: storage in the program's own .env, checks, and the run gate. No network."""
import io
import json
import threading
from urllib.error import HTTPError, URLError

import pytest

pytest.importorskip('PySide6')
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QDialog, QLineEdit, QMessageBox

from line_sticker_pipeline import openrouter_client as client
from line_sticker_pipeline.openrouter_ui import OpenRouterDialog
from line_sticker_pipeline.thai_ui import thai_message

KEY='sk-or-v1-abcdefgh1234'


def model(name,inputs=('text','image'),outputs=('text',),**more):
    return {'id':name,'architecture':{'input_modalities':list(inputs),'output_modalities':list(outputs)},
            'pricing':{'prompt':'0.0000003','completion':'0.0000025'},**more}


MODELS=[model('a/vision'),model('a/text',('text',)),model('a/vision:batch'),model('~a/latest'),
        model('b/draw',outputs=('text','image')),model('c/free:free',expiration_date='2027-01-31')]


@pytest.fixture
def app(): return QApplication.instance() or QApplication([])


def wait_for(condition,limit=3000):
    loop=QDialog(); timer=QTimer(); timer.timeout.connect(lambda:condition() and loop.accept()); timer.start(10)
    QTimer.singleShot(limit,loop.reject); assert loop.exec()==QDialog.Accepted,'timed out'
    timer.stop()


def test_saved_settings_are_used_before_the_old_file(isolated_openrouter_settings):
    user,legacy=isolated_openrouter_settings
    assert client.load_local_settings()=={'api_key':'test-only','model':'test/vision'}
    client.save_settings(f'  {KEY}\n',' google/x ')
    assert client.load_local_settings()=={'api_key':KEY,'model':'google/x'}
    assert legacy.is_file() and [p.name for p in user.parent.iterdir()]==['.env']


def test_real_location_is_the_program_folder_whatever_the_current_folder(monkeypatch,tmp_path):
    monkeypatch.undo(); monkeypatch.chdir(tmp_path); (tmp_path/'.env').write_text(f'OPENROUTER_API_KEY={KEY}\n')
    from line_sticker_pipeline.paths import PathManager
    assert client.settings_path()==PathManager.application_root().resolve()/'.env'


def test_key_file_is_ignored_by_git_and_the_example_has_no_key():
    from line_sticker_pipeline.paths import PathManager
    root=PathManager.application_root(); rules=(root/'.gitignore').read_text(encoding='utf-8').splitlines()
    assert {'.env','.env.*','openrouter.toml'}<=set(rules)
    assert 'OPENROUTER_API_KEY=' in (root/'.env.example').read_text(encoding='utf-8').splitlines()


def test_own_env_wins_over_a_windows_variable(monkeypatch,isolated_openrouter_settings):
    user,legacy=isolated_openrouter_settings; legacy.unlink()
    monkeypatch.setenv('OPENROUTER_API_KEY','other-program'); monkeypatch.setenv('OPENROUTER_MODEL','other/model')
    with pytest.raises(ValueError,match='not set up'): client.load_local_settings()
    user.write_text('OPENROUTER_API_KEY=\nOPENROUTER_MODEL=a/b\n',encoding='utf-8')
    with pytest.raises(ValueError,match='API key'): client.load_local_settings()
    client.save_settings(KEY,'a/b'); assert client.load_local_settings()=={'api_key':KEY,'model':'a/b'}


@pytest.mark.parametrize('text',[f'OPENROUTER_API_KEY={KEY}\nOPENROUTER_MODEL=a/b',
    f'\ufeffexport OPENROUTER_API_KEY = "{KEY}"  # mine\r\nOPENROUTER_MODEL=\'a/b\'\r\n',
    f'# OPENROUTER_API_KEY=old\nOPENROUTER_API_KEY={KEY} # mine\nOPENROUTER_MODEL=a/b\n'])
def test_common_env_spellings_are_read(text,isolated_openrouter_settings):
    isolated_openrouter_settings[0].write_text(text,encoding='utf-8',newline='')
    assert client.load_local_settings()=={'api_key':KEY,'model':'a/b'}


def test_saving_and_deleting_keep_other_lines_and_do_not_revive_the_old_key(isolated_openrouter_settings):
    user,legacy=isolated_openrouter_settings
    user.write_text('# note\nOTHER=1\nOPENROUTER_API_KEY=old\n',encoding='utf-8')
    client.save_settings(KEY,'a/b')
    assert user.read_text(encoding='utf-8')==f'# note\nOTHER=1\nOPENROUTER_API_KEY={KEY}\nOPENROUTER_MODEL=a/b\n'
    client.delete_settings()
    assert legacy.is_file() and client.saved_values()=={'api_key':'','model':''}
    assert 'OTHER=1' in user.read_text(encoding='utf-8') and KEY not in user.read_text(encoding='utf-8')


def test_unreadable_env_is_not_overwritten(isolated_openrouter_settings):
    user=isolated_openrouter_settings[0]; user.write_bytes(b'OTHER=\xff\xfe\n')
    assert client.saved_values()=={'api_key':'','model':''}
    with pytest.raises(ValueError): client.save_settings(KEY,'a/b')
    assert user.read_bytes()==b'OTHER=\xff\xfe\n'


@pytest.mark.parametrize('key,name',[('','a/b'),('two words','a/b'),('กุญแจ','a/b'),(KEY,''),(KEY,'no-slash'),(KEY,'a/b c')])
def test_bad_values_are_refused_in_thai(key,name,isolated_openrouter_settings):
    with pytest.raises(ValueError) as caught: client.save_settings(key,name)
    assert thai_message(str(caught.value))!=str(caught.value)
    assert not isolated_openrouter_settings[0].exists()


@pytest.mark.parametrize('failure',[HTTPError('u',code,'x',{},io.BytesIO(b'')) for code in (401,402,404,429,500)]+[URLError('offline'),TimeoutError()])
def test_service_failures_have_plain_thai_text(failure,monkeypatch):
    def fail(*a,**k): raise failure
    monkeypatch.setattr(client,'urlopen',fail)
    with pytest.raises(ValueError) as caught: client.check_connection(KEY)
    text=thai_message(str(caught.value)); assert text!=str(caught.value) and KEY not in text


def answer(monkeypatch,payload):
    class Response(io.BytesIO):
        def __enter__(self): return self
        def __exit__(self,*a): return False
    sent=[]
    def opened(request,timeout):
        sent.append(request); body=payload[request.full_url.rsplit('/',1)[-1]]
        return Response(json.dumps(body).encode())
    monkeypatch.setattr(client,'urlopen',opened); return sent


def test_connection_check_sends_key_only_to_the_key_check(monkeypatch):
    sent=answer(monkeypatch,{'key':{'data':{'limit_remaining':4.5,'is_free_tier':False}},'models':{'data':MODELS}})
    result=client.check_connection(KEY)
    assert result['limit_remaining']==4.5 and len(result['models'])==len(MODELS)
    assert [r.has_header('Authorization') for r in sent]==[True,False] and all(r.data is None for r in sent)


@pytest.mark.parametrize('body',[{'error':{'message':'no'}},{'choices':[]},{'choices':[{'message':{'content':None}}]}])
def test_error_or_empty_review_is_not_shown_as_advice(body,tmp_path,monkeypatch):
    import cv2
    import numpy as np
    path=tmp_path/'s.png'; cv2.imwrite(str(path),np.zeros((20,20,3),np.uint8))
    answer(monkeypatch,{'completions':body})
    with pytest.raises(ValueError): client.review_sheet(path,'on')


def test_dialog_never_shows_the_saved_key_and_keeps_it_when_blank(app,monkeypatch,isolated_openrouter_settings):
    client.save_settings(KEY,'a/vision'); isolated_openrouter_settings[1].unlink()
    d=OpenRouterDialog()
    assert d.key.text()=='' and d.key.placeholderText().count('1234')==1 and KEY not in d.key.placeholderText()
    assert d.key.echoMode()==QLineEdit.Password
    d.model.setCurrentText('c/free:free'); d.save()
    assert client.load_local_settings()=={'api_key':KEY,'model':'c/free:free'} and d.result()==QDialog.Accepted


@pytest.mark.parametrize('choice,left',[(QMessageBox.Yes,False),(QMessageBox.No,True)])
def test_old_key_file_is_removed_only_when_confirmed(choice,left,app,monkeypatch,isolated_openrouter_settings):
    monkeypatch.setattr(QMessageBox,'question',lambda *a:choice)
    d=OpenRouterDialog(); d.save()
    assert isolated_openrouter_settings[1].is_file() is left
    assert client.load_local_settings()=={'api_key':'test-only','model':'test/vision'}


def test_model_list_offers_only_usable_models_and_explains_the_rest(app):
    d=OpenRouterDialog(); d.use_models(MODELS)
    assert [d.model.itemText(i) for i in range(d.model.count())]==['a/vision','c/free:free']
    assert d.model.currentText()=='test/vision' and 'เลิกให้บริการแล้ว' in d.model_info.text()
    d.model.setCurrentText('a/text'); assert 'อ่านภาพไม่ได้' in d.model_info.text()
    d.model.setCurrentText('c/free:free'); assert '$0.30' in d.model_info.text() and '2027-01-31' in d.model_info.text()


def test_connection_test_reports_a_retired_model(app,monkeypatch):
    seen=[]
    def check(key): seen.append((key,threading.current_thread() is threading.main_thread())); return {'limit_remaining':None,'is_free_tier':False,'models':MODELS}
    monkeypatch.setattr(client,'check_connection',check)
    d=OpenRouterDialog(); d.key.setText(KEY); d.test(); assert not d.test_button.isEnabled()
    wait_for(lambda:d.worker is None)
    assert seen==[(KEY,False)] and 'ไม่มีโมเดล test/vision แล้ว' in d.status.text() and d.test_button.isEnabled()
    d.model.setCurrentText('a/vision'); d.test(); wait_for(lambda:d.worker is None)
    assert d.status.text().startswith('พร้อมใช้')


def test_closing_during_a_request_is_safe(app,monkeypatch):
    from line_sticker_pipeline import openrouter_ui
    release=threading.Event()
    monkeypatch.setattr(client,'list_models',lambda:release.wait(3) and MODELS)
    d=OpenRouterDialog(); d.load_models(); d.reject(); del d; release.set()
    wait_for(lambda:not openrouter_ui._requests[-1].thread_.is_alive())


def test_ai_run_without_setup_offers_settings_and_stops(app,monkeypatch,isolated_openrouter_settings):
    from line_sticker_pipeline.batch_ui import BatchWindow
    isolated_openrouter_settings[1].unlink(); w=BatchWindow(); asked=[]; opened=[]
    monkeypatch.setattr(QMessageBox,'question',lambda *a:asked.append(a[1:3]) or QMessageBox.No)
    monkeypatch.setattr(w,'open_openrouter_settings',lambda:opened.append(1) or bool(client.save_settings(KEY,'a/vision')))
    assert not w.openrouter_ready() and not opened and 'ยังไม่ได้ตั้งค่า OpenRouter' in asked[0][0]
    monkeypatch.setattr(QMessageBox,'question',lambda *a:QMessageBox.Yes)
    assert w.openrouter_ready() and opened==[1]


def test_settings_button_opens_the_window(app,monkeypatch):
    from line_sticker_pipeline.batch_ui import BatchWindow
    shown=[]; monkeypatch.setattr(OpenRouterDialog,'exec',lambda d:shown.append(d.windowTitle()) or QDialog.Rejected)
    w=BatchWindow(); assert w.default_form.openrouter_button.isEnabled()
    w.default_form.openrouter_button.click(); assert shown==['ตั้งค่า OpenRouter']


def test_broken_ipv6_does_not_delay_the_request(monkeypatch):
    import socket
    tried=[]
    class Fake:
        def __init__(self,family,*_): self.family=family; self.timeouts=[]
        def settimeout(self,value): self.timeouts.append(value)
        def connect(self,target): tried.append(target); assert self.timeouts==[client.CONNECT_SECONDS]
        def close(self): pass
    rows=[(socket.AF_INET6,1,6,'','v6'),(socket.AF_INET,1,6,'','v4')]
    monkeypatch.setattr(client.socket,'getaddrinfo',lambda *a,**k:rows); monkeypatch.setattr(client.socket,'socket',Fake)
    connection=client._connect(('openrouter.ai',443),45)
    assert tried==['v4'] and connection.timeouts==[client.CONNECT_SECONDS,45]


def test_requests_use_the_quick_connection(monkeypatch):
    from urllib.request import Request
    def refuse(address,timeout,source_address=None): raise ConnectionRefusedError(address[0])
    monkeypatch.setattr(client,'_connect',refuse)
    with pytest.raises(URLError,match='example.invalid'): client.urlopen(Request('https://example.invalid/'),2)


def test_program_exits_cleanly_after_using_the_window(tmp_path):
    """Runs apart from pytest: the crash this guards against came at interpreter shutdown."""
    import subprocess, sys
    script="""
import sys
from pathlib import Path
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from line_sticker_pipeline import app_settings, batch_ui, openrouter_client as c
app_settings.settings_file=lambda:Path(sys.argv[1]); app_settings.old_values=dict
c.saved_values=lambda:{'api_key':'k','model':'a/b'}
c.list_models=lambda:[{'id':f'p/model-{i}','architecture':{'input_modalities':['image'],'output_modalities':['text']}} for i in range(250)]
def main():
    app=QApplication([]); w=batch_ui.BatchWindow(); w.show(); left=[6]
    def cycle():
        left[0]-=1
        if left[0]<0: w.close(); return
        QTimer.singleShot(0,use); w.open_openrouter_settings(); QTimer.singleShot(0,cycle)
    def use():
        d=app.activeModalWidget(); d.load_models()
        if left[0]==3: d.reject(); return
        def poll(): QTimer.singleShot(5,poll) if d.worker else d.reject()
        poll()
    QTimer.singleShot(0,cycle); code=app.exec()
    from line_sticker_pipeline.openrouter_ui import OpenRouterDialog
    print('dialogs left:',len(w.findChildren(OpenRouterDialog))); return code
sys.exit(main())
"""
    result=subprocess.run([sys.executable,'-c',script,str(tmp_path/'s.ini')],capture_output=True,text=True,timeout=60)
    assert result.returncode==0,result.stderr
    assert 'dialogs left: 0' in result.stdout
