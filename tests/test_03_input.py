from database import get_records
from input_tab import InputTab


def test_save_writes_record(qapp, clean_db):
    tab = InputTab()
    tab.fertilizer.setCurrentText("Фосфорные")
    tab.year.setValue(2025)
    tab.area.setValue(10)
    tab.increase.setValue(25)

    tab.save()

    records = get_records()
    assert len(records) == 1
    record = records[0]
    assert (record.fertilizer, record.year, record.area, record.rate, record.increase) == (
        "Фосфорные", 2025, 10, 80, 25
    )
    assert (record.demand, record.cost) == (1000, 60000)
