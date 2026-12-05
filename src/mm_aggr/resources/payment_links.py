"""Payment link operations (API key scope ``PAYMENT_LINK``)."""

from __future__ import annotations

from typing import Any

from mm_aggr.http.transport import JsonValue
from mm_aggr.resources.resource import Resource


class PaymentLinks(Resource):
    """Hosted payment links. Pass ``merchant_account`` to act on behalf of one of your sellers.

    ``merchant_account`` is sent as the ``X-Merchant-Account`` header (MainMoney Rails only).
    """

    def create(
        self,
        payload: dict[str, Any],
        idempotency_key: str | None = None,
        merchant_account: str | None = None,
    ) -> JsonValue:
        return self._transport.post(
            "payment-links/",
            payload,
            {**self._idempotency_headers(idempotency_key), **self._account_headers(merchant_account)},
        )

    def get_or_create(
        self,
        payload: dict[str, Any],
        idempotency_key: str | None = None,
        merchant_account: str | None = None,
    ) -> JsonValue:
        """Return the link carrying ``payload["merchant_reference"]``, or create it.

        An existing link is returned unchanged, so a reusable link (donations, a generic card link) is never created
        twice.
        """
        return self._transport.post(
            "payment-links/get-or-create/",
            payload,
            {**self._idempotency_headers(idempotency_key), **self._account_headers(merchant_account)},
        )

    def find_by_merchant_reference(
        self, merchant_reference: str, merchant_account: str | None = None
    ) -> dict[str, Any] | None:
        """The link carrying your ``merchant_reference``, or ``None``."""
        page = self._transport.get(
            "payment-links/", {"merchant_reference": merchant_reference}, self._account_headers(merchant_account)
        )
        results = page.get("results") if isinstance(page, dict) else None
        first = results[0] if isinstance(results, list) and results else None
        return first if isinstance(first, dict) else None

    def create_session(
        self,
        id: str,  # noqa: A002
        overrides: dict[str, Any] | None = None,
        merchant_account: str | None = None,
    ) -> JsonValue:
        """URL to pay a reusable link once with its own title, description, merchant_reference or amount.

        The overrides are signed by MainMoney (the payer cannot alter them) and apply to that payment only; the link is
        not changed. The returned ``url`` is valid for 24 hours.
        """
        return self._transport.post(
            f"payment-links/{id}/sessions/", overrides or {}, self._account_headers(merchant_account)
        )

    def list(self, query: dict[str, Any] | None = None, merchant_account: str | None = None) -> JsonValue:
        return self._transport.get("payment-links/", query or {}, self._account_headers(merchant_account))

    def get(self, id: str, merchant_account: str | None = None) -> JsonValue:  # noqa: A002
        return self._transport.get(f"payment-links/{id}/", None, self._account_headers(merchant_account))

    def cancel(self, id: str, merchant_account: str | None = None) -> JsonValue:  # noqa: A002
        return self._transport.post(f"payment-links/{id}/cancel/", {}, self._account_headers(merchant_account))

    @staticmethod
    def _account_headers(merchant_account: str | None) -> dict[str, str]:
        if merchant_account is None or merchant_account == "":
            return {}
        return {"X-Merchant-Account": merchant_account}
