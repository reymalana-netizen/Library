import streamlit as st
import sqlite3
from datetime import datetime, timedelta

st.set_page_config(page_title="Library System", layout="wide")

# DATABASE
conn = sqlite3.connect("library.db", check_same_thread=False)
c = conn.cursor()

# CREATE TABLES
c.execute("""
CREATE TABLE IF NOT EXISTS users (
    username TEXT PRIMARY KEY,
    password TEXT
)
""")

c.execute("""
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT,
    author TEXT,
    available INTEGER,
    due TEXT,
    borrower TEXT
)
""")

c.execute("""
CREATE TABLE IF NOT EXISTS history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT,
    book TEXT,
    borrow_time TEXT,
    due_time TEXT
)
""")

conn.commit()

# DEFAULT BOOKS
c.execute("SELECT COUNT(*) FROM books")
if c.fetchone()[0] == 0:
    books = [
        ("Python", "Guido", 1, "", ""),
        ("Java", "James", 1, "", ""),
        ("C++", "Bjarne", 1, "", "")
    ]
    c.executemany(
        "INSERT INTO books(title, author, available, due, borrower) VALUES (?, ?, ?, ?, ?)",
        books
    )
    conn.commit()

if "current_user" not in st.session_state:
    st.session_state.current_user = None

# REGISTER
def register():
    st.title("📌 Register")

    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    if st.button("Register"):
        c.execute("SELECT * FROM users WHERE username=?", (username,))
        if c.fetchone():
            st.error("User already exists")
        else:
            c.execute("INSERT INTO users VALUES (?, ?)", (username, password))
            conn.commit()
            st.success("Registered successfully")

# LOGIN
def login():
    st.title("🔐 Login")

    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    if st.button("Login"):
        c.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
        user = c.fetchone()

        if user:
            st.session_state.current_user = username
            st.rerun()
        else:
            st.error("Invalid login")

# LOGOUT
def logout():
    st.session_state.current_user = None
    st.rerun()


# USER DASHBOARD
def dashboard():
    st.title(f"📚 Welcome, {st.session_state.current_user}")

    # SEARCH BOX
    search = st.text_input("🔍 Search by Title or Author")

    if search:
        query = """
        SELECT * FROM books
        WHERE title LIKE ? OR author LIKE ?
        """
        books = c.execute(query, (f"%{search}%", f"%{search}%")).fetchall()
    else:
        books = c.execute("SELECT * FROM books").fetchall()

    # DISPLAY BOOKS
    cols = st.columns(3)

    for i, book in enumerate(books):
        with cols[i % 3]:

            st.markdown("### 📘 " + book[1])
            st.write("Author:", book[2])

            # AVAILABLE
            if book[3]:
                st.success("Available")

                duration = st.number_input(
                    "Duration",
                    min_value=1,
                    key=f"d{book[0]}"
                )

                dtype = st.selectbox(
                    "Type",
                    ["minutes", "hours", "days"],
                    key=f"t{book[0]}"
                )

                if st.button("Borrow", key=f"b{book[0]}"):
                    if dtype == "minutes":
                        delta = timedelta(minutes=duration)
                    elif dtype == "hours":
                        delta = timedelta(hours=duration)
                    else:
                        delta = timedelta(days=duration)

                    if delta > timedelta(days=2):
                        st.error("Max 2 days only")
                    else:
                        due = datetime.now() + delta

                        c.execute("""
                        UPDATE books
                        SET available=0, due=?, borrower=?
                        WHERE id=?
                        """, (str(due), st.session_state.current_user, book[0]))

                        c.execute("""
                        INSERT INTO history(username, book, borrow_time, due_time)
                        VALUES (?, ?, ?, ?)
                        """, (
                            st.session_state.current_user,
                            book[1],
                            str(datetime.now()),
                            str(due)
                        ))

                        conn.commit()
                        st.rerun()

            else:
                st.error("Not Available")
                st.warning("Available again: " + str(book[4]))

def my_books():
    st.title("📖 My Borrowed Books")

    user = st.session_state.current_user

    # Get books borrowed by current user
    records = c.execute("""
        SELECT title, due, borrower
        FROM books
        WHERE borrower=?
    """, (user,)).fetchall()

    if not records:
        st.info("You currently have no borrowed books.")
        return

    for r in records:
        title = r[0]
        due = r[1]

        st.markdown(f"### 📘 {title}")
        st.write("Due time:", due)

        # check overdue
        if due:
            try:
                due_time = datetime.fromisoformat(due)
                if datetime.now() > due_time:
                    st.error("⚠️ Overdue")
                else:
                    st.success("✅ Active")
            except:
                st.warning("Due date format error")

        st.divider()

# ADMIN PANEL
def admin():
    st.title("🛠 Admin Dashboard")

    if st.button("Logout Admin"):
        logout()

    st.subheader("Registered Users")
    users = c.execute("SELECT * FROM users").fetchall()
    st.table(users)

    st.subheader("Borrow History")
    history = c.execute("SELECT * FROM history").fetchall()
    st.table(history)

    st.subheader("Books Control")

    books = c.execute("SELECT * FROM books").fetchall()

    for book in books:
        st.write(book[1], "-", "Available" if book[3] else "Borrowed")

        if not book[3]:
            if st.button(f"Make Available Again ({book[1]})"):
                c.execute("""
                UPDATE books
                SET available=1, due='', borrower=''
                WHERE id=?
                """, (book[0],))
                conn.commit()
                st.rerun()

# MAIN
def main() -> None:
    if st.session_state.current_user == "admin":
        admin()

    elif st.session_state.current_user:

        menu = st.sidebar.selectbox(
            "Menu",
            ["Dashboard", "My Books"]
        )

        if menu == "Dashboard":
            dashboard()
        else:
            my_books()

    else:
        menu = st.sidebar.selectbox(
            "Menu",
            ["Login", "Register"]
        )

        if menu == "Login":
            login()
        else:
            register()

main()