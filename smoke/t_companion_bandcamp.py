"""Companion on Bandcamp: the Bandcamp view, credits switched off, dates and track groups underlined (Credits Importer 3.31.1: the tests of this topic as cases, collected item 103).

Cases: bcview, bcoff, textmarks – each the former smoke/t_<case>.py, unchanged; multibc (3.38.9), ytview (3.42.8, companion 1.11.0); `python3 t_companion_bandcamp.py <case> …` runs only those."""
import harness as H  # noqa: F401 – used by the cases
from caserun import run_cases, sync_playwright  # noqa: F401 – the shared browser


def case_bcview():
    """Credits Importer 3.17.0 / Companion 1.8.0: the Bandcamp view (collected items 4 and 7).
    A) Bandcamp loaded (digital release), a Discogs tab open but no Bandcamp tab: the view names Bandcamp ("no Bandcamp
       tab"), "open in background" opens the album; the Discogs tab gets no marks.
    B) A Bandcamp tab on another album: "a Bandcamp tab is open, but on another page" – "Load the release there" loads the
       album; then "connected".
    C) Status marks only in the credits, before each part of a line: "Written by Jane Roe, mixed by Bob Mix" two marks,
       "Mixed and mastered by Mark Master" two marks at the same place, none for "Thanks Mom."; (Companion 1.14.0, Z-BCAM) in the
       "about" text one, before "Recorded at Loft in Cologne …" (also when Bandcamp shortened it: "more"; until 1.13.0 none there).
    D) A click on a mark shows its row in the dashboard ("From Bandcamp: …") – since 3.17.5 with "Click switches" off (on, a
       click switches the credit, see t_bcoff.py).
    E) A row jumps to its part of the line; a place from the "about" text marks only its sentence (the shortened text is
       opened), the row says "From the “about” text"; a track of the works matrix highlights its row of the track table;
       the pointer on a track of the Bandcamp page highlights its row in the works matrix.
    F) Credits of track pages: the row links its track pages ("From the track page: 2"); a jump loads the track page,
       which has a mark for its own credit only; the same place on two track pages is one row for both tracks (since
       3.16.1 the tracks had not been joined). Back on the album: staged credits ● ; after "Enter edit" the MB release page
       checks them: ✓.
    G) The menu: topic "Discogs and Bandcamp view" ([3.30.5] "Source pages"), "Bandcamp status", no cover button; an old companion (before 1.8.0):
       "needs the companion script 1.8.0"."""
    import re

    H.attr(9120, 'trumpet', 14, 14)
    H.attr(9121, 'viola', 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    BAND = 'https://testband.bandcamp.com'
    ALBUM = f'{BAND}/album/testalbum'
    OTHER = f'{BAND}/album/other'
    H.ARTISTS[3040] = (H.uid('dddddddd', 40), 'Test Band')
    H.BC_ARTISTS[BAND + '/'] = H.ARTISTS[3040]
    H.RELEASE_AC[:] = [(H.ARTISTS[3040][0], 'Test Band', 'Test Band', '')]
    CREDITS = ('Written by Jane Roe, mixed by Bob Mix\nMixed and mastered by Mark Master\nTest Band – guitar\nTrumpet: Peter Evans\n'
               'Thanks Mom.\nPhotography Tom Barrett')
    ABOUT = ('This album took a long time to make, and it went through many rooms and many hands before it was done. '
             '\nRecorded at Loft in Cologne, june 16/17 2018. It was a warm summer.')
    TRACK_CREDITS = {1: 'Recorded at Studio X', 2: 'Viola: Anna Viola', 3: 'Recorded at Studio X'}
    TRACKS = [{'track_num': i + 1, 'title': t, 'title_link': f'/track/song-{i + 1}', 'duration': 180.0} for i, t in enumerate(H.TITLES)]
    H.BC_PAGES[ALBUM] = H.bc_html({'artist': 'Test Band', 'current': {'title': 'Testalbum', 'credits': CREDITS, 'about': ABOUT,
                                   'release_date': '01 Jan 2020 00:00:00 GMT'}, 'trackinfo': TRACKS}, ALBUM, about_cut=60, credits_cut=70)
    for i, t in enumerate(TRACKS):
        url = f'{BAND}{t["title_link"]}'
        H.BC_PAGES[url] = H.bc_html({'artist': 'Test Band', 'album_url': '/album/testalbum', 'current': {'title': t['title'], 'credits': TRACK_CREDITS.get(i + 1, '')},
                                     'trackinfo': [t]}, url)
    H.BC_PAGES[OTHER] = H.bc_html({'artist': 'Test Band', 'current': {'title': 'Other', 'credits': 'Bass: Nobody'}, 'trackinfo': TRACKS[:1]}, OTHER)
    orig_ws = H.ws_release


    def ws():
        d = orig_ws()
        d['relations'].append({'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}})
        for m in d['media']:
            m['format'] = 'Digital Media'
        return d


    H.ws_release = ws
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    SYNC = "document.querySelector('[data-el=sync] .dci-syncstatus').textContent.replace(/\\s+/g, ' ').trim()"
    MARKS = """(sel) => { const root = document.querySelector(sel); if (!root) return null;
  return [...root.querySelectorAll('.dci-dg-mark')].map(m => { const r = document.createRange(); r.setStartAfter(m); r.setEnd(root, root.childNodes.length);
    const f = r.cloneContents(); f.querySelectorAll('.dci-dg-mark, .dci-bc-off').forEach(x => x.remove());
    return [m.textContent, f.textContent.replace(/\\s+/g, ' ').trim().slice(0, 16), m.title.split(':')[0]]; }); }"""
    HL = "[...document.querySelectorAll('.dci-bc-hl')].map(x => x.textContent).join('').replace(/\\s+/g, ' ').trim()"
    results = []


    def marks(bc, sel='.tralbum-credits'):
        return bc.evaluate(f"({MARKS})('{sel}')")


    def row_of(pg, name, role):
        return pg.evaluate("""([n, r]) => { const g = [...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === n);
      const tr = g && [...g.querySelectorAll('tr.dci-row')].find(t => t.querySelector('.dci-drole').dataset.raw.trim() === r); return tr ? tr.dataset.row : null; }""", [name, role])


    def poll(pg, js, timeout=20):
        """Waits for a condition on a page that may be loading another page meanwhile."""
        for _ in range(timeout * 5):
            try:
                if pg.evaluate(js):
                    return True
            except Exception:
                pass
            H.settle(pg, 200)
        raise TimeoutError(js)


    def jump(pg, bc, name, role, wait="!!document.querySelector('.dci-bc-hl')"):
        rid = row_of(pg, name, role)
        bc.evaluate("document.querySelectorAll('.dci-bc-hl').forEach(x => x.classList.remove('dci-bc-hl'))")
        pg.locator(f'tr[data-row="{rid}"] .dci-drole').click()
        poll(bc, wait)
        H.settle(bc, 300)
        return bc.evaluate(HL)


    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        dg, dgerr = H.open_discogs(ctx)
        pg, errs = H.open_mb_edit(ctx, companion=True, gm_xhr=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, f"{LOGS}.some(x => /Import complete/.test(x))", 60)
        H.settle(pg, 3500)
        # A) no Bandcamp tab yet
        a1 = pg.evaluate(SYNC)
        pg.locator('[data-el=sync] [data-act=sync-open]').click()
        H.settle(pg, 300)
        opened = pg.evaluate("window.__opened || []")
        dg_marks = dg.evaluate("document.querySelectorAll('.dci-dg-mark').length")
        print('A) Ansicht:', a1, '| geöffnet:', opened, '| Marken auf Discogs:', dg_marks)
        results.append(a1.startswith('Script Companion: no Bandcamp tab') and ALBUM in opened and dg_marks == 0)
        # B) a Bandcamp tab on another album, then "Load the release there"
        bc, bcerr = H.open_bandcamp(ctx, OTHER)
        H.wait_for(pg, f"{SYNC}.includes('on another page')", 20)
        b1 = pg.evaluate(SYNC)
        pg.locator('[data-el=sync] [data-act=sync-load]').click()
        poll(bc, f"location.href === '{ALBUM}'")
        H.wait_for(pg, f"{SYNC}.includes('connected')", 20)
        b2 = pg.evaluate(SYNC)
        print('B) andere Seite:', b1, '| danach:', b2)
        results.append(b1.startswith('Script Companion: a Bandcamp tab is open, but on another page') and b2.startswith('Script Companion: connected'))
        # C) the marks
        poll(bc, "document.querySelectorAll('.tralbum-credits .dci-dg-mark').length >= 7")
        H.settle(bc, 500)
        c1 = marks(bc)
        c_about = bc.evaluate("[...document.querySelectorAll('.tralbum-about .dci-dg-mark')].filter(m => !m.classList.contains('dci-bc-textmark') && /^[○●✓✗–!]$/.test(m.textContent)).length")
        shown = bc.evaluate("[...document.querySelectorAll('.tralbum-credits .bcTruncateMore')].map(x => x.style.display)")
        print('C) Marken:', c1)
        print('   im about-Text:', c_about, '| gekürzte Credits geöffnet:', shown)
        want = [['○', 'Written by Jane ', 'Written By'], ['○', 'mixed by Bob Mix', 'Mixed By'], ['○', 'Mixed and master', 'Mixed By'],
                ['○', 'Mixed and master', 'Mastered By'], ['○', 'Test Band – guit', 'guitar'], ['○', 'Trumpet: Peter E', 'Trumpet'],
                ['○', 'Photography Tom ', 'Photography By']]
        results.append(c1 == want and c_about == 1 and shown == [''])
        # D) a click on a mark: its row in the dashboard (3.17.5: with "Click switches" off)
        H.nav_switch(pg, 'data-click-toggle')
        poll(bc, "document.querySelector('.tralbum-credits .dci-dg-mark').title.includes('click to show it')")
        bc.locator('.tralbum-credits .dci-dg-mark').nth(1).click()
        H.wait_for(pg, f"{LOGS}.some(x => /From Bandcamp: Bob Mix/.test(x))", 15)
        d1 = [x for x in pg.evaluate(LOGS) if 'From Bandcamp' in x]
        flash = pg.evaluate("[...document.querySelectorAll('tr.dci-flash')].map(t => t.querySelector('.dci-drole').dataset.raw.trim())")
        print('D) Protokoll:', d1, '| hervorgehoben:', flash)
        results.append(d1 == ['From Bandcamp: Bob Mix – Mixed By'] and flash == ['Mixed By'])
        H.nav_switch(pg, 'data-click-toggle')
        # E) jumps: a part of a line, a sentence of the "about" text, a track
        e1 = jump(pg, bc, 'Peter Evans', 'Trumpet')
        e2 = jump(pg, bc, 'Bob Mix', 'Mixed By')
        e3 = jump(pg, bc, 'Mark Master', 'Mastered By')
        e4 = jump(pg, bc, 'Loft', 'Recorded At')
        about_open = bc.evaluate("[...document.querySelectorAll('.tralbum-about .bcTruncateMore')].map(x => x.style.display)")
        hint = pg.evaluate("""(() => { const g = [...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === 'Loft');
      return g ? [...g.querySelectorAll('.dci-sub')].map(x => x.textContent.trim()).filter(t => /about/.test(t)) : null; })()""")
        H.wait_for(pg, f"{SYNC}.includes('credit highlighted')", 10)
        print('E) Sprünge:', [e1, e2, e3, e4], '| about geöffnet:', about_open, '| Hinweis:', hint, '|', pg.evaluate(SYNC))
        pg.locator('.dci-matrix tr[data-work="1"]').first.click(position={'x': 5, 'y': 5})
        H.wait_for(bc, "!!document.querySelector('tr.track_row_view.dci-discogs-highlight')", 15)
        e5 = bc.evaluate("document.querySelector('tr.track_row_view.dci-discogs-highlight').getAttribute('rel')")
        bc.locator('tr[rel="tracknum=3"] .track-title').hover()
        H.wait_for(pg, "!!document.querySelector('.dci-matrix tr.dci-mx-hover')", 15)
        e6 = pg.evaluate("document.querySelector('.dci-matrix tr.dci-mx-hover').dataset.work")
        print('   Track:', e5, '| Maus auf Track 3 → Matrix-Zeile', e6)
        results.append(e1 == 'Trumpet: Peter Evans' and e2 == 'mixed by Bob Mix' and e3 == 'Mixed and mastered by Mark Master'
                       and e4 == 'Recorded at Loft in Cologne, june 16/17 2018.' and about_open == [''] and [h.replace('ⓘ', '').strip() for h in (hint or [])] == ['From the “about” text']  # ((3.251.0, S651) with ⓘ)
                       and e5 == 'tracknum=2' and e6 == '2')
        # F) track pages
        links = pg.evaluate("""(() => [...document.querySelectorAll('.dci-bcpages')].map(d => [d.closest('section').querySelector('.dci-gname strong').textContent.trim(),
      d.textContent.replace(/\\s+/g, ' ').trim(), [...d.querySelectorAll('a')].map(a => a.href)]))()""")
        studio = pg.evaluate("""(() => { const g = [...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === 'Studio X');
      return g ? [...g.querySelectorAll('tr.dci-row')].map(t => t.querySelector('.dci-drole').dataset.raw.trim() + ' · ' + t.querySelector('[data-tcount]').textContent.trim()) : null; })()""")
        print('F) Track-Seiten:', links, '| Studio X:', studio)
        f1 = jump(pg, bc, 'Anna Viola', 'Viola', "location.pathname === '/track/song-2' && !!document.querySelector('.dci-bc-hl')")
        poll(bc, "document.querySelectorAll('.tralbum-credits .dci-dg-mark').length >= 1")
        f2 = marks(bc)
        print('   Sprung auf die Track-Seite:', bc.evaluate("location.pathname"), f1, '| Marken dort:', f2)
        results.append(links == [['Anna Viola', 'From the track page: 2', [f'{BAND}/track/song-2']],
                                 ['Studio X', 'From the track pages: 1, 3', [f'{BAND}/track/song-1', f'{BAND}/track/song-3']]]
                       and studio is not None and len(studio) == 1 and studio[0].startswith('Recorded At · 2')
                       and f1 == 'Viola: Anna Viola' and f2 == [['○', 'Viola: Anna Viol', 'Viola']])
        # back on the album, staged, then checked on the release page
        f3 = jump(pg, bc, 'Peter Evans', 'Trumpet', "location.pathname === '/album/testalbum' && !!document.querySelector('.dci-bc-hl')")
        pg.click('[data-act=apply]')
        H.wait_for(bc, "[...document.querySelectorAll('.tralbum-credits .dci-dg-mark')].some(m => m.textContent === '●')", 20)
        f4 = [m for m in marks(bc) if m[0] != '○']
        H.submit_staged(pg)
        pg.goto(f'https://musicbrainz.org/release/{H.REL}')
        H.with_companion(pg)
        H.wait_for(bc, "[...document.querySelectorAll('.tralbum-credits .dci-dg-mark')].some(m => m.textContent === '✓')", 30)
        f5 = [m for m in marks(bc) if m[0] != '○']
        print('   zurück:', f3, '| vorgemerkt:', f4, '| nach „Enter edit“:', f5)
        results.append(f3 == 'Trumpet: Peter Evans' and f4 == [['●', 'Test Band – guit', 'guitar']] and f5 == [['✓', 'Test Band – guit', 'guitar']])
        dg_url = dg.evaluate("location.pathname")
        print('   Discogs-Tab:', dg_url, '| Marken:', dg.evaluate("document.querySelectorAll('.dci-dg-mark').length"))
        results.append(dg_url == f'/release/{H.DISCOGS_ID}-Test-Band-Testalbum' and dg.evaluate("document.querySelectorAll('.dci-dg-mark').length") == 0)
        # the harness' shared storage (synchronous requests) cannot be written while a page is left: not an error of the scripts
        real = lambda es: [e for e in es if 'Synchronous XHR in page dismissal' not in e]
        print('Fehler:', real(errs), real(bcerr), real(dgerr))
        results.append(not real(errs) and not real(bcerr) and not real(dgerr))
        b.close()

        # G) the menu, and an old companion
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, f"{LOGS}.some(x => /Import complete/.test(x))", 60)
        pg.evaluate("""document.dispatchEvent(new CustomEvent('dci:from-discogs', { detail: JSON.stringify({ type: 'status', tabs: 1,
      target: { id: 'x', visible: true, releaseId: '1234' }, releases: ['1234'] }) }))""")
        H.settle(pg, 300)
        g1 = pg.evaluate(SYNC)
        pg.locator('.dci-head [data-act=settings-open]').click()
        pg.locator('[data-act=settings-topic][data-topic=discogs]').click()
        H.settle(pg, 300)
        # [3.25.0] the topic is a tab, its content the pane
        g2 = pg.evaluate("""(() => { const s = document.querySelector('[data-el=settings]'); const t = s.querySelector('.dci-set-pane');
      return [s.querySelector('[data-act=settings-topic][data-topic=discogs]').textContent.trim(), t.querySelector('[data-dg-status]').closest('label').textContent.trim(),
        !!t.querySelector('[data-dg-artwork]'), t.querySelector('.dci-sub').textContent.trim().slice(0, 60)]; })()""")
        print('G) alter Companion:', g1, '| Menü:', g2)
        results.append(g1.startswith('Script Companion: version 1.8.0 or later needed for Bandcamp') and g2[:3] == ['Source pages', 'Bandcamp status', True])  # ([Z-COMPSETTINGS] 3.201.0) “Artwork” always in the tab
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_bcoff():
    """Credits Importer 3.17.1 / Companion 1.8.1: credits switched off and on on Bandcamp (collected item 5); since 3.17.5 /
    1.8.3 with a click on the mark itself (collected item 20, before: ⊘).
    A) The pointer resting on a mark shows its row in the dashboard (no line in the log); a click on the mark switches the
       credit off: its row goes to "Skip" in the dashboard and says so, its mark is greyed (–) and – as it is the only credit
       of its part – the part of the line too ("mixed by Bob Mix"); the log says it.
    B) A group of marks ("Mixed and mastered by Mark Master"): one credit switched off greys only its mark; both switched off
       grey the text too. A click on a switched-off mark switches it on again: the row has its level back.
    C) Kept for the release: after loading the edit page again and importing anew, the credits switched off are off again.
    D) Choosing a level in the dashboard switches a credit on again (on Bandcamp too).
    E) "Delete stored import" forgets what was switched off."""
    import re

    H.attr(9120, 'trumpet', 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    BAND = 'https://testband.bandcamp.com'
    ALBUM = f'{BAND}/album/testalbum'
    H.ARTISTS[3040] = (H.uid('dddddddd', 40), 'Test Band')
    H.BC_ARTISTS[BAND + '/'] = H.ARTISTS[3040]
    H.RELEASE_AC[:] = [(H.ARTISTS[3040][0], 'Test Band', 'Test Band', '')]
    CREDITS = 'Written by Jane Roe, mixed by Bob Mix\nMixed and mastered by Mark Master\nTest Band – guitar\nTrumpet: Peter Evans'
    TRACKS = [{'track_num': i + 1, 'title': t, 'title_link': f'/track/song-{i + 1}', 'duration': 180.0} for i, t in enumerate(H.TITLES)]
    H.BC_PAGES[ALBUM] = H.bc_html({'artist': 'Test Band', 'current': {'title': 'Testalbum', 'credits': CREDITS}, 'trackinfo': TRACKS}, ALBUM)
    for t in TRACKS:
        H.BC_PAGES[f'{BAND}{t["title_link"]}'] = H.bc_html({'artist': 'Test Band', 'album_url': '/album/testalbum', 'current': {'title': t['title'], 'credits': ''},
                                                            'trackinfo': [t]}, f'{BAND}{t["title_link"]}')
    orig_ws = H.ws_release


    def ws():
        d = orig_ws()
        d['relations'].append({'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}})
        for m in d['media']:
            m['format'] = 'Digital Media'
        return d


    H.ws_release = ws
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    MARKS = """(() => { const root = document.querySelector('.tralbum-credits');
  return [...root.querySelectorAll('.dci-dg-mark')].map(m => [m.textContent, m.title.split(':')[0], m.classList.contains('dci-mark-off')]); })()"""
    GREY = "[...document.querySelectorAll('.tralbum-credits .dci-bc-offtext')].map(x => x.textContent).join('|').replace(/\\s+/g, ' ')"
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


    def row(pg, name, role):
        return pg.evaluate("""([n, r]) => { const g = [...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === n);
      const tr = g && [...g.querySelectorAll('tr.dci-row')].find(t => t.querySelector('.dci-drole').dataset.raw.trim() === r);
      if (!tr) return null; const lv = tr.querySelector('[data-act=level][aria-pressed=true]');
      return [tr.dataset.row, lv ? lv.dataset.level : '', !!tr.querySelector('.dci-srcoff')]; }""", [name, role])


    def toggle(bc, k):
        """Clicks the k-th mark (3.17.5: the mark itself switches its credit)."""
        bc.locator('.tralbum-credits .dci-dg-mark').nth(k).click()


    def start(p):
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=True, gm_xhr=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        return b, ctx, pg, errs


    real = lambda es: [e for e in es if 'Synchronous XHR in page dismissal' not in e]

    with sync_playwright() as p:
        b, ctx, pg, errs = start(p)
        bc, bcerr = H.open_bandcamp(ctx, ALBUM)
        H.open_dashboard(pg)
        H.wait_for(pg, f"{LOGS}.some(x => /Import complete/.test(x))", 60)
        poll(bc, "document.querySelectorAll('.tralbum-credits .dci-dg-mark').length >= 6")
        H.settle(bc, 500)
        # A) the pointer resting on a mark shows its row; a click switches the credit off
        bc.locator('.tralbum-credits .dci-dg-mark').nth(1).hover()
        H.wait_for(pg, "document.querySelectorAll('tr.dci-flash').length > 0", 10)
        hidden = pg.evaluate("[...document.querySelectorAll('tr.dci-flash')].map(t => t.querySelector('.dci-drole').dataset.raw.trim())")
        shown = [x for x in pg.evaluate(LOGS) if 'From Bandcamp' in x]
        bc.mouse.move(5, 5)
        level0 = row(pg, 'Bob Mix', 'Mixed By')[1]
        toggle(bc, 1)
        H.wait_for(pg, f"{LOGS}.some(x => /Bob Mix – Mixed By switched off/.test(x))", 15)
        poll(bc, "[...document.querySelectorAll('.tralbum-credits .dci-dg-mark')][1].classList.contains('dci-mark-off')")
        a1 = row(pg, 'Bob Mix', 'Mixed By')
        a2 = bc.evaluate(MARKS)[1]
        a3 = bc.evaluate(GREY)
        print('A) Zeiger auf der Marke → Zeile:', hidden, '| Protokoll:', shown, '| Zeile:', a1, '(vorher', level0, ') | Marke:', a2, '| grau:', a3)
        results.append(hidden == ['Mixed By'] and shown == [] and a1[1] == 'skip' and a1[2] and a2 == ['–', 'Mixed By', True] and a3 == 'mixed by Bob Mix')
        # B) a group: one off, then both, then one on again
        toggle(bc, 3)
        poll(bc, "[...document.querySelectorAll('.tralbum-credits .dci-dg-mark')][3].classList.contains('dci-mark-off')")
        b1 = [bc.evaluate(MARKS)[2:4], bc.evaluate(GREY)]
        toggle(bc, 2)
        poll(bc, "[...document.querySelectorAll('.tralbum-credits .dci-dg-mark')][2].classList.contains('dci-mark-off')")
        H.settle(bc, 300)
        b2 = bc.evaluate(GREY)
        master = row(pg, 'Mark Master', 'Mastered By')
        toggle(bc, 3)
        poll(bc, "![...document.querySelectorAll('.tralbum-credits .dci-dg-mark')][3].classList.contains('dci-mark-off')")
        H.settle(bc, 300)
        b3 = [row(pg, 'Mark Master', 'Mastered By'), bc.evaluate(GREY)]
        print('B) eins aus:', b1, '| beide aus:', b2, master, '| wieder an:', b3)
        results.append(b1[0] == [['○', 'Mixed By', False], ['–', 'Mastered By', True]] and b1[1] == 'mixed by Bob Mix'
                       and b2 == 'mixed by Bob Mix|Mixed and mastered by Mark Master' and master[1] == 'skip'
                       and b3[0][1] == 'release' and not b3[0][2] and b3[1] == 'mixed by Bob Mix')
        # C) kept for the release
        pg.evaluate("Object.keys(sessionStorage).filter(k => k.startsWith('dci-')).forEach(k => sessionStorage.removeItem(k))")
        pg.reload()
        H.with_companion(pg)
        pg.add_script_tag(content=H.GM_XHR_SHIM)
        pg.add_script_tag(content=H.MAIN)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, f"{LOGS}.some(x => /Import complete/.test(x))", 60)
        H.settle(pg, 500)
        c1 = [row(pg, 'Bob Mix', 'Mixed By'), row(pg, 'Mark Master', 'Mixed By'), row(pg, 'Mark Master', 'Mastered By')]
        poll(bc, "[...document.querySelectorAll('.tralbum-credits .dci-dg-mark.dci-mark-off')].length === 2")
        c2 = [m[2] for m in bc.evaluate(MARKS)]
        print('C) nach Neuladen:', c1, '| Marken aus:', c2)
        results.append([x[1] for x in c1] == ['skip', 'skip', 'release'] and c2 == [False, True, True, False, False, False])
        # D) a level chosen in the dashboard switches it on
        rid = row(pg, 'Bob Mix', 'Mixed By')[0]
        pg.locator(f'tr[data-row="{rid}"] [data-act=level][data-level=recording]').click()
        poll(bc, "![...document.querySelectorAll('.tralbum-credits .dci-dg-mark')][1].classList.contains('dci-mark-off')")
        d1 = [row(pg, 'Bob Mix', 'Mixed By'), [m[2] for m in bc.evaluate(MARKS)], [x for x in pg.evaluate(LOGS) if 'switched on' in x][-1:]]
        print('D) Ebene gewählt:', d1)
        results.append(d1[0][1] == 'recording' and not d1[0][2] and d1[1] == [False, False, True, False, False, False]
                       and d1[2] == ['Bandcamp: Bob Mix – Mixed By switched on again'])
        # E) "Delete stored import"
        H.src_menu(pg, 'forget-open')
        pg.locator('[data-act=forget-do]').click()
        H.wait_for(pg, f"{LOGS}.some(x => /Import complete/.test(x))", 60)
        H.settle(pg, 1500)
        # ([F-TESTFLAKY] 3.296.0) the stored value itself is waited for – a quiet page does not say that it was written
        H.wait_ok(pg, f"localStorage.getItem('dci-src-off:{H.REL}') === null", 10)
        e1 = [row(pg, 'Mark Master', 'Mixed By'), pg.evaluate(f"localStorage.getItem('dci-src-off:{H.REL}')")]
        poll(bc, "document.querySelectorAll('.tralbum-credits .dci-dg-mark.dci-mark-off').length === 0")
        print('E) nach „Gespeicherten Import löschen“:', e1)
        results.append(e1[0][1] != 'skip' and e1[1] is None)
        print('Fehler:', real(errs), real(bcerr))
        results.append(not real(errs) and not real(bcerr))
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_textmarks():
    """Credits Importer 3.28.3 / Companion 1.9.0: the dates and track groups the dashboard uses, underlined in the texts of
    the source (collected item 63).
    A) Discogs: the notes "Dedicated to Jim, 1999." and "Tracks 1-2 recorded March 1–3, 2001 at Abbey Road Studios. Mixed May
       2001." – both dates with a word naming their group go into the date matrix, so "March 1–3, 2001" and "May 2001" are
       underlined in the date colour, "Tracks 1-2" (the track group of its sentence in the matrix) in the track colour;
       "1999" (only in the pool) is not. The tooltip says where the dashboard uses it.
    B) The pool date "1999" dropped onto a row: underlined too ("the date of a row").
    C) "Status on Discogs" switched off: no underlines (and no marks); on again: back.
    D) Bandcamp: "Recorded by Jane Roe in 2020" in the credits and "Tracks 1-2 mixed in July 2019." in the "about" text –
       each underlined in its text, "Tracks 1-2" too ("2020" in its line, not in "released January 1, 2020" above the
       credits); the credit marks are still there; (Companion 1.14.0, Z-BCAM) the line of the "about" text without a credit has the
       mark of its date (◷), "Dedicated to Jim Hall." the mark of its dedication (♥).
    E) [1.9.0] Two lines of one artist with the same role ("Vocals [Clean]", "Vocals [Screams]"): a mark on each line."""
    import json

    NOTES = 'Dedicated to Jim, 1999.\nTracks 1-2 recorded March 1–3, 2001 at Abbey Road Studios. Mixed May 2001.'
    orig_rel = H.discogs_release
    orig_page = H.discogs_page
    H.ARTISTS[3015] = (H.uid('dddddddd', 25), 'Valfar')


    def rel():
        d = orig_rel()
        d['notes'] = NOTES
        d['extraartists'] += [{'name': 'Valfar', 'anv': '', 'role': 'Vocals [Clean]', 'tracks': '', 'id': 3015, 'join': ''},
                              {'name': 'Valfar', 'anv': '', 'role': 'Vocals [Screams]', 'tracks': '', 'id': 3015, 'join': ''}]
        return d


    def page():
        extra = ''.join(f'<li><span>{r}</span> – <a href="/artist/3015-Valfar">Valfar</a></li>' for r in ('Vocals [Clean]', 'Vocals [Screams]'))
        p = orig_page().replace('</ul><h2>Companies, etc.</h2>', f'{extra}</ul><h2>Companies, etc.</h2>')
        notes = ('<section id="release-notes"><header><h2>Notes</h2></header><div>Dedicated to Jim, 1999.<br>Tracks 1-2 recorded March 1–3, 2001'
                 ' at Abbey Road Studios. Mixed May 2001.</div></section>')
        return p.replace('</body>', f'{notes}</body>')


    H.discogs_release = rel
    H.discogs_page = page
    UL = """(() => ['dci-txt-date', 'dci-txt-tracks'].map(c => [...document.querySelectorAll('.' + c)].map(s => [s.textContent, s.title])))()"""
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


    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        dg, dgerr = H.open_discogs(ctx)
        pg, errs = H.open_mb_edit(ctx, companion=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        poll(dg, "document.querySelectorAll('#release-notes .dci-txt-date').length >= 2")
        H.settle(dg, 600)
        a1 = dg.evaluate(UL)
        print('A) unterstrichen (Daten, Trackgruppen):', a1)
        results.append([x[0] for x in a1[0]] == ['March 1–3, 2001', 'May 2001'] and [x[0] for x in a1[1]] == ['Tracks 1-2']
                       and all('in the date matrix' in x[1] for x in a1[0] + a1[1])
                       and dg.evaluate("document.querySelector('#release-notes').textContent.replace(/\\s+/g, ' ').includes('Dedicated to Jim, 1999.')"))
        # B) "1999" from the pool onto a row
        dropped = pg.evaluate("""(() => { const src = [...document.querySelectorAll('[data-drag=date]')].find(x => /1999/.test(x.textContent));
      const g = [...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === 'Bob Producer');
      const dst = g && g.querySelector('tr.dci-row .dci-c-date');
      if (!src || !dst) return [!!src, !!dst];
      const dt = new DataTransfer();
      src.dispatchEvent(new DragEvent('dragstart', { bubbles: true, dataTransfer: dt }));
      dst.dispatchEvent(new DragEvent('dragover', { bubbles: true, cancelable: true, dataTransfer: dt }));
      dst.dispatchEvent(new DragEvent('drop', { bubbles: true, cancelable: true, dataTransfer: dt }));
      src.dispatchEvent(new DragEvent('dragend', { bubbles: true, dataTransfer: dt }));
      return [true, true]; })()""")
        print('   gezogen:', dropped)
        H.settle(pg, 500)
        poll(dg, "[...document.querySelectorAll('.dci-txt-date')].some(s => s.textContent === '1999')")
        b1 = dg.evaluate(UL)[0]
        print('B) 1999 auf einer Zeile:', b1)
        results.append(['1999', 'Credits Importer: “1999” is the date of a row'] in b1 and len(b1) == 3)
        # C) status off and on
        H.open_settings(pg, 'discogs')
        pg.locator('[data-el=settings] [data-dg-status]').first.click()
        poll(dg, "!document.querySelector('.dci-txt-date, .dci-txt-tracks, .dci-dg-mark')")
        c1 = dg.evaluate(UL)
        pg.locator('[data-el=settings] [data-dg-status]').first.click()
        poll(dg, "document.querySelectorAll('.dci-txt-date').length >= 3")
        c2 = dg.evaluate(UL)
        print('C) aus:', c1, '| wieder an:', [len(x) for x in c2])
        results.append(c1 == [[], []] and [len(x) for x in c2] == [3, 1])
        # E) two lines of Valfar
        e1 = dg.evaluate("[...document.querySelectorAll('#release-credits li')].filter(li => /Vocals/.test(li.textContent)).map(li => [li.querySelector('span').textContent, li.querySelectorAll('.dci-dg-mark').length])")
        print('E) Valfar:', e1)
        results.append(e1 == [['Vocals [Clean]', 1], ['Vocals [Screams]', 1]])
        print('Fehler:', errs, dgerr)
        results.append(not errs and not dgerr)
        b.close()

    # D) Bandcamp
    H.ARTISTS[3910] = (H.uid('dddddddd', 3910), 'Jim Hall')  # ([1.14.0] the dedication of the "about" text: a row)
    H.lt(868, 'b41e7530-cde4-459c-b8c5-dfef08fc8295', 'dedicated to', 'artist', 'release_group', dates=False)
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.attr(9121, 'viola', 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    BAND = 'https://testband.bandcamp.com'
    ALBUM = f'{BAND}/album/testalbum'
    H.ARTISTS[3040] = (H.uid('dddddddd', 40), 'Test Band')
    H.BC_ARTISTS[BAND + '/'] = H.ARTISTS[3040]
    H.RELEASE_AC[:] = [(H.ARTISTS[3040][0], 'Test Band', 'Test Band', '')]
    TRACKS = [{'track_num': i + 1, 'title': t, 'title_link': f'/track/song-{i + 1}', 'duration': 180.0} for i, t in enumerate(H.TITLES)]
    H.BC_PAGES[ALBUM] = H.bc_html({'artist': 'Test Band', 'current': {'title': 'Testalbum', 'credits': 'Recorded by Jane Roe in 2020\nViola: Anna Viola',
                                   'about': 'Tracks 1-2 mixed in July 2019.\nDedicated to Jim Hall.', 'release_date': '01 Jan 2020 00:00:00 GMT'}, 'trackinfo': TRACKS}, ALBUM)
    for i, t in enumerate(TRACKS):
        url = f'{BAND}{t["title_link"]}'
        H.BC_PAGES[url] = H.bc_html({'artist': 'Test Band', 'album_url': '/album/testalbum', 'current': {'title': t['title'], 'credits': ''},
                                     'trackinfo': [t]}, url)
    orig_ws = H.ws_release


    def ws():
        d = orig_ws()
        d['relations'].append({'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}})
        for m in d['media']:
            m['format'] = 'Digital Media'
        return d


    H.ws_release = ws
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        bc, bcerr = H.open_bandcamp(ctx, ALBUM)
        pg, errs = H.open_mb_edit(ctx, companion=True, gm_xhr=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        poll(bc, "document.querySelectorAll('.dci-txt-date').length >= 2")
        H.settle(bc, 600)
        d1 = bc.evaluate("""(() => ['.tralbum-credits', '.tralbum-about'].map(sel => { const r = document.querySelector(sel);
      return [[...r.querySelectorAll('.dci-txt-date')].map(s => s.textContent), [...r.querySelectorAll('.dci-txt-tracks')].map(s => s.textContent),
        r.querySelectorAll('.dci-dg-mark').length, [...r.querySelectorAll('.dci-txt-date')].map(s => (s.previousSibling || {}).textContent || '')]; }))()""")
        print('D) Bandcamp (Credits, about):', d1)
        poll(bc, "document.querySelectorAll('.tralbum-about .dci-bc-textmark').length >= 2")
        dm = bc.evaluate("[...document.querySelectorAll('.tralbum-about .dci-bc-textmark')].map(m => [m.textContent, m.classList.contains('dci-bc-date') || m.classList.contains('dci-bc-ded'), !!m.title])")
        print('   Datumsmarke im about-Text:', dm)
        results.append([x[:3] for x in d1] == [[['2020'], [], 2], [['July 2019'], ['Tracks 1-2'], 2]] and d1[0][3][0].endswith('Jane Roe in ') and dm == [['◷', True, True], ['♥', True, True]])
        bcerr = [e for e in bcerr if 'page dismissal' not in e]
        print('Fehler:', errs, bcerr)
        results.append(not errs and not bcerr)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_multibc():
    """Companion 1.10.0 (Credits Importer 3.38.9; collected item 173): three imports at once, two sources – this dashboard
    imports a Bandcamp album (its tab open), another import a Discogs release (its tab open), a third one another Discogs
    release; the two other editors send their status every 2 s. For 10 s the marks on the Bandcamp tab and on the Discogs tab
    stay as they are (never gone, never another number; until companion 1.9.2 they went off and on)."""
    BAND = 'https://testband.bandcamp.com'
    ALBUM = f'{BAND}/album/testalbum'
    H.ARTISTS[3040] = (H.uid('dddddddd', 40), 'Test Band')
    H.BC_ARTISTS[BAND + '/'] = H.ARTISTS[3040]
    H.RELEASE_AC[:] = [(H.ARTISTS[3040][0], 'Test Band', 'Test Band', '')]
    CREDITS = 'Written by Jane Roe, mixed by Bob Mix\nMixed and mastered by Mark Master\nTest Band – guitar\nTrumpet: Peter Evans'
    TRACKS = [{'track_num': i + 1, 'title': t, 'title_link': f'/track/song-{i + 1}', 'duration': 180.0} for i, t in enumerate(H.TITLES)]
    H.BC_PAGES[ALBUM] = H.bc_html({'artist': 'Test Band', 'current': {'title': 'Testalbum', 'credits': CREDITS}, 'trackinfo': TRACKS}, ALBUM)
    orig_ws = H.ws_release

    def ws():
        d = orig_ws()
        d['relations'].append({'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}})
        for m in d['media']:
            m['format'] = 'Digital Media'
        return d

    H.ws_release = ws
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    BCMARKS = "[...document.querySelectorAll('.tralbum-credits .dci-dg-mark')].map(m => m.textContent).join('')"
    DGMARKS = "[...document.querySelectorAll('.dci-dg-mark')].map(m => m.textContent).join('')"
    SEND = """(m) => { const send = (x) => document.dispatchEvent(new CustomEvent('dci:to-discogs', { detail: JSON.stringify(x) }));
      send(m); window.__t = setInterval(() => { send({ type: 'ping' }); send(Object.assign({}, m)); }, 2000); }"""
    OTHER = [H.uid('dededede', 11), H.uid('dededede', 12)]
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=True, gm_xhr=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        bc, bcerr = H.open_bandcamp(ctx, ALBUM)
        H.open_dashboard(pg)
        H.wait_for(pg, f"{LOGS}.some(x => /Import complete/.test(x))", 60)
        for _ in range(100):
            if len(bc.evaluate(BCMARKS)) >= 5:
                break
            H.settle(bc, 200)
        H.settle(bc, 1000)
        a_bc = bc.evaluate(BCMARKS)
        dg, dgerr = H.open_discogs(ctx)

        def fake(mbid, map_):
            fp = ctx.new_page()
            fp.route(f'https://musicbrainz.org/release/{mbid}/edit-relationships', lambda r: r.fulfill(body='<!doctype html><html><body><p>other import</p></body></html>', content_type='text/html'))
            fp.goto(f'https://musicbrainz.org/release/{mbid}/edit-relationships')
            H.with_companion(fp)
            fp.evaluate(SEND, map_)
            return fp

        base = {'type': 'status-map', 'enabled': True, 'artwork': True, 'labels': {}, 'texts': [], 'targets': [], 'keepOnRelease': False, 'toggle': True, 'keepAfterClose': False}
        f1 = fake(OTHER[0], dict(base, site='discogs', releaseId=str(H.DISCOGS_ID), mbRelease=OTHER[0],
                                 items=[{'row': 'r1', 'artistId': 3001, 'role': 'Bass', 'base': 'Bass', 'positions': [], 'status': 'mb'}]))
        f2 = fake(OTHER[1], dict(base, site='discogs', releaseId='4242', mbRelease=OTHER[1], items=[]))
        for _ in range(50):
            if dg.evaluate(DGMARKS):
                break
            H.settle(dg, 200)
        a_dg = dg.evaluate(DGMARKS)
        seen_bc, seen_dg = [], []
        for _ in range(40):
            H.settle(dg, 250)
            seen_bc.append(bc.evaluate(BCMARKS))
            seen_dg.append(dg.evaluate(DGMARKS))
        print('Bandcamp-Marken:', repr(a_bc), '| in 10 s:', sorted(set(seen_bc)))
        print('Discogs-Marken (anderer Import):', repr(a_dg), '| in 10 s:', sorted(set(seen_dg)))
        results.append(len(a_bc) >= 5 and set(seen_bc) == {a_bc})
        results.append(a_dg == '✓' and set(seen_dg) == {a_dg})
        f1.close(); f2.close()
        real = lambda es: [e for e in es if 'Synchronous XHR in page dismissal' not in e]
        print('Fehler:', real(errs), real(bcerr), real(dgerr))
        results.append(not real(errs) and not real(bcerr) and not real(dgerr))
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_cocrbc3119():
    """Credits Importer 3.119.0, Companion 1.19.0 (collected item Z-COCRBC, S178): frames for the text from cover art on Bandcamp.
    Bandcamp is the source of a digital release; its page has the album's art and a photo of a medium to buy.
    A) A click on the photo: the companion's large image (not Bandcamp's), "2 / 2", the frames' hint; ‹ goes to the album's art.
    B) A frame drawn on the photo: the dashboard's window of the text from cover art opens with "Bandcamp, image 2: frame 1" and its
       text.
    C) ✕ at the frame in the window: gone in the large image too. D) A click with Ctrl stays Bandcamp's (no large image)."""
    # ([3.280.0] the fixed waits kept here: the case times what it tests, or waits for another tab)
    BAND = 'https://testband.bandcamp.com'
    ALBUM = f'{BAND}/album/testalbum'
    ART = 'https://f4.bcbits.com/img/a0111111111_10.jpg'
    PHOTO = 'https://f4.bcbits.com/img/0022222222_10.jpg'
    # [3.227.0] (Z-BCHIRES, companion 1.25.0) the large image shows the image as uploaded ("_0"; "High-resolution images" on by default)
    ART_HI, PHOTO_HI = ART.replace('_10', '_0'), PHOTO.replace('_10', '_0')
    H.ARTISTS[3040] = (H.uid('dddddddd', 40), 'Test Band')
    H.BC_ARTISTS[BAND + '/'] = H.ARTISTS[3040]
    H.RELEASE_AC[:] = [(H.ARTISTS[3040][0], 'Test Band', 'Test Band', '')]
    TRACKS = [{'track_num': i + 1, 'title': t, 'title_link': f'/track/song-{i + 1}', 'duration': 180.0} for i, t in enumerate(H.TITLES)]
    page = H.bc_html({'artist': 'Test Band', 'current': {'title': 'Testalbum', 'credits': 'Test Band – guitar'}, 'trackinfo': TRACKS}, ALBUM)
    page = page.replace('<div id="name-section">', f'<div id="tralbumArt"><a class="popupImage" href="{ART}"><img src="{ART.replace("_10", "_7")}" alt=""></a></div>'
                        f'<div class="package-photo"><a class="popupImage" href="{PHOTO}"><img src="{PHOTO.replace("_10", "_7")}" alt=""></a></div><div id="name-section">', 1)
    H.BC_PAGES[ALBUM] = page
    orig_ws = H.ws_release

    def ws():
        d = orig_ws()
        d['relations'].append({'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}})
        for m in d['media']:
            m['format'] = 'Digital Media'
        return d
    H.ws_release = ws
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    SECTS = """[...document.querySelectorAll('#dci-ocr .dci-ocr-res')].map(s => [s.querySelector('h3').textContent.replace('✕', '').trim(),
      [...s.querySelectorAll('textarea')].map(t => t.value).join('|')])"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        png = H.png_of(200, 150)
        ctx.route('https://f4.bcbits.com/**', lambda route: route.fulfill(body=png, content_type='image/png', headers={'Access-Control-Allow-Origin': '*'}))
        pg, errs = H.open_mb_edit(ctx, companion=True, gm_xhr=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        bc, bcerr = H.open_bandcamp(ctx, ALBUM)
        H.open_dashboard(pg)
        H.wait_for(pg, f"{LOGS}.some(x => /Import complete/.test(x))", 60)
        H.wait_for(pg, "document.querySelector('[data-el=sync]').textContent.includes('connected')", 20)
        pg.evaluate("window.__ocrTexts = [{ text: 'Liner notes – Photo Guy' }]")
        bc.wait_for_timeout(1500)
        bc.click('.package-photo a.popupImage')
        bc.wait_for_selector('#dci-art-big .dci-cocr-layer', timeout=5000)
        a = bc.evaluate("[document.querySelector('#dci-art-big .dci-big-n').textContent, document.querySelector('#dci-art-big .dci-big-img').getAttribute('src'), document.querySelector('#dci-art-big .dci-cocr-note').textContent]")
        bc.click('#dci-art-big .dci-big-prev')
        a.append(bc.evaluate("document.querySelector('#dci-art-big .dci-big-img').getAttribute('src')"))
        bc.click('#dci-art-big .dci-big-next')
        print('A)', a)
        results.append(a[0] == '2 / 2' and a[1] == PHOTO_HI and 'Frames for the text recognition' in a[2] and a[3] == ART_HI)
        # [3.220.0] (Z-IMGARROWS2, companion 1.24.0) ← / → in the large image: after the last the first again, before the first the last
        IMG = "document.querySelector('#dci-art-big .dci-big-img').getAttribute('src')"
        keys = []
        for k in ['ArrowRight', 'ArrowLeft']:
            bc.keyboard.press(k)
            bc.wait_for_timeout(200)
            keys.append(bc.evaluate(IMG))
        print('A2) ← / →:', keys)
        results.append(keys == [ART_HI, PHOTO_HI])
        r = bc.evaluate("(() => { const r = document.querySelector('#dci-art-big .dci-cocr-layer').getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })()")
        bc.mouse.move(r[0] + r[2] * 0.1, r[1] + r[3] * 0.1)
        bc.mouse.down()
        bc.mouse.move(r[0] + r[2] * 0.4, r[1] + r[3] * 0.3, steps=4)
        bc.mouse.move(r[0] + r[2] * 0.7, r[1] + r[3] * 0.5, steps=4)
        bc.mouse.up()
        H.wait_for(pg, "[...document.querySelectorAll('#dci-ocr .dci-ocr-res textarea')].some(t => /Photo Guy/.test(t.value))", 20)
        b1 = pg.evaluate(SECTS)
        print('B)', b1)
        results.append(b1 == [['Bandcamp, image 2: frame 1', 'Liner notes – Photo Guy']])
        pg.locator('#dci-ocr [data-ocr-cocr-del]').first.evaluate('b => b.click()')
        pg.wait_for_timeout(1500)
        c1 = [pg.evaluate(SECTS), bc.evaluate("document.querySelectorAll('#dci-art-big .dci-cocr-frame').length")]
        print('C)', c1)
        results.append(c1 == [[], 0])
        bc.keyboard.press('Escape')
        bc.wait_for_timeout(300)
        bc.evaluate("document.addEventListener('click', (e) => { if (e.target.closest('a.popupImage')) e.preventDefault(); })")
        bc.click('#tralbumArt a.popupImage', modifiers=['Control'])
        bc.wait_for_timeout(500)
        d1 = bc.evaluate("!!document.getElementById('dci-art-big')")
        print('D) Strg:', d1)
        results.append(not d1)
        print('Fehler:', errs, bcerr)
        results.append(not [e for e in errs + bcerr if 'Synchronous XHR in page dismissal' not in e])
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_ytview():
    """Credits Importer 3.42.8 / Companion 1.11.0 (collected item Z-YTC; Q-de): the YouTube view – a release that links only to a video
    (loaded at once, Z-YTL), its description as YouTube draws it (folded, "…more"):
    A) No YouTube tab: the view names YouTube ("no YouTube tab"), "open in background" opens the video.
    B) A YouTube tab on another video: "a YouTube tab is open, but on another page" – "Load the release there" loads the video; then
       "connected".
    C) The description unfolded, status marks before each part of a line: "Audio & Mixing Engineer: Julian Martlew" two (audio, mix),
       "Editor: Jim Beckmann" one, "Host: Cheryl Waters" one (asked: no type yet); none before "Live at KEXP." or the link.
    D) With "Click switches" off, a click on a mark shows its row ("From YouTube: Jim Beckmann – Editor"); a row jumps to its line
       (marked in the description).
    E) "Click switches" on: a click switches the credit off – its row "Skip", the mark greyed and the line too; again: on.
    F) Another video without loading a page (YouTube's "yt-navigate-finish"): no marks; back to the video: the marks again; YouTube
       draws the description anew: the marks come back by themselves.
    G) An old companion (one without YouTube tabs): "needs the companion script 1.11.0".
    H) (3.42.8, review) A line marked by a jump goes with another video; back to the video, its description later: the marks come by
       themselves (until the review only one try); folded by the user while YouTube draws it anew: it stays folded."""
    V1, V2 = 'Cx-BhTkZf8A', 'Dy-ChUlAg9B'
    DESC = """Live at KEXP.
Host: Cheryl Waters
Audio & Mixing Engineer: Julian Martlew
Editor: Jim Beckmann
https://kexp.org"""
    H.YT_PAGES[V1] = H.yt_page(V1, 'Test Band - Full Performance (Live on KEXP)', 'KEXP', DESC, dom=True)
    H.YT_PAGES[V2] = H.yt_page(V2, 'Other video', 'Other', 'Nothing here\nat all', dom=True)
    H.lt(140, 'ca8d6d99-b847-439c-b0ec-33d8a1b942bc', 'audio', 'artist', 'recording', (1, 526))
    H.lt(1130, 'b367fae0-c4b0-48b9-a40c-f3ae4c02cf10', 'misc', 'artist', 'recording', (1150,))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    orig_ws = H.ws_release

    def ws(full=False):
        d = orig_ws(full)
        d['relations'] = [{'target-type': 'url', 'type': 'free streaming', 'url': {'resource': f'https://www.youtube.com/watch?v={V1}'}}]
        return d
    H.ws_release = ws
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    SYNC = "document.querySelector('[data-el=sync] .dci-syncstatus').textContent.replace(/\\s+/g, ' ').trim()"
    MARKS = """(() => { const root = document.querySelector('#description-inline-expander #expanded yt-attributed-string'); if (!root) return null;
      return [...root.querySelectorAll('.dci-dg-mark')].map(m => { const r = document.createRange(); r.setStartAfter(m); r.setEnd(root, root.childNodes.length);
        const f = r.cloneContents(); f.querySelectorAll('.dci-dg-mark').forEach(x => x.remove());
        return [m.textContent, f.textContent.replace(/\\s+/g, ' ').trim().slice(0, 14), m.title.split(':')[0], m.classList.contains('dci-mark-off')]; }); })()"""
    HL = "[...document.querySelectorAll('.dci-bc-hl')].map(x => x.textContent).join('').replace(/\\s+/g, ' ').trim()"
    GREY = "[...document.querySelectorAll('.dci-bc-offtext')].map(x => x.textContent).join('|').replace(/\\s+/g, ' ')"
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

    def row(pg, name, role):
        return pg.evaluate("""([n, r]) => { const g = [...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === n);
      const tr = g && [...g.querySelectorAll('tr.dci-row')].find(t => t.querySelector('.dci-drole').dataset.raw.trim() === r);
      if (!tr) return null; const lv = tr.querySelector('[data-act=level][aria-pressed=true]'); return [tr.dataset.row, lv ? lv.dataset.level : '']; }""", [name, role])

    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=True, gm_xhr=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, f"{LOGS}.some(x => /Import complete/.test(x))", 60)
        H.settle(pg, 3500)
        # A)
        a1 = pg.evaluate(SYNC)
        pg.locator('[data-el=sync] [data-act=sync-open]').click()
        H.settle(pg, 300)
        opened = pg.evaluate("window.__opened || []")
        print('A) Ansicht:', a1, '| geöffnet:', opened)
        results.append(a1.startswith('Script Companion: no YouTube tab') and f'https://www.youtube.com/watch?v={V1}' in opened)
        # B)
        yt, yterr = H.open_youtube(ctx, f'https://www.youtube.com/watch?v={V2}')
        H.wait_for(pg, f"{SYNC}.includes('on another page')", 20)
        b1 = pg.evaluate(SYNC)
        pg.locator('[data-el=sync] [data-act=sync-load]').click()
        poll(yt, f"location.search === '?v={V1}'")
        H.wait_for(pg, f"{SYNC}.includes('connected')", 20)
        b2 = pg.evaluate(SYNC)
        print('B) anderes Video:', b1, '| danach:', b2)
        results.append(b1.startswith('Script Companion: a YouTube tab is open, but on another page') and b2.startswith('Script Companion: connected'))
        # C) the marks
        poll(yt, "document.querySelectorAll('#expanded .dci-dg-mark').length >= 4")
        H.settle(yt, 500)
        c1 = yt.evaluate(MARKS)
        unfolded = yt.evaluate("!document.querySelector('#expanded').hidden")
        print('C) Marken:', c1, '| aufgeklappt:', unfolded)
        results.append(unfolded and [m[1:3] for m in c1] == [['Host: Cheryl W', 'Host'], ['Audio & Mixing', 'Audio Engineer'], ['Audio & Mixing', 'Mixing Engineer'],
                                                             ['Editor: Jim Be', 'Editor']] and all(m[0] in '○!' for m in c1))
        # D) a click shows the row ("Click switches" off), a jump marks the line
        H.nav_switch(pg, 'data-click-toggle')
        poll(yt, "document.querySelector('#expanded .dci-dg-mark').title.includes('click to show it')")
        yt.locator('#expanded .dci-dg-mark').nth(3).click()
        H.wait_for(pg, f"{LOGS}.some(x => /From YouTube: Jim Beckmann/.test(x))", 15)
        d1 = [x for x in pg.evaluate(LOGS) if 'From YouTube' in x]
        rid = row(pg, 'Julian Martlew', 'Mixing Engineer')[0]
        pg.locator(f'tr[data-row="{rid}"] .dci-drole').click()
        poll(yt, "!!document.querySelector('.dci-bc-hl')")
        H.settle(yt, 300)
        d2 = yt.evaluate(HL)
        print('D) Protokoll:', d1, '| Sprung:', d2)
        results.append(d1 == ['From YouTube: Jim Beckmann – Editor'] and d2 == 'Audio & Mixing Engineer: Julian Martlew')
        H.nav_switch(pg, 'data-click-toggle')
        # E) on and off
        poll(yt, "document.querySelector('#expanded .dci-dg-mark').title.includes('skip this credit')")
        yt.locator('#expanded .dci-dg-mark').nth(3).click()
        poll(yt, "[...document.querySelectorAll('#expanded .dci-dg-mark')].some(m => m.classList.contains('dci-mark-off'))")
        e1 = row(pg, 'Jim Beckmann', 'Editor')
        e2 = yt.evaluate(GREY)
        yt.locator('#expanded .dci-dg-mark.dci-mark-off').first.click()
        poll(yt, "![...document.querySelectorAll('#expanded .dci-dg-mark')].some(m => m.classList.contains('dci-mark-off'))")
        e3 = row(pg, 'Jim Beckmann', 'Editor')
        print('E) aus:', e1, e2, '| wieder an:', e3)
        results.append(e1[1] == 'skip' and e2 == 'Editor: Jim Beckmann' and e3[1] != 'skip')
        # F) another video without loading, back; the description drawn anew
        SWAP = """([vid, html]) => { history.pushState({}, '', '/watch?v=' + vid); document.querySelector('#description').innerHTML = html;
          document.dispatchEvent(new CustomEvent('yt-navigate-finish')); }"""
        yt.evaluate(SWAP, [V2, H.yt_desc_html('Nothing here\nat all')])
        poll(yt, "document.querySelectorAll('.dci-dg-mark').length === 0 && true", 10)
        H.settle(yt, 1500)
        f1 = yt.evaluate("document.querySelectorAll('.dci-dg-mark').length")
        yt.evaluate(SWAP, [V1, H.yt_desc_html(DESC)])
        poll(yt, "document.querySelectorAll('#expanded .dci-dg-mark').length >= 4", 15)
        f2 = len(yt.evaluate(MARKS) or [])
        yt.evaluate("""(html) => { document.querySelector('#description').innerHTML = html; document.querySelector('#expand').click(); }""", H.yt_desc_html(DESC))
        poll(yt, "document.querySelectorAll('#expanded .dci-dg-mark').length >= 4", 15)
        f3 = len(yt.evaluate(MARKS) or [])
        print('F) anderes Video:', f1, '| zurück:', f2, '| neu gezeichnet:', f3)
        results.append(f1 == 0 and f2 == 4 and f3 == 4)
        # H) (3.42.8, review) a line marked by a jump goes with another video (YouTube keeps its page); back to the video with its
        # description coming later: the marks come by themselves; folded by the user ("Show less") while YouTube draws it anew: it
        # stays folded
        rid = row(pg, 'Jim Beckmann', 'Editor')[0]
        pg.locator(f'tr[data-row="{rid}"] .dci-drole').click()
        poll(yt, "!!document.querySelector('.dci-bc-hl')")
        yt.evaluate("""(vid) => { history.pushState({}, '', '/watch?v=' + vid); document.dispatchEvent(new CustomEvent('yt-navigate-finish')); }""", V2)
        H.settle(yt, 600)
        h1 = yt.evaluate("document.querySelectorAll('.dci-bc-hl').length")
        yt.evaluate("""(vid) => { history.pushState({}, '', '/watch?v=' + vid); document.querySelector('#description').innerHTML = '';
          document.dispatchEvent(new CustomEvent('yt-navigate-finish')); }""", V1)
        H.settle(yt, 2000)
        yt.evaluate("(html) => { document.querySelector('#description').innerHTML = html; }", H.yt_desc_html(DESC))
        poll(yt, "document.querySelectorAll('#expanded .dci-dg-mark').length >= 4", 15)
        h2 = len(yt.evaluate(MARKS) or [])
        yt.click('#collapse')
        yt.evaluate("""(html) => { const t = document.createElement('div'); t.innerHTML = html; document.querySelector('#expanded').replaceWith(t.querySelector('#expanded')); }""", H.yt_desc_html(DESC))
        H.settle(yt, 4500)
        h3 = yt.evaluate("document.querySelector('#expanded').hidden")
        print('H) Markierung nach anderem Video:', h1, '| Beschreibung später:', h2, '| zugeklappt bleibt zu:', h3)
        results.append(h1 == 0 and h2 == 4 and h3)
        real = lambda es: [e for e in es if 'Synchronous XHR in page dismissal' not in e]
        print('Fehler:', real(errs), real(yterr))
        results.append(not real(errs) and not real(yterr))
        b.close()

        # G) an old companion
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, f"{LOGS}.some(x => /Import complete/.test(x))", 60)
        pg.evaluate("""document.dispatchEvent(new CustomEvent('dci:from-discogs', { detail: JSON.stringify({ type: 'status', tabs: 0, target: null, releases: [],
          sites: { discogs: { tabs: 0, target: null, releases: [] }, bandcamp: { tabs: 0, target: null, releases: [] } }, version: '1.10.1' }) }))""")
        H.settle(pg, 300)
        g1 = pg.evaluate(SYNC)
        print('G) alter Companion:', g1)
        results.append(g1.startswith('Script Companion: version 1.11.0 or later needed for YouTube'))
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_wpview3149():
    """Credits Importer 3.149.0 / Companion 1.22.0 (collected item Z-WIKICOMP): an article of Wikipedia as the source – the companion marks
    the rows of its infobox that name a credit (the producers' row, the studio's row), none in other rows; the pointer on a mark lights
    its row up, the page does not move."""
    EN = """{{Infobox album
| name = Testalbum
| studio = [[Abbey Road Studios]], London
| producer = {{hlist|[[Bob Producer]]|[[Wiki Prod]]}}
| genre = Rock
}}"""
    H.WIKI_PAGES[('en', 'Testalbum (album)')] = {'text': EN, 'langlinks': []}
    H.WIKI_HTML[('en', 'Testalbum (album)')] = """<!doctype html><html><head><meta charset="utf-8"><title>Testalbum</title></head><body style="height:3000px">
<table class="infobox"><tr><th colspan="2">Testalbum</th></tr><tr><th>Genre</th><td>Rock</td></tr>
<tr><th>Studio</th><td><a href="/wiki/Abbey_Road_Studios">Abbey Road Studios</a>, London</td></tr>
<tr><th>Producer</th><td><ul><li><a href="/wiki/Bob_Producer">Bob Producer</a></li><li><a href="/wiki/Wiki_Prod">Wiki Prod</a></li></ul></td></tr></table>
<p>Testalbum is an album.</p></body></html>"""
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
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

    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=True, gm_xhr=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, f"{LOGS}.some(x => /Import complete/.test(x))", 60)
        H.src_menu(pg)
        pg.fill('[data-f=discogs-input]', 'https://en.wikipedia.org/wiki/Testalbum_(album)')
        pg.click('[data-act=discogs-load]')
        H.wait_for(pg, f"{LOGS}.filter(x => /Import complete/.test(x)).length >= 2", 60)
        wp, wperr = H.open_wikipedia(ctx, 'https://en.wikipedia.org/wiki/Testalbum_(album)')
        poll(wp, "document.querySelectorAll('.dci-wp-mark').length >= 3")
        H.settle(wp, 500)
        marks = wp.evaluate("[...document.querySelectorAll('.dci-wp-mark')].map(m => [m.closest('tr').querySelector('th').textContent, m.textContent])")
        y0 = wp.evaluate("scrollY")
        wp.hover('.dci-wp-mark')
        H.settle(wp, 300)
        hl = wp.evaluate("[...document.querySelectorAll('tr.dci-wp-hl')].map(tr => tr.querySelector('th').textContent)")
        y1 = wp.evaluate("scrollY")
        print('Marken:', marks, '| hell:', hl, '| Rollen:', y0, y1)
        results.append(sorted(set(m[0] for m in marks)) == ['Producer', 'Studio'] and len([m for m in marks if m[0] == 'Producer']) == 2
                       and all(m[1] in '○!✓●' for m in marks) and hl == ['Studio'] and y0 == y1)
        print('Fehler:', errs, wperr)
        results.append(not errs and not wperr)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_wpsupp3149():
    """Credits Importer 3.149.0 / Companion 1.22.0 (review of Z-WIKICOMP): Discogs imported, Wikipedia added in the background (the release
    group's Wikidata item) and Wiki Prod taken over from it – the article's tab marks the producers' row (the marks of the release
    travel in one map: the Discogs tab keeps its own); a credit chosen in the dashboard lights its row of the infobox up."""
    EN = """{{Infobox album
| name = Testalbum
| producer = {{hlist|[[Wiki Prod]]}}
}}"""
    H.MB_EXTRA[H.RG] = [{'target-type': 'url', 'type': 'wikidata', 'url': {'resource': 'https://www.wikidata.org/wiki/Q900'}}]
    H.WD_ITEMS['Q900'] = {'sitelinks': {'enwiki': 'Testalbum (album)'}}
    H.WIKI_PAGES[('en', 'Testalbum (album)')] = {'text': EN, 'langlinks': []}
    H.WIKI_HTML[('en', 'Testalbum (album)')] = """<!doctype html><html><head><meta charset="utf-8"><title>Testalbum</title></head><body>
<table class="infobox"><tr><th colspan="2">Studio album by Test Band</th></tr><tr><th>Genre</th><td>Rock</td></tr>
<tr><th>Producer</th><td><a href="/wiki/Wiki_Prod">Wiki Prod</a></td></tr></table></body></html>"""
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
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

    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=True, gm_xhr=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, f"{LOGS}.some(x => /Added source: Wikipedia/.test(x))", 90)
        H.settle(pg, 500)
        pg.click('[data-act=supp-apply]')
        H.wait_for(pg, f"{LOGS}.some(x => /Used from Wikipedia/.test(x))", 30)
        wp, wperr = H.open_wikipedia(ctx, 'https://en.wikipedia.org/wiki/Testalbum_(album)')
        poll(wp, "document.querySelectorAll('.dci-wp-mark').length >= 1")
        marks = wp.evaluate("[...document.querySelectorAll('.dci-wp-mark')].map(m => m.closest('tr').querySelector('th').textContent)")
        print('Marken:', marks)
        results.append(marks == ['Producer'])
        print('Fehler:', errs, wperr)
        results.append(not errs and not wperr)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_cpnolink3124():
    """Companion 1.20.0 (Credits Importer 3.124.0, collected item Z-CPNOLINK): a Bandcamp album page while no dashboard of its release is
    open – a click on an artwork stays Bandcamp's (no large image of the companion, the click not taken; until 1.19.0 the companion's
    large image); the dashboard opened afterwards (the page not loaded again): the companion's large image."""
    # ([3.280.0] the fixed waits kept here: the case times what it tests, or waits for another tab)
    BAND = 'https://testband.bandcamp.com'
    ALBUM = f'{BAND}/album/testalbum'
    ART = 'https://f4.bcbits.com/img/a0111111111_10.jpg'
    PHOTO = 'https://f4.bcbits.com/img/0022222222_10.jpg'
    H.ARTISTS[3040] = (H.uid('dddddddd', 40), 'Test Band')
    H.BC_ARTISTS[BAND + '/'] = H.ARTISTS[3040]
    H.RELEASE_AC[:] = [(H.ARTISTS[3040][0], 'Test Band', 'Test Band', '')]
    TRACKS = [{'track_num': i + 1, 'title': t, 'title_link': f'/track/song-{i + 1}', 'duration': 180.0} for i, t in enumerate(H.TITLES)]
    page = H.bc_html({'artist': 'Test Band', 'current': {'title': 'Testalbum', 'credits': 'Test Band – guitar'}, 'trackinfo': TRACKS}, ALBUM)
    page = page.replace('<div id="name-section">', f'<div id="tralbumArt"><a class="popupImage" href="{ART}"><img src="{ART.replace("_10", "_7")}" alt=""></a></div>'
                        f'<div class="package-photo"><a class="popupImage" href="{PHOTO}"><img src="{PHOTO.replace("_10", "_7")}" alt=""></a></div><div id="name-section">', 1)
    H.BC_PAGES[ALBUM] = page
    orig_ws = H.ws_release

    def ws():
        d = orig_ws()
        d['relations'].append({'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}})
        for m in d['media']:
            m['format'] = 'Digital Media'
        return d
    H.ws_release = ws
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    # Bandcamp's own handling, in the bubbling phase: whether the click came through untaken (and no navigation)
    HOOK = "window.__taken = null; document.addEventListener('click', (e) => { if (e.target.closest('a.popupImage')) { window.__taken = e.defaultPrevented; e.preventDefault(); } });"
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        png = H.png_of(200, 150)
        ctx.route('https://f4.bcbits.com/**', lambda route: route.fulfill(body=png, content_type='image/png', headers={'Access-Control-Allow-Origin': '*'}))
        pg, errs = H.open_mb_edit(ctx, companion=True, gm_xhr=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        bc, bcerr = H.open_bandcamp(ctx, ALBUM)
        bc.wait_for_timeout(2000)
        bc.evaluate(HOOK)
        bc.click('.package-photo a.popupImage')
        bc.wait_for_timeout(800)
        a = bc.evaluate("[!!document.querySelector('#dci-art-big'), window.__taken]")
        print('A) ohne Dashboard: großes Bild, Klick genommen:', a)
        results.append(a == [False, False])
        H.open_dashboard(pg)
        H.wait_for(pg, f"{LOGS}.some(x => /Import complete/.test(x))", 60)
        H.wait_for(pg, "document.querySelector('[data-el=sync]').textContent.includes('connected')", 20)
        bc.wait_for_timeout(1500)
        bc.evaluate("window.__taken = null")
        bc.click('.package-photo a.popupImage')
        bc.wait_for_timeout(800)
        b2 = bc.evaluate("[!!document.querySelector('#dci-art-big'), window.__taken]")
        print('B) mit Dashboard:', b2)
        # (the companion takes the click before Bandcamp sees it)
        results.append(b2 == [True, None])
        print('Fehler:', errs, bcerr)
        results.append(not errs and not bcerr)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


run_cases(globals())
