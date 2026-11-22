# Saksham's version (FindIt)

This folder is Saksham's version of the lost & found app. It's a separate Flask app
from the one in the main project folder, so it runs on its own.

## How to run it

All commands go in the VSCode terminal, starting from the `lostandfound` project folder.

### 1. Turn on the virtual environment

Mac:

```
source .venv/bin/activate
```

Windows:

```
.venv\Scripts\activate
```

You should see `(.venv)` at the start of the terminal line.

(No `.venv` yet? Make one first with `python3 -m venv .venv` on Mac or
`python -m venv .venv` on Windows, then run the command above.)

### 2. Install Saksham's packages

He uses a few more packages than the main app (Flask-SQLAlchemy, Pillow, PyMySQL).
You only need to do this once:

```
pip install -r sakshams_version/requirements.txt
```

### 3. Go into his folder

```
cd sakshams_version
```

### 4. Start the app

```
flask --app app run --port 5001 --debug
```

### 5. Open it

Go to **http://127.0.0.1:5001** in your browser.

To stop the app, click the terminal and press `Ctrl + C`.
To go back to the main project folder, run `cd ..`.

## Good to know

- **Why port 5001?** On Macs, port 5000 (Flask's default) is usually taken by
  AirPlay. Using 5001 also lets you run this app and the main app at the same time.
- **Database:** The first time you run it, the app creates a `findit.db` file in this
  folder. This is your own local copy and it is **not** uploaded to GitHub, so everyone
  starts with an empty database. Make an account on the Register page to try it out.
- **Uploaded photos** get saved in `static/uploads/` and also stay on your computer only.
- **Pages:** `/` (home/login), `/register`, `/create-post`, `/explore`, `/messages`
- **`.env.example`** shows optional settings (like `SECRET_KEY` or a MySQL database).
  You don't need any of them to run the app on your own computer. The app doesn't
  read a `.env` file by itself, so to use one you have to set the values in your
  terminal (for example `export SECRET_KEY=...`) before starting the app.

## Troubleshooting

- `ModuleNotFoundError` (for example `No module named 'flask_sqlalchemy'`): the
  virtual environment isn't on, or you skipped step 2.
- `Could not locate a Flask application`: you're not inside `sakshams_version`.
  Run `cd sakshams_version` first.
- `Address already in use`: something is already using port 5001. Stop it, or use
  another port, like `--port 5002`.
