"""Optional AORM L1 source. Offline, public AGID reference syntax only."""
import re

MODULES = {"source.agid":"0.1.0"}
NATIVE_VERSION = "1.0.0"
_ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
_FORM = re.compile(r"[A-Z0-9]{2}[0123456789ABCDEFGHJKMNPQRSTVWXYZ]{10}")
_GROUPED = re.compile(r"[A-Z0-9]{4}(?:-[A-Z0-9]{4}){3}")


def _check_digits(text):
    # Native spec, checksummedExtension. This detects transcription mistakes only.
    crc = 0
    for code in text.encode("ascii"):
        crc ^= code << 7
        for _ in range(8):
            crc = ((crc << 1) ^ (0x4599 if crc & 0x4000 else 0)) & 0x7fff
    return "".join(_ALPHABET[(crc >> k) & 31] for k in (10, 5, 0))


def resolve(request, snapshot):
    """Accept a trusted source snapshot digest supplied out of band. Do not echo the ID."""
    if type(request) is not dict or request.keys() != {"version","snapshot","agid"}:
        return "DENY"
    if request["version"] != MODULES["source.agid"]:
        return "DENY"
    for s in (snapshot, request["snapshot"]):
        if type(s) is not str or not re.fullmatch("[a-f0-9]{64}",s):
            return "DENY"
    code = request["agid"]
    if type(code) is not str or len(code)>64 or not code.isascii():
        return "DENY"
    code=code.strip(" ").upper()
    if _GROUPED.fullmatch(code):
        code=code.replace("-","")
    if len(code) not in (12,16) or not _FORM.fullmatch(code[:12]):
        return "DENY"
    if len(code)==16 and (code[12]!="1" or code[13:]!=_check_digits(code[:13])):
        return "DENY"
    packed=0
    for digit in code[2:12]:
        packed=packed*32+_ALPHABET.index(digit)
    if packed >= 2**45 or packed >> 42 >= 6:
        return "DENY"
    return "READY" if request["snapshot"]==snapshot else "HOLD"


def selftest():
    s="1"*64
    q={"version":"0.1.0","snapshot":s,"agid":"ZZ0000000000"}
    return (resolve(q,s)=="READY" and resolve(q,"2"*64)=="HOLD"
            and resolve(dict(q,version="0.2.0"),s)=="DENY"
            and resolve(dict(q,unit="private"),s)=="DENY")
