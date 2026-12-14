import asyncio
import logging

from app.core.config import get_settings
from app.db.session import SessionLocal
from excel_integration.graph_client import graph_client
from excel_integration.sync_engine import process_outbox_events, reconcile_workbook_inbound

logger = logging.getLogger("aegisscam.excel_worker")


async def excel_reconciliation_loop(stop_event: asyncio.Event) -> None:
    """
    Periodic background worker that:
      1. Flushes any pending PG -> Excel outbox tasks.
      2. Performs fallback Graph delta / inbound workbook reconciliation if webhooks were missed.
    """
    settings = get_settings()
    interval = max(30, int(settings.EXCEL_RECONCILE_INTERVAL_SECONDS))
    while not stop_event.is_set():
        try:
            with SessionLocal() as db:
                process_outbox_events(db)
                if graph_client.get_valid_access_token(db):
                    graph_client.fetch_delta_changes(db)
                    reconcile_workbook_inbound(db)
        except Exception as exc:  # pragma: no cover - background resilience
            logger.warning("Excel background reconciliation iteration error: %s", exc)

        try:
            await asyncio.wait_for(stop_event.wait(), timeout=interval)
        except asyncio.TimeoutError:
            continue
