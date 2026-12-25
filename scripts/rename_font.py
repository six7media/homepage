#!/usr/bin/env python3
"""Give a changed copy of a font its own name, keeping its copyright. Needs fontTools and brotli.

    python3 scripts/rename_font.py in.woff2 out.woff2 'Six7 Titles'

Marcellus's designer reserved its name (SIL Open Font License, condition 3), so a cut-down copy can't keep it.
"""
import sys

from fontTools.ttLib import TTFont

LICENSE = 'This Font Software is licensed under the SIL Open Font License, Version 1.1.'
LICENSE_URL = 'https://openfontlicense.org'


def rename(source, target, name):
    font = TTFont(source)
    table = font['name']
    postscript = name.replace(' ', '') + '-Regular'
    new = {1: name, 2: 'Regular', 3: f'{postscript};changed copy', 4: name, 6: postscript, 13: LICENSE, 14: LICENSE_URL}
    for number in [*new, 16, 17, 18, 21, 22, 25]:
        table.removeNames(nameID=number)
    for number, text in new.items():
        table.setName(text, number, 3, 1, 0x409)
    font.flavor = 'woff2'
    font.save(target)


if __name__ == '__main__':
    rename(*sys.argv[1:4])
