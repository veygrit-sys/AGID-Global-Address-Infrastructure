"""Run directly from a checkout or pass another native checkout's root."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import unittest

spec = importlib.util.spec_from_file_location("source_agid",Path(__file__).with_name("bridge.py"))
bridge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bridge)
ROOT = Path(__file__).resolve().parents[1]


class TestAGID(unittest.TestCase):
    def test_contract(self):
        self.assertTrue(bridge.selftest())
        self.assertEqual(bridge.MODULES,{"source.agid":"0.1.0"})

    def test_denials(self):
        s="a"*64
        q={"version":"0.1.0","snapshot":s,"agid":"ZZ0000000000"}
        for bad in [None,[],True,{},dict(q,version=1),dict(q,snapshot="v1"),dict(q,unit=1),
                    dict(q,agid="ＺＺ0000000000"),dict(q,agid="ZZ1000000000"), # overflow
                    dict(q,agid="ZZ0R00000000"), # face 6
                    dict(q,agid="ZZ000000000I"),dict(q,agid=q["agid"]+"\n")]:
            self.assertEqual(bridge.resolve(bad,s),"DENY")

    def test_spec_and_vectors(self):
        base=ROOT/"sdk/agid-spec"
        raw=(base/"agid-spec.json").read_bytes()
        native=json.loads(raw)
        self.assertEqual(native["name"],"AGID")
        self.assertEqual(native["version"],bridge.NATIVE_VERSION)
        self.assertEqual(native["stringFormat"]["base32Alphabet"],bridge._ALPHABET)
        self.assertEqual(native["precision"]["packedBitsUsed"],45)
        self.assertEqual(native["precision"]["faceCount"],6)
        self.assertEqual(native["precision"]["faceAxisBits"],21)
        self.assertEqual(native["checksummedExtension"]["versionCharacter"],"1")
        self.assertEqual(native["checksummedExtension"]["checksum"]["polynomial"],"0x4599")
        examples=json.loads((base/"test-vectors.json").read_bytes())
        variants=native["checksummedExtension"]["vectors"]
        self.assertGreaterEqual(len(examples),3)
        self.assertGreaterEqual(len(variants),3)
        ids={r["expected"]["id"] for r in examples}
        self.assertTrue(all(row["legacy"] in ids for row in variants))
        s=hashlib.sha256(raw).hexdigest()
        def check(code):
            return bridge.resolve({"version":"0.1.0","snapshot":s,"agid":code},s)
        for code in ids:
            self.assertEqual(check(code),"READY")
            self.assertEqual(check(" "+code.lower()+" "),"READY")
        for row in variants:
            x=row["checked"]
            self.assertEqual(x[:12],row["legacy"])
            self.assertEqual(check(x),"READY")
            self.assertEqual(check("-".join(x[i:i+4] for i in range(0,16,4))),"READY")
            self.assertEqual(check(x[:12]+"2"+x[13:]),"DENY")
            self.assertEqual(check(x[:-1]+("0" if x[-1]!="0" else "1")),"DENY")


if __name__=="__main__":
    if len(sys.argv)==2 and not sys.argv[1].startswith("-"):
        ROOT=Path(sys.argv.pop())
    unittest.main()
