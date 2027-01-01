"""Smoke test: the entries as a matrix (E4, Block AE; the default from Credits Importer 3.34.29) – collected items E4, 139, 141.

Cases: join (3.34.29), matrix (3.34.30), dates (3.34.31), compact (3.35.0), restage (3.35.0), order (3.35.3), evhead (3.35.4), companies (3.35.5), remember (3.36.0), flagcols (3.36.6), chipask (3.37.14), chipinfo (3.38.6), barroom (3.40.8), compactside (3.40.10), compactlines (3.40.11) – `python3 t_entries.py <case> …` runs only those. The other test files keep the entries as before
("legacy", harness.ENTRIES_VIEW); the cases here set the matrix (the script's default)."""
import re
import harness as H  # noqa: F401 – used by the cases
from caserun import launch_own, run_cases, sync_playwright  # noqa: F401 – the shared browser

# Credits of one Discogs release: several instruments a person, an instrument with "solo", voices, an instrument on one track
JOIN_CREDITS = [('Multi Man', 'Electric Guitar, Acoustic Guitar, Drums', 3071, ''), ('Solo Man', 'Electric Guitar, Saxophone [Solo]', 3072, ''),
                ('Voc Man', 'Lead Vocals, Backing Vocals', 3073, ''), ('Part Man', 'Piano', 3074, '2'), ('Part Man', 'Electric Guitar', 3074, '')]

ADDED = """(() => MB.relationshipEditor.state.added.map((r) => ({ id: r.id, lt: r.linkTypeID, a: (r.entity0 || {}).gid, b: (r.entity1 || {}).gid,
  attrs: ((r.attributes && r.attributes.__tree) || []).map((x) => x.typeName + (x.credited_as ? ' [' + x.credited_as + ']' : '')) })))()"""


def join_release():
    """The test release with the credits of JOIN_CREDITS only."""
    orig = H.discogs_release
    for n, _r, i, _t in JOIN_CREDITS:
        H.ARTISTS[i] = (H.uid('dddddddd', i - 2990), n)

    def rel():
        d = orig()
        d['extraartists'] = [{'name': n, 'anv': '', 'role': r, 'tracks': t, 'id': i, 'join': ''} for n, r, i, t in JOIN_CREDITS]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    return orig, rel


def staged_by(pg, view):
    """Opens the dashboard in a view (matrix / legacy), stages everything, returns the relationships added (and the page)."""
    H.ENTRIES_VIEW = view
    ctx = H.new_context(H.BROWSER)
    pg, errs = H.open_mb_edit(ctx, companion=False)
    pg.on('dialog', lambda d: d.accept())
    pg.wait_for_selector('#dci-open', timeout=20000)
    H.open_dashboard(pg)
    H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
    H.settle(pg, 1500)
    label = pg.evaluate("(document.querySelector('[data-act=apply]') || {}).textContent || ''")
    H.stage(pg)
    return ctx, pg, errs, pg.evaluate(ADDED), label


def case_join():
    """Credits Importer 3.34.29 (E4, step 1 of Block AE): the entries as a matrix are the default; their
    instruments and voices are joined when staged – per recording, date, artist credit and additional / guest / solo one
    relationship with all of them (⚙ Settings → Staging "Join the instruments and voices of an entry …", on).
    A) Matrix: Multi Man – one instrument relationship per recording with electric guitar, acoustic guitar, drums (drum set)
       “drums” (before: three); Solo Man – electric guitar alone and saxophone with solo apart; Voc Man – one vocal relationship
       with lead and background vocals “backing vocals”; Part Man – on track 2 piano and electric guitar together, on the others
       electric guitar – 20 relationships.
    B) Legacy (⚙ Settings → Appearance "Entries: Legacy"): a relationship per instrument, as before (33); the same instruments on
       the same recordings (the matrix's joined ones split again); the choice stored.
    C) Matrix again, a role credit typed after staging (acoustic guitar "steel-string"): stage – the joined relationship of each
       recording is taken out of the editor and staged anew with all three, acoustic guitar credited "steel-string"; nothing twice.
       (3.35.0) Then drums taken out of ① (its tick off) and staged: the joins again, with electric and acoustic guitar only.
    D) ⚙ Settings → Staging: the switch is there and on; off – nothing is joined."""
    import json
    orig, rel = join_release()
    H.discogs_release = rel
    results = []
    with sync_playwright() as p:
        H.BROWSER = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            ctx, pg, errs, mx, label_mx = staged_by(None, 'matrix')
            by_lt = lambda rels, lt: sorted([(r['b'] if r['b'] in H.REC else r['a'], tuple(sorted(r['attrs']))) for r in rels if r['lt'] == lt])
            names = {H.uid('dddddddd', i - 2990): n for n, _r, i, _t in JOIN_CREDITS}
            artist_of = lambda r: names.get(r['a']) or names.get(r['b'])
            mx_multi = [r for r in mx if artist_of(r) == 'Multi Man']
            mx_solo = [r for r in mx if artist_of(r) == 'Solo Man']
            mx_voc = [r for r in mx if artist_of(r) == 'Voc Man']
            mx_part = [r for r in mx if artist_of(r) == 'Part Man']
            print('A) Matrix:', len(mx), 'Beziehungen |', label_mx.strip())
            print('   Multi Man:', sorted(set(tuple(sorted(r['attrs'])) for r in mx_multi)), len(mx_multi))
            print('   Solo Man:', sorted(set(tuple(sorted(r['attrs'])) for r in mx_solo)), len(mx_solo))
            print('   Voc Man:', sorted(set(tuple(sorted(r['attrs'])) for r in mx_voc)), len(mx_voc))
            print('   Part Man:', sorted(tuple(sorted(r['attrs'])) for r in mx_part))
            results.append(len(mx_multi) == 4 and all(sorted(r['attrs']) == ['acoustic guitar', 'drums (drum set) [drums]', 'electric guitar'] for r in mx_multi)
                           and sorted(sorted(r['attrs']) for r in mx_solo) == [['electric guitar']] * 4 + [['saxophone', 'solo']] * 4
                           and len(mx_voc) == 4 and all(sorted(r['attrs']) == ['background vocals [backing vocals]', 'lead vocals'] for r in mx_voc)
                           and sorted(sorted(r['attrs']) for r in mx_part) == [['electric guitar']] * 3 + [['electric guitar', 'piano']])
            # C) a role credit typed after staging, staged again
            # (3.34.30: in the line of the matrix)
            row = pg.evaluate("""(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Multi Man');
              const tr = [...g.querySelectorAll('tr.dci-em-line')].find(t => ((t.querySelector('[data-f=em-primary]') || {}).value || '') === 'acoustic guitar'); return tr ? tr.dataset.line : null; })()""")
            ids_before = sorted(r['id'] for r in mx_multi)
            if row:
                pg.fill(f'tr.dci-em-line[data-line="{row}"] [data-f=em-credit]', 'steel-string')
                pg.press(f'tr.dci-em-line[data-line="{row}"] [data-f=em-credit]', 'Tab')
                H.settle(pg, 500)
            H.stage(pg)
            after = pg.evaluate(ADDED)
            removed = pg.evaluate("window.__removed.map(r => r.id)")
            multi2 = [r for r in after if artist_of(r) == 'Multi Man']
            print('C) neu:', sorted(set(tuple(sorted(r['attrs'])) for r in multi2)), len(multi2), '| herausgenommen:', sorted(removed) == ids_before, '| insgesamt:', len(after))
            results.append(len(multi2) == 4 and all(sorted(r['attrs']) == ['acoustic guitar [steel-string]', 'drums (drum set) [drums]', 'electric guitar'] for r in multi2)
                           and sorted(removed) == ids_before and len(after) == len(mx))
            # C2) (3.35.0) drums taken out of ① after staging: the joins are staged anew with the other two
            drums = pg.evaluate("""(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Multi Man');
              const tr = [...g.querySelectorAll('tr.dci-em-line')].find(t => ((t.querySelector('[data-f=em-primary]') || {}).value || '') === 'drums (drum set)'); return tr ? tr.dataset.line : null; })()""")
            if drums:
                pg.click(f'tr.dci-em-line[data-line="{drums}"] [data-f=em-tick]')
                H.settle(pg, 500)
            H.stage(pg)
            after2 = pg.evaluate(ADDED)
            multi3 = [r for r in after2 if artist_of(r) == 'Multi Man']
            print('C2) ohne drums:', sorted(set(tuple(sorted(r['attrs'])) for r in multi3)), len(multi3), '| insgesamt:', len(after2))
            results.append(len(multi3) == 4 and all(sorted(r['attrs']) == ['acoustic guitar [steel-string]', 'electric guitar'] for r in multi3) and len(after2) == len(mx))
            # D) the switch
            H.open_settings(pg, 'staging')
            sw = pg.evaluate("(() => { const c = document.querySelector('[data-set=join]'); return c ? [c.checked, c.disabled] : null; })()")
            H.open_settings(pg, 'appearance')
            seg = pg.evaluate("[...document.querySelectorAll('[data-act=entries-view]')].map(b => [b.dataset.view, b.getAttribute('aria-pressed')])")
            print('D) Schalter:', sw, '| Ansicht:', seg)
            results.append(sw == [True, False] and seg == [['matrix', 'true'], ['legacy', 'false']])
            ctx.close()
            # B) legacy
            ctx, pg, errs2, lg, label_lg = staged_by(None, 'legacy')
            split = lambda rels: sorted((r['lt'], r['a'], r['b'], x) for r in rels for x in r['attrs'] if x not in ('solo',))
            print('B) Legacy:', len(lg), 'Beziehungen |', label_lg.strip(), '| gleiche Instrumente:', split(lg) == split(mx))
            results.append(len(lg) == len([1 for r in mx for x in r['attrs'] if x != 'solo']) and split(lg) == split(mx) and len(lg) > len(mx))
            st = pg.evaluate("(() => { try { return localStorage.getItem('dci-entries-view'); } catch (e) { return null; } })()")
            results.append(json.loads(st or 'null') == 'legacy')
            print('Fehler:', errs, errs2)
            results.append(not errs and not errs2)
            ctx.close()
        finally:
            H.ENTRIES_VIEW = 'legacy'
            H.discogs_release = orig
            H.BROWSER.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


# the blocks of an entry: head, event heads, lines (instrument or role, role credit, flags ticked, ticks, status, rows)
# ([Z-EMCELL] 3.109.0) a block's events: its own columns, not the ticks of the others' (dci-em-c-other)
BLOCKS = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
  if (!g) return null;
  return [...g.querySelectorAll('.dci-em-block')].map(b => ({ key: b.dataset.block, head: (h => { const c = h.cloneNode(true); c.querySelectorAll('.dci-em-bac, .dci-insts-seg').forEach(x => x.remove()); return c.textContent; })(b.querySelector('.dci-em-bhead')).replace(/\\s+/g, ' ').trim(),
    tip: b.querySelector('.dci-em-bhead strong').title,
    ev: (() => { const heads = [...b.closest('table').querySelectorAll('thead th.dci-em-ev')]; const ln = b.querySelector('tr.dci-em-line'); const cells = ln ? [...ln.querySelectorAll('td.dci-em-c-ev')] : [];
      return heads.filter((h, i) => cells[i] && !cells[i].classList.contains('dci-em-c-none') && !cells[i].classList.contains('dci-em-c-other')); })().map(h => { const c = h.cloneNode(true); c.querySelectorAll('.dci-em-evtoggle, button.dci-em-evdate, .dci-em-evdatebox').forEach(x => x.remove()); return c.textContent.replace(/\\s+/g, ' ').trim(); }),
    add: [...b.querySelectorAll('[data-f=em-addev] option')].filter(o => o.value).map(o => o.textContent.trim()),
    lines: [...b.querySelectorAll('tr.dci-em-line')].map(t => ({ line: t.dataset.line, n: t.dataset.rows.split(',').length, skip: t.classList.contains('dci-em-skip'),
      role: ((t.querySelector('[data-f=em-primary]') || {}).value) || t.querySelector('.dci-em-c-role').textContent.replace(/\\s+/g, ' ').trim(),
      wrote: (t.querySelector('.dci-em-raw') || { textContent: '' }).textContent.trim(), credit: (t.querySelector('[data-f=em-credit]') || { value: '-' }).value,
      flags: [...t.querySelectorAll('[data-f=em-flag]')].filter(c => c.checked).map(c => c.value), ticks: [...t.querySelectorAll('td:not(.dci-em-c-other) > [data-f=em-tick]')].map(c => c.checked),
      status: (t.querySelector('[data-emstatus]') || { textContent: '' }).textContent.trim() })) })); }"""


def sec_sel(pg, name):
    """A selector for the section of an entry (by its group key)."""
    key = pg.evaluate("(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name); return g ? g.dataset.group : ''; }", name)
    return f'section[data-group="{key}"]'


def case_matrix():
    """Credits Importer 3.34.30 (E4, step 2 of Block AE; collected items E4, 139, 141; mockup "Credits Importer – mehrere
    Instrumente in einer Zeile (E4)", version 3): an entry as a matrix – its instruments in one block (lines: the instrument of
    MusicBrainz, "written …", role credit, add. / guest / solo, a tick per event, its status, ▸ rows, ✕), the events (level ·
    date · tracks) as columns.
    A) Multi Man: one block "3 instruments · from 3 rows · One row each" ([Q-c] 3.38.14: no longer "→ instrument"), one event "① Recording all 4 tracks"
       (3.34.31: the date a field, empty), electric guitar, acoustic guitar, drums (drum set) “drums” (written “Drums”) – all ticked, "4 new" each.
    B) ▸ rows of the drums line: its row with all its fields (the legacy row) below the line.
    C) Solo Man: saxophone with "solo" ticked; "guest" ticked for electric guitar – stays (its rows).
    D) ⚙ Settings → Staging "Events shared … up to 1": Part Man (2 events) – its block shows its own, "· 2 events", folds and
       opens; "One row each": piano and electric guitar each a block with its own event and "＋ Event ▾" with the other one;
       piano: ① added and ticked (a row of its own, all 4 tracks); "Join in one block" again; the setting back to 3.
    E) Part Man: electric guitar taken out of ① – the line grey, no tick.
    F) Multi Man "One row each": three blocks, "Join in one block" offered.
    G) Staged: Multi Man – a relationship per instrument (12); Part Man – piano on all 4 recordings, no guitar; Solo Man –
       electric guitar with "guest"."""
    orig, rel = join_release()
    H.discogs_release = rel
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            H.ENTRIES_VIEW = 'matrix'
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 1500)
            a = pg.evaluate(BLOCKS, 'Multi Man')
            print('A) Multi Man:', a)
            b0 = (a or [{}])[0]
            results.append(bool(a) and len(a) == 1 and b0['head'] == '3 instruments · from 3 rows One row each'
                           and b0['ev'] == ['① Recording all 4 tracks']
                           and [(l['role'], l['credit'], l['wrote'], l['ticks'], l['status']) for l in b0['lines']] == [
                               ('electric guitar', '', '', [True], '4 new'), ('acoustic guitar', '', '', [True], '4 new'),
                               ('drums (drum set)', 'drums', 'written “Drums”', [True], '4 new')])
            multi = sec_sel(pg, 'Multi Man')
            drums = b0['lines'][2]['line'] if a else ''
            pg.click(f'{multi} tr.dci-em-line[data-line="{drums}"] [data-act=em-detail]')
            H.settle(pg, 400)
            det = pg.evaluate("(sel) => [...document.querySelectorAll(sel + ' .dci-em-detail-row tr.dci-row')].map(t => (t.querySelector('[data-f=primary]') || {}).value)", multi)
            print('B) Zeilen:', det)
            results.append(det == ['drums (drum set)'])
            solo = sec_sel(pg, 'Solo Man')
            s0 = pg.evaluate(BLOCKS, 'Solo Man')
            eg = [l for l in s0[0]['lines'] if l['role'] == 'electric guitar'][0]['line'] if s0 else ''
            pg.click(f'{solo} tr.dci-em-line[data-line="{eg}"] [data-f=em-flag][value=guest]')
            H.settle(pg, 400)
            s1 = pg.evaluate(BLOCKS, 'Solo Man')
            print('C) Solo Man:', [(l['role'], l['flags']) for l in s1[0]['lines']])
            results.append([(l['role'], l['flags']) for l in s1[0]['lines']] == [('electric guitar', ['guest']), ('saxophone', ['solo'])])
            # D) more events than shared
            H.open_settings(pg, 'appearance')  # ([Z-SETTABS] 3.136.0) the matrix of an entry there
            pg.fill('[data-set=ev-shared]', '1')
            pg.press('[data-set=ev-shared]', 'Tab')
            H.settle(pg, 500)
            part = sec_sel(pg, 'Part Man')
            d0 = pg.evaluate(BLOCKS, 'Part Man')
            pg.click(f'{part} [data-act=em-fold]')
            H.settle(pg, 300)
            folded = pg.evaluate("(sel) => [...document.querySelectorAll(sel + ' .dci-em-block')].map(b => [b.classList.contains('dci-em-folded'), b.querySelectorAll('tr.dci-em-line').length])", part)
            pg.click(f'{part} [data-act=em-fold]')
            H.settle(pg, 300)
            pg.click(f'{part} [data-act=em-split]')
            H.settle(pg, 400)
            d1 = pg.evaluate(BLOCKS, 'Part Man')
            piano = [x for x in d1 if x['lines'][0]['role'] == 'piano'][0]
            pg.select_option(f'{part} .dci-em-block[data-block="{piano["key"]}"] [data-f=em-addev]', index=1)
            H.settle(pg, 400)
            d2 = pg.evaluate(BLOCKS, 'Part Man')
            piano2 = [x for x in d2 if x['lines'][0]['role'] == 'piano'][0]
            first = piano2['lines'][0]['line']
            pg.click(f'{part} tr.dci-em-line[data-line="{first}"] [data-f=em-tick] >> nth=0')
            H.settle(pg, 400)
            d3 = pg.evaluate(BLOCKS, 'Part Man')
            piano3 = [x for x in d3 if x['lines'][0]['role'] == 'piano'][0]
            join_btn = pg.evaluate("(sel) => !!document.querySelector(sel + ' [data-act=em-join]')", part)
            pg.click(f'{part} [data-act=em-join]')
            H.settle(pg, 400)
            d4 = pg.evaluate(BLOCKS, 'Part Man')
            print('D) geteilt:', d0[0]['head'], d0[0]['ev'], '| gefaltet:', folded, '| einzeln:', [(x['lines'][0]['role'], x['ev'], x['add']) for x in d1],
                  '| piano:', piano3['ev'], piano3['lines'][0]['ticks'], piano3['lines'][0]['n'], '| Knopf:', join_btn, '| zusammen:', [x['head'] for x in d4])
            results.append(d0[0]['head'].endswith('· 2 events One row each') and d0[0]['ev'] == ['① Recording all 4 tracks', '② Recording track 2']
                           and folded == [[True, 0]] and len(d1) == 2
                           and sorted((x['lines'][0]['role'], len(x['ev']), len(x['add'])) for x in d1) == [('electric guitar', 1, 1), ('piano', 1, 1)]
                           and piano3['ev'] == ['① Recording all 4 tracks', '② Recording track 2'] and piano3['lines'][0]['ticks'] == [True, True]
                           and piano3['lines'][0]['n'] == 2 and join_btn and len(d4) == 1)
            H.open_settings(pg, 'appearance')  # ([Z-SETTABS] 3.136.0) the matrix of an entry there
            pg.fill('[data-set=ev-shared]', '3')
            pg.press('[data-set=ev-shared]', 'Tab')
            H.settle(pg, 400)
            # E) electric guitar of Part Man out of ①
            e0 = pg.evaluate(BLOCKS, 'Part Man')
            g_line = [l for l in e0[0]['lines'] if l['role'] == 'electric guitar'][0]['line']
            pg.click(f'{part} tr.dci-em-line[data-line="{g_line}"] [data-f=em-tick] >> nth=0')
            H.settle(pg, 400)
            e1 = pg.evaluate(BLOCKS, 'Part Man')
            g1 = [l for l in e1[0]['lines'] if l['role'] == 'electric guitar'][0]
            print('E) electric guitar:', g1)
            results.append(g1['skip'] and g1['ticks'] == [False, False])
            # F) Multi Man one row each
            pg.click(f'{multi} [data-act=em-split]')
            H.settle(pg, 400)
            f0 = pg.evaluate(BLOCKS, 'Multi Man')
            fj = pg.evaluate("(sel) => !!document.querySelector(sel + ' [data-act=em-join]')", multi)
            print('F) einzeln:', [x['head'] for x in f0], '| Knopf:', fj)
            results.append(len(f0) == 3 and fj)
            # G) staged
            H.stage(pg)
            added = pg.evaluate(ADDED)
            names = {H.uid('dddddddd', i - 2990): n for n, _r, i, _t in JOIN_CREDITS}
            of = lambda n: [sorted(r['attrs']) for r in added if names.get(r['a']) == n or names.get(r['b']) == n]
            print('G) Multi Man:', len(of('Multi Man')), '| Part Man:', of('Part Man'), '| Solo Man:', of('Solo Man'))
            results.append(len(of('Multi Man')) == 12 and of('Part Man') == [['piano']] * 4
                           and sorted(of('Solo Man')) == [['electric guitar', 'guest']] * 4 + [['saxophone', 'solo']] * 4)
            print('Fehler:', errs)
            results.append(not errs)
            ctx.close()
        finally:
            H.ENTRIES_VIEW = 'legacy'
            H.discogs_release = orig
            b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


# a date of the pool dropped (dragstart, dragover, drop as events: Playwright's mouse carries no Shift)
DROP = """([src, dst, shift]) => { const s = document.querySelector(src); const d = document.querySelector(dst); if (!s || !d) return false;
  const dt = new DataTransfer(); s.dispatchEvent(new DragEvent('dragstart', { bubbles: true, dataTransfer: dt }));
  d.dispatchEvent(new DragEvent('dragover', { bubbles: true, cancelable: true, dataTransfer: dt, shiftKey: shift }));
  d.dispatchEvent(new DragEvent('drop', { bubbles: true, cancelable: true, dataTransfer: dt, shiftKey: shift }));
  s.dispatchEvent(new DragEvent('dragend', { bubbles: true, dataTransfer: dt })); return true; }"""
ADDED_D = """(() => MB.relationshipEditor.state.added.map((r) => ({ a: (r.entity0 || {}).gid, b: (r.entity1 || {}).gid,
  date: r.begin_date ? [r.begin_date.year, r.begin_date.month, r.begin_date.day].filter(Boolean).join('-') : '',
  attrs: ((r.attributes && r.attributes.__tree) || []).map((x) => x.typeName).sort() })))()"""


def case_dates():
    """Credits Importer 3.34.31 (E4, step 3 of Block AE; mockup version 3, board 4; collected item 139):
    dates in an entry's matrix.
    A) A date of the pool dropped onto the line of acoustic guitar (Multi Man): the line moves into the date's event – a second
       column ② with the date, acoustic guitar ticked there only (the instrument "wanders"); a message with ↶.
    B) ↶: acoustic guitar back in ①, one event again.
    C) The date dropped onto the head of ①: all three instruments get it – still one event, its head shows the date.
    D) A date typed into the head of Solo Man's ① ("2001-06-05"): its rows get it as a new date of the pool; the date of
       Multi Man's ① changed in its head ("2001-03-02"): the pool's date itself changes.
    E) ([3.78.0] Z-DND) A date dropped onto the head of Voc Man's block: both voices get it (they had none). A second date dropped
       there: they keep theirs and get a row each with the new one – a second event, ticked in ① and ②; ↶. With ⇧ Shift the second
       date replaces the first (one event).
    E2) (3.35.0) With one line of a block shown (⚙ "Lines … before ▸ n more": 1) a date dropped onto the block's head: all three
       instruments of Multi Man, also those behind "▸ 2 more" – ([3.78.0]) they keep their date (2001-03-02) and get the new one
       in an event of its own.
    F) Staged: Voc Man – lead and background vocals with the date joined (4)."""
    orig, rel = join_release()
    H.discogs_release = rel
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            H.ENTRIES_VIEW = 'matrix'
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 1500)
            chips = pg.evaluate("[...document.querySelectorAll('.dci-pchip-date')].map(c => [c.dataset.id, c.textContent.replace(/\\s+/g, ' ').trim()])")
            print('   Pool:', chips)
            d1, d2 = chips[0][0], chips[-1][0]
            multi = sec_sel(pg, 'Multi Man')
            a0 = pg.evaluate(BLOCKS, 'Multi Man')
            ac = [l for l in a0[0]['lines'] if l['role'] == 'acoustic guitar'][0]['line']
            pg.evaluate(DROP, [f'.dci-pchip-date[data-id="{d1}"]', f'{multi} tr.dci-em-line[data-line="{ac}"]', False])
            H.settle(pg, 500)
            a1 = pg.evaluate(BLOCKS, 'Multi Man')
            msg = pg.evaluate("[...document.querySelectorAll('[data-act=em-undo]')].map(x => x.closest('li, div, p').textContent.replace(/\\s+/g, ' ').trim())")
            print('A) Linie:', a1[0]['ev'], [(l['role'], l['ticks']) for l in a1[0]['lines']], '| Meldung:', msg)
            results.append(len(a1[0]['ev']) == 2 and [(l['role'], l['ticks']) for l in a1[0]['lines']] == [
                ('electric guitar', [True, False]), ('acoustic guitar', [False, True]), ('drums (drum set)', [True, False])] and len(msg) == 1)
            pg.click('[data-act=em-undo]')
            H.settle(pg, 500)
            a2 = pg.evaluate(BLOCKS, 'Multi Man')
            print('B) ↶:', a2[0]['ev'], [(l['role'], l['ticks']) for l in a2[0]['lines']])
            results.append(a2[0]['ev'] == ['① Recording all 4 tracks'] and all(l['ticks'] == [True] for l in a2[0]['lines']))
            pg.evaluate(DROP, [f'.dci-pchip-date[data-id="{d1}"]', f'{multi} th.dci-em-ev', False])
            H.settle(pg, 500)
            a3 = pg.evaluate(BLOCKS, 'Multi Man')
            v3 = pg.evaluate(H.EV_DATES, multi)
            print('C) Kopf:', a3[0]['ev'], v3, [(l['role'], l['ticks']) for l in a3[0]['lines']])
            results.append(len(a3[0]['ev']) == 1 and v3 and v3[0] != '' and all(l['ticks'] == [True] for l in a3[0]['lines']))
            # D) dates typed into the heads
            solo = sec_sel(pg, 'Solo Man')
            n_pool = len(chips)
            H.ev_date(pg, solo, '2001-06-05')
            H.settle(pg, 500)
            sv = pg.evaluate(H.EV_DATES, solo)
            chips2 = pg.evaluate("[...document.querySelectorAll('.dci-pchip-date')].map(c => [c.dataset.id, c.textContent.replace(/\\s+/g, ' ').trim()])")
            H.ev_date(pg, multi, '2001-03-02')
            H.settle(pg, 500)
            chips3 = pg.evaluate("[...document.querySelectorAll('.dci-pchip-date')].map(c => [c.dataset.id, c.textContent.replace(/\\s+/g, ' ').trim()])")
            mv = pg.evaluate(H.EV_DATES, multi)
            changed = [c for c in chips3 if c[0] == d1]
            print('D) Solo Man:', sv, '| Pool:', len(chips2), '| Multi Man:', mv, '| der Pool-Eintrag:', changed)
            results.append(sv == ['2001-06-05'] and len(chips2) == n_pool + 1 and mv == ['2001-03-02'] and changed and '2001-03-02' in changed[0][1])
            # E) ([3.78.0] Z-DND) onto the head of a block: set; a second date: kept, a new event; ↶; with ⇧ Shift: replaced
            voc = sec_sel(pg, 'Voc Man')
            pg.evaluate(DROP, [f'.dci-pchip-date[data-id="{d2}"]', f'{voc} .dci-em-bhead', False])
            H.settle(pg, 500)
            e0 = pg.evaluate(H.EV_DATES, voc)
            pg.evaluate(DROP, [f'.dci-pchip-date[data-id="{d1}"]', f'{voc} .dci-em-bhead', False])
            H.settle(pg, 500)
            e1 = pg.evaluate(BLOCKS, 'Voc Man')
            ev1 = pg.evaluate(H.EV_DATES, voc)
            msg1 = pg.evaluate("[...document.querySelectorAll('[data-act=em-undo]')].map(x => x.closest('li, div, p').textContent.replace(/\\s+/g, ' ').trim())")
            pg.click('[data-act=em-undo]')
            H.settle(pg, 500)
            ev2 = pg.evaluate(H.EV_DATES, voc)
            pg.evaluate(DROP, [f'.dci-pchip-date[data-id="{d1}"]', f'{voc} .dci-em-bhead', True])
            H.settle(pg, 500)
            ev3 = pg.evaluate(H.EV_DATES, voc)
            print('E) gesetzt:', e0, '| zweites Datum:', ev1, [(l['role'], l['ticks'], l['n']) for l in e1[0]['lines']], msg1, '| ↶:', ev2, '| mit ⇧:', ev3)
            results.append(e0 == ['2001-05'] and sorted(ev1) == ['2001-03-02', '2001-05'] and len(msg1) == 1 and 'their date stays' in msg1[0]
                           and [(l['role'], l['ticks'], l['n']) for l in e1[0]['lines']] == [('lead vocals', [True, True], 2), ('background vocals', [True, True], 2)]
                           and ev2 == ['2001-05'] and ev3 == ['2001-03-02'])
            # E2) (3.35.0) onto the head of a block whose lines are partly behind "▸ n more": all its lines ([3.312.0] the case with S833 off –
            # rules_off_cases.json: an unfolded entry shows all its lines with it)
            H.open_settings(pg, 'appearance')  # ([Z-SETTABS] 3.136.0) the matrix of an entry there
            pg.fill('[data-set=em-show]', '1')
            pg.press('[data-set=em-show]', 'Tab')
            H.settle(pg, 400)
            hidden = pg.evaluate("(sel) => document.querySelectorAll(sel + ' tr.dci-em-line').length", multi)
            pg.evaluate(DROP, [f'.dci-pchip-date[data-id="{d2}"]', f'{multi} .dci-em-bhead', False])
            H.settle(pg, 500)
            pg.fill('[data-set=em-show]', '8')
            pg.press('[data-set=em-show]', 'Tab')
            H.settle(pg, 400)
            e2 = pg.evaluate(BLOCKS, 'Multi Man')
            ev2 = pg.evaluate(H.EV_DATES, multi)
            print('E2) Kopf des Blocks, 1 Zeile gezeigt:', hidden, '| danach:', ev2, [(l['role'], l['ticks']) for l in e2[0]['lines']])
            results.append(hidden == 1 and sorted(ev2) == ['2001-03-02', '2001-05'] and all(l['ticks'] == [True, True] for l in e2[0]['lines']) and len(e2[0]['lines']) == 3)
            # F) staged
            H.stage(pg)
            added = pg.evaluate(ADDED_D)
            names = {H.uid('dddddddd', i - 2990): n for n, _r, i, _t in JOIN_CREDITS}
            vm = sorted((r['date'], tuple(r['attrs'])) for r in added if names.get(r['a']) == 'Voc Man' or names.get(r['b']) == 'Voc Man')
            print('F) Voc Man:', vm)
            dated = [x for x in vm if x[0]]
            results.append(len(vm) == 4 and len(dated) == 4 and all(x[1] == ('background vocals', 'lead vocals') and x[0] == '2001-3-2' for x in dated))
            print('Fehler:', errs)
            results.append(not errs)
            ctx.close()
        finally:
            H.ENTRIES_VIEW = 'legacy'
            H.discogs_release = orig
            b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


# the compact lines of an entry: per event (its head, its chips) or per role
CLINES = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
  if (!g) return null;
  return { wide: g.classList.contains('dci-em-entry'), compact: g.classList.contains('dci-em-centry'),
    by: (g.querySelector('[data-act=em-by][aria-pressed=true]') || {}).dataset ? (g.querySelector('[data-act=em-by][aria-pressed=true]') || { dataset: {} }).dataset.by : '',
    lines: [...g.querySelectorAll('.dci-em-cl')].map(l => ({ ev: l.dataset.emev || '', head: [...l.querySelectorAll('.dci-em-evn, .dci-cl-level, .dci-cl-date, .dci-cl-tracks')].slice(0, 4).map(x => x.textContent.trim()).join(' '),
      chips: [...l.querySelectorAll('.dci-em-chipname')].map(c => c.textContent.replace(/\\s+/g, ' ').trim()), skip: l.classList.contains('dci-em-skip') })) }; }"""


def case_compact():
    """Credits Importer 3.35.0 (E4, the last step of Block AE, milestone "Entries as a matrix"; mockup version 3, board 1): an entry
    compact as a matrix. A) ☰ compact: Multi Man – one line "① Recording no date all 4 tracks" with the chips electric guitar ·
    acoustic guitar ·
       drums (drum set) “drums”; Part Man – ① electric guitar, ② (track 2) piano.
    B) The piano chip dragged onto the line of ① with ⇧ Shift ([3.78.0] Z-DND; without it the role is in both): piano moves there –
       one line ① with both (in the order of the source); ② is gone ([Z-EVCOL] 3.103.0: it stays, empty, until taken away with ✕).
    C) ✕ on acoustic guitar (Multi Man): out of ① – "Taken out: acoustic guitar".
    D) "by role" for Solo Man: a line per role with its events.
    E) ▸ in the head of Multi Man: its full matrix here; ▾ compact again; a chip clicked: the full matrix, at its line.
    F) ⚙ Settings → Staging "An entry, compact, at first: by role": every entry by role (Solo Man as chosen).
    G) The summary says how many relationships a row per instrument would be (joined)."""
    orig, rel = join_release()
    H.discogs_release = rel
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            H.ENTRIES_VIEW = 'matrix'
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 1500)
            summ = pg.evaluate("(document.querySelector('[data-el=sum-joined]') || { textContent: '' }).textContent.trim()")
            pg.click('.dci-head [data-act=view-toggle]')
            H.settle(pg, 600)
            a_multi = pg.evaluate(CLINES, 'Multi Man')
            a_part = pg.evaluate(CLINES, 'Part Man')
            print('A) Multi Man:', a_multi, '| Part Man:', [(l['head'], l['chips']) for l in a_part['lines']])
            results.append(a_multi['compact'] and not a_multi['wide'] and a_multi['by'] == 'event'
                           and [(l['head'], l['chips']) for l in a_multi['lines']] == [('① Recording no date all 4 tracks', ['electric guitar', 'acoustic guitar', 'drums (drum set) “drums”'])]
                           and [(l['head'], l['chips']) for l in a_part['lines']] == [('① Recording no date all 4 tracks', ['electric guitar']), ('② Recording no date track 2', ['piano'])])
            part = sec_sel(pg, 'Part Man')
            ev1, ev2 = a_part['lines'][0]['ev'], a_part['lines'][1]['ev']
            pg.evaluate(DROP, [f'{part} .dci-em-cl[data-emev="{ev2}"] .dci-em-chip', f'{part} .dci-em-cl[data-emev="{ev1}"]', True])
            H.settle(pg, 500)
            b_part = pg.evaluate(CLINES, 'Part Man')
            print('B) gezogen:', [(l['head'], l['chips']) for l in b_part['lines']])
            # ([Z-EVCOL] 3.103.0) the event left empty stays (grey, ✕) until taken away
            results.append([(l['head'], l['chips']) for l in b_part['lines']][0] == ('① Recording no date all 4 tracks', ['piano', 'electric guitar'])
                           and len(b_part['lines']) == 2 and b_part['lines'][1]['chips'] == [] and b_part['lines'][1]['head'].startswith('②'))
            multi = sec_sel(pg, 'Multi Man')
            pg.click(f'{multi} .dci-em-chip:has-text("acoustic guitar") [data-act=em-chipout]')
            H.settle(pg, 500)
            c_multi = pg.evaluate(CLINES, 'Multi Man')
            print('C) ✕:', [(l['head'], l['chips'], l['skip']) for l in c_multi['lines']])
            results.append([(l['chips'], l['skip']) for l in c_multi['lines']] == [(['electric guitar', 'drums (drum set) “drums”'], False), (['acoustic guitar'], True)])
            solo = sec_sel(pg, 'Solo Man')
            pg.click(f'{solo} [data-act=em-by][data-by=role]')
            H.settle(pg, 400)
            d_solo = pg.evaluate(CLINES, 'Solo Man')
            print('D) by role:', d_solo['by'], [(l['chips'], l['head']) for l in d_solo['lines']])
            results.append(d_solo['by'] == 'role' and [l['chips'] for l in d_solo['lines']] == [['electric guitar'], ['saxophone · solo']])
            pg.click(f'{multi} [data-act=em-wide]')
            H.settle(pg, 400)
            e1 = pg.evaluate(CLINES, 'Multi Man')
            e1b = pg.evaluate(BLOCKS, 'Multi Man')
            pg.click(f'{multi} [data-act=em-wide]')
            H.settle(pg, 400)
            e2 = pg.evaluate(CLINES, 'Multi Man')
            pg.click(f'{multi} .dci-em-chip:has-text("drums") [data-act=em-chip]')
            H.settle(pg, 400)
            e3 = pg.evaluate(CLINES, 'Multi Man')
            flash = pg.evaluate("(sel) => !!document.querySelector(sel + ' tr.dci-em-line.dci-flash')", multi)
            print('E) ▸:', e1['wide'], len(e1b or []), '| ▾:', e2['compact'], '| Chip:', e3['wide'], flash)
            results.append(e1['wide'] and len(e1b) == 1 and e2['compact'] and e3['wide'] and flash)
            H.open_settings(pg, 'appearance')  # ([Z-SETTABS] 3.136.0) the matrix of an entry there
            pg.click('.dci-set-pane [data-act=em-by-default][data-by=role]')
            H.settle(pg, 400)
            f_part = pg.evaluate(CLINES, 'Part Man')
            stored = pg.evaluate("localStorage.getItem('dci-em-by')")
            pg.click('.dci-set-pane [data-act=em-by-default][data-by=event]')
            H.settle(pg, 300)
            print('F) Standard by role:', f_part['by'], stored, '| G) Summe:', summ)
            # ((3.213.0, S429) 34: the link of track 1 with its work gets the matrix's performance date before "Apply" – one edit more)
            results.append(f_part['by'] == 'role' and stored == '"role"' and 'a relationship per instrument would be 34' in summ)
            print('Fehler:', errs)
            results.append(not errs)
            ctx.close()
        finally:
            H.ENTRIES_VIEW = 'legacy'
            H.discogs_release = orig
            b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_restage():
    """Credits Importer 3.35.0 (fixes after a review of Block AE): what was staged follows when the joining changes.
    A) Staged: Multi Man – 4 joined relationships (electric guitar, acoustic guitar, drums).
    B) "One row each", staged again: the joined ones taken out, a relationship per instrument (12).
    C) "Join in one block", staged again: the singles taken out, joined again (4).
    D) A joined relationship changed in the relationship editor itself (an artist credit), then a role credit typed: staged –
       from 3.83.0 (S124) the changed one is replaced too and a message names it: four anew, nothing twice (until 3.82.0 the changed
       one stayed as it was, its rows not staged again)."""
    orig, rel = join_release()
    H.discogs_release = rel
    results = []
    names = {H.uid('dddddddd', i - 2990): n for n, _r, i, _t in JOIN_CREDITS}
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            H.ENTRIES_VIEW = 'matrix'
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 1500)
            multi_of = lambda: [r for r in pg.evaluate(ADDED) if names.get(r['a']) == 'Multi Man' or names.get(r['b']) == 'Multi Man']
            H.stage(pg)
            a = multi_of()
            print('A)', len(a), sorted(set(tuple(sorted(r['attrs'])) for r in a)))
            results.append(len(a) == 4 and all(len(r['attrs']) == 3 for r in a))
            multi = sec_sel(pg, 'Multi Man')
            pg.click(f'{multi} [data-act=em-split]')
            H.settle(pg, 400)
            H.stage(pg)
            bb = multi_of()
            print('B) einzeln:', len(bb), sorted(set(tuple(sorted(r['attrs'])) for r in bb)))
            results.append(len(bb) == 12 and all(len(r['attrs']) == 1 for r in bb))
            # (the foot of the entry may lie below the footer of the dashboard: a click by script)
            pg.evaluate("(sel) => document.querySelector(sel + ' [data-act=em-join]').click()", multi)
            H.settle(pg, 400)
            H.stage(pg)
            c = multi_of()
            print('C) zusammen:', len(c), sorted(set(tuple(sorted(r['attrs'])) for r in c)))
            results.append(len(c) == 4 and all(len(r['attrs']) == 3 for r in c))
            # D) one of them changed in the editor itself
            edited = pg.evaluate("""(gid) => { const re = MB.relationshipEditor; const st = re.state.added.find(r => (r.entity0 || {}).gid === gid || (r.entity1 || {}).gid === gid);
              const changed = { ...st, entity1_credit: 'M. Man', entity0_credit: st.entity0_credit };
              re.dispatch({ type: 'update-relationship-state', sourceEntity: st.entity1, oldRelationshipState: st, newRelationshipState: changed }); return st.id; }""", H.uid('dddddddd', 3071 - 2990))
            line = pg.evaluate("""(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Multi Man');
              const tr = [...g.querySelectorAll('tr.dci-em-line')].find(t => ((t.querySelector('[data-f=em-primary]') || {}).value || '') === 'electric guitar'); return tr ? tr.dataset.line : null; })()""")
            pg.fill(f'{multi} tr.dci-em-line[data-line="{line}"] [data-f=em-credit]', 'lead')
            pg.press(f'{multi} tr.dci-em-line[data-line="{line}"] [data-f=em-credit]', 'Tab')
            H.settle(pg, 400)
            H.stage(pg)
            d = multi_of()
            kept = [r for r in d if r['id'] == edited]
            fresh = [r for r in d if r['id'] != edited]
            print('D) geändert behalten:', len(kept), kept[0]['attrs'] if kept else None, '| neu:', len(fresh), sorted(set(tuple(sorted(r['attrs'])) for r in fresh)))
            # (3.83.0, S124) the changed one is replaced too – by what the dashboard has now – and named (until 3.82.0 it stayed)
            said = pg.evaluate("[...document.querySelectorAll('.dci-msg')].some(m => /replaced by what the dashboard has now/.test(m.textContent))")
            results.append(len(kept) == 0 and len(fresh) == 4 and all('electric guitar [lead]' in r['attrs'] for r in fresh) and said)
            print('Fehler:', errs)
            results.append(not errs)
            ctx.close()
        finally:
            H.ENTRIES_VIEW = 'legacy'
            H.discogs_release = orig
            b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


# a line dragged by its ⠿ onto another line: before it (upper half) or after it (lower half)
DROP_AT = """([src, dst, after]) => { const s = document.querySelector(src); const d = document.querySelector(dst); if (!s || !d) return false;
  const box = d.getBoundingClientRect(); const y = after ? box.bottom - 2 : box.top + 2; const x = box.left + 20;
  const dt = new DataTransfer(); s.dispatchEvent(new DragEvent('dragstart', { bubbles: true, dataTransfer: dt }));
  d.dispatchEvent(new DragEvent('dragover', { bubbles: true, cancelable: true, dataTransfer: dt, clientX: x, clientY: y }));
  const mark = d.classList.contains('dci-dm-over') ? (d.classList.contains('dci-em-after') ? 'after' : 'before') : '';
  d.dispatchEvent(new DragEvent('drop', { bubbles: true, cancelable: true, dataTransfer: dt, clientX: x, clientY: y }));
  s.dispatchEvent(new DragEvent('dragend', { bubbles: true, dataTransfer: dt })); return mark; }"""


def case_order():
    """Credits Importer 3.35.3 (AE-2): the lines
    of a block in another order.
    A) Multi Man: ⠿ at each line of its block (electric guitar · acoustic guitar · drums); drums dragged onto the upper half of
       electric guitar – the mark above it, drums first.
    B) Electric guitar dropped onto the lower half of acoustic guitar – the mark below it: drums · acoustic guitar · electric
       guitar.
    C) Alt+↑ on ⠿ of electric guitar: one place up (drums · electric guitar · acoustic guitar), ⠿ keeps the focus.
    D) A line of another entry (Voc Man) dropped onto Multi Man's lines: nothing (not a place for it, no mark). Solo Man: ⠿ at
       both lines of its block; after "One row each" each line is a block of its own – no ⠿.
    E) ☰ compact: the chips in the new order.
    F) Staged: Multi Man – one relationship per recording with all three instruments, as before (4).
    G) The page loaded again (a new import): the order of the source again (3.36.0: as long as the release is not remembered –
       ⚙ Settings → Cache, off by default)."""
    H.REMEMBER = False
    orig, rel = join_release()
    H.discogs_release = rel
    results = []
    roles = lambda bl: [l['role'] for l in bl[0]['lines']] if bl else None
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            H.ENTRIES_VIEW = 'matrix'
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 1500)
            multi = sec_sel(pg, 'Multi Man')
            a0 = pg.evaluate(BLOCKS, 'Multi Man')
            grips = pg.evaluate("(sel) => document.querySelectorAll(sel + ' tr.dci-em-line .dci-em-grip').length", multi)
            ids = {l['role']: l['line'] for l in a0[0]['lines']}
            mark_a = pg.evaluate(DROP_AT, [f'{multi} tr.dci-em-line[data-line="{ids["drums (drum set)"]}"] .dci-em-grip', f'{multi} tr.dci-em-line[data-line="{ids["electric guitar"]}"]', False])
            H.settle(pg, 400)
            a1 = pg.evaluate(BLOCKS, 'Multi Man')
            print('A) vorher:', roles(a0), '| ⠿:', grips, '| Marke:', mark_a, '| nachher:', roles(a1))
            results.append(roles(a0) == ['electric guitar', 'acoustic guitar', 'drums (drum set)'] and grips == 3 and mark_a == 'before'
                           and roles(a1) == ['drums (drum set)', 'electric guitar', 'acoustic guitar'])
            mark_b = pg.evaluate(DROP_AT, [f'{multi} tr.dci-em-line[data-line="{ids["electric guitar"]}"] .dci-em-grip', f'{multi} tr.dci-em-line[data-line="{ids["acoustic guitar"]}"]', True])
            H.settle(pg, 400)
            b1 = pg.evaluate(BLOCKS, 'Multi Man')
            print('B) Marke:', mark_b, '| nachher:', roles(b1))
            results.append(mark_b == 'after' and roles(b1) == ['drums (drum set)', 'acoustic guitar', 'electric guitar'])
            pg.focus(f'{multi} tr.dci-em-line[data-line="{ids["electric guitar"]}"] .dci-em-grip')
            pg.keyboard.press('Alt+ArrowUp')
            H.settle(pg, 400)
            c1 = pg.evaluate(BLOCKS, 'Multi Man')
            focus = pg.evaluate("(() => { const a = document.activeElement; return a && a.classList.contains('dci-em-grip') ? a.dataset.id : ''; })()")
            print('C) Alt+↑:', roles(c1), '| Fokus:', focus == ids['electric guitar'])
            results.append(roles(c1) == ['drums (drum set)', 'electric guitar', 'acoustic guitar'] and focus == ids['electric guitar'])
            voc = sec_sel(pg, 'Voc Man')
            v0 = pg.evaluate(BLOCKS, 'Voc Man')
            mark_d = pg.evaluate(DROP_AT, [f'{voc} tr.dci-em-line .dci-em-grip', f'{multi} tr.dci-em-line[data-line="{ids["drums (drum set)"]}"]', False])
            H.settle(pg, 400)
            d1 = pg.evaluate(BLOCKS, 'Multi Man')
            d_voc = pg.evaluate(BLOCKS, 'Voc Man')
            solo = sec_sel(pg, 'Solo Man')
            grips_of = "(sel) => [...document.querySelectorAll(sel + ' .dci-em-block')].map(b => b.querySelectorAll('.dci-em-grip').length)"
            solo_joined = pg.evaluate(grips_of, solo)
            pg.click(f'{solo} [data-act=em-split]')
            H.settle(pg, 400)
            solo_grips = [solo_joined, pg.evaluate(grips_of, solo)]
            print('D) andere Zeile:', mark_d, roles(d1), roles(d_voc), '| Solo Man ⠿ je Block:', solo_grips)
            results.append(mark_d == '' and roles(d1) == roles(c1) and roles(d_voc) == roles(v0) and solo_grips == [[2], [0, 0]])
            pg.click('.dci-head [data-act=view-toggle]')
            H.settle(pg, 500)
            e1 = pg.evaluate(CLINES, 'Multi Man')
            pg.click('.dci-head [data-act=view-toggle]')
            H.settle(pg, 500)
            print('E) kompakt:', [l['chips'] for l in e1['lines']])
            results.append([l['chips'] for l in e1['lines']] == [['drums (drum set) “drums”', 'electric guitar', 'acoustic guitar']])
            H.stage(pg)
            added = pg.evaluate(ADDED)
            names = {H.uid('dddddddd', i - 2990): n for n, _r, i, _t in JOIN_CREDITS}
            of = lambda n: [sorted(r['attrs']) for r in added if names.get(r['a']) == n or names.get(r['b']) == n]
            print('F) Multi Man:', of('Multi Man'))
            results.append(of('Multi Man') == [['acoustic guitar', 'drums (drum set) [drums]', 'electric guitar']] * 4)
            pg.reload()
            pg.add_script_tag(content=H.MAIN)
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 1500)
            g1 = pg.evaluate(BLOCKS, 'Multi Man')
            print('G) neu geladen:', roles(g1))
            results.append(roles(g1) == ['electric guitar', 'acoustic guitar', 'drums (drum set)'])
            print('Fehler:', errs)
            results.append(not errs)
            ctx.close()
        finally:
            H.ENTRIES_VIEW = 'legacy'
            H.discogs_release = orig
            b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


# an opened event: level, date, pool, tracks
EVEDIT = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
  const ed = g && g.querySelector('.dci-em-evedit'); if (!ed) return null;
  return { title: ed.querySelector('strong').textContent.trim(), levels: [...ed.querySelectorAll('[data-act=em-evlevel]')].map(b => b.textContent.trim() + (b.getAttribute('aria-pressed') === 'true' ? '*' : '')),
    date: (b => (b ? (() => { const v = (k) => (b.querySelector('[data-f=ed-' + k + ']') || {}).value || ''; const bb = [v('by'), v('bm'), v('bd')].filter(Boolean).join('-');
      const ee = [v('ey'), v('em'), v('ed')].filter(Boolean).join('-'); return bb + (ee && ee !== bb ? ' – ' + ee : ''); })() : undefined))(ed.querySelector('[data-evdate]')), pool: [...ed.querySelectorAll('.dci-em-evpool')].map(b => b.textContent.trim() + (b.getAttribute('aria-pressed') === 'true' ? '*' : '')),
    tracks: [...ed.querySelectorAll('[data-f=em-evtrack]')].filter(c => c.checked).map(c => Number(c.dataset.i)), n: ed.querySelectorAll('[data-f=em-evtrack]').length,
    open: [...g.querySelectorAll('th.dci-em-ev.dci-em-evopen')].map(h => { const c = h.cloneNode(true); c.querySelectorAll('button.dci-em-evdate, .dci-em-evdatebox').forEach(x => x.remove());
      return c.textContent.replace(/\\s+/g, ' ').replace('▾', '').trim(); }) }; }"""


def case_evhead():
    """Credits Importer 3.35.4 (AE-3, on roles MusicBrainz has not on the new level): an event opened below its block.
    A) Part Man: ▸ in the head of ② (piano, track 2) opens it – "Event ② – … all its rows (1)", the levels of its types
       (here Recording only – the test's MusicBrainz has instruments on recordings only – and [3.44.0] Skip), the date field, the dates of the
       pool, the tracks with track 2 ticked; the head marked.
    B) Track 3 ticked: ② on tracks 2–3, still open, the focus on the box; both boxes taken off one after the other – the last
       one stays with a message (an event needs a track) – since 3.324.0 (S910) none ticked, a draft as "None": the event keeps track 3, no message.
    C) "All": piano on all 4 tracks – the same event as electric guitar (①): one event, the opened one follows (2 rows).
    D) A date typed ("2024-03"): both rows have it, a date of the pool; "no date": without; the date of the pool chosen: with it.
    E) Level Man ("Producer" on the recordings ①, "Mastered By" on the release ②): ① to Release – the producer joins
       mastering's event (one event, 2 rows, the opened event follows); back to Recording – the producer moves (all tracks),
       mastering stays with the note "Mastered By stays on the level Release: MusicBrainz has no “mastering” on the level
       Recording"; "ok" takes the note away.
    F) ✕ in the opened event closes it.
    G) Staged: Part Man – piano and electric guitar together on the 4 recordings with the date 2024-03."""
    orig, rel0 = join_release()
    extra = [('Level Man', 'Producer', 3075, ''), ('Level Man', 'Mastered By', 3075, '')]
    H.ARTISTS[3075] = (H.uid('dddddddd', 3075 - 2990), 'Level Man')

    def rel():
        d = rel0()
        d['extraartists'] += [{'name': n, 'anv': '', 'role': r, 'tracks': t, 'id': i, 'join': ''} for n, r, i, t in extra]
        return d
    H.discogs_release = rel
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            H.ENTRIES_VIEW = 'matrix'
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 1500)
            part = sec_sel(pg, 'Part Man')
            p0 = pg.evaluate(BLOCKS, 'Part Man')
            pg.click(f'{part} th.dci-em-ev >> nth=1 >> [data-act=em-evopen]')
            H.settle(pg, 400)
            a1 = pg.evaluate(EVEDIT, 'Part Man')
            print('A) vorher:', p0[0]['ev'] if p0 else None, '| offen:', a1)
            results.append(bool(a1) and a1['title'] == 'Event ② – what you set here goes for all its rows (1)' and a1['levels'] == ['Recording*', 'Skip']
                           and a1['date'] == '' and a1['tracks'] == [1] and a1['n'] == 4 and a1['open'] == ['② Recording track 2'])
            pg.click(f'{part} .dci-em-evedit [data-f=em-evtrack][data-i="2"]')
            H.settle(pg, 400)
            b1 = pg.evaluate(EVEDIT, 'Part Man')
            focus = pg.evaluate("(() => { const a = document.activeElement; return a && a.dataset ? a.dataset.f + ':' + a.dataset.i : ''; })()")
            pg.click(f'{part} .dci-em-evedit [data-f=em-evtrack][data-i="1"]')
            H.settle(pg, 400)
            pg.click(f'{part} .dci-em-evedit [data-f=em-evtrack][data-i="2"]')
            H.settle(pg, 400)
            b2 = pg.evaluate(EVEDIT, 'Part Man')
            msg = pg.evaluate("[...document.querySelectorAll('.dci-msg')].map(m => m.textContent).join(' | ')")
            print('B) Track 3:', b1['tracks'] if b1 else None, '| Fokus:', focus, '| letzter:', b2['tracks'] if b2 else None, '| Meldung:', 'at least one track' in msg)
            results.append(bool(b1) and b1['tracks'] == [1, 2] and focus == 'em-evtrack:2' and bool(b2) and b2['tracks'] == [] and b2['open'] == ['② Recording track 3']
                           and 'at least one track' not in msg)
            pg.click(f'{part} .dci-em-evedit [data-act=em-evall]')
            H.settle(pg, 400)
            c1 = pg.evaluate(EVEDIT, 'Part Man')
            c1b = pg.evaluate(BLOCKS, 'Part Man')
            print('C) alle:', c1, '| Ereignisse:', c1b[0]['ev'] if c1b else None)
            results.append(bool(c1) and c1['title'].endswith('(2)') and c1['tracks'] == [0, 1, 2, 3] and c1b[0]['ev'] == ['① Recording all 4 tracks'])
            H.ev_date(pg, part, '2024-03', inline=True)
            H.settle(pg, 500)
            d1 = pg.evaluate(EVEDIT, 'Part Man')
            pg.click(f'{part} .dci-em-evedit [data-act=em-evpool][data-id=""]')
            H.settle(pg, 400)
            d2 = pg.evaluate(EVEDIT, 'Part Man')
            pg.click(f'{part} .dci-em-evedit .dci-em-evpool:has-text("2024-03")')
            H.settle(pg, 400)
            d3 = pg.evaluate(EVEDIT, 'Part Man')
            print('D) Datum:', d1['date'] if d1 else None, d1['pool'] if d1 else None, '| ohne:', d2['date'] if d2 else None, '| Pool:', d3['date'] if d3 else None, d3['pool'] if d3 else None)
            results.append(bool(d1) and d1['date'] == '2024-03' and any(x.endswith('*') for x in d1['pool']) and bool(d2) and d2['date'] == ''
                           and bool(d3) and d3['date'] == '2024-03' and d3['title'].endswith('(2)'))
            lvl = sec_sel(pg, 'Level Man')
            e0 = pg.evaluate(BLOCKS, 'Level Man')
            pg.click(f'{lvl} th.dci-em-ev >> nth=0 >> [data-act=em-evopen]')
            H.settle(pg, 400)
            e1 = pg.evaluate(EVEDIT, 'Level Man')
            pg.click(f'{lvl} .dci-em-evedit [data-act=em-evlevel][data-level=release]')
            H.settle(pg, 400)
            e2 = pg.evaluate(EVEDIT, 'Level Man')
            e2b = pg.evaluate(BLOCKS, 'Level Man')
            pg.click(f'{lvl} .dci-em-evedit [data-act=em-evlevel][data-level=recording]')
            H.settle(pg, 400)
            e3 = pg.evaluate(EVEDIT, 'Level Man')
            kept = pg.evaluate("(sel) => [...document.querySelectorAll(sel + ' .dci-em-kept')].map(k => k.textContent.replace(/\\s+/g, ' ').trim())", lvl)
            pg.click(f'{lvl} [data-act=em-keptok]')
            H.settle(pg, 300)
            kept2 = pg.evaluate("(sel) => document.querySelectorAll(sel + ' .dci-em-kept').length", lvl)
            print('E) vorher:', e0[0]['ev'] if e0 else None, '| offen:', e1, '| Release:', e2, e2b[0]['ev'] if e2b else None,
                  '| zurück:', e3, '| Hinweis:', kept, kept2)
            results.append(bool(e1) and e1['title'].endswith('(1)') and e1['levels'] == ['Recording*', 'Release', 'Skip']
                           and bool(e2) and e2['title'].endswith('(2)') and e2['levels'] == ['Recording', 'Release*', 'Skip'] and e2b[0]['ev'] == ['① Release']
                           and bool(e3) and e3['levels'] == ['Recording*', 'Release', 'Skip'] and e3['tracks'] == [0, 1, 2, 3] and e3['title'].endswith('(1)')
                           and kept == ['Mastered By stays on the level Release: MusicBrainz has no “mastering” on the level Recording ok'] and kept2 == 0)
            pg.click(f'{lvl} .dci-em-evedit [data-act=em-evopen]')
            H.settle(pg, 300)
            f1 = pg.evaluate(EVEDIT, 'Level Man')
            print('F) zu:', f1)
            results.append(f1 is None)
            H.stage(pg)
            added = pg.evaluate(ADDED_D)
            pm = H.uid('dddddddd', 3074 - 2990)
            mine = sorted((r['date'], tuple(r['attrs'])) for r in added if pm in (r['a'], r['b']))
            print('G) Part Man:', mine)
            results.append(mine == [('2024-3', ('electric guitar', 'piano'))] * 4)
            print('Fehler:', errs)
            results.append(not errs)
            ctx.close()
        finally:
            H.ENTRIES_VIEW = 'legacy'
            H.discogs_release = orig
            b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_evdatefields():
    """Credits Importer 3.42.1 (collected item Z-EDM; Q-db): the date in the head of an event of an entry's matrix as MusicBrainz
    has it. Solo Man's ① (no date):
    A) The head shows "no date" as a button (until 3.42.0 a text field); clicked: below it the fields Begin and End (year, month,
       day) and "ended", "⇣" (the begin into the end), "Apply", "no date", ✕.
    B) Begin 2001-03-02, End 2001-03-20, Apply: the head shows "2001-03-02 – 2001-03-20" ((3.242.0, S610) short as the pool's chip:
       "2001-03-02/20"), the rows have the date (a new date of the pool); opened again: the fields hold it.
    C) Month 13: "Apply" says what is wrong, nothing changes. "2004-05-06 – 2004-05-09" pasted into the year of Begin: the fields of
       begin and end filled. ✕ closes the fields.
    D) "no date": the event without a date again.
    E) (3.42.8, review) Another entry's event below (its fields there) shows nothing typed in Solo Man's head – the events share their
       key; an error in the fields below opens no second box in the head."""
    orig, rel = join_release()
    H.discogs_release = rel
    BOX = """(sel) => { const b = document.querySelector(sel + ' th.dci-em-ev [data-evdate]'); if (!b) return null; const v = (k) => (b.querySelector('[data-f=ed-' + k + ']') || {}).value;
      return { f: ['by', 'bm', 'bd', 'ey', 'em', 'ed'].map(v), ended: !!b.querySelector('[data-f=ed-ended]'), btns: [...b.querySelectorAll('button')].map(x => x.dataset.act),
        err: (b.querySelector('[data-el=evdate-error]') || {}).textContent || '' }; }"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            H.ENTRIES_VIEW = 'matrix'
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 1200)
            solo = sec_sel(pg, 'Solo Man')
            btn = f'{solo} th.dci-em-ev button.dci-em-evdate'
            a0 = [pg.evaluate("(s) => document.querySelector(s).textContent.trim()", btn), pg.evaluate(BOX, solo)]
            pg.click(btn); H.settle(pg, 250)
            a1 = [pg.evaluate("(s) => document.querySelector(s).getAttribute('aria-expanded')", btn), pg.evaluate(BOX, solo)]
            print('A)', a0, a1)
            results.append(a0 == ['no date', None] and a1[0] == 'true' and a1[1] and a1[1]['f'] == [''] * 6 and a1[1]['ended']
                           and a1[1]['btns'] == ['ed-copy', 'em-evdate-apply', 'em-evdate-clear', 'em-evdate-open'])
            # "⇣" copies the begin into the end
            pg.fill(f'{solo} th.dci-em-ev [data-evdate] [data-f=ed-by]', '1999')
            pg.click(f'{solo} th.dci-em-ev [data-evdate] [data-act=ed-copy]'); H.settle(pg, 150)
            results.append(pg.evaluate(BOX, solo)['f'][3] == '1999')
            box = f'{solo} th.dci-em-ev [data-evdate]'
            for k, v in (('by', '2001'), ('bm', '03'), ('bd', '02'), ('ey', '2001'), ('em', '03'), ('ed', '20')):
                pg.fill(f'{box} [data-f=ed-{k}]', v)
            pg.click(f'{box} [data-act=em-evdate-apply]'); H.settle(pg, 400)
            b0 = [pg.evaluate(H.EV_DATES, solo), pg.evaluate(BOX, solo), pg.evaluate("[...document.querySelectorAll('.dci-pchip-date')].map(c => __chipText(c).replace(/\\s+/g, ' ').trim()).filter(t => /2001-03-02( – 2001-03-|\\/)20/.test(t)).length")]  # (3.239.0, S593: in a pool's chip "2001-03-02/20")
            pg.click(btn); H.settle(pg, 250)
            b1 = pg.evaluate(BOX, solo)
            print('B)', b0, b1)
            results.append(b0[0] == ['2001-03-02/20'] and b0[1] is None and b0[2] == 1 and b1 and b1['f'] == ['2001', '03', '02', '2001', '03', '20'])
            pg.fill(f'{box} [data-f=ed-bm]', '13')
            pg.click(f'{box} [data-act=em-evdate-apply]'); H.settle(pg, 300)
            c0 = [pg.evaluate(BOX, solo), pg.evaluate(H.EV_DATES, solo)]
            pg.evaluate("""([sel, text]) => { const el = document.querySelector(sel); const dt = new DataTransfer(); dt.setData('text', text);
              el.dispatchEvent(new ClipboardEvent('paste', { clipboardData: dt, bubbles: true, cancelable: true })); }""", [f'{box} [data-f=ed-by]', '2004-05-06 – 2004-05-09'])
            H.settle(pg, 200)
            c1 = pg.evaluate(BOX, solo)
            pg.click(f'{box} [data-act=em-evdate-open]'); H.settle(pg, 250)
            c2 = pg.evaluate(BOX, solo)
            print('C)', c0, '| eingefügt:', c1 and c1['f'], '| ✕:', c2)
            results.append(c0[0] and c0[0]['err'] and c0[1] == ['2001-03-02/20'] and c1 and c1['f'] == ['2004', '05', '06', '2004', '05', '09'] and c2 is None)
            pg.click(btn); H.settle(pg, 250)
            pg.click(f'{box} [data-act=em-evdate-clear]'); H.settle(pg, 400)
            d0 = pg.evaluate(H.EV_DATES, solo)
            print('D)', d0)
            results.append(d0 == [''])
            # E) (3.42.8, review) what was typed in one entry's box is no other entry's: Multi Man's ① opened below (its fields there), an
            # error in Solo Man's head; an error in the fields below opens no second box in the head
            multi = sec_sel(pg, 'Multi Man')
            pg.click(f'{multi} th.dci-em-ev >> nth=0 >> [data-act=em-evopen]'); H.settle(pg, 300)
            pg.click(btn); H.settle(pg, 250)
            pg.fill(f'{box} [data-f=ed-by]', '2001')
            pg.fill(f'{box} [data-f=ed-bm]', '13')
            pg.click(f'{box} [data-act=em-evdate-apply]'); H.settle(pg, 300)
            INL = """(sel) => { const b = document.querySelector(sel + ' .dci-em-evdatebox-inline'); return b ? { by: b.querySelector('[data-f=ed-by]').value, err: (b.querySelector('[data-el=evdate-error]') || {}).textContent || '' } : null; }"""
            e0 = [pg.evaluate(BOX, solo), pg.evaluate(INL, multi)]
            pg.fill(f'{multi} .dci-em-evdatebox-inline [data-f=ed-by]', '2001')
            pg.fill(f'{multi} .dci-em-evdatebox-inline [data-f=ed-bm]', '14')
            pg.click(f'{multi} .dci-em-evdatebox-inline [data-act=em-evdate-apply]'); H.settle(pg, 300)
            e1 = [pg.evaluate(INL, multi), pg.evaluate("(sel) => document.querySelectorAll(sel + ' [data-evdate]').length", multi), pg.evaluate(BOX, multi)]
            print('E) Solo Man (Kopf):', e0[0] and e0[0]['err'], '| Multi Man unten:', e0[1], '| Fehler unten:', e1)
            results.append(e0[0] and e0[0]['err'] and e0[1] == {'by': '', 'err': ''} and e1[0] and e1[0]['err'] and e1[0]['by'] == '2001' and e1[1] == 1 and e1[2] is None)
            # F) (3.43.3, full review P4) "from 2015 to ????" pasted into the year of Begin ticks "ended" (it was skipped); a begin-only date
            # with "ended" is not the pool's entry of the same year without it (the pool entry was reused, its "ended" taken)
            pg.evaluate("""([sel, text]) => { const el = document.querySelector(sel); const dt = new DataTransfer(); dt.setData('text', text);
              el.dispatchEvent(new ClipboardEvent('paste', { clipboardData: dt, bubbles: true, cancelable: true })); }""", [f'{box} [data-f=ed-by]', 'from 2015 to ????'])
            H.settle(pg, 200)
            f0 = pg.evaluate(f"(() => {{ const b = document.querySelector('{box}'); return [b.querySelector('[data-f=ed-by]').value, b.querySelector('[data-f=ed-ended]').checked]; }})()")
            for k, v in (('by', '1998'), ('bm', ''), ('bd', ''), ('ey', ''), ('em', ''), ('ed', '')):
                pg.fill(f'{box} [data-f=ed-{k}]', v)
            pg.evaluate(f"document.querySelector('{box} [data-f=ed-ended]').checked = false")
            pg.click(f'{box} [data-act=em-evdate-apply]'); H.settle(pg, 400)
            pg.fill(f'{multi} .dci-em-evdatebox-inline [data-f=ed-by]', '1998')
            pg.fill(f'{multi} .dci-em-evdatebox-inline [data-f=ed-bm]', '')
            pg.evaluate(f"document.querySelector('{multi} .dci-em-evdatebox-inline [data-f=ed-ended]').checked = true")
            pg.click(f'{multi} .dci-em-evdatebox-inline [data-act=em-evdate-apply]'); H.settle(pg, 400)
            f1 = pg.evaluate("[...document.querySelectorAll('.dci-pchip-date')].map(c => __chipText(c).replace(/\\s+/g, ' ').trim()).filter(t => /1998/.test(t))")
            f2 = pg.evaluate("(() => { const pool = JSON.parse(localStorage.getItem('dci-date-pool:aaaaaaaa-1111-4111-8111-000000000001') || '[]'); return pool.filter(d => d.begin && d.begin.year === 1998).map(d => !!d.ended); })()")
            print('F) eingefügt „from 2015 to ????“:', f0, '| Pool 1998:', f1, '| ended:', f2)
            results.append(f0 == ['2015', True] and len(f1) == 2 and sorted(f2) == [False, True])
            print('Fehler:', errs)
            results.append(not errs)
        finally:
            H.discogs_release = orig
            b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_companies():
    """Credits Importer 3.35.5 (AE-4): companies and places as a matrix when a row of theirs offers a date and/or tracks.
    A) The test release: Abbey Road Studios (a place, "Recorded At" on the 4 recordings) – a matrix: a block "recorded at"
       ([Q-c] 3.38.14; its tooltip "from Discogs: Recorded At"; until 3.38.13 "Recorded At → recorded at"), ① Recording all 4 tracks, ticked; Sony ("Phonographic Copyright (p)", a label on the release) – a matrix,
       ① Release (3.69.0, S101: without "whole release").
    B) Pub Co ("Published By" on the works): its rows as before (no matrix – nothing on it offers a date or tracks).
    C) ☰ compact: Abbey Road Studios a line "① Recording no date all 4 tracks" with the chip "recorded at".
    D) Staged: the relationships of the companies and places the same as in the legacy view.
    E) A date typed into the head of Abbey Road's event (2001-03): staged "recorded at" on the 4 recordings with it."""
    results = []
    with sync_playwright() as p:
        H.BROWSER = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            ctx, pg, errs, leg, _label = staged_by(None, 'legacy')
            ctx.close()
            H.ENTRIES_VIEW = 'matrix'
            ctx = H.new_context(H.BROWSER)
            pg, errs2 = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 1500)
            kind = "(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name); return g ? [g.classList.contains('dci-em-entry'), g.querySelectorAll('tr.dci-row').length] : null; }"
            abbey = pg.evaluate(BLOCKS, 'Abbey Road Studios')
            sony = pg.evaluate(BLOCKS, 'Sony')
            k_abbey, k_sony, k_pub = pg.evaluate(kind, 'Abbey Road Studios'), pg.evaluate(kind, 'Sony'), pg.evaluate(kind, 'Pub Co')
            print('A) Abbey Road:', k_abbey, abbey, '| Sony:', k_sony, sony)
            results.append(k_abbey == [True, 0] and bool(abbey) and len(abbey) == 1 and abbey[0]['head'] == 'recorded at' and abbey[0]['tip'] == 'from Discogs: Recorded At'
                           and abbey[0]['ev'] == ['① Recording all 4 tracks'] and abbey[0]['lines'][0]['ticks'] == [True]
                           and k_sony == [True, 0] and bool(sony) and sony[0]['ev'] == ['① Release'] and sony[0]['lines'][0]['ticks'] == [True])
            print('B) Pub Co:', k_pub)
            results.append(bool(k_pub) and k_pub[0] is False and k_pub[1] >= 1)
            pg.click('.dci-head [data-act=view-toggle]')
            H.settle(pg, 500)
            c_abbey = pg.evaluate(CLINES, 'Abbey Road Studios')
            pg.click('.dci-head [data-act=view-toggle]')
            H.settle(pg, 500)
            print('C) kompakt:', c_abbey)
            results.append(bool(c_abbey) and c_abbey['compact'] and [(l['head'], l['chips']) for l in c_abbey['lines']] == [('① Recording no date all 4 tracks', ['recorded at'])])
            ids = {v[1] for v in H.COMPANIES.values()}
            comp = lambda rels: sorted((r['lt'], r['a'], r['b'], tuple(r['attrs'])) for r in rels if r['a'] in ids or r['b'] in ids)
            H.stage(pg)
            mx = pg.evaluate(ADDED)
            print('D) Firmen:', len(comp(mx)), '| legacy:', len(comp(leg)), '| gleich:', comp(mx) == comp(leg))
            results.append(len(comp(leg)) > 0 and comp(mx) == comp(leg))
            ctx.close()
            # E) a date for the place
            ctx = H.new_context(H.BROWSER)
            pg, errs3 = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 1500)
            sec = sec_sel(pg, 'Abbey Road Studios')
            H.ev_date(pg, sec, '2001-03')
            H.settle(pg, 600)
            H.stage(pg)
            dd = pg.evaluate(ADDED_D)
            place = H.uid('eeeeeeee', 2)
            mine = sorted(r['date'] for r in dd if place in (r['a'], r['b']))
            print('E) recorded at:', mine)
            results.append(mine == ['2001-3'] * 4)
            print('Fehler:', errs, errs2, errs3)
            results.append(not errs and not errs2 and not errs3)
            ctx.close()
        finally:
            H.ENTRIES_VIEW = 'legacy'
            H.BROWSER.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_remember():
    """Credits Importer 3.36.0 (146): the matrix of a remembered release after the
    page is loaded again (⚙ Settings → Cache on): Multi Man's lines in the order dragged (drums first), Part Man's event ② on the
    tracks set in the opened event (2–3), Solo Man "One row each" – all as before; staged the same (20)."""
    H.REMEMBER = True
    orig, rel = join_release()
    H.discogs_release = rel
    results = []
    sl = lambda bl: [(x['head'], x['ev'], [l['role'] for l in x['lines']]) for x in (bl or [])]
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            H.ENTRIES_VIEW = 'matrix'
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())

            def load():
                pg.wait_for_selector('#dci-open', timeout=20000)
                H.open_dashboard(pg)
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
                H.settle(pg, 1500)
            load()
            multi = sec_sel(pg, 'Multi Man')
            ids = {l['role']: l['line'] for l in pg.evaluate(BLOCKS, 'Multi Man')[0]['lines']}
            pg.evaluate(DROP_AT, [f'{multi} tr.dci-em-line[data-line="{ids["drums (drum set)"]}"] .dci-em-grip', f'{multi} tr.dci-em-line[data-line="{ids["electric guitar"]}"]', False])
            H.settle(pg, 300)
            part = sec_sel(pg, 'Part Man')
            pg.click(f'{part} th.dci-em-ev >> nth=1 >> [data-act=em-evopen]')
            H.settle(pg, 300)
            pg.click(f'{part} .dci-em-evedit [data-f=em-evtrack][data-i="2"]')
            H.settle(pg, 300)
            pg.click(f'{sec_sel(pg, "Solo Man")} [data-act=em-split]')
            H.settle(pg, 1600)
            before = [sl(pg.evaluate(BLOCKS, n)) for n in ('Multi Man', 'Part Man', 'Solo Man')]
            pg.reload()
            pg.add_script_tag(content=H.MAIN)
            load()
            after = [sl(pg.evaluate(BLOCKS, n)) for n in ('Multi Man', 'Part Man', 'Solo Man')]
            print('vorher:', before)
            print('nachher:', after)
            results.append(before == after and before[0][0][2][0] == 'drums (drum set)' and before[1][0][1][1] == '② Recording tracks 2, 3' and len(before[2]) == 2)
            H.stage(pg)
            n = len(pg.evaluate(ADDED))
            print('gestaged:', n)
            results.append(n == 20)
            print('Fehler:', errs)
            results.append(not errs)
            ctx.close()
        finally:
            H.ENTRIES_VIEW = 'legacy'
            H.discogs_release = orig
            b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_flagcols():
    """Credits Importer 3.36.6 (collected item 148; with a screenshot of "add. guestsolo" over three checkboxes): in the
    full matrix each attribute of the lines (add., guest, solo …) is a column of its own – its word centred over the checkboxes of
    every line (±2 px), not wider
    than its cell, at 100 % and at the largest text size (A+ ×3); until 3.36.5 one cell with fixed widths: the checkboxes 4, 11
    and 18 px to the right of their words. [Z-ALIGN] (3.100.0) with "Attributes: separate" (Variante B)."""
    H.ENTRIES_VIEW = 'matrix'
    orig, rel = join_release()
    H.discogs_release = rel
    CHECK = """(() => { const out = []; for (const tbl of document.querySelectorAll('.dci-em-grid')) {
      const ths = [...tbl.querySelectorAll('thead th')]; const idx = ths.map((t, i) => [t, i]).filter(([t]) => t.classList.contains('dci-em-c-flag') && t.textContent.trim());
      for (const [th, i] of idx) { const r = th.getBoundingClientRect(); const rg = document.createRange(); rg.selectNodeContents(th); const w = rg.getBoundingClientRect();
        const boxes = [...tbl.querySelectorAll('tbody tr.dci-em-line')].map(tr => tr.children[i] && tr.children[i].querySelector('input[type=checkbox]')).filter(Boolean);
        out.push({ word: th.textContent.trim(), off: boxes.map(b => { const q = b.getBoundingClientRect(); return Math.round((q.left + q.width / 2 - (w.left + w.width / 2)) * 10) / 10; }),
          fits: w.width <= r.width + 0.5, n: boxes.length }); } } return out; })()"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 1000)
            # [Z-ALIGN] (3.100.0) a column per attribute: "Attributes: separate" (default: together in one column)
            pg.click('[data-act=em-attr][data-attr=split] >> nth=0')
            H.settle(pg, 500)
            a1 = pg.evaluate(CHECK)
            for _ in range(3):
                pg.click('[data-act=zoom-in]')
                H.settle(pg, 200)
            H.settle(pg, 300)
            a2 = pg.evaluate(CHECK)
            for _ in range(3):
                pg.click('[data-act=zoom-out]')
            print('100 %:', a1)
            print('A+ ×3:', a2)
            ok = lambda a: a and all(x['n'] and x['fits'] and all(abs(o) <= 2 for o in x['off']) for x in a) and {'add.', 'guest', 'solo'} <= {x['word'] for x in a}
            results.append(ok(a1) and ok(a2))
            print('Fehler:', errs)
            results.append(not errs)
            ctx.close()
        finally:
            H.ENTRIES_VIEW = 'legacy'
            H.discogs_release = orig
            b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_chipask():
    """Credits Importer 3.37.14 (collected item 163): in an entry compact as a
    matrix a chip with a question has ▾ – its answers below it.
    A) "Bass" (Q001): "? bass" with ▾ – electric bass guitar · double bass · acoustic bass guitar ([3.97.0] · bass guitar); "double bass" chosen: the
       chip "double bass “bass”" without "?" and without ▾, the list closed, all rows of the line double bass.
    B) "Taischigoto" (no instrument of MusicBrainz): "? Taischigoto" ▾ – taishōgoto · other instruments “taischigoto” ·
       miscellaneous support …; Esc closes the list (the focus back on ▾); taishōgoto chosen: "taishōgoto “taischigoto”".
    C) "Directed By" (Q003): ▾ – conductor · chorus master · …; conductor chosen: no "?".
    D) The chip's name still opens the full matrix."""
    H.ENTRIES_VIEW = 'matrix'
    H.attr(9151, 'taishōgoto', 14, 14)
    H.attr(9124, 'other instruments', 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    CREDITS = [('Low Man', 'Bass, Taischigoto', 3081), ('Drum Guy', 'Directed By', 3082)]
    for n, _r, i in CREDITS:
        H.ARTISTS[i] = (H.uid('dddddddd', i - 2990), n)
    orig = H.discogs_release

    def rel():
        d = orig()
        d['extraartists'] = [{'name': n, 'anv': '', 'role': r, 'tracks': '', 'id': i, 'join': ''} for n, r, i in CREDITS]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d

    H.discogs_release = rel
    CHIPS = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      return g ? [...g.querySelectorAll('.dci-em-cl .dci-em-chip')].map(c => ({ name: c.querySelector('.dci-em-chipname').textContent.replace(/\\s+/g, ' ').trim(),
        q: !!c.querySelector('.dci-em-chipq'), menu: [...c.querySelectorAll('.dci-em-chipmenu button:not(.dci-em-lvopt)')].map(b => b.textContent.trim()), line: c.dataset.line,
        rows: c.dataset.rows })) : null; }"""
    ROWS = "(ids) => ids.split(',').map(id => { const r = (window.__dciRows || []).find(x => x.id === id); return r || id; })"
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 1500)
            pg.click('.dci-head [data-act=view-toggle]')
            H.settle(pg, 600)
            low = sec_sel(pg, 'Low Man')
            a0 = pg.evaluate(CHIPS, 'Low Man')
            bass = next((c for c in a0 or [] if c['name'].startswith('? bass')), None)
            if bass:
                pg.click(f'{low} .dci-em-chip[data-line="{bass["line"]}"] .dci-em-chipq')
                H.settle(pg, 400)
            a1 = pg.evaluate(CHIPS, 'Low Man')
            focus = pg.evaluate("(document.activeElement && document.activeElement.closest('.dci-em-chipmenu')) ? document.activeElement.textContent.trim() : ''")
            vis = pg.evaluate("""(() => { const m = document.querySelector('.dci-em-chipmenu'); if (!m) return null; const r = m.getBoundingClientRect();
              const e = document.elementFromPoint(r.left + 8, r.top + r.height / 2); return !!(e && m.contains(e)); })()""")
            if bass:
                pg.click(f'{low} .dci-em-chipmenu [data-act=instr-pick][data-instr="double bass"]')
                H.settle(pg, 500)
            a2 = pg.evaluate(CHIPS, 'Low Man')
            bass2 = next((c for c in a2 or [] if 'double bass' in c['name']), None)
            print('A) vorher:', a0, '| ▾:', a1, focus, vis, '| double bass:', a2)
            results.append(bool(bass) and bass['q'] and [c['menu'] for c in a1 if c['line'] == bass['line']][0] == ['bass', 'electric bass guitar', 'double bass', 'acoustic bass guitar', 'bass guitar']
                           and focus == 'bass' and vis is True
                           and bool(bass2) and bass2['name'] == 'double bass “bass”' and not bass2['q'] and not bass2['menu'] and not any(c['menu'] for c in a2))
            # B) Taischigoto, Esc
            tai = next((c for c in a2 or [] if c['name'].startswith('? Taischigoto')), None)
            if tai:
                pg.click(f'{low} .dci-em-chip[data-line="{tai["line"]}"] .dci-em-chipq')
                H.settle(pg, 400)
            b1 = pg.evaluate(CHIPS, 'Low Man')
            pg.keyboard.press('Escape')
            H.settle(pg, 400)
            b2 = pg.evaluate(CHIPS, 'Low Man')
            open_dash = pg.evaluate("!!document.querySelector('#dci-overlay') && !document.querySelector('#dci-overlay').hidden")
            back = pg.evaluate("(document.activeElement || {}).dataset ? document.activeElement.dataset.act : ''")
            if tai:
                pg.click(f'{low} .dci-em-chip[data-line="{tai["line"]}"] .dci-em-chipq')
                H.settle(pg, 400)
                pg.click(f'{low} .dci-em-chipmenu [data-act=instr-pick][data-instr="taishōgoto"]')
                H.settle(pg, 500)
            b3 = pg.evaluate(CHIPS, 'Low Man')
            menu_b = [c['menu'] for c in b1 if tai and c['line'] == tai['line']]
            print('B) ▾:', menu_b, '| Esc:', [c['menu'] for c in b2], open_dash, back, '| taishōgoto:', b3)
            results.append(bool(tai) and menu_b and menu_b[0][:2] == ['taishōgoto', 'other instruments “taischigoto”'] and menu_b[0][-1].startswith('miscellaneous support')
                           and not any(c['menu'] for c in b2) and open_dash and back == 'em-chipask'
                           and any(c['name'] == 'taishōgoto “taischigoto”' and not c['q'] for c in b3))
            # C) Directed By
            dg = sec_sel(pg, 'Drum Guy')
            c0 = pg.evaluate(CHIPS, 'Drum Guy')
            if c0:
                pg.click(f'{dg} .dci-em-chip .dci-em-chipq')
                H.settle(pg, 400)
            c1 = pg.evaluate(CHIPS, 'Drum Guy')
            if c1 and c1[0]['menu']:
                pg.click(f'{dg} .dci-em-chipmenu [data-act=type-pick][data-opt="0"]')
                H.settle(pg, 500)
            c2 = pg.evaluate(CHIPS, 'Drum Guy')
            print('C) Directed By:', c0, '| ▾:', c1, '| conductor:', c2)
            results.append(bool(c0) and c0[0]['name'].startswith('? ') and c0[0]['q'] and c1[0]['menu'][:2] == ['conductor', 'chorus master']
                           and bool(c2) and not c2[0]['name'].startswith('? ') and not c2[0]['q'])
            # D) the chip's name opens the full matrix
            pg.click(f'{low} .dci-em-chipname >> nth=0')
            H.settle(pg, 500)
            wide = pg.evaluate("(sel) => !!document.querySelector(sel + ' tr.dci-em-line')", low)
            print('D) volle Matrix:', wide)
            results.append(wide)
            print('Fehler:', errs)
            results.append(not errs)
            ctx.close()
        finally:
            H.ENTRIES_VIEW = 'legacy'
            H.discogs_release = orig
            b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_chipinfo():
    """Credits Importer 3.38.6 (collected item 163b): a chip whose
    note has its answer applied has a small grey ⓘ after its name, the note as its tooltip – none while a question is open ("?").
    A) Before answering: "? bass", "? Taischigoto", "? Directed By" without ⓘ; "Buddha Machine" (none is like it, set to other
       instruments) with ⓘ – "“Buddha Machine” is no instrument of MusicBrainz, and none is like it: other instruments “Buddha
       machine”" (grey, right after the name).
    B) taishōgoto chosen: ⓘ "“Taischigoto” is no instrument of MusicBrainz – chosen: taishōgoto", "A spelling of its own: credited
       “taischigoto”." and "Written small – unknown to MusicBrainz: Taischigoto → taischigoto", a line each; double bass (Q001): no ⓘ
       (no note).
    C) conductor chosen for "Directed By": ⓘ "“Directed By” – chosen: conductor"."""
    H.ENTRIES_VIEW = 'matrix'
    H.attr(9151, 'taishōgoto', 14, 14)
    H.attr(9124, 'other instruments', 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    CREDITS = [('Low Man', 'Bass, Taischigoto, Buddha Machine', 3081), ('Drum Guy', 'Directed By', 3082)]
    for n, _r, i in CREDITS:
        H.ARTISTS[i] = (H.uid('dddddddd', i - 2990), n)
    orig = H.discogs_release

    def rel():
        d = orig()
        d['extraartists'] = [{'name': n, 'anv': '', 'role': r, 'tracks': '', 'id': i, 'join': ''} for n, r, i in CREDITS]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d

    H.discogs_release = rel
    CHIPS = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      return g ? [...g.querySelectorAll('.dci-em-cl .dci-em-chip')].map(c => { const i = c.querySelector('.dci-em-chipinfo');
        return { name: c.querySelector('.dci-em-chipname').textContent.replace(/\\s+/g, ' ').trim(), line: c.dataset.line,
          info: i ? i.title : null, color: i ? getComputedStyle(i).color : null, after: i ? (i.previousElementSibling.classList.contains('dci-em-chiplv') ? i.previousElementSibling.previousElementSibling : i.previousElementSibling).classList.contains('dci-em-chipname') : null }; }) : null; }"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 1500)
            pg.click('.dci-head [data-act=view-toggle]')
            H.settle(pg, 600)
            low, dg = sec_sel(pg, 'Low Man'), sec_sel(pg, 'Drum Guy')
            a = pg.evaluate(CHIPS, 'Low Man') + pg.evaluate(CHIPS, 'Drum Guy')
            for c in a:
                print('A)', c)
            by = lambda cs, start: next((c for c in cs if c['name'].startswith(start)), None)
            bud = by(a, 'other instruments') or by(a, 'Buddha') or by(a, 'buddha')
            ok_a = all(by(a, x) and by(a, x)['info'] is None for x in ('? bass', '? Taischigoto', '? ')) and bool(bud) and bool(bud['info']) \
                and bud['info'] == 'MusicBrainz has no instrument “Buddha Machine” and none like it. It can be: other instruments “Buddha machine”' \
                and bud['color'] == 'rgb(109, 106, 124)' and bud['after']
            # B)
            tai = by(a, '? Taischigoto')
            bass = by(a, '? bass')
            for c, instr in ((tai, 'taishōgoto'), (bass, 'double bass')):
                if c:
                    pg.click(f'{low} .dci-em-chip[data-line="{c["line"]}"] .dci-em-chipq'); H.settle(pg, 400)
                    pg.click(f'{low} .dci-em-chipmenu [data-act=instr-pick][data-instr="{instr}"]'); H.settle(pg, 500)
            b1 = pg.evaluate(CHIPS, 'Low Man')
            print('B)', b1)
            t2, b2 = by(b1, 'taishōgoto'), by(b1, 'double bass')
            ok_b = bool(t2) and t2['info'] == ('MusicBrainz has no instrument “Taischigoto”. Your choice: taishōgoto\nA spelling of its own: credited “taischigoto”.\n'
                                               'Written small – unknown to MusicBrainz: Taischigoto → taischigoto') \
                and bool(b2) and b2['info'] is None
            # C)
            pg.click(f'{dg} .dci-em-chip .dci-em-chipq'); H.settle(pg, 400)
            pg.click(f'{dg} .dci-em-chipmenu [data-act=type-pick][data-opt="0"]'); H.settle(pg, 500)
            c1 = pg.evaluate(CHIPS, 'Drum Guy')
            print('C)', c1)
            ok_c = bool(c1) and c1[0]['info'] == '“Directed By” – chosen: conductor'
            print('A)', ok_a, '| B)', ok_b, '| C)', ok_c)
            results += [ok_a, ok_b, ok_c]
            print('Fehler:', errs)
            results.append(not errs)
            ctx.close()
        finally:
            H.ENTRIES_VIEW = 'legacy'
            H.discogs_release = orig
            b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_barroom():
    """Credits Importer 3.40.8 (collected item Z-SB): a scroll bar drawn over the content (overlay scroll bars of macOS and
    Windows 11; here Chromium's FluentOverlayScrollbar) no longer covers the last line of the matrix – "written “Drums”"
    below the role field of Multi Man.
    A) A wide dashboard: the block fits, no room added.
    B) A narrow one (700 px): the block scrolls sideways, its bar takes no room – 16 px below the last line, the line
       "written “Drums”" above the bar; (review) only boxes that scroll get it; wide again: the room goes.
    C) A classic scroll bar (it takes room of its own): no room added, the line above the bar anyway.
    (3.315.0, F-BARROOMENV) For A and B the bar without room of its own is made by the case (a style), not left to the flags of the browser."""
    orig, rel = join_release()
    H.discogs_release = rel
    results = []
    INFO = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      const s = g.querySelector('.dci-em-scroll'); const r = s.getBoundingClientRect(); const raw = [...s.querySelectorAll('.dci-em-raw')].pop();
      return { over: s.scrollWidth > s.clientWidth + 1, own: s.offsetHeight - s.clientHeight, room: s.classList.contains('dci-barroom'), pad: getComputedStyle(s).paddingBottom,
        raw: raw ? raw.textContent.trim() : '', free: Math.round(r.bottom - raw.getBoundingClientRect().bottom) }; }"""
    try:
        H.ENTRIES_VIEW = 'matrix'
        for mode in ('overlay', 'classic'):
            # ((3.160.0, review run 3) OverlayScrollbar: FluentOverlayScrollbar alone draws a classic bar on Linux in the browser of today – the
            # case failed unseen for it)
            args = list(H.LAUNCH_ARGS) + (['--enable-features=OverlayScrollbar,FluentOverlayScrollbar'] if mode == 'overlay' else [])
            b = launch_own(args=args, ignore_default_args=['--hide-scrollbars'])
            try:
                ctx = H.new_context(b)
                pg, errs = H.open_mb_edit(ctx, companion=False)
                pg.on('dialog', lambda d: d.accept())
                pg.wait_for_selector('#dci-open', timeout=20000)
                H.open_dashboard(pg)
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
                if mode == 'overlay':
                    # ((3.315.0, F-BARROOMENV) the Chromium of some machines draws a classic bar despite the flags – the case failed there on every
                    # version: a bar that takes no room of its own is made here, so the case checks the script (barRoomNeeded) in any Chromium)
                    pg.add_style_tag(content='.dci-em-scroll::-webkit-scrollbar, .dci-tablewrap::-webkit-scrollbar, .dci-dm-grid::-webkit-scrollbar { height: 0; width: 0; }')
                H.settle(pg, 1000)
                wide = pg.evaluate(INFO, 'Multi Man')
                pg.set_viewport_size({'width': 700, 'height': 1000})
                H.settle(pg, 600)
                narrow = pg.evaluate(INFO, 'Multi Man')
                # (3.40.8, review) only boxes that scroll sideways get the room (the rows of an entry in a .dci-rowswrap do not scroll)
                scrolls = pg.evaluate("[...document.querySelectorAll('.dci-barroom')].map(e => getComputedStyle(e).overflowX)")
                pg.set_viewport_size({'width': 1500, 'height': 1000})
                pg.click('[data-act=window-reset]')
                H.settle(pg, 600)
                again = pg.evaluate(INFO, 'Multi Man')
                print(f'{mode}: breit:', wide, '\n   schmal:', narrow, '| mit Platz:', scrolls, '\n   wieder breit:', again, '| Fehler:', errs)
                if mode == 'overlay':
                    results.append(not wide['over'] and not wide['room'] and wide['pad'] == '0px')
                    results.append(narrow['over'] and narrow['own'] == wide['own'] and narrow['room'] and narrow['pad'] == '16px' and narrow['raw'] == 'written “Drums”' and narrow['free'] >= 16
                                   and bool(scrolls) and all(x in ('auto', 'scroll') for x in scrolls))
                    results.append(not again['room'] and again['pad'] == '0px')
                else:
                    results.append(narrow['over'] and narrow['own'] >= 10 and not narrow['room'] and narrow['pad'] == '0px' and narrow['free'] >= narrow['own'])
                results.append(not errs)
            finally:
                b.close()
    finally:
        H.ENTRIES_VIEW = 'legacy'
        H.discogs_release = orig
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_compactside():
    """Credits Importer 3.40.10 (collected item Z-KH, mockup C; Q-bi, Q-bk, Q-bf): a compact entry lower – "by event | by role" at
    the right of its head; the relationships to stage, "Writing credits: in the works matrix" (its tooltip the whole sentence) and
    the button "＋ Another role for …" in a column beside its lines (until 3.40.9 three lines below them and the toggle a line of
    its own).
    A) Barry Guy (double bass, composer): the toggle in the head, no line of its own; the column right of the lines, at their
       height; no link "+ Another role" below.
    B) by role: the lines per role, the column the same.
    C) "＋ Another role for Barry Guy" ((3.73.0, Z-ARL) "＋ Another role", the name in its tooltip): a new row, his full matrix opened with its line (double bass and the new one; as the link did).
    D) The full view: the matrix of the entry, the link below it as before, no column, no toggle in the head; (3.40.11, review) the
       entry folded there (▾, compact lines): the column and the toggle as in the compact view."""
    CRED = [('Barry Guy', 'Double Bass', 3101, ''), ('Barry Guy', 'Composed By', 3101, ''), ('Evan Parker', 'Tenor Saxophone', 3102, '')]
    for n, _r, i, _t in CRED:
        H.ARTISTS[i] = (H.uid('dddddddd', i - 2990), n)
    orig = H.discogs_release

    def rel():
        d = orig()
        d['extraartists'] = [{'name': n, 'anv': '', 'role': r, 'tracks': t, 'id': i, 'join': ''} for n, r, i, t in CRED]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    INFO = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      if (!g) return null; const side = g.querySelector('.dci-em-side'); const lines = g.querySelector('.dci-em-compact');
      const r = (e) => e ? e.getBoundingClientRect() : null; const sr = r(side), lr = r(lines && lines.querySelector('.dci-em-cl'));
      const btn = side && side.querySelector('[data-act=add-role]'); const note = side && side.querySelector('.dci-work-note');
      return { headBy: !!g.querySelector('.dci-ghead [data-act=em-by]'), chead: !!g.querySelector('.dci-em-chead'),
        by: (g.querySelector('[data-act=em-by][aria-pressed=true]') || {}).dataset ? g.querySelector('[data-act=em-by][aria-pressed=true]').dataset.by : null,
        side: side ? [...side.children].map(c => c.textContent.trim()) : null, btnCls: btn ? btn.className : '', note: note ? [note.textContent.trim(), note.title] : null,
        beside: !!(sr && lr && sr.left >= lr.right && Math.abs(sr.top - lr.top) < 12), linkBelow: !!g.querySelector(':scope > [data-act=add-role]'),
        roleLines: g.querySelectorAll('.dci-em-clrole').length, wide: !!g.querySelector('.dci-em:not(.dci-em-compact)') }; }"""
    results = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            H.ENTRIES_VIEW = 'matrix'
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 1200)
            pg.click('.dci-head [data-act=view-toggle]')
            H.settle(pg, 800)
            a = pg.evaluate(INFO, 'Barry Guy')
            ep = pg.evaluate(INFO, 'Evan Parker')
            print('A) Barry Guy:', a, '\n   Evan Parker:', ep['side'])
            results.append(a['headBy'] and not a['chead'] and a['by'] == 'event' and a['beside'] and not a['linkBelow']
                           and len(a['side']) == 3 and a['side'][0].endswith('relationships to stage') and a['side'][2] == '＋ Another role'
                           and a['note'] == ['Writing credits: in the works matrix', 'The writing credits of this entry are in the works matrix.'] and 'dci-addrole-btn' in a['btnCls']
                           and ep['side'] is not None and len(ep['side']) == 2 and ep['side'][1] == '＋ Another role')
            sec = sec_sel(pg, 'Barry Guy')
            pg.click(f'{sec} [data-act=em-by][data-by=role]')
            H.settle(pg, 500)
            bb = pg.evaluate(INFO, 'Barry Guy')
            print('B) by role:', bb)
            results.append(bb['by'] == 'role' and bb['roleLines'] >= 1 and bb['headBy'] and bb['side'] == a['side'] and bb['beside'])
            LINES = "[...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Barry Guy').querySelectorAll('tr.dci-em-line').length"
            pg.click(f'{sec} .dci-em-side [data-act=add-role]')
            pg.click('[data-el=arq] [data-act=arq-free]')  # ([Z-ARQ] 3.86.0) the role typed by hand
            H.settle(pg, 600)
            c = pg.evaluate(INFO, 'Barry Guy')
            n1 = pg.evaluate(LINES)
            print('C) ＋:', c['wide'], c['side'], '| Zeilen der Matrix:', n1)
            results.append(c['wide'] and c['side'] is None and n1 == 2)
            pg.click('.dci-head [data-act=view-toggle]')
            H.settle(pg, 800)
            d = pg.evaluate(INFO, 'Evan Parker')
            pg.click(f"{sec_sel(pg, 'Evan Parker')} [data-act=group-fold]")
            H.settle(pg, 500)
            d2 = pg.evaluate(INFO, 'Evan Parker')
            print('D) volle Ansicht:', d, '\n   eingeklappt:', d2['side'], d2['headBy'], d2['linkBelow'])
            results.append(d['side'] is None and not d['headBy'] and d['linkBelow'] and d['wide'] and d2['side'] and d2['headBy'] and not d2['linkBelow'])
            print('Fehler:', errs)
            results.append(not errs)
            b.close()
    finally:
        H.ENTRIES_VIEW = 'legacy'
        H.discogs_release = orig
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_compactlines():
    """Credits Importer 3.40.11 (collected item Z-KH, mockup B; Q-bi, Q-bo, Q-bp, Q-bg): ⚙ Settings → Appearance "Compact entries:
    notes beside the lines | in the lines".
    A) "notes beside the lines" chosen by default.
    B) "in the lines" (stored): no column; the end of the last line "5 to stage" and "＋ role" (its tooltip "+ Another role for Barry
       Guy"); in the head (line 2, from 3.295.0) "linked" and "found via Discogs link" in words, and "✎ works ↓" (its tooltip the whole sentence).
    C) by role: the same at the end of the last line.
    D) "✎ works ↓": the works matrix in view, lit up.
    E) "＋ role": the full matrix with a new line.
    F) The full view: "linked" and "found via Discogs link", no "✎ works ↓".
    G) ↺ of Appearance: "notes beside the lines" again (the column back).
    H) (3.40.11, review) "Joey Bada$$" (piano, vocals): "＋ role" and its tooltip with the name as it is; vocal taken out (✕): the line "Taken out"
       gets no tail – it stays at the end of the line of the event."""
    CRED = [('Barry Guy', 'Double Bass', 3101, ''), ('Barry Guy', 'Composed By', 3101, ''), ('Evan Parker', 'Tenor Saxophone', 3102, ''),
            ('Joey Bada$$', 'Piano', 3103, ''), ('Joey Bada$$', 'Vocals', 3103, '')]
    for n, _r, i, _t in CRED:
        H.ARTISTS[i] = (H.uid('dddddddd', i - 2990), n)
    orig = H.discogs_release

    def rel():
        d = orig()
        d['extraartists'] = [{'name': n, 'anv': '', 'role': r, 'tracks': t, 'id': i, 'join': ''} for n, r, i, t in CRED]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    INFO = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      if (!g) return null; const lines = [...g.querySelectorAll('.dci-em-compact .dci-em-cl')]; const last = lines[lines.length - 1];
      const tail = last && last.querySelector('.dci-em-tail'); const btn = tail && tail.querySelector('[data-act=add-role]');
      const badge = g.querySelector('.dci-gmatch .dci-badge-ok'); const works = g.querySelector('.dci-ghead [data-act=works-goto]');
      return { side: !!g.querySelector('.dci-em-side'), tails: g.querySelectorAll('.dci-em-tail').length, tail: tail ? tail.textContent.replace(/\\s+/g, ' ').trim() : null,
        btn: btn ? [btn.textContent.trim(), btn.title] : null, badge: badge ? [badge.textContent.trim(), badge.title] : null, via: ((g.querySelector('[data-el=match-via]') || {}).textContent || '').trim(),
        works: works ? [works.textContent.trim(), works.title] : null, headBy: !!g.querySelector('.dci-ghead [data-act=em-by]'), roleLines: g.querySelectorAll('.dci-em-clrole').length,
        lastIsRole: !!(last && last.classList.contains('dci-em-clrole')) }; }"""
    SEG = "[...document.querySelectorAll('[data-el=settings] [data-act=em-side]')].map(b => [b.dataset.side, b.textContent.trim(), b.getAttribute('aria-pressed')])"
    results = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            H.ENTRIES_VIEW = 'matrix'
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 1200)
            pg.click('.dci-head [data-act=view-toggle]')
            H.settle(pg, 600)
            H.open_settings(pg, 'appearance')
            a = [pg.evaluate(SEG), pg.evaluate("(r => r ? r.textContent.replace(/\\s+/g, ' ').trim() : '')(document.querySelector('[data-el=settings] [data-act=em-side]').closest('.dci-set-row, label, div'))")]
            print('A) Einstellung:', a)
            # ([Z-SETTABS2] 3.137.0) the setting is a row: its name "Notes of compact entries", the choices "beside the lines | in the lines"
            results.append(a[0] == [['beside', 'beside the lines', 'true'], ['lines', 'in the lines', 'false']] and a[1].startswith('Notes of compact entries'))
            pg.click('[data-el=settings] [data-act=em-side][data-side=lines]')
            H.settle(pg, 600)
            pg.locator('.dci-head [data-act=settings-open]').evaluate('b => b.click()')
            H.settle(pg, 300)
            bg = pg.evaluate(INFO, 'Barry Guy')
            ep = pg.evaluate(INFO, 'Evan Parker')
            stored = pg.evaluate("localStorage.getItem('dci-em-side')")
            print('B) Barry Guy:', bg, '\n   Evan Parker:', ep, '| gespeichert:', stored)
            results.append(stored == '"lines"' and not bg['side'] and bg['tails'] == 1 and bg['tail'] == '5 to stage ＋ role' and bg['btn'] == ['＋ role', '+ Another role for Barry Guy']
                           and bg['badge'] == ['linked', ''] and bg['via'] == 'found via Discogs link' and bg['works'] == ['✎ works ↓', 'The writing credits of this entry are in the works matrix.']
                           and bg['headBy'] and ep['works'] is None and ep['tail'] == '4 to stage ＋ role')
            sec = sec_sel(pg, 'Barry Guy')
            pg.click(f'{sec} [data-act=em-by][data-by=role]')
            H.settle(pg, 500)
            c = pg.evaluate(INFO, 'Barry Guy')
            print('C) by role:', c)
            results.append(c['roleLines'] >= 1 and c['lastIsRole'] and c['tails'] == 1 and c['tail'] == '5 to stage ＋ role')
            pg.click(f'{sec} [data-act=works-goto]')
            H.settle(pg, 400)
            # the top of the works matrix right below the part of the dashboard that stays in view (Add entry manually, the pools) – (3.52.0)
            # or as far as the dashboard scrolls (the shorter works matrix may end the dashboard)
            d = pg.evaluate("""(w => { if (!w) return null; const body = document.querySelector('[data-el=body]').getBoundingClientRect();
              const stick = document.querySelector('[data-el=stick]').getBoundingClientRect(); const t = w.getBoundingClientRect().top;
              const b = document.querySelector('[data-el=body]'); const end = b.scrollTop + b.clientHeight >= b.scrollHeight - 2;
              return [w.classList.contains('dci-flash'), t >= stick.bottom - 2 && (t <= stick.bottom + 40 || end) && t < body.bottom]; })(document.querySelector('[data-el=works]'))""")
            print('D) Werke:', d)
            results.append(d == [True, True])
            pg.click(f'{sec} .dci-em-tail [data-act=add-role]')
            pg.click('[data-el=arq] [data-act=arq-free]')  # ([Z-ARQ] 3.86.0) the role typed by hand
            H.settle(pg, 600)
            e = pg.evaluate("[...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Barry Guy').querySelectorAll('tr.dci-em-line').length")
            print('E) ＋ role: Zeilen der Matrix', e)
            results.append(e == 2)
            pg.click('.dci-head [data-act=view-toggle]')
            H.settle(pg, 600)
            f = pg.evaluate(INFO, 'Evan Parker')
            print('F) volle Ansicht:', f['badge'], f['works'], f['tails'])
            results.append(f['badge'] == ['linked', ''] and f['via'] == 'found via Discogs link' and f['works'] is None and f['tails'] == 0)
            pg.click('.dci-head [data-act=view-toggle]')
            H.settle(pg, 600)
            H.open_settings(pg, 'appearance')
            pg.click('[data-el=settings] [data-act=settings-reset][data-topic=appearance]')
            H.settle(pg, 800)
            g = [pg.evaluate("localStorage.getItem('dci-em-side')"), pg.evaluate(SEG)]
            # (the reset of Appearance sets the full view too: back to compact to see the column)
            pg.locator('.dci-head [data-act=settings-open]').evaluate('b => b.click()')
            H.settle(pg, 300)
            if pg.evaluate("!document.querySelector('#dci-overlay.dci-compact')"):
                pg.click('.dci-head [data-act=view-toggle]')
                H.settle(pg, 600)
            g2 = pg.evaluate(INFO, 'Evan Parker')
            print('G) ↺:', g, '| Evan Parker:', g2['side'], g2['tails'], g2['badge'])
            results.append(g[0] is None and g[1][0][2] == 'true' and g2['side'] and g2['tails'] == 0 and g2['badge'] == ['linked', ''] and g2['via'] == 'found via Discogs link')
            # H) a name with "$", a line "Taken out"
            H.open_settings(pg, 'appearance')
            pg.click('[data-el=settings] [data-act=em-side][data-side=lines]')
            H.settle(pg, 500)
            pg.locator('.dci-head [data-act=settings-open]').evaluate('b => b.click()')
            H.settle(pg, 300)
            h0 = pg.evaluate(INFO, 'Joey Bada$$')
            jb = sec_sel(pg, 'Joey Bada$$')
            pg.locator(f'{jb} .dci-em-chip', has_text='vocal').locator('[data-act=em-chipout]').click()
            H.settle(pg, 500)
            h1 = pg.evaluate("""(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
              return [...g.querySelectorAll('.dci-em-compact .dci-em-cl')].map(l => [l.classList.contains('dci-em-skip'), !!l.querySelector('.dci-em-tail')]); }""", 'Joey Bada$$')
            print('H) Joey Bada$$:', h0['btn'], '| Zeilen (Taken out, Ende):', h1)
            results.append(h0['btn'] == ['＋ role', '+ Another role for Joey Bada$$'] and h1 == [[False, True], [True, False]])
            print('Fehler:', errs)
            results.append(not errs)
            b.close()
    finally:
        H.ENTRIES_VIEW = 'legacy'
        H.discogs_release = orig
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_review43():
    """Credits Importer 3.43.5 (full review, package P6 – the UI).
    A) An entry as a matrix: "Remove" in an opened line's row takes the line off the screen (until 3.43.4 the line with its ticks
       stayed until a later redraw).
    B) Text typed into "Paste text" survives a redraw of the source panel (the menu "Source ▾" opened: renderSource) – until 3.43.4
       the textarea came back empty (the text was read only at "Load").
    C) "Mapping rules" open, the language switched to German: the window's title follows ("Mapping-Regeln"); until 3.43.4 it kept
       the English texts."""
    orig, rel = join_release()
    H.discogs_release = rel
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            H.ENTRIES_VIEW = 'matrix'
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            # (the rules as a window of their own: open beside the settings – in the dashboard, ⚙ Settings closes them)
            pg.evaluate("localStorage.setItem('dci-rules-place', JSON.stringify('window'))")
            pg.reload(); pg.add_script_tag(content=H.MAIN)
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 1200)
            solo = sec_sel(pg, 'Solo Man')
            lines0 = pg.evaluate("(sel) => document.querySelectorAll(sel + ' tr.dci-em-line').length", solo)
            pg.click(f'{solo} tr.dci-em-line [data-act=em-detail]'); H.settle(pg, 300)
            pg.click(f'{solo} .dci-em-detail-row tr.dci-row [data-act=remove-row]'); H.settle(pg, 500)
            lines1 = pg.evaluate("(sel) => document.querySelectorAll(sel + ' tr.dci-em-line').length", solo)
            print('A) Zeilen der Matrix:', lines0, '→ nach „Remove“:', lines1)
            results.append(lines0 >= 1 and lines1 == lines0 - 1)
            # B) the pasted text through a redraw
            H.src_menu(pg, 'text-open'); H.settle(pg, 200)
            pg.fill('[data-f=text-src]', 'Bass – Jane Roe')
            pg.fill('[data-f=text-origin]', 'booklet')
            H.src_menu(pg); H.settle(pg, 200)
            H.src_menu(pg); H.settle(pg, 200)
            b1 = pg.evaluate("[document.querySelector('[data-f=text-src]').value, document.querySelector('[data-f=text-origin]').value]")
            print('B) Text nach dem Neuzeichnen:', b1)
            results.append(b1 == ['Bass – Jane Roe', 'booklet'])
            # C) the rules window and the language
            pg.click('.dci-head [data-act=rules]'); H.settle(pg, 300)
            c0 = pg.evaluate("document.getElementById('dci-rules-title').textContent.trim()")
            H.open_settings(pg, 'general')
            pg.select_option('[data-f=lang]', 'de'); H.settle(pg, 600)
            c1 = pg.evaluate("(() => { const r = document.getElementById('dci-rules'); return r ? [r.hidden, document.getElementById('dci-rules-title').textContent.trim()] : null; })()")
            print('C) Regelfenster:', c0, '→ Deutsch:', c1, '| Fehler:', errs)
            results.append(c0 == 'Mapping rules' and c1 and c1[0] is False and c1[1] != 'Mapping rules' and not errs)
        finally:
            H.discogs_release = orig
            b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_levelclick():
    """Credits Importer 3.44.0 (collected item Z-CLV; Q-eh, Q-ei, Q-ej): the level of an event is a button wherever it shows.
    A) Compact (lines by event): Solo Man's ① "Recording" is a button (the tooltip names the next level); clicks go through the levels
       MusicBrainz has for his roles – Recording → Release → Skip → Recording; on "Skip" the event stays at its place, grey, "① Skip"
       (its rows on "Skip"), a click takes it back to Recording on the same tracks.
    B) An arranger (Discogs "Arranged By"; from 3.94.0 with S150 off – on, it starts on Work, see arr394): Work is in the circle –
       Recording → Release → Work (the rows into the works matrix).
    C) The full matrix: the level in the head of the event's column is a button (the same circle); the ticks of an event on "Skip" are
       shown, not changeable; the opened event offers "Skip" too.
    (3.345.0) Run with S971 off: since then a click never goes onto Skip (levelcycle3345)."""
    orig, rel = join_release()

    def rel2():
        d = rel()
        d['extraartists'].append({'name': 'Arr Man', 'anv': '', 'role': 'Arranged By', 'tracks': '', 'id': 3075, 'join': ''})
        return d
    H.ARTISTS[3075] = (H.uid('dddddddd', 85), 'Arr Man')
    H.discogs_release = rel2
    # MusicBrainz's instrument on the release (44) and the arranger of a recording (297 there; the harness's 297 is the work's) and
    # of a release (295), as on MusicBrainz – for this case only (caserun restores the harness)
    H.lt(44, '67555849-61e5-455b-96e3-29733f0115f5', 'instrument', 'artist', 'release', (14, 1, 194, 596))
    H.lt(1297, '22661fb8-cdb7-4f67-8385-b2a8be6c9f0d', 'arranger', 'artist', 'recording', (1,))
    H.lt(295, '34d5334e-a4c8-4b65-a5f8-bbcc9c81d13d', 'arranger', 'artist', 'release', (1,))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    LV = "(sel) => [...document.querySelectorAll(sel + ' [data-act=em-evlevel-next]')].map(b => [b.dataset.n, b.dataset.level, b.title])"
    ROWS = "(name) => [...document.querySelectorAll('section.dci-group')].filter(g => g.querySelector('.dci-gname strong').textContent.trim() === name).flatMap(g => [...g.querySelectorAll('tr.dci-row')].map(tr => { const b = tr.querySelector('[data-act=level][aria-pressed=true], .dci-cl-level[data-level]'); return b ? b.dataset.level : null; }))"
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            H.ENTRIES_VIEW = 'matrix'
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False, view='compact')
            pg.evaluate("localStorage.setItem('dci-rules-off', JSON.stringify(['S150', 'S971']))")
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 1200)
            solo = sec_sel(pg, 'Solo Man')
            seq = [pg.evaluate(LV, solo)]
            skip_line = None
            for k in range(3):
                pg.click(f'{solo} [data-act=em-evlevel-next][data-n="1"]'); H.settle(pg, 400)
                seq.append(pg.evaluate(LV, solo))
                if k == 1:
                    skip_line = pg.evaluate("(sel) => { const l = document.querySelector(sel + ' .dci-em-cl.dci-em-skip[data-emskip]'); return l ? l.textContent.replace(/\\s+/g, ' ').trim().slice(0, 40) : null; }", solo)
            levels = [s0[0][1] if s0 else None for s0 in seq]
            tracks = pg.evaluate("(sel) => (document.querySelector(sel + ' .dci-em-cl[data-emev] .dci-cl-tracks') || {}).textContent", solo)
            print('A) Ebenen:', levels, '| Tooltip:', seq[0][0][2] if seq[0] else None, '| Skip am Platz:', skip_line, '| Tracks danach:', tracks)
            # ((3.245.0, S619) the hint of Ctrl/⌘ + click after it)
            results.append(levels == ['recording', 'release', 'skip', 'recording'] and seq[0][0][2].split(' · ')[0].endswith('“Release”')
                           and skip_line and skip_line.startswith('① Skip') and seq[2][0][2].endswith('“Recording” again'))
            # B) the arranger: Work in the circle
            arr = sec_sel(pg, 'Arr Man')
            a0 = pg.evaluate(LV, arr)
            steps = [a0[0][1] if a0 else None]
            for _ in range(3):
                cur = pg.evaluate(LV, arr)
                if not cur:
                    break
                pg.click(f'{arr} [data-act=em-evlevel-next][data-n="1"]'); H.settle(pg, 500)
                cur = pg.evaluate(LV, arr)
                steps.append(cur[0][1] if cur else 'work?')
            wrows = pg.evaluate("[...document.querySelectorAll('th.dci-mx-col')].map(t => t.textContent).join(' ').includes('Arr Man')")
            print('B) Arrangeur:', steps, '| in der Werke-Matrix:', wrows)
            results.append(steps[0] == 'recording' and 'release' in steps and steps[-1] == 'work?' and wrows)
            # D) (3.44.1, review) Part Man has two events (all tracks, track 2): ① to Release – the events sort anew, the focus stays
            # on the level of the event clicked (now ② Release)
            part = sec_sel(pg, 'Part Man')
            d0 = pg.evaluate(LV, part)
            pg.click(f'{part} [data-act=em-evlevel-next][data-n="1"]'); H.settle(pg, 400)
            d1 = pg.evaluate(LV, part)
            foc = pg.evaluate("(() => { const b = document.activeElement; return b && b.dataset.act === 'em-evlevel-next' ? [b.dataset.n, b.dataset.level] : null; })()")
            print('D) Part Man:', [x[:2] for x in d0], '→', [x[:2] for x in d1], '| Fokus:', foc)
            results.append([x[1] for x in d0] == ['recording', 'recording'] and [x[1] for x in d1] == ['recording', 'release'] and foc == ['2', 'release'])
            print('Fehler:', errs)
            results.append(not errs)
            pg.evaluate("localStorage.setItem('dci-view', JSON.stringify('full')); localStorage.removeItem('dci-remember:%s')" % H.REL)
            pg.close()
            # C) the full matrix
            pg2, errs2 = H.open_mb_edit(ctx, companion=False, view='full')
            pg2.on('dialog', lambda d: d.accept())
            pg2.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg2)
            H.wait_for(pg2, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg2, 1200)
            solo2 = sec_sel(pg2, 'Solo Man')
            h0 = pg2.evaluate("(sel) => [...document.querySelectorAll(sel + ' th.dci-em-ev [data-act=em-evlevel-next]')].map(b => b.dataset.level)", solo2)
            pg2.click(f'{solo2} th.dci-em-ev [data-act=em-evlevel-next][data-n="1"]'); H.settle(pg2, 400)
            pg2.click(f'{solo2} th.dci-em-ev [data-act=em-evlevel-next][data-n="1"]'); H.settle(pg2, 400)
            h1 = pg2.evaluate("(sel) => { const th = document.querySelector(sel + ' th.dci-em-evskip'); const t = [...document.querySelectorAll(sel + ' td.dci-em-c-skip input')]; return th ? [th.textContent.replace(/\\s+/g, ' ').trim(), t.length, t.every(x => x.disabled), t.some(x => x.checked)] : null; }", solo2)
            pg2.click(f'{solo2} th.dci-em-ev [data-act=em-evlevel-next][data-n="1"]'); H.settle(pg2, 400)
            pg2.click(f'{solo2} th.dci-em-ev [data-act=em-evopen]'); H.settle(pg2, 300)
            seg = pg2.evaluate("(sel) => [...document.querySelectorAll(sel + ' [data-act=em-evlevel]')].map(b => b.dataset.level)", solo2)
            # E) (3.44.1, review) Part Man: ① (all tracks, electric guitar) on Skip; the guitar line ticked into ② (track 2) – a row of
            # its own, the skipped event keeps its row (until 3.44.0 the skipped row was taken for it)
            part2 = sec_sel(pg2, 'Part Man')
            # the guitar line: the one whose tick is in the event of all tracks (the piano is on track 2 only) – the last line
            gl = pg2.evaluate("(sel) => { const ls = [...document.querySelectorAll(sel + ' tr.dci-em-line')]; return ls.length ? ls[ls.length - 1].dataset.line : null; }", part2)
            GEV = "([sel, line]) => { const x = [...document.querySelectorAll(sel + ' tr.dci-em-line[data-line=\"' + line + '\"] input[data-f=em-tick]')].find(i => i.checked); return x ? x.dataset.ev : null; }"
            # (clicked until the guitar's event is on Skip – the page may have come back remembered from the compact one)
            for _ in range(4):
                ev = pg2.evaluate(GEV, [part2, gl])
                if not ev or ev.startswith('skip|'):
                    break
                pg2.evaluate("([sel, ev]) => { const b = [...document.querySelectorAll(sel + ' th.dci-em-ev [data-act=em-evlevel-next]')].find(x => x.dataset.ev === ev); if (b) b.click(); }", [part2, ev])
                H.settle(pg2, 400)
            heads = pg2.evaluate("(sel) => [...document.querySelectorAll(sel + ' th.dci-em-ev')].map(th => th.classList.contains('dci-em-evskip') ? 'skip' : 'ev')", part2)
            box = pg2.evaluate("([sel, line]) => [...document.querySelectorAll(sel + ' tr.dci-em-line[data-line=\"' + line + '\"] input[data-f=em-tick]')].map(x => [x.dataset.ev.startsWith('skip|'), x.checked, x.disabled])", [part2, gl])
            free = [i for i, x in enumerate(box) if not x[0] and not x[1]]
            if free:
                pg2.locator(f'{part2} tr.dci-em-line[data-line="{gl}"] input[data-f=em-tick]').nth(free[0]).check(); H.settle(pg2, 400)
            box2 = pg2.evaluate("([sel, line]) => [...document.querySelectorAll(sel + ' tr.dci-em-line[data-line=\"' + line + '\"] input[data-f=em-tick]')].map(x => [x.dataset.ev.startsWith('skip|'), x.checked])", [part2, gl])
            print('E) Köpfe:', heads, '| Gitarre vorher:', box, '| nachher:', box2)
            results.append('skip' in heads and free and [x for x in box2 if x[0]] == [[True, True]] and [x for x in box2 if not x[0]] == [[False, True]])
            print('C) Kopf:', h0, '| Skip:', h1, '| geöffnet:', seg, '| Fehler:', errs2)
            results.append(h0 and h0[0] == 'recording' and h1 and h1[0].startswith('① Skip') and h1[2] and h1[3] and seg == ['recording', 'release', 'skip'] and not errs2)
        finally:
            H.discogs_release = orig
            b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_viewbits():
    """Credits Importer 3.69.0 (collected items Z-WRL, Z-CIN, Z-CRY, Z-CMK; rules S101–S104).
    A) Z-CIN: Joey Bada$$ (piano, vocals – one event): the two chips one below the other in a block of their own (before: in one line).
    B) Z-WRL: Lina Notes ("Liner Notes", on the release): the line without "whole release".
    C) Z-CRY: "Nobody Known" (not in MusicBrainz): "Create artist …" yellow; Bass Man (found): no such button.
    D) Z-CMK: a click into the white field of Joey's line of the event: a jump on Discogs for Joey (the entry, two rows); (review) a
       button of the line (its level) jumps not; "Create artist …" really yellow (its background).
    E) Rules S101–S104 off: one line of chips, "whole release", the button as before, no jump from the line."""
    CRED = [('Joey Bada$$', 'Piano', 3103, ''), ('Joey Bada$$', 'Vocals', 3103, ''), ('Lina Notes', 'Liner Notes', 3104, ''), ('Nobody Known', 'Guitar', 3999, '')]
    for n, _r, i, _t in CRED[:3]:
        H.ARTISTS[i] = (H.uid('dddddddd', i - 2990), n)
    orig = H.discogs_release

    def rel():
        d = orig()
        d['extraartists'] = d['extraartists'] + [{'name': n, 'anv': '', 'role': r, 'tracks': t, 'id': i, 'join': ''} for n, r, i, t in CRED]
        return d
    H.discogs_release = rel
    view0 = H.ENTRIES_VIEW
    G = "(name) => [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name)"
    results = []

    def run(off=False):
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            H.ENTRIES_VIEW = 'matrix'
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=True, view='compact')
            pg.on('dialog', lambda d: d.accept())
            if off:
                pg.evaluate("localStorage.setItem('dci-rules-off', JSON.stringify(['S101', 'S102', 'S103', 'S104']))")
            pg.evaluate("window.__shows = []; document.addEventListener('dci:to-discogs', (e) => { try { const m = JSON.parse(e.detail); if (m.type === 'show') window.__shows.push(m); } catch (x) {} })")
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.settle(pg, 1500)
            out = {}
            out['chips'] = pg.evaluate(f"""(() => {{ const g = ({G})('Joey Bada$$'); if (!g) return null; const line = [...g.querySelectorAll('.dci-em-cl')].find(l => l.querySelectorAll('.dci-em-chip').length >= 2);
              if (!line) return null; const c = [...line.querySelectorAll('.dci-em-chip')].map(x => x.getBoundingClientRect().top); return {{ list: !!line.querySelector('.dci-em-cllist'), stacked: c[1] > c[0] + 5 }}; }})()""")
            out['lina'] = pg.evaluate(f"(() => {{ const g = ({G})('Lina Notes'); return g ? /whole release/.test(g.textContent) : null; }})()")
            out['create'] = pg.evaluate(f"""(() => {{ const g = ({G})('Nobody Known'); const b = g && g.querySelector('[data-act=artist-create]');
              const bm = ({G})('Bass Man'); return [b ? b.classList.contains('dci-create-miss') && getComputedStyle(b).backgroundColor !== 'rgb(255, 255, 255)' : null, !!(bm && bm.querySelector('[data-act=artist-create]'))]; }})()""")
            pg.evaluate("window.__shows = []")
            pg.evaluate(f"""(() => {{ const g = ({G})('Joey Bada$$'); const line = [...g.querySelectorAll('.dci-em-cl')].find(l => l.querySelectorAll('.dci-em-chip').length >= 2);
              const r = line.getBoundingClientRect(); line.dispatchEvent(new MouseEvent('click', {{ bubbles: true, clientX: r.right - 4, clientY: r.top + 4 }})); }})()""")
            H.settle(pg, 800)
            out['shows'] = pg.evaluate("window.__shows.map(m => [m.artistName, m.role])")
            # ((review) a button of the line jumps not; a chip: its own row
            pg.evaluate("window.__shows = []")
            pg.evaluate(f"""(() => {{ const g = ({G})('Joey Bada$$'); const b = g.querySelector('.dci-em-cl .dci-cl-level, .dci-em-cl button'); if (b) b.dispatchEvent(new MouseEvent('click', {{ bubbles: true }})); }})()""")
            H.settle(pg, 700)
            out['btn'] = pg.evaluate("window.__shows.length")
            out['errs'] = errs
            b.close()
            return out

    try:
        o = run()
        print('A)', o['chips'], '| B)', o['lina'], '| C)', o['create'], '| D)', o['shows'], o['errs'])
        results.append(o['chips'] == {'list': True, 'stacked': True})
        results.append(o['lina'] is False)
        results.append(o['create'] == [True, False])
        results.append(o['shows'] and o['shows'][-1][0] == 'Joey Bada$$' and o['shows'][-1][1] == '' and o['btn'] == 0 and not o['errs'])
        o2 = run(off=True)
        print('E)', o2['chips'], o2['lina'], o2['create'], o2['shows'])
        results.append(o2['chips'] and not o2['chips']['list'] and o2['lina'] is True and o2['create'][0] is False and not o2['shows'])
    finally:
        H.ENTRIES_VIEW = view0
        H.discogs_release = orig
        for _n, _r, i, _t in CRED[:3]:
            H.ARTISTS.pop(i, None)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_dnd378():
    """Credits Importer 3.78.0 (collected item Z-DND): drag & drop the same everywhere – a drop adds (what is there stays), ⇧ Shift
    replaces; a drop that changed something says so, with ↶; ⠿ picks a chip for clicks and Enter (no mouse needed).
    A) Compact, by event: a pool date dropped onto "no date" in the short line of Solo Man's ① – the event gets it; a second
       date dropped there: ① keeps its date, ② has the new one; ↶ – one event again.
    B) Rows: a pool date dropped onto Guitar Guy's date field (1999): it stays, the new date gets a row of its own ("… a row of its
       own – its date 1999 stays"); ↶ of the drop: the row is gone; with ⇧ Shift: replaced; ↶ after a change (the row on Skip):
       not undone, said so.
    C) Works matrix: a pool date onto the head of a column – set, with ↶; another date without ⇧: "already has a date … ⇧ Shift" and
       nothing changed; with ⇧ Shift: replaced.
    D) ⠿ of a pool date: the places are marked (picking) and a line says what to do; a click on Keys Guy's date: set; Enter on Bass
       Man's date button: set; Esc ends it.
    E) A chip let go over the edit note of the page: the drop is cancelled (nothing typed into it)."""
    from common_rows import date_field
    orig, rel = join_release()
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            # --- A) compact, by event
            H.discogs_release = rel
            H.ENTRIES_VIEW = 'matrix'
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 800)
            chips = pg.evaluate("[...document.querySelectorAll('.dci-pchip-date')].map(c => c.dataset.id)")
            d1, d2 = chips[0], chips[-1]
            pg.click('.dci-head [data-act=view-toggle]')
            H.wait_for(pg, "!!document.querySelector('.dci-em-cl[data-emev] .dci-cl-date[data-evdrop]')", 15)
            solo = sec_sel(pg, 'Solo Man')
            SHORT = "(sel) => [...document.querySelectorAll(sel + ' .dci-em-cl[data-emev] .dci-cl-date')].map(x => x.textContent.trim())"
            a0 = pg.evaluate(SHORT, solo)
            pg.evaluate(DROP, [f'.dci-pchip-date[data-id="{d1}"]', f'{solo} .dci-cl-date[data-evdrop]', False])
            H.wait_ok(pg, f"(() => {{ const x = document.querySelector({solo + ' .dci-cl-date[data-evdrop]'!r}); return !!x && x.textContent.trim() !== 'no date'; }})()", 10)
            a1 = pg.evaluate(SHORT, solo)
            pg.evaluate(DROP, [f'.dci-pchip-date[data-id="{d2}"]', f'{solo} .dci-cl-date[data-evdrop]', False])
            H.wait_ok(pg, f"document.querySelectorAll({solo + ' .dci-em-cl[data-emev]'!r}).length === 2", 10)
            a2 = pg.evaluate(SHORT, solo)
            pg.click('[data-act=em-undo]')
            H.wait_ok(pg, f"document.querySelectorAll({solo + ' .dci-em-cl[data-emev]'!r}).length === 1", 10)
            a3 = pg.evaluate(SHORT, solo)
            print('A) kurze Zeile:', a0, '→', a1, '| zweites Datum:', a2, '| ↶:', a3, '| Fehler:', errs)
            results.append(a0 == ['no date'] and len(a1) == 1 and a1[0] != 'no date' and len(a2) == 2 and a1[0] in a2 and a3 == a1 and not errs)
            ctx.close()

            # --- B–E) rows (the classic view), the works matrix
            H.discogs_release = orig
            H.ENTRIES_VIEW = 'legacy'
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 800)
            idof = lambda text: pg.evaluate(f"[...document.querySelectorAll('.dci-pchip-date')].find(c => c.querySelector('.dci-chip-main') && __chipText(c.querySelector('.dci-chip-main')).trim().startsWith({text!r})).dataset.id")
            rows = lambda name: pg.locator('.dci-group').filter(has=pg.locator('.dci-gname', has_text=name)).first.locator('tr.dci-row')
            dsel = lambda name, k=0: f'tr[data-row="{rows(name).nth(k).get_attribute("data-row")}"] .dci-c-date'
            msgs = lambda: [m.replace('\n', ' ') for m in pg.locator('.dci-msg').all_inner_texts()]
            perf, mix = idof('Performance 1 ·'), idof('Mix 1')
            rows('Guitar Guy').first.locator('[data-act=date-open]').click(); pg.keyboard.type('1999'); H.settle(pg, 300)
            n0 = rows('Guitar Guy').count()
            pg.evaluate(DROP, [f'.dci-pchip-date[data-id="{perf}"]', dsel('Guitar Guy'), False])
            H.wait_ok(pg, f"document.querySelectorAll('.dci-group').length && [...document.querySelectorAll('.dci-msg')].some(m => /a row of its own/.test(m.textContent))", 10)
            n1 = rows('Guitar Guy').count()
            b1 = [date_field(rows('Guitar Guy').nth(k), 'rd-by') for k in range(n1)]
            m1 = [m for m in msgs() if 'a row of its own' in m]
            pg.click('.dci-msg [data-act=drop-undo]')
            H.wait_ok(pg, "!document.querySelector('[data-act=drop-undo]')", 10)
            n2 = rows('Guitar Guy').count()
            pg.evaluate(DROP, [f'.dci-pchip-date[data-id="{perf}"]', dsel('Guitar Guy'), True])
            H.settle(pg, 400)
            b3 = (rows('Guitar Guy').count(), date_field(rows('Guitar Guy').first, 'rd-by'), date_field(rows('Guitar Guy').first, 'rd-bm'))
            # ((review) ↶ only while nothing changed since the drop: the row put on Skip – not undone, said so)
            rows('Guitar Guy').first.locator('[data-act=level][data-level=skip]').click()
            H.settle(pg, 300)
            pg.click('.dci-msg [data-act=drop-undo]')
            H.settle(pg, 300)
            stale = [m for m in msgs() if 'Not undone' in m]
            print('B) Zeilen:', n0, '→', n1, b1, m1[:1], '| ↶:', n2, '| mit ⇧:', b3, '| ↶ nach einer Änderung:', stale[:1])
            results.append(n1 == n0 + 1 and b1[0] == '1999' and '2001' in b1[1:] and len(m1) == 1 and '1999' in m1[0] and n2 == n0 and b3 == (n0, '2001', '03') and len(stale) == 1)
            rows('Guitar Guy').first.locator('[data-act=level]').first.click()
            H.settle(pg, 300)
            # C) works matrix: the head of a column
            HEAD = "(document.querySelector('[data-colhead] .dci-mx-datechip') || { textContent: '' }).textContent.trim()"
            pg.evaluate(DROP, [f'.dci-pchip-date[data-id="{perf}"]', '[data-colhead]:not(.dci-mx-locked) .dci-mx-card', False])
            H.settle(pg, 400)
            c1 = (pg.evaluate(HEAD), pg.locator('[data-act=drop-undo]').count())
            pg.evaluate(DROP, [f'.dci-pchip-date[data-id="{mix}"]', '[data-colhead]:not(.dci-mx-locked) .dci-mx-card', False])
            H.settle(pg, 400)
            c2 = (pg.evaluate(HEAD), [m for m in msgs() if 'already has a date' in m][:1])
            pg.evaluate(DROP, [f'.dci-pchip-date[data-id="{mix}"]', '[data-colhead]:not(.dci-mx-locked) .dci-mx-card', True])
            H.settle(pg, 400)
            c3 = pg.evaluate(HEAD)
            print('C) Spaltenkopf:', c1, '| ohne ⇧:', c2, '| mit ⇧:', c3)
            results.append('2001-03-01' in c1[0] and c1[1] == 1 and c2[0] == c1[0] and len(c2[1]) == 1 and 'Shift' in c2[1][0] and '2001-05' in c3)
            # D) ⠿: clicks and Enter
            pg.click(f'.dci-pchip-date[data-id="{perf}"] [data-act=dm-pick]')
            H.settle(pg, 300)
            d0 = pg.evaluate("[document.getElementById('dci-overlay').classList.contains('dci-dm-picking'), (document.querySelector('.dci-dm-pickhint') || { textContent: '' }).textContent]")
            keys0 = date_field(rows('Keys Guy').first, 'rd-bm')
            pg.locator(dsel('Keys Guy')).click()
            H.settle(pg, 400)
            keys1 = (date_field(rows('Keys Guy').first, 'rd-by'), date_field(rows('Keys Guy').first, 'rd-bm'))
            bass0 = date_field(rows('Bass Man').first, 'rd-by')
            btn = rows('Bass Man').first.locator('.dci-c-date button').first
            btn.focus()
            pg.keyboard.press('Enter')
            H.settle(pg, 400)
            bass1 = (date_field(rows('Bass Man').first, 'rd-by'), date_field(rows('Bass Man').first, 'rd-bm'))
            pg.keyboard.press('Escape')
            H.settle(pg, 300)
            d1x = pg.evaluate("document.getElementById('dci-overlay').classList.contains('dci-dm-picking')")
            print('D) ⠿:', d0, '| Keys Guy:', keys0, '→', keys1, '| Bass Man:', bass0, '→', bass1, '| Esc:', d1x)
            results.append(d0[0] and 'picked' in d0[1] and keys1 == ('2001', '03') and bass1 == ('2001', '03') and d1x is False)
            # E) let go over the edit note
            e1 = pg.evaluate(f"""() => {{ const s = document.querySelector('.dci-pchip-date[data-id="{mix}"]'); const t = document.getElementById('edit-note-text');
      if (!s || !t) return null; const dt = new DataTransfer(); s.dispatchEvent(new DragEvent('dragstart', {{ bubbles: true, dataTransfer: dt }}));
      const ok = t.dispatchEvent(new DragEvent('drop', {{ bubbles: true, cancelable: true, dataTransfer: dt }}));
      s.dispatchEvent(new DragEvent('dragend', {{ bubbles: true, dataTransfer: dt }})); return [ok, t.value]; }}""")
            print('E) Bearbeitungsnotiz:', e1, '| Fehler:', errs)
            results.append(e1 is not None and e1[0] is False and mix not in e1[1] and not errs)
        finally:
            H.discogs_release = orig
            H.ENTRIES_VIEW = 'legacy'
            for _n, _r, i, _t in JOIN_CREDITS:
                H.ARTISTS.pop(i, None)
            b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_rlv383():
    """Credits Importer 3.83.0 (collected item Z-RLV, rule S124): staged, then changed in the dashboard – staged again.
    A) Bob Producer (producer, on the 4 recordings) staged, then his level switched to Release and staged again: the four recording
       relationships are taken out of the editor, one on the release added.
    B) Staged again on the recordings (the level back), one of them changed in the relationship editor itself (its credit), then the
       level to Release once more: all four taken out (until 3.82.0 the changed one stayed – "to remove by hand"), a message names it.
    C) The type changed (producer → mix, Release back to Recording first): replaced in place (no second relationship).
    D) (review) One of them taken out in the relationship editor itself, then the credit changed in the dashboard: added anew (until
       the review "changed in the editor itself" – never staged again).
    E) (review) One's type changed in the relationship editor itself (mix → producer), then the credit: the dashboard's type again
       (until the review the type of the editor stayed), a message names it."""
    import common_rows as C
    BOB = H.ARTISTS[3005][0]
    BOB_ADDED = f"""MB.relationshipEditor.state.added.filter(r => (r.entity0 || {{}}).gid === '{BOB}' || (r.entity1 || {{}}).gid === '{BOB}').map(r => [r.linkTypeID, ((r.entity0 || {{}}).gid === '{BOB}' ? r.entity1 : r.entity0).entityType])"""
    H.lt(30, H.LTS[30]['gid'], 'producer', 'artist', 'release', (1, 526))
    H.lt(143, H.LTS[143]['gid'], 'mix', 'artist', 'recording', (1, 526))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_still(pg, "document.body.innerHTML", 15, 300)
        key = pg.evaluate("[...document.querySelectorAll('section.dci-group')].find(s => /Bob Producer/.test(s.querySelector('.dci-gname').textContent)).dataset.group")

        def level(lv):
            pg.locator(f'section.dci-group[data-group="{key}"] [data-act=level][data-level={lv}]').first.evaluate('b => b.click()')
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
        C.stage(pg)
        a0 = pg.evaluate(BOB_ADDED)
        level('release')
        C.stage(pg)
        a1 = pg.evaluate(BOB_ADDED)
        print('A)', a0, '→', a1)
        results.append(sorted(a0) == [[141, 'recording']] * 4 and a1 == [[30, 'release']])
        level('recording')
        C.stage(pg)
        b0 = pg.evaluate(BOB_ADDED)
        # (one of them changed in the editor itself: its credit)
        pg.evaluate(f"""(() => {{ const st = MB.relationshipEditor.state; const i = st.added.findIndex(r => r.linkTypeID === 141 && ((r.entity0 || {{}}).gid === '{BOB}' || (r.entity1 || {{}}).gid === '{BOB}'));
          const added = [...st.added]; added[i] = {{ ...added[i], entity0_credit: 'Bobby P.' }}; MB.relationshipEditor.state = {{ ...st, added }}; }})()""")
        level('release')
        C.stage(pg)
        b1 = pg.evaluate(BOB_ADDED)
        msgs = pg.evaluate("[...document.querySelectorAll('.dci-msg')].map(m => m.textContent).join(' | ')")
        print('B)', b0, '→', b1, '|', [m for m in msgs.split(' | ') if 'editor itself' in m][:2])
        results.append(sorted(b0) == [[141, 'recording']] * 4 and b1 == [[30, 'release']] and 'replaced by what the dashboard has now' in msgs and 'remove by hand' not in msgs)
        level('recording')
        C.stage(pg)
        rid = pg.evaluate(f"document.querySelector('section.dci-group[data-group=\"{key}\"] tr.dci-row').dataset.row")
        pg.select_option(f'tr[data-row="{rid}"] [data-f=type]', label='mix')
        H.wait_still(pg, "document.body.innerHTML", 10, 200)
        C.stage(pg)
        c1 = pg.evaluate(BOB_ADDED)
        print('C)', c1)
        results.append(sorted(c1) == [[143, 'recording']] * 4)
        BOB_CRED = f"""MB.relationshipEditor.state.added.filter(r => (r.entity0 || {{}}).gid === '{BOB}' || (r.entity1 || {{}}).gid === '{BOB}').map(r => [r.linkTypeID, r.entity0_credit || r.entity1_credit || ''])"""

        def credit(v):
            f = pg.locator(f'section.dci-group[data-group="{key}"] [data-f=credit]').first
            f.fill(v)
            f.evaluate("e => e.dispatchEvent(new Event('change', { bubbles: true }))")
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
        # D) (review) one taken out in the editor itself, then the credit changed: added anew (until the review "changed there")
        pg.evaluate(f"""(() => {{ const st = MB.relationshipEditor.state; const i = st.added.findIndex(r => r.linkTypeID === 143 && (r.entity0 || {{}}).gid === '{BOB}');
          MB.relationshipEditor.state = {{ ...st, added: st.added.filter((_, k) => k !== i) }}; }})()""")
        credit('B. Producer')
        C.stage(pg)
        d1 = pg.evaluate(BOB_CRED)
        print('D)', d1)
        results.append(sorted(d1) == [[143, 'B. Producer']] * 4)
        # E) (review) one's type changed in the editor itself (→ producer), then the credit: the dashboard's type again, named
        pg.evaluate(f"""(() => {{ const st = MB.relationshipEditor.state; const i = st.added.findIndex(r => r.linkTypeID === 143 && (r.entity0 || {{}}).gid === '{BOB}');
          const added = [...st.added]; added[i] = {{ ...added[i], linkTypeID: 141 }}; MB.relationshipEditor.state = {{ ...st, added }}; }})()""")
        credit('Bob P.')
        C.stage(pg)
        e1 = pg.evaluate(BOB_CRED)
        msgs = pg.evaluate("[...document.querySelectorAll('.dci-msg')].map(m => m.textContent).join(' | ')")
        print('E)', e1, 'replaced by what the dashboard has now' in msgs)
        results.append(sorted(e1) == [[143, 'Bob P.']] * 4 and 'replaced by what the dashboard has now' in msgs)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_arq386():
    """Credits Importer 3.86.0 (collected item Z-ARQ, rule S134): "＋ Another role" asks the relationship type.
    A) Rows (the classic view), Bob Producer: the question below his name – a search field, the types by level (Recording first,
       "performer", "instrument" … the common ones first); "mix" typed: only types with "mix"; "mix" chosen: a row "mix" on the
       recordings, the question gone.
    B) The matrix of an entry (Solo Man of the release of case dnd378): his events to tick, the first ticked; all ticked, "producer"
       chosen: a line "producer" on each (their tracks).
    C) "Type a role yourself (e.g. Pressed By)": as until 3.85.0 – a new row, its role field focused; Esc closes the question.
    D) Rule S134 off: no question, the row at once.
    E) (review) One question at a time – another entry's "＋ Another role" closes the first; Enter in the search takes the first type."""
    orig, rel = join_release()
    ROWTYPES = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname').textContent.includes(name));
      return g ? [...g.querySelectorAll('tr.dci-row')].map(r => { const t = r.querySelector('[data-f=type]'); return [(t && t.selectedOptions[0] || {}).text || '', (r.querySelector('[data-act=level][aria-pressed=true]') || { dataset: {} }).dataset.level || '']; }) : null; }"""
    results = []

    def open_page(p, view, off=False):
        H.ENTRIES_VIEW = view
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        if off:
            pg.evaluate("localStorage.setItem('dci-rules-off', JSON.stringify(['S134']))")
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 300)
        return b, pg, errs

    sel = lambda name: f"[...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname').textContent.includes({name!r}))"
    try:
        with sync_playwright() as p:
            H.discogs_release = orig
            b, pg, errs = open_page(p, 'legacy')
            n0 = len(pg.evaluate(ROWTYPES, 'Bob Producer'))
            pg.evaluate(f"{sel('Bob Producer')}.querySelector('[data-act=add-role]').click()")
            H.wait_for(pg, "!!document.querySelector('[data-el=arq]')", 10)
            lv = pg.evaluate("[...document.querySelectorAll('[data-el=arq] [data-arqlv]')].map(x => x.dataset.arqlv)")
            first = pg.evaluate("[...document.querySelectorAll('[data-el=arq] [data-arqlv=recording] [data-act=arq-pick]')].slice(0, 3).map(b => b.dataset.type)")
            focused = pg.evaluate("document.activeElement && document.activeElement.dataset.f")
            pg.keyboard.type('mix')
            H.settle(pg, 200)
            found = pg.evaluate("[...document.querySelectorAll('[data-el=arq] [data-act=arq-pick]')].map(b => b.dataset.type)")
            pg.locator('[data-el=arq] [data-arqlv=recording] [data-act=arq-pick][data-type=mix]').click()
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            rows = pg.evaluate(ROWTYPES, 'Bob Producer')
            print('A)', lv, first, focused, found, rows[n0:], pg.evaluate("!!document.querySelector('[data-el=arq]')"))
            results.append(lv[:1] == ['recording'] and first[:2] == ['performer', 'instrument'] and focused == 'arq-q' and found and all('mix' in t for t in found)
                           and rows[n0:] == [['mix', 'recording']] and not pg.evaluate("!!document.querySelector('[data-el=arq]')"))
            # C) typed by hand; Esc
            pg.evaluate(f"{sel('Bob Producer')}.querySelector('[data-act=add-role]').click()")
            H.wait_for(pg, "!!document.querySelector('[data-el=arq]')", 10)
            pg.keyboard.press('Escape')
            H.settle(pg, 200)
            esc = pg.evaluate("!!document.querySelector('[data-el=arq]')")
            pg.evaluate(f"{sel('Bob Producer')}.querySelector('[data-act=add-role]').click()")
            H.wait_for(pg, "!!document.querySelector('[data-el=arq]')", 10)
            pg.click('[data-el=arq] [data-act=arq-free]')
            H.settle(pg, 300)
            c = pg.evaluate("document.activeElement && document.activeElement.dataset.f")
            print('C)', esc, c)
            results.append(not esc and c == 'role-text')
            # E) (review) one question at a time (another entry's closes it); Enter takes the first type found
            pg.evaluate(f"{sel('Bob Producer')}.querySelector('[data-act=add-role]').click()")
            H.wait_for(pg, "!!document.querySelector('[data-el=arq]')", 10)
            pg.evaluate(f"{sel('Guitar Guy')}.querySelector('[data-act=add-role]').click()")
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            boxes = pg.evaluate("[...document.querySelectorAll('[data-el=arq]')].map(x => x.closest('[data-group]').querySelector('.dci-gname').textContent.includes('Guitar Guy'))")
            n2 = len(pg.evaluate(ROWTYPES, 'Guitar Guy'))
            pg.keyboard.type('mix')
            pg.keyboard.press('Enter')
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            e = pg.evaluate(ROWTYPES, 'Guitar Guy')[n2:]
            print('E)', boxes, e)
            results.append(boxes == [True] and e == [['mix', 'recording']])
            results.append(not errs)
            b.close()
        with sync_playwright() as p:
            H.discogs_release = rel
            b, pg, errs = open_page(p, 'matrix')
            pg.evaluate(f"{sel('Solo Man')}.querySelector('[data-act=add-role]').click()")
            H.wait_for(pg, "!!document.querySelector('[data-el=arq]')", 10)
            evs = pg.evaluate("[...document.querySelectorAll('[data-el=arq] [data-f=arq-ev]')].map(x => x.checked)")
            pg.evaluate("document.querySelectorAll('[data-el=arq] [data-f=arq-ev]').forEach(x => { if (!x.checked) x.click(); })")
            pg.locator('[data-el=arq] [data-arqlv=recording] [data-act=arq-pick][data-type=producer]').click()
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            # ([Z-EMTYPE] 3.108.0) the role of a line a choice: its chosen type
            added = pg.evaluate(f"[...{sel('Solo Man')}.querySelectorAll('tr[data-rows]')].map(x => {{ const r = x.querySelector('select.dci-em-role'); return r ? r.selectedOptions[0].textContent.trim() : x.textContent.replace(/\\s+/g, ' ').trim(); }}).filter(t => /^producer/.test(t))")
            print('B)', evs, added)
            results.append(len(evs) >= 1 and evs[0] and not any(evs[1:]) and len(added) == len(evs))
            results.append(not errs)
            b.close()
        with sync_playwright() as p:
            H.discogs_release = orig
            b, pg, errs = open_page(p, 'legacy', off=True)
            pg.evaluate(f"{sel('Bob Producer')}.querySelector('[data-act=add-role]').click()")
            H.settle(pg, 300)
            d = [pg.evaluate("!!document.querySelector('[data-el=arq]')"), pg.evaluate("document.activeElement && document.activeElement.dataset.f")]
            print('D)', d)
            results.append(d == [False, 'role-text'])
            b.close()
    finally:
        H.discogs_release = orig
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_arq387():
    """Credits Importer 3.87.0 (collected items Z-ARQ2, Z-ARQ3): "＋ Another role" of Bob Producer (rows, the classic view).
    A) The types as columns, one for each level in its colour (Recording first); a search without a hit on a level: that column left
       out ("mix": no column Work); nothing found: no column.
    B) "＋ New event": its tracks (all four ticked) – 1 and 2 off, a date typed (2020-05-05); "producer" of Recording: a row on
       tracks 3, 4 with that date.
    C) "instrument" chosen, "percussion" as its instrument: no role credit (until 3.86.0 "instrument").
    D) (review) Staged: the producer of the new event (tracks 3, 4, dated) beside Bob's producer without a date on all four.
    E) (review) A date that cannot be read ("soon"): a message, the types off; no track ("none"): the types off too."""
    import common_rows as C
    H.ENTRIES_VIEW = 'legacy'
    sel = lambda name: f"[...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname').textContent.includes({name!r}))"
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 300)

        def ask():
            pg.evaluate(f"{sel('Bob Producer')}.querySelector('[data-act=add-role]').click()")
            H.wait_for(pg, "!!document.querySelector('[data-el=arq]')", 10)
        COLS = "[...document.querySelectorAll('[data-el=arq] .dci-arq-col')].map(c => c.dataset.arqlv + ':' + (c.getAttribute('style') || '').includes('--dci-lvl-' + c.dataset.arqlv))"
        ask()
        a0 = pg.evaluate(COLS)
        pg.keyboard.type('mix')
        H.settle(pg, 200)
        a1 = pg.evaluate(COLS)
        pg.keyboard.type('qqq')
        H.settle(pg, 200)
        a2 = [pg.evaluate(COLS), pg.evaluate("document.querySelector('[data-el=arq-list]').textContent.trim().slice(0, 30)")]
        print('A)', a0, a1, a2)
        results.append(len(a0) >= 2 and a0[0] == 'recording:true' and all(x.endswith('true') for x in a0) and 'work:true' in a0 and 'work:true' not in a1 and a1 and a2[0] == [] and a2[1].startswith('No relationship type'))
        pg.keyboard.press('Escape')
        n0 = len(C.rows_of(pg, 'Bob Producer'))
        ask()
        pg.click('[data-el=arq] [data-f=arq-new]')
        H.settle(pg, 200)
        on0 = pg.evaluate("[...document.querySelectorAll('[data-el=arq-new] [data-act=arq-ntrack]')].map(b => b.getAttribute('aria-pressed'))")
        pg.click('[data-el=arq-new] [data-act=arq-ntrack][data-i="0"]')
        pg.click('[data-el=arq-new] [data-act=arq-ntrack][data-i="1"]')
        pg.fill('[data-el=arq-new] [data-f=arq-ndate]', '2020-05-05')
        pg.locator('[data-el=arq] [data-arqlv=recording] [data-act=arq-pick][data-type=producer]').click()
        H.wait_still(pg, "document.body.innerHTML", 10, 200)
        rows = C.rows_of(pg, 'Bob Producer')[n0:]
        tr = C.tracks_of_rows(pg, 'Bob Producer')
        print('B)', on0, rows, tr[-1:] if tr else tr)
        results.append(on0 == ['true'] * 4 and len(rows) == 1 and rows[0].endswith('2020-05-05') and (not tr or tr[-1] == [3, 4]))
        ask()
        pg.locator('[data-el=arq] [data-arqlv=recording] [data-act=arq-pick][data-type=instrument]').click()
        H.wait_still(pg, "document.body.innerHTML", 10, 200)
        rid = pg.evaluate(f"[...{sel('Bob Producer')}.querySelectorAll('tr.dci-row')].pop().dataset.row")
        f = pg.locator(f'tr[data-row="{rid}"] [data-f=primary]')
        f.fill('percussion')
        f.evaluate("e => e.dispatchEvent(new Event('change', { bubbles: true }))")
        H.wait_still(pg, "document.body.innerHTML", 10, 200)
        c = pg.evaluate(f"(() => {{ const e = document.querySelector('tr[data-row=\"{rid}\"] [data-f=role-credit]'); return e ? [e.value, e.placeholder] : null; }})()")
        print('C)', c)
        results.append(c is not None and c[0] == '' and 'instrument' not in (c[1] or '').lower())
        # D) (review) staged: the dated row beside the undated one of tracks 3, 4 – not merged into it (until the review lost)
        C.stage(pg)
        BOB = H.ARTISTS[3005][0]
        d = pg.evaluate(f"""MB.relationshipEditor.state.added.filter(r => r.linkTypeID === 141 && ((r.entity0 || {{}}).gid === '{BOB}' || (r.entity1 || {{}}).gid === '{BOB}'))
          .map(r => (r.begin_date || {{}}).year || 0)""")
        # E) (review) a date that cannot be read, or no track: a message, the types off
        ask()
        pg.click('[data-el=arq] [data-f=arq-new]')
        H.settle(pg, 200)
        pg.fill('[data-el=arq-new] [data-f=arq-ndate]', 'soon')
        e1 = pg.evaluate("[!document.querySelector('[data-el=arq-nerr]').hidden, [...document.querySelectorAll('[data-el=arq] .dci-arq-type')].every(b => b.disabled)]")
        pg.fill('[data-el=arq-new] [data-f=arq-ndate]', '')
        pg.click('[data-el=arq-new] [data-act=arq-nnone]')
        H.settle(pg, 200)
        e2 = pg.evaluate("[[...document.querySelectorAll('[data-el=arq] .dci-arq-type')].every(b => b.disabled), document.querySelector('[data-el=arq-nerr]').hidden]")
        pg.click('[data-el=arq] [data-act=arq-close]')
        H.settle(pg, 200)
        print('D)', sorted(d), 'E)', e1, e2)
        results.append(sorted(d) == [0, 0, 0, 0, 2020, 2020] and e1 == [True, True] and e2 == [True, True])
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_arr394():
    """Credits Importer 3.94.0 (Z-ARRL, Z-ARRD; rule S150): arrangements of works.
    A) Discogs "Arranged By – Writer Z" (no writing credits on the release): arranger on the works (the works matrix); the entry among
       "Writing credits and arrangements of the works" (after the other entries); its line "arranger · Work" – a click puts it back on
       "Recording", the entry among the others again; its level then clicks through Recording → Release → Work and stays a button.
    B) Discogs "Arranged By [Strings]": on the recordings (an arrangement for the recording).
    C) A text "All songs were arranged by Writer Z": on the works; "Arranged by Writer Z" alone: on the recordings (3.134.0, Z-DGEXCL: on the works too); (review) not a song
       word elsewhere in the line ("Melody Gardot - vocals, arrangements", "Vocals on tracks 2, 4 by Jane Doe, arranged by Writer Z").
    D) Bandcamp "All songs was written & arranged by Writer Z": arranger on the works (until 3.93.0 on the recordings)."""
    H.lt(9297, H.uid('1a1a1a1a', 9297), 'arranger', 'artist', 'recording', ())
    H.lt(9295, H.uid('1a1a1a1a', 9295), 'arranger', 'artist', 'release', ())
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    orig = H.discogs_release
    WZ = "[...document.querySelectorAll('section.dci-group')].find(g => /Writer Z/.test((g.querySelector('.dci-gname') || {}).textContent || ''))"
    STATE = f"""(() => {{ const g = {WZ}; if (!g) return null; const wo = !!g.closest('[data-el=workonly]');
      return [wo, [...g.querySelectorAll('[data-act=em-evlevel-next], [data-act=arr-level]')].map(x => x.textContent.trim()),
        (document.querySelector('[data-el=workonly] h3') || {{ textContent: '' }}).textContent.trim()]; }})()"""
    MXCOL = "[...document.querySelectorAll('.dci-works th')].map(x => x.textContent.replace(/\\s+/g, ' ').trim()).filter(t => /Writer Z/.test(t))"
    results = []

    def discogs(role):
        def rel():
            d = orig()
            for t in d['tracklist']:
                t['extraartists'] = []
            d['extraartists'].append({'name': 'Writer Z', 'anv': '', 'role': role, 'tracks': '', 'id': 3009, 'join': ''})
            return d
        return rel

    def open_pg(p):
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 300)
        return b, pg, errs

    try:
        H.ENTRIES_VIEW = 'matrix'
        # A) "Arranged By"
        H.discogs_release = discogs('Arranged By')
        with sync_playwright() as p:
            b, pg, errs = open_pg(p)
            pg.click('.dci-head [data-act=view-toggle]')
            H.settle(pg, 400)
            a0 = pg.evaluate(STATE)
            mx = pg.evaluate(MXCOL)
            seq = []
            for _ in range(4):
                pg.locator(f"section.dci-group:has(.dci-gname:has-text('Writer Z')) [data-act=em-evlevel-next], section.dci-group:has(.dci-gname:has-text('Writer Z')) [data-act=arr-level]").first.click()
                H.settle(pg, 400)
                seq.append(pg.evaluate(STATE))
            print('A)', a0, mx, '\n  ', seq)
            results.append(a0 == [True, ['Work'], 'Writing credits and arrangements of the works'] and len(mx) == 1 and 'arranger' in mx[0]
                           and [x[:2] for x in seq] == [[False, ['Recording']], [False, ['Release']], [True, ['Work']], [False, ['Recording']]] and not errs)
            b.close()
        # B) "Arranged By [Strings]"
        H.discogs_release = discogs('Arranged By [Strings]')
        with sync_playwright() as p:
            b, pg, errs = open_pg(p)
            pg.click('.dci-head [data-act=view-toggle]')
            H.settle(pg, 400)
            b0 = pg.evaluate(STATE)
            print('B)', b0)
            results.append(b0 is not None and b0[0] is False and b0[1] == ['Recording'])
            b.close()
        # C) texts
        H.discogs_release = orig
        out = []
        for text in ['All songs were arranged by Writer Z\nJane Doe: guitar', 'Arranged by Writer Z\nJane Doe: guitar',
                     'Melody Gardot - vocals, arrangements\nVocals on tracks 2, 4 by Jane Doe, arranged by Writer Z']:
            with sync_playwright() as p:
                b, pg, errs = open_pg(p)
                H.src_menu(pg, 'text-open')
                pg.fill('[data-f=text-src]', text)
                pg.click('[data-act=text-load]')
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
                H.wait_still(pg, "document.body.innerHTML", 10, 300)
                out.append([pg.evaluate(f"(() => {{ const g = {WZ}; return g ? !!g.closest('[data-el=workonly]') : null; }})()"), len(pg.evaluate(MXCOL))])
                b.close()
        print('C)', out)
        # ([Z-DGEXCL] 3.134.0) a line that is the bare "Arranged by X": on the works too (every source); a clause after other credits not
        results.append(out == [[True, 1], [True, 1], [False, 0]])
    finally:
        H.discogs_release = orig
    # D) Bandcamp
    album = 'https://testband.bandcamp.com/album/testalbum'
    H.BC_PAGES[album] = H.bc_page({'artist': 'Test Band', 'current': {'title': 'Testalbum', 'credits': 'All songs was written & arranged by Writer Z\n\nJane Doe: guitar',
                                  'about': '', 'release_date': '01 Jan 2023 00:00:00 GMT'},
                                  'trackinfo': [{'track_num': i + 1, 'title': t, 'duration': 180.0} for i, t in enumerate(H.TITLES)]}, band='Test Band')
    orig_ws = H.ws_release

    def ws(full=False):
        d = orig_ws(full)
        d['relations'] = [{'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': album}}]
        for m in d['media']:
            m['format'] = 'Digital Media'
        return d
    H.ws_release = ws
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            d = [pg.evaluate(f"(() => {{ const g = {WZ}; return g ? !!g.closest('[data-el=workonly]') : null; }})()"), pg.evaluate(MXCOL)]
            print('D)', d)
            results.append(d[0] is True and len(d[1]) == 1 and 'arranger' in d[1][0] and not errs)
            b.close()
    finally:
        H.ws_release = orig_ws
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_qgtr397():
    """Credits Importer 3.97.0 (collected item Z-QGTR): the questions of an instrument family also offer the family itself.
    A) Chips ▾: "Guitar" (Q002) – electric guitar · acoustic guitar · guitar; "Bass" (Q001) – … · bass guitar; "Horns" (Q013, horn
       set at once) – brass · wind instruments.
    B) "guitar" chosen for "Guitar": the chip "guitar" without "?" (the question answered – until 3.96.0 the word itself kept asking),
       ▾ offers the others (as for "Horns"); staged: guitar without a role credit.
    C) "wind instruments" chosen for "Horns": "wind instruments “horns”"."""
    H.ENTRIES_VIEW = 'matrix'
    H.attr(9152, 'horn', 14, 14)
    H.attr(9153, 'brass', 14, 14)
    H.attr(9154, 'wind instruments', 14, 14)
    H.attr(9155, 'bass guitar', 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    CREDITS = [('Low Man', 'Guitar, Bass, Horns', 3081)]
    for n, _r, i in CREDITS:
        H.ARTISTS[i] = (H.uid('dddddddd', i - 2990), n)
    orig = H.discogs_release

    def rel():
        d = orig()
        d['extraartists'] = [{'name': n, 'anv': '', 'role': r, 'tracks': '', 'id': i, 'join': ''} for n, r, i in CREDITS]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d

    H.discogs_release = rel
    CHIPS = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      return g ? [...g.querySelectorAll('.dci-em-cl .dci-em-chip')].map(c => ({ name: c.querySelector('.dci-em-chipname').textContent.replace(/\\s+/g, ' ').trim(),
        q: !!c.querySelector('.dci-em-chipq'), line: c.dataset.line })) : null; }"""
    MENU = "() => [...document.querySelectorAll('.dci-em-chipmenu button:not(.dci-em-lvopt)')].map(b => b.textContent.trim())"
    STAGED = """(() => MB.relationshipEditor.state.added.filter(r => r.entity0 && r.entity0.name === 'Low Man').map(r => (r.attributes && r.attributes.__tree ? r.attributes.__tree : [])
      .map(a => (a.type ? a.type.name : '') + (a.credited_as ? ' “' + a.credited_as + '”' : ''))).flat().filter((x, i, a) => a.indexOf(x) === i).sort())()"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 1500)
            pg.click('.dci-head [data-act=view-toggle]')
            H.settle(pg, 600)
            low = sec_sel(pg, 'Low Man')

            def menu_of(word):
                c = next((x for x in pg.evaluate(CHIPS, 'Low Man') or [] if word in x['name'].lower()), None)
                if not c or not c['q'] and word != 'horn':
                    return c, None
                btn = pg.locator(f'{low} .dci-em-chip[data-line="{c["line"]}"] .dci-em-chipq')
                if not btn.count():
                    return c, None
                btn.click(); H.settle(pg, 400)
                m = pg.evaluate(MENU)
                pg.keyboard.press('Escape'); H.settle(pg, 300)
                return c, m
            a0 = pg.evaluate(CHIPS, 'Low Man')
            g, mg = menu_of('guitar')
            ba, mb = menu_of('bass')
            print('A)', a0, '| Guitar:', mg, '| Bass:', mb)
            # ((3.142.0) the instrument as written comes first in its question – "guitar", "bass"; the case was not corrected then and failed unseen)
            results.append(mg == ['guitar', 'electric guitar', 'acoustic guitar'] and mb == ['bass', 'electric bass guitar', 'double bass', 'acoustic bass guitar', 'bass guitar'])
            pg.click(f'{low} .dci-em-chip[data-line="{g["line"]}"] .dci-em-chipq'); H.settle(pg, 400)
            pg.click(f'{low} .dci-em-chipmenu [data-act=instr-pick][data-instr="guitar"]'); H.settle(pg, 500)
            b0 = pg.evaluate(CHIPS, 'Low Man')
            g2 = next((x for x in b0 if x['name'].startswith('guitar') or x['name'] == '? guitar'), None)
            print('B)', b0)
            # (like "Horns": ▾ stays for the other answers, the "?" goes)
            results.append(bool(g2) and g2['name'] == 'guitar')
            # the Horns chip: horn set at once, its ▾ (no "?") offers brass and wind instruments
            h = next((x for x in b0 if 'horn' in x['name']), None)
            mh = None
            if h:
                pg.locator(f'{low} .dci-em-chip[data-line="{h["line"]}"] .dci-em-chipname').first.evaluate('x => 0')
                btn = pg.locator(f'{low} .dci-em-chip[data-line="{h["line"]}"] .dci-em-chipq')
                if btn.count():
                    btn.click(); H.settle(pg, 400)
                    mh = pg.evaluate(MENU)
                    if 'wind instruments' in (mh or []):
                        pg.click(f'{low} .dci-em-chipmenu [data-act=instr-pick][data-instr="wind instruments"]'); H.settle(pg, 500)
            c0 = pg.evaluate(CHIPS, 'Low Man')
            print('C)', h, mh, c0)
            results.append(mh == ['brass', 'wind instruments'] and any(x['name'] == 'wind instruments “horns”' for x in c0))
            H.stage_click(pg, least=3500)
            pg.evaluate("document.querySelectorAll('.dci-subdlg button').forEach(b => { if (/^no$|nein|not now/i.test(b.textContent.trim())) b.click(); })")
            d0 = pg.evaluate(STAGED)
            print('D)', d0)
            results.append('guitar' in d0 and 'wind instruments “horns”' in d0)
            print('Fehler:', errs)
            results.append(not errs)
        finally:
            H.discogs_release = orig
            b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_msyn397():
    """Credits Importer 3.97.0 (collected item Z-MSYN; rule S155, off and greyed): several models of one instrument of an entry on a
    recording – one instrument, the role credits joined by commas.
    Synth Man: "Synthesizer [Juno 6]" on tracks 1–2, "Synthesizer [Multipoly]" on tracks 1–3; Guitar Man: "Electric Guitar
    [Telecaster]" and "Electric Guitar [Les Paul]" on track 4.
    A) Matrix (joined): tracks 1–2 one synthesizer “juno 6, multipoly” each, track 3 synthesizer “multipoly” (until 3.96.0 the second
       row of the same relationship was left out – tracks 1–2 only “juno 6”); track 4 one electric guitar “Telecaster, Les Paul”.
    B) "Join the instruments … " off (⚙ Settings, stored): the same – the models of one instrument are still one relationship.
    C) Mapping rules: the quick switch S155 "… each role credit on its own" – off, disabled, its note below the switches; a click
       changes nothing; its checkbox in the list disabled."""
    CREDITS = [('Synth Man', 'Synthesizer [Juno 6]', 3091, '1 to 2'), ('Synth Man', 'Synthesizer [Multipoly]', 3091, '1 to 3'),
               ('Guitar Man', 'Electric Guitar [Telecaster]', 3092, '4'), ('Guitar Man', 'Electric Guitar [Les Paul]', 3092, '4')]
    for n, _r, i, _t in CREDITS:
        H.ARTISTS[i] = (H.uid('dddddddd', i - 2990), n)
    orig = H.discogs_release

    def rel():
        d = orig()
        d['extraartists'] = [{'name': n, 'anv': '', 'role': r, 'tracks': t, 'id': i, 'join': ''} for n, r, i, t in CREDITS]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    names = {H.uid('dddddddd', i - 2990): n for n, _r, i, _t in CREDITS}
    rec_no = {g: k + 1 for k, g in enumerate(H.REC)}

    def summary(rels):
        return sorted((names.get(r['a']) or names.get(r['b']) or '?', rec_no.get(r['b']) or rec_no.get(r['a']) or 0, tuple(sorted(r['attrs'])))
                      for r in rels if (names.get(r['a']) or names.get(r['b'])))
    # (the details of Discogs in lower case as before – "juno 6")
    # ([3.99.0, Z-JUNO] models of the mapping in Discogs's brackets as written: "Juno 6", "Multipoly")
    want = [('Guitar Man', 4, ('electric guitar [Telecaster, Les Paul]',)), ('Synth Man', 1, ('synthesizer [Juno 6, Multipoly]',)),
            ('Synth Man', 2, ('synthesizer [Juno 6, Multipoly]',)), ('Synth Man', 3, ('synthesizer [Multipoly]',))]
    results = []
    with sync_playwright() as p:
        H.BROWSER = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            ctx, pg, errs, mx, _label = staged_by(None, 'matrix')
            a0 = summary(mx)
            print('A) verbunden:', a0)
            results.append(a0 == want)
            ctx.close()
            H.ENTRIES_VIEW = 'matrix'
            ctx = H.new_context(H.BROWSER)
            ctx.add_init_script(script="try { localStorage.setItem('dci-join', 'false'); } catch (e) {}")
            pg, errs2 = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 1500)
            H.stage_click(pg, least=1500)
            b0 = summary(pg.evaluate(ADDED))
            print('B) einzeln:', b0)
            results.append(b0 == want)
            # C) the quick switch in "Mapping rules"
            pg.click('.dci-head [data-act=rules]')
            pg.wait_for_selector('#dci-rules [data-rsect=roles]')
            H.settle(pg, 300)
            QS = """(() => { const b = document.querySelector('#dci-rules [data-qs-toggle=S155]'); const n = document.querySelector('#dci-rules [data-qs-note=S155]');
              const c = document.querySelector('#dci-rules input[data-rule-on=S155]');
              return b ? [b.getAttribute('aria-pressed'), b.disabled, b.textContent.replace(/\\s+/g, ' ').trim(), n ? n.textContent : '', c ? c.disabled : null, c ? c.checked : null] : null; })()"""
            c0 = pg.evaluate(QS)
            if c0:
                pg.evaluate("document.querySelector('#dci-rules [data-qs-toggle=S155]').click()")
                H.settle(pg, 300)
            c1 = pg.evaluate(QS)
            print('C)', c0, c1)
            results.append(bool(c0) and c0[0] == 'false' and c0[1] is True and 'each role credit on its own' in c0[2] and 'Cannot be switched on yet' in c0[3]
                           and c0[4] is True and c0[5] is False and c1 == c0)
            print('Fehler:', errs, errs2)
            results.append(not errs and not errs2)
        finally:
            H.discogs_release = orig
            H.BROWSER.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



# [Z-ALIGN] (3.100.0) a person with an instrument and three roles of their own (recording level), one at the release level
ALIGN_CREDITS = [('Mix Man', 'Electric Guitar [Solo], Producer, Mixed By, Mastered By', 3075, '')]

# the geometry of an entry's matrix: its tables, the words of its head, per line its role, the centre of each event cell (None:
# the block does not show that event; '' no checkbox), its attributes (together: the words of the labels, separate: per column)
ALIGN = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
  if (!g) return null; const tbl = g.querySelector('.dci-em-grid');
  const cx = (el) => { const r = el.getBoundingClientRect(); return Math.round((r.left + r.width / 2) * 10) / 10; };
  return { tables: g.querySelectorAll('.dci-em-grid').length, blocks: g.querySelectorAll('.dci-em-block').length,
    head: [...tbl.querySelectorAll('thead th')].map(t => t.classList.contains('dci-em-ev') ? 'EV' : t.textContent.replace(/\\s+/g, ' ').trim()),
    lines: [...tbl.querySelectorAll('tr.dci-em-line')].map(tr => ({ role: ((tr.querySelector('[data-f=em-primary]') || {}).value) || tr.querySelector('.dci-em-c-role').textContent.replace(/\\s+/g, ' ').trim(),
      ev: [...tr.querySelectorAll('td.dci-em-c-ev')].map(td => td.classList.contains('dci-em-c-none') ? null : td.querySelector('input') ? cx(td.querySelector('input')) : ''),
      joint: [...tr.querySelectorAll('td.dci-em-c-flags label')].map(l => (l.querySelector('input').checked ? '+' : '') + l.textContent.trim()),
      split: [...tr.querySelectorAll('td.dci-em-c-flag')].map(td => { const c = td.querySelector('input'); return c ? (c.checked ? '+' : '') + c.value : ''; }) })),
    store: localStorage.getItem('dci-em-attr') }; }"""


def aligned(geo):
    """Every event column: the checkboxes of all lines at the same place (±1 px); a cell of each line in each column."""
    if not geo or not geo['lines']:
        return False
    n = len(geo['lines'][0]['ev'])
    for i in range(n):
        xs = [ln['ev'][i] for ln in geo['lines'] if len(ln['ev']) == n and isinstance(ln['ev'][i], float)]
        if any(len(ln['ev']) != n for ln in geo['lines']) or not xs or max(xs) - min(xs) > 1:
            return False
    return True


def case_align3100():
    """Credits Importer 3.100.0 (collected item Z-ALIGN; with a screenshot: each role of an entry a table of its own, the event
    and attribute columns of the blocks at other places – "so kann man es nicht Matrix nennen"): an entry's matrix is one table.
    A) Mix Man (electric guitar with "solo", producer, mixer, mastering): one table, its head once ("Attributes" one column, two
       events); each block a part of it; the ticks of all lines exactly below each other; the guitar's attributes together
       (add. guest +solo).
    B) "guest" ticked by its word: the guitar's rows get it.
    C) The head stays on top while the table scrolls (its box made low).
    D) "Attributes: separate" above the matrix: a column per attribute of the entry (add., guest, solo, assistant), ticks
       still aligned; stored ("split"); ⚙ Settings → Staging shows "separate" pressed; "together" there: one column again,
       nothing stored.
    E) ⚙ Settings → Staging "Events shared … up to 1": each block shows its own events – still one table, a line has an empty
       cell under an event of another block, aligned."""
    orig = H.discogs_release
    for n, _r, i, _t in ALIGN_CREDITS:
        H.ARTISTS[i] = (H.uid('dddddddd', i - 2990), n)

    def rel():
        d = orig()
        d['extraartists'] = [{'name': n, 'anv': '', 'role': r, 'tracks': t, 'id': i, 'join': ''} for n, r, i, t in ALIGN_CREDITS]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            H.ENTRIES_VIEW = 'matrix'
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 1500)
            a = pg.evaluate(ALIGN, 'Mix Man')
            print('A)', a)
            gtr = [ln for ln in (a or {}).get('lines', []) if ln['role'] == 'electric guitar']
            results.append(bool(a) and a['tables'] == 1 and a['blocks'] >= 3 and 'Attributes' in a['head'] and a['head'].count('EV') == 2
                           and len(a['lines']) >= 4 and aligned(a) and bool(gtr) and gtr[0]['joint'][:3] == ['add.', 'guest', '+solo']
                           and a['store'] is None)
            sec = sec_sel(pg, 'Mix Man')
            pg.click(f'{sec} tr.dci-em-line:has([data-f=em-primary][value="electric guitar"]) td.dci-em-c-flags label:has([value=guest])')
            H.settle(pg, 400)
            bl = pg.evaluate(BLOCKS, 'Mix Man')
            gflags = [ln['flags'] for blk in (bl or []) for ln in blk['lines'] if ln['role'] == 'electric guitar']
            print('B)', gflags)
            results.append(gflags == [['guest', 'solo']] or gflags == [['solo', 'guest']])
            c = pg.evaluate("""(sel) => { const w = document.querySelector(sel + ' .dci-em-onewrap'); if (!w) return null; w.style.maxHeight = '90px'; w.scrollTop = 40;
              const th = w.querySelector('thead th'); return { scrolled: w.scrollTop, off: Math.round(th.getBoundingClientRect().top - w.getBoundingClientRect().top - w.clientTop) }; }""", sec)
            print('C)', c)
            results.append(bool(c) and c['scrolled'] > 0 and abs(c['off']) <= 1)
            pg.evaluate("(sel) => { const w = document.querySelector(sel + ' .dci-em-onewrap'); w.style.maxHeight = ''; w.scrollTop = 0; }", sec)
            pg.click(f'{sec} [data-act=em-attr][data-attr=split]')
            H.settle(pg, 500)
            d = pg.evaluate(ALIGN, 'Mix Man')
            words = [h for h in d['head'] if h in ('add.', 'guest', 'solo', 'co', 'executive', 'assistant', 'associate')] if d else []
            H.open_settings(pg, 'appearance')  # ([Z-SETTABS] 3.136.0) the matrix of an entry there
            pressed = pg.evaluate("[...document.querySelectorAll('[data-el=settings] [data-act=em-attr]')].map(b => b.dataset.attr + ':' + b.getAttribute('aria-pressed'))")
            print('D)', d and d['head'], d and [ln['split'] for ln in d['lines']], d and d['store'], pressed)
            gs = [ln['split'] for ln in (d or {}).get('lines', []) if ln['role'] == 'electric guitar']
            results.append(bool(d) and d['tables'] == 1 and 'Attributes' not in d['head'] and {'add.', 'guest', 'solo', 'assistant'} <= set(words)
                           and aligned(d) and bool(gs) and '+guest' in gs[0] and '+solo' in gs[0] and d['store'] == '"split"' and pressed == ['joint:false', 'split:true'])
            pg.click('[data-el=settings] [data-act=em-attr][data-attr=joint]')
            H.settle(pg, 500)
            d2 = pg.evaluate(ALIGN, 'Mix Man')
            print('D2)', d2 and d2['head'], d2 and d2['store'])
            results.append(bool(d2) and 'Attributes' in d2['head'] and d2['store'] is None)
            pg.fill('[data-set=ev-shared]', '1')
            pg.press('[data-set=ev-shared]', 'Tab')
            H.settle(pg, 500)
            e = pg.evaluate(ALIGN, 'Mix Man')
            print('E)', e and [(ln['role'], ln['ev']) for ln in e['lines']], e and e['tables'])
            nones = [ln['ev'].count(None) for ln in (e or {}).get('lines', [])]
            results.append(bool(e) and e['tables'] == 1 and e['head'].count('EV') == 2 and aligned(e) and any(nones) and all(n < 2 for n in nones))
            print('Fehler:', errs)
            results.append(not errs)
            ctx.close()
        finally:
            H.ENTRIES_VIEW = 'legacy'
            H.discogs_release = orig
            b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_rwrt3100():
    """Credits Importer 3.100.0 (collected item Z-RWRT): "＋ Another role" offers the writing roles on the release level – writer,
    composer, lyricist, librettist (as on MusicBrainz, artist–release) – always, under "Writing" below the release's other types
    (until 3.99.0 behind "+ n more"). Bob Producer: "composer" chosen there – a row "composer" on the release; staged: an
    artist–release "composer" relationship."""
    import copy
    orig = H.discogs_release
    lts0, linked0 = copy.deepcopy(H.LTS), copy.deepcopy(H.LINKED.get('link_type'))
    for i, gid, name in ((54, 'ca7a474a-a1cd-4431-9230-56a17f553090', 'writer'), (55, '01ce32b0-d873-4baa-8025-714b45c0c754', 'composer'),
                         (56, 'a2af367a-b040-46f8-af21-310f92dfe97b', 'lyricist'), (57, 'dd182715-ca2b-4e4b-80b1-d21742fda0dc', 'librettist')):
        H.lt(i, gid, name, 'artist', 'release', (1,))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    sel = "[...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname').textContent.includes('Bob Producer'))"
    ROWTYPES = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname').textContent.includes(name));
      return g ? [...g.querySelectorAll('tr.dci-row')].map(r => { const t = r.querySelector('[data-f=type]'); return [(t && t.selectedOptions[0] || {}).text || '', (r.querySelector('[data-act=level][aria-pressed=true]') || {}).dataset ? r.querySelector('[data-act=level][aria-pressed=true]').dataset.level : '']; }) : []; }"""
    results = []
    try:
        with sync_playwright() as p:
            H.ENTRIES_VIEW = 'legacy'
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            n0 = len(pg.evaluate(ROWTYPES, 'Bob Producer'))
            pg.evaluate(f"{sel}.querySelector('[data-act=add-role]').click()")
            H.wait_for(pg, "!!document.querySelector('[data-el=arq]')", 10)
            col = pg.evaluate("""(() => { const c = document.querySelector('[data-el=arq] [data-arqlv=release] .dci-arq-colb'); if (!c) return null;
              const kids = [...c.children]; const k = kids.findIndex(x => x.dataset.arqsub === 'writing');
              return { sub: k < 0 ? null : kids[k].textContent.trim(), writing: k < 0 ? [] : kids.slice(k + 1).map(x => x.dataset.type), before: kids.slice(0, Math.max(k, 0)).map(x => x.dataset.type || x.textContent.trim()) }; })()""")
            print('A)', col)
            results.append(bool(col) and col['sub'] == 'Writing' and col['writing'] == ['writer', 'composer', 'lyricist', 'librettist']
                           and not set(col['writing']) & set(col['before']))
            pg.locator('[data-el=arq] [data-arqlv=release] [data-act=arq-pick][data-type=composer]').click()
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            rows = pg.evaluate(ROWTYPES, 'Bob Producer')[n0:]
            pg.click('[data-act=apply]')
            # ((3.160.0, review run 3) until the relationship is there – from 3.152.0 the editor's lookups pause between requests, a fixed
            # 1.5 s was too short and the case failed unseen)
            H.wait_ok(pg, "MB.relationshipEditor.state.added.some(r => r.linkTypeID === 55)", 30)
            added = pg.evaluate("MB.relationshipEditor.state.added.map(r => r.linkTypeID)")
            print('B)', rows, added)
            results.append(rows == [['composer', 'release']] and 55 in added)
            print('Fehler:', errs)
            results.append(not errs)
            b.close()
    finally:
        H.discogs_release = orig
        H.LTS.clear()
        H.LTS.update(lts0)
        H.LINKED['link_type'] = linked0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_artl3100():
    """Credits Importer 3.100.0 (collected item Z-ARTL, rule S159): a label credited for the artwork ("Artwork: Cyclical Dreams" on
    the label's Bandcamp page) – most such names are people, so only a label beyond doubt.
    Discogs: "Artwork – Cyclical Dreams" (a label of the release in MusicBrainz), "Artwork – Other Label" (only in Discogs's labels),
    "Artwork – Pat Person" (no label).
    A) Cyclical Dreams: a label entry, linked to MusicBrainz's label at once, "Linked as the label: MusicBrainz has it as a label of
       this release"; its row the label–release "artwork". Other Label: a label (not linked – MusicBrainz's label still to choose),
       "As the label – Discogs lists it …". Pat Person stays an artist.
    B) "As an artist instead": an artist again, its row artist–release "artwork"; "As the label": the label again.
    C) Staged: a label–release "artwork" relationship of Cyclical Dreams.
    D) (review) "＋ Another role" design while it is the label, then "As an artist instead": nothing of one kind staged with the other.
    E) (review) "Linked Label", found through its Discogs link, stays an artist although the release has a label of that name."""
    import copy
    orig = H.discogs_release
    lts0, linked0, labels0 = copy.deepcopy(H.LTS), copy.deepcopy(H.LINKED.get('link_type')), list(H.RELEASE_LABELS)
    H.lt(993, H.uid('1aaa0000', 993), 'artwork', 'artist', 'release', (1,))
    for i, name in ((1170, 'artwork'), (1171, 'design'), (1172, 'graphic design'), (1173, 'illustration'), (1174, 'art direction'), (1175, 'photography')):
        H.lt(i, H.uid('1aaa0000', i), name, 'label', 'release', ())
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    LAB = H.uid('1abe1000', 1)
    H.RELEASE_LABELS[:] = [(LAB, 'Cyclical Dreams')]
    H.COMPANIES[9901] = ('label', LAB, 'Cyclical Dreams')
    CR = [('Cyclical Dreams', 'Artwork', 3101), ('Other Label', 'Artwork', 3102), ('Pat Person', 'Artwork', 3103), ('Linked Label', 'Artwork', 3104)]
    # ((review) an artist found through its Discogs link stays that artist, though MusicBrainz has a label of that name on the release
    H.ARTISTS[3104] = (H.uid('dddddddd', 3104), 'Linked Label')
    H.RELEASE_LABELS.append((H.uid('1abe1000', 2), 'Linked Label'))

    def rel():
        d = orig()
        d['extraartists'] = [{'name': n, 'anv': '', 'role': r, 'tracks': '', 'id': i, 'join': ''} for n, r, i in CR]
        d['companies'] = []
        d['labels'] = [{'name': 'Other Label', 'id': 9102, 'catno': 'OL 1'}]
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    ENT = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      if (!g) return null; const n = g.querySelector('[data-el=artl]');
      return { kind: [...g.classList].find(c => c.startsWith('dci-kind-')), link: (g.querySelector('.dci-gmatch a[href*="/label/"], .dci-gmatch a[href*="/artist/"]') || {}).getAttribute ? (g.querySelector('.dci-gmatch a[href*="/label/"], .dci-gmatch a[href*="/artist/"]') || { getAttribute: () => '' }).getAttribute('href') : '',
        note: n ? n.textContent.replace(/\\s+/g, ' ').trim() : '', types: [...g.querySelectorAll('tr.dci-row [data-f=type]')].map(t => (t.selectedOptions[0] || {}).text || '') }; }"""
    results = []
    try:
        with sync_playwright() as p:
            H.ENTRIES_VIEW = 'legacy'
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            a = [pg.evaluate(ENT, n) for n in ('Cyclical Dreams', 'Other Label', 'Pat Person')]
            print('A)', a)
            results.append(bool(a[0]) and a[0]['kind'] == 'dci-kind-label' and a[0]['link'] == f'/label/{LAB}'
                           and a[0]['note'].startswith('Linked as the label: MusicBrainz has it as a label of this release.') and 'As an artist instead' in a[0]['note']
                           and a[0]['types'] == ['artwork']
                           and bool(a[1]) and a[1]['kind'] == 'dci-kind-label' and a[1]['note'].startswith('As the label – Discogs lists it as a label or company of this release; choose')
                           and bool(a[2]) and a[2]['kind'] == 'dci-kind-artist' and a[2]['note'] == '')
            sec = sec_sel(pg, 'Cyclical Dreams')
            pg.click(f'{sec} [data-act=artl-toggle]')
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            b1 = pg.evaluate(ENT, 'Cyclical Dreams')
            pg.click(f'{sec} [data-act=artl-toggle]')
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            b2 = pg.evaluate(ENT, 'Cyclical Dreams')
            print('B)', b1, b2)
            results.append(bool(b1) and b1['kind'] == 'dci-kind-artist' and b1['note'].startswith('Credited as an artist') and 'As the label' in b1['note'] and b1['types'] == ['artwork']
                           and b2 == a[0])
            H.stage(pg)
            added = pg.evaluate("MB.relationshipEditor.state.added.map(r => [r.linkTypeID, (r.entity0 || {}).gid, (r.entity1 || {}).gid])")
            print('C)', [x for x in added if x[0] in (993, 1170)])
            results.append(any(x[0] == 1170 and LAB in (x[1], x[2]) for x in added))
            # D) (review) a role added while it is the label ("＋ Another role" → design), then "As an artist instead": no label type with
            # the artist, no artist type with the label staged; E) Linked Label (found through its link) stays an artist
            pg.evaluate(f"document.querySelector('{sec} [data-act=add-role]').click()")
            H.wait_for(pg, "!!document.querySelector('[data-el=arq]')", 10)
            pg.locator('[data-el=arq] [data-arqlv=release] [data-act=arq-pick][data-type=design]').click()
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            d1 = pg.evaluate(ENT, 'Cyclical Dreams')
            pg.click(f'{sec} [data-act=artl-toggle]')
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            d2 = pg.evaluate(ENT, 'Cyclical Dreams')
            H.stage(pg)
            kinds = pg.evaluate("MB.relationshipEditor.state.added.map(r => [r.linkTypeID, (r.entity0 || {}).entityType])")
            e0 = pg.evaluate(ENT, 'Linked Label')
            print('D)', d1, d2, [x for x in kinds if x[0] in (993, 1170, 1171, 928)], 'E)', e0)
            results.append(bool(d1) and d1['types'] == ['artwork', 'design'] and bool(d2) and d2['kind'] == 'dci-kind-artist'
                           and not any(x[0] in (1170, 1171) and x[1] == 'artist' for x in kinds) and not any(x[0] in (993, 928) and x[1] == 'label' for x in kinds)
                           and bool(e0) and e0['kind'] == 'dci-kind-artist' and e0['note'] == '')
            print('Fehler:', errs)
            results.append(not errs)
            b.close()
    finally:
        H.discogs_release = orig
        H.LTS.clear()
        H.LTS.update(lts0)
        H.LINKED['link_type'] = linked0
        H.RELEASE_LABELS[:] = labels0
        H.COMPANIES.pop(9901, None)
        H.ARTISTS.pop(3104, None)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_detail3102():
    """Credits Importer 3.102.0 (collected items Z-DATP, Z-UNCR, Z-PLAYS, Z-LNTR, Z-LITI; rules D031, S167, S168, R117): Detail – "A Concert"
    as Discogs lists it: "Double Bass [Uncredited] – Barry Guy, Johnny Dyani", "Drums [Uncredited] – John Stevens (2)", "Trombone [Uncredited] –
    Paul Rutherford (2)", "Soprano Saxophone, Tenor Saxophone – Frode Gjerstad", (for the test) Barry Guy also "Producer", "Liner Notes
    [Translation By (English)] – Sebastian Scotney", "Little Instruments – Pat Person"; the notes "This was recorded by Norwegian State radio,
    at the Hennie-Onstad art centre outside Oslo on September 11th 1983. The first time I played with Rutherford and Guy. At the time I played
    soprano and tenor sax." and (for the test) "On the second part I also played bass clarinet and tenor sax."
    A) Johnny Dyani (only uncredited): on Skip, at the entry "Not named on the release (Discogs: uncredited) – on Skip:" with "Take anyway";
       Barry Guy: his producer row as before, double bass on Skip with "Take “double bass” anyway"; "Take all uncredited" offered.
    B) "Take anyway" at Johnny Dyani: his row on the recording, Barry Guy's still on Skip; (review) Paul Rutherford's level clicked by hand:
       no note any more; "Take all uncredited": none on Skip, no such note.
    C) The pool: September 11th 1983 a performance date (until 3.101.0 "recorded" was too far before the date).
    D) "I played soprano and tenor sax": nothing asked (credited); "bass clarinet": asked once above the entries, Frode Gjerstad chosen
       (he plays the tenor sax of that sentence); taken: his row bass clarinet, the question gone.
    E) Staged: Sebastian Scotney's liner notes with the attribute translator; Pat Person other instruments "Little Instruments"."""
    import copy
    orig = H.discogs_release
    lts0, attrs0 = copy.deepcopy(H.LTS), copy.deepcopy(H.ATTRS)
    linked0 = copy.deepcopy({k: H.LINKED.get(k) for k in ('link_type', 'link_attribute_type')})
    for i, n in ((9124, 'other instruments'), (9130, 'trombone'), (9131, 'soprano saxophone'), (9132, 'tenor saxophone'), (9133, 'bass clarinet')):
        H.attr(i, n, 14, 14)
    H.attr(9134, 'translator', 9134)
    H.LTS[24]['attributes']['9134'] = {'min': 0, 'max': None}
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    CR = [('Barry Guy', 'Double Bass [Uncredited], Producer', 3201), ('Johnny Dyani', 'Double Bass [Uncredited]', 3202),
          ('John Stevens (2)', 'Drums [Uncredited]', 3203), ('Paul Rutherford (2)', 'Trombone [Uncredited]', 3204),
          ('Frode Gjerstad', 'Soprano Saxophone, Tenor Saxophone', 3205), ('Sebastian Scotney', 'Liner Notes [Translation By (English)]', 3206),
          ('Pat Person', 'Little Instruments', 3207)]
    for n, _r, i in CR:
        H.ARTISTS[i] = (H.uid('dddddddd', i), n.replace(' (2)', ''))
    NOTES = ('This was recorded by Norwegian State radio, at the Hennie-Onstad art centre outside Oslo on September 11th 1983. The first time '
             'I played with Rutherford and Guy. At the time I played soprano and tenor sax. On the second part I also played bass clarinet and tenor sax.')

    def rel():
        d = orig()
        d['extraartists'] = [{'name': n, 'anv': '', 'role': r, 'tracks': '', 'id': i, 'join': ''} for n, r, i in CR]
        d['notes'] = NOTES
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    ENT = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      if (!g) return null; const n = g.querySelector('[data-el=uncr]');
      return { uncr: n ? n.textContent.replace(/\\s+/g, ' ').trim() : '', btns: n ? [...n.querySelectorAll('button')].map(b => b.textContent.trim()) : [],
        rows: [...g.querySelectorAll('tr.dci-row')].map(tr => { const t = tr.querySelector('[data-f=type]'); const lv = tr.querySelector('[data-act=level][aria-pressed=true]');
          const pr = tr.querySelector('[data-f=primary]'); return [t ? (t.options[t.selectedIndex] || {}).text : '', lv ? lv.dataset.level : '', pr ? pr.value : '']; }) }; }"""
    results = []
    try:
        with sync_playwright() as p:
            H.ENTRIES_VIEW = 'legacy'
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            jd, bg = pg.evaluate(ENT, 'Johnny Dyani'), pg.evaluate(ENT, 'Barry Guy')
            print('A)', jd, bg)
            results.append(bool(jd) and jd['uncr'].startswith('Discogs marks this as uncredited: not named on the release. It is on Skip. Take anyway') and 'Leave it out' in jd['btns']
                           and 'Take all uncredited' in jd['btns'] and all(r[1] in ('', 'skip') for r in jd['rows'])
                           and bool(bg) and 'Take “double bass” anyway' in bg['btns'] and 'Take anyway' not in bg['btns']
                           and any(r[0] == 'producer' and r[1] == 'recording' for r in bg['rows']) and any(r[1] == 'skip' for r in bg['rows']))
            pg.click(f"{sec_sel(pg, 'Johnny Dyani')} [data-act=uncr-take]")
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            jd2, bg2 = pg.evaluate(ENT, 'Johnny Dyani'), pg.evaluate(ENT, 'Barry Guy')
            # (review) a level clicked by hand takes it too: Paul Rutherford's box gone
            pg.click(f"{sec_sel(pg, 'Paul Rutherford')} tr.dci-row [data-act=level][data-level=recording]")
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            pr = pg.evaluate(ENT, 'Paul Rutherford')
            pg.click(f"{sec_sel(pg, 'Barry Guy')} [data-act=uncr-all]")
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            after = [pg.evaluate(ENT, n) for n in ('Barry Guy', 'John Stevens', 'Paul Rutherford')]
            print('B)', jd2, bg2, pr, after)
            results.append(bool(jd2) and jd2['uncr'] == '' and jd2['rows'][0][1] == 'recording' and bool(bg2) and bg2['uncr'] != ''
                           and bool(pr) and pr['uncr'] == '' and pr['rows'][0][1] == 'recording'
                           and all(e and e['uncr'] == '' and all(r[1] == 'recording' for r in e['rows']) for e in after))
            pool = pg.evaluate(f"JSON.parse(localStorage.getItem('dci-date-pool:{H.REL}') || '[]')")
            fmt = lambda d: '/'.join('-'.join(str(x) for x in (e['year'], e['month'], e['day']) if x) for e in (d['begin'], d['end']))
            names = sorted((d['name'], fmt(d)) for d in pool)
            print('C)', names)
            results.append(any(n.startswith('Performance') and f == '1983-9-11/1983-9-11' for n, f in names))
            asks = pg.evaluate("""[...document.querySelectorAll('[data-el=plays] [data-plays]:not(select):not(button)')].map(o => { const s = o.querySelector('select');
              return [o.previousElementSibling ? o.previousElementSibling.textContent.trim() : '', s ? (s.selectedOptions[0] || {}).text : '']; })""")
            print('D)', asks)
            pg.click('[data-el=plays] [data-act=plays-take]')
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            fg = pg.evaluate(ENT, 'Frode Gjerstad')
            gone = pg.evaluate("!document.querySelector('[data-el=plays]')")
            print('   ', fg, gone)
            results.append(len(asks) == 1 and 'bass clarinet' in asks[0][0] and 'soprano' not in asks[0][0].split('–')[-1] and asks[0][1] == 'Frode Gjerstad'
                           and bool(fg) and any(r[2] == 'bass clarinet' for r in fg['rows']) and gone)
            H.stage(pg)
            added = pg.evaluate("""MB.relationshipEditor.state.added.map((r) => [r.linkTypeID, ((r.entity0 || {}).name || ''), ((r.attributes && r.attributes.__tree) || []).map((x) => x.typeName + (x.credited_as ? ' [' + x.credited_as + ']' : ''))])""")
            print('E)', [x for x in added if x[1] in ('Sebastian Scotney', 'Pat Person')])
            results.append(any(x[0] == 24 and x[1] == 'Sebastian Scotney' and 'translator' in x[2] for x in added)
                           and any(x[0] == 148 and x[1] == 'Pat Person' and any(a.lower() == 'other instruments [little instruments]' for a in x[2]) for x in added))
            print('Fehler:', errs)
            results.append(not errs)
            b.close()
    finally:
        H.discogs_release = orig
        H.LTS.clear()
        H.LTS.update(lts0)
        H.ATTRS.clear()
        H.ATTRS.update(attrs0)
        for k, v in linked0.items():
            H.LINKED[k] = v
        for _n, _r, i in CR:
            H.ARTISTS.pop(i, None)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_relgroups3186():
    """Credits Importer 3.186.0 (collected item Z-RELGROUPDATES, rule S319): Jane Roe with three saxophones without tracks on a release of
    two media (3 + 1 tracks); the notes "CD 1 / Recorded: November 27-29, 2016 … / CD 2 / Recorded November 30, 2016 …" (applied: two
    date groups – November 2016 on tracks 1–3, November 30 on track 4).
    A) "⑃ on the release + group": two rows on the recordings – tracks 1–3 with November 2016, track 4 with November 30 (until 3.185.0
       one row, all tracks, November 2016); staged: the three saxophones on the release with 2016-11-27 – 2016-11-29 and 2016-11-30 –
       the dates as the pool has them (3.307.0, S794; until 3.306.0 days in a row were one period, 2016-11-27 – 2016-11-30), the
       recordings with their own dates.
    B) "all tracks" and "on the release" again: the same rows.
    C) Groups with a gap ("May 3-5, 2016" and "November 30, 2016"): each saxophone twice on the release, once with each date.
    D) S319 off: as until 3.185.0 – the release with 2016-11-27 – 2016-11-29, one row on the recordings with all tracks.
    E) The tick "date groups" stands inside the quick switch D035 (ticked), not as a switch of its own."""
    import copy
    orig = H.discogs_release
    lts0, attrs0 = copy.deepcopy(H.LTS), copy.deepcopy(H.ATTRS)
    linked0 = copy.deepcopy({k: H.LINKED.get(k) for k in ('link_type', 'link_attribute_type')})
    media0 = H.MEDIA
    H.MEDIA = [3, 1]
    H.attr(9140, 'woodwind', 14, 14)
    for i, n in ((9131, 'soprano saxophone'), (9132, 'tenor saxophone'), (9134, 'alto saxophone')):
        H.attr(i, n, 14, 14)
    H.lt(44, H.uid('1aaa0000', 44), 'instrument', 'artist', 'release', (14, 1, 194, 596))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.ARTISTS[3301] = (H.uid('dddddddd', 3301), 'Jane Roe')
    state = {'notes': ''}

    def rel():
        d = orig()
        d['notes'] = state['notes']
        d['extraartists'] = [{'name': 'Jane Roe', 'anv': '', 'role': 'Soprano Saxophone, Alto Saxophone, Tenor Saxophone', 'tracks': '', 'id': 3301, 'join': ''}]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    ROWS = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      return [...g.querySelectorAll('tr.dci-row')].map(tr => { const lv = tr.querySelector('[data-act=level][aria-pressed=true]'); const pr = tr.querySelector('[data-f=primary]');
        return [lv ? lv.dataset.level : '', pr ? pr.value : '', (tr.querySelector('[data-tcount]') || { textContent: '' }).textContent.trim()]; }); }"""
    ADDED = """MB.relationshipEditor.state.added.filter((r) => (r.entity0 || {}).name === 'Jane Roe').map((r) => [(r.entity1 || {}).entityType || '', (r.entity1 || {}).name || '',
      ((r.attributes && r.attributes.__tree) || []).map((x) => x.typeName).sort().join(','), [r.begin_date, r.end_date].map(d => d ? [d.year, d.month, d.day].filter(x => x != null).join('-') : '').join('..')]).sort()"""
    N1 = 'CD 1\nRecorded: November 27-29, 2016 at Alchemia Club, Kraków\nCD 2\nRecorded November 30, 2016 at Radio Kraków'
    N2 = 'CD 1\nRecorded: May 3-5, 2016 at Alchemia Club, Kraków\nCD 2\nRecorded November 30, 2016 at Radio Kraków'
    SAX = ['alto saxophone', 'soprano saxophone', 'tenor saxophone']

    def run(p, notes, off=(), back=False):
        state['notes'] = notes
        H.RULES_OFF = list(off)
        H.ENTRIES_VIEW = 'legacy'
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        if pg.locator('[data-act=dm-apply-fold]').count():
            pg.click('[data-act=dm-apply-fold]')
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
        sec = sec_sel(pg, 'Jane Roe')
        pg.click(f'{sec} [data-act=insts-set][data-insts=release]')
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        rows = pg.evaluate(ROWS, 'Jane Roe')
        again = None
        if back:
            pg.click(f'{sec} [data-act=insts-set][data-insts=track]')
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            pg.click(f'{sec} [data-act=insts-set][data-insts=release]')
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            again = pg.evaluate(ROWS, 'Jane Roe')
        tick = None
        if back:
            pg.click('[data-act=rules]')
            H.settle(pg, 400)
            tick = pg.evaluate("""(() => { const w = [...document.querySelectorAll('#dci-rules .dci-qbtn-wrap')].find(x => x.querySelector('[data-qs-toggle=D035]'));
              const c = w && w.querySelector('input[data-rule-on=S319]'); return [!!c, !!(c && c.checked), document.querySelectorAll('#dci-rules [data-qs-toggle=S319]').length,
              c ? c.closest('label').textContent.trim() : '']; })()""")
        H.stage(pg)
        added = pg.evaluate(ADDED)
        b.close()
        return rows, again, added, tick, errs

    results = []
    try:
        with sync_playwright() as p:
            rows, again, added, tick, errs = run(p, N1, back=True)
            rec = [r for r in rows if r[0] == 'recording']
            print('A) Zeilen auf den Aufnahmen:', rec)
            print('   eingetragen:', added)
            results.append(sorted(r[2] for r in rec) == ['1 of 4 tracks', '3 of 4 tracks'])
            results.append(sorted(a for a in added if a[0] == 'release') == sorted(['release', 'Testalbum', s, d] for s in SAX for d in ('2016-11-27..2016-11-29', '2016-11-30..2016-11-30'))
                           and sorted(a[3] for a in added if a[0] == 'recording') == ['2016-11-30..2016-11-30'] + ['2016-11..2016-11'] * 3)
            print('B) nach hin und her gleich:', again == rows)
            results.append(again == rows)
            print('E) Haken im Schnellschalter D035:', tick, '| Fehler:', errs)
            results.append(tick == [True, True, 0, 'date groups'] and not errs)
            rows, _, added, _, errs = run(p, N2)
            print('C) mit Lücke:', [a for a in added if a[0] == 'release'])
            results.append(sorted(a[2:] for a in added if a[0] == 'release') == sorted([s, d] for s in SAX for d in ('2016-11-30..2016-11-30', '2016-5-3..2016-5-5')) and not errs)
            rows, _, added, _, errs = run(p, N1, off=['S319'])
            rec = [r for r in rows if r[0] == 'recording']
            print('D) ohne S319:', rec, [a for a in added if a[0] == 'release'])
            results.append([r[2] for r in rec] == ['4 of 4 tracks'] and [a[3] for a in added if a[0] == 'release'] == ['2016-11-27..2016-11-29'] * 3 and not errs)
    finally:
        H.discogs_release = orig
        H.MEDIA = media0
        H.RULES_OFF = []
        H.LTS.clear(); H.LTS.update(lts0)
        H.ATTRS.clear(); H.ATTRS.update(attrs0)
        for k, v in linked0.items():
            H.LINKED[k] = v
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_dateinrange3200():
    """Credits Importer 3.200.0 (collected item Z-DATEINRANGE, rule S384): Jane Roe with voice and soprano saxophone without tracks, "Performer"
    on tracks 1, 2 and 4 of two media (3 + 1 tracks); the notes "CD 1 / Recorded: November 27-29, 2016 … / CD 2 / Recorded November 30,
    2016 …"; the quick switch S339 on (as in the case of Savina Yannatou, Odes and Meditations for Cecil Taylor).
    A) Staged on the release: each instrument once per date – no "2016-11-30" beside "2016-11-27 – 2016-11-30" (a day within the period
       of the same relationship); on the recordings: dates of their own.
    B) S384 off: what was staged before (to compare – the log of the case shows it)."""
    import copy
    orig = H.discogs_release
    lts0, attrs0 = copy.deepcopy(H.LTS), copy.deepcopy(H.ATTRS)
    linked0 = copy.deepcopy({k: H.LINKED.get(k) for k in ('link_type', 'link_attribute_type')})
    media0 = H.MEDIA
    H.MEDIA = [3, 1]
    for i, n in ((9131, 'soprano saxophone'), (9132, 'tenor saxophone'), (9134, 'alto saxophone')):
        H.attr(i, n, 14, 14)
    H.lt(44, H.uid('1aaa0000', 44), 'instrument', 'artist', 'release', (14, 1, 194, 596))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.ARTISTS[3301] = (H.uid('dddddddd', 3301), 'Jane Roe')

    def rel():
        d = orig()
        d['notes'] = 'CD 1\nRecorded: November 27-29, 2016 at Alchemia Club, Kraków\nCD 2\nRecorded November 30, 2016 at Radio Kraków'
        d['extraartists'] = [{'name': 'Jane Roe', 'anv': '', 'role': 'Soprano Saxophone, Tenor Saxophone', 'tracks': '', 'id': 3301, 'join': ''},
                             {'name': 'Jane Roe', 'anv': '', 'role': 'Alto Saxophone', 'tracks': '4', 'id': 3301, 'join': ''}]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    ADDED = """MB.relationshipEditor.state.added.filter((r) => (r.entity0 || {}).name === 'Jane Roe').map((r) => [(r.entity1 || {}).entityType || '', (r.entity1 || {}).name || '',
      ((r.attributes && r.attributes.__tree) || []).map((x) => x.typeName).sort().join(','), [r.begin_date, r.end_date].map(d => d ? [d.year, d.month, d.day].filter(x => x != null).join('-') : '').join('..')]).sort()"""

    def run(p, off=()):
        H.RULES_OFF = list(off)
        H.ENTRIES_VIEW = 'legacy'
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        if pg.locator('[data-act=dm-apply-fold]').count():
            pg.click('[data-act=dm-apply-fold]')
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
        pg.click(f"{sec_sel(pg, 'Jane Roe')} [data-act=insts-set][data-insts=release]")
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        H.stage(pg)
        added = pg.evaluate(ADDED)
        b.close()
        return added, errs

    results = []
    try:
        with sync_playwright() as p:
            added, errs = run(p)
            rel_ = [a for a in added if a[0] == 'release']
            print('A) Release:', rel_)
            print('   Aufnahmen:', [a for a in added if a[0] == 'recording'], '| Fehler:', errs)
            per = {}
            for a in rel_:
                per.setdefault(a[2], []).append(a[3])
            inside = any(d1 != d2 and d1.split('..')[0] >= d2.split('..')[0] and d1.split('..')[1] <= d2.split('..')[1] for ds in per.values() for d1 in ds for d2 in ds)
            results.append(bool(rel_) and not inside and not errs)
            added2, errs2 = run(p, off=['S384'])
            print('B) ohne S384, Release:', [a for a in added2 if a[0] == 'release'])
            results.append(not errs2)
    finally:
        H.discogs_release = orig
        H.MEDIA = media0
        H.RULES_OFF = []
        H.LTS.clear(); H.LTS.update(lts0)
        H.ATTRS.clear(); H.ATTRS.update(attrs0)
        for k, v in linked0.items():
            H.LINKED[k] = v
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_guestdup3200():
    """Credits Importer 3.200.0 (collected item Z-GUESTDUP, S383): Discogs "Vocals [Guest], Jaw Harp [Guest] – Makigami Koichi", its notes
    "Makigami Koichi -harmonic overtone singing, jaw harp" (as on Throats, with Bandcamp's credits).
    A) Makigami Koichi: one jaw harp (guest), one voice "harmonic overtone singing" (guest) – no second jaw harp, no bare "vocals".
    B) S383 off: two rows of jaw harp, as until 3.199.0."""
    import copy
    orig = H.discogs_release
    attrs0 = copy.deepcopy(H.ATTRS)
    linked0 = copy.deepcopy({k: H.LINKED.get(k) for k in ('link_attribute_type',)})
    H.attr(9201, 'jaw harp', 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.ARTISTS[3371] = (H.uid('dddddddd', 3371), 'Makigami Koichi')

    def rel():
        d = orig()
        d['extraartists'] = [{'name': 'Makigami Koichi', 'anv': '', 'role': 'Vocals [Guest], Jaw Harp [Guest]', 'tracks': '', 'id': 3371, 'join': ''}]
        d['companies'] = []
        d['notes'] = 'Makigami Koichi -harmonic overtone singing, jaw harp'
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    ROWS = """(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Makigami Koichi');
      return g ? [...g.querySelectorAll('tr.dci-row')].map(tr => [tr.querySelector('.dci-drole').dataset.raw, (tr.querySelector('[data-f=primary]') || {}).value || '',
        (tr.querySelector('input[data-f=flag][value=guest]') || {}).checked ? 'guest' : '']) : []; })()"""
    results = []

    def read(p, off=()):
        H.RULES_OFF = list(off)
        H.ENTRIES_VIEW = 'legacy'
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        r = pg.evaluate(ROWS)
        b.close()
        return r, errs

    try:
        with sync_playwright() as p:
            r, errs = read(p)
            print('A)', r, errs)
            results.append(len([x for x in r if 'jaw' in x[0].lower()]) == 1 and not any(x[0].lower().startswith('vocal') for x in r) and all(x[2] == 'guest' for x in r) and not errs)
            r, errs = read(p, off=['S383'])
            print('B)', r, errs)
            results.append(len([x for x in r if 'jaw' in x[0].lower()]) == 2 and not errs)
    finally:
        H.RULES_OFF = []
        H.discogs_release = orig
        H.ATTRS.clear(); H.ATTRS.update(attrs0)
        for k, v in linked0.items():
            H.LINKED[k] = v
        H.ENTRIES_VIEW = 'legacy'
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_insts3103():
    """Credits Importer 3.103.0 (collected item Z-INSTS, rules S169, S170): Discogs names Jane Roe with five instruments without tracks
    (soprano and tenor saxophone, flute, bass clarinet, little instruments), Sax Two with soprano saxophone and flute, both as guest.
    A) Jane Roe: "5 instruments without tracks …" with "Put them on the release level"; Sax Two (two): ([Z-INSTS2] 3.156.0) the suggestion
       too (from two, before from four); from 3.295.0 the switch is not drawn while the question is open (the hint in italics – what
       "on the release + group" would enter, Sax Two: "woodwind" – stands below the question). Sax Two "Keep them on the tracks": the
       switch "Instruments: all tracks | ⑃ on the release + group" ("all tracks" pressed, the other greyed; [Z-INSTSCLEAR] 3.156.0).
    B) "Put them on the release level": Jane Roe's five rows on the release (no release-level date in the matrix: the date they had); one automatic
       row on the recordings – instrument without an instrument (a little instrument has no group with the others: "instruments"),
       all 4 tracks, its note; the suggestion gone, "on the release" pressed.
    C) Sax Two "on the release": the automatic row "woodwind" (their group in MusicBrainz's tree; not named by Discogs: said), with
       "guest" (both have it).
    D) Back and forth three times (Jane Roe; "solo" ticked on the automatic row before): always the same rows – per track no automatic
       row, on the release one (with "solo" kept).
    E) Staged (on the release): Jane Roe instrument–release 5 times, instrument–recording 4 times without an instrument ("solo");
       Sax Two's recordings "woodwind" with guest.
    F) The quick switch S170 off: Jane Roe's … and Sax Two's automatic row "instruments" (no instrument).
    G) (3.191.0, Z-INSTSAUTO) The quick switch S339 on (off by default – A shows the suggestion only): after the import both entries
       are "on the release + group" by themselves; the log says so."""
    import copy
    orig = H.discogs_release
    lts0, attrs0 = copy.deepcopy(H.LTS), copy.deepcopy(H.ATTRS)
    linked0 = copy.deepcopy({k: H.LINKED.get(k) for k in ('link_type', 'link_attribute_type')})
    # ([Z-ITREE] 3.107.0) flat as on MusicBrainz – the kinds in the instruments' tree of the workflow
    H.attr(9140, 'woodwind', 14, 14)
    for i, n in ((9124, 'other instruments'), (9131, 'soprano saxophone'), (9132, 'tenor saxophone'), (9133, 'bass clarinet'), (9142, 'flute')):
        H.attr(i, n, 14, 14)
    H.ITREE_EDGES[:] = [(9140, 9106), (9106, 9131), (9106, 9132), (9140, 9133), (9140, 9142)]
    H.lt(44, H.uid('1aaa0000', 44), 'instrument', 'artist', 'release', (14, 1, 194, 596))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    CR = [('Jane Roe', 'Soprano Saxophone, Tenor Saxophone, Flute, Bass Clarinet, Little Instruments', 3301),
          ('Sax Two', 'Soprano Saxophone [Guest], Flute [Guest]', 3302)]
    for n, _r, i in CR:
        H.ARTISTS[i] = (H.uid('dddddddd', i), n)

    def rel():
        d = orig()
        d['extraartists'] = [{'name': n, 'anv': '', 'role': r, 'tracks': '', 'id': i, 'join': ''} for n, r, i in CR]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    ENT = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      if (!g) return null; const bar = g.querySelector('[data-el=insts]');
      return { sugg: !!(bar && bar.querySelector('.dci-insts-sugg')), seg: [...g.querySelectorAll('[data-act=insts-set][aria-pressed=true]')].map(b => b.dataset.insts),
        notes: [...g.querySelectorAll('.dci-insts-note')].map(n => n.textContent.trim()),
        hint: (g.querySelector('[data-el=insts-hint]') || { textContent: '' }).textContent.trim(), off: [...g.querySelectorAll('[data-act=insts-set].dci-insts-off')].map(b => b.dataset.insts),
        relText: (g.querySelector('.dci-insts-seg [data-insts=release]') || { textContent: '' }).textContent.trim(),
        rows: [...g.querySelectorAll('tr.dci-row')].map(tr => { const t = tr.querySelector('[data-f=type]'); const lv = tr.querySelector('[data-act=level][aria-pressed=true]');
          const pr = tr.querySelector('[data-f=primary]'); return [t ? (t.options[t.selectedIndex] || {}).text : '', lv ? lv.dataset.level : '', pr ? pr.value : '',
          (tr.querySelector('[data-tcount]') || { textContent: '' }).textContent.trim(), [...tr.querySelectorAll('[data-f=flag]:checked, [data-f=flags]:checked')].map(c => c.value)]; }) }; }"""
    ADDED = """MB.relationshipEditor.state.added.map((r) => [r.linkTypeID, ((r.entity0 || {}).name || ''), (r.entity1 || {}).entityType || '',
      ((r.attributes && r.attributes.__tree) || []).map((x) => x.typeName).sort().join(','), r.begin_date ? [r.begin_date.year, r.begin_date.month, r.begin_date.day].join('-') : ''])"""
    results = []
    try:
        with sync_playwright() as p:
            H.ENTRIES_VIEW = 'legacy'
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            jr, st = pg.evaluate(ENT, 'Jane Roe'), pg.evaluate(ENT, 'Sax Two')
            print('A)', jr, st)
            # ([Z-ENTRYHEADLOOK2] 3.295.0, S762) while the question is open the switch is not drawn (what "on the release" would enter stands
            # below the question); Sax Two answers "Keep them on the tracks": the switch
            results.append(bool(jr) and jr['sugg'] and jr['seg'] == [] and len(jr['rows']) == 5 and bool(st) and st['sugg'] and st['seg'] == []
                           and st['hint'].startswith('would be: release') and 'woodwind' in st['hint'])
            pg.click(f"{sec_sel(pg, 'Sax Two')} .dci-insts-sugg [data-act=insts-no]")
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            st = pg.evaluate(ENT, 'Sax Two')
            print('A2)', st)
            results.append(not st['sugg'] and st['seg'] == ['track'] and st['off'] == ['release'] and st['relText'].startswith('⑃ ') and 'on the release level + instrument family on the tracks' in st['relText']
                           and st['hint'].startswith('would be: release') and 'woodwind' in st['hint'])
            pg.click(f"{sec_sel(pg, 'Jane Roe')} .dci-insts-sugg [data-act=insts-set][data-insts=release]")
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            jr2 = pg.evaluate(ENT, 'Jane Roe')
            print('B)', jr2)
            rel5 = [r for r in jr2['rows'] if r[1] == 'release']
            auto = [r for r in jr2['rows'] if r[1] == 'recording']
            results.append(not jr2['sugg'] and jr2['seg'] == ['release'] and len(rel5) == 5 and all(r[0] == 'instrument' for r in rel5)
                           and len(auto) == 1 and auto[0][0] == 'instrument' and auto[0][2] == '' and auto[0][3] == '4 of 4 tracks' and len(jr2['notes']) == 1)
            pg.click(f"{sec_sel(pg, 'Sax Two')} [data-act=insts-set][data-insts=release]")
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            st2 = pg.evaluate(ENT, 'Sax Two')
            print('C)', st2)
            a2 = [r for r in st2['rows'] if r[1] == 'recording']
            results.append(len(a2) == 1 and a2[0][2] == 'woodwind' and 'guest' in a2[0][4] and any('“woodwind”' in n for n in st2['notes']))
            # D) "solo" ticked on Jane Roe's automatic row, then back and forth three times
            jsec = sec_sel(pg, 'Jane Roe')
            states = []
            auto_row = pg.evaluate(f"""(() => {{ const tr = [...document.querySelectorAll('{jsec} tr.dci-row')].find(t => t.querySelector('[data-act=level][data-level=recording][aria-pressed=true]'));
              const c = tr && tr.querySelector('[data-f=flag][value=solo], [data-f=flags][value=solo]'); if (c) c.click(); return !!c; }})()""")
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            for k in range(3):
                pg.click(f"{jsec} [data-act=insts-set][data-insts=track]")
                H.wait_still(pg, "document.body.innerHTML", 10, 150)
                t1 = pg.evaluate(ENT, 'Jane Roe')
                pg.click(f"{jsec} [data-act=insts-set][data-insts=release]")
                H.wait_still(pg, "document.body.innerHTML", 10, 150)
                t2 = pg.evaluate(ENT, 'Jane Roe')
                states.append((len(t1['rows']), sorted(set(r[1] for r in t1['rows'])), len(t2['rows']), [r[4] for r in t2['rows'] if r[1] == 'recording']))
            print('D)', auto_row, states)
            results.append(auto_row and all(x == (5, ['recording'], 6, [['solo']]) for x in states))
            H.stage(pg)
            added = pg.evaluate(ADDED)
            mine = [x for x in added if x[1] in ('Jane Roe', 'Sax Two')]
            print('E)', mine)
            jrel = [x for x in mine if x[1] == 'Jane Roe' and x[0] == 44]
            jrec = [x for x in mine if x[1] == 'Jane Roe' and x[0] == 148]
            srec = [x for x in mine if x[1] == 'Sax Two' and x[0] == 148]
            results.append(len(jrel) == 5 and len(jrec) == 4 and all(x[3] == 'solo' for x in jrec) and len(srec) == 4 and all(x[3] == 'guest,woodwind' for x in srec))
            print('Fehler:', errs)
            results.append(not errs)
            # F) the quick switch S170 off: "instruments" for Sax Two
            ctx2 = H.new_context(b)
            pg2, errs2 = H.open_mb_edit(ctx2, companion=False)
            pg2.on('dialog', lambda d: d.accept())
            pg2.evaluate("localStorage.setItem('dci-rules-off', JSON.stringify(['S170']))")
            pg2.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg2)
            H.wait_for(pg2, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.wait_still(pg2, "document.body.innerHTML", 10, 300)
            pg2.click(f"{sec_sel(pg2, 'Sax Two')} [data-act=insts-set][data-insts=release]")
            H.wait_still(pg2, "document.body.innerHTML", 10, 200)
            f = pg2.evaluate(ENT, 'Sax Two')
            print('F)', f)
            results.append(bool(f) and [r[2] for r in f['rows'] if r[1] == 'recording'] == [''] and not errs2)
            # G) [Z-INSTSAUTO] (3.191.0, S339; a quick switch, off) on: both entries "on the release + group" by themselves after the import
            ctx3 = H.new_context(b)
            pg3, errs3 = H.open_mb_edit(ctx3, companion=False)
            pg3.on('dialog', lambda d: d.accept())
            pg3.evaluate("localStorage.setItem('dci-rules-off', JSON.stringify(['+S339']))")
            pg3.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg3)
            H.wait_for(pg3, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.wait_still(pg3, "document.body.innerHTML", 10, 300)
            g1, g2 = pg3.evaluate(ENT, 'Jane Roe'), pg3.evaluate(ENT, 'Sax Two')
            glog = [x[9:] for x in pg3.locator('#dci-log li').all_inner_texts() if 'by themselves' in x]  # ((3.335.0, S938) as soon as the source was read)
            quick = pg3.evaluate("!!document.querySelector('[data-rule-on=\"S339\"], [data-quick=\"S339\"], [data-rule=\"S339\"]')")
            print('G)', g1 and [g1['sugg'], g1['seg'], len([r for r in g1['rows'] if r[1] == 'release'])], g2 and [g2['sugg'], g2['seg']], glog, quick)
            results.append(bool(g1) and not g1['sugg'] and g1['seg'] == ['release'] and len([r for r in g1['rows'] if r[1] == 'release']) == 5
                           and bool(g2) and g2['seg'] == ['release'] and glog == ['Instruments on the release level + instrument family on the tracks by themselves, as soon as the source was read: 2 entries (quick switch “Instruments → release level”, S938)'] and not errs3)
            b.close()
    finally:
        H.discogs_release = orig
        H.LTS.clear()
        H.LTS.update(lts0)
        H.ATTRS.clear()
        H.ATTRS.update(attrs0)
        H.ITREE_EDGES.clear()
        for k, v in linked0.items():
            H.LINKED[k] = v
        for _n, _r, i in CR:
            H.ARTISTS.pop(i, None)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_evcol3103():
    """Credits Importer 3.103.0 (collected items Z-EVCOL, Z-ATTR3, Z-ARHL; rule D032) in the matrix: Discogs names Pia Note with "Piano" and
    "Liner Notes"; the notes "Tracks 1 and 2 recorded March 1, 2001. Tracks 3 and 4 recorded March 3, 2001."
    A) Her events: ① the recordings, ② the release without a date (liner notes).
    B) Piano unticked in ①: the column stays – grey, "✕" in its head; ticked again: an event as before (no grey column).
    C) Unticked again and ✕: the column is gone.
    D) The attributes together: at most three side by side (a grid of three columns).
    E) "＋ Another role" → instrument: its line framed yellow until an instrument is there, then not ([Z-ARHL2] 3.105.0: every cell of it
       yellow, the role's cell too).
    F) (D032) in the full view, the date matrix applied (piano: a row for tracks 1–2 on March 1, one for 3–4 on March 3), the piano of
       tracks 3–4 put on the release: March 3 kept – not without a date beside the liner notes (until 3.102.0 it joined them)."""
    import copy
    orig = H.discogs_release
    lts0 = copy.deepcopy(H.LTS)
    linked0 = copy.deepcopy(H.LINKED.get('link_type'))
    H.lt(44, H.uid('1aaa0000', 44), 'instrument', 'artist', 'release', (14, 1, 194, 596))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.ARTISTS[3311] = (H.uid('dddddddd', 3311), 'Pia Note')

    def rel():
        d = orig()
        d['extraartists'] = [{'name': 'Pia Note', 'anv': '', 'role': 'Piano, Liner Notes', 'tracks': '', 'id': 3311, 'join': ''}]
        d['companies'] = []
        d['notes'] = 'Tracks 1 and 2 recorded March 1, 2001. Tracks 3 and 4 recorded March 3, 2001.'
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    HEADS = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      return g ? [...g.querySelectorAll('thead th[data-evhead]')].map(th => [th.classList.contains('dci-em-evghost'), th.textContent.replace(/\\s+/g, ' ').trim()]) : null; }"""
    results = []
    try:
        with sync_playwright() as p:
            H.ENTRIES_VIEW = 'matrix'
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            sec = sec_sel(pg, 'Pia Note')
            if not pg.locator(f'{sec} table.dci-em-one').count():
                pg.click(f'{sec} [data-act=em-wide]')
                H.wait_still(pg, "document.body.innerHTML", 10, 200)
            h0 = pg.evaluate(HEADS, 'Pia Note')
            print('A)', h0)
            results.append(bool(h0) and len(h0) == 2 and not any(x[0] for x in h0) and 'no date' in h0[1][1].lower())
            piano = f"{sec} tr.dci-em-line:has(input[data-f=em-primary]) input[data-f=em-tick]"
            ev1 = pg.evaluate(f"document.querySelector('{sec} thead th[data-evhead]').dataset.evhead")
            pg.locator(f'{piano}[data-ev="{ev1}"]').uncheck()
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            h1 = pg.evaluate(HEADS, 'Pia Note')
            pg.locator(f'{piano}[data-ev="{ev1}"]').check()
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            h2 = pg.evaluate(HEADS, 'Pia Note')
            print('B)', h1, h2)
            results.append(bool(h1) and len(h1) == 2 and h1[0][0] and not h1[1][0] and pg.locator(f'{sec} th.dci-em-evghost').count() == 0 and h2 == h0)
            pg.locator(f'{piano}[data-ev="{ev1}"]').uncheck()
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            pg.click(f'{sec} th.dci-em-evghost [data-act=em-ghost-drop]')
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            h3 = pg.evaluate(HEADS, 'Pia Note')
            print('C)', h3)
            results.append(bool(h3) and len(h3) == 1 and not any(x[0] for x in h3))
            grid = pg.evaluate(f"(() => {{ const g = document.querySelector('{sec} .dci-em-flaggrid'); return g ? getComputedStyle(g).gridTemplateColumns.split(' ').length : 0; }})()")
            print('D)', grid)
            results.append(grid == 3)
            pg.evaluate(f"document.querySelector('{sec} [data-act=add-role]').click()")
            H.wait_for(pg, "!!document.querySelector('[data-el=arq]')", 10)
            pg.locator('[data-el=arq] [data-arqlv=recording] [data-act=arq-pick][data-type=instrument]').first.click()
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            e1 = pg.locator(f'{sec} tr.dci-arhl').count()
            # ([Z-ARHL2] 3.105.0) every cell yellow – the role's cell (it stays in place, white of its own) too
            bg = pg.evaluate(f"[...document.querySelectorAll('{sec} tr.dci-em-line.dci-arhl > td')].map(td => getComputedStyle(td).backgroundColor)")
            inp = pg.locator(f'{sec} tr.dci-arhl input[data-f=primary], {sec} tr.dci-arhl input[data-f=em-primary]').first
            inp.fill('guitar')
            inp.press('Tab')
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            e2 = pg.locator(f'{sec} tr.dci-arhl').count()
            print('E)', e1, e2, bg)
            results.append(e1 >= 1 and e2 == 0 and bool(bg) and all(c == 'rgb(255, 251, 230)' for c in bg))
            print('Fehler:', errs)
            results.append(not errs)
            b.close()
        # F) the full view: the piano of the second date put on the release keeps its date
        with sync_playwright() as p:
            H.ENTRIES_VIEW = 'legacy'
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            sec = sec_sel(pg, 'Pia Note')
            pg.click('[data-act=dm-apply]')
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            pg.locator(f'{sec} tr.dci-row:has([data-f=primary]) [data-act=level][data-level=release]').last.click()
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            H.stage(pg)
            added = pg.evaluate("""MB.relationshipEditor.state.added.filter((r) => (r.entity0 || {}).name === 'Pia Note' && (r.entity1 || {}).entityType === 'release')
              .map((r) => [r.linkTypeID, r.begin_date ? [r.begin_date.year, r.begin_date.month, r.begin_date.day].join('-') : ''])""")
            print('F)', added)
            results.append(sorted(added) == [[24, ''], [44, '2001-3-3']] and not errs)
            b.close()
    finally:
        H.ENTRIES_VIEW = 'legacy'
        H.discogs_release = orig
        H.LTS.clear()
        H.LTS.update(lts0)
        H.LINKED['link_type'] = linked0
        H.ARTISTS.pop(3311, None)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_instsrem3103():
    """Credits Importer 3.103.0 (Z-INSTS, review): "on the release" remembered – Jane Roe's five instruments put on the release, the page
    loaded again: on the release again (five rows there, one automatic row on the recordings, "on the release" pressed); "per track":
    the five on the recordings again, no automatic row."""
    import copy
    orig = H.discogs_release
    lts0, attrs0, rem0 = copy.deepcopy(H.LTS), copy.deepcopy(H.ATTRS), H.REMEMBER
    linked0 = copy.deepcopy({k: H.LINKED.get(k) for k in ('link_type', 'link_attribute_type')})
    for i, n in ((9124, 'other instruments'), (9131, 'soprano saxophone'), (9132, 'tenor saxophone'), (9133, 'bass clarinet'), (9142, 'flute')):
        H.attr(i, n, 14, 14)
    H.lt(44, H.uid('1aaa0000', 44), 'instrument', 'artist', 'release', (14, 1, 194, 596))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.ARTISTS[3301] = (H.uid('dddddddd', 3301), 'Jane Roe')
    H.REMEMBER = True

    def rel():
        d = orig()
        d['extraartists'] = [{'name': 'Jane Roe', 'anv': '', 'role': 'Soprano Saxophone, Tenor Saxophone, Flute, Bass Clarinet, Little Instruments', 'tracks': '', 'id': 3301, 'join': ''}]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    LV = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      return g ? [[...g.querySelectorAll('[data-act=insts-set][aria-pressed=true]')].map(b => b.dataset.insts),
        [...g.querySelectorAll('tr.dci-row')].map(tr => { const lv = tr.querySelector('[data-act=level][aria-pressed=true]'); return lv ? lv.dataset.level : ''; })] : null; }"""
    results = []
    try:
        with sync_playwright() as p:
            H.ENTRIES_VIEW = 'legacy'
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())

            def load():
                pg.wait_for_selector('#dci-open', timeout=20000)
                H.open_dashboard(pg)
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
                H.settle(pg, 1500)
            load()
            pg.click(f"{sec_sel(pg, 'Jane Roe')} [data-act=insts-set][data-insts=release]")
            H.settle(pg, 1600)
            before = pg.evaluate(LV, 'Jane Roe')
            pg.reload()
            pg.add_script_tag(content=H.MAIN)
            load()
            after = pg.evaluate(LV, 'Jane Roe')
            pg.click(f"{sec_sel(pg, 'Jane Roe')} [data-act=insts-set][data-insts=track]")
            H.settle(pg, 400)
            back = pg.evaluate(LV, 'Jane Roe')
            print('vorher:', before, '| nachher:', after, '| je Track:', back)
            want = [['release'], ['release'] * 5 + ['recording']]
            results.append(before == want and after == want and back == [['track'], ['recording'] * 5])
            print('Fehler:', errs)
            results.append(not errs)
            b.close()
    finally:
        H.REMEMBER = rem0
        H.discogs_release = orig
        H.LTS.clear()
        H.LTS.update(lts0)
        H.ATTRS.clear()
        H.ATTRS.update(attrs0)
        for k, v in linked0.items():
            H.LINKED[k] = v
        H.ARTISTS.pop(3301, None)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_bzk3105():
    """Credits Importer 3.105.0 (collected item Z-BZK, question Q014): Discogs's plain "Bouzouki" – which bouzouki? The bouzouki itself
    and every kind of it in MusicBrainz's instrument tree (here irish bouzouki and tzouras), in the full list and in the matrix line;
    irish bouzouki chosen: the instrument irish bouzouki, credited "bouzouki"."""
    import copy
    orig = H.discogs_release
    attrs0 = copy.deepcopy(H.ATTRS)
    linked0 = copy.deepcopy(H.LINKED.get('link_attribute_type'))
    H.attr(9150, 'bouzouki', 14, 14)
    H.attr(9151, 'irish bouzouki', 14, 14)
    H.attr(9152, 'tzouras', 14, 14)
    H.ITREE_EDGES[:] = [(9150, 9151), (9150, 9152)]  # ([Z-ITREE] 3.107.0) flat as on MusicBrainz, the kinds in the tree
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.ARTISTS[3321] = (H.uid('dddddddd', 3321), 'Bo Zou')

    def rel():
        d = orig()
        d['extraartists'] = [{'name': 'Bo Zou', 'anv': '', 'role': 'Bouzouki', 'tracks': '', 'id': 3321, 'join': ''}]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    results = []
    try:
        for view in ('legacy', 'matrix'):
            with sync_playwright() as p:
                H.ENTRIES_VIEW = view
                b = p.chromium.launch(args=H.LAUNCH_ARGS)
                ctx = H.new_context(b)
                pg, errs = H.open_mb_edit(ctx, companion=False)
                pg.on('dialog', lambda d: d.accept())
                pg.wait_for_selector('#dci-open', timeout=20000)
                H.open_dashboard(pg)
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
                H.wait_still(pg, "document.body.innerHTML", 10, 300)
                sec = sec_sel(pg, 'Bo Zou')
                opts = pg.evaluate(f"[...document.querySelectorAll('{sec} [data-question=Q014] [data-act=instr-pick], {sec} [data-cl-ask=instr] [data-value], {sec} .dci-em-chipask [data-instr]')].map(b => b.dataset.instr || b.dataset.value || b.textContent.trim())")
                print(view, 'A)', opts)
                ok = opts[:3] == ['bouzouki', 'irish bouzouki', 'tzouras']
                if view == 'legacy':
                    pg.click(f"{sec} [data-question=Q014] [data-act=instr-pick][data-instr='irish bouzouki']")
                    H.wait_still(pg, "document.body.innerHTML", 10, 200)
                    got = pg.evaluate(f"[document.querySelector('{sec} [data-f=primary]').value, (document.querySelector('{sec} [data-f=credit], {sec} [data-f=role-credit]') || {{}}).value || '']")
                    print('   B)', got)
                    ok = ok and got[0] == 'irish bouzouki'
                results.append(ok and not errs)
                b.close()
    finally:
        H.ENTRIES_VIEW = 'legacy'
        H.discogs_release = orig
        H.ATTRS.clear()
        H.ATTRS.update(attrs0)
        H.ITREE_EDGES.clear()
        H.LINKED['link_attribute_type'] = linked0
        H.ARTISTS.pop(3321, None)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_dsup3106():
    """Credits Importer 3.106.0 (collected item Z-DSUP; rules S172, S173, S174): the import against what MusicBrainz has.
    MusicBrainz: Drum Guy drums on track 1 (as always in these tests) and piano on track 2; Sax Man saxophone on all four recordings; Sax Two saxophone on
    them; Fine Man tenor saxophone on them; Bass Man double bass on track 1 without a date. Discogs: Drum Guy Drums and Electric Guitar, Sax Man
    Tenor Saxophone, Sax Two Tenor Saxophone and Alto Saxophone, Fine Man Saxophone, Bass Man Double Bass (all tracks); the notes
    "Recorded March 1–3, 2001".
    A) Drum Guy: "Compared with MusicBrainz – Only on MusicBrainz: piano (1×)", electric guitar held on Skip ("Add anyway"), drums not
       (MusicBrainz has them). Fine Man: saxophone held (MusicBrainz more precise). Sax Man: "tenor saxophone instead of
       saxophone" – "Update". Sax Two: tenor and alto saxophone on the release (MusicBrainz keeps saxophone on the recordings).
    A2) (review) Drum Guy's drums typed into ("gui"): not held (a row changed by hand).
    B) The date matrix applied: Bass Man "Date of double bass: MusicBrainz has none – add 2001-03" – ([Z-DSUP3] 3.107.0) taken already.
    C) "Update", "Take", "Add anyway" and staged (the editor with MusicBrainz's relationships of Sax Man and Bass Man): Sax Man's four
       relationships of MusicBrainz now tenor saxophone (edited, not added),
       Bass Man's on track 1 with 2001-03, Drum Guy's electric guitar added; Fine Man nothing.
    D) The matrix: compact, the line "only on MusicBrainz" with piano; full, a yellow line of its own.
    (From 3.214.0 with S434 off – the electric guitar held and asked as until 3.213.0; see case_dsupclear3214.)"""
    import copy
    H.RULES_OFF = ['S434']
    orig = H.discogs_release
    lts0, attrs0, extra0 = copy.deepcopy(H.LTS), copy.deepcopy(H.ATTRS), copy.deepcopy(H.MB_EXTRA)
    linked0 = copy.deepcopy({k: H.LINKED.get(k) for k in ('link_type', 'link_attribute_type')})
    H.attr(9132, 'tenor saxophone', 14, 14)
    H.ITREE_EDGES[:] = [(9106, 9107), (9106, 9132)]  # ([Z-ITREE] 3.107.0) flat as on MusicBrainz, the kinds in the tree
    H.lt(44, H.uid('1aaa0000', 44), 'instrument', 'artist', 'release', (14, 1, 194, 596))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    PEOPLE = [('Sax Man', 3331, 'Tenor Saxophone'), ('Sax Two', 3332, 'Tenor Saxophone, Alto Saxophone'), ('Fine Man', 3333, 'Saxophone'), ('Bass Man', 3334, 'Double Bass')]
    for n, i, _r in PEOPLE:
        H.ARTISTS[i] = (H.uid('dddddddd', i), n)
    rel_ = lambda i, name, attrs: {'target-type': 'artist', 'type': 'instrument', 'type-id': H.LTS[148]['gid'], 'attributes': attrs, 'attribute-values': {},
                                   'artist': {'id': H.ARTISTS[i][0], 'name': name}, 'begin': '', 'end': ''}
    for k, rec in enumerate(H.REC):
        H.MB_EXTRA[rec] = H.MB_EXTRA.get(rec, []) + [rel_(3331, 'Sax Man', ['saxophone']), rel_(3332, 'Sax Two', ['saxophone']), rel_(3333, 'Fine Man', ['tenor saxophone'])] \
            + ([rel_(3334, 'Bass Man', ['double bass'])] if k == 0 else []) + ([{**rel_(3004, 'Drum Guy', ['piano']), 'artist': {'id': H.ARTISTS[3004][0], 'name': 'Drum Guy'}}] if k == 1 else [])

    def rel():
        d = orig()
        d['extraartists'] = [{'name': 'Drum Guy', 'anv': '', 'role': 'Drums, Electric Guitar', 'tracks': '', 'id': 3004, 'join': ''}] \
            + [{'name': n, 'anv': '', 'role': r, 'tracks': '', 'id': i, 'join': ''} for n, i, r in PEOPLE]
        d['companies'] = []
        d['notes'] = 'Recorded March 1–3, 2001.'
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    BOX = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      if (!g) return null; const b = g.querySelector('[data-el=dsup]');
      return { lines: b ? [...b.querySelectorAll('.dci-dsup-l')].map(l => [l.dataset.dsup, l.textContent.replace(/\\s+/g, ' ').trim()]) : [],
        rows: [...g.querySelectorAll('tr.dci-row')].map(tr => { const lv = tr.querySelector('[data-act=level][aria-pressed=true]'); const pr = tr.querySelector('[data-f=primary]');
          return [pr ? pr.value : '', lv ? lv.dataset.level : '', tr.classList.contains('dci-dsup-mark')]; }) }; }"""
    STATES = """(gids) => { const out = []; const seen = new WeakSet(); let steps = 0;
      const names = (t) => { const o = []; const walk = (n) => { if (!n || typeof n !== 'object') return; if (n.value && n.value.type) o.push(n.value.typeName || n.value.type.name || ''); walk(n.left); walk(n.right); }; walk(t); return o.sort(); };
      const visit = (v, d) => { if (!v || typeof v !== 'object' || seen.has(v) || d > 40 || steps++ > 400000) return; seen.add(v);
        if (v.linkTypeID && v.entity0 && v.entity1 && gids.includes(v.entity0.gid)) out.push([v.entity0.name, v.entity1.gid, names(v.attributes), v.begin_date ? [v.begin_date.year, v.begin_date.month].join('-') : '', v._status]);
        if (v instanceof Map) { v.forEach((x) => visit(x, d + 1)); return; } Object.keys(v).forEach((k) => visit(v[k], d + 1)); };
      visit(MB.relationshipEditor.state, 0); return out; }"""
    results = []
    try:
        with sync_playwright() as p:
            H.ENTRIES_VIEW = 'legacy'
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            dg, sm, s2, fm = [pg.evaluate(BOX, n) for n in ('Drum Guy', 'Sax Man', 'Sax Two', 'Fine Man')]
            print('A)', dg, '\n  ', sm, '\n  ', s2, '\n  ', fm)
            # (3.289.0, S754) a supplement that differs is a question of the entry's list (must); what MusicBrainz covers is none
            DT = "(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name); const b = g && g.querySelector('[data-el=dsup]'); const t = b && b.closest('.dci-task-box'); return t ? t.dataset.task + ' ' + t.className : ''; }"
            dtask = [pg.evaluate(DT, n) for n in ('Drum Guy', 'Sax Man', 'Fine Man')]
            print('A-task)', dtask)
            results.append(dtask == ['dsup dci-task dci-task-must dci-task-box', 'dsup dci-task dci-task-must dci-task-box', ''])
            results.append(bool(dg) and ['mbonly', 'Only on MusicBrainz: piano (1×)'] in dg['lines'] and any(l[0] == 'conflict' for l in dg['lines'])
                           and any(r[1] == 'skip' and r[2] for r in dg['rows'])
                           and bool(sm) and any(l[0] == 'update' and 'Replace “saxophone” in MusicBrainz' in l[1] for l in sm['lines'])
                           and bool(s2) and sorted(r[0] for r in s2['rows'] if r[1] == 'release') == ['alto saxophone', 'tenor saxophone'] and sum(l[0] == 'release' for l in s2['lines']) == 2
                           and bool(fm) and any(l[0] == 'covered' for l in fm['lines']) and all(r[1] == 'skip' for r in fm['rows']))
            # (review) a role typed into is not held: Drum Guy's drums changed by hand stay on their level
            dsec0 = sec_sel(pg, 'Drum Guy')
            inp = pg.locator(f"{dsec0} tr.dci-row [data-f=primary]").first
            inp.fill('gui')
            H.settle(pg, 900)
            typed = pg.evaluate(BOX, 'Drum Guy')
            inp.fill('drums (drum set)')
            inp.press('Tab')
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            print('A2)', typed)
            results.append(any(r[0] == 'gui' and r[1] == 'recording' for r in typed['rows']))
            pg.click('[data-act=dm-apply]')
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            bm = pg.evaluate(BOX, 'Bass Man')
            print('B)', bm)
            results.append(bool(bm) and any(l[0] == 'date-add' and 'add 2001-03' in l[1] for l in bm['lines']))
            # the relationships of MusicBrainz as the relationship editor has them (the test's editor: "existingRels")
            import json as _j
            at = lambda i: {'type': {'gid': H.ATTRS[i]['gid'], 'id': i, 'name': H.ATTRS[i]['name']}, 'typeID': i, 'typeName': H.ATTRS[i]['name']}
            ex = [{'id': 9100 + k, 'linkTypeID': 148, 'entity0': {'gid': H.ARTISTS[3331][0], 'entityType': 'artist', 'id': 3331, 'name': 'Sax Man'},
                   'entity1': {'gid': rec, 'entityType': 'recording', 'id': 5001 + k, 'name': 'x'}, 'begin_date': None, 'end_date': None, 'ended': False,
                   'attributes': {'__tree': [at(9106)]}, 'entity0_credit': '', 'entity1_credit': '', '_status': 0} for k, rec in enumerate(H.REC)]
            ex.append({'id': 9200, 'linkTypeID': 148, 'entity0': {'gid': H.ARTISTS[3334][0], 'entityType': 'artist', 'id': 3334, 'name': 'Bass Man'},
                       'entity1': {'gid': H.REC[0], 'entityType': 'recording', 'id': 5001, 'name': 'x'}, 'begin_date': None, 'end_date': None, 'ended': False,
                       'attributes': {'__tree': [at(9102)]}, 'entity0_credit': '', 'entity1_credit': '', '_status': 0})
            pg.evaluate(f"(() => {{ const re = MB.relationshipEditor; re.state = {{ ...re.state, existingRels: {_j.dumps(ex)} }}; }})()")
            pg.click(f"{sec_sel(pg, 'Sax Man')} [data-el=dsup] [data-act=dsup-take]")
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            # ([Z-DSUP3] 3.107.0) a date MusicBrainz does not have is taken without a click
            taken = pg.locator(f"{sec_sel(pg, 'Bass Man')} [data-el=dsup] [data-act=dsup-date]").first.get_attribute('aria-pressed')
            print('B2)', taken)
            results.append(taken == 'true')
            pg.click(f"{sec_sel(pg, 'Drum Guy')} [data-el=dsup] [data-act=dsup-take]")
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            H.stage_click(pg, least=2000)
            added = pg.evaluate("""MB.relationshipEditor.state.added.map((r) => [((r.entity0 || {}).name || ''), r._status, ((r.attributes && r.attributes.__tree) || []).map((x) => x.typeName || x.type.name).sort().join(','),
              r.begin_date ? [r.begin_date.year, r.begin_date.month].join('-') : ''])""")
            print('C)', added)
            sax = [x for x in added if x[0] == 'Sax Man']
            bass = [x for x in added if x[0] == 'Bass Man' and x[1] == 2]
            results.append(len(sax) == 4 and all(x[1] == 2 and x[2] == 'tenor saxophone' for x in sax) and len(bass) == 1 and bass[0][3] == '2001-3' and bass[0][2] == 'double bass'
                           and not any(x[0] == 'Fine Man' for x in added) and sum(x[0] == 'Drum Guy' and x[2] == 'electric guitar' and x[1] == 1 for x in added) == 4)
            print('Fehler:', errs)
            results.append(not errs)
            b.close()
        with sync_playwright() as p:
            H.ENTRIES_VIEW = 'matrix'
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            dsec = sec_sel(pg, 'Drum Guy')
            wide = pg.evaluate(f"[...document.querySelectorAll('{dsec} tr.dci-em-mbonly')].map(t => t.textContent.replace(/\\s+/g, ' ').trim())")
            pg.click('.dci-head [data-act=view-toggle]')
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            line = pg.evaluate(f"(() => {{ const l = document.querySelector('{dsec} [data-el=mbonly]'); return l ? l.textContent.replace(/\\s+/g, ' ').trim() : ''; }})()")
            print('D)', line, wide)
            results.append(line == 'only on MusicBrainz piano (1×)' and wide == ['only on MusicBrainz piano (1×)'] and not errs)
            b.close()
    finally:
        H.RULES_OFF = []
        H.ENTRIES_VIEW = 'legacy'
        H.discogs_release = orig
        H.LTS.clear()
        H.LTS.update(lts0)
        H.ATTRS.clear()
        H.ATTRS.update(attrs0)
        H.ITREE_EDGES.clear()
        H.MB_EXTRA.clear()
        H.MB_EXTRA.update(extra0)
        for k, v in linked0.items():
            H.LINKED[k] = v
        for _n, i, _r in PEOPLE:
            H.ARTISTS.pop(i, None)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_itree3107():
    """Credits Importer 3.107.0 (Z-ITREE): MusicBrainz's relationship editor has its instruments flat (all right below "instrument") –
    which is a kind of which is in the instruments' tree (the workflow's file on the data branch, else MusicBrainz's "type of").
    Reed Man: Soprano Saxophone, Tenor Saxophone (Discogs), "on the release".
    A) No file of the workflow (404): MusicBrainz asked for the instruments (/ws/2/instrument/…?inc=instrument-rels) – the automatic row
       "saxophone" (both "type of" saxophone); kept in this browser.
    B) With the file (soprano and tenor saxophone below saxophone): "saxophone" without asking MusicBrainz; the file kept in this browser.
    C) The kinds of bouzouki asked from the tree as well (irish bouzouki, tzouras – flat attributes).
    (review) In A and B: Up Man's "Tenor Saxophone" against MusicBrainz's saxophone – an update, no conflict (not judged before the tree is there)."""
    # ([3.280.0] the fixed waits kept here: the case times what it tests, or waits for another tab)
    import copy
    orig = H.discogs_release
    lts0, attrs0 = copy.deepcopy(H.LTS), copy.deepcopy(H.ATTRS)
    linked0 = copy.deepcopy({k: H.LINKED.get(k) for k in ('link_type', 'link_attribute_type')})
    for i, n in ((9131, 'soprano saxophone'), (9132, 'tenor saxophone'), (9150, 'bouzouki'), (9151, 'irish bouzouki'), (9152, 'tzouras')):
        H.attr(i, n, 14, 14)
    H.lt(44, H.uid('1aaa0000', 44), 'instrument', 'artist', 'release', (14, 1, 194, 596))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    g = lambda i: H.ATTRS[i]['gid']
    H.ARTISTS[3341] = (H.uid('dddddddd', 3341), 'Reed Man')
    H.ARTISTS[3342] = (H.uid('dddddddd', 3342), 'Bo Zou')
    H.ARTISTS[3343] = (H.uid('dddddddd', 3343), 'Up Man')
    extra0 = copy.deepcopy(H.MB_EXTRA)
    # ((review) MusicBrainz has Up Man's saxophone on the recordings: "tenor saxophone" an update – also while the tree comes from MusicBrainz
    for rec in H.REC:
        H.MB_EXTRA[rec] = H.MB_EXTRA.get(rec, []) + [{'target-type': 'artist', 'type': 'instrument', 'type-id': H.LTS[148]['gid'], 'attributes': ['saxophone'],
                                                       'attribute-values': {}, 'artist': {'id': H.ARTISTS[3343][0], 'name': 'Up Man'}, 'begin': '', 'end': ''}]

    def rel():
        d = orig()
        d['extraartists'] = [{'name': 'Reed Man', 'anv': '', 'role': 'Soprano Saxophone, Tenor Saxophone', 'tracks': '', 'id': 3341, 'join': ''},
                             {'name': 'Bo Zou', 'anv': '', 'role': 'Bouzouki', 'tracks': '', 'id': 3342, 'join': ''},
                             {'name': 'Up Man', 'anv': '', 'role': 'Tenor Saxophone', 'tracks': '', 'id': 3343, 'join': ''}]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    AUTO = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      if (!g) return null; return [...g.querySelectorAll('tr.dci-row')].filter(tr => tr.querySelector('[data-act=level][data-level=recording][aria-pressed=true]'))
        .map(tr => (tr.querySelector('[data-f=primary]') || { value: '?' }).value); }"""
    OPTS = """(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Bo Zou');
      return g ? [...g.querySelectorAll('[data-question=Q014] [data-act=instr-pick]')].map(b => b.dataset.instr) : null; })()"""
    results = []

    def run(ctx, label):
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 300)
        pg.click(f"{sec_sel(pg, 'Reed Man')} [data-act=insts-set][data-insts=release]")
        H.wait_for(pg, f"(({AUTO})('Reed Man') || []).join() === 'saxophone' && ({OPTS} || []).length >= 3", 20)
        auto = pg.evaluate(AUTO, 'Reed Man')
        opts = pg.evaluate(OPTS)
        H.wait_for(pg, "!!document.querySelector('section.dci-group [data-el=dsup] [data-dsup=update]')", 20)
        upd = pg.evaluate("[...document.querySelectorAll('section.dci-group [data-el=dsup] .dci-dsup-l')].map(l => [l.dataset.dsup, l.textContent.replace(/\\s+/g, ' ').trim()])")
        pg.wait_for_timeout(2500)  # (MusicBrainz's answers written to the browser after they stop)
        kept = pg.evaluate("[localStorage.getItem('dci-itree') !== null, Object.keys(JSON.parse(localStorage.getItem('dci-itree-live') || '{}')).length]")
        print(label, auto, opts, kept, upd, H.INSTRUMENT_REQUESTS, errs)
        return auto, opts, kept, errs, upd

    try:
        with sync_playwright() as p:
            H.ENTRIES_VIEW = 'legacy'
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            # A) no file: MusicBrainz asked
            H.ITREE_OFF[0] = True
            H.INSTRUMENT_RELS.update({g(9131): [(g(9106), 'backward')], g(9132): [(g(9106), 'backward')], g(9106): [(g(9131), 'forward'), (g(9132), 'forward')],
                                      g(9150): [(g(9151), 'forward'), (g(9152), 'forward')]})
            H.INSTRUMENT_REQUESTS.clear()
            auto, opts, kept, errs, upd = run(H.new_context(b), 'A)')
            asked = set(H.INSTRUMENT_REQUESTS)
            upd_ok = lambda u: any(x[0] == 'update' and 'Replace “saxophone” in MusicBrainz with “tenor saxophone”' in x[1] for x in u) and not any(x[0] in ('conflict', 'mbonly') for x in u)
            results.append(auto == ['saxophone'] and {g(9131), g(9132)} <= asked and not kept[0] and kept[1] >= 2 and upd_ok(upd) and not errs)
            # B) the file of the workflow: nothing asked
            H.ITREE_OFF[0] = False
            H.ITREE_EDGES[:] = [(9106, 9131), (9106, 9132), (9150, 9151), (9150, 9152)]
            H.INSTRUMENT_REQUESTS.clear()
            auto2, opts2, kept2, errs2, upd2 = run(H.new_context(b), 'B)')
            results.append(auto2 == ['saxophone'] and not H.INSTRUMENT_REQUESTS and kept2[0] and upd_ok(upd2) and not errs2)
            # C) the kinds of bouzouki (both runs)
            print('C)', opts, opts2)
            results.append(all(o and {'bouzouki', 'irish bouzouki', 'tzouras'} <= set(o) for o in (opts, opts2)))
            b.close()
    finally:
        H.ENTRIES_VIEW = 'legacy'
        H.discogs_release = orig
        H.ITREE_OFF[0] = False
        H.ITREE_EDGES.clear()
        H.INSTRUMENT_RELS.clear()
        H.LTS.clear()
        H.LTS.update(lts0)
        H.ATTRS.clear()
        H.ATTRS.update(attrs0)
        for k, v in linked0.items():
            H.LINKED[k] = v
        H.ARTISTS.pop(3341, None)
        H.ARTISTS.pop(3342, None)
        H.ARTISTS.pop(3343, None)
        H.MB_EXTRA.clear()
        H.MB_EXTRA.update(extra0)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_dsupdates3188():
    """Credits Importer 3.188.0 (collected item Z-DSUPDATES): MusicBrainz has three instrument relationships of Bass Man on the release
    without dates; Discogs names the same three without tracks, the notes "Recorded March 1–3, 2001". In the matrix view (instruments of
    an entry are joined into one relationship) with the instruments on the release and the date matrix applied: the three dates are
    "Taken ✓", and staged, each of the three relationships of MusicBrainz gets its date (until 3.187.0 the three edits were joined
    like new relationships and only the first was changed)."""
    import copy
    import json as _j
    orig = H.discogs_release
    lts0, attrs0, extra0 = copy.deepcopy(H.LTS), copy.deepcopy(H.ATTRS), copy.deepcopy(H.MB_EXTRA)
    linked0 = copy.deepcopy({k: H.LINKED.get(k) for k in ('link_type', 'link_attribute_type')})
    H.lt(44, H.uid('1aaa0000', 44), 'instrument', 'artist', 'release', (14, 1, 194, 596))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.ARTISTS[3334] = (H.uid('dddddddd', 3334), 'Bass Man')
    by = {a['name']: i for i, a in H.ATTRS.items()}
    INST = ['double bass', 'piano', 'guitar']
    rel_ = lambda attrs: {'target-type': 'artist', 'type': 'instrument', 'type-id': H.LTS[44]['gid'], 'attributes': attrs, 'attribute-values': {},
                          'artist': {'id': H.ARTISTS[3334][0], 'name': 'Bass Man'}, 'begin': '', 'end': ''}
    H.MB_EXTRA[H.REL] = H.MB_EXTRA.get(H.REL, []) + [rel_([n]) for n in INST]

    def rel():
        d = orig()
        d['extraartists'] = [{'name': 'Bass Man', 'anv': '', 'role': 'Double Bass, Piano, Guitar', 'tracks': '', 'id': 3334, 'join': ''}]
        d['companies'] = []
        d['notes'] = 'Recorded March 1–3, 2001.'
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    results = []
    try:
        with sync_playwright() as p:
            H.ENTRIES_VIEW = 'matrix'
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            sec = sec_sel(pg, 'Bass Man')
            pg.click(f'{sec} [data-act=insts-set][data-insts=release]')
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            pg.click('[data-act=dm-apply]')
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            taken = pg.evaluate(f"[...document.querySelectorAll('{sec} [data-el=dsup] [data-act=dsup-date]')].map(b => b.getAttribute('aria-pressed'))")
            at = lambda i: {'type': {'gid': H.ATTRS[i]['gid'], 'id': i, 'name': H.ATTRS[i]['name']}, 'typeID': i, 'typeName': H.ATTRS[i]['name']}
            ex = [{'id': 9300 + k, 'linkTypeID': 44, 'entity0': {'gid': H.ARTISTS[3334][0], 'entityType': 'artist', 'id': 3334, 'name': 'Bass Man'},
                   'entity1': {'gid': H.REL, 'entityType': 'release', 'id': 7001, 'name': 'Testalbum'}, 'begin_date': None, 'end_date': None, 'ended': False,
                   'attributes': {'__tree': [at(by[n])]}, 'entity0_credit': '', 'entity1_credit': '', '_status': 0} for k, n in enumerate(INST)]
            pg.evaluate(f"(() => {{ const re = MB.relationshipEditor; re.state = {{ ...re.state, existingRels: {_j.dumps(ex)} }}; }})()")
            H.stage_click(pg, least=2000)
            edited = sorted(pg.evaluate("""MB.relationshipEditor.state.added.filter((r) => (r.entity0 || {}).name === 'Bass Man' && (r.entity1 || {}).entityType === 'release')
              .map((r) => [r._status, ((r.attributes && r.attributes.__tree) || []).map((x) => x.typeName || x.type.name).sort().join(','), r.begin_date ? [r.begin_date.year, r.begin_date.month, r.begin_date.day].join('-') : ''])"""))
            print('A) Taken:', taken, '| im Editor:', edited, '| Fehler:', errs)
            results.append(taken == ['true'] and edited == sorted([[2, n, '2001-3-1'] for n in INST]) and not errs)
            b.close()
    finally:
        H.discogs_release = orig
        H.ENTRIES_VIEW = 'legacy'
        H.LTS.clear(); H.LTS.update(lts0)
        H.ATTRS.clear(); H.ATTRS.update(attrs0)
        H.MB_EXTRA.clear(); H.MB_EXTRA.update(extra0)
        for k, v in linked0.items():
            H.LINKED[k] = v
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_dsupask3188():
    """Credits Importer 3.188.0 (collected item Z-DSUPASK; until 3.363.0 rule S328, since 3.364.0 S434's): MusicBrainz has Chime Guy with chimes and piano on all four recordings;
    Discogs names him with "Chaims, Guitar".
    A) "Chaims" is a slip of spelling of "chimes": the box says so ("looks like “chimes” … nothing to add", with "Not the same") – no question; the guitar is added.
    B) "Not the same" for "Chaims": a question – "is the existing “chimes”", "is the existing “piano”", "＋ Add … as a new role"; the footer counts one question.
    C) "… is the existing “piano”": the line says so, no question left.
    D) S434 off, by its own id and by S328: the line with "Add anyway" alone, for the guitar too."""
    import copy
    orig = H.discogs_release
    lts0, attrs0, extra0 = copy.deepcopy(H.LTS), copy.deepcopy(H.ATTRS), copy.deepcopy(H.MB_EXTRA)
    linked0 = copy.deepcopy({k: H.LINKED.get(k) for k in ('link_type', 'link_attribute_type')})
    H.attr(9150, 'chimes', 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.ARTISTS[3335] = (H.uid('dddddddd', 3335), 'Chime Guy')
    rel_ = lambda attrs: {'target-type': 'artist', 'type': 'instrument', 'type-id': H.LTS[148]['gid'], 'attributes': attrs, 'attribute-values': {},
                          'artist': {'id': H.ARTISTS[3335][0], 'name': 'Chime Guy'}, 'begin': '', 'end': ''}
    for rec in H.REC:
        H.MB_EXTRA[rec] = H.MB_EXTRA.get(rec, []) + [rel_(['chimes']), rel_(['piano'])]

    def rel():
        d = orig()
        d['extraartists'] = [{'name': 'Chime Guy', 'anv': '', 'role': 'Chaims, Guitar', 'tracks': '', 'id': 3335, 'join': ''}]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    BOX = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      const b = g && g.querySelector('[data-el=dsup]');
      return b ? [...b.querySelectorAll('.dci-dsup-l')].map(l => [l.dataset.dsup, l.textContent.replace(/\\s+/g, ' ').trim(), [...l.querySelectorAll('button')].map(x => x.textContent.trim())]) : []; }"""
    QUEST = "String(document.querySelectorAll('#dci-overlay [data-el=dsup] .dci-yell-must').length)"
    results = []
    try:
        with sync_playwright() as p:
            H.ENTRIES_VIEW = 'legacy'
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            box = pg.evaluate(BOX, 'Chime Guy')
            H.settle(pg, 600)
            q = pg.evaluate(QUEST)
            print('A)', box, '| Fragen:', q)
            kinds = lambda bx: sorted(l[0] for l in bx if l[0] in ('same', 'conflict', 'add'))  # noqa: E731
            same = [l for l in box if l[0] == 'same']
            results.append(kinds(box) == ['add', 'same'] and 'looks like “chimes”' in same[0][1] and same[0][2] == ['Not the same'] and q == '0')
            sec = sec_sel(pg, 'Chime Guy')
            pg.locator(f"{sec} [data-el=dsup] [data-act=dsup-notsame]").first.click()
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            H.settle(pg, 600)
            box, q = pg.evaluate(BOX, 'Chime Guy'), pg.evaluate(QUEST)
            ask = [l for l in box if l[0] == 'conflict']
            print('B)', ask, '| Fragen:', q)
            results.append(kinds(box) == ['add', 'conflict'] and ask[0][2] == ['“Chaims” is the existing “chimes” – add nothing', '“Chaims” is the existing “piano” – add nothing', '＋ Add “Chaims” as a new role'] and q == '1')
            pg.click(f"{sec} [data-el=dsup] [data-act=dsup-same][data-mb=piano]")
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            H.settle(pg, 600)
            box, q = pg.evaluate(BOX, 'Chime Guy'), pg.evaluate(QUEST)
            print('C)', [l[:2] for l in box], '| Fragen:', q, '| Fehler:', errs)
            results.append(kinds(box) == ['add', 'same'] and any('is “piano” on MusicBrainz' in l[1] for l in box) and q == '0' and not errs)
            for off in ('S434', 'S328'):
                H.RULES_OFF = [off]
                try:
                    pg, errs = H.open_mb_edit(H.new_context(b), companion=False)
                finally:
                    H.RULES_OFF = []
                pg.wait_for_selector('#dci-open', timeout=20000)
                H.open_dashboard(pg)
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
                H.wait_still(pg, "document.body.innerHTML", 10, 400)
                box = pg.evaluate(BOX, 'Chime Guy')
                print('D)', off, [l for l in box if l[0] != 'mbonly'])
                results.append(kinds(box) == ['conflict', 'conflict'] and all(l[2] == ['Add anyway'] for l in box if l[0] == 'conflict') and not errs)
            b.close()
    finally:
        H.RULES_OFF = []
        H.discogs_release = orig
        H.LTS.clear(); H.LTS.update(lts0)
        H.ATTRS.clear(); H.ATTRS.update(attrs0)
        H.MB_EXTRA.clear(); H.MB_EXTRA.update(extra0)
        for k, v in linked0.items():
            H.LINKED[k] = v
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_dsupother3200():
    """Credits Importer 3.200.0 (collected item Z-DATEINRANGE, S384): the dates of the pools against MusicBrainz's. MusicBrainz: In Man
    double bass on all four recordings with 2001-03-01 – 2001-03-05; Out Man trombone on them with 2001-04. Discogs: both; the notes
    "Recorded March 1–3, 2001".
    A) The date matrix applied: In Man – the source's date lies within MusicBrainz's: nothing offered, his row stays on Skip. Out Man –
       another date: "＋ Add beside it" (pressed) · "⇄ Replace MusicBrainz's".
    B) Staged as it is: Out Man's trombone added four times with 2001-03 (the recordings' date of March 1–3) beside MusicBrainz's (none edited).
    C) "⇄ Replace": the four of MusicBrainz edited to 2001-03, none added."""
    import copy
    import json as _j
    orig = H.discogs_release
    lts0, attrs0, extra0 = copy.deepcopy(H.LTS), copy.deepcopy(H.ATTRS), copy.deepcopy(H.MB_EXTRA)
    linked0 = copy.deepcopy({k: H.LINKED.get(k) for k in ('link_type', 'link_attribute_type')})
    H.attr(9160, 'trombone', 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    PEOPLE = [('In Man', 3361, 'Double Bass'), ('Out Man', 3362, 'Trombone')]
    for n, i, _r in PEOPLE:
        H.ARTISTS[i] = (H.uid('dddddddd', i), n)
    rel_ = lambda i, name, attrs, begin='', end='': {'target-type': 'artist', 'type': 'instrument', 'type-id': H.LTS[148]['gid'], 'attributes': attrs, 'attribute-values': {},
                                                     'artist': {'id': H.ARTISTS[i][0], 'name': name}, 'begin': begin, 'end': end or begin}
    for rec in H.REC:
        H.MB_EXTRA[rec] = H.MB_EXTRA.get(rec, []) + [rel_(3361, 'In Man', ['double bass'], '2001-03-01', '2001-03-05'), rel_(3362, 'Out Man', ['trombone'], '2001-04')]

    def rel():
        d = orig()
        d['extraartists'] = [{'name': n, 'anv': '', 'role': r, 'tracks': '', 'id': i, 'join': ''} for n, i, r in PEOPLE]
        d['companies'] = []
        d['notes'] = 'Recorded March 1–3, 2001.'
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    BOX = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      if (!g) return null; const b = g.querySelector('.dci-dsup[data-el=dsup]');
      return { lines: b ? [...b.querySelectorAll('.dci-dsup-l')].map(l => [l.dataset.dsup, l.textContent.replace(/\\s+/g, ' ').trim(),
          [...l.querySelectorAll('[data-act=dsup-other]')].map(x => x.dataset.choice + ':' + x.getAttribute('aria-pressed')).join(' ')]) : [],
        rows: [...g.querySelectorAll('tr.dci-row')].map(tr => { const lv = tr.querySelector('[data-act=level][aria-pressed=true]'); return lv ? lv.dataset.level : ''; }) }; }"""
    at = lambda i: {'type': {'gid': H.ATTRS[i]['gid'], 'id': i, 'name': H.ATTRS[i]['name']}, 'typeID': i, 'typeName': H.ATTRS[i]['name']}
    ex = [{'id': 9400 + k, 'linkTypeID': 148, 'entity0': {'gid': H.ARTISTS[3362][0], 'entityType': 'artist', 'id': 3362, 'name': 'Out Man'},
           'entity1': {'gid': rec, 'entityType': 'recording', 'id': 5001 + k, 'name': 'x'}, 'begin_date': {'year': 2001, 'month': 4, 'day': None},
           'end_date': {'year': 2001, 'month': 4, 'day': None}, 'ended': True,
           'attributes': {'__tree': [at(9160)]}, 'entity0_credit': '', 'entity1_credit': '', '_status': 0} for k, rec in enumerate(H.REC)]
    ADDED = """MB.relationshipEditor.state.added.filter((r) => (r.entity0 || {}).name === 'Out Man').map((r) => [r._status,
      [r.begin_date, r.end_date].map(d => d ? [d.year, d.month, d.day].filter(x => x != null).join('-') : '').join('..')])"""

    def run(p, replace=False):
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 300)
        pg.click('[data-act=dm-apply]')
        H.wait_still(pg, "document.body.innerHTML", 10, 300)
        im, om = pg.evaluate(BOX, 'In Man'), pg.evaluate(BOX, 'Out Man')
        if replace:
            pg.click(f"{sec_sel(pg, 'Out Man')} [data-act=dsup-other][data-choice=replace]")
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
        pg.evaluate(f"(() => {{ const re = MB.relationshipEditor; re.state = {{ ...re.state, existingRels: {_j.dumps(ex)} }}; }})()")
        H.stage_click(pg, least=2000)
        added = pg.evaluate(ADDED)
        b.close()
        return im, om, added, errs

    results = []
    try:
        with sync_playwright() as p:
            H.ENTRIES_VIEW = 'legacy'
            im, om, added, errs = run(p)
            print('A)', im, '\n  ', om)
            results.append(bool(im) and im['rows'] == ['skip'] and im['lines'] == []
                           and bool(om) and any(l[0] == 'date-other' and l[2] == 'add:true replace:false' for l in om['lines']))
            print('B)', added, '| Fehler:', errs)
            results.append(len(added) == 4 and all(x == [1, '2001-3..2001-3'] for x in added) and not errs)
            im, om, added, errs = run(p, replace=True)
            print('C)', added, '| Fehler:', errs)
            results.append(len(added) == 4 and all(x == [2, '2001-3..2001-3'] for x in added) and not errs)
    finally:
        H.discogs_release = orig
        H.LTS.clear(); H.LTS.update(lts0)
        H.ATTRS.clear(); H.ATTRS.update(attrs0)
        H.MB_EXTRA.clear(); H.MB_EXTRA.update(extra0)
        for k, v in linked0.items():
            H.LINKED[k] = v
        H.ENTRIES_VIEW = 'legacy'
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_dsup3107():
    """Credits Importer 3.107.0 (collected items Z-DSUP3, Z-DSUP2, Z-DSUPWHY): the dates of the pools for relationships MusicBrainz has.
    MusicBrainz: Wood Man trombone on all four recordings without a date; Same Man double bass on them with 2001-03; Prod Man piano on
    track 1. Discogs: Wood Man Trombone, Same Man Double Bass, Prod Man Producer; the notes "Recorded March 1–3, 2001".
    A) After the import: Wood Man's and Same Man's rows on Skip (MusicBrainz has them); Prod Man without the box (his source names no
       instrument – no "only on MusicBrainz: piano").
    B) The date matrix applied: Wood Man's row back on the recordings, "add 2001-03" taken without a click; Same Man's stays on Skip
       (MusicBrainz has the date).
    C) Staged (the editor with Wood Man's four relationships): the four edited with 2001-03, none added.
    D) Developer mode, "show why an entry has no box": Prod Man's grey note names MusicBrainz's piano; Same Man's says his rows are all
       MusicBrainz's already (on Skip) – compared once the pools are applied. (review) B2: a click takes the date back, another again."""
    import copy
    import json as _j
    orig = H.discogs_release
    lts0, attrs0, extra0 = copy.deepcopy(H.LTS), copy.deepcopy(H.ATTRS), copy.deepcopy(H.MB_EXTRA)
    linked0 = copy.deepcopy({k: H.LINKED.get(k) for k in ('link_type', 'link_attribute_type')})
    H.attr(9160, 'trombone', 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    PEOPLE = [('Wood Man', 3351, 'Trombone'), ('Same Man', 3352, 'Double Bass'), ('Prod Man', 3353, 'Producer')]
    for n, i, _r in PEOPLE:
        H.ARTISTS[i] = (H.uid('dddddddd', i), n)
    rel_ = lambda i, name, attrs, begin='': {'target-type': 'artist', 'type': 'instrument', 'type-id': H.LTS[148]['gid'], 'attributes': attrs, 'attribute-values': {},
                                             'artist': {'id': H.ARTISTS[i][0], 'name': name}, 'begin': begin, 'end': begin}
    for k, rec in enumerate(H.REC):
        H.MB_EXTRA[rec] = H.MB_EXTRA.get(rec, []) + [rel_(3351, 'Wood Man', ['trombone']), rel_(3352, 'Same Man', ['double bass'], '2001-03')] \
            + ([rel_(3353, 'Prod Man', ['piano'])] if k == 0 else [])

    def rel():
        d = orig()
        d['extraartists'] = [{'name': n, 'anv': '', 'role': r, 'tracks': '', 'id': i, 'join': ''} for n, i, r in PEOPLE]
        d['companies'] = []
        d['notes'] = 'Recorded March 1–3, 2001.'
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    BOX = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      if (!g) return null; const b = g.querySelector('.dci-dsup[data-el=dsup]'); const w = g.querySelector('.dci-dsupwhy');
      return { lines: b ? [...b.querySelectorAll('.dci-dsup-l')].map(l => [l.dataset.dsup, l.textContent.replace(/\\s+/g, ' ').trim(), (l.querySelector('[data-act=dsup-date]') || { getAttribute: () => '' }).getAttribute('aria-pressed')]) : [],
        why: w ? [w.dataset.why, w.textContent.trim()] : null,
        rows: [...g.querySelectorAll('tr.dci-row')].map(tr => { const lv = tr.querySelector('[data-act=level][aria-pressed=true]'); const pr = tr.querySelector('[data-f=primary]');
          return [pr ? pr.value : '', lv ? lv.dataset.level : '']; }) }; }"""
    results = []
    try:
        with sync_playwright() as p:
            H.ENTRIES_VIEW = 'legacy'
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            wm, sm, pm = [pg.evaluate(BOX, n) for n in ('Wood Man', 'Same Man', 'Prod Man')]
            print('A)', wm, '\n  ', sm, '\n  ', pm)
            results.append(bool(wm) and [r[1] for r in wm['rows']] == ['skip'] and bool(sm) and [r[1] for r in sm['rows']] == ['skip']
                           and bool(pm) and pm['lines'] == [])
            pg.click('[data-act=dm-apply]')
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            wm2, sm2 = pg.evaluate(BOX, 'Wood Man'), pg.evaluate(BOX, 'Same Man')
            print('B)', wm2, '\n  ', sm2)
            results.append([r[1] for r in wm2['rows']] == ['recording'] and any(l[0] == 'date-add' and 'add 2001-03' in l[1] and l[2] == 'true' for l in wm2['lines'])
                           and [r[1] for r in sm2['rows']] == ['skip'] and sm2['lines'] == [])
            # ((review) a click takes the date back, another takes it again
            btn = f"{sec_sel(pg, 'Wood Man')} [data-el=dsup] [data-act=dsup-date]"
            pg.click(btn)
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            back = pg.locator(btn).first.get_attribute('aria-pressed')
            pg.click(btn)
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            again = pg.locator(btn).first.get_attribute('aria-pressed')
            print('B2)', back, again)
            results.append(back == 'false' and again == 'true')
            at = lambda i: {'type': {'gid': H.ATTRS[i]['gid'], 'id': i, 'name': H.ATTRS[i]['name']}, 'typeID': i, 'typeName': H.ATTRS[i]['name']}
            ex = [{'id': 9300 + k, 'linkTypeID': 148, 'entity0': {'gid': H.ARTISTS[3351][0], 'entityType': 'artist', 'id': 3351, 'name': 'Wood Man'},
                   'entity1': {'gid': rec, 'entityType': 'recording', 'id': 5001 + k, 'name': 'x'}, 'begin_date': None, 'end_date': None, 'ended': False,
                   'attributes': {'__tree': [at(9160)]}, 'entity0_credit': '', 'entity1_credit': '', '_status': 0} for k, rec in enumerate(H.REC)]
            pg.evaluate(f"(() => {{ const re = MB.relationshipEditor; re.state = {{ ...re.state, existingRels: {_j.dumps(ex)} }}; }})()")
            H.stage_click(pg, least=2000)
            added = pg.evaluate("""MB.relationshipEditor.state.added.map((r) => [((r.entity0 || {}).name || ''), r._status, ((r.attributes && r.attributes.__tree) || []).map((x) => x.typeName || x.type.name).sort().join(','),
              r.begin_date ? [r.begin_date.year, r.begin_date.month].join('-') : ''])""")
            mine = [x for x in added if x[0] in ('Wood Man', 'Same Man')]
            print('C)', mine)
            results.append(len(mine) == 4 and all(x[:4] == ['Wood Man', 2, 'trombone', '2001-3'] for x in mine))
            print('Fehler:', errs)
            results.append(not errs)
            # D) developer mode: why no box
            ctx2 = H.new_context(b)
            pg2, errs2 = H.open_mb_edit(ctx2, companion=False)
            pg2.on('dialog', lambda d: d.accept())
            pg2.evaluate("localStorage.setItem('dci-dev', 'true'); localStorage.setItem('dci-dsup-why', 'true')")
            pg2.reload()
            pg2.add_script_tag(content=H.MAIN)
            pg2.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg2)
            H.wait_for(pg2, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.wait_still(pg2, "document.body.innerHTML", 10, 300)
            pm3, sm3 = pg2.evaluate(BOX, 'Prod Man'), pg2.evaluate(BOX, 'Same Man')
            print('D)', pm3['why'], sm3['why'])
            results.append(bool(pm3['why']) and pm3['why'][0] == 'noMatch' and 'instrument piano on 1 recordings' in pm3['why'][1]
                           and pm3['why'][1].startswith('MB x Vibecode: Credits Importer – compared with MusicBrainz (developer mode):')
                           and bool(sm3['why']) and sm3['why'][0] == 'allThere' and 'all its 1 rows' in sm3['why'][1] and not errs2)
            b.close()
    finally:
        H.ENTRIES_VIEW = 'legacy'
        H.discogs_release = orig
        H.LTS.clear()
        H.LTS.update(lts0)
        H.ATTRS.clear()
        H.ATTRS.update(attrs0)
        H.MB_EXTRA.clear()
        H.MB_EXTRA.update(extra0)
        for k, v in linked0.items():
            H.LINKED[k] = v
        for _n, i, _r in PEOPLE:
            H.ARTISTS.pop(i, None)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_lvlrg3108():
    """Credits Importer 3.108.0 (collected item Z-LVLRG): "Level for all rows: … Release group". All rows on the release first; then
    "Release group": the A&R row goes there (MusicBrainz has "artists and repertoire" on the release group), the others stay on the
    release – a message names their roles. B) (review) MusicBrainz without the release group: no row moved, a warning."""
    orig = H.discogs_release
    H.ARTISTS[3361] = (H.uid('dddddddd', 3361), 'Rep Guy')

    def rel():
        d = orig()
        d['extraartists'] = [{'name': 'Rep Guy', 'anv': '', 'role': 'A&R', 'tracks': '', 'id': 3361, 'join': ''},
                             {'name': 'Drum Guy', 'anv': '', 'role': 'Drums', 'tracks': '', 'id': 3004, 'join': ''}]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    LV = """[...document.querySelectorAll('tr.dci-row')].map(tr => [(tr.closest('section.dci-group').querySelector('.dci-gname strong') || {}).textContent.trim(),
      (tr.querySelector('[data-act=level][aria-pressed=true]') || { dataset: {} }).dataset.level || ''])"""
    results = []
    try:
        with sync_playwright() as p:
            H.ENTRIES_VIEW = 'legacy'
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            btns = pg.evaluate("[...document.querySelectorAll('[data-el=toolbar] [data-act=bulk-level]')].map(b => b.dataset.level)")
            pg.locator('[data-el=toolbar] [data-act=bulk-level][data-level=release]').evaluate('b => b.click()')
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            l1 = pg.evaluate(LV)
            pg.locator('[data-el=toolbar] [data-act=bulk-level][data-level=release_group]').evaluate('b => b.click()')
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            l2 = pg.evaluate(LV)
            msg = pg.evaluate("[...document.querySelectorAll('.dci-msg, [data-el=messages] li, .dci-messages li')].map(m => m.textContent.replace(/\\s+/g, ' ').trim()).filter(t => /Release group:/.test(t))")
            print('Knöpfe:', btns, '| Release:', l1, '| Release group:', l2, '|', msg, '| Fehler:', errs)
            # ([Z-SCOPE] 3.112.0) no "only works" any more: the works' filter does it
            results.append(btns == ['recording', 'release', 'release_group', 'skip'] and ['Rep Guy', 'release'] in l1 and ['Rep Guy', 'release_group'] in l2
                           and ['Drum Guy', 'release'] in l2 and len(msg) == 1 and 'drums' in msg[0].lower() and 'stays' in msg[0] and not errs)
            ctx.close()
            # B) (review) MusicBrainz without the release group of the release: no row moved, a warning
            orig_ws = H.ws_release

            def ws(full=False):
                d = orig_ws(full)
                d.pop('release-group', None)
                return d
            H.ws_release = ws
            try:
                ctx = H.new_context(b)
                pg, errs = H.open_mb_edit(ctx, companion=False)
                pg.on('dialog', lambda d: d.accept())
                pg.wait_for_selector('#dci-open', timeout=20000)
                H.open_dashboard(pg)
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
                H.wait_still(pg, "document.body.innerHTML", 10, 300)
                before = pg.evaluate(LV)
                pg.locator('[data-el=toolbar] [data-act=bulk-level][data-level=release_group]').evaluate('b => b.click()')
                H.wait_still(pg, "document.body.innerHTML", 10, 200)
                after = pg.evaluate(LV)
                warn = pg.evaluate("[...document.querySelectorAll('.dci-msg, [data-el=messages] li, .dci-messages li')].map(m => m.textContent.replace(/\\s+/g, ' ').trim()).filter(t => /did not give the release group/.test(t))")
                print('B) ohne Release group:', before == after, '|', warn, '| Fehler:', errs)
                results.append(before == after and len(warn) == 1 and not errs)
            finally:
                H.ws_release = orig_ws
            b.close()
    finally:
        H.discogs_release = orig
        H.ARTISTS.pop(3361, None)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_emtype3108():
    """Credits Importer 3.108.0 (collected items Z-EMTYPE, Z-UNCR2). A) In the matrix the role of a line is a choice of MusicBrainz's
    types of its level (until 3.107.0 plain text – the role could not be changed there): "Artwork" (no type in the harness) shows
    "Artwork → no type" first, the tooltip names the source's role; "design" chosen – the row has that type (the list view shows
    it, the matrix again).
    B) The note on uncredited roles is yellow (a rule of its own, not the grey note)."""
    orig = H.discogs_release
    H.ARTISTS[3361] = (H.uid('dddddddd', 3361), 'Art Guy')

    def rel():
        d = orig()
        d['extraartists'] = [{'name': 'Art Guy', 'anv': '', 'role': 'Artwork', 'tracks': '', 'id': 3361, 'join': ''}]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    SEL = """(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => (x.querySelector('.dci-gname strong') || {}).textContent.trim() === 'Art Guy');
      const r = g && g.querySelector('.dci-em-role'); if (!r) return null;
      return [r.tagName, r.tagName === 'SELECT' ? r.value : r.textContent.trim(), r.title, r.tagName === 'SELECT' ? [...r.options].map(o => o.value) : []]; })()"""
    results = []
    try:
        with sync_playwright() as p:
            H.ENTRIES_VIEW = 'matrix'
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            a0 = pg.evaluate(SEL)
            print('A) vorher:', a0 and a0[:3], '| Typen:', a0 and len(a0[3]))
            ok_a0 = bool(a0) and a0[0] == 'SELECT' and a0[1] == '' and a0[3][0] == '' and 'Artwork' in a0[2] and 'design' in a0[3]
            if ok_a0:
                pg.evaluate("""(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => (x.querySelector('.dci-gname strong') || {}).textContent.trim() === 'Art Guy');
                  const r = g.querySelector('select.dci-em-typesel'); r.value = 'design'; r.dispatchEvent(new Event('change', { bubbles: true })); })()""")
                H.wait_still(pg, "document.body.innerHTML", 10, 200)
            a1 = pg.evaluate(SEL)
            pg.click('.dci-head [data-act=view-toggle]'); H.settle(pg, 600)
            lst = pg.evaluate("""(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => (x.querySelector('.dci-gname strong') || {}).textContent.trim() === 'Art Guy');
              if (!g) return null; const s = g.querySelector('[data-f=type]'); return s ? s.selectedOptions[0].textContent.trim() : g.textContent.replace(/\\s+/g, ' ').trim().slice(0, 300); })()""")
            print('   nachher:', a1 and a1[:2], '| Liste:', lst)
            ok_a = ok_a0 and bool(a1) and a1[1] == 'design' and bool(lst) and ('design' == lst or 'design “artwork”' in lst)
            css = pg.evaluate("""(() => { for (const sh of document.styleSheets) { let rules; try { rules = sh.cssRules; } catch (e) { continue; }
              for (const r of rules) if (r.selectorText === '.dci-note.dci-uncr') return r.style.backgroundColor; } return null; })()""")
            print('B) Hinweis:', css, '| Fehler:', errs)
            ok_b = css == 'rgb(255, 248, 219)'
            results += [ok_a, ok_b, not errs]
            b.close()
    finally:
        H.discogs_release = orig
        H.ARTISTS.pop(3361, None)
        H.ENTRIES_VIEW = 'legacy'
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_emcell3109():
    """Credits Importer 3.109.0 (collected items Z-EMCELL, Z-EMSCR, Z-EMNOTE): Cell Lu – "Piano" track 1, "Vocals" track 2, "Drums"
    track 3, "Producer", "Liner Notes" (five events: more than shared, each block its own); Sax Two – "Soprano Saxophone [Guest], Flute [Guest]".
    A) Cells of events a block does not show are ticks where MusicBrainz has the type on the event's level (until 3.108.0 striped,
       nothing to tick): piano at ① (all tracks), ③ (track 2), ⑤ (release); liner notes only at ⑤ (no liner notes on recordings).
    B) Piano ticked at ①: on all tracks too (its track 1 stays).
    C) Both ticks of the piano taken away: the line stays, grey, its ticks free; ticked at ③ again: piano on track 2.
    D) Z-EMSCR (narrow window): a bar above the head as wide as the table; moved, the table follows; ⇧ + wheel scrolls sideways.
       Z-EMNOTE: the block's head stays at the left edge of the box, not wider than it.
    E) Sax Two "on the release", then the soprano saxophone ticked on the recordings: the automatic row's tick there yellow, its
       tooltip names the soprano saxophone.
    F) The compact view: a chip of the piano dragged – the events where it is not and that can have it are targets (dashed), the
       liner notes' chip: the recordings are no target; the drag ended: none."""
    import copy
    orig = H.discogs_release
    lts0, attrs0 = copy.deepcopy(H.LTS), copy.deepcopy(H.ATTRS)
    linked0 = copy.deepcopy({k: H.LINKED.get(k) for k in ('link_type', 'link_attribute_type')})
    for i, n in ((9131, 'soprano saxophone'), (9142, 'flute')):
        H.attr(i, n, 14, 14)
    H.lt(44, H.uid('1aaa0000', 44), 'instrument', 'artist', 'release', (14, 1, 194, 596))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.ARTISTS[3371] = (H.uid('dddddddd', 3371), 'Cell Lu')
    H.ARTISTS[3372] = (H.uid('dddddddd', 3372), 'Sax Two')
    CR = [('Cell Lu', 'Piano', '1', 3371), ('Cell Lu', 'Vocals', '2', 3371), ('Cell Lu', 'Drums', '3', 3371), ('Cell Lu', 'Producer', '', 3371),
          ('Cell Lu', 'Liner Notes', '', 3371), ('Sax Two', 'Soprano Saxophone [Guest], Flute [Guest]', '', 3372)]

    def rel():
        d = orig()
        d['extraartists'] = [{'name': n, 'anv': '', 'role': r, 'tracks': t, 'id': i, 'join': ''} for n, r, t, i in CR]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    SEC = "(name) => [...document.querySelectorAll('section.dci-group')].find(x => (x.querySelector('.dci-gname strong') || {}).textContent.trim() === name)"
    GRID = """([sec, name]) => { const g = (%s)(name); const t = g && g.querySelector('table.dci-em-one'); if (!t) return null;
      const nm = (tr) => { const p = tr.querySelector('[data-f=em-primary]'); if (p && p.value) return p.value; const r = tr.querySelector('.dci-em-role');
        return !r ? '' : r.tagName === 'SELECT' ? (r.selectedOptions[0] || {}).text || '' : r.textContent; };
      return [...t.querySelectorAll('tr.dci-em-line')].map(tr => [nm(tr),
        tr.classList.contains('dci-em-skip'), [...tr.querySelectorAll('td.dci-em-c-ev')].map(td => { const c = td.querySelector('input');
          return (td.classList.contains('dci-em-c-other') ? 'o' : td.classList.contains('dci-em-c-none') ? '-' : '') + (c ? (c.checked ? 'X' : '.') + (c.disabled ? 'D' : '') : '')
            + (td.classList.contains('dci-em-c-autohl') ? '!' : ''); })]); }""" % SEC
    TICK = """([name, line, i]) => { const g = (%s)(name); const nm = (tr) => { const p = tr.querySelector('[data-f=em-primary]'); if (p && p.value) return p.value;
      const r = tr.querySelector('.dci-em-role'); return !r ? '' : r.tagName === 'SELECT' ? (r.selectedOptions[0] || {}).text || '' : r.textContent; };
      const tr = [...g.querySelectorAll('tr.dci-em-line')].find(tr => nm(tr) === line); const c = tr.querySelectorAll('td.dci-em-c-ev')[i].querySelector('input'); c.click(); return c.checked; }""" % SEC
    grid = lambda pg, n: {r[0]: r[1:] for r in pg.evaluate(GRID, ['', n]) or []}
    results = []
    try:
        with sync_playwright() as p:
            H.ENTRIES_VIEW = 'matrix'
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            g0 = grid(pg, 'Cell Lu')
            print('A)', g0)
            results.append(g0.get('piano') == [False, ['o.', 'X', 'o.', '.', 'o.']] and g0.get('liner notes') == [False, ['-', '-', '-', '-', 'X']]
                           and g0.get('producer') == [False, ['X', 'o.', 'o.', 'o.', 'o.']])
            # B)
            pg.evaluate(TICK, ['Cell Lu', 'piano', 0])
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            g1 = grid(pg, 'Cell Lu')
            print('B)', g1.get('piano'))
            results.append(g1.get('piano', [0, []])[1][:2] == ['X', 'X'])
            # C)
            pg.evaluate(TICK, ['Cell Lu', 'piano', 0])
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            pg.evaluate(TICK, ['Cell Lu', 'piano', 1])
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            g2 = grid(pg, 'Cell Lu')
            pi = g2.get('piano') or [False, []]
            free = [k for k, c in enumerate(pi[1]) if c and 'D' not in c and c.strip('o') in ('.',)]
            ix = next((k for k, c in enumerate(pi[1]) if c == 'o.'), None)
            print('C) leer:', pi, '| frei:', free)
            ok_c = pi[0] is True and 'X' not in ''.join(pi[1]) and len(free) >= 3 and ix is not None
            if ix is not None:
                pg.evaluate(TICK, ['Cell Lu', 'piano', ix])
                H.wait_still(pg, "document.body.innerHTML", 10, 200)
            g3 = grid(pg, 'Cell Lu')
            head = pg.evaluate("[...document.querySelectorAll('table.dci-em-one thead th')].map(th => th.textContent.replace(/\\s+/g, ' ').trim())")
            print('   wieder:', g3.get('piano'), head)
            p3 = g3.get('piano') or [True, []]
            evs = [h for h in head if 'Recording' in h or 'Release' in h]
            ok_c = ok_c and p3[0] is False and sum(c.count('X') for c in p3[1]) == 1
            results.append(ok_c)
            # D)
            pg.click('#dci-log [data-act=log-hide], #dci-log button:has-text("Hide")') if pg.locator('#dci-log button:has-text("Hide")').count() else None
            pg.set_viewport_size({'width': 700, 'height': 800})
            H.settle(pg, 600)
            ST = """(name) => { const g = (%s)(name); const w = g.querySelector('.dci-em-onewrap'); const top = g.querySelector('.dci-em-hbar-top'); const h = g.querySelector('.dci-em-bhead');
              const wr = w.getBoundingClientRect(), hr = h.getBoundingClientRect();
              return { sw: w.scrollWidth, cw: w.clientWidth, sl: w.scrollLeft, top: top ? [top.hidden, top.firstElementChild.style.width, top.scrollLeft] : null,
                head: [Math.round(hr.left - wr.left), Math.round(hr.width)] }; }""" % SEC
            d0 = pg.evaluate(ST, 'Cell Lu')
            pg.evaluate("(name) => { const t = (%s)(name).querySelector('.dci-em-hbar-top'); t.scrollLeft = 150; t.dispatchEvent(new Event('scroll')); }" % SEC, 'Cell Lu')
            H.settle(pg, 300)
            d1 = pg.evaluate(ST, 'Cell Lu')
            pg.evaluate("(name) => { const w = (%s)(name).querySelector('.dci-em-onewrap td.dci-em-c-ev'); w.dispatchEvent(new WheelEvent('wheel', { deltaY: 100, shiftKey: true, bubbles: true, cancelable: true })); }" % SEC, 'Cell Lu')
            H.settle(pg, 300)
            d2 = pg.evaluate(ST, 'Cell Lu')
            # (review) a tick draws the entry anew: the box stays where it was scrolled to, the bar shown
            pg.evaluate(TICK, ['Cell Lu', 'drums (drum set)', 4])
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            d3 = pg.evaluate(ST, 'Cell Lu')
            print('D)', d0, d1, d2, d3)
            results.append(d0['sw'] > d0['cw'] and d0['top'] and d0['top'][0] is False and d0['top'][1] == f"{d0['sw']}px"
                           and d1['sl'] == 150 and d2['sl'] == 250 and abs(d1['head'][0]) <= 2 and d1['head'][1] <= d1['cw']
                           and d3['sl'] == 250 and d3['top'] and d3['top'][0] is False and d3['top'][2] == 250)
            pg.set_viewport_size({'width': 1280, 'height': 900})
            H.settle(pg, 400)
            # E)
            pg.click(f"{sec_sel(pg, 'Sax Two')} [data-act=insts-set][data-insts=release]")
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            s0 = grid(pg, 'Sax Two')
            print('E) vorher:', s0)
            rec = next((k for k, c in enumerate(s0.get('soprano saxophone', [0, []])[1]) if c in ('.', 'o.')), None)
            if rec is not None:
                pg.evaluate(TICK, ['Sax Two', 'soprano saxophone', rec])
                H.wait_still(pg, "document.body.innerHTML", 10, 200)
            s1 = grid(pg, 'Sax Two')
            tip = pg.evaluate("(name) => ((%s)(name).querySelector('td.dci-em-c-autohl') || {}).title || ''" % SEC, 'Sax Two')
            print('   nachher:', s1, '|', tip)
            auto = [v for k, v in s1.items() if k not in ('soprano saxophone', 'flute')]
            results.append(rec is not None and any('X!' in v[1] for v in auto) and 'soprano saxophone' in tip
                           and not any('!' in c for k, v in s0.items() for c in v[1]))
            # F)
            pg.click('.dci-head [data-act=view-toggle]')
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            DRAG = """([name, line]) => { const g = (%s)(name); const chip = [...g.querySelectorAll('.dci-em-chip[data-drag=em-chip]')].find(c => c.querySelector('.dci-em-chipname').textContent.trim().startsWith(line));
              if (!chip) return null; chip.dispatchEvent(new DragEvent('dragstart', { bubbles: true, dataTransfer: new DataTransfer() }));
              const out = [...g.querySelectorAll('.dci-em-cl[data-emev]')].map(x => (x.classList.contains('dci-em-cltarget') ? 'T' : x.classList.contains('dci-em-clnot') ? 'N' : '-'));
              chip.dispatchEvent(new DragEvent('dragend', { bubbles: true })); return out; }""" % SEC
            f1 = pg.evaluate(DRAG, ['Cell Lu', 'piano'])
            f2 = pg.evaluate(DRAG, ['Cell Lu', 'liner notes'])
            left = pg.evaluate("document.querySelectorAll('.dci-em-cltarget, .dci-em-clnot').length")
            print('F)', f1, f2, left)
            results.append(bool(f1) and f1.count('T') >= 3 and f1.count('-') >= 1 and bool(f2) and f2.count('N') >= 3 and f2.count('T') == 0 and left == 0)
            print('Fehler:', errs)
            results.append(not errs)
            b.close()
    finally:
        H.discogs_release = orig
        H.LTS.clear()
        H.LTS.update(lts0)
        H.ATTRS.clear()
        H.ATTRS.update(attrs0)
        H.LINKED.update(linked0)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_instl3109():
    """Credits Importer 3.109.0 (collected item Z-INSTL): Discogs names Jane Voice with "Voice, Soprano Saxophone, Flute" without tracks.
    "Instruments: on the release" – her three rows on the release; the question of "Voice" (Q011) answered "other vocals “voice”": the row
    stays on the release (MusicBrainz has vocal on the release; until 3.108.0 the answer's level, the recordings, came back); "vocals" the
    same. A row on the recordings answered: stays there. (review) Only a level put there: "Directed By" (Q003, its rule's level the recordings)
    answered "creative direction" goes to the release group, as before (MusicBrainz has it on the recordings too)."""
    import copy
    orig = H.discogs_release
    lts0, attrs0 = copy.deepcopy(H.LTS), copy.deepcopy(H.ATTRS)
    linked0 = copy.deepcopy({k: H.LINKED.get(k) for k in ('link_type', 'link_attribute_type')})
    for i, n in ((9131, 'soprano saxophone'), (9142, 'flute')):
        H.attr(i, n, 14, 14)
    H.attr(9125, 'other vocals', 3, 3)
    H.lt(9511, H.uid('1a1a1a1a', 9511), 'creative direction', 'artist', 'recording', (1,))
    H.lt(9512, H.uid('1a1a1a1a', 9512), 'creative direction', 'artist', 'release_group', (1,))
    H.lt(44, H.uid('1aaa0000', 44), 'instrument', 'artist', 'release', (14, 1, 194, 596))
    H.lt(9057, H.uid('ffffffff', 9057), 'vocal', 'artist', 'release', (3, 1, 194, 596))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    CR = [('Jane Voice', 'Voice, Soprano Saxophone, Flute', 3381), ('Joe Voice', 'Voice', 3382), ('Poe Voice', 'Directed By', 3383)]
    for n, _r, i in CR:
        H.ARTISTS[i] = (H.uid('dddddddd', i), n)

    def rel():
        d = orig()
        d['extraartists'] = [{'name': n, 'anv': '', 'role': r, 'tracks': '', 'id': i, 'join': ''} for n, r, i in CR]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    VOICE = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      const tr = g && [...g.querySelectorAll('tr.dci-row')].find(t => (t.querySelector('.dci-drole') || { dataset: {} }).dataset.raw.trim() === 'Voice'); if (!tr) return null;
      const lv = tr.querySelector('[data-act=level][aria-pressed=true]'); const pr = tr.querySelector('[data-f=primary]');
      return [lv ? lv.dataset.level : '', pr ? pr.value : '', [...tr.querySelectorAll('.dci-type-ask [data-act=type-pick]')].map(b => b.textContent.trim())]; }"""
    PICK = """([name, label]) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      const tr = [...g.querySelectorAll('tr.dci-row')].find(t => (t.querySelector('.dci-drole') || { dataset: {} }).dataset.raw.trim() === 'Voice');
      const b = [...tr.querySelectorAll('.dci-type-ask [data-act=type-pick]')].find(x => x.textContent.trim() === label); if (b) b.click(); return !!b; }"""
    results = []
    try:
        with sync_playwright() as p:
            H.ENTRIES_VIEW = 'legacy'
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            pg.click(f"{sec_sel(pg, 'Jane Voice')} [data-act=insts-set][data-insts=release]")
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            v0 = pg.evaluate(VOICE, 'Jane Voice')
            ok1 = pg.evaluate(PICK, ['Jane Voice', 'other vocals “voice”'])
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            v1 = pg.evaluate(VOICE, 'Jane Voice')
            ok2 = pg.evaluate(PICK, ['Jane Voice', 'vocals'])
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            v2 = pg.evaluate(VOICE, 'Jane Voice')
            pg.evaluate(PICK, ['Joe Voice', 'other vocals “voice”'])
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            j1 = pg.evaluate(VOICE, 'Joe Voice')
            POE = """() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Poe Voice');
              const tr = g && g.querySelector('tr.dci-row'); if (!tr) return null; const lv = () => (tr.isConnected ? tr : g.querySelector('tr.dci-row')).querySelector('[data-act=level][aria-pressed=true]');
              const before = (lv() || { dataset: {} }).dataset.level; const b = [...tr.querySelectorAll('.dci-type-ask [data-act=type-pick]')].find(x => x.textContent.trim() === 'creative direction');
              if (b) b.click(); return [before, !!b]; }"""
            po0 = pg.evaluate(POE)
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            po1 = pg.evaluate("""() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Poe Voice');
              const tr = g && g.querySelector('tr.dci-row'); const lv = tr && tr.querySelector('[data-act=level][aria-pressed=true]'); return lv ? lv.dataset.level : ''; }""")
            print('Jane:', v0, ok1, v1, ok2, v2, '| Joe:', j1, '| Poe:', po0, po1)
            results.append(bool(v0) and v0[0] == 'release' and ok1 and v1[:2] == ['release', 'other vocals'] and ok2 and v2[0] == 'release'
                           and bool(j1) and j1[:2] == ['recording', 'other vocals'] and bool(po0) and po0 == ['recording', True] and po1 == 'release_group')
            print('Fehler:', errs)
            results.append(not errs)
            b.close()
    finally:
        H.discogs_release = orig
        H.LTS.clear()
        H.LTS.update(lts0)
        H.ATTRS.clear()
        H.ATTRS.update(attrs0)
        H.LINKED.update(linked0)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_yell3110():
    """Credits Importer 3.110.0 (collected item Z-YELL): what is open, counted and marked – must (orange: not staged without an answer)
    and can (yellow: staged as suggested; [Z-MAY] 3.115.0: "may" in its tooltip and label). Discogs: "Directed By" (Dir Ed; Q003, no type), "English Translation" (Tr Eng; liner notes
    taken as a suggestion), "Bass" (Bass Guy; Q001, bass until chosen), "Producer" of No Link (not on MusicBrainz), Sax Two's soprano
    saxophone and flute (Z-INSTS).
    A) The footer: "● 2 must" (Dir Ed, No Link) and "● 5 can" (Tr Eng, Bass Guy, the two dates of the notes – Z-YELLDATE 3.112.0 –
       and, from 3.295.0, Sax Two's question of the instruments; since 3.112.0 "● 2" and "● 5", the words in the tooltip –
       Z-YELLSHORT); the entries' heads say how many in words ("1 to answer", "1 to confirm"; until 3.294.0 a dot each); Dir Ed's row
       orange, Tr Eng's question yellow with ✓ / ✕.
    B) "● 2 must" clicked: to the first one (flashing).
    C) Tr Eng ✓: the answer taken (no suggestion any more), a can fewer; Dir Ed answered "creative direction": "● 1 must".
    D) Sax Two "on the release", the soprano saxophone ticked on the recordings: a can more (the automatic row); ✓ – green with ↺,
       not counted, kept for the release (with "Remember"); ↺ – open again.
    E) ⚙ Settings → Staging "One counter": "● n open" alone.
    F) The compact view: the entries stay folded, the dots at their heads, Bass Guy's compact line yellow.
    G) The matrix view, compact: Bass Guy's chip yellow.
    H) (review) Tr Eng's ✓ green with ↺ (it stays visible); the keys by the entry's MBID; the import repeated (with "Remember"): Tr Eng
       confirmed still (green), not counted."""
    import copy
    orig = H.discogs_release
    lts0, attrs0 = copy.deepcopy(H.LTS), copy.deepcopy(H.ATTRS)
    linked0 = copy.deepcopy({k: H.LINKED.get(k) for k in ('link_type', 'link_attribute_type')})
    for i, n in ((9131, 'soprano saxophone'), (9142, 'flute')):
        H.attr(i, n, 14, 14)
    H.attr(1018, 'translator', 1018)
    H.LTS[24]['attributes']['1018'] = {'min': 0, 'max': None}
    H.lt(44, H.uid('1aaa0000', 44), 'instrument', 'artist', 'release', (14, 1, 194, 596))
    H.lt(9511, H.uid('1a1a1a1a', 9511), 'creative direction', 'artist', 'recording', (1,))
    H.lt(9512, H.uid('1a1a1a1a', 9512), 'creative direction', 'artist', 'release_group', (1,))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    CR = [('Dir Ed', 'Directed By', 3391), ('Tr Eng', 'English Translation', 3392), ('Bass Guy', 'Bass', 3393), ('Sax Two', 'Soprano Saxophone, Flute', 3394)]
    for n, _r, i in CR:
        H.ARTISTS[i] = (H.uid('dddddddd', i), n)

    def rel():
        d = orig()
        d['extraartists'] = [{'name': n, 'anv': '', 'role': r, 'tracks': '', 'id': i, 'join': ''} for n, r, i in CR] \
            + [{'name': 'No Link', 'anv': '', 'role': 'Producer', 'tracks': '', 'id': 3395, 'join': ''}]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    FOOT = "[...document.querySelectorAll('[data-el=yell] .dci-yell-c')].map(c => [c.className.replace('dci-yell-c ', ''), c.querySelector('.dci-yell-n').textContent.trim()])"
    DOTS = """[...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(),
      [...g.querySelectorAll('.dci-yell-dot')].map(d => d.className.replace('dci-yell-dot ', '') + ':' + d.textContent.trim())]).filter(x => x[1].length)"""
    SEC = "(name) => [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name)"
    MARK = """(name) => { const g = (%s)(name); return g ? [...g.querySelectorAll('.dci-yell-must, .dci-yell-can, .dci-yell-ok')].map(x => x.tagName.toLowerCase() + '.' + [...x.classList].filter(c => c.startsWith('dci-yell') || c.startsWith('dci-type-ask') || c.startsWith('dci-em-chip') || c === 'dci-row' || c === 'dci-em-line').join('.')
      + (x.querySelector(':scope > .dci-yell-ctl, .dci-yell-ctl') ? '+ctl' : '')) : null; }""" % SEC
    results = []
    try:
        with sync_playwright() as p:
            H.ENTRIES_VIEW = 'legacy'
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            f0, d0 = pg.evaluate(FOOT), pg.evaluate(DOTS)
            m0 = {n: pg.evaluate(MARK, n) for n in ('Dir Ed', 'Tr Eng', 'Bass Guy', 'No Link')}
            # ([Z-MAY] 3.115.0) the yellow ones are "may" (were "can")
            t0 = pg.evaluate("(() => { const c = document.querySelector('[data-el=yell] .dci-yell-c-can'); return [c.title.split(':')[0], c.querySelector('.dci-yell-n').getAttribute('aria-label')]; })()")
            print('A)', f0, d0, m0, t0)
            results.append(f0 == [['dci-yell-c-must', '● 2'], ['dci-yell-c-can', '● 5']] and t0 == ['Suggestions, staged as suggested unless changed. Click', '5 suggestions you may confirm – go to the next']
                           and dict(d0).get('Dir Ed') == ['dci-yell-dot-must dci-yell-count:1 to answer'] and dict(d0).get('Tr Eng') == ['dci-yell-dot-can dci-yell-count:1 to confirm']
                           and dict(d0).get('Bass Guy') == ['dci-yell-dot-can dci-yell-count:1 to confirm'] and dict(d0).get('No Link') == ['dci-yell-dot-must dci-yell-count:1 to answer']
                           and any('dci-yell-must' in x for x in m0['Dir Ed']) and any('dci-type-ask' in x and 'dci-yell-can' in x and x.endswith('+ctl') for x in m0['Tr Eng']))
            # B)
            pg.click('[data-el=yell] .dci-yell-c-must .dci-yell-n')
            H.settle(pg, 300)
            fl = pg.evaluate("[...document.querySelectorAll('.dci-flash')].map(x => (x.closest('section.dci-group') || { querySelector: () => null }).querySelector('.dci-gname strong')?.textContent.trim())")
            print('B)', fl)
            results.append(len(fl) >= 1 and fl[0] in ('Dir Ed', 'No Link'))
            # C)
            pg.evaluate("(name) => (%s)(name).querySelector('.dci-yell-ctl [data-act=yell-ok]').click()" % SEC, 'Tr Eng')
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            f1 = pg.evaluate(FOOT)
            pre = pg.evaluate("(name) => !!(%s)(name).querySelector('.dci-type-preset')" % SEC, 'Tr Eng')
            pg.evaluate("(name) => [...(%s)(name).querySelectorAll('[data-act=type-pick]')].find(b => b.textContent.trim() === 'creative direction').click()" % SEC, 'Dir Ed')
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            f2 = pg.evaluate(FOOT)
            print('C)', f1, pre, f2)
            green = pg.evaluate("(name) => { const q = (%s)(name).querySelector('.dci-type-ask'); return !!q && q.classList.contains('dci-yell-ok') && !!q.querySelector('[data-act=yell-undo]'); }" % SEC, 'Tr Eng')
            print('   grün:', green)
            results.append(f1 == [['dci-yell-c-must', '● 2'], ['dci-yell-c-can', '● 4']] and not pre and green
                           and f2 == [['dci-yell-c-must', '● 1'], ['dci-yell-c-can', '● 4']])
            # D)
            pg.click(f"{sec_sel(pg, 'Sax Two')} [data-act=insts-set][data-insts=release]")
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            # the soprano saxophone also on the recordings: its row's level clicked (a row of its own on all tracks)
            sop = pg.evaluate("""(name) => { const g = (%s)(name); const tr = [...g.querySelectorAll('tr.dci-row')].find(t => (t.querySelector('[data-f=primary]') || {}).value === 'soprano saxophone');
              return tr ? tr.dataset.row : null; }""" % SEC, 'Sax Two')
            if sop:
                pg.click(f'tr.dci-row[data-row="{sop}"] [data-act=level][data-level=recording]')
                H.wait_still(pg, "document.body.innerHTML", 10, 200)
            f3 = pg.evaluate(FOOT)
            m3 = pg.evaluate(MARK, 'Sax Two')
            ok_btn = pg.evaluate("(name) => { const b = (%s)(name).querySelector('.dci-yell-ctl [data-act=yell-ok]'); if (b) b.click(); return !!b; }" % SEC, 'Sax Two')
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            f4 = pg.evaluate(FOOT)
            m4 = pg.evaluate(MARK, 'Sax Two')
            kept = pg.evaluate(f"localStorage.getItem('dci-yell:{H.REL}')")
            undo = pg.evaluate("(name) => { const b = (%s)(name).querySelector('.dci-yell-ctl [data-act=yell-undo]'); if (b) b.click(); return !!b; }" % SEC, 'Sax Two')
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            f5 = pg.evaluate(FOOT)
            print('D)', sop, f3, m3, ok_btn, f4, m4, kept, undo, f5)
            results.append(f3 == [['dci-yell-c-must', '● 1'], ['dci-yell-c-can', '● 4']] and ok_btn
                           and f4 == [['dci-yell-c-must', '● 1'], ['dci-yell-c-can', '● 3']] and any('dci-yell-ok' in x for x in m4)
                           and bool(kept) and 'auto:dddddddd-' in kept and 'p:dddddddd-' in kept and undo and f5 == f3)
            # E)
            H.open_settings(pg, 'staging')
            pg.check('[data-f=yell-one]')
            H.settle(pg, 300)
            f6 = pg.evaluate(FOOT)
            pg.uncheck('[data-f=yell-one]')
            H.settle(pg, 300)
            pg.locator('.dci-head [data-act=settings-open]').evaluate('b => b.click()')
            H.settle(pg, 200)
            print('E)', f6)
            results.append(f6 == [['dci-yell-c-all', '● 5']])
            # F)
            pg.locator('.dci-head [data-act=view-toggle]').evaluate('b => b.click()')
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            d7 = pg.evaluate(DOTS)
            chip = pg.evaluate("(name) => { const g = (%s)(name); const c = g && g.querySelector('.dci-em-chip, tr.dci-row'); return c ? c.className : null; }" % SEC, 'Bass Guy')
            print('F)', d7, chip)
            results.append(dict(d7).get('Bass Guy') == ['dci-yell-dot-can dci-yell-count:1 to confirm'] and bool(chip) and 'dci-yell-can' in chip)
            # G)
            H.open_settings(pg, 'appearance')
            mx = pg.evaluate("(() => { const b = document.querySelector('[data-el=settings] [data-act=entries-view][data-view=matrix]'); if (b) b.click(); return !!b; })()")
            pg.locator('.dci-head [data-act=settings-open]').evaluate('b => b.click()')
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            chip2 = pg.evaluate("(name) => { const g = (%s)(name); const c = g && g.querySelector('.dci-em-chip'); return c ? c.className : null; }" % SEC, 'Bass Guy')
            print('G)', mx, chip2)
            results.append(mx and bool(chip2) and 'dci-yell-can' in chip2)
            # H)
            pg.click('[data-el=source] [data-act=repeat-open]')
            H.settle(pg, 200)
            pg.click('[data-el=repeat] [data-act=repeat-do]')
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            f8 = pg.evaluate(FOOT)
            tr8 = pg.evaluate("(name) => { const g = (%s)(name); const q = g && g.querySelector('.dci-yell-ok'); return q ? q.className : null; }" % SEC, 'Tr Eng')
            print('H)', f8, tr8)
            results.append(bool(tr8) and 'dci-yell-ok' in tr8 and f8 and f8[1][1] == '● 3')
            print('Fehler:', errs)
            results.append(not errs)
            b.close()
    finally:
        H.discogs_release = orig
        H.LTS.clear()
        H.LTS.update(lts0)
        H.ATTRS.clear()
        H.ATTRS.update(attrs0)
        H.LINKED.update(linked0)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_sort3112():
    """Credits Importer 3.112.0 (collected items Z-SORT, Z-SCOPE): the order of the entries and the works' filter in the line "Level
    for all rows" (the test release: Bass Man, Guitar Guy, Keys Guy, Drum Guy – instruments –, Photo Guy, Ann Rep, Bob Producer …).
    A) "Order:" as in the source by default; "by kind": headings, "Instruments" first with the four players in the source's order,
       no entry twice (until 3.111.0 no choice).
    B) "by name": the entries by name, no heading.
    C) "by level": Bob Producer on Skip – under "Skipped" at the end; the choice kept (dci-sort).
    D) ⚙ Settings → Appearance "Offer the order …" off: no choice, the source's order.
    E) "Works: with | only | without" (no "only works", no line "Stage:"); "only" chosen, the import repeated: "with" again; (review)
       "Skip" for all, "only" (the works back), "with": all on Skip again."""
    NAMES = """[...document.querySelectorAll('[data-el=groups] section.dci-group')].map(g => g.querySelector('.dci-gname strong').textContent.trim())"""
    HEADS = """[...document.querySelectorAll('[data-el=groups] .dci-sorthead')].map(h => h.textContent.trim())"""
    FIRST = """(() => { const out = []; let h = null; for (const el of document.querySelectorAll('[data-el=groups] .dci-sorthead, [data-el=groups] section.dci-group')) {
      if (el.matches('.dci-sorthead')) h = el.textContent.trim(); else out.push([h, el.querySelector('.dci-gname strong').textContent.trim()]); } return out; })()"""
    results = []
    with sync_playwright() as p:
        H.ENTRIES_VIEW = 'legacy'
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 300)
        src = pg.evaluate(NAMES)
        opts = pg.evaluate("[...document.querySelectorAll('[data-el=toolbar] [data-f=sort-mode] option')].map(o => o.value)")
        sel0 = pg.evaluate("(document.querySelector('[data-f=sort-mode]') || {}).value")
        pg.select_option('[data-f=sort-mode]', 'kind')
        H.wait_still(pg, "document.body.innerHTML", 10, 200)
        k = pg.evaluate(FIRST)
        heads = pg.evaluate(HEADS)
        print('A) Quelle:', src, '| Optionen:', opts, sel0, '\n   nach Art:', k, heads)
        inst = [n for h, n in k if h == 'Instruments']
        results.append(opts == ['source', 'kind', 'alpha', 'etype', 'level'] and sel0 == 'source' and heads[:1] == ['Instruments']
                       and inst == [n for n in src if n in inst] and len(inst) >= 3 and sorted(n for _h, n in k) == sorted(src) and len(heads) == len(set(heads)))
        pg.select_option('[data-f=sort-mode]', 'alpha')
        H.wait_still(pg, "document.body.innerHTML", 10, 200)
        al = pg.evaluate(NAMES)
        print('B)', al, pg.evaluate(HEADS))
        results.append(al == sorted(src, key=str.lower) and pg.evaluate(HEADS) == [])
        pg.click("section.dci-group:has(.dci-gname strong:text-is('Bob Producer')) tr.dci-row [data-act=level][data-level=skip]")
        pg.select_option('[data-f=sort-mode]', 'level')
        H.wait_still(pg, "document.body.innerHTML", 10, 200)
        lv = pg.evaluate(FIRST)
        kept = pg.evaluate("localStorage.getItem('dci-sort')")
        print('C)', lv, kept)
        results.append(lv[-1] == ['Skipped', 'Bob Producer'] and lv[0][0] == 'Recordings' and kept == '"level"')
        H.open_settings(pg, 'appearance')
        pg.uncheck('[data-f=sort-on]')
        H.settle(pg, 300)
        pg.locator('.dci-head [data-act=settings-open]').evaluate('b => b.click()')
        H.settle(pg, 300)
        off = [pg.evaluate("!!document.querySelector('[data-f=sort-mode]')"), pg.evaluate(NAMES), pg.evaluate(HEADS)]
        print('D)', off)
        results.append(off[0] is False and off[1] == src and off[2] == [])
        sc = pg.evaluate("[!!document.querySelector('[data-act=bulk-level][data-level=only-works]'), [...document.querySelectorAll('[data-act=scope]')].map(b => b.textContent.trim()), (document.querySelector('.dci-scope-label') || (document.querySelector('.dci-scope') || {}).previousElementSibling || {}).textContent]")
        pg.click('[data-act=scope][data-scope=work]')
        H.settle(pg, 400)
        on = pg.evaluate("(document.querySelector('[data-act=scope][aria-pressed=true]') || {}).dataset?.scope")
        pg.click('[data-el=source] [data-act=repeat-open]')
        H.settle(pg, 200)
        pg.click('[data-el=repeat] [data-act=repeat-do]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 300)
        after = pg.evaluate("(document.querySelector('[data-act=scope][aria-pressed=true]') || {}).dataset?.scope")
        print('E)', sc, on, after)
        # (review) "Skip" for all, "only", "with": the works on Skip again (the filter changes no row for good)
        pg.click('[data-act=bulk-level][data-level=skip]')
        H.settle(pg, 300)
        pg.click('[data-act=scope][data-scope=work]')
        H.settle(pg, 300)
        mid = pg.evaluate("[...document.querySelectorAll('.dci-matrix th[data-colhead]')].length")
        pg.click('[data-act=scope][data-scope=all]')
        H.settle(pg, 300)
        back = pg.evaluate("MB.relationshipEditor ? [...document.querySelectorAll('tr.dci-row [data-act=level][aria-pressed=true]')].map(b => b.dataset.level).filter(l => l !== 'skip').length : -1")
        print('   Skip, nur, mit – Matrix-Spalten bei „nur“:', mid, '| danach nicht Skip:', back)
        results.append(mid > 0 and back == 0)
        results.append(sc[0] is False and sc[1] == ['with', 'only', 'without'] and sc[2] in ('Works:', 'Works') and on == 'work' and after == 'all')
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


# ((3.160.0, review run 3) case_instlca3113 – the ⑃ of its own beside "Instruments:" (3.113.0) – is gone: from 3.156.0 the common level is
# part of "⑃ on the release + group" (case v3156), the button of its own can no longer be reached in the legacy view and only without
# rule S169 in the matrix. The case was not run when that changed (the file was cut off by the time limit) and failed unseen.)


def case_outwhy3130():
    """Credits Importer 3.130.0 (collected item Z-OUTWHY; rule S216): why a row is out – only for those MusicBrainz has. MusicBrainz: Same Man
    double bass on all four recordings with 2001-03-02, Even Man trombone with 2001-03, Plain Man piano without a date (none of them dated by
    the source); the notes "Recorded March 1–3, 2001", the date matrix applied.
    A) Same Man's row: "already on MusicBrainz – set to Skip (MusicBrainz has the date more precisely: 2001-03-02 (here 2001-03))"; Even Man's:
       "(MusicBrainz has it with this date: 2001-03)". B) Before the matrix is applied, Plain Man (no date anywhere): the status alone (review).
    C) The compact view of the entries: the chip of "Taken out:" with the same reason. D) Rule S216 off: no reason."""
    import copy
    orig = H.discogs_release
    attrs0, extra0 = copy.deepcopy(H.ATTRS), copy.deepcopy(H.MB_EXTRA)
    linked0 = copy.deepcopy({k: H.LINKED.get(k) for k in ('link_type', 'link_attribute_type')})
    H.attr(9160, 'trombone', 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    PEOPLE = [('Same Man', 3361, 'Double Bass', ['double bass'], '2001-03-02'), ('Even Man', 3362, 'Trombone', ['trombone'], '2001-03'),
              ('Plain Man', 3363, 'Piano', ['piano'], '')]
    for n, i, *_ in PEOPLE:
        H.ARTISTS[i] = (H.uid('dddddddd', i), n)
    for rec in H.REC:
        H.MB_EXTRA[rec] = H.MB_EXTRA.get(rec, []) + [{'target-type': 'artist', 'type': 'instrument', 'type-id': H.LTS[148]['gid'], 'attributes': at, 'attribute-values': {},
                                                     'artist': {'id': H.ARTISTS[i][0], 'name': n}, 'begin': d, 'end': d} for n, i, _r, at, d in PEOPLE]

    def rel():
        d = orig()
        d['extraartists'] = [{'name': n, 'anv': '', 'role': r, 'tracks': '', 'id': i, 'join': ''} for n, i, r, *_ in PEOPLE]
        d['companies'] = []
        d['notes'] = 'Recorded March 1–3, 2001.'
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    STATUS = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      return g ? [...g.querySelectorAll('tr.dci-row .dci-status')].map(x => x.textContent.replace(/\\s+/g, ' ').trim()) : null; }"""
    OUT = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      const l = g && g.querySelector('.dci-em-cl.dci-em-skip'); return l ? l.textContent.replace(/\\s+/g, ' ').trim() : null; }"""
    results = []

    def run(view='full', off=None):
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            roff, ev0 = H.RULES_OFF, H.ENTRIES_VIEW
            H.RULES_OFF = [*(roff or []), *(off or [])]
            # (the compact view: the entries as a matrix, "Taken out:" a line of chips)
            if view == 'compact':
                H.ENTRIES_VIEW = 'matrix'
            try:
                pg, errs = H.open_mb_edit(ctx, companion=False, view=view)
            finally:
                H.RULES_OFF, H.ENTRIES_VIEW = roff, ev0
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 1500)
            before = {n: (pg.evaluate(f"({STATUS})({_json(n)})") if view == 'full' else pg.evaluate(f"({OUT})({_json(n)})")) for n, *_ in PEOPLE}
            pg.click('[data-act=dm-apply]')
            H.settle(pg, 1200)
            after = {n: (pg.evaluate(f"({STATUS})({_json(n)})") if view == 'full' else pg.evaluate(f"({OUT})({_json(n)})")) for n, *_ in PEOPLE}
            b.close()
            return before, after, errs
    import json as _jj
    _json = _jj.dumps
    try:
        before, after, errs = run()
        print('A)', after, '\nB) vorher:', before)
        ex = 'already on MusicBrainz – set to Skip'
        results.append(after['Same Man'] == [f'{ex} (MusicBrainz has the date more precisely: 2001-03-02 (here 2001-03))'] and after['Even Man'] == [f'{ex} (MusicBrainz has it with this date: 2001-03)'] and not errs)
        results.append(before['Plain Man'] == [ex])
        _, after2, _ = run('compact')
        print('C)', after2)
        results.append(bool(after2['Same Man']) and 'MusicBrainz has the date more precisely: 2001-03-02' in after2['Same Man'])
        _, after3, _ = run(off=['S216'])
        print('D)', after3)
        results.append(after3['Same Man'] == [ex])
    finally:
        H.discogs_release = orig
        H.ATTRS.clear()
        H.ATTRS.update(attrs0)
        H.MB_EXTRA.clear()
        H.MB_EXTRA.update(extra0)
        for k, v in linked0.items():
            H.LINKED[k] = v
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_dglineup3130():
    """Credits Importer 3.130.0 (collected item Z-DGLINEUP; rule S217): Discogs's lineup (Bass Man bass, Guitar Guy guitar, Drum Guy drums on
    the whole release) and track credits of the same people: track 2 Bass Man "Bass" as "B.Man" and Guitar Guy "Acoustic Guitar", track 3
    Guitar Guy "Guitar" and Drum Guy "Drums" as "D.Guy".
    A) Above the entries "Discogs: lineup and track credits" (a question that must be answered): Bass Man "all tracks except 3", Drum Guy
       "all tracks except 2", Guitar Guy "“guitar” in the lineup, “acoustic guitar” on tracks 2"; the proposal set: Bass Man one row on
       1, 2, 4, Drum Guy one on 1, 3, 4, Guitar Guy one acoustic guitar on all four – no row credited "B.Man"; its rows wait for the answer.
    B) "Per track": Bass Man bass on 1, 4 and a row of track 2 without the credit "B.Man"; Guitar Guy guitar on 1, 3, 4 (track 3's credit
       the same as the lineup's), acoustic guitar on 2. C) "The lineup's": each on all four tracks, one row each. D) "More precise everywhere" again: as A, the question answered
       (✓, nothing waits). E) Rule S217 off: no question, two rows of Bass Man (as before).
    (3.220.0, S468) A) the question "Who plays on which tracks? (Discogs: lineup and track credits)", its buttons "Keep as proposed (recommended)" (3.271.0, S710;
    until then "Combine both (recommended)"),
    "Only what the tracks say", "Only the lineup", each with its line below it. F) S468 off: "More precise everywhere", "Per track", "The lineup's"."""
    orig = H.discogs_release
    ex = lambda name, role, i, anv='': {'name': name, 'anv': anv, 'role': role, 'tracks': '', 'id': i, 'join': ''}

    def rel():
        d = orig()
        d['extraartists'] = [ex('Bass Man', 'Bass', 3001), ex('Guitar Guy', 'Guitar', 3002), ex('Drum Guy', 'Drums', 3004)]
        d['companies'] = []
        d['notes'] = ''
        for k, t in enumerate(d['tracklist']):
            t['extraartists'] = ([ex('Bass Man', 'Bass', 3001, 'B.Man'), ex('Guitar Guy', 'Acoustic Guitar', 3002)] if k == 1
                                 else [ex('Guitar Guy', 'Guitar', 3002), ex('Drum Guy', 'Drums', 3004, 'D.Guy')] if k == 2 else [])
        return d
    H.discogs_release = rel
    ROWS = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      if (!g) return null; return [...g.querySelectorAll('tr.dci-row')].map(tr => { const lv = tr.querySelector('[data-act=level][aria-pressed=true]');
        const tracks = [...document.querySelectorAll(`tr[data-tracksrow="${tr.dataset.row}"] input[data-f=track]:checked`)].map(c => Number(c.dataset.i) + 1);
        return [(tr.querySelector('[data-f=primary]') || {}).value || '', tracks, (tr.querySelector('[data-f=credit]') || { value: '' }).value, lv ? lv.dataset.level : '']; }); }"""
    BOX = """(() => { const b = document.querySelector('[data-el=dglineup]'); return b ? { lines: [...b.querySelectorAll('.dci-dgl-list li')].map(l => l.textContent.replace(/\\s+/g, ' ').trim()),
      title: (b.querySelector('p strong') || {}).textContent || '', opts: [...b.querySelectorAll('[data-act=dgl-pick]')].map(x => (x.closest('li') || x).textContent.replace(/\\s+/g, ' ').trim()),
      pressed: [...b.querySelectorAll('[data-act=dgl-pick]')].filter(x => x.getAttribute('aria-pressed') === 'true').map(x => x.dataset.choice), done: b.classList.contains('dci-dgl-done') } : null; })()"""
    NAMES = ['Bass Man', 'Guitar Guy', 'Drum Guy']
    results = []
    import json as _jj

    def rows(pg):
        return {n: pg.evaluate(f"({ROWS})({_jj.dumps(n)})") for n in NAMES}

    def run(off=None, steps=()):
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            roff = H.RULES_OFF
            H.RULES_OFF = [*(roff or []), *(off or [])]
            try:
                pg, errs = H.open_mb_edit(ctx, companion=False)
            finally:
                H.RULES_OFF = roff
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 1500)
            pg.evaluate("document.querySelectorAll('tr.dci-row [data-act=row-open], tr.dci-row .dci-row-open').forEach(b => b.click())")
            H.settle(pg, 300)
            out = [(pg.evaluate(BOX), rows(pg), pg.evaluate("[...document.querySelectorAll('tr.dci-row .dci-status')].map(x => x.textContent).join(' | ')"))]
            for c in steps:
                pg.click(f'[data-el=dglineup] [data-act=dgl-pick][data-choice={c}]')
                H.settle(pg, 600)
                out.append((pg.evaluate(BOX), rows(pg), pg.evaluate("[...document.querySelectorAll('tr.dci-row .dci-status')].map(x => x.textContent).join(' | ')")))
            b.close()
            return out, errs
    try:
        out, errs = run(steps=('track', 'lineup', 'precise'))
        (box, r, st), (box2, r2, _), (box3, r3, _), (box4, r4, st4) = out
        print('A)', box, '\n  ', r, '\n   Status:', st[:300])
        results.append(box and box['lines'] == ['Bass Man: all tracks except 3', 'Guitar Guy: “guitar” in the lineup, “acoustic guitar” on tracks 2', 'Drum Guy: all tracks except 2']
                       and not box['done'] and r['Bass Man'] == [['bass', [1, 2, 4], '', 'recording']] and r['Drum Guy'] == [['drums (drum set)', [1, 3, 4], '', 'recording']]
                       and r['Guitar Guy'] == [['acoustic guitar', [1, 2, 3, 4], '', 'recording']] and 'Discogs' in st and not errs
                       and box['title'] == 'Who plays on which tracks? (Discogs: lineup and track credits)'
                       and box['opts'] == ['Keep as proposed (recommended) the list above: everyone on the tracks shown, the other credits of the tracks stay',
                                           'Only what the tracks say tracks with credits as their credits say, the lineup elsewhere',
                                           'Only the lineup everyone on all tracks, the track credits left out'])
        print('B)', r2)
        results.append(sorted(r2['Bass Man']) == [['bass', [1, 4], '', 'recording'], ['bass', [2], '', 'recording']]
                       and sorted(r2['Guitar Guy']) == [['acoustic guitar', [2], '', 'recording'], ['guitar', [1, 3, 4], '', 'recording']]
                       and box2['pressed'] == ['track'])
        print('C)', r3)
        results.append(r3['Bass Man'] == [['bass', [1, 2, 3, 4], '', 'recording']] and r3['Guitar Guy'] == [['guitar', [1, 2, 3, 4], '', 'recording']] and box3['pressed'] == ['lineup'])
        print('D)', box4, r4, st4[:200])
        results.append(r4 == r and box4['done'] and box4['pressed'] == ['precise'] and 'Discogs' not in st4)
        out5, _ = run(off=['S217'])
        print('E)', out5[0][0], out5[0][1]['Bass Man'])
        results.append(out5[0][0] is None and len(out5[0][1]['Bass Man']) == 2)
        out6, _ = run(off=['S468'])
        print('F)', out6[0][0]['title'], out6[0][0]['opts'])
        results.append(out6[0][0]['opts'] == ['More precise everywhere', 'Per track', "The lineup's"])
    finally:
        H.discogs_release = orig
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_dgljump3283():
    """Credits Importer 3.283.0: the question "Who plays on which tracks?" (S217, S468) is one of the open questions of the footer – and
    "next" jumps to it. Until 3.282.0 it was counted but never jumped to (its buttons are a list since 3.220.0; the jump looked for the
    old row of buttons). Discogs's lineup and track credits as in dglineup3130.
    A) The question's buttons are marked as a question that must be answered.
    B) "Next" in the footer, at most eight times: the place shown is inside the question."""
    orig = H.discogs_release
    ex = lambda name, role, i, anv='': {'name': name, 'anv': anv, 'role': role, 'tracks': '', 'id': i, 'join': ''}

    def rel():
        d = orig()
        d['extraartists'] = [ex('Bass Man', 'Bass', 3001), ex('Guitar Guy', 'Guitar', 3002), ex('Drum Guy', 'Drums', 3004)]
        d['companies'] = []
        d['notes'] = ''
        for k, t in enumerate(d['tracklist']):
            t['extraartists'] = ([ex('Bass Man', 'Bass', 3001, 'B.Man'), ex('Guitar Guy', 'Acoustic Guitar', 3002)] if k == 1
                                 else [ex('Guitar Guy', 'Guitar', 3002), ex('Drum Guy', 'Drums', 3004, 'D.Guy')] if k == 2 else [])
        return d
    H.discogs_release = rel
    results = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.wait_for(pg, "!!document.querySelector('[data-el=dglineup] [data-act=dgl-pick]')", 20)
            H.wait_for(pg, "!!document.querySelector('[data-act=yell-next].dci-yell-n:not([disabled])')", 20)
            marked = H.wait_ok(pg, "!!document.querySelector('[data-el=dglineup] .dci-yell-must')", 5)
            print('A)', marked)
            results.append(marked)
            hit, seen = False, []
            for _ in range(8):
                pg.locator('[data-act=yell-next].dci-yell-n:not([disabled])').first.click()
                H.settle(pg, 300)
                at = pg.evaluate("(() => { const f = document.querySelector('.dci-flash'); return f ? (f.closest('[data-el=dglineup]') ? 'dgl' : (f.className || f.tagName)) : null; })()")
                seen.append(at)
                if at == 'dgl':
                    hit = True
                    break
            print('B)', seen, errs)
            results.append(hit and not errs)
            b.close()
    finally:
        H.discogs_release = orig
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_dglineup3130r():
    """Credits Importer 3.130.0 (review of Z-DGLINEUP, S217): lineup Sax Man "Saxophone", Gtr Man "Guitar", Drum Guy "Drums" on the whole
    release; track 2 Sax Man "Alto Saxophone" and Gtr Man "Piano", track 3 Sax Man "Tenor Saxophone" and Drum Guy "Drums" as "D.Guy".
    A) More precise: Sax Man keeps "saxophone" (the tracks give two other ones) on 1, 4, alto on 2, tenor on 3; Gtr Man's piano of track 2
       (no instrument of the lineup) a row of its own – he plays on 2 (guitar on 1, 2, 4). B) "Per track" answered, the page loaded again: the
       answer taken again (✓ Per track, nothing waits)."""
    orig = H.discogs_release
    import copy
    attrs0 = copy.deepcopy(H.ATTRS)
    linked0 = copy.deepcopy(H.LINKED.get('link_attribute_type'))
    H.attr(9108, 'tenor saxophone', 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.ARTISTS[3371] = (H.uid('dddddddd', 3371), 'Sax Man')
    H.ARTISTS[3372] = (H.uid('dddddddd', 3372), 'Gtr Man')
    ex = lambda name, role, i, anv='': {'name': name, 'anv': anv, 'role': role, 'tracks': '', 'id': i, 'join': ''}

    def rel():
        d = orig()
        d['extraartists'] = [ex('Sax Man', 'Saxophone', 3371), ex('Gtr Man', 'Guitar', 3372), ex('Drum Guy', 'Drums', 3004)]
        d['companies'] = []
        d['notes'] = ''
        for k, t in enumerate(d['tracklist']):
            t['extraartists'] = ([ex('Sax Man', 'Alto Saxophone', 3371), ex('Gtr Man', 'Piano', 3372)] if k == 1
                                 else [ex('Sax Man', 'Tenor Saxophone', 3371), ex('Drum Guy', 'Drums', 3004, 'D.Guy')] if k == 2 else [])
        return d
    H.discogs_release = rel
    ROWS = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      if (!g) return null; return [...g.querySelectorAll('tr.dci-row')].map(tr => {
        const tracks = [...document.querySelectorAll(`tr[data-tracksrow="${tr.dataset.row}"] input[data-f=track]:checked`)].map(c => Number(c.dataset.i) + 1);
        return [(tr.querySelector('[data-f=primary]') || {}).value || '', tracks]; }).sort(); }"""
    BOX = """(() => { const b = document.querySelector('[data-el=dglineup]'); return b ? { lines: [...b.querySelectorAll('.dci-dgl-list li')].map(l => l.textContent.replace(/\\s+/g, ' ').trim()),
      title: (b.querySelector('p strong') || {}).textContent || '', opts: [...b.querySelectorAll('[data-act=dgl-pick]')].map(x => (x.closest('li') || x).textContent.replace(/\\s+/g, ' ').trim()),
      pressed: [...b.querySelectorAll('[data-act=dgl-pick]')].filter(x => x.getAttribute('aria-pressed') === 'true').map(x => x.dataset.choice), done: b.classList.contains('dci-dgl-done') } : null; })()"""
    import json as _jj
    results = []

    def load(pg):
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 1500)
        pg.evaluate("document.querySelectorAll('tr.dci-row [data-act=row-open], tr.dci-row .dci-row-open').forEach(b => b.click())")
        H.settle(pg, 300)
        return pg.evaluate(BOX), {n: pg.evaluate(f"({ROWS})({_jj.dumps(n)})") for n in ('Sax Man', 'Gtr Man', 'Drum Guy')}
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            box, r = load(pg)
            print('A)', box, r)
            results.append(box and r['Sax Man'] == [['alto saxophone', [2]], ['saxophone', [1, 4]], ['tenor saxophone', [3]]]
                           and sorted(r['Gtr Man']) == [['guitar', [1, 2, 4]], ['piano', [2]]] and 'Gtr Man: all tracks except 3' in box['lines'] and not errs)
            pg.click('[data-el=dglineup] [data-act=dgl-pick][data-choice=track]')
            H.settle(pg, 600)
            r1 = {n: pg.evaluate(f"({ROWS})({_jj.dumps(n)})") for n in ('Sax Man', 'Drum Guy')}
            H.settle(pg, 500)
            pg.close()
            # (the page opened again in the same browser: its storage kept)
            pg, _ = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            box2, r2 = load(pg)
            print('B)', box2, r2, '| vorher:', r1)
            results.append(box2 and box2['done'] and box2['pressed'] == ['track'] and r2['Drum Guy'] == r1['Drum Guy'])
            b.close()
    finally:
        H.discogs_release = orig
        H.ATTRS.clear()
        H.ATTRS.update(attrs0)
        H.LINKED['link_attribute_type'] = linked0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_headas3142():
    """Credits Importer 3.142.0 (collected items Z-MBAS, Z-INSTTOP; answers of 2026-11-13 09:14, 09:19): the head of a linked entry and the
    question of a plain instrument.
    A) A linked entry says how MusicBrainz has it: "… as MB Drum Guy", the place "place as MB Abbey Road Studios" – from 3.295.0
       (line 2 of the head) "linked MB Drum Guy" and "linked place MB Abbey Road Studios", how it was found after "change".
    B) "Bass" (Q001): "bass" is the first answer (MusicBrainz has it as an instrument), then electric bass guitar, double bass …; picked: bass.
    C) Rule S240 off: the answers as before (no "bass" first).
    D) (review) The compact line of Bass Man: the five answers as buttons (no list)."""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False, view='compact')
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 800)
        d = pg.evaluate("""(() => { const q = [...document.querySelectorAll('.dci-cl-askq')].find(x => x.querySelector('[data-instr="double bass"], option[value="double bass"]'));
          return q ? [[...q.querySelectorAll('button[data-act=instr-pick]')].map(x => x.dataset.instr), !!q.querySelector('select')] : null; })()""")
        print('D)', d)
        results.append(bool(d) and d[0][:1] == ['bass'] and len(d[0]) == 5 and not d[1] and not errs)
        ctx.close()
        for off in (False, True):
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False, view='full')
            pg.on('dialog', lambda d: d.accept())
            if off:
                pg.evaluate("localStorage.setItem('dci-rules-off', JSON.stringify(['S240']))")
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 800)
            HEAD = """(n) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === n);
              const m = g && g.querySelector('.dci-gmatch'); return m ? m.textContent.replace(/\\s+/g, ' ').trim() : null; }"""
            ASK = """() => { const q = document.querySelector('.dci-bass-ask[data-question=Q001]'); return q ? [...q.querySelectorAll('[data-act=instr-pick]')].map(b => b.dataset.instr) : null; }"""
            opts = pg.evaluate(ASK)
            if not off:
                heads = [pg.evaluate(HEAD, n) for n in ('Drum Guy', 'Abbey Road Studios')]
                print('A)', heads)
                # (the badge "MB" right before the name – [3.265.0] S701: the MusicBrainz logo, a picture: no text)
                results.append(bool(heads[0]) and heads[0].startswith('linked Drum Guy') and bool(heads[1]) and heads[1].startswith('linked place Abbey Road Studios'))
                print('B)', opts)
                results.append(bool(opts) and opts[0] == 'bass' and 'double bass' in opts and opts.count('bass') == 1)
                pg.click('.dci-bass-ask[data-question=Q001] [data-act=instr-pick][data-instr="bass"]')
                H.settle(pg, 400)
                prim = pg.evaluate("""(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Bass Man');
                  const i = g && g.querySelector('[data-f=primary]'); return i ? i.value : null; })()""")
                print('B) gewählt:', prim)
                results.append(prim == 'bass')
            else:
                print('C)', opts)
                results.append(bool(opts) and opts[0] != 'bass')
            print('Fehler:', errs)
            results.append(not errs)
            ctx.close()
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_mbskind3143():
    """Credits Importer 3.143.0 (collected item Z-MBSKIND; answer of 2026-11-13 17:22): the texts of looking up, linking and changing name the
    kind of the entry (until 3.142.0 always "MB artist").
    A) Other Pub (a label) has a Discogs link two MB labels share: "several MB labels have this Discogs link", in the log
       "Other Pub: 2 MB labels share the Discogs link".
    B) "change" at Sony (a label): "change MB label"; at Drum Guy (a person): "change MB artist".
    C) An address that is no MB page at Sony: "… Paste the URL of an MB artist, label or place page, or an MBID." ((review) a company
       can be matched with an artist too)
    D) The progress of the lookup: "Looking up MB entries via their Discogs links …" (no more "artists" only).
    E) (review) No "{kind" anywhere in the dashboard (the log is drawn from what it stored, the kinds as codes)."""
    results = []
    orig = H.ws_url
    TWIN = H.uid('eeeeeeee', 44)

    def ws_url(query):
        out = orig(query)
        if out and any('discogs.com/label/1004' in u['resource'] for u in out['urls']):
            for u in out['urls']:
                if 'discogs.com/label/1004' in u['resource']:
                    u['relations'].append({'target-type': 'label', 'label': {'id': TWIN, 'name': 'Other Pub', 'disambiguation': 'the other one'}})
        return out
    H.ws_url = ws_url
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False, view='full')
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            busy = []
            pg.expose_function('__busy', lambda t: busy.append(t))
            pg.evaluate("""new MutationObserver(() => { const b = document.querySelector('[data-el=busy]'); if (b && b.textContent.trim()) window.__busy(b.textContent.trim()); })
              .observe(document.documentElement, { subtree: true, childList: true, characterData: true })""")
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 800)
            HEAD = """(n) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === n);
              const m = g && g.querySelector('.dci-gmatch'); return m ? m.textContent.replace(/\\s+/g, ' ').trim() : null; }"""
            a = pg.evaluate(HEAD, 'Other Pub')
            log = [x for x in pg.locator('#dci-log li').all_inner_texts() if 'Other Pub' in x and 'share' in x]
            print('A)', a, '|', log)
            results.append(bool(a) and 'Several labels in MusicBrainz have this Discogs link' in a and any('Other Pub: 2 MB labels share the Discogs link' in x for x in log))
            sec = lambda n: pg.locator('section.dci-group').filter(has=pg.locator('.dci-gname strong', has_text=n))
            heads = []
            for n in ('Sony', 'Drum Guy'):
                sec(n).locator('[data-act=artist-edit]').first.click()
                H.settle(pg, 300)
                heads.append(pg.evaluate(HEAD, n))
            print('B)', heads)
            results.append(bool(heads[0]) and 'change MB label' in heads[0] and bool(heads[1]) and 'change MB artist' in heads[1])
            sec('Sony').locator('[data-f=artist-input]').fill('https://example.org/not-mb')
            sec('Sony').locator('[data-act=artist-set]').click()
            H.settle(pg, 400)
            c = pg.evaluate(HEAD, 'Sony')
            print('C)', c)
            results.append(bool(c) and 'No MBID recognized. Paste the URL of an MB artist, label or place page, or an MBID.' in c)
            print('D)', sorted(set(busy))[:6])
            results.append(any(x.startswith('Looking up MB entries via their Discogs links') for x in busy) and not any('MB artists via' in x for x in busy))
            # ((review) no placeholder left anywhere – the log drawn anew from what it stored, also in German)
            raw = pg.evaluate("document.getElementById('dci-overlay').innerText")
            print('E) Platzhalter:', '{kind' in raw)
            results.append('{kind' not in raw)
            print('Fehler:', errs)
            results.append(not errs)
            b.close()
    finally:
        H.ws_url = orig
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_noidname3144():
    """Credits Importer 3.144.0 (collected item Z-NOIDNAME, rule S242; answers of 2026-11-13 17:29, 2026-11-14 11:11): a Discogs credit of a
    name only ("Other [Hospitality] – Susan Rusch", no link to an artist).
    A) MusicBrainz has Susan Rusch in this release (miscellaneous support on the release): linked to her, "found in this release
       (… on the release)", in the log "Susan Rusch: linked as in this release (…) → Susan Rusch"; the statistics count her "by name".
    B) Two artists Susan Rusch in this release: not linked – both suggested first ("not assigned yet (no link)").
    C) Rule S242 off: as before – "no Discogs ID", not looked up."""
    import copy
    results = []
    orig_rel, orig_ws = H.discogs_release, H.ws_release
    SUSAN, SUSAN2 = H.uid('dddddddd', 61), H.uid('dddddddd', 62)

    def rel():
        d = copy.deepcopy(orig_rel())
        d['extraartists'].append({'name': 'Susan Rusch', 'anv': '', 'role': 'Other [Hospitality]', 'tracks': '', 'id': 0, 'join': ''})
        return d
    for mode in ('one', 'two', 'off'):
        def ws(mode=mode):
            d = orig_ws()
            people = [(SUSAN, '')] + ([(SUSAN2, 'the other one')] if mode == 'two' else [])
            for gid, dis in people:
                d['relations'].append({'target-type': 'artist', 'type': 'miscellaneous support', 'attributes': ['task'], 'attribute-values': {'task': 'hospitality'},
                                       'artist': {'id': gid, 'name': 'Susan Rusch', 'disambiguation': dis}})
            return d
        H.discogs_release, H.ws_release = rel, ws
        try:
            with sync_playwright() as p:
                b = p.chromium.launch(args=H.LAUNCH_ARGS)
                ctx = H.new_context(b)
                pg, errs = H.open_mb_edit(ctx, companion=False, view='full')
                pg.on('dialog', lambda d: d.accept())
                if mode == 'off':
                    pg.evaluate("localStorage.setItem('dci-rules-off', JSON.stringify(['D023', 'S046', 'D026', 'S114', 'S155', 'S160', 'S242', 'S763']))")  # ([3.297.0] S763 off too: the red text of the field as before)
                pg.wait_for_selector('#dci-open', timeout=20000)
                H.open_dashboard(pg)
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
                H.settle(pg, 1200)
                head = pg.evaluate("""(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Susan Rusch');
                  const m = g && g.querySelector('.dci-gmatch'); return m ? [m.textContent.replace(/\\s+/g, ' ').trim(), [...g.querySelectorAll('[data-act=name-use]')].map(b => b.dataset.mbid)] : null; })()""")
                log = [x[9:] for x in pg.locator('#dci-log li').all_inner_texts() if 'Susan Rusch' in x]
                print(f'{mode})', head, '|', log[-3:])
                if mode == 'one':
                    results.append(bool(head) and 'found in this release (miscellaneous support' in head[0] and 'linked Susan Rusch' in head[0]
                                   and any('Susan Rusch: linked as in this release' in x and x.endswith('→ Susan Rusch') for x in log))
                elif mode == 'two':
                    results.append(bool(head) and 'Not assigned to a MusicBrainz entry yet' in head[0] and set(head[1][:2]) == {SUSAN, SUSAN2}
                                   and not any('linked as in this release' in x for x in log))
                else:
                    results.append(bool(head) and 'no Discogs ID' in head[0] and not head[1] and not any('linked as in this release' in x for x in log))
                print('Fehler:', errs)
                results.append(not errs)
                b.close()
        finally:
            H.discogs_release, H.ws_release = orig_rel, orig_ws
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_createdstat3145():
    """Credits Importer 3.145.0 (collected item Z-CREATED; answer of 2026-11-14 11:11): an entry made new with the dashboard counts in the
    statistics once MusicBrainz confirms it (its page after the form) – noted with its kind (`dci-stats-made`), once; nothing while the
    form is open."""
    results = []
    NEW = H.uid('dddddddd', 81)
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False, view='full')
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 800)
        # (Ghost Pub: a publisher MusicBrainz does not have – "Create label …")
        btn = pg.locator('#dci-overlay [data-act=company-create]').filter(has_text='Create label').first
        btn.evaluate('b => b.click()')
        H.settle(pg, 600)
        before = pg.evaluate("localStorage.getItem('dci-stats-made')")
        opened = pg.evaluate("(() => { const f = document.querySelector('#dci-overlay [data-el=sub-frame]'); return f ? f.getAttribute('src') : null; })()")
        pg.evaluate("(u) => { document.querySelector('#dci-overlay [data-el=sub-frame]').src = u; }", f'/label/{NEW}')
        H.wait_for(pg, "!!localStorage.getItem('dci-stats-made')", 15)
        H.settle(pg, 500)
        made = pg.evaluate("JSON.parse(localStorage.getItem('dci-stats-made') || '[]')")
        print('A) Formular:', opened, '| vorher:', before, '| danach:', made)
        results.append(bool(opened) and '/create' in opened and before is None and len(made) == 1 and made[0]['et'] == 'label' and made[0]['tg'] == NEW
                       and isinstance(made[0]['at'], (int, float)) and not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_v3156():
    """Credits Importer 3.156.0.
    A) (Z-EMDATEDROP) A date taken from the dates matrix (a cell of a column, not only a chip of the pool) dropped onto the head of
       Multi Man's ①: all three instruments get it – the head shows its event ("Performance 1 (month)").
    B) (Z-CREDITUL, S286) What goes to MusicBrainz underlined in purple: the matched name of an entry without "credited as"; with one, the
       "credited as" chip (the name not). S286 off: nothing underlined.
    C) (Z-STICKYOVERLAP) The box of an entry's matrix keeps its sticky head inside (isolation); the height of the bar on top of the
       dashboard is known (--dci-stick-h).
    D) (Z-QFBETA) "Fill empty recordings" under ⚙ Settings → Staging; switched on: beside "Import credits …", set apart by a line."""
    orig, rel = join_release()
    H.discogs_release = rel
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            H.ENTRIES_VIEW = 'matrix'
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 1500)
            multi = sec_sel(pg, 'Multi Man')
            cells = pg.evaluate("[...document.querySelectorAll('.dci-dm-cell[data-id]')].filter(c => /\\d{4}/.test(c.textContent)).map(c => [c.dataset.id, c.textContent.replace(/\\s+/g, ' ').trim()])")
            a0 = pg.evaluate(BLOCKS, 'Multi Man')
            ok = bool(cells) and pg.evaluate(DROP, [f'.dci-dm-cell[data-id="{cells[0][0]}"]', f'{multi} th.dci-em-ev', False])
            H.settle(pg, 600)
            a1 = pg.evaluate(BLOCKS, 'Multi Man')
            print('A) Zellen:', cells[:3], '| vorher:', a0[0]['ev'], '| nachher:', a1[0]['ev'])
            results.append(ok and a1[0]['ev'] != a0[0]['ev'] and any(cells[0][1].split(' · ')[0] in e for e in a1[0]['ev']))
            UL = """(() => { const dec = (el) => { if (!el) return 'none'; const st = getComputedStyle(el);
                return st.textDecorationLine === 'underline' && st.textDecorationThickness === '2px' ? 'underline' : 'none'; };
              return [...document.querySelectorAll('section.dci-group')].map(g => { const c = g.querySelector('.dci-gcredit:not([hidden])'); const a = g.querySelector('.dci-gmatch a.dci-mblink');
                return a ? [!!c, dec(a), c ? dec(c) : ''] : null; }).filter(Boolean); })()"""
            b1 = pg.evaluate(UL)
            col = pg.evaluate("(() => { const a = document.querySelector('section.dci-group .dci-gmatch a.dci-mblink'); return a ? getComputedStyle(a).textDecorationColor : ''; })()")
            pg.evaluate("document.querySelector('.dci-head [data-act=rules]').click()"); H.settle(pg, 400)
            pg.evaluate("(() => { const c = document.querySelector('#dci-rules [data-rf=tables] [data-rule-on=S286]'); c.click(); })()"); H.settle(pg, 500)
            b2 = pg.evaluate(UL)
            pg.evaluate("(() => { const c = document.querySelector('#dci-rules [data-rf=tables] [data-rule-on=S286]'); c.click(); })()"); H.settle(pg, 300)
            pg.evaluate("(() => { const x = document.querySelector('#dci-rules [data-rules-close]'); if (x) x.click(); })()"); H.settle(pg, 200)
            print('B) unterstrichen:', b1[:6], col, '| S286 aus:', b2[:3])
            results.append(len(b1) > 0 and all((x[1] == 'none' and x[2] == 'underline') if x[0] else x[1] == 'underline' for x in b1)
                           and col == 'rgb(115, 109, 171)' and all(x[1] == 'none' and x[2] in ('', 'none') for x in b2))  # (off: the page's own look)
            c1 = pg.evaluate("""(() => { const w = document.querySelector('.dci-em-onewrap'); const o = document.getElementById('dci-overlay');
              return [w ? getComputedStyle(w).isolation : '', o ? o.style.getPropertyValue('--dci-stick-h') : '']; })()""")
            print('C)', c1)
            results.append(c1[0] == 'isolate' and c1[1].endswith('px'))
            H.open_settings(pg, 'staging')
            pg.click('[data-set=qf-on]'); H.settle(pg, 300)
            d1 = pg.evaluate("""(() => { const q = document.getElementById('dci-quickfill'); return [q.hidden, q.textContent, q.previousElementSibling.id,
              getComputedStyle(q).marginLeft, getComputedStyle(q, '::before').width, document.querySelector('[data-el=settings] .dci-set-tab[data-topic=beta]').getAttribute('aria-disabled')]; })()""")
            print('D)', d1)
            results.append(d1 == [False, 'Fill empty recordings', 'dci-open-ocr', '14px', '1px', None])  # ([F-ANNOCLEAN] 3.343.0, S966: the tab Beta no longer greyed out)   # (3.186.0: "… from cover art" (hidden) before it, "+ ↗" right beside "Import credits …")
            print('Fehler:', errs)
            results.append(not errs)
            ctx.close()
        finally:
            H.ENTRIES_VIEW = 'legacy'
            H.discogs_release = orig
            b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_misslinks3157():
    """Credits Importer 3.157.0 (collected item Z-MISSINGLINKS, rule S291): below the entries "Show missing links of the entries (n)", folded.
    A) The Discogs pages of the entries assigned in MusicBrainz that MusicBrainz does not have: listed with "add in MusicBrainz ↗" – the edit
       page of the entity with the address filled in (no link type for Discogs: MusicBrainz knows it); an artist that has its page already
       (Drum Guy) not listed.
    B) S291 off: the list is gone."""
    dg = 'https://www.discogs.com/artist/3004'
    H.ENTITY_URLS[H.ARTISTS[3004][0]] = [dg]
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_ok(pg, "!document.querySelector('[data-el=misslinks]').hidden", 20)
        LIST = """(() => { const el = document.querySelector('[data-el=misslinks]'); return { hidden: el.hidden, sum: (el.querySelector('summary') || { textContent: '' }).textContent,
          open: !!(el.querySelector('details') || {}).open, items: [...el.querySelectorAll('li')].map(li => [li.querySelector('strong').textContent, [...li.querySelectorAll('.dci-misslink')].map(x => [x.querySelector('a').href, x.querySelector('[data-el=misslink-add]').getAttribute('href')])]) }; })()"""
        a = pg.evaluate(LIST)
        print('A)', a['hidden'], a['sum'], a['open'], [(n, [u for u, _ in l]) for n, l in a['items']])
        import urllib.parse as up
        ok = not a['hidden'] and a['sum'].startswith('Show missing links of the entries (') and not a['open'] and len(a['items']) >= 1
        for name, links in a['items']:
            for url, edit in links:
                q = dict(up.parse_qsl(edit.split('?', 1)[1]))
                kind = edit.split('/')[1]
                ok = ok and kind in ('artist', 'label', 'place', 'series') and q.get(f'edit-{kind}.url.0.text') == url and (f'edit-{kind}.url.0.link_type_id' not in q if 'discogs.com' in url else True)
        ok = ok and not any(url.rstrip('/') == dg for _, links in a['items'] for url, _ in links) and not any(n == 'Drum Guy' for n, _ in a['items'])
        results.append(ok)
        pg.evaluate("document.querySelector('.dci-head [data-act=rules]').click()"); H.settle(pg, 400)
        pg.evaluate("document.querySelector('#dci-rules [data-rf=tables] [data-rule-on=S291]').click()"); H.settle(pg, 600)
        b1 = pg.evaluate(LIST)
        print('B)', b1['hidden'], b1['items'])
        results.append(b1['hidden'] and not b1['items'])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_runoutdate3205():
    """Credits Importer 3.205.0 (collected item Z-RUNOUTDATE, rule S398): Discogs "Made By – Monotype Pressing" and "Matrix / Runout:
    0007197 MonotypePressing 5/20/2026" (as Discogs 38001372).
    A) The plant's "manufactured" is staged with the date 2026-05-20 (the day over 12 tells the US order); the row says where it came from.
    B) "5/6/2026": day and month not told apart – no date.
    C) The plant's name not in the matrix – no date.
    D) S398 off: no date."""
    import copy
    orig = H.discogs_release
    lts0, comp0 = copy.deepcopy(H.LTS), dict(H.COMPANIES)
    H.lt(360, 'a472da6e-0000-4000-8000-000000000360', 'manufactured', 'label', 'release', ())
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.COMPANIES[1006] = ('label', H.uid('eeeeeeee', 6), 'Monotype Pressing')

    def mk(runout):
        def rel():
            d = orig()
            d['companies'] = [{'name': 'Monotype Pressing', 'entity_type_name': 'Made By', 'id': 1006, 'catno': ''}]
            d['identifiers'] = [{'type': 'Matrix / Runout', 'value': runout}]
            return d
        return rel
    ADDED = """MB.relationshipEditor.state.added.filter((r) => [(r.entity0 || {}).name, (r.entity1 || {}).name].includes('Monotype Pressing')).map((r) =>
      [(r.linkTypeID || (r.linkType || {}).id || ''), [r.begin_date, r.end_date].map(d => d ? [d.year, d.month, d.day].filter(x => x != null).join('-') : '').join('..')])"""
    NOTE = "[...document.querySelectorAll('section.dci-group')].filter(g => /Monotype/.test(g.textContent)).map(g => g.textContent).join(' ')"

    def run(p, runout, off=()):
        H.discogs_release = mk(runout)
        H.RULES_OFF = list(off)
        H.ENTRIES_VIEW = 'legacy'
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        note = pg.evaluate(NOTE)
        H.stage(pg)
        added = pg.evaluate(ADDED)
        b.close()
        return added, note, errs

    results = []
    try:
        with sync_playwright() as p:
            a, na, ea = run(p, '0007197 MonotypePressing 5/20/2026')
            print('A)', a, '|', 'matrix' in na, ea)
            results.append(bool(a) and all(x[1] == '2026-5-20..2026-5-20' for x in a) and 'Date from the matrix' in na and not ea)
            b_, nb, eb = run(p, '0007197 MonotypePressing 5/6/2026')
            print('B)', b_)
            results.append(bool(b_) and all(x[1] == '..' for x in b_) and not eb)
            c, nc, ec = run(p, '0007197 OtherPlant 5/20/2026')
            print('C)', c)
            results.append(bool(c) and all(x[1] == '..' for x in c) and not ec)
            d, nd, ed = run(p, '0007197 MonotypePressing 5/20/2026', off=['S398'])
            print('D)', d)
            results.append(bool(d) and all(x[1] == '..' for x in d) and not ed)
    finally:
        H.discogs_release = orig
        H.LTS.clear(); H.LTS.update(lts0)
        H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
        H.COMPANIES.clear(); H.COMPANIES.update(comp0)
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_bracketinstr3205():
    """Credits Importer 3.205.0 (collected item Z-DGBRACKETINSTR, rule S397): Discogs "Reeds [Fluteophone]" (as Discogs 38001372);
    MusicBrainz has reeds and Tonette with the alias "flutophone".
    A) The bracket wins: Tonette, credited "fluteophone".
    B) S397 off: not Tonette (as before)."""
    orig = H.discogs_release
    H.attr(9401, 'reeds', 14, 14)
    H.attr(9402, 'Tonette', 14, 14, aliases=['flutophone'])
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.ARTISTS[3401] = (H.uid('dddddddd', 3401), 'Mats Gustafsson')

    def rel():
        d = orig()
        d['extraartists'] = [{'name': 'Mats Gustafsson', 'anv': '', 'role': 'Reeds [Fluteophone]', 'tracks': '', 'id': 3401, 'join': ''}]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    ROWS = """(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Mats Gustafsson');
      return g ? [...g.querySelectorAll('tr.dci-row')].map(tr => [(tr.querySelector('[data-f=primary]') || {}).value || '', (tr.querySelector('[data-f=role-credit]') || {}).value || '']) : null; })()"""

    def run(p, off=()):
        H.RULES_OFF = list(off)
        H.ENTRIES_VIEW = 'legacy'
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        rows = pg.evaluate(ROWS)
        b.close()
        return rows, errs

    results = []
    H.discogs_release = rel
    try:
        with sync_playwright() as p:
            a, ea = run(p)
            print('A)', a, ea)
            results.append(bool(a) and a[0] == ['Tonette', 'fluteophone'] and not ea)
            b_, eb = run(p, off=['S397'])
            print('B)', b_, eb)
            results.append(bool(b_) and b_[0][0] != 'Tonette' and not eb)
    finally:
        H.discogs_release = orig
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_hyphenrange3205():
    """Credits Importer 3.205.0 (collected item Z-DGHYPHENRANGE, rule S399): Discogs "Drums – Marcus Gilmore (tracks: A2-B2)" on a record
    with the sides A1, A2, B1, B2 (as Discogs's "tracks: A3-B5").
    A) Drums on tracks 2–4 (until 3.204.0: no tracks).
    B) S399 off: no tracks, as before."""
    orig = H.discogs_release
    H.ARTISTS[3501] = (H.uid('dddddddd', 3501), 'Marcus Gilmore')

    def rel():
        d = orig()
        for t, pos in zip(d['tracklist'], ('A1', 'A2', 'B1', 'B2')):
            t['position'] = pos
            t['extraartists'] = []
        d['extraartists'] = [{'name': 'Marcus Gilmore', 'anv': '', 'role': 'Drums', 'tracks': 'A2-B2', 'id': 3501, 'join': ''}]
        d['companies'] = []
        return d
    main0 = H.MAIN
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    ROWS = """() => window.__S.rows.filter(r => (window.__S.artists.get(r.artistKey) || {}).name === 'Marcus Gilmore').map(r => [...(r.tracks || [])].sort())"""

    def run(p, off=()):
        H.RULES_OFF = list(off)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        rows = pg.evaluate(ROWS)
        b.close()
        return rows, errs

    results = []
    H.discogs_release = rel
    try:
        with sync_playwright() as p:
            a, ea = run(p)
            print('A)', a, ea)
            results.append(a == [[1, 2, 3]] and not ea)
            b_, eb = run(p, off=['S399'])
            print('B)', b_, eb)
            results.append(b_ == [[]] and not eb)
    finally:
        H.discogs_release = orig
        H.MAIN = main0
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_evtracksdrop3205():
    """Credits Importer 3.205.0 (collected item Z-EVTRACKSDROP, rule S400): the view "by event"; a group of the track pool ("Side A":
    tracks 1, 2) dropped onto the tracks of Drum Guy's event ("① Recording · no date · all 4 tracks").
    A) With ⇧ Shift: the event's rows get tracks 1, 2 (until 3.204.0 there was no place to drop it).
    B) S400 off: nothing changes.
    C) The compact view: its line "① Recording · no date · all 4 tracks" takes the drop the same way."""
    from common_rows import drag
    main0 = H.MAIN
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    ROWS = """() => window.__S.rows.filter(r => (window.__S.artists.get(r.artistKey) || {}).name === 'Drum Guy' && r.level === 'recording').map(r => [...(r.tracks || [])].sort())"""

    def run(p, off=(), compact=False):
        H.RULES_OFF = list(off)
        H.ENTRIES_VIEW = 'matrix'
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False, **({'view': 'compact'} if compact else {}))
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        pg.click('[data-act=tg-new]')
        pg.fill('[data-f=tg-name]', 'Side A')
        pg.check('[data-f=tg-track][data-i="0"]')
        pg.check('[data-f=tg-track][data-i="1"]')
        pg.click('[data-act=tg-save]')
        H.settle(pg, 300)
        gid = pg.evaluate("[...document.querySelectorAll('.dci-pools-body .dci-pchip-tg')].find(c => __chipText(c).includes('Side A')).dataset.id")
        drum = sec_sel(pg, 'Drum Guy')
        before = pg.evaluate(ROWS)
        drag(pg, f'.dci-pools-body .dci-pchip-tg[data-id="{gid}"] .dci-chip-main', f'{drum} .dci-em-cl[data-emev] .dci-cl-tracks' if compact else f'{drum} th.dci-em-ev .dci-em-evtr', shift=True)
        H.settle(pg, 500)
        after = pg.evaluate(ROWS)
        b.close()
        return before, after, errs

    results = []
    try:
        with sync_playwright() as p:
            b0, a0, ea = run(p)
            print('A)', b0, '→', a0, ea)
            results.append(bool(a0) and all(x == [0, 1] for x in a0) and not ea)
            b1, a1, eb = run(p, off=['S400'])
            print('B)', b1, '→', a1, eb)
            results.append(a1 == b1 and not eb)
            b2, a2, ec = run(p, compact=True)
            print('C) kompakt:', b2, '→', a2, ec)
            results.append(bool(a2) and all(x == [0, 1] for x in a2) and not ec)
    finally:
        H.MAIN = main0
        H.RULES_OFF = []
        H.ENTRIES_VIEW = 'legacy'
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_smartquotes3207():
    """Credits Importer 3.207.0 (collected item Z-SMARTQUOTES, rule S403): Discogs "Producer – Bernhard \"Benne\" Vischer" (the artist's
    name in MusicBrainz "Bernhard Vischer").
    A) Staged: credited as Bernhard “Benne” Vischer – typographic quotes.
    B) The setting off (⚙ → Appearance): "Benne" as written."""
    orig = H.discogs_release
    H.ARTISTS[3601] = (H.uid('dddddddd', 3601), 'Bernhard Vischer')

    def rel():
        d = orig()
        d['extraartists'] = [{'name': 'Bernhard Vischer', 'anv': 'Bernhard "Benne" Vischer', 'role': 'Producer', 'tracks': '', 'id': 3601, 'join': ''}]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    ADDED = """MB.relationshipEditor.state.added.map((r) => [r.entity0_credit || '', r.entity1_credit || '']).flat().filter(Boolean)"""

    def run(p, off=False):
        H.ENTRIES_VIEW = 'legacy'
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        if off:
            ctx.add_init_script("localStorage.setItem('dci-smart-quotes', 'false')")
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        H.stage(pg)
        added = pg.evaluate(ADDED)
        b.close()
        return added, errs

    results = []
    H.discogs_release = rel
    try:
        with sync_playwright() as p:
            a, ea = run(p)
            print('A)', a, ea)
            results.append('Bernhard “Benne” Vischer' in a and not ea)
            b_, eb = run(p, off=True)
            print('B)', b_, eb)
            results.append('Bernhard "Benne" Vischer' in b_ and not eb)
    finally:
        H.discogs_release = orig
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_entitymerge3208():
    """Credits Importer 3.208.0 (collected item Z-ENTITYMERGE, rule S409): Discogs "Piano – Ann Smith" (an artist of MusicBrainz, by the
    link), "Vocals – A. Smith" (not found) and "Drums – Drum Guy".
    A) The grip ⠿ of "A. Smith" dropped onto "Ann Smith": one entry – Ann Smith with piano and vocals, the vocals credited "A. Smith";
       the entry "A. Smith" gone; the join remembered for the release.
    A2) (3.210.0, S411) "A. Smith" offered at "Ann Smith": in "Credited as for all roles" and when clicking through the spellings.
    B) ↶ in the message: both entries again, nothing remembered.
    C) "Ann Smith" onto "Drum Guy" (another entry of MusicBrainz): not joined, a message says so.
    D) S409 off: no grip."""

    def drag(pg, src, dst):
        # (the two entries one below the other: the target at the top of the view, so that the source is seen too)
        ya, yb = pg.locator(src).first.evaluate("e => e.getBoundingClientRect().top"), pg.locator(dst).first.evaluate("e => e.getBoundingClientRect().top")
        pg.locator(src if ya < yb else dst).first.evaluate("e => e.scrollIntoView({ block: 'start' })")
        H.settle(pg, 100)
        sa, sb = pg.locator(src).first.bounding_box(), pg.locator(dst).first.bounding_box()
        x0, y0 = sa['x'] + sa['width'] / 2, sa['y'] + sa['height'] / 2
        x1, y1 = sb['x'] + sb['width'] / 2, sb['y'] + sb['height'] / 2
        pg.mouse.move(x0, y0)
        pg.mouse.down()
        for k in range(1, 4):
            pg.mouse.move(x0 + 4 * k, y0 + 4 * k)
            H.settle(pg, 30)
        for k in range(1, 11):
            pg.mouse.move(x0 + (x1 - x0) * k / 10, y0 + (y1 - y0) * k / 10)
            H.settle(pg, 20)
        pg.mouse.up()
    orig = H.discogs_release
    H.ARTISTS[3701] = (H.uid('dddddddd', 3701), 'Ann Smith')

    def rel():
        d = orig()
        d['extraartists'] = [{'name': 'Ann Smith', 'anv': '', 'role': 'Piano', 'tracks': '', 'id': 3701, 'join': ''},
                             {'name': 'A. Smith', 'anv': '', 'role': 'Vocals', 'tracks': '', 'id': 999377, 'join': ''},
                             {'name': 'Drum Guy', 'anv': '', 'role': 'Drums', 'tracks': '', 'id': 1002, 'join': ''}]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    main0 = H.MAIN
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    ENT = """() => [...document.querySelectorAll('section.dci-group')].map(g => (g.querySelector('.dci-gname strong') || {}).textContent.trim())"""
    ROWS = """() => window.__S.rows.filter(r => (window.__S.artists.get(r.artistKey) || {}).name === 'Ann Smith').map(r => [r.base || r.raw, r.credit || '']).sort()"""
    MSG = "(document.querySelector('[data-el=msgs]') || {}).textContent || ''"

    def open_page(p, off=()):
        H.RULES_OFF = list(off)
        H.ENTRIES_VIEW = 'legacy'
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        return b, pg, errs

    results = []
    H.discogs_release = rel
    try:
        with sync_playwright() as p:
            b, pg, errs = open_page(p)
            e0 = pg.evaluate(ENT)
            pg.evaluate("() => { const l = document.getElementById('dci-log'); if (l) l.style.display = 'none'; }")
            drag(pg, f"{sec_sel(pg, 'A. Smith')} .dci-entry-grip", sec_sel(pg, 'Ann Smith') + ' .dci-gname')
            H.settle(pg, 300)
            if pg.locator('[data-el=ask] [data-ask=yes]').count():
                pg.click('[data-el=ask] [data-ask=yes]')
            H.settle(pg, 600)
            e1, r1 = pg.evaluate(ENT), pg.evaluate(ROWS)
            # ([Z-ENTITYMERGE2] 3.210.0, S411) the names of the entry joined: offered at the one that stays
            names = pg.evaluate("""(s) => [...document.querySelectorAll(s + ' datalist option')].map(o => o.value)""", sec_sel(pg, 'Ann Smith'))
            seen = []
            for _ in range(3):
                pg.click(f"{sec_sel(pg, 'Ann Smith')} [data-act=ncy-all]")
                H.settle(pg, 300)
                seen.append(pg.evaluate(ROWS))
            print('A2)', names, seen)
            results.append('A. Smith' in names and any(all(c == 'A. Smith' for _, c in x) for x in seen))
            pg.click(f"{sec_sel(pg, 'Ann Smith')} [data-act=ncy-all]")
            H.settle(pg, 300)
            mem = pg.evaluate(f"localStorage.getItem('dci-entry-merges:{H.REL}')")
            print('A)', e0, '→', e1, r1, mem)
            results.append('A. Smith' in e0 and 'A. Smith' not in e1 and any(x[0] == 'Vocals' and x[1] == 'A. Smith' for x in r1) and any(x[0] == 'Piano' for x in r1)
                           and 'A. Smith' in (mem or ''))
            pg.click('.dci-msg [data-act=drop-undo]')
            H.settle(pg, 600)
            e2 = pg.evaluate(ENT)
            mem2 = pg.evaluate(f"localStorage.getItem('dci-entry-merges:{H.REL}')")
            print('B)', e2, mem2)
            results.append('A. Smith' in e2 and 'A. Smith' not in (mem2 or ''))
            # (C by events of its own – the entry below is outside the view of the test's window)
            pg.evaluate("""([a, b]) => { const g = document.querySelector(a); const t = document.querySelector(b); const dt = new DataTransfer();
              g.dispatchEvent(new DragEvent('dragstart', { bubbles: true, dataTransfer: dt })); t.dispatchEvent(new DragEvent('dragover', { bubbles: true, cancelable: true, dataTransfer: dt }));
              t.dispatchEvent(new DragEvent('drop', { bubbles: true, cancelable: true, dataTransfer: dt })); g.dispatchEvent(new DragEvent('dragend', { bubbles: true, dataTransfer: dt })); }""",
                        [f"{sec_sel(pg, 'Ann Smith')} .dci-entry-grip", sec_sel(pg, 'Drum Guy') + ' .dci-gname'])
            H.settle(pg, 600)
            e3, msg = pg.evaluate(ENT), pg.evaluate(MSG)
            print('C)', e3, '|', msg[:200], errs)
            results.append('Drum Guy' in e3 and 'different entries of MusicBrainz' in msg and not errs)
            b.close()
            b, pg, errs = open_page(p, off=['S409'])
            n = pg.evaluate("document.querySelectorAll('.dci-entry-grip').length")
            print('D)', n)
            results.append(n == 0 and not errs)
            b.close()
    finally:
        H.discogs_release = orig
        H.MAIN = main0
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_entitymerge3210():
    """Credits Importer 3.210.0 (collected item Z-ENTITYMERGE2, rule S411): "Piano – Ann Smith" (an artist of MusicBrainz) and "Piano –
    A. Smith" (not found) – the same role: the row of "Ann Smith" stays, the other goes when they are joined.
    A) "A. Smith" joined into "Ann Smith": "A. Smith" is offered in "Credited as for all roles" and when clicking through the spellings.
    B) S411 off (as 3.209.0): it is not."""
    orig = H.discogs_release
    H.ARTISTS[3701] = (H.uid('dddddddd', 3701), 'Ann Smith')

    def rel():
        d = orig()
        d['extraartists'] = [{'name': 'Ann Smith', 'anv': '', 'role': 'Piano', 'tracks': '', 'id': 3701, 'join': ''},
                             {'name': 'A. Smith', 'anv': '', 'role': 'Piano', 'tracks': '', 'id': 999377, 'join': ''}]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    main0 = H.MAIN
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    ROWS = """() => window.__S.rows.filter(r => (window.__S.artists.get(r.artistKey) || {}).name === 'Ann Smith').map(r => r.credit || '')"""
    JOIN = """([a, b]) => { const g = document.querySelector(a); const t = document.querySelector(b); const dt = new DataTransfer();
      g.dispatchEvent(new DragEvent('dragstart', { bubbles: true, dataTransfer: dt })); t.dispatchEvent(new DragEvent('dragover', { bubbles: true, cancelable: true, dataTransfer: dt }));
      t.dispatchEvent(new DragEvent('drop', { bubbles: true, cancelable: true, dataTransfer: dt })); g.dispatchEvent(new DragEvent('dragend', { bubbles: true, dataTransfer: dt })); }"""

    def run(p, off=()):
        H.RULES_OFF = list(off)
        H.ENTRIES_VIEW = 'legacy'
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        pg.evaluate(JOIN, [f"{sec_sel(pg, 'A. Smith')} .dci-entry-grip", sec_sel(pg, 'Ann Smith') + ' .dci-gname'])
        H.settle(pg, 300)
        if pg.locator('[data-el=ask] [data-ask=yes]').count():
            pg.click('[data-el=ask] [data-ask=yes]')
        H.settle(pg, 600)
        names = pg.evaluate("""(s) => [...document.querySelectorAll(s + ' datalist option')].map(o => o.value)""", sec_sel(pg, 'Ann Smith'))
        seen = []
        for _ in range(3):
            btn = pg.locator(f"{sec_sel(pg, 'Ann Smith')} [data-act=ncy-all]")
            if not btn.count():
                break
            btn.first.click()
            H.settle(pg, 300)
            seen.append(pg.evaluate(ROWS))
        b.close()
        return names, seen, errs

    results = []
    H.discogs_release = rel
    try:
        with sync_playwright() as p:
            n, seen, errs = run(p)
            print('A)', n, seen, errs)
            results.append('A. Smith' in n and ['A. Smith'] in seen and not errs)
            n, seen, errs = run(p, off=['S411'])
            print('B)', n, seen, errs)
            results.append('A. Smith' not in n and ['A. Smith'] not in seen and not errs)
    finally:
        H.discogs_release = orig
        H.MAIN = main0
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_entityask3210():
    """Credits Importer 3.210.0 (collected item Z-ENTITYMERGE3, rule S412): "Piano – Ann Smith" (an artist of MusicBrainz), "Vocals –
    A. Smith" (not found).
    A) "A. Smith" dropped onto "Ann Smith": a dialog of the dashboard (no browser dialog) names both and the rows of each; nothing joined yet.
    B) "Cancel": both entries stay. Esc too.
    C) "Join": one entry; "↶ Undo join" in the head of "Ann Smith".
    D) Something changed since (the ↶ of the message would refuse): "↶ Undo join" in the head gives both entries back, nothing remembered.
    E) S412 off (as 3.209.0): joined at once, no dialog."""
    orig = H.discogs_release
    H.ARTISTS[3701] = (H.uid('dddddddd', 3701), 'Ann Smith')

    def rel():
        d = orig()
        d['extraartists'] = [{'name': 'Ann Smith', 'anv': '', 'role': 'Piano', 'tracks': '', 'id': 3701, 'join': ''},
                             {'name': 'A. Smith', 'anv': '', 'role': 'Vocals', 'tracks': '', 'id': 999377, 'join': ''}]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    main0 = H.MAIN
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    ENT = """() => [...document.querySelectorAll('section.dci-group')].map(g => (g.querySelector('.dci-gname strong') || {}).textContent.trim())"""
    JOIN = """([a, b]) => { const g = document.querySelector(a); const t = document.querySelector(b); const dt = new DataTransfer();
      g.dispatchEvent(new DragEvent('dragstart', { bubbles: true, dataTransfer: dt })); t.dispatchEvent(new DragEvent('dragover', { bubbles: true, cancelable: true, dataTransfer: dt }));
      t.dispatchEvent(new DragEvent('drop', { bubbles: true, cancelable: true, dataTransfer: dt })); g.dispatchEvent(new DragEvent('dragend', { bubbles: true, dataTransfer: dt })); }"""
    ASK = "(() => { const d = document.querySelector('[data-el=ask]'); return d && !d.hidden ? d.textContent.replace(/\\s+/g, ' ') : ''; })()"
    MEM = f"localStorage.getItem('dci-entry-merges:{H.REL}') || ''"
    browser_dialogs = []

    def open_page(p, off=()):
        H.RULES_OFF = list(off)
        H.ENTRIES_VIEW = 'legacy'
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: (browser_dialogs.append(d.message), d.dismiss()))
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        return b, pg, errs

    def join(pg):
        pg.evaluate(JOIN, [f"{sec_sel(pg, 'A. Smith')} .dci-entry-grip", sec_sel(pg, 'Ann Smith') + ' .dci-gname'])
        H.settle(pg, 400)

    results = []
    H.discogs_release = rel
    try:
        with sync_playwright() as p:
            b, pg, errs = open_page(p)
            join(pg)
            ask, e1 = pg.evaluate(ASK), pg.evaluate(ENT)
            focus = pg.evaluate("document.activeElement && document.activeElement.dataset.ask")
            print('A)', ask, e1, focus)
            results.append('Join these entries?' in ask and '“A. Smith” (1 row)' in ask and '“Ann Smith” (1 row)' in ask and 'A. Smith' in e1 and focus == 'yes')
            pg.click('[data-el=ask] [data-ask=no]')
            H.settle(pg, 300)
            e2, ask2 = pg.evaluate(ENT), pg.evaluate(ASK)
            join(pg)
            pg.keyboard.press('Escape')
            H.settle(pg, 300)
            e2b, ask2b, open2b = pg.evaluate(ENT), pg.evaluate(ASK), pg.evaluate("!!document.querySelector('.dci-panel')")
            print('B)', e2, ask2, '|', e2b, ask2b, open2b)
            results.append('A. Smith' in e2 and not ask2 and 'A. Smith' in e2b and not ask2b and open2b and not pg.evaluate(MEM))
            join(pg)
            pg.click('[data-el=ask] [data-ask=yes]')
            H.settle(pg, 600)
            e3, btn = pg.evaluate(ENT), pg.locator(f"{sec_sel(pg, 'Ann Smith')} [data-act=join-undo]").count()
            print('C)', e3, btn, pg.evaluate(MEM))
            results.append('A. Smith' not in e3 and btn == 1 and 'A. Smith' in pg.evaluate(MEM))
            # (a change the message's ↶ would refuse: a row of another entry to the recording level)
            pg.evaluate("() => { const r = window.__S.rows.find(r => r.level !== 'recording'); if (r) r.level = 'recording'; }")
            pg.click(f"{sec_sel(pg, 'Ann Smith')} [data-act=join-undo]")
            H.settle(pg, 600)
            e4, mem4 = pg.evaluate(ENT), pg.evaluate(MEM)
            rows4 = pg.evaluate("() => window.__S.rows.map(r => [(window.__S.artists.get(r.artistKey) || {}).name, r.base || r.raw]).sort()")
            print('D)', e4, mem4, rows4, errs, browser_dialogs)
            results.append('A. Smith' in e4 and 'Ann Smith' in e4 and 'A. Smith' not in mem4 and ['A. Smith', 'Vocals'] in rows4 and ['Ann Smith', 'Piano'] in rows4
                           and pg.locator('[data-act=join-undo]').count() == 0 and not errs and not browser_dialogs)
            b.close()
            b, pg, errs = open_page(p, off=['S412'])
            join(pg)
            e5, ask5 = pg.evaluate(ENT), pg.evaluate(ASK)
            print('E)', e5, ask5, errs)
            results.append('A. Smith' not in e5 and not ask5 and not errs)
            b.close()
    finally:
        H.discogs_release = orig
        H.MAIN = main0
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_handdate3213():
    """Credits Importer 3.213.0 (collected item Z-PCHANDDATE, rule S427): "＋ Another role" adds a copyright by hand – the notes give
    "℗ 1999 Sony", the release was recorded in March 2001.
    A) Pub Co (a company): "copyright" on the release – the date 1999 of the column ℗/© (until 3.212.0 none).
    B) Guitar Guy (a person): "mix" on the recordings – the date of the column Mix (May 2001).
    C) Guitar Guy: "instrument" on the recordings – the date of the recording (March 2001), not the copyright's.
    D) Rule S427 off: the copyright and the mix without a date."""
    orig = H.discogs_release

    def rel():
        d = orig()
        d['notes'] = 'Recorded March 1–3, 2001 at Abbey Road Studios. Mixed May 2001.\n℗ 1999 Sony'
        return d
    main0 = H.MAIN
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    sel = lambda name: f"[...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname').textContent.includes({name!r}))"
    NEW = """(name) => window.__S.rows.filter(r => r.manual && (window.__S.artists.get(r.artistKey) || {}).name === name)
      .map(r => [(r.types || [])[0] || '', r.level, r.date ? [r.date.by || '', r.date.bm || ''].join('-') : ''])"""

    def add(pg, name, level, typ):
        pg.evaluate(f"{sel(name)}.querySelector('[data-act=add-role]').click()")
        H.wait_for(pg, "!!document.querySelector('[data-el=arq]')", 10)
        pg.keyboard.type(typ)
        H.settle(pg, 200)
        pg.locator(f'[data-el=arq] [data-arqlv={level}] [data-act=arq-pick][data-type="{typ}"]').first.click()
        H.wait_still(pg, "document.body.innerHTML", 10, 200)

    def run(p, off=()):
        H.RULES_OFF = list(off)
        H.ENTRIES_VIEW = 'legacy'
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        pool = pg.evaluate("window.__S.datePool.map(d => d.name + ' ' + (d.begin ? d.begin.year : ''))")
        add(pg, 'Guitar Guy', 'recording', 'mix')
        add(pg, 'Pub Co', 'release', 'copyright')
        add(pg, 'Guitar Guy', 'recording', 'instrument')
        out = pg.evaluate(NEW, 'Guitar Guy') + pg.evaluate(NEW, 'Pub Co')
        b.close()
        return pool, out, errs

    results = []
    H.discogs_release = rel
    try:
        with sync_playwright() as p:
            pool, out, errs = run(p)
            print('A-C)', pool, out, errs)
            get = lambda t: [x for x in out if x[0] == t]
            results.append(get('copyright') and get('copyright')[0][2].startswith('1999'))
            results.append(get('mix') and get('mix')[0][2] == '2001-05')
            results.append(get('instrument') and get('instrument')[0][2].startswith('2001'))
            results.append(not errs)
            pool2, out2, errs2 = run(p, off=['S427'])
            print('D)', out2)
            results.append(all(x[2] == '' for x in out2 if x[0] in ('copyright', 'mix')) and not errs2)
    finally:
        H.discogs_release = orig
        H.MAIN = main0
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_tgdropcol3213():
    """Credits Importer 3.213.0 (collected item Z-TGDROPCOL, rule S428): a group of the track pool ("Side A": tracks 1, 2) dropped onto
    Drum Guy's matrix – onto his line, not onto the tracks of an event.
    A) A new event column (grey, on the recordings, tracks 1–2, no date); its box ticked: Drum Guy's drums get a row with tracks 1, 2
       (until 3.212.0 nothing happened).
    B) S428 off: no new column."""
    from common_rows import drag
    main0 = H.MAIN
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    ROWS = """() => window.__S.rows.filter(r => (window.__S.artists.get(r.artistKey) || {}).name === 'Drum Guy' && r.level === 'recording').map(r => [...(r.tracks || [])].sort())"""

    def run(p, off=()):
        H.RULES_OFF = list(off)
        H.ENTRIES_VIEW = 'matrix'
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        pg.click('[data-act=tg-new]')
        pg.fill('[data-f=tg-name]', 'Side A')
        pg.check('[data-f=tg-track][data-i="0"]')
        pg.check('[data-f=tg-track][data-i="1"]')
        pg.click('[data-act=tg-save]')
        H.settle(pg, 300)
        gid = pg.evaluate("[...document.querySelectorAll('.dci-pools-body .dci-pchip-tg')].find(c => __chipText(c).includes('Side A')).dataset.id")
        drum = sec_sel(pg, 'Drum Guy')
        drag(pg, f'.dci-pools-body .dci-pchip-tg[data-id="{gid}"] .dci-chip-main', f'{drum} .dci-em[data-em] tr.dci-em-line td:first-child')
        H.settle(pg, 500)
        heads = pg.evaluate(f"[...document.querySelectorAll('{drum} th.dci-em-evghost')].map(th => th.textContent.replace(/\\s+/g, ' ').trim())")
        rows = None
        if heads:
            pg.locator(f'{drum} tr.dci-em-line td.dci-em-c-ghost input[data-f=em-tick]').first.click()
            H.settle(pg, 500)
            rows = pg.evaluate(ROWS)
        b.close()
        return heads, rows, errs

    results = []
    try:
        with sync_playwright() as p:
            heads, rows, ea = run(p)
            print('A)', heads, rows, ea)
            results.append(len(heads) == 1 and rows and [0, 1] in rows and not ea)
            heads2, rows2, eb = run(p, off=['S428'])
            print('B)', heads2, eb)
            results.append(not heads2 and not eb)
    finally:
        H.MAIN = main0
        H.RULES_OFF = []
        H.ENTRIES_VIEW = 'legacy'
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_dsupclear3214():
    """Credits Importer 3.214.0 (collected item Z-DSUPCLEAR, rule S434): MusicBrainz has Chime Guy with chimes and piano on all four
    recordings, plain vocals on three and lead vocals on one; Discogs names him with "Chaims, Guitar".
    A) "Chaims" a slip of "chimes" (nothing to add, as in 3.188.0); "Guitar" no question: added – "Discogs names “guitar”; MusicBrainz
       has other roles of this person (… (4 recordings) …) – “guitar” is added." with "Leave out “guitar”"; the footer counts no question;
       a hint for vocals and lead vocals ("perhaps entered so on purpose; nothing is changed").
    B) "Leave out": the row on Skip, the line "left out" with "＋ Add “guitar”"; again: back on the recordings."""
    import copy
    orig = H.discogs_release
    lts0, attrs0, extra0 = copy.deepcopy(H.LTS), copy.deepcopy(H.ATTRS), copy.deepcopy(H.MB_EXTRA)
    linked0 = copy.deepcopy({k: H.LINKED.get(k) for k in ('link_type', 'link_attribute_type')})
    main0 = H.MAIN
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    H.attr(9150, 'chimes', 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.ARTISTS[3335] = (H.uid('dddddddd', 3335), 'Chime Guy')
    rel_ = lambda attrs, t='instrument', lt=148: {'target-type': 'artist', 'type': t, 'type-id': H.LTS[lt]['gid'], 'attributes': attrs, 'attribute-values': {},
                                                   'artist': {'id': H.ARTISTS[3335][0], 'name': 'Chime Guy'}, 'begin': '', 'end': ''}
    for k, rec in enumerate(H.REC):
        H.MB_EXTRA[rec] = H.MB_EXTRA.get(rec, []) + [rel_(['chimes']), rel_(['piano']), rel_(['lead vocals'] if k == 0 else [], 'vocal', 149)]

    def rel():
        d = orig()
        d['extraartists'] = [{'name': 'Chime Guy', 'anv': '', 'role': 'Chaims, Guitar', 'tracks': '', 'id': 3335, 'join': ''}]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    BOX = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      const b = g && g.querySelector('[data-el=dsup]');
      return b ? [...b.querySelectorAll('.dci-dsup-l')].map(l => [l.dataset.dsup, l.textContent.replace(/\\s+/g, ' ').trim(), [...l.querySelectorAll('button')].map(x => x.textContent.trim())]) : []; }"""
    QUEST = "String(document.querySelectorAll('#dci-overlay [data-el=dsup] .dci-yell-must').length)"
    GUITAR = "(() => window.__S.rows.filter(r => r.primaryText === 'guitar').map(r => r.level))()"
    results = []
    try:
        with sync_playwright() as p:
            H.ENTRIES_VIEW = 'legacy'
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            box = pg.evaluate(BOX, 'Chime Guy')
            H.settle(pg, 600)
            q = pg.evaluate(QUEST)
            print('A)', box, '| Fragen:', q, pg.evaluate(GUITAR))
            same = [l for l in box if l[0] == 'same']
            add = [l for l in box if l[0] == 'add']
            mixed = [l for l in box if l[0] == 'mixed']
            results.append(len(same) == 1 and not any(l[0] == 'conflict' for l in box) and len(add) == 1 and '“guitar” is added' in add[0][1]
                           and '(4 recordings)' in add[0][1] and add[0][2] == ['Leave out “guitar”'] and len(mixed) == 1 and 'lead vocals (1 recording)' in mixed[0][1]
                           and q == '0' and pg.evaluate(GUITAR) == ['recording'])
            sec = sec_sel(pg, 'Chime Guy')
            pg.click(f"{sec} [data-el=dsup] [data-act=dsup-noadd]")
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            box = pg.evaluate(BOX, 'Chime Guy')
            g1 = pg.evaluate(GUITAR)
            add = [l for l in box if l[0] == 'add']
            pg.click(f"{sec} [data-el=dsup] [data-act=dsup-readd]")
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            g2 = pg.evaluate(GUITAR)
            print('B)', add, g1, g2, errs)
            results.append(len(add) == 1 and 'left out' in add[0][1] and add[0][2] == ['＋ Add “guitar”'] and g1 == ['skip'] and g2 == ['recording'] and not errs)
            b.close()
    finally:
        H.discogs_release = orig
        H.MAIN = main0
        H.LTS.clear(); H.LTS.update(lts0)
        H.ATTRS.clear(); H.ATTRS.update(attrs0)
        H.MB_EXTRA.clear(); H.MB_EXTRA.update(extra0)
        for k, v in linked0.items():
            H.LINKED[k] = v
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_instfam3283():
    """Credits Importer 3.283.0 (collected item F-ITREEORPHAN; rule S733): Discogs names Anna Reed with tenor saxophone, flute and bass
    flute without tracks. MusicBrainz's tree: woodwind – saxophone – tenor saxophone, woodwind – flute; "bass flute" is a "type of" nothing.
    A) The file of the workflow says bass flute is "derived from" flute: the family for the tracks is "woodwind" (the hint of the switch).
    B) No "derived from" either: the name ends in "flute" – "woodwind" again.
    C) S733 off: no family (as until 3.282.0 – "woodwind" is not named)."""
    import copy
    orig = H.discogs_release
    lts0, attrs0 = copy.deepcopy(H.LTS), copy.deepcopy(H.ATTRS)
    linked0 = copy.deepcopy({k: H.LINKED.get(k) for k in ('link_type', 'link_attribute_type')})
    H.attr(9140, 'woodwind', 14, 14)
    for i, n in ((9132, 'tenor saxophone'), (9142, 'flute'), (9143, 'bass flute')):
        H.attr(i, n, 14, 14)
    H.ITREE_EDGES[:] = [(9140, 9106), (9106, 9132), (9140, 9142)]
    H.lt(44, H.uid('1aaa0000', 44), 'instrument', 'artist', 'release', (14, 1, 194, 596))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.ARTISTS[3311] = (H.uid('dddddddd', 3311), 'Anna Reed')

    def rel():
        d = orig()
        d['extraartists'] = [{'name': 'Anna Reed', 'anv': '', 'role': 'Tenor Saxophone, Flute, Bass Flute', 'tracks': '', 'id': 3311, 'join': ''}]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    HINT = """(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Anna Reed');
      return g ? (g.querySelector('[data-el=insts-hint]') || { textContent: '' }).textContent.trim() : null; })()"""
    results = []

    def hint(p, off=()):
        H.RULES_OFF = list(off)
        H.ENTRIES_VIEW = 'legacy'
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            return pg.evaluate(HINT), errs
        finally:
            b.close()
    try:
        with sync_playwright() as p:
            H.ITREE_DERIVED[:] = [(9142, 9143)]
            a, errs = hint(p)
            print('A)', a, errs)
            results.append(bool(a) and 'woodwind' in a and not errs)
            H.ITREE_DERIVED.clear()
            bb, errs = hint(p)
            print('B)', bb, errs)
            results.append(bool(bb) and 'woodwind' in bb and not errs)
            c, errs = hint(p, ['S733'])
            print('C)', c, errs)
            results.append(c is not None and 'woodwind' not in c and not errs)
    finally:
        H.discogs_release = orig
        H.LTS.clear()
        H.LTS.update(lts0)
        H.ATTRS.clear()
        H.ATTRS.update(attrs0)
        H.ITREE_EDGES.clear()
        H.ITREE_DERIVED.clear()
        H.RULES_OFF = []
        H.ENTRIES_VIEW = 'legacy'
        for k, v in linked0.items():
            H.LINKED[k] = v
        H.ARTISTS.pop(3311, None)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_insts3242():
    """Credits Importer 3.242.0 (collected item Z-INSTSALWAYS, rule S609): Discogs "Guitar – Drum Guy (tracks: 1)", "Bass – Drum Guy
    (tracks: 3)" – two instruments, each with its tracks.
    A) The switch is offered (the import unchanged: per track, no suggestion): "as given" pressed, "⑃ on the release level + instrument family on the
       tracks" beside it.
    B) "⑃ on the release": both instruments on the release level, one row on the recordings – tracks 1 and 3 (2 of 4).
    C) S609 off: no switch (as 3.241.0)."""
    import copy
    orig = H.discogs_release
    lts0, attrs0 = copy.deepcopy(H.LTS), copy.deepcopy(H.ATTRS)
    linked0 = copy.deepcopy({k: H.LINKED.get(k) for k in ('link_type', 'link_attribute_type')})
    H.lt(44, H.uid('1aaa0000', 44), 'instrument', 'artist', 'release', (14, 1, 194, 596))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}

    def rel():
        d = orig()
        d['extraartists'] = [{'name': 'Drum Guy', 'anv': '', 'role': 'Guitar', 'tracks': '1', 'id': 3004, 'join': ''},
                             {'name': 'Drum Guy', 'anv': '', 'role': 'Bass', 'tracks': '3', 'id': 3004, 'join': ''}]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    ENT = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      if (!g) return null;
      return { sugg: !!g.querySelector('.dci-insts-sugg'), btns: [...g.querySelectorAll('[data-act=insts-set]')].map(b => [b.dataset.insts, b.textContent.trim(), b.getAttribute('aria-pressed')]),
        rows: [...g.querySelectorAll('tr.dci-row')].map(tr => { const lv = tr.querySelector('[data-act=level][aria-pressed=true]'); const pr = tr.querySelector('[data-f=primary]');
          return [lv ? lv.dataset.level : '', pr ? pr.value : '', (tr.querySelector('[data-tcount]') || { textContent: '' }).textContent.trim()]; }) }; }"""
    results = []

    def run(p, off=()):
        H.RULES_OFF = list(off)
        H.ENTRIES_VIEW = 'legacy'
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 300)
        return b, pg, errs
    try:
        with sync_playwright() as p:
            b, pg, errs = run(p)
            a = pg.evaluate(ENT, 'Drum Guy')
            print('A)', a)
            results.append(bool(a) and not a['sugg'] and [x[0] for x in a['btns']] == ['track', 'release'] and a['btns'][0][1] == 'as given' and a['btns'][0][2] == 'true'
                           and a['btns'][1][1].startswith('⑃ ') and all(r[0] == 'recording' for r in a['rows']) and len(a['rows']) == 2)
            pg.click(f"{sec_sel(pg, 'Drum Guy')} [data-act=insts-set][data-insts=release]")
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            bb = pg.evaluate(ENT, 'Drum Guy')
            print('B)', bb, errs)
            rel_rows = [r for r in bb['rows'] if r[0] == 'release']
            rec_rows = [r for r in bb['rows'] if r[0] == 'recording']
            results.append(len(rel_rows) == 2 and len(rec_rows) == 1 and '2 of 4' in rec_rows[0][2] and bb['btns'][1][2] == 'true' and not errs)
            b.close()
            b, pg, errs = run(p, ['S609'])
            c = pg.evaluate(ENT, 'Drum Guy')
            print('C)', c, errs)
            results.append(bool(c) and not c['btns'] and not errs)
            b.close()
    finally:
        H.discogs_release = orig
        H.LTS.clear(); H.LTS.update(lts0)
        H.ATTRS.clear(); H.ATTRS.update(attrs0)
        H.LINKED.update(linked0)
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_acbass3266():
    """Credits Importer 3.266.0 (collected item Z-ACBASS, rules S702, Q029): "Acoustic Bass" asks – acoustic bass guitar, double bass or bass.
    A) A jazz release (Discogs: Jazz / Spiritual Jazz): "Acoustic Bass" and "Bass [Acoustic]" each ask (Q029) – double bass first and in yellow
       (its tooltip names the genres), then acoustic bass guitar, bass; "otherwise it stays bass, credited “acoustic bass”". Unanswered, staged:
       bass “acoustic bass”. Answered double bass: double bass “acoustic bass”. "Bass" still asks its own question (Q001).
    B) A rock release: acoustic bass guitar first (in yellow).
    C) No genres: no suggestion, the order of the question (acoustic bass guitar, double bass, bass).
    D) S702 off: no question – acoustic bass guitar “acoustic bass”, as before."""
    CREDITS = [('Georgia Collins', 'Acoustic Bass', 3061), ('Detail Bassist', 'Bass [Acoustic]', 3062), ('Plain Bassist', 'Bass', 3063)]
    for n, _r, i in CREDITS:
        H.ARTISTS[i] = (H.uid('dddddddd', i - 2990), n)
    orig = H.discogs_release
    genres = {'v': None}

    def rel():
        d = orig()
        d['extraartists'] = [{'name': n, 'anv': '', 'role': r, 'tracks': '', 'id': i, 'join': ''} for n, r, i in CREDITS]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        if genres['v']:
            d['genres'], d['styles'] = genres['v']
        return d

    ASK = """(q) => [...document.querySelectorAll('.dci-bass-ask[data-question="' + q + '"]')].map(x => ({ opts: [...x.querySelectorAll('[data-act=instr-pick]')].map(b => b.dataset.instr),
      sugg: [...x.querySelectorAll('.dci-q-sugg')].map(b => [b.dataset.instr, getComputedStyle(b).backgroundColor, b.title || b.dataset.dciTip || '']), sub: (x.querySelector('.dci-sub') || {}).textContent || '' }))"""
    results = []
    H.discogs_release = rel
    view0 = H.ENTRIES_VIEW
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            for part, g, off in (('A', (['Jazz'], ['Spiritual Jazz', 'Avant-garde Jazz']), False), ('B', (['Rock'], ['Indie Rock']), False), ('C', None, False), ('D', (['Jazz'], []), True)):
                genres['v'] = g
                H.ENTRIES_VIEW = 'legacy'
                H.RULES_OFF = ['S702'] if off else []
                ctx = H.new_context(b)
                pg, errs = H.open_mb_edit(ctx, companion=False)
                pg.on('dialog', lambda d: d.accept())
                pg.wait_for_selector('#dci-open', timeout=20000)
                H.open_dashboard(pg)
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
                H.settle(pg, 1200)
                a = pg.evaluate(ASK, 'Q029')
                q1 = pg.evaluate(ASK, 'Q001')
                print(part, 'Q029:', a, '| Q001:', [x['opts'] for x in q1])
                if part in ('A', 'D'):
                    H.stage(pg)
                    added = pg.evaluate(ADDED)
                    att = sorted({x for r in added for x in r['attrs'] if 'bass' in x})
                    print('   gestagt:', att)
                if part == 'A':
                    ok = (len(a) == 2 and all(x['opts'] == ['double bass', 'acoustic bass guitar', 'bass'] for x in a)
                          and all(x['sugg'] and x['sugg'][0][0] == 'double bass' and x['sugg'][0][1] == 'rgb(255, 248, 219)' and 'Jazz, Spiritual Jazz' in x['sugg'][0][2] for x in a)
                          and all('otherwise it stays “bass”, credited “acoustic bass”' in x['sub'] for x in a) and len(q1) == 1
                          and 'bass [acoustic bass]' in att and not any('acoustic bass guitar' in x for x in att))
                    # answered: double bass
                    pg.click('.dci-bass-ask[data-question="Q029"] [data-act=instr-pick][data-instr="double bass"]')
                    H.settle(pg, 600)
                    H.stage(pg)
                    att2 = sorted({x for r in pg.evaluate(ADDED) for x in r['attrs'] if 'bass' in x})
                    print('   beantwortet:', att2, '| Fragen danach:', len(pg.evaluate(ASK, 'Q029')))
                    results.append(ok and 'double bass [acoustic bass]' in att2 and len(pg.evaluate(ASK, 'Q029')) == 1 and not errs)
                elif part == 'B':
                    results.append(len(a) == 2 and all(x['opts'] == ['acoustic bass guitar', 'double bass', 'bass'] and x['sugg'] and x['sugg'][0][0] == 'acoustic bass guitar' for x in a) and not errs)
                elif part == 'C':
                    results.append(len(a) == 2 and all(x['opts'] == ['acoustic bass guitar', 'double bass', 'bass'] and not x['sugg'] for x in a) and not errs)
                else:
                    results.append(not a and 'acoustic bass guitar [acoustic bass]' in att and not errs)
                ctx.close()
    finally:
        H.discogs_release = orig
        H.ENTRIES_VIEW = view0
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_dglwords3271():
    """Credits Importer 3.271.0 (collected item Z-DGLWORDS2, rule S710): the lineup of case dglineup3130 with track credits on tracks 2, 3 and 4 (track 4:
    Guitar Guy only) – Bass Man plays on 1, 2 (fewer than the two left out), Drum Guy on 1, 3.
    A) "Bass Man: tracks 1, 2" and "Drum Guy: tracks 1, 3" (not "all tracks except …"); the first answer "Keep as proposed (recommended)" with its line.
    B) S710 off: "all tracks except 3, 4", "More precise everywhere", "Per track", "The lineup's" (since 3.364.0 with what S468 did)."""
    orig = H.discogs_release
    ex = lambda name, role, i, anv='': {'name': name, 'anv': anv, 'role': role, 'tracks': '', 'id': i, 'join': ''}

    def rel():
        d = orig()
        d['extraartists'] = [ex('Bass Man', 'Bass', 3001), ex('Guitar Guy', 'Guitar', 3002), ex('Drum Guy', 'Drums', 3004)]
        d['companies'] = []
        d['notes'] = ''
        for k, t in enumerate(d['tracklist']):
            t['extraartists'] = ([ex('Bass Man', 'Bass', 3001, 'B.Man'), ex('Guitar Guy', 'Acoustic Guitar', 3002)] if k == 1
                                 else [ex('Guitar Guy', 'Guitar', 3002), ex('Drum Guy', 'Drums', 3004, 'D.Guy')] if k == 2
                                 else [ex('Guitar Guy', 'Guitar', 3002)] if k == 3 else [])
        return d
    BOX = """(() => { const b = document.querySelector('[data-el=dglineup]'); return b ? { lines: [...b.querySelectorAll('.dci-dgl-list li')].map(l => l.textContent.replace(/\\s+/g, ' ').trim()),
      opts: [...b.querySelectorAll('[data-act=dgl-pick]')].map(x => (x.closest('li') || x).textContent.replace(/\\s+/g, ' ').trim()) } : null; })()"""
    results = []
    H.discogs_release = rel
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            for off in (False, True):
                H.RULES_OFF = ['S710'] if off else []
                try:
                    ctx = H.new_context(b)
                    pg, errs = H.open_mb_edit(ctx, companion=False)
                    pg.on('dialog', lambda d: d.accept())
                    pg.wait_for_selector('#dci-open', timeout=20000)
                    H.open_dashboard(pg)
                    H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
                    H.settle(pg, 1500)
                    box = pg.evaluate(BOX)
                finally:
                    H.RULES_OFF = []
                print('B) aus:' if off else 'A)', box, errs)
                if off:
                    results.append(bool(box) and any(l.startswith('Bass Man: all tracks except') for l in box['lines']) and box['opts'] == ['More precise everywhere', 'Per track', "The lineup's"])  # ([3.364.0] S468's part of S710 off too)
                else:
                    results.append(bool(box) and 'Bass Man: tracks 1, 2' in box['lines'] and 'Drum Guy: tracks 1, 3' in box['lines']
                                   and box['opts'][0] == 'Keep as proposed (recommended) the list above: everyone on the tracks shown, the other credits of the tracks stay' and not errs)
                ctx.close()
            b.close()
    finally:
        H.discogs_release = orig
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_rcupdate3272():
    """Credits Importer 3.272.0 (collected item Z-RCUPDATE; rule S713): MusicBrainz has Bass Guy with the double bass on all four recordings, credited
    "contrabass" and his name credited "B. Guy"; Discogs names him "Bassie G." with "Upright Bass" (W001: double bass credited "upright bass").
    His row is on Skip since the import (MusicBrainz has it on all tracks): looked at for its credits all the same, one line for the four recordings.
    A) At the entry "Written otherwise than in MusicBrainz": "double bass: MusicBrainz “contrabass”, the source “upright bass” · the name: MusicBrainz
       “B. Guy”, the source “Bassie G.”" with "Take" and "Keep"; a question one may answer. "Take": "✓ changed at “Stage”"; "Stage" changes the four
       relationships of MusicBrainz (credited "upright bass", "Bassie G."), the edit note says so.
    B) "Keep": the box goes, nothing changed at "Stage".
    C) S713 off: no box."""
    import copy
    import json
    orig = H.discogs_release
    extra0 = copy.deepcopy(H.MB_EXTRA)
    H.ARTISTS[3336] = (H.uid('dddddddd', 3336), 'Bass Guy')
    rel_ = {'target-type': 'artist', 'type': 'instrument', 'type-id': H.LTS[148]['gid'], 'attributes': ['double bass'], 'attribute-values': {},
            'attribute-credits': {'double bass': 'contrabass'}, 'target-credit': 'B. Guy', 'artist': {'id': H.ARTISTS[3336][0], 'name': 'Bass Guy'}, 'begin': '', 'end': ''}
    for rec in H.REC:
        H.MB_EXTRA[rec] = H.MB_EXTRA.get(rec, []) + [dict(rel_)]

    def rel():
        d = orig()
        d['extraartists'] = [{'name': 'Bass Guy', 'anv': 'Bassie G.', 'role': 'Upright Bass', 'tracks': '', 'id': 3336, 'join': ''}]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    BOX = """(() => { const b = document.querySelector('#dci-overlay [data-el=rcupd]'); return b ? [...b.querySelectorAll('li')].map(l => l.textContent.replace(/\\s+/g, ' ').trim()) : null; })()"""
    NOTE = "(document.querySelector('#edit-note-text, textarea[name$=edit_note]') || {}).value || ''"
    FILLED = "[...document.querySelectorAll('#dci-log li')].filter(li => /Bass Guy/.test(li.textContent) && /credit/i.test(li.textContent)).length"
    results = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            for mode in ('take', 'keep', 'off'):
                H.RULES_OFF = ['S713'] if mode == 'off' else []
                try:
                    ctx = H.new_context(b)
                    pg, errs = H.open_mb_edit(ctx, companion=False)
                finally:
                    H.RULES_OFF = []
                pg.on('dialog', lambda d: d.accept())
                pg.wait_for_selector('#dci-open', timeout=20000)
                H.open_dashboard(pg)
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
                H.wait_still(pg, "document.body.innerHTML", 10, 400)
                box = pg.evaluate(BOX)
                if mode == 'off':
                    print('C) aus:', box)
                    results.append(box is None and not errs)
                    ctx.close()
                    continue
                # (3.289.0, S754) the box is a question of the entry's list (may)
                rc_task = pg.evaluate("(() => { const t = document.querySelector('#dci-overlay [data-el=rcupd]').closest('.dci-task-box'); return t ? t.dataset.task + ' ' + t.className : ''; })()")
                yell = pg.evaluate("(() => { const g = document.querySelector('#dci-overlay [data-el=rcupd]'); const s = g && g.closest('section.dci-group'); const y = s && s.querySelector('.dci-yell-dot'); return y ? y.className : ''; })()")
                # the relationships of MusicBrainz as the relationship editor has them (the test's editor: "existingRels")
                at = {'type': {'gid': H.ATTRS[9102]['gid'], 'id': 9102, 'name': H.ATTRS[9102]['name']}, 'typeID': 9102, 'typeName': H.ATTRS[9102]['name'], 'credited_as': 'contrabass'}
                ex = [{'id': 9400 + k, 'linkTypeID': 148, 'entity0': {'gid': H.ARTISTS[3336][0], 'entityType': 'artist', 'id': 3336, 'name': 'Bass Guy'},
                       'entity1': {'gid': rec, 'entityType': 'recording', 'id': 5001 + k, 'name': 'x'}, 'begin_date': None, 'end_date': None, 'ended': False,
                       'attributes': {'__tree': [at]}, 'entity0_credit': 'B. Guy', 'entity1_credit': '', '_status': 0} for k, rec in enumerate(H.REC)]
                pg.evaluate(f"(() => {{ const re = MB.relationshipEditor; re.state = {{ ...re.state, existingRels: {json.dumps(ex)} }}; }})()")
                pg.click(f"#dci-overlay [data-el=rcupd] [data-act=rc-{mode}]")
                H.settle(pg, 800)
                box2 = pg.evaluate(BOX)
                H.stage(pg)
                H.settle(pg, 1500)
                note, filled = pg.evaluate(NOTE), pg.evaluate(FILLED)
                # what "Stage" changed: the role credit and the credited name of each of MusicBrainz's four relationships
                changed = pg.evaluate("window.__dispatched.filter(a => a.type === 'update-relationship-state' && a.oldRelationshipState && a.oldRelationshipState.id >= 9400 && a.oldRelationshipState.id < 9410).map(a => [a.newRelationshipState.entity0_credit, a.newRelationshipState.attributes.__tree.map(x => x.credited_as).join()])")
                print('   geändert:', changed)
                print('A)' if mode == 'take' else 'B)', box, yell, '\\n  ', box2, '| Log:', filled, '| Notiz:', [l for l in note.split('\\n') if l.startswith('Done')], errs)
                if mode == 'take':
                    results.append(box == ['double bass – double bass: MusicBrainz “contrabass”, the source “upright bass” · the name: MusicBrainz “B. Guy”, the source “Bassie G.” Take the source’s Keep MusicBrainz’s']
                                   and 'dci-yell-dot-can' in yell and rc_task == 'rc dci-task dci-task-can dci-task-box' and bool(box2) and box2[0].endswith('✓ changed at “Stage” ↶') and filled >= 4
                                   and changed == [['Bassie G.', 'upright bass']] * 4
                                   and 'wrote the role credits or credited names of 4 existing relationships as the source does' in note and not errs)
                else:
                    results.append(bool(box) and box2 is None and filled == 0 and not changed and 'as the source does' not in note and not errs)
                ctx.close()
            b.close()
    finally:
        H.discogs_release = orig
        H.MB_EXTRA.clear()
        H.MB_EXTRA.update(extra0)
        H.ARTISTS.pop(3336, None)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_entrytasks3288():
    """Credits Importer 3.288.0 (collected item Z-ENTRYHEADLOOK, step 1; rule S753): what is open at an entry as a list of questions.
    Discogs: "Producer" of No Link (not on MusicBrainz), "Producer [Uncredited]" of Un Cred, "English Translation" and "German
    Translation" of Tr Two (two suggestions to confirm).
    A) No Link: question 1 "Which artist is it?" (must), the field and "Search / Link" inside it. Un Cred: no question for the entry
       (wholly on Skip), question 1 "Take “Producer”?" (must) – below it the reason alone ("… It is on Skip.", not "Take it anyway?"
       a second time), "Take anyway" and "Leave it out". Tr Two: "Confirm all 2 as proposed" in its head.
    B) The head drawn anew in its place with an entry linked: the question is gone, the field's box the same element; not linked
       again: the question is back.
    C) "Leave it out": the question is gone, the row stays on Skip, one must fewer in the footer, "Left out: …" in the log.
    D) "Confirm all 2 as proposed": both suggestions confirmed (green), two may fewer, the button gone.
    E) One suggestion opened again (↺): no button for one alone; both: the button is back. ⚙ Settings → Staging, "“Confirm all as
       proposed” at an entry" off: no such button (kept: dci-entry-confirm = false); on again.
    F) S753 off: no question list, no "Leave it out", no "Confirm all" (the head as until 3.287.0)."""
    import copy
    orig = H.discogs_release
    main0 = H.MAIN
    lts0, attrs0 = copy.deepcopy(H.LTS), copy.deepcopy(H.ATTRS)
    linked0 = copy.deepcopy({k: H.LINKED.get(k) for k in ('link_type', 'link_attribute_type')})
    H.attr(1018, 'translator', 1018)
    H.LTS[24]['attributes']['1018'] = {'min': 0, 'max': None}
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.ARTISTS[3411] = (H.uid('dddddddd', 3411), 'Tr Two')
    H.ARTISTS[3412] = (H.uid('dddddddd', 3412), 'Un Cred')
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1).replace('  function sourceContext() {', '  window.__dci = { updateGroupHeader };\n  function sourceContext() {', 1)

    def rel():
        d = orig()
        d['extraartists'] = [{'name': 'Tr Two', 'anv': '', 'role': 'English Translation', 'tracks': '', 'id': 3411, 'join': ''},
                             {'name': 'Tr Two', 'anv': '', 'role': 'German Translation', 'tracks': '', 'id': 3411, 'join': ''},
                             {'name': 'Un Cred', 'anv': '', 'role': 'Producer [Uncredited]', 'tracks': '', 'id': 3412, 'join': ''},
                             {'name': 'No Link', 'anv': '', 'role': 'Producer', 'tracks': '', 'id': 3413, 'join': ''}]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    FOOT = "[...document.querySelectorAll('[data-el=yell] .dci-yell-c')].map(c => [c.className.replace('dci-yell-c ', ''), c.querySelector('.dci-yell-n').textContent.trim()])"
    SEC = "(name) => [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name)"
    TASKS = """(name) => { const g = (%s)(name); return g ? [...g.querySelectorAll('.dci-task')].map(t => [t.dataset.task, t.className.replace('dci-task ', ''), t.querySelector('.dci-task-n').textContent,
      t.querySelector('.dci-task-q').textContent.trim(), !!t.closest('.dci-ghead'), [...t.querySelectorAll('button')].map(b => b.dataset.act),
      (t.querySelector('[data-el=uncr] > span') || { textContent: '' }).textContent.trim()]) : null; }""" % SEC
    CONF = "(name) => { const b = (%s)(name).querySelector('[data-act=entry-confirm]'); return b ? b.textContent.trim() : null; }" % SEC
    results = []

    def page(p, off=()):
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        H.RULES_OFF = list(off)
        try:
            pg, errs = H.open_mb_edit(ctx, companion=False)
        finally:
            H.RULES_OFF = []
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 300)
        return b, pg, errs
    try:
        with sync_playwright() as p:
            H.ENTRIES_VIEW = 'legacy'
            b, pg, errs = page(p)
            t_nl, t_uc, t_tr = pg.evaluate(TASKS, 'No Link'), pg.evaluate(TASKS, 'Un Cred'), pg.evaluate(TASKS, 'Tr Two')
            c_tr, c_nl, f0 = pg.evaluate(CONF, 'Tr Two'), pg.evaluate(CONF, 'No Link'), pg.evaluate(FOOT)
            print('A)', t_nl, t_uc, t_tr, c_tr, c_nl, f0, errs)
            results.append(len(t_nl) == 1 and t_nl[0][:5] == ['link', 'dci-task-must', '', 'Which artist is it?', True] and 'artist-set' in t_nl[0][5]
                           and len(t_uc) == 1 and t_uc[0][:5] == ['uncr', 'dci-task-must', '', 'Take “Producer”?', False]
                           and t_uc[0][5] == ['uncr-take', 'uncr-leave'] and t_uc[0][6].endswith('It is on Skip.')
                           and t_tr == [] and c_tr == 'Confirm all 2 as proposed' and c_nl is None and not errs)
            # B)
            st = pg.evaluate("""(() => { const a = [...window.__S.artists.values()].find(x => x.name === 'No Link'); const g = document.querySelector(`[data-group="${a.key}"]`);
              const gm = g.querySelector('.dci-gmatch'); const was = [a.mbid, a.status, a.mbName];
              Object.assign(a, { mbid: '11111111-2222-4333-8444-555555555555', status: 'manual', mbName: 'No Link' }); window.__dci.updateGroupHeader(a);
              const one = [g.querySelectorAll('.dci-task').length, g.querySelector('.dci-gmatch') === gm, gm.parentElement.className.includes('dci-ghead')];
              Object.assign(a, { mbid: was[0], status: was[1], mbName: was[2] }); window.__dci.updateGroupHeader(a);
              return [one, g.querySelectorAll('.dci-task').length, g.querySelector('.dci-gmatch') === gm, g.querySelector('.dci-task-q').textContent.trim(), g.querySelector('.dci-task-n').textContent]; })()""")
            print('B)', st)
            results.append(st == [[0, True, True], 1, True, 'Which artist is it?', ''])
            # C)
            pg.evaluate("(name) => (%s)(name).querySelector('[data-act=uncr-leave]').click()" % SEC, 'Un Cred')
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            t2, f1 = pg.evaluate(TASKS, 'Un Cred'), pg.evaluate(FOOT)
            lv = pg.evaluate("window.__S.rows.filter(r => (window.__S.artists.get(r.artistKey) || {}).name === 'Un Cred').map(r => [r.level, !!r.uncrOff])")
            lg = pg.evaluate("[...document.querySelectorAll('#dci-log li')].map(li => li.textContent).filter(x => /Left out/.test(x)).map(x => x.replace(/^\\S+\\s+/, ''))")
            print('C)', t2, f1, lv, lg)
            results.append(t2 == [] and lv == [['skip', False]] and int(f1[0][1].split()[-1]) == int(f0[0][1].split()[-1]) - 1 and len(lg) == 1 and lg[0].endswith('Left out, kept on Skip: Un Cred'))
            # D)
            pg.evaluate("(name) => (%s)(name).querySelector('[data-act=entry-confirm]').click()" % SEC, 'Tr Two')
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            f2, c2 = pg.evaluate(FOOT), pg.evaluate(CONF, 'Tr Two')
            okn = pg.evaluate("(name) => (%s)(name).querySelectorAll('.dci-yell-ok').length" % SEC, 'Tr Two')
            lg2 = pg.evaluate("[...document.querySelectorAll('#dci-log li')].map(li => li.textContent).filter(x => /confirmed as proposed/.test(x)).length")
            print('D)', f2, c2, okn, lg2)
            can = lambda f: int(dict(f).get('dci-yell-c-can', '● 0').split()[-1])  # noqa: E731
            results.append(can(f2) == can(f1) - 2 and c2 is None and okn == 2 and lg2 == 1)
            # E)
            # (one suggestion opened again by itself: no button for one alone; both: the button is back)
            pg.evaluate("(name) => (%s)(name).querySelector('.dci-yell-ctl [data-act=yell-undo]').click()" % SEC, 'Tr Two')
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            c3a = pg.evaluate(CONF, 'Tr Two')
            pg.evaluate("(name) => (%s)(name).querySelector('.dci-yell-ctl [data-act=yell-undo]').click()" % SEC, 'Tr Two')
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            c3 = pg.evaluate(CONF, 'Tr Two')
            H.open_settings(pg, 'staging')
            pg.uncheck('[data-f=entry-confirm]')
            H.settle(pg, 300)
            c4, kept = pg.evaluate(CONF, 'Tr Two'), pg.evaluate("localStorage.getItem('dci-entry-confirm')")
            pg.check('[data-f=entry-confirm]')
            H.settle(pg, 300)
            c5, kept2 = pg.evaluate(CONF, 'Tr Two'), pg.evaluate("localStorage.getItem('dci-entry-confirm')")
            print('E)', c3a, c3, c4, kept, c5, kept2, errs)
            results.append(c3a is None and c3 == 'Confirm all 2 as proposed' and c4 is None and kept == 'false' and c5 == c3 and kept2 is None and not errs)
            b.close()
            # F)
            b, pg, errs = page(p, off=['S753'])
            off = [pg.evaluate("document.querySelectorAll('#dci-overlay .dci-task, #dci-overlay [data-act=uncr-leave], #dci-overlay [data-act=entry-confirm]').length"),
                   pg.evaluate("(name) => !!(%s)(name).querySelector('.dci-ghead > .dci-gmatch [data-act=artist-set]')" % SEC, 'No Link'),
                   pg.evaluate("(name) => ((%s)(name).querySelector('[data-el=uncr] > span') || { textContent: '' }).textContent.trim().slice(-15)" % SEC, 'Un Cred')]
            print('F)', off, errs)
            results.append(off == [0, True, 'Take it anyway?'] and not errs)
            b.close()
    finally:
        H.discogs_release = orig
        H.MAIN = main0
        H.LTS.clear()
        H.LTS.update(lts0)
        H.ATTRS.clear()
        H.ATTRS.update(attrs0)
        for k, v in linked0.items():
            H.LINKED[k] = v
        H.ARTISTS.pop(3411, None)
        H.ARTISTS.pop(3412, None)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def qn_css(v):
    """The number of a question as the stylesheet draws it: its counter, or (3.307.0, S800) the number of the page ("2")."""
    return 'counter(dci-task)' in str(v) or bool(re.fullmatch(r'"\d+"', str(v)))


def case_entryboxes3289():
    """Credits Importer 3.289.0 (collected item Z-ENTRYHEADLOOK, step 2; rule S754): the boxes of an entry as questions of its list, the
    quiet head of an entry on Skip. MusicBrainz's tracks "This Machine", "The Wire", "This Machine (TVAM Remix)"; the text "Mixed and
    Mastered by Frank Jacobsen – SFJ Productions" / "Guitar – Alex Sample".
    A) SFJ Productions (all rows held on Skip): one quiet line "All its rows are on Skip – no MusicBrainz entry needed." with "Assign
       anyway" – no red text, no field; its question "Take these 2 roles …?". TVAM (the remixer of a title, on Skip until his entry
       is linked): the field stays (linking him takes the row), the box of the remix is a question (may) of his list, flat, with its
       own answers. Frank Jacobsen: "Which artist is it?". The numbers are counted by the page (CSS counter).
    B) Frank Jacobsen's rows set to Skip by hand: his head turns quiet; one row taken again: the question is back.
    C) "Assign anyway" at SFJ Productions: the field, with the focus in it.
    D) "Take as remixer" at TVAM: the question of the remix is answered – his head asks "Which artist is it?".
    E) S754 off: no box as a question, no quiet line (the red text and the field), the question of the held rows stays (S753)."""
    rec0, titles0 = list(H.REC), list(H.TITLES)
    lts0 = dict(H.LTS)
    linked0 = H.LINKED.get('link_type')
    main0 = H.MAIN
    H.REC[:] = [H.uid('bbbbbbbb', i) for i in range(1, 4)]
    H.TITLES[:] = ['This Machine', 'The Wire', 'This Machine (TVAM Remix)']
    H.lt(153, '7950be4d-13a3-48e7-906b-5af562e39544', 'remixer', 'artist', 'recording', ())
    H.lt(230, 'bfbdb55a-b857-473a-8f2e-a9c09e45c3f5', 'remix', 'recording', 'recording', ())
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    TEXT = "Mixed and Mastered by Frank Jacobsen – SFJ Productions\nGuitar – Alex Sample"
    SEC = "(name) => [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name)"
    HEAD = """(name) => { const g = (%s)(name); if (!g) return null; const gm = g.querySelector('.dci-gmatch'); const q = gm.querySelector('[data-el=match-quiet]');
      return { look: gm.dataset.look, quiet: q ? q.textContent.trim() : '', open: !!gm.querySelector('[data-act=match-open]'), field: !!gm.querySelector('[data-f=artist-input]'),
        red: !!gm.querySelector('.dci-badge-bad'), tasks: [...g.querySelectorAll('.dci-task')].map(t => [t.dataset.task, t.className.replace('dci-task ', ''),
          (t.querySelector('.dci-task-q, .dci-task-b span') || { textContent: '' }).textContent.trim().slice(0, 40), [...t.querySelectorAll('button')].map(b => b.dataset.act)]) }; }""" % SEC
    results = []

    def page(p, off=()):
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        H.RULES_OFF = list(off)
        try:
            pg, errs = H.open_mb_edit(ctx, companion=False)
        finally:
            H.RULES_OFF = []
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', TEXT)
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        return b, pg, errs
    try:
        with sync_playwright() as p:
            H.ENTRIES_VIEW = 'legacy'
            b, pg, errs = page(p)
            sfj, tv, fj = pg.evaluate(HEAD, 'SFJ Productions'), pg.evaluate(HEAD, 'TVAM'), pg.evaluate(HEAD, 'Frank Jacobsen')
            css = pg.evaluate("""(() => { const t = document.querySelector('#dci-overlay .dci-task'); const n = t.querySelector('.dci-task-n');
              return [getComputedStyle(t).counterIncrement, getComputedStyle(t.closest('section')).counterReset, getComputedStyle(n, '::before').content, n.textContent]; })()""")
            flat = pg.evaluate("(name) => { const x = (%s)(name).querySelector('.dci-task-box [data-el=rmx]'); const cs = x && getComputedStyle(x); return cs ? [cs.backgroundColor, cs.borderTopWidth, cs.paddingTop] : null; }" % SEC, 'TVAM')
            print('A)', sfj, tv, fj, css, flat, errs)
            results.append(sfj['look'] == 'quiet' and sfj['quiet'].startswith('All its rows are on Skip') and sfj['open'] and not sfj['field'] and not sfj['red']
                           and [t[0] for t in sfj['tasks']] == ['uncr'] and sfj['tasks'][0][2].startswith('Take these 2 roles')
                           and tv['look'] == 'plain' and tv['field'] and [t[:2] for t in tv['tasks']] == [['rmx', 'dci-task-can dci-task-box']] and 'rmx-take' in tv['tasks'][0][3]
                           and fj['look'] == 'task' and fj['tasks'][0][0] == 'link' and fj['field']
                           and css[0].startswith('dci-task') and css[1].startswith('dci-task') and qn_css(css[2]) and css[3] == ''
                           and flat == ['rgba(0, 0, 0, 0)', '0px', '0px'] and not errs)
            # B)
            pg.evaluate("(name) => (%s)(name).querySelectorAll('tr.dci-row [data-act=level][data-level=skip]').forEach(b => b.click())" % SEC, 'Frank Jacobsen')
            H.wait_for(pg, "((%s)('Frank Jacobsen').querySelector('.dci-gmatch').dataset.look) === 'quiet'" % SEC, 10)
            b1 = pg.evaluate(HEAD, 'Frank Jacobsen')
            pg.evaluate("(name) => { const b = (%s)(name).querySelector('tr.dci-row [data-act=level]:not([data-level=skip])'); b.click(); }" % SEC, 'Frank Jacobsen')
            H.wait_for(pg, "((%s)('Frank Jacobsen').querySelector('.dci-gmatch').dataset.look) === 'task'" % SEC, 10)
            b2 = pg.evaluate(HEAD, 'Frank Jacobsen')
            print('B)', b1, b2)
            results.append(b1['look'] == 'quiet' and not b1['field'] and b1['tasks'] == [] and b2['look'] == 'task' and b2['field'] and b2['tasks'][0][0] == 'link')
            # C)
            pg.evaluate("(name) => (%s)(name).querySelector('[data-act=match-open]').click()" % SEC, 'SFJ Productions')
            H.settle(pg, 300)
            c1 = pg.evaluate(HEAD, 'SFJ Productions')
            foc = pg.evaluate("(name) => document.activeElement === (%s)(name).querySelector('[data-f=artist-input]')" % SEC, 'SFJ Productions')
            print('C)', c1, foc)
            results.append(c1['look'] == 'plain' and c1['field'] and c1['red'] and foc and [t[0] for t in c1['tasks']] == ['uncr'])
            # D)
            pg.evaluate("(name) => (%s)(name).querySelector('[data-act=rmx-take]').click()" % SEC, 'TVAM')
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            d1 = pg.evaluate(HEAD, 'TVAM')
            print('D)', d1, errs)
            results.append(d1['look'] == 'task' and d1['tasks'][0][0] == 'link' and not any(t[0] == 'rmx' and 'rmx-take' in t[3] for t in d1['tasks']) and not errs)
            b.close()
            # E)
            b, pg, errs = page(p, off=['S754'])
            e1, e2 = pg.evaluate(HEAD, 'SFJ Productions'), pg.evaluate(HEAD, 'TVAM')
            nbox = pg.evaluate("document.querySelectorAll('#dci-overlay .dci-task-box, #dci-overlay [data-act=match-open]').length")
            print('E)', e1, e2, nbox, errs)
            results.append(nbox == 0 and e1['field'] and e1['red'] and not e1['quiet'] and [t[0] for t in e1['tasks']] == ['uncr'] and e2['tasks'] == [] and e2['field'] and not errs)
            b.close()
    finally:
        H.REC[:] = rec0
        H.TITLES[:] = titles0
        H.LTS.clear()
        H.LTS.update(lts0)
        H.LINKED['link_type'] = linked0
        H.MAIN = main0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_rowtasks3290():
    """Credits Importer 3.290.0 (collected item Z-ENTRYHEADLOOK, step 3; rule S755): the questions of the rows with answers to choose are
    questions of the entry's list. A pasted text "Bass, Alto – John Doe" / "Jane Roe: Chaims, Guitar" / "Guitar – Alex Sample".
    A) The entries as lines with chips (the matrix of the entries, compact – the default): John Doe's list below his head – after
       "Which artist is it?" the question of "Bass" (may: which instrument, its answers to click) and of "Alto" (must: viola, alto
       saxophone or alto vocals); Jane Roe's "Chaims" (must: an instrument MusicBrainz does not have). Question and answers are parts
       of their own (the answers below, in the full width); the questions are counted by the page.
    B) "double bass" clicked in the list: the row is double bass, the question leaves the list, the chip of the line follows; "viola"
       for "Alto": the list is gone, a must fewer in the footer – and as many may as before (from 3.295.0 the question of the
       instruments, which comes with his second instrument, is counted).
    C) "chimes" for "Chaims": the row is chimes, credited "chaims"; the question of her guitar stays in the list.
    D) The entries as rows (full view, no matrix): no list – the question stands at its row, numbered there (must: "Alto", may:
       "Bass"); the compact lines without the matrix number theirs too.
    E) S755 off (lines with chips): no list, no number at a question."""
    attrs0 = dict(H.ATTRS)
    linked0 = H.LINKED.get('link_attribute_type')
    main0 = H.MAIN
    for i, n in ((9301, 'bass guitar'), (9302, 'double bass'), (9303, 'acoustic bass guitar'), (9304, 'electric bass guitar'), (9305, 'bass'), (9306, 'chimes'), (9307, 'wind chimes'),
                 (9308, 'viola'), (9309, 'alto saxophone'), (9310, 'other instruments')):
        H.attr(i, n, 14, 14)
    H.attr(9311, 'alto vocals', 3, 3)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    TEXT = "Bass, Alto – John Doe\nJane Roe: Chaims, Guitar\nGuitar – Alex Sample"
    SEC = "(name) => [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name)"
    LIST = """(name) => { const g = (%s)(name); if (!g) return null; return [...g.querySelectorAll('.dci-task')].map(t => [t.dataset.task, t.className.replace('dci-task ', ''), !!t.closest('[data-el=tasks]'),
      (t.querySelector('.dci-ask-q, .dci-task-q') || { textContent: '' }).textContent.trim(), [...t.querySelectorAll('.dci-ask-a button')].map(b => b.textContent.trim())]); }""" % SEC
    ROWS = "(name) => window.__S.rows.filter(r => (window.__S.artists.get(r.artistKey) || {}).name === name).map(r => [r.raw, r.primaryText || '', r.roleCredit || '', r.typeAnswer == null ? null : r.typeAnswer])"
    FOOT = "[...document.querySelectorAll('[data-el=yell] .dci-yell-c')].map(c => [c.className.replace('dci-yell-c ', ''), c.querySelector('.dci-yell-n').textContent.trim()])"
    num = lambda f, k: int(dict(f).get(k, '● 0').split()[-1])  # noqa: E731
    results = []

    def page(p, view, off=()):
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        H.RULES_OFF = list(off)
        try:
            pg, errs = H.open_mb_edit(ctx, companion=False, view=view)
        finally:
            H.RULES_OFF = []
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', TEXT)
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        return b, pg, errs
    try:
        with sync_playwright() as p:
            H.ENTRIES_VIEW = 'matrix'
            b, pg, errs = page(p, 'compact')
            jd, jr, al, f0 = pg.evaluate(LIST, 'John Doe'), pg.evaluate(LIST, 'Jane Roe'), pg.evaluate(LIST, 'Alex Sample'), pg.evaluate(FOOT)
            lay = pg.evaluate("""(name) => { const g = (%s)(name); const t = g.querySelector('[data-el=tasks] .dci-task'); const q = t.querySelector('.dci-ask-q'); const a = t.querySelector('.dci-ask-a');
              return [a.getBoundingClientRect().top >= q.getBoundingClientRect().bottom - 1, getComputedStyle(t).counterIncrement, t.dataset.row === window.__S.rows.find(r => r.raw === 'Bass').id,
                g.querySelectorAll('.dci-taskq').length]; }""" % SEC, 'John Doe')
            print('A)', jd, '\n  ', jr, '\n  ', al, f0, lay, errs)
            jl = [t for t in jr if t[2]]  # (the tasks of the list; from 3.291.0 her two instruments are a question of a box too)
            results.append(len(jd) == 3 and jd[0][0] == 'link' and jd[1][:3] == ['i', 'dci-task-can dci-task-row', True] and 'Which instrument is it?' in jd[1][3]
                           and jd[1][4][:1] == ['bass'] and 'double bass' in jd[1][4]
                           and jd[2][:3] == ['q', 'dci-task-must dci-task-row', True] and jd[2][3].startswith('“Alto”: viola') and jd[2][4] == ['viola', 'alto saxophone', 'alto vocals']
                           and [t[0] for t in jr if t[2]] == ['g', 'i'] and jl[0][1] == 'dci-task-must dci-task-row' and 'Chaims' in jl[0][3] and 'chimes' in jl[0][4]
                           and [t[0] for t in al] == ['link', 'i'] and lay[0] and lay[1].startswith('dci-task') and lay[2] and lay[3] == 0 and not errs)
            # B)
            pg.evaluate("(name) => [...(%s)(name).querySelectorAll('[data-el=tasks] [data-act=instr-pick]')].find(b => b.dataset.instr === 'double bass').click()" % SEC, 'John Doe')
            H.wait_for(pg, "((%s)('John Doe').querySelectorAll('[data-el=tasks] .dci-task').length) === 1" % SEC, 10)
            b1, r1 = pg.evaluate(LIST, 'John Doe'), pg.evaluate(ROWS, 'John Doe')
            chip1 = pg.evaluate("(name) => [...(%s)(name).querySelectorAll('.dci-em-chip')].map(c => c.textContent.replace(/\\s+/g, ' ').trim())" % SEC, 'John Doe')
            pg.evaluate("(name) => [...(%s)(name).querySelectorAll('[data-el=tasks] [data-act=type-pick]')].find(b => b.textContent.trim() === 'viola').click()" % SEC, 'John Doe')
            H.wait_for(pg, "!((%s)('John Doe').querySelector('[data-el=tasks]'))" % SEC, 10)
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            b2, r2, f1 = pg.evaluate(LIST, 'John Doe'), pg.evaluate(ROWS, 'John Doe'), pg.evaluate(FOOT)
            print('B)', b1, r1, chip1, '\n  ', b2, r2, f1, errs)
            results.append([t[0] for t in b1] == ['link', 'q'] and ['Bass', 'double bass', 'bass', None] in [x[:4] for x in r1] and not any(c.startswith('? bass') for c in chip1)
                           and not any(t[2] for t in b2) and any(x[0] == 'Alto' and x[3] == 0 for x in r2)
                           and num(f1, 'dci-yell-c-must') == num(f0, 'dci-yell-c-must') - 1 and num(f1, 'dci-yell-c-can') == num(f0, 'dci-yell-c-can') and not errs)
            # C)
            pg.evaluate("(name) => [...(%s)(name).querySelectorAll('[data-el=tasks] [data-act=instr-pick]')].find(b => b.dataset.instr === 'chimes').click()" % SEC, 'Jane Roe')
            H.wait_for(pg, "!((%s)('Jane Roe').querySelector('[data-el=tasks] [data-task=g]'))" % SEC, 10)
            c1, rc = pg.evaluate(LIST, 'Jane Roe'), pg.evaluate(ROWS, 'Jane Roe')
            print('C)', c1, rc, errs)
            # (from 3.291.0 the words written small – "Chaims → chaims" – are a question of the list too)
            results.append('g' not in [t[0] for t in c1] and 'i' in [t[0] for t in c1] and ['Chaims', 'chimes', 'chaims', None] in rc and not errs)
            b.close()
            # D)
            H.ENTRIES_VIEW = 'legacy'
            b, pg, errs = page(p, 'full')
            d = pg.evaluate("""(name) => { const g = (%s)(name); return [!!document.querySelector('#dci-overlay [data-el=tasks]'),
              [...g.querySelectorAll('tr.dci-row .dci-bass-ask')].map(x => [x.className.replace('dci-bass-ask', '').trim(), getComputedStyle(x, '::before').content, getComputedStyle(x).counterIncrement])]; }""" % SEC, 'John Doe')
            b.close()
            b, pg, errs2 = page(p, 'compact')
            d2 = pg.evaluate("(name) => [...(%s)(name).querySelectorAll('.dci-cl-askq')].map(x => [x.classList.contains('dci-taskq'), getComputedStyle(x, '::before').content])" % SEC, 'John Doe')
            print('D)', d, d2, errs, errs2)
            results.append(d[0] is False and sorted(x[0] for x in d[1]) == ['dci-taskq dci-taskq-can', 'dci-type-ask dci-taskq dci-taskq-must'] and all(qn_css(x[1]) and x[2].startswith('dci-task') for x in d[1]) and len({x[1] for x in d[1]}) == len(d[1])
                           and len(d2) == 2 and all(x[0] and qn_css(x[1]) for x in d2) and not errs and not errs2)
            b.close()
            # E)
            H.ENTRIES_VIEW = 'matrix'
            b, pg, errs = page(p, 'compact', off=['S755'])
            e = pg.evaluate("[document.querySelectorAll('#dci-overlay [data-el=tasks], #dci-overlay .dci-taskq, #dci-overlay .dci-ask-q').length, [...document.querySelectorAll('#dci-overlay .dci-em-chip')].filter(c => /^\\?/.test(c.textContent.trim())).length]")
            print('E)', e, errs)
            results.append(e[0] == 0 and e[1] >= 3 and not errs)
            b.close()
    finally:
        H.ENTRIES_VIEW = 'legacy'
        H.ATTRS.clear()
        H.ATTRS.update(attrs0)
        H.LINKED['link_attribute_type'] = linked0
        H.MAIN = main0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_rowsugg3291():
    """Credits Importer 3.291.0 (collected item Z-ENTRYHEADLOOK, step 4; rule S756): the ✓ / ✕ suggestions of the rows and the suggestion
    of the instruments are questions of the entry's list. Discogs: "English Translation" (Tr Eng: taken as liner notes, a suggestion),
    "Guitar [Gretsch Duo Jet]" (Les Guy: "Duo Jet" written small in the role credit), "Soprano Saxophone, Flute" (Sax Two: two instruments
    without tracks).
    A) Compact lines with chips: Tr Eng's list has the question of the translation (may) with ✓ / ✕ in it; Les Guy's the words written
       small with ✓ / ✕ beside them; Sax Two's box "2 instruments, no tracks given …" is a question (may) with its two answers. "Confirm
       all" is not offered for one suggestion alone.
    B) ✓ at Tr Eng's question: it leaves the list, one may fewer in the footer; "keep “Duo Jet”" in Les Guy's list: the role credit
       is "Gretsch Duo Jet", the question leaves the list.
    C) "Keep them on the tracks" at Sax Two: the question is gone.
    D) Rows (full view, no matrix): no list – the translation and the words written small are numbered at their rows (may).
    E) S756 off (compact lines with chips): none of the three in a list, no number; the question of "Bass" (S755) stays listed."""
    import copy
    orig = H.discogs_release
    main0 = H.MAIN
    lts0, attrs0 = copy.deepcopy(H.LTS), copy.deepcopy(H.ATTRS)
    linked0 = copy.deepcopy({k: H.LINKED.get(k) for k in ('link_type', 'link_attribute_type')})
    for i, n in ((9131, 'soprano saxophone'), (9142, 'flute')):
        H.attr(i, n, 14, 14)
    H.attr(1018, 'translator', 1018)
    H.LTS[24]['attributes']['1018'] = {'min': 0, 'max': None}
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    CR = [('Tr Eng', 'English Translation', 3392), ('Les Guy', 'Guitar [Gretsch Duo Jet]', 3396), ('Sax Two', 'Soprano Saxophone, Flute', 3394), ('Bass Guy', 'Bass', 3393)]
    for n, _r, i in CR:
        H.ARTISTS[i] = (H.uid('dddddddd', i), n)
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)

    def rel():
        d = orig()
        d['extraartists'] = [{'name': n, 'anv': '', 'role': r, 'tracks': '', 'id': i, 'join': ''} for n, r, i in CR]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    SEC = "(name) => [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name)"
    LIST = """(name) => { const g = (%s)(name); if (!g) return null; return [...g.querySelectorAll('.dci-task')].map(t => [t.dataset.task, t.className.replace('dci-task ', ''), !!t.closest('[data-el=tasks]'),
      t.querySelector('.dci-task-b').textContent.replace(/\\s+/g, ' ').trim().slice(0, 70), [...t.querySelectorAll('button')].map(b => b.dataset.act)]); }""" % SEC
    FOOT = "[...document.querySelectorAll('[data-el=yell] .dci-yell-c')].map(c => [c.className.replace('dci-yell-c ', ''), c.querySelector('.dci-yell-n').textContent.trim()])"
    CONF = "[...document.querySelectorAll('#dci-overlay [data-act=entry-confirm]')].length"
    num = lambda f, k: int(dict(f).get(k, '● 0').split()[-1])  # noqa: E731
    results = []

    def page(p, view, off=()):
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        H.RULES_OFF = list(off)
        try:
            pg, errs = H.open_mb_edit(ctx, companion=False, view=view)
        finally:
            H.RULES_OFF = []
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        return b, pg, errs
    try:
        with sync_playwright() as p:
            H.ENTRIES_VIEW = 'matrix'
            b, pg, errs = page(p, 'compact')
            te, lg, sx, f0, cf = pg.evaluate(LIST, 'Tr Eng'), pg.evaluate(LIST, 'Les Guy'), pg.evaluate(LIST, 'Sax Two'), pg.evaluate(FOOT), pg.evaluate(CONF)
            print('A)', te, '\n  ', lg, '\n  ', sx, f0, cf, errs)
            results.append(len(te) == 1 and te[0][:3] == ['p', 'dci-task-can dci-task-row', True] and 'yell-ok' in te[0][4] and 'yell-no' in te[0][4]
                           and len(lg) == 1 and lg[0][:3] == ['case', 'dci-task-can dci-task-row', True] and 'Duo Jet' in lg[0][3] and 'case-keep' in lg[0][4] and 'yell-ok' in lg[0][4]
                           and len(sx) == 1 and sx[0][:3] == ['insts', 'dci-task-can dci-task-box', False] and '2 instruments, no tracks given' in sx[0][3] and sx[0][4] == ['insts-set', 'insts-no']
                           and cf == 0 and not errs)
            # B)
            pg.evaluate("(name) => (%s)(name).querySelector('[data-el=tasks] [data-act=yell-ok]').click()" % SEC, 'Tr Eng')
            H.wait_for(pg, "!((%s)('Tr Eng').querySelector('[data-el=tasks]'))" % SEC, 10)
            f1 = pg.evaluate(FOOT)
            pg.evaluate("(name) => (%s)(name).querySelector('[data-el=tasks] [data-act=case-keep]').click()" % SEC, 'Les Guy')
            H.wait_for(pg, "!((%s)('Les Guy').querySelector('[data-el=tasks]'))" % SEC, 10)
            rc = pg.evaluate("window.__S.rows.filter(r => (window.__S.artists.get(r.artistKey) || {}).name === 'Les Guy').map(r => r.roleCredit)")
            print('B)', f1, rc, errs)
            results.append(num(f1, 'dci-yell-c-can') == num(f0, 'dci-yell-c-can') - 1 and rc == ['Gretsch Duo Jet'] and not errs)
            # C)
            pg.evaluate("(name) => (%s)(name).querySelector('[data-act=insts-no]').click()" % SEC, 'Sax Two')
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            c1 = pg.evaluate(LIST, 'Sax Two')
            print('C)', c1, errs)
            results.append(c1 == [] and not errs)
            b.close()
            # D)
            H.ENTRIES_VIEW = 'legacy'
            b, pg, errs = page(p, 'full')
            d = pg.evaluate("""[!!document.querySelector('#dci-overlay [data-el=tasks]'),
              [...document.querySelectorAll('#dci-overlay tr.dci-row .dci-taskq')].map(x => [x.className.replace(/dci-(sub|bass-ask|yell-\\w+)\\s*/g, '').trim(), getComputedStyle(x, '::before').content])]""")
            print('D)', d, errs)
            results.append(d[0] is False and sorted(x[0] for x in d[1]) == ['dci-case-note dci-taskq dci-taskq-can', 'dci-taskq dci-taskq-can', 'dci-type-ask dci-type-preset dci-taskq dci-taskq-can']
                           and all(qn_css(x[1]) for x in d[1]) and not errs)
            b.close()
            # E)
            H.ENTRIES_VIEW = 'matrix'
            b, pg, errs = page(p, 'compact', off=['S756'])
            e = [pg.evaluate(LIST, n) for n in ('Tr Eng', 'Les Guy', 'Sax Two', 'Bass Guy')]
            print('E)', e, errs)
            results.append(e[0] == [] and e[1] == [] and e[2] == [] and [t[0] for t in e[3]] == ['i'] and not errs)
            b.close()
    finally:
        H.ENTRIES_VIEW = 'legacy'
        H.discogs_release = orig
        H.MAIN = main0
        H.LTS.clear()
        H.LTS.update(lts0)
        H.ATTRS.clear()
        H.ATTRS.update(attrs0)
        for k, v in linked0.items():
            H.LINKED[k] = v
        for _n, _r, i in CR:
            H.ARTISTS.pop(i, None)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_tasksquiet3292():
    """Credits Importer 3.292.0 (collected item Z-ENTRYHEADLOOK, step 5; rule S757): the questions of an entry as one quiet list. A pasted
    text "Bass, Alto – John Doe" / "Guitar – Alex Sample", the entries as compact lines with chips.
    A) A question of the list has no frame of its own (the number carries the colour): the field of "Which artist is it?" is marked
       (counted) but drawn without the orange frame.
    B) "● n" (must) in the footer: the whole question is in view and flashes – "Which artist is it?" first, then the question of
       "Alto" in the list (not the chip of its line).
    C) John Doe's questions answered ("double bass", "viola") and his entry linked: no "●" at his head – a green ✓ "All questions of
       this entry are answered"; Alex Sample (open) has none.
    D) S757 off: the frames as before, no ✓ at the head."""
    attrs0 = dict(H.ATTRS)
    linked0 = H.LINKED.get('link_attribute_type')
    main0 = H.MAIN
    for i, n in ((9301, 'bass guitar'), (9302, 'double bass'), (9305, 'bass'), (9308, 'viola'), (9309, 'alto saxophone')):
        H.attr(i, n, 14, 14)
    H.attr(9311, 'alto vocals', 3, 3)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1).replace('  function sourceContext() {', '  window.__dci = { updateGroupHeader, yellSoon };\n  function sourceContext() {', 1)
    TEXT = "Bass, Alto – John Doe\nGuitar – Alex Sample"
    SEC = "(name) => [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name)"
    MARKS = """(name) => { const g = (%s)(name); return [...g.querySelectorAll('.dci-task .dci-yell-must, .dci-task .dci-yell-can')].map(x => [x.className.match(/dci-yell-(must|can)/)[0], getComputedStyle(x).boxShadow]); }""" % SEC
    DOTS = "(name) => { const g = (%s)(name); const d = g.querySelector('.dci-yell-dots'); return d ? [...d.children].map(x => [x.className.replace('dci-yell-dot ', ''), x.textContent.trim(), x.title]) : []; }" % SEC
    results = []

    def page(p, off=()):
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        H.RULES_OFF = list(off)
        try:
            pg, errs = H.open_mb_edit(ctx, companion=False, view='compact')
        finally:
            H.RULES_OFF = []
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', TEXT)
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        return b, pg, errs

    def answer(pg):
        pg.evaluate("(name) => [...(%s)(name).querySelectorAll('[data-el=tasks] [data-act=instr-pick]')].find(b => b.dataset.instr === 'double bass').click()" % SEC, 'John Doe')
        H.wait_for(pg, "!((%s)('John Doe').querySelector('[data-el=tasks] [data-task=i]'))" % SEC, 10)
        pg.evaluate("(name) => [...(%s)(name).querySelectorAll('[data-el=tasks] [data-act=type-pick]')].find(b => b.textContent.trim() === 'viola').click()" % SEC, 'John Doe')
        H.wait_for(pg, "!((%s)('John Doe').querySelector('[data-el=tasks] [data-task=q]'))" % SEC, 10)
        pg.evaluate("(name) => { const b = (%s)(name).querySelector('[data-act=insts-no]'); if (b) b.click(); }" % SEC, 'John Doe')
        pg.evaluate("""(() => { const a = [...window.__S.artists.values()].find(x => x.name === 'John Doe'); Object.assign(a, { mbid: '11111111-2222-4333-8444-555555555555', status: 'manual', mbName: 'John Doe' });
          window.__dci.updateGroupHeader(a); window.__dci.yellSoon(); })()""")
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
    try:
        with sync_playwright() as p:
            H.ENTRIES_VIEW = 'matrix'
            b, pg, errs = page(p)
            m = pg.evaluate(MARKS, 'John Doe')
            print('A)', m, errs)
            results.append(len(m) >= 1 and all(x[1] == 'none' for x in m) and any(x[0] == 'dci-yell-must' for x in m) and not errs)
            # B)
            pg.click('[data-el=yell] .dci-yell-c-must [data-act=yell-next], [data-el=yell] .dci-yell-c-must .dci-yell-n')
            H.settle(pg, 400)
            fl = pg.evaluate("[...document.querySelectorAll('#dci-overlay .dci-flash')].map(x => [x.classList.contains('dci-task'), x.dataset.task || '', (() => { const r = x.getBoundingClientRect(); return r.top >= 0 && r.bottom <= innerHeight; })()])")
            pg.click('[data-el=yell] .dci-yell-c-must [data-act=yell-next], [data-el=yell] .dci-yell-c-must .dci-yell-n')
            H.settle(pg, 400)
            fl2 = pg.evaluate("[...document.querySelectorAll('#dci-overlay .dci-flash')].map(x => [x.classList.contains('dci-task-row'), x.dataset.task || '', !!x.closest('[data-el=tasks]')])")
            print('B)', fl, fl2)
            results.append(len(fl) == 1 and fl[0][0] and fl[0][1] == 'link' and fl[0][2] and [True, 'q', True] in fl2)
            # C)
            answer(pg)
            dj, da = pg.evaluate(DOTS, 'John Doe'), pg.evaluate(DOTS, 'Alex Sample')
            print('C)', dj, da, errs)
            results.append(dj == [['dci-yell-dot-done', '✓', 'All questions of this entry are answered']] and bool(da) and not any('done' in x[0] for x in da) and not errs)
            b.close()
            # D)
            b, pg, errs = page(p, off=['S757'])
            m2 = pg.evaluate(MARKS, 'John Doe')
            answer(pg)
            d2 = pg.evaluate(DOTS, 'John Doe')
            print('D)', m2, d2, errs)
            results.append(len(m2) >= 1 and all(x[1] != 'none' for x in m2) and d2 == [] and not errs)
            b.close()
    finally:
        H.ENTRIES_VIEW = 'legacy'
        H.ATTRS.clear()
        H.ATTRS.update(attrs0)
        H.LINKED['link_attribute_type'] = linked0
        H.MAIN = main0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_headtwo3295():
    """Credits Importer 3.295.0 (collected item Z-ENTRYHEADLOOK2, part 1; rule S762): the head of an entry in two lines, its questions a
    card. Discogs: Sax Two "Soprano Saxophone, Flute" (linked; two instruments without tracks), Bass Guy "Bass" (linked), No Link
    "Guitar" (not in MusicBrainz). The entries as compact lines with chips.
    A) Sax Two: the MusicBrainz entry is line 2 – below the name, across the whole width, with "linked …", the name and "change"; "by
       event | by role" and "Skip" stand in line 1; the head says "1 to confirm"; the question of the instruments has no light bulb and
       the switch "Instruments: …" is not drawn while it is open – what "on the release" would enter stands below the question.
    B) No Link: no line 2 – the field is inside the question "Which artist is it?"; the head says "1 to answer · 1 to confirm" (its
       guitar may be asked about).
    C) Bass Guy answers "double bass" in the card: a green line "✓ 1 answered: “Bass” → double bass" with "Show"; a ✓ at the head.
       "Show": the question once more, "double bass" marked; "bass guitar" chosen there: the line says so; "Hide": the question is gone.
    D) Sax Two "Keep them on the tracks": "instruments → kept on the tracks" and the switch "Instruments: …" below. "Show" – "Put them
       on the release": "instruments → on the release level".
    E) The automatic row: with the instruments on the release and the soprano saxophone ticked on the recordings too (wide matrix), the
       compact entry lists the question of the automatic row with ✓ / ✕; ✓: it leaves the list, "automatic row → confirmed".
    F) The full view: the same head (line 2 below the name).
    G) S762 off: no second line, nothing counted at the head (the instruments' question is not counted), the light bulb, no green line."""
    import copy
    orig = H.discogs_release
    main0 = H.MAIN
    view0 = H.ENTRIES_VIEW
    lts0, attrs0 = copy.deepcopy(H.LTS), copy.deepcopy(H.ATTRS)
    linked0 = copy.deepcopy({k: H.LINKED.get(k) for k in ('link_type', 'link_attribute_type')})
    artists0 = dict(H.ARTISTS)
    for i, n in ((9131, 'soprano saxophone'), (9142, 'flute'), (9301, 'bass guitar')):
        H.attr(i, n, 14, 14)
    H.lt(44, H.uid('1aaa0000', 44), 'instrument', 'artist', 'release', (14, 1, 194, 596))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    CR = [('Sax Two', 'Soprano Saxophone, Flute', 3394), ('Bass Guy', 'Bass', 3393), ('No Link', 'Guitar', 3398)]
    for n, _r, i in CR[:2]:
        H.ARTISTS[i] = (H.uid('dddddddd', i), n)
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)

    def rel():
        d = orig()
        d['extraartists'] = [{'name': n, 'anv': '', 'role': r, 'tracks': '', 'id': i, 'join': ''} for n, r, i in CR]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    SEC = "(name) => [...document.querySelectorAll('section.dci-group')].find(x => (x.querySelector('.dci-gname strong') || {}).textContent.trim() === name)"
    HEAD = """(name) => { const g = (%s)(name); const h = g.querySelector('.dci-ghead'); const gm = g.querySelector('.dci-gmatch'); const nm = h.querySelector('.dci-gname').getBoundingClientRect();
      const r = gm.getBoundingClientRect(); const hr = h.querySelector('.dci-ghead-r').getBoundingClientRect(); const hb = h.getBoundingClientRect();
      return { h2: g.classList.contains('dci-h2'), direct: gm.parentElement === h, inTask: !!gm.closest('.dci-task[data-task=link]'), below: r.top >= nm.bottom - 1, wide: Math.round(r.width) >= Math.round(hb.width) - 2,
        rLine1: hr.top < nm.bottom && hr.bottom > nm.top, text: gm.innerText.replace(/\\s+/g, ' ').trim(), change: !!gm.querySelector('[data-act=artist-edit]'),
        dots: [...g.querySelectorAll('.dci-yell-dots > *')].map(x => x.textContent.trim()), box: (g.querySelector('.dci-insts-sugg') || { innerText: '' }).innerText.replace(/\\s+/g, ' ').trim(),
        seg: !!g.querySelector('.dci-insts-seg'), green: (g.querySelector('[data-el=answered]') || { innerText: '' }).innerText.replace(/\\s+/g, ' ').trim(),
        again: [...g.querySelectorAll('.dci-task-again')].map(t => [t.dataset.task, [...t.querySelectorAll('[aria-pressed=true]')].map(b => b.textContent.trim())]),
        list: [...g.querySelectorAll('[data-el=tasks] .dci-task')].map(t => t.dataset.task) }; }""" % SEC
    CLICK = "([name, sel, text]) => { const b = [...(%s)(name).querySelectorAll(sel)].find(x => !text || x.textContent.trim() === text); if (b) b.click(); return !!b; }" % SEC
    TICK = """([name, line]) => { const g = (%s)(name); const nm = (tr) => { const p = tr.querySelector('[data-f=em-primary]'); if (p && p.value) return p.value;
      const r = tr.querySelector('.dci-em-role'); return !r ? '' : r.tagName === 'SELECT' ? (r.selectedOptions[0] || {}).text || '' : r.textContent; };
      const tr = [...g.querySelectorAll('tr.dci-em-line')].find(tr => nm(tr) === line); if (!tr) return null;
      const c = [...tr.querySelectorAll('td.dci-em-c-ev input')].find(x => !x.checked && !x.disabled); if (c) c.click(); return !!c; }""" % SEC
    results = []

    def page(p, view='compact', off=()):
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        H.RULES_OFF = list(off)
        try:
            pg, errs = H.open_mb_edit(ctx, companion=False, view=view)
        finally:
            H.RULES_OFF = []
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        return b, pg, errs

    def still(pg):
        H.wait_still(pg, "document.body.innerHTML", 10, 300)
    try:
        H.ENTRIES_VIEW = 'matrix'
        with sync_playwright() as p:
            b, pg, errs = page(p)
            a = pg.evaluate(HEAD, 'Sax Two')
            print('A)', a, errs)
            results.append(a['h2'] and a['direct'] and a['below'] and a['wide'] and a['rLine1'] and a['change'] and 'Sax Two' in a['text'] and 'Discogs' in a['text']
                           and a['dots'] == ['1 to confirm'] and a['box'].startswith('2 instruments, no tracks given') and 'would be: release level – soprano saxophone, flute' in a['box']
                           and not a['seg'] and not a['green'] and not errs)
            nl = pg.evaluate(HEAD, 'No Link')
            print('B)', nl)
            results.append(nl['h2'] and nl['inTask'] and not nl['direct'] and nl['dots'] == ['1 to answer', '1 to confirm'])
            # C)
            ok = pg.evaluate(CLICK, ['Bass Guy', '[data-el=tasks] [data-act=instr-pick]', 'double bass'])
            H.wait_for(pg, "!!((%s)('Bass Guy').querySelector('[data-el=answered]'))" % SEC, 15)
            still(pg)
            c1 = pg.evaluate(HEAD, 'Bass Guy')
            print('C1)', ok, c1['green'], c1['dots'], c1['list'])
            results.append(ok and c1['green'] == '✓ 1 answered: “Bass” → double bass Show' and c1['dots'] == ['✓'] and not c1['list'])
            pg.evaluate(CLICK, ['Bass Guy', '[data-act=answers-show]', ''])
            H.wait_for(pg, "!!((%s)('Bass Guy').querySelector('.dci-task-again'))" % SEC, 15)
            still(pg)
            c2 = pg.evaluate(HEAD, 'Bass Guy')
            ok2 = pg.evaluate(CLICK, ['Bass Guy', '.dci-task-again [data-act=instr-pick]', 'bass guitar'])
            H.wait_for(pg, "/bass guitar/.test(((%s)('Bass Guy').querySelector('[data-el=answered]') || {}).innerText || '')" % SEC, 15)
            still(pg)
            c3 = pg.evaluate(HEAD, 'Bass Guy')
            pg.evaluate(CLICK, ['Bass Guy', '[data-act=answers-show]', ''])
            H.wait_for(pg, "!((%s)('Bass Guy').querySelector('.dci-task-again'))" % SEC, 15)
            still(pg)
            c4 = pg.evaluate(HEAD, 'Bass Guy')
            print('C2)', c2['again'], c2['green'], '|', ok2, c3['green'], c3['again'], '|', c4['green'], c4['again'], c4['dots'])
            results.append(c2['again'] == [['i', ['double bass']]] and c2['green'].endswith('Hide') and ok2 and c3['green'] == '✓ 1 answered: “Bass” → bass guitar Hide'
                           and c3['again'] == [['i', ['bass guitar']]] and c4['green'] == '✓ 1 answered: “Bass” → bass guitar Show' and not c4['again'] and c4['dots'] == ['✓'])
            # D)
            pg.evaluate(CLICK, ['Sax Two', '[data-act=insts-no]', ''])
            H.wait_for(pg, "!!((%s)('Sax Two').querySelector('[data-el=answered]'))" % SEC, 15)
            still(pg)
            d1 = pg.evaluate(HEAD, 'Sax Two')
            pg.evaluate(CLICK, ['Sax Two', '[data-act=answers-show]', ''])
            H.wait_for(pg, "!!((%s)('Sax Two').querySelector('.dci-insts-sugg'))" % SEC, 15)
            still(pg)
            d2 = pg.evaluate(HEAD, 'Sax Two')
            pg.evaluate(CLICK, ['Sax Two', '.dci-insts-sugg [data-act=insts-set]', ''])
            H.wait_for(pg, "/on the release/.test(((%s)('Sax Two').querySelector('[data-el=answered]') || {}).innerText || '')" % SEC, 15)
            still(pg)
            d3 = pg.evaluate(HEAD, 'Sax Two')
            print('D)', d1['green'], d1['seg'], d1['box'], '|', d2['box'], d2['seg'], '|', d3['green'], errs)
            results.append(d1['green'] == '✓ 1 answered: instruments → kept on the tracks Show' and d1['seg'] and not d1['box'] and d2['box'].startswith('2 instruments') and not d2['seg']
                           and d3['green'].startswith('✓ 1 answered: instruments → on the release level') and not errs)
            # E) the automatic row beside an instrument ticked in the same event
            if pg.evaluate("(name) => !!(%s)(name).querySelector('[data-act=answers-show][aria-expanded=true]')" % SEC, 'Sax Two'):
                pg.evaluate(CLICK, ['Sax Two', '[data-act=answers-show]', ''])
                still(pg)
            pg.evaluate(CLICK, ['Sax Two', '[data-act=em-wide]', ''])
            H.wait_for(pg, "!!((%s)('Sax Two').querySelector('table.dci-em-one'))" % SEC, 15)
            still(pg)
            ticked = pg.evaluate(TICK, ['Sax Two', 'soprano saxophone'])
            if ticked is None:
                print('   lines:', pg.evaluate("(name) => [...(%s)(name).querySelectorAll('tr.dci-em-line')].map(tr => tr.innerText.replace(/\\s+/g, ' ').slice(0, 60))" % SEC, 'Sax Two'))
            still(pg)
            pg.evaluate(CLICK, ['Sax Two', '[data-act=em-wide]', ''])
            H.wait_for(pg, "!((%s)('Sax Two').querySelector('table.dci-em-one'))" % SEC, 15)
            still(pg)
            e1 = pg.evaluate(HEAD, 'Sax Two')
            q = pg.evaluate("(name) => { const t = (%s)(name).querySelector('[data-el=tasks] .dci-task[data-task=auto]'); return t ? [t.innerText.replace(/\\s+/g, ' ').trim(), [...t.querySelectorAll('.dci-yell-ctl button')].map(b => b.dataset.act)] : null; }" % SEC, 'Sax Two')
            print('E1)', ticked, e1['list'], e1['dots'], q)
            results.append(ticked is True and e1['list'] == ['auto'] and e1['dots'] == ['1 to confirm'] and bool(q) and 'soprano saxophone' in q[0] and q[1] == ['yell-ok', 'yell-no'])
            pg.evaluate(CLICK, ['Sax Two', '[data-el=tasks] .dci-task[data-task=auto] [data-act=yell-ok]', ''])
            H.wait_for(pg, "!((%s)('Sax Two').querySelector('[data-el=tasks] .dci-task[data-task=auto]'))" % SEC, 15)
            still(pg)
            e2 = pg.evaluate(HEAD, 'Sax Two')
            print('E2)', e2['green'], e2['list'], e2['dots'], errs)
            results.append('automatic row → confirmed' in e2['green'] and not e2['list'] and e2['dots'] == ['✓'] and not errs)
            b.close()
            # F) the full view
            b, pg, errs = page(p, view='full')
            f = pg.evaluate(HEAD, 'Sax Two')
            fn = pg.evaluate(HEAD, 'No Link')
            print('F)', {k: f[k] for k in ('h2', 'direct', 'below', 'wide', 'rLine1', 'dots')}, {k: fn[k] for k in ('h2', 'inTask', 'dots')}, errs)
            results.append(f['h2'] and f['direct'] and f['below'] and f['wide'] and f['rLine1'] and fn['inTask'] and not errs)
            b.close()
            # G) the rule off
            b, pg, errs = page(p, off=['S762'])
            g = pg.evaluate(HEAD, 'Sax Two')
            pg.evaluate(CLICK, ['Bass Guy', '[data-el=tasks] [data-act=instr-pick]', 'double bass'])
            still(pg)
            g2 = pg.evaluate(HEAD, 'Bass Guy')
            print('G)', {k: g[k] for k in ('h2', 'below', 'dots', 'box', 'seg')}, g2['green'], errs)
            results.append(not g['h2'] and g['dots'] == [] and '2 instruments' in g['box'] and not g['box'].startswith('2 instruments') and g['seg'] and not g2['green'] and not errs)
            b.close()
    finally:
        H.discogs_release = orig
        H.MAIN = main0
        H.ENTRIES_VIEW = view0
        H.LTS.clear()
        H.LTS.update(lts0)
        H.ATTRS.clear()
        H.ATTRS.update(attrs0)
        H.LINKED.update(linked0)
        H.ARTISTS.clear()
        H.ARTISTS.update(artists0)
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_shortq3297():
    """Credits Importer 3.297.0 (collected item Z-ENTRYHEADLOOK2, part 2; F-ANSWEREDBOXES; rule S763): the questions of an entry in their
    short form. Discogs: Sax Two "Soprano Saxophone, Flute" (linked), Bass Guy and Bass Two "Bass" (linked), No Link "Guitar" (not in
    MusicBrainz), Unc One "Producer [Uncredited]" (linked). The entries as compact lines with chips, the rule on (H.SHORT_Q = None).
    A) Bass Guy: "Which “Bass”?" with "Why?" (its reason: "Discogs says only “Bass”."), the answers as buttons, below them "Without an
       answer: it stays “bass”, without a role credit."; "for all “Bass” of this import" (two rows ask).
    B) "Why?" clicked: the reason below the question, the button expanded; no ✓ at the head (it is no answer); clicked again: gone.
    C) No Link: below "Which artist is it?" the field alone – no sentence "Not assigned to a MusicBrainz entry yet …", no red text; "Why?"
       has "No artist in MusicBrainz has this Discogs link."; "Without an answer: its rows are not staged."
    D) Sax Two: "Put the instruments on the release level?" is an offer – in the card without a number, not counted at the head; "It
       would be: release level – soprano saxophone, flute · recordings – …" below its two answers.
    E) Unc One: "Take “Producer”?" with its reason behind "Why?" and "Without an answer: left out."; "Take anyway": the green line says
       "Take “Producer”? → Take anyway".
    F) "for all “Bass” of this import" ticked, "double bass" at Bass Guy: Bass Two has it too.
    G) A pasted text – "emil test bass" / "frieda demo drums" and "℗ & © 2024 Nordlicht Records & Suedwind Music": "Is “Emil Test” a
       person?" with the answers "A person" (filled) / "Not a person", "Two holders?" with "Two holders" / "One holder". "A person": the
       box folds into the green line ("Is “Emil Test” a person? → A person"); "Show" draws it again.
    H) The rule off: the long question ("Discogs says only “Bass”. Which instrument is it?"), the red text at No Link, the instruments'
       question counted ("1 to confirm").
    I) "Confirm all 2 as proposed": Jazz Cat "Acoustic Bass, Translated By" on a release of the genre Jazz – the double bass the genre
       suggests is the filled answer (its origin behind "Why?"), the translation is taken as the liner notes; the button sets both."""
    import copy
    orig = H.discogs_release
    main0 = H.MAIN
    view0 = H.ENTRIES_VIEW
    short0 = H.SHORT_Q
    lts0, attrs0 = copy.deepcopy(H.LTS), copy.deepcopy(H.ATTRS)
    linked0 = copy.deepcopy({k: H.LINKED.get(k) for k in ('link_type', 'link_attribute_type')})
    artists0 = dict(H.ARTISTS)
    for i, n in ((9131, 'soprano saxophone'), (9142, 'flute'), (9301, 'bass guitar'), (9302, 'double bass'), (9303, 'drums (drum set)'), (9304, 'acoustic bass guitar')):
        H.attr(i, n, 14, 14)
    H.lt(44, H.uid('1aaa0000', 44), 'instrument', 'artist', 'release', (14, 1, 194, 596))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    CR = [('Sax Two', 'Soprano Saxophone, Flute', 3394), ('Bass Guy', 'Bass', 3393), ('Bass Two', 'Bass', 3395), ('Unc One', 'Producer [Uncredited]', 3396), ('No Link', 'Guitar', 3398)]
    for n, _r, i in CR[:4]:
        H.ARTISTS[i] = (H.uid('dddddddd', i), n)
    H.ARTISTS[3397] = (H.uid('dddddddd', 3397), 'Jazz Cat')
    state = {'cr': CR, 'genres': []}
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)

    def rel():
        d = orig()
        d['extraartists'] = [{'name': n, 'anv': '', 'role': r, 'tracks': '', 'id': i, 'join': ''} for n, r, i in state['cr']]
        d['companies'] = []
        if state['genres']:
            d['genres'] = state['genres']
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    SEC = "(name) => [...document.querySelectorAll('section.dci-group')].find(x => (x.querySelector('.dci-gname strong') || {}).textContent.trim() === name)"
    TX = "(x) => (x ? x.innerText.replace(/\\s+/g, ' ').trim() : '')"
    Q = """([name, kind]) => { const g = (%s)(name); const tx = %s; if (!g) return null; const t = g.querySelector('.dci-task[data-task="' + kind + '"]');
      return { sq: g.classList.contains('dci-sq'), dots: [...g.querySelectorAll('.dci-yell-dots > *')].map(x => x.textContent.trim()), has: !!t,
        q: tx(t && t.querySelector('.dci-sq-q')), why: t && t.querySelector('.dci-why') ? t.querySelector('.dci-why').dataset.why : null,
        open: t && t.querySelector('.dci-why') ? t.querySelector('.dci-why').getAttribute('aria-expanded') : null, note: tx(t && t.querySelector('.dci-why-t')),
        stay: [...(t ? t.querySelectorAll('.dci-sq-stay') : [])].map(tx), btns: [...(t ? t.querySelectorAll('button:not(.dci-why)') : [])].map(b => b.textContent.trim()),
        filled: [...(t ? t.querySelectorAll('button') : [])].filter(b => getComputedStyle(b).backgroundColor === 'rgb(115, 109, 171)').map(b => b.textContent.trim()),
        boxed: [...(t ? t.querySelectorAll('button:not(.dci-why)') : [])].every(b => getComputedStyle(b).borderTopStyle === 'solid' && getComputedStyle(b).textDecorationLine === 'none'),
        all: tx(t && t.querySelector('.dci-sq-all')), opt: !!t && t.classList.contains('dci-task-opt'), text: tx(t), again: !!t && t.classList.contains('dci-task-again'),
        green: tx(g.querySelector('[data-el=answered]')), match: tx(g.querySelector('.dci-gmatch')), bad: !!g.querySelector('.dci-gmatch .dci-badge-bad') }; }""" % (SEC, TX)
    CLICK = "([name, sel, text]) => { const b = [...(%s)(name).querySelectorAll(sel)].find(x => !text || x.textContent.trim() === text); if (b) b.click(); return !!b; }" % SEC
    INSTR = "(name) => window.__S.rows.filter(r => (window.__S.artists.get(r.artistKey) || {}).name === name).map(r => r.primaryText)"
    results = []

    def page(p, text=''):
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False, view='compact')
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        if text:
            H.src_menu(pg, 'text-open')
            pg.fill('[data-f=text-src]', text)
            pg.click('[data-act=text-load]')
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 60)
        else:
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        return b, pg, errs

    def still(pg):
        H.wait_still(pg, "document.body.innerHTML", 10, 300)
    try:
        H.ENTRIES_VIEW = 'matrix'
        H.SHORT_Q = None
        with sync_playwright() as p:
            b, pg, errs = page(p)
            a = pg.evaluate(Q, ['Bass Guy', 'i'])
            print('A)', a, errs)
            results.append(a['sq'] and a['q'] == 'Which “Bass”?' and a['why'] == 'Discogs says only “Bass”.' and a['stay'] == ['Without an answer: it stays “bass”, without a role credit.']
                           and 'double bass' in a['btns'] and a['boxed'] and a['all'] == 'for all “Bass” of this import' and a['dots'] == ['1 to confirm'] and not errs)
            # B)
            pg.evaluate(CLICK, ['Bass Guy', '.dci-why', ''])
            still(pg)
            b1 = pg.evaluate(Q, ['Bass Guy', 'i'])
            pg.evaluate(CLICK, ['Bass Guy', '.dci-why', ''])
            still(pg)
            b2 = pg.evaluate(Q, ['Bass Guy', 'i'])
            print('B)', b1['open'], b1['note'], b1['dots'], '|', b2['open'], b2['note'])
            results.append(b1['open'] == 'true' and b1['note'] == 'Discogs says only “Bass”.' and b1['dots'] == ['1 to confirm'] and b2['open'] == 'false' and not b2['note'])
            # C)
            c = pg.evaluate(Q, ['No Link', 'link'])
            print('C)', {k: c[k] for k in ('q', 'why', 'stay', 'match', 'bad')})
            results.append(c['q'] == 'Which artist is it?' and c['why'] == 'No artist in MusicBrainz has this Discogs link.' and c['stay'] == ['Without an answer: its rows are not staged.']
                           and 'Not assigned' not in c['match'] and 'No artist' not in c['match'] and not c['bad'])
            # D)
            d = pg.evaluate(Q, ['Sax Two', 'insts'])
            print('D)', {k: d[k] for k in ('q', 'why', 'stay', 'btns', 'opt', 'dots', 'filled')})
            results.append(d['q'] == 'Put the instruments on the release level?' and d['why'].startswith('2 instruments, no tracks given') and d['btns'] == ['Put them on the release level', 'Keep them on the tracks']
                           and len(d['stay']) == 1 and d['stay'][0].startswith('It would be: release level – soprano saxophone, flute · recordings – ') and d['stay'][0].endswith('Without an answer: they stay on the tracks.')
                           and d['opt'] and d['dots'] == [] and d['filled'] == [])
            # E)
            e = pg.evaluate(Q, ['Unc One', 'uncr'])
            pg.evaluate(CLICK, ['Unc One', '[data-act=uncr-take]', ''])
            H.wait_for(pg, "!!((%s)('Unc One').querySelector('[data-el=answered]'))" % SEC, 15)
            still(pg)
            e2 = pg.evaluate(Q, ['Unc One', 'uncr'])
            print('E)', {k: e[k] for k in ('q', 'why', 'stay', 'btns')}, '|', e2['has'], e2['green'])
            results.append(e['q'] == 'Take “Producer”?' and e['why'] == 'Discogs marks this as uncredited: not named on the release. It is on Skip.' and e['stay'] == ['Without an answer: left out.']
                           and e['btns'][:2] == ['Take anyway', 'Leave it out'] and not e2['has'] and e2['green'] == '✓ 1 answered: Take “Producer”? → Take anyway Show')
            # F)
            pg.evaluate("(name) => { const c = (%s)(name).querySelector('[data-f=sq-all]'); c.click(); return c.checked; }" % SEC, 'Bass Guy')
            pg.evaluate(CLICK, ['Bass Guy', '[data-el=tasks] [data-act=instr-pick]', 'double bass'])
            H.wait_ok(pg, "(%s)('Bass Two').join() === 'double bass'" % INSTR, 15)
            still(pg)
            f = [pg.evaluate(INSTR, n) for n in ('Bass Guy', 'Bass Two')]
            fg = pg.evaluate(Q, ['Bass Guy', 'i'])
            print('F)', f, fg['green'], fg['has'], errs)
            results.append(f == [['double bass'], ['double bass']] and fg['green'] == '✓ 1 answered: “Bass” → double bass Show' and not fg['has'] and not errs)
            b.close()
            # G) a pasted text
            b, pg, errs = page(p, 'emil test bass\nfrieda demo drums\n℗ & © 2024 Nordlicht Records & Suedwind Music\n')
            g = pg.evaluate(Q, ['Emil Test', 'ng'])
            h = pg.evaluate(Q, ['Nordlicht Records', 'pc'])
            print('G)', g and {k: g[k] for k in ('q', 'why', 'stay', 'btns', 'filled')}, '|', h and {k: h[k] for k in ('q', 'stay', 'btns', 'filled')})
            results.append(bool(g and h) and g['q'] == 'Is “Emil Test” a person?' and 'written small' in g['why'] and g['stay'] == ['Without an answer: a person.'] and g['btns'] == ['A person', 'Not a person']
                           and g['filled'] == ['A person'] and h['q'] == 'Two holders?' and h['btns'] == ['Two holders', 'One holder'] and h['filled'] == ['Two holders'])
            pg.evaluate(CLICK, ['Emil Test', '.dci-task[data-task=ng] [data-act=yell-ok]', ''])
            H.wait_for(pg, "!!((%s)('Emil Test').querySelector('[data-el=answered]'))" % SEC, 15)
            still(pg)
            g1 = pg.evaluate(Q, ['Emil Test', 'ng'])
            pg.evaluate(CLICK, ['Emil Test', '[data-act=answers-show]', ''])
            still(pg)
            g2 = pg.evaluate(Q, ['Emil Test', 'ng'])
            print('G2)', g1['has'], g1['green'], '|', g2['has'], g2['again'], errs)
            results.append(not g1['has'] and g1['green'] == '✓ 1 answered: Is “Emil Test” a person? → A person Show' and g2['has'] and g2['again'] and not errs)
            b.close()
            # H) the rule off
            H.SHORT_Q = False
            b, pg, errs = page(p)
            x = pg.evaluate("""(name) => { const g = (%s)(name); const tx = %s; return { sq: g.classList.contains('dci-sq'), why: !!g.querySelector('.dci-why'), list: tx(g.querySelector('[data-el=tasks]')),
              match: tx(g.querySelector('.dci-gmatch')), dots: [...g.querySelectorAll('.dci-yell-dots > *')].map(y => y.textContent.trim()) }; }""" % (SEC, TX), 'Bass Guy')
            y = pg.evaluate(Q, ['No Link', 'link'])
            z = pg.evaluate(Q, ['Sax Two', 'insts'])
            print('H)', x, y['bad'], z['dots'], z['opt'], errs)
            results.append(not x['sq'] and not x['why'] and 'Discogs says only “Bass”. Which instrument is it?' in x['list'] and y['bad'] and z['dots'] == ['1 to confirm'] and not z['opt'] and not errs)
            b.close()
            # I) "Confirm all"
            H.SHORT_Q = None
            state.update(cr=[('Jazz Cat', 'Acoustic Bass, Translated By', 3397)], genres=['Jazz'])
            b, pg, errs = page(p)
            i1 = pg.evaluate(Q, ['Jazz Cat', 'i'])
            i2 = pg.evaluate(Q, ['Jazz Cat', 'p'])
            conf = pg.evaluate("(name) => { const x = (%s)(name).querySelector('[data-act=entry-confirm]'); return x ? x.textContent.trim() : ''; }" % SEC, 'Jazz Cat')
            pg.evaluate(CLICK, ['Jazz Cat', '[data-act=entry-confirm]', ''])
            H.wait_ok(pg, "(%s)('Jazz Cat').includes('double bass')" % INSTR, 15)
            still(pg)
            i3 = pg.evaluate(INSTR, 'Jazz Cat')
            i4 = pg.evaluate(Q, ['Jazz Cat', 'i'])
            print('I)', i1 and {k: i1[k] for k in ('q', 'why', 'filled', 'dots')}, '|', i2 and {k: i2[k] for k in ('q', 'why', 'btns', 'filled', 'stay')}, '|', conf, i3, i4['dots'], i4['has'], errs)
            results.append(bool(i1 and i2) and i1['filled'] == ['double bass'] and i1['why'].endswith('Proposed from the genres of the release (Jazz): double bass.') and i2['q'] == 'Translation of the liner notes?'
                           and i2['filled'] == ['liner notes (translator)'] and i2['stay'] == ['Without an answer: the liner notes.'] and conf == 'Confirm all 2 as proposed' and 'double bass' in i3 and not i4['has'] and not errs)
            b.close()
    finally:
        H.discogs_release = orig
        H.MAIN = main0
        H.ENTRIES_VIEW = view0
        H.SHORT_Q = short0
        H.LTS.clear()
        H.LTS.update(lts0)
        H.ATTRS.clear()
        H.ATTRS.update(attrs0)
        H.LINKED.update(linked0)
        H.ARTISTS.clear()
        H.ARTISTS.update(artists0)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_wsugg3300():
    """Credits Importer 3.300.0 (collected items F-ANSWERFILL, F-WSUGGCARD; rules S763, S766): a pasted text "Translation – Hu Wei-Sin",
    the default look with the short questions.
    A) "translator (works)" chosen: the row goes to the works, its works are a suggestion (no tracks named) – "1 to confirm" at the head,
       and the card asks it: "“Translation” on the works of 4 tracks?" with "Keep on all 4" (filled) and "Choose in the works matrix",
       "Why?" and "Without an answer: staged on all 4 works as suggested."
    B) "Show": the answered question again – the answer in force ("translator (works)", pressed) is the filled one, the suggestion
       ("liner notes (translator)") not.
    C) "Keep on all 4": nothing to confirm any more, the question gone, the green line has both answers.
    D) S766 off: no such question in the card (as until 3.299.0), "1 to confirm" at the head.
    ([3.301.0] S769: "on the works of all 4 tracks?")"""
    main0 = H.MAIN
    view0 = H.ENTRIES_VIEW
    short0 = H.SHORT_Q
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    SEC = "[...document.querySelectorAll('section.dci-group')].find(x => (x.querySelector('.dci-gname strong') || {}).textContent.trim() === 'Hu Wei-Sin')"
    Q = """(kind) => { const g = %s; const tx = (x) => (x ? x.innerText.replace(/\\s+/g, ' ').trim() : ''); if (!g) return null;
      const ts = [...g.querySelectorAll('.dci-task[data-task="' + kind + '"]')]; const t = ts[0];
      return { n: ts.length, dots: [...g.querySelectorAll('.dci-yell-dots > *')].map(x => x.textContent.trim()), green: tx(g.querySelector('[data-el=answered]')),
        q: tx(t && t.querySelector('.dci-sq-q')), why: t && t.querySelector('.dci-why') ? t.querySelector('.dci-why').dataset.why : '', stay: [...(t ? t.querySelectorAll('.dci-sq-stay') : [])].map(tx),
        btns: [...(t ? t.querySelectorAll('button:not(.dci-why)') : [])].map(b => b.textContent.trim().replace(/^✓\\s*/, '')),
        pressed: [...(t ? t.querySelectorAll('button[aria-pressed="true"]') : [])].map(b => b.textContent.trim().replace(/^✓\\s*/, '')),
        filled: [...(t ? t.querySelectorAll('button') : [])].filter(b => getComputedStyle(b).backgroundColor === 'rgb(115, 109, 171)').map(b => b.textContent.trim().replace(/^✓\\s*/, '')) }; }""" % SEC
    CLICK = "([sel, text]) => { const b = [...(%s).querySelectorAll(sel)].find(x => !text || x.textContent.trim().replace(/^✓\\s*/, '') === text); if (b) b.click(); return !!b; }" % SEC
    results = []

    def page(p, off=()):
        H.RULES_OFF = list(off)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            pg, errs = H.open_mb_edit(H.new_context(b), companion=False, view='compact')
        finally:
            H.RULES_OFF = []
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 800)
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', 'Lyrics By – Anna Beispiel\nTranslation – Hu Wei-Sin\nBass – Ben Muster\n')
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "!!(%s) && [...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))" % SEC, 60)
        H.settle(pg, 800)
        return b, pg, errs

    def answer(pg, sel, text=''):
        ok = pg.evaluate(CLICK, [sel, text])
        H.settle(pg, 800)
        return ok
    try:
        H.ENTRIES_VIEW = 'matrix'
        H.SHORT_Q = None
        with sync_playwright() as p:
            b, pg, errs = page(p)
            answer(pg, '[data-act=type-pick]', 'translator (works)')
            a = pg.evaluate(Q, 'wsugg')
            print('A)', a, errs)
            results.append(bool(a) and a['n'] == 1 and a['q'] == '“Translation” on the works of all 4 tracks?' and a['why'].startswith('The source names no tracks for “Translation”')
                           and a['btns'] == ['Keep on all 4', 'Choose in the works matrix'] and a['filled'] == ['Keep on all 4'] and a['stay'] == ['Without an answer: staged on all 4 works as suggested.']
                           and '1 to confirm' in a['dots'] and not errs)
            answer(pg, '[data-act=answers-show]')
            bb = pg.evaluate(Q, 'p')
            print('B)', bb)
            results.append(bool(bb) and bb['pressed'] == ['translator (works)'] and bb['filled'] == ['translator (works)'])
            answer(pg, '[data-act=wsugg-ok]')
            c = pg.evaluate(Q, 'wsugg')
            print('C)', c, errs)
            results.append(bool(c) and c['n'] == 0 and '1 to confirm' not in c['dots'] and c['green'] == '✓ 2 answered: “Translation” → translator (works) · “Translation” on the works of all 4 tracks? → Keep on all 4 Hide' and not errs)
            b.close()
            b, pg, errs = page(p, off=['S766'])
            answer(pg, '[data-act=type-pick]', 'translator (works)')
            d = pg.evaluate(Q, 'wsugg')
            print('D)', d and {k: d[k] for k in ('n', 'dots')}, errs)
            results.append(bool(d) and d['n'] == 0 and '1 to confirm' in d['dots'] and not errs)
            b.close()
    finally:
        H.MAIN = main0
        H.ENTRIES_VIEW = view0
        H.SHORT_Q = short0
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_wsugg3301():
    """Credits Importer 3.301.0 (collected item F-WSUGGTEXT; rule S769; S766): the question about the suggested works says which tracks.
    A) "Translation – Hu Wei-Sin", "translator (works)" chosen (no tracks named: every track of the release suggested): "“Translation” on the
       works of all 4 tracks?" with "Keep on all 4".
    B) one of the four kept already (the works matrix): "“Translation” on the works of 3 tracks (2–4)?" with "Keep on these 3" and "Without
       an answer: staged on these 3 works as suggested."
    C) S769 off: "on the works of 4 tracks?" as in 3.300.0."""
    main0 = H.MAIN
    view0 = H.ENTRIES_VIEW
    short0 = H.SHORT_Q
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1).replace('  function renderGroups() {', '  window.__renderGroups = () => renderGroups();\n  function renderGroups() {', 1)
    SEC = "[...document.querySelectorAll('section.dci-group')].find(x => (x.querySelector('.dci-gname strong') || {}).textContent.trim() === 'Hu Wei-Sin')"
    Q = """() => { const g = %s; const tx = (x) => (x ? x.innerText.replace(/\\s+/g, ' ').trim() : ''); if (!g) return null; const t = g.querySelector('.dci-task[data-task="wsugg"]');
      return { q: tx(t && t.querySelector('.dci-sq-q')), stay: [...(t ? t.querySelectorAll('.dci-sq-stay') : [])].map(tx),
        btns: [...(t ? t.querySelectorAll('button:not(.dci-why)') : [])].map(b => b.textContent.trim().replace(/^✓\\s*/, '')) }; }""" % SEC
    results = []

    def page(p, off=()):
        H.RULES_OFF = list(off)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            pg, errs = H.open_mb_edit(H.new_context(b), companion=False, view='compact')
        finally:
            H.RULES_OFF = []
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 800)
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', 'Lyrics By – Anna Beispiel\nTranslation – Hu Wei-Sin\nBass – Ben Muster\n')
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "!!(%s) && [...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))" % SEC, 60)
        H.settle(pg, 800)
        pg.evaluate("([sel, text]) => { const b = [...(%s).querySelectorAll(sel)].find(x => x.textContent.trim().replace(/^✓\\s*/, '') === text); if (b) b.click(); }" % SEC,
                    ['[data-act=type-pick]', 'translator (works)'])
        H.settle(pg, 800)
        return b, pg, errs
    try:
        H.ENTRIES_VIEW = 'matrix'
        H.SHORT_Q = None
        with sync_playwright() as p:
            b, pg, errs = page(p)
            a = pg.evaluate(Q)
            print('A)', a, errs)
            results.append(bool(a) and a['q'] == '“Translation” on the works of all 4 tracks?' and a['btns'][:1] == ['Keep on all 4'] and not errs)
            pg.evaluate("(() => { const r = window.__S.rows.find(x => x.level === 'work' && x.suggest && x.suggest.tracks && x.suggest.tracks.size === 4); r.confirmed = new Set([0]); window.__renderGroups(); })()")
            H.settle(pg, 600)
            bb = pg.evaluate(Q)
            print('B)', bb, errs)
            results.append(bool(bb) and bb['q'] == '“Translation” on the works of 3 tracks (2–4)?' and bb['btns'][:1] == ['Keep on these 3']
                           and bb['stay'] == ['Without an answer: staged on these 3 works as suggested.'] and not errs)
            b.close()
            b, pg, errs = page(p, off=['S769'])
            c = pg.evaluate(Q)
            print('C)', c, errs)
            results.append(bool(c) and c['q'] == '“Translation” on the works of 4 tracks?' and not errs)
            b.close()
    finally:
        H.MAIN = main0
        H.ENTRIES_VIEW = view0
        H.SHORT_Q = short0
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_dup3302():
    """Credits Importer 3.302.0 (collected item F-DUPQUESTIONS; rule S775; S755, S763): one question per entry and word. Discogs: Bass Guy
    "Bass" (linked); its row split in two (tracks 1–2 and 3–4, as rows of an entry split by date, medium or event are).
    A) The entry asks "Which “Bass”?" once, with "(2 rows)"; the head counts one question ("1 to confirm").
    B) "double bass" in the entry's list: both rows take it.
    C) S775 off: the question twice ("2 to confirm"), as until 3.301.0."""
    import copy
    orig = H.discogs_release
    main0 = H.MAIN
    view0 = H.ENTRIES_VIEW
    short0 = H.SHORT_Q
    lts0, attrs0 = copy.deepcopy(H.LTS), copy.deepcopy(H.ATTRS)
    linked0 = copy.deepcopy({k: H.LINKED.get(k) for k in ('link_type', 'link_attribute_type')})
    artists0 = dict(H.ARTISTS)
    for i, n in ((9301, 'bass guitar'), (9302, 'double bass'), (9304, 'acoustic bass guitar')):
        H.attr(i, n, 14, 14)
    H.lt(44, H.uid('1aaa0000', 44), 'instrument', 'artist', 'release', (14, 1, 194, 596))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.ARTISTS[3393] = (H.uid('dddddddd', 3393), 'Bass Guy')
    H.MAIN = (H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
              .replace('  function renderGroups() {', '  window.__renderGroups = () => renderGroups();\n  function renderGroups() {', 1))

    def rel():
        d = orig()
        d['extraartists'] = [{'name': 'Bass Guy', 'anv': '', 'role': 'Bass', 'tracks': '', 'id': 3393, 'join': ''}]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    SEC = "[...document.querySelectorAll('section.dci-group')].find(x => (x.querySelector('.dci-gname strong') || {}).textContent.trim() === 'Bass Guy')"
    Q = """() => { const g = %s; const tx = (x) => (x ? x.innerText.replace(/\\s+/g, ' ').trim() : ''); if (!g) return null;
      const ts = [...g.querySelectorAll('.dci-task[data-task="i"]')];
      return { n: ts.length, q: ts.map(t => tx(t.querySelector('.dci-sq-q'))), text: ts.map(t => tx(t).slice(0, 60)), dup: ts.map(t => tx(t.querySelector('.dci-dup-n'))),
        dots: [...g.querySelectorAll('.dci-yell-dots > *')].map(x => x.textContent.trim()),
        prim: window.__S.rows.filter(r => (window.__S.artists.get(r.artistKey) || {}).name === 'Bass Guy' && r.level !== 'skip').map(r => r.primaryText || '') }; }""" % SEC
    SPLIT = """() => { const S = window.__S; const r = S.rows.find(x => (S.artists.get(x.artistKey) || {}).name === 'Bass Guy' && x.level !== 'skip');
      const c = {}; for (const [k, v] of Object.entries(r)) c[k] = v instanceof Set ? new Set(v) : v instanceof Map ? new Map(v) : Array.isArray(v) ? v.slice() : v;
      c.id = r.id + 'b'; r.tracks = new Set([0, 1]); c.tracks = new Set([2, 3]); S.rows.splice(S.rows.indexOf(r) + 1, 0, c); window.__renderGroups(); return [r.id, c.id]; }"""
    results = []

    def page(p, off=()):
        H.RULES_OFF = list(off)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            pg, errs = H.open_mb_edit(H.new_context(b), companion=False, view='compact')
        finally:
            H.RULES_OFF = []
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        ids = pg.evaluate(SPLIT)
        H.wait_still(pg, "document.body.innerHTML", 10, 300)
        return b, pg, errs, ids
    try:
        H.ENTRIES_VIEW = 'matrix'
        H.SHORT_Q = None
        with sync_playwright() as p:
            b, pg, errs, ids = page(p)
            a = pg.evaluate(Q)
            print('A)', ids, a, errs)
            results.append(bool(a) and a['n'] == 1 and a['q'] == ['Which “Bass”?'] and a['dup'] == ['(2 rows)'] and a['dots'] == ['1 to confirm'] and not errs)
            pg.evaluate("() => { const b = [...(%s).querySelectorAll('.dci-task[data-task=\"i\"] [data-act=instr-pick]')].find(x => x.textContent.trim() === 'double bass'); b.click(); }" % SEC)
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            bb = pg.evaluate(Q)
            print('B)', bb, errs)
            results.append(bool(bb) and bb['prim'] == ['double bass', 'double bass'] and bb['n'] == 0 and not errs)
            b.close()
            b, pg, errs, ids = page(p, off=['S775'])
            c = pg.evaluate(Q)
            print('C)', c, errs)
            results.append(bool(c) and c['n'] == 2 and c['dup'] == ['', ''] and c['dots'] == ['2 to confirm'] and not errs)
            b.close()
    finally:
        H.discogs_release = orig
        H.MAIN = main0
        H.ENTRIES_VIEW = view0
        H.SHORT_Q = short0
        H.RULES_OFF = []
        H.LTS.clear()
        H.LTS.update(lts0)
        H.ATTRS.clear()
        H.ATTRS.update(attrs0)
        H.LINKED.update(linked0)
        H.ARTISTS.clear()
        H.ARTISTS.update(artists0)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_rowqnum3307():
    """Credits Importer 3.307.0 (collected item F-ROWQNUM; rule S800; S755, S757): the full view with rows – Jane Roe "Alto" (track 1), "Bass"
    (track 2), "Tenor" (track 3): the three questions at the rows are numbered 1, 2, 3 (until 3.306.0 each "1": the counter of the stylesheet
    starts again in each cell). S800 off: no numbers of the page (data-qn)."""
    orig = H.discogs_release
    artists0 = dict(H.ARTISTS)
    view0, short0 = H.ENTRIES_VIEW, H.SHORT_Q
    H.ARTISTS[3990] = (H.uid('dddddddd', 3990), 'Jane Roe')

    def rel():
        d = orig()
        d['extraartists'] = [{'name': 'Jane Roe', 'anv': '', 'role': r, 'tracks': t, 'id': 3990, 'join': ''} for r, t in (('Alto', '1'), ('Bass', '2'), ('Tenor', '3'))]
        return d
    H.discogs_release = rel
    H.ENTRIES_VIEW = 'legacy'
    H.SHORT_Q = None
    QN = """(() => { const s = [...document.querySelectorAll('section.dci-group')].find(x => /Jane Roe/.test(x.textContent)); return s ? [...s.querySelectorAll('.dci-taskq')].map(x => x.dataset.qn || '') : null; })()"""
    results = []

    def run(p, off=()):
        H.RULES_OFF = list(off)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            pg, errs = H.open_mb_edit(H.new_context(b), companion=False)
        finally:
            H.RULES_OFF = []
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        out = pg.evaluate(QN)
        b.close()
        return out, errs
    try:
        with sync_playwright() as p:
            a, errs = run(p)
            print('A)', a, errs)
            results.append(a == ['1', '2', '3'] and not errs)
            b, errs = run(p, off=['S800'])
            print('B)', b)
            results.append(b == ['', '', ''] and not errs)
    finally:
        H.discogs_release = orig
        H.ARTISTS.clear()
        H.ARTISTS.update(artists0)
        H.ENTRIES_VIEW, H.SHORT_Q = view0, short0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_vocalsstay3311():
    """Credits Importer 3.311.0 (collected items F-VOCALSSTAY, F-FAMILYAFTERMOVE; rules S828 – S830; decided 2026-12-08): Discogs "Jane Roe – Organ,
    Synthesizer, Vocals" (no tracks named).
    A) The question "Put the instruments on the release level?" has a third answer, and so the switch of the entry a third choice "⑃ …, vocals on the
       tracks": organ and synthesizer on the release level, the vocals on the
       recordings, the row of the family on the recordings an instrument (not "performer").
    B) "⑃ on the release level + instrument family": the vocals too, the family row "performer"; "all tracks" / "as given": everything back on the
       recordings – each state from each other, back and forth (no row twice, none lost).
    C) The quick switch S339 on with its tick "vocals stay on the tracks" (S830): at the import the third state by itself; the tick taken away –
       the entry follows ("⑃ on the release level + instrument family"); ticked again – the third state.
    D) The entries as lines with chips: in the second state the vocals moved back to the recordings by ▾ "Recording" (S598) – the family row
       becomes the instruments' (no "performer" beside "vocals"; until 3.310.0 it stayed "performer").
    E) S828 off: two choices, as until 3.310.0."""
    import copy
    orig = H.discogs_release
    lts0, attrs0 = copy.deepcopy(H.LTS), copy.deepcopy(H.ATTRS)
    linked0 = copy.deepcopy({k: H.LINKED.get(k) for k in ('link_type', 'link_attribute_type')})
    view0 = H.ENTRIES_VIEW
    H.attr(9150, 'organ', 14, 14)
    H.lt(44, H.uid('1aaa0000', 44), 'instrument', 'artist', 'release', (14, 1, 194, 596))
    H.lt(60, H.uid('1aaa0000', 60), 'vocal', 'artist', 'release', (3, 1, 194, 596))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.ARTISTS[3311] = (H.uid('dddddddd', 3311), 'Jane Roe')

    def rel():
        d = orig()
        d['notes'] = ''
        d['extraartists'] = [{'name': 'Jane Roe', 'anv': '', 'role': 'Organ, Synthesizer, Vocals', 'tracks': '', 'id': 3311, 'join': ''}]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    main0 = H.MAIN
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    STATE = """(() => { const S = window.__S; const a = [...S.artists.values()].find(x => x.name === 'Jane Roe');
      const rows = S.rows.filter(r => r.artistKey === a.key && r.level !== 'skip').map(r => [r.instsAuto ? 'AUTO' : r.raw, r.level, (r.types || []).join('/'), r.primaryText || '']).sort();
      return { insts: a.insts || '', stay: !!a.instsVocalsStay, rows, btns: [...document.querySelectorAll('section.dci-group [data-act=insts-set]')].filter(b => b.closest('.dci-insts-seg')).map(b => [b.dataset.insts, b.getAttribute('aria-pressed')]) }; })()"""
    SEC = "section.dci-group:has(.dci-gname strong)"

    def page(p, off=(), view='legacy'):
        H.RULES_OFF = list(off)
        H.ENTRIES_VIEW = view
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            pg, errs = H.open_mb_edit(H.new_context(b), companion=False, view='full' if view == 'legacy' else 'compact')
        finally:
            H.RULES_OFF = []
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        return b, pg, errs

    def setm(pg, v):
        pg.evaluate(f"(document.querySelector('{SEC} .dci-insts-seg [data-act=insts-set][data-insts={v}]') || document.querySelector('{SEC} [data-act=insts-set][data-insts={v}]')).click()")
        H.wait_still(pg, "document.body.innerHTML", 10, 300)
        return pg.evaluate(STATE)
    results = []
    try:
        with sync_playwright() as p:
            b, pg, errs = page(p)
            s0 = pg.evaluate(STATE)
            q0 = pg.evaluate("[...document.querySelectorAll('.dci-insts-sugg [data-act=insts-set]')].map(b => b.dataset.insts)")
            s1 = setm(pg, 'instonly')
            s2 = setm(pg, 'release')
            s3 = setm(pg, 'instonly')
            s4 = setm(pg, 'track')
            s5 = setm(pg, 'release')
            s6 = setm(pg, 'track')
            print('A)', s0, '\n  ', s1, '\nB)', s2, '\n  ', s3, '\n  ', s4, '\n  ', s5, '\n  ', s6, errs)
            only = [['AUTO', 'recording', 'instrument', ''], ['Organ', 'release', 'instrument', 'organ'], ['Synthesizer', 'release', 'instrument', 'synthesizer'], ['Vocals', 'recording', 'vocal', '']]
            results.append(q0 == ['release', 'instonly'] and [x[0] for x in s1['btns']] == ['track', 'release', 'instonly'] and s1['rows'] == only and s1['stay'] and ['instonly', 'true'] in s1['btns'])
            alln = [['AUTO', 'recording', 'performer', ''], ['Organ', 'release', 'instrument', 'organ'], ['Synthesizer', 'release', 'instrument', 'synthesizer'], ['Vocals', 'release', 'vocal', '']]
            results.append(s2['rows'] == alln and not s2['stay'] and s3['rows'] == only and s4['rows'] == s0['rows'] and s5['rows'] == alln and s6['rows'] == s0['rows'] and not errs)
            b.close()
            b, pg, errs = page(p, off=['+S339', '+S830'])
            c0 = pg.evaluate(STATE)
            pg.evaluate("document.querySelector('.dci-head [data-act=rules]').click()")
            H.settle(pg, 400)
            pg.evaluate("document.querySelector('[data-rule-on=S830]').click()")
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            c1 = pg.evaluate(STATE)
            pg.evaluate("document.querySelector('[data-rule-on=S830]').click()")
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            c2 = pg.evaluate(STATE)
            print('C)', c0, '\n  ', c1, '\n  ', c2, errs)
            results.append(c0['rows'] == only and c1['rows'] == alln and c2['rows'] == only and not errs)
            b.close()
            b, pg, errs = page(p, view='matrix')
            pg.evaluate("(() => { const a = [...window.__S.artists.values()].find(x => x.name === 'Jane Roe'); a.insts = undefined; })()")
            pg.evaluate("document.querySelector('[data-act=insts-set][data-insts=release]').click()")
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            d0 = pg.evaluate(STATE)
            pg.evaluate("(() => { const c = [...document.querySelectorAll('[data-act=em-chipask]')].find(b => /“vocals?”/i.test(b.getAttribute('aria-label') || '')); if (c) c.click(); })()")
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            mv = pg.evaluate("""(() => { const bs = [...document.querySelectorAll('[data-act=em-chiplevel][data-to=recording]')].filter(b => !b.disabled);
              if (!bs.length) return 0; bs[0].click(); return bs.length; })()""")
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            d1 = pg.evaluate(STATE)
            pg.evaluate("window.__S.artists.forEach(a => { if (a.name === 'Jane Roe') a.answersOpen = true; })")
            d2 = None
            if pg.locator('[data-act=insts-set][data-insts=track]').count():
                pg.evaluate("document.querySelector('[data-act=insts-set][data-insts=track]').click()")
                H.wait_still(pg, "document.body.innerHTML", 10, 300)
                d2 = pg.evaluate(STATE)
            print('D)', d0, '\n  ', mv, d1, '\n   as given:', d2, errs)
            results.append(d0['rows'] == alln and mv > 0 and ['AUTO', 'recording', 'instrument', ''] in d1['rows'] and not any(r[2] == 'performer' for r in d1['rows'])
                           and any(r[0] == 'Vocals' and r[1] == 'recording' for r in d1['rows']) and (d2 is None or [r[0] for r in d2['rows']].count('Vocals') == 1) and not errs)
            b.close()
            b, pg, errs = page(p, off=['S828'])
            e0 = pg.evaluate(STATE)
            e1 = setm(pg, 'release')
            print('E)', e1['btns'])
            results.append([x[0] for x in e1['btns']] == ['track', 'release'])
            b.close()
    finally:
        H.discogs_release = orig
        H.MAIN = main0
        H.ENTRIES_VIEW = view0
        H.LTS.clear()
        H.LTS.update(lts0)
        H.ATTRS.clear()
        H.ATTRS.update(attrs0)
        H.LINKED.update(linked0)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_translator3311():
    """Credits Importer 3.311.0 (collected items F-TRANSLATORREL, F-TRANSLTRACKS; rule S831; Q007): a pasted text "Translation – Hu Wei-Sin".
    A) Three answers: "liner notes (translator)" (taken at once), "translator (release)" (MusicBrainz's translator of the release – the lyrics or
       libretto translated for it), "translator (works)" with ▾ – a small menu of the tracks.
    B) "translator (release)": the row on the release level, type translator.
    C) "translator (works)" with tracks 1 and 3 ticked in its menu and "On these tracks": the row on the works of tracks 1 and 3 – no suggestion
       on all (until 3.310.0 always on all four works, to be chosen in the works matrix).
    D) S831 off: two answers ("liner notes (translator)", "translator (works)"), no menu."""
    import copy
    main0, view0 = H.MAIN, H.ENTRIES_VIEW
    lts0, linked0 = copy.deepcopy(H.LTS), copy.deepcopy({k: H.LINKED.get(k) for k in ('link_type',)})
    H.lt(871, H.uid('87187187', 1), 'translator', 'artist', 'release', (1,))
    H.lt(872, H.uid('87287287', 1), 'translator', 'artist', 'work', (1,))
    H.lt(930, H.uid('93093093', 1), 'liner notes', 'artist', 'release', (1,))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    ROW = "window.__S.rows.filter(r => (window.__S.artists.get(r.artistKey) || {}).name === 'Hu Wei-Sin').map(r => [r.level, (r.types || []).join('/'), [...(r.tracks || [])].sort().map(i => i + 1).join(','), !!(r.suggest && r.suggest.tracks)])"
    OPTS = "[...document.querySelectorAll('[data-question=Q007] [data-act=type-pick]')].map(b => b.textContent.replace(/\\s*suggested$/, '').trim())"
    results = []

    def page(p, off=()):
        H.RULES_OFF = list(off)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            pg, errs = H.open_mb_edit(H.new_context(b), companion=False)
        finally:
            H.RULES_OFF = []
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 800)
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', 'Translation – Hu Wei-Sin\nBass – Ben Muster\n')
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 60)
        H.settle(pg, 800)
        return b, pg, errs
    try:
        H.ENTRIES_VIEW = 'legacy'
        with sync_playwright() as p:
            b, pg, errs = page(p)
            a = {'opts': pg.evaluate(OPTS), 'menu': pg.locator('[data-question=Q007] [data-el=trwork]').count(), 'row': pg.evaluate(ROW)}
            pg.evaluate("[...document.querySelectorAll('[data-question=Q007] [data-act=type-pick]')].find(b => b.textContent.trim() === 'translator (release)').click()")
            H.settle(pg, 600)
            a['rel'] = pg.evaluate(ROW)
            pg.evaluate("""(() => { const box = document.querySelector('[data-question=Q007] [data-el=trwork]'); box.open = true;
              box.querySelectorAll('input[data-f=trwork]').forEach(x => { x.checked = ['0', '2'].includes(x.dataset.i); }); box.querySelector('[data-act=trwork-ok]').click(); })()""")
            H.settle(pg, 800)
            a['works'] = pg.evaluate(ROW)
            a['errs'] = errs
            b.close()
            print('A, B, C)', a)
            results.append(a['opts'] == ['liner notes (translator)', 'translator (release)', 'translator (works)'] and a['menu'] == 1 and [x[:2] for x in a['row']] == [['release', 'liner notes']])
            results.append([x[:2] for x in a['rel']] == [['release', 'translator']])
            results.append(a['works'] == [['work', 'translator', '1,3', False]] and not a['errs'])
            b, pg, errs = page(p, off=['S831'])
            d = {'opts': pg.evaluate(OPTS), 'menu': pg.locator('[data-question=Q007] [data-el=trwork]').count()}
            b.close()
            print('D)', d)
            results.append(d['opts'] == ['liner notes (translator)', 'translator (works)'] and d['menu'] == 0)
    finally:
        H.MAIN, H.ENTRIES_VIEW = main0, view0
        H.LTS.clear()
        H.LTS.update(lts0)
        H.LINKED.update(linked0)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_evnone3323():
    """Credits Importer 3.323.0 (collected item F-EVTRACKSNONE, rule S901; AE-3): the tracks of an event opened below its block ("by event") – Part Man's
    piano (②, track 2).
    A) "None" beside "All" and "Invert": the panel ticks none and says so ("No track ticked – … keep their tracks until you tick one"); the event keeps
       track 2 (its head "② Recording track 2"), no message (until 3.322.0 there was no "None").
    B) Track 4 ticked: the event on track 4, the hint gone.
    C) "Invert": tracks 1–3.
    D) "None", then the panel closed and opened again: tracks 1–3 as before, no hint.
    E) S901 off: "All" only (as until 3.322.0)."""
    orig, rel0 = join_release()
    H.discogs_release = rel0
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            H.ENTRIES_VIEW = 'matrix'
            for off in ([], ['S901']):
                H.RULES_OFF = list(off)
                ctx = H.new_context(b)
                pg, errs = H.open_mb_edit(ctx, companion=False)
                pg.on('dialog', lambda d: d.accept())
                pg.wait_for_selector('#dci-open', timeout=20000)
                H.open_dashboard(pg)
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
                H.settle(pg, 1500)
                part = sec_sel(pg, 'Part Man')
                pg.click(f'{part} th.dci-em-ev >> nth=1 >> [data-act=em-evopen]')
                H.settle(pg, 400)
                btns = pg.evaluate("(sel) => [...document.querySelectorAll(sel + ' .dci-em-evedit .dci-picker-actions button')].map(b => b.dataset.act)", part)
                hint = "(sel) => (document.querySelector(sel + ' .dci-em-evedit [data-el=em-evdraft]') || { textContent: '' }).textContent.trim()"
                msg = "[...document.querySelectorAll('.dci-msg')].map(m => m.textContent).join(' | ')"
                if off:
                    print('E) aus:', btns)
                    results.append(btns == ['em-evall'])
                    ctx.close()
                    continue
                pg.click(f'{part} .dci-em-evedit [data-act=em-evnone]')
                H.settle(pg, 400)
                a1 = pg.evaluate(EVEDIT, 'Part Man')
                h1 = pg.evaluate(hint, part)
                print('A)', btns, a1['tracks'] if a1 else None, a1['open'] if a1 else None, '|', h1, '|', pg.evaluate(msg))
                results.append(btns[:3] == ['em-evall', 'em-evnone', 'em-evinvert'] and bool(a1) and a1['tracks'] == [] and a1['open'] == ['② Recording track 2']
                               and h1.startswith('No track ticked') and 'at least one track' not in pg.evaluate(msg))
                pg.click(f'{part} .dci-em-evedit [data-f=em-evtrack][data-i="3"]')
                H.settle(pg, 400)
                b1 = pg.evaluate(EVEDIT, 'Part Man')
                print('B)', b1['tracks'] if b1 else None, b1['open'] if b1 else None, '|', pg.evaluate(hint, part))
                results.append(bool(b1) and b1['tracks'] == [3] and b1['open'] == ['② Recording track 4'] and not pg.evaluate(hint, part))
                pg.click(f'{part} .dci-em-evedit [data-act=em-evinvert]')
                H.settle(pg, 400)
                c1 = pg.evaluate(EVEDIT, 'Part Man')
                print('C)', c1['tracks'] if c1 else None, c1['open'] if c1 else None)
                results.append(bool(c1) and c1['tracks'] == [0, 1, 2])
                pg.click(f'{part} .dci-em-evedit [data-act=em-evnone]')
                H.settle(pg, 400)
                pg.click(f'{part} .dci-em-evedit [data-act=em-evopen]')
                H.settle(pg, 400)
                pg.click(f'{part} th.dci-em-ev >> nth=1 >> [data-act=em-evopen]')
                H.settle(pg, 400)
                d1 = pg.evaluate(EVEDIT, 'Part Man')
                print('D)', d1['tracks'] if d1 else None, '|', pg.evaluate(hint, part))
                results.append(bool(d1) and d1['tracks'] == [0, 1, 2] and not pg.evaluate(hint, part))
                print('Fehler:', errs)
                results.append(not errs)
                ctx.close()
        finally:
            H.RULES_OFF = []
            H.ENTRIES_VIEW = 'legacy'
            H.discogs_release = orig
            b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_evlasttick3324():
    """Credits Importer 3.324.0 (collected item F-EVLASTTICK, rule S910; S901, AE-3): the tracks of an event opened below its block ("by event") – Part
    Man's piano (②, track 2) – the last box taken off one by one.
    A) None ticked, a draft as "None": the panel says so ("No track ticked – … keep their tracks until you tick one"), the event keeps track 2, no message
       (until 3.323.0 the box stayed, "… needs at least one track").
    B) Track 4 ticked: the event on track 4, the hint gone.
    C) Its box taken off again, the panel closed and opened: track 4 as before, no hint.
    D) S910 off: the last box stays with the message (as until 3.323.0)."""
    orig, rel0 = join_release()
    H.discogs_release = rel0
    results = []
    hint = "(sel) => (document.querySelector(sel + ' .dci-em-evedit [data-el=em-evdraft]') || { textContent: '' }).textContent.trim()"
    msg = "[...document.querySelectorAll('.dci-msg')].map(m => m.textContent).join(' | ')"
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            H.ENTRIES_VIEW = 'matrix'
            for off in ([], ['S910']):
                H.RULES_OFF = list(off)
                ctx = H.new_context(b)
                pg, errs = H.open_mb_edit(ctx, companion=False)
                pg.on('dialog', lambda d: d.accept())
                pg.wait_for_selector('#dci-open', timeout=20000)
                H.open_dashboard(pg)
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
                H.settle(pg, 1500)
                part = sec_sel(pg, 'Part Man')
                pg.click(f'{part} th.dci-em-ev >> nth=1 >> [data-act=em-evopen]')
                H.settle(pg, 400)
                pg.click(f'{part} .dci-em-evedit [data-f=em-evtrack][data-i="1"]')
                H.settle(pg, 400)
                a1 = pg.evaluate(EVEDIT, 'Part Man')
                h1 = pg.evaluate(hint, part)
                m1 = pg.evaluate(msg)
                if off:
                    print('D) aus:', a1['tracks'] if a1 else None, '| Meldung:', 'at least one track' in m1)
                    results.append(bool(a1) and a1['tracks'] == [1] and 'at least one track' in m1 and not h1)
                    ctx.close()
                    continue
                print('A)', a1['tracks'] if a1 else None, a1['open'] if a1 else None, '|', h1, '|', m1)
                results.append(bool(a1) and a1['tracks'] == [] and a1['open'] == ['② Recording track 2'] and h1.startswith('No track ticked') and 'at least one track' not in m1)
                pg.click(f'{part} .dci-em-evedit [data-f=em-evtrack][data-i="3"]')
                H.settle(pg, 400)
                b1 = pg.evaluate(EVEDIT, 'Part Man')
                print('B)', b1['tracks'] if b1 else None, b1['open'] if b1 else None, '|', pg.evaluate(hint, part))
                results.append(bool(b1) and b1['tracks'] == [3] and b1['open'] == ['② Recording track 4'] and not pg.evaluate(hint, part))
                pg.click(f'{part} .dci-em-evedit [data-f=em-evtrack][data-i="3"]')
                H.settle(pg, 400)
                pg.click(f'{part} .dci-em-evedit [data-act=em-evopen]')
                H.settle(pg, 400)
                pg.click(f'{part} th.dci-em-ev >> nth=1 >> [data-act=em-evopen]')
                H.settle(pg, 400)
                c1 = pg.evaluate(EVEDIT, 'Part Man')
                print('C)', c1['tracks'] if c1 else None, '|', pg.evaluate(hint, part), '|', pg.evaluate(msg))
                results.append(bool(c1) and c1['tracks'] == [3] and not pg.evaluate(hint, part) and 'at least one track' not in pg.evaluate(msg))
                print('Fehler:', errs)
                results.append(not errs)
                ctx.close()
        finally:
            H.RULES_OFF = []
            H.ENTRIES_VIEW = 'legacy'
            H.discogs_release = orig
            b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_sametarget3338():
    """Credits Importer 3.338.0 (collected items F-SAMETARGET, F-SPACREDIT, decided 2026-12-16; rules S953, S954; S409, S412, Z-TRADC) – two frogs of a
    field recording (own test data), each linked to MusicBrainz's "[no artist]", credited by name (Discogs: "Laubfrosch (Hyla Arborea)", "Wasserfrosch
    (Rana Esculenta)"), each performer on both tracks; a third entry "Trad." on "[traditional]":
    A) Both entries have the box "the same entry of MusicBrainz … takes it once" with "Join – one credit for both", "Create an artist of its own",
       "Leave it"; the list to check has it twice (until 3.337.0 nothing – one of them was lost in silence).
    B) "Leave it" at the first: pressed; clicked again, not pressed – back.
    C) "Join" at the first: one entry left, its rows credited with both names ("Wasserfrosch (Rana Esculenta), Laubfrosch (Hyla Arborea)");
       staged: one performer relationship per recording, credited with both (S953: the credit of a special purpose artist kept – until 3.337.0
       none); "Trad." on "[traditional]" without a credit (as before). ↶ at the entry that stays: two entries again, each with its own credit.
    D) S953 and S954 off: no box; staged without credits."""
    orig = H.discogs_release
    gid = H.uid('dddddddd', 3390)
    arts0 = dict(H.ARTISTS)
    H.ARTISTS[3391] = (gid, '[no artist]')
    H.ARTISTS[3392] = (gid, '[no artist]')
    H.ARTISTS[3393] = (H.uid('dddddddd', 3393), '[traditional]')
    ex = lambda name, role, i, anv: {'name': name, 'anv': anv, 'role': role, 'tracks': '', 'id': i, 'join': ''}  # noqa: E731

    def rel():
        d = orig()
        d['extraartists'] = [ex('Hyla Arborea', 'Performer', 3391, 'Laubfrosch (Hyla Arborea)'), ex('Rana Esculenta', 'Performer', 3392, 'Wasserfrosch (Rana Esculenta)'),
                             ex('Traditional', 'Written-By', 3393, 'Trad.')]
        return d
    ENT = """(() => { const S = window.__S; return [...S.artists.values()].filter(a => !a.company && S.rows.some(r => r.artistKey === a.key)).map(a => [a.name, a.mbid || '',
      S.rows.filter(r => r.artistKey === a.key && r.level !== 'skip').map(r => r.credit || '')]); })()"""
    BOX = """() => [...document.querySelectorAll('section.dci-group')].map(s => [((s.querySelector('.dci-gname strong') || {}).textContent || '').trim(),
      !!s.querySelector('[data-el=sametarget]'), (s.querySelector('[data-act=st-no]') || {}).ariaPressed || ''])"""
    ADDED = """(() => MB.relationshipEditor.state.added.map((r) => [r.linkTypeID, (r.entity0 || {}).name || '', r.entity0_credit || '', (r.entity1 || {}).name || '']))()"""

    def entry_btn(pg, name, act):
        pg.evaluate("""([name, act]) => { const s = [...document.querySelectorAll('section.dci-group')].find(x => ((x.querySelector('.dci-gname strong') || {}).textContent || '')
          .trim() === name); s.querySelector(`[data-act="${act}"]`).click(); }""", [name, act])
        pg.wait_for_timeout(400)

    def run(p, off=()):
        main0 = H.MAIN
        H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
        H.RULES_OFF = list(off)
        try:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            out = {'ent0': pg.evaluate(ENT), 'box0': pg.evaluate(BOX), 'yell': pg.evaluate("(() => (window.__S.yellList || []).filter(x => x.kind === 'st' && !x.done).length)()"), 'errs': errs}
            names = [n for n, has, _ in out['box0'] if has]
            if names and not off:
                entry_btn(pg, names[0], 'st-no')
                out['boxNo'] = pg.evaluate(BOX)
                entry_btn(pg, names[0], 'st-no')
                out['boxBack'] = pg.evaluate(BOX)
                entry_btn(pg, names[0], 'st-join')
                H.wait_still(pg, "document.body.innerHTML", 10, 400)
                out['ent1'] = pg.evaluate(ENT)
                out['box1'] = pg.evaluate(BOX)
            H.stage(pg)
            out['added'] = pg.evaluate(ADDED)
            if names and not off and pg.evaluate("!!document.querySelector('[data-act=join-undo]')"):
                pg.click('[data-act=join-undo]')
                pg.wait_for_timeout(500)
                out['ent2'] = pg.evaluate(ENT)
            b.close()
            return out
        finally:
            H.RULES_OFF = []
            H.MAIN = main0
    results = []
    H.discogs_release = rel
    try:
        with sync_playwright() as p:
            on = run(p)
            off = run(p, ('S953', 'S954'))
    finally:
        H.discogs_release = orig
        H.ARTISTS.clear()
        H.ARTISTS.update(arts0)
    frogs = lambda ent: sorted((n, tuple(sorted(set(c)))) for n, mb, c in ent if mb == gid)  # noqa: E731
    print('A)', frogs(on['ent0']), on['box0'], 'Liste:', on['yell'])
    results.append(len(frogs(on['ent0'])) == 2 and sum(1 for _, has, _ in on['box0'] if has) == 2 and on['yell'] == 2)
    print('B)', on.get('boxNo'), on.get('boxBack'))
    pressed = lambda bx: [pr for _, has, pr in bx if has]  # noqa: E731
    results.append('true' in pressed(on.get('boxNo') or []) and 'true' not in pressed(on.get('boxBack') or []))
    both = {'Laubfrosch (Hyla Arborea)', 'Wasserfrosch (Rana Esculenta)'}
    f1 = frogs(on.get('ent1') or [])
    perf = [x for x in on['added'] if x[1] == '[no artist]']
    trad = [x for x in on['added'] if x[1] == '[traditional]']
    print('C)', f1, perf, trad, '| ↶:', frogs(on.get('ent2') or []))
    one = len(f1) == 1 and len(f1[0][1]) == 1 and set(f1[0][1][0].split(', ')) == both
    results.append(one and perf and all(set(c.split(', ')) == both for _, _, c, _ in perf) and len(perf) == len({x[3] for x in perf})
                   and all(not c for _, _, c, _ in trad) and not any(has for _, has, _ in on.get('box1') or []))
    results.append(sorted(c for _, cs in frogs(on.get('ent2') or []) for c in cs) == sorted(both))
    perf0 = [x for x in off['added'] if x[1] == '[no artist]']
    print('D)', off['box0'], perf0)
    results.append(not any(has for _, has, _ in off['box0']) and perf0 and all(not c for _, _, c, _ in perf0))
    print('Fehler:', on['errs'] + off['errs'])
    results.append(not on['errs'] and not off['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_plurals3339():
    """Credits Importer 3.339.0 (collected items F-PLURALES, F-PLURALASK, F-PLURALTRACKS, decided 2026-12-16; rules S955 – S957; S005, S585, Q002) –
    Discogs credits (own test data) on the four tracks:
    A) "Guitars" (Mia Sund) asks "Which guitar?" (until 3.338.0 not asked – only "Guitar" and "Gitarren" were); "Guitar" (Per Lind) asks as before.
    B) "electric guitar" answered: the box of the plural with the answers to tick; "acoustic guitar" ticked too – a second row; both credited “guitars”.
    C) The tracks of each answer: electric guitar on 1, 2; acoustic guitar on 3 – track 4 has no answer: a row "guitar" credited “guitars” for it;
       acoustic guitar on 3, 4 – that row gone.
    D) "electric guitar" off again: acoustic guitar stays alone (its tracks); the last answer stays.
    E) "Guitar" (singular) answered: no box (one answer, as before).
    F) S955 – S957 off: "Guitars" is not asked, as until 3.338.0."""
    orig = H.discogs_release
    ex = lambda name, role, i: {'name': name, 'anv': '', 'role': role, 'tracks': '1 to 4', 'id': i, 'join': ''}  # noqa: E731

    def rel():
        d = orig()
        d['extraartists'] = [ex('Mia Sund', 'Guitars', 3391), ex('Per Lind', 'Guitar', 3392)]
        return d
    ROWS = """(name) => { const S = window.__S; return S.rows.filter(r => (S.artists.get(r.artistKey) || {}).name === name && r.level !== 'skip')
      .map(r => [r.primaryText || '', [...(r.tracks || [])].sort().map(i => i + 1).join(','), r.roleCredit || '', !!r.pluralRest]); }"""
    SEC = """(name) => [...document.querySelectorAll('section.dci-group')].find(s => [...s.querySelectorAll('.dci-gname strong')].some(st => [st.dataset.name, st.textContent.trim()].includes(name)))"""

    def click(pg, name, sel):
        ok = pg.evaluate(f"([name, sel]) => {{ const s = ({SEC})(name); const b = s && s.querySelector(sel); if (b) b.click(); return !!b; }}", [name, sel])
        pg.wait_for_timeout(400)
        return ok

    def asks(pg, name):
        return pg.evaluate(f"(name) => {{ const s = ({SEC})(name); return !!(s && s.querySelector('[data-act=instr-pick][data-instr=\"electric guitar\"]')); }}", name)

    def box(pg, name):
        return pg.evaluate(f"""(name) => {{ const s = ({SEC})(name); const b = s && s.querySelector('[data-el=plural]'); return b ? [...b.querySelectorAll('[data-act=pl-pick]')]
          .map(x => [x.textContent.trim(), x.getAttribute('aria-pressed')]) : null; }}""", name)

    def run(p, off=()):
        main0 = H.MAIN
        H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
        H.RULES_OFF = list(off)
        out = {}
        try:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            out['askMia'], out['askPer'] = asks(pg, 'Mia Sund'), asks(pg, 'Per Lind')
            out['errs'] = errs
            if off:
                b.close()
                return out
            click(pg, 'Mia Sund', '[data-act=instr-pick][data-instr="electric guitar"]')
            out['box1'] = box(pg, 'Mia Sund')
            click(pg, 'Mia Sund', '[data-act=pl-pick][data-v="acoustic guitar"]')
            out['rows2'] = pg.evaluate(ROWS, 'Mia Sund')
            # electric guitar: tracks 1, 2 (3 and 4 off); acoustic guitar: track 3 (1, 2, 4 off)
            for v, t in (('electric guitar', 2), ('electric guitar', 3), ('acoustic guitar', 0), ('acoustic guitar', 1), ('acoustic guitar', 3)):
                pg.evaluate(f"""([name, v, t]) => {{ const s = ({SEC})(name); const o = [...s.querySelectorAll('.dci-pl-opt')].find(x => x.querySelector(`[data-v="${{v}}"]`));
                  o.querySelector(`[data-act=pl-track][data-t="${{t}}"]`).click(); }}""", ['Mia Sund', v, t])
                pg.wait_for_timeout(300)
            out['rows3'] = pg.evaluate(ROWS, 'Mia Sund')
            pg.evaluate(f"""([name]) => {{ const s = ({SEC})(name); const o = [...s.querySelectorAll('.dci-pl-opt')].find(x => x.querySelector('[data-v="acoustic guitar"]'));
              o.querySelector('[data-act=pl-track][data-t="3"]').click(); }}""", ['Mia Sund'])
            pg.wait_for_timeout(300)
            out['rows4'] = pg.evaluate(ROWS, 'Mia Sund')
            click(pg, 'Mia Sund', '[data-act=pl-pick][data-v="electric guitar"]')
            out['rows5'] = pg.evaluate(ROWS, 'Mia Sund')
            click(pg, 'Mia Sund', '[data-act=pl-pick][data-v="acoustic guitar"]')
            out['rows6'] = pg.evaluate(ROWS, 'Mia Sund')
            click(pg, 'Per Lind', '[data-act=instr-pick][data-instr="electric guitar"]')
            out['boxPer'] = box(pg, 'Per Lind')
            b.close()
            return out
        finally:
            H.RULES_OFF = []
            H.MAIN = main0
    results = []
    H.discogs_release = rel
    try:
        with sync_playwright() as p:
            on = run(p)
            off = run(p, ('S955', 'S956', 'S957'))
    finally:
        H.discogs_release = orig
    print('A)', on['askMia'], on['askPer'])
    results.append(on['askMia'] and on['askPer'])
    print('B)', on.get('box1'), on.get('rows2'))
    results.append(on.get('box1') and sorted(on['rows2']) == [['acoustic guitar', '1,2,3,4', 'guitars', False], ['electric guitar', '1,2,3,4', 'guitars', False]])
    print('C)', on.get('rows3'), on.get('rows4'))
    results.append(sorted(on.get('rows3') or []) == [['acoustic guitar', '3', 'guitars', False], ['electric guitar', '1,2', 'guitars', False], ['guitar', '4', 'guitars', True]]
                   and sorted(on.get('rows4') or []) == [['acoustic guitar', '3,4', 'guitars', False], ['electric guitar', '1,2', 'guitars', False]])
    print('D)', on.get('rows5'), on.get('rows6'))
    results.append(on.get('rows5') and len(on['rows5']) == 2 and sorted(on['rows5'])[0][0] == 'acoustic guitar' and on.get('rows6') == on.get('rows5'))
    print('E)', on.get('boxPer'))
    results.append(on.get('boxPer') is None)
    print('F) aus:', off['askMia'], off['askPer'])
    results.append(not off['askMia'] and off['askPer'])
    print('Fehler:', on['errs'] + off['errs'])
    results.append(not on['errs'] and not off['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_entryreset3341():
    """Credits Importer 3.341.0 (collected items F-ENTRYRESET, F-ENTRYSRC, decided 2026-12-16; rules S960, S962; S948, S409, S412, S339) – a Discogs
    release (own test data): Jane Doe "Guitar, Bass" and "Producer" without tracks, "Vocals" on track 1; Kim Roe "Drums"; the notes "Recorded on
    12 May 1999." The date matrix applied (every row its date).
    A) Jane Doe changed many ways: the producer on the release level, a credit written, the bass row removed, a row added by hand, Kim Roe joined
       into her; the quick switch "Instruments → release level" (S339) switched on afterwards. "↶ Import": her rows as the import gives them now –
       guitar and bass on the release level (S339 as it stands, its row on the recordings), the vocals on track 1, the producer on the recordings, no
       credit, no row of her own – the performances with the date of the matrix (S948); Kim Roe an entry of her own again (the join undone, not remembered); the message has "↷ Restore".
    B) "↷ Restore": the state before (the join, the credit, the rows) again.
    C) Linked by hand to another artist of MusicBrainz, then "↶ Import": the link of the import again; an artist "created" here stays linked.
    D) Two sources (S962): a text added (＋ Add a source) names Jane Doe "Mixed by" – her head has two logos as switches; Discogs off: the rows only
       Discogs gives on Skip ("Left out at the entry: only Discogs gives it"), the mix (the text's) stays; on again: back. The source switched off,
       "↶ Import" switches it on again, the row taken from the text stays.
    E) S960 and S962 off: no "↶ Import", the logos are no switches.
    (3.347.0, S974) right after the import no "↶ Import" (nothing changed yet); the changes made by the case's own code count as changes (erTouched).
    (3.347.0, S975) the logos of the head links again, Ctrl/⌘ + click their switch; "↶ Import" in D switches the text – added after the import – off:
    its mix on Skip."""
    import copy
    orig = H.discogs_release
    arts0 = dict(H.ARTISTS)
    J, K = H.uid('dddddddd', 3411), H.uid('dddddddd', 3412)
    OTHER = H.uid('dddddddd', 3419)
    H.ARTISTS[3411] = (J, 'Jane Doe')
    lts0, linked0 = copy.deepcopy(H.LTS), copy.deepcopy({k: H.LINKED.get(k) for k in ('link_type', 'link_attribute_type')})
    H.lt(44, H.uid('1aaa0000', 44), 'instrument', 'artist', 'release', (14, 1, 194, 596))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    ex = lambda name, role, i, t='': {'name': name, 'anv': '', 'role': role, 'tracks': t, 'id': i, 'join': ''}  # noqa: E731

    def rel():
        d = orig()
        d['notes'] = 'Recorded on 12 May 1999.'
        d['extraartists'] = [ex('Jane Doe', 'Guitar, Bass', 3411), ex('Jane Doe', 'Producer', 3411), ex('Jane Doe', 'Vocals', 3411, '1'), ex('Kim Roe', 'Drums', 3412)]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    ROWS = """(name) => { const S = window.__S; return S.rows.filter(r => (S.artists.get(r.artistKey) || {}).name === name).map(r => [r.level, r.primaryText || (r.types || []).join('+'),
      r.credit || '', r.date && r.date.by ? [r.date.by, r.date.bm, r.date.bd].join('-') : '', [...(r.tracks || [])].sort().join('.'), r.manual ? 'own' : ''].join('|')).sort(); }"""
    ENT = "(() => [...window.__S.artists.values()].filter(a => window.__S.rows.some(r => r.artistKey === a.key)).map(a => a.name).sort())()"
    MSG = "(() => [...document.querySelectorAll('#dci-overlay [data-act=drop-undo]')].map(b => b.textContent.trim()))()"
    SEC = "(name) => [...document.querySelectorAll('section.dci-group')].find(s => ((s.querySelector('.dci-gname strong') || {}).textContent || '').trim() === name)"

    def run(p, off=()):
        main0 = H.MAIN
        H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
        H.MAIN = H.MAIN.replace('  function joinByHand(o, m) {', '  window.__dciJoin = (a, b) => joinByHand(S.artists.get(a), S.artists.get(b));\n  window.__dciDraw = () => { renderGroups(); refresh(); };\n  function joinByHand(o, m) {', 1)
        H.RULES_OFF, H.JOIN_DATES, H.DATE_WHOLE = list(off), None, None
        out = {}
        try:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            pg, errs = H.open_mb_edit(H.new_context(b), companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            pg.evaluate("document.querySelector('[data-act=dm-apply]').click()")
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            out['r0'] = pg.evaluate(ROWS, 'Jane Doe')
            out['btn'] = pg.evaluate(f"(() => {{ const s = ({SEC})('Jane Doe'); return s ? [...s.querySelectorAll('[data-act=entry-reset]')].map(b => b.textContent.trim()) : null; }})()")
            if off:
                out['sw'] = pg.evaluate("document.querySelectorAll('[data-act=esrc-toggle]').length")
                out['errs'] = errs
                b.close()
                return out
            # A) many changes
            pg.evaluate("""(() => { const S = window.__S; const a = [...S.artists.values()].find(x => x.name === 'Jane Doe'); const k = [...S.artists.values()].find(x => x.name === 'Kim Roe');
              const mine = S.rows.filter(r => r.artistKey === a.key);
              const prod = mine.find(r => (r.types || []).includes('producer')); prod.level = 'release'; prod.levelTouched = true;
              const gtr = mine.find(r => /guitar/i.test(r.primaryText || '')); gtr.credit = 'J. Doe'; gtr.creditTouched = true;
              S.rows = S.rows.filter(r => !(r.artistKey === a.key && /bass/i.test(r.primaryText || '')));
              S.rows.push({ ...gtr, id: 'r-own-1', tracks: new Set([0]), manual: true, primaryText: 'banjo', credit: '' });
              window.__dciJoin(k.key, a.key); window.__dciDraw(); })()""")
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            out['r1'] = pg.evaluate(ROWS, 'Jane Doe')
            out['e1'] = pg.evaluate(ENT)
            # the quick switch S339 on (for this import), in "Mapping rules"
            pg.click('.dci-head [data-act=rules]')
            pg.wait_for_selector('#dci-rules [data-qs-toggle=S339]')
            pg.evaluate("document.querySelector('#dci-rules [data-qs-toggle=S339]').click()")
            H.settle(pg, 300)
            pg.keyboard.press('Escape')
            H.settle(pg, 300)
            out['r1b'] = pg.evaluate(ROWS, 'Jane Doe')
            pg.evaluate(f"({SEC})('Jane Doe').querySelector('[data-act=entry-reset]').click()")
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            out['r2'] = pg.evaluate(ROWS, 'Jane Doe')
            out['k2'] = pg.evaluate(ROWS, 'Kim Roe')
            out['e2'] = pg.evaluate(ENT)
            out['m2'] = pg.evaluate(MSG)
            out['merges2'] = pg.evaluate("Object.keys(localStorage).filter(k => k.startsWith('dci-entry-merges:')).map(k => localStorage.getItem(k)).join('')")
            # B) ↷
            pg.evaluate("[...document.querySelectorAll('#dci-overlay [data-act=drop-undo]')].pop().click()")
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            out['r3'] = pg.evaluate(ROWS, 'Jane Doe')
            out['e3'] = pg.evaluate(ENT)
            # C) linked by hand to another artist, then ↶ Import; "created" stays
            pg.evaluate(f"""(() => {{ const S = window.__S; const a = [...S.artists.values()].find(x => x.name === 'Jane Doe');
              Object.assign(a, {{ mbid: '{OTHER}', mbName: 'Jane Doe (2)', matchTouched: true, status: 'manual', erTouched: true }}); window.__dciDraw(); }})()""")
            pg.evaluate(f"({SEC})('Jane Doe').querySelector('[data-act=entry-reset]').click()")
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            out['c1'] = pg.evaluate("(() => { const a = [...window.__S.artists.values()].find(x => x.name === 'Jane Doe'); return [a.mbid, a.status, !!a.matchTouched]; })()")
            pg.evaluate(f"""(() => {{ const S = window.__S; const a = [...S.artists.values()].find(x => x.name === 'Jane Doe');
              Object.assign(a, {{ mbid: '{OTHER}', mbName: 'Jane Doe (new)', matchTouched: true, status: 'created', erTouched: true }}); window.__dciDraw(); }})()""")
            pg.evaluate(f"({SEC})('Jane Doe').querySelector('[data-act=entry-reset]').click()")
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            out['c2'] = pg.evaluate("(() => { const a = [...window.__S.artists.values()].find(x => x.name === 'Jane Doe'); return [a.mbid, a.status]; })()")
            # D) a second source
            H.open_supp(pg)
            pg.click('[data-act=supp-text]')
            H.settle(pg, 200)
            pg.fill('[data-f=text-src]', 'Mixed by Jane Doe')
            pg.click('[data-act=supp-text-load]')
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Added source/.test(li.textContent))", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            pg.evaluate("(() => { const x = document.querySelector('[data-act=supp-apply]'); if (x && !x.disabled) x.click(); })()")
            H.wait_still(pg, "document.body.innerHTML", 15, 500)
            out['d0'] = pg.evaluate("(window.__S.supp && window.__S.supp.taken || []).length")
            SW = f"(() => {{ const s = ({SEC})('Jane Doe'); return s ? [...s.querySelectorAll('[data-act=esrc-toggle], [data-el=origins] [data-sw=entry]')].map(b => b.dataset.src + ':' + b.getAttribute('aria-pressed')) : []; }})()"
            out['d1'] = pg.evaluate(SW)
            out['d1r'] = pg.evaluate(ROWS, 'Jane Doe')
            if out['d1']:
                pg.evaluate(f"(b => b.dataset.act === 'esrc-toggle' ? b.click() : b.dispatchEvent(new MouseEvent('click', {{ bubbles: true, cancelable: true, ctrlKey: true }})))(({SEC})('Jane Doe').querySelector('[data-act=esrc-toggle][data-src=dg], [data-el=origins] [data-sw=entry][data-src=dg]'))")
                H.wait_still(pg, "document.body.innerHTML", 10, 400)
                out['d2'] = pg.evaluate(SW)
                out['d2r'] = pg.evaluate(ROWS, 'Jane Doe')
                out['d2n'] = pg.evaluate(f"(() => [...({SEC})('Jane Doe').querySelectorAll('[data-el=esrcoff]')].map(x => x.textContent.trim()))()")
                pg.evaluate(f"(b => b.dataset.act === 'esrc-toggle' ? b.click() : b.dispatchEvent(new MouseEvent('click', {{ bubbles: true, cancelable: true, ctrlKey: true }})))(({SEC})('Jane Doe').querySelector('[data-act=esrc-toggle][data-src=dg], [data-el=origins] [data-sw=entry][data-src=dg]'))")
                H.wait_still(pg, "document.body.innerHTML", 10, 400)
                out['d3r'] = pg.evaluate(ROWS, 'Jane Doe')
                pg.evaluate(f"(b => b.dataset.act === 'esrc-toggle' ? b.click() : b.dispatchEvent(new MouseEvent('click', {{ bubbles: true, cancelable: true, ctrlKey: true }})))(({SEC})('Jane Doe').querySelector('[data-act=esrc-toggle][data-src=dg], [data-el=origins] [data-sw=entry][data-src=dg]'))")
                H.wait_still(pg, "document.body.innerHTML", 10, 400)
                pg.evaluate(f"({SEC})('Jane Doe').querySelector('[data-act=entry-reset]').click()")
                H.wait_still(pg, "document.body.innerHTML", 10, 400)
                out['d4'] = pg.evaluate(SW)
                out['d4r'] = pg.evaluate(ROWS, 'Jane Doe')
            out['errs'] = errs
            b.close()
            return out
        finally:
            H.RULES_OFF, H.JOIN_DATES, H.DATE_WHOLE = [], False, False
            H.MAIN = main0
    results = []
    H.discogs_release = rel
    try:
        with sync_playwright() as p:
            on = run(p)
            off = run(p, ('S960', 'S962'))
    finally:
        H.discogs_release = orig
        H.ARTISTS.clear()
        H.ARTISTS.update(arts0)
        H.LTS.clear()
        H.LTS.update(lts0)
        for k, v in linked0.items():
            H.LINKED[k] = v
    for k, v in on.items():
        print(k, v)
    print('off', off)
    results.append(on['btn'] == [])  # ([F-RESETWHEN] 3.347.0, S974) nothing changed yet
    results.append(on['r0'] == ['recording|bass||1999-05-12|0.1.2.3|', 'recording|guitar||1999-05-12|0.1.2.3|', 'recording|producer|||0.1.2.3|', 'recording|vocal||1999-05-12|0|'])
    results.append(on['r1'] != on['r0'] and on['e1'] == ['Jane Doe'])
    r2 = on['r2']
    results.append(r2 == ['recording|instrument||1999-05-12|0.1.2.3|', 'recording|producer|||0.1.2.3|', 'recording|vocal||1999-05-12|0|', 'release|bass||1999-05-12|0.1.2.3|',
                          'release|guitar||1999-05-12|0.1.2.3|'])
    results.append(on['e2'] == ['Jane Doe', 'Kim Roe'] and bool(on['k2']) and on['m2'] == ['↷ Restore'] and 'Kim' not in on['merges2'] and on['merges2'] in ('', '[]', 'null'))
    results.append(on['r3'] == on['r1b'] and on['e3'] == ['Jane Doe'])
    results.append(on['c1'] == [J, 'found', False] or (on['c1'][0] == J and not on['c1'][2]))
    results.append(on['c2'] == [OTHER, 'created'])
    if on.get('d1'):
        results.append(sorted(on['d1']) == ['dg:true', 'text:true'])
        results.append(sorted(on['d2']) == ['dg:false', 'text:true'] and any(x.startswith('recording|mix|') for x in on['d2r'])
                       and all(x.startswith('skip|') for x in on['d2r'] if '|mix|' not in x) and len(on['d2n']) >= 3
                       and on['d2n'][0] == 'Left out at the entry: only Discogs gives it (its switch is off)')
        # ([F-SRCTOGGLE] 3.347.0, S975) "↶ Import" switches the text – added after the import – off: its mix on Skip
        results.append(on['d3r'] == on['d1r'] and sorted(on['d4']) == ['dg:true', 'text:false'] and any(x.startswith('skip|mix|') for x in on['d4r'])
                       and not any(x.startswith('skip|') for x in on['d4r'] if '|mix|' not in x))
    else:
        results.append(False)
    results.append(not on['errs'])
    results.append(off['btn'] == [] and off['sw'] == 0 and not off['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_entryresetremember3341():
    """Credits Importer 3.341.0 (collected item F-ENTRYRESET; rule S960; 146) – ⚙ "Remember changes" on; Jane Doe "Guitar" and "Producer" (own test
    data); her producer on the release level and her guitar credited "J. Doe":
    A) The page loaded again: both changes come back (as before).
    B) "↶ Import": the rows as the import gives them; the page loaded again: they stay so – the changes of the entry are forgotten (until 3.340.0 there
       was no way to forget the changes of one entry)."""
    orig = H.discogs_release
    arts0 = dict(H.ARTISTS)
    H.ARTISTS[3421] = (H.uid('dddddddd', 3421), 'Jane Doe')

    def rel():
        d = orig()
        d['extraartists'] = [{'name': 'Jane Doe', 'anv': '', 'role': r, 'tracks': '', 'id': 3421, 'join': ''} for r in ('Guitar', 'Producer')]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    ROWS = """(() => { const S = window.__S; return S.rows.filter(r => (S.artists.get(r.artistKey) || {}).name === 'Jane Doe').map(r => [r.level, r.primaryText || (r.types || []).join('+'),
      r.credit || ''].join('|')).sort(); })()"""
    SEC = "[...document.querySelectorAll('section.dci-group')].find(s => ((s.querySelector('.dci-gname strong') || {}).textContent || '').trim() === 'Jane Doe')"
    main0 = H.MAIN
    rem0 = H.REMEMBER
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    H.MAIN = H.MAIN.replace('  function joinByHand(o, m) {', '  window.__dciDraw = () => { renderGroups(); refresh(); };\n  function joinByHand(o, m) {', 1)
    H.REMEMBER = True
    H.discogs_release = rel
    results = []
    out = {}
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())

            def load():
                pg.evaluate(f"sessionStorage.removeItem('dci-log:{H.REL}')")  # ("Import complete" of this import)
                pg.wait_for_selector('#dci-open', timeout=20000)
                H.open_dashboard(pg)
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
                H.wait_still(pg, "document.body.innerHTML", 10, 400)
            load()
            out['r0'] = pg.evaluate(ROWS)
            pg.evaluate("""(() => { const S = window.__S; const a = [...S.artists.values()].find(x => x.name === 'Jane Doe'); const mine = S.rows.filter(r => r.artistKey === a.key);
              const prod = mine.find(r => (r.types || []).includes('producer')); prod.level = 'release'; prod.levelTouched = true;
              const gtr = mine.find(r => /guitar/i.test(r.primaryText || '')); gtr.credit = 'J. Doe'; gtr.creditTouched = true; window.__dciDraw(); })()""")
            pg.wait_for_timeout(1600)
            out['r1'] = pg.evaluate(ROWS)
            pg.evaluate(f"sessionStorage.removeItem('dci-log:{H.REL}')")
            pg.reload()
            pg.add_script_tag(content=H.MAIN)
            load()
            out['r2'] = pg.evaluate(ROWS)
            pg.evaluate(f"{SEC}.querySelector('[data-act=entry-reset]').click()")
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            pg.wait_for_timeout(1600)
            out['r3'] = pg.evaluate(ROWS)
            pg.evaluate(f"sessionStorage.removeItem('dci-log:{H.REL}')")
            pg.reload()
            pg.add_script_tag(content=H.MAIN)
            load()
            out['r4'] = pg.evaluate(ROWS)
            out['errs'] = errs
            ctx.close()
            b.close()
    finally:
        H.MAIN = main0
        H.REMEMBER = rem0
        H.discogs_release = orig
        H.ARTISTS.clear()
        H.ARTISTS.update(arts0)
    print(out)
    results.append(out['r1'] != out['r0'] and out['r2'] == out['r1'])
    results.append(out['r3'] == out['r0'] and out['r4'] == out['r0'] and not out['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


LC_DUMP = """async () => { const db = await new Promise((res) => { const r = indexedDB.open('dci-lookups', 1); r.onupgradeneeded = () => r.result.createObjectStore('kv', { keyPath: 'k' });
  r.onsuccess = () => res(r.result); r.onerror = () => res(null); }); if (!db) return [];
  return await new Promise((res) => { const r = db.transaction('kv').objectStore('kv').getAll(); r.onsuccess = () => res(r.result.map(x => [x.k, x.at, x.t])); r.onerror = () => res([]); }); }"""
LC_AGE = """async ([part, ms]) => { const db = await new Promise((res) => { const r = indexedDB.open('dci-lookups', 1); r.onsuccess = () => res(r.result); });
  const all = await new Promise((res) => { const r = db.transaction('kv').objectStore('kv').getAll(); r.onsuccess = () => res(r.result); });
  const hit = all.filter(x => x.k.includes(part)); await new Promise((res) => { const tx = db.transaction('kv', 'readwrite'); hit.forEach(x => tx.objectStore('kv').put({ ...x, at: Date.now() - ms }));
  tx.oncomplete = res; }); return hit.length; }"""


def lc_release(label=7001):
    """A Discogs release (own test data): Jane Doe (linked by her Discogs page), the notes "Mastered by Sam Lee. Mixed by Nobody Known." – two
    artists "Sam Lee" in MusicBrainz, none "Nobody Known"; the label of the release `label`."""
    orig = H.discogs_release
    S1, S2 = H.uid('dddddddd', 3421), H.uid('dddddddd', 3422)

    def rel():
        d = orig()
        d['notes'] = 'Mastered by Sam Lee.\nMixed by Nobody Known.'
        d['extraartists'] = [{'name': 'Jane Doe', 'anv': '', 'role': 'Guitar', 'tracks': '', 'id': 3420, 'join': ''}]
        d['companies'] = []
        d['labels'] = [{'name': 'Test Label', 'catno': 'TL 1', 'id': label, 'entity_type_name': 'Label'}]
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    return orig, rel, S1, S2


def case_lookupcache3342():
    """Credits Importer 3.342.0 (collected item F-LOOKUPCACHE, decided 2026-12-16; rule S963; S557) – the look-ups kept in the browser (IndexedDB
    "dci-lookups", a day by default):
    A) The first import asks MusicBrainz (the link of Jane Doe, the searches of "Sam Lee" and "Nobody Known"); kept: the link and "Sam Lee" – not
       "Nobody Known" (nothing found).
    B) The page loaded again: no request for the link or "Sam Lee" (only "Nobody Known" asked again); the log says "… look-ups from the store".
    C) A kept answer used 23 hours after its last use: from the store, its time starts again; 25 hours: asked again.
    D) An entry opened to be changed in MusicBrainz from the dashboard (its edit page): what names its MBID goes.
    E) ⚙ Settings → General → Stored: "Keep look-ups for 1 day", the number kept; "More" → "Clear stored …" → "Look-ups": nothing kept.
    F) S963 off: the page loaded again asks MusicBrainz as the first time."""
    orig, rel, S1, S2 = lc_release()
    J = H.uid('dddddddd', 3420)
    arts0 = dict(H.ARTISTS)
    H.ARTISTS[3420] = (J, 'Jane Doe')
    search0 = {k: list(v) for k, v in H.MB_SEARCH.items()}
    H.MB_SEARCH.setdefault('artist', [])
    H.MB_SEARCH['artist'] += [{'id': S1, 'name': 'Sam Lee', 'disambiguation': 'drummer', 'score': 100}, {'id': S2, 'name': 'Sam Lee', 'disambiguation': 'engineer', 'score': 100}]
    lc0 = H.LOOKUP_CACHE
    H.LOOKUP_CACHE = True
    H.discogs_release = rel
    LOG = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    results = []
    out = {}
    try:
        with sync_playwright() as p:
            def session(off=()):
                b = p.chromium.launch(args=H.LAUNCH_ARGS)
                ctx = H.new_context(b)
                reqs = []
                ctx.on('request', lambda r: reqs.append(r.url))
                H.RULES_OFF = list(off)
                try:
                    pg, errs = H.open_mb_edit(ctx, companion=False)
                finally:
                    H.RULES_OFF = []
                pg.on('dialog', lambda d: d.accept())

                def load(first=True):
                    # (the log of the tab forgotten: "Import complete" of this import, not of the one before)
                    pg.evaluate(f"sessionStorage.removeItem('dci-log:{H.REL}')")
                    if not first:
                        pg.reload()
                        pg.add_script_tag(content=H.MAIN)
                    pg.wait_for_selector('#dci-open', timeout=20000)
                    del reqs[:]
                    H.open_dashboard(pg)
                    H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
                    H.wait_still(pg, "document.body.innerHTML", 10, 500)
                    pg.wait_for_timeout(500)
                    return {'url': len([u for u in reqs if '/ws/2/url' in u]), 'sam': len([u for u in reqs if '/ws/2/artist?' in u and 'sam' in u.lower()]),
                            'nobody': len([u for u in reqs if '/ws/2/artist?' in u and 'nobody' in u.lower()])}
                return b, ctx, pg, errs, load
            b, ctx, pg, errs, load = session()
            out['a'] = load()
            out['a_keys'] = [k for k, _, _ in pg.evaluate(LC_DUMP)]
            out['b'] = load(False)
            out['b_log'] = [x for x in pg.evaluate(LOG) if 'look-ups from the store' in x]
            # C) 23 hours: from the store; 25 hours: asked again (aged on the release page – no script there that uses the store meanwhile)
            def age(ms):
                pg.goto(f'https://musicbrainz.org/release/{H.REL}')
                n = pg.evaluate(LC_AGE, ['url?', ms])
                pg.evaluate(f"sessionStorage.removeItem('dci-log:{H.REL}')")
                pg.goto(f'https://musicbrainz.org/release/{H.REL}/edit-relationships')
                pg.add_script_tag(content=H.MAIN)
                return n
            age(23 * 3600000)
            out['c1'] = load(True)
            out['c1_at'] = [round((pg.evaluate('Date.now()') - at) / 3600000) for k, at, _ in pg.evaluate(LC_DUMP) if 'url?' in k]
            age(25 * 3600000)
            out['c2'] = load(True)
            # D) Sam Lee (engineer) opened to be changed: what names it goes
            before = [k for k, _, t in pg.evaluate(LC_DUMP) if S2 in t]
            t_forget = pg.evaluate('Date.now()')
            pg.evaluate(f"""(() => {{ const a = document.createElement('a'); a.href = '/artist/{S2}/edit'; a.addEventListener('click', (e) => e.preventDefault());
              document.querySelector('#dci-overlay .dci-body').appendChild(a); a.click(); a.remove(); }})()""")
            pg.wait_for_timeout(500)
            # (what names it and was kept before: gone – an answer asked anew afterwards may be kept again)
            out['d'] = [len(before), len([k for k, at, t in pg.evaluate(LC_DUMP) if S2 in t and at < t_forget])]
            # E) ⚙ Settings, "More"
            H.open_settings(pg, 'general')
            pg.wait_for_timeout(400)
            out['e1'] = pg.evaluate("""(() => { const s = document.querySelector('[data-set=lc-hours]'); const c = document.querySelector('[data-el=lc-count]');
              return [s ? s.options[s.selectedIndex].textContent : null, c ? c.textContent : null, !!document.querySelector('[data-act=stored-clear-all]')]; })()""")
            pg.evaluate("document.querySelector('[data-act=head-more]').click()")
            pg.wait_for_timeout(200)
            pg.evaluate("document.querySelector('[data-act=stored-clear]').click()")
            pg.wait_for_timeout(300)
            out['e2'] = pg.evaluate("[...document.querySelectorAll('[data-ask]')].map(b => b.dataset.ask + ':' + b.textContent.trim())")
            pg.evaluate("(document.querySelector('[data-ask=lookups]') || { click() {} }).click()")
            pg.wait_for_timeout(600)
            out['e3'] = len(pg.evaluate(LC_DUMP))
            out['errs'] = errs
            b.close()
            # F) off
            b, ctx, pg, errs2, load = session(off=('S963', 'S964'))
            out['f1'] = load()
            out['f2'] = load(False)
            out['f_keys'] = len(pg.evaluate(LC_DUMP))
            out['errs2'] = errs2
            b.close()
    finally:
        H.discogs_release = orig
        H.LOOKUP_CACHE = lc0
        H.ARTISTS.clear()
        H.ARTISTS.update(arts0)
        H.MB_SEARCH.clear()
        H.MB_SEARCH.update(search0)
    for k, v in out.items():
        print(k, v)
    results.append(out['a']['url'] >= 1 and out['a']['sam'] >= 1 and out['a']['nobody'] >= 1)
    results.append(any(k.startswith('mb|url?') for k in out['a_keys']) and any(k.startswith('mb|artist?') and 'sam' in k.lower() for k in out['a_keys'])
                   and not any('nobody' in k.lower() for k in out['a_keys']))
    results.append(out['b']['url'] == 0 and out['b']['sam'] == 0 and out['b']['nobody'] >= 1 and bool(out['b_log']))
    results.append(out['c1']['url'] == 0 and out['c1_at'] and max(out['c1_at']) == 0 and out['c2']['url'] >= 1)
    results.append(out['d'][0] >= 1 and out['d'][1] == 0)
    results.append(out['e1'][0] == '1 day' and out['e1'][1] and out['e1'][1].endswith('kept') and out['e1'][2]
                   and 'lookups:Look-ups' in out['e2'] and 'works:Works' in out['e2'] and 'all:All' in out['e2'] and out['e3'] == 0)
    results.append(out['f1'] == out['f2'] and out['f2']['url'] >= 1 and out['f_keys'] == 0)
    results.append(not out['errs'] and not out['errs2'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_lookuplinks3342():
    """Credits Importer 3.342.0 (collected item F-LOOKUPCACHE; rules S964, S960) – a name of the notes linked by hand is remembered with the page it
    came from (own test data: "Mastered by Sam Lee." on a release of the Discogs label 7001; two artists "Sam Lee" in MusicBrainz):
    A) "Sam Lee (engineer)" chosen by hand; the page loaded again: Sam Lee linked to it at once, "linked as on <date>" (the change remembered for
       the release says the same).
    B) Linked to the other Sam Lee (drummer) by hand meanwhile – remembered so –, "↶ Import": linked as a new import brings it now, to the drummer
       ("linked as on <date>").
    C) A release of another label: not linked – "Sam Lee (drummer)", chosen last, the first suggestion, "chosen on <date>".
    D) S964 off: not linked by it ("set manually" as remembered for the release), no "chosen on"."""
    orig, rel, S1, S2 = lc_release()
    arts0 = dict(H.ARTISTS)
    search0 = {k: list(v) for k, v in H.MB_SEARCH.items()}
    H.MB_SEARCH.setdefault('artist', [])
    H.MB_SEARCH['artist'] += [{'id': S1, 'name': 'Sam Lee', 'disambiguation': 'drummer', 'score': 100}, {'id': S2, 'name': 'Sam Lee', 'disambiguation': 'engineer', 'score': 100}]
    lc0 = H.LOOKUP_CACHE
    H.LOOKUP_CACHE = True
    main0 = H.MAIN
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    H.MAIN = H.MAIN.replace('  function joinByHand(o, m) {', '  window.__dciDraw = () => { renderGroups(); refresh(); };\n  function joinByHand(o, m) {', 1)
    SEC = "[...document.querySelectorAll('section.dci-group')].find(s => ((s.querySelector('.dci-gname strong') || {}).textContent || '').trim() === 'Sam Lee')"
    SAM = f"""(() => {{ const a = [...window.__S.artists.values()].find(x => x.name === 'Sam Lee'); const s = {SEC};
      return [a.mbid || '', a.status, s && s.querySelector('[data-el=match-via]') ? s.querySelector('[data-el=match-via]').textContent.trim() : '',
        (a.nameHits || []).map(h => h.mbid), s ? [...s.querySelectorAll('[data-el=lc-sugg]')].map(x => x.textContent.trim()) : []]; }})()"""
    results = []
    out = {}
    try:
        with sync_playwright() as p:
            def run(rel1, off=(), steps=True):
                H.discogs_release = rel1
                b = p.chromium.launch(args=H.LAUNCH_ARGS)
                ctx = H.new_context(b)
                H.RULES_OFF = list(off)
                try:
                    pg, errs = H.open_mb_edit(ctx, companion=False)
                finally:
                    H.RULES_OFF = []
                pg.on('dialog', lambda d: d.accept())

                def load(first=True):
                    pg.evaluate(f"sessionStorage.removeItem('dci-log:{H.REL}')")
                    if not first:
                        pg.reload()
                        pg.add_script_tag(content=H.MAIN)
                    pg.wait_for_selector('#dci-open', timeout=20000)
                    H.open_dashboard(pg)
                    H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
                    H.wait_still(pg, "document.body.innerHTML", 10, 500)
                load()
                o = {'0': pg.evaluate(SAM)}
                pg.evaluate(f"{SEC}.querySelector('[data-act=name-use][data-mbid=\"{S2}\"]').click()")
                H.wait_still(pg, "document.body.innerHTML", 10, 400)
                pg.wait_for_timeout(600)
                o['1'] = pg.evaluate(SAM)
                return b, pg, errs, load, o
            b, pg, errs, load, o = run(rel)
            out['a0'], out['a1'] = o['0'], o['1']
            load(False)
            out['a2'] = pg.evaluate(SAM)
            # B) the other Sam Lee by hand, then ↶ Import
            pg.evaluate(f"""(() => {{ const a = [...window.__S.artists.values()].find(x => x.name === 'Sam Lee');
              Object.assign(a, {{ mbid: '{S1}', mbName: 'Sam Lee', mbComment: 'drummer', status: 'manual', matchTouched: true, erTouched: true }}); window.__dciDraw(); }})()""")
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            out['b1'] = pg.evaluate(SAM)
            pg.evaluate(f"{SEC}.querySelector('[data-act=entry-reset]').click()")
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            out['b2'] = pg.evaluate(SAM)
            out['errs'] = errs
            # C) another label, the same browser
            ctx = pg.context
            _, rel2, _, _ = lc_release(label=7002)
            H.discogs_release = rel2
            pg.evaluate(f"sessionStorage.removeItem('dci-log:{H.REL}')")
            pg.reload()
            pg.add_script_tag(content=H.MAIN)
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 500)
            out['c'] = pg.evaluate(SAM)
            b.close()
            # D) off
            b, pg, errs2, load, o = run(rel, off=('S964',))
            load(False)
            out['d'] = pg.evaluate(SAM)
            out['errs2'] = errs2
            b.close()
    finally:
        H.discogs_release = orig
        H.LOOKUP_CACHE = lc0
        H.MAIN = main0
        H.ARTISTS.clear()
        H.ARTISTS.update(arts0)
        H.MB_SEARCH.clear()
        H.MB_SEARCH.update(search0)
    for k, v in out.items():
        print(k, v)
    results.append(out['a0'][0] == '' and S2 in out['a0'][3] and out['a1'][0] == S2)
    results.append(out['a2'][0] == S2 and out['a2'][1] in ('linked', 'manual') and out['a2'][2].startswith('linked as on '))
    results.append(out['b1'][0] == S1 and out['b2'][0] == S1 and out['b2'][2].startswith('linked as on '))
    results.append(out['c'][0] == '' and out['c'][3][:1] == [S1] and len(out['c'][4]) == 1 and out['c'][4][0].startswith('chosen on '))
    results.append(not out['d'][2].startswith('linked as on') and not out['d'][4])
    results.append(not out['errs'] and not out['errs2'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def lr3344_run(p, off=()):
    """A Discogs release with companies credited like people: a radio as "Producer [Recording Produced By]" and "Recorded By", another as "Producer",
    a studio as "Mixed By [Stereo]", a radio under "Companies" as "Produced By"; each switched to a label as by hand."""
    if 'window.__S = {' not in H.MAIN:
        H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    orig = H.discogs_release

    def ex(n, r, i):
        return {'name': n, 'anv': '', 'role': r, 'tracks': '', 'id': i, 'join': ''}

    def rel():
        d = orig()
        d['extraartists'] = [ex('Radio Nord', 'Producer [Recording Produced By]', 3601), ex('Radio Nord', 'Recorded By', 3601), ex('Radio Sued', 'Producer', 3602),
                             ex('Mix Haus', 'Mixed By [Stereo]', 3603), ex('Bass Man', 'Bass', 3604)]
        d['companies'] = [{'name': 'Radio West', 'entity_type_name': 'Produced By', 'id': 9101, 'catno': ''}]
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    keep = {k: H.MB_SEARCH.get(k) for k in ('label', 'artist')}
    H.discogs_release = rel
    H.MB_SEARCH['label'] = [{'id': H.uid('eeeeeeee', 3600 + k), 'name': n, 'disambiguation': '', 'score': 100} for k, n in enumerate(['Radio Nord', 'Radio Sued', 'Mix Haus', 'Radio West'])]
    H.MB_SEARCH['artist'] = list(keep['artist'] or []) + [{'id': H.uid('ffffffff', 3610), 'name': 'Radio Sued', 'disambiguation': 'the radio', 'score': 100, 'type': 'Other'}]
    H.RULES_OFF = list(off)
    try:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 1500)
        for name in ('Radio Nord', 'Radio Sued', 'Mix Haus'):
            pg.evaluate("""(nm) => { const S = window.__S; const a = [...S.artists.values()].find(x => x.name === nm && !x.lpFrom);
              const g = a && document.querySelector(`[data-group="${a.key}"]`); const sel = g && g.querySelector('select[data-f=match-kind]');
              if (sel) { sel.value = 'label'; sel.dispatchEvent(new Event('change', { bubbles: true })); } }""", name)
            H.settle(pg, 1200)
        H.settle(pg, 2000)
        st = pg.evaluate("""(() => { const S = window.__S; return [...S.artists.values()].filter(a => /^(Radio|Mix Haus)/.test(a.name || '')).map(a => [a.name, a.company ? a.entityType : 'artist',
          S.rows.filter(r => r.artistKey === a.key).map(r => [(r.types || []).join('/'), r.level, (r.notes || []).includes('labelProducer')]), (a.candidates || []).length + (a.nameHits || []).length]); })()""")
        b.close()
        return st, errs
    finally:
        H.discogs_release = orig
        H.RULES_OFF = []
        for k, v in keep.items():
            if v is None:
                H.MB_SEARCH.pop(k, None)
            else:
                H.MB_SEARCH[k] = v


def case_labelrole3344():
    """Credits Importer 3.344.0 (collected item F-LABELROLE, decided 2026-12-18; rule S969; S193, C020, C021, C036):
    A) "Radio Nord" ("Producer [Recording Produced By]", "Recorded By") switched to a label: "Recorded By" the label's "recording"; the producer goes to a
       new artist entry "Radio Nord" beside it, said at the row (MusicBrainz has no producer of a label; until 3.343.0 on Skip at the label).
    B) "Radio Sued" (only "Producer") switched to a label: the entry is an artist again, its producer said so; looked up by its name (a hit offered).
    C) "Mix Haus" ("Mixed By [Stereo]") as a label: "mix" (its details apart).
    D) "Radio West" (Companies: "Produced By", C036 – no MusicBrainz entry with its link, so far asked as a label, "misc" when linked so): an artist
       with its producer, said so – without a switch.
    E) S969 off: "Radio Sued" stays a label, its producer "misc" as until 3.343.0."""
    results = []
    with sync_playwright() as p:
        st, errs = lr3344_run(p)
        off, _ = lr3344_run(p, off=['S969'])
    for e in st:
        print('  ', e)
    nord = [e for e in st if e[0] == 'Radio Nord']
    sued = [e for e in st if e[0] == 'Radio Sued']
    mix = [e for e in st if e[0] == 'Mix Haus']
    west = [e for e in st if e[0] == 'Radio West']
    lab = [e for e in nord if e[1] == 'label']
    art = [e for e in nord if e[1] == 'artist']
    print('A)', nord)
    results.append(len(lab) == 1 and lab[0][2] == [['recording', 'recording', False]] and len(art) == 1 and len(art[0][2]) == 1 and art[0][2][0][0] == 'producer'
                   and art[0][2][0][1] != 'skip' and art[0][2][0][2])
    print('B)', sued)
    results.append(len(sued) == 1 and sued[0][1] == 'artist' and sued[0][2] and sued[0][2][0][0] == 'producer' and sued[0][2][0][2] and sued[0][3] >= 1)
    print('C)', mix)
    results.append(len(mix) == 1 and mix[0][1] == 'label' and mix[0][2] and mix[0][2][0][0] == 'mix' and mix[0][2][0][1] != 'skip')
    print('D)', west)
    results.append(len(west) == 1 and west[0][1] == 'artist' and west[0][2] and west[0][2][0][0] == 'producer' and west[0][2][0][2])
    sued_off = [e for e in off if e[0] == 'Radio Sued']
    print('E) aus:', sued_off)
    results.append(len(sued_off) == 1 and sued_off[0][1] == 'label' and sued_off[0][2] and sued_off[0][2][0][0] == 'misc')
    print('Fehler:', errs)
    results.append(not errs)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_autoskipwhy3345():
    """Credits Importer 3.345.0 (collected item F-AUTOSKIPWHY, decided 2026-12-18; rule S970; S905):
    A) An entry whose only role is set on Skip (Photo Guy, "Skip" of its row): greyed (S905) and, beside its "Skip", "all roles left out" with the
       reason in its tooltip ("photography: set on Skip by hand"); the other entries have no such line.
    B) The role taken again: the line goes.
    C) S970 off: greyed, no line."""
    if 'window.__S = {' not in H.MAIN:
        H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    ST = """(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Photo Guy');
      const w = g && g.querySelector('.dci-ghead-r [data-el=autoskip-why]');
      return { grey: !!(g && g.classList.contains('dci-gautoskip')), text: w ? w.textContent : null, title: w ? w.title : null, aria: w ? w.getAttribute('aria-label') : null,
        others: document.querySelectorAll('[data-el=autoskip-why]').length }; })()"""

    def run(p, off=()):
        H.RULES_OFF = list(off)
        try:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
        finally:
            H.RULES_OFF = []
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 1200)
        sel = sec_sel(pg, 'Photo Guy')
        pg.click(f'{sel} tr.dci-row [data-act=level][data-level=skip]')
        H.settle(pg, 1500)
        a = pg.evaluate(ST)
        pg.click(f'{sel} tr.dci-row [data-act=level][data-level=release]')
        H.settle(pg, 1500)
        c = pg.evaluate(ST)
        b.close()
        return a, c, errs
    results = []
    with sync_playwright() as p:
        a, c, errs = run(p)
        o, _, _ = run(p, off=['S970'])
    print('A)', a)
    results.append(a['grey'] and a['text'] == 'all roles left out' and 'set on Skip by hand' in (a['title'] or '') and a['title'].startswith('photography')
                   and (a['aria'] or '').startswith('all roles left out: ') and a['others'] == 1)
    print('B)', c)
    results.append(not c['grey'] and c['text'] is None and c['others'] == 0)
    print('C) aus:', o)
    results.append(o['grey'] and o['text'] is None)
    print('Fehler:', errs)
    results.append(not errs)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_levelcycle3345():
    """Credits Importer 3.345.0 (collected item F-LEVELCYCLE, decided 2026-12-18; rule S971; item 81, Z-CLV):
    A) Matrix view, a publisher (Pub Co, label – work): its level a button "Work" (next: "Release"); a click: its row on "Release", the entry not
       greyed (until 3.344.0 "Work" → "Skip": the entry greyed).
    B) An event of a person (Bob Producer, producer): "Recording" → "Release" → "Recording" (not "Skip"); one level only (a performer's event): the word,
       no button.
    C) S971 off: "Work" → "Skip", the event through "Skip", as until 3.344.0."""
    if 'window.__S = {' not in H.MAIN:
        H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    PUBLV = """() => { const S = window.__S; const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Pub Co');
      return [S.rows.filter(r => (S.artists.get(r.artistKey) || {}).name === 'Pub Co').map(r => r.level), !!(g && g.classList.contains('dci-gautoskip'))]; }"""
    PUB = """() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Pub Co');
      const b = g && g.querySelector('[data-act=level-next]'); return b ? [b.dataset.level, b.dataset.next] : null; }"""

    def run(p, off=()):
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            H.ENTRIES_VIEW = 'matrix'
            H.RULES_OFF = list(off)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False, view='compact')
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 1200)
            pub = [pg.evaluate(PUB)]
            pg.evaluate("""() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Pub Co');
              const b = g && g.querySelector('[data-act=level-next]'); if (b) b.click(); }""")
            H.settle(pg, 600)
            pub.append(pg.evaluate(PUBLV))
            solo = sec_sel(pg, 'Bob Producer')
            one = pg.evaluate("(sel) => [!!document.querySelector(sel + ' .dci-em-lvone'), !!document.querySelector(sel + ' [data-act=em-evlevel-next]')]", sec_sel(pg, 'Bass Man'))
            ev = [pg.evaluate("(sel) => { const b = document.querySelector(sel + ' [data-act=em-evlevel-next][data-n=\"1\"]'); return b ? b.dataset.level : null; }", solo)]
            for k in range(2):
                pg.evaluate("(sel) => { const b = document.querySelector(sel + ' [data-act=em-evlevel-next][data-n=\"1\"]'); if (b) b.click(); }", solo)
                H.settle(pg, 500)
                ev.append(pg.evaluate("(sel) => { const b = document.querySelector(sel + ' [data-act=em-evlevel-next][data-n=\"1\"]'); return b ? b.dataset.level : null; }", solo))
            return pub, ev, errs, one
        finally:
            b.close()
            H.ENTRIES_VIEW = None
            H.RULES_OFF = []
    results = []
    with sync_playwright() as p:
        pub, ev, errs, one = run(p)
        pub0, ev0, _, one0 = run(p, off=['S971'])
    print('A) Pub Co:', pub)
    results.append(pub[0] == ['work', 'release'] and pub[1] == [['release'], False])
    print('B) Bob Producer:', ev, '| Bass Man (eine Ebene):', one)
    results.append(ev == ['recording', 'release', 'recording'] and one == [True, False])
    print('C) aus:', pub0, ev0, one0)
    results.append(pub0[0] == ['work', 'skip'] and pub0[1] == [['skip'], True] and 'skip' in ev0 and one0 == [False, True])
    print('Fehler:', errs)
    results.append(not errs)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_leavewarn3345():
    """Credits Importer 3.345.0 (collected item F-LEAVEWARN, decided 2026-12-18; rule S972):
    A) Before an import the page does not ask; after it (roles to stage) it asks – the browser's question when the page is reloaded; also with
       "Remember changes" on.
    B) "Enter edit" (the form of the edit note submitted): no question.
    C) Nothing to lose (every role on Skip, nothing staged): no question.
    D) ⚙ Settings → General → Import → "Ask before the page goes …" off: no question; S972 off: none."""
    if 'window.__S = {' not in H.MAIN:
        H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    ASK = "(() => { const e = new Event('beforeunload', { cancelable: true }); window.dispatchEvent(e); return e.defaultPrevented; })()"
    results = []
    keep = H.LEAVE_WARN
    H.LEAVE_WARN = True
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.wait_for_selector('#dci-open', timeout=20000)
            before = pg.evaluate(ASK)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 1200)
            after = pg.evaluate(ASK)
            remember = pg.evaluate("localStorage.getItem('dci-remember-on')")
            # the browser's own question (a click first: the browser asks only after one)
            seen = []
            pg.on('dialog', lambda d: (seen.append(d.type), d.dismiss()))
            pg.click('#dci-overlay .dci-ghead .dci-gname', timeout=5000)
            try:
                pg.reload(timeout=4000)
            except Exception:
                pass
            H.settle(pg, 800)
            still = pg.evaluate("!!document.querySelector('#dci-overlay') && !document.querySelector('#dci-overlay').hidden")
            print('A) vorher:', before, '| nach dem Import:', after, '| Remember:', remember, '| Frage des Browsers:', seen, '| Seite geblieben:', still)
            results.append(before is False and after is True and remember == 'true' and 'beforeunload' in seen and still)
            # B) "Enter edit"
            pg.evaluate("""() => { document.body.insertAdjacentHTML('beforeend', '<form id="dci-t-form" onsubmit="return false"><textarea name="rel.edit_note"></textarea><button type="submit">Enter edit</button></form>'); }""")
            pg.evaluate("document.querySelector('#dci-t-form button').click()")
            sent = pg.evaluate(ASK)
            pg.evaluate("() => { window.__S.leaveOkUntil = 0; window.__S.leaveEditAt = 0; }")
            again = pg.evaluate(ASK)
            print('B) nach Enter edit:', sent, '| die Seite wieder benutzt:', again)
            results.append(sent is False and again is True)
            # C) nothing to lose
            pg.evaluate("() => { const keep = window.__S.rows.map(r => r.level); window.__keep = keep; window.__S.rows.forEach(r => { r.level = 'skip'; }); }")
            none = pg.evaluate(ASK)
            pg.evaluate("() => { window.__S.rows.forEach((r, k) => { r.level = window.__keep[k]; }); }")
            print('C) nichts zu verlieren:', none)
            results.append(none is False)
            # D) the setting off
            H.open_settings(pg, 'general')
            cbx = pg.locator('[data-set=leave-warn]')
            have = cbx.count() == 1 and cbx.is_checked()
            cbx.uncheck()
            H.settle(pg, 400)
            off = pg.evaluate(ASK)
            stored = pg.evaluate("localStorage.getItem('dci-leave-warn')")
            print('D) Schalter:', have, '| aus:', off, stored)
            results.append(have and off is False and stored == 'false')
            print('Fehler:', errs)
            results.append(not errs)
            b.close()
    finally:
        H.LEAVE_WARN = keep
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_linertranslator3349():
    """Credits Importer 3.349.0 (collected item F-LANGVERSION, decided 2026-12-18; rule S598 extended; S943, Q007) – Discogs "Liner Notes – Bea Moll",
    "Translated By – Uma Rossi", "Guitar – Gil Gray" (own test data), the entries as a matrix by event, MusicBrainz's liner notes with the attribute
    translator:
    A) ▾ at Bea Moll's chip "liner notes": "☐ translator (translated liner notes)" above the levels; a click: the attribute on (☑ in the menu); again:
       off.
    B) Uma Rossi (the question Q007 answered "liner notes (translator)" at once): ☑ in the menu of her chip; a click: off – liner notes without it.
    C) Neighbour: the chip of the guitar has no such entry.
    D) S598 off: no ▾, no switch."""
    import copy
    lts0, linked0 = copy.deepcopy(H.LTS), copy.deepcopy({k: H.LINKED.get(k) for k in ('link_type', 'link_attribute_type')})
    attrs0 = copy.deepcopy(H.ATTRS)
    H.attr(1018, 'translator', 1018)
    H.LTS[24]['attributes']['1018'] = {'min': 0, 'max': None}
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    orig = H.discogs_release
    main0 = H.MAIN
    view0 = H.ENTRIES_VIEW
    ex = lambda name, role, i: {'name': name, 'anv': '', 'role': role, 'tracks': '', 'id': i, 'join': ''}  # noqa: E731

    def rel():
        d = orig()
        d['extraartists'] = [ex('Bea Moll', 'Liner Notes', 5201), ex('Uma Rossi', 'Translated By', 5202), ex('Gil Gray', 'Guitar', 5203)]
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    SEC = "(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name); return g ? 'section[data-group=\"' + g.dataset.group + '\"]' : ''; }"
    FLAGS = "(name) => window.__S.rows.filter(r => (window.__S.artists.get(r.artistKey) || {}).name === name && r.level !== 'skip').map(r => (r.types || []).join('+') + ':' + [...r.flags].sort().join(','))"
    MENU = "(sel) => { const b = document.querySelector(sel + ' [data-act=em-chipattr]'); return b ? [b.getAttribute('aria-pressed'), b.textContent.replace(/\\s+/g, ' ').trim()] : null; }"

    def go(off=()):
        H.discogs_release = rel
        H.ENTRIES_VIEW = 'matrix'
        with sync_playwright() as p:
            H.RULES_OFF = list(off)
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            try:
                pg, errs = H.open_mb_edit(H.new_context(b), companion=False, view='compact')
            finally:
                H.RULES_OFF = []
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            o = {}

            def menu(name):
                sec = pg.evaluate(SEC, name)
                btn = pg.locator(f'{sec} .dci-em-chip .dci-em-chiplv, {sec} .dci-em-chip .dci-em-chipq').first
                if not btn.count():
                    return sec, None
                if btn.get_attribute('aria-expanded') != 'true':
                    btn.evaluate('b => b.click()')
                    pg.wait_for_timeout(150)
                    H.wait_still(pg, "document.body.innerHTML", 10, 300)
                return sec, pg.evaluate(MENU, sec)

            def toggle(sec):
                pg.evaluate("(sel) => document.querySelector(sel + ' [data-act=em-chipattr]').click()", sec)
                pg.wait_for_timeout(150)
                H.wait_still(pg, "document.body.innerHTML", 10, 300)
            sec, o['b0'] = menu('Bea Moll')
            if o['b0']:
                toggle(sec)
                o['b1'] = pg.evaluate(FLAGS, 'Bea Moll')
                o['bchip'] = pg.evaluate("(sel) => document.querySelector(sel + ' .dci-em-chipname').textContent.replace(/\\s+/g, ' ').trim()", sec)
                _, o['b1m'] = menu('Bea Moll')
                toggle(sec)
                o['b2'] = pg.evaluate(FLAGS, 'Bea Moll')
            sec, o['u0'] = menu('Uma Rossi')
            o['u0f'] = pg.evaluate(FLAGS, 'Uma Rossi')
            if o['u0']:
                toggle(sec)
                o['u1'] = pg.evaluate(FLAGS, 'Uma Rossi')
            _, o['g0'] = menu('Gil Gray')
            o['lv'] = pg.evaluate("document.querySelectorAll('.dci-em-chiplv, .dci-em-chipq').length")
            o['errs'] = errs
            b.close()
            return o
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    try:
        on = go()
        off = go(('S598',))
    finally:
        H.discogs_release = orig
        H.MAIN = main0
        H.ENTRIES_VIEW = view0
        H.LTS.clear()
        H.LTS.update(lts0)
        H.ATTRS.clear()
        H.ATTRS.update(attrs0)
        for k, v in linked0.items():
            H.LINKED[k] = v
    print('A)', on.get('b0'), on.get('b1'), on.get('bchip'), on.get('b1m'), on.get('b2'))
    results = [on.get('b0') == ['false', '☐ translator (translated liner notes)'] and on.get('b1') == ['liner notes:translator']
               and on.get('b1m') == ['true', '☑ translator (translated liner notes)'] and on.get('b2') == ['liner notes:']]
    print('B)', on.get('u0'), on.get('u0f'), on.get('u1'))
    results.append(on.get('u0') == ['true', '☑ translator (translated liner notes)'] and on.get('u0f') == ['liner notes:translator'] and on.get('u1') == ['liner notes:'])
    print('C)', on.get('g0'))
    results.append(on.get('g0') is None)
    print('D) aus:', off.get('b0'), off.get('lv'))
    results.append(off.get('b0') is None)
    print('Fehler:', on['errs'] + off['errs'])
    results.append(not on['errs'] and not off['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_affil3349():
    """Credits Importer 3.349.0 (collected items F-AFFILKIND, F-AFFILPLACE, decided 2026-12-18; rule S262 extended; S127, S735, S313, S571) – Discogs
    "Producer [Concert Production] – Tallmoor" and notes (own test data, read as every free text): "Concert production: Marta Ilves (Tallmoor)",
    "Mastering: Ann Mixer (StudioKAI)", "Mastered at Abbey Lane", "Mixing: Tom Rand (Elmhouse)", "Recorded at Casa Verda", "Guitar: Wojciech Stecko
    (Mindheal)", "Mixed by Frank Jacobsen – Nord Studio":
    A) The kind of each name in brackets by the person's roles, a button at the entry: Tallmoor a label (producer; until 3.348.0 an artist name),
       StudioKAI a place, Elmhouse a place (mixing), Mindheal an artist (guitar – searched as before, S127).
    B) Tallmoor of Discogs: no entry of its own while the bracket is a label (its producer row on Skip, said why).
    C) StudioKAI: held on Skip – another place of mastering is named (Abbey Lane): "This is the studio of Ann Mixer, but another place of this work is
       named …" with "Take anyway" (until 3.348.0 "mastered at" twice); Elmhouse "mixed at" stays (only a place of the recording named); Nord Studio
       after the dash (S735) too.
    D) "Take anyway" at StudioKAI: mastered at on the release, it stays taken.
    E) Marta Ilves's button: Place (nothing of a studio), Artist – Tallmoor of Discogs an artist of its own (its producer row back), Label again.
       Tom Rand's button: Artist – Elmhouse "mixed at" on Skip ("as an artist – no place"); Label; Place – back.
    F) A text added later ("＋ Add a source") names "Mixed at Studio Nord": Elmhouse and Nord Studio held on Skip with "Take anyway".
    G) S262 off: Tallmoor the artist name of Marta Ilves (S127, as until 3.348.0), StudioKAI mastered at beside Abbey Lane, Tallmoor of
       Discogs a producer of its own."""
    import json
    orig = H.discogs_release
    main0 = H.MAIN
    NOTES = ('Concert production: Marta Ilves (Tallmoor)\nMastering: Ann Mixer (StudioKAI)\nMastered at Abbey Lane\nMixing: Tom Rand (Elmhouse)\n'
             'Recorded at Casa Verda\nGuitar: Wojciech Stecko (Mindheal)\nMixed by Frank Jacobsen – Nord Studio\n')

    def rel():
        d = orig()
        d['notes'] = NOTES
        d['extraartists'] = [{'name': 'Tallmoor', 'anv': '', 'role': 'Producer [Concert Production]', 'tracks': '', 'id': 5301, 'join': ''}]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    NAMES = ('Marta Ilves', 'Ann Mixer', 'Tom Rand', 'Wojciech Stecko', 'Frank Jacobsen', 'Tallmoor', 'StudioKAI', 'Abbey Lane', 'Elmhouse', 'Casa Verda', 'Nord Studio', 'Studio Nord')
    ROWS = """(names) => { const S = window.__S; return S.rows.filter(r => names.includes((S.artists.get(r.artistKey) || {}).name)).map(r => [(S.artists.get(r.artistKey) || {}).name,
      (r.types || []).join('+'), r.level, r.apKind ? 'kind:' + r.apKind : r.apAsk ? 'ask' : r.affilSame ? 'same' : r.uncrTaken ? 'taken' : ''].join(' | ')).sort(); }"""
    KINDS = """() => [...document.querySelectorAll('[data-el=affil-note]')].map(n => [n.closest('section.dci-group').querySelector('.dci-gname strong').textContent.trim(),
      n.querySelector('[data-act=affil-kind]') ? n.querySelector('[data-act=affil-kind]').textContent.trim() : ''])"""
    ASKS = "[...document.querySelectorAll('[data-el=uncr]')].map(n => [n.closest('section.dci-group').querySelector('.dci-gname strong').textContent.trim(), n.textContent.replace(/\\s+/g, ' ').trim()])"
    SEC = "(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name); return g ? 'section[data-group=\\\"' + g.dataset.group + '\\\"]' : ''; }"

    def go(off=()):
        H.discogs_release = rel
        with sync_playwright() as p:
            H.RULES_OFF = list(off)
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            try:
                pg, errs = H.open_mb_edit(H.new_context(b), companion=False, view='full')
            finally:
                H.RULES_OFF = []
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 500)

            def click(js):
                pg.evaluate(js)
                pg.wait_for_timeout(150)
                H.wait_still(pg, "document.body.innerHTML", 10, 400)

            def kind(name):
                click("(n => { const s = (%s)(n); document.querySelector(s + ' [data-act=affil-kind]').click(); })(%s)" % (SEC, json.dumps(name)))
                return [pg.evaluate(KINDS), pg.evaluate(ROWS, list(NAMES))]
            o = {'k0': pg.evaluate(KINDS), 'r0': pg.evaluate(ROWS, list(NAMES)), 'a0': pg.evaluate(ASKS),
                 'why': pg.evaluate("(n => { const s = (%s)(n); const g = s && document.querySelector(s); return g ? g.innerHTML.replace(/\\s+/g, ' ') : ''; })('Tallmoor')" % SEC)}
            if not off:
                click("(n => { const s = (%s)(n); document.querySelector(s + ' [data-el=uncr] [data-act=uncr-take]').click(); })('StudioKAI')" % SEC)
                o['r1'] = pg.evaluate(ROWS, list(NAMES))
                o['m'] = [kind('Marta Ilves') for _ in range(3)]
                o['t'] = [kind('Tom Rand') for _ in range(3)]
                H.open_supp(pg)
                pg.click('[data-act=supp-text]')
                H.settle(pg, 200)
                pg.fill('[data-f=text-src]', 'Mixed at Studio Nord')
                pg.click('[data-act=supp-text-load]')
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Added source/.test(li.textContent))", 60)
                H.wait_still(pg, "document.body.innerHTML", 10, 400)
                click("(() => { const x = document.querySelector('[data-act=supp-apply]'); if (x && !x.disabled) x.click(); })()")
                H.wait_still(pg, "document.body.innerHTML", 15, 500)
                o['r2'] = pg.evaluate(ROWS, list(NAMES))
            o['errs'] = errs
            b.close()
            return o
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    try:
        on = go()
        off = go(('S262',))
    finally:
        H.discogs_release = orig
        H.MAIN = main0
    results = []
    print('A)', on['k0'])
    results.append(sorted(on['k0']) == [['Ann Mixer', 'Place'], ['Marta Ilves', 'Label'], ['Tom Rand', 'Place'], ['Wojciech Stecko', 'Artist']])
    r0 = on['r0']
    print('   Zeilen:', r0)
    print('B)', [x for x in r0 if x.startswith('Tallmoor')])
    results.append([x for x in r0 if x.startswith('Tallmoor')] == ['Tallmoor | producer | skip | same'] and 'the name in brackets after Marta Ilves' in on['why'])
    print('C)', on['a0'])
    results.append('StudioKAI | mastered at | skip | ask' in r0 and 'Abbey Lane | mastered at | release | ' in r0 and 'Elmhouse | mixed at | recording | ' in r0
                   and 'Nord Studio | mixed at | recording | ' in r0
                   and any(n == 'StudioKAI' and 'This is the studio of Ann Mixer, but another place of this work is named (Abbey Lane: mastered at)' in t for n, t in on['a0']))
    print('D)', [x for x in on.get('r1', []) if x.startswith('StudioKAI')])
    results.append([x for x in on.get('r1', []) if x.startswith('StudioKAI')] == ['StudioKAI | mastered at | release | taken'])
    m, t = on.get('m') or [], on.get('t') or []
    km = [dict((n, k) for n, k in x[0])['Marta Ilves'] for x in m]
    el = [[y for y in x[1] if y.startswith('Tallmoor')] for x in m]
    print('E) Marcela:', km, el)
    kt = [dict((n, k) for n, k in x[0])['Tom Rand'] for x in t]
    elm = [[y for y in x[1] if y.startswith('Elmhouse')] for x in t]
    print('   Tom:', kt, elm)
    results.append(km == ['Place', 'Artist', 'Label'] and el == [['Tallmoor | producer | skip | same'], ['Tallmoor | producer | recording | '], ['Tallmoor | producer | skip | same']]
                   and kt == ['Artist', 'Label', 'Place'] and elm == [['Elmhouse | mixed at | skip | kind:artist'], ['Elmhouse | mixed at | skip | kind:label'], ['Elmhouse | mixed at | recording | ']])
    print('F)', [x for x in on.get('r2', []) if x.split(' | ')[0] in ('Elmhouse', 'Studio Nord', 'Nord Studio')])
    results.append('Elmhouse | mixed at | skip | ask' in on.get('r2', []) and 'Studio Nord | mixed at | recording | ' in on.get('r2', [])
                   and 'Nord Studio | mixed at | skip | ask' in on.get('r2', []))
    print('G) aus:', off['k0'], [x for x in off['r0'] if x.split(' | ')[0] in ('StudioKAI', 'Abbey Lane', 'Tallmoor')])
    results.append(off['k0'] == [] and 'Abbey Lane | mastered at | release | ' in off['r0'] and 'Tallmoor | producer | recording | ' in off['r0'])
    print('Fehler:', on['errs'] + off['errs'])
    results.append(not on['errs'] and not off['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_kindkeep3352():
    """Credits Importer 3.352.0 (collected item F-AFFILKEEP, decided 2026-12-19; S262, S056 as S940) – Discogs notes "Mastering: Ann Mixer (StudioKAI)"
    and the credit "Producer [Concert Produced By] – Sol Festival De Verano" (own test data), ⚙ Settings → Remember on:
    A) The name in brackets switched by hand: Place → Artist; the festival: Event → Label.
    B) The page loaded again: StudioKAI an artist, the festival a label – as chosen (until 3.351.0 back to Place and Event); the log says so.
    C) The kind clicked once more (Label), then "↶ Import" at Ann Mixer: the kind as the import gives it (Place), forgotten – the next page has Place
       again.
    D) Remember off: the next page has Place and Event (nothing kept)."""
    import json
    orig = H.discogs_release

    def rel():
        d = orig()
        d['notes'] = 'Mastering: Ann Mixer (StudioKAI)\nRecorded at Casa Verda\n'
        d['extraartists'] = [{'name': 'Sol Festival De Verano', 'anv': '', 'role': 'Producer [Concert Produced By]', 'tracks': '', 'id': 5351, 'join': ''}]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    KINDS = """() => [...document.querySelectorAll('[data-el=affil-note] [data-act=affil-kind], [data-el=fest-kind]')].map(n => [n.closest('section.dci-group').querySelector('.dci-gname strong').textContent.trim(),
      n.textContent.trim()])"""
    SEC = "(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name); return g ? 'section[data-group=\\\"' + g.dataset.group + '\\\"]' : ''; }"
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"

    def page(ctx):
        pg, errs = H.open_mb_edit(ctx, companion=False, view='full')
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, f"{LOGS}.some(x => /Import complete/.test(x))", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 500)
        return pg, errs

    def click(pg, name, sel):
        pg.evaluate("(n => { const s = (%s)(n); document.querySelector(s + ' %s').click(); })(%s)" % (SEC, sel, json.dumps(name)))
        pg.wait_for_timeout(150)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
    res = {}
    H.discogs_release = rel
    try:
        with sync_playwright() as p:
            for remember in (True, False):
                b = p.chromium.launch(args=H.LAUNCH_ARGS)
                ctx = H.new_context(b)
                ctx.add_init_script("localStorage.setItem('dci-remember-on', '%s');" % ('true' if remember else 'false'))
                pg, errs = page(ctx)
                k0 = pg.evaluate(f"({KINDS})()")
                click(pg, 'Ann Mixer', '[data-act=affil-kind]')
                click(pg, 'Sol Festival De Verano', '[data-el=fest-kind]')
                k1 = pg.evaluate(f"({KINDS})()")
                pg.close()
                pg2, errs2 = page(ctx)
                k2 = pg2.evaluate(f"({KINDS})()")
                logs2 = [x for x in pg2.evaluate(LOGS) if 'chosen before' in x]
                r = {'k0': k0, 'k1': k1, 'k2': k2, 'logs2': logs2, 'errs': errs + errs2}
                if remember:
                    # ("↶ Import" after a change of this page: the kind clicked once more – Label)
                    click(pg2, 'Ann Mixer', '[data-act=affil-kind]')
                    has_reset = pg2.evaluate("(n => { const s = (%s)(n); return !!document.querySelector(s + ' [data-act=entry-reset]'); })('Ann Mixer')" % SEC)
                    if has_reset:
                        click(pg2, 'Ann Mixer', '[data-act=entry-reset]')
                    r['k3'] = pg2.evaluate(f"({KINDS})()")
                    r['reset'] = has_reset
                    pg2.close()
                    pg3, errs3 = page(ctx)
                    r['k4'] = pg3.evaluate(f"({KINDS})()")
                    r['errs'] += errs3
                res[remember] = r
                b.close()
    finally:
        H.discogs_release = orig
    a = res[True]
    print('A)', a['k0'], '→', a['k1'])
    results = [['Ann Mixer', 'Place'] in a['k0'] and ['Sol Festival De Verano', 'Event'] in a['k0'] and ['Ann Mixer', 'Artist'] in a['k1'] and ['Sol Festival De Verano', 'Label'] in a['k1']]
    print('B)', a['k2'], a['logs2'])
    results.append(['Ann Mixer', 'Artist'] in a['k2'] and ['Sol Festival De Verano', 'Label'] in a['k2'] and len(a['logs2']) == 2)
    print('C)', a.get('reset'), a.get('k3'), a.get('k4'))
    results.append(a.get('reset') and ['Ann Mixer', 'Place'] in a['k3'] and ['Ann Mixer', 'Place'] in a['k4'] and ['Sol Festival De Verano', 'Label'] in a['k4'] and not a['errs'])
    d = res[False]
    print('D) aus:', d['k2'])
    results.append(['Ann Mixer', 'Place'] in d['k2'] and ['Sol Festival De Verano', 'Event'] in d['k2'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_leaveedit3353():
    """Credits Importer 3.353.0 (collected item F-LEAVEEDIT, reported 2026-12-20; rule S972 extended):
    A) "Enter edit" in a form: no question – 20 s later still none (MusicBrainz still at it; until 3.352.0 the question came after 15 s).
    B) "Enter edit" outside a form, beside the edit note (a page that sends its edits itself): no question (until 3.352.0 it asked).
    C) The page used again after it – a field typed into (MusicBrainz said no and the page stayed): the question is back; a click by a script keeps
       it held, the user's click on a button of the dashboard ends it; 30 minutes after "Enter edit" it is back too.
    D) Neighbours: a submit button away from the edit note, and one in a dialog beside it, are no "Enter edit" – the question stays.
    E) The other work at "Enter edit" knows it the same way: staged, the button outside a form arms the job of the statistics (E8)."""
    if 'window.__S = {' not in H.MAIN:
        H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    ASK = "(() => { const e = new Event('beforeunload', { cancelable: true }); window.dispatchEvent(e); return e.defaultPrevented; })()"
    LATER = "(ms) => { const S = window.__S; ['leaveOkUntil', 'leaveEditAt'].forEach((k) => { if (S[k]) S[k] -= ms; }); }"
    FREE = "() => { window.__S.leaveOkUntil = 0; window.__S.leaveEditAt = 0; }"
    results = []
    keep = H.LEAVE_WARN
    H.LEAVE_WARN = True
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 1200)
            pg.evaluate(FREE)
            base = pg.evaluate(ASK)
            # A) in a form, then 20 s
            pg.evaluate("""() => { document.body.insertAdjacentHTML('beforeend', '<form id="t-form" onsubmit="return false"><textarea name="rel.edit_note"></textarea><button type="submit" id="t-in">Enter edit</button></form>'); }""")
            pg.evaluate("document.getElementById('t-in').click()")
            a0 = pg.evaluate(ASK)
            pg.evaluate(LATER, 20000)
            a1 = pg.evaluate(ASK)
            print('A) nach dem Import:', base, '| nach Enter edit (Formular):', a0, '| 20 s später:', a1)
            results.append(base is True and a0 is False and a1 is False)
            # B) outside a form, beside the edit note
            pg.evaluate(FREE)
            pg.evaluate("""() => { document.getElementById('content').insertAdjacentHTML('beforeend', '<div class="row no-label"><button class="submit positive" type="submit" id="t-out">Enter edit</button></div>'); }""")
            pg.evaluate("document.getElementById('t-out').click()")
            b0 = pg.evaluate(ASK)
            pg.evaluate(LATER, 20000)
            b1 = pg.evaluate(ASK)
            print('B) nach Enter edit ohne Formular:', b0, '| 20 s später:', b1)
            results.append(b0 is False and b1 is False)
            # C) used again
            H.settle(pg, 1200)
            pg.fill('#edit-note-text', 'Typed after a refusal')
            c0 = pg.evaluate(ASK)
            pg.evaluate("document.getElementById('t-out').click()")
            H.settle(pg, 1200)
            pg.evaluate("document.querySelector('.dci-head [data-act=settings-open]').click()")
            c1 = pg.evaluate(ASK)
            pg.click('.dci-head [data-act=settings-open]')
            H.settle(pg, 300)
            c2 = pg.evaluate(ASK)
            pg.evaluate("document.getElementById('t-out').click()")
            pg.evaluate(LATER, 31 * 60000)
            c3 = pg.evaluate(ASK)
            print('C) Feld getippt:', c0, '| Klick eines Skripts:', c1, '| Klick im Dashboard:', c2, '| nach 31 Minuten:', c3)
            results.append(c0 is True and c1 is False and c2 is True and c3 is True)
            # D) neighbours
            pg.evaluate(FREE)
            pg.evaluate("""() => { document.body.insertAdjacentHTML('beforeend', '<div id="t-far"><button type="submit" id="t-farbtn">Go</button></div>');
              document.getElementById('content').insertAdjacentHTML('beforeend', '<div role="dialog"><button type="submit" id="t-dlg">Done</button></div>'); }""")
            pg.evaluate("document.getElementById('t-farbtn').click()")
            d0 = pg.evaluate(ASK)
            pg.evaluate("document.getElementById('t-dlg').click()")
            d1 = pg.evaluate(ASK)
            print('D) Knopf fern der Notiz:', d0, '| Knopf eines Dialogs:', d1)
            results.append(d0 is True and d1 is True)
            # E) the statistics' job armed by the button outside a form
            H.stage_click(pg, least=2500)
            pg.evaluate("document.querySelectorAll('.dci-subdlg button').forEach(b => { if (/^no$|nein|not now/i.test(b.textContent.trim())) b.click(); })")
            H.settle(pg, 800)
            n = pg.evaluate("MB.relationshipEditor.state.added.filter(r => r.entity0 && r.entity1).length")
            pg.evaluate(f"localStorage.removeItem('dci-stat-job:{H.REL}')")
            pg.evaluate("document.getElementById('t-out').click()")
            H.settle(pg, 600)
            job = pg.evaluate(f"JSON.parse(localStorage.getItem('dci-stat-job:{H.REL}') || 'null')")
            armed = bool(job and job.get('armedAt') and len(((job.get('rec') or {}).get('rels')) or []) > 0)
            print('E) gestagt:', n, '| Auftrag der Statistik:', armed)
            results.append(n > 0 and armed)
            print('Fehler:', errs)
            results.append(not errs)
            b.close()
    finally:
        H.LEAVE_WARN = keep
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_ownwork3354():
    """Credits Importer 3.354.0 (collected items F-OWNWORK, F-WORKPUB; reported 2026-12-21; rule S083) – the test release (Discogs: "Composed By –
    Writer Z" on track 3, "Written-By – Writer W" on tracks 1, 2; track 1's work exists in MusicBrainz with Writer W as composer):
    A) A new work for track 3 made in the dashboard (✨, created by MusicBrainz at "Enter edit") and staged: its recording and title noted.
    B) The page loaded again, MusicBrainz has made the work (a new MBID, no composer yet): it is one's own – Writer Z's composer planned on it,
       not locked; the log says so (until 3.353.0 locked: "not added: the work exists in MusicBrainz"). The new work kept for track 3 is not made
       again (until 3.353.0 a second "Song Three" planned with the kept changes).
    C) Neighbour: the work of track 1, not made here, stays locked – nothing of Writer W planned on it (his lyricist); the footer says it: 🔒 n,
       "n not added (existing works) – …" its tooltip (new in 3.354.0)."""
    if 'window.__S = {' not in H.MAIN:
        H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    NEW = H.uid('cccccccc', 3354)
    # what is planned for an entry's rows on the works: [work MBID, type] of the plan; the rows' "not added" (locked) from the status of the works
    PLAN = """(name) => { const S = window.__S; const keys = [...S.artists.values()].filter(a => a.name === name).map(a => a.key);
      return (S.plan || []).filter(it => it.row && keys.includes(it.row.artistKey) && it.target && it.target.kind === 'work')
        .map(it => [(it.target.work || {}).gid || it.target.gid || '', it.typeName || (it.lt || {}).name || '']); }"""
    results = []
    out = {}
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 500)
            out['z0'] = pg.evaluate(PLAN, 'Writer Z')
            pg.locator('tr[data-work="2"] [data-act=work-pending]').evaluate('b => b.click()')
            H.settle(pg, 400)
            H.stage_click(pg, least=3000)
            pg.evaluate("document.querySelectorAll('.dci-subdlg button').forEach(b => { if (/^no$|nein|not now/i.test(b.textContent.trim())) b.click(); })")
            H.settle(pg, 1000)
            out['noted'] = pg.evaluate("JSON.parse(localStorage.getItem('dci-own-works-pending') || '[]').map(x => [x.rec, x.title])")
            H.submit_staged(pg)
            # B) MusicBrainz made the work
            H.MB_EXTRA[H.REC[2]] = [{'target-type': 'work', 'type': 'performance', 'type-id': H.LTS[278]['gid'], 'attributes': [],
                                     'work': {'id': NEW, 'title': 'Song Three', 'relations': []}}]
            pg.evaluate(f"sessionStorage.removeItem('dci-log:{H.REL}')")
            pg.reload()
            pg.add_script_tag(content=H.MAIN)
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 500)
            out['z1'] = pg.evaluate(PLAN, 'Writer Z')
            out['w1'] = pg.evaluate(PLAN, 'Writer W')
            out['own'] = pg.evaluate(f"[JSON.parse(localStorage.getItem('dci-own-works') || '[]').includes('{NEW}'), (JSON.parse(localStorage.getItem('dci-own-works-pending') || 'null') || []).length]")
            out['log'] = pg.evaluate("[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9)).filter(t => /made here in the editor/.test(t))")
            out['made'] = pg.evaluate("[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9)).filter(t => /Song Three/.test(t))")
            out['sum'] = pg.evaluate("(document.querySelector('[data-el=sum-locked]') || { getAttribute: () => '' }).getAttribute('aria-label') || ''")
            out['errs'] = errs
            b.close()
    finally:
        H.MB_EXTRA.pop(H.REC[2], None)
    for k, v in out.items():
        print(k, v)
    results.append([H.REC[2], 'Song Three'] in out['noted'])
    results.append(out['z1'] == [[NEW, 'composer']] and out['own'][0] is True and len(out['log']) == 1 and any('not made again' in t for t in out['made'])
                   and not out['errs'])
    results.append(not any(x[0] == H.WORK1 for x in out['w1']) and re.match(r'^\d+ not added \(existing works?\) – ', out['sum']) is not None)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_freshlinks3354():
    """Credits Importer 3.354.0 (collected item F-FRESHLINKS, reported 2026-12-21; rule S964; S717, S410) – own test data as lookuplinks3342: "Mastered
    by Sam Lee." on a release of the Discogs label 7001 (two artists "Sam Lee" in MusicBrainz), Jane Doe linked by her Discogs page:
    A) "Sam Lee (engineer)" chosen by hand, the page loaded again: linked at once (as since 3.342.0).
    B) "Delete stored import": the import after it does not link Sam Lee by what is remembered – "Sam Lee (engineer)" the first suggestion,
       "chosen on <date>", the log says why; Jane Doe (her link of Discogs) linked as always (until 3.353.0 Sam Lee linked again at once).
    C) Linked again by hand, the page loaded again: linked at once.
    D) "↻ Repeat import" → "Start afresh" (S410) the same as B.
    E) S964 off: nothing remembered, nothing offered by it."""
    orig, rel, S1, S2 = lc_release()
    J = H.uid('dddddddd', 3420)
    arts0 = dict(H.ARTISTS)
    H.ARTISTS[3420] = (J, 'Jane Doe')
    search0 = {k: list(v) for k, v in H.MB_SEARCH.items()}
    H.MB_SEARCH.setdefault('artist', [])
    H.MB_SEARCH['artist'] += [{'id': S1, 'name': 'Sam Lee', 'disambiguation': 'drummer', 'score': 100}, {'id': S2, 'name': 'Sam Lee', 'disambiguation': 'engineer', 'score': 100}]
    lc0 = H.LOOKUP_CACHE
    H.LOOKUP_CACHE = True
    main0 = H.MAIN
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    SEC = "[...document.querySelectorAll('section.dci-group')].find(s => ((s.querySelector('.dci-gname strong') || {}).textContent || '').trim() === 'Sam Lee')"
    SAM = f"""(() => {{ const S = window.__S; const a = [...S.artists.values()].find(x => x.name === 'Sam Lee'); const j = [...S.artists.values()].find(x => x.name === 'Jane Doe'); const s = {SEC};
      return [a.mbid || '', a.status, s && s.querySelector('[data-el=match-via]') ? s.querySelector('[data-el=match-via]').textContent.trim() : '',
        (a.nameHits || []).map(h => h.mbid), s ? [...s.querySelectorAll('[data-el=lc-sugg]')].map(x => x.textContent.trim()) : [], j ? j.mbid || '' : '']; }})()"""
    LOG = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9)).filter(t => /offered, not linked/.test(t))"
    DONE = "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))"
    results = []
    out = {}
    H.discogs_release = rel
    try:
        with sync_playwright() as p:
            def page(off=()):
                b = p.chromium.launch(args=H.LAUNCH_ARGS)
                ctx = H.new_context(b)
                H.RULES_OFF = list(off)
                try:
                    pg, errs = H.open_mb_edit(ctx, companion=False)
                finally:
                    H.RULES_OFF = []
                pg.on('dialog', lambda d: d.accept())
                return b, pg, errs

            def load(pg, first=True):
                pg.evaluate(f"sessionStorage.removeItem('dci-log:{H.REL}')")
                if not first:
                    pg.reload()
                    pg.add_script_tag(content=H.MAIN)
                pg.wait_for_selector('#dci-open', timeout=20000)
                H.open_dashboard(pg)
                H.wait_for(pg, DONE, 60)
                H.wait_still(pg, "document.body.innerHTML", 10, 500)

            def pick(pg):
                pg.evaluate(f"{SEC}.querySelector('[data-act=name-use][data-mbid=\"{S2}\"]').click()")
                H.wait_still(pg, "document.body.innerHTML", 10, 400)
                pg.wait_for_timeout(600)

            def again(pg):
                H.wait_for(pg, DONE, 60)
                H.wait_still(pg, "document.body.innerHTML", 10, 500)
                pg.wait_for_timeout(600)
            b, pg, errs = page()
            load(pg)
            pick(pg)
            load(pg, False)
            out['a'] = pg.evaluate(SAM)
            # B) delete the stored import
            pg.evaluate(f"sessionStorage.removeItem('dci-log:{H.REL}')")
            H.src_menu(pg, 'forget-open')
            pg.click('[data-act=forget-do]')
            pg.wait_for_timeout(800)
            again(pg)
            out['b'] = pg.evaluate(SAM)
            out['blog'] = pg.evaluate(LOG)
            # C) linked again by hand
            pick(pg)
            load(pg, False)
            out['c'] = pg.evaluate(SAM)
            # D) start afresh
            pg.click('#dci-overlay [data-act=repeat-open]')
            H.settle(pg, 200)
            pg.evaluate("(() => { const x = document.querySelector('[data-el=repeat] input[data-f=repeat-keep][value=fresh]'); x.checked = true; document.querySelector('[data-act=repeat-do]').click(); })()")
            pg.wait_for_timeout(800)
            again(pg)
            out['d'] = pg.evaluate(SAM)
            out['errs'] = errs
            b.close()
            # E) off
            b, pg, errs2 = page(off=('S964',))
            load(pg)
            pick(pg)
            load(pg, False)
            out['e'] = pg.evaluate(SAM)
            out['errs2'] = errs2
            b.close()
    finally:
        H.discogs_release = orig
        H.LOOKUP_CACHE = lc0
        H.MAIN = main0
        H.ARTISTS.clear()
        H.ARTISTS.update(arts0)
        H.MB_SEARCH.clear()
        H.MB_SEARCH.update(search0)
    for k, v in out.items():
        print(k, v)
    a, b_, c, d, e = out['a'], out['b'], out['c'], out['d'], out['e']
    results.append(a[0] == S2 and a[2].startswith('linked as on '))
    results.append(b_[0] == '' and b_[3][:1] == [S2] and any(x.startswith('chosen on ') for x in b_[4]) and b_[5] == J and len(out['blog']) == 1 and not out['errs'])
    results.append(c[0] == S2 and c[2].startswith('linked as on '))
    results.append(d[0] == '' and d[3][:1] == [S2] and any(x.startswith('chosen on ') for x in d[4]) and d[5] == J)
    results.append(not e[2].startswith('linked as on ') and not e[4] and not out['errs2'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_mbbusy3355():
    """Credits Importer 3.355.0 (collected item F-MBBUSY, decided 2026-12-21; rule S976) – MusicBrainz busy (the test release of Discogs; its answers
    "Retry-After: 1" to keep the test short):
    A) The look-up of the links answers 503 twice, then as always: asked again after the time MusicBrainz says – the entries linked, the log says
       "MusicBrainz is busy (HTTP 503)" (until 3.354.0 the same, but after four tries in about 10 s the import stopped); 429 the same.
    B) The look-ups of the links keep answering 503: the footer counts down "MusicBrainz is busy – next try in n s" with "Skip"; skipped, the import
       goes on – its entries "not looked up yet" with "Look up again", a message for all; no search by their names instead (S242). MusicBrainz
       answers again: "Look up again" links them.
    C) The release itself keeps answering 503: the import stops, its message has "Try again"; MusicBrainz answers again: the import comes.
    D) Neighbour: an entry MusicBrainz does not have (Ann Rep) is "not found" as always, not "not looked up"."""
    if 'window.__S = {' not in H.MAIN:
        H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    arts0 = dict(H.ARTISTS)
    H.ARTISTS.pop(3008, None)  # Ann Rep: not in MusicBrainz
    ENT = """() => Object.fromEntries([...window.__S.artists.values()].filter(a => !a.company).map(a => [a.name, [a.mbid || '', a.status, !!a.notLooked, (a.nameHits || []).length]]))"""
    LOG = "(re) => [...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9)).filter(t => new RegExp(re).test(t))"
    DONE = "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))"
    results = []
    out = {}
    try:
        with sync_playwright() as p:
            def page():
                b = p.chromium.launch(args=H.LAUNCH_ARGS)
                ctx = H.new_context(b)
                pg, errs = H.open_mb_edit(ctx, companion=False)
                pg.on('dialog', lambda d: d.accept())
                pg.wait_for_selector('#dci-open', timeout=20000)
                return b, pg, errs
            # A) twice busy, then answered
            H.WS_BUSY[:] = [[r'^/ws/2/url\?', 1, 503, 1], [r'^/ws/2/url\?', 1, 429, 1]]
            b, pg, errs = page()
            H.open_dashboard(pg)
            H.wait_for(pg, DONE, 90)
            H.wait_still(pg, "document.body.innerHTML", 10, 500)
            out['a'] = pg.evaluate(ENT)
            out['alog'] = pg.evaluate(LOG, 'MusicBrainz is busy')
            out['aerr'] = pg.evaluate(LOG, '^Error')
            b.close()
            # B) busy until skipped
            H.WS_BUSY[:] = [[r'^/ws/2/url\?', 999, 503, 1]]
            b, pg, errs2 = page()
            pg.click('#dci-open')  # (not open_dashboard: it waits for the checks, which wait for MusicBrainz)
            H.wait_for(pg, "(() => { const x = document.querySelector('[data-el=foot-busy]'); return x && !x.hidden; })()", 60)
            out['bbusy'] = pg.evaluate("document.querySelector('[data-el=foot-busy]').textContent.replace(/\\s+/g, ' ').trim()")
            pg.click('[data-act=mb-busy-skip]')
            H.wait_for(pg, DONE, 90)
            H.wait_still(pg, "document.body.innerHTML", 10, 500)
            pg.wait_for_timeout(4500)  # (no try by itself after Skip)
            out['b'] = pg.evaluate(ENT)
            out['bhead'] = pg.evaluate("[...document.querySelectorAll('[data-el=not-looked]')].length")
            out['bmsg'] = pg.evaluate("[...document.querySelectorAll('.dci-msg')].map(m => m.textContent.replace(/\\s+/g, ' ').trim()).filter(t => /not looked up/.test(t))")
            H.WS_BUSY[:] = []
            pg.click('.dci-msg [data-act=relook-all]')
            H.wait_still(pg, "document.body.innerHTML", 10, 600)
            pg.wait_for_timeout(1500)
            H.wait_still(pg, "document.body.innerHTML", 10, 600)
            out['b2'] = pg.evaluate(ENT)
            b.close()
            # C) the release itself busy
            H.WS_BUSY[:] = [[rf'^/ws/2/release/{H.REL}\?', 999, 503, 1]]
            main0 = H.MAIN
            H.MAIN = H.MAIN.replace('const MB_BUSY_WAITS = [2, 4, 8, 16, 30, 30, 30];', 'const MB_BUSY_WAITS = [1, 1, 1, 1, 1, 1, 1];', 1)
            b, pg, errs3 = page()
            H.MAIN = main0
            pg.click('#dci-open')
            H.wait_for(pg, "[...document.querySelectorAll('.dci-msg')].some(m => /busy/.test(m.textContent))", 120)
            out['cmsg'] = pg.evaluate("[...document.querySelectorAll('.dci-msg')].filter(m => /busy/.test(m.textContent)).map(m => [...m.querySelectorAll('button')].map(x => x.dataset.act))")
            H.WS_BUSY[:] = []
            pg.click('.dci-msg [data-act=mb-busy-retry]')
            H.wait_for(pg, DONE, 90)
            H.wait_still(pg, "document.body.innerHTML", 10, 500)
            out['c'] = pg.evaluate(ENT)
            out['errs'] = errs + errs2 + errs3
            b.close()
    finally:
        H.WS_BUSY[:] = []
        H.ARTISTS.clear()
        H.ARTISTS.update(arts0)
    for k, v in out.items():
        print(k, v)
    a, b_, b2, c = out['a'], out['b'], out['b2'], out['c']
    BASS = H.ARTISTS[3001][0]
    results.append(a['Bass Man'][:2] == [BASS, 'linked'] and len(out['alog']) >= 1 and not out['aerr'] and a['Ann Rep'][1] == 'missing' and not a['Ann Rep'][2])
    results.append('next try in' in out['bbusy'] and b_['Bass Man'][:3] == ['', 'missing', True] and b_['Bass Man'][3] == 0 and out['bhead'] >= 5
                   and len(out['bmsg']) == 1 and b2['Bass Man'][:3] == [BASS, 'linked', False] and not any(v[2] for v in b2.values()))
    results.append(any('mb-busy-retry' in x for x in out['cmsg']) and c['Bass Man'][:2] == [BASS, 'linked'] and not out['errs'])
    results.append(b2['Ann Rep'][1] == 'missing' and not b2['Ann Rep'][2])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_ambighelp3355():
    """Credits Importer 3.355.0 (collected item F-AMBIGHELP a–c, decided 2026-12-21; rule S242; E5a) – two artists "Bass Man" in MusicBrainz with the
    link of Discogs artist 3001; the second (bassist) plays on track 2 in MusicBrainz:
    A) The choice: the bassist first (in the list too), "in this release: …" below it – not chosen; each with ↗ to its page; "Probably a duplicate
       in MusicBrainz" said.
    B) Neighbour: an entry with one artist of its link (Guitar Guy) linked as always, nothing said.
    C) S242 off: the choice as until 3.354.0 – in the order MusicBrainz gives them, no ↗, no hint."""
    if 'window.__S = {' not in H.MAIN:
        H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    B2 = H.uid('dddddddd', 3355)
    H.URL_EXTRA[('artist', 3001)] = [{'target-type': 'artist', 'artist': {'id': B2, 'name': 'Bass Man', 'disambiguation': 'bassist'}}]
    H.MB_EXTRA[H.REC[1]] = [{'target-type': 'artist', 'type': 'instrument', 'type-id': H.LTS[148]['gid'], 'attributes': ['bass'], 'attribute-values': {},
                             'artist': {'id': B2, 'name': 'Bass Man'}}]
    SEC = "[...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === '{}')"
    GET = f"""(name) => {{ const s = [...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === name);
      const sel = s.querySelector('[data-f=artist-pick]'); const help = s.querySelector('[data-el=ambig-help]');
      return {{ opts: sel ? [...sel.options].map(o => [o.value, o.textContent.trim()]) : null, value: sel ? sel.value : null,
        help: help ? help.textContent.replace(/\\s+/g, ' ').trim() : '', links: help ? [...help.querySelectorAll('a.dci-ambig-go')].map(x => [x.getAttribute('href'), x.target]) : [],
        status: [...window.__S.artists.values()].find(a => a.name === name).status }}; }}"""
    results = []
    out = {}
    try:
        with sync_playwright() as p:
            for k, off in (('a', ()), ('c', ('S242',))):
                b = p.chromium.launch(args=H.LAUNCH_ARGS)
                ctx = H.new_context(b)
                H.RULES_OFF = list(off)
                try:
                    pg, errs = H.open_mb_edit(ctx, companion=False)
                finally:
                    H.RULES_OFF = []
                pg.wait_for_selector('#dci-open', timeout=20000)
                H.open_dashboard(pg)
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
                H.wait_still(pg, "document.body.innerHTML", 10, 500)
                out[k] = pg.evaluate(GET, 'Bass Man')
                out[k + 'g'] = pg.evaluate(GET, 'Guitar Guy')
                out[k + 'errs'] = errs
                b.close()
    finally:
        H.URL_EXTRA.pop(('artist', 3001), None)
        H.MB_EXTRA.pop(H.REC[1], None)
    for k, v in out.items():
        print(k, v)
    a, c = out['a'], out['c']
    BASS = H.ARTISTS[3001][0]
    results.append(a['status'] == 'ambiguous' and [o[0] for o in a['opts']] == ['', B2, BASS] and a['opts'][1][1] == 'Bass Man (bassist)' and a['value'] == ''
                   and 'Bass Man (bassist) ↗ in this release: instrument on “Song Two”' in a['help']
                   and a['links'] == [[f'/artist/{B2}', '_blank'], [f'/artist/{BASS}', '_blank']] and 'Probably a duplicate in MusicBrainz' in a['help'] and not out['aerrs'])
    results.append(out['ag']['status'] == 'linked' and out['ag']['help'] == '')
    results.append(c['status'] == 'ambiguous' and [o[0] for o in c['opts']] == ['', BASS, B2] and not c['links'] and c['help'] == '')
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_srclink3355():
    """Credits Importer 3.355.0 (collected item F-SRCLINK, decided 2026-12-21; rule S618) – "Add a source" of the test release (Discogs), which also
    links a Bandcamp album in MusicBrainz:
    A) ↗ after the Bandcamp album – its address, a new tab, "Open … (new tab)"; "Text …" and "Images …" without.
    B) Discogs release 39123499 typed and added: its chip "✓ added" with ↗ to https://www.discogs.com/release/39123499.
    C) S618 off: no ↗."""
    if 'window.__S = {' not in H.MAIN:
        H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    ALBUM = 'https://lenaholt.bandcamp.com/album/testalbum'
    H.MB_EXTRA[H.REL] = [{'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}}]
    orig = H.discogs_release
    other = orig()
    other.update({'id': 39123499, 'uri': 'https://www.discogs.com/release/39123499'})
    H.DG_API['/releases/39123499'] = other
    GO = """() => [...document.querySelectorAll('.dci-suppbar a.dci-supp-go')].map(a => [a.getAttribute('href'), a.target, a.title, (a.previousElementSibling || {}).textContent ? a.previousElementSibling.textContent.replace(/\\s+/g, ' ').trim() : ''])"""
    results = []
    out = {}
    try:
        with sync_playwright() as p:
            for k, off in (('a', ()), ('c', ('S618',))):
                b = p.chromium.launch(args=H.LAUNCH_ARGS)
                ctx = H.new_context(b)
                H.RULES_OFF = list(off)
                try:
                    pg, errs = H.open_mb_edit(ctx, companion=False)
                finally:
                    H.RULES_OFF = []
                pg.on('dialog', lambda d: d.accept())
                pg.wait_for_selector('#dci-open', timeout=20000)
                H.open_dashboard(pg)
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
                H.wait_still(pg, "document.body.innerHTML", 10, 500)
                H.open_supp(pg)
                out[k] = pg.evaluate(GO)
                if k == 'a':
                    pg.fill('[data-f=supp-url]', '39123499')
                    pg.click('[data-act=supp-url]')
                    H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Added source: Discogs/.test(li.textContent))", 60)
                    H.wait_still(pg, "document.body.innerHTML", 10, 400)
                    H.open_supp(pg)
                    out['b'] = pg.evaluate(GO)
                out[k + 'errs'] = errs
                b.close()
    finally:
        H.MB_EXTRA.pop(H.REL, None)
        H.DG_API.pop('/releases/39123499', None)
    for k, v in out.items():
        print(k, v)
    a = out['a']
    results.append(any(x[0] == ALBUM and x[1] == '_blank' and x[2].startswith('Open Bandcamp') for x in a) and not any('Text' in x[3] or 'Images' in x[3] for x in a)
                   and not out['aerrs'])
    results.append(any(x[0] == 'https://www.discogs.com/release/39123499' for x in out['b']))
    results.append(out['c'] == [] and not out['cerrs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_whois3356():
    """Credits Importer 3.356.0 (collected item F-LINKDOUBT, decided 2026-12-21; rule S977) – who is it (own test data): Bass Man, linked by his link of
    Discogs, performs as "Low End", was a member of "The Test Band", Norway, born 1960, two aliases.
    A) ⓘ beside the artist of MusicBrainz in the head of the entry; clicked: the pop-up says "Asking MusicBrainz …", then "performs as: Low End" first,
       "member of: The Test Band (former)", "Norway · 1960 –", the aliases folded at the end ("Aliases (2)").
    B) Asked once: opened again, no request more.
    C) A company (Sony) has its ⓘ too (since 3.363.0: wholabel3363); S977 off: none at all."""
    if 'window.__S = {' not in H.MAIN:
        H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    BASS = H.ARTISTS[3001][0]
    LOW, BAND = H.uid('dddddddd', 33561), H.uid('dddddddd', 33562)
    H.ARTIST_INFO[BASS] = {'name': 'Bass Man', 'type': 'Person', 'life-span': {'begin': '1960'}, 'area': {'name': 'Norway'},
                           'aliases': [{'name': 'B. Man'}, {'name': 'Bassman'}]}
    rels0 = list(H.ARTIST_RELS.get(BASS, []))
    H.ARTIST_RELS[BASS] = [('member of band', 'forward', BAND, 'The Test Band', True), ('is person', 'forward', LOW, 'Low End')]
    SEC = "(name) => [...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === name)"
    TIP = "(() => { const t = document.getElementById('dci-infotip'); return t && !t.hidden ? [...t.children].map(x => x.textContent.replace(/\\s+/g, ' ').trim()) : null; })()"
    results = []
    out = {}
    try:
        with sync_playwright() as p:
            for k, off in (('a', ()), ('c', ('S977',))):
                b = p.chromium.launch(args=H.LAUNCH_ARGS)
                ctx = H.new_context(b)
                H.RULES_OFF = list(off)
                try:
                    pg, errs = H.open_mb_edit(ctx, companion=False)
                finally:
                    H.RULES_OFF = []
                pg.wait_for_selector('#dci-open', timeout=20000)
                H.open_dashboard(pg)
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
                H.wait_still(pg, "document.body.innerHTML", 10, 500)
                out[k + 'btn'] = pg.evaluate(f"(() => {{ const s = ({SEC})('Bass Man'); const b = s && s.querySelector('[data-tip-from=who]'); return b ? [b.dataset.mbid, b.getAttribute('aria-label')] : null; }})()")
                out[k + 'sony'] = pg.evaluate(f"!!(({SEC})('Sony') || document).querySelector('[data-tip-from=who]')")
                if k == 'a':
                    n0 = len(H.ARTIST_LOOKUPS)
                    pg.evaluate(f"({SEC})('Bass Man').querySelector('[data-tip-from=who]').click()")
                    out['loading'] = pg.evaluate(TIP)
                    H.wait_for(pg, "(() => { const t = document.getElementById('dci-infotip'); return t && !t.hidden && /performs as/.test(t.textContent); })()", 20)
                    out['tip'] = pg.evaluate(TIP)
                    out['al'] = pg.evaluate("(() => { const d = document.querySelector('#dci-infotip details'); return d ? [d.open, d.querySelector('summary').textContent, d.textContent] : null; })()")
                    out['n1'] = len([x for x in H.ARTIST_LOOKUPS[n0:] if x[0] == BASS])
                    pg.keyboard.press('Escape')
                    H.settle(pg, 300)
                    pg.evaluate(f"({SEC})('Bass Man').querySelector('[data-tip-from=who]').click()")
                    H.settle(pg, 600)
                    out['n2'] = len([x for x in H.ARTIST_LOOKUPS[n0:] if x[0] == BASS])
                    out['tip2'] = pg.evaluate(TIP)
                out[k + 'errs'] = errs
                b.close()
    finally:
        H.ARTIST_INFO.pop(BASS, None)
        H.ARTIST_RELS[BASS] = rels0
        if not rels0:
            H.ARTIST_RELS.pop(BASS, None)
    for k, v in out.items():
        print(k, v)
    tip = out['tip'] or []
    results.append(out['abtn'] == [BASS, 'Who is “Bass Man” in MusicBrainz?'] and out['loading'] in (['Asking MusicBrainz …'], tip) and not out['aerrs'])
    results.append(len(tip) == 6 and tip[5].startswith('Discogs profile') and tip[0].startswith('Bass Man') and tip[1] == 'performs as: Low End' and tip[2] == 'member of: The Test Band (former)'
                   and tip[3] == 'Norway · 1960 –' and tip[4].startswith('Aliases (2)') and out['al'] and out['al'][0] is False)
    results.append(out['n1'] == 1 and out['n2'] == 1 and out['tip2'] == tip)
    results.append(out['asony'] is True and out['csony'] is False and out['cbtn'] is None and not out['cerrs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_linkdoubt3356():
    """Credits Importer 3.356.0 (collected item F-LINKDOUBT, decided 2026-12-21; rule S977) – the test release of 2001 (Discogs), its artists found by
    their links of Discogs, own test data in MusicBrainz:
    A) Keys Guy (synth on track 2) died 1990: "Check the link" – "died 1990 – more than a year before the recording (2001)"; Guitar Guy born 1995:
       "born 1995 – younger than ten at the recording (2001)"; Drum Guy is "ドラム" in MusicBrainz, no alias "Drum Guy": "in MusicBrainz “ドラム” – no
       alias “Drum Guy”". The links stay; one search for all of them.
    B) Neighbours: Bass Man (nothing odd) and Ann Rep (died 1990, but MusicBrainz has a comment for her) say nothing; Photo Guy (born 1995 – the photos
       are on the release, not on the recordings) nothing; Drum Guy with the alias "Drum Guy" nothing.
    C) S977 off: nothing said, no search."""
    if 'window.__S = {' not in H.MAIN:
        H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    arts0 = dict(H.ARTISTS)
    G = {k: H.ARTISTS[k][0] for k in (3001, 3002, 3003, 3004, 3006, 3008)}
    H.ARTISTS[3004] = (G[3004], 'ドラム')
    info = {G[3003]: {'life-span': {'begin': '1931', 'end': '1990'}}, G[3002]: {'life-span': {'begin': '1995'}}, G[3006]: {'life-span': {'begin': '1995'}},
            G[3008]: {'life-span': {'begin': '1931', 'end': '1990'}, 'disambiguation': 'A&R'}}
    H.ARTIST_INFO.update(info)
    DOUBT = """() => Object.fromEntries([...window.__S.artists.values()].filter(a => !a.company).map(a => [a.name, [a.mbid || '', a.status,
      (a.linkDoubt || []).join(' | '), (() => { const s = [...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === a.name);
      const x = s && s.querySelector('[data-el=link-doubt]'); return x ? x.textContent.trim() : ''; })()]]))"""
    results = []
    out = {}
    try:
        with sync_playwright() as p:
            for k, off, alias in (('a', (), False), ('b', (), True), ('c', ('S977',), False)):
                H.ALIASES[G[3004]] = ['Drum Guy'] if alias else []
                b = p.chromium.launch(args=H.LAUNCH_ARGS)
                ctx = H.new_context(b)
                H.RULES_OFF = list(off)
                try:
                    pg, errs = H.open_mb_edit(ctx, companion=False)
                finally:
                    H.RULES_OFF = []
                pg.on('request', lambda r, k=k: out.setdefault(k + 'q', []).append(r.url) if '/ws/2/artist?query=' in r.url and 'arid' in r.url else None)
                pg.wait_for_selector('#dci-open', timeout=20000)
                H.open_dashboard(pg)
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
                H.wait_still(pg, "document.body.innerHTML", 10, 500)
                pg.wait_for_timeout(800)
                out[k] = pg.evaluate(DOUBT)
                out[k + 'errs'] = errs
                b.close()
    finally:
        H.ARTISTS.clear()
        H.ARTISTS.update(arts0)
        for g in info:
            H.ARTIST_INFO.pop(g, None)
        H.ALIASES.pop(G[3004], None)
    for k, v in out.items():
        print(k, v)
    a, b_, c = out['a'], out['b'], out['c']
    results.append(a['Keys Guy'][:3] == [G[3003], 'linked', 'died 1990 – more than a year before the recording (2001)'] and a['Keys Guy'][3] == 'Check the link'
                   and a['Guitar Guy'][2] == 'born 1995 – younger than ten at the recording (2001)'
                   and a['ドラム' if 'ドラム' in a else 'Drum Guy'][2] == 'in MusicBrainz “ドラム” – no alias “Drum Guy”' and len(out.get('aq', [])) == 1 and not out['aerrs'])
    results.append(a['Bass Man'][2] == '' and a['Ann Rep'][2] == '' and a['Photo Guy'][2] == '' and b_['Drum Guy'][2] == '' and b_['Keys Guy'][2] != '')
    results.append(all(v[2] == '' and v[3] == '' for v in c.values()) and not out.get('cq') and not out['cerrs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_reedq3356():
    """Credits Importer 3.356.0 (decided 2026-12-21; question rule Q039, S005) – own test data: "Reed Trumpet – Bass Man", "Brass Trumpet – Guitar Guy",
    "Trumpet – Keys Guy"; the notes "Mika Sand – reed trumpet".
    A) "Reed Trumpet" is set as trumpet credited "reed trumpet" and asks: or single reed (Discogs's credit and the line of the notes alike);
       "single reed" chosen: single reed credited "reed trumpet".
    B) Neighbours: "Brass Trumpet" and "Trumpet" are not asked (a trumpet, "brass trumpet" its credit; no rule for other group words).
    C) Q039 off: "Reed Trumpet" a trumpet credited "reed trumpet", nothing asked – as until 3.355.0."""
    if 'window.__S = {' not in H.MAIN:
        H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    for k, n in enumerate(['trumpet', 'single reed']):
        H.attr(9800 + k, n, 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    orig = H.discogs_release
    ex = lambda name, role, i: {'name': name, 'anv': '', 'role': role, 'tracks': '', 'id': i, 'join': ''}  # noqa: E731

    def rel():
        d = orig()
        d['extraartists'] = [ex('Bass Man', 'Reed Trumpet', 3001), ex('Guitar Guy', 'Brass Trumpet', 3002), ex('Keys Guy', 'Trumpet', 3003)]
        d['notes'] = 'Mika Sand – reed trumpet'
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    ROWS = """() => Object.fromEntries(window.__S.rows.filter(r => r.level !== 'skip' && (r.types || [])[0] === 'instrument').map(r => [(window.__S.artists.get(r.artistKey) || {}).name,
      [r.primaryText || '', r.roleCredit || '', (() => { const s = [...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === (window.__S.artists.get(r.artistKey) || {}).name);
        const q = s && s.querySelector('.dci-bass-ask'); return q ? [q.dataset.question, ...[...q.querySelectorAll('[data-act=instr-pick]')].map(b => b.dataset.instr)].join(',') : ''; })()]]))"""
    results = []
    out = {}
    H.discogs_release = rel
    try:
        with sync_playwright() as p:
            for k, off in (('a', ()), ('c', ('Q039',))):
                b = p.chromium.launch(args=H.LAUNCH_ARGS)
                ctx = H.new_context(b)
                H.RULES_OFF = list(off)
                try:
                    pg, errs = H.open_mb_edit(ctx, companion=False)
                finally:
                    H.RULES_OFF = []
                pg.wait_for_selector('#dci-open', timeout=20000)
                H.open_dashboard(pg)
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
                H.wait_still(pg, "document.body.innerHTML", 10, 500)
                out[k] = pg.evaluate(ROWS)
                if k == 'a':
                    pg.evaluate("""(() => { const s = [...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === 'Bass Man');
                      s.querySelector('.dci-bass-ask [data-act=instr-pick][data-instr="single reed"]').click(); })()""")
                    H.wait_still(pg, "document.body.innerHTML", 10, 400)
                    out['a2'] = pg.evaluate(ROWS)
                out[k + 'errs'] = errs
                b.close()
    finally:
        H.discogs_release = orig
    for k, v in out.items():
        print(k, v)
    a, a2, c = out['a'], out['a2'], out['c']
    results.append(a['Bass Man'] == ['trumpet', 'reed trumpet', 'Q039,single reed'] and a['Mika Sand'] == ['trumpet', 'reed trumpet', 'Q039,single reed']
                   and a2['Bass Man'][:2] == ['single reed', 'reed trumpet'] and not out['aerrs'])
    results.append(a['Guitar Guy'] == ['trumpet', 'brass trumpet', ''] and a['Keys Guy'][2] == '' and a['Keys Guy'][0] == 'trumpet')
    results.append(c['Bass Man'] == ['trumpet', 'reed trumpet', ''] and not out['cerrs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_artcopy3356():
    """Credits Importer 3.356.0 (collected item F-ARTCOPYDATE, decided 2026-12-21; rules S090, S278) – own test data: "Artwork [Inside Cover And CD Art,
    © 1994] – Bass Man", "Painting [Paintings, © 1995] – Guitar Guy", "Design [Layout] – Keys Guy"; the notes "Cover painting by Mika Sand (© 1996)."
    and "℗ © 2001 Test Label".
    A) The © year the date of that art relationship: Bass Man artwork 1994 credited "inside cover and cd art", Guitar Guy illustration 1995 credited
       "paintings", Mika Sand illustration 1996 credited "cover painting" (until 3.355.0 no date – "© 1994" in the credit, or lost).
    B) Neighbours: "Design [Layout]" no date; the date pool has 2001 as ℗/© (the label's line), not 1996.
    C) S090 and S278 off: as until 3.355.0."""
    if 'window.__S = {' not in H.MAIN:
        H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    orig = H.discogs_release
    ex = lambda name, role, i: {'name': name, 'anv': '', 'role': role, 'tracks': '', 'id': i, 'join': ''}  # noqa: E731

    def rel():
        d = orig()
        d['extraartists'] = [ex('Bass Man', 'Artwork [Inside Cover And CD Art, © 1994]', 3001), ex('Guitar Guy', 'Painting [Paintings, © 1995]', 3002),
                             ex('Keys Guy', 'Design [Layout]', 3003)]
        d['notes'] = 'Cover painting by Mika Sand (© 1996).\n℗ © 2001 Test Label'
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    ROWS = """() => Object.fromEntries(window.__S.rows.filter(r => r.level !== 'skip' && !(r.types || []).some(t => /copyright/.test(t))).map(r => [(window.__S.artists.get(r.artistKey) || {}).name,
      [(r.types || [])[0], r.roleCredit || '', r.date ? [r.date.by, r.date.ey].join('-') : '']]))"""
    POOL = "() => window.__S.datePool.map(d => [d.begin ? d.begin.year : '', d.name || ''])"
    results = []
    out = {}
    H.discogs_release = rel
    try:
        with sync_playwright() as p:
            for k, off in (('a', ()), ('c', ('S090', 'S278'))):
                b = p.chromium.launch(args=H.LAUNCH_ARGS)
                ctx = H.new_context(b)
                H.RULES_OFF = list(off)
                try:
                    pg, errs = H.open_mb_edit(ctx, companion=False)
                finally:
                    H.RULES_OFF = []
                pg.wait_for_selector('#dci-open', timeout=20000)
                H.open_dashboard(pg)
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
                H.wait_still(pg, "document.body.innerHTML", 10, 500)
                out[k] = pg.evaluate(ROWS)
                out[k + 'pool'] = pg.evaluate(POOL)
                out[k + 'errs'] = errs
                b.close()
    finally:
        H.discogs_release = orig
    for k, v in out.items():
        print(k, v)
    a, c = out['a'], out['c']
    results.append(a['Bass Man'][1:] == ['inside cover and cd art', '1994-1994'] and a['Guitar Guy'][1:] == ['paintings', '1995-1995']
                   and a['Mika Sand'][1:] == ['cover painting', '1996-1996'] and not out['aerrs'])
    results.append(a['Keys Guy'][2] == '' and [x[0] for x in out['apool']] == [2001])
    results.append(c['Bass Man'][2] == '' and 1996 in [x[0] for x in out['cpool']] and not out['cerrs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_handfirst3363():
    """Credits Importer 3.363.0 (collected item F-HANDFIRST, decided 2026-12-23; S964, S242) – own test data as lookuplinks3342: "Mastered by Sam Lee." on a release of the
    Discogs label 7001, two artists "Sam Lee" in MusicBrainz; MusicBrainz has the drummer in this release (miscellaneous support).
    A) Nothing chosen yet: linked to the drummer, "found in this release" (S242, as before).
    B) The engineer chosen by hand on another release of the label: nothing linked – both offered, the engineer first ("chosen on <date>"), the drummer marked with where
       MusicBrainz has him; the log says why. One click links. (Until 3.362.0 the drummer, without a word.)
    C) The engineer chosen by hand on this very release: linked to him.
    D) A link the script made (no `hand`) has no such precedence: the drummer as in A – and does not take the place of a choice by hand in what is remembered.
    E) S964 off: as A."""
    orig, rel, S1, S2 = lc_release()
    orig_ws = H.ws_release
    search0 = {k: list(v) for k, v in H.MB_SEARCH.items()}
    H.MB_SEARCH.setdefault('artist', [])
    H.MB_SEARCH['artist'] += [{'id': S1, 'name': 'Sam Lee', 'disambiguation': 'drummer', 'score': 100}, {'id': S2, 'name': 'Sam Lee', 'disambiguation': 'engineer', 'score': 100}]
    lc0, main0 = H.LOOKUP_CACHE, H.MAIN
    H.LOOKUP_CACHE = True
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)

    def ws():
        d = orig_ws()
        d['relations'].append({'target-type': 'artist', 'type': 'miscellaneous support', 'attributes': ['task'], 'attribute-values': {'task': 'hospitality'},
                               'artist': {'id': S1, 'name': 'Sam Lee', 'disambiguation': 'drummer'}})
        return d
    SEC = "[...document.querySelectorAll('section.dci-group')].find(s => ((s.querySelector('.dci-gname strong') || {}).textContent || '').trim() === 'Sam Lee')"
    SAM = f"""(() => {{ const a = [...window.__S.artists.values()].find(x => x.name === 'Sam Lee'); const s = {SEC};
      return [a.mbid || '', a.status, s && s.querySelector('[data-el=match-via]') ? s.querySelector('[data-el=match-via]').textContent.trim() : '',
        s ? [...s.querySelectorAll('[data-act=name-use]')].map(b => [b.dataset.mbid, b.textContent.replace(/\\s+/g, ' ').trim()]) : []]; }})()"""
    DONE = "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))"
    LOG = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9)).filter(t => /was chosen by hand/.test(t))"
    # what is remembered for the name: read, or written as another release of the label left it
    REC = """(rec) => new Promise((res, rej) => { const o = indexedDB.open('dci-lookups'); o.onerror = () => rej(o.error); o.onsuccess = () => { const db = o.result; const tx = db.transaction('kv', 'readwrite'); const st = tx.objectStore('kv');
      const all = st.getAll(); let out = null; all.onsuccess = () => { const x = all.result.find(y => /^link.p.sam/i.test(decodeURIComponent(String(y.k)))); out = x ? JSON.parse(x.t) : null;
        if (rec && x) { x.t = JSON.stringify(rec); st.put(x); } }; tx.oncomplete = () => { db.close(); res(out); }; tx.onerror = () => rej(tx.error); }; })"""
    results, out = [], {}
    H.discogs_release, H.ws_release = rel, ws
    try:
        with sync_playwright() as p:
            def open_(off=()):
                b = p.chromium.launch(args=H.LAUNCH_ARGS)
                H.RULES_OFF = list(off)
                try:
                    pg, errs = H.open_mb_edit(H.new_context(b), companion=False)
                finally:
                    H.RULES_OFF = []
                pg.on('dialog', lambda d: d.accept())
                return b, pg, errs

            def load(pg, first=True):
                if not first:
                    # (another release has no stored import of its own: nothing of this one kept but the look-ups)
                    pg.evaluate("Object.keys(localStorage).filter(k => !/^dci-(rules-off|lang|lc-hours)/.test(k) && /remember|import|rows|choice|state/i.test(k + (localStorage.getItem(k) || '').slice(0, 0))).forEach(k => localStorage.removeItem(k))")
                    pg.evaluate("sessionStorage.clear()")
                    pg.reload()
                    pg.add_script_tag(content=H.MAIN)
                pg.wait_for_selector('#dci-open', timeout=20000)
                H.open_dashboard(pg)
                H.wait_for(pg, DONE, 60)
                H.wait_still(pg, "document.body.innerHTML", 10, 500)
                pg.wait_for_timeout(500)
            b, pg, errs = open_()
            load(pg)
            out['a'] = pg.evaluate(SAM)
            out['a rec'] = pg.evaluate(REC, None)
            rec0 = out['a rec'] or []
            scope = (rec0[0] if rec0 else {}).get('scope', '')
            now = pg.evaluate('Date.now()')
            mine = {'mbid': S2, 'mbName': 'Sam Lee', 'mbComment': 'engineer', 'entityType': 'artist', 'scope': scope, 'on': now - 86400000, 'at': now - 86400000}
            for k, r in (('b', {**mine, 'hand': True, 'rel': H.uid('aaaaaaaa', 99)}), ('c', {**mine, 'hand': True, 'rel': H.REL}), ('d', {**mine, 'rel': H.uid('aaaaaaaa', 99)})):
                pg.evaluate(REC, [r])
                load(pg, False)
                out[k] = pg.evaluate(SAM)
                out[k + ' log'] = pg.evaluate(LOG)
                if k == 'b':
                    pg.evaluate(f"{SEC}.querySelector('[data-act=name-use]').click()")
                    H.wait_still(pg, "document.body.innerHTML", 10, 400)
                    pg.wait_for_timeout(500)
                    out['b click'] = pg.evaluate(SAM)
                    out['b rec'] = pg.evaluate(REC, None)
            out['errs'] = errs
            b.close()
            b, pg, errs = open_(off=('S964',))
            load(pg)
            out['e'] = pg.evaluate(SAM)
            out['errs2'] = errs
            b.close()
    finally:
        H.discogs_release, H.ws_release = orig, orig_ws
        H.LOOKUP_CACHE, H.MAIN = lc0, main0
        H.MB_SEARCH.clear()
        H.MB_SEARCH.update(search0)
    for k, v in out.items():
        print(k, v)
    rel_ok = lambda x: x[0] == S1 and x[2].startswith('found in this release')  # noqa: E731
    results.append(rel_ok(out['a']) and bool(scope) and not rec0[0].get('hand'))
    b_ = out['b']
    results.append(b_[0] == '' and [x[0] for x in b_[3]][:2] == [S2, S1] and 'chosen on ' in b_[3][0][1] and 'miscellaneous support' in b_[3][1][1] and len(out['b log']) == 1)
    results.append(out['b click'][0] == S2 and any(x.get('hand') and x['mbid'] == S2 for x in out['b rec'] or []))
    results.append(out['c'][0] == S2 and not out['c log'])
    results.append(rel_ok(out['d']) and not out['d log'])
    results.append(rel_ok(out['e']) and not out['errs'] and not out['errs2'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_wholabel3363():
    """Credits Importer 3.363.0 (collected item F-WHOLABEL, decided 2026-12-23; S977, S926, S963) – own test data; ⓘ beside linked labels and places as beside artists:
    A) The label Sony (linked by its Discogs page): "Sony · Original Production", its parent label, "Japan · founded 1946-05", the aliases folded; asked once.
    B) The Discogs profile below it, folded: not asked before it is opened; then its text (Discogs's markup as words), read once – opened again from what was read.
    C) The place Abbey: its address, "London · opened 1931", no Discogs profile.
    D) An artist: his Discogs profile too (his real name first), by the link of his credit.
    E) S977 off: no ⓘ at labels, places and artists. (The access to Discogs is nowhere but in the header of its requests: whoprivacy3363 in t_discogs.)"""
    LAB, PLA = H.uid('eeeeeeee', 33631), H.uid('eeeeeeee', 33632)
    BASS = H.ARTISTS[3001][0]
    orig, main0, web0, arts0 = H.discogs_release, H.MAIN, dict(H.WEB_URLS), dict(H.ARTISTS)
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1).replace('  function joinByHand(o, m) {', '  window.__dciDraw = () => { renderGroups(); refresh(); };\n  function joinByHand(o, m) {', 1)
    H.LABEL_INFO[LAB] = {'name': 'Nordlicht Records', 'type': 'Original Production', 'area': {'name': 'Norway'}, 'life-span': {'begin': '1996-05', 'ended': True, 'end': '2004'},
                         'aliases': [{'name': 'Nordlicht'}], 'relations': [{'target-type': 'label', 'type': 'label ownership', 'direction': 'backward', 'label': {'id': H.uid('eeeeeeee', 7), 'name': 'Big Holding'}},
                                                                           {'target-type': 'label', 'type': 'label ownership', 'direction': 'forward', 'label': {'id': H.uid('eeeeeeee', 8), 'name': 'Small Child'}},
                                                                           {'target-type': 'url', 'type': 'discogs', 'url': {'resource': 'https://www.discogs.com/label/7331'}}]}
    H.PLACE_INFO[PLA] = {'name': 'Studio Nord', 'type': 'Studio', 'address': 'Harbour Road 3', 'area': {'name': 'Bergen'}, 'life-span': {'begin': '1931'}, 'aliases': []}
    H.ARTIST_INFO[BASS] = {'name': 'Bass Man', 'type': 'Person'}
    H.DG_API['/labels/7331'] = {'id': 7331, 'name': 'Nordlicht Records', 'profile': 'A small label from [l=Bergen Sound], run by [a=Ola Nord].\r\nFounded in 1996.'}
    H.DG_API['/artists/3001'] = {'id': 3001, 'name': 'Bass Man', 'realname': 'Bernt Nord', 'profile': 'Plays the bass.'}
    SEC = "(name) => [...document.querySelectorAll('section.dci-group')].find(s => ((s.querySelector('.dci-gname strong') || {}).textContent || '').trim() === name)"
    TIP = "(() => { const t = document.getElementById('dci-infotip'); return t && !t.hidden ? [...t.children].map(x => (x.tagName === 'DETAILS' ? (x.open ? '▾' : '▸') : '') + x.innerText.replace(/\\s+/g, ' ').trim()) : null; })()"
    results, out, asked = [], {}, []
    try:
        with sync_playwright() as p:
            for off in ((), ('S977',)):
                b = p.chromium.launch(args=H.LAUNCH_ARGS)
                ctx = H.new_context(b)
                ctx.on('request', lambda r: asked.append(r.url))
                H.RULES_OFF = list(off)
                try:
                    pg, errs = H.open_mb_edit(ctx, companion=False)
                finally:
                    H.RULES_OFF = []
                pg.wait_for_selector('#dci-open', timeout=20000)
                H.open_dashboard(pg)
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
                H.wait_still(pg, "document.body.innerHTML", 10, 500)
                # (two companies of the import linked by hand to the label and the place above)
                names = pg.evaluate("""([lab, pla]) => { const co = [...window.__S.artists.values()].filter(x => x.company && window.__S.rows.some(r => r.artistKey === x.key)).slice(0, 2);
                  [[lab, 'Nordlicht Records', 'label'], [pla, 'Studio Nord', 'place']].forEach(([id, n, et], k) => { Object.assign(co[k], { mbid: id, mbName: n, mbComment: '', status: 'manual', matchTouched: true, entityType: et, dId: null, links: [] }); });
                  return co.map(x => x.name); }""", [LAB, PLA])
                pg.evaluate("window.__dciDraw && window.__dciDraw()")
                out['names'] = names
                BTN = f"(n) => {{ const s = ({SEC})(n); return s ? s.querySelector('[data-tip-from=who]') : null; }}"
                out['btn' + '-'.join(off)] = [pg.evaluate(f"(n) => {{ const b = ({BTN})(n); return b ? [b.dataset.who, b.getAttribute('aria-label')] : null; }}", n) for n in (*names, 'Bass Man')]
                if off:
                    b.close()
                    continue

                def tip(n, k):
                    pg.keyboard.press('Escape')
                    H.settle(pg, 200)
                    pg.evaluate(f"(n) => ({BTN})(n).click()", n)
                    H.wait_for(pg, "(() => { const t = document.getElementById('dci-infotip'); return t && !t.hidden && !/Asking MusicBrainz/.test(t.textContent); })()", 20)
                    out[k] = pg.evaluate(TIP)
                tip(names[0], 'a')
                n0 = len([u for u in asked if '/labels/7331' in u])
                out['dg before'] = n0
                pg.click('#dci-infotip [data-el=who-dg] summary')
                H.wait_for(pg, "/Founded in 1996/.test((document.getElementById('dci-infotip') || {}).textContent || '')", 20)
                out['b'] = pg.evaluate(TIP)
                out['open'] = pg.evaluate("document.querySelector('#dci-infotip [data-el=who-dg]').open")
                tip(names[1], 'c')
                tip(names[0], 'a2')
                out['asked'] = [len([u for u in asked if '/labels/7331' in u]), len([u for u in asked if f'/ws/2/label/{LAB}' in u])]
                tip('Bass Man', 'd')
                pg.click('#dci-infotip [data-el=who-dg] summary')
                H.wait_for(pg, "/Plays the bass/.test((document.getElementById('dci-infotip') || {}).textContent || '')", 20)
                out['d2'] = pg.evaluate(TIP)
                out['errs'] = errs
                b.close()
    finally:
        H.discogs_release, H.MAIN = orig, main0
        for d, k in ((H.LABEL_INFO, LAB), (H.PLACE_INFO, PLA), (H.ARTIST_INFO, BASS), (H.DG_API, '/labels/7331'), (H.DG_API, '/artists/3001')):
            d.pop(k, None)
        H.WEB_URLS.clear()
        H.WEB_URLS.update(web0)
        H.ARTISTS.clear()
        H.ARTISTS.update(arts0)
    for k, v in out.items():
        print(k, v)
    a = out['a']
    results.append(out['btn'][0] == ['label', 'What MusicBrainz says of “Nordlicht Records”'] and out['btn'][1][0] == 'place' and out['btn'][2] == ['artist', 'Who is “Bass Man” in MusicBrainz?'])
    results.append(a[:4] == ['Nordlicht Records · Original Production', 'parent label: Big Holding', 'Norway · founded 1996-05 · dissolved 2004', '▸Aliases (1)'] and a[4] == '▸Discogs profile' and len(a) == 5)
    results.append(out['dg before'] == 0 and out['open'] and out['b'][4] == '▾Discogs profile A small label from Bergen Sound, run by Ola Nord. Founded in 1996.' and out['asked'] == [1, 1])
    results.append(out['c'] == ['Studio Nord · Studio', 'address: Harbour Road 3', 'Bergen · opened 1931'])
    results.append(out['d'][-1] == '▸Discogs profile' and out['d2'][-1] == '▾Discogs profile Real name: Bernt Nord Plays the bass.')
    results.append(out['btnS977'] == [None, None, None] and not out['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_limitall3365():
    """Credits Importer 3.365.0 (collected items F-BUSYWHO, F-BUSYPATIENCE, decided 2026-12-31; rule S976) – MusicBrainz's limit for everyone (HTTP 503 with
    "X-RateLimit-Who: global" or "search-shed", "Retry-After: 1"; the test release of Discogs):
    A) The look-up of the links refused nine times ("global"), then answered: linked (until 3.364.0 given up after eight); the log says once that it is nothing the user did, the footer too,
       and counts the refused requests; no word of a slower pace, the pace stays.
    B) Searches by name refused ("search-shed") four times each: found as always; counted as searches.
    C) Neighbour – the own address's limit (an address in the header), and 429: the slower pace as before, counted as "this address"; the address nowhere: not in the page, the log, the storage.
    D) The pauses (mbBusySec): everyone's limit – "Retry-After" alone seven times, then 2, 4, 8, 16, 30, 30, 30 s, then no more; the own one – the pauses from the start, "Retry-After" the least."""
    main0 = H.MAIN
    H.MAIN = H.MAIN.replace('  const S = {', '  window.__busy = { sec: (k, w, r) => mbBusySec(k, w, r), slow: () => MBB.slow };\n  const S = window.__S = {', 1)
    ENT = """() => Object.fromEntries([...window.__S.artists.values()].filter(a => !a.company).map(a => [a.name, [a.mbid || '', a.status, !!a.notLooked, (a.nameHits || []).length]]))"""
    LOG = "(re) => [...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9)).filter(t => new RegExp(re).test(t))"
    DONE = "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))"
    ADDR = '203.0.113.77'
    out = {}

    def run(p, busy, see=None):
        H.WS_BUSY[:] = busy
        del H.WS_BUSY_HITS[:]
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        pg.click('#dci-open')
        foot = ''
        if see:
            H.wait_for(pg, "(() => { const x = document.querySelector('[data-el=foot-busy]'); return x && !x.hidden; })()", 60)
            foot = pg.evaluate("document.querySelector('[data-el=foot-busy-t]').textContent")
        H.wait_for(pg, DONE, 90)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /refused by MusicBrainz/.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 500)
        r = {'ent': pg.evaluate(ENT), 'foot': foot, 'all': pg.evaluate(LOG, 'overloaded'), 'slow': pg.evaluate(LOG, 'one request every 2 s'), 'count': pg.evaluate(LOG, 'refused by MusicBrainz'),
             'hidden': pg.evaluate("document.querySelector('[data-el=foot-busy]').hidden"), 'hits': len(H.WS_BUSY_HITS), 'errs': errs,
             'leak': pg.evaluate("(a) => [document.body.innerHTML, JSON.stringify({ ...localStorage }), JSON.stringify({ ...sessionStorage })].some(x => x.includes(a))", ADDR),
             'sec': pg.evaluate("[[...Array(16).keys()].map(k => window.__busy.sec(k, 'all', 1)), [...Array(8).keys()].map(k => window.__busy.sec(k, 'own', 5)), window.__busy.sec(8, 'search', 900)]")}
        b.close()
        return r
    try:
        with sync_playwright() as p:
            out['a'] = run(p, [[r'^/ws/2/url\?', 9, 503, 1, 'global']], True)
            out['b'] = run(p, [[r'^/ws/2/(?:artist|label|place)\?query', 4, 503, 0, 'search-shed']])
            out['c'] = run(p, [[r'^/ws/2/url\?', 1, 503, 0, f'ip={ADDR}'], [r'^/ws/2/url\?', 1, 429, 0]])
    finally:
        H.WS_BUSY[:] = []
        H.MAIN = main0
    a, b_, c = out['a'], out['b'], out['c']
    for k, v in out.items():
        print(k, {x: y for x, y in v.items() if x != 'sec'})
    BASS = H.ARTISTS[3001][0]
    results = [a['ent']['Bass Man'][:3] == [BASS, 'linked', False] and a['hits'] == 9 and 'nothing you did' in a['foot'] and len(a['all']) == 1 and not a['slow'] and a['hidden']
               and a['count'] and a['count'][0].startswith('Requests refused by MusicBrainz: 9 – 9 by its limit for everyone, 0 '),
               b_['ent']['Bass Man'][1] == 'linked' and b_['hits'] == 4 and len(b_['all']) == 1 and not b_['slow'] and not any(v[2] for v in b_['ent'].values()) and any(', 4 by the one for searches' in x for x in b_['count']),
               c['ent']['Bass Man'][:2] == [BASS, 'linked'] and len(c['slow']) == 1 and not c['all'] and any('2 by the one for this address' in x for x in c['count']) and not c['leak'] and not a['leak'],
               a['sec'] == [[1, 1, 1, 1, 1, 1, 1, 2, 4, 8, 16, 30, 30, 30, None, None], [5, 5, 8, 16, 30, 30, 30, None], 60],
               not (a['errs'] or b_['errs'] or c['errs'])]
    print('D)', a['sec'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_busyquiet3365():
    """Credits Importer 3.365.0 (collected item F-BUSYQUIET, decided 2026-12-31; rule S976) – a search for something to offer MusicBrainz was too busy for (a festival named in the notes of the
    test release of Discogs; the search of events refused):
    A) Skipped: the hint of the festival without events, the message "Not looked up yet – MusicBrainz was busy: events." with "Look up again" (until 3.364.0 as if there were none); nothing tried by itself.
    B) "Look up again": the event offered, the message gone.
    C) Refused until the tries are used up (short pauses), then answered: asked once more by itself – offered, no message left.
    D) A look-up nobody asks again (the other releases of the release group): "some look-ups got no answer" with "Repeat import".
    E) Neighbour: answered, but no event of that name – no message."""
    NOTES = 'Recorded June, 26, 1993 at the Western Front Lodge, Vancouver, B.C., Canada during the du Maurier, Ltd. International Jazz Festival Vancouver.'
    E1 = H.uid('fefefefe', 1)
    EV = [{'id': E1, 'name': 'du Maurier Ltd. International Jazz Festival Vancouver 1993', 'disambiguation': '', 'type': 'Festival', 'life-span': {'begin': '1993-06-25', 'end': '1993-07-04'}}]
    s0 = {k: list(v) for k, v in H.MB_SEARCH.items()}
    main0, orig = H.MAIN, H.discogs_release
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1).replace('const MB_BUSY_WAITS = [2, 4, 8, 16, 30, 30, 30];', 'const MB_BUSY_WAITS = [1, 1, 1, 1, 1, 1, 1];', 1)

    def rel():
        d = orig()
        d['notes'] = NOTES
        d['companies'] = [c for c in d['companies'] if c['entity_type_name'] != 'Recorded At']
        return d
    H.discogs_release = rel
    DONE = "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))"
    SEE = """() => ({ offers: (window.__S.festivals || []).map(f => (f.offers || []).length), msg: [...document.querySelectorAll('.dci-msg')].filter(m => /MusicBrainz was busy/.test(m.textContent))
      .map(m => [m.textContent.replace(/\\s+/g, ' ').trim(), [...m.querySelectorAll('button[data-act]')].map(b => b.dataset.act)]) })"""
    out = {}
    try:
        with sync_playwright() as p:
            def page(busy, events=EV):
                H.MB_SEARCH['event'] = events
                H.WS_BUSY[:] = busy
                b = p.chromium.launch(args=H.LAUNCH_ARGS)
                ctx = H.new_context(b)
                pg, errs = H.open_mb_edit(ctx, companion=False)
                pg.on('dialog', lambda d: d.accept())
                pg.wait_for_selector('#dci-open', timeout=20000)
                pg.click('#dci-open')
                H.wait_for(pg, DONE, 90)
                return b, pg, errs
            EVENTS = r'^/ws/2/event\?query'
            b, pg, errs = page([[EVENTS, 999, 503, 1, 'search-shed']])
            H.wait_for(pg, "(() => { const x = document.querySelector('[data-el=foot-busy]'); return x && !x.hidden; })()", 60)
            pg.click('[data-act=mb-busy-skip]')
            H.wait_for(pg, "[...document.querySelectorAll('.dci-msg')].some(m => /MusicBrainz was busy/.test(m.textContent))", 60)
            pg.wait_for_timeout(4500)
            out['a'] = pg.evaluate(SEE)
            H.WS_BUSY[:] = []
            pg.click('.dci-msg [data-act=relook-left]')
            H.wait_for(pg, "(window.__S.festivals || []).some(f => (f.offers || []).length)", 40)
            H.wait_still(pg, "document.body.innerHTML", 10, 500)
            out['b'] = pg.evaluate(SEE)
            b.close()
            b, pg, errs2 = page([[EVENTS, 15, 503, 0, 'search-shed']])
            H.wait_for(pg, "(window.__S.festivals || []).some(f => (f.offers || []).length)", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 500)
            out['c'] = [pg.evaluate(SEE), pg.evaluate("[...document.querySelectorAll('#dci-log li')].filter(li => /Looked up again: 1 of 1/.test(li.textContent)).length")]
            pg.evaluate("window.__S.mbLeft = new Map()")
            b.close()
            b, pg, errs3 = page([], [])
            H.wait_still(pg, "document.body.innerHTML", 10, 1500)
            out['e'] = pg.evaluate(SEE)
            b.close()
            b, pg, errs4 = page([[r'^/ws/2/release\?release-group=', 999, 503, 0, 'global']])
            H.wait_for(pg, "[...document.querySelectorAll('.dci-msg')].some(m => /MusicBrainz was busy/.test(m.textContent))", 90)
            H.wait_still(pg, "document.body.innerHTML", 10, 500)
            out['d'] = pg.evaluate(SEE)
            b.close()
            out['errs'] = errs + errs2 + errs3 + errs4
    finally:
        H.WS_BUSY[:] = []
        H.MAIN, H.discogs_release = main0, orig
        H.MB_SEARCH.clear()
        H.MB_SEARCH.update(s0)
    for k, v in out.items():
        print(k, v)
    a, d = out['a'], out['d']
    results = [a['offers'] == [0] and any(t.startswith('Not looked up yet – MusicBrainz was busy: events') and 'relook-left' in acts for t, acts in a['msg']),
               out['b']['offers'] == [1] and not any('Not looked up yet' in t for t, _ in out['b']['msg']),
               out['c'][0]['offers'] == [1] and not out['c'][0]['msg'] and out['c'][1] == 1,
               any('some look-ups got no answer' in t and 'mb-busy-retry' in acts for t, acts in d['msg']),
               out['e'] == {'offers': [0], 'msg': []}, not out['errs']]
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_tabpace3365():
    """Credits Importer 3.365.0 (collected item F-TABPACE, decided 2026-12-31; rule S976) – one pace for all tabs of the browser (a gap of 200 ms here instead of 1.1 s):
    A) Two tabs ask for the time of their next request at once, six times each: twelve times, each at least the gap after the one before – of both tabs together (until 3.364.0 each tab for itself).
    B) In one tab a request the user started and one of the queue together: two times (until 3.364.0 the same one).
    C) What is kept is a time only. A time far ahead (another clock) does not hold anything up. Without Web Locks: still one pace in the tab; a lock that never comes is
       waited for three seconds at most.
    D) The rule off: nothing kept, the tab for itself."""
    main0 = H.MAIN
    H.MAIN = H.MAIN.replace(f'lastMbRequest + {H.MB_GAP}', 'lastMbRequest + 200', 1).replace('  const S = {', '  window.__slot = () => (typeof mbSlot === "function" ? mbSlot() : null);\n  const S = window.__S = {', 1)
    MANY = "async (n) => { const out = []; for (let i = 0; i < n; i++) out.push(await window.__slot()); return out; }"
    out = {}
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            one, e1 = H.open_mb_edit(ctx, companion=False)
            two, e2 = H.open_mb_edit(ctx, companion=False)
            for pg in (one, two):
                pg.wait_for_selector('#dci-open', timeout=20000)
            for pg in (one, two):
                pg.evaluate("(f) => { window.__got = null; (async () => { const out = []; for (let i = 0; i < 6; i++) out.push(await window.__slot()); window.__got = out; })(); }", 0)
            for pg in (one, two):
                H.wait_for(pg, "!!window.__got", 30)
            x, y = one.evaluate("window.__got"), two.evaluate("window.__got")
            both = sorted(x + y)
            out['a'] = [min(m - n for n, m in zip(both, both[1:])), len(both)]
            t = one.evaluate("Promise.all([window.__slot(), window.__slot()])")
            out['b'] = abs(t[1] - t[0])
            out['c'] = [one.evaluate("localStorage.getItem('dci-mb-pace')")]
            one.evaluate("localStorage.setItem('dci-mb-pace', String(Date.now() + 9e6))")
            out['c'].append(one.evaluate("window.__slot().then(t => t - Date.now())"))
            one.evaluate("Object.defineProperty(navigator, 'locks', { value: undefined, configurable: true })")
            t = one.evaluate("Promise.all([window.__slot(), window.__slot(), window.__slot()])")
            out['c'].append(min(abs(t[1] - t[0]), abs(t[2] - t[1])))
            one.evaluate("Object.defineProperty(navigator, 'locks', { value: { request: () => new Promise(() => {}) }, configurable: true })")
            out['c'].append(one.evaluate("(async () => { const t0 = Date.now(); await window.__slot(); return Date.now() - t0; })()"))
            b.close()
            H.RULES_OFF = ['S976']
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            pg, e3 = H.open_mb_edit(H.new_context(b), companion=False)
            pg.wait_for_selector('#dci-open', timeout=20000)
            t = pg.evaluate("Promise.all([window.__slot(), window.__slot()])")
            out['d'] = [abs(t[1] - t[0]), pg.evaluate("localStorage.getItem('dci-mb-pace')")]
            b.close()
            errs = e1 + e2 + e3
    finally:
        H.MAIN = main0
        H.RULES_OFF = []
    print(out, errs)
    results = [out['a'][0] >= 200 and out['a'][1] == 12, out['b'] >= 200, str(out['c'][0]).isdigit() and out['c'][1] < 6000 and out['c'][2] >= 200 and 2900 <= out['c'][3] < 5000, out['d'][0] >= 200 and out['d'][1] is None, not errs]
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_whoagain3370():
    """Credits Importer 3.370.0 (collected item F-WHOAGAIN; rule S977) – who is it, MusicBrainz too busy at first (own test data):
    A) ⓘ beside Bass Man while MusicBrainz does not answer: the pop-up says so, and that it asks once more when opened again; drawn again or opened at once, no request more.
    B) Opened again a few seconds later: asked again, what MusicBrainz says of him (until 3.369.0 the error stayed until the page was loaded again).
    C) Opened once more: nothing asked, the answer kept."""
    if 'window.__S = {' not in H.MAIN:
        H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    main0 = H.MAIN
    BASS = H.ARTISTS[3001][0]
    H.ARTIST_INFO[BASS] = {'name': 'Bass Man', 'type': 'Person', 'life-span': {'begin': '1960'}, 'area': {'name': 'Norway'}}
    BTN = "[...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === 'Bass Man').querySelector('[data-tip-from=who]')"
    TIP = "(() => { const t = document.getElementById('dci-infotip'); return t && !t.hidden ? t.textContent.replace(/\\s+/g, ' ').trim() : ''; })()"
    out = {}
    try:
        H.MAIN = main0.replace('const MB_BUSY_WAITS = [2, 4, 8, 16, 30, 30, 30];', 'const MB_BUSY_WAITS = [1];', 1)
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            pg, errs = H.open_mb_edit(H.new_context(b), companion=False)
            asked = []
            pg.on('request', lambda r: asked.append(r.url) if f'/ws/2/artist/{BASS}?' in r.url and 'url-rels' in r.url else None)
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 500)
            H.WS_BUSY[:] = [[r'^/ws/2/artist/' + BASS, 999, 503, 0, 'global']]
            n0 = len(asked)
            pg.evaluate(f"{BTN}.click()")
            H.wait_for(pg, f"/did not answer/.test({TIP})", 60)
            out['error'] = pg.evaluate(TIP)
            out['n1'] = len(asked) - n0
            H.WS_BUSY[:] = []
            pg.keyboard.press('Escape')
            pg.evaluate(f"{BTN}.click()")
            H.settle(pg, 300)
            out['atOnce'] = [pg.evaluate(TIP) == out['error'], len(asked) - n0 - out['n1']]
            pg.keyboard.press('Escape')
            pg.wait_for_timeout(3300)
            pg.evaluate(f"{BTN}.click()")
            H.wait_for(pg, f"/Norway/.test({TIP})", 20)
            out['again'] = pg.evaluate(TIP)
            out['n2'] = len(asked) - n0 - out['n1']
            pg.keyboard.press('Escape')
            pg.wait_for_timeout(3300)
            pg.evaluate(f"{BTN}.click()")
            H.settle(pg, 500)
            out['n3'] = len(asked) - n0 - out['n1'] - out['n2']
            out['kept'] = pg.evaluate(TIP) == out['again']
            out['errs'] = errs
            b.close()
    finally:
        H.MAIN = main0
        H.WS_BUSY[:] = []
        H.ARTIST_INFO.pop(BASS, None)
    for k, v in out.items():
        print(k, v)
    results = ['open this again to ask once more' in out['error'] and out['n1'] >= 1 and out['atOnce'] == [True, 0], 'Norway' in out['again'] and '1960' in out['again'] and out['n2'] == 1, out['n3'] == 0 and out['kept'], not out['errs']]
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


run_cases(globals())
