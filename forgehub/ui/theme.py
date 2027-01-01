"""Colors, stylesheet and painted icons."""

from __future__ import annotations

import re

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QIcon, QPainter, QPainterPath, QPixmap, QPolygonF

BG = "#0b0b0c"
SURFACE = "#121214"
CARD = "#161618"
CARD_HOVER = "#1d1d20"
BORDER = "#2a2a2d"
TEXT = "#e8e6e1"
MUTED = "#a5a39e"
FAINT = "#8a8883"
ACCENT = "#f03a2e"
ACCENT_HOVER = "#ff5548"
ACCENT_TEXT = "#ff6d62"    # accent-colored text on dark surfaces
ACCENT_SOFT = "#34130f"
ON_ACCENT = "#0b0b0c"
TILE = "#232326"
WARN = "#ffb84d"
BAD = "#ffb84d"            # errors are amber: red means "update" here

STYLESHEET = f"""
* {{ color: {TEXT}; }}
QMainWindow, QDialog {{ background: {BG}; }}
QWidget#body, QWidget#gridHost, QScrollArea, QScrollArea > QWidget > QWidget {{ background: {BG}; border: none; }}
QToolTip {{ background: {CARD}; color: {TEXT}; border: 1px solid {BORDER}; padding: 4px 6px; }}

QFrame#header {{ background: {BG}; border-bottom: 1px solid {BORDER}; }}
QLabel#title {{ font-size: 18px; font-weight: 700; letter-spacing: 0.3px; }}
QLabel#muted, QLabel.muted {{ color: {MUTED}; }}
QLabel#faint {{ color: {FAINT}; }}
QLabel#section {{ color: {MUTED}; font-size: 11px; font-weight: 700; letter-spacing: 1px; }}

QLineEdit {{
    background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 8px;
    padding: 7px 10px; selection-background-color: {ACCENT}; selection-color: {ON_ACCENT};
}}
QLineEdit:focus {{ border-color: {FAINT}; }}

QPushButton {{
    background: {CARD}; border: 1px solid {BORDER}; border-radius: 8px;
    padding: 7px 14px; font-weight: 600;
}}
QPushButton:hover {{ background: {CARD_HOVER}; border-color: #45454a; }}
QPushButton:pressed {{ background: {SURFACE}; }}
QPushButton:disabled {{ color: {FAINT}; border-color: {BORDER}; background: {SURFACE}; }}
QPushButton#primary {{ background: {ACCENT}; border: 1px solid {ACCENT}; color: {ON_ACCENT}; }}
QPushButton#primary:hover {{ background: {ACCENT_HOVER}; border-color: {ACCENT_HOVER}; }}
QPushButton#primary:disabled {{ background: {ACCENT_SOFT}; border-color: {ACCENT_SOFT}; color: {MUTED}; }}
QPushButton#install {{ background: {TEXT}; border: 1px solid {TEXT}; color: {ON_ACCENT}; }}
QPushButton#install:hover {{ background: #ffffff; border-color: #ffffff; }}
QPushButton#install:disabled {{ background: {SURFACE}; border-color: {BORDER}; color: {FAINT}; }}
QPushButton#play {{ background: #2c2c30; border: 1px solid #2c2c30; color: {TEXT}; }}
QPushButton#play:hover {{ background: #3a3a3f; border-color: #3a3a3f; }}
QPushButton#danger {{ color: {BAD}; }}
QPushButton#danger:hover {{ border-color: {BAD}; }}
QPushButton#link {{ background: transparent; border: none; color: {MUTED}; padding: 4px 6px; }}
QPushButton#link:hover {{ color: {TEXT}; }}

QPushButton#tab {{
    background: transparent; border: none; border-radius: 0; color: {MUTED};
    padding: 8px 2px; margin-right: 18px; border-bottom: 2px solid transparent;
}}
QPushButton#tab:hover {{ color: {TEXT}; }}
QPushButton#tab:checked {{ color: {TEXT}; border-bottom: 2px solid {TEXT}; }}

QFrame#card {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 14px; }}
QFrame#card:hover {{ background: {CARD_HOVER}; border-color: #3c3c41; }}
QFrame#card[selected="true"] {{ border: 1px solid {TEXT}; }}

QFrame#details {{ background: {SURFACE}; border-left: 1px solid {BORDER}; }}
QFrame#details QScrollArea, QFrame#details QScrollArea > QWidget > QWidget {{ background: {SURFACE}; }}
QFrame#banner {{ background: {ACCENT_SOFT}; border: 1px solid #6b2019; border-radius: 10px; }}
QFrame#errorBox {{ background: #2a2010; border: 1px solid #5c4417; border-radius: 8px; }}

QLabel#chip {{ border-radius: 9px; padding: 2px 9px; font-size: 11px; font-weight: 700; }}

QProgressBar {{ background: {BG}; border: none; border-radius: 3px; max-height: 6px; min-height: 6px; }}
QProgressBar::chunk {{ background: {ACCENT}; border-radius: 3px; }}

QTextBrowser {{ background: transparent; border: none; }}

QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: #34343a; border-radius: 4px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: #45454c; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{ height: 0; background: none; }}

QCheckBox {{ spacing: 8px; }}
QCheckBox::indicator {{ width: 16px; height: 16px; border-radius: 4px; border: 1px solid #55555b; background: {SURFACE}; }}
QCheckBox::indicator:checked {{ background: {ACCENT}; border-color: {ACCENT}; }}
QComboBox {{ background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 8px; padding: 6px 10px; }}
QComboBox QAbstractItemView {{ background: {CARD}; border: 1px solid {BORDER}; selection-background-color: {ACCENT}; selection-color: {ON_ACCENT}; }}
QMenu {{ background: {CARD}; border: 1px solid {BORDER}; padding: 4px; }}
QMenu::item {{ padding: 6px 18px; border-radius: 5px; }}
QMenu::item:selected {{ background: {CARD_HOVER}; }}
QMessageBox {{ background: {SURFACE}; }}
"""


_CHECK_SVG = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16"><path d="M3.5 8.5l3 3 6-7" '
              'fill="none" stroke="#0b0b0c" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>')
_ARROW_SVG = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 12 12"><path d="M3 4.5l3 3 3-3" '
              'fill="none" stroke="#a5a39e" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>')


def stylesheet() -> str:
    """The stylesheet plus rules that need small image files (check mark, combo arrow)."""
    from ..config import cache_dir
    folder = cache_dir() / "ui"
    folder.mkdir(parents=True, exist_ok=True)
    check, arrow = folder / "check.svg", folder / "arrow.svg"
    for path, svg in ((check, _CHECK_SVG), (arrow, _ARROW_SVG)):
        if not path.exists() or path.read_text() != svg:
            path.write_text(svg)
    c, a = check.as_posix(), arrow.as_posix()
    return STYLESHEET + f"""
QCheckBox::indicator:checked {{ image: url("{c}"); }}
QComboBox {{ padding-right: 28px; }}
QComboBox::drop-down {{ border: none; width: 26px; subcontrol-origin: padding; subcontrol-position: center right; }}
QComboBox::down-arrow {{ image: url("{a}"); width: 12px; height: 12px; }}
"""


def initials(name: str) -> str:
    words = re.findall(r"[A-Z][a-z0-9]*|[a-z0-9]+", name) or [name]
    return "".join(w[0] for w in words[:2]).upper()


def app_icon(name: str, accent: str, size: int, image_path: str | None = None, dpr: float = 2.0) -> QPixmap:
    px = QPixmap(int(size * dpr), int(size * dpr))
    px.setDevicePixelRatio(dpr)
    px.fill(Qt.transparent)
    p = QPainter(px)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    rect = QRectF(0, 0, size, size)
    radius = size * 0.24
    path = QPainterPath()
    path.addRoundedRect(rect, radius, radius)

    img = QPixmap(image_path) if image_path else QPixmap()
    if not img.isNull():
        # Draw the app's own icon as-is (round icons stay round), centered.
        scaled = img.scaled(int(size * dpr), int(size * dpr), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        scaled.setDevicePixelRatio(dpr)
        w, h = scaled.width() / dpr, scaled.height() / dpr
        p.drawPixmap(QPointF((size - w) / 2, (size - h) / 2), scaled)
    else:
        p.fillPath(path, QColor(TILE))
        f = QFont()
        f.setPixelSize(int(size * 0.40))
        f.setWeight(QFont.Black)
        p.setFont(f)
        letters = initials(name)
        fm = QFontMetricsF(f)
        x = (size - fm.horizontalAdvance(letters)) / 2
        y = (size + fm.capHeight()) / 2
        for i, letter in enumerate(letters):  # the last letter carries the accent
            p.setPen(QColor(accent if i == len(letters) - 1 else TEXT))
            p.drawText(QPointF(x, y), letter)
            x += fm.horizontalAdvance(letter)
    p.end()
    return px


_TRAY = ((15.5, 56), (26.5, 56), (26.5, 73.5), (73.5, 73.5), (73.5, 56), (84.5, 56), (84.5, 84.5), (15.5, 84.5))
_ARROW = ((43, 16), (57, 16), (57, 38), (71, 38), (50, 60), (29, 38), (43, 38))


def hub_logo(size: int, dpr: float = 1.0) -> QPixmap:
    """BexHub mark: a red arrow dropping into an open tray."""
    px = QPixmap(int(size * dpr), int(size * dpr))
    px.setDevicePixelRatio(dpr)
    px.fill(Qt.transparent)
    p = QPainter(px)
    p.setRenderHint(QPainter.Antialiasing)
    s = size / 100
    tile = QPainterPath()
    tile.addRoundedRect(QRectF(0, 0, size, size), 22 * s, 22 * s)
    p.fillPath(tile, QColor("#1a1a1c"))
    p.scale(s, s)
    if size <= 24:  # fill more of the tile when there are few pixels
        p.translate(-9, -9)
        p.scale(1.18, 1.18)
    p.setPen(Qt.NoPen)
    for color, pts in ((TEXT, _TRAY), (ACCENT, _ARROW)):
        p.setBrush(QColor(color))
        p.drawPolygon(QPolygonF([QPointF(x, y) for x, y in pts]))
    p.end()
    return px


def hub_icon() -> QIcon:
    icon = QIcon()
    for size in (16, 20, 24, 32, 40, 48, 64, 128, 256):
        icon.addPixmap(hub_logo(size))
    return icon
