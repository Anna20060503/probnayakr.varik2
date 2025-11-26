import sys
import mysql.connector
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QTableWidget, QTableWidgetItem,
                             QTabWidget, QPushButton, QLabel, QLineEdit,
                             QTextEdit, QComboBox, QDialog, QFormLayout,
                             QMessageBox, QFileDialog, QGroupBox, QDateEdit,
                             QHeaderView, QSplitter, QListWidget, QSpinBox)
from PyQt6.QtCore import Qt, QDate
from PyQt6.QtGui import QIcon
import datetime
import os

# Конфигурация базы данных - ПОДСТАВЬТЕ ВАШ ПАРОЛЬ!
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'anna20060503',  # Ваш пароль
    'database': 'service_center',
    'port': 3306
}


class LoginWindow(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Вход в систему сервисного центра")
        self.setFixedSize(350, 200)

        layout = QFormLayout()

        self.login_edit = QLineEdit()
        self.login_edit.setText('admin')  # Для тестирования
        self.password_edit = QLineEdit()
        self.password_edit.setText('admin123')  # Для тестирования
        self.password_edit.setEchoMode(QLineEdit.EchoMode.Password)

        layout.addRow("Логин:", self.login_edit)
        layout.addRow("Пароль:", self.password_edit)

        self.login_btn = QPushButton("Войти")
        self.login_btn.clicked.connect(self.authenticate)
        layout.addRow(self.login_btn)

        # Тестовые данные для быстрого входа
        test_layout = QHBoxLayout()
        test_layout.addWidget(QLabel("Тест:"))
        operator_btn = QPushButton("Оператор")
        operator_btn.clicked.connect(lambda: self.set_test_credentials('operator1', 'operator123'))
        master_btn = QPushButton("Мастер")
        master_btn.clicked.connect(lambda: self.set_test_credentials('master1', 'master123'))
        admin_btn = QPushButton("Админ")
        admin_btn.clicked.connect(lambda: self.set_test_credentials('admin', 'admin123'))

        test_layout.addWidget(operator_btn)
        test_layout.addWidget(master_btn)
        test_layout.addWidget(admin_btn)
        layout.addRow(test_layout)

        self.setLayout(layout)
        self.db_connection = self.create_connection()
        self.user_data = None

    def set_test_credentials(self, login, password):
        self.login_edit.setText(login)
        self.password_edit.setText(password)

    def create_connection(self):
        try:
            connection = mysql.connector.connect(**DB_CONFIG)
            print("Успешное подключение к базе данных!")
            return connection
        except mysql.connector.Error as e:
            QMessageBox.critical(self, "Ошибка подключения",
                                 f"Не удалось подключиться к базе данных:\n{e}\n\n"
                                 f"Проверьте:\n"
                                 f"1. Запущен ли MySQL сервер\n"
                                 f"2. Правильность параметров подключения\n"
                                 f"3. Существует ли база данных 'service_center'")
            return None

    def authenticate(self):
        if not self.db_connection:
            QMessageBox.critical(self, "Ошибка", "Нет подключения к базе данных")
            return None

        login = self.login_edit.text()
        password = self.password_edit.text()

        if not login or not password:
            QMessageBox.warning(self, "Ошибка", "Введите логин и пароль")
            return None

        cursor = self.db_connection.cursor()
        try:
            cursor.execute("SELECT id, role, full_name FROM users WHERE login = %s AND password = %s",
                           (login, password))
            user = cursor.fetchone()

            if user:
                self.user_data = user
                self.accept()
                return user
            else:
                QMessageBox.warning(self, "Ошибка", "Неверный логин или пароль")
                return None
        except mysql.connector.Error as e:
            QMessageBox.critical(self, "Ошибка базы данных", f"Ошибка при выполнении запроса: {e}")
            return None


class MainWindow(QMainWindow):
    def __init__(self, user_id, user_role, user_name, db_connection):
        super().__init__()
        self.user_id = user_id
        self.user_role = user_role
        self.user_name = user_name
        self.db_connection = db_connection

        self.setWindowTitle(f"Система учета заявок - {user_name} ({user_role})")
        self.setGeometry(100, 100, 1200, 800)

        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.layout = QVBoxLayout(self.central_widget)

        # Заголовок с информацией о пользователе
        header_label = QLabel(f"Добро пожаловать, {user_name}! Роль: {user_role}")
        header_label.setStyleSheet("font-size: 14px; font-weight: bold; padding: 10px;")
        self.layout.addWidget(header_label)

        self.create_tabs()
        self.load_data()

    def create_tabs(self):
        self.tabs = QTabWidget()

        # Вкладка заявок
        self.tickets_tab = QWidget()
        self.setup_tickets_tab()
        self.tabs.addTab(self.tickets_tab, "Заявки")

        # Вкладка клиентов (только для оператора и модератора)
        if self.user_role in ['operator', 'moderator']:
            self.clients_tab = QWidget()
            self.setup_clients_tab()
            self.tabs.addTab(self.clients_tab, "Клиенты")

        # Вкладка отчетов
        if self.user_role == 'moderator':
            self.reports_tab = QWidget()
            self.setup_reports_tab()
            self.tabs.addTab(self.reports_tab, "Отчеты")

        self.layout.addWidget(self.tabs)

    def setup_tickets_tab(self):
        layout = QVBoxLayout()

        # Панель управления
        control_layout = QHBoxLayout()

        self.add_ticket_btn = QPushButton("Новая заявка")
        self.add_ticket_btn.clicked.connect(self.show_add_ticket_dialog)
        control_layout.addWidget(self.add_ticket_btn)

        self.refresh_btn = QPushButton("Обновить")
        self.refresh_btn.clicked.connect(self.load_tickets)
        control_layout.addWidget(self.refresh_btn)

        if self.user_role in ['operator', 'moderator']:
            self.mark_duplicate_btn = QPushButton("Пометить дубликат")
            self.mark_duplicate_btn.clicked.connect(self.mark_as_duplicate)
            control_layout.addWidget(self.mark_duplicate_btn)

        if self.user_role == 'moderator':
            self.delete_duplicate_btn = QPushButton("Удалить дубликаты")
            self.delete_duplicate_btn.clicked.connect(self.delete_duplicates)
            control_layout.addWidget(self.delete_duplicate_btn)

        control_layout.addStretch()

        # Фильтры
        filter_layout = QHBoxLayout()
        filter_layout.addWidget(QLabel("Статус:"))
        self.status_filter = QComboBox()
        self.status_filter.addItem("Все")
        self.load_status_filter()
        self.status_filter.currentTextChanged.connect(self.load_tickets)
        filter_layout.addWidget(self.status_filter)

        filter_layout.addWidget(QLabel("Приоритет:"))
        self.priority_filter = QComboBox()
        self.priority_filter.addItem("Все")
        self.load_priority_filter()
        self.priority_filter.currentTextChanged.connect(self.load_tickets)
        filter_layout.addWidget(self.priority_filter)

        layout.addLayout(control_layout)
        layout.addLayout(filter_layout)

        # Таблица заявок
        self.tickets_table = QTableWidget()
        self.tickets_table.setColumnCount(8)
        self.tickets_table.setHorizontalHeaderLabels([
            "ID", "Клиент", "Оборудование", "Статус", "Приоритет", "Создана", "Мастер", "Дубликат"
        ])
        self.tickets_table.doubleClicked.connect(self.show_ticket_details)
        layout.addWidget(self.tickets_table)

        self.tickets_tab.setLayout(layout)

    def setup_clients_tab(self):
        layout = QVBoxLayout()

        control_layout = QHBoxLayout()
        self.add_client_btn = QPushButton("Добавить клиента")
        self.add_client_btn.clicked.connect(self.show_add_client_dialog)
        control_layout.addWidget(self.add_client_btn)
        control_layout.addStretch()

        self.clients_table = QTableWidget()
        self.clients_table.setColumnCount(4)
        self.clients_table.setHorizontalHeaderLabels([
            "ID", "ФИО", "Телефон", "Отдел"
        ])

        layout.addLayout(control_layout)
        layout.addWidget(self.clients_table)
        self.clients_tab.setLayout(layout)

    def setup_reports_tab(self):
        layout = QVBoxLayout()

        report_layout = QHBoxLayout()
        self.mtr_report_btn = QPushButton("Отчет по МТР")
        self.mtr_report_btn.clicked.connect(self.generate_mtr_report)
        report_layout.addWidget(self.mtr_report_btn)

        self.performance_btn = QPushButton("Анализ эффективности")
        self.performance_btn.clicked.connect(self.generate_performance_report)
        report_layout.addWidget(self.performance_btn)

        layout.addLayout(report_layout)

        self.reports_text = QTextEdit()
        layout.addWidget(self.reports_text)

        self.reports_tab.setLayout(layout)

    def load_data(self):
        self.load_tickets()
        if self.user_role in ['operator', 'moderator']:
            self.load_clients()
        self.load_combo_data()

    def load_tickets(self):
        cursor = self.db_connection.cursor()

        query = """
        SELECT t.id, c.full_name, et.name, s.name, p.name, t.created_at, 
               u.full_name, t.is_duplicate
        FROM tickets t
        LEFT JOIN clients c ON t.client_id = c.id
        LEFT JOIN equipment_types et ON t.equipment_type_id = et.id
        LEFT JOIN ticket_statuses s ON t.status_id = s.id
        LEFT JOIN ticket_priorities p ON t.priority_id = p.id
        LEFT JOIN users u ON t.master_id = u.id
        WHERE 1=1
        """

        params = []

        # Фильтр по статусу
        if self.status_filter.currentText() != "Все":
            query += " AND s.name = %s"
            params.append(self.status_filter.currentText())

        # Фильтр по приоритету
        if self.priority_filter.currentText() != "Все":
            query += " AND p.name = %s"
            params.append(self.priority_filter.currentText())

        # Для мастеров показываем только их заявки
        if self.user_role == 'master':
            query += " AND t.master_id = %s"
            params.append(self.user_id)

        query += " ORDER BY t.created_at DESC"

        cursor.execute(query, params)
        tickets = cursor.fetchall()

        self.tickets_table.setRowCount(len(tickets))
        for row, ticket in enumerate(tickets):
            for col, value in enumerate(ticket):
                item = QTableWidgetItem(str(value) if value is not None else "")
                self.tickets_table.setItem(row, col, item)

        self.tickets_table.resizeColumnsToContents()

    def load_clients(self):
        cursor = self.db_connection.cursor()
        cursor.execute("SELECT id, full_name, phone, department FROM clients")
        clients = cursor.fetchall()

        self.clients_table.setRowCount(len(clients))
        for row, client in enumerate(clients):
            for col, value in enumerate(client):
                self.clients_table.setItem(row, col, QTableWidgetItem(str(value)))

        self.clients_table.resizeColumnsToContents()

    def load_combo_data(self):
        cursor = self.db_connection.cursor()

        cursor.execute("SELECT id, name FROM ticket_statuses")
        self.statuses = {name: id for id, name in cursor.fetchall()}

        cursor.execute("SELECT id, name FROM ticket_priorities")
        self.priorities = {name: id for id, name in cursor.fetchall()}

        cursor.execute("SELECT id, name FROM equipment_types")
        self.equipment_types = {name: id for id, name in cursor.fetchall()}

        cursor.execute("SELECT id, full_name FROM users WHERE role = 'master'")
        self.masters = {name: id for id, name in cursor.fetchall()}

    def load_status_filter(self):
        cursor = self.db_connection.cursor()
        cursor.execute("SELECT name FROM ticket_statuses")
        for status in cursor.fetchall():
            self.status_filter.addItem(status[0])

    def load_priority_filter(self):
        cursor = self.db_connection.cursor()
        cursor.execute("SELECT name FROM ticket_priorities")
        for priority in cursor.fetchall():
            self.priority_filter.addItem(priority[0])

    def show_add_ticket_dialog(self):
        dialog = TicketDialog(self.db_connection, self.user_id, self.user_role)
        if dialog.exec():
            self.load_tickets()

    def show_add_client_dialog(self):
        dialog = ClientDialog(self.db_connection)
        if dialog.exec():
            self.load_clients()

    def show_ticket_details(self, index):
        ticket_id = self.tickets_table.item(index.row(), 0).text()
        dialog = TicketDetailsDialog(ticket_id, self.db_connection, self.user_id, self.user_role)
        dialog.exec()
        self.load_tickets()

    def mark_as_duplicate(self):
        current_row = self.tickets_table.currentRow()
        if current_row >= 0:
            ticket_id = self.tickets_table.item(current_row, 0).text()
            cursor = self.db_connection.cursor()
            cursor.execute("UPDATE tickets SET is_duplicate = TRUE WHERE id = %s", (ticket_id,))
            self.db_connection.commit()
            self.load_tickets()
            QMessageBox.information(self, "Успех", "Заявка помечена как дубликат")
        else:
            QMessageBox.warning(self, "Ошибка", "Выберите заявку для пометки как дубликат")

    def delete_duplicates(self):
        reply = QMessageBox.question(self, "Подтверждение",
                                     "Вы уверены, что хотите удалить все заявки, помеченные как дубликаты?",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)

        if reply == QMessageBox.StandardButton.Yes:
            cursor = self.db_connection.cursor()
            cursor.execute("DELETE FROM tickets WHERE is_duplicate = TRUE")
            self.db_connection.commit()
            self.load_tickets()
            QMessageBox.information(self, "Успех", "Дубликаты удалены")

    def generate_mtr_report(self):
        cursor = self.db_connection.cursor()
        cursor.execute("""
            SELECT part_name, SUM(quantity), status 
            FROM spare_part_orders 
            GROUP BY part_name, status
        """)

        report = "Отчет по материально-техническим ресурсам:\n\n"
        for row in cursor.fetchall():
            report += f"Деталь: {row[0]}, Количество: {row[1]}, Статус: {row[2]}\n"

        self.reports_text.setText(report)

    def generate_performance_report(self):
        cursor = self.db_connection.cursor()
        cursor.execute("""
            SELECT 
                u.full_name,
                COUNT(t.id) as total_tickets,
                AVG(TIMESTAMPDIFF(HOUR, t.created_at, t.updated_at)) as avg_hours
            FROM tickets t
            LEFT JOIN users u ON t.master_id = u.id
            WHERE t.status_id = (SELECT id FROM ticket_statuses WHERE name = 'Выполнена')
            GROUP BY u.id
        """)

        report = "Анализ эффективности мастеров:\n\n"
        for row in cursor.fetchall():
            report += f"Мастер: {row[0]}, Заявок: {row[1]}, Среднее время: {row[2]:.1f} часов\n"

        self.reports_text.setText(report)


class TicketDialog(QDialog):
    def __init__(self, db_connection, user_id, user_role):
        super().__init__()
        self.db_connection = db_connection
        self.user_id = user_id
        self.user_role = user_role

        self.setWindowTitle("Новая заявка")
        self.setModal(True)
        self.setFixedSize(500, 400)
        self.setup_ui()

    def setup_ui(self):
        layout = QFormLayout()

        self.client_combo = QComboBox()
        self.load_clients()
        layout.addRow("Клиент:", self.client_combo)

        self.equipment_type_combo = QComboBox()
        self.load_equipment_types()
        layout.addRow("Тип оборудования:", self.equipment_type_combo)

        self.priority_combo = QComboBox()
        self.load_priorities()
        layout.addRow("Приоритет:", self.priority_combo)

        self.title_edit = QLineEdit()
        layout.addRow("Заголовок:", self.title_edit)

        self.equipment_model_edit = QLineEdit()
        layout.addRow("Модель оборудования:", self.equipment_model_edit)

        self.serial_number_edit = QLineEdit()
        layout.addRow("Серийный номер:", self.serial_number_edit)

        self.description_edit = QTextEdit()
        self.description_edit.setMaximumHeight(100)
        layout.addRow("Описание проблемы:", self.description_edit)

        if self.user_role in ['operator', 'moderator']:
            self.master_combo = QComboBox()
            self.master_combo.addItem("Не назначен", None)
            self.load_masters()
            layout.addRow("Мастер:", self.master_combo)

        buttons_layout = QHBoxLayout()
        self.save_btn = QPushButton("Сохранить")
        self.save_btn.clicked.connect(self.save_ticket)
        buttons_layout.addWidget(self.save_btn)

        self.cancel_btn = QPushButton("Отмена")
        self.cancel_btn.clicked.connect(self.reject)
        buttons_layout.addWidget(self.cancel_btn)

        layout.addRow(buttons_layout)
        self.setLayout(layout)

    def load_clients(self):
        cursor = self.db_connection.cursor()
        cursor.execute("SELECT id, full_name FROM clients")
        for client_id, full_name in cursor.fetchall():
            self.client_combo.addItem(full_name, client_id)

    def load_equipment_types(self):
        cursor = self.db_connection.cursor()
        cursor.execute("SELECT id, name FROM equipment_types")
        for type_id, name in cursor.fetchall():
            self.equipment_type_combo.addItem(name, type_id)

    def load_priorities(self):
        cursor = self.db_connection.cursor()
        cursor.execute("SELECT id, name FROM ticket_priorities")
        for priority_id, name in cursor.fetchall():
            self.priority_combo.addItem(name, priority_id)

    def load_masters(self):
        cursor = self.db_connection.cursor()
        cursor.execute("SELECT id, full_name FROM users WHERE role = 'master'")
        for master_id, full_name in cursor.fetchall():
            self.master_combo.addItem(full_name, master_id)

    def save_ticket(self):
        if not self.title_edit.text().strip():
            QMessageBox.warning(self, "Ошибка", "Введите заголовок заявки")
            return

        cursor = self.db_connection.cursor()

        master_id = self.master_combo.currentData() if self.user_role in ['operator', 'moderator'] else None

        ticket_data = (
            self.client_combo.currentData(),
            self.user_id,
            master_id,
            self.equipment_type_combo.currentData(),
            1,  # Статус "Новая"
            self.priority_combo.currentData(),
            self.title_edit.text(),
            self.description_edit.toPlainText(),
            self.equipment_model_edit.text(),
            self.serial_number_edit.text()
        )

        query = """
        INSERT INTO tickets (client_id, operator_id, master_id, equipment_type_id, status_id, priority_id, title, description, equipment_model, serial_number)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """

        cursor.execute(query, ticket_data)
        self.db_connection.commit()

        # Добавляем запись в историю
        ticket_id = cursor.lastrowid
        history_query = """
        INSERT INTO ticket_history (ticket_id, user_id, action)
        VALUES (%s, %s, %s)
        """
        cursor.execute(history_query, (ticket_id, self.user_id, "Заявка создана"))
        self.db_connection.commit()

        QMessageBox.information(self, "Успех", "Заявка успешно создана!")
        self.accept()


class ClientDialog(QDialog):
    def __init__(self, db_connection):
        super().__init__()
        self.db_connection = db_connection
        self.setWindowTitle("Добавить клиента")
        self.setFixedSize(400, 200)
        self.setup_ui()

    def setup_ui(self):
        layout = QFormLayout()

        self.full_name_edit = QLineEdit()
        layout.addRow("ФИО:*", self.full_name_edit)

        self.phone_edit = QLineEdit()
        layout.addRow("Телефон:*", self.phone_edit)

        self.email_edit = QLineEdit()
        layout.addRow("Email:", self.email_edit)

        self.department_edit = QLineEdit()
        layout.addRow("Отдел:", self.department_edit)

        buttons_layout = QHBoxLayout()
        self.save_btn = QPushButton("Сохранить")
        self.save_btn.clicked.connect(self.save_client)
        buttons_layout.addWidget(self.save_btn)

        self.cancel_btn = QPushButton("Отмена")
        self.cancel_btn.clicked.connect(self.reject)
        buttons_layout.addWidget(self.cancel_btn)

        layout.addRow(buttons_layout)
        self.setLayout(layout)

    def save_client(self):
        if not self.full_name_edit.text().strip() or not self.phone_edit.text().strip():
            QMessageBox.warning(self, "Ошибка", "Заполните обязательные поля (ФИО и Телефон)")
            return

        cursor = self.db_connection.cursor()
        cursor.execute(
            "INSERT INTO clients (full_name, phone, email, department) VALUES (%s, %s, %s, %s)",
            (self.full_name_edit.text(), self.phone_edit.text(), self.email_edit.text(), self.department_edit.text())
        )
        self.db_connection.commit()
        QMessageBox.information(self, "Успех", "Клиент успешно добавлен!")
        self.accept()


class TicketDetailsDialog(QDialog):
    def __init__(self, ticket_id, db_connection, user_id, user_role):
        super().__init__()
        self.ticket_id = ticket_id
        self.db_connection = db_connection
        self.user_id = user_id
        self.user_role = user_role

        self.setWindowTitle(f"Заявка #{ticket_id}")
        self.setMinimumSize(800, 600)
        self.setup_ui()
        self.load_ticket_data()

    def setup_ui(self):
        layout = QVBoxLayout()

        # Основная информация
        info_group = QGroupBox("Информация о заявке")
        info_layout = QFormLayout()

        self.status_combo = QComboBox()
        self.load_statuses()
        info_layout.addRow("Статус:", self.status_combo)

        self.priority_combo = QComboBox()
        self.load_priorities()
        info_layout.addRow("Приоритет:", self.priority_combo)

        if self.user_role in ['operator', 'moderator']:
            self.master_combo = QComboBox()
            self.master_combo.addItem("Не назначен", None)
            self.load_masters()
            info_layout.addRow("Мастер:", self.master_combo)

        # Поле отчета о работе (для мастера)
        if self.user_role == 'master':
            self.work_report_edit = QTextEdit()
            self.work_report_edit.setMaximumHeight(100)
            info_layout.addRow("Отчет о работе:", self.work_report_edit)

        info_group.setLayout(info_layout)
        layout.addWidget(info_group)

        # Сообщения и история
        tabs = QTabWidget()

        # Вкладка сообщений
        messages_tab = QWidget()
        messages_layout = QVBoxLayout()

        self.messages_list = QListWidget()
        messages_layout.addWidget(self.messages_list)

        message_input_layout = QHBoxLayout()
        self.message_edit = QLineEdit()
        self.message_edit.setPlaceholderText("Введите сообщение...")
        self.send_btn = QPushButton("Отправить")
        self.send_btn.clicked.connect(self.send_message)
        message_input_layout.addWidget(self.message_edit)
        message_input_layout.addWidget(self.send_btn)

        messages_layout.addLayout(message_input_layout)
        messages_tab.setLayout(messages_layout)
        tabs.addTab(messages_tab, "Переписка")

        # Вкладка истории
        history_tab = QWidget()
        history_layout = QVBoxLayout()
        self.history_list = QListWidget()
        history_layout.addWidget(self.history_list)
        history_tab.setLayout(history_layout)
        tabs.addTab(history_tab, "История")

        layout.addWidget(tabs)

        # Кнопки управления
        button_layout = QHBoxLayout()

        self.save_btn = QPushButton("Сохранить изменения")
        self.save_btn.clicked.connect(self.save_changes)
        button_layout.addWidget(self.save_btn)

        if self.user_role == 'master':
            self.order_parts_btn = QPushButton("Заказать запчасти")
            self.order_parts_btn.clicked.connect(self.order_parts)
            button_layout.addWidget(self.order_parts_btn)

            self.attach_file_btn = QPushButton("Прикрепить файл")
            self.attach_file_btn.clicked.connect(self.attach_file)
            button_layout.addWidget(self.attach_file_btn)

        self.close_btn = QPushButton("Закрыть")
        self.close_btn.clicked.connect(self.accept)
        button_layout.addWidget(self.close_btn)

        layout.addLayout(button_layout)
        self.setLayout(layout)

    def load_ticket_data(self):
        cursor = self.db_connection.cursor()
        cursor.execute("""
            SELECT status_id, priority_id, master_id, work_report
            FROM tickets WHERE id = %s
        """, (self.ticket_id,))

        result = cursor.fetchone()
        if result:
            status_id, priority_id, master_id, work_report = result
            self.status_combo.setCurrentIndex(status_id - 1)
            self.priority_combo.setCurrentIndex(priority_id - 1)

            if master_id and self.user_role in ['operator', 'moderator']:
                for i in range(self.master_combo.count()):
                    if self.master_combo.itemData(i) == master_id:
                        self.master_combo.setCurrentIndex(i)
                        break

            if work_report and self.user_role == 'master':
                self.work_report_edit.setPlainText(work_report)

        self.load_messages()
        self.load_history()

    def load_statuses(self):
        cursor = self.db_connection.cursor()
        cursor.execute("SELECT name FROM ticket_statuses")
        for status in cursor.fetchall():
            self.status_combo.addItem(status[0])

    def load_priorities(self):
        cursor = self.db_connection.cursor()
        cursor.execute("SELECT name FROM ticket_priorities")
        for priority in cursor.fetchall():
            self.priority_combo.addItem(priority[0])

    def load_masters(self):
        cursor = self.db_connection.cursor()
        cursor.execute("SELECT id, full_name FROM users WHERE role = 'master'")
        for master_id, full_name in cursor.fetchall():
            self.master_combo.addItem(full_name, master_id)

    def load_messages(self):
        cursor = self.db_connection.cursor()
        cursor.execute("""
            SELECT u.full_name, m.message, m.created_at 
            FROM ticket_messages m
            LEFT JOIN users u ON m.user_id = u.id
            WHERE m.ticket_id = %s
            ORDER BY m.created_at
        """, (self.ticket_id,))

        self.messages_list.clear()
        for message in cursor.fetchall():
            self.messages_list.addItem(f"{message[2]}: {message[0]} - {message[1]}")

    def load_history(self):
        cursor = self.db_connection.cursor()
        cursor.execute("""
            SELECT u.full_name, h.action, h.created_at 
            FROM ticket_history h
            LEFT JOIN users u ON h.user_id = u.id
            WHERE h.ticket_id = %s
            ORDER BY h.created_at
        """, (self.ticket_id,))

        self.history_list.clear()
        for history in cursor.fetchall():
            self.history_list.addItem(f"{history[2]}: {history[0]} - {history[1]}")

    def send_message(self):
        message = self.message_edit.text().strip()
        if message:
            cursor = self.db_connection.cursor()
            cursor.execute(
                "INSERT INTO ticket_messages (ticket_id, user_id, message) VALUES (%s, %s, %s)",
                (self.ticket_id, self.user_id, message)
            )
            self.db_connection.commit()
            self.message_edit.clear()
            self.load_messages()

            # Добавляем запись в историю
            cursor.execute(
                "INSERT INTO ticket_history (ticket_id, user_id, action) VALUES (%s, %s, %s)",
                (self.ticket_id, self.user_id, f"Добавлено сообщение: {message[:50]}...")
            )
            self.db_connection.commit()
            self.load_history()
        else:
            QMessageBox.warning(self, "Ошибка", "Введите текст сообщения")

    def save_changes(self):
        cursor = self.db_connection.cursor()

        # Получаем текущие значения
        cursor.execute("SELECT status_id, priority_id, master_id FROM tickets WHERE id = %s", (self.ticket_id,))
        old_status, old_priority, old_master = cursor.fetchone()

        # Обновляем заявку
        new_status = self.status_combo.currentIndex() + 1
        new_priority = self.priority_combo.currentIndex() + 1
        new_master = self.master_combo.currentData() if self.user_role in ['operator', 'moderator'] else old_master

        update_data = [new_status, new_priority, new_master, self.ticket_id]

        # Если мастер, добавляем отчет о работе
        if self.user_role == 'master':
            work_report = self.work_report_edit.toPlainText()
            cursor.execute(
                "UPDATE tickets SET status_id = %s, priority_id = %s, master_id = %s, work_report = %s WHERE id = %s",
                (new_status, new_priority, new_master, work_report, self.ticket_id)
            )
        else:
            cursor.execute(
                "UPDATE tickets SET status_id = %s, priority_id = %s, master_id = %s WHERE id = %s",
                (new_status, new_priority, new_master, self.ticket_id)
            )

        # Добавляем записи в историю
        if old_status != new_status:
            cursor.execute(
                "INSERT INTO ticket_history (ticket_id, user_id, action) VALUES (%s, %s, %s)",
                (self.ticket_id, self.user_id, f"Статус изменен на {self.status_combo.currentText()}")
            )

        if old_priority != new_priority:
            cursor.execute(
                "INSERT INTO ticket_history (ticket_id, user_id, action) VALUES (%s, %s, %s)",
                (self.ticket_id, self.user_id, f"Приоритет изменен на {self.priority_combo.currentText()}")
            )

        if old_master != new_master:
            master_name = "Не назначен" if new_master is None else self.master_combo.currentText()
            cursor.execute(
                "INSERT INTO ticket_history (ticket_id, user_id, action) VALUES (%s, %s, %s)",
                (self.ticket_id, self.user_id, f"Мастер изменен на {master_name}")
            )

        self.db_connection.commit()
        self.load_history()
        QMessageBox.information(self, "Успех", "Изменения сохранены")

    def order_parts(self):
        dialog = OrderPartsDialog(self.ticket_id, self.db_connection, self.user_id)
        dialog.exec()

    def attach_file(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Выберите файл")
        if file_path:
            file_name = os.path.basename(file_path)
            cursor = self.db_connection.cursor()
            cursor.execute(
                "INSERT INTO ticket_attachments (ticket_id, file_name, file_path, uploaded_by) VALUES (%s, %s, %s, %s)",
                (self.ticket_id, file_name, file_path, self.user_id)
            )
            self.db_connection.commit()

            # Добавляем запись в историю
            cursor.execute(
                "INSERT INTO ticket_history (ticket_id, user_id, action) VALUES (%s, %s, %s)",
                (self.ticket_id, self.user_id, f"Прикреплен файл: {file_name}")
            )
            self.db_connection.commit()
            self.load_history()

            QMessageBox.information(self, "Успех", "Файл прикреплен")


class OrderPartsDialog(QDialog):
    def __init__(self, ticket_id, db_connection, user_id):
        super().__init__()
        self.ticket_id = ticket_id
        self.db_connection = db_connection
        self.user_id = user_id

        self.setWindowTitle("Заказ запчастей")
        self.setFixedSize(400, 200)
        self.setup_ui()

    def setup_ui(self):
        layout = QFormLayout()

        self.part_name_edit = QLineEdit()
        layout.addRow("Название запчасти:*", self.part_name_edit)

        self.part_number_edit = QLineEdit()
        layout.addRow("Номер запчасти:", self.part_number_edit)

        self.quantity_spin = QSpinBox()
        self.quantity_spin.setMinimum(1)
        self.quantity_spin.setMaximum(100)
        self.quantity_spin.setValue(1)
        layout.addRow("Количество:*", self.quantity_spin)

        self.notes_edit = QTextEdit()
        self.notes_edit.setMaximumHeight(60)
        layout.addRow("Примечания:", self.notes_edit)

        buttons_layout = QHBoxLayout()
        self.order_btn = QPushButton("Заказать")
        self.order_btn.clicked.connect(self.make_order)
        buttons_layout.addWidget(self.order_btn)

        self.cancel_btn = QPushButton("Отмена")
        self.cancel_btn.clicked.connect(self.reject)
        buttons_layout.addWidget(self.cancel_btn)

        layout.addRow(buttons_layout)
        self.setLayout(layout)

    def make_order(self):
        if not self.part_name_edit.text().strip():
            QMessageBox.warning(self, "Ошибка", "Введите название запчасти")
            return

        cursor = self.db_connection.cursor()
        cursor.execute(
            "INSERT INTO spare_part_orders (ticket_id, part_name, part_number, quantity, notes, requested_by) VALUES (%s, %s, %s, %s, %s, %s)",
            (self.ticket_id, self.part_name_edit.text(), self.part_number_edit.text(), self.quantity_spin.value(),
             self.notes_edit.toPlainText(), self.user_id)
        )

        # Добавляем запись в историю
        cursor.execute(
            "INSERT INTO ticket_history (ticket_id, user_id, action) VALUES (%s, %s, %s)",
            (self.ticket_id, self.user_id,
             f"Заказана запчасть: {self.part_name_edit.text()} (кол-во: {self.quantity_spin.value()})")
        )

        self.db_connection.commit()
        QMessageBox.information(self, "Успех", "Запчасть успешно заказана!")
        self.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)

    login_window = LoginWindow()
    if login_window.exec() == QDialog.DialogCode.Accepted and login_window.user_data:
        user_id, user_role, user_name = login_window.user_data
        main_window = MainWindow(user_id, user_role, user_name, login_window.db_connection)
        main_window.show()
        sys.exit(app.exec())