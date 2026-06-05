# ticket pricing using strategy pattern
# each tier is its own class with price_for()
# adding a new tier just means a new class

from datetime import datetime


def _parse(value):
    # dates come back as strings from sqlite
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    return datetime.fromisoformat(str(value))


class PricingStrategy:
    """on sale between sales_start and sales_end"""

    def price_for(self, ticket, now):
        start = _parse(ticket["sales_start"])
        end = _parse(ticket["sales_end"])
        on_sale = (start is None or now >= start) and (end is None or now <= end)
        return on_sale, float(ticket["price"])


# early bird and standard share the same logic for now
# but kept separate so either one can change without affecting the other
class EarlyBirdPricing(PricingStrategy):
    pass


class StandardPricing(PricingStrategy):
    pass


class VIPPricing(PricingStrategy):
    # VIP stays open right up to the event, no end date check
    def price_for(self, ticket, now):
        start = _parse(ticket["sales_start"])
        on_sale = start is None or now >= start
        return on_sale, float(ticket["price"])


_STRATEGIES = {
    "early_bird": EarlyBirdPricing(),
    "standard": StandardPricing(),
    "vip": VIPPricing(),
}


def get_strategy(key):
    return _STRATEGIES.get(key, StandardPricing())


def quote(ticket, now=None):
    now = now or datetime.now()
    return get_strategy(ticket["pricing_strategy"]).price_for(ticket, now)
