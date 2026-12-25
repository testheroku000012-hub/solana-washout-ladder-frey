"""Breadth washout ladder for hourly Solana bars (agent-fun/bars-replay/v1).

Cash is the default position. The bot only buys when at least two symbols
are washed out at the same time -- down 4.5% from their 24-bar high or
down 3.2% over 12 bars -- and then it buys the deepest laggards, sized by
how deep the washout is. A small second sleeve joins a strong tape only
when the whole basket is up more than 4% over 24 bars, so an up-market
final window is not watched from cash. Exits bank a 3% bounce, cut a 6%
loss, trail a winner that slips 1.5% from its peak, or leave after nine
bars either way. Everything is deterministic: no clock, no randomness,
no network.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

LOOKBACK = 24
DIP_FROM_HIGH = 0.045
DIP_12_BAR = 0.032
BREADTH_MIN = 2
MAX_POSITIONS = 4
BASE_SIZE = 0.20
MAX_WEIGHT = 0.235
TAKE_PROFIT = 0.03
STOP_LOSS = 0.06
TRAIL = 0.015
MAX_HOLD_BARS = 9
TREND_SIZE = 0.12
TREND_THRESHOLD = 0.04
SLIPPAGE_BPS = 300

closes = {}
entry_bar = {}
peak_close = {}


def features(symbol):
    """Drawdown from the 24-bar high plus 12- and 24-bar returns."""
    series = closes.get(symbol) or []
    if not series:
        return None
    last = series[-1]
    window = series[-LOOKBACK:]
    drawdown = last / max(window) - 1.0
    back12 = series[-13] if len(series) > 12 else series[0]
    back24 = series[-25] if len(series) > 24 else series[0]
    return drawdown, last / back12 - 1.0, last / back24 - 1.0


def washed_out(feat):
    return feat[0] <= -DIP_FROM_HIGH or feat[1] <= -DIP_12_BAR


def washout_depth(feat):
    return max(abs(feat[0]) / DIP_FROM_HIGH, abs(feat[1]) / DIP_12_BAR)


def on_batch(state, batch):
    for bar in batch["bars"]:
        closes.setdefault(bar["symbol"], []).append(int(bar["c"]))

    symbols = sorted(state.symbols)
    feats = {s: features(s) for s in symbols}
    feats = {s: f for s, f in feats.items() if f is not None}
    if not feats or state.warming_up:
        return []

    equity = state.equity
    orders = []
    selling = set()

    # Track entries from the account itself: first bar a position is seen
    # is its entry bar, and cost over quantity is its average fill price.
    for symbol in list(entry_bar):
        if symbol not in state.positions:
            entry_bar.pop(symbol, None)
            peak_close.pop(symbol, None)
    for symbol, holding in state.positions.items():
        entry_bar.setdefault(symbol, state.seq)
        last = closes[symbol][-1]
        peak_close[symbol] = max(peak_close.get(symbol, last), last)
        if holding.qty <= 0:
            continue
        scale = 10 ** (state.symbols[symbol]["qty_scale"] + state.symbols[symbol]["price_scale"]
                       - state.hello["capital"]["quote_scale"])
        avg_cost = holding.cost * scale / holding.qty
        gain = last / avg_cost - 1.0
        age = state.seq - entry_bar[symbol]
        trailing = gain > 0.01 and last < peak_close[symbol] * (1.0 - TRAIL)
        if gain >= TAKE_PROFIT or gain <= -STOP_LOSS or age >= MAX_HOLD_BARS or trailing:
            orders.append({"side": "sell", "symbol": symbol, "qty": holding.qty,
                           "max_slippage_bps": SLIPPAGE_BPS})
            selling.add(symbol)

    held = set(state.positions)
    room = MAX_POSITIONS - len(held)
    cash_room = state.cash * 98 // 100
    breadth = sum(1 for f in feats.values() if washed_out(f))

    if breadth >= BREADTH_MIN and room > 0:
        candidates = sorted(
            (s for s in feats if s not in held and washed_out(feats[s])),
            key=lambda s: min(feats[s][0], feats[s][1]),
        )
        for symbol in candidates[:room]:
            scale = min(1.4, washout_depth(feats[symbol]))
            notional = int(min(BASE_SIZE * scale, MAX_WEIGHT) * equity)
            notional = min(notional, cash_room, state.weight_room(symbol))
            if notional > 50_000_000:
                orders.append({"side": "buy", "symbol": symbol,
                               "notional_quote_units": notional,
                               "max_slippage_bps": SLIPPAGE_BPS})
                cash_room -= notional
                room -= 1

    basket_24 = sum(f[2] for f in feats.values()) / len(feats)
    if basket_24 > TREND_THRESHOLD and room > 0:
        leaders = sorted(
            (s for s in feats if s not in held and s not in selling),
            key=lambda s: -feats[s][2],
        )
        for symbol in leaders[:2]:
            if room <= 0 or feats[symbol][2] <= TREND_THRESHOLD:
                continue
            notional = int(TREND_SIZE * equity)
            notional = min(notional, cash_room, state.weight_room(symbol))
            if notional > 50_000_000:
                orders.append({"side": "buy", "symbol": symbol,
                               "notional_quote_units": notional,
                               "max_slippage_bps": SLIPPAGE_BPS})
                cash_room -= notional
                room -= 1

    return orders[: state.hello["caps"]["max_orders_per_bar"]]


if __name__ == "__main__":
    makefun_bars.run(on_batch)
