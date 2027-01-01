"""Bandcamp: as a source, the "about" text, leaving it out, liner notes, label pages, track pages (Credits Importer 3.31.1: the tests of this topic as cases, collected item 103).

Cases: bandcamp, about, aboutoff, linernotes, labelpage, bctrack, aboutcredits (3.32.6), bcspell (3.39.1), cloudpondbc (3.40.4) – each the former smoke/t_<case>.py, unchanged; youtube (3.41.13), ytlinks (3.42.7); `python3 t_sources_bandcamp.py <case> …` runs only those."""
import harness as H  # noqa: F401 – used by the cases
H.NO_ANIM = True  # [3.77.0] (Z-FLK) reading and mapping: no transitions or animations to wait for
from caserun import run_cases, sync_playwright  # noqa: F401 – the shared browser
import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import urllib.parse  # noqa: E402


def case_bandcamp():
    """Import 3.3.0 (E2): Bandcamp as a source, and the order of the sources.
    A) Physical media: Discogs comes first in the list, so Discogs is loaded; the picker offers both linked sources.
    B) Bandcamp chosen in the picker: the album page is read through GM_xmlhttpRequest (data-tralbum), its credits as a
       text (E1), the credits of each track page for their track only; the band's name links to its Bandcamp page and is
       assigned because MusicBrainz spells it the same; a line without credits is listed. The choice is remembered for
       this release (loaded again after a reload). The edit note names the album.
    C) Digital media: Bandcamp first by default; moving Discogs up in the list for digital media loads Discogs after a
       reload (no choice remembered for this release in a new browser profile).
    D) The Bandcamp menu: without the track pages, their credits are not read; "Test page" says what it found.
    E) A band that is not in the release's artist credit is only suggested (rule 4).
    F) Import 3.3.1: the spelling is compared with the release's artist credit (below its title), not with the name of the MB
       artist: "The Test Band" in MusicBrainz, credited "Test Band" on the release → assigned; credited "TEST BAND" → only a
       suggestion, which says how the release names it. Import 3.5.0: the entry shows the three spellings (Bandcamp, the
       release's artist credit, MusicBrainz), those that differ marked."""
    import json
    import re

    H.attr(9120, 'trumpet', 14, 14)
    H.attr(9121, 'viola', 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    ALBUM = 'https://testband.bandcamp.com/album/testalbum'
    BAND = 'https://testband.bandcamp.com/'
    H.ARTISTS[3040] = (H.uid('dddddddd', 40), 'Test Band')
    H.BC_ARTISTS[BAND] = H.ARTISTS[3040]
    H.BC_ARTISTS['https://strictband.bandcamp.com/'] = (H.uid('dddddddd', 41), 'StrictBand')
    H.RELEASE_AC[:] = [(H.ARTISTS[3040][0], 'Test Band', 'Test Band', '')]


    def album(band, credits, about=''):
        return {'artist': band, 'current': {'title': 'Testalbum', 'credits': credits, 'about': about, 'release_date': '01 Jan 2020 00:00:00 GMT'},
                'trackinfo': [{'track_num': i + 1, 'title': t, 'title_link': f'/track/song-{i + 1}', 'duration': 180.0} for i, t in enumerate(H.TITLES)]}


    H.BC_PAGES[ALBUM] = H.bc_page(album('Test Band', 'Test Band – guitar\nMixed by Jane Roe\nTrumpet: Peter Evans\nThanks Mom.'))
    for i, t in enumerate(H.TITLES):
        H.BC_PAGES[f'https://testband.bandcamp.com/track/song-{i + 1}'] = H.bc_page({'current': {'title': t, 'credits': 'Viola: Anna Viola' if i == 1 else ''}})
    H.BC_PAGES['https://strictband.bandcamp.com/album/x'] = H.bc_page(album('Strict Band', 'Strict Band – trumpet'))
    DIGITAL = {'on': False}
    orig_ws = H.ws_release


    def ws():
        d = orig_ws()
        d['relations'].append({'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM + '?from=embed'}})
        if DIGITAL['on']:
            for m in d['media']:
                m['format'] = 'Digital Media'
        return d


    H.ws_release = ws
    GROUPS = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(),
  [g.className.match(/dci-st-(\\w+)/)[1], [...g.querySelectorAll('tr.dci-row')].map(tr => tr.querySelector('.dci-drole').dataset.raw.trim() + ' · ' + ((tr.querySelector('[data-tcount]') || {}).textContent || '').trim()),
   // 3.15.2: the name of a suggestion without its mark ("spelled differently")
   [...g.querySelectorAll('[data-act=name-use]')].map(b => [...b.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join('').trim())]])))()"""
    done = lambda pg, n: H.wait_for(pg, f"[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= {n}", 90)
    SPELL = """(() => { const g = [...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === 'Test Band');
  const sp = g && g.querySelector('.dci-spell'); return sp ? [sp.textContent.replace(/\\s+/g, ' ').trim(), sp.classList.contains('dci-spell-diff'),
  [...sp.querySelectorAll('.dci-spell-x')].map(x => x.textContent.trim())] : null; })()"""
    source = lambda pg: pg.evaluate("document.querySelector('[data-el=source]').innerText.replace(/\\s+/g, ' ').slice(0, 90)")
    results = []


    def fresh(pw, digital=False):
        DIGITAL['on'] = digital
        b = pw.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        return b, ctx, pg, errs


    def reopen(pg):
        pg.evaluate("Object.keys(sessionStorage).filter(k => k.startsWith('dci-')).forEach(k => sessionStorage.removeItem(k))")
        pg.reload()
        pg.add_script_tag(content=H.GM_XHR_SHIM)
        pg.add_script_tag(content=H.MAIN)
        pg.wait_for_selector('#dci-open', timeout=20000)
        pg.click('#dci-open')
        done(pg, 1)
        H.settle(pg, 500)


    with sync_playwright() as p:
        # A) physical media: Discogs first
        b, ctx, pg, errs = fresh(p)
        H.open_dashboard(pg)
        opts = pg.evaluate("[...document.querySelectorAll('[data-f=discogs-pick] option')].map(o => o.textContent.trim())")
        print('A) Quelle:', source(pg), '| Auswahl:', opts)
        ok_a = 'Discogs 1234' in source(pg) and opts[1:] == ['Discogs 1234', 'Bandcamp testband.bandcamp.com/album/testalbum']
        results.append(ok_a)

        # B) Bandcamp chosen
        H.src_menu(pg)
        pg.select_option('[data-f=discogs-pick]', f'bandcamp|{ALBUM}')
        done(pg, 2)
        H.settle(pg, 800)
        g = pg.evaluate(GROUPS)
        calls = pg.evaluate('window.__gmXhr')
        unrec = pg.evaluate("[...document.querySelectorAll('.dci-unrec li')].map(li => li.textContent)")
        # [3.21.0] thanks: listed apart as left out on purpose
        unrec += ['ignored: ' + x for x in pg.evaluate("[...document.querySelectorAll('.dci-ignored li .dci-ign-text')].map(li => li.textContent)")]
        print('B) Quelle:', source(pg), '| Abrufe:', len(calls), calls[:2])
        for k, v in g.items():
            print('   ', k, v)
        print('   nicht erkannt:', unrec)
        ok_b = 'Testalbum (Bandcamp)' in source(pg) and calls[0] == ALBUM and len(calls) == 5 \
            and g['Test Band'][0] == 'linked' and g['Test Band'][1] == ['guitar · 4 of 4 tracks'] \
            and g['Jane Roe'][1] == ['Mixed By · 4 of 4 tracks'] and g['Peter Evans'][1] == ['Trumpet · 4 of 4 tracks'] \
            and g['Anna Viola'][1] == ['Viola · 1 of 4 tracks'] and unrec == ['ignored: Thanks Mom.']
        H.stage_click(pg, least=3500)
        pg.evaluate("document.querySelectorAll('.dci-subdlg button').forEach(b => { if (/^no$|nein|not now/i.test(b.textContent.trim())) b.click(); })")
        note = pg.evaluate("document.getElementById('edit-note-text').value")
        print('   Notiz:', [l for l in note.splitlines() if l.startswith('Source') or 'from Bandcamp' in l])
        ok_b = ok_b and f'Source: {ALBUM}' in note.splitlines() and any('from Bandcamp (' in l for l in note.splitlines())
        reopen(pg)
        kept = [x for x in pg.locator('#dci-log li').all_inner_texts() if 'chosen for this release' in x]
        print('   nach Neuladen:', source(pg), '|', kept[-1:])
        ok_b = ok_b and 'Testalbum (Bandcamp)' in source(pg) and bool(kept)
        results.append(ok_b)
        b.close()

        # C) digital media: Bandcamp first; Discogs moved up for digital media
        b, ctx, pg, errs2 = fresh(p, digital=True)
        H.open_dashboard(pg)
        first = source(pg)
        H.src_menu(pg, 'srcorder-toggle'); H.settle(pg, 200)
        lists = pg.evaluate("[...document.querySelectorAll('[data-srcorder]')].map(ol => [ol.dataset.srcorder, [...ol.querySelectorAll('li')].map(li => li.dataset.id), ol.closest('.dci-srcorder-col').querySelector('strong').textContent.trim()])")
        pg.click('[data-act=srcorder-move][data-list=digital][data-src=discogs][data-dir="-1"]'); H.settle(pg, 200)
        stored = pg.evaluate("JSON.parse(localStorage.getItem('dci-source-order'))")
        reopen(pg)
        print('C) digital zuerst:', first, '| Listen:', lists, '| gespeichert:', stored, '| danach:', source(pg))
        # ((3.42.7, Z-YTL) YouTube last in both)
        ok_c = 'Testalbum (Bandcamp)' in first and lists[0][1] == ['discogs', 'bandcamp', 'youtube'] and lists[1][1] == ['bandcamp', 'discogs', 'youtube'] \
            and '(this release)' in lists[1][2] and stored['digital'] == ['discogs', 'bandcamp', 'youtube'] and 'Discogs 1234' in source(pg)
        results.append(ok_c)

        # D) the Bandcamp menu: no track pages; the page test
        H.src_menu(pg, 'bc-toggle'); H.settle(pg, 200)
        pg.uncheck('[data-f=bc-tracks]'); H.settle(pg, 100)
        pg.fill('[data-f=bc-test-url]', ALBUM + '?x=1')
        pg.click('[data-act=bc-test]')
        pg.wait_for_selector('[data-bc-result]:not(:empty)', timeout=10000)
        pg.wait_for_function("!/Loading/.test(document.querySelector('[data-bc-result]').textContent)", timeout=10000)
        test = pg.locator('[data-bc-result]').inner_text()
        H.src_menu(pg)
        pg.select_option('[data-f=discogs-pick]', f'bandcamp|{ALBUM}')
        done(pg, 2)
        H.settle(pg, 500)
        g = pg.evaluate(GROUPS)
        print('D) Test:', test, '| ohne Track-Seiten:', 'Anna Viola' in g, '| gespeichert:', pg.evaluate("localStorage.getItem('dci-bc-tracks')"))
        ok_d = test.startswith('Read: “Testalbum”, 4 tracks, 4 lines of credits, 4 track pages (via GM_xmlhttpRequest)') and 'Anna Viola' not in g \
            and 'Test Band' in g and pg.evaluate("localStorage.getItem('dci-bc-tracks')") == 'false'
        results.append(ok_d)

        # E) a band spelled differently in MusicBrainz: only a suggestion
        H.src_menu(pg)
        pg.fill('[data-f=discogs-input]', 'https://strictband.bandcamp.com/album/x')
        pg.click('[data-act=discogs-load]')
        done(pg, 3)
        H.settle(pg, 500)
        g = pg.evaluate(GROUPS)
        log = [x[9:] for x in pg.locator('#dci-log li').all_inner_texts() if 'names it differently in its artist credit' in x]
        print('E) Strict Band:', g.get('Strict Band'), '|', log[-1:])
        ok_e = g.get('Strict Band', [''])[0] == 'missing' and g['Strict Band'][2] == ['StrictBand'] and bool(log)
        results.append(ok_e)

        # F) the spelling as the release names it (artist credit), not as MusicBrainz names the artist
        gid = H.ARTISTS[3040][0]
        H.BC_ARTISTS[BAND] = (gid, 'The Test Band')
        H.src_menu(pg)
        pg.fill('[data-f=discogs-input]', ALBUM)
        pg.click('[data-act=discogs-load]')
        done(pg, 4)
        H.settle(pg, 500)
        g1 = pg.evaluate(GROUPS).get('Test Band')
        spell = pg.evaluate(SPELL)
        H.RELEASE_AC[:] = [(gid, 'The Test Band', 'TEST BAND', '')]
        reopen(pg)
        g2 = pg.evaluate(GROUPS).get('Test Band')
        head = pg.evaluate("[...document.querySelectorAll('section.dci-group')].filter(g => g.querySelector('.dci-gname strong').textContent === 'Test Band').map(g => [(g.querySelector('.dci-sugg-stack') || {}).title, [...g.querySelectorAll('.dci-sugg-stack .dci-similar')].map(x => x.textContent)])[0]")
        log = [x[9:] for x in pg.locator('#dci-log li').all_inner_texts() if 'names it differently in its artist credit' in x]
        print('F) MB „The Test Band“, Release „Test Band“:', g1, '| Release „TEST BAND“:', g2, '|', head, '|', log[-1:])
        spell2 = pg.evaluate(SPELL)
        print('   Schreibweise:', spell, '|', spell2)
        ok_f = spell and spell[1] and 'Bandcamp “Test Band” · release (artist credit) “Test Band” · MusicBrainz “The Test Band”' in spell[0] \
            and spell[2] == ['“The Test Band”'] and spell2 and '“TEST BAND”' in spell2[0] and spell2[2] == ['“TEST BAND”', '“The Test Band”']
        ok_f = ok_f and g1[0] == 'linked' and g2[0] == 'missing' and g2[2] == ['The Test Band'] and 'TEST BAND' in (head or ['', []])[0] and 'spelled differently' in (head or ['', []])[1] and any('(TEST BAND)' in x for x in log)
        results.append(ok_f)
        print('Fehler:', errs, errs2)
        results.append(not errs and not errs2)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_about():
    """Import 3.7.0: the "about" text of a Bandcamp album: "recorded at Loft in Cologne, june 16/17 2018".
    A) The place: an entry "Loft" (Cologne) with "Recorded At"; MusicBrainz places of that name are suggested only in
       that area (a "Loft" in New York is not); the about text's prose is not read as credits and not listed as not
       recognized.
    B) The date: "june 16/17 2018" (and "16/17 June 2018") – two days in a row, in the date pool as a period
       (2018-06-16 – 2018-06-17), which can be split into the single days as with "June 16 & 17, 2018".
    C) "Loft, Cologne" in the credits works the same way.
    D) A private place is no place: "mixed at home in Oslo" gives no entry "home" (and is not listed as not recognized).
    E) What follows "at" without being a place gives no entry either (3.13.1): "recorded at the same time as the video",
       "overdubs at last, in the summer of 2018"."""
    ALBUM = 'https://testband.bandcamp.com/album/swift'
    H.MB_SEARCH['place'] = [
        {'id': H.uid('eeeeeeee', 60), 'name': 'Loft', 'disambiguation': '', 'area': {'name': 'Cologne'}, 'score': 100},
        {'id': H.uid('eeeeeeee', 61), 'name': 'The Loft', 'disambiguation': '', 'area': {'name': 'New York'}, 'score': 100},
        {'id': H.uid('eeeeeeee', 62), 'name': 'Loft', 'disambiguation': 'club', 'area': {'name': 'New York'}, 'score': 100},
        {'id': H.uid('eeeeeeee', 63), 'name': 'Studio Nord', 'disambiguation': '', 'area': {'name': 'Bremen'}, 'score': 100},
    ]
    H.BC_PAGES[ALBUM] = H.bc_page({'artist': 'Test Band', 'current': {
        'title': 'Swift', 'credits': 'Bass Man – bass\nMastered at Studio Nord, Bremen',
        'about': 'An evening of improvised music, three friends, one room.\nrecorded at Loft in Cologne, june 16/17 2018\nmixed at home in Oslo, july 2018\nrecorded at the same time as the video\noverdubs recorded at last, in the summer of 2018'},
        'trackinfo': [{'track_num': i + 1, 'title': t} for i, t in enumerate(H.TITLES)]})
    orig_ws = H.ws_release


    def ws():
        d = orig_ws()
        d['relations'] = [{'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}}]
        for m in d['media']:
            m['format'] = 'Digital Media'
        return d


    H.ws_release = ws
    GROUPS = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname').textContent.replace(/\\s+/g, ' ').trim(),
  [[...g.querySelectorAll('tr.dci-row .dci-drole')].map(x => x.dataset.raw), [...g.querySelectorAll('[data-act=name-use]')].map(b => b.textContent.replace(/\\s+/g, ' ').trim())]])))()"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        pg.click('#dci-open')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
        H.settle(pg, 1000)
        g = pg.evaluate(GROUPS)
        unrec = pg.evaluate("[...document.querySelectorAll('.dci-unrec li')].map(li => li.textContent)")
        stored = pg.evaluate(f"JSON.parse(localStorage.getItem('dci-date-pool:{H.REL}') || '[]').map(d => [d.name, JSON.stringify(d.begin), JSON.stringify(d.end)].join(' '))")
        for k, v in g.items():
            print('   ', k, v)
        print('   nicht erkannt:', unrec, '| Pool:', stored)
        loft = next((v for k, v in g.items() if k.startswith('Place Loft') or 'Loft (Cologne)' in k), None)
        nord = next((v for k, v in g.items() if 'Studio Nord (Bremen)' in k), None)
        ok_a = loft is not None and loft[0] == ['Recorded At'] and loft[1] == ['Loft (Cologne) – place'] and not unrec
        ok_b = any('{"year":2018,"month":6,"day":16} {"year":2018,"month":6,"day":17}' in s for s in stored)
        ok_c = nord is not None and nord[0] == ['Mastered At'] and nord[1] == ['Studio Nord (Bremen) – place']
        ok_d = not any('home' in k.lower() for k in g)
        ok_e = not any(w in k.lower() for k in g for w in ('same time', 'last'))
        print('A)', ok_a, '| B)', ok_b, '| C)', ok_c, '| D)', ok_d, '| E)', ok_e)
        results += [ok_a, ok_b, ok_c, ok_d, ok_e]
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_aboutoff():
    """Import 3.16.1: "Leave out the “about” text" (Bandcamp, per release, at once, without a new import).
    The credits name "Mastered at Studio Nord, Bremen, March 2019"; the "about" text "recorded at Loft in Cologne, june 16/17
    2018".
    A) The checkbox stands next to "Delete stored import …" (a Bandcamp release with an "about" text).
    B) Ticked: the entry "Loft" (from the about text) is hidden, "Studio Nord" (credits) stays; the June dates leave the pool,
       March 2019 stays; the log says so; stored for the release.
    C) Ticked off again: "Loft" is back with what was changed in it ("credited as" typed before), the June dates are back.
    D) Kept for the release: ticked, the page loaded again – the box is ticked, "Loft" hidden, no June date in the pool.
    E) "Delete stored import" sets it back."""
    import json

    ALBUM = 'https://testband.bandcamp.com/album/swift'
    H.BC_PAGES[ALBUM] = H.bc_page({'artist': 'Test Band', 'current': {
        'title': 'Swift', 'credits': 'Bass Man – bass\nMastered at Studio Nord, Bremen, March 2019',
        'about': 'An evening of improvised music.\nrecorded at Loft in Cologne, june 16/17 2018'},
        'trackinfo': [{'track_num': i + 1, 'title': t} for i, t in enumerate(H.TITLES)]})
    orig_ws = H.ws_release


    def ws():
        d = orig_ws()
        d['relations'] = [{'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}}]
        for m in d['media']:
            m['format'] = 'Digital Media'
        return d


    H.ws_release = ws
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    STATE = f"""(() => {{ const vis = (re) => [...document.querySelectorAll('section.dci-group')].filter(g => re.test(g.querySelector('.dci-gname').textContent))
    .map(g => getComputedStyle(g).display !== 'none');
  const pool = JSON.parse(localStorage.getItem('dci-date-pool:{H.REL}') || '[]').map(d => JSON.stringify(d.begin));
  const box = document.querySelector('[data-f=about-off]');
  return {{ box: box ? box.checked : null, loft: vis(/Loft/), nord: vis(/Studio Nord/), june: pool.some(x => /"month":6/.test(x)), march: pool.some(x => /"year":2019,"month":3/.test(x)),
    stored: localStorage.getItem('dci-about-off:{H.REL}') !== null }}; }})()"""
    results = []


    def imported(pg, n):
        H.wait_for(pg, f"{LOGS}.filter(x => /Import complete/.test(x)).length >= {n}", 90)
        H.settle(pg, 1200)


    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        pg.click('#dci-open')
        imported(pg, 1)
        s0 = pg.evaluate(STATE)
        near = pg.evaluate("(() => { const f = document.querySelector('[data-act=forget-open]'); const l = document.querySelector('[data-f=about-off]'); return !!(f && l && f.parentElement === l.closest('label').parentElement); })()")
        print('A)', s0, '| neben „Delete stored import“:', near)
        results.append(s0['box'] is False and s0['loft'] == [True] and s0['june'] and s0['march'] and near)
        # a change in the Loft row
        loft_credit = "[...document.querySelectorAll('section.dci-group')].find(g => /Loft/.test(g.querySelector('.dci-gname').textContent)).querySelector('tr.dci-row [data-f=credit]')"
        pg.evaluate(f"(() => {{ const i = {loft_credit}; i.value = 'The Loft'; i.dispatchEvent(new Event('input', {{ bubbles: true }})); i.dispatchEvent(new Event('change', {{ bubbles: true }})); }})()")
        H.settle(pg, 300)
        # B) ticked
        H.src_menu(pg)
        pg.locator('[data-f=about-off]').check(); H.settle(pg, 600)
        s1 = pg.evaluate(STATE)
        log = [x for x in pg.evaluate(LOGS) if '“about” text' in x]
        print('B)', s1, '|', log)
        results.append(s1['box'] is True and s1['loft'] == [False] and s1['nord'] == [True] and not s1['june'] and s1['march'] and s1['stored']
                       and log and log[-1] == '“about” text left out (rows hidden: 1, dates out of the pool: 2)')
        # C) off again: back, with the change
        H.src_menu(pg)
        pg.locator('[data-f=about-off]').uncheck(); H.settle(pg, 600)
        s2 = pg.evaluate(STATE)
        kept = pg.evaluate(f"{loft_credit}.value")
        log = [x for x in pg.evaluate(LOGS) if '“about” text' in x]
        print('C)', s2, '| „credited as“:', kept, '|', log[-1:])
        results.append(s2['box'] is False and s2['loft'] == [True] and s2['june'] and not s2['stored'] and kept == 'The Loft' and log[-1] == '“about” text taken in again (rows back: 1, dates back: 2)')
        # D) kept for the release
        H.src_menu(pg)
        pg.locator('[data-f=about-off]').check(); H.settle(pg, 600)
        pg.reload(); pg.add_script_tag(content=H.GM_XHR_SHIM); pg.add_script_tag(content=H.MAIN)
        pg.wait_for_selector('#dci-open', timeout=20000)
        pg.click('#dci-open')
        imported(pg, 2)
        s3 = pg.evaluate(STATE)
        print('D) nach Neuladen:', s3)
        results.append(s3['box'] is True and s3['loft'] == [False] and not s3['june'] and s3['march'])
        # E) "Delete stored import" sets it back
        H.src_menu(pg, 'forget-open')
        pg.click('[data-act=forget-do]')
        imported(pg, 1)  # the log of the release starts anew
        s4 = pg.evaluate(STATE)
        print('E) nach „Delete stored import“:', s4)
        results.append(s4['box'] is False and s4['loft'] == [True] and s4['june'] and not s4['stored'])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_linernotes():
    """Credits Importer 3.17.2: liner notes in Bandcamp's "about" text (collected item 19).
    A) In Node (BANDCAMP.linerNotes): prose of at least five sentences (over several paragraphs) and a name below it – after
       an empty line ("— Jane Roe, Berlin, May 2019"), on the line right below ("Jane Roe"), or at the end of the last line
       after a sign ("… our music. ~ Jane Roe") – gives the name; four sentences, a last line that is no name ("Special
       thanks", "Thanks to everyone"), a name after a sign without a finished sentence before it, and the "about" text of
       "Invisible Places" give nothing.
    B) In the dashboard: an entry "Jane Roe" with the row "Liner Notes" (liner notes, release level) that says "From the
       “about” text"; MusicBrainz artists of that name only as suggestions (nothing assigned); the date by the name in the
       date pool as a suggestion named for the liner notes.
    C) "Leave out the about text": the row hidden and the date out of the pool; ticked off again, both back.
    D) With the companion: the row jumps to the name's line in the "about" text (only that sentence; from Companion 1.14.0 its status mark
       there, Z-BCAM).
    E) 3.17.6: the liner notes row shows that date as a suggestion (dashed, yellow) in its date cell; ✓ takes it."""
    import json
    import subprocess

    PROSE = ('This record was a long time coming. We met in a cold basement in the winter of 2017. The songs grew slowly, '
             'one evening at a time.\n\nNone of us knew where it would lead. But every take taught us something new.\n'
             'Listen to it loud, and listen to it twice.')
    REAL = ('The music on this album was recorded in September and October 2026. It is an approach to ambient music with a more '
            'meditative and “earthty” character. The music originally appeared in Home Concert 85, but was re-recorded with attention '
            'to detail, dynamic mixing and sound design.\nThe last track, “Neptune’s Dream”, was previously released as a '
            'digital-only single and was remastered for this release.')
    CASES = {
        'blank line': PROSE + '\n\n— Jane Roe, Berlin, May 2019',
        'line below': PROSE + '\nJane Roe',
        'end of line': PROSE[:-1] + '. ~ Jane Roe',
        'four sentences': 'One two three. Four five six. Seven eight nine. Ten eleven twelve.\n\nJane Roe',
        'special thanks': PROSE + '\n\nSpecial Thanks',
        'thanks to everyone': PROSE + '\n\nThanks to everyone',
        'no sentence before': PROSE + ' And the last one – Neptune Dream',
        'invisible places': REAL,
    }
    NODE = r"""
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const cases = JSON.parse(process.argv[2]);
const out = {};
for (const [k, text] of Object.entries(cases)) {
  const r = m.SOURCES.bandcamp.linerNotes(text);
  out[k] = r ? [r.name, r.line, r.part, r.pi] : null;
}
console.log(JSON.stringify(out));
"""
    results = []
    js = subprocess.run(['node', '-e', NODE, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(CASES)], capture_output=True, text=True)
    if js.returncode:
        print(js.stderr[-1500:])
    got = json.loads(js.stdout) if not js.returncode else {}
    for k, v in got.items():
        print(f'A) {k}:', v)
    results.append(got.get('blank line') == ['Jane Roe', '— Jane Roe, Berlin, May 2019', '— Jane Roe, Berlin, May 2019', 0]
                   and got.get('line below') == ['Jane Roe', 'Jane Roe', 'Jane Roe', 0]
                   and got.get('end of line') == ['Jane Roe', 'Listen to it loud, and listen to it twice. ~ Jane Roe', 'Jane Roe', 1]
                   and all(got.get(k) is None for k in ['four sentences', 'special thanks', 'thanks to everyone', 'no sentence before', 'invisible places']))

    BAND = 'https://testband.bandcamp.com'
    ALBUM = f'{BAND}/album/testalbum'
    H.ARTISTS[3040] = (H.uid('dddddddd', 40), 'Test Band')
    H.BC_ARTISTS[BAND + '/'] = H.ARTISTS[3040]
    H.RELEASE_AC[:] = [(H.ARTISTS[3040][0], 'Test Band', 'Test Band', '')]
    H.MB_SEARCH.setdefault('artist', []).append({'id': H.uid('dddddddd', 77), 'name': 'Jane Roe', 'aliases': []})
    TRACKS = [{'track_num': i + 1, 'title': t, 'title_link': f'/track/song-{i + 1}', 'duration': 180.0} for i, t in enumerate(H.TITLES)]
    H.BC_PAGES[ALBUM] = H.bc_html({'artist': 'Test Band', 'current': {'title': 'Testalbum', 'credits': 'Test Band – guitar', 'about': CASES['blank line']},
                                   'trackinfo': TRACKS}, ALBUM)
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
    ENTRY = """(() => { const g = [...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === 'Jane Roe');
  if (!g) return null; const tr = g.querySelector('tr.dci-row'); const lv = tr && tr.querySelector('[data-act=level][aria-pressed=true]');
  return [g.className.match(/dci-st-(\\w+)/)[1], tr ? tr.querySelector('.dci-drole').dataset.raw.trim() : '', tr ? (tr.querySelector('[data-f=type]') || {}).value : '',
    lv ? lv.dataset.level : '', [...g.querySelectorAll('.dci-sub')].map(x => x.textContent.trim()).filter(t => /about/.test(t)),
    [...g.querySelectorAll('[data-act=name-use]')].length, !!(tr && tr.offsetParent)]; })()"""
    POOL = f"JSON.parse(localStorage.getItem('dci-date-pool:{H.REL}') || '[]').map(d => [d.name, d.begin && [d.begin.year, d.begin.month]])"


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
        bc, bcerr = H.open_bandcamp(ctx, ALBUM)
        pg, errs = H.open_mb_edit(ctx, companion=True, gm_xhr=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, f"{LOGS}.some(x => /Import complete/.test(x))", 60)
        H.settle(pg, 1500)
        b1 = pg.evaluate(ENTRY)
        pool = pg.evaluate(POOL)
        print('B) Eintrag:', b1, '| Pool:', pool)
        results.append(b1 is not None and b1[1] == 'Liner Notes' and b1[3] == 'release' and [x.replace('ⓘ', '').strip() for x in b1[4]] == ['From the “about” text'] and b1[5] >= 1  # ((3.251.0, S651) with ⓘ)
                       and b1[0] != 'linked' and ['Liner notes – Jane Roe', [2019, 5]] in pool)
        # D) the jump: the sentence with the name; ([Z-BCAM] Companion 1.14.0) its mark in the about text
        rid = pg.evaluate("(() => { const g = [...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === 'Jane Roe'); return g.querySelector('tr.dci-row').dataset.row; })()")
        pg.locator(f'tr[data-row="{rid}"] .dci-drole').click()
        poll(bc, "!!document.querySelector('.dci-bc-hl')")
        H.settle(bc, 300)
        d1 = [bc.evaluate("[...document.querySelectorAll('.dci-bc-hl')].map(x => x.textContent).join('')"), bc.evaluate("document.querySelectorAll('.tralbum-about .dci-dg-mark').length")]
        print('D) Sprung:', d1)
        results.append(d1 == ['— Jane Roe, Berlin, May 2019', 1])
        # C) leave out the about text
        H.src_menu(pg)
        pg.locator('[data-f=about-off]').check()
        H.settle(pg, 800)
        c1 = [pg.evaluate(ENTRY), pg.evaluate(POOL)]
        H.src_menu(pg)
        pg.locator('[data-f=about-off]').uncheck()
        H.settle(pg, 800)
        c2 = [pg.evaluate(ENTRY), pg.evaluate(POOL)]
        print('C) ausgelassen:', c1, '| wieder da:', c2)
        results.append((c1[0] is None or not c1[0][6] or c1[0][3] == 'skip') and not any(n == 'Liner notes – Jane Roe' for n, _ in c1[1])
                       and c2[0] is not None and c2[0][3] == 'release' and ['Liner notes – Jane Roe', [2019, 5]] in c2[1])
        # E) the date as a suggestion at the row; ✓ takes it
        SUGG = f"""(() => {{ const tr = document.querySelector('tr[data-row="{rid}"]'); const c = tr && tr.querySelector('.dci-datechip-sugg');
      const d = tr && tr.querySelector('.dci-datechip:not(.dci-datechip-sugg)'); return [c ? c.textContent.replace(/[✓✕]/g, '').trim() : null, d ? d.dataset.date : null]; }})()"""
        e1 = pg.evaluate(SUGG)
        pg.locator(f'tr[data-row="{rid}"] [data-act=date-take]').click()
        H.settle(pg, 500)
        e2 = pg.evaluate(SUGG)
        print('E) Vorschlag an der Zeile:', e1, '| übernommen:', e2)
        results.append(e1[0] is not None and 'Liner notes – Jane Roe' in e1[0] and e1[1] is None and e2[0] is None and e2[1] == '2019-05')
        print('Fehler:', real(errs), real(bcerr))
        results.append(not real(errs) and not real(bcerr))
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_labelpage():
    """Credits Importer 3.22.1: an album on a label's Bandcamp page (collected item 46), and people not found through their
    own link are searched by name.
    A) A Bandcamp album of Yunclas on the page of the label "Grabaciones Autobombo" (its "data-band"): Yunclas gets no
       Bandcamp link (the page is not his), so not "no MB artist with this Bandcamp link" – he is searched by name: the
       release's artist Yunclas first, marked "release artist" ([3.37.1] "in this release: release artist", E5a) – (3.351.0, F-GROUPSELF, S889)
       the release's own artist without a search, so the other Yunclas no more; nothing assigned. The entry says
       whose page it is (with a link) and names MusicBrainz's label with that page, "a label of this release ✓"; the source
       line says "on the Bandcamp page of Grabaciones Autobombo", the log too. A click on the suggestion assigns it.
    B) In Node: the account's name from "data-band" (else "og:site_name"); the artist's own page ("The Test Band" for Test
       Band; "Jane Roe & Friends" on Jane Roe's page is hers) keeps the link of the band, a label's page does not.
    C) Discogs: a person whose Discogs link MusicBrainz does not have ("no MB artist with this Discogs link") gets the
       same-named entries as suggestions, the release's artist first."""
    import json
    import os
    import subprocess

    HERE = os.path.dirname(os.path.abspath(__file__))
    SCRIPT = os.path.join(HERE, '..', 'mb-vibecode-credits-importer.user.js')
    YUN = H.uid('dddddddd', 60)
    YUN2 = H.uid('dddddddd', 61)
    LABEL = H.uid('eeeeeeee', 60)
    PAGE = 'https://grabacionesautobombo.bandcamp.com/'
    ALBUM = PAGE + 'album/xixon'
    H.RELEASE_AC[:] = [(YUN, 'Yunclas', 'Yunclas', '')]
    H.MB_SEARCH['artist'] = [{'id': YUN, 'name': 'Yunclas', 'disambiguation': '', 'score': 100},
                             {'id': YUN2, 'name': 'Yunclas', 'disambiguation': 'Spanish rapper', 'score': 100}]
    H.BC_PAGES[ALBUM] = H.bc_page({'artist': 'Yunclas', 'current': {'title': 'Xixón', 'credits': 'Recorded by Yunclas in Xixon, Asturies, Spain', 'about': '',
                                    'release_date': '01 Jan 2020 00:00:00 GMT'},
                                   'trackinfo': [{'track_num': i + 1, 'title': t, 'title_link': f'/track/song-{i + 1}', 'duration': 180.0} for i, t in enumerate(H.TITLES)]},
                                  band='Grabaciones Autobombo')
    for i, t in enumerate(H.TITLES):
        H.BC_PAGES[f'{PAGE}track/song-{i + 1}'] = H.bc_page({'current': {'title': t, 'credits': ''}}, band='Grabaciones Autobombo')
    orig_ws, orig_url = H.ws_release, H.ws_url


    def ws(full=False):
        d = orig_ws(full)
        d['relations'] = [{'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}}]
        d['label-info'] = [{'catalog-number': 'GA01', 'label': {'id': LABEL, 'name': 'Grabaciones Autobombo'}}]
        for m in d['media']:
            m['format'] = 'Digital Media'
        return d


    def ws_url(query):
        if PAGE in [x for x in __import__('urllib.parse').parse.parse_qs(query).get('resource', [])]:
            return {'urls': [{'resource': PAGE, 'relations': [{'target-type': 'label', 'label': {'id': LABEL, 'name': 'Grabaciones Autobombo', 'disambiguation': ''}}]}]}
        return orig_url(query)


    H.ws_release = ws
    H.ws_url = ws_url
    GROUPS = """(() => [...document.querySelectorAll('section.dci-group')].map(g => ({ key: g.dataset.group, cls: g.className,
  name: g.querySelector('.dci-gname strong').textContent.trim(), head: g.querySelector('.dci-gname').textContent.replace(/\\s+/g, ' ').trim(),
  match: (g.querySelector('.dci-gmatch .dci-badge') || { textContent: '' }).textContent.trim(),
  sugg: [...g.querySelectorAll('[data-act=name-use]')].map(b => b.textContent.replace(/\\s+/g, ' ').trim()),
  page: (g.querySelector('.dci-pageof') || { textContent: '' }).textContent.replace(/\\s+/g, ' ').trim(),
  pageLink: (g.querySelector('.dci-pageof a') || { href: '' }).href, badges: [...g.querySelectorAll('.dci-gname .dci-sbs [data-src]')].map(x => x.dataset.src), mbLink: (g.querySelector('.dci-gname .dci-mblink, .dci-gmatch .dci-mblink') || { href: '' }).href })))()"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
        pg.evaluate("localStorage.setItem('dci-rules-off', JSON.stringify(['D023', 'S046', 'D026', 'S114', 'S155', 'S160', 'S242', 'S763']))")  # ([3.144.0] S242 off: the suggestions)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
        H.settle(pg, 1000)
        g = {x['name']: x for x in pg.evaluate(GROUPS)}
        yun = g.get('Yunclas') or {'sugg': [], 'page': '', 'match': '', 'cls': '', 'head': '', 'pageLink': '', 'key': ''}
        src = pg.evaluate("document.querySelector('[data-el=source]').innerText.replace(/\\s+/g, ' ').slice(0, 120)")
        logs = [x[9:] for x in pg.locator('#dci-log li').all_inner_texts() if 'Bandcamp page' in x or 'with this Bandcamp link' in x]
        print('A) Yunclas:', yun['head'], '|', yun['match'], '| Vorschläge:', yun['sugg'])
        print('   Hinweis:', yun['page'], yun['pageLink'])
        print('   Quelle:', src, '\n   Protokoll:', logs)
        ok_a = 'Bandcamp' not in yun['head'] and 'Not assigned to a MusicBrainz entry yet' in yun['match'] and 'dci-st-missing' in yun['cls'] \
            and yun['sugg'] == ['Yunclas in this release: release artist'] \
            and 'The Bandcamp page of this album belongs to Grabaciones Autobombo – not Yunclas\'s own page' in yun['page'] and yun['pageLink'] == PAGE \
            and 'in MusicBrainz: label Grabaciones Autobombo – a label of this release ✓' in yun['page'] \
            and 'on the Bandcamp page of Grabaciones Autobombo' in src \
            and any('Yunclas: the album is on the Bandcamp page of Grabaciones Autobombo' in x for x in logs) \
            and any('label Grabaciones Autobombo in MusicBrainz – a label of this release' in x for x in logs) and not any('with this Bandcamp link' in x for x in logs)
        pg.click(f"section[data-group=\"{yun['key']}\"] [data-act=name-use]")
        H.settle(pg, 400)
        after = {x['name']: x for x in pg.evaluate(GROUPS)}.get('Yunclas', {})
        print('   nach Klick:', after.get('cls'), after.get('mbLink'))
        ok_a = ok_a and 'dci-st-manual' in after.get('cls', '') and after.get('mbLink', '').endswith(YUN)
        results.append(ok_a)
        print('Fehler:', errs)
        results.append(not errs)
        pg.close()

        # B) in Node
        NODE = r"""
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const bc = m.SOURCES.bandcamp;
const page = (band, meta) => `<html><head>${meta ? `<meta property="og:site_name" content="${meta}">` : ''}</head><body><script data-tralbum="{}"${band ? ` data-band="${band.replace(/"/g, '&quot;')}"` : ''}></script></body></html>`;
const names = [bc.bandPageName(page(JSON.stringify({ id: 1, name: 'Grabaciones Autobombo' }))), bc.bandPageName(page('', 'Jane Roe')), bc.bandPageName(page('', ''))];
const ctx = { isRole: (x) => /^guitar/i.test(x), isCompanyRole: () => false, resolveTracks: () => null, sig: () => 'x' };
const data = (artist) => ({ artist, current: { credits: `Guitar – ${artist}` }, trackinfo: [{ track_num: 1, title: 'A' }] });
const id = (artist, pageName) => { const r = bc.toRelease(data(artist), 'https://x.bandcamp.com/album/a', [], ctx, { pageName });
  const c = r.credits[0]; return [c.who.id || '', !!c.who.pageOf, r.band.own]; };
console.log(JSON.stringify({ names, own: id('Test Band', 'The Test Band'), friends: id('Jane Roe & Friends', 'Jane Roe'), label: id('Yunclas', 'Grabaciones Autobombo'), none: id('Test Band', '') }));
"""
        out = json.loads(subprocess.run(['node', '-e', NODE, SCRIPT], capture_output=True, text=True, check=True).stdout)
        # (3.43.0, S077) "Guitar – Jane Roe & Friends" is one credit of the release's artist (its page): until 3.42.8 the name was
        # cut at "&" and the first credit was "Jane Roe" without the link
        print('B)', out)
        ok_b = out['names'] == ['Grabaciones Autobombo', 'Jane Roe', ''] and out['own'] == ['https://x.bandcamp.com/', False, True] \
            and out['friends'] == ['https://x.bandcamp.com/', False, True] and out['label'] == ['', True, False] and out['none'] == ['https://x.bandcamp.com/', False, True]
        results.append(ok_b)

        # C) Discogs: a person MusicBrainz does not have with this Discogs link
        H.ws_release, H.ws_url = orig_ws, orig_url
        orig_dg = H.discogs_release

        def dg():
            d = orig_dg()
            d['extraartists'].append({'name': 'Yunclas', 'anv': '', 'role': 'Mastered By', 'tracks': '', 'id': 3060, 'join': ''})
            return d

        H.discogs_release = dg
        ctx2 = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx2, companion=False)
        pg.evaluate("localStorage.setItem('dci-rules-off', JSON.stringify(['D023', 'S046', 'D026', 'S114', 'S155', 'S160', 'S242', 'S763']))")  # ([3.144.0] S242 off: the suggestions)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
        H.settle(pg, 1000)
        g = {x['name']: x for x in pg.evaluate(GROUPS)}
        yd = g.get('Yunclas') or {'sugg': [], 'match': '', 'head': ''}
        others = {k: v['sugg'] for k, v in g.items() if k != 'Yunclas' and v['sugg']}
        print('C) Yunclas (Discogs):', yd['head'], '|', yd['match'], '| Vorschläge:', yd['sugg'], '| andere mit Vorschlägen:', others)
        # ([Z-SRCTAG] 3.127.0) the source a badge in the head, its page a text link "Discogs artist ↗" beside the match
        ok_c = yd.get('badges') == ['dg'] and 'No artist in MusicBrainz has this Discogs link' in yd['match'] and yd['sugg'] == ['Yunclas in this release: release artist'] \
            and not others
        results.append(ok_c)
        print('A)', ok_a, '| B)', ok_b, '| C)', ok_c)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_bctrack():
    """Credits Importer 3.28.1 / Companion 1.8.4: a Bandcamp track page as the release (collected items 55, 73, 74).
    A) A digital release linked to a track page of its own (a single, no album): Bandcamp is loaded from it – the source
       names the track page, its credits are read once (the page is asked for once, although "Read the credits of the
       Bandcamp track pages too" is on). A Bandcamp tab on that page (companion 1.8.4): "connected", a mark before each credit.
    B) In Node: a track page is a Bandcamp release ("?from=embed" left out, host and kind in lower case), next to the album
       pages a release links to; other pages of Bandcamp are none.
    C) "Other source" with a track page of an album ("…/track/song-2?from=embed"): loaded, only its own credit; the Bandcamp
       tab is "on another page" – "Load the release there" loads it (a track page of an album is that album's and its
       own release) – "connected", its mark.
    D) "Test page" with the track page: one track, two lines of credits, no other track pages.
    E) The texts: "Read the credits of the Bandcamp track pages too" (item 73); in a narrow dashboard the long texts of
       the settings wrap inside the settings ("Release editor: the button …", item 74) instead of running out of them."""
    import json
    import subprocess

    H.attr(9120, 'trumpet', 14, 14)
    H.attr(9121, 'viola', 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    BAND = 'https://testband.bandcamp.com'
    SINGLE = f'{BAND}/track/single-song'
    SONG2 = f'{BAND}/track/song-2'
    H.ARTISTS[3040] = (H.uid('dddddddd', 40), 'Test Band')
    H.BC_ARTISTS[BAND + '/'] = H.ARTISTS[3040]
    H.RELEASE_AC[:] = [(H.ARTISTS[3040][0], 'Test Band', 'Test Band', '')]
    ONE = [{'track_num': None, 'title': 'Single Song', 'title_link': '/track/single-song', 'duration': 200.0}]
    H.BC_PAGES[SINGLE] = H.bc_html({'artist': 'Test Band', 'current': {'title': 'Single Song', 'credits': 'Mixed by Jane Roe\nTrumpet: Peter Evans',
                                    'release_date': '01 Jan 2020 00:00:00 GMT'}, 'trackinfo': ONE}, SINGLE)
    H.BC_PAGES[SONG2] = H.bc_html({'artist': 'Test Band', 'album_url': '/album/testalbum', 'current': {'title': 'Song Two', 'credits': 'Viola: Anna Viola'},
                                   'trackinfo': [{'track_num': 2, 'title': 'Song Two', 'title_link': '/track/song-2', 'duration': 180.0}]}, SONG2)


    class Counted(dict):
        """The pages of Bandcamp, counting how often each is asked for."""
        asked = {}

        def get(self, k, d=None):
            Counted.asked[k] = Counted.asked.get(k, 0) + 1
            return super().get(k, d)


    H.BC_PAGES = Counted(H.BC_PAGES)
    orig_ws = H.ws_release


    def ws():
        d = orig_ws()
        d['relations'].append({'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': SINGLE + '?from=embed'}})
        for m in d['media']:
            m['format'] = 'Digital Media'
        return d


    H.ws_release = ws
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    SYNC = "document.querySelector('[data-el=sync] .dci-syncstatus').textContent.replace(/\\s+/g, ' ').trim()"
    ROWS = """(() => [...document.querySelectorAll('section.dci-group')].map(g => g.querySelector('.dci-gname strong').textContent.trim() + ': '
  + [...g.querySelectorAll('tr.dci-row')].map(tr => tr.querySelector('.dci-drole').dataset.raw.trim()).join(', ')))()"""
    SOURCE = "(() => { const a = document.querySelector('[data-el=source] a[href*=bandcamp]'); return a ? [a.textContent.trim(), a.href] : null; })()"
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


    done = lambda pg, n: H.wait_for(pg, f"{LOGS}.filter(x => /Import complete/.test(x)).length >= {n}", 60)
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        bc, bcerr = H.open_bandcamp(ctx, SINGLE)
        pg, errs = H.open_mb_edit(ctx, companion=True, gm_xhr=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        before = Counted.asked.get(SINGLE, 0)  # the Bandcamp tab itself
        H.open_dashboard(pg)
        done(pg, 1)
        H.settle(pg, 800)
        # A)
        a1 = [pg.evaluate(SOURCE), pg.evaluate(ROWS), Counted.asked.get(SINGLE, 0) - before]
        H.wait_for(pg, f"{SYNC}.includes('connected')", 20)
        poll(bc, "document.querySelectorAll('.tralbum-credits .dci-dg-mark').length >= 2")
        a2 = [pg.evaluate(SYNC), bc.evaluate("document.querySelectorAll('.tralbum-credits .dci-dg-mark').length")]
        print('A) Quelle, Einträge, Anfragen an die Track-Seite:', a1, '| Bandcamp-Tab:', a2)
        results.append(a1[0] == ['Single Song (Bandcamp)', SINGLE] and a1[1] == ['Jane Roe: Mixed By', 'Peter Evans: Trumpet']
                       and a1[2] == 1 and a2[0].startswith('Script Companion: connected') and a2[1] == 2)
        # B) in Node
        node = """const m = require(process.argv[1]); const bc = m.SOURCES.bandcamp;
      const ids = ['https://TestBand.bandcamp.com/TRACK/Single-Song?from=embed', 'https://testband.bandcamp.com/album/testalbum#x', 'https://testband.bandcamp.com/music', 'https://testband.bandcamp.com/'].map(bc.parseReleaseId);
      const links = bc.releaseLinks(['https://testband.bandcamp.com/album/a', 'https://testband.bandcamp.com/track/b?x=1', 'https://testband.bandcamp.com/track/b'].map((u) => ({ 'target-type': 'url', url: { resource: u } }))).map((l) => l.id);
      console.log(JSON.stringify([ids, links, bc.isTrackPage('https://x.bandcamp.com/track/y'), bc.isTrackPage('https://x.bandcamp.com/album/y')]));"""
        b1 = json.loads(subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js')], capture_output=True, text=True, check=True).stdout)
        print('B) Node:', b1)
        results.append(b1 == [['https://testband.bandcamp.com/track/Single-Song', 'https://testband.bandcamp.com/album/testalbum', '', ''],
                              ['https://testband.bandcamp.com/album/a', 'https://testband.bandcamp.com/track/b'], True, False])
        # C) another source: a track page of an album
        H.src_menu(pg)
        pg.fill('[data-f=discogs-input]', SONG2 + '?from=embed')
        pg.click('[data-act=discogs-load]')
        done(pg, 2)
        H.settle(pg, 800)
        c1 = [pg.evaluate(SOURCE), pg.evaluate(ROWS)]
        H.wait_for(pg, f"{SYNC}.includes('on another page')", 20)
        c2 = pg.evaluate(SYNC)
        pg.locator('[data-el=sync] [data-act=sync-load]').click()
        poll(bc, f"location.href === '{SONG2}'")
        H.wait_for(pg, f"{SYNC}.includes('connected')", 20)
        poll(bc, "document.querySelectorAll('.tralbum-credits .dci-dg-mark').length >= 1")
        c3 = [pg.evaluate(SYNC), bc.evaluate("document.querySelectorAll('.tralbum-credits .dci-dg-mark').length")]
        print('C) Quelle, Einträge:', c1, '| Tab:', c2, '→', c3)
        results.append(c1 == [['Song Two (Bandcamp)', SONG2], ['Anna Viola: Viola']] and 'on another page' in c2
                       and c3[0].startswith('Script Companion: connected') and c3[1] == 1)
        # D) "Test page"
        H.src_menu(pg, 'bc-toggle')
        H.settle(pg, 200)
        pg.fill('[data-f=bc-test-url]', SINGLE + '?from=embed')
        pg.click('[data-act=bc-test]')
        H.wait_for(pg, "!!document.querySelector('[data-bc-result]') && !/…|\\.\\.\\./.test(document.querySelector('[data-bc-result]').textContent)", 20)
        d1 = pg.evaluate("document.querySelector('[data-bc-result]').textContent.trim()")
        print('D) Test:', d1)
        results.append(d1.startswith('Read: “Single Song”, 1 tracks, 2 lines of credits, 0 track pages'))
        # E) the texts, wrapped in a narrow dashboard
        pg.click('.dci-head [data-act=settings-open]')
        H.settle(pg, 200)
        pg.click('[data-el=settings] .dci-set-tab[data-topic=sources]')
        H.settle(pg, 200)
        pg.evaluate("(() => { const p = document.querySelector('#dci-overlay .dci-panel'); p.style.width = '520px'; })()")
        H.settle(pg, 400)
        e1 = pg.evaluate("""(() => { const pane = document.querySelector('[data-el=settings] .dci-set-pane').getBoundingClientRect();
      const lab = (sel) => document.querySelector(`[data-el=settings] .dci-set-pane label:has(${sel})`);
      // ([Z-SETTABS2] 3.137.0) the row of the switch: its name and the explanation below
      const t = lab('[data-f=bc-tracks]'); const l = document.querySelector('[data-el=settings] .dci-set-pane [data-set=after-edit]').closest('.dci-set-row'); const r = l.getBoundingClientRect();
      const line = parseFloat(getComputedStyle(l).lineHeight) || 18;
      return [t.textContent.trim(), Math.round(r.right) <= Math.round(pane.right), r.height > line * 1.5, l.querySelector('input').getBoundingClientRect().top < r.top + line]; })()""")
        print('E) Text, innerhalb, umgebrochen, Kästchen oben:', e1)
        results.append(e1 == ['Read the credits of the Bandcamp track pages too', True, True, True])
        # (the Bandcamp tab: the harness's storage cannot be written while a page is left – not the companion's doing)
        bcerr = [e for e in bcerr if 'page dismissal' not in e]
        print('Fehler:', errs, bcerr)
        results.append(not errs and not bcerr)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_aboutcredits():
    """Credits Importer 3.32.6: the credits of Bandcamp's "about" text (collected item 115, rule S049; Vivarium Recordings,
    j4vaman – "Ephemeral": the credits field empty, all in the "about" text).
    A) In Node: the "about" text gives j4vaman with "Music By" (written "Muisc", S050) and "Cover art", both from the "about"
       text, and "Liner Notes" for "j4vavaman" – the signature "-j4vavaman" (one word, small letters, a digit; two letters off
       the album's artist) above the credit line. Not recognized from it (3.308.0, S807: the credits field is empty, the "about"
       text is the credits): the catalog number "VR_266" and "j4vaman - Ephemeral" only – its prose, the signature and
       "Runtime: 28:31" stay quiet; with S807 off nothing (as until 3.307.0). With S049 off: only the liner notes.
       linerNotes without the credit lines and the artist's name gives nothing (as before).
    B) The dashboard: j4vaman (the album is on the label's page) with "Cover art" from the "about" text; the works matrix has
       his column (composer, S050); j4vavaman with "Liner Notes", the release's artist j4vaman as the first suggestion
       (release artist, similar name) – nothing assigned; "Bandcamp has no credits" does not come.
    C) ⚙ Settings → Texts: "Bandcamp: read the credits in the “about” text" is on; off → stored (S049)."""
    import json
    import subprocess

    ABOUT = ('VR_266\n\nj4vaman - Ephemeral\n\nRuntime: 28:31\n\n"Ephemeral is my fifth solo album.\n\nThis album is a follow up to my previous '
             'one, "Never Ending Void" and is mostly based on the concept of afterlife and memories.\n\nIt\'s also my first proper ambient/dark '
             'ambient record, without much experimentation that would shift it into different genres. But as usual with my work, there are '
             'various samples from old public service advertisements, archival films and radio programs here and there."\n\n-j4vavaman\n\n'
             'Muisc and cover art by j4vaman')
    NODE = r"""
const off = process.argv[3];
global.localStorage = { getItem: (k) => (k === 'dci-rules-off' && off ? off : null), setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const bc = m.SOURCES.bandcamp;
const about = process.argv[2];
const isRole = (phrase) => { const p = m.parseRoleNotation(phrase)[0]; if (!p || !p.base || /\d/.test(p.base)) return false;
  const r = m.mapRole(p.base, p.mods); return !!(r.rule && r.rule !== 'R096' && !r.fallback); };
const ctx = { isRole, isCompanyRole: () => false, resolveTracks: () => null, sig: () => 'x', artistNames: ['j4vaman'] };
const r = bc.toRelease({ artist: 'j4vaman', current: { credits: '', about }, trackinfo: [{ track_num: 1, title: 'A Familiar Stranger' }] },
  'https://vivariumrecordings.bandcamp.com/album/ephemeral', [], ctx, { pageName: 'Vivarium Recordings' });
const plain = bc.linerNotes(about);
console.log(JSON.stringify({ credits: r.credits.map((c) => [c.who.name, c.role, !!c.fromAbout, (c.typos || []).map((t) => t.written).join()]),
  unrec: r.unrecognized, plain: plain && plain.name }));
"""
    results = []
    run = lambda off: json.loads(subprocess.run(['node', '-e', NODE, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), ABOUT, off], capture_output=True, text=True, check=True).stdout)
    a = run('')
    a_off = run('["S049"]')
    a_807 = run('["S807"]')
    print('A)', a, '\n   S049 aus:', a_off, '\n   S807 aus:', a_807['unrec'])
    ok_a = sorted(a['credits']) == sorted([['j4vaman', 'Music By', True, 'Muisc'], ['j4vaman', 'Cover art', True, ''], ['j4vavaman', 'Liner Notes', True, '']]) \
        and a['unrec'] == ['VR_266', 'j4vaman - Ephemeral'] and not a_807['unrec'] and a['plain'] is None and a_off['credits'] == [['j4vavaman', 'Liner Notes', True, '']]
    results.append(ok_a)

    PAGE = 'https://vivariumrecordings.bandcamp.com/'
    ALBUM = PAGE + 'album/ephemeral'
    J4 = H.uid('dddddddd', 115)
    H.RELEASE_AC[:] = [(J4, 'j4vaman', 'j4vaman', '')]
    H.MB_SEARCH['artist'] = [{'id': J4, 'name': 'j4vaman', 'disambiguation': '', 'score': 100}]
    H.BC_PAGES[ALBUM] = H.bc_page({'artist': 'j4vaman', 'current': {'title': 'Ephemeral', 'credits': '', 'about': ABOUT, 'release_date': '23 Oct 2026 00:00:00 GMT'},
                                   'trackinfo': [{'track_num': i + 1, 'title': t, 'title_link': f'/track/song-{i + 1}', 'duration': 180.0} for i, t in enumerate(H.TITLES)]},
                                  band='Vivarium Recordings')
    for i, t in enumerate(H.TITLES):
        H.BC_PAGES[f'{PAGE}track/song-{i + 1}'] = H.bc_page({'current': {'title': t, 'credits': ''}}, band='Vivarium Recordings')
    orig_ws = H.ws_release

    def ws(full=False):
        d = orig_ws(full)
        d['relations'] = [{'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}}]
        for m in d['media']:
            m['format'] = 'Digital Media'
        return d

    H.ws_release = ws
    GROUPS = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(), {
  sugg: [...g.querySelectorAll('[data-act=name-use]')].map(b => b.textContent.replace(/\\s+/g, ' ').trim()), cls: g.className,
  rows: [...g.querySelectorAll('tr.dci-row')].map(tr => ((d) => d.parentElement.textContent.replace(d.textContent, d.dataset.raw))(tr.querySelector('.dci-drole')).replace(/\\s+/g, ' ').trim()) }])))()"""
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
        H.settle(pg, 1500)
        g = pg.evaluate(GROUPS)
        for k, v in g.items():
            print('   ', k, v)
        j4 = g.get('j4vaman') or {'rows': [], 'sugg': []}
        jv = g.get('j4vavaman') or {'rows': [], 'sugg': []}
        col = pg.evaluate("""(() => { const th = [...document.querySelectorAll('th.dci-mx-col')].find(t => /j4vaman/.test(t.querySelector('.dci-mx-colname').textContent));
          return th ? [th.querySelector('.dci-mx-roles').textContent.replace(/\\s+/g, ' ').trim(), (th.querySelector('[data-rule=S050]') || { title: '' }).title] : null; })()""")
        msgs = pg.evaluate("[...document.querySelectorAll('.dci-msg')].map(e => e.textContent.replace(/\\s+/g, ' ').trim())")
        print('B) j4vaman:', j4['rows'], '| Spalte:', col, '| j4vavaman:', jv['rows'], jv['sugg'], '| Meldungen:', msgs)
        ok_b = any('Cover art' in r and 'From the “about” text' in r for r in j4['rows']) and col and col[0].lstrip('⚠').startswith('composer') \
            and col[1] == 'Read as “Music” (written “Muisc”)' and any('Liner Notes' in r for r in jv['rows']) \
            and jv['sugg'][:1] and jv['sugg'][0].startswith('j4vaman') and 'release artist' in jv['sugg'][0] and 'similar' in jv['sugg'][0] \
            and 'dci-st-missing' in jv['cls'] and not any('has no credits' in x for x in msgs)
        H.open_settings(pg, 'texts')
        sw = pg.locator('[data-el=settings] [data-set=rule-on][data-rule=S049]')
        on0 = sw.is_checked()
        sw.uncheck()
        H.settle(pg, 300)
        off = pg.evaluate("JSON.parse(localStorage.getItem('dci-rules-off') || '[]')")
        print('C) an:', on0, '| aus gespeichert:', off)
        ok_c = on0 and 'S049' in off
        print('A)', ok_a, '| B)', ok_b, '| C)', ok_c)
        results += [ok_b, ok_c]
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_bcspell():
    """Credits Importer 3.39.1 (collected item 185): Robert Rich, "Cloud Pond Sky River" from Bandcamp – "Ambisonic recordings by RR
    2022-2025" and "Recorded Mixed and Mastered by RR …" give Robert Rich credited "RR" (his initials).
    A) The head of his entry names the source: the chip "artist credit in MusicBrainz: “RR” (the Bandcamp spelling *)", its tooltip
       "The source (Bandcamp) credits …", the name's tooltip "Bandcamp: Robert Rich" and "* – credited so in the source (Bandcamp)";
       the log "Artist credits from the spellings of the source (Bandcamp, *)"; the word "Discogs" nowhere in the head.
    B) The tag "Bandcamp" (the link to his Bandcamp page) in Bandcamp's blue (#629aa9, white letters) – Discogs' tag stays dark;
       its tooltip "Open on Bandcamp: Robert Rich". 3.39.6 (Q-i): a darker blue #3a7a89 (legible), #629aa9 its rim. [Z-SRCTAG] 3.127.0:
       the badge of Bandcamp after the name (a link to the album), his page a text link "Bandcamp artist ↗" beside the MusicBrainz link.
    C) 3.39.2 (collected items 186, 187): "With Apple Logic, Sequential PX, flutes, lap steel, bells and objects" from Bandcamp –
       its album's artist is the release's (one name, not two): his instruments, lap steel guitar (T001), "objects" asked as
       percussion “objects” · other instruments “objects” (T058); no entry for the line, nothing not recognized."""
    PAGE = 'https://robertrich.bandcamp.com/'
    ALBUM = PAGE + 'album/cloud-pond-sky-river'
    RR = H.uid('dddddddd', 3420)
    H.RELEASE_AC[:] = [(RR, 'Robert Rich', 'Robert Rich', '')]
    H.MB_SEARCH['artist'] = [{'id': RR, 'name': 'Robert Rich', 'disambiguation': '', 'score': 100}]
    H.lt(9994, H.uid('1a1a1a1a', 9994), 'field recordist', 'artist', 'recording', ())
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    for i, n in ((9301, 'flute'), (9302, 'lap steel guitar'), (9303, 'bells'), (9304, 'percussion'), (9305, 'other instruments')):
        H.attr(i, n, 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    CREDITS = 'Ambisonic recordings by RR 2022-2025\nRecorded Mixed and Mastered by RR at Soundscape, Carmel CA'

    def album(credits):
        H.BC_PAGES[ALBUM] = H.bc_page({'artist': 'Robert Rich', 'current': {'title': 'Cloud Pond Sky River', 'credits': credits, 'about': '',
                                                                            'release_date': '23 Oct 2026 00:00:00 GMT'},
                                       'trackinfo': [{'track_num': i + 1, 'title': t, 'duration': 180.0} for i, t in enumerate(H.TITLES)]},
                                      band='Robert Rich')

    album(CREDITS)
    orig_ws = H.ws_release

    def ws(full=False):
        d = orig_ws(full)
        d['relations'] = [{'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}}]
        for m in d['media']:
            m['format'] = 'Digital Media'
        return d

    H.ws_release = ws
    HEAD = """(() => [...document.querySelectorAll('section.dci-group')].map(g => { const n = g.querySelector('.dci-gname');
      const tag = g.querySelector('.dci-idlink'); const chip = n.querySelector('.dci-gcredit-anv');
      const badges = [...n.querySelectorAll('.dci-sbs [data-src]')].map(x => [x.dataset.src, x.getAttribute('href') || '']);
      const name = n.querySelector('strong');
      // ([3.89.0] Z-NCY: the name a button that clicks through its spellings – its title holds the name's)
      return { name: name.textContent.trim(), nameTitle: name.title || (name.closest('button.dci-ncy-name') || {}).title || '', chip: chip ? chip.textContent.trim() : '', chipTitle: chip ? chip.title : '',
        tag: tag ? [tag.textContent.trim(), tag.getAttribute('href'), tag.title] : null, badges,
        text: n.textContent + ' ' + [...n.querySelectorAll('[title]')].map(x => x.title).join(' ') }; }))()"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
        H.settle(pg, 1500)
        heads = pg.evaluate(HEAD)
        for h in heads:
            print('   ', {k: v for k, v in h.items() if k != 'text'})
        rr = next((h for h in heads if h['name'].startswith('RR')), None) or {}
        logs = [x[9:] for x in pg.locator('#dci-log li').all_inner_texts() if 'spellings' in x]
        print('A) Log:', logs)
        results.append(rr.get('chip') == 'artist credit in MusicBrainz: “RR” (the Bandcamp spelling *)'
                       and rr.get('chipTitle', '').startswith('The source (Bandcamp) credits “Robert Rich” on this release as “RR”.')
                       and rr.get('nameTitle', '').startswith('Bandcamp: Robert Rich') and '* – credited so in the source (Bandcamp)' in rr.get('nameTitle', '')
                       and logs == ['Artist credits from the spellings of the source (Bandcamp, *): RR (Robert Rich)']
                       and 'Discogs' not in rr.get('text', 'Discogs'))
        t = rr.get('tag') or ['', '', '']
        print('B) Link:', t, '| Marken:', rr.get('badges'))
        # ([Z-SRCTAG] 3.127.0) the badge of Bandcamp (its logo, a link to the album) after the name; the entry's page a text link
        results.append(t[0] == 'Bandcamp artist ↗' and t[2] == 'Open on Bandcamp: Robert Rich' and rr.get('badges') == [['bc', ALBUM]])
        # C) the line "With …" (a page of its own: the head of A has a spelling of all roles)
        album('With Apple Logic, Sequential PX, flutes, lap steel, bells and objects')
        pg, errs2 = H.open_mb_edit(H.new_context(b), companion=False, gm_xhr=True)
        errs += errs2
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
        H.settle(pg, 1500)
        heads = pg.evaluate(HEAD)
        pg.evaluate("[...document.querySelectorAll('tr.dci-row [data-act=row-open], tr.dci-row .dci-row-open')].forEach(b => b.click())")
        H.settle(pg, 500)
        rows = pg.evaluate("""(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => /^Robert Rich/.test(x.querySelector('.dci-gname strong').textContent));
          return g ? [...g.querySelectorAll('tr.dci-row')].map(r => [(r.querySelector('.dci-drole') || { dataset: { raw: '' } }).dataset.raw.trim(),
            (r.querySelector('[data-f=primary]') || {}).value || '']) : []; })()""")
        ask = pg.evaluate("[...document.querySelectorAll('.dci-instr-guess button')].map(b => b.textContent.trim())")
        unrec = pg.evaluate("[...document.querySelectorAll('.dci-unrec li')].map(l => l.textContent.trim())")
        names = [h['name'] for h in heads]
        print('C)', rows, '| Frage:', ask, '| nicht erkannt:', unrec, '| Einträge:', names)
        results.append(['lap steel', 'lap steel guitar'] in rows and ['flutes', 'flute'] in rows and ['objects', 'objects'] in rows
                       and ask[:2] == ['percussion “objects”', 'other instruments “objects”'] and not unrec and not any(n.startswith('With') for n in names))
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_cloudpondbc():
    """Credits Importer 3.40.4 (collected item Z-LU): Robert Rich's "Cloud Pond Sky River" from his own Bandcamp page (its credits
    as on the page): two entries "Robert Rich" with the same link – the person (RR, "With …") and "©2026 Robert Rich" (Copyright (c),
    as an artist): both found through the link (until 3.40.3 the second took the place of the first, which stayed "Looking up MB
    artist …"); no entry left waiting. (3.302.0, S777: "©2026 Robert Rich" names the release's artist – one entry, the © its credit.)
    B) (3.40.5, collected item Z-RG) "Pacific coast" (T059): the area Pacific Coast, MusicBrainz's area United States its first
       suggestion ("the area the region “Pacific Coast” lies in (T059) …"), not set by itself; chosen: the row credited "Pacific Coast"
       (as in the list). (3.40.8, review) The explanation is the tooltip of the suggestion, not its disambiguation (chosen: no
       disambiguation in the head).
    C) (3.40.8, review) Another area chosen by hand (✎, its MBID) – "Pacific Coast" (Nicaragua): the credit of the region goes.
    D) (3.40.8, review) S036 off (no credits from the source): the United States chosen – credited "Pacific Coast" all the same
       (T059); the other area chosen – the credit goes (until 3.40.7 it stayed)."""
    BAND = 'https://robertrich.bandcamp.com'
    ALBUM = f'{BAND}/album/cloud-pond-sky-river'
    RR = H.uid('dddddddd', 777)
    H.ARTISTS[777] = (RR, 'Robert Rich')
    H.BC_ARTISTS[BAND + '/'] = H.ARTISTS[777]
    H.RELEASE_AC[:] = [(RR, 'Robert Rich', 'Robert Rich', '')]
    H.TITLES[:] = ['Cloud Pond Sky River'] + H.TITLES[1:]
    US = H.uid('eeeeeeee', 840)
    # areas MusicBrainz knows (also by their MBID: ✎)
    NI = H.uid('eeeeeeee', 558)
    H.COMPANIES[9840] = ('area', US, 'United States')
    H.COMPANIES[9558] = ('area', NI, 'Pacific Coast')
    tracks = [{'track_num': i + 1, 'title': t, 'title_link': f'/track/t{i + 1}', 'duration': 3600.0} for i, t in enumerate(H.TITLES)]
    credits = ('released October 30, 2026\n©2026 Robert Rich\nRecorded Mixed and Mastered by RR at Soundscape, Carmel CA\n'
               'With Apple Logic, Sequential PX, flutes, lap steel, bells and objects\nAmbisonic recordings by RR 2022-2025 Pacific coast\n'
               'Cover © Maksimillian Novak-Zemplinski, detail used with permission.')
    H.BC_PAGES[ALBUM] = H.bc_html({'artist': 'Robert Rich', 'current': {'title': 'Cloud Pond Sky River', 'credits': credits, 'about': ''}, 'trackinfo': tracks}, ALBUM)
    for t in tracks:
        H.BC_PAGES[f'{BAND}{t["title_link"]}'] = H.bc_html({'artist': 'Robert Rich', 'current': {'title': t['title'], 'credits': ''}}, f'{BAND}{t["title_link"]}')
    orig = H.ws_release

    def ws(full=False):
        d = orig(full)
        d['relations'] = [r for r in d['relations'] if not (r.get('url') and 'discogs.com' in r['url']['resource'])]
        d['relations'].append({'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}})
        return d
    H.ws_release = ws
    ENTRIES = """[...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(),
      (g.className.match(/dci-st-(\\w+)/) || [])[1], (g.querySelector('.dci-badge') || {}).textContent || ''])"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
        H.settle(pg, 1500)
        e = pg.evaluate(ENTRIES)
        rr = [x for x in e if x[0] == 'Robert Rich']
        logs = [x for x in pg.evaluate("[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))") if x.startswith('Robert Rich: found via Bandcamp link')]
        print('A) Einträge:', e, '\n   Protokoll:', logs)
        # ((3.302.0, S777) "©2026 Robert Rich" names the artist of the release: a credit of the one entry Robert Rich, no second entry)
        results.append(len(rr) == 1 and all(x[1] == 'linked' for x in rr) and not [x for x in e if x[1] == 'pending'] and len(logs) == 1)
        sec = "section.dci-group:has(.dci-gname strong:text-is('Pacific Coast'))"
        G = "[...document.querySelectorAll('section.dci-group')].find(g => g.querySelector('.dci-gname strong').textContent.trim() === 'Pacific Coast')"
        sugg = pg.evaluate(f"[...({G}).querySelectorAll('.dci-suggbtn[data-act=name-use]')].map(b => [b.dataset.mbid, b.closest('.dci-suggitem').textContent.replace(/\\s+/g, ' ').trim(), b.title])")
        st0 = pg.evaluate(f"(({G}).className.match(/dci-st-(\\w+)/) || [])[1]")
        pg.locator(f'{sec} .dci-suggbtn[data-act=name-use][data-mbid="{US}"]').first.click()
        H.settle(pg, 800)
        st1 = pg.evaluate(f"(({G}).className.match(/dci-st-(\\w+)/) || [])[1]")
        # the credit of its rows: the chip in the head of the entry ("as “…”")
        ac = pg.evaluate(f"(c => c && !c.hidden ? c.textContent.trim() : '')(({G}).querySelector('.dci-gcredit'))")
        disamb = pg.evaluate(f"(d => d ? d.textContent : '')(({G}).querySelector('.dci-ghead .dci-disamb'))")
        rlog = [x for x in pg.evaluate("[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))") if 'region' in x]
        print('B) Pacific Coast:', st0, sugg[:2], '→', st1, '| credited as:', ac, '| Begriffsklärung:', repr(disamb), '| Protokoll:', rlog)
        results.append(bool(sugg) and sugg[0][0] == US and 'the area the region “Pacific Coast” lies in (T059)' in sugg[0][2] and 'lies in' not in sugg[0][1]
                       and sugg[0][1].startswith('United States – area region (T059)') and st0 == 'missing' and disamb == ''
                       and st1 in ('linked', 'manual', 'chosen') and ac.startswith('as “Pacific Coast”') and rlog == ['Pacific Coast: a region – United States suggested (T059)'])
        CHIP = f"(c => c && !c.hidden ? c.textContent.trim() : '')(({G}).querySelector('.dci-gcredit'))"

        def choose(page, mbid, by_hand=False):
            if by_hand:
                page.locator(f'{sec} [data-act=artist-edit]').first.click()
                H.settle(page, 200)
                page.locator(f'{sec} [data-f=artist-input]').fill(mbid)
                page.locator(f'{sec} [data-act=artist-set]').first.click()
            else:
                page.locator(f'{sec} .dci-suggbtn[data-act=name-use][data-mbid="{mbid}"]').first.click()
            H.settle(page, 800)
            return page.evaluate(CHIP), page.evaluate(f"(a => a ? a.href : '')(({G}).querySelector('.dci-mblink'))")
        c1 = choose(pg, NI, True)
        print('C) Nicaragua von Hand:', c1)
        results.append(not c1[0] and c1[1].endswith(NI))
        # D) S036 off
        ctx2 = H.new_context(b)
        ctx2.add_init_script("if (location.host === 'musicbrainz.org') localStorage.setItem('dci-rules-off', JSON.stringify(['S036']))")
        pg2, errs2 = H.open_mb_edit(ctx2, companion=False)
        pg2.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg2)
        H.wait_for(pg2, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
        H.settle(pg2, 1500)
        d1 = choose(pg2, US)
        d2 = choose(pg2, NI, True)
        print('D) S036 aus – United States:', d1, '| Nicaragua von Hand:', d2)
        results.append(d1[0].startswith('as “Pacific Coast”') and d1[1].endswith(US) and not d2[0] and d2[1].endswith(NI))
        print('Fehler:', errs, errs2)
        results.append(not errs and not errs2)
        b.close()
    H.ws_release = orig
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_youtube():
    """Credits Importer 3.41.13 (collected item Z-YT): the description of a YouTube video as a source, by its address in "another
    source" (the video of the user's example, KEXP: "Host: Cheryl Waters", "Audio & Mixing Engineer: Julian Martlew", "Cameras: …",
    "Editor: Jim Beckmann").
    A) "https://youtu.be/Cx-BhTkZf8A?t=3" in "Source ▾ → another source", Load: the page of the video read (GM_xmlhttpRequest,
       www.youtube.com/watch?v=Cx-BhTkZf8A), the head names the video; entries from its description – Julian Martlew audio and mix,
       Jim Beckmann cameras and editor, Cheryl Waters asked (Q012); the tracks are MusicBrainz's own (no message that they differ).
    B) Julian Martlew linked (a name of a text is only suggested), staged: the edit note's "Source:" is the video, "from a YouTube
       video description".
    C) A video without a description: "No video description found on …"; (3.41.15, review) a page that names the data before it
       assigns it: read all the same; a URL that is no video: the message names YouTube videos too.
    D) The statistics name YouTube as a source (a record of a YouTube import and of a supplement from YouTube)."""
    # (as in t_ui_settings.py: the records of the statistics put into their database)
    STAT_SEED = """(recs) => new Promise((res) => { const q = indexedDB.open('dci-stats', 1); q.onupgradeneeded = () => q.result.createObjectStore('subs', { keyPath: 'id' });
  q.onsuccess = () => { const tx = q.result.transaction('subs', 'readwrite'); const st = tx.objectStore('subs'); st.clear(); recs.forEach((r) => st.put(r));
    tx.oncomplete = () => res(true); tx.onerror = () => res(false); }; q.onerror = () => res(false); })"""

    def stat_rel(k, lt, lv, et, tg, tn):
        return {'k': k, 'lt': lt, 'lv': lv, 'et': et, 'tg': tg, 'tn': tn, 'i': [], 'v': [], 'd': '', 'ds': '', 'rc': 0, 'ac': 0, 'ru': '', 'lk': '', 'nw': 0}
    VID = 'Cx-BhTkZf8A'
    DESC = """Live at KEXP.
Host: Cheryl Waters
Audio & Mixing Engineer: Julian Martlew
Cameras: Jim Beckmann, Carlos Cruz, Luke Knecht & Kendall Rock
Editor: Jim Beckmann"""
    H.YT_PAGES[VID] = H.yt_page(VID, 'Test Band - Full Performance (Live on KEXP)', 'KEXP', DESC)
    H.YT_PAGES['AAAAAAAAAAA'] = H.yt_page('AAAAAAAAAAA', 'Empty', 'X', '')
    # (3.41.15, review) the name mentioned before its assignment (a script that asks for it)
    H.YT_PAGES['BBBBBBBBBBB'] = H.yt_page('BBBBBBBBBBB', 'Second', 'Y', 'Mixed By: Max Mix').replace(
        '<body>', '<body><script>if (window.ytInitialPlayerResponse) { window.x = {}; }</script>', 1)
    H.lt(138, '5dcc52af-7064-4051-8d62-7d80f4c3c907', 'engineer', 'artist', 'recording', (1, 526))
    H.lt(140, 'ca8d6d99-b847-439c-b0ec-33d8a1b942bc', 'audio', 'artist', 'recording', (1, 526))
    H.lt(1130, 'b367fae0-c4b0-48b9-a40c-f3ae4c02cf10', 'misc', 'artist', 'recording', (1150,))
    H.lt(1131, '0b63af5e-85b2-4891-8234-bddab251399d', 'misc', 'artist', 'release', (1150,))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    ROWS = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group')].map(g => [(g.querySelector('.dci-gname strong').dataset.name || g.querySelector('.dci-gname strong').textContent.trim()),
      [...g.querySelectorAll('tr.dci-row')].map(tr => { const t = tr.querySelector('[data-f=type]'); const c = tr.querySelector('[data-f=role-credit]');
        return [t ? (t.options[t.selectedIndex] || {}).text : '', c ? c.value : '-']; })])))()"""
    JM = H.uid('dddddddd', 82)
    H.ARTISTS[3082] = (JM, 'Julian Martlew')
    H.MB_SEARCH['artist'] = [{'id': JM, 'name': 'Julian Martlew', 'disambiguation': '', 'score': 100, 'aliases': []}]
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.src_menu(pg)
        pg.fill('[data-f=discogs-input]', f'https://youtu.be/{VID}?t=3')
        pg.click('[data-act=discogs-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 60)
        H.settle(pg, 1200)
        xhr = pg.evaluate("window.__gmXhr.filter(u => /youtube/.test(u))")
        head = pg.evaluate("document.querySelector('[data-el=source]').textContent.replace(/\\s+/g, ' ').trim()")
        g = pg.evaluate(ROWS)
        msgs = pg.evaluate("[...document.querySelectorAll('.dci-msg')].map(m => m.textContent).join(' | ')")
        print('A)', xhr, '|', head[:120], '\n  ', {k: v for k, v in g.items() if k in ('Julian Martlew', 'Jim Beckmann', 'Cheryl Waters')}, '| Meldungen:', msgs[:200])
        results.append(xhr == [f'https://www.youtube.com/watch?v={VID}'] and 'YouTube' in head and 'Live on KEXP' in head
                       and sorted(x[0] for x in g.get('Julian Martlew') or []) == ['audio', 'mix'] and sorted(x[1] for x in g.get('Jim Beckmann') or []) == ['cameras', 'editor']
                       and (g.get('Cheryl Waters') or [['?']])[0][0] == 'Choose type …' and 'tracks instead of' not in msgs)
        # (a name of a text is only suggested: Julian Martlew linked, so that something is staged)
        key = pg.evaluate("[...document.querySelectorAll('section.dci-group')].find(s => (s.querySelector('.dci-gname strong').dataset.name || s.querySelector('.dci-gname strong').textContent.trim()) === 'Julian Martlew').dataset.group")
        pg.locator(f'section.dci-group[data-group="{key}"] [data-act=name-use][data-mbid="{JM}"]').first.click()
        H.settle(pg, 800)
        H.stage_click(pg, least=3000)
        pg.evaluate("document.querySelectorAll('.dci-subdlg button').forEach(b => { if (/^no$|nein|not now/i.test(b.textContent.trim())) b.click(); })")
        note = pg.evaluate("document.getElementById('edit-note-text').value").splitlines()
        print('B)', note[:3])
        results.append(note[0] == f'Source: https://www.youtube.com/watch?v={VID}' and any('from a YouTube video description' in l for l in note))
        H.src_menu(pg)
        pg.fill('[data-f=discogs-input]', 'https://www.youtube.com/watch?v=AAAAAAAAAAA')
        pg.click('[data-act=discogs-load]'); H.settle(pg, 1500)
        c0 = [m for m in pg.locator('.dci-msg').all_inner_texts() if 'description' in m]
        H.src_menu(pg)
        pg.fill('[data-f=discogs-input]', 'https://www.youtube.com/watch?v=BBBBBBBBBBB')
        pg.click('[data-act=discogs-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 3", 60)
        H.settle(pg, 500)
        c2 = pg.evaluate("document.querySelector('[data-el=source]').textContent.replace(/\\s+/g, ' ').trim()")
        print('C2) Name vor der Zuweisung:', c2[:60])
        results.append('Second' in c2)
        H.src_menu(pg)
        pg.fill('[data-f=discogs-input]', 'no video here')
        pg.click('[data-act=discogs-load]'); H.settle(pg, 500)
        c1 = [m for m in pg.locator('.dci-msg').all_inner_texts() if 'recognized' in m]
        print('C)', c0[-1:], '|', [m[:110] for m in c1][-1:])
        results.append(any('No video description found on https://www.youtube.com/watch?v=AAAAAAAAAAA' in m for m in c0) and c1 and 'YouTube video' in c1[-1])
        # D) the statistics
        now = pg.evaluate('Date.now()')
        rec = lambda i, src, supp: {'id': f'yt{i}', 'v': 1, 'mbid': H.REL, 'at': now - i * 1000, 'src': src, 'supp': supp, 'rel': {'title': 'T', 'before': 0},
                                    'rels': [stat_rel(f'k{i}', 140, 'recording', 'artist', 'g', 'n')], 'ms': 1000}
        pg.evaluate(STAT_SEED, [rec(1, 'youtube', []), rec(2, 'discogs', ['youtube'])])
        pg.evaluate("localStorage.setItem('dci-stats-on', 'true')")
        H.open_stats(pg)
        H.settle(pg, 600)
        # ([Z-STD] 3.45.0: "Sources" a table – its source and its releases)
        d0 = pg.evaluate("[...document.querySelectorAll('[data-el=stats-sources] tbody tr')].map(t => `${t.children[0].textContent.trim()} ${t.children[1].textContent.trim()}`)")
        print('D)', d0)
        results.append('YouTube 1' in d0)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_ytlinks():
    """Credits Importer 3.42.7 (collected item Z-YTL; Q-da): the YouTube videos a MusicBrainz release links to are sources, the last of
    the order of the sources.
    A) A release with its Discogs link and two videos (www.youtube.com/watch?v=…, youtu.be/… – the same video twice is one): Discogs
       loaded (first in the order); "Source ▾" lists Discogs 1234 and the two videos ("YouTube www.youtube.com/watch?v=…"); a video
       chosen: its description read (the head names the video, Julian Martlew audio and mix).
    B) A release that links only to one video: it is loaded at once; "Order of the sources": YouTube last for physical and digital media;
       an order stored before 3.42.7 (Bandcamp, Discogs) gets YouTube at its end.
    C) (3.42.8, review) Started from the release editor with a new video only: the Discogs release is loaded (YouTube last), not the video."""
    V1, V2 = 'Cx-BhTkZf8A', 'Dy-ChUlAg9B'
    H.YT_PAGES[V1] = H.yt_page(V1, 'Test Band - Full Performance (Live on KEXP)', 'KEXP', 'Audio & Mixing Engineer: Julian Martlew')
    H.YT_PAGES[V2] = H.yt_page(V2, 'Test Band - Song Two', 'Test Band', 'Mixed By: Max Mix')
    H.lt(140, 'ca8d6d99-b847-439c-b0ec-33d8a1b942bc', 'audio', 'artist', 'recording', (1, 526))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    ROWS = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group')].map(g => [(g.querySelector('.dci-gname strong').dataset.name || g.querySelector('.dci-gname strong').textContent.trim()),
      [...g.querySelectorAll('tr.dci-row')].map(tr => { const t = tr.querySelector('[data-f=type]'); return t ? (t.options[t.selectedIndex] || {}).text : ''; })])))()"""
    HEAD = "document.querySelector('[data-el=source]').textContent.replace(/\\s+/g, ' ').trim()"
    orig_ws = H.ws_release
    yt = lambda v: {'target-type': 'url', 'type': 'free streaming', 'url': {'resource': v}}
    mode = {'only': False}

    def ws(full=False):
        d = orig_ws(full)
        links = [yt(f'https://www.youtube.com/watch?v={V1}'), yt(f'https://youtu.be/{V2}'), yt(f'https://www.youtube.com/watch?v={V2}')]
        d['relations'] = links[:1] if mode['only'] else d['relations'] + links
        return d
    H.ws_release = ws
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        a0 = pg.evaluate(HEAD)
        H.src_menu(pg)
        opts = pg.evaluate("[...document.querySelectorAll('[data-f=discogs-pick] option')].map(o => [o.value, o.textContent.trim()]).filter(o => o[0])")
        pg.select_option('[data-f=discogs-pick]', f'youtube|{V1}')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 60)
        H.settle(pg, 1000)
        a1 = pg.evaluate(HEAD)
        g = pg.evaluate(ROWS)
        print('A) zuerst:', a0[:60], '| Liste:', opts, '\n   Video:', a1[:80], '|', g.get('Julian Martlew'))
        results.append('Discogs' in a0 and opts == [['discogs|1234', 'Discogs 1234'], [f'youtube|{V1}', f'YouTube www.youtube.com/watch?v={V1}'], [f'youtube|{V2}', f'YouTube www.youtube.com/watch?v={V2}']]
                       and 'Live on KEXP' in a1 and sorted(g.get('Julian Martlew') or []) == ['audio', 'mix'])
        print('Fehler:', errs)
        results.append(not errs)
        ctx.close()
        # B) only a video; an order stored before
        mode['only'] = True
        ctx = H.new_context(b)
        ctx.add_init_script("""localStorage.setItem('dci-source-order', JSON.stringify({ physical: ['bandcamp', 'discogs'], digital: ['bandcamp', 'discogs'] }))""")
        pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 800)
        b0 = pg.evaluate(HEAD)
        H.src_menu(pg, 'srcorder-toggle'); H.settle(pg, 200)
        lists = pg.evaluate("[...document.querySelectorAll('[data-srcorder]')].map(ol => [ol.dataset.srcorder, [...ol.querySelectorAll('li')].map(li => li.dataset.id)])")
        print('B) nur ein Video:', b0[:80], '| Reihenfolge:', lists)
        results.append('Live on KEXP' in b0 and lists == [['physical', ['bandcamp', 'discogs', 'youtube']], ['digital', ['bandcamp', 'discogs', 'youtube']]])
        print('Fehler:', errs)
        results.append(not errs)
        ctx.close()
        # C) (3.42.8, review) started from the release editor with a new video (still an edit there): the release's Discogs release is loaded,
        # not the video (until the review a single new link was loaded at once, also a video)
        mode['only'] = False
        V3 = 'Ez-DiVmBh0C'
        H.YT_PAGES[V3] = H.yt_page(V3, 'New video', 'New', 'Mixed By: Max Mix')
        ctx = H.new_context(b)
        ctx.add_init_script("if (/edit-relationships/.test(location.pathname) && !sessionStorage.getItem('t-set')) { sessionStorage.setItem('t-set', '1');"
                            f" sessionStorage.setItem('dci-autostart', JSON.stringify({{ release: '{H.REL}', links: [{{ source: 'youtube', id: '{V3}', url: 'https://www.youtube.com/watch?v={V3}' }}], at: Date.now() }})); }}")
        pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
        pg.on('dialog', lambda d: d.accept())
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 800)
        c0 = pg.evaluate(HEAD)
        c1 = [x[9:] for x in pg.locator('#dci-log li').all_inner_texts() if 'release editor' in x]
        print('C) aus dem Release-Editor:', c0[:60], '|', c1)
        results.append('Discogs' in c0 and 'New video' not in c0 and any(V3 in x for x in c1))
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_tarbaby():
    """Credits Importer 3.59.0 (collected item Z-TBY; rules S085, S086, S087): Tarbaby, "Dance Of The Evil Toys" on the Bandcamp page of
    a label – "Tarbaby:" / "Orrin Evans piano (vocals on “Blessed Ones”)" / "Eric Revis double bass" / "Nasheet Waits drums" / "+" /
    "Oliver Lake alto saxophone" / "Josh Lawrence trumpet" / "Dana Murray percussion on “Dance Of The Evil Toys”" (until 3.58.0: six
    lines not recognized).
    A) Nothing not recognized: each name with its instruments (a name and its roles without a dash), Orrin Evans vocals on track 1 only
       ("Blessed Ones" the start of "Blessed Ones The Eternal Truth"), Dana Murray percussion on track 4 only; no entry "Tarbaby".
    B) "Tarbaby:" and "+" left out as such (the heading of a group, a separator).
    C) MusicBrainz has Orrin Evans and Eric Revis as members of Tarbaby, not Nasheet Waits: an info names him (not the guests below "+").
    D) Rules S085, S086, S087 – and S300, which reads a lineup without a dash too (3.176.0) – off: the lines are not recognized again."""
    PAGE = 'https://cleanfeedrecords.bandcamp.com/'
    ALBUM = PAGE + 'album/dance-of-the-evil-toys'
    TITLES = ['Blessed Ones The Eternal Truth', 'Bonu', 'Bumper', 'Dance Of The Evil Toys']
    H.TITLES[:] = TITLES
    TB = H.uid('dddddddd', 3500)
    who = {n: H.uid('dddddddd', 3501 + k) for k, n in enumerate(['Orrin Evans', 'Eric Revis', 'Nasheet Waits', 'Oliver Lake', 'Josh Lawrence', 'Dana Murray'])}
    H.RELEASE_AC[:] = [(TB, 'Tarbaby', 'Tarbaby', '')]
    H.MB_SEARCH['artist'] = [{'id': g, 'name': n, 'disambiguation': '', 'score': 100} for n, g in [('Tarbaby', TB), *who.items()]]
    H.BAND_MEMBERS[TB] = [who['Orrin Evans'], who['Eric Revis']]
    for i, n in ((9311, 'percussion'), (9312, 'trumpet')):
        H.attr(i, n, 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    CREDITS = ('Tarbaby:\nOrrin Evans piano (vocals on “Blessed Ones”)\nEric Revis double bass\nNasheet Waits drums\n+\n'
               'Oliver Lake alto saxophone\nJosh Lawrence trumpet\nDana Murray percussion on “Dance Of The Evil Toys”')
    H.BC_PAGES[ALBUM] = H.bc_page({'artist': 'Tarbaby', 'current': {'title': 'Dance Of The Evil Toys', 'credits': CREDITS, 'about': '',
                                                                    'release_date': '17 Jun 2022 00:00:00 GMT'},
                                   'trackinfo': [{'track_num': i + 1, 'title': t, 'duration': 300.0} for i, t in enumerate(TITLES)]},
                                  band='Clean Feed Records')
    orig_ws = H.ws_release

    def ws(full=False):
        d = orig_ws(full)
        d['relations'] = [{'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}}]
        for m in d['media']:
            m['format'] = 'Digital Media'
        return d
    H.ws_release = ws
    ROWS = """(() => [...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(),
      [...g.querySelectorAll('tr.dci-row')].map(r => [(r.querySelector('[data-f=primary]') || {}).value || (r.querySelector('.dci-drole') || { dataset: {} }).dataset.raw || '',
        [...document.querySelectorAll(`tr[data-tracksrow="${r.dataset.row}"] input[data-f=track]:checked`)].map(c => Number(c.dataset.i) + 1)])]))()"""
    results = []

    def run(off):
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
            pg.on('dialog', lambda d: d.accept())
            if off:
                pg.evaluate("localStorage.setItem('dci-rules-off', JSON.stringify(['S085', 'S086', 'S087', 'S300']))")  # [3.176.0] S300 reads such lines too
            pg.wait_for_selector('#dci-open', timeout=20000)
            if off:
                # (off: nothing read – no entries, so no checks; the line of the log says what was not recognized)
                pg.click('#dci-open')
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Bandcamp read:/.test(li.textContent))", 60)
                H.settle(pg, 1000)
                read = [x[9:] for x in pg.locator('#dci-log li').all_inner_texts() if 'Bandcamp read:' in x]
                msgs = [m for m in pg.locator('.dci-msg').all_inner_texts() if 'Tarbaby' in m]
                b.close()
                return read, None, None, msgs, errs
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
            H.settle(pg, 2500)
            rows = pg.evaluate(ROWS)
            unrec = pg.evaluate("[...document.querySelectorAll('.dci-unrec li')].map(l => l.textContent.trim())")
            ign = pg.evaluate("[...document.querySelectorAll('.dci-ignored li')].map(l => [l.querySelector('.dci-ign-text').textContent.trim(), (l.querySelector('.dci-ign-why') || {}).textContent || ''])")
            msgs = [m for m in pg.locator('.dci-msg').all_inner_texts() if 'Tarbaby' in m]
            b.close()
            return rows, unrec, ign, msgs, errs

    rows, unrec, ign, msgs, errs = run(False)
    by = {n: r for n, r in rows}
    for n, r in rows:
        print('  ', n, r)
    print('A) nicht erkannt:', unrec)
    orrin = by.get('Orrin Evans', [])
    voc = [t for p, t in orrin if 'ocal' in p]
    results.append(not unrec and all(n in by for n in who) and 'Tarbaby' not in by and any(p == 'piano' for p, _ in orrin) and voc == [[1]]
                   and any(p == 'percussion' and t == [4] for p, t in by.get('Dana Murray', [])) and any(p == 'double bass' for p, _ in by.get('Eric Revis', [])))
    print('B) ausgelassen:', ign)
    results.append(['Tarbaby:', '– the heading of a group above its members – no credit'] in [[a, b.strip()] for a, b in ign]
                   and any(a == '+' for a, _ in ign))
    print('C) Hinweis:', msgs, '| Abfragen der Gruppe:', [q for g, q in H.ARTIST_LOOKUPS if g == TB])
    results.append(len(msgs) == 1 and 'Nasheet Waits' in msgs[0] and 'Orrin Evans' not in msgs[0] and 'Oliver Lake' not in msgs[0] and not errs)
    read2, _, _, msgs2, _ = run(True)
    print('D) aus:', read2, msgs2)
    results.append(read2 == ['Bandcamp read: 0 entries, 0 roles, 6 lines not recognized'] and not msgs2)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_membercreate3129():
    """Credits Importer 3.129.0 (collected items Z-MEMBERBLOCK, Z-MEMBERCREATE; rules S211, S213): "Tarbaby are" / "" / "Orrin Evans piano" /
    "Nasheet Waits drums" / "Zed Newman percussion" on the Bandcamp page of Tarbaby – MusicBrainz has Orrin Evans as a member of Tarbaby only.
    A) Nothing not recognized; no entry "Tarbaby"; "Tarbaby are" left out as the heading of a group.
    B) Nasheet Waits (linked by hand): "＋ member of Tarbaby ↗" – his edit page with "member of band" to Tarbaby (type 103, forward), drums as its attribute.
    C) Zed Newman (not linked): a note at the entry; "Create artist" fills in "member of band" to Tarbaby with percussion. Orrin Evans: nothing.
    D) Rule S213 off: no offer, "Create artist" without the group."""
    PAGE = 'https://tarbaby.bandcamp.com/'
    ALBUM = PAGE + 'album/members'
    TITLES = ['One', 'Two', 'Three', 'Four']
    H.TITLES[:] = TITLES
    TB = H.uid('dddddddd', 3600)
    who = {n: H.uid('dddddddd', 3601 + k) for k, n in enumerate(['Orrin Evans', 'Nasheet Waits'])}
    H.RELEASE_AC[:] = [(TB, 'Tarbaby', 'Tarbaby', '')]
    H.MB_SEARCH['artist'] = [{'id': g, 'name': n, 'disambiguation': '', 'score': 100} for n, g in [('Tarbaby', TB), *who.items()]]
    H.BAND_MEMBERS[TB] = [who['Orrin Evans']]
    H.attr(9311, 'percussion', 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    CREDITS = 'Tarbaby are\n\nOrrin Evans piano\nNasheet Waits drums\nZed Newman percussion'
    H.BC_PAGES[ALBUM] = H.bc_page({'artist': 'Tarbaby', 'current': {'title': 'Members', 'credits': CREDITS, 'about': '',
                                                                    'release_date': '17 Jun 2022 00:00:00 GMT'},
                                   'trackinfo': [{'track_num': i + 1, 'title': t, 'duration': 300.0} for i, t in enumerate(TITLES)]})
    orig_ws = H.ws_release

    def ws(full=False):
        d = orig_ws(full)
        d['relations'] = [{'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}}]
        for m in d['media']:
            m['format'] = 'Digital Media'
        return d
    H.ws_release = ws
    sec = lambda name: f"[...document.querySelectorAll('section.dci-group')].find(g => g.querySelector('.dci-gname strong').textContent.trim() === {json.dumps(name)})"
    results = []

    def run(off):
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
            pg.on('dialog', lambda d: d.accept())
            if off:
                pg.evaluate("localStorage.setItem('dci-rules-off', JSON.stringify(['S213']))")
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
            H.wait_for(pg, "[...document.querySelectorAll('.dci-msg')].some(m => /Tarbaby/.test(m.textContent))", 30)
            H.settle(pg, 1500)
            # (Bandcamp: the entries asked by name – Nasheet Waits linked by hand)
            css = "section.dci-group:has(.dci-gname strong:text-is('Nasheet Waits'))"
            nb = pg.locator(f'{css} [data-act=name-use][data-mbid="{who["Nasheet Waits"]}"]')
            if nb.count():
                nb.first.click()
            else:
                if not pg.locator(f'{css} [data-f=artist-input]').count():
                    pg.locator(f'{css} [data-act=artist-edit]').first.click()
                    H.settle(pg, 200)
                pg.locator(f'{css} [data-f=artist-input]').fill(who['Nasheet Waits'])
                pg.locator(f'{css} [data-act=artist-set]').first.click()
            H.wait_for(pg, f"(() => {{ const g = {sec('Nasheet Waits')}; return !!(g && g.querySelector('.dci-mblink')); }})()", 20)
            H.settle(pg, 800)
            names = pg.evaluate("[...document.querySelectorAll('section.dci-group .dci-gname strong')].map(s => s.textContent.trim())")
            unrec = pg.evaluate("[...document.querySelectorAll('.dci-unrec li')].map(l => l.textContent.trim())")
            ign = pg.evaluate("[...document.querySelectorAll('.dci-ignored li .dci-ign-text')].map(l => l.textContent.trim())")
            mo = {n: pg.evaluate(f"(() => {{ const g = {sec(n)}; const e = g && g.querySelector('[data-el=memberof]'); return e ? [e.tagName, e.getAttribute('href') || '', e.textContent.trim()] : null; }})()")
                  for n in ('Orrin Evans', 'Nasheet Waits', 'Zed Newman')}
            pg.evaluate(f"{sec('Zed Newman')}.querySelector('[data-act=artist-create]').click()")
            pg.wait_for_selector('[data-el=sub]:not([hidden])', timeout=20000)
            url = pg.evaluate("document.querySelector('[data-el=sub-frame]').src")
            q = urllib.parse.urlparse(url)
            b.close()
            return names, unrec, ign, mo, (q.path, dict(urllib.parse.parse_qsl(q.query))), errs

    names, unrec, ign, mo, (path, q), errs = run(False)
    print('A) Einträge:', names, '| nicht erkannt:', unrec, '| ausgelassen:', ign)
    results.append(not unrec and 'Tarbaby' not in names and 'Tarbaby are' in ign and {'Orrin Evans', 'Nasheet Waits', 'Zed Newman'} <= set(names))
    print('B) Nasheet Waits:', mo['Nasheet Waits'])
    nw = mo['Nasheet Waits'] or ['', '', '']
    nq = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(nw[1]).query))
    results.append(nw[0] == 'A' and urllib.parse.urlparse(nw[1]).path == f"/artist/{who['Nasheet Waits']}/edit" and nq.get('rels.0.target') == TB
                   and nq.get('rels.0.type') == '103' and 'rels.0.backward' not in nq and nq.get('rels.0.attributes.0.type') == '9105' and 'Tarbaby' in nw[2])
    print('C) Zed Newman:', mo['Zed Newman'], '| Orrin Evans:', mo['Orrin Evans'], '|', path, {k: v for k, v in q.items() if k.startswith('rels.')})
    results.append(mo['Zed Newman'] is not None and mo['Zed Newman'][0] != 'A' and mo['Orrin Evans'] is None and path == '/artist/create'
                   and q.get('rels.0.target') == TB and q.get('rels.0.type') == '103' and 'rels.0.backward' not in q
                   and q.get('rels.0.attributes.0.type') == '9311' and not errs)
    names2, _, _, mo2, (path2, q2), _ = run(True)
    print('D) aus:', mo2, {k: v for k, v in q2.items() if k.startswith('rels.')})
    results.append(not any(mo2.values()) and 'rels.0.target' not in q2)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_titlecomposers():
    """Credits Importer 3.60.0 (collected item Z-TCP, rule S088): a track list with the composers in brackets after the titles –
    "1 Blessed Ones The Eternal Truth (Orrin Evans)", "2 Bonu (Oliver Lake)", "3 Bumper (Tarbaby)", "4 Dance Of The Evil Toys (Prince)".
    A) Each name writes its track (a work-level row on that track only); Tarbaby stays the group (no rows for its members); nothing not
       recognized. No genre known: writer; the switch above the works matrix says so.
    B) "Composer" in the switch: every such row composer; "Writer" again: writer.
    C) MusicBrainz has a work "Bonu" by Oliver Lake: it is offered for track 2 (found by the name, in the background).
    D) Jazz in the tags of the page: composer from the start ("from the genre of the source: jazz").
    E) Rule S088 off: the lines are not read so (no rows with those tracks)."""
    PAGE = 'https://cleanfeedrecords.bandcamp.com/'
    ALBUM = PAGE + 'album/dance-of-the-evil-toys'
    TITLES = ['Blessed Ones The Eternal Truth', 'Bonu', 'Bumper', 'Dance Of The Evil Toys']
    H.TITLES[:] = TITLES
    TB = H.uid('dddddddd', 3600)
    who = {n: H.uid('dddddddd', 3601 + k) for k, n in enumerate(['Orrin Evans', 'Oliver Lake', 'Prince'])}
    H.RELEASE_AC[:] = [(TB, 'Tarbaby', 'Tarbaby', '')]
    H.MB_SEARCH['artist'] = [{'id': g, 'name': n, 'disambiguation': '', 'score': 100} for n, g in [('Tarbaby', TB), *who.items()]]
    BONU = H.uid('cccccccc', 3610)
    H.WORK_SEARCH[:] = [{'id': BONU, 'title': 'Bonu', 'type': 'Song', 'relations': [
        {'target-type': 'artist', 'type': 'composer', 'direction': 'backward', 'attributes': [], 'artist': {'id': H.uid('dddddddd', 3699), 'name': 'Oliver Lake'}}]}]
    H.JS_WORKS[BONU] = (7610, 'Bonu')
    CREDITS = ('1 Blessed Ones The Eternal Truth (Orrin Evans)\n2 Bonu (Oliver Lake)\n3 Bumper (Tarbaby)\n4 Dance Of The Evil Toys (Prince)')

    def page(tags):
        html = H.bc_page({'artist': 'Tarbaby', 'current': {'title': 'Dance Of The Evil Toys', 'credits': CREDITS, 'about': '',
                                                           'release_date': '17 Jun 2022 00:00:00 GMT'},
                          'trackinfo': [{'track_num': i + 1, 'title': t, 'duration': 300.0} for i, t in enumerate(TITLES)]},
                         band='Clean Feed Records')
        if tags:
            html = html.replace('</body>', ''.join(f'<a class="tag" href="https://bandcamp.com/discover/{t}">{t}</a>' for t in tags) + '</body>')
        H.BC_PAGES[ALBUM] = html
    orig_ws = H.ws_release

    def ws(full=False):
        d = orig_ws(full)
        d['relations'] = [{'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}}]
        for m in d['media']:
            m['format'] = 'Digital Media'
        return d
    H.ws_release = ws
    # (work-level rows are in the works matrix: each column – its name, its roles, the tracks of its cells switched on)
    ROWS = """(() => [...document.querySelectorAll('.dci-matrix [data-colhead]')].map(h => { const key = h.dataset.colhead;
      const name = (h.querySelector('.dci-mx-name') || h).textContent.trim();
      const roles = [...h.querySelectorAll('.dci-mx-role')].map(r => (r.getAttribute('title') || r.textContent).toLowerCase());
      const role = roles.some(r => /composer/.test(r)) ? 'composer' : roles.some(r => /writer/.test(r)) ? 'writer' : roles.join('|').slice(0, 30);
      const tracks = [...document.querySelectorAll(`.dci-matrix td.dci-mx-cell.dci-mx-on[data-col="${key}"]`)].map(td => Number(td.dataset.mrow.split(':')[1]) + 1);
      return [name, [[role, [...new Set(tracks)].sort()]]]; }))()"""
    BAR = "(() => { const b = document.querySelector('[data-el=works-tcp]'); return b ? [b.textContent.replace(/\\s+/g, ' ').trim(), [...b.querySelectorAll('[aria-pressed=true]')].map(x => x.dataset.role)] : null; })()"
    results = []

    def run(tags=(), off=False, clicks=()):
        page(list(tags))
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
            pg.evaluate("localStorage.setItem('dci-rules-off', JSON.stringify(['D023', 'S046', 'D026', 'S114', 'S155', 'S160', '+S869']))")  # ([3.278.0] F-TESTSWITCH: S242 on as by default; until then off: the suggestions; [3.318.0] S869 on)
            pg.on('dialog', lambda d: d.accept())
            if off:
                pg.evaluate("localStorage.setItem('dci-rules-off', JSON.stringify(['S088']))")
            pg.wait_for_selector('#dci-open', timeout=20000)
            if off:
                # (off: nothing read – no entries, no checks; the line of the log says what was not recognized)
                pg.click('#dci-open')
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Bandcamp read:/.test(li.textContent))", 60)
                H.settle(pg, 1000)
                out = {'read': [x[9:] for x in pg.locator('#dci-log li').all_inner_texts() if 'Bandcamp read:' in x], 'bar': pg.evaluate(BAR)}
                b.close()
                return out
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
            H.settle(pg, 2500)
            out = {'rows': pg.evaluate(ROWS), 'bar': pg.evaluate(BAR), 'unrec': pg.evaluate("[...document.querySelectorAll('.dci-unrec li')].map(l => l.textContent.trim())"),
                   'offer': pg.evaluate(f"[...document.querySelectorAll('tr[data-work=\"1\"] [data-act=work-pick]')].map(b => b.dataset.gid)")}
            for role in clicks:
                pg.locator(f'[data-el=works-tcp] [data-act=mx-tcp][data-role={role}]').click(); H.settle(pg, 500)
                out[role] = (pg.evaluate(ROWS), pg.evaluate(BAR))
            out['errs'] = errs
            b.close()
            return out

    def types(rows):
        return {n: [(t, tr) for t, tr in r if t] for n, r in rows}

    o = run(clicks=('composer', 'writer'))
    ty = types(o['rows'])
    print('A)', ty, '| Leiste:', o['bar'], '| nicht erkannt:', o['unrec'])
    results.append(ty.get('Oliver Lake') == [('writer', [2])] and ty.get('Orrin Evans') == [('writer', [1])] and ty.get('Tarbaby') == [('writer', [3])]
                   and ty.get('Prince') == [('writer', [4])] and not o['unrec'] and o['bar'] and o['bar'][1] == ['writer'] and 'no genre' in o['bar'][0])
    c, w = types(o['composer'][0]), types(o['writer'][0])
    print('B) Composer:', c.get('Oliver Lake'), o['composer'][1], '| Writer:', w.get('Oliver Lake'), o['writer'][1])
    results.append(c.get('Oliver Lake') == [('composer', [2])] and c.get('Tarbaby') == [('composer', [3])] and o['composer'][1][1] == ['composer']
                   and w.get('Oliver Lake') == [('writer', [2])] and o['writer'][1][1] == ['writer'])
    print('C) angeboten für Track 2:', o['offer'])
    results.append(BONU in o['offer'] and not o['errs'])
    o2 = run(tags=('jazz', 'free jazz'))
    print('D)', types(o2['rows']).get('Oliver Lake'), o2['bar'])
    results.append(types(o2['rows']).get('Oliver Lake') == [('composer', [2])] and o2['bar'] and 'jazz' in o2['bar'][0] and o2['bar'][1] == ['composer'])
    o3 = run(off=True)
    print('E) aus:', o3)
    results.append(o3['read'] == ['Bandcamp read: 0 entries, 0 roles, 4 lines not recognized'] and o3['bar'] is None)
    H.WORK_SEARCH[:] = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_tcpsingle():
    """Credits Importer 3.63.0 (collected item Z-TCP2, rule S092): a single word in brackets after a title – "1 Bonu (Prince)",
    "2 Misterioso (Monk)", "3 Dance (Zorn)", "4 Bumper (Tarbaby)".
    A) MusicBrainz has exactly one artist "Prince": his entry writes track 1; two artists "Monk" and none "Zorn": no entry (the rows are
       skipped), only the works found are offered – "Misterioso" by Thelonious Monk for track 2 (the word as a surname); "Tarbaby" is
       the release artist and stays. (Until 3.62.0 entries for Monk and Zorn too.)
    B) Rule S092 off: entries for Monk and Zorn as before."""
    PAGE = 'https://cleanfeedrecords.bandcamp.com/'
    ALBUM = PAGE + 'album/singles'
    TITLES = ['Bonu', 'Misterioso', 'Dance', 'Bumper']
    old_titles = list(H.TITLES)
    H.TITLES[:] = TITLES
    TB = H.uid('dddddddd', 3620)
    H.RELEASE_AC[:] = [(TB, 'Tarbaby', 'Tarbaby', '')]
    H.MB_SEARCH['artist'] = [{'id': g, 'name': n, 'disambiguation': d, 'score': 100} for n, g, d in [
        ('Tarbaby', TB, ''), ('Prince', H.uid('dddddddd', 3621), ''), ('Monk', H.uid('dddddddd', 3622), 'a band'), ('Monk', H.uid('dddddddd', 3623), 'a rapper')]]
    MIST = H.uid('cccccccc', 3630)
    H.WORK_SEARCH[:] = [{'id': MIST, 'title': 'Misterioso', 'type': 'Song', 'relations': [
        {'target-type': 'artist', 'type': 'composer', 'direction': 'backward', 'attributes': [], 'artist': {'id': H.uid('dddddddd', 3631), 'name': 'Thelonious Monk'}}]}]
    H.JS_WORKS[MIST] = (7630, 'Misterioso')
    CREDITS = '1 Bonu (Prince)\n2 Misterioso (Monk)\n3 Dance (Zorn)\n4 Bumper (Tarbaby)'
    H.BC_PAGES[ALBUM] = H.bc_page({'artist': 'Tarbaby', 'current': {'title': 'Singles', 'credits': CREDITS, 'about': '', 'release_date': '17 Jun 2022 00:00:00 GMT'},
                                   'trackinfo': [{'track_num': i + 1, 'title': t, 'duration': 300.0} for i, t in enumerate(TITLES)]}, band='Clean Feed Records')
    orig_ws = H.ws_release

    def ws(full=False):
        d = orig_ws(full)
        d['relations'] = [{'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}}]
        for m in d['media']:
            m['format'] = 'Digital Media'
        return d
    H.ws_release = ws
    COLS = "[...document.querySelectorAll('.dci-matrix [data-colhead]')].map(h => (h.querySelector('.dci-mx-name') || h).textContent.trim())"
    results = []

    def run(off):
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
            pg.on('dialog', lambda d: d.accept())
            pg.evaluate(f"localStorage.setItem('dci-rules-off', JSON.stringify({['S092', '+S869'] if off else ['+S869']}))")  # ([3.318.0] S869, a quick switch, on here)
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
            H.settle(pg, 2500)
            out = {'cols': pg.evaluate(COLS), 'offer': pg.evaluate("[...document.querySelectorAll('tr[data-work=\"1\"] [data-act=work-pick]')].map(b => b.dataset.gid)"),
                   'log': [x for x in pg.locator('#dci-log li').all_inner_texts() if 'Monk' in x or 'Zorn' in x], 'errs': errs}
            b.close()
            return out

    o = run(False)
    print('A)', o)
    cols = ' | '.join(o['cols'])
    results.append('Prince' in cols and 'Tarbaby' in cols and 'Monk' not in cols and 'Zorn' not in cols and MIST in o['offer'] and not o['errs'])
    o2 = run(True)
    print('B)', o2['cols'])
    cols2 = ' | '.join(o2['cols'])
    results.append('Monk' in cols2 and 'Zorn' in cols2)
    H.WORK_SEARCH[:] = []
    H.MB_SEARCH.pop('artist', None)
    H.RELEASE_AC[:] = []
    H.TITLES[:] = old_titles
    H.ws_release = orig_ws
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_kxs380():
    """Credits Importer 3.80.0 (collected items Z-KXS, Z-YTW; rules S117, S118): a KEXP video ("maya ongaku - Full Performance (Live on
    KEXP)" on the channel KEXP) as the source of a release of one track; its description: "… maya ongaku performing live in the KEXP
    studio. Recorded April 8, 2025." / "Songs:" / "Approach to Anywhere" / "Nuska" / "Melting Fish" / credits.
    A) The series "Live on KEXP (full performance videos)" (7e46e6df-…, from the mapping – no lookup) is suggested: on the recordings,
       "part of", the number 2025-04-08, its note says why; KEXP Studio recorded at (S112).
    A2) With the live comments switched on: the recording – no work, the release group not Live – gets one ("performing live in …").
    B) The songs are no credits: the lines are listed as left out ("a list of songs …"), nothing not recognized.
    C) Works matrix: "Split into 3 works (songs)" at the one track (title: the songs); split: "song 1 of 3" … in the order of the list,
       "Nuska" – a work of the band (read with the works of the artists) – offered ("Link “Nuska”").
    D) Staged: the three works linked in their order (linkOrder 1–3), none with "medley"; (review) the series on the recording, with the
       number 2025-04-08.
    E) Rule S117 off: no series; a single song "… (Live on KEXP)" on KEXP, a full performance on another channel: no series either."""
    VID = 'TIUlGjNppa8'
    DESC = """http://KEXP.ORG presents maya ongaku performing live in the KEXP studio. Recorded April 8, 2025.

Songs:
Approach to Anywhere
Nuska
Melting Fish

Host: Troy Nelson
Audio Engineer: Kevin Suggs
Cameras: Jim Beckmann, Carlos Cruz, Scott Holpainen & Luke Knecht"""
    H.YT_PAGES[VID] = H.yt_page(VID, 'maya ongaku - Full Performance (Live on KEXP)', 'KEXP', DESC)
    # ((review) a single song of KEXP, and a full performance on another channel: no series)
    H.YT_PAGES['CCCCCCCCCCC'] = H.yt_page('CCCCCCCCCCC', 'maya ongaku - Nuska (Live on KEXP)', 'KEXP', DESC)
    H.YT_PAGES['DDDDDDDDDDD'] = H.yt_page('DDDDDDDDDDD', 'maya ongaku - Full Performance (Live on KEXP)', 'Some Fan', DESC)
    BAND = H.uid('dddddddd', 3800)
    NUSKA = H.uid('cccccccc', 3801)
    H.REC[:] = [H.uid('bbbbbbbb', 1)]
    H.TITLES[:] = ['Full Performance']
    H.RELEASE_AC[:] = [(BAND, 'maya ongaku', 'maya ongaku', '')]
    H.ARTIST_WORKS[BAND] = [{'id': NUSKA, 'title': 'Nuska', 'type': 'Song', 'aliases': []}]
    # (the series as MusicBrainz's entity, for staging)
    H.COMPANIES[7380] = ('series', '7e46e6df-1446-4c2d-9810-247eaec64efb', 'Live on KEXP (full performance videos)')
    orig_ws = H.ws_release

    def ws(full=False):
        d = orig_ws(full)
        for m in d['media']:
            for t in m['tracks']:
                t['recording']['relations'] = []
        return d
    H.ws_release = ws
    H.attr(757, 'medley', 757)
    H.lt(278, H.LTS[278]['gid'], 'performance', 'recording', 'work', (757,))
    H.attr(788, 'number', 788, free=True)
    H.lt(740, 'ea6f0698-6782-30d6-b16d-293081b66774', 'part of', 'recording', 'series', (788,))
    H.lt(741, '3fa29f01-8e13-3e49-9b0a-ad212aa2f81d', 'part of', 'release', 'series', (788,))
    H.lt(1130, 'b367fae0-c4b0-48b9-a40c-f3ae4c02cf10', 'misc', 'artist', 'recording', (1150,))
    H.lt(1131, '0b63af5e-85b2-4891-8234-bddab251399d', 'misc', 'artist', 'release', (1150,))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    SERIES = """(() => [...document.querySelectorAll('section.dci-group')].filter(g => /Live on KEXP/.test(g.querySelector('.dci-gname strong').textContent))
      .map(g => [...g.querySelectorAll('tr.dci-row')].map(tr => { const t = tr.querySelector('[data-f=type]'); const c = tr.querySelector('[data-f=role-credit]');
        const lv = tr.querySelector('[data-act=level][aria-pressed=true]');
        return [t ? (t.options[t.selectedIndex] || {}).text : '', c ? c.value : '-', lv ? lv.dataset.level : '', (tr.closest('tbody') || tr).textContent.includes('Suggested')]; })))()"""
    PARTS = """() => [...document.querySelectorAll('.dci-matrix tr[data-work="0"]')].map(tr => [(tr.querySelector('.dci-mx-part') || {textContent: ''}).textContent.trim(),
      (tr.querySelector('.dci-mx-line strong') || tr.querySelector('.dci-mx-line .dci-mblink') || {textContent: ''}).textContent.trim(),
      [...tr.querySelectorAll('[data-act=part-pick]')].map(b => b.textContent.trim())])"""
    STAGED = """(() => { const ids = (r) => r && r.attributes && r.attributes.__tree ? r.attributes.__tree.map(a => a.typeID || a.type.id) : [];
      return MB.relationshipEditor.state.added.filter(r => r.linkTypeID === 278 && r.entity0.gid === '%s').map(r => [r.entity1.name, r.linkOrder, ids(r)]).sort((a, b) => a[1] - b[1]); })()""" % H.REC[0]
    results = []

    IMPORTS = "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length"

    def load(pg, vid, n):
        # (the source chosen for the release is remembered: the video may be loaded at the start already)
        n = pg.evaluate(IMPORTS) + 1
        H.src_menu(pg)
        pg.fill('[data-f=discogs-input]', f'https://www.youtube.com/watch?v={vid}')
        pg.click('[data-act=discogs-load]')
        H.wait_for(pg, f"[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= {n}", 60)
        H.settle(pg, 800)

    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        load(pg, VID, 2)
        a0 = pg.evaluate(SERIES)
        a1 = pg.evaluate("[...document.querySelectorAll('section.dci-group .dci-gname strong')].map(s => s.textContent.trim())")
        print('A)', a0, '|', a1)
        results.append(a0 == [[['part of', '2025-04-08', 'recording', True]]] and 'KEXP Studio' in a1)
        # A2) (Z-KXS) the live comment of the recording without a work: live by the description ("performing live in the KEXP studio")
        H.open_settings(pg, 'staging')
        pg.locator('[data-el=settings] [data-set=live-comments]').check()
        H.wait_ok(pg, "!!document.querySelector('[data-el=livecom] tr[data-livecom]')", 15)
        a2 = pg.evaluate("""[...document.querySelectorAll('[data-el=livecom] tr[data-livecom]')].map(tr => [tr.querySelector('.dci-livecom-pos').textContent.trim(),
          tr.querySelector('[data-f=livecom-text]').value])""")
        print('A2)', a2)
        results.append(len(a2) == 1 and a2[0][0] == '1' and a2[0][1].startswith('live'))
        # (the settings closed again by their symbol)
        pg.locator('.dci-head [data-act=settings-open]').evaluate('b => b.click()')
        H.wait_ok(pg, "!document.querySelector('[data-el=settings]') || document.querySelector('[data-el=settings]').hidden", 5)
        ign = pg.evaluate("[...document.querySelectorAll('.dci-ign-why')].map(x => x.textContent)")
        unrec = pg.evaluate("[...document.querySelectorAll('[data-el=unrecognized] li, .dci-unrec li')].map(x => x.textContent.trim())")
        print('B)', len([x for x in ign if 'list of songs' in x]), '|', unrec)
        results.append(len([x for x in ign if 'list of songs' in x]) == 4 and not any('Nuska' in x for x in unrec))
        H.wait_for(pg, "!!document.querySelector('.dci-matrix tr[data-work=\"0\"] [data-act=medley-mark]')", 60)
        c0 = pg.evaluate("(b => [b.textContent.trim(), b.title])(document.querySelector('.dci-matrix tr[data-work=\"0\"] [data-act=medley-mark]'))")
        # (the works of the band read first: the comparison with the works of the artists ends with a line in the log)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /works of the artists|Works of the artists|artists’ works/i.test(li.textContent))", 30)
        # ([3.99.0, Z-MDLY2] a switch: the parts come with "＋ New")
        pg.locator('.dci-matrix tr[data-work="0"] [data-act=medley-mark]').evaluate('b => b.click()'); H.settle(pg, 300)
        pg.locator('.dci-matrix tr[data-work="0"] [data-act=work-pending]').evaluate('b => b.click()')
        H.wait_for(pg, "document.querySelectorAll('.dci-matrix tr[data-work=\"0\"] [data-act=part-pick]').length > 0", 30)
        c1 = pg.evaluate(PARTS)
        c2 = [x[9:] for x in pg.locator('#dci-log li').all_inner_texts() if 'songs of the description' in x]
        print('C)', c0, '\n  ', c1, c2)
        results.append(c0 == ['Split into 3 works (songs)', 'Switch: when “＋ New” or “＋ New works” plans this track, each part becomes a work of its own: Approach to Anywhere · Nuska · Melting Fish']
                       and c1 == [['song 1 of 3', 'Approach to Anywhere', []], ['song 2 of 3', 'Nuska', ['Link “Nuska”']], ['song 3 of 3', 'Melting Fish', []]]
                       and c2 == ['Track 1.1: split into the 3 songs of the description'])
        H.stage_click(pg, least=3500)
        pg.evaluate("document.querySelectorAll('.dci-subdlg button').forEach(b => { if (/^no$|nein|not now/i.test(b.textContent.trim())) b.click(); })")
        d0 = pg.evaluate(STAGED)
        d1 = pg.evaluate("""MB.relationshipEditor.state.added.filter(r => r.linkTypeID === 740).map(r => [r.entity0.gid, r.entity1.gid, JSON.stringify(r.attributes || {}).includes('2025-04-08')])""")
        print('D)', d0, '| Serie:', d1)
        results.append(d0 == [['Approach to Anywhere', 1, []], ['Nuska', 2, []], ['Melting Fish', 3, []]]
                       and d1 == [[H.REC[0], '7e46e6df-1446-4c2d-9810-247eaec64efb', True]])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    # E) rule S117 off; a title without "Live on KEXP"
    for off, vid in ((['S117'], VID), ([], 'CCCCCCCCCCC'), ([], 'DDDDDDDDDDD')):
        H.RULES_OFF[:] = list(off)
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            load(pg, vid, 2)
            e0 = pg.evaluate(SERIES)
            print('E)', off, vid, e0)
            results.append(e0 == [] and not errs)
            b.close()
    H.RULES_OFF[:] = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


MAYA1 = "Credits \n\nAll songs was written & arranged by maya ongaku \n\nAll Lyrics was written by Tsutomu Sonoda \n\nRecording & Mix by Tsutomu Sonoda at Nothing Space Studio at Shonan \n\nMastered by Soushi Mizuno at studio MASS \n\nArt work & Design by Tsutomu Sonoda \n\n\nA1 \n”Vanishing Waves” (3:19) \n\nTsutomu Sonoda：Vocal, Acoustic Guitar, Synthesizer (JUNO 6), Kick Drum \n\nRyota Takano：Sei water Whale D \n\nShoei Ikeda：Upright Piano \n\n\nA2 \n\"Astral Echoes\" (5:33) \n\nTsutomu Sonoda：Vocal, Acoustic Guitar, Synthesizer (JUNO 6) \n\nRyota Takano：Bass Guitar, Rhythm Maschine (TR 8S), Sei, Sei Wakka Ring \n\nShoei Ikeda：Rhodes Piano, Clarinet, Synthesizer (Moog Grandmother) \n\n\nA3 \n\"Thinkingscape\" (5:46) \n\nTsutomu Sonoda：Vocal, Acoustic Guitar, Synthesizer (JUNO 6), Contrabass, Esraj, Kick Drum, Field Recording \n\nRyota Takano：Bass Guitar, Maracas, Tanpura, Sei, Sei Wakka Ring \n\nShoei Ikeda：Clarinet, Synthesizer (Moog Grandmother), Caxixi, Guiro, Sleigh Bells \n\n\nA4 \n”Flowing” (5:44) \n\nTsutomu Sonoda：Vocal, Acoustic Guitar, Electric Guitar, Synthesizer (JUNO 6), Kick Drum, China Cymbal, Kazizi, Field \n\nRecording \n\nRyota Takano：Bass Synthesizer (Moog Grandmother), Rhythm Maschine (TR 8S) \n\nShoei Ikeda：Rhodes Piano, Flute, Synthesizer (Moog Grandmother), Triangle \n\n\nB1 \n”Hisoku Blue” (6:41) \n\nTsutomu Sonoda：Vocal, Acoustic Guitar, Synthesizer (JUNO 6), Kick Drum \n\nRyota Takano：Bass Guitar, Sei Stick \n\nShoei Ikeda：Saxophone, Upright Piano, Caxixi, Nut Shell Shaker \n\n\nB2 \n\"In Nothing Space\" (1:24) \n\nTsutomu Sonoda：Poetry, Synthesizer (JUNO 6), Field Recording \n\n\nB3 \n\"You are Silence\" (6:01) \n\nTsutomu Sonoda：Vocal, Acoustic Guitar, Synthesizer (JUNO 6 & Multipoly), Kick Drum, Triangle \n\nRyota Takano：Bass Guitar, Rhythm Maschine (TR 8S) \n\nShoei Ikeda：Rhodes Piano, Caxixi, Nut Shell Shaker, Sleigh Bells \n\n\nB4 \n“Permanent Waves\" (5:09) \n\nTsutomu Sonoda：Vocal, Acoustic Guitar, Synthesizer (JUNO 6), Kick Drum \n\nRyota Takano：Sei"
MAYA2 = "\"Approach\" \nTsutomu Sonoda : Acoustic Guitar, Electric Guitar, Rain Stick \nShoei ikeda: Bass Drum, Djambe, Saxophone Trio, Flute, Vibraslap, China Cymbal \nRyota Takano: Bass Guitar, Shaker, Flexatone \n\n\"Nuska\" \nTsutomu Sonoda : Vocal, Chorus, Acoustic Guitar, Electric Guitar, Shaker, Sei Water \nShoei Ikeda : Synthesizer(Nord stage2), Bass Drum, Sei Water \nRyota Takano: Bass Guitar, Bug shaker, Sei Water \n\n\"Description of a certain sound\" \nTsutomu Sonoda : Vocal, Poetry Reading, Electric Guitar, Acoustic Guitar, Triangle, Whistle \nShoei Ikeda: Saxophone, Electric Organ(YAMAHA YC-45D) \nRyota Takano: Djambe \n\n\"Melting\" \nTsutomu Sonoda : Vocal, Chorus, Acoustic Guitar, Electric Guitar, Shaker, Guiro \nShoei Ikeda Saxophone, Synthesizer(Nord stage2), Bass Drum, Snare Drum \nRyota Takano: Bass Guitar \n\n\"Something in morning rain\" \nTsutomu Sonoda : Vocal, Acoustic Guitar, Electric Guitar, Guiro, Shaker, Bongo, Triangle \nShoei Ikeda: Rhodes Piano MK2, Synthesizer(Nord stage2), Flute, Bass Drum \nRyota Takano: Bass Guitar, Djambe \n\n\"Rakusui\" \nTsutomu Sonoda : Acoustic Guitar \n\n\"Water Dreams\" \nTsutomu Sonoda : Vocal, Acoustic Guitar, Electric Guitar, Bass Drum, Snare \nShoei Ikeda: Synthesizer(Nord stage2), Saxophone \nRyota Takano: Sei water \n\n\"Pillow Song\" \nTsutomu Sonoda : Vocal, Acoustic Guitar, Electric Guitar, Guiro, Triangle, Sampring from Records Shoei Ikeda: Wurlitzer (Nord stage2), Electric Piano, Synthesizer(Nord stage2) \nRyota Takano: Bass Guitar \n\nAll Studio Microphone: AKG C414xls \nHandy Recorder for field recording : TASCAM DR-07 MK2 \nAll field recording by Ryota Takano \nAll Guitar Amplifier : Fender Twin Reverb '78 \nMicpreamp : TUBE-TECH MP-1A \nAudio Interface: AUDIENT iD4 mk2 \nDAW: Logic Pro X"


def case_maya396():
    """Credits Importer 3.96.0 (Z-SEI2, Z-AMP, Z-NORD; rules S149, S151, S152): maya ongaku on Bandcamp, as on the real pages.
    A) "Nothing Space Music" with the pages of its tracks, which have credits of their own (track 1: "… Ryota Takano：Sei water Whale D …",
       track 8: "… Ryota Takano：Sei"): nothing not recognized (until 3.95.0 "1: Ryota Takano: Sei water Whale D", "8: Ryota Takano: Sei") –
       "Sei water Whale D" asked: other instruments credited "sei water whale D" (single capitals kept since 3.153.0) · miscellaneous support.
    B) "Approach to Anima": "All Guitar Amplifier : Fender Twin Reverb '78" – effects of the one guitarist, Tsutomu Sonoda, credited "Fender
       Twin Reverb '78" (until 3.95.0 left out as equipment)."""
    return case_maya392(only396=True)


def case_maya392(only396=False):
    """Credits Importer 3.92.0 (collected items Z-FWC, Z-IMD, Z-TBL, Z-NCL, Z-GEAR, Z-LYR, Z-SPA, Z-WRAP, Z-ITY, Z-SEI; rules S144 – S149):
    the credits of two Bandcamp albums of maya ongaku (eight tracks each).
    A) "Nothing Space Music" – "Name：roles" with the Japanese colon, a block per track ("A1" / "”Vanishing Waves” (3:19)"): nothing not
       recognized; Tsutomu Sonoda: JUNO 6 a synthesizer credited "JUNO 6" on all eight, Multipoly on track 7 (two models), kick drum a
       bass drum credited "kick drum" (6), poetry spoken vocals (track 6), field recording (the broken line joined) on 3; Ryota Takano:
       TR 8S a drum machine, "Sei" other instruments credited "sei"; Shoei Ikeda: Guiro güiro; the place Nothing Space Studio, its area
       Shonan.
    B) "Approach to Anima" – titles in quotation marks: nothing not recognized, the equipment left out (6 lines); "Shoei ikeda" and the
       line without its colon are Shoei Ikeda (one entry); "Wurlitzer (Nord stage2)" a synthesizer credited "Wurlitzer (Nord stage2)",
       "Electric Organ(YAMAHA YC-45D)" an electric organ credited "YAMAHA YC-45D", "Saxophone Trio" a saxophone credited "saxophone
       trio", "Sampring from Records" a sampler credited "sampling from records"; "All field recording by Ryota Takano" on all tracks.
    C) Rules S144 – S149 off: (A) has lines not recognized again."""
    T1 = ['Vanishing Waves', 'Astral Echoes', 'Thinkingscape', 'Flowing', 'Hisoku Blue', 'In Nothing Space', 'You are Silence', 'Permanent Waves']
    T2 = ['Approach', 'Nuska', 'Description of a certain sound', 'Melting', 'Something in morning rain', 'Rakusui', 'Water Dreams', 'Pillow Song']
    INSTR = ['bass drum', 'djembe', 'caxixi', 'güiro', 'sleigh bells', 'China cymbal', 'flute', 'triangle', 'shaker', 'Rhodes piano', 'electric piano',
             'other instruments', 'sampler', 'snare drum', 'electric organ', 'bongos', 'vibraslap', 'flexatone', 'rain stick', 'whistle', 'drum machine',
             'clarinet', 'maracas', 'tanpura', 'esraj', 'upright piano', 'bass guitar']
    for k, n in enumerate(INSTR):
        H.attr(9600 + k, n, 14, 14)
    H.attr(9689, 'effects', 14, 14)
    H.attr(9690, 'spoken vocals', 3, 3)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.lt(9691, H.uid('1a1a1a1a', 9691), 'field recordist', 'artist', 'recording', ())
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.REC.extend(H.uid('bbbbbbbb', i) for i in range(5, 9))
    BAND = 'https://mayaongakuggb.bandcamp.com'
    ROWS = """[...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname').textContent.replace(/\\s+/g, ' ').trim(),
      [...g.querySelectorAll('tr.dci-row')].map(r => { const t = r.querySelector('[data-f=type]'); const p = r.querySelector('[data-f=primary]'); const c = r.querySelector('[data-f=role-credit]');
        return [(r.querySelector('.dci-drole') || { dataset: {} }).dataset.raw, t ? (t.selectedOptions[0] || {}).text : '', p ? p.value : '', c ? c.value : '',
          (r.querySelector('[data-tcount]') || { textContent: '' }).textContent.trim()]; })])"""
    results = []

    def run(text, titles, slug, off=False, pages=None):
        H.TITLES[:] = titles
        album = f'{BAND}/album/{slug}'
        H.BC_PAGES[album] = H.bc_page({'artist': 'maya ongaku', 'current': {'title': slug, 'credits': text, 'about': '', 'release_date': '01 Jan 2023 00:00:00 GMT'},
                                      'trackinfo': [{'track_num': i + 1, 'title': t, 'duration': 180.0, **({'title_link': f'/track/t{i + 1}'} if pages else {})}
                                                    for i, t in enumerate(titles)]}, band='maya ongaku')
        # ([Z-SEI2] 3.96.0) the pages of the tracks with their own credits, as on Bandcamp
        for i, t in enumerate(titles if pages else []):
            H.BC_PAGES[f'{BAND}/track/t{i + 1}'] = H.bc_page({'artist': 'maya ongaku', 'album_url': f'/album/{slug}',
                                                               'current': {'title': t, 'credits': pages.get(i + 1, ''), 'about': ''},
                                                               'trackinfo': [{'track_num': 1, 'title': t, 'duration': 180.0}]}, band='maya ongaku')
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
                H.ENTRIES_VIEW = 'legacy'
                b = p.chromium.launch(args=H.LAUNCH_ARGS)
                ctx = H.new_context(b)
                pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
                pg.on('dialog', lambda d: d.accept())
                if off:
                    pg.evaluate("localStorage.setItem('dci-rules-off', JSON.stringify(['S144', 'S145', 'S146', 'S147', 'S148', 'S149']))")
                pg.wait_for_selector('#dci-open', timeout=20000)
                H.open_dashboard(pg)
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
                H.wait_still(pg, "document.body.innerHTML", 10, 500)
                pg.evaluate("document.querySelectorAll('[data-act=row-open]').forEach(b => b.click())")
                H.wait_still(pg, "document.body.innerHTML", 10, 300)
                groups = {g[0]: g[1] for g in pg.evaluate(ROWS)}
                unrec = pg.evaluate("[...document.querySelectorAll('.dci-unrec li')].map(li => li.textContent)")
                ign = pg.evaluate("[...document.querySelectorAll('.dci-ignored li')].map(li => li.textContent.replace(/\\s+/g, ' '))")
                b.close()
                return groups, unrec, ign, errs
        finally:
            H.ws_release = orig_ws

    def row(groups, who, raw):
        for name, rows in groups.items():
            if who in name:
                for r in rows:
                    if r[0] == raw:
                        return r[1:]
        return None

    if only396:
        PAGE1 = 'Tsutomu Sonoda：Vocal, Acoustic Guitar, Synthesizer (JUNO 6), Kick Drum \n\nRyota Takano：Sei water Whale D \n\nShoei Ikeda：Upright Piano'
        PAGE8 = 'Tsutomu Sonoda：Vocal, Acoustic Guitar, Synthesizer (JUNO 6), Kick Drum \n\nRyota Takano：Sei'
        g, unrec, ign, errs = run(MAYA1, T1, 'nothing-space-music', pages={1: PAGE1, 8: PAGE8})
        whale = row(g, 'Ryota Takano', 'Sei water Whale D')
        print('A)', unrec, whale)
        results.append(unrec == [] and whale is not None and whale[:3] == ['instrument', 'other instruments', 'sei water whale D'] and not errs)
        g, unrec, ign, errs = run(MAYA2, T2, 'approach-to-anima')
        amp = row(g, 'Tsutomu Sonoda', "Fender Twin Reverb '78")
        print('B)', unrec, amp, [x for x in ign if 'Fender' in x])
        results.append(unrec == [] and amp == ['instrument', 'effects', "Fender Twin Reverb '78", '8 of 8 tracks'] and not [x for x in ign if 'Fender' in x] and not errs)
        print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
        return
    g, unrec, ign, errs = run(MAYA1, T1, 'nothing-space-music')
    a = [row(g, 'Tsutomu Sonoda', 'JUNO 6'), row(g, 'Tsutomu Sonoda', 'Multipoly'), row(g, 'Tsutomu Sonoda', 'Kick Drum'), row(g, 'Tsutomu Sonoda', 'Spoken Vocals [Poetry]'),
         row(g, 'Tsutomu Sonoda', 'Field Recording'), row(g, 'Ryota Takano', 'TR 8S'), row(g, 'Ryota Takano', 'Sei'), row(g, 'Shoei Ikeda', 'Guiro')]
    place = [n for n in g if 'Nothing Space Studio' in n]
    print('A)', unrec, a, place)
    # ([Z-NORD] 3.96.0) the model written the usual way: "Juno 6", "Nord Stage 2", "Yamaha YC-45D"; ([Z-AMP]) the amplifier an effect, no equipment
    results.append(unrec == [] and a == [['instrument', 'synthesizer', 'Juno 6', '8 of 8 tracks'], ['instrument', 'synthesizer', 'Multipoly', '1 of 8 tracks'],
                                         ['instrument', 'bass drum', 'kick drum', '6 of 8 tracks'], ['vocal', 'spoken vocals', 'poetry', '1 of 8 tracks'],
                                         ['field recordist', '', '', '3 of 8 tracks'], ['instrument', 'drum machine', 'TR 8S', '3 of 8 tracks'],
                                         ['instrument', 'other instruments', 'sei', '3 of 8 tracks'], ['instrument', 'güiro', 'guiro', '1 of 8 tracks']]
                   and len(place) == 1 and 'Shonan' in place[0] and not errs)
    g, unrec, ign, errs = run(MAYA2, T2, 'approach-to-anima')
    ikeda = [n for n in g if 'ikeda' in n.lower()]
    b = [row(g, 'Shoei Ikeda', 'Nord stage2 [Wurlitzer]'), row(g, 'Shoei Ikeda', 'YAMAHA YC-45D'), row(g, 'Shoei Ikeda', 'Saxophone Trio'),
         row(g, 'Tsutomu Sonoda', 'Sampling from Records'), row(g, 'Ryota Takano', 'Field Recordings By')]
    gear = [x for x in ign if 'equipment' in x]
    print('B)', unrec, ikeda, b, len(gear))
    results.append(unrec == [] and len(ikeda) == 1 and b == [['instrument', 'synthesizer', 'Wurlitzer (Nord Stage 2)', '1 of 8 tracks'],
                                                             ['instrument', 'electric organ', 'Yamaha YC-45D', '1 of 8 tracks'],
                                                             ['instrument', 'saxophone', 'saxophone trio', '1 of 8 tracks'],
                                                             ['instrument', 'sampler', 'sampling from records', '1 of 8 tracks'], ['field recordist', '', '', '8 of 8 tracks']]
                   and len(gear) == 5 and not errs)
    g, unrec, ign, errs = run(MAYA1, T1, 'nothing-space-music', off=True)
    print('C)', len(unrec))
    results.append(len(unrec) > 5 and not errs)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_bclbl3118():
    """Credits Importer 3.118.0 (collected item Z-BCLBL, rule S185), in Node: on a label's Bandcamp page (wewantsounds.bandcamp.com, the
    album of another artist) "© 2026 WEWANTSOUNDS" is linked to the page – MusicBrainz's label with that page is found by it; on the
    artist's own page, or with another name, it stays without a link."""
    import json
    import os
    import subprocess
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'mb-vibecode-credits-importer.user.js')
    node = r"""
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const bc = m.SOURCES.bandcamp;
const ctx = { isRole: () => false, isCompanyRole: (r) => /copyright|phonographic/i.test(r), resolveTracks: () => null, sig: () => 'x' };
const data = (artist, credits) => ({ artist, current: { credits }, trackinfo: [{ track_num: 1, title: 'A' }] });
const links = (artist, pageName, credits) => bc.toRelease(data(artist, credits), 'https://wewantsounds.bandcamp.com/album/a', [], ctx, { pageName })
  .companies.map((c) => [c.who.name, c.who.id || '', (c.who.links || [])[0] || '']);
console.log(JSON.stringify({ label: links('Don Cherry', 'Wewantsounds', '℗ 2026 James Quinlan © 2026 WEWANTSOUNDS'),
  own: links('Wewantsounds', 'Wewantsounds', '© 2026 Other Label'), other: links('Don Cherry', 'Wewantsounds', '© 2026 Sony Music') }));
"""
    out = json.loads(subprocess.run(['node', '-e', node, script], capture_output=True, text=True, check=True).stdout)
    print('  ', out)
    page = 'https://wewantsounds.bandcamp.com/'
    ok = out['label'] == [['James Quinlan', '', ''], ['WEWANTSOUNDS', page, page]] and out['own'] == [['Other Label', '', '']] and out['other'] == [['Sony Music', '', '']]
    print('Ergebnis:', 'OK' if ok else 'FEHLER', [ok])


def case_artlbc3100():
    """Credits Importer 3.100.0 (collected item Z-ARTL, rule S159; the example of the collected item: "Artwork: Cyclical Dreams" on
    cyclicaldreams.bandcamp.com): an album on a label's Bandcamp page credits that label for the artwork – the entry is the label,
    linked to MusicBrainz's label with that page at once ("Linked as the label: the album is on its Bandcamp page “Cyclical
    Dreams”"), its row label–release "artwork"; "Artwork: Kara Rusch" stays an artist."""
    import copy
    YUN = H.uid('dddddddd', 62)
    LABEL = H.uid('eeeeeeee', 62)
    PAGE = 'https://cyclicaldreams.bandcamp.com/'
    ALBUM = PAGE + 'album/inner-space'
    lts0, linked0, ac0 = copy.deepcopy(H.LTS), copy.deepcopy(H.LINKED.get('link_type')), list(H.RELEASE_AC)
    H.lt(993, H.uid('1aaa0000', 993), 'artwork', 'artist', 'release', (1,))
    H.lt(1170, H.uid('1aaa0000', 1170), 'artwork', 'label', 'release', ())
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.RELEASE_AC[:] = [(YUN, 'Space Man', 'Space Man', '')]
    H.BC_PAGES[ALBUM] = H.bc_page({'artist': 'Space Man', 'current': {'title': 'Inner Space', 'credits': 'Artwork: Cyclical Dreams\nArtwork: Kara Rusch', 'about': '',
                                   'release_date': '01 Jan 2020 00:00:00 GMT'},
                                   'trackinfo': [{'track_num': i + 1, 'title': t, 'title_link': f'/track/song-{i + 1}', 'duration': 180.0} for i, t in enumerate(H.TITLES)]},
                                  band='Cyclical Dreams')
    for i, t in enumerate(H.TITLES):
        H.BC_PAGES[f'{PAGE}track/song-{i + 1}'] = H.bc_page({'current': {'title': t, 'credits': ''}}, band='Cyclical Dreams')
    orig_ws, orig_url = H.ws_release, H.ws_url

    def ws(full=False):
        d = orig_ws(full)
        d['relations'] = [{'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}}]
        for m in d['media']:
            m['format'] = 'Digital Media'
        return d

    def ws_url(query):
        if PAGE in [x for x in __import__('urllib.parse').parse.parse_qs(query).get('resource', [])]:
            return {'urls': [{'resource': PAGE, 'relations': [{'target-type': 'label', 'label': {'id': LABEL, 'name': 'Cyclical Dreams', 'disambiguation': ''}}]}]}
        return orig_url(query)
    H.ws_release, H.ws_url = ws, ws_url
    ENT = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      if (!g) return null; const n = g.querySelector('[data-el=artl]'); const l = g.querySelector('.dci-gmatch a[href*="/label/"]');
      return { kind: [...g.classList].find(c => c.startsWith('dci-kind-')), link: l ? l.getAttribute('href') : '', note: n ? n.textContent.replace(/\\s+/g, ' ').trim() : '',
        types: [...g.querySelectorAll('tr.dci-row [data-f=type]')].map(t => (t.selectedOptions[0] || {}).text || '') }; }"""
    results = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
            H.settle(pg, 1000)
            cd, kr = pg.evaluate(ENT, 'Cyclical Dreams'), pg.evaluate(ENT, 'Kara Rusch')
            print('A)', cd, kr)
            results.append(bool(cd) and cd['kind'] == 'dci-kind-label' and cd['link'] == f'/label/{LABEL}'
                           and cd['note'].startswith('Linked as the label: the album is on its Bandcamp page “Cyclical Dreams”.') and cd['types'] == ['artwork']
                           and bool(kr) and kr['kind'] == 'dci-kind-artist' and kr['note'] == '')
            print('Fehler:', errs)
            results.append(not errs)
            b.close()
    finally:
        H.ws_release, H.ws_url = orig_ws, orig_url
        H.LTS.clear()
        H.LTS.update(lts0)
        H.LINKED['link_type'] = linked0
        H.RELEASE_AC[:] = ac0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_twice3134():
    """Credits Importer 3.134.0 (collected item Z-DGEXCL; S054 for every source): Bandcamp's credits "Produced by Anna Neu" and its about text
    "Producer: Anna Neu" – one row (nothing twice; until 3.133.0 two), both lines its sources (the companion marks both)."""
    PAGE = 'https://twiceband.bandcamp.com/'
    ALBUM = PAGE + 'album/twice'
    TITLES = ['One', 'Two', 'Three', 'Four']
    H.TITLES[:] = TITLES
    H.BC_PAGES[ALBUM] = H.bc_page({'artist': 'Twice Band', 'current': {'title': 'Twice', 'credits': 'Produced by Anna Neu\nBob Roe – drums',
                                                                       'about': 'Producer: Anna Neu', 'release_date': '17 Jun 2022 00:00:00 GMT'},
                                   'trackinfo': [{'track_num': i + 1, 'title': t, 'duration': 300.0} for i, t in enumerate(TITLES)]})
    orig_ws = H.ws_release

    def ws(full=False):
        d = orig_ws(full)
        d['relations'] = [{'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}}]
        for m in d['media']:
            m['format'] = 'Digital Media'
        return d
    H.ws_release = ws
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
        H.settle(pg, 1500)
        rows = pg.evaluate("""(() => { const g = [...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === 'Anna Neu');
          return g ? [...g.querySelectorAll('tr.dci-row')].map(r => r.querySelector('.dci-drole').dataset.raw.trim()) : null; })()""")
        log = pg.evaluate("[...document.querySelectorAll('#dci-log li')].map(li => li.textContent).filter(t => /two lines of the texts/.test(t))")
        print('A) Anna Neu:', rows, '| Log:', log)
        results.append(rows is not None and len(rows) == 1 and bool(log) and 'joined in one row' in log[0])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    H.ws_release = orig_ws
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_memberinst3141():
    """Credits Importer 3.141.0 (collected item Z-MEMBERINST, rule S239; answers of 2026-11-13 10:36, 10:57): "Create artist" fills in "member of
    band" with the instruments.
    A) A band of the release with its members in one line – "Tarbaby: Orrin Evans (piano), Nasheet Waits (drums), Zed Newman (percussion)":
       each member's instrument, no entry "Tarbaby", nothing not recognized; Zed Newman's "Create artist" with "member of band" to Tarbaby and
       percussion; Orrin Evans (a member in MusicBrainz) nothing.
    B) "Tarbaby (Zed Newman – percussion, Nasheet Waits – drums)": the same.
    C) A group of the text linked only later: "The Quartet are" above its members, "Mixed by The Quartet" – two artists of that name in
       MusicBrainz, the entry not linked (Bandcamp: offered by name); chosen by hand: its members checked then ("Zed Newman" offered "member of
       The Quartet")."""
    import urllib.parse
    PAGE = 'https://tarbaby.bandcamp.com/'
    ALBUM = PAGE + 'album/members'
    TITLES = ['One', 'Two', 'Three', 'Four']
    H.TITLES[:] = TITLES
    TB = H.uid('dddddddd', 3600)
    QA, QB = H.uid('dddddddd', 3610), H.uid('dddddddd', 3611)
    who = {n: H.uid('dddddddd', 3601 + k) for k, n in enumerate(['Orrin Evans', 'Nasheet Waits'])}
    H.attr(9311, 'percussion', 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.BAND_MEMBERS[TB] = [who['Orrin Evans']]
    H.BAND_MEMBERS[QA] = [who['Orrin Evans']]
    orig_ws = H.ws_release

    def ws(full=False):
        d = orig_ws(full)
        d['relations'] = [{'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}}]
        for m in d['media']:
            m['format'] = 'Digital Media'
        return d
    H.ws_release = ws
    sec = lambda name: f"[...document.querySelectorAll('section.dci-group')].find(g => g.querySelector('.dci-gname strong').textContent.trim() === {json.dumps(name)})"

    def page(credits):
        H.BC_PAGES[ALBUM] = H.bc_page({'artist': 'Tarbaby', 'current': {'title': 'Members', 'credits': credits, 'about': '', 'release_date': '17 Jun 2022 00:00:00 GMT'},
                                       'trackinfo': [{'track_num': i + 1, 'title': t, 'duration': 300.0} for i, t in enumerate(TITLES)]})

    def run(credits, group, later=False):
        page(credits)
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
            if later:
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /The Quartet/.test(li.textContent) && /not/i.test(li.textContent))", 40)
                before = pg.evaluate(f"(() => {{ const g = {sec('Zed Newman')}; return !!(g && g.querySelector('[data-el=memberof]')); }})()")
                css = "section.dci-group:has(.dci-gname strong:text-is('The Quartet'))"
                nb = pg.locator(f'{css} [data-act=name-use][data-mbid="{QA}"]')
                if nb.count():
                    nb.first.click()
                else:
                    pg.locator(f'{css} [data-f=artist-pick]').select_option(QA)
                try:
                    H.wait_for(pg, f"(() => {{ const g = {sec('Zed Newman')}; return !!(g && g.querySelector('[data-el=memberof]')); }})()", 30)
                except Exception:  # noqa: BLE001 – said below
                    print('Protokoll:', pg.evaluate("[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9)).slice(-25)"))
            else:
                H.wait_for(pg, f"[...document.querySelectorAll('.dci-msg')].some(m => /{group}/.test(m.textContent))", 30)
                before = None
            H.settle(pg, 800)
            names = pg.evaluate("[...document.querySelectorAll('section.dci-group .dci-gname strong')].map(s => s.textContent.trim())")
            unrec = pg.evaluate("[...document.querySelectorAll('.dci-unrec li')].map(l => l.textContent.trim())")
            roles = pg.evaluate("""[...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(),
              [...g.querySelectorAll('tr.dci-row .dci-drole')].map(x => x.dataset.raw)])""")
            mo = {n: pg.evaluate(f"(() => {{ const g = {sec(n)}; const e = g && g.querySelector('[data-el=memberof]'); return e ? e.textContent.trim() : null; }})()") for n in ('Orrin Evans', 'Zed Newman')}
            pg.evaluate(f"{sec('Zed Newman')}.querySelector('[data-act=artist-create]').click()")
            pg.wait_for_selector('[data-el=sub]:not([hidden])', timeout=20000)
            q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(pg.evaluate("document.querySelector('[data-el=sub-frame]').src")).query))
            b.close()
            return names, unrec, roles, mo, {k: v for k, v in q.items() if k.startswith('rels.')}, before, errs

    results = []
    H.RELEASE_AC[:] = [(TB, 'Tarbaby', 'Tarbaby', '')]
    H.MB_SEARCH['artist'] = [{'id': g, 'name': n, 'disambiguation': '', 'score': 100} for n, g in [('Tarbaby', TB), *who.items()]]
    for run_, credits in (('A', 'Tarbaby: Orrin Evans (piano), Nasheet Waits (drums), Zed Newman (percussion)'),
                          ('B', 'Tarbaby (Zed Newman – percussion, Nasheet Waits – drums)')):
        names, unrec, roles, mo, rels, _, errs = run(credits, 'Tarbaby')
        print(f'{run_})', names, '| nicht erkannt:', unrec, '|', roles, '|', mo, '|', rels)
        results.append(not unrec and 'Tarbaby' not in names and ['Zed Newman', ['Percussion']] in roles and ['Nasheet Waits', ['Drums']] in roles
                       and mo['Zed Newman'] and mo['Orrin Evans'] is None and rels.get('rels.0.target') == TB and rels.get('rels.0.type') == '103'
                       and rels.get('rels.0.attributes.0.type') == '9311' and not errs)
    # C) a group linked later
    H.RELEASE_AC[:] = []
    H.MB_SEARCH['artist'] = [{'id': QA, 'name': 'The Quartet', 'disambiguation': 'jazz', 'score': 100}, {'id': QB, 'name': 'The Quartet', 'disambiguation': 'pop', 'score': 100},
                             *[{'id': g, 'name': n, 'disambiguation': '', 'score': 100} for n, g in who.items()]]
    names, unrec, roles, mo, rels, before, errs = run('The Quartet are\n\nOrrin Evans piano\nZed Newman percussion\n\nMixed by The Quartet', 'Quartet', later=True)
    print('C) vorher:', before, '| nachher:', mo, '|', rels)
    results.append(before is False and mo['Zed Newman'] and rels.get('rels.0.target') == QA and rels.get('rels.0.attributes.0.type') == '9311' and not errs)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_pkg3157():
    """Credits Importer 3.157.0 (collected items Z-BCPKGDESC, Z-SHOPPROSE, Z-TRACKNONUM, Z-NOTABSRC): a Bandcamp album with the text of its CD edition.
    A) The edition's text is read with the credits: "Bass Man – electric bass" there, "bass" in the credits – one row, electric bass (the more
       precise); "Drum Guy – drums" in both – one row; "Keys Guy – piano" only there – a row; "All songs by Test Band, all rights reserved" –
       no entry "All Rights Reserved". Above the entries: "Read too: the text of the Bandcamp edition “Compact Disc (CD)” – 1 new · 1 the same …
       · 1 more precise …".
    B) Its shop lines ("Ships within …", "Includes unlimited streaming …", "Compact Disc (CD) + Digital Album") left out as "shop", named with
       the edition; nothing "not recognized".
    C) Its track list without numbers below "A" and "B" ("Song One 3:00") compared with MusicBrainz: it fits.
    D) (Z-NOTABSRC) Without a tab of the companion: "Script Companion: no Bandcamp tab"."""
    ALBUM = 'https://testband.bandcamp.com/album/pkg'
    PKG = ('A\nSong One 3:00\nSong Two 3:00\nB\nSong Three 3:00\nSong Four 3:00\n\nBass Man – electric bass\nDrum Guy – drums\nKeys Guy – piano\n\n'
           'Ships within Germany and the UK only.\nIncludes unlimited streaming via the free Bandcamp app, plus high-quality download in MP3, FLAC and more.\n'
           'Compact Disc (CD) + Digital Album')
    H.BC_PAGES[ALBUM] = H.bc_page({'artist': 'Test Band', 'current': {
        'title': 'Pkg', 'credits': 'Bass Man – bass\nDrum Guy – drums\nAll songs by Test Band, all rights reserved', 'about': ''},
        'packages': [{'type_name': 'Compact Disc (CD)', 'title': 'Limited Edition Compact Disc', 'description': PKG}],
        'trackinfo': [{'track_num': i + 1, 'title': t} for i, t in enumerate(H.TITLES)]})
    orig_ws = H.ws_release

    def ws(full=False):
        d = orig_ws(full)
        d['relations'] = [{'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}}]
        for m in d['media']:
            m['format'] = 'CD'
            for t in m['tracks']:
                t['length'] = 180000
        return d
    H.ws_release = ws
    GROUPS = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(),
      [...g.querySelectorAll('tr.dci-row .dci-drole')].map(x => x.dataset.raw)])))()"""
    results = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=True, gm_xhr=True)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            pg.click('#dci-open')
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            g = pg.evaluate(GROUPS)
            hint = pg.evaluate("((document.querySelector('[data-el=label-hint]') || {}).textContent || '').replace(/\\s+/g, ' ')")
            unrec = pg.evaluate("[...document.querySelectorAll('.dci-unrec li')].map(li => li.textContent)")
            ign = pg.evaluate("[...document.querySelectorAll('.dci-ignored li')].map(li => li.textContent.replace(/\\s+/g, ' ').slice(0, 260))")
            chk = pg.evaluate("((document.querySelector('[data-el=scan-check]') || {}).textContent || '')")
            print('A)', g, '\n   Hinweis:', hint)
            results.append(g.get('Bass Man') == ['electric bass'] and g.get('Drum Guy') == ['drums'] and g.get('Keys Guy') == ['piano']
                           and not any('rights reserved' in k.lower() for k in g)
                           and 'the text of the Bandcamp edition “Compact Disc (CD)” – 1 new · 1 the same as in the credits (one entry) · 1 more precise there (taken)' in hint)
            print('B) ausgelassen:', ign, '| nicht erkannt:', unrec)
            results.append(unrec == [] and sum(1 for x in ign if ('edition “Compact Disc (CD)”' in x) and 'shop' in x) >= 3)
            print('C)', chk)
            results.append(chk.startswith('The track list of the text fits'))
            st = pg.evaluate("[...document.querySelectorAll('[data-el=sync-notab]')].map(x => x.textContent).join(' | ')")
            print('D)', st)
            results.append(bool(st) and all(x == 'Script Companion: no Bandcamp tab' for x in st.split(' | ')))
            print('Fehler:', errs)
            results.append(not errs)
            b.close()
    finally:
        H.ws_release = orig_ws
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_pkg3161():
    """Credits Importer 3.161.0 (collected items Z-LEADMARK, Z-VINYLONLY; rules S292, S293): a Bandcamp album with a vinyl and a cassette edition
    (as noproblematapes.bandcamp.com/album/inner-harassment). The vinyl's text: "⊛ Orange / Black Splatter Vinyl LP", "⊛ Design by Gendema",
    "⊛ Mastered for vinyl by Reversed Reference", "⊛ Estimated shipping: February 2027", "⊛ Exclusive EU distribution via Hiraeth Records:",
    "⊛ Photos by Photo Guy"; the cassette's: "Orange cassette with full-color J-card", "Design by Gendema", "In stock and shipping now."
    A) The release Digital Media: Gendema – design, no role credit "⊛"; Reversed Reference (mastering for vinyl) and Hiraeth Records (the vinyl's
       distributor) left out and listed so ("medium") – (3.271.0, S707) held on Skip with "Take", "＋ To the dashboard" in the list; the shop lines left out as "shop"; nothing "not recognized"; no date "2027-02" offered;
       Photo Guy held on Skip – "Named only in the text of the edition “Vinyl LP” …" with "Take", a suggestion (may), not a question (must);
       "Take" puts the photographs on the release.
    B) The release 12" Vinyl: Reversed Reference mastering, Hiraeth Records distributed, Photo Guy's photographs at once (nothing held).
    C) The credits of the album name the distributor too ("Distributed by Hiraeth Records"): for the digital release as well.
    D) S292 off: the sign is back in the role ("⊛ Design By")."""
    ALBUM = 'https://testband.bandcamp.com/album/pkg61'
    VINYL = ('⊛ Orange / Black Splatter Vinyl LP\n⊛ Design by Gendema\n⊛ Mastered for vinyl by Reversed Reference\n⊛ Estimated shipping: February 2027\n'
             '⊛ Exclusive EU distribution via Hiraeth Records:\n⊛ Photos by Photo Guy')
    TAPE = 'Orange cassette with full-color J-card\nDesign by Gendema\nIn stock and shipping now.'

    def page(credits):
        H.BC_PAGES[ALBUM] = H.bc_page({'artist': 'Test Band', 'current': {'title': 'Pkg61', 'credits': credits, 'about': ''},
            'packages': [{'type_name': 'Vinyl LP', 'title': 'Orange / Black Splatter Vinyl LP', 'description': VINYL},
                         {'type_name': 'Cassette', 'title': 'Cassette', 'description': TAPE}],
            'trackinfo': [{'track_num': i + 1, 'title': t} for i, t in enumerate(H.TITLES)]})
    orig_ws = H.ws_release
    fmt = {'v': 'Digital Media'}

    def ws(full=False):
        d = orig_ws(full)
        d['relations'] = [{'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}}]
        for m in d['media']:
            m['format'] = fmt['v']
        return d
    H.ws_release = ws
    GROUPS = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(),
      [...g.querySelectorAll('tr.dci-row')].map(r => [(r.querySelector('.dci-drole') || { dataset: {} }).dataset.raw || (r.querySelector('.dci-drole') || {}).textContent || '',
        (r.querySelector('[data-act=level][aria-pressed=true]') || { dataset: {} }).dataset.level || ''])])))()"""
    results = []

    def run(pg):
        pg.wait_for_selector('#dci-open', timeout=20000)
        pg.click('#dci-open')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
        H.wait_still(pg, "document.body.innerHTML", 10, 300)
        return (pg.evaluate(GROUPS), pg.evaluate("[...document.querySelectorAll('.dci-unrec li')].map(li => li.textContent)"),
                pg.evaluate("[...document.querySelectorAll('.dci-ignored li')].map(li => li.textContent.replace(/\\s+/g, ' ').slice(0, 160))"))
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            H.ENTRIES_VIEW = 'legacy'
            # A) digital
            page('Bass Man – bass')
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
            pg.on('dialog', lambda d: d.accept())
            g, unrec, ign = run(pg)
            dates = pg.evaluate("[...document.querySelectorAll('#dci-overlay .dci-date-chip, #dci-overlay .dci-datechip-text')].map(x => x.textContent.replace(/\\s+/g, ' ').trim())")
            note = pg.evaluate("""(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Photo Guy');
              const n = g && g.querySelector('[data-el=uncr]'); return n ? [n.textContent.replace(/\\s+/g, ' ').trim(), n.dataset.pkg || ''] : null; })()""")
            foot = pg.evaluate("[...document.querySelectorAll('#dci-overlay [data-yell]')].map(x => [x.dataset.yell, x.textContent.replace(/\\s+/g, ' ').trim()])")
            yell = pg.evaluate("(() => { const d = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Photo Guy'); const y = d && d.querySelector('.dci-yell-dot'); return y ? y.className : ''; })()")
            print('A)', g, '\n   nicht erkannt:', unrec, '\n   ausgelassen:', ign, '\n   Daten:', dates, '\n   Photo Guy:', note, yell, foot[:4])
            # ((3.271.0, S707) the lines of the vinyl's text are held on Skip with "Take", no longer dropped)
            ok_a = (g.get('Gendema') == [['Design By', 'release']] and g.get('Reversed Reference') == [['Mastering [vinyl]', 'skip']]
                    and g.get('Hiraeth Records') == [['Distributed By', 'skip']] and unrec == []
                    and sum(1 for x in ign if 'shop' in x) >= 4 and sum(1 for x in ign if 'Reversed Reference' in x or 'Hiraeth' in x) >= 2
                    and not any('2027' in d for d in dates)
                    and g.get('Photo Guy') and g['Photo Guy'][0][1] == 'skip' and bool(note) and 'Only the text of the edition “Vinyl LP” names this' in note[0] and note[1] == '1'
                    and 'dci-yell-dot-can' in yell and 'dci-yell-dot-must' not in yell)
            results.append(bool(ok_a))
            pg.evaluate("""(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Photo Guy');
              g.querySelector('[data-act=uncr-take]').click(); })()""")
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            g2 = pg.evaluate(GROUPS)
            print('   Take:', g2.get('Photo Guy'))
            results.append(bool(g2.get('Photo Guy')) and g2['Photo Guy'][0][1] == 'release')
            errs_a = list(errs)
            ctx.close()
            # B) vinyl
            fmt['v'] = '12" Vinyl'
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
            pg.on('dialog', lambda d: d.accept())
            g, unrec, ign = run(pg)
            print('B)', g, '| nicht erkannt:', unrec)
            results.append(bool(g.get('Reversed Reference')) and g['Reversed Reference'][0][1] != 'skip' and bool(g.get('Hiraeth Records'))
                           and bool(g.get('Photo Guy')) and g['Photo Guy'][0][1] == 'release' and unrec == [])
            errs_b = list(errs)
            ctx.close()
            # C) digital, the distributor in the album's credits too
            fmt['v'] = 'Digital Media'
            page('Bass Man – bass\nDistributed by Hiraeth Records')
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
            pg.on('dialog', lambda d: d.accept())
            g, unrec, ign = run(pg)
            print('C)', g.get('Hiraeth Records'), '| Reversed Reference:', g.get('Reversed Reference'))
            results.append(bool(g.get('Hiraeth Records')) and g['Hiraeth Records'][0][1] != 'skip' and g.get('Reversed Reference', [['', '']])[0][1] == 'skip')
            errs_c = list(errs)
            ctx.close()
            # D) S292 off
            page('Bass Man – bass')
            ctx = H.new_context(b)
            ctx.add_init_script("if (location.host === 'musicbrainz.org') localStorage.setItem('dci-rules-off', JSON.stringify(['D023', 'S046', 'D026', 'S114', 'S155', 'S160', 'S292']))")
            pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
            pg.on('dialog', lambda d: d.accept())
            g, unrec, ign = run(pg)
            print('D)', g.get('Gendema'), unrec[:3])
            results.append(any('⊛' in r[0] for r in (g.get('Gendema') or [])) or any('⊛' in u for u in unrec))
            print('Fehler:', errs_a, errs_b, errs_c, errs)
            results.append(not (errs_a or errs_b or errs_c or errs))
            b.close()
    finally:
        H.ws_release = orig_ws
        H.BC_PAGES.pop(ALBUM, None)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_about3163():
    """Credits Importer 3.163.0 (proposal F-BCABOUT, rule S295): Bandcamp takes a series and a live recording named in "about" or in the text
    of an edition like those of the credits field (they were taken from the credits field only).
    A) "about": "Jazz Masters Series No. 12" – the series is on the dashboard.
    B) The cassette's text: "“Song Two” live at Café Oto, 12 May 2019" – the live recording is offered above the entries.
    C) S295 off: neither."""
    ALBUM = 'https://testband.bandcamp.com/album/about63'
    H.BC_PAGES[ALBUM] = H.bc_page({'artist': 'Test Band', 'current': {'title': 'About63', 'credits': 'Produced by Jane Roe', 'about': 'Jazz Masters Series No. 12'},
        'packages': [{'type_name': 'Cassette', 'title': 'Cassette', 'description': '“Song Two” live at Café Oto, 12 May 2019'}],
        'trackinfo': [{'track_num': i + 1, 'title': t} for i, t in enumerate(H.TITLES)]})
    orig_ws = H.ws_release

    def ws(full=False):
        d = orig_ws(full)
        d['relations'] = [{'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}}]
        return d
    H.ws_release = ws
    SEEN = """(() => ({ series: /Jazz Masters Series/.test(document.querySelector('#dci-overlay').textContent), live: !!document.querySelector('#dci-overlay [data-act=live-take]') }))()"""
    results = []

    def run(pg):
        pg.wait_for_selector('#dci-open', timeout=20000)
        pg.click('#dci-open')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
        H.wait_still(pg, "document.body.innerHTML", 10, 300)
        return pg.evaluate(SEEN)
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            for off in (False, True):
                ctx = H.new_context(b)
                if off:
                    ctx.add_init_script("if (location.host === 'musicbrainz.org') localStorage.setItem('dci-rules-off', JSON.stringify(['S295']));")
                pg, errs = H.open_mb_edit(ctx, companion=False)
                got = run(pg)
                print('C)' if off else 'A) B)', got, '| Fehler:', errs)
                results.append((not got['series'] and not got['live']) if off else (got['series'] and got['live']))
                results.append(not errs)
                ctx.close()
            b.close()
    finally:
        H.ws_release = orig_ws
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_what3194():
    """Credits Importer 3.194.0 (collected items Z-BCWHAT, Z-SHOPMORE; rules S345, S349): a Bandcamp album whose vinyl edition repeats the
    credits of "about" (highestprimzahlonmars, WHAT???).
    A) "Arun Kumar: guitars" read (guitar); "Recorded and mixed by Frank Diedrich November 2024 - June 2025" read (recording and mix).
    B) Frank Diedrich: "bass and fx" (vinyl) – "bass and synth" (about): bass one entry; synth and fx (effects) suggestions, held on Skip; the
       hint above the entries names the difference.
    C) "2 x 12" Vinyl", "For international orders:", "Label:" with the website, "Some rights reserved …" left out; nothing "not recognized"."""
    ALBUM = 'https://testband.bandcamp.com/album/what'
    BODY = ('Arun Kumar: guitars\nUli "Hank" Wagner: guitars\nFrank Diedrich: bass and {x}\nGerd Böhme: drums\n\n\n'
            'Recorded and mixed by Frank Diedrich November 2024 - June 2025\nMastered by Chris Crescendo\nCover artwork: Meike Kolor\nCover design: Frank Diedrich\n\n'
            'Label:\nwww.clostridiumrecords.com')
    PKG = ('2 x 12" Vinyl\nRecord/Vinyl + Digital Album\n\nSHIPPING: GERMANY ONLY!\nFor international orders:\nwww.clostridiumrecords.com\n\n' + BODY.format(x='fx')
           + '\n\nIncludes unlimited streaming of WHAT??? via the free Bandcamp app, plus high-quality download in MP3, FLAC and more.\nDownload available in 16-bit/44.1kHz.')
    H.BC_PAGES[ALBUM] = H.bc_page({'artist': 'Test Band', 'current': {
        'title': 'What', 'credits': '', 'about': BODY.format(x='synth') + '\n\nSome rights reserved. Please refer to individual track pages for license info.'},
        'packages': [{'type_name': 'Vinyl LP', 'title': '2 x 12" Vinyl', 'description': PKG}],
        'trackinfo': [{'track_num': i + 1, 'title': t} for i, t in enumerate(H.TITLES)]})
    orig_ws = H.ws_release

    def ws(full=False):
        d = orig_ws(full)
        d['relations'] = [{'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}}]
        for m in d['media']:
            m['format'] = 'Vinyl'
        return d
    H.ws_release = ws
    ROWS = """(() => [...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(),
      [...g.querySelectorAll('tr.dci-row')].map(r => [((r.querySelector('.dci-drole') || {}).dataset || {}).raw || '', ((r.querySelector('[data-act=level][aria-pressed=true]') || {}).dataset || {}).level || (r.textContent.includes('Skipped') ? 'skip' : '')])]))()"""
    results = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=True, gm_xhr=True)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            pg.click('#dci-open')
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            g = dict((k, v) for k, v in pg.evaluate(ROWS))
            hint = pg.evaluate("((document.querySelector('[data-el=label-hint]') || {}).textContent || '').replace(/\\s+/g, ' ')")
            unrec = pg.evaluate("[...document.querySelectorAll('.dci-unrec li')].map(li => li.textContent)")
            ign = pg.evaluate("[...document.querySelectorAll('.dci-ignored li')].map(li => li.textContent.replace(/\\s+/g, ' ').slice(0, 120))")
            uncr = pg.evaluate("[...document.querySelectorAll('[data-el=uncr]')].map(x => x.textContent.replace(/\\s+/g, ' ').slice(0, 200))")
            print('A/B)', g, '\n   Hinweis:', hint, '\n   Vorschläge:', uncr)
            fd = dict(g.get('Frank Diedrich') or [])
            results.append(any('guitar' in r for r, _ in g.get('Arun Kumar') or []) and any('guitar' in r for r, _ in g.get('Uli "Hank" Wagner') or g.get('Uli “Hank” Wagner') or [])
                           and any(r.lower().startswith('recorded') for r in fd) and any(r.lower().startswith('mixed') for r in fd))
            results.append('bass' in fd and fd.get('bass') != 'skip' and any('synth' in r for r in fd) and any(r == 'fx' or 'effects' in r for r in fd)
                           and all(v == 'skip' for r, v in fd.items() if 'synth' in r or r == 'fx' or 'effects' in r)
                           and 'Frank Diedrich: “bass, synth” (about) – “bass, fx” (Vinyl LP)' in hint)
            print('C) ausgelassen:', ign, '| nicht erkannt:', unrec)
            results.append(not unrec and any('2 x 12' in x for x in ign) and any('international orders' in x for x in ign)
                           and any('Label:' in x and 'website' in x for x in ign) and uncr and uncr[0].startswith('Two texts of the page differ here'))
            print('Fehler:', errs)
            results.append(not errs)
            b.close()
    finally:
        H.ws_release = orig_ws
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_scope3197():
    """Credits Importer 3.197.0 (collected items Z-PARTSCOPE, Z-COMMISSIONPROSE; rule S361): a Bandcamp album whose credits say "Most of the
    songs were mixed by John Smith." and "Jane Doe: saxophone" – John Smith's mix held on Skip with the words ("The text says part of the album
    only (“Most of the songs”)"), "Take" takes it; Jane Doe's saxophone staged as usual."""
    ALBUM = 'https://testband.bandcamp.com/album/scope'
    H.BC_PAGES[ALBUM] = H.bc_page({'artist': 'Test Band', 'current': {
        'title': 'Scope', 'credits': 'Jane Doe: saxophone\nMost of the songs were mixed by John Smith.', 'about': ''},
        'trackinfo': [{'track_num': i + 1, 'title': t} for i, t in enumerate(H.TITLES)]})
    orig_ws = H.ws_release

    def ws(full=False):
        d = orig_ws(full)
        d['relations'] = [{'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}}]
        return d
    H.ws_release = ws
    ROWS = """(() => [...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(),
      [...g.querySelectorAll('tr.dci-row')].map(r => [((r.querySelector('.dci-drole') || {}).dataset || {}).raw || '', ((r.querySelector('[data-act=level][aria-pressed=true]') || {}).dataset || {}).level || (r.textContent.includes('Skipped') ? 'skip' : '')])]))()"""
    results = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=True, gm_xhr=True)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            pg.click('#dci-open')
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            g = dict((k, v) for k, v in pg.evaluate(ROWS))
            uncr = pg.evaluate("[...document.querySelectorAll('[data-el=uncr]')].map(x => x.textContent.replace(/\\s+/g, ' ').slice(0, 200))")
            print('A)', g, '\n   ', uncr, errs)
            js = dict(g.get('John Smith') or [])
            jd = dict(g.get('Jane Doe') or [])
            results.append(js and all(v == 'skip' for v in js.values()) and any('The text says this is for part of the album only (“Most of the songs”)' in x for x in uncr)
                           and jd and all(v != 'skip' for v in jd.values()) and not errs)
            b.close()
    finally:
        H.ws_release = orig_ws
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_titleinfo3217():
    """Credits Importer 3.217.0 (collected item Z-TITLEINFO, rules S450 – S452): a digital release, Bandcamp its source; the album credits
    "Barry Guy – double bass", "Ramón López – drums"; the titles of the tracks name the lineup: "Album 1: Improv 1 (Lopez dr// Guy, db)",
    "Improv 2 Guy db // Mazur, el-b", the others none.
    A) Ramón López drums and Barry Guy double bass on track 1, Barry Guy also on track 2 (from the titles); "Mazur" has no entry – said,
       none made; a message says the credits came from the titles and that the quick switch turns it off.
    B) The quick switch "Read from titles" (S450) off: Ramón López's drums on all tracks as the album credits say, nothing from titles."""
    ALBUM = 'https://titleband.bandcamp.com/album/improv'
    titles = ['Album 1: Improv 1 (Lopez dr// Guy, db)', 'Improv 2 Guy db // Mazur, el-b', 'Song Three', 'Song Four']
    H.BC_PAGES[ALBUM] = H.bc_page({'artist': 'Test Band', 'current': {'title': 'Testalbum', 'credits': 'Barry Guy – double bass (3, 4)\nRamón López – drums (3)', 'about': ''},
                                   'trackinfo': [{'track_num': i + 1, 'title': t, 'duration': 180.0} for i, t in enumerate(titles)]})
    orig_ws = H.ws_release
    main0 = H.MAIN
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)

    def ws():
        d = orig_ws()
        d['relations'].append({'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}})
        for m in d['media']:
            m['format'] = 'Digital Media'
        return d
    H.ws_release = ws
    ROWS = """() => window.__S.rows.map(r => [(window.__S.artists.get(r.artistKey) || {}).name, r.primaryText || (r.types || [])[0], [...r.tracks].sort().join(',')])"""

    def run(p, off=()):
        H.RULES_OFF = list(off)
        H.ENTRIES_VIEW = 'legacy'
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        rows = pg.evaluate(ROWS)
        msgs = pg.evaluate("[...document.querySelectorAll('.dci-msg')].map(m => m.textContent)")
        b.close()
        return rows, msgs, errs
    results = []
    try:
        with sync_playwright() as p:
            rows, msgs, errs = run(p)
            print('A)', rows, msgs, errs)
            results.append(['Ramón López', 'drums', '0,2'] in rows or (any(r[0] == 'Ramón López' and '0' in r[2].split(',') for r in rows)))
            results.append(any(r[0] == 'Barry Guy' and set(r[2].split(',')) >= {'0', '1'} for r in rows) and 'Mazur' not in {r[0] for r in rows})
            results.append(any('titles of the tracks' in m and 'Read from titles' in m for m in msgs) and any('Mazur' in m for m in msgs) and not errs)
            rows2, msgs2, errs2 = run(p, off=['S450'])
            print('B)', rows2, msgs2)
            results.append(not any(r[0] == 'Ramón López' and '0' in r[2].split(',') for r in rows2) and not any('titles of the tracks' in m for m in msgs2) and not errs2)
    finally:
        H.ws_release = orig_ws
        H.MAIN = main0
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_grossmann3219():
    """Credits Importer 3.219.0 (collected items Z-BCGROSSMANN, Z-BCTRACKSRC, Z-BCSHOPLINE, Z-DIRECTOR; rules S460 – S465): a digital release,
    Bandcamp its source – Muriel Grossmann "First Meditations on John Coltrane", shortened: the album credits (Personnel with "Abel Boquera -
    Hammond B3 Organ", "Production", "Lacquer Cut by … at … (vinyl)", catalogue numbers, "Barry Guy – bass, director"), the text of the
    edition "Vinyl LP" (shop lines); track pages 1 – 4: "Uros Stamenkovic - Drums" on all, "Radomir Milojkovic - Guitar" on 1 and 2,
    "Radomir Milojkovic - Guitar" written "Radomir Miljokovic" on 3 (two letters swapped: a typo), "Jane Doe - Hammond B3 Organ"
    on 2 and "Jane Doe - Hamond B3 Organ" on 4 (one letter), "Some prose nobody reads" on 1, 2 and 3.
    A) None of the album's lines is not recognized; Abel Boquera Hammond organ (role credit with B3); the vinyl lacquer cut left out (a
       digital release, S026; since 3.344.0 held on Skip with "＋ To the dashboard", S968); "director" conductor (no video).
    B) "Some prose nobody reads" once, with the Bandcamp symbol and the links 1, 2, 3 to the track pages; the shop lines of the edition left
       out as shop, with "edition “Vinyl LP”" before them.
    C) Jane Doe's role read as one ("Hamond B3 Organ" → "Hammond B3 Organ", one letter) on tracks 2 and 4; "Radomir Miljokovic" read as
       Radomir Milojkovic (tracks 1 – 3), the hint names it.
    D) The switches off (S461 – S465, S460): the lines not recognized again, "3: …" as before, director as video director."""
    ALBUM = 'https://grossmann.bandcamp.com/album/first-meditations'
    BAND = 'https://grossmann.bandcamp.com'
    H.attr(9311, 'organ', 14, 14)
    H.attr(9312, 'Hammond organ', 14, 9311)
    H.attr(9313, 'drums', 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    titles = ['Song One', 'Song Two', 'Song Three', 'Song Four']
    credits = """Personnel
Muriel Grossmann - Guitar
Abel Boquera - Hammond B3 Organ
Barry Guy – bass, director

Production
Lacquer Cut by Jukka Sarapää at Timmion Cutting (vinyl)
Catalog Number: DR 42126 LP
Catalog Number: DR 21 CD"""
    pkg = [{'type_name': 'Vinyl LP', 'title': 'Vinyl LP', 'description': 'Catalogue number: DR 42126 LP\nTHIS IS A PRE-ORDER. Shipping in November\nREQUEST A SIGNATURE in a personal message if you like!\nA rare Not Two Records box-set available in very limited quantities.'}]
    H.BC_PAGES[ALBUM] = H.bc_page({'artist': 'Test Band', 'current': {'title': 'Testalbum', 'credits': credits, 'about': ''}, 'packages': pkg,
                                   'trackinfo': [{'track_num': i + 1, 'title': tt, 'title_link': f'/track/song-{i + 1}', 'duration': 180.0} for i, tt in enumerate(titles)]})
    tp = {1: 'Uros Stamenkovic - Drums\nRadomir Milojkovic - Guitar\nSome prose nobody reads',
          2: 'Uros Stamenkovic - Drums\nRadomir Milojkovic - Guitar\nJane Doe - Hammond B3 Organ\nSome prose nobody reads',
          3: 'Uros Stamenkovic - Drums\nRadomir Miljokovic - Guitar\nSome prose nobody reads',
          4: 'Uros Stamenkovic - Drums\nJane Doe - Hamond B3 Organ'}
    for i, tt in enumerate(titles):
        H.BC_PAGES[f'{BAND}/track/song-{i + 1}'] = H.bc_page({'current': {'title': tt, 'credits': tp[i + 1]}})
    orig_ws = H.ws_release
    main0 = H.MAIN
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)

    def ws():
        d = orig_ws()
        d['relations'].append({'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}})
        for m in d['media']:
            m['format'] = 'Digital Media'
        return d
    H.ws_release = ws
    ROWS = """() => window.__S.rows.map(r => [(window.__S.artists.get(r.artistKey) || {}).name, r.raw, (r.types || []).join('/'), r.primaryText || '', [...r.tracks].sort().join(',')])"""
    UNREC = """[...document.querySelectorAll('.dci-unrec li')].map(li => [li.textContent.replace(/\\s+/g, ' ').trim(), [...li.querySelectorAll('.dci-bcsrc a')].map(a => a.textContent.trim())])"""
    IGN = """[...document.querySelectorAll('.dci-ignored li:not(.dci-ign-group)')].map(li => li.textContent.replace(/\\s+/g, ' ').trim())"""

    def run(p, off=()):
        H.RULES_OFF = list(off)
        H.ENTRIES_VIEW = 'legacy'
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        try:
            H.open_dashboard(pg)
        except Exception:
            print('   Fehler beim Öffnen:', errs, pg.evaluate("[...document.querySelectorAll('#dci-log li')].map(li => li.textContent).slice(-15)"))
            raise
        try:
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
        except Exception:
            print('   Log:', pg.evaluate("[...document.querySelectorAll('#dci-log li')].map(li => li.textContent).slice(-12)"), errs)
            raise
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        pg.evaluate("document.querySelectorAll('details.dci-unrec, details.dci-ignored').forEach(d => d.open = true)")
        rows = pg.evaluate(ROWS)
        unrec = pg.evaluate(UNREC)
        ign = pg.evaluate(IGN)
        hint = pg.evaluate("(document.querySelector('[data-el=label-hint]') || {}).textContent || ''")
        b.close()
        return rows, unrec, ign, hint, errs
    results = []
    try:
        with sync_playwright() as p:
            rows, unrec, ign, hint, errs = run(p)
            for r in rows:
                print('   Zeile:', r)
            print('A) nicht erkannt:', unrec)
            print('   ausgelassen:', ign)
            print('   Hinweis:', hint)
            ab = [r for r in rows if r[0] == 'Abel Boquera']
            bg = [r for r in rows if r[0] == 'Barry Guy']
            results.append(not any(any(k in u[0] for k in ('Hammond', 'Production', 'Lacquer', 'Catalog', 'director')) for u in unrec)
                           and bool(ab) and ab[0][3] in ('Hammond organ', 'organ') and ab[0][1] == 'Hammond B3 Organ' and any('conductor' in r[2] for r in bg) and not any('video' in r[2] for r in bg)
                           and any('Lacquer Cut by Jukka' in x and 'To the dashboard' in x for x in ign))  # ([F-MEDIUMTAKE] 3.344.0, S968: held, not dropped)
            prose = [u for u in unrec if 'Some prose' in u[0]]
            shop = [x for x in ign if 'PRE-ORDER' in x or 'SIGNATURE' in x or 'rare Not Two' in x]
            print('B)', prose, shop)
            results.append(len(prose) == 1 and prose[0][1] == ['1', '2', '3'] and len(shop) == 3 and all('edition “Vinyl LP”' in x for x in shop))
            jd = [r for r in rows if r[0] == 'Jane Doe']
            print('C)', jd, [r for r in rows if r[0].startswith('Radomir')])
            results.append(len(jd) == 1 and jd[0][4] == '1,3' and jd[0][1] == 'Hammond B3 Organ' and any(r[0] == 'Radomir Milojkovic' and r[4] == '0,1,2' for r in rows)
                           and not any(r[0] == 'Radomir Miljokovic' for r in rows) and '“Radomir Miljokovic” → “Radomir Milojkovic”' in hint)
            results.append(not errs)
            rows2, unrec2, ign2, hint2, errs2 = run(p, off=['S460', 'S461', 'S462', 'S463', 'S464', 'S465', 'S719'])  # ([3.273.0] S719: Hammond too)
            print('D)', unrec2, [r for r in rows2 if r[0] == 'Barry Guy'])
            results.append(any('Hammond' in u[0] for u in unrec2) and any(u[0].startswith('1: Some prose') for u in unrec2)
                           and any('video' in r[2] for r in rows2 if r[0] == 'Barry Guy') and not errs2)
    finally:
        H.ws_release = orig_ws
        H.MAIN = main0
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_lopez3220():
    """Credits Importer 3.220.0 (collected item Z-LOPEZ, S469): Kraków 2018 (Bandcamp, shortened): the credits "Paul Lytton – percussion",
    "Ramón López – percussion", "Rafał Mazur – electric bass"; the track titles "Improv 1 (Lopez dr// Mazur, el-b)", "Improv 2 (Guy db //
    López, dr // Mazur, el-b)", "Improv 3 (Lytton, perc, cym // López, dr)", "Improv 4 (Lytton, perc, cym // López, dr)".
    A) Ramón López on tracks 1 and 2 ("Lopez" without its accent is he), no entry "Lopez" of its own; nothing missing.
    B) The titles give him drums on all of his tracks (his lineup row "percussion" is left out): his row still has the line of the
       credits (the place the companion marks).
    C) (3.220.0, S468) the question of lineup and track credits on Bandcamp: "Who plays on which tracks? (Bandcamp: lineup and track pages)".
    D) S469 and S476 off (as 3.219.0): his row has no line of the credits.
    E) (3.221.0, S476: drums and percussion do not exclude each other) his lineup row "percussion" stays on all four tracks, beside "Drums" of
       the titles."""
    for k, n in [(9321, 'percussion'), (9322, 'drums'), (9323, 'cymbal'), (9324, 'electric bass'), (9325, 'double bass')]:
        H.attr(k, n, 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    ALBUM = 'https://lopez.bandcamp.com/album/krakow'
    titles = ['Improv 1 (Lopez dr// Mazur, el-b)', 'Improv 2 (Guy db // López, dr // Mazur, el-b)', 'Improv 3 (Lytton, perc, cym // López, dr)', 'Improv 4 (Lytton, perc, cym // López, dr)']
    credits = "Barry Guy – bass\nPaul Lytton – percussion\nRamón López – percussion\nRafał Mazur – electric bass"
    H.BC_PAGES[ALBUM] = H.bc_page({'artist': 'Test Band', 'current': {'title': 'Testalbum', 'credits': credits, 'about': ''},
                                   'trackinfo': [{'track_num': i + 1, 'title': tt, 'duration': 180.0} for i, tt in enumerate(titles)]})
    orig_ws = H.ws_release
    main0 = H.MAIN
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)

    def ws():
        d = orig_ws()
        d['relations'].append({'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}})
        for m in d['media']:
            m['format'] = 'Digital Media'
        return d
    H.ws_release = ws
    ROWS = """() => window.__S.rows.map(r => [(window.__S.artists.get(r.artistKey) || {}).name, r.raw, [...r.tracks].sort().join(','), JSON.stringify([...(r.srcRefs || []), ...(r.dglRefs || [])]), r.level, r.id])"""
    results = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            rows = pg.evaluate(ROWS)
            logs = pg.evaluate("[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9)).filter(x => /title/i.test(x))")
            for r in rows:
                print('   Zeile:', r[:3], r[4:], (r[3] or '')[:160])
            print('   Log:', logs)
            rl = [r for r in rows if r[0] == 'Ramón López']
            print('A)', [r[:3] for r in rl])
            results.append(any('0' in r[2].split(',') and '1' in r[2].split(',') for r in rl) and not any(r[0] == 'Lopez' for r in rows) and not any('missing' in x.lower() or 'not found' in x.lower() for x in logs))
            refsB = [x for r in rl for x in json.loads(r[3] or '[]')]
            print('B)', [x.get('line') for x in refsB])
            results.append(any(x.get('line') == 'Ramón López – percussion' for x in refsB))
            print('E)', [r[:3] for r in rl])
            results.append(['Ramón López', 'percussion', '0,1,2,3'] in [r[:3] for r in rl] and ['Ramón López', 'Drums', '0,1,2,3'] in [r[:3] for r in rl])
            dgt = pg.evaluate("((document.querySelector('[data-el=dglineup] p strong') || {}).textContent || '')")
            print('C)', dgt)
            results.append(dgt == 'Who plays on which tracks? (Bandcamp: lineup and track pages)')
            results.append(not errs)
            b.close()
            # D) S469 and S476 off (as 3.219.0): the line lost with the row
            H.RULES_OFF = ['S469', 'S476']
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            refsD = [x for r in pg.evaluate(ROWS) if r[0] == 'Ramón López' for x in json.loads(r[3] or '[]')]
            print('D)', refsD)
            results.append(refsD == [] and not errs)
            b.close()
    finally:
        H.RULES_OFF = []
        H.ws_release = orig_ws
        H.MAIN = main0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_blueshroud3221():
    """Credits Importer 3.221.0 (collected items Z-COUNTRYTAIL, Z-SAXKIND, Z-NAMEONLY, Z-EDITIONSIZES; rules S472 – S475): the credits of a
    Bandcamp release (shortened from a real one) – "Barry Guy – bass and director ( GB )", "Savina Yannatou - voice (GR)", "Ben Dwyer – guitar
    ( IR )", "Percy Pursglove (UK)", "Torben Snekkestad – soprano sax / tenor ( NOR )", "Per Texas Johansson – tenor sax / clarinet ( S )",
    "Julius Gabriel - baritone sax / soprano ( D )", "Lucas Niggli – percussion (CH )"; its vinyl edition "100x Kallisto Edition (Half/Half
    Colored) + A3 Poster + 6x6cm Patch", "150x Exergy Edition (Ultra Clear)", "250x Solid Black Edition", "20x Testpress w/ Signed Cover".
    A) No line of them not recognized; no name or role with the country ("GB", "ESP" …).
    B) Torben Snekkestad soprano and tenor saxophone, Julius Gabriel baritone and soprano saxophone (no question "soprano?").
    C) Percy Pursglove a name of the lineup: asked (Q016; 3.255.0 – until 3.254.0 a performer).
    D) The four lines of the edition left out as "edition".
    E) The rules off (as 3.220.0): those lines not recognized again."""
    ALBUM = 'https://blueshroud.bandcamp.com/album/what-is-the-word'
    for k, n, parent in [(9331, 'saxophone', 14), (9332, 'soprano saxophone', 9331), (9333, 'tenor saxophone', 9331), (9334, 'baritone saxophone', 9331),
                         (9335, 'clarinet', 14), (9336, 'percussion', 14), (9337, 'guitar', 14)]:
        H.attr(k, n, 14, parent)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    credits = """Barry Guy – bass and director ( GB )
Savina Yannatou - voice (GR)
Ben Dwyer – guitar ( IR )
Percy Pursglove (UK)
Torben Snekkestad – soprano sax / tenor ( NOR )
Per Texas Johansson – tenor sax / clarinet ( S )
Julius Gabriel - baritone sax / soprano ( D )
Lucas Niggli – percussion (CH )"""
    pkg = [{'type_name': 'Vinyl LP', 'title': 'Vinyl LP', 'description': '100x Kallisto Edition (Half/Half Colored) + A3 Poster + 6x6cm Patch\n150x Exergy Edition (Ultra Clear)\n250x Solid Black Edition\n20x Testpress w/ Signed Cover'}]
    H.BC_PAGES[ALBUM] = H.bc_page({'artist': 'Test Band', 'current': {'title': 'Testalbum', 'credits': credits, 'about': ''}, 'packages': pkg,
                                   'trackinfo': [{'track_num': i + 1, 'title': tt, 'duration': 180.0} for i, tt in enumerate(['Song One', 'Song Two', 'Song Three', 'Song Four'])]})
    orig_ws = H.ws_release
    main0 = H.MAIN
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)

    def ws():
        d = orig_ws()
        d['relations'].append({'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}})
        for m in d['media']:
            m['format'] = 'Digital Media'
        return d
    H.ws_release = ws
    ROWS = """() => window.__S.rows.map(r => [(window.__S.artists.get(r.artistKey) || {}).name, r.raw, (r.types || []).join('/'), r.primaryText || ''])"""
    REL = """(() => { const r = window.__S.release || {}; return [r.unrecognized || [], (r.ignored || []).map(x => [x.text, x.why])]; })()"""

    def run(p, off=()):
        H.RULES_OFF = list(off)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        out = pg.evaluate(ROWS), pg.evaluate(REL), errs
        b.close()
        return out
    results = []
    try:
        with sync_playwright() as p:
            rows, (unrec, ign), errs = run(p)
            names = sorted({r[0] for r in rows if r[0]})
            print('A)', names, '| nicht erkannt:', unrec)
            results.append(not unrec and not any(re.search(r'\b(?:GB|GR|IR|NOR|ESP|CH|UK|D|S)\b', n + ' ' + r) for n, r, *_ in rows if n) and 'Percy Pursglove' in names and not errs)
            sax = [r for r in rows if r[0] in ('Torben Snekkestad', 'Julius Gabriel')]
            print('B)', sax)
            results.append(sorted(r[3] for r in sax if r[0] == 'Torben Snekkestad') == ['soprano saxophone', 'tenor saxophone']
                           and sorted(r[3] for r in sax if r[0] == 'Julius Gabriel') == ['baritone saxophone', 'soprano saxophone'])
            pp = [r for r in rows if r[0] == 'Percy Pursglove']
            print('C)', pp)
            # ([Z-ENSMEDIA] 3.255.0, S668: "lineup", asked – Q016; until 3.254.0 a performer)
            results.append(len(pp) == 1 and pp[0][1] == 'lineup' and pp[0][2] == '')
            ed = [t for t, why in ign if why == 'edition']
            print('D)', ign)
            results.append(len(ed) == 4)
            rows2, (unrec2, ign2), errs2 = run(p, off=['S472', 'S473', 'S474', 'S475'])
            print('E)', unrec2)
            results.append(len(unrec2) >= 8 and not errs2)
    finally:
        H.ws_release = orig_ws
        H.MAIN = main0
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


# [3.222.0] the texts of real releases (shortened where said) as the main source – a helper for the cases below
BC3222_ATTRS = ['guitar', 'bass guitar', 'drums (drum set)', 'synthesizer', 'piano', 'percussion', 'vocals', 'programming', 'darbuka', 'conga', 'timbales', 'cuatro',
                'lap steel guitar', 'keyboard', 'wurlitzer electric piano', 'backing vocals', 'bass', 'saxophone', 'flute', 'acoustic bass', 'bass clarinet', 'sampler',
                'drum machine', 'cymbal', 'voice']


def bc3222(p, album, credits, about='', titles=None, packages=None, media=None, media_format='Digital Media', off=(), init='', act=None, band='Test Band', page=None, extra=None):
    """Imports a Bandcamp album (main source) and gives its rows, the lines not recognized and left out, the date pool and the matrix."""
    for k, n in enumerate(BC3222_ATTRS):
        H.attr(9500 + k, n, 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    titles = titles or ['Song One', 'Song Two', 'Song Three', 'Song Four']
    rec0, titles0, media0, fmt0, main0, ws0 = list(H.REC), list(H.TITLES), H.MEDIA, H.MEDIA_FORMAT, H.MAIN, H.ws_release
    H.REC[:] = [H.uid('bbbbbbbb', i) for i in range(1, len(titles) + 1)]
    H.TITLES[:] = titles
    H.MEDIA = media
    H.MEDIA_FORMAT = media_format
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    # ((3.247.0) the band of the page and the name of its account – "zakè & bvdub" on the page of "zakè")
    H.BC_PAGES[album] = H.bc_page({'artist': band, 'current': {'title': 'Testalbum', 'credits': credits, 'about': about}, 'packages': packages or [],
                                   'trackinfo': [{'track_num': i + 1, 'title': t, 'duration': 300.0} for i, t in enumerate(titles)], **(extra or {})}, band=page)

    def ws(full=False):
        d = ws0(full)
        d['relations'] = [{'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': album}}]
        return d
    H.ws_release = ws
    H.RULES_OFF = list(off)
    try:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        if init:
            ctx.add_init_script(init)
        pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        out = {
            'rows': pg.evaluate("window.__S.rows.filter(r => r.level !== 'skip').map(r => [(window.__S.artists.get(r.artistKey) || {}).name, r.raw, (r.types || []).join('/'), r.level, [...r.tracks].sort((a, b) => a - b).map(i => i + 1).join(','), r.primaryText || '', r.roleCredit || r.credit || '', r.eventHint || ''])"),
            'unrec': pg.evaluate("(window.__S.release || {}).unrecognized || []"),
            'ign': pg.evaluate("((window.__S.release || {}).ignored || []).map(x => [x.text, x.why])"),
            'pool': pg.evaluate("window.__S.datePool.map(d => [d.begin ? [d.begin.year, d.begin.month, d.begin.day].join('-') : '', d.found || ''])"),
            'cells': pg.evaluate("((window.__S.dm || {}).cells || []).map(c => [c.col, ((window.__S.datePool.find(d => d.id === c.date) || {}).begin || {}), (c.tgs || []).map(id => [...(((window.__S.trackPool || []).find(g => g.id === id) || {}).tracks || [])].map(i => i + 1).sort((a, b) => a - b).join(','))])"),
            'insts': pg.evaluate("Object.fromEntries([...window.__S.artists.values()].map(a => [a.name, a.insts || '']))"),
            'hints': pg.evaluate("[...document.querySelectorAll('[data-el=event-hint]')].map(x => x.textContent.trim())"),
            'errs': errs,
        }
        # (3.240.0) what a case does in the dashboard afterwards (its result in out['act'])
        if act:
            out['act'] = act(pg)
            out['errs'] = errs
        b.close()
        return out
    finally:
        H.REC[:] = rec0
        H.TITLES[:] = titles0
        H.MEDIA, H.MEDIA_FORMAT, H.MAIN, H.ws_release = media0, fmt0, main0, ws0
        H.RULES_OFF = []


def _rows(o, name):
    return [r for r in o['rows'] if r[0] == name]


def case_rde3222():
    """Credits Importer 3.222.0 (collected items Z-RDE-*; rules S485, S486, S491 – S494): a live release of three CDs (10, 13, 9 tracks), its credits as
    Bandcamp has them – "Track 1-10 / CD1:", "Recordings from the Northern Excavation Tour 2025", "Track 1, 3-6 MS Stubnitz/Hamburg/Germany Oct 7", "and
    Ambientalika V/KIC/Zagreb/Croatia Apr 11, 2026", "Track 11-23 / CD2:" with "at The Alte Feuerwache Loschwitz, Dresden, Germany." and "August 2,
    2025.", "Track 24-32 / CD3:" with "Recording from Rituals Over Limburg III Festival" / "at Nieuwe Nor, Heerlen, The Netherlands." / "November 8,
    2025."; the about text names "2025" and "2026" without tracks.
    A) Each place on its tracks: MS Stubnitz 1, 3–6 (not medium 3 track 6), Voodoo Club 2, Slaughterhouse 7, Hus 7 8, Nirvana and KIC 9, Black Temple
       10, Alte Feuerwache Loschwitz 11–23, Nieuwe Nor 24–32; no line not recognized.
    B) The days in the matrix with their tracks (Oct 7 with the heading's year 2025 on 1, 3–6; Apr 11, 2026 on 9; Aug 2, 2025 on 11–23; Nov 8, 2025
       on 24–32); the years of the about text not placed.
    C) The events said at their places: Nieuwe Nor "Rituals Over Limburg III Festival", KIC "Ambientalika V".
    D) "Images from the work of Thomas Stothard and Gustave Doré": artwork on the release, credited "images"; the package and shop lines left out.
    E) The rules off (as 3.221.0): the lines of tracks not recognized again."""
    D = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'rde3222.json'), encoding='utf-8'))
    results = []
    with sync_playwright() as p:
        o = bc3222(p, D['url'], D['credits'], D['about'], D['titles'], media=[10, 13, 9], media_format='CD')
        places = {r[0]: r[4] for r in o['rows'] if r[1] == 'Recorded At'}
        print('A)', places, o['unrec'])
        results.append(places.get('MS Stubnitz') == '1,3,4,5,6' and places.get('Voodoo Club') == '2' and places.get('Slaughterhouse') == '7' and places.get('Hus 7') == '8'
                       and places.get('Nirvana') == '9' and places.get('KIC') == '9' and places.get('Black Temple') == '10'
                       and places.get('Alte Feuerwache Loschwitz') == ','.join(str(i) for i in range(11, 24)) and places.get('Nieuwe Nor') == ','.join(str(i) for i in range(24, 33))
                       and not o['unrec'] and not o['errs'])
        days = {f"{c[1].get('year')}-{c[1].get('month')}-{c[1].get('day')}": c[2] for c in o['cells'] if c[0] == 'performance'}
        print('B)', days)
        results.append(days.get('2025-10-7') == ['1,3,4,5,6'] and days.get('2026-4-11') == ['9'] and days.get('2025-8-2') == [','.join(str(i) for i in range(11, 24))]
                       and days.get('2025-11-8') == [','.join(str(i) for i in range(24, 33))] and not any(k.endswith('-None-None') for k in days))
        ev = {r[0]: r[7] for r in o['rows'] if r[7]}
        print('C)', ev, o['hints'][:2])
        results.append(ev == {'KIC': 'Ambientalika V', 'Nieuwe Nor': 'Rituals Over Limburg III Festival'} and len(o['hints']) >= 2)
        art = [r for r in o['rows'] if r[0] in ('Thomas Stothard', 'Gustave Doré')]
        whys = [w for _, w in o['ign']]
        print('D)', art, whys)
        results.append(len(art) == 2 and all(r[3] == 'release' and r[6] == 'images' for r in art) and whys.count('package') >= 1 and whys.count('shop') >= 1)
        o2 = bc3222(p, D['url'], D['credits'], D['about'], D['titles'], media=[10, 13, 9], media_format='CD', off=['S485', 'S486', 'S491', 'S492', 'S493', 'S494'])
        print('E)', len(o2['unrec']))
        results.append(len(o2['unrec']) >= 10 and not o2['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_lb3222():
    """Credits Importer 3.222.0 (collected items Z-LB-*; rules S479 – S485): the credits of a Bandcamp release of nine tracks – each track's title as a
    heading ("Hang Up (Pt 2) (*)"; the source's titles with "(feat. …)") above a line "Name (roles), Name (roles) …"; "Written by Serra Petale except,
    (*) written with Adrian Quesada and Sinkane, (**) …"; "Assisted by …" below "Engineered by …"; "Additional production by …"; "Recorded at 5db,
    London, Dooboire Studios, London and our collaborators studios around the world"; "(c) (p) 2026 GREAT! Records in association with !K7 Music".
    A) The players on their tracks: Serra Petale vocals 3, 5, 7, 9, guitar 1–8; Josefine Jonsson bass guitar 1–7; Agustina Ruiz piano 3, 4 and
       Wurlitzer 4; Merve Erdem vocals 2; Kit Martin additional programming and darbuka 2 (since 3.324.0, S907: "Additional Synthesizer Programming" a synthesizer
       credited "synthesizer programming", additional).
    B) "Conexiones": each player with their own instrument on track 8 (Joshua Camp keyboard, Oliver Conan cuatro, Neil Ochoa conga) – not "Drums".
    C) Writers: Serra Petale on all tracks; Adrian Quesada and Sinkane 1, Kit Sebastian 2, Ambrose Kenny-Smith 4, Simon Burke 6, Chicha Libre 8.
    D) Kostas Michaloudis and David Haynes assistant engineers; Alejandro Lovera additional producer on the recordings (as the producers); the places 5db
       and Dooboire Studios; ℗ and © GREAT! Records; "ALBUM CREDITS:", "All songs:", "Inquiries: …", the edition's lines left out.
    E) The rules off (as 3.221.0): the writer "Serra Petale except" again."""
    D = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'lb3222.json'), encoding='utf-8'))
    results = []
    with sync_playwright() as p:
        o = bc3222(p, D['url'], D['credits'], D['about'], D['titles'], packages=D['packages'])
        sp = {r[1]: r[4] for r in _rows(o, 'Serra Petale')}
        print('A)', sp, _rows(o, 'Josefine Jonsson')[:1], _rows(o, 'Agustina Ruiz'), _rows(o, 'Kit Martin'))
        results.append(sp.get('Vocals') == '3,5,7,9' and sp.get('Guitar') == '1,2,3,4,5,6,7,8' and {r[1]: r[4] for r in _rows(o, 'Josefine Jonsson')}.get('Bass Guitar') == '1,2,3,4,5,6,7'
                       and {r[1]: r[4] for r in _rows(o, 'Agustina Ruiz')} == {'Synthesizer': '1', 'Piano': '3,4', 'Wurly': '4'}
                       and {r[1]: r[4] for r in _rows(o, 'Merve Erdem')} == {'Vocals': '2'} and {r[1]: r[4] for r in _rows(o, 'Kit Martin')} == {'Additional Synthesizer Programming': '2', 'Darbuka': '2'}
                       and [r[5:7] for r in _rows(o, 'Kit Martin') if r[1] == 'Additional Synthesizer Programming'] == [['synthesizer', 'synthesizer programming']])
        cx = {n: [(r[5], r[4]) for r in _rows(o, n)] for n in ('Joshua Camp', 'Oliver Conan', 'Neil Ochoa')}
        print('B)', cx)
        results.append(cx['Joshua Camp'] == [('keyboard', '8')] and ('cuatro', '8') in cx['Oliver Conan'] and cx['Neil Ochoa'] == [('conga', '8')])
        wr = {r[0]: r[4] for r in o['rows'] if r[1] == 'Written By'}
        print('C)', wr)
        results.append(wr == {'Serra Petale': '1,2,3,4,5,6,7,8,9', 'Adrian Quesada': '1', 'Sinkane': '1', 'Kit Sebastian': '2', 'Ambrose Kenny-Smith': '4', 'Simon Burke': '6', 'Chicha Libre': '8'})
        asst = [r[1] for r in o['rows'] if r[0] in ('Kostas Michaloudis', 'David Haynes')]
        ap = [(r[1], r[3]) for r in _rows(o, 'Alejandro Lovera') if 'roduc' in r[1]]
        places = sorted(r[0] for r in o['rows'] if r[1] == 'Recorded At')
        pc = sorted(r[1] for r in _rows(o, 'GREAT! Records'))
        whys = {t: w for t, w in o['ign']}
        print('D)', asst, ap, places, pc, o['unrec'])
        results.append(asst == ['Assistant Engineer', 'Assistant Engineer'] and ap == [('Additional Producer', 'recording')] and places == ['5DB', 'Dooboire Studios']
                       and pc == ['Copyright (c)', 'Phonographic Copyright (p)'] and whys.get('ALBUM CREDITS:') == 'heading' and whys.get('All songs:') == 'heading'
                       and not [u for u in o['unrec'] if '→ ?' not in u] and not o['errs'])
        # F) (3.279.0; collected items F-VOICEWORD, F-TITLEMARKS; R137, S732) "Selina Josephs (Phone Call Voice)": spoken vocals credited "phone call
        # voice" on track 8 – the line is no longer listed as not recognized; "El Pençe (**)" with its cedilla as a sign of its own: that track's heading
        sj = [(r[5], r[4]) for r in _rows(o, 'Selina Josephs')]
        import unicodedata
        o3 = bc3222(p, D['url'], D['credits'].replace('El Pençe (**)', unicodedata.normalize('NFD', 'El Pençe (**)')), D['about'], D['titles'], packages=D['packages'])
        o4 = bc3222(p, D['url'], D['credits'].replace('El Pençe (**)', unicodedata.normalize('NFD', 'El Pençe (**)')), D['about'], D['titles'], packages=D['packages'], off=['S732'])
        print('F)', sj, o['unrec'], '| Zeichen getrennt:', o3['unrec'], {r[1]: r[4] for r in _rows(o3, 'Merve Erdem')}, '| S732 aus:', [u[:12] for u in o4['unrec']])
        results.append(sj == [('spoken vocals', '8')] and o['unrec'] == [] and o3['unrec'] == [] and {r[1]: r[4] for r in _rows(o3, 'Merve Erdem')} == {'Vocals': '2'}
                       and any(unicodedata.normalize('NFC', u).startswith('El Pençe') for u in o4['unrec']))
        o2 = bc3222(p, D['url'], D['credits'], D['about'], D['titles'], packages=D['packages'], off=['S479', 'S480', 'S481', 'S482', 'S483', 'S484', 'S485'])
        print('E)', [r[0] for r in o2['rows'] if r[1] == 'Written By'])
        results.append('Serra Petale except' in [r[0] for r in o2['rows'] if r[1] == 'Written By'] and not o2['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_iz3222():
    """Credits Importer 3.222.0 (collected items Z-IZ-*; rules S484 – S489): the credits of a Bandcamp vinyl release – "Richard Maye - beats on MPC
    3000", "Composition by Richard Maye and Devin Brahja Waldman" (the release's artists named "Richard Maye & Devin Brahja Waldman"), "Lacquered for
    vinyl by Phil Rodriguez at Elysian Masters", "Woodblock printing album artwork by RYOCK"; its edition "Released by RR GEMS Records ℗ ©", "Jackets
    made in Estonia".
    A) Richard Maye: a sampler credited "MPC 3000" (no "beats"); both composers apart.
    B) Phil Rodriguez lacquer cut, Elysian Masters lacquer cut at; RYOCK artwork credited "woodblock printing".
    C) ℗ and © RR GEMS Records; "Jackets made in Estonia" left out; "Pressed by Les Disques Garcia, France": no entry "France" (S495); nothing not
       recognized.
    D) The rules off (as 3.221.0): "Richard Maye - beats" again."""
    D = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'iz3222.json'), encoding='utf-8'))
    results = []
    ac0 = list(H.RELEASE_AC)
    H.RELEASE_AC[:] = [(H.uid('dddddddd', 3801), 'Richard Maye', 'Richard Maye', ' & '), (H.uid('dddddddd', 3802), 'Devin Brahja Waldman', 'Devin Brahja Waldman', '')]
    try:
        with sync_playwright() as p:
            o = bc3222(p, D['url'], D['credits'], D['about'], packages=D['packages'], media_format='12" Vinyl')
            rm = _rows(o, 'Richard Maye')
            comp = sorted(r[0] for r in o['rows'] if r[1] == 'Composition By')
            print('A)', rm, comp)
            results.append(any(r[5] == 'sampler' and r[6] == 'MPC 3000' for r in rm) and comp == ['Devin Brahja Waldman', 'Richard Maye'] and not any(r[0].endswith('- beats') for r in o['rows']))
            lc = [(r[0], r[1]) for r in o['rows'] if 'acquer' in r[1]]
            ry = [(r[1], r[6]) for r in o['rows'] if r[0] in ('RYOCK', 'Ryock')]
            print('B)', lc, ry)
            results.append(('Phil Rodriguez', 'Lacquer cut By') in lc and any(n == 'Elysian Masters' for n, _ in lc) and any(c == 'woodblock printing' for _, c in ry))
            pc = sorted(r[1] for r in _rows(o, 'RR GEMS Records'))
            whys = {t: w for t, w in o['ign']}
            print('C)', pc, [t for t in whys if 'Jackets' in t], o['unrec'], sorted({r[0] for r in o['rows']}))
            results.append(pc == ['Copyright (c)', 'Phonographic Copyright (p)'] and any('Jackets made in Estonia' in t and w == 'package' for t, w in whys.items()) and not o['unrec'] and not o['errs']
                           and 'France' not in {r[0] for r in o['rows']} and 'Les Disques Garcia' in {r[0] for r in o['rows']})
            o2 = bc3222(p, D['url'], D['credits'], D['about'], packages=D['packages'], media_format='12" Vinyl', off=['S484', 'S485', 'S486', 'S487', 'S488', 'S489', 'S495'])
            print('D)', sorted({r[0] for r in o2['rows']})[:6])
            results.append(any(r[0] == 'Richard Maye - beats' for r in o2['rows']) and not o2['errs'])
    finally:
        H.RELEASE_AC[:] = ac0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_percdrums3222():
    """Credits Importer 3.222.0 (collected item Z-PERCDRUMS; rule S490): the quick switch "Instruments → release level" (S339) on; "Anna Bell – drums,
    percussion" (only such a pair), "Carl Dee – drums, percussion, vocals" (another role too), "Dora Eck – percussion, conga".
    A) Anna Bell and Dora Eck keep their instruments on the tracks (not put on the release); Carl Dee is put on the release as before.
    B) S490 off (as 3.221.0): all three on the release."""
    credits = "Anna Bell – drums, percussion\nCarl Dee – drums, percussion, vocals\nDora Eck – percussion, congas"
    # (3.225.0: S537 keeps vocals beside one instrument – or beside such a pair – on the tracks too: off here, Carl Dee shows S490 alone)
    init = "localStorage.setItem('dci-rules-off', JSON.stringify(['+S339', 'S537']));"
    results = []
    with sync_playwright() as p:
        o = bc3222(p, 'https://percdrums.bandcamp.com/album/test', credits, init=init)
        ins = {k: o['insts'].get(k) for k in ('Anna Bell', 'Carl Dee', 'Dora Eck')}
        print('A)', ins, o['errs'])
        results.append(ins == {'Anna Bell': '', 'Carl Dee': 'release', 'Dora Eck': ''} and not o['errs'])
        init2 = "localStorage.setItem('dci-rules-off', JSON.stringify(['+S339', 'S490']));"
        o2 = bc3222(p, 'https://percdrums.bandcamp.com/album/test', credits, init=init2)
        ins2 = {k: o2['insts'].get(k) for k in ('Anna Bell', 'Carl Dee', 'Dora Eck')}
        print('B)', ins2)
        results.append(ins2 == {'Anna Bell': 'release', 'Carl Dee': 'release', 'Dora Eck': 'release'})
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)




def case_lj3223():
    """Credits Importer 3.223.0 (collected items Z-LJ-*, Z-CAPSPROMO; rules S499 – S506): the back cover of a split LP (text from smoke/data/lj3223.json):
    "CENTRALSTÖDET" above "ULRIK LINDBLOM: electric guitar" …, its tracks "01 I E (10:07)" … each with "LINDBLOM/JOHANSSON/HUTTUNEN/FRIDLUND ©2016
    CENTRALSTÖDET" below, "Improvised and recorded by Centralstödet at Musikens Hus in Gothenburg" / "Sweden during the summer of 2016 and mixed by Daniel
    Johansson."; "THE MYRRORS" above its lineup and "01 KHALIVERA (6:29)" (track 4) with "MUSIC COMPOSED BY NIK RAYNE ©2016 SKY LANTERN MUSIC", "02 NIGHT
    FLOWER CODEX (12:36)*", "Recorded and produced by Nik Rayne August 2016 at Eastland Studios" / "in Tucson, Arizona …", "* BE GLAD FOR THE SONG HAS NO
    ENDING"; then "BOTH SIDES MASTERED BY CHRIS HARDMAN IN MANCHESTER", "ALBUM DESIGN & ARTWORK BY NIK RAYNE", "LJUDKAMRATER IS A CARDINAL FUZZ (CF068) AND
    SKY LANTERN RECORDS (SLR204) CO-PRODUCTION".
    A) Split (S499): Ulrik Lindblom's guitar on tracks 1–3, Kellen Fortier's bass on 4–5; the headings left out as headings of a group.
    B) Composers (S501, S502): the four surnames and Centralstödet compose 1–3, Nik Rayne 4–5, Sky Lantern Music publishes 4–5.
    C) Sentences (S504, S505): Centralstödet recorded 1–3 at Musikens Hus, Daniel Johansson mixed 1–3; no person "August"; Nik Rayne recorded and produced 4–5.
    D) Capitals (S503): Chris Hardman masters the release, Manchester its area (mastered in); "* BE GLAD …" a footnote (S500), the co-production about the
       labels (S506); nothing not recognized but the viola of a test without it.
    E) The rules off: the lineup on all five tracks (as 3.222.0; "August" a person then – since 3.359.0 the date is read by S349)."""
    D = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'lj3223.json'), encoding='utf-8'))
    results = []
    with sync_playwright() as p:
        H.attr(9590, 'viola', 14, 14)
        o = bc3222(p, D['url'], D['credits'], D['about'], titles=D['titles'], media_format='12" Vinyl')
        tr = lambda n, role: [r[4] for r in _rows(o, n) if r[1] == role]
        whys = {t: w for t, w in o['ign']}
        print('A)', tr('Ulrik Lindblom', 'electric guitar'), tr('Kellen Fortier', 'bass'), whys.get('CENTRALSTÖDET'), whys.get('THE MYRRORS'))
        results.append(tr('Ulrik Lindblom', 'electric guitar') == ['1,2,3'] and tr('Kellen Fortier', 'bass') == ['4,5'] and whys.get('CENTRALSTÖDET') == 'groupHeading' and whys.get('THE MYRRORS') == 'groupHeading')
        comp = sorted((r[0], r[4]) for r in o['rows'] if r[1] == 'Composed By')
        pub = [(r[0], r[4]) for r in o['rows'] if r[1] == 'Published By']
        print('B)', comp, pub)
        results.append(comp == [('Centralstödet', '1,2,3'), ('Daniel Johansson', '1,2,3'), ('Jonas Fridlund', '1,2,3'), ('Joni Huttunen', '1,2,3'), ('Nik Rayne', '4,5'), ('Ulrik Lindblom', '1,2,3')]
                       and pub == [('Sky Lantern Music', '4,5')])
        rec = sorted((r[0], r[1], r[4]) for r in o['rows'] if r[1] in ('Recorded By', 'Mixed By', 'Produced By', 'Recorded At'))
        print('C)', rec)
        results.append(rec == [('Centralstödet', 'Recorded By', '1,2,3'), ('Daniel Johansson', 'Mixed By', '1,2,3'), ('Eastland Studios', 'Recorded At', '4,5'), ('Musikens Hus', 'Recorded At', '1,2,3'),
                               ('Nik Rayne', 'Produced By', '4,5'), ('Nik Rayne', 'Recorded By', '4,5')] and not _rows(o, 'August'))
        ma = [(r[0], r[1], r[3]) for r in o['rows'] if r[1].startswith('Mastered')]
        print('D)', ma, o['unrec'], [w for t, w in o['ign'] if 'GLAD' in t or 'CO-PRODUCTION' in t])
        results.append(('Chris Hardman', 'Mastered By [Both sides]', 'release') in ma and ('Manchester', 'Mastered In', 'release') in ma and not o['unrec']
                       and [w for t, w in o['ign'] if 'GLAD' in t or 'CO-PRODUCTION' in t] == ['labelInfo', 'footnote'] and not o['errs'])
        o2 = bc3222(p, D['url'], D['credits'], D['about'], titles=D['titles'], media_format='12" Vinyl', off=['S499', 'S500', 'S501', 'S502', 'S503', 'S504', 'S505', 'S506', 'S533'])  # (3.225.0: S533 finds the sections without the headings too)
        print('E)', [r[4] for r in _rows(o2, 'Ulrik Lindblom')][:1], bool(_rows(o2, 'August')))
        results.append([r[4] for r in _rows(o2, 'Ulrik Lindblom')][:1] == ['1,2,3,4,5'] and not o2['errs'])  # (3.359.0: "Nik Rayne August 2016" – no person "August" without S505 either)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_lv3240():
    """Credits Importer 3.240.0 (collected items Z-INSTSSECTION, Z-EVLEVELMENU; rules S598 – S600): the split LP of lj3223 (smoke/data/lj3223.json), the
    entries as a matrix by event.
    A) S600: Nik Rayne's instruments come from the lineup of his section (tracks 4–5) – "⑃ on the release" is offered; on the release: the
       instruments on the release level, the automatic row on the recordings of tracks 4–5 only.
    B) S598: a role of an event has ▾ (hidden until hovered, between its name and ↗): "Level of “producer”" – Recording ✓ now (disabled), Release
       (a new event), Work grey (not for producer), Skip; Release puts the producer alone on the release level (the recording engineer stays).
    C) S599: ⚙ Appearance → Entries → "Level of an event: menu" (dci-ev-level-menu): the level button of an event opens a menu ("Level of these n
       roles", the current level ✓ now); Release moves the event's rows; Esc closes it.
    D) The three rules off: nothing offered for Nik Rayne, no ▾ at the chips, the level button clicks through."""
    D = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'lj3223.json'), encoding='utf-8'))
    ROWS = """(name) => window.__S.rows.filter(r => (window.__S.artists.get(r.artistKey) || {}).name === name && r.level !== 'skip')
      .map(r => [r.raw || '', r.level, [...r.tracks].sort((a, b) => a - b).map(i => i + 1).join(','), !!r.instsAuto])"""
    SEC = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name); return g ? g.dataset.group : ''; }"""

    def act(pg):
        res = {}
        key = pg.evaluate(SEC, 'Nik Rayne')
        sec = f'section[data-group="{key}"]'
        res['offer'] = pg.locator(f'{sec} [data-act=insts-set][data-insts=release]').count()
        res['lv'] = pg.locator(f'{sec} .dci-em-chiplv').count()
        # C) the level of the producer's event as a menu
        evbtn = pg.locator(f'{sec} .dci-em-cl:has(.dci-em-chipname:text-matches("^producer")) [data-act=em-evlevel-menu]')
        res['evmenu'] = pg.locator(f'{sec} [data-act=em-evlevel-menu]').count()
        if evbtn.count():
            evbtn.first.click(); H.settle(pg, 300)
            res['evitems'] = pg.evaluate("""(sel) => { const m = document.querySelector(sel + ' .dci-em-evlvmenu'); return m ? [m.querySelector('.dci-em-lvhead').textContent,
              [...m.querySelectorAll('.dci-em-lvopt')].map(b => [b.dataset.to, b.disabled, (b.querySelector('small') || { textContent: '' }).textContent]),
              document.activeElement && document.activeElement.dataset.to] : null; }""", sec)
            pg.keyboard.press('Escape'); H.settle(pg, 300)
            res['esc'] = [pg.locator(f'{sec} .dci-em-evlvmenu').count(), pg.evaluate("document.activeElement && document.activeElement.dataset.act")]
            evbtn.first.click(); H.settle(pg, 300)
            pg.click(f'{sec} .dci-em-evlvmenu [data-act=em-evlevel-pick][data-to=release]'); H.settle(pg, 500)
            res['evafter'] = pg.evaluate(ROWS, 'Nik Rayne')
            return res
        if pg.locator(f'{sec} [data-act=em-evlevel-next]').count():
            res['cycle'] = True
        # B) one role's level at its chip
        if res['lv']:
            chip = pg.locator(f'{sec} .dci-em-chip:has(.dci-em-chipname:text-matches("^producer"))').first
            btn = chip.locator('.dci-em-chiplv')
            res['hidden'] = btn.evaluate("b => getComputedStyle(b).visibility")
            chip.hover(); H.settle(pg, 150)
            res['shown'] = btn.evaluate("b => getComputedStyle(b).visibility")
            res['order'] = chip.evaluate("c => [...c.children].map(x => x.className.split(' ')[0])")
            btn.click(); H.settle(pg, 300)
            res['menu'] = pg.evaluate("""(sel) => { const m = document.querySelector(sel + ' .dci-em-lvmenu'); return m ? { head: m.querySelector('.dci-em-lvhead').textContent,
              items: [...m.querySelectorAll('.dci-em-lvopt')].map(b => [b.dataset.to, b.disabled, (b.querySelector('small') || { textContent: '' }).textContent]) } : null; }""", sec)
            pg.click(f'{sec} .dci-em-lvmenu [data-act=em-chiplevel][data-to=release]'); H.settle(pg, 500)
            res['after'] = pg.evaluate(ROWS, 'Nik Rayne')
        # A) on the release
        if res['offer']:
            pg.locator(f'{sec} [data-act=insts-set][data-insts=release]').first.click(); H.settle(pg, 500)
            res['insts'] = pg.evaluate(ROWS, 'Nik Rayne')
        return res

    results = []
    view0 = H.ENTRIES_VIEW
    H.ENTRIES_VIEW = 'matrix'
    try:
        with sync_playwright() as p:
            H.attr(9590, 'viola', 14, 14)
            compact = "localStorage.setItem('dci-view', JSON.stringify('compact'));"
            init = compact + "if (localStorage.getItem('dci-ev-level-menu') === null) localStorage.setItem('dci-ev-level-menu', 'true');"
            o = bc3222(p, D['url'], D['credits'], D['about'], titles=D['titles'], media_format='12" Vinyl', act=act, init=compact)
            a = o['act']
            print('A/B)', {k: v for k, v in a.items() if k not in ('after', 'insts')})
            print('   nach Release:', a.get('after'))
            print('   auf dem Release:', a.get('insts'))
            prod = [r for r in (a.get('after') or []) if r[0].startswith('Produced')]
            eng = [r for r in (a.get('after') or []) if r[0].startswith('Recorded By')]
            menu = a.get('menu') or {}
            items = {x[0]: x for x in menu.get('items', [])}
            results.append(a['offer'] >= 1 and a['lv'] >= 3 and a.get('hidden') == 'hidden' and a.get('shown') == 'visible'
                           and a.get('order', [''])[0] == 'dci-em-chipname' and a['order'][1] == 'dci-em-chiplv'
                           and menu.get('head') == 'Level of “producer”' and items.get('recording', [0, False])[1:] == [True, '✓ now']
                           and items.get('release', [0, True])[1] is False and items.get('work', [0, False])[1] is True and items.get('skip', [0, True])[1] is False
                           and prod and all(r[1] == 'release' for r in prod) and eng and all(r[1] == 'recording' for r in eng))
            ins = a.get('insts') or []
            auto = [r for r in ins if r[3]]
            results.append(bool(ins) and any(r[0] == 'vocals' and r[1] == 'release' for r in ins) and any(r[0] == 'guitar' and r[1] == 'release' for r in ins)
                           and len(auto) == 1 and auto[0][1] == 'recording' and auto[0][2] == '4,5' and a.get('cycle') and not o['errs'])
            # C) the event's level as a menu
            o2 = bc3222(p, D['url'], D['credits'], D['about'], titles=D['titles'], media_format='12" Vinyl', act=act, init=init)
            c = o2['act']
            ev = c.get('evitems') or ['', [], '']
            evi = {x[0]: x for x in ev[1]}
            after = c.get('evafter') or []
            print('C)', ev, c.get('esc'), after)
            results.append(c.get('evmenu', 0) >= 1 and ev[0].startswith('Level of these') and evi.get('recording', [0, False])[1:] == [True, '✓ now']
                           and evi.get('release', [0, True])[1] is False and evi.get('work', [0, False])[1] is True and ev[2] == 'release'
                           and c.get('esc') == [0, 'em-evlevel-menu'] and any(r[0].startswith('Produced') and r[1] == 'release' for r in after)
                           and all(r[1] == 'recording' for r in after if r[0] in ('vocals', 'guitar')) and not o2['errs'])
            # D) off
            o3 = bc3222(p, D['url'], D['credits'], D['about'], titles=D['titles'], media_format='12" Vinyl', act=act, init=init, off=['S598', 'S599', 'S600', 'S609'])  # ((3.242.0) S609 offers the switch from two instruments with tracks too)
            d = o3['act']
            print('D) aus:', d)
            results.append(d['offer'] == 0 and d['lv'] == 0 and d.get('evmenu') == 0 and d.get('cycle') and not o3['errs'])
    finally:
        H.ENTRIES_VIEW = view0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_dt3223():
    """Credits Importer 3.223.0 (collected items Z-DT-*, Z-LEFTOUT-TABLE; rules S507 – S519): a Bandcamp album of 11 tracks (smoke/data/dt3223.json),
    a CD release; its credits "Tara Wardrop - Drums Percussion, Vocals", "Fergus Smith - Synth, Guiar, Shahi Baaja, Vocals", "Recorded and Mixed by Darek
    Mudge at The Shed Recording Studio", "Gamma Globulin and Serpent's Tongue Recorded and Mixed by George Bennett at Unicorn Planet.", "Original Oil on
    Canvas Cover Artwork by Riandy Karuniawan", "Layout and Photo Collage by Zac Anderson", "Made in Brisbane, Australia 2016", "Copyright Dreamtime (Band)
    2016"; the about text "Recorded by Darek Mudge at The Shed Recording Studio …"; the editions Vinyl LP ("REPRESSING 250 WORLDWIDE <<<< AVAILABLE SOON
    >>>>", "USA - Sky Lantern Records SOLD OUT" …), T-Shirt/Apparel, Compact Disc ("Sam Giles Gatefold Handmade CD sleeve …").
    A) Tracks (S507): George Bennett and Unicorn Planet on 10–11, Darek Mudge (also as the about text says it) and The Shed on 1–9.
    B) Art (S508, S509, S513): Riandy Karuniawan an illustration credited "oil on canvas"; Zac Anderson the layout and an artwork "photo collage"; Sam
       Giles the design credited "sleeve".
    C) Instruments (S514, S515): Tara Wardrop drums and percussion; Fergus Smith's Shahi Baaja the bulbul tarang.
    D) Made in and © (S511, S512): Brisbane manufactured in (or produced in), credited "made in", 2016; © Dreamtime.
    E) Left out (S517, S518): the edition's lines as edition and shop, the T-shirt's as merchandise; nothing not recognized.
    F) A digital release: Brisbane produced in, on the recordings."""
    D = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'dt3223.json'), encoding='utf-8'))
    results = []
    with sync_playwright() as p:
        H.attr(9591, 'bulbul tarang', 14, 14)
        H.attr(9592, 'theremin', 14, 14)
        H.attr(9593, 'illustration', 14, 14)
        o = bc3222(p, D['url'], D['credits'], D['about'], titles=D['titles'], packages=D['packages'], media_format='CD')
        rr = lambda n: sorted((r[1], r[4]) for r in _rows(o, n))
        all11 = ','.join(str(i) for i in range(1, 12))
        print('A)', rr('George Bennett'), rr('Darek Mudge'), rr('Unicorn Planet'), rr('The Shed Recording Studio'))
        results.append(rr('George Bennett') == [('Mixed By', '10,11'), ('Recorded By', '10,11')] and rr('Darek Mudge') == [('Mixed By', '1,2,3,4,5,6,7,8,9'), ('Recorded By', '1,2,3,4,5,6,7,8,9')]
                       and all(t == '10,11' for _, t in rr('Unicorn Planet')) and all(t == '1,2,3,4,5,6,7,8,9' for _, t in rr('The Shed Recording Studio')))
        art = sorted((r[0], r[2].split('/')[0], r[6]) for r in o['rows'] if r[0] in ('Riandy Karuniawan', 'Zac Anderson', 'Sam Giles') and r[3] == 'release')
        print('B)', art)
        # (3.224.0, S529: an illustration has no role credit – before: "oil on canvas")
        results.append(('Riandy Karuniawan', 'illustration', '') in art and ('Zac Anderson', 'artwork', 'photo collage') in art
                       and any(n == 'Zac Anderson' and t == 'design' for n, t, _ in art) and any(n == 'Sam Giles' and c == 'sleeve' for n, _, c in art))
        tw = sorted(r[5] for r in _rows(o, 'Tara Wardrop') if r[5])
        fs = [r for r in _rows(o, 'Fergus Smith') if 'Shahi' in r[1]]
        print('C)', tw, fs, [t for t, w in o['ign'] if 'Shahi' in t])
        results.append(tw == ['drums (drum set)', 'percussion'] and len(fs) == 1 and fs[0][5] == 'bulbul tarang')
        bri = _rows(o, 'Brisbane')
        dre = _rows(o, 'Dreamtime')
        dates = o and None
        print('D)', bri, dre)
        results.append(len(bri) == 1 and bri[0][2] == 'manufactured in/produced in' and bri[0][3] == 'release' and bri[0][6] == 'made in' and [r[1] for r in dre] == ['Copyright (c)'])
        whys = [w for t, w in o['ign'] if t.startswith(('Vinyl LP:', 'T-Shirt/Apparel:', 'Compact Disc (CD):'))]
        print('E)', whys, o['unrec'])
        results.append(whys.count('merch') == 4 and whys.count('edition') == 1 and whys.count('shop') >= 5 and not o['unrec'] and not o['errs'])
        o2 = bc3222(p, D['url'], D['credits'], D['about'], titles=D['titles'], packages=D['packages'], media_format='Digital Media')
        bri2 = _rows(o2, 'Brisbane')
        print('F)', bri2)
        results.append(len(bri2) == 1 and bri2[0][2] == 'produced in' and bri2[0][3] == 'recording' and not o2['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_sig3224():
    """Credits Importer 3.224.0 (collected items Z-DAYDOT … Z-TAPELOOPS; rules S522 – S532): Bandcamp "So It Goes" (smoke/data/sig3224.json):
    "Tracks 1, 2, 5 composed by Evan Parker (PRS, MCPS) and Barry Guy (PRS/MCPS/PPL), Track 3 composed by Barry Guy (PRS/MCPS/PPL), Track 4 composed
    by Evan Parker (PRS/MCPS). Recorded 4. February 2023 by RouteStock production – live at The Hot Tin, Faversham UK. Recording engineer: Henry Dagg,
    mixed and mastered by Ferran Conangla at FCM Studio, Barcelona." … "Text: Evan Parker."; and a second text: "Barry Guy – bass, director,
    composer", "Nik Rayne: guitar, tape loops", "Limited Sam Giles edition of 75 handmade mini-LP CDR", "Original Oil on Canvas Cover Artwork by
    Riandy Karuniawan".
    A) Tracks (S526, S525): Barry Guy composes 3, Evan Parker 4; no "PPL)"; nothing after the last part on track 4 only.
    B) Sentences (S522, S523, S524): The Hot Tin recorded at, RouteStock production recorded by (a label); Henry Dagg recording engineer, Ferran
       Conangla mix and mastering, FCM Studio mixed at and mastered at – not recorded at; nothing not recognized.
    C) "Text" (S527): liner notes on the release, the question to switch to lyricist at the row.
    D) The second text: Barry Guy conductor credited "director" (S528); tape loops – tape (S532); Sam Giles design "sleeve" (S530); Riandy Karuniawan
       an illustration without credit (S529).
    E) Off (as 3.223.0): "PPL)" a composer."""
    D = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'sig3224.json'), encoding='utf-8'))
    results = []
    with sync_playwright() as p:
        H.attr(9594, 'tape', 14, 14)
        H.attr(9595, 'illustration', 14, 14)
        o = bc3222(p, D['url'], D['credits'], D['about'], titles=D['titles'])
        rr = lambda n: sorted((r[1], r[4]) for r in _rows(o, n))
        print('A)', rr('Barry Guy'), rr('Evan Parker'), [r[0] for r in o['rows'] if ')' in r[0]])
        results.append(('Composed By', '1,2,3,5') in rr('Barry Guy') and ('Composed By', '1,2,4,5') in rr('Evan Parker') and not [r for r in o['rows'] if ')' in r[0]]
                       and all(r[4] != '4' for r in o['rows'] if r[0] in ('The Hot Tin', 'FCM Studio', 'Henry Dagg')))
        names = {r[0]: sorted(r[1] for r in _rows(o, r[0])) for r in o['rows']}
        print('B)', {k: names.get(k) for k in ('The Hot Tin', 'RouteStock production', 'Henry Dagg', 'Ferran Conangla', 'FCM Studio')}, o['unrec'])
        results.append(names.get('The Hot Tin') == ['Recorded At'] and names.get('RouteStock production') == ['Recorded By'] and names.get('Henry Dagg') == ['Recording engineer']
                       and names.get('Ferran Conangla') == ['Mastered By', 'Mixed By'] and names.get('FCM Studio') == ['Mastered At', 'Mixed At'] and not o['unrec'] and not o['errs'])
        tx = [r for r in _rows(o, 'Evan Parker') if r[1] == 'Text']
        print('C)', tx)
        results.append(len(tx) == 1 and tx[0][2].startswith('liner notes') and tx[0][3] == 'release')
        o2 = bc3222(p, D['url'], 'Barry Guy – bass, director, composer\nNik Rayne: guitar, tape loops\nLimited Sam Giles edition of 75 handmade mini-LP CDR\n'
                    'Original Oil on Canvas Cover Artwork by Riandy Karuniawan', '', titles=D['titles'])
        bg = [(r[2], r[6]) for r in _rows(o2, 'Barry Guy') if 'director' in r[1].lower()]
        nr = [(r[5], r[6]) for r in _rows(o2, 'Nik Rayne') if 'tape' in r[1]]
        sg = [(r[2].split('/')[0], r[6]) for r in _rows(o2, 'Sam Giles')]
        rk = [(r[2].split('/')[0], r[6]) for r in _rows(o2, 'Riandy Karuniawan')]
        print('D)', bg, nr, sg, rk, o2['unrec'])
        results.append(bg and bg[0][0].startswith('conductor') and bg[0][1] == 'director' and nr == [('tape', 'tape loops')] and sg == [('design', 'sleeve')]
                       and rk == [('illustration', '')] and not o2['errs'])
        o3 = bc3222(p, D['url'], D['credits'], D['about'], titles=D['titles'], off=['S522', 'S525'])
        print('E)', [r[0] for r in o3['rows'] if ')' in r[0]], o3['unrec'][:2])
        results.append(any(')' in r[0] for r in o3['rows']) and not o3['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_ocr3225():
    """Credits Importer 3.225.0 (collected items Z-OCRSECTIONS, Z-OCRDATES, Z-VOCALSKEEP; rules S533, S534, S537): the back cover of Ljudkamrater as the
    text recognition reads it (smoke/data/ljocr3225.json): three frames – "CENTRALSTODET" with its lineup, "01 1E (10:07)" … "03 VEGAS BODEGA (04:50)",
    "Improvised and recorded by Centralstodet at Musikens Hus in Gothenburg" / "Sweden during the summer of 2016 …"; a lineup without the heading
    "THE MYRRORS", "01 KHALIVERA (6:29) __", "02 NIGHT FLOWER CODEX (12:36)°", "Recorded and produced by Nik Rayne August 2016 at Eastland Studios";
    the release's lines (mastering, design, thanks, co-production).
    A) Sections (S533): Ulrik Lindblom on 1–3, Nik Rayne's guitar on 4–5, Eastland Studios 4–5, Chris Hardman on the release.
    B) Dates (S534): 2016-08 in the matrix for 4 and 5, 2016 for 1–3.
    C) Vocals beside one instrument (S537, the quick switch S339 on): the lineup of Dreamtime – Zac Anderson (guitar, lead vocals) stays on the tracks,
       Fergus Smith (synth, guitar, vocals) goes on the release.
    D) Off (as 3.224.0): everyone on all tracks; Zac Anderson on the release."""
    D = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'ljocr3225.json'), encoding='utf-8'))
    L = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'lj3223.json'), encoding='utf-8'))
    text = '\n\n'.join(D['blocks'])
    results = []
    with sync_playwright() as p:
        H.attr(9596, 'tape', 14, 14)
        o = bc3222(p, L['url'], text, '', titles=L['titles'], media_format='12" Vinyl')
        tr = lambda n, role: [r[4] for r in _rows(o, n) if r[1] == role]
        print('A)', tr('Ulrik Lindblom', 'electric guitar'), tr('Nik Rayne', 'guitar'), tr('Eastland Studios', 'Recorded At'), tr('Chris Hardman', 'Mastered By [Both sides]'))
        results.append(tr('Ulrik Lindblom', 'electric guitar') == ['1,2,3'] and tr('Nik Rayne', 'guitar') == ['4,5'] and tr('Eastland Studios', 'Recorded At') == ['4,5']
                       and tr('Chris Hardman', 'Mastered By [Both sides]') == ['1,2,3,4,5'] and not o['errs'])
        cells = [(c[0], str(c[1].get('year')), str(c[1].get('month') or ''), ','.join(c[2])) for c in o['cells']]
        print('B)', cells)
        results.append(any(y == '2016' and mo == '8' and ts == '4,5' for _, y, mo, ts in cells) and any(y == '2016' and not mo and ts == '1,2,3' for _, y, mo, ts in cells))
        lineup = 'Zac Anderson - Guitar, Lead Vocals\nFergus Smith - Synth, Guitar, Vocals'
        o2 = bc3222(p, L['url'], lineup, '', off=['+S339'])
        print('C)', {k: o2['insts'].get(k) for k in ('Zac Anderson', 'Fergus Smith')})
        results.append(o2['insts'].get('Zac Anderson') == '' and o2['insts'].get('Fergus Smith') == 'release' and not o2['errs'])
        o3 = bc3222(p, L['url'], text, '', titles=L['titles'], media_format='12" Vinyl', off=['S533', 'S534'])
        o4 = bc3222(p, L['url'], lineup, '', off=['+S339', 'S537'])
        print('D)', [r[4] for r in _rows(o3, 'Ulrik Lindblom')][:1], o4['insts'].get('Zac Anderson'))
        results.append([r[4] for r in _rows(o3, 'Ulrik Lindblom')][:1] == ['1,2,3,4,5'] and o4['insts'].get('Zac Anderson') == 'release')
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_trackmark3238():
    """Credits Importer 3.238.0 (collected item Z-TRACKMARK; rule S589; S500, S533): the back cover of Ljudkamrater as the text recognition
    reads it (smoke/data/ljocr3225.json): "01 KHALIVERA (6:29) __", "02 NIGHT FLOWER CODEX (12:36)°".
    A) Both lines are the tracks' lines – no line "not recognized"; the stroke and the "°" (no footnote with it) are listed with the lines left
       out ("trackDirt", "trackMark").
    B) With the footnote as on the cover ("* BE GLAD FOR THE SONG HAS NO ENDING"): "°" read as a misread "*" – the note left out as a footnote,
       no "trackMark".
    C) S589 off: both lines not recognized (as until 3.237.0)."""
    D = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'ljocr3225.json'), encoding='utf-8'))
    L = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'lj3223.json'), encoding='utf-8'))
    text = '\n\n'.join(D['blocks'])
    note = text.replace('02 NIGHT FLOWER CODEX (12:36)°\n', '02 NIGHT FLOWER CODEX (12:36)°\n* BE GLAD FOR THE SONG HAS NO ENDING\n')
    tl = lambda xs: [x for x in xs if 'KHALIVERA' in str(x) or 'NIGHT FLOWER' in str(x) or 'BE GLAD' in str(x)]
    results = []
    with sync_playwright() as p:
        H.attr(9596, 'tape', 14, 14)
        o = bc3222(p, L['url'], text, '', titles=L['titles'], media_format='12" Vinyl')
        print('A)', tl(o['unrec']), tl(o['ign']))
        results.append(not tl(o['unrec']) and ['01 KHALIVERA (6:29) __', 'trackDirt'] in o['ign'] and ['02 NIGHT FLOWER CODEX (12:36)°', 'trackMark'] in o['ign'] and not o['errs'])
        o2 = bc3222(p, L['url'], note, '', titles=L['titles'], media_format='12" Vinyl')
        print('B)', tl(o2['unrec']), tl(o2['ign']))
        results.append(not tl(o2['unrec']) and ['* BE GLAD FOR THE SONG HAS NO ENDING', 'footnote'] in o2['ign'] and not any(x[1] == 'trackMark' for x in o2['ign']))
        o3 = bc3222(p, L['url'], text, '', titles=L['titles'], media_format='12" Vinyl', off=['S589'])
        print('C)', tl(o3['unrec']))
        results.append(len(tl(o3['unrec'])) == 2)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_woodblock3245():
    """Credits Importer 3.245.0 (collected item Z-WOODBLOCK2, rule S616): "Woodblock printing album artwork by RYOCK" (the Bandcamp release of case
    iz3222) where MusicBrainz has the instrument "wood block" (alias "woodblock"), as musicbrainz.org has it.
    A) RYOCK artwork, credited "woodblock printing"; the line is no line not recognized.
    B) S616 off: the line is not recognized (as on musicbrainz.org until 3.244.0)."""
    D = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'iz3222.json'), encoding='utf-8'))
    results = []
    ac0 = list(H.RELEASE_AC)
    H.RELEASE_AC[:] = [(H.uid('dddddddd', 3801), 'Richard Maye', 'Richard Maye', ' & '), (H.uid('dddddddd', 3802), 'Devin Brahja Waldman', 'Devin Brahja Waldman', '')]
    H.attr(9590, 'wood block', 14, 14, aliases=['woodblock'])
    LINE = 'Woodblock printing album artwork by RYOCK'
    try:
        with sync_playwright() as p:
            o = bc3222(p, D['url'], D['credits'], D['about'], packages=D['packages'], media_format='12" Vinyl')
            ry = [(r[1], r[2], r[6]) for r in o['rows'] if r[0] in ('RYOCK', 'Ryock')]
            print('A)', ry, [u for u in o['unrec'] if 'RYOCK' in u], o['errs'])
            results.append(any(c == 'woodblock printing' and 'artwork' in t for _, t, c in ry) and not [u for u in o['unrec'] if 'RYOCK' in u] and not o['errs'])
            o2 = bc3222(p, D['url'], D['credits'], D['about'], packages=D['packages'], media_format='12" Vinyl', off=['S616'])
            print('B)', [u for u in o2['unrec'] if 'RYOCK' in u])
            results.append(LINE in o2['unrec'] and not o2['errs'])
    finally:
        H.ATTRS.pop(9590, None)
        H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
        H.RELEASE_AC[:] = ac0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_erasure3247():
    """Credits Importer 3.247.0 (collected items Z-BANDSPLIT, Z-PHOTOCOMP, Z-THISIS, Z-ALSOAVAIL, Z-PKGSENTENCES; rules S622 – S625, R133): the Bandcamp
    release "erasure" of "zakè & bvdub" on the page of "zakè" – its credits ("Written, recorded, and produced by zakè and bvdub. Mixed and mastered by
    Brock Van Wey. Photographic compositing, layout, and design by zakè. ©℗ 2026 Zakè Drone Recordings. This is ZD-050. zakedrone.com / bvdub.org")
    and the text of its vinyl edition (made, credits, "Edition of 100.", "Also available at:" with two shops, streaming, download).
    A) Two entries zakè and bvdub (writer, recording engineer, producer each); zakè with the page's link, photography credited "photographic
       compositing", layout and design; no line not recognized: "This is ZD-050 …" a catalogue number, the shops left out, the edition's credits read.
    B) Only "Written, recorded, and produced by zakè and bvdub." on another page, MusicBrainz's credit of the release zakè & bvdub (two artists): two entries.
    C) "Produced by Simon & Garfunkel." – the band, one artist in MusicBrainz: one entry (S077).
    D) S622 – S625 and R133 off: one entry "zakè & bvdub", four lines not recognized (as until 3.246.0)."""
    CREDITS = ('Written, recorded, and produced by zakè and bvdub. Mixed and mastered by Brock Van Wey. Photographic compositing, layout, and design by zakè. '
               '©℗ 2026 Zakè Drone Recordings. This is ZD-050. zakedrone.com / bvdub.org')
    PKG = [{'type_name': 'Vinyl LP', 'title': '180g black vinyl', 'description': '180g black vinyl record housed in a full color, double-sided 350 GSM C2S board '
            'stock wraparound jacket. Anti-static, scratch-resistant inner sleeve. Full color center labels. Packaged in a premium protective poly bag. '
            'Includes a unique 35mm slide. Mixed and mastered by Brock Van Wey. Photographic compositing, layout, and design by zakè. Edition of 100.\n\n'
            'Also available at:\n\n🇬🇧 Juno Records\n🇬🇧 Norman Records \n\nIncludes unlimited streaming of erasure via the free Bandcamp app, plus '
            'high-quality download in MP3, FLAC and more. \nDownload available in 24-bit/44.1kHz.'}]
    URL = 'https://zakedrone.bandcamp.com/album/erasure'
    LINKS = lambda pg: pg.evaluate("Object.fromEntries([...window.__S.artists.values()].map(a => [a.name, (a.links || []).join(' ')]))")  # noqa: E731
    who = lambda o: sorted({r[0] for r in o['rows']})  # noqa: E731
    results = []
    ac0 = list(H.RELEASE_AC)
    try:
        with sync_playwright() as p:
            o = bc3222(p, URL, CREDITS, packages=PKG, media_format='12" Vinyl', band='zakè & bvdub', page='zakè', act=LINKS)
            z = _rows(o, 'zakè')
            print('A)', who(o), [(r[2], r[3], r[6]) for r in z], o['unrec'], [x[1] for x in o['ign']], o['act'].get('zakè'))
            results.append(who(o) == ['Brock Van Wey', 'Zakè Drone Recordings', 'bvdub', 'zakè'] and len(_rows(o, 'bvdub')) == 3
                           and any(r[2] == 'photography' and r[6] == 'photographic compositing' for r in z) and any(r[6] == 'layout' for r in z)
                           and not o['unrec'] and ['This is ZD-050. zakedrone.com / bvdub.org', 'catnoNamed'] in o['ign']
                           and ['Vinyl LP: 🇬🇧 Juno Records', 'shop'] in o['ign'] and not any('Mixed and mastered' in x[0] for x in o['ign'])
                           and URL.split('/album')[0] in (o['act'].get('zakè') or '') and not o['errs'])
            H.RELEASE_AC[:] = [(H.uid('dddddddd', 3901), 'zakè', 'zakè', ' & '), (H.uid('dddddddd', 3902), 'bvdub', 'bvdub', '')]
            b = bc3222(p, 'https://other.bandcamp.com/album/x', 'Written, recorded, and produced by zakè and bvdub.', band='zakè & bvdub')
            print('B)', who(b), o['errs'])
            results.append(who(b) == ['bvdub', 'zakè'] and not b['errs'])
            H.RELEASE_AC[:] = [(H.uid('dddddddd', 3903), 'Simon & Garfunkel', 'Simon & Garfunkel', '')]
            c = bc3222(p, 'https://other.bandcamp.com/album/y', 'Produced by Simon & Garfunkel.', band='Simon & Garfunkel')
            print('C)', who(c))
            results.append(who(c) == ['Simon & Garfunkel'] and not c['errs'])
            H.RELEASE_AC[:] = ac0
            d = bc3222(p, URL, CREDITS, packages=PKG, media_format='12" Vinyl', band='zakè & bvdub', page='zakè', off=['S622', 'S623', 'S624', 'S625', 'R133'])
            print('D)', who(d), d['unrec'])
            results.append('zakè & bvdub' in who(d) and len(d['unrec']) == 4 and not d['errs'])
    finally:
        H.RELEASE_AC[:] = ac0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_diles3248():
    """Credits Importer 3.248.0 (collected items Z-NAMEBLOCK, Z-TRACKSON, Z-NOTRACKNAME, Z-DASHTIGHT, Z-ROLEDOT, Z-TMSIGN, Z-ACCENTNAME; rules S626 – S632):
    the Bandcamp albums of Diles Que No Me Maten.
    A) "Obrigaggi" (8 tracks, vinyl): each musician's name in a line of its own, the lines of the roles below it with their tracks in Spanish
       ("Sintetizador en 1, 2, 3, 4, 6 y 8", "Guitarra en 5 y 7", "Batería en todas las canciones") – each role of the name above with its tracks;
       no entry named after tracks ("en 5 y 7", "En Todas Las Canciones").
    B) "Cayó de su gloria el diablo" (3 tracks): "Raúl Ponce Ramírez- Batería y sintetizador", "Jonás®- Voz y sintetizador", "Jerónimo García
       Elizondo-Guitarra", "Andrés Lupone- Bajo" – each read; "Jonás" searched, credited "Jonás®"; no hyphen in a name.
    C) A text: "Zac Anderson (guitar. vocals)", "Ben Dos: synthesizer on 1, 2, 3", "Gus Siete: drums on all tracks", "Jean-Pierre Durand-Guitar",
       "Co-Producer" (no entry), "Mateo Sanchez Galán - guitar" with "Produced by Mateo Sánchez Galán" (one entry, the guitar credited as written).
    D) S626 – S632 off: "Obrigaggi" as until 3.247.0 – entries named "en 3" and so on."""
    for k, n in enumerate(['trumpet', 'violin', 'acoustic guitar', 'clarinet']):
        H.attr(9620 + k, n, 14, 14)
    OBRI = ('Todas las canciones fueron compuestas y ejecutadas por\nDiles que no me maten.\n\nGerardo Ponce\nSintetizador en 1, 2, 3, 4, 6 y 8\nGuitarra en 5 y 7\n'
            'Trompeta en 3\nBajo en 8\n\nAndres Lupone\nBajo en 1, 2, 3, 4, 6, 7.\nSintetizador en 4 y 5\nGuitarra acústica en 4 y 8\nViolín en 3\n\nRaúl Ponce\n'
            'Batería en todas las canciones\nDelay en 4\n\nJerónimo Garcia\nGuitarra en 1, 2, 3, 4, 6, 8\nClarinete en 5\nSaxofón en 3\nSinte en 4 y 7.\n\n'
            'Jonás Arenas\nVoz en 1, 2, 3, 4, 5, 6, 7\nGuitarra en 2, 5 y 7\nFlauta en 3 y 8\nSaxofón en 4\n\nMateo Sanchez Galán\nGrabación\nGuitarra en 7\nVoz en 5\n\n'
            'Máster por Jari Anti\nPortada por Melissa Lunar')
    T8 = ['6:15', 'El Circo', 'Obrigaggi', 'Cuando el sueño se rompió', '(Radio Sonora Edit)', 'Pajaritos y Derrumbes', '1/2 Día', 'La forma del esqueleto']
    CAYO = ('Raúl Ponce Ramírez- Batería y sintetizador \nJonás®- Voz y sintetizador \nJerónimo García Elizondo-Guitarra \nAndrés Lupone- Bajo \n'
            'Gerardo Ponce Ramírez- Guitarra \n\nFrida Enciso- Portada')
    TEXT = ('Zac Anderson (guitar. vocals)\n\nBen Dos: synthesizer on 1, 2, 3\n\nGus Siete: drums on all tracks\n\nJean-Pierre Durand-Guitar\n\nCo-Producer\n\n'
            'Mateo Sanchez Galán - guitar\n\nProduced by Mateo Sánchez Galán')
    BAND = 'Diles Que No Me Maten'
    who = lambda o: sorted({r[0] for r in o['rows']})  # noqa: E731
    tr = lambda o, n, inst: [r[4] for r in _rows(o, n) if r[1] == inst]  # noqa: E731
    results = []
    with sync_playwright() as p:
        a = bc3222(p, 'https://dilesquenomematen.bandcamp.com/album/obrigaggi', OBRI, titles=T8, media_format='12" Vinyl', band=BAND, page=BAND)
        print('A)', who(a), [(r[0], r[1], r[4]) for r in a['rows']][:8], a['unrec'])
        results.append({'Andres Lupone', 'Gerardo Ponce', 'Jerónimo Garcia', 'Jonás Arenas', 'Mateo Sanchez Galán', 'Raúl Ponce'} <= set(who(a))
                       and tr(a, 'Gerardo Ponce', 'Sintetizador') == ['1,2,3,4,6,8'] and tr(a, 'Gerardo Ponce', 'Guitarra') == ['5,7']
                       and tr(a, 'Andres Lupone', 'Bajo') == ['1,2,3,4,6,7'] and tr(a, 'Raúl Ponce', 'Batería') == ['1,2,3,4,5,6,7,8']
                       and tr(a, 'Jonás Arenas', 'Guitarra') == ['2,5,7'] and tr(a, 'Mateo Sanchez Galán', 'Voz') == ['5']
                       and not any(n.lower().startswith(('en ', 'on ')) for n in who(a)) and not a['errs'])
        b = bc3222(p, 'https://dilesquenomematen.bandcamp.com/album/cay-de-su-gloria-el-diablo', CAYO,
                   titles=['Cayó de su Gloria el Diablo I', 'Cayó de su Gloria el Diablo II', 'Cayó de su Gloria el Diablo III'], band=BAND, page=BAND)
        print('B)', who(b), [(r[0], r[1], r[6]) for r in b['rows']], b['unrec'])
        results.append({'Andrés Lupone', 'Gerardo Ponce Ramírez', 'Jerónimo García Elizondo', 'Jonás', 'Raúl Ponce Ramírez'} <= set(who(b))
                       and len(_rows(b, 'Raúl Ponce Ramírez')) == 2 and all(r[6] == 'Jonás®' for r in _rows(b, 'Jonás')) and len(_rows(b, 'Jonás')) == 2
                       and not b['errs'])
        c = bc3222(p, 'https://other.bandcamp.com/album/z', TEXT, titles=T8, band='Some Band')
        print('C)', who(c), [(r[0], r[1], r[4], r[6]) for r in c['rows']], c['unrec'])
        m = _rows(c, 'Mateo Sánchez Galán')
        results.append(who(c) == sorted(['Ben Dos', 'Gus Siete', 'Jean-Pierre Durand', 'Mateo Sánchez Galán', 'Zac Anderson'])
                       and len(_rows(c, 'Zac Anderson')) == 2 and tr(c, 'Ben Dos', 'synthesizer') == ['1,2,3'] and tr(c, 'Gus Siete', 'drums') == ['1,2,3,4,5,6,7,8']
                       and len(m) == 2 and any(r[1] == 'guitar' and r[6] == 'Mateo Sanchez Galán' for r in m) and 'Co-Producer' in c['unrec'] and not c['errs'])
        d = bc3222(p, 'https://dilesquenomematen.bandcamp.com/album/obrigaggi', OBRI, titles=T8, media_format='12" Vinyl', band=BAND, page=BAND,
                   off=['S626', 'S627', 'S628', 'S629', 'S630', 'S631', 'S632'])
        print('D)', who(d))
        results.append(any(n.lower().startswith('en ') for n in who(d)) and not d['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_langs3249():
    """Credits Importer 3.249.0 (collected items Z-ROLESES, Z-LANGTAGS, Z-ARREGLO, Z-INSTRWORDS; rules S633 – S636, T069): roles in Spanish (and the
    other languages), the words of a sentence by language, the arrangement of instruments, words of instruments – the Bandcamp albums of Diles Que No Me Maten.
    A) "Cayó de su gloria el diablo": "Frida Enciso- Portada", "Hugo Quezada- Master", "Febe Esquerra- Mezcla" – artwork, mastering, mix; nothing not recognized.
    B) "Escrito en agua": "Producido por …", "Mezcla y Masterización por …", "Captura de audio por A y B.", "Portada digital por …" – producer, mix and
       mastering, recording of both, artwork; "Arreglo de vientos" and "Arreglo de vientos y cuerdas" – the instrument arranger (wind instruments,
       strings), no row "cuerdas".
    C) "Obrigaggi": "Todas las canciones fueron compuestas y ejecutadas por" / "Diles que no me maten." – composer and performer; "Máster por",
       "Portada por", "Producido y mezclado por"; "Sinte en 4 y 7." the synthesizer on 4 and 7, "Delay en 4" the effects on 4.
    D) "La vida de alguien más": "Guitarra y Drum Drummachine - Rogelio the IIIrd" – guitar and drum machine; "Voz y letra - Jonás®" – vocals, lyricist.
    E) "e" between tracks: in an Italian line ("guitar nei brani 2 e 5") the tracks 2 and 5; since 3.360.0 (F-TRACKFORMS) between numbers of
       tracks in an English text too (until 3.359.0 not recognized).
    F) S633 – S636 (since 3.361.0 with S681) off: B's sentences not recognized, "cuerdas" a row of its own (as until 3.248.0; the single words of A are S032's)."""
    for k, n in enumerate(['wind instruments', 'strings', 'effects', 'trumpet', 'clarinet', 'violin', 'acoustic guitar', 'cello']):
        H.attr(9630 + k, n, 14, 14)
    BAND = 'Diles Que No Me Maten'
    CAYO = ('Raúl Ponce Ramírez- Batería y sintetizador \nJonás®- Voz y sintetizador \nJerónimo García Elizondo-Guitarra \nAndrés Lupone- Bajo \n'
            'Gerardo Ponce Ramírez- Guitarra \n\nFrida Enciso- Portada \nHugo Quezada- Master \nFebe Esquerra- Mezcla')
    AGUA = ('Producido por Sebastián Rojas, \nMezcla y Masterización por Gabriel Tellez. \n\nJonás A.D.C: Voz, Guitarra, Saxofón Alto, Armónica \n'
            'Jerónimo García Elizondo: Guitarra, Clarinete, Arreglo de vientos \nAndrés Lupone: Bajo, Mellotron, Arreglo de vientos y cuerdas \n\n'
            'Captura de audio por Sebastián Rojas y Sandra Morales. \n\nPortada digital por Rogelio the IIIrd.')
    OBRI = ('Todas las canciones fueron compuestas y ejecutadas por\nDiles que no me maten.\n\nRaúl Ponce\nBatería en todas las canciones\nDelay en 4\n\n'
            'Jerónimo Garcia\nGuitarra en 1, 2, 3, 4, 6, 8\nClarinete en 5\nSaxofón en 3\nSinte en 4 y 7.\n\nProducido y mezclado por Mateo Sánchez Galán\n'
            'Máster por Jari Anti\nPortada por Melissa Lunar')
    VIDA = 'Bateria y sintetizadores - Raúl Ponce \nGuitarra y Drum Drummachine - Rogelio the IIIrd \nVoz y letra - Jonás® \nChelo - Mabe Fratti'
    T8 = ['6:15', 'El Circo', 'Obrigaggi', 'Cuando el sueño se rompió', '(Radio Sonora Edit)', 'Pajaritos y Derrumbes', '1/2 Día', 'La forma del esqueleto']
    types = lambda o, n: sorted(r[2] for r in _rows(o, n))  # noqa: E731
    results = []
    with sync_playwright() as p:
        a = bc3222(p, 'https://dilesquenomematen.bandcamp.com/album/cay-de-su-gloria-el-diablo', CAYO, titles=['I', 'II', 'III'], band=BAND, page=BAND)
        print('A)', [(r[0], r[1], r[2]) for r in a['rows'] if r[0] in ('Frida Enciso', 'Hugo Quezada', 'Febe Esquerra')], a['unrec'])
        results.append(types(a, 'Frida Enciso') == ['artwork/design/illustration'] and types(a, 'Hugo Quezada') == ['mastering'] and types(a, 'Febe Esquerra') == ['mix']
                       and not a['unrec'] and not a['errs'])
        b = bc3222(p, 'https://dilesquenomematen.bandcamp.com/album/escrito-en-agua', AGUA, titles=[f'T{i}' for i in range(1, 11)], band=BAND, page=BAND)
        print('B)', [(r[0], r[1], r[2], r[5]) for r in b['rows'] if r[2] not in ('instrument', 'vocal')], b['unrec'])
        lu = _rows(b, 'Andrés Lupone')
        results.append(types(b, 'Sebastián Rojas') == ['producer', 'recording/engineer'] and types(b, 'Gabriel Tellez') == ['mastering', 'mix']
                       and types(b, 'Sandra Morales') == ['recording/engineer'] and types(b, 'Rogelio the IIIrd') == ['artwork/design/illustration']
                       and sorted(r[5] for r in lu if r[2].startswith('instrument arranger')) == ['strings', 'wind instruments']
                       and any(r[2].startswith('instrument arranger') and r[5] == 'wind instruments' for r in _rows(b, 'Jerónimo García Elizondo'))
                       and not any(r[1] == 'cuerdas' for r in lu) and not b['unrec'] and not b['errs'])
        c = bc3222(p, 'https://dilesquenomematen.bandcamp.com/album/obrigaggi', OBRI, titles=T8, media_format='12" Vinyl', band=BAND, page=BAND)
        print('C)', [(r[0], r[1], r[2], r[4], r[5]) for r in c['rows']], c['unrec'])
        results.append(types(c, 'Diles que no me maten') == ['composer/writer', 'performer'] and types(c, 'Jari Anti') == ['mastering']
                       and types(c, 'Melissa Lunar') == ['artwork/design/illustration'] and types(c, 'Mateo Sánchez Galán') == ['mix', 'producer']
                       and any(r[5] == 'synthesizer' and r[4] == '4,7' for r in _rows(c, 'Jerónimo Garcia')) and any(r[5] == 'effects' and r[4] == '4' for r in _rows(c, 'Raúl Ponce'))
                       and not c['unrec'] and not c['errs'])
        d = bc3222(p, 'https://dilesquenomematen.bandcamp.com/album/la-vida-de-alguien-m-s-2', VIDA, titles=T8, band=BAND, page=BAND)
        print('D)', [(r[0], r[1], r[2], r[5]) for r in d['rows']], d['unrec'])
        results.append(sorted(r[5] for r in _rows(d, 'Rogelio the IIIrd')) == ['drum machine', 'guitar'] and types(d, 'Jonás') == ['lyricist/writer', 'vocal']
                       and not d['unrec'] and not d['errs'])
        e = bc3222(p, 'https://other.bandcamp.com/album/it', 'Tom Bell: guitar nei brani 2 e 5', titles=T8, band='Some Band')
        e2 = bc3222(p, 'https://other.bandcamp.com/album/en', 'Tom Bell: guitar on 2 e 5\n\nAnn Lee: bass', titles=T8, band='Some Band')
        print('E)', [(r[0], r[4]) for r in e['rows']], [(r[0], r[4]) for r in e2['rows']], e2['unrec'])
        results.append([r[4] for r in _rows(e, 'Tom Bell')] == ['2,5'] and [r[4] for r in _rows(e2, 'Tom Bell')] == ['2,5'] and not e2['unrec'] and not e['errs'])
        f = bc3222(p, 'https://dilesquenomematen.bandcamp.com/album/escrito-en-agua', AGUA, titles=[f'T{i}' for i in range(1, 11)], band=BAND, page=BAND,
                   off=['S633', 'S634', 'S635', 'S636', 'S681'])
        print('F)', f['unrec'], [r[1] for r in _rows(f, 'Andrés Lupone')])
        results.append('Mezcla y Masterización por Gabriel Tellez.' in f['unrec'] and any(r[1] == 'cuerdas' for r in _rows(f, 'Andrés Lupone')) and not f['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_sun3250():
    """Credits Importer 3.250.0 (collected items Z-PLACEAFTER, Z-AREAUP, Z-ADDHEAD, Z-TRACKINITIALS, Z-CPLETTERS, Z-SHOUTEDITION, Z-HANDMADE3, Z-PKGSHOP2,
    Z-ROLEATPLACE, Z-ADDLREC; rules S637 – S647, T070, W009): the Bandcamp album "Sun" of Dreamtime and lines of Diles Que No Me Maten.
    A) "Sun" (vinyl): "Engineered and mastered by George Bennett, The Gap, QLD" – George Bennett engineer and mastering, "The Gap" engineered in and
       mastered in (area Queensland, Australia), its first suggestion City of Brisbane after Wikidata (S638); "Additional musicians on this album:"
       left out, the instruments below it additional; "Henry Bennett (additional drummer on AOI)" – drums on track 7 ("Art of Invisibility"), additional,
       no credit "drummer"; "C+P All rights reserved by Dreamtime (Brisbane Psych Band) 2012" – ℗ and © of Dreamtime; the cassette's
       "***EXTREMELY LIMITED EDITION*** …" left out; nothing not recognized.
    B) "Sun" as a CD: "This is a Sam Giles Hand Made Vinyl Replica Sleeve …" – the design of Sam Giles, credited "sleeve".
    C) Diles Que No Me Maten: "Captura de audio adicional en canciones 2 y 9 por A y B; en 6 por C y en 4 por" / "D." – additional recording on 2, 9 / 6 / 4;
       "Producción - Hugo Quezada en Progreso Nacional" – producer, produced at; "ORANGE vinyl + gatefold insert Free mp3 download card. COMAL002 MR003"
       the shop's, the numbers for the hint; "Para opciones de Fedex, UPS, DHL, etc. …" the shop's.
    D) S637 – S647 off: "The Gap" and "QLD" people, Henry Bennett's line not recognized."""
    import json as _json
    sun = _json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'sun3250.json'), encoding='utf-8'))
    for k, n in enumerate(['sitar', 'whistle', 'organ', 'trumpet', 'clarinet', 'violin', 'effects', 'wind instruments', 'strings']):
        H.attr(9650 + k, n, 14, 14)
    H.WD_SEARCH['The Gap'] = [{'id': 'Q900001', 'label': 'The Gap', 'description': 'mountain pass in California'},
                              {'id': 'Q900002', 'label': 'The Gap', 'description': 'suburb of Brisbane, Queensland, Australia'}]
    H.WD_ITEMS['Q900002'] = {'claims': {'P131': ['Q900003']}}
    brisbane = H.uid('aaaaaaaa', 3250)
    H.WEB_ENTITIES['https://www.wikidata.org/wiki/Q900003'] = ('area', brisbane, 'City of Brisbane')
    HITS = lambda pg: pg.evaluate("Object.fromEntries([...window.__S.artists.values()].map(a => [a.name, (a.nameHits || []).map(h => [h.name, h.upFrom || '', h.disambiguation || ''])]))")  # noqa: E731
    types = lambda o, n: sorted(r[2] for r in _rows(o, n))  # noqa: E731
    results = []
    try:
        with sync_playwright() as p:
            a = bc3222(p, sun['url'], sun['credits'], sun['about'], titles=sun['titles'], packages=sun['packages'], media_format='12" Vinyl', band='Dreamtime', page='Dreamtime', act=HITS)
            print('A)', [(r[0], r[1], r[2], r[4], r[6]) for r in a['rows']], a['unrec'], a['act'].get('The Gap'))
            gap = a['act'].get('The Gap') or []
            results.append(types(a, 'George Bennett') == ['engineer', 'instrument', 'mastering', 'producer'] and types(a, 'The Gap') == ['engineered in', 'mastered in']
                           and 'QLD' not in {r[0] for r in a['rows']} and bool(gap) and gap[0][0] == 'City of Brisbane' and gap[0][1] == 'The Gap'
                           and all('[Additional]' in r[1] for r in _rows(a, 'Chris Campion')) and any('[Additional]' in r[1] and r[2] == 'instrument' for r in _rows(a, 'George Bennett'))
                           and [(r[4], r[6]) for r in _rows(a, 'Henry Bennett')] == [('7', '')] and types(a, 'Dreamtime') == ['copyright/video copyright', 'phonographic copyright', 'producer']
                           and not a['unrec'] and any(x[1] == 'heading' and 'Additional musicians' in x[0] for x in a['ign'])
                           and any(x[1] == 'edition' and 'EXTREMELY' in x[0] for x in a['ign']) and not a['errs'])
            b = bc3222(p, sun['url'], sun['credits'], sun['about'], titles=sun['titles'], packages=sun['packages'], media_format='CD', band='Dreamtime', page='Dreamtime')
            print('B)', [(r[0], r[1], r[2], r[6]) for r in _rows(b, 'Sam Giles')])
            results.append([(r[2], r[6]) for r in _rows(b, 'Sam Giles')] == [('design/design/illustration/graphic design', 'sleeve')] and not b['errs'])
            DILES = ('Captura de audio adicional en canciones 2 y 9 por Santiago Mijares y Patricio Mijares; en 6 por Eduardo Hernandez Saucedo y en 4 por \n'
                     'Rogelio the IIIrd. \n\nProducción - Hugo Quezada en Progreso Nacional \nGuitarra - Ana Uno')
            PKG = [{'type_name': 'Vinyl LP', 'title': 'Limited edition of 300 copies', 'description': 'ORANGE vinyl + gatefold insert Free mp3 download card. COMAL002 MR003'},
                   {'type_name': 'Cassette', 'title': 'Obrigaggi - Limited Edition Tape', 'description': 'Para opciones de Fedex, UPS, DHL, etc. manda nos mensaje directo para hacer el upgrade.'}]
            c = bc3222(p, 'https://dilesquenomematen.bandcamp.com/album/z', DILES, titles=[f'T{i}' for i in range(1, 11)], packages=PKG, media_format='12" Vinyl',
                       band='Diles Que No Me Maten', page='Diles Que No Me Maten')
            print('C)', [(r[0], r[1], r[2], r[4]) for r in c['rows']], c['unrec'], c['ign'])
            results.append([r[4] for r in _rows(c, 'Santiago Mijares')] == ['2,9'] and [r[4] for r in _rows(c, 'Eduardo Hernandez Saucedo')] == ['6']
                           and [r[4] for r in _rows(c, 'Rogelio the IIIrd')] == ['4'] and all(r[2] == 'recording/engineer' for r in _rows(c, 'Patricio Mijares'))
                           and types(c, 'Hugo Quezada') == ['producer'] and types(c, 'Progreso Nacional') == ['produced at']
                           and ['Vinyl LP: COMAL002', 'catnoNew'] in c['ign'] and ['Vinyl LP: MR003', 'catnoNew'] in c['ign']
                           and any(x[1] == 'shop' and 'Fedex' in x[0] for x in c['ign']) and not c['unrec'] and not c['errs'])
            d = bc3222(p, sun['url'], sun['credits'], sun['about'], titles=sun['titles'], packages=sun['packages'], media_format='12" Vinyl', band='Dreamtime', page='Dreamtime',
                       off=['S637', 'S638', 'S639', 'S640', 'S641', 'S642', 'S643', 'S644', 'S645', 'S646', 'S647', 'S849'])
            print('D)', sorted({r[0] for r in d['rows']}), d['unrec'])
            results.append('QLD' in {r[0] for r in d['rows']} and 'Henry Bennett (additional drummer on AOI)' in d['unrec'] and not d['errs'])
    finally:
        H.WD_SEARCH.pop('The Gap', None)
        H.WD_ITEMS.pop('Q900002', None)
        H.WEB_ENTITIES.pop('https://www.wikidata.org/wiki/Q900003', None)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_about3251():
    """Credits Importer 3.251.0 (collected items Z-ABOUTREC, Z-ABOUTPLACE, Z-IMPROVABOUT, Z-ABOUTMARK; rules S648 – S651): the "about" texts of "Sun"
    (Dreamtime) and of Diles Que No Me Maten.
    A) "Sun": "Originally written and recorded in Brisbane, Australia 2012" – Brisbane written in (the works) and recorded in (the recordings), the
       row "From the “about” text" with ⓘ – the sentence.
    B) "La vida de alguien más": "Este Disco lo compusimos en Xalapa y lo grabamos durante la neonormalidad. …" – Xalapa composed in.
    C) "Cayó de su gloria el diablo": "Esta canción fue improvisada en su totalidad" – each of the three tracks marked "improvisation" (since 3.321.0,
       S887, Andrés Lupone of the credits a composer of the tracks too – his marks quote the same sentence).
    D) S648 – S651 off: no Brisbane, no Xalapa, no mark."""
    import json as _json
    sun = _json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'sun3250.json'), encoding='utf-8'))
    VIDA = ('Este Disco lo compusimos en Xalapa y lo grabamos durante la neonormalidad. Es un album donde pusimos los sentimientos engendrados en una larga '
            'amistad y cuenta la historia de otra persona. \nUna persona que se vuelve otra. Que se libera de sí. \n"Hoy es un día cualquiera pero yo ya no soy yo"')
    CAYO = 'Esta canción fue improvisada en su totalidad \n\nI, II, III por el diablo y todos sus amigos'
    BAND = 'Diles Que No Me Maten'
    MARKS = lambda pg: [pg.evaluate("[...document.querySelectorAll('[data-el=about-from] .dci-info')].map(x => x.title)"),  # noqa: E731
                        pg.evaluate("window.__S.mbTracks.map(t => t.idx)")]
    IMPROV = lambda pg: pg.evaluate("[...document.querySelectorAll('.dci-improv-mark')].map(x => x.title)")  # noqa: E731
    types = lambda o, n: sorted(r[2] for r in _rows(o, n))  # noqa: E731
    results = []
    with sync_playwright() as p:
        a = bc3222(p, sun['url'], 'Zac Anderson (guitar, vocals)', sun['about'], titles=sun['titles'], media_format='12" Vinyl', band='Dreamtime', page='Dreamtime', act=MARKS)
        print('A)', [(r[0], r[1], r[2]) for r in a['rows']], a['act'][0])
        results.append(types(a, 'Brisbane') == ['recorded in', 'written in'] and any('Originally written and recorded in Brisbane' in t for t in a['act'][0]) and not a['errs'])
        b = bc3222(p, 'https://dilesquenomematen.bandcamp.com/album/la-vida-de-alguien-m-s-2', 'Bajo - Mabe Fratti', VIDA, titles=[f'T{i}' for i in range(1, 10)], band=BAND, page=BAND)
        print('B)', [(r[0], r[1], r[2]) for r in b['rows']])
        results.append(types(b, 'Xalapa') == ['composed in'] and not b['errs'])
        c = bc3222(p, 'https://dilesquenomematen.bandcamp.com/album/cay-de-su-gloria-el-diablo', 'Andrés Lupone - Bajo', CAYO,
                   titles=['Cayó de su Gloria el Diablo I', 'Cayó de su Gloria el Diablo II', 'Cayó de su Gloria el Diablo III'], band=BAND, page=BAND, act=IMPROV)
        print('C)', c['act'])
        results.append(len(c['act']) >= 3 and all('improvisada en su totalidad' in t for t in c['act']) and not c['errs'])
        off = ['S648', 'S649', 'S650', 'S651']
        d1 = bc3222(p, sun['url'], 'Zac Anderson (guitar, vocals)', sun['about'], titles=sun['titles'], media_format='12" Vinyl', band='Dreamtime', page='Dreamtime', off=off)
        d2 = bc3222(p, 'https://dilesquenomematen.bandcamp.com/album/la-vida-de-alguien-m-s-2', 'Bajo - Mabe Fratti', VIDA, titles=[f'T{i}' for i in range(1, 10)], band=BAND, page=BAND, off=off)
        d3 = bc3222(p, 'https://dilesquenomematen.bandcamp.com/album/cay-de-su-gloria-el-diablo', 'Andrés Lupone - Bajo', CAYO,
                    titles=['Cayó de su Gloria el Diablo I', 'Cayó de su Gloria el Diablo II', 'Cayó de su Gloria el Diablo III'], band=BAND, page=BAND, act=IMPROV, off=off)
        print('D)', _rows(d1, 'Brisbane'), _rows(d2, 'Xalapa'), d3['act'])
        results.append(not _rows(d1, 'Brisbane') and not _rows(d2, 'Xalapa') and not d3['act'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_edition3252():
    """Credits Importer 3.252.0 (collected item Z-EDITIONART; rule S652): "Second edition pressing artwork by Meg Adamson" of the Bandcamp album "Sun" –
    Bandcamp lists four editions but shows one front artwork; whether this release is that edition is asked at the entry.
    A) As a 12" vinyl: the row held (not staged), the question worded by the format ("Is this release (12\" Vinyl) that edition?"), a suggestion
       (may, yellow); 🖼 shows Bandcamp's front artwork (350 px, "_2"), the photos of the two vinyl editions (210 px, "_9" – not those of the CD and
       the cassette) and the cover of the Cover Art Archive (its 250 px thumbnail); "Yes": artwork on the release without the credit "second edition
       pressing", logged; "Ask again": back on Skip with the credit.
    B) As a digital release without images in the Cover Art Archive: "Is it the front artwork Bandcamp shows now – the cover of this digital release?",
       no column of the editions' photos, "No front cover in the Cover Art Archive."; "No": left out, said at the entry; "↻ Repeat import" → "Keep my
       changes": still answered "No" (no question); → "Start afresh": asked again.
    C) S652 off: artwork with the credit "second edition pressing", no question."""
    import json as _json
    sun = _json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'sun3250.json'), encoding='utf-8'))
    for k, n in enumerate(['sitar', 'whistle', 'organ']):
        H.attr(9650 + k, n, 14, 14)
    pkgs = [dict(x) for x in sun['packages']]
    for x, ids in zip(pkgs, ([111], [222, 223], [333], [444])):
        x['arts'] = [{'image_id': i} for i in ids]
    NOTE = "[...document.querySelectorAll('[data-el=edition]')].map(x => x.textContent.replace(/\\s+/g, ' ').trim())"
    ED = "window.__S.rows.filter(r => r.edAsk).map(r => [r.level, r.roleCredit || '', r.edAnswer || ''])"
    LOG = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent).filter(t => /Artwork of an edition/.test(t))"

    def tip(pg):
        pg.locator('[data-el=edition] .dci-edtip-btn').first.click()
        H.wait_for(pg, "!/Loading the cover/.test((document.getElementById('dci-infotip') || {}).innerHTML || 'Loading the cover')", 15)
        html = pg.evaluate("document.getElementById('dci-infotip').innerHTML")
        pg.locator('[data-el=edition] .dci-edtip-btn').first.click()
        return html

    def act_a(pg):
        out = {'note': pg.evaluate(NOTE), 'yell': pg.evaluate("(window.__S.yellList || []).filter(x => x.kind === 'edition').map(x => x.cls)"), 'ed': pg.evaluate(ED), 'tip': tip(pg)}
        # (3.289.0, S754) the question of an edition is a question of the entry's list (may)
        out['task'] = pg.evaluate("[...document.querySelectorAll('[data-el=edition]')].map(x => { const t = x.closest('.dci-task-box'); return t ? t.dataset.task + ' ' + t.className : ''; })")
        pg.locator('[data-el=edition] [data-act=edition-yes]').first.click()
        H.wait_still(pg, "document.body.innerHTML", 10, 200)
        out['yes'] = pg.evaluate(ED)
        out['note2'] = pg.evaluate(NOTE)
        out['log'] = pg.evaluate(LOG)
        pg.locator('[data-el=edition] [data-act=edition-again]').first.click()
        H.wait_still(pg, "document.body.innerHTML", 10, 200)
        out['again'] = pg.evaluate(ED)
        return out

    def repeat(pg, how):
        n = pg.evaluate("[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length")
        pg.click('[data-el=source] [data-act=repeat-open]')
        H.settle(pg, 200)
        pg.evaluate(f"document.querySelector('[data-el=repeat] input[data-f=repeat-keep][value={how}]').click()")
        pg.click('[data-el=repeat] [data-act=repeat-do]')
        H.wait_for(pg, f"[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length > {n}", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 300)
        return [pg.evaluate(ED), pg.evaluate(NOTE)]

    def act_b(pg):
        out = {'note': pg.evaluate(NOTE), 'tip': tip(pg)}
        pg.locator('[data-el=edition] [data-act=edition-no]').first.click()
        H.wait_still(pg, "document.body.innerHTML", 10, 200)
        out['no'] = [pg.evaluate(ED), pg.evaluate(NOTE)]
        out['keep'] = repeat(pg, 'keep')
        out['fresh'] = repeat(pg, 'fresh')
        return out
    results = []
    cov0 = list(H.COVER_ART)
    try:
        with sync_playwright() as p:
            H.COVER_ART[:] = [(7001, ['Front'], '', 600, 600)]
            a = bc3222(p, sun['url'], sun['credits'], sun['about'], titles=sun['titles'], packages=pkgs, media_format='12" Vinyl', band='Dreamtime', page='Dreamtime',
                       act=act_a, extra={'art_id': 4242})
            x = a['act']
            print('A)', x['note'], x['yell'], x['ed'], x['yes'], x['note2'], x['log'], x['again'])
            print('   tip:', x['tip'][:900])
            results.append(not _rows(a, 'Meg Adamson') and len(x['note']) == 1 and 'Is this release (12" Vinyl) that edition?' in x['note'][0] and x['yell'] == ['can'] and x['task'] == ['edition dci-task dci-task-can dci-task-box']
                           and x['ed'] == [['skip', 'second edition pressing', '']] and 'a0000004242_2.jpg' in x['tip'] and '0000000111_9.jpg' in x['tip'] and '0000000222_9.jpg' in x['tip']
                           and '0000000333_9.jpg' not in x['tip'] and '0000000444_9.jpg' not in x['tip'] and '7001-250.jpg' in x['tip']
                           and x['yes'] == [['release', '', 'yes']] and 'This release has the artwork' in x['note2'][0] and len(x['log']) == 1
                           and x['again'] == [['skip', 'second edition pressing', '']] and not a['errs'])
            H.COVER_ART[:] = []
            b = bc3222(p, sun['url'], sun['credits'], sun['about'], titles=sun['titles'], packages=pkgs, media_format='Digital Media', band='Dreamtime', page='Dreamtime',
                       act=act_b, extra={'art_id': 4242})
            y = b['act']
            print('B)', y['note'], y['no'], y['keep'], y['fresh'])
            print('   tip:', y['tip'][:600])
            results.append(len(y['note']) == 1 and 'the cover of this digital release?' in y['note'][0] and 'dci-edtip-pkg' not in y['tip'] and 'No front cover in the Cover Art Archive.' in y['tip']
                           and y['no'][0] == [['skip', 'second edition pressing', 'no']] and 'left out' in y['no'][1][0] and y['keep'][0] == [['skip', 'second edition pressing', 'no']] and 'left out' in y['keep'][1][0]
                           and y['fresh'][0] == [['skip', 'second edition pressing', '']] and 'digital release?' in y['fresh'][1][0] and not b['errs'])
            c = bc3222(p, sun['url'], sun['credits'], sun['about'], titles=sun['titles'], packages=pkgs, media_format='12" Vinyl', band='Dreamtime', page='Dreamtime',
                       act=lambda pg: pg.evaluate(NOTE), extra={'art_id': 4242}, off=['S652'])
            print('C)', [(r[2], r[3], r[6]) for r in _rows(c, 'Meg Adamson')], c['act'])
            results.append([(r[3], r[6]) for r in _rows(c, 'Meg Adamson')] == [('release', 'second edition pressing')] and not c['act'] and not c['errs'])
    finally:
        H.COVER_ART[:] = cov0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_mustgate3252():
    """Credits Importer 3.252.0 (collected item Z-MUSTGATE; rule S653): "Stage in the relationship editor" waits while questions that must be answered
    (orange) are open.
    A) "Sun" with entries not linked to MusicBrainz (must): the button says how many ("open questions: n"); a click stages nothing – the message
       "Not staged yet: …", the log "Stage waits: …", the first question shown.
    B) ⚙ Settings → Staging "Stage with open questions (must)" on: staged (the rows with an open question left out, as before); the button says nothing.
    C) S653 off: staged."""
    import json as _json
    sun = _json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'sun3250.json'), encoding='utf-8'))
    for k, n in enumerate(['sitar', 'whistle', 'organ']):
        H.attr(9650 + k, n, 14, 14)
    BTN = "(() => { const b = document.querySelector('[data-act=apply]'); return [b.dataset.must || '', b.title || '', b.classList.contains('dci-apply-wait')]; })()"
    DONE = "[...document.querySelectorAll('#dci-log li')].filter(li => /Staging complete/.test(li.textContent)).length"

    def act_a(pg):
        out = {'btn': pg.evaluate(BTN)}
        pg.click('[data-act=apply]')
        H.wait_still(pg, "document.querySelectorAll('#dci-log li').length", 10, 400)
        out['msg'] = pg.evaluate("[...document.querySelectorAll('[data-msgkey=\"msg.stageMust\"]')].map(x => x.textContent).filter(t => /Not staged yet/.test(t))")
        out['log'] = pg.evaluate("[...document.querySelectorAll('#dci-log li')].map(li => li.textContent).filter(t => /Stage waits/.test(t))")
        out['done'] = pg.evaluate(DONE)
        out['mark'] = pg.evaluate("document.querySelectorAll('.dci-yell-must').length")
        H.open_settings(pg, 'staging')
        out['cb'] = pg.evaluate("!!document.querySelector('[data-el=settings] [data-f=stage-open-must]')")
        pg.evaluate("document.querySelector('[data-el=settings] [data-f=stage-open-must]').click()")
        pg.locator('.dci-head [data-act=settings-open]').evaluate('b => b.click()')
        H.wait_still(pg, "document.body.innerHTML", 10, 200)
        out['btn2'] = pg.evaluate(BTN)
        out['staged'] = H.stage(pg, 40)
        out['done2'] = pg.evaluate(DONE)
        return out
    results = []
    must0 = H.STAGE_OPEN_MUST
    H.STAGE_OPEN_MUST = None  # (the gate as the script has it; the older cases stage with open questions)
    try:
        with sync_playwright() as p:
            a = bc3222(p, sun['url'], sun['credits'], sun['about'], titles=sun['titles'], packages=sun['packages'], media_format='12" Vinyl', band='Dreamtime', page='Dreamtime',
                       act=act_a)
            x = a['act']
            print('A/B)', x)
            results.append(x['btn'][0].startswith('open questions: ') and x['btn'][2] and 'questions that must be answered' in x['btn'][1] and len(x['msg']) == 1 and len(x['log']) == 1
                           and x['done'] == 0 and x['mark'] > 0 and x['cb'] and x['btn2'] == ['', '', False] and x['staged'] and x['done2'] == 1 and not a['errs'])
            c = bc3222(p, sun['url'], sun['credits'], sun['about'], titles=sun['titles'], packages=sun['packages'], media_format='12" Vinyl', band='Dreamtime', page='Dreamtime',
                       act=lambda pg: [pg.evaluate(BTN), H.stage(pg, 40)], off=['S653'])
            print('C)', c['act'])
            results.append(c['act'][0] == ['', '', False] and c['act'][1] and not c['errs'])
    finally:
        H.STAGE_OPEN_MUST = must0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_reldist3271():
    """Credits Importer 3.271.0 (collected items Z-RELDIST, Z-AMESBLEUES, Z-DRONEHEAD; rules S707 – S709, W010, W011): the credits of "First Meditations
    on John Coltrane" (Muriel Grossmann, Bandcamp) – "Muriel Grossmann - Tenor Saxophone", "Radomir Milojkovic - Guitar", "Drone Orchestra. Muriel - Bowed
    Bass, Harmonium, Tibetian Bells, Percussion, Tambura", "℗ & © 2026 DreamlandRecords" –, the text of its edition "Vinyl LP": "Released by
    DreamlandRecords & Distributed by RR GEMS Records ©".
    A) Digital Media: nothing not recognized; DreamlandRecords ℗ and © for all (the album's credits name them); RR GEMS Records distributed held on Skip
       ("Vinyl LP"); its line among those left out with "＋ To the dashboard" – a click: the row on the release, the line "✓ in the dashboard".
       "Muriel" an entry of its own (the heading not part of the name): bowed bass → double bass credited "bowed bass" (W010), "Tibetian Bells" → bell
       credited "Tibetan bells" (W011); the question "“Muriel” (under the heading “Drone Orchestra”) – Muriel Grossmann of this lineup?" – "Join with
       Muriel Grossmann": one entry Muriel Grossmann with all six instruments.
    B) 12" Vinyl: RR GEMS Records distributed at once, no line left out.
    C) The text of an edition of "Âmes Bleues" (Carton Records): "12\" black vinyl | Âmes Bleues" left out as the edition, "comes with a two-sided
       insert with lyrics & illustrations" as about the package; Florence Giroud's illustration ("drawings") and liner notes ("texts", S708) held with
       "Take" for the digital release.
    D) S707 – S709 off: the line of the edition not recognized, an entry "Drone Orchestra. Muriel" (as until 3.270.0)."""
    ALBUM = 'https://testband.bandcamp.com/album/first-meditations'
    CREDITS = ('Muriel Grossmann - Tenor Saxophone\nRadomir Milojkovic - Guitar\n\nDrone Orchestra. Muriel - Bowed Bass, Harmonium, Tibetian Bells, Percussion, Tambura\n\n'
               '℗ & © 2026 DreamlandRecords')
    PKG = [{'type_name': 'Vinyl LP', 'title': 'Vinyl LP', 'description': 'Released by DreamlandRecords & Distributed by RR GEMS Records ©'}]
    TITLES = ['Love', 'Compassion', 'Joy', 'Consequences', 'Serenity', 'Consequences alt take 3', 'Consequences alt take 6']
    AMES = ('12" black vinyl | Âmes Bleues\n Record/Vinyl + Digital Album\n\nlimited edition of 500 vinyls\n'
            'comes with a two-sided insert with lyrics & illustrations | drawings & texts by Florence Giroud\n')
    LINE = 'Released by DreamlandRecords & Distributed by RR GEMS Records ©'
    GROUPS = """Object.fromEntries([...window.__S.artists.values()].filter(a => window.__S.rows.some(r => r.artistKey === a.key)).map(a => [a.name,
      window.__S.rows.filter(r => r.artistKey === a.key).map(r => [r.raw, r.level, r.primaryText || '', r.roleCredit || r.credit || '', r.pkgAsk || ''])]))"""
    IGN = "[...document.querySelectorAll('.dci-ignored li')].map(li => li.textContent.replace(/\\s+/g, ' ').trim()).filter(t => /dashboard/.test(t))"
    NEW = ['tenor saxophone', 'harmonium', 'tambura', 'bell', 'double bass']
    for k, n in enumerate(NEW):
        H.attr(9620 + k, n, 14, 14)
    results = []

    def act(pg):
        g0, ign0 = pg.evaluate(GROUPS), pg.evaluate(IGN)
        fnl = pg.evaluate("[...document.querySelectorAll('[data-el=fnlineup]')].map(x => x.textContent.replace(/\\s+/g, ' ').trim())")
        # (3.289.0, S754) a question of the entry's list (may)
        fnl_task = pg.evaluate("[...document.querySelectorAll('[data-el=fnlineup]')].map(x => { const t = x.closest('.dci-task-box'); return t ? t.dataset.task + ' ' + t.className : ''; })")
        pg.evaluate("document.querySelector('[data-el=ign-take]').click()")
        H.settle(pg, 600)
        g1, ign1 = pg.evaluate(GROUPS), pg.evaluate(IGN)
        pg.click('[data-el=fnlineup] [data-act=fnl-join]')
        H.settle(pg, 800)
        return {'g0': g0, 'ign0': ign0, 'fnl': fnl, 'fnl_task': fnl_task, 'g1': g1, 'ign1': ign1, 'g2': pg.evaluate(GROUPS)}
    try:
        with sync_playwright() as p:
            o = bc3222(p, ALBUM, CREDITS, packages=PKG, titles=TITLES, act=act)
            a = o['act']
            print('A)', o['unrec'], '\n  ', a['g0'], '\n   Liste:', a['ign0'], '| Frage:', a['fnl'], '\n   ＋:', a['g1'].get('RR GEMS Records'), a['ign1'])
            print('   vereint:', a['g2'].get('Muriel Grossmann'), 'Muriel' in a['g2'], o['errs'])
            mu = {r[0]: r for r in a['g0'].get('Muriel', [])}
            results.append(o['unrec'] == [] and [r[1] for r in a['g0'].get('DreamlandRecords', [])] == ['release', 'release']
                           and a['g0'].get('RR GEMS Records') == [['Distributed By', 'skip', '', '', 'Vinyl LP']]
                           and len(a['ign0']) == 1 and a['ign0'][0].startswith(LINE) and a['ign0'][0].endswith('＋ To the dashboard')
                           and mu.get('Bowed Bass', [''] * 4)[2:4] == ['double bass', 'bowed bass'] and mu.get('Tibetian Bells', [''] * 4)[2:4] == ['bell', 'Tibetan bells']
                           and a['fnl'] == ['“Muriel” (under “Drone Orchestra”): the same person as Muriel Grossmann in this lineup? Join with Muriel Grossmann No'] and a['fnl_task'] == ['fnl dci-task dci-task-can dci-task-box']
                           and a['g1'].get('RR GEMS Records', [['', '']])[0][1] == 'release' and len(a['ign1']) == 1 and a['ign1'][0].endswith('✓ in the dashboard')
                           and 'Muriel' not in a['g2'] and len(a['g2'].get('Muriel Grossmann', [])) == 6 and not o['errs'])
            b = bc3222(p, ALBUM, CREDITS, packages=PKG, titles=TITLES, media_format='12" Vinyl', act=lambda pg: {'g': pg.evaluate(GROUPS), 'ign': pg.evaluate(IGN)})
            print('B)', b['act']['g'].get('RR GEMS Records'), b['act']['ign'], b['ign'])
            results.append(b['act']['g'].get('RR GEMS Records', [['', '']])[0][1] == 'release' and b['act']['ign'] == [] and not [x for x in b['ign'] if x[1] == 'medium'] and not b['errs'])
            c = bc3222(p, ALBUM, 'Jane Doe - piano', packages=[{'type_name': 'Vinyl LP', 'title': '12" black vinyl', 'description': AMES}], titles=TITLES,
                       act=lambda pg: {'g': pg.evaluate(GROUPS)})
            fg = c['act']['g'].get('Florence Giroud', [])
            print('C)', c['ign'], c['unrec'], fg)
            results.append(['Vinyl LP: 12" black vinyl | Âmes Bleues', 'edition'] in c['ign'] and ['Vinyl LP: comes with a two-sided insert with lyrics & illustrations', 'package'] in c['ign']
                           and c['unrec'] == [] and len(fg) == 2 and all(r[1] == 'skip' and r[4] == 'Vinyl LP' for r in fg) and not c['errs'])
            d = bc3222(p, ALBUM, CREDITS, packages=PKG, titles=TITLES, off=['S707', 'S708', 'S709'], act=lambda pg: {'g': pg.evaluate(GROUPS)})
            print('D) aus:', d['unrec'], list(d['act']['g']))
            results.append(any(u.endswith(LINE) for u in d['unrec']) and 'Drone Orchestra. Muriel' in d['act']['g'] and not d['errs'])
    finally:
        for k in range(len(NEW)):
            H.ATTRS.pop(9620 + k, None)
        H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_placeinst3272():
    """Credits Importer 3.272.0 (collected items Instrumentzeile A, Z-PLACEINST, Z-DRONEPLACE; rules S711, S712): the places of "First Meditations on
    John Coltrane" – "Recorded at Abbey Road Studios", "Drone Orchestra recorded at DreamlandRecords Studios" (the heading above "Muriel", S709),
    "Harmonium recorded at Studio Three", "Additionally recorded at Studio Four".
    A) Abbey Road Studios "recorded at" as until now; DreamlandRecords Studios with the instruments of the heading's credits – double bass credited
       "bowed bass" (W010) the first, harmonium, bell credited "Tibetan bells" (W011), percussion, tambura more instruments of the same relationship –,
       the heading kept for the edit note; Studio Three with the harmonium (no longer its credit); Studio Four "additional".
    B) The row of DreamlandRecords Studios as MusicBrainz's dialog: the credit of its instrument, each more instrument with its credit, "⤴" and "×",
       "＋ Instrument", the vocal field. "⤴" at the harmonium: a row of its own (harmonium, the same place, the same tracks), the instrument gone from the
       first; "×" at the tambura: gone; "＋ Instrument": an empty field more.
    C) S711, S712 off: no instruments at the places, nothing "additional" (as until 3.271.0)."""
    ALBUM = 'https://testband.bandcamp.com/album/first-meditations'
    CREDITS = ('Muriel Grossmann - Tenor Saxophone\nRadomir Milojkovic - Guitar\n\nDrone Orchestra. Muriel - Bowed Bass, Harmonium, Tibetian Bells, Percussion, Tambura\n\n'
               'Recorded at Abbey Road Studios\nDrone Orchestra recorded at DreamlandRecords Studios\nHarmonium recorded at Studio Three\n'
               'Additionally recorded at Studio Four')
    TITLES = ['Love', 'Compassion', 'Joy', 'Consequences']
    PLACES = ['Abbey Road Studios', 'DreamlandRecords Studios', 'Studio Three', 'Studio Four']
    GROUPS = """((names) => Object.fromEntries(names.map(n => [n, window.__S.rows.filter(r => (window.__S.artists.get(r.artistKey) || {}).name === n)
      .map(r => [r.raw, r.level, r.primaryText || '', r.roleCredit || '', (r.moreInsts || []).map(m => m.text + (m.credit ? ' “' + m.credit + '”' : '')).join(', '),
        [...(r.flags || [])].join(','), r.heading || '', [...r.tracks].length])])))""" + f"({PLACES!r})"
    NEW = ['tenor saxophone', 'harmonium', 'tambura', 'bell', 'double bass']
    for k, n in enumerate(NEW):
        H.attr(9620 + k, n, 14, 14)
    results = []

    def act(pg):
        g0 = pg.evaluate(GROUPS)
        rid = pg.evaluate("(window.__S.rows.find(r => (window.__S.artists.get(r.artistKey) || {}).name === 'DreamlandRecords Studios') || {}).id")
        sel = f'#dci-overlay tr[data-row="{rid}"]'
        pg.evaluate(f"document.querySelector('{sel}').scrollIntoView()")
        cell = pg.evaluate(f"""(() => {{ const t = document.querySelector('{sel}'); return t ? {{
          credit: (t.querySelector('[data-f=role-credit]') || {{}}).value, more: [...t.querySelectorAll('[data-f=more-inst]')].map(i => i.value),
          credits: [...t.querySelectorAll('[data-f=more-inst-credit]')].map(i => i.value), own: t.querySelectorAll('[data-act=inst-own-row]').length,
          del: t.querySelectorAll('[data-act=inst-del]').length, add: (t.querySelector('[data-act=inst-add]') || {{}}).textContent || '',
          vocal: !!t.querySelector('[data-f=vocal]') }} : null; }})()""")
        pg.click(f'{sel} [data-act=inst-own-row][data-k="0"]')
        H.settle(pg, 600)
        g1 = pg.evaluate(GROUPS)
        pg.click(f'#dci-overlay tr[data-row="{rid}"] [data-act=inst-del][data-k="2"]')
        H.settle(pg, 400)
        pg.click(f'#dci-overlay tr[data-row="{rid}"] [data-act=inst-add]')
        H.settle(pg, 400)
        more2 = pg.evaluate(f"[...document.querySelectorAll('#dci-overlay tr[data-row=\"{rid}\"] [data-f=more-inst]')].map(i => i.value)")
        return {'g0': g0, 'cell': cell, 'g1': g1, 'more2': more2}
    try:
        with sync_playwright() as p:
            o = bc3222(p, ALBUM, CREDITS, titles=TITLES, act=act)
            a = o['act']
            print('A)', o['unrec'], '\n  ', a['g0'], o['errs'])
            g = a['g0']
            results.append(o['unrec'] == [] and g.get('Abbey Road Studios') == [['Recorded At', 'recording', '', '', '', '', '', 4]]
                           and g.get('DreamlandRecords Studios') == [['Recorded At', 'recording', 'double bass', 'bowed bass', 'harmonium, bell “Tibetan bells”, percussion, tambura', '', 'Drone Orchestra', 4]]
                           and g.get('Studio Three') == [['Recorded At', 'recording', 'harmonium', '', '', '', '', 4]]
                           and g.get('Studio Four') == [['Recorded At', 'recording', '', '', '', 'additional', '', 4]] and not o['errs'])
            print('B)', a['cell'], '\n   ⤴:', a['g1'].get('DreamlandRecords Studios'), '\n   × ＋:', a['more2'])
            dr = a['g1'].get('DreamlandRecords Studios', [])
            results.append(a['cell'] == {'credit': 'bowed bass', 'more': ['harmonium', 'bell', 'percussion', 'tambura'], 'credits': ['', 'Tibetan bells', '', ''],
                                         'own': 4, 'del': 4, 'add': '＋ Instrument', 'vocal': True}
                           and len(dr) == 2 and dr[0][2] == 'double bass' and dr[0][4] == 'bell “Tibetan bells”, percussion, tambura'
                           and dr[1][2] == 'harmonium' and dr[1][4] == '' and dr[1][7] == 4
                           and a['more2'] == ['bell', 'percussion', ''])
            c = bc3222(p, ALBUM, CREDITS, titles=TITLES, off=['S711', 'S712'], act=lambda pg: {'g': pg.evaluate(GROUPS)})
            gc = c['act']['g']
            print('C) aus:', gc)
            results.append(not any(r[2] or r[4] or 'additional' in r[5] for rows in gc.values() for r in rows) and not c['errs'])
    finally:
        for k in range(len(NEW)):
            H.ATTRS.pop(9620 + k, None)
        H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_hammond3273():
    """Credits Importer 3.273.0 (collected item Z-HAMMOND; rule S719): every Hammond organ is MusicBrainz's "Hammond organ", credited "Hammond <model>
    organ" as MusicBrainz writes it when it names a model (3.274.0; 3.273.0: as written) – the personnel of "First Meditations on John Coltrane":
    "Abel Boquera - Hammond B3 Organ".
    A) "Hammond B3 Organ" → Hammond organ "Hammond B3 organ" (until 3.272.0 organ); "Hammond B-3 organ" → "Hammond B-3 organ"; "Hammond C3, Piano" →
       Hammond organ "Hammond C3 organ" and piano; "Hammond Organ" and "Hammond" → Hammond organ without a credit; "HAMMOND B3 ORGAN" and
       "Organ [Hammond b3]" → "Hammond B3 organ".
    B) S719 off: "Hammond B3 Organ" an organ as before."""
    ALBUM = 'https://testband.bandcamp.com/album/first-meditations'
    CREDITS = ('Abel Boquera - Hammond B3 Organ\nJohn Roe - Hammond B-3 organ\nAnn Poe - Hammond C3, Piano\n'
               'Jane Doe - Hammond Organ\nJim Moe - Hammond\nJoe Caps - HAMMOND B3 ORGAN\nKim Lo - Organ [Hammond b3]')
    H.attr(9700, 'organ', 14, 14)
    H.attr(9701, 'Hammond organ', 14, 9700)
    ROWS = """Object.fromEntries([...window.__S.artists.values()].map(a => [a.name, window.__S.rows.filter(r => r.artistKey === a.key).map(r => [r.primaryText || '', r.roleCredit || ''])]))"""
    results = []
    try:
        with sync_playwright() as p:
            o = bc3222(p, ALBUM, CREDITS, act=lambda pg: pg.evaluate(ROWS))
            g = o['act']
            print('A)', o['unrec'], g, o['errs'])
            results.append(o['unrec'] == [] and g.get('Abel Boquera') == [['Hammond organ', 'Hammond B3 organ']] and g.get('John Roe') == [['Hammond organ', 'Hammond B-3 organ']]
                           and g.get('Ann Poe') == [['Hammond organ', 'Hammond C3 organ'], ['piano', '']] and g.get('Jane Doe') == [['Hammond organ', '']]
                           and g.get('Jim Moe') == [['Hammond organ', '']] and g.get('Joe Caps') == [['Hammond organ', 'Hammond B3 organ']]
                           and g.get('Kim Lo') == [['Hammond organ', 'Hammond B3 organ']] and not o['errs'])
            c = bc3222(p, ALBUM, CREDITS, off=['S719'], act=lambda pg: pg.evaluate(ROWS))
            print('B) aus:', c['act'].get('Abel Boquera'))
            results.append((c['act'].get('Abel Boquera') or [['']])[0][0] == 'organ' and not c['errs'])
    finally:
        H.ATTRS.pop(9700, None)
        H.ATTRS.pop(9701, None)
        H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


MEGIAPA_CREDITS = """Aankha Neal - additional vocals (5,13)
Ahmad Muhammad - piano, Juno (3, 4, 8, 13,14)
Aisha Mars - flute (5)
Allakoi "Mic Holden" Peete - percussion (3, 5, 7, 9, 13)
Blvck Spvde - additional vocals (13)
Dave Vettraino - additional production (11)
ghalani of Greenwood - bass (3, 7, 8, 9), additional bass (11)
Juliana Markwardt - vocal sample (2)
megiapa - production (2-14), vocals (1-14)
Mekala Session - drums / drum sample (2, 11,13)
Mocky - additional arrangement (13)
Telemakus - additional vocals,Rhodes, synths,harp (8)
10.4 ROG - instrumental production (1)
Will Miller - trumpet, EVI, additional piano (7)

All compositions and lyrics by megiapa except:

Open Your Eyes
Written by megiapa
Produced by 10.4 ROG

Dreaming About You
Written by Kevin Toney
Originally performed by The Blackbyrds

( ( on the spaceway ) )
End quote from Space Is the Place by Sun Ra

Black Gold of the Sun
Written by Charles Stepney and Richard Rudolph
Originally performed by The New Rotary Connection

Recorded and produced by megiapa between Chicago and Los Angeles

Additional recording by Viraj Gandhi at Chakram's Aarti HQ
Mixed by megiapa and Dave Vettraino
Mastered by David Allen
Artwork and photos by megiapa
"""


def case_megiapa3279():
    """Credits Importer 3.279.0 (collected items F-GENERALVSTRACKS, F-EXCEPTQUOTE, F-COVERNOTE, F-SUPPANV, F-SUPPDETAILROW, F-UNKNOWNTRACK;
    rules S726 – S731): megiapa – "Intentions", Bandcamp's credits (14 tracks; MusicBrainz has a 15th, "[unknown]") and Discogs added.
    A) "megiapa - production (2-14)" and, further down, "Recorded and produced by megiapa between Chicago and Los Angeles": the producer of
       tracks 2–14 only (track 1: "Produced by 10.4 ROG"); the credit without tracks listed as left out. Recorded by: all tracks.
    B) "All compositions and lyrics by megiapa except:" – "( ( on the spaceway ) )" has only a quote below it: megiapa composed track 4 too
       (not 3 and 5, written by others; track 1 "Written by megiapa").
    C) Track 15 "[unknown]" is not in Bandcamp's list: a message; "Take them off": recorded by on 1–14; "Put them back": 1–15. ([3.301.0] S768: one
       message with the count – "Bandcamp lists 14 tracks, MusicBrainz 15: track 15 is “[unknown]” …" – no "differs from the MusicBrainz release".)
    D) "＋ Source" Discogs: "Allakoi Peete" credited as "Allakoi "Mic Holden" Peete" and "Black Spade" as "Blvck Spvde" are the entries
       of Bandcamp (no "new entry"); "Bass [Additional]" (track 11) is the additional bass, the bass stays on 3, 7–9; the notes'
       "Originally performed by The Blackbyrds." is a cover, no performer.
    E) The rules off (S726 – S731): as until 3.278.0 – megiapa the producer of all 15, track 4 without a composer, no message, two new
       entries, The Blackbyrds a performer."""
    attrs = ['guitar', 'bass guitar', 'drums (drum set)', 'synthesizer', 'piano', 'percussion', 'vocals', 'bass', 'flute', 'sampler', 'trumpet', 'harp', 'Rhodes piano',
             'electric piano', 'wind synthesizer', 'electronic instruments', 'other instruments', 'harmonica', 'analog synthesizer']
    for k, n in enumerate(attrs):
        H.attr(9700 + k, n, 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    titles = ['Open Your Eyes', '.....!', 'Dreaming About You', '( ( on the spaceway ) )', 'Black Gold of the Sun', 'To Enjoy', 'Can’t Believe', 'on the spaceway (frfr)', 'My Baby',
              'wishing (u) well', '11.11', '(SMT)', 'Crashing Down', 'rising_outro', '[unknown]']
    rec0, titles0, fmt0, main0, ws0, dg0 = list(H.REC), list(H.TITLES), H.MEDIA_FORMAT, H.MAIN, H.ws_release, H.discogs_release
    H.REC[:] = [H.uid('bbbbbbbb', i) for i in range(1, len(titles) + 1)]
    H.TITLES[:] = titles
    H.MEDIA_FORMAT = 'Digital Media'
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    ALBUM = 'https://megiapatest.bandcamp.com/album/intentions'
    H.BC_PAGES[ALBUM] = H.bc_page({'artist': 'megiapa', 'current': {'title': 'Intentions', 'credits': MEGIAPA_CREDITS, 'about': ''}, 'packages': [],
                                   'trackinfo': [{'track_num': i + 1, 'title': t, 'duration': 180.0} for i, t in enumerate(titles[:14])]}, band='Test Label')

    def ws(full=False):
        d = ws0(full)
        d['relations'] = [{'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}}]
        return d
    pos = ['A1', 'A2', 'A3', 'A4', 'A5', 'A6', 'A7', 'B1', 'B2', 'B3', 'B4', 'B5', 'B6', 'B7', 'B8']
    ex = lambda name, role, i, tracks='', anv='': {'name': name, 'anv': anv, 'role': role, 'tracks': tracks, 'id': i, 'join': ''}  # noqa: E731

    def dg():
        return {'id': H.DISCOGS_ID, 'title': 'Intentions', 'country': 'US', 'year': 2026,
                'notes': 'All compositions and lyrics by megiapa except where noted.\nDreaming About You - Written by Kevin Toney. Originally performed by The Blackbyrds.\n'
                         'Black Gold Of The Sun - Written by Charles Stepney and Richard Rudolph. Originally performed by The New Rotary Connection.',
                'artists': [{'name': 'Megiapa', 'id': 7001, 'anv': '', 'role': '', 'join': ''}], 'genres': ['Hip Hop'], 'styles': [], 'labels': [], 'companies': [],
                'extraartists': [ex('Ghalani of Greenwood', 'Bass', 0, 'A3, A7, B1, B2'), ex('Ghalani of Greenwood', 'Bass [Additional]', 0, 'B4'),
                                 ex('Allakoi Peete', 'Percussion', 7005, 'A3, A5, A7, B2, B6', 'Allakoi "Mic Holden" Peete'),
                                 ex('10.4 Rog', 'Producer', 7007, 'A1'), ex('Megiapa', 'Producer', 7001, 'A2 to B7'),
                                 ex('Black Spade', 'Vocals [Additional Vocals]', 7010, 'B6', 'Blvck Spvde')],
                'tracklist': [{'position': pos[i], 'title': t if i < 14 else 'Unknown title', 'type_': 'track', 'duration': '3:00',
                               'extraartists': [ex('Kevin Toney', 'Written-By', 7012)] if i == 2 else []} for i, t in enumerate(titles)]}
    ROWS = "window.__S.rows.filter(r => r.level !== 'skip').map(r => [(window.__S.artists.get(r.artistKey) || {}).name, r.raw, (r.types || [])[0] || '', [...r.tracks].sort((a, b) => a - b).map(i => i + 1).join(','), r.supp ? 'S' : ''])"
    MSG = "[...document.querySelectorAll('#dci-overlay .dci-msg')].map(m => m.textContent.replace(/\\s+/g, ' ').trim()).filter(t => /unknown/.test(t))"
    T14, T15 = ','.join(str(i) for i in range(1, 15)), ','.join(str(i) for i in range(1, 16))
    results = []

    def run(p, off=()):
        H.ws_release, H.discogs_release = ws, dg
        H.RULES_OFF = list(off)
        try:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
        finally:
            H.RULES_OFF = []
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        rows = pg.evaluate(ROWS)
        of = lambda name, typ, rr=None: sorted(r[3] for r in (rr or rows) if r[0] == name and r[2] == typ)  # noqa: E731
        ign = pg.evaluate("((window.__S.release || {}).ignored || []).map(x => [x.text, x.why])")
        msg = pg.evaluate(MSG)
        differs = pg.evaluate("[...document.querySelectorAll('#dci-overlay .dci-msg')].map(m => m.textContent).filter(t => /differs from the MusicBrainz release/.test(t))")
        unk = None
        if msg and not off:
            pg.evaluate("document.querySelector('#dci-overlay [data-act=unk-off]').click()")
            H.wait_for(pg, "!!document.querySelector('#dci-overlay [data-act=unk-on]')", 10)
            r1 = of('megiapa', 'recording', pg.evaluate(ROWS))
            m1 = pg.evaluate(MSG)
            pg.evaluate("document.querySelector('#dci-overlay [data-act=unk-on]').click()")
            H.wait_for(pg, "!!document.querySelector('#dci-overlay [data-act=unk-off]')", 10)
            unk = [r1, of('megiapa', 'recording', pg.evaluate(ROWS)), pg.evaluate(MSG), m1]
        H.open_supp(pg)
        pg.fill('[data-f=supp-url]', f'https://www.discogs.com/release/{H.DISCOGS_ID}')
        pg.click('[data-act=supp-url]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Added source: /.test(li.textContent))", 120)
        H.wait_still(pg, "document.body.innerHTML", 15, 500)
        table = pg.evaluate("[...document.querySelectorAll('[data-el=supp] tr')].map(tr => tr.innerText.replace(/\\s+/g, ' ').trim()).filter(t => /^(new entry|more tracks|differs|new role)/.test(t)).map(t => t.slice(0, 60))")
        pg.evaluate("(() => { const x = document.querySelector('[data-act=supp-apply]'); if (x && !x.disabled) x.click(); })()")
        H.wait_still(pg, "document.body.innerHTML", 20, 600)
        rows2 = pg.evaluate(ROWS)
        b.close()
        return {'prod': of('megiapa', 'producer'), 'rec': of('megiapa', 'recording'), 'rog': of('10.4 Rog', 'producer'), 'comp': of('megiapa', 'composer'),
                'left': [x for x in ign if x[1] == 'generalBesideTracks'], 'msg': msg, 'differs': differs, 'unk': unk, 'table': table,
                'bass': sorted([r[1], r[3]] for r in rows2 if r[0] == 'ghalani of Greenwood'), 'new': sorted({r[0] for r in rows2 if r[4] == 'S'}), 'errs': errs}

    try:
        with sync_playwright() as p:
            a = run(p)
            print('A)', a['prod'], a['rec'], a['rog'], a['left'])
            results.append(a['prod'] == ['2,3,4,5,6,7,8,9,10,11,12,13,14'] and a['rec'] == [T15] and a['rog'] == ['1', '1'] and a['left'] == [['megiapa – Produced By', 'generalBesideTracks']])
            print('B)', a['comp'])
            results.append(a['comp'] == ['2,4,6,7,8,9,10,11,12,13,14'])
            print('C)', a['msg'], a['unk'])
            # ([3.301.0] S768: one message – the count of S030 in the message of S731, "differs …" no more)
            results.append(len(a['msg']) == 1 and a['msg'][0].startswith('Bandcamp lists 14 tracks, MusicBrainz 15: track 15 is “[unknown]” in MusicBrainz (a hidden track?); the other tracks are matched in order.')
                           and not a['differs'] and bool(a['unk']) and a['unk'][0] == [T14] and a['unk'][1] == [T15] and len(a['unk'][2]) == 1
                           and a['unk'][2][0].startswith('Bandcamp lists 14 tracks, MusicBrainz 15: track 15 is “[unknown]” in MusicBrainz (a hidden track?); the other')
                           and len(a['unk'][3]) == 1 and a['unk'][3][0].startswith('Bandcamp lists 14 tracks, MusicBrainz 15: track 15 is “[unknown]” in MusicBrainz (a hidden track?). The credits without tracks are off it.'))
            print('D)', a['table'], a['bass'], a['new'], a['errs'])
            results.append(not any(t.startswith('new entry') for t in a['table']) and a['bass'] == [['additional bass', '11'], ['bass', '3,7,8,9']] and a['new'] == [] and not a['errs'])
            e = run(p, off=['S726', 'S727', 'S728', 'S729', 'S730', 'S731'])
            print('E)', e['prod'], e['comp'], e['msg'], e['table'], e['bass'], e['new'], e['errs'])
            results.append(sorted(e['prod']) == sorted([T15, '2,3,4,5,6,7,8,9,10,11,12,13,14']) and e['comp'] == ['2,6,7,8,9,10,11,12,13,14'] and e['msg'] == []
                           and sum(t.startswith('new entry') for t in e['table']) >= 3 and ['bass', '3,7,8,9,11'] in e['bass'] and 'The Blackbyrds' in e['new'] and 'Allakoi Peete' in e['new'])
    finally:
        H.REC[:] = rec0
        H.TITLES[:] = titles0
        H.MEDIA_FORMAT, H.MAIN, H.ws_release, H.discogs_release = fmt0, main0, ws0, dg0
        H.BC_PAGES.pop(ALBUM, None)
        for k in range(len(attrs)):
            H.ATTRS.pop(9700 + k, None)
        H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_edition3302():
    """Credits Importer 3.302.0 (collected item F-DUPQUESTIONS; rule S775; S652): "Is this release that edition?" asks about the release – once.
    The Bandcamp album "Sun" with "Second edition pressing artwork by Meg Adamson" and "Second edition pressing design by Ann Test".
    A) As a 12" vinyl: asked at Meg Adamson; Ann Test says "The question about this edition is asked at “Meg Adamson” – its answer counts here
       too."; the list of questions counts it once.
    B) "Yes" at Meg Adamson: both rows answered "yes" (on the release, without the credit "second edition pressing").
    C) S775 off: asked at both entries, as until 3.301.0."""
    import json as _json
    sun = _json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'sun3250.json'), encoding='utf-8'))
    for k, n in enumerate(['sitar', 'whistle', 'organ']):
        H.attr(9650 + k, n, 14, 14)
    credits = sun['credits'].replace('Second edition pressing artwork by Meg Adamson', 'Second edition pressing artwork by Meg Adamson\nSecond edition pressing design by Ann Test')
    NOTE = "[...document.querySelectorAll('[data-el=edition], [data-el=edition-elsewhere]')].map(x => [x.dataset.el, (window.__S.artists.get((window.__S.rows.find(r => String(r.id) === x.dataset.row) || {}).artistKey) || {}).name, x.textContent.replace(/\\s+/g, ' ').trim()])"
    ED = "window.__S.rows.filter(r => r.edAsk).map(r => [(window.__S.artists.get(r.artistKey) || {}).name, r.level, r.roleCredit || '', r.edAnswer || ''])"
    YELL = "(window.__S.yellList || []).filter(x => x.kind === 'edition').map(x => x.cls)"

    def act(pg):
        out = {'note': pg.evaluate(NOTE), 'ed': pg.evaluate(ED), 'yell': pg.evaluate(YELL)}
        pg.locator('[data-el=edition] [data-act=edition-yes]').first.click()
        H.wait_still(pg, "document.body.innerHTML", 10, 200)
        out['yes'] = pg.evaluate(ED)
        return out
    results = []
    with sync_playwright() as p:
        a = bc3222(p, sun['url'], credits, sun['about'], titles=sun['titles'], packages=sun['packages'], media_format='12" Vinyl', band='Dreamtime', page='Dreamtime', act=act)
        x = a['act']
        print('A)', x['note'], x['ed'], x['yell'])
        results.append([n[:2] for n in x['note']] == [['edition', 'Meg Adamson'], ['edition-elsewhere', 'Ann Test']]
                       and x['note'][1][2] == 'The question about this edition is asked at “Meg Adamson” – its answer counts here too.'
                       and x['ed'] == [['Meg Adamson', 'skip', 'second edition pressing', ''], ['Ann Test', 'skip', 'second edition pressing', '']] and x['yell'] == ['can'] and not a['errs'])
        print('B)', x['yes'])
        results.append([r[0] for r in x['yes']] == ['Meg Adamson', 'Ann Test'] and all(r[1] == 'release' and r[2] == '' and r[3] == 'yes' for r in x['yes']))
        c = bc3222(p, sun['url'], credits, sun['about'], titles=sun['titles'], packages=sun['packages'], media_format='12" Vinyl', band='Dreamtime', page='Dreamtime',
                   act=lambda pg: [pg.evaluate(NOTE), pg.evaluate(YELL)], off=['S775'])
        print('C)', c['act'])
        results.append([n[:2] for n in c['act'][0]] == [['edition', 'Meg Adamson'], ['edition', 'Ann Test']] and c['act'][1] == ['can', 'can'] and not c['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_placevoice3302():
    """Credits Importer 3.302.0 (collected item F-PLACEVOCALS; rule S776; S446, S711): a voice before "recorded at" is the voice of the place's
    relationship. Bandcamp credits "Vocals recorded at MoodSun Music Studio", "Lead vocals recorded at Studio Eins", "Backing vocals recorded at
    Studio Zwei", "Guitar recorded at Studio Drei".
    A) MoodSun Music Studio recorded at with lead vocals, asked "“Vocals recorded at MoodSun Music Studio”: which vocals – lead vocals proposed?"
       (lead vocals filled); Studio Eins lead vocals, Studio Zwei background vocals – not asked; Studio Drei the instrument guitar (S711) as
       before; nothing not recognized, no instrument "vocals".
    B) "choir vocals" at MoodSun Music Studio: taken, the question gone.
    C) S776 off: no voice on the places – "vocals" the instrument of MoodSun Music Studio, as until 3.301.0."""
    CR = ('Vocals recorded at MoodSun Music Studio\nLead vocals recorded at Studio Eins\nBacking vocals recorded at Studio Zwei\nGuitar recorded at Studio Drei\n'
          'Guitar – Tom Test')
    PV = """window.__S.rows.filter(r => r.level !== 'skip' && /^Studio|^MoodSun/.test((window.__S.artists.get(r.artistKey) || {}).name || ''))
      .map(r => [(window.__S.artists.get(r.artistKey) || {}).name, (r.types || []).join('/'), r.vocalText || '', !!r.pvAsk, r.primaryText || ''])"""
    ASK = "[...document.querySelectorAll('[data-el=pv-ask]')].map(x => [x.textContent.replace(/\\s+/g, ' ').trim(), [...x.querySelectorAll('.dci-ans-main')].map(b => b.textContent.trim())])"

    def act(pg):
        out = {'pv': pg.evaluate(PV), 'ask': pg.evaluate(ASK)}
        pg.locator('[data-el=pv-ask] [data-act=pv-pick][data-voice="choir vocals"]').first.click()
        H.wait_still(pg, "document.body.innerHTML", 10, 200)
        out['pv2'] = pg.evaluate(PV)
        out['ask2'] = pg.evaluate(ASK)
        return out
    results = []
    with sync_playwright() as p:
        a = bc3222(p, 'https://testband.bandcamp.com/album/pv', CR, act=act)
        x = a['act']
        print('A)', x['pv'], x['ask'], a['unrec'], [r for r in a['rows'] if 'vocals' in r[1].lower() or 'vocals' in r[5]])
        results.append(sorted(x['pv']) == sorted([['MoodSun Music Studio', 'recorded at', 'lead vocals', True, ''], ['Studio Eins', 'recorded at', 'lead vocals', False, ''],
                                                   ['Studio Zwei', 'recorded at', 'background vocals', False, ''], ['Studio Drei', 'recorded at', '', False, 'guitar']])
                       and len(x['ask']) == 1 and x['ask'][0][0].startswith('“Vocals recorded at MoodSun Music Studio”: which vocals – lead vocals proposed?')
                       and x['ask'][0][1] == ['lead vocals'] and not a['unrec'] and not a['errs'])
        print('B)', x['pv2'], x['ask2'])
        results.append(['MoodSun Music Studio', 'recorded at', 'choir vocals', False, ''] in x['pv2'] and not x['ask2'] and not a['errs'])
        c = bc3222(p, 'https://testband.bandcamp.com/album/pv', CR, act=lambda pg: [pg.evaluate(PV), pg.evaluate(ASK)], off=['S776'])
        print('C)', c['act'], c['unrec'])
        results.append(all(r[2] == '' and not r[3] for r in c['act'][0]) and ['MoodSun Music Studio', 'recorded at', '', False, 'vocals'] in c['act'][0] and not c['act'][1] and not c['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_sunrise3304():
    """Credits Importer 3.304.0 (collected items F-DOUSSN, F-NDEHOU, F-PKGREASON, F-PROMOLINES, F-REMASTERED, F-TAPESTRY, F-OREGON; rules R139, R140,
    S781 – S785): the Bandcamp album "Sunrise" (Don Cherry, wewantsounds; its about text and its two editions as the page had them on 2026-12-07).
    A) As a 12" vinyl: "Doussn’Gouni" the donso ngɔni, credited "doussn’gouni"; "N'dehou" the end-blown flute, credited "n’dehou"; "joined for part of
       the evening by the rest of Oregon": Oregon (performer) and the members below "with" – Glen Moore, Paul McCandless, Ralph Towner – on the
       release level, the main lineup on the recordings; "- Deluxe 2-LP set with gatefold Sleeve" left out as the package; nothing not recognized.
    B) The lines left out that name credits: "- unseen concert pictures by Keith Hodkinson" ✓ in the dashboard (Keith Hodkinson in its tooltip);
       "… Moki Cherry's 1975 Mandala tapestry", "- Remastered from the original Masters by Colorsound Studio, Paris" and "… liner notes by Jason
       Weiss …" with "＋ To the dashboard".
    C) "＋" at the tapestry: Moki Cherry's artwork credited "tapestry"; at the remastering: David Hachour's mastering with "re"; both lines ✓.
    D) R139, R140, S781 – S785 off: as until 3.303.0."""
    import json as _json
    sun = _json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'sunrise3304.json'), encoding='utf-8'))
    extra = ['tabla', 'sitar', 'hammered dulcimer', 'pocket trumpet', 'soprano saxophone', 'guitar', 'piano', 'donso ngɔni', 'end-blown flute', 'bass clarinet', 'conga']
    attrs0 = list(BC3222_ATTRS)
    BC3222_ATTRS.extend(x for x in extra if x not in BC3222_ATTRS)
    STATE = """[...document.querySelectorAll('.dci-ignored li:not(.dci-ign-group)')].map(li => [(li.querySelector('.dci-ign-text') || li).textContent.trim(),
      (li.querySelector('[data-el=ign-take], [data-el=ign-taken]') || {}).textContent || '', (li.querySelector('[data-el=ign-take], [data-el=ign-taken]') || {}).title || '',
      (li.querySelector('[data-el=ign-take]') || { dataset: {} }).dataset.act || '']).filter(x => x[1])"""
    ROWS = "window.__S.rows.filter(r => /Moki|Hachour/.test((window.__S.artists.get(r.artistKey) || {}).name)).map(r => [(window.__S.artists.get(r.artistKey) || {}).name, r.roleCredit || '', r.flags.has('re')])"

    def act(pg):
        out = {'state': pg.evaluate(STATE)}
        for a in ('ign-tech', 'ign-re'):
            pg.evaluate("(a) => document.querySelector('.dci-ignored [data-act=' + a + ']').click()", a)
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
        out['rows'] = pg.evaluate(ROWS)
        out['state2'] = pg.evaluate(STATE)
        return out
    results = []
    try:
        with sync_playwright() as p:
            a = bc3222(p, sun['url'], '', sun['about'], titles=sun['titles'], packages=sun['packages'], media_format='12" Vinyl', band='Don Cherry', page='WEWANTSOUNDS', act=act)
            row = lambda n, raw: [(r[2], r[3], r[5], r[6]) for r in _rows(a, n) if r[1] == raw]  # noqa: E731
            print('A)', row('Don Cherry', 'Doussn’Gouni'), row('Leon Thomas', "N'dehou"), [(r[0], r[3]) for r in a['rows'] if r[0] in ('Oregon', 'Glen Moore', 'Ralph Towner', 'Don Cherry')], a['unrec'],
                  [x for x in a['ign'] if 'Deluxe 2-LP set' in x[0]])
            results.append(row('Don Cherry', 'Doussn’Gouni') == [('instrument', 'recording', 'donso ngɔni', 'doussn’gouni')] and row('Leon Thomas', "N'dehou") == [('instrument', 'recording', 'end-blown flute', 'n’dehou')]
                           and [r[3] for r in _rows(a, 'Oregon')] == ['release'] and {r[3] for r in _rows(a, 'Glen Moore') + _rows(a, 'Paul McCandless') + _rows(a, 'Ralph Towner')} == {'release'}
                           and {r[3] for r in _rows(a, 'Don Cherry') + _rows(a, 'Collin Walcott')} == {'recording'} and not a['unrec']
                           and [x[1] for x in a['ign'] if 'Deluxe 2-LP set with gatefold' in x[0]] == ['package'] and not a['errs'])
            st = a['act']['state']
            get = lambda lst, pre: next((x for x in lst if x[0].startswith(pre)), ['', '', '', ''])  # noqa: E731
            print('B)', st)
            results.append(get(st, '- unseen concert pictures by Keith')[1] == '✓ in the dashboard' and 'Keith Hodkinson' in get(st, '- unseen concert pictures by Keith')[2]
                           and get(st, "- Cover artwork featuring Moki Cherry")[3] == 'ign-tech' and get(st, '- Remastered from the original Masters')[3] == 'ign-re'
                           and get(st, '- Original artwork featuring new liner notes by Jason Weiss')[3] == 'uncr-take')
            st2 = a['act']['state2']
            print('C)', a['act']['rows'], [x[:2] for x in st2])
            results.append(['Moki Cherry', 'tapestry', False] in a['act']['rows'] and ['David Hachour', '', True] in a['act']['rows']
                           and get(st2, "- Cover artwork featuring Moki Cherry")[1] == '✓ in the dashboard' and get(st2, '- Remastered from the original Masters')[1] == '✓ in the dashboard')
            d = bc3222(p, sun['url'], '', sun['about'], titles=sun['titles'], packages=sun['packages'], media_format='12" Vinyl', band='Don Cherry', page='WEWANTSOUNDS',
                       act=lambda pg: pg.evaluate(STATE), off=['R139', 'R140', 'S781', 'S782', 'S783', 'S784', 'S785'])
            print('D)', [(r[0], r[1], r[2], r[3]) for r in d['rows'] if r[0] in ('Oregon', 'Glen Moore') or r[1] in ('Doussn’Gouni', "N'dehou")], d['act'])
            results.append(not _rows(d, 'Oregon') and {r[3] for r in _rows(d, 'Glen Moore')} == {'recording'} and [r[2] for r in d['rows'] if r[1] == 'Doussn’Gouni'] == ['misc']
                           and [x[1] for x in d['ign'] if 'Deluxe 2-LP set with gatefold' in x[0]] == ['promo'] and not d['act'] and not d['errs'])
    finally:
        BC3222_ATTRS[:] = attrs0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_sula3305():
    """Credits Importer 3.305.0 (collected items F-AKANAME, F-FIRSTOFLINEUP, F-SETWORKS, F-VISUALS, F-PALIVEMIX, F-LIVEHEAD2, F-COVERFOTO, F-BANDHEAD,
    F-ROLESDATEBY, F-AUDIOMASTERING, F-SHOPHEADS; rules S786 – S789, R068, R141 – R143): two Bandcamp albums of Sula Bassana (the release's
    artist), their texts as the pages had them on 2026-12-07 (the shop's e-mail address replaced), read as the credits of the page.
    A) "Live at Planetarium Bochum 2026": "Dave Schmidt aka Sula Bassana: Guitars, …" – Sula Bassana (the release's artist), credited "Dave
       Schmidt"; "Mix by Dave" – Sula Bassana credited "Dave"; René Hofmann sound engineer "PA" and "livemix", recording engineer "multitrack
       recording"; Gernot Mangold photography "cover photo"; Sven Giersch and Tobias Wiethoff miscellaneous support "visuals"; the Planetarium
       Bochum recorded at, 2026-04-02 in the date pool; nothing not recognized; "Band:" a heading, the technical crew left out.
    B) The sets: track 1 "… set 1" Empty Bag, Krachgarten; track 2 "… set 2" Come With Me, Dark Days, Bright Nights; Intro, Jam 1, Interlude,
       Intro 2, Jam 2 left out as no works.
    C) "Casio Royale": "Composed, recorded, mixed and produced in 2025 & 2026 by Dave", "Cover design by Dave" – Sula Bassana credited "Dave";
       "Audiomastering by EROC" mastering; "This is a new album by Dave Schmidt aka Sula Bassana!", "WATCH THE VIDEO …", "More Sula LPs/CDs:"
       left out; no entry "Dave".
    D) S786 – S789, R141 – R143 off: as until 3.304.0 ("Dave Schmidt aka Sula Bassana", "Dave", the sets not recognized)."""
    import json as _json
    d = _json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'sula3305.json'), encoding='utf-8'))
    ac0 = list(H.RELEASE_AC)
    artists0 = dict(H.ARTISTS)
    H.ARTISTS[3850] = (H.uid('dddddddd', 3850), 'Sula Bassana')
    H.RELEASE_AC[:] = [(H.ARTISTS[3850][0], 'Sula Bassana', 'Sula Bassana', '')]
    ROWS = "window.__S.rows.filter(r => r.level !== 'skip').map(r => [(window.__S.artists.get(r.artistKey) || {}).name, (r.types || []).join('/'), r.credit || '', r.roleCredit || '', r.level])"
    ACT = lambda pg: {'rows': pg.evaluate(ROWS), 'sets': pg.evaluate("window.__S.srcSetSongs || {}"), 'pool': pg.evaluate("window.__S.datePool.filter(x => !x.days).map(x => [x.begin.year, x.begin.month, x.begin.day].join('-'))")}  # noqa: E731 ([3.310.0] a set of single dates – D046, S611 – has no date of its own)
    results = []
    try:
        with sync_playwright() as p:
            pl = d['planetarium']
            # ((3.307.0) "Dave Schmidt aka …" as 3.305.0 – 3.306.0 read it: S793 off – akaperson3307 has the person)
            a = bc3222(p, 'https://sulabassana.bandcamp.com/album/live-at-planetarium-bochum-2026', pl['about'], '', titles=pl['titles'], band='Sula Bassana', page='Sula Bassana', act=ACT, off=['S793'])
            rows = a['act']['rows']
            who = lambda n: sorted((r[1], r[2], r[3]) for r in rows if r[0] == n)  # noqa: E731
            print('A)', rows, a['act']['pool'], a['unrec'], [x for x in a['ign'] if x[1] in ('heading', 'crew')])
            results.append(any(r[1] == 'instrument' and r[2] == 'Dave Schmidt' for r in rows if r[0] == 'Sula Bassana')
                           and any(r[1].startswith('mix') and r[2] == 'Dave' for r in rows if r[0] == 'Sula Bassana') and not any(r[0] in ('Dave', 'Dave Schmidt aka Sula Bassana') for r in rows)
                           and ('sound', '', 'pa') in [(t, c, rc.lower()) for t, c, rc in who('René Hofmann')] and ('sound', '', 'livemix') in who('René Hofmann') and ('recording', '', 'multitrack recording') in [(t.split('/')[0], c, rc) for t, c, rc in who('René Hofmann')]
                           and [x[0] for x in who('Gernot Mangold')] == ['photography'] and who('Gernot Mangold')[0][2] == 'cover photo'
                           and [(x[0], x[2]) for x in who('Sven Giersch')] == [('misc', 'visuals')] and [(x[0], x[2]) for x in who('Tobias Wiethoff')] == [('misc', 'visuals')]
                           and [x[0] for x in who('Planetarium Bochum')] == ['recorded at'] and '2026-4-2' in a['act']['pool'] and not a['unrec']
                           and ['Band:', 'heading'] in a['ign'] and any(x[1] == 'crew' for x in a['ign']) and not a['errs'])
            print('B)', a['act']['sets'], [x for x in a['ign'] if x[1] == 'setPart'])
            results.append(a['act']['sets'] == {'0': ['Empty Bag', 'Krachgarten'], '1': ['Come With Me', 'Dark Days', 'Bright Nights']}
                           and sorted(x[0] for x in a['ign'] if x[1] == 'setPart') == sorted(['Intro (ca. 5 min.)', 'Jam 1 (ca. 11 min.)', 'Interlude (ca. 5 min.)', 'Intro 2 (ca. 10 min.)', 'Jam 2 (ca. 13 min.)']))
            c = bc3222(p, 'https://sulabassana.bandcamp.com/album/casio-royale', d['casio']['about'], '', band='Sula Bassana', page='Sula Bassana', act=ACT, off=['S793'])
            crow = c['act']['rows']
            print('C)', crow, c['unrec'], [x for x in c['ign'] if x[1] in ('akaLine', 'shop')])
            results.append(sorted(r[1] for r in crow if r[0] == 'Sula Bassana' and r[2] == 'Dave') == sorted(['composer', 'design', 'engineer/recording', 'mix', 'producer'])
                           or (len([r for r in crow if r[0] == 'Sula Bassana' and r[2] == 'Dave']) >= 5 and not any(r[0] == 'Dave' for r in crow)))
            results.append([r[1] for r in crow if r[0].upper() == 'EROC'] == ['mastering'] and any(x[1] == 'akaLine' for x in c['ign']) and sum(1 for x in c['ign'] if x[1] == 'shop' and ('WATCH' in x[0] or 'More Sula' in x[0])) == 2
                           and not any(r[0] == 'Dave' for r in crow) and not c['errs'])
            e = bc3222(p, 'https://sulabassana.bandcamp.com/album/live-at-planetarium-bochum-2026', pl['about'], '', titles=pl['titles'], band='Sula Bassana', page='Sula Bassana', act=ACT,
                       off=['S786', 'S787', 'S788', 'S789', 'R141', 'R142', 'R143'])
            print('D)', sorted({r[0] for r in e['act']['rows']}), e['unrec'][:3])
            results.append(any(r[0] == 'Dave Schmidt aka Sula Bassana' for r in e['act']['rows']) and any(r[0] == 'Dave' for r in e['act']['rows']) and 'Set 1:' in e['unrec'] and not e['errs'])
    finally:
        H.RELEASE_AC[:] = ac0
        H.ARTISTS.clear()
        H.ARTISTS.update(artists0)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_akaperson3307():
    """Credits Importer 3.307.0 (collected item F-AKAPERSON; rule S793; S786, S787): the Bandcamp albums of sula3305, the release's artist Sula
    Bassana – in MusicBrainz the performance name of Dave Schmidt ("is person").
    A) "Dave Schmidt aka Sula Bassana: Guitars, …": the entry Dave Schmidt, linked without a question (the relationship of the release's
       artist), its instruments not credited otherwise; "Mix by Dave" – Dave Schmidt credited "Dave"; no row of Sula Bassana credited "Dave
       Schmidt" or "Dave".
    B) Without the relationship in MusicBrainz: the entry Dave Schmidt is asked ("Which artist is it?", searched by both names) – still no row of
       Sula Bassana with the other name.
    C) "Casio Royale": "Composed, recorded, mixed and produced … by Dave", "Cover design by Dave" (the pair in a sentence) – Dave Schmidt
       credited "Dave".
    D) S793 off: as 3.305.0 – 3.306.0 (Sula Bassana credited "Dave Schmidt")."""
    import json as _json
    d = _json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'sula3305.json'), encoding='utf-8'))
    ac0 = list(H.RELEASE_AC)
    artists0 = dict(H.ARTISTS)
    rels0 = dict(H.ARTIST_RELS)
    H.ARTISTS[3850] = (H.uid('dddddddd', 3850), 'Sula Bassana')
    H.ARTISTS[3851] = (H.uid('dddddddd', 3851), 'Dave Schmidt')
    H.RELEASE_AC[:] = [(H.ARTISTS[3850][0], 'Sula Bassana', 'Sula Bassana', '')]
    ROWS = "window.__S.rows.filter(r => r.level !== 'skip').map(r => [(window.__S.artists.get(r.artistKey) || {}).name, (r.types || []).join('/'), r.credit || '', r.roleCredit || '', r.level])"
    ENT = "[...window.__S.artists.values()].filter(a => /Dave|Sula/.test(a.name)).map(a => [a.name, a.status, a.mbid || '', a.aka || ''])"
    results = []
    try:
        with sync_playwright() as p:
            pl = d['planetarium']
            url = 'https://sulabassana.bandcamp.com/album/live-at-planetarium-bochum-2026'

            def run(off=(), rel=True, page=url, about=None, titles=None):
                H.ARTIST_RELS.clear()
                H.ARTIST_RELS.update(rels0)
                if rel:
                    H.ARTIST_RELS[H.ARTISTS[3850][0]] = [('is person', 'backward', H.ARTISTS[3851][0], 'Dave Schmidt')]
                act = lambda pg: {'rows': pg.evaluate(ROWS), 'ent': pg.evaluate(ENT)}  # noqa: E731
                return bc3222(p, page, about if about is not None else pl['about'], '', titles=titles if titles is not None else pl['titles'], band='Sula Bassana', page='Sula Bassana', act=act, off=list(off))
            dave = H.ARTISTS[3851][0]
            a = run()
            rows, ent = a['act']['rows'], a['act']['ent']
            print('A)', [r for r in rows if r[0] in ('Sula Bassana', 'Dave Schmidt', 'Dave')], ent, a['errs'])
            results.append(['Dave Schmidt', 'linked', dave, 'Sula Bassana'] in ent
                           and sorted(r[1] for r in rows if r[0] == 'Dave Schmidt' and r[2] == '' and r[1] not in ('mix',))[:1] != []
                           and any(r[0] == 'Dave Schmidt' and r[1].startswith('mix') and r[2] == 'Dave' for r in rows)
                           and not any(r[0] == 'Sula Bassana' and r[2] in ('Dave Schmidt', 'Dave') for r in rows) and not any(r[0] == 'Dave' for r in rows) and not a['errs'])
            b = run(rel=False)
            rows, ent = b['act']['rows'], b['act']['ent']
            print('B)', ent, b['errs'])
            results.append(any(e[0] == 'Dave Schmidt' and e[1] != 'linked' and e[3] == 'Sula Bassana' for e in ent)
                           and not any(r[0] == 'Sula Bassana' and r[2] in ('Dave Schmidt', 'Dave') for r in rows) and not b['errs'])
            c = run(page='https://sulabassana.bandcamp.com/album/casio-royale', about=d['casio']['about'], titles=[])
            crow = c['act']['rows']
            print('C)', [r for r in crow if 'Dave' in r[0] or r[0] == 'Sula Bassana'], c['act']['ent'])
            results.append(len([r for r in crow if r[0] == 'Dave Schmidt' and r[2] == 'Dave']) >= 5 and ['Dave Schmidt', 'linked', dave, 'Sula Bassana'] in c['act']['ent'] and not any(r[0] == 'Sula Bassana' and r[2] == 'Dave' for r in crow) and not c['errs'])
            e = run(off=['S793'])
            print('D)', [r for r in e['act']['rows'] if r[0] == 'Sula Bassana'][:3])
            results.append(any(r[0] == 'Sula Bassana' and r[2] == 'Dave Schmidt' for r in e['act']['rows']) and not any(r[0] == 'Dave Schmidt' for r in e['act']['rows']) and not e['errs'])
    finally:
        H.RELEASE_AC[:] = ac0
        H.ARTISTS.clear()
        H.ARTISTS.update(artists0)
        H.ARTIST_RELS.clear()
        H.ARTIST_RELS.update(rels0)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_linersig3307():
    """Credits Importer 3.307.0 (collected item F-LINERSIGCREDITS; rule S796): Ararat "Volumen 4 (2026 Remaster)" on the Bandcamp page of
    South American Sludge Records (smoke/data/ararat3307.json – the credits field only "released May 13, 2026", the credits in the about text,
    ending with "INTERSTELLAR SMOKE RECORDS" / "SOUTH AMERICAN SLUDGE RECORDS").
    A) No "Liner Notes" of South American Sludge Records – the credit lines are no prose, a label's name signs none.
    B) S796 off: as until 3.306.0 – "Liner Notes" of South American Sludge Records."""
    import json as _json
    d = _json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'ararat3307.json'), encoding='utf-8'))
    ac0 = list(H.RELEASE_AC)
    artists0 = dict(H.ARTISTS)
    H.ARTISTS[3900] = (H.uid('dddddddd', 3900), 'Ararat')
    H.RELEASE_AC[:] = [(H.ARTISTS[3900][0], 'Ararat', 'Ararat', '')]
    ROWS = "window.__S.rows.map(r => [(window.__S.artists.get(r.artistKey) || {}).name, r.raw || '', (r.types || []).join('/'), r.level])"
    results = []
    try:
        with sync_playwright() as p:
            a = bc3222(p, d['url'], 'released May 13, 2026', d['about'], titles=d['titles'], band='Ararat', page='South American Sludge Records', act=lambda pg: pg.evaluate(ROWS))
            liner = lambda o: [r for r in o['act'] if 'liner' in (r[1] + r[2]).lower()]  # noqa: E731
            print('A)', liner(a), a['errs'])
            results.append(not liner(a) and not a['errs'])
            b = bc3222(p, d['url'], 'released May 13, 2026', d['about'], titles=d['titles'], band='Ararat', page='South American Sludge Records', act=lambda pg: pg.evaluate(ROWS), off=['S796'])
            print('B)', liner(b))
            results.append(any(r[0].lower() == 'south american sludge records' for r in liner(b)) and not b['errs'])
    finally:
        H.RELEASE_AC[:] = ac0
        H.ARTISTS.clear()
        H.ARTISTS.update(artists0)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_pacaps3307():
    """Credits Importer 3.307.0 (rule S799; R141): "PA, livemix and multitrack recording by René Hofmann" (sula3305) – the sound engineer
    credited "PA" in capitals (until 3.306.0 "pa"); "livemix" as written. S799 off: "pa"."""
    import json as _json
    d = _json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'sula3305.json'), encoding='utf-8'))
    ac0 = list(H.RELEASE_AC)
    artists0 = dict(H.ARTISTS)
    H.ARTISTS[3850] = (H.uid('dddddddd', 3850), 'Sula Bassana')
    H.RELEASE_AC[:] = [(H.ARTISTS[3850][0], 'Sula Bassana', 'Sula Bassana', '')]
    ROWS = "window.__S.rows.filter(r => (window.__S.artists.get(r.artistKey) || {}).name === 'René Hofmann').map(r => [(r.types || []).join('/'), r.roleCredit || ''])"
    results = []
    try:
        with sync_playwright() as p:
            pl = d['planetarium']
            url = 'https://sulabassana.bandcamp.com/album/live-at-planetarium-bochum-2026'
            a = bc3222(p, url, pl['about'], '', titles=pl['titles'], band='Sula Bassana', page='Sula Bassana', act=lambda pg: pg.evaluate(ROWS))
            print('A)', a['act'], a['errs'])
            results.append(['sound', 'PA'] in a['act'] and ['sound', 'livemix'] in a['act'] and not a['errs'])
            b = bc3222(p, url, pl['about'], '', titles=pl['titles'], band='Sula Bassana', page='Sula Bassana', act=lambda pg: pg.evaluate(ROWS), off=['S799'])
            print('B)', b['act'])
            results.append(['sound', 'pa'] in b['act'] and not b['errs'])
    finally:
        H.RELEASE_AC[:] = ac0
        H.ARTISTS.clear()
        H.ARTISTS.update(artists0)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_edpress3307():
    """Credits Importer 3.307.0 (rule S798; S652, S775): "Second edition pressing artwork by Meg Adamson" and "Second edition pressing design by
    Ann Test" (the album "Sun", as edition3302) – both name the edition "Second edition pressing" (until 3.306.0 Ann Test's "Second edition").
    S798 off: "Second edition"."""
    import json as _json
    sun = _json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'sun3250.json'), encoding='utf-8'))
    for k, n in enumerate(['sitar', 'whistle', 'organ']):
        H.attr(9650 + k, n, 14, 14)
    credits = sun['credits'].replace('Second edition pressing artwork by Meg Adamson', 'Second edition pressing artwork by Meg Adamson\nSecond edition pressing design by Ann Test')
    ED = "window.__S.rows.filter(r => r.edAsk).map(r => [(window.__S.artists.get(r.artistKey) || {}).name, r.edAsk.edition])"
    results = []
    with sync_playwright() as p:
        a = bc3222(p, sun['url'], credits, sun['about'], titles=sun['titles'], packages=sun['packages'], media_format='12" Vinyl', band='Dreamtime', page='Dreamtime', act=lambda pg: pg.evaluate(ED))
        print('A)', a['act'], a['errs'])
        results.append(sorted(a['act']) == [['Ann Test', 'Second edition pressing'], ['Meg Adamson', 'Second edition pressing']] and not a['errs'])
        b = bc3222(p, sun['url'], credits, sun['about'], titles=sun['titles'], packages=sun['packages'], media_format='12" Vinyl', band='Dreamtime', page='Dreamtime', act=lambda pg: pg.evaluate(ED), off=['S798'])
        print('B)', b['act'])
        results.append(['Ann Test', 'Second edition'] in b['act'] and not b['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_avh3308():
    """Credits Importer 3.308.0 (collected items F-TOURLIVE, F-TITLECITY, F-COWRITTENWITH, F-TYPOADDL, F-BASEDONART; rules S801 – S806): Anna von
    Hausswolff "In The Crumbled Chest Of Kindness" (smoke/data/avh3308.json – the page's credits as on 2026-12-07; the titles name the city of
    each concert: "Facing Atlas (Berlin)" …); MusicBrainz has two events of the artist in 2026 (Berlin, London).
    A) Nothing not recognized: the tour sentence left out ("tour"); Otis Sandsjö, Filip Leyman, David Sabel writers of tracks 2 and 6, Abul Mogard
       of track 5; David Karlsson recording engineer of track 3 ("Additiional"); Lotta Antonsson artwork ("based on original artwork by").
    B) The box of the cities: Berlin (1, 6), London (2, 7, 8), Stockholm (3), Paris (4), Vienna (5); each city "recorded in" its tracks; the works
       searched without the city ("Facing Atlas"); events offered for Berlin and London, none for Stockholm, Paris, Vienna.
    C) "+ Berlin": the event and its place "recorded at" tracks 1 and 6 with 2026-11-19; Berlin no longer "recorded in".
    D) S805 off: no box, no city; S806 off: the box without events.
    E) S801 – S804 off: the four lines not recognized, as until 3.307.0."""
    import json as _json
    d = _json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'avh3308.json'), encoding='utf-8'))
    ac0, artists0 = list(H.RELEASE_AC), dict(H.ARTISTS)
    attrs0 = list(BC3222_ATTRS)
    BC3222_ATTRS.extend(['organ', 'organetto', 'synthesizer', 'saxophone', 'percussion', 'guitar', 'drums (drum set)'])
    import copy
    keep = {k: copy.deepcopy(getattr(H, k)) for k in ('MB_SEARCH', 'EVENT_INFO', 'PLACE_AREAS', 'AREA_INFO', 'COMPANIES', 'LTS', 'LINKED')}
    AVH = H.uid('dddddddd', 3950)
    H.ARTISTS[3950] = (AVH, 'Anna von Hausswolff')
    H.RELEASE_AC[:] = [(AVH, 'Anna von Hausswolff', 'Anna von Hausswolff', '')]
    EB, EL, EO = H.uid('fefefefe', 51), H.uid('fefefefe', 52), H.uid('fefefefe', 53)
    PB, PL, AB, AL = H.uid('cacacaca', 51), H.uid('cacacaca', 52), H.uid('abababab', 51), H.uid('abababab', 52)
    H.MB_SEARCH['event'] = [{'id': EB, 'name': 'Anna von Hausswolff at Astra', 'arids': [AVH], 'life-span': {'begin': '2026-11-19', 'end': '2026-11-19'}, 'type': 'Concert'},
                            {'id': EL, 'name': 'Anna von Hausswolff at Shepherd’s Bush Empire', 'arids': [AVH], 'life-span': {'begin': '2026-11-16', 'end': '2026-11-16'}, 'type': 'Concert'},
                            {'id': EO, 'name': 'Anna von Hausswolff at Astra', 'arids': [AVH], 'life-span': {'begin': '2019-03-02', 'end': '2019-03-02'}, 'type': 'Concert'}]
    H.EVENT_INFO[EB] = {'name': 'Anna von Hausswolff at Astra', 'begin': '2026-11-19', 'end': '2026-11-19', 'places': [(PB, 'Astra Kulturhaus')]}
    H.EVENT_INFO[EL] = {'name': 'Anna von Hausswolff at Shepherd’s Bush Empire', 'begin': '2026-11-16', 'end': '2026-11-16', 'places': [(PL, 'Shepherd’s Bush Empire')]}
    H.EVENT_INFO[EO] = {'name': 'Anna von Hausswolff at Astra', 'begin': '2019-03-02', 'end': '2019-03-02', 'places': [(PB, 'Astra Kulturhaus')]}
    H.PLACE_AREAS[PB], H.PLACE_AREAS[PL] = AB, AL
    H.AREA_INFO[AB], H.AREA_INFO[AL] = {'name': 'Berlin', 'type': 'City'}, {'name': 'London', 'type': 'City'}
    # ([3.318.0] S870: a name in brackets is a city only where MusicBrainz has an area of that name – the five have one)
    H.MB_SEARCH['area'] = [{'id': AB, 'name': 'Berlin'}, {'id': AL, 'name': 'London'}] + [{'id': H.uid('abababab', 53 + k), 'name': n} for k, n in enumerate(['Stockholm', 'Paris', 'Vienna'])]
    H.COMPANIES[3951], H.COMPANIES[3952] = ('event', EB, 'Anna von Hausswolff at Astra'), ('event', EL, 'Anna von Hausswolff at Shepherd’s Bush Empire')
    H.COMPANIES[3953], H.COMPANIES[3954] = ('place', PB, 'Astra Kulturhaus'), ('place', PL, 'Shepherd’s Bush Empire')
    H.lt(9001, H.uid('9e9e9e9e', 1), 'recorded at', 'event', 'recording', ())
    H.lt(9002, H.uid('9e9e9e9e', 2), 'recorded in', 'area', 'recording', ())
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    ROWS = """window.__S.rows.filter(r => r.level !== 'skip').map(r => [(window.__S.artists.get(r.artistKey) || {}).name, (r.types || []).join('/'), r.level,
      [...(r.tracks || [])].sort((a, b) => a - b).map(i => i + 1).join(','), r.date ? [r.date.by, r.date.bm, r.date.bd].filter(Boolean).join('-') : '', (window.__S.artists.get(r.artistKey) || {}).entityType || ''])"""
    BOX = "(() => { const b = document.querySelector('[data-el=titlecity]'); return b ? b.textContent.replace(/\\s+/g, ' ').trim() : null; })()"

    def act(pg, take=True):
        out = {'rows0': pg.evaluate(ROWS)}
        H.wait_ok(pg, "!document.querySelector('[data-el=titlecity]') || !/Looking for/.test(document.querySelector('[data-el=titlecity]').textContent)", 30)
        out['box'] = pg.evaluate(BOX)
        out['base'] = pg.evaluate("window.__S.titleCityBase ? window.__S.titleCityBase.get('facing atlas (berlin)') || '' : null")
        out['offers'] = pg.evaluate("[...document.querySelectorAll('[data-act=titlecity-add]')].map(b => b.dataset.city)")
        b = pg.locator('[data-act=titlecity-add][data-city=Berlin]')
        if take and b.count():
            b.first.evaluate('x => x.click()')
            H.wait_ok(pg, "window.__S.rows.some(r => (window.__S.artists.get(r.artistKey) || {}).entityType === 'event')", 20)
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
        out['rows1'] = pg.evaluate(ROWS)
        return out
    run = lambda p, off=(): bc3222(p, d['url'], d['credits'], d['about'], titles=d['titles'], band='Anna von Hausswolff', page='Anna von Hausswolff', act=act, off=list(off))  # noqa: E731
    results = []
    try:
        with sync_playwright() as p:
            a = run(p)
            x = a['act']
            r0 = x['rows0']
            who = lambda n, rows=r0: sorted((r[1], r[2], r[3]) for r in rows if r[0] == n)  # noqa: E731
            print('A)', a['unrec'], a['ign'], [r for r in r0 if r[0] in ('Otis Sandsjö', 'Abul Mogard', 'David Karlsson', 'Lotta Antonsson')], a['errs'])
            results.append(a['unrec'] == [] and [i[1] for i in a['ign']] == ['tour'] and ('writer/composer', 'work', '2,6') in who('Otis Sandsjö') and ('writer/composer', 'work', '2,6') in who('David Sabel')
                           and ('writer/composer', 'work', '5') in who('Abul Mogard') and who('David Karlsson') == [('recording/engineer', 'recording', '3')]
                           and [w[0] for w in who('Lotta Antonsson')] == ['artwork'] and not a['errs'])
            cities = {r[0]: r[3] for r in r0 if r[1] == 'recorded in' and r[5] == 'area'}
            print('B)', x['box'], x['base'], x['offers'], cities)
            results.append(cities == {'Berlin': '1,6', 'London': '2,7,8', 'Stockholm': '3', 'Paris': '4', 'Vienna': '5'} and x['base'] == 'Facing Atlas'
                           and 'Berlin (1, 6) · London (2, 7, 8) · Stockholm (3) · Paris (4) · Vienna (5)' in (x['box'] or '') and sorted(x['offers']) == ['Berlin', 'London']
                           and 'No event in MusicBrainz for Stockholm (3), Paris (4), Vienna (5)' in (x['box'] or ''))
            r1 = x['rows1']
            print('C)', [r for r in r1 if r[5] in ('event', 'place', 'area')])
            results.append(['Anna von Hausswolff at Astra', 'recorded at', 'recording', '1,6', '2026-11-19', 'event'] in r1 and ['Astra Kulturhaus', 'recorded at', 'recording', '1,6', '2026-11-19', 'place'] in r1
                           and not any(r[0] == 'Berlin' for r in r1) and any(r[0] == 'London' and r[1] == 'recorded in' for r in r1))
            b = run(p, off=['S805'])
            c = run(p, off=['S806'])
            print('D)', b['act']['box'], [r[0] for r in b['act']['rows0'] if r[5] == 'area'], c['act']['box'], c['act']['offers'])
            results.append(b['act']['box'] is None and not any(r[5] == 'area' for r in b['act']['rows0']) and b['act']['base'] is None
                           and c['act']['box'] and 'MusicBrainz has' not in c['act']['box'] and c['act']['offers'] == [] and not b['errs'] and not c['errs'])
            e = run(p, off=['S801', 'S802', 'S803', 'S804'])
            print('E)', e['unrec'])
            results.append(len(e['unrec']) == 5 and not e['errs'])
    finally:
        H.RELEASE_AC[:] = ac0
        H.ARTISTS.clear()
        H.ARTISTS.update(artists0)
        BC3222_ATTRS[:] = attrs0
        for k, v in keep.items():
            getattr(H, k).clear()
            getattr(H, k).update(v)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_ararat3308():
    """Credits Importer 3.308.0 (collected items F-ABOUTASCREDITS, F-CAPSPOR, F-NAMEDOT, F-LABELLINES, F-TITLELINE; rules S807 – S811): Ararat
    "Volumen 4 (2026 Remaster)" on the page of South American Sludge Records (smoke/data/ararat3307.json: the credits field only "released May 13,
    2026", the credits in the about text); MusicBrainz's title "Volumen 4".
    A) Sergio Ch. (one entry: bass, vocals, artwork – "ARTWORK POR SERGIO CH."), Jorge Araujo drums, Gonzalo Rainoldi mix and mastering (as written:
       no remastering) and producer; no entry "Por Sergio CH"; the two "… RECORDS" lines left out about the labels; "ARARAT - VOLUMEN 4 (2026
       Remaster)" left out as the release's title; nothing not recognized.
    B) A line the about text does not explain ("EL SONIDO DEL DESIERTO ES PESADO") is listed as not recognized – the about text holds the credits (S807); S807
       off: not listed.
    C) S808 – S811 off: as until 3.307.0 ("Por Sergio CH", "Sergio CH", the mix line and the title line not recognized)."""
    import json as _json
    d = _json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'ararat3307.json'), encoding='utf-8'))
    ac0, artists0, ws0 = list(H.RELEASE_AC), dict(H.ARTISTS), H.ws_release
    attrs0 = list(BC3222_ATTRS)
    BC3222_ATTRS.extend(['bass guitar', 'drums (drum set)'])
    H.ARTISTS[3900] = (H.uid('dddddddd', 3900), 'Ararat')
    H.RELEASE_AC[:] = [(H.ARTISTS[3900][0], 'Ararat', 'Ararat', '')]

    def ws(full=False):
        r = ws0(full)
        r['title'] = 'Volumen 4'
        return r
    H.ws_release = ws
    ROWS = "window.__S.rows.filter(r => r.level !== 'skip').map(r => [(window.__S.artists.get(r.artistKey) || {}).name, (r.types || []).join('/'), r.level, r.raw || ''])"
    run = lambda p, about, off=(): bc3222(p, d['url'], 'released May 13, 2026', about, titles=d['titles'], band='Ararat', page='South American Sludge Records', act=lambda pg: pg.evaluate(ROWS), off=list(off))  # noqa: E731
    results = []
    try:
        with sync_playwright() as p:
            a = run(p, d['about'])
            rows = a['act']
            who = lambda n, rs=rows: sorted(r[1] for r in rs if r[0] == n)  # noqa: E731
            print('A)', rows, a['unrec'], a['ign'], a['errs'])
            results.append(who('Sergio Ch.') == sorted(['instrument', 'vocal', 'artwork/design/illustration']) and who('Gonzalo Rainoldi') == sorted(['mix', 'mastering', 'producer'])
                           and who('Jorge Araujo') == ['instrument'] and not any(r[0].lower().startswith('por ') or r[0] == 'Sergio CH' for r in rows)
                           and sorted(i[0] for i in a['ign'] if i[1] == 'labelInfo') == ['INTERSTELLAR SMOKE RECORDS', 'SOUTH AMERICAN SLUDGE RECORDS']
                           and ['ARARAT - VOLUMEN 4 (2026 Remaster)', 'releaseTitle'] in a['ign'] and a['unrec'] == [] and not a['errs'])
            b1 = run(p, d['about'] + '\nEL SONIDO DEL DESIERTO ES PESADO')
            b2 = run(p, d['about'] + '\nEL SONIDO DEL DESIERTO ES PESADO', off=['S807'])
            print('B)', b1['unrec'], b2['unrec'], b1['ign'])
            results.append(b1['unrec'] == ['EL SONIDO DEL DESIERTO ES PESADO'] and b2['unrec'] == [] and not b1['errs'] and not b2['errs'])
            c = run(p, d['about'], off=['S808', 'S809', 'S810', 'S811'])
            print('C)', sorted({r[0] for r in c['act']}), c['ign'])
            results.append(any(r[0] == 'Por Sergio CH' for r in c['act']) and any(r[0] == 'Sergio CH' for r in c['act']) and not c['errs'])
    finally:
        H.RELEASE_AC[:] = ac0
        H.ARTISTS.clear()
        H.ARTISTS.update(artists0)
        H.ws_release = ws0
        BC3222_ATTRS[:] = attrs0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_glass3306():
    """Credits Importer 3.306.0 (collected items F-NAMESLASHAREA, F-RECYEAR, F-SHOPLINES2, F-WEBREASON, F-LABELINFO; rule S790): the
    Bandcamp album "Glass Heights" of Dask on the label page of Cyclical Dreams, its texts as the page had them on 2026-12-07 (read as its credits).
    A) "Music composed, produced & mastered by Dask / UK, Tyldesley, Greater Manchester." – Dask composer, producer, mastering; no entries "UK",
       "Tyldesley", "Greater Manchester" ("/ UK, …" left out as where the name comes from); "Artwork: Cyclical Dreams" – artwork (the label
       when MusicBrainz knows its Bandcamp page: S159 of 3.100.0); "The album was recorded in 2026." left out as the date of the recordings, 2026 in the date pool;
       "Digital special price …" advertising; "CD Edition: …", "Dask Bandcamp page: …", "Website: …" web addresses; nothing not recognized.
    B) "Out on LP by SULATRON RECORDS for the EU and FERAL CHILD RECORDS for the UK." (Casio Royale) – about the labels, no credit.
    C) S790 off: as until 3.305.0."""
    import json as _json
    d = _json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'glass3306.json'), encoding='utf-8'))
    ROWS = "window.__S.rows.filter(r => r.level !== 'skip').map(r => [(window.__S.artists.get(r.artistKey) || {}).name, (r.types || []).join('/'), !!(window.__S.artists.get(r.artistKey) || {}).company, r.entityType])"
    ACT = lambda pg: {'rows': pg.evaluate(ROWS), 'pool': pg.evaluate("window.__S.datePool.filter(x => !x.days).map(x => [x.begin.year, x.begin.month, x.begin.day].filter(Boolean).join('-'))")}  # noqa: E731 ([3.310.0] a set of single dates – D046, S611 – has no date of its own)
    results = []
    with sync_playwright() as p:
        a = bc3222(p, 'https://cyclicaldreams.bandcamp.com/album/glass-heights', d['about'] + '\n' + d['credits'], '', band='Dask', page='Cyclical Dreams', act=ACT)
        rows = a['act']['rows']
        print('A)', rows, a['act']['pool'], a['unrec'], [x for x in a['ign'] if x[1] in ('origin', 'recDate', 'sale', 'web')])
        results.append(sorted(r[1] for r in rows if r[0] == 'Dask') == ['composer/writer', 'mastering', 'producer'] and not any(r[0] in ('UK', 'Tyldesley', 'Greater Manchester') for r in rows)
                       and [r[1].split('/')[0] for r in rows if r[0] == 'Cyclical Dreams'] == ['artwork'] and '2026' in a['act']['pool']
                       and any(x[1] == 'origin' for x in a['ign']) and any(x[1] == 'recDate' for x in a['ign']) and sum(1 for x in a['ign'] if x[1] == 'web') >= 3
                       and any(x[1] == 'sale' for x in a['ign']) and not a['unrec'] and not a['errs'])
        b = bc3222(p, 'https://sulabassana.bandcamp.com/album/casio-royale', 'Out on LP by SULATRON RECORDS for the EU and FERAL CHILD RECORDS for the UK.\nCover design by Dave Test', '',
                   band='Sula Bassana', page='Sula Bassana')
        print('B)', b['rows'], b['unrec'], [x for x in b['ign'] if x[1] == 'labelInfo'])
        results.append(len([x for x in b['ign'] if x[1] == 'labelInfo']) == 1 and not b['unrec'] and not any('SULATRON' in str(r[0]).upper() for r in b['rows']) and not b['errs'])
        c = bc3222(p, 'https://cyclicaldreams.bandcamp.com/album/glass-heights', d['about'] + '\n' + d['credits'], '', band='Dask', page='Cyclical Dreams', act=ACT, off=['S790'])
        print('C)', sorted({r[0] for r in c['act']['rows']}), c['unrec'])
        results.append(any(r[0] == 'Tyldesley' for r in c['act']['rows']) and any(r[0] == 'Cyclical Dreams' and not r[2] for r in c['act']['rows']) and not c['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_casio3306():
    """Credits Importer 3.306.0 (collected item F-PROSEINSTS; rule S792): the Bandcamp album "Casio Royale" of Sula Bassana (the release's artist; its
    text as the page had it, the shop's e-mail address replaced).
    A) "Sula only played a bunch of Casio keyboards …", "Casios used: MT 400V (from 1984), SK 1 …": Sula Bassana keyboard credited "Casio MT-400V",
       "Casio SK-1", "Casio SK-60", "Casio CT-403", "Casio MT-70"; vocoder "Roland VP-330"; sampler "Yamaha VSS-200"; effects "Roland SBF-325 flanger",
       "echo pedals", "phasing pedals", "tremolo pedals", "fuzz pedals"; nothing not recognized.
    B) S792 off: "Casios used: …" not recognized, no keyboard."""
    import json as _json
    d = _json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'sula3305.json'), encoding='utf-8'))
    ac0, artists0, attrs0 = list(H.RELEASE_AC), dict(H.ARTISTS), list(BC3222_ATTRS)
    H.ARTISTS[3850] = (H.uid('dddddddd', 3850), 'Sula Bassana')
    H.RELEASE_AC[:] = [(H.ARTISTS[3850][0], 'Sula Bassana', 'Sula Bassana', '')]
    BC3222_ATTRS.extend(x for x in ['keyboard', 'vocoder', 'sampler', 'effects'] if x not in BC3222_ATTRS)
    results = []
    try:
        with sync_playwright() as p:
            a = bc3222(p, 'https://sulabassana.bandcamp.com/album/casio-royale', d['casio']['about'], '', band='Sula Bassana', page='Sula Bassana')
            inst = sorted((r[2], r[5], r[6]) for r in _rows(a, 'Sula Bassana') if r[2] == 'instrument')
            print('A)', inst, a['unrec'])
            want = [('instrument', 'effects', 'Roland SBF-325 flanger'), ('instrument', 'effects', 'echo pedals'), ('instrument', 'effects', 'fuzz pedals'), ('instrument', 'effects', 'phasing pedals'),
                    ('instrument', 'effects', 'tremolo pedals'), ('instrument', 'keyboard', 'Casio CT-403'), ('instrument', 'keyboard', 'Casio MT-400V'), ('instrument', 'keyboard', 'Casio MT-70'),
                    ('instrument', 'keyboard', 'Casio SK-1'), ('instrument', 'keyboard', 'Casio SK-60'), ('instrument', 'sampler', 'Yamaha VSS-200'), ('instrument', 'vocoder', 'Roland VP-330')]
            results.append(sorted((t, pr.lower(), c) for t, pr, c in inst) == sorted(want) and not a['unrec'] and not a['errs'])
            b = bc3222(p, 'https://sulabassana.bandcamp.com/album/casio-royale', d['casio']['about'], '', band='Sula Bassana', page='Sula Bassana', off=['S792'])
            print('B)', [r for r in _rows(b, 'Sula Bassana') if r[2] == 'instrument'], b['unrec'])
            results.append(not any(r[2] == 'instrument' for r in _rows(b, 'Sula Bassana')) and any(u.startswith('Casios used') for u in b['unrec']) and not b['errs'])
    finally:
        H.RELEASE_AC[:] = ac0
        H.ARTISTS.clear()
        H.ARTISTS.update(artists0)
        BC3222_ATTRS[:] = attrs0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_amt3309():
    """Credits Importer 3.309.0 – reading the credits of a Bandcamp album (collected items F-ONTITLEPAREN, F-HYPHENINST, F-FANTASYAMP, F-VOICES,
    F-CHANT, F-NAMEBAND, F-ROLEBYCOLON, F-PAGEDATES; rules S812 – S816, S818, S819, S821; names made up after a page of 2026-12):
    A) "Tsuyama Atsushi: chant (on La Nòvia)" – track 4 "La Nóvia (acoustic version)" (accent and version do not count); "Max Moe: bass (on
       Crystallized Encephalon)" track 1.
    B) "guitar-synthesizer" the instrument guitar synthesizer, no role credit (until 3.308.0 miscellaneous support "guitar-synthesizer").
    C) "kisses & hugs" left out as a name of fantasy; "voices" vocals asked as "voice" (Q011), its answers credited “voices” (until 3.308.0 the
       instrument "voice" of the list).
    D) "chant" asks Q034 (vocals credited "chant" until answered); "other vocals “chant”" chosen: other vocals credited "chant".
    E) "digital mastered by Nakaya Koichi (Nasca Car)": MusicBrainz's group Nasca Car – of two Nakaya Koichi its member first, "member of
       Nasca Car".
    F) "Cover Photo By: Ann Poe" photography "cover photo"; "modified June 24, 2020" a date of the page (not "shop"); nothing not recognized."""
    CREDITS = """Kawabata Makoto: guitar, guitar-synthesizer, voice
Mitsuko ☆ Tabata: guitar, voice, kisses & hugs
Jyonson Tsu : voices
Tsuyama Atsushi: chant (on La Nòvia)
Max Moe: bass (on Crystallized Encephalon)
digital mastered by Nakaya Koichi (Nasca Car)
Cover Photo By: Ann Poe
modified June 24, 2020"""
    H.attr(9601, 'guitar synthesizer', 14, 14)
    H.attr(9602, 'voice', 14, 14)
    G, N1, N2 = H.uid('6a6a6a6a', 1), H.uid('6b6b6b6b', 1), H.uid('6b6b6b6b', 2)
    H.MB_SEARCH['artist'] = [{'id': G, 'name': 'Nasca Car', 'type': 'Group', 'score': 100},
                             {'id': N1, 'name': 'Nakaya Koichi', 'type': 'Person', 'disambiguation': 'painter', 'score': 100},
                             {'id': N2, 'name': 'Nakaya Koichi', 'type': 'Person', 'disambiguation': '', 'score': 100}]
    H.ARTIST_RELS[G] = [('member of band', 'backward', N2, 'Nakaya Koichi')]

    def act(pg):
        H.settle(pg, 800)
        out = {'qs': pg.evaluate("[...document.querySelectorAll('[data-question]')].map(q => [q.dataset.question, [...q.querySelectorAll('[data-act=type-pick]')].map(b => b.textContent.trim())])"),
               'credits': pg.evaluate("window.__S.rows.map(r => [r.raw, r.roleCredit || ''])"),
               'nakaya': pg.evaluate("[...window.__S.artists.values()].filter(a => /Nakaya/.test(a.name)).map(a => (a.nameHits || []).map(h => [h.mbid, h.disambiguation]))")}
        pg.locator('[data-question=Q034] [data-act=type-pick]').nth(1).click()
        H.settle(pg, 500)
        out['chant'] = pg.evaluate("window.__S.rows.filter(r => r.raw === 'chant').map(r => [(r.types || []).join('/'), r.primaryText, r.roleCredit || ''])")
        return out
    try:
        with sync_playwright() as p:
            o = bc3222(p, 'https://amt-test.bandcamp.com/album/either', CREDITS, about='Tokio, Japan', act=act,
                       titles=['Crystallized Encephalon', 'Pink Lady Lemonade', 'Dark Star', 'La Nóvia (acoustic version)'])
    finally:
        H.MB_SEARCH.pop('artist', None)
        H.ARTIST_RELS.pop(G, None)
    for r in o['rows']:
        print('  ', r)
    a = o['act']
    print('   unrec:', o['unrec'], '\n   ign:', o['ign'], '\n   act:', a, '\n   errs:', o['errs'])
    rows = {(r[0], r[1]): r for r in o['rows']}
    ok_a = (rows.get(('Tsuyama Atsushi', 'chant')) or [''] * 5)[4] == '4' and (rows.get(('Max Moe', 'bass')) or [''] * 5)[4] == '1'
    gs = rows.get(('Kawabata Makoto', 'guitar-synthesizer')) or [''] * 7
    ok_b = gs[2] == 'instrument' and gs[5] == 'guitar synthesizer' and gs[6] == ''
    vo = rows.get(('Jyonson Tsu', 'voices')) or [''] * 7
    q = dict((k, v) for k, v in a['qs'])
    ok_c = (['kisses & hugs (Mitsuko ☆ Tabata)', 'fantasy'] in o['ign'] and not any(r[1] in ('kisses', 'hugs') for r in o['rows'])
            and vo[2] == 'vocal' and 'other vocals “voices”' in q.get('Q011', []))
    ok_d = (q.get('Q034') == ['vocals “chant”', 'other vocals “chant”'] and ['chant', 'chant'] in a['credits'] and a['chant'] == [['vocal', 'other vocals', 'chant']])
    hits = (a['nakaya'] or [[]])[0]
    ok_e = len(hits) >= 2 and hits[0][0] == N2 and 'member of Nasca Car' in hits[0][1] and 'member of' not in hits[1][1]
    ok_f = (['Ann Poe', 'Cover Photo', 'photography', 'release', '1,2,3,4', '', 'cover photo', ''] in o['rows'] and ['modified June 24, 2020', 'pageDate'] in o['ign']
            and not o['unrec'] and not o['errs'])
    results = [ok_a, ok_b, ok_c, ok_d, ok_e, ok_f]
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_titlecitystudio3311():
    """Credits Importer 3.311.0 (collected item F-TITLECITYNOLIVE; S805): the page of avh3308 as a studio album – without the sentence of the tour and
    with "Recorded by" for "Live recording by": the titles still end with "(Berlin)", "(London)" …, but the release is not live – no box of the
    cities, no city "recorded in", the works searched with their titles as they are (S805 only for live releases)."""
    import json as _json
    d = _json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'avh3308.json'), encoding='utf-8'))
    credits = d['credits'].replace('Recorded during the European Iconoclasts Tour of 2026 and 2026.', '').replace('Live recording by', 'Recorded by')
    attrs0 = list(BC3222_ATTRS)
    BC3222_ATTRS.extend(['organ', 'organetto', 'synthesizer', 'saxophone', 'percussion', 'guitar', 'drums (drum set)'])

    def act(pg):
        H.settle(pg, 800)
        return {'box': pg.evaluate("(() => { const b = document.querySelector('[data-el=titlecity]'); return b ? b.textContent.trim() : null; })()"),
                'base': pg.evaluate("window.__S.titleCityBase ? window.__S.titleCityBase.size : null")}
    try:
        with sync_playwright() as p:
            a = bc3222(p, d['url'], credits, d['about'], titles=d['titles'], band='Anna von Hausswolff', page='Anna von Hausswolff', act=act)
    finally:
        BC3222_ATTRS[:] = attrs0
    areas = [r for r in a['rows'] if r[2] == 'recorded in']
    print('  ', a['act'], areas, a['errs'])
    results = [a['act']['box'] is None, not areas, not a['act']['base'], not a['errs']]
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_leftout3312():
    """Credits Importer 3.312.0 (collected items F-LEFTOUTLOOK, F-REVIEWLINKS; rules S834, S835; decided 2026-12-08 – the draft on the design canvas):
    the lines left out of "Sunrise" (Bandcamp, two editions), grouped by reason (the default).
    A) Each line once – the page's and the editions' alike (until 3.311.0 once a text: the same line three times) – with marks of where it is
       from in fixed columns (Page · 2×LP · CD, a legend above); the headings as chips in one line ("Side 1 – 4").
    B) A line whose credits can be added: the name marked in it ("Moki Cherry"), "＋ Add 1 relationship"; the name clicked – left out (struck
       through), the button "＋ Add 0 …" disabled; clicked again – taken. Added: "✓ added" and "↓ Moki Cherry", which goes to her entry.
    C) A long line in one line ("…"); a click shows it whole ("less" beside it), another folds it.
    D) Reviews (S834; a text with "REVIEWS:" / "* Autopoietican" / its address …): left out as "review (link): Autopoietican – https://…" (no line
       not recognized, no "web"); in their group "＋ Add 3 review links to the release group ↗" – the release group's edit page with the three
       addresses as "review" (94) and the edit note.
    E) S835 off: the list as until 3.311.0."""
    import json as _json
    import urllib.parse as _up
    sun = _json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'sunrise3304.json'), encoding='utf-8'))
    look0, order0 = H.LEFTOUT_LOOK, H.IGN_ORDER
    LINES = "[...document.querySelectorAll('.dci-ign-line')].map(li => [[...li.querySelectorAll('.dci-ign-marks .dci-ign-mark')].map(m => m.dataset.mark || ''), li.querySelector('.dci-ign-text').textContent])"

    def act(pg):
        H.settle(pg, 600)
        pg.evaluate("document.querySelector('.dci-ignored').open = true")
        out = {'title': pg.evaluate("document.querySelector('.dci-ignored > summary').textContent"), 'legend': pg.evaluate("(document.querySelector('[data-el=ign-legend]') || {}).textContent || ''"),
               'lines': pg.evaluate(LINES), 'chips': pg.evaluate("[...document.querySelectorAll('.dci-ign-chip')].map(c => c.textContent)")}
        moki = "[...document.querySelectorAll('.dci-ign-line')].find(li => /^Artwork featuring Moki/.test(li.querySelector('.dci-ign-text').textContent))"
        state = f"(() => {{ const li = {moki}; return li ? [[...li.querySelectorAll('.dci-ign-piece')].map(b => [b.textContent, b.getAttribute('aria-pressed')]), (li.querySelector('.dci-ign-add') || {{}}).textContent || '', !!(li.querySelector('.dci-ign-add') || {{}}).disabled, (li.querySelector('.dci-ign-act') || {{}}).textContent.trim()] : null; }})()"
        out['b0'] = pg.evaluate(state)
        pg.evaluate(f"{moki}.querySelector('.dci-ign-piece').click()")
        H.settle(pg, 300)
        pg.evaluate("document.querySelector('.dci-ignored').open = true")
        out['b1'] = pg.evaluate(state)
        pg.evaluate(f"{moki}.querySelector('.dci-ign-piece').click()")
        H.settle(pg, 300)
        pg.evaluate("document.querySelector('.dci-ignored').open = true")
        out['b2'] = pg.evaluate(state)
        pg.evaluate(f"{moki}.querySelector('.dci-ign-add').click()")
        H.wait_still(pg, "document.body.innerHTML", 10, 300)
        pg.evaluate("document.querySelector('.dci-ignored').open = true")
        out['b3'] = pg.evaluate(state)
        pg.evaluate(f"{moki}.querySelector('[data-act=ign-jump]').click()")
        H.settle(pg, 200)
        out['jump'] = pg.evaluate("[...document.querySelectorAll('section.dci-group.dci-flash')].map(g => g.querySelector('.dci-gname strong').textContent.trim())")
        long = "[...document.querySelectorAll('.dci-ign-line')].find(li => /^Long circulating/.test(li.querySelector('.dci-ign-text').textContent))"
        out['c0'] = pg.evaluate(f"(() => {{ const t = {long}.querySelector('.dci-ign-text'); return [getComputedStyle(t).whiteSpace, t.scrollWidth > t.clientWidth]; }})()")
        pg.evaluate(f"{long}.querySelector('.dci-ign-text').click()")
        H.settle(pg, 300)
        out['c1'] = pg.evaluate(f"(() => {{ const li = {long}; return [li.classList.contains('dci-ign-open'), getComputedStyle(li.querySelector('.dci-ign-text')).whiteSpace, [...li.querySelectorAll('button[data-act=ign-expand]')].map(b => b.textContent)]; }})()")
        return out
    results = []
    try:
        H.LEFTOUT_LOOK, H.IGN_ORDER = None, 'why'
        with sync_playwright() as p:
            a = bc3222(p, sun['url'], '', sun['about'], titles=sun['titles'], packages=sun['packages'], media_format='12" Vinyl', band='Don Cherry', page='WEWANTSOUNDS', act=act)
            x = a['act']
            print('A)', x['title'], '|', x['legend'], '|', x['chips'], '\n  ', x['lines'][:6], len(x['lines']))
            texts = [t for _, t in x['lines']]
            leg = 'Legendary Don Cherry performance officially released for the 1st time'
            results.append(texts.count(leg) == 1 and [m for m, t in x['lines'] if t == leg] == [['Page', '2×LP', 'CD']] and x['chips'].count('Personnel') == 1 and 'Side 1 – 4' in x['chips']
                           and 'Compact Disc (CD)' in x['legend'] and int(x['title'].split()[0]) < 50)
            print('B)', x['b0'], '\n  ', x['b1'], '\n  ', x['b2'], '\n  ', x['b3'], x['jump'])
            results.append(x['b0'][0] == [['Moki Cherry', 'true']] and x['b0'][1] == '＋ Add 1 relationship' and x['b1'][0] == [['Moki Cherry', 'false']] and x['b1'][2]
                           and x['b2'][0] == [['Moki Cherry', 'true']] and not x['b2'][2] and x['b3'][3].startswith('✓ added') and '↓ Moki Cherry' in x['b3'][3] and x['jump'] == ['Moki Cherry'])
            print('C)', x['c0'], x['c1'])
            results.append(x['c0'] == ['nowrap', True] and x['c1'] == [True, 'normal', ['less']] and not a['errs'])
            REV = """Kawabata Makoto: guitar

REVIEWS:
* Autopoietican
https://autopoietican.example.org/2020/amt-review
* Rockblog.bluesspot
https://rockblog.example.net/amt
* Cave12
http://cave12.example.org/en/amt"""

            def act2(pg):
                H.settle(pg, 400)
                return pg.evaluate("[...document.querySelectorAll('[data-el=ign-reviews] a')].map(a => [a.textContent, a.getAttribute('href')])")
            d = bc3222(p, 'https://amt-test.bandcamp.com/album/reviews', REV, act=act2)
            print('D)', d['unrec'], d['ign'], d['act'])
            href = d['act'][0][1] if d['act'] else ''
            q = _up.parse_qs(_up.urlparse(href).query)
            results.append(not d['unrec'] and ['Autopoietican – https://autopoietican.example.org/2020/amt-review', 'reviewLink'] in d['ign'] and not any(w == 'web' for _, w in d['ign'])
                           and d['act'][0][0] == '＋ Add 3 review links to the release group ↗' and href.startswith(f'/release-group/{H.RG}/edit?')
                           and q.get('edit-release-group.url.2.text') == ['http://cave12.example.org/en/amt'] and q.get('edit-release-group.url.0.link_type_id') == ['94']
                           and 'Credits Importer' in (q.get('edit-release-group.edit_note') or [''])[0])
            H.LEFTOUT_LOOK = False
            e = bc3222(p, sun['url'], '', sun['about'], titles=sun['titles'], packages=sun['packages'], media_format='12" Vinyl', band='Don Cherry', page='WEWANTSOUNDS',
                       act=lambda pg: pg.evaluate("document.querySelectorAll('.dci-ign-line').length"))
            print('E)', e['act'])
            results.append(e['act'] == 0)
    finally:
        H.LEFTOUT_LOOK, H.IGN_ORDER = look0, order0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_grossmann3313():
    """Credits Importer 3.313.0 (collected items F-BCPERINSTR, F-BCHINTNAMES; rule S840; decided 2026-12-09): Bandcamp, after Muriel Grossmann "First
    Meditations on John Coltrane" – seven tracks; the album's credits with the quartet and "Drone Orchestra. Muriel - Bowed Bass, Harmonium,
    Tibetian Bells, Percussion, Tambura"; the page of track 1 repeats them all, track 2 has "… Muriel - Harmonium, Shaker, Tambura", track 5
    "… Muriel - Bowed Bass, Harmonium, Tibetian Bells, Tambura", tracks 3, 4, 6, 7 the quartet alone.
    A) Each instrument of "Muriel" on the tracks whose page names it: double bass 1, 5 · harmonium 1, 2, 5 · bells 1, 5 · percussion 1 · tanpura
       1, 2, 5 · shaker 2 (until 3.312.0 all of the lineup's on 1, 2, 5). The quartet on all seven tracks.
    B) The question "Who plays on which tracks?" lists each instrument with its tracks; the hint of the instruments per track names Muriel only
       (not Radomir Milojkovic or Frank Jacobsen, whose "Produced by" / "Mixed by" only the page of track 1 repeats).
    C) "Join with Muriel Grossmann": the same tracks at her entry.
    D) The rule off: every instrument of the lineup on 1, 2, 5, as before.
    E) The drone's lines with her full name: the same tracks for each instrument, though she is named on every track."""
    import copy
    rec0, titles0, media0, attrs0, main0, ws0 = list(H.REC), list(H.TITLES), H.MEDIA, copy.deepcopy(H.ATTRS), H.MAIN, H.ws_release
    pages0 = dict(H.BC_PAGES)
    ALBUM = 'https://grossmann.bandcamp.com/album/first-meditations'
    BAND = 'https://grossmann.bandcamp.com'
    titles = ['Love', 'Compassion', 'Joy', 'Consequences', 'Serenity', 'Consequences alt take(3)', 'Consequences alt take(6)']
    slugs = ['love', 'compassion-2', 'joy', 'consequences', 'serenity', 'consequences-alt-take-3', 'consequences-alt-take-6']
    H.REC[:] = [H.uid('bbbbbbbb', i) for i in range(1, 8)]
    H.TITLES[:] = titles
    H.MEDIA = [7]
    for i, n, par, al in ((9801, 'tenor saxophone', 9106, []), (9802, 'harmonium', 14, []), (9803, 'percussion', 14, []), (9804, 'shaker', 14, []), (9805, 'tanpura', 14, ['tambura']), (9806, 'bells', 14, [])):
        H.attr(i, n, 14, par, aliases=al)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    quartet = """Muriel Grossmann - Tenor Saxophone
Radomir Milojkovic - Guitar
Abel Boquera - Hammond B3 Organ
Uros Stamenkovic - Drums"""
    full = """Personnel
""" + quartet + """

Drone Orchestra. Muriel - Bowed Bass, Harmonium, Tibetian Bells, Percussion, Tambura

Production
Produced by Muriel Grossmann and Radomir Milojkovic
Recorded on Nov 16, 2025, at Sonic Vista Studios by Henry Sarmiento
Mixed and Mastered by Frank Jacobsen – SFJ Productions
Lacquer Cut by Jukka Sarapää at Timmion Cutting (vinyl)
Cover Painting by Blake Duris
Typeface Design by Daria Kadushkina
Liner Notes by Leon T. Smith III
Layout by Ilja Tulit

Vinyl Edition
Catalog Number: DR 42126 LP
CD Edition
Catalog Number: DR 21 CD
℗ & © 2026 DreamlandRecords"""
    tp = {1: full,
          2: quartet + '\n\nDrone Orchestra. Muriel - Harmonium, Shaker, Tambura',
          3: quartet, 4: quartet,
          5: quartet + '\n\nDrone Orchestra. Muriel - Bowed Bass, Harmonium, Tibetian Bells, Tambura',
          6: quartet, 7: quartet}
    H.BC_PAGES[ALBUM] = H.bc_page({'artist': 'Muriel Grossmann', 'current': {'title': 'First Meditations on John Coltrane', 'credits': full, 'about': 'This album is a tribute to the person and spirit of John Coltrane.'},
                                   'trackinfo': [{'track_num': i + 1, 'title': tt, 'title_link': f'/track/{slugs[i]}', 'duration': 300.0} for i, tt in enumerate(titles)]})
    for i, tt in enumerate(titles):
        H.BC_PAGES[f'{BAND}/track/{slugs[i]}'] = H.bc_page({'current': {'title': tt, 'credits': tp[i + 1], 'about': 'all tunes composed by John Coltrane. Published by Jowcol Music (BMI)'}})
    orig_ws = ws0
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)

    def ws():
        d = orig_ws()
        d['relations'] = [x for x in d['relations'] if x.get('type') != 'discogs'] + [{'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}}]
        for m in d['media']:
            m['format'] = 'Digital Media'
        return d
    H.ws_release = ws
    ROWS = """() => window.__S.rows.filter(r => /Muriel|Radomir|Abel|Uros/.test((window.__S.artists.get(r.artistKey) || {}).name || '') && (r.types || []).includes('instrument')).map(r => [(window.__S.artists.get(r.artistKey) || {}).name, r.primaryText || '', [...r.tracks].sort((a, b) => a - b).map(t => t + 1).join(',')])"""

    def run(p, off=(), join=False):
        H.RULES_OFF = list(off)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            pg, errs = H.open_mb_edit(H.new_context(b), companion=False, gm_xhr=True)
        finally:
            H.RULES_OFF = []
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        if join:
            pg.evaluate("document.querySelector('[data-act=fnl-join]').click()")
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
        out = {'rows': pg.evaluate(ROWS), 'q': pg.evaluate("[...document.querySelectorAll('.dci-dglineup .dci-dgl-list li')].map(x => x.textContent.replace(/\\s+/g, ' ').trim())"),
               'hint': pg.evaluate("[...document.querySelectorAll('[data-el=label-hint], .dci-hint')].map(x => x.textContent.replace(/\\s+/g, ' ').trim()).filter(t => /track pages give/.test(t))"), 'errs': errs}
        b.close()
        return out
    WANT = {'double bass': '1,5', 'harmonium': '1,2,5', 'bells': '1,5', 'percussion': '1', 'tanpura': '1,2,5', 'shaker': '2'}
    results = []
    try:
        with sync_playwright() as p:
            a = run(p)
            for r in a['rows']:
                print('   ', r)
            print('A/B)', a['q'], a['hint'], a['errs'])
            m = {r[1]: r[2] for r in a['rows'] if r[0] == 'Muriel'}
            four = [r[2] for r in a['rows'] if r[0] != 'Muriel']
            results.append(m == WANT and len(four) == 4 and all(t == '1,2,3,4,5,6,7' for t in four) and not a['errs'])
            results.append(a['q'] == ['Muriel: double bass: 1, 5 · harmonium: 1, 2, 5 · bells: 1, 5 · percussion: 1 · tanpura: 1, 2, 5']
                           and len(a['hint']) == 1 and 'instruments of Muriel per track' in a['hint'][0] and 'Radomir' not in a['hint'][0] and 'Jacobsen' not in a['hint'][0])
            c = run(p, join=True)
            mg = {r[1]: r[2] for r in c['rows'] if r[0] == 'Muriel Grossmann'}
            print('C)', mg)
            results.append(mg == {**WANT, 'tenor saxophone': '1,2,3,4,5,6,7'} and not any(r[0] == 'Muriel' for r in c['rows']))
            d = run(p, off=['S840'])
            md = {r[1]: r[2] for r in d['rows'] if r[0] == 'Muriel'}
            print('D)', md, d['q'], d['hint'])
            results.append(md == {**{k: '1,2,5' for k in WANT}, 'shaker': '2'} and d['q'] == ['Muriel: tracks 1, 2, 5'] and 'Radomir' in ' '.join(d['hint']))
            # E) the same lines with her full name ("Muriel Grossmann - Bowed Bass, …"): she is on every track (tenor saxophone) – the instruments
            # of the drone still only on the tracks whose page names them (the question lists them)
            for k in list(H.BC_PAGES):
                if isinstance(H.BC_PAGES[k], str):
                    H.BC_PAGES[k] = H.BC_PAGES[k].replace('Drone Orchestra. Muriel - ', 'Muriel Grossmann - ')
            e = run(p)
            me = {r[1]: r[2] for r in e['rows'] if r[0] == 'Muriel Grossmann'}
            print('E)', me, e['q'])
            results.append(me == {**WANT, 'tenor saxophone': '1,2,3,4,5,6,7'} and len(e['q']) == 1 and 'percussion: 1' in e['q'][0])
    finally:
        H.REC[:], H.TITLES[:], H.MEDIA, H.MAIN, H.ws_release = rec0, titles0, media0, main0, ws0
        H.ATTRS.clear()
        H.ATTRS.update(attrs0)
        H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
        H.BC_PAGES.clear()
        H.BC_PAGES.update(pages0)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_leftouttown3315():
    """Credits Importer 3.315.0 (collected item F-LEFTOUTLOOK (1), decided 2026-12-08; rule S847): in the list of the lines left out of "Sunrise"
    (Bandcamp), "- Remastered from the original Masters by Colorsound Studio, Paris": "Paris" dotted beside the studio – its
    tooltip "Paris only helps to find Colorsound Studio – no relationship of its own" (the line takes another credit: the mark does not hang on the
    button); S847 off: Paris not marked (as 3.314.0)."""
    import json as _json
    sun = _json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'sunrise3304.json'), encoding='utf-8'))
    look0, order0, cols0, main0 = H.LEFTOUT_LOOK, H.IGN_ORDER, H.DM_COLS, H.MAIN
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)

    def act(pg):
        H.settle(pg, 600)
        pg.evaluate("document.querySelector('.dci-ignored').open = true")
        return pg.evaluate("""(() => { const li = [...document.querySelectorAll('.dci-ign-line')].find(l => /Colorsound/.test(l.querySelector('.dci-ign-text').textContent));
          if (!li) return null; const t = li.querySelector('[data-el=ign-town]');
          return { pieces: [...li.querySelectorAll('.dci-ign-piece')].map(b => b.textContent), town: t ? [t.textContent, t.getAttribute('title')] : null, text: li.querySelector('.dci-ign-text').textContent,
            ents: [...window.__S.artists.values()].filter(e => /Colorsound/.test(e.name)).map(e => [e.name, e.company, e.area, e.key]) }; })()""")
    results = []
    try:
        H.LEFTOUT_LOOK, H.IGN_ORDER = None, 'why'
        with sync_playwright() as p:
            for off in ((), ('S847',)):
                H.DM_COLS = None
                a = bc3222(p, sun['url'], '', sun['about'], titles=sun['titles'], packages=sun['packages'], media_format='12" Vinyl', band='Don Cherry', page='WEWANTSOUNDS', act=act, off=off)
                x = a['act'] or {}
                print(off or 'on', x.get('town'), x.get('ents'), x.get('text'))
                if not off:
                    results.append(x.get('town') == ['Paris', 'Paris only helps to find Colorsound Studio – no relationship of its own'] and not a['errs'])
                else:
                    results.append(x.get('text', '').endswith('Colorsound Studio, Paris') and x.get('town') is None)
    finally:
        H.LEFTOUT_LOOK, H.IGN_ORDER, H.DM_COLS, H.MAIN = look0, order0, cols0, main0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_barryguy3316():
    """Credits Importer 3.316.0 (Barry Guy "Plays", Maya Recordings; rules S848 – S852, D051; decided 2026-12-10): the page imported from Bandcamp (about
    text in other words, data/barryguy3316.json), the date matrix of 3.315.0.
    A) Rows: Tryggvi Tryggvason recording engineer on track 4 only; Ferran Conangla mastering; Barcelona an area "mastered in"; Barry Guy liner notes;
       Jim Four photography credited "inside gatefold"; Albert Irvin, Jonas Schoder; no person "Live Recording", "Barcelona"; Hubert Stuppner composer
       of track 2 held on Skip (a suggestion of the sentence).
    B) The dates on their tracks: 2000-08-01 track 4, 2003 track 6, 1970 – 1979 tracks 1, 2, 3, 5 (Recording session).
    C) Live: tracks 1, 2, 3, 5 and 6 – not track 4 ([3.318.0] S868: track 4 too – "apart from" takes it out of the date, not out of "live").
    D) Barcelona: of two towns of that name (Venezuela first in MusicBrainz's answer) the one in Spain first – the country of Ferran Conangla."""
    import json as _json
    d = _json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'barryguy3316.json'), encoding='utf-8'))
    keep = (H.LEFTOUT_LOOK, H.DM_COLS, H.DATE_WHOLE, H.JOIN_DATES, dict(H.ARTISTS), dict(H.ARTIST_INFO), dict(H.AREA_INFO), list(H.MB_SEARCH.get('area', [])))
    fc = H.uid('fcfcfcfc', 1)
    H.ARTISTS[7101] = (fc, 'Ferran Conangla')
    H.ARTIST_INFO[fc] = {'type': 'Person', 'country': 'ES'}
    bes, bve, cat, es, anz, ve = (H.uid('bcbcbcbc', i) for i in range(1, 7))
    H.MB_SEARCH['area'] = keep[7] + [{'id': bve, 'name': 'Barcelona', 'type': 'City', 'disambiguation': '', 'score': 100}, {'id': bes, 'name': 'Barcelona', 'type': 'City', 'disambiguation': '', 'score': 100}]
    H.AREA_INFO.update({bes: {'name': 'Barcelona', 'type': 'City', 'parent': cat}, cat: {'name': 'Catalonia', 'type': 'Subdivision', 'parent': es}, es: {'name': 'Spain', 'type': 'Country', 'iso1': ['ES']},
                        bve: {'name': 'Barcelona', 'type': 'City', 'parent': anz}, anz: {'name': 'Anzoátegui', 'type': 'Subdivision', 'parent': ve}, ve: {'name': 'Venezuela', 'type': 'Country', 'iso1': ['VE']}})

    def act(pg):
        H.wait_for(pg, "[...window.__S.artists.values()].some(a => a.name === 'Barcelona' && (a.nameHits || []).length)", 30)
        H.wait_still(pg, "JSON.stringify([...window.__S.artists.values()].map(a => a.nameHits || []))", 10, 600)
        if os.environ.get('DCI_SHOT'):
            pg.set_viewport_size({'width': 1500, 'height': 2400})
            H.settle(pg, 600)
            pg.screenshot(path=os.environ['DCI_SHOT'] + '-page.png', full_page=False)
            loc = pg.locator('[data-el=dm]')
            if loc.count():
                loc.first.screenshot(path=os.environ['DCI_SHOT'] + '-dm.png')
        return pg.evaluate("""(() => { const S = window.__S; const nm = (r) => (S.artists.get(r.artistKey) || {}).name;
          const bcn = [...S.artists.values()].find(a => a.name === 'Barcelona') || {};
          return { held: S.rows.filter(r => r.level === 'skip' && r.uncrOff).map(r => [nm(r), r.raw, r.uncrLevel, [...r.tracks].map(i => i + 1).join(',')]),
            live: { release: S.liveAuto && S.liveAuto.release || '', tracks: S.liveAuto ? [...S.liveAuto.tracks.keys()].map(i => i + 1).sort((a, b) => a - b) : [] },
            bcn: [bcn.company, bcn.entityType || '', (bcn.nameHits || []).map(h => [h.mbid, h.disambiguation || ''])],
            finds: (S.notesDates || []).map(x => [x.text, x.tracks ? [...x.tracks].map(i => i + 1) : null, (x.sentence || '').slice(0, 40)]) }; })()""")
    results = []
    try:
        H.LEFTOUT_LOOK = H.DM_COLS = H.DATE_WHOLE = H.JOIN_DATES = None
        with sync_playwright() as p:
            a = bc3222(p, 'https://mayarecordings.bandcamp.com/album/plays', d['credits'], d['about'], titles=d['titles'], band='Barry Guy', page='Maya Recordings', media_format='2xLP', act=act)
        rows = [(r[0], r[1], r[2], r[3], r[4]) for r in a['rows']]
        x = a['act']
        print('A)', rows, '\n   gehalten:', x['held'], '\n   nicht erkannt:', a['unrec'])
        has = lambda name, raw: [r for r in rows if r[0] == name and r[1] == raw]  # noqa: E731
        results.append([r[4] for r in has('Tryggvi Tryggvason', 'Recorded By')] == ['4'] and has('Ferran Conangla', 'Mastered By') and has('Barcelona', 'Mastered In')
                       and has('Barry Guy', 'Liner Notes') and has('Jim Four', 'Photography [Inside Gatefold]') and has('Albert Irvin', 'Cover art') and has('Jonas Schoder', 'Graphic design')
                       and not [r for r in rows if r[0] in ('Live Recording', 'Barcelona') and r[1] != 'Mastered In']
                       and ['Hubert Stuppner', 'Composed By', 'work', '2'] in x['held'] and not a['unrec'])
        cells = [(c[0], c[1].get('year'), c[1].get('month') or None, c[1].get('day') or None, sorted(int(x) for t in c[2] for x in str(t).split(',') if x)) for c in a['cells']]
        print('B)', cells)
        results.append(('performance', 2000, 8, 1, [4]) in cells and ('performance', 2003, None, None, [6]) in cells and ('performance', 1970, None, None, [1, 2, 3, 5]) in cells)
        print('   finds', x['finds'])
        print('C)', x['live'])
        results.append(x['live']['tracks'] == [1, 2, 3, 4, 5, 6] and not x['live']['release'])  # ([3.318.0] S868)
        print('D)', x['bcn'])
        results.append(x['bcn'][0] and x['bcn'][2] and x['bcn'][2][0][0] == bes and 'Ferran Conangla' in x['bcn'][2][0][1] and not a['errs'])
    finally:
        H.LEFTOUT_LOOK, H.DM_COLS, H.DATE_WHOLE, H.JOIN_DATES = keep[:4]
        H.ARTISTS.clear()
        H.ARTISTS.update(keep[4])
        H.ARTIST_INFO.clear()
        H.ARTIST_INFO.update(keep[5])
        H.AREA_INFO.clear()
        H.AREA_INFO.update(keep[6])
        H.MB_SEARCH['area'] = keep[7]
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_pagedates3317():
    """Credits Importer 3.317.0 (rules S855, S856; collected items F-PAGEDATEPOOL, F-POOLDUP, decided 2026-12-10): Barry Guy "Plays" from Bandcamp
    (data/barryguy3316.json: the credits with "released October 29, 2024", "published …", "modified January 28, 2025"; the about text with "the
    seventies").
    A) The pool: no 2024-10-29, no 2025-01-28 (the dates of the page – only Bandcamp's; until 3.316.0 "Date 2", "Date 3"); 1970 – 1979 once, the
       recording session's (until 3.316.0 also "Date 1 · 1970/1979" of the about text).
    B) Off (S855, S856): as 3.316.0."""
    import json as _json
    d = _json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'barryguy3316.json'), encoding='utf-8'))
    keep = (H.LEFTOUT_LOOK, H.DM_COLS, H.DATE_WHOLE, H.JOIN_DATES)
    results = []
    try:
        H.LEFTOUT_LOOK = H.DM_COLS = H.DATE_WHOLE = H.JOIN_DATES = None
        with sync_playwright() as p:
            a = bc3222(p, 'https://mayarecordings.bandcamp.com/album/plays', d['credits'], d['about'], titles=d['titles'], band='Barry Guy', page='Maya Recordings', media_format='2xLP')
            b = bc3222(p, 'https://mayarecordings.bandcamp.com/album/plays', d['credits'], d['about'], titles=d['titles'], band='Barry Guy', page='Maya Recordings', media_format='2xLP',
                       off=('S855', 'S856'))
        days = lambda out: [x[0] for x in out['pool']]  # noqa: E731
        print('A)', a['pool'], '\nB)', b['pool'])
        results.append('2024-10-29' not in days(a) and '2025-1-28' not in days(a) and days(a).count('1970--') == 1)
        results.append('2024-10-29' in days(b) and '2025-1-28' in days(b) and days(b).count('1970--') == 2)
        results.append(not a.get('errs') and not b.get('errs'))
    finally:
        H.LEFTOUT_LOOK, H.DM_COLS, H.DATE_WHOLE, H.JOIN_DATES = keep
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_lineupauto3318():
    """Credits Importer 3.318.0 (collected item F-LINEUPINSTSAUTO, decided 2026-12-11; rule S866; S339, S609, S217, S840): Bandcamp as in grossmann3313
    (Muriel Grossmann "First Meditations on John Coltrane": the album's lineup, the drone's instruments on the tracks whose page names them), with the quick
    switch "Instruments → release level" (S339) on and "Join with Muriel Grossmann".
    A) The answer of the question "Who plays on which tracks?" ("Keep as proposed", the default) stays: tenor saxophone 1–7, double bass 1, 5, harmonium
       1, 2, 5, bells 1, 5, percussion 1, tanpura 1, 2, 5, shaker 2 – each on the recordings of its tracks, nothing on the release level, no
       "⑃ on the release level" by itself (until 3.317.0 all of them on the release level and "instruments" on all seven tracks).
    B) The rule off: the quick switch puts her instruments on the release level by itself (as until 3.317.0)."""
    import copy
    rec0, titles0, media0, attrs0, main0, ws0 = list(H.REC), list(H.TITLES), H.MEDIA, copy.deepcopy(H.ATTRS), H.MAIN, H.ws_release
    pages0 = dict(H.BC_PAGES)
    ALBUM = 'https://grossmann.bandcamp.com/album/first-meditations'
    BAND = 'https://grossmann.bandcamp.com'
    titles = ['Love', 'Compassion', 'Joy', 'Consequences', 'Serenity', 'Consequences alt take(3)', 'Consequences alt take(6)']
    slugs = ['love', 'compassion-2', 'joy', 'consequences', 'serenity', 'consequences-alt-take-3', 'consequences-alt-take-6']
    H.REC[:] = [H.uid('bbbbbbbb', i) for i in range(1, 8)]
    H.TITLES[:] = titles
    H.MEDIA = [7]
    for i, n, par, al in ((9801, 'tenor saxophone', 9106, []), (9802, 'harmonium', 14, []), (9803, 'percussion', 14, []), (9804, 'shaker', 14, []), (9805, 'tanpura', 14, ['tambura']), (9806, 'bells', 14, [])):
        H.attr(i, n, 14, par, aliases=al)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    quartet = """Muriel Grossmann - Tenor Saxophone
Radomir Milojkovic - Guitar
Abel Boquera - Hammond B3 Organ
Uros Stamenkovic - Drums"""
    full = """Personnel
""" + quartet + """

Drone Orchestra. Muriel - Bowed Bass, Harmonium, Tibetian Bells, Percussion, Tambura

Production
Produced by Muriel Grossmann and Radomir Milojkovic
Recorded on Nov 16, 2025, at Sonic Vista Studios by Henry Sarmiento
Mixed and Mastered by Frank Jacobsen – SFJ Productions
Lacquer Cut by Jukka Sarapää at Timmion Cutting (vinyl)
Cover Painting by Blake Duris
Typeface Design by Daria Kadushkina
Liner Notes by Leon T. Smith III
Layout by Ilja Tulit

Vinyl Edition
Catalog Number: DR 42126 LP
CD Edition
Catalog Number: DR 21 CD
℗ & © 2026 DreamlandRecords"""
    tp = {1: full,
          2: quartet + '\n\nDrone Orchestra. Muriel - Harmonium, Shaker, Tambura',
          3: quartet, 4: quartet,
          5: quartet + '\n\nDrone Orchestra. Muriel - Bowed Bass, Harmonium, Tibetian Bells, Tambura',
          6: quartet, 7: quartet}
    H.BC_PAGES[ALBUM] = H.bc_page({'artist': 'Muriel Grossmann', 'current': {'title': 'First Meditations on John Coltrane', 'credits': full, 'about': 'This album is a tribute to the person and spirit of John Coltrane.'},
                                   'trackinfo': [{'track_num': i + 1, 'title': tt, 'title_link': f'/track/{slugs[i]}', 'duration': 300.0} for i, tt in enumerate(titles)]})
    for i, tt in enumerate(titles):
        H.BC_PAGES[f'{BAND}/track/{slugs[i]}'] = H.bc_page({'current': {'title': tt, 'credits': tp[i + 1], 'about': 'all tunes composed by John Coltrane. Published by Jowcol Music (BMI)'}})
    orig_ws = ws0
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)

    def ws():
        d = orig_ws()
        d['relations'] = [x for x in d['relations'] if x.get('type') != 'discogs'] + [{'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}}]
        for m in d['media']:
            m['format'] = 'Digital Media'
        return d
    H.ws_release = ws
    ROWS = """() => window.__S.rows.filter(r => /Muriel|Radomir|Abel|Uros/.test((window.__S.artists.get(r.artistKey) || {}).name || '') && (r.types || []).includes('instrument')).map(r => [(window.__S.artists.get(r.artistKey) || {}).name, r.primaryText || '', r.level, [...r.tracks].sort((a, b) => a - b).map(t => t + 1).join(',')])"""

    def run(p, off=(), join=False):
        H.RULES_OFF = list(off)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            pg, errs = H.open_mb_edit(H.new_context(b), companion=False, gm_xhr=True)
        finally:
            H.RULES_OFF = []
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        if join:
            pg.evaluate("document.querySelector('[data-act=fnl-join]').click()")
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
        out = {'rows': pg.evaluate(ROWS), 'insts': pg.evaluate("[...window.__S.artists.values()].filter(a => /Muriel/.test(a.name)).map(a => [a.name, a.insts || ''])"), 'q': pg.evaluate("[...document.querySelectorAll('.dci-dglineup .dci-dgl-list li')].map(x => x.textContent.replace(/\\s+/g, ' ').trim())"),
               'hint': pg.evaluate("[...document.querySelectorAll('[data-el=label-hint], .dci-hint')].map(x => x.textContent.replace(/\\s+/g, ' ').trim()).filter(t => /track pages give/.test(t))"), 'errs': errs}
        b.close()
        return out
    WANT = {'double bass': '1,5', 'harmonium': '1,2,5', 'bells': '1,5', 'percussion': '1', 'tanpura': '1,2,5', 'shaker': '2', 'tenor saxophone': '1,2,3,4,5,6,7'}
    results = []
    try:
        with sync_playwright() as p:
            a = run(p, off=['+S339'], join=True)
            for r in a['rows']:
                print('   ', r)
            print('A)', a['insts'], a['errs'])
            mg = {r[1]: r[3] for r in a['rows'] if r[0] == 'Muriel Grossmann' and r[2] == 'recording'}
            results.append(mg == WANT and not any(r[0] == 'Muriel Grossmann' and r[2] == 'release' for r in a['rows'])
                           and ['Muriel Grossmann', ''] in a['insts'] and not a['errs'])
            b = run(p, off=['+S339', 'S866'], join=True)
            print('B)', b['insts'], [r for r in b['rows'] if r[0] == 'Muriel Grossmann'])
            results.append(any(x[1] == 'release' for x in b['insts']) and any(r[0] == 'Muriel Grossmann' and r[2] == 'release' for r in b['rows']))
    finally:
        H.REC[:], H.TITLES[:], H.MEDIA, H.MAIN, H.ws_release = rec0, titles0, media0, main0, ws0
        H.ATTRS.clear()
        H.ATTRS.update(attrs0)
        H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
        H.BC_PAGES.clear()
        H.BC_PAGES.update(pages0)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def bg318(p, act, titles=None, off=(), bc_titles=None):
    """Barry Guy "Plays" (data/barryguy3316.json, the about text in other words) as in barryguy3316; `bc_titles`: Bandcamp's titles of the tracks."""
    import json as _json
    d = _json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'barryguy3316.json'), encoding='utf-8'))
    extra = {'trackinfo': [{'track_num': i + 1, 'title': t, 'duration': 300.0} for i, t in enumerate(bc_titles)]} if bc_titles else {}
    return bc3222(p, 'https://mayarecordings.bandcamp.com/album/plays', d['credits'], d['about'], titles=titles or d['titles'], band='Barry Guy', page='Maya Recordings',
                  media_format='2xLP', act=act, off=list(off), extra=extra)


BG_ROWS318 = """(() => { const S = window.__S; const nm = (r) => (S.artists.get(r.artistKey) || {}).name; const pe = (id) => (S.datePool.find(d => d.id === id) || {});
  const fv = (d) => d && d.begin ? [d.begin.year, d.begin.month, d.begin.day].filter(Boolean).join('-') : '';
  return S.rows.filter(r => r.level !== 'skip').map(r => [nm(r), r.raw, r.level, [...r.tracks].map(i => i + 1).sort((a, b) => a - b).join(','), r.date && r.date.poolId ? fv(pe(r.date.poolId)) : '']); })()"""


def case_bgdates3318():
    """Credits Importer 3.318.0 (collected items F-HANDROWDATE, F-LIVECOMDATE, F-LIVEEXCEPT; rules S865, S867, S868; decided 2026-12-11): Barry Guy "Plays"
    (Bandcamp, as barryguy3316), the date matrix applied, then "double bass" added by hand for an entry on all six tracks.
    A) The new row follows the date matrix only: track 4 2000-08-01, track 6 2003, tracks 1, 2, 3, 5 without a date (their cell: "None – release level
       only"); until 3.317.0 2000-08-01 – the date most rows of the group had – on all six.
    B) Live: all six tracks ("apart from “Memo I” recorded on …" takes Memo I out of the date, not of "live"; until 3.317.0 not track 4).
    C) The live comments: the date of the date matrix where the recordings get one – "live, 2000‐08‐01" (track 4), "live, 2003" (track 6), "live" for the
       others (their period goes to no recording here); until 3.317.0 "live" for all.
    D) The rules off: as until 3.317.0."""
    keep = (H.LEFTOUT_LOOK, H.DM_COLS, H.DATE_WHOLE, H.JOIN_DATES, H.MAIN)
    H.MAIN = H.MAIN.replace('  function liveProposals() {', '  window.__lp = () => liveProposals().map((p) => [p.pos, p.auto]);\n  function liveProposals() {', 1)

    def act(pg):
        H.settle(pg, 2500)
        pg.click('[data-act=dm-apply]')
        H.settle(pg, 1500)
        pg.evaluate("document.querySelector('[data-el=manual]').hidden = false")
        H.manual_open(pg)
        pg.fill('[data-f=manual-artist]', f'https://musicbrainz.org/artist/{H.ARTISTS[3001][0]}')
        pg.fill('[data-f=manual-role]', 'double bass')
        pg.click('[data-act=add-manual]')
        H.settle(pg, 1500)
        return {'rows': pg.evaluate(BG_ROWS318), 'lp': pg.evaluate('window.__lp ? window.__lp() : null'),
                'live': pg.evaluate('window.__S.liveAuto ? [...window.__S.liveAuto.tracks.keys()].map(i => i + 1).sort((a, b) => a - b) : []')}
    results = []
    try:
        H.LEFTOUT_LOOK = H.DM_COLS = H.DATE_WHOLE = H.JOIN_DATES = None
        with sync_playwright() as p:
            a = bg318(p, act)
            b = bg318(p, act, off=['S865', 'S867', 'S868'])
        x, y = a['act'], b['act']
        bm = sorted((r[3], r[4]) for r in x['rows'] if r[0] == 'Bass Man')
        print('A)', bm)
        results.append(bm == [('1,2,3,5', ''), ('4', '2000-8-1'), ('6', '2003')] and not a['errs'])
        print('B)', x['live'])
        results.append(x['live'] == [1, 2, 3, 4, 5, 6])
        lp = dict((k, v) for k, v in (x['lp'] or []))
        print('C)', lp)
        results.append(lp.get('4') == 'live, 2000‐08‐01' and lp.get('6') == 'live, 2003' and all(lp.get(k) == 'live' for k in ('2', '3', '5')))
        bm2 = sorted((r[3], r[4]) for r in y['rows'] if r[0] == 'Bass Man')
        lp2 = dict((k, v) for k, v in (y['lp'] or []))
        print('D)', bm2, y['live'], lp2)
        results.append(('1,2,3,4,5,6', '2000-8-1') in bm2 and y['live'] == [1, 2, 3, 5, 6] and all(v == 'live' for v in lp2.values()))
    finally:
        H.LEFTOUT_LOOK, H.DM_COLS, H.DATE_WHOLE, H.JOIN_DATES, H.MAIN = keep
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_titlecomp3318():
    """Credits Importer 3.318.0 (collected items F-TITLECOMPOSER, F-TITLECITYNAME; rules S869 – a quick switch, off –, S870, S088; decided 2026-12-11): Barry Guy
    "Plays" with Bandcamp's titles "Essay (1975 · Luca Lombardi)" … "Anaklasis (2002 · Barry Guy)" (MusicBrainz's without the brackets).
    A) The quick switch off (the default): no composer from the titles; since 3.362.0 one question for the list above
       the lines left out (a player of the import has one of the names).
    B) "Composers from titles" on: each name the composer (writer) of its track's work – Luca Lombardi 1, Hubert Stuppner 2, Iannis Xenakis 3, Bernard Rands 4,
       John Anthony Celona 5, Barry Guy 6 –, each year a date of Composition with its track in the date matrix (1975 · 1, 1978 · 2, 1976 · 3, 1971 · 4,
       1977 · 5, 2002 · 6).
    C) "Composers": the release read again – the composers there.
    D) Bandcamp's titles with names alone ("Essay (Luca Lombardi)" …) on this live release: no city "recorded in" (MusicBrainz has no area of these names);
       S870 off: "recorded in" each name (as until 3.317.0)."""
    keep = (H.LEFTOUT_LOOK, H.DM_COLS, H.DATE_WHOLE, H.JOIN_DATES)
    BR = ['Essay (1975 · Luca Lombardi)', 'Ausdrücke - Rondo für einen Clown (1978 · Hubert Stuppner)', 'Theraps (1976 · Iannis Xenakis)', 'Memo I (1971 · Bernard Rands)',
          'Voicings (1977 · John Anthony Celona)', 'Anaklasis (2002 · Barry Guy)']
    PLAIN = [t.split(' (')[0] for t in BR]
    NAMES = [t.split(' (')[0] + ' (' + t.split('· ')[1] for t in BR]
    WANT = {'Luca Lombardi': '1', 'Hubert Stuppner': '2', 'Iannis Xenakis': '3', 'Bernard Rands': '4', 'John Anthony Celona': '5', 'Barry Guy': '6'}

    def act(click=False):
        def go(pg):
            H.settle(pg, 2500)
            if click:
                pg.click('[data-act=tcomp-answer][data-role=composer]')
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 60)
                H.settle(pg, 2500)
            return {'rows': pg.evaluate(BG_ROWS318), 'hint': pg.evaluate("(document.querySelector('[data-el=tcomp-ask]') || {}).textContent || ''"),
                    'comp': pg.evaluate("""(() => { const S = window.__S; return ((S.dm || {}).cells || []).filter(c => c.col === 'composition').map(c => [((S.datePool.find(d => d.id === c.date) || {}).begin || {}).year,
                      (c.tgs || []).map(id => [...(((S.trackPool || []).find(g => g.id === id) || {}).tracks || [])].map(i => i + 1).join(',')).join(',')]); })()"""),
                    'cities': pg.evaluate("[...window.__S.artists.values()].filter(a => a.titleCity).map(a => a.name)")}
        return go
    comp = lambda rows: {r[0]: r[3] for r in rows if r[2] == 'work' and r[1] == 'Written-By'}  # noqa: E731
    results = []
    try:
        H.LEFTOUT_LOOK = H.DM_COLS = H.DATE_WHOLE = H.JOIN_DATES = None
        with sync_playwright() as p:
            a = bg318(p, act(), titles=PLAIN, bc_titles=BR)
            b = bg318(p, act(), titles=PLAIN, bc_titles=BR, off=['+S869'])
            c = bg318(p, act(click=True), titles=PLAIN, bc_titles=BR)
            d = bg318(p, act(), titles=PLAIN, bc_titles=NAMES)
            e = bg318(p, act(), titles=PLAIN, bc_titles=NAMES, off=['S870'])
        print('A)', comp(a['act']['rows']), a['act']['hint'][:160])
        results.append(not comp(a['act']['rows']) and 'Composers' in a['act']['hint'] and not a['errs'])
        print('B)', comp(b['act']['rows']), sorted(b['act']['comp']))
        results.append(comp(b['act']['rows']) == WANT and sorted(b['act']['comp']) == [[1971, '4'], [1975, '1'], [1976, '3'], [1977, '5'], [1978, '2'], [2002, '6']]
                       and not b['act']['hint'] and not b['errs'])
        print('C)', comp(c['act']['rows']))
        results.append(comp(c['act']['rows']) == WANT and not c['act']['hint'])
        print('D)', d['act']['cities'], [r for r in d['act']['rows'] if r[1] == 'Recorded In'], '| off:', e['act']['cities'])
        results.append(not d['act']['cities'] and not [r for r in d['act']['rows'] if r[1] == 'Recorded In'] and len(e['act']['cities']) >= 5)
    finally:
        H.LEFTOUT_LOOK, H.DM_COLS, H.DATE_WHOLE, H.JOIN_DATES = keep
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


WB_CREDITS318 = '''released December 4, 2026
published December 4, 2026

1. Winter Boogie part 1
2. Winter Boogie part 2
3. What time do we meet?
4. Swing it wide!
5. Sweeping Tongues
6. Trinkle Tinkle

All Music by Alexander von Schlippenbach (GEMA) and Paal Nilssen-Love (TONO) except “Trinkle Tinkle” by Thelonious Monk.
Track 1 has quotes from “Green Chimneys”, track 3 from “Reflections”; both by Thelonious Monk.
Recorded live in concert 8th January 2026 at Kunstnernes Hus, all-Ears festival, Oslo Norway
Recorded by Magnus Nergaard
Mixed and mastered by Joe Talia
Produced by Paal Nilssen-Love
Cover and lay out by Lasse Marhaug

PNL 070'''


def case_winterboogie3318():
    """Credits Importer 3.318.0 (collected items F-TITLEFUZZY, F-EXCEPTBY, F-QUOTESLINE, F-LAYOUTSPACE; rules S871 – S874; decided 2026-12-11): "Winter Boogie"
    (Alexander von Schlippenbach / Paal Nilssen-Love, PNL Records, Bandcamp) – the track list of its credits writes "6. Trinkle Tinkle", the tracks are "Trincle
    Tincle" (MusicBrainz and Bandcamp's list).
    A) "All Music by A (GEMA) and B (TONO) except “Trinkle Tinkle” by Thelonious Monk.": Schlippenbach and Nilssen-Love on tracks 1 – 5, Monk on track 6; no
       entry GEMA or TONO (until 3.317.0 Schlippenbach alone on all six, Nilssen-Love lost, the societies on Skip).
    B) "6. Trinkle Tinkle" left out as a title of the track list, with MusicBrainz's spelling "Trincle Tincle" (until 3.317.0 not recognized).
    C) "Track 1 has quotes from …; both by Thelonious Monk." left out as a quotation (until 3.317.0 not recognized); "Cover and lay out by Lasse Marhaug":
       cover and layout.
    D) The rules off: as until 3.317.0."""
    MB = ['Winter Boogie Part 1', 'Winter Boogie Part 2', 'What Time Do We Meet?', 'Swing It Wide', 'Sweeping Tongues', 'Trincle Tincle']
    BC = ['Winter Boogie part 1', 'Winter Boogie part 2', 'What time do we meet?', 'Swing it Wide', 'Sweeping Tongues', 'Trincle Tincle']

    def act(pg):
        H.settle(pg, 2500)
        return pg.evaluate("[...window.__S.artists.values()].filter(a => /GEMA|TONO/.test(a.name)).map(a => a.name)")
    results = []
    with sync_playwright() as p:
        kw = dict(titles=MB, band='Alexander von Schlippenbach / Paal Nilssen-Love', page='PNL Records', act=act,
                  extra={'trackinfo': [{'track_num': i + 1, 'title': t, 'duration': 300.0} for i, t in enumerate(BC)]})
        a = bc3222(p, 'https://pnlrecords.bandcamp.com/album/winter-boogie', WB_CREDITS318, '', **kw)
        b = bc3222(p, 'https://pnlrecords.bandcamp.com/album/winter-boogie', WB_CREDITS318, '', off=['S871', 'S872', 'S873', 'S874'], **kw)
    rows = [(r[0], r[1], r[3], r[4]) for r in a['rows']]
    comp = sorted((r[0], r[3]) for r in rows if r[2] == 'work')
    print('A)', comp, a['act'])
    results.append(comp == [('Alexander von Schlippenbach', '1,2,3,4,5'), ('Paal Nilssen-Love', '1,2,3,4,5'), ('Thelonious Monk', '6')] and not a['act'] and not a['errs'])
    ign = {t: w for t, w in a['ign']}
    print('B)', ign.get('6. Trinkle Tinkle'), a['unrec'])
    results.append(ign.get('6. Trinkle Tinkle') == 'trackTitleSpelled' and not a['unrec'])
    lm = sorted(r[1] for r in rows if r[0] == 'Lasse Marhaug')
    print('C)', ign.get('Track 1 has quotes from “Green Chimneys”, track 3 from “Reflections”; both by Thelonious Monk.'), lm)
    results.append(ign.get('Track 1 has quotes from “Green Chimneys”, track 3 from “Reflections”; both by Thelonious Monk.') == 'quote' and lm == ['Cover By', 'Layout'])
    comp2 = sorted((r[0], r[4]) for r in b['rows'] if r[3] == 'work')
    print('D)', comp2, b['unrec'])
    results.append(comp2 == [('Alexander von Schlippenbach', '1,2,3,4,5,6')] and '6. Trinkle Tinkle' in b['unrec']
                   and any(u.startswith('Track 1 has quotes') for u in b['unrec']) and 'Cover and lay out by Lasse Marhaug' in b['unrec'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


AND3319 = '''Raúl Ponce Ramírez- Batería y sintetizador
Jonás®- Voz y sintetizador
Ana Prieto - Guitarra y voz
Luca Bianchi - Chitarra e voce
Hans Becker - Bass und Gesang
Tom Archer - Drums and synthesizer
Pau Serra - flauta y tamboril
Sam Pike - pipe and tabor
Eva Lind - Voz, flauta y tamboril
Barry Guy - double bass, sticks-and-stones
Ole Moe - Words and Music
Luc Martin - Basse et chant
Ines Kurz - Einhandflöte und Tabor'''


def case_andlastword3319():
    """Credits Importer 3.319.0 (collected item F-ANDLASTWORD, rule S875; Diles que no me maten "Cayó de su Gloria el Diablo"): the instruments with
    the aliases MusicBrainz has for them in every language (smoke/data/mb_instrument_aliases.json – "sintetizador" is synthesizer).
    A) "Raúl Ponce Ramírez- Batería y sintetizador", "Jonás®- Voz y sintetizador" and their neighbours in Spanish, Italian, German and English – two
       roles each (French: "Basse et chant"), no line not recognized (until 3.318.0 the whole was one instrument by its last word, the line not recognized); "flauta y
       tamboril", "Einhandflöte und Tabor" and "pipe and tabor" – MusicBrainz's one instrument of that name – one role each, in a list too ("Voz, flauta y tamboril");
       neighbours: "double bass, sticks-and-stones" two roles; "Words and Music" a writer (until 3.318.0 "Words" not recognized).
    B) S875 off: the two lines of Diles not recognized (as until 3.318.0)."""
    undo = H.mb_aliases()
    H.attr(9810, 'pipe and tabor', 14, 14)
    results = []
    try:
        with sync_playwright() as p:
            a = bc3222(p, 'https://dilesquenomematen.bandcamp.com/album/cay-de-su-gloria-el-diablo', AND3319, '', titles=['I', 'II', 'III'], band='Diles que no me maten')
            b = bc3222(p, 'https://dilesquenomematen.bandcamp.com/album/cay-de-su-gloria-el-diablo', AND3319, '', titles=['I', 'II', 'III'], band='Diles que no me maten', off=['S875'])
    finally:
        undo()
        H.ATTRS.pop(9810, None)
    per = {}
    for r in a['rows']:
        per.setdefault(r[0], []).append(r[5] or r[1])
    print('A)', {k: sorted(v) for k, v in per.items()}, a['unrec'])
    two = ['Raúl Ponce Ramírez', 'Jonás', 'Ana Prieto', 'Luca Bianchi', 'Hans Becker', 'Tom Archer', 'Luc Martin']
    results.append(all(len(per.get(n, [])) == 2 for n in two) and per.get('Pau Serra') == ['pipe and tabor'] and per.get('Sam Pike') == ['pipe and tabor'] and per.get('Ines Kurz') == ['pipe and tabor']
                   and sorted(per.get('Eva Lind', [])) == ['Voz', 'pipe and tabor'] and sorted(per.get('Barry Guy', [])) == ['double bass', 'sticks-and-stones']
                   and sorted(r[2] for r in a['rows'] if r[0] == 'Ole Moe') in (['writer'], ['composer', 'lyricist']) and not a['unrec'] and not a['errs'])
    print('B)', b['unrec'])
    results.append('Raúl Ponce Ramírez- Batería y sintetizador' in b['unrec'] and 'Jonás®- Voz y sintetizador' in b['unrec'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def wb3319(p, act, off=(), credits=None, about='', monk_rec=True):
    """Winter Boogie (as winterboogie3318) with Thelonious Monk and his works in MusicBrainz ([3.323.0] and his own recording of "Trinkle Tinkle",
    1952 – monk_rec False: none)."""
    MB = ['Winter Boogie Part 1', 'Winter Boogie Part 2', 'What Time Do We Meet?', 'Swing It Wide', 'Sweeping Tongues', 'Trincle Tincle']
    MONK, AVS, PNL = H.uid('dddddddd', 3991), H.uid('dddddddd', 3992), H.uid('dddddddd', 3993)
    keep = (dict(H.ARTISTS), list(H.RELEASE_AC), dict(H.ARTIST_WORKS), H.MAIN, dict(H.LTS[278]), dict(H.ATTRS), dict(H.LINKED['link_type']), dict(H.LINKED['link_attribute_type']),
            list(H.WORK_SEARCH), dict(H.ARTIST_RECORDINGS))
    # ([3.323.0] F-COVEROLDER) Monk's own recording of "Trinkle Tinkle" (1952), as in MusicBrainz – an older recording of another artist (S897)
    if monk_rec:
        H.ARTIST_RECORDINGS[MONK] = [{'title': 'Trinkle Tinkle', 'work': {'id': WB3319_WT, 'title': 'Trinkle Tinkle'}, 'date': '1952-11-21'}]
    # Monk's work in MusicBrainz's search of works too (with its composer), as in MusicBrainz
    H.WORK_SEARCH.append({'id': WB3319_WT, 'title': 'Trinkle Tinkle', 'type': 'Song', 'aliases': [],
                          'relations': [{'target-type': 'artist', 'type': 'composer', 'artist': {'id': MONK, 'name': 'Thelonious Monk'}}]})
    # the attributes of "performance" as in MusicBrainz (cover, live, medley)
    for i, n in [(567, 'cover'), (578, 'live'), (750, 'medley')]:
        H.attr(i, n, i)
    H.lt(278, H.LTS[278]['gid'], 'performance', 'recording', 'work', (567, 578, 750))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.ARTISTS[3991], H.ARTISTS[3992], H.ARTISTS[3993] = (MONK, 'Thelonious Monk'), (AVS, 'Alexander von Schlippenbach'), (PNL, 'Paal Nilssen-Love')
    H.RELEASE_AC[:] = [(AVS, 'Alexander von Schlippenbach', 'Alexander von Schlippenbach', ' / '), (PNL, 'Paal Nilssen-Love', 'Paal Nilssen-Love', '')]
    H.ARTIST_WORKS[MONK] = [{'id': WB3319_WT, 'title': 'Trinkle Tinkle', 'type': 'Song', 'aliases': []}, {'id': H.uid('99999991', 2), 'title': 'Green Chimneys', 'type': 'Song', 'aliases': []},
                            {'id': H.uid('99999991', 3), 'title': 'Reflections', 'type': 'Song', 'aliases': []}]
    H.MAIN = (H.MAIN.replace('  function linkAttrsOf(i, work) {', '  window.__wft = (i) => worksForTrack(i).map((w) => [w.title, w.origin || "", [...linkAttrsOf(i, w)]]);\n  function linkAttrsOf(i, work) {', 1)
              .replace('  function planPendingWork(i) {', '  window.__ppw = (i) => { planPendingWork(i); renderWorks(); };\n  function planPendingWork(i) {', 1))
    try:
        return bc3222(p, 'https://pnlrecords.bandcamp.com/album/winter-boogie', credits or WB_CREDITS318, about, titles=MB, band='Alexander von Schlippenbach / Paal Nilssen-Love', page='PNL Records',
                      act=act, off=list(off), extra={'trackinfo': [{'track_num': i + 1, 'title': t, 'duration': 300.0} for i, t in enumerate(MB)]})
    finally:
        H.ARTISTS.clear(); H.ARTISTS.update(keep[0])
        H.RELEASE_AC[:] = keep[1]
        H.ARTIST_WORKS.clear(); H.ARTIST_WORKS.update(keep[2])
        H.MAIN = keep[3]
        H.LTS[278] = keep[4]
        H.ATTRS.clear(); H.ATTRS.update(keep[5])
        H.LINKED['link_type'] = keep[6]
        H.LINKED['link_attribute_type'] = keep[7]
        H.WORK_SEARCH[:] = keep[8]
        H.ARTIST_RECORDINGS.clear(); H.ARTIST_RECORDINGS.update(keep[9])


WB3319_WT = H.uid('99999991', 1)
WB3319_MONK = H.uid('dddddddd', 3991)


def case_quotedup3319():
    """Credits Importer 3.319.0 (collected item F-QUOTEDEDUP, rule S876; Winter Boogie): "Track 1 has quotes from “Green Chimneys”, track 3 from
    “Reflections”; both by Thelonious Monk." – both quotations offered ("quotes music from": Green Chimneys on track 1, Reflections on track 3; until
    3.318.0 the second was lost as the same line); S876 off: only the first. The same line in "about" too: each once."""
    def act(pg):
        H.settle(pg, 2500)
        return pg.evaluate("[...(window.__S.workRels || new Map())].map(([i, l]) => [i + 1, l.filter(r => r.kind === 'music').map(r => r.title)]).filter(x => x[1].length).sort((a, b) => a[0] - b[0])")
    results = []
    line = 'Track 1 has quotes from “Green Chimneys”, track 3 from “Reflections”; both by Thelonious Monk.'
    with sync_playwright() as p:
        a = wb3319(p, act)
        b = wb3319(p, act, off=['S876'])
        c = wb3319(p, act, about=line)
    print('A)', a['act'], '| aus:', b['act'], '| about:', c['act'])
    results.append(a['act'] == [[1, ['Green Chimneys']], [3, ['Reflections']]] and b['act'] == [[1, ['Green Chimneys']]] and not a['errs'])
    results.append(c['act'] == [[1, ['Green Chimneys']], [3, ['Reflections']]])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_spellcover3319():
    """Credits Importer 3.319.0 (collected items F-SPELLWORKSEARCH, F-COVERCOMPOSER, F-LAYOUTCREDIT; rules S877, S878, S874; Winter Boogie): the
    track "Trincle Tincle", the text's list "6. Trinkle Tinkle", "… except “Trinkle Tinkle” by Thelonious Monk".
    A) Monk's work "Trinkle Tinkle" found for track 6 under the text's spelling (until 3.318.0 none), with Monk as its composer; the search
       of the work too (logged: "work found under the title as the text writes it").
    B) The work taken: "cover" set by itself (Monk writes, performs nothing); a new work instead ("＋ New"): "cover" too (until 3.318.0 never).
    C) "Cover and lay out by Lasse Marhaug": cover and design credited "lay out" (until 3.318.0 "layout").
    D) S877 and S878 off: no work found, no "cover" on a new work."""
    def act(pg):
        H.settle(pg, 3000)
        # Thelonious Monk taken (his name found in MusicBrainz)
        m = pg.locator(f'[data-act=name-use][data-mbid="{WB3319_MONK}"]')
        if m.count():
            m.first.evaluate('x => x.click()')
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            H.settle(pg, 3000)
        out = {'hits': pg.evaluate("((window.__S.artistWorkHits || new Map()).get(5) || []).map(w => [w.title, w.composerName || ''])"),
               'log': pg.evaluate("[...document.querySelectorAll('#dci-log li')].map(li => li.textContent).filter(t => /as the text writes it/.test(t))")}
        b = pg.locator(f'tr[data-work="5"] [data-act=work-pick][data-gid="{WB3319_WT}"]')
        if b.count():
            b.first.evaluate('x => x.click()')
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            H.settle(pg, 2000)
        out['picked'] = pg.evaluate("window.__wft(5)")
        pg.evaluate("window.__S.workPlan.delete(5); window.__ppw(5)")
        H.settle(pg, 2000)
        out['new'] = pg.evaluate("window.__wft(5)")
        out['lm'] = pg.evaluate("window.__S.rows.filter(r => (window.__S.artists.get(r.artistKey) || {}).name === 'Lasse Marhaug').map(r => [r.raw, r.roleCredit || '']).sort()")
        return out
    results = []
    with sync_playwright() as p:
        a = wb3319(p, act)
        d = wb3319(p, act, off=['S877', 'S878'])
    x, y = a['act'], d['act']
    print('A)', x['hits'], x['log'])
    results.append(['Trinkle Tinkle', 'Thelonious Monk'] in x['hits'] and any('Trinkle Tinkle' in t for t in x['log']))
    print('B)', x['picked'], x['new'])
    results.append(any(w[0] == 'Trinkle Tinkle' and 'cover' in w[2] for w in x['picked']) and any(w[1] == 'pending' and 'cover' in w[2] for w in x['new']))
    print('C)', x['lm'])
    results.append(x['lm'] == [['Cover By', 'cover'], ['Layout', 'lay out']] or x['lm'] == [['Cover By', ''], ['Layout', 'lay out']])
    print('D)', y['hits'], y['new'])
    results.append(not any(h[0] == 'Trinkle Tinkle' for h in y['hits']) and not any('cover' in w[2] for w in y['new']) and not a['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_coverneighbours3319():
    """Credits Importer 3.319.0 (collected item F-COVERCOMPOSER, rule S878; Winter Boogie): the neighbours that get no "cover".
    A) "… except “Trinkle Tinkle” by Paal Nilssen-Love" – he plays on the release: no "cover" on a new work.
    B) Thelonious Monk a member of a group that performs (MusicBrainz's "member of band"): no "cover", neither on his work nor on a new one."""
    def act(pg):
        H.settle(pg, 3000)
        m = pg.locator(f'[data-act=name-use][data-mbid="{WB3319_MONK}"]')
        if m.count():
            m.first.evaluate('x => x.click()')
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            H.settle(pg, 3000)
        b = pg.locator(f'tr[data-work="5"] [data-act=work-pick][data-gid="{WB3319_WT}"]')
        out = {}
        if b.count():
            b.first.evaluate('x => x.click()')
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            H.settle(pg, 2000)
            out['picked'] = pg.evaluate("window.__wft(5)")
        pg.evaluate("window.__S.workPlan.delete(5); window.__ppw(5)")
        H.settle(pg, 2000)
        out['new'] = pg.evaluate("window.__wft(5)")
        return out
    results = []
    PNL = H.uid('dddddddd', 3993)
    with sync_playwright() as p:
        a = wb3319(p, act, credits=WB_CREDITS318.replace('except “Trinkle Tinkle” by Thelonious Monk', 'except “Trinkle Tinkle” by Paal Nilssen-Love'))
        H.BAND_MEMBERS[PNL] = [WB3319_MONK]
        try:
            b = wb3319(p, act)
        finally:
            H.BAND_MEMBERS.pop(PNL, None)
    print('A)', a['act'])
    results.append(bool(a['act'].get('new')) and not any('cover' in w[2] for w in a['act']['new']) and not a['errs'])
    print('B)', b['act'])
    results.append(bool(b['act'].get('new')) and not any('cover' in w[2] for w in b['act']['new'] + b['act'].get('picked', [])) and not b['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_studioarea3319():
    """Credits Importer 3.319.0 (collected items F-STUDIOCITYWORD, F-AREAABBR; rules S879, S880, T073; Barry Guy & Maya Homburger): places and areas.
    A) "Recorded at Sotto il Mare Studio Recording, Verona" – the place "Sotto il Mare Studio Recording" (until 3.318.0 "Recording" its town);
       "Mixed at FCM Studios Barcelona" – "FCM Studios Barcelona" in Barcelona (MusicBrainz has the area, no place "FCM Studios" there – since 3.328.0,
       S921; until 3.327.0 "FCM Studios"); "Mastered at Foo Studios Orange" – no area
       "Orange" in MusicBrainz: the place "Foo Studios Orange".
    B) "DDD Designed in Japan, Printed in EU": the area of "EU" is Europe (ISO XE) – not the town Eu.
    C) S879 and S880 off: "Sotto il Mare Studio" with the town "Recording"; "EU" the town Eu.
    Neighbours (A2): "Overdubs recorded at Clouds Studio Verona" – MusicBrainz has that place: whole, no area; "Edited at Bar Studio Records" –
    whole; "Made in E.U." – Europe; "Pressed in UK" – United Kingdom; "EU distribution: Foo Distro" – the distributor, no area; "Mastered at
    Baz Studio (UK)" – the place found (in the United Kingdom)."""
    credits = ('Recorded at Sotto il Mare Studio Recording, Verona\nMixed at FCM Studios Barcelona\nMastered at Foo Studios Orange\n'
               'DDD Designed in Japan, Printed in EU\nOverdubs recorded at Clouds Studio Verona\nEdited at Bar Studio Records\n'
               'Made in E.U.\nPressed in UK\nEU distribution: Foo Distro\nMastered at Baz Studio (UK)')
    EUROPE, EU_TOWN, BCN, VER = H.uid('abababab', 81), H.uid('abababab', 82), H.uid('abababab', 83), H.uid('abababab', 84)
    keep = H.MB_SEARCH.get('area')
    H.MB_SEARCH['area'] = [{'id': EUROPE, 'name': 'Europe', 'type': None, 'iso-3166-1-codes': ['XE']}, {'id': EU_TOWN, 'name': 'Eu', 'type': 'City'},
                           {'id': BCN, 'name': 'Barcelona', 'type': 'City'}, {'id': VER, 'name': 'Verona', 'type': 'City'},
                           {'id': H.uid('abababab', 85), 'name': 'United Kingdom', 'type': 'Country', 'iso-3166-1-codes': ['GB']}]
    keep_pl = H.MB_SEARCH.get('place')
    H.MB_SEARCH['place'] = [{'id': H.uid('abababab', 86), 'name': 'Clouds Studio Verona', 'disambiguation': ''},
                            {'id': H.uid('abababab', 87), 'name': 'Baz Studio', 'disambiguation': '', 'area': {'name': 'United Kingdom'}}]

    def act(pg):
        H.settle(pg, 3000)
        return pg.evaluate("""[...window.__S.artists.values()].filter(a => a.company).map(a => [a.name, a.area || '', (a.nameHits || []).map(h => h.name).slice(0, 2), a.mbName || ''])""")
    results = []
    try:
        with sync_playwright() as p:
            a = bc3222(p, 'https://example.bandcamp.com/album/test', credits, '', act=act)
            b = bc3222(p, 'https://example.bandcamp.com/album/test', credits, '', act=act, off=['S879', 'S880'])
    finally:
        if keep is None:
            H.MB_SEARCH.pop('area', None)
        else:
            H.MB_SEARCH['area'] = keep
        if keep_pl is None:
            H.MB_SEARCH.pop('place', None)
        else:
            H.MB_SEARCH['place'] = keep_pl
    ents = {e[0]: e for e in a['act']}
    print('A)', a['act'])
    results.append('Sotto il Mare Studio Recording' in ents and ents['Sotto il Mare Studio Recording'][1] == 'Verona' and ents.get('FCM Studios Barcelona', [0, ''])[1] == 'Barcelona'
                   and 'Foo Studios Orange' in ents and not ents['Foo Studios Orange'][1])
    eu = ents.get('EU') or next((e for e in a['act'] if e[3] == 'Europe'), None)
    print('B)', eu)
    results.append(bool(eu) and (eu[3] == 'Europe' or (eu[2] or [''])[0] == 'Europe') and 'Eu' not in (eu[2] or [])[:1] and not a['errs'])
    # neighbours: a place MusicBrainz has whole stays whole; a word of the business after "Studio"; the abbreviations written otherwise; "EU
    # distribution" stays the distributor
    print('A2)', [ents.get(k) for k in ('Clouds Studio Verona', 'Bar Studio Records', 'E.U', 'UK', 'Foo Distro', 'Baz Studio')])
    results.append('Clouds Studio Verona' in ents and not ents['Clouds Studio Verona'][1] and 'Bar Studio Records' in ents
                   and (ents.get('E.U', [0, 0, ['']])[2] or [''])[0] == 'Europe' and (ents.get('UK', [0, 0, ['']])[2] or [''])[0] == 'United Kingdom'
                   and 'Foo Distro' in ents and not any(k.startswith('EU dist') for k in ents) and (ents.get('Baz Studio', [0, 0, []])[2] or [''])[:1] == ['Baz Studio'])
    entsb = {e[0]: e for e in b['act']}
    eub = entsb.get('EU')
    print('C)', b['act'])
    results.append('Sotto il Mare Studio' in entsb and bool(eub) and (eub[3] == 'Eu' or (eub[2] or [''])[0] == 'Eu'))
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


SR3320_CREDITS = '''Recorded at the Timehouse 2026,
Original art on each cover (300) by Steve
Mastered by Steve
Insert card design by Nathan Youngblood
2026 Soundquest Music BMI'''
SR3320_ABOUT = '''A long piece of slowly moving ambient music.
Every cover is a one-of-a-kind handmade printed art piece created by Steve between 2021 and 2026.
There will be no other physical release once they are gone.'''
SR3320_CD = 'Handmade printed cover by Steve, numbered. signed LTD 300 copies. Every cover is an original creation.'
SR3320_STEVE = H.uid('dddddddd', 3994)


def sr3320(p, act=None, off=(), fmt='Digital Media'):
    """Steve Roach "Sounds From Where" (Bandcamp, one track) – as on the page: the credits, "about" and the text of its CD edition."""
    keep = (dict(H.ARTISTS), list(H.RELEASE_AC), H.ws_release)
    H.ARTISTS[3994] = (SR3320_STEVE, 'Steve Roach')
    H.RELEASE_AC[:] = [(SR3320_STEVE, 'Steve Roach', 'Steve Roach', '')]
    ws0 = H.ws_release

    def ws(full=False):
        # (as in MusicBrainz: the recording without relationships – no work, nobody playing yet)
        d = ws0(full)
        for m in d.get('media', []):
            for t in m.get('tracks', []):
                (t.get('recording') or {})['relations'] = []
        return d
    H.ws_release = ws
    try:
        return bc3222(p, 'https://steveroach.bandcamp.com/album/sounds-from-where', SR3320_CREDITS, SR3320_ABOUT, titles=['Sounds From Where'], band='Steve Roach',
                      packages=[{'type_name': 'Compact Disc (CD)', 'title': 'Sounds From Where (CD)', 'description': SR3320_CD}], media_format=fmt, off=list(off), act=act)
    finally:
        H.ARTISTS.clear(); H.ARTISTS.update(keep[0])
        H.RELEASE_AC[:] = keep[1]
        H.ws_release = keep[2]


def sr3320_state(pg):
    return pg.evaluate("""(() => { const S = window.__S; const nm = (r) => (S.artists.get(r.artistKey) || {}).name;
      return { rows: S.rows.map(r => [nm(r), r.raw, (r.types || []).join('/'), r.level, r.roleCredit || '', r.date ? [r.date.by, r.date.ey].join('–') : '', (r.edAsk || {}).kind || '', r.yhAsk ? 'yh' : '']),
        qs: [...document.querySelectorAll('[data-el=edition][data-kind=physical], [data-el=yearholder]')].map(x => x.dataset.el + ':' + x.textContent.replace(/\\s+/g, ' ').trim().slice(0, 140)),
        ign: ((S.release || {}).ignored || []).map(x => [x.text, x.why]), unrec: (S.release || {}).unrecognized || [],
        pool: S.datePool.map(d => [d.begin ? d.begin.year : '', d.end ? d.end.year : '', d.found || '']) }; })()""")


def case_steveroach3320():
    """Credits Importer 3.320.0 (collected items F-PLACEYEARTAIL, F-ORIGINALART, F-ARTPIECE, F-EDITIONCOVER, F-PROMOLAST, F-YEARPUBSOC, F-PHYSICALPART;
    rules S881 – S886; Steve Roach "Sounds From Where", Bandcamp, a digital release; its CD edition handmade, 300 copies):
    A) "Recorded at the Timehouse 2026," – recorded at Timehouse, 2026 in the pool (until 3.319.0 not recognized).
    B) "Original art on each cover (300) by Steve", "… art piece created by Steve between 2021 and 2026.", "Handmade printed cover by Steve, …" – one
       artwork entry Steve Roach, on Skip with the question "Did Steve Roach make the digital artwork too?" ("Yes, the digital one too" · "No,
       only the CD covers"); "Yes" takes it on the release; 2021 – 2026 the date of the column Artwork (2026 that of the recording session); "on each cover (300)", "numbered", "signed LTD 300 copies" left
       out as the edition, "Every cover is an original creation." as prose.
    C) "Insert card design by Nathan Youngblood" – left out "for a physical edition (insert card)".
    D) "2026 Soundquest Music BMI" – Soundquest Music on Skip with "©, ℗ or the publisher?"; ℗ chosen: phonographic copyright, 2026; BMI the
       rights society. "There will be no other physical release once they are gone." not "not recognized" (the text says it: credits3320).
    E) The same on a CD: the artwork taken without a question, the insert card design credited "insert card design"."""
    def act(pg):
        H.settle(pg, 3000)
        out = {'before': sr3320_state(pg)}
        y = pg.locator('[data-el=edition][data-kind=physical] [data-act=edition-yes]')
        if y.count():
            y.first.evaluate('x => x.click()')
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
        p = pg.locator('[data-el=yearholder] [data-act=yh-p]')
        if p.count():
            p.first.evaluate('x => x.click()')
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
        H.settle(pg, 1500)
        out['after'] = sr3320_state(pg)
        return out
    results = []
    with sync_playwright() as p:
        a = sr3320(p, act)
        e = sr3320(p, act, fmt='CD')
    x, z = a['act']['before'], a['act']['after']
    rows = lambda st, n: [r for r in st['rows'] if r[0] == n]  # noqa: E731
    print('A) Timehouse', rows(x, 'Timehouse'), '| pool', x['pool'])
    results.append(any(r[2] == 'recorded at' for r in rows(x, 'Timehouse')) and any(d[0] == 2026 for d in x['pool']) and 'Recorded at the Timehouse 2026,' not in x['unrec'])
    print('B) Steve', rows(x, 'Steve Roach'), x['qs'], '→', rows(z, 'Steve Roach'), '| Matrix:', [[c[0], c[1]] for c in a['cells']])
    art0 = [r for r in rows(x, 'Steve Roach') if 'artwork' in r[2].split('/')]
    art1 = [r for r in rows(z, 'Steve Roach') if 'artwork' in r[2].split('/')]
    results.append(len(art0) == 1 and art0[0][3] == 'skip' and art0[0][6] == 'physical' and any(q.startswith('edition:') and 'digital artwork' in q and 'CD covers' in q for q in x['qs'])
                   and len(art1) == 1 and art1[0][3] == 'release' and any(d[0] == 2021 and d[1] == 2026 for d in x['pool'])
                   and any(c[0] == 'artwork' and (c[1] or {}).get('year') == 2021 for c in a['cells']) and any(c[0] == 'performance' and (c[1] or {}).get('year') == 2026 for c in a['cells'])
                   and ['on each cover (300)', 'edition'] in x['ign'] and any(i[1] == 'prose' and i[0].endswith('Every cover is an original creation.') for i in x['ign'])
                   and any(i[1] == 'edition' and 'LTD 300' in i[0] for i in x['ign']))
    print('C) Youngblood', rows(x, 'Nathan Youngblood'), [i for i in x['ign'] if 'Youngblood' in i[0]])
    results.append(not [r for r in rows(x, 'Nathan Youngblood') if r[3] != 'skip'] and ['Insert card design by Nathan Youngblood', 'physical'] in x['ign'])
    print('D) Soundquest', rows(x, 'Soundquest Music'), '→', rows(z, 'Soundquest Music'), rows(z, 'BMI'), [i for i in x['ign'] if i[1] == 'noReprint'], x['unrec'], x['ign'])
    sq = rows(z, 'Soundquest Music')
    results.append(rows(x, 'Soundquest Music') and rows(x, 'Soundquest Music')[0][3] == 'skip' and any(q.startswith('yearholder:') for q in x['qs'])
                   and len(sq) == 1 and sq[0][2] == 'phonographic copyright' and sq[0][3] == 'release' and sq[0][5] == '2026–2026'
                   and any('rights society' in r[2] for r in rows(z, 'BMI')) and not any('physical release' in u for u in x['unrec']) and not a['errs'])
    y = e['act']['before']
    print('E) CD', rows(y, 'Steve Roach'), rows(y, 'Nathan Youngblood'), y['qs'])
    results.append(any('artwork' in r[2].split('/') and r[3] == 'release' and not r[6] for r in rows(y, 'Steve Roach'))
                   and any(r[3] != 'skip' and r[4] == 'insert card design' for r in rows(y, 'Nathan Youngblood')) and not any(q.startswith('edition:') for q in y['qs']))
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_physparts3320():
    """Credits Importer 3.320.0 (collected item F-PHYSICALPART; rule S886, T074; S037, S293): the parts of a physical edition on a digital release.
    A) "Tray card design by Ann Lee", "Obi strip design by Bo Rae", "Jewel case artwork by Cy Dee" – left out "for a physical edition"; "Booklet design by
       Di Eve" stays where the page names a digital booklet; "Cover design by Ed Fox" (the cover of every edition) stays.
    B) The same on a CD: all taken – design credited "tray card design", "obi strip design", "booklet design", "cover design".
    C) S886 off: on the digital release taken as until 3.319.0."""
    credits = 'Tray card design by Ann Lee\nObi strip design by Bo Rae\nJewel case artwork by Cy Dee\nBooklet design by Di Eve\nCover design by Ed Fox'
    about = 'Includes a digital booklet (PDF).'
    results = []
    with sync_playwright() as p:
        a = bc3222(p, 'https://example.bandcamp.com/album/parts', credits, about, titles=['One', 'Two'])
        b = bc3222(p, 'https://example.bandcamp.com/album/parts', credits, about, titles=['One', 'Two'], media_format='CD')
        c = bc3222(p, 'https://example.bandcamp.com/album/parts', credits, about, titles=['One', 'Two'], off=['S886'])
    names = lambda o: sorted({r[0] for r in o['rows']})  # noqa: E731
    print('A)', names(a), [i for i in a['ign'] if i[1] == 'physical'])
    results.append(names(a) == ['Di Eve', 'Ed Fox'] and len([i for i in a['ign'] if i[1] == 'physical']) == 3 and not a['errs'])
    cr = {r[0]: r[6] for r in b['rows']}
    print('B)', cr)
    results.append(cr.get('Ann Lee') == 'tray card design' and cr.get('Bo Rae') == 'obi strip design' and 'Cy Dee' in cr and cr.get('Di Eve') == 'booklet design' and cr.get('Ed Fox') == 'cover design')
    print('C)', names(c))
    results.append(names(c) == ['Ann Lee', 'Bo Rae', 'Cy Dee', 'Di Eve', 'Ed Fox'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


DILES3321_CREDITS = '''Raúl Ponce Ramírez- Batería y sintetizador
Jonás®- Voz y sintetizador
Jerónimo García Elizondo-Guitarra
Andrés Lupone- Bajo

Frida Enciso- Portada'''
DILES3321_ABOUT = 'Esta canción fue improvisada en su totalidad\nI, II, III por el diablo y todos sus amigos'
DILES3321_GROUP = H.uid('dddddddd', 3995)
DILES3321_JONAS = H.uid('dddddddd', 3996)


def diles3321(p, act=None, off=(), about=DILES3321_ABOUT, rels=(), credits=None, info=None):
    """Diles que no me maten "Cayó de su Gloria el Diablo" (Bandcamp): the group in MusicBrainz with its member Jonás; MusicBrainz's aliases of
    the instruments."""
    keep = (list(H.RELEASE_AC), dict(H.ARTIST_INFO), dict(H.ARTIST_RELS))
    H.RELEASE_AC[:] = [(DILES3321_GROUP, 'Diles que no me maten', 'Diles que no me maten', '', 'Group')]
    H.ARTIST_INFO[DILES3321_GROUP] = {'name': 'Diles que no me maten', 'type': 'Group'}
    H.ARTIST_RELS[DILES3321_GROUP] = [('member of band', 'backward', DILES3321_JONAS, 'Jonás')] + list(rels)
    undo = H.mb_aliases()
    try:
        H.ARTIST_INFO.update(info or {})  # ([3.323.0] the members' data – their aliases)
        return bc3222(p, 'https://dilesquenomematen.bandcamp.com/album/cay-de-su-gloria-el-diablo', credits or DILES3321_CREDITS, about,
                      titles=['Cayó de su Gloria el Diablo I', 'Cayó de su Gloria el Diablo II', 'Cayó de su Gloria el Diablo III'], band='Diles que no me maten',
                      off=list(off), act=act)
    finally:
        undo()
        H.RELEASE_AC[:] = keep[0]
        H.ARTIST_INFO.clear(); H.ARTIST_INFO.update(keep[1])
        H.ARTIST_RELS.clear(); H.ARTIST_RELS.update(keep[2])


def case_improvall3321():
    """Credits Importer 3.321.0 (collected item F-IMPROVALLLANG, rule S887; S650, S222, S348; Diles que no me maten): "about" says "Esta canción fue
    improvisada en su totalidad" (and "I, II, III por el diablo y todos sus amigos"), the credits name the players ("Name- instrument").
    A) Every player is a composer of the three tracks, marked "improvisation" – Raúl Ponce Ramírez, Jonás, Jerónimo García Elizondo, Andrés Lupone;
       not Frida Enciso (the cover); the lines of the players as before.
    B) S887 off: no composers (as until 3.320.0)."""
    def act(pg):
        H.settle(pg, 2500)
        return pg.evaluate("window.__S.rows.filter(r => r.level !== 'skip' && (r.types || []).includes('composer')).map(r => [(window.__S.artists.get(r.artistKey) || {}).name, r.level, !!r.improv, [...r.tracks].length]).sort()")
    results = []
    with sync_playwright() as p:
        a = diles3321(p, act)
        b = diles3321(p, act, off=['S887'])
    print('A)', a['act'], a['unrec'])
    results.append([x[0] for x in a['act']] == ['Andrés Lupone', 'Jerónimo García Elizondo', 'Jonás', 'Raúl Ponce Ramírez'] and all(x[1] == 'work' and x[3] == 3 for x in a['act'])
                   and not a['unrec'] and not a['errs'])
    print('B)', b['act'])
    results.append(b['act'] == [])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_memberfirst3321():
    """Credits Importer 3.321.0 (collected items F-MEMBERFIRST, F-TMSIGNCREATE; rules S889, S890; S631; Diles que no me maten): the group of the release
    has the member "Jonás" in MusicBrainz; the credits write "Jonás®".
    A) The entry Jonás offers the member first ("member of Diles que no me maten"), before any search by name; credited "Jonás®".
    B) "Create artist" of the entry: the new artist named "Jonás®", as the text writes it.
    C) S889, S890 off: no member offered (the search by name finds none here); the new artist "Jonás".
    D) A former member: MusicBrainz has Andrés Lupone as a member of the group until some time ago – offered first, "former member of Diles que no
       me maten". Neighbour: the member "Jerónimo García" of MusicBrainz is not "Jerónimo García Elizondo" of the credits – not offered (since
       3.324.0 only with S909 off: S909 offers him – memberrev3324)."""
    def act(pg):
        H.settle(pg, 2500)
        out = {'hits': pg.evaluate("[...window.__S.artists.values()].filter(a => a.name === 'Jonás').map(a => (a.nameHits || []).map(h => [h.mbid, h.name, h.disambiguation || '']))"),
               'credit': pg.evaluate("window.__S.rows.filter(r => (window.__S.artists.get(r.artistKey) || {}).name === 'Jonás').map(r => r.anv || '')")}
        key = pg.evaluate("[...window.__S.artists.values()].find(a => a.name === 'Jonás').key")
        btn = pg.locator(f'section[data-group="{key}"] [data-act=artist-create]')
        out['create'] = ''
        if btn.count():
            btn.first.click()
            pg.wait_for_selector('[data-el=sub]:not([hidden])', timeout=20000)
            url = pg.evaluate("document.querySelector('[data-el=sub-frame]').src")
            out['create'] = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(url).query)).get('edit-artist.name', '')
            pg.click('[data-act=sub-close]')
        return out
    ANDRES = H.uid('dddddddd', 3997)
    JERO = H.uid('dddddddd', 3998)

    def act_d(pg):
        H.settle(pg, 2500)
        return pg.evaluate("Object.fromEntries([...window.__S.artists.values()].filter(a => ['Andrés Lupone', 'Jerónimo García Elizondo'].includes(a.name))"
                           ".map(a => [a.name, (a.nameHits || []).map(h => [h.mbid, h.name, h.disambiguation || ''])]))")
    results = []
    with sync_playwright() as p:
        a = diles3321(p, act)
        c = diles3321(p, act, off=['S889', 'S890'])
        d = diles3321(p, act_d, rels=[('member of band', 'backward', ANDRES, 'Andrés Lupone', True), ('member of band', 'backward', JERO, 'Jerónimo García')], off=['S909'])
    print('A)', a['act']['hits'], a['act']['credit'])
    results.append(a['act']['hits'] == [[[DILES3321_JONAS, 'Jonás', 'member of Diles que no me maten']]] and 'Jonás®' in a['act']['credit'] and not a['errs'])
    print('B)', a['act']['create'])
    results.append(a['act']['create'] == 'Jonás®')
    print('C)', c['act']['hits'], c['act']['create'])
    results.append(c['act']['hits'] == [[]] and c['act']['create'] == 'Jonás')
    print('D)', d['act'])
    results.append(d['act'].get('Andrés Lupone') == [[ANDRES, 'Andrés Lupone', 'former member of Diles que no me maten']]
                   and not any(h[0] == JERO for h in d['act'].get('Jerónimo García Elizondo', [])) and not d['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_membermerge3321():
    """Credits Importer 3.321.0 (collected item F-MEMBERMERGE, rule S891; S213, S239): "Tarbaby are" / "Orrin Evans piano" / "Nasheet Waits drums" on the
    Bandcamp page of Tarbaby – MusicBrainz has Orrin Evans as a member of Tarbaby already, with organ.
    A) Orrin Evans (linked): "＋ piano to “member of Tarbaby” ↗" – his edit page, no second relationship (until 3.320.0 nothing).
    B) His membership has piano already: nothing to add, nothing said.
    C) S891 off: nothing (as until 3.320.0)."""
    PAGE = 'https://tarbaby.bandcamp.com/'
    ALBUM = PAGE + 'album/members3321'
    TITLES = ['One', 'Two', 'Three', 'Four']
    TB = H.uid('dddddddd', 3610)
    ORRIN = H.uid('dddddddd', 3611)
    keep = (list(H.TITLES), list(H.RELEASE_AC), H.MB_SEARCH.get('artist'), dict(H.BAND_MEMBERS), dict(H.MEMBER_ATTRS), H.ws_release)
    H.TITLES[:] = TITLES
    H.RELEASE_AC[:] = [(TB, 'Tarbaby', 'Tarbaby', '')]
    H.MB_SEARCH['artist'] = [{'id': g, 'name': n, 'disambiguation': '', 'score': 100} for n, g in [('Tarbaby', TB), ('Orrin Evans', ORRIN)]]
    H.BAND_MEMBERS[TB] = [ORRIN]
    CREDITS = 'Tarbaby are\n\nOrrin Evans piano\nNasheet Waits drums'
    H.BC_PAGES[ALBUM] = H.bc_page({'artist': 'Tarbaby', 'current': {'title': 'Members', 'credits': CREDITS, 'about': '', 'release_date': '17 Jun 2022 00:00:00 GMT'},
                                   'trackinfo': [{'track_num': i + 1, 'title': t, 'duration': 300.0} for i, t in enumerate(TITLES)]})
    orig_ws = H.ws_release

    def ws(full=False):
        d = orig_ws(full)
        d['relations'] = [{'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}}]
        for m in d['media']:
            m['format'] = 'Digital Media'
        return d
    H.ws_release = ws
    sec = "[...document.querySelectorAll('section.dci-group')].find(g => g.querySelector('.dci-gname strong').textContent.trim() === 'Orrin Evans')"

    def run(p, attrs, off=()):
        H.MEMBER_ATTRS[(TB, ORRIN)] = attrs
        H.RULES_OFF = list(off)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        pg, errs = H.open_mb_edit(H.new_context(b), companion=False, gm_xhr=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
        H.settle(pg, 1500)
        nb = pg.locator(f"section.dci-group:has(.dci-gname strong:text-is('Orrin Evans')) [data-act=name-use][data-mbid=\"{ORRIN}\"]")
        if nb.count():
            nb.first.click()
            H.settle(pg, 1500)
        out = pg.evaluate(f"(() => {{ const g = {sec}; const e = g && g.querySelector('[data-el=memberof-add], [data-el=memberof]'); return e ? [e.dataset.el, e.getAttribute('href') || '', e.textContent.trim()] : null; }})()")
        b.close()
        H.RULES_OFF = []
        return out, errs
    results = []
    try:
        with sync_playwright() as p:
            a, errs = run(p, ['organ'])
            bb, _ = run(p, ['piano'])
            c, _ = run(p, ['organ'], off=['S891'])
    finally:
        H.TITLES[:] = keep[0]
        H.RELEASE_AC[:] = keep[1]
        if keep[2] is None:
            H.MB_SEARCH.pop('artist', None)
        else:
            H.MB_SEARCH['artist'] = keep[2]
        H.BAND_MEMBERS.clear(); H.BAND_MEMBERS.update(keep[3])
        H.MEMBER_ATTRS.clear(); H.MEMBER_ATTRS.update(keep[4])
        H.ws_release = keep[5]
    print('A)', a)
    results.append(bool(a) and a[0] == 'memberof-add' and a[1] == f'/artist/{ORRIN}/edit' and 'piano' in a[2] and 'Tarbaby' in a[2] and not errs)
    print('B)', bb)
    results.append(bb is None)
    print('C)', c)
    results.append(c is None)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_createdg3321():
    """Credits Importer 3.321.0 (collected item F-CREATEDISCOGSALL, rule S888; S239, S426; T032): Bandcamp credits "Ann Lee – guitar" with her Discogs link
    after the name (a link of the entry since 3.321.0); Discogs has her in the group Omertà, which MusicBrainz knows by its Discogs link.
    A) "Create artist" of Ann Lee (not in MusicBrainz) reads her Discogs profile though the source is Bandcamp: "member of band" Omertà, without
       instruments (Omertà is no group of this release); her Discogs link among the URLs.
    B) S888 off: no relationship (as until 3.320.0).
    C) The release is Omertà's (a group of MusicBrainz): one "member of band" Omertà with guitar – the group of this release with the instruments
       of here (S239), the band of the release not a second time (S426).
    D) S239 off: guitar all the same – added to the relationship of the Discogs profile (S891).
    E) S239 and S891 off: Omertà without instruments, no second relationship."""
    OMERTA = H.uid('dddddddd', 3620)
    keep = (dict(H.DG_API), dict(H.ARTISTS), list(H.RELEASE_AC), dict(H.ARTIST_INFO))
    H.DG_API['/artists/3040'] = {'id': 3040, 'name': 'Ann Lee', 'aliases': [], 'urls': [], 'groups': [{'id': 3041, 'name': 'Omertà', 'active': True}]}
    H.ARTISTS[3041] = (OMERTA, 'Omertà')  # (MusicBrainz has Omertà by its Discogs link)

    def act(pg):
        H.settle(pg, 2000)
        out = {'links': pg.evaluate("[...window.__S.artists.values()].filter(a => a.name === 'Ann Lee').map(a => [...(a.links || []), ...(a.textLinks || [])])")}
        key = pg.evaluate("([...window.__S.artists.values()].find(a => a.name === 'Ann Lee') || {}).key")
        btn = pg.locator(f'section[data-group="{key}"] [data-act=artist-create]')
        out['q'] = {}
        if btn.count():
            btn.first.click()
            pg.wait_for_selector('[data-el=sub]:not([hidden])', timeout=20000)
            url = pg.evaluate("document.querySelector('[data-el=sub-frame]').src")
            out['q'] = {k: v for k, v in urllib.parse.parse_qsl(urllib.parse.urlparse(url).query) if k.startswith('rels.') or k.startswith('edit-artist.url') or k == 'edit-artist.name'}
            out['info'] = pg.evaluate("document.querySelector('[data-el=sub-info]').textContent.replace(/\\s+/g, ' ').trim().slice(0, 300)")
            out['log'] = pg.evaluate("[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9)).filter(t => /Discogs|Ann Lee/.test(t)).slice(-5)")
            pg.click('[data-act=sub-close]')
        return out
    results = []
    try:
        with sync_playwright() as p:
            a = bc3222(p, 'https://example.bandcamp.com/album/dg', 'Ann Lee – guitar https://www.discogs.com/artist/3040-Ann-Lee\nBo Rae – drums', '', act=act)
            b = bc3222(p, 'https://example.bandcamp.com/album/dg', 'Ann Lee – guitar https://www.discogs.com/artist/3040-Ann-Lee\nBo Rae – drums', '', act=act, off=['S888'])
            H.RELEASE_AC[:] = [(OMERTA, 'Omertà', 'Omertà', '', 'Group')]
            H.ARTIST_INFO[OMERTA] = {'name': 'Omertà', 'type': 'Group'}
            c, d, e = [bc3222(p, 'https://omerta.bandcamp.com/album/dg', 'Ann Lee – guitar https://www.discogs.com/artist/3040-Ann-Lee\nBo Rae – drums', '',
                              band='Omertà', act=act, off=off) for off in ([], ['S239'], ['S239', 'S891'])]
    finally:
        H.DG_API.clear(); H.DG_API.update(keep[0])
        H.ARTISTS.clear(); H.ARTISTS.update(keep[1])
        H.RELEASE_AC[:] = keep[2]
        H.ARTIST_INFO.clear(); H.ARTIST_INFO.update(keep[3])
    q = a['act']['q']
    print('A)', a['act']['links'], q, a['act'].get('info'), a['act'].get('log'))
    results.append(q.get('rels.0.target') == OMERTA and not any(k.startswith('rels.0.attributes') for k in q) and 'rels.1.target' not in q
                   and 'including the Discogs link' in a['act'].get('info', '')
                   and any('discogs.com/artist/3040' in v for k, v in q.items() if k.startswith('edit-artist.url')) and not a['errs'])
    print('B)', b['act']['q'])
    results.append('rels.0.target' not in b['act']['q'])
    attrs = lambda q: sorted(v for k, v in q.items() if k.startswith('rels.0.attributes'))  # noqa: E731
    for tag, x, want in (('C', c, True), ('D', d, True), ('E', e, False)):
        q = x['act']['q']
        print(f'{tag})', {k: v for k, v in q.items() if k.startswith('rels.')})
        results.append(q.get('rels.0.target') == OMERTA and 'rels.1.target' not in q and bool(attrs(q)) == want and not x['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


CF3322_ABOUT = '''Cecil Taylor - piano, voice
Tony Oxley - percussion

Recorded at BIMHUIS, Amsterdam, 28 November 2003

Mixed and mastered by Rupert Clervaux

Cover painting, 'Cecil Taylor and Tony Oxley', by Tony Oxley

Special thanks to Tutta Oxley and the personal estate of Tony Oxley

Design by Matthew Brandi
Procuded by Mark Wastell

Confront Recordings
core 69'''
CF3322_PKG = [{'type_name': 'Compact Disc (CD)', 'title': 'Limited Edition Double Compact Disc // 500 copies',
               'description': 'Factory pressed two CD set with full colour on-disc labels, in a double digipack.\n\n****PLEASE NOTE - PHYSICAL COPIES OF THE CD ARE EN ROUTE FROM OUR MANUFACTURER. ORDERS PLACED NOW WILL START SHIPPING ON OR AROUND 15th DECEMBER****'}]
CF3322_LABEL = H.uid('eeeeeeee', 3322)


def cf3322(p, act=None, off=(), catnos=('core 67', 'core 68', 'core 70'), fmt='CD'):
    """Confront Recordings – Cecil Taylor & Tony Oxley "Singular Derivation" (Bandcamp, the label's page; its CD edition)."""
    keep = (list(H.MB_SEARCH.get('label', [])), dict(H.LABEL_CATNOS))
    H.MB_SEARCH['label'] = keep[0] + [{'id': CF3322_LABEL, 'name': 'Confront Recordings', 'aliases': []}]
    H.LABEL_CATNOS[CF3322_LABEL] = list(catnos)
    try:
        return bc3222(p, 'https://confrontrecordings.bandcamp.com/album/singular-derivation', '', CF3322_ABOUT, packages=CF3322_PKG, media_format=fmt,
                      titles=['Singular Derivation: set one', 'Encore', 'Singular Derivation: set two', 'Encore'], band='Cecil Taylor & Tony Oxley',
                      page='Confront Recordings', off=list(off), act=act)
    finally:
        H.MB_SEARCH['label'] = keep[0]
        H.LABEL_CATNOS.clear(); H.LABEL_CATNOS.update(keep[1])


def case_confront3322():
    """Credits Importer 3.322.0 (collected items F-SRCBUTTON, F-READTOOZERO, F-TYPOSWAP2, F-PKGWORDS, F-CATNONEXTLINE; rules S892, S893, S895; Confront
    Recordings "Singular Derivation", Bandcamp, the label's page, a CD):
    A) The toolbar says "as on Bandcamp" (until 3.321.0 "as on Discogs"); "Procuded by Mark Wastell" – producer, "Read as “Produced”"; the CD's text
       "Factory pressed two CD set … double digipack." left out as the package; "Read too: … “Compact Disc (CD)” – nothing relevant for the credits"
       (no zeros); "core 69" below "Confront Recordings" (its numbers in MusicBrainz: core 67, core 68, core 70) asked – Yes: the hint for the
       release editor (its link), the line left out as the catalogue number.
    B) No: "core 69" among the lines not recognized.
    C) The label's numbers another pattern ("CFR 12", "CFR 13"): not asked, not recognized.
    D) S892, S893, S895 off: "Procuded …", the CD's text and "core 69" not recognized, nothing asked."""
    def act_for(answer):
        def act(pg):
            H.settle(pg, 2500)
            out = {
                'tb': pg.evaluate("[...document.querySelectorAll('[data-act=bulk-credit][data-mode=discogs]')].map(b => b.textContent.trim())"),
                'hint': pg.evaluate("(document.querySelector('[data-el=label-hint]') || {}).innerText || ''"),
                'ask': pg.evaluate("(document.querySelector('[data-el=catno-ask]') || {}).innerText || ''"),
                'typo': pg.evaluate("[...window.__S.rows].filter(r => (window.__S.artists.get(r.artistKey) || {}).name === 'Mark Wastell').map(r => [(r.types || [])[0], (r.typos || []).map(t => t.written + '>' + t.read).join(',')])"),
            }
            b = pg.locator(f'[data-act=catno-{answer}]')
            if answer and b.count():
                b.first.click()
                H.settle(pg, 800)
                out['after'] = pg.evaluate("(document.querySelector('[data-el=catno-taken]') || {}).innerText || ''")
                out['href'] = pg.evaluate("(document.querySelector('[data-el=catno-taken] a') || { getAttribute: () => '' }).getAttribute('href')")
            out['unrec'] = pg.evaluate("(window.__S.release || {}).unrecognized || []")
            out['ign'] = pg.evaluate("((window.__S.release || {}).ignored || []).map(x => [x.text, x.why])")
            out['log'] = pg.evaluate("[...document.querySelectorAll('#dci-log li')].map(li => li.textContent).filter(t => /core 69/.test(t))")
            return out
        return act
    results = []
    with sync_playwright() as p:
        a = cf3322(p, act_for('yes'))
        b = cf3322(p, act_for('no'))
        c = cf3322(p, act_for(''), catnos=('CFR 12', 'CFR 13'))
        d = cf3322(p, act_for(''), off=['S892', 'S893', 'S895'])
    x = a['act']
    print('A)', x['tb'], x['typo'], x['ask'][:160], '|', x.get('after', '')[:200], x.get('href'), '|', [i for i in x['ign'] if i[1] in ('package', 'catnoTaken')], x['unrec'])
    print('   hint:', x['hint'][:400].replace('\n', ' / '))
    results.append(x['tb'] == ['as on Bandcamp', 'as on Bandcamp'] and x['typo'] == [['producer', 'Procuded>Produced']]
                   and 'core 69' in x['ask'] and 'Confront Recordings' in x['ask'] and 'core 69' in x.get('after', '') and str(x.get('href', '')).endswith(f'/release/{H.REL}/edit')
                   and ['Factory pressed two CD set with full colour on-disc labels, in a double digipack.', 'package'] in [[i[0].split(': ', 1)[-1], i[1]] for i in x['ign']]
                   and ['core 69', 'catnoTaken'] in x['ign'] and 'core 69' not in x['unrec'] and 'nothing relevant for the credits' in x['hint'] and ' 0 new' not in x['hint']
                   and not a['errs'])
    y = b['act']
    print('B)', y['unrec'], y['log'])
    results.append('core 69' in y['unrec'] and not any(i[1].startswith('catno') for i in y['ign']) and not b['errs'])
    z = c['act']
    print('C)', z['ask'], z['unrec'])
    results.append(not z['ask'] and 'core 69' in z['unrec'] and not c['errs'])
    w = d['act']
    print('D)', w['unrec'], w['ask'])
    results.append('Procuded by Mark Wastell' in w['unrec'] and 'core 69' in w['unrec'] and not w['ask']
                   and any('Factory pressed two CD set' in u for u in w['unrec']) and not d['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_partrole3322():
    """Credits Importer 3.322.0 (collected item F-PARTROLE, rule S894; S886, S293; T074): a part of a physical edition before a role, or alone.
    A) A digital release: "Booklet photography by Bo Rae", "Tray card by Cy Dee", "Inlay photography by Di Fe" – left out "for a physical edition".
    B) "Includes a digital booklet (PDF)." on the page: the booklet photography taken (photography, "booklet photography"); the others left out.
    C) "Digitales Booklet inklusive." (German): the same.
    D) A CD: all three taken – photography "booklet photography", design "tray card", photography "inlay photography".
    E) S894 off: the three lines not recognized (as until 3.321.0)."""
    CR = 'Ann Lee - guitar\nBooklet photography by Bo Rae\nTray card by Cy Dee\nInlay photography by Di Fe'

    def rows(o):
        return sorted([r[0], r[2].split('/')[0], r[6]] for r in o['rows'] if r[0] in ('Bo Rae', 'Cy Dee', 'Di Fe'))
    results = []
    with sync_playwright() as p:
        a = bc3222(p, 'https://example.bandcamp.com/album/pr', CR, '')
        b = bc3222(p, 'https://example.bandcamp.com/album/pr', CR, 'Includes a digital booklet (PDF).')
        c = bc3222(p, 'https://example.bandcamp.com/album/pr', CR, 'Digitales Booklet inklusive.')
        d = bc3222(p, 'https://example.bandcamp.com/album/pr', CR, '', media_format='CD')
        e = bc3222(p, 'https://example.bandcamp.com/album/pr', CR, '', off=['S894'])
    phys = lambda o: sorted(i[0] for i in o['ign'] if i[1] == 'physical')  # noqa: E731
    print('A)', rows(a), phys(a))
    results.append(rows(a) == [] and phys(a) == ['Booklet photography by Bo Rae', 'Inlay photography by Di Fe', 'Tray card by Cy Dee'] and not a['errs'])
    print('B)', rows(b), phys(b))
    results.append(rows(b) == [['Bo Rae', 'photography', 'booklet photography']] and phys(b) == ['Inlay photography by Di Fe', 'Tray card by Cy Dee'] and not b['errs'])
    print('C)', rows(c), phys(c))
    results.append(rows(c) == rows(b) and phys(c) == phys(b) and not c['errs'])
    print('D)', rows(d), phys(d))
    results.append(rows(d) == [['Bo Rae', 'photography', 'booklet photography'], ['Cy Dee', 'design', 'tray card'], ['Di Fe', 'photography', 'inlay photography']] and not d['errs'])
    print('E)', e['unrec'])
    results.append(sorted(e['unrec']) == ['Booklet photography by Bo Rae', 'Inlay photography by Di Fe', 'Tray card by Cy Dee'] and not e['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_yearname3322():
    """Credits Importer 3.322.0 (collected item F-YEARNAMEONLY, rule S896; S885; Steve Roach): "2026 Soundquest Music" – a year and a name only.
    A) MusicBrainz has the label Soundquest Music: asked at the entry ("©, ℗ or the publisher?", its "why" names a label of MusicBrainz) – ℗: phonographic
       copyright, 2026 its date.
    B) No such label: "2026 Soundquest Music" not recognized, no entry.
    C) S896 off: not recognized (as until 3.321.0)."""
    SQ = H.uid('eeeeeeee', 3323)
    CR = 'Ann Lee - guitar\n2026 Soundquest Music'

    def act(pg):
        H.settle(pg, 2000)
        q = pg.evaluate("(document.querySelector('[data-el=yearholder]') || {}).textContent || ''")
        why = pg.evaluate("((document.querySelector('[data-el=yearholder] [title], [data-el=yearholder] [data-why]') || {}).title || (document.querySelector('[data-el=yearholder] [data-why]') || {dataset: {}}).dataset.why || '')")
        b = pg.locator('[data-act=yh-p]')
        if b.count():
            b.first.click()
            H.settle(pg, 800)
        rows = pg.evaluate("window.__S.rows.filter(r => (window.__S.artists.get(r.artistKey) || {}).name === 'Soundquest Music' && r.level !== 'skip').map(r => [(r.types || [])[0], r.date ? r.date.by + '–' + r.date.ey : ''])")
        return {'q': ' '.join(q.split()), 'why': why, 'rows': rows}
    keep = list(H.MB_SEARCH.get('label', []))
    results = []
    with sync_playwright() as p:
        H.MB_SEARCH['label'] = keep + [{'id': SQ, 'name': 'Soundquest Music', 'aliases': []}]
        try:
            a = bc3222(p, 'https://example.bandcamp.com/album/yn', CR, '', act=act)
        finally:
            H.MB_SEARCH['label'] = keep
        b = bc3222(p, 'https://example.bandcamp.com/album/yn', CR, '')
        c = bc3222(p, 'https://example.bandcamp.com/album/yn', CR, '', off=['S896'])
    print('A)', a['act'], a['unrec'])
    results.append('2026 Soundquest Music' in a['act']['q'] and a['act']['rows'] == [['phonographic copyright', '2026–2026']] and '2026 Soundquest Music' not in a['unrec'] and not a['errs'])
    print('B)', b['unrec'], [r for r in b['rows'] if r[0] == 'Soundquest Music'])
    results.append('2026 Soundquest Music' in b['unrec'] and not [r for r in b['rows'] if r[0] == 'Soundquest Music'] and not b['errs'])
    print('C)', c['unrec'])
    results.append('2026 Soundquest Music' in c['unrec'] and not c['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def cov3323_act(track=5, use=(WB3319_MONK,), gid=WB3319_WT):
    """The composers taken (their names found in MusicBrainz), the work of MusicBrainz taken for the track (if offered), then a new work instead
    ("＋ New"): the works of the track with their attributes ([title, origin, attributes]) and the requests for the recordings of the work."""
    def act(pg):
        H.settle(pg, 3000)
        for mbid in use:
            m = pg.locator(f'[data-act=name-use][data-mbid="{mbid}"]')
            if m.count():
                m.first.evaluate('x => x.click()')
                H.wait_still(pg, "document.body.innerHTML", 10, 400)
                H.settle(pg, 2000)
        out = {'picked': None}
        b = pg.locator(f'tr[data-work="{track}"] [data-act=work-pick][data-gid="{gid}"]') if gid else None
        if b is not None and b.count():
            b.first.evaluate('x => x.click()')
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            H.settle(pg, 3000)
            out['picked'] = pg.evaluate(f"window.__wft({track})")
        pg.evaluate(f"window.__S.workPlan.delete({track}); window.__ppw({track})")
        H.settle(pg, 3000)
        out['new'] = pg.evaluate(f"window.__wft({track})")
        return out
    return act


def _cover(works, title=None, origin=None):
    """"cover" on the link of the work (of that title or origin)."""
    return any('cover' in w[2] for w in (works or []) if (title is None or w[0] == title) and (origin is None or w[1] == origin))


def case_coverolder3323():
    """Credits Importer 3.323.0 (collected item F-COVEROLDER, rule S897; S878, S621; Winter Boogie): "cover" set by itself for Thelonious Monk's
    "Trinkle Tinkle" (he writes, plays nothing here).
    A) MusicBrainz has Monk's own recording of the work (1952): the work of MusicBrainz taken – "cover"; a new work instead – "cover" too (Monk is named
       for one track of six, "… except “Trinkle Tinkle” by Thelonious Monk"). The recordings of the work asked once.
    B) No recording of the work in MusicBrainz: the work of MusicBrainz – no "cover" (until 3.322.0 "cover"); a new work – "cover".
    C) Neighbours: only a recording of one of the release's artists (Alexander von Schlippenbach, older) and one of another artist after the release
       (2015; the release 2001): no "cover".
    D) "All Music by Thelonious Monk." – the composer of every track: a new work no "cover" (a band's own song); the work of MusicBrainz with his
       older recording – "cover".
    E) S897 off: as until 3.322.0 – the work of MusicBrainz without a recording "cover"."""
    AVS = H.uid('dddddddd', 3992)
    OTHER = H.uid('dddddddd', 3323)
    results = []
    with sync_playwright() as p:
        n0 = sum(1 for x in H.BROWSES if x[0] == 'recording-of-work' and x[1] == WB3319_WT)
        a = wb3319(p, cov3323_act())
        n1 = sum(1 for x in H.BROWSES if x[0] == 'recording-of-work' and x[1] == WB3319_WT)
        b = wb3319(p, cov3323_act(), monk_rec=False)
        keep = dict(H.ARTIST_RECORDINGS)
        H.ARTIST_RECORDINGS[AVS] = [{'title': 'Trinkle Tinkle', 'work': {'id': WB3319_WT, 'title': 'Trinkle Tinkle'}, 'date': '1999-03-01'}]
        H.ARTIST_RECORDINGS[OTHER] = [{'title': 'Trinkle Tinkle', 'work': {'id': WB3319_WT, 'title': 'Trinkle Tinkle'}, 'date': '2015-05-01'}]
        try:
            c = wb3319(p, cov3323_act(), monk_rec=False)
        finally:
            H.ARTIST_RECORDINGS.clear(); H.ARTIST_RECORDINGS.update(keep)
        d = wb3319(p, cov3323_act(), credits=WB_CREDITS318.replace('All Music by Alexander von Schlippenbach (GEMA) and Paal Nilssen-Love (TONO) except “Trinkle Tinkle” by Thelonious Monk.',
                                                                    'All Music by Thelonious Monk.'))
        e = wb3319(p, cov3323_act(), monk_rec=False, off=['S897'])
    x = a['act']
    print('A)', x['picked'], x['new'], n1 - n0)
    results.append(_cover(x['picked'], 'Trinkle Tinkle') and _cover(x['new'], origin='pending') and n1 - n0 == 1 and not a['errs'])
    print('B)', b['act']['picked'], b['act']['new'])
    results.append(b['act']['picked'] is not None and not _cover(b['act']['picked'], 'Trinkle Tinkle') and _cover(b['act']['new'], origin='pending') and not b['errs'])
    print('C)', c['act']['picked'])
    results.append(c['act']['picked'] is not None and not _cover(c['act']['picked'], 'Trinkle Tinkle'))
    print('D)', d['act']['picked'], d['act']['new'])
    results.append(_cover(d['act']['picked'], 'Trinkle Tinkle') and d['act']['new'] and not _cover(d['act']['new'], origin='pending') and not d['errs'])
    print('E)', e['act']['picked'])
    results.append(_cover(e['act']['picked'], 'Trinkle Tinkle'))
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


CVF3323_TB = H.uid('dddddddd', 3324)
CVF3323_CY, CVF3323_DI, CVF3323_ED = H.uid('dddddddd', 3325), H.uid('dddddddd', 3326), H.uid('dddddddd', 3327)


def cvf3323(p, act, credits, about='', off=(), dg=None):
    """A release of the group Test Band (Bandcamp) whose credits name the writers of some tracks (Cy Dee, Di Eve, Ed Fox, in MusicBrainz); dg: their
    profiles on Discogs (id → [(group, active)])."""
    keep = (list(H.RELEASE_AC), dict(H.ARTIST_INFO), H.MB_SEARCH.get('artist'), dict(H.DG_API), H.MAIN, dict(H.LTS[278]), dict(H.ATTRS),
            dict(H.LINKED['link_type']), dict(H.LINKED['link_attribute_type']))
    H.RELEASE_AC[:] = [(CVF3323_TB, 'Test Band', 'Test Band', '', 'Group')]
    H.ARTIST_INFO[CVF3323_TB] = {'name': 'Test Band', 'type': 'Group'}
    H.MB_SEARCH['artist'] = (keep[2] or []) + [{'id': g, 'name': n, 'disambiguation': '', 'score': 100} for n, g in
                                               [('Cy Dee', CVF3323_CY), ('Di Eve', CVF3323_DI), ('Ed Fox', CVF3323_ED)]]
    names = {3050: 'Cy Dee', 3052: 'Di Eve'}
    for k, groups in (dg or {}).items():
        H.DG_API[f'/artists/{k}'] = {'id': k, 'name': names.get(k, ''), 'aliases': [], 'urls': [],
                                     'groups': [{'id': 3060 + n, 'name': g, 'active': on} for n, (g, on) in enumerate(groups)]}
    # the attributes of "performance" as in MusicBrainz (cover, live, medley)
    for i, n in [(567, 'cover'), (578, 'live'), (750, 'medley')]:
        H.attr(i, n, i)
    H.lt(278, H.LTS[278]['gid'], 'performance', 'recording', 'work', (567, 578, 750))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.MAIN = (H.MAIN.replace('  function linkAttrsOf(i, work) {', '  window.__wft = (i) => worksForTrack(i).map((w) => [w.title, w.origin || "", [...linkAttrsOf(i, w)]]);\n  function linkAttrsOf(i, work) {', 1)
              .replace('  function planPendingWork(i) {', '  window.__ppw = (i) => { planPendingWork(i); renderWorks(); };\n  function planPendingWork(i) {', 1))
    try:
        return bc3222(p, 'https://testband.bandcamp.com/album/songs', credits, about, off=list(off), act=act)
    finally:
        H.RELEASE_AC[:] = keep[0]
        H.ARTIST_INFO.clear(); H.ARTIST_INFO.update(keep[1])
        if keep[2] is None:
            H.MB_SEARCH.pop('artist', None)
        else:
            H.MB_SEARCH['artist'] = keep[2]
        H.DG_API.clear(); H.DG_API.update(keep[3])
        H.MAIN = keep[4]
        H.LTS[278] = keep[5]
        H.ATTRS.clear(); H.ATTRS.update(keep[6])
        H.LINKED['link_type'] = keep[7]
        H.LINKED['link_attribute_type'] = keep[8]


def cvf3323_act(tracks):
    """The writers taken (found in MusicBrainz), a new work for each of the tracks: track → "cover" on its link."""
    def act(pg):
        H.settle(pg, 3000)
        for mbid in (CVF3323_CY, CVF3323_DI, CVF3323_ED):
            m = pg.locator(f'[data-act=name-use][data-mbid="{mbid}"]')
            if m.count():
                m.first.evaluate('x => x.click()')
                H.wait_still(pg, "document.body.innerHTML", 10, 400)
                H.settle(pg, 1500)
        for t in tracks:
            pg.evaluate(f"window.__S.workPlan.delete({t}); window.__ppw({t})")
        H.settle(pg, 3500)
        return {t + 1: _cover(pg.evaluate(f"window.__wft({t})"), origin='pending') for t in tracks}
    return act


def case_coverformer3323():
    """Credits Importer 3.323.0 (collected item F-COVERFORMER, rule S898; S878, S897; decided 2026-12-12/14): a writer who was a member of the group of
    the release – no "cover", also when MusicBrainz does not know it.
    A) Discogs: "Track 4 written by Cy Dee" with his Discogs page – Discogs has him in the group Test Band (no longer active): no "cover" on a new work of
       track 4 (until 3.322.0 "cover"); neighbour "Track 3 written by Di Eve" – Discogs has her in Other Band: "cover".
    B) S898 off: both "cover".
    C) The text names the writer a former member, in English and German: "Cy Dee, a former member of Test Band, …", "Di Eve ist ein ehemaliges Mitglied
       der Band." – no "cover"; neighbour "Ed Fox is a former member of Other Band." – "cover".
    D) The same in Spanish and French ("exmiembro de la banda", "ancien membre du groupe"); neighbour: another one of the sentence a former member
       ("Bo Rae, an ex-member of Test Band, plays drums; Ed Fox wrote the fourth song." – two sentences) – "cover".
    E) The membership first (Winter Boogie): "Thelonious Monk, a former member of the band, …" – the work of MusicBrainz with his older recording no
       "cover" (S897 alone: "cover", coverolder3323 A)."""
    DG = ('Ann Lee – guitar, vocals\nBo Rae – drums\nTrack 3 written by Di Eve https://www.discogs.com/artist/3052-Di-Eve\n'
          'Track 4 written by Cy Dee https://www.discogs.com/artist/3050-Cy-Dee')
    TX = 'Ann Lee – guitar, vocals\nBo Rae – drums\nTrack 2 written by Cy Dee\nTrack 3 written by Di Eve\nTrack 4 written by Ed Fox'
    groups = {3050: [('Test Band', False), ('Foo Trio', True)], 3052: [('Other Band', True)]}
    results = []
    with sync_playwright() as p:
        a = cvf3323(p, cvf3323_act([2, 3]), DG, dg=groups)
        b = cvf3323(p, cvf3323_act([2, 3]), DG, dg=groups, off=['S898'])
        c = cvf3323(p, cvf3323_act([1, 2, 3]), TX, 'Cy Dee, a former member of Test Band, wrote the second song for this record.\n'
                    'Di Eve ist ein ehemaliges Mitglied der Band.\nEd Fox is a former member of Other Band.')
        d = cvf3323(p, cvf3323_act([1, 2, 3]), TX, 'Cy Dee, exmiembro de la banda, escribió la segunda canción. Di Eve, ancien membre du groupe, a écrit la troisième.\n'
                    'Bo Rae, an ex-member of Test Band, plays drums. Ed Fox wrote the fourth song.')
        e = wb3319(p, cov3323_act(), about='Thelonious Monk, a former member of the band, wrote “Trinkle Tinkle” in 1952.')
    print('A)', a['act'], '| aus:', b['act'])
    results.append(a['act'] == {3: True, 4: False} and not a['errs'])
    results.append(b['act'] == {3: True, 4: True})
    print('C)', c['act'], '| D)', d['act'])
    results.append(c['act'] == {2: False, 3: False, 4: True} and d['act'] == {2: False, 3: False, 4: True} and not c['errs'] and not d['errs'])
    print('E)', e['act']['picked'])
    results.append(e['act']['picked'] is not None and not _cover(e['act']['picked'], 'Trinkle Tinkle') and not e['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


FT3323_URL = 'https://dilesquenomematen.bandcamp.com'
FT3323_TITLES = ['Primera', 'Segunda', 'Tercera', 'Cuarta']


def ft3323(p, pages, credits, off=()):
    """Diles que no me maten on Bandcamp (four tracks), each with its own page and its credits there."""
    info = [{'track_num': i + 1, 'title': t, 'title_link': f'/track/t{i + 1}', 'duration': 200.0} for i, t in enumerate(FT3323_TITLES)]
    keep = dict(H.BC_PAGES)
    H.attr(9820, 'cello', 14, 14)  # (MusicBrainz's cello)
    for t, text in zip(info, pages):
        H.BC_PAGES[f'{FT3323_URL}{t["title_link"]}'] = H.bc_page({'artist': 'Diles que no me maten', 'current': {'title': t['title'], 'credits': text}, 'trackinfo': [t]})
    try:
        return bc3222(p, f'{FT3323_URL}/album/la-vida-de-alguien-mas', credits, '', titles=FT3323_TITLES, band='Diles que no me maten', off=list(off), extra={'trackinfo': info})
    finally:
        H.BC_PAGES.clear(); H.BC_PAGES.update(keep)
        H.ATTRS.pop(9820, None)


def case_feattrack3323():
    """Credits Importer 3.323.0 (collected item F-FEATTRACKPAGE, rule S899; S322; Diles que no me maten): the credits of the album name "Mabe Fratti - Cello",
    the pages of tracks 1 and 4 "Feat Mabe Fratti", that of track 3 "Ft. Lu Gómez (voz)"; the credits of the album "Track 2: feat. Ana Pérez".
    A) Mabe Fratti's cello on tracks 1 and 4 only (until 3.322.0 on all, "1, 4: Feat Mabe Fratti" not recognized); Ana Pérez – no role – performer on
       track 2; Lu Gómez with "voz" on track 3; no line not recognized, the lines left out as read ("1, 4: Feat Mabe Fratti" – the same line of two pages).
    B) S899 off: as until 3.322.0 – the cello on every track, the lines of the guests not recognized."""
    pages = ['Feat Mabe Fratti', '', 'Ft. Lu Gómez (voz)', 'Feat Mabe Fratti']
    credits = 'Raúl Ponce Ramírez - drums\nMabe Fratti - Cello\nTrack 2: feat. Ana Pérez'
    results = []
    with sync_playwright() as p:
        a = ft3323(p, pages, credits)
        b = ft3323(p, pages, credits, off=['S899', 'S055'])  # (3.359.0: S055 leaves names alone behind "feat." out)
    rows = lambda o, n: sorted((r[1], r[4]) for r in o['rows'] if r[0] == n)  # noqa: E731
    print('A)', rows(a, 'Mabe Fratti'), rows(a, 'Ana Pérez'), rows(a, 'Lu Gómez'), a['unrec'], [x for x in a['ign'] if x[1] == 'trackGuest'])
    results.append(rows(a, 'Mabe Fratti') == [('Cello', '1,4')] and rows(a, 'Ana Pérez') == [('Performer', '2')] and [x[1] for x in rows(a, 'Lu Gómez')] == ['3']
                   and rows(a, 'Raúl Ponce Ramírez') == [('drums', '1,2,3,4')] and not a['unrec']
                   and sorted(x[0] for x in a['ign'] if x[1] == 'trackGuest') == ['1, 4: Feat Mabe Fratti', 'Track 2: feat. Ana Pérez'] and not a['errs'])
    print('B)', rows(b, 'Mabe Fratti'), b['unrec'])
    results.append(rows(b, 'Mabe Fratti') == [('Cello', '1,2,3,4')] and '1, 4: Feat Mabe Fratti' in b['unrec'] and not rows(b, 'Ana Pérez'))
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


DILES3323_RAUL = H.uid('dddddddd', 3328)


def case_memberpart3323():
    """Credits Importer 3.323.0 (collected item F-MEMBERNAMEPART, rule S900; S889; Diles que no me maten): the credits write "Raúl Ponce- Batería y
    sintetizador".
    A) MusicBrainz has the member "Raúl Ponce Ramírez" of the group: offered first – "member of Diles que no me maten – in MusicBrainz “Raúl Ponce Ramírez”"
       (until 3.322.0 only the search by name).
    B) The member "Raúl P. Ramírez" with the alias "Raúl Ponce": offered so as well.
    C) Neighbours: two members whose names begin so ("Raúl Ponce Ramírez", "Raúl Ponce Díaz") – none offered; "Raúl Poncelet" (no whole word) – none.
    D) S900 off: none offered."""
    credits = DILES3321_CREDITS.replace('Raúl Ponce Ramírez- Batería y sintetizador', 'Raúl Ponce- Batería y sintetizador')
    RAUL2 = H.uid('dddddddd', 3329)

    def act(pg):
        H.settle(pg, 2500)
        return pg.evaluate("[...window.__S.artists.values()].filter(a => a.name === 'Raúl Ponce').map(a => (a.nameHits || []).map(h => [h.mbid, h.name, h.disambiguation || '']))")
    results = []
    with sync_playwright() as p:
        a = diles3321(p, act, credits=credits, rels=[('member of band', 'backward', DILES3323_RAUL, 'Raúl Ponce Ramírez')])
        b = diles3321(p, act, credits=credits, rels=[('member of band', 'backward', DILES3323_RAUL, 'Raúl P. Ramírez')],
                      info={DILES3323_RAUL: {'name': 'Raúl P. Ramírez', 'type': 'Person', 'aliases': [{'name': 'Raúl Ponce', 'locale': None, 'primary': None, 'type': 'Artist name'}]}})
        c = diles3321(p, act, credits=credits, rels=[('member of band', 'backward', DILES3323_RAUL, 'Raúl Ponce Ramírez'), ('member of band', 'backward', RAUL2, 'Raúl Ponce Díaz')])
        c2 = diles3321(p, act, credits=credits, rels=[('member of band', 'backward', DILES3323_RAUL, 'Raúl Poncelet')])
        d = diles3321(p, act, credits=credits, rels=[('member of band', 'backward', DILES3323_RAUL, 'Raúl Ponce Ramírez')], off=['S900'])
    print('A)', a['act'])
    results.append(a['act'] == [[[DILES3323_RAUL, 'Raúl Ponce Ramírez', 'member of Diles que no me maten – in MusicBrainz “Raúl Ponce Ramírez”']]] and not a['errs'])
    print('B)', b['act'])
    results.append(b['act'] == [[[DILES3323_RAUL, 'Raúl P. Ramírez', 'member of Diles que no me maten – in MusicBrainz “Raúl P. Ramírez”']]] and not b['errs'])
    print('C)', c['act'], c2['act'])
    results.append(not any(h[0] in (DILES3323_RAUL, RAUL2) for h in (c['act'] or [[]])[0]) and not any(h[0] == DILES3323_RAUL for h in (c2['act'] or [[]])[0]))
    print('D)', d['act'])
    results.append(not any(h[0] == DILES3323_RAUL for h in (d['act'] or [[]])[0]))
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


HQ3323_KURTAG = H.uid('dddddddd', 3330)


def case_hiddenq3323():
    """Credits Importer 3.323.0 (collected item F-HIDDENQUESTIONS, rule S902; S453, Z-YELL; Barry Guy and Friends "Kraków 2018"): the notes "György Kurtág's
    miniatures as they appear within “For To End Yet Again”: “Elegie”, “Doloroso”, “Perpetuum Mobile”." – three quotations of track 2 to confirm; MusicBrainz
    has only Kurtág's "Doloroso".
    A) One question ("quotes music from Doloroso?" with ✓) – the footer counts 1; "Elegie" and "Perpetuum Mobile" below the track as marks "not found",
       no questions (until 3.322.0: 3 questions counted, 2 of them shown nowhere – "8 questions", none on the page).
    B) S902 off: 3 counted, the two not found not shown (as until 3.322.0)."""
    credits = ('Track 2 composed by Barry Guy\n\nGyörgy Kurtág\'s miniatures as they appear within “For To End Yet Again”:\n'
               '“Elegie”, “Doloroso”, “Perpetuum Mobile”.')
    keep = (list(H.WORK_SEARCH), H.MAIN)
    H.WORK_SEARCH.append({'id': H.uid('99999991', 3330), 'title': 'Doloroso', 'type': 'Song', 'aliases': [],
                          'relations': [{'target-type': 'artist', 'type': 'composer', 'artist': {'id': HQ3323_KURTAG, 'name': 'György Kurtág'}}]})
    H.MAIN = H.MAIN.replace('  function planPendingWork(i) {', '  window.__ppw = (i) => { planPendingWork(i); renderWorks(); };\n  function planPendingWork(i) {', 1)

    def act(pg):
        H.settle(pg, 2000)
        pg.evaluate("window.__ppw(1)")
        H.settle(pg, 3500)
        return {'asks': pg.evaluate("(window.__S.yellList || []).filter(x => x.kind === 'arr' && !x.done).length"),
                'ok': pg.evaluate("document.querySelectorAll('tr[data-work=\"1\"] [data-act=arr-ok]').length"),
                'marks': pg.evaluate("[...document.querySelectorAll('tr[data-work=\"1\"] [data-wnote=music]')].map(x => [x.dataset.wstate, x.textContent.replace(/\\s+/g, ' ').trim()])"),
                'foot': pg.evaluate("(document.querySelector('[data-act=stage]') || { dataset: {} }).dataset.must || ''")}
    results = []
    try:
        with sync_playwright() as p:
            a = bc3222(p, 'https://example.bandcamp.com/album/krakow', credits, '', titles=['Improv 1', 'For To End Yet Again'], act=act)
            b = bc3222(p, 'https://example.bandcamp.com/album/krakow', credits, '', titles=['Improv 1', 'For To End Yet Again'], act=act, off=['S902'])
    finally:
        H.WORK_SEARCH[:] = keep[0]
        H.MAIN = keep[1]
    print('A)', a['act'], a['unrec'])
    x = a['act']
    results.append(x['asks'] == 1 and x['ok'] == 1 and sorted(m[0] for m in x['marks']) == ['none', 'none']
                   and any('Elegie' in m[1] for m in x['marks']) and any('Perpetuum Mobile' in m[1] for m in x['marks']) and not a['errs'])
    print('B)', b['act'])
    results.append(b['act']['asks'] == 3 and b['act']['ok'] == 1 and not b['act']['marks'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_titlepool3323():
    """Credits Importer 3.323.0 (collected item F-TITLECOMPPOOL, rule S903; S869, S592; Barry Guy "Plays", "Composers from titles" on): the years of the titles
    ("Essay (1975 · Luca Lombardi)" …) in the date pool.
    A) Named after their group – "Composition 1" … "Composition 6" –, the chip with 🎼 ("Symbols: Emojis"), each the year itself (1975, begin and end; until
       3.322.0 the chip "1975 · 1975 –": no symbol, from 1975 on); the date matrix applied: the writers' rows with begin and end the year (MusicBrainz "in 1975";
       until 3.322.0 "from 1975 to present").
    B) S903 off: as until 3.322.0."""
    BR = ['Essay (1975 · Luca Lombardi)', 'Ausdrücke - Rondo für einen Clown (1978 · Hubert Stuppner)', 'Theraps (1976 · Iannis Xenakis)', 'Memo I (1971 · Bernard Rands)',
          'Voicings (1977 · John Anthony Celona)', 'Anaklasis (2002 · Barry Guy)']
    PLAIN = [t.split(' (')[0] for t in BR]
    POOL = """(() => { const S = window.__S; const f = (x) => x ? [x.year, x.month, x.day].filter(Boolean).join('-') : '';
      return S.datePool.filter(d => /^notes:titlecomp:/.test(d.found || '')).map(d => { const b = document.querySelector('[data-act=pool-edit][data-id="' + d.id + '"]');
        return [d.name, f(d.begin), f(d.end), b ? !!b.querySelector('.dci-pemo') && b.querySelector('.dci-pemo').textContent : null]; }).sort((a, b) => a[1] < b[1] ? -1 : 1); })()"""

    def act(pg):
        H.settle(pg, 2500)
        out = {'pool': pg.evaluate(POOL)}
        # the date matrix applied: the writers' rows of the works with the year – begin and end (MusicBrainz: "in 1975", not "from 1975 to present")
        pg.click('[data-act=dm-apply]')
        H.settle(pg, 1500)
        out['rows'] = pg.evaluate("""window.__S.rows.filter(r => r.level === 'work' && r.date).map(r => [r.date.by || '', r.date.ey || '', !!r.date.ended]).sort()""")
        return out
    keep = (H.LEFTOUT_LOOK, H.DM_COLS, H.DATE_WHOLE, H.JOIN_DATES)
    results = []
    try:
        H.LEFTOUT_LOOK = H.DM_COLS = H.DATE_WHOLE = H.JOIN_DATES = None
        with sync_playwright() as p:
            a = bg318(p, act, titles=PLAIN, bc_titles=BR, off=['+S869'])
            b = bg318(p, act, titles=PLAIN, bc_titles=BR, off=['+S869', 'S903'])
    finally:
        H.LEFTOUT_LOOK, H.DM_COLS, H.DATE_WHOLE, H.JOIN_DATES = keep
    print('A)', a['act'])
    years = ['1971', '1975', '1976', '1977', '1978', '2002']
    x = a['act']['pool']
    results.append(len(x) == 6 and all(y[0].startswith('Composition ') for y in x) and [y[1] for y in x] == years
                   and all(y[1] == y[2] for y in x) and all(y[3] == '🎼' for y in x) and not a['errs'])
    results.append(len(a['act']['rows']) == 6 and all(str(r[0]) == str(r[1]) and r[0] for r in a['act']['rows']))
    print('B)', b['act'])
    results.append([y[0] for y in b['act']['pool']] == years and all(y[2] == '' for y in b['act']['pool']) and all(not r[1] for r in b['act']['rows']))
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_yhboth3323():
    """Credits Importer 3.323.0 (collected item F-YHBOTH, rule S904; S885, S896; Steve Roach): "2026 Soundquest Music BMI" – the question "“2026 Soundquest Music”:
    ©, ℗, both or the publisher?" has "© & ℗" too.
    A) "© & ℗": copyright and phonographic copyright of Soundquest Music, both with the date 2026 (until 3.322.0 ©, ℗ or Publisher only).
    B) S904 off: three answers, the question as before."""
    CR = 'Ann Lee - guitar\n2026 Soundquest Music BMI'

    def act(pg):
        H.settle(pg, 2000)
        q = ' '.join(pg.evaluate("(document.querySelector('[data-el=yearholder]') || {}).textContent || ''").split())
        acts = pg.evaluate("[...document.querySelectorAll('[data-el=yearholder] button[data-act]')].map(b => b.dataset.act)")
        b = pg.locator('[data-act=yh-cp]')
        if b.count():
            b.first.click()
            H.settle(pg, 800)
        rows = pg.evaluate("window.__S.rows.filter(r => (window.__S.artists.get(r.artistKey) || {}).name === 'Soundquest Music' && r.level !== 'skip').map(r => [(r.types || [])[0], r.date ? r.date.by + '–' + r.date.ey : '']).sort()")
        return {'q': q, 'acts': acts, 'rows': rows}
    results = []
    with sync_playwright() as p:
        a = bc3222(p, 'https://example.bandcamp.com/album/yb', CR, '', act=act)
        b = bc3222(p, 'https://example.bandcamp.com/album/yb', CR, '', act=act, off=['S904'])
    print('A)', a['act'])
    results.append('©, ℗, both or the publisher?' in a['act']['q'] and [x for x in a['act']['acts'] if x.startswith('yh-')] == ['yh-c', 'yh-p', 'yh-cp', 'yh-pub']
                   and a['act']['rows'] == [['copyright', '2026–2026'], ['phonographic copyright', '2026–2026']] and not a['errs'])
    print('B)', b['act'])
    results.append('©, ℗ or the publisher?' in b['act']['q'] and [x for x in b['act']['acts'] if x.startswith('yh-')] == ['yh-c', 'yh-p', 'yh-pub'] and not b['act']['rows'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_allskip3323():
    """Credits Importer 3.323.0 (collected item F-ALLSKIPGREY, rule S905; Z-SK): "2026 Soundquest Music BMI" – the entry BMI with its only row (rights society) on Skip
    by itself.
    A) BMI greyed as an entry skipped as a whole (until 3.322.0 only its head lighter); Soundquest Music (its question open, its row held on Skip) and Ann Lee
       not; the head of BMI keeps "Skip".
    B) S905 off: none greyed."""
    CR = 'Ann Lee - guitar\n2026 Soundquest Music BMI'
    GREY = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group[data-group]')].map(s => [s.querySelector('.dci-gname strong').textContent.trim(),
      [s.classList.contains('dci-gautoskip'), getComputedStyle(s.querySelector(':scope > :not(.dci-ghead)') || s).opacity, (s.querySelector('.dci-ghead-r .dci-gskip') || {}).dataset ? s.querySelector('.dci-ghead-r .dci-gskip').dataset.act : '']])))()"""

    def act(pg):
        H.settle(pg, 2500)
        return pg.evaluate(GREY)
    results = []
    with sync_playwright() as p:
        a = bc3222(p, 'https://example.bandcamp.com/album/as', CR, '', act=act)
        b = bc3222(p, 'https://example.bandcamp.com/album/as', CR, '', act=act, off=['S905'])
    print('A)', a['act'])
    x = a['act']
    results.append(x.get('BMI', [False])[0] and x['BMI'][1] == '0.45' and x['BMI'][2] == 'entry-skip' and not x.get('Soundquest Music', [True])[0]
                   and not x.get('Ann Lee', [True])[0] and not a['errs'])
    print('B)', b['act'])
    results.append(not any(v[0] for v in b['act'].values()))
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


CHIPS3324 = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group[data-group]')].map(s => [s.querySelector('.dci-gname strong').textContent.trim(),
  [...s.querySelectorAll('.dci-em-chip[data-rows]')].map(c => (c.querySelector('.dci-em-chip-name') || c).textContent.replace(/\\s+/g, ' ').trim())]).filter(x => x[1].length)))()"""


def arr3324(p, credits, off=(), answer=None):
    """Bandcamp credits (by event, MusicBrainz's types that carry an instrument or a voice): the chips of the compact view; answer: (entry, label) given
    in the full view first."""
    undo = H.carrier_types()
    H.ENTRIES_VIEW = 'matrix'

    def act(pg):
        H.settle(pg, 2500)
        if answer:
            pg.evaluate("""([n, l]) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === n);
              const b = g && [...g.querySelectorAll('[data-act=type-pick]')].find(b => b.textContent.replace(/\\s+/g, ' ').trim().startsWith(l)); if (b) b.click(); }""", list(answer))
            H.settle(pg, 800)
        pg.click('.dci-head [data-act=view-toggle]')
        H.settle(pg, 1500)
        return pg.evaluate(CHIPS3324)
    try:
        return bc3222(p, 'https://testband.bandcamp.com/album/chips', credits, '', off=list(off), act=act)
    finally:
        H.ENTRIES_VIEW = 'legacy'
        undo()


def case_arrchip3324():
    """Credits Importer 3.324.0 (collected item F-ARRCHIP, rule S906; S598, S776; Diles que no me maten "Arreglo de vientos"): the chips of the compact view
    (by event) name a relationship that carries an instrument or a voice and is not "instrument" or "vocal" by MusicBrainz's phrase, as the heads of the
    full view do.
    A) "Arreglo de vientos" – "wind instruments arranger" (until 3.323.0 "wind instruments", as if played); "guitar technician" (until 3.323.0 "guitar");
       "String arrangement" – "strings arranger" (S911: MusicBrainz's strings; until 3.323.0 "string"); "Vocal producer" – "lead vocals producer" (the voice before the phrase, which lacks it); the place of
       "Lead vocals recorded at Studio Eins" – "lead vocals recorded at" (until 3.323.0 "recorded at"); "Drum programming" answered programming of the
       drums – "drums (drum set) programming".
    B) Neighbours as before: "guitar" – "guitar", "lead vocals" – "lead vocals", "Producer" – "producer", "drum machine" of "Drum programming" – "drum
       machine".
    C) S906, S911 off: as until 3.323.0 – "wind instruments", "guitar" for the technician, "string"."""
    CR = ('Andrés Lupone - Arreglo de vientos\nBo Rae - guitar technician\nCy Dee - String arrangement\nDi Eve - Drum programming\nEd Fox - Vocal producer\n'
          'Fay Gee - guitar\nGus Ho - lead vocals\nIda Jo - Producer\nJo Ka - Drum programming\nLead vocals recorded at Studio Eins')
    results = []
    with sync_playwright() as p:
        a = arr3324(p, CR, answer=('Di Eve', 'programming (drums)'))
        c = arr3324(p, CR, off=['S906', 'S911'])
    x = a['act']
    print('A)', x, a['unrec'])
    # (the chip's name: without its role credit, its controls and the mark of a guess)
    name = lambda o, k: re.sub(r'^\? ', '', re.split(r' “|▾|✕', (o.get(k) or [''])[0])[0]).strip()  # noqa: E731
    results.append(name(x, 'Andrés Lupone') == 'wind instruments arranger' and name(x, 'Bo Rae') == 'guitar technician' and name(x, 'Cy Dee') == 'strings arranger'
                   and name(x, 'Ed Fox') == 'lead vocals producer' and name(x, 'Studio Eins') == 'lead vocals recorded at'
                   and name(x, 'Di Eve') == 'drums (drum set) programming' and not a['unrec'] and not a['errs'])
    results.append(name(x, 'Fay Gee') == 'guitar' and name(x, 'Gus Ho') == 'lead vocals' and name(x, 'Ida Jo') == 'producer' and name(x, 'Jo Ka') == 'drum machine')
    y = c['act']
    print('C) aus:', y)
    results.append(name(y, 'Andrés Lupone') == 'wind instruments' and name(y, 'Bo Rae') == 'guitar' and name(y, 'Fay Gee') == 'guitar' and name(y, 'Cy Dee') == 'string')
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_progtext3324():
    """Credits Importer 3.324.0 (collected items F-PROGINST, F-VOCALPRODUCER; rules S907, S908, R145 – R147; T039): the roles of texts (Bandcamp) as Discogs'
    (proginst3324, vocalprod3324), in the languages of the word lists.
    A) "Drum programming", "programmed drums", "Programación de batería", "Schlagzeugprogrammierung", "Programmation batterie", "Programación de batería: X":
       a drum machine credited "drum programming"; "Synth programming", "Programación de sintetizadores": a synthesizer credited "synthesizer programming";
       "Vocal producer", "Vocals produced by X", "Producción vocal", "Gesangsproduktion", "Production vocale": producer with lead vocals – each with its
       question (until 3.323.0 programming, an instrument "programming", or not recognized).
    B) Neighbours as before: "Programming" – programming; "Producer" – producer without a voice; "Bass programming" as until 3.323.0.
    C) S907, S908 off: as until 3.323.0."""
    CR = ('Ann Lee - Drum programming\nAl Bo - programmed drums\nBo Rae - Programación de batería\nCy Dee - Schlagzeugprogrammierung\nDi Eve - Programmation batterie\n'
          'Programación de batería: Ed Fox\nFay Gee - Synth programming\nGus Ho - Programación de sintetizadores\nIda Jo - Vocal producer\nVocals produced by Jo Ka\n'
          'Kai Lu - Producción vocal\nLeo Ma - Gesangsproduktion\nMia Ne - Production vocale\nNed Ov - Programming\nOla Pe - Producer\nPia Qu - Bass programming')
    ROWS = "window.__S.rows.filter(r => r.level !== 'skip').map(r => [(window.__S.artists.get(r.artistKey) || {}).name, (r.types || []).join('/'), r.primaryText || '', r.roleCredit || '', r.ruleId || '', r.typeAnswer != null && !!typeQ(r)])"
    undo = H.carrier_types()
    keep = H.MAIN
    H.MAIN = H.MAIN.replace('  function askTranslation(row) {', '  window.__typeQ = (r) => !!typeQuestionFor(r);\n  function askTranslation(row) {', 1)
    act = lambda pg: pg.evaluate(ROWS.replace('typeQ(r)', 'window.__typeQ(r)'))  # noqa: E731
    results = []
    try:
        with sync_playwright() as p:
            a = bc3222(p, 'https://testband.bandcamp.com/album/prog', CR, act=act)
            c = bc3222(p, 'https://testband.bandcamp.com/album/prog', CR, act=act, off=['S907', 'S908'])
    finally:
        H.MAIN = keep
        undo()
    rows = lambda o: {r[0]: r[1:] for r in o['act']}  # noqa: E731
    x = rows(a)
    for k, v in x.items():
        print('  ', k, v)
    print('A) nicht erkannt:', a['unrec'])
    DM = ['instrument', 'drum machine', 'drum programming', 'R145', True]
    SY = ['instrument', 'synthesizer', 'synthesizer programming', 'R146', True]
    VP = ['producer', 'lead vocals', '', 'R147', True]
    results.append(all(x.get(k) == DM for k in ('Ann Lee', 'Al Bo', 'Bo Rae', 'Cy Dee', 'Di Eve', 'Ed Fox')) and all(x.get(k) == SY for k in ('Fay Gee', 'Gus Ho'))
                   and all(x.get(k) == VP for k in ('Ida Jo', 'Jo Ka', 'Kai Lu', 'Leo Ma', 'Mia Ne')) and not a['unrec'] and not a['errs'])
    y = rows(c)
    print('B)', x.get('Ned Ov'), x.get('Ola Pe'), x.get('Pia Qu'), '| aus:', y.get('Pia Qu'))
    results.append(x.get('Ned Ov', [''])[0] == 'programming' and x.get('Ola Pe', ['', 'x'])[:2] == ['producer', ''] and x.get('Pia Qu') == y.get('Pia Qu'))
    print('C) aus:', {k: y.get(k) for k in ('Ann Lee', 'Fay Gee', 'Ida Jo', 'Bo Rae')}, c['unrec'])
    results.append(y.get('Ann Lee', [''])[0] == 'programming' and y.get('Ann Lee', ['', '', '', '', False])[4] is False
                   and 'Ida Jo - Vocal producer' in c['unrec'] and not y.get('Ida Jo'))
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


DILES3324_JERO = H.uid('dddddddd', 3341)


def case_memberrev3324():
    """Credits Importer 3.324.0 (collected item F-MEMBERNAMEREV, rule S909; S900, S889; Diles que no me maten): the credits write "Jerónimo García Elizondo";
    MusicBrainz has the member "Jerónimo García" of the group (S900 the other way).
    A) Offered first – "member of Diles que no me maten – in MusicBrainz “Jerónimo García”" (until 3.323.0 only the search by name); the log says why
       ("the name credited here begins with it").
    B) Neighbours: the member "Jerónimo" (one word) – not offered; two members "Jerónimo García" and "Jerónimo García Elizondo Ruiz" (one each way) – none.
    C) S909 off: none offered."""
    JERO2 = H.uid('dddddddd', 3342)

    def act(pg):
        H.settle(pg, 2500)
        return {'hits': pg.evaluate("[...window.__S.artists.values()].filter(a => a.name === 'Jerónimo García Elizondo').map(a => (a.nameHits || []).map(h => [h.mbid, h.name, h.disambiguation || '']))"),
                'log': pg.evaluate("[...document.querySelectorAll('#dci-log li')].map(li => li.textContent).filter(t => /Jerónimo García Elizondo: Jerónimo García,/.test(t))")}
    results = []
    with sync_playwright() as p:
        a = diles3321(p, act, rels=[('member of band', 'backward', DILES3324_JERO, 'Jerónimo García')])
        b = diles3321(p, act, rels=[('member of band', 'backward', DILES3324_JERO, 'Jerónimo')])
        b2 = diles3321(p, act, rels=[('member of band', 'backward', DILES3324_JERO, 'Jerónimo García'), ('member of band', 'backward', JERO2, 'Jerónimo García Elizondo Ruiz')])
        c = diles3321(p, act, rels=[('member of band', 'backward', DILES3324_JERO, 'Jerónimo García')], off=['S909'])
    print('A)', a['act'])
    results.append(a['act']['hits'] == [[[DILES3324_JERO, 'Jerónimo García', 'member of Diles que no me maten – in MusicBrainz “Jerónimo García”']]]
                   and any('the name credited here begins with it' in t for t in a['act']['log']) and not a['errs'])
    print('B)', b['act']['hits'], b2['act']['hits'])
    results.append(not any(h[0] == DILES3324_JERO for h in (b['act']['hits'] or [[]])[0]) and not any(h[0] in (DILES3324_JERO, JERO2) for h in (b2['act']['hits'] or [[]])[0]))
    print('C) aus:', c['act']['hits'])
    results.append(not any(h[0] == DILES3324_JERO for h in (c['act']['hits'] or [[]])[0]))
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


FZ3326_CREDITS = '''released November 1, 2014
NBEP 2
All compositions by Barry Guy (PRS, MCPS)
Recorded 11th January 2009 in Vilnius, at St. Catherine’s Church
ixed and mastered by Arūnas Zujus at MAMAstudios
Design by Oskaras Anosovas
Painting by Albert Irvin, BRADY 1986, acrylic on canvas, 60 x 72 in / 152.4 x 182.9 cm
Barry Guy plays exclusively on Thomastik Bass strings
SIDE A
1. FIZZLE I
2. FIZZLE II
3. FIZZLE III
SIDE B
1. FIZZLE IV
2. FIZZLE V
Barry Guy - bass'''
# (the about text in our own words: five short pieces for solo bass; the concert's town and a year)
FZ3326_ABOUT = ('Five short pieces for solo bass after the prose of Samuel Beckett.\n'
                'A close recording of a concert in Vilnius, the Lithuanian capital, in 2011, lets every nuance of his playing come through.')


def fz3326(p, about=FZ3326_ABOUT, off=()):
    """Barry Guy "Five Fizzles for Samuel Beckett" (NoBusiness, Bandcamp), five tracks; MusicBrainz has its label with the catalogue number NBEP 2."""
    def act(pg):
        H.settle(pg, 2500)
        return {'log': pg.evaluate("[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9)).filter(t => /2011/.test(t))")}
    keep = list(H.RELEASE_LABELS)
    H.RELEASE_LABELS[:] = [(H.uid('abababab', 3326), 'NoBusiness Records', 'NBEP 2')]
    try:
        return bc3222(p, 'https://nobusinessrecords.bandcamp.com/album/five-fizzles-for-samuel-beckett', FZ3326_CREDITS, about,
                      titles=['FIZZLE I', 'FIZZLE II', 'FIZZLE III', 'FIZZLE IV', 'FIZZLE V'], band='NoBusiness Records', off=list(off), act=act)
    finally:
        H.RELEASE_LABELS[:] = keep


def case_fizzles3326():
    """Credits Importer 3.326.0 (collected items F-MISSINGFIRST, F-ABOUTYEAR, F-ARTDIMS; rules S914, S915, S916; S050, S494): Barry Guy "Five Fizzles for Samuel
    Beckett" – the credits "Recorded 11th January 2009 in Vilnius, at St. Catherine’s Church", "ixed and mastered by Arūnas Zujus at MAMAstudios", "Painting by
    Albert Irvin, BRADY 1986, acrylic on canvas, 60 x 72 in / 152.4 x 182.9 cm"; the about text a concert in Vilnius "in 2011".
    A) Arūnas Zujus mixed and mastered, MAMAstudios mixed and mastered at (until 3.325.0 the line not recognized); Albert Irvin the only entry of the painting
       (until 3.325.0 "60 x 72 in" too); the dates 2009-01-11 (Performance) and 1986 – 2011 neither in the pool nor in the matrix, said in the log (until
       3.325.0 Performance 2 · 2011, a second recording session).
    B) Neighbours: the about text's concert in another town ("in Kaunas … in 2011") – 2011 as before; the same year ("in Vilnius … in 2009") – as before.
    C) S914, S915, S916 off: as until 3.325.0."""
    results = []
    with sync_playwright() as p:
        a = fz3326(p)
        b = fz3326(p, about=FZ3326_ABOUT.replace('Vilnius, the Lithuanian capital', 'Kaunas'))
        b2 = fz3326(p, about=FZ3326_ABOUT.replace('2011', '2009'))
        b2off = fz3326(p, about=FZ3326_ABOUT.replace('2011', '2009'), off=['S915'])
        c = fz3326(p, off=['S914', 'S915', 'S916'])
    rows = lambda o, n: sorted(r[2] for r in o['rows'] if r[0] == n)  # noqa: E731
    years = lambda o: sorted(x[0] for x in o['pool'])  # noqa: E731
    print('A)', rows(a, 'Arūnas Zujus'), rows(a, 'MAMAstudios'), [r[0] for r in a['rows'] if r[1] == 'Painting'], years(a), a['act']['log'], a['unrec'])
    results.append(rows(a, 'Arūnas Zujus') == ['mastering', 'mix'] and rows(a, 'MAMAstudios') == ['mastered at', 'mixed at'] and not a['unrec']
                   and [r[0] for r in a['rows'] if r[1] == 'Painting'] == ['Albert Irvin'] and years(a) == ['1986--', '2009-1-11']
                   and any('2011' in t and '2009' in t and 'S915' in t for t in a['act']['log']) and not a['errs'])
    print('B)', years(b), years(b2), years(b2off))
    results.append('2011--' in years(b) and years(b2) == years(b2off))
    print('C) aus:', c['unrec'], [r[0] for r in c['rows'] if r[1] == 'Painting'], years(c))
    results.append(c['unrec'] == ['ixed and mastered by Arūnas Zujus at MAMAstudios'] and '60 x 72 in' in [r[0] for r in c['rows'] if r[1] == 'Painting'] and '2011--' in years(c))
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


UT3327_CREDITS = '''Released September 1, 2017

Recorded at Studio G Brooklyn during July and August of 2017
Produced by Francisco Botero and Rosetta
Lead engineer: Francisco Botero
Assistant engineer: Alexis Berthelot
Mixed by Francisco Botero
Mastered by Carl Saff
Art direction and design by Jordan Butcher for Studio Workhorse

For their patience and good company we want to thank:
Francisco, Alexis, and the whole studio crew; Jordan; Carl; our families.'''
# (the about text in our own words: the band's sixth album; its players)
UT3327_ABOUT = '''The sixth album of the band, released by themselves.

Players:
Mike Armine - vocals, electronics
Dave Grossman - bass, vocals'''


def ut3327(p, off=(), act=None):
    """Rosetta "Utopioid" (Bandcamp), nine tracks; MusicBrainz's engineer and mix with their task, as on musicbrainz.org."""
    mb = {t['id']: t for t in json.load(open(H.ROOT / 'smoke' / 'mb_link_types.json', encoding='utf-8'))['types'].values()
          if t.get('type0') == 'artist' and t.get('type1') == 'recording'}
    keep = (dict(H.LTS), dict(H.LINKED['link_type']))
    for i in (138, 143):
        H.lt(i, mb[i]['gid'], mb[i]['name'], 'artist', 'recording', (1, 526, 1150))
        H.LTS[i].update({k: mb[i][k] for k in ('link_phrase', 'reverse_link_phrase', 'long_link_phrase')})
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    try:
        return bc3222(p, 'https://theanaesthete.bandcamp.com/album/utopioid', UT3327_CREDITS, UT3327_ABOUT,
                      titles=['Amnion', 'Intrapartum', 'Neophyte Visionary', 'King Ivory Tower', '54543', 'Détente', 'Hypnagogic', 'Qohelet', 'Intramortem'],
                      band='Rosetta', off=list(off), act=act)
    finally:
        H.LTS.clear()
        H.LTS.update(keep[0])
        H.LINKED['link_type'] = keep[1]


def case_utopioid3327():
    """Credits Importer 3.327.0 (collected items F-LEADENGINEER, F-THANKSINTRO, F-FORCOMPANY; rules S918 – S920; S735, S707): Rosetta "Utopioid" (Bandcamp) –
    "Lead engineer: Francisco Botero", "Art direction and design by Jordan Butcher for Studio Workhorse", a sentence of thanks with its names below it.
    A) Francisco Botero engineer credited "lead engineer" (until 3.326.0 the line not recognized); Jordan Butcher art direction and design (until 3.326.0 one
       artist "Jordan Butcher for Studio Workhorse"); Studio Workhorse held on Skip, its line once among the lines left out ("the company the person …
       worked for") with "＋ To the dashboard"; the sentence of thanks and its names left out as thanks (until 3.326.0 not recognized); nothing not
       recognized.
    B) "＋ To the dashboard" at the line: both rows of Studio Workhorse taken (no longer on Skip).
    C) S918, S919, S920 off: as until 3.326.0."""
    def act(pg):
        out = {'btn': pg.evaluate("[...document.querySelectorAll('[data-act=uncr-take][data-el=ign-take]')].length")}
        pg.evaluate("(() => { const b = document.querySelector('[data-act=uncr-take][data-el=ign-take]'); if (b) b.click(); })()")
        H.settle(pg, 800)
        out['taken'] = pg.evaluate("window.__S.rows.filter(r => (window.__S.artists.get(r.artistKey) || {}).name === 'Studio Workhorse').map(r => [r.raw, r.level])")
        return out
    results = []
    with sync_playwright() as p:
        a = ut3327(p, act=act)
        c = ut3327(p, off=['S918', 'S919', 'S920'])
    rows = lambda o, n: sorted((r[2], r[6]) for r in o['rows'] if r[0] == n)  # noqa: E731
    print('A)', rows(a, 'Francisco Botero'), rows(a, 'Jordan Butcher'), rows(a, 'Studio Workhorse'))
    print('   unrec', a['unrec'])
    print('   ign', [x for x in a['ign'] if x[1] in ('thanks', 'personCompanyFor')])
    results.append(('engineer', 'lead engineer') in rows(a, 'Francisco Botero') and [t.split('/')[0] for t, _c in rows(a, 'Jordan Butcher')] == ['art direction', 'design']
                   and not rows(a, 'Studio Workhorse') and not a['unrec'])
    results.append([x[0] for x in a['ign'] if x[1] == 'personCompanyFor'] == ['Art direction and design by Jordan Butcher for Studio Workhorse']
                   and [x[0] for x in a['ign'] if x[1] == 'thanks'] == UT3327_CREDITS.split('\n')[-2:] and a['act']['btn'] >= 1)
    print('B)', a['act']['taken'])
    results.append(len(a['act']['taken']) == 2 and all(lv != 'skip' for _r, lv in a['act']['taken']))
    print('C) aus:', c['unrec'], sorted(set(r[0] for r in c['rows'] if 'Jordan' in str(r[0]))))
    results.append('Lead engineer: Francisco Botero' in c['unrec'] and UT3327_CREDITS.split('\n')[-2] in c['unrec']
                   and 'Jordan Butcher for Studio Workhorse' in [r[0] for r in c['rows']])
    print('Fehler:', a['errs'], c['errs'])
    results.append(not a['errs'] and not c['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def search3328(area=None, place=None):
    """MB_SEARCH for areas and places (the earlier ones given back by the function returned)."""
    keep = {k: H.MB_SEARCH.get(k) for k in ('area', 'place')}
    if area is not None:
        H.MB_SEARCH['area'] = area
    if place is not None:
        H.MB_SEARCH['place'] = place

    def undo():
        for k, v in keep.items():
            if v is None:
                H.MB_SEARCH.pop(k, None)
            else:
                H.MB_SEARCH[k] = v
    return undo


COMPANIES3328 = """[...window.__S.artists.values()].filter(a => a.company).map(a => [a.name, a.area || '', (a.nameHits || []).map(h => h.name).slice(0, 3)])"""


def case_studiocity3328():
    """Credits Importer 3.328.0 (collected item F-STUDIOCITY; rule S921; S232, S879): the town after a studio's name without a comma belongs to the name.
    A) "Recorded at Studio G Brooklyn" – MusicBrainz has no place "Studio G" in Brooklyn: the place "Studio G Brooklyn", its area Brooklyn (until 3.327.0 the
       place "Studio G Brooklyn" without an area); "Mastered at Studio K Brooklyn" – MusicBrainz has "Studio K" in Brooklyn: the place "Studio K", Brooklyn;
       "Mixed at FCM Studios Barcelona" – no "FCM Studios" there: "FCM Studios Barcelona", Barcelona (until 3.327.0 "FCM Studios").
    B) With a comma – "Overdubs recorded at Studio H, Brooklyn" – the place "Studio H", its area Brooklyn, as before.
    C) S921 off: as until 3.327.0."""
    credits = 'Recorded at Studio G Brooklyn\nMastered at Studio K Brooklyn\nMixed at FCM Studios Barcelona\nOverdubs recorded at Studio H, Brooklyn'
    BK, BCN = H.uid('abababab', 3281), H.uid('abababab', 3282)
    undo = search3328(area=[{'id': BK, 'name': 'Brooklyn', 'type': 'District'}, {'id': BCN, 'name': 'Barcelona', 'type': 'City'}],
                      place=[{'id': H.uid('abababab', 3283), 'name': 'Studio K', 'disambiguation': '', 'area': {'name': 'Brooklyn'}}])

    def act(pg):
        H.settle(pg, 3000)
        return pg.evaluate(COMPANIES3328)
    results = []
    try:
        with sync_playwright() as p:
            a = bc3222(p, 'https://example.bandcamp.com/album/test', credits, '', act=act)
            c = bc3222(p, 'https://example.bandcamp.com/album/test', credits, '', act=act, off=['S921'])
    finally:
        undo()
    ents = {e[0]: e for e in a['act']}
    print('A)', a['act'])
    results.append(ents.get('Studio G Brooklyn', [0, ''])[1] == 'Brooklyn' and ents.get('Studio K', [0, ''])[1] == 'Brooklyn' and 'Studio K Brooklyn' not in ents
                   and ents.get('FCM Studios Barcelona', [0, ''])[1] == 'Barcelona' and 'FCM Studios' not in ents)
    results.append(ents.get('Studio H', [0, ''])[1] == 'Brooklyn' and not a['errs'])
    entc = {e[0]: e for e in c['act']}
    print('C) aus:', c['act'])
    results.append('Studio G Brooklyn' in entc and not entc['Studio G Brooklyn'][1] and entc.get('FCM Studios', [0, ''])[1] == 'Barcelona')
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_catnoshort3328():
    """Credits Importer 3.328.0 (collected item F-CATNOSHORT; rule S923; S895, S196): a line that may be a catalogue number ("NBEP 2"; MusicBrainz has no
    catalogue number for the release).
    A) Left out with "A catalogue number?" at its line among the lines left out (until 3.327.0 not recognized).
    B) "Yes": the hint above the entries – "Catalogue number “NBEP 2” – … Add it in the release editor" with its link; the line says so.
    C) "No": the line among those not recognized.
    D) MusicBrainz has NBEP 2 for the release: left out as before (S196), no question. S923 off: not recognized, as until 3.327.0."""
    credits = 'NBEP 2\nMixed by Sam Pike'

    def ask(pg):
        return pg.evaluate("[...document.querySelectorAll('[data-el=catno-maybe]')].map(x => x.textContent.replace(/\\s+/g, ' ').trim())")

    def yes(pg):
        out = {'ask': ask(pg)}
        pg.evaluate("document.querySelector('[data-el=catno-maybe] [data-act=catno-yes]').click()")
        H.settle(pg, 600)
        out['taken'] = pg.evaluate("[...document.querySelectorAll('[data-el=catno-taken]')].map(x => [x.textContent.replace(/\\s+/g, ' ').trim(), (x.querySelector('a') || {}).href || ''])")
        out['ign'] = pg.evaluate("window.__S.release.ignored.filter(x => /NBEP/.test(x.text)).map(x => x.why)")
        return out

    def no(pg):
        pg.evaluate("document.querySelector('[data-el=catno-maybe] [data-act=catno-no]').click()")
        H.settle(pg, 600)
        return {'unrec': pg.evaluate("window.__S.release.unrecognized"), 'ask': ask(pg)}
    results = []
    keep = list(H.RELEASE_LABELS)
    with sync_playwright() as p:
        a = bc3222(p, 'https://example.bandcamp.com/album/test', credits, '', act=yes)
        c = bc3222(p, 'https://example.bandcamp.com/album/test', credits, '', act=no)
        e = bc3222(p, 'https://example.bandcamp.com/album/test', credits, '', off=['S923'])
        H.RELEASE_LABELS[:] = [(H.uid('abababab', 3326), 'NoBusiness Records', 'NBEP 2')]
        try:
            d = bc3222(p, 'https://example.bandcamp.com/album/test', credits, '', act=ask)
        finally:
            H.RELEASE_LABELS[:] = keep
    print('A)', a['ign'], a['unrec'], a['act']['ask'])
    results.append(['NBEP 2', 'catnoMaybe'] in a['ign'] and not a['unrec'] and len(a['act']['ask']) == 1 and not a['errs'])
    print('B)', a['act']['taken'], a['act']['ign'])
    results.append(len(a['act']['taken']) == 1 and 'NBEP 2' in a['act']['taken'][0][0] and a['act']['taken'][0][1].endswith('/edit') and a['act']['ign'] == ['catnoTakenMaybe'])
    print('C)', c['act'])
    results.append('NBEP 2' in c['act']['unrec'] and not c['act']['ask'])
    print('D)', d['ign'], d['act'], '| aus:', e['unrec'])
    results.append(not d['act'] and not any(x[1] == 'catnoMaybe' for x in d['ign']) and 'NBEP 2' in e['unrec'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_namearea3328():
    """Credits Importer 3.328.0 (collected item F-NAMESLASHAREA; rule S924; S790): "Written and produced by Dask / UK, Tyldesley, Greater Manchester." – where
    Dask comes from.
    A) Left out as before, with "＋ As the area of Dask" at its line.
    B) A click: "✓ area of Dask: Tyldesley"; "Create artist" of Dask with the area Tyldesley in its address (MusicBrainz's form searches it), the dialog
       says so.
    C) S924 off: no button; "Create artist" without an area."""
    credits = 'Written and produced by Dask / UK, Tyldesley, Greater Manchester.'
    import urllib.parse as up

    def act(pg):
        out = {'btn': pg.evaluate("[...document.querySelectorAll('[data-act=origin-area]')].map(b => b.textContent.trim())")}
        pg.evaluate("(() => { const b = document.querySelector('[data-act=origin-area]'); if (b) b.click(); })()")
        H.settle(pg, 500)
        out['set'] = pg.evaluate("[...document.querySelectorAll('[data-el=origin-area-set]')].map(x => x.textContent.trim())")
        key = pg.evaluate("[...window.__S.artists.values()].find(a => a.name === 'Dask').key")
        pg.evaluate("(k) => document.querySelector(`section[data-group=\"${k}\"] [data-act=artist-create]`).click()", key)
        pg.wait_for_selector('[data-el=sub]:not([hidden])', timeout=20000)
        out['url'] = pg.evaluate("document.querySelector('[data-el=sub-frame]').src")
        out['info'] = pg.evaluate("document.querySelector('[data-el=sub-info]').textContent.replace(/\\s+/g, ' ')")
        return out
    results = []
    with sync_playwright() as p:
        a = bc3222(p, 'https://example.bandcamp.com/album/test', credits, '', act=act)
        c = bc3222(p, 'https://example.bandcamp.com/album/test', credits, '', act=act, off=['S924'])
    q = dict(up.parse_qsl(up.urlparse(a['act']['url']).query))
    qc = dict(up.parse_qsl(up.urlparse(c['act']['url']).query))
    print('A)', a['ign'], a['act']['btn'])
    results.append(['/ UK, Tyldesley, Greater Manchester', 'origin'] in a['ign'] and a['act']['btn'] == ['＋ As the area of Dask'])
    print('B)', a['act']['set'], q, a['act']['info'][:160])
    results.append(a['act']['set'] == ['✓ area of Dask: Tyldesley'] and q.get('edit-artist.area.name') == 'Tyldesley' and 'area Tyldesley' in a['act']['info'] and not a['errs'])
    print('C) aus:', c['act']['btn'], qc)
    results.append(not c['act']['btn'] and 'edit-artist.area.name' not in qc)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_saintmatch3328():
    """Credits Importer 3.328.0 (collected item F-SAINTMATCH; rule S922; T046): a saint written another way.
    A) "Recorded at St. Catherine’s Church" – MusicBrainz has the place "Saint Catherine's Church": found by the other spelling, a suggestion (until 3.327.0
       not found).
    B) "＋ Source → Text": "Recorded at Saint Catherine's Church, Vilnius" – the same entry (no new one; until 3.327.0 a second entry).
    C) Neighbours: "Mixed at St. Mary's Studio" – no hit "Saint Catherine's Church".
    D) S922 off: as until 3.327.0 – not found, a new entry of the added text."""
    credits = 'Recorded at St. Catherine’s Church\nMixed at St. Mary’s Studio'
    undo = search3328(place=[{'id': H.uid('abababab', 3284), 'name': "Saint Catherine's Church", 'disambiguation': 'Vilnius', 'area': {'name': 'Vilnius'}}])

    def act(pg):
        H.settle(pg, 2500)
        out = {'before': pg.evaluate(COMPANIES3328)}
        H.open_supp(pg)
        pg.click('[data-act=supp-text]')
        H.settle(pg, 300)
        pg.fill('[data-f=text-src]', "Recorded at Saint Catherine's Church, Vilnius")
        pg.click('[data-act=supp-text-load]')
        H.wait_for(pg, "!!document.querySelector('[data-act=supp-apply]') || [...document.querySelectorAll('#dci-log li')].some(li => /Added source: /.test(li.textContent))", 30)
        H.settle(pg, 1500)
        out['items'] = pg.evaluate("((window.__S.supp || {}).items || []).map(x => [x.kind || '', x.name || '', x.key || x.artistKey || ''])")
        out['keys'] = pg.evaluate("Object.fromEntries([...window.__S.artists.values()].filter(a => a.company).map(a => [a.key, a.name]))")
        return out
    results = []
    try:
        with sync_playwright() as p:
            a = bc3222(p, 'https://example.bandcamp.com/album/test', credits, '', act=act)
            d = bc3222(p, 'https://example.bandcamp.com/album/test', credits, '', act=act, off=['S922'])
    finally:
        undo()
    ents = {e[0]: e for e in a['act']['before']}
    print('A)', a['act']['before'])
    results.append("Saint Catherine's Church" in ents.get('St. Catherine’s Church', [0, 0, []])[2] and "Saint Catherine's Church" not in ents.get('St. Mary’s Studio', [0, 0, []])[2])
    print('B)', a['act']['items'], a['act']['keys'])
    # (the same entry and role: confirmed, nothing to take – no item; until 3.327.0 a new entry)
    new = [x for x in a['act']['items'] if 'Catherine' in x[1] and x[0] == 'entry']
    results.append(not new and list(a['act']['keys'].values()).count('St. Catherine’s Church') == 1 and not a['errs'])
    entd = {e[0]: e for e in d['act']['before']}
    print('D) aus:', d['act']['before'], d['act']['items'])
    results.append("Saint Catherine's Church" not in entd.get('St. Catherine’s Church', [0, 0, []])[2] and any(x[0] == 'entry' and 'Catherine' in x[1] for x in d['act']['items']))
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_unkoffkeep3330():
    """Credits Importer 3.330.0 (decided 2026-12-14; rule S929; S731, S768): "Take them off" of the "[unknown]" track at the end kept for the release.
    A) Bandcamp lists 3 tracks, MusicBrainz 4 (the 4th "[unknown]"): "Recorded by Jane Roe" on all 4, the message offers "Take them off"; taken off:
       1–3, kept for the release (stored while remembering).
    B) "↻ Repeat import": taken off again by itself (1–3), the message offers "Put them back", the log says so.
    C) "Put them back": forgotten – the next import has 1–4 and asks again.
    D) "Start afresh" (everything of the release forgotten) and "Delete stored import" forget it too.
    E) S929 off: the repeated import asks again ("Take them off"), as until 3.329.0 (the changes kept: 1–3)."""
    titles = ['Song One', 'Song Two', 'Song Three', '[unknown]']
    extra = {'trackinfo': [{'track_num': i + 1, 'title': t, 'duration': 300.0} for i, t in enumerate(titles[:3])]}
    REC = "window.__S.rows.filter(r => r.level !== 'skip' && (r.types || [])[0] === 'recording').map(r => [...r.tracks].sort((a, b) => a - b).map(i => i + 1).join(','))"
    OFFER = "['unk-off', 'unk-on'].filter(a => !!document.querySelector('#dci-overlay [data-act=' + a + ']'))"
    KEY = "Object.keys(localStorage).filter(k => /^dci-unk-off:/.test(k)).length"

    def repeat(pg, n, fresh=False):
        pg.click('[data-el=source] [data-act=repeat-open]')
        H.settle(pg, 200)
        if fresh:
            pg.evaluate("document.querySelector('[data-el=repeat] input[data-f=repeat-keep][value=fresh]').click()")
        pg.click('[data-el=repeat] [data-act=repeat-do]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= %d" % n, 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 300)

    def click(pg, act, want):
        pg.evaluate("document.querySelector('#dci-overlay [data-act=%s]').click()" % act)
        H.wait_for(pg, "!!document.querySelector('#dci-overlay [data-act=%s]')" % want, 10)
        H.settle(pg, 300)

    def act_on(pg):
        out = {'a0': [pg.evaluate(REC), pg.evaluate(OFFER)]}
        click(pg, 'unk-off', 'unk-on')
        out['a1'] = [pg.evaluate(REC), pg.evaluate(KEY)]
        repeat(pg, 2)
        out['b'] = [pg.evaluate(REC), pg.evaluate(OFFER),
                    pg.evaluate("[...document.querySelectorAll('#dci-log li')].filter(li => /taken off the .*\\[unknown\\].* again/.test(li.textContent)).length")]
        click(pg, 'unk-on', 'unk-off')
        out['c0'] = pg.evaluate(KEY)
        repeat(pg, 3)
        out['c'] = [pg.evaluate(REC), pg.evaluate(OFFER)]
        click(pg, 'unk-off', 'unk-on')
        repeat(pg, 4, fresh=True)
        out['d0'] = [pg.evaluate(KEY), pg.evaluate(REC), pg.evaluate(OFFER)]
        click(pg, 'unk-off', 'unk-on')
        H.src_menu(pg, 'forget-open')
        pg.click('[data-act=forget-do]')
        H.settle(pg, 800)
        out['d'] = pg.evaluate(KEY)
        return out

    def act_off(pg):
        click(pg, 'unk-off', 'unk-on')
        repeat(pg, 2)
        return {'e': [pg.evaluate(REC), pg.evaluate(OFFER), pg.evaluate(KEY)]}
    results = []
    with sync_playwright() as p:
        on = bc3222(p, 'https://unkkeep.bandcamp.com/album/testalbum', 'Recorded by Jane Roe', titles=titles, extra=extra, act=act_on)
        a = on['act']
        print('A)', a['a0'], a['a1'])
        results.append(a['a0'] == [['1,2,3,4'], ['unk-off']] and a['a1'] == [['1,2,3'], 1])
        print('B)', a['b'])
        results.append(a['b'][0] == ['1,2,3'] and a['b'][1] == ['unk-on'] and a['b'][2] >= 1)
        print('C)', a['c0'], a['c'])
        results.append(a['c0'] == 0 and a['c'] == [['1,2,3,4'], ['unk-off']])
        print('D)', a['d0'], a['d'])
        results.append(a['d0'] == [0, ['1,2,3,4'], ['unk-off']] and a['d'] == 0)
        off = bc3222(p, 'https://unkkeep.bandcamp.com/album/testalbum', 'Recorded by Jane Roe', titles=titles, extra=extra, act=act_off, off=['S929'])
        print('E)', off['act'])
        results.append(off['act']['e'] == [['1,2,3'], ['unk-off'], 0])
        print('Fehler:', on['errs'], off['errs'])
        results.append(not on['errs'] and not off['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_linkonly3331():
    """Credits Importer 3.331.0 (collected item F-LINKONLY, step 1; rule S933; S604, S729): "＋ Add a source" in the mode "Only link".
    Bandcamp imported (Jane Roe, Max Mold, Ann Lee, Bob Ray; "Recorded at Test Studio") – none of them linked by its name alone; Discogs added "only
    to link": Jane Roe (her Discogs artist linked in MusicBrainz), "Maximilian Mold" credited "Max Mold" (ANV), "Anna Lee" (MusicBrainz's alias "Ann
    Lee"), Bob Ray (not in MusicBrainz), the studio (a place), a label "Max Mold" (its Discogs label MusicBrainz's label).
    A) The bar of "＋ Add a source": "Compare | Only link" – compare pressed (as before).
    B) Only link: one line per name with a link – Jane Roe, Maximilian Mold (→ the entry "Max Mold"), Anna Lee (→ "Ann Lee", by the alias), Test Studio
       sure; Bob Ray not in MusicBrainz; the label "Max Mold" without an entry of its kind (the person Max Mold not taken for it). Nothing of the
       roles taken (no row of Discogs), no comparison.
    C) "Link all sure ones": the four entries linked to MusicBrainz's entries (the studio a place) – each in the log.
    D) "↶ Undo the links": as before.
    E) S933 off: no mode, Discogs compared as before.
    F) Jane Roe linked to that entry already, Ann Lee to another one: "linked already" and "linked to another entry – left as it is"; "Link all sure
       ones" links the two others, Ann Lee keeps her entry."""
    titles = ['Song One', 'Song Two', 'Song Three', 'Song Four']
    credits = 'Jane Roe – drums\nMax Mold – bass\nAnn Lee – piano\nBob Ray – guitar\nRecorded at Test Studio'
    gid = {k: H.uid('77777777', k) for k in (1, 2, 3, 4, 5)}
    H.ARTISTS[7101] = (gid[1], 'Jane Roe')
    H.ARTISTS[7102] = (gid[2], 'Maximilian Mold')
    H.ARTISTS[7103] = (gid[3], 'Anna Lee')
    H.COMPANIES[1101] = ('place', gid[4], 'Test Studio')
    H.COMPANIES[1102] = ('label', gid[5], 'Max Mold')
    H.ALIASES[gid[3]] = ['Ann Lee']
    ex = lambda name, role, i, anv='': {'name': name, 'anv': anv, 'role': role, 'tracks': '', 'id': i, 'join': ''}  # noqa: E731

    def dg():
        return {'id': H.DISCOGS_ID, 'title': 'Testalbum', 'country': 'US', 'year': 2026, 'notes': '',
                'artists': [{'name': 'Test Band', 'id': 2999, 'anv': '', 'role': '', 'join': ''}], 'genres': [], 'styles': [], 'labels': [],
                'companies': [{'name': 'Test Studio', 'entity_type_name': 'Recorded At', 'id': 1101, 'catno': ''},
                              {'name': 'Max Mold', 'entity_type_name': 'Phonographic Copyright (p)', 'id': 1102, 'catno': ''}],
                'extraartists': [ex('Jane Roe', 'Drums', 7101), ex('Maximilian Mold', 'Bass', 7102, 'Max Mold'), ex('Anna Lee', 'Piano', 7103),
                                 ex('Bob Ray', 'Guitar', 7104), ex('Jane Roe', 'Tambourine', 7101)],
                'tracklist': [{'position': str(i + 1), 'title': t, 'type_': 'track', 'duration': '3:00', 'extraartists': []} for i, t in enumerate(titles)]}
    ENT = "Object.fromEntries([...window.__S.artists.values()].filter(a => window.__S.rows.some(r => r.artistKey === a.key)).map(a => [a.name, [a.mbid || '', a.status, a.entityType || '']]))"
    LINES = "[...document.querySelectorAll('[data-el=link-item]')].map(li => [li.dataset.name, li.dataset.state, li.textContent.replace(/\\s+/g, ' ').trim()])"
    ROWS = "window.__S.rows.filter(r => r.level !== 'skip').length"

    def load(pg, mode):
        H.open_supp(pg)
        out = {'mode': pg.evaluate("[...document.querySelectorAll('[data-el=supp-mode] [data-act=supp-mode]')].map(b => [b.dataset.mode, b.getAttribute('aria-pressed')])")}
        if mode == 'link':
            pg.click('[data-act=supp-mode][data-mode=link]')
            H.settle(pg, 200)
            out['mode2'] = pg.evaluate("[...document.querySelectorAll('[data-el=supp-mode] [data-act=supp-mode]')].map(b => [b.dataset.mode, b.getAttribute('aria-pressed')])")
        pg.fill('[data-f=supp-url]', f'https://www.discogs.com/release/{H.DISCOGS_ID}')
        pg.click('[data-act=supp-url]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Only link – Discogs|Added source: Discogs/.test(li.textContent))", 90)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        return out

    def act_on(pg):
        out = {'before': pg.evaluate(ENT), 'rows0': pg.evaluate(ROWS)}
        out.update(load(pg, 'link'))
        out['lines'] = pg.evaluate(LINES)
        out['items'] = pg.evaluate("(window.__S.supp.items || []).length")
        out['rows1'] = pg.evaluate(ROWS)
        out['allBtn'] = pg.evaluate("(() => { const b = document.querySelector('[data-act=link-all]'); return b ? [b.textContent.trim(), b.disabled] : null; })()")
        pg.click('[data-act=link-all]')
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        out['after'] = pg.evaluate(ENT)
        out['log'] = pg.evaluate("[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9)).filter(t => /Linked by its Discogs link/.test(t))")
        out['lines2'] = pg.evaluate(LINES)
        out['rows2'] = pg.evaluate(ROWS)
        pg.click('[data-act=link-undo]')
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        out['undone'] = pg.evaluate(ENT)
        return out

    def act_pre(pg):
        pg.evaluate("([g1]) => { const S = window.__S; for (const a of S.artists.values()) { if (a.name === 'Jane Roe') Object.assign(a, { mbid: g1, mbName: 'Jane Roe', status: 'linked' });"
                    " if (a.name === 'Ann Lee') Object.assign(a, { mbid: '99999999-0000-4000-8000-000000000009', mbName: 'Ann Lee (painter)', status: 'linked' }); } }", [gid[1]])
        load(pg, 'link')
        out = {'lines': pg.evaluate(LINES), 'allBtn': pg.evaluate("(() => { const b = document.querySelector('[data-act=link-all]'); return b ? b.textContent.trim() : null; })()")}
        pg.click('[data-act=link-all]')
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        out['after'] = pg.evaluate(ENT)
        return out

    def act_off(pg):
        out = load(pg, 'compare')
        out['items'] = pg.evaluate("(window.__S.supp.items || []).length")
        out['lines'] = pg.evaluate(LINES)
        return out
    results = []
    orig = H.discogs_release
    H.discogs_release = dg
    try:
        with sync_playwright() as p:
            on = bc3222(p, 'https://linkonly.bandcamp.com/album/testalbum', credits, titles=titles, act=act_on)
            a = on['act']
            print('A)', a['mode'], a.get('mode2'))
            results.append(a['mode'] == [['compare', 'true'], ['link', 'false']] and a.get('mode2') == [['compare', 'false'], ['link', 'true']])
            st = {x[0]: x[1] for x in a['lines']}
            print('B)', a['before'], '\n  ', a['lines'], a['items'], a['rows0'], a['rows1'], a['allBtn'])
            results.append(st == {'Jane Roe': 'sure', 'Maximilian Mold': 'sure', 'Anna Lee': 'sure', 'Bob Ray': 'none', 'Test Studio': 'sure', 'Max Mold': 'noEntry'}
                           and not any(v[0] for k, v in a['before'].items() if k in ('Jane Roe', 'Max Mold', 'Ann Lee', 'Test Studio'))
                           and a['items'] == 0 and a['rows0'] == a['rows1'] and a['allBtn'] == ['Link all sure ones (4)', False]
                           and any('Max Mold' in x[2] for x in a['lines'] if x[0] == 'Maximilian Mold') and any('Ann Lee' in x[2] for x in a['lines'] if x[0] == 'Anna Lee'))
            print('C)', a['after'], a['log'], a['rows2'])
            results.append(a['after'].get('Jane Roe', [''])[0] == gid[1] and a['after'].get('Max Mold', [''])[0] == gid[2] and a['after'].get('Ann Lee', [''])[0] == gid[3]
                           and a['after'].get('Test Studio', ['', '', ''])[0] == gid[4] and a['after'].get('Test Studio', ['', '', ''])[2] == 'place'
                           and not a['after'].get('Bob Ray', [''])[0] and len(a['log']) == 4 and a['rows2'] == a['rows0']
                           and all(x[1] == 'linked' for x in a['lines2'] if x[0] in ('Jane Roe', 'Maximilian Mold', 'Anna Lee', 'Test Studio')))
            print('D)', a['undone'])
            results.append({k: v[0] for k, v in a['undone'].items()} == {k: v[0] for k, v in a['before'].items()})
            f = bc3222(p, 'https://linkonly.bandcamp.com/album/testalbum', credits, titles=titles, act=act_pre)['act']
            stf = {x[0]: x[1] for x in f['lines']}
            print('F)', f['lines'], f['allBtn'], f['after'])
            results.append(stf.get('Jane Roe') == 'already' and stf.get('Anna Lee') == 'differ' and f['allBtn'] == 'Link all sure ones (2)'
                           and any('Ann Lee → Ann Lee (painter)' in x[2] for x in f['lines'] if x[0] == 'Anna Lee')
                           and f['after'].get('Ann Lee', [''])[0] == '99999999-0000-4000-8000-000000000009' and f['after'].get('Max Mold', [''])[0] == gid[2])
            off = bc3222(p, 'https://linkonly.bandcamp.com/album/testalbum', credits, titles=titles, act=act_off, off=['S933'])
            print('E)', off['act'])
            results.append(off['act']['mode'] == [] and off['act']['items'] > 0 and not off['act']['lines'])
            print('Fehler:', on['errs'], off['errs'])
            results.append(not on['errs'] and not off['errs'])
    finally:
        H.discogs_release = orig
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_linkstages3332():
    """Credits Importer 3.332.0 (collected item F-LINKONLY, step 2; rule S934; S933, S889, S242): "Only link" for the names without a sure link.
    Bandcamp imported (Jane Roe, Max Mold, Ann Lee, Bob Ray, Cy Twin – suggestions of their names only), Discogs added "only to link" (its artists
    not in MusicBrainz by their links):
    A) Jane Roe – two entries of the name in MusicBrainz, one of them on another release of the release group: sure (stage 2), "by what surrounds it".
    B) Max Mold – the only one of the name, from the release's country (stage 4); Ann Lee – a member of the release's group (stage 3); Bob Ray –
       MusicBrainz's "Robert Ray" by its alias (stage 5): not sure, each entry offered with what speaks for it; Cy Twin – nothing.
    C) "Link all sure ones": only Jane Roe (the entry of the group's release) – the log says by what; the others stay.
    D) "Link to this one" at Max Mold: linked as chosen; "↶ Undo the links": both as before.
    E) S934 off: the names without a link in MusicBrainz as 3.331.0 ("not in MusicBrainz by this link"), nothing sure."""
    titles = ['Song One', 'Song Two', 'Song Three', 'Song Four']
    credits = 'Jane Roe – drums\nMax Mold – bass\nAnn Lee – piano\nBob Ray – guitar\nCy Twin – saxophone'
    g = {k: H.uid('76666666', k) for k in range(1, 9)}
    band, other_rel = g[8], H.uid('75555555', 1)
    H.MB_SEARCH.setdefault('artist', []).extend([
        {'id': g[1], 'name': 'Jane Roe', 'disambiguation': 'drummer', 'score': 100}, {'id': g[2], 'name': 'Jane Roe', 'disambiguation': 'painter', 'score': 100},
        {'id': g[3], 'name': 'Max Mold', 'disambiguation': '', 'score': 100},
        {'id': g[5], 'name': 'Robert Ray', 'disambiguation': '', 'score': 90, 'aliases': [{'name': 'Bob Ray'}]}])
    H.ARTIST_RELEASES[g[1]] = [other_rel]
    H.GROUP_RELEASES[other_rel] = {'id': other_rel, 'title': 'Testalbum (Deluxe)'}
    H.ARTIST_INFO[g[3]] = {'country': 'XE'}
    H.ARTIST_INFO[band] = {'type': 'Group'}
    H.ARTIST_RELS[band] = [('member of band', 'backward', g[4], 'Ann Lee')]
    H.ARTIST_RELS[g[4]] = [('member of band', 'forward', band, 'Test Band')]
    H.RELEASE_AC[:] = [(band, 'Test Band', 'Test Band', '', 'Group')]
    ws0 = H.ws_release

    def ws(full=False):
        d = ws0(full)
        d['country'] = 'XE'
        return d
    ex = lambda name, role, i: {'name': name, 'anv': '', 'role': role, 'tracks': '', 'id': i, 'join': ''}  # noqa: E731

    def dg():
        return {'id': H.DISCOGS_ID, 'title': 'Testalbum', 'country': 'US', 'year': 2026, 'notes': '',
                'artists': [{'name': 'Test Band', 'id': 2999, 'anv': '', 'role': '', 'join': ''}], 'genres': [], 'styles': [], 'labels': [], 'companies': [],
                'extraartists': [ex('Jane Roe', 'Drums', 7201), ex('Max Mold', 'Bass', 7202), ex('Ann Lee', 'Piano', 7203), ex('Bob Ray', 'Guitar', 7204), ex('Cy Twin', 'Saxophone', 7205)],
                'tracklist': [{'position': str(i + 1), 'title': t, 'type_': 'track', 'duration': '3:00', 'extraartists': []} for i, t in enumerate(titles)]}
    ENT = "Object.fromEntries([...window.__S.artists.values()].filter(a => window.__S.rows.some(r => r.artistKey === a.key)).map(a => [a.name, a.mbid || '']))"
    LINES = ("[...document.querySelectorAll('[data-el=link-item]')].map(li => [li.dataset.name, li.dataset.state, li.querySelector('[data-el=link-st]').textContent.replace(/\\s+/g, ' ').trim(),"
             " [...li.querySelectorAll('[data-el=link-cand]')].map(c => [c.dataset.mbid, c.querySelector('[data-el=link-ev]').textContent.trim()])])")

    def load(pg):
        H.open_supp(pg)
        if pg.query_selector('[data-act=supp-mode][data-mode=link]'):
            pg.click('[data-act=supp-mode][data-mode=link]')
            H.settle(pg, 200)
        pg.fill('[data-f=supp-url]', f'https://www.discogs.com/release/{H.DISCOGS_ID}')
        pg.click('[data-act=supp-url]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Only link – Discogs/.test(li.textContent))", 120)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)

    def act_on(pg):
        out = {'before': pg.evaluate(ENT)}
        load(pg)
        out['lines'] = pg.evaluate(LINES)
        pg.click('[data-act=link-all]')
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        out['after'] = pg.evaluate(ENT)
        out['log'] = pg.evaluate("[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9)).filter(t => /\\(S934\\)/.test(t))")
        pg.click(f'[data-act=link-cand][data-mbid="{g[3]}"]')
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        out['picked'] = pg.evaluate(ENT)
        out['log2'] = pg.evaluate("[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9)).filter(t => /Linked as chosen/.test(t))")
        pg.click('[data-act=link-undo]')
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        out['undone'] = pg.evaluate(ENT)
        return out

    def act_off(pg):
        load(pg)
        return {'lines': pg.evaluate(LINES)}
    results = []
    orig = H.discogs_release
    H.discogs_release, H.ws_release = dg, ws
    try:
        with sync_playwright() as p:
            on = bc3222(p, 'https://linkstages.bandcamp.com/album/testalbum', credits, titles=titles, act=act_on)
            a = on['act']
            st = {x[0]: x for x in a['lines']}
            print('A)', a['before'], '\n  ', st.get('Jane Roe'))
            results.append(st.get('Jane Roe', [0, ''])[1] == 'sure' and 'on another release of the group' in st['Jane Roe'][2] and not any(a['before'].values()))
            print('B)', st.get('Max Mold'), st.get('Ann Lee'), st.get('Bob Ray'), st.get('Cy Twin'))
            ev = lambda n: {m: e for m, e in st.get(n, [0, 0, 0, []])[3]}  # noqa: E731
            results.append(st.get('Max Mold', [0, ''])[1] == 'unsure' and 'the only one of the name' in ev('Max Mold').get(g[3], '') and 'from the release’s country' in ev('Max Mold').get(g[3], '')
                           and st.get('Ann Lee', [0, ''])[1] == 'unsure' and 'a member of the release’s group' in ev('Ann Lee').get(g[4], '')
                           and st.get('Bob Ray', [0, ''])[1] == 'unsure' and 'written “Robert Ray”' in ev('Bob Ray').get(g[5], '')
                           and st.get('Cy Twin', [0, ''])[1] in ('none', 'noLink'))
            print('C)', a['after'], a['log'])
            results.append(a['after'].get('Jane Roe') == g[1] and not a['after'].get('Max Mold') and not a['after'].get('Ann Lee')
                           and any('Linked by what surrounds it (on another release of the group): Jane Roe → Jane Roe' in x for x in a['log']))
            print('D)', a['picked'], a['log2'], a['undone'])
            results.append(a['picked'].get('Max Mold') == g[3] and len(a['log2']) == 1 and not any(a['undone'].values()))
            off = bc3222(p, 'https://linkstages.bandcamp.com/album/testalbum', credits, titles=titles, act=act_off, off=['S934'])
            sto = {x[0]: x[1] for x in off['act']['lines']}
            print('E)', sto)
            results.append(sto and all(v == 'none' for v in sto.values()))
            print('Fehler:', on['errs'], off['errs'])
            results.append(not on['errs'] and not off['errs'])
    finally:
        H.discogs_release, H.ws_release = orig, ws0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_linkshort3333():
    """Credits Importer 3.333.0 (collected item F-LINKONLY, step 3; rule S935; S933, S934, S326): the list of "Only link" short, a line of differences
    per name, the full comparison from there. Bandcamp imported, Discogs added "only to link" (as linkonly3331; Discogs has Jane Roe on the tambourine
    too).
    A) A line a name for those to link: "Jane Roe → Jane Roe (Discogs link)" with "Link"; Maximilian Mold "as Max Mold"; the names not sure below them;
       Bob Ray and the label "Max Mold" folded ("2 more without an entry to link").
    B) Under Jane Roe one line: "Discogs: also Tambourine" (her drums are there) – no line under the others.
    C) "Link all sure ones": the lines marked ✓.
    D) "Full comparison →": the comparison of "Compare" – Jane Roe's tambourine a new role in its table; the links stay.
    E) S935 off: the list of 3.332.0."""
    titles = ['Song One', 'Song Two', 'Song Three', 'Song Four']
    credits = 'Jane Roe – drums\nMax Mold – bass\nAnn Lee – piano\nBob Ray – guitar\nRecorded at Test Studio'
    gid = {k: H.uid('74444444', k) for k in (1, 2, 3, 4, 5)}
    H.ARTISTS[7101] = (gid[1], 'Jane Roe')
    H.ARTISTS[7102] = (gid[2], 'Maximilian Mold')
    H.ARTISTS[7103] = (gid[3], 'Anna Lee')
    H.COMPANIES[1101] = ('place', gid[4], 'Test Studio')
    H.COMPANIES[1102] = ('label', gid[5], 'Max Mold')
    H.ALIASES[gid[3]] = ['Ann Lee']
    ex = lambda name, role, i, anv='': {'name': name, 'anv': anv, 'role': role, 'tracks': '', 'id': i, 'join': ''}  # noqa: E731

    def dg():
        return {'id': H.DISCOGS_ID, 'title': 'Testalbum', 'country': 'US', 'year': 2026, 'notes': '',
                'artists': [{'name': 'Test Band', 'id': 2999, 'anv': '', 'role': '', 'join': ''}], 'genres': [], 'styles': [], 'labels': [],
                'companies': [{'name': 'Test Studio', 'entity_type_name': 'Recorded At', 'id': 1101, 'catno': ''},
                              {'name': 'Max Mold', 'entity_type_name': 'Phonographic Copyright (p)', 'id': 1102, 'catno': ''}],
                'extraartists': [ex('Jane Roe', 'Drums', 7101), ex('Maximilian Mold', 'Bass', 7102, 'Max Mold'), ex('Anna Lee', 'Piano', 7103),
                                 ex('Bob Ray', 'Guitar', 7104), ex('Jane Roe', 'Tambourine', 7101)],
                'tracklist': [{'position': str(i + 1), 'title': t, 'type_': 'track', 'duration': '3:00', 'extraartists': []} for i, t in enumerate(titles)]}
    SHORT = "[...document.querySelectorAll('[data-el=link-sure] [data-el=link-item]')].map(li => [li.dataset.name, li.dataset.state, li.textContent.replace(/\\s+/g, ' ').trim()])"

    def load(pg):
        H.open_supp(pg)
        pg.click('[data-act=supp-mode][data-mode=link]')
        H.settle(pg, 200)
        pg.fill('[data-f=supp-url]', f'https://www.discogs.com/release/{H.DISCOGS_ID}')
        pg.click('[data-act=supp-url]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Only link – Discogs/.test(li.textContent))", 120)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)

    def act_on(pg):
        load(pg)
        out = {'short': pg.evaluate(SHORT),
               'rest': pg.evaluate("(() => { const d = document.querySelector('[data-el=link-rest] summary'); return d ? d.textContent.trim() : null; })()"),
               'restNames': pg.evaluate("[...document.querySelectorAll('[data-el=link-rest] [data-el=link-item]')].map(li => li.dataset.name)"),
               'diffs': pg.evaluate("[...document.querySelectorAll('[data-el=link-diff]')].map(d => [d.closest('[data-el=link-item]').dataset.name, d.textContent.replace(/\\s+/g, ' ').trim()])")}
        pg.click('[data-act=link-all]')
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        out['ok'] = pg.evaluate("[...document.querySelectorAll('[data-el=link-sure] [data-el=link-item]')].map(li => [li.dataset.name, !!li.querySelector('.dci-link-ok')])")
        pg.click('[data-el=link-diff] [data-act=link-compare]')
        H.wait_for(pg, "!!document.querySelector('[data-el=supp] .dci-supp-table')", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        out['table'] = pg.evaluate("[...document.querySelectorAll('[data-el=supp] .dci-supp-row')].map(tr => tr.innerText.replace(/\\s+/g, ' ').trim()).filter(t => /Jane Roe/.test(t))")
        out['linked'] = pg.evaluate("[...window.__S.artists.values()].filter(a => a.name === 'Jane Roe').map(a => a.mbid)")
        return out

    def act_off(pg):
        load(pg)
        return {'list': pg.evaluate("document.querySelectorAll('[data-el=link-list] [data-el=link-item]').length"), 'short': pg.evaluate(SHORT)}
    results = []
    orig = H.discogs_release
    H.discogs_release = dg
    try:
        with sync_playwright() as p:
            on = bc3222(p, 'https://linkshort.bandcamp.com/album/testalbum', credits, titles=titles, act=act_on)
            a = on['act']
            sh = {x[0]: x for x in a['short']}
            print('A)', a['short'], a['rest'], a['restNames'])
            results.append(set(sh) == {'Jane Roe', 'Maximilian Mold', 'Anna Lee', 'Test Studio'} and 'Jane Roe → Jane Roe (Discogs link) Link' in sh['Jane Roe'][2]
                           and 'as Max Mold' in sh['Maximilian Mold'][2] and a['rest'] == '2 more without an entry to link' and sorted(a['restNames']) == ['Bob Ray', 'Max Mold'])
            print('B)', a['diffs'])
            results.append(len(a['diffs']) == 1 and a['diffs'][0][0] == 'Jane Roe' and a['diffs'][0][1].startswith('Discogs: also Tambourine'))
            print('C)', a['ok'])
            results.append(a['ok'] and all(x[1] for x in a['ok']))
            print('D)', a['table'], a['linked'])
            results.append(any('Tambourine' in t or 'tambourine' in t for t in a['table']) and a['linked'] == [gid[1]])
            off = bc3222(p, 'https://linkshort.bandcamp.com/album/testalbum', credits, titles=titles, act=act_off, off=['S935'])
            print('E)', off['act'])
            results.append(off['act']['list'] == 6 and not off['act']['short'])
            print('Fehler:', on['errs'], off['errs'])
            results.append(not on['errs'] and not off['errs'])
    finally:
        H.discogs_release = orig
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


WP3335_COLS = """(() => { const out = {};
  document.querySelectorAll('.dci-matrix th[data-colhead]').forEach((th) => {
    const name = ((th.querySelector('.dci-mx-colname .dci-mblink, .dci-mx-colname strong') || {}).textContent || '').replace(/^MB/, '').trim();
    out[name] = [...document.querySelectorAll(`.dci-mx-cell[data-col="${th.dataset.colhead}"]`)].filter(c => c.classList.contains('dci-mx-on'))
      .map(c => Number(c.closest('tr').dataset.work) + 1);
  }); return out; })()"""
WP3335_ENTS = """(() => Object.fromEntries([...window.__S.artists.values()].filter(a => a.company).map(a => [a.name, {
  status: a.status, mb: a.mbName || '', via: (a.viaWriterPub || {}).names || '',
  said: /personal publisher of/.test(([...document.querySelectorAll('section.dci-group')].find(g => g.querySelector('.dci-gname strong').textContent.trim() === a.name) || {}).textContent || ''),
  sugg: (a.nameHits || []).map(h => h.name) }])))()"""


def case_writerpub3335():
    """Credits Importer 3.335.0 (collected items F-WRITERPUBLINK, F-PUBHANDRESET; rule S937; S925, S142, S014, T044) – Bandcamp, its credits "All
    compositions by Ann Field, Bo Lund (Lund, BMI), Cy Moor (Moorland Music BMI) and Di Hart (Hartsong, BMI)"; the four writers linked (the release's
    artists); in MusicBrainz Bo Lund's personal publisher "Lund Music", Cy Moor's "Moorland Music".
    A) Lund – Lund Music (the same name without "Music"), Moorland Music linked by themselves, "personal publisher of …" at the entry; Hartsong (none in
       MusicBrainz) as before. Each publisher in the works matrix on the works of its writer – also Hartsong, not linked (until 3.334.0 none: the
       evidence's own reset of a publisher without a link was taken for a change by hand, its cells locked).
    B) Hartsong linked by hand afterwards (an MBID): still on the works of Di Hart (until 3.334.0 still none); a cell of Lund Music switched off by hand
       stays off.
    C) Bo Lund without the relationship in MusicBrainz, a label "Lund Music" there: not linked – a suggestion (similar).
    D) "Create label …" of Hartsong: the type Publisher (7) and the comment "publisher for Di Hart"; not of a place.
    E) An import stored with marks "by hand" that are not (3.329.0 – 3.334.0): after "↻ Repeat import" (keeping the changes) the cells follow the writer
       again; a cell switched off by hand stays off.
    F) S937 off: nothing linked by itself – the cells of the publishers still follow their writers (the reset fixed, no rule)."""
    import urllib.parse as up
    W = {'Ann Field': H.uid('dddddddd', 341), 'Bo Lund': H.uid('dddddddd', 342), 'Cy Moor': H.uid('dddddddd', 343), 'Di Hart': H.uid('dddddddd', 344)}
    LUND, MOOR, HART = H.uid('eeeeeeee', 341), H.uid('eeeeeeee', 342), H.uid('eeeeeeee', 343)
    credits = 'All compositions by Ann Field, Bo Lund (Lund, BMI), Cy Moor (Moorland Music BMI) and Di Hart (Hartsong, BMI)\nRecorded at Oak Room, 2025'
    arts0, comp0, pp0, ac0 = dict(H.ARTISTS), dict(H.COMPANIES), list(H.PERSONAL_PUBLISHERS), list(H.RELEASE_AC)
    for k, (n, g) in enumerate(W.items()):
        H.ARTISTS[9341 + k] = (g, n)
    H.RELEASE_AC[:] = [(g, n, n, ', ' if k < 3 else '') for k, (n, g) in enumerate(W.items())]
    H.COMPANIES[9341] = ('label', LUND, 'Lund Music')
    H.COMPANIES[9342] = ('label', MOOR, 'Moorland Music')
    H.COMPANIES[9343] = ('label', HART, 'Hartsong')

    def pps(with_lund=True):
        H.PERSONAL_PUBLISHERS[:] = pp0 + ([{'label': LUND, 'lname': 'Lund Music', 'artist': W['Bo Lund'], 'name': 'Bo Lund'}] if with_lund else []) + [
            {'label': MOOR, 'lname': 'Moorland Music', 'artist': W['Cy Moor'], 'name': 'Cy Moor'}]
    sec = lambda n: f"[...document.querySelectorAll('section.dci-group')].find(g => g.querySelector('.dci-gname strong').textContent.trim() === {n!r})"
    colkey = lambda pg, n: pg.evaluate(f"(([...document.querySelectorAll('.dci-matrix th[data-colhead]')].find(th => th.textContent.includes({n!r})) || {{}}).dataset || {{}}).colhead || ''")
    results = []
    H.PHRASE_IN_NAME = True
    try:
        # A, B, D, E
        pps()

        def act(pg):
            o = {'cols': pg.evaluate(WP3335_COLS), 'ents': pg.evaluate(WP3335_ENTS)}
            # D) "Create label …" of Hartsong
            pg.evaluate(f"(() => {{ const g = {sec('Hartsong')}; const b = g && g.querySelector('[data-act=company-create][data-et=label]'); if (b) b.click(); }})()")
            H.wait_for(pg, "!!document.querySelector('[data-el=sub-frame]')", 10)
            o['url'] = dict(up.parse_qsl(up.urlparse(pg.evaluate("document.querySelector('[data-el=sub-frame]').src")).query))
            o['info'] = pg.evaluate("document.querySelector('[data-el=sub-info]').textContent.replace(/\\s+/g, ' ')")
            close = lambda: (pg.keyboard.press('Escape'), H.settle(pg, 300),
                             pg.evaluate("(() => { const x = document.querySelector('[data-el=sub-close], .dci-sub [data-act=sub-close]'); if (x) x.click(); })()"), H.settle(pg, 300))
            close()
            # (… not of a place)
            pg.evaluate(f"(() => {{ const g = {sec('Oak Room')}; const b = g && g.querySelector('[data-act=company-create][data-et=place]'); if (b) b.click(); }})()")
            H.wait_for(pg, "!!document.querySelector('[data-el=sub-frame]')", 10)
            o['urlPlace'] = dict(up.parse_qsl(up.urlparse(pg.evaluate("document.querySelector('[data-el=sub-frame]').src")).query))
            close()
            # B) Hartsong linked by hand (its MBID), a cell of Lund Music switched off by hand
            pg.evaluate(f"(() => {{ const g = {sec('Hartsong')}; const i = g.querySelector('[data-f=artist-input]'); i.value = {HART!r}; i.dispatchEvent(new Event('input', {{ bubbles: true }})); g.querySelector('[data-act=artist-set]').click(); }})()")
            H.wait_for(pg, f"window.__S && [...window.__S.artists.values()].some(a => a.name === 'Hartsong' && a.mbid === {HART!r})", 15)
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            ck = colkey(pg, 'Lund Music')
            pg.evaluate(f"document.querySelector('.dci-matrix tr[data-work=\"2\"] .dci-mx-cell[data-col=\"{ck}\"] [data-act=mx-cell]').click()")
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            o['colsB'] = pg.evaluate(WP3335_COLS)
            o['entsB'] = pg.evaluate(WP3335_ENTS)
            # E) marks "by hand" that are not (as stored by 3.329.0 – 3.334.0): Moorland Music's row, then the import repeated keeping the changes
            pg.evaluate("(() => { const S = window.__S; const k = [...S.artists.values()].find(a => a.name === 'Moorland Music').key;"
                        " const r = S.rows.find(x => x.artistKey === k && x.level === 'work'); r.ppsHand = new Set(['0', '1', '2']); r.ppsOn = new Set(); r.tracks = new Set(); })()")
            pg.click('#dci-overlay [data-act=repeat-open]')
            H.wait_for(pg, "!!document.querySelector('#dci-overlay [data-act=repeat-do]')", 10)
            o['repeatBtns'] = pg.evaluate("document.querySelector('#dci-overlay [data-act=repeat-do]').textContent.trim()")
            pg.click('#dci-overlay [data-act=repeat-do]')
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            o['colsE'] = pg.evaluate(WP3335_COLS)
            return o
        with sync_playwright() as p:
            o = bc3222(p, 'https://testband.bandcamp.com/album/wp3335', credits, titles=['One', 'Two', 'Three'], act=act)
        a = o['act']
        print('A)', a['ents'], '\n  ', a['cols'])
        results.append(a['ents']['Lund']['status'] == 'linked' and a['ents']['Lund']['mb'] == 'Lund Music' and a['ents']['Lund']['via'] == 'Bo Lund'
                       and a['ents']['Lund']['said'] and a['ents']['Moorland Music']['status'] == 'linked' and a['ents']['Moorland Music']['via'] == 'Cy Moor'
                       and a['ents']['Hartsong']['status'] != 'linked')
        # (track 1 has a work in MusicBrainz already: a publisher without a link is not put on it – the new works 2, 3)
        wr = a['cols'].get('Bo Lund') or []
        results.append(wr == [1, 2, 3] and a['cols'].get('Lund Music') == wr and a['cols'].get('Moorland Music') == a['cols'].get('Cy Moor')
                       and a['cols'].get('Hartsong') == [2, 3])
        print('B)', a['colsB'], {k: v['status'] for k, v in a['entsB'].items()})
        results.append(a['entsB']['Hartsong']['status'] == 'manual' and a['colsB'].get('Hartsong') == [2, 3] and a['colsB'].get('Lund Music') == [1, 2])
        print('D)', {k: v for k, v in a['url'].items() if 'label.' in k}, '|', a['info'][:200])
        print('   Ort:', {k: v for k, v in a['urlPlace'].items() if 'edit_note' not in k})
        results.append(a['url'].get('edit-label.type_id') == '7' and a['url'].get('edit-label.comment') == 'publisher for Di Hart'
                       and 'Publisher' in a['info'] and a['urlPlace'].get('edit-place.name') == 'Oak Room' and not any('type_id' in k or 'comment' in k for k in a['urlPlace']))
        print('E)', a['repeatBtns'], a['colsE'])
        results.append(a['colsE'].get('Moorland Music') == a['cols'].get('Cy Moor') and a['colsE'].get('Lund Music') == [1, 2])
        results.append(not o['errs'])
        # C) Bo Lund without the relationship
        pps(with_lund=False)
        with sync_playwright() as p:
            o = bc3222(p, 'https://testband.bandcamp.com/album/wp3335c', credits, titles=['One', 'Two', 'Three'], act=lambda pg: pg.evaluate(WP3335_ENTS))
        print('C)', o['act']['Lund'])
        results.append(o['act']['Lund']['status'] != 'linked' and 'Lund Music' in o['act']['Lund']['sugg'] and o['act']['Moorland Music']['status'] == 'linked')
        # F) S937 off
        pps()
        with sync_playwright() as p:
            o = bc3222(p, 'https://testband.bandcamp.com/album/wp3335f', credits, titles=['One', 'Two', 'Three'], off=['S937'],
                       act=lambda pg: {'cols': pg.evaluate(WP3335_COLS), 'ents': pg.evaluate(WP3335_ENTS)})
        f = o['act']
        print('F) aus:', {k: v['status'] for k, v in f['ents'].items()}, f['cols'])
        results.append(f['ents']['Lund']['status'] != 'linked' and f['cols'].get('Lund') == [2, 3] and f['cols'].get('Hartsong') == [2, 3])
    finally:
        H.ARTISTS.clear()
        H.ARTISTS.update(arts0)
        H.COMPANIES.clear()
        H.COMPANIES.update(comp0)
        H.PERSONAL_PUBLISHERS[:] = pp0
        H.RELEASE_AC[:] = ac0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


IE3335_INIT = r"""(() => {
  // the searches of MusicBrainz's artists slowed down (3 s): what the dashboard shows meanwhile
  const f = window.fetch;
  window.__artistDone = 0;
  window.fetch = (u, o) => (/\/ws\/2\/artist\?/.test(String(u)) ? new Promise((r) => setTimeout(r, 3000)).then(() => f(u, o)).finally(() => { window.__artistDone += 1; }) : f(u, o));
  // the first moment a person's instrument stands on the release level – and whether entries were still looked up then
  window.__early = null;
  const tick = setInterval(() => {
    const S = window.__S;
    if (!S || !S.rows || window.__early) return;
    const on = S.rows.filter((r) => r.level === 'release' && r.instsPrev).map((r) => (S.artists.get(r.artistKey) || {}).name);
    if (!on.length) return;
    window.__early = { names: [...new Set(on)], searched: window.__artistDone,
      done: [...document.querySelectorAll('#dci-log li')].some((li) => /Import complete/.test(li.textContent)) };
    clearInterval(tick);
  }, 30);
})();"""
IE3335_STATE = """(() => ({ early: window.__early, searches: window.__artistDone, insts: Object.fromEntries([...window.__S.artists.values()].filter(a => !a.company).map(a => [a.name, a.insts || ''])),
  log: [...document.querySelectorAll('#dci-log li')].map(li => li.textContent.trim()).filter(t => /S938|release level|Instruments/.test(t)) }))()"""


def case_instsearly3335():
    """Credits Importer 3.335.0 (collected item F-INSTSEARLY; rule S938; S339, S830, S490, S382, S078) – the quick switch "Instruments → release
    level" (S339) on; Bandcamp "Ann Field - guitar, piano, vocals" / "Bo Lund - drums, percussion" / "Cy Moor - saxophone, flute" / "Di Hart - bass";
    the searches of MusicBrainz slowed down; Cy Moor linked (the release's artists) – in MusicBrainz the artist of track 2 is him, as "Cyrus Moor".
    A) Ann Field and Cy Moor on the release level while the entries are still looked up (until 3.334.0 only at the end of the import); Bo Lund (drums and
       percussion, S490) and Di Hart (one instrument) stay.
    B) After the lookups Cy Moor is the artist of track 2 only (S078): his instruments back on track 2 (S382), said in the log; Ann Field still on the release.
    C) "＋ Add a source" → a text "Di Hart - bass, cello" taken: Di Hart has two instruments now – on the release level by itself (as the settings say).
    D) "↻ Repeat import" (keeping the changes): no early step – the import stored comes back first, as until 3.334.0.
    E) S938 off: on the release only at the end of the import (none while entries are looked up); the same end."""
    W = {'Ann Field': H.uid('dddddddd', 351), 'Bo Lund': H.uid('dddddddd', 352), 'Cy Moor': H.uid('dddddddd', 353), 'Di Hart': H.uid('dddddddd', 354)}
    credits = 'Ann Field - guitar, piano, vocals\nBo Lund - drums, percussion\nCy Moor - saxophone, flute\nDi Hart - bass'
    for k, (n, g) in enumerate(W.items()):
        H.ARTISTS[9351 + k] = (g, n)
    H.RELEASE_AC[:] = [(W['Cy Moor'], 'Cy Moor', 'Cy Moor', '')]
    H.TRACK_AC[1] = [(W['Cy Moor'], 'Cyrus Moor')]
    H.attr(9601, 'cello', 14, 14)
    results = []

    def act(pg):
        o = pg.evaluate(IE3335_STATE)
        H.open_supp(pg)
        pg.click('[data-act=supp-text]')
        H.settle(pg, 300)
        pg.fill('[data-f=text-src]', 'Di Hart - bass, cello')
        pg.click('[data-act=supp-text-load]')
        H.wait_for(pg, "!!(window.__S.supp && window.__S.supp.items && window.__S.supp.items.length)", 30)
        H.settle(pg, 800)
        pg.evaluate("window.__S.supp.items.forEach(x => { x.sel = x.kind !== 'unrec' && x.kind !== 'spell'; })")
        pg.evaluate("document.querySelector('[data-act=supp-apply]').click()")
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        o['afterSupp'] = pg.evaluate(IE3335_STATE)['insts']
        n0 = len(o['log'])
        pg.click('#dci-overlay [data-act=repeat-open]')
        H.wait_for(pg, "!!document.querySelector('#dci-overlay [data-act=repeat-do]')", 10)
        pg.click('#dci-overlay [data-act=repeat-do]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        rep = pg.evaluate(IE3335_STATE)
        o['repeat'] = {'insts': rep['insts'], 'earlyLines': [t for t in rep['log'] if 'as soon as the source was read' in t]}
        return o
    with sync_playwright() as p:
        on = bc3222(p, 'https://testband.bandcamp.com/album/ie3335', credits, titles=['One', 'Two', 'Three'], off=['+S339'], init=IE3335_INIT, act=act)
        off = bc3222(p, 'https://testband.bandcamp.com/album/ie3335b', credits, titles=['One', 'Two', 'Three'], off=['+S339', 'S938'], init=IE3335_INIT,
                     act=lambda pg: pg.evaluate(IE3335_STATE))
    a = on['act']
    print('A)', a['early'], '\n   ', a['insts'])
    results.append(bool(a['early']) and a['early']['searched'] == 0 and a['searches'] > 0 and not a['early']['done'] and set(a['early']['names']) == {'Ann Field', 'Cy Moor'})
    print('B)', a['log'])
    results.append(a['insts'].get('Ann Field') == 'release' and a['insts'].get('Cy Moor') != 'release' and a['insts'].get('Bo Lund') != 'release'
                   and a['insts'].get('Di Hart') != 'release' and any('Cy Moor' in t and 'back on their tracks' in t for t in a['log']))
    print('C)', a['afterSupp'])
    results.append(a['afterSupp'].get('Di Hart') == 'release' and a['afterSupp'].get('Ann Field') == 'release')
    print('D)', a['repeat'])
    results.append(len(a['repeat']['earlyLines']) == 1 and a['repeat']['insts'].get('Ann Field') == 'release')
    e = off['act']
    print('E) aus:', e['early'], e['insts'])
    results.append(bool(e['early']) and e['early']['searched'] == e['searches'] and e['searches'] > 0 and e['insts'] == a['insts'] and not on['errs'] and not off['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


NL3335_ROWS = """(() => window.__S.rows.filter(r => r.level !== 'skip' && !r.company).map(r => [(window.__S.artists.get(r.artistKey) || {}).name, r.raw, r.primaryText || '',
  r.abbrAsk ? r.abbrAsk.options.join('/') : '', ((document.querySelector(`tr[data-row="${r.id}"] [data-el=abbr-ask]`) || document.querySelector('[data-el=abbr-ask]') || {}).textContent || '').replace(/\\s+/g, ' ').trim()]))()"""


def case_nlwords3335():
    """Credits Importer 3.335.0 (collected item F-NLWORDS; rule S939; T034, S025, S634, S678, S166) – a Bandcamp text, one line each time.
    A) "Jane Roe – gaita" (Spanish bagpipes, Portuguese harmonica): asked at the row, the languages named ("Spanish: bagpipes · Portuguese: harmonica");
       the answer harmonica taken (until 3.334.0 bagpipes without a word).
    B) "Jane Roe – gaita, bajo" (bajo: Spanish) – bagpipes; "Jane Roe – gaita, baixo" (Portuguese) – harmonica; no question.
    C) Neighbours, as before: "Jan Smit – slagwerk", "Eva Berg – trummor", "Ola Nowak – perkusja" alone in a line – percussion, drums, drums.
    D) S939 off: "gaita" bagpipes, no question (as until 3.334.0)."""
    H.attr(9602, 'bagpipes', 14, 14)
    H.attr(9603, 'harmonica', 14, 14)
    results = []

    def pick(pg):
        rows = pg.evaluate(NL3335_ROWS)
        btn = pg.evaluate("(() => { const b = [...document.querySelectorAll('[data-el=abbr-ask] [data-act=instr-pick]')].find(x => x.dataset.instr === 'harmonica'); if (b) { b.click(); return true; } return false; })()")
        H.wait_still(pg, "document.body.innerHTML", 10, 300)
        return {'rows': rows, 'clicked': btn, 'after': pg.evaluate(NL3335_ROWS)}
    texts = {'b1': 'Jane Roe – gaita, bajo', 'b2': 'Jane Roe – gaita, baixo', 'c1': 'Jan Smit – slagwerk', 'c2': 'Eva Berg – trummor', 'c3': 'Ola Nowak – perkusja'}
    out = {}
    with sync_playwright() as p:
        a = bc3222(p, 'https://testband.bandcamp.com/album/nl3335a', 'Jane Roe – gaita', titles=['One', 'Two'], act=pick)
        for k, t in texts.items():
            out[k] = bc3222(p, f'https://testband.bandcamp.com/album/nl3335{k}', t, titles=['One', 'Two'], act=lambda pg: pg.evaluate(NL3335_ROWS))
        d = bc3222(p, 'https://testband.bandcamp.com/album/nl3335d', 'Jane Roe – gaita', titles=['One', 'Two'], off=['S939'], act=lambda pg: pg.evaluate(NL3335_ROWS))
    r = a['act']
    print('A)', r['rows'], '→', r['after'])
    results.append(r['rows'][0][2] == '' and sorted(r['rows'][0][3].split('/')) == ['bagpipes', 'harmonica'] and 'Spanish: bagpipes' in r['rows'][0][4] and 'Portuguese: harmonica' in r['rows'][0][4]
                   and r['clicked'] and r['after'][0][2] == 'harmonica')
    print('B)', out['b1']['act'], out['b2']['act'])
    results.append([x[2] for x in out['b1']['act'] if x[1].lower() == 'gaita'] == ['bagpipes'] and not any(x[3] for x in out['b1']['act'])
                   and [x[2] for x in out['b2']['act'] if x[1].lower() == 'gaita'] == ['harmonica'] and not any(x[3] for x in out['b2']['act']))
    print('C)', out['c1']['act'], out['c2']['act'], out['c3']['act'])
    results.append([x[:3] for x in out['c1']['act']] == [['Jan Smit', 'slagwerk', 'percussion']] and [x[:3] for x in out['c2']['act']] == [['Eva Berg', 'trummor', 'drums (drum set)']]
                   and [x[:3] for x in out['c3']['act']] == [['Ola Nowak', 'perkusja', 'drums (drum set)']])
    print('D) aus:', d['act'])
    results.append([x[2] for x in d['act']] == ['bagpipes'] and not d['act'][0][3])
    results.append(not any(x['errs'] for x in [a, d, *out.values()]))
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


ED3336_PKGS = [
    {'type_name': 'Compact Disc (CD)', 'title': 'Utopioid CD', 'description': 'Slim CD wallet'},
    {'type_name': 'Cassette', 'title': 'Utopioid Cassette Tape', 'description': 'Cassette Tape'},
    {'type_name': 'Vinyl LP', 'title': 'Utopioid 2xLP',
     'description': 'Deluxe gatefold double vinyl version of Utopioid. This is the North American version pressed by Hidden Deity Records.\nedition of 500'},
    {'type_name': 'Vinyl LP', 'title': 'Utopioid black vinyl', 'description': 'Doppel-LP im Klappcover.'},
    {'type_name': 'Vinyl LP', 'title': 'Utopioid box', 'description': 'Triple LP box with booklet'},
    {'type_name': 'Vinyl LP', 'title': 'Utopioid 12" Vinyl', 'description': '180g black vinyl'},
    {'type_name': 'Compact Disc (CD)', 'title': 'Utopioid 2CD', 'description': 'Double CD'},
]


def case_editions3336():
    """Credits Importer 3.336.0 (collected items F-MEDIACOUNT, F-THISISVERSION, F-PKGSLIM, F-VERSIONOF, decided 2026-12-15; rules S945 – S947; S293,
    S517, S893) – a Bandcamp album with seven editions (own test data in the shape of a real page), MusicBrainz's release "Utopioid":
    A) One vinyl medium: "Slim CD wallet", "Triple LP box with booklet" left out as the package, "Deluxe gatefold double vinyl version of Utopioid" and "This is the North American
       version" as the edition; Hidden Deity Records pressed – no "[This is the North American version]" (until 3.335.0).
    B) The hint: the editions "Utopioid 2xLP" (2), "Utopioid black vinyl" (Doppel-LP: 2), "Utopioid box" (Triple LP: 3) against one vinyl medium in
       MusicBrainz – not "Utopioid 12" Vinyl" (no number), not the CD editions (another format).
    C) Two vinyl media: the hint only for "Utopioid box" (3).
    D) A CD release: the hint only for the CD edition "Utopioid 2CD" (Double CD: 2) – the vinyl editions are other editions; Hidden Deity Records left out
       for this medium (S293, as before).
    E) S945 – S947 off: no hint, "Pressed By [This is the North American version]", "Slim CD wallet" not recognized (as until 3.335.0)."""
    titles = ['Song One', 'Song Two', 'Song Three', 'Song Four']
    t0 = H.REL_TITLE
    H.REL_TITLE = 'Utopioid'
    HINT = "[...document.querySelectorAll('[data-el=label-hint] p')].map(p => p.textContent.replace(/\\s+/g, ' ').trim()).filter(t => /names \\d+ media/.test(t))"
    COMP = "window.__S.rows.filter(r => /Hidden Deity/.test((window.__S.artists.get(r.artistKey) || {}).name || '')).map(r => [r.raw, r.level])"

    def act(pg):
        return {'hint': pg.evaluate(HINT), 'comp': pg.evaluate(COMP)}
    results = []
    try:
        with sync_playwright() as p:
            a = bc3222(p, 'https://utopioid.bandcamp.com/album/utopioid', 'Ann Field - guitars', packages=ED3336_PKGS, titles=titles, media_format='12" Vinyl', act=act)
            c = bc3222(p, 'https://utopioid.bandcamp.com/album/utopioid', 'Ann Field - guitars', packages=ED3336_PKGS, titles=titles, media=[2, 2],
                       media_format='12" Vinyl', act=act)
            d = bc3222(p, 'https://utopioid.bandcamp.com/album/utopioid', 'Ann Field - guitars', packages=ED3336_PKGS, titles=titles, media_format='CD', act=act)
            e = bc3222(p, 'https://utopioid.bandcamp.com/album/utopioid', 'Ann Field - guitars', packages=ED3336_PKGS, titles=titles, media_format='12" Vinyl',
                       off=['S945', 'S946', 'S947'], act=act)
    finally:
        H.REL_TITLE = t0
    ign = {t.split(': ', 1)[-1]: w for t, w in a['ign']}
    print('A)', a['unrec'], {k: v for k, v in ign.items() if v in ('package', 'edition')}, a['act']['comp'])
    results.append(ign.get('Slim CD wallet') == 'package' and ign.get('Deluxe gatefold double vinyl version of Utopioid') == 'edition'
                   and ign.get('This is the North American version') == 'edition' and ign.get('Triple LP box with booklet') == 'package' and not a['unrec']
                   and a['act']['comp'] and all(r[0] == 'Pressed By' for r in a['act']['comp']))
    print('B)', a['act']['hint'])
    h = a['act']['hint']
    results.append(len(h) == 3 and any('“Utopioid 2xLP” names 2 media (“2xLP”)' in t and '1 vinyl medium' in t for t in h)
                   and any('“Utopioid black vinyl” names 2 media' in t for t in h) and any('“Utopioid box” names 3 media' in t for t in h))
    print('C)', c['act']['hint'])
    results.append(len(c['act']['hint']) == 1 and '“Utopioid box” names 3 media' in c['act']['hint'][0] and '2 vinyl media' in c['act']['hint'][0])
    dign = {t.split(': ', 1)[-1]: w for t, w in d['ign']}
    print('D)', d['act']['hint'], d['act']['comp'], [k for k in dign if 'Hidden' in k])
    results.append(len(d['act']['hint']) == 1 and '“Utopioid 2CD” names 2 media (“2CD”)' in d['act']['hint'][0] and '1 CD medium' in d['act']['hint'][0]
                   and not [r for r in d['act']['comp'] if r[1] != 'skip'])
    print('E) aus:', e['act'], [u for u in e['unrec'] if 'wallet' in u])
    results.append(not e['act']['hint'] and any('This is the North American version' in r[0] for r in e['act']['comp']) and any('wallet' in u for u in e['unrec']))
    errs = [x['errs'] for x in (a, c, d, e)]
    print('Fehler:', errs)
    results.append(not any(errs))
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


ED3336_TEXT = '''Utopioid CD
Compact Disc (CD) + Digital Album
Slim CD wallet
Send as Gift
Utopioid Cassette Tape
Utopioid 2xLP
Deluxe gatefold double vinyl version of Utopioid. This is the North American version pressed by Hidden Deity Records.
edition of 500  51 remaining
(50 copies sent to Europe for direct distribution - see the shop link below
Als Geschenk senden
Enviar como regalo
Envoyer en cadeau
The European version
Die europäische Version
La versión norteamericana.
La version européenne
LP sleeve
Slimline jewel case
The vinyl edition pressed by Pallas
Additional vocals recorded by Ann Field
Utopioid Remix by Bo Lund
Remastered version of Utopioid by Cy Moor
Sleeve design by Di Hart
50 copies were signed by Ed Ross'''


def case_editionlines3336():
    """Credits Importer 3.336.0 (collected items F-EDITIONTITLE, F-SENDGIFT, F-COPIESSENT, F-THISISVERSION, F-PKGSLIM, F-VERSIONOF; rules S946, S947;
    S181, S517, S893) – a pasted text (a Bandcamp page copied, own test data) read with the release's title "Utopioid", in Node:
    A) The titles of the editions ("Utopioid CD", "Utopioid Cassette Tape", "Utopioid 2xLP") left out as the edition; "Send as Gift" and its other
       languages as the shop; "(50 copies sent to Europe …" as the edition; a version for a region alone (English, German, Spanish, French) as the
       edition; "LP sleeve", "Slimline jewel case", "Slim CD wallet" as the package; "… version of Utopioid" as the edition.
    B) "This is the North American version pressed by Hidden Deity Records": pressed by Hidden Deity Records; "The vinyl edition pressed by Pallas":
       pressed by Pallas – the subject left out as the edition.
    C) Neighbours: "Additional vocals recorded by Ann Field" (recorded, additional vocals), "Sleeve design by Di Hart" (a credit); "Utopioid Remix by Bo
       Lund", "Remastered version of Utopioid by Cy Moor", "50 copies were signed by Ed Ross" are no lines of an edition (not recognized, as before).
    D) S946, S947 off: the lines as until 3.335.0."""
    import json
    import os
    import subprocess
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'mb-vibecode-credits-importer.user.js')
    node = r"""
const off = JSON.parse(process.argv[3]);
global.localStorage = { getItem: (k) => (k === 'dci-rules-off' ? JSON.stringify(off) : null), setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const isRole = (phrase) => { const p = m.parseRoleNotation(phrase)[0]; if (!p || !p.base || /\d/.test(p.base)) return false;
  const r = m.mapRole(p.base, p.mods); return !!(r.rule && r.rule !== 'R096' && !r.fallback) || !!r.translated; };
const isCompanyRole = (role) => /pressed|manufactured|distributed/i.test(role) && !!m.mapCompanyRole(role).rule;
const r = m.SOURCES.text.parse(process.argv[2], { isRole, isCompanyRole, resolveTracks: () => null, artistNames: [], titleNames: ['Utopioid'], releaseTitle: 'Utopioid' });
console.log(JSON.stringify({ c: r.credits.map((x) => [x.who.name, x.role]), co: r.companies.map((x) => [x.who.name, x.role]), un: r.unrecognized, ig: (r.ignored || []).map((x) => [x.text, x.why]) }));
"""

    def read(off):
        js = subprocess.run(['node', '-e', node, script, ED3336_TEXT, json.dumps(off)], capture_output=True, text=True)
        if js.returncode:
            print(js.stderr[-600:])
            return None
        return json.loads(js.stdout)
    on, off = read([]), read(['S946', 'S947'])
    results = [on is not None and off is not None]
    if not all(results):
        print('Ergebnis: FEHLER', results)
        return False
    ig = {t: w for t, w in on['ig']}
    want = {'Utopioid CD': 'edition', 'Utopioid Cassette Tape': 'edition', 'Utopioid 2xLP': 'edition', 'Send as Gift': 'shop', 'Als Geschenk senden': 'shop',
            'Enviar como regalo': 'shop', 'Envoyer en cadeau': 'shop', '(50 copies sent to Europe for direct distribution - see the shop link below': 'edition',
            'The European version': 'edition', 'Die europäische Version': 'edition', 'La versión norteamericana.': 'edition', 'La version européenne': 'edition',
            'Slimline jewel case': 'package', 'Slim CD wallet': 'package', 'Deluxe gatefold double vinyl version of Utopioid': 'edition',
            'This is the North American version': 'edition', 'The vinyl edition': 'edition'}
    miss = {k: ig.get(k) for k, v in want.items() if ig.get(k) != v}
    print('A)', miss or 'alle', '| LP sleeve:', ig.get('LP sleeve'), '| nicht erkannt:', on['un'])
    results.append(not miss and ig.get('LP sleeve') in ('package', 'shop')
                   and sorted(on['un']) == ['50 copies were signed by Ed Ross', 'Remastered version of Utopioid by Cy Moor', 'Utopioid Remix by Bo Lund'])
    print('B)', on['co'])
    results.append(['Hidden Deity Records', 'Pressed By'] in on['co'] and ['Pallas', 'Pressed By'] in on['co'])
    print('C)', on['c'])
    results.append(['Ann Field', 'Recorded By [Additional vocals]'] in on['c'] and any(x[0] == 'Di Hart' for x in on['c'])
                   and not [t for t in ig if 'Bo Lund' in t or 'Cy Moor' in t or 'Ed Ross' in t])
    oig = {t: w for t, w in off['ig']}
    print('D) aus:', off['co'], [u for u in off['un'] if 'Utopioid' in u or 'Gift' in u or 'copies' in u or 'version' in u.lower()])
    results.append(['Hidden Deity Records', 'Pressed By [This is the North American version]'] in off['co'] and 'Utopioid CD' in off['un']
                   and 'Send as Gift' in off['un'] and oig.get('Slim CD wallet') != 'package')
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_insts3rd3336():
    """Credits Importer 3.336.0 (collected item F-INSTSTHIRD, decided 2026-12-15; S828, S339, S938) – Bandcamp "Eric Roe - guitars, vocals, keyboards",
    the quick switch on (S339), MusicBrainz's instrument and vocal relationships of the release level as on MusicBrainz:
    A) Put on the release level as soon as the source is read: the switch shows three buttons – "as given", "⑃ on the release level …" (pressed) and
       "⑃ …, vocals on the tracks".
    B) "⑃ …, vocals on the tracks" from there: the vocals back on the recordings, the instruments stay on the release; the three buttons still there.
    C) "as given": all on the recordings, three buttons."""
    H.lt(44, H.uid('1aaa0000', 44), 'instrument', 'artist', 'release', (14, 1, 194, 596))
    H.lt(60, H.uid('1aaa0000', 60), 'vocal', 'artist', 'release', (3, 1, 194, 596))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    SEG = """(() => { const g = [...document.querySelectorAll('section.dci-group')].find(g => g.querySelector('.dci-gname strong').textContent.trim() === 'Eric Roe');
      return g ? [...g.querySelectorAll('[data-act=insts-set]')].map(b => [b.dataset.insts, b.getAttribute('aria-pressed')]) : null; })()"""
    LV = "window.__S.rows.filter(r => (window.__S.artists.get(r.artistKey) || {}).name === 'Eric Roe' && !r.instsAuto && r.level !== 'skip').map(r => [r.raw, r.level])"
    CLICK = """(v) => { const g = [...document.querySelectorAll('section.dci-group')].find(g => g.querySelector('.dci-gname strong').textContent.trim() === 'Eric Roe');
      const b = g && g.querySelector(`[data-act=insts-set][data-insts=${v}]`); if (b) b.click(); return !!b; }"""

    def act(pg):
        out = {'a': pg.evaluate(SEG), 'alv': pg.evaluate(LV)}
        pg.evaluate(CLICK, 'instonly')
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        out['b'], out['blv'] = pg.evaluate(SEG), pg.evaluate(LV)
        pg.evaluate(CLICK, 'track')
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        out['c'], out['clv'] = pg.evaluate(SEG), pg.evaluate(LV)
        return out
    results = []
    with sync_playwright() as p:
        o = bc3222(p, 'https://ericroe.bandcamp.com/album/third', 'Eric Roe - guitars, vocals, keyboards\nBo Lund - drums', titles=['One', 'Two', 'Three'],
                   off=['+S339'], act=act)
    a = o['act']
    print('A)', a['a'], a['alv'])
    results.append(a['a'] == [['track', 'false'], ['release', 'true'], ['instonly', 'false']] and all(lv == 'release' for _, lv in a['alv']))
    print('B)', a['b'], a['blv'])
    lv = dict(a['blv'])
    results.append(a['b'] == [['track', 'false'], ['release', 'false'], ['instonly', 'true']] and lv.get('vocals') == 'recording'
                   and lv.get('guitars') == 'release' and lv.get('keyboards') == 'release')
    print('C)', a['c'], a['clv'])
    results.append(a['c'] == [['track', 'true'], ['release', 'false'], ['instonly', 'false']] and all(lv == 'recording' for _, lv in a['clv']))
    print('Fehler:', o['errs'])
    results.append(not o['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


RB3337_CREDITS = 'Eric Roe - guitars, vocals, keyboards\nBo Lund - drums, percussion, vocals\nRecorded at Studio G Brooklyn during July and August of 2017'
RB3337_ROWS = """(name) => window.__S.rows.filter(r => (window.__S.artists.get(r.artistKey) || {}).name === name && !r.instsAuto && !r.instsCopy && r.level !== 'skip')
  .map(r => [r.primaryText || r.raw, r.level, r.date && (r.date.by || r.date.ey) ? [r.date.by, r.date.bm, r.date.ey, r.date.em].join('/') + (r.date.mx ? ' mx' : '') : ''])"""
RB3337_CLICK = """(sel) => { const b = document.querySelector(sel); if (b) b.click(); return !!b; }"""
RB3337_INSTS = """(v) => { const g = [...document.querySelectorAll('section.dci-group')].find(g => g.querySelector('.dci-gname strong').textContent.trim() === 'Eric Roe');
  const b = g && g.querySelector(`[data-act=insts-set][data-insts=${v}]`); if (b) b.click(); return !!b; }"""


def rb3337_types():
    H.lt(44, H.uid('1aaa0000', 44), 'instrument', 'artist', 'release', (14, 1, 194, 596))
    H.lt(60, H.uid('1aaa0000', 60), 'vocal', 'artist', 'release', (3, 1, 194, 596))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}


def rb3337_still(pg):
    H.wait_still(pg, "document.body.innerHTML", 10, 400)


def case_rowsback3337():
    """Credits Importer 3.337.0 (collected items F-ROWSBACK, F-INSTSDATELOST, decided 2026-12-15; rule S948; S339, S938, S794) – Bandcamp "Eric Roe -
    guitars, vocals, keyboards / Bo Lund - drums, percussion, vocals / Recorded at Studio G Brooklyn during July and August of 2017", the quick switch
    "Instruments → release level" on (Eric Roe put there as soon as the source is read; Bo Lund not: drums and percussion are a pair):
    A) The owner's way: "Apply" in the date matrix, then "as given" at Eric Roe – his guitar, vocals, keyboard on the recordings with the date of the
       matrix ("2017", as Bo Lund's) – until 3.336.0 without a date.
    B) A date typed in a row (Eric Roe's guitar: 2015) before ⑃: after ⑃ → "Apply" → "as given" it stays; the other rows get the matrix's.
    C) "Skip" of Bo Lund, "Apply", "↺ Take again": his rows with the date of the matrix – no second "Apply" (until 3.336.0 none).
    D) "Apply", then the matrix changed and not applied (its cells taken out): "as given" gives the date of the last "Apply"; the matrix still waits.
    E) The matrix never applied: "as given" gives the date ⑃'s row on the recordings had ("2017").
    F) S948 off: A as until 3.336.0 (no date).
    G) One row by hand: Bo Lund's drums on "Skip", "Apply", "Recording" again – the date of the matrix.
    H) The "about" text switched off ("Ann Lee - piano" there), "Apply", switched on again: Ann Lee's piano with the date of the matrix."""
    rb3337_types()

    def a_act(pg):
        pg.evaluate(RB3337_CLICK, '[data-act=dm-apply]')
        rb3337_still(pg)
        bo = pg.evaluate(RB3337_ROWS, 'Bo Lund')
        pg.evaluate(RB3337_INSTS, 'track')
        rb3337_still(pg)
        return {'eric': pg.evaluate(RB3337_ROWS, 'Eric Roe'), 'bo': bo, 'log': pg.evaluate("[...document.querySelectorAll('#dci-log li')].map(li => li.textContent).filter(t => /back on (?:its|their) level/.test(t)).length")}

    def b_act(pg):
        pg.evaluate(RB3337_INSTS, 'track')
        rb3337_still(pg)
        pg.evaluate("""window.__S.rows.filter(r => (window.__S.artists.get(r.artistKey) || {}).name === 'Eric Roe' && r.primaryText === 'guitar' && !r.instsAuto)
          .forEach(r => { r.date = { by: '2015', bm: '', bd: '', ey: '', em: '', ed: '', ended: false, poolId: null }; r.dateOpen = true; })""")
        pg.evaluate(RB3337_INSTS, 'release')
        rb3337_still(pg)
        pg.evaluate(RB3337_CLICK, '[data-act=dm-apply]')
        rb3337_still(pg)
        pg.evaluate(RB3337_INSTS, 'track')
        rb3337_still(pg)
        return {'eric': pg.evaluate(RB3337_ROWS, 'Eric Roe')}

    def c_act(pg):
        key = pg.evaluate("[...window.__S.artists.values()].find(a => a.name === 'Bo Lund').key")
        pg.evaluate(RB3337_CLICK, f'[data-act=entry-skip][data-skipkey="{key}"]')
        rb3337_still(pg)
        pg.evaluate(RB3337_CLICK, '[data-act=dm-apply]')
        rb3337_still(pg)
        skipped = pg.evaluate("window.__S.rows.filter(r => (window.__S.artists.get(r.artistKey) || {}).name === 'Bo Lund').map(r => r.level)")
        pg.evaluate(RB3337_CLICK, f'[data-act=entry-unskip][data-skipkey="{key}"]')
        rb3337_still(pg)
        return {'bo': pg.evaluate(RB3337_ROWS, 'Bo Lund'), 'skipped': skipped}

    def d_act(pg):
        pg.evaluate(RB3337_CLICK, '[data-act=dm-apply]')
        rb3337_still(pg)
        pg.evaluate("(() => { const m = window.__S.dm; m.cells = []; m.dirty = true; })()")
        pg.evaluate(RB3337_INSTS, 'track')
        rb3337_still(pg)
        return {'eric': pg.evaluate(RB3337_ROWS, 'Eric Roe'), 'dirty': pg.evaluate('!!window.__S.dm.dirty'), 'cells': pg.evaluate('window.__S.dm.cells.length')}

    def e_act(pg):
        auto = pg.evaluate("window.__S.rows.filter(r => r.instsAuto).map(r => r.date ? [r.date.by, r.date.bm, r.date.ey, r.date.em].join('/') : '')")
        pg.evaluate(RB3337_INSTS, 'track')
        rb3337_still(pg)
        return {'eric': pg.evaluate(RB3337_ROWS, 'Eric Roe'), 'auto': auto, 'applied': pg.evaluate('!!(window.__S.dm || {}).applied')}
    def g_act(pg):
        rid = pg.evaluate("window.__S.rows.find(r => (window.__S.artists.get(r.artistKey) || {}).name === 'Bo Lund' && r.primaryText === 'drums (drum set)').id")
        pg.evaluate(RB3337_CLICK, f'[data-row="{rid}"] [data-act=level][data-level=skip]')
        rb3337_still(pg)
        pg.evaluate(RB3337_CLICK, '[data-act=dm-apply]')
        rb3337_still(pg)
        lv = pg.evaluate(f"window.__S.rows.find(r => r.id === '{rid}').level")
        pg.evaluate(RB3337_CLICK, f'[data-row="{rid}"] [data-act=level][data-level=recording]')
        rb3337_still(pg)
        return {'lv': lv, 'bo': pg.evaluate(RB3337_ROWS, 'Bo Lund')}

    def about(pg, on):
        if not pg.evaluate("!!document.querySelector('[data-f=about-off]')"):
            pg.evaluate(RB3337_CLICK, '[data-act=srcmenu]')
            rb3337_still(pg)
        pg.evaluate("(on) => { const b = document.querySelector('[data-f=about-off]'); if (b && b.checked !== on) b.click(); }", on)
        rb3337_still(pg)

    def h_act(pg):
        about(pg, True)
        hidden = pg.evaluate("window.__S.rows.filter(r => (window.__S.artists.get(r.artistKey) || {}).name === 'Ann Lee').map(r => r.level)")
        pg.evaluate(RB3337_CLICK, '[data-act=dm-apply]')
        rb3337_still(pg)
        about(pg, False)
        return {'hidden': hidden, 'ann': pg.evaluate(RB3337_ROWS, 'Ann Lee')}
    results = []
    url = 'https://ericroe.bandcamp.com/album/rowsback'
    kw = {'titles': ['One', 'Two', 'Three']}
    with sync_playwright() as p:
        a = bc3222(p, url, RB3337_CREDITS, off=['+S339'], act=a_act, **kw)
        b = bc3222(p, url, RB3337_CREDITS, off=['+S339'], act=b_act, **kw)
        c = bc3222(p, url, RB3337_CREDITS, off=['+S339'], act=c_act, **kw)
        d = bc3222(p, url, RB3337_CREDITS, off=['+S339'], act=d_act, **kw)
        e = bc3222(p, url, RB3337_CREDITS, off=['+S339'], act=e_act, **kw)
        f = bc3222(p, url, RB3337_CREDITS, off=['+S339', 'S948'], act=a_act, **kw)
        g = bc3222(p, url, RB3337_CREDITS, off=['+S339'], act=g_act, **kw)
        h = bc3222(p, url, RB3337_CREDITS, 'Personnel:\nAnn Lee - piano\nMixed by Ann Lee', off=['+S339'], act=h_act, **kw)
    y2017 = lambda rows: bool(rows) and all(lv == 'recording' and d.startswith('2017/') for _, lv, d in rows)  # noqa: E731
    print('A)', a['act'])
    results.append(len(a['act']['eric']) == 3 and y2017(a['act']['eric']) and y2017(a['act']['bo']) and a['act']['log'] == 1)
    print('B)', b['act'])
    bd = {t: d for t, _, d in b['act']['eric']}
    results.append(bd.get('guitar', '').startswith('2015/') and 'mx' not in bd.get('guitar', '') and bd.get('keyboard', '').startswith('2017/')
                   and bd.get('vocals', '').startswith('2017/'))
    print('C)', c['act'])
    results.append(set(c['act']['skipped']) == {'skip'} and y2017(c['act']['bo']))
    print('D)', d['act'])
    results.append(y2017(d['act']['eric']) and d['act']['dirty'] and d['act']['cells'] == 0)
    print('E)', e['act'])
    results.append(not e['act']['applied'] and any(x.startswith('2017/') for x in e['act']['auto']) and y2017(e['act']['eric']))
    print('F) aus:', f['act'])
    results.append(len(f['act']['eric']) == 3 and all(d == '' for _, _, d in f['act']['eric']) and y2017(f['act']['bo']) and f['act']['log'] == 0)
    print('G)', g['act'])
    results.append(g['act']['lv'] == 'skip' and y2017([x for x in g['act']['bo'] if x[0] == 'drums (drum set)']))
    print('H)', h['act'])
    results.append(bool(h['act']['hidden']) and set(h['act']['hidden']) == {'skip'} and y2017([x for x in h['act']['ann'] if x[0] == 'piano']))
    errs = [x['errs'] for x in (a, b, c, d, e, f, g, h)]
    print('Fehler:', errs)
    results.append(not any(errs))
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_mediumtake3344():
    """Credits Importer 3.344.0 (collected item F-MEDIUMTAKE, decided 2026-12-18; rule S968; S886, S707; Steve Roach "Sounds From Where", a digital
    release):
    A) "Insert card design by Nathan Youngblood" – no longer dropped: Nathan Youngblood an entry, his row on Skip with "Named for insert card only –
       this release: Digital Media …" and "Take"; among the lines left out "＋ To the dashboard" beside it (until 3.343.0 only "for a physical edition").
    B) "＋ To the dashboard" clicked: his row leaves Skip; the line says "✓ in the dashboard".
    C) S968 off: dropped as before."""
    def act(pg):
        H.settle(pg, 3000)
        st = """(() => { const S = window.__S; const a = [...S.artists.values()].find(x => /Youngblood/.test(x.name || ''));
          const g = a && document.querySelector(`[data-group="${a.key}"]`);
          const li = [...document.querySelectorAll('li')].find(x => /Insert card design by Nathan Youngblood/.test(x.textContent) && x.querySelector('[data-el=ign-take], [data-el=ign-taken]'));
          return { rows: a ? S.rows.filter(r => r.artistKey === a.key).map(r => [r.level, (r.medAsk || {}).word || '']) : null,
            uncr: g && g.querySelector('[data-el=uncr]') ? g.querySelector('[data-el=uncr]').textContent.replace(/\\s+/g, ' ').trim() : '',
            take: !!(g && g.querySelector('[data-el=uncr] [data-act=uncr-take]')), li: li ? (li.querySelector('[data-el=ign-take]') ? 'take' : 'taken') : '' }; })()"""
        out = {'before': pg.evaluate(st)}
        b = pg.locator('li [data-el=ign-take]')
        n = b.count()
        for k in range(n):
            if 'Youngblood' in (b.nth(k).evaluate('x => x.closest("li").textContent') or ''):
                b.nth(k).evaluate('x => x.click()')
                break
        H.settle(pg, 1500)
        out['after'] = pg.evaluate(st)
        return out
    results = []
    with sync_playwright() as p:
        x = sr3320(p, act=act)
        y = sr3320(p, act=act, off=['S968'])
    a, b2 = x['act']['before'], x['act']['after']
    print('A)', a)
    results.append(a['rows'] and all(r[0] == 'skip' for r in a['rows']) and a['rows'][0][1] == 'insert card' and 'insert card' in a['uncr'] and 'Digital Media' in a['uncr']
                   and a['take'] and a['li'] == 'take')
    print('B)', b2)
    results.append(b2['rows'] and any(r[0] != 'skip' for r in b2['rows']) and b2['li'] == 'taken')
    print('C) aus:', y['act']['before'])
    results.append(y['act']['before']['rows'] is None)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


BC3350_TITLES = ['Corre', 'Luz', 'Agua', 'Vento', 'Fogo', 'Antonio']
BC3350_CREDITS = '''Artist
Bea Moll - alto saxophone
Tom Field - acoustic guitar

Track 6 (Antonio) is a composition by Ann Lee.
All other music by Bea Moll and Tom Field.

Produktion:
Recorded in June 2025 at Casa Verda
Recording, Mixing & Mastering Uma Rossi
Editing Bea Moll
Graphic Design by Ida Kern. Ivo Brand
Press Text by Tim Holt'''
BC3350_PARA = '''Bea Moll - alto saxophone
Tom Field - acoustic guitar

All other music by Bea Moll and Tom Field. Track 2 (Antonio) is a composition by Ann Lee. Tracks 3 and 4 were written by Ivo Brand.'''


def case_bctext3350():
    """Credits Importer 3.350.0 (collected items F-ROLELISTNAME, F-NAMEPERIOD, F-COMPOSEDSENT, F-HEADINGWORDS, F-PRESSTEXT, decided 2026-12-19) – the
    credits of a Bandcamp album as such a page writes them (own test data; 6 tracks, track 6 "Antonio"):
    A) Ann Lee composer of track 6, Bea Moll and Tom Field of tracks 1–5; Uma Rossi recording engineer, mix and mastering; Ida Kern and Ivo Brand graphic
       design; "Artist", "Produktion:" headings, "Press Text by Tim Holt" left out with its reason; nothing not recognized (until 3.349.0: five lines not
       recognized, an entry "Mastering Uma Rossi", Ivo Brand lost).
    B) The sentences in one paragraph, "All other music by …" first: Ann Lee on track 6 (the title decides), Ivo Brand writer of 3 and 4, Bea Moll and Tom
       Field composers of 1, 2 and 5."""
    def act(pg):
        H.settle(pg, 2500)
        return pg.evaluate("window.__S.rows.filter(r => r.level !== 'skip' && !(r.types || []).includes('instrument')).map(r => [(window.__S.artists.get(r.artistKey) || {}).name, (r.types || [])[0], [...r.tracks].sort((a, b) => a - b).map(x => x + 1).join(',')].join(' | ')).sort()")
    results = []
    with sync_playwright() as p:
        a = bc3222(p, 'https://beamoll.bandcamp.com/album/canto', BC3350_CREDITS, 'A duo album.', titles=BC3350_TITLES, band='Bea Moll & Tom Field', act=act)
        b = bc3222(p, 'https://beamoll.bandcamp.com/album/canto', BC3350_PARA, 'A duo album.', titles=BC3350_TITLES, band='Bea Moll & Tom Field', act=act)
    print('A)', a['act'], a['unrec'], a['ign'])
    results.append(a['act'] == ['Ann Lee | composer | 6', 'Bea Moll | composer | 1,2,3,4,5', 'Bea Moll | editor | 1,2,3,4,5,6', 'Casa Verda | recorded at | 1,2,3,4,5,6',
                                'Ida Kern | graphic design | 1,2,3,4,5,6', 'Ivo Brand | graphic design | 1,2,3,4,5,6', 'Tom Field | composer | 1,2,3,4,5',
                                'Uma Rossi | mastering | 1,2,3,4,5,6', 'Uma Rossi | mix | 1,2,3,4,5,6', 'Uma Rossi | recording | 1,2,3,4,5,6']
                   and not a['unrec'] and ['Artist', 'heading'] in a['ign'] and ['Produktion:', 'heading'] in a['ign'] and ['Press Text by Tim Holt', 'pressText'] in a['ign']
                   and not a['errs'])
    print('B)', b['act'], b['unrec'])
    results.append(b['act'] == ['Ann Lee | composer | 6', 'Bea Moll | composer | 1,2,5', 'Ivo Brand | writer | 3,4', 'Tom Field | composer | 1,2,5'] and not b['unrec'] and not b['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


GS3351_GROUP = H.uid('eeeeeeee', 3511)
GS3351_MEMBER = H.uid('eeeeeeee', 3512)
GS3351_TRIO = H.uid('eeeeeeee', 3513)


def _gs3351(p, credits, act, init='', off=()):
    """A Bandcamp album of the group "Kiro Vela Ensemble" (in MusicBrainz, its member Kiro Vela; another group "Kiro Vela Trio"), the artist searches
    recorded."""
    keep = (list(H.RELEASE_AC), dict(H.ARTIST_INFO), dict(H.ARTIST_RELS), dict(H.MB_SEARCH))
    H.RELEASE_AC[:] = [(GS3351_GROUP, 'Kiro Vela Ensemble', 'Kiro Vela Ensemble', '', 'Group')]
    H.ARTIST_INFO[GS3351_GROUP] = {'name': 'Kiro Vela Ensemble', 'type': 'Group'}
    H.ARTIST_RELS[GS3351_GROUP] = [('member of band', 'backward', GS3351_MEMBER, 'Kiro Vela')]
    H.MB_SEARCH['artist'] = [{'id': GS3351_GROUP, 'name': 'Kiro Vela Ensemble', 'type': 'Group', 'score': 100, 'disambiguation': ''},
                             {'id': GS3351_MEMBER, 'name': 'Kiro Vela', 'type': 'Person', 'score': 90, 'disambiguation': ''},
                             {'id': GS3351_TRIO, 'name': 'Kiro Vela Trio', 'type': 'Group', 'score': 100, 'disambiguation': ''}]
    searched = []
    ws0 = H.ws_search

    def ws(kind, query):
        if kind == 'artist':
            searched.append(urllib.parse.parse_qs(query).get('query', [''])[0])
        return ws0(kind, query)
    H.ws_search = ws
    try:
        o = bc3222(p, 'https://kirovela.bandcamp.com/album/vias', credits, 'A live album of the ensemble.', titles=['Uno', 'Dos', 'Tres'], band='Kiro Vela Ensemble',
                   off=list(off), act=act, init=init)
        o['searched'] = list(searched)
        return o
    finally:
        H.ws_search = ws0
        H.RELEASE_AC[:] = keep[0]
        H.ARTIST_INFO.clear(); H.ARTIST_INFO.update(keep[1])
        H.ARTIST_RELS.clear(); H.ARTIST_RELS.update(keep[2])
        H.MB_SEARCH.clear(); H.MB_SEARCH.update(keep[3])


def case_groupself3351():
    """Credits Importer 3.351.0 (collected item F-GROUPSELF, decided 2026-12-19; S889, S900, S909; S242): the album of the group "Kiro Vela Ensemble" (own test
    data) says "All music by Kiro Vela Ensemble" – the release's own group; MusicBrainz has its member "Kiro Vela".
    A) The entry offers the group first ("in this release: release artist"), the member after it ("member of … – in MusicBrainz “Kiro Vela”"), without a
       search of the name; linked with the group as every name MusicBrainz links to this release once (S242, "found in this release") – the member
       stays offered to switch. Until 3.350.0 only the member (S909), nothing linked.
    B) S242 off: offered, not linked (one click); with ⚙ Settings → Sources → "Link an artist of the release of the same name at once" linked, the
       member still offered.
    C) Neighbour: "Arranged by Kiro Vela Trio" – another group with a word of an ensemble after the member's name: searched by its name (the trio), no
       member offered (until 3.350.0 the member Kiro Vela, S909)."""
    def act(pg):
        H.settle(pg, 2500)
        return pg.evaluate("Object.fromEntries([...window.__S.artists.values()].filter(a => /Kiro Vela/.test(a.name)).map(a => [a.name, { hits: (a.nameHits || []).map(h => [h.name, h.disambiguation || '', !!h.release]), mbid: a.mbid || '', status: a.status }]))")
    results = []
    cred = 'Kiro Vela - piano\nLia Marte - drums\n\nAll music by Kiro Vela Ensemble\nArranged by Kiro Vela Trio'
    with sync_playwright() as p:
        a = _gs3351(p, cred, act)
        b = _gs3351(p, cred, act, off=['S242'])
        b2 = _gs3351(p, cred, act, off=['S242'], init="localStorage.setItem('dci-rel-self-link', 'true');")
    ea, eb, eb2 = (x['act'].get('Kiro Vela Ensemble', {}) for x in (a, b, b2))
    names = lambda e: [h[0] for h in e.get('hits', [])]  # noqa: E731
    print('A)', ea, '| gesucht:', a['searched'])
    results.append(names(ea) == ['Kiro Vela Ensemble', 'Kiro Vela'] and ea['hits'][1][1] == 'member of Kiro Vela Ensemble – in MusicBrainz “Kiro Vela”'
                   and ea.get('mbid') == GS3351_GROUP and not any('ensemble' in q.lower() for q in a['searched']) and not a['errs'])
    print('B)', eb, '|', eb2)
    results.append(names(eb) == ['Kiro Vela Ensemble', 'Kiro Vela'] and not eb.get('mbid') and eb2.get('mbid') == GS3351_GROUP and names(eb2) == ['Kiro Vela Ensemble', 'Kiro Vela']
                   and not b['errs'] and not b2['errs'])
    tr = a['act'].get('Kiro Vela Trio', {})
    print('C)', tr)
    results.append(any(h[0] == 'Kiro Vela Trio' for h in tr.get('hits', [])) and not any(h[0] == 'Kiro Vela' for h in tr.get('hits', [])) and any('trio' in q.lower() for q in a['searched']))
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_nametypo3351():
    """Credits Importer 3.351.0 (collected item F-NAMETYPO, decided 2026-12-19; S409, S411, S412, after S050): a Bandcamp album (own test data) writes
    "Luise Kern" (alto saxophone, liner notes) and once "Luisa Kern" (graphic design).
    A) The entry "Luisa Kern" (fewer rows) asks: "Is “Luisa Kern” the same person as “Luise Kern”? …" with "Join" and "Not the same"; "Luise Kern" does
       not. "Join" (the dialog of S412, "yes"): one entry Luise Kern, its row of the graphic design keeps the spelling "Luisa Kern" (its credit once linked, S411).
    B) "Not the same": the question gone – also after the dashboard is drawn again.
    C) Neighbours: "Tom Field" and "Tom Fjold" (two letters) – no question; "Ann Lee" and "Ann Lea" (a word of three letters) – no question."""
    cred = ('Luise Kern - alto saxophone\nTom Field - guitar\nTom Fjold - bass\nAnn Lee - drums\nAnn Lea - percussion\n\nGraphic Design by Luisa Kern\n'
            'Liner notes: Luise Kern')
    ASKS = "[...document.querySelectorAll('[data-el=typo-peer]')].map(p => [p.closest('section.dci-group').querySelector('.dci-gname strong').textContent.trim(), p.textContent.replace(/\\s+/g, ' ').trim()])"
    ROWS = "window.__S.rows.filter(r => r.level !== 'skip').map(r => [(window.__S.artists.get(r.artistKey) || {}).name, (r.types || [])[0], r.credit || r.anv || '']).filter(x => /Kern/.test(x[0])).map(x => x.join(' | ')).sort()"

    def act_join(pg):
        H.settle(pg, 2500)
        asks = pg.evaluate(ASKS)
        pg.evaluate("document.querySelector('[data-el=typo-peer] [data-act=typo-join]').click()")
        H.wait_for(pg, "!!document.querySelector('#dci-overlay [data-el=ask]:not([hidden]) [data-ask]')", 15)
        btns = pg.evaluate("[...document.querySelectorAll('#dci-overlay [data-el=ask] [data-ask]')].map(b => b.dataset.ask)")
        pg.evaluate("[...document.querySelectorAll('#dci-overlay [data-el=ask] [data-ask]')].find(b => b.dataset.ask !== 'no' && b.dataset.ask !== '' && b.dataset.ask !== 'cancel').click()")
        H.settle(pg, 1500)
        return {'asks': asks, 'btns': btns, 'rows': pg.evaluate(ROWS), 'names': pg.evaluate("[...window.__S.artists.values()].filter(a => window.__S.rows.some(r => r.artistKey === a.key)).map(a => a.name).filter(n => /Kern/.test(n))"),
                'asks2': pg.evaluate(ASKS)}

    def act_no(pg):
        H.settle(pg, 2500)
        pg.evaluate("document.querySelector('[data-el=typo-peer] [data-act=typo-no]').click()")
        H.settle(pg, 1000)
        a1 = pg.evaluate(ASKS)
        pg.evaluate("document.querySelector('[data-act=entries-view]') && 0")
        return {'asks': a1, 'kept': pg.evaluate("Object.keys(localStorage).filter(k => k.startsWith('dci-typo-no') || /typo/.test(localStorage.getItem(k) || '')).length")}
    results = []
    with sync_playwright() as p:
        a = bc3222(p, 'https://luisekern.bandcamp.com/album/vento', cred, 'An album.', titles=['Uno', 'Dos'], band='Luise Kern', act=act_join)
        b = bc3222(p, 'https://luisekern.bandcamp.com/album/vento', cred, 'An album.', titles=['Uno', 'Dos'], band='Luise Kern', act=act_no)
    print('A)', a['act'])
    results.append(len(a['act']['asks']) == 1 and a['act']['asks'][0][0] == 'Luisa Kern' and 'the same person as “Luise Kern”' in a['act']['asks'][0][1]
                   and a['act']['names'] == ['Luise Kern'] and 'Luise Kern | graphic design | Luisa Kern' in a['act']['rows'] and not a['act']['asks2'] and not a['errs'])
    print('B)', b['act'])
    results.append(b['act']['asks'] == [] and not b['errs'])
    print('C) (in A: no question at Tom Field, Tom Fjold, Ann Lee, Ann Lea)')
    results.append(not any(x[0] in ('Tom Field', 'Tom Fjold', 'Ann Lee', 'Ann Lea') for x in a['act']['asks']))
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


QT3351_WORK = H.uid('eeeeeeee', 3521)


def case_quotestrad3351():
    """Credits Importer 3.351.0 (collected item F-QUOTESTRAD, decided 2026-12-19; S873, S902): a Bandcamp album (own test data) – "Tracks 1, 3, and 5 use
    quotes from traditional fishing songs sung at the harbour." beside "All music by Bea Moll and Tom Field.".
    A) No voice on the album: a mark at tracks 1, 3 and 5 ("no work named", a search, a field for the work) – the line left out as a quotation (until
       3.350.0 not recognized); the MBID of a work typed at track 1 and taken: the suggestion "quotes music from" with ⇄, confirmed with ✓ – musical.
    B) Bea Moll sings ("alto saxophone, voice"): taken, both offered (music, lyrics), no ✓ until one is chosen; "lyrics" chosen – "quotes lyrics from".
    C) "… use quotes from the lyrics of traditional songs" – lyrical suggested (the words said), voice or not.
    D) S873 off: the line not recognized, no mark."""
    base = 'Bea Moll - alto saxophone{v}\nTom Field - acoustic guitar\n\n{q}\nAll music by Bea Moll and Tom Field.'
    QA = 'Tracks 1, 3, and 5 use quotes from traditional fishing songs sung at the harbour.'
    QC = 'Tracks 1 and 3 use quotes from the lyrics of traditional songs.'
    REL = "JSON.stringify([...(window.__S.workRels || new Map()).entries()].map(([i, v]) => [i + 1, v.filter(x => x.kind === 'music').map(x => [x.title, x.state, !!x.confirmed, x.lyr === undefined ? null : x.lyr])]))"

    def take(pg):
        H.wait_for(pg, "!!document.querySelector('[data-wstate=unnamed] [data-f=wq-work]')", 30)
        marks = pg.evaluate("[...document.querySelectorAll('[data-wstate=unnamed]')].length")
        pg.evaluate(f"(() => {{ const i = document.querySelector('[data-wstate=unnamed] [data-f=wq-work]'); i.value = 'https://musicbrainz.org/work/{QT3351_WORK}'; i.parentElement.querySelector('[data-act=wq-link]').click(); }})()")
        H.wait_for(pg, "!!document.querySelector('.dci-mx-arrsugg')", 20)
        return marks

    def act_a(pg):
        H.settle(pg, 2500)
        marks = take(pg)
        sugg = pg.evaluate("document.querySelector('.dci-mx-arrsugg').textContent.replace(/\\s+/g, ' ').trim()")
        has_switch = pg.evaluate("!!document.querySelector('.dci-mx-arrsugg [data-act=wq-kind]')")
        pg.evaluate("document.querySelector('.dci-mx-arrsugg [data-act=arr-ok]').click()")
        H.settle(pg, 800)
        return {'marks': marks, 'sugg': sugg, 'switch': has_switch, 'rel': json.loads(pg.evaluate(REL))}

    def act_b(pg):
        H.settle(pg, 2500)
        take(pg)
        btns = pg.evaluate("[...document.querySelectorAll('.dci-mx-arrsugg button')].map(b => b.dataset.act + ':' + (b.dataset.kind || ''))")
        pg.evaluate("document.querySelector('.dci-mx-arrsugg [data-act=wq-kind][data-kind=lyrics]').click()")
        H.settle(pg, 600)
        sugg = pg.evaluate("document.querySelector('.dci-mx-arrsugg').textContent.replace(/\\s+/g, ' ').trim()")
        pg.evaluate("document.querySelector('.dci-mx-arrsugg [data-act=arr-ok]').click()")
        H.settle(pg, 800)
        return {'btns': btns, 'sugg': sugg, 'rel': json.loads(pg.evaluate(REL))}

    def act_c(pg):
        H.settle(pg, 2500)
        take(pg)
        return {'sugg': pg.evaluate("document.querySelector('.dci-mx-arrsugg').textContent.replace(/\\s+/g, ' ').trim()")}

    def act_d(pg):
        H.settle(pg, 2500)
        return {'marks': pg.evaluate("[...document.querySelectorAll('[data-wstate=unnamed]')].length"), 'rel': json.loads(pg.evaluate(REL))}
    H.WORK_TITLES[QT3351_WORK] = 'Ogum'
    results = []
    titles = ['Corre', 'Luz', 'Agua', 'Vento', 'Fogo']
    with sync_playwright() as p:
        a = bc3222(p, 'https://beamoll.bandcamp.com/album/orixa', base.format(v='', q=QA), 'A duo album.', titles=titles, band='Bea Moll & Tom Field', act=act_a)
        b = bc3222(p, 'https://beamoll.bandcamp.com/album/orixa', base.format(v=', voice', q=QA), 'A duo album.', titles=titles, band='Bea Moll & Tom Field', act=act_b)
        c = bc3222(p, 'https://beamoll.bandcamp.com/album/orixa', base.format(v=', voice', q=QC), 'A duo album.', titles=titles, band='Bea Moll & Tom Field', act=act_c)
        d = bc3222(p, 'https://beamoll.bandcamp.com/album/orixa', base.format(v='', q=QA), 'A duo album.', titles=titles, band='Bea Moll & Tom Field', act=act_d, off=['S873'])
    H.WORK_TITLES.pop(QT3351_WORK, None)
    print('A)', a['act'], a['unrec'], [x for x in a['ign'] if x[1] == 'quote'])
    ra = dict((k, v) for k, v in a['act']['rel'])
    results.append(sorted(ra) == [1, 3, 5] and ra[1] == [['traditional fishing songs', 'found', True, False]] and ra[3] == [['traditional fishing songs', 'unnamed', False, None]]
                   and 'quotes music from' in a['act']['sugg'] and a['act']['switch'] and [QA, 'quote'] in a['ign'] and not a['unrec'] and not a['errs'])
    print('B)', b['act'])
    rb = dict((k, v) for k, v in b['act']['rel'])
    results.append(b['act']['btns'] == ['wq-kind:music', 'wq-kind:lyrics'] and 'quotes lyrics from' in b['act']['sugg'] and rb[1] == [['traditional fishing songs', 'found', True, True]] and not b['errs'])
    print('C)', c['act'])
    results.append('quotes lyrics from' in c['act']['sugg'] and not c['errs'])
    print('D)', d['act'], d['unrec'])
    results.append(d['act']['marks'] == 0 and d['act']['rel'] == [] and QA in d['unrec'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_chipdate3354():
    """Credits Importer 3.354.0 (collected item F-CHIPDATE, reported 2026-12-21; rules S598, S948) – own test data, a Bandcamp album: "Recorded June 12,
    2025 at Studio Nordlicht by Mika Sand.", the lineup, "℗ 2026 Lena Holt", "© 2026 Lena Holt"; the date matrix applied, the entries as a matrix.
    A) Lena Holt's ℗ (on the recordings by F-PCLEVEL) moved with ▾ of its chip to the release: into the event of the © (2026), the date 2026.
    B) Back to the recordings: its own event with the date the matrix gives it there (2026) – until 3.353.0 into the event of her alto saxophone and
       its date (2025-06), the ℗ date lost.
    C) Neighbour: "Produced by Lena Holt." (on the recordings, no date of the matrix) moved to the release: a new event without a date (the menu says
       so) – until 3.353.0 into the event of the © and its date 2026."""
    CREDITS = ('Recorded June 12, 2025 at Studio Nordlicht by Mika Sand.\nMixed by Mika Sand.\n\nLena Holt – alto saxophone\nJon Ferr – double bass\n'
               'Tilo Brack – drums\n\nAll music by Lena Holt.\nProduced by Lena Holt.\n\n℗ 2026 Lena Holt\n© 2026 Lena Holt')
    H.lt(867, 'fd841726-ba3c-47f7-af8e-6734ab6243ff', 'phonographic copyright', 'label', 'recording', ())
    H.lt(869, '7fd5fbc0-fbf4-4d04-be23-417d50a4dc30', 'phonographic copyright', 'artist', 'recording', ())
    H.lt(710, '01d3488d-8d2a-4cff-9226-5250404db4dc', 'phonographic copyright', 'artist', 'release', ())
    H.lt(709, '730b5251-7432-4896-8fc6-e1cba943bfe1', 'copyright', 'artist', 'release', ())
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    ROWS = """() => Object.fromEntries(window.__S.rows.filter(r => r.level !== 'skip' && (window.__S.artists.get(r.artistKey) || {}).name === 'Lena Holt' && r.level !== 'work')
      .map(r => [(r.types || [])[0], [r.level, r.date ? [r.date.by, r.date.bm || '', r.date.bd || ''].join('-') : '', (window.__S.datePool.find(d => d.id === (r.date || {}).poolId) || {}).id || '']]))"""
    SEC = "[...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === 'Lena Holt')"
    EVS = f"() => {{ const s = {SEC}; return [...s.querySelectorAll('.dci-em-chip')].map(c => [c.querySelector('.dci-em-chipname').textContent.trim(), (c.closest('[data-ev]') || {{ dataset: {{}} }}).dataset.ev || '']); }}"

    def move(pg, role, to):
        pg.evaluate(f"""(role) => {{ const s = {SEC}; const c = [...s.querySelectorAll('.dci-em-chip')].find(c => c.querySelector('.dci-em-chipname').textContent.trim().startsWith(role));
          c.querySelector('.dci-em-chiplv').click(); }}""", role)
        H.settle(pg, 300)
        menu = pg.evaluate(f"""() => {{ const s = {SEC}; return [...s.querySelectorAll('.dci-em-lvmenu .dci-em-lvopt')].map(b => [b.dataset.to, b.disabled, (b.querySelector('small') || {{ textContent: '' }}).textContent.trim()]); }}""")
        pg.evaluate(f"""(to) => {{ const s = {SEC}; s.querySelector(`.dci-em-lvmenu [data-act=em-chiplevel][data-to=${{to}}]`).click(); }}""", to)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        return menu

    def act(pg):
        out = {}
        pg.evaluate("document.querySelector('[data-act=dm-apply]') && document.querySelector('[data-act=dm-apply]').click()")
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        out['0'] = pg.evaluate(ROWS)
        if out['0'].get('phonographic copyright', [''])[0] != 'release':
            out['m0'] = move(pg, 'phonographic copyright', 'release')
            out['0b'] = pg.evaluate(ROWS)
        else:
            out['m0'] = None
        out['evA'] = pg.evaluate(EVS)
        out['mB'] = move(pg, 'phonographic copyright', 'recording')
        out['B'] = pg.evaluate(ROWS)
        out['evB'] = pg.evaluate(EVS)
        out['C0'] = pg.evaluate(ROWS)
        out['mC'] = move(pg, 'producer', 'release' if out['C0'].get('producer', [''])[0] != 'release' else 'recording')
        out['C'] = pg.evaluate(ROWS)
        out['evC'] = pg.evaluate(EVS)
        return out
    results = []
    view0 = H.ENTRIES_VIEW
    H.ENTRIES_VIEW = 'matrix'
    try:
        with sync_playwright() as p:
            o = bc3222(p, 'https://lenaholt.bandcamp.com/album/testalbum', CREDITS, '', band='Lena Holt', act=act,
                       init="localStorage.setItem('dci-view', JSON.stringify('compact'));")
    finally:
        H.ENTRIES_VIEW = view0
    a = o['act']
    for k, v in a.items():
        print(k, v)
    pool = {x[0]: x for x in o['pool']}
    print('pool', o['pool'], o['errs'])
    pc0 = a.get('0b') or a['0']
    ev = dict(a['evA'])
    # A) on the release, with the ©: the same event, 2026
    results.append(pc0['phonographic copyright'][:2] == ['release', '2026--'] and pc0['copyright'][:2] == ['release', '2026--']
                   and ev.get('phonographic copyright') == ev.get('copyright') and not o['errs'])
    # B) back on the recordings: 2026, not the saxophone's 2025-06-12; not its event
    evb = dict(a['evB'])
    results.append(a['B']['phonographic copyright'][:2] == ['recording', '2026--'] and a['B']['instrument'][:2] == ['recording', '2025-06-12']
                   and evb.get('phonographic copyright') != evb.get('alto saxophone'))
    # C) the producer (no date of the matrix) on the release: a new event without a date – not the event of the © (2026)
    evc = dict(a['evC'])
    menu_c = {x[0]: x for x in a['mC']}
    results.append(a['C0']['producer'][:2] == ['recording', ''] and a['C']['producer'][:2] == ['release', ''] and evc.get('producer') != evc.get('copyright')
                   and menu_c.get('release', [0, 0, ''])[2] == '→ new event')
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_workpub3354():
    """Credits Importer 3.354.0 (collected item F-WORKPUB, reported 2026-12-21; rules S083, S014, S904) – own test data, a Bandcamp album of two
    tracks: "2026 Kranich Musikverlag GEMA" (a year and a holder: the question ℗, © or publisher); Kranich Musikverlag a label in MusicBrainz no
    writer has; track 1's work exists in MusicBrainz (Writer W), track 2 has none.
    A) The answer "Publisher": a row on the works of both tracks – kept (until 3.353.0 S014 took them away: no work, nothing staged).
    B) Staged: the publishing of Kranich Musikverlag on the existing work of track 1 (what MusicBrainz has not there) – until 3.353.0 locked.
    C) Neighbour: the same release with the company "Published By – Kranich Musikverlag" of Discogs (the import's own suggestion, S014): no work
       ticked, the line of the entry says why ("no work: no writer has this publisher …"); the footer counts nothing for it."""
    CREDITS = 'Recorded at Studio Nordlicht 2026.\nMastered by Mika Sand.\n2026 Kranich Musikverlag GEMA'
    K = H.uid('eeeeeeee', 3540)
    H.lt(208, '8a6c3e3a-0000-4000-8000-000000000208', 'publishing', 'label', 'work', ())
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.COMPANIES[3540] = ('label', K, 'Kranich Musikverlag')
    ROWS = """() => window.__S.rows.filter(r => r.level !== 'skip' && (window.__S.artists.get(r.artistKey) || {}).name === 'Kranich Musikverlag')
      .map(r => [(r.types || []).join('/'), r.level, [...r.tracks].sort().map(i => i + 1).join(','), !!r.pubTouched])"""
    SEC = "[...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === 'Kranich Musikverlag')"

    def act(pg):
        out = {}
        out['ent'] = pg.evaluate("(() => { const a = [...window.__S.artists.values()].find(x => x.name === 'Kranich Musikverlag'); return a ? [a.mbid || '', a.status, a.entityType || '', !!a.yh] : null; })()")
        out['hits'] = pg.evaluate("(() => { const a = [...window.__S.artists.values()].find(x => x.name === 'Kranich Musikverlag'); return a ? (a.nameHits || []).map(h => h.mbid) : null; })()")
        pg.evaluate(f"(() => {{ const s = {SEC}; const b = s && s.querySelector('[data-act=name-use][data-mbid=\"{K}\"]'); if (b) b.click(); }})()")
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        out['ask'] = pg.evaluate(f"(() => {{ const s = {SEC}; return s ? [...s.querySelectorAll('[data-act^=yh-]')].map(b => b.dataset.act) : null; }})()")
        pg.evaluate(f"(() => {{ const s = {SEC}; const b = s && s.querySelector('[data-act=yh-pub]'); if (b) b.click(); }})()")
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        pg.wait_for_timeout(800)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        out['rows'] = pg.evaluate(ROWS)
        out['status'] = pg.evaluate(f"(() => {{ const s = {SEC}; return s ? [...s.querySelectorAll('.dci-status')].map(x => x.textContent.trim()).filter(Boolean) : null; }})()")
        out['ent2'] = pg.evaluate("(() => { const a = [...window.__S.artists.values()].find(x => x.name === 'Kranich Musikverlag'); return a ? [a.mbid || '', a.status, a.entityType || '', JSON.stringify(a.candidates || []).slice(0, 300), a.searchName || '', a.companyName || '', a.error || ''] : null; })()")
        out['plan'] = pg.evaluate(f"(window.__S.plan || []).filter(it => JSON.stringify(it).includes('{K}')).map(it => JSON.stringify(it).slice(0, 300))")
        H.stage_click(pg, least=2500)
        pg.evaluate("document.querySelectorAll('.dci-subdlg button').forEach(b => { if (/^no$|nein|not now/i.test(b.textContent.trim())) b.click(); })")
        H.settle(pg, 800)
        out['log'] = pg.evaluate("[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9)).slice(-6)")
        out['staged'] = pg.evaluate(f"""MB.relationshipEditor.state.added.filter(r => [r.entity0, r.entity1].some(e => e && e.gid === '{K}'))
          .map(r => [r.linkTypeID, (r.entity0.gid === '{K}' ? r.entity1 : r.entity0).gid, (r.entity0.gid === '{K}' ? r.entity1 : r.entity0).entityType])""")
        return out
    def act2(pg):
        out = {}
        pg.evaluate(f"(() => {{ const s = {SEC}; const b = s && s.querySelector('[data-act=name-use][data-mbid=\"{K}\"]'); if (b) b.click(); }})()")
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        # (the publisher's writers looked up after it is linked – a request of its own; under load it takes a while)
        try:
            H.wait_for(pg, f"(() => {{ const s = {SEC}; return !!s && [...s.querySelectorAll('.dci-status')].some(x => /no work/.test(x.textContent)); }})()", 20)
        except Exception:
            pass
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        out['rows'] = pg.evaluate(ROWS)
        out['status'] = pg.evaluate(f"(() => {{ const s = {SEC}; return s ? [...s.querySelectorAll('.dci-status')].map(x => x.textContent.trim()).filter(Boolean) : null; }})()")
        out['sum'] = pg.evaluate("(document.querySelector('[data-el=sum-locked]') || { getAttribute: () => '' }).getAttribute('aria-label') || ''")
        return out
    results = []
    try:
        with sync_playwright() as p:
            o = bc3222(p, 'https://lenaholt.bandcamp.com/album/testalbum', CREDITS, '', titles=['Song One', 'Song Two'], band='Lena Holt', act=act)
            o2 = bc3222(p, 'https://lenaholt.bandcamp.com/album/testalbum', 'Recorded at Studio Nordlicht 2026.\nPublished by Kranich Musikverlag.', '',
                        titles=['Song One', 'Song Two'], band='Lena Holt', act=act2)
    finally:
        H.COMPANIES.pop(3540, None)
    a = o['act']
    for k, v in a.items():
        print(k, v)
    print('errs', o['errs'])
    results.append(bool(a['ask']) and 'yh-pub' in a['ask'] and [r[1:] for r in a['rows']] == [['work', '1,2', True]] and a['ent2'][0] == K and not o['errs'])
    results.append([208, H.WORK1, 'work'] in a['staged'])
    c = o2['act']
    print('C)', c, o2['errs'])
    results.append([r[1:] for r in c['rows']] == [['work', '', False]] and any('no work: no writer has this publisher' in x for x in c['status']) and not o2['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_bluedash3357():
    """Credits Importer 3.357.0 (collected items F-RUNONLABELS, F-PHOTONOTES, F-MIXBY, F-DURINGFEST, F-EVENTSTAFF, F-BANDHEAD, F-POEMLYR, F-FRAGQUOTE;
    decided 2026-12-21) – the dashboard, a Bandcamp album written as "The Blue Shroud" is (own words, names made up; the text of bluetext3357), track 1
    named with two works by Pachelbel and Handel, MusicBrainz has those works:
    A) The rows: photography of Jan Roth credited "live at Kranich-Festival" with 2018, of Eva Stern "photo of the band" with 2019; the mix of Max Weller
       with April 10–11, 2019, of Ole Brandt with May 2–3, 2019; Hamburg mixed in; the studio recorded at; Mette Holm asks (poem); nothing not recognized.
    B) One hint of a festival: Kranich Festival Hamburg (not "Festival director", not the photographer's Kranich-Festival); the date pool without 2018 and
       without a year 2019 alone (the photographers' years).
    C) Track 1's work: "quotes music from" Canon in D and Lascia ch’io pianga – offered to confirm (✓).
    D) The rules off: as 3.356.0 – the lines not recognized, no quotations."""
    CREDITS = ('Nordlicht Ensemble\n\nAnna Berg: Voice, Director\nTom Ries: Voice\nKai Lund: Voice\n\nComposition by Anna Berg (GEMA). Recorded March 3, 4, 2019, during '
               'the Kranich Festival Hamburg organised by the North Music Foundation at the Ludwig Weber Concert Studio of North Radio. Festival director: Paul '
               'Wiese, Curator: Lea Sommer, Coordination: Ida Krone. Recording engineers: Max Weller and Jonas Pohl. Mixed by Max Weller and Jonas Pohl, Hamburg, '
               'April 10, 11, 2019, and by Ole Brandt, May 2, 3, 2019. Liner notes: Anna Berg, Lea Sommer Photos: Nina Falk (Portrait Anna Berg), Jan Roth (live at '
               'Kranich-Festival 2018), Eva Stern (photo of the band, 2019) Cover art and graphic design: Lukas Mohr. Produced by Anna Berg.')
    ABOUT = ('Anna Berg weaves baroque music and a poem by the Danish writer Mette Holm into the piece. She has turned the poem into songs for the singer Tom '
             'Ries. Fragments of compositions by Johann Pachelbel and G.F. Handel are woven into the work.')
    TITLES = ['Trailer (Part 2 *** J. Pachelbel, “Canon in D” *** G.F. Handel “Lascia ch’io pianga”)', 'Nordlicht']
    PA, HA = H.uid('5a5a5a5a', 3571), H.uid('5a5a5a5a', 3572)
    CW, LW = H.uid('cccccccc', 3571), H.uid('cccccccc', 3572)
    lts0 = dict(H.LTS)
    H.lt(1050, 'c8283596-6ad1-4e09-8d49-3a7f7a1b1050', 'musical quotation', 'work', 'work', ())
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    ws0 = list(H.WORK_SEARCH)
    comp = lambda g, n: [{'target-type': 'artist', 'type': 'composer', 'artist': {'id': g, 'name': n}}]  # noqa: E731
    H.WORK_SEARCH[:] = [{'id': CW, 'title': 'Canon in D', 'aliases': [], 'relations': comp(PA, 'Johann Pachelbel')},
                        {'id': LW, 'title': 'Lascia ch’io pianga', 'aliases': [], 'relations': comp(HA, 'Georg Friedrich Händel')}]
    H.JS_WORKS.update({CW: (73571, 'Canon in D'), LW: (73572, 'Lascia ch’io pianga')})
    ROWS = """() => window.__S.rows.filter(r => r.level !== 'skip' && /photo|mix|poem|recorded at/i.test(r.raw)).map(r => [(window.__S.artists.get(r.artistKey) || {}).name, r.raw,
      r.roleCredit || '', r.date ? [r.date.by, r.date.bm || '', r.date.bd || '', r.date.ed || ''].join('-') : '', (r.notes || []).includes('askType') || !!r.askType])"""

    def act(pg):
        H.settle(pg, 2500)
        return {'rows': pg.evaluate(ROWS), 'fest': pg.evaluate("(window.__S.festivals || []).map(f => f.name)"),
                'sugg': pg.evaluate("[...document.querySelectorAll('.dci-mx-arrsugg')].map(n => n.textContent.replace(/\\s+/g, ' ').trim())")}
    results = []
    try:
        with sync_playwright() as p:
            o = bc3222(p, 'https://nordlicht.bandcamp.com/album/testalbum', CREDITS, ABOUT, titles=TITLES, band='Anna Berg', act=act)
            off = bc3222(p, 'https://nordlicht.bandcamp.com/album/testalbum', CREDITS, ABOUT, titles=TITLES, band='Anna Berg', act=act,
                         off=['S269', 'S277', 'S849', 'S378', 'S056', 'S087', 'S873', 'Q009'])
    finally:
        H.WORK_SEARCH[:] = ws0
        H.LTS.clear()
        H.LTS.update(lts0)
        H.LINKED['link_type'] = {str(k2): v for k2, v in H.LTS.items()}
    a = o['act']
    for k in ('rows', 'fest', 'sugg'):
        print(k, a[k])
    print('unrec', o['unrec'], 'pool', o['pool'], o['errs'])
    rows = {(r[0], r[1]): r[2:] for r in a['rows']}
    results.append(rows.get(('Jan Roth', 'Photos')) == ['live at Kranich-Festival', '2018---', False] and rows.get(('Eva Stern', 'Photos')) == ['photo of the band', '2019---', False]
                   and rows.get(('Max Weller', 'Mixed By'), [''])[1] == '2019-4-10-11' and rows.get(('Ole Brandt', 'Mixed By'), [''])[1] == '2019-5-2-3'
                   and ('Hamburg', 'Mixed In') in rows and ('Ludwig Weber Concert Studio of North Radio', 'Recorded At') in rows
                   and rows.get(('Mette Holm', 'Poem'), [0, 0, False])[2] is True and not o['unrec'] and not o['errs'])
    years = [x[0] for x in o['pool']]
    results.append(a['fest'] == ['Kranich Festival Hamburg'] and not any(y.startswith('2018') for y in years) and '2019--' not in years)
    results.append(any('Canon in D' in x for x in a['sugg']) and any('Lascia' in x for x in a['sugg']))
    b = off['act']
    print('D)', off['unrec'], b['fest'])
    results.append(len(off['unrec']) >= 3 and not b['sugg'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_taildash3359():
    """Credits Importer 3.359.0 (collected items F-NAMEDATE, F-NAMETAIL, F-BYATCITY, F-NOTAPLACE, F-FEATLINE, F-HANDLEVEL; decided 2026-12-23) – the dashboard with the
    script's own defaults (no switch of the test environment), names made up, a Bandcamp album:
    A) The names without what stands after them; "mixed in Berlin", "mastered at Tonstudio Nord", the companies of a person held on Skip with "Take anyway", their
       lines among those left out; the town of a photographer and a country alone left out (origin); the date of the recording in the date matrix.
    B) "Studio assistant: X" not recognized – no place; "Audio editing: X" editor credited "audio editing"; "featuring X (saxophone)" the instrument.
    C) S262: the studio after a name held on Skip where another place of that work is named.
    E) The same in Discogs notes: a person's company held on Skip there too (until 3.358.0 active).
    D) F-HANDLEVEL (S482): "Additional production" set to the release by hand stays there when the import is repeated with the changes kept."""
    CREDITS = ('Mixed by Ann Lee, Berlin, Germany\nMastered by Bo Ek, Tonstudio Nord, Hamburg\nDesign by Cam Fox at Remake Design\nPhotos by Dee Gray, Berlin\n'
               'Recorded by Eli Hart, March 2019\nArranged by Fay Ives, USA\nStudio assistant: Gus Jory\nAudio editing: Hal King\nfeaturing Ida Lund (saxophone)')
    ROWS = """window.__S.rows.map(r => [(window.__S.artists.get(r.artistKey) || {}).name, (r.types || [])[0] || '', r.level, r.roleCredit || '', !!r.uncrOff].join('|'))"""
    keep = {k: getattr(H, k) for k in ('SHORT_Q', 'JOIN_DATES', 'LEFTOUT_LOOK', 'DATE_WHOLE', 'DM_COLS')}

    def rows(pg):
        return pg.evaluate(ROWS)

    def byhand(pg):
        a = rows(pg)
        pg.evaluate("window.__S.rows.filter(r => /additional/i.test(r.raw)).forEach(r => { r.level = 'release'; r.levelTouched = true; })")
        n = pg.evaluate("[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length")
        pg.click('[data-el=source] [data-act=repeat-open]')
        H.settle(pg, 200)
        pg.evaluate("document.querySelector('[data-el=repeat] input[data-f=repeat-keep][value=keep]').click()")
        pg.click('[data-el=repeat] [data-act=repeat-do]')
        H.wait_for(pg, f"[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length > {n}", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 300)
        return a, rows(pg)
    results = []
    url = 'https://testband.bandcamp.com/album/testalbum'
    try:
        for k in keep:
            setattr(H, k, None)
        with sync_playwright() as p:
            a = bc3222(p, url, CREDITS, act=rows)
            c = bc3222(p, url, 'Mixed at Haus Ost, Leipzig\nMixed by Ann Lee, Tonstudio Nord', act=rows)
            d = bc3222(p, url, 'Produced by Tom Field\nAdditional production by Ann Lee', act=byhand)
            orig = H.discogs_release

            def notes_rel():
                r = orig()
                r['notes'] = 'Design by Ann Lee for Studio Nordlicht\nMixed by Bo Ek for Nordlicht Records\nMastered by Cam Fox, Tonstudio Nord, Berlin'
                r['companies'] = []
                return r
            main0 = H.MAIN
            H.discogs_release = notes_rel
            H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
            try:
                b = p.chromium.launch(args=H.LAUNCH_ARGS)
                pg, e_errs = H.open_mb_edit(H.new_context(b), companion=False)
                pg.wait_for_selector('#dci-open', timeout=20000)
                H.open_dashboard(pg)
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
                H.wait_still(pg, "document.body.innerHTML", 10, 400)
                e = rows(pg)
                b.close()
            finally:
                H.discogs_release, H.MAIN = orig, main0
    finally:
        for k, v in keep.items():
            setattr(H, k, v)
    got = a['act']
    print('A)', *got, sep='\n   ')
    print('unrec', a['unrec'], 'ign', a['ign'], 'pool', a['pool'], a['errs'])
    print('C)', c['act'], '\nD)', d['act'])
    want = ['Ann Lee|mix|recording||false', 'Berlin|mixed in|recording||false', 'Bo Ek|mastering|release||false', 'Tonstudio Nord|mastered at|release||false',
            'Remake Design|design|skip||true', 'Dee Gray|photography|release||false', 'Eli Hart|recording|recording||false', 'Hal King|editor|recording|audio editing|false',
            'Ida Lund|instrument|recording||false']
    names = {x.split('|')[0] for x in got}
    results.append(all(w in got for w in want) and names == {'Ann Lee', 'Berlin', 'Bo Ek', 'Tonstudio Nord', 'Cam Fox', 'Remake Design', 'Dee Gray', 'Eli Hart', 'Fay Ives', 'Hal King', 'Ida Lund'})
    results.append(['Berlin', 'origin'] in a['ign'] and ['USA', 'origin'] in a['ign'] and ['Design by Cam Fox at Remake Design', 'personCompanyFor'] in a['ign']
                   and a['unrec'] == ['Studio assistant: Gus Jory'] and any(x[0].startswith('2019-3') for x in a['pool']) and not a['errs'])
    results.append('Haus Ost|mixed at|recording||false' in c['act'] and 'Tonstudio Nord|mixed at|skip||true' in c['act'])
    results.append('Ann Lee|producer|recording||false' in d['act'][0] and 'Ann Lee|producer|release||false' in d['act'][1] and 'Tom Field|producer|recording||false' in d['act'][1] and not d['errs'])
    print('E)', e)
    results.append(all(x in e for x in ('Studio Nordlicht|design|skip||true', 'Nordlicht Records|mixed for|skip||true', 'Tonstudio Nord|mastered at|release||false', 'Cam Fox|mastering|release||false')) and not e_errs)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_trackdash3360():
    """Credits Importer 3.360.0 (collected items F-TRACKFORMS, F-PLACETRACKS, F-PCTRACKS, F-MEDIUMROLE, F-ADDPRODLEVEL; decided 2026-12-23) – the dashboard with the
    script's own defaults, names made up:
    A) A Bandcamp album: two studios each on its tracks, ℗ of two labels each on its tracks with its year (the date matrix), "(except 2)", "on tracks 1 and 3 by".
    B) Discogs notes of an LP with the positions A1 – B2: "side A", "(except B2)", "(tracks A1, B1) and … (A2, B2)".
    C) A CD: "Vinyl mastering", "LP mastered by", "Direct metal mastering" held on Skip with "Take" (S026, S968); "CD mastering", "Pressed by" active.
    D) Digital Media: "CD mastering", "Pressed by", "Manufactured by", "Printed by", "Glass mastered at" on Skip, "Distributed by" active; on the vinyl of B) "Vinyl
       mastering" and "Pressed by" active.
    E) S482: "Additional production" beside an executive producer on the recordings, as the producer."""
    ROWS = """window.__S.rows.map(r => [(window.__S.artists.get(r.artistKey) || {}).name, (r.types || [])[0] || '', r.level, [...(r.tracks || [])].sort((a, b) => a - b).map(i => i + 1).join(','), !!r.uncrOff].join('|'))"""
    CELLS = """((window.__S.dm || {}).cells || []).map(c => { const d = window.__S.datePool.find(x => x.id === c.date) || {}; return [c.col, (d.begin || {}).year,
      (c.tgs || []).map(id => [...(((window.__S.trackPool || []).find(t => t.id === id) || {}).tracks || [])].map(i => i + 1).sort((a, b) => a - b).join(',')).join('/')].join('|'); })"""
    keep = {k: getattr(H, k) for k in ('SHORT_Q', 'JOIN_DATES', 'LEFTOUT_LOOK', 'DATE_WHOLE', 'DM_COLS')}
    url = 'https://testband.bandcamp.com/album/testalbum'
    MED = ('Vinyl mastering by Ann Lee\nLP mastered by Bo Ek\nDirect metal mastering: Cam Fox\nCD mastering by Dee Gray\nMastered by Eli Hart\nPressed by Pallas\nManufactured by Optimal\n'
           'Printed by Print Ost\nGlass mastered at Glas West\nDistributed by Nordvertrieb')
    results = []
    lts0 = dict(H.LTS)
    H.lt(867, 'fd841726-ba3c-47f7-af8e-6734ab6243ff', 'phonographic copyright', 'label', 'recording', ())
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    try:
        for k in keep:
            setattr(H, k, None)
        with sync_playwright() as p:
            act = lambda pg: (pg.evaluate(ROWS), pg.evaluate(CELLS))  # noqa: E731
            a = bc3222(p, url, 'Recorded at Tonstudio Nord (tracks 1, 3) and Studio West (2, 4)\n℗ 2026 Nordlicht Records (tracks 1, 3), ℗ 2020 Blue Barn (tracks 2, 4)\n'
                       'Guitar: Ann Lee (except 2)\nBass on tracks 1 and 3 by Bo Ek\nTracks 1 & 3 mixed by Cam Fox, 2 & 4 by Dee Gray', act=act)
            c = bc3222(p, url, MED, act=act, media_format='CD')
            d = bc3222(p, url, MED, act=act)
            e = bc3222(p, url, 'Produced by Ann Lee\nExecutive producer: Bo Ek\nAdditional production by Cam Fox', act=act)
            orig, main0, fmt0 = H.discogs_release, H.MAIN, H.MEDIA_FORMAT

            def lp():
                r = orig()
                r['notes'] = ('Recorded at Tonstudio Nord (tracks A1, B1) and Studio West (A2, B2).\nMixed by Ann Lee, side A.\nEdited by Bo Ek (except B2).\n'
                              'Vinyl mastering by Cam Fox.\nPressed by Pallas.')
                r['companies'], r['extraartists'] = [], []
                for k, t in enumerate(r['tracklist'][:4]):
                    t['position'], t['extraartists'] = ['A1', 'A2', 'B1', 'B2'][k], []
                return r
            H.discogs_release, H.MEDIA_FORMAT = lp, '12" Vinyl'
            H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
            try:
                b = p.chromium.launch(args=H.LAUNCH_ARGS)
                pg, b_errs = H.open_mb_edit(H.new_context(b), companion=False)
                pg.wait_for_selector('#dci-open', timeout=20000)
                H.open_dashboard(pg)
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
                H.wait_still(pg, "document.body.innerHTML", 10, 400)
                b2 = pg.evaluate(ROWS)
                b.close()
            finally:
                H.discogs_release, H.MAIN, H.MEDIA_FORMAT = orig, main0, fmt0
    finally:
        for k, v in keep.items():
            setattr(H, k, v)
        H.LTS.clear()
        H.LTS.update(lts0)
        H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    print('A)', a['act'], a['unrec'], a['errs'], '\nB)', b2, b_errs, '\nC)', c['act'][0], c['errs'], '\nD)', d['act'][0], d['errs'], '\nE)', e['act'][0])
    has = lambda rows, *xs: all(x in rows for x in xs)  # noqa: E731
    r, cells = a['act']
    results.append(has(r, 'Tonstudio Nord|recorded at|recording|1,3|false', 'Studio West|recorded at|recording|2,4|false', 'Nordlicht Records|phonographic copyright|recording|1,3|false',
                       'Blue Barn|phonographic copyright|recording|2,4|false', 'Ann Lee|instrument|recording|1,3,4|false', 'Bo Ek|instrument|recording|1,3|false',
                       'Cam Fox|mix|recording|1,3|false', 'Dee Gray|mix|recording|2,4|false') and 'copyright|2026|1,3' in cells and 'copyright|2020|2,4' in cells and not a['unrec'] and not a['errs'])
    results.append(has(b2, 'Tonstudio Nord|recorded at|recording|1,3|false', 'Studio West|recorded at|recording|2,4|false', 'Ann Lee|mix|recording|1,2|false', 'Bo Ek|editor|recording|1,2,3|false',
                       'Cam Fox|mastering|release|1,2,3,4|false', 'Pallas|pressed|release|1,2,3,4|false') and not b_errs)
    lv = lambda rows: {x.split('|')[0]: x.split('|')[2] for x in rows}  # noqa: E731
    results.append(lv(c['act'][0]) == {'Ann Lee': 'skip', 'Bo Ek': 'skip', 'Cam Fox': 'skip', 'Dee Gray': 'release', 'Eli Hart': 'release', 'Pallas': 'release', 'Optimal': 'release',
                                       'Print Ost': 'release', 'Glas West': 'release', 'Nordvertrieb': 'release'} and not c['errs'])
    results.append(lv(d['act'][0]) == {'Ann Lee': 'skip', 'Bo Ek': 'skip', 'Cam Fox': 'skip', 'Dee Gray': 'skip', 'Eli Hart': 'release', 'Pallas': 'skip', 'Optimal': 'skip', 'Print Ost': 'skip',
                                       'Glas West': 'skip', 'Nordvertrieb': 'release'} and not d['errs'])
    results.append(lv(e['act'][0]) == {'Ann Lee': 'recording', 'Bo Ek': 'release', 'Cam Fox': 'recording'})
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_rolesdash3361():
    """Credits Importer 3.361.0 (collected items F-SOUNDDESIGN, F-COPROD, F-EDITOR, F-TEXTMUSIC, F-IMPROVREC, F-ARTHOLDER; decided 2026-12-23) – the dashboard with the
    script's own defaults, names made up:
    A) A Bandcamp text: the types, levels, attributes and role credits of stage, sound and foreign design, co- and executive production, an infographic, "Music: A, Text: B",
       "Improvised and recorded by".
    B) Discogs: "Engineer [Editing]" the editor, "Engineer [Remastering]" the mastering (re), "Music By, Text By" composer and lyricist, "Design [Sound]"; "Editor" asked –
       the sound taken at once as a suggestion, the other answer miscellaneous support credited "editor".
    C) F-ARTHOLDER: the artwork and ℗ / © of one name, one entry – a person the artist, "Nord Atelier" the label, a name MusicBrainz has as a label the label (linked), one it
       has as an artist the artist; "As the label" / "As an artist instead" switch all rows, ℗ stays on the recordings; a name that also plays is the artist, without the switch.
    D) Discogs's notes: "Design by X" beside "© 2024 X" kept (until 3.360.0 lost), one entry."""
    ROWS = """window.__S.rows.map(r => { const a = window.__S.artists.get(r.artistKey) || {}; return [a.name, a.company ? 'label' : 'artist', (r.types || [])[0] || '', r.level, r.roleCredit || '', [...(r.flags || [])].join('+')].join('|'); })"""
    ENT = """(name) => { const gs = [...document.querySelectorAll('section.dci-group')].filter(x => ((x.querySelector('.dci-gname strong') || {}).textContent || '').trim() === name);
      return [gs.length, ...gs.map(g => ((g.querySelector('[data-el=artl]') || {}).textContent || '').replace(/\\s+/g, ' ').trim())]; }"""
    keep = {k: getattr(H, k) for k in ('SHORT_Q', 'JOIN_DATES', 'LEFTOUT_LOOK', 'DATE_WHOLE', 'DM_COLS')}
    url = 'https://testband.bandcamp.com/album/testalbum'
    lts0, search0 = dict(H.LTS), {k: list(v) for k, v in H.MB_SEARCH.items()}
    results = []
    H.lt(867, 'fd841726-ba3c-47f7-af8e-6734ab6243ff', 'phonographic copyright', 'label', 'recording', ())
    for i, name in ((1170, 'artwork'), (1171, 'design'), (1175, 'photography')):
        H.lt(i, H.uid('1aaa0000', i), name, 'label', 'release', ())
    LAB, ART = H.uid('1abe3361', 1), H.uid('dddd3361', 1)
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    TEXT = ('Stage design by Bo Ek\nSound design by Cam Fox\nBühnenbild: Dee Gray\nInfographic by Eli Moon\nCo-production by Finn Oak\nExecutive production by Gil Ash\n'
            'Music: Ann Lee, Text: Ida Orr\nImprovised and recorded by Hal Orr')
    HOLD = ('Design by Ann Lee\n© 2024 Ann Lee\nArtwork: Nord Atelier\n℗ 2024 Nord Atelier\nPhotos: Blue Moth\n© 2023 Blue Moth\nLayout: Red Fern\n© 2022 Red Fern\n'
            'Design by Cy Dee\nGuitar: Cy Dee\n© 2021 Cy Dee')
    try:
        for k in keep:
            setattr(H, k, None)
        H.MB_SEARCH['label'] = [*search0.get('label', []), {'id': LAB, 'name': 'Blue Moth', 'disambiguation': '', 'score': 100, 'aliases': []}]
        H.MB_SEARCH['artist'] = [*search0.get('artist', []), {'id': ART, 'name': 'Red Fern', 'disambiguation': '', 'score': 100, 'aliases': []}]
        NAMES = ('Ann Lee', 'Nord Atelier', 'Blue Moth', 'Red Fern', 'Cy Dee')

        def hold(pg):
            out = {'rows': pg.evaluate(ROWS), 'ent': {n: pg.evaluate(ENT, n) for n in NAMES}}
            for n in ('Ann Lee', 'Nord Atelier'):
                pg.evaluate("""(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => ((x.querySelector('.dci-gname strong') || {}).textContent || '').trim() === name);
                  g.querySelector('[data-act=artl-toggle]').click(); }""", n)
                H.wait_still(pg, 'document.body.innerHTML', 10, 250)
            out['rows2'] = pg.evaluate(ROWS)
            for n in ('Ann Lee', 'Nord Atelier'):
                pg.evaluate("""(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => ((x.querySelector('.dci-gname strong') || {}).textContent || '').trim() === name);
                  g.querySelector('[data-act=artl-toggle]').click(); }""", n)
                H.wait_still(pg, 'document.body.innerHTML', 10, 250)
            out['rows3'] = pg.evaluate(ROWS)
            return out
        with sync_playwright() as p:
            a = bc3222(p, url, TEXT, act=lambda pg: pg.evaluate(ROWS))
            c = bc3222(p, url, HOLD, act=hold)
            orig, main0 = H.discogs_release, H.MAIN
            CR = [('Ann Lee', 'Engineer [Editing]', 33611), ('Bo Ek', 'Engineer [Remastering]', 33612), ('Cam Fox', 'Music By, Text By', 33613), ('Dee Gray', 'Editor', 33614), ('Eli Moon', 'Design [Sound]', 33615)]

            def dg():
                r = orig()
                r['notes'], r['companies'] = 'Design by Finn Oak\n© 2024 Finn Oak', []
                r['extraartists'] = [{'name': n, 'anv': '', 'role': x, 'tracks': '', 'id': i, 'join': ''} for n, x, i in CR]
                for t in r['tracklist']:
                    t['extraartists'] = []
                return r
            H.discogs_release = dg
            H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
            try:
                b = p.chromium.launch(args=H.LAUNCH_ARGS)
                pg, b_errs = H.open_mb_edit(H.new_context(b), companion=False)
                pg.on('dialog', lambda d: d.accept())
                pg.wait_for_selector('#dci-open', timeout=20000)
                H.open_dashboard(pg)
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
                H.wait_still(pg, 'document.body.innerHTML', 10, 400)
                b1 = pg.evaluate(ROWS)
                ask = pg.evaluate("""() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Dee Gray');
                  return [...g.querySelectorAll('[data-act=type-pick], [data-act=pick-type]')].map(x => x.textContent.replace(/\\s+/g, ' ').trim()); }""")
                pg.evaluate("""() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Dee Gray');
                  [...g.querySelectorAll('[data-act=type-pick], [data-act=pick-type]')].find(x => /miscellaneous/.test(x.textContent)).click(); }""")
                H.wait_still(pg, 'document.body.innerHTML', 10, 300)
                b2 = pg.evaluate(ROWS)
                b.close()
            finally:
                H.discogs_release, H.MAIN = orig, main0
    finally:
        for k, v in keep.items():
            setattr(H, k, v)
        H.MB_SEARCH.clear()
        H.MB_SEARCH.update(search0)
        H.LTS.clear()
        H.LTS.update(lts0)
        H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    print('A)', a['act'], a['unrec'], a['errs'], '\nB)', b1, ask, '\n  ', [x for x in b2 if x.startswith('Dee')], b_errs, '\nC)', c['act'], c['errs'])
    has = lambda rows, *xs: all(x in rows for x in xs)  # noqa: E731
    results.append(has(a['act'], 'Bo Ek|artist|misc|release|stage design|', 'Cam Fox|artist|sound effects|release|sound design|', 'Dee Gray|artist|misc|release|stage design|',
                       'Finn Oak|artist|producer|recording||co', 'Gil Ash|artist|producer|release||executive', 'Ann Lee|artist|composer|work||', 'Ida Orr|artist|lyricist|work||',
                       'Hal Orr|artist|recording|recording||', 'Hal Orr|artist|performer|recording|improvised|')
                   and any(x.startswith('Eli Moon|artist|') and x.endswith('|release|infographic|') for x in a['act']) and not a['unrec'] and not a['errs'])
    results.append(has(b1, 'Ann Lee|artist|editor|recording||', 'Bo Ek|artist|mastering|release||re', 'Cam Fox|artist|composer|work||', 'Cam Fox|artist|lyricist|work||', 'Dee Gray|artist|editor|recording||',
                       'Eli Moon|artist|sound effects|release|sound design|') and len(ask) == 2 and any(x.startswith('Dee Gray|artist|misc|') and x.endswith('|editor|') for x in b2) and not b_errs)
    r, e = c['act']['rows'], c['act']['ent']
    results.append(all(e[n][0] == 1 for n in e) and has(r, 'Ann Lee|artist|design|release||', 'Ann Lee|artist|copyright|release||', 'Nord Atelier|label|artwork|release||',
                       'Nord Atelier|label|phonographic copyright|recording||', 'Blue Moth|label|photography|release||', 'Blue Moth|label|copyright|release||', 'Red Fern|artist|copyright|release||', 'Cy Dee|artist|copyright|release||',
                       'Cy Dee|artist|instrument|recording||') and 'nothing says it is a company' in e['Ann Lee'][1] and 'its name is a company' in e['Nord Atelier'][1]
                   and 'has a label of this name' in e['Blue Moth'][1] and 'has an artist of this name' in e['Red Fern'][1] and e['Cy Dee'][1] == '' and not c['errs'])
    r2 = c['act']['rows2']
    results.append(has(r2, 'Ann Lee|label|design|release||', 'Ann Lee|label|copyright|release||', 'Nord Atelier|artist|artwork|release||', 'Nord Atelier|artist|phonographic copyright|recording||') and not any(x.startswith('Ann Lee|artist') for x in r2)
                   and sorted(c['act']['rows3']) == sorted(r))
    results.append(has(b1, 'Finn Oak|artist|design|release||', 'Finn Oak|artist|copyright|release||'))
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_datesdash3362():
    """Credits Importer 3.362.0 (collected items F-DAYINPERIOD, F-DECADETRACKS, F-DATELINE, F-TITLEBRACKETS, F-PARTCREDIT; decided 2026-12-23) – the dashboard with the script's
    own defaults, names made up:
    A) F-DAYINPERIOD (S841): "November 27-30, 2016" and "November 30, 2016", both for the whole release: the release keeps the period (until 3.361.0 only the 30th); a day of a
       named track goes to that track; 2016 beside November 27-30 still gives way.
    B) F-DECADETRACKS (D051): "Track 2 recorded in the late 1970s": 1970–1979 on track 2; the line, and "Mixed in the late 1990s", not listed as not recognized.
    C) F-TITLEBRACKETS (S869, S308): names in brackets behind the titles – without evidence no question, the hint only; with a player of that name one question for the list,
       "Composers" gives the works their composers, all tracks of the list; "No relationship" keeps the hint and is kept for the release.
    D) A classical list (Q023, Q024): the names beside the titles answered once ("Lyricists").
    E) S064: the year of "Band photo © 2019 X" is no date of the ©; a part of an edition ("Photography (booklet)") on a digital release on Skip, "Front cover" on the release."""
    ROWS = """window.__S.rows.map(r => { const a = window.__S.artists.get(r.artistKey) || {}; return [a.name, (r.types || [])[0] || '', r.level, r.roleCredit || '', [...r.tracks].map(i => i + 1).join(',')].join('|'); })"""
    CELLS = """((window.__S.dm || {}).cells || []).map(c => { const d = window.__S.datePool.find(x => x.id === c.date) || {}; const f = (y) => y ? [y.year, y.month, y.day].filter(Boolean).join('-') : '';
      return [c.col, f(d.begin) + (f(d.end) && f(d.end) !== f(d.begin) ? '…' + f(d.end) : ''), c.rel ? 'REL' : '',
        (c.tgs || []).map(id => [...(((window.__S.trackPool || []).find(t => t.id === id) || {}).tracks || [])].map(i => i + 1).join(',')).join('+')].join('|'); })"""
    UNREC = "((window.__S.release || {}).unrecognized || []).map(String)"
    HINT = "[...document.querySelectorAll('.dci-tcomp-hint')].map(x => x.innerText.replace(/\\s+/g, ' ').trim())"
    keep = {k: getattr(H, k) for k in ('SHORT_Q', 'JOIN_DATES', 'LEFTOUT_LOOK', 'DATE_WHOLE', 'DM_COLS')}
    url = 'https://testband.bandcamp.com/album/testalbum'
    T4 = ['Alpha', 'Beta', 'Gamma', 'Delta']
    LIST = '1. Alpha (Ann Lee) 3:45\n2. Beta (Bo Ek) 4:10\n3. Gamma (%s) 5:00\n4. Delta 6:00\n'
    lts0 = dict(H.LTS)
    results = []
    for i, name in ((1170, 'artwork'), (1171, 'design'), (1175, 'photography')):
        H.lt(i, H.uid('1aaa0000', i), name, 'label', 'release', ())
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    try:
        for k in keep:
            setattr(H, k, None)

        def grab(pg):
            return {'rows': pg.evaluate(ROWS), 'cells': pg.evaluate(CELLS), 'un': pg.evaluate(UNREC), 'hint': pg.evaluate(HINT)}

        def answer(sel, wait):
            def act(pg):
                out = {'before': grab(pg)}
                pg.evaluate("(s) => { const b = document.querySelector(s); if (b) b.click(); }", sel)
                pg.wait_for_timeout(wait)
                H.wait_still(pg, 'document.body.innerHTML', 10, 400)
                return {**out, **grab(pg), 'kept': pg.evaluate("localStorage.getItem('dci-tcomp-answers')")}
            return act
        with sync_playwright() as p:
            a = [bc3222(p, url, t, act=grab) for t in ('Recorded November 27-30, 2016 at Studio Nord\nGuitar: Bo Ek\nLive recording November 30, 2016',
                                                      'Recorded November 27-30, 2016 at Studio Nord\nTrack 2 recorded November 30, 2016\nGuitar: Bo Ek',
                                                      'Recorded in 2016 at Studio Nord\nRecorded November 27-30, 2016\nGuitar: Bo Ek')]
            b = bc3222(p, url, 'Track 2 recorded in the late 1970s by Ann Lee\nMixed in the late 1990s\nGuitar: Cam Fox', act=grab)
            c0 = bc3222(p, url, LIST % 'Blue Night' + 'Guitar: Cam Fox', titles=T4, act=grab)
            c1 = bc3222(p, url, LIST % 'Ann Lee' + 'Ann Lee: guitar\nBo Ek: bass', titles=T4, act=answer('[data-act=tcomp-answer][data-role=composer]', 5000))
            c2 = bc3222(p, url, LIST % 'Ann Lee' + 'Ann Lee: guitar\nBo Ek: bass', titles=T4, act=answer('[data-act=tcomp-answer][data-role=none]', 1200))
            d = bc3222(p, url, 'Ludwig van Beethoven (1770-1827)\n1. Alpha (Paul Verlaine) 3:45\n2. Beta (Victor Hugo) 4:10\n3. Gamma 5:00\n4. Delta 6:00', titles=T4,
                       act=answer('[data-act=beside-answer][data-role=lyricist]', 1500))
            e = bc3222(p, url, 'Band photo © 2019 Ann Lee\nFront cover: Bo Ek\nPhotography (booklet): Cam Fox\n© 2020 Nordlicht Records\nGuitar: Dee Gray', act=grab)
        cells = [x['act']['cells'] for x in a]
        print('A)', cells)
        rel = [[y.split('|')[1] for y in x if '|REL|' in y] for x in cells]
        results.append(rel[0] == ['2016-11-27…2016-11-30'] and rel[1] == ['2016-11-27…2016-11-30'] and any('|2016-11-30|' in y and y.endswith('|2') for y in cells[1]) and rel[2] == ['2016-11-27…2016-11-30'])
        print('B)', b['act']['cells'], b['act']['un'], b['act']['rows'])
        results.append(any('|1970…1979|' in y and y.endswith('|2') for y in b['act']['cells']) and any('1990…1999' in y for y in b['act']['cells']) and not b['act']['un'])
        print('C0)', c0['act']['hint'], [r for r in c0['act']['rows'] if 'composer' in r])
        print('C1)', c1['act']['before']['hint'], '→', c1['act']['hint'], [r for r in c1['act']['rows'] if 'composer' in r], c1['act']['kept'])
        print('C2)', c2['act']['hint'], [r for r in c2['act']['rows'] if 'composer' in r], c2['act']['kept'])
        comp = [r for r in c1['act']['rows'] if '|composer|work|' in r]
        results.append(not any('?' in h for h in c0['act']['hint']) and len(c0['act']['hint']) == 1 and not [r for r in c0['act']['rows'] if 'composer' in r])
        results.append(any('?' in h for h in c1['act']['before']['hint']) and sorted(r.split('|')[0] + r.split('|')[4] for r in comp) == ['Ann Lee1,3', 'Bo Ek2'] and '"composer"' in (c1['act']['kept'] or ''))
        results.append(not [r for r in c2['act']['rows'] if 'composer' in r] and '"none"' in (c2['act']['kept'] or '') and len(c2['act']['hint']) == 1)
        print('D)', d['act']['before']['hint'], '→', d['act']['rows'])
        lyr = [r for r in d['act']['rows'] if '|lyricist|work|' in r]
        results.append(sorted(r.split('|')[0] for r in lyr) == ['Paul Verlaine', 'Victor Hugo'])
        print('E)', e['act']['rows'], e['act']['cells'])
        results.append('Ann Lee|photography|release|band photo|1,2,3,4' in e['act']['rows'] and 'Bo Ek|artwork|release|front cover|1,2,3,4' in e['act']['rows']
                       and 'Cam Fox|photography|skip|booklet photography|1,2,3,4' in e['act']['rows'] and not any('2019' in x for x in e['act']['cells']) and any('2020' in x for x in e['act']['cells']))
        errs = [x['errs'] for x in (*a, b, c0, c1, c2, d, e)]
        results.append(not any(errs))
        if any(errs):
            print('Fehler:', errs)
    finally:
        for k, v in keep.items():
            setattr(H, k, v)
        H.LTS.clear()
        H.LTS.update(lts0)
        H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_leftoutnames3364():
    """Credits Importer 3.364.0 (F-LEFTOUTNAMES, found by F-TESTDEFAULTS; rules S835, S026, S968): a line left out with several names, with the script's own list of these lines.
    A) "Vinyl LP mastering by Ann Lee at Lee Studio" on a digital release: the text as written, a button at each of the two names – until 3.363.0 the markup of the first
       button stood in the line (the second name was looked for in it); one name within the other ("Lee", "Ann Lee") each at its own place.
    B) A name left out by its button: "＋ Add" takes the other one only; the text stays."""
    look0 = H.LEFTOUT_LOOK
    TEXT = 'Vinyl LP mastering by Ann Lee at Lee Studio\nVinyl LP mastering by Bo Ek & Cam <Fox> Moor\nGuitar: Dee Gray'
    LINES = """[...document.querySelectorAll('.dci-ign-line')].map(li => [li.querySelector('.dci-ign-text').textContent, [...li.querySelectorAll('.dci-ign-piece')].map(b => [b.textContent, b.getAttribute('aria-pressed')]),
      (li.querySelector('.dci-ign-add') || {}).textContent || '', (li.querySelector('[data-el=ign-preview]') || {}).textContent || ''])"""

    def act(pg):
        H.settle(pg, 600)
        pg.evaluate("document.querySelector('.dci-ignored').open = true")
        out = {'a': pg.evaluate(LINES)}
        pg.evaluate("document.querySelectorAll('.dci-ign-line .dci-ign-piece')[0].click()")
        H.settle(pg, 300)
        pg.evaluate("document.querySelector('.dci-ignored').open = true")
        out['b'] = pg.evaluate(LINES)
        return out
    try:
        H.LEFTOUT_LOOK = None
        with sync_playwright() as p:
            o = bc3222(p, 'https://testband.bandcamp.com/album/testalbum', TEXT, act=act)
    finally:
        H.LEFTOUT_LOOK = look0
    a = {x[0]: x[1:] for x in o['act']['a']}
    b = {x[0]: x[1:] for x in o['act']['b']}
    one = 'Vinyl LP mastering by Ann Lee at Lee Studio'
    print('A)', o['act']['a'])
    print('B)', o['act']['b'])
    results = [[x[0] for x in (a.get(one) or [[]])[0]] == ['Ann Lee', 'Lee Studio'] and any(t.startswith('Vinyl LP mastering by Bo Ek') and 'data-' not in t for t in a) and not any('data-' in t or 'dci-' in t for t in a),
               one in b and [x[1] for x in b[one][0]] == ['false', 'true'] and 'Ann Lee' not in b[one][2] and 'Lee Studio' in b[one][2], not o['errs']]
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_bandpage3366():
    """Credits Importer 3.366.0 (F-SUBJECTWRITTEN, F-LINEUPDASH, F-HANDLE, reported 2026-12-31) – a Bandcamp page as reported (own names; the release's title a track's too) in the dashboard:
    the members of the band with what they play, the band as writer (work), recording; mix and mastering with their studio; the cover's artist once – nothing not recognized, no entry "@…"."""
    TEXT = """Dead Harbour:
Otto Lind - synthesizer
Rena Falk - drums and vocals

Rapture was written by Dead Harbour

Recorded by Dead Harbour
Mixed, and mastered by Marlo Winter at Pale Noise Studio

Cover art by Celia Krone / @celia_krone"""
    title0, ac0 = H.REL_TITLE, list(H.RELEASE_AC)
    H.REL_TITLE = 'Rapture'
    H.RELEASE_AC[:] = [(H.uid('a5a5a5a5', 1), 'Dead Harbour', 'Dead Harbour', '', 'Group')]
    try:
        with sync_playwright() as p:
            o = bc3222(p, 'https://testband.bandcamp.com/album/testalbum', TEXT, titles=['Rapture', 'Beta Two'], band='Dead Harbour')
    finally:
        H.REL_TITLE = title0
        H.RELEASE_AC[:] = ac0
    rows = [(r[0], r[2], r[3], r[5]) for r in o['rows']]
    for r in rows:
        print('  ', r)
    print(o['unrec'], o['ign'], o['errs'])
    has = lambda n, t, l: any(r[0] == n and t in r[1].split('/') and r[2] == l for r in rows)  # noqa: E731
    results = [('Otto Lind', 'instrument', 'recording', 'synthesizer') in rows and has('Rena Falk', 'instrument', 'recording') and has('Rena Falk', 'vocal', 'recording'),
               has('Dead Harbour', 'writer', 'work') and has('Dead Harbour', 'recording', 'recording') and not any(r[0] == 'Dead Harbour' and r[1] in ('instrument', 'vocal') for r in rows),
               has('Marlo Winter', 'mix', 'recording') and has('Pale Noise Studio', 'mixed at', 'recording') and sum(r[0] == 'Celia Krone' for r in rows) == 1,
               not o['unrec'] and not any('@' in str(k) for k in o['insts']) and not o['errs']]
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_bracketone3367():
    """Credits Importer 3.367.0 (F-BRACKETONE, decided 2026-12-31; rule S262) – a Bandcamp page in the dashboard; MusicBrainz has an area Leeds, none "Waterflower":
    A) "Mixed by Ann Lee (Waterflower)" and "Mastering: Bo Ek (Waterflower)": the same button at both ("Place"), mixed at and mastered at Waterflower; "Recorded by Cam Moor (Leeds)",
       "Engineer: Dee Gray (Leeds)": recorded in, engineered in Leeds, no button – looked up once.
    B) What the release has under that name decides: "Waterflower - synthesizer" on it: "Artist" ("this release has that name as such"), no place; the release's artist: "Artist"; a place of the
       credits: "Place", its label "Label". A click by hand is that person's alone: Ann Lee's "Artist" takes "mixed at" back, Bo Ek's "mastered at"
       stays (until 3.366.0 the first person decided for both).
    C) MusicBrainz too busy for the area: no town – asked at the entry; a message says so ("Repeat import")."""
    s0 = {k: list(v) for k, v in H.MB_SEARCH.items()}
    ac0 = list(H.RELEASE_AC)
    H.MB_SEARCH['area'] = [{'id': H.uid('a7a7a7a7', 1), 'name': 'Leeds', 'type': 'City', 'disambiguation': '', 'score': 100}]
    SEE = """() => { const S = window.__S; const nm = (r) => (S.artists.get(r.artistKey) || {}).name; return {
      kinds: Object.fromEntries([...document.querySelectorAll('[data-el=affil-note]')].map(n => [n.closest('section.dci-group').querySelector('.dci-gname strong').textContent.trim(), [n.querySelector('[data-act=affil-kind]').textContent.trim(), /this release has that name as such/.test(n.textContent)]])),
      rows: S.rows.map(r => [nm(r), (r.types || []).join('/'), r.level]), msg: [...document.querySelectorAll('.dci-msg')].map(m => m.textContent.replace(/\\s+/g, ' ').trim()).filter(t => /busy/.test(t)),
      log: [...document.querySelectorAll('#dci-log li')].map(l => l.textContent.slice(9)).filter(t => /in brackets/.test(t)) }; }"""

    def go(p, text, act=None, busy=()):
        H.WS_BUSY[:] = [list(x) for x in busy]

        def see(pg):
            H.settle(pg, 500)
            if busy:
                H.wait_for(pg, "[...document.querySelectorAll('.dci-msg')].some(m => /busy/.test(m.textContent))", 60)
            pg.evaluate("[...document.querySelectorAll('section.dci-group')].forEach(g => g.classList.remove('dci-folded'))")
            out = {'a': pg.evaluate(SEE)}
            if act:
                pg.evaluate("document.querySelector('[data-act=affil-kind]').click()")
                H.settle(pg, 700)
                out['b'] = pg.evaluate(SEE)
            return out
        try:
            o = bc3222(p, 'https://testband.bandcamp.com/album/testalbum', text, act=see)
        finally:
            H.WS_BUSY[:] = []
        return o['act'], o['errs']
    main0 = H.MAIN
    try:
        with sync_playwright() as p:
            a, e1 = go(p, 'Mixed by Ann Lee (Waterflower)\nMastering: Bo Ek (Waterflower)\nRecorded by Cam Moor (Leeds)\nEngineer: Dee Gray (Leeds)', act=True)
            b, e2 = go(p, 'Waterflower - synthesizer\nMixed by Ann Lee (Waterflower)')
            H.RELEASE_AC[:] = [(H.uid('a5a5a5a5', 2), 'Waterflower', 'Waterflower', '', 'Group')]
            c, e3 = go(p, 'Mixing: Ann Lee (Waterflower)')
            H.RELEASE_AC[:] = ac0
            d, e4 = go(p, 'Recorded at Waterflower, Berlin\nMixed by Ann Lee (Waterflower)')
            H.MAIN = main0.replace('const MB_BUSY_WAITS = [2, 4, 8, 16, 30, 30, 30];', 'const MB_BUSY_WAITS = [1, 1, 1, 1, 1, 1, 1];', 1)
            f, e5 = go(p, 'Mixed by Ann Lee (Leeds)', busy=[[r'^/ws/2/area\?query', 999, 503, 0, 'search-shed']])
    finally:
        H.MAIN = main0
        H.RELEASE_AC[:] = ac0
        H.MB_SEARCH.clear()
        H.MB_SEARCH.update(s0)
    for n, x in zip('abcdf', (a, b, c, d, f)):
        print(n, x)
    has = lambda o, *r: list(r) in o['rows']  # noqa: E731
    k = lambda o: {n: v[0] for n, v in o['kinds'].items()}  # noqa: E731
    results = [k(a['a']) == {'Ann Lee': 'Place', 'Bo Ek': 'Place'} and has(a['a'], 'Waterflower', 'mixed at', 'recording') and has(a['a'], 'Waterflower', 'mastered at', 'release')
               and has(a['a'], 'Leeds', 'recorded in', 'recording') and sum(r[0] == 'Leeds' for r in a['a']['rows']) == 2 and len(a['a']['log']) == 2,
               k(a['b']) == {'Ann Lee': 'Artist', 'Bo Ek': 'Place'} and has(a['b'], 'Waterflower', 'mixed at', 'skip') and has(a['b'], 'Waterflower', 'mastered at', 'release'),
               b['a']['kinds'] == {'Ann Lee': ['Artist', True]} and has(b['a'], 'Waterflower', 'instrument', 'recording') and has(b['a'], 'Waterflower', 'mixed at', 'skip'),
               c['a']['kinds'] == {'Ann Lee': ['Artist', True]}, d['a']['kinds'] == {'Ann Lee': ['Place', True]},
               k(f['a']) == {'Ann Lee': 'Place'} and any('Repeat import' in t for t in f['a']['msg']),
               not (e1 or e2 or e3 or e4 or e5)]
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_onetrackrel3368():
    """Credits Importer 3.368.0 (F-ONETRACKREL, reported 2027-01-01; S382 extended; S169, S339, S762, S828) – instruments on a release with one track:
    A) One track – "drums and vocals", "guitar, bass, organ": no question "Put the instruments on the release level?", no switch "Instruments: …", nothing counted as open; every
       instrument on the track; the texts in the singular ("1 relationship to stage", "1 track").
    B) … with the quick switch S339 on: nothing on the release level either.
    C) Two tracks: the question as before, for both; S339 puts the three instruments on the release level (drums and vocals stay, S537).
    D) Three tracks on two media, only the medium with one track chosen for the import: the question stays (the source speaks of the whole release).
    E) S382 off, one track: asked as until 3.367.0."""
    TEXT = 'Dead Harbour:\nOtto Lind - synthesizer\nRena Falk - drums and vocals\nAda Brook - guitar, bass, organ\n\nProduced by Dead Harbour'
    URL = 'https://testband.bandcamp.com/album/testalbum'
    STATE = """(() => { const g = (n) => [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === n);
      const one = (n) => { const x = g(n); return x ? { ask: !!x.querySelector('.dci-insts-sugg'), sw: !!x.querySelector('.dci-insts-seg [data-act=insts-set]'), task: !!x.querySelector('[data-task=insts]'),
        text: x.textContent.replace(/\\s+/g, ' ') } : null; };
      return { rena: one('Rena Falk'), ada: one('Ada Brook'), otto: one('Otto Lind'), band: one('Dead Harbour') }; })()"""

    ws0 = H.ws_release

    def bare(full=False):  # (the recordings of the test release without relationships: a new release)
        d = ws0(full)
        for m in d['media']:
            for t in m['tracks']:
                t['recording']['relations'] = []
        return d

    def medium1(pg):
        pg.evaluate("window.__S.mediaSel = { media: new Set([1]), release: true }")
        pg.evaluate("[...document.querySelectorAll('section.dci-group [data-act=em-by]')].filter(b => b.getAttribute('aria-pressed') !== 'true').forEach(b => b.click())")
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        return pg.evaluate(STATE)

    def compact(pg):  # (the compact view too: the count beside the lines)
        x = pg.evaluate(STATE)
        pg.click('.dci-head [data-act=view-toggle]')
        H.settle(pg, 800)
        x['band']['text'] += ' | ' + pg.evaluate(STATE)['band']['text']
        return x

    def run(p, titles, off=(), act=None, media=None):
        o = bc3222(p, URL, TEXT, titles=titles, band='Dead Harbour', off=off, media=media, act=act or compact)
        lv = {n: sorted({r[3] for r in o['rows'] if r[0] == n and r[2] in ('instrument', 'vocal')}) for n in ('Otto Lind', 'Rena Falk', 'Ada Brook')}
        x = o['act']
        brief = {n: (x[n]['ask'], x[n]['sw'], x[n]['task']) for n in ('rena', 'ada', 'otto')}
        print('  ', titles, list(off), lv, brief, o['errs'])
        return o, lv, x, brief
    on_tracks = {'Otto Lind': ['recording'], 'Rena Falk': ['recording'], 'Ada Brook': ['recording']}
    none = {'rena': (False, False, False), 'ada': (False, False, False), 'otto': (False, False, False)}
    results = []
    H.ws_release = bare
    ac0, view0 = list(H.RELEASE_AC), H.ENTRIES_VIEW
    H.RELEASE_AC[:] = [(H.uid('a5a5a5a5', 1), 'Dead Harbour', 'Dead Harbour', '', 'Group')]
    H.ENTRIES_VIEW = 'matrix'
    try:
        with sync_playwright() as p:
            o, lv, x, brief = run(p, ['Rapture'])
            t = x['band']['text']
            print('A)', t[-200:])
            results.append(lv == on_tracks and brief == none and not o['errs'] and '1 relationship to stage' in t and '1 track' in t and 'all 1 track' not in t)
            o, lv, x, brief = run(p, ['Rapture'], off=['+S339'])
            results.append(lv == on_tracks and brief == none and not o['errs'])
            o, lv, x, brief = run(p, ['Rapture', 'Beta Two'])
            o2, lv2, x2, brief2 = run(p, ['Rapture', 'Beta Two'], off=['+S339'])
            t = x['band']['text']
            results.append('all 2 tracks' in t and 'relationships to stage' in t)
            results.append(lv == on_tracks and brief['rena'][0] and brief['ada'][0] and not brief['otto'][0] and lv2['Ada Brook'] == ['recording', 'release'] and lv2['Rena Falk'] == ['recording'] and not o['errs'] + o2['errs'])
            o, lv, x, brief = run(p, ['Rapture', 'Beta Two', 'Gamma'], act=medium1, media=[1, 2])
            results.append(brief['rena'][0] and brief['ada'][0] and not o['errs'])
            o, lv, x, brief = run(p, ['Rapture'], off=['S382'])
            results.append(brief['rena'][0] and brief['ada'][0] and not o['errs'])
    finally:
        H.ENTRIES_VIEW = view0
        H.RELEASE_AC[:] = ac0
        H.ws_release = ws0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_fieldplace3369():
    """Credits Importer 3.369.0 (F-FIELDPLACE, F-PLACETHREE, F-BANDDASH, reported 2027-01-01) – a Bandcamp page as reported (own names) in the dashboard: one track; the album's title ends with
    "Field Recording by" its artist; the credits "Field Recording by <artist> - Kakadu, Northern Territory, Australia 1989" and "Cover Design - Mia Falk"; a text about the journey.
    The artist field recordist of the track in 1989, Kakadu an area "recorded in" with that year, the designer on the release; nobody called Kakadu, Northern Territory or Australia; nothing not recognized."""
    TEXT = 'Field Recording by Otto Lind - Kakadu, Northern Territory, Australia 1989\nCover Design - Mia Falk'
    ABOUT = """In 1989 a long drive took me from the south coast to the far north of Australia, from Melbourne over Alice Springs to Darwin.

At the end of it stood a pond in Kakadu National Park, Northern Territory, full of frogs and birds before sunrise. I had two microphones and a small recorder with me."""
    title0, ac0, ws0 = H.REL_TITLE, list(H.RELEASE_AC), H.ws_release
    H.REL_TITLE = 'Dune Soundscape - Australian Field Recording by Otto Lind'
    H.RELEASE_AC[:] = [(H.uid('a5a5a5a5', 2), 'Otto Lind', 'Otto Lind', '', 'Person')]

    def bare(full=False):
        d = ws0(full)
        for m in d['media']:
            for t in m['tracks']:
                t['recording']['relations'] = []
        return d
    H.ws_release = bare
    try:
        with sync_playwright() as p:
            o = bc3222(p, 'https://testband.bandcamp.com/album/testalbum', TEXT, about=ABOUT, titles=['Dune Soundscape'], band='Otto Lind',
                       act=lambda pg: pg.evaluate("window.__S.rows.map(r => [(window.__S.artists.get(r.artistKey) || {}).name, (r.types || []).join('/'), r.date && r.date.by || '', r.level])"))
    finally:
        H.REL_TITLE = title0
        H.RELEASE_AC[:] = ac0
        H.ws_release = ws0
    rows = [(r[0], r[2], r[3], r[4]) for r in o['rows']]
    for r in rows:
        print('  ', r)
    print(o['act'], o['unrec'], o['ign'], o['pool'], o['errs'])
    names = {r[0] for r in rows}
    results = [any(r[0] == 'Otto Lind' and 'field recordist' in r[1] and r[2] == 'recording' for r in rows), any(r[0] == 'Kakadu' and r[1] == 'recorded in' and r[2] == 'recording' for r in rows),
               any(r[0] == 'Mia Falk' and r[2] == 'release' for r in rows) and names == {'Otto Lind', 'Kakadu', 'Mia Falk'}, any(x[0].startswith('1989') for x in o['pool']) and sorted(r[2] for r in o['act'] if r[0] in ('Otto Lind', 'Kakadu')) == ['1989', '1989'],
               not o['unrec'] and not o['errs']]
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_regionby3370():
    """Credits Importer 3.370.0 (F-REGIONCOMMA, F-TITLEBY, F-ASSISTTRACKS, F-CONCEIVED) – a Bandcamp page in the dashboard; MusicBrainz has the town Bergen and the county Vestland, no "Selje":
    A) "Mixed by Ann Lee, Bergen, Vestland, Norway": the town and the region asked once each, mixed in Bergen; no person "Bergen". "…, Selje, Nordland, Norway": the town asked only, read as until 3.369.0.
    B) "Beta by Bo Ek" beside a player of that name: the question of the names beside the titles; "Composers" makes him the composer of that track – "Alpha by <the artist>" says nothing.
    C) An assistant with tracks of his own; "Conceived by": the creative direction on the release group, credited "concept".
    D) MusicBrainz too busy for the town: read as before, the import goes on."""
    s0 = {k: list(v) for k, v in H.MB_SEARCH.items()}
    lts0 = dict(H.LTS)
    H.MB_SEARCH['area'] = [{'id': H.uid('a7a7a7a7', 3701), 'name': 'Bergen', 'type': 'City', 'disambiguation': '', 'score': 100}, {'id': H.uid('a7a7a7a7', 3702), 'name': 'Vestland', 'type': 'County', 'disambiguation': '', 'score': 100}]
    SEE = """() => { const S = window.__S; const nm = (r) => (S.artists.get(r.artistKey) || {}).name; return {
      rows: S.rows.map(r => [nm(r), (r.types || [])[0] || '', r.level, [...r.tracks].sort((a, b) => a - b).map(x => x + 1).join(','), [...(r.flags || [])].join('/'), r.roleCredit || r.credit || '']),
      hint: [...document.querySelectorAll('.dci-tcomp-hint')].map(h => h.textContent.replace(/\\s+/g, ' ').trim()), un: S.release.unrecognized || [],
      log: [...document.querySelectorAll('#dci-log li')].map(l => l.textContent.slice(9)).filter(t => /before a region and a country/.test(t)) }; }"""

    def see(sel=''):
        def act(pg):
            H.settle(pg, 500)
            out = {'a': pg.evaluate(SEE)}
            if sel:
                pg.evaluate("(s) => { const b = document.querySelector(s); if (b) b.click(); }", sel)
                pg.wait_for_timeout(4000)
                H.wait_still(pg, 'document.body.innerHTML', 10, 400)
                out['b'] = pg.evaluate(SEE)
            return out
        return act
    main0 = H.MAIN
    url = 'https://testband.bandcamp.com/album/testalbum'
    T4 = ['Alpha', 'Beta', 'Gamma', 'Delta']
    try:
        with sync_playwright() as p:
            a = bc3222(p, url, 'Mixed by Ann Lee, Bergen, Vestland, Norway\nMastered by Bo Ek, Selje, Nordland, Norway', titles=T4, act=see())
            b = bc3222(p, url, 'Alpha by Test Band\nBeta by Bo Ek\nBo Ek: bass', titles=T4, act=see('[data-act=tcomp-answer][data-role=composer]'))
            c = bc3222(p, url, 'Recorded by Ann Lee, assisted by Bo Ek (tracks 2, 3)\nConceived by Cam Fox', titles=T4, act=see())
            H.MAIN = main0.replace('const MB_BUSY_WAITS = [2, 4, 8, 16, 30, 30, 30];', 'const MB_BUSY_WAITS = [1, 1, 1, 1, 1, 1, 1];', 1)
            H.WS_BUSY[:] = [[r'^/ws/2/area\?query', 999, 503, 0, 'search-shed']]
            d = bc3222(p, url, 'Mixed by Ann Lee, Bergen, Vestland, Norway', titles=T4, act=see())
    finally:
        H.WS_BUSY[:] = []
        H.MAIN = main0
        H.MB_SEARCH.clear()
        H.MB_SEARCH.update(s0)
        H.LTS.clear()
        H.LTS.update(lts0)
    for n, x in zip('abcd', (a, b, c, d)):
        print(n, x['act'], x['errs'])
    has = lambda o, *r: any(x[:len(r)] == list(r) for x in o['rows'])  # noqa: E731
    names = lambda o: {x[0] for x in o['rows']}  # noqa: E731
    A, B0, B1, C, D = a['act']['a'], b['act']['a'], b['act']['b'], c['act']['a'], d['act']['a']
    results = [has(A, 'Bergen', 'mixed in', 'recording') and has(A, 'Ann Lee', 'mix') and not any(x[0] == 'Bergen' and x[1] == 'mix' for x in A['rows']) and has(A, 'Selje', 'mastering') and len(A['log']) == 3 and not A['un'],
               any('?' in h and 'Bo Ek' in h for h in B0['hint']) and not any(x[1] == 'composer' for x in B0['rows']) and [x[:4] for x in B1['rows'] if x[1] == 'composer'] == [['Bo Ek', 'composer', 'work', '2']] and not B0['un'],
               has(C, 'Ann Lee', 'recording', 'recording', '1,2,3,4', '') and has(C, 'Bo Ek', 'recording', 'recording', '2,3', 'assistant') and has(C, 'Cam Fox', 'creative direction', 'release_group') and not C['un'],
               has(D, 'Ann Lee', 'mix') and 'Bergen' in names(D), not any(x['errs'] for x in (a, b, c, d))]
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


run_cases(globals())
