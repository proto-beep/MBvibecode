"""The window "Mapping rules": its words, in the dashboard, rule ids at rows, quick switches, ✎ at built-in rules, export and import (Credits Importer 3.31.1: the tests of this topic as cases, collected item 103).

Cases: rulesname, rulesdock, rowrules – each the former smoke/t_<case>.py, unchanged –, quickswitch, [3.33.1] ruleedit, [3.34.4] wqedit, [3.34.21] wqnew, [3.33.1] mappingio, mappingconflict, [3.40.8] regionlist; `python3 t_rules_window.py <case> …` runs only those."""
import json
import harness as H  # noqa: F401 – used by the cases
from caserun import run_cases, sync_playwright  # noqa: F401 – the shared browser


def case_rulesname():
    """Import 3.13.2: the window "Mapping rules" names Discogs only while Discogs is the loaded source.
    A) Discogs loaded: "Try a Discogs role:", the column "Discogs", "Discogs role → MusicBrainz", the hint with "as on Discogs".
    B) A pasted text loaded while the window is open: the window follows at once – "Try a role:", column "Role",
       "Role → MusicBrainz", "Role (without details)", the hint "as the source writes it".
    C) Discogs again: the Discogs words are back."""
    STATE = """(() => { const w = document.getElementById('dci-rules'); return {
  label: w.querySelector('[data-rf=test-label]').textContent.trim(),
  col: w.querySelector('[data-rsect=roles] thead th:nth-child(3)').textContent.trim(),
  kind: [...w.querySelectorAll('[data-uf=kind] option')].map(o => o.textContent.trim()),
  field: w.querySelector('[data-uf=discogs]').closest('label').textContent.trim(),
  hint: w.querySelector('[data-rf=result]').textContent.trim() }; })()"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        pg.locator('[data-act=rules]').first.click()
        pg.wait_for_selector('#dci-rules [data-rsect=roles]')
        a = pg.evaluate(STATE)
        print('A)', a)
        results.append(a['label'] == 'Try a Discogs role:' and a['col'] == 'Discogs' and a['kind'][0] == 'Discogs role → MusicBrainz'
                       and a['field'].startswith('Discogs role (without details)') and 'as on Discogs' in a['hint'])
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', 'Bass Man – bass')
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.settle(pg, 500)
        bb = pg.evaluate(STATE)
        print('B)', bb)
        results.append(bb['label'] == 'Try a role:' and bb['col'] == 'Role' and bb['kind'] == ['Role → MusicBrainz', 'Spelling → MB instrument']
                       and bb['field'].startswith('Role (without details)') and 'as the source writes it' in bb['hint'])
        H.src_menu(pg)
        pg.fill('[data-f=discogs-input]', '1234')
        pg.click('[data-act=discogs-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 3", 90)
        H.settle(pg, 500)
        c = pg.evaluate(STATE)
        print('C)', c['label'], c['col'])
        results.append(c['label'] == 'Try a Discogs role:' and c['col'] == 'Discogs')
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_rulesdock():
    """Credits Importer 3.30.0: "Mapping rules" in the dashboard (collected item 75).
    A) By default the symbol "Mapping rules" in the head opens them in the dashboard below its head (not a window of their
       own; the symbol pressed, the test field focused, "⧉ As window" in their head).
    B) ⚙ Settings opened: the rules close; "Mapping rules" again: the settings close.
    C) "⧉ As window": the rules float as a window (stored "window"), still open; ⚙ Settings leave the window open.
    D) Reloaded: they open as a window again; ⚙ Settings → Appearance says "as a window"; "in the dashboard" there brings
       them back (nothing stored).
    E) The symbol closes them again, Escape too.
    F) A rule id at a row opens them at that rule (highlighted, in view) – [3.30.2] as a window (item 75b; t_rowrules.py)."""
    STATE = """(() => { const r = document.getElementById('dci-rules'); const dock = document.querySelector('#dci-overlay [data-el=rules-dock]');
  const set = document.querySelector('[data-el=settings]'); const b = document.querySelector('.dci-head [data-act=rules]');
  return { open: !!(r && !r.hidden && r.offsetParent !== null) || !!(r && !r.hidden && getComputedStyle(r).position === 'fixed'),
    docked: !!(r && dock && dock.contains(r) && r.classList.contains('dci-rules-docked')), dockShown: !!(dock && !dock.hidden),
    position: r ? getComputedStyle(r).position : '', pressed: b.getAttribute('aria-expanded'), settings: !!(set && !set.hidden),
    place: r ? (r.querySelector('[data-rules-place]') || {}).textContent : '', focus: !!(document.activeElement && document.activeElement.dataset.rf === 'test'),
    stored: localStorage.getItem('dci-rules-place') }; })()"""
    RULES = '.dci-head [data-act=rules]'
    GEAR = '.dci-head [data-act=settings-open]'
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 500)
        st = lambda: pg.evaluate(STATE)
        # A)
        pg.click(RULES)
        H.settle(pg, 300)
        a1 = st()
        print('A) geöffnet:', a1)
        results.append(a1['open'] and a1['docked'] and a1['dockShown'] and a1['position'] == 'static' and a1['pressed'] == 'true' and a1['focus']
                       and a1['place'].strip() == '⧉ As window' and a1['stored'] is None)
        # B) only one of both
        pg.click(GEAR)
        H.settle(pg, 300)
        b1 = st()
        pg.click(RULES)
        H.settle(pg, 300)
        b2 = st()
        print('B) ⚙ auf:', [b1['open'], b1['settings'], b1['pressed']], '| Regeln wieder:', [b2['open'], b2['settings']])
        results.append(not b1['open'] and b1['settings'] and b1['pressed'] == 'false' and b2['open'] and not b2['settings'])
        # C) as a window
        pg.click('#dci-rules [data-rules-place=window]')
        H.settle(pg, 300)
        c1 = st()
        pg.click(GEAR)
        H.settle(pg, 300)
        c2 = st()
        print('C) als Fenster:', c1, '| ⚙ dazu:', [c2['open'], c2['settings']])
        results.append(c1['open'] and not c1['docked'] and not c1['dockShown'] and c1['position'] == 'fixed' and c1['stored'] == '"window"'
                       and c1['place'].strip() == 'Into the dashboard' and c2['open'] and c2['settings'])
        pg.click(GEAR)
        # D) remembered
        pg.reload()
        pg.add_script_tag(content=H.MAIN)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 800)
        pg.click(RULES)
        H.settle(pg, 300)
        d1 = st()
        H.open_settings(pg, 'appearance')
        d2 = pg.evaluate("[...document.querySelectorAll('.dci-set-pane [data-act=rules-place]')].map(x => [x.dataset.place, x.getAttribute('aria-pressed')])")
        pg.click('.dci-set-pane [data-act=rules-place][data-place=dashboard]')
        H.settle(pg, 300)
        d3 = st()
        print('D) neu geladen:', [d1['open'], d1['docked'], d1['position']], '| Darstellung:', d2, '| im Dashboard:', [d3['open'], d3['docked'], d3['stored'], d3['settings']])
        results.append(d1['open'] and not d1['docked'] and d1['position'] == 'fixed' and d2 == [['dashboard', 'false'], ['window', 'true']]
                       and d3['open'] and d3['docked'] and d3['stored'] is None and not d3['settings'])
        # E) closed by the symbol, by Escape
        pg.click(RULES)
        H.settle(pg, 300)
        e1 = st()
        pg.click(RULES)
        H.settle(pg, 300)
        pg.keyboard.press('Escape')
        H.settle(pg, 300)
        e2 = st()
        print('E) Symbol:', [e1['open'], e1['dockShown'], e1['pressed']], '| Escape:', [e2['open'], e2['dockShown'], pg.evaluate("!document.getElementById('dci-overlay').hidden")])
        results.append(not e1['open'] and not e1['dockShown'] and e1['pressed'] == 'false' and not e2['open'] and not e2['dockShown']
                       and pg.evaluate("!document.getElementById('dci-overlay').hidden"))
        # F) a rule id at a row
        rid = pg.evaluate("(document.querySelector('tr.dci-row [data-act=rule-goto]') || {}).dataset.rule")
        pg.locator(f'tr.dci-row [data-act=rule-goto][data-rule="{rid}"]').first.click()
        H.settle(pg, 500)
        f1 = pg.evaluate("""(() => { const r = document.querySelector('#dci-rules tr.dci-rule-hit'); if (!r) return null;
      const body = document.querySelector('#dci-rules .dci-rules-body').getBoundingClientRect(); const rb = r.getBoundingClientRect();
      return [r.dataset.rid, rb.top >= body.top - 1 && rb.bottom <= body.bottom + 1]; })()""")
        print('F) Regel', rid, '→', f1, st()['docked'])
        results.append(f1 == [rid, True] and not st()['docked'] and st()['position'] == 'fixed')
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_rowrules():
    """Credits Importer 3.30.2: rule ids at rows open the mapping rules as a window, the arrow in the head of an entry
    (collected items 75b, 82b; the maintainer's answers of 2026-10-25 01:59).
    A) A rule id at a row opens the rules as a window (not in the dashboard, where the symbol opens them; nothing stored),
       at that rule; the row stays where it was on the screen.
    B) The symbol in the head closes that window; the symbol again opens the rules in the dashboard.
    C) "Into the dashboard" in such a window: in the dashboard (the place stays "in the dashboard", nothing stored).
    D) ⚙ Settings → Appearance "Rule ids and ⓘ at rows open them: like the symbol" (stored "symbol"): a rule id opens them in
       the dashboard.
    E) Compact view: the arrow ▸ in the head of an entry opens all its rows (▾); one row closed again: ▸; ▸ opens all,
       ▾ closes all."""
    STATE = """(() => { const r = document.getElementById('dci-rules'); const dock = document.querySelector('#dci-overlay [data-el=rules-dock]');
  return { open: !!(r && !r.hidden), docked: !!(r && dock && dock.contains(r) && r.classList.contains('dci-rules-docked')), position: r ? getComputedStyle(r).position : '',
    hit: (document.querySelector('#dci-rules tr.dci-rule-hit') || {dataset: {}}).dataset.rid || null, stored: [localStorage.getItem('dci-rules-place'), localStorage.getItem('dci-rules-rowplace')],
    pressed: document.querySelector('.dci-head [data-act=rules]').getAttribute('aria-expanded') }; })()"""
    RULES = '.dci-head [data-act=rules]'
    ROWID = "section.dci-group:has(.dci-gname strong:text-is('Bob Producer')) tr.dci-row [data-act=rule-goto]"
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.set_viewport_size({'width': 1300, 'height': 900})
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 600)
        st = lambda: pg.evaluate(STATE)
        # A)
        btn = pg.locator(ROWID).first
        btn.scroll_into_view_if_needed()
        rid = btn.get_attribute('data-rule')
        y0 = btn.evaluate('b => Math.round(b.getBoundingClientRect().top)')
        # ([3.38.4] clicked in the page: with the lower footer the row may lie below the log window, and Playwright would scroll it
        # elsewhere before its click)
        btn.evaluate('b => b.click()')
        H.settle(pg, 500)
        a1 = st()
        y1 = pg.locator(ROWID).first.evaluate('b => Math.round(b.getBoundingClientRect().top)')
        print('A) Regel-ID', rid, '→', a1, '| Zeile vorher/nachher:', y0, y1)
        results.append(a1['open'] and not a1['docked'] and a1['position'] == 'fixed' and a1['hit'] == rid and a1['stored'] == [None, None] and abs(y1 - y0) <= 2)
        # B)
        pg.click(RULES)
        H.settle(pg, 300)
        b1 = st()
        pg.click(RULES)
        H.settle(pg, 300)
        b2 = st()
        print('B) Symbol schließt:', [b1['open'], b1['pressed']], '| Symbol öffnet:', [b2['open'], b2['docked']])
        results.append(not b1['open'] and b1['pressed'] == 'false' and b2['open'] and b2['docked'])
        pg.click(RULES)
        H.settle(pg, 200)
        # C)
        pg.locator(ROWID).first.click()
        H.settle(pg, 400)
        pg.click('#dci-rules [data-rules-place=dashboard]')
        H.settle(pg, 300)
        c1 = st()
        print('C) „Into the dashboard“:', [c1['open'], c1['docked'], c1['stored']])
        results.append(c1['open'] and c1['docked'] and c1['stored'] == [None, None])
        pg.click(RULES)
        H.settle(pg, 200)
        # D)
        H.open_settings(pg, 'appearance')
        d0 = pg.evaluate("[...document.querySelectorAll('.dci-set-pane [data-act=rules-rowplace]')].map(x => [x.dataset.place, x.getAttribute('aria-pressed')])")
        pg.click('.dci-set-pane [data-act=rules-rowplace][data-place=symbol]')
        H.settle(pg, 200)
        pg.click('.dci-head [data-act=settings-open]')
        pg.locator(ROWID).first.click()
        H.settle(pg, 400)
        d1 = st()
        print('D) Einstellung:', d0, '| wie das Symbol:', [d1['open'], d1['docked'], d1['stored']])
        results.append(d0 == [['window', 'true'], ['symbol', 'false']] and d1['open'] and d1['docked'] and d1['stored'] == [None, '"symbol"'])
        pg.click(RULES)
        H.settle(pg, 200)
        # E) the arrow in the head (compact view): Bass Man with a second role
        sec = "section.dci-group:has(.dci-gname strong:text-is('Bass Man'))"
        pg.click(f'{sec} [data-act=add-role]')
        pg.click('[data-el=arq] [data-act=arq-free]')  # ([Z-ARQ] 3.86.0) the role typed by hand
        H.settle(pg, 300)
        pg.click('.dci-head [data-act=view-toggle]')
        H.settle(pg, 400)
        ARROW = """(() => { const g = [...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === 'Bass Man');
      const a = g.querySelector('.dci-gname [data-act=group-openall]'); return [a ? a.textContent.trim() : null, a ? a.getAttribute('aria-expanded') : null,
      [...g.querySelectorAll('tr.dci-row')].map(tr => tr.classList.contains('dci-open'))]; })()"""
        pg.evaluate("""(() => { const g = [...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === 'Bass Man');
      g.querySelectorAll('tr.dci-row.dci-open .dci-cl-close').forEach(b => b.click()); })()""")
        H.settle(pg, 300)
        e0 = pg.evaluate(ARROW)
        pg.click(f'{sec} .dci-gname [data-act=group-openall]')
        H.settle(pg, 300)
        e1 = pg.evaluate(ARROW)
        pg.locator(f'{sec} tr.dci-row.dci-open .dci-cl-close').first.click()
        H.settle(pg, 300)
        e2 = pg.evaluate(ARROW)
        pg.click(f'{sec} .dci-gname [data-act=group-openall]')
        H.settle(pg, 300)
        e3 = pg.evaluate(ARROW)
        pg.click(f'{sec} .dci-gname [data-act=group-openall]')
        H.settle(pg, 300)
        e4 = pg.evaluate(ARROW)
        print('E) Pfeil:', e0, e1, e2, e3, e4)
        results.append(e0 == ['▸', 'false', [False, False]] and e1 == ['▾', 'true', [True, True]] and e2[0] == '▸' and e2[2].count(True) == 1
                       and e3 == ['▾', 'true', [True, True]] and e4 == ['▸', 'false', [False, False]])
        pg.click('.dci-head [data-act=view-toggle]')
        H.settle(pg, 300)
        e5 = pg.evaluate("document.querySelectorAll('.dci-gname [data-act=group-openall]').length")
        print('   volle Ansicht – Pfeile im Kopf:', e5)
        results.append(e5 == 0)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_quickswitch():
    """Credits Importer 3.32.0 (milestone "Quick switches"): quick switches at the top of "Mapping rules" (collected item 97d).
    A) Eight switches in this order – S045, D022, S021, S031, S007 on, D023 and S046 off, ([Z-QSP] 3.75.0) S078 on – each with its id. [3.32.8] In a box
       of their own (head, frame with round corners of 4 px), each switch a button (pressed = on; collected item 116).
    B) A click on an id shows that rule in the list below (highlighted).
    C) A quick switch and the rule's own switch are the same: S007 off at the top (a click on its button) → off in the list and
       stored; on again. ([Z-QSSCOPE] 3.156.0: with its box "permanent" ticked.)
    C2) ([Z-QSSCOPE] 3.156.0) S031 without "permanent": off for this import only – off in the list, not stored, "this import only" at the
       switch and "1 switch changed for this import only" in the head; "permanent" ticked then: stored off, the marks gone; on again.
    D) D022: "Recorded March 1–3, 2001" in the notes → under Performance the month 2001-03 at once (the period stays in the
       pool); D022 off → the period again (the suggestions not applied yet are placed anew); on → the month.
    E) S045: a pasted text "Composed by Tomas Fujiwara (BMI)" and "Lyrics by Ann Poe / GEMA" → Tomas Fujiwara and Ann Poe
       without the society, BMI and GEMA as the release's rights societies."""
    from common_rows import cells
    # [3.32.8] each switch a button (aria-pressed) with its id next to it, in a box of its own (item 116)
    QS = """[...document.querySelectorAll('#dci-rules [data-rf=quick] .dci-qbtn-wrap')].map(x => [x.querySelector('[data-qs-goto]').textContent.trim(), x.querySelector('[data-qs-toggle]').getAttribute('aria-pressed') === 'true'])"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 1200)
        if pg.locator('.dci-pools-toggle').get_attribute('aria-expanded') != 'true':
            pg.click('.dci-pools-toggle'); H.settle(pg, 200)
        perf0 = [c[0] for c in cells(pg).get('performance', [])]
        pool0 = pg.evaluate("[...document.querySelectorAll('.dci-pchip-date .dci-chip-main')].map(c => __chipText(c).trim())")
        pg.click('.dci-head [data-act=rules]'); H.settle(pg, 300)
        a = pg.evaluate(QS)
        box = pg.evaluate("""(() => { const q = document.querySelector('#dci-rules [data-rf=quick] .dci-quick'); const st = getComputedStyle(q);
          return [!!q.querySelector('.dci-quick-h strong'), q.querySelectorAll('.dci-quick-grid > .dci-qbtn-wrap').length, st.borderTopStyle, st.borderTopLeftRadius,
            q.querySelector('[data-qs-toggle=S045]').textContent.replace(/\\s+/g, ' ').trim()]; })()""")
        print('A) Schalter:', a, '| Kasten:', box)
        # ([3.133.0] S122 removed, S222 on; the short heading first, Z-QSNAMES) ([3.79.0] D026 and S114, both off; [3.82.0] S122, off; [3.97.0] S155, off and locked; [3.101.0] S160, off; [3.103.0] S170, on;
        # [3.105.0] the order of their groups)
        # ([Z-QSCAT] 3.105.0) in groups: dates · instruments and performers · attributes and credits · writers, rights and works · companies
        groups = pg.evaluate("[...document.querySelectorAll('#dci-rules [data-rf=quick] .dci-quick-group')].map(g => [g.querySelector('.dci-quick-gh').textContent.trim(), [...g.querySelectorAll('[data-qs-goto]')].map(x => x.textContent.trim())])")
        print('   Gruppen:', groups)
        # ([3.147.0] S264 among the dates, S263 among the credits – both on)
        # ([3.310.0] D045 among the dates – off here: the harness keeps the older cases on the rules before it, JOIN_DATES)
        results.append(a == [['D022', True], ['D035', True], ['D045', False], ['S264', True], ['D026', False], ['S450', True], ['D034', True], ['S046', False], ['S078', True], ['S170', True], ['S339', False], ['S155', False], ['S114', False],
                             ['S021', True], ['S031', True], ['S245', True], ['S263', True], ['S313', True], ['S160', False], ['S045', True], ['S222', True], ['S343', False], ['S869', False], ['S007', True], ['S297', False]]
                       and box[:4] == [True, 25, 'solid', '4px']  # ([3.144.0] S245, on; 3.192.0: S339, S343) and box[4].startswith('Writer’s societyRights society after a writer’s name')
                       and groups == [['Dates', ['D022', 'D035', 'D045', 'S264', 'D026', 'S450', 'D034']], ['Instruments and performers', ['S046', 'S078', 'S170', 'S339', 'S155', 'S114']],
                                      ['Attributes and credits', ['S021', 'S031', 'S245', 'S263', 'S313']], ['Writers, rights and works', ['S160', 'S045', 'S222', 'S343', 'S869']], ['Companies and places', ['S007', 'S297']]])
        pg.click('#dci-rules [data-qs-goto=S031]'); H.settle(pg, 300)
        hit = pg.evaluate("[...document.querySelectorAll('#dci-rules tr.dci-rule-hit')].map(r => r.dataset.rid)")
        print('B) gezeigt:', hit)
        results.append(hit == ['S031'])
        pg.click('#dci-rules [data-rf=quick] [data-qs-perm=S007]'); H.settle(pg, 300)
        pg.click('#dci-rules [data-rf=quick] [data-qs-toggle=S007]'); H.settle(pg, 500)
        c1 = [pg.locator('#dci-rules [data-rf=tables] [data-rule-on=S007]').is_checked(), pg.evaluate("localStorage.getItem('dci-rules-off')")]
        pg.click('#dci-rules [data-rf=quick] [data-qs-toggle=S007]'); H.settle(pg, 500)
        c2 = [pg.locator('#dci-rules [data-rf=tables] [data-rule-on=S007]').is_checked(), pg.evaluate("localStorage.getItem('dci-rules-off')")]
        print('C) S007 aus:', c1, '| wieder an:', c2)
        results.append(c1[0] is False and 'S007' in (c1[1] or '') and c2[0] is True and 'S007' not in (c2[1] or ''))
        ONCE = """(() => { const w = document.querySelector('#dci-rules [data-qs-toggle=S031]').closest('.dci-qbtn-wrap');
          return [w.querySelector('[data-qs-toggle]').getAttribute('aria-pressed'), (w.querySelector('.dci-qonce-tag') || { textContent: '' }).textContent,
            (document.querySelector('#dci-rules [data-el=qs-once]') || { textContent: '' }).textContent, document.querySelector('#dci-rules [data-rf=tables] [data-rule-on=S031]').checked,
            localStorage.getItem('dci-rules-off') || '', JSON.parse(localStorage.getItem('dci-qs-perm') || '[]')]; })()"""
        pg.click('#dci-rules [data-rf=quick] [data-qs-toggle=S031]'); H.settle(pg, 500)
        o1 = pg.evaluate(ONCE)
        pg.click('#dci-rules [data-rf=quick] [data-qs-perm=S031]'); H.settle(pg, 500)
        o2 = pg.evaluate(ONCE)
        pg.click('#dci-rules [data-rf=quick] [data-qs-toggle=S031]'); H.settle(pg, 500)
        o3 = pg.evaluate(ONCE)
        print('C2) nur dieser Import:', o1, '| dauerhaft:', o2, '| wieder an:', o3)
        results.append(o1[:4] == ['false', 'this import only', '1 switch changed for this import only', False] and 'S031' not in o1[4]
                       and o2[:4] == ['false', '', '', False] and 'S031' in o2[4] and 'S031' in o2[5]
                       and o3[:4] == ['true', '', '', True] and 'S031' not in o3[4])
        pg.click('#dci-rules [data-rf=quick] [data-qs-toggle=D022]'); H.settle(pg, 600)
        perf1 = [c[0] for c in cells(pg).get('performance', [])]
        pg.click('#dci-rules [data-rf=quick] [data-qs-toggle=D022]'); H.settle(pg, 600)
        perf2 = [c[0] for c in cells(pg).get('performance', [])]
        print('D) Performance:', perf0, '| Pool:', pool0, '| D022 aus:', perf1, '| an:', perf2)
        # ([3.178.0] D035: the period itself is suggested too, for the release level)
        results.append(perf0 == ['Performance 1 · 2001-03-01 – 2001-03-03', 'Performance 1 (month) · 2001-03'] and any('2001-03-01 – 2001-03-03' in x for x in pool0)
                       and perf1 == ['Performance 1 · 2001-03-01 – 2001-03-03'] and perf2 == perf0)
        # E) a pasted text
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', 'Composed by Tomas Fujiwara (BMI)\nLyrics by Ann Poe / GEMA')
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.settle(pg, 1200)
        groups = pg.evaluate("[...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(), [...g.querySelectorAll('tr.dci-row .dci-drole')].map(x => x.dataset.raw)])")
        # [3.32.4] the name only (the head has the tag of its kind before it)
        cols = pg.evaluate("[...document.querySelectorAll('.dci-matrix th[data-colhead] .dci-mx-colname')].map(x => (x.querySelector('.dci-mblink, strong') || x).textContent.replace(/^MB/, '').trim().split(/\\s/).slice(0, 2).join(' '))")
        print('E) Einträge:', groups, '| Spalten:', cols)
        names = [g[0] for g in groups]
        results.append('BMI' in names and 'GEMA' in names and dict(groups).get('BMI') == ['Rights Society'] and dict(groups).get('GEMA') == ['Rights Society']
                       and 'Tomas Fujiwara' in cols and 'Ann Poe' in cols and not any('BMI' in c or 'GEMA' in c for c in cols))
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



# [3.33.1] a row of the dashboard by its role: [type, role credit, rule ids]
ROW = """(role) => { const tr = [...document.querySelectorAll('tr.dci-row')].find(r => (r.querySelector('.dci-drole') || { dataset: { raw: '' } }).dataset.raw.trim() === role);
  if (!tr) return null; const t = tr.querySelector('[data-f=type]'); const c = tr.querySelector('[data-f=role-credit]');
  return [t ? (t.selectedOptions && t.selectedOptions[0] ? t.selectedOptions[0].textContent.trim() : t.value) : '', c ? c.value : '', [...tr.querySelectorAll('.dci-ruleid')].map(x => x.textContent.trim()).join(' ')]; }"""
TEST = """(text) => { const t = document.querySelector('#dci-rules [data-rf=test]'); t.value = text; t.dispatchEvent(new Event('input', { bubbles: true }));
  return document.querySelector('#dci-rules [data-rf=result]').innerText.replace(/\\s+/g, ' ').trim(); }"""


def open_rules(pg):
    pg.click('.dci-head [data-act=rules]')
    pg.wait_for_selector('#dci-rules [data-rsect=roles]')
    H.settle(pg, 200)


def case_ruleedit():
    """Credits Importer 3.33.1: ✎ at the built-in rules (collected item E7).
    A) ✎ at role rules without code (R071) and at company rules (C023), "code" at rules with code (R031, no ✎); ✎ at the lists
       T001, T002, T003, T038, T045, T048, at no other list.
    B) ✎ R071: the form shows the rule as built in – the pattern as role words, the type, the level, no role credit.
    C) Saved with one more word ("pictures by") and the role credit "photos": "Pictures By" in the test field maps with R071
       and the credit; the dashboard's row "Photography By" gets the credit at once; the rule is marked "changed", "Your changes"
       shows it (role credit – → “photos”), the line of the file counts it; stored (dci-mapping-changes, with was: null).
    D) A wrong regular expression ("^(photo") is not saved: an error in the form, the change stays as it was.
    E) The change stays after the page is loaded again.
    F) ✎ T002: a word added ("zither") – in the list at once, "Your changes" shows + zither; T045 says "after loading the page".
    G) ↺ (asked first) takes the change back: the built-in rule again, also in the row; ↺ all (asked first) the rest."""
    results = []
    asked = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: (asked.append(d.message), d.accept()))
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 1200)
        row0 = pg.evaluate(ROW, 'Photography By')
        open_rules(pg)
        a = pg.evaluate("""(() => { const w = document.getElementById('dci-rules'); const has = (id) => !!w.querySelector(`[data-redit-open="${id}"]`);
          const code = (id) => { const r = w.querySelector(`[data-rf=tables] tr[data-rid="${id}"]`); return !!(r && r.querySelector('.dci-codetag')); };
          return { R071: has('R071'), C023: has('C023'), R031: [has('R031'), code('R031')],
            lists: [...w.querySelectorAll('[data-ledit-open]')].map(x => x.dataset.leditOpen).sort() }; })()""")
        print('A)', a, '| Zeile vorher:', row0)
        results.append(a == {'R071': True, 'C023': True, 'R031': [False, True], 'lists': ['T001', 'T002', 'T003', 'T038', 'T045', 'T048', 'T052', 'T056', 'T057', 'T058', 'T059', 'T061']})  # [3.41.0] T061 headings of no suite; [3.34.28] T052 the proper names; [3.38.17] T056 software; [3.38.18] T057 kinds of field recordings; [3.39.2] T058 words offered as instruments, T059 regions
        pg.click('#dci-rules [data-redit-open=R071]')
        H.settle(pg, 200)
        form = pg.evaluate("Object.fromEntries([...document.querySelectorAll('#dci-rules [data-redit] [data-redit-f]')].map(f => [f.dataset.reditF, f.value]))")
        print('B) Formular:', form)
        results.append(form.get('pmode') == 'words' and form.get('pattern', '').startswith('photography by | photography | photographer') and form.get('types') == 'photography'
                       and form.get('level') == 'release' and form.get('creditMode') == 'none' and form.get('instr') == '')
        pg.fill('#dci-rules [data-redit-f=pattern]', form['pattern'] + ' | pictures by')
        pg.select_option('#dci-rules [data-redit-f=creditMode]', 'text')
        H.settle(pg, 150)
        pg.fill('#dci-rules [data-redit-f=credit]', 'photos')
        pg.click('#dci-rules [data-redit-save]')
        H.settle(pg, 600)
        test = pg.evaluate(TEST, 'Pictures By')
        row1 = pg.evaluate(ROW, 'Photography By')
        c = pg.evaluate("""(() => { const w = document.getElementById('dci-rules'); const r = w.querySelector('[data-rf=tables] tr[data-rid=R071]');
          return [r.classList.contains('dci-rchanged'), (r.querySelector('.dci-changed') || {}).textContent, (w.querySelector('[data-mchg=R071]') || {}).innerText,
            w.querySelector('[data-rf=mapping-src]').textContent, JSON.parse(localStorage.getItem('dci-mapping-changes'))]; })()""")
        print('C) Test:', test, '| Zeile:', row1, '| markiert:', c[:4], '| gespeichert:', c[4])
        st = c[4] or {}
        results.append('photography' in test and 'R071' in test and 'photos' in test and row1 and row1[1] == 'photos' and c[0] and c[1] == 'changed'
                       and 'Role credit: – → “photos”' in (c[2] or '') and 'pictures by' in (c[2] or '') and c[3].endswith('your changes: 1')
                       and st.get('rules', {}).get('R071', {}).get('set', {}).get('credit') == 'photos' and st['rules']['R071']['was'].get('credit') is None
                       and st['rules']['R071']['set']['re']['$re'].endswith('|pictures by)$') and st.get('base') == H.VERSION)
        pg.click('#dci-rules [data-redit-open=R071]')
        H.settle(pg, 150)
        pg.select_option('#dci-rules [data-redit-f=pmode]', 're')
        H.settle(pg, 150)
        pg.fill('#dci-rules [data-redit-f=pattern]', '^(photo')
        pg.click('#dci-rules [data-redit-save]')
        H.settle(pg, 300)
        d = [pg.evaluate("(document.querySelector('#dci-rules .dci-redit-err') || {}).textContent || ''"),
             pg.evaluate("JSON.parse(localStorage.getItem('dci-mapping-changes')).rules.R071.set.re.$re")]
        print('D) Fehler:', d)
        results.append(d[0].startswith('The pattern cannot be used:') and d[1].endswith('|pictures by)$'))
        pg.click('#dci-rules [data-redit-cancel]')
        # E) the page again
        pg2, errs2 = H.open_mb_edit(ctx, companion=False)
        pg2.on('dialog', lambda d: (asked.append(d.message), d.accept()))
        pg2.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg2)
        H.settle(pg2, 1200)
        e = [pg2.evaluate(ROW, 'Photography By'), pg2.evaluate("[...document.querySelectorAll('#dci-log li')].map(li => li.textContent).filter(t => /change of built-in rules is in effect/.test(t)).length")]
        print('E) neu geladen:', e)
        results.append(e[0] and e[0][1] == 'photos' and e[1] == 1)
        pg.close()
        pg = pg2
        open_rules(pg)
        pg.click('#dci-rules [data-ledit-open=T002]')
        H.settle(pg, 200)
        text = pg.input_value('#dci-rules [data-ledit-text]')
        pg.fill('#dci-rules [data-ledit-text]', text + '\nZither')
        pg.click('#dci-rules [data-ledit-save]')
        H.settle(pg, 500)
        pg.click('#dci-rules [data-ledit-open=T045]')
        H.settle(pg, 200)
        f = [pg.evaluate("document.querySelector('#dci-rules [data-rsect=words] p').textContent.includes('zither')"),
             pg.evaluate("(document.querySelector('#dci-rules [data-mchg=T002]') || {}).innerText || ''"),
             pg.evaluate("document.querySelector('#dci-rules [data-ledit=T045]').innerText.includes('takes full effect after loading the page again')"),
             'zither' not in text]
        print('F) T002:', f)
        results.append(f[0] and '+ zither' in f[1] and f[2] and f[3])
        pg.click('#dci-rules [data-ledit-cancel]')
        H.settle(pg, 150)
        n_asked = len(asked)
        pg.click('#dci-rules [data-mchg=R071] [data-mchg-reset]')
        H.settle(pg, 600)
        g1 = [pg.evaluate(ROW, 'Photography By'), pg.evaluate(TEST, 'Pictures By'), pg.evaluate("Object.keys(JSON.parse(localStorage.getItem('dci-mapping-changes')).rules)"), asked[n_asked:]]
        pg.click('#dci-rules [data-mchg-resetall]')
        H.settle(pg, 600)
        g2 = [pg.evaluate("localStorage.getItem('dci-mapping-changes')"), pg.evaluate("document.querySelector('#dci-rules [data-rsect=words] p').textContent.includes('zither')"), asked[n_asked + 1:]]
        print('G) ↺ R071:', g1, '| ↺ alle:', g2)
        results.append(g1[0] == row0 and 'R071' not in g1[1] and g1[2] == [] and len(g1[3]) == 1 and 'R071' in g1[3][0]
                       and g2[0] is None and not g2[1] and len(g2[2]) == 1 and 'Really reset all' in g2[2][0])
        print('Fehler:', errs, errs2)
        results.append(not errs and not errs2)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_wqedit():
    """Credits Importer 3.34.4: ✎ at the wording rules and the questions (collected item 121).
    A) ✎ at every wording rule (W…) and every question (Q…, instruments and types); none of them "code".
    B) ✎ W001: its words a line each, its role credit; saved with "stand-up bass" / "bass stand-up" and the credit "stand-up
       bass": "Bass [Stand-Up]" in the test field gets W001 and that credit, "Bass [Upright]" the new credit too; "Your changes"
       shows the words added and the credit before → after; stored as phrases and credit (the words in small letters).
    C) ✎ Q002: "resonator guitar" added – the row "Guitar" in the dashboard asks with it at once; an empty word is not saved.
    D) ✎ Q003: a choice removed, one moved up, one added (instrument, label, suggested): the table shows them in their order,
       stored as choices; a choice without a type is not saved.
    E) Export of my changes holds W001, Q002, Q003. Import: a wording rule with a field that cannot be changed ("note") is
       skipped with that reason, a question with a wrong choice too; a whole register with Q005's choices turned round takes
       over only that.
    F) ↺ all (asked first): the built-in rules again – "Bass [Stand-Up]" without W001, the row asks electric · acoustic."""
    import json
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 1200)
        open_rules(pg)
        reg = json.loads(H.MAPPING_TEXT)
        wq = sorted([r['id'] for r in reg['WORDING_RULES']] + [q['id'] for q in reg['QUESTION_RULES']] + [q['id'] for q in reg['TYPE_QUESTIONS']])
        a = pg.evaluate("""(ids) => { const w = document.getElementById('dci-rules');
          return [ids.filter(id => !w.querySelector(`[data-rf=tables] tr[data-rid="${id}"] [data-redit-open="${id}"]`)), ids.filter(id => !!w.querySelector(`[data-rf=tables] tr[data-rid="${id}"] .dci-codetag`))]; }""", wq)
        print('A) ohne ✎:', a[0], '| „code“:', a[1], '| W/Q:', len(wq))
        results.append(len(wq) >= 15 and a == [[], []])
        # B) W001
        pg.click('#dci-rules [data-redit-open=W001]')
        H.settle(pg, 200)
        b0 = pg.evaluate("Object.fromEntries([...document.querySelectorAll('#dci-rules [data-redit=W001] [data-redit-f]')].map(f => [f.dataset.reditF, f.value]))")
        pg.fill('#dci-rules [data-redit=W001] [data-redit-f=phrases]', b0.get('phrases', '') + '\nStand-up Bass\nbass stand-up')
        pg.fill('#dci-rules [data-redit=W001] [data-redit-f=credit]', 'stand-up bass')
        pg.click('#dci-rules [data-redit-save]')
        H.settle(pg, 600)
        t1, t2 = pg.evaluate(TEST, 'Bass [Stand-Up]'), pg.evaluate(TEST, 'Bass [Upright]')
        b1 = pg.evaluate("""(() => { const w = document.getElementById('dci-rules'); return [(w.querySelector('[data-mchg=W001]') || {}).innerText || '',
          (w.querySelector('[data-rf=tables] tr[data-rid=W001] .dci-changed') || {}).textContent, JSON.parse(localStorage.getItem('dci-mapping-changes')).rules.W001]; })()""")
        print('B) Formular:', b0, '| Test:', t1[:160], '|', t2[:120], '| Änderung:', b1)
        results.append(b0 == {'phrases': 'upright bass\nbass upright', 'creditMode': 'text', 'credit': 'upright bass'}
                       and 'W001' in t1 and 'Role credit stand-up bass' in t1 and 'Role credit stand-up bass' in t2
                       and '+ stand-up bass | bass stand-up' in b1[0] and 'Role credit: “upright bass” → “stand-up bass”' in b1[0] and b1[1] == 'changed'
                       and b1[2]['set'] == {'phrases': ['upright bass', 'bass upright', 'stand-up bass', 'bass stand-up'], 'credit': 'stand-up bass'}
                       and b1[2]['was'] == {'phrases': ['upright bass', 'bass upright'], 'credit': 'upright bass'})
        # C) Q002
        ASK = "[...document.querySelectorAll('.dci-bass-ask[data-question=Q002] [data-act=instr-pick]')].map(x => x.dataset.instr)"
        c0 = pg.evaluate(ASK)
        pg.click('#dci-rules [data-redit-open=Q002]')
        H.settle(pg, 200)
        pg.fill('#dci-rules [data-redit=Q002] [data-redit-f=options]', 'electric guitar\nacoustic guitar\nguitar\nresonator guitar')
        pg.click('#dci-rules [data-redit-save]')
        H.settle(pg, 600)
        c1 = pg.evaluate(ASK)
        pg.click('#dci-rules [data-redit-open=Q002]')
        H.settle(pg, 200)
        pg.fill('#dci-rules [data-redit=Q002] [data-redit-f=base]', '')
        pg.click('#dci-rules [data-redit-save]')
        H.settle(pg, 300)
        c2 = pg.evaluate("(document.querySelector('#dci-rules [data-redit=Q002] .dci-redit-err') || {}).textContent || ''")
        pg.click('#dci-rules [data-redit-cancel]')
        H.settle(pg, 200)
        c3 = pg.evaluate("JSON.parse(localStorage.getItem('dci-mapping-changes')).rules.Q002")
        print('C) Frage vorher:', c0, '| nachher:', c1, '| leeres Wort:', c2, '| gespeichert:', c3)
        # ([3.97.0, Z-QGTR] guitar itself a choice too)
        # [3.142.0] (Z-INSTTOP) the answers with "guitar" first – the saved choices keep their order
        results.append(c0 == ['guitar', 'electric guitar', 'acoustic guitar'] and c1 == ['guitar', 'electric guitar', 'acoustic guitar', 'resonator guitar']
                       and c2.startswith('Q002: the field “base”') and c3['set'] == {'options': ['electric guitar', 'acoustic guitar', 'guitar', 'resonator guitar']})
        # D) Q003: chorus master out, creative direction up, a choice added
        pg.click('#dci-rules [data-redit-open=Q003]')
        H.settle(pg, 200)
        pg.click('#dci-rules [data-redit=Q003] [data-redit-odel="1"]')
        H.settle(pg, 150)
        pg.click('#dci-rules [data-redit=Q003] [data-redit-omove="1"][data-dir="-1"]')
        H.settle(pg, 150)
        pg.click('#dci-rules [data-redit=Q003] [data-redit-oadd]')
        H.settle(pg, 150)
        pg.fill('#dci-rules [data-redit=Q003] [data-redit-o="3"][data-redit-of=type]', 'vocal')
        pg.fill('#dci-rules [data-redit=Q003] [data-redit-o="3"][data-redit-of=instrument]', 'spoken vocals')
        pg.fill('#dci-rules [data-redit=Q003] [data-redit-o="3"][data-redit-of=label]', 'spoken words')
        pg.check('#dci-rules [data-redit=Q003] [data-redit-o="3"][data-redit-of=suggested]')
        pg.select_option('#dci-rules [data-redit=Q003] [data-redit-o="3"][data-redit-of=creditMode]', 'role')
        pg.click('#dci-rules [data-redit-save]')
        H.settle(pg, 600)
        d1 = pg.evaluate("""(() => { const r = document.querySelector('#dci-rules [data-rf=tables] tr[data-rid=Q003]'); return [r.children[3].textContent, JSON.parse(localStorage.getItem('dci-mapping-changes')).rules.Q003.set.options]; })()""")
        pg.click('#dci-rules [data-redit-open=Q003]')
        H.settle(pg, 200)
        pg.click('#dci-rules [data-redit=Q003] [data-redit-oadd]')
        H.settle(pg, 150)
        pg.click('#dci-rules [data-redit-save]')
        H.settle(pg, 300)
        d2 = pg.evaluate("(document.querySelector('#dci-rules [data-redit=Q003] .dci-redit-err') || {}).textContent || ''")
        pg.click('#dci-rules [data-redit-cancel]')
        H.settle(pg, 200)
        print('D) Tabelle:', d1[0], '| gespeichert:', d1[1], '| ohne Typ:', d2)
        # (3.39.6) creative direction on the release group (Q003; MusicBrainz has none on the release)
        results.append(d1[0] == 'creative direction (release_group) · conductor (recording) · miscellaneous support (task “director”) (recording) · spoken words (recording)'
                       and d1[1] == [{'type': 'creative direction', 'level': 'release_group'}, {'type': 'conductor', 'level': 'recording'},
                                     {'type': 'misc', 'level': 'recording', 'task': 'director', 'label': 'miscellaneous support (task “director”)'},
                                     {'type': 'vocal', 'level': 'recording', 'instrument': 'spoken vocals', 'label': 'spoken words', 'credit': True, 'suggested': True}]
                       and d2.startswith('Q003: the field “options”'))
        # E) export, import
        pg.select_option('#dci-rules [data-mio=what]', 'changes')
        H.settle(pg, 100)
        with pg.expect_download() as dl:
            pg.click('#dci-rules [data-mio-save]')
        ch = json.loads(open(dl.value.path(), encoding='utf-8').read())
        paste = {'format': 'mb-vibecode-credits-importer-mapping-changes', 'version': 2, 'script': H.VERSION, 'mapping': H.VERSION, 'own': [], 'off': [],
                 'rules': {'W002': {'set': {'note': 'x'}}, 'Q006': {'set': {'options': [{'type': 'instrument'}]}}, 'W004': {'set': {'credit': 'french horn'}, 'was': {'credit': ''}}},
                 'lists': {}}
        pg.click('#dci-rules .dci-mio-paste > summary')
        pg.fill('#dci-rules [data-mio=paste]', json.dumps(paste))
        pg.click('#dci-rules [data-mio-read]')
        H.settle(pg, 500)
        e1 = pg.evaluate("Object.fromEntries([...document.querySelectorAll('#dci-rules [data-rf=preview] li')].map(li => [li.dataset.mprev, [li.className.replace('dci-mprev-', ''), li.innerText.replace(/\\s+/g, ' ').trim()]]))")
        pg.click('#dci-rules [data-mimport-cancel]')
        H.settle(pg, 200)
        reg2 = json.loads(H.MAPPING_TEXT)
        for q in reg2['TYPE_QUESTIONS']:
            if q['id'] == 'Q005':
                q['options'] = list(reversed(q['options']))
            if q['id'] == 'Q007':
                q['note'] = 'another note'
        pg.fill('#dci-rules [data-mio=paste]', json.dumps(reg2))
        pg.click('#dci-rules [data-mio-read]')
        H.settle(pg, 500)
        e2 = pg.evaluate("Object.fromEntries([...document.querySelectorAll('#dci-rules [data-rf=preview] li')].map(li => [li.dataset.mprev, li.className.replace('dci-mprev-', '')]))")
        pg.click('#dci-rules [data-mimport-apply]')
        H.settle(pg, 600)
        e3 = pg.evaluate("JSON.parse(localStorage.getItem('dci-mapping-changes')).rules")
        print('E) Export:', sorted(ch['rules']), '| Vorschau:', e1, '| Register:', e2, '| danach:', sorted(e3), e3.get('Q005'))
        results.append(sorted(ch['rules']) == ['Q002', 'Q003', 'W001'] and e1.get('W002', [''])[0] == 'skipped' and 'cannot be changed' in e1['W002'][1]
                       and e1.get('Q006', [''])[0] == 'skipped' and 'wrong kind' in e1['Q006'][1] and e1.get('W004', [''])[0] == 'new' and '– → “french horn”' in e1['W004'][1]
                       and e2 == {'Q005': 'new'} and sorted(e3) == ['Q002', 'Q003', 'Q005', 'W001']
                       and e3['Q005']['set']['options'] == [{'type': 'lyricist', 'level': 'work'}, {'type': 'liner notes', 'level': 'release'}])
        # F) ↺ all
        pg.click('#dci-rules [data-mchg-resetall]')
        H.settle(pg, 700)
        f1 = [pg.evaluate("localStorage.getItem('dci-mapping-changes')"), pg.evaluate(TEST, 'Bass [Stand-Up]'), pg.evaluate(ASK)]
        print('F) ↺ alle:', f1[0], '|', f1[1][:100], '|', f1[2])
        results.append(f1[0] is None and 'W001' not in f1[1] and f1[2] == ['guitar', 'electric guitar', 'acoustic guitar'])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_wqnew():
    """Credits Importer 3.34.21: wording rules and questions of your own – "＋ New rule" (collected item 121b).
    A) "＋ New rule" at the wording rules: an empty form (a role credit as text); "fretless bass" / "bass fretless" with the
       credit "fretless bass" saved as W901 – the table has it first, marked "yours" ("your rule" as its note); "Bass
       [Fretless]" in the test field gets W901 and that credit; stored with your changes as { set, was: {}, add: wording }.
    B) "＋ New rule" at the questions: without instruments it is not saved (an error); "keys", credit "keys", "keyboard",
       "synthesizer", "piano" saved as Q901 – a pasted text "Key Man – keys" asks "keyboard · synthesizer · piano" (Q901;
       "keys" is no instrument of MusicBrainz: the row stays an instrument and asks); "piano" chosen – credited "keys".
    C) "Your changes" names both as "your rule"; the export of your changes holds W901 and Q901 with "add", the whole register
       has W901 first among the wording rules.
    D) Import (pasted): Q902 (a question of your own) is new in the preview and taken over; W903 with "add": "question" is
       skipped; a whole register with a wording rule W904 of its own takes it over.
    E) W901 deleted (asked first): gone from the table and the stored changes; "Bass [Fretless]" without it."""
    import json
    H.attr(9111, 'keyboard', 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        asked = []
        pg.on('dialog', lambda d: (asked.append(d.message), d.accept()))
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 1200)
        open_rules(pg)
        # A) a wording rule of your own
        pg.click('#dci-rules [data-redit-new=wording]')
        H.settle(pg, 200)
        a0 = pg.evaluate("Object.fromEntries([...document.querySelectorAll('#dci-rules [data-rnew=wording] [data-redit-f]')].map(f => [f.dataset.reditF, f.value]))")
        pg.fill('#dci-rules [data-rnew=wording] [data-redit-f=phrases]', 'Fretless Bass\nbass fretless')
        pg.fill('#dci-rules [data-rnew=wording] [data-redit-f=credit]', 'fretless bass')
        pg.click('#dci-rules [data-rnew=wording] [data-redit-save]')
        H.settle(pg, 600)
        a1 = pg.evaluate("""(() => { const w = document.getElementById('dci-rules'); const rows = [...w.querySelectorAll('[data-rsect=wording] tbody tr[data-rid]')];
          return [rows.map(r => r.dataset.rid)[0], (w.querySelector('[data-rsect=wording] tr[data-rid=W901] .dci-changed') || {}).textContent, (w.querySelector('[data-rsect=wording] tr[data-rid=W901]') || {}).innerText,
            JSON.parse(localStorage.getItem('dci-mapping-changes')).rules.W901]; })()""")
        t1 = pg.evaluate(TEST, 'Bass [Fretless]')
        print('A) Formular:', a0, '| Tabelle:', a1, '| Test:', t1[:160])
        results.append(a0 == {'phrases': '', 'creditMode': 'text', 'credit': ''} and a1[0] == 'W901' and a1[1] == 'yours' and 'your rule' in (a1[2] or '')
                       and a1[3] == {'set': {'phrases': ['fretless bass', 'bass fretless'], 'credit': 'fretless bass'}, 'was': {}, 'add': 'wording'}
                       and 'W901' in t1 and 'Role credit fretless bass' in t1)
        # B) a question of your own
        pg.click('#dci-rules [data-redit-new=question]')
        H.settle(pg, 200)
        pg.fill('#dci-rules [data-rnew=question] [data-redit-f=base]', 'keys')
        pg.fill('#dci-rules [data-rnew=question] [data-redit-f=credit]', 'keys')
        pg.click('#dci-rules [data-rnew=question] [data-redit-save]')
        H.settle(pg, 300)
        b0 = pg.evaluate("(document.querySelector('#dci-rules [data-rnew=question] .dci-redit-err') || {}).textContent || ''")
        pg.fill('#dci-rules [data-rnew=question] [data-redit-f=options]', 'keyboard\nsynthesizer\npiano')
        pg.click('#dci-rules [data-rnew=question] [data-redit-save]')
        H.settle(pg, 600)
        b1 = pg.evaluate("JSON.parse(localStorage.getItem('dci-mapping-changes')).rules.Q901")
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', 'Key Man – keys')
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.settle(pg, 1000)
        ASK = "[...document.querySelectorAll('.dci-bass-ask[data-question=Q901] [data-act=instr-pick]')].map(x => x.dataset.instr)"
        b2 = pg.evaluate(ASK)
        if b2:
            pg.locator('.dci-bass-ask[data-question=Q901] [data-act=instr-pick][data-instr=piano]').first.evaluate('b => b.click()')
            H.settle(pg, 400)
        b3 = pg.evaluate("""(() => { const tr = [...document.querySelectorAll('tr.dci-row')].find(t => t.querySelector('.dci-drole').dataset.raw.trim() === 'keys');
          return tr ? [(tr.querySelector('[data-f=type]').selectedOptions[0] || {}).text, tr.querySelector('[data-f=primary]').value, tr.querySelector('[data-f=role-credit]').value] : null; })()""")
        print('B) ohne Instrumente:', b0, '| gespeichert:', b1, '| Frage:', b2, '| piano:', b3)
        results.append(b0.startswith('Q901: the field “options”') and b1 == {'set': {'base': 'keys', 'credit': 'keys', 'options': ['keyboard', 'synthesizer', 'piano']}, 'was': {}, 'add': 'question'}
                       and b2 == ['keyboard', 'synthesizer', 'piano'] and b3 == ['instrument', 'piano', 'keys'])
        # C) your changes, export
        open_rules(pg) if not pg.locator('#dci-rules [data-rsect=roles]').count() else None
        c0 = pg.evaluate("[...document.querySelectorAll('#dci-rules [data-mchg]')].map(li => [li.dataset.mchg, li.innerText.replace(/\\s+/g, ' ').trim()])")
        pg.select_option('#dci-rules [data-mio=what]', 'changes')
        H.settle(pg, 100)
        with pg.expect_download() as dl:
            pg.click('#dci-rules [data-mio-save]')
        ch = json.loads(open(dl.value.path(), encoding='utf-8').read())
        pg.select_option('#dci-rules [data-mio=what]', 'register')
        H.settle(pg, 100)
        with pg.expect_download() as dl2:
            pg.click('#dci-rules [data-mio-save]')
        reg = json.loads(open(dl2.value.path(), encoding='utf-8').read())
        print('C) Änderungen:', c0, '| Export:', {k: v.get('add') for k, v in ch['rules'].items()}, '| Register:', [r['id'] for r in reg['WORDING_RULES']][:3], [q['id'] for q in reg['QUESTION_RULES']][:2])
        results.append(dict(c0).get('W901', '').startswith('W901 your rule') and dict(c0).get('Q901', '').startswith('Q901 your rule')
                       and {k: v.get('add') for k, v in ch['rules'].items()} == {'W901': 'wording', 'Q901': 'question'}
                       and [r['id'] for r in reg['WORDING_RULES']][:2] == ['W901', 'W001'] and [q['id'] for q in reg['QUESTION_RULES']][0] == 'Q901')
        # D) import
        paste = {'format': 'mb-vibecode-credits-importer-mapping-changes', 'version': 2, 'script': H.VERSION, 'mapping': H.VERSION, 'own': [], 'off': [], 'lists': {},
                 'rules': {'Q902': {'set': {'base': 'perc', 'credit': 'perc', 'options': ['percussion', 'drums (drum set)']}, 'add': 'question'},
                           'W903': {'set': {'phrases': ['x y'], 'credit': 'x'}, 'add': 'question'}}}
        pg.click('#dci-rules .dci-mio-paste > summary')
        pg.fill('#dci-rules [data-mio=paste]', json.dumps(paste))
        pg.click('#dci-rules [data-mio-read]')
        H.settle(pg, 500)
        d0 = pg.evaluate("Object.fromEntries([...document.querySelectorAll('#dci-rules [data-rf=preview] li')].map(li => [li.dataset.mprev, li.className.replace('dci-mprev-', '')]))")
        pg.click('#dci-rules [data-mimport-apply]')
        H.settle(pg, 600)
        reg['WORDING_RULES'].insert(0, {'id': 'W904', 'phrases': ['piccolo bass'], 'credit': 'piccolo bass', 'note': ''})
        pg.fill('#dci-rules [data-mio=paste]', json.dumps(reg))
        pg.click('#dci-rules [data-mio-read]')
        H.settle(pg, 500)
        d1 = pg.evaluate("Object.fromEntries([...document.querySelectorAll('#dci-rules [data-rf=preview] li')].map(li => [li.dataset.mprev, li.className.replace('dci-mprev-', '')]))")
        pg.click('#dci-rules [data-mimport-apply]')
        H.settle(pg, 600)
        d2 = pg.evaluate("Object.fromEntries(Object.entries(JSON.parse(localStorage.getItem('dci-mapping-changes')).rules).map(([k, v]) => [k, v.add || '']))")
        print('D) Vorschau:', d0, '| Register:', d1, '| gespeichert:', d2)
        results.append(d0 == {'Q902': 'new', 'W903': 'skipped'} and d1 == {'W904': 'new'} and d2 == {'W901': 'wording', 'Q901': 'question', 'Q902': 'question', 'W904': 'wording'})
        # E) W901 deleted
        pg.click('#dci-rules [data-mchg=W901] [data-mchg-reset]')
        H.settle(pg, 600)
        e0 = [pg.evaluate("!!document.querySelector('#dci-rules [data-rsect=wording] tr[data-rid=W901]')"),
              'W901' in pg.evaluate("JSON.parse(localStorage.getItem('dci-mapping-changes')).rules"), pg.evaluate(TEST, 'Bass [Fretless]')]
        print('E) gelöscht:', e0[:2], '| gefragt:', asked[-1:], '| Test:', e0[2][:120])
        results.append(e0[:2] == [False, False] and asked and 'Really delete your rule W901' in asked[-1] and 'W901' not in e0[2])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_mappingio():
    """Credits Importer 3.33.1: export and import of the register (collected item E7).
    A) Export "the whole register" without changes is the mapping file, byte for byte (a pull request shows only what changed);
       with a change only the line of that rule differs.
    B) Export "my changes": format mb-vibecode-credits-importer-mapping-changes, version 2, the script's and the file's version,
       own rules, switches, the changed rule; "Copy" puts the same into the clipboard.
    C) Import of pasted text: a preview – a rule new with its fields before → after and its roles mapped before → after, a list
       (+ a word), an own rule, a switch; skipped: an unknown id, a rule with code, a wrong pattern; a conflict (the built-in
       rule differed at the export). Nothing is taken over before "Take over".
    D) "Take over" (merge): the changes are there; the conflict is marked in "Your changes" until "Keep mine".
    E) An old rules file (mb-x-vibecode-rules, version 1) through the file chooser: its own rule; dropped onto the window: the
       preview too.
    F) "Replace my changes" with a whole register (one rule changed, one list that cannot be changed here – skipped): only that
       rule stays, own rules and switches stay."""
    import json
    import os
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        ctx.grant_permissions(['clipboard-read', 'clipboard-write'], origin='https://musicbrainz.org')
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 1200)
        open_rules(pg)
        mapping_file = H.MAPPING_TEXT

        def export(what):
            pg.select_option('#dci-rules [data-mio=what]', what)
            H.settle(pg, 100)
            with pg.expect_download() as dl:
                pg.click('#dci-rules [data-mio-save]')
            d = dl.value
            return d.suggested_filename, open(d.path(), encoding='utf-8').read()

        name0, reg0 = export('register')
        # one change: R071's level (✎)
        pg.click('#dci-rules [data-redit-open=R071]')
        H.settle(pg, 150)
        pg.select_option('#dci-rules [data-redit-f=level]', 'recording')
        pg.click('#dci-rules [data-redit-save]')
        H.settle(pg, 500)
        name1, reg1 = export('register')
        diff = [(x, y) for x, y in zip(mapping_file.split('\n'), reg1.split('\n')) if x != y]
        if reg0 != mapping_file:  # what differs, to find it
            print('   anders:', [(x[:90], y[:90]) for x, y in zip(mapping_file.split('\n'), reg0.split('\n')) if x != y][:4], len(mapping_file.split('\n')), len(reg0.split('\n')))
        print('A) Datei:', name0, reg0 == mapping_file, '| mit Änderung:', name1, len(diff), diff[0][1][:80] if diff else '')
        results.append(name0 == 'mb-vibecode-credits-importer-mapping.json' and reg0 == mapping_file and len(diff) == 1 and '"id":"R071"' in diff[0][1]
                       and '"level":"recording"' in diff[0][1] and len(reg1.split('\n')) == len(mapping_file.split('\n')))
        name2, ch = export('changes')
        chd = json.loads(ch)
        pg.click('#dci-rules [data-mio-copy]')
        H.settle(pg, 400)
        clip = pg.evaluate("navigator.clipboard.readText()")
        status = pg.evaluate("document.querySelector('#dci-rules [data-rf=mio-status]').textContent")
        print('B)', name2, {k: chd[k] for k in ('format', 'version', 'script', 'mapping')}, chd['rules'], '| Zwischenablage gleich:', json.loads(clip)['rules'] == chd['rules'], status)
        results.append(name2 == 'mb-vibecode-credits-importer-mapping-changes.json' and chd['format'] == 'mb-vibecode-credits-importer-mapping-changes' and chd['version'] == 2
                       and chd['script'] == H.VERSION and chd['mapping'] == H.VERSION and chd['rules'] == {'R071': {'set': {'level': 'recording'}, 'was': {'level': 'release'}}}
                       and chd['own'] == [] and isinstance(chd['off'], list) and json.loads(clip)['rules'] == chd['rules'] and status == 'Copied to the clipboard')
        # C) a file made by hand, pasted
        paste = {'format': 'mb-vibecode-credits-importer-mapping-changes', 'version': 2, 'script': '3.33.9', 'mapping': '3.33.9',
                 'own': [{'id': 'U001', 'kind': 'role', 'on': True, 'discogs': 'gizmo', 'details': '', 'detailsMode': 'any', 'type': 'instrument', 'level': 'recording', 'instrument': 'theremin', 'credit': ''},
                         # (3.43.4, full review P5) a rule with values the editor never allows (level "foo", on "false" as a string): not imported
                         {'id': 'U002', 'kind': 'role', 'on': 'false', 'discogs': 'thing', 'type': 'producer', 'level': 'foo'}],
                 'off': ['S007'],
                 'rules': {'R070': {'set': {'credit': 'cover painting'}, 'was': {'credit': 'cover art'}},
                           'C023': {'set': {'place': ['recorded at', 'engineered at'], 'level': 'release'}, 'was': {'level': 'work'}},
                           'R999': {'set': {'level': 'release'}}, 'R031': {'set': {'level': 'release'}}, 'C003': {'set': {'re': {'$re': '^(licensed', '$flags': ''}}}},
                 'lists': {'T002': {'add': ['zither'], 'remove': []}, 'T099': {'add': ['x']}}}
        pg.click('#dci-rules .dci-mio-paste > summary')
        pg.fill('#dci-rules [data-mio=paste]', json.dumps(paste))
        pg.click('#dci-rules [data-mio-read]')
        H.settle(pg, 500)
        prev = pg.evaluate("Object.fromEntries([...document.querySelectorAll('#dci-rules [data-rf=preview] li')].map(li => [li.dataset.mprev, [li.className.replace('dci-mprev-', ''), li.innerText.replace(/\\s+/g, ' ').trim()]]))")
        stored = pg.evaluate("Object.keys(JSON.parse(localStorage.getItem('dci-mapping-changes')).rules)")
        print('C) Vorschau:')
        for k, v in prev.items():
            print('  ', k, v)
        ok_c = (prev.get('R070', [''])[0] == 'new' and '“cover art” → “cover painting”' in prev['R070'][1] and 'cover art:' in prev['R070'][1]
                and prev.get('C023', [''])[0] == 'new' and 'Types for places recorded at → recorded at, engineered at' in prev['C023'][1] and '⚠' in prev['C023'][1]
                and prev.get('T002', [''])[0] == 'changed' and '+ zither' in prev['T002'][1] and prev.get('U001', [''])[0] == 'new' and prev.get('S007', [''])[0] == 'off'
                and prev.get('R999', [''])[0] == 'skipped' and 'not in the mapping file' in prev['R999'][1] and prev.get('R031', [''])[0] == 'skipped' and 'code' in prev['R031'][1]
                and prev.get('C003', [''])[0] == 'skipped' and 'pattern cannot be used' in prev['C003'][1] and prev.get('T099', [''])[0] == 'skipped' and stored == ['R071']
                and 'U002' not in prev)
        results.append(ok_c)
        pg.click('#dci-rules [data-mimport-apply]')
        H.settle(pg, 700)
        d = pg.evaluate("""(() => { const st = JSON.parse(localStorage.getItem('dci-mapping-changes')); const w = document.getElementById('dci-rules');
          return [Object.keys(st.rules).sort(), st.lists, JSON.parse(localStorage.getItem('dci-user-rules')).map(u => u.id + ' ' + u.discogs), JSON.parse(localStorage.getItem('dci-rules-off')),
            [...w.querySelectorAll('[data-rf=changes] li.dci-mchg-conflict')].map(li => li.dataset.mchg), (w.querySelector('[data-rf=tables] tr[data-rid=C023] .dci-changed') || {}).textContent]; })()""")
        pg.click('#dci-rules [data-mchg=C023] [data-mchg-keep]')
        H.settle(pg, 300)
        d2 = pg.evaluate("[...document.querySelectorAll('#dci-rules [data-rf=changes] li.dci-mchg-conflict')].length")
        print('D) übernommen:', d, '| nach „Keep mine“:', d2)
        results.append(d[0] == ['C023', 'R070', 'R071'] and d[1] == {'T002': {'add': ['zither'], 'remove': []}} and d[2] == ['U001 gizmo'] and 'S007' in d[3]
                       and d[4] == ['C023'] and d[5] == 'changed · ⚠' and d2 == 0)
        # E) an old rules file: chosen, and dropped onto the window
        old = {'format': 'mb-x-vibecode-rules', 'version': 1, 'rules': [{'id': 'U001', 'kind': 'instrument', 'on': True, 'discogs': 'gtr', 'instrument': 'guitar'}], 'off': ['S031']}
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '__old_rules.json')
        with open(path, 'w') as fh:
            json.dump(old, fh)
        pg.set_input_files('#dci-rules [data-rules-import]', path)
        H.settle(pg, 600)
        e1 = pg.evaluate("Object.fromEntries([...document.querySelectorAll('#dci-rules [data-rf=preview] li')].map(li => [li.dataset.mprev, li.className.replace('dci-mprev-', '')]))")
        e1k = pg.evaluate("document.querySelector('#dci-rules [data-rf=preview] p').textContent")
        pg.click('#dci-rules [data-mimport-cancel]')
        H.settle(pg, 200)
        dt = pg.evaluate_handle("(t) => { const d = new DataTransfer(); d.items.add(new File([t], 'drop.json', { type: 'application/json' })); return d; }", json.dumps(old))
        pg.dispatch_event('#dci-rules', 'dragover', {'dataTransfer': dt})
        pg.dispatch_event('#dci-rules', 'drop', {'dataTransfer': dt})
        H.settle(pg, 600)
        e2 = pg.evaluate("document.querySelector('#dci-rules [data-rf=preview] strong').textContent")
        pg.click('#dci-rules [data-mimport-apply]')
        H.settle(pg, 600)
        e3 = pg.evaluate("JSON.parse(localStorage.getItem('dci-user-rules')).map(u => u.id + ' ' + u.discogs)")
        os.remove(path)
        print('E) alte Datei:', e1, e1k, '| gezogen:', e2, '| eigene Regeln:', e3)
        results.append(e1 == {'U002': 'new', 'S031': 'off'} and 'older version' in e1k and e2 == 'Preview of the import: drop.json' and e3 == ['U001 gizmo', 'U002 gtr'])
        # F) a whole register replacing my changes of built-in rules
        reg = json.loads(mapping_file)
        for r in reg['ROLE_RULE_DATA']:
            if r['id'] == 'R002':
                r['level'] = 'release'
        reg['TEXT_ABBREV'] = {'$re': 'etc', '$flags': ''}
        pg.fill('#dci-rules [data-mio=paste]', json.dumps(reg))
        pg.click('#dci-rules [data-mio-read]')
        H.settle(pg, 500)
        pg.check('#dci-rules [data-mimport-mode][value=replace]')
        H.settle(pg, 400)
        f1 = pg.evaluate("Object.fromEntries([...document.querySelectorAll('#dci-rules [data-rf=preview] li')].map(li => [li.dataset.mprev, li.className.replace('dci-mprev-', '')]))")
        pg.click('#dci-rules [data-mimport-apply]')
        H.settle(pg, 600)
        f2 = pg.evaluate("[Object.keys(JSON.parse(localStorage.getItem('dci-mapping-changes')).rules), JSON.parse(localStorage.getItem('dci-mapping-changes')).lists, JSON.parse(localStorage.getItem('dci-user-rules')).length, JSON.parse(localStorage.getItem('dci-rules-off')).includes('S007')]")
        print('F) Vorschau:', f1, '| danach:', f2)
        results.append(f1 == {'R002': 'new', 'C023': 'removed', 'R070': 'removed', 'R071': 'removed', 'T002': 'changed', 'TEXT_ABBREV': 'skipped'}
                       and f2 == [['R002'], {}, 2, True])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_mappingconflict():
    """Credits Importer 3.33.1: your changes after an update of the mapping file (collected item E7).
    A) A stored change whose built-in value was different (as after an update): the log warns at the start, the rule is marked
       "changed · ⚠", "Your changes" names the built-in value then and now, with "Keep mine" and "Discard".
    B) A change of a rule that is no longer in the file: "no longer in the mapping file", only "Discard".
    C) "Discard" (asked first): the change goes, the built-in rule applies.
    D) ⚙ Settings → reset with "own rules" ticked also resets your changes of built-in rules (the text names them)."""
    import json
    results = []
    stored = {'rules': {'R071': {'set': {'credit': 'photos'}, 'was': {'credit': 'photo credit'}}, 'R998': {'set': {'level': 'release'}, 'was': {'level': 'recording'}}},
              'lists': {}, 'base': '3.33.0'}
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        ctx.add_init_script("if (!sessionStorage.getItem('t-preset')) { localStorage.setItem('dci-mapping-changes', %s); sessionStorage.setItem('t-preset', '1'); }" % json.dumps(json.dumps(stored)))
        pg, errs = H.open_mb_edit(ctx, companion=False)
        asked = []
        pg.on('dialog', lambda d: (asked.append(d.message), d.accept()))
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 1200)
        logw = pg.evaluate("[...document.querySelectorAll('#dci-log li.dci-log-warn')].map(li => li.textContent).filter(t => /changed since your change/.test(t))")
        open_rules(pg)
        a = pg.evaluate("""(() => { const w = document.getElementById('dci-rules');
          return [(w.querySelector('[data-rf=tables] tr[data-rid=R071] .dci-changed') || {}).textContent, w.querySelector('[data-mchg=R071]').innerText.replace(/\\s+/g, ' '),
            !!w.querySelector('[data-mchg=R071] [data-mchg-keep]'), w.querySelector('[data-mchg=R998]').innerText.replace(/\\s+/g, ' '), !!w.querySelector('[data-mchg=R998] [data-mchg-keep]')]; })()""")
        print('A) Log:', logw, '| R071:', a[:3], '| B) R998:', a[3:])
        results.append(len(logw) == 1 and 'R071, R998' in logw[0] and a[0] == 'changed · ⚠' and 'Role credit “photo credit” → –' in a[1] and 'Keep mine' in a[1] and 'Discard' in a[1] and a[2])
        results.append('no longer in the mapping file' in a[3] and not a[4])
        pg.click('#dci-rules [data-mchg=R071] [data-mchg-reset]')
        H.settle(pg, 500)
        c = [pg.evaluate("Object.keys(JSON.parse(localStorage.getItem('dci-mapping-changes')).rules)"), pg.evaluate(ROW, 'Photography By'), asked]
        print('C) verworfen:', c)
        results.append(c[0] == ['R998'] and c[1] and c[1][1] == '' and len(c[2]) == 1)
        H.open_reset(pg)
        H.settle(pg, 200)
        label = pg.evaluate("document.querySelector('[data-f=reset-rules]').closest('label').textContent.trim()")
        pg.check('[data-f=reset-rules]')
        pg.click('[data-act=reset-do]')
        H.settle(pg, 2000)
        dd = pg.evaluate("localStorage.getItem('dci-mapping-changes')")
        print('D) Text:', label, '| danach:', dd)
        results.append('your changes of built-in rules (1)' in label and dd is None)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_regionlist():
    """Credits Importer 3.40.8 (review of block BA, Z-RG): T059 – regions with the area they lie in – also with a region alone.
    A) A file of my changes with words for T059 (as written until 3.40.4): "Gulf Coast" (new) and "West Coast" (built in with
       United States): not skipped; taken over – ✎ T059 shows "Gulf Coast" alone and "West Coast = United States" (the word kept
       the area of the file).
    B) ✎ T059: "Lake Region" and "Delta =" added – saved without an error, both without an area; the hint of the field names
       regions and areas (not abbreviations).
    C) A whole register of 3.40.4 (T059 its three words): T059 not skipped and no change (the words are the regions of the file)."""
    import json
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 1200)
        open_rules(pg)
        PREV = "Object.fromEntries([...document.querySelectorAll('#dci-rules [data-rf=preview] li')].map(li => [li.dataset.mprev, [li.className.replace('dci-mprev-', ''), li.innerText.replace(/\\s+/g, ' ').trim()]]))"
        paste = {'format': 'mb-vibecode-credits-importer-mapping-changes', 'version': 2, 'script': '3.40.4', 'mapping': '3.40.4', 'own': [], 'off': [], 'rules': {},
                 'lists': {'T059': {'add': ['Gulf Coast', 'West Coast'], 'remove': []}}}
        pg.click('#dci-rules .dci-mio-paste > summary')
        pg.fill('#dci-rules [data-mio=paste]', json.dumps(paste))
        pg.click('#dci-rules [data-mio-read]')
        H.settle(pg, 500)
        a0 = pg.evaluate(PREV)
        pg.click('#dci-rules [data-mimport-apply]')
        H.settle(pg, 700)
        pg.click('#dci-rules [data-ledit-open=T059]')
        H.settle(pg, 200)
        text = pg.input_value('#dci-rules [data-ledit-text]')
        lines = text.split('\n')
        print('A) Vorschau:', a0.get('T059'), '| ✎ T059:', lines)
        results.append(a0.get('T059', [''])[0] == 'changed' and 'Gulf Coast' in lines and 'West Coast = United States' in lines and 'Pacific Coast = United States' in lines)
        hint = pg.evaluate("document.querySelector('#dci-rules [data-ledit=T059] .dci-sub').textContent")
        pg.fill('#dci-rules [data-ledit-text]', text + '\nLake Region\nDelta =')
        pg.click('#dci-rules [data-ledit-save]')
        H.settle(pg, 500)
        err = pg.evaluate("(e => e ? e.textContent : '')(document.querySelector('#dci-rules .dci-redit-err'))")
        stored = pg.evaluate("JSON.parse(localStorage.getItem('dci-mapping-changes')).lists.T059")
        print('B) Hinweis:', hint, '| Fehler:', repr(err), '| gespeichert:', stored)
        adds = [x if isinstance(x, list) else [x, ''] for x in (stored or {}).get('add', [])]
        results.append(not err and ['Lake Region', ''] in adds and ['Delta', ''] in adds and 'region = the area it lies in' in hint and 'abbreviation' not in hint)
        # C) a whole register of 3.40.4
        reg = json.loads(H.MAPPING_TEXT)
        reg['TEXT_REGIONS'] = [x[0] for x in reg['TEXT_REGIONS']]
        pg.fill('#dci-rules [data-mio=paste]', json.dumps(reg))
        pg.click('#dci-rules [data-mio-read]')
        H.settle(pg, 500)
        c0 = pg.evaluate(PREV)
        print('C) ganzes Register 3.40.4:', c0)
        results.append('T059' not in c0)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_review43():
    """Credits Importer 3.43.2 (full review, package P3 – flow and state).
    A) The levels of the rows (a producer named for tracks on the recordings, creative direction, an arranger) stay through a rule
       switched in "Mapping rules" (S007 off and on). 3.43.2 keeps a level the import flow chose (`levelImport`) and a credit switched
       off at the source (`srcOff`, about/notes text) through the remap – those paths need the companion or Bandcamp (code read).
    B) "Remember changes … per release" on: an artist MusicBrainz does not have ("New Group", Discogs 3030) created in the form – the
       entry shows the new artist; after a reload (the same import, remembered) it still does (until 3.43.1 the creation was not stored:
       the entry was "missing" again).
    C) A Discogs series ("Test Series"): one "part of" row after the reload too (until 3.43.1 the remembered rows added one more)."""
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    LEVEL = """(n) => { const g = [...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === n);
  const lv = g && g.querySelector('tr.dci-row [data-act=level][aria-pressed=true]'); return lv ? lv.dataset.level : null; }"""
    GROUP = "(n) => { const g = [...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === n); return g ? [g.className, (g.querySelector('.dci-gname a') || {}).href || '', g.querySelectorAll('tr.dci-row').length] : null; }"
    dg = H.discogs_release()
    dg['extraartists'] = [dict(x, tracks='1') if x['name'] == 'Bob Producer' else x for x in dg['extraartists']] + [
        {'name': 'New Group', 'anv': '', 'role': 'Mixed By', 'tracks': '', 'id': 3030, 'join': ''},
        # creative direction named for a track: recording (meant for the release group); an arranger next to writing credits: work (S006)
        {'name': 'Photo Guy', 'anv': '', 'role': 'Creative Director', 'tracks': '1', 'id': 3006, 'join': ''},
        {'name': 'Bass Man', 'anv': '', 'role': 'Arranged By', 'tracks': '', 'id': 3001, 'join': ''}]
    dg['series'] = [{'name': 'Test Series', 'id': 601, 'catno': 'Vol. 3'}]
    H.DG_API[f'/releases/{H.DISCOGS_ID}'] = dg
    H.DG_API['/artists/3030'] = {'id': 3030, 'name': 'New Group', 'aliases': [], 'urls': [], 'members': []}
    NEW = H.uid('dddddddd', 3430)
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, f"{LOGS}.some(x => /Import complete/.test(x))", 90)
        H.settle(pg, 1500)
        LEVELS = f"[({LEVEL})('Bob Producer'), ({LEVEL})('Photo Guy'), ({LEVEL})('Bass Man')]"
        a0 = pg.evaluate(LEVELS)
        pg.click('.dci-head [data-act=rules]'); H.settle(pg, 300)
        pg.click('#dci-rules [data-rf=quick] [data-qs-toggle=S007]'); H.settle(pg, 600)
        a1 = pg.evaluate(LEVELS)
        pg.click('#dci-rules [data-rf=quick] [data-qs-toggle=S007]'); H.settle(pg, 600)
        a2 = pg.evaluate(LEVELS)
        pg.click('#dci-rules [data-rules-close]'); H.settle(pg, 200)
        print('A) Produzent, Creative Director (Track 1), Arrangeur:', a0, '| S007 aus:', a1, '| an:', a2)
        # (the levels the import gave stay through the switch – with this mapping the producer is on the recordings by its rule
        # C036 already; the guard of 3.43.2 is for levels the import flow chooses, `levelImport`, and credits switched off)
        results.append(a0 == ['recording', 'release', 'recording'] and a1 == a0 and a2 == a0)
        # B) the new artist created in the form (the frame lands on the artist's page)
        g0 = pg.evaluate(GROUP, 'New Group')
        pg.click(f'section[data-group="{g0 and pg.evaluate("(n) => [...document.querySelectorAll(\'section.dci-group\')].find(s => s.querySelector(\'.dci-gname strong\').textContent.trim() === n).dataset.group", "New Group")}"] [data-act=artist-create]')
        H.settle(pg, 800)
        H.ARTISTS[3030] = (NEW, 'New Group')
        pg.evaluate(f"document.querySelector('[data-el=sub-frame]').src = 'https://musicbrainz.org/artist/{NEW}'")
        H.wait_for(pg, f"({GROUP})('New Group') && ({GROUP})('New Group')[0].includes('dci-st-created')", 20)
        H.settle(pg, 2500)
        b1 = pg.evaluate(GROUP, 'New Group')
        c1 = pg.evaluate(GROUP, 'Test Series')
        pg.reload(); pg.add_script_tag(content=H.MAIN)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, f"{LOGS}.some(x => /Import complete/.test(x))", 90)
        H.settle(pg, 2500)
        # ([3.265.0] since 3.264.0 the series and labels are read at the pace of the other requests to Discogs (2.5 s each): what is
        # remembered of them comes a little later – waited for, up to 20 s)
        try:
            H.wait_for(pg, f"!!({GROUP})('Test Series') && !!({GROUP})('New Group') && ({GROUP})('New Group')[0].includes('dci-st-created')", 20)
        except Exception:
            pass
        b2 = pg.evaluate(GROUP, 'New Group')
        c2 = pg.evaluate(GROUP, 'Test Series')
        print('B) angelegt:', b1, '| nach Neuladen:', b2)
        results.append(b1 and 'dci-st-created' in b1[0] and b2 and 'dci-st-created' in b2[0])
        print('C) Serie:', c1, '| nach Neuladen:', c2, '| Fehler:', errs)
        results.append(c1 and c1[2] == 1 and c2 and c2[2] == 1 and not errs)
        H.ARTISTS.pop(3030, None)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_filter3161():
    """Credits Importer 3.161.0 (collected item Z-SETSEARCH): the filter at the top of "Mapping rules".
    A) The field stands above the quick switches. "S287": one rule left ("1 of n rules"), the sections without a hit gone, no quick switch.
    B) "drums": of the quick switches S245 ("Drums credited “drums”") and (3.222.0) S339 (its tooltip names drums and percussion), their groups;
       rules that name drums stay.
    C) Two words ("vinyl mastering"): only rules with both. Emptied: every row, section and quick switch is there again, the count gone.
    D) A click on the id of a quick switch while a filter hides its rule: the filter is cleared and the rule shown."""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        pg.locator('[data-act=rules]').first.click()
        pg.wait_for_selector('#dci-rules [data-rf=tables] tbody tr', timeout=20000)
        INFO = """(() => { const r = document.getElementById('dci-rules'); const vis = (e) => !e.hidden && !e.closest('[hidden]');
          return { rows: [...r.querySelectorAll('[data-rf=tables] tbody tr:not(.dci-redit-row)')].filter(vis).map(t => t.dataset.rid || ''),
            sects: [...r.querySelectorAll('[data-rf=tables] section[data-rsect]')].filter(vis).length,
            quick: [...r.querySelectorAll('[data-rf=quick] .dci-qbtn-wrap')].filter(vis).map(w => w.querySelector('[data-qs-toggle]').dataset.qsToggle),
            groups: [...r.querySelectorAll('[data-rf=quick] .dci-quick-group')].filter(vis).length,
            count: r.querySelector('[data-rf=search-count]').textContent,
            above: !!(r.querySelector('[data-rf=search]').compareDocumentPosition(r.querySelector('[data-rf=quick]')) & Node.DOCUMENT_POSITION_FOLLOWING) }; })()"""
        all0 = pg.evaluate(INFO)

        def filt(q):
            pg.fill('#dci-rules [data-rf=search]', q)
            H.settle(pg, 200)
            return pg.evaluate(INFO)
        a = filt('S287')
        print('A)', len(all0['rows']), all0['sects'], len(all0['quick']), '→', a)
        results.append(all0['above'] and len(all0['rows']) > 300 and a['rows'] == ['S287'] and a['sects'] == 1 and a['quick'] == [] and a['groups'] == 0
                       and a['count'] == f"1 of {len(all0['rows'])} rules")
        bq = filt('drums')
        print('B)', bq['quick'], bq['groups'], len(bq['rows']))
        # ((3.222.0, S490) "Instruments → release level" names drums in its tooltip too)
        results.append(bq['quick'] == ['S339', 'S245'] and bq['groups'] == 2 and 'S245' in bq['rows'] and 0 < len(bq['rows']) < len(all0['rows']))
        c = filt('vinyl mastering')
        c0 = filt('')
        print('C)', c['rows'][:8], '| leer:', len(c0['rows']), c0['sects'], len(c0['quick']), repr(c0['count']))
        results.append(0 < len(c['rows']) < 30 and c0['rows'] == all0['rows'] and c0['sects'] == all0['sects'] and c0['quick'] == all0['quick'] and c0['count'] == '')
        filt('S287')
        pg.fill('#dci-rules [data-rf=search]', 'xyzzy-nothing')
        H.settle(pg, 150)
        pg.evaluate("document.querySelectorAll('#dci-rules [data-rf=quick] .dci-qbtn-wrap').forEach(w => { w.hidden = false; w.closest('.dci-quick-group').hidden = false; })")
        idbtn = pg.locator('#dci-rules [data-rf=quick] [data-qs-id=S245], #dci-rules [data-rf=quick] [data-rule-go=S245], #dci-rules [data-rf=quick] .dci-qid').first
        if idbtn.count():
            idbtn.click()
            H.settle(pg, 300)
        d = pg.evaluate("[document.querySelector('#dci-rules [data-rf=search]').value, !!document.querySelector('#dci-rules tr.dci-rule-hit')]")
        print('D)', d)
        results.append(d == ['', True])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_needs3162():
    """Credits Importer 3.162.0 (proposal F-S045DEP): a quick switch that acts only while another rule is on.
    A) S160 off (the default): the switch S045 carries the tag "needs S160" and its tooltip says why.
    B) S045 off, then on again: S160 is switched on with it; the tag is gone."""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        pg.locator('[data-act=rules]').first.click()
        pg.wait_for_selector('#dci-rules [data-rf=quick] [data-qs-toggle=S045]', timeout=20000)
        INFO = """(() => { const q = (id) => document.querySelector(`#dci-rules [data-qs-toggle=${id}]`);
          return { s045: q('S045').getAttribute('aria-pressed'), s160: q('S160').getAttribute('aria-pressed'),
            tag: (q('S045').querySelector('.dci-qneeds-tag') || {}).textContent || '', title: q('S045').title.split('\\n').pop() }; })()"""
        a = pg.evaluate(INFO)
        print('A)', a)
        results.append(a['s160'] == 'false' and a['tag'] == 'needs S160' and 'S160' in a['title'] and 'switches S160 on too' in a['title'])
        if a['s045'] == 'true':
            pg.click('#dci-rules [data-qs-toggle=S045]')
            H.settle(pg, 300)
        off = pg.evaluate(INFO)
        pg.click('#dci-rules [data-qs-toggle=S045]')
        H.settle(pg, 300)
        on = pg.evaluate(INFO)
        print('B)', off, '→', on)
        results.append(off['s045'] == 'false' and off['s160'] == 'false' and on['s045'] == 'true' and on['s160'] == 'true' and on['tag'] == '')
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_qsticks3218():
    """Credits Importer 3.218.0 (collected item Z-QSTICKS): the ticks of a quick switch ("Read from titles": permanent, dates, lineup,
    composers, release title, MusicBrainz's titles too; "Days → release level": permanent, date groups).
    A) Each column of ticks: the boxes one below the other at the same place, each text left-aligned right beside its box, on one line.
    B) The ticks of the switch itself tinted apart from "permanent" (another background).
    C) The headings of the groups ("Dates", "Instruments and performers" …) not against the box's edge: a space at their left."""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 800)
        pg.click('.dci-head [data-act=rules]')
        H.settle(pg, 500)
        got = pg.evaluate("""[...document.querySelectorAll('#dci-rules .dci-qticks')].map(q => [...q.querySelectorAll('label')].map(l => {
          const i = l.querySelector('input').getBoundingClientRect(), s = l.querySelector('span').getBoundingClientRect();
          return { x: Math.round(i.left), gap: Math.round(s.left - i.right), lines: Math.round(s.height / parseFloat(getComputedStyle(l.querySelector('span')).lineHeight || 14)),
            align: getComputedStyle(l.querySelector('span')).textAlign, bg: getComputedStyle(l).backgroundColor, sub: l.classList.contains('dci-qsub') }; }))""")
        heads = pg.evaluate("[...document.querySelectorAll('#dci-rules .dci-quick-gh')].map(h => parseFloat(getComputedStyle(h).paddingLeft))")
        for g in got:
            print('A)', [(x['x'], x['gap'], x['align'], x['sub'], x['bg']) for x in g])
        results.append(len(got) >= 2 and all(len({x['x'] for x in g}) == 1 and all(0 <= x['gap'] <= 8 and x['align'] in ('left', 'start') for x in g) for g in got))
        results.append(all({x['bg'] for x in g if x['sub']} and not ({x['bg'] for x in g if x['sub']} & {x['bg'] for x in g if not x['sub']}) for g in got))
        print('C)', heads)
        results.append(bool(heads) and all(h >= 6 for h in heads))
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_quickall3278():
    """Credits Importer 3.278.0 (proposal F-K10ALL of review run 4): every quick switch of "Mapping rules", one after another – the tests
    before named six of the 23.
    A) Node: each switch of QUICK_GROUPS is a rule of the register, with a name and a description in English, German, Spanish and French.
    B) The window: each switch shows its name, its description, its id (a link to its rule) and the state the mapping gives it (on, or
       off for those off by default).
    C) Each one switched with "permanent" ticked (a locked one stays as it is and says why): its state turns, the box in the list of the
       rules follows, the browser's storage holds it ("S031" – or "+S046" for one off by default); switched back: as before, the
       storage as before (S045, which needs S160: switched on again it brings S160 on with it – put back, then as before)."""
    import subprocess
    node = r"""
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const src = require('fs').readFileSync(process.argv[1], 'utf8');
const ids = [...src.match(/const QUICK_GROUPS = [\s\S]*?\]\];/)[0].matchAll(/'([A-Z]\d{3})'/g)].map((x) => x[1]);
const reg = new Set([...src.matchAll(/\{ id: '([A-Z]\d{3})', where:/g)].map((x) => x[1]));
const bad = [];
for (const id of ids) {
  if (!reg.has(id) && !new RegExp(`id: '${id}'`).test(src) && !new RegExp(`"id":"${id}"`).test(require('fs').readFileSync(process.argv[2], 'utf8'))) bad.push(`${id}: no rule`);
  for (const lang of Object.keys(m.LANGS)) {
    m.setLang(lang);
    for (const k of [`quick.name.${id}`, `quick.${id}`]) { const t = m.tr(k); if (!t || t === k) bad.push(`${k} (${lang})`); }
  }
}
console.log(JSON.stringify({ ids, bad }));
"""
    o = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), str(H.ROOT / 'mb-vibecode-credits-importer-mapping.json')], capture_output=True, text=True)
    a = json.loads(o.stdout) if o.returncode == 0 and o.stdout.strip() else {'ids': [], 'bad': [o.stderr[-300:]]}
    print('A)', len(a['ids']), a['bad'])
    results = [len(a['ids']) == 25 and len(set(a['ids'])) == 25 and not a['bad']]  # ([3.310.0] D045 the 24th; 3.318.0: S869 the 25th)
    default_off = set(json.loads((H.ROOT / 'mb-vibecode-credits-importer-mapping.json').read_text(encoding='utf-8'))['DEFAULT_OFF_RULES']['$set'])
    ONE = """(id) => { const w = [...document.querySelectorAll('#dci-rules [data-rf=quick] .dci-qbtn-wrap')].find(x => x.querySelector(`[data-qs-toggle="${id}"]`)); if (!w) return null;
      const t = w.querySelector('[data-qs-toggle]'); const box = document.querySelector(`#dci-rules [data-rf=tables] [data-rule-on="${id}"]`);
      return { name: w.querySelector('.dci-qname').textContent.trim(), desc: w.querySelector('.dci-qdesc').textContent.trim(), go: (w.querySelector('[data-qs-goto]') || {}).textContent || '',
        on: t.getAttribute('aria-pressed') === 'true', locked: t.disabled, needs: w.classList.contains('dci-qneeds'), why: t.title, box: box ? box.checked : null, perm: !!w.querySelector(`[data-qs-perm="${id}"]`),
        off: localStorage.getItem('dci-rules-off') || '[]' }; }"""
    H.JOIN_DATES = None  # ([3.310.0] D045 as the script has it: on)
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        H.JOIN_DATES = False
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        pg.click('.dci-head [data-act=rules]')
        pg.wait_for_selector('#dci-rules [data-rf=quick] .dci-qbtn-wrap', timeout=10000)
        shown, turned = [], []
        for rid in a['ids']:
            x = pg.evaluate(ONE, rid)
            ok_b = bool(x) and len(x['name']) > 2 and len(x['desc']) > 8 and not x['name'].startswith('quick.') and x['go'].strip() == rid and x['on'] == (rid not in default_off)
            if not ok_b:
                shown.append((rid, x))
            if not x:
                continue
            if x['locked']:
                if len(x['why']) < 20:
                    turned.append((rid, 'locked without a reason'))
                continue
            key = f'"+{rid}"' if rid in default_off else f'"{rid}"'
            press = f"document.querySelector('#dci-rules [data-rf=quick] [data-qs-toggle=\"{rid}\"]').click()"
            if x['perm'] and not pg.evaluate(f"document.querySelector('#dci-rules [data-rf=quick] [data-qs-perm=\"{rid}\"]').checked"):
                pg.evaluate(f"document.querySelector('#dci-rules [data-rf=quick] [data-qs-perm=\"{rid}\"]').click()")
            pg.evaluate(press)
            try:
                H.wait_for(pg, f"(localStorage.getItem('dci-rules-off') || '[]').includes('{key}')", 10)
            except Exception:  # noqa: BLE001 – the result says it
                pass
            y = pg.evaluate(ONE, rid)
            pg.evaluate(press)
            try:
                H.wait_for(pg, f"!(localStorage.getItem('dci-rules-off') || '[]').includes('{key}')", 10)
            except Exception:  # noqa: BLE001
                pass
            z = pg.evaluate(ONE, rid)
            # (a switch that needs another one which is off – S045 needs S160 –: switched on, that one comes on with it, F-S045DEP; put back here)
            extra = [k for k in json.loads(z['off']) if k not in json.loads(x['off'])]
            if x['needs'] and len(extra) == 1 and extra[0].startswith('+'):
                pg.evaluate(f"document.querySelector('#dci-rules [data-rf=quick] [data-qs-toggle=\"{extra[0][1:]}\"]').click()")
                H.wait_for(pg, f"!(localStorage.getItem('dci-rules-off') || '[]').includes('{extra[0]}')", 10)
                z = pg.evaluate(ONE, rid)
            if not (y['on'] != x['on'] and key in y['off'] and (y['box'] is None or y['box'] == y['on']) and z['on'] == x['on'] and key not in z['off']
                    and json.loads(z['off']) == json.loads(x['off'])):
                turned.append((rid, x['on'], y['on'], y['off'], z['on'], z['off']))
        print('B)', shown, '\nC)', turned, errs)
        results += [not shown, not turned and not errs]
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_dateqq3313():
    """Credits Importer 3.313.0 (collected item F-QS-DATEMERGE; rule S836; decided 2026-12-09): the dates' three quick switches as two questions.
    A) The rules window: no switch of D022, D035, D045 (21 switches left); "A date for the whole release goes to …" with three answers – the
       third chosen by default –, its four ticks usable, each named for what it does; "Dates listed with “and” or commas are …" with the
       number 0.
    B) "the recordings, as written": chosen for this import (marked so, nothing stored), its ticks greyed.
    C) "permanent" ticked: D022 and D035 stored off; "the recordings – only what the dates share": D022 on again, D035 off.
    D) The number 3: stored (dci-join-dates-n).
    E) The search "D035" keeps the first question and hides the second.
    F) The rule off: the three switches as before, no questions."""
    Q = """(() => { const q = document.querySelector('#dci-rules [data-el=date-questions]'); if (!q) return null;
      return { legends: [...q.querySelectorAll('legend')].map(l => l.textContent.trim()), radios: [...q.querySelectorAll('[data-qq-whole]')].map(r => [r.dataset.qqWhole, r.checked]),
        ticks: [...q.querySelectorAll('.dci-qq-ticks input')].map(i => [i.dataset.ruleOn, i.checked, i.disabled, i.closest('label').textContent.trim()]),
        num: (q.querySelector('[data-qs-num=D045]') || {}).value, numOff: (q.querySelector('[data-qs-num=D045]') || {}).disabled, once: !!q.querySelector('[data-qq=whole] .dci-qonce-tag'),
        perm: (q.querySelector('[data-qq-perm=whole]') || {}).checked, hidden: [...q.querySelectorAll('.dci-qq-q')].map(f => f.hidden) }; })()"""
    TOG = "[...document.querySelectorAll('#dci-rules [data-qs-toggle]')].map(b => b.dataset.qsToggle)"
    OFF = "JSON.parse(localStorage.getItem('dci-rules-off') || '[]').filter(x => /^\\+?D0(22|35|45)$/.test(x)).sort()"

    def open_rules(p, whole):
        H.DATE_WHOLE, H.JOIN_DATES = whole, None
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            pg, errs = H.open_mb_edit(H.new_context(b), companion=False)
        finally:
            H.DATE_WHOLE, H.JOIN_DATES = False, False
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        pg.click('.dci-head [data-act=rules]')
        pg.wait_for_selector('#dci-rules [data-rf=quick] .dci-qbtn-wrap', timeout=10000)
        return b, pg, errs
    results = []
    with sync_playwright() as p:
        b, pg, errs = open_rules(p, None)
        a, tog = pg.evaluate(Q), pg.evaluate(TOG)
        print('A)', a, len(tog))
        results.append(bool(a) and not any(x in tog for x in ('D022', 'D035', 'D045')) and len(tog) == 22
                       and a['legends'] == ['A date for the whole release goes to …', 'Dates listed with “and” or commas are …'] and a['radios'] == [['written', False], ['shared', False], ['level', True]]
                       and [t[:3] for t in a['ticks']] == [['S826', False, False], ['S779', False, False], ['S780', False, False], ['S319', True, False]]
                       and [t[3] for t in a['ticks']] == ['also for mix, production, composition', 'the place on the release level too', 'every row of the performance too', 'instruments on the release level keep their date groups']
                       and a['num'] == '0' and a['numOff'] is False and not a['once'])
        pg.evaluate("document.querySelector('[data-qq-whole=written]').click()")
        H.settle(pg, 500)
        bq, off_b = pg.evaluate(Q), pg.evaluate(OFF)
        print('B)', bq['radios'], [t[2] for t in bq['ticks']], bq['once'], off_b)
        results.append(bq['radios'] == [['written', True], ['shared', False], ['level', False]] and all(t[2] for t in bq['ticks']) and bq['once'] and off_b == [])
        pg.evaluate("document.querySelector('[data-qq-perm=whole]').click()")
        H.settle(pg, 500)
        off_c1 = pg.evaluate(OFF)
        pg.evaluate("document.querySelector('[data-qq-whole=shared]').click()")
        H.settle(pg, 500)
        cq, off_c2 = pg.evaluate(Q), pg.evaluate(OFF)
        print('C)', off_c1, off_c2, cq['radios'], cq['perm'], cq['once'])
        results.append(off_c1 == ['D022', 'D035'] and off_c2 == ['D035'] and cq['radios'][1] == ['shared', True] and cq['perm'] and not cq['once'])
        f = pg.locator('#dci-rules [data-qs-num=D045]')
        f.fill('3')
        f.dispatch_event('change')
        H.settle(pg, 400)
        n = pg.evaluate("localStorage.getItem('dci-join-dates-n')")
        print('D)', n, pg.evaluate(Q)['num'])
        results.append(n == '3' and pg.evaluate(Q)['num'] == '3')
        s = pg.locator('#dci-rules [data-rf=search]')
        s.fill('D035')
        s.dispatch_event('input')
        H.settle(pg, 400)
        e = pg.evaluate(Q)['hidden']
        print('E)', e, errs)
        results.append(e == [False, True] and not errs)
        b.close()
        b, pg, errs = open_rules(p, False)
        fq, tog = pg.evaluate(Q), pg.evaluate(TOG)
        print('F)', fq, [x for x in tog if x in ('D022', 'D035', 'D045')], len(tog))
        results.append(fq is None and all(x in tog for x in ('D022', 'D035', 'D045')) and len(tog) == 25 and not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_bysetting3315():
    """Credits Importer 3.315.0 (rules S846, S843; decided 2026-12-09 / 2026-12-10): in "Mapping rules"
    A) D045's tick is disabled, its tooltip names the question of the quick switches that sets it (a number); D022 can still be switched.
    B) The tick of the first date question reads "also for the other columns" (S843; until 3.314.0 "also for mix, production, composition").
    C) The rules off (as 3.314.0): D045's tick switches, the tick reads as before."""
    def look(p, new):
        H.DATE_WHOLE, H.JOIN_DATES, H.DM_COLS = None, None, (None if new else False)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            pg, errs = H.open_mb_edit(H.new_context(b), companion=False)
        finally:
            H.DATE_WHOLE, H.JOIN_DATES, H.DM_COLS = False, False, False
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        open_rules(pg)
        out = pg.evaluate("""(() => { const w = document.getElementById('dci-rules'); const cb = (id) => { const x = w.querySelector(`[data-rf=tables] [data-rule-on=${id}]`); return x ? [x.disabled, x.getAttribute('title') || ''] : null; };
          const t = w.querySelector('[data-el=date-questions] input[data-rule-on=S826]'); return { D045: cb('D045'), D022: cb('D022'), tick: t ? t.closest('label').textContent.trim() : null }; })()""")
        out['errs'] = errs
        b.close()
        return out
    results = []
    with sync_playwright() as p:
        a = look(p, True)
        print('A/B)', a)
        results.append(a['D045'] and a['D045'][0] and 'Dates listed with' in a['D045'][1] and a['D022'] and not a['D022'][0] and a['tick'] == 'also for the other columns' and not a['errs'])
        c = look(p, False)
        print('C)', c)
        results.append(c['D045'] == [False, ''] and c['tick'] == 'also for mix, production, composition')
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


run_cases(globals())
