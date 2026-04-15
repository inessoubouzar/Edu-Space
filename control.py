from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import os
import shutil
import time
from datetime import datetime

DBNAME = 'my_db.sqlite'

# 🔹 Fonctions génériques pour interagir avec la base de données
def db_fetch(query, args=(), all=False, db_name=DBNAME):
    with sqlite3.connect(db_name) as conn:
        conn.row_factory = sqlite3.Row 
        cur = conn.execute(query, args)
        if all:
            res = cur.fetchall()
            return [dict(row) for row in res]
        else:
            res = cur.fetchone()
            return dict(res) if res else None

def db_insert(query, args=(), db_name=DBNAME):
    with sqlite3.connect(db_name) as conn:
        cur = conn.execute(query, args)
        conn.commit()
        return cur.lastrowid

def db_run(query, args=(), db_name=DBNAME):
    with sqlite3.connect(db_name) as conn:
        conn.execute(query, args)
        conn.commit()

def db_update(query, args=(), db_name=DBNAME):
    with sqlite3.connect(db_name) as conn:
        cur = conn.execute(query, args)
        conn.commit()
        return cur.rowcount

def get_db_connection():
    conn = sqlite3.connect(DBNAME)
    conn.row_factory = sqlite3.Row
    return conn

# 🔹 Variable globale pour les erreurs
error = ''
