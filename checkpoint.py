import datetime, pathlib, os, html, json, sys
P=pathlib.Path
def atomic(path,data):
    tmp=P(str(path)+'.tmp')
    tmp.write_text(data)
    os.replace(tmp,path)
def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
def status(**kw):
    s=json.loads(P('status.json').read_text()) if P('status.json').exists() else {}
    s.update(kw,utc=utc())
    body=json.dumps(s,indent=2)+'\n'
    atomic('status.json',body)
    atomic('progress.html','<!doctype html><meta charset=utf-8><title>Survey progress</title><style>body{font:17px system-ui;margin:6%;color:#183548}pre{white-space:pre-wrap;overflow-wrap:anywhere}</style><h1>TESS nearby galaxy survey</h1><pre>'+html.escape(body)+'</pre>')
