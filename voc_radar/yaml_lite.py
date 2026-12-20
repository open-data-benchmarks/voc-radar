"""Zero-dependency YAML loader with env-var expansion and PyYAML pass-through."""
from __future__ import annotations

import os
import re
from typing import Any

_ENV_RE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?\}")


def expand_env_vars(value: Any) -> Any:
    """Recursively resolve ${VAR} and ${VAR:-default} placeholders in loaded config."""
    if isinstance(value, str):
        def _sub(match: re.Match[str]) -> str:
            var, default = match.group(1), match.group(2)
            env_val = os.environ.get(var)
            if env_val not in (None, ""):
                return env_val
            return "" if default is None else default

        return _ENV_RE.sub(_sub, value)
    if isinstance(value, list):
        return [expand_env_vars(item) for item in value]
    if isinstance(value, dict):
        return {k: expand_env_vars(v) for k, v in value.items()}
    return value


def _strip_inline_comment(line: str) -> str:
    in_single = False
    in_double = False
    escaped = False
    for idx, ch in enumerate(line):
        if escaped:
            escaped = False
            continue
        if ch == "\\" and in_double:
            escaped = True
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            if idx == 0 or line[idx - 1].isspace():
                return line[:idx].rstrip()
    return line.rstrip()


def _split_inline_list(inner: str) -> list[str]:
    items: list[str] = []
    cur: list[str] = []
    in_single = False
    in_double = False
    for ch in inner:
        if ch == "'" and not in_double:
            in_single = not in_single
            cur.append(ch)
        elif ch == '"' and not in_single:
            in_double = not in_double
            cur.append(ch)
        elif ch == "," and not in_single and not in_double:
            token = "".join(cur).strip()
            if token:
                items.append(token)
            cur = []
        else:
            cur.append(ch)
    tail = "".join(cur).strip()
    if tail:
        items.append(tail)
    return items


def _parse_scalar(raw: str) -> Any:
    text = raw.strip()
    if text == "" or text.lower() in ("null", "~"):
        return None
    if text.lower() == "true":
        return True
    if text.lower() == "false":
        return False
    if text == "[]":
        return []
    if text == "{}":
        return {}
    if text.startswith("[") and text.endswith("]"):
        return [_parse_scalar(part) for part in _split_inline_list(text[1:-1])]
    if (text.startswith('"') and text.endswith('"')) or (
        text.startswith("'") and text.endswith("'")
    ):
        inner = text[1:-1]
        if text.startswith('"'):
            return (
                inner.replace(r"\"", '"')
                .replace(r"\n", "\n")
                .replace(r"\t", "\t")
                .replace(r"\\", "\\")
            )
        return inner.replace("''", "'")
    if re.fullmatch(r"-?\d+", text):
        return int(text)
    if re.fullmatch(r"-?\d+\.\d+", text):
        return float(text)
    return text


def _split_key_val(content: str) -> tuple[str, str] | None:
    in_single = False
    in_double = False
    for idx, ch in enumerate(content):
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            in_double = not in_double
        elif ch == ":" and not in_single and not in_double:
            if idx + 1 == len(content) or content[idx + 1].isspace():
                key = str(_parse_scalar(content[:idx].strip()))
                val = content[idx + 1 :].strip()
                return key, val
    return None


def _tokenize(text: str) -> list[tuple[int, str]]:
    tokens: list[tuple[int, str]] = []
    for raw_line in text.splitlines():
        cleaned = _strip_inline_comment(raw_line)
        if not cleaned.strip():
            continue
        indent = len(cleaned) - len(cleaned.lstrip(" "))
        tokens.append((indent, cleaned.strip()))
    return tokens


def _parse_block(tokens: list[tuple[int, str]], pos: int, indent: int) -> tuple[Any, int]:
    if pos >= len(tokens):
        return {}, pos
    is_list = tokens[pos][1].startswith("- ") or tokens[pos][1] == "-"
    if is_list:
        out_list: list[Any] = []
        while pos < len(tokens):
            cur_indent, text = tokens[pos]
            if cur_indent < indent or not (text.startswith("- ") or text == "-"):
                break
            if cur_indent > indent:
                break
            rest = text[2:].strip() if text.startswith("- ") else ""
            pos += 1
            if not rest:
                if pos < len(tokens) and tokens[pos][0] > indent:
                    val, pos = _parse_block(tokens, pos, tokens[pos][0])
                    out_list.append(val)
                else:
                    out_list.append(None)
                continue
            kv = _split_key_val(rest)
            if kv is not None:
                key, val_raw = kv
                item_dict: dict[str, Any] = {}
                if val_raw == "":
                    if pos < len(tokens) and tokens[pos][0] > cur_indent + 1:
                        child, pos = _parse_block(tokens, pos, tokens[pos][0])
                        item_dict[key] = child
                    else:
                        item_dict[key] = None
                else:
                    item_dict[key] = _parse_scalar(val_raw)
                # Continue reading sibling keys inside this list-of-dicts element
                if pos < len(tokens) and tokens[pos][0] > cur_indent and not tokens[pos][1].startswith("- "):
                    extra, pos = _parse_block(tokens, pos, tokens[pos][0])
                    if isinstance(extra, dict):
                        item_dict.update(extra)
                out_list.append(item_dict)
            else:
                out_list.append(_parse_scalar(rest))
        return out_list, pos

    out_dict: dict[str, Any] = {}
    while pos < len(tokens):
        cur_indent, text = tokens[pos]
        if cur_indent < indent or text.startswith("- ") or text == "-":
            break
        kv = _split_key_val(text)
        if kv is None:
            pos += 1
            continue
        key, val_raw = kv
        pos += 1
        if val_raw == "":
            if pos < len(tokens) and tokens[pos][0] > cur_indent:
                child, pos = _parse_block(tokens, pos, tokens[pos][0])
                out_dict[key] = child
            else:
                out_dict[key] = None
        else:
            out_dict[key] = _parse_scalar(val_raw)
    return out_dict, pos


def load_yaml_text(text: str, *, expand_env: bool = True) -> dict[str, Any]:
    """Parse YAML config into a dictionary without third-party dependencies."""
    parsed: Any = None
    try:
        import yaml  # type: ignore

        parsed = yaml.safe_load(text)
    except ImportError:
        tokens = _tokenize(text)
        if not tokens:
            parsed = {}
        else:
            parsed, _ = _parse_block(tokens, 0, tokens[0][0])
    if parsed is None:
        parsed = {}
    if not isinstance(parsed, dict):
        raise ValueError("Top-level radar.yaml structure must be a mapping")
    return expand_env_vars(parsed) if expand_env else parsed
