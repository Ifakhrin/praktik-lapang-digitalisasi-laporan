import re

SECTION_PATTERNS = [
    ('RENBOOK', [r'\brenbook\b', r'\brencana booking\b']),
    ('RENPENAGIHAN', [
        r'\brencana\s*(?:laporan\s+)?(?:ug|upgrade|penagihan)\b',
        r'\brencana\s*penagihan\b',
        r'\brencana\s*upgrade\b',
        r'\brencana\s*ug\b',
        r'\brenpenagihan\b',
        r'\brenpen\b',
        r'\brenug\b'
    ]),
    ('RENRESTRU', [r'\brencana\s*restru\b', r'\brencana\s*restrukturisasi\b', r'\brenrestru\b']),
    ('BOOKING', [r'\bbooking hari ini\b', r'\brealisasi booking\b', r'\bbooking\b']),
    ('VISIT', [r'\bvisit leads hari jni\b', r'\bvisit leads hari ini\b', r'\bvisit lead hari ini\b', r'\bvisit leads\b', r'\bvisit lead\b', r'\brencana kunjungan leads\b']),
    ('PENAGIHAN', [
        r'\bupgrade\s*\(?\s*penagihan\s*\)?\s*hari ini\b',
        r'\bupgrade\s*\(?\s*penagihan\s*\)?\b',
        r'\bupgrade hari ini 2a\b',
        r'\blaporan\s+ug\b',
        r'\bupgrade\b',
        r'\bpenagihan hari ini\b',
        r'\bpenagihan kol 2a ke 1\b',
        r'\bpenagihan\b'
    ]),
    ('RESTRU', [r'\brestru efektif hari ini\b', r'\brestru efektif\b', r'\brestrukturisasi\b', r'\brestru\b']),
]

def identify_sections(text_block: str) -> dict[str, str]:
    """
    Memotong teks laporan satu unit menjadi kamus section:
    {
       'HEADER': '...',
       'BOOKING': '...',
       'VISIT': '...',
       'PENAGIHAN': '...',
       'RENBOOK': '...',
       'RENPENAGIHAN': '...',
       'RENRESTRU': '...',
       'RESTRU': '...'
    }
    """
    lines = text_block.split('\n')
    sections: dict[str, list[str]] = {
        'HEADER': [],
        'BOOKING': [],
        'VISIT': [],
        'PENAGIHAN': [],
        'RENBOOK': [],
        'RENPENAGIHAN': [],
        'RENRESTRU': [],
        'RESTRU': []
    }

    current_section = 'HEADER'

    def detect_section_header(line: str) -> str | None:
        line_clean = line.strip().lower()
        if not line_clean:
            return None

        for section_name, patterns in SECTION_PATTERNS:
            for pattern in patterns:
                if re.search(pattern, line_clean):
                    return section_name
        return None

    for line in lines:
        detected = detect_section_header(line)
        if detected:
            current_section = detected
            sections[current_section].append(line)
        else:
            sections[current_section].append(line)

    # Convert list of lines back to string for each section
    return {k: '\n'.join(v).strip() for k, v in sections.items()}
