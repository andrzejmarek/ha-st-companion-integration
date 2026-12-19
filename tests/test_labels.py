"""Exercise the same translation lookup keys as the HA entity registry."""
import json
from pathlib import Path
import sys
import unittest

COMP = Path(__file__).resolve().parents[1] / "custom_components" / "st_companion"
sys.path.insert(0, str(COMP))
from names import reading_key


class States(unittest.TestCase):
    def test_appliance_states(self):
        for locale, wash, dry, spin in (("pl", "Bawełna", "Pościel", "1400 obr./min"),
                                        ("en", "Cotton", "Bedding", "1400 rpm")):
            data = json.loads((COMP / "translations" / f"{locale}.json").read_text())
            sensors = data["entity"]["sensor"]
            washer = sensors[reading_key("washer", "main", "program")]["state"]
            dryer = sensors[reading_key("dryer", "main", "program")]["state"]
            self.assertEqual((len(washer), len(dryer)), (23, 19))
            self.assertEqual(washer["Table_02_Course_1B"], wash)
            self.assertEqual(dryer["Table_03_Course_1B"], dry)
            self.assertFalse(washer.keys() & dryer.keys())
            self.assertEqual(sensors["rpm"]["state"]["1400"], spin)
            self.assertNotEqual(sensors["water_temp"]["state"]["none"],
                                sensors["water_temp"]["state"]["cold"])
            for part, prefix in (("main", ""), ("cavity-01", "second_")):
                options = data["entity"]["select"][prefix + "mode"]["state"]
                programs = sensors[reading_key("oven", part, "program")]["state"]
                for key in ("AirSousvide", "FanConventional", "IntensiveCook", "MultiLevelCook",
                            "PlateWarm", "ProRoasting", "SteamBottomConvection", "SteamTopConvection"):
                    self.assertNotEqual(options[key], key)
                    self.assertEqual(options[key], programs[key])
            if locale == "pl":
                self.assertEqual(sensors[reading_key("washer", "main", "phase")]["state"]["wash"], "Pranie")
                self.assertEqual(sensors[reading_key("dishwasher", "main", "phase")]["state"]["wash"], "Mycie")
            else:
                self.assertEqual(data, json.loads((COMP / "strings.json").read_text()))
