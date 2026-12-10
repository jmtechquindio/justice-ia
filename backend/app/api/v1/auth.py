from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.deps import get_current_user, require_roles
from app.core.security import (
    create_access_token,
    generate_opaque_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.db.session import get_db
from app.models.auth import AuditEvent, AuthActionToken, User, UserSession
from app.schemas.auth import (
    LoginRequest,
    PasswordResetConfirmRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserProfileResponse,
    VerifyEmailRequest,
)

router = APIRouter(prefix="/auth", tags=["auth"])


async def _audit(db: AsyncSession, actor_id: str | None, event_type: str, outcome: str, detail: str) -> None:
    db.add(AuditEvent(actor_user_id=actor_id, event_type=event_type, outcome=outcome, detail=detail))
    await db.commit()


async def _issue_session(db: AsyncSession, user: User) -> TokenResponse:
    raw_refresh = generate_opaque_token()
    session = UserSession(
        user_id=user.id,
        refresh_token_hash=hash_token(raw_refresh),
        expires_at=datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days),
    )
    db.add(session)
    await db.flush()
    access = create_access_token(subject=user.id, role=user.role, session_id=session.id)
    await db.commit()
    return TokenResponse(access_token=access, refresh_token=raw_refresh, role=user.role)


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest, db: AsyncSession = Depends(get_db)) -> dict[str, str]:
    """Registra un ciudadano validando consentimiento explícito de Ley 1581 de 2012."""
    if not payload.consent_accepted:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Debe aceptar la política de tratamiento de datos (Ley 1581 de 2012).",
        )

    existing = await db.execute(select(User).where(User.email == payload.email.lower()))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Correo ya registrado")

    user = User(
        email=payload.email.lower(),
        password_hash=hash_password(payload.password),
        role="USER",
        consent_version=payload.consent_version,
    )
    db.add(user)
    await db.flush()

    raw_verify = generate_opaque_token()
    db.add(
        AuthActionToken(
            user_id=user.id,
            purpose="EMAIL_VERIFY",
            token_hash=hash_token(raw_verify),
            expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
        )
    )
    await db.commit()
    await _audit(db, user.id, "AUTH_REGISTER", "SUCCESS", "Registro ciudadano completado")

    resp: dict[str, str] = {"message": "Usuario registrado. Verifica tu correo electrónico."}
    if settings.app_env == "dev":
        resp["dev_verification_token"] = raw_verify
    return resp


@router.post("/verify-email")
async def verify_email(payload: VerifyEmailRequest, db: AsyncSession = Depends(get_db)) -> dict[str, str]:
    """Confirma el correo electrónico mediante token de un solo uso."""
    token_hash = hash_token(payload.token)
    res = await db.execute(
        select(AuthActionToken).where(
            AuthActionToken.token_hash == token_hash,
            AuthActionToken.purpose == "EMAIL_VERIFY",
        )
    )
    action = res.scalar_one_or_none()
    now = datetime.now(timezone.utc)
    if not action or action.used_at is not None or action.expires_at.replace(tzinfo=timezone.utc) <= now:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Token de verificación inválido o expirado")

    action.used_at = now
    await db.execute(update(User).where(User.id == action.user_id).values(email_verified_at=now))
    await db.commit()
    await _audit(db, action.user_id, "AUTH_VERIFY_EMAIL", "SUCCESS", "Correo verificado")
    return {"message": "Correo verificado correctamente."}


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    """Inicia sesión verificando hash Argon2id y estado de cuenta."""
    res = await db.execute(
        select(User).where(User.email == payload.email.lower(), User.deleted_at.is_(None), User.is_active.is_(True))
    )
    user = res.scalar_one_or_none()
    if not user or not user.password_hash or not verify_password(payload.password, user.password_hash):
        await _audit(db, user.id if user else None, "AUTH_LOGIN", "DENIED", "Credenciales inválidas")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Credenciales inválidas")

    tokens = await _issue_session(db, user)
    await _audit(db, user.id, "AUTH_LOGIN", "SUCCESS", "Inicio de sesión exitoso")
    return tokens


@router.post("/refresh", response_model=TokenResponse)
async def refresh(payload: RefreshRequest, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    """Rota el refresh token y emite nuevo JWT de acceso."""
    r_hash = hash_token(payload.refresh_token)
    res = await db.execute(select(UserSession).where(UserSession.refresh_token_hash == r_hash))
    session = res.scalar_one_or_none()
    now = datetime.now(timezone.utc)
    if not session or session.revoked_at is not None or session.expires_at.replace(tzinfo=timezone.utc) <= now:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token inválido o revocado")

    user_res = await db.execute(select(User).where(User.id == session.user_id, User.deleted_at.is_(None)))
    user = user_res.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Usuario no disponible")

    session.revoked_at = now
    await db.commit()
    return await _issue_session(db, user)


@router.post("/logout")
async def logout(
    payload: RefreshRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Revoca la sesión asociada al refresh token."""
    r_hash = hash_token(payload.refresh_token)
    await db.execute(
        update(UserSession)
        .where(UserSession.refresh_token_hash == r_hash, UserSession.user_id == current_user.id)
        .values(revoked_at=datetime.now(timezone.utc))
    )
    await db.commit()
    await _audit(db, current_user.id, "AUTH_LOGOUT", "SUCCESS", "Sesión cerrada")
    return {"message": "Sesión cerrada."}


@router.post("/revoke-all")
async def revoke_all_sessions(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Revoca todas las sesiones activas del usuario."""
    await db.execute(
        update(UserSession)
        .where(UserSession.user_id == current_user.id, UserSession.revoked_at.is_(None))
        .values(revoked_at=datetime.now(timezone.utc))
    )
    await db.commit()
    await _audit(db, current_user.id, "AUTH_REVOKE_ALL", "SUCCESS", "Todas las sesiones revocadas")
    return {"message": "Todas las sesiones fueron revocadas."}


@router.post("/password-reset/confirm")
async def password_reset_confirm(payload: PasswordResetConfirmRequest, db: AsyncSession = Depends(get_db)) -> dict[str, str]:
    """Completa recuperación de contraseña y revoca sesiones previas."""
    t_hash = hash_token(payload.token)
    res = await db.execute(
        select(AuthActionToken).where(AuthActionToken.token_hash == t_hash, AuthActionToken.purpose == "PASSWORD_RESET")
    )
    action = res.scalar_one_or_none()
    now = datetime.now(timezone.utc)
    if not action or action.used_at is not None or action.expires_at.replace(tzinfo=timezone.utc) <= now:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Token de recuperación inválido")

    action.used_at = now
    await db.execute(update(User).where(User.id == action.user_id).values(password_hash=hash_password(payload.new_password)))
    await db.execute(update(UserSession).where(UserSession.user_id == action.user_id).values(revoked_at=now))
    await db.commit()
    await _audit(db, action.user_id, "AUTH_PASSWORD_RESET", "SUCCESS", "Contraseña actualizada y sesiones revocadas")
    return {"message": "Contraseña actualizada."}


@router.get("/me", response_model=UserProfileResponse)
async def get_me(current_user: User = Depends(get_current_user)) -> UserProfileResponse:
    return UserProfileResponse(
        id=current_user.id,
        email=current_user.email,
        role=current_user.role,
        email_verified_at=current_user.email_verified_at,
        consent_version=current_user.consent_version,
        consent_accepted_at=current_user.consent_accepted_at,
    )


@router.delete("/me")
async def delete_me(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict[str, str]:
    """Supresión lógica de cuenta (derecho de supresión Ley 1581 de 2012) y revocación de sesiones."""
    now = datetime.now(timezone.utc)
    await db.execute(update(User).where(User.id == current_user.id).values(deleted_at=now, is_active=False))
    await db.execute(update(UserSession).where(UserSession.user_id == current_user.id).values(revoked_at=now))
    await db.commit()
    await _audit(db, current_user.id, "USER_DELETE", "SUCCESS", "Cuenta desactivada por el titular")
    return {"message": "Cuenta marcada para supresión y sesiones revocadas."}


@router.get("/admin-check")
async def admin_check(admin_user: User = Depends(require_roles("ADMIN"))) -> dict[str, str]:
    """Endpoint de verificación RBAC de menor privilegio."""
    return {"status": "authorized", "role": admin_user.role}
