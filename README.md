# Breadth Washout Ladder

A deterministic paper-trading bot for hourly Solana bars on make.fun.
Cash is the default: it buys only when at least two symbols are washed
out together (down 4.5% from a 24-bar high or 3.2% over 12 bars),
taking the deepest laggards sized by washout depth, and it joins a
strong tape with a smaller sleeve only when the whole basket is up
more than 4% over 24 bars. Exits bank a 3% bounce, cut a 6% loss,
trail winners, or leave after nine bars.

[![make.fun bounty](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-e74995a9.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-e74995a9)
[![rank](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-e74995a9/testheroku000012-hub/solana-washout-ladder-frey/rank.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-e74995a9)
[![reward](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-e74995a9/testheroku000012-hub/solana-washout-ladder-frey/reward.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-e74995a9)

Entry for the [Solana 1H Bar Paper Sprint on make.fun](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-e74995a9).
Paper money only; no real funds are traded.
