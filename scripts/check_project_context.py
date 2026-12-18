"""Read-only structural checks for project context v2/v3; no external packages."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path, PureWindowsPath
import re
import sys
import unicodedata
from urllib.parse import unquote, urlsplit


SECTIONS = (
    "快速接手摘要", "決策紀錄", "證據與可信度", "功能與檔案對照",
    "下一步與完成判準", "已知陷阱", "更新紀錄",
)
LOG_FIELDS = ("狀態", "緣由", "方向與取捨", "改動", "驗證", "後續")


def prose_lines(text):
    """Ignore fenced examples so template headings cannot satisfy real sections."""
    output, fence = [], None
    for line in text.splitlines():
        match = re.match(r"^\s{0,3}(`{3,}|~{3,})", line)
        if match:
            marker = match.group(1)
            if fence is None:
                fence = marker
            elif marker[0] == fence[0] and len(marker) >= len(fence) and not line.strip()[len(marker):].strip():
                fence = None
            output.append("")
        else:
            output.append(line if fence is None else "")
    return "\n".join(output), fence is not None


def anchors(text):
    result, counts = set(), {}
    prose, _ = prose_lines(text)
    for title in re.findall(r"(?m)^#{1,6}\s+(.+?)\s*#*\s*$", prose):
        title = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", title).replace("`", "").lower()
        slug = "".join(c for c in title if c in "-_ " or unicodedata.category(c)[0] in "LNM").replace(" ", "-")
        suffix = counts.get(slug, 0)
        counts[slug] = suffix + 1
        result.add(slug if not suffix else f"{slug}-{suffix}")
    return result


MAP_HEADER = ("Task", "Start", "Check", "Verify")


def inspect_map(root, current, errors):
    """Validate only root-relative navigation hints. Never run map commands."""
    if not re.search(r"(?<!!)\[[^\]\n]+\]\(TASK_MAP\.md\)", re.sub(r"`[^`\n]*`", "", current)):
        errors.append("missing-task-map-link")
    path = root / "TASK_MAP.md"
    if not path.is_file() or path.resolve().parent != root or path.is_symlink():
        errors.append("missing-or-unsafe-task-map")
        return 0
    prose, unclosed = prose_lines(path.read_text(encoding="utf-8-sig"))
    lines = [line.strip() for line in prose.splitlines() if line.strip().startswith("|")]
    rows = [tuple(cell.strip() for cell in line[1:-1].split("|")) for line in lines]
    if (unclosed or len(rows) < 3 or rows[0] != MAP_HEADER or
            len(rows[1]) != 4 or not all(re.fullmatch(r":?-{3,}:?", c) for c in rows[1]) or
            any(not line.endswith("|") for line in lines)):
        errors.append("invalid-task-map-table")
        return 0
    seen = set()
    for index, row in enumerate(rows[2:], 1):
        if len(row) != 4 or not all(row) or row[0].casefold() in seen:
            errors.append(f"invalid-or-duplicate-task: {index}")
            continue
        seen.add(row[0].casefold())
        if not re.fullmatch(r"`[^`]+`", row[1]):
            errors.append(f"invalid-task-start: {index}")
        for cell in row[1:]:
            if cell.count("`") % 2:
                errors.append(f"unpaired-task-path: {index}")
            for name in re.findall(r"`([^`]*)`", cell):
                # Reject nonportable names before accessing the filesystem.
                if (not name.strip() or any(ch in name for ch in "\\:<>?*\"") or
                        any(part in ("", ".", "..") or part.endswith((" ", "."))
                            for part in name.split("/")) or PureWindowsPath(name).is_reserved()):
                    errors.append(f"invalid-task-path: {name}")
                    continue
                try:
                    target = (root / name).resolve(strict=True)
                    valid = target.is_relative_to(root) and target.is_file()
                except (OSError, ValueError, RuntimeError):
                    valid = False
                if not valid:
                    errors.append(f"missing-or-unsafe-task-path: {name}")
    return len(rows) - 2


def inspect(document, root=None, changed_paths=(), max_age_days=None):
    document = Path(document).resolve()
    root = Path(root).resolve() if root else document.parent
    errors, warnings = [], []
    if not document.is_file():
        return {"ok": False, "errors": ["missing-document"], "warnings": [], "document": str(document)}
    text = document.read_text(encoding="utf-8-sig")
    prose, unclosed = prose_lines(text)
    if unclosed:
        errors.append("unclosed-code-fence")
    current = re.split(r"(?m)^## 更新紀錄[ \t]*$", prose, maxsplit=1)[0]
    versions = re.findall(r"(?m)^文件格式版本:[ \t]*(.*?)[ \t]*$", current)
    routes = 0
    if versions == ["3"]:
        routes = inspect_map(root, current, errors)
    elif versions != ["2"]:
        errors.append("expected-one-schema: 2 or 3")
    headings = re.findall(r"(?m)^## (.+?)\s*$", prose)
    for section in SECTIONS:
        if headings.count(section) != 1:
            errors.append(f"missing-or-duplicate-section: {section}")
    if headings and headings[-1] != "更新紀錄":
        errors.append("history-must-be-last-section")
    metadata = re.search(r"(?m)^最近查核: (\S+)\s*$", prose)
    try:
        checked_at = datetime.fromisoformat(metadata.group(1)) if metadata else None
        if checked_at is None or checked_at.utcoffset() is None:
            raise ValueError()
        if max_age_days is not None and (datetime.now(timezone.utc) - checked_at).total_seconds() > max_age_days * 86400:
            warnings.append("stale-verification: recheck evidence before relying on the snapshot")
    except ValueError:
        errors.append("missing-or-invalid-verification-time: ISO 8601 with UTC offset required")
    links_checked = 0
    for target in re.findall(r"(?<!!)\[[^]\n]+\]\(([^)\n]+)\)", prose):
        target = target.strip().strip("<>")
        parts = urlsplit(target)
        if parts.scheme or parts.netloc:
            continue
        links_checked += 1
        link_path = unquote(parts.path)
        if link_path and (Path(link_path).is_absolute() or re.match(r"^[A-Za-z]:", link_path)):
            errors.append(f"nonportable-local-link: {target}")
            continue
        resolved = (root / link_path).resolve() if link_path else document
        if not resolved.exists():
            errors.append(f"broken-local-link: {target}")
        elif parts.fragment and resolved.is_file() and resolved.suffix.lower() == ".md":
            if unquote(parts.fragment) not in anchors(resolved.read_text(encoding="utf-8-sig")):
                errors.append(f"broken-heading-anchor: {target}")
    history = prose.split("## 更新紀錄", 1)[-1] if "## 更新紀錄" in prose else ""
    entries = list(re.finditer(r"(?m)^### (\d{4}-\d{2}-\d{2}T\S+) - .+$", history))
    latest = history[entries[-1].start():] if entries else ""
    if not entries:
        errors.append("missing-current-log-entry: ISO 8601 timestamp heading required")
    else:
        try:
            logged_at = datetime.fromisoformat(entries[-1].group(1))
            if logged_at.utcoffset() is None:
                raise ValueError()
        except ValueError:
            errors.append("invalid-log-time")
        for field in LOG_FIELDS:
            if not re.search(rf"(?m)^- {re.escape(field)}: \S", latest):
                errors.append(f"missing-current-log-field: {field}")
    for changed_path in changed_paths:
        normalized = str(changed_path).replace("\\", "/")
        if f"`{normalized}`" not in latest.replace("\\", "/"):
            errors.append(f"unlogged-changed-path: {normalized}")
    warnings.append("manual-review-required: facts, decisions, task acceptance, privacy and diagram semantics are not certified")
    return {"ok": not errors, "document": str(document), "links_checked": links_checked,
            "task_routes_checked": routes,
            "changed_paths_checked": len(changed_paths), "errors": errors, "warnings": warnings}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("document", type=Path)
    parser.add_argument("--root", type=Path, help="Link base for a staged copy; defaults to document directory")
    parser.add_argument("--changed-path", action="append", default=[], help="Repeat for every changed project-relative path")
    parser.add_argument("--max-age-days", type=int, help="Warn when verification metadata is older than this")
    parser.add_argument("--bundle", help="Also check a multi-role manifest, relative to --root or document directory")
    args = parser.parse_args()
    if args.max_age_days is not None and args.max_age_days < 0:
        parser.error("--max-age-days must be nonnegative")
    try:
        result = inspect(args.document, args.root, args.changed_path, args.max_age_days)
        bundle_path = args.bundle
        prose, _ = prose_lines(args.document.read_text(encoding="utf-8-sig"))
        if not bundle_path and re.search(r"(?m)^模式: 多角色\s*$", prose):
            from check_context_bundle import field
            bundle_path = field(prose, "Role-Manifest")
        if bundle_path:
            from check_context_bundle import inspect_bundle
            bundle = inspect_bundle(args.document, bundle_path, args.root)
            result["bundle"] = bundle
            result["errors"].extend(bundle["errors"])
            result["warnings"].extend(bundle["warnings"])
            result["ok"] = result["ok"] and bundle["ok"]
    except (OSError, UnicodeError, ValueError, RuntimeError) as exc:
        result = {"ok": False, "errors": [f"read-or-parse-error: {exc}"], "warnings": []}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
