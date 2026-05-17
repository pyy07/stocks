from stocks.events.bus import EventBus


def test_debounce():
    bus = EventBus()
    bus.debounce_seconds = 60
    assert bus.should_debounce("k1") is False
    assert bus.should_debounce("k1") is True
