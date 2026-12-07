"""Chiffrement authentifié des secrets RouterOS au repos."""

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import settings


class SecretConfigurationError(RuntimeError):
    """La clé de chiffrement n'est pas disponible ou valide."""


class SecretDecryptionError(RuntimeError):
    """Un secret stocké ne peut pas être déchiffré avec la clé configurée."""


def _fernet() -> Fernet:
    configured = settings.fernet_key
    if configured is None:
        raise SecretConfigurationError("FERNET_KEY n'est pas configurée.")
    try:
        return Fernet(configured.get_secret_value().encode("ascii"))
    except (ValueError, TypeError, UnicodeEncodeError) as exc:
        raise SecretConfigurationError("FERNET_KEY n'est pas valide.") from exc


def encrypt_password(password: str) -> str:
    if not isinstance(password, str):
        raise TypeError("Le secret doit être une chaîne.")
    return _fernet().encrypt(password.encode("utf-8")).decode("ascii")


def decrypt_password(token: str) -> str:
    try:
        return _fernet().decrypt(token.encode("ascii")).decode("utf-8")
    except (InvalidToken, UnicodeEncodeError, UnicodeDecodeError, AttributeError) as exc:
        raise SecretDecryptionError("Le secret enregistré ne peut pas être déchiffré.") from exc
