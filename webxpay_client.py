"""
WebxPay Platform API client used by the voice agent.

Reads (merchants, settlements, transactions, refunds, chargebacks, cases, the
knowledge base) come from the platform's agent-only API (/api/agent/*). Writes
(support cases, sales leads, call records) go back to it.

WEBXPAY_API_MODE (only used when WEBXPAY_API_URL is set):
    off    - never call the API; serve everything from the mock JSON in data/
    shadow - serve from the mock JSON, and also call the API in the background
             and log any difference (writes are kept local, not sent)
    on     - serve from the API; on a timeout or error, fall back to the mock
             JSON for reads and to logs/*.jsonl for writes

Leave WEBXPAY_API_URL unset (or comment it out) to use the mock JSON only.

The platform does NOT restrict lookups to one merchant: a lookup returns any
merchant's record. Every lookup here therefore checks that the record belongs
to the verified merchant before it is returned.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import random
import re
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

import httpx

logger = logging.getLogger("webxpay-client")

DATA_DIR = Path(__file__).parent / "data"
LOCAL_RECORDS_DIR = Path(os.getenv("LOCAL_RECORDS_DIR", Path(__file__).parent / "logs"))

SNAPSHOT_TTL_S = 60.0

LookupKind = Literal["merchant", "settlement", "transaction", "refund", "chargeback", "case"]
CaseCategory = Literal[
    "settlement", "refund", "chargeback", "technical",
    "transaction_report", "payment_status", "general",
]
CaseTeam = Literal["Finance", "Support", "Disputes", "Technical"]
LeadKind = Literal["onboarding", "pricing"]


@dataclass
class LookupResult:
    found: bool
    record: dict | None = None
    matched_by: str | None = None
    # True when the record exists but belongs to a different merchant
    other_merchant: bool = False
    # "api" or "mock"
    source: str = "mock"


########################################
# Helpers
########################################
def _alnum(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9]", "", value or "").upper()


def _digits(value: str) -> str:
    return re.sub(r"\D", "", value or "")


def _env(name: str, default: str | None = None) -> str | None:
    value = os.getenv(name, default)
    # docker compose may keep the quotes from KEY="value" lines
    return value.strip().strip('"').strip("'") if value else value


def _load_json(name: str) -> list[dict]:
    try:
        with open(DATA_DIR / f"{name}.json", encoding="utf-8") as f:
            data = json.load(f)
        return next(iter(data.values())) if isinstance(data, dict) else data
    except Exception as e:  # noqa: BLE001
        logger.error("Could not load mock data %s.json: %s", name, e)
        return []


def _append_local(name: str, record: dict) -> None:
    try:
        LOCAL_RECORDS_DIR.mkdir(parents=True, exist_ok=True)
        with open(LOCAL_RECORDS_DIR / f"{name}.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    except Exception as e:  # noqa: BLE001
        logger.error("Could not write local %s record: %s", name, e)


def new_case_ref() -> str:
    """Short, easy to read aloud: CS + 6 digits, e.g. CS482913."""
    return f"CS{random.randint(100000, 999999)}"


########################################
# Mock data (data/*.json)
########################################
class MockStore:
    def __init__(self) -> None:
        self.merchants = _load_json("merchants")
        self.kb = _load_json("kb")
        self.settlements = _load_json("settlements")
        self.transactions = _load_json("transactions")
        self.refunds = _load_json("refunds")
        self.chargebacks = _load_json("chargebacks")
        self.cases = _load_json("cases")

    def lookup(self, kind: str, body: dict) -> tuple[dict | None, str | None]:
        if kind == "merchant":
            if body.get("merchant_id"):
                key = _alnum(body["merchant_id"])
                for m in self.merchants:
                    if _alnum(m["merchant_id"]) == key:
                        return m, "id_exact"
                key_digits = _digits(key)
                for m in self.merchants:
                    if key_digits and _digits(m["merchant_id"]) == key_digits:
                        return m, "id_digits"
            if body.get("mobile"):
                last9 = _digits(body["mobile"])[-9:]
                for m in self.merchants:
                    if last9 and _digits(m.get("registered_mobile", "")).endswith(last9):
                        return m, "mobile"
            return None, None

        ref = _alnum(body.get("ref") or body.get("invoice_ref") or "")
        if not ref:
            return None, None

        if kind == "settlement":
            for s in self.settlements:
                if _alnum(s["invoice_ref"]) == ref:
                    return s, "invoice_exact"
            ref_digits = _digits(ref)
            for s in self.settlements:
                if ref_digits and (
                    _digits(s["invoice_ref"]).endswith(ref_digits[-4:])
                    or _digits(s.get("settlement_date", "")) == ref_digits
                ):
                    return s, "invoice_digits"
            return None, None

        tables = {
            "transaction": (self.transactions, ("transaction_ref", "customer_ref", "order_id")),
            "refund": (self.refunds, ("refund_ref", "transaction_ref", "order_id")),
            "chargeback": (self.chargebacks, ("chargeback_ref", "transaction_ref", "order_id")),
            "case": (self.cases, ("case_ref",)),
        }
        rows, keys = tables.get(kind, ([], ()))
        for row in rows:
            for k in keys:
                if row.get(k) and _alnum(row[k]) == ref:
                    return row, "exact"
        return None, None

    def search_kb(self, query: str, articles: list[dict] | None = None, limit: int = 2) -> list[dict]:
        return search_articles(articles if articles is not None else self.kb, query, limit)


def search_articles(articles: list[dict], query: str, limit: int = 2) -> list[dict]:
    """Keyword match: an article scores one point per keyword found in the query."""
    text = " " + re.sub(r"[^a-z0-9 ]", " ", (query or "").lower()) + " "
    text = re.sub(r"\s+", " ", text)
    scored = []
    for a in articles:
        score = 0
        for kw in a.get("keywords", []):
            kw_norm = " " + re.sub(r"[^a-z0-9 ]", " ", kw.lower()).strip() + " "
            if kw_norm.strip() and kw_norm in text:
                score += len(kw_norm.split())  # longer phrases weigh more
        if score:
            scored.append((score, a))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [a for _, a in scored[:limit]]


########################################
# Client
########################################
class WebxPayClient:
    def __init__(self) -> None:
        self.base_url = (_env("WEBXPAY_API_URL") or "").rstrip("/")
        self.email = _env("WEBXPAY_API_EMAIL")
        self.password = _env("WEBXPAY_API_PASSWORD")
        self.timeout_s = float(_env("WEBXPAY_API_TIMEOUT_S", "2.0"))
        mode = (_env("WEBXPAY_API_MODE", "on") or "on").lower()
        self.mode = mode if (self.base_url and mode in ("off", "shadow", "on")) else "off"

        self.mock = MockStore()
        self._http: httpx.AsyncClient | None = None
        self._token: str | None = None
        self._login_lock = asyncio.Lock()
        self._snapshots: dict[str, tuple[float, list[dict]]] = {}
        self._bg_tasks: set[asyncio.Task] = set()

        logger.info("WebxPay client mode=%s url=%s", self.mode, self.base_url or "-")

    # ---------- lifecycle ----------
    async def start(self) -> None:
        if self.mode == "off":
            return
        self._http = httpx.AsyncClient(
            base_url=f"{self.base_url}/api",
            timeout=httpx.Timeout(self.timeout_s),
        )
        # Warm the token and the snapshots so the first tool call is fast
        await asyncio.gather(
            self._snapshot("merchants"), self._snapshot("kb"), return_exceptions=True
        )

    async def aclose(self) -> None:
        if self._bg_tasks:
            await asyncio.wait(self._bg_tasks, timeout=self.timeout_s)
        if self._http:
            await self._http.aclose()

    # ---------- HTTP ----------
    async def _login(self) -> None:
        async with self._login_lock:
            r = await self._http.post(
                "/auth/login", json={"email": self.email, "password": self.password}
            )
            r.raise_for_status()
            self._token = r.json()["access_token"]

    async def _request(self, method: str, path: str, **kwargs) -> httpx.Response:
        if not self._token:
            await self._login()
        for attempt in (1, 2):
            r = await self._http.request(
                method, path, headers={"Authorization": f"Bearer {self._token}"}, **kwargs
            )
            if r.status_code == 401 and attempt == 1:
                await self._login()
                continue
            r.raise_for_status()
            return r
        raise RuntimeError("unreachable")

    async def _api_lookup(self, kind: str, body: dict) -> tuple[dict | None, str | None]:
        r = await self._request("POST", f"/agent/lookup/{kind}", json=body)
        data = r.json()
        if data.get("result") == "found":
            return data.get("record"), data.get("matched_by")
        return None, None

    async def _snapshot(self, name: Literal["merchants", "kb"]) -> list[dict]:
        cached = self._snapshots.get(name)
        if cached and time.monotonic() - cached[0] < SNAPSHOT_TTL_S:
            return cached[1]
        key = "merchants" if name == "merchants" else "articles"
        if self.mode != "on":
            rows = self.mock.merchants if name == "merchants" else self.mock.kb
        else:
            try:
                r = await self._request("GET", f"/agent/snapshot/{name}")
                rows = r.json()[key]
            except Exception as e:  # noqa: BLE001
                logger.warning("Snapshot %s failed (%s); using %s", name, e,
                               "cached copy" if cached else "mock data")
                if cached:
                    rows = cached[1]
                else:
                    rows = self.mock.merchants if name == "merchants" else self.mock.kb
        self._snapshots[name] = (time.monotonic(), rows)
        return rows

    def _spawn(self, coro) -> None:
        task = asyncio.create_task(coro)
        self._bg_tasks.add(task)
        task.add_done_callback(self._bg_tasks.discard)

    async def _shadow_compare(self, kind: str, body: dict, mock_record: dict | None) -> None:
        try:
            api_record, _ = await self._api_lookup(kind, body)
        except Exception as e:  # noqa: BLE001
            logger.warning("[shadow] %s lookup failed: %s", kind, e)
            return
        if api_record != mock_record:
            logger.warning("[shadow] %s %s differs: mock=%s api=%s", kind, body, mock_record, api_record)

    # ---------- reads ----------
    async def lookup(self, kind: LookupKind, body: dict, owner_merchant_id: str | None = None) -> LookupResult:
        """Look a record up. When owner_merchant_id is given, a record that belongs
        to another merchant is reported as not found (other_merchant=True)."""
        source = "mock"
        if self.mode == "on":
            try:
                record, matched_by = await self._api_lookup(kind, body)
                source = "api"
            except Exception as e:  # noqa: BLE001
                logger.warning("API %s lookup failed (%s); using mock data", kind, e)
                record, matched_by = self.mock.lookup(kind, body)
        else:
            record, matched_by = self.mock.lookup(kind, body)
            if self.mode == "shadow":
                self._spawn(self._shadow_compare(kind, body, record))

        if not record:
            return LookupResult(found=False, source=source)
        if owner_merchant_id and _alnum(record.get("merchant_id", "")) != _alnum(owner_merchant_id):
            logger.warning("%s %s belongs to %s, not %s; hiding it",
                           kind, body, record.get("merchant_id"), owner_merchant_id)
            return LookupResult(found=False, other_merchant=True, source=source)
        return LookupResult(found=True, record=record, matched_by=matched_by, source=source)

    async def search_kb(self, query: str, limit: int = 2) -> list[dict]:
        articles = await self._snapshot("kb")
        return search_articles(articles, query, limit)

    # ---------- writes ----------
    async def _write(self, path: str, local_name: str, body: dict) -> dict | None:
        """POST to the platform. Returns the response JSON, or None if it was kept local."""
        if self.mode == "on":
            try:
                r = await self._request("POST", path, json=body)
                return r.json() if r.content else {}
            except Exception as e:  # noqa: BLE001
                logger.error("API write %s failed (%s); saving locally", path, e)
        _append_local(local_name, {"saved_at": datetime.now(timezone.utc).isoformat(), **body})
        return None

    async def create_case(
        self, *, merchant_id: str, category: CaseCategory, description: str,
        assigned_team: CaseTeam, call_id: str, lang: str = "en",
    ) -> str:
        case_ref = new_case_ref()
        body = {
            "idempotency_key": str(uuid.uuid4()),
            "case_ref": case_ref,
            "merchant_id": merchant_id,
            "category": category,
            "description": description,
            "assigned_team": assigned_team,
            "call_id": call_id,
            "lang": lang,
        }
        resp = await self._write("/agent/cases", "cases", body)
        return (resp or {}).get("case_ref") or case_ref

    async def create_lead(
        self, *, kind: LeadKind, company_name: str, contact_name: str, email: str,
        phone: str, business_type: str, monthly_volume: str, call_id: str, lang: str = "en",
    ) -> str | None:
        body = {
            "idempotency_key": str(uuid.uuid4()),
            "kind": kind,
            "company_name": company_name,
            "contact_name": contact_name,
            "email": email,
            "phone": phone,
            "business_type": business_type,
            "monthly_volume": monthly_volume,
            "call_id": call_id,
            "lang": lang,
        }
        resp = await self._write("/agent/leads", "leads", body)
        return (resp or {}).get("lead_ref")

    async def record_call(
        self, *, call_id: str, caller: str, verified_merchant_id: str | None,
        cases: list[str], ending: str, lang: str = "en",
    ) -> None:
        body = {
            "call_id": call_id,
            "caller": caller,
            "lang": lang,
            "verified_merchant_id": verified_merchant_id or "",
            "cases": cases,
            "ending": ending,
        }
        await self._write("/agent/calls", "calls", body)
