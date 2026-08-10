import json
from pathlib import Path


class EventScorer:
    def __init__(self):
        rules_path = Path(__file__).with_name("rules.json")

        with rules_path.open("r", encoding="utf-8") as file:
            self.rules = json.load(file)

    def score_filesystem(self, collector) -> int:
        events = collector.get_events(category="filesystem")
        weights = self.rules["categories"]["filesystem"]["weights"]

        return sum(
            weights.get(event["action"], 0)
            for event in events
        )

    def score_network(self, collector) -> int:
        events = collector.get_events(category="network")
        weights = self.rules["categories"]["network"]["weights"]

        return sum(
            weights.get(event["action"], 0)
            for event in events
        )

    def score_process(self, collector) -> int:
        events = collector.get_events(category="process")
        weights = self.rules["categories"]["process"]["weights"]

        return sum(
            weights.get(event["action"], 0)
            for event in events
        )

    def score_secrets(self, collector) -> int:
        events = collector.get_events(category="secret")
        weights = self.rules["categories"]["secret"]["weights"]

        return sum(
            weights.get(event["action"], 0)
            for event in events
        )

    def analyze(self, collector) -> dict:
        filesystem = self.score_filesystem(collector)
        network = self.score_network(collector)
        process = self.score_process(collector)
        secrets = self.score_secrets(collector)

        category_scores = [filesystem, network, process, secrets]
        overall = sum(category_scores) / len(category_scores) if category_scores else 0

        return {
            "overall": overall,
            "filesystem": filesystem,
            "network": network,
            "processes": process,
            "secrets": secrets,
        }