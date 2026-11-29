# Job Application Tracker

A web app to record job applications, update their status, search and filter them, and see a summary.

**Tech:** Python, Flask, SQLite, HTML, CSS, JavaScript (Fetch API)

## Features
- Add, view, edit and delete applications
- Search by company or role, filter by status
- Summary counts for each status
- Input validation on the server
- Each browser sees only its own data (random ID in a signed session cookie)

## Run on your computer
    python -m venv venv
    venv\Scripts\activate          (Mac/Linux: source venv/bin/activate)
    pip install -r requirements.txt
    python app.py
Open http://127.0.0.1:5000

Run the tests with `python -m unittest -v`.

## Push to GitHub
Create an empty repository named `job-application-tracker` on GitHub, then run in this folder:

    git init
    git add .
    git commit -m "Add job application tracker"
    git branch -M main
    git remote add origin https://github.com/truptikirdatt-21/job-application-tracker.git
    git push -u origin main

## Deploy free on PythonAnywhere
Replace `yourusername` with your PythonAnywhere username.

1. Sign up for a free account at pythonanywhere.com.
2. Open **Consoles > Bash** and run:

       git clone https://github.com/truptikirdatt-21/job-application-tracker.git
       mkvirtualenv --python=/usr/bin/python3.13 tracker-env
       pip install -r job-application-tracker/requirements.txt

3. **Web > Add a new web app > Manual configuration > Python 3.13**.
4. In the **Virtualenv** section enter `tracker-env`.
5. Open the **WSGI configuration file**, replace its contents with:

       import sys
       path = '/home/yourusername/job-application-tracker'
       if path not in sys.path:
           sys.path.insert(0, path)

       from app import app as application

6. Click **Reload**. Your site is at `https://yourusername.pythonanywhere.com`
   (EU accounts: `yourusername.eu.pythonanywhere.com`).

Free web apps expire after a month, so log in and extend it from the **Web** tab.
If the site shows an error, read the **Error log** on the Web tab.

## API
| Method | URL | Purpose |
|---|---|---|
| GET | /api/applications?q=&status= | List, search, filter |
| POST | /api/applications | Create |
| PUT | /api/applications/<id> | Update |
| DELETE | /api/applications/<id> | Delete |
| GET | /api/stats | Counts by status |

