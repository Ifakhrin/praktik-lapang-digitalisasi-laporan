from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from datetime import date, datetime
from app.parser.report_splitter import split_reports
from app.parser.validator import parse_single_report_block
from app.reports.services import save_confirmed_report
from app.recap.services import build_recap_data

reports_bp = Blueprint('reports', __name__)

@reports_bp.route('/recap', methods=['GET'])
def index():
    raw_plan_text = session.get('raw_plan_text', '')
    raw_text = session.get('raw_text', '')
    preview_items = session.get('preview_items', None)
    selected_date = session.get('selected_date', date.today().strftime('%Y-%m-%d'))

    # Load recap table for the selected date
    recap = build_recap_data(selected_date)

    return render_template(
        'index.html',
        raw_plan_text=raw_plan_text,
        raw_text=raw_text,
        preview_items=preview_items,
        selected_date=selected_date,
        recap=recap,
        active_page='index'
    )

@reports_bp.route('/rencana', methods=['GET'])
def plan_page():
    raw_plan_text = session.get('raw_plan_text', '')
    preview_items = session.get('preview_items', None)
    selected_date = session.get('selected_date', date.today().strftime('%Y-%m-%d'))

    recap = build_recap_data(selected_date)

    return render_template(
        'rencana.html',
        raw_plan_text=raw_plan_text,
        preview_items=preview_items,
        selected_date=selected_date,
        recap=recap,
        active_page='rencana'
    )

@reports_bp.route('/realisasi', methods=['GET'])
def realisasi_page():
    raw_text = session.get('raw_text', '')
    preview_items = session.get('preview_items', None)
    selected_date = session.get('selected_date', date.today().strftime('%Y-%m-%d'))

    recap = build_recap_data(selected_date)

    return render_template(
        'realisasi.html',
        raw_text=raw_text,
        preview_items=preview_items,
        selected_date=selected_date,
        recap=recap,
        active_page='realisasi'
    )

@reports_bp.route('/parse', methods=['POST'])
def parse_reports():
    raw_plan_text = request.form.get('raw_plan_text', '').strip()
    raw_report_text = request.form.get('raw_report_text', '').strip()
    manual_date = request.form.get('manual_date', '').strip() or None
    source_page = request.form.get('source_page', 'index')

    if not raw_plan_text and not raw_report_text:
        flash('Pesan kesalahan: Teks laporan (Rencana maupun Realisasi) tidak boleh kosong.', 'danger')
        if source_page == 'rencana':
            return redirect(url_for('reports.plan_page'))
        elif source_page == 'realisasi':
            return redirect(url_for('reports.realisasi_page'))
        return redirect(url_for('reports.index'))

    combined_blocks = []
    if raw_plan_text:
        for b in split_reports(raw_plan_text):
            combined_blocks.append((b, 'plan'))
    if raw_report_text:
        for b in split_reports(raw_report_text):
            combined_blocks.append((b, 'real'))

    preview_items_dict = {}
    unmatched_items = []
    detected_dates = set()

    for idx, (block, block_type) in enumerate(combined_blocks):
        parsed = parse_single_report_block(block, manual_date=manual_date)
        if block_type == 'real':
            parsed['has_real_submitted'] = True
            parsed['has_plan_submitted'] = False
            parsed['plan_booking'] = {'kum_amount': 0, 'kur_amount': 0, 'blended_amount': 0}
            parsed['plan_collection'] = {'kum_amount': 0, 'kur_amount': 0, 'blended_amount': 0}
            parsed['plan_restru'] = {'accounts': None, 'bade': None, 'notes': None}
        elif block_type == 'plan':
            parsed['has_plan_submitted'] = True
            parsed['has_real_submitted'] = False
            parsed['booking'] = {'kum_amount': 0, 'kur_amount': 0, 'blended_amount': 0}
            parsed['collection'] = {'kum_amount': 0, 'kur_amount': 0, 'blended_amount': 0}
            parsed['leads'] = {'kum': 0, 'kur': 0, 'total': 0}
            parsed['restru'] = {'accounts': None, 'bade': None, 'notes': None}

        if parsed.get('report_date'):
            detected_dates.add(parsed['report_date'])

        unit_code = parsed.get('unit_code')
        rep_date = parsed.get('report_date')

        if unit_code and rep_date:
            key = (unit_code, rep_date)

        if unit_code and rep_date:
            key = (unit_code, rep_date)

            if key in preview_items_dict:
                existing = preview_items_dict[key]

                # Merge booking (realisasi)
                existing['booking']['kum_amount'] = max(existing['booking']['kum_amount'], parsed['booking']['kum_amount'])
                existing['booking']['kur_amount'] = max(existing['booking']['kur_amount'], parsed['booking']['kur_amount'])
                existing['booking']['blended_amount'] = existing['booking']['kum_amount'] + existing['booking']['kur_amount']

                # Merge collection
                existing['collection']['kum_amount'] = max(existing['collection']['kum_amount'], parsed['collection']['kum_amount'])
                existing['collection']['kur_amount'] = max(existing['collection']['kur_amount'], parsed['collection']['kur_amount'])
                existing['collection']['blended_amount'] = existing['collection']['kum_amount'] + existing['collection']['kur_amount']

                # Merge leads
                existing['leads']['kum'] = max(existing['leads']['kum'], parsed['leads']['kum'])
                existing['leads']['kur'] = max(existing['leads']['kur'], parsed['leads']['kur'])
                existing['leads']['total'] = existing['leads']['kum'] + existing['leads']['kur']

                # Merge restru
                if parsed['restru'].get('accounts') is not None:
                    existing['restru']['accounts'] = parsed['restru']['accounts']
                if parsed['restru'].get('bade') is not None:
                    existing['restru']['bade'] = parsed['restru']['bade']
                if parsed['restru'].get('notes'):
                    existing['restru']['notes'] = parsed['restru']['notes']

                # Merge plan_booking
                existing['plan_booking']['kum_amount'] = max(existing['plan_booking']['kum_amount'], parsed['plan_booking']['kum_amount'])
                existing['plan_booking']['kur_amount'] = max(existing['plan_booking']['kur_amount'], parsed['plan_booking']['kur_amount'])
                existing['plan_booking']['blended_amount'] = existing['plan_booking']['kum_amount'] + existing['plan_booking']['kur_amount']

                # Merge plan_collection
                existing['plan_collection']['kum_amount'] = max(existing['plan_collection']['kum_amount'], parsed['plan_collection']['kum_amount'])
                existing['plan_collection']['kur_amount'] = max(existing['plan_collection']['kur_amount'], parsed['plan_collection']['kur_amount'])
                existing['plan_collection']['blended_amount'] = existing['plan_collection']['kum_amount'] + existing['plan_collection']['kur_amount']

                # Merge plan_restru
                if parsed['plan_restru'].get('accounts') is not None:
                    existing['plan_restru']['accounts'] = parsed['plan_restru']['accounts']
                if parsed['plan_restru'].get('bade') is not None:
                    existing['plan_restru']['bade'] = parsed['plan_restru']['bade']
                if parsed['plan_restru'].get('notes'):
                    existing['plan_restru']['notes'] = parsed['plan_restru']['notes']

                existing['has_plan_submitted'] = existing.get('has_plan_submitted', False) or parsed.get('has_plan_submitted', False)
                existing['has_real_submitted'] = existing.get('has_real_submitted', False) or parsed.get('has_real_submitted', False)

                # Combine warnings & raw text
                existing['warnings'].extend(parsed['warnings'])
                existing['raw_report_text'] += "\n\n" + parsed['raw_report_text']
            else:
                preview_items_dict[key] = parsed
        else:
            unmatched_items.append(parsed)

    preview_items = list(preview_items_dict.values()) + unmatched_items
    for i, item in enumerate(preview_items):
        item['index'] = i

    batch_warnings = []
    if len(detected_dates) > 1:
        batch_warnings.append(
            f"WARNING: Batch laporan memuat lebih dari satu tanggal ({', '.join(sorted(detected_dates))}). Data diproses berdasarkan tanggal masing-masing."
        )

    # Simpan di session sementara
    session['raw_plan_text'] = raw_plan_text
    session['raw_text'] = raw_report_text
    session['preview_items'] = preview_items
    session['selected_date'] = list(detected_dates)[0] if detected_dates else (manual_date or date.today().strftime('%Y-%m-%d'))
    session['batch_warnings'] = batch_warnings

    if source_page == 'rencana':
        return redirect(url_for('reports.plan_page'))
    elif source_page == 'realisasi':
        return redirect(url_for('reports.realisasi_page'))
    return redirect(url_for('reports.index'))

@reports_bp.route('/confirm', methods=['POST'])
def confirm_reports():
    preview_items = session.get('preview_items', [])
    if not preview_items:
        flash('Pesan peringatan: Tidak ada data hasil parsing untuk dikonfirmasi.', 'warning')
        return redirect(url_for('reports.index'))

    saved_count = 0
    errors_count = 0

    # Baca perubahan dari form jika pengguna mengoreksi di preview
    for item in preview_items:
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
        if item.get('parse_status') == 'GAGAL' and not item.get('unit_code'):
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

@reports_bp.route('/reset', methods=['POST'])
def reset_reports():
    session.pop('preview_items', None)
    session.pop('raw_plan_text', None)
    session.pop('raw_text', None)
    session.pop('batch_warnings', None)
    flash('Hasil parsing sementara telah dihapus.', 'info')
    return redirect(url_for('reports.index'))
