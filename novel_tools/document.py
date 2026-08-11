from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Document:
    metadata: dict[str, object]
    body: str


def _parse_scalar(value: str) -> object:
    value = value.strip()
    if value.isdigit():
        return int(value)
    if value in {"true", "false"}:
        return value == "true"
    return value.strip('"').strip("'")


def parse_document(text: str) -> Document:
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        raise ValueError("缺少 YAML Frontmatter")
    try:
        end = next(index for index, line in enumerate(lines[1:], start=1) if line.strip() == "---")
    except StopIteration as exc:
        raise ValueError("Frontmatter 未闭合") from exc

    metadata: dict[str, object] = {}
    current_list: str | None = None
    for raw_line in lines[1:end]:
        line = raw_line.rstrip("\r\n")
        if line.startswith("  - ") and current_list:
            value = metadata[current_list]
            assert isinstance(value, list)
            value.append(_parse_scalar(line[4:]))
            continue
        if ":" not in line:
            raise ValueError(f"无法解析 Frontmatter 行: {line}")
        key, raw_value = line.split(":", 1)
        key = key.strip()
        if not raw_value.strip():
            metadata[key] = []
            current_list = key
        else:
            metadata[key] = _parse_scalar(raw_value)
            current_list = None
    return Document(metadata=metadata, body="".join(lines[end + 1 :]))


def render_document(document: Document) -> str:
    lines = ["---\n"]
    for key, value in document.metadata.items():
        if isinstance(value, list):
            lines.append(f"{key}:\n")
            lines.extend(f"  - {item}\n" for item in value)
        elif isinstance(value, bool):
            lines.append(f"{key}: {'true' if value else 'false'}\n")
        else:
            lines.append(f"{key}: {value}\n")
    lines.append("---\n")
    lines.append(document.body)
    return "".join(lines)
