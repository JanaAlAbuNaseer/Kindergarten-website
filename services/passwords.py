import secrets
import random

LOWER = "abcdefghjkmnpqrstuvwxyz"
UPPER = "ABCDEFGHJKMNPQRSTUVWXYZ"
DIGITS = "23456789"
SYMBOLS = "!@#$%"


def generate_temp_password():
    chars = (
        [secrets.choice(UPPER) for _ in range(2)]
        + [secrets.choice(LOWER) for _ in range(5)]
        + [secrets.choice(DIGITS) for _ in range(4)]
        + [secrets.choice(SYMBOLS)]
    )
    random.SystemRandom().shuffle(chars)
    return "".join(chars)