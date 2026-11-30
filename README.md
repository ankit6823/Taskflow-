# TaskFlow

A simple light-themed Python web app built with Flask and SQLite.

## Features

- Add tasks with `low`, `medium`, or `high` priority
- Filter tasks by `All`, `Active`, and `Completed`
- Mark tasks complete or delete them
- Persistent local SQLite storage (`tasks.db`)

## Run Locally

```bash
docker build -t myapp:v2 .
docker run -d -p 5000:5000 --name myapp myapp:v2
curl http://localhost:5000/health
```

Then open http://127.0.0.1:5000 in your browser.

## Run Tests

```powershell
python -m unittest discover -s tests -v
```
