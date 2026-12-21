
#!/usr/bin/env bash
set -Eeuo pipefail

# Configure Raspberry Pi Overlay Filesystem.

readonly SCRIPT_NAME="$(basename "$0")"

usage() {
    cat <<EOF
Usage: $SCRIPT_NAME {enable|disable|status}

Commands:
  enable    Enable read-only overlay filesystem
  disable   Disable read-only overlay filesystem
  status    Show overlay filesystem status
EOF
}

require_root() {
    if [[ "$EUID" -ne 0 ]]; then
        echo "Run this script with sudo."
        exit 1
    fi
}

check_raspi_config() {
    if ! command -v raspi-config >/dev/null 2>&1; then
        echo "Error: raspi-config is not installed."
        exit 1
    fi
}

enable_readonly() {
    require_root
    check_raspi_config

    echo "Enabling read-only overlay filesystem..."

    raspi-config nonint do_overlayfs 0

    echo "Enabling boot partition write protection..."

    raspi-config nonint do_bootro 0

    echo
    echo "Read-only mode configured."
    echo "Reboot required for changes to take effect."
}

disable_readonly() {
    require_root
    check_raspi_config

    echo "Disabling read-only overlay filesystem..."

    raspi-config nonint do_overlayfs 1

    echo "Disabling boot partition write protection..."

    raspi-config nonint do_bootro 1

    echo
    echo "Read-only mode disabled."
    echo "Reboot required for changes to take effect."
}

show_status() {
    echo "Root filesystem:"
    findmnt -no SOURCE,FSTYPE,OPTIONS /

    echo
    echo "Boot filesystem:"
    findmnt -no SOURCE,FSTYPE,OPTIONS /boot/firmware 2>/dev/null || true
}

main() {
    case "${1:-}" in
        enable)
            enable_readonly
            ;;
        disable)
            disable_readonly
            ;;
        status)
            show_status
            ;;
        *)
            usage
            exit 1
            ;;
    esac
}

main "$@"
