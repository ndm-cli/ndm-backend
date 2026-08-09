from datetime import datetime, timezone


class EventGenerator:
    """
    Generates test events for development and testing.

    This will later be replaced by real sandbox events.
    """

    def generate(
        self,
        phase: str,
        category: str,
        action: str,
        target: str,
        metadata: dict | None = None,
    ) -> dict:
        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "phase": phase,
            "category": category,
            "action": action,
            "target": target,
            "metadata": metadata or {},
        }