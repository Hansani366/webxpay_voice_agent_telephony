"""The WebxPay agent: its local tools and per-call state."""

import asyncio
import functools
import logging
from dataclasses import dataclass, field
from typing import Literal

from livekit.agents import Agent, JobContext, RunContext, function_tool

from . import config
from .client import WebxPayClient, WebxPayUnavailable
from .pbx import PbxMCPServer, office_is_open
from .prompts import build_system_prompt

logger = logging.getLogger(config.AI_AGENT_NAME)

agent_system_prompt = build_system_prompt()


########################################
# WEBXPAY API ERRORS IN TOOLS
########################################
API_UNAVAILABLE = (
    "unavailable: the WebxPay system cannot be reached right now. Do not guess any details. "
    "Apologise, and offer to create a support request or to connect the caller to a representative."
)


def api_guard(fn):
    """Turn a WebxPay API outage into a clear tool answer instead of an exception."""
    @functools.wraps(fn)
    async def wrapper(*args, **kwargs):
        try:
            return await fn(*args, **kwargs)
        except WebxPayUnavailable as e:
            logger.error("WebxPay API unavailable in %s: %s", fn.__name__, e)
            return API_UNAVAILABLE
    return wrapper


########################################
# PER-CALL STATE
########################################
@dataclass
class CallState:
    call_id: str = ""
    caller: str = ""
    verified_merchant_id: str | None = None
    verified_merchant_name: str | None = None
    cases: list[str] = field(default_factory=list)
    ending: str = "caller_hung_up"
    # Set by prepare_handoff when a transfer may go ahead
    handoff_team: str | None = None
    ending_in_progress: bool = False


########################################
# THE AGENT AND ITS LOCAL TOOLS
########################################
class WebxPayAgent(Agent):
    def __init__(self, *, client: WebxPayClient, state: CallState, job_ctx: JobContext,
                 pbx: PbxMCPServer | None) -> None:
        super().__init__(instructions=agent_system_prompt, mcp_servers=[pbx] if pbx else [])
        self.pbx = pbx
        self.client = client
        self.state = state
        self.job_ctx = job_ctx

    def _not_verified(self) -> str | None:
        if not self.state.verified_merchant_id:
            return ("The caller is not verified yet. Ask for their Merchant ID or registered "
                    "mobile number and call verify_merchant first.")
        return None

    # ---------- verification ----------
    @function_tool()
    @api_guard
    async def verify_merchant(self, context: RunContext, merchant_id: str = "",
                              mobile_number: str = "") -> str:
        """Verify the caller's WebxPay merchant account.

        Args:
            merchant_id: The Merchant ID the caller gave, e.g. "WX10231". Empty if not given.
            mobile_number: The registered mobile number the caller gave, digits only. Empty if not given.
        """
        if not merchant_id and not mobile_number:
            return "Ask the caller for their Merchant ID or registered mobile number."
        body = {"merchant_id": merchant_id} if merchant_id else {"mobile": mobile_number}
        result = await self.client.lookup("merchant", body)
        if not result.found and merchant_id and mobile_number:
            result = await self.client.lookup("merchant", {"mobile": mobile_number})
        if not result.found:
            return "not_found: no merchant account matches. Ask the caller to repeat it slowly once."

        m = result.record
        if m.get("status") != "active":
            return (f"found_but_{m.get('status')}: the account {m['merchant_id']} is "
                    f"{m.get('status')}. Do not share account details. Offer a transfer to support.")
        self.state.verified_merchant_id = m["merchant_id"]
        self.state.verified_merchant_name = m.get("business_name")
        logger.info("Caller verified as %s (%s)", m["merchant_id"], result.matched_by)
        return (f"verified: merchant_id={m['merchant_id']}, business_name={m.get('business_name')}, "
                f"contact_name={m.get('contact_name')}, business_type={m.get('business_type')}")

    # ---------- lookups ----------
    @function_tool()
    @api_guard
    async def check_settlement_status(self, context: RunContext, invoice_reference: str = "",
                                      settlement_date: str = "") -> str:
        """Look up a settlement for the verified merchant.

        Args:
            invoice_reference: Settlement invoice reference, e.g. "INV-2026-0612". Empty if not given.
            settlement_date: Settlement date as YYYY-MM-DD. Empty if not given.
        """
        if msg := self._not_verified():
            return msg
        ref = invoice_reference or settlement_date
        if not ref:
            return "Ask for the settlement date or the invoice reference."
        result = await self.client.lookup(
            "settlement",
            {"merchant_id": self.state.verified_merchant_id, "invoice_ref": ref},
            owner_merchant_id=self.state.verified_merchant_id,
        )
        s = result.record
        if result.found and settlement_date and not invoice_reference \
                and s.get("settlement_date") != settlement_date:
            result.found = False
        if not result.found:
            return ("not_found: no settlement under this merchant account for that reference or date. "
                    "Say you couldn't locate it and transfer to the settlement team.")
        return (f"found: invoice_ref={s['invoice_ref']}, status={s.get('status')}, "
                f"settlement_date={s.get('settlement_date')}, processed_time={s.get('processed_time')}, "
                f"amount_speech={s.get('amount_speech')}, bank={s.get('bank')}, "
                f"delay_reason_speech={s.get('delay_reason_speech') or 'none'}")

    @function_tool()
    @api_guard
    async def check_transaction_status(self, context: RunContext, reference: str) -> str:
        """Look up a payment for the verified merchant.

        Args:
            reference: Transaction reference (e.g. "TXN78241"), customer payment reference (e.g. "PAY99120") or order ID.
        """
        if msg := self._not_verified():
            return msg
        result = await self.client.lookup(
            "transaction",
            {"merchant_id": self.state.verified_merchant_id, "ref": reference},
            owner_merchant_id=self.state.verified_merchant_id,
        )
        if not result.found:
            return "not_found: no transaction with that reference under this merchant account."
        t = result.record
        return (f"found: transaction_ref={t['transaction_ref']}, status={t.get('status')}, "
                f"completed_date={t.get('completed_date')}, completed_time={t.get('completed_time')}, "
                f"amount_lkr={t.get('amount_lkr')}, payment_method={t.get('payment_method')}, "
                f"failure_speech={t.get('failure_speech') or 'none'}")

    @function_tool()
    @api_guard
    async def check_refund_status(self, context: RunContext, reference: str) -> str:
        """Look up a refund for the verified merchant.

        Args:
            reference: Transaction reference, refund reference (e.g. "RFD3312") or order ID.
        """
        if msg := self._not_verified():
            return msg
        result = await self.client.lookup(
            "refund",
            {"merchant_id": self.state.verified_merchant_id, "ref": reference},
            owner_merchant_id=self.state.verified_merchant_id,
        )
        if not result.found:
            return "not_found: no refund for that reference under this merchant account."
        r = result.record
        return (f"found: refund_ref={r['refund_ref']}, transaction_ref={r.get('transaction_ref')}, "
                f"status={r.get('status')}, processed_date={r.get('processed_date')}, "
                f"amount_lkr={r.get('amount_lkr')}, rrn={r.get('rrn')} (only if asked), "
                f"expected_days_speech={r.get('expected_days_speech')}")

    # ---------- knowledge base ----------
    @function_tool()
    @api_guard
    async def search_knowledge_base(self, context: RunContext, query: str) -> str:
        """Search the WebxPay technical knowledge base.

        Args:
            query: A short English description of the caller's issue or question.
        """
        articles = await self.client.search_kb(query)
        if not articles:
            return "no_match: nothing relevant in the knowledge base."
        return "\n\n".join(f"[{a['title']}] {a['answer_speech']}" for a in articles)

    # ---------- write-back ----------
    @function_tool()
    async def record_sales_lead(
        self, context: RunContext, kind: Literal["onboarding", "pricing"], company_name: str,
        email: str, contact_name: str = "", phone: str = "", business_type: str = "",
        monthly_volume: str = "",
    ) -> str:
        """Save a sales enquiry (kind "onboarding") or pricing quotation request (kind "pricing").

        Args:
            kind: "onboarding" for a business that wants to use WebxPay, "pricing" for a quotation request.
            company_name: The caller's company name.
            email: Email address, written normally, e.g. "nuwan@example.lk".
            contact_name: The caller's name.
            phone: Phone number, digits only.
            business_type: Type of business, e.g. "online clothing store".
            monthly_volume: Estimated monthly transaction volume, as the caller said it.
        """
        lead_ref = await self.client.create_lead(
            kind=kind, company_name=company_name, contact_name=contact_name, email=email,
            phone=phone or self.state.caller, business_type=business_type,
            monthly_volume=monthly_volume, call_id=self.state.call_id,
        )
        logger.info("Lead recorded: %s (%s)", lead_ref or "local", kind)
        return "recorded: tell the caller a payment specialist will contact them shortly."

    @function_tool()
    async def create_support_ticket(
        self, context: RunContext,
        category: Literal["settlement", "refund", "chargeback", "technical",
                          "payment_status", "general"],
        description: str,
    ) -> str:
        """Open a support case for the caller and get the case reference.

        Args:
            category: The topic of the case.
            description: A short English summary of the problem and what was already tried.
        """
        team = {"settlement": "Finance", "refund": "Finance", "chargeback": "Disputes",
                "technical": "Technical"}.get(category, "Support")
        case_ref = await self.client.create_case(
            merchant_id=self.state.verified_merchant_id or "", category=category,
            description=description, assigned_team=team, call_id=self.state.call_id,
        )
        self.state.cases.append(case_ref)
        return f"created: case_ref={case_ref}. Read the reference to the caller one character at a time."

    @function_tool()
    async def prepare_handoff(
        self, context: RunContext,
        team: Literal["support", "settlement", "technical", "sales"],
        summary: str,
    ) -> str:
        """Before a transfer: check office hours and share the conversation summary
        with the team. Call this before transfer_to_team.

        Args:
            team: The team the caller needs.
            summary: Two or three English sentences: who the caller is, what they need, what was already checked.
        """
        is_open = await office_is_open(self.pbx)
        category = {"settlement": "settlement", "technical": "technical"}.get(team, "general")
        assigned = {"settlement": "Finance", "technical": "Technical"}.get(team, "Support")

        if is_open is False:
            case_ref = await self.client.create_case(
                merchant_id=self.state.verified_merchant_id or "", category=category,
                description=f"[Callback - office closed, wanted {team}] {summary}",
                assigned_team=assigned, call_id=self.state.call_id,
            )
            self.state.cases.append(case_ref)
            self.state.handoff_team = None
            return (f"office_closed: no transfer possible. A support request was created, "
                    f"case_ref={case_ref}. Tell the caller our team is available during official "
                    f"business hours and will get back to them as soon as possible. Read the case "
                    f"reference one character at a time. Do not call transfer_to_team.")

        case_ref = await self.client.create_case(
            merchant_id=self.state.verified_merchant_id or "", category=category,
            description=f"[Transferred to {team}] {summary}", assigned_team=assigned,
            call_id=self.state.call_id,
        )
        self.state.cases.append(case_ref)
        self.state.handoff_team = team
        return ("ready: say the hold message now (\"Certainly. Please hold while I transfer your "
                "call to the appropriate WebxPay representative. I'll also share the details of our "
                "conversation so you won't need to repeat yourself.\"), then call transfer_to_team "
                f"with team=\"{team}\".")

    @function_tool()
    async def transfer_to_team(
        self, context: RunContext,
        team: Literal["support", "settlement", "technical", "sales"],
    ) -> str:
        """Transfer the call to a WebxPay team. Only after prepare_handoff returned "ready".
        Do not speak after this tool.

        Args:
            team: The same team given to prepare_handoff.
        """
        if self.state.handoff_team != team:
            return "not_ready: call prepare_handoff for this team first."
        if self.pbx is None:
            return "failed: transfers are not available. Offer to create a support ticket."
        # Let the hold message finish before the caller leg moves
        await context.wait_for_playout()
        extension = config.TEAM_EXTENSIONS[team]
        try:
            ok, text = await self.pbx.call_tool("transfer_call", {"destination number": extension})
        except Exception as e:  # noqa: BLE001
            ok, text = False, str(e)
        if not ok:
            logger.error("transfer_call to %s failed: %s", extension, text)
            self.state.handoff_team = None
            return ("failed: the transfer did not go through. Apologise, tell the caller their "
                    "request is saved and the team will call them back.")
        logger.info("Transferred to %s (%s): %s", team, extension, text)
        self.state.ending = f"transferred_{team}"
        return "transferred: do not speak."

    @function_tool()
    async def end_call(self, context: RunContext) -> str:
        """End the call after you have said the goodbye message."""
        self.state.ending = "completed"
        await context.wait_for_playout()
        await hang_up(self.job_ctx, self.state)
        return "call ended"


async def hang_up(job_ctx: JobContext, state: CallState) -> None:
    if state.ending_in_progress:
        return
    state.ending_in_progress = True
    await asyncio.sleep(0.5)  # let the last audio frames reach the caller
    # Deleting the room disconnects the SIP participant, which hangs up the PBX leg
    await job_ctx.delete_room()
