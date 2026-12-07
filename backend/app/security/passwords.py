from argon2 import PasswordHasher, Type
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

_hasher = PasswordHasher(type=Type.ID, time_cost=3, memory_cost=65536, parallelism=2)


def hash_password(password: str) -> str:
    if not password or len(password) > 128:
        raise ValueError("Le mot de passe doit contenir entre 1 et 128 caractères.")
    return _hasher.hash(password)


def verify_password(password: str, encoded_hash: str) -> bool:
    try:
        return _hasher.verify(encoded_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def password_needs_rehash(encoded_hash: str) -> bool:
    try:
        return _hasher.check_needs_rehash(encoded_hash)
    except (VerificationError, InvalidHashError):
        return True
