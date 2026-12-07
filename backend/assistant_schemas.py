from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator
)


class AssistantIntent(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True
    )

    intent: Literal[
        "find_employee",
        "find_document",
        "get_working_hours",
        "get_earnings",
        "navigate",
        "general_help",
        "unsupported"
    ]

    search_query: str = Field(
        default="",
        max_length=200
    )

    period: Literal[
        "today",
        "this_month",
        "specific_month",
        "none"
    ] = "none"

    year: int | None = Field(
        default=None,
        ge=1900,
        le=9998
    )

    month: int | None = Field(
        default=None,
        ge=1,
        le=12
    )

    target: Literal[
        "dashboard",
        "people",
        "organization",
        "messages",
        "inbox",
        "time",
        "documents",
        "profile",
        "none"
    ] = "none"

    @field_validator("search_query")
    @classmethod
    def clean_search_query(cls, value):

        return value.strip()


class AssistantRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True
    )

    message: str = Field(
        min_length=1,
        max_length=2000
    )

    @field_validator("message")
    @classmethod
    def validate_message(cls, value):

        value = value.strip()

        if not value:
            raise ValueError(
                "Message cannot be empty."
            )

        return value