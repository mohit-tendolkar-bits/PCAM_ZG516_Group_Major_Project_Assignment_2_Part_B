from pydantic import ValidationError
from schemas.models import ExtractorInput, Classification, Severity, Priority, RCAReport

def test_extractor_schema():
    value = ExtractorInput(ticket_id="INC-12345", raw_description="Synthetic issue with an unavailable payroll application")
    assert value.ticket_id == "INC-12345"

def test_sev1_priority_business_rule():
    try:
        Classification(category="application", severity=Severity.SEV1, priority=Priority.P3,
                       assignment_group="Application Operations",
                       confidence=0.9, rationale="Synthetic rationale with enough information.")
    except ValidationError:
        assert True
    else:
        assert False
