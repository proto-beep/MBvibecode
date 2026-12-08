"""Dates & tracks: the date matrix, dragging dates and track groups, the pools (Credits Importer 3.31.1: the tests of this topic as cases, collected item 103).

Cases: matrix, dragdates, pools, poolsmx, tracksdrop, titledates (3.31.7), poolsopen (3.32.1), dmgoto (3.32.8), workgroups (3.35.6), foldapply (3.40.9) – each the former smoke/t_<case>.py, unchanged; `python3 t_dates_matrix.py <case> …` runs only those."""
import json
import harness as H  # noqa: F401 – used by the cases
from caserun import run_cases, sync_playwright  # noqa: F401 – the shared browser


def settle(pg):
    """[3.80.0] (Z-FLK) The dashboard after the import and its checks: the import complete, then its page unchanged for 300 ms (until
    3.79.0 a fixed 1–1.5 s); (review) the whole page compared, not its length, and a page that does not come to rest fails."""
    H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
    assert H.wait_still(pg, "document.body.innerHTML", 15, 300), 'the dashboard did not come to rest'


def case_matrix():
    """Date matrix by hand: drag a date into a column and a track group onto it, apply; the click alternative
    (grip, then "place here"); the cell editor (column, track groups); moving a cell; a date with track groups
    in the matrix dropped onto a row; "apply automatically"; the matrix is still there after a reload."""
    import re
    import zooid
    from common_rows import lib, cells, stage

    zooid.setup('No dates here.')
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        head = lambda: re.sub(r'\s+', ' ', pg.locator('.dci-pools-head').inner_text())
        print('Ohne Daten eingeklappt:', pg.locator('.dci-pools-toggle').get_attribute('aria-expanded'), '|', head())
        pg.click('.dci-pools-toggle'); H.settle(pg, 150)

        def new_date(name, y, m, d):
            pg.click('[data-act=pool-new]')
            pg.fill('[data-f=pf-name]', name); pg.fill('[data-f=pf-by]', y); pg.fill('[data-f=pf-bm]', m); pg.fill('[data-f=pf-bd]', d)
            pg.click('[data-act=pf-copy]')
            pg.click('[data-act=pool-save]'); H.settle(pg, 200)

        def new_group(name, tracks):
            pg.click('[data-act=tg-new]')
            if name:
                pg.fill('[data-f=tg-name]', name)
            for i in tracks:
                pg.check(f'[data-f=tg-track][data-i="{i - 1}"]')
            pg.click('[data-act=tg-save]'); H.settle(pg, 200)
        new_date('Session A', '2025', '06', '25')
        new_date('Overdub', '2025', '07', '02')
        new_group('', [1, 2, 3, 4, 5])
        new_group('Overdubs', [7, 8])
        ids = pg.evaluate("[...document.querySelectorAll('.dci-pchip-date')].map(c => c.dataset.id)")
        tgs = pg.evaluate("[...document.querySelectorAll('.dci-pchip-tg')].map(c => c.dataset.id)")
        # 1) drag & drop: "Session A" into Performance, "Tracks 1–5" onto it
        pg.drag_and_drop(f'.dci-pchip-date[data-id="{ids[0]}"]', '[data-dmdrop=performance]'); H.settle(pg, 200)
        pg.drag_and_drop(f'.dci-pchip-tg[data-id="{tgs[0]}"]', '.dci-dm-col[data-dmcol=performance] .dci-dm-cell'); H.settle(pg, 200)
        print('1) nach Ziehen:', cells(pg)['performance'], '| Hinweis:', pg.locator('.dci-dm-foot .dci-dm-pending').count())
        ok1 = cells(pg)['performance'] == [['Session A · 2025-06-25', ['Tracks 1–5'], False]] and lib(pg)[0][1] == ''
        # (3.184.0, Z-APPLYFOLD) "✓ Apply & fold" in the middle of the head, beside "fold": applies and folds the bar
        af = pg.locator('.dci-pools-c [data-act=dm-apply-fold]').count()
        pg.click('.dci-pools-c [data-act=dm-apply-fold]'); H.settle(pg, 400)
        folded = pg.locator('.dci-pools-toggle').get_attribute('aria-expanded')
        print('   „Apply & fold“:', af, '| danach offen:', folded, '| Knopf weg:', pg.locator('[data-act=dm-apply-fold]').count())
        ok_af = af == 1 and folded == 'false' and pg.locator('[data-act=dm-apply-fold]').count() == 0
        pg.click('.dci-pools-toggle'); H.settle(pg, 200)
        print('   nach „Anwenden“ – Liberty:', lib(pg))
        ok1 = ok1 and lib(pg) == [([1, 2, 3, 4, 5], '2025-06-25'), ([6, 7, 8, 9, 10], '')] and ok_af
        # 2) click alternative: grip of "Overdub", then "place here" in Mix; grip of "Overdubs", then "tracks here"
        pg.click(f'.dci-pchip-date[data-id="{ids[1]}"] [data-act=dm-pick]'); H.settle(pg, 150)
        focus = pg.evaluate("document.activeElement.dataset.act + ':' + (document.activeElement.dataset.col || '')")
        pg.click('[data-act=dm-drop-here][data-col=mix]'); H.settle(pg, 150)
        pg.click(f'.dci-pchip-tg[data-id="{tgs[1]}"] [data-act=dm-pick]'); H.settle(pg, 150)
        pg.locator('.dci-dm-col[data-dmcol=mix] [data-act=dm-drop-here]').click(); H.settle(pg, 150)
        print('2) per Klick: Fokus danach', focus, '| Mix:', cells(pg)['mix'])
        ok2 = focus == 'dm-drop-here:performance' and cells(pg)['mix'] == [['Overdub · 2025-07-02', ['Overdubs'], False]]
        # 3) the editor moves "Overdub" to Performance (select), a cell is moved back by dragging
        pg.locator('.dci-dm-col[data-dmcol=mix] [data-act=dm-edit]').first.click(); H.settle(pg, 150)
        pg.select_option('.dci-dm-editor [data-f=dm-col]', 'performance'); H.settle(pg, 200)
        print('3) Editor → Performance:', cells(pg)['performance'])
        ok3 = len(cells(pg)['performance']) == 2 and cells(pg)['mix'] == []
        pg.click('[data-act=dm-apply]'); H.settle(pg, 400)
        print('   Liberty (Overdub auf 7–8 dazu):', lib(pg))
        ok3 = ok3 and sorted(lib(pg)) == sorted([([1, 2, 3, 4, 5], '2025-06-25'), ([6, 9, 10], ''), ([7, 8], '2025-07-02')])
        cell = pg.evaluate("document.querySelectorAll('.dci-dm-col[data-dmcol=performance] .dci-dm-cell')[1].dataset.id")
        pg.drag_and_drop(f'.dci-dm-cell[data-id="{cell}"]', '[data-dmdrop=mastering]'); H.settle(pg, 200)
        ok3 = ok3 and len(cells(pg)['mastering']) == 1
        print('   gezogen nach Mastering:', cells(pg)['mastering'])
        # 4) "apply automatically": the change goes onto the rows at once
        pg.check('[data-f=dm-auto]'); H.settle(pg, 400)
        print('4) automatisch an – Liberty:', lib(pg), '| noch offen:', pg.locator('.dci-dm-foot .dci-dm-pending').count())
        ok4 = sorted(lib(pg)) == sorted([([1, 2, 3, 4, 5], '2025-06-25'), ([6, 7, 8, 9, 10], '')])
        pg.locator('.dci-dm-col[data-dmcol=performance] [data-act=dm-tg-remove]').first.click(); H.settle(pg, 400)
        print('   Track-Gruppe weg → Session A für alle:', lib(pg))
        ok4 = ok4 and lib(pg) == [(list(range(1, 11)), '2025-06-25')]
        pg.uncheck('[data-f=dm-auto]')
        # 5) a date with track groups in the row's column dropped onto a row: only on those tracks
        pg.drag_and_drop(f'.dci-pchip-tg[data-id="{tgs[0]}"]', '.dci-dm-col[data-dmcol=performance] .dci-dm-cell'); H.settle(pg, 200)
        pg.click('[data-act=dm-apply]'); H.settle(pg, 300)
        grp = pg.locator('.dci-group').filter(has=pg.locator('.dci-gname strong', has_text='Henry Threadgill')).first
        rows_before = lib(pg, 'Henry Threadgill')
        grp.locator('tr.dci-row').nth(1).locator('.dci-c-date').scroll_into_view_if_needed()
        pg.drag_and_drop(f'.dci-pchip-date[data-id="{ids[0]}"]', '.dci-group:has(.dci-gname strong:text("Henry Threadgill")) tr.dci-row >> nth=1 >> .dci-c-date'); H.settle(pg, 300)
        warn = [m for m in pg.locator('.dci-msg').all_inner_texts() if 'none of the tracks' in m]
        print('5) „Session A“ auf Zeile 6–10 gezogen:', warn[-1][:80] if warn else 'keine Meldung', '| unverändert:', lib(pg, 'Henry Threadgill') == rows_before)
        ok5 = bool(warn) and lib(pg, 'Henry Threadgill') == rows_before
        stage(pg)
        staged = pg.evaluate("MB.relationshipEditor.state.added.filter(r => r.entity0.name === 'Liberty Ellman').map(r => r.entity1.name.replace('Piece ', '#') + (r.begin_date ? ' ' + r.begin_date.month + '-' + r.begin_date.day : ''))")
        print('   Liberty vorgemerkt:', sorted(staged, key=lambda x: int(x.split()[0][1:])))
        # 6) after a reload the matrix is still there; the folding is remembered
        pg.reload(); pg.add_script_tag(content=H.MAIN); pg.wait_for_selector('#dci-open', timeout=20000)
        pg.click('#dci-open'); pg.wait_for_selector('.dci-dm-cell', timeout=30000); H.settle(pg, 300)
        print('6) nach Neuladen:', {k: v for k, v in cells(pg).items() if v}, '| offen:', pg.locator('.dci-pools-toggle').get_attribute('aria-expanded'))
        ok6 = cells(pg)['performance'] == [['Session A · 2025-06-25', ['Tracks 1–5'], False]] and len(cells(pg)['mastering']) == 1
        print('Ergebnis:', 'OK' if all([ok1, ok2, ok3, ok4, ok5, ok6]) and len(staged) == 10 else 'FEHLER', [ok1, ok2, ok3, ok4, ok5, ok6], '| Fehler:', errs)
        b.close()


def case_dragdates():
    """Pool dates by drag & drop (the stamp is gone): onto the date field of a row (also one with a date of its own),
    onto the column date and a cell of the works matrix; a date onto another date makes a period (pool and matrix);
    all dates of the Discogs notes go into the pool; cleared pools come back when the release is opened again;
    "load again from Discogs" (with and without the dates made by hand); "Cover Art" keeps "cover art" as wording."""
    H.RULES_OFF = ['D022', 'S083']  # [3.32.0] about the period and "choose": without D022 (what the days have in common at once)
    import re
    from common_rows import cells, drag, date_field

    orig = H.discogs_release


    def rel():
        d = orig()
        # (a year without a word naming its group; [3.28.5] "Originally released 1975" is a release year now and left out, D018)
        d['notes'] = 'Dedicated to the band, 1975.\n' + d['notes']
        d['extraartists'].append({'name': 'Photo Guy', 'anv': '', 'role': 'Cover Art', 'tracks': '', 'id': 3006, 'join': ''})
        return d


    H.discogs_release = rel
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 300)
        chips = lambda: [re.sub(r'\s+', ' ', c) for c in pg.evaluate("[...document.querySelectorAll('.dci-pchip-date .dci-chip-main')].map(b => __chipText(b))")]
        ids = lambda: pg.evaluate("[...document.querySelectorAll('.dci-pchip-date')].map(c => c.dataset.id)")
        idof = lambda text: pg.evaluate(f"[...document.querySelectorAll('.dci-pchip-date')].find(c => c.querySelector('.dci-chip-main') && __chipText(c.querySelector('.dci-chip-main')).trim().startsWith({text!r})).dataset.id")
        row = lambda name: pg.locator('.dci-group').filter(has=pg.locator('.dci-gname', has_text=name)).first.locator('tr.dci-row').first
        dcell = lambda name: f'tr[data-row="{row(name).get_attribute("data-row")}"] .dci-c-date'
        val = lambda name, f: date_field(row(name), f)
        msgs = [m[:90] for m in pg.locator('.dci-msg').all_inner_texts()]
        print('1) Pool:', chips(), '| Meldungen:', msgs)
        ok1 = len(chips()) == 4 and any('1975' in c for c in chips()) and any(c.startswith('Performance 1 (month) · 2001-03') for c in chips()) \
            and any('no word naming' in m for m in msgs) and pg.locator('[data-act=pool-stamp]').count() == 0
        # 2) onto a row with a date of its own: ([3.78.0] Z-DND) replaced with ⇧ Shift (without it the row would keep its date and the
        # new one get a row of its own – t_entries.py dnd378)
        row('Guitar Guy').locator('[data-act=date-open]').click(); pg.keyboard.type('1999'); H.settle(pg, 300)
        perf = idof('Performance 1 ·')
        drag(pg, f'.dci-pchip-date[data-id="{perf}"] .dci-chip-main', dcell('Guitar Guy'), shift=True)
        # ([3.38.4] the footer lower: the field of Keys Guy lay near the bottom edge, where the dashboard scrolls while dragging –
        # dragged as above, from the middle)
        drag(pg, f'.dci-pchip-date[data-id="{perf}"] .dci-chip-main', dcell('Keys Guy')); H.settle(pg, 300)
        print('2) Guitar Guy:', val('Guitar Guy', 'rd-by'), val('Guitar Guy', 'rd-bm'), val('Guitar Guy', 'rd-bd'), '| Keys Guy:', val('Keys Guy', 'rd-by'), val('Keys Guy', 'rd-bm'))
        ok2 = (val('Guitar Guy', 'rd-by'), val('Guitar Guy', 'rd-bm'), val('Guitar Guy', 'rd-bd')) == ('2001', '03', '01') and val('Keys Guy', 'rd-bm') == '03'
        # 3) works matrix: column date and the date of a cell
        head = pg.locator('[data-colhead] .dci-mx-card').first
        head.scroll_into_view_if_needed()
        # a pool date dropped onto the head of a column: the column date (its fields are in the ▾ menu)
        pg.drag_and_drop(f'.dci-pchip-date[data-id="{perf}"]', '[data-colhead] .dci-mx-card >> nth=0'); H.settle(pg, 400)
        chip = pg.locator('[data-colhead] .dci-mx-datechip').first.inner_text() if pg.locator('[data-colhead] .dci-mx-datechip').count() else ''
        pg.locator('[data-colhead] [data-act=mx-colmenu]').first.click(); H.settle(pg, 300)
        cd = pg.locator('[data-colhead] [data-f=cd-by]').first.input_value()
        pg.locator('[data-colhead] [data-act=mx-colmenu]').first.click(); H.settle(pg, 200)
        print('   Datum im Spaltenkopf:', chip)
        on = pg.locator('.dci-mx-cell.dci-mx-on').first
        mix = idof('Mix 1')
        # ([3.56.0, Z-CWR] the first cell is Writer W's writer on track 1, left out beside the composer in MusicBrainz: the next one;
        # [3.57.0, Z-NWA] nor a cell of WORK1, a work MusicBrainz has: locked)
        pg.drag_and_drop(f'.dci-pchip-date[data-id="{mix}"]', '.dci-mx-cell.dci-mx-on:not(.dci-mx-locked):not(:has(.dci-mxchip-cwr)) >> nth=0'); H.settle(pg, 400)
        own = pg.locator('.dci-mx-cell.dci-mx-on sup').count()
        print('3) Spaltendatum Jahr:', cd, '| Zellen mit eigenem Datum (⌚):', own)
        ok3 = cd == '2001' and own >= 1
        # 4) a date onto another date in the pool: a period of both
        pg.drag_and_drop(f'.dci-pchip-date[data-id="{mix}"]', f'.dci-pchip-date[data-id="{perf}"]'); H.settle(pg, 300)
        print('4) Pool nach Zusammenziehen:', chips())
        ok4 = any('2001-03-01 – 2001-05' in c and '+' in c for c in chips()) and len(chips()) == 5
        # 5) in the matrix: "Mix 1" (cell) onto "Performance 1" (cell) → one cell with the period, the mix cell goes
        perf_cell = pg.locator('.dci-dm-col[data-dmcol=performance] .dci-dm-cell').first
        pg.drag_and_drop('.dci-dm-col[data-dmcol=mix] .dci-dm-cell', '.dci-dm-col[data-dmcol=performance] .dci-dm-cell .dci-dm-date'); H.settle(pg, 300)
        print('5) Matrix:', {k: v for k, v in cells(pg).items() if v}, '| Pool:', len(chips()))
        ok5 = cells(pg)['mix'] == [] and cells(pg)['performance'][0][0].endswith('2001-03-01 – 2001-05') and len(chips()) == 5
        # 6) cleared pools come back when the release is opened again
        pg.click('[data-act=pool-clear][data-what=dates]'); pg.click('[data-act=pool-clear-do]'); H.settle(pg, 200)
        pg.click('[data-act=pool-clear][data-what=tracks]') if pg.locator('[data-act=pool-clear][data-what=tracks]:not([disabled])').count() else None
        if pg.locator('[data-act=pool-clear-do]').count():
            pg.click('[data-act=pool-clear-do]')
        print('6) geleert:', len(chips()))
        pg.reload(); pg.add_script_tag(content=H.MAIN); pg.wait_for_selector('#dci-open', timeout=20000)
        pg.click('#dci-open'); pg.wait_for_selector('.dci-pchip-date', timeout=30000); H.settle(pg, 600)
        print('   nach Neuladen der Seite:', chips(), '| Matrix:', {k: len(v) for k, v in cells(pg).items() if v})
        ok6 = len(chips()) == 4 and len(cells(pg)['performance']) == 1 and len(cells(pg)['mix']) == 1
        # 7) "load again from Discogs": own dates stay unless ticked
        pg.click('[data-act=pool-new]'); pg.fill('[data-f=pf-name]', 'Mine'); pg.fill('[data-f=pf-by]', '2003'); pg.click('[data-act=pf-copy]'); pg.click('[data-act=pool-save]'); H.settle(pg, 200)
        pg.locator('.dci-dm-col[data-dmcol=mix] [data-act=dm-remove]').first.click(); H.settle(pg, 150)
        pg.click('[data-act=pool-clear][data-what=reload]'); H.settle(pg, 100)
        print('7) Rückfrage:', re.sub(r'\s+', ' ', pg.locator('.dci-pool-clear').inner_text())[:160])
        pg.click('[data-act=pool-reload-do]'); H.settle(pg, 300)
        after1 = (chips(), {k: len(v) for k, v in cells(pg).items() if v})
        pg.click('[data-act=pool-clear][data-what=reload]'); pg.check('[data-f=pool-reload-all]'); pg.click('[data-act=pool-reload-do]'); H.settle(pg, 300)
        after2 = chips()
        print('   neu geladen:', after1, '| mit „auch eigene“:', after2)
        ok7 = len(after1[0]) == 5 and any('Mine' in c for c in after1[0]) and after1[1].get('mix') == 1 and len(after2) == 4 and not any('Mine' in c for c in after2)
        # 8) "Cover Art": artwork with the wording "cover art"
        pg.click('[data-act=rules]'); H.settle(pg, 200)
        pg.fill('#dci-rules [data-rf=test]', 'Cover Art'); H.settle(pg, 200)
        res = re.sub(r'\s+', ' ', pg.locator('#dci-rules [data-rf=result]').inner_text())
        print('8) Regeltest „Cover Art“:', res[:220])
        ok8 = 'cover art' in res.lower().replace('cover art', 'X', 1).lower() or res.lower().count('cover art') >= 2
        print('Ergebnis:', 'OK' if all([ok1, ok2, ok3, ok4, ok5, ok6, ok7, ok8]) else 'FEHLER', [ok1, ok2, ok3, ok4, ok5, ok6, ok7, ok8], '| Fehler:', errs)
        b.close()


def case_pools():
    """Dates & tracks as one block: open when dates were found, folded state remembered; clearing all track
    groups (dates in the matrix become dashed suggestions for all tracks) and all dates (also of other
    releases), rows keep their dates as their own; the list of created works stays. [3.32.1] Loaded again, the notes'
    dates are placed anew as suggestions waiting for "Apply": the block is open for that import, "folded" stays stored."""
    import re
    import zooid
    from common_rows import lib, cells

    zooid.setup(zooid.NOTES_TWO_DAYS)
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.evaluate("""() => { localStorage.setItem('dci-date-pool:other', '[{"id":"d1","name":"X","begin":{"year":1999},"end":{"year":1999},"ended":true}]');
      localStorage.setItem('dci-date-matrix:other', '{"cells":[],"found":"x"}'); localStorage.setItem('dci-track-pool:other', '[{"id":"t1","name":"T","tracks":[0]}]');
      localStorage.setItem('dci-created-works:other', '[{"i":0,"gid":"g"}]'); }""")
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 300)
        store = lambda: pg.evaluate("Object.keys(localStorage).filter(k => k.endsWith(':other')).sort()")
        print('1) offen (Daten gefunden):', pg.locator('.dci-pools-toggle').get_attribute('aria-expanded'))
        ok1 = pg.locator('.dci-pools-toggle').get_attribute('aria-expanded') == 'true'
        pg.locator('[data-act=dm-apply]').first.evaluate('b => b.click()'); H.settle(pg, 400)
        applied = lib(pg)
        # 2) all track groups go: the dates stay in the matrix, dashed, for all tracks; rows keep their dates
        pg.click('[data-act=pool-clear][data-what=tracks]'); H.settle(pg, 150)
        print('2) Rückfrage:', re.sub(r'\s+', ' ', pg.locator('.dci-pool-clear').inner_text())[:200])
        pg.click('[data-act=pool-clear-do]'); H.settle(pg, 300)
        print('   Matrix:', cells(pg)['performance'], '| Meldung:', [m[:70] for m in pg.locator('.dci-msg').all_inner_texts() if 'track groups' in m])
        print('   Liberty:', lib(pg), '| Speicher anderer Releases:', store())
        ok2 = all(c[2] and not c[1] for c in cells(pg)['performance']) and lib(pg) == applied and 'dci-track-pool:other' in store()
        # 3) all dates go, also those of other releases; rows keep their dates; "Apply" leaves them alone
        pg.click('[data-act=pool-clear][data-what=dates]'); H.settle(pg, 150)
        print('3) Rückfrage:', re.sub(r'\s+', ' ', pg.locator('.dci-pool-clear').inner_text())[:220])
        pg.check('[data-f=pool-clear-all]')
        pg.click('[data-act=pool-clear-do]'); H.settle(pg, 300)
        print('   Pool:', pg.locator('.dci-pchip-date').count(), '| Matrix:', sum(len(v) for v in cells(pg).values()), '| Speicher anderer Releases:', store())
        pg.locator('[data-act=dm-apply]').first.evaluate('b => b.click()'); H.settle(pg, 300)
        print('   Liberty nach „Anwenden“ mit leerer Matrix:', lib(pg))
        ok3 = pg.locator('.dci-pchip-date').count() == 0 and lib(pg) == applied and store() == ['dci-created-works:other', 'dci-track-pool:other']
        # 4) folded: one line with the counts; remembered after a reload
        pg.click('.dci-pools-toggle'); H.settle(pg, 150)
        print('4) eingeklappt:', re.sub(r'\s+', ' ', pg.locator('.dci-pools-head').inner_text()), '| Matrix sichtbar:', pg.locator('.dci-dm').count())
        ok4 = pg.locator('.dci-dm').count() == 0
        pg.reload(); pg.add_script_tag(content=H.MAIN); pg.wait_for_selector('#dci-open', timeout=20000)
        pg.click('#dci-open'); pg.wait_for_selector('.dci-pools-head', timeout=30000); settle(pg)
        print('   nach Neuladen offen?', pg.locator('.dci-pools-toggle').get_attribute('aria-expanded'))
        # [3.32.1] open for this import (suggestions wait for "Apply", item 109), the folded state stays stored
        ok4 = ok4 and pg.locator('.dci-pools-toggle').get_attribute('aria-expanded') == 'true' and pg.evaluate("localStorage.getItem('dci-pools-open')") == 'false'
        print('Ergebnis:', 'OK' if all([ok1, ok2, ok3, ok4]) else 'FEHLER', [ok1, ok2, ok3, ok4], '| Fehler:', errs)
        b.close()


def case_poolside():
    """Credits Importer 3.42.1 (collected item Z-TP): the track pool to the right of the date pool; one below the other only when
    they do not fit in one line. The pools of the release: one date ("Session" 2001-03-02) and one track group ("Tracks 1–2").
    A) 1500 px wide: the date pool and the track pool side by side (the same top, the track pool to the right; until 3.42.0 always
       one below the other).
    B) 600 px wide: the track pool below the date pool ([3.278.0] S725: "Dates & tracks" opened by hand there).
    C) The Zooid notes (three dates, two groups) at 1500 px: too long for one line – one below the other again."""
    import zooid
    POS = """(() => { const r = (s) => { const e = document.querySelector(s); if (!e) return null; const x = e.getBoundingClientRect(); return [Math.round(x.left), Math.round(x.top), Math.round(x.right), Math.round(x.bottom)]; };
      return { d: r('[data-el=pool-col-dates] .dci-pool-dates'), t: r('[data-el=pool-col-tracks] .dci-tracks-bar') }; })()"""
    results = []

    def opened(pg):
        H.open_dashboard(pg)
        H.settle(pg, 500)
        if pg.locator('.dci-pools-toggle').get_attribute('aria-expanded') != 'true':
            pg.click('.dci-pools-toggle'); H.settle(pg, 300)
        H.wait_for(pg, "!!document.querySelector('[data-el=pool-col-tracks] .dci-tracks-bar')", 30)
        H.settle(pg, 300)
    orig = H.discogs_release

    def rel():
        d = orig()
        d['notes'] = ''  # (no dates from the notes: only the pools below)
        return d
    H.discogs_release = rel
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.evaluate(f"""() => {{ localStorage.setItem('dci-date-pool:{H.REL}', JSON.stringify([{{ id: 'd1', name: 'Session', begin: {{ year: 2001, month: 3, day: 2 }}, end: {{ year: 2001, month: 3, day: 2 }}, ended: true }}]));
          localStorage.setItem('dci-track-pool:{H.REL}', JSON.stringify([{{ id: 't1', name: 'Tracks 1–2', tracks: [0, 1] }}])); }}""")
        pg.reload()
        pg.add_script_tag(content=H.MAIN) if not pg.evaluate("!!document.getElementById('dci-open')") else None
        pg.wait_for_selector('#dci-open', timeout=20000)
        opened(pg)
        a0 = pg.evaluate(POS)
        pg.set_viewport_size({'width': 600, 'height': 1000}); H.settle(pg, 600)
        # ([3.278.0] S725: below 600 px "Dates & tracks" is folded – opened by hand there)
        if pg.evaluate("document.querySelector('#dci-overlay .dci-pools-toggle').getAttribute('aria-expanded')") != 'true':
            pg.evaluate("document.querySelector('#dci-overlay .dci-pools-toggle').click()"); H.settle(pg, 400)
        b0 = pg.evaluate(POS)
        print('A) 1500:', a0, '| B) 600:', b0)
        results.append(a0['d'] and a0['t'] and abs(a0['d'][1] - a0['t'][1]) <= 4 and a0['t'][0] >= a0['d'][2])
        results.append(b0['d'] and b0['t'] and b0['t'][1] >= b0['d'][3] - 2)
        b.close()
        H.discogs_release = orig
        zooid.setup(zooid.NOTES_TWO_DAYS)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs2 = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        opened(pg)
        c0 = pg.evaluate(POS)
        print('C) Zooid 1500:', c0)
        results.append(c0['d'] and c0['t'] and c0['t'][1] >= c0['d'][3] - 2)
        print('Fehler:', errs, errs2)
        results.append(not errs and not errs2)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_poolsmx():
    """Credits Importer 3.30.3: the date pool and the track pool fold on their own, scroll bars of the works matrix
    (collected items 93, 94; 2026-10-25).
    A) "Dates & tracks" folded with "keep the pools in the bar": "▾ Date pool" folds the date pool in – "▸ Date pool (3)",
       no chips, stored; the track pool stays; after reloading still folded; "▸ Date pool" shows it again (nothing stored).
    B) Open block: the same button folds the track pool there ("▸ Track pool (1)"), and shows it again.
    C) Works matrix, 1000 px wide: a scroll bar above the matrix (it is wider than the window); moving it moves the matrix,
       moving the matrix moves it. The lower edge of the matrix out of view: a second bar at the bottom of the visible
       area (at its very lower edge, [3.30.5]); the lower edge in view: no second bar."""
    KEPT = """(() => { const b = document.querySelector('[data-el=dates]'); const lab = (sel) => { const x = b.querySelector(sel + ' [data-act=pool-fold]'); return x ? x.textContent.replace(/\\s+/g, ' ').trim() : null; };
  return { dates: lab('.dci-pool-dates'), tracks: lab('.dci-tracks-bar'), dchips: b.querySelectorAll('.dci-pchip-date').length, tchips: b.querySelectorAll('.dci-pchip-tg').length,
    stored: localStorage.getItem('dci-pool-fold') }; })()"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.set_viewport_size({'width': 1000, 'height': 700})
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 600)
        # a track group, so that both pools have chips
        pg.evaluate(f"localStorage.setItem('dci-track-pool:{H.REL}', JSON.stringify([{{ id: 'tg1', name: 'Side A', tracks: [0, 1] }}]))")
        pg.reload()
        pg.add_script_tag(content=H.MAIN)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "document.querySelector('.dci-pools-toggle') && document.querySelector('.dci-mx-wrap')", 60)
        H.settle(pg, 800)
        # [3.32.1] the suggestions of the notes applied: otherwise each import opens the pools for them (item 109)
        pg.click('[data-act=dm-apply]')
        H.settle(pg, 500)
        st = lambda: pg.evaluate(KEPT)
        # A) the folded block with the kept pools
        if pg.evaluate("document.querySelector('.dci-pools-toggle').getAttribute('aria-expanded')") == 'true':
            pg.click('.dci-pools-toggle')
            H.settle(pg, 300)
        a0 = st()
        pg.click('[data-el=dates] .dci-pool-dates [data-act=pool-fold]')
        H.settle(pg, 300)
        a1 = st()
        pg.reload()
        pg.add_script_tag(content=H.MAIN)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "document.querySelector('.dci-pools-toggle')", 60)
        H.settle(pg, 800)
        a2 = st()
        pg.click('[data-el=dates] .dci-pool-dates [data-act=pool-fold]')
        H.settle(pg, 300)
        a3 = st()
        print('A) Leiste:', a0, '\n   Date pool zu:', a1, '\n   neu geladen:', a2, '\n   wieder auf:', a3)
        results.append(a0['dates'] == '▾ Date pool' and a0['dchips'] >= 1 and a0['tchips'] == 1 and a1['dates'] == '▸ Date pool (%d)' % a0['dchips'] and a1['dchips'] == 0
                       and a1['tchips'] == 1 and a1['stored'] == '{"dates":true}' and a2['dates'] == a1['dates'] and a3['dates'] == '▾ Date pool' and a3['dchips'] == a0['dchips']
                       and a3['stored'] is None)
        # B) the open block
        pg.click('.dci-pools-toggle')
        H.settle(pg, 300)
        pg.click('[data-el=dates] .dci-pools-body .dci-tracks-bar [data-act=pool-fold]')
        H.settle(pg, 300)
        b1 = st()
        pg.click('[data-el=dates] .dci-pools-body .dci-tracks-bar [data-act=pool-fold]')
        H.settle(pg, 300)
        b2 = st()
        print('B) offen – Track pool zu:', b1, '| wieder auf:', b2)
        results.append(b1['tracks'] == '▸ Track pool (1)' and b1['tchips'] == 0 and b2['tracks'] == '▾ Track pool' and b2['tchips'] == 1)
        pg.click('.dci-pools-toggle')
        H.settle(pg, 300)
        # C) the scroll bars of the works matrix
        MX = """(() => { const w = document.querySelector('.dci-mx-wrap'); const t = document.querySelector('[data-mxhs=top]'); const bt = document.querySelector('[data-mxhs=bottom]');
      const body = document.querySelector('#dci-overlay .dci-body').getBoundingClientRect();
      return { over: w.scrollWidth > w.clientWidth, top: !t.hidden, bottom: !bt.hidden, wl: Math.round(w.scrollLeft), tl: Math.round(t.scrollLeft), bl: Math.round(bt.scrollLeft),
        bottomIn: !bt.hidden && bt.getBoundingClientRect().bottom <= body.bottom + 1 && bt.getBoundingClientRect().top >= body.top,
        atEdge: !bt.hidden && Math.abs(bt.getBoundingClientRect().bottom - body.bottom) <= 2 }; })()"""
        pg.evaluate("document.querySelector('.dci-mx-wrap').scrollIntoView({ block: 'start' })")
        H.settle(pg, 300)
        c0 = pg.evaluate(MX)
        pg.evaluate("(() => { const t = document.querySelector('[data-mxhs=top]'); t.scrollLeft = 200; t.dispatchEvent(new Event('scroll')); })()")
        H.settle(pg, 300)
        c1 = pg.evaluate(MX)
        pg.evaluate("(() => { const w = document.querySelector('.dci-mx-wrap'); w.scrollLeft = 60; w.dispatchEvent(new Event('scroll')); })()")
        H.settle(pg, 300)
        c2 = pg.evaluate(MX)
        # the matrix starts near the bottom of the visible area: its lower edge out of view
        pg.evaluate("""(() => { const body = document.querySelector('#dci-overlay .dci-body'); const w = document.querySelector('.dci-mx-wrap');
      body.scrollTop += w.getBoundingClientRect().top - body.getBoundingClientRect().bottom + 160; })()""")
        H.settle(pg, 500)
        c3 = pg.evaluate(MX)
        pg.evaluate("document.querySelector('.dci-mx-end').scrollIntoView({ block: 'center' })")
        H.settle(pg, 500)
        c4 = pg.evaluate(MX)
        print('C) Matrix:', c0, '\n   oben 200:', c1, '\n   Matrix 60:', c2, '\n   unterer Rand außer Sicht:', c3, '\n   in Sicht:', c4)
        results.append(c0['over'] and c0['top'] and c1['wl'] == 200 and c2['tl'] == 60 and c3['bottom'] and c3['bottomIn'] and c3['atEdge'] and c3['bl'] == 60 and not c4['bottom'])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_tracksdrop():
    """Track groups by drag & drop onto "Tracks and status" of rows (([3.78.0] Z-DND) they are added; with Shift the row gets
    the group's tracks only; the places say so while dragging; a release-level row moves to the recording level); folded,
    the track pool stays in the bar with the date pool; a date dropped onto an empty cell of the works matrix says
    why it was not set, onto MB's dateless relationship it is planned as an edit; the release page checks work
    credits (composer, publisher) on the works themselves when the release lookup lacks them. ([3.57.0] B and C with rule S083 off:
    WORK1 is a work MusicBrainz has, otherwise not supplemented.)"""
    import re
    import zooid
    from common_rows import drag, tracks_of_rows

    PW = sync_playwright().start()
    results = []


    def open_mb(companion=False, rules_off=None):
        b = PW.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        dg = None
        if companion:
            dg, _ = H.open_discogs(ctx)
        pg, errs = H.open_mb_edit(ctx, companion=companion)
        if rules_off:
            pg.evaluate(f"localStorage.setItem('dci-rules-off', JSON.stringify({json.dumps(rules_off)}))")
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 500)
        return b, pg, dg, errs


    def rid(pg, name):
        return pg.locator('.dci-group').filter(has=pg.locator('.dci-gname', has_text=name)).first.locator('tr.dci-row').first.get_attribute('data-row')


    def tracks(pg, name):
        return tracks_of_rows(pg, name)[0]


    def group_id(pg, text, where='.dci-pools-body'):
        return pg.evaluate(f"[...document.querySelectorAll('{where} .dci-pchip-tg')].find(c => __chipText(c).includes({text!r})).dataset.id")


    # --- B) default release: a release-level row moves to "Recording"; works matrix cells that cannot take a date
    # ([3.57.0] rule S083 off: dates for the relationships of WORK1, a work MusicBrainz has, are what B2 tests)
    b, pg, _, errs = open_mb(rules_off=['S083'])
    pg.click('[data-act=tg-new]'); pg.fill('[data-f=tg-name]', 'Side A')
    pg.check('[data-f=tg-track][data-i="0"]'); pg.check('[data-f=tg-track][data-i="1"]'); pg.click('[data-act=tg-save]'); H.settle(pg, 200)
    rel_row = pg.locator('tr.dci-row.dci-lv-release').first
    rel_id = rel_row.get_attribute('data-row')
    role = re.sub(r'\s+', ' ', rel_row.locator('.dci-c-role').inner_text())[:40]
    gid = group_id(pg, 'Side A')
    drag(pg, f'.dci-pools-body .dci-pchip-tg[data-id="{gid}"] .dci-chip-main', f'tr[data-row="{rel_id}"] .dci-c-tracks')
    moved = pg.locator(f'tr[data-row="{rel_id}"]').get_attribute('class')
    msg = [m[:110] for m in pg.locator('.dci-msg').all_inner_texts() if 'Release' in m and 'Recording' in m]
    tsel = pg.evaluate(f"[...document.querySelectorAll('tr[data-tracksrow=\"{rel_id}\"] input[data-f=track]:checked')].map(c => Number(c.dataset.i) + 1)")
    print('B1) Release-Zeile', role, '→', moved, '| Tracks:', tsel, '| Meldung:', msg)
    ok_b1 = 'dci-lv-recording' in moved and tsel == [1, 2] and len(msg) == 1
    # works matrix: an empty cell, and a cell with only a relationship already in MusicBrainz
    date = pg.evaluate("document.querySelector('.dci-pools-body .dci-pchip-date').dataset.id")
    empty = '.dci-mx-cell[data-col="k:a17"][data-mrow^="w:0"]'
    drag(pg, f'.dci-pools-body .dci-pchip-date[data-id="{date}"] .dci-chip-main', empty)
    m1 = [m for m in pg.locator('.dci-msg').all_inner_texts() if 'no role switched on' in m]
    ww = '.dci-mx-cell[data-col="k:a15"][data-mrow^="w:0"]'
    pg.click(f'{ww} [data-act=mx-cell]'); H.settle(pg, 200)
    cell_now = re.sub(r'\s+', ' ', pg.locator(ww).inner_text())
    drag(pg, f'.dci-pools-body .dci-pchip-date[data-id="{date}"] .dci-chip-main', ww)
    m2 = [re.sub(r'\s+', ' ', x) for x in pg.locator(f'{ww} .dci-mx-fill').all_inner_texts()]   # MB's composer has no date: it is added (edit)
    # a cell with a role of its own still takes the date
    drag(pg, f'.dci-pools-body .dci-pchip-date[data-id="{date}"] .dci-chip-main', '.dci-mx-cell[data-col="k:a15"][data-mrow="n:1"]')
    own = pg.locator('.dci-mx-cell[data-col="k:a15"][data-mrow="n:1"] sup').count()
    print('B2) leere Zelle:', m1[:1], '| nur MB (Zelle jetzt:', cell_now, '): geplant', m2[:1], '| Zelle mit eigener Rolle ⌚:', own)
    ok_b2 = len(m1) == 1 and len(m2) == 1 and 'composer' in m2[0] and own == 1
    results += [ok_b1, ok_b2]
    print('Fehler B:', errs)
    b.close()

    # --- C) release page: work credits found on the work itself ----------------------------------------------
    H.MB_EXTRA.clear()
    H.WORK_RELS_DIRECT_ONLY = True
    # ([3.57.0] rule S083 off: the credits staged on WORK1, a work MusicBrainz has, are what the release page checks here)
    b, pg, dg, errs = open_mb(companion=True, rules_off=['S083'])
    H.wait_for(pg, "document.querySelector('[data-el=sync]').textContent.includes('connected')", 20)
    H.stage_click(pg, least=3000)
    H.submit_staged(pg)
    pg.goto(f'https://musicbrainz.org/release/{H.REL}')
    H.with_companion(pg)
    # ([Z-FLK] 3.80.0) the marks once they stay (until 3.79.0 six seconds)
    H.wait_ok(dg, "document.querySelectorAll('.dci-dg-mark').length > 0", 15)
    H.wait_still(dg, "document.querySelectorAll('.dci-dg-mark').length + ' ' + [...document.querySelectorAll('.dci-dg-mark')].map(m => m.textContent).join()", 15, 600)
    marks = dg.evaluate("[...document.querySelectorAll('.dci-dg-mark')].map(m => m.textContent + ' ' + m.closest('li, tr').querySelector('a').textContent)")
    print('C) Release-Seite (Werk-Beziehungen nur am Werk):', marks, '| Werk-Abfragen:', len(H.WORK_LOOKUPS))
    ok_c = '✓ Pub Co' in marks and '✓ Writer W' in marks and H.WORK1 in H.WORK_LOOKUPS and not any(m.startswith('✗') for m in marks)
    results.append(ok_c)
    print('Fehler C:', errs)
    H.WORK_RELS_DIRECT_ONLY = False
    b.close()
    # --- A) Zooid: two track groups from the notes ------------------------------------------------------------
    zooid.setup(zooid.NOTES_TWO_DAYS)
    b, pg, _, errs = open_mb()
    names = [re.sub(r'\s+', ' ', x) for x in pg.evaluate("[...document.querySelectorAll('.dci-pools-body .dci-pchip-tg .dci-chip-main')].map(b => __chipText(b))")]
    print('A1) Track-Pool:', names, '| Hinweis:', pg.locator('.dci-tracks-bar .dci-drag-hint').get_attribute('title')[:90])
    g2 = group_id(pg, '6')   # tracks 6–10
    g1 = pg.evaluate(f"[...document.querySelectorAll('.dci-pools-body .dci-pchip-tg')].map(c => c.dataset.id).find(id => id !== {g2!r})")
    print('    Henry Threadgill vorher:', tracks(pg, 'Henry Threadgill'))
    drag(pg, f'.dci-pools-body .dci-pchip-tg[data-id="{g2}"] .dci-chip-main', f'tr[data-row="{rid(pg, "Henry Threadgill")}"] .dci-c-tracks', shift=True)
    after = tracks(pg, 'Henry Threadgill')
    count = pg.locator(f'[data-tcount="{rid(pg, "Henry Threadgill")}"]').inner_text()
    print('    nach Ablegen von Tracks 6–10:', after, '|', count)
    ok_a1 = after == [6, 7, 8, 9, 10] and '5' in count
    # without Shift: added to the row's own tracks (dispatched as events: the hints with and without the Shift key)
    # The places on rows say what a drop does: add, with Shift replace (shown while a track group is dragged)
    hints = pg.evaluate(f"""(() => {{
  const src = document.querySelector('.dci-pools-body .dci-pchip-tg[data-id="{g1}"]');
  const dst = document.querySelector('tr[data-row="{rid(pg, "Henry Threadgill")}"] .dci-c-tracks');
  const other = document.querySelector('tr[data-row="{rid(pg, "Liberty Ellman")}"] .dci-c-tracks');
  const after = (el) => getComputedStyle(el, '::after').content;
  const dt = new DataTransfer();
  src.dispatchEvent(new DragEvent('dragstart', {{ bubbles: true, dataTransfer: dt }}));
  dst.dispatchEvent(new DragEvent('dragover', {{ bubbles: true, cancelable: true, dataTransfer: dt }}));
  const out = [after(other), after(dst)];
  dst.dispatchEvent(new DragEvent('dragover', {{ bubbles: true, cancelable: true, dataTransfer: dt, shiftKey: true }}));
  out.push(after(dst));
  dst.dispatchEvent(new DragEvent('drop', {{ bubbles: true, cancelable: true, dataTransfer: dt }}));
  src.dispatchEvent(new DragEvent('dragend', {{ bubbles: true, dataTransfer: dt }}));
  out.push(after(dst));
  return out;
}})()""")
    H.settle(pg, 200)
    added = tracks(pg, 'Henry Threadgill')
    print('A2) Hinweise beim Ziehen (andere Zeile | darüber | mit Umschalt | danach):', hints)
    print('    ohne Umschalt Tracks 1–5 dazu:', added)
    ok_a2 = added == list(range(1, 11)) and 'Shift: replace' in hints[0] and 'adds to the tracks' in hints[1] and 'replaces the tracks' in hints[2] \
        and hints[3] in ('none', 'normal', '')
    # the open track list of a row is a target too
    r = rid(pg, 'Liberty Ellman')
    pg.click(f'tr[data-row="{r}"] [data-act=tracks-toggle]'); H.settle(pg, 150)
    drag(pg, f'.dci-pools-body .dci-pchip-tg[data-id="{g1}"] .dci-chip-main', f'tr[data-tracksrow="{r}"] .dci-chips', shift=True)
    print('    auf die offene Trackliste von Liberty Ellman:', tracks(pg, 'Liberty Ellman'))
    ok_a2 = ok_a2 and tracks(pg, 'Liberty Ellman') == [1, 2, 3, 4, 5]
    # folded: the track pool stays in the bar and can be dragged from there
    pg.click('.dci-pools-fold'); H.settle(pg, 200)
    kept_tg = pg.locator('.dci-pools-kept .dci-pchip-tg').count()
    kept_dates = pg.locator('.dci-pools-kept .dci-pchip-date').count()
    print('A3) eingeklappt oben – Track-Gruppen:', kept_tg, '| Daten:', kept_dates, '| Option:', pg.evaluate("document.querySelector('[data-el=dates]').textContent.includes('keep') ? 'x' : ''"))
    drag(pg, f'.dci-pools-kept .dci-pchip-tg[data-id="{g2}"] .dci-chip-main', f'tr[data-row="{rid(pg, "Liberty Ellman")}"] .dci-c-tracks', shift=True)
    print('    aus der Leiste auf Liberty Ellman:', tracks(pg, 'Liberty Ellman'))
    ok_a3 = kept_tg == 2 and kept_dates >= 1 and tracks(pg, 'Liberty Ellman') == [6, 7, 8, 9, 10]
    log = pg.evaluate("[...document.querySelectorAll('#dci-log li')].slice(-4).map(l => l.textContent.slice(9))")
    print('    Protokoll:', log)
    ok_a3 = ok_a3 and any('Track group' in x and 'put on a row: 5 tracks' in x for x in log)
    results += [ok_a1, ok_a2, ok_a3]
    print('Fehler A:', errs)
    b.close()

    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    PW.stop()


def case_titledates():
    """Credits Importer 3.31.7: dates in the titles of the tracks (collected item 110).
    Titles "March 23, 2004 (Set 1)", "March 23, 2004 (Set 2)", "March 24, 2004 (Set 1)", "March 24, 2004 (Set 2)".
    A) D023 is off by default: no date from the titles.
    B) Switched on in "Mapping rules": the date pool gets March 23 and 24, 2004, the track pool "March 23, 2004 · 1, 2" and
       "March 24, 2004 · 3, 4" ([Z-TRR] 3.93.0: two tracks one by one), the date matrix both as suggestions under Performance, a message says so; stored as "+D023".
    C) Switched off again: the suggestions go (pool entries, track groups, cells).
    D) On again and "Apply": Bass Man's row (all tracks) is split – tracks 1–2 on 2004-03-23, 3–4 on 2004-03-24."""
    from common_rows import lib, cells
    H.TITLES[:] = ['March 23, 2004 (Set 1)', 'March 23, 2004 (Set 2)', 'March 24, 2004 (Set 1)', 'March 24, 2004 (Set 2)']
    orig = H.discogs_release

    def rel():
        d = orig()
        d['notes'] = ''
        return d

    H.discogs_release = rel
    POOL = """[[...document.querySelectorAll('.dci-pchip-date .dci-chip-main')].map(c => __chipText(c).trim()),
      [...new Set([...document.querySelectorAll('.dci-pchip-tg .dci-chip-main')].map(c => __chipText(c).replace(/\\s+/g, ' ').trim()))]]"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        settle(pg)
        if pg.locator('.dci-pools-toggle').get_attribute('aria-expanded') != 'true':
            pg.click('.dci-pools-toggle'); H.settle(pg, 200)
        a = [pg.evaluate(POOL), cells(pg).get('performance')]
        print('A) aus:', a)
        results.append(a[0] == [[], []] and a[1] == [])
        pg.click('[data-act=rules]'); H.settle(pg, 300)
        box = '#dci-rules [data-rf=tables] [data-rule-on=D023]'  # [3.32.0] also a quick switch at the top
        on0 = pg.locator(box).is_checked()
        pg.locator(box).scroll_into_view_if_needed()
        pg.check(box); H.settle(pg, 800)
        b1 = [pg.evaluate(POOL), cells(pg).get('performance')]
        msg = pg.evaluate("[...document.querySelectorAll('#dci-msgs li, .dci-msg')].map(x => x.textContent).join(' | ')")
        stored = pg.evaluate("localStorage.getItem('dci-rules-off')")
        print('B) an (vorher an:', on0, '):', b1, '\n   Meldung:', msg[:200], '| gespeichert:', stored)
        results.append(not on0 and [x.split(' 0 rows')[0] for x in b1[0][0]] == ['March 23, 2004 · 2004-03-23', 'March 24, 2004 · 2004-03-24']
                       and b1[0][1] == ['March 23, 2004 · 1, 2 2 tracks', 'March 24, 2004 · 3, 4 2 tracks']
                       and [c[0] for c in b1[1]] == ['March 23, 2004 · 2004-03-23', 'March 24, 2004 · 2004-03-24'] and all(c[2] for c in b1[1])
                       and [c[1] for c in b1[1]] == [['March 23, 2004 · 1, 2'], ['March 24, 2004 · 3, 4']]
                       and 'titles of the tracks' in msg and '+D023' in (stored or ''))
        pg.uncheck(box); H.settle(pg, 800)
        c1 = [pg.evaluate(POOL), cells(pg).get('performance')]
        print('C) wieder aus:', c1)
        results.append(c1[0] == [[], []] and c1[1] == [])
        pg.check(box); H.settle(pg, 800)
        pg.click('[data-act=dm-apply]'); H.settle(pg, 600)
        d1 = lib(pg, 'Bass Man')
        print('D) nach „Anwenden“ – Bass Man:', d1)
        results.append(sorted(d1) == [([1, 2], '2004-03-23'), ([3, 4], '2004-03-24')])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_poolsopen():
    """Credits Importer 3.32.1: "Dates & tracks" opens for suggestions that wait for "Apply" (collected item 109); the track group form
    with "Tracks:" right of "Name:" (item 90b).
    A) The notes' dates are placed as suggestions: "Dates & tracks" is open. Folded by hand, and the date pool folded too –
       remembered.
    B) Loaded again (a new import, the suggestions still wait): "Dates & tracks" and the date pool are open – for this import;
       what is remembered stays (closed, folded); the log says so. "Apply" and loaded again: folded and closed as remembered.
    C) The form of a new track group: "Tracks:" on the line of "Name:" (a wide window)."""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        settle(pg)
        st = lambda: [pg.locator('.dci-pools-toggle').get_attribute('aria-expanded'), pg.locator('.dci-pool-dates.dci-pool-folded').count(),
                      pg.evaluate("[localStorage.getItem('dci-pools-open'), localStorage.getItem('dci-pool-fold')]")]
        a0 = st()
        pg.click('[data-act=pool-fold][data-pool=dates]'); H.settle(pg, 200)
        pg.click('.dci-pools-toggle'); H.settle(pg, 200)
        a1 = st()
        print('A) offen:', a0, '| zu, gefaltet:', a1)
        results.append(a0[0] == 'true' and a1[0] == 'false' and a1[2] == ['false', '{"dates":true}'])
        pg.close()
        pg, errs2 = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        settle(pg)
        b1 = st()
        logs = [x[9:] for x in pg.locator('#dci-log li').all_inner_texts() if 'for this import' in x]
        print('B) neu geladen:', b1, '| Protokoll:', logs)
        ok_b = b1[0] == 'true' and b1[1] == 0 and b1[2] == ['false', '{"dates":true}'] and logs
        # C) the form of a new track group
        pg.click('[data-act=tg-new]'); H.settle(pg, 200)
        y = pg.evaluate("['tg-name', 'tg-text'].map(f => Math.round(document.querySelector('[data-f=' + f + ']').getBoundingClientRect().top))")
        print('C) Name / Tracks oben:', y)
        results.append(abs(y[0] - y[1]) < 4)
        pg.click('[data-act=tg-cancel]'); H.settle(pg, 200)
        pg.click('[data-act=dm-apply]'); H.settle(pg, 600)
        pg.close()
        pg, errs3 = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        settle(pg)
        b2 = st()
        print('   nach „Anwenden“ neu geladen:', b2)
        results.append(ok_b and b2[0] == 'false' and b2[2] == ['false', '{"dates":true}'])
        print('Fehler:', errs, errs2, errs3)
        results.append(not errs and not errs2 and not errs3)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_dmgoto():
    """Credits Importer 3.32.8: "To the date matrix" in the message of dates placed (collected item 109b).
    The Discogs notes "Recorded March 1–3, 2001 … Mixed May 2001." place two dates in the matrix: the message "2 dates from the notes were placed …"
    has the button "To the date matrix". "Dates & tracks" folded by hand, the button opens it again, the matrix is in view and
    lit up briefly; the folding by hand stays stored as it was."""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        settle(pg)
        msg = pg.evaluate("""(() => { const m = [...document.querySelectorAll('.dci-msg')].find(x => /placed in the date matrix/.test(x.textContent));
          const btn = m && m.querySelector('[data-act=dm-goto]'); return m ? [m.textContent.replace(/\\s+/g, ' ').trim(), btn ? btn.textContent.trim() : ''] : null; })()""")
        if pg.locator('.dci-pools-toggle').get_attribute('aria-expanded') == 'true':
            pg.click('.dci-pools-toggle'); H.settle(pg, 200)
        closed = pg.locator('.dci-pools-toggle').get_attribute('aria-expanded')
        pg.click('.dci-msg [data-act=dm-goto]'); H.settle(pg, 150)
        after = pg.evaluate("""(() => { const mx = document.querySelector('[data-el=dm]'); const r = mx ? mx.getBoundingClientRect() : null;
          return [document.querySelector('.dci-pools-toggle').getAttribute('aria-expanded'), !!mx && mx.classList.contains('dci-flash'),
            !!r && r.bottom > 0 && r.top < (document.querySelector('#dci-overlay') || document.documentElement).getBoundingClientRect().bottom]; })()""")
        stored = pg.evaluate("localStorage.getItem('dci-pools-open')")
        print('Meldung:', msg, '| zugeklappt:', closed, '| nach dem Knopf (offen, hervorgehoben, sichtbar):', after, '| gespeichert:', stored)
        results.append(bool(msg) and msg[1] == 'To the date matrix' and closed == 'false' and after == ['true', True, True] and stored == 'false')
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_workgroups():
    """Credits Importer 3.35.6 (collected item 145b): the works of the source as track groups.
    A) The test release as two index tracks of Discogs, "Work One" (A1, A2) and "Work Two" (B1, B2): both in the track pool as
       suggestions (2 tracks each), the box "2 works as track groups" ticked.
    B) A date "Session A" into the column Performance, "Work One" onto it: the date of the matrix on Work One.
    C) The box unticked: both works out of the pool, the date (only on Work One) out of the matrix; the log says so.
    D) Ticked again: both back, the date with Work One back in the matrix.
    E) ⚙ Settings → Dates & tracks "Offer the works of the source as track groups" off: out again, no box; on: back.
    F) Unticked, the page loaded again (a new import): ticked again, the works and the date with Work One there (leaving them
       out held until the next import).
    G) The setting off, the page loaded again: no works in the pool, no box; stored "false"."""
    from common_rows import cells
    orig = H.discogs_release

    def rel():
        d = orig()
        tl = d['tracklist']
        for t, pos in zip(tl, ['A1', 'A2', 'B1', 'B2']):
            t['position'] = pos
        d['tracklist'] = [{'position': '', 'title': 'Work One', 'type_': 'index', 'sub_tracks': tl[:2]},
                          {'position': '', 'title': 'Work Two', 'type_': 'index', 'sub_tracks': tl[2:]}]
        return d
    H.discogs_release = rel
    TGS = """[...document.querySelectorAll('.dci-pools .dci-pchip-tg, [data-el=dates] .dci-pchip-tg')].filter((c, i, a) => a.indexOf(c) === i)
      .map(c => [c.querySelector('.dci-chip-main') && __chipText(c.querySelector('.dci-chip-main')).replace(/\\s+/g, ' ').trim(), c.classList.contains('dci-pchip-sugg')])"""
    BOX = "(() => { const b = document.querySelector('[data-f=work-groups-pool]'); return b ? [b.checked, b.closest('label').textContent.replace(/\\s+/g, ' ').trim()] : null; })()"
    works = lambda tg: [x for x in tg if x[0].startswith('Work ')]
    perf = lambda pg: [c for c in cells(pg).get('performance', []) if c[0].startswith('Session A')]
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
            settle(pg)
            if pg.locator('.dci-pools-toggle').get_attribute('aria-expanded') != 'true':
                pg.click('.dci-pools-toggle')
                H.settle(pg, 200)
            a_tg = pg.evaluate(TGS)
            a_box = pg.evaluate(BOX)
            print('A) Track-Pool:', a_tg, '| Kasten:', a_box)
            results.append(works(a_tg) == [['Work One 2 tracks', True], ['Work Two 2 tracks', True]] and a_box == [True, '2 works as track groups'])
            pg.click('[data-act=pool-new]')
            pg.fill('[data-f=pf-name]', 'Session A')
            pg.fill('[data-f=pf-by]', '2025')
            pg.fill('[data-f=pf-bm]', '06')
            pg.click('[data-act=pool-save]')
            H.settle(pg, 300)
            d_id = pg.evaluate("[...document.querySelectorAll('.dci-pchip-date')].find(c => /Session A/.test(__chipText(c))).dataset.id")
            w_id = pg.evaluate("[...document.querySelectorAll('.dci-pchip-tg')].find(c => /Work One/.test(__chipText(c))).dataset.id")
            pg.drag_and_drop(f'.dci-pchip-date[data-id="{d_id}"]', '[data-dmdrop=performance]')
            H.settle(pg, 300)
            cell = pg.evaluate("[...document.querySelectorAll('.dci-dm-col[data-dmcol=performance] .dci-dm-cell')].find(c => /Session A/.test(c.textContent)).dataset.id")
            pg.drag_and_drop(f'.dci-pchip-tg[data-id="{w_id}"]', f'.dci-dm-cell[data-id="{cell}"]')
            H.settle(pg, 300)
            b1 = perf(pg)
            print('B) Matrix:', b1)
            results.append(len(b1) == 1 and b1[0][1] == ['Work One'])
            pg.click('[data-f=work-groups-pool]')
            H.settle(pg, 400)
            c_tg = pg.evaluate(TGS)
            c1 = perf(pg)
            logl = pg.evaluate("[...document.querySelectorAll('#dci-log li')].map(li => li.textContent).filter(t => /works of the source/.test(t))")
            print('C) aus:', works(c_tg), c1, '| Log:', logl[-1:] if logl else None)
            results.append(works(c_tg) == [] and c1 == [] and bool(logl) and '2 works of the source left out of the track pool' in logl[-1])
            pg.click('[data-f=work-groups-pool]')
            H.settle(pg, 400)
            d_tg = pg.evaluate(TGS)
            d1 = perf(pg)
            print('D) an:', works(d_tg), d1)
            results.append(len(works(d_tg)) == 2 and len(d1) == 1 and d1[0][1] == ['Work One'])
            H.open_settings(pg, 'dates')
            pg.click('[data-set=work-groups]')
            H.settle(pg, 400)
            e_tg = pg.evaluate(TGS)
            e_box = pg.evaluate(BOX)
            pg.click('[data-set=work-groups]')
            H.settle(pg, 400)
            e2_tg = pg.evaluate(TGS)
            e2 = perf(pg)
            print('E) Einstellung aus:', works(e_tg), e_box, '| an:', works(e2_tg), e2)
            results.append(works(e_tg) == [] and e_box is None and len(works(e2_tg)) == 2 and len(e2) == 1 and e2[0][1] == ['Work One'])
            pg.click('[data-f=work-groups-pool]')
            H.settle(pg, 400)
            pg.reload()
            pg.add_script_tag(content=H.MAIN)
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            settle(pg)
            if pg.locator('.dci-pools-toggle').get_attribute('aria-expanded') != 'true':
                pg.click('.dci-pools-toggle')
                H.settle(pg, 200)
            f_tg = pg.evaluate(TGS)
            f_box = pg.evaluate(BOX)
            f1 = perf(pg)
            print('F) neu geladen:', works(f_tg), f_box, f1)
            results.append(len(works(f_tg)) == 2 and f_box == [True, '2 works as track groups'] and len(f1) == 1 and f1[0][1] == ['Work One'])
            H.open_settings(pg, 'dates')
            pg.click('[data-set=work-groups]')
            H.settle(pg, 400)
            pg.reload()
            pg.add_script_tag(content=H.MAIN)
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            settle(pg)
            if pg.locator('.dci-pools-toggle').get_attribute('aria-expanded') != 'true':
                pg.click('.dci-pools-toggle')
                H.settle(pg, 200)
            # ([3.173.0] F-TESTWAITS) the pool is drawn anew after the import – on a busy computer later: until it has no work groups
            for _ in range(30):
                if not works(pg.evaluate(TGS)):
                    break
                H.settle(pg, 500)
            g_tg = pg.evaluate(TGS)
            g_box = pg.evaluate(BOX)
            stored = pg.evaluate("localStorage.getItem('dci-work-groups')")
            print('G) Einstellung aus, neu geladen:', works(g_tg), g_box, stored)
            results.append(works(g_tg) == [] and g_box is None and stored == 'false')
            print('Fehler:', errs)
            results.append(not errs)
            b.close()
    finally:
        H.discogs_release = orig
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_foldapply():
    """Credits Importer 3.40.9 (collected item Z-PF; Q-bl, Q-bn): "Fold bar after Apply" next to "apply automatically".
    A) The box below the matrix and in ⚙ Settings → Dates and tracks, on by default.
    B) The notes' dates wait as suggestions ("Dates & tracks" open): "Apply" – the bar folds (remembered), the focus on "▼ show",
       the log says so.
    C) The box off (remembered): open again, "Apply" – the bar stays open.
    D) On, with "apply automatically": a change in the matrix is applied at once – the bar stays open while the pointer is in it;
       the pointer leaves it: folded. Open again, a change by keyboard (Space on a box), then a field outside the bar focused: folded.
    E) ↺ of the topic Dates and tracks: on again.
    F) (3.40.11, review) With "apply automatically": the bar left without a change – open; a change, then "apply automatically" off and
       another change (not applied yet), the bar left – open (the change waits for "Apply"); a change made from ⚙ Settings (track
       groups of the works off and on) – open; the box stored only when off.
    G) (3.40.13, collected item Z-PF2; Q-br) The fold after "Apply" is for this import only (B: nothing stored): folded by "Apply",
       the page loaded again – the bar open; "▲ fold" by hand is remembered – loaded again: folded."""
    H.DM_FOLD = True
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        settle(pg)
        OPEN = "document.querySelector('.dci-pools-toggle').getAttribute('aria-expanded')"
        BOX = "(b => b ? [b.checked, b.closest('label').textContent.trim()] : null)(document.querySelector('[data-el=dm] [data-f=dm-fold]'))"
        a0 = [pg.evaluate(OPEN), pg.evaluate(BOX), pg.evaluate("localStorage.getItem('dci-dm-fold')")]
        H.open_settings(pg, 'dates')
        a1 = pg.evaluate("(b => b ? b.checked : null)(document.querySelector('[data-el=settings] [data-f=dm-fold]'))")
        pg.locator('.dci-head [data-act=settings-open]').evaluate('b => b.click()')
        H.settle(pg, 200)
        print('A) Leiste:', a0, '| in ⚙:', a1)
        results.append(a0[0] == 'true' and a0[1] == [True, 'Fold bar after Apply'] and a0[2] is None and a1 is True)
        # B) Apply
        pg.click('[data-act=dm-apply]')
        H.settle(pg, 600)
        b0 = [pg.evaluate(OPEN), pg.evaluate("localStorage.getItem('dci-pools-open')"), pg.evaluate("document.activeElement && document.activeElement.className"),
              [x[9:] for x in pg.locator('#dci-log li').all_inner_texts() if 'folded after' in x]]
        print('B) nach „Apply“:', b0)
        # ((3.232.0, S565) folded in the tray "▼ show" is the title's button: the focus there)
        results.append(b0[0] == 'false' and b0[1] is None and ('dci-pools-fold' in (b0[2] or '') or 'dci-pools-toggle' in (b0[2] or '')) and b0[3] == ['“Dates & tracks” folded after “Apply”'])
        # C) off
        pg.click('.dci-pools-toggle')
        H.settle(pg, 300)
        pg.uncheck('[data-el=dm] [data-f=dm-fold]')
        pg.click('[data-act=dm-apply]')
        H.settle(pg, 600)
        c0 = [pg.evaluate(OPEN), pg.evaluate("localStorage.getItem('dci-dm-fold')")]
        print('C) aus:', c0)
        results.append(c0 == ['true', 'false'])
        # D) apply automatically
        pg.check('[data-el=dm] [data-f=dm-fold]')
        pg.check('[data-el=dm] [data-f=dm-auto]')
        H.settle(pg, 300)
        rel = pg.locator('[data-el=dm] [data-f=dm-rel]').first
        rel.click()
        H.settle(pg, 600)
        d0 = pg.evaluate(OPEN)
        box = pg.evaluate("(r => [r.left, r.bottom])(document.querySelector('[data-el=dates]').getBoundingClientRect())")
        pg.mouse.move(box[0] + 200, box[1] + 120)
        H.settle(pg, 500)
        d1 = pg.evaluate(OPEN)
        pg.click('.dci-pools-toggle')
        H.settle(pg, 300)
        pg.locator('[data-el=dm] [data-f=dm-rel]').first.focus()
        pg.keyboard.press('Space')
        H.settle(pg, 500)
        d2 = pg.evaluate(OPEN)
        pg.evaluate("document.querySelector('[data-el=body] section.dci-group button').focus()")
        H.settle(pg, 400)
        d3 = pg.evaluate(OPEN)
        print('D) automatisch – Zeiger in der Leiste:', d0, '| verlassen:', d1, '| Tastatur:', d2, '| Fokus draußen:', d3)
        results.append(d0 == 'true' and d1 == 'false' and d2 == 'true' and d3 == 'false')
        # E) reset of the topic
        H.open_settings(pg, 'dates')
        pg.locator('[data-el=settings] [data-f=dm-fold]').uncheck()
        H.settle(pg, 200)
        e0 = pg.evaluate("localStorage.getItem('dci-dm-fold')")
        pg.click('[data-el=settings] [data-act=settings-reset][data-topic=dates]')
        H.settle(pg, 400)
        e1 = [pg.evaluate("localStorage.getItem('dci-dm-fold')"), pg.evaluate("(b => b ? b.checked : null)(document.querySelector('[data-el=settings] [data-f=dm-fold]'))")]
        print('E) in ⚙ aus:', e0, '| ↺:', e1)
        results.append(e0 == 'false' and e1 == [None, True])
        # F) (3.40.11, review)
        pg.locator('.dci-head [data-act=settings-open]').evaluate('b => b.click()')
        H.settle(pg, 200)
        if pg.evaluate(OPEN) != 'true':
            pg.click('.dci-pools-toggle')
            H.settle(pg, 300)
        if not pg.locator('[data-el=dm] [data-f=dm-auto]').is_checked():
            pg.check('[data-el=dm] [data-f=dm-auto]')
        box = pg.evaluate("(r => [r.left, r.top, r.bottom])(document.querySelector('[data-el=dates]').getBoundingClientRect())")
        pg.mouse.move(box[0] + 200, box[1] + 20)
        H.settle(pg, 200)
        pg.mouse.move(box[0] + 200, box[2] + 120)
        H.settle(pg, 400)
        f0 = pg.evaluate(OPEN)
        pg.locator('[data-el=dm] [data-f=dm-rel]').first.click()
        H.settle(pg, 500)
        pg.uncheck('[data-el=dm] [data-f=dm-auto]')
        pg.locator('[data-el=dm] [data-f=dm-rel]').first.click()
        H.settle(pg, 500)
        pg.mouse.move(box[0] + 200, box[2] + 120)
        H.settle(pg, 400)
        f1 = [pg.evaluate(OPEN), pg.evaluate("!!document.querySelector('[data-el=dates] .dci-dm-pending')")]
        pg.click('[data-act=dm-apply]')
        H.settle(pg, 500)
        if pg.evaluate(OPEN) != 'true':
            pg.click('.dci-pools-toggle')
            H.settle(pg, 300)
        pg.check('[data-el=dm] [data-f=dm-auto]')
        H.settle(pg, 300)
        H.open_settings(pg, 'dates')
        wg = pg.locator('[data-el=settings] [data-set=work-groups]')
        wg.click()
        H.settle(pg, 400)
        wg.click()
        H.settle(pg, 400)
        pg.locator('[data-el=settings] [data-f=pools-keep]').focus()
        H.settle(pg, 300)
        f2 = pg.evaluate(OPEN)
        pg.locator('[data-el=settings] [data-f=dm-fold]').uncheck()
        pg.locator('[data-el=settings] [data-f=dm-fold]').check()
        H.settle(pg, 200)
        f3 = pg.evaluate("localStorage.getItem('dci-dm-fold')")
        print('F) ohne Änderung verlassen:', f0, '| automatisch aus, Änderung wartet:', f1, '| Änderung aus ⚙:', f2, '| wieder an, gespeichert:', f3)
        results.append(f0 == 'true' and f1 == ['true', True] and f2 == 'true' and f3 is None)
        # G) (3.40.13) for this import only
        pg.locator('.dci-head [data-act=settings-open]').evaluate('b => b.click()')
        H.settle(pg, 200)
        if pg.evaluate(OPEN) != 'true':
            pg.click('.dci-pools-toggle')
            H.settle(pg, 300)
        if pg.locator('[data-el=dm] [data-f=dm-auto]').is_checked():
            pg.uncheck('[data-el=dm] [data-f=dm-auto]')
        pg.locator('[data-el=dm] [data-f=dm-rel]').first.click()
        H.settle(pg, 300)
        pg.click('[data-act=dm-apply]')
        H.settle(pg, 600)
        g0 = [pg.evaluate(OPEN), pg.evaluate("localStorage.getItem('dci-pools-open')")]
        pg.reload(); pg.add_script_tag(content=H.MAIN); pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        settle(pg)
        g1 = pg.evaluate(OPEN)
        pg.click('.dci-pools-toggle')
        H.settle(pg, 300)
        g2 = [pg.evaluate(OPEN), pg.evaluate("localStorage.getItem('dci-pools-open')")]
        pg.reload(); pg.add_script_tag(content=H.MAIN); pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        settle(pg)
        g3 = pg.evaluate(OPEN)
        print('G) „Apply“:', g0, '| neu geladen:', g1, '| ▲ von Hand:', g2, '| neu geladen:', g3)
        results.append(g0[0] == 'false' and g0[1] != 'false' and g1 == 'true' and g2 == ['false', 'false'] and g3 == 'false')
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_dateorder3121():
    """Credits Importer 3.121.0 (collected item Z-DATEORDER, S190): the notes "Recorded September 3, 1964." and the mix or mastering
    with a date of its own, "Apply" in the date matrix.
    A) "Mixed August 1, 1964." – Mix Man's mix before the recording: an orange question at his row names both dates ("1964-08-01:
       before the recording … (1964-09-03)"), the row says why it is not staged, the footer counts it as a question that must be
       answered; "keep 1964-08-01": the question goes, the date stays (until 3.120.0 no question).
    B) "Mixed October 10, 1964. Mastered September 20, 1964.": the mastering before the mix – asked at Master Man ("before the mix");
       "remove the date": the question goes, his row has no date; the mix (after the recording) is not asked."""
    import re
    orig = H.discogs_release
    notes = {'t': ''}

    def rel():
        d = orig()
        d['notes'] = notes['t']
        ex = lambda name, role, i: {'name': name, 'anv': '', 'role': role, 'tracks': '', 'id': i, 'join': ''}
        d['extraartists'] = d['extraartists'] + [ex('Mix Man', 'Mixed By', 3410), ex('Master Man', 'Mastered By', 3411)]
        return d

    H.discogs_release = rel
    ASK = """((name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      if (!g) return null; const q = [...g.querySelectorAll('.dci-dateorder-ask')].find(x => x.getClientRects().length);
      return { ask: q ? q.textContent.replace(/\\s+/g, ' ').trim() : '', status: g.textContent.includes('keep it or remove it') }; })"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        for run in ('A', 'B'):
            notes['t'] = 'Recorded September 3, 1964.\nMixed August 1, 1964.' if run == 'A' else 'Recorded September 3, 1964.\nMixed October 10, 1964.\nMastered September 20, 1964.'
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 800)
            pg.locator('[data-act=dm-apply]').first.evaluate('b => b.click()')
            H.settle(pg, 800)
            who, other = ('Mix Man', 'Master Man') if run == 'A' else ('Master Man', 'Mix Man')
            q = pg.evaluate(f"({ASK})('{who}')")
            q2 = pg.evaluate(f"({ASK})('{other}')")
            mustN = lambda: int((re.search(r'\d+', pg.evaluate("(document.querySelector('.dci-yell-c-must .dci-yell-n') || {}).textContent || '0'")) or ['0'])[0])
            must = mustN()
            print(f'{run}) Frage:', q, '| andere:', q2, '| muss:', must)
            if run == 'A':
                results.append(bool(q) and '1964-08-01 is before the recording' in q['ask'] and '1964-09-03' in q['ask'] and q['status'] and not (q2 or {}).get('ask'))
                pg.locator('section.dci-group .dci-dateorder-ask [data-act=dateorder-keep]').first.click()
            else:
                results.append(bool(q) and '1964-09-20 is before the mix' in q['ask'] and '1964-10-10' in q['ask'] and not (q2 or {}).get('ask'))
                pg.locator('section.dci-group .dci-dateorder-ask [data-act=dateorder-drop]').first.click()
            H.settle(pg, 600)
            q3 = pg.evaluate(f"({ASK})('{who}')")
            dated = pg.evaluate(f"""(() => {{ const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === '{who}');
              return g ? g.innerText.replace(/\\s+/g, ' ') : ''; }})()""")
            logs = pg.evaluate("[...document.querySelectorAll('#dci-log li')].map(li => li.textContent).filter(t => /kept, though|removed \\(before/.test(t))")
            print('   danach:', q3, '| muss:', mustN(), '| Eintrag:', re.findall(r'.{20}1964.{10}', dated), '| Log:', logs)
            results.append(bool(q3) and not q3['ask'] and not q3['status'] and (('1964-08-01' in dated) if run == 'A' else ('1964-09-20' not in dated)) and len(logs) == 1 and mustN() == must - 1)
            print('Fehler:', errs)
            results.append(not errs)
            pg.close()
            ctx.close()
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_pools3239():
    """Credits Importer 3.239.0 (collected items Z-POOLCOMPACT, Z-MASTERONE, Z-DATEFORMPOP, Z-INFOTIP).
    A) The chips of the date pool short (S592, S593): the symbol of the date group ("🎙️1"), a period "2025-06-23/24", the number as a
       badge (its tooltip: on which levels; the whole name for screen readers); "Words" (⚙ Appearance): the word again.
    B) Two media: "+ new track group → all media" makes "Medium 1 · CD", "Medium 2 · CD" – the chips "💿 1", "💿 2" (one format: none
       shown) with the number of tracks as a badge.
    C) Mastering and Remastering one column, halved (S595): Mastering above, "↻ Remastering" below; a date dropped below is the
       remastering's.
    D) The form of a date in a small window (S596) at "＋ New": "Dates & tracks" folded stays folded; Esc cancels and the focus is on
       "＋ New" again; ✕ too; a date saved there is in the pool.
    E) The help of the matrix (S597): ⓘ shows its own tooltip on the keyboard's focus, in paragraphs; Esc closes it; the date form's
       help behind ⓘ in the window (no paragraph below the form).
    F) The counts of "Dates & tracks" short ("2 · 2 · 1", the words in the tooltip, S594) – folded, at the end of the track pool's line."""
    import re
    import zooid
    zooid.setup()
    media0 = H.MEDIA
    H.MEDIA = [4, 6]
    results = []
    CHIPS = """[...document.querySelectorAll('.dci-pools-body .dci-pchip-date .dci-chip-main, .dci-pools-kept .dci-pchip-date .dci-chip-main')].map(b => ({
      text: b.textContent.replace(/\\s+/g, ' ').trim(), aria: b.getAttribute('aria-label'), n: (b.querySelector('.dci-chip-n') || {}).textContent,
      tip: (b.querySelector('.dci-chip-n') || { title: '' }).title, pale: !!b.querySelector('.dci-chip-n0'), emo: [...b.querySelectorAll('.dci-pemo')].map(e => e.getAttribute('aria-label')) }))"""
    TGS = """[...document.querySelectorAll('.dci-pools-body .dci-pchip-tg .dci-chip-main, .dci-pools-kept .dci-pchip-tg .dci-chip-main')].map(b => b.textContent.replace(/\\s+/g, ' ').trim())"""
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            settle(pg)
            if pg.get_attribute('.dci-pools-toggle', 'aria-expanded') != 'true':
                pg.click('.dci-pools-toggle'); H.settle(pg, 300)
            pg.locator('[data-act=dm-apply]').first.evaluate('b => b.click()'); H.settle(pg, 600)
            if pg.get_attribute('.dci-pools-toggle', 'aria-expanded') != 'true':
                pg.click('.dci-pools-toggle'); H.settle(pg, 300)
            # A)
            a0 = pg.evaluate(CHIPS)
            print('A) Chips:', a0)
            results.append(len(a0) >= 2 and all(c['emo'] == ['Performance'] for c in a0) and any('2025-06-25' in c['text'] for c in a0)
                           and any(re.search(r'2025-06-23/24\b', c['text']) for c in a0) and not any('(month)' in c['text'] or 'Performance' in c['text'] for c in a0)
                           and all(c['n'] is not None and c['aria'].startswith('Performance') and re.search(r'– \d+ rows?$', c['aria']) for c in a0)
                           and all((c['n'] == '0') == c['pale'] for c in a0) and any(c['n'] != '0' for c in a0)
                           and all(('on recordings' in c['tip'] or 'on the release' in c['tip']) if c['n'] != '0' else c['tip'].startswith('No relationship') for c in a0))
            H.open_settings(pg, 'appearance')
            pg.click('[data-act=emoji-mode][data-mode=text]'); H.settle(pg, 400)
            a1 = pg.evaluate(CHIPS)
            pg.click('[data-act=emoji-mode][data-mode=emoji]'); H.settle(pg, 400)
            print('   Wörter:', [c['text'] for c in a1])
            results.append(bool(a1) and all(c['text'].startswith('Performance') and not c['emo'] for c in a1))
            pg.locator('.dci-head [data-act=settings-open]').evaluate('b => b.click()'); H.settle(pg, 300)
            # B)
            pg.select_option('[data-f=tg-new-pick]', 'all'); H.settle(pg, 300)
            bb = pg.evaluate(TGS)
            print('B) Track-Chips:', bb)
            results.append('💿1 4' in bb and '💿2 6' in bb and 'Tracks 6–10 5' in bb)
            # C)
            mc = pg.evaluate("""(() => { const s = document.querySelector('.dci-dm-colsplit'); if (!s) return null;
              const cols = [...s.querySelectorAll(':scope > .dci-dm-col')]; const r = cols.map(c => c.getBoundingClientRect());
              return { keys: cols.map(c => c.dataset.dmcol), heads: cols.map(c => c.querySelector('.dci-dm-colhead').textContent.replace(/\\s+/g, ' ').trim()),
                stacked: r.length === 2 && r[1].top >= r[0].bottom - 1 && Math.abs(r[0].left - r[1].left) < 2,
                ncols: getComputedStyle(document.querySelector('.dci-dm-grid')).getPropertyValue('--dm-cols').trim(),
                tops: document.querySelectorAll('.dci-dm-grid > .dci-dm-col, .dci-dm-grid > .dci-dm-colsplit').length }; })()""")
            first = pg.evaluate("document.querySelector('.dci-pools-body .dci-pchip-date').dataset.id")
            src = pg.locator(f'.dci-pools-body .dci-pchip-date[data-id="{first}"]').bounding_box()
            tgt = pg.locator('[data-dmdrop=remastering]').bounding_box()
            pg.mouse.move(src['x'] + src['width'] / 2, src['y'] + src['height'] / 2); pg.mouse.down()
            for k in range(1, 11):
                pg.mouse.move(src['x'] + (tgt['x'] + tgt['width'] / 2 - src['x']) * k / 10, src['y'] + (tgt['y'] + tgt['height'] / 2 - src['y']) * k / 10); H.settle(pg, 30)
            pg.mouse.up(); H.settle(pg, 300)
            low = pg.evaluate("document.querySelectorAll('.dci-dm-colsplit .dci-dm-half-low .dci-dm-cell').length")
            print('C) Mastering:', mc, '| unten abgelegt:', low)
            results.append(bool(mc) and mc['keys'] == ['mastering', 'remastering'] and mc['heads'][0].startswith('Mastering') and mc['heads'][1].startswith('↻ Remastering')
                           and mc['stacked'] and int(mc['ncols']) == mc['tops'] and low == 1)
            # E) the matrix's help
            pg.focus('.dci-dm-help1 .dci-infotip'); H.settle(pg, 200)
            e0 = pg.evaluate("(() => { const t = document.getElementById('dci-infotip'); return t && !t.hidden ? [t.querySelectorAll('p').length, t.textContent.slice(0, 40), t.getBoundingClientRect().width > 100] : null; })()")
            inline = pg.locator('[data-el=dm-help-full]').count()
            pg.keyboard.press('Escape'); H.settle(pg, 200)
            e1 = pg.evaluate("(() => { const t = document.getElementById('dci-infotip'); return !t || t.hidden; })()")
            print('E) Tooltip:', e0, '| inline:', inline, '| Esc:', e1)
            results.append(bool(e0) and e0[0] >= 3 and e0[1].startswith('① Drag') and e0[2] and inline == 0 and e1)
            # F) + D) folded, the pools kept
            if not pg.is_checked('[data-f=pools-keep]'):
                pg.check('[data-f=pools-keep]')
            pg.click('.dci-pools-head .dci-pools-fold'); H.settle(pg, 400)
            f0 = pg.evaluate("""(() => { const h = document.querySelector('.dci-pools-head'); const c = h.querySelector('.dci-pools-count');
              const tb = document.querySelector('.dci-pools-kept .dci-tracks-bar'); const hr = h.getBoundingClientRect(), tr = tb.getBoundingClientRect();
              return { text: c ? c.textContent.trim() : null, title: c ? c.title : '', sameLine: hr.top < tr.bottom && hr.bottom > tr.top, right: hr.left >= tr.right - 2 }; })()""")
            print('F) Zähler:', f0)
            results.append(bool(re.fullmatch(r'\d+ · \d+ · \d+', f0['text'] or '')) and 'dates' in f0['title'] and 'track groups' in f0['title'] and f0['sameLine'] and f0['right'])
            n0 = pg.evaluate("document.querySelectorAll('.dci-pools-kept .dci-pchip-date').length")
            pg.click('.dci-pools-kept .dci-pool-dates [data-act=pool-new]'); H.settle(pg, 400)
            d0 = pg.evaluate("""(() => { const p = document.querySelector('[data-el=form-pop]'); const a = document.querySelector('.dci-pools-kept [data-act=pool-new]');
              if (!p) return null; const r = p.getBoundingClientRect(), q = a.getBoundingClientRect();
              return { body: !!document.querySelector('.dci-pools-body'), focus: document.activeElement && document.activeElement.dataset.f, near: Math.abs(r.top - q.bottom) < 12 || Math.abs(r.bottom - q.top) < 12,
                fixed: getComputedStyle(p).position, tip: !!p.querySelector('.dci-formpop-head .dci-infotip'), para: [...p.querySelectorAll('.dci-sub')].some(x => /As in MusicBrainz/.test(x.textContent)), x: !!p.querySelector('.dci-formpop-x') }; })()""")
            pg.keyboard.press('Escape'); H.settle(pg, 300)
            d1 = pg.evaluate("[!!document.querySelector('[data-el=form-pop]'), document.activeElement && document.activeElement.dataset.act, !!document.querySelector('.dci-pools-body')]")
            pg.click('.dci-pools-kept .dci-pool-dates [data-act=pool-new]'); H.settle(pg, 300)
            pg.click('[data-el=form-pop] .dci-formpop-x'); H.settle(pg, 300)
            d2 = pg.locator('[data-el=form-pop]').count()
            pg.click('.dci-pools-kept .dci-pool-dates [data-act=pool-new]'); H.settle(pg, 300)
            pg.fill('[data-el=form-pop] [data-f=pf-by]', '1999')
            pg.click('[data-el=form-pop] [data-act=pf-copy]')
            pg.click('[data-el=form-pop] [data-act=pool-save]'); H.settle(pg, 400)
            d3 = [pg.locator('[data-el=form-pop]').count(), pg.evaluate("document.querySelectorAll('.dci-pools-kept .dci-pchip-date').length")]
            print('D) Fenster:', d0, '| Esc:', d1, '| ✕:', d2, '| gespeichert:', d3)
            results.append(bool(d0) and not d0['body'] and d0['focus'] == 'pf-by' and d0['near'] and d0['fixed'] == 'fixed' and d0['tip'] and not d0['para'] and d0['x']
                           and d1 == [False, 'pool-new', False] and d2 == 0 and d3 == [0, n0 + 1])
            print('Fehler:', errs)
            results.append(not errs)
            b.close()
    finally:
        H.MEDIA = media0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_poolorder3241():
    """Credits Importer 3.241.0 (collected item Z-POOLORDER, rule S603): the Discogs notes "Recorded live at Foro Sol, Mexico City on 4 October
    2022." (Performance 1 placed), then "+ Source → Text": "… their three concerts at the Foro Sol in Mexico City on 1, 2 and 4 October 2022."
    A) The group numbered by date: Performance 1 = 2022-10-01, 2 = 10-02, 3 = 10-04; "Performance 1–3" and its month (not "2–1"); the chips
       by group and date; the column Performance suggests the month 2022-10 for the recordings and the three days for the release – the
       script's own cell of 4 October gave way; no message "no word naming their group".
    B) S603 off: as 3.240.0 – "Performance 2–1", no month suggested, the message about dates without a group."""
    import re
    import zooid
    TEXT = ("Live In Mexico City is a Rammstein live album due for release on 20 November 2026. It captures the band’s stadium tour in 4K and Dolby "
            "Atmos, focusing in particular on their three concerts at the Foro Sol in Mexico City on 1, 2 and 4 October 2022. The director is Paul Dugdale.")
    zooid.setup('Recorded live at Foro Sol, Mexico City on 4 October 2022.')
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    POOL = "window.__S.datePool.map(d => [d.name, d.begin && d.begin.day, d.found || ''])"
    CHIPS = "[...document.querySelectorAll('.dci-pool-dates .dci-pchip-date')].map(c => window.__chipText(c.querySelector('.dci-chip-main')))"
    MSGS = "[...document.querySelectorAll('.dci-msg')].map(x => x.textContent.trim())"
    results = []

    def run(p, off=()):
        H.RULES_OFF = list(off)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        settle(pg)
        H.open_supp(pg)
        pg.click('[data-act=supp-text]'); H.settle(pg, 300)
        pg.fill('[data-f=text-src]', TEXT)
        pg.click('[data-act=supp-text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Added source: /.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 15, 400)
        pool = pg.evaluate(POOL)
        cells = pg.evaluate("[...document.querySelectorAll('.dci-dm-col[data-dmcol=performance] .dci-dm-cell')].map(c => c.textContent.replace(/\\s+/g, ' ').trim().slice(0, 50))")
        chips = pg.evaluate(CHIPS)
        msgs = pg.evaluate(MSGS)
        b.close()
        return pool, cells, chips, msgs, errs
    try:
        with sync_playwright() as p:
            pool, cells, chips, msgs, errs = run(p)
            print('A)', pool, '\n  ', cells, '\n  ', chips, '\n  ', msgs, errs)
            names = {d[0]: d for d in pool}
            results.append(names.get('Performance 1', [0, 0])[1] == 1 and names.get('Performance 2', [0, 0])[1] == 2 and names.get('Performance 3', [0, 0])[1] == 4
                           and 'Performance 1–3' in names and 'Performance 1–3 (month)' in names)
            order = [re.sub(r' \d+ rows?$', '', c) for c in chips]
            # ((3.243.0, S611) the chip of all single days after the period)
            results.append(order == ['Performance 1–3 (month) · 2022-10', 'Performance 1 · 2022-10-01', 'Performance 1–3 · 2022-10-01 – 2022-10-04',
                                     'Performance 1–3 (days) · 2022-10-01, 2022-10-02, 2022-10-04', 'Performance 2 · 2022-10-02', 'Performance 3 · 2022-10-04'])
            results.append(len(cells) == 4 and sum('2022-10-0' in c for c in cells) == 3 and any('2022-10' in c and '2022-10-0' not in c for c in cells))
            results.append(not any('no word naming' in m for m in msgs) and not errs)
            pool2, cells2, chips2, msgs2, errs2 = run(p, ['S603'])
            print('B)', pool2, '\n  ', cells2, '\n  ', msgs2, errs2)
            results.append(any(d[0] == 'Performance 2–1' for d in pool2) and len(cells2) == 1 and any('no word naming' in m for m in msgs2) and not errs2)
    finally:
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_dayset3243():
    """Credits Importer 3.243.0 (collected item Z-DAYSET, rule S611): Zooid with the Discogs notes "Recorded live at Foro Sol, Mexico City on 4
    October 2022.", then "+ Source → Text": "… their three concerts … on 1, 2 and 4 October 2022."
    A) The pool has one more chip – all single days of the group: "Performance 1–3 (days)", "🎙️1–3 · 2022-10-01, 02, 04".
    B) Dragged onto Liberty Ellman's acoustic guitar: three rows – 2022-10-01, 2022-10-02, 2022-10-04.
    C) Into the column Performance of the date matrix (instead of its suggestions), "Apply": Henry Threadgill's alto saxophone three times,
       one row each day.
    D) S611 off: no such chip."""
    import zooid
    TEXT = ("Live In Mexico City is a Rammstein live album due for release on 20 November 2026. It captures the band’s stadium tour in 4K and Dolby "
            "Atmos, focusing in particular on their three concerts at the Foro Sol in Mexico City on 1, 2 and 4 October 2022. The director is Paul Dugdale.")
    zooid.setup('Recorded live at Foro Sol, Mexico City on 4 October 2022.')
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    ROWS = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      return g ? [...g.querySelectorAll('tr.dci-row')].map(tr => { const lv = tr.querySelector('[data-act=level][aria-pressed=true]');
        const by = tr.querySelector('[data-f=by]') || tr.querySelector('[data-f="date-by"]'); return window.__S.rows.find(r => r.id === tr.dataset.row); })
        .filter(Boolean).map(r => [r.level, r.date ? [r.date.by, r.date.bm, r.date.bd].join('-') : '']) : null; }"""
    results = []

    def run(p, off=()):
        H.RULES_OFF = list(off)
        H.ENTRIES_VIEW = 'legacy'
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.set_viewport_size({'width': 1400, 'height': 1000})
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        settle(pg)
        H.open_supp(pg)
        pg.click('[data-act=supp-text]'); H.settle(pg, 300)
        pg.fill('[data-f=text-src]', TEXT)
        pg.click('[data-act=supp-text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Added source: /.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 15, 400)
        return b, pg, errs
    def drag(pg, src, dst):
        a = pg.locator(src).first.bounding_box()
        pg.mouse.move(a['x'] + 6, a['y'] + a['height'] / 2)
        pg.mouse.down()
        d = pg.locator(dst).first.bounding_box()
        for k in range(1, 9):
            pg.mouse.move(a['x'] + 6 + (d['x'] + d['width'] / 2 - a['x'] - 6) * k / 8, a['y'] + a['height'] / 2 + (d['y'] + d['height'] / 2 - a['y'] - a['height'] / 2) * k / 8)
            H.settle(pg, 30)
        pg.mouse.up()
        H.settle(pg, 500)
    try:
        with sync_playwright() as p:
            b, pg, errs = run(p)
            ds = pg.evaluate("window.__S.datePool.filter(d => d.days).map(d => [d.id, d.name, d.days.length])")
            chip = pg.evaluate("(id) => { const c = document.querySelector(`.dci-pchip-date[data-id='${id}'] .dci-chip-main`); return c ? [c.textContent.replace(/\\s+/g, ' ').trim(), c.getAttribute('aria-label')] : null; }", ds[0][0] if ds else '')
            print('A)', ds, chip)
            results.append(len(ds) == 1 and ds[0][1] == 'Performance 1–3 (days)' and ds[0][2] == 3 and bool(chip) and chip[0].startswith('🎙️1–3 · 2022-10-01, 02, 04')
                           and 'Performance 1–3 (days) · 2022-10-01, 2022-10-02, 2022-10-04' in chip[1])
            sid = ds[0][0]
            # (picked at its grip, then the date of the row clicked – as dragging)
            pg.locator(f'.dci-pchip-date[data-id="{sid}"] [data-act=dm-pick]').first.click()
            H.settle(pg, 200)
            tgt = pg.locator('.dci-group:has(.dci-gname strong:text("Liberty Ellman")) tr.dci-row >> nth=0 >> .dci-c-date')
            tgt.scroll_into_view_if_needed()
            tgt.click()
            H.settle(pg, 500)
            le = pg.evaluate(ROWS, 'Liberty Ellman')
            print('B)', le)
            results.append(le is not None and sorted(x[1] for x in le) == ['2022-10-01', '2022-10-02', '2022-10-04'])
            # C) the matrix: the column's suggestions out, the day set in, applied
            if pg.evaluate("document.querySelector('.dci-pools-toggle').getAttribute('aria-expanded')") != 'true':
                pg.click('.dci-pools-head .dci-pools-toggle'); H.settle(pg, 300)
            for _ in range(8):
                x = pg.locator('.dci-dm-col[data-dmcol=performance] [data-act=dm-remove]')
                if not x.count():
                    break
                x.first.click(); H.settle(pg, 150)
            drag(pg, f'.dci-pools-body .dci-pchip-date[data-id="{sid}"]', '[data-dmdrop=performance]')
            cells = pg.evaluate("[...document.querySelectorAll('.dci-dm-col[data-dmcol=performance] .dci-dm-cell .dci-dm-date > .dci-chip-main')].map(b => b.textContent.trim())")
            pg.locator('[data-act=dm-apply], [data-act=dm-apply-fold]').first.click()
            H.settle(pg, 600)
            ht = pg.evaluate(ROWS, 'Henry Threadgill')
            print('C)', cells, ht, errs)
            results.append(len(cells) == 1 and cells[0].startswith('🎙️1–3') and ht is not None and sorted(x[1] for x in ht if x[0] == 'recording') == ['2022-10-01', '2022-10-02', '2022-10-04'] and not errs)
            b.close()
            b, pg, errs = run(p, ['S611'])
            ds2 = pg.evaluate("window.__S.datePool.filter(d => d.days).length")
            print('D)', ds2, errs)
            results.append(ds2 == 0 and not errs)
            b.close()
    finally:
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_asklist3310():
    """Credits Importer 3.310.0 (collected item F-DATEORDERLIST; rule S827; S190, S334, S755): the entries as lines with chips (the matrix of the
    entries, compact – the default) with the questions of their rows as a list.
    A) "Keep the date …?" (Discogs notes "Recorded September 3, 1964." / "Mixed August 1, 1964.", the matrix applied): in Mix Man's list as the other
       questions – the question a part of its own (.dci-ask-q), the answers "keep 1964-08-01" and "remove the date" beside each other (one line),
       no frame (until 3.309.0 the two buttons one above the other, in an orange frame).
    B) The question of a place beside its event (S334; "Recorded At – Alchemia", track 2 linked to an event): the same – the answers beside each
       other.
    C) S827 off: as until 3.309.0 (no part of its own)."""
    orig, comp0 = H.discogs_release, dict(H.COMPANIES)
    PL, EV = H.uid('eeeeeeee', 2691), H.uid('abababab', 2691)
    view0 = H.ENTRIES_VIEW

    def rel():
        d = orig()
        d['notes'] = 'Recorded September 3, 1964.\nMixed August 1, 1964.'
        d['extraartists'] = d['extraartists'] + [{'name': 'Mix Man', 'anv': '', 'role': 'Mixed By', 'tracks': '', 'id': 3410, 'join': ''}]
        d['companies'] = [{'name': 'Alchemia', 'entity_type_name': 'Recorded At', 'id': 2691, 'catno': ''}]
        return d
    H.discogs_release = rel
    H.COMPANIES[2691] = ('place', PL, 'Alchemia')
    H.MB_EXTRA[H.REC[1]] = [{'target-type': 'event', 'type': 'recorded at', 'direction': 'forward', 'event': {'id': EV, 'name': 'Krakow Jazz Autumn 2016'}}]
    H.EVENT_INFO[EV] = {'name': 'Krakow Jazz Autumn 2016', 'begin': '2016-11-27', 'end': '2016-11-27', 'places': []}
    LAY = """(sel) => { const q = document.querySelector(sel); if (!q) return null; const bs = [...q.querySelectorAll('button')].filter(b => /dateorder-(keep|drop)|evp-(skip|keep)/.test(b.dataset.act || ''));
      return { part: !!q.querySelector('.dci-ask-q'), inList: !!q.closest('.dci-task'), border: getComputedStyle(q).borderTopWidth, n: bs.length,
        oneLine: bs.length === 2 && Math.abs(bs[0].getBoundingClientRect().top - bs[1].getBoundingClientRect().top) < 3 }; }"""
    results = []

    def run(p, off=()):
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
        pg.locator('[data-act=dm-apply]').first.evaluate('b => b.click()')
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        out = {'do': pg.evaluate(LAY, '.dci-task .dci-dateorder-ask'), 'evp': pg.evaluate(LAY, '.dci-task .dci-evp-ask'), 'errs': errs}
        b.close()
        return out
    try:
        H.ENTRIES_VIEW = 'matrix'
        with sync_playwright() as p:
            a = run(p)
            print('A, B)', a)
            results.append(bool(a['do']) and a['do']['part'] and a['do']['oneLine'] and a['do']['border'] == '0px' and not a['errs'])
            results.append(bool(a['evp']) and a['evp']['part'] and a['evp']['oneLine'] and not a['errs'])
            c = run(p, off=['S827'])
            print('C)', c)
            results.append(bool(c['do']) and not c['do']['part'] and not c['do']['oneLine'])
    finally:
        H.discogs_release = orig
        H.COMPANIES.clear()
        H.COMPANIES.update(comp0)
        H.MB_EXTRA.pop(H.REC[1], None)
        H.ENTRIES_VIEW = view0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


run_cases(globals())
