import csv
from decimal import Decimal
from io import StringIO
from pathlib import Path

from PyQt5.QtCore import QDate, QIODevice, QLocale, QSaveFile, pyqtSignal
from PyQt5.QtWidgets import (
    QComboBox, QDoubleSpinBox, QFileDialog, QFormLayout, QGroupBox, QHBoxLayout,
    QLabel, QLineEdit, QMessageBox, QPushButton, QSpinBox, QVBoxLayout, QWidget,
)
from sqlalchemy.exc import SQLAlchemyError

from database import FERTILIZERS, save_record


CSV_COLUMNS = (
    ("fertilizer", "Тип удобрения"),
    ("year", "Год"),
    ("area", "Площадь (га)"),
    ("rate", "Норма внесения (кг/га)"),
    ("increase", "Прирост урожайности (%)"),
    ("demand", "Общая потребность (кг)"),
    ("cost", "Стоимость (руб.)"),
)


def calculate(area, rate, increase, price):
    demand = area * rate * (1 + increase / Decimal(100))
    return demand, demand * price


def display_number(value):
    number = f"{value:f}"
    if "." in number:
        number = number.rstrip("0").rstrip(".")
    return number.replace(".", ",")


class InputTab(QWidget):
    record_saved = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.locale_ru = QLocale(QLocale.Russian, QLocale.Russia)
        layout = QVBoxLayout(self)

        data_box = QGroupBox("Исходные данные")
        form = QFormLayout(data_box)
        layout.addWidget(data_box)

        self.fertilizer = QComboBox()
        self.fertilizer.addItems(FERTILIZERS.keys())
        form.addRow("Тип удобрения", self.fertilizer)

        self.year = QSpinBox()
        self.year.setRange(1900, 9999)
        self.year.setValue(QDate.currentDate().year())
        form.addRow("Год", self.year)

        self.area = self.number_field()
        self.rate = self.number_field()
        self.increase = self.number_field()
        form.addRow("Площадь, га", self.area)
        form.addRow("Норма внесения, кг/га", self.rate)
        form.addRow("Прирост урожайности, %", self.increase)

        self.price = QLabel()
        form.addRow("Цена за 1 кг, руб.", self.price)

        results_box = QGroupBox("Результаты")
        results = QFormLayout(results_box)
        layout.addWidget(results_box)
        demand_button = QPushButton("Общая потребность")
        cost_button = QPushButton("Стоимость удобрений")
        self.demand = QLineEdit()
        self.cost = QLineEdit()
        self.demand.setReadOnly(True)
        self.cost.setReadOnly(True)
        results.addRow(demand_button, self.demand)
        results.addRow(cost_button, self.cost)
        demand_button.clicked.connect(self.show_demand)
        cost_button.clicked.connect(self.show_cost)

        actions = QHBoxLayout()
        export_button = QPushButton("Экспорт в CSV")
        save_button = QPushButton("Сохранить в БД")
        export_button.clicked.connect(self.export_csv)
        save_button.clicked.connect(self.save)
        actions.addWidget(export_button)
        actions.addStretch()
        actions.addWidget(save_button)
        layout.addLayout(actions)

        self.status = QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        layout.addStretch()

        self.fertilizer.currentTextChanged.connect(self.update_reference)
        self.year.valueChanged.connect(self.status.clear)
        for field in (self.area, self.rate, self.increase):
            field.valueChanged.connect(self.clear_results)
        self.update_reference()

    def number_field(self):
        field = QDoubleSpinBox()
        field.setLocale(self.locale_ru)
        field.setDecimals(2)
        field.setRange(0, 999_999_999.99)
        field.setGroupSeparatorShown(True)
        return field

    def clear_results(self):
        self.demand.clear()
        self.cost.clear()
        self.status.clear()

    def update_reference(self):
        rate, price = FERTILIZERS[self.fertilizer.currentText()]
        self.rate.setValue(rate)
        self.price.setText(str(price))
        self.clear_results()

    def current_calculation(self):
        fertilizer = self.fertilizer.currentText()
        area = Decimal(str(self.area.value()))
        rate = Decimal(str(self.rate.value()))
        increase = Decimal(str(self.increase.value()))
        if area <= 0 or rate <= 0:
            QMessageBox.warning(
                self, "Проверьте исходные данные",
                "Площадь и норма внесения должны быть больше нуля.",
            )
            return None

        demand, cost = calculate(area, rate, increase, FERTILIZERS[fertilizer][1])
        return {
            "fertilizer": fertilizer, "year": self.year.value(),
            "area": area, "rate": rate, "increase": increase,
            "demand": demand, "cost": cost,
        }

    def show_demand(self):
        values = self.current_calculation()
        if values is not None:
            self.demand.setText(f"{display_number(values['demand'])} кг")

    def show_cost(self):
        values = self.current_calculation()
        if values is not None:
            self.cost.setText(f"{display_number(values['cost'])} руб.")

    def show_results(self, values):
        self.demand.setText(f"{display_number(values['demand'])} кг")
        self.cost.setText(f"{display_number(values['cost'])} руб.")

    def save(self):
        values = self.current_calculation()
        if values is None:
            return

        self.show_results(values)
        db_values = {
            key: float(value) if isinstance(value, Decimal) else value
            for key, value in values.items()
        }
        try:
            record_id = save_record(db_values)
        except SQLAlchemyError as error:
            QMessageBox.critical(self, "Ошибка сохранения", str(error))
            return

        self.status.setText(f"Запись №{record_id} сохранена.")
        self.record_saved.emit()

    def export_csv(self):
        values = self.current_calculation()
        if values is None:
            return

        dialog = QFileDialog(self, "Сохранить расчёт в CSV")
        dialog.setAcceptMode(QFileDialog.AcceptSave)
        dialog.setNameFilter("Таблицы CSV (*.csv)")
        dialog.setDefaultSuffix("csv")
        dialog.selectFile(f"Удобрения_{values['year']}.csv")
        if not dialog.exec_():
            return

        path = Path(dialog.selectedFiles()[0])
        if path.suffix.lower() != ".csv":
            QMessageBox.warning(self, "Экспорт в CSV", "Укажите расширение файла .csv.")
            return

        buffer = StringIO(newline="")
        writer = csv.writer(buffer, delimiter=";")
        writer.writerow([header for _, header in CSV_COLUMNS])
        writer.writerow([
            display_number(values[key]) if isinstance(values[key], Decimal) else values[key]
            for key, _ in CSV_COLUMNS
        ])

        data = buffer.getvalue().encode("utf-8-sig")
        output = QSaveFile(str(path))
        if (
            not output.open(QIODevice.WriteOnly)
            or output.write(data) != len(data)
            or not output.commit()
        ):
            QMessageBox.critical(self, "Ошибка экспорта", output.errorString())
            return

        self.show_results(values)
        self.status.setText(f"Расчёт экспортирован в файл {path.name}.")
