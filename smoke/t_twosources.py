"""The box "Kraków 2018" (Barry Guy and Friends, five CDs; Discogs 25163152, Bandcamp, the back of the box): what two sources together give
(Credits Importer 3.233.0 ff.; the data and its target in smoke/data/krakow2018.json, the harness of it in krakow.py).

Cases: krakow3233 (3.233.0: the engineer's studio, tracks in short by media, live comments grouped and with their area, "Concept By,
Realization"), fast3234 (3.234.0: "⚡ Fast", the steps of the times named), twosources3235 (3.235.0: Discogs and Bandcamp completing each other,
both ways), cover3236 (3.236.0: the back of the box as an added text); `python3 t_twosources.py <case> …` runs only those."""
import harness as H  # noqa: F401 – used by the cases
H.NO_ANIM = True
from caserun import run_cases, sync_playwright  # noqa: E402
import krakow as K  # noqa: E402

# the comments of live recordings: their lines alone and their groups (position, text, ticked, notes)
LIVE_ALONE = """[...document.querySelectorAll('[data-el=livecom] tr[data-livecom]:not(.dci-livecom-sub)')].map(tr => [tr.querySelector('.dci-livecom-pos').textContent.trim(),
  tr.querySelector('[data-f=livecom-text]').value.replace(/[‐‑]/g, '-'), tr.querySelector('[data-f=livecom-on]').checked, tr.lastElementChild.textContent.replace(/\\s+/g, ' ').trim()])"""
LIVE_GROUPS = """[...document.querySelectorAll('[data-el=livecom] tr[data-livecom-group]')].map(tr => [tr.querySelector('.dci-livecom-pos').textContent.trim(),
  tr.querySelector('[data-act=livecom-group]').textContent.trim(), tr.querySelector('[data-f=livecom-text]').value.replace(/[‐‑]/g, '-'),
  tr.querySelector('[data-f=livecom-on]').checked, tr.lastElementChild.textContent.replace(/\\s+/g, ' ').trim(),
  tr.lastElementChild.querySelectorAll('.dci-livecom-warn').length])"""
# (0-based track sets → the short form of the tracks of a row)
SHORT = """(sets) => sets.map(s => window.__tracksShort({ level: 'recording', tracks: new Set(s) }))"""
SETS = [list(range(17)), [2, 3, 4, 5], list(range(16)), list(range(4, 12)) + [15, 16], [3] + list(range(12, 17)), [2, 3, 4, 5, 17], [0, 1], list(range(18))]


def _concept(rel):
    """Discogs: "Concept By, Realization – Hebert Cruz", "Concept By – Mario Burbano", "Realization – Lucia Martinez" (as Discogs 7627403 has
    them, split here to show each kind); Maya Homburger's baroque violin on 1-3 to 2-2 too (a run over the end of a medium)."""
    ex = lambda i, name, role: {'name': name, 'anv': '', 'join': '', 'role': role, 'tracks': '', 'id': i, 'resource_url': f'https://api.discogs.com/artists/{i}'}
    rel['extraartists'] += [ex(9101, 'Hebert Cruz', 'Concept By, Realization'), ex(9102, 'Mario Burbano', 'Concept By'), ex(9103, 'Lucia Martinez', 'Realization')]
    for t in rel['tracklist']:
        if t.get('position') in ('1-3', '1-4', '2-1', '2-2'):
            t['extraartists'] = t['extraartists'] + [ex(7011, 'Maya Homburger', 'Violin [Baroque Violin]')]


PEOPLE = {9101: ('Hebert Cruz', 'Hebert Cruz'), 9102: ('Mario Burbano', 'Mario Burbano'), 9103: ('Lucia Martinez', 'Lucía Martínez')}


def _run(p, off, take=False):
    """The CD imported (the release group Live), the live comments switched on: rows, ignored lines, the short tracks, the live comments."""
    K.setup('A', live=True, people=PEOPLE, discogs=_concept)
    H.RULES_OFF = list(off)
    b, pg, errs = K.open_import(p, 'A')
    H.settle(pg, 800)
    if pg.evaluate("!!document.querySelector('[data-act=livecom-yes]')"):
        pg.click('[data-act=livecom-yes]')
    H.wait_for(pg, "!!document.querySelector('[data-el=livecom] tr[data-livecom], [data-el=livecom] tr[data-livecom-group]')", 30)
    H.wait_still(pg, "(document.querySelector('[data-el=livecom]') || {}).innerHTML", 15, 600)
    # ([F-AFFILPLACE] 3.349.0, S262) the studio of the engineer held on Skip as S571 holds it: "Take anyway" – recorded at it as with S571 off until 3.348.0
    if take and pg.evaluate("(() => { const g = [...document.querySelectorAll('section.dci-group')].find(s => /^DTS/.test(s.querySelector('.dci-gname strong').textContent.trim()));"
                            " const b = g && g.querySelector('[data-el=uncr] [data-act=uncr-take]'); if (b) b.click(); return !!b; })()"):
        H.wait_still(pg, "document.body.innerHTML", 15, 600)
    out = {'rows': pg.evaluate(K.ROWS), 'ign': pg.evaluate("((window.__S.release || {}).ignored || []).map(x => [x.text, x.why])"),
           'short': pg.evaluate(SHORT, SETS), 'alone': pg.evaluate(LIVE_ALONE), 'groups': pg.evaluate(LIVE_GROUPS),
           'q028': pg.evaluate("[...document.querySelectorAll('[data-question=Q028]')].length"), 'errs': errs}
    b.close()
    return out


def case_krakow3233():
    """Credits Importer 3.233.0 (collected items Z-ENGSTUDIO, Z-TRACKSMEDIA, Z-LIVECOMGROUP, Z-LIVECOMAREA, Z-CONCEPTREAL; rules S568 – S572): the CD of
    "Kraków 2018" with Discogs, its release group Live.
    A) S571: "Recorded, mixed and mastered by [...] (DTS Studio)" in the notes gives DTS Studio no "recorded at" (Discogs lists Alchemia and Radio
       Kraków "Recorded At"; listed as left out, "the studio of the engineer"); Discogs's "Recorded By – DTS Studio, Kraków" of a place is left out,
       said at the row; "Mixed At" and "Mastered At" stay; Alchemia on 1.1–4.5, Radio Kraków on 5.1.
    B) S568: tracks in short – "media 1–4", "tracks 1.3–2.2", "media 1–3, 4.1–4.4", "media 2–3, 4.4, 4.5", "1.4, medium 4", "1.3–2.2, medium 5",
       "tracks 1.1, 1.2", "all 18 tracks".
    C) Live comments: 1.1–4.5 one line "live, 2018-10: Alchemia Club, Kraków, Poland" (17 tracks; the place as the notes credit it), 5.1 its own. S571 off (DTS Studio recorded at too):
       S570 – both places in Kraków: "live, 2018-10: Kraków, Poland", the places said once at the line, ticked. S570 off too: S569 – the 17 tracks
       with "Different places …" still one line, the warning once.
    D) S572: "Concept By, Realization" one row – creative direction on the release group, credited "concept, realization"; "Concept By" credited
       "concept"; "Realization" alone asked (Q028).
    E) All five rules off: as until 3.232.0 – DTS Studio recorded at, "tracks 1.1–1.4, 2.1–2.4, …", every line with a note alone, "concept" a
       miscellaneous support and "Realization" a graphic design."""
    results = []
    with sync_playwright() as p:
        o = _run(p, [])
        rows = [r for r in o['rows'] if r['level'] != 'skip']
        dts = [(r['raw'], r['level'], r['notes']) for r in o['rows'] if r['company'] and r['name'].startswith('DTS')]
        places = {r['mb'] or r['name']: r['tracks'] for r in rows if r['company'] and r['raw'] == 'Recorded At'}
        print('A)', dts, places, [x for x in o['ign'] if x[1] == 'engStudio'])
        results.append(not any(x[0] == 'Recorded At' and x[1] != 'skip' for x in dts) and ('Recorded By', 'skip', ['engStudio']) in [(a, b, c) for a, b, c in dts]
                       and any(x[0] == 'Mixed At' and x[1] != 'skip' for x in dts) and any(x[0] == 'Mastered At' and x[1] != 'skip' for x in dts)
                       and places.get('Alchemia') == list(range(1, 18)) and places.get('Radio Kraków SA.') == [18]
                       and any(x[1] == 'engStudio' and 'DTS Studio' in x[0] for x in o['ign']))
        print('B)', o['short'])
        results.append(o['short'] == ['media 1–4', 'tracks 1.3–2.2', 'media 1–3, 4.1–4.4', 'media 2–3, 4.4, 4.5', '1.4, medium 4', '1.3–2.2, medium 5',
                                      'tracks 1.1, 1.2', 'all 18 tracks'])
        print('C)', o['groups'], o['alone'])
        g = o['groups']
        results.append(len(g) == 1 and g[0][1] == '▸ 17 tracks' and g[0][2] == 'live, 2018-10: Alchemia Club, Kraków, Poland' and g[0][3] is True
                       and [x[1] for x in o['alone']] == ['live, 2018-10-13: Radio Kraków, Kraków, Poland'])
        cd = {r['name']: [(x['types'][:1], x['level'], x['credit']) for x in o['rows'] if x['name'] == r['name'] and x['level'] != 'skip']
              for r in o['rows'] if r['name'] in ('Hebert Cruz', 'Mario Burbano', 'Lucia Martinez')}
        print('D)', cd, 'Q028:', o['q028'])
        results.append(cd.get('Hebert Cruz') == [(['creative direction'], 'release_group', 'concept, realization')]
                       and cd.get('Mario Burbano') == [(['creative direction'], 'release_group', 'concept')]
                       and len(cd.get('Lucia Martinez') or []) == 1 and cd['Lucia Martinez'][0][0] == [] and o['q028'] >= 1)
        results.append(not o['errs'])
        o2 = _run(p, ['S571'], take=True)  # ([F-AFFILPLACE] 3.349.0) S262 holds the studio too – taken anyway
        g2 = o2['groups']
        print('C) S571 off:', g2, o2['alone'])
        results.append(len(g2) == 1 and g2[0][1] == '▸ 17 tracks' and g2[0][2] == 'live, 2018-10: Kraków, Poland' and g2[0][3] is True
                       and 'Places in the same area: ' in g2[0][4] and g2[0][4].count('Places in the same area') == 1
                       and [x[1] for x in o2['alone']] == ['live, 2018-10-13: Kraków, Poland'])
        o3 = _run(p, ['S571', 'S570'], take=True)
        g3 = o3['groups']
        print('C) S571, S570 off:', g3, o3['alone'])
        results.append(len(g3) == 1 and g3[0][1] == '▸ 17 tracks' and g3[0][3] is False and g3[0][5] == 1 and g3[0][4].count('Different places') == 1)
        o4 = _run(p, ['S568', 'S569', 'S570', 'S571', 'S572'], take=True)
        dts4 = [(r['raw'], r['level']) for r in o4['rows'] if r['company'] and r['name'].startswith('DTS') and r['level'] != 'skip']
        cd4 = sorted((x['types'][:1], x['credit']) for x in o4['rows'] if x['name'] == 'Hebert Cruz' and x['level'] != 'skip')
        print('E)', dts4, o4['short'][:2], len(o4['groups']), len(o4['alone']), cd4)
        results.append(('Recorded At', 'recording') in dts4 and o4['short'][0] == 'tracks 1.1–1.4, 2.1–2.4, 3.1–3.4, 4.1–4.5' and o4['short'][1] == 'tracks 1.3, 1.4, 2.1, 2.2'
                       and not o4['groups'] and len(o4['alone']) == 18 and cd4 == [(['graphic design'], 'realization'), (['misc'], 'concept')])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_fast3234():
    """Credits Importer 3.234.0 (collected items Z-FASTMODE, Z-TIMINGNAMES2; rules S573, S574): the CD of "Kraków 2018" (its release group Live, the
    live comments on).
    A) "⚡ Fast" on (stored before): the log says what is left out; no works on the artists' pages read (no browse of works or recordings), no
       missing links looked up, no sources of other releases; the works matrix says so with "Read them now"; the works of the writers are still
       searched; "More" of the head shows ⚡ Fast pressed, ⚙ Settings → General ticked.
    B) "Read them now": the works of the artists are read (browses), the line goes.
    C) The times of the import name every step (no "?"; "areas of the live comments"), "⚡ fast" at the end.
    D) ⚡ Fast off in "More": stored as off; the missing links are looked up now.
    E) Without the switch stored: an import reads the artists' works at once (as until 3.233.0)."""
    results = []
    INIT = "if (!localStorage.getItem('dci-store-epoch')) localStorage.setItem('dci-store-epoch', '4'); if (localStorage.getItem('dci-fast') === null && !sessionStorage.getItem('dci-t')) { localStorage.setItem('dci-fast', 'true'); sessionStorage.setItem('dci-t', '1'); }"
    with sync_playwright() as p:
        K.setup('A', live=True)
        H.BROWSES.clear()
        b, pg, errs = K.open_import(p, 'A', init=INIT)
        if pg.evaluate("!!document.querySelector('[data-act=livecom-yes]')"):
            pg.click('[data-act=livecom-yes]')
        H.settle(pg, 4000)
        lg = pg.evaluate(K.LOG)
        line = pg.evaluate("(document.querySelector('[data-el=aw-line]') || {textContent: ''}).textContent.trim()")
        more = pg.evaluate("(document.querySelector('#dci-overlay [data-act=fast-mode]') || {}).getAttribute ? document.querySelector('#dci-overlay [data-act=fast-mode]').getAttribute('aria-pressed') : null")
        H.open_settings(pg, 'general')
        box = pg.evaluate("(document.querySelector('[data-set=fast-mode]') || {}).checked")
        timing = [x for x in lg if 'Times of this import' in x]
        print('A)', [x for x in lg if 'Fast' in x], '| line:', line, '| More:', more, box, '| browses:', len(H.BROWSES))
        results.append(any('⚡ Fast: left out' in x for x in lg) and len(H.BROWSES) == 0 and 'Read them now' in line and more == 'true' and box is True
                       and not any('missing links' in x for x in timing) and not any('other releases of the group' in x for x in timing)
                       and any('works of the writers' in x or 'Work search' in x for x in lg))
        pg.click('[data-el=aw-line] [data-act=mx-aw-fast]')
        H.wait_for(pg, f"{len(H.BROWSES)} < 0 || [...document.querySelectorAll('#dci-log li')].some(li => /read now/.test(li.textContent))", 20)
        H.settle(pg, 3000)
        line2 = pg.evaluate("(document.querySelector('[data-el=aw-line]') || {textContent: ''}).textContent.trim()")
        print('B) browses:', len(H.BROWSES), '| line:', line2)
        results.append(len(H.BROWSES) > 0 and 'Read them now' not in line2)
        lg = pg.evaluate(K.LOG)
        timing = [x for x in lg if 'Times of this import' in x]
        print('C)', timing[-1][:400] if timing else None)
        results.append(bool(timing) and ' ? ' not in timing[-1] and '; ?' not in timing[-1] and timing[-1].rstrip().endswith('⚡ fast') and 'areas of the live comments' in timing[-1])
        pg.evaluate("document.querySelector('#dci-overlay [data-act=head-more]').click()")
        H.settle(pg, 200)
        pg.evaluate("document.querySelector('#dci-overlay [data-act=fast-mode]').click()")
        H.settle(pg, 3000)
        # ([F-TESTFLAKY] 3.296.0) the stored value itself is waited for – a quiet page does not say that it was written
        H.wait_ok(pg, "localStorage.getItem('dci-fast') === null", 10)
        st = pg.evaluate("localStorage.getItem('dci-fast')")
        lg = pg.evaluate(K.LOG)
        print('D) stored:', st, [x for x in lg if 'Fast import' in x][-1:])
        results.append(st is None and any('⚡ Fast import' in x and 'off' in x for x in lg))
        results.append(not errs)
        b.close()
        H.BROWSES.clear()
        b, pg, errs = K.open_import(p, 'A')
        H.settle(pg, 3000)
        lg = pg.evaluate(K.LOG)
        print('E) browses:', len(H.BROWSES), [x for x in lg if 'Fast' in x])
        results.append(len(H.BROWSES) > 0 and not any('⚡ Fast: left out' in x for x in lg))
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def _two(p, direction, supp, off=()):
    """An import with the added source (taken as preselected): the rows before and after, the items, the ignored lines, the log."""
    K.setup(direction)
    H.RULES_OFF = list(off)
    b, pg, errs = K.open_import(p, direction)
    before = pg.evaluate(K.ROWS)
    items = K.add_source(pg, supp)
    out = {'before': before, 'items': items, 'rows': pg.evaluate(K.ROWS), 'log': pg.evaluate(K.LOG), 'errs': errs, 'why': K.add_source.why}
    b.close()
    return out


def case_twosources3235():
    """Credits Importer 3.235.0 (collected item Z-TWOSOURCES; rules S575 – S580): "Kraków 2018" – Discogs has who plays on each track, Bandcamp the
    instruments in its titles; the goal: the right performers on every track with the right instruments on the right date, from either side.
    A) The CD with Discogs, "＋ Source" its Bandcamp album (taken as preselected): all 65 people of the tracks with their instruments and dates, none
       on a track too many – the list without tracks only confirms (S575), the titles' instruments replace "performer" (S576; Ken Vandermark's
       saxophone by his surname), the tracks of both join (Guy's double bass 1.3–3.4, 4.4, 4.5); no item puts anyone on every track.
    B) The digital release with Bandcamp: already the trio's members on 1.3/1.4 (S578, "Aurora Trio: Fernández p // Guy, db // …") and the list's
       people on 5.1 ("Barry Guy and Friends" excludes nobody); the composer of the list not on the improvisations (S580). "＋ Source" Discogs:
       all 65 with their dates (its notes, S579), Alchemia on 1.1–4.5 and Radio Kraków on 5.1, DTS Studio no place recorded at, Discogs's
       "Performer" confirmed where an instrument is there (S577), Vandermark with the saxophone of the titles, the conductor on 5.1 only.
    C) The six rules off: A as until 3.234.0 – people on tracks too many."""
    results = []
    with sync_playwright() as p:
        a = _two(p, 'A', 'bandcamp')
        sa, ca = K.summary(a['rows'])
        print('A) before:', K.summary(a['before'])[0], '| after:', sa)
        print('   items:', [(x['kind'], x['name'], x['rel'], x['tracks'], x['sel'], x['why']) for x in a['items'] if x['kind'] != 'unrec'])
        vand = [(r['raw'], r['level'], r['tracks']) for r in a['rows'] if r['mb'] == 'Ken Vandermark' or r['name'] == 'Ken Vandermark']
        guy = [r['tracks'] for r in a['rows'] if r['name'] == 'Barry Guy' and r['primary'] == 'double bass' and r['level'] == 'recording']
        print('   Vandermark:', vand, '| Guy double bass:', guy, '| why:', a['why'][:3])
        results.append(len(ca['ok']) == 65 and not ca['extra'] and not ca['date'] and not any(x['all'] and x['sel'] and x['kind'] in ('differ', 'role') for x in a['items'])
                       and ('Saxophone', 'recording', [5, 6, 7, 8, 13, 14, 15]) in vand and any(x[0] == 'Performer' and x[1] == 'skip' for x in vand)
                       and [3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 16, 17] in guy and any(w[0] == 'union' for w in a['why']) and not a['errs'])
        b = _two(p, 'B', 'discogs')
        sb0, cb0 = K.summary(b['before'])
        sb, cbb = K.summary(b['rows'])
        trio = sorted(t for (t, who) in cb0['ok'] if t in (3, 4) and who in ('Agustí Fernández', 'Barry Guy'))
        friends = sorted(who for (t, who) in cb0['ok'] + [(t, w) for t, w, *_ in cb0['less']] if t == 18)
        comp0 = [r['tracks'] for r in b['before'] if r['name'] == 'Barry Guy' and 'composer' in r['types'] and r['level'] != 'skip']
        print('B) before:', sb0, '| trio:', trio, '| on 5.1:', friends, '| composer:', comp0)
        results.append(trio == [3, 3, 4, 4] and {'Agustí Fernández', 'Percy Pursglove', 'Mette Rasmussen', 'Torben Snekkestad', 'Rafał Mazur', 'Paul Lytton', 'Ramón López'} <= set(friends)
                       and comp0 == [[18]])
        places = {r['mb'] or r['name']: r['tracks'] for r in b['rows'] if r['company'] and r['raw'] == 'Recorded At' and r['level'] != 'skip'}
        dts = [(r['raw'], r['level']) for r in b['rows'] if r['company'] and 'DTS' in r['name'] and r['level'] != 'skip']
        cond = [r['tracks'] for r in b['rows'] if r['name'] == 'Barry Guy' and 'conductor' in r['types'] and r['level'] != 'skip']
        vand = [(r['raw'], r['tracks']) for r in b['rows'] if 'Vandermark' in r['name'] and r['level'] != 'skip']
        perf = [r for r in b['rows'] if r['supp'] and 'performer' in r['types'] and r['name'] != 'Aurora Trio']
        print('B) after:', sb, '| places:', places, '| DTS:', dts, '| conductor:', cond, '| Vandermark:', vand, '| new performer rows:', len(perf))
        results.append(len(cbb['ok']) == 65 and not cbb['extra'] and not cbb['date'] and places.get('Alchemia') == list(range(1, 18)) and places.get('Radio Kraków SA.') == [18]
                       and not any(x[0] in ('Recorded At', 'Recorded By') for x in dts) and cond == [[18]] and vand == [('Saxophone', [5, 6, 7, 8, 13, 14, 15])] and not perf
                       and not b['errs'])
        c = _two(p, 'A', 'bandcamp', off=['S575', 'S576', 'S577', 'S578', 'S579', 'S580'])
        sc, cc = K.summary(c['rows'])
        print('C) off:', sc)
        results.append(len(cc['extra']) > 50)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_cover3236():
    """Credits Importer 3.236.0 (collected item Z-COVERLAYOUT; rule S581): the digital release of "Kraków 2018" with Bandcamp, "＋ Source → Text" the back
    of the box (its text as the text recognition gives it).
    A) All 65 people of the tracks with their instruments and dates (Vandermark by his surname, as the box and Bandcamp name him): the track lines
       "Lopez // Mazur // Pursglove 28:52" under "CD#1 Alchemia Club" are performers of their tracks; "Aurora Trio:" with its members and their
       instruments on 1.3 and 1.4; the lineup of "this composition" on 5.1 only; the dates on their media ("Recorded: … at the Alchemia Club",
       "October 13, 2018 at Radio Kraków").
    B) No entry "Aurora Trio" with a member's line as its role; Alchemia Club on 1.1–4.5, Radio Kraków on 5.1, DTS STUDIO no place recorded at;
       "ZAIKS/BIEM" no holder of the ℗ (left out, a rights society); "MW1031-2" no date; at most two lines not recognized ("5 CD's BOX",
       "WWW.NOTTWO.COM").
    C) S581 off: the track lines not recognized again, people missing on tracks (until 3.365.0 also some too many: the lineup below "Aurora Trio:" read as roles of the trio)."""
    results = []
    with sync_playwright() as p:
        K.setup('B')
        b, pg, errs = K.open_import(p, 'B')
        items = K.add_source(pg, 'text')
        rows = pg.evaluate(K.ROWS)
        pool = pg.evaluate("window.__S.datePool.map(d => d.begin ? [d.begin.year, d.begin.month, d.begin.day].filter(Boolean).join('-') : '')")
        ign = pg.evaluate("((window.__S.supp || {}).rel || {}).ignored || []")
        lg = pg.evaluate(K.LOG)
        b.close()
        sc, cc = K.summary(rows)
        unrec = [x['line'] for x in items if x['kind'] == 'unrec']
        print('A)', sc, [x for x in lg if 'layout of the text' in x])
        results.append(len(cc['ok']) == 65 and not cc['extra'] and not cc['date'] and not errs)
        places = {r['name']: r['tracks'] for r in rows if r['company'] and r['raw'] == 'Recorded At' and r['level'] != 'skip'}
        trio = [r for r in rows if r['name'] == 'Aurora Trio']
        print('B) places:', places, '| Aurora Trio rows:', len(trio), '| pool:', pool, '| ignored:', [(x.get('text'), x.get('why')) for x in ign], '| unrec:', unrec)
        results.append(places.get('Alchemia Club') == list(range(1, 18)) and places.get('Radio Kraków') == [18] and not any('DTS' in k for k in places)
                       and not trio and not any(str(x).startswith('1031') for x in pool) and any(x.get('why') == 'society' and 'ZAIKS' in x.get('text', '') for x in ign)
                       and len(unrec) <= 2)
        K.setup('B')
        H.RULES_OFF = ['S581']
        b, pg, errs = K.open_import(p, 'B')
        items = K.add_source(pg, 'text')
        rows = pg.evaluate(K.ROWS)
        b.close()
        s2, c2 = K.summary(rows)
        unrec = [x['line'] for x in items if x['kind'] == 'unrec']
        print('C) off:', s2, len(unrec), 'not recognized')
        results.append(len(unrec) > 20 and len(c2['ok']) < 65 and not c2['extra'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_nameothersrc3330():
    """Credits Importer 3.330.0 (collected item F-NAMEOTHERSRC; rules S930, S759, S510): an added text knows the names of the dashboard's people.
    A) Discogs imported (Ann Rep among its people), "＋ Text" with "ann rep saxophone" – written small, a name and its instrument: Ann Rep of the
       dashboard (the line read, no new entry "Ann Rep"); until 3.329.0 the line not recognized.
    B) The reader inside the page, with the names of the dashboard: "jane doe bass" / "max mold drums" below each other – both persons, sure (no
       mark); without them both persons marked as written small (S759 as before).
    C) A line written small that is a name and its instrument below "Jane Doe - bass": a person of its own (with the name known: Max Mold, drums;
       unknown: not recognized) – not the roles "max mold drums" of Jane Doe (until 3.329.0). Neighbours: "double bass, upright bass" below it
       stay her roles.
    D) S930 off: A as until 3.329.0 (not recognized)."""
    main0 = H.MAIN
    H.MAIN = H.MAIN.replace('  function sourceContext() {', '  window.__dci = { get SOURCES() { return SOURCES; }, ctx: () => sourceContext() };\n  function sourceContext() {', 1)
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    READ = """([text, known]) => { const r = window.__dci.SOURCES.text.toRelease({ text }, { ...window.__dci.ctx(), knownNames: known });
      return { c: r.credits.map(c => [c.who.name, c.role, c.nameGuess ? c.nameGuess.kind : '']), un: r.unrecognized }; }"""

    def run(p, off=()):
        H.RULES_OFF = list(off)
        try:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
        finally:
            H.RULES_OFF = []
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        reads = None
        if not off:
            reads = [pg.evaluate(READ, [t, k]) for t, k in (
                ('jane doe bass\nmax mold drums', ['Jane Doe', 'Max Mold']), ('jane doe bass\nmax mold drums', []),
                ('Jane Doe - bass\nmax mold drums', ['Jane Doe', 'Max Mold']), ('Jane Doe - bass\nmax mold drums', []),
                ('Jane Doe - bass\ndouble bass, upright bass', ['Jane Doe', 'Max Mold']))]
        H.open_supp(pg)
        pg.click('[data-act=supp-text]')
        H.settle(pg, 300)
        pg.fill('[data-f=text-src]', 'ann rep saxophone')
        pg.click('[data-act=supp-text-load]')
        H.wait_for(pg, "!!(window.__S.supp && window.__S.supp.rel)", 30)
        H.settle(pg, 1500)
        sp = pg.evaluate("(() => { const sp = window.__S.supp; return { c: (sp.rel.credits || []).map(c => [c.who.name, c.role]), un: sp.rel.unrecognized || [],"
                         " items: (sp.items || []).map(it => [it.kind, it.name || (it.who && it.who.name) || '']) }; })()")
        table = pg.evaluate("[...document.querySelectorAll('[data-el=supp] tr')].map(tr => tr.innerText.replace(/\\s+/g, ' ').trim()).filter(t => /^(new entry|new role|more tracks)/.test(t)).map(t => t.slice(0, 50))")
        b.close()
        return reads, sp, table, errs
    results = []
    try:
        with sync_playwright() as p:
            reads, sp, table, errs = run(p)
            print('A)', sp, table)
            results.append(sp['c'] == [['Ann Rep', 'saxophone']] and not sp['un'] and not any(t.startswith('new entry') for t in table) and any('Ann Rep' in t for t in table))
            print('B)', reads[0], reads[1])
            results.append(reads[0]['c'] == [['Jane Doe', 'bass', ''], ['Max Mold', 'drums', '']] and not reads[0]['un']
                           and reads[1]['c'] == [['Jane Doe', 'bass', 'small'], ['Max Mold', 'drums', 'small']] and not reads[1]['un'])
            print('C)', reads[2], reads[3], reads[4])
            results.append(reads[2]['c'] == [['Jane Doe', 'bass', ''], ['Max Mold', 'drums', '']] and reads[3]['c'] == [['Jane Doe', 'bass', '']] and reads[3]['un'] == ['max mold drums']
                           and reads[4]['c'] == [['Jane Doe', 'bass', ''], ['Jane Doe', 'double bass', ''], ['Jane Doe', 'upright bass', '']])
            _, sp2, table2, errs2 = run(p, off=['S930'])
            print('D)', sp2, table2)
            results.append(not sp2['c'] and sp2['un'] == ['ann rep saxophone'])
            print('Fehler:', errs, errs2)
            results.append(not errs and not errs2)
    finally:
        H.MAIN = main0
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def ts3330_run(p, album, credits, titles, rel=None, off=(), apply=False, secs=None, mb_len=None, pick=None):
    """Discogs imported (its release changed by `rel`), Bandcamp (`titles`, `credits`, the lengths `secs`) added: the supplement's items, its notes,
    the marks of the rows; MusicBrainz's tracks `mb_len` ms long; `pick`: the button of the question clicked (its position), then read again."""
    orig, ws0 = H.discogs_release, H.ws_release
    H.BC_PAGES[album] = H.bc_page({'artist': 'Test Band', 'current': {'title': 'Testalbum', 'credits': credits, 'about': ''},
                                   'trackinfo': [{'track_num': i + 1, 'title': t, 'duration': (secs or {}).get(i, 180.0)} for i, t in enumerate(titles)]})
    if rel:
        H.discogs_release = lambda: rel(orig())
    if mb_len:
        def ws(full=False):
            d = ws0(full)
            for m in d.get('media', []):
                for t in m.get('tracks', []):
                    t['length'] = mb_len
            return d
        H.ws_release = ws
    H.RULES_OFF = list(off)
    try:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
    finally:
        H.RULES_OFF = []
    try:
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.open_supp(pg)
        pg.fill('[data-f=supp-url]', album)
        pg.click('[data-act=supp-url]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Added source: Bandcamp/.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        state = lambda: {  # noqa: E731
            'items': pg.evaluate("(window.__S.supp.items || []).filter(it => it.kind !== 'unrec').map(it => [it.kind, it.name || '', (it.tracks || []).map(i => i + 1).join(','), !!it.narrow])"),
            'bonus': pg.evaluate("(() => { const x = document.querySelector('[data-el=supp-bonus]'); return x ? x.textContent.trim() : null; })()"),
            'warn': pg.evaluate("[...document.querySelectorAll('[data-el=supp] .dci-warn')].map(x => x.textContent.trim()).filter(t => /check the track/i.test(t))"),
            'log': pg.evaluate("[...document.querySelectorAll('#dci-log li')].map(li => li.textContent).filter(t => /bonus tracks/.test(t))"),
        }
        out = state()
        out['ask'] = pg.evaluate("[...document.querySelectorAll('[data-el=supp-bonus-ask] [data-act=supp-bonus-pick]')].map(b => b.textContent.trim())")
        if pick:
            pg.evaluate("(p) => [...document.querySelectorAll('[data-act=supp-bonus-pick]')].find(b => b.textContent.trim().startsWith(p + ' ·')).click()", pick)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Added source: Bandcamp/.test(li.textContent)).length >= 2", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            out['picked'] = state()
        MARKS = ("[...new Set([...document.querySelectorAll('.dci-srcmark-all')].map(m => { const h = m.closest('[data-row],[data-rows]'); const id = h ? (h.dataset.row || h.dataset.rows.split(',')[0]) : '';"
                 " const r = window.__S.rows.find(x => String(x.id) === id); return JSON.stringify([r ? (window.__S.artists.get(r.artistKey) || {}).name : '', m.textContent.trim(), m.title]); }))].map(x => JSON.parse(x))")
        out['marks'] = pg.evaluate(MARKS)
        if apply:
            pg.evaluate("(() => { const x = document.querySelector('[data-act=supp-apply]'); if (x && !x.disabled) x.click(); })()")
            H.wait_still(pg, "document.body.innerHTML", 15, 500)
            out['marks2'] = pg.evaluate(MARKS)
            out['rows'] = pg.evaluate("window.__S.rows.filter(r => r.level !== 'skip').map(r => [(window.__S.artists.get(r.artistKey) || {}).name, r.raw, [...r.tracks].sort((a, b) => a - b).map(i => i + 1).join(','), r.allSaidBy || []])")
        out['errs'] = errs
        b.close()
        return out
    finally:
        H.discogs_release, H.ws_release = orig, ws0


def case_bonustitles3330():
    """Credits Importer 3.330.0 (collected item F-BONUSTITLES, decided 2026-12-14; rule S931; S714, S447): an added source of an edition with bonus tracks,
    its tracks by their titles.
    A) Discogs imported (4 tracks), Bandcamp added with 6 – "Song One", "Bonus A", "Song Two", "Song Three", "Song Four", "Bonus B": Jane Roe's drums
       on its tracks 3 and 4 are on tracks 2 and 3 here; the piano only on "Bonus A" and the saxophone only on "Bonus B" are left aside (said
       above the list, with the roles); the synthesizer without tracks on all 4; the guitar on its tracks 3 and 6 on track 2 here. No "check the
       track numbers"; the log says it.
    B) A title of this release missing at the added source: as before (by position, with the warning; a number beyond this release's tracks not
       read – the saxophone on track 6 not recognized, the guitar on track 3).
    C) S931 off: by position, with the warning, as until 3.329.0.
    D) Two versions of a title ("Song Two (Remastered)", "Song Two (Live)"), the length no help: asked ("which track of Bandcamp is it?"), as before
       meanwhile; the answer "3 · Song Two (Live)" – read again by the titles with it (drums on its 3, 4 → 2, 3 here).
    E) A title twice as written – "Song Two (Demo)" before "Song Two": the one as written (its 3), the demo a bonus track (drums on its 2, 3 → 2).
    F) The length decides: "Song Two (Remastered)" 3:00 as MusicBrainz's track, "Song Two (Live)" 4:10 – no question, the remastered one."""
    album = 'https://bonustest.bandcamp.com/album/testalbum'
    titles = ['Song One', 'Bonus A', 'Song Two', 'Song Three', 'Song Four', 'Bonus B']
    credits = 'Jane Roe – drums (tracks 3, 4)\nMax Mold – piano (track 2)\nBob Bonus – saxophone (track 6)\nAnn Lee – synthesizer\nCy Twin – guitar (tracks 3, 6)'
    main0 = H.MAIN
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    results = []
    try:
        with sync_playwright() as p:
            a = ts3330_run(p, album, credits, titles)
            print('A)', a['items'], '|', a['bonus'], '|', a['warn'], a['log'])
            it = {x[1]: x for x in a['items']}
            results.append(it.get('Jane Roe', [None, None, ''])[2] == '2,3' and 'Max Mold' not in it and 'Bob Bonus' not in it and it.get('Ann Lee', [None, None, ''])[2] == '1,2,3,4'
                           and a['bonus'] and 'Bonus A, Bonus B' in a['bonus'] and 'Max Mold – piano' in a['bonus'] and 'Bob Bonus – saxophone' in a['bonus']
                           and it.get('Cy Twin', [None, None, ''])[2] == '2' and not a['warn'] and bool(a['log']))
            b = ts3330_run(p, album, credits, ['Song One', 'Bonus A', 'Song Two', 'Song Tree', 'Song Four', 'Bonus B'])
            print('B)', b['items'], '|', b['bonus'], '|', b['warn'])
            itb = {x[1]: x for x in b['items']}
            results.append(b['bonus'] is None and bool(b['warn']) and itb.get('Jane Roe', [None, None, ''])[2] == '3,4' and 'Max Mold' in itb and 'Bob Bonus' not in itb
                           and itb.get('Cy Twin', [None, None, ''])[2] == '3')
            c = ts3330_run(p, album, credits, titles, off=['S931'])
            print('C)', c['items'], '|', c['bonus'], '|', c['warn'])
            itc = {x[1]: x for x in c['items']}
            results.append(c['bonus'] is None and bool(c['warn']) and itc.get('Jane Roe', [None, None, ''])[2] == '3,4' and itc.get('Cy Twin', [None, None, ''])[2] == '3')
            two = ['Song One', 'Song Two (Remastered)', 'Song Two (Live)', 'Song Three', 'Song Four', 'Bonus B']
            d = ts3330_run(p, album, 'Jane Roe – drums (tracks 3, 4)', two, pick='3')
            print('D)', d['ask'], d['bonus'], d['items'], '| danach:', d.get('picked'))
            dp = d.get('picked') or {}
            results.append(d['ask'] == ['2 · Song Two (Remastered) (3:00)', '3 · Song Two (Live) (3:00)'] and d['bonus'] is None and bool(d['warn'])
                           and dp.get('bonus') and 'Song Two (Remastered), Bonus B' in dp['bonus'] and [x[2] for x in dp.get('items', []) if x[1] == 'Jane Roe'] == ['2,3'])
            e = ts3330_run(p, album, 'Jane Roe – drums (tracks 2, 3)', ['Song One', 'Song Two (Demo)', 'Song Two', 'Song Three', 'Song Four', 'Bonus B'])
            print('E)', e['ask'], e['bonus'], e['items'])
            results.append(not e['ask'] and e['bonus'] and 'Song Two (Demo), Bonus B' in e['bonus'] and [x[2] for x in e['items'] if x[1] == 'Jane Roe'] == ['2'])
            f = ts3330_run(p, album, 'Jane Roe – drums (tracks 2, 3)', two, secs={2: 250.0}, mb_len=180000)
            print('F)', f['ask'], f['bonus'], f['items'])
            results.append(not f['ask'] and f['bonus'] and 'Song Two (Live), Bonus B' in f['bonus'] and [x[2] for x in f['items'] if x[1] == 'Jane Roe'] == ['2'])
            print('Fehler:', a['errs'], b['errs'], c['errs'], d['errs'], e['errs'], f['errs'])
            results.append(not any(x['errs'] for x in (a, b, c, d, e, f)))
    finally:
        H.MAIN = main0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_allsaid3330():
    """Credits Importer 3.330.0 (collected item F-GENERALVSTRACKS, decided 2026-12-14; rule S932; S575): the tracks named win over "all tracks" –
    and the row says that the other source names all.
    A) Discogs names Bass Man's bass on tracks 1, 2; Bandcamp names "Bass Man – bass" without tracks: confirmed (as before), the row keeps 1, 2 and
       is marked "BC: all" (its tooltip: Bandcamp names all tracks for it).
    B) Discogs names Guitar Guy's guitar without tracks; Bandcamp on tracks 2, 3: narrowed (as before); taken over, the row marked "DG: all".
    C) A role both name on all tracks: no mark.
    D) S932 off: no marks, the rows as in A and B."""
    album = 'https://allsaid.bandcamp.com/album/testalbum'
    credits = 'Bass Man – bass\nGuitar Guy – guitar (tracks 2, 3)\nDrum Guy – drums'

    def rel(d):
        for e in d['extraartists']:
            if e['name'] == 'Bass Man':
                e['tracks'] = '1, 2'
        return d
    main0 = H.MAIN
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    results = []
    try:
        with sync_playwright() as p:
            a = ts3330_run(p, album, credits, list(H.TITLES), rel=rel, apply=True)
            print('A)', a['marks'], '| Punkte:', a['items'])
            results.append(['Bass Man', 'BC: all', 'Bandcamp names all tracks for it – the tracks named here count'] in a['marks'])
            rows = {x[0]: x for x in a['rows']}
            print('B)', a['marks2'], rows.get('Guitar Guy'), rows.get('Bass Man'))
            results.append(['Guitar Guy', 'DG: all', 'Discogs names all tracks for it – the tracks named here count'] in a['marks2'] and rows.get('Guitar Guy', [0, 0, ''])[2] == '2,3'
                           and rows.get('Bass Man', [0, 0, ''])[2] == '1,2')
            print('C)', [m for m in a['marks2'] if m[0] == 'Drum Guy'])
            results.append(not any(m[0] == 'Drum Guy' for m in a['marks2']) and len(a['marks2']) == 2)
            d = ts3330_run(p, album, credits, list(H.TITLES), rel=rel, apply=True, off=['S932'])
            rows_d = {x[0]: x for x in d['rows']}
            print('D)', d['marks'], d['marks2'], rows_d.get('Guitar Guy'), rows_d.get('Bass Man'))
            results.append(not d['marks'] and not d['marks2'] and rows_d.get('Guitar Guy', [0, 0, ''])[2] == '2,3' and rows_d.get('Bass Man', [0, 0, ''])[2] == '1,2')
            print('Fehler:', a['errs'], d['errs'])
            results.append(not a['errs'] and not d['errs'])
    finally:
        H.MAIN = main0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_bonuskeep3335():
    """Credits Importer 3.335.0 (collected item F-BONUSPICKKEEP, decided 2026-12-15; rule S940; S931, S929) – Discogs imported, Bandcamp added with
    "Song Two (Remastered)" and "Song Two (Live)" (the length no help): "which track of Bandcamp is it?" answered "3 · Song Two (Live)".
    A) The source says the track decided so – "“Song Two” of this release = 3 of Bandcamp (your answer)" – with "change".
    B) The page loaded again, the import and Bandcamp again: no question – the answer kept with the import (⚙ Remember on); Jane Roe's drums on 2, 3
       (until 3.334.0 asked again).
    C) "change": the answer forgotten, the source read again – the question again.
    D) Answered again, then "↻ Repeat import" afresh: forgotten – Bandcamp added again asks.
    E) S940 off: the page loaded again – asked again (as until 3.334.0)."""
    album = 'https://bonuskeep.bandcamp.com/album/testalbum'
    two = ['Song One', 'Song Two (Remastered)', 'Song Two (Live)', 'Song Three', 'Song Four', 'Bonus B']
    H.BC_PAGES[album] = H.bc_page({'artist': 'Test Band', 'current': {'title': 'Testalbum', 'credits': 'Jane Roe – drums (tracks 3, 4)', 'about': ''},
                                   'trackinfo': [{'track_num': i + 1, 'title': t, 'duration': 180.0} for i, t in enumerate(two)]})
    main0 = H.MAIN
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    results = []

    def page(ctx, off=()):
        H.RULES_OFF = list(off)
        try:
            pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
        finally:
            H.RULES_OFF = []
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        return pg, errs

    ADDED = "[...document.querySelectorAll('#dci-log li')].filter(li => /Added source: Bandcamp/.test(li.textContent)).length"

    def again(pg, do):
        n = pg.evaluate(ADDED)
        do()
        H.wait_for(pg, f"{ADDED} > {n}", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)

    def add(pg):
        H.open_supp(pg)
        pg.fill('[data-f=supp-url]', album)
        again(pg, lambda: pg.click('[data-act=supp-url]'))

    def state(pg):
        return {'ask': pg.evaluate("[...document.querySelectorAll('[data-el=supp-bonus-ask] [data-act=supp-bonus-pick]')].map(b => b.textContent.trim())"),
                'picked': pg.evaluate("[...document.querySelectorAll('[data-el=supp-bonus-picked]')].map(x => x.textContent.replace(/\\s+/g, ' ').trim())"),
                'drums': pg.evaluate("(window.__S.supp && window.__S.supp.items || []).filter(it => it.name === 'Jane Roe').map(it => (it.tracks || []).map(i => i + 1).join(','))")}

    def pick(pg):
        again(pg, lambda: pg.evaluate("[...document.querySelectorAll('[data-act=supp-bonus-pick]')].find(b => b.textContent.trim().startsWith('3 ·')).click()"))
    errs_all = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = page(ctx)
            errs_all.append(errs)
            add(pg)
            first = state(pg)
            pick(pg)
            a = state(pg)
            print('A)', first['ask'], '→', a)
            results.append(len(first['ask']) == 2 and not a['ask'] and len(a['picked']) == 1 and '“Song Two” of this release = 3 of Bandcamp (your answer)' in a['picked'][0]
                           and a['picked'][0].endswith('change') and a['drums'] == ['2,3'])
            pg.close()
            pg, errs = page(ctx)
            errs_all.append(errs)
            add(pg)
            bb = state(pg)
            print('B)', bb)
            results.append(not bb['ask'] and len(bb['picked']) == 1 and bb['drums'] == ['2,3'])
            again(pg, lambda: pg.evaluate("document.querySelector('[data-act=supp-bonus-change]').click()"))
            c = state(pg)
            print('C)', c)
            results.append(len(c['ask']) == 2 and not c['picked'])
            pick(pg)
            pg.click('#dci-overlay [data-act=repeat-open]')
            H.wait_for(pg, "!!document.querySelector('#dci-overlay [data-act=repeat-do]')", 10)
            pg.evaluate("(() => { const r = document.querySelector('#dci-overlay [data-f=repeat-keep][value=fresh]'); r.click(); })()")
            H.settle(pg, 200)
            pg.click('#dci-overlay [data-act=repeat-do]')
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            add(pg)
            d = state(pg)
            print('D)', d)
            results.append(len(d['ask']) == 2 and not d['picked'])
            b.close()
            # E) S940 off
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = page(ctx, off=['S940'])
            errs_all.append(errs)
            add(pg)
            pick(pg)
            pg.close()
            pg, errs = page(ctx, off=['S940'])
            errs_all.append(errs)
            add(pg)
            e = state(pg)
            print('E) aus:', e)
            results.append(len(e['ask']) == 2 and not e['picked'])
            b.close()
    finally:
        H.MAIN = main0
    print('Fehler:', errs_all)
    results.append(not any(errs_all))
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


run_cases(globals())
