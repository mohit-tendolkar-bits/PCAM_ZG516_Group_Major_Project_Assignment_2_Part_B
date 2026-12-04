import json
from pathlib import Path
from jinja2 import Template

class PromptRegistry:
    def __init__(self, registry_dir=None):
        self.registry_dir = Path(registry_dir or Path(__file__).parent / "prompts")

    def list(self):
        return [json.loads(p.read_text(encoding='utf-8')) for p in sorted(self.registry_dir.glob('*.json'))]

    def get(self, prompt_id, version=None):
        matches = [x for x in self.list() if x['id'] == prompt_id]
        if not matches:
            raise KeyError(prompt_id)
        if version:
            matches = [x for x in matches if x['version'] == version]
        if not matches:
            raise KeyError(f'{prompt_id}@{version}')
        return max(matches, key=lambda x: tuple(map(int, x['version'].split('.'))))

    def render(self, prompt_id, version=None, model=None, **values):
        entry = self.get(prompt_id, version)
        template = entry['template']
        rendered = Template(template).render(**values)
        if model and model in entry.get('model_variants', {}):
            rendered = "Model-specific hint: " + json.dumps(entry['model_variants'][model]) + "\n" + rendered
        return rendered
