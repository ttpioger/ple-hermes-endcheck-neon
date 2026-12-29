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
| `serve.py` | Per-task Hermes configuration, the Hermes run, the restart guards and the end check |
| `endcheck.py` | The checks of the end check (standard library only) |
| `restart.md`, `empty.md`, `missing.md`, `broken.md` | The general notes for a successor session and for the repair |
| `task_env/` | Hermes terminal backend that sends shell and file operations to the task container; also keeps the size of pictures |
| `taskbridge.py` | Serve protocol and local HTTP relay (from the sample) |
| `thinking_patch.py` | Install-time patch of the sample; it has an effect only for Claude models |
| `LICENSE` | Apache License 2.0 |

`serve.py` needs only `websockets`, which the lock file of `hermes-agent`
installs. No other dependency is added.

## Tests

An offline test with the real `hermes` program and a scripted model covers the
end check and the guards: clean files, a broken JSON file, cells with words in
place of values, a missing template name, a repair that fails, the limit of 12
rounds, the switch off, an MCP task, scratch files, and too little time left.

## Licence

Apache License 2.0. See `LICENSE`. The files from the sample keep their
copyright header.
