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

    def test_pairing(self):
        import importlib.util
        from cryptography.fernet import Fernet
        import tempfile
        from unittest.mock import patch
        spec=importlib.util.spec_from_file_location("mock_st.pairing",COMP/"pairing.py")
        module=importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules,{"mock_st.protocol":sys.modules["protocol"]}):
            spec.loader.exec_module(module)
        secret=Fernet.generate_key().decode()
        with self.assertRaises(ValueError):
            module.challenge("unknown.host."+secret)
        _,f,nonce,request=module.challenge("abcd1234-st-companion."+secret)
        self.assertEqual(f.decrypt(request), b"ST1?"+nonce)
        result=f.encrypt(b"ST1!"+nonce+bytes(32))
        self.assertEqual(module.recover(f, nonce, result), bytes(32))
        with self.assertRaises(ValueError):
            module.recover(f, bytes(32), result)
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp)/".storage").mkdir()
            module.store_key(tmp, bytes(32))
            self.assertEqual((Path(tmp)/".storage/st_companion.key").stat().st_mode & 0o777,0o600)
