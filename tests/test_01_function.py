from decimal import Decimal

from input_tab import display_number


def test_display_number():
    assert display_number(Decimal("125.5000")) == "125,5"
