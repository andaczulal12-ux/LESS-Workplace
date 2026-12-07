from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator
)


class EmailAIAnalysis(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True
    )

    summary: list[str] = Field(
        min_length=3,
        max_length=3
    )

    priority: Literal[
        "low",
        "normal",
        "high",
        "urgent"
    ]

    department: Literal[
        "IT",
        "Sales",
        "Human Resources",
        "Management",
        "Unassigned"
    ]

    @field_validator("summary")
    @classmethod
    def validate_summary(
        cls,
        value: list[str]
    ) -> list[str]:

        cleaned_summary = []

        for sentence in value:

            sentence = sentence.strip()

            if not sentence:
                raise ValueError(
                    "Summary cannot contain empty sentences."
                )

            if len(sentence) > 500:
                raise ValueError(
                    "Summary sentence is too long."
                )

            cleaned_summary.append(sentence)

        return cleaned_summary