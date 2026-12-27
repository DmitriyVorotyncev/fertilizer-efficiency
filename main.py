import sys

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QApplication, QMainWindow, QMessageBox, QTabWidget, QLabel
from sqlalchemy.exc import SQLAlchemyError

from chart_tab import ChartTab
from database import init_db
from input_tab import InputTab


WINDOW_TITLE = "Расчёт эффективности удобрений"


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(WINDOW_TITLE)
        self.resize(880, 600)

        self.tabs = QTabWidget()
        self.input_tab = InputTab()
        self.chart_tab = ChartTab(WINDOW_TITLE)
        self.tabs.addTab(self.input_tab, "Ввод данных")
        self.tabs.addTab(self.chart_tab, "Диаграмма")
        self.setCentralWidget(self.tabs)

        self.name_label = QLabel("Разработчик: Петрищев Е.В.")
        self.name_label.setAlignment(Qt.AlignCenter)
        self.statusBar().addPermanentWidget(self.name_label)

        self.input_tab.record_saved.connect(self.chart_tab.refresh_years)
        self.tabs.currentChanged.connect(self.on_tab_changed)

    def on_tab_changed(self, index):
        if self.tabs.widget(index) is self.chart_tab:
            self.chart_tab.draw_chart()
        else:
            self.setWindowTitle(WINDOW_TITLE)


def main():
    app = QApplication(sys.argv)
    try:
        init_db()
        window = MainWindow()
    except SQLAlchemyError as error:
        QMessageBox.critical(None, "Ошибка базы данных", str(error))
        return 1
    window.show()
    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())
