import hashlib
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from app.core.config import settings

_ph = PasswordHasher()

# Patrones simples para detectar PII evidente antes de enviar consultas a LLMs gratuitos
_PII_PATTERNS = [
    re.compile(r"\b\d{6,12}\b"),  # Posibles cédulas, NITs o teléfonos
    re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
]


def hash_password(password: str) -> str:
    """Genera un hash Argon2id seguro para almacenamiento de contraseñas."""
    return _ph.hash(password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verifica una contraseña en texto plano contra su hash Argon2id."""
    try:
        return _ph.verify(password_hash, plain_password)
    except VerifyMismatchError:
        return False


def hash_token(raw_token: str) -> str:
    """Hash SHA-256 para tokens opacos (refresh, verificación, reset) en base de datos."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def generate_opaque_token() -> str:
    """Genera un token criptográficamente seguro para flujos de sesión/verificación."""
    return secrets.token_urlsafe(32)


def create_access_token(subject: str, role: str, session_id: str) -> str:
    """Crea un JWT de acceso de corta duración."""
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": subject,
        "role": role,
        "sid": session_id,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.access_token_expire_minutes)).timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict[str, Any]:
    """Decodifica y valida un JWT de acceso."""
    payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
    if payload.get("type") != "access":
        raise jwt.InvalidTokenError("Tipo de token inválido")
    return payload


def contains_obvious_pii(text: str) -> bool:
    """Detecta patrones evidentes de PII (cédulas, teléfonos, correos) para proteger consultas gratuitas."""
    return any(pattern.search(text) for pattern in _PII_PATTERNS)
