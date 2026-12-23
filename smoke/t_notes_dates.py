"""Discogs notes: dates and track groups found in the notes (Credits Importer 3.31.1: the tests of this topic as cases, collected item 103).

Cases: datewords, facets, choose, lcdmenu (3.32.7), trackpool, reldate, trackside (3.37.7), artwork (3.37.9), periodsplit (3.37.12), assistnotes (3.40.12) – each the former smoke/t_<case>.py, unchanged; `python3 t_notes_dates.py <case> …` runs only those."""
import json
import os
import harness as H  # noqa: F401 – used by the cases
H.NO_ANIM = True  # [3.77.0] (Z-FLK) reading and mapping: no transitions or animations to wait for
from caserun import run_cases, sync_playwright  # noqa: F401 – the shared browser


def case_datewords():
    """Credits Importer 3.28.5: dates in the notes (collected items 64a, 64d, 80, 71, 76).
    A) In Node: "Recorded 19 & 20. 01. 2009." → 2009-01-19 – 2009-01-20 (D013, as "June 16 & 19"); "20. 01. 2009" (D002 with
       spaces); "Recorded: London - 1973 October 19" → 1973-10-19 (D017); "originally issued on LP in 1974" and "Released
       2003" give no date (D018); "Mixed May 2001. Released 2003." – no group from the sentence before (D019); "Mixed and
       mastered by Brandon Carnes in March 2026." → Mix and Mastering, "Recorded, mixed and mastered 2001" → all three (D020);
       "Recorded at X:" on the line before "12 June 2001" still names the group.
    B) The dashboard: Discogs notes "Recorded 19 & 20. 01. 2009. Mixed and mastered in March 2010. Originally issued on LP in
       2011." – the date matrix has [3.32.0] January 2009 under Performance (what the days have in common, D022; the period
       2009-01-19 – 2009-01-20 in the pool) and March 2010 under Mix and under Mastering (each its own pool entry, named for
       its group); 2011 is not in the pool."""
    import json
    import subprocess

    NODE = r"""
global.localStorage = { getItem: (k) => (k === 'dci-rules-off' ? '["D036", "D045"]' : null), setItem() {}, removeItem() {}, key: () => null, length: 0 }; // [3.178.0] D013 as until 3.177.0 (without D036; [3.310.0] and without D045)
const m = require(process.argv[1]);
const T = ['Recorded 19 & 20. 01. 2009.', 'Recorded 20. 01. 2009.', 'Recorded: London - 1973 October 19', 'Tracks 1-4 originally issued on LP in 1974.', 'Released 2003',
  'Mixed May 2001. Released 2003. Dedicated to Jim, 1999.', 'Mixed and mastered by Brandon Carnes in March 2026.', 'Recorded, mixed and mastered 2001', 'Recorded at X:\n12 June 2001'];
const v = (d) => [d.value.begin, d.value.end].map((x) => [x.year, x.month, x.day].filter((y) => y != null).join('-')).join('/');
console.log(JSON.stringify(T.map((t) => m.findDates(t).map((d) => [d.text, d.rule, v(d), d.hint, d.hints]))));
"""
    a = json.loads(subprocess.run(['node', '-e', NODE, str(H.ROOT / 'mb-vibecode-credits-importer.user.js')], capture_output=True, text=True, check=True).stdout)
    for x in a:
        print('   ', x)
    results = []
    want = [[['19 & 20. 01. 2009', 'D013', '2009-1-19/2009-1-20', 'performance', []]],
            [['20. 01. 2009', 'D002', '2009-1-20/2009-1-20', 'performance', []]],
            [['1973 October 19', 'D017', '1973-10-19/1973-10-19', 'performance', []]],
            [], [],
            [['May 2001', 'D008', '2001-5/2001-5', 'mix', []], ['1999', 'D010', '1999/1999', '', []]],
            [['March 2026', 'D008', '2026-3/2026-3', 'mastering', ['mix', 'mastering']]],
            [['2001', 'D010', '2001/2001', 'mastering', ['performance', 'mix', 'mastering']]],
            [['12 June 2001', 'D004', '2001-6-12/2001-6-12', 'performance', []]]]
    print('A) Node:', a == want)
    results.append(a == want)
    orig = H.discogs_release


    def rel():
        d = orig()
        d['notes'] = 'Recorded 19 & 20. 01. 2009. Mixed and mastered in March 2010. Originally issued on LP in 2011.'
        return d


    H.discogs_release = rel
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 1500)
        pool = pg.evaluate(f"JSON.parse(localStorage.getItem('dci-date-pool:{H.REL}') || '[]')")
        mx = pg.evaluate(f"JSON.parse(localStorage.getItem('dci-date-matrix:{H.REL}') || '{{}}')")
        byId = {d['id']: d for d in pool}
        fmt = lambda d: '/'.join('-'.join(str(x) for x in (e['year'], e['month'], e['day']) if x) for e in (d['begin'], d['end']))
        cells = sorted((c['col'], byId[c['date']]['name'], fmt(byId[c['date']])) for c in mx.get('cells', []))
        names = sorted((d['name'], fmt(d)) for d in pool)
        print('B) Matrix:', cells, '| Pool:', names)
        # ([Z-DPD] 3.95.0, D030) one date of "mixed and mastered": one entry of the pool for both
        results.append(cells == [('mastering', 'Mastering · Mix 1', '2010-3/2010-3'), ('mix', 'Mastering · Mix 1', '2010-3/2010-3'), ('performance', 'Performance 1 (month)', '2009-1/2009-1')]
                       and ('Performance 1', '2009-1-19/2009-1-20') in names
                       and not any('2011' in n[1] for n in names))
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_facets():
    """Credits Importer 3.28.6: track groups in the notes, "Facets" as on Discogs (collected items 64b, 64c).
    Sides A–F, side D one track without a number ("D"). The notes: "A1 to B1 recorded 22nd May 1981 in live concert at
    Goldsmith's College, London" / "C1 to D recorded 4th October 1979 at Heiman Recording Studios, London" / "E1 to F1
    recorded 2nd May 1980 at Heiman Recording Studios, London".
    A) The date matrix: three dates under Performance, each with its track group – A1–B1 (tracks 1–2), C1–D (3–5: "D" is the
       end of the range), E1–F1 (6–7).
    B) "in live concert" names tracks: "live" is offered for the existing link of track 1 (its sentence names A1–B1) with
       that reason – not for the whole release.
    C) [3.36.7] (collected item 150, S053) the places of the notes with their tracks – Goldsmith's College on A1, B1 ([Z-TRR] 3.93.0: two tracks one by one), Heiman Recording
       Studios on C1–D and E1–F1 ("C1–F1") –, no area London (until 3.36.6 no places from these sentences at all)."""
    POS = ['A1', 'B1', 'C1', 'C2', 'D', 'E1', 'F1']
    H.TITLES[:] = ['Part One', 'Part Two', 'Organic', 'Trisect', 'Ontology', 'Part Six', 'Part Seven']
    H.REC[:] = [H.uid('bbbbbbbb', i) for i in range(1, 8)]
    H.attr(578, 'live', 578)
    H.lt(278, H.LTS[278]['gid'], 'performance', 'recording', 'work', (578,))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    NOTES = ("A1 to B1 recorded 22nd May 1981 in live concert at Goldsmith's College, London\n"
             "C1 to D recorded 4th October 1979 at Heiman Recording Studios, London\n"
             "E1 to F1 recorded 2nd May 1980 at Heiman Recording Studios, London")
    orig = H.discogs_release


    def rel():
        d = orig()
        d['notes'] = NOTES
        d['tracklist'] = [{'position': p, 'title': t, 'type_': 'track', 'duration': '5:00', 'extraartists': []} for p, t in zip(POS, H.TITLES)]
        d['companies'] = [c for c in d['companies'] if c['entity_type_name'] != 'Recorded At']
        return d


    H.discogs_release = rel
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 2000)
        pool = pg.evaluate(f"JSON.parse(localStorage.getItem('dci-date-pool:{H.REL}') || '[]')")
        tgs = pg.evaluate(f"JSON.parse(localStorage.getItem('dci-track-pool:{H.REL}') || '[]')")
        mx = pg.evaluate(f"JSON.parse(localStorage.getItem('dci-date-matrix:{H.REL}') || '{{}}')")
        byId = {d['id']: d for d in pool}
        tgById = {g['id']: g for g in tgs}
        day = lambda d: '-'.join(str(x) for x in (d['begin']['year'], d['begin']['month'], d['begin']['day']))
        cells = sorted((c['col'], day(byId[c['date']]), [(tgById[t]['name'], tgById[t]['tracks']) for t in c['tgs']]) for c in mx.get('cells', []))
        print('A) Matrix:', cells)
        results.append(cells == [('performance', '1979-10-4', [('Tracks C1–D', [2, 3, 4])]), ('performance', '1980-5-2', [('Tracks E1, F1', [5, 6])]),
                                 ('performance', '1981-5-22', [('Tracks A1, B1', [0, 1])])])
        # B) "live" offered on track 1's existing link, for its tracks
        live = pg.evaluate("""[...document.querySelectorAll('.dci-wpill[data-attr=live]')].map(x => [x.textContent.trim(), x.title])""")
        print('B) live:', live)
        results.append(any('li?' in t and 'these tracks were recorded live' in title and 'Live recording' in title for t, title in live))
        # C) [3.36.7] the places of the notes with their tracks, no area
        names = pg.evaluate("[...document.querySelectorAll('section.dci-group .dci-gname strong')].map(x => x.textContent.trim())")
        places = pg.evaluate("""[...document.querySelectorAll('section.dci-group')].filter(g => /Goldsmith|Heiman/.test(g.querySelector('.dci-gname strong').textContent))
      .map(g => [g.querySelector('.dci-gname strong').textContent.trim(), [...g.querySelectorAll('tr.dci-row')].map(r => [(r.querySelector('.dci-drole') || { dataset: { raw: '' } }).dataset.raw.trim(),
        ((r.querySelector('.dci-notesfrom') || {}).textContent || '').replace(/\\s+/g, ' ').trim()])])""")
        print('C) Einträge:', names, '\n   Orte:', places)
        results.append('London' not in names and places == [["Goldsmith's College", [['Recorded At', 'ⓘ Tracks A1, B1 from the notes']]],
                                                            ['Heiman Recording Studios', [['Recorded At', 'ⓘ Tracks C1–F1 from the notes']]]])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_trackside():
    """Credits Importer 3.37.7: "Track B recorded on 12 November 1985 in Tokyo, Zojoji Hall" as on Discogs 3749161 "Assist"
    (collected item 157).
    A) Sides A1, A2, A3, B (B one track without a number): the date 1985-11-12 under Performance with the track group of B only
       (until 3.37.6: for all tracks – "Track B" was not read).
    B) Zojoji Hall is a place from the notes – its area Tokyo (the city before it) –, recorded at on track B.
    C) Discogs lists "Recorded At – Zojoji Hall": one entry, Discogs's, with track B from the notes (nothing twice).
    D) A pasted text "Tracks A2 & B: Ann Blow – saxophone" (MusicBrainz numbers the tracks A1 … B too): Ann Blow on tracks 2 and 4."""
    POS = ['A1', 'A2', 'A3', 'B']
    NOTES = 'Track B recorded on 12 November 1985 in Tokyo, Zojoji Hall'
    orig = H.discogs_release
    listed = {'on': False}

    def rel():
        d = orig()
        d['notes'] = NOTES
        for t, pos in zip(d['tracklist'], POS):
            t['position'] = pos
        d['companies'] = [c for c in d['companies'] if c['entity_type_name'] != 'Recorded At']
        if listed['on']:
            d['companies'].append({'name': 'Zojoji Hall', 'entity_type_name': 'Recorded At', 'id': 1020, 'catno': ''})
        return d

    H.discogs_release = rel
    # the vinyl numbers in MusicBrainz too (A1, A2, A3, B – as on the release's page)
    ws0 = H.ws_release

    def ws(full=False):
        d = ws0(full)
        for m in d['media']:
            for t, pos in zip(m['tracks'], POS):
                t['number'] = pos
        return d

    H.ws_release = ws
    H.COMPANIES[1020] = ('place', H.uid('eeeeeeee', 20), 'Zojoji Hall')
    PLACES = """[...document.querySelectorAll('section.dci-group')].filter(g => /Zojoji/.test(g.querySelector('.dci-gname strong').textContent))
      .map(g => [g.querySelector('.dci-gname').textContent.replace(/\\s+/g, ' ').trim(), [...g.querySelectorAll('tr.dci-row')].map(r => [(r.querySelector('.dci-drole') || { dataset: { raw: '' } }).dataset.raw.trim(),
        ((r.querySelector('.dci-notesfrom') || {}).textContent || '').replace(/\\s+/g, ' ').trim(), (r.querySelector('.dci-role') || r).textContent.includes('from the notes')])])"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        for run in ('notes', 'listed'):
            listed['on'] = run == 'listed'
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 1500)
            places = pg.evaluate(PLACES)
            if run == 'notes':
                pool = pg.evaluate(f"JSON.parse(localStorage.getItem('dci-date-pool:{H.REL}') || '[]')")
                tgs = {g['id']: g for g in pg.evaluate(f"JSON.parse(localStorage.getItem('dci-track-pool:{H.REL}') || '[]')")}
                mx = pg.evaluate(f"JSON.parse(localStorage.getItem('dci-date-matrix:{H.REL}') || '{{}}')")
                byId = {d['id']: d for d in pool}
                cells = [(c['col'], byId[c['date']]['begin'], [tgs[t]['tracks'] for t in c['tgs']]) for c in mx.get('cells', [])]
                print('A) Matrix:', cells)
                results.append(cells == [('performance', {'year': 1985, 'month': 11, 'day': 12}, [[3]])])
                print('B) Ort:', places)
                results.append(len(places) == 1 and 'Zojoji Hall (Tokyo)' in places[0][0] and places[0][1][0][0] == 'Recorded At'
                               and 'Tracks B from the notes' in places[0][1][0][1])
                # D) a pasted text with a side alone
                H.src_menu(pg, 'text-open')
                pg.fill('[data-f=text-src]', 'Tracks A2 & B: Ann Blow – saxophone')
                pg.click('[data-act=text-load]')
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 60)
                H.settle(pg, 800)
                ann = pg.evaluate("""(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => /Ann Blow/.test(x.querySelector('.dci-gname strong').textContent));
                  return g ? [g.querySelector('.dci-gname strong').textContent.trim(), [...g.querySelectorAll('tr.dci-row')].map(r => (r.innerText.match(/Text: [^\\n]*/) || [''])[0].trim())] : null; })()""")
                print('D) Ann Blow:', ann)
                results.append(bool(ann) and ann[0] == 'Ann Blow' and len(ann[1]) == 1 and ann[1][0].startswith('Text: A2 & B'))
            else:
                print('C) gelistet:', places)
                results.append(len(places) == 1 and places[0][1][0][0] == 'Recorded At' and 'Tracks B from the notes' in places[0][1][0][1])
            print('Fehler:', errs)
            results.append(not errs)
            pg.close()
            ctx.close()
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_artwork():
    """Credits Importer 3.37.9: the dates of the artwork (collected item 159). Discogs 1565448 "Cascades": "Recorded June, 26, 1993 at
    the Western Front Lodge, Vancouver." / "Cover Painting: "View at Nice" (1992)"; "Painting [Cover Painting] – Mary Vernon (2)",
    "Photography By [Live
    Photos] – Photo Guy".
    A) The matrix: Performance 1993-06-26, the new column Artwork 1992 (until 3.37.8 the year after the title in quotation marks
       was no date); Mary Vernon an illustration (R078).
    B) Applied: Mary Vernon's illustration 1992; Photo Guy (photography) not – photographs are not in Artwork.
    C) Photo Guy's date: the concert's suggested (1993-06-26, its tooltip says why); ✓ takes it. Mary Vernon has no such
       suggestion."""
    NOTES = 'Recorded June, 26, 1993 at the Western Front Lodge, Vancouver.\nCover Painting: "View at Nice" (1992)'
    H.lt(927, H.uid('92792792', 1), 'illustration', 'artist', 'release', (1,))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    orig = H.discogs_release

    def rel():
        d = orig()
        d['notes'] = NOTES
        d['companies'] = [c for c in d['companies'] if c['entity_type_name'] != 'Recorded At']
        for e in d['extraartists']:
            if e['name'] == 'Photo Guy':
                e['role'] = 'Photography By [Live Photos]'
        d['extraartists'].append({'name': 'Mary Vernon (2)', 'anv': '', 'role': 'Painting [Cover Painting]', 'tracks': '', 'id': 2961807, 'join': ''})
        return d

    H.discogs_release = rel
    ROW = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim().startsWith(name));
      if (!g) return null; const r = g.querySelector('tr.dci-row'); const t = r.querySelector('[data-f=type]'); const sg = r.querySelector('.dci-datechip-sugg');
      return { type: t ? (t.selectedOptions[0] || {}).text : (r.querySelector('.dci-drole') || { dataset: { raw: '' } }).dataset.raw, chip: ((r.querySelector('.dci-datechip:not(.dci-datechip-sugg)') || {}).textContent || '').replace(/\\s+/g, ' ').trim(),
        sugg: sg ? [sg.querySelector('.dci-datechip-text').textContent.trim(), sg.title] : null, credit: (r.querySelector('[data-f=credit]') || {}).value || '' }; }"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 1500)
        pool = {d['id']: d for d in pg.evaluate(f"JSON.parse(localStorage.getItem('dci-date-pool:{H.REL}') || '[]')")}
        mx = pg.evaluate(f"JSON.parse(localStorage.getItem('dci-date-matrix:{H.REL}') || '{{}}')")
        cells = sorted((c['col'], pool[c['date']]['begin']['year'], pool[c['date']]['begin'].get('day')) for c in mx.get('cells', []))
        mary = pg.evaluate(ROW, 'Mary Vernon')
        print('A) Matrix:', cells, '| Mary Vernon:', mary)
        results.append(cells == [('artwork', 1992, None), ('performance', 1993, 26)] and mary and mary['type'].strip() == 'illustration')
        if pg.locator('.dci-pools-toggle').get_attribute('aria-expanded') != 'true':
            pg.click('.dci-pools-toggle'); H.settle(pg, 200)
        pg.click('[data-act=dm-apply]'); H.settle(pg, 800)
        mary2, photo = pg.evaluate(ROW, 'Mary Vernon'), pg.evaluate(ROW, 'Photo Guy')
        print('B) Mary Vernon:', mary2, '| Photo Guy:', photo)
        results.append(mary2 and '1992' in mary2['chip'] and photo and '1992' not in photo['chip'] and not mary2['sugg'])
        ok_c = bool(photo and photo['sugg']) and photo['sugg'][0].endswith('1993-06-26') and photo['sugg'][1].startswith('The date of the concert (Performance: 1993-06-26) – the photos were taken there')
        rid = pg.evaluate("""(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => /Photo Guy/.test(x.querySelector('.dci-gname strong').textContent));
          return g ? g.querySelector('tr.dci-row').dataset.row : null; })()""")
        pg.click(f'tr[data-row="{rid}"] .dci-datechip-sugg [data-act=date-take]'); H.settle(pg, 400)
        photo2 = pg.evaluate(ROW, 'Photo Guy')
        print('C) Photo Guy danach:', photo2)
        results.append(ok_c and photo2 and '1993-06-26' in photo2['chip'] and not photo2['sugg'])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_artkinds():
    """Credits Importer 3.73.0 (collected item Z-CPI, rule D025): the kinds of the artwork. Notes: "Recorded June, 26, 1993 at …" /
    "Cover Painting: "View at Nice" (1992)" / "Cover Photo: "Lodge" (1985)"; Mary Vernon "Painting [Cover Painting]" (illustration),
    Keys Guy "Design" (design), Photo Guy "Photography By [Cover Photo]", Live Shooter "Photography By [Live Photos]".
    A) The matrix: Artwork 1992 "for: illustration", Artwork 1985 "for: photography", Performance 1993-06-26.
    B) Applied: Mary Vernon 1992; Keys Guy no date (until 3.72.0 the painting's 1992 – design is in the column too); Photo Guy 1985
       (the year of the cover photo, by itself); (review) Live Shooter (photos at the concert) 1985 too – the cover photo's year is
       credited so and goes before the concert's date; the pool has no second entry of the concert's date (3.317.0, S856: it is the
       recording session's; until 3.316.0 an entry "Photography By" of the same day).
    C) A cell's kind changed to "illustration & design": Keys Guy gets 1992 too.
    D) Rule D025 off: no "for:" in the cells, the cover photo's 1985 no date of the column (only in the pool; as until 3.72.0); Keys
       Guy 1992 and Mary Vernon only 1992 (as until 3.72.0).
    E) (review) A photography row added by hand (Bass Man): the cover photo's 1985, not the painting's 1992."""
    NOTES = 'Recorded June, 26, 1993 at the Western Front Lodge, Vancouver.\nCover Painting: "View at Nice" (1992)\nCover Photo: "Lodge" (1985)'
    H.lt(927, H.uid('92792792', 1), 'illustration', 'artist', 'release', (1,))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    orig = H.discogs_release

    def rel():
        d = orig()
        d['notes'] = NOTES
        d['companies'] = [c for c in d['companies'] if c['entity_type_name'] != 'Recorded At']
        d['extraartists'] = [e for e in d['extraartists'] if e['name'] not in ('Photo Guy', 'Keys Guy')]
        d['extraartists'] += [{'name': 'Mary Vernon (2)', 'anv': '', 'role': 'Painting [Cover Painting]', 'tracks': '', 'id': 2961807, 'join': ''},
                              {'name': 'Keys Guy', 'anv': '', 'role': 'Design', 'tracks': '', 'id': 3003, 'join': ''},
                              {'name': 'Photo Guy', 'anv': '', 'role': 'Photography By [Cover Photo]', 'tracks': '', 'id': 3006, 'join': ''},
                              {'name': 'Live Shooter', 'anv': '', 'role': 'Photography By [Live Photos]', 'tracks': '', 'id': 3990, 'join': ''}]
        return d

    H.discogs_release = rel
    H.ARTISTS[3990] = (H.uid('dddddddd', 990), 'Live Shooter')
    ROW = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim().startsWith(name));
      if (!g) return null; const r = g.querySelector('tr.dci-row'); const sg = r.querySelector('.dci-datechip-sugg');
      return { chip: ((r.querySelector('.dci-datechip:not(.dci-datechip-sugg)') || {}).textContent || '').replace(/\\s+/g, ' ').trim(),
        sugg: sg ? sg.querySelector('.dci-datechip-text').textContent.trim() : null }; }"""
    CELLS = """[...document.querySelectorAll('.dci-dm-col')].flatMap(col => [...col.querySelectorAll('.dci-dm-cell')].map(c => [col.dataset.dmcol,
      c.querySelector('.dci-chip-main').textContent.trim(), (c.querySelector('[data-f=dm-art]') || { selectedOptions: [{ text: null }] }).selectedOptions[0].text]))"""
    results = []

    def run(off=False):
        out = {}
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            if off:
                pg.evaluate("localStorage.setItem('dci-rules-off', JSON.stringify(['D025']))")
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 1500)
            if pg.locator('.dci-pools-toggle').get_attribute('aria-expanded') != 'true':
                pg.click('.dci-pools-toggle'); H.settle(pg, 200)
            out['cells'] = sorted(pg.evaluate(CELLS))
            pg.click('[data-act=dm-apply]'); H.settle(pg, 800)
            out['rows'] = {n: pg.evaluate(ROW, n) for n in ('Mary Vernon', 'Keys Guy', 'Photo Guy', 'Live Shooter')}
            out['pool'] = [d['name'] for d in pg.evaluate(f"JSON.parse(localStorage.getItem('dci-date-pool:{H.REL}') || '[]')") if d.get('found') == 'photo:concert']
            if not off:
                sel = pg.locator('.dci-dm-col[data-dmcol=artwork] .dci-dm-cell:has(.dci-chip-main:text-matches("1992")) [data-f=dm-art]')
                sel.select_option('')
                H.settle(pg, 300)
                pg.click('[data-act=dm-apply]'); H.settle(pg, 800)
                out['keys2'] = pg.evaluate(ROW, 'Keys Guy')
                # E) (review) a photography row added by hand: the date of its kind
                pg.evaluate("document.querySelector('[data-el=manual]').hidden = false")
                H.manual_open(pg)
                pg.fill('[data-f=manual-artist]', f'https://musicbrainz.org/artist/{H.ARTISTS[3001][0]}')
                pg.fill('[data-f=manual-role]', 'photography')
                pg.click('[data-act=add-manual]')
                H.settle(pg, 800)
                out['manual'] = pg.evaluate("""(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim().startsWith('Bass Man'));
                  const r = g && [...g.querySelectorAll('tr.dci-row')].pop(); return r ? ((r.querySelector('.dci-datechip:not(.dci-datechip-sugg)') || {}).textContent || '').replace(/\\s+/g, ' ').trim() : null; })()""")
            out['errs'] = errs
            b.close()
        return out

    try:
        a = run()
        print('A)', a['cells'], '\nB)', a['rows'], '| Pool:', a['pool'], '\nC) Keys Guy:', a.get('keys2'), '| Fehler:', a['errs'])
        cells = [(c, t[-4:] if t else t, k) for c, t, k in a['cells']]
        results.append(('artwork', '1992', 'illustration') in cells and ('artwork', '1985', 'photography') in cells and any(c == 'performance' for c, _, _ in cells))
        r = a['rows']
        results.append('1992' in r['Mary Vernon']['chip'] and not r['Keys Guy']['chip'] and '1985' in r['Photo Guy']['chip'] and '1992' not in r['Photo Guy']['chip']
                       and '1985' in r['Live Shooter']['chip'] and a['pool'] == [])
        results.append(a['keys2'] and '1992' in a['keys2']['chip'] and not a['errs'])
        print('E) von Hand:', a.get('manual'))
        results.append('1985' in (a.get('manual') or '') and '1992' not in (a.get('manual') or ''))
        d = run(off=True)
        print('D)', d['cells'], d['rows']['Keys Guy'])
        results.append(all(k is None for _, _, k in d['cells']) and not any(c == 'artwork' and '1985' in t for c, t, _ in d['cells']) and '1992' in d['rows']['Keys Guy']['chip']
                       and d['rows']['Mary Vernon']['chip'].count('Artwork') == 1 and '1992' in d['rows']['Mary Vernon']['chip'])
    finally:
        H.discogs_release = orig
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_choose():
    """Separate days ("Recorded June 16 & 19, 1980 at …"): the pool keeps both days as Discogs gives them and gets
    the period as well; the matrix asks "choose" and applies nothing until then; choosing the period puts it on
    the rows; a group button moves the entry; without its period the single days stay. [3.32.0] Without D022 (with it the
    matrix gets the common month at once, see t_rules_window.py quickswitch)."""
    H.RULES_OFF = ['D022', 'S083']  # [3.32.0] about the period and "choose": without D022 (what the days have in common at once)
    import re
    import zooid
    from common_rows import lib, cells

    zooid.setup('Recorded June 16 & 19, 1980 at Scholes Street Studio, Brooklyn, New York.')
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 300)
        pool = [re.sub(r'\s+', ' ', c) for c in pg.evaluate("[...document.querySelectorAll('.dci-pchip-date .dci-chip-main')].map(b => __chipText(b))")]
        print('1) Pool:', pool)
        print('   Matrix:', cells(pg)['performance'])
        print('   Kopf:', re.sub(r'\s+', ' ', pg.locator('.dci-pools-head').inner_text()))
        pg.click('[data-el=datefind] summary')
        item = re.sub(r'\s+', ' ', pg.locator('[data-el=datefind-list] li').first.inner_text())
        print('   Fundliste:', item[:150])
        # ((3.241.0, S603) the chips by group, then date – the month first; (3.243.0, S611) one more chip of the single days)
        plain = [x for x in pool if '(days)' not in x]
        ok1 = len(plain) == 4 and any('Performance 1–2 · 1980-06-16 – 1980-06-19' in x for x in plain) and any('Performance 1–2 (month) · 1980-06' in x for x in plain) \
            and cells(pg)['performance'][0][0].startswith('choose: 2 dates as on Discogs: 1980-06-16 · 1980-06-19') and 'month only: 1980-06' in cells(pg)['performance'][0][0] \
            and 'also as a period: 1980-06-16 – 1980-06-19' in item and '1 to choose' in pg.locator('.dci-pools-head').inner_text()
        # 2) Apply before choosing: nothing on the rows
        pg.click('[data-act=dm-apply]'); H.settle(pg, 300)
        print('2) vor der Wahl – Liberty:', lib(pg))
        ok2 = lib(pg) == [(list(range(1, 11)), '')]
        # 3) a group button moves the entry (Mix), then back to Performance
        pg.locator('[data-el=datefind-list] li').first.locator('[data-act=datefind-use][data-group=mix]').click(); H.settle(pg, 200)
        moved = (len(cells(pg)['mix']), len(cells(pg)['performance']))
        pg.evaluate("document.querySelector('[data-el=datefind]').open = true")
        pg.locator('[data-el=datefind-list] li').first.locator('[data-act=datefind-use][data-group=performance]').click(); H.settle(pg, 200)
        print('3) per Knopf nach Mix (Mix, Performance):', moved, '| zurück:', (len(cells(pg)['mix']), len(cells(pg)['performance'])), '| Pool:', pg.locator('.dci-pchip-date').count())
        ok3 = moved == (1, 0) and len(cells(pg)['performance']) == 1 and pg.evaluate("[...document.querySelectorAll('.dci-pchip-date')].filter(c => !__chipText(c).includes('(days)')).length") == 4
        # 4) choose the period: it goes onto the rows (the studio too)
        pg.click('.dci-dm-choose [data-act=dm-choose][data-pick=range]'); H.settle(pg, 200)
        pg.click('[data-act=dm-apply]'); H.settle(pg, 400)
        print('4) Zeitraum gewählt:', cells(pg)['performance'], '| Liberty:', lib(pg), '| Scholes:', lib(pg, 'Scholes'))
        ok4 = lib(pg) == [(list(range(1, 11)), '1980-06-16 – 1980-06-19')] and lib(pg, 'Scholes') == [(list(range(1, 11)), '1980-06-16 – 1980-06-19')] \
            and lib(pg, 'Brooklyn') == [(list(range(1, 11)), '')]
        # 5) a fresh entry to choose; the period leaves the pool: the single days stay in the matrix
        pg.locator('.dci-dm-col[data-dmcol=performance] [data-act=dm-remove]').first.click(); H.settle(pg, 150)
        pg.evaluate("document.querySelector('[data-el=datefind]').open = true")
        pg.locator('[data-el=datefind-list] li').first.locator('[data-act=datefind-use][data-group=performance]').click(); H.settle(pg, 200)
        rid = pg.evaluate("[...document.querySelectorAll('.dci-pchip-date')].find(c => __chipText(c).includes('1–2 ·')).dataset.id")
        pg.click(f'[data-act=pool-edit][data-id="{rid}"]'); H.settle(pg, 150)
        pg.on('dialog', lambda d: d.accept())
        pg.click('[data-act=pool-remove]'); H.settle(pg, 300)
        print('5) Zeitraum aus dem Pool gelöscht → Matrix:', cells(pg)['performance'])
        ok5 = [c[0] for c in cells(pg)['performance']] == ['Performance 1 · 1980-06-16', 'Performance 2 · 1980-06-19']
        print('Ergebnis:', 'OK' if all([ok1, ok2, ok3, ok4, ok5]) else 'FEHLER', [ok1, ok2, ok3, ok4, ok5], '| Fehler:', errs)
        b.close()


def case_lcdmenu():
    """Credits Importer 3.32.7: the ▾ of a cell with what several days have in common (D022; collected item 118).
    A) "Recorded June 16 & 19, 1980 at …": Performance has the month 1980-06 (D022) with ▾; it offers "2 single days: 1980-06-16
       · 1980-06-19 – one relationship per day", the period and the month. Single days → two cells (the days of the pool); Apply →
       each row twice, one with each day.
    B) "Recorded November 7–8, 2016 at …" (a period): ▾ → "2 single days: 2016-11-07 · 2016-11-08" (the pool gets them only when
       they are chosen – opening ▾ adds nothing); the period chosen instead → one cell with the period, the pool as before
       ([3.37.12] the cell keeps a ▾ – its single days, case periodsplit)."""
    import re
    import zooid
    from common_rows import lib, cells

    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        for part, notes in (('A', 'Recorded June 16 & 19, 1980 at Scholes Street Studio, Brooklyn, New York.'),
                            ('B', 'Recorded November 7–8, 2016 at Scholes Street Studio, Brooklyn, New York.')):
            zooid.setup(notes)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.settle(pg, 500)
            if pg.locator('.dci-pools-toggle').get_attribute('aria-expanded') != 'true':
                pg.click('.dci-pools-toggle'); H.settle(pg, 200)
            c0 = cells(pg)['performance']
            pg.click('.dci-dm-col[data-dmcol=performance] [data-act=dm-lcd-menu]'); H.settle(pg, 200)
            opts = [re.sub(r'\s+', ' ', x).strip() for x in pg.locator('.dci-dm-lcdmenu .dci-dm-opt').all_inner_texts()]
            print(f'{part}) Matrix:', c0, '| ▾:', opts)
            if part == 'A':
                pg.click('.dci-dm-lcdmenu [data-pick=single]'); H.settle(pg, 300)
                c1 = cells(pg)['performance']
                pg.click('[data-act=dm-apply]'); H.settle(pg, 500)
                rows = lib(pg)
                print('   einzelne Tage:', c1, '| Liberty:', rows)
                ok = len(c0) == 1 and c0[0][0].endswith('· 1980-06') and opts == ['2 single days: 1980-06-16 · 1980-06-19 – one relationship per day',
                                                                                   'period: 1980-06-16 – 1980-06-19', 'month only: 1980-06'] \
                    and [c[0] for c in c1] == ['Performance 1 · 1980-06-16', 'Performance 2 · 1980-06-19'] \
                    and sorted(r[1] for r in rows) == ['1980-06-16', '1980-06-19'] and all(r[0] == list(range(1, 11)) for r in rows)
            else:
                pool0 = pg.locator('.dci-pchip-date').count()
                pg.click('.dci-dm-lcdmenu [data-pick=range]'); H.settle(pg, 300)
                c1 = cells(pg)['performance']
                pool1 = pg.locator('.dci-pchip-date').count()
                print('   Zeitraum:', c1, '| Pool vorher/nachher:', pool0, pool1)
                ok = len(c0) == 1 and c0[0][0].endswith('· 2016-11') and opts[0] == '2 single days: 2016-11-07 · 2016-11-08 – one relationship per day' \
                    and opts[1:] == ['period: 2016-11-07 – 2016-11-08', 'month only: 2016-11'] and len(c1) == 1 and c1[0][0].endswith('2016-11-07 – 2016-11-08') \
                    and pg.locator('.dci-dm-col[data-dmcol=performance] [data-act=dm-lcd-menu]').count() == 1 and pool0 == pool1 == 2
            print(f'{part})', ok, '| Fehler:', errs)
            results += [ok, not errs]
            pg.close()
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_periodsplit():
    """Credits Importer 3.37.12: a period in the matrix or the pool split into its days (collected item 162).
    A) "Recorded 19 & 20. 01. 2009 at …": the month in the matrix (D022) with ▾; the period chosen – the cell keeps a ▾ now
       (until 3.37.11 none): "2 single days: 2009-01-19 · 2009-01-20 – one relationship per day", "month only: 2009-01"; the
       single days → two cells.
    B) "Recorded November 7–8, 2016 at …": the period in the pool has "⇢ 2 days"; a click – the pool gets both days, the
       button goes, the log says so."""
    import re
    import zooid
    from common_rows import cells

    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        for part, notes in (('A', 'Recorded 19 & 20. 01. 2009 at Scholes Street Studio, Brooklyn, New York.'),
                            ('B', 'Recorded November 7–8, 2016 at Scholes Street Studio, Brooklyn, New York.')):
            zooid.setup(notes)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.settle(pg, 500)
            if pg.locator('.dci-pools-toggle').get_attribute('aria-expanded') != 'true':
                pg.click('.dci-pools-toggle'); H.settle(pg, 200)
            MENU = '.dci-dm-col[data-dmcol=performance] [data-act=dm-lcd-menu]'
            if part == 'A':
                c0 = cells(pg)['performance']
                pg.click(MENU); H.settle(pg, 200)
                pg.click('.dci-dm-lcdmenu [data-pick=range]'); H.settle(pg, 300)
                c1 = cells(pg)['performance']
                has = pg.locator(MENU).count()
                pg.click(MENU); H.settle(pg, 200)
                opts = [re.sub(r'\s+', ' ', x).strip() for x in pg.locator('.dci-dm-lcdmenu .dci-dm-opt').all_inner_texts()]
                pg.click('.dci-dm-lcdmenu [data-act=dm-period][data-pick=single]'); H.settle(pg, 300)
                c2 = cells(pg)['performance']
                print('A) Matrix:', c0, '→ Zeitraum:', c1, '| ▾:', has, opts, '→', c2)
                ok = len(c0) == 1 and c0[0][0].endswith('· 2009-01') and len(c1) == 1 and c1[0][0].endswith('2009-01-19 – 2009-01-20') and has == 1 \
                    and opts == ['2 single days: 2009-01-19 · 2009-01-20 – one relationship per day', 'month only: 2009-01'] \
                    and [c[0].split(' · ')[-1] for c in c2] == ['2009-01-19', '2009-01-20']
            else:
                CHIPS = "[...document.querySelectorAll('.dci-pchip-date')].map(c => [c.querySelector('.dci-chip-main') && __chipText(c.querySelector('.dci-chip-main')).replace(/\\s+/g, ' ').trim(), (c.querySelector('[data-act=pool-split]') || {}).textContent || ''])"
                p0 = pg.evaluate(CHIPS)
                pg.locator('[data-act=pool-split]').first.click(); H.settle(pg, 300)
                p1 = pg.evaluate(CHIPS)
                logs = [x[9:] for x in pg.locator('#dci-log li').all_inner_texts() if 'split into its days' in x]
                print('B) Pool:', p0, '→', p1, '| Protokoll:', logs)
                labels = [x[0].split(' 0 ')[0].split(' · ')[-1] for x in p1]
                ok = any(x[1] == '⇢ 2 days' and '2016-11-07 – 2016-11-08' in x[0] for x in p0) and not any(x[1] for x in p1) \
                    and any('2016-11-07' == l.split(' ')[0] for l in labels) and any('2016-11-08' == l.split(' ')[0] for l in labels) \
                    and logs and logs[0].endswith('→ 2016-11-07, 2016-11-08')
            print(f'{part})', ok, '| Fehler:', errs)
            results += [ok, not errs]
            pg.close()
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_trackpool():
    """Dates for some tracks (Discogs notes of Zooid – Cut You Where You Was): found dates are placed in the date
    matrix as suggestions with their track groups and studios; "Apply" splits the rows; applying again gives the
    same rows; removing a date and applying again brings the rows back together. [3.32.0] Without D022 (periods and
    "choose" as before)."""
    H.RULES_OFF = ['D022', 'D036', 'S083']  # [3.178.0] and without D036: two days in a row as one period, to be split here
    # [3.32.0] about the period and "choose": without D022 (what the days have in common at once)
    import re
    import zooid
    from common_rows import lib, cells, stage

    PW = sync_playwright().start()


    def run(notes, label):
        zooid.setup(notes)
        b = PW.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 500)
        return b, pg, errs

    # 1) two sessions, the second on two consecutive days
    b, pg, errs = run(zooid.NOTES_TWO_DAYS, 'zwei Tage')
    print('Meldung:', [m[:90] for m in pg.locator('.dci-msg').all_inner_texts()])
    print('Matrix (Vorschläge):', cells(pg)['performance'])
    print('Track-Pool:', pg.locator('.dci-tracks-bar .dci-chip-main').all_inner_texts())
    before = lib(pg)
    pg.locator('[data-act=dm-apply]').first.evaluate('b => b.click()'); H.settle(pg, 500)
    for n in ['Liberty Ellman', 'Henry Threadgill', 'Jose Davila', 'Brooklyn Recording', 'Scholes Street Studio']:
        print(f'  {n}:', lib(pg, n))
    want = sorted([([1, 2, 3, 4, 5], '2025-06-25'), ([6, 7, 8, 9, 10], '2025-06-23 – 2025-06-24')])
    ok1 = sorted(lib(pg)) == want and before == [([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], '')] \
        and lib(pg, 'Brooklyn') == [([1, 2, 3, 4, 5], '2025-06-25')] and lib(pg, 'Scholes') == [([6, 7, 8, 9, 10], '2025-06-23 – 2025-06-24')] \
        and lib(pg, 'Jose Davila') == [([6, 7, 8, 9, 10], '2025-06-23 – 2025-06-24')] and not any(c[2] for c in cells(pg)['performance'])
    # applying again gives the same rows (no further copies)
    pg.locator('[data-act=dm-apply]').first.evaluate('b => b.click()'); H.settle(pg, 400)
    ok1b = sorted(lib(pg)) == want
    print('Zweites „Anwenden“ unverändert:', ok1b)
    stage(pg)
    staged = pg.evaluate("""MB.relationshipEditor.state.added.filter(r => ['Liberty Ellman', 'Scholes Street Studio', 'Brooklyn Recording'].includes(r.entity0.name)).length""")
    print('Vorgemerkt (Liberty, Studios):', staged, '(erwartet 20)')
    # 1b) the second date goes: Liberty's rows come back together, the second part loses its date
    pg.locator('.dci-dm-col[data-dmcol=performance] .dci-dm-cell').nth(1).locator('[data-act=dm-remove]').first.click(); H.settle(pg, 200)
    print('Hinweis nach Entfernen:', pg.locator('[data-el=dates] .dci-dm-pending').first.inner_text())
    pg.locator('[data-act=dm-apply]').first.evaluate('b => b.click()'); H.settle(pg, 400)
    print('Nach Entfernen von Performance 2 + Anwenden – Liberty:', lib(pg), '| Scholes:', lib(pg, 'Scholes'))
    ok1c = sorted(lib(pg)) == sorted([([1, 2, 3, 4, 5], '2025-06-25'), ([6, 7, 8, 9, 10], '')]) and lib(pg, 'Scholes') == [([6, 7, 8, 9, 10], '')]  # (the studio stays on the tracks the notes give it)
    results = [ok1 and ok1b, ok1c, staged == 20, not errs]
    print('[zwei Tage]', results, '| Fehler:', errs)
    b.close()

    # 2) the second session on two separate days: the matrix asks ("choose"); single days → two rows per track
    b, pg, errs = run(zooid.NOTES_SEPARATE, 'getrennte Tage')
    print('Matrix:', cells(pg)['performance'], '| Wählen:', [re.sub(r'\s+', ' ', x) for x in pg.locator('.dci-dm-choose .dci-dm-opt').all_inner_texts()])
    print('Pool:', [re.sub(r'\s+', ' ', c) for c in pg.evaluate("[...document.querySelectorAll('.dci-pchip-date .dci-chip-main')].map(b => __chipText(b))")])
    pg.locator('[data-act=dm-apply]').first.evaluate('b => b.click()'); H.settle(pg, 400)
    print('  vor der Wahl – Liberty:', lib(pg), '|', [m[:60] for m in pg.locator('.dci-msg').all_inner_texts() if 'choose' in m])
    ok2a = lib(pg) == [([1, 2, 3, 4, 5], '2025-06-25'), ([6, 7, 8, 9, 10], '')] and pg.locator('.dci-pchip-date').count() == 6  # (the month the days have in common too)
    pg.click('.dci-dm-choose [data-act=dm-choose][data-pick=single]'); H.settle(pg, 200)
    print('  gewählt „einzeln“:', cells(pg)['performance'])
    pg.locator('[data-act=dm-apply]').first.evaluate('b => b.click()'); H.settle(pg, 400)
    print('  Liberty Ellman:', lib(pg))
    print('  Scholes Street Studio:', lib(pg, 'Scholes'))
    stage(pg)
    n_lib = pg.evaluate("MB.relationshipEditor.state.added.filter(r => r.entity0.name === 'Liberty Ellman').length")
    results += [ok2a, n_lib == 15, not errs]
    print('[getrennte Tage] Liberty vorgemerkt:', n_lib, '(erwartet 15: 5 + 5×2) |', results[-3:], '| Fehler:', errs)
    b.close()

    # 3) "as single dates" for the consecutive days: the period's suggestion is replaced by two single dates
    b, pg, errs = run(zooid.NOTES_TWO_DAYS, 'einzelne Tage')
    pg.click('[data-el=datefind] summary')
    pg.locator('[data-el=datefind-list] li').nth(1).locator('[data-act=datefind-split]').click(); H.settle(pg, 200)
    pg.locator('[data-el=datefind-list] li').nth(1).locator('[data-act=datefind-use][data-group=performance]').click(); H.settle(pg, 300)
    m = cells(pg)['performance']
    print('Matrix:', m)
    print('Fundliste:', re.sub(r'\s+', ' ', pg.locator('[data-el=datefind-list] li').nth(1).inner_text())[:140])
    pg.locator('[data-act=dm-apply]').first.evaluate('b => b.click()'); H.settle(pg, 400)
    print('  Liberty Ellman:', lib(pg))
    ok3 = len(m) == 3 and sorted(lib(pg)) == sorted([([1, 2, 3, 4, 5], '2025-06-25'), ([6, 7, 8, 9, 10], '2025-06-23'), ([6, 7, 8, 9, 10], '2025-06-24')])
    results += [ok3, not errs]
    print('[einzelne Tage]', results[-2:], '| Fehler:', errs)
    b.close()
    PW.stop()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_reldate():
    """Import 3.10.0: a date of the date matrix only for the release level.
    The Discogs notes give two performance dates (the studio days in March, a release concert in June). In the column
    "Performance" the June date is marked "Release level". [3.32.0] Without D022 (the March period as before).
    A) Applied: the rows on recordings take only the March dates (no copy for June), a row on the release level takes June.
    B) A row switched from recording to the release level takes the June date at once; switched back, the March dates.
    C) A date typed into a row by hand stays when the row changes its level.
    D) The mark is stored with the matrix (after loading the dashboard again it is still there)."""
    H.RULES_OFF = ['D022', 'S083']  # [3.32.0] about the period and "choose": without D022 (what the days have in common at once)
    from common_rows import rows_of

    # instruments on the release level exist in MusicBrainz too
    H.lt(44, '67555849-61e5-455b-96e3-29733f0115f5', 'instrument', 'artist', 'release', (14, 1, 194, 596))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    orig = H.discogs_release


    def release():
        d = orig()
        d['notes'] = 'Recorded March 1–3, 2001 at Abbey Road Studios. Recorded live at the release concert June 5, 2001.'
        return d


    H.discogs_release = release
    level = lambda pg, name, lv: pg.evaluate(f"""(() => {{ const g = [...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === '{name}');
  g.querySelector('tr.dci-row [data-act=level][data-level={lv}]').click(); }})()""")
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 500)
        cells = pg.evaluate("[...document.querySelectorAll('.dci-dm-col[data-dmcol=performance] .dci-dm-cell')].map(c => [c.dataset.id, c.querySelector('.dci-chip-main').textContent.trim()])")
        print('Spalte Performance:', cells)
        june = next(cid for cid, t in cells if '2001-06-05' in t)
        pg.check(f'[data-f=dm-rel][data-cell="{june}"]'); H.settle(pg, 300)
        level(pg, 'Guitar Guy', 'release'); H.settle(pg, 300)
        pg.locator('[data-el=dates] .dci-apply').first.evaluate('b => b.click()'); H.settle(pg, 800)
        bass, guitar = rows_of(pg, 'Bass Man'), rows_of(pg, 'Guitar Guy')
        print('A) Bass Man:', bass, '| Guitar Guy (Release):', guitar)
        ok_a = bass == ['4 of 4 tracks | 2001-03-01 – 2001-03-03'] and guitar and guitar[0].endswith('| 2001-06-05')
        results.append(ok_a)
        # B) switching the level
        level(pg, 'Bass Man', 'release'); H.settle(pg, 400)
        up = rows_of(pg, 'Bass Man')
        level(pg, 'Bass Man', 'recording'); H.settle(pg, 400)
        back = rows_of(pg, 'Bass Man')
        logs = [x[9:] for x in pg.locator('#dci-log li').all_inner_texts() if 'new level' in x]
        print('B) Bass Man → Release:', up, '| zurück:', back, '|', logs[-1:])
        ok_b = up and up[0].endswith('| 2001-06-05') and back == ['4 of 4 tracks | 2001-03-01 – 2001-03-03'] and len(logs) >= 2
        results.append(ok_b)
        # C) a date typed by hand stays
        g = pg.locator('section.dci-group').filter(has=pg.locator('.dci-gname strong', has_text='Keys Guy')).first
        g.locator('[data-act=date-edit]').first.click(); H.settle(pg, 200)
        g.locator('[data-f=rd-by]').first.fill('1999'); g.locator('[data-f=rd-by]').first.dispatch_event('input'); H.settle(pg, 200)
        level(pg, 'Keys Guy', 'release'); H.settle(pg, 400)
        keys = rows_of(pg, 'Keys Guy')
        print('C) Keys Guy (eigenes Datum) → Release:', keys)
        ok_c = keys and keys[0].split(' | ')[1].startswith('1999')
        results.append(ok_c)
        # D) stored with the matrix, and still there after the dashboard was loaded again
        pg.reload(); pg.add_script_tag(content=H.MAIN); pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 500)
        # ([F-TESTFLAKY] 3.296.0) the stored value itself is waited for – a quiet page does not say that it was written
        H.wait_ok(pg, f"((JSON.parse(localStorage.getItem('dci-date-matrix:{H.REL}') || '{{}}').cells) || []).filter(c => c.rel).length === 1", 15)
        stored = pg.evaluate(f"(JSON.parse(localStorage.getItem('dci-date-matrix:{H.REL}')).cells || []).filter(c => c.rel).map(c => c.date)")
        june_id = pg.evaluate(f"(JSON.parse(localStorage.getItem('dci-date-pool:{H.REL}')) || []).filter(d => d.begin && d.begin.month === 6).map(d => d.id)")
        print('D) nach Neuladen als Release-Ebene markiert:', stored, '| Juni-Datum:', june_id)
        ok_d = len(stored) == 1 and stored[0] in june_id
        results.append(ok_d)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_assistnotes():
    """Credits Importer 3.40.12 (collected item Z-AP): the notes of Discogs 3749161 "Assist" – "Tracks A1 and A2 recorded on 9 November
    1985 in Hiroshima", "Track A3 … in Tokyo, Meguro Fukushi Center", "Track B … in Tokyo, Zojoji Hall".
    A) The area Hiroshima (A1–A2), the places Meguro Fukushi Center (Tokyo) (A3; "Center" a word of places, T051) and Zojoji Hall
       (Tokyo) (B) – no area Tokyo (until 3.40.11 "Tokyo (Meguro Fukushi Center)").
    B) "Apply": each row its date – also the area's "recorded in" (until 3.40.11 in no date group: no date).
    C) Discogs lists "Recorded At – Shinjuku Pit Inn" (no word of places) and the notes say "… in Tokyo, Shinjuku Pit Inn": that place,
       one entry (Discogs's), no area Tokyo."""
    POS = ['A1', 'A2', 'A3', 'B']
    NOTES = ('Tracks A1 and A2 recorded on 9 November 1985 in Hiroshima\nTrack A3 recorded on 21 November 1985 in Tokyo, Meguro Fukushi Center\n'
             'Track B recorded on 12 November 1985 in Tokyo, Zojoji Hall')
    orig = H.discogs_release
    run = {'listed': False}

    def rel():
        d = orig()
        d['notes'] = NOTES.replace('Meguro Fukushi Center', 'Shinjuku Pit Inn') if run['listed'] else NOTES
        for t, pos in zip(d['tracklist'], POS):
            t['position'] = pos
        d['companies'] = [c for c in d['companies'] if c['entity_type_name'] != 'Recorded At']
        if run['listed']:
            d['companies'].append({'name': 'Shinjuku Pit Inn', 'entity_type_name': 'Recorded At', 'id': 1031, 'catno': ''})
        return d
    H.discogs_release = rel
    ws0 = H.ws_release

    def ws(full=False):
        d = ws0(full)
        for m in d['media']:
            for t, pos in zip(m['tracks'], POS):
                t['number'] = pos
        return d
    H.ws_release = ws
    H.COMPANIES[1031] = ('place', H.uid('eeeeeeee', 31), 'Shinjuku Pit Inn')
    H.MB_SEARCH.setdefault('area', []).append({'id': H.uid('eeeeeeee', 81), 'name': 'Hiroshima', 'disambiguation': '', 'score': 100, 'type': 'City'})
    ENT = """[...document.querySelectorAll('section.dci-group')].filter(g => /Hiroshima|Tokyo|Meguro|Zojoji|Shinjuku/.test(g.querySelector('.dci-gname').textContent))
      .map(g => [g.querySelector('.dci-gname').textContent.replace(/\\s+/g, ' ').trim(), [...g.querySelectorAll('tr.dci-row')].map(r => [(r.querySelector('.dci-drole') || { dataset: { raw: '' } }).dataset.raw.trim(),
        ((r.querySelector('.dci-notesfrom') || {}).textContent || '').replace(/\\s+/g, ' ').trim(), ((r.querySelector('.dci-c-date') || {}).textContent || '').replace(/\\s+/g, ' ').trim()])])"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        for listed in (False, True):
            run['listed'] = listed
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 1500)
            if not listed:
                e = pg.evaluate(ENT)
                names = [x[0] for x in e]
                print('A) Einträge:', names)
                results.append(names == ['AreaHiroshima', 'PlaceMeguro Fukushi Center (Tokyo)', 'PlaceZojoji Hall (Tokyo)'] or sorted(names) == sorted(['AreaHiroshima', 'PlaceMeguro Fukushi Center (Tokyo)', 'PlaceZojoji Hall (Tokyo)']))
                hs = pg.evaluate("(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Hiroshima'); return g ? g.dataset.group : ''; })()")
                pg.locator(f'section[data-group="{hs}"] [data-act=name-use]').first.click()
                H.settle(pg, 600)
                pg.click('[data-act=dm-apply]')
                H.settle(pg, 1500)
                e2 = {x[0].split(' (')[0]: x[1][0][2] for x in pg.evaluate(ENT)}
                print('B) Daten:', e2)
                results.append('1985-11-09' in e2.get('AreaHiroshima', '') and '1985-11-21' in e2.get('PlaceMeguro Fukushi Center', '') and '1985-11-12' in e2.get('PlaceZojoji Hall', ''))
            else:
                e = pg.evaluate(ENT)
                print('C) gelistet:', e)
                pit = [x for x in e if 'Shinjuku' in x[0]]
                results.append(len(pit) == 1 and pit[0][0].startswith('PlaceShinjuku Pit Inn') and not any(x[0].startswith('AreaTokyo') for x in e)
                               and 'Tracks A3 from the notes' in pit[0][1][0][1])
            print('Fehler:', errs)
            results.append(not errs)
            pg.close()
            ctx.close()
        b.close()
    H.discogs_release = orig
    H.ws_release = ws0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_review43():
    """Credits Importer 3.43.3 (full review, package P4): the date pool's entry edited, "update n rows?" declined – the rows keep
    their date as their own (the pool entry has the new one). Until 3.43.2 the rows stayed "of the entry": the event heads showed
    the entry's new date while the rows staged the old one."""
    import zooid
    from common_rows import lib
    zooid.setup('Recorded June 16, 1980 at Scholes Street Studio, Brooklyn, New York.')
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 300)
        pg.click('[data-act=dm-apply]'); H.settle(pg, 400)
        a0 = lib(pg)
        rid = pg.evaluate("[...document.querySelectorAll('.dci-pchip-date')].find(c => __chipText(c).includes('1980-06-16')).dataset.id")
        pg.click(f'[data-act=pool-edit][data-id="{rid}"]'); H.settle(pg, 150)
        pg.fill('[data-f=pf-bd]', '18')
        pg.fill('[data-f=pf-ed]', '18')
        pg.once('dialog', lambda d: d.dismiss())
        pg.click('[data-act=pool-save]'); H.settle(pg, 500)
        a1 = lib(pg)
        chip = pg.evaluate(f"__chipText(document.querySelector('.dci-pchip-date[data-id=\"{rid}\"]')).replace(/\\s+/g, ' ').trim()")
        print('A) Zeilen vorher:', a0, '| Eintrag geändert, nicht übernommen:', a1, '| Pool:', chip, '| Fehler:', errs)
        # (the entry no longer counts the rows: they are their own – until 3.43.2 "4 rows" of the entry with its new date)
        results.append(a0 == [(list(range(1, 11)), '1980-06-16')] and a1 == a0 and '1980-06-18' in chip and '0 rows' in chip and not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_catno():
    """Credits Importer 3.44.1 (collected item Z-CAT; Discogs 1565448 "Cascades"): "Music & Arts website states CD-4853(1)" in the
    Discogs notes is a catalogue number, no track list – no track group from it (until 3.44.0 "Music & Arts website states CD-4853 ·
    1"); "Published by Pub Co (1, 3)" next to it still gives its group."""
    orig = H.discogs_release

    def rel():
        d = orig()
        d['notes'] = 'Music & Arts website states CD-4853(1)\nPublished by Pub Co (1, 3).'
        return d
    H.discogs_release = rel
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 800)
        tgs = pg.evaluate("[...document.querySelectorAll('.dci-pchip-tg')].map(c => __chipText(c).replace(/\\s+/g, ' ').trim())")
        print('A) Track-Gruppen:', tgs, '| Fehler:', errs)
        results.append(not any('Music & Arts' in t for t in tgs) and any('Pub Co' in t for t in tgs) and not errs)
        b.close()
    H.discogs_release = orig
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_camd385():
    """Credits Importer 3.85.0 (collected item Z-CAMD, rule S129): a pasted text of a live recording – "Recorded live at Club X in
    May 2020.", "Cameras: Carl Cam", "Guitar: Gus Guitar".
    A) The date in the column Performance of the date matrix; applied: the camera row (misc "cameras", R110) gets the dates the guitar
       row gets, 2020-05 among them (until 3.84.0 none).
    B) Rule S129 off: the camera row no date."""
    import common_rows as C
    H.lt(129, H.LTS[129]['gid'], 'misc', 'artist', 'recording', (1150,))
    H.lt(63, H.LTS[63]['gid'], 'misc', 'artist', 'release', (1150,))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    TEXT = "Recorded live at Club X in May 2020.\nCameras: Carl Cam\nGuitar: Gus Guitar"
    results = []
    for off in (False, True):
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            if off:
                pg.evaluate("localStorage.setItem('dci-rules-off', JSON.stringify(['S129']))")
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.src_menu(pg, 'text-open')
            pg.fill('[data-f=text-src]', TEXT)
            pg.click('[data-act=text-load]')
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
            H.wait_still(pg, "document.body.innerHTML", 15, 300)
            perf = C.cells(pg).get('performance')
            pg.locator('[data-act=dm-apply]').evaluate('b => b.click()')
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            cam = [r.split(' | ')[1] for r in C.rows_of(pg, 'Carl Cam')]
            gus = [r.split(' | ')[1] for r in C.rows_of(pg, 'Gus Guitar')]
            print('B)' if off else 'A)', perf, '| Kamera:', cam, '| Gitarre:', gus)
            if off:
                results.append('2020-05' in gus and cam == [''])
            else:
                results.append(bool(perf) and '2020-05' in gus and cam == gus)
            results.append(not errs)
            b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_dat399():
    """Credits Importer 3.99.0 (collected item Z-DAT3, D013): "and"/"&" between more than two days.
    "Recorded: November 18 & 19 & 20, 2014 at the Alchemia Club, Krakow." → 2014-11-18 – 2014-11-20 (until 3.98.0 only 2014);
    "18 and 19 and 21 June 2015" → three dates; "November 18 & 19, 2014", "November 7, 8, 2016" as before; (review) "1 and 2 and
    12.2014" no list of days (December 2014), "19 & 20 & 21.01.2009" 19–21 January."""
    import json
    import subprocess
    NODE = r"""
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const f = (v) => [v.year, v.month, v.day].join('-');
console.log(JSON.stringify(['Recorded: November 18 & 19 & 20, 2014 at the Alchemia Club, Krakow.', '18 and 19 and 21 June 2015', 'November 18 & 19, 2014', 'November 7, 8, 2016',
  '1 and 2 and 12.2014', '19 & 20 & 21.01.2009']
  .map((t) => { const d = m.findDates(t)[0]; return d ? [d.text, f(d.value.begin), f(d.value.end), d.multi ? d.multi.length : 0] : null; })));
"""
    js = subprocess.run(['node', '-e', NODE, str(H.ROOT / 'mb-vibecode-credits-importer.user.js')], capture_output=True, text=True)
    out = json.loads(js.stdout) if not js.returncode else js.stderr[-300:]
    print('A)', out)
    # [3.178.0] (D036) up to three days in a row that are each named are single dates (until 3.177.0 one period)
    ok = out == [['November 18 & 19 & 20, 2014', '2014-11-18', '2014-11-18', 3], ['18 and 19 and 21 June 2015', '2015-6-18', '2015-6-18', 3],
                 ['November 18 & 19, 2014', '2014-11-18', '2014-11-18', 2], ['November 7, 8, 2016', '2016-11-7', '2016-11-7', 2],
                 # ((review) a day of a list ends where its number ends: no 1–2 December; the dotted form as before)
                 ['12.2014', '2014-12-', '2014-12-', 0], ['19 & 20 & 21.01.2009', '2009-1-19', '2009-1-19', 3]]
    print('Ergebnis:', 'OK' if ok else 'FEHLER', [ok])


def case_datp3102():
    """Credits Importer 3.102.0 (collected item Z-DATP, D031): the word naming the group of a date in the whole sentence before it –
    "This was recorded by Norwegian State radio, at the Hennie-Onstad art centre outside Oslo on September 11th 1983." a performance date
    ("recorded" 85 characters before it; until 3.101.0 none); the sentence before does not count ("Mixed in May. Then on June 2, 1990 …"
    stays without); (review) not past another date ("Recorded … on 3 May 1983, then … the summer of 1984 and … October 1985": 1984 and 1985
    without)."""
    import json
    import subprocess
    NODE = r"""
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const t = ['This was recorded by Norwegian State radio, at the Hennie-Onstad art centre outside Oslo on September 11th 1983. The first time I played with Rutherford and Guy.',
  'It was mixed by the engineer of the radio station some time later. Then on June 2, 1990 the band went home.',
  'Recorded at Studio X on 3 May 1983, then the band toured Europe through the whole of the summer of 1984 and Japan in October 1985.'];
const a = t.map((x) => m.findDates(x).map((d) => d.hint || '').join(','));
console.log(JSON.stringify(a));
"""
    js = subprocess.run(['node', '-e', NODE, str(H.ROOT / 'mb-vibecode-credits-importer.user.js')], capture_output=True, text=True)
    out = json.loads(js.stdout) if not js.returncode else js.stderr[-300:]
    print('A)', out)
    ok = out == ['performance', '', 'performance,,']
    print('Ergebnis:', 'OK' if ok else 'FEHLER', [ok])


def case_dat3104():
    """Credits Importer 3.104.0 (D033): days with a dot and only a space between them, beside a month name – "Recorded May, 6. 7, 2007
    Studio des deutschen Filmorchesters Babelsberg." 2007-05-06 – 2007-05-07 a performance date (until 3.103.0 only 2007); "May 6. 7.
    2007", "6. 7. Mai 2007" the same; "6. 7. 2007" (no month name) still the 6th of July; "May 6, 7, 2007" as before (D013). (review) As
    before: days not one after another ("6. 8. May 2007": the 8th), a number of a volume, a track … ("Vol. 1. 2. May 2007", "track 3. 4 May
    2001": the 2nd, the 4th), a name ("Guitar: Brian May 1. 2. 2007": 1 February), impossible days ("May 31. 32, 2007": the year)."""
    import json
    import subprocess
    NODE = r"""
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const f = (v) => [v.year, v.month, v.day].join('-');
console.log(JSON.stringify(['Recorded May, 6. 7, 2007 Studio des deutschen Filmorchesters Babelsberg.', 'Recorded May 6. 7. 2007.', 'Aufgenommen am 6. 7. Mai 2007.',
  'Recorded 6. 8. May 2007', 'Recorded 6. 7. 2007.', 'Recorded May 6, 7, 2007 at X.', 'Vol. 1. 2. May 2007', 'track 3. 4 May 2001', 'Guitar: Brian May 1. 2. 2007',
  'May 31. 32, 2007']
  .map((t) => { const d = m.findDates(t)[0]; return d ? [d.text, f(d.value.begin), f(d.value.end), d.multi ? d.multi.length : 0, d.hint] : null; })));
"""
    js = subprocess.run(['node', '-e', NODE, str(H.ROOT / 'mb-vibecode-credits-importer.user.js')], capture_output=True, text=True)
    out = json.loads(js.stdout) if not js.returncode else js.stderr[-300:]
    print('A)', out)
    # [3.178.0] (D036) two days in a row that are each named are two single dates (until 3.177.0 one period)
    ok = out == [['May, 6. 7, 2007', '2007-5-6', '2007-5-6', 2, 'performance'], ['May 6. 7. 2007', '2007-5-6', '2007-5-6', 2, 'performance'],
                 ['6. 7. Mai 2007', '2007-5-6', '2007-5-6', 2, 'performance'], ['8. May 2007', '2007-5-8', '2007-5-8', 0, 'performance'],
                 ['6. 7. 2007', '2007-7-6', '2007-7-6', 0, 'performance'], ['May 6, 7, 2007', '2007-5-6', '2007-5-6', 2, 'performance'],
                 ['2. May 2007', '2007-5-2', '2007-5-2', 0, ''], ['4 May 2001', '2001-5-4', '2001-5-4', 0, ''], ['1. 2. 2007', '2007-2-1', '2007-2-1', 0, ''],
                 ['2007', '2007--', '2007--', 0, '']]
    print('Ergebnis:', 'OK' if ok else 'FEHLER', [ok])


def case_dtrk3121():
    """Credits Importer 3.121.0 (collected item Z-DTRK, S189): the notes of Discogs 31535431 (Albert Ayler), shortened – two media
    (1-1 … 1-3, 2-1), each date line begins with its tracks as Discogs numbers them, across the media too:
    "1-1 to 1-2 recorded September 3rd, 1964" / "Live at Club Montmartre, Copenhagen, Denmark" / "1-3 to 2-1 recorded November 9, 1964
    in Hilversum, The Netherlands".
    A) Performance: 1964-09-03 on tracks 1-1, 1-2 and 1964-11-09 on 1-3, 2-1 (until 3.120.0 both on all tracks).
    B) Club Montmartre – the place line right below a date line belongs to it: recorded at on 1-1, 1-2 (until 3.120.0 all tracks)."""
    H.MEDIA = [3, 1]
    POS = ['1-1', '1-2', '1-3', '2-1']
    NOTES = """1-1 to 1-2 recorded September 3rd, 1964
Live at Club Montmartre, Copenhagen, Denmark
1-3 to 2-1 recorded November 9, 1964 in Hilversum, The Netherlands"""
    orig = H.discogs_release

    def rel():
        d = orig()
        d['notes'] = NOTES
        for t, pos in zip(d['tracklist'], POS):
            t['position'] = pos
        d['companies'] = [c for c in d['companies'] if c['entity_type_name'] != 'Recorded At']
        return d

    H.discogs_release = rel
    PLACES = """[...document.querySelectorAll('section.dci-group')].filter(g => /Montmartre/.test(g.querySelector('.dci-gname strong').textContent))
      .map(g => [g.querySelector('.dci-gname strong').textContent.trim(), [...g.querySelectorAll('tr.dci-row')].map(r => [(r.querySelector('.dci-drole') || { dataset: { raw: '' } }).dataset.raw.trim(),
        ((r.querySelector('.dci-notesfrom') || {}).textContent || '').replace(/\\s+/g, ' ').trim(), (r.querySelector('.dci-tracks, [data-f=tracks]') || r).textContent.replace(/\\s+/g, ' ').trim().slice(0, 60)])])"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 1500)
        pool = {d['id']: d for d in pg.evaluate(f"JSON.parse(localStorage.getItem('dci-date-pool:{H.REL}') || '[]')")}
        tgs = {g['id']: g for g in pg.evaluate(f"JSON.parse(localStorage.getItem('dci-track-pool:{H.REL}') || '[]')")}
        mx = pg.evaluate(f"JSON.parse(localStorage.getItem('dci-date-matrix:{H.REL}') || '{{}}')")
        cells = sorted((c['col'], pool[c['date']]['begin'].get('month'), pool[c['date']]['begin'].get('day'), [tgs[t]['tracks'] for t in c['tgs']]) for c in mx.get('cells', []))
        print('A) Matrix:', cells)
        results.append(cells == [('performance', 9, 3, [[0, 1]]), ('performance', 11, 9, [[2, 3]])])
        places = pg.evaluate(PLACES)
        print('B) Ort:', places)
        results.append(len(places) == 1 and [r[0] for r in places[0][1]] == ['Recorded At'] and '1-1' in places[0][1][0][1] and '1-3' not in places[0][1][0][1])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_notesplace3218():
    """Credits Importer 3.218.0 (collected item Z-NOTESPLACETRACKS, S459): the notes of Discogs 31535431 (Albert Ayler), shortened – two
    media (1-1, 1-2, 2-1, 2-2); Discogs's companies "Recorded At – Jazzhus Montmartre" and "Recorded At – Hilversum, Holland" for the whole
    release; the notes give the tracks: "1-1 recorded September 3rd, 1964" / "Live at Club Montmartre, Copenhagen, Denmark", "1-2 to 2-1
    recorded September 14, 1964 in Copenhagen, Denmark", "2-2 recorded November 9, 1964 in Hilversum, The Netherlands".
    A) Club Montmartre (the notes) recorded at on 1-1 only; Jazzhus Montmartre (Discogs) on 1-1 only too – the same place under another
       name perhaps (renamed): both entries, a hint at each.
    B) Copenhagen: recorded in (an area) on 1-2, 2-1 – no place there.
    C) Hilversum, Holland: on 2-2 only (its city named by the notes)."""
    H.MEDIA = [2, 2]
    POS = ['1-1', '1-2', '2-1', '2-2']
    NOTES = """1-1 recorded September 3rd, 1964
Live at Club Montmartre, Copenhagen, Denmark
1-2 to 2-1 recorded September 14, 1964 in Copenhagen, Denmark
2-2 recorded November 9, 1964 in Hilversum, The Netherlands"""
    orig = H.discogs_release

    def rel():
        d = orig()
        d['notes'] = NOTES
        for t, pos in zip(d['tracklist'], POS):
            t['position'] = pos
        d['companies'] = [c for c in d['companies'] if c['entity_type_name'] != 'Recorded At'] + [
            {'name': 'Jazzhus Montmartre', 'entity_type_name': 'Recorded At', 'id': 1102, 'catno': ''},
            {'name': 'Hilversum, Holland', 'entity_type_name': 'Recorded At', 'id': 1103, 'catno': ''}]
        return d

    H.discogs_release = rel
    PLACES = """[...document.querySelectorAll('section.dci-group')].filter(g => /Montmartre|Copenhagen|Hilversum/.test(g.querySelector('.dci-gname strong').textContent))
      .map(g => [g.querySelector('.dci-gname strong').textContent.trim(), [...g.querySelectorAll('tr.dci-row')].map(r => [(r.querySelector('.dci-drole') || { dataset: { raw: '' } }).dataset.raw.trim(),
        (r.querySelector('.dci-tracks, [data-f=tracks]') || r).textContent.replace(/\\s+/g, ' ').trim().slice(0, 60)]),
        ((g.querySelector('.dci-renamed') || {}).textContent || '').trim()])"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 1500)
        places = pg.evaluate(PLACES)
        for x in places:
            print('  Ort:', x[0], [r[0] for r in x[1]], '| Hinweis:', x[2])
        names = [x[0] for x in places]
        hint = {x[0]: x[2] for x in places}
        role = {x[0]: [r[0] for r in x[1]] for x in places}
        tr = {n: pg.evaluate("""(name) => [...document.querySelectorAll('.dci-group')].filter(g => g.querySelector('.dci-gname strong').textContent.trim() === name)
          .flatMap(g => [...g.querySelectorAll('tr.dci-tracksrow')].map(t => [...t.querySelectorAll('input[data-f=track]:checked')].map(c => Number(c.dataset.i) + 1)))""", n) for n in names}
        print('   Tracks:', tr)
        results.append(tr.get('Club Montmartre') == [[1]] and tr.get('Jazzhus Montmartre') == [[1]] and bool(hint.get('Club Montmartre')) and bool(hint.get('Jazzhus Montmartre')))
        results.append(tr.get('Copenhagen') == [[2, 3]] and role.get('Copenhagen') == ['Recorded In'])
        hv = [n for n in names if n.startswith('Hilversum')]
        results.append(len(hv) == 1 and tr.get(hv[0]) == [[4]])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_cdtracks3176():
    """Credits Importer 3.176.0 (collected items Z-NAMEROLE-NOSEP, Z-CDTRACKS; S300): a booklet's lineup in the notes of a release of
    two media (3 + 1 tracks; the source numbers its tracks 1 … 4): "Anna Berg piano (CD1 2)", "Ben Holt guitar (CD1 1, 3; CD2 1)",
    "Clara Stein conductor".
    A) Anna Berg: piano on track 1-2 only. B) Ben Holt: guitar on 1-1, 1-3, 2-1 (three of four tracks). C) Clara Stein: conductor, all tracks."""
    H.MEDIA = [3, 1]
    NOTES = """Anna Berg piano (CD1 2)
Ben Holt guitar (CD1 1, 3; CD2 1)
Clara Stein conductor"""
    orig = H.discogs_release

    def rel():
        d = orig()
        d['notes'] = NOTES
        return d

    H.discogs_release = rel
    ROWS = """[...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(),
      [...g.querySelectorAll('tr.dci-row')].map(r => [(r.querySelector('.dci-drole') || { dataset: { raw: '' } }).dataset.raw.trim(),
        (r.querySelector('.dci-tracks, [data-f=tracks]') || r).textContent.replace(/\\s+/g, ' ').trim().slice(0, 80)])])
      .filter(g => /Anna Berg|Ben Holt|Clara Stein/.test(g[0]))"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 1000)
        rows = dict((g[0], g[1]) for g in pg.evaluate(ROWS))
        print('Zeilen:', rows)
        tr = pg.evaluate("""(() => { const out = {}; for (const g of document.querySelectorAll('section.dci-group')) { const n = g.querySelector('.dci-gname strong').textContent.trim();
          if (!/Anna Berg|Ben Holt|Clara Stein/.test(n)) continue; out[n] = [...g.querySelectorAll('tr.dci-row')].map(r => r.textContent.replace(/\\s+/g, ' ').trim().slice(0, 200)); } return out; })()""")
        print('Text der Zeilen:', tr)
        a = ' '.join(tr.get('Anna Berg', []))
        bh = ' '.join(tr.get('Ben Holt', []))
        c = ' '.join(tr.get('Clara Stein', []))
        print('A) Anna Berg:', a[:160])
        results.append('iano' in a and '1-2' in a and '1-1' not in a and '2-1' not in a)
        print('B) Ben Holt:', bh[:160])
        results.append('uitar' in bh and '1-1' in bh and '1-3' in bh and '2-1' in bh and '1-2' not in bh)
        print('C) Clara Stein:', c[:160])
        results.append('onduct' in c)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_classical3177():
    """Credits Importer 3.177.0 (collected items Z-CLASSICALLIST, Z-TRACKSOLOIST, Z-TRACKPAREN, Z-ARRGEN; S307, S308): a classical track
    list in the notes of the release (four tracks): "Jean Sibelius 1865–1957" / "Karelia Suite Op.11" / "Arr. Roger Harvey" /
    "1 I. Intermezzo 3.05" / "2 II. Ballade (Anna Berg piano) 4.10" / "3 III. Alla marcia (Paul Verlaine) 5.00".
    A) Jean Sibelius: composer of tracks 1–3 in the works matrix (not of track 4). B) Anna Berg: piano on track 2. C) Paul Verlaine: the
    dashboard asks – lyricist (suggested), composer, librettist or no relationship. D) Roger Harvey: arranger on the recordings of tracks
    1–3 – a row of his entry, not a writer in the works matrix (until 3.176.0 an arranger beside a composer went to the works, S006).
    E) The works matrix asks whether tracks 1–3 are parts of the suite "Karelia Suite Op.11"."""
    NOTES = """Jean Sibelius 1865–1957

Karelia Suite Op.11
Arr. Roger Harvey
1 I. Intermezzo 3.05
2 II. Ballade (Anna Berg piano) 4.10
3 III. Alla marcia (Paul Verlaine) 5.00"""
    orig = H.discogs_release

    def rel():
        d = orig()
        d['notes'] = NOTES
        return d

    H.discogs_release = rel
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 1000)
        tr = pg.evaluate("""(() => { const out = {}; for (const g of document.querySelectorAll('section.dci-group')) { const n = g.querySelector('.dci-gname strong').textContent.trim();
          if (!/Sibelius|Anna Berg|Verlaine|Roger Harvey/.test(n)) continue; out[n] = [...g.querySelectorAll('tr.dci-row')].map(r => [r.textContent.replace(/\\s+/g, ' ').trim().slice(0, 420),
            (r.querySelector('[data-f=level]') || {}).value || '']); } return out; })()""")
        one = lambda n: (tr.get(n) or [['', '']])[0]
        wm = pg.evaluate("""[0, 1, 2, 3].map(i => { const r = document.querySelector(`tr[data-work="${i}"]`); return r ? /composer waits for a work/.test(r.textContent) && !!r.querySelector('[title*="Jean Sibelius"], [aria-label*="Jean Sibelius"]') : null; })""")
        print('A) Sibelius in der Werk-Matrix (Tracks 1–4):', wm, '| Zeilen im Eintrag:', len(tr.get('Jean Sibelius') or []))
        # (track 1 has its work in MusicBrainz already: nothing is added to it)
        results.append(wm[1:] == [True, True, False] and not tr.get('Jean Sibelius'))
        print('B) Anna Berg:', one('Anna Berg')[0][:120])
        results.append('piano' in one('Anna Berg')[0] and '(2)' in one('Anna Berg')[0])
        print('C) Verlaine:', one('Paul Verlaine')[0][:300])
        results.append(all(w in one('Paul Verlaine')[0] for w in ('lyricist suggested', 'composer', 'librettist', 'no relationship')))
        print('D) Harvey:', one('Roger Harvey')[0][:160], '|', one('Roger Harvey')[1])
        harvey_wm = pg.evaluate("""[0, 1, 2, 3].some(i => { const r = document.querySelector(`tr[data-work="${i}"]`); return r && /Roger Harvey/.test(r.innerHTML); })""")
        print('D) Harvey in der Werk-Matrix:', harvey_wm)
        results.append('Arranged By' in one('Roger Harvey')[0] and '(1 to 3)' in one('Roger Harvey')[0] and not harvey_wm)
        asks = pg.evaluate("[...document.querySelectorAll('*')].filter(e => !e.children.length && /suite/.test(e.textContent) && /Karelia/.test(e.textContent)).map(e => e.textContent.replace(/\\s+/g, ' ').trim().slice(0, 120))")
        print('E) Suite:', asks[:3])
        results.append(any('Karelia Suite Op.11' in x for x in asks))
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_datelevel3178():
    """Credits Importer 3.178.0 (collected items Z-MEDIAHEAD, Z-DATELEVEL, Z-DAYLIST; D035, D036, D037, S312): the notes of a release of
    two media (3 + 1 tracks) – "CD 1" / "Recorded: November 27-29, 2016 at Alchemia Club, Kraków" / "CD 2" / "Recorded November 30, 2016
    at Radio Kraków".
    A) The column Performance of the date matrix: November 2016 for the tracks of medium 1 (what the days have in common – on the
       recordings); the period 27–29 with "Release level"; November 30 for the track of medium 2; November 30 with "Release level" too.
    B) Alchemia Club: recorded at on the tracks of medium 1; Radio Kraków on the track of medium 2.
    C) The same with the days named – "November 27, 28 & 29, 2016": three single days with "Release level" instead of the period.
    D) D035 off (the quick switch): no date with "Release level" – as until 3.177.0."""
    H.MEDIA = [3, 1]
    orig = H.discogs_release
    state = {'notes': '', 'off': []}

    def rel():
        d = orig()
        d['notes'] = state['notes']
        d['companies'] = [c for c in d['companies'] if c['entity_type_name'] != 'Recorded At']
        return d

    H.discogs_release = rel
    PLACES = """[...document.querySelectorAll('section.dci-group')].filter(g => /Alchemia|Radio Krak/.test(g.querySelector('.dci-gname strong').textContent))
      .map(g => [g.querySelector('.dci-gname strong').textContent.trim(), [...g.querySelectorAll('tr.dci-row')].map(r => ((r.querySelector('.dci-notesfrom') || {}).textContent || '').replace(/\\s+/g, ' ').trim())])"""

    def run(p, notes, off=()):
        state['notes'] = notes
        H.RULES_OFF = list(off)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 1500)
        pool = {d['id']: d for d in pg.evaluate(f"JSON.parse(localStorage.getItem('dci-date-pool:{H.REL}') || '[]')")}
        tgs = {g['id']: g for g in pg.evaluate(f"JSON.parse(localStorage.getItem('dci-track-pool:{H.REL}') || '[]')")}
        mx = pg.evaluate(f"JSON.parse(localStorage.getItem('dci-date-matrix:{H.REL}') || '{{}}')")
        day = lambda d: '-'.join(str(d[k]) for k in ('year', 'month', 'day') if d.get(k))
        cells = sorted(((day(pool[c['date']]['begin']) + ('..' + day(pool[c['date']]['end']) if day(pool[c['date']]['end']) != day(pool[c['date']]['begin']) else ''),
                        bool(c.get('rel')), [tgs[t]['tracks'] for t in c['tgs']]) for c in mx.get('cells', []) if c['col'] == 'performance'), key=str)
        places = pg.evaluate(PLACES)
        b.close()
        return cells, places, errs

    results = []
    with sync_playwright() as p:
        cells, places, errs = run(p, 'CD 1\nRecorded: November 27-29, 2016 at Alchemia Club, Kraków\nCD 2\nRecorded November 30, 2016 at Radio Kraków')
        print('A) Performance:', cells)
        results.append(cells == sorted([('2016-11', False, [[0, 1, 2]]), ('2016-11-27..2016-11-29', True, []), ('2016-11-30', False, [[3]])], key=str))   # (3.183.0, Z-DATEDUP: the single day once)
        print('B) Orte:', places)
        pl = dict((n, r) for n, r in places)
        results.append(len(pl) == 2 and 'Tracks 1–3' in ' '.join(pl.get('Alchemia Club', [])) and 'Tracks 4' in ' '.join(pl.get('Radio Kraków', [])))
        print('Fehler:', errs)
        results.append(not errs)
        cells, places, errs = run(p, 'CD 1\nRecorded: November 27, 28 & 29, 2016 at Alchemia Club, Kraków\nCD 2\nRecorded November 30, 2016 at Radio Kraków')
        print('C) Performance:', cells)
        results.append(cells == sorted([('2016-11', False, [[0, 1, 2]]), ('2016-11-27', True, []), ('2016-11-28', True, []), ('2016-11-29', True, []), ('2016-11-30', False, [[3]])], key=str) and not errs)
        cells, places, errs = run(p, 'CD 1\nRecorded: November 27-29, 2016 at Alchemia Club, Kraków\nCD 2\nRecorded November 30, 2016 at Radio Kraków', off=['D035'])
        print('D) ohne D035:', cells)
        results.append(cells == sorted([('2016-11', False, [[0, 1, 2]]), ('2016-11-30', False, [[3]])], key=str) and not errs)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_bybreak3187():
    """Credits Importer 3.187.0 (collected items Z-BYBREAKDATE, Z-WIKISEMI; S316, D038).
    A) The notes "All music composed and recorded by" / an empty line / "Stefano Musso in Spring 2023.": the date stands in the column
       Performance of the date matrix (until 3.186.0 only in the pool, without a group).
    B) In Node: a period for all tracks whose days are each named for a group of tracks adds nothing – tested in the dashboard with three
       media: "… on May 27, 2016 (Disc 1), May 26, 2016 (Disc 2) and December 11 & 12, 2015 (Disc 3)" and, below, "Recorded May 26–27,
       2016": no cell and no pool date for the period."""
    orig = H.discogs_release
    media0 = H.MEDIA
    state = {'notes': ''}

    def rel():
        d = orig()
        d['notes'] = state['notes']
        d['companies'] = []
        return d
    H.discogs_release = rel

    def run(p, notes, media=None):
        state['notes'] = notes
        H.MEDIA = media
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 1500)
        pool = {d['id']: d for d in pg.evaluate(f"JSON.parse(localStorage.getItem('dci-date-pool:{H.REL}') || '[]')")}
        mx = pg.evaluate(f"JSON.parse(localStorage.getItem('dci-date-matrix:{H.REL}') || '{{}}')")
        day = lambda d: '-'.join(str(d[k]) for k in ('year', 'month', 'day') if d and d.get(k))
        span = lambda e: day(e['begin']) + ('..' + day(e['end']) if day(e['end']) != day(e['begin']) else '')
        cells = sorted((c['col'], span(pool[c['date']])) for c in mx.get('cells', []))
        b.close()
        return cells, sorted(span(e) for e in pool.values()), errs

    results = []
    try:
        with sync_playwright() as p:
            cells, pool, errs = run(p, 'All music composed and recorded by\n\nStefano Musso in Spring 2023.')
            print('A)', cells, pool, errs)
            results.append(('performance', '2023') in cells and not errs)
            cells, pool, errs = run(p, 'All music recorded on May 27, 2016 (Disc 1), May 26, 2016 (Disc 2) and December 11 & 12, 2015 (Disc 3)\nRecorded May 26–27, 2016', media=[1, 1, 2])
            print('B)', cells, pool, errs)
            results.append(('performance', '2016-5-26') in cells and ('performance', '2016-5-27') in cells and '2016-5-26..2016-5-27' not in pool
                           and not any(d == '2016-5' for _c, d in cells) and not errs)
    finally:
        H.discogs_release = orig
        H.MEDIA = media0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_areas3179():
    """Credits Importer 3.179.0 (collected items Z-AREARELS, Z-PRINTEDIN; S313): the notes "Printed in the UK" / "Made in Germany" /
    "Mixed in Berlin" / "Mixed at Studio X".
    A) Entries for the areas UK and Germany, with the roles "Printed In" and "Made In". B) No entry Berlin: "Mixed at Studio X" is more
       precise. C) S313 off (the quick switch): no entry of an area."""
    orig = H.discogs_release
    state = {'off': []}

    def rel():
        d = orig()
        d['notes'] = 'Printed in the UK\nMade in Germany\nMixed in Berlin\nMixed at Studio X'
        return d

    H.discogs_release = rel

    def run(p, off=()):
        H.RULES_OFF = list(off)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 1000)
        groups = pg.evaluate("[...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(), [...g.querySelectorAll('tr.dci-row .dci-drole')].map(x => x.dataset.raw.trim())])")
        left = pg.evaluate("(() => { const r = [...document.querySelectorAll('.dci-ignored li, #dci-log li')].map(li => li.textContent.replace(/\\s+/g, ' ').trim().slice(0, 220)).filter(t => /more precise/.test(t)); return r; })()")
        b.close()
        return dict((n, r) for n, r in groups), left, errs

    results = []
    with sync_playwright() as p:
        g, left, errs = run(p)
        print('A)', {k: v for k, v in g.items() if k in ('UK', 'Germany', 'Berlin', 'Studio X')})
        results.append(g.get('UK') == ['Printed In'] and g.get('Germany') == ['Made In'] and 'Studio X' in g)
        print('B) Berlin als Eintrag:', 'Berlin' in g)
        results.append('Berlin' not in g and not errs)
        g2, _, errs2 = run(p, off=['S313'])
        print('C) ohne S313:', {k: v for k, v in g2.items() if k in ('UK', 'Germany', 'Berlin', 'Studio X')})
        results.append('UK' not in g2 and 'Germany' not in g2 and 'Berlin' not in g2 and 'Studio X' in g2 and not errs2)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_rel3132():
    """Credits Importer 3.132.0 (collected items Z-RELDATE, Z-FESTALL; D034, S220): relative dates and what the notes only mention.
    A) In Node: "last September", "earlier this year", "the following spring", "that summer", "two years ago", "letzten September",
       "im Frühjahr darauf", "el pasado septiembre", "septembre dernier", "il y a deux ans", "last winter" reckoned from a date of the text (a
       dateline "Berlin, June 2019", a date of the same paragraph); seasons as periods; two possible dates ("Berlin, June 2019" and "Oslo,
       May 2020") or none: nothing; "the last may be" no month.
    B) The dashboard, Discogs notes with a dateline, "This album was recorded last September at Studio X" (a sentence of the recording:
       2018-09 under Performance), a story ("The two first met at a concert at the Village Vanguard in July 2015 …"), a festival of a story
       ("Their friendship began at the 2011 Moers Festival …") and "Two years ago we played in Oslo for the first time.": 2015-07, 2011 and
       2017 not in the pool, no place Village Vanguard; the festival hint says "only mentioned".
    C) "Mentioned dates (3) ▾" at the right of "Dates & tracks": its list – the sentence, "Concert: Village Vanguard", the festival, "reckoned
       from “June 2019”"; "→ Date pool" takes 2015-07 into the pool (the button then disabled)."""
    import json
    import subprocess
    NODE = r"""
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const T = ['Berlin, June 2019\n\nWe recorded this last September in Oslo.', 'Berlin, June 2019\n\nRecorded earlier this year at Studio X.',
 'In March 2018 we toured. The following spring we recorded the album.', 'Recorded that summer. It was 2015.', 'Recorded last September.',
 'Berlin, June 2019\nOslo, May 2020\n\nRecorded last September.', 'Wien, 3. Juni 2019\n\nAufgenommen im Frühjahr darauf und letzten September.',
 'Madrid, junio de 2019\n\nGrabado el pasado septiembre.', 'Paris, juin 2019\n\nEnregistré en septembre dernier, il y a deux ans.', 'November 2019: recorded last winter',
 'the last may be fine, 2019', 'In 2019 we toured. Recorded last September.'];
console.log(JSON.stringify(T.map((t) => m.findDates(t).filter((d) => d.rule === 'D034').map((d) => [d.text.replace(/\.$/, ''), m.formatDateValue(d.value), d.rel.text]))));
"""
    js = subprocess.run(['node', '-e', NODE, str(H.ROOT / 'mb-vibecode-credits-importer.user.js')], capture_output=True, text=True)
    out = json.loads(js.stdout) if not js.returncode else js.stderr[-400:]
    print('A)', out)
    results = [out == [[['last September', '2018-09', 'June 2019']], [['earlier this year', '2019', 'June 2019']], [['The following spring', '2019-03 – 2019-05', 'March 2018']],
                       [['that summer', '2015-06 – 2015-08', '2015']], [], [],
                       [['im Frühjahr darauf', '2020-03 – 2020-05', '3. Juni 2019'], ['letzten September', '2018-09', '3. Juni 2019']],
                       [['el pasado septiembre', '2018-09', 'junio de 2019']], [['septembre dernier', '2018-09', 'juin 2019'], ['il y a deux ans', '2017', 'juin 2019']],
                       [['last winter', '2018-12 – 2019-02', 'November 2019']], [], []]]
    NOTES = """Berlin, June 2019

This album was recorded last September at Studio X, Berlin.

The two first met at a concert at the Village Vanguard in July 2015 and have toured together ever since.

Their friendship began at the 2011 Moers Festival, where both were playing in other bands.

Two years ago we played in Oslo for the first time."""
    orig = H.discogs_release

    def rel():
        d = orig()
        d['notes'] = NOTES
        return d

    H.discogs_release = rel
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 1500)
        fmt = lambda d: '-'.join(str(d['begin'][k]).zfill(2 if k != 'year' else 4) for k in ('year', 'month') if d['begin'].get(k))
        pool = {d['id']: d for d in pg.evaluate(f"JSON.parse(localStorage.getItem('dci-date-pool:{H.REL}') || '[]')")}
        mx = pg.evaluate(f"JSON.parse(localStorage.getItem('dci-date-matrix:{H.REL}') || '{{}}')")
        cells = sorted((c['col'], fmt(pool[c['date']])) for c in mx.get('cells', []) if c['date'] in pool)
        dates = sorted(fmt(d) for d in pool.values())
        vv = pg.evaluate("[...document.querySelectorAll('section.dci-group .dci-gname strong')].some(x => /Vanguard/.test(x.textContent))")
        fest = pg.evaluate("[...document.querySelectorAll('.dci-festival p')].map(p => [p.textContent.replace(/\\s+/g, ' ').trim().slice(0, 80), !!p.querySelector('.dci-festival-mention')])")
        print('B) Pool:', dates, '| Matrix:', cells, '| Vanguard:', vv, '| Festival:', fest)
        results.append(cells == [('performance', '2018-09')] and '2019-06' in dates and not any(x.startswith(('2015', '2011', '2017')) for x in dates)
                       and not vv and len(fest) == 1 and 'Moers' in fest[0][0] and fest[0][1])
        chip = pg.evaluate("(document.querySelector('.dci-pools-head .dci-pools-r [data-act=mention-toggle]') || {}).textContent")
        pg.click('[data-act=mention-toggle]')
        H.settle(pg, 300)
        items = pg.evaluate("""[...document.querySelectorAll('[data-el=mention] li')].map(li => [li.dataset.mention, (li.querySelector('code') || {}).textContent || '',
          [...li.querySelectorAll('.dci-tg-tag')].map(t => t.textContent.trim()), (li.querySelector('.dci-mention-rel') || {}).textContent || '', li.querySelector('.dci-mention-line').textContent.slice(0, 30)])""")
        print('C) Chip:', chip, '| Liste:', items)
        by = {i[1]: i for i in items}
        results.append((chip or '').strip().startswith('Mentioned dates (3)') and set(by) == {'2015-07', '2011', '2017'}
                       and by['2015-07'][2] == ['Concert: Village Vanguard'] and any('Moers Festival' in t for t in by['2011'][2])
                       and 'reckoned from “June 2019” (2019-06)' in by['2017'][3] and by['2015-07'][4].startswith('“The two first met'))
        k = by['2015-07'][0]
        pg.click(f'[data-el=mention] li[data-mention="{k}"] [data-act=mention-pool]')
        H.settle(pg, 400)
        pool2 = pg.evaluate(f"JSON.parse(localStorage.getItem('dci-date-pool:{H.REL}') || '[]').map(d => [d.found, d.begin.year, d.begin.month])")
        dis = pg.evaluate(f"document.querySelector('[data-el=mention] li[data-mention=\"{k}\"] [data-act=mention-pool]').disabled")
        print('C2) Pool:', pool2, '| Knopf aus:', dis)
        results.append([f'mention:{k}', 2015, 7] in pool2 and dis)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_rel3132r():
    """Credits Importer 3.132.0 (review of Z-RELDATE, S220): the story's part of a sentence of the recording – "Aufgenommen im Mai 2019, nachdem die
    Band sich 2010 kennengelernt hatte.", "They met in 2008 and recorded this album in 2017." – 2010 and 2008 only mentioned, 2019-05 and 2017 in
    the pool; "In March 2018 the band went into the studio with producer John Doe for three days." stays in the pool (a long sentence of a
    studio); "→ Date pool" of a date the pool has from elsewhere still an entry of its own."""
    NOTES = """Aufgenommen im Mai 2019, nachdem die Band sich 2010 kennengelernt hatte.

In March 2018 the band went into the studio with producer John Doe for three days.

They met in 2008 and recorded this album in 2017.

The two first met in March 2018 and toured for a while."""
    orig = H.discogs_release

    def rel():
        d = orig()
        d['notes'] = NOTES
        return d

    H.discogs_release = rel
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 1500)
        fmt = lambda d: '-'.join(str(d['begin'][k]).zfill(2 if k != 'year' else 4) for k in ('year', 'month') if d['begin'].get(k))
        dates = sorted(fmt(d) for d in pg.evaluate(f"JSON.parse(localStorage.getItem('dci-date-pool:{H.REL}') || '[]')"))
        pg.click('[data-act=mention-toggle]')
        H.settle(pg, 300)
        items = pg.evaluate("[...document.querySelectorAll('[data-el=mention] li')].map(li => [li.dataset.mention, (li.querySelector('code') || {}).textContent || ''])")
        print('A) Pool:', dates, '| erwähnt:', items)
        results.append(dates == ['2017', '2018-03', '2019-05'] and sorted(v for _, v in items) == ['2008', '2010', '2018-03'])
        k = [k for k, v in items if v == '2018-03'][0]
        pg.click(f'[data-el=mention] li[data-mention="{k}"] [data-act=mention-pool]')
        H.settle(pg, 400)
        found = pg.evaluate(f"JSON.parse(localStorage.getItem('dci-date-pool:{H.REL}') || '[]').map(d => d.found)")
        dis = pg.evaluate(f"document.querySelector('[data-el=mention] li[data-mention=\"{k}\"] [data-act=mention-pool]').disabled")
        print('B)', found, dis)
        results.append(f'mention:{k}' in found and dis)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_crlfstale3207():
    """Credits Importer 3.207.0 (collected items Z-CRLFDATE, Z-DATESTALE; S404, S405): the notes as Bandcamp gives them, with "\\r\\n" –
    "All music composed and recorded by" / "Stefano Musso in Spring 2023." / "Mixed at Lunae studio, Lunigiana, Italy, June 2023.".
    A) S404 and S405 off (as 3.206.0): 2023 only in the pool ("Date 1"), Performance empty; Mix 2023-06.
    B) The same browser, S404 on, S405 off: still nothing new (the notes were placed already – the same text).
    C) The same browser, both on: 2023 placed in Performance and Composition, the pool's date named for its group.
    D) A browser of its own, the defaults: 2023 in Performance at once."""
    orig = H.discogs_release
    NOTES = 'All music composed and recorded by\r\nStefano Musso in Spring 2023.\r\n\r\nMixed at Lunae studio, Lunigiana, Italy, June 2023.\r\n'

    def rel():
        d = orig()
        d['notes'] = NOTES
        d['companies'] = []
        return d
    H.discogs_release = rel

    def stage(ctx, off):
        pg = ctx.new_page()
        errs = H.errors_of(pg)
        pg.goto(f'https://musicbrainz.org/release/{H.REL}/edit-relationships')
        pg.evaluate("(ids) => localStorage.setItem('dci-rules-off', JSON.stringify(ids))", off)
        pg.evaluate(H.VIEW_PRESET, 'full')
        pg.evaluate(H.ENTRIES_PRESET, H.ENTRIES_VIEW)
        pg.evaluate(H.REMEMBER_PRESET, H.REMEMBER)
        pg.evaluate(H.DM_FOLD_PRESET, H.DM_FOLD)
        pg.add_script_tag(content=H.MAIN)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 1500)
        pool = {d['id']: d for d in pg.evaluate(f"JSON.parse(localStorage.getItem('dci-date-pool:{H.REL}') || '[]')")}
        mx = pg.evaluate(f"JSON.parse(localStorage.getItem('dci-date-matrix:{H.REL}') || '{{}}')")
        day = lambda d: '-'.join(str(d[k]) for k in ('year', 'month', 'day') if d and d.get(k))
        cells = sorted((c['col'], day(pool[c['date']]['begin'])) for c in mx.get('cells', []) if c['date'] in pool)
        names = sorted(f"{d['name']}={day(d['begin'])}" for d in pool.values())
        pg.close()
        return cells, names, errs

    results = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            a = stage(ctx, ['S404', 'S405', 'D056'])  # ((3.338.0) D056 finds it by the sentence before, too)
            print('A)', a)
            results.append(('performance', '2023') not in a[0] and ('mix', '2023-6') in a[0] and any(n.startswith('Date ') and n.endswith('=2023') for n in a[1]) and not a[2])
            b1 = stage(ctx, ['S405'])
            print('B)', b1)
            results.append(('performance', '2023') not in b1[0] and not b1[2])
            c = stage(ctx, [])
            print('C)', c)
            results.append(('performance', '2023') in c[0] and ('composition', '2023') in c[0] and not any(n.startswith('Date ') for n in c[1]) and not c[2])
            b.close()
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            d = stage(ctx, [])
            print('D)', d)
            results.append(('performance', '2023') in d[0] and not d[2])
            b.close()
    finally:
        H.discogs_release = orig
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_fieldrec3210():
    """Credits Importer 3.210.0 (collected item Z-FIELDRECDATE, rule D039): the notes of Alio Die – "All music composed and recorded by" /
    "Stefano Musso in Spring 2023." / "Alio Die: Drones and loops, zither, rattles and bells, field recordings.".
    A) The row "field recordings" (field recordist) has the date 2023 as the instruments have.
    B) D039 off (as 3.209.0): it has none."""
    orig = H.discogs_release
    NOTES = ('All music composed and recorded by\r\n\r\nStefano Musso in Spring 2023.\r\n\r\nMixed at Lunae studio, Lunigiana, Italy, June 2023.\r\n\r\n'
             'Alio Die: Drones and loops, zither, rattles and bells, field recordings.\r\n\r\nArtwork by Hic Sunt Leones.\r\n')

    def rel():
        d = orig()
        d['notes'] = NOTES
        d['companies'] = []
        d['extraartists'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    main0 = H.MAIN
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    ROWS = """() => window.__S.rows.filter(r => /field|drones/i.test(String(r.raw || r.base || ''))).map(r => [String(r.raw || r.base), r.date ? ['', JSON.stringify(r.date)] : null])"""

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
        H.settle(pg, 1500)
        if pg.locator('[data-act=dm-apply]:not([disabled])').count():
            pg.click('[data-act=dm-apply]')
            H.settle(pg, 800)
        rows = pg.evaluate(ROWS)
        b.close()
        return rows, errs

    results = []
    H.discogs_release = rel
    try:
        with sync_playwright() as p:
            rows, errs = run(p)
            print('A)', rows, errs)
            fr = [r for r in rows if 'field' in r[0].lower()]
            results.append(bool(fr) and all(r[1] and '2023' in r[1][1] for r in rows) and not errs)
            rows, errs = run(p, off=['D039'])
            print('B)', rows, errs)
            fr = [r for r in rows if 'field' in r[0].lower()]
            results.append(bool(fr) and all(not r[1] or '2023' not in r[1][1] for r in fr) and not errs)
    finally:
        H.discogs_release = orig
        H.MAIN = main0
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_mastertypo3213():
    """Credits Importer 3.213.0 (collected item Z-MASTERDATETYPO, rule D040): the Discogs notes "Masterded by Grzegorz Piwkowski, Hi End
    Studio 2022, Warsaw" – the typo read as "mastered" (as the credits are, S050).
    A) The date 2022 in the column Mastering of the date matrix (until 3.212.0: in the pool only, without a group).
    B) D040 off: no date in the column Mastering."""
    orig = H.discogs_release

    def rel():
        d = orig()
        d['notes'] = 'Recorded March 1–3, 2001 at Abbey Road Studios.\nMasterded by Grzegorz Piwkowski, Hi End Studio 2022, Warsaw'
        return d
    main0 = H.MAIN
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    CELLS = """() => (window.__S.dm ? window.__S.dm.cells : []).filter(c => c.col === 'mastering').map(c => { const d = window.__S.datePool.find(x => x.id === c.date); return d && d.begin ? d.begin.year : null; })"""

    def run(p, off=()):
        H.RULES_OFF = list(off)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 1200)
        out = pg.evaluate(CELLS)
        b.close()
        return out, errs
    results = []
    H.discogs_release = rel
    try:
        with sync_playwright() as p:
            a, errs = run(p)
            print('A)', a, errs)
            results.append(a == [2022] and not errs)
            b2, errs2 = run(p, off=['D040'])
            print('B)', b2)
            results.append(2022 not in b2 and not errs2)
    finally:
        H.discogs_release = orig
        H.MAIN = main0
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_recdisamb3213():
    """Credits Importer 3.213.0 (collected item Z-RECDISAMB, rule S431): the recording of track 1 has the disambiguation "live,
    2008-05-21: Schaffhauser Jazzfestival 2008, Schaffhausen, Switzerland".
    A) MusicBrainz has no place and no date at the recording: the date 2008-05-21 in the pool ("Recording comment 1"), a message
       names the festival and "live".
    B) The recording has "recorded at" a place, dated 2008-05-21, and "live" on its work: nothing.
    C) S431 off: nothing."""
    orig_ws = H.ws_release
    main0 = H.MAIN
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    COMMENT = 'live, 2008‐05‐21: Schaffhauser Jazzfestival 2008, Schaffhausen, Switzerland'

    def ws_with(has):
        def ws(full=False):
            d = orig_ws(full)
            t = d['media'][0]['tracks'][0]
            t['recording']['disambiguation'] = COMMENT
            if has:
                rels = t['recording'].setdefault('relations', [])
                rels.append({'target-type': 'place', 'type': 'recorded at', 'begin': '2008-05-21', 'end': '2008-05-21',
                             'place': {'id': H.uid('abababab', 1), 'name': 'Schaffhausen Kammgarn'}})
                for r in rels:
                    if r.get('target-type') == 'work':
                        r['attributes'] = ['live']
            return d
        return ws
    OUT = """() => [window.__S.datePool.filter(d => /Recording comment/.test(d.name)).map(d => d.name + ' ' + [d.begin.year, d.begin.month, d.begin.day].join('-')),
      [...document.querySelectorAll('#dci-log li')].some(li => /Schaffhauser/.test(li.textContent))]"""

    def run(p, has=False, off=()):
        H.RULES_OFF = list(off)
        H.ws_release = ws_with(has)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 800)
        out = pg.evaluate(OUT)
        b.close()
        return out, errs
    results = []
    try:
        with sync_playwright() as p:
            a, errs = run(p)
            print('A)', a, errs)
            results.append(a == [['Recording comment 1 2008-5-21'], True] and not errs)
            b2, errs2 = run(p, has=True)
            print('B)', b2)
            results.append(b2 == [[], False] and not errs2)
            c, errs3 = run(p, off=['S431'])
            print('C)', c)
            results.append(c == [[], False] and not errs3)
    finally:
        H.ws_release = orig_ws
        H.MAIN = main0
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_dtnotes3223():
    """Credits Importer 3.223.0 (collected items Z-DT-*, Z-OTHERMEDIA; rules S507, S510, S513, S520, S521): Discogs notes of a release of 11 tracks –
    "Recorded and Mixed by Darek Mudge at The Shed Recordings Studio, Gamma Globulin and Serpent's Tongue Recorded and Mixed by George Bennett at
    Unicorn Planet." (one line), "Layout and Photo Collage by ZAc Anderson." (Discogs credits "Zac Anderson (3)"), "Sam Giles Gatefold Handmade CD sleeve
    and vinyl replica CDr.", "LTD TO 90 COPIES WORLDWIDE - 40 FOR EUROPE.", "Tracks 2-5 to 2-10: Recorded November 9, 1964 in Hilversum, The Netherlands"
    (MusicBrainz has one medium).
    A) George Bennett on 10–11, Darek Mudge on 1–9 (S507, in one line).
    B) Zac Anderson as Discogs writes him (S510); Sam Giles the design, credited "sleeve" (S513).
    C) Left out and listed: the edition (S520), the line for tracks of another medium (S521).
    D) Off (as 3.222.0): neither line listed."""
    notes = ("Recorded and Mixed by Darek Mudge at The Shed Recordings Studio, Gamma Globulin and Serpent's Tongue Recorded and Mixed by George Bennett at Unicorn Planet.\n"
             "Layout and Photo Collage by ZAc Anderson.\nSam Giles Gatefold Handmade CD sleeve and vinyl replica CDr.\nLTD TO 90 COPIES WORLDWIDE - 40 FOR EUROPE.\n"
             "Tracks 2-5 to 2-10: Recorded November 9, 1964 in Hilversum, The Netherlands")
    titles = ['Luminous Night', 'River Spites', 'Three', 'The Sentient', 'Five', 'Six', 'Seven', 'Eight', 'Strange Pleasures', 'Gamma Globulin', "Serpent's Tongue"]
    rec0, titles0, main0, dg0 = list(H.REC), list(H.TITLES), H.MAIN, H.discogs_release
    H.REC[:] = [H.uid('bbbbbbbb', i) for i in range(1, 12)]
    H.TITLES[:] = titles
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)

    def rel():
        d = dg0()
        d['tracklist'] = [{'position': str(i + 1), 'title': t, 'duration': '5:00', 'type_': 'track', 'extraartists': []} for i, t in enumerate(titles)]
        d['extraartists'] = [{'name': 'Zac Anderson (3)', 'anv': '', 'role': 'Guitar', 'tracks': '', 'id': 3950, 'join': ''}]
        d['notes'] = notes
        d['companies'] = []
        return d
    H.discogs_release = rel
    results = []

    def load(p, off=()):
        H.RULES_OFF = list(off)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        rows = pg.evaluate("window.__S.rows.filter(r => r.level !== 'skip').map(r => [(window.__S.artists.get(r.artistKey) || {}).name, r.raw, [...r.tracks].sort((a, b) => a - b).map(i => i + 1).join(','), r.roleCredit || ''])")
        ign = pg.evaluate("((window.__S.release || {}).ignored || []).map(x => [x.text, x.why])")
        b.close()
        return rows, ign, errs
    try:
        with sync_playwright() as p:
            rows, ign, errs = load(p)
            rr = lambda n: sorted((r[1], r[2]) for r in rows if r[0] == n)
            print('A)', rr('George Bennett'), rr('Darek Mudge'))
            results.append(rr('George Bennett') == [('Mixed By', '10,11'), ('Recorded By', '10,11')] and rr('Darek Mudge') == [('Mixed By', '1,2,3,4,5,6,7,8,9'), ('Recorded By', '1,2,3,4,5,6,7,8,9')])
            zac = sorted({r[0] for r in rows if 'zac' in r[0].lower()})
            sam = [(r[1], r[3]) for r in rows if r[0] == 'Sam Giles']
            print('B)', zac, sam)
            results.append(zac == ['Zac Anderson'] and sam in ([('Design', 'sleeve')], [('Design By', 'sleeve')]))
            print('C)', ign)
            results.append(['LTD TO 90 COPIES WORLDWIDE - 40 FOR EUROPE.', 'edition'] in ign
                           and ['Tracks 2-5 to 2-10: Recorded November 9, 1964 in Hilversum, The Netherlands', 'noTracks'] in ign and not errs)
            rows2, ign2, errs2 = load(p, off=['S520', 'S521'])
            print('D)', ign2)
            results.append(not any(w in ('edition', 'noTracks') for _, w in ign2) and not errs2)
    finally:
        H.REC[:], H.TITLES[:], H.MAIN, H.discogs_release = rec0, titles0, main0, dg0
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_liveat3254():
    """Credits Importer 3.254.0 (collected item Z-LIVEATTRACKS, S663): "live" from a line "Live at <place>".
    A) The notes of Discogs 31535431 (Albert Ayler), shortened: "1-1 to 1-2 recorded September 3rd, 1964" / "Live at Club Montmartre, Copenhagen,
       Denmark" / "1-3 to 2-1 recorded November 9, 1964 in Hilversum, The Netherlands" – tracks 1-1 and 1-2 live (the line above names them), 1-3 and
       2-1 not (until 3.253.0 none).
    B) A pasted text "Live at the Teatro dell’Opera di Roma, Roma, Italy; April 14, 1980. Very good FM broadcast." (no tracks named): the release.
    C) "Live In Mexico City is a Rammstein live album due for release on 20 November 2026." – a sentence: nothing.
    D) "tracks 1 and 2 from our Peel Session": a session series (S394) – tracks 1 and 2 live too.
    E) S663 switched off: A's notes give nothing."""
    import json
    H.MEDIA = [3, 1]
    POS = ['1-1', '1-2', '1-3', '2-1']
    NOTES = """1-1 to 1-2 recorded September 3rd, 1964
Live at Club Montmartre, Copenhagen, Denmark
1-3 to 2-1 recorded November 9, 1964 in Hilversum, The Netherlands"""
    orig, main0 = H.discogs_release, H.MAIN

    def rel():
        d = orig()
        d['notes'] = NOTES
        for t, pos in zip(d['tracklist'], POS):
            t['position'] = pos
        d['companies'] = [c for c in d['companies'] if c['entity_type_name'] != 'Recorded At']
        return d

    H.discogs_release = rel
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    LIVE = "JSON.stringify({ release: window.__S.liveAuto.release || '', tracks: [...window.__S.liveAuto.tracks].sort((a, b) => a[0] - b[0]), line: window.__S.liveAuto.liveAtLine || '', session: window.__S.liveAuto.sessionName || '' })"
    results = []

    def load(p, text=None, off=()):
        H.RULES_OFF = list(off)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        if text is not None:
            H.src_menu(pg, 'text-open')
            pg.fill('[data-f=text-src]', text)
            pg.click('[data-act=text-load]')
            for _ in range(20):
                H.settle(pg, 500)
                if pg.evaluate("!!document.querySelector('[data-mact=all]')"):
                    pg.click('[data-mact=all]'); H.settle(pg, 200); pg.click('[data-mact=ok]'); break
                if pg.evaluate("[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete|Text read/.test(li.textContent)).length >= 2"):
                    break
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete|Text read/.test(li.textContent)).length >= 2", 60)
        H.settle(pg, 1500)
        live = json.loads(pg.evaluate(LIVE))
        ctx.close()
        H.RULES_OFF = []
        return live, errs

    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            a, errs = load(p)
            print('A)', a)
            results.append(a['release'] == '' and a['tracks'] == [[0, 'liveAt'], [1, 'liveAt']] and a['line'].startswith('Live at Club Montmartre') and not errs)
            bb, errs = load(p, 'Live at the Teatro dell’Opera di Roma, Roma, Italy; April 14, 1980. Very good FM broadcast.\nBarry Guy – double bass')
            print('B)', bb)
            results.append(bb['release'] == 'liveAtAll' and bb['line'].startswith('Live at the Teatro') and not errs)
            c, errs = load(p, 'Live In Mexico City is a Rammstein live album due for release on 20 November 2026.\nJane Roe – guitar')
            print('C)', c)
            results.append(c['release'] == '' and not any(t[1] == 'liveAt' for t in c['tracks']) and not errs)
            d, errs = load(p, 'tracks 1 and 2 from our Peel Session\nJane Roe – guitar')
            print('D)', d)
            results.append([0, 'session'] in d['tracks'] and [1, 'session'] in d['tracks'] and d['session'] == 'Peel Sessions' and not errs)
            e, errs = load(p, off=['S663'])
            print('E)', e)
            results.append(not any(t[1] == 'liveAt' for t in e['tracks']) and e['release'] == '' and not errs)
            b.close()
    finally:
        H.discogs_release, H.MAIN = orig, main0
        H.MEDIA = None
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


IDIOM_TITLES = ['Idiom I', 'Idiom II', 'Idiom III', 'Idiom IV', 'Idiom V', 'Idiom VI – Part 1', 'Idiom VI – Part 2', 'Idiom VI – Part 3', 'Idiom VI – Part 4',
                'Idiom VI – Part 5', 'Idiom VI – Part 6', 'Idiom VI – Part 7']
IDIOM_NOTES = ('Simple Trio recorded March 31, 2019 at Firehouse 12, New Haven, CT\n'
               'Large Ensemble recorded December 18 and 19, 2019 at The Bunker Studio, Brooklyn, NY')


def idiom_release(orig, notes=IDIOM_NOTES, track_artists=True):
    """The Discogs release "Idiom" of Anna Webber (2 CDs, 5 + 7 tracks) as the test needs it: the track artists "Simple Trio*" (1-1 – 1-5) and
    "Large Ensemble*" (2-1 – 2-7, below the heading "Idiom VI"), the dates and places in the notes, the credits with and without tracks."""
    ex = lambda name, role, i, tracks='': {'name': name, 'anv': '', 'role': role, 'tracks': tracks, 'id': i, 'join': ''}  # noqa: E731

    def rel():
        d = orig()
        d['notes'] = notes
        d['artists'] = [{'name': 'Anna Webber', 'id': 3800, 'anv': '', 'role': '', 'join': ''}]
        d['companies'] = [{'name': 'Firehouse 12', 'entity_type_name': 'Recorded At', 'id': 1810, 'catno': ''},
                          {'name': 'The Bunker Studio', 'entity_type_name': 'Recorded At', 'id': 1811, 'catno': ''}]
        d['extraartists'] = [ex('Anna Webber', 'Tenor Saxophone, Flute, Bass Flute', 3800), ex('Matt Mitchell', 'Piano', 3801, '1-1 to 1-5'),
                             ex('John Hollenbeck', 'Drums', 3802, '1-1 to 1-5'), ex('Eric Wubbels', 'Conductor', 3803, '2-1 to 2-7'),
                             ex('Satoshi Takeishi', 'Drums', 3804, '2-1 to 2-7'), ex('Nick Dunston', 'Bass', 3805, '2-1 to 2-7'),
                             ex('Aaron Nevezie', 'Recorded By', 3806, '2-1 to 2-7')]
        tl = []
        for i, t in enumerate(IDIOM_TITLES):
            if i == 5:
                tl.append({'position': '', 'title': 'Idiom VI', 'type_': 'heading', 'duration': ''})
            grp = ("Anna Webber's Simple Trio", 'Simple Trio', 3810) if i < 5 else ("Anna Webber's Large Ensemble", 'Large Ensemble', 3811)
            tl.append({'position': f'1-{i + 1}' if i < 5 else f'2-{i - 4}', 'title': t, 'type_': 'track', 'duration': '6:00', 'extraartists': [],
                       **({'artists': [{'name': grp[0], 'anv': grp[1], 'id': grp[2], 'role': '', 'join': '', 'tracks': ''}]} if track_artists else {})})
        d['tracklist'] = tl
        return d
    return rel


def case_groupdates3303():
    """Credits Importer 3.303.0 (collected item F-GROUPDATES; rule S778; S053, S459, D035, D036): the subject of a sentence of dates and places
    resolved against what the release knows of its tracks. Discogs "Idiom" (Anna Webber, 2 CDs): 1-1 – 1-5 by "Simple Trio*", 2-1 – 2-7 by
    "Large Ensemble*" below the heading "Idiom VI"; the notes "Simple Trio recorded March 31, 2019 at Firehouse 12, New Haven, CT" / "Large
    Ensemble recorded December 18 and 19, 2019 at The Bunker Studio, Brooklyn, NY".
    A) The column Performance of the date matrix: 2019-03-31 on the tracks of medium 1, 2019-12 on those of medium 2, the days 18 and 19 with
       "Release level" (D035, D036) – until 3.302.0 both dates on every track.
    B) Firehouse 12 recorded at on 1-1 – 1-5, The Bunker Studio on 2-1 – 2-7 (until 3.302.0 both on all 12); the people on their tracks as before.
    C) Without Discogs's track artists, MusicBrainz's artist credits of the tracks ("Simple Trio", "Large Ensemble"): the same.
    D) Titles as the subject: "“Idiom II” recorded March 31, 2019 at Firehouse 12 …" (a title in quotes) and "Idiom VI recorded December 18 and
       19, 2019 at The Bunker Studio …" (the heading above 2-1 – 2-7, the start of their titles): Firehouse 12 on 1-2, The Bunker Studio on 2-1 – 2-7.
    E) A pasted text (every free text alike): "Simple Trio recorded March 31, 2019 at Firehouse 12, New Haven, CT" – Firehouse 12 on 1-1 – 1-5.
    F) S778 off: as until 3.302.0."""
    orig = H.discogs_release
    media0, rec0, titles0 = H.MEDIA, list(H.REC), list(H.TITLES)
    artists0 = dict(H.ARTISTS)
    tac0 = dict(H.TRACK_AC)
    for i, n in ((3800, 'Anna Webber'), (3801, 'Matt Mitchell'), (3802, 'John Hollenbeck'), (3803, 'Eric Wubbels'), (3804, 'Satoshi Takeishi'), (3805, 'Nick Dunston'), (3806, 'Aaron Nevezie')):
        H.ARTISTS[i] = (H.uid('dddddddd', i), n)
    H.MEDIA = [5, 7]
    H.REC[:] = [H.uid('bbbbbbbb', i) for i in range(1, 13)]
    H.TITLES[:] = IDIOM_TITLES
    PLACES = """Object.fromEntries([...window.__S.artists.values()].filter(a => /Firehouse|Bunker/.test(a.name)).map(a => [a.name, window.__S.rows.filter(r => r.artistKey === a.key && r.level !== 'skip').map(r => [...r.tracks].sort((x, y) => x - y).map(i => i + 1).join(','))]))"""
    PEOPLE = """Object.fromEntries(['John Hollenbeck', 'Eric Wubbels'].map(n => [n, window.__S.rows.filter(r => (window.__S.artists.get(r.artistKey) || {}).name === n && r.level !== 'skip').map(r => [...r.tracks].sort((x, y) => x - y).map(i => i + 1).join(','))]))"""

    def run(p, off=(), notes=IDIOM_NOTES, track_artists=True, text=''):
        H.discogs_release = idiom_release(orig, notes=notes, track_artists=track_artists)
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
        if text:
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            H.src_menu(pg, 'text-open')
            pg.fill('[data-f=text-src]', text)
            pg.click('[data-act=text-load]')
            H.answer_media(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 60)
        H.settle(pg, 1500)
        pool = {d['id']: d for d in pg.evaluate(f"JSON.parse(localStorage.getItem('dci-date-pool:{H.REL}') || '[]')")}
        tgs = {g['id']: g for g in pg.evaluate(f"JSON.parse(localStorage.getItem('dci-track-pool:{H.REL}') || '[]')")}
        mx = pg.evaluate(f"JSON.parse(localStorage.getItem('dci-date-matrix:{H.REL}') || '{{}}')")
        day = lambda d: '-'.join(str(d[k]) for k in ('year', 'month', 'day') if d.get(k))  # noqa: E731
        cells = sorted(((day(pool[c['date']]['begin']) + ('..' + day(pool[c['date']]['end']) if day(pool[c['date']]['end']) != day(pool[c['date']]['begin']) else ''),
                        bool(c.get('rel')), [tgs[t]['tracks'] for t in c['tgs']]) for c in mx.get('cells', []) if c['col'] == 'performance'), key=str)
        out = {'cells': cells, 'places': pg.evaluate(PLACES), 'people': pg.evaluate(PEOPLE), 'errs': errs}
        b.close()
        return out

    results = []
    main0 = H.MAIN
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    M1, M2 = '1,2,3,4,5', '6,7,8,9,10,11,12'
    ALL = f'{M1},{M2}'
    try:
        with sync_playwright() as p:
            a = run(p)
            print('A)', a['cells'])
            print('B)', a['places'], a['people'], a['errs'])
            results.append(a['cells'] == sorted([('2019-3-31', False, [[0, 1, 2, 3, 4]]), ('2019-12', False, [[5, 6, 7, 8, 9, 10, 11]]), ('2019-12-18', True, []), ('2019-12-19', True, [])], key=str))
            results.append(a['places'] == {'Firehouse 12': [M1], 'The Bunker Studio': [M2]} and a['people'] == {'John Hollenbeck': [M1], 'Eric Wubbels': [M2]} and not a['errs'])
            for i in range(12):
                H.TRACK_AC[i] = [(H.uid('eeeeeeee', 1 if i < 5 else 2), 'Simple Trio' if i < 5 else 'Large Ensemble')]
            c = run(p, track_artists=False)
            H.TRACK_AC.clear()
            H.TRACK_AC.update(tac0)
            print('C)', c['cells'], c['places'], c['errs'])
            results.append(c['cells'] == a['cells'] and c['places'] == a['places'] and not c['errs'])
            d = run(p, track_artists=False, notes='“Idiom II” recorded March 31, 2019 at Firehouse 12, New Haven, CT\nIdiom VI recorded December 18 and 19, 2019 at The Bunker Studio, Brooklyn, NY')
            print('D)', d['cells'], d['places'], d['errs'])
            results.append(d['places'] == {'Firehouse 12': ['2'], 'The Bunker Studio': [M2]} and ('2019-3-31', False, [[1]]) in d['cells'] and not d['errs'])
            for i in range(12):
                H.TRACK_AC[i] = [(H.uid('eeeeeeee', 1 if i < 5 else 2), 'Simple Trio' if i < 5 else 'Large Ensemble')]
            e = run(p, track_artists=False, notes='', text='Simple Trio recorded March 31, 2019 at Firehouse 12, New Haven, CT')
            H.TRACK_AC.clear()
            H.TRACK_AC.update(tac0)
            print('E)', e['places'], e['errs'])
            results.append(e['places'].get('Firehouse 12') in ([M1], [M1, M1]) and not e['errs'])
            f = run(p, off=['S778'])
            print('F)', f['cells'], f['places'], f['errs'])
            results.append(f['places'] == {'Firehouse 12': [ALL], 'The Bunker Studio': [ALL]} and not any(x[2] for x in f['cells']) and not f['errs'])
    finally:
        H.discogs_release = orig
        H.MEDIA = media0
        H.REC[:] = rec0
        H.TITLES[:] = titles0
        H.MAIN = main0
        H.ARTISTS.clear()
        H.ARTISTS.update(artists0)
        H.TRACK_AC.clear()
        H.TRACK_AC.update(tac0)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_recdays3303():
    """Credits Importer 3.303.0 (collected item F-RECDAYS; rules S779, S780 – ticks of the quick switch D035, off by default; S778): Discogs
    "Idiom" (as groupdates3303) – the recordings of 2-1 – 2-7 get 2019-12 of "December 18 and 19, 2019"; the date matrix applied.
    A) Off (the default): nothing more on the release level, as until 3.302.0.
    B) "only place" (S779): The Bunker Studio on the release level too, 2019-12-18 and 2019-12-19 (its recordings keep 2019-12); Firehouse 12
       (a single day) not; the people not.
    C) "performance" (S780): also Eric Wubbels (conductor), Satoshi Takeishi, Nick Dunston, Aaron Nevezie and Anna Webber's instruments of
       2-1 – 2-7, each day a row; John Hollenbeck (only 2019-03-31) not. Applied again: no row twice.
    D) The quick switch "Days → release level": the ticks "only place" and "performance" below it, both off; "performance" ticked unticks "only
       place".
    E) D035 off: nothing on the release level even with "performance"."""
    orig = H.discogs_release
    media0, rec0, titles0 = H.MEDIA, list(H.REC), list(H.TITLES)
    artists0 = dict(H.ARTISTS)
    for i, n in ((3800, 'Anna Webber'), (3801, 'Matt Mitchell'), (3802, 'John Hollenbeck'), (3803, 'Eric Wubbels'), (3804, 'Satoshi Takeishi'), (3805, 'Nick Dunston'), (3806, 'Aaron Nevezie')):
        H.ARTISTS[i] = (H.uid('dddddddd', i), n)
    H.MEDIA = [5, 7]
    H.REC[:] = [H.uid('bbbbbbbb', i) for i in range(1, 13)]
    H.TITLES[:] = IDIOM_TITLES
    H.discogs_release = idiom_release(orig)
    # (the release level as MusicBrainz has it: place – release "recorded at", artist – release conductor, instrument, recording)
    import copy
    lts0, linked0 = copy.deepcopy(H.LTS), copy.deepcopy({k: H.LINKED.get(k) for k in ('link_type', 'link_attribute_type')})
    H.lt(151, H.uid('1aaa0000', 151), 'conductor', 'artist', 'recording', (1,))
    H.lt(46, H.uid('1aaa0000', 46), 'conductor', 'artist', 'release', (1,))
    H.lt(44, H.uid('1aaa0000', 44), 'instrument', 'artist', 'release', (14, 1, 194, 596))
    H.lt(36, H.uid('1aaa0000', 36), 'recording', 'artist', 'release', (1, 526))
    H.lt(695, H.uid('1aaa0000', 695), 'recorded at', 'place', 'release', ())
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    main0 = H.MAIN
    H.MAIN = (H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
              .replace('  function applyMatrix() {', '  window.__applyMatrix = () => applyMatrix();\n  function applyMatrix() {', 1))
    REL = """(() => { const S = window.__S; const d = (r) => r.date ? [r.date.by, r.date.bm, r.date.bd].filter(Boolean).join('-') : '';
      return S.rows.filter(r => r.level === 'release').map(r => [(S.artists.get(r.artistKey) || {}).name, (r.types || []).join('/'), d(r)]).sort(); })()"""
    BUNKER = """window.__S.rows.filter(r => (window.__S.artists.get(r.artistKey) || {}).name === 'The Bunker Studio' && r.level !== 'skip').map(r => [r.level, r.date ? [r.date.by, r.date.bm, r.date.bd].filter(Boolean).join('-') : ''])"""

    def run(p, off=(), act=None):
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
        out = {'errs': errs}
        if act:
            out['act'] = act(pg)
        else:
            pg.evaluate("window.__applyMatrix()")
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            out['rel'] = pg.evaluate(REL)
            out['bunker'] = pg.evaluate(BUNKER)
            pg.evaluate("window.__applyMatrix()")
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            out['rel2'] = pg.evaluate(REL)
        b.close()
        return out

    def ticks(pg):
        pg.evaluate("document.querySelector('.dci-head [data-act=rules]').click()")
        H.settle(pg, 400)
        T = """(() => { const w = document.querySelector('[data-qs-toggle=D035]').closest('.dci-qbtn-wrap');
          return [...w.querySelectorAll('[data-rule-on]')].map(x => [x.dataset.ruleOn, x.nextElementSibling.textContent.trim(), x.checked]); })()"""
        t0 = pg.evaluate(T)
        pg.evaluate("document.querySelector('.dci-qbtn-wrap [data-rule-on=S779]').click()")
        H.settle(pg, 300)
        t1 = pg.evaluate(T)
        pg.evaluate("document.querySelector('.dci-qbtn-wrap [data-rule-on=S780]').click()")
        H.settle(pg, 300)
        t2 = pg.evaluate(T)
        return [t0, t1, t2]
    results = []
    try:
        with sync_playwright() as p:
            a = run(p)
            print('A)', a['rel'], a['bunker'], a['errs'])
            results.append(not any(x[0] == 'The Bunker Studio' for x in a['rel']) and a['bunker'] == [['recording', '2019-12']] and not a['errs'])
            b = run(p, off=['+S779'])
            print('B)', b['rel'], b['bunker'], b['errs'])
            results.append(sorted(b['bunker']) == [['recording', '2019-12'], ['release', '2019-12-18'], ['release', '2019-12-19']]
                           and [x for x in b['rel'] if x[0] in ('Firehouse 12', 'Eric Wubbels', 'John Hollenbeck')] == [] and b['rel2'] == b['rel'] and not b['errs'])
            c = run(p, off=['+S780'])
            names = lambda o: sorted({x[0] for x in o['rel'] if x[2] in ('2019-12-18', '2019-12-19')})  # noqa: E731
            print('C)', c['rel'], c['errs'])
            results.append(names(c) == ['Aaron Nevezie', 'Anna Webber', 'Eric Wubbels', 'Nick Dunston', 'Satoshi Takeishi', 'The Bunker Studio']
                           and [x[2] for x in c['rel'] if x[0] == 'Eric Wubbels'] == ['2019-12-18', '2019-12-19'] and sorted({x[2] for x in c['rel'] if x[0] == 'Anna Webber'}) == ['2019-12-18', '2019-12-19']
                           and not any(x[0] in ('John Hollenbeck', 'Firehouse 12') for x in c['rel']) and c['rel2'] == c['rel'] and not c['errs'])
            d = run(p, act=ticks)
            print('D)', d['act'], d['errs'])
            t0, t1, t2 = d['act']
            results.append(t0[:3] == [['S319', 'date groups', True], ['S779', 'only place', False], ['S780', 'performance', False]]
                           and t1[1][2] and not t1[2][2] and not t2[1][2] and t2[2][2] and not d['errs'])
            e = run(p, off=['+S780', 'D035'])
            print('E)', e['rel'], e['errs'])
            results.append(not any(x[2] in ('2019-12-18', '2019-12-19') for x in e['rel']) and not e['errs'])
    finally:
        H.discogs_release = orig
        H.MEDIA = media0
        H.REC[:] = rec0
        H.TITLES[:] = titles0
        H.MAIN = main0
        H.ARTISTS.clear()
        H.ARTISTS.update(artists0)
        H.LTS.clear()
        H.LTS.update(lts0)
        H.LINKED.update(linked0)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_instsgroupdays3307():
    """Credits Importer 3.307.0 (collected item F-INSTSGROUPDAYS; rule S794; S319, S339, D035): Discogs "Idiom" (as groupdates3303) – Anna
    Webber "Tenor Saxophone, Flute, Bass Flute" without tracks, "⑃ on the release level + instrument family on the tracks".
    A) The switch at the import (S339), "Apply" after it: on the release each instrument on 2019-03-31, 2019-12-18 and 2019-12-19 (not a
       period); on the recordings the family twice – tracks 1-1 – 1-5 2019-03-31, 2-1 – 2-7 2019-12.
    B) "Apply" first, the switch clicked after it: the same; "Apply" again: the same, nothing twice.
    C) "Days → release level" (D035) off: on the release 2019-03-31 and 2019-12 – in both orders.
    D) "date groups" (S319) off, "Apply" first: on the release 2019-12-18 and 2019-12-19 only, each instrument once a day (no rows twice).
    E) "performance" (S780) ticked: Anna Webber as in A.
    F) S794 off: as until 3.306.0 – the switch first: no 2019-03-31."""
    orig = H.discogs_release
    media0, rec0, titles0 = H.MEDIA, list(H.REC), list(H.TITLES)
    artists0 = dict(H.ARTISTS)
    for i, n in ((3800, 'Anna Webber'), (3801, 'Matt Mitchell'), (3802, 'John Hollenbeck'), (3803, 'Eric Wubbels'), (3804, 'Satoshi Takeishi'), (3805, 'Nick Dunston'), (3806, 'Aaron Nevezie')):
        H.ARTISTS[i] = (H.uid('dddddddd', i), n)
    H.MEDIA = [5, 7]
    H.REC[:] = [H.uid('bbbbbbbb', i) for i in range(1, 13)]
    H.TITLES[:] = IDIOM_TITLES
    H.discogs_release = idiom_release(orig)
    import copy
    lts0, linked0 = copy.deepcopy(H.LTS), copy.deepcopy({k: H.LINKED.get(k) for k in ('link_type', 'link_attribute_type')})
    H.lt(151, H.uid('1aaa0000', 151), 'conductor', 'artist', 'recording', (1,))
    H.lt(46, H.uid('1aaa0000', 46), 'conductor', 'artist', 'release', (1,))
    H.lt(44, H.uid('1aaa0000', 44), 'instrument', 'artist', 'release', (14, 1, 194, 596))
    H.lt(36, H.uid('1aaa0000', 36), 'recording', 'artist', 'release', (1, 526))
    H.lt(695, H.uid('1aaa0000', 695), 'recorded at', 'place', 'release', ())
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    for k, n in enumerate(['tenor saxophone', 'flute', 'bass flute', 'woodwind']):
        H.attr(9750 + k, n, 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    main0 = H.MAIN
    H.MAIN = (H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
              .replace('  function applyMatrix() {', '  window.__applyMatrix = () => applyMatrix();\n  function applyMatrix() {', 1)
              .replace('  function instsSet(a, mode0, auto = false) {', '  window.__instsSet = (n, m) => instsSet([...window.__S.artists.values()].find((a) => a.name === n), m);\n  function instsSet(a, mode0, auto = false) {', 1))  # ([3.311.0] mode0)
    AW = """(() => { const S = window.__S; const f = (p) => p && p.year ? [p.year, p.month, p.day].filter(Boolean).join('-') : '';
      const d = (r) => !r.date ? '' : f({ year: r.date.by, month: r.date.bm, day: r.date.bd }) + (r.date.ey && (r.date.ey !== r.date.by || r.date.em !== r.date.bm || r.date.ed !== r.date.bd) ? '/' + f({ year: r.date.ey, month: r.date.em, day: r.date.ed }) : '');
      return S.rows.filter(r => (S.artists.get(r.artistKey) || {}).name === 'Anna Webber' && r.level !== 'skip' && (r.instsPrev || r.instsCopy || r.instsAuto || r.level === 'release'))
        .map(r => [r.level, r.instsAuto ? 'family' : String(r.base || '').toLowerCase(), d(r), r.level === 'recording' ? (r.tracks || new Set()).size : 0]).sort(); })()"""

    def run(p, off=(), click=False, again=False):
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
        pg.evaluate("window.__applyMatrix()")
        H.wait_still(pg, "document.body.innerHTML", 10, 300)
        if click:
            pg.evaluate("window.__instsSet('Anna Webber', 'release')")
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            pg.evaluate("window.__applyMatrix()")
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
        out = {'rows': pg.evaluate(AW), 'errs': errs}
        if again:
            pg.evaluate("window.__applyMatrix()")
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            out['rows2'] = pg.evaluate(AW)
        b.close()
        return out
    INSTS = ['bass flute', 'flute', 'tenor saxophone']
    rel = lambda o: sorted((r[1], r[2]) for r in o['rows'] if r[0] == 'release')  # noqa: E731
    want = lambda days: sorted((i, d) for i in INSTS for d in days)  # noqa: E731
    fam = lambda o: sorted((r[2], r[3]) for r in o['rows'] if r[0] == 'recording' and r[1] == 'family')  # noqa: E731
    results = []
    try:
        with sync_playwright() as p:
            a = run(p, off=['+S339'])
            print('A)', a['rows'], a['errs'])
            results.append(rel(a) == want(['2019-03-31', '2019-12-18', '2019-12-19']) and fam(a) == [('2019-03-31', 5), ('2019-12', 7)]
                           and not any(r[0] == 'recording' and r[1] != 'family' for r in a['rows']) and not a['errs'])
            b = run(p, click=True, again=True)
            print('B)', b['rows'], b['rows2'] == b['rows'], b['errs'])
            results.append(rel(b) == want(['2019-03-31', '2019-12-18', '2019-12-19']) and fam(b) == [('2019-03-31', 5), ('2019-12', 7)] and b['rows2'] == b['rows'] and not b['errs'])
            c1 = run(p, off=['+S339', 'D035'])
            c2 = run(p, off=['D035'], click=True)
            print('C)', rel(c1), rel(c2))
            results.append(rel(c1) == want(['2019-03-31', '2019-12']) and rel(c2) == want(['2019-03-31', '2019-12']) and not c1['errs'] and not c2['errs'])
            d = run(p, off=['S319'], click=True)
            print('D)', rel(d), d['errs'])
            results.append(rel(d) == want(['2019-12-18', '2019-12-19']) and not d['errs'])
            e = run(p, off=['+S339', '+S780'])
            print('E)', rel(e), fam(e))
            results.append(rel(e) == want(['2019-03-31', '2019-12-18', '2019-12-19']) and fam(e) == [('2019-03-31', 5), ('2019-12', 7)] and not e['errs'])
            f = run(p, off=['+S339', 'S794'])
            print('F)', rel(f))
            results.append(not any(x[1] == '2019-03-31' for x in rel(f)) and any(x[1] == '2019-12-18' for x in rel(f)) and not f['errs'])
    finally:
        H.discogs_release = orig
        H.MEDIA = media0
        H.REC[:] = rec0
        H.TITLES[:] = titles0
        H.MAIN = main0
        H.ARTISTS.clear()
        H.ARTISTS.update(artists0)
        H.LTS.clear()
        H.LTS.update(lts0)
        H.LINKED.update(linked0)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_casio3310():
    """Credits Importer 3.310.0 (collected items F-JOINDATES, F-YEARPAIR, F-YEARSRELEASE; rules D045 – D047, S825, S826; decided 2026-12-08): Discogs
    notes "Composed, recorded, mixed and produced in 2025 & 2026 by Dave Schmidt." (after Sula Bassana "Casio Royale"); the date matrix applied.
    A) The defaults (D045 on with 0, D035 on): the pool has 2025, 2026, the period 2025 – 2026 and a chip of both years (each column); no recording
       and no work gets a date (the years have nothing in common), the release level gets them – no row there by default.
    B) The tick "other roles" (S826): mix, producer and composer on the release level too, 2025 and 2026 (a row each); recordings and works
       still none.
    C) The rules before 3.310.0 (D045, D046, S825 off): every row twice, 2025 and 2026 (as until 3.309.0).
    D) "Mixed 2018 – 2019." (a period): the mix on the recordings without a date (until 3.309.0 the period there); with S826 the period on
       the release level. "Recorded 1964." – a year of every track – stays on the recordings.
    E) Node: findDates – "June 16, 17 and 19, 2018" three days (D045, 0), "September and October 2026" two months (D045) – a period with
       D045 off (D007); "2019, 2020, 2021 & 2022" four years, with the number 3 a period 2019 – 2022; "recorded 2025-2026" a period (D047),
       "ISBN 2025-2026" nothing; "between 2025 and 2026", "1997/98", "27–29 June 2018" periods.
    F) The quick switch "Listed dates → periods": its number field (0), changed to 3 – stored as a setting (dci-join-dates-n)."""
    import subprocess
    orig = H.discogs_release
    notes = {'t': 'Composed, recorded, mixed and produced in 2025 & 2026 by Dave Schmidt.'}

    def rel():
        d = orig()
        d['notes'] = notes['t']
        d['extraartists'] = [{'name': 'Dave Schmidt', 'anv': '', 'role': r, 'tracks': '', 'id': 5001, 'join': ''} for r in ('Bass', 'Guitar', 'Mixed By', 'Producer', 'Composed By')]
        return d
    import copy
    lts0, linked0 = copy.deepcopy(H.LTS), copy.deepcopy({k: H.LINKED.get(k) for k in ('link_type', 'link_attribute_type')})
    artists0 = dict(H.ARTISTS)
    H.discogs_release = rel
    H.ARTISTS[5001] = (H.uid('dddddddd', 5001), 'Dave Schmidt')
    H.lt(44, H.uid('1aaa0000', 44), 'instrument', 'artist', 'release', (14, 1, 194, 596))
    H.lt(26, H.uid('1aaa0000', 26), 'mix', 'artist', 'release', (1, 526))
    H.lt(30, H.uid('1aaa0000', 30), 'producer', 'artist', 'release', (1, 526))
    H.lt(55, H.uid('1aaa0000', 55), 'composer', 'artist', 'release', (1,))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    main0 = H.MAIN
    H.MAIN = (H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1).replace('  function applyMatrix() {', '  window.__applyMatrix = () => applyMatrix();\n  function applyMatrix() {', 1))
    ROWS = """(() => { const S = window.__S; const d = (r) => r.date ? [r.date.by, r.date.bm, r.date.bd].filter(Boolean).join('-') + (r.date.ey && r.date.ey !== r.date.by ? '..' + r.date.ey : '') : '';
      return S.rows.filter(r => r.level !== 'skip' && (S.artists.get(r.artistKey) || {}).name === 'Dave Schmidt').map(r => [r.raw, r.level, d(r)]); })()"""
    POOL = "window.__S.datePool.filter(d => /^Mix/.test(d.name)).map(d => [d.begin ? d.begin.year : '', d.end ? d.end.year : '', (d.days || []).length])"

    def run(p, off=(), join=None, act=None):
        H.RULES_OFF, H.JOIN_DATES = list(off), join
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            pg, errs = H.open_mb_edit(H.new_context(b), companion=False)
        finally:
            H.RULES_OFF, H.JOIN_DATES = [], False
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        out = {'pool': pg.evaluate(POOL)}
        if act:
            out['act'] = act(pg)
        pg.evaluate("window.__applyMatrix()")
        H.wait_still(pg, "document.body.innerHTML", 10, 300)
        out['rows'] = pg.evaluate(ROWS)
        out['errs'] = errs
        b.close()
        return out

    def num(pg):
        pg.evaluate("document.querySelector('.dci-head [data-act=rules]').click()")
        H.settle(pg, 400)
        f = pg.locator('[data-qs-num=D045]')
        v0 = f.input_value() if f.count() else None
        if f.count():
            f.fill('3')
            f.dispatch_event('change')
            H.settle(pg, 400)
        return [v0, pg.evaluate("localStorage.getItem('dci-join-dates-n')"), pg.evaluate("[...document.querySelectorAll('[data-qs-toggle=D045]')].map(b => b.getAttribute('aria-pressed'))")]
    results = []
    try:
        with sync_playwright() as p:
            a = run(p, act=num)
            print('A)', a['pool'], a['rows'], a['errs'], '\nF)', a['act'])
            results.append(sorted(map(str, a['pool'])) == sorted(map(str, [[2025, 2025, 0], [2026, 2026, 0], [2025, 2026, 0], ['', '', 2]])) and all(r[2] == '' for r in a['rows'])
                           and not any(r[1] == 'release' for r in a['rows']) and not a['errs'])
            results.append(a['act'] == ['0', '3', ['true']])
            b = run(p, off=['+S826'])
            print('B)', b['rows'], b['errs'])
            rel = sorted(tuple(r) for r in b['rows'] if r[1] == 'release')
            results.append(rel == sorted([('Composed By', 'release', '2025'), ('Composed By', 'release', '2026'), ('Mixed By', 'release', '2025'), ('Mixed By', 'release', '2026'),
                                          ('Producer', 'release', '2025'), ('Producer', 'release', '2026')]) and all(r[2] == '' for r in b['rows'] if r[1] != 'release') and not b['errs'])
            c = run(p, off=['D045', 'D046', 'S825'], join=False)
            print('C)', c['rows'])
            results.append(sorted(r[2] for r in c['rows'] if r[0] == 'Mixed By') == ['2025', '2026'] and sorted(r[2] for r in c['rows'] if r[0] == 'Bass') == ['2025', '2026'])
            notes['t'] = 'Mixed 2018 – 2019.\nRecorded 1964.'
            d = run(p)
            d2 = run(p, off=['+S826'])
            print('D)', d['rows'], '| S826:', d2['rows'])
            results.append(['Mixed By', 'recording', ''] in d['rows'] and ['Bass', 'recording', '1964'] in d['rows'] and ['Mixed By', 'release', '2018..2019'] in d2['rows']
                           and ['Mixed By', 'recording', ''] in d2['rows'] and not d['errs'] and not d2['errs'])
    finally:
        H.discogs_release = orig
        H.MAIN = main0
        H.LTS.clear()
        H.LTS.update(lts0)
        H.LINKED.update(linked0)
        H.ARTISTS.clear()
        H.ARTISTS.update(artists0)
    node = r"""
const [off, n] = [JSON.parse(process.argv[2]), process.argv[3]];
global.localStorage = { getItem: (k) => (k === 'dci-rules-off' ? JSON.stringify(off) : k === 'dci-join-dates-n' ? n : null), setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const f = (v) => (v ? [v.begin && [v.begin.year, v.begin.month, v.begin.day].filter(Boolean).join('-'), v.end && [v.end.year, v.end.month, v.end.day].filter(Boolean).join('-')].filter(Boolean).join('..') : '');
console.log(JSON.stringify(JSON.parse(process.argv[4]).map((t) => m.findDates(t, {}).map((x) => [x.rule, x.multi ? x.multi.map(f) : f(x.value)]))));
"""
    texts = ['Recorded June 16, 17 and 19, 2018.', 'Recorded September and October 2026.', 'Recorded 2019, 2020, 2021 & 2022.', 'Recorded 2025-2026.', 'Catalogue ISBN 2025-2026.',
             'Recorded between 2025 and 2026.', 'Recorded 1997/98.', 'Recorded 27–29 June 2018.']
    def nd(off, n):
        js = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(off), n, json.dumps(texts)], capture_output=True, text=True)
        return json.loads(js.stdout) if not js.returncode else None
    e0, e3, eo, e55 = nd([], '0'), nd([], '3'), nd(['D045'], '0'), nd(['D055'], '0')
    print('E)', e0, '\n  3:', e3, '\n  aus:', eo, '\n  D055 aus:', e55)
    results.append(bool(e0 and e3 and eo) and e0[0] == [['D013', ['2018-6-16..2018-6-16', '2018-6-17..2018-6-17', '2018-6-19..2018-6-19']]]
                   and e0[1] == [['D055', ['2026-9..2026-9', '2026-10..2026-10']]] and eo[1] == [['D055', '2026-9..2026-10']]
                   and bool(e55) and e55[1] == [['D007', ['2026-9..2026-9', '2026-10..2026-10']]]
                   and len(e0[2][0][1]) == 4 and e3[2] == [['D046', '2019..2022']] and e0[3] == [['D047', '2025..2026']] and e0[4] == []
                   and e0[5] == [['D007', '2025..2026']] and e0[6] == [['D007', '1997..1998']] and e0[7] == [['D006', '2018-6-27..2018-6-29']])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_datewhole3313():
    """Credits Importer 3.313.0 (collected items F-DATEWHOLE, F-QS-OTHERTRAP with its answer Z1; rules S837 – S839; decided 2026-12-09): a date of
    the whole in the date matrix asks which date the recordings get. Discogs notes, the date matrix applied.
    A) "Composed, recorded, mixed and produced in 2025 & 2026 by Dave Schmidt." with the defaults: Mix, Production and Composition have one cell
       each with the period 2025 – 2026, "The period" filled – mix and producer on the recordings and the composer on the works get 2025 – 2026,
       a row each (3.310.0 – 3.312.0: no date anywhere). Performance: one cell of the release level with both years, "None – release level
       only" filled, "2 single years" offered, and the hint that no relationship takes the date; bass and guitar without a date. No tick
       "Release level" and no ▾ at these cells.
    B) The tick of Mix, Production and Composition (S826): their cells as Performance's – recordings and works without a date, mix, producer
       and composer on the release level with 2025 and 2026.
    C) "Recorded November 27-29, 2016. Mixed between February 2025 and April 2026.": Performance has "Only the month: 2016-11" filled, the
       period beside it marked "Release level" (no question of its own); "The period" puts 2016-11-27 – 2016-11-29 on the recordings and
       takes the cell of the release level away, "Only the month" brings both back. Mix: "The period" filled (2025-02 – 2026-04 on the
       recordings); "None – release level only" – no date for the mix, the hint shown.
    D) The rule off (S837; S838 too): the tick "Release level" and no question, as until 3.312.0."""
    import copy
    orig = H.discogs_release
    notes = {'t': ''}

    def rel():
        d = orig()
        d['notes'] = notes['t']
        d['extraartists'] = [{'name': 'Dave Schmidt', 'anv': '', 'role': r, 'tracks': '', 'id': 5001, 'join': ''} for r in ('Bass', 'Guitar', 'Mixed By', 'Producer', 'Composed By')]
        return d
    lts0, linked0 = copy.deepcopy(H.LTS), copy.deepcopy({k: H.LINKED.get(k) for k in ('link_type', 'link_attribute_type')})
    artists0 = dict(H.ARTISTS)
    H.discogs_release = rel
    H.ARTISTS[5001] = (H.uid('dddddddd', 5001), 'Dave Schmidt')
    H.lt(44, H.uid('1aaa0000', 44), 'instrument', 'artist', 'release', (14, 1, 194, 596))
    H.lt(26, H.uid('1aaa0000', 26), 'mix', 'artist', 'release', (1, 526))
    H.lt(30, H.uid('1aaa0000', 30), 'producer', 'artist', 'release', (1, 526))
    H.lt(55, H.uid('1aaa0000', 55), 'composer', 'artist', 'release', (1,))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    main0 = H.MAIN
    H.MAIN = (H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1).replace('  function applyMatrix() {', '  window.__applyMatrix = () => applyMatrix();\n  function applyMatrix() {', 1))
    ROWS = """(() => { const S = window.__S; const f = (y, m, d) => [y, m, d].filter(Boolean).join('-');
      const d = (r) => { if (!r.date) return ''; const a = f(r.date.by, r.date.bm, r.date.bd); const b = f(r.date.ey, r.date.em, r.date.ed); return a + (b && b !== a ? '..' + b : ''); };
      return S.rows.filter(r => r.level !== 'skip' && (S.artists.get(r.artistKey) || {}).name === 'Dave Schmidt').map(r => [r.raw, r.level, d(r)]); })()"""
    WHOLE = """(() => Object.fromEntries([...document.querySelectorAll('.dci-dm-col')].map(col => [col.dataset.dmcol, [...col.querySelectorAll('.dci-dm-cell')].map(c => {
      const w = c.querySelector('.dci-dm-whole');
      return { q: w ? w.querySelector('.dci-dm-wq').textContent.trim() : '', opts: w ? [...w.querySelectorAll('.dci-dm-wopt')].map(b => (b.getAttribute('aria-pressed') === 'true' ? '*' : '') + b.textContent.trim()) : [],
        does: w ? w.querySelector('[data-el=dm-does]').textContent.trim() : '', lost: !!(w && w.querySelector('[data-el=dm-lost]')), tick: !!c.querySelector('input[data-f=dm-rel]'), menu: !!c.querySelector('.dci-dm-lcdbtn'),
        tag: !!c.querySelector('.dci-dm-reltag') }; })]).filter(([, v]) => v.length)))()"""

    def run(p, text, off=(), whole=None, act=None):
        notes['t'] = text
        H.RULES_OFF, H.JOIN_DATES, H.DATE_WHOLE = list(off), None, whole
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            pg, errs = H.open_mb_edit(H.new_context(b), companion=False)
        finally:
            H.RULES_OFF, H.JOIN_DATES, H.DATE_WHOLE = [], False, False
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        out = {'whole': pg.evaluate(WHOLE)}

        def rows():
            pg.evaluate("window.__applyMatrix()")
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            return pg.evaluate(ROWS)

        def pick(col, which, n=0):
            pg.evaluate(f"document.querySelectorAll('.dci-dm-col[data-dmcol={col}] .dci-dm-whole')[{n}].querySelector('[data-pick={which}]').click()")
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            return pg.evaluate(WHOLE)
        out['rows'] = rows()
        if act:
            out['act'] = act(pick, rows)
        out['errs'] = errs
        b.close()
        return out
    CASIO = 'Composed, recorded, mixed and produced in 2025 & 2026 by Dave Schmidt.'
    results = []
    try:
        with sync_playwright() as p:
            a = run(p, CASIO)
            for k, v in a['whole'].items():
                print('A)', k, v)
            print('  ', a['rows'], a['errs'])
            w = a['whole']
            one = lambda col: w.get(col, [{}])[0] if len(w.get(col, [])) == 1 else {}  # noqa: E731
            per = one('performance')
            results.append(all(one(c).get('opts', [])[:1] == ['*The period: 2025 – 2026'] and not one(c)['tick'] and not one(c)['menu'] and not one(c)['lost'] for c in ('mix', 'production', 'composition'))
                           and one('composition')['q'] == 'Which date for the works?' and one('mix')['q'] == 'Which date for the recordings?'
                           and per.get('opts') == ['The period: 2025 – 2026', '2 single years', '*None – release level only'] and per['lost'] and not per['tick']
                           and per['does'] == 'Recordings: no date · Release level: 2025, 2026'
                           and sorted(a['rows']) == sorted([['Bass', 'recording', ''], ['Guitar', 'recording', ''], ['Mixed By', 'recording', '2025..2026'], ['Producer', 'recording', '2025..2026'],
                                                           ['Composed By', 'work', '2025..2026'], ['Recorded By', 'recording', '']]) and not a['errs'])
            b = run(p, CASIO, off=['+S826'])
            print('B)', {k: [x['opts'] for x in v] for k, v in b['whole'].items()}, '\n  ', b['rows'], b['errs'])
            rel = sorted(r for r in b['rows'] if r[1] == 'release')
            results.append(all(len(b['whole'].get(c, [])) == 1 and b['whole'][c][0]['opts'][-1] == '*None – release level only' for c in ('mix', 'production', 'composition', 'performance'))
                           and rel == sorted([[r, 'release', y] for r in ('Mixed By', 'Producer', 'Composed By') for y in ('2025', '2026')])
                           and all(r[2] == '' for r in b['rows'] if r[1] != 'release') and not b['errs'])

            def act_c(pick, rows):
                o = {}
                o['period'] = pick('performance', 'period')
                o['rows1'] = rows()
                o['shared'] = pick('performance', 'shared')
                o['rows2'] = rows()
                o['none'] = pick('mix', 'none')
                o['rows3'] = rows()
                return o
            c = run(p, 'Recorded November 27-29, 2016. Mixed between February 2025 and April 2026.', act=act_c)
            print('C)', c['whole'], '\n  ', c['rows'])
            for k in ('period', 'rows1', 'shared', 'rows2', 'none', 'rows3'):
                print('  ', k, c['act'][k])
            prim = lambda cells: [x for x in cells if x['q']]  # noqa: E731 (the cell that asks; the cell of the release level beside it is marked)
            comp = lambda cells: [x for x in cells if x['tag']]  # noqa: E731
            pf = c['whole'].get('performance', [])
            mx = c['whole'].get('mix', [{}])[0]
            bass = lambda rr: [r[2] for r in rr if r[0] == 'Bass' and r[1] == 'recording']  # noqa: E731
            mixd = lambda rr: [r[2] for r in rr if r[0] == 'Mixed By' and r[1] == 'recording']  # noqa: E731
            act = c['act']
            results.append(len(pf) == 2 and len(prim(pf)) == 1 and prim(pf)[0]['opts'] == ['The period: 2016-11-27 – 2016-11-29', '*Only the month: 2016-11', '3 single days', 'None – release level only']
                           and prim(pf)[0]['does'] == 'Recordings: 2016-11 · Release level: 2016-11-27 – 2016-11-29' and not prim(pf)[0]['menu'] and len(comp(pf)) == 1 and not comp(pf)[0]['q'] and not comp(pf)[0]['tick']
                           and mx.get('opts') == ['*The period: 2025-02 – 2026-04', 'None – release level only'] and bass(c['rows']) == ['2016-11'] and mixd(c['rows']) == ['2025-02..2026-04']
                           and len(act['period']['performance']) == 1 and act['period']['performance'][0]['opts'][0].startswith('*The period') and bass(act['rows1']) == ['2016-11-27..2016-11-29']
                           and len(act['shared']['performance']) == 2 and len(comp(act['shared']['performance'])) == 1 and bass(act['rows2']) == ['2016-11']
                           and act['none']['mix'][0]['opts'][-1] == '*None – release level only' and act['none']['mix'][0]['lost'] and mixd(act['rows3']) == [''] and not c['errs'])
            d = run(p, 'Recorded November 27-29, 2016. Mixed between February 2025 and April 2026.', whole=False)
            print('D)', d['whole'], d['rows'])
            dp = d['whole'].get('performance', [])
            results.append(bool(dp) and all(not x['q'] and x['tick'] for x in dp) and any(x['menu'] for x in dp) and not d['errs'])
    finally:
        H.discogs_release, H.MAIN = orig, main0
        H.LTS.clear()
        H.LTS.update(lts0)
        H.LINKED.update(linked0)
        H.ARTISTS.clear()
        H.ARTISTS.update(artists0)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_wikiyear3314():
    """Credits Importer 3.314.0 (collected items F-WIKIYEAR, F-DATENEST; rules D049, S841; decided 2026-12-09): after Kimura / Guy / Hemingway "Six
    Hands Open As One" – Discogs notes "Recorded & Mixed December 10, 11 & 15, 2023 at …", the release group's Wikidata item with an English
    article whose infobox says "recorded = 2023"; the date matrix applied.
    A) The year of Wikipedia only says the notes' days less precisely: in the pool, not in the date matrix (the log says so); bass, drums and
       piano once each, with 2023-12 (3.313.0 twice: 2023 and 2023-12).
    B) D049 off: 2023 placed in Performance – its cell says it lies within 2023-12; the rows still once each, with 2023-12 (S841).
    C) D049 and S841 off: every row twice, 2023 and 2023-12 (as 3.313.0).
    D) "recorded = 2022" (another year): placed as before."""
    ex = lambda name, role, i: {'name': name, 'anv': '', 'role': role, 'tracks': '', 'id': i, 'join': ''}  # noqa: E731
    titles0, artists0, main0, orig = list(H.TITLES), dict(H.ARTISTS), H.MAIN, H.discogs_release
    extra0 = H.MB_EXTRA.get(H.RG)
    H.TITLES[:] = ['The Unexpected', 'Cloud Echoes', 'Gnomon', 'Underdrift']
    for i, n in [(6001, 'Barry Guy'), (6002, 'Gerry Hemingway'), (6003, 'Izumi Kimura')]:
        H.ARTISTS[i] = (H.uid('dddddddd', i), n)

    def rel():
        d = orig()
        d['notes'] = 'Total time 47:06\n\nRecorded & Mixed December 10, 11 & 15, 2023 at Abbey Road Studios\n\n℗ + © Sony 2024'
        d['extraartists'] = [ex('Barry Guy', 'Bass', 6001), ex('Gerry Hemingway', 'Drums, Voice', 6002), ex('Izumi Kimura', 'Piano', 6003)]
        return d
    H.discogs_release = rel
    H.MB_EXTRA[H.RG] = [{'target-type': 'url', 'type': 'wikidata', 'url': {'resource': 'https://www.wikidata.org/wiki/Q930'}}]
    H.WD_ITEMS['Q930'] = {'claims': {}, 'sitelinks': {'enwiki': 'Six Hands Open As One'}}
    H.MAIN = (H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1).replace('  function applyMatrix() {', '  window.__applyMatrix = () => applyMatrix();\n  function applyMatrix() {', 1))
    ROWS = """(() => { const S = window.__S; const f = (y, m, d) => [y, m, d].filter(Boolean).join('-');
      return S.rows.filter(r => r.level !== 'skip' && /Barry|Gerry|Izumi/.test((S.artists.get(r.artistKey) || {}).name || '') && (r.types || []).includes('instrument'))
        .map(r => [r.raw, r.primaryText, r.date ? f(r.date.by, r.date.bm, r.date.bd) : '']).sort(); })()"""
    CELLS = """[...document.querySelectorAll('.dci-dm-col[data-dmcol=performance] .dci-dm-cell')].map(c => [(c.querySelector('.dci-chip-main').getAttribute('aria-label') || c.querySelector('.dci-chip-main').textContent).replace(/^.*· /, ''),
      (c.querySelector('[data-el=dm-nested]') || {}).textContent || ''])"""

    def run(p, year, off=()):
        H.WIKI_PAGES[('en', 'Six Hands Open As One')] = {'text': '{{Infobox album\n| name = Six Hands Open As One\n| recorded = %s\n}}' % year, 'qid': 'Q930'}
        H.RULES_OFF, H.JOIN_DATES, H.DATE_WHOLE = list(off), None, None
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            pg, errs = H.open_mb_edit(H.new_context(b), companion=False)
        finally:
            H.RULES_OFF, H.JOIN_DATES, H.DATE_WHOLE = [], False, False
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_for(pg, "window.__S.datePool.some(d => d.begin && !d.begin.month && d.begin.year < 2024)", 20)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        out = {'cells': pg.evaluate(CELLS), 'pool': pg.evaluate("window.__S.datePool.filter(d => d.begin && !d.begin.month).map(d => d.begin.year)"),
               'log': pg.evaluate("[...document.querySelectorAll('#dci-log li')].map(li => li.textContent).filter(t => /Wikipedia’s date/.test(t))")}
        pg.evaluate("window.__applyMatrix()")
        H.wait_still(pg, "document.body.innerHTML", 10, 300)
        out['rows'] = pg.evaluate(ROWS)
        out['errs'] = errs
        b.close()
        return out
    results = []
    try:
        with sync_playwright() as p:
            a = run(p, '2023')
            print('A)', a)
            cells_a = [c[0] for c in a['cells']]
            results.append(2023 in a['pool'] and '2023' not in cells_a and '2023-12' in cells_a and len(a['log']) == 1 and '“2023”' in a['log'][0]
                           and [r[0] for r in a['rows']] == ['Bass', 'Drums', 'Piano'] and all(r[2] == '2023-12' for r in a['rows']) and not a['errs'])
            b = run(p, '2023', off=['D049'])
            print('B)', b)
            nb = [c for c in b['cells'] if c[0] == '2023']
            results.append(len(nb) == 1 and nb[0][1].startswith('Lies within 2023-12') and [r[0] for r in b['rows']] == ['Bass', 'Drums', 'Piano']
                           and all(r[2] == '2023-12' for r in b['rows']) and not b['errs'])
            c = run(p, '2023', off=['D049', 'S841'])
            print('C)', c['rows'])
            results.append(len(c['rows']) == 6 and sorted(r[2] for r in c['rows']) == ['2023'] * 3 + ['2023-12'] * 3)
            d = run(p, '2022')
            print('D)', d['cells'], d['log'])
            results.append('2022' in [x[0] for x in d['cells']] and not d['log'] and not d['errs'])
    finally:
        H.TITLES[:], H.MAIN, H.discogs_release = titles0, main0, orig
        H.ARTISTS.clear()
        H.ARTISTS.update(artists0)
        if extra0 is None:
            H.MB_EXTRA.pop(H.RG, None)
        else:
            H.MB_EXTRA[H.RG] = extra0
        H.WIKI_PAGES.pop(('en', 'Six Hands Open As One'), None)
        H.WD_ITEMS.pop('Q930', None)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_dmcols3315():
    """Credits Importer 3.315.0 (collected item F-DATECOLS; rules S842 – S847, D050; decided 2026-12-10): the date matrix with its columns on demand –
    Discogs notes "Recorded & Mixed December 10, 11 & 15, 2023 at Abbey Road Studios", "Remixed in 2024 by DJ Rex", "Arranged and orchestrated in 2021",
    "Liner notes written in 1998"; an arranger, a remixer, the liner notes and an editor among the credits.
    A) The columns: those with dates only, in the order of the work – Recording session (always), Mix, Remix, Arrangement, Liner notes – and "＋ Column".
    B) The cells of the release level of the recording session right below their question: "↳ Release level – the 3 recording sessions: …".
    C) "Apply": the instruments 2023-12, the remixer 2024, the arranger 2021, the liner notes 1998.
    D) "＋ Column": Editing first (a row of this release), then the others; Translation opens empty (×), × closes it.
    E) A single date (Remix, 2024) asks "On the recordings" (marked) or "Release level only"; the second marks itself and the cell.
    F) A date picked and "＋ another column": the menu says for which date; Video takes it.
    G) The rules off (as 3.314.0): Performance, Mix, Mastering, ℗/©, Artwork – no column of their own for remix, arrangement, liner notes."""
    ex = lambda name, role, i: {'name': name, 'anv': '', 'role': role, 'tracks': '', 'id': i, 'join': ''}  # noqa: E731
    titles0, artists0, main0, orig = list(H.TITLES), dict(H.ARTISTS), H.MAIN, H.discogs_release
    H.TITLES[:] = ['The Unexpected', 'Cloud Echoes', 'Gnomon', 'Underdrift']
    for i, n in [(6001, 'Barry Guy'), (6002, 'Gerry Hemingway'), (6003, 'Izumi Kimura'), (6004, 'Jane Arranger'), (6005, 'DJ Rex'), (6006, 'Mark Notes'), (6007, 'Ed Cutter')]:
        H.ARTISTS[i] = (H.uid('dddddddd', i), n)

    def rel():
        d = orig()
        d['notes'] = ('Total time 47:06\n\nRecorded & Mixed December 10, 11 & 15, 2023 at Abbey Road Studios\nRemixed in 2024 by DJ Rex\n'
                      'Arranged and orchestrated in 2021\nLiner notes written in 1998')
        d['extraartists'] = [ex('Barry Guy', 'Bass', 6001), ex('Gerry Hemingway', 'Drums', 6002), ex('Izumi Kimura', 'Piano', 6003), ex('Jane Arranger', 'Arranged By', 6004),
                             ex('DJ Rex', 'Remix', 6005), ex('Mark Notes', 'Liner Notes', 6006), ex('Ed Cutter', 'Edited By', 6007)]
        return d
    H.discogs_release = rel
    H.MAIN = (H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1).replace('  function applyMatrix() {', '  window.__applyMatrix = () => applyMatrix();\n  function applyMatrix() {', 1)
              .replace('  function dateGroupOf(row) {', '  window.__dgo = (r) => { const g = dateGroupOf(r); const t = currentLinkType(r); return [g && g.key, t && t.name]; };\n  function dateGroupOf(row) {', 1))
    lts0 = dict(H.LTS)
    H.lt(153, '7950be4d-13a3-48e7-906b-5af562e39544', 'remixer', 'artist', 'recording', (1,))
    H.lt(144, '40dff87a-e475-4aa6-b615-9935b564d756', 'editor', 'artist', 'recording', (1,))
    for k in (153, 144):
        H.LINKED['link_type'][str(k)] = H.LTS[k]
    COLS = "[...document.querySelectorAll('.dci-dm-grid > .dci-dm-col, .dci-dm-grid > .dci-dm-colsplit > .dci-dm-col')].map(c => [c.dataset.dmcol, c.querySelector('.dci-dm-colhead').textContent.replace(/\\s+/g, ' ').trim()])"
    ROWS = """(() => { const S = window.__S; const f = (y, m, d) => [y, m, d].filter(Boolean).join('-');
      return S.rows.filter(r => r.level !== 'skip').map(r => [(S.artists.get(r.artistKey) || {}).name || '', r.raw, r.level, r.date ? f(r.date.by, r.date.bm, r.date.bd) : '']).sort(); })()"""

    def open_(p, new=True):
        H.RULES_OFF, H.JOIN_DATES, H.DATE_WHOLE, H.DM_COLS = [], None, None, (None if new else False)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            pg, errs = H.open_mb_edit(H.new_context(b), companion=False)
        finally:
            H.RULES_OFF, H.JOIN_DATES, H.DATE_WHOLE, H.DM_COLS = [], False, False, False
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_for(pg, "document.querySelector('.dci-dm-grid')", 20)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        return b, pg, errs
    results = []
    try:
        with sync_playwright() as p:
            b, pg, errs = open_(p)
            cols = pg.evaluate(COLS)
            print('A)', cols)
            results.append([c[0] for c in cols] == ['performance', 'mix', 'remix', 'arrangement', 'liner', '+'] and cols[0][1].startswith('Recording session')
                           and cols[-1][1] == '＋ Column')
            blk = pg.evaluate("""(() => { const col = document.querySelector('.dci-dm-col[data-dmcol=performance] .dci-dm-drop'); const kids = [...col.children].map(k => k.classList.contains('dci-dm-relblock') ? 'block' : k.classList.contains('dci-dm-cell') ? 'cell' : k.className);
              const head = (col.querySelector('.dci-dm-relhead') || {}).textContent || ''; return { kids, head, inblock: col.querySelectorAll('.dci-dm-relblock .dci-dm-cell').length, tag: col.querySelectorAll('.dci-dm-relblock .dci-dm-reltag').length }; })()""")
            print('B)', blk)
            results.append(blk['kids'][:2] == ['cell', 'block'] and 'the 3 recording sessions: 2023-12-10, 2023-12-11, 2023-12-15' in blk['head'] and blk['inblock'] == 3 and blk['tag'] == 0)
            pg.evaluate("window.__applyMatrix()")
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            rows = pg.evaluate(ROWS)
            print('C)', rows)
            print('   groups', pg.evaluate("window.__S.rows.filter(r => r.level !== 'skip').map(r => [r.raw, ...window.__dgo(r)])"))
            get = lambda name, raw: [r for r in rows if r[0] == name and r[1] == raw]  # noqa: E731
            results.append(all(x[3] == '2023-12' for n in ('Barry Guy', 'Gerry Hemingway', 'Izumi Kimura') for x in get(n, {'Barry Guy': 'Bass', 'Gerry Hemingway': 'Drums', 'Izumi Kimura': 'Piano'}[n]) if x[2] != 'release')
                           and [x[3] for x in get('DJ Rex', 'Remix')] == ['2024'] and [x[3] for x in get('Jane Arranger', 'Arranged By')] == ['2021']
                           and [x[3] for x in get('Mark Notes', 'Liner Notes')] == ['1998'])
            if os.environ.get('DCI_SHOT'):
                pg.locator('[data-el=dm]').screenshot(path=os.environ['DCI_SHOT'] + '-a.png')
            pg.click('.dci-dm-addcol [data-act=dm-addcol-menu]')
            if os.environ.get('DCI_SHOT'):
                pg.locator('[data-el=dm]').screenshot(path=os.environ['DCI_SHOT'] + '-menu.png')
            menu = pg.evaluate("[...document.querySelectorAll('.dci-dm-addmenu .dci-dm-addhead, .dci-dm-addmenu [data-act=dm-addcol]')].map(e => e.dataset.col || ('# ' + e.textContent))")
            print('D) menu', menu)
            pg.click('.dci-dm-addmenu [data-act=dm-addcol][data-col=translation]')
            H.wait_for(pg, "document.querySelector('.dci-dm-col[data-dmcol=translation]')", 10)
            x = pg.evaluate("!!document.querySelector('.dci-dm-col[data-dmcol=translation] [data-act=dm-closecol]')")
            pg.click('.dci-dm-col[data-dmcol=translation] [data-act=dm-closecol]')
            H.wait_for(pg, "!document.querySelector('.dci-dm-col[data-dmcol=translation]')", 10)
            results.append(menu[:2] == ['# With rows of this release', 'editing'] and '# Others' in menu and 'translation' in menu and 'video' in menu and x)
            rp = pg.evaluate("[...document.querySelectorAll('.dci-dm-col[data-dmcol=remix] [data-act=dm-relpick]')].map(b => [b.dataset.pick, b.getAttribute('aria-pressed'), b.textContent.trim()])")
            pg.click('.dci-dm-col[data-dmcol=remix] [data-act=dm-relpick][data-pick=rel]')
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            rp2 = pg.evaluate("[[...document.querySelectorAll('.dci-dm-col[data-dmcol=remix] [data-act=dm-relpick]')].map(b => b.getAttribute('aria-pressed')), window.__S.dm.cells.filter(c => c.col === 'remix').map(c => !!c.rel)]")
            print('E)', rp, rp2)
            results.append(rp == [['rec', 'true', 'On the recordings'], ['rel', 'false', 'Release level only']] and rp2 == [['false', 'true'], [True]])
            liner = pg.evaluate("(window.__S.datePool.find(d => /^Liner notes/.test(d.name || '')) || {}).id || ''")
            pg.click(f'[data-act=dm-pick][data-kind=date][data-id="{liner}"]')
            pg.click('.dci-dm-addcol .dci-dm-target')
            H.wait_for(pg, "document.querySelector('.dci-dm-addmenu')", 10)
            forw = pg.evaluate("(document.querySelector('.dci-dm-addfor') || {}).textContent || ''")
            pg.click('.dci-dm-addmenu [data-act=dm-addcol][data-col=video]')
            H.wait_for(pg, "document.querySelector('.dci-dm-col[data-dmcol=video] .dci-dm-cell')", 10)
            vid = pg.evaluate("window.__S.dm.cells.filter(c => c.col === 'video').map(c => c.date)")
            print('F)', forw, vid, liner)
            results.append(forw.startswith('For Liner notes') and vid == [liner] and not errs)
            b.close()
            b, pg, errs = open_(p, new=False)
            cols = pg.evaluate(COLS)
            print('G)', cols)
            results.append([c[0] for c in cols][:2] == ['performance', 'mix'] and cols[0][1].startswith('Performance') and not any(c[0] in ('remix', 'arrangement', 'liner', '+') for c in cols)
                           and not errs)
            b.close()
    finally:
        H.TITLES[:], H.MAIN, H.discogs_release = titles0, main0, orig
        H.ARTISTS.clear()
        H.ARTISTS.update(artists0)
        H.LTS.clear()
        H.LTS.update(lts0)
        for k in (153, 144):
            H.LINKED['link_type'].pop(str(k), None)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_datewords3315():
    """Credits Importer 3.315.0 (rule D050; collected item F-DATECOLS, decided 2026-12-10): the words of the new columns name a date's group (Node,
    findDates) – remixed, arranged / orchestrated, edited (and engineered: the recording session too), liner notes, translated, filmed – also in
    German, Spanish, French; "filmed live" is the recording session's, "photos shot" the artwork's, "by arrangement with" names none, "editado"
    (published) no editing. D050 off: none of them (as 3.314.0)."""
    import subprocess
    lines = ['Remixed in 2024 by DJ X', 'Arranged and orchestrated in 2021', 'Edited and engineered in March 2023', 'Liner notes written in 1998',
             'Lyrics translated in 2019', 'Music video filmed in Berlin on 3 May 2019', 'Filmed live on 3 May 2019 at the Roundhouse', 'Programmed in 2020',
             'Photos shot in 2019 by Jim', 'Released 1998 by arrangement with Sony', 'Remixt 2024', 'Arreglado en 2021', 'Traduit en 2019', 'Gedreht im Mai 2019', 'Editado en 2019']
    js = r"""
const off = JSON.parse(process.argv[2]);
global.localStorage = { getItem: (k) => (k === 'dci-rules-off' ? JSON.stringify(off) : null), setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
console.log(JSON.stringify(JSON.parse(process.argv[3]).map((l) => m.findDates(l).map((x) => [x.hint, ...(x.hints || [])].filter(Boolean)))));"""
    run = lambda off: json.loads(subprocess.run(['node', '-e', js, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(off), json.dumps(lines)], capture_output=True, text=True).stdout)  # noqa: E731
    on, of = run([]), run(['D050'])
    for l, a, b in zip(lines, on, of):
        print(f'   {l:45} {a}  |  aus: {b}')
    want = [[['remix']], [['arrangement']], [['performance', 'editing', 'performance']], [['liner']], [['translation']], [['video']], [['performance']], [['performance']],
            [['artwork']], [], [['remix']], [['arrangement']], [['translation']], [['video']], []]
    norm = lambda xs: [[sorted(set(h)) for h in x] for x in xs]  # noqa: E731
    ok_on = norm(on) == norm(want)
    ok_off = all(not any(set(h) & {'remix', 'arrangement', 'editing', 'liner', 'translation', 'video'} for h in x) for x in of)
    results = [ok_on, ok_off]
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_decades3316():
    """Credits Importer 3.316.0 (rule D051; collected item F-DECADE, decided 2026-12-10) in Node: a decade is the period of its ten years –
    "Live recordings from the seventies", "recorded in the 1970s", "the ’70s", "die 70er Jahre", "den Siebzigerjahren", "los años setenta",
    "les années 70" – 1970 – 1979, with the group its words name; not an age ("in her seventies"), not "70s funk"; D051 off: none."""
    import subprocess
    lines = ['Live recordings from the seventies', 'recorded in the 1970s', 'Recorded in the ’70s', 'Aufgenommen in den 70er Jahren', 'aus den Siebzigerjahren',
             'grabado en los años setenta', 'enregistré dans les années 70', 'she recorded it in her seventies', '70s funk', 'the early eighties']
    js = r"""
const off = JSON.parse(process.argv[2]);
global.localStorage = { getItem: (k) => (k === 'dci-rules-off' ? JSON.stringify(off) : null), setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
console.log(JSON.stringify(JSON.parse(process.argv[3]).map((l) => m.findDates(l).map((x) => [x.rule, x.value.begin.year, x.value.end.year, x.hint]))));"""
    run = lambda off: json.loads(subprocess.run(['node', '-e', js, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(off), json.dumps(lines)], capture_output=True, text=True).stdout)  # noqa: E731
    on, of = run([]), run(['D051'])
    for l, a, b in zip(lines, on, of):
        print(f'   {l:40} {a}  |  aus: {b}')
    want = [[['D051', 1970, 1979, 'performance']], [['D051', 1970, 1979, 'performance']], [['D051', 1970, 1979, 'performance']], [['D051', 1970, 1979, 'performance']],
            [['D051', 1970, 1979, '']], [['D051', 1970, 1979, 'performance']], [['D051', 1970, 1979, 'performance']], [], [], [['D051', 1980, 1989, '']]]
    results = [on == want, all(not any(x[0] == 'D051' for x in r) for r in of)]
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_datemonths3317():
    """Credits Importer 3.317.0 (rules D052, D053, D054; decided 2026-12-10) in Node: days of two months – "September 30 and October 1, 2023",
    "30 September and 1 October 2023", "September 29, 30 and October 1, 2023" – each day (until 3.316.0 only the last); "21.–24.8.2010" the period
    (until 3.316.0 the last day); no word of a group but a studio, a hall or "live" in the line ("Track 4: October 2, 2023, Studio X, Milan",
    "Sotto il Mare Studio, Verona: September 30, 2023") and "Grabación", "Registrazione": the recording session – not a line of thanks, not a town
    alone. Off: as before."""
    import subprocess
    lines = ['Recordings: September 30 and October 1, 2023', '30 September and 1 October 2023', 'September 29, 30 and October 1, 2023',
             'Aufnahme: Siemensvilla, Berlin, 21.–24.8.2010', 'Track 4: October 2, 2023, Studio X, Milan', 'Sotto il Mare Studio, Verona: September 30, 2023',
             'Grabación: 30 de septiembre de 2023', 'Registrazione: 30 settembre 2023', 'Thanks to Abbey Road Studios 2019', 'Verona, Italy: September 30, 2023']
    js = r"""
const off = JSON.parse(process.argv[2]);
global.localStorage = { getItem: (k) => (k === 'dci-rules-off' ? JSON.stringify(off) : null), setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const d = (v) => (v ? [v.year, v.month, v.day].filter((x) => x != null).join('-') : '');
console.log(JSON.stringify(JSON.parse(process.argv[3]).map((l) => m.findDates(l).map((x) => [x.rule, x.multi ? x.multi.map((y) => d(y.begin)).join(' ') : `${d(x.value.begin)}/${d(x.value.end)}`, x.hint || '']))));"""
    run = lambda off: json.loads(subprocess.run(['node', '-e', js, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(off), json.dumps(lines)], capture_output=True, text=True).stdout)  # noqa: E731
    on, of = run([]), run(['D052', 'D053', 'D054'])
    for l, a, b in zip(lines, on, of):
        print(f'   {l:52} {a}  |  aus: {b}')
    want = [[['D052', '2023-9-30 2023-10-1', 'performance']], [['D052', '2023-9-30 2023-10-1', '']], [['D052', '2023-9-29 2023-9-30 2023-10-1', '']],
            [['D054', '2010-8-21/2010-8-24', 'performance']], [['D004', '2023-10-2/2023-10-2', 'performance']], [['D004', '2023-9-30/2023-9-30', 'performance']],
            [['D004', '2023-9-30/2023-9-30', 'performance']], [['D004', '2023-9-30/2023-9-30', 'performance']], [['D010', '2019/2019', '']], [['D004', '2023-9-30/2023-9-30', '']]]
    results = [on == want, not any(x[0] in ('D052', 'D054') for r in of for x in r) and of[4][0][2] == '' and of[5][0][2] == '' and of[6][0][2] == '']
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def _duosolo3317_release(notes, extra=None):
    """(3.317.0) Duo & Solo (Da Vinci Classics C01112, Discogs r36577354, as the page shows it on 2026-12-10) as the harness's Discogs release."""
    titles = ['Towards The Circle (2023) Violin & Double-Bass', 'Towards The Circle (2023) Violin', 'After Towards The Circle (2023) Improvisation For Double-Bass',
              'Bicinium Plus (X) (2023) Violin & Double-Bass']
    ex = lambda name, role, i, tracks='': {'name': name, 'anv': '', 'role': role, 'tracks': tracks, 'id': i, 'join': ''}  # noqa: E731
    H.REC[:] = [H.uid('bbbbbbbb', i) for i in range(1, 5)]
    H.TITLES[:] = titles
    dg0 = H.discogs_release

    def rel():
        d = dg0()
        d['title'], d['country'], d['year'], d['genres'], d['styles'] = 'Duo & Solo', 'Europe', 2026, ['Classical'], ['Contemporary']
        d['labels'] = [{'name': 'Da Vinci Classics', 'id': 4200, 'catno': 'C01112', 'entity_type_name': 'Label'}]
        d['companies'] = [{'name': 'Da Vinci Classics', 'entity_type_name': 'Phonographic Copyright (p)', 'id': 4200, 'catno': ''},
                          {'name': 'Da Vinci Classics', 'entity_type_name': 'Copyright (c)', 'id': 4200, 'catno': ''},
                          {'name': 'Sotto Il Mare', 'entity_type_name': 'Recorded At', 'id': 4201, 'catno': ''}]
        d['extraartists'] = [ex('Barry Guy', 'Double Bass', 4104, '1, 3, 4'), ex('Raffaele Stefani', 'Engineer [Sound Engineer], Mastered By [Mastering], Mixed By [Mixing]', 4105),
                             ex('Paolo Carradori', 'Photography By [Photo]', 4106), ex('Maya Homburger', 'Violin', 4103, '1, 2, 4')] + (extra or [])
        comp = {0: (4101, 'Francesca Gemmo'), 1: (4101, 'Francesca Gemmo'), 2: (4104, 'Barry Guy'), 3: (4102, 'Sergio Armaroli')}
        d['tracklist'] = [{'position': str(i + 1), 'title': t, 'duration': '9:00', 'type_': 'track', 'extraartists': [ex(comp[i][1], 'Composed By', comp[i][0])]} for i, t in enumerate(titles)]
        d['notes'] = notes
        return d
    return dg0, rel


def case_duosolo3317():
    """Credits Importer 3.317.0 (Duo & Solo, Da Vinci Classics C01112; rules S853, S854, S857, S858, S860; decided 2026-12-10) – the Discogs release.
    A) Notes "Recording: September 30, 2023, Sotto il Mare Studio Recording, Madonna dell'uva secca (Verona), Italy": no persons "September 30",
       "Madonna dell'uva secca", "Italy" (until 3.316.0 four recording engineers); the place is Discogs's "Sotto Il Mare" (one entry); the date in the
       recording session. "DDD Designed in Japan, Printed in EU": "Designed in Japan" left out (designedIn), "Printed in EU" printed in.
    B) "Engineer [Sound Engineer]" of Raffaele Stefani: sound engineer without the role credit "engineer" (S853), in the recording session's column;
       "Engineer" alone (Ed Gen): not in it (S854).
    C) The pool: the date of the recording session and ℗/© 2026 – nothing else.
    D) Notes "Barry Guy: recorded September 30, 2023 at Studio X, Milan" (Barry Guy: double bass on 1, 3, 4): no new role of Barry Guy;
       the place on tracks 1, 3, 4, the date's cell on them too (S860)."""
    keep = (list(H.REC), list(H.TITLES), H.MAIN, H.DM_COLS, H.discogs_release, dict(H.LTS), dict(H.LINKED['link_type']))
    H.MAIN = (H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
              .replace('  function dateGroupOf(row) {', '  window.__dgo = (r) => { const g = dateGroupOf(r); return g ? g.key : ""; };\n  function dateGroupOf(row) {', 1))
    for i, gid, name in ((1133, '0cd6aa63-c297-42ed-8725-c16d31913a98', 'sound'), (1138, '5dcc52af-7064-4051-8d62-7d80f4c3c907', 'engineer')):
        H.lt(i, gid, name, 'artist', 'recording', (1, 526))
        H.LINKED['link_type'][str(i)] = H.LTS[i]
    H.DM_COLS = None
    notes = ("Recording: September 30, 2023, Sotto il Mare Studio Recording, Madonna dell'uva secca (Verona), Italy\n\nTotal time: 51:54\n"
             "(P) & (C) Da Vinci Classics 2026\nDDD Designed in Japan, Printed in EU")
    ROWS = """window.__S.rows.filter(r => r.level !== 'skip').map(r => [(window.__S.artists.get(r.artistKey) || {}).name, r.raw, r.roleCredit || '', window.__dgo(r),
      [...r.tracks].map(i => i + 1).sort((a, b) => a - b).join(','), (window.__S.artists.get(r.artistKey) || {}).entityType || ''])"""
    CELLS = """((window.__S.dm || {}).cells || []).map(c => [c.col, (window.__S.datePool.find(d => d.id === c.date) || {}).name || '',
      (c.tgs || []).map(id => [...(((window.__S.trackPool || []).find(g => g.id === id) || {}).tracks || [])].map(i => i + 1).sort((a, b) => a - b).join(','))])"""

    def load(p, notes, extra=None):
        _, rel = _duosolo3317_release(notes, extra)
        H.discogs_release = rel
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        pg, errs = H.open_mb_edit(H.new_context(b), companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        out = {'rows': pg.evaluate(ROWS), 'pool': pg.evaluate("window.__S.datePool.filter(d => !d.days).map(d => d.name)"), 'cells': pg.evaluate(CELLS),
               'ign': pg.evaluate("((window.__S.release || {}).ignored || []).map(x => [x.text, x.why])"), 'errs': errs}
        b.close()
        return out
    results = []
    try:
        with sync_playwright() as p:
            a = load(p, notes, [{'name': 'Ed Gen', 'anv': '', 'role': 'Engineer', 'tracks': '', 'id': 4107, 'join': ''}])
            d = load(p, 'Barry Guy: recorded September 30, 2023 at Studio X, Milan')
        rows = a['rows']
        print('A)', [r for r in rows if r[0] not in ('Francesca Gemmo', 'Sergio Armaroli')], '\n   ausgelassen:', [i for i in a['ign'] if i[1] == 'designedIn'])
        names = {r[0] for r in rows}
        places = [r for r in rows if r[1].lower().startswith('recorded at')]
        results.append(not names & {'September 30', "Madonna dell'uva secca", 'Italy', 'Sotto il Mare Studio Recording'} and len({r[0] for r in places}) == 1
                       and ['Designed in Japan', 'designedIn'] in a['ign'] and any(r[0] == 'EU' and r[1] == 'Printed In' for r in rows))
        se = [r for r in rows if r[0] == 'Raffaele Stefani' and r[1].startswith('Engineer')]
        ed = [r for r in rows if r[0] == 'Ed Gen']
        print('B)', se, ed)
        results.append(len(se) == 1 and se[0][2] == '' and se[0][3] == 'performance' and len(ed) == 1 and ed[0][3] != 'performance')
        print('C)', a['pool'])
        results.append(sorted(a['pool']) == ['Recording session 1', '℗/© 1'])
        bp = [r for r in d['rows'] if r[1].lower().startswith('recorded at')]
        print('D)', [r for r in d['rows'] if r[0] == 'Barry Guy'], bp, d['cells'])
        sx = [r for r in bp if r[0] == 'Studio X']
        results.append(not any(r[0] == 'Barry Guy' and r[1] != 'Double Bass' and 'Composed' not in r[1] for r in d['rows']) and len(sx) == 1 and sx[0][4] == '1,3,4'
                       and any(c[0] == 'performance' and '1,3,4' in c[2] for c in d['cells']))
        results.append(not a['errs'] and not d['errs'])
    finally:
        H.REC[:], H.TITLES[:] = keep[0], keep[1]
        H.MAIN, H.DM_COLS, H.discogs_release = keep[2], keep[3], keep[4]
        H.LTS.clear()
        H.LTS.update(keep[5])
        H.LINKED['link_type'] = keep[6]
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_bcname3317():
    """Credits Importer 3.317.0 (rule S861; decided 2026-12-10): Discogs notes "Mixing: NDR" – NDR is also the name of a broadcaster: asked at its entry
    with nothing chosen ("An artist (…)" / "A place or broadcaster" / "Leave out"), its rows on Skip until then; "A place or broadcaster": the entry a
    place, its row back; "An artist": the row back on the recordings; "Leave out": on Skip, no question. A name of the import already ("Synthesizer
    – NDR" a credit of Discogs) is that artist, without a question. Off (S861): no question, as before."""
    keep = (H.MAIN, H.discogs_release)
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    dg0 = H.discogs_release
    ASK = "(() => { const a = [...window.__S.artists.values()].find(x => x.name === 'NDR'); const el = document.querySelector('[data-el=bcname]'); return { ask: !!el, btns: el ? [...el.querySelectorAll('button')].map(b => b.dataset.act) : [], company: !!(a && a.company), kind: (a && a.entityType) || '', levels: window.__S.rows.filter(r => a && r.artistKey === a.key).map(r => r.level) }; })()"

    def load(p, answer=None, credit=False, off=()):
        def rel():
            d = dg0()
            d['notes'] = 'Mixing: NDR'
            if credit:
                d['extraartists'] = d['extraartists'] + [{'name': 'NDR', 'anv': '', 'role': 'Synthesizer', 'tracks': '', 'id': 4300, 'join': ''}]
            return d
        H.discogs_release = rel
        H.RULES_OFF = list(off)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            pg, errs = H.open_mb_edit(H.new_context(b), companion=False)
        finally:
            H.RULES_OFF = []
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
        H.wait_still(pg, "document.body.innerHTML", 6, 400)
        before = pg.evaluate(ASK)
        after = None
        if answer and before['ask']:
            pg.click(f'[data-el=bcname] [data-act=bcn-{answer}]')
            H.settle(pg, 600)
            after = pg.evaluate(ASK)
        b.close()
        return before, after, errs
    results = []
    try:
        with sync_playwright() as p:
            b1, a1, e1 = load(p, 'place')
            _, a2, e2 = load(p, 'artist')
            _, a3, e3 = load(p, 'skip')
            k4, _, e4 = load(p, credit=True)
            o5, _, e5 = load(p, off=('S861',))
        print('A) gefragt:', b1, '\n   Ort:', a1, '\n   Artist:', a2, '\n   ausgelassen:', a3)
        results.append(b1['ask'] and b1['btns'] == ['bcn-artist', 'bcn-place', 'bcn-skip'] and b1['levels'] == ['skip'])
        results.append(a1 is not None and not a1['ask'] and a1['company'] and a1['kind'] == 'place' and 'skip' not in a1['levels'])
        results.append(a2 is not None and not a2['ask'] and not a2['company'] and a2['levels'] == ['recording'] and a3 is not None and not a3['ask'] and a3['levels'] == ['skip'])
        print('B) im Import:', k4, '| aus:', o5)
        results.append(not k4['ask'] and 'skip' not in k4['levels'] and not o5['ask'] and o5['levels'] == ['recording'])
        results.append(not (e1 or e2 or e3 or e4 or e5))
    finally:
        H.MAIN, H.discogs_release = keep
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_dateplacecont3338():
    """Credits Importer 3.338.0 (collected item F-DATEPLACECONT, decided 2026-12-16; rule D056; D042, D019, D020) – in Node, the dates of a text (own test
    data): a sentence of a place and the date alone goes on with the sentence before it.
    A) "Mastered at Curved Pressings. London, in September 2014." – 2014-09 mastering (until 3.337.0 no group); also across a line break, with "In London,
       September 2014", with the place after the date ("September 2014, London.").
    B) The sentence before without a place: "Mastered by Ann Lee. London, September 2014." – mastering.
    C) Other groups and languages: "Edited by Ann Lee. Oslo, March 2010." editing; "Recorded at Studio Nord. Bremen, 3 May 2001." recording;
       "Grabado en Estudio Norte. Madrid, mayo de 2015." recording; "Aufgenommen im Studio Nord. Bremen, Mai 2001." recording; "Mixed and mastered at
       Studio Nord. Berlin, June 2014." mix and mastering.
    D) Neighbours as before: "Mastered at Curved Pressings. The band toured Europe in 2015." (no group); "Recorded at X on 3 May 2001. London, 2002."
       (2002 no group: the sentence before has a date of its own); "Thanks to Ann Lee. June 2014." (no group).
    E) D056 off: "Mastered at Curved Pressings. London, in September 2014." without a group, as until 3.337.0."""
    import json
    import os
    import subprocess
    node = r"""
global.localStorage = { getItem: (k) => (k === 'dci-rules-off' ? process.env.DCI_OFF || null : null), setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
console.log(JSON.stringify(JSON.parse(process.argv[2]).map((t) => m.findDates(t).map((d) => [d.text, d.hint || '', d.hints || []]))));
"""
    T = ['Mastered at Curved Pressings. London, in September 2014.', 'Mastered at Curved Pressings.\nLondon, September 2014.',
         'Mastered at Curved Pressings. In London, September 2014.', 'Mastered at Curved Pressings. September 2014, London.',
         'Mastered by Ann Lee. London, September 2014.', 'Edited by Ann Lee. Oslo, March 2010.', 'Recorded at Studio Nord. Bremen, 3 May 2001.',
         'Grabado en Estudio Norte. Madrid, mayo de 2015.', 'Aufgenommen im Studio Nord. Bremen, Mai 2001.', 'Mixed and mastered at Studio Nord. Berlin, June 2014.',
         'Mastered at Curved Pressings. The band toured Europe in 2015.', 'Recorded at X on 3 May 2001. London, 2002.', 'Thanks to Ann Lee. June 2014.']

    def go(texts, off=()):
        out = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(texts)], capture_output=True, text=True,
                             env={**os.environ, 'DCI_OFF': json.dumps(list(off))})
        if out.returncode:
            print(out.stderr[-1500:])
            return None
        return json.loads(out.stdout)
    on, off = go(T), go(T[:1], ['D056'])
    if on is None or off is None:
        print('Ergebnis: FEHLER (Node)')
        return False
    for t, r in zip(T, on):
        print('  ', t.replace('\n', ' / '), '→', r)
    hint = lambda r: [x[1] for x in r]  # noqa: E731
    results = [all(hint(r) == ['mastering'] for r in on[:5]), hint(on[5]) == ['editing'],
               all(hint(r) == ['performance'] for r in on[6:9]), hint(on[9]) == ['mastering'] and on[9][0][2] == ['mix', 'mastering'],
               hint(on[10]) == [''], hint(on[11]) == ['performance', ''], hint(on[12]) == ['']]
    print('E) aus:', off)
    results.append(hint(off[0]) == [''])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_dmundo3340():
    """Credits Importer 3.340.0 (collected items F-DMSINGLEBACK, F-DMUNDO, decided 2026-12-16; rules S958, S959; S837) – Discogs notes "Recorded in July
    and August of 2017." (own test data), the date matrix as on MusicBrainz:
    A) Performance: the question of the date of the whole at the year (2017, "Only the year" pressed; July and August on the release level beside it);
       "2 single dates" – two cells, the first keeps the question with "2 single dates" pressed (until 3.339.0 the question was gone).
    B) "The period" at it: one cell again, "The period" pressed.
    C) "↶" in the bar of the matrix names what it takes back; clicked: the two single dates again; clicked again: the start (one cell); then it is
       greyed out.
    D) "×" of the cell with the question: gone; Ctrl+Z (the focus in the matrix): back.
    E) S958, S959 off: after "2 single dates" no question, no "↶"."""
    import copy
    orig = H.discogs_release

    def rel():
        d = orig()
        d['notes'] = 'Recorded in July and August of 2017.'
        d['extraartists'] = [{'name': 'Dana Holt', 'anv': '', 'role': 'Guitar', 'tracks': '', 'id': 5101, 'join': ''}]
        return d
    lts0, linked0 = copy.deepcopy(H.LTS), copy.deepcopy({k: H.LINKED.get(k) for k in ('link_type', 'link_attribute_type')})
    artists0 = dict(H.ARTISTS)
    H.ARTISTS[5101] = (H.uid('dddddddd', 5101), 'Dana Holt')
    H.lt(44, H.uid('1aaa0000', 44), 'instrument', 'artist', 'release', (14, 1, 194, 596))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    main0 = H.MAIN
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    PERF = """(() => [...document.querySelectorAll('.dci-dm-col[data-dmcol=performance] .dci-dm-cell')].map(c => {
      const w = c.querySelector('.dci-dm-whole'); return [(c.querySelector('.dci-chip-main') || {}).textContent ? c.querySelector('.dci-chip-main').getAttribute('title') || '' : '',
        w ? [...w.querySelectorAll('.dci-dm-wopt')].filter(b => b.getAttribute('aria-pressed') === 'true').map(b => b.dataset.pick).join('') : '-']; }))()"""
    UNDO = """(() => { const b = document.querySelector('[data-act=dm-undo]'); return b ? [b.disabled, b.textContent.trim()] : null; })()"""

    def run(p, off=()):
        H.RULES_OFF, H.JOIN_DATES, H.DATE_WHOLE = list(off), None, None
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            pg, errs = H.open_mb_edit(H.new_context(b), companion=False)
        finally:
            H.RULES_OFF, H.JOIN_DATES, H.DATE_WHOLE = [], False, False
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        out = {'p0': pg.evaluate(PERF), 'u0': pg.evaluate(UNDO)}

        def click(sel):
            pg.evaluate(f"(document.querySelector({sel!r}) || {{ click() {{}} }}).click()")
            pg.wait_for_timeout(150)
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
        click('.dci-dm-col[data-dmcol=performance] .dci-dm-whole [data-pick=single]')
        out['p1'], out['u1'] = pg.evaluate(PERF), pg.evaluate(UNDO)
        if not off:
            click('.dci-dm-col[data-dmcol=performance] .dci-dm-whole [data-pick=period]')
            out['p2'], out['u2'] = pg.evaluate(PERF), pg.evaluate(UNDO)
            click('[data-act=dm-undo]')
            out['p3'] = pg.evaluate(PERF)
            click('[data-act=dm-undo]')
            out['p4'], out['u4'] = pg.evaluate(PERF), pg.evaluate(UNDO)
            pg.evaluate("document.querySelector('.dci-dm-col[data-dmcol=performance] .dci-dm-whole').closest('.dci-dm-cell').querySelector('[data-act=dm-remove]').click()")
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            out['p5'] = pg.evaluate(PERF)
            pg.focus('.dci-dm-col[data-dmcol=performance]') if pg.evaluate("!!document.querySelector('.dci-dm-col[data-dmcol=performance] [tabindex]')") else pg.evaluate("document.querySelector('[data-act=dm-apply]').focus()")
            pg.keyboard.press('Control+z')
            pg.wait_for_timeout(200)
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            out['p6'] = pg.evaluate(PERF)
        out['errs'] = errs
        b.close()
        return out
    results = []
    H.discogs_release = rel
    try:
        with sync_playwright() as p:
            on = run(p)
            off = run(p, ('S958', 'S959'))
    finally:
        H.discogs_release = orig
        H.MAIN = main0
        H.LTS.clear()
        H.LTS.update(lts0)
        for k, v in linked0.items():
            H.LINKED[k] = v
        H.ARTISTS.clear()
        H.ARTISTS.update(artists0)
    print('Start:', on['p0'], on['u0'])
    print('A)', on['p1'])
    results.append(len(on['p0']) == 3 and [x[1] for x in on['p0']] == ['-', '-', 'shared'] and len(on['p1']) == 2 and on['p1'][0][1] == 'single' and on['p1'][1][1] == '-')
    print('B)', on.get('p2'))
    results.append(len(on.get('p2') or []) == 1 and on['p2'][0][1] == 'period')
    print('C)', on.get('u1'), on.get('u2'), on.get('p3'), on.get('p4'), on.get('u4'))
    results.append(on['u0'] and on['u0'][0] and on['u2'] and not on['u2'][0] and len(on['u2'][1]) > 1 and len(on.get('p3') or []) == 2
                   and on.get('p4') == on['p0'] and on.get('u4') and on['u4'][0])
    print('D)', on.get('p5'), on.get('p6'))
    results.append(len(on.get('p5') or []) == 2 and 'shared' not in [x[1] for x in on['p5']] and on.get('p6') == on['p0'])
    print('E) aus:', off['p1'], off['u1'])
    results.append(len(off['p1']) == 2 and all(x[1] == '-' for x in off['p1']) and off['u1'] is None)
    print('Fehler:', on['errs'] + off['errs'])
    results.append(not on['errs'] and not off['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def _via348(notes, people, off=(), steps=None, companies=None):
    """(3.348.0) A Discogs release of the kind of "Via Augusta" (own test data): its notes, its people ([name, role, id]), the date matrix as on MusicBrainz;
    `steps(pg)` → what to return. The rows as "name | role | level | date | tracks"."""
    orig = H.discogs_release
    main0 = H.MAIN
    ex = lambda name, role, i: {'name': name, 'anv': '', 'role': role, 'tracks': '', 'id': i, 'join': ''}  # noqa: E731

    def rel():
        d = orig()
        d['notes'] = notes
        d['extraartists'] = [ex(*x) for x in people]
        if companies is not None:
            d['companies'] = companies
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    try:
        with sync_playwright() as p:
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
            out = steps(pg)
            out['errs'] = errs
            b.close()
            return out
    finally:
        H.discogs_release = orig
        H.MAIN = main0


VIA_ROWS = """() => { const S = window.__S; return S.rows.filter(r => r.level !== 'skip').map(r => [(S.artists.get(r.artistKey) || {}).name, r.primaryText || (r.types || []).join('+'), r.level,
  r.date ? [r.date.by, String(r.date.bm || '').padStart(r.date.bm ? 2 : 0, '0'), String(r.date.bd || '').padStart(r.date.bd ? 2 : 0, '0')].filter(Boolean).join('-') : ''].join(' | ')); }"""


def _via_click(pg, js):
    pg.evaluate(js)
    pg.wait_for_timeout(100)
    H.wait_still(pg, "document.body.innerHTML", 10, 300)


def _via_apply(pg):
    _via_click(pg, "document.querySelector('[data-act=dm-apply]').click()")


def _via_insts(pg, name):
    _via_click(pg, "(n => { const g = [...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === n);"
                   " g.querySelector('[data-act=insts-set][data-insts=release]').click(); })(%r)" % name)


def case_instsnest3348():
    """Credits Importer 3.348.0 (collected item F-INSTSNEST, decided 2026-12-18; rule S841 extended; S794) – Discogs notes "Concert recorded in 2019." and
    "Recorded: July 11th, 2019 at Casa Verda, Girona." (own test data; two dates of the recordings, one within the other), Dan Malvo's alto and baritone
    saxophone put on the release level with ⑃:
    A) ⑃, then "Apply": one row on the release for each instrument, with 2019-07-11 (until 3.347.0 a row with 2019 and one with 2019-07-11); the family
       row on the recordings 2019-07-11.
    B) "Apply", then ⑃: the same (until 3.347.0 the family row got 2019).
    C) Neighbour – two dates beside each other ("Recorded: July 11th, 2019." and "Overdubs recorded: August 2nd, 2019."): a row on the release for each
       date and instrument, as before."""
    NOTES = 'Concert recorded in 2019.\nRecorded: July 11th, 2019 at Casa Verda, Girona.'
    PEOPLE = [['Dan Malvo', 'Alto Saxophone, Baritone Saxophone', 5101], ['Bo Grey', 'Bass', 5102]]

    def go(order):
        def steps(pg):
            for s in order:
                (_via_insts(pg, 'Dan Malvo') if s == 'insts' else _via_apply(pg))
            return {'rows': [x for x in pg.evaluate(VIA_ROWS) if x.startswith('Dan Malvo')]}
        return steps
    a = _via348(NOTES, PEOPLE, steps=go(['insts', 'apply']))
    b = _via348(NOTES, PEOPLE, steps=go(['apply', 'insts']))
    c = _via348('Recorded: July 11th, 2019.\nOverdubs recorded: August 2nd, 2019.', PEOPLE, steps=go(['apply', 'insts']))
    results = []
    for k, o in (('A', a), ('B', b)):
        print(f'{k})', o['rows'])
        rel = [x for x in o['rows'] if ' | release | ' in x]
        rec = [x for x in o['rows'] if ' | recording | ' in x]
        results.append(len(rel) == 2 and all(x.endswith('| 2019-07-11') for x in rel) and len(rec) == 1 and rec[0].endswith('| 2019-07-11'))
    print('C)', c['rows'])
    rel = [x for x in c['rows'] if ' | release | ' in x]
    results.append(len(rel) == 4 and sorted(x.rsplit('| ', 1)[1] for x in rel) == ['2019-07-11', '2019-07-11', '2019-08-02', '2019-08-02'])
    errs = a['errs'] + b['errs'] + c['errs']
    print('Fehler:', errs)
    results.append(not errs)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_prodconcert3348():
    """Credits Importer 3.348.0 (collected item F-PRODCONCERT, decided 2026-12-18; rule D028 extended; D029) – a performance as what was produced:
    A) In Node (own words): "Concert produced by Grec Festival de Barcelona 2019", "Concert production: …", "Production of the concert: …", "Show produced
       by …" and in German, Spanish, French, Italian ("Konzert produziert von", "Konzertproduktion", "Produktion des Konzerts", "Concierto producido por",
       "Producción del concierto", "Concert produit par", "Production du concert", "Concerto prodotto da", "Produzione del concerto"): the date the
       production's, marked as a concert's (until 3.347.0 the recording session's).
    B) Neighbours: "Recorded at the concert produced by …", "Recorded at Abbey Road, produced by George Martin, 12 March 1969", "Live concert at Grec
       Festival, 2019" – the recording session's; "Album produced 2019", "Produced by Ann Lee 2019", "Produktion: Ann Lee, 2019" – the production's, no
       concert; "Concert recorded and produced by Ann Lee 2019" – both, joined (D020).
    C) Discogs: notes "Concert produced by Grec Festival de Barcelona 2019." and "Recorded: July 11th, 2019 at Casa Verda.", "Producer [Concert Produced
       By]" Fest Sol and "Producer" Agu Ferr – "Apply": Fest Sol's producer row 2019, Agu Ferr's none; Dan Malvo's alto saxophone 2019-07-11 (D029: the
       text has a date of the recording).
       The notes' own credit "Concert produced by Grec Festival de Barcelona" names the concert too: its producer row 2019.
    D) Neighbour: "Concert production 2019." (no producer named) and both only "Producer" – both 2019.
    E) Neighbour (D029): the notes only "Concert produced by Ann Lee, 2019." – the producers of the concert (Ann Lee of the notes, Fest Sol) 2019, Agu Ferr
       none, the alto saxophone 2019 too."""
    import os
    import subprocess
    node = r"""
global.localStorage = { getItem: (k) => (k === 'dci-rules-off' ? process.env.DCI_OFF || null : null), setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
console.log(JSON.stringify(JSON.parse(process.argv[2]).map((t) => m.findDates(t).map((d) => [d.hint || '', d.hints || [], !!d.concert]))));
"""
    YES = ['Concert produced by Grec Festival de Barcelona 2019', 'Concert production: Ann Lee, 2019', 'Production of the concert: Ann Lee, 2019',
           'Show produced by Ann Lee 2019', 'Konzert produziert von Ann Lee, 2019', 'Konzertproduktion: Ann Lee 2019', 'Produktion des Konzerts: Ann Lee 2019',
           'Concierto producido por Ann Lee en 2019', 'Producción del concierto: Ann Lee, 2019', 'Concert produit par Ann Lee en 2019',
           'Production du concert : Ann Lee, 2019', 'Concerto prodotto da Ann Lee nel 2019', 'Produzione del concerto: Ann Lee, 2019']
    NO_REC = ['Recorded at the concert produced by Ann Lee, 2019', 'Recorded at Abbey Road, produced by George Martin, 12 March 1969', 'Live concert at Grec Festival, 2019']
    NO_PROD = ['Album produced 2019', 'Produced by Ann Lee 2019', 'Produktion: Ann Lee, 2019']
    BOTH = ['Concert recorded and produced by Ann Lee 2019']
    out = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(YES + NO_REC + NO_PROD + BOTH)], capture_output=True, text=True,
                         env={**os.environ, 'DCI_OFF': '[]'})
    if out.returncode:
        print(out.stderr[-1500:])
        print('Ergebnis: FEHLER (Node)')
        return False
    got = json.loads(out.stdout)
    for t, r in zip(YES + NO_REC + NO_PROD + BOTH, got):
        print('  ', t, '→', r)
    g = iter(got)
    results = [all(next(g) == [['production', [], True]] for _ in YES)]
    results.append(all(next(g) == [['performance', [], False]] for _ in NO_REC) and all(next(g) == [['production', [], False]] for _ in NO_PROD)
                   and next(g) == [['production', ['performance', 'production'], False]])
    print('A)', results[0], '| B)', results[1])
    PEOPLE = [['Dan Malvo', 'Alto Saxophone', 5101], ['Fest Sol', 'Producer [Concert Produced By]', 5104], ['Agu Ferr', 'Producer', 5105]]
    REC = 'Concert produced by Grec Festival de Barcelona 2019.\nRecorded: July 11th, 2019 at Casa Verda.'

    def steps(pg):
        _via_apply(pg)
        return {'rows': [x for x in pg.evaluate(VIA_ROWS) if x.split(' | ')[0] in ('Dan Malvo', 'Fest Sol', 'Agu Ferr', 'Grec Festival de Barcelona', 'Ann Lee')]}
    c = _via348(REC, PEOPLE, steps=steps)
    d = _via348('Concert production 2019.\nRecorded: July 11th, 2019 at Casa Verda.', [PEOPLE[0], ['Fest Sol', 'Producer', 5104], PEOPLE[2]], steps=steps)
    e = _via348('Concert produced by Ann Lee, 2019.', PEOPLE, steps=steps)
    print('C)', c['rows'])
    results.append(sorted(c['rows']) == ['Agu Ferr | producer | recording | ', 'Dan Malvo | alto saxophone | recording | 2019-07-11', 'Fest Sol | producer | recording | 2019',
                                         'Grec Festival de Barcelona | producer | recording | 2019'])
    print('D)', d['rows'])
    results.append(sorted(d['rows']) == ['Agu Ferr | producer | recording | 2019', 'Dan Malvo | alto saxophone | recording | 2019-07-11', 'Fest Sol | producer | recording | 2019'])
    print('E)', e['rows'])
    results.append(sorted(e['rows']) == ['Agu Ferr | producer | recording | ', 'Ann Lee | producer | recording | 2019', 'Dan Malvo | alto saxophone | recording | 2019',
                                         'Fest Sol | producer | recording | 2019'])
    errs = c['errs'] + d['errs'] + e['errs']
    print('Fehler:', errs)
    results.append(not errs)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_pooldelrows3348():
    """Credits Importer 3.348.0 (collected item F-POOLDELROWS, decided 2026-12-18; rules S948, S959 extended; S596) – Discogs notes "Recorded: July 11th,
    2019 at Casa Verda." and "Overdubs recorded: August 2nd, 2019." (own test data), "Apply" (each row split into one for each day), Dan Malvo's
    saxophones put on the release level with ⑃ (a row for each day and instrument), Lia Marte's first drums row given a date typed (2019-09-01), the
    studio Abbey Road given the August date from the pool by hand:
    A) August deleted from the pool ("Delete" in its window): Dan's rows on the release for it gone (one for each instrument left, July), Bo Grey's bass
       one row again (July), Lia's typed date stays, the studio without a date; the matrix without its cell; the message "… deleted – from 6 rows as
       well; ↶ …" (until 3.347.0 every row kept "2019-08-02").
    B) "↶" in the bar of the matrix ("↶ Delete"): August in the pool again, the rows as before.
    C) S948 off: the rows keep "2019-08-02" as a date of their own, as until 3.347.0."""
    NOTES = 'Recorded: July 11th, 2019 at Casa Verda.\nOverdubs recorded: August 2nd, 2019.'
    PEOPLE = [['Dan Malvo', 'Alto Saxophone, Baritone Saxophone', 5101], ['Bo Grey', 'Bass', 5102], ['Lia Marte', 'Drums', 5103]]
    CELLS = "document.querySelectorAll('.dci-dm-col[data-dmcol=performance] .dci-dm-cell').length"
    OPEN = "(() => { const t = document.querySelector('.dci-pools-toggle'); if (t && t.getAttribute('aria-expanded') === 'false') t.click(); })()"
    MSG = "[...document.querySelectorAll('.dci-msg, [data-el=messages] li, .dci-messages li')].map(x => x.textContent.trim()).filter(t => /deleted – from/.test(t)).slice(0, 1)"

    def steps(off):
        def run(pg):
            _via_apply(pg)
            _via_insts(pg, 'Dan Malvo')
            pid = pg.evaluate("window.__S.datePool.find(p => p.begin.month === 8).id")
            pg.evaluate("""(id) => { const S = window.__S; const d = S.datePool.find(p => p.id === id);
              const lia = S.rows.find(r => (S.artists.get(r.artistKey) || {}).name === 'Lia Marte' && r.date && r.date.bm == 7); lia.date = { by: '2019', bm: '9', bd: '1', mx: false };
              const ar = S.rows.find(r => (S.artists.get(r.artistKey) || {}).name === 'Abbey Road Studios'); ar.date = { by: '2019', bm: '8', bd: '2', poolId: id, mx: false }; window.__dciDraw && window.__dciDraw(); }""", pid)
            o = {'r0': pg.evaluate(VIA_ROWS)}
            _via_click(pg, OPEN)
            o['c0'] = pg.evaluate(CELLS)
            _via_click(pg, "(id => [...document.querySelectorAll('[data-act=pool-edit]')].find(x => x.dataset.id === id && !x.dataset.cell).click())(%r)" % pid)
            _via_click(pg, "document.querySelector('[data-el=form-pop] [data-act=pool-remove]').click()")
            o['r1'] = pg.evaluate(VIA_ROWS)
            o['msg'] = pg.evaluate(MSG)
            o['pool1'] = pg.evaluate("window.__S.datePool.map(p => p.begin.month)")
            _via_click(pg, OPEN)
            o['c1'] = pg.evaluate(CELLS)
            if not off:
                o['undo'] = pg.evaluate("(() => { const b = document.querySelector('[data-act=dm-undo]'); return b ? [b.disabled, b.textContent.trim()] : null; })()")
                _via_click(pg, "document.querySelector('[data-act=dm-undo]').click()")
                o['r2'] = pg.evaluate(VIA_ROWS)
                o['pool2'] = pg.evaluate("window.__S.datePool.map(p => p.begin.month)")
            return o
        return run
    on = _via348(NOTES, PEOPLE, steps=steps(False))
    off = _via348(NOTES, PEOPLE, off=('S948',), steps=steps(True))
    pick = lambda rows, *names: sorted(x for x in rows if x.split(' | ')[0] in names)  # noqa: E731
    print('Vorher:', pick(on['r0'], 'Dan Malvo', 'Bo Grey', 'Lia Marte', 'Abbey Road Studios'), on['c0'])
    print('A)', pick(on['r1'], 'Dan Malvo', 'Bo Grey', 'Lia Marte', 'Abbey Road Studios'), on['c1'], on['msg'], on['pool1'])
    results = [pick(on['r1'], 'Dan Malvo') == ['Dan Malvo | alto saxophone | release | 2019-07-11', 'Dan Malvo | instrument | recording | 2019-07-11',
                                               'Dan Malvo | saxophone | release | 2019-07-11']
               and pick(on['r1'], 'Bo Grey') == ['Bo Grey | bass | recording | 2019-07-11']
               and 'Lia Marte | drums (drum set) | recording | 2019-09-01' in on['r1'] and not any('2019-08-02' in x for x in on['r1'])
               and pick(on['r1'], 'Abbey Road Studios') == ['Abbey Road Studios | recorded at | recording | ']
               and on['c0'] == 2 and on['c1'] == 1 and on['pool1'] == [7] and len(on['msg']) == 1 and 'from 6 rows as well' in on['msg'][0]]
    print('B)', on.get('undo'), pick(on.get('r2') or [], 'Dan Malvo', 'Bo Grey', 'Abbey Road Studios'), on.get('pool2'))
    results.append(on.get('undo') == [False, '↶ Delete'] and on.get('r2') == on['r0'] and on.get('pool2') == [7, 8])
    print('C) aus:', pick(off['r1'], 'Dan Malvo', 'Bo Grey', 'Abbey Road Studios'), off['msg'])
    results.append(sum('2019-08-02' in x for x in off['r1']) == 6 and not off['msg'])
    errs = on['errs'] + off['errs']
    print('Fehler:', errs)
    results.append(not errs)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


run_cases(globals())
