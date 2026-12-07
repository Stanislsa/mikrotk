from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import NetworkAccessProfile, RadiusAccounting, User, UserNetworkAssignment
from app.schemas.network import (
    NetworkAccessProfileCreate,
    NetworkAccessProfileUpdate,
    RadiusAccountingCreate,
    RadiusAccountingUpdate,
    UserNetworkAssignmentCreate,
    UserNetworkAssignmentUpdate,
)


class NetworkProfileService:
    """Service pour la gestion des profils d'accès réseau."""

    @staticmethod
    def create_profile(db: Session, data: NetworkAccessProfileCreate) -> NetworkAccessProfile:
        profile = NetworkAccessProfile(**data.model_dump())
        db.add(profile)
        db.commit()
        db.refresh(profile)
        return profile

    @staticmethod
    def get_profile(db: Session, profile_id: UUID) -> NetworkAccessProfile | None:
        return db.get(NetworkAccessProfile, profile_id)

    @staticmethod
    def list_profiles(db: Session, active_only: bool = False) -> list[NetworkAccessProfile]:
        query = select(NetworkAccessProfile)
        if active_only:
            query = query.where(NetworkAccessProfile.is_active == True)
        return list(db.scalars(query).all())

    @staticmethod
    def update_profile(db: Session, profile_id: UUID, data: NetworkAccessProfileUpdate) -> NetworkAccessProfile | None:
        profile = db.get(NetworkAccessProfile, profile_id)
        if profile is None:
            return None
        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(profile, field, value)
        db.commit()
        db.refresh(profile)
        return profile

    @staticmethod
    def delete_profile(db: Session, profile_id: UUID) -> bool:
        profile = db.get(NetworkAccessProfile, profile_id)
        if profile is None:
            return False
        db.delete(profile)
        db.commit()
        return True


class NetworkAssignmentService:
    """Service pour la gestion des affectations réseau aux utilisateurs."""

    @staticmethod
    def create_assignment(db: Session, data: UserNetworkAssignmentCreate) -> UserNetworkAssignment:
        assignment = UserNetworkAssignment(**data.model_dump())
        db.add(assignment)
        db.commit()
        db.refresh(assignment)
        return assignment

    @staticmethod
    def get_active_assignment(db: Session, user_id: UUID, at: datetime | None = None) -> UserNetworkAssignment | None:
        """Récupère l'affectation active pour un utilisateur à un instant donné."""
        moment = at or datetime.now(timezone.utc)
        return db.scalar(
            select(UserNetworkAssignment)
            .where(UserNetworkAssignment.user_id == user_id)
            .where(UserNetworkAssignment.is_active == True)
            .where(UserNetworkAssignment.starts_at <= moment)
            .where((UserNetworkAssignment.ends_at == None) | (UserNetworkAssignment.ends_at > moment))
        )

    @staticmethod
    def list_assignments(db: Session, user_id: UUID | None = None) -> list[UserNetworkAssignment]:
        query = select(UserNetworkAssignment)
        if user_id is not None:
            query = query.where(UserNetworkAssignment.user_id == user_id)
        return list(db.scalars(query).all())

    @staticmethod
    def update_assignment(db: Session, assignment_id: UUID, data: UserNetworkAssignmentUpdate) -> UserNetworkAssignment | None:
        assignment = db.get(UserNetworkAssignment, assignment_id)
        if assignment is None:
            return None
        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(assignment, field, value)
        db.commit()
        db.refresh(assignment)
        return assignment

    @staticmethod
    def delete_assignment(db: Session, assignment_id: UUID) -> bool:
        assignment = db.get(UserNetworkAssignment, assignment_id)
        if assignment is None:
            return False
        db.delete(assignment)
        db.commit()
        return True


class RadiusAccountingService:
    """Service pour la gestion des événements RADIUS Accounting."""

    @staticmethod
    def process_accounting_event(
        db: Session,
        event_type: str,
        data: RadiusAccountingCreate,
    ) -> RadiusAccounting:
        """Traite un événement Accounting de manière idempotente."""
        # Lookup user_id depuis username si fourni
        if data.username and not data.user_id:
            from app.models import User
            from sqlalchemy import select
            user = db.scalar(select(User).where(User.username == data.username.lower()))
            if user:
                data.user_id = user.id

        # Recherche d'une session existante avec (radius_session_id, nas_identifier)
        existing = db.scalar(
            select(RadiusAccounting)
            .where(RadiusAccounting.radius_session_id == data.radius_session_id)
            .where(RadiusAccounting.nas_identifier == data.nas_identifier)
        )

        if existing is None:
            # Création d'une nouvelle session (événement Start)
            accounting = RadiusAccounting(**data.model_dump())
            db.add(accounting)
            db.commit()
            db.refresh(accounting)
            return accounting

        # Vérification de cohérence temporelle : rejeter les événements anciens
        # Un événement ne doit pas être antérieur à l'état actuel de la session
        if data.event_timestamp < existing.event_timestamp:
            # Événement rétroactif : ignorer silencieusement (idempotence)
            logger.warning(
                f"Événement rétroactif ignoré: session={data.radius_session_id}, "
                f"event_ts={data.event_timestamp}, existing_ts={existing.event_timestamp}"
            )
            return existing

        # Si la session est déjà terminée, rejeter tout sauf un Stop avec timestamp plus récent
        if existing.session_stop_time is not None:
            if event_type != "Stop":
                # Session terminée : ignorer Interim-Update tardifs
                logger.warning(
                    f"Interim-Update ignoré sur session terminée: session={data.radius_session_id}"
                )
                return existing
            # Stop sur session déjà terminée : accepter seulement si plus récent
            if data.session_stop_time and data.session_stop_time <= existing.session_stop_time:
                # Stop ancien ou identique : ignorer
                return existing

        # Mise à jour de la session existante
        # Ne pas écraser une fin de session par un ancien événement Interim-Update
        if event_type == "Stop" or (existing.session_stop_time is None and data.session_stop_time is not None):
            if data.session_stop_time is not None:
                existing.session_stop_time = data.session_stop_time
            if data.acct_session_time is not None:
                existing.acct_session_time = data.acct_session_time
            if data.terminate_cause is not None:
                existing.terminate_cause = data.terminate_cause

        # Mise à jour des compteurs d'octets (seulement si session non terminée et timestamp plus récent)
        if existing.session_stop_time is None:
            if data.input_octets is not None:
                existing.input_octets = data.input_octets
            if data.output_octets is not None:
                existing.output_octets = data.output_octets
            if data.input_gigawords is not None:
                existing.input_gigawords = data.input_gigawords
            if data.output_gigawords is not None:
                existing.output_gigawords = data.output_gigawords

        existing.event_timestamp = data.event_timestamp
        existing.updated_at = datetime.now(timezone.utc)

        db.commit()
        db.refresh(existing)
        return existing

    @staticmethod
    def get_accounting_session(db: Session, radius_session_id: str) -> RadiusAccounting | None:
        return db.scalar(
            select(RadiusAccounting).where(RadiusAccounting.radius_session_id == radius_session_id)
        )

    @staticmethod
    def list_user_sessions(db: Session, user_id: UUID) -> list[RadiusAccounting]:
        return list(
            db.scalars(
                select(RadiusAccounting)
                .where(RadiusAccounting.user_id == user_id)
                .order_by(RadiusAccounting.session_start_time.desc())
            ).all()
        )


class RadiusAuthenticationService:
    """Service pour l'authentification RADIUS via API interne."""

    @staticmethod
    def authenticate_user(
        db: Session,
        username: str,
        password: str,
        calling_station_id: str | None = None,
    ) -> tuple[bool, str, User | None, NetworkAccessProfile | None]:
        """
        Authentifie un utilisateur pour RADIUS.
        
        Retourne (authenticated, reason_code, user, network_profile)
        """
        from app.security.passwords import verify_password

        # Recherche de l'utilisateur
        user = db.scalar(select(User).where(User.username == username.lower()))
        if user is None:
            return False, "invalid_credentials", None, None

        # Vérification du mot de passe
        if not verify_password(password, user.password_hash):
            return False, "invalid_credentials", None, None

        # Vérification du statut du compte
        if not user.is_active:
            return False, "account_inactive", user, None

        if user.suspended_at is not None:
            return False, "account_suspended", user, None

        # Vérification de la catégorie (seules certaines catégories peuvent accéder au réseau)
        if user.category not in ("student", "teacher", "staff"):
            return False, "category_not_authorized", user, None

        # Vérification de l'affectation réseau active
        assignment = NetworkAssignmentService.get_active_assignment(db, user.id)
        if assignment is None:
            return False, "no_network_assignment", user, None

        # Récupération du profil réseau
        profile = NetworkProfileService.get_profile(db, assignment.network_profile_id)
        if profile is None or not profile.is_active:
            return False, "network_profile_inactive", user, None

        # Vérification des contraintes temporelles
        now = datetime.now(timezone.utc)
        if assignment.starts_at > now:
            return False, "assignment_not_started", user, None

        if assignment.ends_at is not None and assignment.ends_at <= now:
            return False, "assignment_expired", user, None

        return True, "authenticated", user, profile
