# six7 Media homepage

The page at [six7.pw](https://six7.pw/) and [six7media.net](https://six7media.net/): a duck with a traffic cone on its head, and a warning not to click it.

- `src/` holds the pages. They have no scripts and load nothing from anywhere else.
- `footer.json` holds the footer's words. `python3 build.py` writes the finished pages to `dist/`, with the footer dated by the last commit.
- `python3 test.py` checks them.

The art is original, drawn for this page. The two fonts are embedded and cut down to the letters in the text, so new words in the sign need them cut again (`python3 -m fontTools.subset <font>.woff2 --text='…' --flavor=woff2`). The sign's heading uses a copy of Marcellus, whose designer reserved the name, so after cutting it run `python3 scripts/rename_font.py <in>.woff2 <out>.woff2 'Six7 Titles'`.

## License

GPL-3.0-or-later (see `LICENSE`). The fonts are listed in `THIRD-PARTY-NOTICES.md`.
