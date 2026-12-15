import argparse
from getpass import getpass

import bcrypt
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from .db import Base, Session, engine
from .models import User
from .schemas import Register


def provision_moderator(email, password, name="ScamShield Moderator"):
    try:
        payload = Register(email=email, name=name, password=password)
    except ValidationError:
        raise ValueError(
            "Provide a valid moderator email, name and password."
        ) from None

    with Session() as database:
        user = database.scalar(
            select(User).where(User.email == payload.email.casefold())
        )
        if user is None:
            user = User(
                name=payload.name,
                email=payload.email.casefold(),
                password_hash=bcrypt.hashpw(
                    payload.password.encode(), bcrypt.gensalt()
                ).decode(),
                admin=True,
            )
            database.add(user)
            try:
                database.commit()
                return
            except IntegrityError:
                database.rollback()
                user = database.scalar(
                    select(User).where(User.email == payload.email.casefold())
                )

        if (
            not user
            or not user.admin
            or not bcrypt.checkpw(
                payload.password.encode(), user.password_hash.encode()
            )
        ):
            raise ValueError("This email is already assigned to a different account.")


def main():
    parser = argparse.ArgumentParser(description="Create a moderator account")
    parser.add_argument("email")
    parser.add_argument("--name", default="ScamShield Moderator")
    args = parser.parse_args()
    password = getpass("New admin password: ")
    if password != getpass("Confirm password: "):
        parser.error("Passwords differ")
    Base.metadata.create_all(engine)
    try:
        provision_moderator(args.email, password, args.name)
    except ValueError as error:
        parser.error(str(error))
    print("Moderator ready. Sign in at /login.")


if __name__ == "__main__":
    main()
