from datetime import datetime, timezone
from app.extensions import db

class DailyReport(db.Model):
    __tablename__ = 'daily_reports'

    id = db.Column(db.Integer, primary_key=True)
    report_date = db.Column(db.Date, nullable=False, index=True)
    unit_id = db.Column(db.Integer, db.ForeignKey('units.id'), nullable=False)

    # Booking fields
    booking_kum_amount = db.Column(db.Integer, default=0, nullable=False)
    booking_kur_amount = db.Column(db.Integer, default=0, nullable=False)
    booking_blended_amount = db.Column(db.Integer, default=0, nullable=False)
    booking_kum_accounts = db.Column(db.Integer, default=0, nullable=False)
    booking_kur_accounts = db.Column(db.Integer, default=0, nullable=False)
    booking_total_accounts = db.Column(db.Integer, default=0, nullable=False)

    # Collection (Penagihan / Upgrade) fields
    collection_kum_amount = db.Column(db.Integer, default=0, nullable=False)
    collection_kur_amount = db.Column(db.Integer, default=0, nullable=False)
    collection_blended_amount = db.Column(db.Integer, default=0, nullable=False)
    collection_kum_accounts = db.Column(db.Integer, default=0, nullable=False)
    collection_kur_accounts = db.Column(db.Integer, default=0, nullable=False)
    collection_total_accounts = db.Column(db.Integer, default=0, nullable=False)

    # Visit Leads fields
    leads_kum = db.Column(db.Integer, default=0, nullable=False)
    leads_kur = db.Column(db.Integer, default=0, nullable=False)
    leads_total = db.Column(db.Integer, default=0, nullable=False)

    # Restru fields (Nullable for v1)
    restru_accounts = db.Column(db.Integer, nullable=True)
    restru_bade = db.Column(db.Integer, nullable=True)
    restru_notes = db.Column(db.Text, nullable=True)

    # Rencana / Plan fields
    plan_booking_kum_amount = db.Column(db.Integer, default=0, nullable=False)
    plan_booking_kur_amount = db.Column(db.Integer, default=0, nullable=False)
    plan_booking_blended_amount = db.Column(db.Integer, default=0, nullable=False)

    plan_collection_kum_amount = db.Column(db.Integer, default=0, nullable=False)
    plan_collection_kur_amount = db.Column(db.Integer, default=0, nullable=False)
    plan_collection_blended_amount = db.Column(db.Integer, default=0, nullable=False)

    plan_restru_accounts = db.Column(db.Integer, nullable=True)
    plan_restru_bade = db.Column(db.Integer, nullable=True)
    plan_restru_notes = db.Column(db.Text, nullable=True)

    # Submission flags
    has_plan_submitted = db.Column(db.Boolean, default=False, nullable=False)
    has_real_submitted = db.Column(db.Boolean, default=False, nullable=False)
    # Publication status to MBCM
    plan_uploaded_to_mbcm = db.Column(db.Boolean, default=False, server_default=db.text('0'), nullable=False)
    real_uploaded_to_mbcm = db.Column(db.Boolean, default=False, server_default=db.text('0'), nullable=False)

    # Validation Status - Rencana (Plan)
    # Status: 'pending' | 'validated' | 'rejected' -- INDEPENDEN dari realisasi
    plan_validation_status = db.Column(db.String(20), default='pending', nullable=False)
    plan_submitted_by = db.Column(db.Integer, db.ForeignKey('users.id', name='fk_dr_plan_submitted_by'), nullable=True)
    plan_submitted_at = db.Column(db.DateTime, nullable=True)
    plan_validated_by = db.Column(db.Integer, db.ForeignKey('users.id', name='fk_dr_plan_validated_by'), nullable=True)
    plan_validated_at = db.Column(db.DateTime, nullable=True)
    plan_validation_note = db.Column(db.Text, nullable=True)

    # Validation Status - Realisasi (Real)
    # Status: 'pending' | 'validated' | 'rejected' -- INDEPENDEN dari rencana
    real_validation_status = db.Column(db.String(20), default='pending', nullable=False)
    real_submitted_by = db.Column(db.Integer, db.ForeignKey('users.id', name='fk_dr_real_submitted_by'), nullable=True)
    real_submitted_at = db.Column(db.DateTime, nullable=True)
    real_validated_by = db.Column(db.Integer, db.ForeignKey('users.id', name='fk_dr_real_validated_by'), nullable=True)
    real_validated_at = db.Column(db.DateTime, nullable=True)
    real_validation_note = db.Column(db.Text, nullable=True)

    # Metadata fields
    raw_report_text = db.Column(db.Text, nullable=False)
    parse_status = db.Column(db.String(30), nullable=False, default='BERHASIL')
    parser_warnings = db.Column(db.Text, nullable=True)
    parser_result_json = db.Column(db.Text, nullable=True)
    confirmed_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    unit = db.relationship('Unit', back_populates='reports')
    revisions = db.relationship('ReportRevision', back_populates='daily_report', lazy='dynamic', cascade='all, delete-orphan')

    # Audit trail: submitter & validator untuk rencana dan realisasi
    plan_submitter = db.relationship('User', foreign_keys=[plan_submitted_by], lazy='select')
    plan_validator_user = db.relationship('User', foreign_keys=[plan_validated_by], lazy='select')
    real_submitter = db.relationship('User', foreign_keys=[real_submitted_by], lazy='select')
    real_validator_user = db.relationship('User', foreign_keys=[real_validated_by], lazy='select')

    __table_args__ = (
        db.UniqueConstraint('report_date', 'unit_id', name='uq_report_date_unit_id'),
    )

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    @property
    def is_plan_locked(self) -> bool:
        """Rencana terkunci jika sudah divalidasi CAO/CA. SGP tidak dapat mengedit."""
        return self.plan_validation_status == 'validated'

    @property
    def is_real_locked(self) -> bool:
        """Realisasi terkunci jika sudah divalidasi CAO/CA. SGP tidak dapat mengedit."""
        return self.real_validation_status == 'validated'

    def to_dict(self):
        return {
            'id': self.id,
            'report_date': self.report_date.isoformat() if self.report_date else None,
            'unit_id': self.unit_id,
            'unit_code': self.unit.code if self.unit else None,
            'unit_name': self.unit.official_name if self.unit else None,
            'booking': {
                'kum_amount': self.booking_kum_amount,
                'kur_amount': self.booking_kur_amount,
                'blended_amount': self.booking_blended_amount,
                'kum_accounts': self.booking_kum_accounts,
                'kur_accounts': self.booking_kur_accounts,
                'total_accounts': self.booking_total_accounts,
            },
            'collection': {
                'kum_amount': self.collection_kum_amount,
                'kur_amount': self.collection_kur_amount,
                'blended_amount': self.collection_blended_amount,
                'kum_accounts': self.collection_kum_accounts,
                'kur_accounts': self.collection_kur_accounts,
                'total_accounts': self.collection_total_accounts,
            },
            'leads': {
                'kum': self.leads_kum,
                'kur': self.leads_kur,
                'total': self.leads_total,
            },
            'restru': {
                'accounts': self.restru_accounts,
                'bade': self.restru_bade,
                'notes': self.restru_notes,
            },
            'plan_booking': {
                'kum_amount': self.plan_booking_kum_amount,
                'kur_amount': self.plan_booking_kur_amount,
                'blended_amount': self.plan_booking_blended_amount,
            },
            'plan_collection': {
                'kum_amount': self.plan_collection_kum_amount,
                'kur_amount': self.plan_collection_kur_amount,
                'blended_amount': self.plan_collection_blended_amount,
            },
            'plan_restru': {
                'accounts': self.plan_restru_accounts,
                'bade': self.plan_restru_bade,
                'notes': self.plan_restru_notes,
            },
            'plan_validation_status': self.plan_validation_status,
            'real_validation_status': self.real_validation_status,
            'parse_status': self.parse_status,
            'raw_report_text': self.raw_report_text
        }

    def __repr__(self):
        return f"<DailyReport Unit:{self.unit_id} Date:{self.report_date}>"
