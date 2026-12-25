# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Hermes agent harness that runs one `hermes chat` process per task.

The `task_env` plugin runs Hermes terminal commands in the task container, and
Hermes file tools operate through that terminal. The task's MCP servers are
reached through the local relay.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import pathlib
import re
import shlex
import shutil
import tempfile
import time
from typing import Any

import endcheck
import taskbridge

HERE = pathlib.Path(__file__).resolve().parent
HERMES = "/opt/harness/venv/bin/hermes"
# hermes's own default turn cap: the task's time limit is what ends a run
MAX_TURNS = 500
# hermes is told to wrap up this long before the limit: at max effort one model
# call can take minutes
BUDGET_MARGIN_SEC = 600
STOP_BEFORE_SEC = 60
# Claude models come with an Anthropic endpoint (ANTHROPIC_BASE_URL) and use
# hermes's Anthropic provider. Any other model uses an OpenAI-compatible
# provider on MODEL_BASE_URL, defined in config.yaml under this name.
OPENAI_PROVIDER = "task-model"
OPENAI_KEY_ENV = "TASK_MODEL_API_KEY"
# thinking_patch.py makes hermes send Claude's earlier signed thinking back to
# the endpoint this variable names (otherwise hermes strips it for any endpoint
# but Anthropic's own)
NATIVE_THINKING_ENV = "HERMES_NATIVE_THINKING_BASE_URL"
# request timeout of hermes's side calls (the compressor's summary, image
# descriptions), and how long the summary may stream nothing: at max effort it
# can think for minutes before its first token
AUX_TIMEOUT_SEC = 1800
# Request timeout and stream-idle timeout for model calls, raised from hermes's
# defaults (1800 s and 90 to 180 s) so a max-effort reply that thinks silently
# for minutes is not cut off. They are set both in the provider config and in
# the environment, which some hermes code paths read instead.
REQUEST_TIMEOUT_SEC = 3600
STREAM_IDLE_SEC = 1800
TIMEOUTS = {
    "request_timeout_seconds": REQUEST_TIMEOUT_SEC,
    "stale_timeout_seconds": STREAM_IDLE_SEC,
}
TIMEOUT_ENV = {
    "HERMES_API_TIMEOUT": str(REQUEST_TIMEOUT_SEC),
    "HERMES_STREAM_STALE_TIMEOUT": str(STREAM_IDLE_SEC),
    "HERMES_API_CALL_STALE_TIMEOUT": str(STREAM_IDLE_SEC),
    "HERMES_STREAM_READ_TIMEOUT": str(STREAM_IDLE_SEC),
}
# Claude's context window, which the compressor's summary call is told (any
# other model's window hermes looks up itself)
CLAUDE_CONTEXT = 1_000_000
# turns a delegated subagent may take (hermes's default is 250)
DELEGATE_MAX_ITERATIONS = 50
# The model's highest reasoning level, as the evaluation server picks for a
# request that names none: max for Claude and GLM, high for the others (Gemini
# and gpt-oss refuse max). REASONING_EFFORT overrides it.
HIGHEST_EFFORT = (("claude", "max"), ("glm", "max"))
# Toolsets switched off: they need the internet, a display or a person, keep
# state between runs, or are not needed for one task in a container.
DISABLED_TOOLSETS = [
    "web",
    "search",
    "x_search",
    "browser",
    "vision",
    "video",
    "image_gen",
    "video_gen",
    "tts",
    "memory",
    "session_search",
    "cronjob",
    "clarify",
    "code_execution",
    "computer_use",
    "kanban",
    "connections",
]
# VISION "1": hermes's image tool (`vision_analyze`) is on, and hermes is told
# that the model reads images. Without that entry hermes looks the model up in an
# online catalogue, which the serve container cannot reach, and then sends the
# picture to a side call that gives back only a text description.
VISION = os.environ.get("VISION") == "1"
# Base64 size up to which a picture stays as it is; hermes's default is 256 KB. The
# limit in pixels is VISION_MAX_PIXELS in task_env.
VISION_EMBED_BYTES = 2 * 1024 * 1024


# Second pass (SECOND_PASS "1"): when hermes ends its work, a new hermes session
# with an empty context checks and corrects the deliverables. Its query is the
# task text plus the general checker rule in second_pass.md, which holds no
# content of any task. It starts only if this much task time is left.
SECOND_PASS = HERE / "second_pass.md"
SECOND_PASS_MIN_SEC = 1800


def second_pass_wanted(session: taskbridge.Session, done: Any) -> bool:
  """Tells whether the checker session starts after the first one.

  Args:
    session: The active task session.
    done: The `Finished` result of the first hermes run.

  Returns:
    True when `SECOND_PASS` is "1", the first run ended by itself with exit
    code 0, the task is not cancelled, and `SECOND_PASS_MIN_SEC` is left.
  """
  if os.environ.get("SECOND_PASS", "0") != "1":
    return False
  if session.cancelled.is_set() or done.stopped or done.code != 0:
    return False
  left = session.time_left()
  return left is None or left >= SECOND_PASS_MIN_SEC


# Restart (RESTART_ON_ERROR "1"): when a hermes session ends by itself with an
# error (exit code not 0), a new hermes session with an empty context continues
# the work from the files in the working directory. Its query is the task text
# plus the general note in restart.md, which holds no content of any task. At
# most RESTART_MAX new sessions start, each only if this much task time is left.
RESTART = HERE / "restart.md"
RESTART_MAX = 2
RESTART_MIN_SEC = 1800


def restart_wanted(session: taskbridge.Session, done: Any, count: int) -> bool:
  """Tells whether a new session starts after one that ended with an error.

  Args:
    session: The active task session.
    done: The `Finished` result of the last hermes run.
    count: The number of restarts made so far.

  Returns:
    True when `RESTART_ON_ERROR` is "1", fewer than `RESTART_MAX` restarts were
    made, the last run ended by itself with an exit code other than 0, the task
    is not cancelled, and `RESTART_MIN_SEC` is left.
  """
  if os.environ.get("RESTART_ON_ERROR", "0") != "1" or count >= RESTART_MAX:
    return False
  if session.cancelled.is_set() or done.stopped or done.code == 0:
    return False
  left = session.time_left()
  return left is None or left >= RESTART_MIN_SEC


# Empty delivery (RESTART_ON_EMPTY "1"): when a hermes session ends by itself
# with exit code 0 and no file under the work directory is newer than the start
# of the task, a new hermes session with an empty context does the task again.
# Its query is the task text plus the general note in empty.md, which holds no
# content of any task. The check does not run for a task with MCP servers: such
# a task can deliver through a tool, and a second session could repeat an
# action. Restarts of both kinds share the limit RESTART_MAX.
EMPTY = HERE / "empty.md"


async def empty_wanted(
    session: taskbridge.Session, done: Any, count: int, since: float
) -> bool:
  """Tells whether a new session starts after one that wrote no file.

  Args:
    session: The active task session.
    done: The `Finished` result of the last hermes run.
    count: The number of restarts made so far.
    since: Unix time of the start of the task.

  Returns:
    True when `RESTART_ON_EMPTY` is "1", fewer than `RESTART_MAX` restarts were
    made, the last run ended by itself with exit code 0, the task is not
    cancelled, it has no MCP server, `RESTART_MIN_SEC` is left, and the work
    directory holds no file newer than `since`. False when the check fails.
  """
  if os.environ.get("RESTART_ON_EMPTY", "0") != "1" or count >= RESTART_MAX:
    return False
  if session.cancelled.is_set() or done.stopped or done.code != 0:
    return False
  if session.mcp_servers:
    return False
  left = session.time_left()
  if left is not None and left < RESTART_MIN_SEC:
    return False
  command = (
      f"set -o pipefail; find {shlex.quote(session.workdir)} -xdev -type f"
      f" -newermt @{int(since)} -print -quit | wc -c"
  )
  try:
    found = await session.exec(command, timeout_sec=120)
  except taskbridge.TaskError as exc:
    await session.log(f"empty check: not made, {str(exc)[:200]}")
    return False
  size = str(found.get("output") or "").strip()
  failed = found.get("exit_code") != 0 or found.get("timed_out")
  if failed or not size.isdigit():
    await session.log(
        f"empty check: not made, exit code {found.get('exit_code')}"
    )
    return False
  await session.log(
      "empty check: no new file" if size == "0" else "empty check: new file"
  )
  return size == "0"


# Named path (RESTART_ON_MISSING "1"): when a hermes session ends by itself with
# exit code 0 and the task text names one deliverable path, the harness checks
# that path in the task container. If nothing is there, a new hermes session
# with an empty context gets the task text plus the note in missing.md. The note
# gets the path and a list of the files that were written since the task
# started, so the new session can see where the earlier work is. The rule for
# the path comes from the wording of the task text only; the note holds no
# content of any task. A task text that names no path, or more than one, gets no
# check. Not for a task with MCP servers. The limit RESTART_MAX is shared.
MISSING = HERE / "missing.md"
NAMED_PATH = re.compile(
    r"deliverables?\s+(?:to|at|in|under)\s+`(/[^`\s]+)`", re.IGNORECASE
)
LIST_MAX = 40


def named_path(instruction: str) -> str | None:
  """Returns the one deliverable path that the task text names, else None."""
  found = set(NAMED_PATH.findall(instruction))
  return found.pop() if len(found) == 1 else None


async def missing_wanted(
    session: taskbridge.Session, done: Any, count: int, since: float
) -> tuple[str, str] | None:
  """Tells whether a new session starts because the named path is empty.

  Args:
    session: The active task session.
    done: The `Finished` result of the last hermes run.
    count: The number of restarts made so far.
    since: Unix time of the start of the task.

  Returns:
    `(path, files)` when `RESTART_ON_MISSING` is "1", fewer than `RESTART_MAX`
    restarts were made, the last run ended by itself with exit code 0, the task
    is not cancelled, it has no MCP server, `RESTART_MIN_SEC` is left, the task
    text names one deliverable path, and that path is absent, an empty file, or
    a directory without a file. `files` lists the files written since `since`.
    None in every other case, also when the check fails.
  """
  if os.environ.get("RESTART_ON_MISSING", "0") != "1" or count >= RESTART_MAX:
    return None
  if session.cancelled.is_set() or done.stopped or done.code != 0:
    return None
  if session.mcp_servers:
    return None
  left = session.time_left()
  if left is not None and left < RESTART_MIN_SEC:
    return None
  path = named_path(session.instruction)
  if path is None:
    await session.log("delivery check: no named path")
    return None
  command = (
      f"set -o pipefail; p={shlex.quote(path)};"
      ' if [ -d "$p" ]; then find "$p" -type f -print -quit | wc -c;'
      ' elif [ -s "$p" ]; then echo 1; else echo 0; fi'
  )
  try:
    found = await session.exec(command, timeout_sec=120)
  except taskbridge.TaskError as exc:
    await session.log(f"delivery check: not made, {str(exc)[:200]}")
    return None
  size = str(found.get("output") or "").strip()
  failed = found.get("exit_code") != 0 or found.get("timed_out")
  if failed or not size.isdigit():
    await session.log(
        f"delivery check: not made, exit code {found.get('exit_code')}"
    )
    return None
  if size != "0":
    await session.log("delivery check: named path present")
    return None
  await session.log("delivery check: named path missing")
  listing = (
      f"cd {shlex.quote(session.workdir)} && find . -xdev -type f"
      f" -newermt @{int(since)} -printf '%p (%s bytes)\\n' | sort"
      f" | head -n {LIST_MAX}"
  )
  files = ""
  try:
    listed = await session.exec(listing, timeout_sec=120)
    if listed.get("exit_code") == 0 and not listed.get("timed_out"):
      files = str(listed.get("output") or "").strip()
  except taskbridge.TaskError:
    pass
  return path, files[:6000] or "(no file found)"


# First-session rules (FIRST_RULES "1"): the general work rules in first.md are
# added to the task text of every session that starts with an empty context.
# They ask for a check script that reads the saved files, a program search when
# the task states an objective, and small edits. The file holds no content of
# any task.
FIRST = HERE / "first.md"


def task_text(session: taskbridge.Session) -> str:
  """Returns the task text, with the work rules when `FIRST_RULES` is "1"."""
  if os.environ.get("FIRST_RULES", "0") != "1":
    return session.instruction
  return session.instruction + FIRST.read_text(encoding="utf-8")


# End check (END_CHECK "1"): when the work has ended by itself, a program in
# endcheck.py (standard library, no model call) opens the delivered files. A
# delivered file is a new file whose name the task text contains, or a new file
# under the one deliverable path that the task text names. A finding is a file
# that does not open as its format, a missing name of the given template with
# the same file name, a missing column that the task text states, or cells that
# hold words such as "per clause" in place of a value. Only with a finding, the
# same hermes session goes on for at most END_TURNS rounds with the note in
# broken.md. The answer of the first session stays the final message. Not for
# a task with MCP servers. The log gets kinds and counts, no content.
BROKEN = HERE / "broken.md"
END_MIN_SEC = 900
END_TURNS = 12
END_MAX_FILES = 40
END_MAX_BYTES = 10_000_000
END_MAX_TOTAL = 40_000_000
END_MAX_TEMPLATES = 20
END_MAX_FINDINGS = 20


def is_deliverable(path: str, instruction: str, named: str | None) -> bool:
  """Tells whether the task text asks for the file at `path`."""
  name = pathlib.PurePosixPath(path).name
  if named and (path == named or path.startswith(named.rstrip("/") + "/")):
    return True
  return len(name) >= 5 and "." in name[1:] and name in instruction


async def end_check(
    session: taskbridge.Session, since: float
) -> list[tuple[str, str, str]] | None:
  """Opens the delivered files and returns the findings of endcheck.

  Args:
    session: The active task session.
    since: Unix time of the start of the task.

  Returns:
    The findings as `(kind, path, detail)`, an empty list when the files are
    in order, or None when the check could not be made.
  """
  named = named_path(session.instruction)
  roots = [session.workdir]
  if named and not named.startswith(session.workdir.rstrip("/") + "/"):
    roots.append(named)
  where = " ".join(shlex.quote(r) for r in roots)
  size = f"-size -{END_MAX_BYTES}c"
  commands = (
      f"find {where} -xdev -type f -newermt @{int(since)} {size}"
      " -print 2>/dev/null | head -n 2000",
      f"find {where} -xdev -type f ! -newermt @{int(since)} {size}"
      " -ipath '*template*' -print 2>/dev/null | head -n 500",
  )
  listed = []
  try:
    for command in commands:
      found = await session.exec(command, timeout_sec=120)
      if found.get("timed_out"):
        await session.log("end check: not made, the file search timed out")
        return None
      listed.append(str(found.get("output") or "").splitlines())
  except taskbridge.TaskError as exc:
    await session.log(f"end check: not made, {str(exc)[:200]}")
    return None
  new = [p for p in listed[0] if is_deliverable(p, session.instruction, named)]
  delivered: dict[str, bytes] = {}
  total = 0
  for path in sorted(set(new))[:END_MAX_FILES]:
    try:
      data = await session.read_file(path)
    except taskbridge.TaskError:
      continue
    total += len(data)
    if total > END_MAX_TOTAL:
      break
    delivered[path] = data
  if not delivered:
    await session.log("end check: no delivered file found by name")
    return []
  names = {pathlib.PurePosixPath(p).name for p in delivered}
  for path, data in delivered.items():
    if path.lower().endswith(".zip"):
      try:
        names |= {
            pathlib.PurePosixPath(n).name for n in endcheck.members(data)
        }
      except Exception:  # a broken archive is a finding of the audit below
        pass
  inputs: dict[str, bytes] = {}
  for path in listed[1]:
    if len(inputs) >= END_MAX_TEMPLATES:
      break
    if pathlib.PurePosixPath(path).name in names and path not in delivered:
      try:
        inputs[path] = await session.read_file(path)
      except taskbridge.TaskError:
        continue
  try:
    findings = endcheck.audit(delivered, inputs, session.instruction)
  except Exception as exc:  # the check must never break the task
    await session.log(f"end check: not made, {type(exc).__name__}")
    return None
  kinds: dict[str, int] = {}
  for kind, _, _ in findings:
    kinds[kind] = kinds.get(kind, 0) + 1
  await session.log(
      f"end check: {len(delivered)} files opened, {len(inputs)} templates,"
      f" findings {json.dumps(kinds, sort_keys=True)}"
  )
  return findings


def end_check_wanted(session: taskbridge.Session, done: Any) -> bool:
  """Tells whether the end check runs after the last hermes run `done`."""
  if os.environ.get("END_CHECK", "0") != "1" or session.mcp_servers:
    return False
  if session.cancelled.is_set() or done.stopped or done.code != 0:
    return False
  left = session.time_left()
  return left is None or left >= END_MIN_SEC


# Snapshot (PASS_SNAPSHOT "1": dev runs only, never set in an entry that is
# submitted): before the checker session starts, the files written under the
# work directory since the task started go to the trial log as a gzip tar in
# base64. Offline grading of this state against the final state gives the effect
# of the checker alone. The tar holds what the model wrote, no file of the task.
SNAPSHOT_MAX_BYTES = 400_000
SNAPSHOT_CHUNK = 18_000
SNAPSHOT_FILE = "/tmp/.pass1_snapshot.tgz"


async def send_snapshot(session: taskbridge.Session, since: float) -> None:
  """Sends the files written since `since` to the trial log.

  Does nothing unless `PASS_SNAPSHOT` is "1". A failure is logged and never
  stops the task.

  Args:
    session: The active task session.
    since: Unix time of the start of the task.
  """
  if os.environ.get("PASS_SNAPSHOT", "0") != "1":
    return
  command = (
      f"set -o pipefail; cd {shlex.quote(session.workdir)} && find . -xdev"
      f" -type f -newermt @{int(since)} -size -{SNAPSHOT_MAX_BYTES}c -print0"
      f" | tar --null -czf {SNAPSHOT_FILE} -T -"
  )
  try:
    made = await session.exec(command, timeout_sec=120)
    if made.get("exit_code") != 0:
      await session.log(
          f"snapshot: not made, exit code {made.get('exit_code')}:"
          f" {str(made.get('output'))[:200]}"
      )
      return
    data = await session.read_file(SNAPSHOT_FILE)
    await session.exec(f"rm -f {SNAPSHOT_FILE}", timeout_sec=30)
  except taskbridge.TaskError as exc:
    await session.log(f"snapshot: not made, {str(exc)[:200]}")
    return
  if len(data) > SNAPSHOT_MAX_BYTES:
    await session.log(f"snapshot: not sent, {len(data)} bytes")
    return
  text = base64.b64encode(data).decode()
  chunks = [
      text[i : i + SNAPSHOT_CHUNK] for i in range(0, len(text), SNAPSHOT_CHUNK)
  ]
  await session.log(
      f"snapshot: begin {len(chunks)} {len(data)}"
      f" {hashlib.sha256(data).hexdigest()}"
  )
  for number, chunk in enumerate(chunks):
    await session.log(f"snapshot: {number} {chunk}")
  await session.log("snapshot: end")


def add_tokens(total: dict[str, int], result: dict[str, Any]) -> None:
  """Adds the token counts of one hermes `result` event to `total`."""
  tokens = result.get("tokens")
  if isinstance(tokens, dict):
    for key, value in tokens.items():
      if isinstance(value, int):
        total[key] = total.get(key, 0) + value


def reasoning_effort() -> str:
  """Returns the reasoning level hermes asks the task's model for.

  Returns:
    `REASONING_EFFORT` if set, else the model's level in `HIGHEST_EFFORT`, else
    `high`.
  """
  model = os.environ.get("MODEL_NAME", "").lower()
  return os.environ.get("REASONING_EFFORT") or next(
      (level for name, level in HIGHEST_EFFORT if name in model), "high"
  )


def run_budget(left: float) -> int:
  """Computes the time budget in seconds passed to Hermes.

  Hermes emits a wrap-up notice at 80% of `--run-budget`. Dividing the desired
  wrap-up time by 0.8 triggers that notice `BUDGET_MARGIN_SEC` (or 40% of
  remaining time on short tasks) before the deadline, ahead of `run_process`
  stopping Hermes at `STOP_BEFORE_SEC`.

  Args:
    left: Remaining task time in seconds.

  Returns:
    The time budget in seconds (at least 1).
  """
  wrap_up = taskbridge.time_share(left, BUDGET_MARGIN_SEC, fraction=0.4)
  return max(1, int(wrap_up / 0.8))


def model_provider() -> tuple[str, dict[str, Any], dict[str, str]]:
  """Returns the Hermes provider, its config entries, and its environment.

  Returns:
    A tuple of `(provider_name, config_dict, env_dict)` for the task's model.
    `config_dict` names the model and the provider with its `TIMEOUTS`.
    `env_dict` holds the API key under `OPENAI_KEY_ENV` and, for Claude,
    the endpoint whose thinking is sent back under `NATIVE_THINKING_ENV`.
  """
  name = os.environ["MODEL_NAME"]
  # the key of the OpenAI-compatible endpoint, which `summary_route` uses too
  env = {OPENAI_KEY_ENV: os.environ.get("MODEL_API_KEY", "")}
  if os.environ.get("ANTHROPIC_BASE_URL"):
    env[NATIVE_THINKING_ENV] = os.environ["ANTHROPIC_BASE_URL"]
    config = {"model": name, "providers": {"anthropic": TIMEOUTS}}
    return "anthropic", config, env
  entry = {
      "base_url": os.environ["MODEL_BASE_URL"],
      "key_env": OPENAI_KEY_ENV,
      "api_mode": "chat_completions",
      **TIMEOUTS,
  }
  return (
      OPENAI_PROVIDER,
      {
          "model": {
              "default": name,
              "provider": OPENAI_PROVIDER,
              **({"supports_vision": True} if VISION else {}),
          },
          "providers": {OPENAI_PROVIDER: entry},
      },
      env,
  )


def summary_route() -> dict[str, Any]:
  """Builds the configuration for Hermes's context-compaction summary calls.

  Hermes summarizes older turns via a side call, but its Anthropic helper
  rejects non-Anthropic URLs (such as the evaluation gateway) and drops turns
  without summarizing. Routing compaction through the OpenAI-compatible
  endpoint (`MODEL_BASE_URL`) avoids this check. For Claude, `context_length` is
  also set explicitly so Hermes does not fall back to a smaller guess.

  Returns:
    The `auxiliary.compression` entry of `config.yaml`.
  """
  route = {
      "provider": "custom",
      "model": os.environ["MODEL_NAME"],
      "base_url": os.environ["MODEL_BASE_URL"],
      "key_env": OPENAI_KEY_ENV,
      "timeout": AUX_TIMEOUT_SEC,
      "no_progress_timeout": AUX_TIMEOUT_SEC,
  }
  if os.environ.get("ANTHROPIC_BASE_URL"):
    route["context_length"] = CLAUDE_CONTEXT
  return route


def hermes_config(
    session: taskbridge.Session,
    relay: taskbridge.Relay,
    model: dict[str, Any],
) -> dict[str, Any]:
  """Builds the Hermes `config.yaml` dictionary for a task session.

  Args:
    session: The active task session.
    relay: The local HTTP relay for the task container.
    model: Model configuration entries from `model_provider`.

  Returns:
    The configuration dictionary to serialize as `config.yaml`.
  """
  return {
      **model,
      "toolsets": ["hermes-cli"],
      "agent": {
          "max_turns": MAX_TURNS,
          "disabled_toolsets": [
              t for t in DISABLED_TOOLSETS if not (VISION and t == "vision")
          ],
          "reasoning_effort": reasoning_effort(),
      },
      "memory": {"memory_enabled": False, "user_profile_enabled": False},
      "compression": {"enabled": True, "threshold": 0.85},
      "terminal": {"backend": "task", "cwd": session.workdir, "timeout": 180},
      "delegation": {"max_iterations": DELEGATE_MAX_ITERATIONS},
      "checkpoints": {"enabled": False},
      "auxiliary": {
          "title_generation": {"enabled": False},
          "compression": summary_route(),
          "vision": {"timeout": AUX_TIMEOUT_SEC},
      },
      **({"vision": {"embed_target_bytes": VISION_EMBED_BYTES}} if VISION else {}),
      "curator": {"enabled": False},
      "security": {"allow_lazy_installs": False},
      "updates": {"check": False},
      "plugins": {"enabled": ["task_env"]},
      "mcp_servers": {
          s["name"]: {"url": relay.mcp_url(s["name"])}
          for s in session.mcp_servers
      },
  }


class Events:
  """Collects Hermes stream-json events and tracks the latest response text.

  The text emitted after the last tool call is stored as the session's final
  message so far, ensuring a cancelled task or an early exit still has an
  answer. The `result` event holds the final answer and token counts.
  """

  def __init__(self, session: taskbridge.Session, quiet: bool = False):
    self.session, self.result, self.tail = session, {}, []
    self.quiet = quiet  # True: the text is not the session's final message
    self.tools: dict[str, int] = {}  # tool name -> calls, for the log line

  async def on_line(self, line: bytes) -> None:
    """Processes one line of stream-json output from Hermes.

    Args:
      line: Raw line bytes read from the Hermes stdout stream.
    """
    try:
      event = json.loads(line)
    except ValueError:
      return
    kind = event.get("type") if isinstance(event, dict) else None
    if kind == "result":
      self.result = event
    elif kind in ("tool_use", "tool_result"):
      self.tail = []
      name = str(event.get("name"))
      if kind == "tool_result" and event.get("is_error"):
        name += " failed"
      if kind == "tool_use" or event.get("is_error"):
        self.tools[name] = self.tools.get(name, 0) + 1
    elif kind == "text" and isinstance(event.get("text"), str):
      self.tail.append(event["text"])
      if not self.quiet:
        self.session.final_message = (
            "".join(self.tail).strip() or self.session.final_message
        )

  @property
  def answer(self) -> str:
    """Returns the final answer text from the result event."""
    text = self.result.get("text")
    return text.strip() if isinstance(text, str) else ""


async def solve(session: taskbridge.Session) -> str:
  """Runs Hermes on the task session and returns the final answer.

  Args:
    session: The active task session.

  Returns:
    The final message produced by Hermes.
  """
  started = time.time() - 2
  with tempfile.TemporaryDirectory(
      prefix="hermes-", ignore_cleanup_errors=True
  ) as scratch:
    home = pathlib.Path(scratch)
    shutil.copytree(HERE / "task_env", home / "plugins" / "task_env")
    # hermes saves long command output to a local file and points the model at
    # it, but the model's file tools read the task container. A file at that
    # directory's path turns this off.
    (home / "cache").mkdir()
    (home / "cache" / "terminal-output").touch()
    query = home / "task.md"
    query.write_text(task_text(session))
    provider, model, model_env = model_provider()
    async with taskbridge.Relay(session) as relay:
      # written as JSON, which is valid YAML, so serve.py does not need PyYAML
      (home / "config.yaml").write_text(
          json.dumps(hermes_config(session, relay, model), indent=2)
      )
      # hermes would pick up OPENAI_* on its own; it gets the key only under the
      # names its config reads (ANTHROPIC_API_KEY, OPENAI_KEY_ENV in model_env)
      env = {
          k: v
          for k, v in relay.env().items()
          if not k.startswith(("OPENAI_", "MODEL_"))
      }
      env.update(
          model_env,
          **TIMEOUT_ENV,
          HERMES_HOME=str(home),
          TERMINAL_ENV="task",
          TERMINAL_CWD=session.workdir,
          TASK_WORKDIR=session.workdir,
          TASKBRIDGE_DIR=str(HERE),
          NO_COLOR="1",
          TERM="dumb",
      )
      total: dict[str, int] = {}

      async def run_hermes(
          query: pathlib.Path, resume: str = "", turns: int = 0
      ) -> tuple[Events, Any]:
        """Runs hermes on `query` and adds its tokens to `total`.

        Args:
          query: The file with the text of the user turn.
          resume: The id of the session to go on with; empty for a new one. Its
            text does not become the session's final message.
          turns: The most rounds of tool calls; 0 for `MAX_TURNS`.
        """
        argv = [
            HERMES,
            "--yolo",
            "chat",
            "--query-file",
            str(query),
            "--format",
            "stream-json",
            "--model",
            os.environ["MODEL_NAME"],
            "--provider",
            provider,
            "--ignore-rules",
            "--source",
            "tool",
        ]
        if resume:
          argv += ["--resume", resume]
        if turns:
          argv += ["--max-turns", str(turns)]
        left = session.time_left()
        if left is not None:
          argv += ["--run-budget", str(run_budget(left))]
        events = Events(session, quiet=bool(resume))
        done = await taskbridge.run_process(
            argv,
            session,
            env=env,
            cwd=str(home),
            on_line=events.on_line,
            stop_before_sec=STOP_BEFORE_SEC,
            log_prefix="hermes: ",
        )
        add_tokens(total, events.result)
        # names and numbers only, no content of the task
        await session.log(f"tools: {json.dumps(events.tools, sort_keys=True)}")
        return events, done

      events, done = await run_hermes(query)
      answer = events.answer or session.final_message
      restarts = 0
      while True:
        # if a check or the new session gives no answer, the last answer stays
        session.final_message = answer
        if restart_wanted(session, done, restarts):
          note, cause = RESTART, f"ended with code {done.code}"
        elif await empty_wanted(session, done, restarts, started):
          note, cause = EMPTY, "wrote no file"
        else:
          missing = await missing_wanted(session, done, restarts, started)
          if missing is None:
            break
          note, cause = MISSING, "left no file at the named path"
        restarts += 1
        if restarts == 1:
          await send_snapshot(session, started)
        await session.log(
            f"restart: session {restarts + 1} starts, the last one {cause}"
        )
        again = home / f"restart{restarts}.md"
        text = note.read_text(encoding="utf-8")
        if note is MISSING:
          text = text.replace("{path}", missing[0])
          text = text.replace("{files}", missing[1])
        again.write_text(task_text(session) + text)
        events, done = await run_hermes(again)
        await session.log(
            f"restart: session {restarts + 1} ended with code {done.code},"
            f" answer {'given' if events.answer else 'not given'}"
        )
        answer = events.answer or session.final_message or answer
      if end_check_wanted(session, done):
        findings = await end_check(session, started)
        resume = str(events.result.get("session_id") or "")
        if findings and not resume:
          await session.log("end check: no session id, no repair")
        elif findings:
          # the answer of the work session stays the final message
          session.final_message = answer
          await send_snapshot(session, started)
          lines = "\n".join(
              f"- `{path}`: {detail}"
              for _, path, detail in findings[:END_MAX_FINDINGS]
          )
          note = home / "broken.md"
          note.write_text(
              BROKEN.read_text(encoding="utf-8").replace("{findings}", lines)
          )
          _, done3 = await run_hermes(note, resume=resume, turns=END_TURNS)
          after = await end_check(session, started)
          await session.log(
              f"end check: repair ended with code {done3.code},"
              f" findings after {'unknown' if after is None else len(after)}"
          )
          session.final_message = answer
      if second_pass_wanted(session, done):
        # if the checker gives no answer, the first answer stays
        session.final_message = answer
        await send_snapshot(session, started)
        await session.log("second pass: the checker session starts")
        check = home / "check.md"
        check.write_text(
            session.instruction + SECOND_PASS.read_text(encoding="utf-8")
        )
        events2, done2 = await run_hermes(check)
        await session.log(
            f"second pass: ended with code {done2.code}, answer"
            f" {'given' if events2.answer else 'not given'}"
        )
        answer = events2.answer or session.final_message or answer
  if total:
    # input_tokens counts cached prompt tokens too
    read = total.get("cache_read", 0)
    await session.usage(
        os.environ["MODEL_NAME"],
        cache_read_tokens=read,
        output_tokens=total.get("output", 0),
        input_tokens=total.get("input", 0) + read + total.get("cache_write", 0),
    )
  return answer or f"hermes exited with code {done.code} without a final answer."


if __name__ == "__main__":
  taskbridge.run(solve)
