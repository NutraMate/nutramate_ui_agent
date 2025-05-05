FROM python:3.13.3-slim

WORKDIR /app

COPY nutramate_ui_agent nutramate_ui_agent

COPY pyproject.toml .
COPY README.md .
COPY LICENSE.md .
COPY .env .

RUN pip install .

CMD ["python", "-m", "nutramate_ui_agent", "--production", "--host", "0.0.0.0"]
