
#!/usr/bin/env bash
set -euo pipefail

# Pair and configure a Bluetooth controller using BlueZ.

if [[ "$EUID" -eq 0 ]]; then
    echo "Run this script as your normal application user, not root."
    exit 1
fi

if ! command -v bluetoothctl &>/dev/null; then
    echo "ERROR: bluetoothctl is not installed."
    exit 1
fi

echo "=================================="
echo " Bluetooth Controller Setup"
echo "=================================="

echo
echo "Put your controller into Bluetooth pairing mode."
echo
echo "Examples:"
echo "  DualSense: Hold PS + Create"
echo "  DualShock 4: Hold PS + Share"
echo

read -rp "Press Enter when the controller is ready..."

echo
echo "Starting Bluetooth discovery..."

bluetoothctl power on
bluetoothctl agent on
bluetoothctl default-agent
bluetoothctl scan on

echo
echo "Waiting for Bluetooth devices (30 seconds)..."
sleep 30

bluetoothctl scan off

echo
echo "Discovered Bluetooth devices:"
bluetoothctl devices

echo
read -rp "Enter controller Bluetooth MAC address: " MAC

if [[ ! "$MAC" =~ ^([[:xdigit:]]{2}:){5}[[:xdigit:]]{2}$ ]]; then
    echo "ERROR: Invalid Bluetooth MAC address."
    exit 1
fi

echo
echo "Pairing controller: $MAC"

bluetoothctl pair "$MAC"

echo "Trusting controller..."
bluetoothctl trust "$MAC"

echo "Connecting controller..."
bluetoothctl connect "$MAC"

echo
echo "Controller setup complete."
bluetoothctl info "$MAC"
