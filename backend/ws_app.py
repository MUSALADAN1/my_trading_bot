# backend/ws_app.py
import os
import json
import asyncio
import logging
from typing import Dict, Set, Any

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
from backend.auth import parse_token_get_user, DEFAULT_SECRET
import uvicorn

app = FastAPI()

# track only authorized websockets (set of WebSocket) and per-connection user info
connections: Set[WebSocket] = set()
connections_info: Dict[WebSocket, Dict[str, Any]] = {}

# logger
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)


def _get_secret() -> str:
    """Return AUTH_SECRET from env if set, otherwise fall back to default from auth module."""
    return os.environ.get("AUTH_SECRET") or DEFAULT_SECRET or ""


@app.websocket("/ws/dashboard")
async def ws_dashboard(ws: WebSocket):
    """
    WebSocket endpoint for dashboard clients.
    Clients must provide a token as a query param, e.g.:
      ws://localhost:8001/ws/dashboard?token=<signed-token>

    The token is validated using backend.auth.parse_token_get_user.
    Unauthorized clients are rejected (closed with code 1008).
    """
    # read token from query params (preferred)
    token = ws.query_params.get("token")

    # fallback: allow Authorization header if client provides it
    if not token:
        try:
            auth_hdr = ws.headers.get("authorization") or ws.headers.get("Authorization")
            if auth_hdr and auth_hdr.lower().startswith("bearer "):
                token = auth_hdr.split(" ", 1)[1].strip()
        except Exception:
            token = None

    secret = _get_secret()
    userinfo = None
    if token:
        try:
            userinfo = parse_token_get_user(token, secret)
        except Exception:
            userinfo = None

    if not userinfo:
        # reject unauthorized connection before accept
        try:
            await ws.close(code=1008, reason="unauthorized")
        except Exception:
            pass
        return

    # accept and register
    await ws.accept()
    connections.add(ws)
    connections_info[ws] = userinfo
    logger.info("ws connected: user=%s (total=%d)", userinfo.get("username"), len(connections))

    try:
        while True:
            # keep connection open; we don't rely on client messages but receive_text() lets us detect disconnects
            await ws.receive_text()
    except WebSocketDisconnect:
        logger.info("ws disconnected: user=%s", userinfo.get("username"))
        connections.discard(ws)
        connections_info.pop(ws, None)
    except Exception as e:
        logger.exception("ws error: %s", e)
        connections.discard(ws)
        connections_info.pop(ws, None)


@app.post("/emit")
async def emit(req: Request):
    try:
        payload = await req.json()
    except Exception as e:
        logger.exception("emit: invalid json")
        return {"ok": False, "error": "invalid_json", "details": str(e)}

    text = json.dumps(payload)
    coros = []
    dead = []

    for ws in list(connections):
        try:
            coros.append(ws.send_text(text))
        except Exception:
            logger.exception("emit: failed to schedule send to ws; removing")
            dead.append(ws)

    for d in dead:
        connections.discard(d)
        connections_info.pop(d, None)

    if coros:
        results = await asyncio.gather(*coros, return_exceptions=True)
        for r in results:
            if isinstance(r, Exception):
                logger.exception("emit: per-client exception: %s", r)

    logger.debug("emit: payload=%s sent_to=%d", payload, len(connections))
    return {"ok": True, "sent_to": len(connections)}


if __name__ == "__main__":
    uvicorn.run("backend.ws_app:app", host="0.0.0.0", port=8001, reload=True)
