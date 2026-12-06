"""Companion on Discogs: marks switched by a click, the check on the release page, marks on track lines (Credits Importer 3.31.1: the tests of this topic as cases, collected item 103).

Cases: keepmarks, relcheck, trackmarks – each the former smoke/t_<case>.py, unchanged –, trackcells (3.38.8), multi (3.38.9), [Companion 1.10.1] copymarks, [3.43.1] review43, [Companion 1.12.0] sitedark, [1.13.0] copymarks2, [3.72.0] marksrelease (the former t_release.py), artworkbox (the former t_artwork.py), [1.28.0] rollcall128 (the roll call), [1.29.0] asleep129 (a tab asleep); `python3 t_companion_discogs.py <case> …` runs only those."""
import harness as H  # noqa: F401 – used by the cases
from caserun import run_cases, sync_playwright  # noqa: F401 – the shared browser


def case_keepmarks():
    """Credits Importer 3.17.5 / Companion 1.8.3: a click on a mark switches its credit, also on Discogs (collected item 20),
    and the marks can stay after the editor is closed (collected item 23).
    A) Discogs: the pointer resting on a mark shows its row in the dashboard (no line in the log); a click on the mark
       switches the credit off ("Skip", the mark greyed –, its line greyed), another click on again (its level back).
    B) "Click switches" off (navigation): a click on a mark shows its row (as before), nothing is switched.
    C) "Keep marks" off (default): the marks go when the editor is closed. On: they stay with the last state after the
       editor is closed; a click on them does nothing then; switched off again (in a dashboard), they go."""
    # ([3.280.0] the fixed waits kept here: the case times what it tests, or waits for another tab)
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    MARK = """(n) => { const li = [...document.querySelectorAll('#release-credits li')].find(l => l.textContent.includes(n));
  const m = li && li.querySelector('.dci-dg-mark'); return m ? [m.textContent, m.classList.contains('dci-mark-off'), li.classList.contains('dci-dg-offline'), m.title] : null; }"""
    LEVEL = """(n) => { const g = [...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === n);
  const lv = g && g.querySelector('tr.dci-row [data-act=level][aria-pressed=true]'); return lv ? lv.dataset.level : null; }"""
    MARKS = "document.querySelectorAll('.dci-dg-mark').length"
    results = []


    def poll(pg, js, timeout=20):
        for _ in range(timeout * 5):
            try:
                if pg.evaluate(js):
                    return True
            except Exception:
                pass
            pg.wait_for_timeout(200)
        raise TimeoutError(js)


    def editor(ctx):
        pg, errs = H.open_mb_edit(ctx)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "document.querySelector('[data-el=sync]').textContent.includes('connected')", 20)
        return pg, errs


    mark = lambda dg, n: dg.evaluate(f"({MARK})('{n}')")
    level = lambda pg, n: pg.evaluate(f"({LEVEL})('{n}')")
    real = lambda es: [e for e in es if 'Synchronous XHR in page dismissal' not in e]
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        dg, dgerr = H.open_discogs(ctx)
        pg, errs = editor(ctx)
        poll(dg, f"({MARK})('Bass Man') !== null")
        # A) hover shows the row, a click switches
        lv0 = level(pg, 'Bass Man')
        dg.locator('#release-credits li', has_text='Bass Man').locator('.dci-dg-mark').hover()
        H.wait_for(pg, "document.querySelectorAll('tr.dci-flash').length > 0", 10)
        a0 = [pg.evaluate("[...document.querySelectorAll('tr.dci-flash')].map(t => t.closest('section').querySelector('.dci-gname strong').textContent.trim())"),
              [x for x in pg.evaluate(LOGS) if 'From Discogs' in x]]
        dg.mouse.move(5, 5)
        dg.locator('#release-credits li', has_text='Bass Man').locator('.dci-dg-mark').click()
        poll(dg, f"(({MARK})('Bass Man') || [])[1] === true")
        a1 = [level(pg, 'Bass Man'), mark(dg, 'Bass Man')[:3], [x for x in pg.evaluate(LOGS) if 'switched off' in x]]
        dg.locator('#release-credits li', has_text='Bass Man').locator('.dci-dg-mark').click()
        poll(dg, f"(({MARK})('Bass Man') || [])[1] === false")
        a2 = [level(pg, 'Bass Man'), mark(dg, 'Bass Man')[:3]]
        print('A) Zeiger → Zeile:', a0, '| Klick:', a1, '| noch ein Klick:', a2, '(vorher', lv0, ')')
        results.append(a0 == [['Bass Man'], []] and a1[0] == 'skip' and a1[1] == ['–', True, True] and a1[2] == ['Discogs: Bass Man – Bass switched off (“Skip”)']
                       and a2[0] == lv0 and a2[1][1:] == [False, False])
        # B) "Click switches" off: a click shows the row
        H.nav_switch(pg, 'data-click-toggle')
        poll(dg, f"!(({MARK})('Guitar Guy') || [''])[3].includes('skip')")
        title = mark(dg, 'Guitar Guy')[3]
        dg.locator('#release-credits li', has_text='Guitar Guy').locator('.dci-dg-mark').click()
        H.wait_for(pg, f"{LOGS}.some(x => /From Discogs: Guitar Guy/.test(x))", 10)
        b1 = [level(pg, 'Guitar Guy'), mark(dg, 'Guitar Guy')[1], title]
        print('B) „Klick schaltet“ aus:', b1)
        results.append(b1[0] != 'skip' and b1[1] is False and 'click to show it in the dashboard' in b1[2])
        H.nav_switch(pg, 'data-click-toggle')
        # C) keep marks: off – they go; on – they stay
        pg.wait_for_timeout(1200)
        pg.close()
        poll(dg, f"{MARKS} === 0", 15)
        pg, errs2 = editor(ctx)
        poll(dg, f"{MARKS} > 0")
        H.nav_switch(pg, 'data-keep-marks')
        H.wait_for(pg, f"{LOGS}.some(x => /Marks kept after the editor is closed: on/.test(x))", 10)
        pg.wait_for_timeout(1500)
        n0 = dg.evaluate(MARKS)
        pg.close()
        dg.wait_for_timeout(12000)
        c1 = dg.evaluate(MARKS)
        before = len(H.STORE.changes)
        dg.locator('#release-credits li', has_text='Bass Man').locator('.dci-dg-mark').click()
        dg.wait_for_timeout(800)
        sent = [c for c in H.STORE.changes[before:] if c['k'] == 'fromDiscogs']
        H.STORE.set('keepMarks', False)
        poll(dg, f"{MARKS} === 0", 10)
        print('C) aus: Marken weg | an: vorher', n0, 'nach dem Schließen', c1, '| Klick sendet:', len(sent), '| wieder aus: weg')
        results.append(n0 > 0 and c1 == n0 and not sent)
        print('Fehler:', real(errs), real(errs2), real(dgerr))
        results.append(not real(errs) and not real(errs2) and not real(dgerr))
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_relcheck():
    """Companion 1.8.2 (with Credits Importer 3.17.3): the check on the MusicBrainz release page keeps its result.
    A) After "Enter edit" the release page checks the staged credits: ✓ on Discogs.
    B) Its next check (after 20 s) cannot read MusicBrainz (503): the marks stay ✓ – before, the unchecked marks (●) came
       back; it is tried again after 15 s and then reads MusicBrainz again (the check is newer).
    C) A page in a background tab beats only about once a minute: its status counts as alive for 75 s ("hidden"), the
       status of a visible page for 8 s as before. [Companion 1.9.1] ten minutes in the background (collected item 105): a
       page in the background 5 minutes ago keeps the marks, one in front 30 seconds ago does not."""
    import time

    MARKS = "[...document.querySelectorAll('.dci-dg-mark')].map(m => m.textContent)"
    results = []


    def poll(pg, js, timeout=20):
        for _ in range(timeout * 5):
            try:
                if pg.evaluate(js):
                    return True
            except Exception:
                pass
            H.settle(pg, 200)
        raise TimeoutError(js)


    real = lambda es: [e for e in es if 'Synchronous XHR in page dismissal' not in e]
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        dg, dgerr = H.open_discogs(ctx)
        pg, errs = H.open_mb_edit(ctx)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "document.querySelector('[data-el=sync]').textContent.includes('connected')", 20)
        pg.click('[data-act=apply]')
        poll(dg, f"{MARKS}.includes('●')")
        staged = dg.evaluate(MARKS).count('●')
        H.submit_staged(pg)
        pg.goto(f'https://musicbrainz.org/release/{H.REL}')
        H.with_companion(pg)
        # A) checked: ✓
        poll(dg, f"(() => {{ const m = {MARKS}; return m.includes('✓') && !m.includes('●'); }})()", 30)
        a = dg.evaluate(MARKS)
        checked0 = H.STORE.data[f'statusMap:{H.REL}'].get('checked')  # [companion 1.10.0] per release
        print('A) nach „Enter edit“:', a, '| vorgemerkt waren', staged)
        results.append(a.count('✓') >= 1 and '●' not in a)
        # B) the check after 20 s cannot read MusicBrainz
        H.WS_FAIL['release'] = 1
        t0 = time.time()
        while H.WS_FAIL.get('release', 0) > 0 and time.time() - t0 < 40:
            H.settle(dg, 500)
        H.settle(dg, 2500)
        b1 = dg.evaluate(MARKS)
        print('B) Prüfung ohne Antwort:', b1, '| nach', round(time.time() - t0), 's')
        poll(dg, f"(() => {{ const m = GM_getValue('statusMap:{H.REL}'); return m && m.checked > {checked0}; }})()", 30)
        b2 = dg.evaluate(MARKS)
        print('   erneut versucht:', b2)
        results.append(H.WS_FAIL.get('release') == 0 and b1 == a and b2 == a)
        # C) a page in the background: its last beat counts for 75 s; [Companion 1.9.1] ten minutes (collected item 105);
        #    [companion 1.10.0] a beat per page (statusBeat:<release>:<page>)
        pg.close()
        poll(dg, f"{MARKS}.length === 0", 15)
        now = int(time.time() * 1000)
        H.STORE.set(f'statusBeat:{H.REL}:release-{H.REL}', {'pageId': f'release-{H.REL}', 'release': H.REL, 'ts': now - 300000, 'hidden': True})
        poll(dg, f"{MARKS}.length > 0", 10)
        c1 = len(dg.evaluate(MARKS))
        H.STORE.set(f'statusBeat:{H.REL}:release-{H.REL}', {'pageId': f'release-{H.REL}', 'release': H.REL, 'ts': now - 30000, 'hidden': False})
        poll(dg, f"{MARKS}.length === 0", 10)
        print('C) Hintergrund-Seite vor 5 min:', c1, 'Marken | sichtbare Seite vor 30 s: keine')
        results.append(c1 == len(a))
        print('Fehler:', real(errs), real(dgerr))
        results.append(not real(errs) and not real(dgerr))
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_cpremoved3131():
    """Credits Importer 3.131.0 with Companion 1.21.0 (collected item Z-CPREMOVED; rule S219): Guitar Guy's relationships staged and then
    taken out in the relationship editor by hand; "Enter edit"; the release page checks what MusicBrainz has.
    A) Discogs: Guitar Guy's mark a grey ✗ ("taken out in the relationship editor by you"), not the red one; the others ✓.
    B) Rule S219 off: the red ✗ as before."""
    MARKS = "[...document.querySelectorAll('.dci-dg-mark')].map(m => m.textContent)"
    GG = "(() => { const li = [...document.querySelectorAll('#release-credits li')].find(l => l.textContent.includes('Guitar Guy')); const m = li && li.querySelector('.dci-dg-mark'); return m ? [m.className, m.textContent, m.title] : null; })()"
    results = []

    def poll(pg, js, timeout=20):
        for _ in range(timeout * 5):
            try:
                if pg.evaluate(js):
                    return True
            except Exception:
                pass
            H.settle(pg, 200)
        raise TimeoutError(js)

    real = lambda es: [e for e in es if 'Synchronous XHR in page dismissal' not in e]

    def run(off):
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            dg, dgerr = H.open_discogs(ctx)
            roff = H.RULES_OFF
            H.RULES_OFF = [*(roff or []), *(['S219'] if off else [])]
            try:
                pg, errs = H.open_mb_edit(ctx)
            finally:
                H.RULES_OFF = roff
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "document.querySelector('[data-el=sync]').textContent.includes('connected')", 20)
            pg.click('[data-act=apply]')
            poll(dg, f"{MARKS}.includes('●')")
            gg = H.ARTISTS[3002][0]
            n = pg.evaluate(f"""(() => {{ const re = MB.relationshipEditor; const own = re.state.added.filter(r => r.entity0 && r.entity0.gid === '{gg}');
              own.forEach((r) => re.dispatch({{ type: 'remove-relationship', relationship: r }})); return own.length; }})()""")
            pg.evaluate("""() => { const t = document.getElementById('edit-note-text'); const f = document.createElement('form'); t.parentNode.insertBefore(f, t); f.appendChild(t);
              f.addEventListener('submit', (e) => e.preventDefault()); f.requestSubmit(); }""")
            H.settle(pg, 1000)
            H.submit_staged(pg)
            pg.goto(f'https://musicbrainz.org/release/{H.REL}')
            H.with_companion(pg)
            poll(dg, f"(() => {{ const m = {MARKS}; return m.includes('✓') && !m.includes('●'); }})()", 30)
            H.settle(dg, 500)
            out = (n, dg.evaluate(GG), dg.evaluate(MARKS), real(errs) + real(dgerr))
            b.close()
            return out
    n, gg, marks, errs = run(False)
    print('A) herausgenommen:', n, '| Guitar Guy:', gg, '| Marken:', marks, errs)
    results.append(n >= 1 and gg and 'dci-dg-removed' in gg[0] and gg[1] == '✗' and 'removed in the relationship editor' in gg[2] and not errs)
    n2, gg2, _, _ = run(True)
    print('B) aus:', gg2)
    results.append(gg2 and 'dci-dg-pending' in gg2[0])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_trackmarks():
    """Status marks on Discogs for credits on track lines: one mark on each line, with the status of that track
    ("Written-By – Writer W" under tracks 1 and 2: two marks). On the release page each line is checked on its own:
    track 2's work is new in the editor and its link still open → ✗ there, ✓ on track 1; once the work is linked,
    ✓ on both.
    [3.56.0, Z-CWR] Writer W is composer of track 1's work in MusicBrainz: the writer is left out there (rule S082) and its
    line is ✓ from the start (until 3.55.0 ○, then ●)."""
    # ([3.280.0] the fixed waits kept here: the case times what it tests, or waits for another tab)
    WRITER = H.ARTISTS[3007][0]
    results = []


    def marks(dg):
        return dg.evaluate("""[...document.querySelectorAll('.dci-dg-mark')].filter(m => m.closest('[data-track-position]'))
      .map(m => [m.closest('[data-track-position]').dataset.trackPosition, m.textContent, m.closest('div, li').querySelector('a').textContent, m.title.slice(0, 40)])""")


    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        dg, dgerr = H.open_discogs(ctx)
        pg, errs = H.open_mb_edit(ctx)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "document.querySelector('[data-el=sync]').textContent.includes('connected')", 20)
        dg.wait_for_timeout(1500)
        m0 = marks(dg)
        print('1) vor dem Übernehmen (Track-Zeilen):', m0)
        ok1 = sorted((x[0], x[2]) for x in m0) == [('1', 'Writer W'), ('2', 'Writer W')] and dict((x[0], x[1]) for x in m0) == {'1': '✓', '2': '○'}
        # track 2 gets a new work in the editor; everything is staged
        # (3.86.0: the head of the matrix is taller – the log of the dashboard may lie over the button: clicked as such)
        pg.locator('tr[data-work="1"] [data-act=work-pending]').evaluate('b => b.click()'); pg.wait_for_timeout(400)
        pg.locator('[data-act=apply]').evaluate('b => b.click()'); pg.wait_for_timeout(3000)
        pg.evaluate("document.querySelectorAll('.dci-subdlg button').forEach(b => { if (/^no$|nein|not now/i.test(b.textContent.trim())) b.click(); })")
        dg.wait_for_timeout(2000)
        m1 = marks(dg)
        print('2) nach Übernehmen:', m1)
        ok1 = ok1 and dict((x[0], x[1]) for x in m1) == {'1': '✓', '2': '●'} and any(x[3].startswith('1:') for x in m1)
        results.append(ok1)
        H.submit_staged(pg)
        # the link of the new work (track 2) is still an open edit
        pg.goto(f'https://musicbrainz.org/release/{H.REL}')
        H.with_companion(pg)
        dg.wait_for_timeout(6000)
        m2 = dict((x[0], x[1]) for x in marks(dg))
        print('3) Release-Seite, Werk-Link von Track 2 noch offen:', m2)
        pg.close()
        # MusicBrainz linked the new work with its writer
        H.MB_EXTRA[H.REC[1]] = [{'target-type': 'work', 'type': 'performance', 'type-id': H.LTS[278]['gid'], 'attributes': [],
                                 'work': {'id': H.uid('cccccccc', 44), 'title': 'Song Two', 'relations': [
                                     {'target-type': 'artist', 'type': 'writer', 'type-id': H.LTS[167]['gid'], 'attributes': [], 'artist': {'id': WRITER, 'name': 'Writer W'}}]}}]
        dg.wait_for_timeout(9000)
        pr, _ = H.open_mb_release(ctx)
        dg.wait_for_timeout(6000)
        m3 = dict((x[0], x[1]) for x in marks(dg))
        print('4) Werk verknüpft:', m3)
        results.append(m2 == {'1': '✓', '2': '✗'} and m3 == {'1': '✓', '2': '✓'})
        print('Fehler:', errs, dgerr)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_trackcells():
    """Companion 1.9.2 (Credits Importer 3.38.8; collected item 174, Discogs 2631299 "Boston Duets"): the tracklist
    is a table, tracks have credits of their own.
    A) Track 3 "Flute – Bass Man", "Composed By – Writer Z" and "Written-By – Bass*" (the same artist again): each mark on its own
       line, inside the title's cell – [companion 1.10.0] Written-By not before the title (the cell has every credit of the track).
    B) Track 1 has "Written-By – Writer W" on the page, Discogs (its data) also "Lyrics By" for Writer W there: no mark for it in
       the line of "Written-By" (until 1.9.1 a mark as the first child of the table row – a cell of its own, the columns shifted).
    C) No mark is a child of a table row; every row keeps its three cells, the title in the second."""
    # ([3.280.0] the fixed waits kept here: the case times what it tests, or waits for another tab)
    orig_rel, orig_page = H.discogs_release, H.discogs_page

    def rel():
        d = orig_rel()
        ex = lambda name, role, i: {'name': name, 'anv': '', 'role': role, 'tracks': '', 'id': i, 'join': ''}
        d['tracklist'][0]['extraartists'].append(ex('Writer W', 'Lyrics By', 3007))
        d['tracklist'][2]['extraartists'].append(ex('Bass Man', 'Flute', 3001))
        d['tracklist'][2]['extraartists'].append(dict(ex('Bass Man', 'Written-By', 3001), anv='Bass'))
        return d

    def page():
        rows = ''
        for i, t in enumerate(H.TITLES):
            lines = []
            if i < 2:
                lines.append('<div>Written-By – <a href="/artist/3007-Writer-W">Writer W</a></div>')
            if i == 2:
                lines += ['<div>Flute – <a href="/artist/3001-Bass-Man">Bass Man</a></div>', '<div>Composed By – <a href="/artist/3009-Writer-Z">Writer Z</a></div>',
                          '<div>Written-By – <a href="/artist/3001-Bass-Man">Bass</a>*</div>']
            rows += f'<tr data-track-position="{i + 1}"><td>{i + 1}</td><td><span>{t}</span>{"".join(lines)}</td><td>3:00</td></tr>'
        html = orig_page()
        return html[:html.index('<section id="release-tracklist">')] + f'<section id="release-tracklist"><table>{rows}</table></section>' + html[html.index('<section id="release-credits">'):]

    H.discogs_release, H.discogs_page = rel, page
    TRACKS = """[...document.querySelectorAll('#release-tracklist tr')].map(tr => ({ pos: tr.dataset.trackPosition, cells: tr.children.length,
      tds: [...tr.children].every(c => c.tagName === 'TD'), second: tr.children[1] ? tr.children[1].querySelector('span') && tr.children[1].querySelector('span').textContent : '',
      marks: [...tr.querySelectorAll('.dci-dg-mark')].map(m => [m.parentElement.tagName, m.parentElement.textContent.replace(m.textContent, '').replace(/\\s+/g, ' ').trim()]) }))"""
    results = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            dg, dgerr = H.open_discogs(ctx)
            pg, errs = H.open_mb_edit(ctx)
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "document.querySelector('[data-el=sync]').textContent.includes('connected')", 20)
            dg.wait_for_timeout(2500)
            t = dg.evaluate(TRACKS)
            for x in t:
                print('  ', x)
            in_row = dg.evaluate("[...document.querySelectorAll('.dci-dg-mark')].filter(m => m.parentElement.tagName === 'TR').length")
            t3 = next(x for x in t if x['pos'] == '3')
            t1 = next(x for x in t if x['pos'] == '1')
            ok_a = sorted(x[1] for x in t3['marks']) == ['Composed By – Writer Z', 'Flute – Bass Man', 'Written-By – Bass*'] and all(x[0] == 'DIV' for x in t3['marks'])
            ok_b = [x[1] for x in t1['marks']] == ['Written-By – Writer W']
            ok_c = in_row == 0 and all(x['cells'] == 3 and x['tds'] and x['second'] == H.TITLES[int(x['pos']) - 1] for x in t)
            print('A)', ok_a, '| B)', ok_b, '| C)', ok_c, '| Marken in Zeilen:', in_row)
            results += [ok_a, ok_b, ok_c]
            print('Fehler:', errs, dgerr)
            results.append(not errs and not dgerr)
            b.close()
    finally:
        H.discogs_release, H.discogs_page = orig_rel, orig_page
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_multi():
    """Companion 1.10.0 (Credits Importer 3.38.9; collected item 173): status and beat per release.
    A) The dashboard (its Discogs release in a tab): the marks there.
    B) Two more imports of other releases open (their editors send their status every 2 s, as a dashboard does): the marks on the
       Discogs tab stay for 10 s – never gone, never another number (until 1.9.2 they went off and on).
    C) Another import of the same Discogs release, used later: its marks (✓) and the note "2 imports of this release are open –
       …"; a click on a mark there does not reach the first dashboard; the first one used again (a click into it): its marks at
       once, a click on a mark reaches it (Skip); the other closed: no note (at once in a browser; in the test after its last
       beat ran out).
    D) The dashboard, opened 8 s after the page, says nothing about an old companion (1.10.0 sends its version with each status)."""
    # ([3.280.0] the fixed waits kept here: the case times what it tests, or waits for another tab)
    OTHER = [H.uid('dededede', 1), H.uid('dededede', 2), H.uid('dededede', 3)]
    MARKS = "[...document.querySelectorAll('.dci-dg-mark')].map(m => m.textContent)"
    SEND = """(m) => { const send = (x) => document.dispatchEvent(new CustomEvent('dci:to-discogs', { detail: JSON.stringify(x) }));
      send(m); window.__t = setInterval(() => { send({ type: 'ping' }); send(Object.assign({}, m)); }, 2000); }"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        dg, dgerr = H.open_discogs(ctx)
        pg, errs = H.open_mb_edit(ctx)
        pg.wait_for_selector('#dci-open', timeout=20000)
        # (the dashboard opened only after 8 s: the companion's version came with its status – no "older companion")
        pg.wait_for_timeout(8000)
        H.open_dashboard(pg)
        H.wait_for(pg, "document.querySelector('[data-el=sync]').textContent.includes('connected')", 20)
        dg.wait_for_timeout(2500)
        a = dg.evaluate(MARKS)
        print('A) Marken:', len(a), sorted(set(a)))
        ok_a = len(a) > 3

        def fake(mbid, map_):
            fp = ctx.new_page()
            fp.route(f'https://musicbrainz.org/release/{mbid}/edit-relationships', lambda r: r.fulfill(body='<!doctype html><html><body><p>other import</p></body></html>', content_type='text/html'))
            fp.goto(f'https://musicbrainz.org/release/{mbid}/edit-relationships')
            H.with_companion(fp)
            fp.evaluate(SEND, map_)
            return fp

        base = {'type': 'status-map', 'enabled': True, 'artwork': True, 'labels': {}, 'texts': [], 'targets': [], 'keepOnRelease': False, 'toggle': True, 'keepAfterClose': False}
        f1 = fake(OTHER[0], dict(base, site='discogs', releaseId='4242', mbRelease=OTHER[0], items=[{'row': 'r1', 'artistId': 3001, 'role': 'Bass', 'base': 'Bass', 'positions': [], 'status': 'mb'}]))
        f2 = fake(OTHER[1], dict(base, site='bandcamp', releaseId='https://band.bandcamp.com/album/x', mbRelease=OTHER[1], items=[]))
        seen = []
        for _ in range(40):
            dg.wait_for_timeout(250)
            seen.append(len(dg.evaluate(MARKS)))
        print('B) Anzahl der Marken in 10 s:', sorted(set(seen)))
        ok_b = set(seen) == {len(a)}
        # C) the same Discogs release in another import, used later
        same = H.STORE.data[f'statusMap:{H.REL}']
        items = [dict(i, status='mb', byPos=[dict(x, status='mb') for x in (i.get('byPos') or [])] or None) for i in same['items']]
        f3 = fake(OTHER[2], dict(base, site='discogs', releaseId=str(same['releaseId']), mbRelease=OTHER[2], items=items, labels=same.get('labels', {})))
        dg.wait_for_timeout(4500)
        c1, note1 = dg.evaluate(MARKS), dg.evaluate("(document.getElementById('dci-multi') || {}).textContent || ''")
        LEVEL = "(() => { const g = [...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === 'Bass Man'); const lv = g && g.querySelector('tr.dci-row [data-act=level][aria-pressed=true]'); return lv ? lv.dataset.level : null; })()"
        lv0 = pg.evaluate(LEVEL)
        # a click on a mark of the other import (Bass Man's): not this dashboard's
        dg.evaluate("[...document.querySelectorAll('#release-credits li')].find(l => l.textContent.includes('Bass Man')).querySelector('.dci-dg-mark').click()")
        dg.wait_for_timeout(1500)
        lv1 = pg.evaluate(LEVEL)
        pg.bring_to_front()
        pg.mouse.click(5, 5)
        dg.wait_for_timeout(2500)
        c2 = dg.evaluate(MARKS)
        # its own marks: a click reaches it (Bass Man to "Skip"), again: back
        dg.evaluate("[...document.querySelectorAll('#release-credits li')].find(l => l.textContent.includes('Bass Man')).querySelector('.dci-dg-mark').click()")
        dg.wait_for_timeout(1500)
        lv2 = pg.evaluate(LEVEL)
        dg.evaluate("[...document.querySelectorAll('#release-credits li')].find(l => l.textContent.includes('Bass Man')).querySelector('.dci-dg-mark').click()")
        dg.wait_for_timeout(1500)
        f3.close()
        # (in the test the page's last words while closing are lost – a synchronous request then is refused –: its beat runs out
        # after 8 s)
        dg.wait_for_timeout(11000)
        note3 = dg.evaluate("(document.getElementById('dci-multi') || {}).textContent || ''")
        print('C) anderer Import:', sorted(set(c1)), '|', note1, '| Klick dort, Bass Man hier:', lv0, '→', lv1, '\n   erster wieder benutzt:', sorted(set(c2)), '| Klick:', lv2,
              '| geschlossen, Hinweis:', repr(note3))
        ok_c = set(c1) == {'✓'} and len(c1) == len(a) and note1 == 'MB x Vibecode: 2 imports of this release are open – the marks are those of the one used last' \
            and lv1 == lv0 and sorted(c2) == sorted(a) and lv2 == 'skip' and note3 == ''
        old = pg.evaluate("[...document.querySelectorAll('#dci-log li')].some(li => /companion is older/.test(li.textContent))")
        ok_d = not old
        print('A)', ok_a, '| B)', ok_b, '| C)', ok_c, '| D)', ok_d)
        results += [ok_a, ok_b, ok_c, ok_d]
        f1.close(); f2.close()
        print('Fehler:', errs, dgerr)
        results.append(not errs and not dgerr)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_copymarks():
    """Companion 1.10.1 (collected item Z-CR): Discogs's data write "Copyright (c)" and "Phonographic Copyright (p)", its page
    "Copyright ©" and "Phonographic Copyright ℗" – the lines of the copyrights get their marks too (until 1.10.0 none), and a
    click on such a row in the dashboard shows its line on Discogs (not only the name).
    A) Sony with "Phonographic Copyright ℗" and "Copyright ©" on the page: a mark on each line, before the role.
    B) A click on the role of Sony's row "Copyright (c)": the line "Copyright © – Sony" highlighted."""
    MARK = """(r) => { const li = [...document.querySelectorAll('#release-credits li')].find(l => l.textContent.includes(r));
  const m = li && li.querySelector('.dci-dg-mark'); return m ? [m.textContent, li.firstChild === m] : null; }"""
    orig_page, orig_rel = H.discogs_page, H.discogs_release

    def page():
        return orig_page().replace('<li><span>Recorded At</span>', '<li><span>Copyright ©</span> – <a href="/label/1001-x">Sony</a></li><li><span>Recorded At</span>', 1)

    def rel():
        d = orig_rel()
        d['companies'].insert(1, {'name': 'Sony', 'entity_type_name': 'Copyright (c)', 'id': 1001, 'catno': ''})
        return d
    H.discogs_page, H.discogs_release = page, rel
    results = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            dg, dgerr = H.open_discogs(ctx)
            pg, errs = H.open_mb_edit(ctx)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "document.querySelector('[data-el=sync]').textContent.includes('connected')", 20)
            for _ in range(100):
                if dg.evaluate(f"({MARK})('Bass Man')"):
                    break
                H.settle(dg, 200)
            H.settle(dg, 1200)
            a = {r: dg.evaluate(f"({MARK})('{r}')") for r in ('Phonographic Copyright ℗', 'Copyright © –', 'Recorded At')}
            print('A) Marken:', a)
            results.append(all(v and v[1] for v in a.values()))
            rid = pg.evaluate("""() => { const g = [...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === 'Sony');
              const tr = g && [...g.querySelectorAll('tr.dci-row')].find(t => t.querySelector('.dci-drole').dataset.raw.trim() === 'Copyright (c)'); return tr ? tr.dataset.row : null; }""")
            pg.locator(f'tr[data-row="{rid}"] .dci-drole').click()
            for _ in range(60):
                if dg.evaluate("!!document.querySelector('.dci-discogs-highlight')"):
                    break
                H.settle(dg, 200)
            hl = dg.evaluate("(h => h ? [h.tagName, h.textContent.replace(/\\s+/g, ' ').trim()] : null)(document.querySelector('.dci-discogs-highlight'))")
            print('B) Zeile:', rid, hl)
            results.append(bool(hl) and hl[0] == 'LI' and 'Copyright © – Sony' in hl[1] and 'Phonographic' not in hl[1])
            real = [e for e in errs + dgerr if 'Synchronous XHR in page dismissal' not in e]
            print('Fehler:', real)
            results.append(not real)
            b.close()
    finally:
        H.discogs_page, H.discogs_release = orig_page, orig_rel
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_review43():
    """Credits Importer 3.43.1 / Companion 1.11.1 (full review, package P2).
    A) A Discogs tab in the background (its beat throttled by the browser – 30 s old, "visible: false") still counts as open:
       "connected" (until 1.11.0 a tab was "closed" after 7 s).
    B) The result of a jump another dashboard sent (an id this tab never sent) is not shown nor logged (the companion relays
       results to every open dashboard).
    C) The editor "Count exactly" opens in the background (#dci-count) sends no marks to the Discogs tab: no status map of the
       release in the shared storage after its import (until 3.43.0 it replaced the marks of the editor you work in)."""
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    SYNC = "document.querySelector('[data-el=sync]').textContent"
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, f"{LOGS}.some(x => /Import complete/.test(x))", 90)
        H.settle(pg, 2500)
        a0 = pg.evaluate(SYNC)
        # A) a tab of the Discogs release, last beat 30 s ago, in the background
        pg.evaluate(f"""() => GM_setValue('tab:fake30', {{ id: 'fake30', site: 'discogs', ts: Date.now() - 30000, visible: false, lastVisible: Date.now() - 30000,
          releaseId: '{H.DISCOGS_ID}', releaseIds: ['{H.DISCOGS_ID}'] }})""")
        try:
            H.wait_for(pg, f"/connected/.test({SYNC})", 15)
        except Exception:
            pass
        a1 = pg.evaluate(SYNC)
        print('A) ohne Tab:', a0, '| Tab im Hintergrund, 30 s alt:', a1)
        results.append('no Discogs tab' in a0 and 'connected' in a1)
        # B) a result of a jump of another dashboard
        n0 = len(pg.evaluate(LOGS))
        pg.evaluate("document.dispatchEvent(new CustomEvent('dci:from-discogs', { detail: JSON.stringify({ type: 'result', id: 'other:c7', found: 'credit' }) }))")
        H.settle(pg, 800)
        b1 = [x for x in pg.evaluate(LOGS)[n0:] if 'Script Companion' in x]
        b2 = pg.evaluate(SYNC)
        print('B) fremdes Ergebnis – Protokoll:', b1, '| Anzeige:', b2)
        results.append(not b1 and 'credit highlighted' not in b2)
        pg.evaluate("GM_deleteValue('tab:fake30')")
        # C) the count tab: its import, then no status map of the release
        pg.evaluate("[...GM_listValues()].filter(k => k.startsWith('statusMap:')).forEach(k => GM_deleteValue(k))")
        ct = ctx.new_page()
        cerrs = H.errors_of(ct)
        ct.goto(f'https://musicbrainz.org/release/{H.REL}/edit-relationships')
        ct.evaluate(f"localStorage.setItem('dci-gap-count:{H.REL.lower()}', JSON.stringify({{ at: Date.now(), links: [{{ source: 'discogs', id: {H.DISCOGS_ID} }}] }}))")
        ct.goto(f'https://musicbrainz.org/release/{H.REL}/edit-relationships#dci-count')
        ct.evaluate(H.VIEW_PRESET, 'full')
        H.with_companion(ct)
        ct.add_script_tag(content=H.MAIN)
        H.wait_for(ct, f"{LOGS}.some(x => /Import complete/.test(x))", 90)
        H.settle(ct, 4000)
        c1 = ct.evaluate(f"[...GM_listValues()].filter(k => k === 'statusMap:{H.DISCOGS_ID}')")
        c2 = [x for x in ct.evaluate(LOGS) if 'Count exactly' in x]
        print('C) Zähl-Tab – Marken im Speicher:', c1, '| Start:', c2[:1], '| Fehler:', errs, cerrs)
        results.append(not c1 and len(c2) == 1 and not errs and not cerrs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_sitedark():
    """Companion 1.12.0 (Credits Importer 3.46.0, collected item Z-DM; Q-eg): the marks follow the dark theme of each site.
    Discogs: a dark background of the page (as a dark-mode extension or Discogs' own theme) → html.dci-site-dark, the mark "skip"
    dark grey with light text; back to white → light again; data-theme="dark" on html → dark. YouTube: html[dark] → dark (live).
    Review of 1.12.0: a near-white oklch() background, a class "header-dark", data-theme="darkblue-light" – light; data-theme taken away
    – light again."""
    results = []
    MARK = """(() => { let m = document.getElementById('t-mark'); if (!m) { m = document.createElement('span'); m.id = 't-mark'; m.className = 'dci-dg-mark dci-dg-skip'; m.textContent = '○'; document.body.appendChild(m); }
      const cs = getComputedStyle(m); return [document.documentElement.classList.contains('dci-site-dark'), cs.backgroundColor, cs.color]; })()"""
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        dg, dgerr = H.open_discogs(ctx)
        H.settle(dg, 1200)
        a = dg.evaluate(MARK)
        dg.evaluate("document.body.style.background = '#181818'")
        H.settle(dg, 400)
        b1 = dg.evaluate(MARK)
        dg.evaluate("document.body.style.background = '#ffffff'")
        H.settle(dg, 400)
        c = dg.evaluate(MARK)
        dg.evaluate("document.body.style.background = ''; document.documentElement.setAttribute('data-theme', 'dark')")
        H.settle(dg, 400)
        d = dg.evaluate(MARK)
        print('Discogs: hell', a, '| dunkler Hintergrund', b1, '| weiß', c, '| data-theme', d)
        results.append(a == [False, 'rgb(196, 196, 196)', 'rgb(51, 51, 51)'] and b1 == [True, 'rgb(92, 90, 102)', 'rgb(236, 235, 242)'] and not c[0] and d[0] and not dgerr)
        fp = []
        for js in ("document.documentElement.removeAttribute('data-theme')", "document.body.style.background = 'oklch(0.985 0 0)'",
                   "document.body.style.background = ''; document.body.classList.add('header-dark')",
                   "document.body.classList.remove('header-dark'); document.documentElement.setAttribute('data-theme', 'darkblue-light')",
                   "document.documentElement.setAttribute('data-theme', 'theme-dark')"):
            dg.evaluate(js)
            H.settle(dg, 400)
            fp.append(dg.evaluate(MARK)[0])
        print('Discogs: ohne data-theme, oklch fast weiß, header-dark, darkblue-light, theme-dark:', fp)
        results.append(fp == [False, False, False, False, True])
        yt, yterr = H.open_youtube(ctx, 'https://www.youtube.com/watch?v=Dy-ChUlAg9B')
        H.settle(yt, 1500)
        y0 = yt.evaluate("document.documentElement.classList.contains('dci-site-dark')")
        yt.evaluate("document.documentElement.setAttribute('dark', '')")
        H.settle(yt, 400)
        y1 = yt.evaluate("document.documentElement.classList.contains('dci-site-dark')")
        print('YouTube: hell', y0, '| html[dark]', y1, '| Fehler', yterr)
        results.append(y0 is False and y1 is True and not yterr)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_copymarks2():
    """Companion 1.13.0 (Credits Importer 3.48.0, collected item Z-MCP; Q-ex): text copied from the page comes without the marks –
    a line of the credits with its mark "○" selected and copied: the text (plain and HTML) has no mark, the page keeps it; the mark
    cannot be selected (user-select: none).
    Review of 1.13.0: several lines with marks – each line kept, no mark; text hidden on the page stays out; a selection without marks
    is copied by the browser as always (not taken over); the links of the HTML with their whole addresses."""
    COPY = """(() => { const li = document.querySelector('#release-credits li'); const m = document.createElement('span'); m.className = 'dci-dg-mark dci-dg-open'; m.textContent = '○'; li.prepend(m);
      const r = document.createRange(); r.selectNodeContents(li); const sel = getSelection(); sel.removeAllRanges(); sel.addRange(r);
      const dt = new DataTransfer(); const ev = new ClipboardEvent('copy', { clipboardData: dt, bubbles: true, cancelable: true }); document.dispatchEvent(ev);
      return [dt.getData('text/plain').trim(), dt.getData('text/html').includes('dci-dg-mark'), ev.defaultPrevented, getComputedStyle(m).userSelect, li.textContent.includes('○'), li.textContent.replace('○', '').replace(/\\s+/g, ' ').trim()]; })()"""
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        dg, dgerr = H.open_discogs(ctx)
        H.settle(dg, 1200)
        c = dg.evaluate(COPY)
        MORE = """(() => { const ul = document.querySelector('#release-credits ul') || document.querySelector('#release-credits'); const lis = [...ul.querySelectorAll('li')].slice(0, 3);
          lis.forEach((li) => { if (!li.querySelector('.dci-dg-mark')) { const m = document.createElement('span'); m.className = 'dci-dg-mark dci-dg-mb'; m.textContent = '✓'; li.prepend(m); } });
          const hid = document.createElement('span'); hid.textContent = 'HIDDEN'; hid.style.display = 'none'; lis[1].appendChild(hid);
          const copy = (node) => { const r = document.createRange(); r.selectNodeContents(node); const sel = getSelection(); sel.removeAllRanges(); sel.addRange(r);
            const dt = new DataTransfer(); const ev = new ClipboardEvent('copy', { clipboardData: dt, bubbles: true, cancelable: true }); document.dispatchEvent(ev); return [dt.getData('text/plain'), dt.getData('text/html'), ev.defaultPrevented]; };
          const a = copy(ul);
          const plain = document.createElement('p'); plain.textContent = 'No marks here'; document.body.appendChild(plain);
          const b = copy(plain);
          return { lines: a[0].split('\\n').map((x) => x.trim()).filter(Boolean).length, marks: /[○✓●]/.test(a[0]), hidden: a[0].includes('HIDDEN'), abs: /href="https:\\/\\//.test(a[1]), rel: /href="\\//.test(a[1]), plainTaken: b[2] }; })()"""
        m = dg.evaluate(MORE)
        print('Kopiert:', c, '| mehrere Zeilen:', m, '| Fehler:', dgerr)
        ok = c[0] == c[5] and '○' not in c[0] and c[1] is False and c[2] is True and c[3] == 'none' and c[4] is True \
            and m['lines'] >= 3 and not m['marks'] and not m['hidden'] and m['abs'] and not m['rel'] and m['plainTaken'] is False and not dgerr
        b.close()
    print('Ergebnis:', 'OK' if ok else 'FEHLER', [ok])


# (the errors of a page closed while the Companion still writes – no fault of the scripts)
def _real_errs(errs):
    return [e for e in errs if 'Synchronous XHR in page dismissal' not in e]


def case_marksrelease():
    """Credits Importer 3.72.0 (collected item Z-TST): the former smoke/t_release.py (until 3.71.0 compared with an old log), with its
    checks, with those of the former smoke/t_basic.py: 0) before "Apply" 14 entries, the import complete, on Discogs "✓" for Writer W
    (in MusicBrainz) and "○" for the rest; the marks on Discogs – 1) after "Apply": "●" for each staged credit (the first "Writer W" ✓ already in MusicBrainz, the
    second "○"); one edit (Pub Co) left out on purpose; 2) the release page: "✓" for each, "✗ Pub Co" (its tooltip "staged, but not
    (yet) in MusicBrainz …"), Bass Man's bass "mb"; 3) the release page closed: no marks; 4) opened again later: the same marks."""
    def marks(dg):
        return dg.evaluate("[...document.querySelectorAll('.dci-dg-mark')].map(m => m.textContent + ' ' + m.closest('li, tr').querySelector('a').textContent)")

    def marks_when(dg, want, least, timeout=40):
        """([3.173.0] F-TESTWAITS) The marks once they are `want` – at least `least` ms as before, on a busy computer up to `timeout` s
        (the marks follow the dashboard through the companion's storage, in steps of seconds)."""
        H.settle(dg, least)
        t = 0
        while marks(dg) != want and t < timeout * 1000:
            H.settle(dg, 500)
            t += 500
        return marks(dg)
    NAMES = ['Keys Guy', 'Drum Guy', 'Bob Producer', 'Photo Guy', 'Ann Rep', 'Sony', 'Abbey Road Studios']
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        dg, dgerr = H.open_discogs(ctx)
        pg, errs = H.open_mb_edit(ctx)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "document.querySelector('[data-el=sync]').textContent.includes('connected')", 20)
        # (the former t_basic.py) before "Apply": 14 entries, the import complete, on Discogs Writer W ✓ (in MusicBrainz), the rest ○
        H.settle(pg, 2500)
        groups = pg.locator('.dci-group .dci-gname').count()
        done_log = [x[9:] for x in pg.locator('#dci-log li').all_inner_texts() if x[9:].startswith('Import complete:')]
        m0 = dg.locator('.dci-dg-mark').all_inner_texts()
        print('0) vor Übernehmen:', groups, 'Einträge |', done_log, '|', m0)
        results.append(groups == 14 and len(done_log) == 1 and done_log[0].startswith('Import complete: 14 roles of 14 entries in the dashboard')
                       and m0 == ['✓'] + ['○'] * 11)
        H.stage_click(pg, least=3000)
        staged = ['✓ Writer W', '○ Writer W', '● ●Bass Man', '● ●Guitar Guy'] + [f'● {n}' for n in NAMES] + ['● Pub Co']
        m1 = marks_when(dg, staged, 0)
        print('1) nach Übernehmen:', m1)
        results.append(m1 == staged)
        missing = H.submit_staged(pg, leave_out=1)
        print('   absichtlich nicht angekommen:', missing)
        pg.goto(f'https://musicbrainz.org/release/{H.REL}')   # "Enter edit" leads to the release page
        H.with_companion(pg)
        done = ['✓ Writer W', '○ Writer W', '✓ ✓Bass Man', '✓ ✓Guitar Guy'] + [f'✓ {n}' for n in NAMES] + ['✗ Pub Co']
        m2 = marks_when(dg, done, 5000)
        t = dg.evaluate("[...document.querySelectorAll('.dci-dg-pending')].map(m => m.title)")
        items = H.STORE.data[f'statusMap:{H.REL}']['items']  # [companion 1.10.0] per release
        bm = [(i['role'], i['status'], i.get('note')) for i in items if i['artistId'] == 3001]
        print('2) Release-Seite:', m2, '\n   Tooltip ✗:', t[:1], '\n   Einträge Bass Man:', bm)
        results.append(m2 == done and len(t) == 1 and t[0].startswith('staged, but not (yet) in MusicBrainz – the edit may still be open 0/1')
                       and bm == [('Bass', 'mb', '')] and len(missing) == 1)
        pg.close()
        m3 = marks_when(dg, [], 12000)
        print('3) Release-Seite geschlossen:', m3)
        results.append(m3 == [])
        H.open_mb_release(ctx)
        m4 = marks_when(dg, done, 5000)
        print('4) später wieder geöffnet:', m4)
        results.append(m4 == done)
        print('Fehler:', errs, dgerr)
        results.append(not _real_errs(errs) and not _real_errs(dgerr))
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_artworkbox():
    """Credits Importer 3.72.0 (collected item Z-TST): the former smoke/t_artwork.py (until 3.71.0 compared with an old log), with its
    checks: the cover miniature on Discogs – none before the connection; connected: fixed, the cover's image, a frame of 3 px in
    MusicBrainz's colours, still at the top after scrolling (72 px); a click opens Discogs's image view ([Z-CPVA4] 1.17.0: the image
    large in the page, Esc closes it; [Z-BIGFRAME] (companion 1.26.0, with 3.231.0) in a frame of 4 px in the same colours); dragged 300 px left and 200 px down it moves without opening it, after reloading it is at the same place; folded: no image, the button "🖼"; the switch
    "Artwork" off: gone, on: there again; the MusicBrainz page closed: gone."""
    # ([3.280.0] the fixed waits kept here: the case times what it tests, or waits for another tab)
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        dg, dgerr = H.open_discogs(ctx)
        dg.wait_for_timeout(1500)
        n0 = dg.locator('#dci-artwork').count()
        pg, errs = H.open_mb_edit(ctx)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "document.querySelector('[data-el=sync]').textContent.includes('connected')", 20)
        dg.wait_for_timeout(2500)
        box = dg.locator('#dci-artwork')
        a = [n0, box.count(), box.locator('img').get_attribute('src') if box.count() else None,
             dg.evaluate("getComputedStyle(document.getElementById('dci-artwork')).position") if box.count() else None,
             dg.evaluate("(() => { const cs = getComputedStyle(document.getElementById('dci-artwork')); return [cs.borderTopWidth, cs.backgroundImage.includes('linear-gradient')]; })()") if box.count() else None]
        dg.evaluate("window.scrollTo(0, 2000)"); dg.wait_for_timeout(200)
        a.append(dg.evaluate("document.getElementById('dci-artwork').getBoundingClientRect().top"))
        print('A) vorher, verbunden, Bild, Lage, Rahmen, oben nach Scrollen:', a)
        results.append(a == [0, 1, 'https://i.discogs.com/cover-1234.png', 'fixed', ['3px', True], 72])
        dg.evaluate("window.__clicked = []; document.querySelectorAll('a[href*=\"/image/\"]').forEach(a => a.addEventListener('click', (e) => { e.preventDefault(); window.__clicked.push(a.getAttribute('href')); }))")
        box.locator('.dci-art-img').click(); dg.wait_for_timeout(200)
        # ([Z-CPVA4] 1.17.0) the click shows the image large in the page – Discogs's image view no longer opens; Esc closes it
        clicked = dg.evaluate("window.__clicked")
        big = dg.evaluate("(() => { const b = document.getElementById('dci-art-big'); return b ? b.querySelector('.dci-big-img').getAttribute('src') : null; })()")
        frame = dg.evaluate("""(() => { const w = document.querySelector('#dci-art-big .dci-big-wrap'); if (!w) return null; const cs = getComputedStyle(w);
          const i = document.querySelector('#dci-art-big .dci-big-img').getBoundingClientRect(); const r = w.getBoundingClientRect();
          return [cs.borderTopWidth, /linear-gradient\(135deg, rgb\(186, 71, 143\).*rgb\(235, 116, 59\)/.test(cs.backgroundImage), Math.round(i.left - r.left)]; })()""")
        dg.keyboard.press('Escape'); dg.wait_for_timeout(200)
        closed = dg.evaluate("!document.getElementById('dci-art-big')")
        print('B) Klick: groß im Tab, Discogs-Bildansicht, Esc schließt:', big, clicked, closed, '| Rahmen:', frame)
        results.append(big == 'https://i.discogs.com/cover-1234.png' and clicked == [] and closed and frame == ['4px', True, 4])
        # drag the box 300 px to the left and 200 px down: it moves, the cover view does not open, the place is kept
        r0 = dg.evaluate("(() => { const r = document.getElementById('dci-artwork').getBoundingClientRect(); return [r.left, r.top]; })()")
        dg.evaluate("window.__clicked = []")
        dg.mouse.move(r0[0] + 40, r0[1] + 40); dg.mouse.down(); dg.mouse.move(r0[0] - 100, r0[1] + 140, steps=8); dg.mouse.move(r0[0] - 260, r0[1] + 240, steps=8); dg.mouse.up()
        dg.wait_for_timeout(300)
        r1 = dg.evaluate("(() => { const r = document.getElementById('dci-artwork').getBoundingClientRect(); return [r.left, r.top]; })()")
        moved_ok = abs((r0[0] - r1[0]) - 300) < 3 and abs((r1[1] - r0[1]) - 200) < 3 and dg.evaluate("window.__clicked") == [] \
            and dg.evaluate("!document.getElementById('dci-art-big')")
        dg.reload(); H.with_companion(dg); dg.wait_for_timeout(3500)
        r2 = dg.evaluate("(() => { const b = document.getElementById('dci-artwork'); if (!b) return null; const r = b.getBoundingClientRect(); return [r.left, r.top]; })()")
        print('C) verschoben von', [round(x) for x in r0], 'nach', [round(x) for x in r1], '| nach Neuladen:', r2 and [round(x) for x in r2])
        results.append(bool(moved_ok and r2 and abs(r2[0] - r1[0]) < 3 and abs(r2[1] - r1[1]) < 3))
        box = dg.locator('#dci-artwork')
        box.locator('.dci-art-toggle').click(); dg.wait_for_timeout(200)
        d = [box.locator('.dci-art-img').is_visible(), box.locator('.dci-art-toggle').inner_text()]
        box.locator('.dci-art-toggle').click()
        H.nav_switch(pg, 'data-dg-artwork'); dg.wait_for_timeout(2500)
        d.append(dg.locator('#dci-artwork').count())
        H.nav_switch(pg, 'data-dg-artwork'); dg.wait_for_timeout(2500)
        d.append(dg.locator('#dci-artwork').count())
        H.nav_switch(pg, 'data-dg-release'); dg.wait_for_timeout(1500)
        pg.close(); dg.wait_for_timeout(12000)
        d.append(dg.locator('#dci-artwork').count())
        print('D) eingeklappt (Bild sichtbar, Knopf), Schalter aus, an, MB-Seite geschlossen:', d)
        results.append(d == [False, '🖼', 0, 1, 0])
        print('Fehler:', errs, dgerr)
        results.append(not _real_errs(errs) and not _real_errs(dgerr))
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_artnav():
    """Companion 1.15.0 (Credits Importer 3.103.0, collected item Z-CPVA): ‹ › in the cover miniature – the release's images of the page (the
    cover, two more of the release – one in the page's data with escaped slashes –; an image of another release and one of an artist
    left out): "1 / 3"; › twice: the second, the third ("3 / 3"); › once more: the first again; ‹: the third. The arrows do not move the
    box and open nothing; a click on the image opens Discogs's image view as before. One image only: no arrows. ([Z-CPVA2] 1.16.0) The
    second image shown: a click opens that one (the image itself, its image of the page having no link of its own)."""
    # ([3.280.0] the fixed waits kept here: the case times what it tests, or waits for another tab)
    import base64
    enc = lambda src: '/'.join(base64.b64encode(src.encode()).decode()[i:i + 16] for i in range(0, len(base64.b64encode(src.encode()).decode()), 16)) + '.jpeg'
    url = lambda src: f'https://i.discogs.com/sig{len(src)}/rs:fit/g:sm/q:90/h:150/w:150/{enc(src)}'
    IMGS = [url(f'discogs-database-images/R-{H.DISCOGS_ID}-1111-2.jpeg'), url(f'discogs-database-images/R-{H.DISCOGS_ID}-1111-3.jpeg'),
            url('discogs-database-images/R-999-1111-1.jpeg'), url('discogs-database-images/A-5-1111-1.jpeg')]
    orig = H.discogs_page

    def page():
        html = orig()
        extra = (f'<div class="more"><img src="{IMGS[0]}" width="40"><img src="{IMGS[2]}" width="40"><img src="{IMGS[3]}" width="40"></div>'
                 f'<script type="application/json" id="dsdata">{{"images":[{{"thumb":"{IMGS[1].replace("/", chr(92) + "/")}"}}]}}</script>')
        return html.replace('<section id="release-tracklist">', extra + '<section id="release-tracklist">')
    results = []
    try:
        H.discogs_page = page
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            dg, dgerr = H.open_discogs(ctx)
            dg.wait_for_timeout(1000)
            pg, errs = H.open_mb_edit(ctx)
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "document.querySelector('[data-el=sync]').textContent.includes('connected')", 20)
            dg.wait_for_timeout(2500)
            box = dg.locator('#dci-artwork')
            state = lambda: dg.evaluate("(() => { const b = document.getElementById('dci-artwork'); const n = b.querySelector('.dci-art-nav');"
                                        " return [n.hidden, b.querySelector('.dci-art-n').textContent, b.querySelector('img').getAttribute('src')]; })()")
            r0 = dg.evaluate("(() => { const r = document.getElementById('dci-artwork').getBoundingClientRect(); return [r.left, r.top]; })()")
            dg.evaluate("window.__clicked = []; document.querySelectorAll('a[href*=\"/image/\"]').forEach(a => a.addEventListener('click', (e) => { e.preventDefault(); window.__clicked.push(a.getAttribute('href')); }))")
            seq = [state()]
            for sel in ('.dci-art-next', '.dci-art-next', '.dci-art-next', '.dci-art-prev'):
                box.locator(sel).click()
                dg.wait_for_timeout(150)
                seq.append(state())
            r1 = dg.evaluate("(() => { const r = document.getElementById('dci-artwork').getBoundingClientRect(); return [r.left, r.top]; })()")
            arrows_clicked = dg.evaluate("window.__clicked")
            print('A)', seq, r0, r1, arrows_clicked)
            cover = f'https://i.discogs.com/cover-{H.DISCOGS_ID}.png'
            results.append([x[1] for x in seq] == ['1 / 3', '2 / 3', '3 / 3', '1 / 3', '3 / 3'] and not seq[0][0]
                           and [x[2] for x in seq] == [cover, IMGS[0], IMGS[1], cover, IMGS[1]] and r0 == r1 and arrows_clicked == [])
            # the status map comes again: the image chosen stays
            box.locator('.dci-art-next').click()
            dg.wait_for_timeout(2500)
            kept = state()
            # ([Z-CPVA4] 1.17.0) a click shows the image large in the page – no Discogs image view, no tab; Esc back
            BIG = "(() => { const b = document.getElementById('dci-art-big'); return b ? [b.querySelector('.dci-big-img').getAttribute('src'), b.querySelector('.dci-big-n').textContent, b.querySelector('.dci-big-tab').getAttribute('href')] : null; })()"
            box.locator('.dci-art-img').click()
            dg.wait_for_timeout(200)
            big1 = dg.evaluate(BIG)
            dg.keyboard.press('Escape')
            dg.wait_for_timeout(200)
            gone1 = dg.evaluate(BIG)
            clicked = dg.evaluate("window.__clicked")
            print('B)', kept, big1, gone1, clicked)
            results.append(kept[1] == '1 / 3' and big1 == [cover, '1 / 3', cover] and gone1 is None and clicked == [])
            # ([Z-CPVA2] 1.16.0 → 1.17.0) the second image shown: large it is that one, ↗ its address; › in the large view the third; ✕ back
            box.locator('.dci-art-next').click()
            dg.wait_for_timeout(150)
            box.locator('.dci-art-img').click()
            dg.wait_for_timeout(200)
            big2 = dg.evaluate(BIG)
            dg.click('#dci-art-big .dci-big-next')
            dg.wait_for_timeout(200)
            big3 = [dg.evaluate(BIG), state()[1]]
            dg.click('#dci-art-big .dci-big-close')
            dg.wait_for_timeout(200)
            print('   Z-CPVA2/4:', big2, big3, dg.evaluate(BIG))
            results.append(big2 == [IMGS[0], '2 / 3', IMGS[0]] and big3 == [[IMGS[1], '3 / 3', IMGS[1]], '3 / 3'] and dg.evaluate(BIG) is None and dg.evaluate("window.__clicked") == [])
            print('Fehler:', errs, dgerr)
            results.append(not _real_errs(errs) and not _real_errs(dgerr))
            b.close()
    finally:
        H.discogs_page = orig
    # one image only: ([Z-CPVA3] 1.17.0) the arrows greyed, "1 / 1" (before: none)
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        dg, dgerr = H.open_discogs(ctx)
        pg, errs = H.open_mb_edit(ctx)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "document.querySelector('[data-el=sync]').textContent.includes('connected')", 20)
        dg.wait_for_timeout(2500)
        one = dg.evaluate("(() => { const n = document.querySelector('#dci-artwork .dci-art-nav'); return [n.hidden, [...n.querySelectorAll('button')].map(b => b.disabled), n.querySelector('.dci-art-n').textContent]; })()")
        print('C)', one)
        results.append(one == [False, [True, True], '1 / 1'])
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_artapi3108():
    """Companion 1.17.0 (Credits Importer 3.108.0, Z-CPVA3, Z-CPVA4): the page holds only the cover – the other images of the release come
    from Discogs's API: "1 / 3"; ›: the API's second image; a click: large in the page (as wide as the tab), › there too; a click beside the
    image: back to the page. B) (review) the cover switched off while the images come: not drawn again by them.
    [Companion 1.27.0] (Credits Importer 3.264.0, Z-DGAUTH) Discogs' API answers only with an access now: the images come from the importer
    (which reads the release with the user's access) – the companion asks the API nothing (A, B: no request of the Discogs tab to it)."""
    # ([3.280.0] the fixed waits kept here: the case times what it tests, or waits for another tab)
    import base64
    enc = lambda src: '/'.join(base64.b64encode(src.encode()).decode()[i:i + 16] for i in range(0, len(base64.b64encode(src.encode()).decode()), 16)) + '.jpeg'
    url = lambda src: f'https://i.discogs.com/sig{len(src)}/rs:fit/g:sm/q:90/h:600/w:600/{enc(src)}'
    API = [url(f'discogs-database-images/R-{H.DISCOGS_ID}-2222-1.jpeg'), url(f'discogs-database-images/R-{H.DISCOGS_ID}-2222-2.jpeg')]
    orig = H.discogs_release

    def rel():
        d = orig()
        d['images'] = [{'type': 'primary', 'uri': API[0], 'resource_url': API[0], 'width': 600, 'height': 600},
                       {'type': 'secondary', 'uri': API[1], 'resource_url': API[1], 'width': 600, 'height': 598}]
        return d
    BIG = "(() => { const b = document.getElementById('dci-art-big'); if (!b) return null; const i = b.querySelector('.dci-big-img'); return [i.getAttribute('src'), b.querySelector('.dci-big-n').textContent, Math.round(i.getBoundingClientRect().width), document.documentElement.clientWidth]; })()"
    results = []
    try:
        H.discogs_release = rel
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            dg, dgerr = H.open_discogs(ctx)
            asked = []
            dg.on('request', lambda r: asked.append(r.url) if 'api.discogs.com' in r.url else None)
            dg.wait_for_timeout(1000)
            pg, errs = H.open_mb_edit(ctx)
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "document.querySelector('[data-el=sync]').textContent.includes('connected')", 20)
            H.wait_for(dg, "(document.querySelector('#dci-artwork .dci-art-n') || {}).textContent === '1 / 3'", 20)
            box = dg.locator('#dci-artwork')
            box.locator('.dci-art-next').click()
            dg.wait_for_timeout(150)
            n2 = dg.evaluate("[document.querySelector('#dci-artwork .dci-art-n').textContent, document.querySelector('#dci-artwork img').getAttribute('src')]")
            box.locator('.dci-art-img').click()
            dg.wait_for_timeout(300)
            b1 = dg.evaluate(BIG)
            dg.click('#dci-art-big .dci-big-next')
            dg.wait_for_timeout(200)
            b2 = dg.evaluate(BIG)
            dg.evaluate("document.getElementById('dci-art-big').dispatchEvent(new MouseEvent('click', { bubbles: true }))")
            dg.wait_for_timeout(200)
            gone = dg.evaluate(BIG)
            print('A)', n2, b1, b2, gone, '| API vom Discogs-Tab:', asked, '| Fehler:', errs, dgerr)
            results.append(n2 == ['2 / 3', API[0]] and b1 and b1[0] == API[0] and b1[1] == '2 / 3' and abs(b1[2] - b1[3]) <= 20
                           and b2 and b2[0] == API[1] and b2[1] == '3 / 3' and gone is None and not asked and not _real_errs(errs) and not _real_errs(dgerr))
            ctx.close()
            # B) (review) the cover switched off while the images still come ([1.27.0] a new list from the importer): no box again
            ctx = H.new_context(b)
            dg, dgerr = H.open_discogs(ctx)
            asked = []
            dg.on('request', lambda r: asked.append(r.url) if 'api.discogs.com' in r.url else None)
            dg.wait_for_timeout(1000)
            pg, errs = H.open_mb_edit(ctx)
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "document.querySelector('[data-el=sync]').textContent.includes('connected')", 20)
            H.wait_for(dg, "!!document.getElementById('dci-artwork')", 20)
            H.nav_switch(pg, 'data-dg-artwork'); dg.wait_for_timeout(2500)
            off = dg.evaluate("!!document.getElementById('dci-artwork')")
            H.STORE.set(f'artList:{H.DISCOGS_ID}', {'list': API + [url(f'discogs-database-images/R-{H.DISCOGS_ID}-2222-3.jpeg')], 'ts': 1})
            dg.wait_for_timeout(2000)
            back = dg.evaluate("!!document.getElementById('dci-artwork')")
            print('B) aus:', off, '| nach der neuen Liste:', back, '| API vom Discogs-Tab:', asked, '| Fehler:', errs, dgerr)
            results.append(off is False and back is False and not asked and not _real_errs(errs) and not _real_errs(dgerr))
            b.close()
    finally:
        H.discogs_release = orig
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_cocr3114():
    """Credits Importer 3.114.0, Companion 1.18.0 (collected item Z-COCR, S178): frames for the text from cover art drawn in the
    companion's large image on Discogs.
    A) The large image: a frame dragged across it – sent at once: the dashboard's window of the text from cover art opens with
       "Discogs, image 1: frame 1" and its text (until 3.113.0 / 1.17.0 nothing to draw).
    B) A second frame: added below, the first one's text (corrected by hand) stays.
    C) ✕ at the first in the window: gone there and in the large image; ✕ at the second in the large image: gone in the window.
    D) The MusicBrainz page closed, a frame drawn in the large image still open: it says that no dashboard is open – the release is
       linked to none on MusicBrainz here: "Search on MusicBrainz"."""
    # ([3.280.0] the fixed waits kept here: the case times what it tests, or waits for another tab)
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        # an image of real size (the harness serves 1 × 1 px)
        big_png = H.png_of(200, 150)
        ctx.route('https://i.discogs.com/**', lambda route: route.fulfill(body=big_png, content_type='image/png', headers={'Access-Control-Allow-Origin': '*'}))
        dg, dgerr = H.open_discogs(ctx)
        dg.wait_for_timeout(1500)
        pg, errs = H.open_mb_edit(ctx)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "document.querySelector('[data-el=sync]').textContent.includes('connected')", 20)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        pg.evaluate("window.__ocrTexts = [{ text: 'Bass – Frame Guy' }, { text: 'Drums – Second Guy' }]")
        dg.wait_for_timeout(2500)
        dg.locator('#dci-artwork .dci-art-img').click()
        dg.wait_for_timeout(300)

        def frame(x0, y0, x1, y1):
            r = dg.evaluate("(() => { const r = document.querySelector('#dci-art-big .dci-cocr-layer').getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })()")
            dg.mouse.move(r[0] + r[2] * x0, r[1] + r[3] * y0)
            dg.mouse.down()
            dg.mouse.move(r[0] + r[2] * (x0 + x1) / 2, r[1] + r[3] * (y0 + y1) / 2, steps=4)
            dg.mouse.move(r[0] + r[2] * x1, r[1] + r[3] * y1, steps=4)
            dg.mouse.up()
        SECTS = """[...document.querySelectorAll('#dci-ocr .dci-ocr-res')].map(s => [s.querySelector('h3').textContent.replace('✕', '').trim(),
          [...s.querySelectorAll('textarea')].map(t => t.value).join('|')])"""
        frame(0.1, 0.1, 0.6, 0.4)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-ocr .dci-ocr-res textarea')].some(t => /Frame Guy/.test(t.value))", 20)
        a = pg.evaluate(SECTS)
        nf = dg.evaluate("document.querySelectorAll('#dci-art-big .dci-cocr-frame').length")
        print('A)', a, nf)
        results.append(a == [['Discogs, image 1: frame 1', 'Bass – Frame Guy']] and nf == 1)
        pg.evaluate("""(() => { const t = document.querySelector('#dci-ocr .dci-ocr-res textarea'); t.value = 'Bass – Frame Guy (corrected)'; t.dispatchEvent(new Event('input', { bubbles: true })); })()""")
        frame(0.2, 0.5, 0.8, 0.9)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-ocr .dci-ocr-res textarea')].some(t => /Second Guy/.test(t.value))", 20)
        b2 = pg.evaluate(SECTS)
        print('B)', b2)
        results.append(b2 == [['Discogs, image 1: frame 1', 'Bass – Frame Guy (corrected)'], ['Discogs, image 1: frame 2', 'Drums – Second Guy']])
        pg.locator('#dci-ocr [data-ocr-cocr-del]').first.evaluate('b => b.click()')
        pg.wait_for_timeout(1500)
        c1 = [pg.evaluate(SECTS), dg.evaluate("[...document.querySelectorAll('#dci-art-big .dci-cocr-frame .dci-cocr-n')].map(n => n.textContent)")]
        dg.locator('#dci-art-big .dci-cocr-frame .dci-cocr-x').first.click()
        pg.wait_for_timeout(1500)
        c2 = pg.evaluate(SECTS)
        print('C)', c1, c2)
        results.append(c1 == [[['Discogs, image 1: frame 2', 'Drums – Second Guy']], ['2']] and c2 == [])
        errs0 = list(errs)  # (closing the page: the harness's synchronous request of its storage is refused – not the script's)
        pg.close()
        dg.wait_for_timeout(12000)
        # the large image still open: a frame drawn now finds no dashboard
        frame(0.3, 0.3, 0.7, 0.7)
        dg.wait_for_timeout(2500)
        d = dg.evaluate("(() => { const n = document.querySelector('#dci-art-big .dci-cocr-note'); const a = n && n.querySelector('a'); return [n ? n.textContent : null, a ? a.getAttribute('href') : null]; })()")
        print('D)', d)
        results.append(bool(d[0]) and ('No import dashboard' in d[0] or 'linked to no release' in d[0]) and bool(d[1]) and 'musicbrainz.org' in d[1])
        print('Fehler:', errs0, dgerr)
        results.append(not errs0 and not dgerr)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_yelljump3142():
    """Credits Importer 3.142.0 (collected item Z-YELLJUMP; answer of 2026-11-13 09:28): going through the footer's counter ‹ ● n › the
    Discogs page goes to the item's line and lights it up, as a click on its row does.
    A) The counter of the open items (Ghost Pub, a publisher MusicBrainz does not have): shown in the dashboard, its line highlighted on Discogs."""
    orig_page = H.discogs_page
    H.discogs_page = lambda: orig_page().replace('<li><span>Published By</span>', '<li><span>Published By</span> – <a href="/label/1005-x">Ghost Pub</a></li><li><span>Published By</span>', 1)
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        dg, dgerr = H.open_discogs(ctx)
        pg, errs = H.open_mb_edit(ctx)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "document.querySelector('[data-el=sync]').textContent.includes('connected')", 20)
        H.wait_for(pg, "!!document.querySelector('[data-act=yell-next].dci-yell-n:not([disabled])')", 20)
        H.settle(dg, 1500)
        dg.evaluate("document.querySelectorAll('.dci-discogs-highlight').forEach(x => x.classList.remove('dci-discogs-highlight'))")
        # (through the items until one is on the Discogs page – a company Discogs's page does not show has no line there)
        got = []
        for _ in range(8):
            pg.locator('[data-act=yell-next].dci-yell-n:not([disabled])').first.click()
            H.settle(pg, 300)
            flashed = pg.evaluate("(() => { const f = document.querySelector('.dci-flash'); const g = f && f.closest('section.dci-group'); return g ? g.querySelector('.dci-gname strong').textContent.trim() : null; })()")
            hl = None
            for _ in range(15):
                hl = dg.evaluate("(h => h ? h.textContent.replace(/\\s+/g, ' ').trim() : null)(document.querySelector('.dci-discogs-highlight'))")
                if hl:
                    break
                H.settle(dg, 200)
            got.append([flashed, hl])
            if hl and flashed and flashed.split()[-1] in hl:
                break
            dg.evaluate("document.querySelectorAll('.dci-discogs-highlight').forEach(x => x.classList.remove('dci-discogs-highlight'))")
        print('A) im Dashboard → auf Discogs:', got)
        results.append(any(f and h and f.split()[-1] in h for f, h in got))
        H.discogs_page = orig_page
        real = [e for e in errs + dgerr if 'Synchronous XHR in page dismissal' not in e]
        print('Fehler:', real)
        results.append(not real)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_jump3144():
    """Credits Importer 3.144.0 (collected item Z-JUMP; answers of 2026-11-13 16:15, 16:22, 2026-11-14 11:11): the pointer on a track or a
    mark of the source page (a tab beside the dashboard) lights its row up but no longer moves the dashboard.
    A) "hover-track" (track 3): its row of the works matrix highlighted, the dashboard where it was (until 3.143.0 it jumped to it).
    B) "focus-row" of a hover (a mark): the row lit up, the dashboard where it was.
    C) ⚙ Settings → Discogs & Bandcamp: "In the dashboard" with "Track highlight", "Jump along in the dashboard" (off) and "Click
       switches"; switched on: the dashboard scrolls to the track's row again (stored, `dci-dg-jump`)."""
    results = []
    ST = "Math.round(document.querySelector('#dci-overlay [data-el=body]').scrollTop)"
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 1000)
        rid = H.discogs_release()['id']
        send = lambda m: pg.evaluate("(m) => document.dispatchEvent(new CustomEvent('dci:from-discogs', { detail: JSON.stringify(m) }))", m)
        pg.evaluate("document.querySelector('#dci-overlay [data-el=body]').scrollTop = 0")
        H.settle(pg, 200)
        send({'type': 'hover-track', 'releaseId': rid, 'position': '3'})
        H.settle(pg, 400)
        a = [pg.evaluate(ST), pg.evaluate("document.querySelectorAll('#dci-overlay .dci-mx-hover').length")]
        row = pg.evaluate("(() => { const tr = document.querySelector('#dci-overlay tr[data-row]'); return tr ? tr.dataset.row : null; })()")
        send({'type': 'focus-row', 'releaseId': rid, 'row': row, 'hover': True})
        H.settle(pg, 300)
        bb = [pg.evaluate(ST), pg.evaluate(f"document.querySelector('#dci-overlay tr[data-row=\"{row}\"]').classList.contains('dci-flash')")]
        print('A)', a, '| B)', bb)
        results.append(a == [0, 1] and bb == [0, True])
        H.open_settings(pg, 'discogs')
        c = pg.evaluate("""(() => { const s = document.querySelector('[data-el=settings]'); const hs = [...s.querySelectorAll('h4.dci-set-h')].map(h => h.textContent.trim());
          const j = s.querySelector('[data-dg-jump]'); return [hs, j ? (j.checked ?? j.getAttribute('aria-pressed')) : null]; })()""")
        pg.locator('[data-el=settings] [data-dg-jump]').evaluate('b => b.click()')
        H.settle(pg, 300)
        stored = pg.evaluate("localStorage.getItem('dci-dg-jump')")
        pg.locator('.dci-head [data-act=settings-open]').evaluate('b => b.click()')
        H.settle(pg, 300)
        pg.evaluate("document.querySelector('#dci-overlay [data-el=body]').scrollTop = 0")
        send({'type': 'hover-track', 'releaseId': rid, 'position': '3'})
        H.settle(pg, 400)
        moved = pg.evaluate(ST)
        print('C)', c, '| gespeichert:', stored, '| danach:', moved)
        results.append('On the source page' in c[0] and 'In the dashboard' in c[0] and c[1] in (False, 'false') and stored == 'true' and moved > 0)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_rollcall128():
    """Companion 1.28.0 (Credits Importer 3.265.0, collected item Z-COMPSTALE): the roll call. A Discogs tab in the background whose entry stayed
    in the storage – its "pagehide" lost by the manager (the page left in the same tab, for MusicBrainz) – counted as open for ten minutes:
    the head said "Companion" connected without any Discogs tab.
    A) Such an entry (in the background, no beat for a minute): asked (the key "rollCall"), no answer – after 3 s it counts as closed, its
       entry goes, the head says "no Discogs tab".
    B) A real Discogs tab in the background (its beats slowed down: none of its own after the first): asked once its beat is 15 s old, it
       answers at once (a beat) – still connected, its entry kept. ↻: asked first, then reloaded (the command for this tab).
    C) ↻ with an entry in the background that does not answer (its beat 5 s old: not asked yet): asked, no answer – nothing reloaded, the entry
       gone, "no Discogs tab"."""
    # ([3.280.0] the fixed waits kept here: the case times what it tests, or waits for another tab)
    import time
    SYNC = "document.querySelector('[data-el=sync]').textContent"
    results = []

    def clear():
        for k in [k for k in list(H.STORE.data) if k.startswith('tab:') or k in ('cmd', 'rollCall')]:
            H.STORE.delete(k)

    def fake(tid, age):
        now = int(time.time() * 1000)
        H.STORE.set(f'tab:{tid}', {'id': tid, 'site': 'discogs', 'ts': now - age, 'visible': False, 'lastVisible': now - age - 5000,
                                   'releaseId': str(H.DISCOGS_ID), 'releaseIds': [str(H.DISCOGS_ID)]})

    def editor(ctx):
        pg, errs = H.open_mb_edit(ctx)
        pg.wait_for_selector('#dci-open', timeout=20000)
        return pg, errs

    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        # A)
        ctx = H.new_context(b)
        pg, errs = editor(ctx)
        clear()
        fake('zzgone01', 60000)
        H.open_dashboard(pg)
        H.wait_for(pg, f"{SYNC}.includes('no Discogs tab')", 20)
        txt = pg.evaluate(SYNC)
        print('A) Kopf:', txt, '| Eintrag:', 'tab:zzgone01' in H.STORE.data, '| gefragt:', H.STORE.data.get('rollCall'))
        results.append('no Discogs tab' in txt and 'tab:zzgone01' not in H.STORE.data and bool(H.STORE.data.get('rollCall')) and not _real_errs(errs))
        ctx.close()
        # B)
        clear()
        ctx = H.new_context(b)
        dg = ctx.new_page()
        dgerr = H.errors_of(dg)
        dg.goto(f'https://www.discogs.com/release/{H.DISCOGS_ID}-Test-Band-Testalbum')
        # (a tab in the background: hidden, the timer of its beats as slow as a browser makes it – here none)
        dg.evaluate("""() => { const si = window.setInterval; window.setInterval = function (fn, ms, ...a) { return fn && fn.name === 'beat' ? 0 : si.call(this, fn, ms, ...a); };
          Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'hidden' }); Object.defineProperty(document, 'hidden', { configurable: true, get: () => true }); }""")
        H.with_companion(dg)
        dg.wait_for_timeout(500)
        tid = dg.evaluate("sessionStorage.getItem('dci-tab-id')")
        pg, errs = editor(ctx)
        H.open_dashboard(pg)
        H.wait_for(pg, f"{SYNC}.includes('connected')", 20)
        t0 = H.STORE.data.get(f'tab:{tid}', {}).get('ts', 0)
        pg.wait_for_timeout(21000)
        tab = H.STORE.data.get(f'tab:{tid}') or {}
        txt = pg.evaluate(SYNC)
        roll = H.STORE.data.get('rollCall') or {}
        print('B) Kopf:', txt, '| Eintrag:', bool(tab), tab.get('visible'), '| beantwortet:', tab.get('ts', 0) > t0, '| gefragt:', roll.get('ts', 0) > t0)
        results.append('connected' in txt and tab and tab.get('visible') is False and tab.get('ts', 0) > t0 and roll.get('ts', 0) > t0 and not _real_errs(errs) and not _real_errs(dgerr))
        H.STORE.delete('cmd')
        pg.evaluate("document.querySelector('.dci-head [data-sync-reload]').click()")
        for _ in range(40):
            if (H.STORE.data.get('cmd') or {}).get('target'):
                break
            pg.wait_for_timeout(200)
        cmd = H.STORE.data.get('cmd') or {}
        print('   ↻:', cmd.get('type'), cmd.get('target') == tid)
        results.append(cmd.get('type') == 'reload' and cmd.get('target') == tid)
        ctx.close()
        # C)
        clear()
        ctx = H.new_context(b)
        pg, errs = editor(ctx)
        clear()
        fake('zzgone02', 5000)
        H.open_dashboard(pg)
        H.wait_for(pg, f"{SYNC}.includes('connected')", 20)
        kept = 'tab:zzgone02' in H.STORE.data
        pg.evaluate("document.querySelector('.dci-head [data-sync-reload]').click()")
        H.wait_for(pg, f"{SYNC}.includes('no Discogs tab')", 12)
        txt = pg.evaluate(SYNC)
        cmd = H.STORE.data.get('cmd') or {}
        print('C) vorher da:', kept, '| Kopf:', txt, '| Eintrag:', 'tab:zzgone02' in H.STORE.data, '| Befehl:', cmd)
        results.append(kept and 'no Discogs tab' in txt and 'tab:zzgone02' not in H.STORE.data and cmd.get('target') != 'zzgone02' and not _real_errs(errs))
        ctx.close()
        clear()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_asleep129():
    """Companion 1.29.0 (Credits Importer 3.267.0, collected item Z-TABSLEEP, rule S703): a tab the browser froze is "asleep", not closed.
    A) A Discogs tab in the background, its beats slowed (none of its own), then frozen (the event "freeze"): its entry says asleep; the head
       says "Discogs tab asleep" (half moon, its tooltip how to wake it), no ↻, no "Load the release there", "open in background" there.
    B) A jump (the dashboard's "show"): "Discogs tab asleep – click on it to wake it" (in the log) instead of nothing.
    C) An entry asleep that does not answer the roll call (its beat a minute old): kept – still asleep.
    D) Woken (the event "resume"): connected again.
    E) S703 off: "no Discogs tab" (as with Companion 1.28.0)."""
    import time
    SYNC = "document.querySelector('[data-el=sync]').textContent"
    BADGE = """(() => { const b = document.querySelector('.dci-head .dci-sync-badge'); if (!b) return null;
      return { state: b.dataset.state, tip: b.title || b.dataset.dciTip || '', reload: !!document.querySelector('.dci-head [data-sync-reload]'),
        load: !!document.querySelector('.dci-head [data-act=sync-load]'), open: !!document.querySelector('.dci-head [data-act=sync-open]') }; })()"""
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    results = []

    def clear():
        for k in [k for k in list(H.STORE.data) if k.startswith('tab:') or k in ('cmd', 'rollCall')]:
            H.STORE.delete(k)

    def editor(ctx):
        pg, errs = H.open_mb_edit(ctx)
        pg.wait_for_selector('#dci-open', timeout=20000)
        return pg, errs

    def hidden_discogs(ctx):
        dg = ctx.new_page()
        dgerr = H.errors_of(dg)
        dg.goto(f'https://www.discogs.com/release/{H.DISCOGS_ID}-Test-Band-Testalbum')
        dg.evaluate("""() => { const si = window.setInterval; window.setInterval = function (fn, ms, ...a) { return fn && fn.name === 'beat' ? 0 : si.call(this, fn, ms, ...a); };
          Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => 'hidden' }); Object.defineProperty(document, 'hidden', { configurable: true, get: () => true }); }""")
        H.with_companion(dg)
        H.settle(dg, 500)
        return dg, dgerr, dg.evaluate("sessionStorage.getItem('dci-tab-id')")

    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        # A), B), D)
        clear()
        ctx = H.new_context(b)
        dg, dgerr, tid = hidden_discogs(ctx)
        pg, errs = editor(ctx)
        H.open_dashboard(pg)
        H.wait_for(pg, f"{SYNC}.includes('connected')", 20)
        dg.evaluate("document.dispatchEvent(new Event('freeze'))")
        H.wait_for(pg, f"{SYNC}.includes('asleep')", 15)
        entry = H.STORE.data.get(f'tab:{tid}') or {}
        a = pg.evaluate(BADGE)
        print('A) Eintrag schläft:', bool(entry.get('asleep')), '| Kopf:', pg.evaluate(SYNC), a)
        results.append(bool(entry.get('asleep')) and a and a['state'] == 'asleep' and 'click on that tab to wake it' in a['tip'].lower() and not a['reload'] and not a['load'] and a['open'])
        pg.evaluate("window.__res = []; document.addEventListener('dci:from-discogs', (e) => { const m = JSON.parse(e.detail); if (m.type === 'result') window.__res.push(m.found); })")
        pg.evaluate("""(rid) => document.dispatchEvent(new CustomEvent('dci:to-discogs', { detail: JSON.stringify({ type: 'show', site: 'discogs', releaseId: rid,
          artistName: 'Bass Man', role: 'Bass', id: 'zz:test1' }) }))""", str(H.DISCOGS_ID))
        H.settle(pg, 1500)
        # ([F-TESTFLAKY] 3.296.0) the answer itself is waited for – a quiet page does not say that it was written
        H.wait_ok(pg, "(window.__res || []).length > 0", 10)
        cmd = H.STORE.data.get('cmd') or {}
        res = pg.evaluate("window.__res")
        print('B) Antwort:', res, '| Befehl an den schlafenden Tab:', cmd.get('target') == tid)
        results.append(res == ['asleep'] and cmd.get('target') != tid)
        dg.evaluate("document.dispatchEvent(new Event('resume'))")
        H.wait_for(pg, f"{SYNC}.includes('connected')", 15)
        print('D) geweckt:', pg.evaluate(SYNC), '| Eintrag:', (H.STORE.data.get(f'tab:{tid}') or {}).get('asleep'))
        results.append('connected' in pg.evaluate(SYNC) and not (H.STORE.data.get(f'tab:{tid}') or {}).get('asleep') and not _real_errs(errs) and not _real_errs(dgerr))
        ctx.close()
        # C), E)
        for off in (False, True):
            clear()
            H.RULES_OFF = ['S703'] if off else []
            try:
                ctx = H.new_context(b)
                pg, errs = editor(ctx)
                clear()
                now = int(time.time() * 1000)
                H.STORE.set('tab:zzsleep01', {'id': 'zzsleep01', 'site': 'discogs', 'ts': now - 60000, 'visible': False, 'lastVisible': now - 70000, 'asleep': now - 60000,
                                              'releaseId': str(H.DISCOGS_ID), 'releaseIds': [str(H.DISCOGS_ID)]})
                H.open_dashboard(pg)
                H.settle(pg, 9000)
                txt = pg.evaluate(SYNC)
                # ([F-TESTFLAKY] 3.296.0) what the head says is waited for – a quiet page does not say that it was written
                H.wait_ok(pg, "/%s/.test(%s)" % ('no Discogs tab' if off else 'asleep', SYNC), 15)
                txt = pg.evaluate(SYNC)
                kept = 'tab:zzsleep01' in H.STORE.data
            finally:
                H.RULES_OFF = []
            print('E) aus:' if off else 'C) nicht geantwortet:', txt, '| Eintrag:', kept)
            results.append(kept and ('no Discogs tab' in txt if off else 'asleep' in txt) and not _real_errs(errs))
            ctx.close()
        clear()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


run_cases(globals())
