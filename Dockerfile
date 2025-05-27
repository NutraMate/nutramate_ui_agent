FROM python:3.13-alpine

ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY nutramate_ui_agent nutramate_ui_agent

COPY pyproject.toml .
COPY README.md .
COPY LICENSE.md .
COPY .env .

RUN pip install .

CMD ["python", "-m", "nutramate_ui_agent", "--host", "0.0.0.0"]
