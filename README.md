# NutraMate UI Agent

## How to Setup the Environment

Copy `.env.example` to `.env` and fill in the values.

```bash
cp .env.example .env
nano .env
```

## How to Run

### Development

Install the dependencies

```bash
pip install -r requirements-dev.txt
```

Following command installs the git hook scripts that runs before every commit.

```bash
pre-commit install --config nutramate_ui_agent/.pre-commit-config.yaml
```

Run the application

```bash
python main.py
```

Visit [http://localhost:8765](http://localhost:8765)

### Production

Install the dependencies

```bash
pip install -r requirements.txt
```

Run the application

```bash
python main.py --production
```

Visit [http://localhost:8765](http://localhost:8765)

## How to Test

## Continuous Integration

Run the automated tests

```bash
pytest nutramate_ui_agent/tests --cov
```

Run the linter

```bash
ruff check nutramate_ui_agent
```

Run the static type checker

```bash
mypy nutramate_ui_agent --config-file nutramate_ui_agent/mypy.ini
```
