import os
import sys
import html
from PyQt6.QtCore import Qt, QSize, QDate
from PyQt6.QtGui import QIcon, QPixmap, QFont
from PyQt6.QtWidgets import (
    QApplication, QWidget, QLabel, QLineEdit, QPushButton,
    QVBoxLayout, QHBoxLayout, QFormLayout, QMessageBox,
    QTableWidget, QTableWidgetItem, QHeaderView, QStackedWidget,
    QAbstractItemView, QFrame, QComboBox, QScrollArea,
    QSpinBox, QListWidget, QListWidgetItem, QDialog, QDialogButtonBox,
    QDateEdit
)
from db import (
    check_user, get_products, get_product_by_id, get_catalog_options,
    get_users_list, get_order_items, create_order, update_order_date,
    delete_order_item, get_orders, get_product_sizes, get_order
)
from styles import (
    APP_STYLE, FONT_FAMILY,
    COLOR_OUT_OF_STOCK, COLOR_OLD_PRICE, COLOR_NEW_PRICE
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))          # ← было file, стало __file__
RESOURCES_DIR = os.path.join(BASE_DIR, "resources", "products")


def resource_path(name):
    return os.path.join(RESOURCES_DIR, name)


def is_admin(role): return str(role).strip().casefold() == "администратор"


def is_manager(role): return str(role).strip().casefold() == "менеджер"


def is_staff(role): return str(role).strip().casefold() in ["администратор", "менеджер"]


def is_guest(role): return str(role).strip().casefold() == "гость"


def get_product_photo(product):
    photo_name = str(product.get("photo") or "").strip()
    if photo_name:
        full_path = os.path.join(RESOURCES_DIR, photo_name)
        if os.path.isfile(full_path):
            pixmap = QPixmap()
            pixmap.load(full_path)
            if not pixmap.isNull():
                return pixmap
    placeholder = os.path.join(RESOURCES_DIR, "picture.png")
    if os.path.isfile(placeholder):
        pix = QPixmap()
        pix.load(placeholder)
        if not pix.isNull():
            return pix
    return QPixmap()

def get_app_icon():
    """Загружает иконку приложения. Ищет в resources/products/ (как у вас)."""
    # Приоритет: .ico (лучше для Windows), затем .png
    candidates = [
        os.path.join(RESOURCES_DIR, "Icon.ico"),
        os.path.join(RESOURCES_DIR, "Icon.png"),
        os.path.join(RESOURCES_DIR, "Icon.JPG"),
    ]
    for path in candidates:
        if os.path.isfile(path):
            icon = QIcon(path)
            if not icon.isNull():
                print(f"[OK] Иконка загружена: {path}")   # для отладки, потом можно убрать
                return icon
    print("[WARN] Иконка не найдена ни по одному пути!")
    return QIcon()


# ============================================================
# Диалог просмотра состава заказа (для Менеджера и Администратора)
# ============================================================
class OrderDetailsDialog(QDialog):
    def __init__(self, order, items, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Состав заказа № {order.get('order_number', '')}")
        self.resize(800, 500)

        layout = QVBoxLayout(self)

        header = QLabel(
            f"<b>Заказ № {order.get('order_number')}</b><br>"
            f"Дата: {order.get('order_date')}<br>"
            f"Клиент: {(order.get('last_name') or '')} {(order.get('first_name') or '')} {(order.get('middle_name') or '')}"
        )
        header.setTextFormat(Qt.TextFormat.RichText)
        layout.addWidget(header)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(
            ["Модель (наименование)", "Производство", "Размер", "Кол-во", "Цена за ед.", "Сумма"]
        )
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)

        total = 0.0
        self.table.setRowCount(len(items))
        for row, i in enumerate(items):
            name = f"{i.get('product_name', '')}"
            manufacturer = i.get('manufacturer_name', '')
            size = i.get('size_value', '')
            qty = int(i.get('quantity', 0))
            price = float(i.get('price', 0))
            sum_line = qty * price
            total += sum_line

            self.table.setItem(row, 0, QTableWidgetItem(name))
            self.table.setItem(row, 1, QTableWidgetItem(manufacturer))
            self.table.setItem(row, 2, QTableWidgetItem(str(size)))
            self.table.setItem(row, 3, QTableWidgetItem(str(qty)))
            self.table.setItem(row, 4, QTableWidgetItem(f"{price:.2f} ₽"))
            self.table.setItem(row, 5, QTableWidgetItem(f"{sum_line:.2f} ₽"))

        layout.addWidget(self.table)

        total_lbl = QLabel(f"<b>ИТОГО по заказу: {total:.2f} ₽</b>")
        total_lbl.setTextFormat(Qt.TextFormat.RichText)
        total_lbl.setAlignment(Qt.AlignmentFlag.AlignRight)
        layout.addWidget(total_lbl)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        buttons.accepted.connect(self.accept)
        layout.addWidget(buttons)


# ============================================================
# Диалог редактирования заказа (ТОЛЬКО для Администратора)
# ============================================================
class EditOrderDialog(QDialog):
    def __init__(self, order_id, parent=None):
        super().__init__(parent)
        self.order_id = order_id
        self.setWindowTitle(f"Редактирование заказа № {order_id}")
        self.resize(850, 550)

        layout = QVBoxLayout(self)

        # Шапка: дата
        form = QFormLayout()
        self.date_edit = QDateEdit()
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDisplayFormat("yyyy-MM-dd")
        form.addRow("Дата заказа:", self.date_edit)
        layout.addLayout(form)

        # Таблица позиций
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(
            ["Модель", "Производство", "Размер", "Кол-во", "Цена за ед.", "Сумма"]
        )
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        layout.addWidget(self.table)

        btn_row = QHBoxLayout()
        btn_del = QPushButton("Удалить выбранную позицию")
        btn_del.clicked.connect(self.delete_selected_item)
        btn_row.addWidget(btn_del)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        self.total_lbl = QLabel("<b>ИТОГО: 0.00 ₽</b>")
        self.total_lbl.setTextFormat(Qt.TextFormat.RichText)
        self.total_lbl.setAlignment(Qt.AlignmentFlag.AlignRight)
        layout.addWidget(self.total_lbl)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.save_changes)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self.load_order()

    def load_order(self):
        order = get_order(self.order_id)
        if not order:
            QMessageBox.warning(self, "Ошибка", "Заказ не найден")
            self.reject()
            return
        qdate = QDate.fromString(str(order.get('order_date')), "yyyy-MM-dd")
        if qdate.isValid():
            self.date_edit.setDate(qdate)

        items = get_order_items(self.order_id)
        self._items = items
        self._order = order
        self.refresh_table()

    def refresh_table(self):
        self.table.setRowCount(0)
        total = 0.0
        for i in self._items:
            row = self.table.rowCount()
            self.table.insertRow(row)
            qty = int(i.get('quantity', 0))
            price = float(i.get('price', 0))
            sum_line = qty * price
            total += sum_line
            self.table.setItem(row, 0, QTableWidgetItem(i.get('product_name', '')))
            self.table.setItem(row, 1, QTableWidgetItem(i.get('manufacturer_name', '')))
            self.table.setItem(row, 2, QTableWidgetItem(str(i.get('size_value', ''))))
            self.table.setItem(row, 3, QTableWidgetItem(str(qty)))
            self.table.setItem(row, 4, QTableWidgetItem(f"{price:.2f} ₽"))
            self.table.setItem(row, 5, QTableWidgetItem(f"{sum_line:.2f} ₽"))
        self.total_lbl.setText(f"<b>ИТОГО: {total:.2f} ₽</b>")

    def delete_selected_item(self):
        row = self.table.currentRow()
        if row < 0 or row >= len(self._items):
            QMessageBox.warning(self, "Внимание", "Выберите позицию для удаления")
            return
        item = self._items[row]
        if QMessageBox.question(self, "Удаление позиции",
                                f"Удалить позицию '{item.get('product_name')}' из заказа?",
                                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                                ) != QMessageBox.StandardButton.Yes:
            return
        try:
            delete_order_item(self.order_id, item['order_item_id'])
            self._items = get_order_items(self.order_id)
            self.refresh_table()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось удалить позицию: {e}")

    def save_changes(self):
        new_date = self.date_edit.date().toString("yyyy-MM-dd")
        try:
            update_order_date(self.order_id, new_date)
            QMessageBox.information(self, "Успех", "Изменения сохранены")
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить: {e}")


# ============================================================
# Диалог создания заказа (для Менеджера и Администратора)
# ============================================================
class CreateOrderDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Создание заказа")
        self.resize(900, 600)
        self.cart = []

        layout = QVBoxLayout(self)

        # Выбор клиента
        client_row = QHBoxLayout()
        client_row.addWidget(QLabel("Клиент:"))
        self.client_combo = QComboBox()
        try:
            for u in get_users_list():
                fio = f"{u['last_name']} {u['first_name']} {(u.get('middle_name') or '')}".strip()
                self.client_combo.addItem(fio, u['id'])
        except Exception:
            pass
        client_row.addWidget(self.client_combo, 1)
        layout.addLayout(client_row)

        # Каталог с поиском
        search_row = QHBoxLayout()
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Поиск по наименованию товара...")
        self.search_edit.textChanged.connect(self.filter_products)
        search_row.addWidget(self.search_edit, 1)
        layout.addLayout(search_row)

        self.catalog_list = QListWidget()
        self.catalog_list.setSpacing(5)
        self.catalog_list.itemDoubleClicked.connect(self.add_to_cart)
        layout.addWidget(self.catalog_list, 2)

        # Корзина
        cart_lbl = QLabel("<b>Позиции заказа:</b>")
        cart_lbl.setTextFormat(Qt.TextFormat.RichText)
        layout.addWidget(cart_lbl)

        self.cart_table = QTableWidget(0, 5)
        self.cart_table.setHorizontalHeaderLabels(["Товар", "Размер", "Кол-во", "Цена", "Сумма"])
        self.cart_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.cart_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.cart_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        layout.addWidget(self.cart_table, 1)

        btn_row = QHBoxLayout()
        btn_remove = QPushButton("Удалить из заказа")
        btn_remove.clicked.connect(self.remove_from_cart)
        btn_row.addWidget(btn_remove)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        self.total_lbl = QLabel("<b>ИТОГО: 0.00 ₽</b>")
        self.total_lbl.setTextFormat(Qt.TextFormat.RichText)
        self.total_lbl.setAlignment(Qt.AlignmentFlag.AlignRight)
        layout.addWidget(self.total_lbl)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Оформить заказ")
        buttons.accepted.connect(self.create_order)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self.all_products = get_products()
        self.filter_products()

    def filter_products(self):
        query = self.search_edit.text().strip().casefold()
        self.catalog_list.clear()
        for p in self.all_products:
            if query and query not in (p.get('name') or '').casefold():
                continue
            item = QListWidgetItem(f"{p.get('name')} | {p.get('manufacturer_name')} | {float(p.get('price', 0)):.0f} ₽")
            item.setData(Qt.ItemDataRole.UserRole, p)
            self.catalog_list.addItem(item)

    def add_to_cart(self, list_item):
        p = list_item.data(Qt.ItemDataRole.UserRole)
        sizes = get_product_sizes(p['product_id'])
        if not sizes:
            QMessageBox.warning(self, "Внимание", "Нет доступных размеров")
            return

        dlg = QDialog(self)
        dlg.setWindowTitle(f"Выбор размера: {p.get('name')}")
        v = QVBoxLayout(dlg)
        form = QFormLayout()
        size_combo = QComboBox()
        for s in sizes:
            size_combo.addItem(f"Размер {s['value']} (остаток: {s['quantity']})", s)
        qty_spin = QSpinBox()
        qty_spin.setMinimum(1)

        def update_max():
            d = size_combo.currentData()
            if d:
                qty_spin.setMaximum(d['quantity'])

        size_combo.currentIndexChanged.connect(update_max)
        update_max()
        form.addRow("Размер:", size_combo)
        form.addRow("Количество:", qty_spin)
        v.addLayout(form)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(dlg.accept)
        bb.rejected.connect(dlg.reject)
        v.addWidget(bb)

        if dlg.exec() != QDialog.DialogCode.Accepted:
            return

        size_data = size_combo.currentData()
        qty = qty_spin.value()

        self.cart.append({
            'product_id': p['product_id'],
            'product_name': p.get('name'),
            'manufacturer_name': p.get('manufacturer_name'),
            'size_id': size_data['id'],
            'size_value': size_data['value'],
            'quantity': qty,
            'price': float(p.get('price', 0))
        })
        self.refresh_cart()

    def refresh_cart(self):
        self.cart_table.setRowCount(0)
        total = 0.0
        for c in self.cart:
            row = self.cart_table.rowCount()
            self.cart_table.insertRow(row)
            sum_line = c['quantity'] * c['price']
            total += sum_line
            self.cart_table.setItem(row, 0, QTableWidgetItem(c['product_name']))
            self.cart_table.setItem(row, 1, QTableWidgetItem(str(c['size_value'])))
            self.cart_table.setItem(row, 2, QTableWidgetItem(str(c['quantity'])))
            self.cart_table.setItem(row, 3, QTableWidgetItem(f"{c['price']:.2f} ₽"))
            self.cart_table.setItem(row, 4, QTableWidgetItem(f"{sum_line:.2f} ₽"))
        self.total_lbl.setText(f"<b>ИТОГО: {total:.2f} ₽</b>")

    def remove_from_cart(self):
        row = self.cart_table.currentRow()
        if row < 0 or row >= len(self.cart):
            QMessageBox.warning(self, "Внимание", "Выберите позицию")
            return
        self.cart.pop(row)
        self.refresh_cart()

    def create_order(self):
        if not self.cart:
            QMessageBox.warning(self, "Ошибка", "Заказ пуст")
            return
        user_id = self.client_combo.currentData()
        if not user_id:
            QMessageBox.warning(self, "Ошибка", "Выберите клиента")
            return
        db_items = [{
            'product_id': c['product_id'],
            'size_id': c['size_id'],
            'quantity': c['quantity']
        } for c in self.cart]
        try:
            create_order(user_id, db_items)
            QMessageBox.information(self, "Успех", "Заказ оформлен")
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось оформить заказ: {e}")


# ============================================================
# Главное окно
# ============================================================
class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("ООО «Обувь» — Система заказов")
        self.setWindowIcon(get_app_icon())
        self.resize(1100, 800)

        self.user_id = None
        self.role = "Гость"
        self.fio = "Гость"
        self.cart_items = []  # ТОЛЬКО для клиента
        self.all_products = []

        self.stacked_widget = QStackedWidget()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.stacked_widget)

        self.page_login = self.build_login_page()
        self.page_catalog = self.build_catalog_page()
        self.page_product = self.build_product_page()
        self.page_cart = self.build_cart_page()  # ТОЛЬКО для клиента
        self.page_orders = self.build_orders_page()

        self.stacked_widget.addWidget(self.page_login)
        self.stacked_widget.addWidget(self.page_catalog)
        self.stacked_widget.addWidget(self.page_product)
        self.stacked_widget.addWidget(self.page_cart)
        self.stacked_widget.addWidget(self.page_orders)
        self.stacked_widget.setCurrentWidget(self.page_login)

    # ==================== 1. ЛОГИН ====================
    def build_login_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(40, 30, 40, 30)
        layout.setSpacing(15)

        logo = QLabel()
        pix = get_product_photo({"photo": "Icon.png"})
        if not pix.isNull():
            logo.setPixmap(pix.scaled(140, 140, Qt.AspectRatioMode.KeepAspectRatio,
                                      Qt.TransformationMode.SmoothTransformation))
            logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(logo)

        title = QLabel("Вход в систему")
        title.setObjectName("TitleLabel")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        form = QFormLayout()
        self.login_edit = QLineEdit()
        self.login_edit.setPlaceholderText("Введите логин")
        form.addRow("Логин:", self.login_edit)
        layout.addLayout(form)

        login_btn = QPushButton("Войти")
        login_btn.clicked.connect(self.do_login)
        layout.addWidget(login_btn)

        guest_btn = QPushButton("Войти как гость")
        guest_btn.setObjectName("GuestButton")
        guest_btn.clicked.connect(self.do_guest_login)
        layout.addWidget(guest_btn)

        return page

    def do_login(self):
        login = self.login_edit.text().strip()
        if not login:
            QMessageBox.warning(self, "Ошибка", "Введите логин!")
            return
        try:
            user = check_user(login)
            if not user:
                QMessageBox.critical(self, "Доступ запрещен", "Пользователь не найден.")
                return
            self.user_id = user.get("user_id")
            self.role = user.get("role_name", "")
            self.fio = " ".join(
                str(part).strip() for part in (user.get("last_name"), user.get("first_name"), user.get("middle_name"))
                if part)
            self.apply_role_permissions()
            self.load_catalog_data()
            self.stacked_widget.setCurrentWidget(self.page_catalog)
        except Exception as e:
            QMessageBox.critical(self, "Ошибка БД", f"Сбой подключения: {e}")

    def do_guest_login(self):
        self.user_id = None
        self.role = "Гость"
        self.fio = "Гость"
        self.cart_items.clear()
        self.apply_role_permissions()
        self.load_catalog_data()
        self.stacked_widget.setCurrentWidget(self.page_catalog)

    def do_logout(self):
        self.user_id = None
        self.role = "Гость"
        self.cart_items.clear()
        self.login_edit.clear()
        self.stacked_widget.setCurrentWidget(self.page_login)

    # ==================== 2. КАТАЛОГ ====================
    def build_catalog_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(12, 12, 12, 12)

        top = QHBoxLayout()
        title = QLabel("Каталог товаров")
        title.setObjectName("TitleLabel")
        top.addWidget(title)
        top.addStretch()
        self.lbl_user_info = QLabel()
        top.addWidget(self.lbl_user_info)

        # Кнопка "Новый заказ" ТОЛЬКО для Менеджера и Администратора
        self.btn_create_order = QPushButton("Новый заказ")
        self.btn_create_order.clicked.connect(self.open_create_order_dialog)
        top.addWidget(self.btn_create_order)

        # Кнопка "Корзина" ТОЛЬКО для Клиента
        self.btn_cart = QPushButton("Корзина")
        self.btn_cart.clicked.connect(self.show_cart_page)
        top.addWidget(self.btn_cart)

        # Кнопка "Все заказы" для Менеджера и Администратора
        self.btn_orders = QPushButton("Все заказы")
        self.btn_orders.clicked.connect(self.show_orders_page)
        top.addWidget(self.btn_orders)

        btn_logout = QPushButton("Выйти")
        btn_logout.setObjectName("GuestButton")
        btn_logout.clicked.connect(self.do_logout)
        top.addWidget(btn_logout)

        layout.addLayout(top)

        self.search_panel = QWidget()
        search_layout = QHBoxLayout(self.search_panel)
        search_layout.setContentsMargins(0, 0, 0, 0)
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Поиск по названию или описанию...")
        self.search_edit.textChanged.connect(self.filter_catalog)
        search_layout.addWidget(self.search_edit, 2)

        self.category_combo = QComboBox()
        self.category_combo.currentIndexChanged.connect(self.filter_catalog)
        search_layout.addWidget(self.category_combo, 1)

        self.sort_combo = QComboBox()
        self.sort_combo.addItem("По умолчанию", "none")
        self.sort_combo.addItem("Цена: по возрастанию", "asc")
        self.sort_combo.addItem("Цена: по убыванию", "desc")
        self.sort_combo.currentIndexChanged.connect(self.filter_catalog)
        search_layout.addWidget(self.sort_combo, 1)

        layout.addWidget(self.search_panel)

        self.catalog_list = QListWidget()
        self.catalog_list.setSpacing(10)
        self.catalog_list.setStyleSheet("QListWidget { border: none; background: transparent; }")
        self.catalog_list.itemClicked.connect(self.on_catalog_item_clicked)
        layout.addWidget(self.catalog_list)

        try:
            options = get_catalog_options()
            self.category_combo.addItem("Все категории", None)
            for cat in options["categories"]:
                self.category_combo.addItem(cat["category_name"], cat["category_id"])
        except Exception:
            pass

        return page

    def apply_role_permissions(self):
        self.lbl_user_info.setText(f"{self.fio} ({self.role})")
        is_g = is_guest(self.role)
        is_s = is_staff(self.role)
        is_c = str(self.role).strip().casefold() == "клиент"

        # Корзина ТОЛЬКО для клиента
        self.btn_cart.setVisible(is_c)
        # Заказы для Менеджера и Администратора
        self.btn_orders.setVisible(is_s)
        # Новый заказ для Менеджера и Администратора
        self.btn_create_order.setVisible(is_s)
        # Поиск для всех кроме гостя
        self.search_panel.setVisible(not is_g)

    def load_catalog_data(self):
        try:
            self.all_products = get_products()
            self.filter_catalog()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка БД", f"Не удалось загрузить товары: {e}")

    def filter_catalog(self):
        if not hasattr(self, 'all_products'):
            return
        query = self.search_edit.text().strip().casefold()
        category_id = self.category_combo.currentData()
        sort_mode = self.sort_combo.currentData()
        filtered = []
        for p in self.all_products:
            if category_id is not None and p.get("category_id") != category_id:
                continue
            if query:
                text = f"{p.get('name', '')} {p.get('description', '')}".casefold()
                if query not in text:
                    continue
            filtered.append(p)
        if sort_mode == "asc":
            filtered.sort(key=lambda x: float(x.get("price") or 0))
        elif sort_mode == "desc":
            filtered.sort(key=lambda x: float(x.get("price") or 0), reverse=True)
        self.render_catalog(filtered)

    def render_catalog(self, products):
        self.catalog_list.clear()
        for p in products:
            price = float(p.get("price") or 0)
            total_stock = int(p.get("total_stock") or 0)
            discount = float(p.get("discount_percent") or 0)
            bg_color = COLOR_OUT_OF_STOCK if total_stock <= 3 else "#FFFFFF"
            stock_text = "много" if total_stock > 5 else "мало"

            item = QListWidgetItem()
            item.setSizeHint(QSize(0, 220))
            item.setData(Qt.ItemDataRole.UserRole, p.get("product_id"))

            card = QWidget()
            card.setStyleSheet(
                f"QWidget#Card {{ background-color: {bg_color}; border: 2px solid #333333; border-radius: 5px; }}")
            card.setObjectName("Card")
            card_layout = QHBoxLayout(card)

            pix = get_product_photo(p)
            photo_frame = QFrame()
            photo_frame.setFixedSize(158, 122)
            photo_frame.setStyleSheet("QFrame { background: white; border: 1px solid #333333; }")
            photo_label = QLabel()
            photo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            photo_label.setStyleSheet("border: none;")
            if not pix.isNull():
                photo_label.setPixmap(pix.scaled(145, 110, Qt.AspectRatioMode.KeepAspectRatio,
                                                 Qt.TransformationMode.SmoothTransformation))
            photo_layout = QVBoxLayout(photo_frame)
            photo_layout.addWidget(photo_label)
            card_layout.addWidget(photo_frame)

            details = QFrame()
            details.setStyleSheet("QFrame { background: transparent; border: none; }")
            details_layout = QVBoxLayout(details)

            name = html.escape(str(p.get("name") or ""))
            category = html.escape(str(p.get("category_name") or ""))
            manufacturer = html.escape(str(p.get("manufacturer_name") or ""))
            composition = html.escape(str(p.get("composition") or ""))

            lbl_title = QLabel(f"<b>{category} | {name}</b>")
            lbl_title.setWordWrap(True)
            details_layout.addWidget(lbl_title)

            lbl_man = QLabel(f"Производитель: {manufacturer}")
            lbl_man.setWordWrap(True)
            details_layout.addWidget(lbl_man)

            lbl_comp = QLabel(f"Состав: {composition}")
            lbl_comp.setWordWrap(True)
            details_layout.addWidget(lbl_comp)

            if discount > 0:
                final_price = price * (1 - discount / 100)
                price_text = (f'Цена: <s style="color:{COLOR_OLD_PRICE};">{price:.0f}</s> '
                              f'<b style="color:{COLOR_NEW_PRICE};">{final_price:.0f} ₽</b>')
            else:
                price_text = f"Цена: {price:.0f} ₽"
            lbl_price = QLabel(price_text)
            lbl_price.setTextFormat(Qt.TextFormat.RichText)
            details_layout.addWidget(lbl_price)

            lbl_stock = QLabel(f"Наличие: {stock_text}")
            details_layout.addWidget(lbl_stock)

            btn = QPushButton("Выбрать размер")
            btn.setStyleSheet(
                "QPushButton { background-color: #70B2AF; color: white; border: none; border-radius: 4px; "
                "padding: 6px; font-weight: bold; } QPushButton:hover { background-color: #5a9b98; }")
            btn.clicked.connect(lambda checked, pid=p.get("product_id"): self.show_product_page(pid))
            details_layout.addWidget(btn)

            card_layout.addWidget(details, 1)

            discount_frame = QFrame()
            discount_frame.setFixedWidth(115)
            discount_frame.setStyleSheet("QFrame { background: white; border: 1px solid #333333; }")
            discount_label = QLabel(f"Действующая\nскидка\n\n{discount:.0f}%")
            discount_label.setStyleSheet("border: none;")
            discount_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            disc_layout = QVBoxLayout(discount_frame)
            disc_layout.addWidget(discount_label)
            card_layout.addWidget(discount_frame)

            self.catalog_list.addItem(item)
            self.catalog_list.setItemWidget(item, card)

    def on_catalog_item_clicked(self, item):
        pid = item.data(Qt.ItemDataRole.UserRole)
        if pid:
            self.show_product_page(pid)

    # ==================== 3. ТОВАР ====================
    def build_product_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(12, 12, 12, 12)
        back_btn = QPushButton("Назад в каталог")
        back_btn.clicked.connect(lambda: self.stacked_widget.setCurrentWidget(self.page_catalog))
        layout.addWidget(back_btn)

        self.product_scroll = QScrollArea()
        self.product_scroll.setWidgetResizable(True)
        self.product_content = QWidget()
        self.product_layout = QVBoxLayout(self.product_content)
        self.product_scroll.setWidget(self.product_content)
        layout.addWidget(self.product_scroll)
        return page

    def show_product_page(self, product_id):
        while self.product_layout.count():
            item = self.product_layout.takeAt(0)
            if item.widget():
                item.widget().setParent(None)
            elif item.layout():
                self.clear_nested_layout(item.layout())
        try:
            p = get_product_by_id(product_id)
            if not p:
                return
            pix = get_product_photo(p)
            img_lbl = QLabel()
            if not pix.isNull():
                img_lbl.setPixmap(pix.scaled(300, 300, Qt.AspectRatioMode.KeepAspectRatio))
            self.product_layout.addWidget(img_lbl)
            self.product_layout.addWidget(QLabel(f"<h2>{html.escape(p['name'])}</h2>"))
            self.product_layout.addWidget(QLabel(f"<b>Производитель:</b> {html.escape(p['manufacturer_name'])}"))
            self.product_layout.addWidget(QLabel(f"<b>Категория:</b> {html.escape(p['category_name'])}"))
            self.product_layout.addWidget(QLabel(f"<b>Состав:</b> {html.escape(p.get('composition', ''))}"))
            self.product_layout.addWidget(QLabel(f"<b>Описание:</b> {html.escape(p.get('description', ''))}"))
            price = float(p.get("price", 0))
            self.product_layout.addWidget(QLabel(f"<b>Цена:</b> {price:.0f} ₽"))

            form = QFormLayout()
            self.size_combo = QComboBox()
            sizes = get_product_sizes(product_id)
            for s in sizes:
                self.size_combo.addItem(f"Размер {s['value']} (остаток: {s['quantity']})", s)
            self.qty_spin = QSpinBox()
            self.qty_spin.setRange(1, 1)
            self.size_combo.currentIndexChanged.connect(self.update_max_qty)
            self.update_max_qty()
            form.addRow("Размер:", self.size_combo)
            form.addRow("Количество:", self.qty_spin)
            self.product_layout.addLayout(form)

            # Кнопка "Добавить в корзину" ТОЛЬКО для клиента
            if str(self.role).strip().casefold() == "клиент":
                add_btn = QPushButton("Добавить в корзину")
                add_btn.clicked.connect(lambda: self.add_to_cart(p))
                self.product_layout.addWidget(add_btn)

            self.product_layout.addStretch()
            self.stacked_widget.setCurrentWidget(self.page_product)
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось открыть товар: {e}")

    def clear_nested_layout(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                item.widget().setParent(None)
            elif item.layout():
                self.clear_nested_layout(item.layout())

    def update_max_qty(self):
        data = self.size_combo.currentData()
        if data:
            self.qty_spin.setMaximum(data["quantity"])

    def add_to_cart(self, product):
        data = self.size_combo.currentData()
        if not data:
            QMessageBox.warning(self, "Ошибка", "Нет в наличии.")
            return
        for item in self.cart_items:
            if item['product']['id'] == product['id'] and item['size_id'] == data['id']:
                item['qty'] += self.qty_spin.value()
                QMessageBox.information(self, "Успех", "Количество обновлено в корзине.")
                return
        self.cart_items.append({
            'product': product,
            'size_id': data['id'],
            'size_val': data['value'],
            'qty': self.qty_spin.value()
        })
        QMessageBox.information(self, "Успех", "Товар добавлен в корзину.")

    # ==================== 4. КОРЗИНА (ТОЛЬКО для клиента) ====================
    def build_cart_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(12, 12, 12, 12)
        top = QHBoxLayout()
        back_btn = QPushButton("Назад в каталог")
        back_btn.clicked.connect(lambda: self.stacked_widget.setCurrentWidget(self.page_catalog))
        top.addWidget(back_btn)
        top.addStretch()
        top.addWidget(QLabel("Корзина / Оформление заказа"))
        layout.addLayout(top)

        self.cart_table = QTableWidget(0, 4)
        self.cart_table.setHorizontalHeaderLabels(["Товар", "Размер", "Кол-во", "Стоимость"])
        self.cart_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.cart_table)

        btn_layout = QHBoxLayout()
        btn_layout.addWidget(QPushButton("Удалить выбранное", clicked=self.remove_cart_item))
        btn_layout.addWidget(QPushButton("Оформить заказ", clicked=self.checkout))
        layout.addLayout(btn_layout)
        return page

    def show_cart_page(self):
        self.cart_table.setRowCount(0)
        self.cart_table.setRowCount(len(self.cart_items))
        for row, item in enumerate(self.cart_items):
            p = item['product']
            self.cart_table.setItem(row, 0, QTableWidgetItem(p['name']))
            self.cart_table.setItem(row, 1, QTableWidgetItem(str(item['size_val'])))
            qty_spin = QSpinBox()
            qty_spin.setRange(1, 999)
            qty_spin.setValue(item['qty'])
            qty_spin.valueChanged.connect(lambda val, r=row: self.update_cart_qty(r, val))
            self.cart_table.setCellWidget(row, 2, qty_spin)
            cost = float(p.get("price") or 0) * item['qty']
            self.cart_table.setItem(row, 3, QTableWidgetItem(f"{cost:.0f} ₽"))
        self.stacked_widget.setCurrentWidget(self.page_cart)

    def update_cart_qty(self, row, val):
        if row < len(self.cart_items):
            self.cart_items[row]['qty'] = val
            p = self.cart_items[row]['product']
            cost = float(p.get("price") or 0) * val
            self.cart_table.setItem(row, 3, QTableWidgetItem(f"{cost:.0f} ₽"))

    def remove_cart_item(self):
        row = self.cart_table.currentRow()
        if row >= 0:
            self.cart_items.pop(row)
            self.show_cart_page()

    def checkout(self):
        if not self.cart_items:
            QMessageBox.warning(self, "Ошибка", "Корзина пуста!")
            return
        user_id = self.user_id
        if not user_id:
            QMessageBox.warning(self, "Ошибка", "Не удалось определить клиента.")
            return
        db_items = [{"product_id": i['product']['id'], "size_id": i['size_id'], "quantity": i['qty']} for i in
                    self.cart_items]
        try:
            create_order(user_id, db_items)
            QMessageBox.information(self, "Успех", "Заказ оформлен!")
            self.cart_items.clear()
            self.load_catalog_data()
            self.stacked_widget.setCurrentWidget(self.page_catalog)
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось оформить заказ: {e}")

    # ==================== 5. ЗАКАЗЫ (для Менеджера и Администратора) ====================
    def build_orders_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(12, 12, 12, 12)

        top = QHBoxLayout()
        back_btn = QPushButton("Назад в каталог")
        back_btn.clicked.connect(lambda: self.stacked_widget.setCurrentWidget(self.page_catalog))
        top.addWidget(back_btn)
        top.addStretch()
        top.addWidget(QLabel("Список заказов"))
        layout.addLayout(top)

        btn_layout = QHBoxLayout()
        btn_layout.addWidget(QPushButton("Просмотр состава", clicked=self.view_order_details))
        # Редактирование ТОЛЬКО для Администратора
        self.btn_edit_order = QPushButton("Редактировать заказ")
        self.btn_edit_order.clicked.connect(self.edit_order_action)
        btn_layout.addWidget(self.btn_edit_order)
        layout.addLayout(btn_layout)

        self.orders_table = QTableWidget(0, 4)
        self.orders_table.setHorizontalHeaderLabels(["ID", "Номер", "Дата", "Клиент (ФИО)"])
        self.orders_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.orders_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.orders_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        layout.addWidget(self.orders_table)
        return page

    def show_orders_page(self):
        try:
            orders = get_orders()
            self.orders_table.setRowCount(0)
            self.orders_table.setRowCount(len(orders))
            for row, o in enumerate(orders):
                self.orders_table.setItem(row, 0, QTableWidgetItem(str(o["id"])))
                self.orders_table.setItem(row, 1, QTableWidgetItem(str(o["order_number"])))
                self.orders_table.setItem(row, 2, QTableWidgetItem(str(o["order_date"])))
                client = f"{o.get('last_name', '')} {o.get('first_name', '')} {o.get('middle_name', '')}".strip()
                self.orders_table.setItem(row, 3, QTableWidgetItem(client))
            # Кнопка редактирования ТОЛЬКО для Администратора
            self.btn_edit_order.setVisible(is_admin(self.role))
            self.stacked_widget.setCurrentWidget(self.page_orders)
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить заказы: {e}")

    def get_selected_order_id(self):
        row = self.orders_table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "Внимание", "Выберите заказ из списка.")
            return None
        return int(self.orders_table.item(row, 0).text())

    def view_order_details(self):
        oid = self.get_selected_order_id()
        if not oid:
            return
        try:
            order = get_order(oid)
            items = get_order_items(oid)
            dlg = OrderDetailsDialog(order, items, self)
            dlg.exec()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить состав заказа: {e}")

    def edit_order_action(self):
        oid = self.get_selected_order_id()
        if not oid:
            return
        dlg = EditOrderDialog(oid, self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.show_orders_page()
            self.load_catalog_data()

    def open_create_order_dialog(self):
        dlg = CreateOrderDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.show_orders_page()
            self.load_catalog_data()


def main():
    app = QApplication(sys.argv)
    app.setStyleSheet(APP_STYLE)
    app.setFont(QFont(FONT_FAMILY, 10))
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()