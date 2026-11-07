"""ranch-kit code_light.py — server half of the purple "update waiting" light (web/code-light.js).

Peter, 6 Nov 2026: standardise the purple dot on Nightstand's; then: pulsing + glow = "click to refresh" (a newer page),
solid = a server update that waits for a safe moment (click shows an itemized list, as Darkroom does), both = solid core
with a pulsing glow. "I never want generic messages": every waiting change is listed by what it does.
Spec: ~/Ranch/app-wrangler/specs/purple-light.md. References: Nightstand diary/plumbing.py; Darkroom server.py
code_waiting_list (commit subjects since start + uncommitted files with the chat's note).

    from code_light import CodeLight
    LIGHT = CodeLight(root=APP_DIR, code=['myapp/*.py'], page=['static/index.html', 'static/app.js', 'static/*.css', 'static/_kit/*'])
    # GET /api/status  ->  LIGHT.status()   (merge into an existing status answer)
    # under a launch agent: threading.Thread(target=LIGHT.restart_when_updated, kwargs={'safe': lambda: not busy()}, daemon=True).start()

status() answers:
    code_waiting  bool
    code_changes  [str]        what the waiting server update brings in, one line each (only while code_waiting)
    page_hash     str          the page remembers it at load; a different one = a newer page
    page_log      [{id, text}] recent page changes, newest first; the page lists the ids it hadn't seen at load
page must include the _kit files, or a kit update never lights the dot.

Where the lines come from: git commit subjects since the server started (Peter's quote, "(Peter, …", cut off), then each
changed-but-uncommitted file with the note the chat making it wrote with LIGHT.note(file, "what it does"). A chat
should write that note before saving an uncommitted change to a running app (Darkroom's rule, Peter 18 Oct 2026).

Optional: code_tip (str) when the waiting update isn't a self-restart (e.g. "installs when you quit Loading Dock");
an app that can't hash its own source passes flag=<path> and its own lines with extra_changes=callable.
"""
import hashlib
import json
import os
import re
import subprocess
import time
from pathlib import Path

NOTES_DIR = Path.home() / 'Library/Application Support/Beard Blue/pending-changes'
NO_NOTE = "the chat hasn't said what this change does yet"


class CodeLight:
    def __init__(self, root, code=(), page=(), flag=None, name=None, code_tip=None, extra_changes=None, notes_dir=None, cache=5):
        self.root = Path(root)
        self.code, self.page = list(code), list(page)
        self.flag = Path(flag) if flag else None
        self.notes_file = Path(notes_dir or NOTES_DIR) / f'{name or self.root.name}.json'
        self.code_tip, self.extra_changes = code_tip, extra_changes
        self.started_files = self._file_hashes(self.code)
        self.started = self.code_hash()
        self.head = self._git('rev-parse', 'HEAD')
        self._cache, self.cache_seconds = (0, None), cache

    # ---- hashing ----
    def _files(self, patterns):
        seen = []
        for pat in patterns:
            for f in sorted(self.root.glob(pat)):
                if f.is_file() and f not in seen:
                    seen.append(f)
        return seen

    def _file_hashes(self, patterns):
        out = {}
        for f in self._files(patterns):
            try:
                out[str(f.relative_to(self.root))] = hashlib.sha1(f.read_bytes()).hexdigest()[:12]
            except OSError:
                pass
        return out

    def _hash(self, patterns):
        h = hashlib.sha1()
        for rel, fh in self._file_hashes(patterns).items():
            h.update(rel.encode()); h.update(fh.encode())
        return h.hexdigest()[:12]

    def code_hash(self):
        return self._hash(self.code)

    def page_hash(self):
        return self._hash(self.page)

    def code_waiting(self):
        if self.flag is not None and self.flag.exists():
            return True
        return bool(self.code) and self.code_hash() != self.started

    # ---- the itemized lines ----
    def _git(self, *args):
        try:
            r = subprocess.run(['/usr/bin/git', '-C', str(self.root), *args], capture_output=True, text=True, timeout=10)
            return r.stdout.rstrip() if r.returncode == 0 else ''
        except Exception:
            return ''

    def notes(self):
        try:
            return {str(k): str(v) for k, v in json.loads(self.notes_file.read_text()).items()}
        except (OSError, ValueError, AttributeError):
            return {}

    def note(self, rel, text):
        """The chat making an uncommitted change says what it does (listed until the change is committed)."""
        self.notes_file.parent.mkdir(parents=True, exist_ok=True)
        n = self.notes(); n[str(rel)] = str(text)
        tmp = self.notes_file.with_suffix('.tmp'); tmp.write_text(json.dumps(n, indent=1)); os.replace(tmp, self.notes_file)
        self._cache = (0, None)

    @staticmethod
    def _subject(s):
        return re.split(r' \(Peter, | \(Peter:', s, maxsplit=1)[0].strip()

    def _loose(self, patterns):
        """Files under patterns with changes not committed yet ([] outside git)."""
        if not self.head:
            return []
        out = []
        for line in self._git('status', '--porcelain', '--', *patterns).splitlines():
            f = line[3:].strip().strip('"')
            if f and not f.endswith('/'):
                out.append(f)
        return out

    @staticmethod
    def _loose_line(f, notes):
        return f'Not committed yet, {f}: ' + (notes.get(f) or NO_NOTE)

    def code_changes(self):
        out = []
        if self.head:
            now, covered = self._file_hashes(self.code), set()
            # a commit counts only if one of its code files differs from what this server loaded (LD, 6 Nov 2026:
            # a server restarted onto uncommitted code, then committed, already runs that commit)
            for block in self._git('log', '--format=%x00%s', '--name-only', f'{self.head}..HEAD', '--', *self.code).split('\x00')[1:]:
                subject, *files = [x for x in block.splitlines() if x.strip()] or ['']
                if any(now.get(f) != self.started_files.get(f) for f in files):
                    out.append(self._subject(subject)); covered.update(files)
            notes = self.notes()
            # only uncommitted files that differ from what this server loaded (an edit it already runs isn't waiting)
            for f in self._loose(self.code):
                if now.get(f) != self.started_files.get(f):
                    out.append(self._loose_line(f, notes)); covered.add(f)
            # anything else that differs (e.g. the server started on an edit that was then reverted, MR 6 Nov 2026)
            for f in sorted(set(now) | set(self.started_files)):
                if f not in covered and now.get(f) != self.started_files.get(f):
                    out.append(f'{f}: ' + (notes.get(f) or ('back to its committed version (the running server has an edit that was undone)'
                                                           if f in now else 'removed')))
        else:  # no git: name each changed file, with its note
            now, notes = self._file_hashes(self.code), self.notes()
            for f in sorted(set(now) | set(self.started_files)):
                if now.get(f) != self.started_files.get(f):
                    out.append(f'{f}: ' + (notes.get(f) or NO_NOTE))
        if self.extra_changes:
            try:
                out += [str(x) for x in (self.extra_changes() or [])]
            except Exception:
                pass
        return out

    def page_log(self, n=30):
        notes = self.notes()
        if not self.head:
            return [{'id': f'{f}:{h}', 'text': f'{f}: ' + (notes.get(f) or NO_NOTE)}
                    for f, h in self._file_hashes(self.page).items()]
        out = []
        for line in self._git('log', f'-n{n}', '--format=%h %s', '--', *self.page).splitlines():
            h, _, s = line.partition(' ')
            out.append({'id': h, 'text': self._subject(s)})
        hashes = self._file_hashes(self.page)
        return [{'id': f'loose:{f}:{hashes.get(f, "")}', 'text': self._loose_line(f, notes)}
                for f in self._loose(self.page)] + out

    def status(self):
        t, cached = self._cache
        if cached is not None and time.monotonic() - t < self.cache_seconds:
            return dict(cached)
        waiting = self.code_waiting()
        s = {'code_waiting': waiting, 'page_hash': self.page_hash(), 'page_log': self.page_log()}
        if waiting:
            s['code_changes'] = self.code_changes()
            if self.code_tip:
                s['code_tip'] = self.code_tip
        self._cache = (time.monotonic(), s)
        return dict(s)

    def clear_flag(self):
        if self.flag is not None:
            try:
                self.flag.unlink()
            except FileNotFoundError:
                pass
        self._cache = (0, None)

    def restart_when_updated(self, safe=lambda: True, every=10):
        """Run in a daemon thread under a launch agent: new server code on disk -> exit at the next safe moment,
        and launchd starts the new code. Waits one more interval so a half-saved set of files isn't loaded."""
        while True:
            time.sleep(every)
            if self.code and self.code_hash() != self.started:
                time.sleep(every)
                while not safe():
                    time.sleep(every)
                print('New code: restarting', flush=True)
                os._exit(0)
