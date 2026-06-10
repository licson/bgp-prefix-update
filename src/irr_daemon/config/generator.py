import logging
from pathlib import Path
from typing import List, Dict, Set
from dataclasses import dataclass

from jinja2 import Environment, FileSystemLoader

from irr_daemon.merge.aggregate import AggregatedPrefix

log = logging.getLogger(__name__)

TEMPLATE_DIR = Path(__file__).parent / "templates"

PLATFORM_TEMPLATES = {
    "iosxr": "iosxr_prefix_set.j2",
    "junos": "junos_prefix_list.j2",
    "eos": "eos_prefix_list.j2",
}


@dataclass
class AsnConfig:
    asn: int
    naming_format_v4: str = "AS%d-PO"
    naming_format_v6: str = "AS%d-PO-v6"
    max_prefix_length_v4: int = 24
    max_prefix_length_v6: int = 48


def _prefix_length(prefix: str) -> int:
    """Extract prefix length from CIDR notation (e.g. '10.0.0.0/8' -> 8)."""
    return int(prefix.split("/")[1])


def compute_expected_prefix_list_names(asn_configs: List[AsnConfig]) -> Set[str]:
    names: Set[str] = set()
    for config in asn_configs:
        names.add(config.naming_format_v4 % config.asn)
        names.add(config.naming_format_v6 % config.asn)
    return names


class ConfigGenerator:
    def __init__(self, template_dir: str | Path = TEMPLATE_DIR):
        self.env = Environment(
            loader=FileSystemLoader(str(template_dir)),
            autoescape=False,
            trim_blocks=True,
            lstrip_blocks=True,
        )

    def _build_junos_items(
        self, prefixes: List[AggregatedPrefix], max_len: int
    ) -> List[dict]:
        items = []
        for p in prefixes:
            prefix_len = _prefix_length(p.prefix)
            if prefix_len >= max_len:
                match = "exact"
            else:
                # v4 uses "upto", v6 uses "prefix-length-range" — caller decides via template
                match = f"upto /{max_len}"
            items.append({"prefix": p.prefix, "match": match, "prefix_len": prefix_len})
        return items

    def _build_iosxr_lines(
        self, prefixes: List[AggregatedPrefix], max_len: int
    ) -> List[str]:
        lines = []
        for idx, p in enumerate(prefixes):
            prefix_len = _prefix_length(p.prefix)
            line = f"  {p.prefix}"
            if prefix_len < max_len:
                line += f" le {max_len}"
            if idx < len(prefixes) - 1:
                line += ","
            lines.append(line)
        return lines

    def _build_eos_lines(
        self, prefixes: List[AggregatedPrefix], max_len: int, name: str, is_v6: bool
    ) -> List[str]:
        lines = []
        for idx, p in enumerate(prefixes):
            prefix_len = _prefix_length(p.prefix)
            seq = 5 + idx * 5
            if is_v6:
                # Arista EOS IPv6 uses block format:
                #   ipv6 prefix-list NAME
                #       seq 10 permit PREFIX
                if idx == 0:
                    lines.append(f"ipv6 prefix-list {name}")
                line = f"    seq {seq} permit {p.prefix}"
            else:
                line = f"ip prefix-list {name} seq {seq} permit {p.prefix}"
            if prefix_len < max_len:
                line += f" le {max_len}"
            lines.append(line)
        return lines

    def _render_asn_block(
        self,
        platform: str,
        config: AsnConfig,
        prefixes: List[AggregatedPrefix],
    ) -> str:
        template_file = PLATFORM_TEMPLATES.get(platform)
        if not template_file:
            raise ValueError(f"Unsupported platform: {platform}")

        template = self.env.get_template(template_file)
        name = config.naming_format_v4 % config.asn
        name_v6 = config.naming_format_v6 % config.asn
        prefixes_v4 = [p for p in prefixes if p.ip_version == 4]
        prefixes_v6 = [p for p in prefixes if p.ip_version == 6]
        has_v4 = bool(prefixes_v4)
        has_v6 = bool(prefixes_v6)

        if platform == "junos":
            v4_items = []
            for p in prefixes_v4:
                prefix_len = _prefix_length(p.prefix)
                max_len = config.max_prefix_length_v4
                if prefix_len >= max_len:
                    match = "exact"
                else:
                    match = f"upto /{max_len}"
                v4_items.append({"prefix": p.prefix, "match": match})

            v6_items = []
            for p in prefixes_v6:
                prefix_len = _prefix_length(p.prefix)
                max_len = config.max_prefix_length_v6
                if prefix_len >= max_len:
                    match = "exact"
                else:
                    match = f"prefix-length-range /{prefix_len}-/{max_len}"
                v6_items.append({"prefix": p.prefix, "match": match})

            return template.render(
                name=name,
                name_v6=name_v6,
                v4_items=v4_items,
                v6_items=v6_items,
                has_v4=has_v4,
                has_v6=has_v6,
            )

        if platform == "iosxr":
            v4_lines = self._build_iosxr_lines(prefixes_v4, config.max_prefix_length_v4)
            v6_lines = self._build_iosxr_lines(prefixes_v6, config.max_prefix_length_v6)
            return template.render(
                name=name,
                name_v6=name_v6,
                v4_lines=v4_lines,
                v6_lines=v6_lines,
                has_v4=has_v4,
                has_v6=has_v6,
            )

        if platform == "eos":
            v4_lines = self._build_eos_lines(prefixes_v4, config.max_prefix_length_v4, name, False)
            v6_lines = self._build_eos_lines(prefixes_v6, config.max_prefix_length_v6, name_v6, True)
            return template.render(
                name=name,
                name_v6=name_v6,
                v4_lines=v4_lines,
                v6_lines=v6_lines,
                has_v4=has_v4,
                has_v6=has_v6,
            )

        raise ValueError(f"Unsupported platform: {platform}")

    def generate(
        self,
        platform: str,
        asn_configs: List[AsnConfig],
        prefixes_by_asn: Dict[int, List[AggregatedPrefix]],
    ) -> str:
        blocks = []
        for config in asn_configs:
            prefixes = prefixes_by_asn.get(config.asn, [])
            block = self._render_asn_block(platform, config, prefixes)
            blocks.append(block)
        return "\n".join(blocks)

    def generate_preview(
        self,
        platform: str,
        asn_configs: List[AsnConfig],
        prefixes_by_asn: Dict[int, List[AggregatedPrefix]],
    ) -> str:
        return self.generate(platform, asn_configs, prefixes_by_asn)

    @staticmethod
    def generate_stale_removal(platform: str, stale_names: Set[str]) -> str:
        if platform == "iosxr":
            template = lambda name: f"no prefix-set {name}"
        elif platform == "junos":
            template = lambda name: f"delete policy-options policy-statement {name}"
        elif platform == "eos":
            template = lambda name: f"no {'ipv6' if name.endswith('-v6') else 'ip'} prefix-list {name}"
        else:
            return ""
        lines = [template(name) for name in sorted(stale_names)]
        return "\n".join(lines)
