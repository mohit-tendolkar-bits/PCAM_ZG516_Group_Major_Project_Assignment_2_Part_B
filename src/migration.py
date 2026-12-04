def migration_plan(current_model, proposed_model):
    return {
        "current_model": current_model,
        "proposed_model": proposed_model,
        "prompt_changes": "Compare prompt-version behavior; add model-specific variants only after measured regressions.",
        "regression_gates": ["Schema validity >= 95%", "Zero confirmed RCA false positives", "P95 latency meets target", "No business-rule violation"],
        "rollback_conditions": ["Any gate fails", "Unexpected output schema failures", "Latency exceeds approved threshold"],
        "shadow_testing": "Run both models on synthetic and reviewed production-like tickets without taking actions.",
        "canary_deployment": "Start at 5%; compare first-pass validity and violations before expanding.",
    }
