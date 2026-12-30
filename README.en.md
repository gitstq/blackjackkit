# BlackjackKit

Core blackjack rules and basic-strategy toolkit: multi-deck shoe and dealing, soft/hard ace hand valuation, basic-strategy chart advice, hand settlement, Monte Carlo expected-value simulation, and Hi-Lo card counting. Zero dependencies — Python 3 standard library only.

> For entertainment and learning probability/strategy only. This project involves no real-money gambling and is not betting advice.

## Install

Nothing to install; clone and run (Python ≥ 3.10):

```bash
git clone <repo-url> blackjackkit
cd blackjackkit
python3 blackjackkit.py --help
```

Or copy `blackjackkit.py` into your project and `import blackjackkit`.

## CLI

```bash
# Hand value (soft / blackjack / pair are annotated)
python3 blackjackkit.py value A,6
# A♠ 6♠ = 17（软牌）

# Basic-strategy advice (dealer stands on soft 17, double after split)
python3 blackjackkit.py advice 8,8 --up 10
python3 blackjackkit.py advice 10,6 --up 10 --surrender   # allow surrender

# Simulate a basic-strategy player (6 decks)
python3 blackjackkit.py simulate --rounds 50000 --seed 42
# wins 22278 / losses 24550 / pushes 4541 / blackjacks 2293
# net -202.5 units, EV -0.0040 units/round, house edge ≈ 0.36%

# Hi-Lo count
python3 blackjackkit.py count 2,5,K,A --decks-left 4
```

Card notation: `A`, `10`, `K`, optionally with a suit suffix `S/H/D/C` (e.g. `10H`, `AS`); hands are comma- or space-separated.

## Python API

```python
from blackjackkit import (
    Shoe, parse_hand, parse_card, hand_value, basic_strategy,
    dealer_play, settle, simulate, running_count, true_count,
)

hand_value(parse_hand("A,6"))            # (17, True) soft 17
hand_value(parse_hand("A,6,9"))          # (16, False) ace demoted to 1
basic_strategy(parse_hand("8,8"), parse_card("10"))   # 'split'
basic_strategy(parse_hand("A,7"), parse_card("9"))    # 'hit'

shoe = Shoe(decks=6, seed=42)            # 6-deck shoe, reproducible shuffle
shoe.burn(1)                             # burn one card
player = [shoe.deal(), shoe.deal()]
dealer = [shoe.deal(), shoe.deal()]
dealer = dealer_play(dealer, shoe)       # dealer draws by rule (stands soft 17)
settle(player, dealer, bet=10)           # ('win', 10); blackjack pays 3:2

simulate(50000, decks=6, seed=42)        # dict: wins/losses/pushes/blackjacks,
                                         # ev_per_round, house_edge
true_count(running_count(parse_hand("2,5,6")), decks_remaining=4.0)
```

Key functions:

| Function | Description |
|---|---|
| `parse_card` / `parse_hand` | Parse card text into `Card` objects |
| `hand_value(cards)` | Returns `(total, is_soft)` |
| `is_blackjack` / `is_bust` / `is_pair` | Blackjack / bust / splittable-pair checks |
| `Shoe(decks, seed, penetration)` | Shoe with `deal()`, `burn()`, `needs_shuffle`, `remaining` |
| `basic_strategy(player, up, can_double=, can_split=, can_surrender=)` | `hit/stand/double/split/surrender`, auto-downgraded when unavailable |
| `dealer_play(hand, shoe, stand_soft_17=True)` | Dealer drawing rules |
| `settle(player, dealer, bet=1, blackjack_payout=1.5)` | Returns `(outcome, net_profit)` |
| `simulate(rounds, decks=6, seed=)` | Basic-strategy Monte Carlo (splits/doubles included; split aces get one card) |
| `hilo_value` / `running_count` / `true_count` | Hi-Lo counting |

## Rules encoded

- Basic-strategy chart for dealer-stands-soft-17, double-after-split, blackjack pays 3:2; hard, soft, and pair tables included (e.g. 5,5 doubles as hard 10; 9,9 stands vs 7/10/A).
- Optional surrender (`can_surrender=True`): hard 16 vs 9/10/A, hard 15 vs 10.
- Simulation splits up to 4 hands; split aces receive one card and a resulting 21 pays as a regular 21.

## Tests

```bash
python3 -m unittest discover -s tests -v   # 48 tests
```

## License

MIT
