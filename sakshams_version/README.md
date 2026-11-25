# Saksham's version (FindIt)

This folder is Saksham's version of the lost & found app. It's a separate Flask app
from the one in the main project folder, so it runs on its own. It stores everything in a
**MySQL** database.

## Files

- `app.py` — the backend (pages + API), written with plain SQL
- `schema.sql` — the 3 database tables: `users`, `posts`, `messages`
- `templates/` and `static/` — the frontend (unchanged)

## 1. Install MySQL (once)

Any of these work:
- **MySQL Community Server** + **MySQL Workbench** (https://dev.mysql.com/downloads/)
- **XAMPP** (its MySQL/MariaDB works too — click *Start* next to MySQL)
- Mac with Homebrew: `brew install mysql` then `brew services start mysql`

Remember the **root password** you choose during setup. (XAMPP's root password is empty by default.)

You don't need to create the database or tables yourself. `app.py` creates the `findit`
database and runs `schema.sql` automatically the first time it starts.
If you'd rather do it by hand, open `schema.sql` in MySQL Workbench and run it.

## 2. Install the Python packages (once)

From the `lostandfound` project folder, with the virtual environment on:

```
pip install -r sakshams_version/requirements.txt
```

(No `.venv` yet? Make one with `python3 -m venv .venv` on Mac or `python -m venv .venv` on
Windows, then turn it on: `source .venv/bin/activate` on Mac, `.venv\Scripts\activate` on Windows.)

## 3. Run it

Go into the folder, tell the app your MySQL password, and start it.

Mac:
```
cd sakshams_version
export MYSQL_PASSWORD='your-mysql-password'
flask --app app run --port 5001 --debug
```

Windows (PowerShell):
```
cd sakshams_version
$env:MYSQL_PASSWORD="your-mysql-password"
flask --app app run --port 5001 --debug
```

Windows (Command Prompt):
```
cd sakshams_version
set MYSQL_PASSWORD=your-mysql-password
flask --app app run --port 5001 --debug
```

Open **http://127.0.0.1:5001** and make an account on the Register page.
You have to set the password again each time you open a new terminal.

Other settings (`MYSQL_USER`, `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_DATABASE`, `SECRET_KEY`) are set the
same way. The defaults are `root`, `localhost`, `3306` and `lostandfound`. See `.env.example`.

## Looking at the data

In MySQL Workbench (or the `mysql` command line):

```sql
USE lostandfound;
SELECT * FROM users;
SELECT * FROM posts;
SELECT * FROM messages;
```

Passwords are stored as hashes, never as plain text. Uploaded photos are saved in
`static/uploads/`, and only the file name goes in the database.

## Pages

`/` (login), `/register`, `/create-post`, `/explore`, `/messages`

## Troubleshooting

- **`Could not connect to MySQL ... Access denied`**: wrong or missing password.
  Set `MYSQL_PASSWORD` again (step 3).
- **`Could not connect to MySQL ... Can't connect`**: MySQL isn't running. Start it
  (MySQL Workbench / XAMPP / `brew services start mysql`).
- **`ModuleNotFoundError: No module named 'pymysql'`**: the virtual environment isn't on, or
  you skipped step 2.
- **`Could not locate a Flask application`**: you're not inside `sakshams_version`.
  Run `cd sakshams_version` first.
- **`Address already in use`**: use another port, like `--port 5002`.
