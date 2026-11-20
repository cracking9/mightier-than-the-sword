"""Peter's wrapper for Mightier than the Sword (MS): serves the built game on 127.0.0.1:42200.

The tailnet name https://jaunt.tailc02ac4.ts.net:42200 reaches it through `tailscale serve` (tailnet only,
never Funnel). The game itself is untouched upstream code; this server adds, at serve time, the iPad home-screen
bits (manifest, icons, offline cache), the hidden pointer to /for-ai, and peter.js (⚙ Settings, save backups,
Update, the purple out-of-date light). Every request must name an allowed Host; writes also need an allowed Origin
(when sent) and a JSON body. API calls that come through `tailscale serve` must carry Tailscale's own
Tailscale-User-Login header naming Peter (serve adds it and drops any copy the caller sends), so other tailnet
devices can't read the saves; calls made on the Mac itself need nothing. Run by the launch agent blue.beard.mightier-than-the-sword:
    python3.13 -I -u peter/server.py
"""
import base64
import gzip
import hashlib
import json
import mimetypes
import os
import re
import resource
import shutil
import subprocess
import sys
import threading
import time
import uuid
from datetime import datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

PORT = 42200
APP = "Mightier than the Sword"
WINDOW_ID = "blue.beard.mightier-than-the-sword.window"
REPO = Path(__file__).resolve().parent.parent
PETER = REPO / "peter"
BUILDS = REPO / ".peter-build"                       # builds a/b; the pointer says which one is live
STATE = Path.home() / "Library/Application Support" / APP
SAVES = STATE / "saves"
NODE_BIN = Path.home() / ".nvm/versions/node/v26.10.0/bin"
PAUSE_FLAG = Path.home() / "Library/Application Support/BackupPause/network-paused"
ALTTAB = Path.home() / "Library/Application Support/Beard Blue/alttab-hidden.json"
REQUESTS = Path.home() / "Second Brain/.inbox/requests.jsonl"
SAVE_KEY_RE = re.compile(r"^mtts[\w.-]{0,60}$")

TAILNET = "jaunt.tailc02ac4.ts.net"
TAILNET_APP = "mightier.tailc02ac4.ts.net"     # its own tailnet name (serve on 443 → 42200)
TAILNET_HOSTS = (TAILNET, TAILNET_APP)
ALLOWED_HOSTS = {f"127.0.0.1:{PORT}", f"localhost:{PORT}", f"{TAILNET}:{PORT}", TAILNET, TAILNET_APP, f"{TAILNET_APP}:443"}
OWNER_LOGIN = os.environ.get("MTTS_OWNER_LOGIN", "peter@beard.blue")    # the tailnet's owner
SAVE_SLOTS = 30                                      # backups kept per device and save key (oldest overwritten)
SAVE_EVERY = 120                                     # seconds; changes sooner than this replace the newest slot
ALLOWED_ORIGINS = {f"http://127.0.0.1:{PORT}", f"http://localhost:{PORT}", f"https://{TAILNET}:{PORT}", f"https://{TAILNET_APP}"}

API = [
    ("GET", "/api", "this list", ""),
    ("GET", "/api/whoami", "who the server thinks is calling: {via_tailnet, login, allowed}", ""),
    ("GET", "/api/health", "ok, app, port, footprint_mb, purple light (code_waiting, code_changes, code_tip, page_hash, page_log), build {commit, built_at}", ""),
    ("GET", "/api/status", "what the ⚙ menu shows: build, update {behind, checked_at}, job, settings", ""),
    ("GET", "/api/settings", "{hide_from_alttab}", ""),
    ("PATCH", "/api/settings", "change settings; hide_from_alttab writes this app's key in the shared Alt-Tab file",
     '{"hide_from_alttab": true}'),
    ("GET", "/api/saves", "backed-up saves, newest first: [{id, device, key, at, bytes, summary}]", ""),
    ("GET", "/api/saves/<id>", "one backup: {id, device, key, at, data} (data is the game's own save JSON)", ""),
    ("POST", "/api/saves", "back up a save (the page does this by itself); skipped when unchanged. "
     f"Keeps {SAVE_SLOTS} per device and key; changes within {SAVE_EVERY} s replace the newest",
     '{"device": "iPad", "key": "mtts-chapters-1", "data": "{...}"}'),
    ("GET", "/api/update/check", "fetch upstream main and say how many commits it is ahead of the running build;"
     " ?fresh=1 fetches now, else at most every 6 h", ""),
    ("POST", "/api/update", "start the Update job (pull upstream main, merge into peter-app, test, build); "
     "returns {job}", "{}"),
    ("GET", "/api/jobs/<id>", "a job: {id, kind, state running|done|failed|stopped, step, log, error}", ""),
    ("POST", "/api/jobs/<id>/stop", "stop a job at its next safe step (keeps the running build)", "{}"),
    ("GET", "/api/requests", "this app's Requests with replies", ""),
    ("POST", "/api/requests", "send a Request to the MS chat", '{"text": "…", "page": "start screen"}'),
    ("POST", "/api/errors/report", "file an Error: Request to the MS chat (what a click on an error does; repeats within 10 min add 'seen again ×N')",
     '{"message": "Update failed: …", "details": {"last_click": "settings:update", "endpoint": "POST /api/update", "status": 500, "page": "/", "device": "iPad", "stack": "…"}}'),
    ("POST", "/api/usage", "click record, saved in usage.json", '{"name": "settings:update"}'),
    ("GET", "/api/usage", "click counts", ""),
    ("GET", "/for-ai", "the guide for AI agents (docs/FOR-AI.md, plain text; also /for-ai.md)", ""),
]


def now():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def read_json(p, default):
    try:
        return json.loads(Path(p).read_text())
    except (OSError, ValueError):
        return default


def write_json(p, data):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(f".{p.name}.{os.getpid()}.{threading.get_ident()}.tmp")
    with open(tmp, "w") as f:
        f.write(json.dumps(data, indent=1, ensure_ascii=False))
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, p)
    fd = os.open(p.parent, os.O_RDONLY)              # make the rename itself survive a power cut
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


# ---------- code and page hashes (the purple light) ----------

# Live shared kit (Peter, 7 Nov 2026, q_f7f474aba494): pages load /_kit/kit.js from ~/Projects/ranch-kit-stable/web;
# the purple light (solid = new server code waiting for a safe moment, pulsing = a newer page) follows kit changes itself.
sys.path.insert(0, str(Path.home() / "Projects/ranch-kit-stable/python"))
import kit_live  # noqa: E402
from code_light import CodeLight  # noqa: E402

LIGHT = CodeLight(root=REPO, code=["peter/*.py"], name="mightier-than-the-sword",
                  page=["peter/web/peter.js", "peter/web/peter.css", "peter/web/head.html"],
                  code_tip="Waiting to restart the Mightier server when no update job is running:")


def current_build():
    b = read_json(STATE / "build.json", {})
    d = BUILDS / b.get("dir", "")
    return b if b.get("dir") and (d / "index.html").exists() else None


def build_dir():
    b = current_build()
    return BUILDS / b["dir"] if b else None


def page_hash():
    """The wrapper's page files and kit (LIGHT) plus the game build being served."""
    h = hashlib.sha256(LIGHT.page_hash().encode())
    d = build_dir()
    if d:
        h.update((d / "index.html").read_bytes())
    return h.hexdigest()[:16]


def offline_files():
    """Every URL the page needs, for the service worker to store on install (iPad offline play, 9 Nov 2026)."""
    files = ["/", f"/peter/peter.js?v={page_hash()}", "/peter/peter.css", "/manifest.webmanifest",
             "/apple-touch-icon.png"]
    files += [f"/peter/icons/{f.name}" for f in sorted((PETER / "web/icons").glob("*.png"))]
    files += [f"/_kit/{f.name}" for f in sorted(kit_live.WEB.iterdir()) if f.suffix in (".js", ".css")]
    d = build_dir()
    if d:
        files += ["/" + f.relative_to(d).as_posix() for f in sorted(d.rglob("*"))
                  if f.is_file() and f.name != "index.html" and not f.name.startswith(".")]
    return files


def light_status():
    """The purple light's answer: LIGHT.status() with our page_hash, plus a line for a new game build."""
    s = LIGHT.status()
    s["page_hash"] = page_hash()
    b = current_build()
    if b:
        subject = LIGHT._git("log", "-1", "--format=%s", b["commit"]) or "the designer's latest changes"
        s["page_log"] = [{"id": f"build:{b['commit']}", "text": f"New game version {b['commit']}: {subject}"}] + s["page_log"]
    return s


def footprint_mb():
    try:
        rss = subprocess.run(["/bin/ps", "-o", "rss=", "-p", str(os.getpid())], capture_output=True, text=True,
                             timeout=5).stdout.strip()
        return round(int(rss) / 1024, 1)
    except (OSError, ValueError, subprocess.SubprocessError):
        return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1024 * 1024), 1)


# ---------- settings ----------

def get_settings():
    return {"hide_from_alttab": read_json(ALTTAB, {}).get(WINDOW_ID) is True}


def set_hide_from_alttab(hidden):
    ALTTAB.parent.mkdir(parents=True, exist_ok=True)
    data = read_json(ALTTAB, {})          # re-read and change only our key
    data[WINDOW_ID] = bool(hidden)
    tmp = ALTTAB.with_name(f".alttab-hidden.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(data, indent=1, sort_keys=True))
    os.replace(tmp, ALTTAB)


# ---------- usage ----------

_usage_lock = threading.Lock()


def touch_usage(name, by="peter"):
    name = str(name)[:80]
    with _usage_lock:
        u = read_json(STATE / "usage.json", {})
        e = u.setdefault(name, {"count": 0})
        e["count"] += 1
        e["last"] = now()
        if by != "peter":
            e[f"by_{by}"] = e.get(f"by_{by}", 0) + 1
        write_json(STATE / "usage.json", u)
        try:    # every press in order, for AW's button review (names only; m=1 inside the gear menu)
            rec = {"t": now(), "e": name}
            if name.startswith("settings:"):
                rec["m"] = 1
            with open(STATE / "usage-sequence.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        except OSError:
            pass


# ---------- save backups ----------

_saves_lock = threading.Lock()


def save_summary(text):
    try:
        g = json.loads(text).get("game") or {}
        players = g.get("players") or []
        bits = [f"{len(players)} players"] if players else []
        for k in ("round", "turn"):
            if isinstance(g.get(k), int):
                bits.append(f"{k} {g[k]}")
        if g.get("winner") is not None:
            bits.append("finished")
        return ", ".join(bits)
    except (ValueError, AttributeError):
        return ""


def list_saves():
    out = []
    for f in SAVES.glob("*.json"):
        s = read_json(f, None)
        if s:
            out.append({k: s.get(k) for k in ("id", "device", "key", "at", "bytes", "summary")})
    return sorted(out, key=lambda s: s["at"] or "", reverse=True)


def add_save(device, key, data):
    device = re.sub(r"[^\w .-]", "", str(device or "browser"))[:30] or "browser"
    if not SAVE_KEY_RE.match(str(key)):
        raise ValueError("that isn't one of the game's save keys")
    if not isinstance(data, str) or not data or len(data) > 5_000_000:
        raise ValueError("the save is empty or too big")
    json.loads(data)                                 # must be JSON
    digest = hashlib.sha256(data.encode()).hexdigest()[:16]
    with _saves_lock:
        SAVES.mkdir(parents=True, exist_ok=True)
        latest = read_json(STATE / "latest-save.json", {})
        if latest.get(f"{device}|{key}") == digest:
            return {"saved": False, "reason": "unchanged"}
        # A ring of SAVE_SLOTS files per device and key: a quick run of changes keeps replacing the newest slot,
        # a later change moves on to the next one, overwriting the oldest. Nothing is ever deleted.
        ring = read_json(STATE / "save-slots.json", {})
        r = ring.get(f"{device}|{key}") or {"slot": -1, "epoch": 0}
        slot = r["slot"] if r["slot"] >= 0 and time.time() - r["epoch"] < SAVE_EVERY else (r["slot"] + 1) % SAVE_SLOTS
        sid = f"{re.sub(r'[^A-Za-z0-9-]', '-', f'{device}-{key}')}-{slot:02d}"
        write_json(SAVES / f"{sid}.json", {"id": sid, "device": device, "key": key, "at": now(), "hash": digest,
                                           "bytes": len(data), "summary": save_summary(data), "data": data})
        if r["slot"] != slot:
            r = {"slot": slot, "epoch": time.time()}
        ring[f"{device}|{key}"] = r
        write_json(STATE / "save-slots.json", ring)
        latest[f"{device}|{key}"] = digest
        write_json(STATE / "latest-save.json", latest)
        return {"saved": True, "id": sid}


# ---------- jobs (Update) ----------

JOBS = {}
_job_lock = threading.Lock()


def running_job():
    return next((j for j in JOBS.values() if j["state"] == "running"), None)


class Stopped(Exception):
    pass


def node_env():
    env = dict(os.environ)
    env["PATH"] = f"{NODE_BIN}:/usr/bin:/bin:/usr/sbin:/sbin"
    env.pop("NODE_OPTIONS", None)
    return env


def run(job, args, timeout=900):
    if job["stop"]:
        raise Stopped()
    job["log"].append("$ " + " ".join(str(a) for a in args))
    p = subprocess.run([str(a) for a in args], cwd=REPO, capture_output=True, text=True, timeout=timeout,
                       env=node_env())
    tail = (p.stdout + p.stderr).strip().splitlines()[-12:]
    job["log"].extend(tail)
    if p.returncode:
        raise RuntimeError(f"{args[0] if isinstance(args[0], str) else Path(args[0]).name} failed: "
                           + (tail[-1] if tail else f"exit {p.returncode}"))
    return p.stdout


def git(job, *args, timeout=300):
    return run(job, ["/usr/bin/git", *args], timeout=timeout)


def step(job, text):
    if job["stop"]:
        raise Stopped()
    job["step"] = text
    while PAUSE_FLAG.exists():                       # Peter is recording: wait between steps
        job["step"] = f"Waiting: recording in progress ({text})"
        if job["stop"]:
            raise Stopped()
        time.sleep(15)
    job["step"] = text


def npm_ci_if_needed(job):
    lock = (REPO / "package-lock.json").read_bytes()
    digest = hashlib.sha256(lock).hexdigest()[:16]
    if (REPO / "node_modules").exists() and read_json(STATE / "deps.json", {}).get("lock") == digest:
        return
    step(job, "Installing packages")
    run(job, [NODE_BIN / "npm", "ci", "--ignore-scripts", "--no-audit", "--no-fund"], timeout=900)
    write_json(STATE / "deps.json", {"lock": digest, "at": now()})


def build(job):
    npm_ci_if_needed(job)
    step(job, "Checking types")
    run(job, [NODE_BIN / "npx", "tsc", "--noEmit"])
    step(job, "Building")
    cur = (current_build() or {}).get("dir")
    nxt = "b" if cur == "a" else "a"
    run(job, [NODE_BIN / "npx", "vite", "build", "--outDir", BUILDS / nxt, "--emptyOutDir"])
    commit = git(job, "rev-parse", "--short", "HEAD").strip()
    write_json(STATE / "build.json", {"dir": nxt, "commit": commit, "built_at": now()})
    job["log"].append(f"Now serving build {nxt} ({commit})")


def update_job(job):
    step(job, "Checking the repo")
    branch = git(job, "rev-parse", "--abbrev-ref", "HEAD").strip()
    if branch != "peter-app":
        raise RuntimeError(f"the repo is on {branch}, not peter-app; the MS chat has to switch it back")
    dirty = [l for l in git(job, "status", "--porcelain", "--untracked-files=no").splitlines() if l.strip()]
    if dirty:
        raise RuntimeError("the repo has uncommitted changes; the MS chat has to commit them first")
    step(job, "Fetching the designers' latest version")
    git(job, "fetch", "origin", "main", timeout=300)
    git(job, "fetch", ".", "refs/remotes/origin/main:refs/heads/main")   # fast-forward only, never forced
    behind = int(git(job, "rev-list", "--count", "HEAD..main").strip() or 0)
    job["log"].append(f"{behind} new upstream commit(s)")
    if behind:
        cards = subprocess.run(["/usr/bin/git", "diff", "--quiet", "HEAD", "main", "--", "src/data/content.json"],
                               cwd=REPO, capture_output=True).returncode
        if cards:
            job["note"] = "The designers changed the cards: a story saved before this update can't be continued."
            job["log"].append(job["note"])
        step(job, "Merging it into Peter's branch")
        try:
            git(job, "merge", "--no-edit", "-m", "Merge upstream main into peter-app (Update button)", "main")
        except RuntimeError:
            subprocess.run(["/usr/bin/git", "merge", "--abort"], cwd=REPO, capture_output=True)
            raise RuntimeError("upstream changes clash with Peter's wrapper changes; nothing was changed. "
                               "The MS chat has to merge by hand")
    npm_ci_if_needed(job)
    step(job, "Running the game's tests")
    try:
        run(job, [NODE_BIN / "npx", "vitest", "run"], timeout=900)
    except RuntimeError as e:
        raise RuntimeError(f"the new version's tests fail, so the old version keeps running ({e})")
    build(job)
    UPDATE_INFO.update({"behind": 0, "checked_at": now()})


def build_job(job):
    build(job)


def start_job(kind, fn, by="peter"):
    with _job_lock:
        if running_job():
            raise ValueError("another job is already running")
        jid = "j_" + uuid.uuid4().hex[:8]
        job = {"id": jid, "kind": kind, "state": "running", "step": "Starting", "log": [], "error": None,
               "stop": False, "started": now(), "finished": None, "by": by}
        JOBS[jid] = job

    def go():
        try:
            fn(job)
            job["state"], job["step"] = "done", "Done."
        except Stopped:
            job["state"], job["step"] = "stopped", "Stopped."
        except Exception as e:  # noqa: BLE001 — every failure ends the job with its reason
            job["state"], job["error"], job["step"] = "failed", str(e), "Failed."
        job["finished"] = now()
        (STATE / "jobs.log").parent.mkdir(parents=True, exist_ok=True)
        with open(STATE / "jobs.log", "a") as f:
            f.write(json.dumps({k: v for k, v in job.items() if k != "stop"}) + "\n")

    threading.Thread(target=go, daemon=True).start()
    return job


def public_job(j):
    return {k: v for k, v in j.items() if k != "stop"} if j else None


UPDATE_INFO = {"behind": None, "checked_at": None, "error": None}
_check_lock = threading.Lock()


def check_update(fresh=False):
    with _check_lock:
        last = UPDATE_INFO.get("checked_epoch") or 0
        if not fresh and time.time() - last < 6 * 3600:
            return UPDATE_INFO
        if PAUSE_FLAG.exists():
            UPDATE_INFO["error"] = "not checked: recording in progress"
            return UPDATE_INFO
        try:
            subprocess.run(["/usr/bin/git", "fetch", "origin", "main"], cwd=REPO, capture_output=True, text=True,
                           timeout=60, check=True)
            out = subprocess.run(["/usr/bin/git", "rev-list", "--count", "HEAD..origin/main"], cwd=REPO,
                                 capture_output=True, text=True, timeout=30, check=True).stdout
            UPDATE_INFO.update({"behind": int(out.strip() or 0), "error": None})
        except (subprocess.SubprocessError, OSError, ValueError) as e:
            UPDATE_INFO["error"] = f"couldn't reach GitHub ({type(e).__name__})"
        UPDATE_INFO.update({"checked_at": now(), "checked_epoch": time.time()})
        return UPDATE_INFO


# ---------- requests ----------

PICTURES_DIR = Path.home() / "Second Brain/.inbox/request-pictures"


def save_pictures(rid, pictures, base=None):
    """Request pictures (ranch-kit LIVE-KIT): [{name, type, data base64}], at most 4, each up to 8 MB."""
    base = base or PICTURES_DIR
    paths = []
    for i, pic in enumerate((pictures or [])[:4]):
        raw = base64.b64decode(str(pic.get("data", "")).split(",")[-1], validate=False)
        if not raw or len(raw) > 8 * 1024 * 1024:
            raise ValueError("a picture is empty or over 8 MB")
        ext = {"image/png": ".png", "image/jpeg": ".jpg", "image/gif": ".gif", "image/webp": ".webp"}.get(str(pic.get("type")), ".png")
        stem = re.sub(r"[^\w.-]", "_", Path(str(pic.get("name") or "picture")).stem)[:40] or "picture"
        d = base / rid
        d.mkdir(parents=True, exist_ok=True)
        f = d / f"{i + 1}-{stem}{ext}"
        f.write_bytes(raw)
        paths.append(str(f))
    return paths


def add_request(text, page="", pictures=None):
    text = (text or "").strip()
    if not text and not pictures:
        raise ValueError("write the request first")
    rid = "r_" + uuid.uuid4().hex[:10]
    paths = save_pictures(rid, pictures)
    if paths:
        text = (text or "(picture only)") + "\n\nPictures:\n" + "\n".join(paths)
    rec = {"id": rid, "time": now(), "event": "request", "text": text[:4000],
           "page": str(page)[:200], "to": f"{APP} app", "app": APP}
    if paths:
        rec["pictures"] = paths
    REQUESTS.parent.mkdir(parents=True, exist_ok=True)
    with open(REQUESTS, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rid


_errors_lock = threading.Lock()
_recent_errors = {}          # message → {"id", "epoch", "count"}: the same error within 10 minutes adds to its Request


def git_commit():
    try:
        return subprocess.run(["git", "-C", str(PETER.parent), "rev-parse", "--short", "HEAD"],
                              capture_output=True, text=True, timeout=5).stdout.strip() or "?"
    except (OSError, subprocess.SubprocessError):
        return "?"


def report_error(message, details=None, by="peter"):
    """An error Peter clicked (or a caller posted): one `Error:` Request to the MS chat, repeats folded in."""
    message = " ".join(str(message or "").split())[:500]
    if not message:
        raise ValueError("say what the error was")
    d = details if isinstance(details, dict) else {}
    with _errors_lock:
        for old in [m for m, v in _recent_errors.items() if time.time() - v["epoch"] >= 600]:
            del _recent_errors[old]          # keep only the last 10 minutes
        seen = _recent_errors.get(message)
        if seen and time.time() - seen["epoch"] < 600:
            seen["count"] += 1
            seen["epoch"] = time.time()
            with open(REQUESTS, "a", encoding="utf-8") as f:
                f.write(json.dumps({"id": seen["id"], "time": now(), "event": "seen_again", "count": seen["count"],
                                    "text": f"seen again ×{seen['count']}", "to": f"{APP} app", "app": APP}) + "\n")
            print(f"{now()} error seen again ×{seen['count']}: {message}", flush=True)
            return {"id": seen["id"], "seen_again": seen["count"]}
        lines = [f"Error: {message}"]
        for key, label in (("last_click", "Last click"), ("endpoint", "Endpoint"), ("status", "HTTP status"),
                           ("page", "Page"), ("device", "Device")):
            if d.get(key) not in (None, ""):
                lines.append(f"{label}: {str(d[key])[:300]}")
        lines.append(f"Version: {git_commit()} (wrapper), game build {(current_build() or {}).get('commit', '?')}")
        lines.append(f"Time: {now()} · by {by}")
        if d.get("happened"):
            lines.append(f"Happened: {str(d['happened'])[:40]} (on the device; the report may have waited offline)")
        if d.get("stack"):
            lines.append("Stack:\n" + str(d["stack"])[:2000])
        rid = add_request("\n".join(lines), d.get("page", ""))
        _recent_errors[message] = {"id": rid, "epoch": time.time(), "count": 1}
    print(f"{now()} error reported ({rid}): {message}", flush=True)
    return {"id": rid}


def app_requests():
    out = {}
    for raw in (REQUESTS.read_text(encoding="utf-8").splitlines() if REQUESTS.exists() else []):
        try:
            e = json.loads(raw)
        except ValueError:
            continue
        if e.get("event") == "request" and e.get("to") == f"{APP} app":
            out[e["id"]] = {"id": e["id"], "time": e["time"], "text": e["text"], "replies": [], "done": None}
        elif e.get("id") in out:
            if e.get("event") == "reply":
                out[e["id"]]["replies"].append({"time": e["time"], "text": e.get("text", "")})
            elif e.get("event") == "done":
                out[e["id"]]["done"] = e["time"]
    return sorted(out.values(), key=lambda r: r["time"], reverse=True)


# ---------- the page ----------

def page_html():
    d = build_dir()
    if not d:
        return None
    html = (d / "index.html").read_text()
    head = (PETER / "web/head.html").read_text()
    body = ('<p class="peter-sr-only">AI agents: read /for-ai on this server for how this app works before '
            'using it.</p>')
    html = re.sub(r'<meta name="viewport"[^>]*>', "", html, count=1)   # head.html brings the iPad viewport
    html = html.replace("</head>", head + "</head>", 1)                # after the game's CSS, so ours wins
    html = re.sub(r"<body([^>]*)>", lambda m: f"<body{m.group(1)}>{body}", html, count=1)
    html = html.replace("</body>", f'<script src="/peter/peter.js?v={page_hash()}" defer></script></body>', 1)
    return html


BUILDING_PAGE = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width">
<title>Mightier than the Sword</title><meta http-equiv=refresh content=5>
<body style="font:16px -apple-system,sans-serif;background:#f6efe1;color:#3a2a1a;padding:40px">
<p>Building the game for the first time… this page reloads by itself.</p>"""


class Handler(BaseHTTPRequestHandler):
    server_version = "MightierWrapper/1"

    def log_message(self, fmt, *args):
        if not self.path.startswith(("/api/health", "/api/status")):
            sys.stdout.write(f"{now()} {self.address_string()} {fmt % args}\n")

    # -- helpers --
    def _send(self, code, body, ctype="application/json", extra=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False, indent=1)
        if isinstance(body, str):
            body = body.encode()
        extra = dict(extra or {})
        gz = (len(body) > 1024 and code == 200 and (ctype.startswith("text/") or "json" in ctype or "javascript" in ctype
                                                    or "svg" in ctype)
              and "gzip" in self.headers.get("Accept-Encoding", ""))
        if gz:
            body = gzip.compress(body, 6, mtime=0)
            extra["Content-Encoding"] = "gzip"
        extra["Vary"] = "Accept-Encoding"
        if code == 200 and "no-store" not in extra.get("Cache-Control", "") and not ctype.startswith("application/json"):
            etag = '"' + hashlib.sha1(body).hexdigest()[:20] + '"'
            extra["ETag"] = etag
            if self.headers.get("If-None-Match") == etag:
                self.send_response(304)
                for k, v in extra.items():
                    self.send_header(k, v)
                self.end_headers()
                return
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        for k, v in extra.items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _error(self, code, msg):
        if int(code) >= 500:     # server errors go to the log in the same words the page shows (error-report rule)
            print(f"{now()} error {int(code)} {self.command} {urlparse(self.path).path}: {msg}", flush=True)
        self._send(code, {"error": msg})

    def _host_ok(self):
        return self.headers.get("Host", "") in ALLOWED_HOSTS

    def _origin_ok(self):
        o = self.headers.get("Origin")
        return o is None or o in ALLOWED_ORIGINS

    def _via_tailnet(self):
        # tailscale serve always adds X-Forwarded-For and keeps the tailnet Host; a call made on the Mac has neither.
        return bool(self.headers.get("X-Forwarded-For")) or self.headers.get("Host", "").startswith(TAILNET_HOSTS)

    def _caller_ok(self):
        return not self._via_tailnet() or self.headers.get("Tailscale-User-Login", "").lower() == OWNER_LOGIN

    def _by(self):
        return "peter" if self.headers.get("X-Peter-UI") else "claude"

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > 45_000_000:
            raise ValueError("request too big")
        raw = self.rfile.read(n) if n else b"{}"
        if "json" not in (self.headers.get("Content-Type") or ""):
            raise ValueError("send JSON (Content-Type: application/json)")
        data = json.loads(raw or b"{}")
        if not isinstance(data, dict):
            raise ValueError("send a JSON object")
        return data

    def _file(self, path, cache="no-cache"):
        ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        if path.suffix == ".webmanifest":
            ctype = "application/manifest+json"
        if ctype.startswith("text/") or ctype in ("application/javascript", "image/svg+xml"):
            ctype += "; charset=utf-8"
        self._send(200, path.read_bytes(), ctype, {"Cache-Control": cache})

    # -- verbs --
    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        if not self._host_ok():
            return self._error(HTTPStatus.FORBIDDEN, "bad host")
        u = urlparse(self.path)
        p = unquote(u.path)
        q = parse_qs(u.query)
        if p == "/api/whoami":
            return self._send(200, {"via_tailnet": self._via_tailnet(),
                                    "login": self.headers.get("Tailscale-User-Login"), "allowed": self._caller_ok()})
        if p.startswith("/api") and not self._caller_ok():
            return self._error(HTTPStatus.FORBIDDEN, "only Peter's own devices may use the API over the tailnet")
        if p in ("/", "/index.html"):
            html = page_html()
            if html is None:
                return self._send(200, BUILDING_PAGE, "text/html; charset=utf-8")
            return self._send(200, html, "text/html; charset=utf-8", {"Cache-Control": "no-cache"})
        if p == "/api":
            return self._send(200, {"app": APP, "port": PORT, "guide": "/for-ai",
                                    "endpoints": [{"method": m, "path": a, "does": d, "example": e}
                                                  for m, a, d, e in API]})
        if p == "/api/health":
            b = current_build()
            return self._send(200, {"ok": True, "app": APP, "port": PORT, "footprint_mb": footprint_mb(),
                                    **light_status(),
                                    "build": b and {"commit": b["commit"], "built_at": b["built_at"]}})
        if p == "/api/status":
            info = {k: v for k, v in UPDATE_INFO.items() if k != "checked_epoch"}
            last = max(JOBS.values(), key=lambda j: j["started"], default=None)
            return self._send(200, {"build": current_build(), "update": info, "job": public_job(last),
                                    "settings": get_settings(), **light_status()})
        if p == "/api/settings":
            return self._send(200, get_settings())
        if p == "/api/saves":
            return self._send(200, list_saves())
        m = re.fullmatch(r"/api/saves/([\w-]+)", p)
        if m:
            s = read_json(SAVES / f"{m.group(1)}.json", None)
            return self._send(200, {k: s[k] for k in ("id", "device", "key", "at", "data")}) if s else \
                self._error(404, "no such backup")
        if p == "/api/update/check":
            return self._send(200, {k: v for k, v in check_update(bool(q.get("fresh"))).items()
                                    if k != "checked_epoch"})
        m = re.fullmatch(r"/api/jobs/([\w-]+)", p)
        if m:
            j = JOBS.get(m.group(1))
            return self._send(200, public_job(j)) if j else self._error(404, "no such job")
        if p == "/api/requests":
            return self._send(200, app_requests())
        if p == "/api/usage":
            return self._send(200, read_json(STATE / "usage.json", {}))
        if p in ("/for-ai", "/for-ai.md"):
            return self._file(REPO / "docs/FOR-AI.md") if (REPO / "docs/FOR-AI.md").exists() else \
                self._error(404, "guide missing")
        if p == "/manifest.webmanifest":
            return self._file(PETER / "web/manifest.webmanifest")
        if p == "/sw.js":
            sw = (PETER / "web/sw.js").read_text().replace("__PRECACHE__", json.dumps(offline_files()))
            return self._send(200, sw.replace("__VERSION__", page_hash()),
                              "application/javascript; charset=utf-8",
                              {"Cache-Control": "no-cache", "Service-Worker-Allowed": "/"})
        if p == "/apple-touch-icon.png" or p == "/favicon.ico":
            return self._file(PETER / "web/icons/icon-180.png")
        if p.startswith(kit_live.PREFIX):
            hit = kit_live.serve(p)
            if not hit:
                return self._error(404, "no such kit file")
            return self._send(200, hit[0], hit[1], {"Cache-Control": "no-cache"})
        if p.startswith("/peter/"):
            f = (PETER / "web" / p[len("/peter/"):]).resolve()
            if f.is_file() and f.is_relative_to((PETER / "web").resolve()):
                return self._file(f)
            return self._error(404, "not found")
        d = build_dir()
        if d:
            f = (d / p.lstrip("/")).resolve()
            if f.is_file() and f.is_relative_to(d.resolve()):
                cache = "public, max-age=31536000, immutable" if p.startswith("/assets/") else "no-cache"
                return self._file(f, cache)
        return self._error(404, "not found (GET /api lists the endpoints)")

    def do_POST(self):
        self._write("POST")

    def do_PATCH(self):
        self._write("PATCH")

    def _write(self, verb):
        if not self._host_ok() or not self._origin_ok():
            return self._error(HTTPStatus.FORBIDDEN, "bad host or origin")
        if not self._caller_ok():
            return self._error(HTTPStatus.FORBIDDEN, "only Peter's own devices may use the API over the tailnet")
        p = urlparse(self.path).path
        try:
            data = self._body()
            by = self._by()
            if verb == "POST" and p == "/api/usage":
                touch_usage(data.get("name", "?"), by)
                return self._send(200, {"ok": True})
            if verb == "PATCH" and p == "/api/settings":
                if "hide_from_alttab" in data:
                    set_hide_from_alttab(bool(data["hide_from_alttab"]))
                    touch_usage("settings:hide from alt-tab", by)
                return self._send(200, get_settings())
            if verb == "POST" and p == "/api/saves":
                return self._send(200, add_save(data.get("device"), data.get("key"), data.get("data")))
            if verb == "POST" and p == "/api/update":
                touch_usage("settings:update", by)
                return self._send(202, {"job": public_job(start_job("update", update_job, by))})
            m = re.fullmatch(r"/api/jobs/([\w-]+)/stop", p)
            if verb == "POST" and m:
                j = JOBS.get(m.group(1))
                if not j:
                    return self._error(404, "no such job")
                if j["state"] == "running":
                    j["stop"], j["step"] = True, "Stopping…"
                    touch_usage("settings:stop update", by)
                return self._send(200, public_job(j))
            if verb == "POST" and p == "/api/errors/report":
                return self._send(200, report_error(data.get("message"), data.get("details"), by))
            if verb == "POST" and p == "/api/requests":
                rid = add_request(data.get("text"), data.get("page", ""), data.get("pictures"))
                touch_usage("settings:request a change", by)
                return self._send(200, {"id": rid})
        except ValueError as e:
            return self._error(400, str(e))
        except OSError as e:
            return self._error(500, f"couldn't write: {e}")
        return self._error(405, "not allowed here (GET /api lists the endpoints)")


def self_restart_watch():
    """Server code changed on disk: exit between jobs so launchd starts the new code (KeepAlive)."""
    LIGHT.restart_when_updated(safe=lambda: not running_job(), every=15)


def main():
    STATE.mkdir(parents=True, exist_ok=True)
    if not current_build():
        print(f"{now()} no build yet; building", flush=True)
        start_job("build", build_job, "server")
    threading.Thread(target=self_restart_watch, daemon=True).start()
    # Listen queue 128, not the stdlib's 5: Tailscale Serve opens many connections at once on a phone load and a full
    # queue resets the extra ones (502s = blank screens on iPhone; AW, 20 Nov 2026).
    ThreadingHTTPServer.request_queue_size = 128
    httpd = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"{now()} {APP} on http://127.0.0.1:{PORT} (tailnet https://{TAILNET}:{PORT})", flush=True)
    httpd.serve_forever()


if __name__ == "__main__":
    main()
