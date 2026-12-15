from datetime import timedelta
from uuid import uuid4

import bcrypt
from fastapi import APIRouter, HTTPException
from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError

from ..models import LoginSession, User, now
from ..schemas import Login, Refresh, Register
from ..security import CurrentUser, DB, DUMMY_PASSWORD_HASH, decode, digest, issue

router = APIRouter(prefix="/auth", tags=["auth"])


def profile(user):
    return {"id": user.id, "name": user.name, "email": user.email, "admin": user.admin}


def start(database, user):
    sid, expires = str(uuid4()), now() + timedelta(days=7)
    tokens = issue(user.id, sid, expires)
    database.add(
        LoginSession(
            id=sid,
            user_id=user.id,
            digest=digest(tokens["refresh_token"]),
            expires=expires,
        )
    )
    database.commit()
    return {**tokens, "user": profile(user)}


@router.post("/register", status_code=201)
def register(payload: Register, database: DB):
    user = User(
        name=payload.name,
        email=payload.email.casefold(),
        password_hash=bcrypt.hashpw(
            payload.password.encode(), bcrypt.gensalt()
        ).decode(),
    )
    database.add(user)
    try:
        database.flush()
    except IntegrityError as exc:
        raise HTTPException(409, "An account already uses this email") from exc
    return start(database, user)


@router.post("/login")
def login(payload: Login, database: DB):
    user = database.scalar(select(User).where(User.email == payload.email.casefold()))
    password_hash = user.password_hash.encode() if user else DUMMY_PASSWORD_HASH
    valid = bcrypt.checkpw(payload.password.encode(), password_hash)
    if not valid or user is None:
        raise HTTPException(401, "Email or password is incorrect")
    database.execute(delete(LoginSession).where(LoginSession.expires < now()))
    return start(database, user)


@router.post("/refresh")
def refresh(payload: Refresh, database: DB):
    claims = decode(payload.refresh_token, "refresh")
    session = database.get(LoginSession, claims["sid"])
    if session is None or session.expires <= now() or session.user_id != claims["uid"]:
        raise HTTPException(401, "Session expired")
    tokens = issue(session.user_id, session.id, session.expires)
    updated = database.execute(
        update(LoginSession)
        .where(
            LoginSession.id == session.id,
            LoginSession.digest == digest(payload.refresh_token),
        )
        .values(digest=digest(tokens["refresh_token"]))
    )
    if updated.rowcount != 1:
        raise HTTPException(401, "Refresh token has already been used")
    user = database.get(User, session.user_id)
    database.commit()
    return {**tokens, "user": profile(user)}


@router.post("/logout", status_code=204)
def logout(payload: Refresh, database: DB):
    claims = decode(payload.refresh_token, "refresh")
    database.execute(
        delete(LoginSession).where(
            LoginSession.id == claims["sid"],
            LoginSession.digest == digest(payload.refresh_token),
        )
    )
    database.commit()


@router.get("/profile")
def me(user: CurrentUser):
    return profile(user)
