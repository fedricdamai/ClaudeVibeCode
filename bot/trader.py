import logging
import time
from dataclasses import dataclass, field

from bot.config import Config
from bot.exchange import Exchange
from bot.levels import find_support_resistance

logger = logging.getLogger(__name__)


@dataclass
class ActiveOrder:
    level: float
    level_type: str  # "support" or "resistance"
    order: dict
    stop_loss: float
    take_profit: float


class Trader:
    """Core trading logic: detect levels, place buys at support & resistance."""

    def __init__(self, config: Config, exchange: Exchange):
        self.config = config
        self.exchange = exchange
        self.active_orders: list[ActiveOrder] = []
        self.traded_levels: set[float] = set()

    def run_once(self) -> dict:
        """Run a single iteration: detect levels, check proximity, place orders.

        Returns a summary dict of what happened this cycle.
        """
        df = self.exchange.fetch_ohlcv()
        levels = find_support_resistance(
            df,
            tolerance_pct=self.config.level_tolerance_pct,
            min_touches=self.config.min_touches,
        )

        current_price = levels["current_price"]
        support_levels = levels["support"]
        resistance_levels = levels["resistance"]

        logger.info(
            f"Price: {current_price:.2f} | "
            f"Support levels: {support_levels[:5]} | "
            f"Resistance levels: {resistance_levels[:5]}"
        )

        orders_placed = []
        entry_tolerance = self.config.entry_tolerance_pct / 100.0

        for level in support_levels:
            if level in self.traded_levels:
                continue
            distance_pct = abs(current_price - level) / current_price
            if distance_pct <= entry_tolerance:
                order = self._place_buy_at_level(level, "support", current_price)
                if order:
                    orders_placed.append(order)

        for level in resistance_levels:
            if level in self.traded_levels:
                continue
            distance_pct = abs(current_price - level) / current_price
            if distance_pct <= entry_tolerance:
                order = self._place_buy_at_level(level, "resistance", current_price)
                if order:
                    orders_placed.append(order)

        self._check_exits(current_price)

        return {
            "current_price": current_price,
            "support_levels": support_levels[:5],
            "resistance_levels": resistance_levels[:5],
            "orders_placed": len(orders_placed),
            "active_orders": len(self.active_orders),
        }

    def _place_buy_at_level(self, level: float, level_type: str, current_price: float) -> ActiveOrder | None:
        """Place a buy order at a support or resistance level."""
        try:
            order = self.exchange.place_market_buy(self.config.order_size)

            entry_price = current_price
            stop_loss = entry_price * (1 - self.config.stop_loss_pct / 100)
            take_profit = entry_price * (1 + self.config.take_profit_pct / 100)

            active = ActiveOrder(
                level=level,
                level_type=level_type,
                order=order,
                stop_loss=stop_loss,
                take_profit=take_profit,
            )
            self.active_orders.append(active)
            self.traded_levels.add(level)

            logger.info(
                f"BUY at {level_type} {level:.2f} | "
                f"Entry: {entry_price:.2f} | "
                f"SL: {stop_loss:.2f} | TP: {take_profit:.2f}"
            )
            return active

        except Exception as e:
            logger.error(f"Failed to place order at {level_type} {level:.2f}: {e}")
            return None

    def _check_exits(self, current_price: float):
        """Check if any active orders hit stop loss or take profit."""
        remaining = []
        for active in self.active_orders:
            if current_price <= active.stop_loss:
                logger.info(
                    f"STOP LOSS hit for {active.level_type} level {active.level:.2f} | "
                    f"Price: {current_price:.2f} <= SL: {active.stop_loss:.2f}"
                )
                self.traded_levels.discard(active.level)
            elif current_price >= active.take_profit:
                logger.info(
                    f"TAKE PROFIT hit for {active.level_type} level {active.level:.2f} | "
                    f"Price: {current_price:.2f} >= TP: {active.take_profit:.2f}"
                )
                self.traded_levels.discard(active.level)
            else:
                remaining.append(active)
        self.active_orders = remaining

    def run_loop(self):
        """Run the bot continuously."""
        mode = "PAPER" if self.config.paper_trade else "LIVE"
        logger.info(f"Starting bot [{mode}] on {self.config.symbol} ({self.config.timeframe})")

        while True:
            try:
                summary = self.run_once()
                logger.info(f"Cycle complete: {summary}")
            except Exception as e:
                logger.error(f"Error in trading cycle: {e}")
            time.sleep(self.config.check_interval)
