# Nutramate AI

## How to Setup the Environment

Copy `.env.example` to `.env` and fill in the values.

```bash
cp .env.example .env
nano .env
```

## How to Run with Docker

```bash
docker compose up --build
```

Visit [http://localhost:8765](http://localhost:8765)

## How to Run

### Development

Install the dependencies

```bash
pip install -r requirements-dev.txt
```

```bash
python main.py
```

Visit [http://localhost:8765](http://localhost:8765)

### Production

Install the dependencies

```bash
pip install -r requirements.txt
```

```bash
python main.py --production
```

Visit [http://localhost:8765](http://localhost:8765)

## TODOs

- [ ] Add automated test scripts
- [ ] Modify api.prescription.extract() to fetch the data from the server
- [ ] Modify api.kroll.send() to send the data to the Kroll
