"""Extracts the embedded challenge (map) from a TMNF .Replay.Gbx.

    py -3.10 extract_challenge.py <replay.Replay.Gbx> <out.Challenge.Gbx>

Follows ForeverValidator's replay reader: the replay body is LZO1X
compressed, and chunk 0x03093002 holds the whole challenge file.
"""
import struct
import sys


def lzo1x_decompress(src: bytes, out_size: int) -> bytes:
    out = bytearray()
    ip = 0

    def copy_match(dist_back: int, length: int):
        pos = len(out) - dist_back
        if pos < 0:
            raise ValueError("LZO lookbehind overrun")
        for i in range(length):
            out.append(out[pos + i])

    def zero_run(base: int) -> int:
        nonlocal ip
        t = 0
        while src[ip] == 0:
            t += 255
            ip += 1
        t += base + src[ip]
        ip += 1
        return t

    state = "loop"
    t = 0
    if src[0] > 17:
        t = src[0] - 17
        ip = 1
        if t < 4:
            state = "match_next"
        else:
            out += src[ip:ip + t]
            ip += t
            state = "first_literal_run"
    while True:
        if state == "loop":
            t = src[ip]
            ip += 1
            if t >= 16:
                state = "match"
                continue
            if t == 0:
                t = zero_run(15)
            out += src[ip:ip + t + 3]
            ip += t + 3
            state = "first_literal_run"
            continue
        if state == "first_literal_run":
            t = src[ip]
            ip += 1
            if t >= 16:
                state = "match"
                continue
            dist = 1 + 0x0800 + (t >> 2) + (src[ip] << 2)
            ip += 1
            copy_match(dist, 3)
            state = "match_done"
            continue
        if state == "match":
            if t >= 64:
                dist = 1 + ((t >> 2) & 7) + (src[ip] << 3)
                ip += 1
                copy_match(dist, (t >> 5) - 1 + 2)
            elif t >= 32:
                t &= 31
                if t == 0:
                    t = zero_run(31)
                dist = 1 + (struct.unpack_from("<H", src, ip)[0] >> 2)
                ip += 2
                copy_match(dist, t + 2)
            elif t >= 16:
                high = (t & 8) << 11
                t &= 7
                if t == 0:
                    t = zero_run(7)
                dist = high + (struct.unpack_from("<H", src, ip)[0] >> 2)
                ip += 2
                if dist == 0:
                    break  # end of stream
                copy_match(dist + 0x4000, t + 2)
            else:
                dist = 1 + (t >> 2) + (src[ip] << 2)
                ip += 1
                copy_match(dist, 2)
            state = "match_done"
            continue
        if state == "match_done":
            t = src[ip - 2] & 3
            if t == 0:
                state = "loop"
                continue
            state = "match_next"
            continue
        if state == "match_next":
            out += src[ip:ip + t]
            ip += t
            t = src[ip]
            ip += 1
            state = "match"
            continue
    if len(out) != out_size:
        raise ValueError(f"LZO size mismatch: {len(out)} != {out_size}")
    return bytes(out)


def replay_body(data: bytes) -> bytes:
    if data[:3] != b"GBX":
        raise ValueError("not a GBX file")
    if data[7:8] != b"C":
        raise ValueError("replay body is not compressed (unexpected)")
    header_size = struct.unpack_from("<I", data, 13)[0]
    header_end = 17 + header_size
    num_nodes, num_external = struct.unpack_from("<II", data, header_end)
    if num_external != 0:
        raise ValueError("replays with external references are not supported")
    body = header_end + 8
    uncompressed, compressed = struct.unpack_from("<II", data, body)
    return lzo1x_decompress(data[body + 8:body + 8 + compressed], uncompressed)


def embedded_challenge(replay_path: str) -> bytes:
    with open(replay_path, "rb") as f:
        body = replay_body(f.read())
    offset = 0
    chunk = struct.unpack_from("<I", body, offset)[0]
    if chunk != 0x03093002:
        raise ValueError(f"first body chunk is {chunk:#x}, expected 0x03093002")
    size = struct.unpack_from("<I", body, offset + 4)[0]
    challenge = body[offset + 8:offset + 8 + size]
    if challenge[:3] != b"GBX":
        raise ValueError("embedded challenge is not a GBX file")
    return challenge


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    data = embedded_challenge(sys.argv[1])
    with open(sys.argv[2], "wb") as f:
        f.write(data)
    print(f"wrote {len(data)} bytes to {sys.argv[2]}")
