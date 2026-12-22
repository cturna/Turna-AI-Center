# Turna AI Center

**Local-first engineering AI research platform · Model orchestration · Multi-GPU infrastructure · Deterministic engineering · Responsible automation**

[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](#quick-start)
[![Status](https://img.shields.io/badge/Status-research%20preview-orange.svg)](#release-scope)

Turna AI Center is an independent engineering research project built to make AI a practical part of electronic, electrical, mechanical and software engineering workflows. Its goal is not merely to answer questions with an LLM: the system combines local inference, task-specific model selection, resource-aware GPU scheduling, real engineering tools, deterministic numerical checks, and human-supervised development.

The project grew from a Windows-based AI routing and monitoring utility into a self-hosted engineering workstation running Linux-hosted local models and a unified web workspace. An important design decision is to keep **model-generated drafts separate from measured evidence**. A plausible answer, successful inference request or generated design artifact is never treated as proof of electrical safety, physical accuracy or manufacturing readiness.

## Visual project showcase

The following are **real development captures from the wider Turna AI Center research workstation**, not generated mockups. They document the system's evolution and exercised workflows; the open-source core in this repository is independently runnable, while the historical web UI and EDA integration remain outside this release.

### Engineering Pro — live hardware and model engine

![Historical Engineering Pro dashboard showing CPU, three GPUs, model workers, and VRAM allocation](docs/assets/engineering-pro-20261130.webp)

*30 November 2026 · DEV10.7 · Historical three-GPU research workstation (RTX 2070 + two RTX 3050s). The captured pilot recorded four cases with two numerical passes; high GPU utilization by itself does not establish accuracy. The hardware configuration was subsequently changed to two RTX 3050s.*

### Hardware telemetry and worker visibility

![Historical hardware monitoring dashboard showing temperature, power, utilization time series, CPU threads, and Ollama workers](docs/assets/telemetry-20261130.webp)

*30 November 2026 · DEV10.3 · Recorded telemetry interface with CPU/GPU measurements, worker placement, thermal and power trends. Missing CPU package-power data is explicitly displayed as unavailable. Component power is not wall-plug power.*

### Local engineering workspace to native KiCad

![Historical local AI workspace displaying the generated voltage-divider fixture and artifact check results](docs/assets/eda-workspace-20261208.webp)

*8 December 2026 · DEV10.9 · The local tool returned a voltage-divider design draft, an editable KiCad project download and displayed automated artifact-check results. This is a simple research fixture, not a claim that arbitrary PCB designs are validated.*

![Historical KiCad PCB editor showing the voltage-divider fixture and routed board](docs/assets/kicad-divider-20261208.webp)

*8 December 2026 · Native KiCad PCB editor with the simple 4.7 kΩ / 10 kΩ divider fixture opened. The screenshot documents the editable artifact handoff, not hardware manufacture or a general EDA qualification.*

### Reproducible public-core verification

![Actual recorded public-core execution summarized: ten offline test groups passed, shunt calculation and policy refusal](docs/assets/public-core-verification.svg)

**Fresh verification, 22 December 2026:** source hashes matched the published checkpoint, all ten offline test groups passed, the shunt calculator returned 40 mV / 0.8 W, the adaptive advisor selected an eligible model from a synthetic inventory, and the disabled-route example refused execution with exit code 2.

Run the same tests yourself with `python3 test_core.py`. See the [actual command transcript](docs/evidence/public-core-20261222.txt), [source hash manifest](docs/evidence/source-manifest-20261222.txt), and [visual archive provenance and limitations](docs/evidence/README.md). The summary graphic visualizes the recorded run; no live GPU or private portal was retested in this environment.

## Table of contents

- [Visual project showcase](#visual-project-showcase)
- [Research vision and goals](#research-vision-and-goals)
- [Release scope](#release-scope)
- [System architecture](#system-architecture)
- [Local model orchestration](#local-model-orchestration)
- [GPU infrastructure and measured performance](#gpu-infrastructure-and-measured-performance)
- [Engineering accuracy and verification](#engineering-accuracy-and-verification)
- [Extended engineering research](#extended-engineering-research)
- [Quick start](#quick-start)
- [Repository structure](#repository-structure)
- [Validation and limitations](#validation-and-limitations)
- [Development history](#development-history)
- [Roadmap](#roadmap)
- [Contributing and license](#contributing-and-license)

## Research vision and goals

Engineering work requires reliable inputs, units, boundary conditions, measurable results and traceability. Large language models are valuable for decomposition, code generation, documentation and reasoning, but they can invent component values, produce malformed structured output or propose changes without sufficient evidence.

Turna AI Center addresses these problems through five complementary principles:

1. **Local-first and resource-aware:** use local models on available hardware before relying on an external provider; measure rather than assume GPU and memory availability.
2. **Task-aware model selection:** distinguish software development, numerical engineering, documentation, translation, testing and analysis. Select an eligible installed model rather than blindly executing a fixed model.
3. **Deterministic engineering:** use validated calculation and simulation tools where numerical correctness matters. Treat model output as a draft or an explanation, not a numerical reference.
4. **Evidence-driven automation:** record decisions and test results, bound retry attempts, require review for higher-risk work and retain previous reproducible states.
5. **Explicit security and scope:** separate private configurations and source archives from distributable code; limit execution and network exposure by default.

## Release scope

**This is the initial open-source core, not the entire private research workstation.** The files in this repository were selected for independent usability, reviewed for release, and tested in an isolated environment. The full historical archive, live web workspace, private project automation, runtime data, provider credentials and machine-specific deployment configuration are deliberately not included.

| Component | Available in this repository | Broader research status |
|---|---|---|
| GPU inventory | Read-only NVIDIA inventory CLI | Used in physical local GPU commissioning |
| GPU reservation planner | VRAM/load/temperature admission and SQLite reservations | Cooperative planning, not GPU process isolation |
| Dual-GPU Ollama unit generator | Preview and explicit generation of a loopback systemd unit | Shared GPU and CPU hybrid experiments measured |
| Local benchmark and connection doctor | Loopback catalog, fixed-prompt benchmark, worker topology checks | Physical tests recorded on separate research host |
| Local inference runner | Persisted low/medium-risk text jobs, bounded retry/fallback, manual recovery | Synthetic worker tests passed; not autonomous code execution |
| Offline task planner | Policy-based route eligibility and independent-review planning | Does not contact providers or execute jobs |
| Adaptive model advisor | TR/EN task classification and installed-model selection | Core selection logic verified; portal not included |
| Deterministic calculation library | DCIR, shunt, LED series, optical scale, RC gearing | Numeric fixtures checked; physical validation required |
| Numerical regression fixtures | RC charge and optical geometry numerical challenge | Reproducible synthetic checks |
| Web Control Center | **Not included** | Authenticated adaptive local chat and selected tool workflows were exercised in internal R&D |
| EDA, SPICE and CAD workbench | **Not included** | Supported real artifact fixtures evaluated; broader release pending |
| External AI, MCP, skill and security integrations | **Not included** | Selected integrations researched; independent acceptance and licensing review pending |

## System architecture

### Public core

```mermaid
flowchart TD
    U[Operator / CLI] --> A[Adaptive task and model advisor]
    U --> P[Offline route policy planner]
    U --> G[NVIDIA GPU inventory]
    G --> R[GPU reservation planner]
    A --> E[Local text worker]
    P --> E
    R -. Operator-controlled reservation .-> E
    E --> O[Approved loopback Ollama instance]
    E --> J[SQLite job and attempt records]
    U --> D[Deterministic engineering calculations]
    U --> N[Independent numerical fixtures]
    J --> H[Human review]
    D --> H
    N --> H
    U --> B[Local model benchmark]
    B --> O
    G --> T[Loopback telemetry node]
    T --> C[Connection doctor]
```

Arrows describe explicit operator workflows, not an automatically connected orchestration daemon. The reservation planner does not launch a process or guarantee external GPU isolation. The adaptive advisor produces a recommendation independently of the local runner.

### Wider engineering research architecture

```mermaid
flowchart LR
    W[Authenticated engineering web workspace] --> R[Task router]
    R --> L[Local GPU / CPU models]
    R -. Separate authorization .-> C[Optional cloud adapters]
    R --> M[Scoped engineering MCP tools]
    M --> E[EDA / SPICE / CAD artifacts]
    L --> Q[Persistent engineering queue]
    Q --> V[Isolated baseline and candidate tests]
    E --> V
    V --> I[Independent review and evidence]
    I --> H[Human approval]
```

This second diagram describes historical and ongoing research, not a claim that the initial public edition contains or deploys these systems.

![Original DEV10 Engineering Pro architecture diagram](docs/assets/architecture-dev10.svg)

*Original historical DEV10 architecture graphic, retained for context. It describes the earlier authenticated local portal, not the public deployment topology.*

## Local model orchestration

### Task-aware advisor

The advisor ranks available installed models for eight task families:

| Task | Examples |
|---|---|
| Conversation | General questions and explanation |
| Code | Python, C++, Swift, JavaScript, debugging, refactoring |
| Reasoning | Comparison, analysis, research planning |
| Engineering | Electronics, voltages, current, circuits, PCB, SPICE, PLC |
| Documentation | README files, manuals, technical notes |
| Translation | Turkish/English technical communication |
| Testing | Regression and unit-test design |
| Vision text | Optical and camera-related textual discussion; no image inference |

It supports `balanced`, `speed` and `economy` selection policies. The model preference list and measured GPU load affect ranking; speed/economy policies prefer smaller models and do not establish measured speed or energy savings. Missing telemetry is not fabricated. Only eligible installed model names in the supplied inventory are considered. If no model is eligible, the result is `UNAVAILABLE`.

Model families represented in the advisor include Qwen, Gemma, Phi, DeepSeek and Nemotron. We do not distribute model weights. Users are responsible for upstream model licenses, capabilities and local runtime settings.

### Offline route policy and durable local worker

The route planner checks task risk, declared capabilities, privacy, availability, declared cost status and required quality. It prioritizes local routes and can produce an independent-review plan for high-risk work. These are configuration-level decisions, not independently verified provider prices or model quality scores.

The local text runner is a distinct, intentionally constrained workflow:

- explicit low/medium-risk text tasks only;
- loopback Ollama endpoints on approved local ports;
- rejects obvious cloud-model tags before submitting an inference request;
- validates installed model names and caps response size;
- persists jobs and attempts in SQLite;
- tries up to three eligible local candidates on retryable failures;
- no shell execution, arbitrary repository edits, automatic cloud dispatch or paid fallback;
- reports `COMPLETED_UNVERIFIED`, not “engineering approved”;
- interrupted jobs require explicit operator retry; orphaned running jobs require manual recovery.

A loopback endpoint alone does not establish that the Ollama server cannot proxy cloud traffic. Configure a trusted local-only Ollama host with cloud disabled and approve models explicitly. Keep local job databases outside shared source control because they can contain prompts and responses.

## GPU infrastructure and measured performance

### Hardware inventory and planning

The NVIDIA inventory uses `nvidia-smi` to enumerate cards dynamically, using stable GPU UUIDs and reporting physical VRAM, utilization, temperature and power. Unsupported numerical measurements are represented by null.

The reservation planner uses available memory after a configurable reserve, temperature/load gates, and exclusive SQLite leases to choose a single eligible card. It does not enforce CUDA process isolation, control GPU fan speed or stop workloads. Release a lease only after confirming the workload has stopped.

The dual-GPU instance generator validates two detected GPU UUIDs, creates a preview of a loopback-only Ollama systemd user unit and optionally writes the unit and worker mapping to a **new** local directory. It does not install or activate services by default. Its optional model staging function is designed for a specific existing Ollama filesystem layout; review and adapt it before use on another host.

### Historical benchmark archive — 29–30 November 2026

![Original sequential decode-speed measurements across the previous RTX 2070 and two RTX 3050 GPUs](docs/assets/decode-speed-20261129.svg)

*29 November 2026 · Original sequential model-call benchmark; unavailable combinations are marked N/A. Decode throughput can include incorrect answers and is not end-to-end throughput. The RTX 2070 was subsequently removed from the research workstation.*

![Original hybrid pilot operator evidence: two numerical passes out of four models with resource utilization and error metrics](docs/assets/hybrid-pilot-20261130.svg)

*30 November 2026 · Original historical pilot chart for one synthetic RC step-response challenge. Two of four model outputs passed numerical verification; the other two did not. The resource telemetry included an idle tail. These observations motivate the independent deterministic verification approach rather than establish general model accuracy.*

### Historical measured commissioning — 20 December 2026

The research workstation was tested with two NVIDIA RTX 3050 GPUs, each with 6 GiB VRAM, and approximately 61 GiB visible system RAM. Aggregate physical VRAM is 12 GiB; it is **not a unified 12 GiB GPU**.

| Model and arrangement | Decode throughput | Sample |
|---|---:|---|
| Qwen3.5 4B, first RTX 3050 | 47.15 tokens/s | Median of three trials |
| Qwen3.5 4B, second RTX 3050 | 46.79 tokens/s | Median of three trials |
| Qwen3.5 4B, shared dual-GPU arrangement | 47.19 tokens/s | One trial |
| Qwen3.5 27B Q8, hybrid GPU + CPU | 2.23 tokens/s | One trial |

The shared 4B experiment offloaded 33 of 33 layers; the 27B Q8 experiment offloaded 14 of 66 layers, with substantial CPU-mapped memory. Both cards reached a recorded peak of 99% utilization in the latter experiment. Successful inference and worker rollback were observed during the test.

The shared 4B and 27B figures are single-run decode observations, not concurrent throughput, end-to-end response latency, model quality or energy efficiency comparisons. They are historical operator-recorded research measurements, not independently repeated during this public release. The public benchmark tool measures prompt/decode rate and wall time and does not infer actual GPU residency or correctness.

## Engineering accuracy and verification

The public deterministic library covers bounded, dimensioned calculations with input checks:

| Tool | Purpose | Typical output |
|---|---|---|
| `shunt` | Analyze a current-sense resistor | Voltage drop and power |
| `dcir` | Estimate DC resistance from voltage/current change | Resistance in milliohms |
| `led_series` | Evaluate a resistive LED current-limiting starting point | Nominal resistance and worst-case power under the stated assumptions |
| `optics` | Calculate scalar optical calibration | Micrometers per pixel and displacement |
| `rc_ratio` | Calculate model vehicle gearing | Final drive ratio and rollout |

The additional numerical module provides independent analytic reference checks for a simple RC charging model and circular geometry. Synthetic numerical correctness under chosen bounds is not equivalent to calibration, certification, or validation of a real electrical device.

For power electronics in particular, always perform component-rating, thermal, fault, layout, simulation and physical checks independently. These utilities do not authorize construction, production release or fabrication.

## Extended engineering research

The following work motivated the public core. It describes **research history and future open-source candidates**, not code or live services released here.

### Electronic Design Studio and SPICE

The internal workstation integrated KiCad symbol discovery, KiCad CLI/pcbnew, Konnect, and SPICE toolchains for the generation and inspection of supported synthetic designs. Tested artifact paths included:

- editable schematics and PCB sources;
- BOM and netlist generation and parity checks;
- SVG engineering previews;
- ERC/DRC reports and Gerber/drill packages for supported fixture designs;
- passive divider simulation and separate deterministic checks with ngspice and BetterSPICE;
- AC response evidence and browser rendering for an ideal passive fixture.

One recorded fixed passive-divider case at 50 Hz with normalized input produced approximately 2.375856556 mV in the analytic, ngspice and BetterSPICE calculations. Seven AC samples were recorded. This demonstrates that one scoped simulation and evidence workflow worked; it does not validate arbitrary PCB synthesis, real hardware or all solver results.

### Engineering agents, MCP and verification pipelines

Research includes an engineering MCP gateway, scoped tool access, model/skill inventory, independently reviewed candidate generation, bounded retries, isolated baseline-versus-candidate build gates, numerical regression evidence and persistent scheduling. A historical gateway test initialized and listed 11 tools; Codex CLI 0.174.0 reported six enabled MCP registrations. Registration is not proof of successful execution for every MCP.

Other integration research includes Serena, Ghidra/PyGhidra, GhidraMCP, radare2/r2mcp, r2ai/decai, ReVa, siliXon, BetterSPICE and Sculta. Binary-analysis research used authorized synthetic fixtures; local CAD work evaluated scoped exports and dimensioned geometry. Agent-quality/skill-management research included reviewed fingerprints, staged variants, Unslop, Ponytail and Elephant-Goldfish Model. Upstream tools, model weights, third-party skill bundles and their licenses are not redistributed here.

### Unified web workspace and provider adapters

The internal Control Center moved from historical Windows/Tkinter clients toward an authenticated bilingual web workspace. Selected internal local chat, live telemetry, model registry, engineering result panels, artifact downloads, project scheduling and evidence dashboards were exercised. New feature acceptance remains revision-specific.

Optional catalog and routing research covered Codex, NVIDIA NIM, OpenRouter, Gemini, Cloudflare and LiteLLM. Catalog access, account entitlement, model execution, budget policy and independent acceptance are separate concerns. None is automatically activated by this open-source edition.

### Security and engineering safety

The internal project explored authenticated sessions, SecureKey, least-privilege tool execution, project-scoped sandboxing, skill-tree integrity, request limits, audit redaction, and staged deployment/rollback. The archived full production/host security gate remained incomplete. No deployment configuration, raw audit data or actual infrastructure access details are included in this repository.

## Quick start

### Requirements

- Python 3.10 or later (offline checks verified with Python 3.12.16).
- No Python package installation is required for the initial core or offline tests.
- Optional: NVIDIA drivers and `nvidia-smi` on PATH for actual GPU inventory.
- Optional: an independently installed and configured local-only Ollama instance for inference or benchmarks.
- Linux systemd is required only if an operator chooses to adapt and install the generated user unit.

```bash
git clone https://github.com/cturna/Turna-AI-Center.git
cd Turna-AI-Center
python3 test_core.py
```

Start with offline tests: no models, GPU, external services, or credentials are required.

### Engineering calculation

```bash
python3 server/portal/engineering_calc.py shunt '{"resistance_mohm":2,"current_a":20}'
```

Expected JSON:

```json
{
  "voltage_mv": 40.0,
  "power_w": 0.8
}
```

### Read-only GPU inventory

```bash
python3 tools/gpu_inventory.py --self-test
python3 tools/gpu_inventory.py
```

The second command queries detected hardware and will report an unavailable/error state if the required NVIDIA tooling is absent.

### Offline model advisor example

```python
from server.portal.adaptive_router import select

# Synthetic inventory, not measured hardware.
decision = select(
    "Explain a 12V LED circuit",
    "auto",
    [{"gpu": 1, "models": [{"name": "qwen3:8b"}]}],
    [{"index": 0, "utilization_pct": 5}],
    [1],
    objective="balanced",
    language="en",
)
print(decision["selected"])
```

### Offline route planner (fail closed by default)

```bash
mkdir -p local
python3 orchestrator/orchestrator.py \
  --task orchestrator/task.example.json \
  --routes orchestrator/routes.example.json \
  --db local/decisions.db
```

The example routes are intentionally disabled and have unverified costs; the planner returns `BLOCKED` with exit code 2. To use the runner, prepare a reviewed local configuration with an explicitly approved local model name, enable only the intended local route, and use your trusted local Ollama instance. Run `python3 orchestrator/runner.py --help` for the job/route/model arguments. Never mark cloud or paid routes as verified merely to bypass this policy.

### GPU unit preview and benchmark

```bash
# Preview available GPU mapping; does not launch a worker.
python3 server/ollama_instances.py
# Read local model catalog from an already configured GPU worker.
python3 server/model_benchmark.py --port 11502
# Run only after verifying the selected local model is installed and worker idle.
python3 server/model_benchmark.py --port 11502 --model qwen3.5:4b \
  --repeat 3 --confirm-isolated-idle --output local/benchmark.json
```

The benchmark writes a new output file and uses a bounded synthetic prompt. The model name and port are examples from the supported local configuration; substitute only appropriately configured local values. The test job consumes compute and may unload a model; do not run it during a production workload.

## Repository structure

```text
Turna-AI-Center/
├── LICENSE                         Apache 2.0
├── README.md
├── CONTRIBUTING.md
├── SECURITY.md
├── test_core.py                    Offline verification entrypoint
├── orchestrator/
│   ├── orchestrator.py             Offline route planner and SQLite decisions
│   ├── runner.py                   Explicit local text inference worker
│   ├── routes.example.json         Disabled-by-default example routes
│   └── task.example.json           Synthetic task example
├── tools/
│   └── gpu_inventory.py            NVIDIA read-only inventory
└── server/
    ├── gpu_scheduler.py            Cooperative single-GPU reservation
    ├── ollama_instances.py         Dual-GPU unit and mapping preview
    ├── node_agent.py               Loopback-only telemetry
    ├── connection_doctor.py        Read-only topology diagnostics
    ├── model_benchmark.py          Local fixed-prompt benchmark
    ├── portal/
    │   ├── adaptive_router.py      TR/EN local model advisor logic
    │   ├── engineering_calc.py      Deterministic CLI calculations
    │   └── test_adaptive_router.py
    └── validation/
        ├── scheduler_numerical.py  Numeric reference fixtures
        └── test_scheduler_numerical.py
```

## Validation and limitations

**Public release checkpoint: 22 December 2026.** All ten groups in the offline test entrypoint passed on Python 3.12.16. A fresh rerun of the checkpoint's source was recorded on the same date; [read the actual transcript](docs/evidence/public-core-20261222.txt) and [Git blob manifest](docs/evidence/source-manifest-20261222.txt).

| Offline test group | Result |
|---|---|
| NVIDIA inventory parser | PASS |
| GPU lease planner | PASS — 11 synthetic checks |
| Ollama unit generation | PASS — 7 unit tests |
| Connection doctor | PASS — 6 unit tests |
| Model benchmark | PASS — 6 unit tests |
| Deterministic engineering calculator | PASS — valid and invalid inputs |
| Offline planner | PASS — 11 synthetic checks |
| Local text runner | PASS — fallback, persisted retry, high-risk rejection, duplicate/port/cloud-tag guards |
| Adaptive advisor | PASS — 9 unit tests |
| Numerical scheduler fixtures | PASS — 5 unit tests |

Some groups contain multiple assertions/subcases. The table counts test groups rather than representing them as a single comparable accuracy score. No physical GPU run, actual Ollama workload, portal deployment, cloud request, manufacturing release or complete security acceptance was performed in this public release validation.

The larger deterministic engine and its simulator/unit-conversion dependencies are intentionally excluded from this first release because they were not independently runnable in the release environment. The broader EDA/CAD and web systems will need separately tested packaging.

## Development history

| Period | Milestone |
|---|---|
| v0.1–DEV8 | Windows AI routing, monitoring, checkpoint utilities, Linux telemetry, GPU inventory and isolated Ollama instance tooling |
| DEV9–DEV10 | Bilingual modular workspace, model verification, tool management, hybrid inference and native/web telemetry |
| DEV11–DEV13 | Guarded persistent queue, source-range proposals, isolated build gates, independent numerical evidence and engineering scheduler |
| DEV14–DEV17 | Engineering MCP gateway, EDA fixtures, binary-artifact inventory, deterministic Engineering Accuracy and Skill Manager |
| DEV18–DEV20 | Web-first architecture, reviewed skill routing, security staging and unified Control Center visual layer |
| DEV21–DEV22 | Adaptive local engine, design workbench, real supported EDA/SPICE artifact checks, parallel-review candidates, Hugging Face model evaluation and CAD research |
| 20 Dec 2026 | Updated hardware and recorded dual-RTX-3050 local / hybrid inference |
| 22 Dec 2026 | Independent Apache-2.0 public core, reviewed source selection, fresh history, documentation, and offline verification |

## Roadmap

- [x] Publish an independent source-reviewed core with reproducible offline checks.
- [ ] Expand model capability and GPU scheduling interfaces with generic worker configuration.
- [ ] Add independently reproducible CI coverage, portable configuration examples and benchmark evidence formats.
- [ ] Package validated deterministic tools and simulator dependencies with numerical regression fixtures.
- [ ] Release a separately reviewed, minimal authenticated web workspace without deployment-specific credentials or data.
- [ ] Publish scoped MCP/EDA/CAD integrations with clear provenance, export constraints and dependency licenses.
- [ ] Improve independent review and sandboxed engineering workflows with reliable rollback and explicit approval.
- [ ] Build a community of contributors around verifiable engineering AI, reproducible measurements and responsible automation.

## Contributing and license

Feedback, reproducible test cases, documentation improvements and focused pull requests are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md) before sharing research data or issues.

Turna AI Center is licensed under the [Apache License 2.0](LICENSE). The license covers this repository's released code and documentation. No rights to upstream model weights, external services or proprietary tools are granted. Product names and trademarks belong to their respective owners; mentions of third-party tools do not imply endorsement or affiliation.

Maintainer: [cturna](https://github.com/cturna). Independent engineering research.
