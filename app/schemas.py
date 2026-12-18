from typing import Literal

from pydantic import BaseModel, Field


class Metric(BaseModel):
    name: Literal["revenue", "users_customers", "funding_ask"]
    value: str = Field(description="Verbatim numeric value or 'not stated'")
    unit_currency: str | None = None
    slide_number: int | None = None
    context: str


class Evidence(BaseModel):
    slide_number: int
    quote: str


class Finding(BaseModel):
    category: Literal["revenue", "users_customers", "funding_ask"]
    explanation: str
    evidence: list[Evidence]


class Analysis(BaseModel):
    filename: str
    metrics: list[Metric]
    inconsistencies: list[Finding]

