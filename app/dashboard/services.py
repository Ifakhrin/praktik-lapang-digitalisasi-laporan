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

def get_achievement_status(target: int | float, real: int | float, has_reported: bool = True) -> tuple[str, str, float | None]:
    """
    Menentukan persentase pencapaian, status teks, dan class badge Bootstrap.
    Mencegah division by zero jika target == 0.
    """
    if not has_reported:
        return "Belum Melapor", "secondary", None

    if target <= 0:
        if real > 0:
            return "Target belum tersedia", "info", None
        return "Target belum tersedia", "secondary", None

    pct = round((real / target) * 100, 1)

    if pct >= 100.0:
        return "Tercapai", "success", pct
    elif pct >= 80.0:
        return "Mendekati Target", "warning", pct
    else:
        return "Di Bawah Target", "danger", pct

def get_target_vs_realisation_data(
    period: str = 'today',
    report_date_str: str | None = None,
    start_date_str: str | None = None,
    end_date_str: str | None = None,
    selected_unit_id: int | str | None = None
) -> dict:
    """
    Menghitung data pembanding Target vs Realisasi untuk indikator Booking, Collection, dan Restru.
    Mendukung filter periode (today, this_week, this_month, custom) dan filter unit.
    """
    try:
        ref_date = datetime.strptime(report_date_str, '%Y-%m-%d').date() if report_date_str else datetime.today().date()
    except (ValueError, TypeError):
        ref_date = datetime.today().date()

    if period == 'this_week':
        start_date = ref_date - timedelta(days=ref_date.weekday())
        end_date = start_date + timedelta(days=6)
        period_label = f"Minggu Ini ({start_date.strftime('%d')} - {format_indonesian_date(end_date)})"
    elif period == 'this_month':
        start_date = ref_date.replace(day=1)
        next_month = (start_date + timedelta(days=32)).replace(day=1)
        end_date = next_month - timedelta(days=1)
        period_label = f"Bulan Ini ({INDONESIAN_MONTHS[start_date.month]} {start_date.year})"
    elif period == 'custom':
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date() if start_date_str else ref_date
        except (ValueError, TypeError):
            start_date = ref_date

        try:
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date() if end_date_str else ref_date
        except (ValueError, TypeError):
            end_date = ref_date

        if start_date > end_date:
            start_date, end_date = end_date, start_date

        period_label = f"Periode Kustom ({format_indonesian_date(start_date)} - {format_indonesian_date(end_date)})"
    else:
        period = 'today'
        start_date = ref_date
        end_date = ref_date
        period_label = f"Hari Ini ({format_indonesian_date(ref_date)})"

    units_query = Unit.query.filter_by(is_active=True).order_by(Unit.display_order.asc())
    all_units = units_query.all()

    active_unit_id = None
    if selected_unit_id and str(selected_unit_id).isdigit():
        active_unit_id = int(selected_unit_id)
        filtered_units = [u for u in all_units if u.id == active_unit_id]
    else:
        filtered_units = all_units

    reports_query = DailyReport.query.filter(
        DailyReport.report_date >= start_date,
        DailyReport.report_date <= end_date
    )
    if active_unit_id:
        reports_query = reports_query.filter(DailyReport.unit_id == active_unit_id)

    reports = reports_query.all()

    # Aggregate indicators
    total_target_booking = 0
    total_real_booking = 0
    total_target_collection = 0
    total_real_collection = 0
    total_target_restru = 0
    total_real_restru = 0
    has_any_real_report = False

    for r in reports:
        if r.has_plan_submitted:
            total_target_booking += (r.plan_booking_blended_amount or 0)
            total_target_collection += (r.plan_collection_blended_amount or 0)
            total_target_restru += (r.plan_restru_bade or 0)

        if r.has_real_submitted:
            has_any_real_report = True
            total_real_booking += (r.booking_blended_amount or 0)
            total_real_collection += (r.collection_blended_amount or 0)
            total_real_restru += (r.restru_bade or 0)

    booking_status, booking_badge, booking_pct = get_achievement_status(
        total_target_booking, total_real_booking, has_reported=has_any_real_report
    )
    collection_status, collection_badge, collection_pct = get_achievement_status(
        total_target_collection, total_real_collection, has_reported=has_any_real_report
    )
    restru_status, restru_badge, restru_pct = get_achievement_status(
        total_target_restru, total_real_restru, has_reported=has_any_real_report
    )

    # Per-unit comparison table
    unit_table = []
    for unit in filtered_units:
        unit_reports = [r for r in reports if r.unit_id == unit.id]

        u_target_bk = sum((r.plan_booking_blended_amount or 0) for r in unit_reports if r.has_plan_submitted)
        u_real_bk = sum((r.booking_blended_amount or 0) for r in unit_reports if r.has_real_submitted)

        u_target_col = sum((r.plan_collection_blended_amount or 0) for r in unit_reports if r.has_plan_submitted)
        u_real_col = sum((r.collection_blended_amount or 0) for r in unit_reports if r.has_real_submitted)

        u_target_res = sum((r.plan_restru_bade or 0) for r in unit_reports if r.has_plan_submitted)
        u_real_res = sum((r.restru_bade or 0) for r in unit_reports if r.has_real_submitted)

        u_has_plan = any(r.has_plan_submitted for r in unit_reports)
        u_has_real = any(r.has_real_submitted for r in unit_reports)

        u_bk_status, u_bk_badge, u_bk_pct = get_achievement_status(
            u_target_bk, u_real_bk, has_reported=u_has_real
        )
        u_col_status, u_col_badge, u_col_pct = get_achievement_status(
            u_target_col, u_real_col, has_reported=u_has_real
        )
        u_res_status, u_res_badge, u_res_pct = get_achievement_status(
            u_target_res, u_real_res, has_reported=u_has_real
        )

        unit_table.append({
            'unit_id': unit.id,
            'code': unit.code,
            'official_name': unit.official_name,
            'has_plan': u_has_plan,
            'has_real': u_has_real,

            'target_booking_raw': u_target_bk,
            'target_booking_fmt': format_rupiah(u_target_bk),
            'real_booking_raw': u_real_bk,
            'real_booking_fmt': format_rupiah(u_real_bk),
            'booking_pct': u_bk_pct,
            'booking_status': u_bk_status,
            'booking_badge': u_bk_badge,

            'target_col_raw': u_target_col,
            'target_col_fmt': format_rupiah(u_target_col),
            'real_col_raw': u_real_col,
            'real_col_fmt': format_rupiah(u_real_col),
            'col_pct': u_col_pct,
            'col_status': u_col_status,
            'col_badge': u_col_badge,

            'target_res_raw': u_target_res,
            'target_res_fmt': format_rupiah(u_target_res),
            'real_res_raw': u_real_res,
            'real_res_fmt': format_rupiah(u_real_res),
            'res_pct': u_res_pct,
            'res_status': u_res_status,
            'res_badge': u_res_badge,
        })

    return {
        'period': period,
        'period_label': period_label,
        'start_date_str': start_date.strftime('%Y-%m-%d'),
        'end_date_str': end_date.strftime('%Y-%m-%d'),
        'selected_unit_id': active_unit_id,
        'all_units': [u.to_dict() for u in all_units],

        'booking': {
            'target_raw': total_target_booking,
            'target_fmt': format_rupiah(total_target_booking),
            'real_raw': total_real_booking,
            'real_fmt': format_rupiah(total_real_booking),
            'pct': booking_pct,
            'progress_bar_pct': min(100.0, booking_pct) if booking_pct is not None else 0.0,
            'status': booking_status,
            'badge': booking_badge
        },
        'collection': {
            'target_raw': total_target_collection,
            'target_fmt': format_rupiah(total_target_collection),
            'real_raw': total_real_collection,
            'real_fmt': format_rupiah(total_real_collection),
            'pct': collection_pct,
            'progress_bar_pct': min(100.0, collection_pct) if collection_pct is not None else 0.0,
            'status': collection_status,
            'badge': collection_badge
        },
        'restru': {
            'target_raw': total_target_restru,
            'target_fmt': format_rupiah(total_target_restru),
            'real_raw': total_real_restru,
            'real_fmt': format_rupiah(total_real_restru),
            'pct': restru_pct,
            'progress_bar_pct': min(100.0, restru_pct) if restru_pct is not None else 0.0,
            'status': restru_status,
            'badge': restru_badge
        },
        'unit_table': unit_table
    }

