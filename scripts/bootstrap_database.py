"""Bootstrap an empty database and import verified public faculty facts.

Usage: python scripts/bootstrap_database.py --env-file PATH --faculty-json PATH
       --confirm-host HOST --confirm-db NAME
Does not create passwords, research publications, or workload submissions.
"""
import argparse
import json
import sys
from pathlib import Path

from dotenv import load_dotenv
import psycopg2

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('env-file', 'faculty-json', 'confirm-host', 'confirm-db'):
        parser.add_argument('--' + name, required=True)
    args = parser.parse_args()
    load_dotenv(args.env_file)
    sys.path.insert(0, str(ROOT / 'backend'))
    from app.core.config import settings
    if (settings.DB_HOST, settings.DB_NAME) != (args.confirm_host, args.confirm_db):
        raise SystemExit('Configured database does not match explicit target confirmation.')
    dataset = json.loads(Path(args.faculty_json).read_text(encoding='utf-8'))
    if dataset['source'] != 'https://cs.sci.tu.ac.th/faculty-member-th/':
        raise SystemExit('Unexpected faculty source.')
    rows = dataset['faculty']
    if not rows or len({r['email'] for r in rows}) != len(rows):
        raise SystemExit('Empty dataset or duplicate emails.')
    columns = ['title', 'first_name_th', 'last_name_th', 'academic_rank', 'email',
               'phone_number', 'expertise', 'profile_url', 'faculty', 'department']
    conn = psycopg2.connect(host=settings.DB_HOST, port=settings.DB_PORT,
                            dbname=settings.DB_NAME, user=settings.DB_USER,
                            password=settings.DB_PASSWORD, connect_timeout=10)
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute("SET LOCAL lock_timeout='5s'; SET LOCAL statement_timeout='60s'")
                cur.execute('SELECT current_database()')
                if cur.fetchone()[0] != args.confirm_db:
                    raise RuntimeError('Connected database name mismatch.')
                cur.execute("SELECT tablename FROM pg_tables WHERE schemaname='public'")
                if cur.fetchall():
                    raise RuntimeError('Refusing bootstrap: public schema already has tables.')
                for name in ('000_initial_schema.sql', '001_dashboard_fields.sql', '003_restore_original_schema.sql'):
                    cur.execute((ROOT / 'backend/migrations' / name).read_text(encoding='utf-8'))
                cur.executemany('INSERT INTO professors (' + ','.join(columns) + ') VALUES (' +
                                ','.join(['%s'] * len(columns)) + ')',
                                [tuple(row[c] for c in columns) for row in rows])
                cur.execute('SELECT count(*) FROM professors')
                if cur.fetchone()[0] != len(rows):
                    raise RuntimeError('Faculty count mismatch.')
        print(f'Created schema and imported {len(rows)} faculty profiles. No login passwords created.')
    finally:
        conn.close()


if __name__ == '__main__':
    main()
