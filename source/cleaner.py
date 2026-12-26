"""Phone side of the cleaner: scan, index and delete Android files over adb. No UI here."""
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import threading
from collections import Counter, defaultdict
from dataclasses import dataclass

BASE = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
MAIN = "/storage/emulated/0"
# Not storage volumes, or a second name for one that is scanned anyway.
NOT_VOLUMES = {"emulated", "self", "enc_emulated", "container", "Private", "Knox"}
ROOT_RE = re.compile(r"/storage/(?:emulated/\d+|(?!(?:emulated|self|enc_emulated)(?:/|$))[^/]+)(?=/|$)")
PROTECTED = {"Android", "Android/data", "Android/obb", "Android/media"}
END = "__SCAN_END__"
TYPES = {
    "ویدیو": "mp4 mkv avi mov 3gp webm ts m4v flv wmv",
    "عکس": "jpg jpeg png gif webp heic heif bmp dng raw",
    "صدا": "mp3 m4a aac ogg opus wav flac amr",
    "سند": "pdf doc docx xls xlsx ppt pptx txt csv epub",
    "فشرده": "zip rar 7z tar gz",
    "برنامه": "apk apks xapk apkm obb",
    "پایگاه داده": "db sqlite db-wal db-shm crypt12 crypt14 crypt15",
}
EXT = {e: name for name, exts in TYPES.items() for e in exts.split()}


class AdbError(Exception):
    pass


def find_adb():
    local = os.path.join(BASE, "platform-tools", "adb.exe")
    return local if os.path.isfile(local) else shutil.which("adb")


def adb(*args, timeout=60):
    exe = find_adb()
    if not exe:
        raise AdbError("adb پیدا نشد. پوشهٔ platform-tools باید کنار برنامه باشد.")
    try:
        p = subprocess.run([exe, *args], capture_output=True, timeout=timeout,
                           stdin=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
    except subprocess.TimeoutExpired:
        raise AdbError("گوشی در زمان تعیین‌شده جواب نداد.")
    return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")


def parse_devices(text):
    found = []
    for line in text.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[1] in ("device", "unauthorized", "offline"):
            model = next((p[6:].replace("_", " ") for p in parts if p.startswith("model:")), "")
            found.append((parts[0], parts[1], model))
    return found


def parse_scan(text):
    """Each record is '<size> <path>/' so that a newline inside a name cannot forge a path."""
    body, mark, expected = text.replace("\r\n", "\n").rpartition(END + " ")
    if not mark or not expected.strip().isdigit():
        raise AdbError("اسکن ناقص ماند. کابل را بررسی کنید و دوباره اسکن کنید.")
    files = {}
    for record in body.split("/\n"):
        size, _, path = record.partition(" ")
        if size.isdigit() and ROOT_RE.match(path):
            files[path] = int(size)
    # Files come and go while scanning, so allow a small difference from the independent count.
    if len(files) < int(expected) * 0.98 - 20:
        raise AdbError(f"گوشی فقط {fa(len(files))} فایل از {fa(int(expected))} فایل را گزارش کرد. دوباره اسکن کنید.")
    return files


def parse_apps(text):
    """Package -> (total, own data, cache) from `dumpsys diskstats`; empty when the phone does not report it."""
    lists = []
    for key in ("Package Names", "App Sizes", "App Data Sizes", "Cache Sizes"):
        m = re.search(rf"^{key}: (\[.*\])\s*$", text, re.M)
        if not m:
            return {}
        lists.append(json.loads(m.group(1)))
    return {name: (app + data, data, cache) for name, app, data, cache in zip(*lists)}


def scan_roots(users, storage):
    """Shared storage of every user (cloned apps, second space), SD cards and USB drives."""
    ids = {"0", "95", "999", *re.findall(r"UserInfo\{(\d+):", users)}
    return ([f"/storage/emulated/{i}" for i in sorted(ids, key=int)]
            + [f"/storage/{name}" for name in storage.split() if name not in NOT_VOLUMES])


def stream(serial, script, on_data, stopped, timeout=1800):
    """Run a script on the phone and hand over its raw output as it arrives."""
    p = subprocess.Popen([find_adb(), "-s", serial, "exec-out", script], stdin=subprocess.DEVNULL,
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
    watchdog = threading.Timer(timeout, p.kill)
    watchdog.start()
    try:
        while chunk := p.stdout.read1(1 << 20):
            on_data(chunk)
            if stopped():
                raise AdbError("اسکن متوقف شد.")
    finally:
        watchdog.cancel()
        p.kill()
        p.stdout.close()
        p.wait()


@dataclass
class Phone:
    serial: str
    index: "Index"
    used: int
    total: int
    apps: dict
    limit: int


def scan(serial, progress=lambda done, total: None, stopped=lambda: False):
    _, sdk, err = adb("-s", serial, "shell", "getprop ro.build.version.sdk")
    if not sdk.strip().isdigit():
        raise AdbError(err.strip() or "گوشی جوابی نداد.")
    sdk = int(sdk)
    if sdk < 23:
        raise AdbError("اندروید این گوشی قدیمی‌تر از ۶ است و ابزار لازم برای اسکن را ندارد.")
    roots = scan_roots(adb("-s", serial, "shell", "pm list users")[1], adb("-s", serial, "shell", "ls /storage")[1])
    find = "find " + " ".join(map(shlex.quote, roots)) + " -type f"

    counted = bytearray()
    stream(serial, find + " -print0 2>/dev/null | tr -dc '\\000' | wc -c", counted.extend, stopped)
    total = int(counted) if counted.strip().isdigit() else 0
    if not total:
        raise AdbError("هیچ فایلی خوانده نشد. قفل گوشی را باز کنید و دوباره اسکن کنید.")

    out, seen = bytearray(), 0

    def on_data(chunk):
        nonlocal seen
        out.extend(chunk)
        seen += chunk.count(b"/\n")
        progress(min(seen, total), total)
    # Older phones have a `find` without -printf. `find -exec ... +` overflows on big folders, hence xargs.
    stream(serial, f"if find / -maxdepth 0 -printf x >/dev/null 2>&1; then {find} -printf '%s %p/\\n' 2>/dev/null; "
                   f"else {find} -print0 2>/dev/null | xargs -0 -n 500 stat -c '%s %n/' 2>/dev/null; fi; "
                   f"echo {END} {total}", on_data, stopped)
    files = parse_scan(out.decode("utf-8", "replace"))

    _, df, _ = adb("-s", serial, "shell", f"df -k {MAIN}")
    cols = df.splitlines()[-1].split() if df.strip() else []
    size, used = (int(c) * 1024 if c.isdigit() else 0 for c in (cols[1:3] if len(cols) > 3 else "--"))
    # Phones before Android 7 drop commands longer than 4 KB; a small batch also keeps the progress bar moving.
    return Phone(serial, Index(files), used, size, parse_apps(adb("-s", serial, "shell", "dumpsys diskstats")[1]),
                 10000 if sdk >= 24 else 3000)


def open_app_page(serial, package):
    code, out, err = adb("-s", serial, "shell", "am start -a android.settings.APPLICATION_DETAILS_SETTINGS -d "
                         + shlex.quote("package:" + package))
    if code or "Error" in out + err:
        raise AdbError((err or out).strip())


def can_delete(path):
    m = ROOT_RE.match(path)
    rel = path[m.end():].strip("/") if m else ""
    return bool(rel) and rel not in PROTECTED and ".." not in rel.split("/")


def batches(paths, limit):
    """Split paths so that no command line is longer than about `limit` characters."""
    batch, length = [], 0
    for p in paths:
        n = len(shlex.quote(p)) + 1
        if batch and length + n > limit:
            yield batch
            batch, length = [], 0
        batch.append(p)
        length += n
    if batch:
        yield batch


def delete(serial, paths):
    """Delete one batch; return {path: ''} for paths the phone confirms gone, else {path: reason}."""
    result = {p: "این مسیر محافظت‌شده است" for p in paths if not can_delete(p)}
    paths = [p for p in paths if p not in result]
    if not paths:
        return result
    script = ("set -- " + " ".join(map(shlex.quote, paths))
              + '; for p in "$@"; do [ -e "$p" ] && echo Y || echo N; done; rm -rf "$@" 2>/dev/null; '
              + 'for p in "$@"; do [ -e "$p" ] && echo Y || echo N; done')
    _, out, err = adb("-s", serial, "shell", script, timeout=1800)
    flags = out.split()
    if len(flags) != 2 * len(paths):
        raise AdbError(err.strip() or "ارتباط با گوشی وسط حذف قطع شد.")
    for p, before, after in zip(paths, flags, flags[len(paths):]):
        result[p] = ("روی گوشی پیدا نشد؛ دوباره اسکن کنید" if before == "N"
                     else "گوشی اجازهٔ حذف نداد" if after == "Y" else "")
    return result


def delete_all(phone, chosen, progress=lambda done, total: None, stopped=lambda: False):
    """Delete the chosen files and folders in small batches.

    Returns (paths confirmed gone, {chosen path: reason it stayed}, message when it ended early).
    """
    ix, chosen = phone.index, set(chosen)
    outer = [p for p in chosen if not inside(p, chosen)]
    folders = [p for p in outer if p not in ix.files]
    files = [p for p in outer if p in ix.files] + [f for d in folders for f in ix.under(d)]
    gone, failed, done = set(), {}, 0
    progress(0, len(files))
    try:
        # The folders themselves go last; that also clears empty subfolders and files newer than the scan.
        for group in (files, folders):
            for batch in batches(group, phone.limit):
                if stopped():
                    return gone, failed, "حذف را متوقف کردید. موارد پاک‌شده برنمی‌گردند."
                for path, error in delete(phone.serial, batch).items():
                    if not error:
                        gone.add(path)
                    elif path in chosen:
                        failed[path] = error
                if group is files:
                    done += len(batch)
                    progress(done, len(files))
    except AdbError as e:
        # The phone may have finished the last batch, so only a new scan can tell.
        return gone, failed, f"{e}\nکابل را بررسی کنید و دوباره اسکن بگیرید."
    return gone, failed, ""


def inside(path, folders):
    """True when a parent of path is in the set `folders`."""
    while "/" in path:
        path = path.rsplit("/", 1)[0]
        if path in folders:
            return True
    return False


def fa(value):
    """Persian digits; integers also get thousands separators."""
    text = f"{value:,}".replace(",", "٬") if isinstance(value, int) else str(value).replace(".", "٫")
    return text.translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


def kind(path):
    name = path.rsplit("/", 1)[-1]
    ext = name.rsplit(".", 1)[-1].lower() if "." in name[1:] else ""
    return EXT.get(ext, "سایر"), ext


def human(n):
    for unit in ("بایت", "کیلو", "مگ", "گیگ"):
        if n < 1024 or unit == "گیگ":
            digits = f"{n:.0f}" if unit in ("بایت", "کیلو") else f"{n:.1f}".removesuffix(".0")
            return f"{fa(digits)} {unit}"
        n /= 1024


class Index:
    def __init__(self, files):
        self.files = files
        self.total, self.count = Counter(), Counter()
        self.direct, self.direct_count = Counter(), Counter()
        self.kinds, self.direct_kinds = defaultdict(Counter), defaultdict(Counter)
        self.children = defaultdict(set)
        self.roots = set()
        for path, size in files.items():
            root, k = ROOT_RE.match(path).group(), kind(path)[0]
            self.roots.add(root)
            parent = path.rsplit("/", 1)[0]
            self.direct[parent] += size
            self.direct_count[parent] += 1
            self.direct_kinds[parent][k] += size
            child = path
            while child != root:
                parent = child.rsplit("/", 1)[0]
                self.children[parent].add(child)
                self.total[parent] += size
                self.count[parent] += 1
                self.kinds[parent][k] += size
                child = parent

    def size(self, path):
        return self.files[path] if path in self.files else self.total[path]

    def under(self, folder):
        found, stack = [], [folder]
        while stack:
            for child in self.children.get(stack.pop(), ()):
                (found if child in self.files else stack).append(child)
        return found

    def without(self, gone):
        return Index({p: s for p, s in self.files.items() if p not in gone and not inside(p, gone)})
