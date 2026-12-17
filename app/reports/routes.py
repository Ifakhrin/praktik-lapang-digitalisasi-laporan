from flask import Blueprint, render_template, request, redirect, url_for, session, flash, abort
from datetime import date, datetime
from flask_login import login_required, current_user
from app.parser.report_splitter import split_reports
from app.parser.validator import parse_single_report_block
from app.reports.services import save_confirmed_report
from app.recap.services import build_recap_data
from app.auth.decorators import role_required

reports_bp = Blueprint('reports', __name__)

@reports_bp.route('/recap', methods=['GET'])
@login_required
@role_required('SGP', 'CAO', 'MBCM')
def index():
    raw_plan_text = session.get('raw_plan_text', '')
    raw_text = session.get('raw_text', '')
    preview_items = session.get('preview_items', None)
    selected_date = session.get('selected_date', date.today().strftime('%Y-%m-%d'))

    # Batasi data rekap berdasarkan role
    if current_user.role == 'SGP':
        if current_user.unit_id is None:
            abort(403)
        unit_id_filter = current_user.unit_id
    else:
        unit_id_filter = None

    recap = build_recap_data(
        selected_date,
        unit_id_filter=unit_id_filter,
        mbcm_only=(current_user.role == 'MBCM')
    )

    return render_template(
        'index.html',
        raw_plan_text=raw_plan_text,
        raw_text=raw_text,
        preview_items=preview_items,
        selected_date=selected_date,
        recap=recap,
        active_page='index',
        current_user=current_user
    )

@reports_bp.route('/rencana', methods=['GET'])
@login_required
@role_required('SGP', 'CAO')
def plan_page():
    raw_plan_text = session.get('raw_plan_text', '')
    preview_items = session.get('preview_items', None)
    selected_date = session.get('selected_date', date.today().strftime('%Y-%m-%d'))

    # Batasi data rekap berdasarkan role
    if current_user.role == 'SGP':
        if current_user.unit_id is None:
            abort(403)
        unit_id_filter = current_user.unit_id
    else:
        unit_id_filter = None

    recap = build_recap_data(
        selected_date,
        unit_id_filter=unit_id_filter
    )

    return render_template(
        'rencana.html',
        raw_plan_text=raw_plan_text,
        preview_items=preview_items,
        selected_date=selected_date,
        recap=recap,
        active_page='rencana'
    )

@reports_bp.route('/realisasi', methods=['GET'])
@login_required
@role_required('SGP', 'CAO')
def realisasi_page():
    raw_text = session.get('raw_text', '')
    preview_items = session.get('preview_items', None)
    selected_date = session.get('selected_date', date.today().strftime('%Y-%m-%d'))

    # Batasi data rekap berdasarkan role
    if current_user.role == 'SGP':
        if current_user.unit_id is None:
            abort(403)
        unit_id_filter = current_user.unit_id
    else:
        unit_id_filter = None

    recap = build_recap_data(
        selected_date,
        unit_id_filter=unit_id_filter
    )

    return render_template(
        'realisasi.html',
        raw_text=raw_text,
        preview_items=preview_items,
        selected_date=selected_date,
        recap=recap,
        active_page='realisasi'
    )

@reports_bp.route('/confirm', methods=['POST'])
@login_required
@role_required('SGP')
def confirm_reports():
    preview_items = session.get('preview_items', [])
    if not preview_items:
        flash('Pesan peringatan: Tidak ada data hasil parsing untuk dikonfirmasi.', 'warning')
        return redirect(url_for('reports.index'))

    saved_count = 0
    errors_count = 0

    # Baca perubahan dari form jika pengguna mengoreksi di preview
    for item in preview_items:
        # SGP hanya boleh mengonfirmasi unit kerjanya
        if current_user.is_authenticated and current_user.is_sgp:
            if current_user.unit and item.get('unit_code') != current_user.unit.code:
                errors_count += 1
                flash(f"Akses Ditolak: Anda (SGP) tidak berwenang mengonfirmasi laporan unit {item.get('unit_official_name', 'lain')}.", 'danger')
                continue

        idx = str(item['index'])
        try:
            bk_kum = int(request.form.get(f'booking_kum_{idx}', item['booking']['kum_amount']))
            bk_kur = int(request.form.get(f'booking_kur_{idx}', item['booking']['kur_amount']))
            col_kum = int(request.form.get(f'collection_kum_{idx}', item['collection']['kum_amount']))
            col_kur = int(request.form.get(f'collection_kur_{idx}', item['collection']['kur_amount']))
            lds_kum = int(request.form.get(f'leads_kum_{idx}', item['leads']['kum']))
            lds_kur = int(request.form.get(f'leads_kur_{idx}', item['leads']['kur']))
            rep_date = request.form.get(f'report_date_{idx}', item['report_date'])

            res_acc = request.form.get(f'restru_accounts_{idx}', item.get('restru', {}).get('accounts'))
            res_bade = request.form.get(f'restru_bade_{idx}', item.get('restru', {}).get('bade'))
            res_notes = request.form.get(f'restru_notes_{idx}', item.get('restru', {}).get('notes'))

            plan_bk_kum = int(request.form.get(f'plan_booking_kum_{idx}', item.get('plan_booking', {}).get('kum_amount', 0)))
            plan_bk_kur = int(request.form.get(f'plan_booking_kur_{idx}', item.get('plan_booking', {}).get('kur_amount', 0)))
            plan_col_kum = int(request.form.get(f'plan_collection_kum_{idx}', item.get('plan_collection', {}).get('kum_amount', 0)))
            plan_col_kur = int(request.form.get(f'plan_collection_kur_{idx}', item.get('plan_collection', {}).get('kur_amount', 0)))
            plan_res_acc = request.form.get(f'plan_restru_accounts_{idx}', item.get('plan_restru', {}).get('accounts'))
            plan_res_bade = request.form.get(f'plan_restru_bade_{idx}', item.get('plan_restru', {}).get('bade'))
            plan_res_notes = request.form.get(f'plan_restru_notes_{idx}', item.get('plan_restru', {}).get('notes'))

            item['booking']['kum_amount'] = bk_kum
            item['booking']['kur_amount'] = bk_kur
            item['collection']['kum_amount'] = col_kum
            item['collection']['kur_amount'] = col_kur
            item['leads']['kum'] = lds_kum
            item['leads']['kur'] = lds_kur
            item['report_date'] = rep_date

            item.setdefault('restru', {})['accounts'] = int(res_acc) if res_acc is not None and str(res_acc).strip() != '' else item.get('restru', {}).get('accounts')
            item.setdefault('restru', {})['bade'] = int(res_bade) if res_bade is not None and str(res_bade).strip() != '' else item.get('restru', {}).get('bade')
            item.setdefault('restru', {})['notes'] = str(res_notes).strip() if res_notes and str(res_notes).strip() != '' else item.get('restru', {}).get('notes')

            item.setdefault('plan_booking', {})['kum_amount'] = plan_bk_kum
            item.setdefault('plan_booking', {})['kur_amount'] = plan_bk_kur
            item.setdefault('plan_collection', {})['kum_amount'] = plan_col_kum
            item.setdefault('plan_collection', {})['kur_amount'] = plan_col_kur
            item.setdefault('plan_restru', {})['accounts'] = int(plan_res_acc) if plan_res_acc is not None and str(plan_res_acc).strip() != '' else item.get('plan_restru', {}).get('accounts')
            item.setdefault('plan_restru', {})['bade'] = int(plan_res_bade) if plan_res_bade is not None and str(plan_res_bade).strip() != '' else item.get('plan_restru', {}).get('bade')
            item.setdefault('plan_restru', {})['notes'] = str(plan_res_notes).strip() if plan_res_notes and str(plan_res_notes).strip() != '' else item.get('plan_restru', {}).get('notes')
        except (ValueError, TypeError):
            pass

        # Cek jika status gagal
        if item.get('parse_status') == 'GAGAL':
            errors_count += 1
            continue

        report_obj, status_msg = save_confirmed_report(item, overwrite=True)
        if report_obj:
            saved_count += 1
        else:
            errors_count += 1

    if saved_count > 0:
        flash(f'Berhasil: {saved_count} laporan unit telah dikonfirmasi dan disimpan ke database.', 'success')

    if errors_count > 0:
        flash(f'Peringatan: {errors_count} laporan gagal disimpan karena unit tidak valid atau bermasalah.', 'danger')

    # Clear preview
    target_date = session.get('selected_date', date.today().strftime('%Y-%m-%d'))
    session.pop('preview_items', None)
    session.pop('raw_plan_text', None)
    session.pop('raw_text', None)

    return redirect(url_for('recap.show_recap', report_date=target_date))

@reports_bp.route('/rencana/input-langsung', methods=['GET', 'POST'])
@login_required
@role_required('SGP')
def manual_plan_entry():
    from app.models.daily_report import DailyReport
    if not current_user.unit_id or not current_user.unit:
        abort(403, description='Akun SGP belum mempunyai unit.')
    today = date.today().isoformat()
    values = {
        'report_date': session.get('selected_date', today),
        'plan_booking_kum': '0',
        'plan_booking_kur': '0',
        'plan_collection_kum': '0',
        'plan_collection_kur': '0',
        'plan_restru_accounts': '',
        'plan_restru_bade': '',
        'plan_restru_notes': ''
    }
    if request.method == 'GET':
        saved = session.get('manual_plan_preview')
        if isinstance(saved, dict) and saved.get('user_id') == current_user.id and saved.get('unit_id') == current_user.unit_id and saved.get('unit_code') == current_user.unit.code:
            values['report_date'] = saved.get('report_date', today)
            numbers = saved.get('numbers') or {}
            for field in ('plan_booking_kum', 'plan_booking_kur', 'plan_collection_kum', 'plan_collection_kur', 'plan_restru_accounts', 'plan_restru_bade'):
                number = numbers.get(field)
                values[field] = '' if number is None else str(number)
            values['plan_restru_notes'] = saved.get('notes', '')
        else:
            session.pop('manual_plan_preview', None)
        return render_template('manual_plan_form.html', values=values, unit=current_user.unit, active_page='rencana')

    values = {key: request.form.get(key, '').strip() for key in values}
    errors = []
    try:
        report_date = date.fromisoformat(values['report_date'])
    except (ValueError, TypeError):
        errors.append('Tanggal laporan tidak valid.')
        report_date = None
    numeric_fields = (
        'plan_booking_kum',
        'plan_booking_kur',
        'plan_collection_kum',
        'plan_collection_kur',
        'plan_restru_accounts',
        'plan_restru_bade'
    )
    parsed_numbers = {}
    for field in numeric_fields:
        raw = values[field]
        optional = field in ('plan_restru_accounts', 'plan_restru_bade')
        if optional and raw == '':
            parsed_numbers[field] = None
            continue
        try:
            if not raw.isascii() or not raw.isdecimal():
                raise ValueError
            number = int(raw)
            if number > 999999999:
                raise ValueError
            parsed_numbers[field] = number
        except (TypeError, ValueError):
            errors.append(f'{field.replace("plan_", "").replace("_", " ").title()} harus berupa bilangan bulat positif atau nol.')
    notes = values['plan_restru_notes']
    if len(notes) > 1000:
        errors.append('Keterangan restrukturisasi maksimal 1.000 karakter.')
    if errors:
        for error in errors:
            flash(error, 'danger')
        return render_template('manual_plan_form.html', values=values, unit=current_user.unit, active_page='rencana'), 400
    existing = DailyReport.query.filter_by(report_date=report_date, unit_id=current_user.unit_id).first()
    if existing and existing.is_plan_locked:
        flash('Rencana sudah divalidasi dan dikunci. Data tidak dapat diubah.', 'danger')
        return redirect(url_for('reports.manual_plan_entry'))
    session['manual_plan_preview'] = {
        'unit_code': current_user.unit.code,
        'unit_id': current_user.unit_id,
        'user_id': current_user.id,
        'report_date': report_date.isoformat(),
        'numbers': parsed_numbers,
        'notes': notes
    }
    return redirect(url_for('reports.manual_plan_preview'))


@reports_bp.route('/rencana/input-langsung/preview', methods=['GET'])
@login_required
@role_required('SGP')
def manual_plan_preview():
    from app.models.daily_report import DailyReport
    if not current_user.unit_id or not current_user.unit:
        abort(403, description='Akun SGP belum memiliki unit.')
    data = session.get('manual_plan_preview')
    if not data:
        flash('Data preview tidak ditemukan. Silakan isi formulir kembali.', 'warning')
        return redirect(url_for('reports.manual_plan_entry'))
    if data.get('unit_id') != current_user.unit_id or data.get('user_id') != current_user.id or data.get('unit_code') != current_user.unit.code:
        abort(403, description='Data preview tidak sesuai dengan akun.')
    try:
        report_date = date.fromisoformat(data['report_date'])
    except (ValueError, KeyError, TypeError):
        session.pop('manual_plan_preview', None)
        flash('Tanggal laporan tidak valid.', 'danger')
        return redirect(url_for('reports.manual_plan_entry'))
    existing = DailyReport.query.filter_by(
        report_date=report_date,
        unit_id=current_user.unit_id
    ).first()
    if existing and existing.is_plan_locked:
        session.pop('manual_plan_preview', None)
        flash('Rencana sudah divalidasi oleh CAO dan tidak dapat diubah.', 'danger')
        return redirect(url_for('reports.plan_page'))
    return render_template(
        'manual_plan_preview.html',
        data=data,
        unit=current_user.unit,
        existing_plan=bool(existing and existing.has_plan_submitted),
        existing_real=bool(existing and existing.has_real_submitted),
        active_page='rencana'
    )



@reports_bp.route('/rencana/input-langsung/simpan', methods=['POST'])
@login_required
@role_required('SGP')
def manual_plan_confirm():
    import json
    from datetime import timezone
    from sqlalchemy.exc import SQLAlchemyError
    from app.extensions import db
    from app.models.daily_report import DailyReport
    from app.models.report_revision import ReportRevision
    if not current_user.unit_id or not current_user.unit:
        abort(403, description='Akun SGP belum memiliki unit.')
    data = session.get('manual_plan_preview')
    if not isinstance(data, dict):
        flash('Data preview tidak ditemukan.', 'warning')
        return redirect(url_for('reports.manual_plan_entry'))
    if data.get('unit_id') != current_user.unit_id or data.get('user_id') != current_user.id or data.get('unit_code') != current_user.unit.code:
        abort(403, description='Data preview tidak sesuai dengan akun.')
    try:
        report_date = date.fromisoformat(data['report_date'])
    except (ValueError, KeyError, TypeError):
        abort(400, description='Tanggal laporan tidak valid.')
    numbers = data.get('numbers', {})
    required_fields = (
        'plan_booking_kum',
        'plan_booking_kur',
        'plan_collection_kum',
        'plan_collection_kur'
    )
    optional_fields = (
        'plan_restru_accounts',
        'plan_restru_bade'
    )
    if not isinstance(numbers, dict):
        abort(400, description='Data angka tidak valid.')
    for field in required_fields:
        value = numbers.get(field)
        if type(value) is not int or not 0 <= value <= 999999999:
            abort(400, description='Angka Rencana tidak valid.')
    for field in optional_fields:
        value = numbers.get(field)
        if value is not None and (type(value) is not int or not 0 <= value <= 999999999):
            abort(400, description='Angka Restrukturisasi tidak valid.')
    notes = data.get('notes', '')
    if not isinstance(notes, str) or len(notes) > 1000:
        abort(400, description='Keterangan Restrukturisasi tidak valid.')
    existing = DailyReport.query.filter_by(
        report_date=report_date,
        unit_id=current_user.unit_id
    ).first()
    if existing and existing.is_plan_locked:
        flash('Rencana sudah divalidasi CAO sehingga tidak dapat diubah.', 'danger')
        return redirect(url_for('reports.manual_plan_preview'))
    if existing and existing.has_plan_submitted and request.form.get('replace_existing') != 'yes':
        flash('Rencana sudah ada. Centang persetujuan penggantian terlebih dahulu.', 'warning')
        return redirect(url_for('reports.manual_plan_preview'))
    try:
        if existing:
            report = existing
            if report.has_plan_submitted:
                revision = ReportRevision(
                    daily_report_id=report.id,
                    previous_data_json=json.dumps(report.to_dict(), ensure_ascii=False),
                    previous_raw_report=report.raw_report_text,
                    change_note='Perubahan Rencana melalui Input Langsung SGP'
                )
                db.session.add(revision)
        else:
            report = DailyReport(
                report_date=report_date,
                unit_id=current_user.unit_id,
                raw_report_text='',
                parse_status='TERSIMPAN',
                parser_warnings='[]',
                parser_result_json='{}',
                has_real_submitted=False
            )
            db.session.add(report)
        report.plan_booking_kum_amount = numbers['plan_booking_kum']
        report.plan_booking_kur_amount = numbers['plan_booking_kur']
        report.plan_booking_blended_amount = numbers['plan_booking_kum'] + numbers['plan_booking_kur']
        report.plan_collection_kum_amount = numbers['plan_collection_kum']
        report.plan_collection_kur_amount = numbers['plan_collection_kur']
        report.plan_collection_blended_amount = numbers['plan_collection_kum'] + numbers['plan_collection_kur']
        report.plan_restru_accounts = numbers['plan_restru_accounts']
        report.plan_restru_bade = numbers['plan_restru_bade']
        report.plan_restru_notes = notes or None
        report.has_plan_submitted = True
        report.plan_submitted_by = current_user.id
        report.plan_submitted_at = datetime.now(timezone.utc)
        report.confirmed_at = report.plan_submitted_at
        report.plan_validation_status = 'pending'
        report.plan_validated_by = None
        report.plan_validated_at = None
        report.plan_validation_note = None
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        flash('Terjadi masalah saat menyimpan Rencana. Tidak ada perubahan yang dikonfirmasi.', 'danger')
        return redirect(url_for('reports.manual_plan_preview'))
    session.pop('manual_plan_preview', None)
    session['selected_date'] = report_date.isoformat()
    flash('Rencana berhasil disimpan melalui Input Langsung.', 'success')
    return redirect(url_for('reports.plan_page'))


@reports_bp.route('/realisasi/input-langsung', methods=['GET', 'POST'])
@login_required
@role_required('SGP')
def manual_real_entry():
    from app.models.daily_report import DailyReport
    if current_user.unit_id is None or current_user.unit is None:
        abort(403, description='Akun SGP belum memiliki unit.')
    today = date.today().isoformat()
    values = {
        'report_date': session.get('selected_date', today),
        'real_booking_kum': '0',
        'real_booking_kur': '0',
        'real_collection_kum': '0',
        'real_collection_kur': '0',
        'real_leads_kum': '0',
        'real_leads_kur': '0',
        'real_restru_accounts': '',
        'real_restru_bade': '',
        'real_restru_notes': ''
    }
    if request.method == 'GET':
        saved = session.get('manual_real_preview')
        if isinstance(saved, dict) and saved.get('user_id') == current_user.id and saved.get('unit_id') == current_user.unit_id and saved.get('unit_code') == current_user.unit.code:
            values['report_date'] = saved.get('report_date', today)
            numbers = saved.get('numbers') or {}
            for field in values:
                if field.startswith('real_') and field != 'real_restru_notes':
                    number = numbers.get(field)
                    values[field] = '' if number is None else str(number)
            values['real_restru_notes'] = saved.get('notes', '')
        else:
            session.pop('manual_real_preview', None)
        return render_template('manual_real_form.html', values=values, unit=current_user.unit, active_page='realisasi')
    values = {key: request.form.get(key, '').strip() for key in values}
    errors = []
    try:
        report_date = date.fromisoformat(values['report_date'])
    except (ValueError, TypeError):
        report_date = None
        errors.append('Tanggal Realisasi tidak valid.')
    required_fields = ('real_booking_kum', 'real_booking_kur', 'real_collection_kum', 'real_collection_kur', 'real_leads_kum', 'real_leads_kur')
    optional_fields = ('real_restru_accounts', 'real_restru_bade')
    numbers = {}
    for field in required_fields + optional_fields:
        raw = values[field]
        if field in optional_fields and raw == '':
            numbers[field] = None
            continue
        if not raw.isascii() or not raw.isdecimal() or len(raw) > 9:
            errors.append(f'Nilai {field.replace("real_", "").replace("_", " ")} harus berupa bilangan bulat antara 0 dan 999999999.')
            continue
        number = int(raw)
        if number > 999999999:
            errors.append(f'Nilai {field.replace("real_", "").replace("_", " ")} terlalu besar.')
            continue
        numbers[field] = number
    notes = values['real_restru_notes']
    if len(notes) > 1000:
        errors.append('Keterangan Restrukturisasi maksimal 1.000 karakter.')
    if errors:
        for error in errors:
            flash(error, 'danger')
        return render_template('manual_real_form.html', values=values, unit=current_user.unit, active_page='realisasi'), 400
    existing = DailyReport.query.filter_by(report_date=report_date, unit_id=current_user.unit_id).first()
    if existing and existing.is_real_locked:
        flash('Realisasi sudah divalidasi CAO dan tidak dapat diubah.', 'danger')
        return redirect(url_for('reports.realisasi_page'))
    session['manual_real_preview'] = {
        'unit_code': current_user.unit.code,
        'unit_id': current_user.unit_id,
        'user_id': current_user.id,
        'report_date': report_date.isoformat(),
        'numbers': numbers,
        'notes': notes
    }
    return redirect(url_for('reports.manual_real_preview'))


@reports_bp.route('/realisasi/input-langsung/simpan', methods=['POST'])
@login_required
@role_required('SGP')
def manual_real_confirm():
    import json
    from datetime import timezone
    from sqlalchemy.exc import SQLAlchemyError
    from app.extensions import db
    from app.models.daily_report import DailyReport
    from app.models.report_revision import ReportRevision
    if current_user.unit_id is None or current_user.unit is None:
        abort(403, description='Akun SGP belum memiliki unit.')
    data = session.get('manual_real_preview')
    if not isinstance(data, dict):
        flash('Data preview tidak ditemukan.', 'warning')
        return redirect(url_for('reports.manual_real_entry'))
    if data.get('unit_id') != current_user.unit_id or data.get('user_id') != current_user.id or data.get('unit_code') != current_user.unit.code:
        abort(403, description='Data preview tidak sesuai dengan akun.')
    try:
        report_date = date.fromisoformat(data['report_date'])
    except (ValueError, KeyError, TypeError):
        abort(400, description='Tanggal Realisasi tidak valid.')
    numbers = data.get('numbers')
    required_fields = ('real_booking_kum', 'real_booking_kur', 'real_collection_kum', 'real_collection_kur', 'real_leads_kum', 'real_leads_kur')
    optional_fields = ('real_restru_accounts', 'real_restru_bade')
    if not isinstance(numbers, dict):
        abort(400, description='Data angka Realisasi tidak valid.')
    for field in required_fields:
        value = numbers.get(field)
        if type(value) is not int or not 0 <= value <= 999999999:
            abort(400, description='Angka Realisasi tidak valid.')
    for field in optional_fields:
        value = numbers.get(field)
        if value is not None and (type(value) is not int or not 0 <= value <= 999999999):
            abort(400, description='Angka Restrukturisasi tidak valid.')
    notes = data.get('notes', '')
    if not isinstance(notes, str) or len(notes) > 1000:
        abort(400, description='Keterangan Restrukturisasi tidak valid.')
    existing = DailyReport.query.filter_by(report_date=report_date, unit_id=current_user.unit_id).first()
    if existing and existing.is_real_locked:
        flash('Realisasi sudah divalidasi CAO dan tidak dapat diubah.', 'danger')
        return redirect(url_for('reports.realisasi_page'))
    if existing and existing.has_real_submitted and request.form.get('replace_existing') != 'yes':
        flash('Realisasi sudah ada. Centang persetujuan penggantian terlebih dahulu.', 'warning')
        return redirect(url_for('reports.manual_real_preview'))
    try:
        if existing:
            report = existing
            if report.has_real_submitted:
                db.session.add(ReportRevision(
                    daily_report_id=report.id,
                    previous_data_json=json.dumps(report.to_dict(), ensure_ascii=False),
                    previous_raw_report=report.raw_report_text,
                    change_note='Perubahan Realisasi melalui Input Langsung SGP'
                ))
        else:
            report = DailyReport(
                report_date=report_date,
                unit_id=current_user.unit_id,
                raw_report_text='',
                parse_status='TERSIMPAN',
                parser_warnings='[]',
                parser_result_json='{}',
                has_plan_submitted=False
            )
            db.session.add(report)
        report.booking_kum_amount = numbers['real_booking_kum']
        report.booking_kur_amount = numbers['real_booking_kur']
        report.booking_blended_amount = numbers['real_booking_kum'] + numbers['real_booking_kur']
        report.collection_kum_amount = numbers['real_collection_kum']
        report.collection_kur_amount = numbers['real_collection_kur']
        report.collection_blended_amount = numbers['real_collection_kum'] + numbers['real_collection_kur']
        report.leads_kum = numbers['real_leads_kum']
        report.leads_kur = numbers['real_leads_kur']
        report.leads_total = numbers['real_leads_kum'] + numbers['real_leads_kur']
        report.restru_accounts = numbers['real_restru_accounts']
        report.restru_bade = numbers['real_restru_bade']
        report.restru_notes = notes or None
        report.has_real_submitted = True
        report.real_submitted_by = current_user.id
        report.real_submitted_at = datetime.now(timezone.utc)
        report.real_validation_status = 'pending'
        report.real_validated_by = None
        report.real_validated_at = None
        report.real_validation_note = None
        report.confirmed_at = report.real_submitted_at
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        flash('Gagal menyimpan Realisasi. Tidak ada perubahan yang dikonfirmasi.', 'danger')
        return redirect(url_for('reports.manual_real_preview'))
    session.pop('manual_real_preview', None)
    session['selected_date'] = report_date.isoformat()
    flash('Realisasi berhasil disimpan melalui Input Langsung.', 'success')
    return redirect(url_for('reports.realisasi_page'))


@reports_bp.route('/realisasi/input-langsung/preview', methods=['GET'])
@login_required
@role_required('SGP')
def manual_real_preview():
    from app.models.daily_report import DailyReport
    if current_user.unit_id is None or current_user.unit is None:
        abort(403, description='Akun SGP belum memiliki unit.')
    data = session.get('manual_real_preview')
    if not isinstance(data, dict):
        flash('Data preview tidak ditemukan. Silakan isi formulir kembali.', 'warning')
        return redirect(url_for('reports.manual_real_entry'))
    if data.get('unit_id') != current_user.unit_id or data.get('user_id') != current_user.id or data.get('unit_code') != current_user.unit.code:
        abort(403, description='Data preview tidak sesuai dengan akun.')
    try:
        report_date = date.fromisoformat(data['report_date'])
    except (ValueError, KeyError, TypeError):
        session.pop('manual_real_preview', None)
        flash('Tanggal Realisasi tidak valid.', 'danger')
        return redirect(url_for('reports.manual_real_entry'))
    existing = DailyReport.query.filter_by(report_date=report_date, unit_id=current_user.unit_id).first()
    if existing and existing.is_real_locked:
        session.pop('manual_real_preview', None)
        flash('Realisasi sudah divalidasi CAO dan tidak dapat diubah.', 'danger')
        return redirect(url_for('reports.realisasi_page'))
    return render_template('manual_real_preview.html', data=data, unit=current_user.unit, existing_real=bool(existing and existing.has_real_submitted), existing_plan=bool(existing and existing.has_plan_submitted), active_page='realisasi')
