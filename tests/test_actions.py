import pytest
from actionpilot import db
from actionpilot.actions import execute_action, calculate
from actionpilot.agent import validate_plan
@pytest.fixture(autouse=True)
def storage(tmp_path):
    token=db.SESSION_DB.set(tmp_path/'test.db'); db.init_db(); yield; db.SESSION_DB.reset(token)
def test_tasks():
    assert 'Created' in execute_action('create_task',{'title':'Study'})
    execute_action('complete_task',{'task_id':1}); assert db.get_task(1)['status']=='completed'
    with pytest.raises(ValueError): execute_action('delete_task',{'task_id':1})
    execute_action('delete_task',{'task_id':1},confirmed=True); assert db.get_task(1) is None
    assert any('FAILED' in r['details'] for r in db.get_recent_activity())
def test_files(tmp_path):
    w=tmp_path/'files'; execute_action('create_note',{'filename':'test','content':'hello'},workspace=w)
    assert execute_action('read_file',{'filename':'test.md'},workspace=w)=='hello'
    with pytest.raises(FileExistsError): execute_action('create_note',{'filename':'test','content':'other'},workspace=w)
    with pytest.raises(ValueError): execute_action('delete_file',{'filename':'test.md'},workspace=w)
    execute_action('delete_file',{'filename':'test.md'},confirmed=True,workspace=w); assert not (w/'test.md').exists()
def test_validation():
    for name,args in [('shell',{}),('read_file',{'filename':'../secret'}),('create_task',{'title':5}),('delete_task',{'task_id':True})]:
        with pytest.raises(ValueError): execute_action(name,args)
def test_math():
    assert calculate('2*(3+4)')==14
    with pytest.raises(ValueError): calculate('__import__("os")')
    with pytest.raises(ValueError): calculate('2**1000')
def test_plan():
    p={'message':'test','actions':[{'name':'calculate','arguments':{'expression':'2+2'}},{'name':'list_tasks','arguments':{}}]}; assert validate_plan(p)==p
    p['actions'].append({'name':'shell','arguments':{}})
    with pytest.raises(ValueError): validate_plan(p)
def test_weather_mock(monkeypatch):
    import io
    monkeypatch.setattr('urllib.request.urlopen',lambda *a,**k:io.BytesIO(b'{"current":{"temperature_2m":70},"current_units":{"temperature_2m":"F"}}'))
    assert '70' in execute_action('weather',{'latitude':34.0,'longitude':-118.0})

def test_weather_planner_retry(monkeypatch):
    import json
    from types import SimpleNamespace
    from actionpilot.agent import ActionPilot
    agent=ActionPilot.__new__(ActionPilot); agent.model='test'
    expected={'message':'Weather lookup','actions':[{'name':'weather','arguments':{'latitude':34.05,'longitude':-118.24}}]}
    replies=iter([{'message':'I can retrieve weather','actions':[]},expected])
    def create(**kwargs):
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(next(replies))))])
    agent.client=SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    assert agent.plan('Get current weather at latitude 34.05 and longitude -118.24.')==expected
