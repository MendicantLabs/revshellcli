# Third-Party Notices

## reverse-shell-generator (bundled catalog data)

RevShellCLI bundles a normalized catalog derived from:

- Project: reverse-shell-generator
- Author: Ryan Montgomery (0dayCTF)
- Source: https://github.com/0dayCTF/reverse-shell-generator
- License: MIT License, Copyright (c) 2022 Ryan Montgomery
- Pinned upstream commit: `9fda27f91b1b1f370539dd534bc3bbb1f6b49bf6`
- Imported file: `js/data.js` (135 reverse-shell command templates, 17 listener
  commands), normalized into `src/revshellcli/data/*.json` by
  `scripts/import_upstream.py`

The upstream MIT license text:

```
MIT License

Copyright (c) 2022 Ryan Montgomery

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

Provenance (source URL, commit, import timestamp, record counts, SHA-256
checksums) is embedded in the package at
`src/revshellcli/data/provenance.json` and reported by
`revshellcli catalog status`.
