from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    field_validator,
)

Language = Literal["en", "hi"]
Text = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=10000)
]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class MessageIn(Input):
    text: Text
    language: Language = "en"
    unknown_sender: bool = False


class URLIn(Input):
    url: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=3, max_length=2048)
    ]
    language: Language = "en"


class Login(Input):
    email: EmailStr
    password: str = Field(min_length=12, max_length=72)

    @field_validator("password")
    @classmethod
    def bcrypt_limit(cls, value):
        if len(value.encode("utf8")) > 72:
            raise ValueError("Password must use at most 72 UTF-8 bytes")
        return value


class Register(Login):
    name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)
    ]


class Refresh(Input):
    refresh_token: str = Field(min_length=20, max_length=2048)


class Proof(Input):
    token: str = Field(min_length=20, max_length=2048)
    text: Text


class FeedbackIn(Proof):
    correct: bool


class Moderation(Input):
    status: Literal["approved", "rejected", "pending"]
