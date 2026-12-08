from time import sleep

from sqlalchemy.exc import OperationalError

from app import create_app


def boot():
    for attempt in range(10):
        try:
            return create_app()
        except OperationalError as error:
            code = error.orig.args[0] if error.orig.args else None
            if code not in {2003, 2006, 2013} or attempt == 9:
                raise
            sleep(2)


app = boot()
