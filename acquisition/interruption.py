"""Single real TCP interruption per strategy, no time mocking."""
import contextlib
import tempfile
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

import archive
from acquisition.bench import Handler, fixture
from acquisition.transfer import SPAN, Transfers

CUT = 80 * 131072


class DropOnce(Handler):
    def do_GET(self):
        start = int(self.headers['Range'].split('=')[1].split('-')[0])
        if start:
            assert self.headers['If-Match'] == '"fixture"'
        stop = SPAN if self.server.paths else CUT
        self.server.paths.append((start, stop))
        self.send_response(206)
        self.send_header('Content-Length', str(SPAN-start))
        self.send_header('Content-Range', f'bytes {start}-{SPAN-1}/{2*SPAN}')
        self.send_header('ETag','"fixture"')
        self.end_headers()
        self.wfile.write(self.server.data[start:stop])
        self.close_connection = True


def main():
    with tempfile.TemporaryDirectory(dir=Path('scratch').resolve()) as tmp, contextlib.chdir(tmp), \
            ThreadingHTTPServer(('127.0.0.1',0), DropOnce) as server, contextlib.closing(Transfers()) as client:
        Path('scratch').mkdir()
        server.data, server.connect_cost, server.ports = fixture(), 0, set()
        threading.Thread(target=server.serve_forever,daemon=True).start()
        for get, offset in [(archive.get,0),(client.fetch,CUT)]:
            server.paths = []
            data = get(f'http://127.0.0.1:{server.server_port}/frame',span=SPAN)
            assert data == server.data
            assert server.paths == [(0,CUT),(offset,SPAN)]
            print(get.__name__,server.paths,sum(b-a for a,b in server.paths),archive.sha(data))
        server.shutdown()


if __name__=='__main__':
    main()
