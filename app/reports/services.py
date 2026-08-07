import json
from datetime import datetime, timezone
from app.extensions import db
from app.models.unit import Unit
from app.models.daily_report import DailyReport
from app.models.report_revision import ReportRevision

def save_confirmed_report(item_data: dict, overwrite: bool = False) -> tuple[DailyReport | None, str]:
    """
    Menyimpan atau memperbarui data DailyReport setelah dikonfirmasi pengguna.
    Mengembalikan (daily_report_object, status_message).
    """
    unit_code = item_data.get('unit_code')
    report_date_str = item_data.get('report_date')

    if not unit_code or not report_date_str:
        return None, "ERROR: Kode unit dan tanggal laporan wajib ada."

    unit = Unit.query.filter_by(code=unit_code).first()
    if not unit:
        return None, f"ERROR: Master unit dengan kode '{unit_code}' tidak ditemukan."

    try:
        report_date = datetime.strptime(report_date_str, '%Y-%m-%d').date()
    except ValueError:
        return None, "ERROR: Format tanggal laporan tidak valid."

    # Check unique constraint
    existing_report = DailyReport.query.filter_by(report_date=report_date, unit_id=unit.id).first()

    booking = item_data.get('booking', {})
    collection = item_data.get('collection', {})
    leads = item_data.get('leads', {})
    restru = item_data.get('restru', {})
    plan_booking = item_data.get('plan_booking', {})
    plan_collection = item_data.get('plan_collection', {})
    plan_restru = item_data.get('plan_restru', {})

    has_plan = bool(item_data.get('has_plan_submitted', False))
    has_real = bool(item_data.get('has_real_submitted', False))

    if existing_report:
        if not overwrite:
            return existing_report, "DUPLICATE_NEED_CONFIRMATION"

        # Simpan revisi terdahulu (Audit Log)
        revision = ReportRevision(
            daily_report_id=existing_report.id,
            previous_data_json=existing_report.parser_result_json,
            previous_raw_report=existing_report.raw_report_text,
            change_note="Diperbarui melalui konfirmasi pengguna"
        )
        db.session.add(revision)

        existing_report.has_plan_submitted = existing_report.has_plan_submitted or has_plan
        existing_report.has_real_submitted = existing_report.has_real_submitted or has_real

        # Update data laporan Realisasi HANYA jika laporan Realisasi dikirimkan
        if has_real:
            existing_report.booking_kum_amount = int(booking.get('kum_amount', 0))
            existing_report.booking_kur_amount = int(booking.get('kur_amount', 0))
            existing_report.booking_blended_amount = int(booking.get('kum_amount', 0)) + int(booking.get('kur_amount', 0))
            existing_report.booking_kum_accounts = int(booking.get('kum_accounts', 0))
            existing_report.booking_kur_accounts = int(booking.get('kur_accounts', 0))
            existing_report.booking_total_accounts = int(booking.get('kum_accounts', 0)) + int(booking.get('kur_accounts', 0))

            existing_report.collection_kum_amount = int(collection.get('kum_amount', 0))
            existing_report.collection_kur_amount = int(collection.get('kur_amount', 0))
            existing_report.collection_blended_amount = int(collection.get('kum_amount', 0)) + int(collection.get('kur_amount', 0))
            existing_report.collection_kum_accounts = int(collection.get('kum_accounts', 0))
            existing_report.collection_kur_accounts = int(collection.get('kur_accounts', 0))
            existing_report.collection_total_accounts = int(collection.get('kum_accounts', 0)) + int(collection.get('kur_accounts', 0))

            existing_report.leads_kum = int(leads.get('kum', 0))
            existing_report.leads_kur = int(leads.get('kur', 0))
            existing_report.leads_total = int(leads.get('kum', 0)) + int(leads.get('kur', 0))

            existing_report.restru_accounts = restru.get('accounts')
            existing_report.restru_bade = restru.get('bade')
            existing_report.restru_notes = restru.get('notes')

        # Update data plan / Rencana HANYA jika laporan Rencana dikirimkan
        if has_plan:
            existing_report.plan_booking_kum_amount = int(plan_booking.get('kum_amount', 0))
            existing_report.plan_booking_kur_amount = int(plan_booking.get('kur_amount', 0))
            existing_report.plan_booking_blended_amount = int(plan_booking.get('kum_amount', 0)) + int(plan_booking.get('kur_amount', 0))

            existing_report.plan_collection_kum_amount = int(plan_collection.get('kum_amount', 0))
            existing_report.plan_collection_kur_amount = int(plan_collection.get('kur_amount', 0))
            existing_report.plan_collection_blended_amount = int(plan_collection.get('kum_amount', 0)) + int(plan_collection.get('kur_amount', 0))

            existing_report.plan_restru_accounts = plan_restru.get('accounts')
            existing_report.plan_restru_bade = plan_restru.get('bade')
            existing_report.plan_restru_notes = plan_restru.get('notes')

        if item_data.get('raw_report_text'):
            if existing_report.raw_report_text:
                existing_report.raw_report_text += "\n\n" + item_data.get('raw_report_text')
            else:
                existing_report.raw_report_text = item_data.get('raw_report_text')

        existing_report.parse_status = 'TERSIMPAN'
        existing_report.parser_warnings = json.dumps(item_data.get('warnings', []))
        existing_report.parser_result_json = item_data.get('parser_result_json', '{}')
        existing_report.confirmed_at = datetime.now(timezone.utc)

        db.session.commit()
        return existing_report, "UPDATED"

    else:
        # Create new report
        new_report = DailyReport(
            report_date=report_date,
            unit_id=unit.id,
            has_plan_submitted=has_plan,
            has_real_submitted=has_real,
            booking_kum_amount=int(booking.get('kum_amount', 0)) if has_real else 0,
            booking_kur_amount=int(booking.get('kur_amount', 0)) if has_real else 0,
            booking_blended_amount=(int(booking.get('kum_amount', 0)) + int(booking.get('kur_amount', 0))) if has_real else 0,
            booking_kum_accounts=int(booking.get('kum_accounts', 0)) if has_real else 0,
            booking_kur_accounts=int(booking.get('kur_accounts', 0)) if has_real else 0,
            booking_total_accounts=(int(booking.get('kum_accounts', 0)) + int(booking.get('kur_accounts', 0))) if has_real else 0,

            collection_kum_amount=int(collection.get('kum_amount', 0)) if has_real else 0,
            collection_kur_amount=int(collection.get('kur_amount', 0)) if has_real else 0,
            collection_blended_amount=(int(collection.get('kum_amount', 0)) + int(collection.get('kur_amount', 0))) if has_real else 0,
            collection_kum_accounts=int(collection.get('kum_accounts', 0)) if has_real else 0,
            collection_kur_accounts=int(collection.get('kur_accounts', 0)) if has_real else 0,
            collection_total_accounts=(int(collection.get('kum_accounts', 0)) + int(collection.get('kur_accounts', 0))) if has_real else 0,

            leads_kum=int(leads.get('kum', 0)) if has_real else 0,
            leads_kur=int(leads.get('kur', 0)) if has_real else 0,
            leads_total=(int(leads.get('kum', 0)) + int(leads.get('kur', 0))) if has_real else 0,

            restru_accounts=restru.get('accounts') if has_real else None,
            restru_bade=restru.get('bade') if has_real else None,
            restru_notes=restru.get('notes') if has_real else None,

            plan_booking_kum_amount=int(plan_booking.get('kum_amount', 0)) if has_plan else 0,
            plan_booking_kur_amount=int(plan_booking.get('kur_amount', 0)) if has_plan else 0,
            plan_booking_blended_amount=(int(plan_booking.get('kum_amount', 0)) + int(plan_booking.get('kur_amount', 0))) if has_plan else 0,

            plan_collection_kum_amount=int(plan_collection.get('kum_amount', 0)) if has_plan else 0,
            plan_collection_kur_amount=int(plan_collection.get('kur_amount', 0)) if has_plan else 0,
            plan_collection_blended_amount=(int(plan_collection.get('kum_amount', 0)) + int(plan_collection.get('kur_amount', 0))) if has_plan else 0,

            plan_restru_accounts=plan_restru.get('accounts') if has_plan else None,
            plan_restru_bade=plan_restru.get('bade') if has_plan else None,
            plan_restru_notes=plan_restru.get('notes') if has_plan else None,

            raw_report_text=item_data.get('raw_report_text', ''),
            parse_status='TERSIMPAN',
            parser_warnings=json.dumps(item_data.get('warnings', [])),
            parser_result_json=item_data.get('parser_result_json', '{}'),
            confirmed_at=datetime.now(timezone.utc)
        )
        db.session.add(new_report)
        db.session.commit()
        return new_report, "CREATED"
