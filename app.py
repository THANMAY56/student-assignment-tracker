# ============================================================
# app.py — The brain of the Assignment Tracker
# This is the only Python file we need for the whole project.
# ============================================================

# Step 1: Import Flask and the tools we need from it.
#
# NEW in Step 3 — we added four more imports:
#
# - Flask           : the main class that creates our web application
# - render_template : tells Flask to find an HTML file and send it to the browser
# - request         : lets us read data the browser sends to us (e.g. form fields)
# - redirect        : tells the browser to go to a different URL
# - url_for         : generates a URL from a function name (safer than hardcoding "/")
# - abort           : sends an error response (e.g. 404 Not Found) when needed
#
# WHY request?
#   When a user fills out a form and clicks Submit, the browser sends the data
#   to Flask as an HTTP POST request. `request.form` is a dictionary that holds
#   all those submitted values. Without it we could not read form input.
#
# WHY redirect + url_for?
#   After an INSERT, UPDATE, or DELETE we must NOT render a page directly.
#   If we did, refreshing the browser would re-submit the form and duplicate
#   the action. Instead we redirect the browser to a new GET request.
#   url_for("index") generates the URL for the index() function (i.e. "/"),
#   so if we ever change our URL structure, we only change it in one place.
#
# WHY abort?
#   If someone visits /edit/9999 and id 9999 doesn't exist, we should return
#   a 404 "Not Found" response — not crash with an unhandled error.
from flask import Flask, render_template, request, redirect, url_for, abort

# NEW in Step 5: import date so we can pass today's date to the template.
# The index template uses it to detect overdue assignments (due_date < today).
# date.today().isoformat() returns a string like "2026-12-02" — same YYYY-MM-DD
# format we store in the database, so a simple string comparison works correctly.
from datetime import date

# sqlite3 is built into Python — no installation needed.
import sqlite3

# DATABASE constant — the filename of our SQLite database file.
# Every function that needs the database refers to this single constant.
DATABASE = "assignments.db"

# Create the Flask application.
# Flask(__name__) uses the current file's location to find templates/ and static/.
app = Flask(__name__)


# ============================================================
# DATABASE HELPER FUNCTIONS
# (unchanged from Step 2)
# ============================================================

def get_db():
    """Open a connection to the database and return it.

    row_factory = sqlite3.Row means rows behave like dictionaries,
    so we can write row["title"] instead of the harder-to-read row[0].
    """
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create the assignments table if it does not already exist.

    Called once at startup. IF NOT EXISTS means it is safe to call
    every time the app restarts — it will never overwrite existing data.
    """
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS assignments (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            title       TEXT    NOT NULL,
            subject     TEXT    NOT NULL,
            due_date    TEXT    NOT NULL,
            description TEXT,
            status      TEXT    NOT NULL DEFAULT 'pending'
        )
    """)

    conn.commit()
    conn.close()
    print("Database initialised. Table 'assignments' is ready.")


# Run init_db() once automatically every time the Flask server starts.
init_db()


# ============================================================
# FLASK ROUTES — CRUD OPERATIONS
# ============================================================
#
# QUICK REFERENCE: GET vs POST
#
#   GET  — The browser is ASKING for something to display.
#          No data is being sent; the URL itself is the whole request.
#          Example: opening a page, clicking a navigation link.
#          Safe to repeat — refreshing a GET page never causes side effects.
#
#   POST — The browser is SENDING data to the server for processing.
#          Form fields travel inside the request body (not visible in the URL).
#          Example: submitting a form, clicking Delete, clicking Mark Done.
#          Not safe to repeat — refreshing a POST would resubmit the data.
#          That is why every POST route ends with redirect(), not render_template().
#
# RULE TO REMEMBER:
#   GET  → show something
#   POST → do something, then redirect
# ============================================================


# ------------------------------------------------------------
# ROUTE 1: GET /
# Read — Fetch and display all assignments
# ------------------------------------------------------------
#
# This is the homepage. It runs when you visit http://127.0.0.1:5000/
#
# What it does, step by step:
#   1. Opens a database connection
#   2. Runs a SELECT query to fetch every row from the assignments table,
#      sorted by due_date so the most urgent deadlines appear first
#   3. Passes that list to the index.html template
#   4. Closes the database connection
#
# methods=["GET"] is the default for @app.route, so we don't need to write it,
# but it makes the intent explicit.
@app.route("/")
def index():
    conn = get_db()
    cursor = conn.cursor()

    # Fetch all assignments sorted by due date (earliest deadline first).
    cursor.execute("SELECT * FROM assignments ORDER BY due_date ASC")
    assignments = cursor.fetchall()
    conn.close()

    # Today's date as YYYY-MM-DD string — used for overdue detection in both
    # the Python stats calculation below and in the Jinja2 template.
    today = date.today().isoformat()

    # ----------------------------------------------------------------
    # DASHBOARD STATISTICS
    # We calculate four numbers from the assignments list in Python,
    # then pass them to the template so it can display the stat cards.
    #
    # We loop through the list once and count with simple integer variables.
    # An assignment is "overdue" when it is still pending AND its due date
    # is in the past (due_date string < today string — works because both
    # are YYYY-MM-DD, so alphabetical order == chronological order).
    # ----------------------------------------------------------------
    total     = len(assignments)              # total rows in the list
    completed = sum(1 for a in assignments if a["status"] == "done")
    overdue   = sum(1 for a in assignments
                    if a["status"] != "done" and a["due_date"] < today)
    pending   = total - completed             # pending = everything not done
    # Note: pending includes overdue items (overdue is a subset of pending).

    return render_template(
        "index.html",
        assignments=assignments,
        today=today,
        stats={
            "total":     total,
            "pending":   pending,
            "completed": completed,
            "overdue":   overdue,
        }
    )


# ------------------------------------------------------------
# ROUTE 2: GET /add
# Read — Show the empty "Add Assignment" form
# ------------------------------------------------------------
#
# No database work needed here. We are just displaying a blank form.
# The user will fill it in and click Submit, which triggers Route 3 (POST /add).
@app.route("/add")
def add():
    return render_template("add.html")


# ------------------------------------------------------------
# ROUTE 3: POST /add
# Create — Receive form data and insert a new assignment
# ------------------------------------------------------------
#
# This route is triggered when the user submits the Add Assignment form.
#
# request.form is a dictionary of all the values the user typed.
# If the form has <input name="title">, we read it with request.form["title"].
#
# .strip() removes any leading/trailing whitespace from the input.
# This prevents accidentally storing " Math Homework " with extra spaces.
#
# After inserting, we redirect to "/" (the homepage) so the user sees
# the updated list. We NEVER call render_template after a POST —
# that would cause the browser to re-submit the form if the user refreshes.
@app.route("/add", methods=["POST"])
def add_assignment():
    # Read every field the user submitted in the form
    title       = request.form["title"].strip()
    subject     = request.form["subject"].strip()
    due_date    = request.form["due_date"].strip()
    description = request.form.get("description", "").strip()
    # request.form.get("description", "") is used instead of request.form["description"]
    # because description is optional. .get() returns "" if the field is missing
    # instead of raising a KeyError crash.

    conn = get_db()
    cursor = conn.cursor()

    # INSERT INTO adds a new row.
    # The ? placeholders are filled in by the tuple in the second argument.
    # This is called a parameterized query and it protects against SQL injection —
    # malicious input typed into a form field can never alter the SQL command itself.
    cursor.execute(
        "INSERT INTO assignments (title, subject, due_date, description) VALUES (?, ?, ?, ?)",
        (title, subject, due_date, description)
    )
    # We did not set `status` — SQLite fills it in as 'pending' automatically
    # because of the DEFAULT 'pending' we defined in CREATE TABLE.

    conn.commit()   # Save the new row permanently
    conn.close()

    # redirect() tells the browser: "Go to this URL now."
    # url_for("index") generates the URL for our index() function, which is "/".
    # Using url_for() instead of hardcoding "/" means if we ever rename the route,
    # we only change it in one place.
    return redirect(url_for("index"))


# ------------------------------------------------------------
# ROUTE 4: GET /edit/<id>
# Read — Fetch one assignment and show it pre-filled in the edit form
# ------------------------------------------------------------
#
# <id> in the URL is a variable — Flask captures whatever number is there
# and passes it to the function as the parameter `assignment_id`.
# Example: visiting /edit/3 sets assignment_id = 3
#
# We use this id to look up the specific assignment in the database.
@app.route("/edit/<int:assignment_id>")
def edit(assignment_id):
    # int: before assignment_id tells Flask to only match integer values.
    # If someone visits /edit/abc, Flask returns a 404 automatically.

    conn = get_db()
    cursor = conn.cursor()

    # SELECT ... WHERE id = ? finds exactly one row with that id.
    # fetchone() returns a single row (or None if nothing matched).
    cursor.execute("SELECT * FROM assignments WHERE id = ?", (assignment_id,))
    assignment = cursor.fetchone()
    conn.close()

    # If the id does not exist in the database, abort(404) sends a
    # "404 Not Found" HTTP response. This is cleaner than letting the
    # code crash with an AttributeError further down.
    if assignment is None:
        abort(404)

    # Pass the single assignment row to the edit template so its fields
    # can be pre-filled with the existing values.
    return render_template("edit.html", assignment=assignment)


# ------------------------------------------------------------
# ROUTE 5: POST /edit/<id>
# Update — Receive edited form data and update the assignment in the database
# ------------------------------------------------------------
#
# Same URL as Route 4, but method="POST".
# Flask distinguishes the two by the HTTP method, not just the URL.
# Route 4 (GET)  → show the form
# Route 5 (POST) → process the submitted form
@app.route("/edit/<int:assignment_id>", methods=["POST"])
def edit_assignment(assignment_id):
    # Read the submitted form values (same approach as Route 3)
    title       = request.form["title"].strip()
    subject     = request.form["subject"].strip()
    due_date    = request.form["due_date"].strip()
    description = request.form.get("description", "").strip()

    conn = get_db()
    cursor = conn.cursor()

    # First, check the assignment actually exists before trying to update it.
    cursor.execute("SELECT id FROM assignments WHERE id = ?", (assignment_id,))
    if cursor.fetchone() is None:
        conn.close()
        abort(404)

    # UPDATE changes the values of an existing row.
    # SET lists which columns to change and to what values.
    # WHERE id = ? ensures we only update the one row with the matching id.
    # Without WHERE, every row in the table would be updated — a common mistake!
    cursor.execute(
        """
        UPDATE assignments
        SET title = ?, subject = ?, due_date = ?, description = ?
        WHERE id = ?
        """,
        (title, subject, due_date, description, assignment_id)
    )
    # Note: we do NOT update `status` here.
    # Changing completion status is handled by the separate /complete/<id> route.

    conn.commit()
    conn.close()

    return redirect(url_for("index"))


# ------------------------------------------------------------
# ROUTE 6: POST /delete/<id>
# Delete — Remove an assignment permanently from the database
# ------------------------------------------------------------
#
# Using POST (not GET) for delete is the correct approach.
# A GET link can be triggered accidentally (e.g. a browser pre-fetches links,
# a user shares the URL). A POST requires a deliberate form submission,
# so the assignment can only be deleted by an intentional button click.
#
# In the HTML template (Step 4), this will be a small <form> with a
# hidden submit button — that is the standard way to send a POST from a link.
@app.route("/delete/<int:assignment_id>", methods=["POST"])
def delete_assignment(assignment_id):
    conn = get_db()
    cursor = conn.cursor()

    # Confirm the assignment exists before attempting to delete it.
    cursor.execute("SELECT id FROM assignments WHERE id = ?", (assignment_id,))
    if cursor.fetchone() is None:
        conn.close()
        abort(404)

    # DELETE FROM removes the row permanently.
    # WHERE id = ? ensures only the specific assignment is deleted.
    cursor.execute("DELETE FROM assignments WHERE id = ?", (assignment_id,))

    conn.commit()
    conn.close()

    return redirect(url_for("index"))


# ------------------------------------------------------------
# ROUTE 7: POST /complete/<id>
# Update — Mark an assignment as done
# ------------------------------------------------------------
#
# This is a specialised UPDATE that only changes the `status` column.
# We keep it separate from the edit route so the user can mark an
# assignment done with a single button click, without filling in a form.
#
# Again, POST is used for the same safety reason as /delete.
@app.route("/complete/<int:assignment_id>", methods=["POST"])
def complete_assignment(assignment_id):
    conn = get_db()
    cursor = conn.cursor()

    # Check the assignment exists
    cursor.execute("SELECT id FROM assignments WHERE id = ?", (assignment_id,))
    if cursor.fetchone() is None:
        conn.close()
        abort(404)

    # UPDATE only the status column — leave all other columns unchanged.
    cursor.execute(
        "UPDATE assignments SET status = 'done' WHERE id = ?",
        (assignment_id,)
    )

    conn.commit()
    conn.close()

    return redirect(url_for("index"))


# ============================================================
# START THE SERVER
# ============================================================
#
# debug=True: auto-restart on save + detailed error pages in the browser.
# Only ever use this during development, never on a live/public server.
if __name__ == "__main__":
    app.run(debug=True)
