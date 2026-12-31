"""Shared client-side search ranking for dtbrief.com (Dec 31, 2026).

One canonical JS snippet embedded by every search surface:
tools/set-topnav.py (header, all inner pages), tools/build-homepage-v3.py
(homepage header), tools/build-404.py (404 search). search.js (archive
page) carries a copy of the same code — keep them in sync by editing
here first, then copying SEARCH_JS into search.js.

Ranking: title exact-word > keywords > type > excerpt; exact-word and
word-prefix matches only for short words (<=3 chars, so "CES" never
matches "services"/"process" and "AI" matches the word AI, not every
substring); substring fallback only for words of 4+ chars. Glossary
entries are deprioritized below content; utility pages carry a boost
from the index builder. Accents are normalized. Results are capped by
the caller; total count is always returned.
"""

SEARCH_JS = r"""
      function dtbNorm(s) {
        return String(s == null ? '' : s).normalize('NFD')
          .replace(/[\u0300-\u036f]/g, '').toLowerCase();
      }
      function dtbWords(s) {
        return dtbNorm(s).split(/[^a-z0-9]+/).filter(function (w) { return w; });
      }
      function dtbWordScore(w, titleW, kwW, typeW, exW, titleN, exN) {
        var i, best = -1;
        for (i = 0; i < titleW.length; i++) {
          if (titleW[i] === w) return 50;
          if (titleW[i].indexOf(w) === 0) best = Math.max(best, 32);
        }
        for (i = 0; i < kwW.length; i++) {
          if (kwW[i] === w) best = Math.max(best, 36);
          else if (kwW[i].indexOf(w) === 0) best = Math.max(best, 20);
        }
        for (i = 0; i < typeW.length; i++) {
          if (typeW[i] === w) best = Math.max(best, 18);
        }
        for (i = 0; i < exW.length; i++) {
          if (exW[i] === w) best = Math.max(best, 14);
          else if (exW[i].indexOf(w) === 0) best = Math.max(best, 8);
        }
        if (best < 0 && w.length >= 4) {
          if (titleN.indexOf(w) !== -1) best = 12;
          else if (exN.indexOf(w) !== -1) best = 4;
        }
        return best;
      }
      function dtbScore(item, ws, phrase) {
        var titleN = dtbNorm(item.title), exN = dtbNorm(item.excerpt);
        var titleW = dtbWords(item.title), kwW = dtbWords(item.keywords || '');
        var typeW = dtbWords(item.type || ''), exW = dtbWords(item.excerpt);
        var score = item.boost || 0;
        for (var i = 0; i < ws.length; i++) {
          var s = dtbWordScore(ws[i], titleW, kwW, typeW, exW, titleN, exN);
          if (s < 0) return -1;
          score += s;
        }
        if (phrase && ws.length > 1 && titleN.indexOf(phrase) !== -1) score += 50;
        if (titleN === phrase) score += 80;
        else if (phrase && titleN.indexOf(phrase) === 0) score += 30;
        if (item.type === 'Glossary') score -= 90;
        else if (item.type === 'From the Source' || item.type === "Leaders' Desk") score -= 15;
        return score;
      }
      function dtbEdit(a, b) {
        var m = a.length, n = b.length, d = [], i, j;
        for (i = 0; i <= m; i++) { d[i] = [i]; }
        for (j = 0; j <= n; j++) d[0][j] = j;
        for (i = 1; i <= m; i++) {
          for (j = 1; j <= n; j++) {
            var cost = a[i - 1] === b[j - 1] ? 0 : 1;
            d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1,
              d[i - 1][j - 1] + cost);
            if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) {
              d[i][j] = Math.min(d[i][j], d[i - 2][j - 2] + 1);
            }
          }
        }
        return d[m][n];
      }
      function dtbSuggest(index, word) {
        if (!word || word.length < 4) return '';
        var maxD = word.length < 6 ? 1 : 2, best = '', bestD = maxD + 1, seen = {};
        for (var i = 0; i < index.length; i++) {
          var ws = dtbWords(index[i].title + ' ' + (index[i].keywords || ''));
          for (var j = 0; j < ws.length; j++) {
            var w = ws[j];
            if (w.length < 4 || seen[w] || Math.abs(w.length - word.length) > maxD) continue;
            seen[w] = 1;
            var d = dtbEdit(word, w);
            if (d < bestD) { bestD = d; best = w; if (d === 1 && word.length < 6) return best; }
          }
        }
        return bestD <= maxD ? best : '';
      }
      function dtbSearch(index, query, cap) {
        var ws = dtbWords(query), phrase = ws.join(' ');
        var scored = [];
        if (!ws.length) return { total: 0, results: [], suggestion: '' };
        for (var i = 0; i < index.length; i++) {
          var s = dtbScore(index[i], ws, phrase);
          if (s >= 0) scored.push({ item: index[i], score: s, i: i });
        }
        scored.sort(function (a, b) {
          if (b.score !== a.score) return b.score - a.score;
          var da = a.item.date_iso || '', db = b.item.date_iso || '';
          if (da !== db) return db < da ? -1 : 1;
          return a.i - b.i;
        });
        var suggestion = '';
        if (!scored.length && ws.length === 1) suggestion = dtbSuggest(index, ws[0]);
        return {
          total: scored.length,
          results: scored.slice(0, cap).map(function (x) { return x.item; }),
          suggestion: suggestion
        };
      }
      var DTB_POPULAR = ['CES 2027', 'lessons', 'subscribe'];
"""
