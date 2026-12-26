<h1 align="center"><img src="docs/images/brand/banner-en.png" alt="AttendSift AI — From Chatwork messages to attendance reports with traceable evidence. AI extraction, rule checks, human review." width="100%"></h1>

AttendSift AI collects attendance messages, extracts events with an AI provider, checks them against source evidence and exports a five-sheet Excel workbook. It supports **Windows Local** and **Cloud**, with separate storage and configuration.

[Vietnamese](README.md) · [Windows setup](docs/INSTALL_WINDOWS.md) · [Cloud website](https://attend-sift-ai.vercel.app) · [Project proposal, Vietnamese](docs/proposal/DE_AN.md)

![Light workspace with the three-step navigation guide; synthetic data only](docs/images/workspace-overview.png)

## Workflow

1. Configure Chatwork, the room and an approved AI provider.
2. Set up the official employee registry, including stable IDs and aliases.
3. Sync messages and inspect the reporting period. Sync does not call AI.
4. Select a month and create a session with message and registry snapshots.
5. Review source evidence; correct, confirm or exclude unresolved events.
6. Export, inspect and retain the approved workbook.

The overview prioritizes **employee preparation → message sync → review and export**. The 3D visualization illustrates data flow; it does not expose model reasoning, measure extraction accuracy or approve attendance.

## Report structure

| Sheet | Purpose |
| --- | --- |
| `1_TIN_NHAN_GOC` | Source messages, send times and identifiers |
| `2_CHAM_CONG` | Official employee attendance details |
| `3_TONG_KET` | Official employee summary |
| `4_CAN_KIEM_TRA` | Unresolved entries excluded from attendance totals |
| `5_CTV` | Separate contractor details and totals |

The collection window starts on the **15th of the previous month** and ends at the selected month's end. Only in-period events contribute to attendance. Team reports are checked per person and work date. An ambiguous nickname stays unresolved; sharing a date is insufficient to identify one of two namesakes. A CTV label in one person's line does not classify the entire team.

## Run locally

For the current Windows portable package, extract the entire **chamcongmautrang** bundle and run `chamcongmautrang.exe`. Python is not required. `MO_BANG_TRINH_DUYET.bat` provides browser access; the native window uses Edge WebView2. See the [portable package guide](docs/BUILD_CHAMCONG_MAU_TRANG.md).

The clean bundle does not include the publisher's employee data or service keys. Local data is created in `data/chamcong.db` beside the executable. Back it up before upgrading or transferring machines. The source ZIP from GitHub does not contain the executable.

```powershell
git clone https://github.com/giakhanh22102004abcd-cmyk/AttendSift-AI.git
cd AttendSift-AI
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-local.txt
.venv\Scripts\python.exe tools/run_local.py
```

Open **http://127.0.0.1:8766**. Internet access is needed for Chatwork and AI requests.

## Architecture

```mermaid
flowchart LR
    C[Chatwork] --> S[Sync and message versions]
    S --> D[(SQLite / PostgreSQL)]
    D --> P[Session snapshot]
    P --> A[AI adapter]
    A --> V[Source and business-rule validation]
    V --> E[Eligible official / contractor events]
    V --> R[Human review]
    R --> V
    E --> X[Five-sheet Excel]
    R --> X
    X --> O[Read-only overview]
```

Python, Flask, SQLite/PostgreSQL, openpyxl, JavaScript/WebGL and PyInstaller. [Architecture](docs/ARCHITECTURE.md) · [Business rules](docs/BUSINESS_RULES.md) · [Cloud operations](docs/CLOUD_OPERATIONS.md).

Local and Cloud do not automatically share databases, registries or keys. Changing the registry requires a new analysis session; previous reports retain their original context. Local storage does not imply that AI payloads stay on the device.

## Evidence and limits

The business-rule release on **21 October 2026** recorded **542 passing tests and one PostgreSQL-dependent skip**. Its EXE passed runtime, native WebView2 and browser workflow checks at 320/390/1440 px. These are recorded results for that build, not a guarantee for every Windows machine. [Build evidence](docs/verification/chamcongmautrang-2026-10-21-phan-loai.json).

On **27 December 2026** the pipeline was tested against simulated AI answers, each with one deliberate mistake (a missing person, wrong minutes, wrong date, wrong or invented person). The share of messages where the mistake reached the attendance totals, or where worked time vanished without a prompt, went from 0.1% to **0 of 4,854** for documented formats, from 46.8% to **0 of 7,200** for free-form sentences, from 63.1% to **0 of 4,800** for a sentence set locked before its first run, and from 21.5% to **0 of 2,600** for plans, questions and messages naming two people. Unproven rows wait for a person instead. This measures the safety net, not any model's accuracy. [Method and limits, Vietnamese](docs/DO_LOI_AI.md).

UI and document checks for this revision are reported separately in the [delivery record](docs/proposal/DELIVERY.md). No independent real-world AI accuracy or time-saving benchmark is available.

The [Chatwork endpoint](https://developer.chatwork.com/reference/get-rooms-room_id-messages) returns at most 100 messages per call. Catch-up cannot guarantee complete historical recovery. Missing source history, unresolved identities and draft exports require review before payroll-related use. Cloud retention is described in the [three-month policy](docs/RETENTION_3_MONTHS.md).

Browser-delivered UI code remains inspectable. Business processing and secrets stay on the backend; minification or an EXE cannot guarantee absolute protection against code analysis. See [online source boundaries](docs/ONLINE_CODE_PRIVACY.md).

## Documentation and contribution

[Documentation index](docs/README.md) · [Proposal PDF](docs/proposal/DE_AN_ATTENDSIFT_AI.pdf) · [Editable Word](docs/proposal/DE_AN_ATTENDSIFT_AI.docx) · [Testing](docs/TESTING.md) · [Security](SECURITY.md) · [Contributing](CONTRIBUTING.md)

The information hierarchy takes inspiration from [Linear](https://linear.app/features) and [Notion Projects & Tasks](https://www.notion.com/en-gb/help/guides/getting-started-with-projects-and-tasks). These are design references, not ranking claims or affiliations.

Do not commit tokens, environment files, databases, private employee lists, logs or real workbooks. Use synthetic examples when reporting issues. No open-source license has been declared; see [license decision](LICENSE_DECISION.md).

**AttendSift AI · Đặng Gia Khánh / AI Department**
Independent project, not endorsed by Chatwork or AI providers.
