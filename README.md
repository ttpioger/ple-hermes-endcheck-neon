# ple-hermes-endcheck-neon: Hermes Agent on Gemini 4 Neon, with restart guards, pictures and an end check

This entry wraps [hermes-agent](https://github.com/NousResearch/hermes-agent)
(`v0.22.2`, commit pinned in `submission.yaml`) as a harness for the
Google-sponsored model `google-cloud/gemini-4-neon`. It starts from the
organisers' sample `sample_submissions/hermes-opus`. `taskbridge.py`,
`thinking_patch.py` and the `install` command are the same as in the sample.

## What the entry adds to the sample

All parts are general. No file of the harness holds content of a task; only
`artifacts/`, the exported results of the public dev tasks, does, and the harness
never reads it. The harness never reads a grader file. The log lines that our
code adds hold counts, states and, after a fault, a short error message. As in
the sample, the error output of Hermes also goes to the task log.

These parts are insurance. We measured no score gain from them on Gemini 4 Neon.

| Part | Switch in `submission.yaml` | What it does |
|---|---|---|
| Restart on error | `RESTART_ON_ERROR: "1"` | A Hermes session that ends with an error gets a successor. The new session has an empty context and continues from the files in the work directory. Its query is the task text plus `restart.md`. |
| Restart on no file | `RESTART_ON_EMPTY: "1"` | A session that ends normally but wrote no file gets a successor (`empty.md`). |
| Restart on missing deliverable | `RESTART_ON_MISSING: "1"` | When the task text names one deliverable path and that path is empty after a normal end, a successor gets the path and a list of the files written (`missing.md`). |
| Pictures | `VISION: "1"` | Hermes's image tool is on. Hermes is told that the model reads images, so a picture goes to the model itself, not to a side call that gives back a text description. Pictures keep their size up to 4096 pixels and 2 MB. |
| End check | `END_CHECK: "1"` | After a normal end, `endcheck.py` opens the delivered files. It uses the Python standard library only and makes no model call. Only with a finding, the same Hermes session continues for at most 12 rounds with `broken.md`. |
| Thinking level | `REASONING_EFFORT: "high"` | The level that the model calls ask for. |

Limits of the guards: at most 2 restarts for each task, each only if 1800 s of
task time are left. For a task with MCP servers, only the restart on error runs:
such a task can deliver through a tool, and a second session could repeat an
action. The end check starts only if 900 s are left. The answer of the work
session stays the final message.

### What the end check finds

A delivered file is a new file whose name the task text contains, or a new file
under the one deliverable path that the task text names.

- A file that does not parse as its format (JSON, CSV, zip and its members, XML,
  SVG, the main part of Office and OpenDocument files) or that is empty.
- A PDF, DXF or picture without the marks of its format. The content of these
  files is not read, so a damaged file with correct marks passes.
- A name that is missing against a template of the task with the same file name
  (keys of a JSON template, columns of a CSV template, sheets of an XLSX template).
- A column that the task text states for a CSV file and that the file does not have.
- Three or more cells that hold words such as "per clause" or "TBD" in place of a value.

When it finds nothing, the cost is two file searches and the file reads. No
model call is made.

## Results on the 29 dev tasks

One run per task, thinking level "high", judge Claude Opus 5.5. The mean score is
0.605. A task took 24 minutes on average (median 20, longest 55). The model cost
USD 73.02 in all, USD 2.52 per task, on OpenRouter's half-price "flex" tier; the
judge is not included.

| Dev task | Score |
|---|---|
| `backfeed-energization-reply` | 1.000 |
| `data-center-site-model` | 1.000 |
| `solar-witness-test-package` | 1.000 |
| `data-hall-mep-routing-offset` | 0.963 |
| `landscape-sheet-revision` | 0.961 |
| `data-hall-device-takeoff` | 0.949 |
| `data-hall-mep-routing` | 0.925 |
| `lv-cable-sizing` | 0.827 |
| `frame-extension-method` | 0.788 |
| `fire-test-validation-memo` | 0.769 |
| `emergency-spillway-check` | 0.730 |
| `solar-supplemental-review` | 0.714 |
| `fill-compaction-acceptance` | 0.630 |
| `engineers-estimate-check` | 0.543 |
| `les-mesh-resolution` | 0.524 |
| `permission-to-operate-memo` | 0.523 |
| `foundation-strategy` | 0.516 |
| `fire-solve-convergence` | 0.450 |
| `shoring-design-verification` | 0.393 |
| `footing-settlement-verification` | 0.387 |
| `heat-rejection-life-cycle-cost` | 0.371 |
| `mv-conveyance-study` | 0.350 |
| `wind-diaphragm-shear` | 0.333 |
| `seismic-diaphragm-shear` | 0.329 |
| `cooling-water-flush-plan` | 0.322 |
| `roof-deck-design` | 0.314 |
| `division-26-specifications` | 0.308 |
| `pre-application-capacity-response` | 0.308 |
| `eor-review-corrections` | 0.305 |
| **Mean of 29** | **0.605** |

A single run says little about a single task: four runs of
`frame-extension-method`, with near-identical harnesses, scored 0.788, 0.369,
0.789 and 0.789. We repeated `wind-diaphragm-shear` once because the first run
went through a network outage of ours (0.310); the table holds the second run,
as decided before it started.

The files that the agent delivered are in `artifacts/`, one folder per task.
`artifacts/manifest.json` holds the scores and the hash of every harness file at
the time of the run. Three things differ from that state, and none changes what
runs: `README.md` was edited, `harness.py` was added, which the server does not
load, and the folder `reproduce/` was added, which the harness does not read. The
kit therefore prints the warning "the harness changed after these artifacts were
made" and names these files. The manifest names commit `9c097f4`. In this history it is `33c599d`: we
rewrote the commits once, only to replace the author's e-mail address.

## Setup and reproduction

You need Linux with [Docker](https://docs.docker.com/engine/install/),
[uv](https://docs.astral.sh/uv/) and read access to the gated
[dev dataset](https://huggingface.co/datasets/google/physical-engineerings-last-exam).

1. Clone the organisers' kit and this entry side by side, and install Harbor, which runs the tasks:

   ```bash
   git clone https://github.com/google-research/ple.git
   git clone https://github.com/ttpioger/ple-hermes-endcheck-neon.git
   cd ple
   git checkout 40357c9
   uv tool install harbor==0.20.0 --with websockets
   export HF_TOKEN=<your Hugging Face read token>
   ```

   The kit installs the harness itself, by the `install` command in `submission.yaml`.

2. Start the kit's model proxy. It serves Gemini 4 Neon and the judge from your Google Cloud project:

   ```bash
   gcloud auth application-default login
   export VERTEXAI_PROJECT=<your-gcp-project> MODEL_PROXY_KEY=$(openssl rand -hex 24)
   kit/model_proxy/start.sh &
   export MODEL_PROXY_URL=http://localhost:4000
   ```

3. Check the entry and the saved results. The first command makes a few model calls, the second none:

   ```bash
   uv run python -m kit check ../ple-hermes-endcheck-neon --cancel-test
   uv run python -m kit artifacts ../ple-hermes-endcheck-neon
   ```

4. Run one task, then all 29. `--no-export` leaves the committed `artifacts/` as they are:

   ```bash
   uv run python eval/run.py ../ple-hermes-endcheck-neon --tasks lv-cable-sizing --trials 1 --no-export
   uv run python eval/run.py ../ple-hermes-endcheck-neon --no-export
   ```

   The scores are printed and written to `runs/<name>-<time>/results.json`.

How our run differs from these commands (scripts and exact steps: [`reproduce/README.md`](reproduce/README.md)):

- **Model route.** Neon ran through OpenRouter (Google AI Studio, "flex" tier) behind
  a local pass-through proxy, not through the kit's proxy. The judge was called at
  Anthropic's API. The proxy, its offline test and the settings file are in
  `reproduce/neon_proxy/`.
- **Dataset.** We used commit `a10b6d1b56534e2b029615b9df903e13d0a20ad7`. The kit takes
  the latest commit; to fix it, download that commit and pass its `tasks/` folder
  with `--tasks-dir`.
- **Five tasks with office applications** did not start reliably on our computer:
  `permission-to-operate-memo`, `pre-application-capacity-response`,
  `backfeed-energization-reply`, `solar-supplemental-review` and
  `solar-witness-test-package`. We corrected their start-up only (one user-creation
  fault, longer waiting limits, two prebuilt images). Applications, data and graders
  are unchanged. `reproduce/office_tasks/patch_office_tasks.sh` makes the same changes.
- **Build time.** The evaluator allows one hour to build a task environment. Some
  took longer on our computer, so we built them first with `docker build`. The images
  of the office tasks take 23 to 32 GB each.

## How it works

For each task, `serve.py`:

1. Creates an isolated Hermes home directory with `config.yaml` and the `task_env` plugin.
2. Starts a `taskbridge.Relay`, so the `hermes` subprocess reaches the task container over local HTTP.
3. Runs `hermes chat --query-file <instruction> --format stream-json` with a `--run-budget`, so Hermes's wrap-up notice arrives before the task deadline.
4. Applies the restart guards, then the end check.
5. Returns the final answer as `final_message` and, after a normal end, reports
   the token usage. After an exception or a cancel no usage is reported.

The `task_env/` plugin is a Hermes terminal backend. It runs every shell command
in the task container through the relay. Hermes's file tools use the terminal
backend, so they also work in the task container. When a task has MCP servers,
`serve.py` puts their relay URLs into `config.yaml`.

Hermes toolsets that need the internet, a browser, a desktop or a person are
off (`DISABLED_TOOLSETS` in `serve.py`).

## Files

| File | Purpose |
|---|---|
| `submission.yaml` | Clones the pinned `hermes-agent` release, checks its commit, installs it into `/opt/harness/venv` with `uv` from its lock file, patches it, and starts `serve.py` |
| `serve.py` | The server that `submission.yaml` starts, with the agent loop `solve`: per-task Hermes configuration, the Hermes run, the restart guards and the end check |
| `harness.py` | The same loop under the name that the competition rules list; a wrapper around `serve.solve` and `taskbridge.py` |
| `endcheck.py` | The checks of the end check (standard library only) |
| `restart.md`, `empty.md`, `missing.md`, `broken.md` | The general notes for a successor session and for the repair |
| `task_env/` | Hermes terminal backend that sends shell and file operations to the task container; also keeps the size of pictures |
| `taskbridge.py` | Serve protocol and local HTTP relay (from the sample) |
| `thinking_patch.py` | Install-time patch of the sample; it has an effect only for Claude models |
| `artifacts/` | The exported results of the 29 dev tasks; not read by the harness |
| `reproduce/` | What our own dev run used in addition: the OpenRouter proxy, the start-up fixes of five tasks, the offline test; not read by the harness |
| `LICENSE` | Apache License 2.0 |

`serve.py` needs only `websockets`, which the lock file of `hermes-agent`
installs. No other dependency is added.

## Tests

We tested the end check and the guards offline, with the real `hermes` program and
a scripted model. The test of the end check is `reproduce/tests/e2e.py`
(`reproduce/README.md`, section 3, has the commands; expected result: 10 of 10 cases
pass). The test of the restart guards is not in this repository. The end-check test covers clean files, a broken JSON file, cells with words in
place of values, a missing template name, a repair that fails, the limit of 12
rounds, the switch off, an MCP task, scratch files, and too little time left.

## Licence

Apache License 2.0. See `LICENSE`. The files from the sample keep their
copyright header.
