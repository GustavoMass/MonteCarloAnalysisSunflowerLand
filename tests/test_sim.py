import random
import unittest

from sflmc import farm as F
from sflmc import game as G
from sflmc import sim as S

PRICES = {"Corn": 0.02, "Wheat": 0.01, "Barley": 0.02, "Egg": 0.03, "Feather": 0.003,
          "Soybean": 0.002, "Lemon": 0.01, "Radish": 0.008, "Celestine": 0.14, "Truffle": 0.18}


class GameRules(unittest.TestCase):
    def test_levels(self):
        self.assertEqual(G.level_for_xp("Chicken", 0), 0)
        self.assertEqual(G.level_for_xp("Chicken", 59.9), 0)
        self.assertEqual(G.level_for_xp("Chicken", 60), 1)
        self.assertEqual(G.level_for_xp("Chicken", 99999), 15)

    def test_max_level_cycle(self):
        # chicken cycle at L15 is 2720 - 2400 = 320 XP
        self.assertEqual(G.xp_until_ready("Chicken", 2720), 320)
        self.assertEqual(G.xp_until_ready("Chicken", 2720 + 100), 220)
        self.assertTrue(G.completed_cycle("Chicken", 2720 + 300, 20))
        self.assertFalse(G.completed_cycle("Chicken", 2720 + 300, 19))

    def test_love_weights_cover_levels(self):
        self.assertEqual(len(G.LOVE_WEIGHTS), 16)
        for w in G.LOVE_WEIGHTS[1:]:
            self.assertEqual(sum(w), 10)


class Boosts(unittest.TestCase):
    farm = F.Farm({"Restless Animals": 2, "Clucky Grazing": 1, "Efficient Feeding": 1,
                   "Abundant Harvest": 1, "Double Bale": 1, "Featherweight": 1},
                  {"El Pollo Veloz", "Speed Chicken", "Fat Chicken", "Cluckulator", "Chicken Coop", "Bale"})

    def test_chicken_sleep(self):
        self.assertAlmostEqual(F.sleep_hours(self.farm, "Chicken"), (24 - 2) * 0.9 * 0.85)

    def test_diet_skill_buff_and_debuff(self):
        self.assertAlmostEqual(F.food_multiplier(self.farm, "Chicken"), 0.9 * 0.75 * 0.95 * 0.75)
        self.assertAlmostEqual(F.food_multiplier(self.farm, "Cow"), 0.95 * 1.5)

    def test_chonky(self):
        f = self.farm.with_skills({"Chonky Feed": 1}, ["Clucky Grazing"])
        self.assertEqual(F.feed_xp_multiplier(f), 2)
        self.assertAlmostEqual(F.food_multiplier(f, "Cow"), 0.95 * 1.5)

    def test_egg_yield(self):
        # 5 base + coop 1 + abundant 0.2 + bale 0.1*2
        self.assertAlmostEqual(F.yield_amount(self.farm, "Chicken", "Egg", 5), 6.4)
        # featherweight debuff on leather
        self.assertAlmostEqual(F.yield_amount(self.farm, "Cow", "Leather", 4), 3.9)


class Simulation(unittest.TestCase):
    def test_one_level_per_cycle_and_loves(self):
        farm = F.Farm({}, set())
        m = S.AnimalModel(farm, "Chicken", S.Economy(PRICES))
        ev = S.simulate(m, 20, random.Random(1))
        levels = [e[1] for e in ev]
        self.assertEqual(levels[:15], list(range(1, 16)))
        # perfect player always fits both loves into every sleep
        self.assertTrue(all(e[4] == 2 for e in ev[1:]))
        # 24h sleep, no boosts: one claim per day
        self.assertAlmostEqual(ev[5][0] - ev[4][0], 24.0)

    def test_ready_animal_can_still_be_petted(self):
        farm = F.Farm({"Heartwarming Instruments": 1}, set())
        m = S.AnimalModel(farm, "Chicken", S.Economy(PRICES))
        p = S.Pet(m, random.Random(3), xp=100.0)   # level 1, 20 XP short of level 2
        p.feed_and_claim(0.0)                     # feeds to 120 and sleeps
        p.xp, p.item = 230.0, "Music Box"         # 10 XP short of level 3
        p.pet(p.next_time())
        self.assertTrue(p.ready)
        p.item = "Music Box"
        p.pet(p.next_time())                      # second pet while already ready
        self.assertEqual(p.xp, 230 + 75 + 75)     # XP kept, carries past level 3

    def test_herd_sells_and_parks(self):
        from sflmc import herd as H
        m = S.AnimalModel(F.Farm({}, set()), "Cow", S.Economy(PRICES))
        sched = [(5, {"coins": 2, "tickets": 1})] * 3
        r = H.simulate_herd(m, random.Random(4), start_xp=[], weeks=3, schedule=sched, buffer=None,
                            level_pool=[3, 5], coin_points={"3": 500, "5": 900}, ticket_amount=7, gems=5,
                            stop_feeding_at=5, no_ticket_weeks={2})
        self.assertEqual(sum(r["weekly"]["sold"]), 9)
        self.assertEqual(sum(r["weekly"]["tickets"]), 14)      # week 3 has no ticket bounty
        self.assertTrue(all(lv <= 5 for lv in r["sold_levels"]))

    def test_lean_herd_size(self):
        from sflmc import herd as H
        m = S.AnimalModel(F.Farm({}, set()), "Sheep", S.Economy(PRICES))
        sched = [(10, {"coins": 2, "gems": 1, "tickets": 2})] * 2
        r = H.simulate_herd(m, random.Random(5), start_xp=[], weeks=2, schedule=sched, buffer=1,
                            level_pool=[3], coin_points={"3": 300}, ticket_amount=7, gems=5)
        self.assertEqual(r["weekly"]["herd"], [6, 6])

    def test_pig_trade_in(self):
        from sflmc import herd as H
        prices = dict(PRICES, **{"Pig Bristles": 2.0})
        m = S.AnimalModel(F.Farm({}, set()), "Pig", S.Economy(prices))
        r = H.simulate_herd(m, random.Random(6), start_xp=[], weeks=2, schedule=[(3, {})] * 2, sell=False,
                            level_pool=[5], coin_points={}, ticket_amount=0, gems=0, trade_in_at=9)
        self.assertGreater(sum(r["weekly"]["traded"]), 0)
        self.assertGreater(sum(r["weekly"]["bristles"]), 0)


    def test_sell_lowest_level_first(self):
        from sflmc import herd as H
        m = S.AnimalModel(F.Farm({}, set()), "Chicken", S.Economy(PRICES))
        old = [G.ANIMAL_LEVELS["Chicken"][13]] * 5 + [G.ANIMAL_LEVELS["Chicken"][3]] * 5
        kw = dict(start_xp=old, weeks=1, schedule=[(10, {"coins": 3})], level_pool=[3],
                  coin_points={"3": 300}, ticket_amount=0, gems=0)
        lo = H.simulate_herd(m, random.Random(8), sell_order="lowest", **kw)["sold_levels"]
        hi = H.simulate_herd(m, random.Random(8), sell_order="highest", **kw)["sold_levels"]
        self.assertTrue(lo and hi)
        self.assertLess(max(lo), 10)          # young ones go first
        self.assertGreaterEqual(min(hi), 13)  # old habit sells the old layers

    def test_level_one_has_profit(self):
        from sflmc import analysis as A
        m = S.AnimalModel(F.Farm({}, set()), "Chicken", S.Economy(PRICES))
        r = A.per_level(m, S.run_scenario(m, 20, 20, 3), 0.0)
        self.assertIsNotNone(r["levels"][0]["profit_day"])
        acc = [l["accumulated"]["p50"] for l in r["levels"][:5]]
        self.assertEqual(acc, sorted(acc))    # eggs pay for the feed, so it only grows


class FlowerPlan(unittest.TestCase):
    def test_season_gating_and_beds(self):
        from sflmc import flowerplan as FP
        H = 3600 * 1000
        start = 1_000 * H
        flowers = {"seeds": {"Sunpetal Seed": {"days": 1, "seasons": ["spring", "summer", "autumn", "winter"], "flowers": []},
                             "Clover Seed": {"days": 3, "seasons": ["autumn"], "flowers": []}},
                   "flowers": {"Blue Cosmos": {"seed": "Sunpetal Seed", "days": 1, "parents": [["Cauliflower", 5]]},
                               "Blue Clover": {"seed": "Clover Seed", "days": 3, "parents": [["Rhubarb", 25]]}}}
        farm = {"inventory": {"Sunpetal Seed": 5, "Clover Seed": 5, "Cauliflower": 50, "Rhubarb": 100},
                "flower_beds": [{"name": None}, {"name": None}], "season": "winter", "season_started": start}
        want = [{"flower": f, "count": 2, "by": start + 99 * H, "tier": 6} for f in ("Blue Cosmos", "Blue Clover")]
        r = FP.plan(farm, flowers, start + H, target_start_ms=start, target_days=3, tz_offset_h=0, awake=(6, 23),
                    must_have=want)
        self.assertTrue(all(s["flower"] != "Blue Clover" for s in r["schedule"]))   # clover is autumn-only
        self.assertEqual(r["schedule"][0]["flower"], "Blue Cosmos")
        for s in r["schedule"]:                                                     # never planted while asleep
            self.assertTrue(6 <= (s["plant"] // H) % 24 < 23)

    def test_parent_grown_first(self):
        from sflmc import flowerplan as FP
        H = 3600 * 1000
        start = 1_000 * H
        all4 = ["spring", "summer", "autumn", "winter"]
        flowers = {"seeds": {"Sunpetal Seed": {"days": 1, "seasons": all4, "flowers": []},
                             "Bloom Seed": {"days": 2, "seasons": all4, "flowers": []}},
                   "flowers": {"Red Cosmos": {"seed": "Sunpetal Seed", "days": 3, "parents": [["Yellow Daffodil", 1]]},
                               "Yellow Daffodil": {"seed": "Bloom Seed", "days": 2, "parents": [["Radish", 5]]}}}
        farm = {"inventory": {"Sunpetal Seed": 5, "Bloom Seed": 5, "Radish": 50},
                "flower_beds": [{"name": None}], "season": "winter", "season_started": start}
        r = FP.plan(farm, flowers, start, target_start_ms=start, target_days=5, tz_offset_h=0, awake=(0, 24),
                    must_have=[{"flower": "Red Cosmos", "count": 1, "by": start + 999 * H, "tier": 6}])
        names = [s["flower"] for s in r["schedule"]]
        self.assertEqual(names[0], "Yellow Daffodil")                  # parent grown first
        self.assertIn("parent for Red Cosmos", r["schedule"][0]["why"])
        self.assertIn("Red Cosmos", names)                              # target grown later from a second parent
        self.assertLess(names.index("Yellow Daffodil"), names.index("Red Cosmos"))

    def test_parent_already_growing_is_not_planted_again(self):
        from sflmc import flowerplan as FP
        H = 3600 * 1000
        start = 1_000 * H
        all4 = ["spring", "summer", "autumn", "winter"]
        flowers = {"seeds": {"Sunpetal Seed": {"days": 1, "seasons": all4, "flowers": []},
                             "Bloom Seed": {"days": 2, "seasons": all4, "flowers": []}},
                   "flowers": {"Red Cosmos": {"seed": "Sunpetal Seed", "days": 1, "parents": [["Yellow Daffodil", 1]]},
                               "Yellow Daffodil": {"seed": "Bloom Seed", "days": 2, "parents": [["Radish", 5]]}}}
        farm = {"inventory": {"Radish": 50},
                "flower_beds": [{"name": None}, {"name": "Yellow Daffodil", "planted_at": start - 30 * H}],
                "season": "winter", "season_started": start}
        r = FP.plan(farm, flowers, start, target_start_ms=start, target_days=5, tz_offset_h=0, awake=(0, 24),
                    must_have=[{"flower": "Red Cosmos", "count": 1, "by": start + 999 * H, "tier": 1}])
        names = [s["flower"] for s in r["schedule"]]
        self.assertEqual(names, ["Red Cosmos"])                       # waits for the growing Yellow Daffodil

    def test_must_have_first(self):
        from sflmc import flowerplan as FP
        H = 3600 * 1000
        start = 1_000 * H
        all4 = ["spring", "summer", "autumn", "winter"]
        flowers = {"seeds": {"Sunpetal Seed": {"days": 1, "seasons": all4, "flowers": []},
                             "Bloom Seed": {"days": 2, "seasons": all4, "flowers": []}},
                   "flowers": {"Red Daffodil": {"seed": "Bloom Seed", "days": 2, "parents": [["Yellow Pansy", 1]]},
                               "Yellow Pansy": {"seed": "Sunpetal Seed", "days": 1, "parents": [["Sunflower", 50]]},
                               "Blue Cosmos": {"seed": "Sunpetal Seed", "days": 1, "parents": [["Cauliflower", 5]]}}}
        farm = {"inventory": {"Sunpetal Seed": 5, "Bloom Seed": 5, "Sunflower": 500, "Cauliflower": 50, "Yellow Pansy": 2},
                "flower_beds": [{"name": None}], "season": "winter", "season_started": start}
        r = FP.plan(farm, flowers, start, target_start_ms=start, target_days=4, tz_offset_h=0, awake=(0, 24),
                    must_have=[{"flower": "Red Daffodil", "count": 1, "by": start + 72 * H}])
        self.assertEqual(r["schedule"][0]["flower"], "Red Daffodil")
        self.assertEqual(r["must_have"][0]["left_after_full"], 0)


class FlowerStockTest(unittest.TestCase):
    def test_stock_counts_after_deliveries_and_growing(self):
        from sflmc import flowerplan
        fl = {"flowers": {"Red Edelweiss": {"seed": "Edelweiss Seed", "days": 3, "parents": []},
                          "Red Balloon Flower": {"seed": "Bloom Seed", "days": 2, "parents": []}}}
        farm = {"season_started": 0, "inventory": {"Red Edelweiss": 1, "Red Balloon Flower": 3},
                "orders": [{"from": "raven", "items": {"Red Edelweiss": 1}}],
                "flower_beds": [{"name": "Red Edelweiss", "planted_at": 1}], "chores": [], "activity": {}}
        fl["seeds"] = {"Edelweiss Seed": {"days": 3, "seasons": ["winter"]},
                       "Bloom Seed": {"days": 2, "seasons": ["spring", "summer", "autumn", "winter"]}}
        out = flowerplan.needs(farm, fl, {}, 1000, prio={"delivery_stock": ["Red Balloon Flower"], "delivery_each": 2,
                                                          "seasonal_each": 2, "every_each": 2})
        tier = lambda t, f: next(m for m in out if m["tier"] == t and m["flower"] == f)   # noqa: E731
        self.assertEqual(tier(1, "Red Edelweiss")["count"], 0)   # held one goes to Raven
        self.assertEqual(tier(4, "Red Edelweiss")["count"], 0)   # growing one is the 1st seasonal
        self.assertEqual(tier(6, "Red Edelweiss")["count"], 1)   # 2nd seasonal still to plant, after the doll
        self.assertEqual(tier(2, "Red Balloon Flower")["count"], 0)
        self.assertEqual(tier(9, "Red Balloon Flower")["count"], 1)  # 3 held: 2 kept as delivery stock, 1 here
        self.assertEqual(tier(9, "Red Edelweiss")["count"], 2)


class GrowthTest(unittest.TestCase):
    def test_max_rates_use_nodes_not_history(self):
        from sflmc import growth
        farm = {"inventory": {"Oil Reserve": 2, "Crimstone Rock": 3}, "skills": {}}
        r = growth.max_rates(farm, {}, 10 + 20 / 3, 1.6)
        self.assertAlmostEqual(r["Oil"], 2 * 168 / 20 * (10 + 20 / 3))   # 280 a week
        self.assertAlmostEqual(r["Crimstone"], 3 * 7 * 1.6)
        farm["skills"]["Oil Be Back"] = 1
        self.assertAlmostEqual(growth.max_rates(farm, {}, 10, 1.6)["Oil"], 2 * 168 / 16 * 10)

    def test_faction_pet_multiplies_food_xp(self):
        from sflmc import growth
        rules = {"foods": {"P": {"xp": 100, "hours": 20, "ingredients": {"Wheat": 1}}}, "made": {},
                 "xp_boosts": {}, "fire_pit": {"Fast Feasts": [0.9], "Fiery Jackpot": [0.2]}}
        f = growth.xp_food({"skills": {}}, {"Wheat": 1}, rules, "P", 0.1, faction_pet=1.5)
        self.assertAlmostEqual(f["xp"], 150)

    def test_level_path_buys_skills_as_points_arrive(self):
        from sflmc import growth
        rules = {"level_xp": {"1": 0, "2": 100, "3": 200, "4": 300}}
        m = {"foods": [{"food": "P", "per_day": 1.0}], "xp_day": 50, "cost_day": 1.0, "held_xp": 0}
        queue = [{"name": "A", "points": 1, "flower": 5, "coins": 0}, {"name": "B", "points": 2, "flower": 4, "coins": 0}]
        r = growth.level_path({"experience": 0}, m, queue, rules, top=4)
        self.assertEqual(r["now"], 1)
        self.assertEqual([(s["level"], [k["name"] for k in s["skills"]]) for s in r["steps"]], [(2, ["A"]), (4, ["B"])])
        self.assertAlmostEqual(r["steps"][-1]["cost"], 6.0)    # 300 XP / 50 a day
        self.assertAlmostEqual(r["steps"][-1]["mix"]["P"], 6.0)

    def test_menu_counts_every_held_food_and_kitchen_fast_feasts(self):
        from sflmc import growth
        rules = {"foods": {"P": {"xp": 100, "hours": 20, "building": "Fire Pit", "ingredients": {"Wheat": 1}},
                           "S": {"xp": 50, "hours": 10, "building": "Kitchen", "ingredients": {"Wheat": 1}},
                           "C": {"xp": 80, "hours": 24, "building": "Bakery", "ingredients": {"Wheat": 1}}},
                 "made": {}, "xp_boosts": {}, "level_xp": {"1": 0, "2": 1000},
                 "fire_pit": {"Fast Feasts": [0.5], "Fiery Jackpot": [0.5]}}
        farm = {"skills": {"Fast Feasts": 1, "Fiery Jackpot": 1}, "experience": 0, "inventory": {"P": 1, "C": 2}}
        m = growth.menu(farm, {"Wheat": 1}, rules, ["P", "S"], 0.1)
        self.assertEqual(m["held_xp"], 100 + 2 * 80)                 # C is held though not on the menu
        p, s = m["foods"]
        self.assertAlmostEqual(p["per_day"], 24 / 10 * 1.5)          # Fast Feasts + Fiery Jackpot
        self.assertAlmostEqual(s["per_day"], 24 / 5)                 # Fast Feasts, no Jackpot
        self.assertAlmostEqual(m["xp_day"], 3.6 * 100 + 4.8 * 50)

    def test_menu_dishes_on_one_building_split_its_time(self):
        from sflmc import growth
        rules = {"foods": {"S": {"xp": 50, "hours": 10, "building": "Kitchen", "ingredients": {"Wheat": 1}},
                           "R": {"xp": 80, "hours": 40, "building": "Kitchen", "ingredients": {"Wheat": 2, "Mushroom": 5}}},
                 "made": {}, "xp_boosts": {}, "level_xp": {"1": 0, "2": 1000},
                 "fire_pit": {"Fast Feasts": [0.9], "Fiery Jackpot": [0.2]}}
        farm = {"skills": {}, "experience": 0, "inventory": {}}
        m = growth.menu(farm, {"Wheat": 1}, rules, ["S", "R"], 0.1)
        s, r = m["foods"]
        self.assertAlmostEqual(s["per_day"], 0.5 * 24 / 10)
        self.assertAlmostEqual(r["per_day"], 0.5 * 24 / 40)
        self.assertAlmostEqual(m["cost_day"], 0.5 * 24 / 10 * 1 + 0.5 * 24 / 40 * 2)   # Mushroom has no price
        self.assertTrue(next(x for x in r["lines"] if x["item"] == "Mushroom")["own"])


class FlowerNeedsTest(unittest.TestCase):
    def test_owed_flowers_count_stock_growing_and_chore_harvests(self):
        from sflmc import flowerplan
        fl = {"flowers": {"Blue Pansy": {}, "Purple Pansy": {}, "Red Balloon Flower": {}}}
        farm = {"season_started": 0, "inventory": {"Red Balloon Flower": 2},
                "flower_beds": [{"name": "Purple Pansy", "planted_at": 1}],
                "orders": [{"from": "guria", "items": {"Red Balloon Flower": 1, "Wheat": 5}}],
                "chores": [{"npc": "guria", "name": "Grow Blue Pansy 6 times", "initial": 10,
                            "reward": {"items": {"Duende Cap": 3}}}],
                "activity": {"Blue Pansy Harvested": 12}}
        board = {"board": [{"category": "Flowers", "label": "Purple Pansy", "done": False}]}
        got = {(n["kind"], n["flower"]): n for n in flowerplan.needs(farm, fl, board, now_ms=1)}
        self.assertEqual(got[("deliver", "Red Balloon Flower")]["count"], 0)   # held
        self.assertEqual(got[("deliver", "Purple Pansy")]["count"], 0)         # growing
        self.assertEqual(got[("grow", "Blue Pansy")]["count"], 4)              # 2 of 6 harvested
        self.assertEqual(got[("grow", "Blue Pansy")]["tickets"], 3)


class GreenhouseTest(unittest.TestCase):
    def test_oil_order_and_yields(self):
        from sflmc import greenhouse as GH
        prices = {"Rice": 0.3, "Olive": 0.4, "Grape": 0.2}
        base = GH.plant("Rice", [], prices, 0.1, 0.1)
        self.assertEqual(base["oil"], 4)
        self.assertAlmostEqual(base["used"], 0.3 - 0.4)
        # Greasy Plants x2, then Slick Saver -1, then Rice Shirt x0.5: (4*2-1)*0.5 = 3.5
        r = GH.plant("Rice", ["Greasy Plants", "Slick Saver", "Rice Shirt"], prices, 0.1, 0.1)
        self.assertAlmostEqual(r["oil"], 3.5)
        self.assertAlmostEqual(r["yield"], 1 + 1 + 1)
        # Scarecrow multiplies crops only, before the adds
        self.assertAlmostEqual(GH.plant("Olive", ["Scarecrow", "Pharaoh Gnome"], prices, 0.1, 0)["yield"], 1.2 + 2)
        self.assertAlmostEqual(GH.plant("Grape", ["Scarecrow"], prices, 0.1, 0)["yield"], 1)
        self.assertAlmostEqual(GH.plant("Grape", [], prices, 0.1, 0)["per_day"], 4 * 24 / 12)



class PetPlanTest(unittest.TestCase):
    def test_first_x15_week_and_the_week_to_feed(self):
        import datetime as dt
        from sflmc.growth import pet_plan
        mon = dt.datetime(2026, 11, 23, 12, tzinfo=dt.timezone.utc).timestamp() * 1000
        r = pet_plan(5, "2026-11-16", mon)
        self.assertEqual([w["mult"] for w in r["weeks"][:4]], [1.2, 1.3, 1.3, 1.5])
        self.assertEqual(r["first_max"]["start"], "2026-12-14")
        self.assertEqual(r["feed_week"]["start"], "2026-12-07")
        # this week's entry before the goal: same chain; after the goal it already holds this week's +1
        self.assertEqual(pet_plan(5, "2026-11-23", mon)["first_max"]["start"], "2026-12-14")
        self.assertEqual(pet_plan(6, "2026-11-23", mon, goal_reached=True)["first_max"]["start"], "2026-12-14")

if __name__ == "__main__":
    unittest.main()
