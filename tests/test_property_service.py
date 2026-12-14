from property_service import balance_action


def test_low_balance_starts_recharge_and_notification_workflow():
    assert balance_action(4.99, 5.0) == "recharge_and_notify"
    assert balance_action(5.01, 5.0) == "continue_service"
