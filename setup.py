# setup.py (place at repo root)
from setuptools import setup, find_packages

setup(
    name="my_trading_bot",
    version="0.1.0",
    description="MyTradingBot - trading bot",
    packages=find_packages(exclude=("tests", "docs", "backend/.venv",)),
)
