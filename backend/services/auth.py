import base64
import hashlib
import hmac
import json
import re
import secrets
import time

from fastapi import Cookie, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from configs.database import get_db
from configs.settings import (
    AUTH_COOKIE_MAX_AGE_SECONDS,
    AUTH_COOKIE_NAME,
    AUTH_COOKIE_SECURE,
    AUTH_SECRET,
)
from models import User

PASSWORD_ITERATIONS = 260_000
PASSWORD_SALT_BYTES = 16
EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def normalize_email(email: str) -> str:
    return email.strip().lower()


def validate_email(email: str) -> bool:
    return bool(EMAIL_REGEX.fullmatch(email))


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(value: str) -> bytes:
    padding = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(f"{value}{padding}")


def is_password_hash(encoded: str) -> bool:
    return encoded.startswith("pbkdf2_sha256$")


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(PASSWORD_SALT_BYTES)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PASSWORD_ITERATIONS,
    )
    return (
        f"pbkdf2_sha256${PASSWORD_ITERATIONS}"
        f"${_b64url_encode(salt)}${_b64url_encode(digest)}"
    )


def verify_password(password: str, encoded: str) -> bool:
    try:
        algorithm, raw_iterations, salt_b64, digest_b64 = encoded.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        iterations = int(raw_iterations)
        salt = _b64url_decode(salt_b64)
        expected_digest = _b64url_decode(digest_b64)
    except (ValueError, TypeError):
        return False

    computed_digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        iterations,
    )
    return hmac.compare_digest(computed_digest, expected_digest)


def verify_user_password(user: User, password: str) -> bool:
    if is_password_hash(user.password):
        return verify_password(password, user.password)

    # Legacy dev placeholders from older seeds.
    if user.password in {"hashed_password_1", "hashed_password_2"}:
        return password == "password123"

    return hmac.compare_digest(user.password, password)


def create_session_token(user_id: int) -> str:
    payload = {
        "uid": user_id,
        "exp": int(time.time()) + AUTH_COOKIE_MAX_AGE_SECONDS,
    }
    payload_segment = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signature = hmac.new(
        AUTH_SECRET.encode("utf-8"),
        payload_segment.encode("utf-8"),
        hashlib.sha256,
    ).digest()
    return f"{payload_segment}.{_b64url_encode(signature)}"


def parse_session_token(token: str) -> int | None:
    try:
        payload_segment, signature_segment = token.split(".", 1)
    except ValueError:
        return None

    expected_signature = hmac.new(
        AUTH_SECRET.encode("utf-8"),
        payload_segment.encode("utf-8"),
        hashlib.sha256,
    ).digest()
    signature = _b64url_decode(signature_segment)
    if not hmac.compare_digest(signature, expected_signature):
        return None

    try:
        payload = json.loads(_b64url_decode(payload_segment).decode("utf-8"))
        user_id = int(payload["uid"])
        expires_at = int(payload["exp"])
    except (KeyError, ValueError, TypeError, json.JSONDecodeError):
        return None

    if user_id <= 0 or expires_at < int(time.time()):
        return None

    return user_id


def set_auth_cookie(response: Response, user_id: int) -> None:
    response.set_cookie(
        key=AUTH_COOKIE_NAME,
        value=create_session_token(user_id),
        httponly=True,
        secure=AUTH_COOKIE_SECURE,
        samesite="lax",
        max_age=AUTH_COOKIE_MAX_AGE_SECONDS,
        path="/",
    )


def clear_auth_cookie(response: Response) -> None:
    response.delete_cookie(
        key=AUTH_COOKIE_NAME,
        path="/",
        httponly=True,
        secure=AUTH_COOKIE_SECURE,
        samesite="lax",
    )


def get_current_user(
    session_token: str | None = Cookie(default=None, alias=AUTH_COOKIE_NAME),
    db: Session = Depends(get_db),
) -> User:
    if not session_token:
        raise HTTPException(status_code=401, detail="Non connecté.")

    user_id = parse_session_token(session_token)
    if user_id is None:
        raise HTTPException(status_code=401, detail="Non connecté.")

    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(status_code=401, detail="Non connecté.")

    return user


def ensure_auth_compatibility(db: Session) -> None:
    changed = False
    users = db.query(User).all()
    for user in users:
        if is_password_hash(user.password):
            continue

        if user.password in {"hashed_password_1", "hashed_password_2"}:
            user.password = hash_password("password123")
            changed = True
            continue

        if user.password:
            user.password = hash_password(user.password)
            changed = True

    if changed:
        db.commit()
