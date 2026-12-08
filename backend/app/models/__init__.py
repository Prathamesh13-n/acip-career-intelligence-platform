from datetime import datetime, timezone
from uuid import uuid4

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def new_id():
    return str(uuid4())


def timestamp():
    return datetime.now(timezone.utc).isoformat()


class User(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=new_id)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(254), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    goal = db.Column(db.String(100), nullable=False, default="")


class Record(db.Model):
    id = db.Column(db.String(36), primary_key=True, default=new_id)
    user_id = db.Column(db.String(36), db.ForeignKey("user.id"), nullable=False)
    kind = db.Column(db.String(30), nullable=False)
    data = db.Column(db.JSON, nullable=False)
    created = db.Column(db.String(40), nullable=False, default=timestamp)
    __table_args__ = (db.Index("ix_record_owner_kind", "user_id", "kind"),)

    def public(self):
        return {**self.data, "id": self.id, "created": self.created}
