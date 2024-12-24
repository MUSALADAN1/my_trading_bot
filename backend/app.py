# backend/app.py
from flask import Flask
from flask_cors import CORS
from bot_controller import bot_api
# top of backend/app.py
from backend.sentry_init import *
# in backend startup code (app.py) add:
from my_trading_bot.observability import metrics
import threading
t = threading.Thread(target=metrics.run_metrics_server, kwargs={"port":9100}, daemon=True)
t.start()



app = Flask(__name__)
CORS(app)  # Allow React frontend to call our API

# Register the trading-bot blueprint
app.register_blueprint(bot_api, url_prefix='/api')

if __name__ == '__main__':
    # Run on port 5000, accessible from localhost
    app.run(host='0.0.0.0', port=5000, debug=True)
