"""Encode and decode MQTT 3.1.1 packets, byte for byte.

Every packet is a one-byte fixed header (type in the high nibble, flags in
the low nibble), then a remaining-length field, then the variable header and
payload.

The remaining-length field is the part that surprises people: it is one to
four bytes, seven bits each, with the top bit meaning "another byte follows".
A length under 128 is a single byte, which is why most packets on a small
broker look like they start with two header bytes.
"""

PACKET_TYPES = {
    1: "CONNECT", 2: "CONNACK", 3: "PUBLISH", 4: "PUBACK",
    8: "SUBSCRIBE", 9: "SUBACK", 10: "UNSUBSCRIBE", 11: "UNSUBACK",
    12: "PINGREQ", 13: "PINGRESP", 14: "DISCONNECT",
}


def encode_remaining_length(length: int) -> bytes:
    out = bytearray()
    while True:
        digit = length % 128
        length //= 128
        if length > 0:
            digit |= 0x80
        out.append(digit)
        if length == 0:
            return bytes(out)


def decode_remaining_length(data: bytes, offset: int = 1):
    """Return (value, bytes_used)."""
    multiplier = 1
    value = 0
    used = 0
    while True:
        if offset + used >= len(data):
            raise ValueError("truncated remaining length")
        byte = data[offset + used]
        value += (byte & 0x7F) * multiplier
        used += 1
        if not byte & 0x80:
            return value, used
        multiplier *= 128
        if used > 4:
            raise ValueError("remaining length longer than four bytes")


def _string(text: str) -> bytes:
    raw = text.encode("utf-8")
    return len(raw).to_bytes(2, "big") + raw


def connect(client_id: str, keepalive: int = 60, clean_session: bool = True) -> bytes:
    flags = 0x02 if clean_session else 0x00
    body = _string("MQTT") + bytes((4, flags)) + keepalive.to_bytes(2, "big") + _string(client_id)
    return bytes((0x10,)) + encode_remaining_length(len(body)) + body


def subscribe(packet_id: int, topic: str, qos: int = 0) -> bytes:
    body = packet_id.to_bytes(2, "big") + _string(topic) + bytes((qos,))
    return bytes((0x82,)) + encode_remaining_length(len(body)) + body


def publish(topic: str, payload, qos: int = 0, retain: bool = False) -> bytes:
    if isinstance(payload, str):
        payload = payload.encode("utf-8")
    flags = (qos << 1) | (1 if retain else 0)
    body = _string(topic)
    if qos > 0:
        body += b"\x00\x01"
    body += payload
    return bytes((0x30 | flags,)) + encode_remaining_length(len(body)) + body


def disconnect() -> bytes:
    return b"\xE0\x00"


def hexdump(data: bytes) -> str:
    return " ".join(f"{b:02X}" for b in data)


def decode(data: bytes) -> dict:
    """Decode one packet. Returns a dict of the fields that matter."""
    if len(data) < 2:
        raise ValueError("packet too short")
    kind = data[0] >> 4
    flags = data[0] & 0x0F
    length, used = decode_remaining_length(data)
    body = data[1 + used:1 + used + length]
    out = {"type": PACKET_TYPES.get(kind, f"type {kind}"), "flags": flags, "length": length}

    if kind == 1:  # CONNECT
        name_len = int.from_bytes(body[0:2], "big")
        out["protocol"] = body[2:2 + name_len].decode()
        pos = 2 + name_len
        out["level"] = body[pos]
        out["connect_flags"] = body[pos + 1]
        out["clean_session"] = bool(body[pos + 1] & 0x02)
        out["keepalive"] = int.from_bytes(body[pos + 2:pos + 4], "big")
        id_len = int.from_bytes(body[pos + 4:pos + 6], "big")
        out["client_id"] = body[pos + 6:pos + 6 + id_len].decode()
    elif kind == 2:  # CONNACK
        out["session_present"] = bool(body[0] & 0x01)
        out["return_code"] = body[1]
    elif kind == 8:  # SUBSCRIBE
        out["packet_id"] = int.from_bytes(body[0:2], "big")
        topic_len = int.from_bytes(body[2:4], "big")
        out["topic"] = body[4:4 + topic_len].decode()
        out["qos"] = body[4 + topic_len]
    elif kind == 9:  # SUBACK
        out["packet_id"] = int.from_bytes(body[0:2], "big")
        out["granted_qos"] = list(body[2:])
    elif kind == 3:  # PUBLISH
        out["qos"] = (flags >> 1) & 0x03
        out["retain"] = bool(flags & 0x01)
        topic_len = int.from_bytes(body[0:2], "big")
        out["topic"] = body[2:2 + topic_len].decode()
        out["payload"] = body[2 + topic_len:]
    return out
