# Bluetooth Controller Pairing (PS4 / PS5 / Xbox)

## 1. Put Controller in Pairing Mode
- **PS5 DualSense**: Hold **Create + PS** until the light blinks blue.
- **PS4 DualShock 4**: Hold **Share + PS** until the light blinks white.
- **Xbox**: Turn on, then hold the **Pair** button (top edge) until the Xbox logo blinks fast.

## 2. Pair on the Raspberry Pi
```bash
bluetoothctl
```
Inside `bluetoothctl`:
```text
power on
agent NoInputNoOutput
default-agent
scan on
```
Wait for your controller's MAC address (`XX:XX:XX:XX:XX:XX`), then run:
```text
pair <MAC>
trust <MAC>
connect <MAC>
scan off
exit
```

## 3. Reconnect Later
Just press the **PS** or **Xbox** button.

## Quick Fixes
- **Can't access controller in RPiCar**: run `./scripts/setup_dualsense.sh`
- **Xbox keeps disconnecting**:
  ```bash
  echo 'options bluetooth disable_ertm=Y' | sudo tee /etc/modprobe.d/bluetooth-xbox.conf
  sudo reboot
  ```
- **Need to re-pair**: `bluetoothctl remove <MAC>` then repeat Steps 1–2.
