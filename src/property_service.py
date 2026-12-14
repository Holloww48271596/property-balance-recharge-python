from dataclasses import dataclass
from datetime import date
from typing import Any

from infrai_client import InfraiClient


@dataclass(frozen=True)
class MaintenanceRequest:
    unit: str
    summary: str
    priority: str


@dataclass(frozen=True)
class TenantDocument:
    tenant: str
    document_name: str
    received_on: date


@dataclass(frozen=True)
class InspectionReminder:
    unit: str
    due_on: date
    recipient: str


def balance_action(balance: float, trigger_balance: float) -> str:
    return "recharge_and_notify" if balance <= trigger_balance else "continue_service"


class PropertyService:
    def __init__(self, infrai: InfraiClient, trigger_balance: float = 5.0,
                 recharge_amount: float = 50.0):
        self.infrai = infrai
        self.trigger_balance = trigger_balance
        self.recharge_amount = recharge_amount

    def prepare_inspection(self, reminder: InspectionReminder) -> dict[str, Any]:
        return {"unit": reminder.unit, "due_on": reminder.due_on.isoformat(),
                "recipient": reminder.recipient}

    def keep_service_running(self, recipient: str) -> dict[str, Any]:
        balance = self.infrai.account_balance()
        current = float(balance["data"]["balance"])
        action = balance_action(current, self.trigger_balance)
        result: dict[str, Any] = {"balance": current, "action": action}
        if action == "recharge_and_notify":
            result["recharge"] = self.infrai.account_autorecharge_configure(
                self.trigger_balance, self.recharge_amount
            )
            result["notification"] = self.infrai.email_send(
                recipient, "Property account recharged", 
                f"The property service balance was {current:.2f}; auto-recharge is configured.",
            )
        return result
