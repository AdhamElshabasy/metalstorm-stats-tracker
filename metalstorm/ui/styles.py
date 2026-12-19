"""Futuristic dark tactical HUD stylesheet inspired by the Metalstorm hangar reference."""

DARK_QSS = """
QMainWindow, QDialog {
    background-color: #070a0f;
    color: #f4f8fc;
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 14px;
}

QWidget {
    color: #f4f8fc;
}

QFrame#HeaderBar {
    background-color: #09121c;
    border-bottom: 1px solid #1b2634;
}

QFrame#KpiCard, QFrame#HighlightCard, QFrame#StatTile, QFrame#InspectorPanel {
    background-color: #0d141d;
    border: 1px solid #1b2634;
    border-radius: 10px;
}

QFrame#KpiCard:hover, QFrame#HighlightCard:hover, QFrame#StatTile:hover {
    border: 1px solid #2b5c72;
    background-color: #101b27;
}

QFrame#AircraftCard {
    background-color: #0d1520;
    border: 1px solid #1b2634;
    border-radius: 10px;
}

QFrame#AircraftCard:hover {
    border: 1px solid #2d627a;
    background-color: #101c2a;
}

QFrame#AircraftCardSelected {
    background-color: #111f2e;
    border: 1px solid #5ad9ff;
    border-radius: 10px;
}

QFrame#AircraftCardLocked {
    background-color: #0a1017;
    border: 1px solid #16202c;
    border-radius: 10px;
}

QFrame#AircraftCardLocked:hover {
    border: 1px solid #28394c;
    background-color: #0d1520;
}

QFrame#SectionGroupCard {
    background-color: #0b121a;
    border: 1px solid #1b2634;
    border-radius: 10px;
}

QFrame#SpecCell {
    background-color: #0a1119;
    border: 1px solid #16202c;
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
    color: #7cd4f0;
    letter-spacing: 1.4px;
    text-transform: uppercase;
}

QLabel#PilotBadge {
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 13px;
    font-weight: 700;
    color: #6ee2ff;
    background-color: #0c1d2a;
    border: 1px solid #235066;
    border-radius: 5px;
    padding: 5px 11px;
}

QLabel#SessionPillActive {
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 12px;
    font-weight: 600;
    color: #5eeaa0;
    background-color: #092117;
    border: 1px solid #1a5436;
    border-radius: 5px;
    padding: 5px 10px;
}

QLabel#SessionPillOffline {
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 12px;
    font-weight: 600;
    color: #fbbf24;
    background-color: #241b07;
    border: 1px solid #594112;
    border-radius: 5px;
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
    background-color: #0e1824;
    border: 1px solid #2d4259;
    border-radius: 4px;
    padding: 3px 8px;
}

QLabel#ChipAccent {
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 12px;
    font-weight: 700;
    color: #6ee2ff;
    background-color: #0d2230;
    border: 1px solid #2f6a85;
    border-radius: 4px;
    padding: 3px 8px;
}

QLabel#ChipGold {
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 12px;
    font-weight: 700;
    color: #fcd34d;
    background-color: #261e0a;
    border: 1px solid #634d16;
    border-radius: 4px;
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
    background-color: #101822;
    border: 1px solid #263648;
    border-radius: 4px;
    padding: 2px 7px;
}

QLabel#TraitTag {
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 11.5px;
    font-weight: 600;
    color: #cde0f0;
    background-color: #0f1a26;
    border: 1px solid #25384d;
    border-radius: 4px;
    padding: 4px 9px;
}

QPushButton {
    background-color: #0d1621;
    color: #c8dced;
    border: 1px solid #28394c;
    border-radius: 6px;
    padding: 7px 14px;
    font-weight: 600;
}

QPushButton:hover {
    background-color: #142233;
    border-color: #3d5d7a;
}

QPushButton:disabled {
    background-color: #0a1017;
    color: #55667a;
    border-color: #16202c;
}

QPushButton#PrimaryButton {
    background-color: #0b3c52;
    color: #e9f2fb;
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
    background-color: #0a1119;
    color: #e9f2fb;
    border: 1px solid #28394c;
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
    background-color: #0a1119;
    color: #e9f2fb;
    selection-background-color: #11435a;
    border: 1px solid #28394c;
}

QTabWidget::pane {
    border: 1px solid #1b2634;
    border-radius: 8px;
    background-color: #080d14;
}

QTabBar::tab {
    background-color: #0b121a;
    color: #9fb3c8;
    padding: 9px 18px;
    margin-right: 4px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    border: 1px solid #1b2634;
    border-bottom: none;
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 12.5px;
    font-weight: 700;
    letter-spacing: 0.4px;
}

QTabBar::tab:selected {
    background-color: #102030;
    color: #6ee2ff;
    border-color: #2f6a85;
}

QTableWidget {
    background-color: #0a1018;
    alternate-background-color: #0e1724;
    gridline-color: #1b2838;
    border: 1px solid #1b2634;
    border-radius: 6px;
    selection-background-color: #113a4f;
    selection-color: #f8fbff;
    font-size: 13.5px;
}

QHeaderView::section {
    background-color: #101c2a;
    color: #b6d2e6;
    padding: 9px 10px;
    border: none;
    border-bottom: 1px solid #1b2634;
    border-right: 1px solid #16202c;
    font-family: "Segoe UI", Arial, sans-serif;
    font-weight: 700;
    font-size: 12px;
    text-transform: uppercase;
}

QPlainTextEdit {
    background-color: #080c12;
    color: #dce9f5;
    border: 1px solid #1b2634;
    border-radius: 6px;
    font-family: "Cascadia Code", "Consolas", monospace;
    font-size: 13px;
}

QScrollArea {
    background-color: #080d14;
    border: none;
}

QSplitter::handle {
    background-color: #162230;
    border-radius: 3px;
}

QSplitter::handle:hover {
    background-color: #2b5c72;
}

QScrollBar:vertical {
    background: #080d14;
    width: 10px;
    margin: 0;
}

QScrollBar::handle:vertical {
    background: #1e2f42;
    min-height: 28px;
    border-radius: 5px;
}

QScrollBar::handle:vertical:hover {
    background: #2f5770;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}

QStatusBar {
    background-color: #09111a;
    color: #a8c4d9;
    border-top: 1px solid #1b2634;
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 12px;
}
"""
