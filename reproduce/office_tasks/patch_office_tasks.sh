#!/usr/bin/env bash
# Start-up fixes for the five dev tasks with office applications. They change how the environment starts on a slow
# computer. Applications, data, task text and graders stay as downloaded. The downloaded folder is not changed.
#
# Use:  bash patch_office_tasks.sh <tasks folder of the dataset> <output folder>            step 1
#       bash patch_office_tasks.sh <tasks folder of the dataset> <output folder> solar      step 3 (see reproduce/README.md)
#
# Step 1, all five tasks:
#   a. Dockerfile, one line. `... && mysqld ... & for i in ...` puts the whole command list before the `&` in the
#      background, so the build step can end before the package install, the user creation and the database setup
#      are done. The fix puts only mysqld in the background: `... && { mysqld ... & } && for i in ...`.
#   b. task.toml: start_period_sec 600.0 -> 2400.0 (the applications needed about 1000 s to start on our computer).
# Step 3, the two solar tasks only: their Dockerfile becomes "start from the image built in step 2", plus two longer
#   waiting limits in the start script (360 s -> 1500 s and 300 s -> 900 s). On our disk the project application
#   needed about 560 s; at 360 s the start script ended with an error and all applications stopped.
set -euo pipefail
SRC=${1:?tasks folder of the dataset}; DST=${2:?output folder}; MODE=${3:-all}
OFFICE="solar-supplemental-review solar-witness-test-package pre-application-capacity-response permission-to-operate-memo backfeed-energization-reply"
SOLAR="solar-supplemental-review solar-witness-test-package"
OLD='&& mysqld --user=mysql --skip-networking & for i in'
if [ "$MODE" = all ]; then
  mkdir -p "$DST"
  for t in $OFFICE; do
    rm -rf "${DST:?}/$t"; cp -a "$SRC/$t" "$DST/$t"
    f="$DST/$t/environment/Dockerfile"; g="$DST/$t/task.toml"
    [ "$(grep -cF -- "$OLD" "$f")" = 1 ] || { echo "$t: the Dockerfile line was not found once" >&2; exit 1; }
    sed -i 's/&& mysqld --user=mysql --skip-networking & for i in/\&\& { mysqld --user=mysql --skip-networking \& } \&\& for i in/' "$f"
    [ "$(grep -cx 'start_period_sec = 600.0' "$g")" = 1 ] || { echo "$t: start_period_sec was not found once" >&2; exit 1; }
    sed -i 's/^start_period_sec = 600.0$/start_period_sec = 2400.0/' "$g"
    echo "patched $t"
  done
elif [ "$MODE" = solar ]; then
  for t in $SOLAR; do
    f="$DST/$t/environment/Dockerfile"; [ -f "$f" ] || { echo "$t: run step 1 first" >&2; exit 1; }
    docker image inspect "ple-keep-$t:patched" >/dev/null 2>&1 || echo "note: image ple-keep-$t:patched does not exist yet (step 2)" >&2
    cat > "$f" <<DOCKER
# Starts from the finished image of the patched environment folder (reproduce/README.md, step 2).
FROM ple-keep-$t:patched
# Only the two start-up waiting limits change; the applications, the data and the task stay the same.
RUN sed -i -e "s/OPENPROJECT_HEALTH_TIMEOUT_S='360'/OPENPROJECT_HEALTH_TIMEOUT_S='1500'/" -e "s/^TIMEOUT_S = 300\$/TIMEOUT_S = 900/" /app/tools/start.sh && [ "\$(grep -c "OPENPROJECT_HEALTH_TIMEOUT_S='1500'" /app/tools/start.sh)" = 2 ] && [ "\$(grep -c '^TIMEOUT_S = 900\$' /app/tools/start.sh)" = 1 ] && bash -n /app/tools/start.sh
DOCKER
    echo "solar Dockerfile written for $t"
  done
else echo "third argument: nothing or 'solar'" >&2; exit 1; fi
