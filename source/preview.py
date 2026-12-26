"""Thumbnails for phone files: read only the bytes needed over adb, decode on the PC."""
import io
import shlex
import subprocess

import av
import pillow_heif
from PIL import Image, ImageOps

from cleaner import find_adb, kind

pillow_heif.register_heif_opener()
Image.MAX_IMAGE_PIXELS = 300_000_000
KB, MB = 1024, 1024 * 1024
MAX_IMAGE = 60 * MB
PHOTO, VIDEO = "عکس", "ویدیو"


def can_preview(path):
    return kind(path)[0] in (PHOTO, VIDEO)


def read(serial, script, timeout=60):
    p = subprocess.run([find_adb(), "-s", serial, "exec-out", script], capture_output=True, timeout=timeout,
                       stdin=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW)
    return p.stdout


def exif_thumbnail(head):
    """The small JPEG that cameras embed in a photo's EXIF block, or None."""
    start = head.find(b"\xff\xd8\xff", 3)
    end = head.find(b"\xff\xd9", start)
    return head[start:end + 2] if 0 < start < end else None


def shrink(image, px):
    image.draft("RGB", (px, px))
    image = ImageOps.exif_transpose(image)
    image.thumbnail((px, px))
    return image.convert("RGBA")


def video_frame(head, tail, size, px):
    """Decode the first frame from the two ends of a video; the middle reads as zeros."""
    class Sparse(io.RawIOBase):
        pos = 0

        def readable(self):
            return True

        def seekable(self):
            return True

        def seek(self, offset, whence=0):
            self.pos = offset + (0, self.pos, size)[whence]
            return self.pos

        def tell(self):
            return self.pos

        def read(self, n=-1):
            n = min(size - self.pos if n < 0 else n, size - self.pos)
            if n <= 0:
                return b""
            if self.pos < len(head):
                data = head[self.pos:self.pos + n]
            elif self.pos >= size - len(tail):
                at = self.pos - (size - len(tail))
                data = tail[at:at + n]
            else:
                data = bytes(min(n, size - len(tail) - self.pos))
            self.pos += len(data)
            return data

    with av.open(Sparse()) as box:
        frame = next(box.decode(video=0))
        image = frame.to_image()
        if frame.rotation:
            image = image.rotate(frame.rotation, expand=True)
    image.thumbnail((px, px))
    return image.convert("RGBA")


def load(serial, path, size, px):
    """Return a PIL image at most px wide/high, or None when the file cannot be shown."""
    q = shlex.quote(path)
    try:
        if kind(path)[0] == VIDEO:
            for part in (MB, 6 * MB):
                part = min(part, size)
                data = read(serial, f"head -c {part} {q}; tail -c {part} {q}")
                try:
                    return video_frame(data[:part], data[part:], size, px)
                except (av.FFmpegError, StopIteration):
                    if part == size:
                        return None
            return None
        if size > MAX_IMAGE:
            return None
        if size > MB and px <= 512:
            small = exif_thumbnail(read(serial, f"head -c {256 * KB} {q}"))
            if small:
                try:
                    image = Image.open(io.BytesIO(small))
                    if max(image.size) >= min(px, 300):
                        return shrink(image, px)
                except OSError:
                    pass
        return shrink(Image.open(io.BytesIO(read(serial, f"cat {q}"))), px)
    except (OSError, ValueError, subprocess.TimeoutExpired, av.FFmpegError, Image.DecompressionBombError):
        return None
