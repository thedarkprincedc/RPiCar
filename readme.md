## RPiCar
Remote control car software for Raspberry Pi using an waveshare rover chasis.  

### Features
- Supports PS5 DualSense controllers (USB + Bluetooth).
- Keyboard fallback control (optional)
- Real-time motor control
- Threaded input system (non-blocking)
- Cross-platform input decoding layer
- Serial Communication 

### Hardware
- Raspberry Pi (3/4/5)
- Waveshare Rover Chasis

### Requirements
- Python 3.9+
- Linux (recommended: Raspberry Pi OS)

### Documents

1. [SystemCtrl](docs/systemctl.md)
2. [Secure Shell (ssh)](docs/ssh.md)
3. [Virtual Environments](docs/venv.md)
4. [Waveshare Rover](https://www.waveshare.com/wiki/WAVE_ROVER#Driver_Board_General_Driver_for_Robots_Module_Usage_Tutorial)

---

### Commands

used to deactivate if corrupted
deactivate 2>/dev/null || true

Create/Run Virtual Environment (Development - Windows)
```bash
python -m venv venv
source venv/Scripts/activate
```

Create/Run Virtual Environment (Linux)
```bash
python -m venv venv
source venv/bin/activate
```
deactivate
rm -rf venv
### Install Dependencies (Requirements)
Install Dependencies
```bash
pip install -r requirements.txt
```
Install Dependencies (Environment - Development)
```bash
pip install -r requirements-dev.txt
```

### Install Dependencies (PyProject)
Install Dependencies
```bash
pip install .
pip install -e .
```

Install Dependencies (Environment - Development) 
```bash
pip install -e ".[dev]"
```

Run Application (On Car - Linux)
```bash
python src/main.py
```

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