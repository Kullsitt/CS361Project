"""Extract public faculty directory facts; never invent accounts or workloads."""
import html
import json
import re
import sys
from pathlib import Path

SOURCE = 'https://cs.sci.tu.ac.th/faculty-member-th/'


def plain(fragment):
    fragment = re.sub(r'<br\s*/?>', '\n', fragment, flags=re.I)
    return html.unescape(re.sub(r'<[^>]+>', '', fragment)).strip()


def extract(document):
    rows = []
    for block in re.split(r'<div class="et_pb_blurb_content">', document)[1:]:
        block = block.split('et_pb_blurb_content')[0]
        header = re.search(r'<h[1-6][^>]*>(.*?)</h[1-6]>', block, re.S)
        description = re.search(r'<div class="et_pb_blurb_description">(.*?)</div>', block, re.S)
        if not header or not description:
            continue
        name = plain(header[1])
        details = plain(description[1])
        emails = re.findall(r'[\w.+-]+@[\w.-]+\.[a-zA-Z]+', details)
        if not emails:
            continue
        match = re.match(r'((?:รศ\.|ผศ\.|ศ\.|อ\.)\s*(?:ว่าที่ร้อยเอก\s*)?(?:ดร\.)?\s*)(\S+)\s+(.+)', name)
        if not match:
            raise ValueError(f'Unrecognized faculty name: {name}')
        title, first, last = match.groups()
        image = re.search(r'<img\b[^>]*\bsrc="([^"]+)"', block)
        link = re.search(r'<a\b[^>]*href="([^"]+)"', header[1])
        lines = [s.strip() for s in details.splitlines() if s.strip()]
        phone = [s for s in lines if re.match(r'^0[\d-]+', s)]
        expertise = [s for s in lines if '@' not in s and not re.match(r'^0[\d-]+', s)]
        rows.append(dict(title=title.strip(), first_name_th=first, last_name_th=last,
                         academic_rank={'รศ.':'รองศาสตราจารย์','ผศ.':'ผู้ช่วยศาสตราจารย์','ศ.':'ศาสตราจารย์','อ.':'อาจารย์'}[title.strip()[:3] if not title.startswith('อ.') else 'อ.'],
                         email=emails[0].lower(), phone_number='; '.join(phone) or None,
                         expertise=expertise, profile_url=html.unescape(image[1]) if image else None,
                         faculty='คณะวิทยาศาสตร์และเทคโนโลยี', department='สาขาวิชาวิทยาการคอมพิวเตอร์',
                         source_url=html.unescape(link[1]) if link else SOURCE))
    if len(rows) < 20 or len({r['email'] for r in rows}) != len(rows):
        raise ValueError('Incomplete directory or duplicate emails; review source before import')
    return rows


if __name__ == '__main__':
    rows = extract(Path(sys.argv[1]).read_text(encoding='utf-8'))
    Path(sys.argv[2]).write_text(json.dumps({'source': SOURCE, 'faculty': rows}, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'Prepared {len(rows)} faculty profiles (no passwords or fabricated workload records).')
