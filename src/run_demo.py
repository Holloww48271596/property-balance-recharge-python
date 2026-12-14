import os
from datetime import date

from infrai_client import InfraiClient
from property_service import InspectionReminder, PropertyService


def main() -> None:
    client = InfraiClient()
    service = PropertyService(client)
    reminder = InspectionReminder("B-204", date(2026, 11, 3), os.environ["PROPERTY_MANAGER_EMAIL"])
    print(service.prepare_inspection(reminder))
    print(service.keep_service_running(reminder.recipient))


if __name__ == "__main__":
    main()
