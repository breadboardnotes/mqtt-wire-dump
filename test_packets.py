"""Checks the encoders against the session captured for the article."""
from mqtt_packets import connect, subscribe, publish, disconnect, hexdump, decode

CAPTURED = {
    "connect": "10 1B 00 04 4D 51 54 54 04 02 00 3C 00 0F 62 62 6E 6F 74 65 73 2D 63 68 65 63 6B 2D 31",
    "subscribe": "82 1E 00 01 00 19 62 72 65 61 64 62 6F 61 72 64 6E 6F 74 65 73 2F 64 65 6D 6F 2F 74 65 6D 70 00",
    "publish": "30 1F 00 19 62 72 65 61 64 62 6F 61 72 64 6E 6F 74 65 73 2F 64 65 6D 6F 2F 74 65 6D 70 32 31 2E 35",
}

failures = 0


def check(name, got, expected):
    global failures
    ok = got == expected
    if not ok:
        failures += 1
    print(f"{'pass' if ok else 'FAIL'}: {name}")
    if not ok:
        print(f"   got      {got}")
        print(f"   expected {expected}")


check("CONNECT", hexdump(connect("bbnotes-check-1")), CAPTURED["connect"])
check("SUBSCRIBE", hexdump(subscribe(1, "breadboardnotes/demo/temp")), CAPTURED["subscribe"])
check("PUBLISH", hexdump(publish("breadboardnotes/demo/temp", "21.5")), CAPTURED["publish"])
check("DISCONNECT", hexdump(disconnect()), "E0 00")

packet = decode(bytes.fromhex(CAPTURED["connect"].replace(" ", "")))
check("CONNECT client id", packet["client_id"], "bbnotes-check-1")
check("CONNECT keepalive", packet["keepalive"], 60)
check("CONNECT clean session", packet["clean_session"], True)

packet = decode(bytes.fromhex(CAPTURED["publish"].replace(" ", "")))
check("PUBLISH topic", packet["topic"], "breadboardnotes/demo/temp")
check("PUBLISH payload", packet["payload"], b"21.5")
check("PUBLISH remaining length", packet["length"], 31)

raise SystemExit(1 if failures else 0)
