"""Connect to an MQTT broker and print every packet as hex and as fields.

    python3 wire_dump.py broker.hivemq.com 1883

The client is deliberately tiny: one socket, the packet encoders from
mqtt_packets, and a loop that prints what arrives. Nothing is hidden behind
a library, which is the point of the exercise.
"""
import socket
import sys

from mqtt_packets import connect, subscribe, publish, disconnect, hexdump, decode


def read_packet(sock):
    first = sock.recv(1)
    if not first:
        return b""
    header = bytearray(first)
    while True:
        byte = sock.recv(1)
        if not byte:
            return b""
        header += byte
        if not byte[0] & 0x80:
            break
    length = 0
    multiplier = 1
    for byte in header[1:]:
        length += (byte & 0x7F) * multiplier
        multiplier *= 128
    body = b""
    while len(body) < length:
        chunk = sock.recv(length - len(body))
        if not chunk:
            break
        body += chunk
    return bytes(header) + body


def show(direction: str, packet: bytes) -> None:
    print(f"{direction} {hexdump(packet)}")
    print(f"   {decode(packet)}")


def main(host: str, port: int = 1883, client_id: str = "bbnotes-check-1") -> None:
    topic = "breadboardnotes/demo/temp"
    with socket.create_connection((host, port), timeout=10) as sock:
        packet = connect(client_id)
        show("->", packet)
        sock.sendall(packet)
        show("<-", read_packet(sock))

        packet = subscribe(1, topic)
        show("->", packet)
        sock.sendall(packet)
        show("<-", read_packet(sock))

        packet = publish(topic, "21.5")
        show("->", packet)
        sock.sendall(packet)
        show("<-", read_packet(sock))   # the broker echoes our own publish back

        packet = disconnect()
        show("->", packet)
        sock.sendall(packet)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        raise SystemExit(1)
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 1883)
