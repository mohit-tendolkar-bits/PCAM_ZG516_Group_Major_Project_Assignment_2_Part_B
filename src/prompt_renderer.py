from jinja2 import Template

def render(template: str, **values):
    return Template(template).render(**values)
