from input_tab import InputTab


def test_cost_calculation_is_displayed(qapp):
    tab = InputTab()
    tab.fertilizer.setCurrentText("Калийные")
    tab.area.setValue(2.5)
    tab.increase.setValue(10)

    tab.show_cost()

    assert tab.cost.text() == "13750 руб."
