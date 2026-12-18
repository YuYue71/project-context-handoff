![Skill](https://img.shields.io/badge/Skill-3.0.1-blue)
![License](https://img.shields.io/badge/License-MIT-green)
![Stack](https://img.shields.io/badge/Stack-Markdown%20%2B%20Python-475569)
![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![Context v2](https://img.shields.io/badge/Context-v2-64748b)
![Context v3](https://img.shields.io/badge/Context-v3-0f766e)

[中文](#中文) | [English](#english)

# Project Context Handoff

## 中文

**開新對話, 從上次停下來的地方繼續.**

昨天決定保留舊格式, 今天換一個對話修檢查器. 要怎麼讓 Codex 知道原因, 找到入口, 也記得跑相容性測試?

[下載 v3.0.1](https://github.com/YuYue71/project-context-handoff/archive/refs/tags/v3.0.1.zip) | [快速開始](#快速開始) | [任務地圖範例](references/task-navigation.md)

[簡介](#簡介) / [功能](#功能) / [使用前後](#使用前後) / [實測](#實測) / [安裝](#安裝) / [使用](#使用) / [授權](#授權)

### 簡介

Project Context Handoff 是把交接紀錄存成 Markdown 的 Codex Skill. 例如團隊要保留 v2 相容性, 可以在總覽記錄原因, 在任務地圖列出格式檢查入口和驗證方式. 新對話取得並讀取你專案的檔案後, 就能接續工作.

### 快速開始

1. [安裝一次](#安裝), 在目標專案開啟新對話.
2. 貼上以下指令, 讓 Codex 從專案檔案建立交接紀錄.

```text
請用 $project-context-handoff 整理本專案的目標, 已確認的決策和下一步.
保留既有歷史, 標明未知事項, 只更新交接文件. 若經常跨模組查找, 加入任務地圖.
```

3. 在專案根目錄檢視 `PROJECT_CONTEXT.md` 或原有同等文件. 採用 v3 時還會有 `TASK_MAP.md`. 用一個熟悉的任務核對它指向的檔案和測試.

### 功能

- **少重講一次背景.** [專案總覽](references/project-context.md) 把目前目標和待辦放在最前面, 底部保留每次變更的理由與驗證結果.
- **直接找到該讀的檔案.** 小專案沿用 v2 單檔. 需要跨模組定位時, [v3 導航](references/task-navigation.md) 列出依賴和風險, 只更新受影響的列.
- **看出誰的進度還沒彙整.** [多角色紀錄](references/multi-role-context.md) 讓長期協作者分開維護成果, 共用一份總覽.
- **在交接前找出缺漏.** [專案檢查器](scripts/check_project_context.py) 和 [角色檢查器](scripts/check_context_bundle.py) 在本機唯讀執行, 只需 Python 3.10+ 標準庫, 無需資料庫或背景服務.

### 使用前後

| 接手問題 | 沒有交接紀錄時 | 使用後 |
| --- | --- | --- |
| 為什麼還要支援 v2? | 翻找舊對話與提交 | 從總覽查決策和依據 |
| 要去哪裡改格式檢查? | 搜尋整個目錄 | 先讀 `scripts/check_project_context.py` |
| 如何確認相容性? | 重新尋找相關測試 | 依地圖指引, 分別驗證 v2 與 v3 文件 |

### 實測

單一試點專案中, 一位代理從原始碼建立答案, 另一位只看地圖回答改寫過的問題. **8/8 題選對首查檔案**, 另 1 題未收錄, 正確改用搜尋.

用 `o200k_base` 計算, 原功能索引 939 Token, 新地圖 596 Token, 減少 **36.5%**. 連同試點的 Skill 入口和專案規格一起讀取時, 從 6,100 降到 5,951 (2.4%). 樣本只涵蓋這次試點, 無法推算其他專案的準確率或整體費用.

### 安裝

下載 [原始碼 ZIP](https://github.com/YuYue71/project-context-handoff/archive/refs/tags/v3.0.1.zip), 解壓縮後將包含 [SKILL.md](SKILL.md), `references/` 和 `scripts/` 的整個資料夾改名為 `project-context-handoff`. 選一處安裝.

| 範圍 | 位置 |
| --- | --- |
| 所有專案 | 使用者主目錄下的 `.agents/skills/project-context-handoff/` |
| 單一專案 | 專案根目錄下的 `.agents/skills/project-context-handoff/` |

升級時先備份本機修改, 用全新資料夾取代舊安裝以免殘留舊檔. 避免重複安裝. 確認 `SKILL.md` 直接位於上述資料夾, 開啟新的 Codex 工作階段並查看 Skill 清單.

### 使用

在目標專案內提出要求.

```text
請使用 $project-context-handoff, 核對本專案的協作規則與實際檔案.
保留舊紀錄, 更新 PROJECT_CONTEXT.md. 若常需要搜尋多個模組,
請用 v3 建立或更新 TASK_MAP.md, 並驗證各任務的入口與依賴.
```

使用 v3 時, 在總覽標示 `文件格式版本: 3` 並加入相對連結 `[任務導航](TASK_MAP.md)`. 保留規範要求的中文標題與欄位, 其餘內容沿用專案語言. 若導航過時或查無結果, 擴大搜尋, 核對原始碼及設定後再修正受影響條目. 導航不授權執行指令.

若安裝於單一專案, 可在該專案根目錄執行以下範例. 僅適用於本批修改了總覽和導航兩個檔案的情況.

```sh
python .agents/skills/project-context-handoff/scripts/check_project_context.py PROJECT_CONTEXT.md --changed-path PROJECT_CONTEXT.md --changed-path TASK_MAP.md
```

按安裝位置調整腳本路徑. 依實際變更逐一傳入 `--changed-path`, 包含未追蹤檔案. v2 無導航時省略該路徑. UTF-8 JSON 的 `"ok": true` 與退出碼 0 表示結構通過. 仍須核對警告, 語意, 路徑職責和測試結果. 無 Python 時改用人工檢查並說明限制.

請勿寫入機密或私人原始紀錄. 此工作流程沒有背景監控, 也不授予啟動代理, 提交或發布的權限.

### 授權

採用 [MIT 授權](LICENSE).

## English

**Pick up where your last Codex chat left off.**

Yesterday you decided to keep an older file format. Today a new chat needs to change the validator. Where is the decision recorded, which file should Codex open first, and which test protects compatibility?

[Download v3.0.1](https://github.com/YuYue71/project-context-handoff/archive/refs/tags/v3.0.1.zip) | [Quick start](#quick-start) | [Sample task map](references/task-navigation.md)

[About](#about) / [Features](#features) / [Before and after](#before-and-after) / [Pilot results](#pilot-results) / [Installation](#installation) / [Usage](#usage) / [License](#license)

### About

Project Context Handoff is a Codex skill for Markdown handoffs. For example, a team can record why it supports v2 in the overview and list the validator and compatibility checks in the task map. New chats can follow that trail once they have access to your project files and read them.

### Quick start

1. [Install the skill](#installation) once and open a new chat in your project.
2. Paste this prompt to build a handoff from the files on disk.

```text
Use $project-context-handoff to record this project's goals, confirmed decisions and next step.
Keep existing history, flag unknowns and edit only handoff documents.
Add a task map if work often spans multiple modules.
```

3. Inspect `PROJECT_CONTEXT.md` or the existing overview in the project root. With v3, also check that `TASK_MAP.md` points to the right files and tests for a task you know.

### Features

- **Skip the recap.** The [overview](references/project-context.md) puts goals and open tasks first, with reasons and verification results in the change log.
- **Find the first file to read.** Keep one file for small projects with v2. For cross-module work, the [v3 map](references/task-navigation.md) lists dependencies and risks. Update only affected rows.
- **Spot work awaiting review.** [Role records](references/multi-role-context.md) track separate contributions and show which revisions still need to reach the shared overview.
- **Catch gaps before handoff.** The read-only [project](scripts/check_project_context.py) and [role](scripts/check_context_bundle.py) checkers run locally with the Python 3.10+ standard library. No database or background service required.

### Before and after

| Question | Without a handoff | With a task map |
| --- | --- | --- |
| Why keep v2? | Search past chats and commits | Look up the decision and its rationale |
| Where do format checks live? | Search the source tree | Start with `scripts/check_project_context.py` |
| How do I check compatibility? | Hunt for related tests | Follow the map to check both v2 and v3 documents |

### Pilot results

In one pilot project, one agent established the answers from source files. Another saw only the map and rephrased questions. It chose the right first file for **8 of 8 tasks** and correctly fell back to search for one unlisted task.

Using `o200k_base`, the old feature index took 939 tokens and the task map took 596, **36.5% fewer**. Including the pilot's skill entry point and project specification reduced the count from 6,100 to 5,951 (2.4%). This small sample cannot predict accuracy or total costs for other projects.

### Installation

Download the [source ZIP](https://github.com/YuYue71/project-context-handoff/archive/refs/tags/v3.0.1.zip) and extract it. Rename the entire folder containing [SKILL.md](SKILL.md), `references/` and `scripts/` to `project-context-handoff`. Install it in one location.

| Scope | Location |
| --- | --- |
| All projects | `.agents/skills/project-context-handoff/` under your home directory |
| One project | `.agents/skills/project-context-handoff/` under the project root |

Back up local edits and replace the old installation with a fresh folder to avoid stale files. Avoid duplicate installations. Verify that `SKILL.md` sits directly in the chosen folder, then start a new Codex session and check the skill list.

### Usage

Try this prompt in your project.

```text
Use $project-context-handoff to check the project instructions and files.
Preserve history and update PROJECT_CONTEXT.md. If tasks often require
searching several modules, use v3 to create or update TASK_MAP.md and
verify the entry points and dependencies for each task.
```

For v3, include `文件格式版本: 3` and a relative link such as `[Task map](TASK_MAP.md)` in the overview. Keep the required Chinese headings and metadata specified in the reference. Use the project language elsewhere. If a route is stale or missing, broaden the search and verify source and configuration before correcting affected entries. The map grants no permission to run commands.

For a project-local installation, run this example from the project root when only the overview and map changed.

```sh
python .agents/skills/project-context-handoff/scripts/check_project_context.py PROJECT_CONTEXT.md --changed-path PROJECT_CONTEXT.md --changed-path TASK_MAP.md
```

Adjust the script path for your installation. Repeat `--changed-path` for each actual change, including untracked files. Omit the map path for v2 without a map. UTF-8 JSON with `"ok": true` and exit code 0 indicates structural success. Review warnings, meaning, file responsibilities and test results separately. Without Python, check manually and state the limitation.

Keep secrets and private raw records out of the documents. This workflow has no background monitor and grants no authority to launch agents, commit or publish.

### License

Available under the [MIT License](LICENSE).
