# Minimal Keccak-256 for ABI selectors and event topics.

RATE = 136
MASK = (1 << 64) - 1
ROUND_CONSTANTS = (
    0x0000000000000001, 0x0000000000008082, 0x800000000000808A, 0x8000000080008000,
    0x000000000000808B, 0x0000000080000001, 0x8000000080008081, 0x8000000000008009,
    0x000000000000008A, 0x0000000000000088, 0x0000000080008009, 0x000000008000000A,
    0x000000008000808B, 0x800000000000008B, 0x8000000000008089, 0x8000000000008003,
    0x8000000000008002, 0x8000000000000080, 0x000000000000800A, 0x800000008000000A,
    0x8000000080008081, 0x8000000000008080, 0x0000000080000001, 0x8000000080008008,
)
ROTATIONS = (
    (0, 36, 3, 41, 18),
    (1, 44, 10, 45, 2),
    (62, 6, 43, 15, 61),
    (28, 55, 25, 21, 56),
    (27, 20, 39, 8, 14),
)


def _rotl(value, shift):
    if shift == 0:
        return value
    return ((value << shift) | (value >> (64 - shift))) & MASK


def _permute(state):
    for rc in ROUND_CONSTANTS:
        columns = [
            state[x][0] ^ state[x][1] ^ state[x][2] ^ state[x][3] ^ state[x][4]
            for x in range(5)
        ]
        delta = [
            columns[(x - 1) % 5] ^ _rotl(columns[(x + 1) % 5], 1)
            for x in range(5)
        ]
        for x in range(5):
            for y in range(5):
                state[x][y] ^= delta[x]
        lanes = [[0] * 5 for _ in range(5)]
        for x in range(5):
            for y in range(5):
                lanes[y][(2 * x + 3 * y) % 5] = _rotl(state[x][y], ROTATIONS[x][y])
        for x in range(5):
            for y in range(5):
                state[x][y] = lanes[x][y] ^ (
                    (~lanes[(x + 1) % 5][y]) & lanes[(x + 2) % 5][y]
                )
        state[0][0] ^= rc


def keccak256(data):
    if isinstance(data, str):
        data = data.encode('utf-8')
    padded = bytearray(data)
    padded.append(0x01)
    while len(padded) % RATE != RATE - 1:
        padded.append(0)
    padded.append(0x80)
    state = [[0] * 5 for _ in range(5)]
    for offset in range(0, len(padded), RATE):
        block = padded[offset : offset + RATE]
        for i in range(RATE // 8):
            lane = int.from_bytes(block[i * 8 : (i + 1) * 8], 'little')
            state[i % 5][i // 5] ^= lane
        _permute(state)
    return b''.join(
        state[i % 5][i // 5].to_bytes(8, 'little') for i in range(4)
    )
