from argparse import ArgumentParser
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import csv
import json
import platform
import numpy as np
import yaml
from sklearn.metrics import f1_score, precision_recall_fscore_support
from src.model_runner import ModelRunner
from src.pipeline import IncidentWorkflow
from src.validation import repair_json


def classification_business_rule_violations(classification):
    severity = classification.get("severity")
    priority = classification.get("priority")
    violations = []
    if severity == "SEV1" and priority not in {"P1", "P2"}:
        violations.append("SEV1 incidents must be P1 or P2")
    if severity == "SEV4" and priority == "P1":
        violations.append("SEV4 incidents cannot be P1")
    return violations


def first_pass_classification_business_rule_violations(raw_output):
    try:
        classification = json.loads(repair_json(raw_output))
    except json.JSONDecodeError:
        return []
    if not isinstance(classification, dict):
        return []
    return classification_business_rule_violations(classification)


def root_cause_false_positive(predicted, expected):
    if expected is None:
        return None
    return predicted is True and expected is False

def main():
    p = ArgumentParser()
    p.add_argument("--model", default="qwen")
    p.add_argument("--prompt-version", default="1.1.0")
    p.add_argument("--runs", type=int, default=1)
    args = p.parse_args()
    cases = [
        json.loads(x)
        for x in Path("data/golden_set.jsonl").read_text(encoding="utf-8").splitlines()
        if x.strip()
    ]
    with Path("config/models.yaml").open("r", encoding="utf-8") as handle:
        config = yaml.safe_load(handle)["models"]
    if args.model not in config:
        raise SystemExit(f"Unknown model key: {args.model}")

    runner = ModelRunner(config[args.model])
    rows = []
    for run_number in range(1, args.runs + 1):
        for case in cases:
            try:
                workflow = IncidentWorkflow(
                    runner,
                    model_name=args.model,
                    prompt_version=args.prompt_version,
                )
                result = workflow.run(case["input"])
                stages = result["stages"]
                expected = case.get("expected_output") or {}
                classified = result["classified"]
                extracted = result["extracted"]
                rca = result["rca"]
                classified_expected = expected.get("classification", {})
                extracted_expected = expected.get("extraction", {})
                rca_expected = expected.get("rca", {})
                first_pass_rule_violations = (
                    first_pass_classification_business_rule_violations(
                        stages[1]["raw_output"]
                    )
                )
                post_repair_rule_violations = classification_business_rule_violations(
                    classified.model_dump(mode="json")
                )
                extraction_checks = [
                    extracted.application == extracted_expected.get("application"),
                    extracted.environment.value == extracted_expected.get("environment"),
                    extracted.affected_users == extracted_expected.get("affected_users"),
                ] if extracted_expected else []
                rows.append({
                    "run": run_number,
                    "case_id": case["case_id"],
                    "category": case["category"],
                    "difficulty": case["difficulty"],
                    "expected_category": classified_expected.get("category"),
                    "predicted_category": classified.category.value,
                    "expected_severity": classified_expected.get("severity"),
                    "predicted_severity": classified.severity.value,
                    "expected_priority": classified_expected.get("priority"),
                    "predicted_priority": classified.priority.value,
                    "expected_application": extracted_expected.get("application"),
                    "predicted_application": extracted.application,
                    "expected_environment": extracted_expected.get("environment"),
                    "predicted_environment": extracted.environment.value,
                    "expected_affected_users": extracted_expected.get("affected_users"),
                    "predicted_affected_users": extracted.affected_users,
                    "model": args.model,
                    "prompt_version": args.prompt_version,
                    "first_pass_valid": result["first_pass_valid_count"] == 4,
                    "post_repair_valid": result["post_repair_valid_count"] == 4,
                    "classification_correct": (
                        classified.category.value
                        == classified_expected.get("category")
                        if classified_expected
                        else None
                    ),
                    "extraction_field_accuracy": (
                        sum(extraction_checks) / len(extraction_checks)
                        if extraction_checks
                        else None
                    ),
                    "severity_correct": (
                        classified.severity.value
                        == classified_expected.get("severity")
                        if classified_expected
                        else None
                    ),
                    "priority_correct": (
                        classified.priority.value
                        == classified_expected.get("priority")
                        if classified_expected
                        else None
                    ),
                    "root_cause_confirmed_correct": (
                        rca.root_cause_confirmed
                        == rca_expected.get("root_cause_confirmed")
                        if rca_expected
                        else None
                    ),
                    "predicted_root_cause_confirmed": rca.root_cause_confirmed,
                    "root_cause_false_positive": root_cause_false_positive(
                        rca.root_cause_confirmed,
                        rca_expected.get("root_cause_confirmed"),
                    ),
                    "first_pass_business_rule_violation_count": len(
                        first_pass_rule_violations
                    ),
                    "post_repair_business_rule_violation_count": len(
                        post_repair_rule_violations
                    ),
                    "business_rule_violation_count": len(
                        post_repair_rule_violations
                    ),
                    "latency_seconds": round(result["total_latency_seconds"], 4),
                    "input_tokens": result["total_input_tokens"],
                    "output_tokens": result["total_output_tokens"],
                    "stage_latencies": json.dumps(
                        [round(s["latency_seconds"], 4) for s in stages]
                    ),
                    "status": "executed",
                    "hardware": platform.platform(),
                })
            except Exception as exc:
                rows.append({
                    "run": run_number,
                    "case_id": case["case_id"],
                    "category": case["category"],
                    "difficulty": case["difficulty"],
                    "expected_category": (
                        (case.get("expected_output") or {}).get("classification", {}).get("category")
                    ),
                    "predicted_category": None,
                    "expected_severity": (
                        (case.get("expected_output") or {}).get("classification", {}).get("severity")
                    ),
                    "predicted_severity": None,
                    "expected_priority": (
                        (case.get("expected_output") or {}).get("classification", {}).get("priority")
                    ),
                    "predicted_priority": None,
                    "expected_application": (
                        (case.get("expected_output") or {}).get("extraction", {}).get("application")
                    ),
                    "predicted_application": None,
                    "expected_environment": (
                        (case.get("expected_output") or {}).get("extraction", {}).get("environment")
                    ),
                    "predicted_environment": None,
                    "expected_affected_users": (
                        (case.get("expected_output") or {}).get("extraction", {}).get("affected_users")
                    ),
                    "predicted_affected_users": None,
                    "model": args.model,
                    "prompt_version": args.prompt_version,
                    "first_pass_valid": False,
                    "post_repair_valid": False,
                    "classification_correct": None,
                    "extraction_field_accuracy": None,
                    "severity_correct": None,
                    "priority_correct": None,
                    "root_cause_confirmed_correct": None,
                    "predicted_root_cause_confirmed": None,
                    "root_cause_false_positive": None,
                    "first_pass_business_rule_violation_count": None,
                    "post_repair_business_rule_violation_count": None,
                    "business_rule_violation_count": None,
                    "latency_seconds": None,
                    "input_tokens": None,
                    "output_tokens": None,
                    "stage_latencies": "[]",
                    "status": f"PENDING_OR_FAILED: {type(exc).__name__}: {exc}",
                    "hardware": platform.platform(),
                })
    out = Path("eval/results"); out.mkdir(parents=True, exist_ok=True)
    per_case = out / f"per_case_{args.model}_{args.prompt_version}.csv"
    with per_case.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys()); writer.writeheader(); writer.writerows(rows)

    latencies = [r["latency_seconds"] for r in rows if r["latency_seconds"] is not None]
    latencies.sort()
    p50 = float(np.percentile(latencies, 50)) if latencies else None
    p95 = float(np.percentile(latencies, 95)) if latencies else None
    first_pass = sum(bool(r["first_pass_valid"]) for r in rows)
    repaired = sum(bool(r["post_repair_valid"]) for r in rows)
    summary = {
        "model": args.model,
        "model_family": config[args.model]["family"],
        "model_name": config[args.model]["model"],
        "model_size": config[args.model]["size"],
        "quantisation": config[args.model]["quantisation"],
        "provider": config[args.model]["provider"],
        "inference_parameters": config[args.model]["params"],
        "request_timeout_seconds": config[args.model].get("timeout_seconds", 300),
        "hardware": platform.platform(),
        "prompt_version": args.prompt_version,
        "runs": args.runs,
        "case_runs": len(rows),
        "first_pass_valid": first_pass,
        "post_repair_valid": repaired,
        "first_pass_valid_rate": round(first_pass / len(rows), 4) if rows else 0,
        "post_repair_valid_rate": round(repaired / len(rows), 4) if rows else 0,
        "latency_p50_seconds": p50,
        "latency_p95_seconds": p95,
        "category_macro_f1": (
            float(
                f1_score(
                    [r["expected_category"] for r in rows if r["predicted_category"] is not None],
                    [r["predicted_category"] for r in rows if r["predicted_category"] is not None],
                    average="macro",
                    zero_division=0,
                )
            )
            if any(r["predicted_category"] is not None for r in rows)
            else None
        ),
        "category_precision_recall_f1_macro": None,
        "field_level_metrics": {},
        "business_rule_violation_count": sum(
            r["business_rule_violation_count"] or 0
            for r in rows
            if r["business_rule_violation_count"] is not None
        ),
        "first_pass_business_rule_violation_count": sum(
            r["first_pass_business_rule_violation_count"] or 0
            for r in rows
            if r["first_pass_business_rule_violation_count"] is not None
        ),
        "post_repair_business_rule_violation_count": sum(
            r["post_repair_business_rule_violation_count"] or 0
            for r in rows
            if r["post_repair_business_rule_violation_count"] is not None
        ),
        "root_cause_false_positive_count": sum(
            r["root_cause_false_positive"] is True for r in rows
        ),
        "root_cause_false_positive_evaluable_cases": sum(
            r["root_cause_false_positive"] is not None for r in rows
        ),
        "mean_latency_seconds": float(np.mean(latencies)) if latencies else None,
        "extraction_field_accuracy": (
            round(
                sum(
                    r["extraction_field_accuracy"]
                    for r in rows
                    if r["extraction_field_accuracy"] is not None
                )
                / sum(r["extraction_field_accuracy"] is not None for r in rows),
                4,
            )
            if any(r["extraction_field_accuracy"] is not None for r in rows)
            else None
        ),
        "classification_accuracy": (
            round(
                sum(
                    r["classification_correct"]
                    for r in rows
                    if r["classification_correct"] is not None
                )
                / sum(r["classification_correct"] is not None for r in rows),
                4,
            )
            if any(r["classification_correct"] is not None for r in rows)
            else None
        ),
        "root_cause_status_accuracy": (
            round(
                sum(
                    r["root_cause_confirmed_correct"]
                    for r in rows
                    if r["root_cause_confirmed_correct"] is not None
                )
                / sum(r["root_cause_confirmed_correct"] is not None for r in rows),
                4,
            )
            if any(r["root_cause_confirmed_correct"] is not None for r in rows)
            else None
        ),
        "input_tokens_total": (
            sum(r["input_tokens"] for r in rows if r["input_tokens"] is not None)
            if any(r["input_tokens"] is not None for r in rows)
            else None
        ),
        "output_tokens_total": (
            sum(r["output_tokens"] for r in rows if r["output_tokens"] is not None)
            if any(r["output_tokens"] is not None for r in rows)
            else None
        ),
    }
    scored_categories = [
        row for row in rows
        if row["expected_category"] is not None and row["predicted_category"] is not None
    ]
    if scored_categories:
        precision, recall, f1, _ = precision_recall_fscore_support(
            [row["expected_category"] for row in scored_categories],
            [row["predicted_category"] for row in scored_categories],
            average="macro",
            zero_division=0,
        )
        summary["category_precision_recall_f1_macro"] = {
            "precision": float(precision),
            "recall": float(recall),
            "f1": float(f1),
        }
    for field in ("application", "environment", "affected_users"):
        expected_key = f"expected_{field}"
        predicted_key = f"predicted_{field}"
        field_rows = [
            row for row in rows
            if row.get(expected_key) is not None and row.get(predicted_key) is not None
        ]
        if field_rows:
            precision, recall, f1, _ = precision_recall_fscore_support(
                [row[expected_key] for row in field_rows],
                [row[predicted_key] for row in field_rows],
                average="macro",
                zero_division=0,
            )
            summary["field_level_metrics"][field] = {
                "exact_accuracy": float(
                    np.mean([
                        row[expected_key] == row[predicted_key]
                        for row in field_rows
                    ])
                ),
                "macro_precision": float(precision),
                "macro_recall": float(recall),
                "macro_f1": float(f1),
                "n": len(field_rows),
            }
    category_summary = []
    for category in sorted({row["category"] for row in rows}):
        group = [row for row in rows if row["category"] == category]
        completed = [row for row in group if row["status"] == "executed"]
        category_summary.append({
            "category": category,
            "case_runs": len(group),
            "completed": len(completed),
            "first_pass_schema_rate": (
                float(np.mean([row["first_pass_valid"] for row in completed]))
                if completed else None
            ),
            "post_repair_schema_rate": (
                float(np.mean([row["post_repair_valid"] for row in completed]))
                if completed else None
            ),
            "classification_accuracy": (
                float(np.mean([
                    row["classification_correct"]
                    for row in completed
                    if row["classification_correct"] is not None
                ]))
                if any(row["classification_correct"] is not None for row in completed)
                else None
            ),
            "mean_latency_seconds": (
                float(np.mean([
                    row["latency_seconds"] for row in completed
                    if row["latency_seconds"] is not None
                ]))
                if any(row["latency_seconds"] is not None for row in completed)
                else None
            ),
        })
    with (out / f"category_analysis_{args.model}_{args.prompt_version}.csv").open(
        "w", newline="", encoding="utf-8"
    ) as handle:
        writer = csv.DictWriter(handle, fieldnames=category_summary[0].keys())
        writer.writeheader()
        writer.writerows(category_summary)
    summary["estimated_hosted_cost"] = None
    summary["estimated_hosted_cost_note"] = (
        "Not applicable for local Ollama inference; provide provider pricing and usage "
        "if an approved hosted open-weight endpoint is used."
    )
    (out / f"summary_{args.model}_{args.prompt_version}.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))
    print(f"Per-case report: {per_case}")

if __name__ == "__main__":
    main()
