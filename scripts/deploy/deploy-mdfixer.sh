#!/usr/bin/env bash
# Build and deploy the MDFixer HTTP service on the runtime server.
set -Eeuo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
REMOTE="$ROOT/scripts/remote/remote.sh"
ENV_FILE="$ROOT/.env"
RUN_ID="$(date -u '+%Y-%m-%dT%H-%M-%SZ')"
RUN_DIR="$ROOT/work/deploy-mdfixer/$RUN_ID"
REMOTE_DIR="/opt/devops-b07/mdfixer"
STAGE="$REMOTE_DIR/stage-$RUN_ID"
DATA_DIR="$REMOTE_DIR/data"
REMOTE_ENV="$REMOTE_DIR/service.env"
TAG="$(git -C "$ROOT" rev-parse HEAD)"
if [ -n "$(git -C "$ROOT" status --porcelain)" ]; then
  TAG="$TAG-dirty"
fi

log() { printf '%s\n' "$*"; }
fail() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

env_value() {
  local key="$1" value
  value="$(sed -n "s/^[[:space:]]*\(export[[:space:]]*\)\?${key}[[:space:]]*=[[:space:]]*//p" "$ENV_FILE" | tail -n 1 | tr -d '\r')"
  value="${value%\"}"; value="${value#\"}"
  value="${value%\'}"; value="${value#\'}"
  printf '%s' "$value"
}

[ -f "$ENV_FILE" ] || fail "missing $ENV_FILE"
[ -x "$REMOTE" ] || fail "missing executable $REMOTE"
[ -f "$ROOT/services/md-fixer/Dockerfile" ] || fail "missing services/md-fixer/Dockerfile"
[ -f "$ROOT/deploy/mdfixer/compose.yaml" ] || fail "missing deploy/mdfixer/compose.yaml"
[ ! -e "$RUN_DIR" ] || fail "evidence directory already exists: $RUN_DIR"
mkdir -p "$RUN_DIR"

ARTIFACT_BASE_URL="$(env_value MDFIXER_ARTIFACT_BASE_URL)"
case "$ARTIFACT_BASE_URL" in
  *"'"*|*$'\n'*) fail "MDFIXER_ARTIFACT_BASE_URL contains unsupported characters" ;;
esac

log "==> deploy MDFixer $TAG"

log "==> upload"
if ! tar -C "$ROOT" -cf - \
  services/md-fixer services/draft/draft/llm.py services/draft/draft/__init__.py \
  deploy/mdfixer/compose.yaml \
  | "$REMOTE" --shell "rm -rf '$STAGE' && mkdir -p '$STAGE' && tar -C '$STAGE' -xf -"; then
  fail "upload failed"
fi

log "==> build image"
set +e
{
  printf '# MDFixer image build\n'
  printf 'commit: %s\n' "$TAG"
  printf 'started_at_utc: %s\n\n' "$(date -u '+%Y-%m-%dT%H:%M:%SZ')"
  "$REMOTE" --shell "cd '$STAGE' && docker build --progress=plain -f services/md-fixer/Dockerfile -t 'b07-mdfixer:$TAG' ."
} 2>&1 | tee "$RUN_DIR/build.log"
BUILD_RC=${PIPESTATUS[0]}
set -e
if [ "$BUILD_RC" -ne 0 ]; then
  "$REMOTE" --shell "rm -rf '$STAGE'" >/dev/null 2>&1 || true
  fail "image build failed"
fi

PREVIOUS_TAG="$("$REMOTE" --shell "cat '$REMOTE_DIR/current_tag' 2>/dev/null || true" | tr -d '\r\n')"
log "==> previous tag: ${PREVIOUS_TAG:-none}"

log "==> start service"
printf "MDFIXER_ARTIFACT_BASE_URL='%s'\n" "$ARTIFACT_BASE_URL" \
  | "$REMOTE" --shell "umask 077; mkdir -p '$REMOTE_DIR' && cat > '$REMOTE_ENV' && chmod 600 '$REMOTE_ENV'"
if ! "$REMOTE" --shell "mkdir -p '$DATA_DIR' && cp '$STAGE/deploy/mdfixer/compose.yaml' '$REMOTE_DIR/compose.yaml' && cd '$REMOTE_DIR' && IMAGE_TAG='$TAG' DATA_DIR='$DATA_DIR' docker compose --env-file service.env -p b07-mdfixer -f compose.yaml up -d --remove-orphans"; then
  "$REMOTE" --shell "rm -rf '$STAGE'" >/dev/null 2>&1 || true
  fail "compose start failed"
fi

HEALTH_OK=0
for _ in $(seq 1 30); do
  STATUS="$("$REMOTE" --shell "docker inspect --format '{{.State.Health.Status}}' b07-mdfixer 2>/dev/null || true" | tr -d '\r\n')"
  printf 'health: %s\n' "${STATUS:-unknown}" | tee -a "$RUN_DIR/health.log"
  if [ "$STATUS" = "healthy" ]; then
    HEALTH_OK=1
    break
  fi
  sleep 2
done

if [ "$HEALTH_OK" -ne 1 ]; then
  if [ -n "$PREVIOUS_TAG" ]; then
    log "==> health failed; rollback to $PREVIOUS_TAG"
    "$REMOTE" --shell "cd '$REMOTE_DIR' && IMAGE_TAG='$PREVIOUS_TAG' DATA_DIR='$DATA_DIR' docker compose --env-file service.env -p b07-mdfixer -f compose.yaml up -d --remove-orphans" >>"$RUN_DIR/health.log" 2>&1 || true
  else
    "$REMOTE" --shell "cd '$REMOTE_DIR' && docker compose -p b07-mdfixer -f compose.yaml down" >>"$RUN_DIR/health.log" 2>&1 || true
  fi
  "$REMOTE" --shell "rm -rf '$STAGE'" >/dev/null 2>&1 || true
  fail "service did not become healthy"
fi

"$REMOTE" --shell "printf '%s\n' '$TAG' > '$REMOTE_DIR/current_tag'"
"$REMOTE" --shell "rm -rf '$STAGE'" >/dev/null 2>&1 || true

cat >"$RUN_DIR/meta.json" <<EOF
{
  "run_id": "$RUN_ID",
  "commit": "$TAG",
  "image": "b07-mdfixer:$TAG",
  "previous": "$PREVIOUS_TAG",
  "health": "healthy",
  "remote_dir": "$REMOTE_DIR",
  "data_dir": "$DATA_DIR"
}
EOF

log "==> deployed b07-mdfixer:$TAG"
log "==> evidence: ${RUN_DIR#"$ROOT/"}"
