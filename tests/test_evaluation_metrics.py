from eval.evaluate import (
    classification_business_rule_violations,
    first_pass_classification_business_rule_violations,
    root_cause_false_positive,
)


def test_classification_business_rule_violations_cover_schema_rules():
    assert classification_business_rule_violations(
        {"severity": "SEV1", "priority": "P3"}
    ) == ["SEV1 incidents must be P1 or P2"]
    assert classification_business_rule_violations(
        {"severity": "SEV4", "priority": "P1"}
    ) == ["SEV4 incidents cannot be P1"]
    assert classification_business_rule_violations(
        {"severity": "SEV2", "priority": "P2"}
    ) == []


def test_first_pass_rule_violations_are_read_from_unrepaired_model_output():
    output = '```json\n{"severity": "SEV1", "priority": "P4"}\n```'

    assert first_pass_classification_business_rule_violations(output) == [
        "SEV1 incidents must be P1 or P2"
    ]


def test_root_cause_false_positive_requires_an_explicit_negative_expected_label():
    assert root_cause_false_positive(True, False) is True
    assert root_cause_false_positive(False, False) is False
    assert root_cause_false_positive(True, True) is False
    assert root_cause_false_positive(True, None) is None
