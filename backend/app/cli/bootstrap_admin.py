from __future__ import annotations

import getpass
import re
import secrets
import sys

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError

from app.core.database import SessionLocal
from app.core.logging import security_event
from app.models import Role, User
from app.security.passwords import hash_password
from app.services.rbac import initialize_rbac


def _valid_password(password: str, username: str) -> bool:
    if len(password) < 14 or len(password) > 128 or username.casefold() in password.casefold():
        return False
    classes = sum(bool(pattern.search(password)) for pattern in (
        re.compile(r"[a-z]"), re.compile(r"[A-Z]"), re.compile(r"\d"), re.compile(r"[^A-Za-z0-9]"),
    ))
    return classes >= 3


def bootstrap_admin(username: str, display_name: str, password: str) -> None:
    normalized = username.strip().casefold()
    if not re.fullmatch(r"[a-z0-9_.-]{3,64}", normalized):
        raise ValueError("Nom d'utilisateur invalide.")
    if not display_name.strip() or len(display_name) > 128:
        raise ValueError("Nom d'affichage invalide.")
    if not _valid_password(password, normalized):
        raise ValueError("Le mot de passe doit avoir 14 caractères et utiliser au moins trois catégories.")

    created_user_id = None
    with SessionLocal.begin() as db:
        admin_role = db.scalar(select(Role).where(Role.name == "admin").with_for_update())
        if admin_role is not None:
            existing_admin = db.scalar(
                select(func.count(User.id)).join(User.roles).where(Role.name == "admin")
            )
            if existing_admin:
                raise RuntimeError("Le bootstrap administrateur a déjà été effectué.")
        initialize_rbac(db)
        admin_role = db.scalar(select(Role).where(Role.name == "admin").with_for_update())
        user = User(
            username=normalized,
            display_name=display_name.strip(),
            password_hash=hash_password(password),
            is_active=True,
            roles=[admin_role],
        )
        db.add(user)
        db.flush()
        created_user_id = str(user.id)
    security_event("user_created", created_user_id)


def main() -> int:
    username = input("Nom d'utilisateur administrateur: ").strip()
    display_name = input("Nom d'affichage: ").strip()
    password = getpass.getpass("Mot de passe (non affiché): ")
    confirmation = getpass.getpass("Confirmer le mot de passe: ")
    if not secrets.compare_digest(password.encode("utf-8"), confirmation.encode("utf-8")):
        print("Les mots de passe ne correspondent pas.", file=sys.stderr)
        return 2
    try:
        bootstrap_admin(username, display_name, password)
    except (ValueError, RuntimeError, SQLAlchemyError):
        print("Bootstrap impossible. Vérifiez l'unicité du compte et la configuration.", file=sys.stderr)
        return 1
    print("Administrateur initial créé.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
