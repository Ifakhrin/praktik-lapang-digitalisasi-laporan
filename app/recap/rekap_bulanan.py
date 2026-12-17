
from datetime import date
from app.models.unit import Unit
from app.models.daily_report import DailyReport
PLAN_FIELDS = {
    'booking_kum': 'plan_booking_kum_amount',
    'booking_kur': 'plan_booking_kur_amount',
    'booking_blended': 'plan_booking_blended_amount',
    'collection_kum': 'plan_collection_kum_amount',
    'collection_kur': 'plan_collection_kur_amount',
    'collection_blended': 'plan_collection_blended_amount',
    'restru_accounts': 'plan_restru_accounts',
    'restru_bade': 'plan_restru_bade'
}
REAL_FIELDS = {
    'booking_kum': 'booking_kum_amount',
    'booking_kur': 'booking_kur_amount',
    'booking_blended': 'booking_blended_amount',
    'collection_kum': 'collection_kum_amount',
    'collection_kur': 'collection_kur_amount',
    'collection_blended': 'collection_blended_amount',
    'leads_kum': 'leads_kum',
    'leads_kur': 'leads_kur',
    'leads_total': 'leads_total',
    'restru_accounts': 'restru_accounts',
    'restru_bade': 'restru_bade'
}
def _has_plan(report):
    return bool(report.has_plan_submitted or any((
        report.plan_booking_kum_amount,
        report.plan_booking_kur_amount,
        report.plan_collection_kum_amount,
        report.plan_collection_kur_amount,
        report.plan_restru_accounts is not None,
        report.plan_restru_bade is not None,
        report.plan_restru_notes
    )))
def _has_real(report):
    return bool(report.has_real_submitted or any((
        report.booking_kum_amount,
        report.booking_kur_amount,
        report.collection_kum_amount,
        report.collection_kur_amount,
        report.leads_kum,
        report.leads_kur,
        report.restru_accounts is not None,
        report.restru_bade is not None,
        report.restru_notes
    )))
def _zero_totals(field_map):
    return {name: 0 for name in field_map}
def build_monthly_recap(year, month):
    year = int(year)
    month = int(month)
    if year < 2000 or year > 2100 or month < 1 or month > 12:
        raise ValueError('Periode bulan atau tahun tidak valid.')
    first_day = date(year, month, 1)
    next_month = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    units = Unit.query.order_by(Unit.display_order.asc()).all()
    rows = []
    for unit in units:
        rows.append({
            'unit_id': unit.id,
            'unit_code': unit.code,
            'unit_name': unit.official_name,
            'plan_days': 0,
            'real_days': 0,
            'plan': _zero_totals(PLAN_FIELDS),
            'real': _zero_totals(REAL_FIELDS)
        })
    rows_by_unit = {row['unit_id']: row for row in rows}
    cluster = {
        'plan_days': 0,
        'real_days': 0,
        'plan': _zero_totals(PLAN_FIELDS),
        'real': _zero_totals(REAL_FIELDS)
    }
    reports = DailyReport.query.filter(
        DailyReport.report_date >= first_day,
        DailyReport.report_date < next_month
    ).all()
    for report in reports:
        row = rows_by_unit.get(report.unit_id)
        if row is None:
            continue
        if _has_plan(report):
            row['plan_days'] += 1
            cluster['plan_days'] += 1
            for key, column in PLAN_FIELDS.items():
                value = int(getattr(report, column) or 0)
                row['plan'][key] += value
                cluster['plan'][key] += value
        if _has_real(report):
            row['real_days'] += 1
            cluster['real_days'] += 1
            for key, column in REAL_FIELDS.items():
                value = int(getattr(report, column) or 0)
                row['real'][key] += value
                cluster['real'][key] += value
    return {
        'year': year,
        'month': month,
        'unit_rows': rows,
        'cluster': cluster
    }