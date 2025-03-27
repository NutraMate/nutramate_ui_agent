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
pip install -r nutramate_ui_agent/requirements-dev.txt
```

Following command installs the git hook scripts that runs before every commit.

```bash
pre-commit install
```

Run the application

```bash
python -m nutramate_ui_agent
```

Visit [http://localhost:8765](http://localhost:8765)

### Production

Install the dependencies

```bash
pip install -r nutramate_ui_agent/requirements.txt
```

Run the application

```bash
python -m nutramate_ui_agent --production
```

Visit [http://localhost:8765](http://localhost:8765)

## Continuous Integration

### Testing

Run the automated tests

```bash
pytest tests --cov --cov-report=term --cov-report=html
```

Open the coverage report located at `htmlcov/index.html`

### Linting

Run the linter

```bash
ruff check
```

Fix the linter errors

```bash
ruff check --fix
```

### Static Type Checking

Run the static type checker

```bash
mypy .
```

For faster static type checking, use `dmypy`

```bash
dmypy run -- .
```
