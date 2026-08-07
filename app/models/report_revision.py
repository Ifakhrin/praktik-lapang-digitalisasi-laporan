from datetime import datetime, timezone
from app.extensions import db

class ReportRevision(db.Model):
    __tablename__ = 'report_revisions'

    id = db.Column(db.Integer, primary_key=True)
    daily_report_id = db.Column(db.Integer, db.ForeignKey('daily_reports.id'), nullable=False)
    previous_data_json = db.Column(db.Text, nullable=True)
    previous_raw_report = db.Column(db.Text, nullable=True)
    changed_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    change_note = db.Column(db.Text, nullable=True)

    daily_report = db.relationship('DailyReport', back_populates='revisions')

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def __repr__(self):
        return f"<ReportRevision ReportID:{self.daily_report_id} At:{self.changed_at}>"
