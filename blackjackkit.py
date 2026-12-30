"""BlackjackKit — 21 点核心规则与基本策略工具（零依赖，娱乐/学习用途）。

提供牌靴与发牌、软硬 A 点数计算、基本策略表建议、单局结算、
蒙特卡洛期望模拟与 Hi-Lo 记牌计数。不涉及任何真实博彩。
"""
from __future__ import annotations

import argparse
import random
from dataclasses import dataclass

__version__ = "0.1.0"
__all__ = [
    "Card", "parse_card", "parse_hand", "hand_value", "is_blackjack",
    "is_bust", "is_pair", "Shoe", "basic_strategy", "dealer_play",
    "settle", "simulate", "hilo_value", "running_count", "true_count",
    "RANKS", "SUITS",
]

RANKS = ("A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K")
SUITS = ("S", "H", "D", "C")  # 黑桃 红桃 方块 梅花
_RANK_VALUE = {r: (11 if r == "A" else 10 if r in "JQK" else int(r)) for r in RANKS}
_SUIT_SYMBOL = {"S": "♠", "H": "♥", "D": "♦", "C": "♣"}


@dataclass(frozen=True)
class Card:
    rank: str
    suit: str = "S"

    def __post_init__(self):
        if self.rank not in RANKS:
            raise ValueError(f"invalid rank: {self.rank!r}")
        if self.suit not in SUITS:
            raise ValueError(f"invalid suit: {self.suit!r}")

    @property
    def value(self) -> int:
        """牌面点数（A 按 11，J/Q/K 按 10）。"""
        return _RANK_VALUE[self.rank]

    @property
    def is_ace(self) -> bool:
        return self.rank == "A"

    def __str__(self) -> str:
        return f"{self.rank}{_SUIT_SYMBOL[self.suit]}"


def parse_card(text: str) -> Card:
    """解析 'AS'、'10H'、'kd'、'A'（无花色默认黑桃）等写法。"""
    t = text.strip().upper()
    if not t:
        raise ValueError("empty card text")
    if t[-1] in SUITS and len(t) >= 2 and t[:-1] in RANKS:
        return Card(t[:-1], t[-1])
    if t in RANKS:
        return Card(t)
    raise ValueError(f"cannot parse card: {text!r}")


def parse_hand(text: str) -> list[Card]:
    """解析 'A S,10H' 或 'A,10' 这类逗号/空格分隔的手牌。"""
    parts = [p for p in text.replace(",", " ").split() if p]
    if not parts:
        raise ValueError("empty hand")
    return [parse_card(p) for p in parts]


def hand_value(cards) -> tuple[int, bool]:
    """返回 (总点数, 是否软牌)。软牌指含按 11 计且不爆的 A。"""
    cards = list(cards)
    total = sum(c.value for c in cards)
    aces = sum(1 for c in cards if c.is_ace)
    soft_aces = aces
    while total > 21 and soft_aces:
        total -= 10
        soft_aces -= 1
    return total, soft_aces > 0


def is_blackjack(cards) -> bool:
    cards = list(cards)
    return len(cards) == 2 and hand_value(cards)[0] == 21


def is_bust(cards) -> bool:
    return hand_value(cards)[0] > 21


def is_pair(cards) -> bool:
    """两张牌点数相同可分牌（10/J/Q/K 互为一对）。"""
    cards = list(cards)
    return len(cards) == 2 and cards[0].value == cards[1].value


class Shoe:
    """多副牌牌靴：洗牌、发牌、切牌渗透率、烧牌。"""

    def __init__(self, decks: int = 6, seed=None, penetration: float = 0.75):
        if decks < 1:
            raise ValueError("decks must be >= 1")
        if not 0 < penetration <= 1:
            raise ValueError("penetration must be in (0, 1]")
        self.decks = decks
        self.penetration = penetration
        self._rng = random.Random(seed)
        self._cards: list[Card] = []
        self.dealt = 0
        self.shuffle()

    def shuffle(self) -> None:
        self._cards = [Card(r, s) for _ in range(self.decks)
                       for s in SUITS for r in RANKS]
        self._rng.shuffle(self._cards)
        self.dealt = 0

    @property
    def total(self) -> int:
        return self.decks * 52

    @property
    def remaining(self) -> int:
        return len(self._cards)

    @property
    def needs_shuffle(self) -> bool:
        """已发比例达到切牌渗透率时建议洗牌。"""
        return self.dealt >= self.total * self.penetration

    def deal(self) -> Card:
        if not self._cards:
            raise IndexError("shoe is empty; shuffle first")
        self.dealt += 1
        return self._cards.pop()

    def burn(self, n: int = 1) -> list[Card]:
        """烧掉 n 张牌（不进入牌局），返回被烧的牌。"""
        return [self.deal() for _ in range(n)]


# ---------------------------------------------------------------- 基本策略
# 动作码：H 要牌 / S 停牌 / D 加倍（不可加倍则要牌，软 18+ 则停牌）/
#         P 分牌 / R 投降（不可投降则要牌）
def _hard_action(total: int, up: int) -> str:
    if total <= 8:
        return "H"
    if total == 9:
        return "D" if 3 <= up <= 6 else "H"
    if total == 10:
        return "D" if up <= 9 else "H"
    if total == 11:
        return "D"
    if total == 12:
        return "S" if 4 <= up <= 6 else "H"
    if 13 <= total <= 16:
        return "S" if up <= 6 else "H"
    return "S"


def _soft_action(total: int, up: int) -> str:
    if total <= 14:            # A2 / A3
        return "D" if 5 <= up <= 6 else "H"
    if total <= 16:            # A4 / A5
        return "D" if 4 <= up <= 6 else "H"
    if total == 17:            # A6
        return "D" if 3 <= up <= 6 else "H"
    if total == 18:            # A7
        if 3 <= up <= 6:
            return "D"
        return "S" if up in (2, 7, 8) else "H"
    return "S"                 # A8 及以上


def _pair_action(rank_value: int, up: int) -> str | None:
    """返回 'P' 表示分牌；None 表示按普通硬/软牌处理。"""
    v = rank_value
    if v == 11 or v == 8:      # A,A 与 8,8 永远分
        return "P"
    if v == 10 or v == 5:      # 10,10 与 5,5 永不分
        return None
    if v == 4:
        return "P" if up in (5, 6) else None
    if v in (2, 3):
        return "P" if up <= 7 else None
    if v == 6:
        return "P" if up <= 6 else None
    if v == 7:
        return "P" if up <= 7 else None
    if v == 9:
        return "P" if up in (2, 3, 4, 5, 6, 8, 9) else None
    return None


def basic_strategy(player, dealer_up: Card, *, can_double: bool = True,
                   can_split: bool = True, can_surrender: bool = False) -> str:
    """按基本策略表（庄家停软 17、允许分牌后加倍）返回动作码。

    返回 'hit' / 'stand' / 'double' / 'split' / 'surrender'。
    不可执行的动作会自动降级（加倍→要牌/停牌，分牌→按点数打，
    投降→要牌）。
    """
    player = list(player)
    if is_bust(player):
        raise ValueError("player hand is bust")
    up = dealer_up.value
    total, soft = hand_value(player)

    if can_surrender and len(player) == 2 and not soft and not is_pair(player):
        if total == 16 and up >= 9:
            return "surrender"
        if total == 15 and up == 10:
            return "surrender"

    if can_split and is_pair(player):
        if _pair_action(player[0].value, up) == "P":
            return "split"

    action = _soft_action(total, up) if soft else _hard_action(total, up)
    if action == "D":
        if can_double and len(player) == 2:
            return "double"
        # 软 18/19 不可加倍时停牌，其余要牌
        return "stand" if soft and total >= 18 else "hit"
    return {"H": "hit", "S": "stand"}[action]


# ---------------------------------------------------------------- 庄家与结算
def dealer_play(hand, shoe: Shoe, *, stand_soft_17: bool = True) -> list[Card]:
    """庄家按规则补牌：小于 17 要牌；软 17 依规则停/要。返回完整手牌。"""
    hand = list(hand)
    while True:
        total, soft = hand_value(hand)
        if total < 17 or (total == 17 and soft and not stand_soft_17):
            hand.append(shoe.deal())
        else:
            return hand


def settle(player, dealer, bet: float = 1.0,
           blackjack_payout: float = 1.5) -> tuple[str, float]:
    """结算一手牌，返回 (结果, 净收益)。结果为
    blackjack/win/push/lose/bust；收益以 bet 为单位倍数计。"""
    if bet <= 0:
        raise ValueError("bet must be positive")
    p_bj, d_bj = is_blackjack(player), is_blackjack(dealer)
    if p_bj and d_bj:
        return "push", 0.0
    if p_bj:
        return "blackjack", bet * blackjack_payout
    if d_bj:
        return "lose", -bet
    if is_bust(player):
        return "bust", -bet
    if is_bust(dealer):
        return "win", bet
    p, d = hand_value(player)[0], hand_value(dealer)[0]
    if p > d:
        return "win", bet
    if p < d:
        return "lose", -bet
    return "push", 0.0


# ---------------------------------------------------------------- 记牌
def hilo_value(card: Card) -> int:
    """Hi-Lo 记牌值：2–6 为 +1，7–9 为 0，10/J/Q/K/A 为 -1。"""
    if card.value <= 6:
        return 1
    if card.value >= 10:
        return -1
    return 0


def running_count(cards) -> int:
    return sum(hilo_value(c) for c in cards)


def true_count(running: int, decks_remaining: float) -> float:
    if decks_remaining <= 0:
        raise ValueError("decks_remaining must be positive")
    return running / decks_remaining


# ---------------------------------------------------------------- 模拟
def _play_player_hand(hand, up, shoe, hands, depth=0):
    """按基本策略打完一手（可分牌/加倍），结果 (手牌, 注额倍数) 入 hands。"""
    while True:
        action = basic_strategy(hand, up, can_split=depth < 3)
        if action == "split":
            a, b = hand
            for first in (a, b):
                new = [first, shoe.deal()]
                if first.is_ace:      # 分 A 每手只发一张后停牌
                    hands.append((new, 1.0))
                else:
                    _play_player_hand(new, up, shoe, hands, depth + 1)
            return
        if action == "double":
            hand = hand + [shoe.deal()]
            hands.append((hand, 2.0))
            return
        if action == "hit":
            hand = hand + [shoe.deal()]
            if is_bust(hand):
                hands.append((hand, 1.0))
                return
            continue
        hands.append((hand, 1.0))     # stand
        return


def simulate(rounds: int = 10000, *, decks: int = 6, seed=None,
             stand_soft_17: bool = True) -> dict:
    """蒙特卡洛模拟基本策略玩家：返回胜/负/平/黑杰克计数与每局期望收益
    （以 1 单位底注计，含分牌/加倍的额外注额）。"""
    if rounds < 1:
        raise ValueError("rounds must be >= 1")
    shoe = Shoe(decks=decks, seed=seed)
    stats = {"rounds": rounds, "wins": 0, "losses": 0, "pushes": 0,
             "blackjacks": 0, "net_units": 0.0, "wagered_units": 0.0}
    for _ in range(rounds):
        if shoe.needs_shuffle or shoe.remaining < 20:
            shoe.shuffle()
        player = [shoe.deal(), shoe.deal()]
        dealer = [shoe.deal(), shoe.deal()]
        up = dealer[0]
        if is_blackjack(player) or is_blackjack(dealer):
            outcome, profit = settle(player, dealer)
            stats["wagered_units"] += 1.0
            stats["net_units"] += profit
            if outcome == "blackjack":
                stats["blackjacks"] += 1
                stats["wins"] += 1
            elif outcome == "push":
                stats["pushes"] += 1
            else:
                stats["losses"] += 1
            continue
        hands: list = []
        _play_player_hand(player, up, shoe, hands)
        if any(not is_bust(h) for h, _ in hands):
            dealer = dealer_play(dealer, shoe, stand_soft_17=stand_soft_17)
        for hand, mult in hands:
            outcome, profit = settle(hand, dealer, bet=mult)
            # 分牌后的 21 点不是黑杰克（settle 只认两张牌，此处手牌
            # 若恰为两张 21 仅可能来自分 A，按普通 21 结算）
            if outcome == "blackjack":
                outcome, profit = ("win", mult) if not is_blackjack(dealer) \
                    else ("push", 0.0)
            stats["wagered_units"] += mult
            stats["net_units"] += profit
            if outcome in ("win", "blackjack"):
                stats["wins"] += 1
            elif outcome == "push":
                stats["pushes"] += 1
            else:
                stats["losses"] += 1
    stats["ev_per_round"] = stats["net_units"] / rounds
    stats["house_edge"] = -stats["net_units"] / stats["wagered_units"]
    return stats


# ---------------------------------------------------------------- CLI
_ACTION_ZH = {"hit": "要牌", "stand": "停牌", "double": "加倍",
              "split": "分牌", "surrender": "投降"}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="blackjackkit",
        description="21 点规则与基本策略工具（娱乐/学习用途）")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("value", help="计算手牌点数，如 value A,6")
    p.add_argument("hand")

    p = sub.add_parser("advice", help="基本策略建议，如 advice 8,8 --up 10")
    p.add_argument("hand")
    p.add_argument("--up", required=True, help="庄家明牌")
    p.add_argument("--surrender", action="store_true", help="允许投降")

    p = sub.add_parser("simulate", help="模拟基本策略期望")
    p.add_argument("--rounds", type=int, default=10000)
    p.add_argument("--decks", type=int, default=6)
    p.add_argument("--seed", type=int, default=None)

    p = sub.add_parser("count", help="Hi-Lo 记牌，如 count 2,5,K,A --decks-left 4")
    p.add_argument("cards")
    p.add_argument("--decks-left", type=float, default=None)

    args = parser.parse_args(argv)
    if args.cmd == "value":
        hand = parse_hand(args.hand)
        total, soft = hand_value(hand)
        tags = [t for t, on in (("黑杰克", is_blackjack(hand)),
                                ("爆牌", is_bust(hand)),
                                ("软牌", soft and not is_bust(hand)),
                                ("对子", is_pair(hand))) if on]
        print(f"{' '.join(map(str, hand))} = {total}"
              + (f"（{'、'.join(tags)}）" if tags else ""))
    elif args.cmd == "advice":
        hand, up = parse_hand(args.hand), parse_card(args.up)
        action = basic_strategy(hand, up, can_surrender=args.surrender)
        print(f"玩家 {' '.join(map(str, hand))}（{hand_value(hand)[0]} 点）"
              f" vs 庄家明牌 {up}：{_ACTION_ZH[action]}（{action}）")
    elif args.cmd == "simulate":
        s = simulate(args.rounds, decks=args.decks, seed=args.seed)
        print(f"局数 {s['rounds']}（{args.decks} 副牌，基本策略）")
        print(f"胜 {s['wins']} / 负 {s['losses']} / 平 {s['pushes']}"
              f" / 黑杰克 {s['blackjacks']}")
        print(f"净收益 {s['net_units']:.1f} 单位，每局期望 "
              f"{s['ev_per_round']:+.4f} 单位，庄家优势约 "
              f"{s['house_edge'] * 100:.2f}%（按总注额计）")
    elif args.cmd == "count":
        cards = parse_hand(args.cards)
        rc = running_count(cards)
        print(f"流水计数（running count）= {rc:+d}")
        if args.decks_left:
            print(f"真计数（true count）= {true_count(rc, args.decks_left):+.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
