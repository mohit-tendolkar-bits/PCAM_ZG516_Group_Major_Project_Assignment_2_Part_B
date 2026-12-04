import json

from src.pipeline import IncidentWorkflow


class QueueRunner:
    def __init__(self, outputs):
        self.outputs = iter(outputs)
        self.last_usage = {"input_tokens": 10, "output_tokens": 5}
        self.params_seen = []

    def generate(self, prompt, params=None):
        self.params_seen.append(params)
        return json.dumps(next(self.outputs)), 0.01


def test_four_stage_workflow_uses_registered_params_and_validates():
    runner = QueueRunner([
        {
            "incident_id": "INC-24001",
            "application": "Payroll portal",
            "environment": "production",
            "error_message": "HTTP 503",
            "affected_users": 120,
            "business_impact": "Payroll processing is delayed for 120 users.",
            "timestamp": None,
            "troubleshooting_done": ["Refreshed twice"],
            "missing_information": [],
        },
        {
            "category": "application",
            "severity": "SEV2",
            "priority": "P2",
            "assignment_group": "Application Operations",
            "confidence": 0.8,
            "rationale": "A production payroll service is returning HTTP errors.",
        },
        {
            "mandatory_fields_present": True,
            "missing_information": [],
            "escalation_required": True,
            "escalation_team": "Application Operations",
            "safe_troubleshooting_steps": ["Review monitoring for the affected time window."],
            "unsupported_assumptions": [],
        },
        {
            "summary": "Payroll processing is delayed while the production portal returns HTTP 503.",
            "symptoms": ["The portal returns HTTP 503."],
            "root_cause_confirmed": False,
            "root_cause": None,
            "business_impact": "Payroll processing is delayed for 120 users.",
            "corrective_action": "Escalate and review service monitoring evidence.",
            "preventive_action": "Review alert coverage after the cause is established.",
        },
    ])
    workflow = IncidentWorkflow(runner, model_name="qwen", prompt_version="1.1.0")
    result = workflow.run({
        "ticket_id": "INC-24001",
        "channel": "portal",
        "raw_description": "Synthetic payroll portal issue in production affecting users.",
    })

    assert result["first_pass_valid_count"] == 4
    assert result["post_repair_valid_count"] == 4
    assert result["classified"].priority.value == "P2"
    assert result["total_input_tokens"] == 40
    assert result["total_output_tokens"] == 20
    assert [params["max_tokens"] for params in runner.params_seen] == [600, 400, 500, 500]
