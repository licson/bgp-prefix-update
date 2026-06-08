import logging
from pathlib import Path
from typing import List, Optional, Dict
from dataclasses import dataclass

from jinja2 import Environment, FileSystemLoader, select_autoescape

from irr_daemon.merge.aggregate import AggregatedPrefix

log = logging.getLogger(__name__)

TEMPLATE_DIR = Path(__file__).parent / "templates"

PLATFORM_TEMPLATES = {
    "iosxr": "iosxr_prefix_set.j2",
    "junos": "junos_prefix_list.j2",
    "eos": "eos_prefix_list.j2",
}


class ConfigGenerator:
    def __init__(self, template_dir: str | Path = TEMPLATE_DIR):
        self.env = Environment(
            loader=FileSystemLoader(str(template_dir)),
            autoescape=False,
            trim_blocks=True,
            lstrip_blocks=True,
        )

    def generate(
        self,
        platform: str,
        asn: int,
        prefixes: List[AggregatedPrefix],
        naming_format_v4: str = "AS%d-PO",
        naming_format_v6: str = "AS%d-PO-v6",
    ) -> str:
        template_file = PLATFORM_TEMPLATES.get(platform)
        if not template_file:
            raise ValueError(f"Unsupported platform: {platform}")

        template = self.env.get_template(template_file)
        name = naming_format_v4 % asn
        name_v6 = naming_format_v6 % asn
        prefixes_v4 = [p for p in prefixes if p.ip_version == 4]
        prefixes_v6 = [p for p in prefixes if p.ip_version == 6]

        return template.render(
            name=name,
            name_v6=name_v6,
            prefixes_v4=prefixes_v4,
            prefixes_v6=prefixes_v6,
            asn=asn,
        )

    def generate_preview(
        self,
        platform: str,
        asn: int,
        prefixes: List[AggregatedPrefix],
        naming_format_v4: str = "AS%d-PO",
        naming_format_v6: str = "AS%d-PO-v6",
    ) -> str:
        return self.generate(platform, asn, prefixes, naming_format_v4, naming_format_v6)