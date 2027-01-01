# Reproduction of our dev run

The main `README.md` gives the commands for the organisers' kit as it is. This folder
holds what our own run of the 29 dev tasks used in addition. None of these files is
loaded by the harness.

| Folder | Content |
|---|---|
| `neon_proxy/` | The local pass-through proxy to OpenRouter and its offline test |
| `office_tasks/` | The start-up fixes for the five dev tasks with office applications |
| `tests/` | The offline test of the end check |

Paths below assume that the kit (`ple`) and this entry lie side by side and that you are in `ple`.

## 1. Model route: OpenRouter "flex" tier through a local proxy

`neon_proxy/passthrough2.py` listens on the Docker bridge address (`172.17.0.1:4011`)
and sends each call to OpenRouter. It uses the Python standard library only.

- **Route.** Model `google/gemini-4-neon`, provider order `google-ai-studio/flex`,
  no fallback to another provider. "Flex" is the half-price tier; our cost of
  USD 2.52 per task is on this tier.
- **Reasoning.** It hands Gemini's encrypted reasoning back with each tool call, in
  the form that Hermes knows.
- **Spending limit.** The process refuses further calls (HTTP 402) when its own bill
  reaches the limit. We started a new process for each task, with a limit of USD 8.
- **Log.** One line per call with numbers only (status, seconds, tokens, cost). It
  never logs content.

```bash
python3 ../ple-hermes-endcheck-neon/reproduce/neon_proxy/test_passthrough2.py     # offline test, no paid call
export OPENROUTER_API_KEY=<your key> MODEL_PROXY_KEY=$(openssl rand -hex 24)
bash ../ple-hermes-endcheck-neon/reproduce/neon_proxy/start.sh 8 &
```

Settings file for the evaluator (`local.env`; the judge is Claude Opus 5.5 at Anthropic's API):

```
MODEL_PROXY_URL=http://172.17.0.1:4011
MODEL_PROXY_KEY=<the value from above>
JUDGE_BASE_URL=https://api.anthropic.com/v1
JUDGE_API_KEY=<your Anthropic key>
JUDGE_MODEL=claude-opus-5-5
```

One task, as in our run:

```bash
uv run python eval/run.py ../ple-hermes-endcheck-neon --env-file local.env --trials 1 --no-export \
  --tasks lv-cable-sizing --tasks-dir <tasks folder of dataset commit a10b6d1b56534e2b029615b9df903e13d0a20ad7>
```

## 2. The five tasks with office applications

`permission-to-operate-memo`, `pre-application-capacity-response`,
`backfeed-energization-reply`, `solar-supplemental-review` and
`solar-witness-test-package` did not start reliably on our computer (6 cores, a slow
disk). `office_tasks/patch_office_tasks.sh` makes a patched copy of the five task
folders. The downloaded dataset is not changed. Applications, data, task text and
graders are not changed.

| Change | Tasks | Why |
|---|---|---|
| One Dockerfile line: only `mysqld` goes to the background, not the whole command list before it | all five | The build step could end before the package install, the user creation and the database setup were done |
| `task.toml`: `start_period_sec` 600 to 2400 | all five | The applications needed about 1000 s to start; the health check allowed 720 s |
| The environment starts from the finished image of the patched folder | the two solar tasks | The image holds 32 GB; this way the evaluator does not build it again |
| Two waiting limits in the start script: 360 s to 1500 s and 300 s to 900 s | the two solar tasks | The project application needed about 560 s; at 360 s the start script ended with an error and all applications stopped |

```bash
T=<tasks folder of the dataset>; P=$PWD/office_patched; R=../ple-hermes-endcheck-neon/reproduce/office_tasks
bash $R/patch_office_tasks.sh $T $P                                   # step 1: patched copy of the five folders
for t in solar-supplemental-review solar-witness-test-package; do      # step 2: build the two solar images once
  docker build -t ple-keep-$t:patched $P/$t/environment
done
bash $R/patch_office_tasks.sh $T $P solar                             # step 3: the solar tasks start from these images
uv run python eval/run.py ../ple-hermes-endcheck-neon --env-file local.env --trials 1 --no-export \
  --tasks permission-to-operate-memo --tasks-dir $P
```

What we checked: step 1 gives folders identical to the ones of our run, and step 3
gives the same Dockerfile except for its comments and the image tag (our tag was a
hash of the folder). We did not run the `docker build` of step 2 again from this script.

**Build time of the other tasks.** The evaluator allows one hour to build a task
environment. Some took longer on our computer. We built those first, with no limit,
so that Docker's build cache held every layer:

```bash
docker build $T/engineers-estimate-check/environment
```

## 3. Offline test of the end check

`tests/e2e.py` runs the real `hermes` program against a scripted model, with a
sandbox ([bubblewrap](https://github.com/containers/bubblewrap), `bwrap`) in place of
the task container. It makes no network call. It needs Hermes v0.22.2, installed as
in `submission.yaml`:

```bash
H=$HOME/hermes-test; E=$PWD/../ple-hermes-endcheck-neon
git clone --depth 1 --branch v0.22.2 https://github.com/NousResearch/hermes-agent $H/hermes
test "$(git -C $H/hermes rev-parse HEAD)" = d923a5eb487a17c0a68801bba9ef0f56c81040a8
(cd $H/hermes && UV_PROJECT_ENVIRONMENT=$H/venv uv sync --locked --no-dev --extra anthropic --extra mcp --python 3.14)
$H/venv/bin/python $E/thinking_patch.py $H/hermes
(cd $E && HV=$H/venv $H/venv/bin/python -B reproduce/tests/e2e.py)
```

Expected last line: `10 of 10 pass`. The cases: clean files, a broken JSON file, cells
with words in place of values, a missing template name, a repair that fails, the
limit of 12 rounds, the switch off, an MCP task, scratch files, and too little time
left. The test uses ports 4996 and 4997.

The offline test of the restart guards is not in this folder.
