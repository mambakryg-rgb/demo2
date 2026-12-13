COLOR_BG_MAIN = "#FFFFFF"
COLOR_BG_ACCENT = "#D2F6E7"
COLOR_HIGHLIGHT = "#70B2AF"
COLOR_OUT_OF_STOCK = "#FF8080"
COLOR_OLD_PRICE = "#FF0000"
COLOR_NEW_PRICE = "#000000"

FONT_FAMILY = "Calibri"

APP_STYLE = f"""
QWidget {{
    background-color: {COLOR_BG_MAIN};
    font-family: "{FONT_FAMILY}";
    font-size: 14px;
    color: #000000;
}}
QLabel {{
    font-family: "{FONT_FAMILY}";
    background-color: transparent;
}}
QLabel#TitleLabel {{
    font-family: "{FONT_FAMILY}";
    font-size: 22px;
    font-weight: bold;
}}
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QTextEdit {{
    font-family: "{FONT_FAMILY}";
    padding: 6px;
    border: 1px solid #888888;
    border-radius: 4px;
    font-size: 14px;
    background-color: white;
}}
QPushButton {{
    font-family: "{FONT_FAMILY}";
    background-color: {COLOR_HIGHLIGHT};
    color: white;
    border: none;
    padding: 8px 16px;
    border-radius: 4px;
    font-size: 14px;
    font-weight: bold;
}}
QPushButton:hover {{
    background-color: #5a9b98;
}}
QPushButton#GuestButton {{
    background-color: {COLOR_BG_ACCENT};
    color: black;
}}
QTableWidget {{
    font-family: "{FONT_FAMILY}";
    background-color: {COLOR_BG_MAIN};
    gridline-color: #CCCCCC;
    font-size: 14px;
}}
QHeaderView::section {{
    font-family: "{FONT_FAMILY}";
    background-color: {COLOR_BG_ACCENT};
    padding: 6px;
    border: 1px solid #CCCCCC;
    font-weight: bold;
    font-size: 14px;
}}
"""