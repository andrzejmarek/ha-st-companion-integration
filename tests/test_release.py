import json
import sys
import unittest
from pathlib import Path

COMP = Path(__file__).resolve().parents[1] / "custom_components" / "st_companion"
sys.path.insert(0,str(COMP))
from protocol import validated_host


class Release(unittest.TestCase):
    def test_wire(self):
        host="abcd1234-st-companion"
        data=dict(protocol=1,hostname=host,app_version="0.6.0",name="ź",devices={},signature="0477788d3f510899daf8c89922c2fa1981ab9ffc886fba0bffce792741ed8413")
        self.assertEqual(validated_host(data,bytes(32)),host)
        for change in ({"devices":{"x":{}}},{"protocol":True},{"protocol":2},{"hostname":"other"},{"signature":""}):
            with self.assertRaises(ValueError):
                validated_host({**data,**change},bytes(32))
        with self.assertRaises(ValueError):
            validated_host(data,bytes(31))

    def test_languages(self):
        def keys(d):
            return {k:keys(v) for k,v in d.items()} if isinstance(d,dict) else None
        en=json.loads((COMP/"translations/en.json").read_text())
        self.assertEqual(json.loads((COMP/"strings.json").read_text()),en)
        self.assertEqual(keys(en),keys(json.loads((COMP/"translations/pl.json").read_text())))
