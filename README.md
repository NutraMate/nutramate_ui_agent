# NutraMate UI Agent

This package requires a python version `3.12` or higher.

## How to Setup and Run

Copy `.env.example` to `.env` and fill in the values.

```bash
cp .env.example .env
nano .env
```

### Development

Create a virtual environment

```bash
python -m venv venv
```

Activate the virtual environment

```bash
# For macOS/Linux
source venv/bin/activate

# For Windows
.\venv\Scripts\Activate
```

Install the dependencies

```bash
pip install ".[dev]"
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

Create a virtual environment

```bash
python -m venv venv
```

Activate the virtual environment

```bash
# For macOS/Linux
source venv/bin/activate

# For Windows
.\venv\Scripts\Activate
```

Install the dependencies

```bash
pip install .
```

Run the application

```bash
python -m nutramate_ui_agent --production
```

Visit [http://localhost:8765](http://localhost:8765)

## Command-line Arguments

* `--help`: Show the help message
* `--production`: Run the application in production mode
* `--stress-test`: Run the application for stress testing
* `--no-encryption`: Do not encrypt storage
* `-h, --host TEXT`: Host to run the server on
* `-p, --port INTEGER`: Port to run the server on
* `--open-browser`: Open the browser when the server is started. When `--production` is specified, this is also enabled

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

Automatically fix the errors found from the linter

```bash
ruff check --fix
```

### Static Type Checking

Run the static type checker

```bash
pyright
```

### Git Hooks

Run the pre-commit hooks

```bash
pre-commit run --all-files
```

## Continuous Deployment

Build the application

```bash
python -m build
```

Build and Run the Docker Container

```bash
docker compose up --build -d
```
