"""
Compare the mock JSON in data/ with the live WebxPay Platform API.

Read-only: it only logs in and calls snapshot and lookup routes.
Run before switching WEBXPAY_API_MODE from shadow to on:

    uv run parity_check.py

Exit code 0 = every mock record matches the API, 1 = differences found.
"""

import asyncio
import sys

from dotenv import load_dotenv

load_dotenv(".env")

from webxpay_client import MockStore, WebxPayClient  # noqa: E402

CHECKS = [
    # (lookup kind, mock table, key field, request field)
    ("merchant", "merchants", "merchant_id", "merchant_id"),
    ("settlement", "settlements", "invoice_ref", "invoice_ref"),
    ("transaction", "transactions", "transaction_ref", "ref"),
    ("refund", "refunds", "refund_ref", "ref"),
    ("chargeback", "chargebacks", "chargeback_ref", "ref"),
    ("case", "cases", "case_ref", "ref"),
]


async def main() -> int:
    client = WebxPayClient()
    if not client.base_url:
        print("WEBXPAY_API_URL is not set; nothing to compare.")
        return 1
    client.mode = "on"
    await client.start()
    mock = MockStore()
    failures = 0
    try:
        for kind, table, key, field in CHECKS:
            for row in getattr(mock, table):
                api_record, _ = await client._api_lookup(kind, {field: row[key]})
                ok = api_record == row
                failures += not ok
                print(f"{'OK  ' if ok else 'DIFF'} {kind:<12} {row[key]}")
                if not ok:
                    print(f"     mock: {row}\n     api:  {api_record}")

        for name, rows, key in (("merchants", mock.merchants, "merchant_id"), ("kb", mock.kb, "kb_id"),
                                ("info", mock.info, "kb_id")):
            api_rows = await client._snapshot(name)
            api_ids = {r[key] for r in api_rows}
            mock_ids = {r[key] for r in rows}
            ok = api_ids == mock_ids
            failures += not ok
            print(f"{'OK  ' if ok else 'DIFF'} snapshot     {name}: api={len(api_ids)} mock={len(mock_ids)}"
                  + ("" if ok else f" only_api={sorted(api_ids - mock_ids)} only_mock={sorted(mock_ids - api_ids)}"))
    finally:
        await client.aclose()

    print(f"\n{'PASS' if not failures else f'FAIL ({failures} differences)'}")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
