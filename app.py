import os
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, flash

app = Flask(__name__)
app.secret_key = "super_secret_dev_key_change_in_production"

# Ensure the instance folder exists for SQLite
DATABASE_PATH = os.path.join(app.instance_path, 'students.db')
os.makedirs(app.instance_path, exist_ok=True)

def get_db_connection():
    """Establishes a connection to the SQLite database with row factory enabled."""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initializes the database schema if it doesn't already exist."""
    with get_db_connection() as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS students (
                id_number TEXT PRIMARY KEY,
                lastname TEXT NOT NULL,
                firstname TEXT NOT NULL,
                course TEXT NOT NULL,
                level TEXT NOT NULL
            )
        ''')
        conn.commit()

# Initialize the DB right away
init_db()

@app.route('/', methods=['GET'])
def index():
    """Displays the student registry management dashboard."""
    # Look for an optional edit parameter to populate the form
    edit_id = request.args.get('edit_id')
    student_to_edit = None

    with get_db_connection() as conn:
        students = conn.execute('SELECT * FROM students').fetchall()
        if edit_id:
            student_to_edit = conn.execute(
                'SELECT * FROM students WHERE id_number = ?', (edit_id,)
            ).fetchone()

    return render_template('index.html', students=students, student_to_edit=student_to_edit)

@app.route('/upsert', methods=['POST'])
def upsert_student():
    """Handles both inserting a new student and updating an existing one."""
    id_number = request.form.get('id-number').strip()
    lastname = request.form.get('lastname').strip()
    firstname = request.form.get('firstname').strip()
    course = request.form.get('course')
    level = request.form.get('level')
    
    # Hidden field to determine if we are modifying an existing record or changing its PK
    is_edit_mode = request.form.get('is_edit_mode') == 'true'
    original_id = request.form.get('original_id_number')

    if not id_number or not lastname or not firstname or not course or not level:
        flash("All fields are strictly required.", "error")
        return redirect(url_for('index'))

    with get_db_connection() as conn:
        try:
            if is_edit_mode:
                # If updating an existing record
                conn.execute('''
                    UPDATE students 
                    SET id_number = ?, lastname = ?, firstname = ?, course = ?, level = ?
                    WHERE id_number = ?
                ''', (id_number, lastname, firstname, course, level, original_id))
                flash("Student record updated successfully!", "success")
            else:
                # If creating a completely new record
                conn.execute('''
                    INSERT INTO students (id_number, lastname, firstname, course, level)
                    VALUES (?, ?, ?, ?, ?)
                ''', (id_number, lastname, firstname, course, level))
                flash("New student registered successfully!", "success")
        except sqlite3.IntegrityError:
            flash(f"Error: A student with ID '{id_number}' already exists.", "error")
            
    return redirect(url_for('index'))

@app.route('/delete/<string:id_number>', methods=['POST'])
def delete_student(id_number):
    """Deletes a student record securely via POST submission."""
    with get_db_connection() as conn:
        conn.execute('SELECT * FROM students WHERE id_number = ?', (id_number,))
        conn.execute('DELETE FROM students WHERE id_number = ?', (id_number,))
        flash("Student record dropped successfully.", "success")
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)