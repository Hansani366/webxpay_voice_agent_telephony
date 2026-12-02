"""
WebxPay Platform API client used by the voice agent.

All data comes from the platform's agent-only API (/api/agent/*):
  reads  - merchants, settlements, transactions, refunds, chargebacks, cases,
           the technical knowledge base and the company info
  writes - support cases, sales leads, call records

If a read fails (timeout, network, server error) it raises WebxPayUnavailable,
and the agent tells the caller the system is not reachable. If a write fails,
the record is saved to logs/*.jsonl so the caller's request is not lost.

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
from typing import Literal

import httpx

logger = logging.getLogger("webxpay-client")

LOCAL_RECORDS_DIR = Path(os.getenv("LOCAL_RECORDS_DIR", Path(__file__).parent / "logs"))

SNAPSHOT_TTL_S = 60.0

LookupKind = Literal["merchant", "settlement", "transaction", "refund", "chargeback", "case"]
SnapshotName = Literal["merchants", "kb", "info"]
CaseCategory = Literal[
    "settlement", "refund", "chargeback", "technical",
    "transaction_report", "payment_status", "general",
]
CaseTeam = Literal["Finance", "Support", "Disputes", "Technical"]
LeadKind = Literal["onboarding", "pricing"]


class WebxPayUnavailable(Exception):
    """The WebxPay Platform API could not be reached or returned an error."""


@dataclass
class LookupResult:
    found: bool
    record: dict | None = None
    matched_by: str | None = None
    # True when the record exists but belongs to a different merchant
    other_merchant: bool = False


########################################
# Helpers
########################################
def _alnum(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9]", "", value or "").upper()


def _env(name: str, default: str | None = None) -> str | None:
    value = os.getenv(name, default)
    # docker compose may keep the quotes from KEY="value" lines
    return value.strip().strip('"').strip("'") if value else value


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


def search_articles(articles: list[dict], query: str, limit: int = 2) -> list[dict]:
    """Keyword match: an article scores one point per word of each keyword found in the query."""
    text = " " + re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", (query or "").lower())) + " "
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
        missing = [n for n, v in (("WEBXPAY_API_URL", self.base_url),
                                  ("WEBXPAY_API_EMAIL", self.email),
                                  ("WEBXPAY_API_PASSWORD", self.password)) if not v]
        if missing:
            raise ValueError(f"{', '.join(missing)} not set. Add them to your .env.")

        self._http: httpx.AsyncClient | None = None
        self._token: str | None = None
        self._login_lock = asyncio.Lock()
        self._snapshots: dict[str, tuple[float, list[dict]]] = {}

    # ---------- lifecycle ----------
    async def start(self) -> None:
        self._http = httpx.AsyncClient(
            base_url=f"{self.base_url}/api",
            timeout=httpx.Timeout(self.timeout_s),
        )
        # Warm the token and the snapshots so the first tool call is fast
        await asyncio.gather(*(self._snapshot(n) for n in ("merchants", "kb", "info")),
                             return_exceptions=True)

    async def aclose(self) -> None:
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
        if self._http is None:
            raise WebxPayUnavailable("client not started")
        try:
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
        except (httpx.HTTPError, KeyError, ValueError) as e:
            raise WebxPayUnavailable(f"{method} {path}: {e}") from e
        raise WebxPayUnavailable(f"{method} {path}: unauthorized")

    async def _snapshot(self, name: SnapshotName) -> list[dict]:
        cached = self._snapshots.get(name)
        if cached and time.monotonic() - cached[0] < SNAPSHOT_TTL_S:
            return cached[1]
        key = "merchants" if name == "merchants" else "articles"
        try:
            r = await self._request("GET", f"/agent/snapshot/{name}")
            rows = r.json()[key]
        except (WebxPayUnavailable, KeyError, ValueError) as e:
            if cached:
                logger.warning("Snapshot %s refresh failed (%s); using the cached copy", name, e)
                return cached[1]
            raise WebxPayUnavailable(f"snapshot {name}: {e}") from e
        self._snapshots[name] = (time.monotonic(), rows)
        return rows

    # ---------- reads ----------
    async def lookup(self, kind: LookupKind, body: dict, owner_merchant_id: str | None = None) -> LookupResult:
        """Look a record up. When owner_merchant_id is given, a record that belongs
        to another merchant is reported as not found (other_merchant=True).
        Raises WebxPayUnavailable if the API cannot be reached."""
        r = await self._request("POST", f"/agent/lookup/{kind}", json=body)
        data = r.json()
        record = data.get("record") if data.get("result") == "found" else None
        if not record:
            return LookupResult(found=False)
        if owner_merchant_id and _alnum(record.get("merchant_id", "")) != _alnum(owner_merchant_id):
            logger.warning("%s %s belongs to %s, not %s; hiding it",
                           kind, body, record.get("merchant_id"), owner_merchant_id)
            return LookupResult(found=False, other_merchant=True)
        return LookupResult(found=True, record=record, matched_by=data.get("matched_by"))

    async def search_kb(self, query: str, limit: int = 2) -> list[dict]:
        """Search the technical KB and the company info together.
        Raises WebxPayUnavailable if neither can be loaded."""
        results = await asyncio.gather(self._snapshot("kb"), self._snapshot("info"),
                                       return_exceptions=True)
        articles = [a for r in results if not isinstance(r, BaseException) for a in r]
        if not articles:
            raise WebxPayUnavailable("knowledge base snapshots unavailable")
        return search_articles(articles, query, limit)

    # ---------- writes ----------
    async def _write(self, path: str, local_name: str, body: dict) -> dict | None:
        """POST to the platform. Returns the response JSON, or None if it was saved locally."""
        try:
            r = await self._request("POST", path, json=body)
            return r.json() if r.content else {}
        except WebxPayUnavailable as e:
            logger.error("API write %s failed (%s); saving to logs/%s.jsonl", path, e, local_name)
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
