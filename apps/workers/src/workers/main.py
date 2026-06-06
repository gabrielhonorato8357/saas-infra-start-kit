"""MeterStack workers entry point."""

import asyncio
import os

if __name__ == "__main__":
    if os.getenv("BACKGROUND_WORKER") == "1":
        from workers.background_worker import run_background_worker

        asyncio.run(run_background_worker())
    elif os.getenv("WEBHOOK_WORKER") == "1":
        from workers.webhook_worker import run_webhook_worker

        asyncio.run(run_webhook_worker())
    elif os.getenv("INVOICE_WORKER") == "1":
        from workers.invoice_worker import run_invoice_worker

        asyncio.run(run_invoice_worker())
    else:
        from workers.ingestion_worker import run_ingestion_worker

        asyncio.run(run_ingestion_worker())
