import json
from app.parser.normalizer import normalize_text
from app.parser.unit_detector import detect_unit
from app.parser.date_detector import detect_report_date
from app.parser.section_detector import identify_sections
from app.parser.booking_parser import parse_booking_section
from app.parser.collection_parser import parse_collection_section
from app.parser.leads_parser import parse_leads_section
from app.parser.restru_parser import parse_restru_section
from app.parser.warnings import ParseWarning

def parse_single_report_block(raw_block: str, manual_date: str | None = None) -> dict:
    """
    Memproses satu blok teks laporan unit secara utuh.
    Mengembalikan dictionary lengkap hasil ekstraksi beserta warning dan status parsing.
    """
    all_warnings = []

    # 1. Normalisasi Teks
    normalized = normalize_text(raw_block)

    # 2. Deteksi Unit
    unit_info, unit_warnings = detect_unit(raw_block)
    all_warnings.extend(unit_warnings)

    # 3. Deteksi Tanggal Laporan
    detected_date, date_warnings = detect_report_date(raw_block)
    all_warnings.extend(date_warnings)

    final_date = None
    if detected_date:
        final_date = detected_date
        if manual_date and manual_date != detected_date:
            all_warnings.append(
                f"WARNING: Tanggal laporan ({detected_date}) berbeda dengan tanggal manual yang dipilih ({manual_date}). Gunakan hasil deteksi laporan."
            )
    elif manual_date:
        final_date = manual_date
        all_warnings.append(f"WARNING: Tanggal laporan tidak ditemukan dalam teks, menggunakan tanggal manual ({manual_date}).")
    else:
        all_warnings.append("ERROR: Tanggal laporan tidak valid atau tidak ditemukan.")

    # 4. Potong Section
    sections = identify_sections(normalized)

    # 5. Parsing Section Booking
    booking_data, booking_warnings = parse_booking_section(sections.get('BOOKING', ''))
    all_warnings.extend(booking_warnings)

    # 6. Parsing Section Penagihan
    collection_data, collection_warnings = parse_collection_section(sections.get('PENAGIHAN', ''))
    all_warnings.extend(collection_warnings)

    # 7. Parsing Section Visit Leads
    leads_data, leads_warnings = parse_leads_section(sections.get('VISIT', ''))
    all_warnings.extend(leads_warnings)

    # 8. Parsing Section Restru
    restru_data, restru_warnings = parse_restru_section(sections.get('RESTRU', ''), raw_block)
    all_warnings.extend(restru_warnings)

    # 9. Parsing Section Rencana (Plan)
    if sections.get('RENBOOK'):
        plan_booking_data, _ = parse_booking_section(sections.get('RENBOOK', ''))
    else:
        plan_booking_data = {'kum_amount': 0, 'kur_amount': 0, 'blended_amount': 0}

    if sections.get('RENPENAGIHAN'):
        plan_collection_data, _ = parse_collection_section(sections.get('RENPENAGIHAN', ''))
    else:
        plan_collection_data = {'kum_amount': 0, 'kur_amount': 0, 'blended_amount': 0}

    if sections.get('RENRESTRU'):
        plan_restru_data, _ = parse_restru_section(sections.get('RENRESTRU', ''))
    else:
        plan_restru_data = {'accounts': None, 'bade': None, 'notes': None}

    # 10. Flag Kehadiran Laporan Rencana & Realisasi
    has_plan_submitted = bool(
        plan_booking_data['blended_amount'] > 0 or
        plan_collection_data['blended_amount'] > 0 or
        plan_restru_data.get('accounts') is not None or
        plan_restru_data.get('bade') is not None or
        plan_restru_data.get('notes') or
        sections.get('RENBOOK') or
        sections.get('RENPENAGIHAN') or
        sections.get('RENRESTRU')
    )

    has_real_submitted = bool(
        booking_data['blended_amount'] > 0 or
        collection_data['blended_amount'] > 0 or
        leads_data['total'] > 0 or
        restru_data.get('accounts') is not None or
        restru_data.get('bade') is not None or
        restru_data.get('notes')
    )

    # 11. Penentuan Status Parsing
    parse_status, final_warnings = ParseWarning.classify_warnings(all_warnings)

    parsed_result = {
        'unit_code': unit_info['code'] if unit_info else None,
        'unit_official_name': unit_info['official_name'] if unit_info else 'Tidak Dikenali',
        'report_date': final_date,
        'has_plan_submitted': has_plan_submitted,
        'has_real_submitted': has_real_submitted,
        'booking': booking_data,
        'collection': collection_data,
        'leads': leads_data,
        'restru': restru_data,
        'plan_booking': plan_booking_data,
        'plan_collection': plan_collection_data,
        'plan_restru': plan_restru_data,
        'parse_status': parse_status,
        'warnings': final_warnings,
        'raw_report_text': raw_block,
        'parser_result_json': json.dumps({
            'unit': unit_info,
            'report_date': final_date,
            'has_plan_submitted': has_plan_submitted,
            'has_real_submitted': has_real_submitted,
            'booking': booking_data,
            'collection': collection_data,
            'leads': leads_data,
            'restru': restru_data,
            'plan_booking': plan_booking_data,
            'plan_collection': plan_collection_data,
            'plan_restru': plan_restru_data
        })
    }

    return parsed_result
