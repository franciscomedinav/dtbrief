# Spanish pilot recipe — lessons archive + Saturday recap

Approved by Pepe Dec 12, 2026 ("Let's do 2 and 3"). Pilot shape: Spanish
lessons archive (`/es/aprende/`) + Saturday Spanish recap
(`/es/posts/YYYY-MM-DD-resumen-semanal.html`). Four-week pilot; kill rule:
if Spanish pages pull no real visits/signups by mid-January 2027, park it
again. No sitewide nav changes — Spanish section is linked from `/es/`
and hreflang only, until Pepe says otherwise.

## Weekly batch: new lessons

New English lessons land Mon–Fri in `tools/lessons/<slug>.json` and
`learn/<slug>.html`. Once a week (batch, not daily):

1. For each new English lesson JSON, write a translated copy to
   `tools/lessons-es/<same filename>`:
   - Identical structure/keys. Unchanged: `slug`, `date`, `lesson_no`,
     `topic` (English value — the builder maps it to Spanish), hero/figure
     `src`, `briefing.episode`, `briefing.url`, every href, every number,
     product/company/model names.
   - Translate all human text: title, deck, meta/og fields, key ideas,
     sections (keep HTML tags/attributes), terms, hero alt/caption,
     briefing label/summary, sources prose.
   - `date_long` in Spanish ("11 de diciembre de 2026"),
     `read_time` as "N min de lectura".
   - Natural, neutral Spanish; reader addressed as "tú"; standard Spanish
     tech vocabulary; no invented facts.
2. Build: `python3 tools/build-lesson-es.py --all`
   (builds every Spanish lesson + `es/aprende/index.html` + latest recap
   if its translated body exists; inserts reciprocal hreflang on the
   English lesson pages and `/learn/`).
3. Sitemap: `python3 tools/build-sitemap.py` (already includes
   `/es/aprende/` + `/es/posts/`). English feed unchanged.
4. Verify: JSON-LD parses on new pages, hreflang pairs reciprocal,
   canonicals self-referencing, og:image reuses the English lesson image.
5. Push text files only via the GitHub connector push-files (binaries
   corrupt). Check remote head against
   `~/workspace/dtbrief-blog.muse-github-snapshot-sync.json` before
   pushing; append the sync record after. Wait for Pages, then
   cache-busted live checks (200 + Spanish title).

## Saturday recap

1. After the English recap post lands (`posts/YYYY-MM-DD-weekly-recap.html`):
   - Translate its `<article>` body to
     `tools/lessons-es/recap-YYYY-MM-DD-body-es.html`, preserving tags,
     classes, and `<!-- byline -->` / `<!-- author-box -->` markers.
   - Link rewrites: `../learn/<slug>.html` → `../aprende/<slug>.html`;
     relative English post links → `../../posts/...`; `../takes/...` →
     `../../takes/...`; share-row URLs → the Spanish recap URL.
   - Byline/author box/newsletter band in Spanish (exact strings live in
     `tools/build-lesson-es.py`).
   - Lesson titles in the recap must match the Spanish lesson H1s.
   - Numbers: Spanish long scale in prose (billion → mil millones /
     $X,XXX millones; trillion → billón); keynums figures unchanged.
   - Write `tools/lessons-es/recap-YYYY-MM-DD-meta-es.json` with `title`,
     `title_tag`, `meta_description`, `og_title`, `og_description`, `deck`.
2. `python3 tools/build-lesson-es.py --all` builds
   `es/posts/YYYY-MM-DD-resumen-semanal.html` from the English recap shell
   (schema, listen links, og image carried over) and adds hreflang to the
   English recap.
   - Note: `build_es_recap()` defaults to a specific date — pass the new
     Saturday's date when wiring automation.
3. Update the recap link on `es/index.html` to the newest Spanish recap.
4. Sitemap + push + live checks as above.

## Checks before calling it done

- Counts: Spanish lessons == English lessons; index + recap present.
- Every Spanish page: `lang="es"`, canonical self-referencing, hreflang
  en/es/x-default reciprocal with its English twin, valid JSON-LD
  (Article + BreadcrumbList; recap also NewsArticle + PodcastEpisode),
  byline + author box in Spanish, "Sigue aprendiendo" block, Spanish
  newsletter band → beehiiv subscribe URL.
- Asset token stays whatever the English pages carry (v=20261212-3 at
  pilot launch) — the builder inherits the English shell, so tokens
  track automatically.
- Rendered check: one Spanish lesson + index, dark and light, narrow
  width. Pepe's phone is the final judge.
