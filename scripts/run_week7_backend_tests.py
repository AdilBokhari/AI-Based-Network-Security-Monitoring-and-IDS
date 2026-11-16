"""Isolated real PostgreSQL/API/model checks; never clears the demonstration DB."""
import os
from pathlib import Path
import subprocess
import sys
import psycopg
from psycopg import sql
from sqlalchemy.engine import make_url
from dotenv import dotenv_values

ROOT=Path(__file__).resolve().parents[1]
values=dotenv_values(ROOT/'.env')
url=make_url(values['DATABASE_URL'])
name='ids_week7_test'
with psycopg.connect(url.render_as_string(hide_password=False).replace('postgresql+psycopg://','postgresql://'),autocommit=True,connect_timeout=5) as connection:
    if not connection.execute('SELECT 1 FROM pg_database WHERE datname=%s',(name,)).fetchone():
        connection.execute(sql.SQL('CREATE DATABASE {}').format(sql.Identifier(name)))
environment={**os.environ,'DATABASE_URL':url.set(database=name).render_as_string(hide_password=False),'WEEK7_TEST_PASSWORD':values['IDS_ADMIN_PASSWORD']}
subprocess.run([sys.executable,'-m','alembic','-c','backend/alembic.ini','upgrade','head'],cwd=ROOT,env=environment,check=True)
raise SystemExit(subprocess.run([sys.executable,'-X','utf8','-m','pytest','backend/monitoring_tests','-q','--tb=short',
                                '--basetemp=tmp/week7_backend_tests','--junitxml=tmp/week7_backend_tests.xml'],cwd=ROOT,env=environment).returncode)
