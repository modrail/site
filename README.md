# site

The runedeck website. Static HTML, no build system, no external requests: every page is self-contained with system font stacks and vendored assets only.

## Layout

- `public/`: everything the edge serves. `wrangler.jsonc` points `assets.directory` here, so repository files outside it never reach a browser.
    - `index.html`, `start/`, `trust/`, `apps/runeseer/`, `apps/runewright/`, `404.html`: the site.
    - `guide/`: the field guide, with its own `guide.css` and `rail.js`.
    - `designs/`: the archived design explorations, kept with the old palette in `designs/tokens.css` and marked `noindex`.
    - `shared/tokens.css`, `shared/site.css`, `shared/favicon.svg`: the palette and the layout for every page outside the guide and the archive.
    - `brand/`: generated images. Run the script below to produce them.
    - `_headers`, `_redirects`: security headers, the www to apex redirect, and the `first-contact` to `start` redirect.
- `assets/brand/`: the brand originals. `rune/` holds the ᚱᚢᚾᛖ slabs, the rune row, and the favicons; `agents/` holds the runeseer and runewright slabs. Not served.
- `scripts/brand-images.py`: writes the rune row, the slab WebPs, the header mark, the favicons, and `og.png` into `public/brand/`. Needs Pillow.

## Preview

```sh
uv run --with pillow python -I scripts/brand-images.py
python3 -m http.server 8118 --directory public
open http://127.0.0.1:8118/
```

`_headers` and `_redirects` apply only at the edge. Use `wrangler dev` to check them.

## License

EUPL-1.2, matching the rest of runedeck.
