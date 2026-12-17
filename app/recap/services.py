import io
from datetime import datetime
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from app.extensions import db
from app.models.unit import Unit
from app.models.daily_report import DailyReport

def get_available_dates(mbcm_only: bool = False) -> list:
    query = db.session.query(DailyReport.report_date)
    if mbcm_only:
        query = query.filter(
            DailyReport.plan_uploaded_to_mbcm.is_(True) |
            DailyReport.real_uploaded_to_mbcm.is_(True)
        )
    results = query.distinct().order_by(DailyReport.report_date.desc()).all()
    return [r[0].strftime('%Y-%m-%d') for r in results if r[0]]

def build_recap_data(report_date_str: str, unit_id_filter: int | None = None, mbcm_only: bool = False) -> dict:

    """
    Membangun data rekapitulasi untuk tanggal tertentu (Rencana & Realisasi).
    - unit_id_filter: jika diisi (SGP), hanya unit tersebut yang ditampilkan.
      Jika None (CAO/CA/MBCM/admin), seluruh 7 unit ditampilkan.
    """
    try:
        report_date = datetime.strptime(report_date_str, '%Y-%m-%d').date()
    except (ValueError, TypeError):
        return {
            'report_date': report_date_str,
            'cluster_summary': None,
            'plan_cluster_summary': None,
            'unit_rows': [],
            'error': 'Format tanggal tidak valid'
        }

    # Fetch master units sorted by display_order; filter jika SGP
    units_query = Unit.query.order_by(Unit.display_order.asc())
    if unit_id_filter is not None:
        units_query = units_query.filter(Unit.id == unit_id_filter)
    master_units = units_query.all()

    # Fetch daily reports for this date (filtered by unit jika SGP)
    reports_query = DailyReport.query.filter_by(report_date=report_date)
    if unit_id_filter is not None:
        reports_query = reports_query.filter(DailyReport.unit_id == unit_id_filter)
    reports = reports_query.all()
    reports_map = {r.unit_id: r for r in reports}

    unit_rows = []

    # Cluster totals accumulator (Realisasi)
    cluster_totals = {
        'booking_kum': 0,
        'booking_kur': 0,
        'booking_blended': 0,
        'collection_kum': 0,
        'collection_kur': 0,
        'collection_blended': 0,
        'leads_kum': 0,
        'leads_kur': 0,
        'leads_total': 0,
        'restru_accounts': 0,
        'restru_bade': 0,
        'submitted_count': 0
    }

    # Plan Cluster totals accumulator (Rencana)
    plan_cluster_totals = {
        'booking_kum': 0,
        'booking_kur': 0,
        'booking_blended': 0,
        'collection_kum': 0,
        'collection_kur': 0,
        'collection_blended': 0,
        'restru_accounts': 0,
        'restru_bade': 0,
    }

    for unit in master_units:
        report = reports_map.get(unit.id)
        if mbcm_only and report and not (report.plan_uploaded_to_mbcm or report.real_uploaded_to_mbcm):
            report = None
        if report:
            has_plan_report = getattr(report, 'has_plan_submitted', False) or bool(
                report.plan_booking_blended_amount > 0 or
                report.plan_collection_blended_amount > 0 or
                report.plan_restru_accounts is not None or
                report.plan_restru_bade is not None or
                report.plan_restru_notes
            )
            has_real_report = getattr(report, 'has_real_submitted', False) or bool(
                report.booking_blended_amount > 0 or
                report.collection_blended_amount > 0 or
                report.leads_total > 0 or
                report.restru_accounts is not None or
                report.restru_bade is not None or
                report.restru_notes
            )

            if mbcm_only:
                has_plan_report = has_plan_report and report.plan_uploaded_to_mbcm
                has_real_report = has_real_report and report.real_uploaded_to_mbcm

            if has_real_report:
                cluster_totals['submitted_count'] += 1
                cluster_totals['booking_kum'] += report.booking_kum_amount
                cluster_totals['booking_kur'] += report.booking_kur_amount
                cluster_totals['booking_blended'] += report.booking_blended_amount
                cluster_totals['collection_kum'] += report.collection_kum_amount
                cluster_totals['collection_kur'] += report.collection_kur_amount
                cluster_totals['collection_blended'] += report.collection_blended_amount
                cluster_totals['leads_kum'] += report.leads_kum
                cluster_totals['leads_kur'] += report.leads_kur
                cluster_totals['leads_total'] += report.leads_total

                if report.restru_accounts:
                    cluster_totals['restru_accounts'] += report.restru_accounts
                if report.restru_bade:
                    cluster_totals['restru_bade'] += report.restru_bade

            if has_plan_report:
                plan_cluster_totals['booking_kum'] += report.plan_booking_kum_amount
                plan_cluster_totals['booking_kur'] += report.plan_booking_kur_amount
                plan_cluster_totals['booking_blended'] += report.plan_booking_blended_amount
                plan_cluster_totals['collection_kum'] += report.plan_collection_kum_amount
                plan_cluster_totals['collection_kur'] += report.plan_collection_kur_amount
                plan_cluster_totals['collection_blended'] += report.plan_collection_blended_amount

                if report.plan_restru_accounts:
                    plan_cluster_totals['restru_accounts'] += report.plan_restru_accounts
                if report.plan_restru_bade:
                    plan_cluster_totals['restru_bade'] += report.plan_restru_bade

            row = {
                'unit_id': unit.id,
                'code': unit.code,
                'official_name': unit.official_name,
                'has_report': True,
                'has_plan_report': has_plan_report,
                'has_real_report': has_real_report,
                # Realisasi
                'booking_kum': report.booking_kum_amount if has_real_report else None,
                'booking_kur': report.booking_kur_amount if has_real_report else None,
                'booking_blended': report.booking_blended_amount if has_real_report else None,
                'collection_kum': report.collection_kum_amount if has_real_report else None,
                'collection_kur': report.collection_kur_amount if has_real_report else None,
                'collection_blended': report.collection_blended_amount if has_real_report else None,
                'leads_kum': report.leads_kum if has_real_report else None,
                'leads_kur': report.leads_kur if has_real_report else None,
                'leads_total': report.leads_total if has_real_report else None,
                'restru_accounts': report.restru_accounts if has_real_report else None,
                'restru_bade': report.restru_bade if has_real_report else None,
                'restru_notes': report.restru_notes if has_real_report else None,
                # Rencana
                'plan_booking_kum': report.plan_booking_kum_amount if has_plan_report else None,
                'plan_booking_kur': report.plan_booking_kur_amount if has_plan_report else None,
                'plan_booking_blended': report.plan_booking_blended_amount if has_plan_report else None,
                'plan_collection_kum': report.plan_collection_kum_amount if has_plan_report else None,
                'plan_collection_kur': report.plan_collection_kur_amount if has_plan_report else None,
                'plan_collection_blended': report.plan_collection_blended_amount if has_plan_report else None,
                'plan_restru_accounts': report.plan_restru_accounts if has_plan_report else None,
                'plan_restru_bade': report.plan_restru_bade if has_plan_report else None,
                'plan_restru_notes': report.plan_restru_notes if has_plan_report else None,
                'parse_status': report.parse_status,
                'report_id': report.id
            }
        else:
            row = {
                'unit_id': unit.id,
                'code': unit.code,
                'official_name': unit.official_name,
                'has_report': False,
                'has_plan_report': False,
                'has_real_report': False,
                # Realisasi
                'booking_kum': None,
                'booking_kur': None,
                'booking_blended': None,
                'collection_kum': None,
                'collection_kur': None,
                'collection_blended': None,
                'leads_kum': None,
                'leads_kur': None,
                'leads_total': None,
                'restru_accounts': None,
                'restru_bade': None,
                'restru_notes': None,
                # Rencana
                'plan_booking_kum': None,
                'plan_booking_kur': None,
                'plan_booking_blended': None,
                'plan_collection_kum': None,
                'plan_collection_kur': None,
                'plan_collection_blended': None,
                'plan_restru_accounts': None,
                'plan_restru_bade': None,
                'plan_restru_notes': None,
                'parse_status': 'BELUM_ADA_LAPORAN',
                'report_id': None
            }

        unit_rows.append(row)

    return {
        'report_date': report_date_str,
        'cluster_summary': cluster_totals,
        'plan_cluster_summary': plan_cluster_totals,
        'unit_rows': unit_rows,
        'available_dates': get_available_dates(mbcm_only=mbcm_only),
        'is_sgp_view': unit_id_filter is not None
    }


def populate_plan_sheet(ws, report_date_str: str, unit_id_filter: int | None = None):
    """
    Mengisi satu Worksheet openpyxl dengan format tabel RENCANA Booking harian
    persis seperti di foto (11 Kolom: A..K).
    """
    recap = build_recap_data(report_date_str, unit_id_filter=unit_id_filter)

    title_font = Font(name="Arial", size=14, bold=True, color="000000")
    subtitle_font = Font(name="Arial", size=10, italic=True, color="555555")
    header_font = Font(name="Arial", size=10, bold=True, color="FFFFFF")
    bold_font = Font(name="Arial", size=10, bold=True)
    normal_font = Font(name="Arial", size=10)

    header_fill = PatternFill(start_color="212529", end_color="212529", fill_type="solid") # Dark Gray
    summary_fill = PatternFill(start_color="CFE2FF", end_color="CFE2FF", fill_type="solid") # Soft Blue

    center_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
    left_align = Alignment(horizontal="left", vertical="center", wrap_text=True)

    thin_border_side = Side(border_style="thin", color="CCCCCC")
    border_all = Border(left=thin_border_side, right=thin_border_side, top=thin_border_side, bottom=thin_border_side)

    # Row 1: Title
    ws.merge_cells("A1:K1")
    ws["A1"] = f"BOGOR 2 Rencana Booking {report_date_str}"
    ws["A1"].font = title_font
    ws["A1"].alignment = center_align

    # Row 2: Subtitle
    ws.merge_cells("A2:K2")
    ws["A2"] = "(Rp. Juta)"
    ws["A2"].font = subtitle_font
    ws["A2"].alignment = center_align

    # Row 4 & 5: Grouped Headers
    ws.merge_cells("A4:A5")
    ws["A4"] = "CLUSTER"

    ws.merge_cells("B4:B5")
    ws["B4"] = "Unit"

    ws.merge_cells("C4:E4")
    ws["C4"] = "Booking"

    ws.merge_cells("F4:H4")
    ws["F4"] = "Penagihan Kol 2A ke 1"

    ws.merge_cells("I4:K4")
    ws["I4"] = "Restru Kol 2"

    ws["C5"] = "KUM"
    ws["D5"] = "KUR"
    ws["E5"] = "Blended"

    ws["F5"] = "KUM"
    ws["G5"] = "KUR"
    ws["H5"] = "Blended"

    ws["I5"] = "Rekening"
    ws["J5"] = "Bade"
    ws["K5"] = "Keterangan"

    for row in range(4, 6):
        for col in range(1, 12):
            cell = ws.cell(row=row, column=col)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = center_align
            cell.border = border_all

    plan_summary = recap.get('plan_cluster_summary') or {}
    row_6_data = [
        "-",
        "BOGOR 2",
        plan_summary.get('booking_kum', 0),
        plan_summary.get('booking_kur', 0),
        plan_summary.get('booking_blended', 0),
        plan_summary.get('collection_kum', 0),
        plan_summary.get('collection_kur', 0),
        plan_summary.get('collection_blended', 0),
        plan_summary.get('restru_accounts', 0) if plan_summary.get('restru_accounts') else "-",
        plan_summary.get('restru_bade', 0) if plan_summary.get('restru_bade') else "-",
        "-"
    ]

    for col_idx, val in enumerate(row_6_data, start=1):
        cell = ws.cell(row=6, column=col_idx, value=val)
        cell.font = bold_font
        cell.fill = summary_fill
        cell.border = border_all
        cell.alignment = left_align if col_idx == 2 else center_align

    current_row = 7
    for u_row in recap.get('unit_rows', []):
        if u_row['has_plan_report']:
            unit_data = [
                u_row['code'],
                u_row['official_name'],
                u_row['plan_booking_kum'],
                u_row['plan_booking_kur'],
                u_row['plan_booking_blended'],
                u_row['plan_collection_kum'],
                u_row['plan_collection_kur'],
                u_row['plan_collection_blended'],
                u_row['plan_restru_accounts'] if u_row['plan_restru_accounts'] is not None else "-",
                u_row['plan_restru_bade'] if u_row['plan_restru_bade'] is not None else "-",
                u_row['plan_restru_notes'] if u_row['plan_restru_notes'] else "-"
            ]
        else:
            unit_data = [
                u_row['code'],
                u_row['official_name'],
                "-", "-", "-", "-", "-", "-", "-", "-", "-"
            ]

        for col_idx, val in enumerate(unit_data, start=1):
            cell = ws.cell(row=current_row, column=col_idx, value=val)
            cell.font = normal_font
            cell.border = border_all
            cell.alignment = left_align if col_idx in (2, 11) else center_align

        current_row += 1

    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            if cell.row in (1, 2):
                continue
            if cell.value is not None:
                max_len = max(max_len, len(str(cell.value)))
        ws.column_dimensions[col_letter].width = max(max_len + 4, 12)

    ws.column_dimensions['B'].width = 30


def populate_recap_sheet(ws, report_date_str: str, unit_id_filter: int | None = None):
    """
    Mengisi satu Worksheet openpyxl dengan format tabel REALISASI harian
    lengkap (14 Kolom: A..N).
    """
    recap = build_recap_data(report_date_str, unit_id_filter=unit_id_filter)

    title_font = Font(name="Arial", size=14, bold=True, color="000000")
    subtitle_font = Font(name="Arial", size=10, italic=True, color="555555")
    header_font = Font(name="Arial", size=10, bold=True, color="FFFFFF")
    bold_font = Font(name="Arial", size=10, bold=True)
    normal_font = Font(name="Arial", size=10)

    header_fill = PatternFill(start_color="212529", end_color="212529", fill_type="solid") # Dark Gray
    summary_fill = PatternFill(start_color="CFE2FF", end_color="CFE2FF", fill_type="solid") # Soft Blue

    center_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
    left_align = Alignment(horizontal="left", vertical="center", wrap_text=True)

    thin_border_side = Side(border_style="thin", color="CCCCCC")
    border_all = Border(left=thin_border_side, right=thin_border_side, top=thin_border_side, bottom=thin_border_side)

    # Row 1: Title
    ws.merge_cells("A1:N1")
    ws["A1"] = f"BOGOR 2 Realisasi Booking {report_date_str}"
    ws["A1"].font = title_font
    ws["A1"].alignment = center_align

    # Row 2: Subtitle
    ws.merge_cells("A2:N2")
    ws["A2"] = "(Rp. Juta)"
    ws["A2"].font = subtitle_font
    ws["A2"].alignment = center_align

    # Row 4 & 5: Grouped Headers
    ws.merge_cells("A4:A5")
    ws["A4"] = "CLUSTER"

    ws.merge_cells("B4:B5")
    ws["B4"] = "Unit"

    ws.merge_cells("C4:E4")
    ws["C4"] = "Booking"

    ws.merge_cells("F4:H4")
    ws["F4"] = "Penagihan Kol 2A ke 1"

    ws.merge_cells("I4:K4")
    ws["I4"] = "Rencana Kunjungan Leads"

    ws.merge_cells("L4:N4")
    ws["L4"] = "Restru Kol 2"

    ws["C5"] = "KUM"
    ws["D5"] = "KUR"
    ws["E5"] = "Blended"

    ws["F5"] = "KUM"
    ws["G5"] = "KUR"
    ws["H5"] = "Blended"

    ws["I5"] = "KUM"
    ws["J5"] = "KUR"
    ws["K5"] = "Total"

    ws["L5"] = "Rekening"
    ws["M5"] = "Bade"
    ws["N5"] = "Keterangan"

    for row in range(4, 6):
        for col in range(1, 15):
            cell = ws.cell(row=row, column=col)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = center_align
            cell.border = border_all

    summary = recap.get('cluster_summary') or {}
    row_6_data = [
        "-",
        "BOGOR 2",
        summary.get('booking_kum', 0),
        summary.get('booking_kur', 0),
        summary.get('booking_blended', 0),
        summary.get('collection_kum', 0),
        summary.get('collection_kur', 0),
        summary.get('collection_blended', 0),
        summary.get('leads_kum', 0),
        summary.get('leads_kur', 0),
        summary.get('leads_total', 0),
        summary.get('restru_accounts', 0) if summary.get('restru_accounts') else "-",
        summary.get('restru_bade', 0) if summary.get('restru_bade') else "-",
        "-"
    ]

    for col_idx, val in enumerate(row_6_data, start=1):
        cell = ws.cell(row=6, column=col_idx, value=val)
        cell.font = bold_font
        cell.fill = summary_fill
        cell.border = border_all
        cell.alignment = left_align if col_idx == 2 else center_align

    current_row = 7
    for u_row in recap.get('unit_rows', []):
        if u_row['has_real_report']:
            unit_data = [
                u_row['code'],
                u_row['official_name'],
                u_row['booking_kum'],
                u_row['booking_kur'],
                u_row['booking_blended'],
                u_row['collection_kum'],
                u_row['collection_kur'],
                u_row['collection_blended'],
                u_row['leads_kum'],
                u_row['leads_kur'],
                u_row['leads_total'],
                u_row['restru_accounts'] if u_row['restru_accounts'] is not None else "-",
                u_row['restru_bade'] if u_row['restru_bade'] is not None else "-",
                u_row['restru_notes'] if u_row['restru_notes'] else "-"
            ]
        else:
            unit_data = [
                u_row['code'],
                u_row['official_name'],
                "-", "-", "-", "-", "-", "-", "-", "-", "-", "-", "-", "-"
            ]

        for col_idx, val in enumerate(unit_data, start=1):
            cell = ws.cell(row=current_row, column=col_idx, value=val)
            cell.font = normal_font
            cell.border = border_all
            cell.alignment = left_align if col_idx in (2, 14) else center_align

        current_row += 1

    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            if cell.row in (1, 2):
                continue
            if cell.value is not None:
                max_len = max(max_len, len(str(cell.value)))
        ws.column_dimensions[col_letter].width = max(max_len + 4, 12)

    ws.column_dimensions['B'].width = 30


def populate_summary_sheet(ws, dates: list, unit_id_filter: int | None = None):
    """
    Mengisi Worksheet 'Ringkasan Semua Tanggal' dengan format tabel per tanggal.
    - unit_id_filter: jika diisi (SGP), hanya data unit tersebut yang diekspor.
    """
    title_font = Font(name="Arial", size=14, bold=True, color="000000")
    subtitle_font = Font(name="Arial", size=10, italic=True, color="555555")
    header_font = Font(name="Arial", size=10, bold=True, color="FFFFFF")
    date_banner_font = Font(name="Arial", size=11, bold=True, color="0D6EFD")
    bold_font = Font(name="Arial", size=10, bold=True)
    normal_font = Font(name="Arial", size=10)

    header_fill = PatternFill(start_color="212529", end_color="212529", fill_type="solid") # Dark Gray Header
    date_banner_fill = PatternFill(start_color="CFE2FF", end_color="CFE2FF", fill_type="solid") # Soft Blue Banner
    summary_fill = PatternFill(start_color="E7F1FF", end_color="E7F1FF", fill_type="solid") # Light Blue Summary

    center_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
    left_align = Alignment(horizontal="left", vertical="center", wrap_text=True)

    thin_border_side = Side(border_style="thin", color="CCCCCC")
    border_all = Border(left=thin_border_side, right=thin_border_side, top=thin_border_side, bottom=thin_border_side)

    # Row 1: Title
    ws.merge_cells("A1:N1")
    ws["A1"] = "BOGOR 2 Rekapitulasi Seluruh Laporan Harian"
    ws["A1"].font = title_font
    ws["A1"].alignment = center_align

    # Row 2: Subtitle
    ws.merge_cells("A2:N2")
    ws["A2"] = "(Rp. Juta)"
    ws["A2"].font = subtitle_font
    ws["A2"].alignment = center_align

    # Row 4 & 5: Grouped Headers
    ws.merge_cells("A4:A5")
    ws["A4"] = "CLUSTER"

    ws.merge_cells("B4:B5")
    ws["B4"] = "Unit"

    ws.merge_cells("C4:E4")
    ws["C4"] = "Booking"

    ws.merge_cells("F4:H4")
    ws["F4"] = "Penagihan Kol 2A ke 1"

    ws.merge_cells("I4:K4")
    ws["I4"] = "Rencana Kunjungan Leads"

    ws.merge_cells("L4:N4")
    ws["L4"] = "Restru Kol 2"

    ws["C5"] = "KUM"
    ws["D5"] = "KUR"
    ws["E5"] = "Blended"

    ws["F5"] = "KUM"
    ws["G5"] = "KUR"
    ws["H5"] = "Blended"

    ws["I5"] = "KUM"
    ws["J5"] = "KUR"
    ws["K5"] = "Total"

    ws["L5"] = "Rekening"
    ws["M5"] = "Bade"
    ws["N5"] = "Keterangan"

    for row in range(4, 6):
        for col in range(1, 15):
            cell = ws.cell(row=row, column=col)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = center_align
            cell.border = border_all

    current_row = 6
    # Iterasi setiap tanggal dari yang paling lama ke yang paling baru (chronological)
    for d_str in reversed(dates):
        recap = build_recap_data(d_str, unit_id_filter=unit_id_filter)

        # 1. Baris Banner Biru Penanda Tanggal
        ws.merge_cells(start_row=current_row, start_column=1, end_row=current_row, end_column=14)
        banner_cell = ws.cell(row=current_row, column=1, value=f"📅 LAPORAN REKAP TANGGAL: {d_str}")
        banner_cell.font = date_banner_font
        banner_cell.alignment = left_align

        for col in range(1, 15):
            ws.cell(row=current_row, column=col).border = border_all
            ws.cell(row=current_row, column=col).fill = date_banner_fill

        current_row += 1

        # 2. Baris Summary Cluster BOGOR 2 untuk Tanggal Ini
        summary = recap.get('cluster_summary') or {}
        cluster_row_data = [
            "-",
            "BOGOR 2",
            summary.get('booking_kum', 0),
            summary.get('booking_kur', 0),
            summary.get('booking_blended', 0),
            summary.get('collection_kum', 0),
            summary.get('collection_kur', 0),
            summary.get('collection_blended', 0),
            summary.get('leads_kum', 0),
            summary.get('leads_kur', 0),
            summary.get('leads_total', 0),
            summary.get('restru_accounts', 0) if summary.get('restru_accounts') else "-",
            summary.get('restru_bade', 0) if summary.get('restru_bade') else "-",
            "-"
        ]

        for col_idx, val in enumerate(cluster_row_data, start=1):
            cell = ws.cell(row=current_row, column=col_idx, value=val)
            cell.font = bold_font
            cell.fill = summary_fill
            cell.border = border_all
            cell.alignment = left_align if col_idx == 2 else center_align

        current_row += 1

        # 3. Baris Detail 7 Master Unit untuk Tanggal Ini
        for u_row in recap.get('unit_rows', []):
            if u_row['has_report']:
                unit_data = [
                    u_row['code'],
                    u_row['official_name'],
                    u_row['booking_kum'],
                    u_row['booking_kur'],
                    u_row['booking_blended'],
                    u_row['collection_kum'],
                    u_row['collection_kur'],
                    u_row['collection_blended'],
                    u_row['leads_kum'],
                    u_row['leads_kur'],
                    u_row['leads_total'],
                    u_row['restru_accounts'] if u_row['restru_accounts'] is not None else "-",
                    u_row['restru_bade'] if u_row['restru_bade'] is not None else "-",
                    u_row['restru_notes'] if u_row['restru_notes'] else "-"
                ]
            else:
                unit_data = [
                    u_row['code'],
                    u_row['official_name'],
                    "-", "-", "-", "-", "-", "-", "-", "-", "-", "-", "-", "-"
                ]

            for col_idx, val in enumerate(unit_data, start=1):
                cell = ws.cell(row=current_row, column=col_idx, value=val)
                cell.font = normal_font
                cell.border = border_all
                cell.alignment = left_align if col_idx in (2, 14) else center_align

            current_row += 1

        # 4. Beri baris pemisah antar tanggal
        current_row += 1

    # Auto-adjust Column Widths
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            if cell.row in (1, 2):
                continue
            if cell.value is not None:
                max_len = max(max_len, len(str(cell.value)))
        ws.column_dimensions[col_letter].width = max(max_len + 4, 12)

    ws.column_dimensions['B'].width = 30


def generate_recap_excel(report_date_str: str, unit_id_filter: int | None = None) -> io.BytesIO:
    """
    Menghasilkan file Excel (.xlsx) dengan 2 Sheets (Rencana & Realisasi).
    - unit_id_filter: jika diisi (SGP), hanya data unit tersebut yang diekspor.
    """
    wb = Workbook()

    # Sheet 1: Rencana
    ws_plan = wb.active
    ws_plan.title = "Rencana"
    populate_plan_sheet(ws_plan, report_date_str, unit_id_filter=unit_id_filter)

    # Sheet 2: Realisasi
    ws_real = wb.create_sheet(title="Realisasi")
    populate_recap_sheet(ws_real, report_date_str, unit_id_filter=unit_id_filter)

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return output


def generate_all_recaps_excel(unit_id_filter: int | None = None) -> io.BytesIO:
    """
    Menghasilkan file Excel (.xlsx) gabungan berisi:
    1. Tab 'Ringkasan Semua Tanggal' (Master Summary)
    2. Tab Rencana & Realisasi untuk setiap tanggal.
    - unit_id_filter: jika diisi (SGP), hanya data unit tersebut yang diekspor.
    """
    dates = get_available_dates()

    wb = Workbook()
    ws_summary = wb.active
    ws_summary.title = "Ringkasan Semua Tanggal"

    if dates:
        populate_summary_sheet(ws_summary, dates, unit_id_filter=unit_id_filter)
        for date_str in reversed(dates):
            ws_plan = wb.create_sheet(title=f"Rencana {date_str}")
            populate_plan_sheet(ws_plan, date_str, unit_id_filter=unit_id_filter)
            ws_real = wb.create_sheet(title=f"Realisasi {date_str}")
            populate_recap_sheet(ws_real, date_str, unit_id_filter=unit_id_filter)
    else:
        ws_summary.cell(row=1, column=1, value="Belum ada data laporan tersimpan.")

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return output


def generate_wa_recap_text(report_date_str: str, unit_id_filter: int | None = None) -> str:
    """
    Menghasilkan teks ringkasan rekap harian dalam format rapi siap disalin ke WhatsApp.
    - unit_id_filter: jika diisi (SGP), hanya data unit tersebut yang ditampilkan.
    """
    recap = build_recap_data(report_date_str, unit_id_filter=unit_id_filter)
    summary = recap.get('cluster_summary') or {}
    unit_rows = recap.get('unit_rows', [])

    lines = []
    lines.append(f"📊 *REKAP LAPORAN HARIAN BOGOR 2*")
    lines.append(f"📅 *Tanggal:* {report_date_str}")
    lines.append(f"_(Nominal dalam Rp. Juta)_\n")

    lines.append(f"🏆 *TOTAL CLUSTER BOGOR 2*")
    lines.append(f"• *Booking:* KUM {summary.get('booking_kum', 0)} | KUR {summary.get('booking_kur', 0)} | *Blended: {summary.get('booking_blended', 0)}*")
    lines.append(f"• *Penagihan 2A ke 1:* KUM {summary.get('collection_kum', 0)} | KUR {summary.get('collection_kur', 0)} | *Blended: {summary.get('collection_blended', 0)}*")
    lines.append(f"• *Leads Kunjungan:* KUM {summary.get('leads_kum', 0)} | KUR {summary.get('leads_kur', 0)} | *Total: {summary.get('leads_total', 0)}*")
    restru_acc_sum = summary.get('restru_accounts', 0)
    restru_bade_sum = summary.get('restru_bade', 0)
    lines.append(f"• *Restru Kol 2:* {restru_acc_sum if restru_acc_sum else '-'} Rek | {restru_bade_sum if restru_bade_sum else '-'} Jt")
    lines.append("\n" + "="*30 + "\n")
    lines.append("📋 *DETAIL PER UNIT:*")

    for idx, u in enumerate(unit_rows, start=1):
        lines.append(f"\n*{idx}. {u['official_name']}* ({u['code']})")
        if u['has_real_report']:
            lines.append(f"   • Booking: KUM {u['booking_kum']} / KUR {u['booking_kur']} *(Total: {u['booking_blended']})*")
            lines.append(f"   • Penagihan 2A-1: KUM {u['collection_kum']} / KUR {u['collection_kur']} *(Total: {u['collection_blended']})*")
            lines.append(f"   • Leads: KUM {u['leads_kum']} / KUR {u['leads_kur']} *(Total: {u['leads_total']})*")
            res_acc = f"{u['restru_accounts']} Rek" if u['restru_accounts'] is not None else "-"
            res_bade = f"{u['restru_bade']} Jt" if u['restru_bade'] is not None else "-"
            res_notes = f" ({u['restru_notes']})" if u['restru_notes'] else ""
            lines.append(f"   • Restru: {res_acc} / {res_bade}{res_notes}")
        else:
            lines.append("   • _Belum ada laporan_")

    return "\n".join(lines)
