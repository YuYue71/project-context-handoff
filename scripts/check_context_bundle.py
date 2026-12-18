"""Read-only multi-role context index and revision checks; Python standard library only."""

import argparse
from datetime import datetime
import json
from pathlib import Path, PureWindowsPath
import re
import sys
from urllib.parse import unquote, urlsplit

from check_project_context import anchors, prose_lines


ROLE_SECTIONS = ("任務與範圍", "目前狀態", "產出與驗證", "分歧與依賴", "下一步", "更新紀錄")
STATUSES = {"active", "blocked", "done", "cancelled"}


def field(prose, key):
    values = re.findall(rf"(?m)^{re.escape(key)}: (.+?)\s*$", prose)
    if len(values) != 1 or not values[0].strip():
        raise ValueError(f"missing-or-duplicate-field: {key}")
    return values[0].strip()


def local_path(root, base, value):
    if not isinstance(value, str) or not value or "\\" in value:
        raise ValueError(f"invalid-relative-path: {value}")
    parts = urlsplit(value)
    path = unquote(parts.path)
    if parts.scheme or parts.netloc or parts.query or parts.fragment or not path:
        raise ValueError(f"invalid-local-path: {value}")
    if Path(path).is_absolute() or PureWindowsPath(path).drive:
        raise ValueError(f"absolute-path: {value}")
    resolved = (base / path).resolve()
    if not resolved.is_relative_to(root):
        raise ValueError(f"path-outside-root: {value}")
    return resolved


def timestamp(value):
    result = datetime.fromisoformat(value)
    if result.utcoffset() is None:
        raise ValueError("timezone-required")
    return result


def positive_int(value):
    return type(value) is int and value > 0


def check_links(document, prose, root):
    # Inline code contains examples, not navigable links.
    prose = re.sub(r"`+[^`\n]*`+", "", prose)
    resolved_links = set()
    for value in re.findall(r"(?<!!)\[[^]\n]+\]\(([^)\n]+)\)", prose):
        value = value.strip().strip("<>")
        parts = urlsplit(value)
        if parts.scheme or parts.netloc:
            continue
        resolved = local_path(root, document.parent, parts.path) if parts.path else document
        if not resolved.is_file():
            raise ValueError(f"broken-local-link: {value}")
        if parts.fragment and resolved.suffix.lower() == ".md":
            if unquote(parts.fragment) not in anchors(resolved.read_text(encoding="utf-8-sig")):
                raise ValueError(f"broken-heading-anchor: {value}")
        resolved_links.add(resolved)
    return resolved_links


def inspect_bundle(document, manifest, root=None):
    document = Path(document).resolve()
    root = Path(root).resolve() if root else document.parent
    errors, warnings, pending = [], [], []
    result = {"ok": False, "errors": errors, "warnings": warnings, "pending_roles": pending,
              "roles_checked": 0, "document": str(document)}
    try:
        if not document.is_relative_to(root):
            raise ValueError("overview-outside-root")
        manifest = local_path(root, root, str(manifest))
        data = json.loads(manifest.read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict) or type(data.get("schema_version")) is not int or data["schema_version"] != 1:
            raise ValueError("unsupported-bundle-schema")
        if local_path(root, root, data.get("overview")) != document:
            raise ValueError("overview-mismatch")
        if not isinstance(data.get("coordinator"), str) or not data["coordinator"].strip():
            raise ValueError("missing-coordinator")
        roles = data.get("roles")
        if not isinstance(roles, list) or not roles:
            raise ValueError("roles-must-be-nonempty-list")
        overview, unclosed = prose_lines(document.read_text(encoding="utf-8-sig"))
        if unclosed:
            raise ValueError("overview-unclosed-code-fence")
        if field(overview, "模式") != "多角色":
            raise ValueError("overview-mode-mismatch")
        summary_state = field(overview, "彙整狀態")
        if summary_state not in {"current", "pending"}:
            raise ValueError("invalid-summary-state")
        if field(overview, "Coordinator") != data["coordinator"]:
            raise ValueError("coordinator-mismatch")
        if local_path(root, root, field(overview, "Role-Manifest")) != manifest:
            raise ValueError("manifest-mismatch")
        if manifest not in check_links(document, overview, root):
            raise ValueError("overview-missing-manifest-link")
        seen_ids, seen_paths, task_bases = set(), set(), {}
        role_directory = (manifest.parent / "roles").resolve()
        if not role_directory.is_relative_to(root):
            raise ValueError("roles-directory-outside-root")
        for role in roles:
            label = role.get("id", "?") if isinstance(role, dict) else "?"
            try:
                if not isinstance(role, dict):
                    raise ValueError("role-must-be-object")
                for key in ("id", "role", "owner", "task", "path", "status"):
                    if not isinstance(role.get(key), str) or not role[key].strip():
                        raise ValueError(f"invalid-role-field: {key}")
                if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", role["id"]):
                    raise ValueError("invalid-role-id")
                path = local_path(root, root, role["path"])
                if path.suffix != ".md" or not path.is_relative_to(role_directory):
                    raise ValueError("role-path-must-be-markdown-under-roles-directory")
                if role["id"] in seen_ids or str(path).casefold() in seen_paths:
                    raise ValueError("duplicate-role-id-or-path")
                seen_ids.add(role["id"])
                seen_paths.add(str(path).casefold())
                if role["status"] not in STATUSES:
                    raise ValueError("invalid-role-status")
                prose, unclosed = prose_lines(path.read_text(encoding="utf-8-sig"))
                if unclosed:
                    raise ValueError("role-unclosed-code-fence")
                for key, index_key in (("Role-ID", "id"), ("Role", "role"), ("Owner", "owner"),
                                       ("Task-ID", "task"), ("Status", "status")):
                    if field(prose, key) != role[index_key]:
                        raise ValueError(f"role-index-mismatch: {key}")
                revision_text = field(prose, "Revision")
                if not re.fullmatch(r"[1-9][0-9]*", revision_text):
                    raise ValueError("invalid-revision")
                revision = int(revision_text)
                if "summarized_revision" not in role:
                    raise ValueError("missing-summarized-revision")
                summarized = role["summarized_revision"]
                if summarized is not None and not positive_int(summarized):
                    raise ValueError("invalid-summarized-revision")
                if summarized is not None and summarized > revision:
                    raise ValueError("summary-refers-to-future-revision")
                base = field(prose, "Base")
                task_bases.setdefault(role["task"], set()).add(base)
                updated = timestamp(field(prose, "Updated"))
                if local_path(root, path.parent, field(prose, "Overview")) != document:
                    raise ValueError("role-overview-mismatch")
                if document not in check_links(path, prose, root):
                    raise ValueError("role-missing-overview-link")
                headings = re.findall(r"(?m)^## (.+?)\s*$", prose)
                for section in ROLE_SECTIONS:
                    if headings.count(section) != 1:
                        raise ValueError(f"missing-or-duplicate-role-section: {section}")
                if headings[-1] != "更新紀錄":
                    raise ValueError("role-history-must-be-last")
                history = prose.split("## 更新紀錄", 1)[1]
                entries = list(re.finditer(r"(?m)^### (\S+) - .+$", history))
                if not entries or timestamp(entries[-1][1]) != updated:
                    raise ValueError("role-log-time-mismatch")
                latest = history[entries[-1].start():]
                for key in ("變更", "依據", "後續"):
                    if not re.search(rf"(?m)^- {key}: \S", latest):
                        raise ValueError(f"missing-role-log-field: {key}")
                if not re.search(rf"(?m)^- Revision: {revision}\s*$", latest):
                    raise ValueError("role-log-revision-mismatch")
                if summarized != revision:
                    pending.append(role["id"])
                result["roles_checked"] += 1
            except (OSError, UnicodeError, ValueError, TypeError) as exc:
                errors.append(f"role {label}: {exc}")
        if role_directory.is_dir():
            for path in role_directory.rglob("*.md"):
                if str(path.resolve()).casefold() not in seen_paths:
                    errors.append(f"unindexed-role-file: {path.relative_to(root)}")
        if pending:
            if summary_state == "current":
                errors.append("stale-summary-marked-current: " + ", ".join(pending))
            else:
                warnings.append("summary-pending: " + ", ".join(pending))
        elif summary_state == "pending":
            warnings.append("summary-pending-without-revision-gap: review coordinator status")
        for task, bases in task_bases.items():
            if len(bases) > 1:
                warnings.append(f"mixed-task-bases: {task}; verify cross-role results against the intended snapshot")
    except (OSError, UnicodeError, ValueError, TypeError) as exc:
        errors.append(f"bundle-read-or-parse-error: {exc}")
    warnings.append("manual-review-required: meaning, access, concurrent writes and factual consistency are not certified")
    result["ok"] = not errors
    return result


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("document", type=Path)
    parser.add_argument("--manifest", default="context/roles.json", help="Path relative to the context root")
    parser.add_argument("--root", type=Path)
    args = parser.parse_args()
    result = inspect_bundle(args.document, args.manifest, args.root)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
