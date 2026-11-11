from datetime import UTC, datetime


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
            "timestamp": datetime.now(UTC).isoformat(),
            "phase": phase,
            "category": category,
            "action": action,
            "target": target,
            "metadata": metadata or {},
        }
