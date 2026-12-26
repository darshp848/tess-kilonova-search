"""Single stage process, two archive slots. Never change the selected prefix."""
import email.utils
import random
import re
import threading
import time
from pathlib import Path

import requests

from archive import atomic, connection_slot, utc

SPAN = 17_800_000
TRANSIENT = {408, 429, 500, 502, 503, 504}
NETWORK = (requests.Timeout, requests.ConnectionError, requests.exceptions.ChunkedEncodingError)


def retry_after(value, now):
    value = (value or "").strip()
    if re.fullmatch("[0-9]+", value):
        return int(value)
    try:
        date = email.utils.parsedate_to_datetime(value)
        return max(0, date.timestamp() - now) if date.tzinfo else 0
    except (TypeError, ValueError, OverflowError):
        return 0


def validate(response, start, span, total, tag):
    h = response.headers
    match = re.fullmatch(r"bytes ([0-9]+)-([0-9]+)/([0-9]+)", h.get("Content-Range", ""), re.I)
    if response.status_code != 206 or not match:
        raise ValueError("expected a single 206 byte range")
    lo, hi, size = map(int, match.groups())
    if (lo, hi) != (start, span - 1) or size < span:
        raise ValueError("wrong extent")
    if h.get("Content-Encoding", "identity").lower() != "identity":
        raise ValueError("encoded range")
    if "Content-Length" in h and h["Content-Length"] != str(span - start):
        raise ValueError("wrong length")
    etag = h.get("ETag", "")
    if start and (size != total or tag != etag):
        raise ValueError("representation changed")
    return size, etag if re.fullmatch(r'"[!#-~]*"', etag) else None


class Transfers:
    def __init__(self, path=Path("scratch/ffi-until")):
        self.path = path
        self.local = threading.local()
        self.sessions = []
        self.guard = threading.Lock()

    def close(self):
        for session in self.sessions:
            session.close()

    def session(self):
        if not hasattr(self.local, "client"):
            self.local.client = requests.Session()
            self.sessions.append(self.local.client)
        return self.local.client

    def deadline(self):
        return float(self.path.read_text()) if self.path.exists() else 0

    def pause(self, seconds):
        # stage.lock serializes processes. Keep the longest instruction across restarts.
        with self.guard:
            atomic(self.path, str(max(self.deadline(), time.time() + seconds)))

    def fetch(self, url, span=SPAN):
        data = bytearray()
        tag = total = None
        budget = 300
        for i in range(4):
            while True:
                wait = self.deadline() - time.time()
                if wait > budget:
                    raise TimeoutError(f"FFI deferred for {wait:.1f}s")
                if wait > 0:
                    time.sleep(wait)
                    budget -= wait
                    continue
                slot = connection_slot(url)
                if self.deadline() <= time.time():
                    break
                slot.close()

            if not tag or len(data) >= span:
                data.clear()
                tag = total = None
            headers = {"Range": f"bytes={len(data)}-{span-1}", "Accept-Encoding": "identity"}
            if data:
                headers["If-Match"] = tag
            delay = (5, 15, 45, 120)[i] + random.uniform(0, 1)
            try:
                with slot, self.session().get(url, headers=headers, timeout=(15, 120),
                                              stream=True, allow_redirects=False) as r:
                    if r.status_code in TRANSIENT:
                        delay = max(delay, retry_after(r.headers.get("Retry-After"), time.time()))
                        self.pause(delay)
                        print(utc(), url, i+1, r.status_code, "wait", delay,
                              "request-id", r.headers.get("x-amz-request-id"), flush=True)
                        if i == 3:
                            r.raise_for_status()
                        continue
                    r.raise_for_status()
                    total, tag = validate(r, len(data), span, total, tag)
                    for chunk in r.iter_content(131072):
                        if len(data) + len(chunk) > span:
                            raise ValueError("overlong range")
                        data.extend(chunk)
                    if len(data) != span:
                        raise requests.exceptions.ChunkedEncodingError("short range")
                    return bytes(data)
            except requests.exceptions.SSLError:
                raise
            except NETWORK as exc:
                self.pause(delay)
                print(utc(), url, i+1, len(data), repr(exc), flush=True)
                if i == 3:
                    raise
