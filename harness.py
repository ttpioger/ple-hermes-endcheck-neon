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

"""The agent orchestration loop of this entry, under the name the rules list.

The loop is `solve` in serve.py: it configures Hermes for the task, runs it,
applies the restart guards and the end check, and returns the final answer.
taskbridge.py speaks the serve protocol. submission.yaml starts serve.py; this
wrapper starts the same server with the same loop and adds nothing to it.
"""

import taskbridge
from serve import solve

__all__ = ["solve"]

if __name__ == "__main__":
  taskbridge.run(solve)
