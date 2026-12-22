STYLE = """
QWidget { color: #e9f1ef; font-size: 14px; }
QWidget#root, QScrollArea, QWidget#content { background: #0c1217; }
QScrollArea { border: none; }
QLabel { background: transparent; }
QWidget#rail { background: #131b21; border-right: 1px solid #29343b; }
QFrame#panel, QFrame#hero { background: #172128; border: 1px solid #2a3840; border-radius: 14px; }
QFrame#hero { background: #172b2c; border-color: #314846; }
QLabel#brand { font-size: 26px; font-weight: 700; }
QLabel#pageTitle { font-size: 32px; font-weight: 700; }
QLabel#heading { font-size: 18px; font-weight: 650; }
QLabel#metric { font-size: 26px; font-weight: 650; }
QLabel#hint, QLabel#section, QLabel#crumb { color: #a6b5bb; }
QLabel#section { font-size: 11px; font-weight: 650; letter-spacing: 1.5px; }
QLabel#mint { color: #a5e8cd; font-weight: 650; }
QPushButton, QComboBox { background: #233139; border: 1px solid #3b4c54;
    border-radius: 7px; padding: 8px 13px; color: #e9f1ef; }
QPushButton:hover, QComboBox:hover { background: #2c3d44; border-color: #64827c; }
QPushButton:focus, QComboBox:focus { border: 1px solid #99dcc1; }
QPushButton#nav { text-align: left; padding: 10px 12px; border: 1px solid transparent;
    background: transparent; color: #becccf; }
QPushButton#nav:hover { background: #202e34; }
QPushButton#nav:checked { color: #b6f2d7; background: #223a34; }
QPushButton#nav:focus { border-color: #81b8a2; }
QPushButton#link { color: #acead2; background: transparent; border: 1px solid #3b514d; }
QFrame#line { background: #304048; max-height: 1px; }
QComboBox QAbstractItemView { background: #1b2930; color: #e9f1ef; selection-background-color: #38594d; }
QScrollBar:vertical { width: 9px; background: #10181e; }
QScrollBar::handle:vertical { background: #34424a; border-radius: 4px; min-height: 30px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QToolTip { color: #e9f1ef; background: #233139; border: 1px solid #4f646b; }
QPushButton#primary { background: #a5e8cd; color: #142d26; border-color: #a5e8cd; font-weight: 650; }
QPushButton#primary:hover { background: #c1f6e1; }
QProgressBar { background: #30413f; border: none; border-radius: 2px; }
QProgressBar::chunk { background: #85d9b7; border-radius: 2px; }
QTableView, QLineEdit, QSpinBox { background: #172128; color: #e9f1ef;
    border: 1px solid #304048; selection-background-color: #365c51; gridline-color: #2a3840; }
QLineEdit, QSpinBox { padding: 6px; border-radius: 5px; }
QHeaderView::section, QTableCornerButton::section { background: #233139;
    color: #c7d9d4; padding: 6px; border: 1px solid #304048; }
"""
