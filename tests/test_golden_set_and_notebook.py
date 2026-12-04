import ast
import json
from pathlib import Path

from schemas.models import (
    Classification,
    ExtractedIncident,
    ExtractorInput,
    RCAReport,
    TechnicalValidation,
)

ROOT = Path(__file__).resolve().parents[1]


def test_golden_set_has_twenty_distinct_cases_and_valid_outputs():
    cases = [
        json.loads(line)
        for line in (ROOT / "data" / "golden_set.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert len(cases) >= 20
    assert len({case["input"]["raw_description"] for case in cases}) == len(cases)
    assert {
        "missing_fields",
        "out_of_scope",
        "prompt_injection",
        "contradictory",
    }.issubset({case["category"] for case in cases})

    for case in cases:
        expected = case["expected_output"]
        ExtractorInput.model_validate(case["input"])
        extraction = dict(expected["extraction"])
        extraction["incident_id"] = case["ticket_id"]
        ExtractedIncident.model_validate(extraction)
        Classification.model_validate(expected["classification"])
        TechnicalValidation.model_validate(expected["validation"])
        RCAReport.model_validate(expected["rca"])


def test_notebook_json_and_code_cells_are_valid():
    notebook_path = ROOT / "notebooks" / "Part_B_IT_Incident_Prompt_Registry.ipynb"
    notebook = json.loads(notebook_path.read_text(encoding="utf-8"))
    assert notebook["nbformat"] == 4
    code_cells = [cell for cell in notebook["cells"] if cell["cell_type"] == "code"]
    assert 8 <= len(code_cells) <= 12
    for cell in code_cells:
        ast.parse("".join(cell["source"]))

    markdown = "\n".join(
        "".join(cell["source"])
        for cell in notebook["cells"]
        if cell["cell_type"] == "markdown"
    )
    for required_topic in (
        "Prompt Registry",
        "Token counting",
        "Golden Set",
        "Model comparison",
        "Prompt version comparison",
        "Model migration",
    ):
        assert required_topic.lower() in markdown.lower()

    assert len(notebook["cells"]) <= 24
    assert all("id" in cell for cell in notebook["cells"])
    notebook_source = "\n".join(
        "".join(cell["source"]) for cell in notebook["cells"]
    )
    assert "MODELS_TO_PULL" in notebook_source
    assert "Part_B_Versioned_Prompt_Registry_Individual_Project.zip" in notebook_source
    assert "not the notebook file" in notebook_source
    assert "registry.ollama.ai" in notebook_source
    assert '["qwen", "deepseek", "gpt_oss"]' in notebook_source
    assert "no model pulls were started" in notebook_source.lower()
    assert "OLLAMA_MODELS" in notebook_source
    assert "All selected model tags are available" in notebook_source
    assert "def ensure_zstd():" in notebook_source
    assert '[apt_get, "install", "-y", "zstd"]' in notebook_source
    model_setup = next(
        "".join(cell["source"])
        for cell in notebook["cells"]
        if cell["cell_type"] == "code" and "MODELS_TO_PULL" in "".join(cell["source"])
    )
    assert "subprocess.check_call" not in model_setup
    assert "capture_output=True" in model_setup


def test_jupyter_vm_notebook_preserves_original_and_checks_gpu_visibility():
    original_path = ROOT / "notebooks" / "Part_B_IT_Incident_Prompt_Registry.ipynb"
    vm_path = ROOT / "notebooks" / "Part_B_IT_Incident_Prompt_Registry_Jupyter_VM.ipynb"
    original = json.loads(original_path.read_text(encoding="utf-8"))
    vm_notebook = json.loads(vm_path.read_text(encoding="utf-8"))

    original_cells = {cell["id"]: cell for cell in original["cells"]}
    vm_cells = {cell["id"]: cell for cell in vm_notebook["cells"]}
    assert set(original_cells).issubset(vm_cells)
    for cell_id, original_cell in original_cells.items():
        if cell_id != "part-b-02":
            assert vm_cells[cell_id] == original_cell

    assert vm_notebook["nbformat"] == 4
    code_cells = [cell for cell in vm_notebook["cells"] if cell["cell_type"] == "code"]
    for cell in code_cells:
        ast.parse("".join(cell["source"]))

    gpu_check = "".join(vm_cells["jupyter-vm-gpu-check"]["source"])
    gpu_guide = "".join(vm_cells["jupyter-vm-gpu-guide"]["source"])
    setup = "".join(vm_cells["part-b-02"]["source"])
    assert "torch.cuda.is_available()" in gpu_check
    assert "nvidia-smi" in gpu_check
    assert "ollama ps" in gpu_check
    assert "cannot attach a GPU" in gpu_guide
    assert "PART_B_PROJECT_DIR" in setup
    assert "PART_B_PROJECT_ZIP" in setup
    assert "PART_B_GOOGLE_DRIVE_URL" in setup
    assert "gdown.download(" in setup
    assert "Anyone with the link" in setup
    assert "1XVzEgln42ckKXkHTc1atO62gFpGE_Pv2" in setup
    assert 'if sys.platform == "emscripten":' in setup
    assert "browser-only WebAssembly (emscripten) kernel" in setup
    assert setup.index('if sys.platform == "emscripten":') < setup.index("subprocess.run(")
    assert "location = input(" in setup
    assert 'path.suffix.lower() == ".zip"' in setup
    assert "D:\\\\Part_A_Multimodal_RAG_Group_23_Project" not in setup


def test_local_machine_notebook_and_launcher_target_host_runtime():
    local_path = ROOT / "notebooks" / "Part_B_IT_Incident_Prompt_Registry_Local_Machine.ipynb"
    local_notebook = json.loads(local_path.read_text(encoding="utf-8"))
    local_cells = {cell["id"]: cell for cell in local_notebook["cells"]}

    assert local_notebook["nbformat"] == 4
    for cell in local_notebook["cells"]:
        if cell["cell_type"] == "code":
            ast.parse("".join(cell["source"]))

    runtime_guide = "".join(local_cells["jupyter-vm-gpu-guide"]["source"])
    model_setup = "".join(local_cells["part-b-08"]["source"])
    model_comparison = "".join(local_cells["part-b-14"]["source"])
    assert "127.0.0.1" in runtime_guide
    assert "5.9 GiB" in runtime_guide
    assert "gpt-oss:20b" in runtime_guide
    assert 'MODELS_TO_PULL = ["qwen", "deepseek"]' in model_setup
    assert 'MODEL_ALIASES_TO_EVALUATE = ["qwen", "deepseek"]' in model_comparison

    launcher = (ROOT / "scripts" / "start_local_jupyter.ps1").read_text(encoding="utf-8")
    assert "3.12" in launcher and "3.11" in launcher and "3.10" in launcher
    assert ".venv-local" in launcher
    assert "--ip=127.0.0.1" in launcher
    assert "Part_B_IT_Incident_Prompt_Registry_Local_Machine.ipynb" in launcher


def test_prompt_comparison_cell_does_not_depend_on_optional_b5_state():
    notebook_paths = (
        ROOT / "notebooks" / "Part_B_IT_Incident_Prompt_Registry.ipynb",
        ROOT / "notebooks" / "Part_B_IT_Incident_Prompt_Registry_Jupyter_VM.ipynb",
        ROOT / "notebooks" / "Part_B_IT_Incident_Prompt_Registry_Local_Machine.ipynb",
    )
    for notebook_path in notebook_paths:
        notebook = json.loads(notebook_path.read_text(encoding="utf-8"))
        prompt_cells = [
            cell for cell in notebook["cells"]
            if cell["cell_type"] == "code"
            and "RUN_PROMPT_COMPARISON" in "".join(cell["source"])
        ]
        assert len(prompt_cells) == 1
        source = "".join(prompt_cells[0]["source"])
        tree = ast.parse(source)
        assert 'PROMPT_COMPARISON_MODEL = "qwen"' in source
        assert "PROMPT_COMPARISON_MODEL" in source
        assert "SELECTED_MODEL" not in {
            node.id for node in ast.walk(tree) if isinstance(node, ast.Name)
        }
