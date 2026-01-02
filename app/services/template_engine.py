from jinja2 import Environment, FileSystemLoader

from ..config import settings

_env = Environment(
    loader=FileSystemLoader(str(settings.templates_dir)),
    autoescape=False,
)


def render_template(relative_path, context):
    template = _env.get_template(relative_path)
    return template.render(**context)
