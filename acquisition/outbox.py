"""Optional single-coordinator checkpoint queue. Only the coordinator edits local state."""
import csv
import hashlib
import json
import os
import re
import signal
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

from archive import atomic, lock, utc

REF = "refs/heads/survey"
STATE = Path("scratch/checkpoints.json")
HEALTH = Path("scratch/checkpoint-health.json")
INTERVAL = 420


class Conflict(RuntimeError):
    """A head moved outside this writer. Never automatically reconcile it."""


def git(*args, timeout=30):
    # Terminate transport helpers too. Never copy credential-bearing stderr to health.
    proc = subprocess.Popen(["git", *args], text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, start_new_session=True,
                            env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    try:
        output, _ = proc.communicate(timeout=timeout)
    except BaseException:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        proc.wait()
        raise
    if proc.returncode:
        raise subprocess.CalledProcessError(proc.returncode, proc.args)
    return output.strip()


def head():
    if git("symbolic-ref", "HEAD") != REF:
        raise Conflict("wrong branch")
    return git("rev-parse", "HEAD")


def remote(timeout):
    fields = git("ls-remote", "--refs", "origin", REF, timeout=timeout).split()
    if len(fields) != 2 or fields[1] != REF:
        raise Conflict("remote branch missing")
    return fields[0]


def deliver(previous, target, timeout):
    # A lost push acknowledgement is indistinguishable from a failed transfer.
    # Read before every retry and after every successful push.
    seen = remote(timeout)
    if seen == target:
        return
    if seen != previous:
        raise Conflict("unexpected remote head " + seen)
    git("merge-base", "--is-ancestor", previous, target, timeout=timeout)
    git("push", "--no-follow-tags", "--recurse-submodules=no", "origin",
        target + ":" + REF, timeout=timeout)
    if remote(timeout) != target:
        raise Conflict("remote changed during verification")


def release(target, batch):
    """Only exact pixels named by the verified, unchanged batch may be removed."""
    if not re.fullmatch(r"[0-9]+/[1-4]-[1-4]", batch):
        raise Conflict("invalid batch")
    ledger = Path("ledger") / batch
    root = Path("cache") / batch.replace("/", "_")
    if root.is_symlink() or root.parent.is_symlink():
        return
    for name in ("done.json", "frames.csv", "fields.csv", "events.csv"):
        path = ledger / name
        if git("rev-parse", f"{target}:{path}") != git("hash-object", str(path)):
            return
    with (ledger / "frames.csv").open() as stream:
        for row in csv.DictReader(stream):
            name = row["name"]
            if not re.fullmatch(r"tess[0-9-]+-s[0-9-]+-s_ffic\.fits", name):
                continue
            path = root / (name + ".npy")
            if path.is_file() and not path.is_symlink():
                if hashlib.sha256(path.read_bytes()).hexdigest() == row["pixels"]:
                    path.unlink()


class Outbox:
    def __init__(self, timeout=20):
        self.timeout = timeout
        self.future = None
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.activity = "starting"

    def __enter__(self):
        self.guard = lock("push")
        try:
            self.restore()
            return self
        except BaseException:
            self.guard.close()
            raise

    def __exit__(self, *exc):
        self.pool.shutdown(wait=True)
        try:
            self.health("conflict" if exc[0] is Conflict else "stopped")
        finally:
            self.guard.close()

    def restore(self):
        current = head()
        urls = git("remote", "get-url", "--push", "--all", "origin").splitlines()
        if urls != [git("remote", "get-url", "origin")]:
            raise Conflict("require a single matching origin")
        if STATE.exists():
            self.state = json.loads(STATE.read_text())
        else:
            base = git("rev-parse", "refs/remotes/origin/" + REF.removeprefix("refs/heads/"))
            if current != base:
                raise Conflict("initial HEAD must match the tracking branch")
            self.state = dict(base=base, verified=None, queue=[], retry_at=0,
                              failures=0, cooldown={}, last=0, error=None)
            # Verify even a clean initial HEAD before treating it as acknowledged.
            self.state["queue"].append(dict(sha=current, phase="startup", batch=None, created=time.time()))
        intent = self.state.get("intent")
        if intent and current != self.tail():
            self.record(current)
        if current != self.tail():
            raise Conflict("unexpected local head")
        self.save()
        self.health("restored")

    def tail(self):
        q = self.state["queue"]
        return q[-1]["sha"] if q else self.state["base"]

    def save(self):
        atomic(STATE, json.dumps(self.state, indent=2) + "\n")

    def health(self, mode):
        s = self.state
        now = time.time()
        match = re.fullmatch(r"staging ([0-9]+) ([1-4]-[1-4])", self.activity)
        frames = None
        if match:
            root = Path("cache") / "_".join(match.groups())
            frames = sum(1 for _ in root.glob("*.fits.json"))
        report = dict(staged_records=frames, utc=utc(), pid=os.getpid(), mode=mode, activity=self.activity,
                      local=self.tail(), verified=s["verified"], pending=len(s["queue"]),
                      oldest=s["queue"][0] if s["queue"] else None,
                      last_verified_at=s.get("verified_at"), retry_at=s["retry_at"],
                      error=s["error"], failures=s["failures"], cooldown=s["cooldown"],
                      checkpoint_due=s["last"] + INTERVAL,
                      overdue=any(now-item["created"] >= 600 for item in s["queue"]))
        atomic(HEALTH, json.dumps(report, indent=2) + "\n")

    def record(self, sha):
        intent = self.state["intent"]
        if (git("rev-parse", sha + "^") != self.tail() or
                git("log", "-1", "--format=%B", sha).splitlines()[-1] != intent["token"]):
            raise Conflict("unrecognized checkpoint commit")
        item = self.state.pop("intent")
        item.pop("token")
        self.state["last"] = item["created"]
        self.state["queue"].append(dict(item, sha=sha))
        self.save()

    def checkpoint(self, phase, prepare, batch=None):
        if head() != self.tail():
            raise Conflict("local head changed")
        self.activity = phase
        self.health("preparing")
        token = "Checkpoint-ID: " + uuid4().hex
        self.state["intent"] = dict(token=token, phase=phase, batch=batch, created=time.time())
        self.save()
        prepare()
        if head() != self.tail():
            raise Conflict("local head moved during preparation")
        git("commit", "--allow-empty", "-m", phase + " " + utc(), "-m", token)
        self.record(head())
        self.tick(phase)

    def defer(self, sector, detector):
        self.state["cooldown"][f"{sector}/{detector}"] = time.time() + 1800
        self.save()

    def attempts(self):
        now = time.time()
        result = {}
        for key, until in self.state["cooldown"].items():
            sector, detector = key.split("/")
            if until > now and not Path(f"ledger/{key}/done.json").exists():
                result[int(sector), detector] = time.monotonic() + until - now
        return result

    def tick(self, activity):
        self.activity = activity
        s = self.state
        q = s["queue"]
        if self.future is not None and self.future.done():
            task, self.future = self.future, None
            try:
                task.result()
            except Conflict as error:
                s["error"] = str(error)
                self.save()
                self.health("conflict")
                raise
            except (subprocess.SubprocessError, OSError) as error:
                s["failures"] += 1
                delay = (10, 30, 90, 180)[min(3, s["failures"]-1)]
                s["retry_at"] = time.time() + delay
                s["error"] = type(error).__name__
                print(utc(), s["error"], q[0]["sha"], "retry in", delay, flush=True)
            else:
                if head() != self.tail():
                    raise Conflict("local head changed during delivery")
                item = q[0]
                if item["batch"]:
                    release(item["sha"], item["batch"])
                    s["cooldown"].pop(item["batch"], None)
                q.pop(0)
                s.update(base=item["sha"], verified=item["sha"], verified_at=time.time(),
                         failures=0, retry_at=0, error=None)
                print(utc(), "verified", item["sha"], flush=True)
            self.save()
        if q and self.future is None and time.time() >= s["retry_at"]:
            if head() != self.tail():
                raise Conflict("local head changed before delivery")
            self.future = self.pool.submit(deliver, s["base"], q[0]["sha"], self.timeout)
        self.health("syncing" if self.future else "backoff" if q else "verified")

    def due(self):
        return time.time() >= self.state["last"] + INTERVAL

    def final_pending(self):
        queue = self.state["queue"]
        return bool(queue and queue[-1]["phase"] == "Detector queues exhausted")

    def finish(self):
        remaining = 4
        while self.state["queue"]:
            before = self.state["failures"]
            self.tick("draining final checkpoints")
            if self.state["failures"] > before:
                remaining -= 1
                if not remaining:
                    raise RuntimeError("remote unavailable, resume with journal intact")
            elif not self.state["failures"]:
                remaining = 4
            time.sleep(.2)
