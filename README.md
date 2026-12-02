# Student Assignment and Due Date Monitor

An online application designed with SQLite and Python Flask to assist students in tracking deadlines, managing assignments, and keeping track of their progress.

## Features

- Include new tasks.
- Modify and remove assignments.
- Mark tasks as finished.
- Keep track of assignments that are due, finished, and pending.
- Dashboard containing statistics about assignments.
- User interface that is responsive.

## Tech Stack

- Python
- Flask
- SQLite
- HTML
- CSS
- Jinja2

## Project Structure

```text
assignment_tracker/
├── app.py
├── requirements.txt
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── add.html
│   └── edit.html
└── static/
    └── style.css
```

## Installing and Configuring This Repository

1. Clone the repository:

```bash
git clone https://github.com/THANMAY56/student-assignment-tracker
```

2. Go to the project folder by typing:

```bash
cd assignment_tracker
```

3. Use the command below to create a virtual environment:

```bash
python -m venv venv
```

4. Use Windows PowerShell to activate it:

```powershell
.\venv\Scripts\Activate.ps1
```

5. Install dependencies:

```bash
pip install -r requirements.txt
```

6. Launch the program:

```bash
python app.py
```

7. Go to the following address in your browser:

```text
http://127.0.0.1:5000
```

## What I Discovered

- Using Flask to create web applications.
- Putting CRUD operations into practice.
- Python and SQLite connection.
- Managing GET and POST requests via HTTP.
- Utilizing Jinja2 templates.
- Creating user interfaces with HTML and CSS.

## Upcoming Enhancements

- Assignment search.
