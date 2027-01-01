"""Texts, part 2: other languages and prose – German, Spanish, French, Nordic roles, prose credits, "sounds", band members (Credits Importer 3.31.1: the tests of this topic as cases, collected item 103).

Cases: foreign, nordic, prose, sounds, members – each the former smoke/t_<case>.py, unchanged; gondola, blackzenith (3.42.3); `python3 t_text_languages.py <case> …` runs only those."""
import harness as H  # noqa: F401 – used by the cases
H.NO_ANIM = True  # [3.77.0] (Z-FLK) reading and mapping: no transitions or animations to wait for
from caserun import run_cases, sync_playwright  # noqa: F401 – the shared browser


def case_foreign():
    """Credits Importer 3.21.2: instruments and voices in German, Spanish and French (collected item 43; T034, S025, R102, Q006).
    A pasted text with "Guitarra eléctrica", "Schlagzeug", "contrebasse, voix", "saxo tenor y soprano" (the kind after the
    instrument, shared), "Flügel", "Batterie", "Coros: Lucía y Marta" ("y" between names), "bajo" and "Alto".
    A) Each is mapped as its English term – electric guitar, drums (drum set), double bass, vocal, tenor and soprano
       saxophone, grand piano, background vocals – and gets no role credit (a translation: MusicBrainz's own names; "Batterie"
       is not credited "drums").
    B) "bajo" asks like "Bass" (which bass?), saying that it is a translation and gets no role credit.
    C) "Alto" alone asks: viola, alto saxophone or alto vocals – nothing assumed; "viola" sets the instrument, no role credit.
    D) The window "Mapping rules" lists T034 with the spellings and their languages; its search "@fr" finds the French ones."""
    for i, n in [(9130, 'viola'), (9131, 'grand piano'), (9132, 'tenor saxophone'), (9133, 'soprano saxophone')]:
        H.attr(i, n, 14, 14)
    H.attr(9134, 'alto vocals', 3, 3)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    TEXT = """Guitarra eléctrica: Juan Pérez
Schlagzeug – Max Mustermann
Marie Dupont : contrebasse, voix
Ana López – saxo tenor y soprano
Flügel: Hans Meier
Batterie : Paul Martin
Coros: Lucía y Marta
José – bajo
Alto: Pierre Leroux"""
    ROWS = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group')].map(g => [(g.querySelector('.dci-gname strong').dataset.name || g.querySelector('.dci-gname strong').textContent.trim()),
  [...g.querySelectorAll('tr.dci-row')].map(tr => { const t = tr.querySelector('[data-f=type]'); const p = tr.querySelector('[data-f=primary]');
    const c = tr.querySelector('[data-f=role-credit]');
    return [tr.querySelector('.dci-drole').dataset.raw.trim(), t ? (t.options[t.selectedIndex] || {}).text : '', p ? p.value : '', c ? c.value : '',
      (tr.querySelector('.dci-bass-ask') || { textContent: '' }).textContent.replace(/\\s+/g, ' ').trim()]; })])))()"""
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
        for k, v in g.items():
            print('   ', k, v)
        unrec = pg.evaluate("[...document.querySelectorAll('.dci-unrec li')].map(li => li.textContent)")
        row = lambda name, i=0: (g.get(name) or [['', '', '', '', '']] * (i + 1))[i][:4]
        ok_a = row('Juan Pérez') == ['Guitarra eléctrica', 'instrument', 'electric guitar', ''] \
            and row('Max Mustermann') == ['Schlagzeug', 'instrument', 'drums (drum set)', ''] \
            and row('Marie Dupont') == ['contrebasse', 'instrument', 'double bass', ''] and row('Marie Dupont', 1)[:2] == ['voix', 'vocal'] and row('Marie Dupont', 1)[3] == '' \
            and row('Ana López') == ['saxo tenor', 'instrument', 'tenor saxophone', ''] and row('Ana López', 1) == ['saxo soprano', 'instrument', 'soprano saxophone', ''] \
            and row('Hans Meier') == ['Flügel', 'instrument', 'grand piano', ''] and row('Paul Martin') == ['Batterie', 'instrument', 'drums (drum set)', ''] \
            and row('Lucía') == ['Coros', 'vocal', 'background vocals', ''] and row('Marta') == ['Coros', 'vocal', 'background vocals', ''] and unrec == []
        print('A)', ok_a, '| nicht erkannt:', unrec)
        # B) bajo asks like Bass
        jose = (g.get('José') or [['', '', '', '', '']])[0]
        ok_b = jose[:4] == ['bajo', 'instrument', 'bass', ''] and 'says only “bajo”' in jose[4] and '“bajo” is a translation, so there is no role credit' in jose[4]
        print('B) bajo:', jose, ok_b)
        # C) Alto asks; viola sets the instrument
        sec = "[...document.querySelectorAll('section.dci-group')].find(s => (s.querySelector('.dci-gname strong').dataset.name || s.querySelector('.dci-gname strong').textContent.trim()) === 'Pierre Leroux')"
        ask = pg.evaluate(f"(() => {{ const s = {sec}; return [...s.querySelectorAll('.dci-type-ask [data-act=type-pick]')].map(b => b.textContent.trim()); }})()")
        before = (g.get('Pierre Leroux') or [['']])[0]
        pg.evaluate(f"{sec}.querySelector('.dci-type-ask [data-act=type-pick][data-opt=\"0\"]').click()")
        H.settle(pg, 500)
        after = pg.evaluate(ROWS).get('Pierre Leroux')
        print('C) Alto: Auswahl', ask, '| vorher:', before[:4], '| nach „viola“:', after)
        ok_c = ask == ['viola', 'alto saxophone', 'alto vocals'] and before[1] in ('Choose type …', '') and after and after[0][:4] == ['Alto', 'instrument', 'viola', '']
        # D) the mapping rules window
        pg.click('[data-act=rules]')
        H.settle(pg, 400)
        t34 = pg.evaluate("[...document.querySelectorAll('[data-rf=tables] tr')].filter(tr => /Schlagzeug@de/.test(tr.textContent)).map(tr => tr.textContent.replace(/\\s+/g, ' ').trim())")
        pg.fill('[data-rf=search]', '@fr')
        H.settle(pg, 300)
        shown = pg.evaluate("[...document.querySelectorAll('[data-rf=tables] tbody tr')].filter(tr => !tr.hidden).map(tr => tr.textContent.replace(/\\s+/g, ' ').trim()).filter(t => /@/.test(t)).length")
        hidden_de_only = pg.evaluate("[...document.querySelectorAll('[data-rf=tables] tbody tr')].filter(tr => /Bratsche@de/.test(tr.textContent)).map(tr => tr.hidden)")
        print('D) T034:', t34[:1], '| mit „@fr“ sichtbar:', shown, '| nur deutsch (Bratsche) ausgeblendet:', hidden_de_only)
        ok_d = bool(t34) and 'Drums' in t34[0] and 'batería@es' in t34[0] and shown > 30 and hidden_de_only == [True]
        print('A)', ok_a, '| B)', ok_b, '| C)', ok_c, '| D)', ok_d)
        results += [ok_a, ok_b, ok_c, ok_d]
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_nordic():
    """Credits Importer 3.28.2: roles in Norwegian, Swedish and Danish, case-only names, an instrument by its last word
    (collected items 58, 59, 78; Windir "1184" as on Discogs, "Antifascist Freedom Music" as on Bandcamp).
    A) Discogs: "Graphics [Grafisk Utforming]" graphic design, "Mastered By [Mastering Av]" mastering, "Mixed By [Miksa Av]"
       mix, "Producer [Produsert Av]" producer – the bracket only names the role in Norwegian: no role credit (S032);
       "Vocals [Clean]", "Vocals [Screams]" with the credits "clean", "screams" in lower case (S034).
    B) "Artwork [Logo Og Kunst]" (Norwegian: logo and art) is two rows: design with the credit "logo" and artwork with the
       credit "art"; each says the role as written on Discogs (S033). On the Discogs page (companion) its line has two marks.
    C) Only the case differs from MusicBrainz: "VALFAR" (credited as, ANV) for Valfar, "KUNST MANN" for Kunst Mann, the
       label "Voices Of Wonder" (Distributed By) for Voices of Wonder – no "credited as" (S031); "M. Mann" for Master Mann
       stays. Typed in by hand, "VALFAR" stays. [3.38.12] (F-4, S060) "VALFAR" and "KUNST MANN" are in normal case from the start
       (the rows name S060 instead of S031).
    D) "Wood Flute" (Discogs) is the instrument flute with the role credit "wood flute" (S035).
    E) A pasted text: "Drums, percussion, and wood flutes" – flute credited "wood flutes" (S035); "Miksa av: X" mix without
       role credit (S032); "Logo og kunst: Y" design "logo" and artwork "art" (S033).
    F) [3.28.3] The rules at the rows (before C types a credit): S032 (Grafik Mann), S033 and not S018 (Kunst Mann), S034 and
       S031 (Valfar), S035 (Flute Frau)."""
    H.attr(9122, 'flute', 14, 14)
    H.attr(9123, 'percussion', 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    for i, gid, name, t0, lvl, attrs in [(1201, '1d4c0b5b-0000-4000-8000-000000001201', 'graphic design', 'artist', 'release', (1, 526, 1150)),
                                         (1202, '1d4c0b5b-0000-4000-8000-000000001202', 'artwork', 'artist', 'release', (1, 1150)),
                                         (1203, '1d4c0b5b-0000-4000-8000-000000001203', 'distributed', 'label', 'release', ())]:
        H.lt(i, gid, name, t0, lvl, attrs)
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    for i, n in [(3011, 'Grafik Mann'), (3012, 'Master Mann'), (3013, 'Mix Mann'), (3014, 'Kunst Mann'), (3015, 'Valfar'), (3016, 'Flute Frau')]:
        H.ARTISTS[i] = (H.uid('dddddddd', i - 2990), n)
    H.COMPANIES[1006] = ('label', H.uid('eeeeeeee', 6), 'Voices of Wonder')
    CREDITS = [('Grafik Mann', 'Graphics [Grafisk Utforming]', 3011, ''), ('Master Mann', 'Mastered By [Mastering Av]', 3012, 'M. Mann'),
               ('Mix Mann', 'Mixed By [Miksa Av]', 3013, ''), ('KUNST MANN', 'Artwork [Logo Og Kunst]', 3014, ''),
               ('Bob Producer', 'Producer [Produsert Av]', 3005, ''), ('Valfar', 'Vocals [Clean]', 3015, 'VALFAR'),
               ('Valfar', 'Vocals [Screams]', 3015, 'VALFAR'), ('Flute Frau', 'Wood Flute', 3016, '')]
    orig = H.discogs_release


    def rel():
        d = orig()
        d['extraartists'] = [{'name': n, 'anv': anv, 'role': r, 'tracks': '', 'id': i, 'join': ''} for n, r, i, anv in CREDITS]
        d['companies'] = [{'name': 'Voices Of Wonder', 'entity_type_name': 'Distributed By', 'id': 1006, 'catno': ''}]
        for t in d['tracklist']:
            t['extraartists'] = []
        return d


    def page():
        lis = ''.join(f'<li><span>{r}</span> – <a href="/artist/{i}-{n.replace(" ", "-")}">{anv or n}</a></li>' for n, r, i, anv in CREDITS)
        rows = ''.join(f'<tr data-track-position="{i + 1}"><td>{i + 1}</td><td>{t}</td></tr>' for i, t in enumerate(H.TITLES))
        return (f'<!doctype html><html><head><meta charset="utf-8"><title>Discogs</title></head><body><h1>Test Band – Testalbum</h1>'
                f'<section id="release-tracklist"><table>{rows}</table></section><section id="release-credits"><ul>{lis}</ul>'
                '<h2>Companies, etc.</h2><ul><li><span>Distributed By</span> – <a href="/label/1006-x">Voices Of Wonder</a></li></ul></section></body></html>')


    H.discogs_release = rel
    H.discogs_page = page
    TEXT = """Richard Gilman-Opalsky: Drums, percussion, and wood flutes
Miksa av: Ola Nordmann
Logo og kunst: Kari Nordmann"""
    ROWS = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group')].map(g => [(g.querySelector('.dci-gname strong').dataset.name || g.querySelector('.dci-gname strong').textContent.trim()),
  [...g.querySelectorAll('tr.dci-row')].map(tr => { const t = tr.querySelector('[data-f=type]'); const p = tr.querySelector('[data-f=primary]');
    const c = tr.querySelector('[data-f=role-credit]'); const cr = tr.querySelector('[data-f=credit]'); const sp = [...tr.querySelectorAll('.dci-sub')].find(x => /one row per task/.test(x.textContent));
    return [tr.querySelector('.dci-drole').dataset.raw.trim(), t ? (t.options[t.selectedIndex] || {}).text : '', p ? p.value : '', c ? c.value : '-', cr ? cr.value : '-',
      sp ? sp.textContent.trim() : '']; })])))()"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        dg, dgerr = H.open_discogs(ctx)
        pg, errs = H.open_mb_edit(ctx, companion=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 1500)
        g = pg.evaluate(ROWS)
        for k, v in g.items():
            print('   ', k, v)
        row = lambda name, i=0: ((g.get(name) or []) + [['', '', '', '', '', '']] * (i + 1))[i]
        RULES = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(s => (s.querySelector('.dci-gname strong').dataset.name || s.querySelector('.dci-gname strong').textContent.trim()) === name);
      return g ? [...g.querySelectorAll('tr.dci-row')].map(tr => [...tr.querySelectorAll('.dci-ruleid')].map(b => b.textContent.trim())) : null; }"""
        # [3.38.12] (F-4, S060) "KUNST MANN" is "Kunst Mann"
        f1 = {n: pg.evaluate(RULES, n) for n in ('Grafik Mann', 'Kunst Mann', 'Valfar', 'Flute Frau')}
        # A)
        a = [row('Grafik Mann'), row('Master Mann'), row('Mix Mann'), row('Bob Producer'), row('Valfar', 0), row('Valfar', 1)]
        print('A) nordisch:', [x[:4] for x in a])
        results.append(a[0][1] == 'graphic design' and a[0][3] in ('', '-') and a[1][1] == 'mastering' and a[1][3] in ('', '-')
                       and a[2][1] == 'mix' and a[2][3] in ('', '-') and a[3][1] == 'producer' and a[3][3] in ('', '-')
                       and a[4][:4] == ['Vocals [Clean]', 'vocal', a[4][2], 'clean'] and a[5][:4] == ['Vocals [Screams]', 'vocal', a[5][2], 'screams'])
        # B)
        k = g.get('Kunst Mann') or g.get('KUNST MANN') or []
        poll = lambda js: H.wait_for(dg, js, 20)
        poll("document.querySelectorAll('#release-credits .dci-dg-mark').length >= 9")
        marks = dg.evaluate("""[...document.querySelectorAll('#release-credits li')].map(li => [li.querySelector('span').textContent, li.querySelectorAll('.dci-dg-mark').length])""")
        print('B) Kunst:', k, '| Zeichen auf Discogs:', marks)
        results.append([x[:4] for x in k] == [['Design [Logo]', 'design', '', 'logo'], ['Artwork [Art]', 'artwork', '', 'art']]
                       and all('Artwork [Logo Og Kunst]' in x[5] for x in k) and dict(marks).get('Artwork [Logo Og Kunst]') == 2)
        # C) case only
        vow = g.get('Voices Of Wonder') or g.get('Voices of Wonder') or []
        c1 = [row('Valfar', 0)[4], row('Valfar', 1)[4], [x[4] for x in k], [x[4] for x in vow], row('Master Mann')[4]]
        # [3.32.2] the head showed "VALFAR*" (the release's spelling); [3.38.12] (S060) "Valfar" – its spelling in normal case
        sec = "section.dci-group:has(.dci-gname strong:text-is('Valfar'))"
        f = pg.locator(f'{sec} tr.dci-row').nth(0).locator('[data-f=credit]')
        f.fill('VALFAR')
        f.dispatch_event('change')
        H.settle(pg, 600)
        c2 = pg.evaluate(ROWS).get('Valfar')[0][4]
        print('C) credited as – Valfar, Kunst, Voices of Wonder, Master Mann:', c1, '| von Hand:', c2)
        results.append(c1 == ['', '', ['', ''], [''], 'M. Mann'] and c2 == 'VALFAR')
        # D)
        d1 = row('Flute Frau')
        print('D) Wood Flute:', d1[:4])
        results.append(d1[:4] == ['Wood Flute', 'instrument', 'flute', 'wood flute'])
        # F) [3.28.3] the rules named at the rows (read before C)
        print('F) Regeln an den Zeilen:', f1)
        results.append('S032' in f1['Grafik Mann'][0] and all('S033' in r and 'S018' not in r and 'S060' in r for r in f1['Kunst Mann'])
                       and all('S034' in r and 'S060' in r for r in f1['Valfar']) and 'S035' in f1['Flute Frau'][0])
        # E) a pasted text
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', TEXT)
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.settle(pg, 1500)
        e = pg.evaluate(ROWS)
        for k2, v in e.items():
            print('   ', k2, v)
        unrec = pg.evaluate("[...document.querySelectorAll('.dci-unrec li')].map(li => li.textContent)")
        ro = e.get('Richard Gilman-Opalsky') or []
        print('E) Text:', [x[:4] for x in ro], '| Ola:', [x[:4] for x in e.get('Ola Nordmann') or []], '| Kari:', [x[:4] for x in e.get('Kari Nordmann') or []], '| nicht erkannt:', unrec)
        results.append([x[:4] for x in ro][-1:] == [['wood flutes', 'instrument', 'flute', 'wood flutes']] and len(ro) == 3
                       and [x[:2] + [x[3]] for x in e.get('Ola Nordmann') or []] in ([['Miksa av', 'mix', '']], [['Miksa av', 'mix', '-']])
                       and [x[:4] for x in e.get('Kari Nordmann') or []] == [['Design [Logo]', 'design', '', 'logo'], ['Artwork [Art]', 'artwork', '', 'art']]
                       and not unrec)
        print('Fehler:', errs, dgerr)
        results.append(not errs and not dgerr)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_prose():
    """Credits Importer 3.29.0 (milestone "Text recognition, part 3"): credits in prose, places of joined verbs, lists of kinds
    (collected items 70, 71, 76, 77; the texts of ekstasis, Erosion and Antifascist Freedom Music on Bandcamp, pasted).
    A) "A chronicle of rabid deeds, dutifully unearthed from accursed crossroads' soil by K.M. (sounds, words) & E. (voice)."
       → K.M. performer and lyricist, E. vocals (S038, T041; [3.30.6] the performer row is "Sounds", asked – Q008); "Cover artwork channeled by Drahmarduk." → artwork credited
       "cover artwork" (R103, T042); "Logo carved by the guided hand of BMS Illustration." → BMS Illustration, design
       credited "logo" (T042).
    B) "Mixed and mastered at TQA.HQ (July 2026). Thanks to EXEcentrer and Isohyet." → TQA.HQ mixed at and mastered at (S039),
       July 2026 in the date matrix under Mix and under Mastering (D020); the thanks left out.
    C) "Frank Trompeter: Tenor, alto, soprano saxophones" → tenor, alto and soprano saxophone, no role credit (S040);
       "Richard Gilman-Opalsky: Drums, percussion, and wood flutes" → flute credited "wood flutes".
    D) "Mixed and mastered by Brandon Carnes in March 2026." → mix and mastering, March 2026 under Mix and Mastering.
    E) Nothing listed as not recognized.
    F) [3.29.1] "Assembled by Kai Lurk (noises, electronics) & Fen Field (field recordings)." → Kai Lurk effects credited
       "noises" and electronic instruments credited "electronics", Fen Field field recordist (T041)."""
    for i, n in [(9130, 'tenor saxophone'), (9131, 'soprano saxophone'), (9122, 'flute'), (9123, 'percussion'), (9124, 'effects'), (9125, 'electronic instruments')]:
        H.attr(i, n, 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.lt(1202, '1d4c0b5b-0000-4000-8000-000000001202', 'artwork', 'artist', 'release', (1, 1150))
    H.lt(1204, '1d4c0b5b-0000-4000-8000-000000001204', 'mastered at', 'place', 'release', ())
    H.lt(1205, '1d4c0b5b-0000-4000-8000-000000001205', 'field recordist', 'artist', 'recording', (1,))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    TEXT = """A chronicle of rabid deeds, dutifully unearthed from accursed crossroads' soil by K.M. (sounds, words) & E. (voice).
Cover artwork channeled by Drahmarduk.
Logo carved by the guided hand of BMS Illustration.
Mixed and mastered at TQA.HQ (July 2026). Thanks to EXEcentrer and Isohyet.
Frank Trompeter: Tenor, alto, soprano saxophones
Richard Gilman-Opalsky: Drums, percussion, and wood flutes
Mixed and mastered by Brandon Carnes in March 2026.
Assembled by Kai Lurk (noises, electronics) & Fen Field (field recordings)."""
    ROWS = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group')].map(g => [(g.querySelector('.dci-gname strong').dataset.name || g.querySelector('.dci-gname strong').textContent.trim()),
  [...g.querySelectorAll('tr.dci-row')].map(tr => { const t = tr.querySelector('[data-f=type]'); const p = tr.querySelector('[data-f=primary]');
    const c = tr.querySelector('[data-f=role-credit]');
    return [tr.querySelector('.dci-drole').dataset.raw.trim(), t ? (t.options[t.selectedIndex] || {}).text : '', p ? p.value : '', c ? c.value : '-']; })])))()"""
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
        H.settle(pg, 1500)
        g = pg.evaluate(ROWS)
        for k, v in g.items():
            print('   ', k, v)
        cols = pg.evaluate("[...document.querySelectorAll('[data-colhead]')].map(x => x.textContent.replace(/\\s+/g, ' ').trim().slice(0, 40))")
        role = lambda n: [x[0] for x in g.get(n, [])]
        # A)
        a1 = [role('K.M.'), g.get('E.'), g.get('Drahmarduk'), g.get('BMS Illustration')]
        print('A) Prosa:', a1, '| Werke-Spalten:', cols)
        results.append('Sounds' in role('K.M.') and ['Sounds', 'performer'] in [x[:2] for x in g.get('K.M.', [])] and any('K.M.' in c for c in cols) and (g.get('E.') or [[]])[0][:2] == ['Vocals', 'vocal']
                       and (g.get('Drahmarduk') or [[]])[0][1:4:2] == ['artwork', 'cover artwork'] and (g.get('BMS Illustration') or [[]])[0][1:4:2] == ['design', 'logo'])
        # B) + D) places and dates
        pool = pg.evaluate(f"JSON.parse(localStorage.getItem('dci-date-pool:{H.REL}') || '[]')")
        mx = pg.evaluate(f"JSON.parse(localStorage.getItem('dci-date-matrix:{H.REL}') || '{{}}')")
        byId = {d['id']: d for d in pool}
        # (the cells of the text: those of 2026 – the Discogs release loaded before it has 2001)
        cells = sorted(x for x in ((c['col'], '-'.join(str(y) for y in (byId[c['date']]['begin']['year'], byId[c['date']]['begin']['month']))) for c in mx.get('cells', [])) if x[1].startswith('2026'))
        print('B/D) TQA.HQ:', g.get('TQA.HQ'), '| Matrix:', cells)
        results.append([x[0] for x in g.get('TQA.HQ', [])] == ['Mixed At', 'Mastered At']
                       and cells == [('mastering', '2026-3'), ('mastering', '2026-7'), ('mix', '2026-3'), ('mix', '2026-7')])
        # C)
        c1 = [x[1:] for x in g.get('Frank Trompeter', [])]
        c2 = g.get('Richard Gilman-Opalsky', [])
        print('C) Saxophone:', c1, '| wood flutes:', c2)
        results.append(c1 == [['instrument', 'tenor saxophone', ''], ['instrument', 'alto saxophone', ''], ['instrument', 'soprano saxophone', '']]
                       and c2[-1][1:] == ['instrument', 'flute', 'wood flutes'] and len(c2) == 3)
        d1 = role('Brandon Carnes')
        print('D) Brandon Carnes:', d1)
        results.append(d1 == ['Mixed By', 'Mastered By'])
        # F) [3.29.1]
        f1 = [g.get('Kai Lurk'), g.get('Fen Field')]
        print('F) Kai Lurk, Fen Field:', f1)
        results.append([x[1:] for x in (f1[0] or [])] == [['instrument', 'effects', 'noises'], ['instrument', 'electronic instruments', 'electronics']]
                       and [x[1] for x in (f1[1] or [])] == ['field recordist'])
        unrec = pg.evaluate("[...document.querySelectorAll('.dci-unrec li')].map(li => li.textContent)")
        print('E) nicht erkannt:', unrec)
        results.append(not unrec)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_sounds():
    """Credits Importer 3.30.6: "Sounds" – performer or effects, asked (collected item 85; the maintainer's answers of
    2026-10-25 01:59 and 02:28).
    A) Discogs "Sounds": a performer row (R104) with the question "performer, or the instrument effects credited “sounds”?"
       – until answered it stays performer (and would be staged as such); the rule Q008 at the row.
    B) "effects" chosen: the instrument effects with the role credit "sounds" (lower case); "performer" chosen again: back.
    C) A pasted text: "… by K.M. (sounds, words)" and "Sounds: Jane Doe" – both performer with the question."""
    H.attr(9124, 'effects', 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.ARTISTS[3050] = (H.uid('dddddddd', 50), 'Sound Person')
    orig = H.discogs_release


    def rel():
        d = orig()
        d['extraartists'].append({'name': 'Sound Person', 'anv': '', 'role': 'Sounds', 'tracks': '', 'id': 3050, 'join': ''})
        return d


    H.discogs_release = rel
    ROW = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(s => (s.querySelector('.dci-gname strong').dataset.name || s.querySelector('.dci-gname strong').textContent.trim()) === name);
  if (!g) return null; const tr = [...g.querySelectorAll('tr.dci-row')].find(r => /sounds/i.test(r.querySelector('.dci-drole').dataset.raw)) || g.querySelector('tr.dci-row');
  const t = tr.querySelector('[data-f=type]'); const ask = tr.querySelector('.dci-type-ask'); const p = tr.querySelector('[data-f=primary]'); const c = tr.querySelector('[data-f=role-credit]');
  return { id: tr.dataset.row, role: tr.querySelector('.dci-drole').dataset.raw.trim(), type: t ? (t.options[t.selectedIndex] || {}).text : '', primary: p ? p.value : '', credit: c ? c.value : '',
    ask: ask ? ask.textContent.replace(/\\s+/g, ' ').trim() : null, opts: ask ? [...ask.querySelectorAll('[data-act=type-pick]')].map(b => b.textContent.trim()) : [],
    rules: [...tr.querySelectorAll('.dci-ruleid')].map(b => b.textContent.trim()) }; }"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 800)
        # A)
        a1 = pg.evaluate(ROW, 'Sound Person')
        print('A)', a1)
        results.append(a1 and a1['type'] == 'performer' and a1['opts'] == ['performer', 'effects (credited “sounds”)'] and 'Stays performer' in a1['ask']
                       and 'R104' in a1['rules'] and 'Q008' in a1['rules'])
        # B)
        pg.click(f'tr[data-row="{a1["id"]}"] [data-act=type-pick][data-opt="1"]')
        H.settle(pg, 400)
        b1 = pg.evaluate(ROW, 'Sound Person')
        pg.click(f'tr[data-row="{a1["id"]}"] [data-act=type-pick][data-opt="0"]')
        H.settle(pg, 400)
        b2 = pg.evaluate(ROW, 'Sound Person')
        print('B) effects:', [b1['type'], b1['primary'], b1['credit']], '| performer:', [b2['type'], b2['credit']])
        results.append(b1['type'] == 'instrument' and b1['primary'] == 'effects' and b1['credit'] == 'sounds' and b2['type'] == 'performer' and b2['credit'] in ('', '-'))
        # C) a pasted text
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', 'A chronicle of rabid deeds, dutifully unearthed from accursed soil by K.M. (sounds, words).\nSounds: Jane Doe')
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.settle(pg, 1200)
        c1, c2 = pg.evaluate(ROW, 'K.M.'), pg.evaluate(ROW, 'Jane Doe')
        print('C) K.M.:', c1, '\n   Jane Doe:', c2)
        results.append(c1 and c1['type'] == 'performer' and len(c1['opts']) == 2 and c2 and c2['type'] == 'performer' and len(c2['opts']) == 2)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_members():
    """Credits Importer 3.30.7: the members of a band (collected item 96; https://visionfortune.bandcamp.com/album/iii).
    A) A pasted text, the release's artist Vision Fortune: "Vision Fortune are AC Williams, Alex Townend and Andres Ayerbe" –
       each of the three a performer (S041, T043); "The band is now a trio." and "Vision Fortune is back with a new album."
       give no entry.
    B) Bandcamp, the sentence in the "about" text (which otherwise gives only places): the three performers again; "Vision
       Fortune is back with a new album." there neither."""
    ROWS = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group')].map(g => [(g.querySelector('.dci-gname strong').dataset.name || g.querySelector('.dci-gname strong').textContent.trim()),
  [...g.querySelectorAll('tr.dci-row')].map(tr => { const t = tr.querySelector('[data-f=type]'); return [tr.querySelector('.dci-drole').dataset.raw.trim(), t ? (t.options[t.selectedIndex] || {}).text : '', (tr.querySelector('[data-tcount]') || {}).textContent]; })])))()"""
    MEMBERS = ['AC Williams', 'Alex Townend', 'Andres Ayerbe']
    VF = (H.uid('dddddddd', 60), 'Vision Fortune')
    H.ARTISTS[3060] = VF
    H.RELEASE_AC[:] = [(VF[0], 'Vision Fortune', 'Vision Fortune', '')]
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 600)
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', 'Vision Fortune are AC Williams, Alex Townend and Andres Ayerbe\nThe band is now a trio.\nVision Fortune is back with a new album.')
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.settle(pg, 1200)
        g = pg.evaluate(ROWS)
        a1 = {n: [x[1] for x in g.get(n, [])] for n in MEMBERS}
        print('A) Text:', a1, '| Einträge:', list(g))
        results.append(all(v == ['performer'] for v in a1.values()) and not any(('trio' in k or 'back' in k) for k in g))
        print('Fehler:', errs)
        results.append(not errs)
        b.close()

    # B) Bandcamp, the "about" text
    BAND = 'https://visionfortune.bandcamp.com'
    ALBUM = f'{BAND}/album/iii'
    H.BC_ARTISTS[BAND + '/'] = VF
    TRACKS = [{'track_num': i + 1, 'title': t, 'title_link': f'/track/song-{i + 1}', 'duration': 180.0} for i, t in enumerate(H.TITLES)]
    ABOUT = ('Vision Fortune is back with a new album.\nRecorded in a cottage in rural Wales.\n'
             'Vision Fortune are AC Williams, Alex Townend and Andres Ayerbe')
    H.BC_PAGES[ALBUM] = H.bc_html({'artist': 'Vision Fortune', 'current': {'title': 'III', 'credits': '', 'about': ABOUT, 'release_date': '02 Oct 2026 00:00:00 GMT'},
                                   'trackinfo': TRACKS}, ALBUM)
    for t in TRACKS:
        url = f'{BAND}{t["title_link"]}'
        H.BC_PAGES[url] = H.bc_html({'artist': 'Vision Fortune', 'album_url': '/album/iii', 'current': {'title': t['title'], 'credits': ''}, 'trackinfo': [t]}, url)
    orig_ws = H.ws_release


    def ws(full=False):
        d = orig_ws(full)
        d['relations'] = [{'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}}]
        for m in d['media']:
            m['format'] = 'Digital Media'
        return d


    H.ws_release = ws
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        pg.click('#dci-open')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
        H.settle(pg, 1500)
        g = pg.evaluate(ROWS)
        b1 = {n: [x[1] for x in g.get(n, [])] for n in MEMBERS}
        print('B) Bandcamp „about“:', b1, '| Einträge:', list(g))
        results.append(all(v == ['performer'] for v in b1.values()) and not any('back' in k for k in g))
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


GONDOLA = """Chris Lippincott — pedal steel • 3 

Matt Glassmeyer — saxophones • 1, 8 
Wurlitzer • 1, 8 
organ • 1 
horns • 8 
percussion • 1, 4 

Raymond Joseph — synthesizer, bass • 6 

Rich Ruth — synthesizer • 2 

Juan Solorzano — guitars • 2, 7 
zither • 7 

Ross McReynolds – drum programming • 1, 3, 8 
drums • 2 
sampling • 3 
synthesizers • 1, 3, 4, 6, 7, 8, 9 
percussion • 4, 5 
piano • 5 
bass • 8 
guitar • 9 

All songs mixed by Dylan Alledridge, 
Skinny Elephant recording 
All songs mastered by Trevor Richardson 
Recorded all over the place 
Artwork by Micah Mathewson 
Website by Max Helgemo 
and Jacob Dawson-Daley"""
# the rows of each entry: [type, instrument, role credit, tracks]
GON_ROWS = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group')].map(g => [(g.querySelector('.dci-gname strong').dataset.name || g.querySelector('.dci-gname strong').textContent.trim()),
  [...g.querySelectorAll('tr.dci-row')].map(r => [(r.querySelector('[data-f=type]') || {}).selectedOptions?.[0]?.text || '', (r.querySelector('[data-f=primary]') || {}).value || '',
    (r.querySelector('[data-f=role-credit]') || {}).value || '',
    [...document.querySelectorAll(`tr[data-tracksrow="${r.dataset.row}"] input[data-f=track]:checked`)].map(x => Number(x.dataset.i) + 1).join(',')])])))()"""


def gon_setup():
    H.REC[:] = [H.uid('bbbbbbbb', i) for i in range(1, 10)]
    H.TITLES[:] = ['Song One', 'Song Two', 'Song Three', 'Song Four'] + [f'Piece {i}' for i in range(5, 10)]
    RM = (H.uid('dddddddd', 61), 'Ross McReynolds')
    H.ARTISTS[3061] = RM
    H.RELEASE_AC[:] = [(RM[0], 'Ross McReynolds', 'Ross McReynolds', '')]
    for i, n in [(9310, 'pedal steel guitar'), (9311, 'Wurlitzer electric piano'), (9312, 'organ'), (9313, 'horn'), (9314, 'brass'),
                 (9315, 'percussion'), (9316, 'zither'), (9317, 'sampler')]:
        H.attr(i, n, 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.lt(9993, H.uid('1a1a1a1a', 9993), 'artwork', 'artist', 'release', (1150,))
    H.lt(9995, H.uid('1a1a1a1a', 9995), 'programming', 'artist', 'recording', (1, 526))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}


def gon_read(pg, text):
    H.src_menu(pg, 'text-open')
    pg.fill('[data-f=text-src]', text)
    pg.click('[data-act=text-load]')
    H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
    H.settle(pg, 1200)
    pg.evaluate("[...document.querySelectorAll('tr.dci-row [data-act=row-open], tr.dci-row .dci-row-open')].forEach(b => b.click())")
    H.settle(pg, 600)
    g = pg.evaluate(GON_ROWS)
    unrec = pg.evaluate("[...document.querySelectorAll('.dci-unrec li')].map(l => l.textContent.trim())")
    ign = pg.evaluate("[...document.querySelectorAll('.dci-ignored li')].map(l => l.textContent.replace(/\\s+/g, ' ').trim())")
    return g, unrec, ign


def case_gondola():
    """Credits Importer 3.42.3 (collected item Z-GON; rules S069 – S072, question Q013): the credits of Ross McReynolds "Gondola"
    (Bandcamp, https://rossmcreynolds.bandcamp.com/album/gondola) as a pasted text, nine tracks, the release's artist Ross McReynolds.
    A) As on the page: every line read (until 3.42.2 four credits, 22 lines not recognized) – the tracks after "•" (S070), the lines
       of roles below a name his until an empty line ("Wurlitzer • 1, 8" … of Matt Glassmeyer), the en dash like the em dash (Ross
       McReynolds), "All songs mixed by Dylan Alledridge," mix on all tracks without the role credit "All songs", "Skinny Elephant
       recording" below it the place mixed at (S071); "Recorded all over the place", "Website by Max Helgemo" and "and Jacob
       Dawson-Daley" left out on purpose (S072); plurals the instruments of MusicBrainz (saxophone, guitar, synthesizer), sampling →
       sampler, pedal steel → pedal steel guitar, Wurlitzer → Wurlitzer electric piano, horns → horn credited "horns" (Q013: set at
       once, brass to choose); nothing not recognized.
    B) The same text with the companion's status mark "○" before each line (S069): the same entries and rows.
    C) "brass" chosen at the horns: brass, still credited "horns"; the question then offers horn."""
    gon_setup()
    marked = '\n'.join(('○ ' + l) if l.strip() else l for l in GONDOLA.split('\n'))
    ALL = ','.join(str(i) for i in range(1, 10))
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        seen = []
        for label, text in (('A', GONDOLA), ('B', marked)):
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            g, unrec, ign = gon_read(pg, text)
            keep = {k: v for k, v in g.items() if k not in ('Drum Guy', 'Writer W')}
            for k, v in keep.items():
                print(f'  {label}) {k}:', v)
            print(f'  {label}) nicht erkannt:', unrec, '| weggelassen:', ign)
            seen.append(keep)
            prim = lambda n: sorted((r[1] or r[0], r[3]) for r in keep.get(n, []))
            mg = {r[1]: r for r in keep.get('Matt Glassmeyer', [])}
            rm = {(r[1] or r[0]): r for r in keep.get('Ross McReynolds', [])}
            results.append(prim('Chris Lippincott') == [('pedal steel guitar', '3')]
                           and sorted(mg) == ['Wurlitzer electric piano', 'horn', 'organ', 'percussion', 'saxophone']
                           and [mg['saxophone'][3], mg['Wurlitzer electric piano'][3], mg['organ'][3], mg['horn'][3], mg['percussion'][3]] == ['1,8', '1,8', '1', '8', '1,4']
                           and mg['horn'][2] == 'horns'
                           and prim('Raymond Joseph') == [('bass', '6'), ('synthesizer', '6')] and prim('Rich Ruth') == [('synthesizer', '2')]
                           and prim('Juan Solorzano') == [('guitar', '2,7'), ('zither', '7')]
                           # ([3.324.0] S907: "drum programming" a drum machine credited "drum programming" – until 3.323.0 programming)
                           and sorted(rm) == ['bass', 'drum machine', 'drums (drum set)', 'guitar', 'percussion', 'piano', 'sampler', 'synthesizer']
                           and rm['drum machine'][2] == 'drum programming'
                           and [rm['drum machine'][3], rm['drums (drum set)'][3], rm['sampler'][3], rm['synthesizer'][3], rm['percussion'][3], rm['piano'][3], rm['bass'][3], rm['guitar'][3]]
                           == ['1,3,8', '2', '3', '1,3,4,6,7,8,9', '4,5', '5', '8', '9'])
            results.append([r[0] for r in keep.get('Dylan Alledridge', [])] == ['mix'] and not any('all songs' in r[2].lower() for r in keep.get('Dylan Alledridge', []))
                           and [r[0] for r in keep.get('Trevor Richardson', [])] == ['mastering'] and [r[0] for r in keep.get('Micah Mathewson', [])] == ['artwork']
                           and [r[0] for r in keep.get('Skinny Elephant recording', [])] == ['mixed at']
                           and not unrec and len(ign) == 3 and ign[0].startswith('Recorded all over the place') and 'no place named' in ign[0]
                           and ign[1].startswith('Website by Max Helgemo') and 'a website' in ign[1] and ign[2].startswith('and Jacob Dawson-Daley')
                           and not any(n in keep for n in ('Max Helgemo', 'Jacob Dawson-Daley', 'All songs')))
            if label == 'A':
                # C) the horns: brass chosen
                ask = pg.evaluate("""(() => { const d = document.querySelector('.dci-bass-ask[data-question=Q013]'); return d ? { text: d.textContent.replace(/\\s+/g, ' ').trim(), btns: [...d.querySelectorAll('button')].map(x => x.textContent.trim()) } : null; })()""")
                pg.evaluate("document.querySelector('.dci-bass-ask[data-question=Q013] [data-act=instr-pick][data-instr=brass]').click()")
                H.settle(pg, 600)
                g2 = pg.evaluate(GON_ROWS)
                ask2 = pg.evaluate("""(() => { const d = document.querySelector('.dci-bass-ask[data-question=Q013]'); return d ? [...d.querySelectorAll('button')].map(x => x.textContent.trim()) : null; })()""")
                horn = [r for r in g2.get('Matt Glassmeyer', []) if r[3] == '8']
                print('C) Frage:', ask, '| brass gewählt:', horn, '| danach:', ask2)
                results.append(bool(ask) and ask['text'].startswith('“horns” is set as horn (credited “horns”) – or as:') and ask['btns'] == ['brass', 'wind instruments']
                               and [r[1:3] for r in horn] == [['brass', 'horns']] and ask2 == ['horn', 'wind instruments'])  # ([3.97.0] Z-QGTR)
            print('Fehler:', errs)
            results.append(not errs)
            ctx.close()
        results.append(len(seen) == 2 and seen[0] == seen[1])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


BLACK_ZENITH = """With Black Zenith, Stellarium turns toward the dark geometry of the cosmos, where distant suns dissolve, moons become unfamiliar worlds, and the boundaries of observation begin to blur. From the shifting stars of Mira to the depths of Fornax, these eight compositions trace an enigmatic course through the celestial unknown. At its center lies the black zenith: a point of perfect obscuration, where light and darkness meet, and the universe reveals itself through what it conceals."""


def case_blackzenith():
    """Credits Importer 3.42.3 (collected item Z-BZ; rule S073): the liner notes of Stellarium "Black Zenith" (Bandcamp,
    https://exospheremusic.bandcamp.com/album/black-zenith) – "With Black Zenith, Stellarium turns toward …".
    A) Pasted as a text, the release "Black Zenith" by Stellarium: no entry "Black Zenith" (until 3.42.2 a guest performer) – the line
       is prose; "Special Guest: Black Zenith" gives none either (the release's title is no person), "Special Guest: Mira" none (a
       track's title), "Special Guest: Jane Roe" a guest performer.
    B) Bandcamp, the text as the "about" text of the album "Black Zenith": no entry "Black Zenith" either."""
    ROWS = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group')].map(g => [(g.querySelector('.dci-gname strong').dataset.name || g.querySelector('.dci-gname strong').textContent.trim()),
      [...g.querySelectorAll('tr.dci-row')].map(tr => { const t = tr.querySelector('[data-f=type]'); return t ? (t.options[t.selectedIndex] || {}).text : ''; })])))()"""
    ST = (H.uid('dddddddd', 62), 'Stellarium')
    H.ARTISTS[3062] = ST
    H.RELEASE_AC[:] = [(ST[0], 'Stellarium', 'Stellarium', '')]
    H.REL_TITLE = 'Black Zenith'
    H.TITLES[:] = ['Mira', 'Fornax', 'Song Three', 'Song Four']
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
        pg.fill('[data-f=text-src]', BLACK_ZENITH + '\nSpecial Guest: Black Zenith\nSpecial Guest: Mira\nSpecial Guest: Jane Roe')
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.settle(pg, 1200)
        g = pg.evaluate(ROWS)
        print('A) Text:', {k: v for k, v in g.items() if k not in ('Drum Guy', 'Writer W')})
        results.append('Black Zenith' not in g and 'Mira' not in g and g.get('Jane Roe') == ['performer'] and not any('Zenith' in k for k in g))
        print('Fehler:', errs)
        results.append(not errs)
        b.close()

    # B) Bandcamp, the "about" text of the album
    BAND = 'https://exospheremusic.bandcamp.com'
    ALBUM = f'{BAND}/album/black-zenith'
    H.BC_ARTISTS[BAND + '/'] = ST
    TRACKS = [{'track_num': i + 1, 'title': t, 'title_link': f'/track/song-{i + 1}', 'duration': 180.0} for i, t in enumerate(H.TITLES)]
    H.BC_PAGES[ALBUM] = H.bc_html({'artist': 'Stellarium', 'current': {'title': 'Black Zenith', 'credits': '', 'about': BLACK_ZENITH, 'release_date': '02 Oct 2026 00:00:00 GMT'},
                                   'trackinfo': TRACKS}, ALBUM)
    for t in TRACKS:
        url = f'{BAND}{t["title_link"]}'
        H.BC_PAGES[url] = H.bc_html({'artist': 'Stellarium', 'album_url': '/album/black-zenith', 'current': {'title': t['title'], 'credits': ''}, 'trackinfo': [t]}, url)
    orig_ws = H.ws_release

    def ws(full=False):
        d = orig_ws(full)
        d['relations'] = [{'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}}]
        for m in d['media']:
            m['format'] = 'Digital Media'
        return d

    H.ws_release = ws
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        pg.click('#dci-open')
        # (nothing to import: no "Import complete")
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Bandcamp read/.test(li.textContent))", 90)
        H.settle(pg, 1500)
        g = pg.evaluate(ROWS)
        read = pg.evaluate("[...document.querySelectorAll('#dci-log li')].map(l => l.textContent).find(t => /Bandcamp read/.test(t)) || ''")
        print('B) Bandcamp „about“:', {k: v for k, v in g.items() if k not in ('Drum Guy', 'Writer W')}, '|', read[9:])
        results.append(not any('Zenith' in k for k in g) and 'Bandcamp read: 0 entries' in read)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


LANGS3257 = {
    'it': 'Chitarra: Anna Aberg\nContrabbasso: Ben Bolt\nBatteria: Clara Crane\nPianoforte: Dora Dahl\nVoce: Emil Eck\nSax contralto: Frida Fink\nRegistrato da Gil Gray\nMixato da Hans Holm\nMasterizzato da Ida Ivers\nProdotto da Jon Jarl\nCopertina di Kim Kroll\nFotografie di Lars Lund\nNote di copertina di Mia Moll\nComposto da Nils Nord\nRegistrato allo Studio Nord, Milano\nPer Pihl – chitarra nei brani 1 e 3\nTutta la musica composta da Rut Rask\ncon Sam Sund',
    'pt': 'Guitarra: Anna Aberg\nContrabaixo: Ben Bolt\nBateria: Clara Crane\nPiano: Dora Dahl\nVoz: Emil Eck\nSaxofone alto: Frida Fink\nGravado por Gil Gray\nMixado por Hans Holm\nMasterizado por Ida Ivers\nProduzido por Jon Jarl\nCapa por Kim Kroll\nFotografia por Lars Lund\nNotas por Mia Moll\nComposto por Nils Nord\nGravado no Estúdio Norte, Lisboa\nPer Pihl – guitarra nas faixas 1 e 3\nTodas as músicas compostas por Rut Rask\ncom Sam Sund',
    'nl': "Gitaar: Anna Aberg\nContrabas: Ben Bolt\nDrums: Clara Crane\nPiano: Dora Dahl\nZang: Emil Eck\nAltsaxofoon: Frida Fink\nOpgenomen door Gil Gray\nGemixt door Hans Holm\nGemasterd door Ida Ivers\nGeproduceerd door Jon Jarl\nHoesontwerp door Kim Kroll\nFoto's door Lars Lund\nHoestekst door Mia Moll\nGecomponeerd door Nils Nord\nOpgenomen in Studio Noord, Amsterdam\nPer Pihl – gitaar op 1 en 3\nAlle muziek gecomponeerd door Rut Rask\nmet Sam Sund",
    'sv': 'Gitarr: Anna Aberg\nKontrabas: Ben Bolt\nTrummor: Clara Crane\nPiano: Dora Dahl\nSång: Emil Eck\nAltsaxofon: Frida Fink\nInspelad av Gil Gray\nMixad av Hans Holm\nMastrad av Ida Ivers\nProducerad av Jon Jarl\nOmslag av Kim Kroll\nFoto av Lars Lund\nKonvoluttext av Mia Moll\nKomponerad av Nils Nord\nInspelad i Studio Norr, Stockholm\nPer Pihl – gitarr på spår 1 och 3\nAll musik komponerad av Rut Rask\nmed Sam Sund',
    'pl': 'Gitara: Anna Aberg\nKontrabas: Ben Bolt\nPerkusja: Clara Crane\nFortepian: Dora Dahl\nWokal: Emil Eck\nSaksofon altowy: Frida Fink\nNagranie: Gil Gray\nMiks: Hans Holm\nMastering: Ida Ivers\nProdukcja: Jon Jarl\nOkładka: Kim Kroll\nZdjęcia: Lars Lund\nTekst: Mia Moll\nMuzyka: Nils Nord\nNagrano w Studio Północ, Warszawa\nPer Pihl – gitara w utworach 1 i 3\nCała muzyka skomponowana przez Rut Rask\nz Sam Sund',
}

NODE3257 = r"""
const off = JSON.parse(process.argv[2]);
global.localStorage = { getItem: (k) => (k === 'dci-rules-off' ? JSON.stringify(off) : null), setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const WORDS = /^(guitar|gitaar|gitarr|gitara|chitarra|guitarra)$/i;
const isRole = (phrase) => { const p = m.parseRoleNotation(phrase)[0]; if (!p || !p.base || /\d/.test(p.base)) return false;
  const r = m.mapRole(p.base, p.mods); return !!(r.rule && r.rule !== 'R096' && !r.fallback) || !!r.translated || WORDS.test(p.base); };
const isCompanyRole = (role) => /recorded at|mixed at|mastered at|recorded in|mixed in|mastered in/i.test(role);
const trackSet = (spec) => { const set = new Set(); for (const part of String(spec).replace(/\b(?:tracks?)\b/gi, '').trim().split(/\s*(?:,|&|\band\b)\s*/)) { if (!part) continue;
  const a = Number(part); if (!a || a > 8) return null; set.add(a - 1); } return set.size ? set : null; };
const parse = (t) => m.SOURCES.text.parse(t, { isRole, isCompanyRole, resolveTracks: trackSet, resolveTitles: () => null, artistNames: [], trackCount: 8 });
const show = (t) => { const r = parse(t); return [...r.credits.map((c) => `${c.who.name}=${c.role && (c.role.base || c.role)}${c.tracks && !c.tracks.all && c.tracks.indexes ? '@' + c.tracks.indexes.map((i) => i + 1).join(',') : ''}`),
  ...r.companies.map((c) => `${c.who.name}=${c.role}`), ...r.ignored.map((x) => 'IGN:' + x.why), ...(r.unrecognized.length ? ['UNREC'] : [])].join(' ; '); };
const out = { parse: {}, live: {}, ded: {} };
for (const t of ['Opgenomen in Studio Noord, Amsterdam', 'Inspelad i Studio Norr, Stockholm', 'Nagrano w Studio Północ, Warszawa', 'Nagrano w Warszawie',
  'Anna Berg – gitara w utworach 1 i 3', 'Anna Berg – gitaar op 1 en 3', 'Alle muziek gecomponeerd door Barry Guy', 'Tutta la musica composta da Barry Guy',
  'All musik komponerad av Barry Guy', 'met Kenny Wheeler en Han Bennink', 'with Kenny Wheeler and Han Bennink', 'Mit Dank an Peter Brötzmann', 'Con Alma', 'Recorded at Studio Nord, Bremen']) out.parse[t] = show(t);
for (const t of ['Live aufgenommen im Jazzclub', 'Grabado en vivo en el Jazzclub', 'Enregistré en public au Jazzclub', 'Registrato dal vivo al Jazzclub', 'Gravado ao vivo no Jazzclub',
  'Live opgenomen in de Jazzclub', 'Inspelad live på Jazzclub', 'Nagrano na żywo w Jazzclub', 'Recorded live at the Jazzclub', 'Recorded at the Jazzclub', 'Live and Let Die'])
  out.live[t] = m.liveNotesSay(t);
for (const t of ['Dedicated to Peter Kowald', 'Dedicado a Peter Kowald', 'Dédié à Peter Kowald', 'Dedicato a Peter Kowald', 'Em memória de Peter Kowald', 'Opgedragen aan Peter Kowald',
  'Tillägnad Peter Kowald', 'Dedykowane pamięci Petera Kowalda']) out.ded[t] = m.findDedications(t).map((x) => x.name).join('|');
console.log(JSON.stringify(out));
"""


def case_langs3257():
    """Credits Importer 3.257.0 (collected items Z-LANGALL, Z-ITPTINST; rules S678 – S685): texts in Italian, Portuguese, Dutch, Swedish and Polish.
    A) In the dashboard, each language a text of its own: six instruments and voices ("Chitarra", "Contrabaixo", "Gitaar", "Trummor", "Saksofon
       altowy"), the roles of the production ("Registrato da", "Gravado por", "Opgenomen door", "Inspelad av", "Nagranie:"), the cover, the photos,
       the liner notes ("Note di copertina", "Notas", "Hoestekst", "Konvoluttext"), the composer; "Recorded at" the studio of a sentence
       ("Opgenomen in Studio Noord, Amsterdam", "Nagrano w Studio Północ, Warszawa"); a guitar on tracks 1 and 3 ("op 1 en 3", "på spår 1 och 3",
       "w utworach 1 i 3"); "All music composed by" and "with" in Italian, Portuguese, Dutch and Swedish. Polish: its sentences ("Cała muzyka
       skomponowana przez Barry'ego Guya", "z Kennym Wheelerem") stay not recognized – their names known nowhere else (3.259.0: "Tekst:" liner notes,
       asked as "Text").
    B) In Node: the places, the tracks, "All music …" and "with …" of the languages ("met A en B" a list of "with" as in English: left out, S657); "Nagrano w Warszawie" (a declined town), "Mit Dank an …" and
       "Con Alma" not read; "live" in eight languages (not "Recorded at …", not "Live and Let Die"); the dedications in Spanish, French, Italian,
       Portuguese, Dutch and Swedish, not the Polish one.
    C) The rules off (S678 – S685): the places of Dutch, Swedish and Polish, the Polish tracks, "All music …", "with …", "live" and the dedications
       of the languages not read."""
    import json
    import subprocess
    import os
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'mb-vibecode-credits-importer.user.js')
    for i, n in ((9801, 'guitar'), (9802, 'double bass'), (9803, 'drums (drum set)'), (9804, 'piano'), (9805, 'alto saxophone'), (9806, 'saxophone')):
        H.attr(i, n, 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    keep = (list(H.RELEASE_AC), H.MAIN)
    H.RELEASE_AC[:] = [(H.uid('dddddddd', 71), 'Robert Rich', 'Robert Rich', '', 'Person')]
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    studio = {'it': 'Studio Nord', 'pt': 'Estúdio Norte', 'nl': 'Studio Noord', 'sv': 'Studio Norr', 'pl': 'Studio Północ'}
    common = [('Anna Aberg', 'instrument', '1,2,3,4', 'guitar'), ('Ben Bolt', 'instrument', '1,2,3,4', 'double bass'), ('Clara Crane', 'instrument', '1,2,3,4', 'drums (drum set)'),
              ('Dora Dahl', 'instrument', '1,2,3,4', 'piano'), ('Emil Eck', 'vocal', '1,2,3,4', ''), ('Frida Fink', 'instrument', '1,2,3,4', 'alto saxophone'),
              ('Gil Gray', 'recording/engineer', '1,2,3,4', ''), ('Hans Holm', 'mix', '1,2,3,4', ''), ('Ida Ivers', 'mastering', '1,2,3,4', ''), ('Jon Jarl', 'producer', '1,2,3,4', ''),
              ('Kim Kroll', 'artwork/design/illustration', '1,2,3,4', ''), ('Lars Lund', 'photography', '1,2,3,4', ''), ('Nils Nord', 'composer/writer', '1,2,3,4', ''),
              ('Per Pihl', 'instrument', '1,3', 'guitar')]
    more = [('Mia Moll', 'liner notes', '1,2,3,4', ''), ('Rut Rask', 'composer/writer', '1,2,3,4', ''), ('Sam Sund', 'composer/writer', '1,2,3,4', '')]
    results = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            for lang, text in LANGS3257.items():
                ctx = H.new_context(b)
                pg, errs = H.open_mb_edit(ctx, companion=False)
                pg.on('dialog', lambda d: d.accept())
                pg.wait_for_selector('#dci-open', timeout=20000)
                H.open_dashboard(pg)
                H.src_menu(pg, 'text-open')
                pg.fill('[data-f=text-src]', text)
                pg.click('[data-act=text-load]')
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
                H.wait_still(pg, "document.body.innerHTML", 8, 400)
                rows = pg.evaluate("window.__S.rows.map(r => [(window.__S.artists.get(r.artistKey) || {}).name, (r.types || []).join('/'), [...r.tracks].sort((a, b) => a - b).map(i => i + 1).join(','), r.primaryText || ''])")
                unrec = pg.evaluate("(window.__S.release || {}).unrecognized || []")
                ctx.close()
                # ((3.259.0, Z-TEKST) the Polish "Tekst:" as "Text": liner notes, asked – Q005)
                want = common + (more if lang != 'pl' else more[:1]) + [(studio[lang], 'recorded at', '1,2,3,4', '')]
                got = {tuple(r) for r in rows}
                miss = [w for w in want if w not in got]
                extra = [r for r in rows if tuple(r) not in want]
                ok = not miss and not extra and not errs and (unrec == [] if lang != 'pl' else (len(unrec) == 1 and unrec[0].startswith('Cała muzyka skomponowana')))
                print('A)', lang, ok, '| fehlt:', miss, '| mehr:', extra, '| nicht erkannt:', unrec, '| Fehler:', errs)
                results.append(ok)
            b.close()
    finally:
        H.RELEASE_AC[:], H.MAIN = keep
    on = json.loads(subprocess.run(['node', '-e', NODE3257, script, '[]'], capture_output=True, text=True, check=True).stdout)
    off = json.loads(subprocess.run(['node', '-e', NODE3257, script, json.dumps(['S678', 'S679', 'S680', 'S681', 'S682', 'S683', 'S684', 'S685'])], capture_output=True, text=True, check=True).stdout)
    for k in on['parse']:
        print('   ', k, '→', on['parse'][k], '| aus:', off['parse'][k])
    P = on['parse']
    ok_b = (P['Opgenomen in Studio Noord, Amsterdam'] == 'Studio Noord=Recorded At' and P['Inspelad i Studio Norr, Stockholm'] == 'Studio Norr=Recorded At'
            and P['Nagrano w Studio Północ, Warszawa'] == 'Studio Północ=Recorded At' and P['Nagrano w Warszawie'] == 'UNREC'
            and P['Anna Berg – gitara w utworach 1 i 3'] == 'Anna Berg=gitara@1,3' and P['Anna Berg – gitaar op 1 en 3'] == 'Anna Berg=gitaar@1,3'
            and all(P[k] == 'Barry Guy=Composed By' for k in ('Alle muziek gecomponeerd door Barry Guy', 'Tutta la musica composta da Barry Guy', 'All musik komponerad av Barry Guy'))
            and P['met Kenny Wheeler en Han Bennink'] == P['with Kenny Wheeler and Han Bennink'] == 'IGN:withOnly'
            and 'Peter Brötzmann=' not in P['Mit Dank an Peter Brötzmann'] and 'Alma' not in P['Con Alma'].replace('UNREC', '')
            and P['Recorded at Studio Nord, Bremen'] == 'Studio Nord=Recorded At'
            and all(v for k, v in on['live'].items() if k not in ('Recorded at the Jazzclub', 'Live and Let Die'))
            and not on['live']['Recorded at the Jazzclub'] and not on['live']['Live and Let Die']
            and all(v == 'Peter Kowald' for k, v in on['ded'].items() if not k.startswith('Dedykowane')) and on['ded']['Dedykowane pamięci Petera Kowalda'] == '')
    print('B) live:', on['live'], '| Widmungen:', on['ded'], ok_b)
    O = off['parse']
    ok_c = (O['Opgenomen in Studio Noord, Amsterdam'] == 'UNREC' and O['Inspelad i Studio Norr, Stockholm'] == 'UNREC' and O['Nagrano w Studio Północ, Warszawa'] == 'UNREC'
            and '@1,3' not in O['Anna Berg – gitara w utworach 1 i 3'] and O['Alle muziek gecomponeerd door Barry Guy'] != 'Barry Guy=Composed By'
            and O['met Kenny Wheeler en Han Bennink'] == 'UNREC' and O['Recorded at Studio Nord, Bremen'] == 'Studio Nord=Recorded At' and on['parse']['Anna Berg – gitaar op 1 en 3'] == O['Anna Berg – gitaar op 1 en 3']
            and [k for k, v in off['live'].items() if v] == ['Recorded live at the Jazzclub']
            and [k for k, v in off['ded'].items() if v] == ['Dedicated to Peter Kowald'])
    print('C) aus: live', [k for k, v in off['live'].items() if v], '| Widmungen', [k for k, v in off['ded'].items() if v], ok_c)
    results += [ok_b, ok_c]
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


POLISH3259 = """Muzyka: Barry Guy
Kontrabas: Barry Guy
Trąbka: Kenny Wheeler
Cała muzyka skomponowana przez Barry'ego Guya
Nagrano w Warszawie, 12 maja 2019
Zmiksowane w Bydgoszczy
Zmasterowane przez Petera Kowalda
Dedykowane pamięci Jana Nieznanego
Tekst: Mia Moll"""
ENGLISH3259 = """Polish jazz from Warsaw
1. Przez pamięci
2. Muzyka nocy
Bass: Barry Guy
Nagrano w Warszawie"""


def case_twoscripts3287():
    """Credits Importer 3.287.0 (collected item F-BILINGUAL; rules S750 – S752): credits in Chinese and English as a Bandcamp page of Taiwan
    writes them (the release has "Song One" … "Song Four").
    A) In the reader (inside the dashboard's page): the label by its Latin half, "、" parts names, a name in its own script with its Latin
       form after it is one name with `latin`; "Drums & Percussion" two roles.
    B) Labels: "Beats Arrangement (Track 4): X" – arrangement on track 4; "Arrangement: COLD DEW (except Track 3, arranged by Y & Z)" –
       COLD DEW on 1, 2, 4, Y and Z on 3; "Recording Studios: 112F Recording Studio、One PeeR Studio" – two places recorded at; "Vocal
       Recording Studio: 慕桑音樂 MoodSun Music Studio" – recorded at MoodSun Music Studio (its other spelling kept); "Mixing & Mastering
       Studio: Sentient Sound Labs" – mixed at and mastered at; "Booklet Photography" (since 3.322.0 photography credited "booklet photography", S894),
       "Cover & Inner Page Illustration".
    C) In the dashboard: the Latin form beside the name; the message "2 names are given in their own script …" with three choices, "its own
       script" chosen; "Latin letters": the bass player's row credited "Tsai Yu-Cheng"; "both, as printed": "蔡瑀晟 Tsai Yu-Cheng"; back: no credit.
    D) S750 – S752 off: the lines not recognized (as until 3.286.0)."""
    import copy
    main0 = H.MAIN
    attrs0 = copy.deepcopy(H.ATTRS)
    linked0 = copy.deepcopy(H.LINKED.get('link_attribute_type'))
    H.attr(9350, 'percussion', 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.MAIN = H.MAIN.replace('  function sourceContext() {', '  window.__dci = { get SOURCES() { return SOURCES; }, ctx: () => sourceContext() };\n  function sourceContext() {', 1)
    READ = """(text) => { const r = window.__dci.SOURCES.text.toRelease({ text }, window.__dci.ctx());
      const tr = (c) => { const t = c.tracks; return !t || t.all ? 'all' : (t.indexes || []).map(i => i + 1).join(','); };
      return { c: r.credits.map(c => [c.who.name, c.role, tr(c), c.latin || '']), co: r.companies.map(c => [c.who.name, c.role, (c.who.altNames || []).join('|')]), un: r.unrecognized.length }; }"""
    TA = '製作人 Album Producer: COLD DEW\n作詞 Lyricist: 林哲安 Lin Che-An\n吉他 Guitar: 吳征峻 Wu Cheng-Chun、林哲安 Lin Che-An\n爵士鼓 Drums & 打擊樂 Percussion: 吳征鴻 Wu Cheng-Hung'
    TB = ('節奏編排 Beats Arrangement (Track 4): 吳征鴻 Wu Cheng-Hung\n編曲 Arrangement: COLD DEW (except Track 3, arranged by 林哲安 Lin Che-An & 吳征峻 Wu Cheng-Chun)\n'
          '錄音室 Recording Studios: 112F Recording Studio、One PeeR Studio\n人聲錄音室 Vocal Recording Studio: 慕桑音樂 MoodSun Music Studio\n'
          '混音、母帶後期處理錄音室 Mixing & Mastering Studio: Sentient Sound Labs\n內頁攝影 Booklet Photography: 朱旻修 Chu Min Hsiu\n封面與內頁繪圖 Cover & Inner Page Illustration: 林哲安 Lin Che-An')
    results = []

    def page(p, off=()):
        H.RULES_OFF = list(off)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        try:
            pg, errs = H.open_mb_edit(ctx, companion=False)
        finally:
            H.RULES_OFF = []
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        return b, pg, errs
    CRED = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      return g ? { latin: (g.querySelector('[data-el=latin]') || { textContent: '' }).textContent.trim(), credits: [...g.querySelectorAll('[data-f=credit]')].map(i => i.value) } : null; }"""
    MSG = """(() => { const m = [...document.querySelectorAll('#dci-overlay .dci-msg')].find(x => x.dataset.msgkey === 'msg.twoScripts');
      return m ? { text: m.textContent.replace(/\\s+/g, ' ').trim().slice(0, 70), btns: [...m.querySelectorAll('[data-act=credit-script]')].map(b => [b.dataset.arg, b.getAttribute('aria-pressed')]) } : null; })()"""
    try:
        H.ENTRIES_VIEW = 'legacy'
        with sync_playwright() as p:
            b, pg, errs = page(p)
            a, bb = pg.evaluate(READ, TA), pg.evaluate(READ, TB)
            print('A)', a)
            results.append(a['c'] == [['COLD DEW', 'Album Producer', 'all', ''], ['林哲安', 'Lyricist', 'all', 'Lin Che-An'], ['吳征峻', 'Guitar', 'all', 'Wu Cheng-Chun'],
                                      ['林哲安', 'Guitar', 'all', 'Lin Che-An'], ['吳征鴻', 'Drums', 'all', 'Wu Cheng-Hung'], ['吳征鴻', 'Percussion', 'all', 'Wu Cheng-Hung']] and not a['un'])
            print('B)', bb)
            results.append(bb['c'] == [['吳征鴻', 'Arrangement', '4', 'Wu Cheng-Hung'], ['COLD DEW', 'Arrangement', '1,2,4', ''], ['林哲安', 'Arrangement', '3', 'Lin Che-An'],
                                       ['吳征峻', 'Arrangement', '3', 'Wu Cheng-Chun'], ['朱旻修', 'Booklet Photography', 'all', 'Chu Min Hsiu'], ['林哲安', 'Cover & Inner Page Illustration', 'all', 'Lin Che-An']]
                           and bb['co'] == [['112F Recording Studio', 'Recorded At', ''], ['One PeeR Studio', 'Recorded At', ''], ['MoodSun Music Studio', 'Recorded At', '慕桑音樂'],
                                            ['Sentient Sound Labs', 'Mixed At', ''], ['Sentient Sound Labs', 'Mastered At', '']] and not bb['un'])
            H.src_menu(pg, 'text-open')
            pg.fill('[data-f=text-src]', '作詞 Lyricist: 林哲安 Lin Che-An\n貝斯 Bass: 蔡瑀晟 Tsai Yu-Cheng')
            pg.click('[data-act=text-load]')
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 60)
            pg.evaluate("document.querySelectorAll('section.dci-group [data-act=row-open]').forEach(b => b.click())")
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            c0, m0 = pg.evaluate(CRED, '蔡瑀晟'), pg.evaluate(MSG)
            got = [c0]
            for arg in ('latin', 'both', 'orig'):
                pg.click(f'#dci-overlay .dci-msg [data-act=credit-script][data-arg={arg}]')
                H.wait_still(pg, "document.body.innerHTML", 10, 200)
                got.append(pg.evaluate(CRED, '蔡瑀晟'))
            m1 = pg.evaluate(MSG)
            print('C)', m0, got, m1, errs)
            results.append(bool(m0) and m0['text'].startswith('2 names are given in their own script and in Latin letters.') and m0['btns'] == [['orig', 'true'], ['latin', 'false'], ['both', 'false']]
                           and got[0] == {'latin': 'Tsai Yu-Cheng', 'credits': ['']} and got[1]['credits'] == ['Tsai Yu-Cheng'] and got[2]['credits'] == ['蔡瑀晟 Tsai Yu-Cheng']
                           and got[3]['credits'] == [''] and m1['btns'][0] == ['orig', 'true'] and not errs)
            b.close()
            b, pg, errs = page(p, ['S750', 'S751', 'S752'])
            o, ob = pg.evaluate(READ, TA), pg.evaluate(READ, TB)
            print('D)', o['c'], o['un'], ob['un'], errs)
            results.append(o['un'] >= 2 and ob['un'] >= 5 and not any(x[3] for x in o['c']) and not errs)
            b.close()
    finally:
        H.MAIN = main0
        H.ATTRS.clear()
        H.ATTRS.update(attrs0)
        H.LINKED['link_attribute_type'] = linked0
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_polish3259():
    """Credits Importer 3.259.0 (collected items Z-PLDECL, Z-TEKST; rules S688 – S690, R100; tables T071, T072): a Polish text.
    A) "Cała muzyka skomponowana przez Barry'ego Guya": Barry Guy composer (a name of the text's lines); "Nagrano w Warszawie, 12 maja 2019":
       recorded in Warszawa (the table); "Zmiksowane w Bydgoszczy": mixed in Bydgoszcz (by the endings – MusicBrainz has one area of that name in
       Poland); "Zmasterowane przez Petera Kowalda": Peter Kowald mastering (MusicBrainz has exactly one artist "Peter Kowald"); "Tekst: Mia Moll":
       liner notes, asked (Q005); "Dedykowane pamięci Jana Nieznanego" not recognized (MusicBrainz has none of its forms).
    B) An English text about a Polish album (its title and its tracks Polish): "Nagrano w Warszawie" stays not recognized – no Polish text.
    C) S690 off: Peter Kowald not looked up (not recognized); S689 off: the towns not read; S688 off: none of the Polish sentences."""
    for i, n in ((9811, 'double bass'), (9812, 'trumpet')):
        H.attr(i, n, 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    keep = (list(H.RELEASE_AC), H.MAIN, dict(H.ARTISTS), list(H.MB_SEARCH.get('area', [])), dict(H.AREA_INFO), H.REL_TITLE, list(H.TITLES))
    g_byd, g_kp, g_war = H.uid('aaaaaaaa', 301), H.uid('aaaaaaaa', 302), H.uid('aaaaaaaa', 303)
    H.ARTISTS.update({9901: (H.uid('dddddddd', 91), 'Barry Guy'), 9902: (H.uid('dddddddd', 92), 'Kenny Wheeler'), 9903: (H.uid('dddddddd', 93), 'Peter Kowald'),
                      9904: (H.uid('dddddddd', 94), 'Mia Moll')})
    H.MB_SEARCH['area'] = [{'id': g_byd, 'name': 'Bydgoszcz', 'aliases': []}, {'id': g_war, 'name': 'Warsaw', 'aliases': [{'name': 'Warszawa'}]}]
    H.AREA_INFO.update({g_byd: {'name': 'Bydgoszcz', 'type': 'City', 'parent': g_kp}, g_kp: {'name': 'Kuyavian-Pomeranian', 'type': 'Subdivision', 'iso2': ['PL-KP']},
                        g_war: {'name': 'Warsaw', 'type': 'City', 'parent': g_kp}})
    H.RELEASE_AC[:] = [(H.uid('dddddddd', 71), 'Robert Rich', 'Robert Rich', '', 'Person')]
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)

    def run(p, text, off=()):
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
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', text)
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 120)
        H.wait_still(pg, "document.body.innerHTML", 8, 400)
        rows = pg.evaluate("window.__S.rows.map(r => [(window.__S.artists.get(r.artistKey) || {}).name, (r.types || []).join('/'), r.typeQ || r.askId || ''])")
        unrec = pg.evaluate("(window.__S.release || {}).unrecognized || []")
        b.close()
        return rows, unrec, errs

    results = []
    has = lambda rows, name, typ: any(r[0] == name and typ in r[1] for r in rows)
    try:
        with sync_playwright() as p:
            rows, unrec, errs = run(p, POLISH3259)
            print('A)', rows, '| nicht erkannt:', unrec, '| Fehler:', errs)
            results.append(has(rows, 'Barry Guy', 'composer') and has(rows, 'Kenny Wheeler', 'instrument') and has(rows, 'Warszawa', 'recorded in')
                           and has(rows, 'Bydgoszcz', 'mixed in') and has(rows, 'Peter Kowald', 'mastering') and has(rows, 'Mia Moll', 'liner notes')
                           and unrec == ['Dedykowane pamięci Jana Nieznanego'] and not errs)
            keep2 = (H.REL_TITLE, list(H.TITLES))
            H.REL_TITLE, H.TITLES[:] = 'Muzyka dla ciszy', ['Przez pamięci', 'Muzyka nocy', 'Wszystkie utwory', 'Gościnnie']
            try:
                rows, unrec, errs = run(p, ENGLISH3259)
            finally:
                H.REL_TITLE, H.TITLES[:] = keep2[0], keep2[1]
            print('B)', rows, '| nicht erkannt:', unrec)
            results.append('Nagrano w Warszawie' in unrec and not any(r[0] == 'Warszawa' for r in rows) and not errs)
            r90, u90, e90 = run(p, POLISH3259, off=('S690',))
            r89, u89, e89 = run(p, POLISH3259, off=('S689',))
            r88, u88, e88 = run(p, POLISH3259, off=('S688',))
            print('C) S690 aus:', u90, '| S689 aus:', u89, '| S688 aus:', u88)
            results.append('Zmasterowane przez Petera Kowalda' in u90 and not has(r90, 'Peter Kowald', 'mastering') and has(r90, 'Barry Guy', 'composer')
                           and 'Zmiksowane w Bydgoszczy' in u89 and any(x.startswith('Nagrano w Warszawie') for x in u89) and has(r89, 'Peter Kowald', 'mastering')
                           and any(x.startswith('Cała muzyka') for x in u88) and 'Zmasterowane przez Petera Kowalda' in u88 and not (e90 or e89 or e88))
    finally:
        H.RELEASE_AC[:], H.MAIN = keep[0], keep[1]
        H.ARTISTS.clear(); H.ARTISTS.update(keep[2])
        H.MB_SEARCH['area'] = keep[3]
        H.AREA_INFO.clear(); H.AREA_INFO.update(keep[4])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


NODE3349 = r"""
const off = JSON.parse(process.argv[2]);
global.localStorage = { getItem: (k) => (k === 'dci-rules-off' ? JSON.stringify(off) : null), setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const isRole = (phrase) => { const p = m.parseRoleNotation(phrase)[0]; if (!p || !p.base || /\d/.test(p.base)) return false;
  const r = m.mapRole(p.base, p.mods); return !!(r.rule && r.rule !== 'R096' && !r.fallback) || !!r.translated; };
const isCompanyRole = (role) => /recorded at|mixed at|mastered at/i.test(role);
const parse = (t) => m.SOURCES.text.parse(t, { isRole, isCompanyRole, resolveTracks: () => null, resolveTitles: () => null, artistNames: [], trackCount: 8 });
const role = (c) => { const p = m.parseRoles(c.role)[0]; const r = p ? m.mapRole(p.base, p.mods) : {}; return [c.who.name, (r.types || []).join('+'), r.credit || '', (c.details || []).join('+')].join(' | '); };
const out = {};
for (const t of JSON.parse(process.argv[3])) { const r = parse(t); out[t] = [...r.credits.map(role), ...(r.unrecognized.length ? ['UNREC'] : [])]; }
console.log(JSON.stringify(out));
"""


def case_textreader3349():
    """Credits Importer 3.349.0 (collected items F-CONCERTROLE, F-VIDEOREC, F-LANGVERSION, decided 2026-12-18; rules R026, R110, S943 extended) – in Node,
    a text (own test data, as the booklet of "Via Augusta" writes it):
    A) "Concert production: Ann Lee", "Concert producer: …", "Concert produced by …" and in German, Spanish, French, Italian ("Konzertproduktion",
       "Producción del concierto", "Production du concert", "Produzione del concerto"): producer credited "concert production" (until 3.348.0 not
       recognized). Neighbour: "Production: Ann Lee" – producer, no role credit.
    B) "Video recording: Luca Arvel", "Video recording by …" and "Videoaufnahme", "Grabación de vídeo", "Enregistrement vidéo", "Registrazione video":
       miscellaneous support credited with the task (until 3.348.0 not recognized). Neighbour: "Video by: Ann Lee" – video director (R076).
    C) Right below "Liner notes: Bea Moll": "English version: Tom Field", "Deutsche Fassung: Ida Kern", "Versión en inglés: Lo Pez" – liner notes with the
       language as their detail (no role credit, S943; until 3.348.0 not recognized); "Translation: Uma Rossi" – a translation as before (R004).
       Neighbour: "English version: Tom Field" without the line of the liner notes – not recognized.
    D) S943 off: "English version:" below the liner notes not recognized, as until 3.348.0."""
    import json
    import subprocess
    A = ['Concert production: Ann Lee', 'Concert producer: Ann Lee', 'Concert produced by Ann Lee', 'Konzertproduktion: Ann Lee', 'Producción del concierto: Ann Lee',
         'Production du concert : Ann Lee', 'Produzione del concerto: Ann Lee', 'Production: Ann Lee']
    B = ['Video recording: Luca Arvel', 'Video recording by Luca Arvel', 'Videoaufnahme: Luca Arvel', 'Grabación de vídeo: Luca Arvel',
         'Enregistrement vidéo : Luca Arvel', 'Registrazione video: Luca Arvel', 'Video by: Ann Lee']
    C = ['Liner notes: Bea Moll\nEnglish version: Tom Field\nDeutsche Fassung: Ida Kern\nVersión en inglés: Lo Pez\nTranslation: Uma Rossi', 'English version: Tom Field']
    run = lambda off, texts: json.loads(subprocess.run(['node', '-e', NODE3349, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(off), json.dumps(texts)],  # noqa: E731
                                                     capture_output=True, text=True).stdout or 'null')
    on = run([], A + B + C)
    off = run(['S943'], C[:1])
    if on is None or off is None:
        print('Ergebnis: FEHLER (Node)')
        return False
    for t in A + B + C:
        print('  ', t.replace('\n', ' / '), '→', on[t])
    results = [all(on[t] == ['Ann Lee | producer | concert production | '] for t in A[:-1]) and on[A[-1]] == ['Ann Lee | producer |  | ']]
    print('A)', results[-1])
    vid = [on[t] for t in B[:-1]]
    results.append(all(len(v) == 1 and v[0].startswith('Luca Arvel | misc | ') and v[0].split(' | ')[2] for v in vid) and on[B[-1]] == ['Ann Lee | video director |  | '])
    print('B)', results[-1])
    results.append(on[C[0]] == ['Bea Moll | liner notes |  | ', 'Tom Field | liner notes |  | English version', 'Ida Kern | liner notes |  | Deutsche Fassung',
                                'Lo Pez | liner notes |  | Versión en inglés', 'Uma Rossi | translator |  | '] and on[C[1]] == ['UNREC'])
    print('C)', results[-1])
    print('D) aus:', off)
    results.append(off[C[0]] == ['Bea Moll | liner notes |  | ', 'Uma Rossi | translator |  | ', 'UNREC'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


NODE3350 = r"""
const off = JSON.parse(process.argv[2]);
global.localStorage = { getItem: (k) => (k === 'dci-rules-off' ? JSON.stringify(off) : null), setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const isRole = (phrase) => { const p = m.parseRoleNotation(phrase)[0]; if (!p || !p.base || /\d/.test(p.base)) return false;
  const r = m.mapRole(p.base, p.mods); return !!(r.rule && r.rule !== 'R096' && !r.fallback) || !!r.translated; };
const isCompanyRole = (role) => /recorded at|mixed at|mastered at/i.test(role);
const TITLES = ['Corre', 'Luz', 'Agua', 'Vento', 'Fogo', 'Antonio', 'Terra', 'Mar'];
const resolveTitles = (ts) => { const idx = new Set(); const un = []; ts.forEach((t) => { const k = TITLES.findIndex((x) => x.toLowerCase() === String(t).toLowerCase()); if (k >= 0) idx.add(k); else un.push(t); }); return { indexes: idx, unresolved: un }; };
const parse = (t) => m.SOURCES.text.parse(t, { isRole, isCompanyRole, resolveTracks: () => null, resolveTitles, artistNames: [], trackCount: 8 });
const out = {};
for (const t of JSON.parse(process.argv[3])) {
  const r = parse(t);
  out[t] = { c: r.credits.map((c) => { const p = m.parseRoles(c.role)[0]; const mr = p ? m.mapRole(p.base, p.mods) : {}; return [c.who.name, (mr.types || []).join('+'), c.tracks && !c.tracks.all ? (c.tracks.indexes || []).map((k) => k + 1).join(',') : 'all'].join(' | '); }),
    co: (r.companies || []).map((c) => `${c.who.name} | ${c.role}`), u: r.unrecognized, i: (r.ignored || []).map((x) => `${x.text} | ${x.why}`) };
}
console.log(JSON.stringify(out));
"""


def case_textreader3350():
    """Credits Importer 3.350.0 (collected items F-ROLELISTNAME, F-NAMEPERIOD, F-COMPOSEDSENT, F-HEADINGWORDS, F-PRESSTEXT, decided 2026-12-19; extensions
    of S437, T029, T036 with S872, S269 and S462, S072) – in Node, the lines of a text (own test data, as a Bandcamp page writes them; 8 tracks, track 6
    "Antonio"):
    A) "Recording, Mixing & Mastering Tom Field", "Mixing & Mastering Tom Field", "Aufnahme, Mix & Mastering Tom Field", "Grabación, mezcla y
       masterización Ana Ruiz Gil": each role the name's (until 3.349.0 an entry "Mastering Tom Field" with one role, or not recognized). Neighbours:
       "Mastering Tom Field" – one role; "Recording, Mixing & Mastering by Tom Field" – as before; "Mixed & Mastered at Casa Verda" – a place.
    B) "Graphic Design by Ida Kern. Uma Rossi" and "Design: Ida Kern. Uma Rossi" – two names (until 3.349.0 the second lost, or one name "Ida Kern. Uma
       Rossi"), "… Uma Rossi and Bea Moll." – three. Neighbours: "Graphic Design by J. Smith" – one name; "Photos by Ida Kern. Thanks to Bea Moll." –
       thanks; "Design by Ida Kern. Berlin." – Ida Kern alone.
    C) "Track 6 (Antonio) is a composition by Ann Lee." with "All other music by Bea Moll and Tom Field." – Ann Lee composer of track 6, Bea Moll and Tom
       Field of the others (until 3.349.0 not recognized); the same in German, Spanish, French, Italian, Portuguese; "Tracks 2 and 4 were written by Ann
       Lee." – writer of 2 and 4; the order the other way round; "Track 2 (Antonio) …" – the title decides: track 6. Neighbour: "All other music by Bea
       Moll." alone – all tracks.
    D) "Artist" above a lineup, "Produktion:", "Producción", "Produzione:" above credits – headings (until 3.349.0 not recognized). Neighbours:
       "Production: Ann Lee", "Produktion: Ann Lee" – a credit.
    E) "Press Text by Tim Holt", "Pressetext: Tim Holt", "Texto de prensa de Tim Holt", "Texte de presse : Tim Holt", "Comunicato stampa di Tim Holt" –
       left out, "a press text" (until 3.349.0 not recognized). Neighbour: "Liner notes by Tim Holt" – liner notes.
    F) The rules off (S437, S872, S269, S462, S072): as until 3.349.0."""
    import json
    import subprocess
    A = ['Recording, Mixing & Mastering Tom Field', 'Mixing & Mastering Tom Field', 'Aufnahme, Mix & Mastering Tom Field', 'Grabación, mezcla y masterización Ana Ruiz Gil']
    An = ['Mastering Tom Field', 'Recording, Mixing & Mastering by Tom Field', 'Mixed & Mastered at Casa Verda']
    B = ['Graphic Design by Ida Kern. Uma Rossi', 'Design: Ida Kern. Uma Rossi', 'Graphic Design by Ida Kern. Uma Rossi and Bea Moll.']
    Bn = ['Graphic Design by J. Smith', 'Photos by Ida Kern. Thanks to Bea Moll.', 'Design by Ida Kern. Berlin.']
    C = ['Track 6 (Antonio) is a composition by Ann Lee.\nAll other music by Bea Moll and Tom Field.',
         'Der Track 6 ist eine Komposition von Ann Lee.\nAlle anderen Stücke von Bea Moll und Tom Field.',
         'El tema 6 es una composición de Ann Lee.\nToda la demás música de Bea Moll y Tom Field.',
         'Le morceau 6 est une composition de Ann Lee.\nToutes les autres musiques de Bea Moll et Tom Field.',
         'Il brano 6 è una composizione di Ann Lee.\nTutta l\'altra musica di Bea Moll e Tom Field.',
         'A faixa 6 é uma composição de Ann Lee.\nTodas as outras músicas de Bea Moll e Tom Field.',
         'All other music by Bea Moll and Tom Field. Track 2 (Antonio) is a composition by Ann Lee.']
    Cw = 'Tracks 2 and 4 were written by Ann Lee.'
    Cn = 'All other music by Bea Moll.'
    D = ['Artist\nAnn Lee - piano', 'Produktion:\nMixed by Ann Lee', 'Producción\nMixed by Ann Lee', 'Produzione:\nMixed by Ann Lee']
    Dn = ['Production: Ann Lee', 'Produktion: Ann Lee']
    E = ['Press Text by Tim Holt', 'Pressetext: Tim Holt', 'Texto de prensa de Tim Holt', 'Texte de presse : Tim Holt', 'Comunicato stampa di Tim Holt']
    En = 'Liner notes by Tim Holt'
    run = lambda off, texts: json.loads(subprocess.run(['node', '-e', NODE3350, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(off), json.dumps(texts)],  # noqa: E731
                                                     capture_output=True, text=True).stdout or 'null')
    on = run([], A + An + B + Bn + C + [Cw, Cn] + D + Dn + E + [En])
    off = run(['S437', 'S872', 'S269', 'S462', 'S072'], [A[0], C[0], D[0], D[1], E[0]])
    if on is None or off is None:
        print('Ergebnis: FEHLER (Node)')
        return False
    for t, v in on.items():
        print('  ', t.replace('\n', ' / '), '→', v['c'], v['co'], v['u'], v['i'])
    rec3 = lambda n: ['%s | recording+engineer | all' % n, '%s | mix | all' % n, '%s | mastering | all' % n]  # noqa: E731
    results = [on[A[0]]['c'] == rec3('Tom Field') and on[A[1]]['c'] == ['Tom Field | mix | all', 'Tom Field | mastering | all']
               and on[A[2]]['c'] == rec3('Tom Field') and on[A[3]]['c'] == rec3('Ana Ruiz Gil') and not any(on[t]['u'] for t in A)
               and on[An[0]]['c'] == ['Tom Field | mastering | all'] and on[An[1]]['c'] == rec3('Tom Field')
               and on[An[2]]['co'] == ['Casa Verda | Mixed At', 'Casa Verda | Mastered At'] and not on[An[2]]['c']]
    print('A)', results[-1])
    names = lambda t: [x.split(' | ')[0] for x in on[t]['c']]  # noqa: E731
    results.append(names(B[0]) == ['Ida Kern', 'Uma Rossi'] and names(B[1]) == ['Ida Kern', 'Uma Rossi'] and names(B[2]) == ['Ida Kern', 'Uma Rossi', 'Bea Moll']
                   and names(Bn[0]) == ['J. Smith'] and names(Bn[1]) == ['Ida Kern'] and any('thanks' in x for x in on[Bn[1]]['i']) and names(Bn[2]) == ['Ida Kern'])
    print('B)', results[-1])
    other = '1,2,3,4,5,7,8'
    want = ['Ann Lee | composer | 6', f'Bea Moll | composer | {other}', f'Tom Field | composer | {other}']
    # (the types of a writing credit: the first one the role's – composer of "composition", writer of "written")
    nt = lambda xs: sorted(x.replace('composer+writer', 'composer').replace('writer+composer', 'writer') for x in xs)  # noqa: E731
    c_ok = all(nt(on[t]['c']) == want and not on[t]['u'] for t in C)
    results.append(c_ok and nt(on[Cw]['c']) == ['Ann Lee | writer | 2,4'] and nt(on[Cn]['c']) == ['Bea Moll | composer | all'])
    print('C)', results[-1], [on[t]['c'] for t in C[:1]], on[Cw]['c'], on[Cn]['c'])
    results.append(all(any(x.endswith('| heading') for x in on[t]['i']) and not any(u in ('Artist', 'Produktion:', 'Producción', 'Produzione:') for u in on[t]['u']) for t in D)
                   and all(on[t]['c'] == ['Ann Lee | producer | all'] for t in Dn))
    print('D)', results[-1], [on[t]['c'] for t in Dn])
    results.append(all(on[t]['i'] == [f'{t} | pressText'] and not on[t]['u'] and not on[t]['c'] for t in E) and on[En]['c'] == ['Tim Holt | liner notes | all'])
    print('E)', results[-1])
    print('F) aus:', {t.replace('\n', ' / '): (v['c'], v['u']) for t, v in off.items()})
    results.append(A[0] in off[A[0]]['u'] and not off[A[0]]['c'] and off[C[0]]['c'] == [] and C[0].split('\n')[0] in off[C[0]]['u']
                   and 'Artist' in off[D[0]]['u'] and 'Produktion:' in off[D[1]]['u'] and off[E[0]]['u'] == [E[0]])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


# [3.366.0] texts read with the titles of the release: [{t: text, rt: release title, tt: track titles, an: the release's artists}] → credits, companies, not recognized, left out
NODE3366 = r"""
const off = JSON.parse(process.argv[3] || '[]');
global.localStorage = { getItem: (k) => (k === 'dci-rules-off' ? JSON.stringify(off) : null), setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const find = (o) => { if (!o || typeof o !== 'object') return null; if (o.TEXT_COMPANY_RE) return o.TEXT_COMPANY_RE.$re; for (const v of Object.values(o)) { const x = find(v); if (x) return x; } return null; };
const TC = new RegExp(find(JSON.parse(require('fs').readFileSync(process.argv[1].replace('importer.user.js', 'importer-mapping.json'), 'utf8'))));
// (instruments known by their last word too, as on MusicBrainz: "Otto Lind - synthesizer")
const INST=/^(?:piano|bass|guitar|drums|vocals|saxophone|violin|synth|synthesizer|keys|percussion|cello|viola|trumpet|organ|flute|trombone|clarinet|electronics)$/i;
const isRole = (phrase) => { const p = m.parseRoleNotation(phrase)[0]; if (!p || !p.base || /\d/.test(p.base)) return false;
  const r = m.mapRole(p.base, p.mods); return !!(r.rule && r.rule !== 'R096' && !r.fallback) || !!r.translated || INST.test(p.base) || (INST.test(String(p.base).trim().split(/\s+/).pop()) && !/^\p{Lu}\S*(?:\s+\p{Lu}\S*)+$/u.test(String(p.base).trim())); };
const isCompanyRole = (role) => TC.test(String(role).toLowerCase().replace(/[()]/g, '').trim()) && !!m.mapCompanyRole(role).rule;
const nk = (s) => String(s).normalize('NFKD').replace(/[^\p{L}\p{N}]+/gu, ' ').trim().toLowerCase();
const T=(c)=>c.tracks&&c.tracks.indexes?'('+[...c.tracks.indexes].map(i=>i+1).join(',')+')':(c.tracks&&c.tracks.set?'(set '+[...c.tracks.set].map(i=>i+1)+')':'');
console.log(JSON.stringify(JSON.parse(process.argv[2]).map(({t, rt, tt, an, towns}) => { try {
  const n = tt.length;
  const trackSet = (spec) => { const x = String(spec).split(/\s*(?:,|&|\band\b)\s*/).map(Number); return x.every((k) => k >= 1 && k <= n) ? new Set(x.map((k) => k - 1)) : null; };
  const resolveTitles = (titles) => { const s = new Set(); const un = []; for (const x of titles) { const i = tt.findIndex((y) => nk(y) === nk(x)); if (i >= 0) s.add(i); else un.push(x); } return { indexes: s, unresolved: un, spec: titles.join(', ') }; };
  const r = m.SOURCES.text.parse(t, { isRole, isCompanyRole, resolveTracks: trackSet, resolveTitles, trackCount: n, artistNames: an || ['Test Band'], titleNames: [rt, ...tt], trackTitles: tt, releaseTitle: rt, ...(towns ? { townKnown: new Function('x', `return ${towns};`) } : {}) });
  return { f: [...new Set(r.credits.filter((c) => c.affil).map((c) => `${c.who.name}|${c.affil}`))], c: r.credits.map((c)=>`${c.who.name}|${String(c.role).toLowerCase().replace(/ by$/,'')}${T(c)}${c.roleCredit?' rc='+c.roleCredit:''}`), k: r.companies.map((c)=>`${c.who.name}${c.who.area?' ('+c.who.area+')':''}|${c.role}${T(c)}${c.personCo?'|held':''}`), u: r.unrecognized.map(String), i: r.ignored.map((x)=>`${x.why}:${String(x.text||'').slice(0,90)}`) };
} catch (e) { return { err: String(e && e.stack).slice(0,400) }; } })));
"""


def read3366(cases, off=()):
    import json
    import subprocess
    o = subprocess.run(['node', '-e', NODE3366, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(cases), json.dumps(list(off))], capture_output=True, text=True)
    if o.returncode:
        print(o.stderr[-800:])
        return None
    return json.loads(o.stdout)


def case_subject3366():
    """Credits Importer 3.366.0 (F-SUBJECTWRITTEN, reported 2026-12-31; rules S121, S270, S365 extended) – in Node, sentences that say what was written (own test data; tracks "Alpha
    Road", "Rapture", "Gamma Hill", "Delta"):
    A) The release's title: "Rapture was written by Ann Lee" (a release of one track of that name), with "is", in capitals, "written, recorded and mixed", without "was" – until 3.365.0 not
       recognized with "written" alone.
    B) "The album was …", "All songs were …" in nine languages, German and Dutch with the verb at the end too: the writer (or the engineer) of the release.
    C) A track's title: that track; several joined; "… and recorded by Bob Doe": of that track as well; each title with its own writer; the release's title beside such a sentence: its track.
    D) "The lyrics were written by", "Text wurde von … geschrieben": lyrics; "The music was composed by": music; "Sung by": vocals; "written by X for Y": the dedication left out.
    E) Except: "All songs were written and performed by Ann Lee, except “Rapture” by Bob Doe".
    F) Neighbours, not recognized as before: "It was written by" after another sentence, "This song was" on a release of several tracks, no name after "by", a declined Polish name;
       as before: names with their instruments, "All songs written by", "recorded at".
    G) The rules off (S121, S270, S365): as until 3.365.0."""
    one = dict(rt='Rapture', tt=['Rapture'])
    many = dict(rt='Night Songs', tt=['Alpha Road', 'Rapture', 'Gamma Hill', 'Delta'])
    self_ = dict(rt='Rapture', tt=['Alpha Road', 'Rapture', 'Gamma Hill'])
    W, R, C = ['Ann Lee|written'], ['Ann Lee|recorded'], ['Ann Lee|composed']
    two = lambda a, b, t='': [f'Ann Lee|{a}{t}', f'Ann Lee|{b}{t}']  # noqa: E731
    A = [(one, x, W) for x in ('Rapture was written by Ann Lee', 'Rapture is written by Ann Lee', 'Rapture written by Ann Lee', 'Rapture was originally written by Ann Lee')]
    A += [(one, 'RAPTURE WAS WRITTEN BY ANN LEE', ['ANN LEE|written']), (one, 'Rapture was written, recorded and mixed by Ann Lee', W + R + ['Ann Lee|mixed']), (one, 'Rapture was performed by Ann Lee', ['Ann Lee|performed'])]
    B = [(many, x, w) for x, w in (
        ('The album was written by Ann Lee', W), ('All songs were written by Ann Lee', W), ('These tracks were written and arranged by Ann Lee', two('written', 'arranged')), ('Everything on this album was written by Ann Lee', W),
        ('Das Album wurde von Ann Lee geschrieben', W), ('Alle Stücke wurden 2020 von Ann Lee komponiert', C), ('Das Album wurde von Ann Lee aufgenommen und gemischt', two('recorded', 'mixed')), ('Alle Songs geschrieben von Ann Lee', W),
        ('El disco fue escrito por Ann Lee', W), ('Todas las canciones fueron escritas por Ann Lee', W), ('Todas las canciones escritas por Ann Lee', W), ('El álbum fue grabado y mezclado por Ann Lee', two('recorded', 'mixed')),
        ('L’album a été écrit par Ann Lee', W), ("L'album a été enregistré par Ann Lee", R), ('Tous les morceaux ont été composés par Ann Lee', C), ("L'album è stato scritto da Ann Lee", W), ('Tutti i brani sono stati registrati da Ann Lee', R),
        ('O disco foi gravado por Ann Lee', R), ('Todas as músicas foram escritas por Ann Lee', W), ('Het album werd geschreven door Ann Lee', W), ('Het album werd door Ann Lee opgenomen', R), ('Albumet är skrivet av Ann Lee', W), ('Skrivet av Ann Lee', W),
        ('Albumet blev skrevet af Ann Lee', W), ('Alle låter er skrevet av Ann Lee', W))]
    Cc = [(many, 'Rapture was written by Ann Lee', ['Ann Lee|written(2)']), (many, '“Rapture” was performed by Ann Lee', ['Ann Lee|performed(2)']), (many, 'Alpha Road, Rapture and Delta were composed by Ann Lee', ['Ann Lee|composed(1,2,4)']),
          (many, 'Rapture was written by Ann Lee and recorded by Bob Doe', ['Ann Lee|written(2)', 'Bob Doe|recorded(2)']), (many, 'Alpha Road was written by Ann Lee, Rapture by Bob Doe', ['Ann Lee|written(1)', 'Bob Doe|written(2)']),
          (many, 'Rapture was sung by Ann Lee', ['Ann Lee|vocals(2)']), (self_, 'Rapture was written by Ann Lee', W), (self_, 'Rapture was written by Ann Lee\nAlpha Road was written by Bob Doe', ['Ann Lee|written(2)', 'Bob Doe|written(1)'])]
    D = [(many, 'The lyrics were written by Ann Lee', ['Ann Lee|lyrics']), (many, 'Text wurde von Ann Lee geschrieben', ['Ann Lee|lyrics']), (many, 'The music was composed by Ann Lee', ['Ann Lee|music']), (many, 'Sung by Ann Lee', ['Ann Lee|vocals']),
         (many, 'Gesungen von Ann Lee', ['Ann Lee|vocals']), (many, 'The album was written by Ann Lee for Bob Doe', W)]
    E = [(many, 'All songs were written and performed by Ann Lee, except “Rapture” by Bob Doe', ['Ann Lee|written(1,3,4)', 'Bob Doe|written(2)', 'Ann Lee|performed(1,3,4)', 'Bob Doe|performed(2)'])]
    F = [(many, x, []) for x in ('The third song is an old tune. It was written by Bob Dolan in 1962.', 'This song was written by Bob Dolan', 'The album was written by hand', 'The album was written by my father and me', 'Zmasterowane przez Petera Kowalda')]
    F2 = [(many, 'The album was performed by Ann Lee (guitar) and Bob Doe (drums)', ['Ann Lee|guitar', 'Bob Doe|drums']), (many, 'All songs written by Ann Lee', ['Ann Lee|all songs written'])]
    groups = [A, B, Cc, D, E, F, F2]
    cases = [dict(c, t=t) for g in groups for c, t, _ in g]
    got = read3366(cases)
    off = read3366([dict(one, t='Rapture was written by Ann Lee'), dict(many, t='The album was written by Ann Lee'), dict(many, t='Rapture was written by Ann Lee')], ['S121', 'S270', 'S365'])
    if got is None or off is None:
        print('Ergebnis: FEHLER (Node)')
        return False
    results = []
    k = 0
    for g, name in zip(groups, 'ABCDEFf'):
        ok = True
        for _, t, want in g:
            c, u = got[k].get('c'), got[k].get('u')
            good = c == want and bool(u) == (name == 'F')
            if not good:
                print('  ', name, repr(t), '→', c, u, 'statt', want)
            ok = ok and good
            k += 1
        results.append(ok)
        print(f'{name})', ok, len(g))
    ded = got[cases.index(dict(many, t='The album was written by Ann Lee for Bob Doe'))]['i']
    results.append(any(x.startswith('dedication:') for x in ded))
    results.append(all(not x['c'] and x['u'] for x in off))
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_lineupdash3366():
    """Credits Importer 3.366.0 (F-LINEUPDASH, F-HANDLE, found 2026-12-31; rules S627, S058, S765) – in Node, with instruments known by their last word as on MusicBrainz:
    A) "Dead Harbour:" above "Otto Lind - synthesizer" / "Rena Falk - drums and vocals" (also with "–", without a dash, below another band's name, without the colon): the members with what they
       play, the band's name a heading – until 3.365.0 the band got the role "otto lind - synthesizer" and the members were lost.
    B) Neighbours: a name above its own instruments ("Ann Lee:" / "bass drum" / "synthesizer", "Bob Doe" / "Piano on 1, 2") – that person's, a model of an instrument too.
    C) An account behind a name – "Celia Krone / @celia_krone", "|", "–", only a space where it looks like the name, before "at", in a list: no name of its own (until 3.365.0 a second entry, or not
       recognized). Neighbours: "Mixed by Ann Lee @studionord" (perhaps a place) stays not recognized, "Ann Lee @ Studio Nord" is the place.
    D) The rules off (S765): as until 3.365.0."""
    rel = dict(rt='Rapture', tt=['Rapture', 'Beta Two'], an=['Dead Harbour'])
    M = ['Otto Lind|synthesizer', 'Rena Falk|drums', 'Rena Falk|vocals']
    A = [('Dead Harbour:\nOtto Lind - synthesizer\nRena Falk - drums and vocals', M), ('Dead Harbour:\nOtto Lind – synthesizer\nRena Falk – drums and vocals', M), ('Sad Quartet:\nOtto Lind - synthesizer\nRena Falk - drums and vocals', M),
         ('Dead Harbour\nOtto Lind - synthesizer\nRena Falk - drums and vocals', M), ('Dead Harbour:\nOtto Lind synthesizer\nRena Falk drums', M[:2])]
    B = [('Ann Lee:\nbass drum\nsynthesizer', ['Ann Lee|bass drum', 'Ann Lee|synthesizer']), ('Bob Doe\nPiano on 1, 2\nBass on 1', ['Bob Doe|piano(1,2)', 'Bob Doe|bass(1)'])]
    art = ['Celia Krone|cover art']
    Cc = [(f'Cover art by Celia Krone{x}', art) for x in (' / @celia_krone', ' | @celia_krone', ' – @celia_krone', ' - @celia_krone', ' @celiakrone', ' (@celia_krone)')]
    Cc += [('Design by Ann Lee / @ann_lee, Bob Doe / @bob.doe', ['Ann Lee|design', 'Bob Doe|design']), ('Mixed by Ann Lee @ Studio Nord', ['Ann Lee|mixed'])]
    got = read3366([dict(rel, t=t) for t, _ in A + B + Cc] + [dict(rel, t='Mixed by Ann Lee @studionord')])
    off = read3366([dict(rel, t='Cover art by Celia Krone / @celia_krone')], ['S765'])
    if got is None or off is None:
        print('Ergebnis: FEHLER (Node)')
        return False
    ok = []
    for (t, want), r in zip(A + B + Cc, got):
        good = r['c'] == want and not r['u'] and not any('@' in x for x in r['k'])
        if not good:
            print('  ', repr(t), '→', r, 'statt', want)
        ok.append(good)
    head = [any(x.startswith('groupHeading:') for x in got[i]['i']) for i in (0, 1, 2, 4)]
    results = [all(ok[:len(A)]) and all(head), all(ok[len(A):len(A) + len(B)]), all(ok[len(A) + len(B):]) and bool(got[-1]['u']) and not got[-1]['c'], any('@' in x for x in off[0]['k'])]
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results, head)
    return all(results)


def case_brackettown3367():
    """Credits Importer 3.367.0 (F-BRACKETONE, decided 2026-12-31; rules S262, S849, S127) – in Node, one name in brackets after a person; MusicBrainz has the towns Leeds and Hamburg:
    A) "Mixed by Ann Lee (Waterflower)", "Mixing: …", "Mixed: …", "Ann Lee (Waterflower) - mixing", "Gemischt von …": each the name with its bracket, asked at the entry (its place "mixed at", S262) –
       until 3.366.0 a town "mixed in Waterflower" after "by", the bracket lost after "Mixed:".
    B) "(Leeds)" in every form: the town of the work ("mixed in"), nothing asked – until 3.366.0 a place "mixed at Leeds" after a colon; two people, each with its own.
    C) Neighbours, matched otherwise as before: a studio by its words, a country, a role, tracks, a society; a player's town is where the person is from.
    D) Without what MusicBrainz knows (an older caller): as until 3.366.0."""
    towns = r"/^(?:leeds|hamburg)$/i.test(x)"
    run = lambda texts, known=True: read3366([dict(rt='Night Songs', tt=['Alpha Road', 'Rapture'], t=t, **({'towns': towns} if known else {})) for t in texts])  # noqa: E731
    asked = ['Mixed by Ann Lee (Waterflower)', 'Mixing: Ann Lee (Waterflower)', 'Mixed: Ann Lee (Waterflower)', 'Mixing Ann Lee (Waterflower)', 'Ann Lee (Waterflower) - mixing', 'Gemischt von Ann Lee (Waterflower)', 'Mezclado por Ann Lee (Waterflower)']
    town = [t.replace('Waterflower', 'Leeds') for t in asked]
    other = {'Mixed by Ann Lee (Studio Nord)': ['Studio Nord|Mixed At'], 'Mixed: Ann Lee (Studio Nord)': ['Studio Nord|Mixed At'], 'Mixed by Ann Lee (Germany)': [], 'Mixed by Ann Lee (guitar)': [], 'Written by Ann Lee (GEMA)': ['GEMA|Rights Society'],
             'Guitar: Ann Lee (Leeds)': [], 'Mixed by Ann Lee (Leeds) and Bob Doe (Waterflower)': ['Leeds|Mixed In', 'Waterflower|Mixed At'], 'Mastering: Ann Lee (Leeds), Bob Doe (Hamburg)': ['Leeds|Mastered In', 'Hamburg|Mastered In']}
    a, b, c = run(asked), run(town), run(list(other))
    d = run(['Mixed by Ann Lee (Waterflower)', 'Mixing: Ann Lee (Waterflower)'], False)
    if None in (a, b, c, d):
        print('Ergebnis: FEHLER (Node)')
        return False
    for t, x in list(zip(asked, a)) + list(zip(town, b)) + list(zip(other, c)):
        print('  ', t, '→', x['c'], x['k'], x['u'], x['i'], x['f'])
    results = [all(x['k'] == ['Waterflower|Mixed At'] and x['f'] == ['Ann Lee|Waterflower'] and not x['u'] for x in a),
               all(x['k'] == ['Leeds|Mixed In'] and not x['f'] and not x['u'] and len(x['c']) == 1 for x in b),
               all(x['k'] == w and not x['u'] for x, w in zip(c, other.values())) and any('origin:Leeds' in y for y in c[5]['i']),
               d[0]['k'] == ['Waterflower|Mixed In'] and d[1]['k'] == ['Waterflower|Mixed At']]
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_placethree3369():
    """Credits Importer 3.369.0 (F-PLACETHREE, F-FIELDPLACE, F-BANDDASH, F-COLONDASH, reported 2027-01-01; rules S849, S637, S062, S302 extended) – in Node, where something was recorded
    (own test data; "Dead Harbour" is the release's artist):
    A) Town, region, country: behind a dash, a comma, in brackets, with the year, "by" in six languages – the town with its region and country; the name alone the person. Until 3.368.0 the
       town or the region was a person, or "X - Town" the name.
    B) Field recordings by X – place, year: "recorded in" and the period; also "in", "at", a country alone, a colon, the languages of the word lists.
    C) The release's artist behind "by", a place behind the dash: the person kept, and the next line too. A band's members there as before (S302).
    D) "Role: X - place": as behind a comma; a player's town is left out.
    E) Neighbours as before: two names after commas, a town's name that is a first name, two names of first names, a region the script does not know after commas alone."""
    KAK = 'Kakadu (Northern Territory, Australia)'
    A = [(f'{v} {x}', ['Otto Lind|' + r], [f'{w}|Recorded In']) for v, r in (('Recorded by', 'recorded'), ('Aufgenommen von', 'recorded'), ('Grabado por', 'recorded'), ('Enregistré par', 'recorded'), ('Registrato da', 'recorded'),
                                                                     ('Opgenomen door', 'recorded'))
         for x, w in (('Otto Lind - Kakadu, Northern Territory, Australia 1989', KAK), ('Otto Lind – Austin, Texas, USA', 'Austin (Texas, United States)'), ('Otto Lind - Tbilisi, Georgia', 'Tbilisi (Georgia)'),
                      ('Otto Lind – Bergen, Vestland, Norway 2019', 'Bergen (Vestland, Norway)'))]
    A += [('Mixed by Otto Lind, Austin, Texas', ['Otto Lind|mixed'], ['Austin (Texas, United States)|Mixed In']), ('Mixed by Otto Lind (Austin, Texas, USA)', ['Otto Lind|mixed'], ['Austin (Texas, United States)|Mixed In']),
          ('Mixed by Ann Lee, Bo Ek, Austin, Texas', ['Ann Lee|mixed', 'Bo Ek|mixed'], ['Austin (Texas, United States)|Mixed In']), ('Recorded by Otto Lind, Mumbai, India', ['Otto Lind|recorded'], ['Mumbai (India)|Recorded In']),
          ('Recorded by Otto Lind - Victoria, British Columbia, Canada', ['Otto Lind|recorded'], ['Victoria (British Columbia, Canada)|Recorded In'])]
    F = ['Otto Lind|field recordings']
    B = [('Field Recording by Otto Lind - Kakadu, Northern Territory, Australia 1989', F, [f'{KAK}|Recorded In']), ('Field recordings by Otto Lind, Lisbon 2019', F, ['Lisbon|Recorded In']),
         ('Field recordings by Otto Lind in Lisbon, Portugal, 2019', F, ['Lisbon (Portugal)|Recorded In']), ('Field recordings by Otto Lind, Iceland 2019', F, ['Iceland|Recorded In']), ('Field recordings by Otto Lind at Tonstudio Nord', F, ['Tonstudio Nord|Recorded At']),
         ('Field recordings: Otto Lind - Lisbon, Portugal 2019', F, ['Lisbon (Portugal)|Recorded In']), ('Feldaufnahmen von Otto Lind – Lissabon, Portugal 2019', F, ['Lissabon (Portugal)|Recorded In']),
         ('Grabaciones de campo por Otto Lind - Lisboa, Portugal 2019', F, ['Lisboa (Portugal)|Recorded In']), ('Enregistrements de terrain par Otto Lind – Lisbonne 2019', F, ['Lisbonne|Recorded In']),
         ('Feldaufnahmen: Otto Lind – Lissabon, Portugal 2019', F, ['Lissabon (Portugal)|Recorded In']), ('Nature recordings by Otto Lind 2022 Big Sur, California', F, ['Big Sur (California)|Recorded In']), ('Field recordings by Otto Lind, Ann Lee', F + ['Ann Lee|field recordings'], [])]
    C = [('Recorded by Dead Harbour - Lisbon, Portugal 2019\nCover Design - Mia Falk', ['Dead Harbour|recorded', 'Mia Falk|cover design'], ['Lisbon (Portugal)|Recorded In']),
         ('Field Recording by Dead Harbour - Kakadu, Northern Territory, Australia 1989\nCover Design - Mia Falk', ['Dead Harbour|field recordings', 'Mia Falk|cover design'], [f'{KAK}|Recorded In']),
         ('All pieces arranged by Dead Harbour - Otto\nLind, Rena Falk and Ada Brook.', ['Otto Lind|arranged', 'Rena Falk|arranged', 'Ada Brook|arranged'], [])]
    D = [('Recording: Otto Lind - Lisbon, Portugal 2019', ['Otto Lind|recording'], ['Lisbon (Portugal)|Recorded In']), ('Mixing: Otto Lind - Austin, Texas', ['Otto Lind|mixing'], ['Austin (Texas, United States)|Mixed In']), ('Artwork: Otto Lind - Berlin', ['Otto Lind|artwork'], []),
         ('Guitar: Otto Lind - Lisbon', ['Otto Lind|guitar'], [])]
    E = [('Mixed by Ann Lee, Bo Ek', ['Ann Lee|mixed', 'Bo Ek|mixed'], []), ('Mixed by Ann Lee, Bo Ek, India', ['Ann Lee|mixed', 'Bo Ek|mixed', 'India|mixed'], []), ('Mixed by Otto Lind, Victoria, Georgia', ['Otto Lind|mixed', 'Victoria|mixed', 'Georgia|mixed'], []),
         ('Mixed by Ann Lee, Moby, Berlin, Germany', ['Ann Lee|mixed', 'Moby|mixed'], ['Berlin (Germany)|Mixed In'])]
    groups = [A, B, C, D, E]
    res = read3366([dict(rt='Dune Soundscape', tt=['Dune Soundscape'], an=['Dead Harbour'], t=t) for g in groups for t, _, _ in g])
    if res is None:
        print('Ergebnis: FEHLER (Node)')
        return False
    results, k = [], 0
    for g in groups:
        ok = True
        for t, c, w in g:
            x = res[k]
            k += 1
            good = sorted(r.split(' rc=')[0] for r in x.get('c', ['?'])) == sorted(c) and sorted(x.get('k', ['?'])) == sorted(w) and not x.get('u')
            ok = ok and good
            if not good:
                print('  !', repr(t), '→', x)
        results.append(ok)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_rulecheck3369():
    """Credits Importer 3.369.0 (found 2027-01-01 when the changes of 3.365.0 – 3.367.0 were checked against the examples of every rule; own test data, tracks "Alpha One", "Beta Two", "Gamma"):
    A) F-GEARBELOW (S627, S758): "Fender Rhodes piano", "Gretsch Duo Jet guitar" below a name: what that person plays (lost since 3.366.0); below a band's name "otto lind - synthesizer",
       "Otto Lind plays guitar": its members.
    B) F-SOCIETYROLE (S045): "Mixed: X (BMI)", "Gemischt: X (GEMA)": X mixed, the society left out (since 3.367.0 a publisher "Mixing – X"); "Written: X (BMI)": the writer, the society the release's.
    C) F-TITLEBR (S074, S262): titles of the release in brackets behind a name, a role or a place: those tracks; the release's own title says nothing. "Berlin" a title and a town: asked as before.
    D) "(R.I.P.)" as "(RIP)": no place, no artist name.
    E) Neighbours as before: "(Waterflower)" asked, "(Leeds)" a town, tracks by number, "Bar Songs (BMI)" a publisher, a title of almost the same letters ("Gama"), a photo ("Photos: X (Gamma)"), the title
       behind its own track number ("Track 2 (Gamma) is a composition by X": the title decides)."""
    below = lambda n, *ls: '\n'.join([f'{n}:', *ls])  # noqa: E731
    A = [(below('Otto Lind', 'Fender Rhodes piano', 'Moog synthesizer'), ['Otto Lind|fender rhodes piano', 'Otto Lind|moog synthesizer'], []), (below('Otto Lind', 'Gretsch Duo Jet guitar'), ['Otto Lind|gretsch duo jet guitar'], []),
         (below('Dead Harbour', 'otto lind - synthesizer', 'rena falk – drums'), ['Otto Lind|synthesizer', 'Rena Falk|drums'], []), (below('Dead Harbour', 'Otto Lind plays guitar and bass'), ['Otto Lind|guitar', 'Otto Lind|bass'], []),
         (below('Dead Harbour', 'Otto Lind - synthesizer', 'Rena Falk drums'), ['Otto Lind|synthesizer', 'Rena Falk|drums'], [])]
    B = [(t, [c], []) for t, c in (('Mixed: Otto Lind (BMI)', 'Otto Lind|mixing'), ('Mixing: Otto Lind (GEMA)', 'Otto Lind|mixing'), ('Mixed by Otto Lind (BMI)', 'Otto Lind|mixed'), ('Gemischt: Otto Lind (GEMA)', 'Otto Lind|mixing'), ('Mixed - Otto Lind (BMI)', 'Otto Lind|mixed'),
                                   ('Otto Lind (BMI) - guitar', 'Otto Lind|guitar'))]
    B += [('Written: Otto Lind (BMI)', ['Otto Lind|written'], ['BMI|Rights Society']), ('Composed: Otto Lind (GEMA)', ['Otto Lind|composed'], ['GEMA|Rights Society']), ('Written by Otto Lind (BMI)', ['Otto Lind|written'], ['BMI|Rights Society'])]
    C = [('Mixed by Otto Lind (Gamma)', ['Otto Lind|mixed(3)'], []), ('Mixed: Otto Lind (Gamma)', ['Otto Lind|mixed(3)'], []), ('Mixed by Otto Lind (Beta Two, “Gamma”)', ['Otto Lind|mixed(2,3)'], []),
         ('Mixed by Otto Lind (Gamma) and Ann Lee (Alpha One, Beta Two)', ['Otto Lind|mixed(3)', 'Ann Lee|mixed(1,2)'], []), ('Otto Lind (Beta Two): guitar, bass', ['Otto Lind|guitar(2)', 'Otto Lind|bass(2)'], []), ('Otto Lind - guitar (Gamma)', ['Otto Lind|guitar(3)'], []),
         ('Gitarre: Otto Lind (Gamma)', ['Otto Lind|gitarre(3)'], []), ('Mixed by Otto Lind at Tonstudio Nord (Gamma)', ['Otto Lind|mixed(3)'], ['Tonstudio Nord|Mixed At(3)']), ('Recorded at Tonstudio Nord (Beta Two, Gamma)', [], ['Tonstudio Nord|Recorded At(2,3)']),
         ('Mixed by Otto Lind (Gamma) at Tonstudio Nord', ['Otto Lind|mixed(3)'], ['Tonstudio Nord|Mixed At(3)']), ('Published by Nordlicht Verlag (Beta Two, Gamma)', [], ['Nordlicht Verlag|Published By(2,3)']), ('Mixed by Otto Lind (on Gamma)', ['Otto Lind|mixed(3)'], []),
         ('Otto Lind (Gamma), Ann Lee (Alpha One): vocals', ['Otto Lind|vocals(3)', 'Ann Lee|vocals(1)'], []), ('Otto Lind (tracks 2, 3), Ann Lee (track 1): vocals', ['Otto Lind|vocals(2,3)', 'Ann Lee|vocals(1)'], []),
         ('Produced by Otto Lind (Alpha One), Ann Lee (Beta Two)\nand Bo Ek (Gamma)', ['Otto Lind|produced(1)', 'Ann Lee|produced(2)', 'Bo Ek|produced(3)'], []), ('Mixed by Otto Lind (Night Songs)', ['Otto Lind|mixed'], [])]
    D = [(t, [c], []) for t, c in (('Mixed by Otto Lind (R.I.P.)', 'Otto Lind|mixed'), ('Mixed: Otto Lind (R.I.P.)', 'Otto Lind|mixing'), ('Written by Otto Lind (R.I.P.)', 'Otto Lind|written'))]
    E = [('Track 2 (Gamma) is a composition by Ann Lee.', ['Ann Lee|composed(3)'], []), ('Recorded at Studio 54 (Gamma)', [], ['Studio 54|Recorded At(3)']), ('Mixed by Otto Lind (Waterflower)', ['Otto Lind|mixed'], ['Waterflower|Mixed At']), ('Mixed: Otto Lind (Leeds)', ['Otto Lind|mixing'], ['Leeds|Mixed In']), ('Mixed by Otto Lind (2, 3)', ['Otto Lind|mixed(2,3)'], []), ('Bar Songs (BMI)', [], ['Bar Songs|Published By', 'BMI|Rights Society']), ('Mixed by Otto Lind (Gama)', ['Otto Lind|mixed'], ['Gama|Mixed At']), ('Photos: Otto Lind (Gamma)', ['Otto Lind|photos'], [])]
    groups = [A, B, C, D, E]
    res = read3366([dict(rt='Night Songs', tt=['Alpha One', 'Beta Two', 'Gamma'], an=['Dead Harbour'], towns=r"/^(?:leeds|berlin)$/i.test(x)", t=t) for g in groups for t, _, _ in g])
    berlin = read3366([dict(rt='Night Songs', tt=['Alpha One', 'Berlin'], an=['Dead Harbour'], towns=r"/^(?:leeds|berlin)$/i.test(x)", t='Mixed by Otto Lind (Berlin)')])
    if res is None or berlin is None:
        print('Ergebnis: FEHLER (Node)')
        return False
    results, k = [], 0
    for g in groups:
        ok = True
        for t, c, w in g:
            x = res[k]
            k += 1
            good = sorted(r.split(' rc=')[0] for r in x.get('c', ['?'])) == sorted(c) and sorted(x.get('k', ['?'])) == sorted(w) and not x.get('u')
            ok = ok and good
            if not good:
                print('  !', repr(t), '→', x)
        results.append(ok)
    print('   Berlin:', berlin[0])
    results.append(berlin[0]['c'] == ['Otto Lind|mixed'] and berlin[0]['k'] == ['Berlin|Mixed At'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_smallforms3370():
    """Credits Importer 3.370.0 (F-TRACKTITLEBR, F-ASSISTTRACKS, F-REGIONCOMMA, F-LINEUPCOMMA, F-HEADBLANK, F-TITLEBY, F-CONCEIVED; collected 2026-12-31 and 2027-01-01) – in Node, forms of a line the
    reader did not know (own test data; "Night Songs" by "Dead Harbour", tracks "Alpha One", "Beta Two", "Gamma"; MusicBrainz has the towns Bergen and Leeds, the regions Vestland and West Yorkshire):
    A) F-TRACKTITLEBR (S027, S074): a track by its number and its title – before a credit, behind a name, a role, a place, in brackets, several; the title decides where the two differ.
    B) F-ASSISTTRACKS (S259, S232, S481): the tracks behind an assistant are the assistant's, else those of the credit; in every language, behind a colon and a dash, in brackets, "assistant: X", a line below.
    C) F-REGIONCOMMA (S637): town, region and country after commas – only where MusicBrainz has both; in brackets, behind a dash always; behind a colon too.
    D) F-LINEUPCOMMA (S758): "Name, instrument" – two lines together, below a heading, behind a track, between ";".
    E) F-HEADBLANK (S087, S068): an empty line between the band and its players; the release's artist with a colon alone.
    F) F-TITLEBY (S068, S181, S869): the release's title or a track's by its own artist; a track's title by somebody else as names behind the titles.
    G) F-CONCEIVED (R131, S572, T039, S121): "Conceived by", the concept in the languages of the word lists, joined with other verbs.
    H) Neighbours as before: a list of tracks with their titles, a town and a region MusicBrainz has not, "X, Moby, Oslo, Norway", one line "Name, instrument" alone, a title "by" nobody of the release's tracks,
       "with the help of friends", "Cover concept", "Music by X" beside a track called "Music"."""
    O = lambda *r: [f'Otto Lind|{x}' for x in r]  # noqa: E731
    G3 = O('written(3)')
    A = [(t, G3, []) for t in ('Track 3 (Gamma) written by Otto Lind', 'Track 3 (Gamma): written by Otto Lind', 'Track 3 “Gamma” written by Otto Lind', 'Track 3 - Gamma - written by Otto Lind', 'Written by Otto Lind (track 3, Gamma)',
                               'Written by Otto Lind, track 3 (Gamma)', 'Track 2 (Gamma) written by Otto Lind')] + [('Titel 3 (Gamma) geschrieben von Otto Lind', O('geschrieben von(3)'), [])]
    A += [('Otto Lind: drums on track 3 (Gamma)', O('drums(3)'), []), ('Otto Lind - drums (#3 Gamma)', O('drums(3)'), []), ('Otto Lind - drums (3. Gamma)', O('drums(3)'), []), ('3 (Gamma): Otto Lind - guitar', O('guitar(3)'), []),
          ('Track 3 (Gamma) - Otto Lind: guitar', O('guitar(3)'), []), ('Guitar on track 3 (Gamma): Otto Lind', O('guitar(3)'), []), ('Tracks 1 (Alpha One) and 3 (Gamma) mixed by Otto Lind', O('mixed(1,3)'), []),
          ('Tracks 1 & 3 (Alpha One, Gamma) mixed by Otto Lind', O('mixed(1,3)'), []), ('Otto Lind: drums (tracks 1 Alpha One, 3 Gamma)', O('drums(1,3)'), []), ('Gitarre: Otto Lind (Titel 3, „Gamma“)', O('gitarre(3)'), []),
          ('Track 2 (Gamma) is a composition by Otto Lind.', O('composed(3)'), []), ('Track 3 (Gamma) recorded at Studio Nord', [], ['Studio Nord|Recorded At(3)']), ('Recorded at Studio Nord, track 3 (Gamma)', [], ['Studio Nord|Recorded At(3)'])]
    rec = lambda a='', b='': O('recorded' + a) + ['Ann Lee|assistant recording' + b]  # noqa: E731
    B = [('Recorded by Otto Lind, assisted by Ann Lee (tracks 2, 3)', rec('', '(2,3)'), []), ('Recorded by Otto Lind (tracks 2, 3), assisted by Ann Lee', rec('(2,3)', '(2,3)'), []), ('Recorded by Otto Lind (1), assisted by Ann Lee (2, 3)', rec('(1)', '(2,3)'), []),
         ('Tracks 2, 3 recorded by Otto Lind, assisted by Ann Lee', rec('(2,3)', '(2,3)'), []), ('Recorded by Otto Lind, with the help of Ann Lee (tracks 2, 3)', rec('', '(2,3)'), []), ('Recorded by Otto Lind, assisted by Ann Lee (Gamma)', rec('', '(3)'), []),
         ('Recorded by Otto Lind, assisted by Ann Lee and Bo Ek (1, 3)', rec('', '(1,3)') + ['Bo Ek|assistant recording(1,3)'], []), ('Recorded by Otto Lind, assisted by Ann Lee, mixed by Bo Ek', rec() + ['Bo Ek|mixed'], []),
         ('Recorded by Otto Lind (assisted by Ann Lee)', rec(), []), ('Recorded by Otto Lind, assistant: Ann Lee', rec(), []), ('Recorded by Otto Lind, assistant engineer Ann Lee', O('recorded') + ['Ann Lee|assistant engineer'], []),
         ('Recorded by Otto Lind, Ann Lee (assistant)', rec(), []), ('Engineer: Bo Ek. Assistant: Ann Lee', ['Bo Ek|engineer', 'Ann Lee|assistant engineering'], []), ('Produced by Bo Ek, recorded by Otto Lind, assisted by Ann Lee', ['Bo Ek|produced'] + rec(), []),
         ('Recorded by Otto Lind, assisted by Ann Lee, Studio Nord, Leeds', rec(), ['Studio Nord (Leeds)|Recorded At']), ('Recorded by Otto Lind, assisted by Ann Lee, Leeds, England', rec(), ['Leeds (England)|Recorded In']),
         ('Mixing: Otto Lind, assisted by Ann Lee', O('mixing') + ['Ann Lee|assistant mixing'], []), ('Otto Lind - mixing, assisted by Ann Lee', O('mixing') + ['Ann Lee|assistant mixing'], []),
         ('Aufnahme: Otto Lind, Assistenz: Ann Lee', O('aufnahme') + ['Ann Lee|assistant recording'], []), ('Aufgenommen von Otto Lind\nAssistiert von Ann Lee', O('recorded') + ['Ann Lee|assistant engineer'], []),
         ('Mixed by Otto Lind (tracks 2, 3)\nAssisted by Ann Lee', O('mixed(2,3)') + ['Ann Lee|assistant mixing engineer(2,3)'], [])]
    B += [(t, rec('', '(2)'), []) for t in ('Aufgenommen von Otto Lind, assistiert von Ann Lee (Track 2)', 'Grabado por Otto Lind, asistido por Ann Lee (tema 2)', 'Enregistré par Otto Lind, assisté par Ann Lee (piste 2)',
                                            'Registrato da Otto Lind, assistito da Ann Lee (traccia 2)', 'Gravado por Otto Lind, assistido por Ann Lee (faixa 2)', 'Opgenomen door Otto Lind, geassisteerd door Ann Lee (nummer 2)',
                                            'Inspelad av Otto Lind, assisterad av Ann Lee (spår 2)')]
    BG = 'Bergen (Vestland, Norway)'
    C = [('Mixed by Otto Lind, Bergen, Vestland, Norway', O('mixed'), [BG + '|Mixed In']), ('Mixing: Otto Lind, Bergen, Vestland, Norway', O('mixed'), [BG + '|Mixed In']), ('Recorded by Otto Lind, Bergen, Vestland, Norway, 2019', O('recorded'), [BG + '|Recorded In']),
         ('Mixed by Otto Lind, Ann Lee, Bergen, Vestland, Norway', O('mixed') + ['Ann Lee|mixed'], [BG + '|Mixed In']), ('Mixed by Otto Lind (Bergen, Vestland, Norway)', O('mixed'), [BG + '|Mixed In']),
         ('Mastered by Otto Lind, Leeds, West Yorkshire, England', O('mastered'), ['Leeds (West Yorkshire, England)|Mastered In']), ('Aufgenommen von Otto Lind, Bergen, Vestland, Norwegen', O('recorded'), ['Bergen (Vestland, Norwegen)|Recorded In'])]
    DU = ['Otto Lind|synthesizer', 'Rena Falk|drums']
    TWO = 'Otto Lind, synthesizer\nRena Falk, drums'
    D = [(TWO, DU, []), (f'Dead Harbour:\n{TWO}', DU, []), (f'Personnel:\n\n{TWO}', DU, []), ('Otto Lind, synthesizer; Rena Falk, drums', DU, []), ('Otto Lind, guitar and vocals (1, 3)\nRena Falk, drums', O('guitar(1,3)', 'vocals(1,3)') + ['Rena Falk|drums'], []),
         ('Personnel:\nOtto Lind, guitar', O('guitar'), []), ('Besetzung:\nOtto Lind, Gitarre\nRena Falk, Schlagzeug', ['Otto Lind|gitarre', 'Rena Falk|schlagzeug'], []), ('Track 3 (Gamma): Otto Lind, guitar', O('guitar(3)'), [])]
    LN = 'Otto Lind - synthesizer\nRena Falk - drums'
    E = [(f'Dead Harbour:\n\n{LN}', DU, [], ['groupHeading']), (f'The Foo Trio:\n\n{LN}', DU, [], ['groupHeading']), ('The Foo Trio:\n\nOtto Lind: synthesizer\nRena Falk: drums', DU, [], ['groupHeading']),
         (f'Dead Harbour:\n\n{TWO}', DU, [], ['groupHeading']), ('Dead Harbour:\n\nMixed by Otto Lind', O('mixed'), [], ['releaseArtist']), ('Dead Harbour:\nMixed by Otto Lind', O('mixed'), [], ['releaseArtist'])]
    TC = ['trackTitleComposer']
    Fq = [('Night Songs by Dead Harbour', [], [], ['releaseTitle']), ('Gamma by Dead Harbour', [], [], ['releaseArtist']), ('Gamma by Otto Lind', [], [], TC), ('“Gamma” by Otto Lind', [], [], TC), ('3. Gamma von Otto Lind', [], [], TC),
          ('Gamma is by Otto Lind and Ann Lee', [], [], TC), ('Gamma by Otto Lind, Beta Two by Ann Lee', [], [], TC), ('1. Alpha One by Otto Lind\n2. Beta Two by Ann Lee\n3. Gamma by Bo Ek', [], [], TC * 3)]
    Gq = [('Conceived by Otto Lind', O('conceived'), []), ('Conceived and produced by Otto Lind', O('conceived', 'produced'), []), ('The album was conceived by Otto Lind', O('conceived'), []), ('Original concept by Otto Lind', O('original concept'), []),
          ('Konzept: Otto Lind', O('konzept'), []), ('Konzipiert und produziert von Otto Lind', O('conceived', 'produced'), []), ('Concebido y producido por Otto Lind', O('conceived', 'produced'), []), ('Conçu et produit par Otto Lind', O('conceived', 'produced'), []),
          ('Conception : Otto Lind', O('conception'), []), ('Ideato da Otto Lind', O('ideato'), [])]
    groups = [A, B, C, D, E, Fq, Gq]
    mk = lambda t: dict(rt='Night Songs', tt=['Alpha One', 'Beta Two', 'Gamma'], an=['Dead Harbour'], towns=r"/^(?:bergen|leeds)$/i.test(x)", t=t)  # noqa: E731
    keep = globals()['NODE3366']
    try:
        globals()['NODE3366'] = keep.replace('...(towns ?', '...(towns ? { regionKnown: (x) => /^(?:vestland|west yorkshire)$/i.test(x) } : {}), ...(towns ?', 1)
        res = read3366([mk(x[0]) for g in groups for x in g])
        H1 = ['Track 3 (Gamma)', '3. Gamma (Otto Lind) 3:45', 'Track 1 - Alpha One (Otto Lind)', 'Mixed by Otto Lind, Selje, Nordland, Norway', 'Mixed by Otto Lind, Moby, Oslo, Norway', 'Otto Lind, guitar', 'Delta by Otto Lind', 'Night Songs by Otto Lind',
              'Recorded by Otto Lind with the help of friends', 'Cover concept: Otto Lind', 'Photography by Otto Lind\nAssistant: Ann Lee', 'Silent Harbour, piano\nGamma, drums']
        near = read3366([mk(t) for t in H1])
        role = read3366([{**mk('Music by Otto Lind'), 'tt': ['Music', 'Beta Two']}])
        off = read3366([mk(t) for t in (A[0][0], B[0][0], C[0][0], D[0][0])], ['S074', 'S259', 'S637', 'S758'])
    finally:
        globals()['NODE3366'] = keep
    if res is None or near is None or off is None or role is None:
        print('Ergebnis: FEHLER (Node)')
        return False
    results, k = [], 0
    for g in groups:
        ok = True
        for x in g:
            r = res[k]
            k += 1
            good = sorted(y.split(' rc=')[0] for y in r.get('c', ['?'])) == sorted(x[1]) and sorted(r.get('k', ['?'])) == sorted(x[2]) and not r.get('u') and (len(x) < 4 or [y.split(':')[0] for y in r.get('i', []) if not y.startswith('web')] == x[3])
            ok = ok and good
            if not good:
                print('  !', repr(x[0]), '→', r)
        results.append(ok)
    n = dict(zip(H1, near))
    for t, r in n.items():
        print('   H)', repr(t), {a: b for a, b in r.items() if b})
    c = lambda t: sorted(n[t]['c'])  # noqa: E731
    results.append(not any(c(t) for t in H1[:3]) and c(H1[3]) == ['Otto Lind|mixed', 'Selje|mixed'] and c(H1[4]) == ['Moby|mixed', 'Otto Lind|mixed'] and n[H1[4]]['k'] == ['Oslo (Norway)|Mixed In'] and all(n[t]['u'] == [t] and not c(t) for t in H1[5:8])
                   and c(H1[8]) == O('recorded') and c(H1[9]) == O('cover concept') and c(H1[10]) == O('photography') and n[H1[10]]['u'] == ['Assistant: Ann Lee'] and not c(H1[11]) and role[0]['c'] == ['Otto Lind|music'])
    print('   aus:', [(r['c'], r['k'], r['u']) for r in off])
    results.append(bool(off[0]['u']) and sorted(off[1]['c']) == ['Ann Lee|recorded by [assisted by](2,3)', 'Otto Lind|recorded(2,3)'] and 'Bergen|mixed' in off[2]['c'] and len(off[3]['u']) == 2)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


run_cases(globals())
