from enum import Enum
from datetime import date
from typing import Optional
from pydantic import BaseModel
from pydantic import BaseModel, Field, field_validator


class Document(BaseModel):
    doc_type: str                      # tax_certificate | bank_proof | incorporation_cert
    filename: str
    name_on_document: Optional[str] = None
    expiry_date: Optional[date] = None

class VendorSubmission(BaseModel):
    submission_id: str

    company_name: Optional[str] = None
    country: Optional[str] = None
    registration_number: Optional[str] = None
    tax_id: Optional[str] = None

    contact_name: Optional[str] = None
    contact_email: Optional[str] = None

    bank_name: Optional[str] = None
    bank_country: Optional[str] = None
    account_holder_name: Optional[str] = None
    account_number: Optional[str] = None
    iban: Optional[str] = None
    ifsc: Optional[str] = None
    routing_number: Optional[str] = None

    documents: list[Document] = Field(default_factory=list)

    @field_validator("*", mode="before")
    @classmethod
    def blank_to_none(cls, v):
        if isinstance(v, str):
            v = v.strip()
            return v if v else None
        return v
    
class Outcome(str, Enum):
    PASS = "pass"
    PENDING = "pending"
    FAIL = "fail"
    SKIP = "skip"

class Status(str, Enum):
    APPROVED = "approved"
    PENDING = "pending"
    REJECTED = "rejected"

class RuleResult(BaseModel):
    rule_id: str
    outcome: Outcome
    message: str
    fields: list[str] = []
    action_needed: Optional[str] = None
    llm_assisted: bool = False

class Decision(BaseModel):
    submission_id: str
    status: Status
    summary: str
    results: list[RuleResult]
    actions_needed: list[str]
    vendor_message: Optional[str] = None