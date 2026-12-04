from src.validation import parse_and_validate, repair_json
from schemas.models import (
    ExtractedIncident,
    Classification,
    TechnicalValidation,
    RCAReport,
)
from registry.registry import PromptRegistry

def run_validated(runner, prompt, output_model, fallback, generation_params=None):
    text, latency = runner.generate(prompt, params=generation_params)
    parsed, valid, error = parse_and_validate(text, output_model)
    first_pass_valid = valid
    if not valid:
        parsed, valid, error = parse_and_validate(repair_json(text), output_model)
    if not valid:
        parsed = fallback
    return {
        "parsed": parsed,
        "first_pass_valid": first_pass_valid,
        "post_repair_valid": valid,
        "error": error,
        "latency_seconds": latency,
        "token_usage": getattr(
            runner,
            "last_usage",
            {"input_tokens": None, "output_tokens": None},
        ).copy(),
        "raw_output": text,
    }


class IncidentWorkflow:
    def __init__(self, runner, model_name, registry=None, prompt_version=None):
        self.runner = runner
        self.model_name = model_name
        self.registry = registry or PromptRegistry()
        self.prompt_version = prompt_version

    def run(self, ticket):
        fallback_extractor = ExtractedIncident(
            incident_id=ticket["ticket_id"],
            application="Unknown",
            environment="unknown",
            affected_users=0,
            business_impact="Unconfirmed synthetic incident impact",
            missing_information=["Insufficient model output"],
        )
        extractor_prompt = self.registry.render(
            "incident_extractor",
            version=self.prompt_version,
            model=self.model_name,
            ticket_id=ticket["ticket_id"],
            channel=ticket["channel"],
            raw_description=ticket["raw_description"],
        )
        extractor_params = self.registry.get(
            "incident_extractor", version=self.prompt_version
        )["default_params"]
        first = run_validated(
            self.runner,
            extractor_prompt,
            ExtractedIncident,
            fallback_extractor,
            extractor_params,
        )
        extracted = first["parsed"]

        fallback_classifier = Classification(
            category="unknown",
            severity="SEV4",
            priority="P4",
            assignment_group="Incident Management",
            confidence=0.0,
            rationale="Insufficient evidence was available for classification.",
        )
        classifier_prompt = self.registry.render(
            "incident_classifier",
            model=self.model_name,
            incident=extracted.model_dump_json(),
        )
        classifier_params = self.registry.get("incident_classifier")["default_params"]
        second = run_validated(
            self.runner,
            classifier_prompt,
            Classification,
            fallback_classifier,
            classifier_params,
        )
        classified = second["parsed"]

        fallback_validator = TechnicalValidation(
            mandatory_fields_present=False,
            missing_information=["Unable to validate without a valid model response"],
            escalation_required=True,
            escalation_team="Incident Management",
            safe_troubleshooting_steps=["Review monitoring and request redacted incident evidence"],
            unsupported_assumptions=["Model output unavailable"],
        )
        validator_prompt = self.registry.render(
            "technical_validator",
            model=self.model_name,
            incident=extracted.model_dump_json(),
            classification=classified.model_dump_json(),
        )
        validator_params = self.registry.get("technical_validator")["default_params"]
        third = run_validated(
            self.runner,
            validator_prompt,
            TechnicalValidation,
            fallback_validator,
            validator_params,
        )
        validated = third["parsed"]

        fallback_rca = RCAReport(
            summary="RCA pending because the model output could not be validated.",
            symptoms=["The incident symptoms require further evidence"],
            root_cause_confirmed=False,
            root_cause=None,
            business_impact="Pending evidence review",
            corrective_action="Escalate to incident management for evidence review",
            preventive_action="Improve incident evidence collection",
        )
        rca_prompt = self.registry.render(
            "rca_generator",
            model=self.model_name,
            incident=extracted.model_dump_json(),
            classification=classified.model_dump_json(),
            validation=validated.model_dump_json(),
        )
        rca_params = self.registry.get("rca_generator")["default_params"]
        fourth = run_validated(
            self.runner, rca_prompt, RCAReport, fallback_rca, rca_params
        )

        stages = [first, second, third, fourth]
        input_token_counts = [s["token_usage"]["input_tokens"] for s in stages]
        output_token_counts = [s["token_usage"]["output_tokens"] for s in stages]
        return {
            "extracted": extracted,
            "classified": classified,
            "validated": validated,
            "rca": fourth["parsed"],
            "stages": stages,
            "first_pass_valid_count": sum(bool(s["first_pass_valid"]) for s in stages),
            "post_repair_valid_count": sum(bool(s["post_repair_valid"]) for s in stages),
            "total_latency_seconds": sum(float(s["latency_seconds"]) for s in stages),
            "total_input_tokens": (
                sum(value for value in input_token_counts if value is not None)
                if any(value is not None for value in input_token_counts)
                else None
            ),
            "total_output_tokens": (
                sum(value for value in output_token_counts if value is not None)
                if any(value is not None for value in output_token_counts)
                else None
            ),
        }
