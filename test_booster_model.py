import json
from pathlib import Path
import unittest

from booster_model import compile_model
from expansion_data import Expansion


def read(path):
    return json.loads(Path(path).read_text(encoding="utf8"))


class BoosterModelTests(unittest.TestCase):
    def test_partial_catalog(self):
        expansion = Expansion(Path("expansions/foundations/expansion.json").resolve())
        expansion.data["cards"]["complete"] = False
        self.assertTrue(expansion.event_availability("draft")["available"])
        self.assertTrue(expansion.event_availability("sealed")["available"])
        active = expansion.product_printings("draft")
        card = next(c for k,c in expansion.printing_catalog().items()
                    if k in active and not c.get("basic"))
        ratings = expansion.data["ratings"]["cards"]
        rating = ratings.pop(card["id"])
        self.assertFalse(expansion.event_availability("draft")["available"])
        self.assertTrue(expansion.event_availability("sealed")["available"])
        ratings[card["id"]] = rating
        spec = expansion.product_for("draft")["collation"]
        spec["printingCoverage"]["sha256"] = "0"*64
        self.assertFalse(expansion.event_availability("draft")["available"])
        self.assertFalse(expansion.event_availability("sealed")["available"])

    def test_default_training_event(self):
        expansion = Expansion(Path("expansions/through-the-omenpaths/expansion.json").resolve())
        self.assertFalse(expansion.event_availability("draft")["available"])
        self.assertEqual(expansion.draft_format()["id"],
                         expansion.data["limited"]["events"]["draft-training"]["id"])

    def test_published_recipes(self):
        snapshots = Path("research/limited-20261214")
        for item in read("expansions.json"):
            manifest = Path(item["manifest"])
            code = read(manifest)["code"]
            products = read(manifest.with_name("products.json"))["products"]
            for key, product in products.items():
                collation = product.get("collation") or {}
                if collation.get("model") != "MTGJSON":
                    continue
                with self.subTest(code=code, product=key):
                    model = read(snapshots / (code + ".json"))
                    self.assertEqual(model["product"], key)
                    model["boostersTotalWeight"] = model["total"]
                    ids = {}
                    for sheet in model["sheets"].values():
                        sheet["totalWeight"] = sheet["total"]
                        ids.update({sid: sid for sid in sheet["cards"]})
                    self.assertEqual(len(ids), model["active"])
                    actual = compile_model(model, ids, product["packSize"],
                                           model["source"], model["date"])
                    self.assertEqual(actual, collation)
                    for op in actual["recipe"]:
                        sheet = model["sheets"][op["id"]]
                        for sid, weight in sheet["cards"].items():
                            probability = sum(
                                branch["weight"] / len(group)
                                for branch in op["branches"]
                                if sid in (group := actual["groups"][branch["group"]])
                            )
                            self.assertAlmostEqual(probability, weight / sheet["total"])

    def test_correlated_replacements(self):
        rows = [dict(contents={a: 1, b: 1}, weight=w) for a, b, w in
                [("a","b",3), ("c","b",1), ("a","d",1), ("c","d",3)]]
        with self.assertRaisesRegex(ValueError, "Correlated"):
            compile_model(dict(boosters=rows, boostersTotalWeight=8), {}, 2, "", "")
