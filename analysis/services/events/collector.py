class EventCollector:
    """
    Collects events generated during a single analysis.
    """

    def __init__(self):
        self._events = []

    def add(self, event: dict) -> None:
        self._events.append(event)

    def get_events(self) -> list[dict]:
        return self._events.copy()

    def clear(self) -> None:
        self._events.clear()