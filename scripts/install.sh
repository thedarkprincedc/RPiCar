#!/bin/bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

echo "Starting RPiCar installation..."
# Setup system dependencies

"$SCRIPT_DIR/setup/setup_dependencies.sh"
"$SCRIPT_DIR/setup/setup_serial_uart.sh"
"$SCRIPT_DIR/setup/setup_bluetooth.sh"

echo "Creating Python virtual environment..."
# Setup Python virtual environment

python3 -m venv .venv
source .venv/bin/activate

# Install the project in dependencies
python3 -m pip install -e .

echo "RPiCar installation complete!"