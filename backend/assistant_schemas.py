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
        "earnings",
        "search_button",
        "notifications_button",
        "profile_button",
        "clock_in_button",
        "clock_out_button",
        "start_break_button",
        "end_break_button",
        "change_password_button",
        "edit_name_button",
        "dark_mode_button",
        "light_mode_button",
        "logout_button",
        "send_message_button",
        "attach_file_button",
        "new_chat_button",
        "upload_document_button",
        "profile_photo_button",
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
