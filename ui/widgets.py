from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QFrame, QLabel, QPushButton, QVBoxLayout

PATHS = {
    "dashboard": '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
    "folder": '<path d="M3 8V5h7l2 3h9v11H3z"/>',
    "map": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M12 4v16m0-8h9"/>',
    "files": '<path d="M6 3h8l4 4v14H6z M13 3v5h5 M9 13h6m-6 4h6"/>',
    "history": '<path d="M3 11a9 9 0 1 1 2 7 M3 5v6h6 M12 7v5l4 2"/>',
    "settings": '<path d="M3 7h7m5 0h6M3 17h12m4 0h2"/><circle cx="12" cy="7" r="2.5"/><circle cx="17" cy="17" r="2.5"/>',
    "drive": '<path d="m6 5-3 9v5h18v-5l-3-9z M3 14h18 M16 17h2"/>',
    "refresh": '<path d="M20 10a8 8 0 1 0 0 5 M20 4v6h-6"/>',
    "arrow": '<path d="M5 12h14m-6-6 6 6-6 6"/>',
}


def icon(name: str, color: str = "#afc6c3") -> QIcon:
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
           f'fill="none" stroke="{color}" stroke-width="1.7" stroke-linecap="round" '
           f'stroke-linejoin="round">{PATHS[name]}</svg>')
    pixmap = QPixmap(48, 48)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    QSvgRenderer(QByteArray(svg.encode())).render(painter)
    painter.end()
    return QIcon(pixmap)


def label(text: str, role: str = "", wrap: bool = False):
    widget = QLabel(text)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    widget.setObjectName(role)
    widget.setWordWrap(wrap)
    return widget


def button(text: str, action, symbol: str = "", role: str = ""):
    widget = QPushButton(text)
    widget.setObjectName(role)
    if symbol:
        widget.setIcon(icon(symbol))
    widget.setCursor(Qt.CursorShape.PointingHandCursor)
    widget.clicked.connect(action)
    return widget


def panel(role="panel"):
    frame = QFrame()
    frame.setObjectName(role)
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(22, 18, 22, 18)
    layout.setSpacing(9)
    return frame, layout


def divider():
    line = QFrame()
    line.setObjectName("line")
    line.setFixedHeight(1)
    return line
