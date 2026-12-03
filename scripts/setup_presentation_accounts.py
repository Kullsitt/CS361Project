"""Set up the two explicitly requested presentation accounts; prompt for passwords."""
import getpass
import sys
from pathlib import Path
from dotenv import load_dotenv
from psycopg2.extras import RealDictCursor

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / '.env')
sys.path.insert(0, str(ROOT / 'backend'))
from app.core.config import settings
from app.core.database import get_pool
from app.routers.auth import get_password_hash, verify_password


def main():
    if (settings.DB_HOST, settings.DB_NAME) != (
        'frws-db.ci2era1ikuk0.us-east-1.rds.amazonaws.com', 'cs361_db'
    ):
        raise SystemExit('Wrong database target; no changes made.')
    password = getpass.getpass('Password for both presentation accounts: ')
    if not password or password != getpass.getpass('Confirm password: '):
        raise SystemExit('Passwords empty or different; no changes made.')
    conn = get_pool().getconn()
    try:
        with conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("SELECT id, first_name_th, last_name_th FROM professors WHERE email=%s FOR UPDATE", ('rattanat@tu.ac.th',))
                teacher = cur.fetchone()
                if not teacher or (teacher['first_name_th'], teacher['last_name_th']) != ('ประภาพร', 'รัตนธำรง'):
                    raise RuntimeError('Teacher identity does not match; rolled back.')
                cur.execute('SELECT id FROM professors WHERE email=%s', ('admin@example.com',))
                if cur.fetchone():
                    raise RuntimeError('Admin address already exists; inspect before changing it.')
                cur.execute("UPDATE professors SET role='teacher',password_hash=%s,updated_at=now() WHERE id=%s", (get_password_hash(password), teacher['id']))
                cur.execute("""INSERT INTO professors(first_name_th,last_name_th,email,role,password_hash)
                    VALUES (%s,%s,%s,'admin',%s)""", ('ผู้ดูแลระบบ', 'สำหรับนำเสนอ', 'admin@example.com', get_password_hash(password)))
                cur.execute('SELECT email,role,password_hash FROM professors WHERE email IN (%s,%s)', ('rattanat@tu.ac.th','admin@example.com'))
                accounts = cur.fetchall()
                if len(accounts) != 2 or not all(verify_password(password, row['password_hash']) for row in accounts):
                    raise RuntimeError('Password verification failed; rolled back.')
        for row in accounts:
            print(row['email'], row['role'], 'READY')
    finally:
        conn.close()


if __name__ == '__main__':
    main()
