import sqlite3
from contextlib import closing

from app.config import database_path


def get_conn():
    conn = sqlite3.connect(database_path())
    conn.row_factory = sqlite3.Row
    conn.execute(
        """CREATE TABLE IF NOT EXISTS groups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT
        )"""
    )
    conn.execute(
        """CREATE TABLE IF NOT EXISTS members (
            group_id INTEGER,
            name TEXT,
            position INTEGER
        )"""
    )
    conn.execute(
        """CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER,
            payer TEXT,
            amount TEXT,
            description TEXT
        )"""
    )
    conn.execute(
        """CREATE TABLE IF NOT EXISTS expense_shares (
            expense_id INTEGER,
            name TEXT,
            position INTEGER
        )"""
    )
    return conn


def insert_group(name, participants):
    with closing(get_conn()) as conn, conn:
        group_id = conn.execute("INSERT INTO groups (name) VALUES (?)", (name,)).lastrowid
        conn.executemany(
            "INSERT INTO members (group_id, name, position) VALUES (?, ?, ?)",
            [(group_id, person, index) for index, person in enumerate(participants)],
        )
    return group_id


def get_group(group_id):
    with closing(get_conn()) as conn:
        row = conn.execute("SELECT id, name FROM groups WHERE id = ?", (group_id,)).fetchone()
        if row is None:
            return None
        members = conn.execute(
            "SELECT name FROM members WHERE group_id = ? ORDER BY position", (group_id,)
        ).fetchall()
        return {"id": row["id"], "name": row["name"], "participants": [m["name"] for m in members]}


def insert_expense(group_id, payer, amount, description, participants):
    with closing(get_conn()) as conn, conn:
        expense_id = conn.execute(
            "INSERT INTO expenses (group_id, payer, amount, description) VALUES (?, ?, ?, ?)",
            (group_id, payer, amount, description),
        ).lastrowid
        conn.executemany(
            "INSERT INTO expense_shares (expense_id, name, position) VALUES (?, ?, ?)",
            [(expense_id, person, index) for index, person in enumerate(participants)],
        )
    return expense_id


def list_expenses(group_id):
    with closing(get_conn()) as conn:
        rows = conn.execute(
            "SELECT id, payer, amount, description FROM expenses WHERE group_id = ? ORDER BY id",
            (group_id,),
        ).fetchall()
        expenses = []
        for row in rows:
            shares = conn.execute(
                "SELECT name FROM expense_shares WHERE expense_id = ? ORDER BY position",
                (row["id"],),
            ).fetchall()
            expenses.append(dict(row, participants=[share["name"] for share in shares]))
        return expenses
