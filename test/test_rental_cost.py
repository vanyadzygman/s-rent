from datetime import datetime, timedelta
from decimal import Decimal

from src.services.rental_service import calculate_cost

START = datetime(2026, 12, 1, 10, 0, 0)
UNLOCK_FEE = Decimal("15.00")
PRICE_PER_MINUTE = Decimal("4.50")


def test_cost_for_exact_minutes():
    minutes, cost = calculate_cost(
        START, START + timedelta(minutes=10), UNLOCK_FEE, PRICE_PER_MINUTE
    )

    assert minutes == 10
    assert cost == Decimal("60.00")


def test_started_minute_is_paid_in_full():
    minutes, cost = calculate_cost(
        START, START + timedelta(minutes=10, seconds=1), UNLOCK_FEE, PRICE_PER_MINUTE
    )

    assert minutes == 11
    assert cost == Decimal("64.50")


def test_very_short_ride_costs_one_minute():
    minutes, cost = calculate_cost(
        START, START + timedelta(seconds=5), UNLOCK_FEE, PRICE_PER_MINUTE
    )

    assert minutes == 1
    assert cost == Decimal("19.50")
