# my_trading_bot/observability/metrics.py
from prometheus_client import Counter, Histogram, Gauge, start_http_server
import time

# Metrics
ORDERS_SENT = Counter("bot_orders_sent_total", "Total orders sent by bot", ["adapter"])
ORDERS_FAILED = Counter("bot_orders_failed_total", "Total failed orders", ["adapter", "reason"])
ORDER_LATENCY = Histogram("bot_order_send_latency_seconds", "Latency of order_send", buckets=(0.01, 0.05, 0.1, 0.5, 1, 5))
BOT_UP = Gauge("bot_up", "Is bot running (1=yes)")

def record_order(adapter: str, success: bool, reason: str = None, latency: float = None):
    if success:
        ORDERS_SENT.labels(adapter=adapter).inc()
    else:
        ORDERS_FAILED.labels(adapter=adapter, reason=(reason or "unknown")).inc()
    if latency is not None:
        ORDER_LATENCY.observe(latency)

def run_metrics_server(port: int = 9100):
    BOT_UP.set(1)
    start_http_server(port)
    print(f"Prometheus metrics server running on http://0.0.0.0:{port}/metrics")
    try:
        while True:
            time.sleep(60)
    except KeyboardInterrupt:
        print("Metrics server stopped")

if __name__ == "__main__":
    run_metrics_server(9100)
