"""Structured contracts for public data and agent handoffs."""
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict

class Facility(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ccn: str = Field(pattern=r"^\d{6}$")
    name: str
    address: str
    city: str
    county: Literal["Multnomah", "Washington", "Clackamas"]
    state: Literal["OR"]
    phone: str
    provider_type: str
    processing_date: str

class Snapshot(BaseModel):
    source_url: str
    archive_url: str
    archive_member: str
    retrieved_at: str
    facilities: list[Facility]

class WebSearchItem(BaseModel):
    query: str
    reason: str

class WebSearchPlan(BaseModel):
    searches: list[WebSearchItem] = Field(min_length=1, max_length=2)

class Finding(BaseModel):
    ccn: str
    topic: Literal["Physical therapy", "Occupational therapy", "Speech therapy", "Wound care"]
    summary: str
    source_url: str

class SearchFindings(BaseModel):
    findings: list[Finding]

class ReportData(BaseModel):
    findings: list[Finding]

class ResearchResult(BaseModel):
    report: ReportData
    source_urls: list[str]
    warnings: list[str]
    model_requests: int
    input_tokens: int
    output_tokens: int
