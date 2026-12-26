"""گوشی پاکن بهرام - window, views and dialogs. Phone work lives in cleaner.py, pictures in preview.py."""
import os
import sys
import threading
import time

from PySide6.QtCore import (QAbstractTableModel, QEvent, QItemSelectionModel, QObject, QPoint, QRect, QRectF, QSettings,
                            QSize, Qt, QTimer, Signal)
from PySide6.QtGui import (QActionGroup, QColor, QFont, QFontDatabase, QIcon, QImage, QPainter, QPainterPath, QPalette,
                           QPen, QPixmap, QPixmapCache, QTextLayout, QTextOption)
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QComboBox, QDialog, QFrame, QHBoxLayout, QHeaderView,
                               QLabel, QListView, QMainWindow, QMenu, QMessageBox, QProgressBar, QPushButton,
                               QSizePolicy, QStackedWidget, QStyle, QStyledItemDelegate, QTableView, QToolTip,
                               QVBoxLayout, QWidget)

import cleaner as core
import preview
from cleaner import fa, human

NAME, VERSION = "گوشی پاکن بهرام", "2.0"
ASSETS = os.path.join(getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__))), "assets")

BG, SURFACE, RAISED, LINE = "#141A24", "#1C2431", "#273245", "#364359"
TEXT, MUTED, BLUE, RED, FOLDER = "#EAF0F9", "#A3B1C8", "#3987E5", "#D5404A", "#E5B04A"
SELECTED = "#23426B"
VIDEO, PHOTO, AUDIO, OTHER = "#3987E5", "#D95926", "#199E70", "#C98500"
KIND_COLOR = {"ویدیو": VIDEO, "عکس": PHOTO, "صدا": AUDIO}
# Code points shared by Segoe Fluent Icons (Windows 11) and Segoe MDL2 Assets (Windows 10).
KIND_GLYPH = {"ویدیو": "\ue714", "عکس": "\ue91b", "صدا": "\ue8d6", "برنامه": "\uecaa", "فشرده": "\ue7b8"}
G_FOLDER, G_FILE, G_APP, G_PHONE, G_UP, G_DELETE = "\ue8d5", "\ue8a5", "\uecaa", "\ue8ea", "\ue74a", "\ue74d"
G_SCAN, G_VIEW, G_ALL, G_CHECK, G_RIGHT, G_LEFT = "\ue72c", "\ue8a9", "\ue73a", "\ue73e", "\ue76c", "\ue76b"

APPS, TOP = "apps", None
# In a right-to-left window Qt mirrors a plain AlignRight to the left.
RIGHT = Qt.AlignmentFlag.AlignAbsolute | Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
NAME_COL, SIZE_COL, KIND_COL, COUNT_COL = range(4)
VIEWS = [("آیکن خیلی بزرگ", 232), ("آیکن بزرگ", 152), ("آیکن متوسط", 92), ("خطی با جزئیات", 0)]
KNOWN_APPS = {
    "ir.eitaa.messenger": "ایتا", "ir.nasim": "بله", "org.telegram.messenger": "تلگرام", "com.whatsapp": "واتساپ",
    "com.whatsapp.w4b": "واتساپ بیزینس", "com.instagram.android": "اینستاگرام", "com.farsitel.bazaar": "بازار",
    "ir.mservices.market": "مایکت", "com.google.android.youtube": "یوتیوب", "com.google.android.apps.photos": "گوگل فوتوز",
}

QSS = f"""
* {{ font-family: Vazirmatn; font-size: 10pt; color: {TEXT}; }}
QMainWindow, QDialog, QMessageBox {{ background: {BG}; }}
#header, #footer {{ background: {SURFACE}; }}
#title {{ font-size: 15pt; font-weight: 700; }}
#big {{ font-size: 15pt; font-weight: 700; }}
#percent {{ font-size: 13pt; font-weight: 700; }}
#qt_msgbox_label {{ font-size: 12pt; font-weight: 700; }}
#qt_msgbox_informativelabel {{ min-width: 460px; }}
#muted {{ color: {MUTED}; }}
QPushButton {{ background: {RAISED}; border: 1px solid {LINE}; border-radius: 6px; padding: 6px 14px; }}
QPushButton:hover {{ background: {LINE}; }}
QPushButton:pressed {{ background: {SURFACE}; }}
QPushButton:focus {{ border: 1px solid {BLUE}; }}
QPushButton:disabled {{ color: #6B7890; background: {SURFACE}; }}
QPushButton:checked {{ background: {SELECTED}; border-color: {BLUE}; }}
QPushButton#primary {{ background: #2A6FCB; border-color: #2A6FCB; font-weight: 700; }}
QPushButton#primary:hover {{ background: #3279D8; }}
QPushButton#danger {{ background: #B9303B; border-color: #B9303B; font-weight: 700; }}
QPushButton#danger:hover {{ background: {RED}; }}
QPushButton#primary:focus, QPushButton#danger:focus {{ border-color: {TEXT}; }}
QPushButton#primary:disabled, QPushButton#danger:disabled {{ background: {RAISED}; border-color: {LINE}; }}
QPushButton#crumb {{ background: transparent; border: 1px solid transparent; padding: 4px 6px; }}
QPushButton#crumb:hover {{ background: {RAISED}; }}
QPushButton#crumb:focus {{ border-color: {BLUE}; }}
QPushButton::menu-indicator {{ width: 0; }}
QComboBox {{ background: {RAISED}; border: 1px solid {LINE}; border-radius: 6px; padding: 6px 12px; }}
QComboBox::drop-down {{ border: 0; width: 24px; }}
QComboBox QAbstractItemView, QMenu {{ background: {RAISED}; border: 1px solid {LINE}; selection-background-color: {SELECTED}; }}
QMenu::item {{ padding: 7px 26px; }}
QMenu::item:selected {{ background: {SELECTED}; }}
QToolTip {{ background: {RAISED}; border: 1px solid {LINE}; padding: 4px; }}
QListView, QTableView {{ background: {BG}; border: 0; outline: 0; }}
QHeaderView::section {{ background: {BG}; color: {MUTED}; border: 0; border-bottom: 1px solid {LINE}; padding: 7px 10px; }}
QHeaderView::section:hover {{ color: {TEXT}; }}
QProgressBar {{ background: {RAISED}; border: 0; border-radius: 6px; max-height: 12px; min-height: 12px; }}
QProgressBar::chunk {{ background: {BLUE}; border-radius: 6px; }}
QScrollBar:vertical {{ background: {BG}; width: 14px; }}
QScrollBar::handle:vertical {{ background: {LINE}; border-radius: 4px; min-height: 44px; margin: 3px; }}
QScrollBar::handle:vertical:hover {{ background: #4B5B78; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{ height: 0; background: none; }}
"""


GAP = "\u2002"  # Qt puts no space between a button's icon and its text


def ltr(text):
    """Isolate a file name so that its punctuation stays put inside Persian text."""
    return f"\u2066{text}\u2069"


def own(name):
    """Isolate a name in its own direction: Persian names right to left, Latin names left to right."""
    return f"\u2068{name}\u2069"


def path_line(path):
    """A path on its own line, still aligned to the right."""
    return "\u200f" + ltr(split_path(path)[1])


def glyph_font(px):
    font = QFont()
    font.setFamilies(["Segoe Fluent Icons", "Segoe MDL2 Assets"])
    font.setPixelSize(max(1, int(px)))
    return font


def draw_glyph(painter, rect, code, color, px):
    painter.save()
    painter.setFont(glyph_font(px))
    painter.setPen(QColor(color))
    painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, code)
    painter.restore()


def icon(code, color=TEXT):
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    draw_glyph(painter, pixmap.rect(), code, color, 56)
    painter.end()
    result = QIcon(pixmap)
    faded = QPixmap(64, 64)
    faded.fill(Qt.GlobalColor.transparent)
    painter = QPainter(faded)
    painter.setOpacity(0.4)
    painter.drawPixmap(0, 0, pixmap)
    painter.end()
    result.addPixmap(faded, QIcon.Mode.Disabled)
    return result


def button(text, code=None, name=None, tip=None, slot=None):
    b = QPushButton(GAP + text if code and text else text)
    if code:
        b.setIcon(icon(code))
        b.setIconSize(QSize(16, 16))
    if name:
        b.setObjectName(name)
    if tip:
        b.setToolTip(tip)
        if not text:
            b.setAccessibleName(tip)
    if slot:
        b.clicked.connect(lambda: slot())
    return b


def label(text="", name=None):
    w = QLabel(text)
    if name:
        w.setObjectName(name)
    return w


def split_path(path):
    """(volume root, path inside it)"""
    root = core.ROOT_RE.match(path).group()
    return root, path[len(root):].strip("/")


def root_name(root):
    if root == core.MAIN:
        return "حافظهٔ گوشی"
    if root.startswith("/storage/emulated/"):
        return "حافظهٔ کاربر " + fa(root.rsplit("/", 1)[1])
    return "کارت حافظه " + ltr(root.rsplit("/", 1)[1])


def folder_title(path):
    """Folder name plus the app it belongs to, when known."""
    root, inner = split_path(path)
    if not inner:
        return root_name(root)
    parts = inner.split("/")
    owner = next((KNOWN_APPS[p] for p in parts if p in KNOWN_APPS), None)
    return own(parts[-1]) + (f" ({owner})" if owner else "")


class Rows(QAbstractTableModel):
    """One screen of files, folders or apps. Each row: (key, title, size, kind text, count, is_file)."""
    HEAD = ("نام", "حجم", "نوع", "تعداد فایل")

    def __init__(self):
        super().__init__()
        self.rows, self.biggest = [], 1

    def fill(self, rows):
        self.beginResetModel()
        self.rows, self.biggest = rows, max((r[2] for r in rows), default=1) or 1
        self.endResetModel()

    def rowCount(self, parent=None):
        return 0 if parent and parent.isValid() else len(self.rows)

    def columnCount(self, parent=None):
        return 4

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return self.HEAD[section]

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        key, title, size, kind, count, _ = self.rows[index.row()]
        if role == Qt.ItemDataRole.DisplayRole:
            return (title, human(size), kind, fa(count) if count else "")[index.column()]
        if role == Qt.ItemDataRole.ToolTipRole and index.column() == NAME_COL:
            return ltr(key) + "\n" + human(size)

    def sort(self, column, order=Qt.SortOrder.AscendingOrder):
        key = {NAME_COL: lambda r: r[0].rsplit("/", 1)[-1].lower(), SIZE_COL: lambda r: r[2],
               KIND_COL: lambda r: r[3], COUNT_COL: lambda r: r[4]}[column]
        self.beginResetModel()
        self.rows.sort(key=key, reverse=order == Qt.SortOrder.DescendingOrder)
        self.endResetModel()


class Thumbs(QObject):
    """Loads thumbnails on background threads, newest request first, so fast scrolling stays useful."""
    loaded = Signal(str, QImage)
    changed = Signal()

    def __init__(self):
        super().__init__()
        self.stack, self.asked, self.failed = [], set(), set()
        self.ready = threading.Condition()
        self.loaded.connect(self.store)
        for _ in range(3):
            threading.Thread(target=self.work, daemon=True).start()

    def get(self, serial, path, size, need):
        px = 128 if need <= 128 else 256 if need <= 256 else 512
        key = f"{px}|{serial}|{size}|{path}"
        pixmap = QPixmap()
        if QPixmapCache.find(key, pixmap):
            return pixmap
        if key not in self.failed and key not in self.asked:
            self.asked.add(key)
            with self.ready:
                self.stack.append((key, serial, path, size, px))
                if len(self.stack) > 250:
                    self.asked.discard(self.stack.pop(0)[0])
                self.ready.notify()
        return None

    def forget_queue(self):
        with self.ready:
            for job in self.stack:
                self.asked.discard(job[0])
            self.stack.clear()

    def work(self):
        while True:
            with self.ready:
                while not self.stack:
                    self.ready.wait()
                key, *job = self.stack.pop()
            image = to_qimage(preview.load(*job))
            try:
                self.loaded.emit(key, image)
            except RuntimeError:  # the window closed while this file was loading
                return

    def store(self, key, image):
        if image.isNull():
            self.failed.add(key)
        else:
            QPixmapCache.insert(key, QPixmap.fromImage(image))
        self.asked.discard(key)
        self.changed.emit()


def to_qimage(image):
    if image is None:
        return QImage()
    return QImage(image.tobytes(), image.width, image.height, image.width * 4, QImage.Format.Format_RGBA8888).copy()


class Delegate(QStyledItemDelegate):
    """Paints both the thumbnail tiles and the detail rows."""

    def __init__(self, window):
        super().__init__(window)
        self.window = window

    def paint(self, painter, option, index):
        row = self.window.model.rows[index.row()]
        view = option.widget
        chosen = self.window.selection.isSelected(index.siblingAtColumn(NAME_COL))
        hover = bool(option.state & QStyle.StateFlag.State_MouseOver)
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        if self.window.edge:
            self.tile(painter, option.rect, row, chosen, hover)
        else:
            if chosen or hover:
                painter.fillRect(option.rect, QColor(SELECTED if chosen else SURFACE))
            self.cell(painter, option.rect, row, index.column())
        if view.hasFocus() and view.currentIndex() == index:
            painter.setPen(QPen(QColor(MUTED), 1, Qt.PenStyle.DotLine))
            painter.drawRect(option.rect.adjusted(2, 2, -3, -3))
        painter.restore()

    def picture(self, painter, rect, row, glyph_px):
        """Thumbnail when there is one, otherwise the icon of the type. Returns the rectangle used."""
        key, _, size, kind, _, is_file = row
        if is_file and preview.can_preview(key):
            pixmap = self.window.thumbs.get(self.window.phone.serial, key, size, rect.width() * painter.device().devicePixelRatioF())
            if pixmap:
                fit = pixmap.size().scaled(rect.size(), Qt.AspectRatioMode.KeepAspectRatio)
                if fit.width() > pixmap.width():
                    fit = pixmap.size()
                spot = QRect(QPoint(0, 0), fit)
                spot.moveCenter(rect.center())
                clip = QPainterPath()
                clip.addRoundedRect(QRectF(spot), 4, 4)
                painter.save()
                painter.setClipPath(clip)
                painter.drawPixmap(spot, pixmap)
                painter.restore()
                return spot
        name = kind.split(" ")[0]
        if self.window.path == APPS:
            draw_glyph(painter, rect, G_APP, BLUE, glyph_px)
        elif is_file:
            draw_glyph(painter, rect, KIND_GLYPH.get(name, G_FILE), KIND_COLOR.get(name, MUTED), glyph_px)
        else:
            draw_glyph(painter, rect, G_FOLDER, FOLDER, glyph_px)
        return rect

    def tile(self, painter, rect, row, chosen, hover):
        box = rect.adjusted(4, 4, -4, -4)
        if chosen or hover:
            painter.setPen(QPen(QColor(BLUE), 2) if chosen else Qt.PenStyle.NoPen)
            painter.setBrush(QColor(SELECTED if chosen else SURFACE))
            painter.drawRoundedRect(box, 6, 6)
        edge = self.window.edge
        area = QRect(box.center().x() - edge // 2, box.top() + 8, edge, edge)
        used = self.picture(painter, area, row, edge * 0.6)
        if row[5] and row[3].startswith("ویدیو") and used != area:
            mark = QRect(used.left() + 6, used.bottom() - 28, 24, 22)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(0, 0, 0, 170))
            painter.drawRoundedRect(mark, 4, 4)
            draw_glyph(painter, mark, KIND_GLYPH["ویدیو"], "#FFFFFF", 14)
        if chosen:
            mark = QRect(box.right() - 28, box.top() + 6, 22, 22)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(BLUE))
            painter.drawEllipse(mark)
            draw_glyph(painter, mark, G_CHECK, "#FFFFFF", 12)
        painter.setFont(self.window.font())
        text = QRect(box.left() + 6, area.bottom() + 6, box.width() - 12, 0)
        line = painter.fontMetrics().height()
        painter.setPen(QColor(TEXT))
        self.wrapped(painter, text.adjusted(0, 0, 0, 2 * line), row[1])
        painter.setPen(QColor(MUTED))
        painter.drawText(QRect(text.left(), box.bottom() - line - 3, text.width(), line),
                         Qt.AlignmentFlag.AlignCenter, human(row[2]))

    @staticmethod
    def wrapped(painter, rect, text):
        """Two centred lines, the second one shortened."""
        option = QTextOption(Qt.AlignmentFlag.AlignHCenter)
        option.setTextDirection(Qt.LayoutDirection.RightToLeft)
        option.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        layout = QTextLayout(text, painter.font())
        layout.setTextOption(option)
        layout.beginLayout()
        first = layout.createLine()
        first.setLineWidth(rect.width())
        layout.endLayout()
        cut, line = first.textLength(), painter.fontMetrics().height()
        flags = Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop
        if cut >= len(text):
            painter.drawText(rect, flags, text)
            return
        plain = text.replace("\u2068", "").replace("\u2069", "")
        cut = max(1, cut - 1)
        painter.drawText(QRect(rect.left(), rect.top(), rect.width(), line), flags, own(plain[:cut]))
        rest = painter.fontMetrics().elidedText(plain[cut:], Qt.TextElideMode.ElideMiddle, rect.width())
        painter.drawText(QRect(rect.left(), rect.top() + line, rect.width(), line), flags, own(rest))

    def cell(self, painter, rect, row, column):
        key, title, size, kind, count, _ = row
        painter.setFont(self.window.font())
        metrics = painter.fontMetrics()
        if column == NAME_COL:
            side = rect.height() - 8
            self.picture(painter, QRect(rect.right() - side - 6, rect.top() + 4, side, side), row, side * 0.7)
            text = rect.adjusted(8, 0, -side - 16, 0)
            painter.setPen(QColor(TEXT))
            if self.window.path is TOP:
                half = rect.height() // 2
                painter.drawText(QRect(text.left(), text.top() + 3, text.width(), half), RIGHT,
                                 metrics.elidedText(title, Qt.TextElideMode.ElideMiddle, text.width()))
                small = QFont(painter.font())
                small.setPointSizeF(8.5)
                painter.setFont(small)
                painter.setPen(QColor(MUTED))
                root, inner = split_path(key)
                where = inner if root == core.MAIN else key
                painter.drawText(QRect(text.left(), text.top() + half - 1, text.width(), half), RIGHT,
                                 ltr(painter.fontMetrics().elidedText(where, Qt.TextElideMode.ElideMiddle, text.width())))
            else:
                painter.drawText(text, RIGHT, metrics.elidedText(title, Qt.TextElideMode.ElideMiddle, text.width()))
        elif column == SIZE_COL:
            # The bar compares this row with the biggest one on the screen.
            text = rect.adjusted(12, 2, -12, -10)
            painter.setPen(QColor(TEXT))
            painter.drawText(text, RIGHT, human(size))
            track = QRectF(rect.left() + 12, rect.bottom() - 10, rect.width() - 24, 4)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(RAISED))
            painter.drawRoundedRect(track, 2, 2)
            track.setLeft(track.right() - max(2, track.width() * size / self.window.model.biggest))
            painter.setBrush(QColor(BLUE))
            painter.drawRoundedRect(track, 2, 2)
        else:
            painter.setPen(QColor(MUTED))
            text = rect.adjusted(10, 0, -10, 0)
            value = kind if column == KIND_COL else fa(count) if count else ""
            painter.drawText(text, RIGHT, metrics.elidedText(value, Qt.TextElideMode.ElideLeft, text.width()))

    def sizeHint(self, option, index):
        return self.window.tile_size() if self.window.edge else super().sizeHint(option, index)


class StorageBar(QWidget):
    """The whole phone as one strip: what fills it, and what is free."""

    def __init__(self):
        super().__init__()
        self.parts, self.spots = [], []
        self.setMinimumHeight(64)
        self.setMouseTracking(True)

    def show_phone(self, phone):
        kinds, seen = {}, 0
        for root in phone.index.roots:
            if root.startswith("/storage/emulated/"):
                seen += phone.index.total[root]
                for name, size in phone.index.kinds[root].items():
                    kinds[name] = kinds.get(name, 0) + size
        named = [(n, kinds.pop(n, 0), KIND_COLOR[n]) for n in ("ویدیو", "عکس", "صدا")]
        self.parts = [*named, ("بقیهٔ فایل‌ها", sum(kinds.values()), OTHER),
                      ("برنامه‌ها و اندروید", max(0, phone.used - seen), "#7384A0"),
                      ("خالی", max(0, phone.total - phone.used), RAISED)]
        self.setAccessibleDescription("، ".join(f"{n} {human(s)}" for n, s, _ in self.parts))
        self.update()

    def paintEvent(self, _event):
        total = sum(s for _, s, _ in self.parts)
        if not total:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        strip = QRectF(0, 6, self.width(), 18)
        clip = QPainterPath()
        clip.addRoundedRect(strip, 5, 5)
        p.setClipPath(clip)
        self.spots, x = [], float(self.width())
        shown = [part for part in self.parts if part[1]]
        for name, size, color in shown:
            w = max(3.0, self.width() * size / total)
            p.fillRect(QRectF(x - w + 2, strip.top(), w - 2, strip.height()), QColor(color))
            self.spots.append((x - w, x, name, size))
            x -= w
        p.setClipping(False)
        x = self.width()
        metrics = p.fontMetrics()
        for name, size, color in shown:
            text = f"{name} {human(size)}"
            w = metrics.horizontalAdvance(text) + 18
            if x - w < 0:
                break
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(color))
            p.drawRoundedRect(QRectF(x - 10, 40, 10, 10), 2, 2)
            p.setPen(QColor(MUTED))
            p.drawText(QRect(int(x - w), 32, w - 15, 26), RIGHT, text)
            x -= w + 16

    def mouseMoveEvent(self, event):
        x = event.position().x()
        hit = next((f"{n}: {human(s)}" for a, b, n, s in self.spots if a <= x <= b), "") if event.position().y() < 30 else ""
        QToolTip.showText(event.globalPosition().toPoint(), hit, self)


class FastSelection:
    """Qt measures every selected row to repaint it: seconds with 170,000 files. Repaint what is visible instead."""

    def selectionChanged(self, _selected, _deselected):
        self.viewport().update()


class Grid(FastSelection, QListView):
    pass


class Table(FastSelection, QTableView):
    pass


class Job(QObject):
    """One background task with progress and a stop button."""
    progress, finished = Signal(int, int), Signal(object, object)

    def __init__(self, work):
        super().__init__()
        self.work, self.stop = work, threading.Event()

    def start(self):
        """Call after connecting the signals; a job that fails at once would otherwise go unheard."""
        threading.Thread(target=self.run, daemon=True).start()

    def run(self):
        try:
            result, error = self.work(self.progress.emit, self.stop.is_set), None
        except Exception as e:
            result, error = None, e
        try:
            self.finished.emit(result, error)
        except RuntimeError:  # the window closed meanwhile
            pass


class DeviceWatch(QObject):
    """Notices phones being plugged in or out, so nobody has to press a 'find' button."""
    changed = Signal(list, str)

    def start(self):
        threading.Thread(target=self.loop, daemon=True).start()

    def loop(self):
        last = None
        while True:
            try:
                now = (core.parse_devices(core.adb("devices", "-l", timeout=20)[1]), "")
            except (core.AdbError, OSError) as e:
                now = ([], str(e))
            if now != last:
                try:
                    self.changed.emit(*now)
                except RuntimeError:
                    return
                last = now
            time.sleep(2)


class Preview(QDialog):
    """Large preview; the arrow keys walk through the files on the current screen."""
    loaded = Signal(str, QImage)

    def __init__(self, window, row):
        super().__init__(window)
        self.window, self.row, self.pixmap = window, row, None
        self.resize(int(window.width() * 0.86), int(window.height() * 0.9))
        self.canvas = QLabel(alignment=Qt.AlignmentFlag.AlignCenter)
        self.canvas.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
        self.caption = label()
        self.caption.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.caption.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        bar = QHBoxLayout()
        bar.addWidget(button("قبلی", G_RIGHT, slot=lambda: self.step(-1)))
        bar.addWidget(button("بعدی", G_LEFT, slot=lambda: self.step(1)))
        bar.addWidget(self.caption, 1)
        bar.addWidget(button("بستن", slot=self.close))
        layout = QVBoxLayout(self)
        layout.addWidget(self.canvas, 1)
        layout.addLayout(bar)
        self.loaded.connect(self.on_loaded)
        self.load()

    def step(self, by):
        rows, i = self.window.model.rows, self.row + by
        while 0 <= i < len(rows) and not rows[i][5]:
            i += by
        if 0 <= i < len(rows):
            self.row = i
            self.window.select_only(i)
            self.load()

    def load(self):
        key, _, size, kind, _, _ = self.window.model.rows[self.row]
        self.key, self.pixmap = key, None
        self.setWindowTitle(key.rsplit("/", 1)[-1])
        note = "تصویر اول ویدیو؛ پخش نمی‌شود" if kind.startswith("ویدیو") else kind
        self.caption.setText(f"{human(size)}، {note}\n{path_line(key)}")
        if not preview.can_preview(key):
            self.canvas.setText("این نوع فایل پیش‌نمایش ندارد.")
            return
        self.canvas.setText("در حال خواندن از گوشی…")
        serial = self.window.phone.serial

        def work():
            image = to_qimage(preview.load(serial, key, size, 2000))
            try:
                self.loaded.emit(key, image)
            except RuntimeError:
                pass
        threading.Thread(target=work, daemon=True).start()

    def on_loaded(self, key, image):
        if key != self.key:
            return
        if image.isNull():
            self.canvas.setText("این فایل باز نشد. شاید خراب، خیلی بزرگ یا پاک شده باشد.")
        else:
            self.pixmap = QPixmap.fromImage(image)
            self.fit()

    def fit(self):
        if self.pixmap:
            ratio = self.devicePixelRatioF()
            size = self.canvas.size() * ratio
            shown = self.pixmap
            if shown.width() > size.width() or shown.height() > size.height():
                shown = shown.scaled(size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            shown.setDevicePixelRatio(ratio)
            self.canvas.setPixmap(shown)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fit()

    def keyPressEvent(self, event):
        # Persian reads right to left, so the next picture is on the left.
        steps = {Qt.Key.Key_Left: 1, Qt.Key.Key_Down: 1, Qt.Key.Key_Right: -1, Qt.Key.Key_Up: -1}
        if event.key() in steps:
            self.step(steps[event.key()])
        elif event.key() == Qt.Key.Key_Space:
            self.close()
        else:
            super().keyPressEvent(event)


class Window(QMainWindow):
    def __init__(self, watch=True):
        super().__init__()
        self.phone, self.path, self.job, self.devices = None, TOP, None, []
        self.settings = QSettings("Pedarkhandeh", "GooshiPakon")
        self.edge = VIEWS[min(int(self.settings.value("view", 3)), 3)][1]
        self.setWindowTitle(NAME)
        self.resize(1240, 800)
        self.setMinimumSize(900, 600)

        self.model, self.thumbs = Rows(), Thumbs()
        self.thumbs.changed.connect(lambda: self.view().viewport().update())
        center = QWidget()
        page = QVBoxLayout(center)
        page.setContentsMargins(0, 0, 0, 0)
        page.setSpacing(0)
        page.addWidget(self.build_header())
        page.addWidget(self.build_toolbar())
        page.addWidget(self.build_views(), 1)
        page.addWidget(self.build_footer())
        self.setCentralWidget(center)
        self.setAcceptDrops(False)
        self.set_view(self.edge)
        self.on_devices([], "")

        self.watch = DeviceWatch()
        self.watch.changed.connect(self.on_devices)
        if watch:
            self.watch.start()

    # ---- layout

    def build_header(self):
        header = QFrame(objectName="header")
        logo = QLabel()
        logo.setPixmap(QIcon(os.path.join(ASSETS, "app.ico")).pixmap(44, 44))
        self.combo = QComboBox()
        self.combo.setMinimumWidth(250)
        self.combo.setAccessibleName("گوشی")
        self.combo.currentIndexChanged.connect(lambda _: self.refresh_guide())
        self.scan_button = button("اسکن گوشی", G_SCAN, "primary", slot=self.start_scan)
        self.space = label()
        self.strip = StorageBar()
        top = QHBoxLayout()
        top.setSpacing(12)
        top.addWidget(logo)
        top.addWidget(label(NAME, "title"))
        top.addSpacing(16)
        top.addWidget(self.combo)
        top.addWidget(self.scan_button)
        top.addStretch(1)
        top.addWidget(self.space)
        box = QVBoxLayout(header)
        box.setContentsMargins(18, 12, 18, 8)
        box.addLayout(top)
        box.addWidget(self.strip)
        self.strip.hide()
        return header

    def build_toolbar(self):
        self.toolbar = QFrame()
        bar = QHBoxLayout(self.toolbar)
        bar.setContentsMargins(18, 10, 18, 8)
        self.up_button = button("", G_UP, tip="یک پله بالا (Backspace)", slot=self.up)
        self.tabs = {}
        bar.addWidget(self.up_button)
        for key, text in ((TOP, "پرحجم‌ترین فولدرها"), (core.MAIN, "همهٔ فولدرها"), (APPS, "برنامه‌ها")):
            b = button(text, slot=lambda key=key: self.show_path(key))
            b.setCheckable(True)
            self.tabs[key] = b
            bar.addWidget(b)
        self.crumbs = QHBoxLayout()
        self.crumbs.setSpacing(0)
        bar.addSpacing(8)
        bar.addLayout(self.crumbs)
        bar.addStretch(1)
        self.view_button = button("", G_VIEW, tip="نوع نمایش (Ctrl و چرخ ماوس)")
        menu = QMenu(self)
        group = QActionGroup(self)
        self.view_actions = {}
        for text, edge in VIEWS:
            action = menu.addAction(text, lambda edge=edge: self.set_view(edge))
            action.setCheckable(True)
            group.addAction(action)
            self.view_actions[edge] = action
        self.view_button.setMenu(menu)
        self.all_button = button("انتخاب همه", G_ALL, tip="Ctrl+A", slot=self.select_all)
        bar.addWidget(self.all_button)
        bar.addWidget(self.view_button)
        return self.toolbar

    def build_views(self):
        delegate = Delegate(self)
        self.grid = Grid()
        self.grid.setModel(self.model)
        # List mode that wraps looks like icon mode but lays out 170,000 items at once.
        self.grid.setFlow(QListView.Flow.LeftToRight)
        self.grid.setWrapping(True)
        self.grid.setResizeMode(QListView.ResizeMode.Adjust)
        self.grid.setUniformItemSizes(True)
        self.selection = self.grid.selectionModel()
        self.table = Table()
        self.table.setModel(self.model)
        self.table.setSelectionModel(self.selection)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setShowGrid(False)
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        head = self.table.horizontalHeader()
        head.setHighlightSections(False)
        head.setDefaultAlignment(Qt.AlignmentFlag.AlignLeading | Qt.AlignmentFlag.AlignVCenter)
        head.setSectionResizeMode(NAME_COL, QHeaderView.ResizeMode.Stretch)
        for column, width in ((SIZE_COL, 190), (KIND_COL, 220), (COUNT_COL, 120)):
            self.table.setColumnWidth(column, width)
        head.setSortIndicator(SIZE_COL, Qt.SortOrder.DescendingOrder)
        self.table.setSortingEnabled(True)
        for view in (self.grid, self.table):
            view.setItemDelegate(delegate)
            view.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
            view.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
            view.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
            view.setMouseTracking(True)
            view.installEventFilter(self)
            view.viewport().installEventFilter(self)
            view.doubleClicked.connect(lambda index: self.open_row(index.row()))
        self.summary_timer = QTimer(self, singleShot=True, interval=30, timeout=self.show_summary)
        self.selection.selectionChanged.connect(lambda *_: self.summary_timer.start())
        self.model.modelReset.connect(self.summary_timer.start)

        self.guide = QWidget()
        box = QVBoxLayout(self.guide)
        box.setContentsMargins(60, 20, 60, 20)
        box.addStretch(1)
        self.guide_icon = QLabel(alignment=Qt.AlignmentFlag.AlignCenter)
        self.guide_icon.setPixmap(icon(G_PHONE, BLUE).pixmap(64, 64))
        self.guide_title = QLabel(objectName="big", alignment=Qt.AlignmentFlag.AlignCenter)
        self.guide_title.setWordWrap(True)
        self.guide_text = QLabel(wordWrap=True, textFormat=Qt.TextFormat.RichText)
        self.guide_text.setMaximumWidth(720)
        box.addWidget(self.guide_icon)
        box.addWidget(self.guide_title)
        box.addSpacing(8)
        line = QHBoxLayout()
        line.addStretch(1)
        line.addWidget(self.guide_text, 6)
        line.addStretch(1)
        box.addLayout(line)
        box.addStretch(2)

        self.stack = QStackedWidget()
        for w in (self.guide, self.grid, self.table):
            self.stack.addWidget(w)
        return self.stack

    def build_footer(self):
        idle = QWidget()
        row = QHBoxLayout(idle)
        row.setContentsMargins(18, 0, 18, 0)
        self.summary = label()
        self.delete_button = button("حذف", G_DELETE, "danger", tip="Delete", slot=self.delete_selected)
        row.addWidget(self.summary, 1)
        row.addWidget(self.delete_button)

        busy = QWidget()
        grid = QVBoxLayout(busy)
        grid.setContentsMargins(18, 8, 18, 10)
        grid.setSpacing(4)
        self.task, self.left = label(), label(name="muted")
        self.bar = QProgressBar(textVisible=False)
        self.percent = label(name="percent")
        self.stop_button = button("توقف", slot=self.stop)
        first = QHBoxLayout()
        first.addWidget(self.task)
        first.addStretch(1)
        first.addWidget(self.left)
        first.addWidget(self.stop_button)
        grid.addLayout(first)
        grid.addWidget(self.bar)
        grid.addWidget(self.percent)

        self.footer = QStackedWidget(objectName="footer")
        self.footer.addWidget(idle)
        self.footer.addWidget(busy)
        self.footer.setFixedHeight(104)
        return self.footer

    # ---- background work

    def run(self, text, work, done):
        """text(done, total) -> the line above the blue bar."""
        self.task_text, self.started = text, time.monotonic()
        self.job = Job(work)
        self.job.progress.connect(self.on_progress)
        self.job.finished.connect(lambda result, error: self.on_finished(done, result, error))
        self.bar.setRange(0, 0)
        self.task.setText(text(0, 0))
        self.percent.setText("")
        self.left.setText("")
        self.stop_button.setEnabled(True)
        self.footer.setCurrentIndex(1)
        self.refresh_buttons()
        self.job.start()

    def on_progress(self, done, total):
        share = done / total if total else 1
        percent = int(share * 100)
        self.bar.setRange(0, 1000)
        self.bar.setValue(int(share * 1000))
        self.task.setText(self.task_text(done, total))
        self.percent.setText(f"{fa(percent)}٪ انجام شد، {fa(100 - percent)}٪ مانده")
        spent = time.monotonic() - self.started
        if 0 < share < 1 and spent > 3:
            seconds = spent * (1 - share) / share
            self.left.setText(f"حدود {fa(round(seconds / 60))} دقیقهٔ دیگر" if seconds > 90 else
                              f"حدود {fa(int(seconds) + 1)} ثانیهٔ دیگر")

    def on_finished(self, done, result, error):
        self.job = None
        self.footer.setCurrentIndex(0)
        self.refresh_buttons()
        if error:
            self.summary.setText(str(error))
        else:
            done(result)
        self.refresh_guide(str(error) if error and not self.phone else "")

    def stop(self):
        if self.job:
            self.job.stop.set()
            self.stop_button.setEnabled(False)
            self.left.setText("در حال توقف…")

    # ---- phone

    def on_devices(self, devices, error):
        before = self.combo.currentData()
        self.devices, self.device_error = devices, error
        self.combo.blockSignals(True)
        self.combo.clear()
        states = {"unauthorized": "، منتظر اجازهٔ گوشی", "offline": "، اتصال ناقص"}
        for serial, state, model in devices:
            self.combo.addItem(ltr(model or serial) + states.get(state, ""), serial)
        if not devices:
            self.combo.addItem("گوشی وصل نیست")
        self.combo.setCurrentIndex(max(0, self.combo.findData(before)))
        self.combo.blockSignals(False)
        self.combo.setEnabled(len(devices) > 1)
        self.refresh_guide()
        self.refresh_buttons()

    def device(self):
        i = self.combo.currentIndex()
        return self.devices[i] if 0 <= i < len(self.devices) else None

    def refresh_guide(self, problem=""):
        device = self.device()
        state = device[1] if device else ""
        if self.phone and device and device[0] != self.phone.serial and not self.job:
            # Another phone is chosen: never leave the previous phone's files on screen.
            self.phone = None
            self.model.fill([])
            self.strip.hide()
            self.space.setText("")
            self.stack.setCurrentWidget(self.guide)
        steps = "".join(f"<p><b>{fa(i)}.</b> {step}<br><span style='color:{MUTED}'>{hint}</span></p>" for i, step, hint in (
            (1, "در گوشی به «تنظیمات، دربارهٔ گوشی» بروید و هفت بار روی «شمارهٔ ساخت» بزنید.",
             "سامسونگ: داخل «اطلاعات نرم‌افزار» است. شیائومی و پوکو: روی «نسخهٔ MIUI» یا «نسخهٔ OS» بزنید."),
            (2, "در «گزینه‌های توسعه‌دهنده»، «اشکال‌زدایی USB» را روشن کنید.",
             "نام انگلیسی: USB debugging. هواوی و آنر: «اجازهٔ ADB در حالت فقط شارژ» را هم روشن کنید."),
            (3, "کابل را وصل کنید و پیام روی گوشی را «اجازه» (Allow) بزنید.",
             "اگر گوشی دیده نشد، کابل دیتا یا پورت USB را عوض کنید. بعضی گوشی‌های قدیمی درایور سازنده می‌خواهند.")))
        title, text = {
            "": ("گوشی را با کابل USB وصل کنید", steps),
            "unauthorized": ("روی صفحهٔ گوشی «اجازه» (Allow) را بزنید",
                             "<p align='center'>قفل گوشی را باز کنید. تیک «همیشه از این رایانه» را هم بزنید.</p>"),
            "offline": ("اتصال گوشی ناقص است", "<p align='center'>کابل را بکشید و دوباره وصل کنید.</p>"),
            "device": ("گوشی آماده است", "<p align='center'>«اسکن گوشی» را بزنید تا همهٔ فولدرها، "
                                         "مخفی‌ها هم، از بزرگ به کوچک نشان داده شود.</p>"),
        }[state]
        if problem or self.device_error:
            title = problem or self.device_error
        self.guide_title.setText(title)
        self.guide_text.setText(text)
        self.refresh_buttons()

    def refresh_buttons(self):
        idle, device = not self.job, self.device()
        self.scan_button.setEnabled(bool(idle and device and device[1] == "device"))
        self.scan_button.setText(GAP + ("اسکن دوباره" if self.phone else "اسکن گوشی"))
        self.toolbar.setVisible(self.phone is not None)
        self.footer.setVisible(self.phone is not None or not idle)
        self.toolbar.setEnabled(idle)
        self.combo.setEnabled(idle and len(self.devices) > 1)

    def start_scan(self):
        device = self.device()
        if self.job or not device or device[1] != "device":
            return
        self.thumbs.forget_queue()
        self.run(lambda done, total: f"در حال اسکن: {fa(done)} از {fa(total)} فایل" if total else "در حال شمردن فایل‌ها…",
                 lambda progress, stopped: core.scan(device[0], progress, stopped), self.on_scan)

    def on_scan(self, phone):
        self.phone = phone
        self.show_space()
        self.show_path(TOP)

    def show_space(self):
        if self.phone.total:
            self.space.setText(f"{human(self.phone.used)} پر از {human(self.phone.total)}")
        self.strip.show_phone(self.phone)
        self.strip.setVisible(bool(self.phone.total))
        self.refresh_buttons()

    # ---- what is on screen

    def show_path(self, path):
        for key, b in self.tabs.items():
            b.setChecked(key == path or (key == core.MAIN and path not in (TOP, APPS)))
        if self.job or not self.phone:
            return
        ix = self.phone.index
        if path not in (TOP, APPS) and path not in ix.children:
            path = core.MAIN if core.MAIN in ix.children else TOP
        self.path = path
        self.thumbs.forget_queue()
        if path == APPS:
            rows = [(name, KNOWN_APPS.get(name) or own(name), total, f"دادهٔ برنامه {human(data)}", 0, False)
                    for name, (total, data, _) in self.phone.apps.items()]
        elif path is TOP:
            rows = [self.folder_row(p, size, ix.direct_kinds[p], ix.direct_count[p])
                    for p, size in ix.direct.most_common(1000)]
        else:
            rows = [self.file_row(p) if p in ix.files else self.folder_row(p, ix.total[p], ix.kinds[p], ix.count[p])
                    for p in ix.children[path]]
        self.model.fill(rows)
        self.table.verticalHeader().setDefaultSectionSize(52 if path is TOP else 42)
        head = self.table.horizontalHeader()
        head.setSortIndicator(SIZE_COL, Qt.SortOrder.DescendingOrder)
        self.model.sort(SIZE_COL, Qt.SortOrder.DescendingOrder)
        self.up_button.setEnabled(path is not TOP)
        self.all_button.setEnabled(path != APPS)
        self.show_crumbs()
        self.stack.setCurrentWidget(self.view())
        self.view().scrollToTop()
        self.view().setFocus()

    @staticmethod
    def folder_row(path, size, kinds, count):
        hidden = "، مخفی" if "/." in path else ""
        return path, folder_title(path), size, f"فولدر، بیشتر {kinds.most_common(1)[0][0]}{hidden}", count, False

    def file_row(self, path):
        name, ext = core.kind(path)
        hidden = "، مخفی" if "/." in path else ""
        return (path, own(path.rsplit("/", 1)[-1]), self.phone.index.files[path],
                f"{name} {ltr(ext)}{hidden}" if ext else name + hidden, 0, True)

    def show_crumbs(self):
        while self.crumbs.count():
            w = self.crumbs.takeAt(0).widget()
            w.hide()
            w.deleteLater()
        if self.path in (TOP, APPS):
            return
        root, inner = split_path(self.path)
        parts = inner.split("/") if inner else []
        trail = [(root, root_name(root))] + [
            (root + "/" + "/".join(parts[:i + 1]), KNOWN_APPS.get(p) or p) for i, p in enumerate(parts)]
        if len(trail) > 4:
            trail = [trail[0], (trail[-4][0], "…"), *trail[-3:]]
        for i, (path, text) in enumerate(trail):
            if i:
                arrow = QLabel(G_LEFT)
                arrow.setStyleSheet(f"font-family: 'Segoe Fluent Icons','Segoe MDL2 Assets'; font-size: 7pt; color: {MUTED};")
                self.crumbs.addWidget(arrow)
            short = text if len(text) <= 24 else text[:22] + "…"
            self.crumbs.addWidget(button(short, name="crumb", tip=ltr(path), slot=lambda path=path: self.show_path(path)))

    def view(self):
        return self.grid if self.edge else self.table

    def tile_size(self):
        return QSize(max(self.edge, 104) + 28, self.edge + 28 + 3 * self.fontMetrics().height() + 8)

    def set_view(self, edge):
        self.edge = edge
        index = [e for _, e in VIEWS].index(edge)
        self.settings.setValue("view", index)
        self.view_actions[edge].setChecked(True)
        self.view_button.setText(GAP + VIEWS[index][0])
        if edge:
            self.grid.setGridSize(self.tile_size())
        if self.phone:
            current = self.selection.currentIndex()
            self.stack.setCurrentWidget(self.view())
            if current.isValid():
                self.view().scrollTo(current)
            self.view().setFocus()

    def up(self):
        if self.path in (TOP, APPS) or self.path in self.phone.index.roots:
            self.show_path(TOP)
        else:
            self.show_path(self.path.rsplit("/", 1)[0])

    def open_row(self, row):
        if self.job or not 0 <= row < len(self.model.rows):
            return
        key, *_, is_file = self.model.rows[row]
        if self.path == APPS:
            def opened(_):
                self.summary.setText("صفحهٔ برنامه روی گوشی باز شد؛ «حافظه» را بزنید. قفل گوشی باید باز باشد.")
            self.run(lambda *_: "در حال باز کردن صفحهٔ برنامه روی گوشی…",
                     lambda *_: core.open_app_page(self.phone.serial, key), opened)
        elif is_file:
            self.select_only(row)
            Preview(self, row).exec()
        else:
            self.show_path(key)

    # ---- selection and delete

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Type.KeyPress:
            key, control = event.key(), event.modifiers() & Qt.KeyboardModifier.ControlModifier
            # The physical A key, because on a Persian keyboard Ctrl+A arrives as Ctrl+ش.
            if control and (key == Qt.Key.Key_A or event.nativeVirtualKey() == 0x41):
                self.select_all()
            elif key in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space) and not control:
                self.open_row(self.selection.currentIndex().row())
            elif key == Qt.Key.Key_Delete:
                self.delete_selected()
            elif key == Qt.Key.Key_Backspace:
                if self.phone and not self.job:
                    self.up()
            elif key == Qt.Key.Key_Escape:
                self.selection.clearSelection()
            else:
                return False
            return True
        if event.type() == QEvent.Type.Wheel and event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            edges = [e for _, e in VIEWS]
            step = -1 if event.angleDelta().y() > 0 else 1
            self.set_view(edges[max(0, min(len(edges) - 1, edges.index(self.edge) + step))])
            return True
        return super().eventFilter(watched, event)

    def select_all(self):
        if self.path != APPS:
            self.view().selectAll()
            self.view().setFocus()

    def select_only(self, row):
        index = self.model.index(row, NAME_COL)
        self.selection.setCurrentIndex(index, QItemSelectionModel.SelectionFlag.ClearAndSelect
                                       | QItemSelectionModel.SelectionFlag.Rows)
        self.view().scrollTo(index)

    def selected(self):
        """Selected rows. The tile view selects only the first column, so that column decides."""
        return [self.model.rows[i] for r in self.selection.selection() if r.left() == 0
                for i in range(r.top(), r.bottom() + 1)]

    def show_summary(self):
        if self.job or not self.phone:
            self.delete_button.setEnabled(False)
            return
        rows = self.selected()
        self.delete_button.setEnabled(bool(rows) and self.path != APPS)
        self.delete_button.setText(GAP + (f"حذف {fa(len(rows))} مورد" if rows and self.path != APPS else "حذف"))
        if self.path == APPS:
            text = ("این‌ها از کامپیوتر پاک نمی‌شوند. دوبار کلیک کنید تا صفحهٔ همان برنامه روی گوشی باز شود."
                    if self.model.rows else "این گوشی حجم برنامه‌ها را گزارش نمی‌کند.")
        elif rows:
            # In the ranked list a folder and its subfolder are separate rows, so count real files once.
            text = f"{fa(len(rows))} مورد انتخاب شد"
            if self.path is not TOP:
                text += f"، {human(sum(r[2] for r in rows))}"
        else:
            text = f"{fa(len(self.model.rows))} مورد. برای انتخاب همه Ctrl+A را بزنید."
        self.summary.setText(text)

    def delete_selected(self):
        paths = [r[0] for r in self.selected()]
        if not paths or self.job or self.path == APPS:
            return
        blocked = [p for p in paths if not core.can_delete(p)]
        if blocked:
            self.message("این فولدر اصلی اندروید است و یک‌جا پاک نمی‌شود",
                         "واردش شوید و محتوای آن را انتخاب کنید:\n" + "\n".join(map(path_line, blocked[:4])))
            return
        ix, phone, chosen = self.phone.index, self.phone, set(paths)
        outer = [p for p in paths if not core.inside(p, chosen)]
        count = sum(1 if p in ix.files else ix.count[p] for p in outer)
        size = sum(ix.size(p) for p in outer)
        names = "\n".join(map(path_line, outer[:6]))
        more = f"\nو {fa(len(outer) - 6)} مورد دیگر" if len(outer) > 6 else ""
        folders = "همهٔ زیرفولدرها هم پاک می‌شوند. " if any(p not in ix.files for p in outer) else ""
        if not self.confirm(f"{fa(count)} فایل ({human(size)}) برای همیشه پاک شود؟",
                            f"{folders}این کار برگشت ندارد.\n\n{names}{more}", "حذف برای همیشه"):
            return
        self.thumbs.forget_queue()

        def work(progress, stopped):
            gone, failed, note = core.delete_all(phone, outer, progress, stopped)
            return ix.without(gone), failed, note
        self.run(lambda done, total: f"در حال حذف: {fa(done)} از {fa(total)} فایل", work, self.on_deleted)

    def on_deleted(self, result):
        index, failed, note = result
        freed = sum(self.phone.index.files.values()) - sum(index.files.values())
        self.phone.index = index
        self.phone.used = max(0, self.phone.used - freed)
        self.show_space()
        self.show_path(self.path)
        self.summary_timer.stop()
        self.show_summary()
        self.summary.setText(f"{human(freed)} آزاد شد. {self.summary.text()}")
        if failed or note:
            listing = "\n".join(f"{path_line(p)}\n{error}" for p, error in list(failed.items())[:6])
            self.message("حذف کامل نشد", "\n\n".join(filter(None, (note, listing))))

    def message(self, title, text):
        self.dialog(title, text).exec()

    def confirm(self, title, text, yes):
        box = self.dialog(title, text, QMessageBox.StandardButton.Cancel)
        box.button(QMessageBox.StandardButton.Cancel).setText("انصراف")
        go = button(yes, name="danger")
        box.addButton(go, QMessageBox.ButtonRole.DestructiveRole)
        box.setDefaultButton(QMessageBox.StandardButton.Cancel)
        box.exec()
        return box.clickedButton() is go

    def dialog(self, title, text, buttons=QMessageBox.StandardButton.Ok):
        box = QMessageBox(QMessageBox.Icon.NoIcon, NAME, title, buttons, self)
        box.setInformativeText(text)
        if buttons == QMessageBox.StandardButton.Ok:
            box.button(QMessageBox.StandardButton.Ok).setText("باشه")
        return box

    def closeEvent(self, event):
        if self.job and not self.confirm("کار هنوز تمام نشده", "اگر خارج شوید، کار نیمه‌کاره می‌ماند.", "خروج"):
            event.ignore()
        else:
            event.accept()


def make_app():
    app = QApplication(sys.argv)
    app.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    app.styleHints().setColorScheme(Qt.ColorScheme.Dark)
    app.setStyle("Fusion")
    for weight in ("Regular", "Bold"):
        QFontDatabase.addApplicationFont(os.path.join(ASSETS, f"Vazirmatn-{weight}.ttf"))
    app.setFont(QFont("Vazirmatn", 10))
    palette = app.palette()
    palette.setColor(QPalette.ColorRole.Window, QColor(BG))
    app.setPalette(palette)
    app.setStyleSheet(QSS)
    app.setWindowIcon(QIcon(os.path.join(ASSETS, "app.ico")))
    QPixmapCache.setCacheLimit(200 * 1024)
    return app


if __name__ == "__main__":
    application = make_app()
    window = Window()
    window.show()
    sys.exit(application.exec())
