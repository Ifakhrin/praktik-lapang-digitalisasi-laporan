from os import path
from flask import Blueprint, render_template, session, send_file, redirect, url_for, flash, jsonify, current_app, request
from app.extensions import db
from app.models.daily_report import DailyReport
from app.models.report_revision import ReportRevision
from app.recap.services import build_recap_data, generate_recap_excel, generate_all_recaps_excel, generate_wa_recap_text

recap_bp = Blueprint('recap', __name__)

@recap_bp.route('/recap/<report_date>', methods=['GET'])
def show_recap(report_date):
    session['selected_date'] = report_date
    raw_text = session.get('raw_text', '')
    preview_items = session.get('preview_items', None)

    recap = build_recap_data(report_date)

    return render_template(
        'index.html',
        raw_text=raw_text,
        preview_items=preview_items,
        selected_date=report_date,
        recap=recap
    )

@recap_bp.route('/recap/<report_date>/wa-text', methods=['GET'])
def export_wa_text(report_date):
    """
    Mengembalikan teks ringkasan laporan harian dalam format WA sebagai JSON.
    """
    wa_text = generate_wa_recap_text(report_date)
    return jsonify({'text': wa_text})

@recap_bp.route('/recap/backup-db', methods=['GET'])
def backup_database():
    """
    Mengunduh backup file database SQLite (app.db) secara langsung.
    """
    db_path = path.join(current_app.instance_path, 'app.db')
    if not path.exists(db_path):
        flash('File database belum dibuat.', 'danger')
        return redirect(url_for('reports.index'))

    return send_file(
        db_path,
        as_attachment=True,
        download_name=f"backup_bogor2_database.db"
    )

@recap_bp.route('/recap/report/<int:report_id>/revisions', methods=['GET'])
def get_report_revisions(report_id):
    """
    Mengembalikan daftar riwayat revisi (audit log) untuk suatu laporan unit.
    """
    report = DailyReport.query.get_or_404(report_id)
    revisions = report.revisions.order_by(ReportRevision.changed_at.desc()).all()

    rev_list = []
    for rev in revisions:
        rev_list.append({
            'id': rev.id,
            'changed_at': rev.changed_at.strftime('%Y-%m-%d %H:%M:%S') if rev.changed_at else '',
            'change_note': rev.change_note or 'Pembaruan Laporan',
            'previous_raw_report': rev.previous_raw_report
        })

    return jsonify({
        'unit_name': report.unit.official_name if report.unit else '',
        'report_date': report.report_date.strftime('%Y-%m-%d'),
        'revisions': rev_list
    })

@recap_bp.route('/recap/export-excel-all', methods=['GET'])
def export_excel_all():
    """
    Menghasilkan 1 file Excel (.xlsx) gabungan berisi seluruh riwayat tanggal.
    """
    excel_stream = generate_all_recaps_excel()
    filename = "Rekap_Laporan_Bogor2_Semua_Tanggal.xlsx"

    return send_file(
        excel_stream,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name=filename
    )

@recap_bp.route('/recap/<report_date>/export-excel', methods=['GET'])
def export_excel(report_date):
    excel_stream = generate_recap_excel(report_date)
    filename = f"Rekap_Laporan_Bogor2_{report_date}.xlsx"

    return send_file(
        excel_stream,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name=filename
    )

@recap_bp.route('/recap/<report_date>/delete-all', methods=['POST'])
def delete_all_recap_for_date(report_date):
    """
    Menghapus seluruh data rekapitulasi harian untuk tanggal tertentu di database.
    """
    reports = DailyReport.query.filter_by(report_date=report_date).all()
    count = len(reports)
    if count > 0:
        for r in reports:
            db.session.delete(r)
        db.session.commit()
        flash(f'Berhasil: {count} data laporan rekap tanggal {report_date} telah dihapus dari database.', 'success')
    else:
        flash(f'Peringatan: Tidak ada data laporan rekap untuk tanggal {report_date}.', 'info')

    return redirect(url_for('recap.show_recap', report_date=report_date))

@recap_bp.route('/recap/report/<int:report_id>/delete', methods=['POST'])
def delete_single_unit_report(report_id):
    """
    Menghapus satu laporan unit tertentu dari database.
    """
    report = DailyReport.query.get_or_404(report_id)
    target_date = report.report_date.strftime('%Y-%m-%d')
    unit_name = report.unit.official_name if report.unit else "Unit"

    db.session.delete(report)
    db.session.commit()

    flash(f'Berhasil: Data laporan {unit_name} untuk tanggal {target_date} telah dihapus.', 'success')
    return redirect(url_for('recap.show_recap', report_date=target_date))

@recap_bp.route('/recap/report/<int:report_id>/edit', methods=['POST'])
def edit_single_unit_report(report_id):
    """
    Memperbarui data laporan unit secara manual dari modal rekap dan mencatat revisinya.
    """
    from datetime import datetime, timezone
    report = DailyReport.query.get_or_404(report_id)
    target_date = report.report_date.strftime('%Y-%m-%d')
    unit_name = report.unit.official_name if report.unit else "Unit"

    # Simpan revisi terdahulu (Audit Log)
    revision = ReportRevision(
        daily_report_id=report.id,
        previous_data_json=report.parser_result_json,
        previous_raw_report=report.raw_report_text,
        change_note="Edit manual dari tabel rekap"
    )
    db.session.add(revision)

    # Ambil data input Realisasi
    bk_kum = int(request.form.get('booking_kum_amount', 0) or 0)
    bk_kur = int(request.form.get('booking_kur_amount', 0) or 0)
    col_kum = int(request.form.get('collection_kum_amount', 0) or 0)
    col_kur = int(request.form.get('collection_kur_amount', 0) or 0)
    lds_kum = int(request.form.get('leads_kum', 0) or 0)
    lds_kur = int(request.form.get('leads_kur', 0) or 0)

    res_acc = request.form.get('restru_accounts')
    res_bade = request.form.get('restru_bade')
    res_notes = request.form.get('restru_notes')

    # Ambil data input Rencana (Plan)
    pbk_kum = int(request.form.get('plan_booking_kum_amount', 0) or 0)
    pbk_kur = int(request.form.get('plan_booking_kur_amount', 0) or 0)
    pcol_kum = int(request.form.get('plan_collection_kum_amount', 0) or 0)
    pcol_kur = int(request.form.get('plan_collection_kur_amount', 0) or 0)

    pres_acc = request.form.get('plan_restru_accounts')
    pres_bade = request.form.get('plan_restru_bade')
    pres_notes = request.form.get('plan_restru_notes')

    report.booking_kum_amount = bk_kum
    report.booking_kur_amount = bk_kur
    report.booking_blended_amount = bk_kum + bk_kur

    report.collection_kum_amount = col_kum
    report.collection_kur_amount = col_kur
    report.collection_blended_amount = col_kum + col_kur

    report.leads_kum = lds_kum
    report.leads_kur = lds_kur
    report.leads_total = lds_kum + lds_kur

    report.restru_accounts = int(res_acc) if res_acc is not None and str(res_acc).strip() != '' else None
    report.restru_bade = int(res_bade) if res_bade is not None and str(res_bade).strip() != '' else None
    report.restru_notes = str(res_notes).strip() if res_notes and str(res_notes).strip() != '' else None

    # Update Rencana
    report.plan_booking_kum_amount = pbk_kum
    report.plan_booking_kur_amount = pbk_kur
    report.plan_booking_blended_amount = pbk_kum + pbk_kur

    report.plan_collection_kum_amount = pcol_kum
    report.plan_collection_kur_amount = pcol_kur
    report.plan_collection_blended_amount = pcol_kum + pcol_kur

    report.plan_restru_accounts = int(pres_acc) if pres_acc is not None and str(pres_acc).strip() != '' else None
    report.plan_restru_bade = int(pres_bade) if pres_bade is not None and str(pres_bade).strip() != '' else None
    report.plan_restru_notes = str(pres_notes).strip() if pres_notes and str(pres_notes).strip() != '' else None

    report.updated_at = datetime.now(timezone.utc)

    db.session.commit()

    flash(f'Berhasil: Data laporan {unit_name} untuk tanggal {target_date} telah diperbarui.', 'success')
    return redirect(url_for('recap.show_recap', report_date=target_date))

