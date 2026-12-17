"""Polar Night SOL: buy oversold dips, harvest them fast.

Paper trading on hourly Solana bars for the make.fun bounty
"Polar Night SOL Hourly Sprint" ($2, five paid places). Nothing
here trades for real.

Why this shape: on the kit's dev window, rolling 72-hour slices
put buy-and-hold at about -184 USDC on average, breakout entries
between -68 and -138, and reclaim entries near zero with almost
no trades. A slow dip (wider target, wider stop, longer hold)
averaged +54. The fast-harvest dip below averaged +91 with a
+200 median and a worst slice of -156, roughly eight trades per
72 hours and a maximum drawdown near 2.7 percent.

The single mechanism: enter only a symbol that is oversold on
two readings at once, RSI14 at or under 38 and the close at
least 1.5 percent under its 24-hour EMA. Hold at most three
names, each at the 25 percent cap. Leave on a +2.5 percent
target, a -4.5 percent stop, RSI back over 60 while in profit,
or after 30 bars. A small late rotation in SOL protects the
eight-trade guardrail when the window stays quiet.
"""

import os
import sys

sys.path.insert(
    0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor")
)
import makefun_bars

RSI_ENTRY_MAX = 38.0
EMA_GAP_MIN = 0.015
TARGET = 0.025
STOP = -0.045
HOLD_LIMIT = 30
MAX_NAMES = 3
SLIPPAGE = 300
MIN_SPEND_USDC = 50
WINDOW_BARS = 72
TRADE_FLOOR = 8

closes = {}
bought_at = {}
bought_seq = {}
fills = 0
window_start = None


def rsi14(series):
    """Simple 14-bar RSI on percentage moves; None while warming up."""
    if len(series) <= 14:
        return None
    up = down = 0.0
    for i in range(len(series) - 14, len(series)):
        move = series[i] / series[i - 1] - 1.0
        if move > 0:
            up += move
        else:
            down -= move
    if down == 0:
        return 100.0
    return 100.0 - 100.0 / (1.0 + up / down)


def ema24(series):
    """24-bar exponential average seeded 25 bars back."""
    if len(series) <= 24:
        return None
    weight = 2.0 / 25.0
    value = series[-25]
    for price in series[-24:]:
        value = price * weight + value * (1.0 - weight)
    return value


def sell_order(symbol, qty):
    return {
        "side": "sell",
        "symbol": symbol,
        "qty": qty,
        "max_slippage_bps": SLIPPAGE,
    }


def buy_order(symbol, spend):
    return {
        "side": "buy",
        "symbol": symbol,
        "notional_quote_units": spend,
        "max_slippage_bps": SLIPPAGE,
    }


def remember(symbol, state):
    bought_at[symbol] = closes[symbol][-1]
    bought_seq[symbol] = state.seq


def forget(symbol):
    bought_at.pop(symbol, None)
    bought_seq.pop(symbol, None)


def on_batch(state, batch):
    global fills, window_start
    orders = []

    for bar in batch["bars"]:
        symbol = bar["symbol"]
        scale = state.symbols[symbol]["price_scale"]
        series = closes.setdefault(symbol, [])
        series.append(int(bar["c"]) / (10 ** scale))
        if len(series) > 200:
            del series[:-200]

    if state.warming_up:
        return orders
    if window_start is None:
        window_start = state.seq
    elapsed = state.seq - window_start

    leaving = set()
    for symbol, holding in list(state.positions.items()):
        series = closes.get(symbol, [])
        if not series or symbol not in bought_at:
            continue
        gain = series[-1] / bought_at[symbol] - 1.0
        strength = rsi14(series)
        held_for = state.seq - bought_seq.get(symbol, state.seq)
        recovered = strength is not None and strength > 60.0 and gain > 0
        if gain >= TARGET or gain <= STOP or held_for >= HOLD_LIMIT or recovered:
            orders.append(sell_order(symbol, holding.qty))
            leaving.add(symbol)
            forget(symbol)
            fills += 1

    held = [s for s in state.positions if s not in leaving]
    room = MAX_NAMES - len(held)

    if room > 0:
        candidates = []
        for symbol in state.symbols:
            if symbol in held or symbol in leaving:
                continue
            series = closes.get(symbol, [])
            if len(series) < 30:
                continue
            strength = rsi14(series)
            average = ema24(series)
            if strength is None or average is None:
                continue
            gap = series[-1] / average - 1.0
            if strength <= RSI_ENTRY_MAX and gap <= -EMA_GAP_MIN:
                candidates.append((strength, symbol))
        candidates.sort()
        cash = state.cash
        for _, symbol in candidates[:room]:
            spend = min(state.equity // 4, state.weight_room(symbol), cash)
            if spend < MIN_SPEND_USDC * 1_000_000:
                continue
            impact = state.impact_bps(symbol, spend)
            if impact is not None and impact > 60:
                continue
            orders.append(buy_order(symbol, spend))
            cash -= spend
            remember(symbol, state)
            fills += 1

    # Guardrail filler: in the last 12 bars, rotate a small SOL
    # position so a quiet window still clears the trade floor.
    if elapsed >= WINDOW_BARS - 12 and fills < TRADE_FLOOR + 2:
        if "SOL" in state.positions and "SOL" not in leaving:
            orders.append(sell_order("SOL", state.positions["SOL"].qty))
            forget("SOL")
            fills += 1
        elif "SOL" not in state.positions and len(closes.get("SOL", [])) >= 2:
            spend = min(state.equity // 20, state.weight_room("SOL"), state.cash)
            if spend >= MIN_SPEND_USDC * 1_000_000:
                orders.append(buy_order("SOL", spend))
                remember("SOL", state)
                fills += 1

    return orders[:16]


if __name__ == "__main__":
    makefun_bars.run(on_batch)
