"""pricing tests

boundary value analysis on the sales window
just inside = on sale, just outside = not
"""

from datetime import datetime

from app.events.pricing import EarlyBirdPricing, StandardPricing, get_strategy, quote


def make_ticket(strategy, start, end, price=99.0):
    # plain dict works fine in place of a real sqlite row
    return {
        "pricing_strategy": strategy,
        "price": price,
        "sales_start": start,
        "sales_end": end,
    }


def test_strategy_lookup_falls_back_to_standard():
    assert isinstance(get_strategy("early_bird"), EarlyBirdPricing)
    assert isinstance(get_strategy("does_not_exist"), StandardPricing)


def test_on_sale_inside_window():
    ticket = make_ticket("early_bird", "2026-05-01 00:00", "2026-07-31 23:59")
    on_sale, price = quote(ticket, now=datetime(2026, 6, 1, 12, 0))
    assert on_sale is True
    assert price == 99.0


def test_boundary_just_before_end_is_on_sale():
    ticket = make_ticket("early_bird", "2026-05-01 00:00", "2026-07-31 23:59")
    on_sale, _ = quote(ticket, now=datetime(2026, 7, 31, 23, 59))
    assert on_sale is True


def test_boundary_just_after_end_is_closed():
    ticket = make_ticket("early_bird", "2026-05-01 00:00", "2026-07-31 23:59")
    on_sale, _ = quote(ticket, now=datetime(2026, 8, 1, 0, 0))
    assert on_sale is False


def test_before_window_opens_is_closed():
    ticket = make_ticket("standard", "2026-05-01 00:00", "2026-09-09 23:59")
    on_sale, _ = quote(ticket, now=datetime(2026, 4, 30, 23, 59))
    assert on_sale is False
