
from datetime import datetime, timezone

from flask import (
    Blueprint,
    render_template,
    session,
    send_file,
    redirect,
    url_for,
    flash,
    jsonify,
    request,
    abort
)
from flask_login import login_required, current_user

from app.extensions import db
from app.models.daily_report import DailyReport
from app.models.report_revision import ReportRevision

from app.recap.services import (
    build_recap_data,
    generate_recap_excel,
    generate_all_recaps_excel,
    generate_wa_recap_text
)
from app.auth.decorators import role_required


recap_bp = Blueprint('recap', __name__)


# ============================================================
# REKAP HARIAN
# ============================================================

@recap_bp.route('/recap/<report_date>', methods=['GET'])
@login_required
@role_required('SGP', 'CAO', 'MBCM')
def show_recap(report_date):
    session['selected_date'] = report_date
    raw_text = session.get('raw_text', '')
    preview_items = session.get('preview_items', None)

    # SGP hanya dapat melihat unit sendiri
    if current_user.role == 'SGP':
        if current_user.unit_id is None:
            abort(403)
        unit_id_filter = current_user.unit_id
    else:
        unit_id_filter = None

    recap = build_recap_data(
        report_date,
        unit_id_filter=unit_id_filter,
        mbcm_only=(current_user.role == 'MBCM')
    )

    return render_template(
        'index.html',
        raw_text=raw_text,
        preview_items=preview_items,
        selected_date=report_date,
        recap=recap
    )


# ============================================================
# SALIN FORMAT WHATSAPP
# ============================================================

@recap_bp.route('/recap/<report_date>/wa-text', methods=['GET'])
@login_required
@role_required('CAO', 'MBCM')
def export_wa_text(report_date):

    wa_text = generate_wa_recap_text(report_date)

    return jsonify({
        'text': wa_text
    })


# ============================================================
# BACKUP DATABASE MELALUI WEB - DINONAKTIFKAN
# ============================================================

@recap_bp.route('/recap/backup-db', methods=['GET'])
@login_required
def backup_database():

    abort(
        403,
        description="Fitur backup database melalui web dinonaktifkan."
    )


# ============================================================
# RIWAYAT REVISI LAPORAN
# ============================================================

@recap_bp.route(
    '/recap/report/<int:report_id>/revisions',
    methods=['GET']
)
@login_required
@role_required('SGP', 'CAO', 'MBCM')
def get_report_revisions(report_id):

    report = DailyReport.query.get_or_404(report_id)

    # SGP hanya boleh membaca riwayat unit sendiri
    if current_user.role == 'SGP':
        if (
            current_user.unit_id is None
            or report.unit_id != current_user.unit_id
        ):
            abort(403)

    revisions = report.revisions.order_by(
        ReportRevision.changed_at.desc()
    ).all()

    rev_list = []

    for rev in revisions:
        rev_list.append({
            'id': rev.id,
            'changed_at': (
                rev.changed_at.strftime('%Y-%m-%d %H:%M:%S')
                if rev.changed_at else ''
            ),
            'change_note': (
                rev.change_note or 'Pembaruan Laporan'
            ),
            'previous_raw_report': rev.previous_raw_report
        })

    return jsonify({
        'unit_name': (
            report.unit.official_name
            if report.unit else ''
        ),
        'report_date': report.report_date.strftime('%Y-%m-%d'),
        'revisions': rev_list
    })


# ============================================================
# EXPORT EXCEL SELURUH TANGGAL
# SGP = UNIT SENDIRI
# CAO DAN MBCM = SELURUH UNIT
# ============================================================

@recap_bp.route('/recap/export-excel-all', methods=['GET'])
@login_required
@role_required('SGP', 'CAO', 'MBCM')
def export_excel_all():

    if current_user.role == 'SGP':
        if current_user.unit_id is None:
            abort(
                403,
                description="Akun SGP belum memiliki unit."
            )

        unit_id_filter = current_user.unit_id

    else:
        unit_id_filter = None

    excel_stream = generate_all_recaps_excel(
        unit_id_filter=unit_id_filter
    )

    if current_user.role == 'SGP':
        filename = "Rekap_Unit_Sendiri_Semua_Tanggal.xlsx"
    else:
        filename = "Rekap_Laporan_Bogor2_Semua_Tanggal.xlsx"

    return send_file(
        excel_stream,
        mimetype=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        ),
        as_attachment=True,
        download_name=filename
    )


# ============================================================
# EXPORT EXCEL PER TANGGAL
# SGP = UNIT SENDIRI
# CAO DAN MBCM = SELURUH UNIT
# ============================================================

@recap_bp.route(
    '/recap/<report_date>/export-excel',
    methods=['GET']
)
@login_required
@role_required('SGP', 'CAO', 'MBCM')
def export_excel(report_date):

    if current_user.role == 'SGP':
        if current_user.unit_id is None:
            abort(
                403,
                description="Akun SGP belum memiliki unit."
            )

        unit_id_filter = current_user.unit_id

    else:
        unit_id_filter = None

    excel_stream = generate_recap_excel(
        report_date,
        unit_id_filter=unit_id_filter
    )

    if current_user.role == 'SGP':
        filename = f"Rekap_Unit_Sendiri_{report_date}.xlsx"
    else:
        filename = f"Rekap_Laporan_Bogor2_{report_date}.xlsx"

    return send_file(
        excel_stream,
        mimetype=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        ),
        as_attachment=True,
        download_name=filename
    )


# ============================================================
# HAPUS MASSAL - DINONAKTIFKAN
# ============================================================

@recap_bp.route(
    '/recap/<report_date>/delete-all',
    methods=['POST']
)
@login_required
def delete_all_recap_for_date(report_date):

    abort(
        403,
        description="Fitur hapus massal laporan dinonaktifkan."
    )


# ============================================================
# HAPUS LAPORAN INDIVIDUAL
# ============================================================

@recap_bp.route(
    '/recap/report/<int:report_id>/delete',
    methods=['POST']
)
@login_required
@role_required('SGP', 'CAO')
def delete_single_unit_report(report_id):

    report = DailyReport.query.get_or_404(report_id)

    # SGP hanya boleh menghapus laporan unit sendiri
    if current_user.role == 'SGP':
        if (
            current_user.unit_id is None
            or report.unit_id != current_user.unit_id
        ):
            abort(
                403,
                description="Anda hanya boleh menghapus laporan unit sendiri."
            )

    # Cegah penghapusan laporan yang sudah divalidasi
    if report.is_plan_locked or report.is_real_locked:
        abort(
            403,
            description="Laporan tervalidasi tidak dapat dihapus."
        )

    target_date = report.report_date.strftime('%Y-%m-%d')

    unit_name = (
        report.unit.official_name
        if report.unit else "Unit"
    )

    # PERHATIAN:
    # Menghapus keseluruhan record Rencana + Realisasi
    db.session.delete(report)
    db.session.commit()

    flash(
        f'Data laporan {unit_name} tanggal '
        f'{target_date} berhasil dihapus.',
        'success'
    )

    return redirect(
        url_for(
            'recap.show_recap',
            report_date=target_date
        )
    )


# ============================================================
# EDIT LAPORAN INDIVIDUAL
# ============================================================

@recap_bp.route(
    '/recap/report/<int:report_id>/edit',
    methods=['POST']
)
@login_required
@role_required('SGP', 'CAO')
def edit_single_unit_report(report_id):

    report = DailyReport.query.get_or_404(report_id)

    # SGP hanya boleh mengedit unit sendiri
    if current_user.role == 'SGP':
        if (
            current_user.unit_id is None
            or report.unit_id != current_user.unit_id
        ):
            abort(
                403,
                description="Anda hanya boleh mengedit laporan unit sendiri."
            )

    # Jangan ubah data tervalidasi melalui form gabungan
    if report.is_plan_locked or report.is_real_locked:
        abort(
            403,
            description="Laporan tervalidasi tidak dapat diedit."
        )

    target_date = report.report_date.strftime('%Y-%m-%d')

    unit_name = (
        report.unit.official_name
        if report.unit else "Unit"
    )

    # ========================================================
    # VALIDASI INPUT ANGKA
    # ========================================================

    try:
        # Realisasi
        bk_kum = int(
            request.form.get('booking_kum_amount', 0) or 0
        )
        bk_kur = int(
            request.form.get('booking_kur_amount', 0) or 0
        )

        col_kum = int(
            request.form.get('collection_kum_amount', 0) or 0
        )
        col_kur = int(
            request.form.get('collection_kur_amount', 0) or 0
        )

        lds_kum = int(
            request.form.get('leads_kum', 0) or 0
        )
        lds_kur = int(
            request.form.get('leads_kur', 0) or 0
        )

        # Rencana
        pbk_kum = int(
            request.form.get('plan_booking_kum_amount', 0) or 0
        )
        pbk_kur = int(
            request.form.get('plan_booking_kur_amount', 0) or 0
        )

        pcol_kum = int(
            request.form.get('plan_collection_kum_amount', 0) or 0
        )
        pcol_kur = int(
            request.form.get('plan_collection_kur_amount', 0) or 0
        )

        # Restru Realisasi
        res_acc = request.form.get('restru_accounts')
        res_bade = request.form.get('restru_bade')
        res_notes = request.form.get('restru_notes')

        # Restru Rencana
        pres_acc = request.form.get('plan_restru_accounts')
        pres_bade = request.form.get('plan_restru_bade')
        pres_notes = request.form.get('plan_restru_notes')

        def optional_int(value):
            if value is None or str(value).strip() == '':
                return None
            return int(value)

        res_acc_value = optional_int(res_acc)
        res_bade_value = optional_int(res_bade)
        pres_acc_value = optional_int(pres_acc)
        pres_bade_value = optional_int(pres_bade)

    except (TypeError, ValueError):
        abort(400, description="Nilai angka laporan tidak valid.")

    numeric_values = [
        bk_kum, bk_kur,
        col_kum, col_kur,
        lds_kum, lds_kur,
        pbk_kum, pbk_kur,
        pcol_kum, pcol_kur,
        res_acc_value, res_bade_value,
        pres_acc_value, pres_bade_value
    ]

    if any(
        value is not None and value < 0
        for value in numeric_values
    ):
        abort(
            400,
            description="Nilai laporan tidak boleh negatif."
        )

    # ========================================================
    # RIWAYAT PERUBAHAN
    # ========================================================

    revision = ReportRevision(
        daily_report_id=report.id,
        previous_data_json=report.parser_result_json,
        previous_raw_report=report.raw_report_text,
        change_note="Edit manual dari tabel rekap"
    )

    db.session.add(revision)

    # ========================================================
    # UPDATE REALISASI
    # ========================================================

    report.booking_kum_amount = bk_kum
    report.booking_kur_amount = bk_kur
    report.booking_blended_amount = bk_kum + bk_kur

    report.collection_kum_amount = col_kum
    report.collection_kur_amount = col_kur
    report.collection_blended_amount = col_kum + col_kur

    report.leads_kum = lds_kum
    report.leads_kur = lds_kur
    report.leads_total = lds_kum + lds_kur

    report.restru_accounts = res_acc_value
    report.restru_bade = res_bade_value

    report.restru_notes = (
        str(res_notes).strip()
        if res_notes and str(res_notes).strip()
        else None
    )

    # ========================================================
    # UPDATE RENCANA
    # ========================================================

    report.plan_booking_kum_amount = pbk_kum
    report.plan_booking_kur_amount = pbk_kur
    report.plan_booking_blended_amount = pbk_kum + pbk_kur

    report.plan_collection_kum_amount = pcol_kum
    report.plan_collection_kur_amount = pcol_kur
    report.plan_collection_blended_amount = pcol_kum + pcol_kur

    report.plan_restru_accounts = pres_acc_value
    report.plan_restru_bade = pres_bade_value

    report.plan_restru_notes = (
        str(pres_notes).strip()
        if pres_notes and str(pres_notes).strip()
        else None
    )

    report.updated_at = datetime.now(timezone.utc)

    db.session.commit()

    flash(
        f'Data laporan {unit_name} tanggal '
        f'{target_date} berhasil diperbarui.',
        'success'
    )

    return redirect(
        url_for(
            'recap.show_recap',
            report_date=target_date
        )
    )

@recap_bp.route('/rekap-bulanan', methods=['GET'])
@login_required
@role_required('MBCM')
def monthly_recap_page():
    from datetime import date
    from app.recap.rekap_bulanan import build_monthly_recap
    today = date.today()
    month_raw = request.args.get('month', str(today.month))
    year_raw = request.args.get('year', str(today.year))
    try:
        month = int(month_raw)
        year = int(year_raw)
        recap = build_monthly_recap(year, month)
    except (ValueError, TypeError):
        abort(400, description='Bulan atau tahun tidak valid.')
    return render_template(
        'rekap_per_bulan.html',
        recap=recap,
        active_page='rekap_bulanan',
        selected_date=None
    )


@recap_bp.route('/recap/report/<int:report_id>/upload-mbcm/<report_type>', methods=['POST'])
@login_required
@role_required('CAO')
def upload_report_to_mbcm(report_id, report_type):
    if report_type not in ('plan', 'real'):
        abort(404)
    report = DailyReport.query.get_or_404(report_id)
    label = 'Rencana' if report_type == 'plan' else 'Realisasi'
    if not getattr(report, f'has_{report_type}_submitted'):
        abort(400, description=f'Laporan {label} belum diinput oleh SGP.')
    status_field = f'{report_type}_uploaded_to_mbcm'
    if getattr(report, status_field):
        flash(f'Laporan {label} sudah pernah di-upload ke MBCM.', 'info')
    else:
        setattr(report, status_field, True)
        db.session.commit()
        flash(f'Laporan {label} berhasil di-upload ke MBCM.', 'success')
    return redirect(url_for('recap.show_recap', report_date=report.report_date.isoformat()))
