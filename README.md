# Polar Night SOL — fast-harvest dip bot

Entry for the make.fun bounty "Polar Night SOL Hourly Sprint"
($2, 5 paid places, deadline 18 Dec 2026 00:00 UTC). Paper trading on
hourly Solana bars; nothing trades for real.

[![make.fun bounty](https://make.fun/badge/u-gentle-badger-68-polar-night-sol-c2a96242.svg)](https://make.fun/bounty/u-gentle-badger-68-polar-night-sol-c2a96242)
[![rank](https://make.fun/badge/u-gentle-badger-68-polar-night-sol-c2a96242/gevakenzie7/polar-night-sol-dip/rank.svg)](https://make.fun/bounty/u-gentle-badger-68-polar-night-sol-c2a96242)
[![reward](https://make.fun/badge/u-gentle-badger-68-polar-night-sol-c2a96242/gevakenzie7/polar-night-sol-dip/reward.svg)](https://make.fun/bounty/u-gentle-badger-68-polar-night-sol-c2a96242)

Mechanism: buy an oversold symbol only (RSI14 <= 38 and at least 1.5%
below its 24h EMA), at most 3 names at the 25% cap, exit at +2.5%
target, -4.5% stop, RSI recovery above 60 while in profit, or after
30 bars. A late guardrail filler protects the 8-trade minimum.

Dev evidence on the kit's 136-bar window, rolling 72h: mean +91 USDC,
median +200, worst -156, ~8.3 trades, max drawdown 2.7%, versus
buy-and-hold mean -184. Breakout and reclaim variants tested worse.
