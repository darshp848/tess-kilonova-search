import json
from contextlib import nullcontext
from email.utils import formatdate
from pathlib import Path
from unittest.mock import Mock

import pytest
import requests

import stage
from acquisition import transfer as t
from acquisition.bench import fixture, setup


def response(status=206, body=(b'abcd',), **headers):
    r = requests.Response()
    r.status_code = status
    r.headers.update({'Content-Range':'bytes 0-3/10','ETag':'"v1"',**headers})
    r._content_consumed = True
    r.iter_content = Mock(return_value=body)
    return r


@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    clock = Mock()
    clock.time.return_value = 1000
    def advance(seconds):
        clock.time.return_value += seconds
    clock.sleep.side_effect = advance
    monkeypatch.setattr(t,'time',clock)
    monkeypatch.setattr(t.random,'uniform',lambda *_:0)
    monkeypatch.setattr(t,'connection_slot',lambda _:nullcontext())
    monkeypatch.setattr(requests.Session,'get',Mock())
    return t.Transfers(Path('deadline'))


@pytest.mark.parametrize('status,headers',[
    (200,{}),(302,{}),(206,{'Content-Range':'bytes 0-3/*'}),
    (206,{'Content-Range':'bytes 1-4/10'}),(206,{'Content-Range':'bytes 0-3/3'}),
    (206,{'Content-Range':'bytes 0-3/10junk'}),(206,{'Content-Range':'bytes 0-2/10'}),
    (206,{'Content-Length':'5'}),(206,{'Content-Encoding':'gzip'})])
def test_reject_before_read(client,status,headers):
    r=response(status,**headers)
    client.session().get.return_value=r
    with pytest.raises(ValueError):
        client.fetch('fixture',4)
    r.iter_content.assert_not_called()


@pytest.mark.parametrize('status',[403,404,412,416])
def test_permanent(client,status):
    get=client.session().get
    get.return_value=response(status)
    with pytest.raises(requests.HTTPError):
        client.fetch('fixture',4)
    assert get.call_count==1


def test_backoff(client):
    get=client.session().get
    get.side_effect=[response(503,**{'Retry-After':'8'}),
                     response(429,**{'Retry-After':formatdate(1030,usegmt=True)}),
                     response(502,**{'Retry-After':'invalid'}),response(503)]
    with pytest.raises(requests.HTTPError):
        client.fetch('fixture',4)
    assert get.call_count==4
    assert [x.args[0] for x in t.time.sleep.call_args_list]==[8,22,45]
    assert client.deadline()==1195


def test_long_pause_survives_restart(client):
    get=client.session().get
    get.return_value=response(503,**{'Retry-After':'3600'})
    for c in (client,t.Transfers(client.path)):
        with pytest.raises(TimeoutError):
            c.fetch('fixture',4)
    assert get.call_count==1
    t.time.sleep.assert_not_called()


@pytest.mark.parametrize('tag',['"v1"','W/"v1"',''])
def test_short(client,tag):
    get=client.session().get
    strong=tag=='"v1"'
    get.side_effect=[response(body=[b'ab'],ETag=tag),
                     response(body=[b'cd'],**{'Content-Range':'bytes 2-3/10'}) if strong else response()]
    assert client.fetch('fixture',4)==b'abcd'
    headers=get.call_args.kwargs['headers']
    assert headers['Range']==('bytes=2-3' if strong else 'bytes=0-3')
    assert headers.get('If-Match')==('"v1"' if strong else None)


@pytest.mark.parametrize('headers',[{'ETag':'"v2"'},{'Content-Range':'bytes 2-3/11'}])
def test_changed(client,headers):
    def broken():
        yield b'ab'
        raise requests.ConnectionError()
    client.session().get.side_effect=[response(body=broken()),
        response(body=[b'cd'],**{'Content-Range':'bytes 2-3/10',**headers})]
    with pytest.raises(ValueError):
        client.fetch('fixture',4)


def test_overrun(client):
    client.session().get.return_value=response(body=[b'abcde'])
    with pytest.raises(ValueError):
        client.fetch('fixture',4)


def test_stage_restart(client,monkeypatch):
    names,m=setup(3)
    monkeypatch.setattr(stage,'positions',lambda *_:m)
    monkeypatch.setattr(stage,'samples',lambda *_:names)
    monkeypatch.setattr(stage,'url',lambda n:n)
    data=fixture()
    calls=[]
    def fetch(self,n):
        calls.append(n)
        if n==names[0]:
            raise TimeoutError()
        return data
    monkeypatch.setattr(t.Transfers,'fetch',fetch)
    root=Path('cache/35_1-1')
    with pytest.raises(TimeoutError):
        stage.stage(35,'1-1')
    assert not (root/'ready').exists()
    assert sorted(calls)==names[:2]
    assert (root/(names[1]+'.json')).exists()
    calls.clear()
    def succeed(self,n):
        calls.append(n)
        return data
    monkeypatch.setattr(t.Transfers,'fetch',succeed)
    stage.stage(35,'1-1')
    assert sorted(calls)==names[::2]
    assert json.loads((root/'ready').read_text())==names
    (root/'ready').unlink()
    (root/(names[0]+'.json')).write_text('{')
    (root/(names[1]+'.npy')).write_bytes(b'bad')
    calls.clear()
    stage.stage(35,'1-1')
    assert sorted(calls)==names[:2]
