import json
import unittest
from refresh import ROOT, refresh

class FeedTest(unittest.TestCase):
    def test_independent_dated_tables(self):
        start = json.loads((ROOT / "current.json").read_text())
        source = {
            "url": "https://example.org/report", "name": "Fixture",
            "datePattern": r"Edition (?P<asOf>\d{4})",
            "tierPatterns": {t: rf"{t} (?P<low>\d+)-(?P<high>\d+)(?P<plus>\+?)"
                             for t in ("basic", "midRange", "luxury")},
        }
        text = "Edition 2099 basic 170-200 midRange 220-350 luxury 390-555+"
        sources = {"southeast": source, "national": dict(source, url="https://example.org/other")}
        get = lambda config: text if config == source else "Table under revision"
        updated, errors = refresh(start, sources, get)
        self.assertEqual(len(errors), 1)
        self.assertEqual(updated["national"], start["national"])
        self.assertEqual(updated["southeast"]["revision"], start["southeast"]["revision"] + 1)
        self.assertEqual(updated["southeast"]["luxury"], {"low": 390, "high": 555, "plus": True})
        sources["national"] = None
        self.assertEqual(refresh(updated, sources, get), (updated, []))
        for invalid in (text + " basic 10-20", text.replace("2099", "2000"), text.replace("170-200", "205-200")):
            after, errors = refresh(updated, sources, lambda _: invalid)
            self.assertEqual(after, updated)
            self.assertTrue(errors)
