# lostandfound

## Run the app with Docker (easiest way)

You only need Docker for this. You don't need Python or MySQL installed.

### 1. Install Docker

Download and install Docker Desktop: https://www.docker.com/products/docker-desktop/

Open Docker Desktop and wait until it says it's running.

### 2. Download the project

Open a terminal and run:

```
git clone <https://github.com/laurasedra/lostandfound>
cd lostandfound
```

(Or download the ZIP from GitHub, unzip it, and open a terminal in that folder.)

### 3. Start the app

```
docker compose up --build
```

The first run takes a few minutes. It's ready when you see:

```
Listening at: http://0.0.0.0:8000
```

Leave this terminal open while you use the app.

### 4. Open the app

Go to **http://localhost:8000** in your browser.

### Using the app

**Creating an account:** sign up with any email. No email is actually sent. The 6-digit
verification code appears in the terminal from step 3, on the line that says
`EMAIL (not sent...)`. Enter that code on the site.

**Testing messages between two users:** create two accounts. Use one in a normal browser
window and the other in a private/incognito window (or a different browser). Post an item
with the first account, then find it on the board with the second account and message
the poster.

**Moderator access (optional):** to see the moderation page, open a second terminal in the
same folder and run:

```
docker compose exec web flask --app app make-moderator <username>
```

Use the username you signed up with. Refresh the site and a **Moderation** link appears in
the header.

### Stopping the app

Press **Ctrl+C** in the terminal, then run:

```
docker compose down
```

Your accounts and posts are kept for next time. To delete all data and start fresh:

```
docker compose down -v
```

### If something goes wrong

- **"Cannot connect to the Docker daemon":** Docker Desktop isn't open. Open it and try again.
- **"port is already allocated":** something else is using port 8000. Stop it, or change
  `"8000:8000"` to `"8080:8000"` in `docker-compose.yml` and open http://localhost:8080 instead.
- **The page won't load right after starting:** wait a few seconds. The database takes a
  moment to start the first time.

---

## For the team: coding on the project

hi guys :)

some notes before u start:

I set this up with Flask so we can code with python.

### 1) How to set up to code with VSCode and push to GitHub

1. download GitHub Desktop and log in
2. top right corner -> open lostandfound repo
3. in main screen look at "open the repository in your external editor"
   --> select your editor in settings if this is your first time using this
4. click on "Open in [your preferred editor]" (mine is VSCode)

**before you start working every time:** click **Fetch origin / Pull origin** in GitHub
Desktop so you have everyone's latest changes. this helps avoid merge conflicts!!

**when you're done:** in GitHub Desktop, check the files you changed, write a short
summary of what you did, click **Commit to main**, then **Push origin**.

### 2) What's in the repo

```
.venv/  ----------------------- \
__pycache__/ ------------------- DO NOTTTTTT TOUCH - THESE ARE CONFIGURATION FOLDERS
.vscode/ ---------------------- /     (they stay on your computer, they don't go on GitHub)

static/  ----> CSS and JavaScript (this is where Flask looks for them)
   assets/ --> images and icons
   uploads/ -> photos people attach to posts (created automatically, don't commit these)
   stylesheet.css --> main styles (landing page + campus board)
   pages.css -----> styles for item page, report form, sign in/up, messages
   board.js / report.js / item.js / messages.js / auth.js / moderation.js --> one script per page
   header.js --> the notification bell and sign out button (on every page)
templates/ --> all HTML files go in here (this is where Flask looks for them)
   _header.html / _footer.html --> shared header and footer, included in every page

.gitignore --> tells GitHub to ignore all config and env
.dockerignore --> tells Docker which files to leave out of the container

app.py --> creates the app and registers the Blueprints (start here)
models.py --> the classes from the class diagram (User, Post, Conversation, ...) and the enums
db.py --> MySQL connection and query helpers
schema.sql --> the database tables
services/ --> the logic
   interfaces.py --> what each service must do (IAuthService, IPostService, IMessageService, ...)
   auth_service.py / post_service.py / message_service.py / moderation_service.py /
   notification_service.py / image_storage.py / mailer.py --> the real code
routes/ --> the URLs, one Blueprint per area (pages, auth, posts, messages, notifications, moderation)

requirements.txt --> dependencies
Dockerfile --> how Docker builds the app
docker-compose.yml --> runs the app and MySQL together in Docker
```

### 3) Install MySQL (once)

you only need this if you run the app without Docker (section 4). the app stores everything
in a MySQL database. any of these work:

- **MySQL Community Server** + **MySQL Workbench** (https://dev.mysql.com/downloads/)
- **XAMPP** (click _Start_ next to MySQL; its root password is empty by default)
- Mac with Homebrew: `brew install mysql` then `brew services start mysql`

remember the root password you pick. you don't need to make the database or tables yourself:
`app.py` creates the `lostandfound` database from `schema.sql` the first time it starts.

### 4) How to run the app without Docker (for coding)

this way is better while you're coding because the page updates when you save a file.
all of these go in the VSCode terminal, inside the `lostandfound` folder.

**first time only:** make the virtual environment and install everything

Mac:

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Windows:

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

**every time after that:** turn on the venv, tell the app your MySQL password, and start it

Mac:

```
source .venv/bin/activate
export MYSQL_PASSWORD='your-mysql-password'
flask --app app run --debug
```

Windows (PowerShell):

```
.venv\Scripts\activate
$env:MYSQL_PASSWORD="your-mysql-password"
flask --app app run --debug
```

you have to set the password again every time you open a new terminal.
sign-up only accepts @oldwestbury.edu emails. to test with any email, also set
`ALLOWED_EMAIL_DOMAIN` to nothing (`export ALLOWED_EMAIL_DOMAIN=` on Mac).

**your 6-digit sign-up code:** the app doesn't send real email unless someone sets up mail
(`SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `MAIL_FROM`). until then, the code is
printed in the terminal where flask is running. look for the line that says `EMAIL (not sent...)`.

**make yourself a moderator** (sign up first, then in a second terminal with the venv on and the
MySQL password set):

```
flask --app app make-moderator your_username
```

then refresh the site. a **Moderation** link shows up in the header.

you should see `(.venv)` at the start of the terminal line once it's on.
then open **http://127.0.0.1:5000** in your browser. to stop it, click in the
terminal and press `Ctrl + C`.

`--debug` makes the page update when you save a file (just refresh the browser).

**Mac people:** if it says port 5000 is already in use, that's AirPlay.
use `flask --app app run --debug --port 5001` and go to http://127.0.0.1:5001 instead.

### 5) Notes

- **changed `schema.sql`?** the app won't update tables that already exist. in MySQL Workbench run
  `DROP DATABASE lostandfound;` then restart the app (this deletes all test data).
  in Docker, run `docker compose down -v` then `docker compose up --build` instead
- **changed any code and running with Docker?** run `docker compose up --build` again so
  Docker picks up your changes
- if you add a new python package, add it to `requirements.txt` so everyone else gets it too.
  **don't use `pip freeze > requirements.txt`** unless `gunicorn` and `cryptography` are installed
  in your venv, or it will remove them and break Docker
- if you get `ModuleNotFoundError`, your `.venv` probably isn't turned on (or you need to
  run `pip install -r requirements.txt` again)
- `Could not connect to MySQL ... Access denied`: wrong or missing password, set `MYSQL_PASSWORD` again
- `Could not connect to MySQL ... Can't connect`: MySQL isn't running, start it
- to look at the data, open MySQL Workbench and run `USE lostandfound; SELECT * FROM posts;`

this is my first time using Flask so i will update with any other notes as i learn more

-laura

code documentation command line for pydoc. running it locally will show your file path in the html.
a services.html file and models.html file will be created

```
python -m pydoc -w models services.interfaces
```

\*\*updated for seeds
clear previous db

the schema.sql only creates tables now
to fill the db with sample accounts, posts , etc run:

```bash
flask --app app seed
```

this only works in an empty db

```bash
flask --app app seed --reset
```

command for seeds

-eric
