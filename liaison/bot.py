from __future__ import annotations

import asyncio
import json
import logging
import os
import sqlite3
import time
import uuid
from collections import defaultdict, deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import discord
from discord import app_commands
import httpx
import jwt
from prometheus_client import CollectorRegistry, Counter, Histogram, start_http_server

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("discord-liaison")

ALLOWED_DIAGNOSTIC = "quantum-platform-pod-readiness"
COMMAND_ALIASES = {
    "!diag": ALLOWED_DIAGNOSTIC,
    "/diag": ALLOWED_DIAGNOSTIC,
    "!readiness": ALLOWED_DIAGNOSTIC,
    "diag": ALLOWED_DIAGNOSTIC,
}
TERMINAL_STATUSES = {
    "completed",
    "succeeded",
    "failed",
    "hermes_timeout",
    "diagnostic_no_data",
    "error",
}


class LiaisonMetrics:
    def __init__(self, registry: CollectorRegistry | None = None):
        self.registry = registry or CollectorRegistry()
        self.e2e_latency = Histogram(
            "liaison_e2e_response_latency_seconds",
            "End-to-end Discord request handling latency",
            registry=self.registry,
        )
        self.acp_latency = Histogram(
            "liaison_acp_queue_run_latency_seconds",
            "ACP queue and run execution latency",
            registry=self.registry,
        )
        self.model_latency = Histogram(
            "liaison_model_latency_seconds",
            "Inference model latency",
            registry=self.registry,
        )
        self.adapter_errors = Counter(
            "liaison_adapter_errors_total",
            "Total adapter errors by reason",
            labelnames=("reason",),
            registry=self.registry,
        )
        self.adapter_retries = Counter(
            "liaison_adapter_retries_total",
            "Total transient retries against ACP",
            registry=self.registry,
        )
        self.duplicate_suppressed = Counter(
            "liaison_duplicate_suppressed_total",
            "Total duplicate Discord events suppressed",
            registry=self.registry,
        )
        self.unauthorised_requests = Counter(
            "liaison_unauthorised_requests_total",
            "Total unlinked or unauthorised requests denied",
            registry=self.registry,
        )


class StateStore:
    def __init__(self, db_path: str | Path):
        self.db_path = str(db_path)
        if self.db_path != ":memory:":
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        with self.conn:
            self.conn.execute("PRAGMA journal_mode=WAL;")
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS requests (
                    event_id TEXT PRIMARY KEY,
                    idempotency_key TEXT UNIQUE NOT NULL,
                    external_user_id TEXT NOT NULL,
                    platform_sub TEXT NOT NULL,
                    acp_task_id TEXT,
                    acp_run_id TEXT,
                    status TEXT NOT NULL,
                    response_text TEXT,
                    updated_at TEXT NOT NULL
                )
                """
            )

    def get(self, event_id: str) -> dict[str, Any] | None:
        row = self.conn.execute("SELECT * FROM requests WHERE event_id = ?", (event_id,)).fetchone()
        return dict(row) if row else None

    def reserve(self, event_id: str, idem_key: str, user_id: str, sub: str) -> bool:
        now = datetime.now(timezone.utc).isoformat()
        with self.conn:
            cur = self.conn.execute(
                """
                INSERT OR IGNORE INTO requests
                (event_id, idempotency_key, external_user_id, platform_sub, status, updated_at)
                VALUES (?, ?, ?, ?, 'reserved', ?)
                """,
                (event_id, idem_key, user_id, sub, now),
            )
            return cur.rowcount == 1

    def update(
        self,
        event_id: str,
        *,
        task_id: str | None = None,
        run_id: str | None = None,
        status: str,
        response_text: str | None = None,
    ) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self.conn:
            self.conn.execute(
                """
                UPDATE requests
                SET acp_task_id = COALESCE(?, acp_task_id),
                    acp_run_id = COALESCE(?, acp_run_id),
                    status = ?,
                    response_text = COALESCE(?, response_text),
                    updated_at = ?
                WHERE event_id = ?
                """,
                (task_id, run_id, status, response_text, now, event_id),
            )


def parse_envelope(payload: dict[str, Any]) -> dict[str, str]:
    if not isinstance(payload, dict):
        raise ValueError("Payload must be a JSON object")
    author = payload.get("author")
    if not isinstance(author, dict) or author.get("bot") is True:
        raise ValueError("Missing valid non-bot author")
    content = payload.get("content")
    if not isinstance(content, str) or not content.strip():
        raise ValueError("Message content must be non-empty")

    tokens = content.strip().split()
    cmd = tokens[1].lower() if (tokens[0].startswith("<@") and len(tokens) > 1) else tokens[0].lower()
    diagnostic = COMMAND_ALIASES.get(cmd)
    if not diagnostic:
        raise ValueError(f"Unsupported command: {cmd}")

    event_id = str(payload.get("id", "")).strip()
    guild_id = str(payload.get("guild_id", "")).strip()
    channel_id = str(payload.get("channel_id", "")).strip()
    user_id = str(author.get("id", "")).strip()
    if not (event_id and guild_id and channel_id and user_id):
        raise ValueError("Missing required Discord snowflake identifiers")

    return {
        "event_id": event_id,
        "guild_id": guild_id,
        "channel_id": channel_id,
        "user_id": user_id,
        "diagnostic": diagnostic,
    }


def extract_fields(data: dict[str, Any]) -> dict[str, Any]:
    task = data.get("task") if isinstance(data.get("task"), dict) else data
    runs = data.get("runs") if isinstance(data.get("runs"), list) else []
    run = runs[-1] if runs else (data.get("run") if isinstance(data.get("run"), dict) else {})
    return {
        "task_id": task.get("id") or task.get("task_id") or data.get("id"),
        "run_id": run.get("id") or run.get("run_id") or task.get("run_id"),
        "status": str(run.get("status") or task.get("status") or data.get("status") or "queued").lower(),
        "explanation": run.get("summary") or run.get("explanation") or run.get("result") or task.get("summary") or task.get("explanation") or data.get("summary") or data.get("explanation"),
        "evidence": data.get("evidence") or run.get("evidence") or task.get("evidence"),
        "model_latency_ms": run.get("model_latency_ms") or task.get("model_latency_ms"),
    }


class LiaisonService:
    def __init__(
        self,
        *,
        links: dict[str, dict[str, Any]],
        store: StateStore,
        private_key_pem: bytes,
        acp_base_url: str,
        metrics: LiaisonMetrics,
        http_client: httpx.Client | None = None,
        max_retries: int = 2,
        retry_backoff_s: float = 0.25,
        poll_interval_s: float = 2.0,
        poll_timeout_s: float = 210.0,
    ):
        self.links = links
        self.store = store
        self.private_key_pem = private_key_pem
        self.acp_base_url = acp_base_url.rstrip("/")
        self.metrics = metrics
        self.client = http_client or httpx.Client(timeout=15.0)
        self.max_retries = max_retries
        self.retry_backoff_s = retry_backoff_s
        self.poll_interval_s = poll_interval_s
        self.poll_timeout_s = poll_timeout_s
        self._rate_buckets: dict[str, deque[float]] = defaultdict(deque)

    def _mint_jwt(self, principal: dict[str, Any]) -> str:
        now = int(time.time())
        claims = {
            "iss": "quantum-platform",
            "aud": "agent-control-plane",
            "sub": principal["platform_sub"],
            "tenant": principal.get("tenant", "nyameko"),
            "scope": " ".join(principal.get("scopes", ["admin:diagnostics"])),
            "iat": now,
            "nbf": now,
            "exp": now + 75,
            "jti": str(uuid.uuid4()),
        }
        return jwt.encode(claims, self.private_key_pem, algorithm="EdDSA")

    def _acp_request(self, method: str, path: str, principal: dict[str, Any], **kwargs: Any) -> dict[str, Any]:
        url = f"{self.acp_base_url}{path}"
        headers = kwargs.pop("headers", {})
        for attempt in range(self.max_retries + 1):
            try:
                req_headers = {**headers, "Authorization": f"Bearer {self._mint_jwt(principal)}"}
                resp = self.client.request(method, url, headers=req_headers, **kwargs)
                if resp.status_code in (502, 503, 504):
                    raise httpx.HTTPStatusError(f"HTTP {resp.status_code}", request=resp.request, response=resp)
                if resp.status_code >= 400:
                    raise RuntimeError(f"ACP rejected request with HTTP {resp.status_code}")
                return resp.json()
            except (httpx.TransportError, httpx.HTTPStatusError) as exc:
                if attempt < self.max_retries:
                    self.metrics.adapter_retries.inc()
                    time.sleep(self.retry_backoff_s * (2 ** attempt))
                else:
                    raise RuntimeError(f"ACP unavailable: {exc}") from exc
        raise RuntimeError("ACP unavailable")

    def _check_rate_limit(self, user_id: str, limit: int = 5, window_s: float = 60.0) -> bool:
        now = time.monotonic()
        bucket = self._rate_buckets[user_id]
        while bucket and bucket[0] <= now - window_s:
            bucket.popleft()
        if len(bucket) >= limit:
            return False
        bucket.append(now)
        return True

    def handle_event(self, payload: dict[str, Any]) -> dict[str, Any]:
        t0 = time.monotonic()
        try:
            env = parse_envelope(payload)
        except ValueError as exc:
            self.metrics.adapter_errors.labels(reason="malformed").inc()
            self.metrics.e2e_latency.observe(time.monotonic() - t0)
            return {"status": "malformed_event", "is_error": True, "message": f"Invalid request: {exc}"}

        if not self._check_rate_limit(env["user_id"]):
            self.metrics.adapter_errors.labels(reason="rate_limited").inc()
            self.metrics.e2e_latency.observe(time.monotonic() - t0)
            return {"status": "rate_limited", "is_error": True, "message": "Rate limit exceeded; retry shortly."}

        principal = self.links.get(env["user_id"])
        if not principal or "admin:diagnostics" not in principal.get("scopes", ["admin:diagnostics"]):
            self.metrics.unauthorised_requests.inc()
            self.metrics.e2e_latency.observe(time.monotonic() - t0)
            return {
                "status": "unauthorised",
                "is_error": True,
                "message": f"Access denied: Discord ID `{env['user_id']}` is not linked to an authorised platform account.",
            }

        idem_key = str(uuid.uuid5(uuid.NAMESPACE_URL, f"discord:{env['guild_id']}:{env['channel_id']}:{env['event_id']}"))
        if not self.store.reserve(env["event_id"], idem_key, env["user_id"], principal["platform_sub"]):
            self.metrics.duplicate_suppressed.inc()
            existing = self.store.get(env["event_id"]) or {}
            self.metrics.e2e_latency.observe(time.monotonic() - t0)
            return {
                "status": existing.get("status", "duplicate"),
                "task_id": existing.get("acp_task_id"),
                "suppressed_duplicate": True,
                "is_error": False,
                "message": existing.get("response_text")
                or f"Duplicate event suppressed; existing ACP task `{existing.get('acp_task_id')}`.",
            }

        try:
            acp_t0 = time.monotonic()
            submitted = extract_fields(
                self._acp_request(
                    "POST",
                    "/v1/admin/tasks",
                    principal,
                    headers={"Idempotency-Key": idem_key},
                    json={"diagnostic": env["diagnostic"]},
                )
            )
            task_id = str(submitted["task_id"])
            self.store.update(env["event_id"], task_id=task_id, run_id=submitted.get("run_id"), status=submitted["status"])

            deadline = time.monotonic() + self.poll_timeout_s
            latest = submitted
            while latest["status"] not in TERMINAL_STATUSES and time.monotonic() < deadline:
                time.sleep(self.poll_interval_s)
                latest = extract_fields(self._acp_request("GET", f"/v1/admin/tasks/{task_id}", principal))

            self.metrics.acp_latency.observe(time.monotonic() - acp_t0)
            if latest.get("model_latency_ms") is not None:
                self.metrics.model_latency.observe(float(latest["model_latency_ms"]) / 1000.0)

            lines = [
                f"**ACP Task:** `{task_id}`",
                f"**Run:** `{latest.get('run_id') or 'pending'}` | **Status:** `{latest['status']}`",
            ]
            if latest.get("evidence"):
                lines.append(f"**Evidence:** `{str(latest['evidence'])[:350]}`")
            if latest.get("explanation"):
                lines.append(f"**Analysis:**\n{str(latest['explanation'])[:1200]}")
            elif latest["status"] not in ("completed", "succeeded"):
                lines.append(f"**Result:** Run ended in state `{latest['status']}` without a model explanation.")

            reply_text = "\n".join(lines)
            self.store.update(env["event_id"], run_id=latest.get("run_id"), status=latest["status"], response_text=reply_text)
            self.metrics.e2e_latency.observe(time.monotonic() - t0)
            return {
                "status": latest["status"],
                "task_id": task_id,
                "run_id": latest.get("run_id"),
                "is_error": latest["status"] not in ("completed", "succeeded"),
                "message": reply_text,
            }
        except Exception as exc:
            self.metrics.adapter_errors.labels(reason="acp_unavailable").inc()
            err_msg = f"ACP service unavailable; diagnostic was not completed ({exc})."
            self.store.update(env["event_id"], status="acp_unavailable", response_text=err_msg)
            self.metrics.e2e_latency.observe(time.monotonic() - t0)
            return {"status": "acp_unavailable", "is_error": True, "message": err_msg}


class LiaisonBot(discord.Client):
    def __init__(self, service: LiaisonService):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(intents=intents)
        self.service = service
        self.tree = app_commands.CommandTree(self)

    async def setup_hook(self) -> None:
        @self.tree.command(name="diag", description="Run the authorised quantum-platform readiness diagnostic")
        async def diag_cmd(interaction: discord.Interaction) -> None:
            await interaction.response.defer(thinking=True)
            envelope = {
                "id": str(interaction.id),
                "guild_id": str(interaction.guild_id or "dm"),
                "channel_id": str(interaction.channel_id or "dm"),
                "content": "/diag",
                "author": {"id": str(interaction.user.id), "bot": interaction.user.bot},
            }
            res = await asyncio.to_thread(self.service.handle_event, envelope)
            await interaction.followup.send(res["message"])

        await self.tree.sync()

    async def on_ready(self) -> None:
        log.info("Connected to Discord as %s", self.user)

    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot or not message.guild:
            return
        content = message.content.strip()
        is_mention = self.user is not None and (
            content.startswith(f"<@{self.user.id}>") or content.startswith(f"<@!{self.user.id}>")
        )
        if not (content.startswith("!diag") or content.startswith("!readiness") or is_mention):
            return

        envelope = {
            "id": str(message.id),
            "guild_id": str(message.guild.id),
            "channel_id": str(message.channel.id),
            "content": content,
            "author": {"id": str(message.author.id), "bot": message.author.bot},
        }
        async with message.channel.typing():
            res = await asyncio.to_thread(self.service.handle_event, envelope)
        await message.reply(res["message"], mention_author=False)


def main() -> None:
    metrics = LiaisonMetrics()
    start_http_server(int(os.environ.get("METRICS_PORT", "9108")), registry=metrics.registry)

    links_raw = json.loads(Path(os.environ.get("ACCOUNT_LINKS_FILE", "/etc/liaison/account-links.json")).read_text())
    service = LiaisonService(
        links=links_raw.get("links", {}),
        store=StateStore(os.environ.get("LIAISON_DB_PATH", "/data/liaison.db")),
        private_key_pem=Path(os.environ.get("ACP_SIGNING_KEY_FILE", "/var/run/acp-signing/private.pem")).read_bytes(),
        acp_base_url=os.environ.get(
            "ACP_BASE_URL",
            "http://agent-control-plane-api.agent-control-plane.svc.cluster.local:8080",
        ),
        metrics=metrics,
    )
    LiaisonBot(service).run(os.environ["DISCORD_BOT_TOKEN"])


if __name__ == "__main__":
    main()
