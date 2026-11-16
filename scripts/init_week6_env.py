"""Create ignored local credentials once; never print or overwrite an existing .env."""
from pathlib import Path
import secrets

root = Path(__file__).resolve().parents[1]
path = root/'.env'
if path.exists():
    raise SystemExit('Existing .env preserved. Review it against .env.example before continuing.')
password = secrets.token_hex(24)
path.write_text(f'''# Generated local development credentials. Do not commit this file.
POSTGRES_DB=ids_lab
POSTGRES_USER=ids_app
POSTGRES_PASSWORD={password}
DATABASE_URL=postgresql+psycopg://ids_app:{password}@127.0.0.1:15436/ids_lab
JWT_SECRET={secrets.token_hex(32)}
IDS_ADMIN_USERNAME=admin
IDS_ADMIN_PASSWORD={secrets.token_urlsafe(24)}
DEFAULT_DATASET=cicids2017
''', encoding='utf-8', newline='\n')
print('Created ignored .env with generated local credentials. Read it locally for the initial administrator password.')
