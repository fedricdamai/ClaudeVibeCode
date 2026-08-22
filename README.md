# Auto Trading Bot - Support & Resistance Levels

An automated trading bot that detects support and resistance levels from historical price data and places buy orders when price approaches those levels.

## How it works

1. **Fetches candle data** from your configured exchange via ccxt
2. **Detects support/resistance levels** using swing-point analysis and price clustering
3. **Places buy orders** when price is within tolerance of a confirmed level
4. **Manages positions** with configurable stop-loss and take-profit

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your exchange API keys and preferences
```

## Configuration

All settings are in `.env` (see `.env.example` for all options):

| Variable | Description | Default |
|---|---|---|
| `EXCHANGE_ID` | ccxt exchange id | `binance` |
| `SYMBOL` | Trading pair | `BTC/USDT` |
| `TIMEFRAME` | Candle timeframe | `1h` |
| `ORDER_SIZE` | Buy size in quote currency | `50` |
| `STOP_LOSS_PCT` | Stop loss % | `2.0` |
| `TAKE_PROFIT_PCT` | Take profit % | `4.0` |
| `PAPER_TRADE` | Simulate orders | `true` |

## Run

```bash
python main.py
```

## Tests

```bash
pip install pytest
pytest tests/ -v
```

## Disclaimer

This bot is for educational purposes. Trading involves risk. Use paper trading mode first. Never trade with money you can't afford to lose.
