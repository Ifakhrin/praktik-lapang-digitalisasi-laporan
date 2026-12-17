from datetime import datetime, timezone
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from app.extensions import db

VALID_ROLES = {'SGP', 'CAO', 'MBCM'}

class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(100), nullable=True)
    role = db.Column(db.String(20), nullable=False)  # 'SGP', 'CAO', 'MBCM'
    unit_id = db.Column(db.Integer, db.ForeignKey('units.id'), nullable=True)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    unit = db.relationship('Unit', back_populates='users')

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        if self.role == 'SGP' and not self.unit_id:
            raise ValueError("Role SGP wajib terkait dengan satu Unit.")

    def set_password(self, password: str):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        if not self.password_hash:
            return False
        return check_password_hash(self.password_hash, password)

    @property
    def is_sgp(self) -> bool:
        return self.role == 'SGP'

    @property
    def is_cao(self) -> bool:
        return self.role == 'CAO'

    @property
    def is_mbcm(self) -> bool:
        return self.role == 'MBCM'

    def can_access_unit(self, unit_id: int) -> bool:
        """
        SGP hanya dapat mengakses unit sendiri.
        CAO dan MBCM dapat melihat seluruh unit.
        """
        if not self.is_active:
            return False

        if self.role == 'SGP':
            return self.unit_id is not None and self.unit_id == unit_id

        return self.role in {'CAO', 'MBCM'}

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'full_name': self.full_name,
            'role': self.role,
            'unit_id': self.unit_id,
            'unit_code': self.unit.code if self.unit else None,
            'unit_name': self.unit.official_name if self.unit else None,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

    def __repr__(self):
        return f"<User {self.username} ({self.role})>"
