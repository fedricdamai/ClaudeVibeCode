#!/usr/bin/env python3
"""Auto Trading Bot - Buys at support and resistance levels."""

import logging
import sys

from bot.config import Config
from bot.exchange import Exchange
from bot.trader import Trader


def setup_logging(level: str):
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler("bot.log"),
        ],
    )


def main():
    config = Config()
    setup_logging(config.log_level)
    logger = logging.getLogger(__name__)

    logger.info("=" * 60)
    logger.info("  Auto Trading Bot - Support & Resistance Levels")
    logger.info("=" * 60)
    logger.info(f"  Exchange:    {config.exchange_id}")
    logger.info(f"  Symbol:      {config.symbol}")
    logger.info(f"  Timeframe:   {config.timeframe}")
    logger.info(f"  Order size:  {config.order_size} (quote)")
    logger.info(f"  Paper trade: {config.paper_trade}")
    logger.info(f"  Stop loss:   {config.stop_loss_pct}%")
    logger.info(f"  Take profit: {config.take_profit_pct}%")
    logger.info("=" * 60)

    exchange = Exchange(config)
    trader = Trader(config, exchange)
    trader.run_loop()


if __name__ == "__main__":
    main()
