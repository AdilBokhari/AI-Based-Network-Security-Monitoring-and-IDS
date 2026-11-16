"""Explicit administrator setup. Password is read from stdin/environment, never argv."""
import argparse
from getpass import getpass
import os
import re
import sys
from sqlalchemy import select
from .core.config import get_settings
from .core.security import hash_password
from .db.models import User
from .db.session import make_database


def bootstrap(username, password, factory, if_absent=False):
    username = username.lower()
    if not re.fullmatch(r'[a-z0-9_.-]{3,64}', username):
        raise ValueError('Username must have 3-64 letters, numbers, dot, underscore or hyphen')
    with factory() as session:
        existing = session.scalar(select(User).where(User.username == username))
        if existing:
            if if_absent:
                return False
            raise ValueError('Account already exists; its password has not been changed')
        session.add(User(username=username, password_hash=hash_password(password)))
        session.commit()
    return True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('command', choices=['create-admin'])
    parser.add_argument('--username', default=os.getenv('IDS_ADMIN_USERNAME'))
    parser.add_argument('--password-stdin', action='store_true')
    args = parser.parse_args()
    if not args.username:
        parser.error('--username is required')
    password = sys.stdin.readline().rstrip('\r\n') if args.password_stdin else getpass('New administrator password: ')
    engine, factory = make_database(get_settings())
    try:
        bootstrap(args.username, password, factory)
        print('Administrator created. No password was logged.')
    finally:
        engine.dispose()


if __name__ == '__main__':
    main()
