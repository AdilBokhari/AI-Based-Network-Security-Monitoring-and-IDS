"""Run API/DB/model tests against a separate, explicitly named PostgreSQL test DB."""
import os
from pathlib import Path
import subprocess
import sys
import psycopg
from psycopg import sql
from sqlalchemy.engine import make_url
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
values = dotenv_values(ROOT/'.env')
url = make_url(values['DATABASE_URL'])
test_name = 'ids_week6_test'
with psycopg.connect(url.render_as_string(hide_password=False).replace('postgresql+psycopg://', 'postgresql://'), autocommit=True) as connection:
    if not connection.execute('SELECT 1 FROM pg_database WHERE datname=%s', (test_name,)).fetchone():
        connection.execute(sql.SQL('CREATE DATABASE {}').format(sql.Identifier(test_name)))
test_url = url.set(database=test_name).render_as_string(hide_password=False)
environment = {**os.environ, 'DATABASE_URL': test_url, 'WEEK6_TEST_PASSWORD': values['IDS_ADMIN_PASSWORD']}
subprocess.run([sys.executable, '-m', 'alembic', '-c', 'backend/alembic.ini', 'upgrade', 'head'], cwd=ROOT, env=environment, check=True)
raise SystemExit(subprocess.run([sys.executable, '-X', 'utf8', '-m', 'pytest', 'backend/tests', '-q',
                                 '--basetemp=tmp/week6_backend_tests', '--junitxml=tmp/week6_backend_tests.xml'], cwd=ROOT, env=environment).returncode)
