---
name: project-context-handoff
description: Create and maintain a root project context document for ongoing collaboration, resumable work, task navigation, and handoff between chats or models. Use when starting or continuing project work, updating project documentation after changes, or preparing a handoff. Exclude general questions without a concrete project.
metadata:
  short-description: Project context, decisions, evidence, and change history
---

# Project Context Handoff

Maintain an accurate, portable project memory in a root Markdown file. This skill is self-contained and does not require another skill, a particular account, or an external service.

For continuing multi-role collaboration, optionally read [multi-role-context.md](references/multi-role-context.md). Preserve PROJECT_CONTEXT.md as the only coordinator-owned shared overview and keep separate continuing role/task records with their own writers. One-off helpers return results for the coordinator's existing log rather than requiring role files. All authorized participants can read the bundle, including other roles. The role index tracks what the coordinator actually summarized; unresolved differences remain visible. This does not authorize spawning agents or expand access; delegation requires separate valid authorization. Single-document v2 remains supported.

## Workflow

1. Respect the project publication policy. Keep internal records in approved private storage outside publicly distributed trees. For validation, assemble files in an isolated local directory when needed. Identify the actual project root and read applicable project instructions. Read [the v2/v3 specification](references/project-context.md) before creating or updating the context document.
2. Read the existing root `PROJECT_CONTEXT.md` or established equivalent, then inspect relevant source files, project documentation, and version-control state. Reuse an equivalent document instead of creating competing copies. Do not overwrite an unrelated same-name file.
   For recurring cross-module lookups, use v3. After instructions and the quick summary, consult matching TASK_MAP.md rows, check actual dependencies and permissions, and widen the search for missing or stale routes. For creation or relevant changes, follow [navigation rules](references/task-navigation.md) and update only affected rows. Keep simple projects on v2.
3. Create or update the current project profile: purpose, goals, scope, language and technology, development model, architecture, data structures, execution/validation entry points, and a meaningful flowchart. Use actual evidence; label missing information instead of inventing details.
4. Keep the required handoff sections: quick summary, important decisions, evidence and confidence, feature-to-file map, actionable tasks with acceptance criteria, known pitfalls, and the final chronological change-history section. Preserve the fixed Chinese section labels and metadata required by the checker; write the remaining content in the user's or project's established language and format.
5. For each substantive change batch, update the current snapshot and append a factual history entry with time and UTC offset, reason, design direction and tradeoffs, every changed relative file path, actual verification results, and remaining work. Retain existing history, failures, reversals, and unresolved decisions. Record publicly explainable rationale, not hidden reasoning transcripts.
6. Run [the read-only checker](scripts/check_project_context.py) with the actual changed-path list. Review source evidence, decisions, tasks, and diagram meaning separately; structural success does not establish factual or product correctness.
7. Before stopping or handing off, save the current work state and next executable step. Report the context document location, changes, checks, and unresolved limitations. Commit, push, deployment, and external publication follow the user's actual authorization; this skill does not grant them automatically.

## Validation

Requires Python 3.10+ for automated checks; only the standard library is used. Resolve the installed skill directory instead of hardcoding a machine-specific path.

```text
python <skill-dir>/scripts/check_project_context.py <project-root>/PROJECT_CONTEXT.md --changed-path PROJECT_CONTEXT.md --max-age-days 30
```

Repeat `--changed-path` for every file changed in the batch, including untracked files. In a project without Git, use the observed before/after file list. The checker cannot detect files omitted from the supplied list. Use `--root <project-root>` only when validating a staged context copy whose links belong to that project.

The checker emits UTF-8 JSON, does not modify project files, and does not access the network.

When the overview declares multi-role mode, the project checker also validates its Role-Manifest automatically. Use `--bundle context/roles.json` to specify it explicitly. [The bundle checker](scripts/check_context_bundle.py) covers role metadata, links, index coverage and summarized revisions. A pending summary can be structurally valid while integration is incomplete; inspect pending_roles and warnings. Semantic correctness, writer coordination and access still require review. This shareable skill remains project-scoped.

## Boundaries

- Preserve project conventions, existing constraints, and active user instructions. This skill does not impose unrelated writing preferences, technology choices, commercial policies, or a Git hosting provider.
- Do not store secrets, private raw data, or copied chat transcripts. Do not fabricate history, test results, approvals, or past design reasons.
- If writes are unavailable, prepare a reviewable update and clearly identify what could not be saved. If Python is unavailable, perform the applicable manual checks and state that automated validation was not run.
- Other models must obtain and read the project files. This document does not automatically transfer chat memory or guarantee that another tool loads the skill.
