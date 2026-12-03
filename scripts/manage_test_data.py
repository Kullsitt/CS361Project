"""Create or remove isolated FRWS load-test data in a staging database."""
import argparse
import re
import secrets
import sys
from pathlib import Path
from uuid import UUID, uuid4

from psycopg2 import sql
from psycopg2.extras import RealDictCursor

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.core.config import settings
from app.core.database import get_pool
from app.routers.auth import get_password_hash
from app.routers.dashboard_workloads import create_workload
from app.workload_records import MAPPINGS, RULES, table_for, validate

ACCOUNT_COUNT = 10
WORKLOADS_PER_ACCOUNT = 10
EMAIL_PREFIX = "frws-loadtest"
PROFESSOR_VALUES = {
    "title": "อาจารย์ทดสอบ",
    "first_name_th": "ทดสอบ",
    "department": "ทดสอบระบบ",
    "faculty": "ทดสอบระบบ",
    "role": "teacher",
}


class SavepointConnection:
    """Keep endpoint commits inside the seed transaction."""

    def __init__(self, connection):
        self.connection = connection
        self.restart()

    def restart(self):
        with self.connection.cursor() as cursor:
            cursor.execute("SAVEPOINT load_test_operation")

    def cursor(self, *args, **kwargs):
        return self.connection.cursor(*args, **kwargs)

    def commit(self):
        with self.connection.cursor() as cursor:
            cursor.execute("RELEASE SAVEPOINT load_test_operation")
        self.restart()

    def rollback(self):
        with self.connection.cursor() as cursor:
            cursor.execute("ROLLBACK TO SAVEPOINT load_test_operation")
        self.restart()


def parse_run_id(value):
    try:
        return str(UUID(value))
    except (ValueError, TypeError, AttributeError):
        raise argparse.ArgumentTypeError("run ID must be a UUID") from None


def make_test_email(run_id, account_number):
    return f"{EMAIL_PREFIX}-{run_id}-{account_number:02d}@example.test"


def build_payload(run_id, account_number, workload_number):
    config = RULES["1.1"]
    course = f"LT{run_id[:8]}{account_number:02d}{workload_number:03d}"
    return {
        "category": config["category"],
        "subtype": config["subtype"],
        "role": config["roles"][0]["name"],
        "year": "2569",
        "semester": "1" if workload_number % 2 == 0 else "2",
        "title": course,
        "course": course,
        "hours": "3",
        "credits": "3",
        "students": str(25 + account_number),
        "share": "100",
        "role_note": f"FRWS synthetic load test {run_id}",
        "attachments": [],
    }


def validate_database_target(args):
    database_name = settings.DB_NAME.strip()
    database_host = settings.DB_HOST.strip()
    if not database_name or not database_host:
        raise RuntimeError("DB_NAME and DB_HOST must be set in backend/.env.")
    lowered_name = database_name.lower()
    name_tokens = set(re.split(r"[^a-z0-9]+", lowered_name))
    is_staging = bool(name_tokens.intersection({"stage", "staging", "test", "testing"}))
    if is_staging and not name_tokens.intersection({"prod", "production", "live"}):
        return
    if not getattr(args, "allow_production", False):
        raise RuntimeError(
            "Refusing writes to a non-staging database. To explicitly allow it, "
            "pass --allow-production and confirm the exact DB name and host."
        )
    if getattr(args, "confirm_production_db", None) != database_name:
        raise RuntimeError("Production DB confirmation must exactly match backend/.env DB_NAME.")
    if getattr(args, "confirm_production_host", None) != database_host:
        raise RuntimeError("Production host confirmation must exactly match backend/.env DB_HOST.")


def verify_connected_database(connection, args):
    with connection.cursor() as cursor:
        cursor.execute("SELECT current_database(), inet_server_addr()::text")
        actual_name, server_address = cursor.fetchone()
    if actual_name != args.confirm_database:
        raise RuntimeError("Connected database does not match the configured database.")
    print(f"Connected database: {actual_name} (server {server_address or 'local socket'})")


def professor_columns(cursor):
    cursor.execute(
        """SELECT column_name, is_nullable, column_default, is_identity, is_generated
           FROM information_schema.columns
           WHERE table_schema = 'public' AND table_name = 'professors'"""
    )
    return {row["column_name"]: row for row in cursor.fetchall()}


def insert_test_professor(cursor, columns, professor_id, email, password_hash, account_number):
    values = {
        "id": professor_id,
        "email": email,
        "password_hash": password_hash,
        **PROFESSOR_VALUES,
        "first_name_th": f"ทดสอบ{account_number:02d}",
        "last_name_th": "ระบบโหลด",
    }
    missing = [
        name for name, metadata in columns.items()
        if metadata["is_nullable"] == "NO"
        and metadata["column_default"] is None
        and metadata["is_identity"] != "YES"
        and metadata["is_generated"] == "NEVER"
        and name not in values
    ]
    if missing:
        raise RuntimeError(
            "Cannot safely seed professors; required columns need explicit synthetic values: "
            + ", ".join(sorted(missing))
        )
    values = {name: value for name, value in values.items() if name in columns}
    query = sql.SQL("INSERT INTO public.professors ({}) VALUES ({})").format(
        sql.SQL(", ").join(map(sql.Identifier, values)),
        sql.SQL(", ").join(sql.Placeholder() for _ in values),
    )
    cursor.execute(query, tuple(values.values()))


def seed(args):
    validate_database_target(args)
    run_id = str(uuid4())
    password = secrets.token_urlsafe(24)
    hashed_password = get_password_hash(password)
    connection = get_pool().getconn()
    try:
        verify_connected_database(connection, args)
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            columns = professor_columns(cursor)
            operation = SavepointConnection(connection)
            for account_number in range(1, ACCOUNT_COUNT + 1):
                professor_id = str(uuid4())
                email = make_test_email(run_id, account_number)
                insert_test_professor(
                    cursor, columns, professor_id, email, hashed_password, account_number
                )
                user = {"id": professor_id, "role": "teacher"}
                for workload_number in range(WORKLOADS_PER_ACCOUNT):
                    payload = build_payload(run_id, account_number, workload_number)
                    validate(payload)
                    create_workload(payload, user, operation)
        connection.commit()
        print(f"Seeded run ID: {run_id}")
        print(f"Created {ACCOUNT_COUNT} synthetic accounts and "
              f"{ACCOUNT_COUNT * WORKLOADS_PER_ACCOUNT} workload rows.")
        print(f"Account emails: {EMAIL_PREFIX}-{run_id}-01..{ACCOUNT_COUNT:02d}@example.test")
        print(f"Shared one-time test password: {password}")
        print("Save the run ID for cleanup; the password will not be written to a file.")
    except Exception:
        connection.rollback()
        raise
    finally:
        get_pool().putconn(connection)


def cleanup(args):
    validate_database_target(args)
    connection = get_pool().getconn()
    try:
        verify_connected_database(connection, args)
        email_pattern = f"{EMAIL_PREFIX}-{args.run_id}-%@example.test"
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT id::text FROM public.professors WHERE email LIKE %s FOR UPDATE",
                (email_pattern,),
            )
            professor_ids = [row[0] for row in cursor.fetchall()]
            if not professor_ids:
                raise RuntimeError(f"No test accounts found for run ID {args.run_id}; nothing deleted.")
            if len(professor_ids) > ACCOUNT_COUNT:
                raise RuntimeError("More matching test accounts than the script can create; refusing cleanup.")
            for table in (*MAPPINGS, "extra_score_items"):
                cursor.execute(
                    sql.SQL("DELETE FROM public.{} WHERE submission_id IN "
                            "(SELECT id FROM public.workload_submissions "
                            "WHERE professor_id::text = ANY(%s))")
                    .format(sql.Identifier(table)),
                    (professor_ids,),
                )
            cursor.execute(
                "DELETE FROM public.workload_submissions WHERE professor_id::text = ANY(%s)",
                (professor_ids,),
            )
            cursor.execute(
                "DELETE FROM public.professors WHERE id::text = ANY(%s)",
                (professor_ids,),
            )
            deleted_accounts = cursor.rowcount
        connection.commit()
        print(f"Removed {deleted_accounts} test accounts and their workload/submission data "
              f"for run ID {args.run_id}.")
    except Exception:
        connection.rollback()
        raise
    finally:
        get_pool().putconn(connection)


def parser():
    root = argparse.ArgumentParser(description=__doc__)
    commands = root.add_subparsers(dest="command", required=True)
    for name in ("seed", "cleanup"):
        command = commands.add_parser(
            name,
            help=("Create synthetic accounts/workloads" if name == "seed"
                  else "Remove data created by a specific seed run"),
        )
        command.add_argument(
            "--allow-production",
            action="store_true",
            help="Explicitly allow a non-staging database after exact target confirmation",
        )
        command.add_argument("--confirm-production-db")
        command.add_argument("--confirm-production-host")
        if name == "cleanup":
            command.add_argument("--run-id", required=True, type=parse_run_id)
    return root


def main():
    args = parser().parse_args()
    try:
        args.confirm_database = settings.DB_NAME
        (seed if args.command == "seed" else cleanup)(args)
    except Exception as error:
        print(f"Test-data operation failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
