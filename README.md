# lostandfound

hi guys :)

some notes before u start:

I set this up with Flask so we can code with python.

## 1) How to set up to code with VSCode and push to GitHub

1. download GitHub Desktop and log in
2. top right corner -> open lostandfound repo
3. in main screen look at "open the repository in your external editor"
   --> select your editor in settings if this is your first time using this
4. click on "Open in [your preferred editor]" (mine is VSCode)

**before you start working every time:** click **Fetch origin / Pull origin** in GitHub
Desktop so you have everyone's latest changes. this helps avoid merge conflicts!!

**when you're done:** in GitHub Desktop, check the files you changed, write a short
summary of what you did, click **Commit to main**, then **Push origin**.

## 2) What's in the repo

```
.venv/  ----------------------- \
__pycache__/ ------------------- DO NOTTTTTT TOUCH - THESE ARE CONFIGURATION FOLDERS
.vscode/ ---------------------- /     (they stay on your computer, they don't go on GitHub)

static/  ----> all CSS files go in here (this is where Flask looks for them)
   assets/ --> images and icons
templates/ --> all HTML files go in here (this is where Flask looks for them)

.gitignore --> tells GitHub to ignore all config and env

app.py --> main python code

requirements.txt --> dependencies

sakshams_version/ --> Saksham's version of the app (its own separate Flask app, see below)
```

## 3) How to run the main app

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

**every time after that:**

Mac:
```
source .venv/bin/activate
flask --app app run --debug
```

Windows:
```
.venv\Scripts\activate
flask --app app run --debug
```

you should see `(.venv)` at the start of the terminal line once it's on.
then open **http://127.0.0.1:5000** in your browser. to stop it, click in the
terminal and press `Ctrl + C`.

`--debug` makes the page update when you save a file (just refresh the browser).

**Mac people:** if it says port 5000 is already in use, that's AirPlay.
use `flask --app app run --debug --port 5001` and go to http://127.0.0.1:5001 instead.

## 4) Saksham's version

Saksham's version is in the `sakshams_version/` folder. it has its own packages and
its own instructions, so read
**[sakshams_version/README.md](sakshams_version/README.md)** to run it.

it runs on port 5001 so you can have it open at the same time as the main app
(if you moved the main app to 5001 because of AirPlay, use `--port 5002` for one of them).

## 5) Notes

- if you add a new python package, run `pip freeze > requirements.txt` so everyone
  else gets it too
- if you get `ModuleNotFoundError`, your `.venv` probably isn't turned on (or you need to
  run `pip install -r requirements.txt` again)

this is my first time using Flask so i will update with any other notes as i learn more

-laura
