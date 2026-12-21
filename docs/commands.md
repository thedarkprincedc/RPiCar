### Commands

Create/Activate Virtual Environment (Development)
```bash
python -m venv .venv
source .venv/bin/activate
```

Deactivate Virtual Environment
```bash
deactivate
rm -rf .venv
```

Install Dependencies (PyProject/Release)
```bash
pip install .
```

Install Dependencies (PyProject/Development)
```bash
pip install -e .
```

Install Dependencies (PyProject/Development/Dev Dependencies) 
```bash
pip install -e ".[dev]"
```

Run Application
```bash
python src/main.py
```