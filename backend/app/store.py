"""In-memory data store seeded from the JSON fixtures.

Writes stay in memory so a demo can be reset by restarting the process; the JSON
files remain the pristine seed.
"""

import json
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"


class Store:
    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.customers: list[dict] = self._load("customers.json")
        self.cases: list[dict] = self._load("cases.json")
        self.documents: list[dict] = self._load("documents.json")
        self.policies: list[dict] = self._load("policies.json")
        self.audit_log: list[dict] = []
        self.sent_emails: list[dict] = []
        self._next_case_seq = 18500

    @staticmethod
    def _load(filename: str) -> list[dict]:
        with open(DATA_DIR / filename, encoding="utf-8") as f:
            return json.load(f)

    def next_case_id(self) -> str:
        self._next_case_seq += 1
        return str(self._next_case_seq)

    def find_customer(self, customer_id: str) -> dict | None:
        return next(
            (c for c in self.customers if c["customer_id"] == customer_id), None
        )

    def find_case(self, case_id: str) -> dict | None:
        return next((c for c in self.cases if c["case_id"] == case_id), None)

    def find_policy(self, policy_id: str) -> dict | None:
        return next((p for p in self.policies if p["policy_id"] == policy_id), None)


store = Store()
