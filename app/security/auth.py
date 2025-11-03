import os, hashlib, hmac, base64
from typing import Tuple

# PBKDF2-HMAC-SHA256 (без внешних зависимостей)
def hash_password(password: str, *, salt: bytes | None = None, rounds: int = 120_000) -> str:
    salt = salt or os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, rounds, dklen=32)
    return f"pbkdf2$sha256${rounds}${base64.b64encode(salt).decode()}${base64.b64encode(dk).decode()}"

def verify_password(password: str, stored: str) -> bool:
    algo, algo2, rounds, b64_salt, b64_dk = stored.split("$", 4)
    salt = base64.b64decode(b64_salt)
    expect = base64.b64decode(b64_dk)
    dk = hashlib.pbkdf2_hmac(algo2, password.encode("utf-8"), salt, int(rounds), dklen=len(expect))
    return hmac.compare_digest(dk, expect)
