# TaskFlow

A simple light-themed Python web app built with Flask and SQLite.

## Features

- Add tasks with `low`, `medium`, or `high` priority
- Filter tasks by `All`, `Active`, and `Completed`
- Mark tasks complete or delete them
- Persistent local SQLite storage (`tasks.db`)

## Run Locally

```powershell
python app.py
```

Then open http://127.0.0.1:5000 in your browser.

## Run Tests

```powershell
python -m unittest discover -s tests -v
```
