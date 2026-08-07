from datetime import datetime, timezone, timedelta
from app.extensions import db
from app.models.unit import Unit
from app.models.daily_report import DailyReport

INDONESIAN_MONTHS = [
    '', 'Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni',
    'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember'
]

WIB_TZ = timezone(timedelta(hours=7))

def to_wib(dt: datetime | None) -> datetime | None:
    """
    Mengonversi datetime (UTC atau naive) ke zona waktu WIB (UTC+7).
    """
    if not dt:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(WIB_TZ)

def format_indonesian_date(date_obj) -> str:
    """
    Mengubah objek date/datetime menjadi format tanggal Bahasa Indonesia (misal: 06 Agustus 2026).
    """
    if not date_obj:
        return "-"
    day = date_obj.strftime('%d')
    month = INDONESIAN_MONTHS[date_obj.month]
    year = date_obj.strftime('%Y')
    return f"{day} {month} {year}"

def format_rupiah(amount_in_millions: int | float | None) -> str:
    """
    Mengonversi nilai nominal dalam Juta ke format angka Rupiah penuh (misal: 2350 -> Rp 2.350.000.000).
    """
    if not amount_in_millions or amount_in_millions <= 0:
        return "Rp 0"
    
    full_amount = int(amount_in_millions * 1_000_000)
    formatted = f"{full_amount:,}".replace(',', '.')
    return f"Rp {formatted}"

def get_available_dates() -> list:
    """
    Mengembalikan daftar tanggal (YYYY-MM-DD) yang memiliki data laporan tersimpan.
    """
    results = db.session.query(DailyReport.report_date).distinct().order_by(DailyReport.report_date.desc()).all()
    return [r[0].strftime('%Y-%m-%d') for r in results if r[0]]

def get_dashboard_data(report_date_str: str) -> dict:
    """
    Mengumpulkan dan menghitung data statistik dashboard terpisah antara RENCANA dan REALISASI.
    """
    try:
        report_date = datetime.strptime(report_date_str, '%Y-%m-%d').date()
    except (ValueError, TypeError):
        report_date = datetime.today().date()
        report_date_str = report_date.strftime('%Y-%m-%d')

    units = Unit.query.filter_by(is_active=True).order_by(Unit.display_order.asc()).all()
    total_units = len(units)

    reports = DailyReport.query.filter_by(report_date=report_date).all()
    reports_map = {r.unit_id: r for r in reports}

    # Plan Aggregates
    plan_booking = 0
    plan_collection = 0
    plan_restru = 0
    plan_submitted_count = 0

    # Realisasi Aggregates
    real_booking = 0
    real_collection = 0
    real_restru = 0
    real_submitted_count = 0

    last_update_dt = None
    last_update_unit = None

    unit_progress = []

    for unit in units:
        report = reports_map.get(unit.id)
        
        has_plan = False
        has_real = False
        
        plan_submit_time = None
        real_submit_time = None

        u_plan_bk = 0
        u_plan_col = 0
        u_plan_res = 0

        u_real_bk = 0
        u_real_col = 0
        u_real_res = 0

        if report:
            has_plan = bool(report.has_plan_submitted or (
                report.plan_booking_blended_amount > 0 or
                report.plan_collection_blended_amount > 0 or
                report.plan_restru_accounts is not None or
                report.plan_restru_bade is not None or
                report.plan_restru_notes
            ))

            has_real = bool(report.has_real_submitted or (
                report.booking_blended_amount > 0 or
                report.collection_blended_amount > 0 or
                report.leads_total > 0 or
                report.restru_accounts is not None or
                report.restru_bade is not None or
                report.restru_notes
            ))

            dt_wib = to_wib(report.confirmed_at or report.updated_at or report.created_at)

            if has_plan:
                u_plan_bk = report.plan_booking_blended_amount or 0
                u_plan_col = report.plan_collection_blended_amount or 0
                u_plan_res = report.plan_restru_bade or 0

                plan_booking += u_plan_bk
                plan_collection += u_plan_col
                plan_restru += u_plan_res
                plan_submitted_count += 1
                plan_submit_time = dt_wib.strftime('%H:%M') if dt_wib else None

            if has_real:
                u_real_bk = report.booking_blended_amount or 0
                u_real_col = report.collection_blended_amount or 0
                u_real_res = report.restru_bade or 0

                real_booking += u_real_bk
                real_collection += u_real_col
                real_restru += u_real_res
                real_submitted_count += 1
                real_submit_time = dt_wib.strftime('%H:%M') if dt_wib else None

            if (has_plan or has_real) and dt_wib:
                if last_update_dt is None or dt_wib > last_update_dt:
                    last_update_dt = dt_wib
                    last_update_unit = unit.official_name

        unit_progress.append({
            'unit_id': unit.id,
            'code': unit.code,
            'official_name': unit.official_name,
            
            # Status Rencana
            'has_plan': has_plan,
            'plan_submit_time': plan_submit_time,
            'plan_booking_raw': u_plan_bk,
            'plan_booking_formatted': format_rupiah(u_plan_bk),
            'plan_collection_raw': u_plan_col,
            'plan_collection_formatted': format_rupiah(u_plan_col),
            'plan_restru_raw': u_plan_res,
            'plan_restru_formatted': format_rupiah(u_plan_res),

            # Status Realisasi
            'has_real': has_real,
            'real_submit_time': real_submit_time,
            'real_booking_raw': u_real_bk,
            'real_booking_formatted': format_rupiah(u_real_bk),
            'real_collection_raw': u_real_col,
            'real_collection_formatted': format_rupiah(u_real_col),
            'real_restru_raw': u_real_res,
            'real_restru_formatted': format_rupiah(u_real_res),
        })

    plan_unsubmitted_count = max(0, total_units - plan_submitted_count)
    plan_progress_percentage = round((plan_submitted_count / total_units * 100), 1) if total_units > 0 else 0.0

    real_unsubmitted_count = max(0, total_units - real_submitted_count)
    real_progress_percentage = round((real_submitted_count / total_units * 100), 1) if total_units > 0 else 0.0

    last_update_info = None
    if last_update_dt and last_update_unit:
        last_update_info = {
            'unit_name': last_update_unit,
            'date_str': format_indonesian_date(last_update_dt),
            'time_str': last_update_dt.strftime('%H:%M WIB')
        }

    return {
        'selected_date': report_date_str,
        'formatted_report_date': format_indonesian_date(report_date),
        'total_units': total_units,

        # Rencana Summary
        'plan_booking_raw': plan_booking,
        'plan_booking_formatted': format_rupiah(plan_booking),
        'plan_collection_raw': plan_collection,
        'plan_collection_formatted': format_rupiah(plan_collection),
        'plan_restru_raw': plan_restru,
        'plan_restru_formatted': format_rupiah(plan_restru),
        'plan_submitted_count': plan_submitted_count,
        'plan_unsubmitted_count': plan_unsubmitted_count,
        'plan_progress_percentage': plan_progress_percentage,

        # Realisasi Summary
        'real_booking_raw': real_booking,
        'real_booking_formatted': format_rupiah(real_booking),
        'real_collection_raw': real_collection,
        'real_collection_formatted': format_rupiah(real_collection),
        'real_restru_raw': real_restru,
        'real_restru_formatted': format_rupiah(real_restru),
        'real_submitted_count': real_submitted_count,
        'real_unsubmitted_count': real_unsubmitted_count,
        'real_progress_percentage': real_progress_percentage,

        'last_update': last_update_info,
        'unit_progress': unit_progress,
        'available_dates': get_available_dates()
    }
