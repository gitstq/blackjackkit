import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from blackjackkit import (  # noqa: E402
    Card, Shoe, basic_strategy, dealer_play, hand_value, hilo_value,
    is_blackjack, is_bust, is_pair, main, parse_card, parse_hand,
    running_count, settle, simulate, true_count,
)


def h(text):
    return parse_hand(text)


class TestCardsAndValue(unittest.TestCase):
    def test_parse_card_with_suit(self):
        c = parse_card("10H")
        self.assertEqual((c.rank, c.suit, c.value), ("10", "H", 10))

    def test_parse_card_lowercase_no_suit(self):
        self.assertEqual(parse_card("k"), Card("K", "S"))

    def test_parse_card_invalid(self):
        with self.assertRaises(ValueError):
            parse_card("1X")
        with self.assertRaises(ValueError):
            Card("Z")

    def test_face_cards_ten(self):
        self.assertEqual(hand_value(h("J,Q")), (20, False))

    def test_soft_ace(self):
        self.assertEqual(hand_value(h("A,6")), (17, True))

    def test_ace_demoted_to_avoid_bust(self):
        self.assertEqual(hand_value(h("A,6,9")), (16, False))

    def test_two_aces(self):
        self.assertEqual(hand_value(h("A,A")), (12, True))

    def test_hard_21_three_cards_not_blackjack(self):
        self.assertEqual(hand_value(h("7,7,7"))[0], 21)
        self.assertFalse(is_blackjack(h("7,7,7")))

    def test_blackjack(self):
        self.assertTrue(is_blackjack(h("A,K")))
        self.assertFalse(is_blackjack(h("A,9")))

    def test_bust(self):
        self.assertTrue(is_bust(h("10,9,5")))
        self.assertFalse(is_bust(h("A,9,5")))  # A 降为 1 -> 15

    def test_pair_ten_value_cards(self):
        self.assertTrue(is_pair(h("10,J")))
        self.assertFalse(is_pair(h("10,9")))
        self.assertFalse(is_pair(h("8,8,8")))


class TestShoe(unittest.TestCase):
    def test_single_deck_52_unique(self):
        shoe = Shoe(decks=1, seed=1)
        cards = [shoe.deal() for _ in range(52)]
        self.assertEqual(len({(c.rank, c.suit) for c in cards}), 52)
        self.assertEqual(shoe.remaining, 0)

    def test_empty_shoe_raises(self):
        shoe = Shoe(decks=1, seed=1)
        for _ in range(52):
            shoe.deal()
        with self.assertRaises(IndexError):
            shoe.deal()

    def test_seeded_shuffle_reproducible(self):
        a = [str(Shoe(decks=2, seed=42).deal()) for _ in range(1)]
        b = [str(Shoe(decks=2, seed=42).deal()) for _ in range(1)]
        self.assertEqual(a, b)

    def test_penetration_flag(self):
        shoe = Shoe(decks=1, seed=3, penetration=0.5)
        self.assertFalse(shoe.needs_shuffle)
        for _ in range(26):
            shoe.deal()
        self.assertTrue(shoe.needs_shuffle)

    def test_burn(self):
        shoe = Shoe(decks=1, seed=3)
        burned = shoe.burn(2)
        self.assertEqual(len(burned), 2)
        self.assertEqual(shoe.remaining, 50)

    def test_invalid_decks(self):
        with self.assertRaises(ValueError):
            Shoe(decks=0)


class TestBasicStrategy(unittest.TestCase):
    def advice(self, hand, up, **kw):
        return basic_strategy(h(hand), parse_card(up), **kw)

    def test_hard_stand_17(self):
        self.assertEqual(self.advice("10,7", "A"), "stand")

    def test_hard_16_vs_7_hit_vs_6_stand(self):
        self.assertEqual(self.advice("10,6", "7"), "hit")
        self.assertEqual(self.advice("10,6", "6"), "stand")

    def test_hard_12_vs_4_stand_vs_2_hit(self):
        self.assertEqual(self.advice("10,2", "4"), "stand")
        self.assertEqual(self.advice("10,2", "2"), "hit")

    def test_double_11_always(self):
        self.assertEqual(self.advice("6,5", "A"), "double")

    def test_double_10_vs_9_not_vs_10(self):
        self.assertEqual(self.advice("6,4", "9"), "double")
        self.assertEqual(self.advice("6,4", "10"), "hit")

    def test_double_unavailable_falls_back_hit(self):
        self.assertEqual(self.advice("6,5", "6", can_double=False), "hit")

    def test_soft_18(self):
        self.assertEqual(self.advice("A,7", "6"), "double")
        self.assertEqual(self.advice("A,7", "8"), "stand")
        self.assertEqual(self.advice("A,7", "9"), "hit")

    def test_soft_18_no_double_stands(self):
        self.assertEqual(self.advice("A,7", "6", can_double=False), "stand")

    def test_soft_19_stands(self):
        self.assertEqual(self.advice("A,8", "6"), "stand")

    def test_split_aces_and_eights(self):
        self.assertEqual(self.advice("A,A", "10"), "split")
        self.assertEqual(self.advice("8,8", "A"), "split")

    def test_never_split_tens_and_fives(self):
        self.assertEqual(self.advice("10,10", "6"), "stand")
        self.assertEqual(self.advice("5,5", "6"), "double")  # 按硬 10 加倍

    def test_split_nines_except_7_10_a(self):
        self.assertEqual(self.advice("9,9", "8"), "split")
        self.assertEqual(self.advice("9,9", "7"), "stand")

    def test_split_fours_only_vs_5_6(self):
        self.assertEqual(self.advice("4,4", "5"), "split")
        self.assertEqual(self.advice("4,4", "4"), "hit")

    def test_surrender_16_vs_10(self):
        self.assertEqual(self.advice("10,6", "10", can_surrender=True),
                         "surrender")
        self.assertEqual(self.advice("10,6", "10"), "hit")

    def test_bust_hand_raises(self):
        with self.assertRaises(ValueError):
            self.advice("10,9,5", "6")


class TestDealerAndSettle(unittest.TestCase):
    def test_dealer_stands_on_17(self):
        shoe = Shoe(decks=1, seed=5)
        final = dealer_play(h("10,7"), shoe)
        self.assertEqual(len(final), 2)

    def test_dealer_hits_16(self):
        shoe = Shoe(decks=6, seed=5)
        final = dealer_play(h("10,6"), shoe)
        self.assertGreaterEqual(hand_value(final)[0], 17)

    def test_dealer_soft_17_rule(self):
        # 构造牌靴：下一张固定为 4（软 17 要牌后变 21）
        shoe = Shoe(decks=1, seed=5)
        shoe._cards.append(Card("4"))
        self.assertEqual(len(dealer_play(h("A,6"), shoe,
                                         stand_soft_17=True)), 2)
        shoe2 = Shoe(decks=1, seed=5)
        shoe2._cards.append(Card("4"))
        final = dealer_play(h("A,6"), shoe2, stand_soft_17=False)
        self.assertEqual(hand_value(final)[0], 21)

    def test_settle_blackjack_pays_3_to_2(self):
        self.assertEqual(settle(h("A,K"), h("10,9")), ("blackjack", 1.5))

    def test_settle_both_blackjack_push(self):
        self.assertEqual(settle(h("A,K"), h("A,Q")), ("push", 0.0))

    def test_settle_dealer_bust_win(self):
        self.assertEqual(settle(h("10,8"), h("10,6,9"), bet=2), ("win", 2))

    def test_settle_player_bust_lose_even_if_dealer_bust(self):
        outcome, profit = settle(h("10,9,5"), h("10,6,9"))
        self.assertEqual((outcome, profit), ("bust", -1.0))

    def test_settle_push_and_lose(self):
        self.assertEqual(settle(h("10,9"), h("9,10")), ("push", 0.0))
        self.assertEqual(settle(h("10,8"), h("10,9")), ("lose", -1.0))

    def test_settle_invalid_bet(self):
        with self.assertRaises(ValueError):
            settle(h("10,8"), h("10,9"), bet=0)


class TestCountingAndSimulate(unittest.TestCase):
    def test_hilo_values(self):
        self.assertEqual(hilo_value(parse_card("2")), 1)
        self.assertEqual(hilo_value(parse_card("7")), 0)
        self.assertEqual(hilo_value(parse_card("K")), -1)
        self.assertEqual(hilo_value(parse_card("A")), -1)

    def test_running_and_true_count(self):
        self.assertEqual(running_count(h("2,5,K,A,7")), 0)
        self.assertEqual(true_count(6, 3.0), 2.0)
        with self.assertRaises(ValueError):
            true_count(1, 0)

    def test_simulate_counts_and_ev_sane(self):
        s = simulate(20000, decks=6, seed=7)
        self.assertEqual(s["rounds"], 20000)
        # 分牌会使手数 >= 局数
        self.assertGreaterEqual(s["wins"] + s["losses"] + s["pushes"], 20000)
        self.assertGreater(s["blackjacks"], 0)
        # 基本策略每局期望应为小幅负值
        self.assertGreater(s["ev_per_round"], -0.05)
        self.assertLess(s["ev_per_round"], 0.02)

    def test_simulate_reproducible_with_seed(self):
        self.assertEqual(simulate(500, seed=9)["net_units"],
                         simulate(500, seed=9)["net_units"])

    def test_simulate_invalid_rounds(self):
        with self.assertRaises(ValueError):
            simulate(0)


class TestCli(unittest.TestCase):
    def test_cli_value_and_advice_and_count(self):
        self.assertEqual(main(["value", "A,6"]), 0)
        self.assertEqual(main(["advice", "8,8", "--up", "10"]), 0)
        self.assertEqual(main(["count", "2,5,K", "--decks-left", "4"]), 0)

    def test_cli_simulate(self):
        self.assertEqual(main(["simulate", "--rounds", "200",
                               "--seed", "1"]), 0)


if __name__ == "__main__":
    unittest.main()
