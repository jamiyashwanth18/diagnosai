"""Sign-in: an email and a password in, a bearer token out.

Part of the scaffold's test kit, so the seed script, the signed-in test client and the
smoke check have a real login from the first commit. The frontend and the API are on
different origins once deployed, so the token travels in the response body and comes back
as `Authorization: Bearer <token>`, never as a cookie.

JWT_SECRET_KEY signs the tokens. Without it (local runs, tests) a random key is made per
process, so tokens stop working on restart: fine anywhere except a deployed app, where the
platform always sets it.
"""

import os
import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated, Any
from uuid import uuid4

import bcrypt
import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api_model import ApiModel
from app.database import get_db
from app.models import User, UserSession

ADMIN_ROLE = "admin"
USER_ROLE = "user"
TOKEN_LIFETIME = timedelta(hours=12)
# How long a session may sit unused before it is treated as expired (AC-005, NFR-005).
# Every request that reaches `current_session` pushes this deadline back out, so activity
# keeps a session alive; configurable so a deployment or a test run can set its own.
SESSION_INACTIVITY_LIFETIME = timedelta(minutes=int(os.getenv("SESSION_INACTIVITY_MINUTES", "15")))

_ALGORITHM = "HS256"
_SECRET = os.getenv("JWT_SECRET_KEY") or secrets.token_urlsafe(32)
_bearer = HTTPBearer(auto_error=False)
# The users table may come from the approved data model, so its key is read, not assumed:
# an integer key is made by the database, a text key here.
_KEY_COLUMN = User.__mapper__.primary_key[0]
_KEY = User.__mapper__.get_property_by_column(_KEY_COLUMN).key

router = APIRouter(prefix="/auth", tags=["Auth"])


class LoginRequest(ApiModel):
    email: str
    password: str


class LoginResponse(ApiModel):
    # "token", not "access_token": one word reads the same in camelCase, and it is a name
    # the platform's smoke check looks for.
    token: str


class CurrentUser(ApiModel):
    id: str
    email: str
    role: str


class LogoutResponse(ApiModel):
    revoked: bool = True


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), hashed.encode())
    except ValueError:  # not a bcrypt hash
        return False


def find_user(session: Session, email: str) -> User | None:
    return session.scalars(select(User).where(User.email == email)).first()


def ensure_user(session: Session, *, email: str, password: str, role: str) -> bool:
    """Create the user unless one with this email exists. True when it was created."""
    if find_user(session, email) is not None:
        return False
    values: dict[str, Any] = {
        "email": email,
        "password_hash": hash_password(password),
        "role": role,
    }
    if _KEY_COLUMN.type.python_type is str:
        values[_KEY] = str(uuid4())
    session.add(User(**values))
    session.flush()
    return True


def issue_token(user: User, session: Session) -> str:
    """Issue a token and record the session it belongs to, so a logout can revoke it
    (AC-068, NFR-007): the token alone proves nothing once its session is revoked.
    """
    now = datetime.now(UTC)
    jti = str(uuid4())
    session.add(
        UserSession(
            id=str(uuid4()),
            jti=jti,
            user_id=str(getattr(user, _KEY)),
            revoked=False,
            created_at=now,
            # The inactivity deadline (AC-005): `current_session` pushes it out on every
            # request that reaches it, so it tracks the last activity, not the login time.
            expires_at=now + SESSION_INACTIVITY_LIFETIME,
        )
    )
    session.flush()
    session.commit()
    claims = {
        "sub": str(getattr(user, _KEY)),
        "role": user.role,
        "jti": jti,
        "iat": now,
        "exp": now + TOKEN_LIFETIME,
    }
    return jwt.encode(claims, _SECRET, algorithm=_ALGORITHM)


def _refused() -> HTTPException:
    return HTTPException(
        status.HTTP_401_UNAUTHORIZED,
        "Sign in first.",
        headers={"WWW-Authenticate": "Bearer"},
    )


def session_expired(user_session: UserSession, *, now: datetime) -> bool:
    """True once a session has sat unused past its inactivity deadline (AC-005)."""
    expires_at = user_session.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    return now > expires_at


def current_session(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    session: Annotated[Session, Depends(get_db)],
) -> UserSession:
    """The signed-in session: refused once it is revoked or expired, even with a token
    still valid on its face (AC-004, AC-005, TC-028).
    """
    if credentials is None:
        raise _refused()
    try:
        claims = jwt.decode(credentials.credentials, _SECRET, algorithms=[_ALGORITHM])
        jti = claims["jti"]
    except (jwt.PyJWTError, KeyError, TypeError, ValueError):
        raise _refused() from None
    user_session = session.scalars(select(UserSession).where(UserSession.jti == jti)).first()
    if user_session is None or user_session.revoked:
        raise _refused()
    now = datetime.now(UTC)
    if session_expired(user_session, now=now):
        raise _refused()
    # This request is activity: push the inactivity deadline back out (AC-005).
    user_session.expires_at = now + SESSION_INACTIVITY_LIFETIME
    session.flush()
    session.commit()
    return user_session


def current_user(
    user_session: Annotated[UserSession, Depends(current_session)],
    session: Annotated[Session, Depends(get_db)],
) -> User:
    """The signed-in user. Add `Depends(current_user)` to any route that needs one.

    Refused when the account has since been deactivated (AC-006), even though its
    session is still otherwise valid.
    """
    key = _KEY_COLUMN.type.python_type(user_session.user_id)
    user = session.get(User, key)
    if user is None or not user.is_active:
        raise _refused()
    return user


@router.post("/login")
def login(body: LoginRequest, session: Annotated[Session, Depends(get_db)]) -> LoginResponse:
    user = find_user(session, body.email.strip())
    if user is None or not verify_password(body.password, user.password_hash or ""):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong email or password.")
    return LoginResponse(token=issue_token(user, session))


@router.get("/me")
def me(user: Annotated[User, Depends(current_user)]) -> CurrentUser:
    return CurrentUser(id=str(getattr(user, _KEY)), email=user.email, role=user.role)


@router.post("/logout")
def logout(
    user_session: Annotated[UserSession, Depends(current_session)],
    session: Annotated[Session, Depends(get_db)],
) -> LogoutResponse:
    """Revoke the current session server-side (AC-068): its token is refused from here on."""
    user_session.revoked = True
    session.flush()
    session.commit()
    return LogoutResponse()
