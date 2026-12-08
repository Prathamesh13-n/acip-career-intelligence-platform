from sqlalchemy.exc import IntegrityError

from .models import Record, db
from .models.candidate import RECORD_TYPES, SchemaVersion


def upgrade():
    """Bootstrap tables and preserve UUIDs from the first ACIP schema."""
    db.create_all()
    if db.session.get(SchemaVersion, 1) is not None:
        return
    for legacy in Record.query.order_by(Record.created).yield_per(100):
        model = RECORD_TYPES.get(legacy.kind)
        if model is not None and db.session.get(model, legacy.id) is None:
            db.session.add(model(id=legacy.id, user_id=legacy.user_id,
                                 created=legacy.created, data=legacy.data))
    db.session.add(SchemaVersion(version=1))
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        if db.session.get(SchemaVersion, 1) is None:
            raise
