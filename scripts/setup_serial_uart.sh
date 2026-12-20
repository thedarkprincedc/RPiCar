
#!/usr/bin/env bash
set -euo pipefail

# Configure Raspberry Pi UART

CONFIG_FILE="/boot/firmware/config.txt"
CMDLINE_FILE="/boot/firmware/cmdline.txt"

APP_USER="${APP_USER:-admin}"

# Require root privileges
if [[ "$EUID" -ne 0 ]]; then
    echo "Please run this script with sudo."
    exit 1
fi

# Validate configuration files
for file in "$CONFIG_FILE" "$CMDLINE_FILE"; do
    if [[ ! -f "$file" ]]; then
        echo "ERROR: Configuration file not found: $file"
        exit 1
    fi
done

UART_CHANGED=false

echo "Configuring UART..."

# Enable UART
if ! grep -q '^enable_uart=1$' "$CONFIG_FILE"; then
    if grep -qE '^#?enable_uart=' "$CONFIG_FILE"; then
        sed -i 's/^#\?enable_uart=.*/enable_uart=1/' "$CONFIG_FILE"
    else
        echo 'enable_uart=1' >> "$CONFIG_FILE"
    fi

    UART_CHANGED=true
fi

# Configure Pi 3 mini UART Bluetooth mapping
if ! grep -q '^dtoverlay=pi3-miniuart-bt$' "$CONFIG_FILE"; then
    if grep -qE '^#?dtoverlay=pi3-miniuart-bt$' "$CONFIG_FILE"; then
        sed -i 's/^#\?dtoverlay=pi3-miniuart-bt$/dtoverlay=pi3-miniuart-bt/' "$CONFIG_FILE"
    else
        echo 'dtoverlay=pi3-miniuart-bt' >> "$CONFIG_FILE"
    fi

    UART_CHANGED=true
fi

# Disable serial console
if grep -qE '(^|[[:space:]])console=serial0,[^[:space:]]+' "$CMDLINE_FILE"; then
    sed -i -E 's/(^|[[:space:]])console=serial0,[^[:space:]]+//g' "$CMDLINE_FILE"
fi

# Add application user to dialout group
if ! id "$APP_USER" &>/dev/null; then
    echo "ERROR: User '$APP_USER' does not exist."
    exit 1
fi

if ! id -nG "$APP_USER" | tr ' ' '\n' | grep -qx dialout; then
    usermod -aG dialout "$APP_USER"
fi

# Reboot if UART configuration changed
if [[ "$UART_CHANGED" == true ]]; then
    echo "UART configuration changed. Rebooting..."
    reboot
else
    echo "UART configuration already up to date."
fi
