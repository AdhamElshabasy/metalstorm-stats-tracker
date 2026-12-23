"""Unified obsidian-black futuristic HUD stylesheet for the Metalstorm desktop app."""

DARK_QSS = """
QMainWindow, QDialog {
    background-color: #070a0f;
    color: #f4f8fc;
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 14px;
}

QWidget {
    background-color: #070a0f;
    color: #f4f8fc;
}

QLabel {
    background-color: transparent;
}

QFrame#HeaderBar {
    background: qlineargradient(
        x1: 0, y1: 0, x2: 0, y2: 1,
        stop: 0 #0c1521,
        stop: 1 #070a0f
    );
    border-bottom: 1px solid #182a3b;
}

QFrame#KpiCard, QFrame#HighlightCard, QFrame#StatTile, QFrame#InspectorPanel {
    background-color: #0c131d;
    border: 1px solid #1a2838;
    border-radius: 10px;
}

QFrame#KpiCard:hover, QFrame#HighlightCard:hover, QFrame#StatTile:hover {
    border: 1px solid #2e6782;
    background-color: #0f1926;
}

QFrame#AircraftCard {
    background-color: #0c131d;
    border: 1px solid #1a2838;
    border-radius: 10px;
}

QFrame#AircraftCard:hover {
    border: 1px solid #2e6782;
    background-color: #101b29;
}

QFrame#AircraftCardSelected {
    background-color: #101f2f;
    border: 1px solid #5ad9ff;
    border-radius: 10px;
}

QFrame#AircraftCardLocked {
    background-color: #0a0f17;
    border: 1px solid #15202e;
    border-radius: 10px;
}

QFrame#AircraftCardLocked:hover {
    border: 1px solid #263a4f;
    background-color: #0e1621;
}

QFrame#SectionGroupCard {
    background-color: #0a1018;
    border: 1px solid #182534;
    border-radius: 10px;
}

QFrame#AircraftCard[hudCorners="true"],
QFrame#AircraftCardSelected[hudCorners="true"],
QFrame#AircraftCardLocked[hudCorners="true"],
QFrame#SectionGroupCard[hudCorners="true"] {
    border-radius: 0px;
}

QFrame#SpecCell {
    background-color: #080e16;
    border: 1px solid #172331;
    border-radius: 6px;
}

QLabel#AppTitle {
    font-size: 19px;
    font-weight: 700;
    color: #f4f8fc;
    letter-spacing: 1px;
}

QLabel#Eyebrow {
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 11px;
    font-weight: 700;
    color: #5ad9ff;
    letter-spacing: 1.5px;
    text-transform: uppercase;
}

QComboBox#PilotBadge {
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 13px;
    font-weight: 700;
    color: #6ee2ff;
    background-color: #0c1d2b;
    border: 1px solid #235066;
    border-radius: 6px;
    padding: 5px 11px;
}

QComboBox#PilotBadge:hover {
    background-color: #102638;
    border-color: #3a84a8;
}

QComboBox#PilotBadge:focus {
    border-color: #5ad9ff;
}

QComboBox#PilotBadge::drop-down {
    border: none;
    width: 22px;
}

QComboBox#PilotBadge QAbstractItemView {
    background-color: #0a1520;
    color: #dce9f5;
    selection-background-color: #11435a;
    selection-color: #6ee2ff;
    border: 1px solid #235066;
    padding: 4px;
    outline: none;
}

QLabel#SessionPillActive {
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 12px;
    font-weight: 600;
    color: #5eeaa0;
    background-color: #092117;
    border: 1px solid #1a5436;
    border-radius: 6px;
    padding: 5px 10px;
}

QLabel#SessionPillOffline {
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 12px;
    font-weight: 600;
    color: #fbbf24;
    background-color: #241b07;
    border: 1px solid #594112;
    border-radius: 6px;
    padding: 5px 10px;
}

QLabel#KpiTitle {
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 11.5px;
    font-weight: 700;
    color: #9fb3c8;
    letter-spacing: 0.8px;
    text-transform: uppercase;
}

QLabel#KpiValue {
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 25px;
    font-weight: 700;
    color: #f8fbff;
}

QLabel#KpiDeltaPositive {
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 12px;
    font-weight: 600;
    color: #4ade80;
}

QLabel#KpiDeltaNeutral {
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 12px;
    color: #9fb3c8;
}

QLabel#KpiDeltaNegative {
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 12px;
    font-weight: 600;
    color: #f87171;
}

QLabel#SectionHeader {
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 12.5px;
    font-weight: 700;
    color: #9cd4e8;
    letter-spacing: 1.2px;
    text-transform: uppercase;
}

QLabel#Chip {
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 12px;
    font-weight: 700;
    color: #dce9f5;
    background-color: #0d1622;
    border: 1px solid #2a3e54;
    border-radius: 5px;
    padding: 3px 8px;
}

QLabel#ChipAccent {
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 12px;
    font-weight: 700;
    color: #6ee2ff;
    background-color: #0d2230;
    border: 1px solid #2f6a85;
    border-radius: 5px;
    padding: 3px 8px;
}

QLabel#ChipGold {
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 12px;
    font-weight: 700;
    color: #fcd34d;
    background-color: #241c09;
    border: 1px solid #634d16;
    border-radius: 5px;
    padding: 3px 8px;
}

QLabel#ChipOwned {
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 11px;
    font-weight: 700;
    color: #5eeaa0;
    background-color: #0b291c;
    border: 1px solid #1f6642;
    border-radius: 4px;
    padding: 2px 7px;
}

QLabel#ChipLocked {
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 11px;
    font-weight: 700;
    color: #9fb3c8;
    background-color: #0d1520;
    border: 1px solid #233345;
    border-radius: 4px;
    padding: 2px 7px;
}

QLabel#TraitTag {
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 11.5px;
    font-weight: 600;
    color: #cde0f0;
    background-color: #0d1622;
    border: 1px solid #23364b;
    border-radius: 4px;
    padding: 4px 9px;
}

QPushButton {
    background-color: #0d1622;
    color: #dce9f5;
    border: 1px solid #26394e;
    border-radius: 6px;
    padding: 7px 14px;
    font-weight: 600;
}

QPushButton:hover {
    background-color: #142336;
    border-color: #3d6382;
}

QPushButton:disabled {
    background-color: #0a1017;
    color: #55667a;
    border-color: #16202c;
}

QPushButton#PrimaryButton {
    background-color: #0b3c52;
    color: #f4f8fc;
    border: 1px solid #5ad9ff;
}

QPushButton#PrimaryButton:hover {
    background-color: #10526e;
}

QPushButton#PrimaryButton:disabled {
    background-color: #0c2330;
    color: #6d8999;
    border-color: #1b3b4c;
}

QPushButton#DangerButton {
    background-color: #241115;
    color: #fca5a5;
    border: 1px solid #6b242e;
}

QPushButton#DangerButton:hover {
    background-color: #381920;
}

QLineEdit, QComboBox {
    background-color: #0a1018;
    color: #f4f8fc;
    border: 1px solid #24364a;
    border-radius: 6px;
    padding: 7px 10px;
}

QLineEdit:focus, QComboBox:focus {
    border-color: #5ad9ff;
}

QComboBox::drop-down {
    border: none;
    width: 24px;
}

QComboBox QAbstractItemView {
    background-color: #0a1018;
    color: #f4f8fc;
    selection-background-color: #11435a;
    border: 1px solid #263a4f;
}

QTabWidget {
    background-color: #070a0f;
}

QTabWidget::pane {
    background-color: #070a0f;
    border: 1px solid #182534;
    border-top: 1px solid #21374d;
    border-radius: 8px;
    top: -1px;
}

QTabBar {
    background-color: #070a0f;
}

QTabBar::tab {
    background-color: #0a0f17;
    color: #8fa6bd;
    padding: 9px 18px;
    margin-right: 5px;
    border-top-left-radius: 7px;
    border-top-right-radius: 7px;
    border: 1px solid #162230;
    border-bottom: none;
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 12.5px;
    font-weight: 700;
    letter-spacing: 0.4px;
}

QTabBar::tab:hover {
    background-color: #0e1824;
    color: #d7e7f5;
    border-color: #243b52;
}

QTabBar::tab:selected {
    background-color: #0d1d2c;
    color: #6ee2ff;
    border: 1px solid #2e6a87;
    border-top: 2px solid #5ad9ff;
    border-bottom: none;
}

QStackedWidget {
    background-color: #070a0f;
}

QTableWidget {
    background-color: #090e16;
    alternate-background-color: #0d1521;
    gridline-color: #162230;
    border: 1px solid #182534;
    border-radius: 6px;
    selection-background-color: #113a4f;
    selection-color: #f8fbff;
    font-size: 13.5px;
}

QHeaderView::section {
    background-color: #0d1622;
    color: #b6d2e6;
    padding: 9px 10px;
    border: none;
    border-bottom: 1px solid #1b2a3b;
    border-right: 1px solid #15212f;
    font-family: "Segoe UI", Arial, sans-serif;
    font-weight: 700;
    font-size: 12px;
    text-transform: uppercase;
}

QPlainTextEdit {
    background-color: #080c12;
    color: #dce9f5;
    border: 1px solid #182534;
    border-radius: 6px;
    font-family: "Cascadia Code", "Consolas", monospace;
    font-size: 13px;
}

QTextBrowser {
    background-color: #080c12;
    color: #dce9f5;
    border: 1px solid #182534;
    border-radius: 6px;
    padding: 8px 10px;
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 13px;
}

QScrollArea {
    background-color: #070a0f;
    border: none;
}

QScrollArea > QWidget > QWidget {
    background-color: #070a0f;
}

QSplitter {
    background-color: #070a0f;
}

QSplitter::handle {
    background-color: #14202e;
    border-radius: 3px;
}

QSplitter::handle:hover {
    background-color: #2e6a87;
}

QScrollBar:vertical {
    background: #070a0f;
    width: 10px;
    margin: 0;
}

QScrollBar::handle:vertical {
    background: #1b2b3d;
    min-height: 28px;
    border-radius: 5px;
}

QScrollBar::handle:vertical:hover {
    background: #2f5e78;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}

QStatusBar {
    background-color: #070a0f;
    color: #9fb8cc;
    border-top: 1px solid #162230;
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 12px;
}

QProgressBar {
    background-color: #0a1018;
    border: 1px solid #24364a;
    border-radius: 6px;
    text-align: center;
    color: #f4f8fc;
    font-weight: 700;
    font-size: 11.5px;
}

QProgressBar::chunk {
    background: qlineargradient(
        x1: 0, y1: 0, x2: 1, y2: 0,
        stop: 0 #0b6d94,
        stop: 1 #5ad9ff
    );
    border-radius: 5px;
}
"""
