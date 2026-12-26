"""Render assets/icon.svg into assets/app.ico and the installer picture (run after editing the SVG)."""
import io

from PIL import Image
from PySide6.QtCore import QBuffer, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QGuiApplication, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

SIZES = [16, 20, 24, 32, 40, 48, 64, 128, 256]
app = QGuiApplication(["icon"])
renderer, frames = QSvgRenderer("assets/icon.svg"), []
for size in SIZES:
    image = QImage(size, size, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    renderer.render(painter)
    painter.end()
    buffer = QBuffer()
    buffer.open(QBuffer.OpenModeFlag.WriteOnly)
    image.save(buffer, "PNG")
    frames.append(Image.open(io.BytesIO(bytes(buffer.data()))).convert("RGBA"))
frames[-1].save("assets/app.ico", sizes=[(s, s) for s in SIZES], append_images=frames[:-1])

# Installer side picture.
QFontDatabase.addApplicationFont("assets/Vazirmatn-Bold.ttf")
art = QImage(164, 314, QImage.Format.Format_RGB888)
painter = QPainter(art)
painter.setRenderHint(QPainter.RenderHint.Antialiasing)
painter.fillRect(art.rect(), QColor("#1C2431"))
renderer.render(painter, QRectF(32, 62, 100, 100))
font = QFont("Vazirmatn")
font.setPixelSize(17)
font.setBold(True)
painter.setFont(font)
painter.setPen(QColor("#EAF0F9"))
painter.drawText(QRectF(0, 180, 164, 30), Qt.AlignmentFlag.AlignCenter, "گوشی پاکن بهرام")
painter.end()
art.save("assets/welcome.bmp")
