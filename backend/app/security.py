import hashlib
from datetime import timedelta
from typing import Annotated
from uuid import uuid4

import bcrypt
from jose import JWTError, jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .config import settings
from .db import db
from .models import LoginSession, User, now

bearer = HTTPBearer(auto_error=False)
DB = Annotated[Session, Depends(db)]
DUMMY_PASSWORD_HASH = bcrypt.hashpw(b"scamshield-timing-sentinel", bcrypt.gensalt())


def encode(kind, lifetime, **claims):
    return jwt.encode(
        {**claims, "kind": kind, "exp": now() + lifetime, "iss": "scamshield"},
        settings().jwt_secret,
        algorithm="HS256",
    )


def decode(token, kind):
    try:
        claims = jwt.decode(
            token,
            settings().jwt_secret,
            algorithms=["HS256"],
            issuer="scamshield",
            options={"require": ["exp", "iss", "kind"]},
        )
        if claims["kind"] != kind:
            raise JWTError()
        return claims
    except JWTError as exc:
        raise HTTPException(401, "Invalid or expired token") from exc


def digest(data):
    return hashlib.sha256(data.encode("utf8")).hexdigest()


def issue(user_id, session_id, expires):
    remaining = expires - now()
    refresh = encode(
        "refresh", remaining, uid=user_id, sid=session_id, nonce=str(uuid4())
    )
    access = encode(
        "access", min(remaining, timedelta(minutes=15)), uid=user_id, sid=session_id
    )
    return {"access_token": access, "refresh_token": refresh, "token_type": "bearer"}


def optional_user(
    database: DB,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
):
    if credentials is None:
        return None
    claims = decode(credentials.credentials, "access")
    session = database.get(LoginSession, claims["sid"])
    if session is None or session.user_id != claims["uid"] or session.expires <= now():
        raise HTTPException(401, "Session expired")
    return database.get(User, session.user_id)


OptionalUser = Annotated[User | None, Depends(optional_user)]


def require_user(user: OptionalUser):
    if user is None:
        raise HTTPException(401, "Sign in to continue")
    return user


CurrentUser = Annotated[User, Depends(require_user)]


def require_admin(user: CurrentUser):
    if not user.admin:
        raise HTTPException(403, "Administrator access required")
    return user


Admin = Annotated[User, Depends(require_admin)]
