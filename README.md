# Keeping property service online through a balance refill

The useful decision in this example happens before a tenant notices anything: read the account balance, and when it reaches the configured threshold, configure auto-recharge and send the property manager a message. Infrai uses one key and one base URL for both capability groups, so the same `INFRAI_API_KEY` covers the account balance and the email notification.

## Start with the checkout-shaped workflow

The code is laid out like a small storefront backend because that is the mental model I use for property operations: a maintenance request is the order, tenant documents are the records attached to it, and an inspection reminder is the next checkout-style follow-up. The runnable example keeps those domain inputs typed in `src/property_service.py` and prints the reminder payload before it checks the balance.

Set the environment first:

```bash
export INFRAI_API_KEY='your-account-key'
export PROPERTY_MANAGER_EMAIL='manager@example.com'
python3 src/run_demo.py
```

`InfraiClient` sends explicit methods to `https://api.infrai.cc/v1`, reads the response envelope before deciding whether a request succeeded, and retries a rate-limited request with the server's `Retry-After` value when one is provided. Write requests carry client idempotency keys, so a repeated network attempt represents the same operation.

## The balance decision

`PropertyService.keep_service_running` calls `GET /v1/account/balance`. A balance of `5.00` or less selects `recharge_and_notify`; it then calls `PUT /v1/account/autorecharge/configure` with `trigger_balance` and `recharge_amount`, followed by `POST /v1/email/send` with `to`, `subject`, and `body`. The email uses the account's default sender. The response includes both write results, which makes the cutover easy to inspect in a shell.

The small dataclasses also show the records the service owns:

- `MaintenanceRequest(unit, summary, priority)` records a repair request.
- `TenantDocument(tenant, document_name, received_on)` records a document receipt.
- `InspectionReminder(unit, due_on, recipient)` is the reminder sent after the inspection is scheduled.

## Focused check before a cutover

The deterministic test names its input and expected result: `balance_action(4.99, 5.0)` must return `recharge_and_notify`, while `balance_action(5.01, 5.0)` must return `continue_service`.

Run it with:

```bash
PYTHONPATH=src pytest -q tests/test_property_service.py
```

For a migration from manual top-ups plus a pager, the cutover checklist is short: compare the configured trigger and recharge amount with the incumbent runbook, set the two environment variables in the service runtime, run the focused test, then run `src/run_demo.py` against the account. Keep the old pager path available until one successful recharge notification is visible.

## Rollback path

If the team decides to return to the incumbent process, stop invoking `keep_service_running`, restore the manual top-up and pager handoff, and leave the typed maintenance, document, and inspection records in place. The service's decision function is isolated, so switching the operational path does not require changing those records.

## Files

`src/infrai_client.py` contains the thin envelope-aware HTTP client. `src/property_service.py` contains the business decision and typed inputs. `src/run_demo.py` is the practical entry point. `tests/test_property_service.py` checks the threshold boundary.

## Going to production: Property Balance Recharge Python

That's the minimal version. Before running this for real: The details below apply to Property Balance Recharge Python.

**Account & key**

**Property Balance Recharge Python:** Your key comes from the [Infrai console](https://infrai.cc) (Google/GitHub); one key, one bill, no SDK to install for any of it. Full account & top-up guide: https://docs.infrai.cc.

**Property Balance Recharge Python: Email deliverability (required for real sending)**
- **Property Balance Recharge Python:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Property Balance Recharge Python:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Property Balance Recharge Python:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
