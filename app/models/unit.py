from datetime import datetime, timezone
from app.extensions import db

class Unit(db.Model):
    __tablename__ = 'units'

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(10), unique=True, nullable=False, index=True)
    official_name = db.Column(db.String(100), nullable=False)
    display_order = db.Column(db.Integer, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    reports = db.relationship('DailyReport', back_populates='unit', lazy='dynamic')
    users = db.relationship('User', back_populates='unit', lazy='dynamic')

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def to_dict(self):
        return {
            'id': self.id,
            'code': self.code,
            'official_name': self.official_name,
            'display_order': self.display_order,
            'is_active': self.is_active
        }

    def __repr__(self):
        return f"<Unit {self.code} - {self.official_name}>"
