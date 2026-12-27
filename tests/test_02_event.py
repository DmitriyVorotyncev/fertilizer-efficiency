from PyQt5.QtCore import Qt
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QMessageBox, QPushButton

from input_tab import InputTab


def test_click_calc_shows_warning(qapp, monkeypatch):
    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: warnings.append(args[2]))
    tab = InputTab()
    button = next(
        button for button in tab.findChildren(QPushButton)
        if button.text() == "Общая потребность"
    )

    QTest.mouseClick(button, Qt.LeftButton)

    assert warnings == ["Площадь и норма внесения должны быть больше нуля."]
