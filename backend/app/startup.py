"""One container startup path: DB readiness, migration, optional first account, API."""
import os
from pathlib import Path
import time
from alembic import command
from alembic.config import Config
from sqlalchemy import text
import uvicorn
from .core.config import get_settings
from .db.session import make_database
from .cli import bootstrap


def main():
    settings = get_settings()
    engine, factory = make_database(settings)
    for attempt in range(20):
        try:
            with engine.connect() as connection:
                connection.execute(text('SELECT 1'))
            break
        except Exception:
            if attempt == 19:
                raise RuntimeError('PostgreSQL did not become available; inspect the database service') from None
            time.sleep(2)
    command.upgrade(Config(str(Path(__file__).resolve().parents[1]/'alembic.ini')), 'head')
    username, password = os.getenv('IDS_ADMIN_USERNAME'), os.getenv('IDS_ADMIN_PASSWORD')
    if username and password:
        created = bootstrap(username, password, factory, if_absent=True)
        print('Initial administrator created.' if created else 'Existing administrator preserved.')
    engine.dispose()
    uvicorn.run('backend.app.main:app', host='0.0.0.0', port=8000, workers=1, limit_concurrency=12,
                timeout_keep_alive=5, access_log=False)


if __name__ == '__main__':
    main()
