from registry.registry import PromptRegistry

def test_registry_loads_four_prompts():
    r = PromptRegistry()
    ids = {x["id"] for x in r.list()}
    assert ids >= {"incident_extractor","incident_classifier","technical_validator","rca_generator"}

def test_semantic_get():
    r = PromptRegistry()
    assert r.get("incident_extractor").get("version") == "1.1.0"

def test_extractor_versions_have_distinct_templates():
    r = PromptRegistry()
    baseline = r.get("incident_extractor", "1.0.0")["template"]
    current = r.get("incident_extractor", "1.1.0")["template"]
    assert baseline != current
