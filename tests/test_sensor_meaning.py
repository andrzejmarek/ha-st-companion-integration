import json
from pathlib import Path
import sys
import unittest

COMP=Path(__file__).resolve().parents[1]/"custom_components"/"st_companion"
sys.path.insert(0,str(COMP))
from names import reading_key


class Labels(unittest.TestCase):
    def test_device_vs_bridge(self):
        for lang,ready,program in (("pl","Gotowy","Ekspresowy"),("en","Ready","Express")):
            readings=json.loads((COMP/"translations"/(lang+".json")).read_text())["entity"]["sensor"]
            self.assertEqual(readings["mode"]["state"]["ready"],ready)
            self.assertNotEqual(readings["status"]["state"]["ready"],ready)
            self.assertEqual(readings["program"]["state"]["express"],program)
            self.assertNotEqual(readings["phase"]["state"]["prewash"],readings["phase"]["state"]["wash"])
            for profile,key in (("light","mode"),("audio","mode"),("audio","power")):
                resolved=reading_key(profile,"main",key)
                self.assertNotEqual(readings[resolved]["name"],readings[key]["name"])
            self.assertEqual(reading_key("oven","cavity-01","mode"),"second_mode")
            self.assertEqual(reading_key(None,"","status"),"status")
