# content from "backend/sentry_init.py" snippet (paste here)
# backend/sentry_init.py
import os
import sentry_sdk
from sentry_sdk.integrations.logging import LoggingIntegration
from sentry_sdk.integrations.threading import ThreadingIntegration

SENTRY_DSN = os.getenv("SENTRY_DSN", None)  # set this in environment or CI secrets

if SENTRY_DSN:
    sentry_logging = LoggingIntegration(
        level=None,        # capture all logging levels
        event_level="ERROR"  # send errors as events
    )
    sentry_sdk.init(
        dsn=SENTRY_DSN,
        integrations=[sentry_logging, ThreadingIntegration()],
        traces_sample_rate=0.05,
        environment=os.getenv("ENV", "development"),
        release=os.getenv("RELEASE", None)
    )
else:
    # No DSN configured — Sentry disabled
    pass
