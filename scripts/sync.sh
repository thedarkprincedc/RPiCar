#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# Preserve explicit CLI env overrides before sourcing .env
_CLI_HOST="${RPI_HOST:-}"
_CLI_USER="${RPI_USER:-}"
_CLI_PATH="${RPI_PATH:-${RPI_DIR:-}}"

if [[ -f "${PROJECT_ROOT}/.env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source "${PROJECT_ROOT}/.env"
  set +a
fi

RPI_HOST="${_CLI_HOST:-${RPI_HOST:-waverover-01}}"
RPI_USER="${_CLI_USER:-${RPI_USER:-admin}}"
RPI_DEST="${_CLI_PATH:-${RPI_PATH:-${RPI_DIR:-/home/admin/RPiCar}}}"

RESTART_SERVICE=false
DRY_RUN=false

while [[ $# -gt 0 ]]; do
  case "$1" in
    -r|--restart)
      RESTART_SERVICE=true
      shift
      ;;
    -n|--dry-run)
      DRY_RUN=true
      shift
      ;;
    --host)
      RPI_HOST="$2"
      shift 2
      ;;
    -h|--help)
      echo "Usage: $(basename "$0") [--host <host>] [-r|--restart] [-n|--dry-run]"
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      exit 1
      ;;
  esac
done

RSYNC_ARGS=(
  -avz
  --delete
  --exclude '.git/'
  --exclude 'venv/'
  --exclude '.venv/'
  --exclude '__pycache__/'
  --exclude '*.py[cod]'
  --exclude '*.egg-info/'
  --exclude 'logs/'
  --exclude '.env'
  --exclude '.DS_Store'
  --exclude '.pytest_cache/'
  --exclude '.mypy_cache/'
  --exclude '.ruff_cache/'
  --exclude '.idea/'
  --exclude '.vscode/'
  --exclude '.geminiignore'
)

if [[ "$DRY_RUN" == true ]]; then
  RSYNC_ARGS+=(--dry-run)
fi

echo "==> Syncing ${PROJECT_ROOT} -> ${RPI_USER}@${RPI_HOST}:${RPI_DEST}/"
rsync "${RSYNC_ARGS[@]}" "${PROJECT_ROOT}/" "${RPI_USER}@${RPI_HOST}:${RPI_DEST}/"

if [[ "$RESTART_SERVICE" == true && "$DRY_RUN" == false ]]; then
  echo "==> Restarting rpicar service on ${RPI_HOST}..."
  ssh "${RPI_USER}@${RPI_HOST}" "sudo systemctl restart rpicar && sudo systemctl --no-pager -n 10 status rpicar"
fi

echo "==> Sync complete."
