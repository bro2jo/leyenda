# engine/fonts — the typefaces of the Ledger's year view

`engine/wrapped.py` embeds these in `real/trends.html` (base64, inside the page), so the page still needs no network.
Each file is a subset (Basic Latin and a few signs, no hinting) of the Latin build published by Fontsource.

| File | Family | Copyright |
|---|---|---|
| `barlow-condensed-600.woff2`, `barlow-condensed-800.woff2` | Barlow Condensed | Copyright 2017 The Barlow Project Authors (https://github.com/jpt/barlow) |
| `barlow-semi-condensed-400.woff2`, `barlow-semi-condensed-600.woff2` | Barlow Semi Condensed | Copyright 2017 The Barlow Project Authors (https://github.com/jpt/barlow) |
| `ibm-plex-mono-400.woff2`, `ibm-plex-mono-600.woff2` | IBM Plex Mono | Copyright 2017 IBM Corp. All rights reserved. |
| `nanum-pen-script-400.woff2` | Nanum Pen Script | Copyright © 2010 NHN Corporation. All rights reserved. Font designed by Sandoll Communications Inc. |

All four families are licensed under the SIL Open Font License, Version 1.1: `OFL.txt`.

To rebuild a subset: `pyftsubset <family>-latin-<weight>-normal.woff2 --unicodes="U+0020-007E,U+00A0,U+00B0,U+00B1,U+00B7,U+00D7,U+00BD,U+00E9,U+2013,U+2014,U+2018,U+2019,U+201C,U+201D,U+2022,U+2026,U+2032,U+2033,U+2212,U+2248" --layout-features='kern,liga,tnum,lnum,case' --no-hinting --desubroutinize --flavor=woff2` (fonttools, with brotli).
