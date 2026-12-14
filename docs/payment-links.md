# Payment links

**Purpose.** A hosted payment page for one amount; no checkout code on your side.

**Prerequisites.** API key with the `PAYMENT_LINK` scope.

`client.payment_links`: `create(payload, idempotency_key=None, merchant_account=None)` `POST /payment-links/`;
`get_or_create(payload, ...)` `POST /payment-links/get-or-create/`; `find_by_merchant_reference(ref, ...)`;
`create_session(id, overrides, ...)` `POST /payment-links/{id}/sessions/`;
`list(query=None, merchant_account=None)` `GET /payment-links/`; `get(id, ...)` `GET /payment-links/{id}/`;
`cancel(id, ...)` `POST /payment-links/{id}/cancel/`.

Create body: required `merchant_reference` (max 100 chars; yours, and not already used by one of your payment links
or deposits: 409), `currency`, and `amount` (decimal string, not for a free-amount link); `amount_mode` (`fixed`, `free`,
`options`), `min_amount`, `max_amount`, `amount_options` (each option with a `code`), `max_payments`; optional `title`,
`description`, `methods` (subset of `card`, `mobile_money`; empty means every method available), `expires_at`,
`single_use` (closes after the first successful payment), `redirect_url`, `customer_name`, `customer_email`,
`customer_phone`, `metadata`.

```python
link = client.payment_links.create(
    {
        "merchant_reference": "INV-2026-001",
        "amount": "25.00",
        "currency": "USD",
        "title": "Invoice 2026-001",
        "methods": ["card", "mobile_money"],
        "single_use": True,
        "redirect_url": "https://shop.example.com/thanks",
    },
    idempotency_key="INV-2026-001",
)
print(link["url"])
```

Response (HTTP 201): `id`, `reference` (the internal `PL...` reference), `merchant_reference` (yours), `amount_mode`, `amount`, `currency`, `title`, `description`, `status` (`ACTIVE`, `PAID`,
`EXPIRED`, `CANCELLED`), `methods`, `effective_methods`, `expires_at`, `single_use`, `redirect_url`, customer
fields, `metadata`, `paid_at`, `url`, `account_id` (seller, null for your own), `created_at`. List is paginated
(the endpoint description mentions an optional `status` filter, although its parameters list only `page`, `page_size`, `search`, `ordering`; newest first).

Cancelling a paid link, or other state conflicts, answers 409. To know a link was paid, poll
`client.payment_links.get(id)` until `status == "PAID"` and/or use verified [webhooks](webhooks.md); reconcile on
`payment_link.merchant_reference` in the deposit webhook. On behalf of a seller: [mainmoney-rails.md](mainmoney-rails.md).

## Minimal example

```python
link = client.payment_links.create({"merchant_reference": "INV-1", "amount": "25.00", "currency": "USD"})
print(link["url"], client.payment_links.get(link["id"])["status"])
```

## Returning the customer to your site (`redirect_url`)

Set `redirect_url` (public `https` URL, max 500 characters) and the hosted page offers a way back to your site in every outcome:

- **Paid:** the page returns the customer automatically after a few seconds.
- **Still pending after a long wait, or failed:** the page shows a **Return to merchant** button next to *Check again* / *Try again* (never automatic).

The page appends `status` (`success`, `pending` or `failed`), `reference` (the payment reference) and `attempt_id` to your URL; parameters already in it are kept.

> **Never trust the status in the redirect.** The query string is informational only: the customer controls the browser and can edit or replay it, and may come back while the payment is still pending. Never mark an order as paid, ship or grant access because of `?status=success`. Always re-fetch the status from the MainMoney API with your API key, or wait for the signed webhook, then update your order.

**Allowed redirect hosts.** The merchant can restrict the hosts a link may redirect to in the portal (*SDK preferences > Allowed redirect hosts*: `shop.example.com`, or `*.example.com`; https only; empty = any public https host). A `redirect_url` on another host is refused with HTTP 400 ("Redirect URL host is not in the merchant's allowed redirect hosts."). The current list is returned as `payment_link_redirect_hosts` by the checkout preferences call.

Confirm on your server (never from the redirect):

```python
# On the page behind redirect_url: ignore ?status=, ask MainMoney.
link = client.payment_links.find_by_merchant_reference(order_reference)
if link and link["status"] == "PAID":
    mark_order_paid(order_reference)  # single-use link; for multi-payment links rely on the webhook
```

## Reusable links: do not create one per request

A link for donations or a generic card page can serve every customer. Create it once, or ask for it again by your
reference (an existing link is returned unchanged), and cache its `url`.

```python
donate = client.payment_links.get_or_create(
    {
        "merchant_reference": "DONATE",
        "amount_mode": "free",
        "min_amount": "1.00",
        "currency": "USD",
        "single_use": False,
    }
)
existing = client.payment_links.find_by_merchant_reference("DONATE")  # dict or None

# One payment with its own title, description, reference and amount: this payer only, valid 24 hours.
session = client.payment_links.create_session(
    donate["id"], {"title": "Order 42", "merchant_reference": "ORD-42", "amount": "30.00"}
)
print(session["url"])
```

The overrides are signed by MainMoney (the payer cannot alter them) and the link itself is not changed. A deposit
webhook for a link payment carries `payment_link: {reference, merchant_reference}`.
