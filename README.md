# MQTT on the wire, encoded and decoded by hand

A minimal MQTT 3.1.1 client with no MQTT library in it: the packets are built
byte by byte, so every field in the protocol is visible.

- `mqtt_packets.py` - builds CONNECT, SUBSCRIBE, PUBLISH and DISCONNECT, and
  decodes them back into named fields.
- `wire_dump.py` - connects to a broker, prints each packet as hex and then as
  decoded fields.
- `test_packets.py` - checks the encoders against a session captured from a
  real broker; it exits non-zero if a single byte drifts.

```
$ python3 wire_dump.py broker.hivemq.com
-> 10 1B 00 04 4D 51 54 54 04 02 00 3C 00 0F 62 62 6E 6F 74 65 73 2D 63 68 65 63 6B 2D 31
   {'type': 'CONNECT', 'flags': 0, 'length': 27, 'protocol': 'MQTT', 'level': 4,
    'clean_session': True, 'keepalive': 60, 'client_id': 'bbnotes-check-1'}
<- 20 02 00 00
   {'type': 'CONNACK', 'flags': 0, 'length': 2, 'session_present': False, 'return_code': 0}
```

Two things the bytes make obvious that a library hides:

- the remaining-length field is variable width, seven bits per byte with the
  top bit as a continuation flag, so 27 is one byte and 200 would be two;
- with QoS 0 a PUBLISH has no acknowledgement, and because the client is
  subscribed to the topic it published to, the broker sends the same bytes
  straight back. Nothing tells you which copy is yours.

No dependencies, Python 3.8 or later. `python3 test_packets.py` runs the checks.

The article this came from, with the full annotated capture: [MQTT from an
ESP32: the exact bytes on the wire](https://breadboardnotes.blogspot.com/2026/12/mqtt-esp32-bytes-on-the-wire.html)

MIT licensed.
