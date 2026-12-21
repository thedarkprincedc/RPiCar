
#!/usr/bin/env bash
set -euo pipefail

# Setup Bluetooth dependencies and service

PACKAGES=(
    bluez
    bluetooth
    python3-dbus
    libhidapi-hidraw0
    libhidapi-dev
)

# Require root privileges
if [[ "$EUID" -ne 0 ]]; then
    echo "Please run this script with sudo."
    exit 1
fi

echo "Updating package cache..."
apt-get update

echo "Installing Bluetooth packages..."
apt-get install -y "${PACKAGES[@]}"

echo "Enabling Bluetooth service..."
systemctl enable bluetooth

echo "Starting Bluetooth service..."
systemctl start bluetooth

echo "Unblocking Bluetooth adapter..."
rfkill unblock bluetooth

echo "Bluetooth setup complete."
