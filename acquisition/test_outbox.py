"""Integration checks use only disposable file transports, no coordinator."""
import hashlib
import json
import subprocess
import time
from pathlib import Path

import pytest

from acquisition import outbox as o


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GIT_ALLOW_PROTOCOL", "file")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setattr(o, "REF", "refs/heads/fixture")
    for k in ("GIT_DIR","GIT_WORK_TREE","GIT_INDEX_FILE"):
        monkeypatch.delenv(k, raising=False)
    bare = tmp_path / "bare.git"
    o.git("init", "--bare", "-b", "fixture", str(bare))
    o.git("init", "-b", "fixture", "writer")
    monkeypatch.chdir(tmp_path / "writer")
    Path("scratch").mkdir()
    o.git("config", "user.name", "Local fixture")
    o.git("config", "user.email", "test@example.invalid")
    o.git("remote", "add", "origin", str(bare))
    prepare("seed")
    o.git("commit", "-m", "seed")
    o.git("push", "-u", "origin", "fixture")
    return bare


def prepare(label):
    Path("status.json").write_text(json.dumps({"phase":label}))
    o.git("add", "status.json")


def settle(box):
    for _ in range(200):
        box.tick("fixture")
        if box.future is None:
            return
        time.sleep(.01)
    pytest.fail("transport did not settle")


def hook(repo, name, body):
    path = repo / "hooks" / name
    path.write_text("#!/bin/sh\n" + body + "\n")
    path.chmod(0o755)
    return path


def ledger():
    p = Path("ledger/35/1-1")
    p.mkdir(parents=True)
    root = Path("cache/35_1-1")
    root.mkdir(parents=True)
    name = "tess2021040000000-s0035-1-1-0205-s_ffic.fits"
    pixel = root / (name + ".npy")
    pixel.write_bytes(b"fixture")
    digest = hashlib.sha256(pixel.read_bytes()).hexdigest()
    (p / "frames.csv").write_text(f"name,pixels\n{name},{digest}\n")
    for f in ("done.json", "fields.csv", "events.csv"):
        (p / f).write_text("{}")
    o.git("add", "ledger")
    return pixel


def test_outage_fifo_restart_and_retention(repo, monkeypatch):
    reject = hook(repo,"pre-receive","exit 1")
    seed = o.head()
    with o.Outbox() as box:
        settle(box)
        assert box.due()
        with pytest.raises(BlockingIOError):
            with o.Outbox():
                pass
        pixel = ledger()
        box.defer(35,"2-2")
        box.checkpoint("batch",lambda:prepare("first"),"35/1-1")
        first = o.head()
        settle(box)
        assert pixel.exists() and o.remote(2)==seed
        assert not box.due()
        retry = box.state["retry_at"]
        assert retry > time.time()
        box.checkpoint("next",lambda:prepare("second"))
        second = o.head()
        assert box.future is None
        health = json.loads(o.HEALTH.read_text())
        assert health["pending"]==2 and health["verified"]==seed
        assert health["local"]==second and health["mode"]=="backoff"
    reject.unlink()
    with o.Outbox() as box:
        box.tick("restart")
        assert box.future is None and box.state["retry_at"]==retry
        assert box.state["cooldown"]["35/2-2"] > time.time()
        monkeypatch.setattr(o.time,"time",lambda:retry+1)
        settle(box)
        assert not pixel.exists()
        assert o.remote(2)==second and o.git("rev-parse",second+"^")==first
        assert o.git("rev-list","--count","HEAD")=="3"
        assert box.state["verified"]==second and not box.state["queue"]


@pytest.mark.parametrize("stage",["pre-receive","post-receive"])
def test_hung_push_and_ambiguous_ack(repo,stage,monkeypatch):
    seed = o.head()
    log = repo/"calls"
    path = hook(repo,stage,'echo started >>calls\nsleep 30')
    with o.Outbox(timeout=.6) as box:
        settle(box)
        pixel = ledger()
        start = time.monotonic()
        box.checkpoint("batch",lambda:prepare("slow"),"35/1-1")
        target = o.head()
        settle(box)
        elapsed = time.monotonic()-start
        print(stage, round(elapsed,3),box.state["error"])
        assert elapsed<4 and box.state["error"]=="TimeoutExpired"
        assert log.read_text().splitlines()==["started"]
        assert o.remote(2)==(seed if stage=="pre-receive" else target)
        assert pixel.exists()
        retry = box.state["retry_at"]
    path.write_text('#!/bin/sh\necho retry >>calls\n')
    with o.Outbox() as box:
        monkeypatch.setattr(o.time,"time",lambda:retry+1)
        settle(box)
        assert o.remote(2)==target and not pixel.exists()
        assert log.read_text().count("retry")==int(stage=="pre-receive")
        assert o.git("rev-list","--count","HEAD")=="2"


def test_stale_remote(repo):
    with o.Outbox() as box:
        settle(box)
        other = o.git("commit-tree","HEAD^{tree}","-p","HEAD","-m","external")
        o.git("push","origin",other+":"+o.REF)
        pixel = ledger()
        box.checkpoint("batch",lambda:prepare("local"),"35/1-1")
        with pytest.raises(o.Conflict):
            settle(box)
        assert pixel.exists() and o.remote(2)==other


def test_stale_local_and_wrong_branch(repo):
    with o.Outbox() as box:
        settle(box)
    seed = o.remote(2)
    o.git("commit","--allow-empty","-m","unrelated")
    with pytest.raises(o.Conflict), o.Outbox():
        pass
    o.git("switch","-c","different")
    with pytest.raises(o.Conflict), o.Outbox():
        pass
    assert o.remote(2)==seed


def test_crash_after_commit(repo,monkeypatch):
    with o.Outbox() as box:
        settle(box)
        monkeypatch.setattr(box,"record",MockCrash)
        with pytest.raises(InterruptedError):
            box.checkpoint("interrupt",lambda:prepare("new"))
        target = o.head()
        assert o.remote(2)!=target
    with o.Outbox() as box:
        settle(box)
        assert o.remote(2)==target and o.git("rev-list","--count","HEAD")=="2"


def MockCrash(sha):
    raise InterruptedError()


@pytest.mark.parametrize("change",["pixels","ledger"])
def test_changed_cache_or_ledger(repo,change):
    with o.Outbox() as box:
        settle(box)
        pixel = ledger()
        box.checkpoint("batch",lambda:prepare("ok"),"35/1-1")
        (pixel if change=="pixels" else Path("ledger/35/1-1/done.json")).write_text("changed")
        settle(box)
        assert pixel.exists()


def test_clock_and_health(repo,monkeypatch):
    with o.Outbox() as box:
        settle(box)
        box.checkpoint("start",lambda:prepare("stage"))
        then = box.state["last"]
        monkeypatch.setattr(o.time,"time",lambda:then+419)
        assert not box.due()
        monkeypatch.setattr(o.time,"time",lambda:then+420)
        assert box.due()
        monkeypatch.setattr(o.time,"time",lambda:then+600)
        box.health("blocked")
        assert json.loads(o.HEALTH.read_text())["overdue"]


def test_backoff_schedule_and_live_progress(repo,monkeypatch):
    hook(repo, "pre-receive", "exit 1")
    stamp = time.time()
    monkeypatch.setattr(o.time, "time", lambda:stamp)
    with o.Outbox() as box:
        settle(box)
        box.checkpoint("batch",lambda:prepare("one"))
        target = o.head()
        root = Path("cache/35_2-1")
        root.mkdir(parents=True)
        for i,delay in enumerate([10,30,90,180,180]):
            settle(box)
            assert box.state["retry_at"] == stamp+delay
            (root / f"{i}.fits.json").write_text("{}")
            box.tick("staging 35 2-1")
            health = json.loads(o.HEALTH.read_text())
            assert health["staged_records"]==i+1
            assert health["pending"]==1 and health["oldest"]["sha"]==target
            assert health["mode"]=="backoff"
            stamp += delay
        assert o.git("rev-list","--count","HEAD")=="2"


def test_preparation_interrupted(repo):
    def fail():
        raise InterruptedError()
    with o.Outbox() as box:
        settle(box)
        with pytest.raises(InterruptedError):
            box.checkpoint("periodic",fail)
    with o.Outbox() as box:
        assert box.state["intent"]["phase"]=="periodic"
        box.checkpoint("periodic",lambda:prepare("restart"))
        settle(box)
        assert o.head()==o.remote(2)
        assert o.git("rev-list","--count","HEAD")=="2"


def test_racing_update_rejected(repo):
    with o.Outbox() as box:
        settle(box)
        other = o.git("commit-tree","HEAD^{tree}","-p","HEAD","-m","competitor")
        o.git("push","origin",other+":refs/heads/other")
        # Change the ref after advertisement, while receive-pack processes the push.
        hook(repo,"pre-receive",f'unset GIT_QUARANTINE_PATH GIT_OBJECT_DIRECTORY\ngit update-ref {o.REF} {other}')
        pixel = ledger()
        box.checkpoint("batch",lambda:prepare("race"),"35/1-1")
        settle(box)
        assert pixel.exists() and o.remote(2)==other
        assert box.state["failures"]==1


def test_verification_failure_retains_cache(repo, monkeypatch):
    with o.Outbox() as box:
        settle(box)
        pixel = ledger()
        read = o.remote
        seed = o.head()
        def unavailable(timeout):
            observed = read(timeout)
            if observed!=seed:
                raise subprocess.TimeoutExpired("ls-remote",timeout)
            return observed
        monkeypatch.setattr(o,"remote",unavailable)
        box.checkpoint("batch",lambda:prepare("after"),"35/1-1")
        settle(box)
        assert pixel.exists() and read(2)==o.head() and box.state["verified"]==seed
        assert box.state["queue"][0]["sha"]==o.head()


def test_cooldown_restore_and_expiry(repo,monkeypatch):
    with o.Outbox() as box:
        box.defer(35,"3-2")
    with o.Outbox() as box:
        assert 1790 < box.attempts()[35,"3-2"] - time.monotonic() <= 1800
        monkeypatch.setattr(o.time,"time",lambda:box.state["cooldown"]["35/3-2"]+1)
        assert not box.attempts()


def test_local_checkpoint_while_transport_blocked(repo,monkeypatch):
    hook(repo,"pre-receive","echo started >blocked\nsleep 30")
    with o.Outbox(timeout=1.5) as box:
        settle(box)
        box.checkpoint("periodic",lambda:prepare("periodic"))
        first = o.head()
        for _ in range(100):
            if (repo / "blocked").exists():
                break
            time.sleep(.01)
        assert (repo / "blocked").exists()
        start = time.monotonic()
        box.checkpoint("batch",lambda:prepare("batch"))
        print("second local checkpoint seconds",round(time.monotonic()-start,4))
        assert not box.future.done()
        second = o.head()
        assert o.git("rev-parse",second+"^")==first
        assert [q["sha"] for q in box.state["queue"]]==[first,second]
        settle(box)
        assert box.state["error"]=="TimeoutExpired"
        (repo / "hooks/pre-receive").unlink()
        retry = box.state["retry_at"]
        monkeypatch.setattr(o.time,"time",lambda:retry+1)
        box.finish()
        assert o.remote(2)==second and box.state["verified"]==second


def test_healthy_deadline_and_batch(repo,monkeypatch):
    with o.Outbox() as box:
        settle(box)
        now = time.time()
        monkeypatch.setattr(o.time,"time",lambda:now)
        count = 0
        for elapsed in range(0, 1001, 5):
            now = 2000000000 + elapsed
            if box.due() or elapsed==500:
                box.checkpoint("batch" if elapsed==500 else "periodic",
                               lambda:prepare(str(elapsed)))
                settle(box)
                assert box.state["verified"] == o.remote(2) == o.head()
                count += 1
        assert count==4
        assert o.git("rev-list","--count","HEAD")=="5"


def test_wrong_commit_during_recovery(repo):
    def unexpected_commit():
        o.git("commit","--allow-empty","-m","unrelated")
    with o.Outbox() as box:
        settle(box)
        seed = o.head()
        with pytest.raises(o.Conflict):
            box.checkpoint("interrupted",unexpected_commit)
    with pytest.raises(o.Conflict), o.Outbox():
        pass
    assert o.remote(2)==seed
