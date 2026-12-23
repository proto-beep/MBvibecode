"""Texts, part 1: a pasted text, the rules for free texts, lists of names, "credited as", distribution (Credits Importer 3.31.1: the tests of this topic as cases, collected item 103).

Cases: freetext, textrules, names, textcredit, distrib, playedby (3.34.19), instrguess (3.34.20, 3.34.27), voicetech (3.34.25), unknownask (3.34.26, 3.34.27), casenote (3.34.28, 3.35.2), casephrase (3.35.2), guests (3.37.2), typonote (3.37.13), stacked (3.38.7), withline (3.38.17, 3.39.2), cloudpond (3.38.18, 3.39.2), booklets (3.39.8), initialsmemo (3.39.8) – each the former smoke/t_<case>.py, unchanged; `python3 t_text_basics.py <case> …` runs only those."""
import json
import harness as H  # noqa: F401 – used by the cases
H.NO_ANIM = True  # [3.77.0] (Z-FLK) reading and mapping: no transitions or animations to wait for
from caserun import run_cases, sync_playwright  # noqa: F401 – the shared browser


def case_freetext():
    """Import 3.2.0 (E1): credits from a pasted text. "Paste text …" opens a field for the text and where it is from;
    "Read text" makes it the source. Lines become rows: "Name – instrument", "Name: roles", "Role: names",
    "Written by A, mixed by B" (two clauses), "Recorded live at Place, City, date by Name" (a person and a place),
    "Mastered by A at Studio", "Tracks 3–4: Strings arranged by Z" (tracks, "Arranged By [Strings]"),
    "Published by X (1, 3)" (a company for tracks 1 and 3), "℗ 2019 Label"; a line without credits is listed as not
    recognized ([3.21.0] thanks: listed apart as left out on purpose). Names have no links: MusicBrainz entries of the same name are only suggested (dashed, yellow), a click
    assigns one ([3.37.1] Writer W, composer of "Song One" in MusicBrainz, marked "in this release: …", E5a; [3.278.0] with S242 on as by
    default he is linked, "found in this release"). Track lists are not
    read again as notes (S022). The edit note names the text's origin."""
    import re

    H.attr(9120, 'trumpet', 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    TEXT = """Peter Evans – trumpet
Bass Man: bass, vocals
Guitar: Guitar Guy, Nobody Known
Written by Writer W, mixed by Jane Roe
Recorded live at Abbey Road Studios, London, 12 May 2019 by John Doe
Mastered by Jane Roe at Mastering House
Tracks 3–4: Strings arranged by Writer Z
Artwork: Max Mustermann
Published by Pub Co (1, 3)
℗ 2019 Sony
Thanks to everyone who came."""
    ROWS = """(() => [...document.querySelectorAll('section.dci-group')].map(g => [(g.querySelector('.dci-gname strong').dataset.name || g.querySelector('.dci-gname strong').textContent.trim()),
  [...g.querySelectorAll('tr.dci-row')].map(tr => { const t = tr.querySelector('[data-f=type]'); const p = tr.querySelector('[data-f=primary]');
    return [tr.querySelector('.dci-drole').dataset.raw.trim(), t ? (t.options[t.selectedIndex] || {}).text : '', p ? p.value : '',
      (tr.querySelector('[data-tcount]') || { textContent: '' }).textContent.trim()]; }),
  [...g.querySelectorAll('[data-act=name-use]')].map(b => b.textContent.trim())]))()"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.evaluate("localStorage.setItem('dci-rules-off', JSON.stringify(['D023', 'S046', 'D026', 'S114', 'S155', 'S160']))")  # ([3.278.0] F-TESTSWITCH: S242 on as by default; [3.144.0] off: names only suggested)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 500)
        # A) paste the text
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', TEXT)
        pg.fill('[data-f=text-origin]', 'Booklet')
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.settle(pg, 800)
        groups = {g[0]: g for g in pg.evaluate(ROWS)}
        for name, g in groups.items():
            print('   ', name, '|', g[1], '| Vorschläge:', g[2])
        src = pg.evaluate("document.querySelector('[data-el=source]').innerText.replace(/\\s+/g, ' ').slice(0, 120)")
        unrec = pg.evaluate("[...document.querySelectorAll('.dci-unrec li')].map(li => li.textContent)")
        ign = pg.evaluate("[...document.querySelectorAll('.dci-ignored li .dci-ign-text')].map(li => li.textContent)")
        print('A) Quelle:', src, '| nicht erkannt:', unrec, '| ausgelassen:', ign)
        roles = lambda name: [r[0] for r in groups.get(name, ['', [], []])[1]]
        ok_a = 'Text: Booklet' in src and unrec == [] and ign == ['Thanks to everyone who came.'] \
            and roles('Peter Evans') == ['trumpet'] and roles('Bass Man') == ['bass', 'vocals'] \
            and roles('Guitar Guy') == ['Guitar'] and roles('Nobody Known') == ['Guitar'] \
            and roles('John Doe') == ['Recorded live By'] and sorted(roles('Jane Roe')) == ['Mastered By', 'Mixed By'] \
            and roles('Max Mustermann') == ['Artwork'] and 'Abbey Road Studios' in groups and 'Mastering House' in groups and 'Sony' in groups
        # B) the work level: writer W, arranger Z on tracks 3–4, publisher Pub Co on tracks 1 and 3
        cols = pg.evaluate("""(() => { const out = {}; document.querySelectorAll('.dci-matrix th[data-colhead]').forEach((th) => {
      const name = (th.querySelector('.dci-mx-colname .dci-mblink, .dci-mx-colname strong') || {}).textContent.replace(/^MB/, '').trim();
      if (out[name]) return;
      out[name] = [...document.querySelectorAll(`.dci-mx-cell[data-col="${th.dataset.colhead}"]`)].filter(c => c.classList.contains('dci-mx-on'))
        .map(c => (Number(c.closest('tr').dataset.work) + 1) + (c.classList.contains('dci-mx-sugg') ? 's' : '')); }); return out; })()""")
        print('B) Werk-Matrix:', {k: v for k, v in cols.items() if k in ('Writer W', 'Writer Z', 'Pub Co')})
        ok_b = cols.get('Writer W') == ['1', '2', '3', '4'] and cols.get('Writer Z') == ['3', '4'] and cols.get('Pub Co') == ['1', '3']
        # C) names: suggestions only; a click assigns
        sugg = {k: v[2] for k, v in groups.items() if v[2]}
        status = pg.evaluate("[...document.querySelectorAll('section.dci-group')].filter(g => (g.querySelector('.dci-gname strong').dataset.name || g.querySelector('.dci-gname strong').textContent.trim()) === 'Bass Man').map(g => g.className)[0]")
        look = pg.evaluate("(() => { const b = document.querySelector('[data-act=name-use]'); const s = getComputedStyle(b); return [s.borderTopStyle, s.backgroundColor]; })()")
        bm = pg.evaluate("[...document.querySelectorAll('section.dci-group')].find(g => (g.querySelector('.dci-gname strong').dataset.name || g.querySelector('.dci-gname strong').textContent.trim()) === 'Bass Man').dataset.group")
        pg.click(f'section[data-group="{bm}"] [data-act=name-use]'); H.settle(pg, 300)
        after = pg.evaluate(f"document.querySelector('section[data-group=\"{bm}\"]').className")
        link = pg.evaluate(f"(document.querySelector('section[data-group=\"{bm}\"] .dci-mblink') || {{}}).href || ''")
        print('C) Vorschläge:', sugg, '| Bass Man vorher:', status, '| Stil:', look, '| nach Klick:', after, link)
        # ([3.278.0] F-TESTSWITCH: S242 on as by default – Writer W, the composer of "Song One" in this release, is linked by the name, not suggested)
        ww = pg.evaluate("(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => (x.querySelector('.dci-gname strong').dataset.name || x.querySelector('.dci-gname strong').textContent.trim()) === 'Writer W'); return [(g.querySelector('.dci-mblink') || {}).href || '', /found in this release/.test(g.textContent)]; })()")
        print('   Writer W:', ww)
        ok_c = sugg.get('Bass Man') == ['Bass Man'] and 'Writer W' not in sugg and '/artist/' in ww[0] and ww[1] and 'Peter Evans' not in sugg and 'dci-st-missing' in status \
            and look == ['dashed', 'rgb(255, 248, 219)'] and 'dci-st-manual' in after and link.endswith(H.ARTISTS[3001][0]) \
            and any('Sony' in k for k in sugg) and any('Abbey Road' in k for k in sugg)
        # D) staging: the edit note names the text's origin
        H.stage_click(pg, least=3500)
        pg.evaluate("document.querySelectorAll('.dci-subdlg button').forEach(b => { if (/^no$|nein|not now/i.test(b.textContent.trim())) b.click(); })")
        note = pg.evaluate("document.getElementById('edit-note-text').value")
        added = pg.evaluate("MB.relationshipEditor.state.added.filter(r => r.entity0 && r.entity0.name === 'Bass Man').length")
        print('D) Notiz:', [l for l in note.splitlines() if l.startswith('Source') or 'from a pasted text' in l], '| Bass Man vorgemerkt:', added)
        ok_d = 'Source: Booklet' in note.splitlines() and any('from a pasted text (' in l for l in note.splitlines()) and added >= 1
        results += [ok_a, ok_b, ok_c, ok_d]
        print('Fehler:', errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_textrules():
    """Import 3.14.0: rules for free credits texts (any source: a pasted text, Bandcamp credits).
    A) "Music played and recorded by X in March and April 2025" → X played by (performer) and recorded by; the time is cut
       off the name. "Mixed and mastered by X in May 2025" → mixed by, mastered by. "Layout by X" (the role is "Layout").
       "Photography Sam Lee" (a role, then a name, no separator); "mastering john doe" (small letters).
    B) The dates: "March and April 2025" is one period 2025-03 – 2025-04; "May 2025".
    C) "A Northern Echo release." is left out (not listed as not recognized); prose stays not recognized; [3.21.0] thanks are
       listed apart as left out on purpose.
    D) "Music and artwork of this release were entirely created by a (cat assisted) human. No AI tools were used.": no name
       – the release's artist is offered for music and artwork, as its own entry with a suggestion; nothing is assigned."""
    JR = H.uid('dddddddd', 60)
    H.RELEASE_AC[:] = [(JR, 'Jane Roe', 'Jane Roe', '')]
    H.MB_SEARCH['artist'] = [{'id': JR, 'name': 'Jane Roe', 'disambiguation': '', 'score': 100}]
    TEXT = """Music played and recorded by Jane Roe in March and April 2025.

Mixed and mastered by Jane Roe in May 2025.

Photography Sam Lee.
Layout by Jane Roe.
mastering john doe

Music and artwork of this release were entirely created by a (cat assisted) human. No AI tools were used.

A Northern Echo release.
We had a great time together
Thanks to the cat for keeping us company"""
    GROUPS = """(() => [...document.querySelectorAll('section.dci-group')].map(g => [(g.querySelector('.dci-gname strong').dataset.name || g.querySelector('.dci-gname strong').textContent.trim()),
  [...g.querySelectorAll('tr.dci-row .dci-drole')].map(x => x.dataset.raw),
  // 3.15.2: the explanation of the suggestions is the stack's tooltip
  (g.querySelector('.dci-sugg-stack') || {}).title || '',
  [...g.querySelectorAll('[data-act=name-use]')].map(b => b.dataset.mbid), g.className.match(/dci-st-(\\w+)/)[1]]))()"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', TEXT)
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.settle(pg, 800)
        g = pg.evaluate(GROUPS)
        for x in g:
            print('   ', x)
        unrec = pg.evaluate("[...document.querySelectorAll('.dci-unrec li')].map(li => li.textContent)")
        ign = pg.evaluate("[...document.querySelectorAll('.dci-ignored li .dci-ign-text')].map(li => li.textContent)")
        pool = pg.evaluate(f"JSON.parse(localStorage.getItem('dci-date-pool:{H.REL}') || '[]').map(d => [JSON.stringify(d.begin), JSON.stringify(d.end)].join(' '))")
        print('   nicht erkannt:', unrec, '| ausgelassen:', ign)
        print('   Pool:', pool)
        named = [x for x in g if x[0] == 'Jane Roe' and 'gives no name' not in x[2]]
        ok_a = bool(named) and named[0][1] == ['Played By', 'Recorded By', 'Mixed By', 'Mastered By', 'Layout'] \
            and ['Sam Lee', ['Photography By']] in [x[:2] for x in g] and ['John Doe', ['Mastering']] in [x[:2] for x in g]  # ([3.146.0] S254: a name in small letters in the usual spelling)
        ok_b = '{"year":2025,"month":3,"day":null} {"year":2025,"month":4,"day":null}' in pool and '{"year":2025,"month":5,"day":null} {"year":2025,"month":5,"day":null}' in pool
        ok_c = unrec == ['We had a great time together'] and ign == ['Thanks to the cat for keeping us company']
        ph = [x for x in g if x[0] == 'Jane Roe' and 'gives no name' in x[2]]
        ok_d = bool(ph) and 'a human' in ph[0][2] and ph[0][3] == [JR] and ph[0][4] == 'missing' and ph[0][1] == ['Artwork']
        mark = pg.evaluate("[...document.querySelectorAll('.dci-sugg-stack [data-act=name-use] .dci-similar')].map(x => x.textContent)")
        print('   Marken an Vorschlägen:', mark)
        ok_d = ok_d and 'release artist' in mark
        works = pg.evaluate("[...document.querySelectorAll('[data-el=works] .dci-mx-colhead, [data-el=works] th')].map(x => x.textContent.replace(/\\s+/g, ' ').trim()).filter(t => /Jane Roe/.test(t))")
        print('   Werke-Matrix (Jane Roe):', works[:2])
        print('A)', ok_a, '| B)', ok_b, '| C)', ok_c, '| D)', ok_d)
        results += [ok_a, ok_b, ok_c, ok_d, bool(works)]
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_names():
    """Import 3.6.0: lists of instruments and names in a text, as Bandcamp writes them (example: "The Swiftest Traveler",
    trost records).
    A) "Torben Snekkestad: tenor & soprano sax, trumpet and clarinet" – the shared word "sax" goes to "tenor" too: tenor
       saxophone, soprano saxophone, trumpet, clarinet. "acoustic & electric guitar" likewise; "bass & electric guitar" stays
       two instruments (bass is no modifier).
    B) A list with a part it does not know: the known roles are taken, the line is listed as not recognized with the
       unknown part ("Barry Guy – double bass, sticks-and-stones" → double bass; "? “sticks-and-stones”"). [3.34.26] The unknown
       part is a row of its own that asks (137d) – here, without "other instruments" and similar ones, miscellaneous support.
    C) Name suggestions: accents do not count ("Agusti Fernández" → MB "Agustí Fernández", same name); a middle name more
       or less is a similar name, marked as such ("Barry Guy" → MB "Barry John Guy"); nothing is assigned by itself."""
    for i, n in [(9120, 'trumpet'), (9121, 'clarinet'), (9122, 'tenor saxophone'), (9123, 'soprano saxophone')]:
        H.attr(i, n, 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.MB_SEARCH['artist'] = [
        {'id': H.uid('dddddddd', 50), 'name': 'Agustí Fernández', 'disambiguation': 'pianist', 'score': 100},
        {'id': H.uid('dddddddd', 51), 'name': 'Barry John Guy', 'disambiguation': 'bassist', 'score': 100},
        {'id': H.uid('dddddddd', 52), 'name': 'Torben Snekkestad', 'disambiguation': '', 'score': 100},
    ]
    TEXT = """Torben Snekkestad: tenor & soprano sax, trumpet and clarinet
Agusti Fernández – piano
Barry Guy – double bass, sticks-and-stones
Gene Pick – acoustic & electric guitar
Bo Strum – bass & electric guitar"""
    ROWS = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group')].map(g => [(g.querySelector('.dci-gname strong').dataset.name || g.querySelector('.dci-gname strong').textContent.trim()),
  [[...g.querySelectorAll('tr.dci-row')].map(tr => { const p = tr.querySelector('[data-f=primary]'); return p ? p.value : tr.querySelector('.dci-drole').dataset.raw.trim(); }),
   [...g.querySelectorAll('[data-act=name-use]')].map(b => b.textContent.replace(/\\s+/g, ' ').trim()), g.className.match(/dci-st-(\\w+)/)[1]]])))()"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', TEXT)
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.settle(pg, 800)
        g = pg.evaluate(ROWS)
        unrec = pg.evaluate("[...document.querySelectorAll('.dci-unrec li')].map(li => li.textContent)")
        for k, v in g.items():
            print('   ', k, v)
        print('   nicht erkannt:', unrec)
        # A) shared instrument word
        ok_a = g['Torben Snekkestad'][0] == ['tenor saxophone', 'soprano saxophone', 'trumpet', 'clarinet'] \
            and g['Gene Pick'][0] == ['acoustic guitar', 'electric guitar'] and g['Bo Strum'][0] == ['bass', 'electric guitar']
        results.append(ok_a)
        # B) partly known
        # [3.34.26] the unknown part a row of its own that asks (137d; here no "other instruments": miscellaneous support)
        ok_b = g['Barry Guy'][0] == ['double bass', 'sticks-and-stones'] and unrec == []
        results.append(ok_b)
        # C) name suggestions
        sim = pg.evaluate("(() => { const b = [...document.querySelectorAll('[data-act=name-use]')].find(x => /Barry John Guy/.test(x.textContent)); return b ? [b.title, !!b.querySelector('.dci-similar')] : null; })()")
        print('   ähnlich:', sim)
        ok_c = g['Agusti Fernández'][1] == ['Agustí Fernández (pianist)'] and g['Barry Guy'][1] == ['Barry John Guy (bassist) similar name'] \
            and g['Torben Snekkestad'][1] == ['Torben Snekkestad'] and all(v[2] == 'missing' for v in g.values()) \
            and sim and sim[1] and 'similar name' in sim[0].lower()
        results.append(ok_c)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_textcredit():
    """Credits Importer 3.28.4: "credited as" from a text, the design of a part of the package, joined design tasks
    (collected items 83, 84 and the maintainer's answers of 2026-10-24 19:33).
    A) Discogs: "Cover Design", "Design [Sleeve]", "Artwork [Cover Design]", "Booklet Design", "Package Design" are design
       credited "cover design", "sleeve design", "cover design", "booklet design", "package design" (S037).
    B) "Artwork [Design And Layout]": one row design credited "design and layout" (both tasks are design; S033) – not two;
       "Artwork [Logo Og Kunst]" stays two rows (design "logo", artwork "art"). Both name S033 at the row.
    C) The field "Artist credit for all roles": empty for "VALFAR" (only the case differs from Valfar), "M. Mann" for Master
       Mann.
    D) A pasted text: "Produced by Jane Roe" linked to the suggestion Jane A. Roe → credited "Jane Roe" (as in the text,
       S036); "Mixed by JOHN DOE" linked to John Doe → no "credited as" (only the case differs, S031); the row names S036.
       [3.38.12] (F-4, S060) "JOHN DOE" is "John Doe" from the start (the row names S060)."""
    H.lt(1202, '1d4c0b5b-0000-4000-8000-000000001202', 'artwork', 'artist', 'release', (1, 1150))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    CREDITS = [('Cover Guy', 'Cover Design', 3031, ''), ('Sleeve Guy', 'Design [Sleeve]', 3032, ''), ('Art Guy', 'Artwork [Cover Design]', 3033, ''),
               ('Booklet Guy', 'Booklet Design', 3034, ''), ('Pack Guy', 'Package Design', 3035, ''), ('Lay Guy', 'Artwork [Design And Layout]', 3036, ''),
               ('Kunst Guy', 'Artwork [Logo Og Kunst]', 3037, ''), ('Valfar', 'Vocals', 3015, 'VALFAR'), ('Master Mann', 'Mastered By', 3012, 'M. Mann')]
    for n, r, i, anv in CREDITS:
        H.ARTISTS[i] = (H.uid('dddddddd', i - 2990), n)
    orig = H.discogs_release


    def rel():
        d = orig()
        d['extraartists'] = [{'name': n, 'anv': anv, 'role': r, 'tracks': '', 'id': i, 'join': ''} for n, r, i, anv in CREDITS]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d


    H.discogs_release = rel
    JANE, JOHN = H.uid('dddddddd', 80), H.uid('dddddddd', 81)
    H.MB_SEARCH['artist'] = [{'id': JANE, 'name': 'Jane A. Roe', 'disambiguation': '', 'score': 100, 'aliases': []},
                             {'id': JOHN, 'name': 'John Doe', 'disambiguation': '', 'score': 100, 'aliases': []}]
    ROWS = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group')].map(g => [(g.querySelector('.dci-gname strong').dataset.name || g.querySelector('.dci-gname strong').textContent.trim()),
  { all: (g.querySelector('[data-f=artist-credit-all]') || {}).value, rows: [...g.querySelectorAll('tr.dci-row')].map(tr => { const t = tr.querySelector('[data-f=type]');
    const c = tr.querySelector('[data-f=role-credit]'); const cr = tr.querySelector('[data-f=credit]');
    return [tr.querySelector('.dci-drole').dataset.raw.trim(), t ? (t.options[t.selectedIndex] || {}).text : '', c ? c.value : '-', cr ? cr.value : '-',
      [...tr.querySelectorAll('.dci-ruleid')].map(b => b.textContent.trim())]; }) }])))()"""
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
        g = pg.evaluate(ROWS)
        for k, v in g.items():
            print('   ', k, v)
        first = lambda n: (g.get(n) or {'rows': [['', '', '', '', []]]})['rows'][0]
        # A)
        a1 = [first(n)[1:3] for n in ('Cover Guy', 'Sleeve Guy', 'Art Guy', 'Booklet Guy', 'Pack Guy')]
        print('A) Design-Teile:', a1)
        results.append(a1 == [['design', 'cover design'], ['design', 'sleeve design'], ['design', 'cover design'], ['design', 'booklet design'], ['design', 'package design']]
                       and all('S037' in first(n)[4] for n in ('Cover Guy', 'Sleeve Guy', 'Booklet Guy')))
        # B)
        lay, kunst = g.get('Lay Guy')['rows'], g.get('Kunst Guy')['rows']
        print('B) Design And Layout:', lay, '| Logo Og Kunst:', [x[:3] for x in kunst])
        results.append(len(lay) == 1 and lay[0][:3] == ['Artwork [Design And Layout]', 'design', 'design and layout'] and 'S033' in lay[0][4]
                       and [x[:3] for x in kunst] == [['Design [Logo]', 'design', 'logo'], ['Artwork [Art]', 'artwork', 'art']])
        # C)
        c1 = [g.get('Valfar')['all'], g.get('Master Mann')['all'], first('Valfar')[3]]
        print('C) Feld „für alle Rollen“ – Valfar, Master Mann; credited as Valfar:', c1)
        results.append(c1 == ['', 'M. Mann', ''])
        # D) a pasted text
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', 'Produced by Jane Roe\nMixed by JOHN DOE')
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.settle(pg, 1500)
        for name, mbid in [('Jane Roe', JANE), ('John Doe', JOHN)]:
            # [3.32.2] an entry with a name variation shows it in its head ("C. Allen*"); its name is in data-name
            key = pg.evaluate("(n) => [...document.querySelectorAll('section.dci-group')].find(s => { const x = s.querySelector('.dci-gname strong'); return (x.dataset.name || x.textContent.trim()) === n; }).dataset.group", name)
            sec = f'section.dci-group[data-group="{key}"]'
            pg.locator(f'{sec} [data-act=name-use][data-mbid="{mbid}"]').first.click()
            H.settle(pg, 800)
        e = pg.evaluate(ROWS)
        d1 = [(e.get('Jane Roe') or {'rows': [[]]})['rows'][0], (e.get('John Doe') or {'rows': [[]]})['rows'][0]]
        print('D) Text:', d1)
        results.append(d1[0][3] == 'Jane Roe' and 'S036' in d1[0][4] and d1[1][3] == '' and 'S060' in d1[1][4])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_distrib():
    """Credits Importer 3.17.3: "Distribution - !K7" and its variants (T028) – a label that distributes the release.
    A) In Node: "Distribution - X", "Distribution: X", "Distribution by X", "Distributor: X", "Distributed by X",
       "Distributed through X", "Vertrieb: X", "Vertrieben durch X", "Distribución: X", "Distribuido por X", "Distribué par X"
       all give the company X with the role "Distributed By"; "Distribution of the songs was slow." gives nothing.
    B) In the dashboard (a pasted text): "!K7" is an entry for a label with the row "Distributed By" (label → release
       "distributed", release level); the MusicBrainz label of that name is only suggested."""
    import json
    import subprocess

    H.lt(361, 'c74dee45-3f43-4b5e-9a5c-6e0a1b2c3d61', 'distributed', 'label', 'release', ())
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.MB_SEARCH.setdefault('label', []).append({'id': H.uid('eeeeeeee', 77), 'name': '!K7', 'aliases': []})
    LINES = ['Distribution - !K7', 'Distribution: !K7 Records', 'Distribution by !K7', 'Distributor: Rough Trade', 'Distributed by !K7',
             'Distributed through The Orchard', 'Vertrieb: Indigo', 'Vertrieben durch Indigo', 'Distribución: Altafonte',
             'Distribuido por Altafonte', 'Distribué par Pias', 'Distribution of the songs was slow.']
    NODE = r"""
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const isCompanyRole = (r) => /distributed by/i.test(r);
const isRole = (r) => /^(Distributed By)$/i.test(r);
const out = JSON.parse(process.argv[2]).map((t) => {
  const r = m.SOURCES.text.parse(t, { isRole, isCompanyRole, resolveTracks: () => null });
  return [t, r.companies.map((c) => [c.who.name, c.role]), r.credits.length, r.unrecognized.length];
});
console.log(JSON.stringify(out));
"""
    results = []
    js = subprocess.run(['node', '-e', NODE, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(LINES)], capture_output=True, text=True)
    if js.returncode:
        print(js.stderr[-1500:])
    got = json.loads(js.stdout) if not js.returncode else []
    for line, comps, ncred, nunrec in got:
        print('A)', line, '→', comps, '| Credits', ncred, '| nicht erkannt', nunrec)
    want = ['!K7', '!K7 Records', '!K7', 'Rough Trade', '!K7', 'The Orchard', 'Indigo', 'Indigo', 'Altafonte', 'Altafonte', 'Pias']
    results.append(len(got) == len(LINES) and all(g[1] == [[w, 'Distributed By']] for g, w in zip(got, want)) and got[-1][1] == [] and got[-1][3] == 1)

    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    ENTRY = """(() => { const g = [...document.querySelectorAll('section.dci-group')].find(s => (s.querySelector('.dci-gname strong').dataset.name || s.querySelector('.dci-gname strong').textContent.trim()) === '!K7');
  if (!g) return null; const tr = g.querySelector('tr.dci-row'); const sel = tr.querySelector('[data-f=type]'); const lv = tr.querySelector('[data-act=level][aria-pressed=true]');
  return [tr.querySelector('.dci-drole').dataset.raw.trim(), sel ? sel.options[sel.selectedIndex].textContent.trim() : '', lv ? lv.dataset.level : '',
    g.className.match(/dci-st-(\\w+)/)[1], g.querySelectorAll('[data-act=name-use]').length]; })()"""
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', 'Distribution - !K7')
        pg.click('[data-act=text-load]')
        H.wait_for(pg, f"{LOGS}.filter(x => /Import complete/.test(x)).length >= 2", 60)
        H.settle(pg, 1500)
        e = pg.evaluate(ENTRY)
        print('B) Eintrag !K7:', e)
        results.append(e is not None and e[0] == 'Distributed By' and 'distributed' in e[1] and e[2] == 'release' and e[3] != 'linked' and e[4] >= 1)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


GK_TEXT = """Electric guitar
Acoustic guitar
Electric bass
Drums
Piano
Organ
Keyboards
Trumpet
Clarinet
Marimba
Shaker
Tambourine
Bongo
Melodica
Chaims
Whistle
Woodblock
Cowbell
Buddha machine
Voice

are played, mixed and produced by Go Kurosawa

Recorded in Guruguru Brain studio, Rotterdam, 2024 January - July"""
# instruments of MusicBrainz for the text of Go Kurosawa (3.34.19, 3.34.20)
GK_INSTRUMENTS = [(9110, 'organ'), (9111, 'keyboard'), (9140, 'trumpet'), (9112, 'clarinet'), (9113, 'marimba'), (9114, 'shaker'), (9115, 'tambourine'),
                  (9116, 'bongos'), (9117, 'melodica'), (9118, 'whistle'), (9119, 'wood block'), (9120, 'cowbell'), (9121, 'chimes'), (9122, 'wind chimes'),
                  (9123, 'tubular bells')]
GK_ROWS = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(), {
  kind: (g.className.match(/dci-kind-(\\w+)/) || [])[1], head: g.querySelector('.dci-gname').textContent.replace(/\\s+/g, ' ').trim(),
  rows: [...g.querySelectorAll('tr.dci-row')].map(tr => { const t = tr.querySelector('[data-f=type]'); const i = tr.querySelector('[data-f=primary]');
    const c = tr.querySelector('[data-f=role-credit]');
    return [tr.querySelector('.dci-drole').dataset.raw.trim(), t ? (t.options[t.selectedIndex] || {}).text : '', i ? (i.value || (i.options && i.options[i.selectedIndex] || {}).text || '') : '', c ? c.value : '-',
      (tr.querySelector('.dci-type-ask') || { textContent: '' }).textContent.replace(/\\s+/g, ' ').trim()]; }) }])))()"""


def case_playedby():
    """Credits Importer 3.34.19: instruments and the name they are played by (collected item 137a, S051; T049, T050; the text of
    Go Kurosawa's "soft shakes" on Bandcamp).
    A) The text pasted – twenty lines with an instrument each, an empty line, "are played, mixed and produced by Go Kurosawa":
       Go Kurosawa has a row per instrument MusicBrainz knows (Electric guitar … Voice), "Mixed By" (mix) and "Produced By"
       (producer) – no "Played By" (before: "Played By [Are]", mixed, produced and the twenty lines not recognized); [3.34.20]
       also the words MusicBrainz does not know ("Chaims", "Buddha machine": they ask – instrguess), nothing not recognized;
       the place of "Recorded in …".
    B) In one line: "Electric guitar, acoustic guitar and piano are played by Jane Roe" – three rows; "Bass Man plays bass and
       drums" – two rows; "are mixed by John Doe" alone – "Mixed By" (not "[Are]")."""
    for i, n in GK_INSTRUMENTS:
        H.attr(i, n, 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)

        def load(text):
            H.src_menu(pg, 'text-open')
            pg.fill('[data-f=text-src]', text)
            n = pg.evaluate("[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length")
            pg.click('[data-act=text-load]')
            H.wait_for(pg, f"[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length > {n}", 90)
            H.settle(pg, 1200)
            return pg.evaluate(GK_ROWS), pg.evaluate("[...document.querySelectorAll('.dci-unrec li')].map(li => li.textContent)")

        g, unrec = load(GK_TEXT)
        for k, v in g.items():
            print('   ', k, v['kind'], v['rows'])
        gk = [r[0] for r in (g.get('Go Kurosawa') or {'rows': []})['rows']]
        types = {r[0]: r[1] for r in (g.get('Go Kurosawa') or {'rows': []})['rows']}
        place = g.get('Guruguru Brain studio') or {'kind': '', 'rows': []}
        print('A) Go Kurosawa:', gk, '| nicht erkannt:', unrec, '| Ort:', place['kind'], place['rows'])
        results.append(all(x in gk for x in ['Electric guitar', 'Acoustic guitar', 'Drums', 'Piano', 'Organ', 'Trumpet', 'Clarinet', 'Marimba', 'Shaker',
                                              'Tambourine', 'Melodica', 'Whistle', 'Cowbell', 'Voice', 'Mixed By', 'Produced By'])
                       and not any(x.startswith('Played By') for x in gk) and types.get('Mixed By') == 'mix' and types.get('Produced By') == 'producer'
                       and types.get('Piano') == 'instrument' and types.get('Voice') == 'vocal'
                       and 'Chaims' in gk and 'Buddha machine' in gk and not unrec
                       and place['kind'] == 'place' and [r[1] for r in place['rows']] == ['recorded at'])
        g2, unrec2 = load('Electric guitar, acoustic guitar and piano are played by Jane Roe\nBass Man plays bass and drums\nare mixed by John Doe')
        rows = lambda n: [r[0] for r in (g2.get(n) or {'rows': []})['rows']]
        print('B) Jane Roe:', rows('Jane Roe'), '| Bass Man:', rows('Bass Man'), '| John Doe:', rows('John Doe'), '| nicht erkannt:', unrec2)
        results.append(rows('Jane Roe') == ['Electric guitar', 'acoustic guitar', 'piano'] and rows('Bass Man') == ['bass', 'drums']
                       and rows('John Doe') == ['Mixed By'] and not unrec2)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_instrguess():
    """Credits Importer 3.34.20: instruments MusicBrainz names otherwise, "Voice", words that are no instrument (collected item
    137d; T001, Q011; the text of Go Kurosawa's "soft shakes").
    A) Spellings (T001): Bongo → bongos, Woodblock → wood block, Keyboards → keyboard, Electric bass → electric bass guitar,
       Drums → drums (drum set) – each credited as written (Woodblock not: only the space differs).
    B) "Chaims" (no instrument of MusicBrainz): an instrument row asking "did you mean: chimes · wind chimes · tubular bells ·
       other instruments “Chaims”" (tubular bells by its other name "orchestral chimes"), nothing chosen – incomplete; in the
       compact line too. "chimes" chosen: credited "chaims" (3.37.13, collected item 164: two letters off – a spelling of its
       own, credited as written; before: no role credit); "other instruments …": credited "chaims" (3.34.27, S052: in lower
       case; before "Chaims"). "Buddha machine" (none like it): other instruments credited "Buddha machine" at once ("Buddha" a
       proper name of the register, T052, from 3.34.28). Nothing is listed as not recognized.
    C) "Voice" asks (Q011): vocals · other vocals “voice” · lead vocals “voice”, until then vocals without role credit;
       "lead vocals “voice”" → lead vocals credited "voice"; "vocals" → no role credit; a voice typed by hand (lead vocals)
       then offers "use “voice” as role credit", which sets it."""
    for i, n in GK_INSTRUMENTS:
        H.attr(i, n, 14, 14, aliases=['orchestral chimes'] if n == 'tubular bells' else None)
    H.attr(9124, 'other instruments', 14, 14)
    H.attr(9125, 'other vocals', 3, 3)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', GK_TEXT)
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.settle(pg, 1200)

        def rows():
            g = pg.evaluate(GK_ROWS)
            return {r[0]: r for r in (g.get('Go Kurosawa') or {'rows': []})['rows']}

        r = rows()
        for k, v in r.items():
            print('   ', v)
        unrec = pg.evaluate("[...document.querySelectorAll('.dci-unrec li')].map(li => li.textContent)")
        a = [r.get(k, [k, '', '', ''])[1:4] for k in ('Bongo', 'Woodblock', 'Keyboards', 'Electric bass', 'Drums')]
        print('A) Schreibweisen:', a)
        results.append(a == [['instrument', 'bongos', 'bongo'], ['instrument', 'wood block', ''], ['instrument', 'keyboard', 'keyboards'],
                             ['instrument', 'electric bass guitar', 'electric bass'], ['instrument', 'drums (drum set)', 'drums']])
        # B) Chaims and Buddha machine
        CH = """(() => { const tr = [...document.querySelectorAll('tr.dci-row')].find(t => t.querySelector('.dci-drole').dataset.raw.trim() === %s); const q = tr && tr.querySelector('.dci-instr-guess');
          return tr ? [q ? q.textContent.replace(/\\s+/g, ' ').trim() : '', q ? [...q.querySelectorAll('[data-act=instr-pick]')].map(b => [b.dataset.instr, b.getAttribute('aria-pressed')]) : [], tr.dataset.row] : null; })()"""
        ch = pg.evaluate(CH % '"Chaims"')
        bm = pg.evaluate(CH % '"Buddha machine"')
        issue = pg.evaluate("(() => { const tr = [...document.querySelectorAll('tr.dci-row')].find(t => t.querySelector('.dci-drole').dataset.raw.trim() === 'Chaims'); return tr ? tr.textContent.includes('unknown') : null; })()")
        print('B) Chaims:', ch, '| unbekannt markiert:', issue, '| Buddha machine:', r.get('Buddha machine'), bm, '| nicht erkannt:', unrec)
        ok_b1 = bool(ch) and ch[0].startswith('MusicBrainz has no instrument “Chaims”. Did you mean one of these?') \
            and [x[0] for x in ch[1]] == ['chimes', 'wind chimes', 'tubular bells', 'other instruments'] and all(x[1] == 'false' for x in ch[1]) \
            and r.get('Buddha machine', [''] * 4)[1:4] == ['instrument', 'other instruments', 'Buddha machine'] and 'none like it' in (bm or [''])[0] and not unrec
        # the compact line asks too
        pg.click('.dci-head [data-act=view-toggle]')
        H.settle(pg, 300)
        cl = pg.evaluate("(() => { const tr = document.querySelector('tr.dci-row[data-row=\"%s\"] .dci-cline'); return tr ? tr.textContent.replace(/\\s+/g, ' ').trim() : ''; })()" % ch[2]) if ch else ''
        print('   kompakte Zeile:', cl)
        pg.click('.dci-head [data-act=view-toggle]')
        H.settle(pg, 300)
        sec = f'tr.dci-row[data-row="{ch[2]}"]' if ch else 'tr.none'
        pg.click(f'{sec} .dci-instr-guess [data-act=instr-pick][data-instr="chimes"]')
        H.settle(pg, 300)
        r1 = rows().get('Chaims')
        pg.click(f'{sec} .dci-instr-guess [data-act=instr-pick][data-instr="other instruments"]')
        H.settle(pg, 300)
        r2 = rows().get('Chaims')
        print('   chimes gewählt:', r1, '| other instruments:', r2)
        ok_b = ok_b1 and 'did you mean' in cl and r1[1:4] == ['instrument', 'chimes', 'chaims'] and r2[1:4] == ['instrument', 'other instruments', 'chaims']
        results.append(ok_b)
        # C) Voice
        VO = """(() => { const tr = [...document.querySelectorAll('tr.dci-row')].find(t => t.querySelector('.dci-drole').dataset.raw.trim() === 'Voice'); const q = tr && tr.querySelector('.dci-type-ask'); const v = tr && tr.querySelector('.dci-voice-credit');
          return tr ? [q ? q.textContent.replace(/\\s+/g, ' ').trim() : '', tr.dataset.row, v ? v.textContent.replace(/\\s+/g, ' ').trim() : ''] : null; })()"""
        v0 = pg.evaluate(VO)
        c0 = rows().get('Voice')
        vsec = f'tr.dci-row[data-row="{v0[1]}"]' if v0 else 'tr.none'
        pg.click(f'{vsec} .dci-type-ask [data-act=type-pick][data-opt="2"]')
        H.settle(pg, 300)
        c1 = rows().get('Voice')
        pg.click(f'{vsec} .dci-type-ask [data-act=type-pick][data-opt="0"]')
        H.settle(pg, 300)
        c2 = rows().get('Voice')
        v2 = pg.evaluate(VO)
        # a voice by hand: the field of the voice
        pg.fill(f'{vsec} [data-f=primary]', 'lead vocals')
        pg.press(f'{vsec} [data-f=primary]', 'Tab')
        H.settle(pg, 400)
        v3 = pg.evaluate(VO)
        btn = pg.locator(f'{vsec} [data-act=voice-credit]')
        has_btn = btn.count() > 0
        if has_btn:
            btn.click()
            H.settle(pg, 300)
        c4 = rows().get('Voice')
        print('C) Frage:', v0[0] if v0 else None, '| vorher:', c0, '| lead vocals “voice”:', c1, '| vocals:', c2, v2, '| von Hand:', v3, has_btn, '| danach:', c4)
        results.append(bool(v0) and 'other vocals “voice”' in v0[0] and 'lead vocals “voice”' in v0[0] and c0[1:4] == ['vocal', '', '']
                       and c1[1:4] == ['vocal', 'lead vocals', 'voice'] and c2[1:4] == ['vocal', '', ''] and v2[2] == ''
                       and 'use “voice” as role credit' in v3[2] and c4[1:4] == ['vocal', 'lead vocals', 'voice'])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_voicetech():
    """Credits Importer 3.34.25: "Voice" asks from every source with four answers, instrument technicians get their instrument
    (collected items 137e, 137f).
    A) Discogs "Voice": asks vocals · other vocals “voice” · lead vocals “voice” · spoken vocals “voice” – until then vocal without
       voice and role credit (before: spoken vocals at once); "spoken vocals “voice”" → spoken vocals credited "voice".
       "Vocals": vocal without a question and without role credit.
    B) "Technician [Guitar]" → instrument technician · guitar, "Drum Technician" → drums (drum set), no role credit (before:
       without instrument, "guitar" as role credit); "Technician [Chaims]" asks "did you mean: chimes · wind chimes · …"."""
    for i, n in GK_INSTRUMENTS:
        H.attr(i, n, 14, 14)
    H.attr(9124, 'other instruments', 14, 14)
    H.attr(9125, 'other vocals', 3, 3)
    H.attr(9126, 'spoken vocals', 3, 3)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.lt(986, 'bd780597-0b67-4b97-a4a0-671a70e1182d', 'instrument technician', 'artist', 'release', (14,))
    H.lt(987, H.uid('eeeeeeee', 987), 'instrument technician', 'artist', 'recording', (14,))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    CREDITS = [('Vee Speaker', 'Voice', 3041), ('Plain Singer', 'Vocals', 3042), ('Tech One', 'Technician [Guitar]', 3043),
               ('Tech Two', 'Drum Technician', 3044), ('Tech Three', 'Technician [Chaims]', 3045)]
    for n, r, i in CREDITS:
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
        g = pg.evaluate(GK_ROWS)
        first = lambda n: (g.get(n) or {'rows': [['', '', '', '', '']]})['rows'][0]
        for n, _, _ in CREDITS:
            print('   ', n, first(n))
        v0 = first('Vee Speaker')
        sec = pg.evaluate("""(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Vee Speaker');
          return g ? g.querySelector('tr.dci-row').dataset.row : ''; })()""")
        opts = pg.evaluate(f"[...document.querySelectorAll('tr.dci-row[data-row=\"{sec}\"] .dci-type-ask [data-act=type-pick]')].map(b => b.textContent.trim())")
        pg.click(f'tr.dci-row[data-row="{sec}"] .dci-type-ask [data-act=type-pick][data-opt="3"]')
        H.settle(pg, 400)
        g = pg.evaluate(GK_ROWS)
        v1 = first('Vee Speaker')
        print('A) Voice:', v0[1:4], opts, '→', v1[1:4], '| Vocals:', first('Plain Singer')[1:5])
        results.append(v0[1:4] == ['vocal', '', ''] and opts == ['vocals', 'other vocals “voice”', 'lead vocals “voice”', 'spoken vocals “voice”']
                       and v1[1:4] == ['vocal', 'spoken vocals', 'voice'] and first('Plain Singer')[1:5] == ['vocal', '', '', ''])
        t1, t2, t3 = first('Tech One'), first('Tech Two'), first('Tech Three')
        ask = pg.evaluate("""(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Tech Three');
          const q = g && g.querySelector('.dci-instr-guess'); return q ? [...q.querySelectorAll('[data-act=instr-pick]')].map(b => b.dataset.instr) : null; })()""")
        print('B) Techniker:', t1[1:4], t2[1:4], t3[1:4], '| Chaims:', ask)
        results.append(t1[1:4] == ['instrument technician', 'guitar', ''] and t2[1:4] == ['instrument technician', 'drums (drum set)', '']
                       and t3[1] == 'instrument technician' and ask == ['chimes', 'wind chimes', 'other instruments'])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_unknownask():
    """Credits Importer 3.34.26: words that are no instrument ask in every source (collected item 137d, (c)).
    A) Discogs "Chaims" (before: miscellaneous support at once) asks chimes · wind chimes · tubular bells · other instruments
       “Chaims” · miscellaneous support (task “Chaims”), nothing chosen; "miscellaneous support" chosen – type miscellaneous
       support with the task "chaims" (in small letters, as before); then "chimes" – an instrument row again (recording), chimes,
       credited "chaims" (3.37.13, item 164: a spelling of its own; before: no role credit).
    B) Discogs "Sticks-And-Stones" (none like it): other instruments credited "Sticks-And-Stones" at once, "miscellaneous support"
       offered.
    C) A pasted text "Barry Guy – double bass, sticks-and-stones": double bass and other instruments “sticks-and-stones” (before:
       "→ ? “sticks-and-stones”" not recognized); "Jane Roe – guitar, kalimba, buddha machine" (more unknown words than
       instruments): guitar, the rest not recognized as before.
    3.34.27 (S052): the credit and the task
    of such a word in lower case – "other instruments “chaims”", "miscellaneous support (task “chaims”)", Sticks-And-Stones
    credited "sticks-and-stones" (before: as written); D) "Tambourine [Additional, Toy]": the suggestions of the role credit
    field written like the credit (toy · additional, toy · additional · additional tambourine · toy tambourine; before: "Additional,
    Toy", "Toy Tambourine" …); E) "Hammond Manager" (no role of the register, no instrument like it): other instruments credited
    "Hammond manager" – the proper name of a MusicBrainz instrument ("Hammond organ") keeps its capital –, "miscellaneous support"
    chosen: the task "Hammond manager" (before: "hammond manager")."""
    for i, n in GK_INSTRUMENTS:
        H.attr(i, n, 14, 14, aliases=['orchestral chimes'] if n == 'tubular bells' else None)
    H.attr(9124, 'other instruments', 14, 14)
    H.attr(9102, 'double bass', 14, 14)
    H.attr(9125, 'Hammond organ', 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.lt(1130, 'b367fae0-c4b0-48b9-a40c-f3ae4c02cf10', 'misc', 'artist', 'recording', (1150,))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    CREDITS = [('Chime Man', 'Chaims', 3051), ('Stick Man', 'Sticks-And-Stones', 3052), ('Tam Man', 'Tambourine [Additional, Toy]', 3053),
               ('Ham Man', 'Hammond Manager', 3054)]
    for n, r, i in CREDITS:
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
    Q = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      const tr = g && g.querySelector('tr.dci-row'); const q = tr && tr.querySelector('.dci-instr-guess'); const t = tr && tr.querySelector('[data-f=type]');
      const p = tr && tr.querySelector('[data-f=primary]'); const c = tr && tr.querySelector('[data-f=role-credit]');
      const dl = c && c.list ? [...c.list.querySelectorAll('option')].map(o => o.value) : null;
      return tr ? { row: tr.dataset.row, type: t ? (t.options[t.selectedIndex] || {}).text : '', instr: p ? p.value : '', credit: c ? c.value : '-', level: (tr.className.match(/dci-lv-(\\w+)/) || [])[1], dl,
        opts: q ? [...q.querySelectorAll('button')].map(b => [b.textContent.trim(), b.getAttribute('aria-pressed')]) : null } : null; }"""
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
        a0 = pg.evaluate(Q, 'Chime Man')
        sec = f'tr.dci-row[data-row="{a0["row"]}"]' if a0 else 'tr.none'
        pg.click(f'{sec} .dci-instr-guess [data-act=instr-misc]')
        H.settle(pg, 400)
        a1 = pg.evaluate(Q, 'Chime Man')
        pg.click(f'{sec} .dci-instr-guess [data-act=instr-pick][data-instr=chimes]')
        H.settle(pg, 400)
        a2 = pg.evaluate(Q, 'Chime Man')
        print('A) Chaims:', a0, '| misc:', a1, '| chimes:', a2)
        results.append(bool(a0) and [o[0] for o in a0['opts']] == ['chimes', 'wind chimes', 'tubular bells', 'other instruments “chaims”', 'miscellaneous support (task “chaims”)']
                       and all(o[1] == 'false' for o in a0['opts']) and a0['type'] == 'instrument'
                       and a1['type'] == 'misc' and a1['credit'] == 'chaims' and a1['opts'][-1] == ['miscellaneous support (task “chaims”)', 'true']
                       and a2['type'] == 'instrument' and a2['instr'] == 'chimes' and a2['credit'] == 'chaims' and a2['level'] == 'recording')
        b0 = pg.evaluate(Q, 'Stick Man')
        print('B) Sticks-And-Stones:', b0)
        results.append(bool(b0) and b0['type'] == 'instrument' and b0['instr'] == 'other instruments' and b0['credit'] == 'sticks-and-stones'
                       and [o[0] for o in b0['opts']] == ['other instruments “sticks-and-stones”', 'miscellaneous support (task “sticks-and-stones”)'])
        d0 = pg.evaluate(Q, 'Tam Man')
        e0 = pg.evaluate(Q, 'Ham Man')
        if e0:
            pg.click(f'tr.dci-row[data-row="{e0["row"]}"] .dci-instr-guess [data-act=instr-misc]')
            H.settle(pg, 400)
        e1 = pg.evaluate(Q, 'Ham Man')
        print('D) Tambourine [Additional, Toy]:', d0, '| E) Hammond Manager:', e0, '| misc:', e1)
        results.append(bool(d0) and d0['instr'] == 'tambourine' and d0['credit'] == 'toy'
                       and d0['dl'] == ['toy', 'additional, toy', 'additional', 'additional tambourine', 'toy tambourine'])
        results.append(bool(e0) and e0['instr'] == 'other instruments' and e0['credit'] == 'Hammond manager'
                       and [o[0] for o in e0['opts']] == ['other instruments “Hammond manager”', 'miscellaneous support (task “Hammond manager”)']
                       and e1['type'] == 'misc' and e1['credit'] == 'Hammond manager')
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', 'Barry Guy – double bass, sticks-and-stones\nJane Roe – guitar, kalimba, buddha machine')
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.settle(pg, 1000)
        g = pg.evaluate(GK_ROWS)
        unrec = pg.evaluate("[...document.querySelectorAll('.dci-unrec li')].map(li => li.textContent)")
        barry = [r[1:4] for r in (g.get('Barry Guy') or {'rows': []})['rows']]
        jane = [r[0] for r in (g.get('Jane Roe') or {'rows': []})['rows']]
        print('C) Barry Guy:', barry, '| Jane Roe:', jane, '| nicht erkannt:', unrec)
        results.append(barry == [['instrument', 'double bass', ''], ['instrument', 'other instruments', 'sticks-and-stones']] and jane == ['guitar']
                       and unrec == ['Jane Roe – guitar, kalimba, buddha machine → ? “kalimba”, “buddha machine”'])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_casenote():
    """Credits Importer 3.34.28 (S052a/b).
    A) Discogs "Guitar [Gretsch Duo Jet]" (until 3.35.2 "Gibson Les Paul", now a proper name of the register itself, item 144):
       guitar credited "Gretsch duo jet" (Gretsch a proper name of the register, T052), the row says "Written small – unknown to
       MusicBrainz: Duo Jet → duo jet · keep “Duo Jet” · always write “Duo Jet” · Duo → duo · keep “Duo” · … · Jet → jet …" (the
       two words one after another as a whole first, 3.35.2), the suggestions of the field written so too; in the compact line
       "written small: Duo → duo, Jet → jet" with "keep" (the whole first). B) "keep “Jet”": "Gretsch duo Jet", the note "Kept as
       written: Jet · write small again"; "write small again": "Gretsch duo jet". C) "always write “Duo”": "Duo" in the changes
       of T052 (stored), the credit "Gretsch Duo jet"; a second row with the same detail "Gretsch Duo jet" too. D) A text "Barry Guy – double bass, Sticks-And-Stones": other
       instruments “sticks-and-stones” with the note; "Jane Roe – guitar, Buddha machine": “Buddha machine” (T052), no note.
       E) Discogs "Tour Manager" (a role the register knows): no note."""
    import json
    H.attr(9124, 'other instruments', 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.lt(1130, 'b367fae0-c4b0-48b9-a40c-f3ae4c02cf10', 'misc', 'artist', 'recording', (1150,))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    CREDITS = [('Les Man', 'Guitar [Gretsch Duo Jet]', 3061), ('Les Two', 'Guitar [Gretsch Duo Jet]', 3062), ('Tour Man', 'Tour Manager', 3063)]
    for n, r, i in CREDITS:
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
    Q = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      const tr = g && g.querySelector('tr.dci-row'); const c = tr && tr.querySelector('[data-f=role-credit]');
      const notes = tr ? [...tr.querySelectorAll('.dci-case-note')].map(n => [n.dataset.case, n.textContent.replace(/\\s+/g, ' ').trim()]) : [];
      const dl = c && c.list ? [...c.list.querySelectorAll('option')].map(o => o.value) : null;
      return tr ? { row: tr.dataset.row, credit: c ? c.value : '-', notes, dl, instr: (tr.querySelector('[data-f=primary]') || {}).value || '' } : null; }"""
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
        a0 = pg.evaluate(Q, 'Les Man')
        print('A) Gretsch Duo Jet:', a0)
        results.append(bool(a0) and a0['credit'] == 'Gretsch duo jet' and len(a0['notes']) == 1 and a0['notes'][0][0] == 'small'
                       and a0['notes'][0][1] == 'Written small – unknown to MusicBrainz: Duo Jet → duo jet keep “Duo Jet” · always write “Duo Jet” · Duo → duo keep “Duo” · always write “Duo” · Jet → jet keep “Jet” · always write “Jet”'
                       and 'Gretsch duo jet guitar' in (a0['dl'] or []) and all(o == o[:1] + o[1:].lower() or o.startswith('Gretsch') for o in (a0['dl'] or [])))
        sec = f'tr.dci-row[data-row="{a0["row"]}"]' if a0 else 'tr.none'
        # the compact line
        pg.click('.dci-head [data-act=view-toggle]')
        H.settle(pg, 300)
        cl = pg.evaluate("(sel) => { const c = document.querySelector(sel + ' .dci-cl-case'); return c ? c.textContent.replace(/\\s+/g, ' ').trim() : ''; }", sec)
        pg.click('.dci-head [data-act=view-toggle]')
        H.settle(pg, 300)
        print('   kompakte Zeile:', cl)
        results.append(cl == 'written small: Duo → duo, Jet → jet keep “Duo Jet” · keep “Duo” · keep “Jet”')
        # B) keep "Jet", then small again
        pg.click(f'{sec} .dci-case-note [data-act=case-keep][data-word="Jet"]')
        H.settle(pg, 300)
        b1 = pg.evaluate(Q, 'Les Man')
        pg.click(f'{sec} .dci-case-note [data-act=case-small][data-word="Jet"]')
        H.settle(pg, 300)
        b2 = pg.evaluate(Q, 'Les Man')
        print('B) keep Jet:', b1, '| klein:', b2)
        results.append(bool(b1) and b1['credit'] == 'Gretsch duo Jet' and [n[0] for n in b1['notes']] == ['small', 'kept']
                       and b1['notes'][1][1].startswith('Kept as written: Jet write small again') and b2['credit'] == 'Gretsch duo jet')
        # C) always "Duo"
        pg.click(f'{sec} .dci-case-note [data-act=case-always][data-word="Duo"]')
        H.settle(pg, 600)
        c1 = pg.evaluate(Q, 'Les Man')
        c2 = pg.evaluate(Q, 'Les Two')
        stored = pg.evaluate("(() => { try { return JSON.parse(localStorage.getItem('dci-mapping-changes')).lists.T052; } catch (e) { return null; } })()")
        print('C) always Duo:', c1, '| zweite Zeile:', c2, '| gespeichert:', stored)
        results.append(bool(c1) and c1['credit'] == 'Gretsch Duo jet' and c2['credit'] == 'Gretsch Duo jet' and bool(stored) and stored.get('add') == ['Duo']
                       and all('Duo →' not in n[1] for n in c1['notes']))
        e0 = pg.evaluate(Q, 'Tour Man')
        print('E) Tour Manager:', e0)
        results.append(bool(e0) and e0['notes'] == [])
        # D) texts
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', 'Barry Guy – double bass, Sticks-And-Stones\nJane Roe – guitar, Buddha machine')
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.settle(pg, 1000)
        RQ = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
          return g ? [...g.querySelectorAll('tr.dci-row')].map(tr => [(tr.querySelector('[data-f=primary]') || {}).value || '', (tr.querySelector('[data-f=role-credit]') || {}).value || '',
            [...tr.querySelectorAll('.dci-case-note')].map(n => n.textContent.replace(/\\s+/g, ' ').trim())]) : null; }"""
        barry = pg.evaluate(RQ, 'Barry Guy')
        jane = pg.evaluate(RQ, 'Jane Roe')
        print('D) Barry Guy:', barry, '| Jane Roe:', jane)
        results.append(barry == [['double bass', '', []], ['other instruments', 'sticks-and-stones',
                                  ['Written small – unknown to MusicBrainz: Sticks-And-Stones → sticks-and-stones keep “Sticks-And-Stones” · always write “Sticks-And-Stones”']]]
                       and jane == [['guitar', '', []], ['other instruments', 'Buddha machine', []]])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_casephrase():
    """Credits Importer 3.35.2 (item 144, on the hint offering the whole).
    A) Discogs "Guitar [Gibson Les Paul]": the credit "Gibson Les Paul" (a proper name of several words in T052), no note.
    B) "Guitar [Les Paul Junior]": "Les Paul junior" – the name as a whole, "Junior" written small with its own note (a name of
       the register ends the words one after another). C) "Guitar [Paul Reed Smith]": "paul reed smith", the note offers the three
       words as a whole first ("Paul Reed Smith → paul reed smith · keep “Paul Reed Smith” · always write “Paul Reed Smith” ·
       Paul → paul …"), the compact line "keep “Paul Reed Smith”" first. D) "keep “Paul Reed Smith”": "Paul Reed Smith" with the
       note "Kept as written: Paul Reed Smith"; "write small again": back. E) "always write “Paul Reed Smith”": stored in the
       changes of T052, both rows with this detail "Paul Reed Smith". F) A text "Jane Roe – guitar, Les Machine": a "Les" outside
       a name of the register stays small (other instruments "les machine", the note for "Les")."""
    H.attr(9124, 'other instruments', 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    CREDITS = [('Les Man', 'Guitar [Gibson Les Paul]', 3061), ('Junior Man', 'Guitar [Les Paul Junior]', 3062),
               ('Reed Man', 'Guitar [Paul Reed Smith]', 3063), ('Reed Two', 'Guitar [Paul Reed Smith]', 3064)]
    for n, r, i in CREDITS:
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
    Q = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      const tr = g && g.querySelector('tr.dci-row'); const c = tr && tr.querySelector('[data-f=role-credit]');
      const notes = tr ? [...tr.querySelectorAll('.dci-case-note')].map(n => [n.dataset.case, n.textContent.replace(/\\s+/g, ' ').trim()]) : [];
      return tr ? { row: tr.dataset.row, credit: c ? c.value : '-', notes } : null; }"""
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
        a0 = pg.evaluate(Q, 'Les Man')
        b0 = pg.evaluate(Q, 'Junior Man')
        print('A) Gibson Les Paul:', a0)
        print('B) Les Paul Junior:', b0)
        results.append(bool(a0) and a0['credit'] == 'Gibson Les Paul' and a0['notes'] == [])
        results.append(bool(b0) and b0['credit'] == 'Les Paul junior'
                       and b0['notes'] == [['small', 'Written small – unknown to MusicBrainz: Junior → junior keep “Junior” · always write “Junior”']])
        c0 = pg.evaluate(Q, 'Reed Man')
        print('C) Paul Reed Smith:', c0)
        results.append(bool(c0) and c0['credit'] == 'paul reed smith' and len(c0['notes']) == 1
                       and c0['notes'][0][1] == 'Written small – unknown to MusicBrainz: Paul Reed Smith → paul reed smith keep “Paul Reed Smith” · always write “Paul Reed Smith” · Paul → paul keep “Paul” · always write “Paul” · Reed → reed keep “Reed” · always write “Reed” · Smith → smith keep “Smith” · always write “Smith”')
        sec = f'tr.dci-row[data-row="{c0["row"]}"]' if c0 else 'tr.none'
        pg.click('.dci-head [data-act=view-toggle]')
        H.settle(pg, 300)
        cl = pg.evaluate("(sel) => { const c = document.querySelector(sel + ' .dci-cl-case'); return c ? c.textContent.replace(/\\s+/g, ' ').trim() : ''; }", sec)
        pg.click('.dci-head [data-act=view-toggle]')
        H.settle(pg, 300)
        print('   kompakte Zeile:', cl)
        results.append(cl == 'written small: Paul → paul, Reed → reed, Smith → smith keep “Paul Reed Smith” · keep “Paul” · keep “Reed” · keep “Smith”')
        # D) keep the whole, then small again
        pg.click(f'{sec} .dci-case-note [data-act=case-keep][data-word="Paul Reed Smith"]')
        H.settle(pg, 300)
        d1 = pg.evaluate(Q, 'Reed Man')
        pg.click(f'{sec} .dci-case-note [data-act=case-small][data-word="Paul Reed Smith"]')
        H.settle(pg, 300)
        d2 = pg.evaluate(Q, 'Reed Man')
        print('D) keep:', d1, '| klein:', d2)
        results.append(bool(d1) and d1['credit'] == 'Paul Reed Smith' and [n[0] for n in d1['notes']] == ['kept']
                       and d1['notes'][0][1].startswith('Kept as written: Paul Reed Smith write small again') and d2['credit'] == 'paul reed smith')
        # E) always the whole
        pg.click(f'{sec} .dci-case-note [data-act=case-always][data-word="Paul Reed Smith"]')
        H.settle(pg, 600)
        e1 = pg.evaluate(Q, 'Reed Man')
        e2 = pg.evaluate(Q, 'Reed Two')
        stored = pg.evaluate("(() => { try { return JSON.parse(localStorage.getItem('dci-mapping-changes')).lists.T052; } catch (e) { return null; } })()")
        print('E) always:', e1, '| zweite Zeile:', e2, '| gespeichert:', stored)
        results.append(bool(e1) and e1['credit'] == 'Paul Reed Smith' and e1['notes'] == [] and bool(e2) and e2['credit'] == 'Paul Reed Smith'
                       and bool(stored) and stored.get('add') == ['Paul Reed Smith'])
        # F) "Les" outside a name of the register
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', 'Jane Roe – guitar, Les Machine')
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.settle(pg, 1000)
        RQ = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
          return g ? [...g.querySelectorAll('tr.dci-row')].map(tr => [(tr.querySelector('[data-f=primary]') || {}).value || '', (tr.querySelector('[data-f=role-credit]') || {}).value || '',
            [...tr.querySelectorAll('.dci-case-note')].map(n => n.textContent.replace(/\\s+/g, ' ').trim())]) : null; }"""
        jane = pg.evaluate(RQ, 'Jane Roe')
        print('F) Jane Roe:', jane)
        results.append(jane == [['guitar', '', []], ['other instruments', 'les machine', ['Written small – unknown to MusicBrainz: Les → les keep “Les” · always write “Les”']]])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_guests():
    """Credits Importer 3.37.2 (collected items 151 – 153): lines a pasted text (a booklet, the cover art) did not give before.
    A) "(P) 1998 loudsprecher (c) 1998 loudsprecher" – one entry with phonographic copyright and copyright (T033; until 3.37.1
       not recognized).
    B) "Cover-Photo: Photorama International » Photos: Dirk Glawe « Cover Design: Payola « Layout: Bernd Struckmeyer" – four
       credits (T054); "Cover-Photo" as "Cover Photo": photography "cover photo"; cover design: design "cover design".
    C) "Special Guest: M. Osswald on Sax and Piano" – M. Osswald (not "Special Guest") with saxophone ("sax") and piano, both with
       the attribute guest (S055, T053); "Guest: Jane Roe" – performer, guest; "featuring: Ann Blow on Saxophone" – saxophone,
       no guest; "Bob Blue on Piano and Saxophone" – both instruments."""
    TEXT = """(P) 1998 loudsprecher (c) 1998 loudsprecher
Cover-Photo: Photorama International » Photos: Dirk Glawe « Cover Design: Payola « Layout: Bernd Struckmeyer
Special Guest: M. Osswald on Sax and Piano
Guest: Jane Roe
featuring: Ann Blow on Saxophone
Bob Blue on Piano and Saxophone"""
    GROUPS = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(),
  [...g.querySelectorAll('tr.dci-row')].map(r => [(r.querySelector('.dci-drole') || { dataset: { raw: '' } }).dataset.raw.trim(), (r.querySelector('[data-f=type]') || {}).selectedOptions?.[0]?.text || '',
    (r.querySelector('[data-f=role-credit]') || {}).value || '', (r.querySelector('[data-f=primary]') || {}).value || '',
    [...r.querySelectorAll('input[data-f=flag]:checked')].map(x => x.value).join(',')])])))()"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', TEXT)
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.settle(pg, 1200)
        # the row's attributes are in its open details
        pg.evaluate("[...document.querySelectorAll('tr.dci-row [data-act=row-open], tr.dci-row .dci-row-open')].forEach(b => b.click())")
        H.settle(pg, 500)
        g = pg.evaluate(GROUPS)
        unrec = pg.evaluate("[...document.querySelectorAll('.dci-unrec li')].map(l => l.textContent.trim())")
        for k in ('Loudsprecher', 'Photorama International', 'Dirk Glawe', 'Payola', 'Bernd Struckmeyer', 'M. Osswald', 'Jane Roe', 'Ann Blow', 'Bob Blue', 'Special Guest'):
            print(f'  {k}:', g.get(k))
        print('nicht erkannt:', unrec)
        # ((3.215.0, S436) a name in small letters searched with a capital)
        results.append(g.get('Loudsprecher') and [r[1] for r in g['Loudsprecher']] == ['phonographic copyright', 'copyright'])
        results.append(g.get('Photorama International', [[0, '', '']])[0][1:3] == ['photography', 'cover photo'] and g.get('Dirk Glawe', [[0, '']])[0][1] == 'photography'
                       and g.get('Payola', [[0, '', '']])[0][1:3] == ['design', 'cover design'] and g.get('Bernd Struckmeyer', [[0, '']])[0][1] == 'design')
        osw = g.get('M. Osswald') or []
        results.append('Special Guest' not in g and [(r[3], r[2]) for r in osw] == [('saxophone', 'sax'), ('piano', '')]
                       and all('guest' in r[4].split(',') for r in osw)
                       and (g.get('Jane Roe') or [[0, '']])[0][1] == 'performer' and 'guest' in (g.get('Jane Roe') or [[0, 0, 0, 0, '']])[0][4]
                       and [(r[3], 'guest' in r[4]) for r in g.get('Ann Blow') or []] == [('saxophone', False)]
                       and [r[3] for r in g.get('Bob Blue') or []] == ['piano', 'saxophone'] and not unrec)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_withline():
    """Credits Importer 3.38.17 (collected item 181, F-181a – F-181d, rule S061, list T056): a line "With …" of a pasted text.
    A) "With Apple Logic, Sequential PX, flutes, lap steel, bells and objects" (Robert Rich, Bandcamp "Cloud Pond Sky River"),
       the release's artist Robert Rich: his instruments – "Sequential PX" a synthesizer credited "Sequential PX" (MusicBrainz has
       no Prophet X here), flute, lap steel guitar, bells; "objects" asked like a word of a list (other instruments “objects”);
       "Apple Logic" left out as music software (the list of lines left out: "software"). 3.39.2 (collected items 186, 187): "lap
       steel" lap steel guitar by the mapping (T001; MusicBrainz has no such other name), "objects" asked "as which one?" –
       percussion “objects” (T058) · other instruments “objects”; percussion chosen: credited "objects", no note of a spelling.
       (Review) T058 changed as an imported file would ("Objects" in capitals, with "other instruments" too): the same question,
       "other instruments" once.
    B) "with Oliver Lake": a guest performer; "With piano and Jane Roe on saxophone": piano for Robert Rich, Jane Roe guest saxophone;
       nothing not recognized. (Review) "with Ann Blow on alto saxophone and flute": both hers, as a guest; "with Kenny Wheeler, flute":
       his flute; "With Apple Logic Pro": left out as software (no artist).
       3.253.0 (S657, Z-WITHHEAD): "with …" lists who plays – nobody a guest; "with Oliver Lake" (no role anywhere in the text): no row,
       the line left out and a hint above the entries ("Named only in …")."""
    H.RELEASE_AC[:] = [(H.uid('dddddddd', 3420), 'Robert Rich', 'Robert Rich', '')]
    H.attr(9301, 'flute', 14)
    H.attr(9302, 'lap steel guitar', 14)
    H.attr(9303, 'bells', 14)
    H.attr(9304, 'percussion', 14)
    H.attr(9305, 'other instruments', 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    TEXT = """With Apple Logic, Sequential PX, flutes, lap steel, bells and objects
with Oliver Lake
With piano and Jane Roe on saxophone
with Ann Blow on alto saxophone and flute
with Kenny Wheeler, flute
With Apple Logic Pro"""
    GROUPS = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(),
  [...g.querySelectorAll('tr.dci-row')].map(r => [(r.querySelector('.dci-drole') || { dataset: { raw: '' } }).dataset.raw.trim(), (r.querySelector('[data-f=type]') || {}).selectedOptions?.[0]?.text || '',
    (r.querySelector('[data-f=role-credit]') || {}).value || '', (r.querySelector('[data-f=primary]') || {}).value || '',
    [...r.querySelectorAll('input[data-f=flag]:checked')].map(x => x.value).join(',')])])))()"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        # (3.39.2, review) T058 as an imported file would change it: the key in capitals, "other instruments" among the instruments
        ctx.add_init_script("""localStorage.setItem('dci-mapping-changes', JSON.stringify({ rules: {}, lists: { T058: { add: [['Objects', ['percussion', 'other instruments']]] } } }))""")
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', TEXT)
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.settle(pg, 1200)
        pg.evaluate("[...document.querySelectorAll('tr.dci-row [data-act=row-open], tr.dci-row .dci-row-open')].forEach(b => b.click())")
        H.settle(pg, 500)
        g = pg.evaluate(GROUPS)
        unrec = pg.evaluate("[...document.querySelectorAll('.dci-unrec li')].map(l => l.textContent.trim())")
        ign = pg.evaluate("[...document.querySelectorAll('.dci-ignored li')].map(l => l.textContent.replace(/\\s+/g, ' ').trim())")
        for k in ('Robert Rich', 'Oliver Lake', 'Jane Roe', 'Ann Blow', 'Kenny Wheeler', 'With Apple Logic'):
            print(f'  {k}:', g.get(k))
        print('nicht erkannt:', unrec, '| weggelassen:', ign)
        # (3.39.2) "objects": as which one? percussion “objects” · other instruments “objects”
        OBJ = """(() => { const r = [...document.querySelectorAll('tr.dci-row')].find(x => (x.querySelector('.dci-drole') || { dataset: {} }).dataset.raw === 'objects');
          const d = r && (r.nextElementSibling && r.nextElementSibling.querySelector('.dci-instr-guess') || r.querySelector('.dci-instr-guess'));
          return d ? { text: d.textContent.replace(/\\s+/g, ' ').trim(), btns: [...d.querySelectorAll('button')].map(b => b.textContent.trim()) } : null; })()"""
        obj = pg.evaluate(OBJ)
        print('objects:', obj)
        rr = g.get('Robert Rich') or []
        prim = [r[3] for r in rr]
        results.append(('synthesizer', 'Sequential PX') in [(r[3], r[2]) for r in rr] and 'flute' in prim and 'lap steel guitar' in prim and 'bells' in prim
                       and 'piano' in prim and any('objects' in (r[0] + r[2]).lower() for r in rr)
                       and not any('logic' in (r[0] + r[2]).lower() for r in rr) and 'With Apple Logic' not in g
                       and any('Apple Logic' in x and 'software' in x for x in ign))
        ol, jr = g.get('Oliver Lake') or [], g.get('Jane Roe') or []
        ab, kw = g.get('Ann Blow') or [], g.get('Kenny Wheeler') or []
        hints = pg.evaluate("[...document.querySelectorAll('[data-el=label-hint] p')].map(p => p.textContent)")
        print('Hinweise:', hints)
        # (3.253.0, S657) nobody a guest; "with Oliver Lake" alone: no row, a hint
        results.append(not ol and any('Named only in' in h and 'Oliver Lake' in h for h in hints)
                       and any(x.startswith('with Oliver Lake') for x in ign)
                       and [r[3] for r in jr] == ['saxophone'] and 'guest' not in jr[0][4] and not unrec
                       # (3.38.17, review) the instruments are theirs: "on alto saxophone and flute", "Kenny Wheeler, flute"
                       and sorted(r[3] for r in ab) == ['alto saxophone', 'flute'] and not any('guest' in r[4] for r in ab)
                       and [r[3] for r in kw] == ['flute'] and 'guest' not in kw[0][4] and prim.count('flute') == 1
                       and any(x.startswith('Apple Logic Pro') and 'software' in x for x in ign) and 'Apple Logic Pro' not in g)
        ok_obj = bool(obj) and obj['text'].startswith('MusicBrainz has no instrument “objects”. Which instrument should it be?') \
            and obj['btns'] == ['percussion “objects”', 'other instruments “objects”', 'miscellaneous support (task “objects”)']
        if ok_obj:
            pg.evaluate("""[...document.querySelectorAll('.dci-instr-guess [data-act=instr-pick]')].find(b => b.dataset.instr === 'percussion').click()""")
            H.settle(pg, 500)
            rr2 = pg.evaluate(GROUPS).get('Robert Rich') or []
            after = pg.evaluate(OBJ)
            print('percussion gewählt:', [r for r in rr2 if r[0] == 'objects'], after)
            ok_obj = ['objects', 'percussion', 'objects'] in [[r[0], r[3], r[2]] for r in rr2] and after and after['text'].startswith('MusicBrainz has no instrument “objects”. Your choice:') \
                and 'spelling of its own' not in after['text'] and 'typo' not in after['text']
        results.append(ok_obj)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_fieldpool():
    """Credits Importer 3.42.2 (collected item Z-FRD; Q-df): the periods of field recordings come into the date pool – one entry a
    line, named after its kind. Text: "Ambisonic recordings by Rob Rich 2022-2025 Pacific coast", "Hydrophone recordings by Kim Lowe
    2019", "Ambisonic recordings by Ann Jones 2022-2025".
    A) The date pool: "Ambisonic recordings · 2022 – 2025" once (3.317.0, S856: the same day or period once; 3.42.2 – 3.316.0 one a line,
       until 3.42.1 none – the period only at the row) and
       "Hydrophone recordings · 2019"; each row of a field recordist has the date of its line (the pool's: it changes with it)."""
    H.lt(698, '37ef3a0c-cac3-4172-b09a-4ca98d2857fc', 'recorded in', 'area', 'recording', ())
    H.lt(9994, H.uid('1a1a1a1a', 9994), 'field recordist', 'artist', 'recording', ())
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    TEXT = """Ambisonic recordings by Rob Rich 2022-2025 Pacific coast
Hydrophone recordings by Kim Lowe 2019
Ambisonic recordings by Ann Jones 2022-2025"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', TEXT)
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.settle(pg, 1200)
        if pg.evaluate("!!document.querySelector('.dci-pools-toggle') && document.querySelector('.dci-pools-toggle').getAttribute('aria-expanded') !== 'true'"):
            pg.click('.dci-pools-toggle'); H.settle(pg, 300)
        chips = pg.evaluate("[...document.querySelectorAll('[data-el=pool-col-dates] .dci-pchip-date')].map(c => [c.dataset.id, ((c.querySelector('.dci-chip-main').getAttribute('aria-label') || '').replace(/ – \\d+ rows?$/, '') || c.querySelector('.dci-chip-main').childNodes[0].textContent).replace(/\\s+/g, ' ').trim()])")
        rows = pg.evaluate("""(() => Object.fromEntries([...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(),
          [...g.querySelectorAll('tr.dci-row')].map(r => [(r.querySelector('[data-f=type]') || {}).selectedOptions?.[0]?.text || '', (r.querySelector('.dci-datechip-text') || {}).textContent || '',
            (r.querySelector('.dci-datechip') || { dataset: {} }).dataset.date || ''])])))()""")
        print('A) Pool:', chips, '\n   Zeilen:', {k: v for k, v in rows.items() if k in ('Rob Rich', 'Kim Lowe', 'Ann Jones')})
        names = [c[1] for c in chips]
        results.append(names.count('Ambisonic recordings · 2022 – 2025') == 1 and 'Hydrophone recordings · 2019' in names
                       and [rows.get(n, [['']])[0][:2] for n in ('Rob Rich', 'Kim Lowe', 'Ann Jones')] == [['field recordist', 'Ambisonic recordings · 2022 – 2025'],
                                                                                         ['field recordist', 'Hydrophone recordings · 2019'], ['field recordist', 'Ambisonic recordings · 2022 – 2025']])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_cloudpond():
    """Credits Importer 3.38.18 (collected items 182 – 184, F-182a, F-182b, F-183, F-184; rules S062 – S064, list T057): all lines of
    Robert Rich "Cloud Pond Sky River" (Bandcamp) as a pasted text, Robert Rich the release's artist.
    A) "Ambisonic recordings by RR 2022-2025 Pacific coast": Robert Rich (initials RR) field recordist, credited "RR", the period
       2022 – 2025 at the row (from 3.42.2 a date of the pool, "Ambisonic recordings"); "Pacific coast" (no area of MusicBrainz) named as not recognized. "Recorded by Jane Roe" stays recording
       engineer. 3.39.2 (collected item 188, list T059): "Pacific coast" the area Pacific Coast (recorded in), not found in MusicBrainz
       – nothing not recognized.
    B) "Recorded Mixed and Mastered by RR at Soundscape, Carmel CA": Robert Rich (RR) recording engineer, mixer, mastering; the place
       Soundscape ((3.128.0, Z-MIXMASTERAT) recorded, mixed and mastered at); the entry says "RR = Robert Rich (initials)" – 3.39.7 with "Layout by R.R." too: "RR, R.R. = Robert Rich (initials)".
    C) "Cover © Maksimillian Novak-Zemplinski, detail used with permission.": artwork credited "cover" (no ℗/© of a label), "detail
       used with permission" left out; "Photos © Ann Blow": photography credited "photo"; "©2026 Robert Rich" a credit of the artist (3.302.0, S777; before a label).
    D) Initials of two names ("JR" for Jane Roe and Jim Rye): not set by themselves – the entry "JR" names both; 3.39.7 (collected item
       K-8) to click: "Jane Roe" – the liner notes go to Jane Roe, credited "JR", the entry "JR" is gone. (K-11) "Design by R.R."
       credited "R.R." with its last dot (until 3.39.6 "R.R").
    E) (Review) "Field recordings by Kim Lowe": the whole name; "Photo © Focused Pictures": no permission in "Focused"; "Artwork © Ann
       Jones, all rights reserved": no artist "all rights reserved"; "Design by AJ": Ann Jones credited "AJ" (not "Aj")."""
    H.RELEASE_AC[:] = [(H.uid('dddddddd', 3420), 'Robert Rich', 'Robert Rich', '')]
    H.attr(9301, 'flute', 14)
    H.attr(9302, 'lap steel guitar', 14)
    H.attr(9303, 'bells', 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.lt(698, '37ef3a0c-cac3-4172-b09a-4ca98d2857fc', 'recorded in', 'area', 'recording', ())
    H.lt(9993, H.uid('1a1a1a1a', 9993), 'artwork', 'artist', 'release', (1150,))
    H.lt(9994, H.uid('1a1a1a1a', 9994), 'field recordist', 'artist', 'recording', ())
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    TEXT = """With Apple Logic, Sequential PX, flutes, lap steel, bells and objects
Ambisonic recordings by RR 2022-2025 Pacific coast
Recorded Mixed and Mastered by RR at Soundscape, Carmel CA
Cover © Maksimillian Novak-Zemplinski, detail used with permission.
Photos © Ann Blow
©2026 Robert Rich
Recorded by Jane Roe
Flute: Jim Rye
Liner notes by JR
Field recordings by Kim Lowe
Photo © Focused Pictures
Artwork © Ann Jones, all rights reserved
Design by AJ
Layout by R.R."""
    GROUPS = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim() + (g.querySelector('.dci-gname').textContent.includes('Label') ? ' (label)' : ''),
  { hint: (g.querySelector('.dci-initials') || { textContent: '' }).textContent.trim(), ac: [...g.querySelectorAll('[data-f=credit], [data-f=em-ac]')].map(x => x.value).filter(Boolean),
    rows: [...g.querySelectorAll('tr.dci-row')].map(r => [(r.querySelector('.dci-drole') || { dataset: { raw: '' } }).dataset.raw.trim(), (r.querySelector('[data-f=type]') || {}).selectedOptions?.[0]?.text || '',
    (r.querySelector('[data-f=role-credit]') || {}).value || '', r.querySelector('.dci-datechip') ? r.querySelector('.dci-datechip').dataset.date : [...r.querySelectorAll('[data-f$=by], [data-f$=ey]')].map(x => x.value).join('-')])}])))()"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', TEXT)
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.settle(pg, 1200)
        pg.evaluate("[...document.querySelectorAll('tr.dci-row [data-act=row-open], tr.dci-row .dci-row-open')].forEach(b => b.click())")
        H.settle(pg, 500)
        g = pg.evaluate(GROUPS)
        unrec = pg.evaluate("[...document.querySelectorAll('.dci-unrec li')].map(l => l.textContent.trim())")
        ign = pg.evaluate("[...document.querySelectorAll('.dci-ignored li')].map(l => l.textContent.replace(/\\s+/g, ' ').trim())")
        for k, v in g.items():
            print(f'  {k}:', v)
        print('nicht erkannt:', unrec, '| weggelassen:', ign)
        rr = g.get('Robert Rich') or {'rows': [], 'hint': ''}
        rows = {r[1]: r for r in rr['rows']}
        fr = rows.get('field recordist')
        pc = g.get('Pacific Coast') or {'rows': []}
        # ((3.42.2, Z-FRD) the period a date of the pool: its chip at the row)
        results.append(fr is not None and fr[3] == '2022 – 2025' and [r[1] for r in pc['rows']] == ['recorded in'] and not any('Pacific' in u for u in unrec)
                       and 'Ambisonic' not in ''.join(g) and [r[1] for r in (g.get('Jane Roe') or {'rows': []})['rows']] == ['recording'])
        results.append(all(t in rows for t in ('recording', 'mix', 'mastering')) and rr['hint'] == 'RR, R.R. = Robert Rich (initials)' and 'RR' not in g
                       and 'RR' in rr['ac'] and [r[0] for r in (g.get('Soundscape') or {'rows': []})['rows']] == ['Recorded At', 'Mixed At', 'Mastered At']
                       and (g.get('Soundscape') or {'rows': [[0, '']]})['rows'][0][1] == 'recorded at')
        mk, ab, lab = g.get('Maksimillian Novak-Zemplinski') or {'rows': []}, g.get('Ann Blow') or {'rows': []}, g.get('Robert Rich (label)') or {'rows': []}
        results.append([r[1:3] for r in mk['rows']] == [['artwork', 'cover']] and [r[1:3] for r in ab['rows']] == [['photography', 'photo']]
                       # ((3.302.0, S777) "©2026 Robert Rich" names the release's artist: a credit of the artist, no label entry of that name)
                       and not lab['rows'] and 'Copyright (c)' in [r[0] for r in (g.get('Robert Rich') or {'rows': []})['rows']] and any(x.startswith('detail used with permission') for x in ign))
        jr = g.get('JR') or {'hint': '', 'rows': []}
        # (3.39.7, K-8) the names to click; Jane Roe clicked: the liner notes are hers, credited "JR"
        btns = pg.evaluate("[...document.querySelectorAll('[data-act=initials-use]')].map(b => b.textContent.trim())")
        pg.locator('[data-act=initials-use]', has_text='Jane Roe').first.click()
        H.settle(pg, 800)
        g2 = pg.evaluate(GROUPS)
        jane = g2.get('Jane Roe') or {'rows': [], 'ac': []}
        print('D) JR:', jr['hint'], btns, '| danach Jane Roe:', jane, '| JR noch da:', 'JR' in g2)
        results.append(jr['hint'].startswith('JR: the initials of') and btns == ['Jane Roe', 'Jim Rye'] and 'JR' not in g2
                       and sorted(r[1] for r in jane['rows']) == ['liner notes', 'recording'] and 'JR' in jane['ac'])
        # (3.39.7, K-11) "R.R." keeps its last dot
        rr_ac = (g.get('Robert Rich') or {}).get('ac', [])
        print('K-11) Robert Rich credited:', rr_ac)
        results.append('R.R.' in rr_ac)
        # (3.38.18, review) a name of two words without a year; "Focused" no permission; the rights out; initials with a vowel stay
        kl, fp, aj = g.get('Kim Lowe') or {'rows': []}, g.get('Focused Pictures') or {'rows': []}, g.get('Ann Jones') or {'rows': [], 'ac': [], 'hint': ''}
        results.append([r[1] for r in kl['rows']] == ['field recordist'] and [r[1:3] for r in fp['rows']] == [['photography', 'photo']]
                       and ['artwork', 'cover'] in [r[1:3] for r in aj['rows']] and 'AJ' in aj['ac'] and aj['hint'] == 'AJ = Ann Jones (initials)'
                       and not any('rights' in k for k in g) and 'Aj' not in g)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_booklets():
    """Credits Importer 3.39.8 (collected item Z-1; rules S067, S068): two booklet pages built for the test and read with Tesseract 5.3
    (the engine of Tesseract.js, as "Text from cover art" reads them) – the text exactly as read, empty lines included.
    A) Stacked: "VIOLIN / Anna Berg / Clara Stein / (empty) / Ben Holt", "VIOLA / Dora Weiss", "CELLO / Emil Brandt / Frida Lang",
       "RECORDED BY / Jonas Kerr" – each name its heading's instrument or role (until 3.39.7 only Dora Weiss, the rest not
       recognized); the title "Nordlicht Quartett" (the release's artist) left out as such.
    B) In one line: "Violins: Anna Berg, Clara Stein, Ben Holt", "Cellos: Emil Brandt and Frida Lang", "Recorded at Studio Nord,
       Bremen, May 2024" – as before; the title left out."""
    H.RELEASE_AC[:] = [(H.uid('dddddddd', 3801), 'Nordlicht Quartett', 'Nordlicht Quartett', '')]
    for i, n in ((9801, 'violin'), (9802, 'viola'), (9803, 'cello')):
        H.attr(i, n, 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    STACKED = 'Nordlicht Quartett\n\nVIOLIN\nAnna Berg\nClara Stein\n\nBen Holt\n\nVIOLA\nDora Weiss\n\nCELLO\nEmil Brandt\nFrida Lang\n\nRECORDED BY\nJonas Kerr\n\n'
    ONELINE = 'Nordlicht Quartett\n\nViolins: Anna Berg, Clara Stein, Ben Holt\nViola: Dora Weiss\n\nCellos: Emil Brandt and Frida Lang\n\nRecorded by Jonas Kerr\nRecorded at Studio Nord, Bremen, May 2024\n\n'
    GROUPS = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(),
      [...g.querySelectorAll('tr.dci-row')].map(r => ((r.querySelector('[data-f=primary]') || {}).value || ((r.querySelector('[data-f=type]') || {}).selectedOptions || [])[0]?.dataset.name || ''))])))()"""
    WANT = {'Anna Berg': ['violin'], 'Clara Stein': ['violin'], 'Ben Holt': ['violin'], 'Dora Weiss': ['viola'], 'Emil Brandt': ['cello'],
            'Frida Lang': ['cello'], 'Jonas Kerr': ['recording']}
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        for name, text in (('A', STACKED), ('B', ONELINE)):
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.src_menu(pg, 'text-open')
            pg.fill('[data-f=text-src]', text)
            pg.click('[data-act=text-load]')
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
            H.settle(pg, 1200)
            pg.evaluate("[...document.querySelectorAll('tr.dci-row [data-act=row-open], tr.dci-row .dci-row-open')].forEach(b => b.click())")
            H.settle(pg, 500)
            g = pg.evaluate(GROUPS)
            unrec = pg.evaluate("[...document.querySelectorAll('.dci-unrec li')].map(l => l.textContent.trim())")
            ign = pg.evaluate("[...document.querySelectorAll('.dci-ignored li')].map(l => l.textContent.replace(/\s+/g, ' ').trim())")
            got = {k: v for k, v in g.items() if k in WANT}
            print(name + ')', got, '| nicht erkannt:', unrec, '| weggelassen:', ign, '| Fehler:', errs)
            results.append(got == WANT and not unrec and any(x.startswith('Nordlicht Quartett') and 'artist' in x for x in ign) and not errs)
            ctx.close()
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_initialsmemo():
    """Credits Importer 3.39.8 (collected item K-8, after the review of block AW): the name chosen for initials of several names is
    remembered with the release ("Remember changes …" on): "JR" → Jane Roe chosen, the page loaded again and the same text read – the
    liner notes are Jane Roe's at once, credited "JR"; a credit typed by hand into a row of "JR" stays."""
    H.RELEASE_AC[:] = [(H.uid('dddddddd', 3420), 'Robert Rich', 'Robert Rich', '')]
    H.REMEMBER = False
    H.attr(9301, 'flute', 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    TEXT = "Recorded by Jane Roe\nFlute: Jim Rye\nLiner notes by JR"
    GROUPS = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(),
      [...g.querySelectorAll('[data-f=credit], [data-f=em-ac]')].map(x => x.value)])))()"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())

        def load_text():
            pg.wait_for_selector('#dci-open', timeout=20000)
            n0 = pg.evaluate("[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length")
            H.open_dashboard(pg)
            H.wait_for(pg, f"[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length > {n0}", 60)
            n1 = pg.evaluate("[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length")
            H.src_menu(pg, 'text-open')
            pg.fill('[data-f=text-src]', TEXT)
            pg.click('[data-act=text-load]')
            H.wait_for(pg, f"[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length > {n1}", 90)
            H.settle(pg, 1500)

        load_text()
        H.open_settings(pg, 'cache')
        pg.click('.dci-set-pane [data-set=remember]')
        H.settle(pg, 400)
        pg.locator('.dci-head [data-act=settings-open]').evaluate('b => b.click()')
        H.settle(pg, 300)
        print('Knöpfe:', pg.evaluate("[...document.querySelectorAll('[data-act=initials-use]')].map(b => b.textContent.trim())"), pg.evaluate(GROUPS))
        pg.locator('[data-act=initials-use]', has_text='Jane Roe').first.evaluate('b => b.click()')
        H.settle(pg, 1800)
        g1 = pg.evaluate(GROUPS)
        pg.reload()
        pg.add_script_tag(content=H.MAIN)
        load_text()
        g2 = pg.evaluate(GROUPS)
        print('vorher:', g1, '| neu geladen:', g2, '| Fehler:', errs)
        results.append('JR' not in g1 and 'JR' in g1.get('Jane Roe', []) and 'JR' not in g2 and 'JR' in g2.get('Jane Roe', []) and not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_typonote():
    """Credits Importer 3.37.13 (collected item 164).
    A) Discogs "Sxaophone" (one slip off: two letters swapped) – saxophone chosen: no role credit, the note "Probably a typo of
       “saxophone”: no role credit." and a line in the log; "credit “sxaophone” as written" – credited "sxaophone", the note "A
       spelling of its own …"; "a typo: no role credit" – empty again.
    B) Discogs "Taischigoto" (two letters off) – taishōgoto chosen: credited "taischigoto" (before: no role credit), the note "A
       spelling of its own: credited “taischigoto”.".
    C) ✕ next to the role credit of a row ("Tambourine [Toy]", credited "toy"): empty; it stays empty when the instrument is set
       again (made by hand).
    D) The entries as a matrix: ✕ in the line of drums (credited "drums") empties it for the line; staged without a credit."""
    H.attr(9150, 'saxophone', 14, 14)
    H.attr(9151, 'taishōgoto', 14, 14)
    H.attr(9152, 'tambourine', 14, 14)
    H.attr(9124, 'other instruments', 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    CREDITS = [('Sax Man', 'Sxaophone', 3061), ('Koto Man', 'Taischigoto', 3062), ('Tam Man', 'Tambourine [Toy]', 3063),
               ('Multi Man', 'Electric Guitar, Acoustic Guitar, Drums', 3064)]
    for n, r, i in CREDITS:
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
    Q = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      const tr = g && g.querySelector('tr.dci-row'); const q = tr && tr.querySelector('.dci-instr-guess'); const n = q && q.querySelector('.dci-guess-spell');
      const p = tr && tr.querySelector('[data-f=primary]'); const c = tr && tr.querySelector('[data-f=role-credit]');
      return tr ? { row: tr.dataset.row, instr: p ? p.value : '', credit: c ? c.value : '-', x: !!(tr.querySelector('.dci-rc-clear')),
        opts: q ? [...q.querySelectorAll('[data-act=instr-pick]')].map(b => b.dataset.instr) : null,
        note: n ? n.textContent.replace(/\\s+/g, ' ').trim() : '', as: n ? n.dataset.spellAs : '' } : null; }"""
    LOG = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent).filter(t => /typo|spelling of its own/.test(t))"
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
        # A) Sxaophone
        a0 = pg.evaluate(Q, 'Sax Man')
        sec = f'tr.dci-row[data-row="{a0["row"]}"]' if a0 else 'tr.none'
        pg.click(f'{sec} .dci-instr-guess [data-act=instr-pick][data-instr="saxophone"]')
        H.settle(pg, 400)
        a1 = pg.evaluate(Q, 'Sax Man')
        log1 = pg.evaluate(LOG)
        pg.click(f'{sec} .dci-guess-spell [data-act=instr-typo]')
        H.settle(pg, 400)
        a2 = pg.evaluate(Q, 'Sax Man')
        pg.click(f'{sec} .dci-guess-spell [data-act=instr-typo]')
        H.settle(pg, 400)
        a3 = pg.evaluate(Q, 'Sax Man')
        print('A) Sxaophone:', a0, '| saxophone:', a1, '| Log:', log1, '| as written:', a2, '| typo again:', a3)
        # ([Z-ALIASTYPO] 3.203.0, S390) one answer one letter off: chosen at once – by its own name a slip, without a role credit
        results.append(bool(a0) and 'saxophone' in (a0['opts'] or []) and a0['instr'] == 'saxophone' and a0['credit'] == '' and a0['as'] == 'typo'
                       and a1['instr'] == 'saxophone' and a1['credit'] == '' and a1['as'] == 'typo'
                       and a1['note'].startswith('Probably a typo of “saxophone”: no role credit.') and 'credit “sxaophone” as written' in a1['note']
                       and any('“Sxaophone” is probably a typo of saxophone' in t for t in log1)
                       and a2['credit'] == 'sxaophone' and a2['as'] == 'own' and a2['note'].startswith('A spelling of its own: credited “sxaophone”.')
                       and a3['credit'] == '' and a3['as'] == 'typo')
        # B) Taischigoto
        b0 = pg.evaluate(Q, 'Koto Man')
        ksec = f'tr.dci-row[data-row="{b0["row"]}"]' if b0 else 'tr.none'
        pg.click(f'{ksec} .dci-instr-guess [data-act=instr-pick][data-instr="taishōgoto"]')
        H.settle(pg, 400)
        b1 = pg.evaluate(Q, 'Koto Man')
        print('B) Taischigoto:', b0, '| taishōgoto:', b1)
        results.append(bool(b0) and 'taishōgoto' in (b0['opts'] or []) and b1['instr'] == 'taishōgoto' and b1['credit'] == 'taischigoto'
                       and b1['as'] == 'own' and b1['note'].startswith('A spelling of its own: credited “taischigoto”.'))
        # C) ✕ at the role credit of a row
        c0 = pg.evaluate(Q, 'Tam Man')
        tsec = f'tr.dci-row[data-row="{c0["row"]}"]' if c0 else 'tr.none'
        pg.click(f'{tsec} [data-act=rc-clear]')
        H.settle(pg, 400)
        c1 = pg.evaluate(Q, 'Tam Man')
        focus = pg.evaluate("(document.activeElement || {}).dataset ? document.activeElement.dataset.f : ''")
        pg.fill(f'{tsec} [data-f=primary]', 'tambourine')
        pg.press(f'{tsec} [data-f=primary]', 'Tab')
        H.settle(pg, 400)
        c2 = pg.evaluate(Q, 'Tam Man')
        print('C) Tambourine [Toy]:', c0, '| ✕:', c1, focus, '| instrument again:', c2)
        results.append(bool(c0) and c0['credit'] == 'toy' and c0['x'] and c1['credit'] == '' and focus == 'role-credit' and c2['credit'] == '')
        print('Fehler:', errs)
        results.append(not errs)
        # D) the entries as a matrix
        H.ENTRIES_VIEW = 'matrix'
        try:
            ctx2 = H.new_context(b)
            pg2, errs2 = H.open_mb_edit(ctx2, companion=False)
            pg2.on('dialog', lambda d: d.accept())
            pg2.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg2)
            H.wait_for(pg2, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg2, 1500)
            LINE = """(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Multi Man');
              const tr = g && [...g.querySelectorAll('tr.dci-em-line')].find(t => /^drums/.test((t.querySelector('[data-f=em-primary]') || {}).value || ''));
              return tr ? { line: tr.dataset.line, credit: (tr.querySelector('[data-f=em-credit]') || { value: '-' }).value, x: !!tr.querySelector('[data-act=rc-clear]') } : null; })()"""
            d0 = pg2.evaluate(LINE)
            if d0:
                pg2.click(f'tr.dci-em-line[data-line="{d0["line"]}"] [data-act=rc-clear]')
                H.settle(pg2, 500)
            d1 = pg2.evaluate(LINE)
            pg2.click('[data-act=apply]')
            H.settle(pg2, 1500)
            added = pg2.evaluate("""MB.relationshipEditor.state.added.map((r) => ((r.attributes && r.attributes.__tree) || []).map((x) => x.typeName + (x.credited_as ? ' [' + x.credited_as + ']' : '')))""")
            drums = [a for attrs in added for a in attrs if a.startswith('drums')]
            print('D) Matrix drums:', d0, '| ✕:', d1, '| staged:', sorted(set(drums)), '| Fehler:', errs2)
            results.append(bool(d0) and d0['credit'] == 'drums' and d0['x'] and d1['credit'] == '' and drums and all('[' not in a for a in drums) and not errs2)
            ctx2.close()
        finally:
            H.ENTRIES_VIEW = 'legacy'
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_stacked():
    """Credits Importer 3.38.7: names above (or below) the line with their instruments (collected item 167, rules S058, S059).
    A) The example pasted: Torben Snekkestad – saxophone (“saxophones”), trumpet –, Agusti Fernandez – piano –, Barry Guy – double
       bass (the names in normal case; until 3.38.6 an entry "& TRUMPET" with saxophone and five lines not recognized); nothing not
       recognized, no note, nothing in the log.
    B) The instruments above: "PIANO / Agusti Fernandez / DOUBLE BASS / Barry Guy" – the same.
    C) Not clear ("Jane Roe / PIANO / John Doe"): Jane Roe piano with the note "Read from lines with the name above its
       instruments – …" and "⇅ Instruments above the names"; the log says so; John Doe not recognized. "⇅" clicked: read again –
       John Doe piano, the note "… the instruments above the name …", "⇅ Names above the instruments"; Jane Roe not recognized;
       the log says so. [3.38.12] (F-5) In the dashboard, the source not read again: Max Mix, put on Skip before, stays on Skip.
       Another text: the names above again.
    D) In one line, S059: "Torben SNEKKESTAD – SAXOPHONES & TRUMPET" → Torben Snekkestad, "KUROSAWA Go – piano" → Kurosawa Go;
       "DJ Shadow – piano", "BMS Illustration – piano" stay; [3.38.12] (S060) "ABBA – piano" → Abba.
    E) The Discogs notes (S054): "Torben SNEKKESTAD" above "SAXOPHONES & TRUMPET" – an entry Torben Snekkestad from the notes,
       saxophone and trumpet."""
    H.attr(9160, 'trumpet', 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    EX = 'Torben SNEKKESTAD\nSAXOPHONES & TRUMPET\nAgusti FERNANDEZ\nPIANO\nBarry GUY\nDOUBLE BASS'
    NOTE = "[...document.querySelectorAll('.dci-stack-note')].map(n => [n.closest('section.dci-group').querySelector('.dci-gname strong').textContent.trim(), n.textContent.replace(/\\s+/g, ' ').trim()])"
    LOGS = "[...document.querySelectorAll('#dci-log li')].filter(li => /one above the other/.test(li.textContent)).map(li => [li.className, li.textContent.replace(/^\\S+\\s/, '').trim()])"
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        IMP = "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length"

        def wait_import(n):
            H.wait_for(pg, f"{IMP} > {n}", 90)
            H.settle(pg, 1200)

        def load(text):
            H.src_menu(pg, 'text-open')
            pg.fill('[data-f=text-src]', text)
            n = pg.evaluate(IMP)
            pg.click('[data-act=text-load]')
            wait_import(n)
            g = pg.evaluate(GK_ROWS)
            return {k: [(r[0], r[2], r[3]) for r in v['rows']] for k, v in g.items()}, pg.evaluate("[...document.querySelectorAll('.dci-unrec li')].map(li => li.textContent)")

        a, a_unrec = load(EX)
        a_note, a_log = pg.evaluate(NOTE), pg.evaluate(LOGS)
        print('A)', a, '| nicht erkannt:', a_unrec, '| Hinweis:', a_note, a_log)
        want = {'Torben Snekkestad': [('SAXOPHONES', 'saxophone', 'saxophones'), ('TRUMPET', 'trumpet', '')], 'Agusti Fernandez': [('PIANO', 'piano', '')],
                'Barry Guy': [('DOUBLE BASS', 'double bass', '')]}
        ok_a = all(a.get(k) == v for k, v in want.items()) and not any('TRUMPET' in k for k in a) and not a_unrec and not a_note and not a_log
        bb, b_unrec = load('PIANO\nAgusti Fernandez\nDOUBLE BASS\nBarry Guy')
        print('B)', bb, b_unrec)
        ok_b = bb.get('Agusti Fernandez') == [('PIANO', 'piano', '')] and bb.get('Barry Guy') == [('DOUBLE BASS', 'double bass', '')] and not b_unrec and not pg.evaluate(NOTE)
        # C) not clear
        c, c_unrec = load('Jane Roe\nPIANO\nJohn Doe\n\nMixed by Max Mix')
        c_note, c_log = pg.evaluate(NOTE), pg.evaluate(LOGS)
        btn = pg.evaluate("(document.querySelector('.dci-stack-note [data-act=stack-flip]') || {}).textContent")
        print('C)', c, c_unrec, '\n   Hinweis:', c_note, btn, '\n   Protokoll:', c_log)
        # [3.38.12] (F-5) a change in another row: Max Mix on Skip – it stays; the source is not read again
        mix = "section.dci-group:has(.dci-gname strong:text-is('Max Mix')) tr.dci-row"
        pg.locator(f'{mix} [data-act=level][data-level=skip]').first.click()
        H.settle(pg, 300)
        n = pg.evaluate(IMP)
        pg.click('.dci-stack-note [data-act=stack-flip]')
        H.settle(pg, 1500)
        c2_imports = pg.evaluate(IMP) - n
        c2_mix = pg.locator(f'{mix} [data-act=level][aria-pressed=true]').first.get_attribute('data-level')
        c2 = {k: [(r[0], r[2], r[3]) for r in v['rows']] for k, v in pg.evaluate(GK_ROWS).items()}
        c2_unrec, c2_note, c2_log = pg.evaluate("[...document.querySelectorAll('.dci-unrec li')].map(li => li.textContent)"), pg.evaluate(NOTE), pg.evaluate(LOGS)
        btn2 = pg.evaluate("(document.querySelector('.dci-stack-note [data-act=stack-flip]') || {}).textContent")
        print('   ⇅:', c2, c2_unrec, '\n   Hinweis:', c2_note, btn2, '\n   Protokoll:', c2_log, '| neu eingelesen:', c2_imports, '| Max Mix:', c2_mix)
        c3, _u = load('Jane Roe\nPIANO\nJohn Doe\n')
        print('   neuer Text:', c3)
        ok_c = c.get('Jane Roe') == [('PIANO', 'piano', '')] and 'John Doe' not in c and any('John Doe' in u for u in c_unrec) \
            and c_note == [['Jane Roe', 'Read from lines with the name above its instruments – their order was not clear. ⇅ Instruments above the names S058']] \
            and btn == '⇅ Instruments above the names' and any(cl == 'dci-log-warn' and 'read with the name above its instruments' in t and '(Jane Roe)' in t for cl, t in c_log) \
            and c2.get('John Doe') == [('PIANO', 'piano', '')] and 'Jane Roe' not in c2 and any('Jane Roe' in u for u in c2_unrec) \
            and c2_note == [['John Doe', 'Read from lines with the instruments above the name – their order was not clear. ⇅ Names above the instruments S058']] \
            and btn2 == '⇅ Names above the instruments' and any('now with the instruments above the names' in t for cl, t in c2_log) \
            and c2_imports == 0 and c2_mix == 'skip' and c3.get('Jane Roe') == [('PIANO', 'piano', '')]
        # D) one line
        d, d_unrec = load('Torben SNEKKESTAD – SAXOPHONES & TRUMPET\nKUROSAWA Go – piano\nDJ Shadow – piano\nABBA – piano\nBMS Illustration – piano')
        print('D)', d, d_unrec)
        # [3.38.12] (S060) a name all in capitals in normal case too: "ABBA" → "Abba" (MusicBrainz's spelling once linked)
        ok_d = d.get('Torben Snekkestad') == want['Torben Snekkestad'] and all(k in d for k in ('Kurosawa Go', 'DJ Shadow', 'Abba', 'BMS Illustration'))
        print('A)', ok_a, '| B)', ok_b, '| C)', ok_c, '| D)', ok_d)
        results += [ok_a, ok_b, ok_c, ok_d]
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    # E) the Discogs notes
    orig = H.discogs_release

    def rel():
        d = orig()
        d['notes'] = 'Torben SNEKKESTAD\nSAXOPHONES & TRUMPET\n\n' + d['notes']
        return d

    H.discogs_release = rel
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 1000)
            g = pg.evaluate(GK_ROWS)
            e = g.get('Torben Snekkestad')
            notes = pg.evaluate("[...document.querySelectorAll('section.dci-group')].filter(g => g.querySelector('.dci-gname strong').textContent.trim() === 'Torben Snekkestad').map(g => g.textContent.includes('From the Discogs notes'))")
            print('E) Notizen:', e and [(r[0], r[2], r[3]) for r in e['rows']], notes)
            results.append(bool(e) and [(r[0], r[2]) for r in e['rows']] == [('SAXOPHONES', 'saxophone'), ('TRUMPET', 'trumpet')] and notes == [True] and not errs)
            b.close()
    finally:
        H.discogs_release = orig
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_stackflip():
    """Credits Importer 3.38.12 (F-5; the independent review of block AP): ⇅ in the dashboard.
    A) "Jane Roe – piano" (clear) and "Jane Roe / PIANO / John Doe" (not clear): Jane Roe has two piano rows – the clear one and
       the one of the lines not clear; ⇅: John Doe piano, Jane Roe keeps her clear row; ⇅ again: as at first (John Doe gone).
    B) ⇅, then the same text imported again (remembered for the release): John Doe piano once, Jane Roe her clear row once.
    C) The Discogs notes "Jane Roe / PIANO / JOHN DOE", Discogs lists "Piano – John Doe": ⇅ gives no second piano row for
       John Doe (Discogs has it), Jane Roe – only from the lines not clear – is gone."""
    # ([3.280.0] the fixed waits kept here: the case times what it tests, or waits for another tab)
    TEXT = 'Jane Roe – piano\n\nJane Roe\nPIANO\nJohn Doe'
    IMP = "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length"
    rows = lambda pg: {k: [(r[0], r[2]) for r in v['rows']] for k, v in pg.evaluate(GK_ROWS).items()}
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, f"{IMP} > 0", 60)

        def load(text):
            H.src_menu(pg, 'text-open')
            pg.fill('[data-f=text-src]', text)
            n = pg.evaluate(IMP)
            pg.click('[data-act=text-load]')
            H.wait_for(pg, f"{IMP} > {n}", 90)
            pg.wait_for_timeout(1200)

        def flip():
            pg.click('.dci-stack-note [data-act=stack-flip]')
            pg.wait_for_timeout(1500)

        load(TEXT)
        a0 = rows(pg)
        flip()
        a1 = rows(pg)
        flip()
        a2 = rows(pg)
        print('A) zuerst:', a0, '\n   ⇅:', a1, '\n   ⇅ zurück:', a2)
        results.append(a0.get('Jane Roe') == [('piano', 'piano'), ('PIANO', 'piano')] and 'John Doe' not in a0
                       and a1.get('Jane Roe') == [('piano', 'piano')] and a1.get('John Doe') == [('PIANO', 'piano')]
                       and a2.get('Jane Roe') == [('piano', 'piano'), ('PIANO', 'piano')] and 'John Doe' not in a2)
        # B) ⇅, imported again
        flip()
        load(TEXT)
        b1 = rows(pg)
        print('B) ⇅ und neu eingelesen:', b1)
        results.append(b1.get('Jane Roe') == [('piano', 'piano')] and b1.get('John Doe') == [('PIANO', 'piano')])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    # C) the Discogs notes
    orig = H.discogs_release

    def rel():
        d = orig()
        d['notes'] = 'Jane Roe\nPIANO\nJOHN DOE\n\n' + d['notes']
        d['extraartists'].append({'name': 'John Doe', 'anv': '', 'role': 'Piano', 'tracks': '', 'id': 3501, 'join': ''})
        return d

    H.discogs_release = rel
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            pg.wait_for_timeout(1000)
            c0 = rows(pg)
            pg.click('.dci-stack-note [data-act=stack-flip]')
            H.wait_ok(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 30)
            pg.wait_for_timeout(1500)
            c1 = rows(pg)
            print('C) Notizen:', {k: v for k, v in c0.items() if k in ('Jane Roe', 'John Doe')}, '→ ⇅:', {k: v for k, v in c1.items() if k in ('Jane Roe', 'John Doe')})
            results.append(c0.get('Jane Roe') == [('PIANO', 'piano')] and c0.get('John Doe') == [('Piano', 'piano')]
                           and 'Jane Roe' not in c1 and c1.get('John Doe') == [('Piano', 'piano')] and not errs)
            b.close()
    finally:
        H.discogs_release = orig
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_ytroles():
    """Credits Importer 3.41.7 (collected items Z-AM, Z-CAM, Q-co; the credits of a YouTube video description pasted as a text):
    A) "Audio & Mixing Engineer: Julian Martlew": two rows, audio (engineer) and mix (until 3.41.6 the line was not recognized);
       "Mixed & Mastered By: Max Mix" likewise mix and mastering (the shared last word given to the part before it).
    B) "Cameras: Jim Beckmann, Carlos Cruz, Luke Knecht & Kendall Rock": each miscellaneous support with the task "cameras"
       (until 3.41.6 not recognized); "Camera Operator: Ann Op" miscellaneous support "camera operator"; "Cinematographer: Cin Ema"
       stays a role of its own (3.147.0: the type cinematographer – not "cameras").
    C) "Editor: Jim Beckmann" (the video's editing): miscellaneous support "editor", not MusicBrainz's "editor" (audio editing)."""
    H.lt(138, '5dcc52af-7064-4051-8d62-7d80f4c3c907', 'engineer', 'artist', 'recording', (1, 526))
    H.lt(140, 'ca8d6d99-b847-439c-b0ec-33d8a1b942bc', 'audio', 'artist', 'recording', (1, 526))
    H.lt(144, '40dff87a-e475-4aa6-b615-9935b564d756', 'editor', 'artist', 'recording', (1, 526))
    H.lt(1130, 'b367fae0-c4b0-48b9-a40c-f3ae4c02cf10', 'misc', 'artist', 'recording', (1150,))
    H.lt(1131, '0b63af5e-85b2-4891-8234-bddab251399d', 'misc', 'artist', 'release', (1150,))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    TEXT = """Audio & Mixing Engineer: Julian Martlew
Cameras: Jim Beckmann, Carlos Cruz, Luke Knecht & Kendall Rock
Camera Operator: Ann Op
Cinematographer: Cin Ema
Editor: Jim Beckmann
Mixed & Mastered By: Max Mix"""
    ROWS = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group')].map(g => [(g.querySelector('.dci-gname strong').dataset.name || g.querySelector('.dci-gname strong').textContent.trim()),
      [...g.querySelectorAll('tr.dci-row')].map(tr => { const t = tr.querySelector('[data-f=type]'); const c = tr.querySelector('[data-f=role-credit]');
        return [tr.querySelector('.dci-drole').dataset.raw.trim(), t ? (t.options[t.selectedIndex] || {}).text : '', c ? c.value : '-']; })])))()"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', TEXT)
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.settle(pg, 1500)
        g = pg.evaluate(ROWS)
        for k, v in g.items():
            print('   ', k, v)
        unrec = pg.evaluate("[...document.querySelectorAll('[data-el=unrecognized] li, .dci-unrec li')].map(li => li.textContent.trim())")
        a0 = [g.get('Julian Martlew'), g.get('Max Mix')]
        print('A)', a0)
        results.append(a0[0] and sorted(x[1] for x in a0[0]) == ['audio', 'mix'] and a0[1] and sorted(x[1] for x in a0[1]) == ['mastering', 'mix'])
        b0 = [[x[1:] for x in (g.get(n) or []) if x[0].startswith('Camera')] for n in ('Jim Beckmann', 'Carlos Cruz', 'Luke Knecht', 'Kendall Rock', 'Ann Op')] + [[x[1:] for x in (g.get('Cin Ema') or [])]]
        print('B)', b0)
        # ([3.147.0] Z-VIDEOCREW, R119) "Cinematographer" is MusicBrainz's type cinematographer – the test page has no such type: "Choose type …"
        results.append(b0[:4] == [[['misc', 'cameras']]] * 4 and b0[4] == [['misc', 'camera operator']]
                       and b0[5] in ([['cinematographer', '-']], [['Choose type …', '-']]))
        c0 = [x[1:] for x in (g.get('Jim Beckmann') or []) if x[0] == 'Editor']
        print('C)', c0, '| nicht erkannt:', unrec)
        results.append(c0 == [['misc', 'editor']] and not any('Audio & Mixing' in x or 'Cameras' in x for x in unrec))
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_hostask():
    """Credits Importer 3.41.8 (collected item Q-cn): "Host: Cheryl Waters" (a YouTube video description) – asked (Q012), nothing assumed:
    A) The row of each host: "Choose type …", the question "“Host”: spoken vocals credited “host” …, miscellaneous support “host”,
       or no relationship?" with three answers – spoken vocals (credited “host”) · miscellaneous support (task “host”) · skip the role
       (until 3.41.7 spoken vocals credited "Host" at once, R012); "Presenter" stays spoken vocals (R012).
    B) Answered: spoken vocals → vocal, spoken vocals, credited "host"; miscellaneous support → misc, task "host"; skip the role →
       the row on "Skip" (nothing of it staged); the log names each answer.
    C) (3.41.15, review) Spoken vocals, then "skip the role", then the level Recording again: the question is asked again and the row
       has no type (until 3.41.14 it kept spoken vocals "host" while "skip the role" showed as chosen)."""
    H.lt(1130, 'b367fae0-c4b0-48b9-a40c-f3ae4c02cf10', 'misc', 'artist', 'recording', (1150,))
    H.lt(1131, '0b63af5e-85b2-4891-8234-bddab251399d', 'misc', 'artist', 'release', (1150,))
    H.attr(9126, 'spoken vocals', 3, 3)
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    TEXT = "Host: Cheryl Waters\nHosted By: Pat Two\nHost: Sam Three\nPresenter: Pre Sent"
    ROW = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => (x.querySelector('.dci-gname strong').dataset.name || x.querySelector('.dci-gname strong').textContent.trim()) === name);
      const tr = g && g.querySelector('tr.dci-row'); if (!tr) return null; const t = tr.querySelector('[data-f=type]'); const p = tr.querySelector('[data-f=primary]');
      const c = tr.querySelector('[data-f=role-credit]'); const q = tr.querySelector('.dci-type-ask');
      return { type: t ? (t.options[t.selectedIndex] || {}).text : '', primary: p ? p.value : null, credit: c ? c.value : null, level: tr.className.match(/dci-lv-(\\w+)/)[1],
        ask: q ? q.textContent.replace(/\\s+/g, ' ').trim() : null, opts: q ? [...q.querySelectorAll('[data-act=type-pick]')].map(b => b.textContent.trim()) : [] }; }"""
    PICK = """([name, n]) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => (x.querySelector('.dci-gname strong').dataset.name || x.querySelector('.dci-gname strong').textContent.trim()) === name);
      g.querySelector(`tr.dci-row [data-act=type-pick][data-opt="${n}"]`).click(); }"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', TEXT)
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.settle(pg, 1200)
        a0 = [pg.evaluate(ROW, n) for n in ('Cheryl Waters', 'Pat Two', 'Pre Sent')]
        print('A)', a0)
        results.append(a0[0] is not None and a0[0]['type'] == 'Choose type …' and a0[0]['opts'] == ['spoken vocals (credited “host”)', 'miscellaneous support (task “host”)', 'skip the role']
                       and a0[0]['ask'].startswith('“Host”: spoken vocals (the host speaks on the recording)') and a0[1] and a0[1]['opts'] == a0[0]['opts']
                       and a0[2] and a0[2]['type'] == 'vocal' and a0[2]['primary'] == 'spoken vocals' and not a0[2]['opts'])
        for n, k in (('Cheryl Waters', 0), ('Pat Two', 1), ('Sam Three', 2)):
            pg.evaluate(PICK, [n, k])
            H.settle(pg, 400)
        b0 = [pg.evaluate(ROW, n) for n in ('Cheryl Waters', 'Pat Two', 'Sam Three')]
        logs = [x[9:] for x in pg.locator('#dci-log li').all_inner_texts() if '“Host”' in x or '“Hosted By”' in x]
        print('B)', b0, '\n  ', logs)
        results.append([b0[0]['type'], b0[0]['primary'], b0[0]['credit'], b0[0]['level']] == ['vocal', 'spoken vocals', 'host', 'recording']
                       and [b0[1]['type'], b0[1]['credit'], b0[1]['level']] == ['misc', 'host', 'recording'] and b0[2]['level'] == 'skip' and len(logs) == 3)
        # C) (3.41.15, review) spoken vocals, then "skip the role", then back on Recording: asked again, no type kept
        pg.evaluate(PICK, ['Cheryl Waters', 2]); H.settle(pg, 300)
        pg.evaluate("""(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => (x.querySelector('.dci-gname strong').dataset.name || x.querySelector('.dci-gname strong').textContent.trim()) === name);
          g.querySelector('tr.dci-row [data-act=level][data-level=recording]').click(); }""", 'Cheryl Waters')
        H.settle(pg, 400)
        c0 = pg.evaluate(ROW, 'Cheryl Waters')
        print('C)', c0)
        results.append(c0 and c0['level'] == 'recording' and c0['type'] == 'Choose type …' and c0['ask'].startswith('“Host”: spoken vocals (the host speaks') and len(c0['opts']) == 3)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_fbh389():
    """Credits Importer 3.89.0 (collected item Z-FBH, rule S140): a line of a profile alone below a name.
    A) In Node: "fb: amp.puttipong", "ig: amp_p" below "Photography: Amp Puttipong" – his links facebook.com/amp.puttipong and
       instagram.com/amp_p/; "yt:", "bandcamp:", "sc:", "tw:" below "Mixed By: Tom Smith"; "@janedoe.audio" below "Mastering: Jane
       Doe" – Instagram; the lines left out as profiles, nothing not recognized. "fb: x" with no name above: not recognized, as before.
       (review) "Recorded by Alice at Studio X" / "ig: alice": Alice's (not the studio's); a heading "Mixed by:" / "Bob Smith" / "Ann Lee" /
       "fb: ann.mix": Ann Lee's; after an empty line or "x: 3": not taken.
    B) In the dashboard: nothing not recognized, the line left out on purpose; Amp Puttipong found by his Facebook link; the link not
       shown (only in the background)."""
    import json
    import subprocess
    TEXT = "Photography: Amp Puttipong\nfb: amp.puttipong\nig: amp_p\nMastering: Jane Doe\n@janedoe.audio\nMixed By: Tom Smith\nyt: tomsmithmusic\nbandcamp: tomsmith\nsc: tom-smith\ntw: tsmith"
    NODE = r"""
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const isRole = (r) => /^(Photography|Mastering|Mixed By|Produced By|Recorded By|Guitar|Video By)$/i.test(r);
const out = JSON.parse(process.argv[2]).map((t) => {
  const r = m.SOURCES.text.parse(t, { isRole, isCompanyRole: () => false, resolveTracks: () => null });
  return [r.credits.map((c) => [c.who.name, c.who.links || []]), (r.ignored || []).map((x) => x.why), r.unrecognized];
});
console.log(JSON.stringify(out));
"""
    results = []
    MORE = ['Recorded by Alice at Studio X\nig: alice', 'Guitar: Carl\nMixed by:\nBob Smith\nAnn Lee\nfb: ann.mix', 'Video by Bob\n\n@label_official', 'Mixed By: Tom Smith\nx: 3']
    js = subprocess.run(['node', '-e', NODE, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps([TEXT, 'fb: lonely.handle\nProduced By: Ann Lee', *MORE])], capture_output=True, text=True)
    if js.returncode:
        print(js.stderr[-1500:])
    got = json.loads(js.stdout) if not js.returncode else []
    print('A)', got)
    want = [['Amp Puttipong', ['https://www.facebook.com/amp.puttipong', 'https://www.instagram.com/amp_p/']], ['Jane Doe', ['https://www.instagram.com/janedoe.audio/']],
            ['Tom Smith', ['https://www.youtube.com/@tomsmithmusic', 'https://tomsmith.bandcamp.com/', 'https://soundcloud.com/tom-smith', 'https://twitter.com/tsmith']]]
    links = lambda g: {n: l for n, l in g[0] if l}
    results.append(len(got) == 6 and got[0][0] == want and got[0][1] == ['profile'] * 7 and got[0][2] == [] and got[1][2] == ['fb: lonely.handle']
                   and links(got[2]) == {'Alice': ['https://www.instagram.com/alice/']} and links(got[3]) == {'Ann Lee': ['https://www.facebook.com/ann.mix']}
                   and links(got[4]) == {} and links(got[5]) == {})
    AMP = H.uid('cccccccc', 389)
    H.WEB_URLS['https://www.facebook.com/amp.puttipong'] = (AMP, 'Amp Puttipong')
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', TEXT.split('\nMastering')[0])
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.wait_still(pg, "document.body.innerHTML", 10, 300)
        unrec = pg.evaluate("[...document.querySelectorAll('.dci-unrec li')].map(li => li.textContent)")
        ign = pg.evaluate("[...document.querySelectorAll('.dci-ignored li .dci-ign-text')].map(li => li.textContent)")
        amp = pg.evaluate(f"""(() => {{ const g = [...document.querySelectorAll('section.dci-group')].find(x => /Amp Puttipong/.test(x.querySelector('.dci-gname').textContent));
          return g ? [g.className.match(/dci-st-(\\w+)/)[1], [...g.querySelectorAll('[data-act=name-use]')].map(b => b.dataset.mbid), g.querySelectorAll('.dci-weblink').length,
            (g.innerHTML.match(/{AMP}/) || []).length > 0] : null; }})()""")
        print('B)', unrec, ign, amp)
        results.append(unrec == [] and any(x.startswith('fb: amp.puttipong') for x in ign) and amp is not None and amp[3] and amp[2] == 0)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_cimp3101():
    """Credits Importer 3.101.0 (collected items Z-CIMP, Z-ABBR, Z-RSOC; rules S160–S166): the back of "The Throes" (CIMP #384) pasted –
    track titles with their writers below ("Ken Filiano (FlizmoMusic-BMI) / Nate Wooley" + "(4WordSeaMusic-BMI)"), the lineup, "track 2 DUO:
    K.Filiano (b) + N.Wooley (tpt)", "track 3 SOLO: T.Fujiwara (d)", cover art, typesetting, hospitality, the series, the catalogue number,
    the address.
    A) Nothing not recognized; the duo, the series, the catalogue number, the address, the title of the cover's picture left out as such.
    B) The lineup: Nate Wooley trumpet on tracks 1–3 (not in the duo of track 4), Taylor Ho Bynum cornet 1, 3, 4, Ken Filiano bass on all
       four, Tomas Fujiwara drums 1, 3 (not in the duos); Kara D. Rusch artwork "cover art", Hillary J. Ryan design "typesetting", Susan Rusch
       miscellaneous support "hospitality" – all on the release.
    C) The works matrix: Ken Filiano and Nate Wooley writers of track 2, Taylor Ho Bynum of 1 and 4; FlizmoMusic publishes 2 and 4.
    D) BMI (rights society): its entry on Skip with the note of the quick switch (S160 off by default).
    E) The series: "Spirit Room Series", no "Create series", MusicBrainz's series of that name suggested; chosen – the release part of it,
       number 247.
    F) "track 3 SOLO": asked at Tomas Fujiwara; "Attribute “solo”" – his drums on track 3 with "solo" (a row of its own).
    G) The quick switch "Take rights societies" on: BMI on the release, without the note."""
    import copy
    titles0, ac0, lts0, attrs0 = list(H.TITLES), list(H.RELEASE_AC), copy.deepcopy(H.LTS), copy.deepcopy(H.ATTRS)
    linked0 = copy.deepcopy({k: H.LINKED.get(k) for k in ('link_type', 'link_attribute_type')})
    H.TITLES[:] = ['The Throes', 'KFNW', 'Face To The Sun', 'KFTHB']
    H.RELEASE_AC[:] = [(H.uid('dddddddd', 3384), 'Nate Wooley + Taylor Ho Bynum Quartet', 'Nate Wooley + Taylor Ho Bynum Quartet', '')]
    H.attr(9120, 'trumpet', 14, 14)
    H.attr(9121, 'cornet', 14, 14)
    H.lt(993, H.uid('1aaa0000', 993), 'artwork', 'artist', 'release', (1, 1150))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    SER = H.uid('5e5e5e5e', 1)
    H.COMPANIES[9950] = ('series', SER, 'Spirit Room Series')
    TEXT = """NATE WOOLEY + TAYLOR HO BYNUM QUARTET
THE THROES
1. The Throes
Taylor Ho Bynum (ThobulousMusic-BMI)
2. KFNW
Ken Filiano (FlizmoMusic-BMI) / Nate Wooley
(4WordSeaMusic-BMI)
3. Face To The Sun
Nate Wooley (4WordSeaMusic-BMI)
4. KFTHB
Ken Filiano (FlizmoMusic-BMI) / Taylor Ho Bynum
(ThobulousMusic-BMI)
Nate Wooley - trumpet
Taylor Ho Bynum - cornet
Ken Filiano - bass
Tomas Fujiwara - drums
track 2 DUO: K.Filiano (b) + N.Wooley (tpt)
track 4 DUO: K.Filiano (b) + T.H.Bynum (cornet)
track 3 SOLO: T.Fujiwara (d)
Recorded at The Spirit Room, Rossie, NY, April 21, 2008
Produced by Robert D. Rusch
Cover art: The Weight by Kara D. Rusch
Typesetting: Hillary J. Ryan
Hospitality: Susan Rusch
Spirit Room Series Vol.247
CIMP #384
CIMP Records, Village Hall, Redwood, NY 13679-0129 USA"""
    GROUPS = """(() => [...document.querySelectorAll('section.dci-group')].map(g => [(g.querySelector('.dci-gname strong').dataset.name || g.querySelector('.dci-gname strong').textContent.trim()),
      [...g.querySelectorAll('tr.dci-row')].map(tr => { const t = tr.querySelector('[data-f=type]'); const lv = tr.querySelector('[data-act=level][aria-pressed=true]');
        return [t ? (t.options[t.selectedIndex] || {}).text : '', (tr.querySelector('[data-f=credit-role], [data-f=role-credit], [data-f=rc]') || { value: '' }).value,
          lv ? lv.dataset.level : '', (tr.querySelector('[data-tcount]') || { textContent: '' }).textContent.trim(), [...tr.querySelectorAll('[data-f=flag]:checked, [data-f=flags]:checked')].map(c => c.value)]; }),
      [...g.querySelectorAll('.dci-note')].map(n => n.textContent.trim()), !!g.querySelector('[data-act=other-create]'), [...g.querySelectorAll('[data-act=name-use]')].map(b => b.textContent.trim()),
      !!g.querySelector('[data-el=solo-ask]')]))()"""
    results = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.settle(pg, 500)
            H.src_menu(pg, 'text-open')
            pg.fill('[data-f=text-src]', TEXT)
            pg.fill('[data-f=text-origin]', 'Back cover')
            pg.click('[data-act=text-load]')
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
            H.settle(pg, 1500)
            unrec = pg.evaluate("[...document.querySelectorAll('.dci-unrec li')].map(li => li.textContent)")
            ign = pg.evaluate("[...document.querySelectorAll('.dci-ignored li .dci-ign-text')].map(li => li.textContent)")
            print('A)', unrec, ign)
            results.append(unrec == [] and {'track 2 DUO: K.Filiano (b) + N.Wooley (tpt)', 'Spirit Room Series Vol.247', 'CIMP #384', 'The Weight'} <= set(ign)
                           and any('Redwood, NY' in x for x in ign))
            g = {x[0]: x for x in pg.evaluate(GROUPS)}
            for k, v in g.items():
                print('   ', k, v[1:])
            rows = lambda n: g.get(n, [n, [], [], False, [], False])[1]
            print('B)', {n: rows(n) for n in ('Nate Wooley', 'Taylor Ho Bynum', 'Ken Filiano', 'Tomas Fujiwara', 'Kara D. Rusch', 'Hillary J. Ryan', 'Susan Rusch')})
            n = lambda name: [r[3] for r in rows(name)]
            results.append(n('Nate Wooley') == ['3 of 4 tracks'] and n('Taylor Ho Bynum') == ['3 of 4 tracks'] and n('Tomas Fujiwara') == ['2 of 4 tracks']
                           and n('Ken Filiano') == ['4 of 4 tracks'] and rows('Kara D. Rusch')[0][:3] == ['artwork', 'cover art', 'release']
                           and rows('Hillary J. Ryan')[0][:3] == ['design', 'typesetting', 'release'] and rows('Susan Rusch')[0][1:3] == ['hospitality', 'release'])
            cols = pg.evaluate("""(() => { const out = {}; document.querySelectorAll('.dci-matrix th[data-colhead]').forEach((th) => {
              const name = (th.querySelector('.dci-mx-colname .dci-mblink, .dci-mx-colname strong') || {}).textContent.replace(/^MB/, '').trim();
              if (out[name]) return;
              out[name] = [...document.querySelectorAll(`.dci-mx-cell[data-col="${th.dataset.colhead}"]`)].filter(c => c.classList.contains('dci-mx-on'))
                .map(c => Number(c.closest('tr').dataset.work) + 1); }); return out; })()""")
            print('C)', cols)
            results.append(cols.get('Ken Filiano') == [2, 4] and cols.get('Nate Wooley') == [2, 3] and cols.get('Taylor Ho Bynum') == [1, 4] and cols.get('FlizmoMusic') == [2, 4])
            bmi = g.get('BMI')
            print('D)', bmi)
            results.append(bool(bmi) and all(r[2] in ('', 'skip') for r in bmi[1]) and any('Rights societies are not taken' in n for n in bmi[2]))
            ser = g.get('Spirit Room Series')
            print('E)', ser)
            sec = pg.evaluate("[...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Spirit Room Series').dataset.group")
            pg.click(f'section[data-group="{sec}"] [data-act=name-use]')
            H.settle(pg, 500)
            ser2 = {x[0]: x for x in pg.evaluate(GROUPS)}.get('Spirit Room Series')
            print('   ', ser2)
            results.append(bool(ser) and not ser[3] and ser[4] and any('series named in the text' in n for n in ser[2]) and bool(ser2) and ser2[1][0][2] == 'release')
            tf = pg.evaluate("[...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Tomas Fujiwara').dataset.group")
            ask = g.get('Tomas Fujiwara', [0, 0, 0, 0, 0, False])[5]
            pg.click(f'section[data-group="{tf}"] [data-act=solo-ans][data-ans=solo]')
            H.settle(pg, 500)
            f = {x[0]: x for x in pg.evaluate(GROUPS)}.get('Tomas Fujiwara')
            print('F)', ask, f)
            results.append(ask and bool(f) and [r[3:] for r in f[1]] == [['1 of 4 tracks', []], ['1 of 4 tracks', ['solo']]] and not f[5])
            print('Fehler:', errs)
            results.append(not errs)
            # G) the quick switch "Take rights societies" on: BMI taken (on the release)
            ctx2 = H.new_context(b)
            pg2, errs2 = H.open_mb_edit(ctx2, companion=False)
            pg2.on('dialog', lambda d: d.accept())
            pg2.evaluate("localStorage.setItem('dci-rules-off', JSON.stringify(['+S160']))")
            pg2.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg2)
            H.settle(pg2, 500)
            H.src_menu(pg2, 'text-open')
            pg2.fill('[data-f=text-src]', TEXT)
            pg2.click('[data-act=text-load]')
            H.wait_for(pg2, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
            H.settle(pg2, 1000)
            g2 = {x[0]: x for x in pg2.evaluate(GROUPS)}.get('BMI')
            print('G)', g2)
            results.append(bool(g2) and g2[1][0][2] == 'release' and not any('Rights societies are not taken' in n for n in g2[2]) and not errs2)
            b.close()
    finally:
        H.TITLES[:] = titles0
        H.RELEASE_AC[:] = ac0
        H.LTS.clear()
        H.LTS.update(lts0)
        H.ATTRS.clear()
        H.ATTRS.update(attrs0)
        H.LINKED.update(linked0)
        H.COMPANIES.pop(9950, None)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_abbr3101():
    """Credits Importer 3.101.0 (collected item Z-ABBR, rule S166; Z-CIMP S161, S164, S165) in Node: instrument abbreviations only in short form –
    "Nate Wooley tpt" trumpet, "Ken Filiano (b)" bass, "Ann Lee - ts, ss" tenor and soprano saxophone; "Bo Diaz tb" with "Bo Diaz - tuba" elsewhere:
    tuba (no second credit), "Cy Moe tb" alone: trombone, tuba named as the other reading; "Bass: Ken Filiano" and "Ann Lee - trumpet" as
    before; the writer lines joined over two lines ("… / Tomas" + "Fujiwara (Tomas Fujiwara-BMI)"); "Jazz Masters Series No. 12" a series
    with its number; "ECM 1234" and "P.O. Box 12, Oslo" left out as catalogue number and address."""
    import json
    import subprocess
    NODE = r"""
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const isRole = (phrase) => { const p = m.parseRoleNotation(phrase)[0]; if (!p || !p.base || /\d/.test(p.base)) return false;
  const r = m.mapRole(p.base, p.mods); return !!(r.rule && r.rule !== 'R096' && !r.fallback) || !!r.translated
    || /^(piano|bass|guitar|drums|vocals|trumpet|trombone|tuba|tenor saxophone|soprano saxophone|cornet)$/i.test(p.base); };
const isCompanyRole = (role) => /published|rights society|recorded at|part of series/i.test(role);
const titles = ['Alpha', 'Beta'];
const resolveTitles = (ts) => { const indexes = new Set(); const unresolved = []; ts.forEach((t) => { const i = titles.findIndex((x) => x.toLowerCase() === String(t).toLowerCase()); if (i >= 0) indexes.add(i); else unresolved.push(t); }); return { indexes, unresolved }; };
const resolveTracks = (spec) => { const n = Number(String(spec).trim()); return n >= 1 && n <= 2 ? new Set([n - 1]) : null; };
const text = ['Nate Wooley tpt', 'Ken Filiano (b)', 'Ann Lee - ts, ss', 'Bo Diaz - tuba', 'Bo Diaz tb', 'Cy Moe tb', 'Bass: Kim Bass', 'Pat Poe - trumpet',
  '1. Alpha', 'Nate Wooley (4WordSeaMusic-BMI) / Tomas', 'Fujiwara (Tomas Fujiwara-BMI)', '2. Beta', 'Kim Bass (Bassy-BMI)',
  'Jazz Masters Series No. 12', 'ECM 1234', 'P.O. Box 12, Oslo'].join('\n');
const r = m.SOURCES.text.parse(text, { isRole, isCompanyRole, resolveTracks, resolveTitles, trackCount: 2, titleNames: titles });
const tr = (w) => (w && w.all ? 'all' : w && w.indexes ? w.indexes.map((i) => i + 1).join(',') : '');
console.log(JSON.stringify({ credits: r.credits.map((c) => [c.who.name, c.base || c.role, tr(c.tracks), (c.abbrAlt || []).join('/')]),
  companies: r.companies.map((c) => [c.who.name, c.role, tr(c.tracks)]), series: r.series.map((x) => [x.name, x.number]), unrec: r.unrecognized,
  ign: r.ignored.map((x) => [x.text, x.why]) }));
"""
    js = subprocess.run(['node', '-e', NODE, str(H.ROOT / 'mb-vibecode-credits-importer.user.js')], capture_output=True, text=True)
    out = json.loads(js.stdout) if not js.returncode else {'error': js.stderr[-500:]}
    print(json.dumps(out, ensure_ascii=False, indent=0)[:3000])
    cr = out.get('credits', [])
    want = [['Nate Wooley', 'trumpet', 'all', ''], ['Ken Filiano', 'bass', 'all', ''], ['Ann Lee', 'tenor saxophone', 'all', ''], ['Ann Lee', 'soprano saxophone', 'all', ''],
            ['Bo Diaz', 'tuba', 'all', ''], ['Cy Moe', 'trombone', 'all', 'tuba'], ['Kim Bass', 'bass', 'all', ''], ['Pat Poe', 'trumpet', 'all', ''],
            ['Nate Wooley', 'Written', '1', ''], ['Tomas Fujiwara', 'Written', '1', ''], ['Kim Bass', 'Written', '2', '']]
    norm = lambda x: [x[0], x[1].split('-')[0] if x[1].lower().startswith('written') else x[1].lower(), x[2], x[3]]
    ok = [norm(c) for c in cr] == want if cr else False
    ok = ok and ['Tomas Fujiwara', 'Published By', '1'] in out.get('companies', []) and ['4WordSeaMusic', 'Published By', '1'] in out.get('companies', []) \
        and out.get('series') == [['Jazz Masters Series', '12']] and out.get('unrec') == [] \
        and ['ECM 1234', 'catno'] in out.get('ign', []) and ['P.O. Box 12, Oslo', 'address'] in out.get('ign', [])
    # (review) read as before: a studio with a ZIP code, a heading of abbreviations, a publisher's bracket below a title, a publisher under a
    # title, a cover photographer with a particle; a long line of capitals read at once (no runaway pattern)
    NODE2 = NODE.split('const text = ')[0] + r"""
const text2 = ['Recorded at Systems Two, Brooklyn, NY 11234', 'Rhythm: p, b, d', '1. Alpha', '(Harms Inc.-ASCAP)', '2. Beta', 'Warner Chappell Music (ASCAP)',
  'Cover photo: Pedro de Alcantara'].join('\n');
const t0 = Date.now();
m.SOURCES.text.parse('N' + 'O'.repeat(90) + '\n' + 'A'.repeat(160) + 'H!!!', { isRole, isCompanyRole, resolveTracks, resolveTitles, trackCount: 2, titleNames: titles });
const ms = Date.now() - t0;
const r2 = m.SOURCES.text.parse(text2, { isRole, isCompanyRole, resolveTracks, resolveTitles, trackCount: 2, titleNames: titles });
console.log(JSON.stringify({ ms, credits: r2.credits.map((c) => [c.who.name, c.role]), companies: r2.companies.map((c) => [c.who.name, c.role]) }));
"""
    js2 = subprocess.run(['node', '-e', NODE2, str(H.ROOT / 'mb-vibecode-credits-importer.user.js')], capture_output=True, text=True)
    out2 = json.loads(js2.stdout) if not js2.returncode else {'error': js2.stderr[-500:]}
    print('review:', out2)
    c2 = out2.get('credits', [])
    ok = ok and out2.get('ms', 9999) < 1000 and ['Systems Two', 'Recorded At'] in out2.get('companies', []) and not any(x[0] in ('Rhythm', 'Harms Inc.', 'Warner Chappell Music') for x in c2) \
        and any(x[0] == 'Pedro de Alcantara' for x in c2)
    print('Ergebnis:', 'OK' if ok else 'FEHLER', [ok])


def case_abbr3102():
    """Credits Importer 3.102.0 (collected item Z-ABBR2, rule S166): an abbreviation of two readings asked at the row – "Cy Moe tb" pasted:
    "“tb” is an abbreviation – which instrument?" with trombone · tuba, no instrument yet, the row not ready ("choose the instrument “tb” stands for"; until
    3.101.0 trombone with a note naming tuba); tuba chosen: the instrument tuba, the row without that issue, the buttons still there (tuba
    pressed). "Nate Wooley tpt" (one reading): no question. C) (review) "Di Roe tb", trombone typed into the field: answered as well."""
    import copy
    attrs0 = copy.deepcopy(H.ATTRS)
    linked0 = copy.deepcopy(H.LINKED.get('link_attribute_type'))
    for i, n in ((9120, 'trumpet'), (9130, 'trombone'), (9135, 'tuba')):
        H.attr(i, n, 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    ROW = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      if (!g) return null; const tr = g.querySelector('tr.dci-row'); const a = g.querySelector('[data-el=abbr-ask]'); const pr = tr && tr.querySelector('[data-f=primary]');
      return { ask: a ? a.textContent.replace(/\\s+/g, ' ').trim() : '', pressed: a ? [...a.querySelectorAll('[aria-pressed=true]')].map(b => b.textContent.trim()) : [],
        primary: pr ? pr.value : '', status: (g.querySelector('.dci-status') || { textContent: '' }).textContent.trim() }; }"""
    results = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.settle(pg, 500)
            H.src_menu(pg, 'text-open')
            pg.fill('[data-f=text-src]', 'Cy Moe tb\nNate Wooley tpt')
            pg.click('[data-act=text-load]')
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
            H.settle(pg, 1000)
            cy, nw = pg.evaluate(ROW, 'Cy Moe'), pg.evaluate(ROW, 'Nate Wooley')
            print('A)', cy, nw)
            results.append(bool(cy) and cy['ask'].startswith('“tb” is an abbreviation – which instrument?') and 'trombone' in cy['ask'] and 'tuba' in cy['ask']
                           and 'choose the instrument “tb” stands for' in cy['status'] and cy['primary'] == '' and bool(nw) and nw['ask'] == '' and nw['primary'] == 'trumpet')
            sec = pg.evaluate("[...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Cy Moe').dataset.group")
            pg.click(f'section[data-group="{sec}"] [data-el=abbr-ask] [data-act=instr-pick][data-instr=tuba]')
            H.settle(pg, 600)
            cy2 = pg.evaluate(ROW, 'Cy Moe')
            print('B)', cy2)
            results.append(bool(cy2) and cy2['primary'] == 'tuba' and cy2['pressed'] == ['tuba'] and 'stands for' not in cy2['status'])
            # C) (review) a second import of the text: the question again; the instrument typed into the field answers it too
            H.src_menu(pg, 'text-open')
            pg.fill('[data-f=text-src]', 'Di Roe tb')
            pg.click('[data-act=text-load]')
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 3", 90)
            H.settle(pg, 1000)
            sec2 = pg.evaluate("[...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Di Roe').dataset.group")
            pg.fill(f'section[data-group="{sec2}"] [data-f=primary]', 'trombone')
            pg.press(f'section[data-group="{sec2}"] [data-f=primary]', 'Tab')
            H.settle(pg, 600)
            dr = pg.evaluate(ROW, 'Di Roe')
            print('C)', dr)
            results.append(bool(dr) and dr['primary'] == 'trombone' and 'stands for' not in dr['status'] and dr['ask'].startswith('“tb” (abbreviation):'))
            print('Fehler:', errs)
            results.append(not errs)
            b.close()
    finally:
        H.ATTRS.clear()
        H.ATTRS.update(attrs0)
        H.LINKED['link_attribute_type'] = linked0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_cimp3107():
    """Credits Importer 3.107.0 (collected item Z-CIMP2, rule S161) in Node: the track list of "The Throes" (CIMP #384) as the text
    recognition reads the cover – each title with its length ("1. The Throes 07:21"), its writers and publishers below (also broken over
    two lines), the society misread ("FlizmoMusic-BM!)", "4WordSeaMusic-BMI}", "FlizmoMusic-BMI!)"), a number run into its title
    ("9.... on a Stamp!?"; MusicBrainz: "… on a Stamp!?").
    A) Every track its writers and their publishers, nothing not recognized, no publisher "Tomas Fujiwara (Tomas Fujiwara".
    B) The list with writers only below every second title (the other titles alone, one after the other): those writers on their tracks,
       the titles alone left out as titles (none not recognized)."""
    import json
    import subprocess
    OCR = '1. The Throes 07:21\nTomas Fujiwara (Tomas Fujiwara-BMI)\n2. KFNW 03:12\nKen Filiano (FlizmoMusic-BMI) / Nate Wooley\n(4WordSeaMusic-BMI)\n3. Face to the Sun 07:51\nNate Wooley (4WordSeaMusic-BMI}\n4. KFTHB 08:48\nKen Filiano (FlizmoMusic-BM!) / Taylor Ho Bynum\n(ThobulousMusic-BMI)\n5. Narrows 14:31\nKen Filiano (FlizmoMusic-BMI!)\n6. NWTF 04:14\nNate Wooley (4WordSeaMusic-BMI) / Tomas\nFujiwara (Tomas Fujiwara-BMI)\n7. Ish 08:54\nTaylor Ho Bynum (ThobulousMusic-BMI)\n8. TFTHB 03:00\nTomas Fujiwara (Tomas Fujiwara-BMI) /\nTaylor Ho Bynum (ThobulousMusic-BM!)\n9.... on a Stamp!? 09:58\nTaylor Ho Bynum (ThobulousMusic-BMI)\n10. Back to My Steel 09:08\nNate Wooley (4WordSeaMusic-BMI)'
    EVEN = '\n'.join(['1. The Throes 07:21', '2. KFNW 03:12', 'Ken Filiano (FlizmoMusic-BMI) / Nate Wooley (4WordSeaMusic-BMI)', '3. Face to the Sun 07:51',
                      '4. KFTHB 02:48', 'Ken Filiano (FlizmoMusic-BMI) / Taylor Ho Bynum (ThobulousMusic-BMI)', '5. Narrows 14:31'])
    NODE = r"""
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const isRole = (phrase) => { const p = m.parseRoleNotation(phrase)[0]; if (!p || !p.base || /\d/.test(p.base)) return false;
  const r = m.mapRole(p.base, p.mods); return !!(r.rule && r.rule !== 'R096' && !r.fallback) || !!r.translated; };
const isCompanyRole = (role) => /published|rights society|recorded at|part of series/i.test(role);
const titles = ['The Throes', 'KFNW', 'Face to the Sun', 'KFTHB', 'Narrows', 'NWTF', 'Ish', 'TFTHB', '… on a Stamp!?', 'Back to My Steel'];
const key = (t) => String(t).toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
const resolveTitles = (ts) => { const indexes = new Set(); const unresolved = []; ts.forEach((t) => { const i = titles.findIndex((x) => key(x) === key(t)); if (i >= 0) indexes.add(i); else unresolved.push(t); }); return { indexes, unresolved }; };
const resolveTracks = (spec) => { const n = Number(String(spec).trim()); return n >= 1 && n <= 10 ? new Set([n - 1]) : null; };
const tr = (w) => (w && w.all ? 'all' : w && w.indexes ? w.indexes.map((i) => i + 1).join(',') : '');
const out = JSON.parse(process.argv[2]).map((text) => { const r = m.SOURCES.text.parse(text, { isRole, isCompanyRole, resolveTracks, resolveTitles, trackCount: 10, titleNames: titles });
  return { credits: r.credits.map((c) => [c.who.name, tr(c.tracks)]), pubs: r.companies.filter((c) => /published/i.test(c.role)).map((c) => [c.who.name, tr(c.tracks)]),
    unrec: r.unrecognized, titles: r.ignored.filter((x) => x.why === 'trackTitle').length }; });
console.log(JSON.stringify(out));
"""
    js = subprocess.run(['node', '-e', NODE, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps([OCR, EVEN])], capture_output=True, text=True)
    out = json.loads(js.stdout) if not js.returncode else [{'error': js.stderr[-800:]}]
    print(json.dumps(out, ensure_ascii=False)[:3000])
    a = out[0]
    want = [['Tomas Fujiwara', '1'], ['Ken Filiano', '2'], ['Nate Wooley', '2'], ['Nate Wooley', '3'], ['Ken Filiano', '4'], ['Taylor Ho Bynum', '4'], ['Ken Filiano', '5'],
            ['Nate Wooley', '6'], ['Tomas Fujiwara', '6'], ['Taylor Ho Bynum', '7'], ['Tomas Fujiwara', '8'], ['Taylor Ho Bynum', '8'], ['Taylor Ho Bynum', '9'], ['Nate Wooley', '10']]
    pubs = [['Tomas Fujiwara', '1'], ['FlizmoMusic', '2'], ['4WordSeaMusic', '2'], ['4WordSeaMusic', '3'], ['FlizmoMusic', '4'], ['ThobulousMusic', '4'], ['FlizmoMusic', '5'],
            ['4WordSeaMusic', '6'], ['Tomas Fujiwara', '6'], ['ThobulousMusic', '7'], ['Tomas Fujiwara', '8'], ['ThobulousMusic', '8'], ['ThobulousMusic', '9'], ['4WordSeaMusic', '10']]
    ok_a = a.get('credits') == want and a.get('pubs') == pubs and a.get('unrec') == [] and a.get('titles') == 10
    b = out[1] if len(out) > 1 else {}
    ok_b = b.get('credits') == [['Ken Filiano', '2'], ['Nate Wooley', '2'], ['Ken Filiano', '4'], ['Taylor Ho Bynum', '4']] and b.get('unrec') == [] and b.get('titles') == 5
    # (review) read as before: a publisher with a bracket of its own, a bracket that is no society, a title that is only a length
    NODE2 = NODE.replace("const titles = ['The Throes'", "const titles = ['4:33', 'The Throes'")
    js2 = subprocess.run(['node', '-e', NODE2, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'),
                          json.dumps(['Publishers:\nChrysalis Music (UK) Ltd (PRS)', 'Thanks (Johnny - Cash)', '1. 4:33'])], capture_output=True, text=True)
    out2 = json.loads(js2.stdout) if not js2.returncode else [{'error': js2.stderr[-800:]}]
    print('review:', out2)
    ok_c = len(out2) == 3 and ['Chrysalis Music (UK) Ltd', ''] in out2[0].get('pubs', []) and 'CASH' not in json.dumps(out2[1]) and out2[2].get('titles') == 1 and out2[2].get('unrec') == []
    print('Ergebnis:', 'OK' if ok_a and ok_b and ok_c else 'FEHLER', [ok_a, ok_b, ok_c])

def case_drumsqs3144():
    """Credits Importer 3.144.0 (collected item Z-DRUMSQS, rule S245; answers of 2026-11-13 15:55, 2026-11-14 11:11): every spelling of
    drums that gives drums (drum set) – "drums", "Drum", "dr", "ds", "drs" – is credited "drums" (a quick switch, on); with S245 off
    drums (drum set) without a role credit (until 3.143.0 "Drums" alone was credited, by T007). The quick switch is in the group
    "Role credits" of "Mapping rules"."""
    results = []
    TEXT = 'Al Dee – drums\nBo Ess – Drum\nCy Tee – dr\nDo Ell – ds\nEd Ray – drs\n'
    ROWS = """(() => [...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(),
      [...g.querySelectorAll('tr.dci-row')].map(tr => [(tr.querySelector('[data-f=primary]') || {}).value || '', (tr.querySelector('[data-f=role-credit]') || { value: '' }).value])]))()"""
    for off in (False, True):
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            if off:
                ctx.add_init_script("localStorage.setItem('dci-rules-off', JSON.stringify(['S245']));")
            pg, errs = H.open_mb_edit(ctx, companion=False, view='full')
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.src_menu(pg, 'text-open')
            pg.fill('[data-f=text-src]', TEXT)
            pg.fill('[data-f=text-origin]', 'Booklet')
            pg.click('[data-act=text-load]')
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
            H.settle(pg, 800)
            got = {n: r for n, r in pg.evaluate(ROWS) if n in ('Al Dee', 'Bo Ess', 'Cy Tee', 'Do Ell', 'Ed Ray')}
            print('S245 aus' if off else 'S245 an', got)
            want = '' if off else 'drums'
            results.append(len(got) == 5 and all(r == [['drums (drum set)', want]] for r in got.values()))
            if not off:
                pg.locator('[data-act=rules]').first.click()
                pg.wait_for_selector('#dci-rules [data-qgroup=credits]', timeout=10000)
                q = pg.evaluate("[...document.querySelectorAll('#dci-rules [data-qgroup=credits] [data-qs-toggle]')].map(b => [b.dataset.qsToggle, b.getAttribute('aria-pressed')])")
                print('Schnellschalter:', q)
                results.append(['S245', 'true'] in q)
            print('Fehler:', errs)
            results.append(not errs)
            b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_review3144():
    """Credits Importer 3.144.0 (collected item Z-REVIEW, rule S244; answers of 2026-11-13 15:55, 2026-11-14 11:11): press quotes in a text
    – a quote with its source on the next line ("(SOUND MAGAZINE / October 2026)"), with a rating ("4.5 / 5.0"), with its source after
    it ("” — The Daily Echo") – are left out, folded, as "review (press quote): <source>", their source lines with them; nothing of them
    is "not recognized", the credit below them is read; a short sentence among them is prose too. S244 off: as before (not
    recognized). B) (review) Titles with their credits, a quote signed by a person (liner notes), a credit below a quote stay as before; a
    review over two lines with "it’s" in the first is one."""
    results = []
    TEXT = ('"A record of rare depth that keeps drawing you back, with dub rhythms and ambient melodies all over it." 4.5 / 5.0\n'
            '(SOUND MAGAZINE / October 2026)\n\n'
            '"It takes the listener on a long voyage of discovery, with its imagination and coherence intact."\n'
            '(STATIC RADIO / October 2026)\n\n'
            '“A gentle and thoughtful album that rewards patient listening from start to finish.” — The Daily Echo\n\n'
            'There are records that feel assembled, and there are records that feel found.\n\n'
            'Bass Man – bass\n')
    for off in (False, True):
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            if off:
                ctx.add_init_script("localStorage.setItem('dci-rules-off', JSON.stringify(['S244']));")
            pg, errs = H.open_mb_edit(ctx, companion=False, view='full')
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.src_menu(pg, 'text-open')
            pg.fill('[data-f=text-src]', TEXT)
            pg.fill('[data-f=text-origin]', 'Bandcamp about')
            pg.click('[data-act=text-load]')
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
            H.settle(pg, 800)
            got = pg.evaluate("""(() => ({ ign: [...document.querySelectorAll('.dci-ignored li')].map(li => [!!li.querySelector('details.dci-ign-prose'), (li.querySelector('.dci-ign-why') || {}).textContent || '']),
              unrec: [...document.querySelectorAll('.dci-unrec li')].map(li => li.textContent.trim()),
              names: [...document.querySelectorAll('section.dci-group .dci-gname strong')].map(x => x.textContent.trim()) }))()""")
            print('S244 aus' if off else 'S244 an', got)
            whys = [w for f, w in got['ign'] if 'review' in w]
            if off:
                # ([3.153.0] S271: the sentence about records is a description of the music – left out as such, no longer "not recognized")
                results.append(not whys and 'Bass Man' in got['names'] and ('There are records that feel assembled, and there are records that feel found.' in got['unrec']
                                                                             or '– a description of the music (no credit)' in [w for f, w in got['ign']]))
            else:
                results.append(whys == ['– review (press quote): SOUND MAGAZINE / October 2026 · 4.5 / 5.0', '– review (press quote): STATIC RADIO / October 2026',
                                        '– review (press quote): The Daily Echo']
                               and all(f for f, w in got['ign'] if 'review' in w) and not got['unrec'] and 'Bass Man' in got['names']
                               and not any('MAGAZINE' in n or 'Echo' in n or 'RADIO' in n for n in got['names']))
                # ((review) what is no press quote stays as before: titles with their credits, a quote of liner notes signed by a person,
                # a credit below a quote; a review over two lines with "it’s" in the first is one
                T2 = ('“Song Title” – Jane Doe, John Smith\n“My Funny Valentine” (Richard Rodgers / Lorenz Hart)\n\n'
                      '“I wrote these songs during a long winter in the north, alone with my guitar.”\n— John Smith\n\n'
                      '"A gentle record, with no hurry, that keeps its promises."\n- Jane Doe – piano\n\n'
                      '“Somewhere between dub and ambient, it’s a record that\nstays with you for many weeks after the first listen.”\n(NOISE WEEKLY)\n')
                H.src_menu(pg, 'text-open')
                pg.fill('[data-f=text-src]', T2)
                pg.click('[data-act=text-load]')
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 3", 90)
                H.settle(pg, 800)
                g2 = pg.evaluate("""[...document.querySelectorAll('.dci-ignored li')].map(li => (li.querySelector('.dci-ign-why') || {}).textContent || '')""")
                names2 = pg.evaluate("[...document.querySelectorAll('section.dci-group .dci-gname strong')].map(x => x.textContent.trim())")
                print('   B)', g2, names2)
                results.append([w for w in g2 if 'review' in w] == ['– review (press quote): NOISE WEEKLY'] and 'Jane Doe' in names2)
            print('Fehler:', errs)
            results.append(not errs)
            b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_freetext3146ui():
    """Credits Importer 3.146.0 (collected items Z-THANKSFOR, Z-AFFIL, Z-LABELLINE, Z-CATNOLINE, Z-LOWERNAMES, Z-NAMEORDER, Z-LINEUPHEAD; rules
    S249, S250, S254–S257, S262) in the dashboard, a pasted text:
    A) "Thanks to Pat Jones for again contributing piano and guitar." – two rows of Pat Jones with "additional · guest · neither"
       (additional chosen, the attribute ticked); "guest" switches both rows (guest ticked, additional not).
    B) "Mastering : Ann Mixer (StudioMASS)" – the note at Ann Mixer names StudioMASS (no part of the name); StudioMASS an entry
       (mastered at).
    C) "Label : Carton Records, Zamzamrec" and "Carton Records - CR - 012" (MusicBrainz: Carton Records, no number) – the hint above the
       entries names the labels and the number.
    D) "pierre bujeau | guitar" – the entry "Pierre Bujeau" with "↺ as written".
    E) "Eguchi Ryotaro – piano": MusicBrainz has "Ryotaro Eguchi" – a suggestion marked "name the other way round".
    F) "Personnel:" with "Al Member" and "Bo Member" below – performers; Al Member a member of the release's group in MusicBrainz with
       drums – "Use these instruments" takes a row of drums, the row of performer on Skip."""
    results = []
    G = H.uid('abababab', 1)
    AL = H.uid('abababab', 2)
    BO = H.uid('abababab', 3)
    PAT = H.uid('abababab', 4)
    PB = H.uid('abababab', 5)
    RE = H.uid('abababab', 6)
    H.RELEASE_AC[:] = [(G, 'The Group', 'The Group', '')]
    H.ARTISTS.update({3901: (AL, 'Al Member'), 3902: (BO, 'Bo Member'), 3903: (PAT, 'Pat Jones'), 3904: (PB, 'Pierre Bujeau')})
    H.MB_SEARCH['artist'] = [{'id': RE, 'name': 'Ryotaro Eguchi', 'disambiguation': '', 'score': 100}]
    H.BAND_MEMBERS[G] = [AL, BO]
    H.MEMBER_ATTRS[(G, AL)] = ['drums']
    H.RELEASE_LABELS[:] = [(H.uid('eeeeeeee', 41), 'Carton Records')]
    TEXT = ('Thanks to Pat Jones for again contributing piano and guitar.\npierre bujeau | guitar\nMastering : Ann Mixer (StudioMASS)\n'
            'Eguchi Ryotaro – piano\n\nLabel : Carton Records, Zamzamrec\nCarton Records - CR - 012\n\nPersonnel:\nAl Member\nBo Member\n')
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False, view='full')
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', TEXT)
        pg.fill('[data-f=text-origin]', 'Booklet')
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.settle(pg, 1500)
        print('Einträge:', pg.evaluate("[...document.querySelectorAll('section.dci-group .dci-gname strong')].map(x => x.textContent.trim())"))
        print('nicht erkannt:', pg.evaluate("[...document.querySelectorAll('.dci-unrec li')].map(l => l.textContent.trim())"))
        GROUP = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name); return g || null; }"""
        def group_eval(name, body):
            return pg.evaluate(f"(() => {{ const g = ({GROUP})({json.dumps(name)}); if (!g) return null; {body} }})()")
        # A)
        pick = group_eval('Pat Jones', """return [...g.querySelectorAll('tr.dci-row')].map(tr => [
            [...tr.querySelectorAll('[data-act=thanks-flag]')].filter(b => b.getAttribute('aria-pressed') === 'true').map(b => b.dataset.flag).join(),
            [...tr.querySelectorAll('[data-f=flag]')].filter(x => x.checked).map(x => x.value).join()]);""")
        print('A) Pat Jones:', pick)
        results.append(pick is not None and len(pick) == 2 and all(x[0] == 'additional' and 'additional' in x[1] for x in pick))
        pg.evaluate(f"(() => {{ const g = ({GROUP})('Pat Jones'); g.querySelector('[data-act=thanks-flag][data-flag=guest]').click(); }})()")
        H.settle(pg, 600)
        pick2 = group_eval('Pat Jones', """return [...g.querySelectorAll('tr.dci-row')].map(tr => [
            [...tr.querySelectorAll('[data-act=thanks-flag]')].filter(b => b.getAttribute('aria-pressed') === 'true').map(b => b.dataset.flag).join(),
            [...tr.querySelectorAll('[data-f=flag]')].filter(x => x.checked).map(x => x.value).join()]);""")
        print('   nach guest:', pick2)
        results.append(pick2 is not None and len(pick2) == 2 and all(x[0] == 'guest' and 'guest' in x[1] and 'additional' not in x[1] for x in pick2))
        # ((review) "neither": pressed, no attribute
        pg.evaluate(f"(() => {{ const g = ({GROUP})('Pat Jones'); g.querySelector('[data-act=thanks-flag][data-flag=none]').click(); }})()")
        H.settle(pg, 600)
        pick3 = group_eval('Pat Jones', """return [...g.querySelectorAll('tr.dci-row')].map(tr => [
            [...tr.querySelectorAll('[data-act=thanks-flag]')].filter(b => b.getAttribute('aria-pressed') === 'true').map(b => b.dataset.flag).join(),
            [...tr.querySelectorAll('[data-f=flag]')].filter(x => x.checked).map(x => x.value).join()]);""")
        print('   nach neither:', pick3)
        results.append(pick3 is not None and all(x[0] == 'none' and 'guest' not in x[1] and 'additional' not in x[1] for x in pick3))
        # B)
        affil = group_eval('Ann Mixer', "const n = g.querySelector('[data-el=affil-note]'); return n ? n.textContent : '';")
        studio = group_eval('StudioMASS', "return [...g.querySelectorAll('tr.dci-row')].map(tr => tr.querySelector('.dci-drole').dataset.raw.trim());")
        print('B)', affil, studio)
        results.append(bool(affil) and 'StudioMASS' in affil and studio == ['Mastered At'])
        # C)
        hint = pg.evaluate("(document.querySelector('[data-el=label-hint]') || {}).textContent || ''")
        print('C)', hint)
        results.append('Zamzamrec' in hint and 'Carton Records' in hint and 'CR-012' in hint)
        # D)
        case_btn = group_eval('Pierre Bujeau', "const b = g.querySelector('[data-act=case-back]'); return b ? b.textContent.trim() : '';")
        print('D)', case_btn)
        results.append(case_btn == '↺ as written')
        # E)
        order = group_eval('Eguchi Ryotaro', "return g.textContent.includes('Ryotaro Eguchi') && g.textContent.includes('name the other way round');")
        print('E)', order)
        results.append(order is True)
        # F) (Al Member linked by its suggestion: MusicBrainz knows its membership only then)
        pg.evaluate(f"(() => {{ const g = ({GROUP})('Al Member'); g.querySelector('[data-act=name-use][data-mbid=\"{AL}\"]').click(); }})()")
        H.settle(pg, 1000)
        H.wait_for(pg, f"(() => {{ const g = ({GROUP})('Al Member'); return g && !!g.querySelector('[data-el=lineup-inst]'); }})()", 30)
        li = group_eval('Al Member', "const n = g.querySelector('[data-el=lineup-inst]'); return n ? n.textContent : '';")
        bo = group_eval('Bo Member', "return !!g.querySelector('[data-el=lineup-inst]');")
        print('F)', li, '| Bo:', bo)
        results.append('drums' in (li or '') and bo is False)
        pg.evaluate(f"(() => {{ const g = ({GROUP})('Al Member'); g.querySelector('[data-act=lineup-inst]').click(); }})()")
        H.settle(pg, 800)
        rows = group_eval('Al Member', "return [...g.querySelectorAll('tr.dci-row')].map(tr => [(tr.querySelector('[data-f=primary]') || {}).value || '', [...tr.classList].find(c => c.startsWith('dci-lv-'))]);")
        print('   nach Use:', rows)
        results.append(rows is not None and any(r[0].startswith('drums') and r[1] == 'dci-lv-recording' for r in rows) and any(r[1] == 'dci-lv-skip' for r in rows))
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_video3147ui():
    """Credits Importer 3.147.0 (collected items Z-VIDEOCREW, Z-LIVEEVENT; rules R119, S263, S264) in the dashboard, a pasted text of a live
    video: A) the hint "Live recording?" with the song, the event, the venue and the day above the entries; "＋ Take event and place"
    makes the entries "SHIBUYA WWWX" (a place, recorded at; MusicBrainz's "WWW X" suggested) and "Electronic Phantoms Tour 2024" (an
    event, recorded at), the hint gone. B) "DP&Colorist : Guy Onozaki" – cinematographer and miscellaneous support credited "Colorist";
    "Promoter : Smash" on Skip. C) The quick switch S263 in the group "Role credits" of "Mapping rules", with "mappings" folding out the
    table (colorist → miscellaneous support)."""
    results = []
    WX = H.uid('acacacac', 1)
    H.MB_SEARCH['place'] = [{'id': WX, 'name': 'WWW X', 'disambiguation': '', 'score': 100, 'area': {'name': 'Shibuya'}}]
    TEXT = ('“Water Dream” at Electronic Phantoms Tour 2024\nSHIBUYA WWWX 2024.12.15\n\nDirector : Itsuki Yoshizawa\nDP&Colorist : Guy Onozaki\n'
            'Promoter : Smash\n')
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False, view='full')
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', TEXT)
        pg.fill('[data-f=text-origin]', 'YouTube description')
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.wait_for(pg, "!!document.querySelector('[data-el=live-head]')", 30)
        hint = pg.evaluate("document.querySelector('[data-el=live-head]').textContent.replace(/\\s+/g, ' ')")
        print('A) Hinweis:', hint)
        results.append('Water Dream' in hint and 'Electronic Phantoms Tour 2024' in hint and 'SHIBUYA WWWX' in hint and '2024-12-15' in hint)
        pg.click('[data-act=live-take]')
        H.settle(pg, 2500)
        names = pg.evaluate("[...document.querySelectorAll('section.dci-group .dci-gname strong')].map(x => x.textContent.trim())")
        place = pg.evaluate("""(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'SHIBUYA WWWX');
          return g ? g.textContent.replace(/\\s+/g, ' ') : ''; })()""")
        gone = pg.evaluate("!document.querySelector('[data-el=live-head]')")
        print('   Einträge:', names, '| Ort:', place[:300], '| Hinweis weg:', gone)
        results.append('SHIBUYA WWWX' in names and 'Electronic Phantoms Tour 2024' in names and 'WWW X' in place and gone)
        # B)
        ROWS = """(() => [...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(),
          [...g.querySelectorAll('tr.dci-row')].map(tr => [((tr.querySelector('.dci-drole') || { dataset: {} }).dataset.raw || '').trim(), (tr.querySelector('.dci-cl-role') || {}).textContent || '',
            (tr.querySelector('.dci-cl-credit') || {}).textContent || '', [...tr.classList].find(c => c.startsWith('dci-lv-'))])]))()"""
        rows = {n: r for n, r in pg.evaluate(ROWS)}
        print('B)', rows.get('Guy Onozaki'), rows.get('Smash'))
        go = rows.get('Guy Onozaki') or []
        # (the harness has no link type of cinematographer: the levels say it – a recording's cinematographer, the release's support)
        results.append(any(r[0] == 'DP' and r[3] == 'dci-lv-recording' for r in go) and any(r[0] == 'Colorist' and r[3] == 'dci-lv-release' for r in go)
                       and bool(rows.get('Smash')) and all(r[3] == 'dci-lv-skip' for r in rows.get('Smash')))
        # C)
        pg.locator('[data-act=rules]').first.click()
        pg.wait_for_selector('#dci-rules [data-qgroup=credits]', timeout=10000)
        q = pg.evaluate("[...document.querySelectorAll('#dci-rules [data-qgroup=credits] [data-qs-toggle]')].map(b => b.dataset.qsToggle)")
        pg.evaluate("document.querySelector('#dci-rules [data-el=video-map] summary').click()")
        table = pg.evaluate("document.querySelector('#dci-rules [data-el=video-map] table').innerText")
        print('C)', q, table[:200].replace('\n', ' | '))
        results.append('S263' in q and 'colorist' in table and 'miscellaneous support' in table)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_freetext3153():
    """Credits Importer 3.153.0 (collected items of the block "Discogs roles and the lines of free texts").
    A) A booklet's credits pasted (the release's artist Tangerine Dream): "Personnel:" a heading; "Twelve and Six String Guitar" two guitars
       (Z-SHAREDHEAD); Moog Synthesizer, Project Electronic Rhythm Computer (drum machine), Fender E Piano (Rhodes piano, credited "Fender E piano"),
       Loop Mellotron, Grand Piano, Mouth Organ (harmonica) (Z-INSTRNEW); "Peter Baumann: Bass /" above "Guitar, Mouth Organ" one line
       (Z-OCRLINEJOIN); "All tracks written by Franke / Froese / Baumann" – the full names of the text, writers of the works (Z-SURNAMES);
       "Personnel: Edgar Froese (guitar); …; recording engineer: otto" read part by part (Z-PERSONNELHEAD, Z-SEMICOLON). Nothing "not recognized".
    B) The text of Skyjoggers (the release's title "Frag nicht nach Sonnenschein" in capitals as the subject, Z-CAPSTITLE): the credits; the aside
       between dashes left out (Z-DASHASIDE), the first sentence a description of the music (Z-PROMOPROSE), the home studio said above the entries
       (Tampere, Finland · 2026-02) and Tampere "recorded in" (Z-HOMESTUDIO, Z-RECINAREA); the date of the sentence a performance date for all
       tracks, not only Tampere's (Z-RECSENTDATE). Staged and "Enter edit": the statistics' job names the home studio (Tampere).
    C) The band owns two places in MusicBrainz: a list; the second taken – an entry "recorded at" (Z-HOMESTUDIO).
    D) Discogs: "Composed By [All Music Composed By], Arranged By [All Music Arranged By], Conductor [All Music Conducted By]" – composer and
       arranger on the works (not "instrument arranger"), the conductor without a credit (Z-ALLMUSIC, Z-ARRWORK); "Executive-Producer [Associate
       Producer]" read as "Associate Producer", said at the row (Z-BRACKETROLE); the notes' "EastSide Sound" credited on Discogs's "East Side
       Sound" (Z-STUDIONAME)."""
    import json
    BOOKLET = """Personnel:
Edgar Froese: Mellotron, Moog Synthesizer, Twelve and Six String Guitar, Bass
Chris Franke: Moog Synthesizer, Project Electronic Rhythm Computer, Fender E Piano
Peter Baumann: Bass /
Guitar, Mouth Organ, Loop Mellotron, Grand Piano
Produced by
Tangerine Dream
All tracks written by Franke / Froese / Baumann
Personnel: Klaus Kruger (drums); recording engineer: otto"""
    SKY = ("Expect a heavy dose of psychedelic riffs, deep-space grooves and pure sonic destruction. FRAG NICHT NACH SONNENSCHEIN was recorded at the bands home "
           "studio in - the capital of Finnish psychedelic rock - Tampere, Finland in February 2026. The album was recorded and produced by Skyjoggers, mixed by "
           "Anssi Vättö and mastered by Janne Hakanen.")
    for i, n, al in [(9301, 'mellotron', []), (9302, 'harmonica', []), (9303, 'drum machine', []), (9304, 'rhodes piano', []), (9305, 'electric piano', []),
                     (9306, 'grand piano', []), (9307, '12 string guitar', [])]:
        H.attr(i, n, 14, 14, aliases=al)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    DUMP = """[...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(),
      [...g.querySelectorAll('tr.dci-row')].map(tr => { const pr = tr.querySelector('[data-f=primary]'); const cr = tr.querySelector('[data-f=role-credit]');
        const t = tr.querySelector('[data-f=type]'); return [(t && t.selectedOptions[0] || {}).text || '', pr ? pr.value : '', cr ? cr.value : '']; })])"""
    MATRIX = "((document.querySelector('.dci-matrix') || {}).innerText || '').replace(/\\s+/g, ' ')"
    results = []

    def load(pg, text):
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', text)
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.wait_still(pg, "document.body.innerHTML", 10, 300)

    orig_ac, orig_title = list(H.RELEASE_AC), H.REL_TITLE
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            # A) the booklet
            H.RELEASE_AC[:] = [(H.uid('dddddddd', 76), 'Tangerine Dream', 'Tangerine Dream', '')]
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            load(pg, BOOKLET)
            g = dict((n, rows) for n, rows in pg.evaluate(DUMP))
            unrec = pg.evaluate("[...document.querySelectorAll('.dci-unrec li')].map(li => li.textContent)")
            mx = pg.evaluate(MATRIX)
            print('A)', json.dumps(g, ensure_ascii=False)[:900], '| nicht erkannt:', unrec)
            inst = lambda n: sorted((r[1], r[2]) for r in g.get(n, []) if r[0] == 'instrument')
            results.append(inst('Edgar Froese') == sorted([('mellotron', ''), ('synthesizer', 'Moog synthesizer'), ('12 string guitar', 'twelve string guitar'), ('guitar', 'six string guitar'), ('bass', '')])
                           and ('drum machine', 'project electronic rhythm computer') in inst('Chris Franke') and ('rhodes piano', 'Fender E piano') in inst('Chris Franke')
                           and sorted(x[0] for x in inst('Peter Baumann')) == ['bass', 'grand piano', 'guitar', 'harmonica', 'mellotron']
                           and [x[0] for x in inst('Klaus Kruger')] == ['drums (drum set)'] and any(r[0] == 'recording' for r in g.get('otto', []))
                           and not any(n in g for n in ('Franke', 'Froese', 'Baumann')) and all(x in mx for x in ('Edgar Froese', 'Chris Franke', 'Peter Baumann'))
                           and unrec == [])
            print('   Fehler:', errs)
            results.append(not errs)
            ctx.close()
            # B) Skyjoggers
            SKYJ = H.uid('dddddddd', 77)
            H.RELEASE_AC[:] = [(SKYJ, 'Skyjoggers', 'Skyjoggers', '')]
            H.REL_TITLE = 'Frag nicht nach Sonnenschein'
            H.JS_ARTISTS[SKYJ] = (3977, 'Skyjoggers')
            H.ARTIST_PLACES[SKYJ] = [(H.uid('eeeeeeee', 101), 'Skyjoggers HQ', 'owner'), (H.uid('eeeeeeee', 102), 'Skyjoggers Rehearsal Room', 'owner')]
            H.COMPANIES[1101] = ('place', H.uid('eeeeeeee', 101), 'Skyjoggers HQ')
            H.COMPANIES[1102] = ('place', H.uid('eeeeeeee', 102), 'Skyjoggers Rehearsal Room')
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            load(pg, SKY)
            H.wait_ok(pg, "!!document.querySelector('[data-f=hs-pick]')", 20)
            g = dict((n, rows) for n, rows in pg.evaluate(DUMP))
            ign = pg.evaluate("[...document.querySelectorAll('.dci-ignored li')].map(li => li.textContent.replace(/\\s+/g, ' '))")
            hint = pg.evaluate("((document.querySelector('[data-el=home-studio]') || {}).innerText || '').replace(/\\s+/g, ' ')")
            dmt = pg.evaluate("((document.querySelector('[data-el=dm]') || {}).innerText || '').replace(/\\s+/g, ' ')")
            perf = dmt[dmt.find('Performance'):dmt.find('Mix')]
            print('B)', g, '\n   ausgelassen:', ign, '\n   Hinweis:', hint, '\n   Performance:', perf)
            results.append(sorted(g) == ['Anssi Vättö', 'Janne Hakanen', 'Skyjoggers', 'Tampere'] and g['Tampere'][0][0] == 'recorded in'
                           and any(x.startswith('the capital of Finnish psychedelic rock – an aside') for x in ign) and any(x.startswith('Expect a heavy dose') and 'description of the music' in x for x in ign)
                           and any(x.startswith('the bands home studio – a studio without a name') for x in ign)
                           and 'Recorded at the bands home studio (Tampere, Finland · 2026-02)' in hint and '2026-02' in perf and 'Tampere' not in perf)
            # (staged, "Enter edit": the job of the statistics names the home studio)
            pg.click('[data-act=dm-apply]'); H.settle(pg, 500)
            H.stage_click(pg, least=3000)
            pg.evaluate("document.querySelectorAll('.dci-subdlg button').forEach(b => { if (/^no$|nein|not now/i.test(b.textContent.trim())) b.click(); })")
            pg.evaluate("""(() => { const ta = document.getElementById('edit-note-text'); const f = document.createElement('form'); f.addEventListener('submit', (e) => e.preventDefault());
              ta.parentNode.insertBefore(f, ta); f.appendChild(ta); const btn = document.createElement('button'); btn.type = 'submit'; btn.id = 'test-enter-edit'; btn.textContent = 'Enter edit';
              f.appendChild(btn); })()""")
            pg.evaluate("document.getElementById('test-enter-edit').click()")
            H.settle(pg, 500)
            # ([F-TESTFLAKY] 3.296.0) the stored value itself is waited for – a quiet page does not say that it was written
            H.wait_ok(pg, f"!!localStorage.getItem('dci-stat-job:{H.REL}')", 10)
            job = json.loads(pg.evaluate(f"localStorage.getItem('dci-stat-job:{H.REL}')") or 'null')
            note = pg.evaluate("document.getElementById('edit-note-text').value")
            print('   Auftrag:', (job or {}).get('rec', {}).get('hs'), '| Notiz nennt das Studio:', 'home studio' in note)
            results.append(job is not None and job['rec'].get('hs') == ['Tampere'] and 'home studio' not in note)
            # C) the band's places: a list, the second taken
            opts = pg.evaluate("[...document.querySelectorAll('[data-f=hs-pick] option')].map(o => o.textContent)")
            pg.select_option('[data-f=hs-pick]', H.uid('eeeeeeee', 102))
            pg.click('[data-act=hs-take]')
            H.wait_ok(pg, "[...document.querySelectorAll('section.dci-group .dci-gname strong')].some(s => /Rehearsal Room/.test(s.textContent))", 20)
            H.settle(pg, 300)
            g2 = dict((n, rows) for n, rows in pg.evaluate(DUMP))
            print('C) Liste:', opts, '| Eintrag:', g2.get('Skyjoggers Rehearsal Room'), '| Angebot noch da:', pg.evaluate("!!document.querySelector('[data-el=hs-offer]')"))
            results.append(opts == ['Skyjoggers HQ – owned by Skyjoggers', 'Skyjoggers Rehearsal Room – owned by Skyjoggers'] and g2.get('Skyjoggers Rehearsal Room')
                           and g2['Skyjoggers Rehearsal Room'][0][0] == 'recorded at' and not pg.evaluate("!!document.querySelector('[data-el=hs-offer]')"))
            print('   Fehler:', errs)
            results.append(not errs)
            ctx.close()
            b.close()
    finally:
        H.RELEASE_AC[:] = orig_ac
        H.REL_TITLE = orig_title
        H.ARTIST_PLACES.clear()
        H.JS_ARTISTS.clear()
        for k in (1101, 1102):
            H.COMPANIES.pop(k, None)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_dgroles3153():
    """Credits Importer 3.153.0 (Z-ALLMUSIC, Z-ARRWORK, Z-BRACKETROLE, Z-STUDIONAME): see case_freetext3153 D)."""
    import subprocess
    ex = lambda name, role, i: {'name': name, 'anv': '', 'role': role, 'tracks': '', 'id': i, 'join': ''}
    orig = H.discogs_release

    def rel():
        d = orig()
        d['extraartists'] = [ex('Bass Man', 'Composed By [All Music Composed By], Arranged By [All Music Arranged By], Conductor [All Music Conducted By]', 3001),
                             ex('Bob Producer', 'Executive-Producer [Associate Producer]', 3005)]
        d['companies'] = [{'name': 'East Side Sound', 'entity_type_name': 'Recorded At', 'id': 1006, 'catno': ''}]
        d['notes'] = 'Recorded and mixed December 1-3, 1997 at EastSide Sound, NYC.'
        return d
    H.discogs_release = rel
    H.COMPANIES[1006] = ('place', H.uid('eeeeeeee', 6), 'East Side Sound')
    H.lt(150, '3b6616c5-88ba-4341-b4ee-81ce1e6d7ba4', 'conductor', 'artist', 'recording', (1,))
    H.lt(1186, '4820daa1-98d6-4f8b-aa4b-6895c5b79b27', 'instrument arranger', 'artist', 'recording', (14, 1))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    DUMP = """[...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(),
      [...g.querySelectorAll('tr.dci-row')].map(tr => { const t = tr.querySelector('[data-f=type]'); const cr = tr.querySelector('[data-f=role-credit]');
        const ac = tr.querySelector('[data-f=credit]'); return [(t && t.selectedOptions[0] || {}).text || '', cr ? cr.value : '', ac ? ac.value : '',
        (tr.querySelector('[data-el=role-corrected]') || {}).textContent || '']; })])"""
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
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            g = dict((n, rows) for n, rows in pg.evaluate(DUMP))
            mx = pg.evaluate("((document.querySelector('.dci-matrix') || {}).innerText || '').split('\\n').map(x => x.trim()).filter(Boolean)")
            i = next((k for k, x in enumerate(mx) if x.endswith('Bass Man')), -1)
            print('D)', {k: g[k] for k in ('Bass Man', 'Bob Producer', 'East Side Sound') if k in g}, '| Matrix:', mx[i:i + 12] if i >= 0 else None)
            results.append(i >= 0 and 'composer' in mx[i:i + 12] and 'arranger' in mx[i:i + 12] and 'instrument arranger' not in ' '.join(mx)
                           and g.get('Bass Man') == [['conductor', '', '', '']]
                           and g.get('Bob Producer') and g['Bob Producer'][0][0] == 'producer' and g['Bob Producer'][0][3].startswith('Read as “Associate Producer”')
                           and g.get('East Side Sound') and all(r[2] == 'EastSide Sound' for r in g['East Side Sound']) and len(g['East Side Sound']) == 2)
            print('   Fehler:', errs)
            results.append(not errs)
            b.close()
    finally:
        H.discogs_release = orig
        H.COMPANIES.pop(1006, None)
    # Node: the notation
    js = """global.localStorage = { getItem: () => null, setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
console.log(JSON.stringify(['Composed By [All Music Composed By]', 'Lyrics By [All Lyrics By]', 'Executive-Producer [Associate Producer]', 'Guitar [Rhythm Guitar]',
  'Producer [Co-producer]', 'Arranged By [Strings]'].map((x) => { const p = m.parseRoleNotation(x)[0]; return [p.base, p.mods, p.corrected || '']; })));"""
    out = subprocess.run(['node', '-e', js, str(H.ROOT / 'mb-vibecode-credits-importer.user.js')], capture_output=True, text=True)
    print('E)', out.stdout.strip(), out.stderr[-300:])
    results.append(json.loads(out.stdout or 'null') == [['Composed By', [], ''], ['Lyrics By', [], ''], ['Associate Producer', [], 'Executive-Producer'],
                                                        ['Guitar', ['Rhythm Guitar'], ''], ['Producer', ['Co-producer'], ''], ['Arranged By', ['Strings'], '']])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_booklet3154():
    """Credits Importer 3.154.0 (collected items of the block "Booklets, scans and names").
    A) The back of a booklet pasted as a scan reads it: an essay broken into short lines left out as prose (Z-OCRESSAY), its signature
       "Mark Prendergast, London, November 1993" liner notes with that date (Z-LINERSIG); "digital remastering by Simon Heyworth at Chop 'Em Out,
       London" the engineer and the place (Z-REMASTERAT); "cover by cooke-key associates, london" the design of a company, London no person
       (Z-COVERCO); "inside cover photography by monique" photography credited "inside cover photography" (Z-INSIDECOVER; until 3.361.0 "inside cover"); "Published by … ℗ 1976 … © 1995 …"
       the publisher and both labels (Z-PUBLINE); "mixed by tangerine dream" the release's artist Tangerine Dream (Z-LOWERCASE); the track list
       with lengths compared with MusicBrainz – track 4 differs in length (Z-OCRTRACKCHECK). Nothing "not recognized".
    B) (Z-FIRSTNAME) "recording engineer: otto": "Assign first name …" – Otto Ziegler, in the relationships of a release of Tangerine Dream from
       1999; "monique": Monique Froese, related to Edgar Froese (a member of the group); taken: the entry is hers. The setting of the years.
    C) (Z-SCANSPLIT, Node) a double page (1600 × 1000) is read as two pages, a page (1000 × 1400) whole, frames as drawn."""
    import json
    import subprocess
    TEXT = """When Testalbum appeared in the autumn of 2001 it marked
a turning point for the group. The record moved away from
the long improvised pieces of the earlier albums and towards
shorter, more melodic structures. Phaedra and Rubycon had
shown the way, but here the guitars and the mellotron came
to the front.
Mark Prendergast, London, November 1993
digital remastering by Simon Heyworth at Chop 'Em Out, London
cover by cooke-key associates, london
inside cover photography by monique
recording engineer: otto
mixed by tangerine dream
Published by Virgin Music (Publishers) Ltd. ℗ 1976 Virgin Records Ltd. © 1995 Virgin Records Ltd.
1. Song One 3:00
2. Song Two 3:01
3. Song Three 2:59
4. Song Four 4:10"""
    TD, EF, OZ, MF = H.uid('dddddddd', 76), H.uid('dddddddd', 81), H.uid('dddddddd', 82), H.uid('dddddddd', 83)
    R2 = H.uid('abababab', 2)
    DUMP = """[...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(),
      [...g.querySelectorAll('tr.dci-row')].map(tr => { const t = tr.querySelector('[data-f=type]'); const cr = tr.querySelector('[data-f=role-credit]');
        const lv = tr.querySelector('[data-act=level][aria-pressed=true]'); const dc = tr.querySelector('.dci-c-date');
        const dt = dc ? [...dc.querySelectorAll('input')].map(x => x.value).filter(Boolean).join('-') + ' ' + dc.innerText.replace(/\s+/g, ' ') : '';
        return [(t && t.selectedOptions[0] || {}).text || '', cr ? cr.value : '', lv ? lv.dataset.level : '', dt]; })])"""
    orig_ac, orig_ws = list(H.RELEASE_AC), H.ws_release

    def ws(full=False):
        d = orig_ws(full)
        for m in d['media']:
            for t in m['tracks']:
                t['length'] = 180000
        return d
    results = []
    H.lt(1206, '1d4c0b5b-0000-4000-8000-000000001206', 'mastered at', 'place', 'release', ())
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    try:
        H.ws_release = ws
        H.RELEASE_AC[:] = [(TD, 'Tangerine Dream', 'Tangerine Dream', '')]
        H.ARTIST_RELS[TD] = [('member of band', 'backward', EF, 'Edgar Froese')]
        H.ARTIST_RELS[EF] = [('married', 'forward', MF, 'Monique Froese')]
        H.RELEASE_SEARCH[:] = [(R2, 1999, TD)]
        H.GROUP_RELEASES[R2] = {'id': R2, 'title': 'Other Album', 'relations': [{'target-type': 'artist', 'type': 'engineer', 'artist': {'id': OZ, 'name': 'Otto Ziegler'}}], 'media': []}
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.src_menu(pg, 'text-open')
            pg.fill('[data-f=text-src]', TEXT)
            pg.click('[data-act=text-load]')
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            g = dict((n, rows) for n, rows in pg.evaluate(DUMP))
            unrec = pg.evaluate("[...document.querySelectorAll('.dci-unrec li')].map(li => li.textContent)")
            ign = pg.evaluate("[...document.querySelectorAll('.dci-ignored li')].map(li => li.textContent.replace(/\\s+/g, ' ').slice(0, 170))")
            chk = pg.evaluate("((document.querySelector('[data-el=scan-check]') || {}).textContent || '')")
            print('A)', json.dumps(g, ensure_ascii=False)[:1500], '\n   nicht erkannt:', unrec, '\n   ausgelassen:', ign, '\n   Titelliste:', chk)
            results.append(unrec == [] and g.get('Mark Prendergast') and g['Mark Prendergast'][0][0] == 'liner notes' and '1993-11' in g['Mark Prendergast'][0][3]
                           and g.get('Simon Heyworth') and g['Simon Heyworth'][0][0] == 'mastering' and (g.get("Chop 'Em Out") or [['']])[0][0] == 'mastered at' and g.get('Cooke-Key Associates') and g['Cooke-Key Associates'][0][0] == 'design'
                           and not any(n.lower() == 'london' for n in g) and g.get('monique') and g['monique'][0][0] == 'photography' and g['monique'][0][1] == 'inside cover photography'
                           and 'Virgin Music (Publishers) Ltd' in g and 'Virgin Records Ltd' in g and 'Tangerine Dream' in g and 'tangerine dream' not in g
                           and any(x.startswith('When Testalbum appeared') for x in ign) and sum(1 for x in ign if x.startswith(('1. Song', '2. Song', '3. Song', '4. Song'))) == 4
                           and chk.startswith('The track list of the text differs') and '4 “Song Four” 4:10 – MusicBrainz: 3:00' in chk)
            # B) first names
            sec = lambda n: f"section.dci-group[data-group='{pg.evaluate(f'''[...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === {n!r}).dataset.group''')}']"
            fn0 = pg.evaluate(f"!!document.querySelector(\"{sec('otto')} [data-act=fn-find]\")")
            pg.click(f"{sec('otto')} [data-act=fn-find]")
            H.wait_ok(pg, f"!document.querySelector(\"{sec('otto')} [data-el=fn-busy]\") && !document.querySelector(\"{sec('otto')} [data-act=fn-find]\")", 30)
            otto = pg.evaluate(f"[...document.querySelectorAll(\"{sec('otto')} [data-act=name-use]\")].map(b => b.textContent.replace(/\\s+/g, ' ').trim())")
            pg.click(f"{sec('monique')} [data-act=fn-find]")
            H.wait_ok(pg, f"!document.querySelector(\"{sec('monique')} [data-el=fn-busy]\") && !document.querySelector(\"{sec('monique')} [data-act=fn-find]\")", 30)
            mon = pg.evaluate(f"[...document.querySelectorAll(\"{sec('monique')} [data-act=name-use]\")].map(b => b.textContent.replace(/\\s+/g, ' ').trim())")
            pg.click(f"{sec('monique')} [data-act=name-use][data-mbid='{MF}']")
            H.settle(pg, 300)
            linked = pg.evaluate(f"(document.querySelector(\"{sec('monique')}\") || {{}}).innerText || ''")
            print('B) Knopf:', fn0, '| otto:', otto, '| monique:', mon, '| verknüpft:', 'Monique Froese' in linked)
            results.append(fn0 and otto and otto[0].startswith('Otto Ziegler') and 'on 1 releases of Tangerine Dream, 1998 – 2004' in otto[0]
                           and mon and mon[0].startswith('Monique Froese') and 'related to Edgar Froese (married)' in mon[0] and 'Monique Froese' in linked)
            H.open_settings(pg, 'sources')
            pg.fill('[data-el=settings] [data-set=fn-years]', '13')
            pg.press('[data-el=settings] [data-set=fn-years]', 'Tab')
            H.settle(pg, 200)
            yv = [pg.evaluate("document.querySelector('[data-el=settings] [data-set=fn-years]').value"), pg.evaluate("localStorage.getItem('dci-fn-years')")]
            print('   Jahre:', yv)
            results.append(yv == ['12', '12'])
            print('   Fehler:', errs)
            results.append(not errs)
            b.close()
    finally:
        H.ws_release = orig_ws
        H.RELEASE_AC[:] = orig_ac
        H.ARTIST_RELS.clear()
        H.RELEASE_SEARCH.clear()
        H.GROUP_RELEASES.pop(R2, None)
    # C) Node: the pages of a double page
    src = H.MAIN
    a = src.index('  const ocrBoxes = (img) => {')
    fn = src[a:src.index('\n  };\n', a) + 5]
    js = "const ruleOn = () => true; const ocrDirect = () => false;\n" + fn + """
const c = (w, h) => ({ canvas: { width: w, height: h }, mode: '', frames: [] });
console.log(JSON.stringify([ocrBoxes(c(1600, 1000)).map((b) => [b.x, b.w, b.page]), ocrBoxes(c(1000, 1400)).length,
  ocrBoxes({ canvas: { width: 1600, height: 1000 }, mode: 'frames', frames: [{ x: 1, y: 2, w: 3, h: 4 }] }).length]));"""
    out = subprocess.run(['node', '-e', js], capture_output=True, text=True)
    print('C)', out.stdout.strip(), out.stderr[-300:])
    results.append(json.loads(out.stdout or 'null') == [[[0, 800, 'left'], [800, 800, 'right']], 1, 1])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_freetext3157():
    """Credits Importer 3.157.0 (collected items Z-BONUSONLY, Z-SHOPPROSE, Z-TRACKNONUM), a pasted text; MusicBrainz's track 4 is "Song Four (Live)".
    A) (Z-BONUSONLY) "Bob Drum – drums" and "Mixed by Max Mix" hold for tracks 1–3 (track 4 names another session); "All songs by Ann Writer"
       and "Cover by Cid Art" for all.
    B) (Z-SHOPPROSE) "Ships worldwide within 5 days.", "Download available in 24-bit/44.1kHz." left out as "shop"; ", all rights reserved" after
       a credit no entry.
    C) (Z-TRACKNONUM) "Side A" / "Side B" and the titles with lengths without numbers: compared with MusicBrainz – it fits; nothing "not
       recognized"."""
    TEXT = """Side A
Song One 3:00
Song Two 3:00
Side B
Song Three 3:00
Song Four (Live) 3:00

Bob Drum - drums
Mixed by Max Mix
All songs by Ann Writer, all rights reserved
Cover by Cid Art

Ships worldwide within 5 days.
Download available in 24-bit/44.1kHz."""
    orig_ws = H.ws_release

    def ws(full=False):
        d = orig_ws(full)
        for m in d['media']:
            for t in m['tracks']:
                t['length'] = 180000
                if t['title'] == 'Song Four':
                    t['title'] = 'Song Four (Live)'
                    t['recording']['title'] = 'Song Four (Live)'
        return d
    DUMP = """Object.fromEntries([...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(),
      [...g.querySelectorAll('tr.dci-row')].map(tr => (tr.querySelector('[data-tcount]') || { textContent: '' }).textContent.trim())]))"""
    results = []
    try:
        H.ws_release = ws
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.src_menu(pg, 'text-open')
            pg.fill('[data-f=text-src]', TEXT)
            pg.click('[data-act=text-load]')
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            g = pg.evaluate(DUMP)
            unrec = pg.evaluate("[...document.querySelectorAll('.dci-unrec li')].map(li => li.textContent)")
            ign = pg.evaluate("[...document.querySelectorAll('.dci-ignored li')].map(li => li.textContent.replace(/\\s+/g, ' ').slice(0, 120))")
            chk = pg.evaluate("((document.querySelector('[data-el=scan-check]') || {}).textContent || '')")
            print('A)', g)
            results.append(g.get('Bob Drum') == ['3 of 4 tracks'] and g.get('Max Mix') == ['3 of 4 tracks'] and 'Ann Writer' in g and '3 of 4' not in ' '.join(g['Ann Writer'])
                           and 'Cid Art' in g)
            print('B)', ign, '| nicht erkannt:', unrec)
            results.append(sum(1 for x in ign if 'shop' in x) == 2 and not any('rights reserved' in k.lower() for k in g) and unrec == [])
            print('C)', chk)
            results.append(chk.startswith('The track list of the text fits'))
            print('Fehler:', errs)
            results.append(not errs)
            b.close()
    finally:
        H.ws_release = orig_ws
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_freetext3161():
    """Credits Importer 3.161.0 (collected items Z-LEADMARK, Z-VINYLONLY; rules S292, S293), the text recognition alone (Node):
    A) a sign before a line is no part of the role: "⊛ Design by Gendema", "★ Mixed by Jane Roe", "→ Photos: John Doe", "🎸 Guitar: Jane Roe";
       "- Jane Roe: bass" and "* Drums: Bob" as before. "© 2019 Label Records", "℗ 2019 Label Records" keep their sign (© ® ™ ℗ are
       pictographic too – the golden register found the copyright line lost).
    B) distributors: "Exclusive EU distribution via Hiraeth Records:", "EU distribution: X", "Distribution - !K7", "Vertrieb: Indigo" –
       "Distributed By"; "Vinyl distribution: Cargo Records" bound to vinyl, "Digital distribution by The Orchard" to digital;
       "Distribution of the songs was slow." is none.
    C) what a shop writes: "Orange / Black Splatter Vinyl LP", "Estimated shipping: February 2027", "In stock and shipping now.",
       "Limited Edition Cassette" – left out as "shop" ("180g Black Vinyl 2LP" as an edition, S773); not "Cover by Red Vinyl", "Music by The LP",
       "Jane Roe – tape", "John Smith Vinyl"."""
    import json
    import subprocess
    NODE = r"""
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const known = /^(design by|mixed by|photos|guitar|bass|drums|cover by|music by|tape)$/i;
const isRole = (r) => known.test(String(r).trim());
const isCompanyRole = (r) => /^(distributed by|copyright \(c\)|phonographic copyright \(p\))$/i.test(String(r).trim());
const out = JSON.parse(process.argv[2]).map((t) => {
  const r = m.SOURCES.text.parse(t, { isRole, isCompanyRole, resolveTracks: () => null, resolveTitles: () => null, trackCount: 4 });
  return [t, r.credits.map((c) => [c.who.name, c.role.raw || c.role]), r.companies.map((c) => [c.who.name, c.role, c.medium || '']), (r.ignored || []).map((x) => x.why), r.unrecognized.length];
});
console.log(JSON.stringify(out));
"""
    lines = ['⊛ Design by Gendema', '★ Mixed by Jane Roe', '→ Photos: John Doe', '🎸 Guitar: Jane Roe', '- Jane Roe: bass', '* Drums: Bob', '© 2019 Label Records', '℗ 2019 Label Records',
             'Exclusive EU distribution via Hiraeth Records:', 'EU distribution: Hiraeth Records', 'Distribution - !K7', 'Vertrieb: Indigo',
             'Vinyl distribution: Cargo Records', 'Digital distribution by The Orchard', 'Distribution of the songs was slow.',
             'Orange / Black Splatter Vinyl LP', '⊛ Estimated shipping: February 2027', 'In stock and shipping now.', '180g Black Vinyl 2LP', 'Limited Edition Cassette',
             'Cover by Red Vinyl', 'Music by The LP', 'Jane Roe – tape', 'John Smith Vinyl']
    js = subprocess.run(['node', '-e', NODE, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(lines)], capture_output=True, text=True)
    got = {t: rest for t, *rest in json.loads(js.stdout)} if not js.returncode else {}
    if js.returncode:
        print(js.stderr[-600:])
    for t in lines:
        print(' ', t, '→', got.get(t))
    cr = lambda t: [tuple(x) for x in (got.get(t) or [[]])[0]]  # noqa: E731
    co = lambda t: [tuple(x) for x in (got.get(t) or [[], []])[1]]  # noqa: E731
    why = lambda t: (got.get(t) or [[], [], []])[2]  # noqa: E731
    ok_a = (cr('⊛ Design by Gendema') == [('Gendema', 'Design By')] and cr('★ Mixed by Jane Roe') == [('Jane Roe', 'Mixed By')] and cr('→ Photos: John Doe') == [('John Doe', 'Photos')]
            and cr('🎸 Guitar: Jane Roe') == [('Jane Roe', 'Guitar')] and cr('- Jane Roe: bass') == [('Jane Roe', 'bass')] and cr('* Drums: Bob') == [('Bob', 'Drums')]
            and [x[:2] for x in co('© 2019 Label Records')] == [('Label Records', 'Copyright (c)')] and [x[:2] for x in co('℗ 2019 Label Records')] == [('Label Records', 'Phonographic Copyright (p)')])
    ok_b = (co('Exclusive EU distribution via Hiraeth Records:') == [('Hiraeth Records', 'Distributed By', '')] and co('EU distribution: Hiraeth Records') == [('Hiraeth Records', 'Distributed By', '')]
            and co('Distribution - !K7') == [('!K7', 'Distributed By', '')] and co('Vertrieb: Indigo') == [('Indigo', 'Distributed By', '')]
            and co('Vinyl distribution: Cargo Records') == [('Cargo Records', 'Distributed By', 'vinyl')] and co('Digital distribution by The Orchard') == [('The Orchard', 'Distributed By', 'digital')]
            and not co('Distribution of the songs was slow.'))
    ok_c = (all(why(t) == ['shop'] for t in ('Orange / Black Splatter Vinyl LP', '⊛ Estimated shipping: February 2027', 'In stock and shipping now.', 'Limited Edition Cassette'))
            and why('180g Black Vinyl 2LP') == ['edition']  # ((3.301.0) S773: an edition with its weight first – left out as the edition)
            and cr('Cover by Red Vinyl') == [('Red Vinyl', 'Cover By')] and cr('Music by The LP') == [('The LP', 'Music By')] and cr('Jane Roe – tape') == [('Jane Roe', 'tape')]
            and 'shop' not in why('John Smith Vinyl'))
    results = [bool(got), ok_a, ok_b, ok_c]
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_igngroup3217():
    """Credits Importer 3.217.0 (collected items Z-IGNGROUP, Z-IGNDUP; rules S448, S449): a pasted text with lines left out for two
    reasons; its first line put into the list twice (as two lines of one edition give it).
    A) The list "lines left out on purpose": grouped by reason (the default) – each group with its number; the line once.
    B) "in page order": the lines one after another as on the page; the choice kept after the dashboard is drawn again.
    C) S448, S449 off: in page order."""
    TEXT = 'Bass: Ann Low\n\nThanks to all our friends.\n\nThanks Mom.\n\nIncluding a 52 p. booklet.'
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    LIST = """(() => { const d = document.querySelector('.dci-ignored'); if (!d) return null; d.open = true;
      return { groups: [...d.querySelectorAll('.dci-ign-group > details > summary')].map(x => x.textContent.trim()),
        lines: [...d.querySelectorAll('li:not(.dci-ign-group)')].map(li => li.querySelector('.dci-ign-text') ? li.querySelector('.dci-ign-text').textContent.trim() : li.textContent.trim()) }; })()"""

    def run(p, off=()):
        H.RULES_OFF = list(off)
        H.IGN_ORDER = None  # the default of the script: by reason
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', TEXT)
        pg.click('[data-act=text-load]')
        H.wait_for(pg, f"{LOGS}.filter(x => /Import complete/.test(x)).length >= 2", 60)
        H.settle(pg, 800)
        # (the same line twice, as two lines of one edition give it: put into the list, drawn again)
        pg.evaluate("window.__S.release.ignored.push({ ...window.__S.release.ignored[0] })")
        if not off:
            pg.evaluate("document.querySelector('[data-act=ign-order][data-order=why]').click()")
            H.settle(pg, 300)
        a = pg.evaluate(LIST)
        b2 = None
        if not off:
            pg.evaluate("document.querySelector('[data-act=ign-order][data-order=page]').click()")
            H.settle(pg, 300)
            b2 = pg.evaluate(LIST)
            b2['stored'] = pg.evaluate("localStorage.getItem('dci-ign-order')")
        b.close()
        return a, b2, errs
    results = []
    main0 = H.MAIN
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    try:
        with sync_playwright() as p:
            a, b2, errs = run(p)
            print('A)', a)
            print('B)', b2, errs)
            results.append(a and a['groups'] == ['thanks (2)', 'about the package (1)'] and a['lines'].count('Thanks to all our friends.') == 1)
            results.append(b2 and not b2['groups'] and b2['lines'][0].startswith('Thanks to all') and b2['stored'] == '"page"' and not errs)
            c, _, errs3 = run(p, off=['S448', 'S449'])
            print('C)', c)
            results.append(c and not c['groups'] and c['lines'][0].startswith('Thanks to all') and not errs3)
    finally:
        H.MAIN = main0
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_srcbutton3322():
    """Credits Importer 3.322.0 (F-SRCBUTTON): the toolbar names the source it was read from – "as on Discogs" after the release of Discogs, "as in the
    text" after a pasted text (until 3.321.0 always "as on Discogs": the toolbar was built before the source was known)."""
    TB = "[...document.querySelectorAll('[data-act=bulk-credit][data-mode=discogs]')].map(b => b.textContent.trim())"
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
        H.settle(pg, 500)
        dg = pg.evaluate(TB)
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', 'Ann Lee – guitar')
        pg.fill('[data-f=text-origin]', 'Booklet')
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.settle(pg, 500)
        tx = pg.evaluate(TB)
        b.close()
    print('Discogs:', dg, '· text:', tx, errs)
    ok = dg == ['as on Discogs', 'as on Discogs'] and tx == ['as in the text', 'as in the text'] and not errs
    print('Ergebnis:', 'OK' if ok else 'FEHLER')
    return ok


run_cases(globals())
