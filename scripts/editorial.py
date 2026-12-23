"""Offline editorial queue. Use a private encrypted volume outside the site and repository."""
import argparse
import getpass
import hashlib
import json
import os
import secrets
import sqlite3
from pathlib import Path


def initialize(path):
    with path.open("xb"):
        pass
    db = sqlite3.connect(path)
    db.executescript("""
        CREATE TABLE accounts (digest TEXT PRIMARY KEY, role TEXT NOT NULL);
        CREATE TABLE packets (id INTEGER PRIMARY KEY, payload TEXT, status TEXT DEFAULT 'pending');
        CREATE TABLE history (packet INTEGER, actor TEXT, action TEXT, stamp TEXT DEFAULT CURRENT_TIMESTAMP);
    """)
    return db


def fingerprint(token):
    return hashlib.sha256(token.encode()).hexdigest()


def issue(db, role):
    token = secrets.token_urlsafe(32)
    db.execute("INSERT INTO accounts VALUES (?,?)", (fingerprint(token), role))
    return token


def run(db, token, action, packet=None, payload=None):
    actor = fingerprint(token)
    role = db.execute("SELECT role FROM accounts WHERE digest=?", (actor,)).fetchone()
    grants = {"author": {"submit"}, "reviewer": {"queue", "read", "recommend", "return"},
              "editor": {"queue", "read", "accept", "return"}}
    if not role or action not in grants[role[0]]:
        raise PermissionError("Access denied")
    if action == "submit":
        if not payload or len(payload) > 5000000:
            raise ValueError("Check packet length")
        data = json.loads(payload)
        if (set(data) != {"format", "iv", "data"} or data["format"] != "wwam-protected-1"
                or not isinstance(data["data"], str) or not isinstance(data["iv"], str)):
            raise ValueError("Expected a protected review copy")
        import base64
        if len(base64.b64decode(data["iv"], validate=True)) != 12 or len(base64.b64decode(data["data"], validate=True)) < 17:
            raise ValueError("Invalid envelope")
        packet = db.execute("INSERT INTO packets(payload) VALUES (?)", (payload,)).lastrowid
    elif action == "queue":
        return db.execute("SELECT id,status FROM packets ORDER BY id").fetchall()
    elif action == "read":
        row = db.execute("SELECT payload FROM packets WHERE id=?", (packet,)).fetchone()
        if not row:
            raise ValueError("Unknown packet")
        return row[0]
    else:
        previous = "recommend" if action == "accept" or role[0] == "editor" else "pending"
        if not db.execute("UPDATE packets SET status=? WHERE id=? AND status=?", (action, packet, previous)).rowcount:
            raise ValueError("Invalid transition")
    db.execute("INSERT INTO history(packet,actor,action) VALUES (?,?,?)", (packet, actor, action))
    return packet


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("action", choices=["init", "submit", "queue", "read", "recommend", "accept", "return"])
    parser.add_argument("--packet", type=int)
    parser.add_argument("--file", type=Path)
    args = parser.parse_args()
    if args.action == "init":
        with initialize(args.database) as conn:
            for name in ("author", "reviewer", "editor"):
                print(name, issue(conn, name))
    else:
        with sqlite3.connect(args.database.resolve().as_uri() + "?mode=rw", uri=True) as conn:
            body = args.file.read_text() if args.action == "submit" else None
            result = run(conn, getpass.getpass("Role token "), args.action, args.packet, body)
            if args.action == "read":
                with args.file.open("x") as out:
                    out.write(result)
            else:
                print(result)
