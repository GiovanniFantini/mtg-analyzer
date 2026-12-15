import json
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

import market_prices as market


class MarketTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        replacement = patch.object(market, 'MARKET', self.root)
        replacement.start()
        self.addCleanup(replacement.stop)
        self.write('products.json', dict(products={str(i):[i, 1, str(i)] for i in range(1,21)}))
        self.rows = [dict(idCategory=1, idProduct=i, **dict.fromkeys(market.FIELDS, i)) for i in range(1,21)]
        self.write('products_singles_1.json',dict(createdAt='2020-01-01T10:00:00+0100',
            products=[dict(idCategory=1,idProduct=i,idExpansion=1,name=str(i)) for i in range(1,21)]))
        self.import_day(1)
        self.first = self.root/'2020-01-01.json'
        self.original = self.first.read_bytes()

    def write(self, name, data):
        (self.root/name).write_text(json.dumps(data),encoding='utf8')

    def import_day(self, number):
        self.write('price_guide_1.json',dict(createdAt=f'2020-01-{number:02}T10:00:00+0100',priceGuides=self.rows))
        market.refresh(self.root)

    def test_duplicates_and_empty(self):
        self.rows.append(self.rows[0])
        with self.assertRaisesRegex(ValueError,'duplicato'):
            self.import_day(2)
        self.rows.pop()
        for row in self.rows:
            row.update(dict.fromkeys(market.FIELDS))
        with self.assertRaisesRegex(ValueError,'senza quotazioni'):
            self.import_day(2)
        self.assertFalse((self.root/'2020-01-02.json').exists())
        self.assertEqual(self.first.read_bytes(), self.original)

    def test_concurrent_refresh(self):
        lock = self.root/'.refresh.lock'
        lock.touch()
        with self.assertRaisesRegex(ValueError,'occupato'):
            self.import_day(2)
        self.assertTrue(lock.exists())
        self.assertFalse((self.root/'2020-01-02.json').exists())
        self.assertEqual(self.first.read_bytes(), self.original)

    def test_boolean_identifier_is_not_one(self):
        for field in ('idProduct','idCategory'):
            row = dict(self.rows[0])
            row[field] = True
            self.assertEqual(market.indexed([row],{1}),{})

    def test_missing_and_explicit_zero(self):
        for row in self.rows[:2]:
            row['avg7-foil'] = None
        with self.assertRaisesRegex(ValueError,'avg7-foil'):
            self.import_day(2)
        self.rows[0]['avg7-foil'] = 0
        self.import_day(2)
        self.assertEqual(market.read(self.root/'2020-01-02.json')['prices']['1'][4], 0)
        self.assertEqual(market.read(self.root/'2020-01-02.json')['prices']['2'][4], None)

    def test_filters_and_conflicting_reissue(self):
        self.import_day(1)
        self.rows[0]['avg30'] = 55
        with self.assertRaises(ValueError):
            self.import_day(1)
        self.assertEqual(self.first.read_bytes(),self.original)
        day = market.read(self.first)
        day['filters']['language'] = 'it'
        with self.assertRaises(ValueError):
            market.validate(day)
        del day['filters']
        with self.assertRaises(ValueError):
            market.validate(day)

    def test_report_common_products(self):
        summarize = runpy.run_path(str(market.ROOT/'.agents/skills/mtg-prezzi/scripts/report.py'))['summarize']
        r = summarize([1,2,3,4], {'1':[0],'2':[3],'3':[None],'4':[9]},
                      {'1':[1],'2':[1],'3':[20]},0)
        self.assertEqual((r['mean'],r['median'],r['common'],r['previousQuoted'],r['changePct']),(4,3,2,3,50))
        self.assertIsNone(summarize([1],{'1':[1]},{'1':[0]},0)['changePct'])
