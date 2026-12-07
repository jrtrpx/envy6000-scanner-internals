#!/usr/bin/env python3
"""Scan a tree for identifiers that should not be published.

    python3 tools/check_leaks.py .

Exits non-zero if anything is flagged. Text files only; it cannot look inside
images or archives.
"""
import os
import re
import sys

SKIP_DIRS = {'.git', '.github', '__pycache__', 'node_modules'}
TEXT_EXT = {'.md', '.txt', '.csv', '.py', '.json', '.yaml', '.yml', '.c',
            '.h', '.cfg', '.ini', '.toml', '.tsv', '.log', ''}

# Known-safe strings that match a pattern below.
#   - the printer's setup-AP gateway, identical on every unit
#   - manufacturer part numbers, which look like serials but identify a part
#     type rather than one device
ALLOW = {
    '192.168.223.1', '192.168.223.100',
    'MX30LF1G18AC', 'SNPRC-1950',
}

PATTERNS = [
    ('home directory path', re.compile(r'/(?:home|Users)/(?!claude\b)[A-Za-z0-9_.-]+/')),
    ('MAC address', re.compile(r'\b(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}\b')),
    ('MAC-like 12 hex', re.compile(r'\bMAC[ _A-Za-z]*[:= ]\s*[0-9A-Fa-f]{12}\b')),
    ('UUID', re.compile(r'\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}'
                        r'-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b')),
    ('private IPv4', re.compile(r'\b(?:10\.\d{1,3}|192\.168|172\.(?:1[6-9]|2\d|3[01]))'
                                r'\.\d{1,3}\.\d{1,3}\b')),
    ('serial-like token', re.compile(r'\b(?:[A-Z]{2}\d[A-Z0-9]{7,}|'
                                     r'[A-Z]\d[A-Z]{3}\d{9,})\b')),
    ('email address', re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b')),
]


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else '.'
    findings = 0
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            path = os.path.join(dirpath, fn)
            if os.path.splitext(fn)[1].lower() not in TEXT_EXT:
                print(f'  skipped (not text): {path}')
                continue
            try:
                with open(path, encoding='utf-8', errors='replace') as fh:
                    lines = fh.readlines()
            except OSError as exc:
                print(f'  unreadable: {path}: {exc}')
                continue
            for n, line in enumerate(lines, 1):
                for label, rx in PATTERNS:
                    for m in rx.finditer(line):
                        if m.group(0) in ALLOW:
                            continue
                        findings += 1
                        print(f'{path}:{n}: {label}: {m.group(0)}')
    if findings:
        print(f'\n{findings} item(s) flagged — review before publishing.')
        return 1
    print('\nNo identifiers flagged.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
