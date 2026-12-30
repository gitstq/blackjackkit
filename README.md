# BlackjackKit

21 点（Blackjack）核心规则与基本策略工具：牌靴与发牌、软硬 A 点数计算、基本策略表建议、单局结算、蒙特卡洛期望模拟与 Hi-Lo 记牌计数。零依赖，仅用 Python 3 标准库。

> 本项目仅供娱乐与学习概率/策略之用，不涉及任何真实博彩，也不构成投注建议。

## 安装

无需安装，克隆后直接使用（Python ≥ 3.10）：

```bash
git clone <repo-url> blackjackkit
cd blackjackkit
python3 blackjackkit.py --help
```

也可把 `blackjackkit.py` 拷到你的项目里 `import blackjackkit`。

## CLI 用法

```bash
# 计算手牌点数（软牌/黑杰克/对子自动标注）
python3 blackjackkit.py value A,6
# A♠ 6♠ = 17（软牌）

# 基本策略建议（庄家停软 17、允许分牌后加倍）
python3 blackjackkit.py advice 8,8 --up 10
# 玩家 8♠ 8♠（16 点） vs 庄家明牌 10♠：分牌（split）
python3 blackjackkit.py advice 10,6 --up 10 --surrender   # 允许投降

# 模拟基本策略玩家的期望（6 副牌）
python3 blackjackkit.py simulate --rounds 50000 --seed 42
# 胜 22278 / 负 24550 / 平 4541 / 黑杰克 2293
# 净收益 -202.5 单位，每局期望 -0.0040 单位，庄家优势约 0.36%

# Hi-Lo 记牌
python3 blackjackkit.py count 2,5,K,A --decks-left 4
```

牌面写法：`A`、`10`、`K`，可带花色后缀 `S/H/D/C`（如 `10H`、`AS`），手牌用逗号或空格分隔。

## Python API

```python
from blackjackkit import (
    Shoe, parse_hand, parse_card, hand_value, basic_strategy,
    dealer_play, settle, simulate, running_count, true_count,
)

hand_value(parse_hand("A,6"))            # (17, True) 软 17
hand_value(parse_hand("A,6,9"))          # (16, False) A 降为 1
basic_strategy(parse_hand("8,8"), parse_card("10"))   # 'split'
basic_strategy(parse_hand("A,7"), parse_card("9"))    # 'hit'

shoe = Shoe(decks=6, seed=42)            # 6 副牌靴，可复现洗牌
shoe.burn(1)                             # 烧一张
player = [shoe.deal(), shoe.deal()]
dealer = [shoe.deal(), shoe.deal()]
dealer = dealer_play(dealer, shoe)       # 庄家按规则补牌（默认停软 17）
settle(player, dealer, bet=10)           # ('win', 10) / 黑杰克赔 3:2

simulate(50000, decks=6, seed=42)        # dict：胜负平、黑杰克、ev_per_round、house_edge
true_count(running_count(parse_hand("2,5,6")), decks_remaining=4.0)
```

主要函数：

| 函数 | 说明 |
|---|---|
| `parse_card` / `parse_hand` | 解析牌面文本为 `Card` |
| `hand_value(cards)` | 返回 `(总点数, 是否软牌)` |
| `is_blackjack` / `is_bust` / `is_pair` | 黑杰克 / 爆牌 / 可分对子判断 |
| `Shoe(decks, seed, penetration)` | 牌靴：`deal()`、`burn()`、`needs_shuffle`、`remaining` |
| `basic_strategy(player, up, can_double=, can_split=, can_surrender=)` | 基本策略动作：`hit/stand/double/split/surrender`，不可执行时自动降级 |
| `dealer_play(hand, shoe, stand_soft_17=True)` | 庄家补牌规则 |
| `settle(player, dealer, bet=1, blackjack_payout=1.5)` | 结算，返回 `(结果, 净收益)` |
| `simulate(rounds, decks=6, seed=)` | 基本策略蒙特卡洛模拟（含分牌/加倍，分 A 只发一张） |
| `hilo_value` / `running_count` / `true_count` | Hi-Lo 记牌 |

## 规则说明

- 基本策略表按「庄家停软 17、允许分牌后加倍、黑杰克赔 3:2」编制；硬牌、软牌、对子三张表齐全，含 5,5 按硬 10 加倍、9,9 对 7/10/A 不分等细节。
- 投降为可选（`can_surrender=True`）：硬 16 对 9/10/A、硬 15 对 10 时投降。
- 模拟中分牌最多分到 4 手，分 A 每手只发一张且 21 点按普通 21 结算。

## 测试

```bash
python3 -m unittest discover -s tests -v   # 48 个测试
```

## 许可证

MIT
