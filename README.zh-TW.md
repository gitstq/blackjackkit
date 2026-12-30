# BlackjackKit

21 點（Blackjack）核心規則與基本策略工具：牌靴與發牌、軟硬 A 點數計算、基本策略表建議、單局結算、蒙地卡羅期望模擬與 Hi-Lo 記牌計數。零依賴，僅用 Python 3 標準函式庫。

> 本專案僅供娛樂與學習機率/策略之用，不涉及任何真實博彩，也不構成投注建議。

## 安裝

無需安裝，clone 後直接使用（Python ≥ 3.10）：

```bash
git clone <repo-url> blackjackkit
cd blackjackkit
python3 blackjackkit.py --help
```

也可把 `blackjackkit.py` 複製到你的專案裡 `import blackjackkit`。

## CLI 用法

```bash
# 計算手牌點數（軟牌/黑傑克/對子自動標註）
python3 blackjackkit.py value A,6
# A♠ 6♠ = 17（軟牌）

# 基本策略建議（莊家停軟 17、允許分牌後加倍）
python3 blackjackkit.py advice 8,8 --up 10
# 玩家 8♠ 8♠（16 點） vs 莊家明牌 10♠：分牌（split）
python3 blackjackkit.py advice 10,6 --up 10 --surrender   # 允許投降

# 模擬基本策略玩家的期望（6 副牌）
python3 blackjackkit.py simulate --rounds 50000 --seed 42
# 勝 22278 / 負 24550 / 平 4541 / 黑傑克 2293
# 淨收益 -202.5 單位，每局期望 -0.0040 單位，莊家優勢約 0.36%

# Hi-Lo 記牌
python3 blackjackkit.py count 2,5,K,A --decks-left 4
```

牌面寫法：`A`、`10`、`K`，可帶花色後綴 `S/H/D/C`（如 `10H`、`AS`），手牌用逗號或空格分隔。

## Python API

```python
from blackjackkit import (
    Shoe, parse_hand, parse_card, hand_value, basic_strategy,
    dealer_play, settle, simulate, running_count, true_count,
)

hand_value(parse_hand("A,6"))            # (17, True) 軟 17
hand_value(parse_hand("A,6,9"))          # (16, False) A 降為 1
basic_strategy(parse_hand("8,8"), parse_card("10"))   # 'split'
basic_strategy(parse_hand("A,7"), parse_card("9"))    # 'hit'

shoe = Shoe(decks=6, seed=42)            # 6 副牌靴，可重現洗牌
shoe.burn(1)                             # 燒一張
player = [shoe.deal(), shoe.deal()]
dealer = [shoe.deal(), shoe.deal()]
dealer = dealer_play(dealer, shoe)       # 莊家依規則補牌（預設停軟 17）
settle(player, dealer, bet=10)           # ('win', 10) / 黑傑克賠 3:2

simulate(50000, decks=6, seed=42)        # dict：勝負平、黑傑克、ev_per_round、house_edge
true_count(running_count(parse_hand("2,5,6")), decks_remaining=4.0)
```

主要函式：

| 函式 | 說明 |
|---|---|
| `parse_card` / `parse_hand` | 解析牌面文字為 `Card` |
| `hand_value(cards)` | 回傳 `(總點數, 是否軟牌)` |
| `is_blackjack` / `is_bust` / `is_pair` | 黑傑克 / 爆牌 / 可分對子判斷 |
| `Shoe(decks, seed, penetration)` | 牌靴：`deal()`、`burn()`、`needs_shuffle`、`remaining` |
| `basic_strategy(player, up, can_double=, can_split=, can_surrender=)` | 基本策略動作：`hit/stand/double/split/surrender`，不可執行時自動降級 |
| `dealer_play(hand, shoe, stand_soft_17=True)` | 莊家補牌規則 |
| `settle(player, dealer, bet=1, blackjack_payout=1.5)` | 結算，回傳 `(結果, 淨收益)` |
| `simulate(rounds, decks=6, seed=)` | 基本策略蒙地卡羅模擬（含分牌/加倍，分 A 只發一張） |
| `hilo_value` / `running_count` / `true_count` | Hi-Lo 記牌 |

## 規則說明

- 基本策略表依「莊家停軟 17、允許分牌後加倍、黑傑克賠 3:2」編製；硬牌、軟牌、對子三張表齊全，含 5,5 依硬 10 加倍、9,9 對 7/10/A 不分等細節。
- 投降為可選（`can_surrender=True`）：硬 16 對 9/10/A、硬 15 對 10 時投降。
- 模擬中分牌最多分到 4 手，分 A 每手只發一張且 21 點依普通 21 結算。

## 測試

```bash
python3 -m unittest discover -s tests -v   # 48 個測試
```

## 授權

MIT
