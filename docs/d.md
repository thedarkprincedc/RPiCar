
---

### Commands

used to deactivate if corrupted
deactivate 2>/dev/null || true


PORT = "/dev/serial0"
SupplementaryGroups=dialout,input,bluetooth


### Synchronize Files from (Windows)
```bash
scripts/dev.sh
```
### Start Daemon
```bash
scripts/setup.sh
```
### Uninstall Daemon
```bash
scripts/uninstall.sh
```

### Run Application
```bash
scripts/run.sh
```

py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .


python -m pip install .

deactivate


Device A0:AB:51:C5:46:9F DualSense Wireless Controller
bluetoothctl
scan on
pair A0:AB:51:C5:46:9F 
trust A0:AB:51:C5:46:9F 
connect A0:AB:51:C5:46:9F 
scan off
exit


rsync -avz --progress \
  --exclude='.venv' \
  --exclude='venv' \
  --exclude='__pycache__' \
  --exclude='.git' \
  --exclude='logs' \
  --exclude='depricated' \
  --exclude='depricated-scripts' \
  /Users/brettmosley/Projects/RPiCar/ \
  admin@raspberrypi:~/RPiCar/