from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


def make_database(settings):
    engine = create_engine(settings.database_url.get_secret_value(), pool_pre_ping=True, pool_size=3, max_overflow=2,
                           connect_args={'connect_timeout': 3, 'options': '-c statement_timeout=10000'})
    return engine, sessionmaker(engine, expire_on_commit=False)
