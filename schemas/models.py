from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field, field_validator, model_validator

class Environment(str, Enum):
    production="production"; uat="uat"; development="development"; unknown="unknown"
class Severity(str, Enum):
    SEV1="SEV1"; SEV2="SEV2"; SEV3="SEV3"; SEV4="SEV4"
class Priority(str, Enum):
    P1="P1"; P2="P2"; P3="P3"; P4="P4"
class Category(str, Enum):
    application="application"; infrastructure="infrastructure"; database="database"; network="network"; security="security"; unknown="unknown"

class ExtractorInput(BaseModel):
    ticket_id: str = Field(pattern=r"^INC-[0-9]{4,10}$")
    raw_description: str = Field(min_length=20, max_length=10000)
    channel: str = Field(default="email", min_length=2, max_length=30)

class ExtractedIncident(BaseModel):
    incident_id: str
    application: str = Field(min_length=1, max_length=100)
    environment: Environment
    error_message: Optional[str] = Field(default=None, max_length=1000)
    affected_users: int = Field(ge=0, le=10000000)
    business_impact: str = Field(min_length=10, max_length=2000)
    timestamp: Optional[str] = None
    troubleshooting_done: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)

class ClassifierInput(BaseModel):
    incident: ExtractedIncident

class Classification(BaseModel):
    category: Category
    severity: Severity
    priority: Priority
    assignment_group: str = Field(min_length=3, max_length=100)
    confidence: float = Field(ge=0, le=1)
    rationale: str = Field(min_length=20, max_length=1000)

    @model_validator(mode="after")
    def coherent_priority(self):
        if self.severity == Severity.SEV1 and self.priority not in (Priority.P1, Priority.P2):
            raise ValueError("SEV1 incidents must be P1 or P2")
        if self.severity == Severity.SEV4 and self.priority == Priority.P1:
            raise ValueError("SEV4 incidents cannot be P1")
        return self

class ValidatorInput(BaseModel):
    incident: ExtractedIncident
    classification: Classification

class TechnicalValidation(BaseModel):
    mandatory_fields_present: bool
    missing_information: list[str]
    escalation_required: bool
    escalation_team: str = Field(min_length=3, max_length=100)
    safe_troubleshooting_steps: list[str] = Field(min_length=1, max_length=20)
    unsupported_assumptions: list[str] = Field(default_factory=list)

class RCAInput(BaseModel):
    incident: ExtractedIncident
    classification: Classification
    validation: TechnicalValidation

class RCAReport(BaseModel):
    summary: str = Field(min_length=20, max_length=2000)
    symptoms: list[str] = Field(min_length=1)
    root_cause_confirmed: bool
    root_cause: Optional[str] = Field(default=None, max_length=2000)
    business_impact: str = Field(min_length=10, max_length=2000)
    corrective_action: str = Field(min_length=10, max_length=2000)
    preventive_action: str = Field(min_length=10, max_length=2000)

    @model_validator(mode="after")
    def root_cause_evidence_rule(self):
        if self.root_cause_confirmed and not self.root_cause:
            raise ValueError("Confirmed root cause requires supporting evidence")
        return self
