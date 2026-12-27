from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QComboBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget,
)
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from sqlalchemy.exc import SQLAlchemyError

from database import FERTILIZERS, get_records, get_years


class ChartTab(QWidget):
    def __init__(self, window_title):
        super().__init__()
        self.window_title = window_title
        self.bars = {}

        layout = QVBoxLayout(self)
        filters = QHBoxLayout()
        layout.addLayout(filters)

        self.fertilizer = QComboBox()
        self.fertilizer.addItem("Все типы", None)
        for fertilizer in FERTILIZERS:
            self.fertilizer.addItem(fertilizer, fertilizer)
        filters.addWidget(QLabel("Тип удобрения"))
        filters.addWidget(self.fertilizer, 1)

        self.year = QComboBox()
        filters.addWidget(QLabel("Год"))
        filters.addWidget(self.year)

        button = QPushButton("Показать диаграмму")
        button.clicked.connect(self.draw_chart)
        filters.addWidget(button)

        self.figure = Figure(layout="constrained")
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.axes = self.figure.add_subplot()
        layout.addWidget(self.canvas, 1)
        self.canvas.mpl_connect("motion_notify_event", self.on_motion)
        self.canvas.mpl_connect("figure_leave_event", self.on_leave)
        self.canvas.mpl_connect("button_press_event", self.on_click)
        self.refresh_years()

    def refresh_years(self):
        selected = self.year.currentData()
        self.year.clear()
        self.year.addItem("Все годы", None)
        for year in get_years():
            self.year.addItem(str(year), year)
        self.year.setCurrentIndex(max(0, self.year.findData(selected)))

    def show_message(self, message):
        self.axes.set_axis_off()
        self.axes.text(
            0.5, 0.5, message, ha="center", va="center",
            transform=self.axes.transAxes,
        )
        self.canvas.draw_idle()

    def draw_chart(self):
        self.axes.clear()
        self.axes.set_axis_on()
        self.bars.clear()
        self.canvas.unsetCursor()
        self.window().setWindowTitle(self.window_title)
        try:
            records = get_records(self.fertilizer.currentData(), self.year.currentData())
        except SQLAlchemyError:
            self.show_message("Не удалось прочитать данные из базы.")
            return

        if not records:
            self.show_message("Нет записей по выбранным фильтрам.")
            return

        positions = range(len(records))
        width = 0.38
        plan = self.axes.bar(
            [x - width / 2 for x in positions],
            [record.area * record.rate for record in records],
            width, label="План — без прироста", color="#4477AA",
        )
        actual = self.axes.bar(
            [x + width / 2 for x in positions],
            [record.demand for record in records],
            width, label="Факт — с учётом прироста", color="#23856A",
        )
        for record, plan_bar, actual_bar in zip(records, plan, actual):
            self.bars[plan_bar] = (record, "План")
            self.bars[actual_bar] = (record, "Факт")

        self.axes.set_xticks(
            positions,
            [f"{record.fertilizer}\n{record.year}, №{record.id}" for record in records],
            rotation=30 if len(records) > 5 else 0,
            ha="right" if len(records) > 5 else "center",
        )
        self.axes.set_ylabel("Потребность, кг")
        self.axes.set_title("Потребность в удобрениях")
        self.axes.set_axisbelow(True)
        self.axes.grid(axis="y", alpha=0.25)
        self.axes.legend()
        self.canvas.draw_idle()

    def bar_at(self, event):
        if event.inaxes is self.axes:
            for bar in self.bars:
                if bar.contains(event)[0]:
                    return bar
        return None

    def on_motion(self, event):
        if self.bar_at(event) is None:
            self.canvas.unsetCursor()
        else:
            self.canvas.setCursor(Qt.PointingHandCursor)

    def on_leave(self, event):
        self.canvas.unsetCursor()

    def on_click(self, event):
        if event.button != 1:
            return
        bar = self.bar_at(event)
        if bar is None:
            return

        record, label = self.bars[bar]
        value = f"{bar.get_height():.8f}".rstrip("0").rstrip(".").replace(".", ",")
        self.window().setWindowTitle(
            f"{record.fertilizer}, {record.year}, запись №{record.id} — {label}: {value} кг"
        )
