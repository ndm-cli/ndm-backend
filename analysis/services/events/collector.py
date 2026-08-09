class EventCollector:

    """
        Collects events generated during a single analysis.
    """

    def __init__(self):
        self._events = {
            "filesystem": [],
            "network": [],
            "process": [],
            "secret": [],
        }

    def add(self, event: dict) -> None:
        category = event["category"]

        if category not in self._events:
            raise ValueError(f"Unknown event category: {category}")

        self._events[category].append(event)

    def get_events(
            self,
            category: str | None = None,
            phase: str | None = None,
            action: str | None = None,
    ) -> list[dict]:

        if category is not None:
            events = self._events.get(category, [])
        else:
            events = [
                event
                for category_events in self._events.values()
                for event in category_events
            ]

        if phase is not None:
            events = [
                event
                for event in events
                if event["phase"] == phase
            ]

        if action is not None:
            events = [
                event
                for event in events
                if event["action"] == action
            ]

        return events.copy()