"""From repository root: .venv/bin/python -m acquisition.bench"""
import contextlib
import hashlib
import io
import json
import socket
import statistics
import subprocess
import tempfile
import threading
import time
import types
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

import stage
from acquisition.transfer import SPAN


def fixture():
    h = stage.fits.ImageHDU(stage.np.arange(2078*2136, dtype="f").reshape(2078, 2136))
    h.header.update(CAMERA=1, CCD=1, TSTART=1., TSTOP=2., DQUALITY=0)
    f = io.BytesIO()
    stage.fits.HDUList([stage.fits.PrimaryHDU(), h]).writeto(f)
    return f.getvalue().ljust(SPAN, b' ')[:SPAN]


def setup(count):
    names = [f"tess2021040{i:02}0000-s0035-1-1-0205-s_ffic.fits" for i in range(count)]
    digest = stage.sha(('\n'.join(names)+'\n').encode())
    Path('manifest.csv').touch()
    Path('ranges.csv').write_text(f"sector,det,samples,names_sha256\n35,1-1,{count},{digest}\n")
    Path('cache').mkdir()
    Path('scratch').mkdir()
    m = stage.pd.DataFrame(dict(ix=stage.np.arange(700)+55, iy=900, edge=False))
    return names, m


class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, *args):
        pass

    def setup(self):
        super().setup()
        self.connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.server.ports.add(self.client_address[1])
        time.sleep(self.server.connect_cost)

    def do_GET(self):
        assert self.headers["Range"] == f"bytes=0-{SPAN-1}"
        self.server.paths.append(self.path)
        time.sleep(.12 if self.server.skew and int(self.path[1:]) % 3 == 0 else .015)
        self.send_response(206)
        self.send_header("Content-Length", str(SPAN))
        self.send_header("Content-Range", f"bytes 0-{SPAN-1}/{2*SPAN}")
        self.end_headers()
        self.wfile.write(self.server.data)


def run(mod, server):
    with tempfile.TemporaryDirectory(dir=Path('scratch').resolve()) as tmp, contextlib.chdir(tmp):
        names, m = setup(12)
        server.ports, server.paths = set(), []
        def address(n):
            return f'http://127.0.0.1:{server.server_port}/{names.index(n)}'
        with patch.object(mod,'samples',return_value=names), patch.object(mod,'positions',return_value=m), \
             patch.object(mod,'url',address), contextlib.redirect_stdout(io.StringIO()):
            start = time.perf_counter()
            mod.stage(35,'1-1')
            elapsed = time.perf_counter()-start
        root = Path('cache/35_1-1')
        assert json.loads((root/'ready').read_text()) == names
        assert sorted(int(x[1:]) for x in server.paths) == list(range(len(names)))
        digest = hashlib.sha256()
        for p in sorted(root.iterdir()):
            digest.update(p.name.encode())
            digest.update(p.read_bytes())
        return round(elapsed,4), len(server.ports), digest.hexdigest()


def main():
    base = Path('acquisition/base.sha').read_text().strip()
    old = types.ModuleType('baseline')
    for path in ('stage.py','archive.py'):
        source = subprocess.check_output(['git','show',base+':'+path])
        if path == 'stage.py':
            exec(compile(source,path,'exec'),old.__dict__)
        else:
            assert source == Path(path).read_bytes()
    with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server:
        server.data = fixture()
        threading.Thread(target=server.serve_forever,daemon=True).start()
        digests = set()
        for cost,skew in [(0,False),(.06,False),(0,True)]:
            server.connect_cost, server.skew = cost,skew
            samples = {'base':[], 'patch':[]}
            for i in range(5):
                for mod in ([old,stage] if i%2==0 else [stage,old]):
                    t, connections, digest = run(mod,server)
                    digests.add(digest)
                    assert connections == (12 if mod is old else 2)
                    samples['base' if mod is old else 'patch'].append(t)
            print(cost,skew,samples,[statistics.median(v) for v in samples.values()],flush=True)
        assert len(digests)==1
        print('output SHA256',digests.pop())
        server.shutdown()


if __name__=='__main__':
    main()
