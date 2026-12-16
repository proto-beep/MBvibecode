"""Mapping: roles, questions, suggestions, mastering, special artists, fixes (Credits Importer 3.31.1: the tests of this topic as cases, collected item 103).

Cases: rules, v217, v219, mastering, special, recheck, engineers, poems, poemlevels, perftracks, mbnames (3.38.10), oldfile (3.39.2), assistants (3.39.4), voices (3.39.5), companyperson (3.39.6), listkeys (3.39.6), toys (3.39.7) – each the former smoke/t_<case>.py, unchanged (from 3.31.3 new cases), [3.72.0] annrep (the former t_ar.py); `python3 t_mapping.py <case> …` runs only those."""
import json
import os
import harness as H  # noqa: F401 – used by the cases
H.NO_ANIM = True  # [3.77.0] (Z-FLK) reading and mapping: no transitions or animations to wait for
from caserun import run_cases, sync_playwright  # noqa: F401 – the shared browser


def case_rules():
    """Mapping: "Mix", "Recording", "Engineer [Mix]", "Engineer [Recording]" without role credit (W006, W007);
    "Engineer [Mix, Recording, Assistant]" is one row per task (S018); "Trumpet [Pocket Trumpet]" is the instrument
    pocket trumpet without role credit. Rule ids next to ⓘ open "Mapping rules" at that rule (highlighted, also
    when a search hid it). Dragging out of the dates block: the list scrolls up only after the pointer was further
    down once and then stays below the block a moment."""
    import re

    for i, n in [(9120, 'trumpet'), (9121, 'pocket trumpet')]:
        H.attr(i, n, 14, 14)
        H.LINKED['link_attribute_type'][str(i)] = H.ATTRS[i]
    # as in MusicBrainz: mix, recording and producer have a "task" attribute (where a role credit would go)
    for i in (143, 128, 141):
        H.LTS[i]['attributes']['1150'] = {'min': 0, 'max': None}
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    orig = H.discogs_release
    ROLES = ['Mix', 'Recording', 'Engineer [Mix, Recording, Assistant]', 'Trumpet [Pocket Trumpet]']


    def rel():
        d = orig()
        d['extraartists'] += [{'name': 'Keys Guy', 'anv': '', 'role': ', '.join(ROLES), 'tracks': '', 'id': 3003, 'join': ''}]
        return d


    H.discogs_release = rel
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 400)
        rows = pg.evaluate("""[...document.querySelectorAll('[data-group] tr.dci-row')].filter(tr => tr.closest('[data-group]').querySelector('.dci-gname').textContent.includes('Keys Guy'))
      .map(tr => { const v = (f) => { const e = tr.querySelector('[data-f=' + f + ']'); return e ? (e.tagName === 'SELECT' ? (e.options[e.selectedIndex] || {}).text : e.value) : '-'; };
        return [tr.querySelector('.dci-drole').dataset.raw.trim(), v('type'), v('primary'), v('role-credit'),
          [...tr.querySelectorAll('input[data-f=flag]:checked')].map(c => c.value).join(','), tr.querySelector('.dci-c-role').textContent.replace(/\\s+/g, ' ').trim()]; })""")
        for r in rows:
            print('  ', r[:5], '|', r[5][:110])
        by = {r[0]: r for r in rows}
        mix, rec = by.get('Mix'), by.get('Recording')
        emix, erec = by.get('Engineer [Mix, Assistant]'), by.get('Engineer [Recording, Assistant]')
        tp = by.get('Trumpet [Pocket Trumpet]')
        ok1 = mix and mix[1] == 'mix' and mix[3] == '' and rec and rec[1] == 'recording' and rec[3] == '' \
            and emix and emix[1] == 'mix' and emix[3] == '' and 'assistant' in emix[4] and 'S018' in emix[5] and 'Engineer [Mix, Recording, Assistant]' in emix[5] \
            and erec and erec[1] == 'recording' and erec[3] == '' and 'assistant' in erec[4] \
            and tp and tp[2] == 'pocket trumpet' and tp[3] == ''
        print('1) Mapping:', ok1)
        results.append(ok1)

        # 2) a rule id opens "Mapping rules" at that rule, also when a search hid it
        pg.click('[data-act=rules]'); H.settle(pg, 200)
        pg.fill('#dci-rules [data-rf=search]', 'pocket'); H.settle(pg, 150)
        pg.click('#dci-rules [data-rules-close]')
        tr = pg.locator('tr.dci-row').filter(has=pg.locator('.dci-drole[data-raw="Engineer [Mix, Assistant]"]')).first
        ids = tr.locator('.dci-ruleid').all_inner_texts()
        tr.locator('.dci-ruleid', has_text='W006').click(); H.settle(pg, 400)
        hit = pg.evaluate("""(() => { const r = document.querySelector('#dci-rules tr.dci-rule-hit'); if (!r) return null;
      const box = document.querySelector('#dci-rules').getBoundingClientRect(); const rb = r.getBoundingClientRect();
      return [r.dataset.rid, !r.hidden, rb.top >= box.top && rb.bottom <= box.bottom, document.querySelector('#dci-rules [data-rf=test]').value,
        document.querySelector('#dci-rules [data-rf=search]').value]; })()""")
        print('2) Regeln der Zeile:', ids, '| Klick auf W006 →', hit)
        tr.locator('.dci-ruleid', has_text='R033').click(); H.settle(pg, 300)
        hit2 = pg.evaluate("[...document.querySelectorAll('#dci-rules tr.dci-rule-hit')].map(r => r.dataset.rid)")
        print('   dann R033 →', hit2)
        ok2 = ids == ['R033', 'W006', 'S018', 'S019'] and hit and hit[0] == 'W006' and hit[1] and hit[2] and hit[3] == 'Engineer [Mix, Assistant]' and hit[4] == '' and hit2 == ['R033']
        results.append(ok2)
        pg.click('#dci-rules [data-rules-close]')

        # 3) autoscroll as in browsers: only after 0.2 s in an edge zone (anew after leaving it), then gently faster
        pg.evaluate("document.querySelector('#dci-overlay [data-el=body]').scrollTop = 600")
        H.settle(pg, 100)
        res = pg.evaluate("""async () => {
      const body = document.querySelector('#dci-overlay [data-el=body]');
      const dates = document.querySelector('#dci-overlay [data-el=dates]');
      const chip = document.querySelector('.dci-pchip-date');
      const y0 = dates.getBoundingClientRect().bottom + 10;          // just below the dates block
      const yb = body.getBoundingClientRect().bottom - 5;            // at the lower edge
      const dt = new DataTransfer();
      const over = (y) => body.dispatchEvent(new DragEvent('dragover', { bubbles: true, cancelable: true, dataTransfer: dt, clientX: 300, clientY: y }));
      const wait = (ms) => new Promise((r) => setTimeout(r, ms));
      const stay = async (y, ms) => { const t = Date.now(); while (Date.now() - t < ms) { over(y); await wait(40); } };
      chip.dispatchEvent(new DragEvent('dragstart', { bubbles: true, dataTransfer: dt }));
      const start = body.scrollTop;
      await stay(y0, 150); over(y0 + 200);                           // out of the block: passes the zone in 150 ms
      const passed = body.scrollTop;
      await stay(y0, 150); over(y0 + 200); await stay(y0, 150);      // in, out, in again: the wait starts anew
      const anew = body.scrollTop;
      await stay(y0, 500);                                           // stays: scrolls up
      const up = body.scrollTop;
      over(y0 + 200); const a = body.scrollTop;
      await stay(yb, 600);                                           // lower edge: scrolls down after the wait
      const down = body.scrollTop;
      chip.dispatchEvent(new DragEvent('dragend', { bubbles: true, dataTransfer: dt }));
      return [start, passed, anew, up, a, down];
    }""")
        print('3) scrollTop: Start, durchgezogen (150 ms), erneut kurz, länger oben, …, unten länger:', res)
        ok3 = res[0] > 0 and res[1] == res[0] and res[2] == res[0] and res[3] < res[0] and res[5] > res[4]
        results.append(ok3)
        print('Fehler:', errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_v217():
    """Import 2.17.0, mapping and small things: "Mixed By [Mixing]" → mix without role credit (S019); "Bass Guitar" asks
    bass guitar · electric bass guitar · acoustic bass guitar, without a choice it stays bass guitar without credit
    (Q004); "Trombone [Additonal Musicians]" → additional (S002); "All Music By" → composer (R003); "©© Fuzzoramarecords
    2005" in the notes is a copyright date (D015), the label name gives no "recorded" hint; "‹ n rows incomplete ›" goes
    through the incomplete rows (1/5 … 5/5; [3.30.9] the label of "©©" from the notes, not in MusicBrainz, has two; [3.31.5]
    the row of the publisher Ghost Pub, not in MusicBrainz, shows in its entry too – item 112) and marks what is missing; Escape closes "Mapping rules" first, then the
    dashboard; the text size goes down to 50 %."""
    import re

    for i, n in [(9110, 'bass guitar'), (9111, 'trombone')]:
        H.attr(i, n, 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    orig = H.discogs_release


    def rel():
        d = orig()
        ex = lambda name, role, i: {'name': name, 'anv': '', 'role': role, 'tracks': '', 'id': i, 'join': ''}
        d['extraartists'] += [ex('Keys Guy', 'Mixed By [Mixing]', 3003), ex('Guitar Guy', 'Bass Guitar', 3002),
                              ex('Bass Man', 'Trombone [Additonal Musicians]', 3001), ex('Writer W', 'All Music By', 3007),
                              ex('Drum Guy', 'Directed By', 3004), ex('Nobody Known', 'Vocals', 3999)]
        d['notes'] += ' ©© Fuzzoramarecords 2005.'
        return d


    H.discogs_release = rel
    ROWS = """[...document.querySelectorAll('section.dci-group tr.dci-row')].map(tr => { const v = (f) => { const e = tr.querySelector('[data-f=' + f + ']');
  return e ? (e.tagName === 'SELECT' ? (e.options[e.selectedIndex] || {}).text : e.value) : '-'; };
  return [tr.querySelector('.dci-drole').dataset.raw.trim(), v('type'), v('primary'), v('role-credit'),
    [...tr.querySelectorAll('input[data-f=flag]:checked')].map(c => c.value).join(','), [...tr.querySelectorAll('.dci-ruleid')].map(x => x.textContent).join(' '),
    (tr.querySelector('.dci-bass-ask:not(.dci-type-ask)') || {}).innerText || '']; })"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 500)
        by = {r[0]: r for r in pg.evaluate(ROWS)}
        for k in ['Mixed By [Mixing]', 'Bass Guitar', 'Trombone [Additonal Musicians]', 'Bass']:
            print('  ', by.get(k))
        mix, bg, tb, bass = by.get('Mixed By [Mixing]'), by.get('Bass Guitar'), by.get('Trombone [Additonal Musicians]'), by.get('Bass')
        ok1 = mix and mix[1] == 'mix' and mix[3] in ('', '-') and 'S019' in mix[5] \
            and bg and bg[2] == 'bass guitar' and bg[3] == '' and 'Q004' in bg[5] and 'bass guitar · electric bass guitar · acoustic bass guitar' in bg[6] and 'without a role credit' in bg[6] \
            and tb and tb[2] == 'trombone' and 'additional' in tb[4] and 'S002' in tb[5] \
            and bass and bass[2] == 'bass' and bass[3] == '' and 'Q001' in bass[5]
        # a choice: electric bass guitar, credited as "bass guitar"
        row = pg.locator('tr.dci-row').filter(has=pg.locator('.dci-drole[data-raw="Bass Guitar"]')).first
        row.locator('[data-act=instr-pick]', has_text='electric bass guitar').click(); H.settle(pg, 300)
        bg2 = {r[0]: r for r in pg.evaluate(ROWS)}['Bass Guitar']
        print('1b) gewählt:', bg2[:4])
        ok1 = ok1 and bg2[2] == 'electric bass guitar' and bg2[3] == 'bass guitar'
        # R003: "All Music By" → composer (works matrix)
        wcol = pg.evaluate("[...document.querySelectorAll('[data-colhead]')].filter(h => h.textContent.includes('Writer W')).map(h => h.innerText.replace(/\\s+/g, ' ').slice(0, 60))")
        print('1c) Spalte Writer W:', wcol)
        ok1 = ok1 and any('composer' in x for x in wcol)
        print('1) Mapping:', ok1)
        results.append(ok1)

        # 2) D015: "©© Fuzzoramarecords 2005" is a copyright date
        pg.click('[data-el=datefind] summary')
        items = [re.sub(r'\s+', ' ', i) for i in pg.locator('[data-el=datefind-list] li').all_inner_texts()]
        print('2) Gefunden:', items)
        hit = [i for i in items if '2005' in i]
        ok2 = len(hit) == 1 and '(D010 · D015)' in hit[0] and 'in the matrix: ℗/©' in hit[0] and not any('in the matrix: Performance' in i and '2005' in i for i in items)
        results.append(bool(ok2))

        # 3) incomplete rows: "Directed By" (choose a type) and an artist not in MusicBrainz
        s = lambda: re.sub(r'\s+', ' ', pg.locator('[data-el=sum]').inner_text())
        print('3) Zusammenfassung:', s())
        seen = []
        for _ in range(3):
            pg.evaluate("document.querySelectorAll('.dci-flash').forEach(e => e.classList.remove('dci-flash'))")
            pg.click('[data-el=sum] [data-act=inc-next]'); H.settle(pg, 300)
            fl = pg.evaluate("""[...document.querySelectorAll('.dci-flash')].map(e => e.matches('tr.dci-row') ? 'row:' + e.querySelector('.dci-drole').dataset.raw.trim()
          : e.matches('[data-match]') ? 'artist' : e.className.split(' ').find(c => c.startsWith('dci-c-')) || e.tagName)""")
            seen.append((re.search(r'\d/\d', s()).group(0) if re.search(r'\d/\d', s()) else '', sorted(fl)))
        print('   ›, ›, ›:', seen)
        pg.click('[data-el=sum] [data-act=inc-next]', modifiers=['Shift']); H.settle(pg, 300)  # [3.170.0] Shift+click: the one before
        back = re.search(r'\d/\d', s()).group(0)
        print('   ‹:', back)
        # [3.30.9] "©© Fuzzoramarecords 2005" gives the label (℗ and ©, S042) – not in MusicBrainz: two rows more; [3.31.5] the
        # publisher Ghost Pub (not in MusicBrainz) has its row in its entry too: one more
        ok3 = '5 rows incomplete' in s() and [x[0] for x in seen] == ['1/5', '2/5', '3/5'] and back == '2/5' \
            and {tuple(x[1]) for x in seen[:2]} == {('artist', 'row:Vocals'), ('dci-c-type', 'row:Directed By')} and seen[2][1] == ['artist', 'row:Published By']
        results.append(ok3)

        # 4) Escape: "Mapping rules" first, then the dashboard; text size down to 50 %
        for _ in range(9):
            pg.click('[data-act=zoom-out]')
        zoom = pg.locator('[data-el=zoom]').inner_text()
        pg.click('[data-act=rules]'); H.settle(pg, 200)
        pg.keyboard.press('Escape'); H.settle(pg, 200)
        e1 = [pg.locator('#dci-rules').is_hidden(), pg.locator('#dci-overlay').is_visible()]
        pg.keyboard.press('Escape'); H.settle(pg, 200)
        e2 = pg.locator('#dci-overlay').is_hidden()
        print('4) Zoom:', zoom, '| Escape 1 (Regeln zu, Dashboard offen):', e1, '| Escape 2 (Dashboard zu):', e2)
        results.append(zoom == '50 %' and e1 == [True, True] and e2)
        print('Fehler:', errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_v219():
    """Import 2.19.0. Suggestions look the same everywhere: yellow with an amber dashed border, the coloured left edge
    stays (date matrix: purple, works matrix: blue); "li?" too; dates and track groups from the Discogs notes in the
    pools until they are used (dropped somewhere). Not suggestions: "mixed" in "Attributes for all" is half filled,
    "waits for a work" grey dotted. "Commissioned By" → commissioned on the works (R099, companies C037): without a track
    list a suggestion on all works (S024; × takes one out, the others are staged), with tracks set on those works.
    "Live Recording By" → recording (R031, no role credit) and a hint for "live" (S021): "li?" on the existing link of
    its tracks, "li" preselected on their new links, nothing on other tracks."""
    import re
    from common_rows import drag

    for i, n in [(567, 'cover'), (578, 'live'), (750, 'medley')]:
        H.attr(i, n, i)
    H.lt(278, H.LTS[278]['gid'], 'performance', 'recording', 'work', (567, 578, 750))
    H.lt(889, 'b1d1d1d1-0000-4000-8000-000000000889', 'commissioned', 'artist', 'work', ())
    H.lt(890, 'b1d1d1d1-0000-4000-8000-000000000890', 'commissioned', 'label', 'work', ())
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.ARTISTS[3010] = (H.uid('dddddddd', 10), 'Commissioner C')
    H.ARTISTS[3011] = (H.uid('dddddddd', 11), 'Live Eng')
    H.ARTISTS[3012] = (H.uid('dddddddd', 12), 'Commissioner D')
    H.COMPANIES[1006] = ('label', H.uid('eeeeeeee', 6), 'BBC Proms')
    orig_rel = H.discogs_release


    def rel():
        d = orig_rel()
        d['notes'] += '\nPublished by Pub Co (1, 3).'
        ex = lambda name, role, i, tracks='': {'name': name, 'anv': '', 'role': role, 'tracks': tracks, 'id': i, 'join': ''}
        d['extraartists'] += [ex('Commissioner C', 'Commissioned By', 3010), ex('Commissioner D', 'Commissioned By', 3012, '2'),
                              ex('Live Eng', 'Live Recording By', 3011, '1, 2')]
        d['companies'].append({'name': 'BBC Proms', 'entity_type_name': 'Commissioned By', 'id': 1006, 'catno': ''})
        return d


    H.discogs_release = rel
    YELLOW = 'rgb(255, 248, 219)'
    STYLE = """(el) => { if (!el) return null; const s = getComputedStyle(el);
  return { bg: s.backgroundColor, img: s.backgroundImage.slice(0, 15), top: s.borderTopStyle, topc: s.borderTopColor, left: s.borderLeftStyle, leftc: s.borderLeftColor }; }"""
    COLS = """(() => { const out = {};
  document.querySelectorAll('.dci-matrix th[data-colhead]').forEach((th) => {
    const name = (th.querySelector('.dci-mx-colname .dci-mblink, .dci-mx-colname strong') || {}).textContent.replace(/^MB/, '').trim();
    out[name] = [...document.querySelectorAll(`.dci-mx-cell[data-col="${th.dataset.colhead}"]`)].filter(c => c.classList.contains('dci-mx-on'))
      .map(c => (Number(c.closest('tr').dataset.work) + 1) + (c.classList.contains('dci-mx-sugg') ? 's' : ''));
  }); return out; })()"""
    PILLS = """(sel) => [...document.querySelectorAll(sel + ' .dci-wattrs .dci-wpill')].map(b => [b.textContent.trim(),
  (b.className.match(/dci-wpill-(\\w+)/) || [])[1], b.title])"""
    results = []
    rules0 = list(H.RULES_OFF)
    H.RULES_OFF = rules0 + ['S878']  # ((3.319.0) "cover" on a new work of a writer who performs nothing: as before)
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 1500)
        style = lambda sel: pg.evaluate(STYLE, pg.query_selector(sel))
        cols = lambda: pg.evaluate(COLS)
        colkey = lambda name: pg.evaluate(f"[...document.querySelectorAll('.dci-matrix th[data-colhead]')].find(th => th.textContent.includes({name!r})).dataset.colhead")
        cell = lambda name, track: f'.dci-matrix tr[data-work="{track - 1}"] .dci-mx-cell[data-col="{colkey(name)}"]'
        pills = lambda sel: pg.evaluate(PILLS, sel)
        chips = lambda: pg.evaluate("""[...document.querySelectorAll('.dci-pools-body .dci-pchip-date, .dci-pools-body .dci-pchip-tg')]
      .map(c => [c.querySelector('.dci-chip-main').textContent.replace(/\\s+/g, ' ').trim().slice(0, 28), c.classList.contains('dci-pchip-sugg')])""")

        # A) the look: suggestions yellow and dashed with their coloured left edge; "waits" grey dotted
        c0 = chips()
        sugg_tg = style('.dci-pools-body .dci-pchip-tg.dci-pchip-sugg')
        auto = style('.dci-dm-cell.dci-dm-auto')
        mxs = style(f'{cell("Commissioner C", 1)} .dci-mxchip-sugg')
        wait = style(f'{cell("Commissioner C", 4)} .dci-mxchip-wait')
        w1 = 'tr[data-work="0"][data-mrow^="w:0"]'
        li1 = [x for x in pills(w1) if x[0].startswith('li')]
        hint = style(f'{w1} .dci-wpill-hint')
        print('A1) Pools (Text, Vorschlag):', c0)
        print('    Track-Gruppe:', sugg_tg, '\n    Daten-Matrix:', auto)
        print('    Werk-Matrix Vorschlag:', mxs, '\n    wartet:', wait)
        print('    li? Track 1:', [x[:2] for x in li1], li1[0][2] if li1 else '', '|', hint)
        ok_a = all(s for _, s in c0) and len(c0) >= 3 and any('Pub Co' in t for t, _ in c0) \
            and sugg_tg['bg'] == YELLOW and sugg_tg['top'] == 'dashed' \
            and auto['bg'] == YELLOW and auto['top'] == 'dashed' and auto['left'] == 'solid' and auto['leftc'] == 'rgb(115, 109, 171)' \
            and mxs['bg'] == YELLOW and mxs['top'] == 'dashed' and mxs['left'] == 'solid' and mxs['leftc'] == 'rgb(61, 95, 158)' \
            and wait['top'] == 'dotted' and wait['bg'] == 'rgb(255, 255, 255)' \
            and li1 and li1[0][1] == 'hint' and li1[0][2].startswith('Live recording – Discogs credits “Live Recording By” (Live Eng) for this track.') \
            and 'Live release' not in li1[0][2] and hint['bg'] == YELLOW and hint['top'] == 'dashed'
        # new works for tracks 2 and 3: "li" preselected only on track 2 (Live Recording By on 1, 2); the head is "mixed"
        pg.click('tr[data-work="1"] [data-act=work-pending]'); H.settle(pg, 300)
        pg.click('tr[data-work="2"] [data-act=work-pending]'); H.settle(pg, 300)
        p2, p3 = 'tr[data-work="1"][data-mrow^="p:1"]', 'tr[data-work="2"][data-mrow^="p:2"]'
        li2 = [x for x in pills(p2) if x[0].startswith('li')]
        head = pg.evaluate("[...document.querySelectorAll('.dci-wattrs-all .dci-wpill')].map(b => [b.textContent.trim(), (b.className.match(/dci-wpill-(\\w+)/) || [])[1]])")
        mixed = style('.dci-wattrs-all .dci-wpill-mixed')
        print('A2) li Track 2:', [x[:2] for x in li2], li2[0][2][:120] if li2 else '', '| Track 3:', pills(p3))
        print('    Kopf:', head, '| gemischt:', mixed)
        ok_a = ok_a and li2 and li2[0][1] == 'on' and 'preselected (rule S021)' in li2[0][2] and '“Live Recording By” (Live Eng) for this track' in li2[0][2] \
            and pills(p3) == [] and ['li', 'mixed'] in head and mixed['top'] == 'solid' and mixed['img'].startswith('linear-gradient')
        results.append(bool(ok_a))

        # B) Commissioned By: without tracks a suggestion on all works (person and label), with tracks set
        c1 = cols()
        th = pg.evaluate(f"document.querySelector('[data-colhead=\"{colkey('Commissioner C')}\"] .dci-mx-roles').textContent.replace(/\\s+/g, ' ').trim()")
        title = pg.evaluate(f"document.querySelector('{cell('Commissioner C', 2)} .dci-mxchip-sugg').title")
        print('B1) Spalten:', {k: v for k, v in c1.items() if k in ('Commissioner C', 'Commissioner D', 'BBC Proms')})
        print('    Kopf Commissioner C:', th, '| Titel:', title)
        ok_b = c1.get('Commissioner C') == ['1s', '2s', '3s', '4s'] and c1.get('BBC Proms') == ['1s', '2s', '3s', '4s'] \
            and c1.get('Commissioner D') == ['2'] and th.startswith('commissioned') and '4 suggestions' in th \
            and 'commissioned' in title and 'without tracks' in title
        pg.click(f'{cell("Commissioner C", 1)} [data-act=mx-sugg-ok]'); H.settle(pg, 200)
        pg.click(f'{cell("Commissioner C", 3)} [data-act=mx-sugg-no]'); H.settle(pg, 200)
        c2 = cols().get('Commissioner C')
        print('B2) ✓ Track 1, × Track 3:', c2)
        ok_b = ok_b and c2 == ['1', '2s', '4s']
        # the rules: R099 (not R095 any more), R031 for the live recording, without role credit
        pg.click('[data-act=rules]'); H.settle(pg, 200)
        pg.fill('#dci-rules [data-rf=test]', 'Commissioned By, Live Recording By, Recorded Live By, Engineer [Live Recording]'); H.settle(pg, 200)
        res = re.sub(r'\s+', ' ', pg.locator('#dci-rules [data-rf=result]').inner_text())
        pg.click('#dci-rules [data-rules-close]')
        print('B3) Regeltest:', res[:400])
        live = pg.evaluate("""[...document.querySelectorAll('[data-group] tr.dci-row')].filter(tr => tr.closest('[data-group]').querySelector('.dci-gname').textContent.includes('Live Eng'))
      .map(tr => { const v = (f) => { const e = tr.querySelector('[data-f=' + f + ']'); return e ? (e.tagName === 'SELECT' ? (e.options[e.selectedIndex] || {}).text : e.value) : '-'; };
        return [v('type'), v('role-credit'), [...tr.querySelectorAll('.dci-ruleid')].map(x => x.textContent.trim())]; })""")
        print('B4) Zeile Live Eng:', live)
        ok_b = ok_b and 'R099' in res and res.count('R031') >= 3 and 'R095' not in res \
            and live and live[0][0] == 'recording' and live[0][1] in ('', '-') and 'R031' in live[0][2] and 'W007' in live[0][2]
        results.append(bool(ok_b))

        # C) pool entries from the notes: used once dropped somewhere (no longer a suggestion, also after a new render)
        bass = pg.evaluate("[...document.querySelectorAll('.dci-group')].find(g => g.querySelector('.dci-gname').textContent.includes('Bass Man')).querySelector('tr.dci-row').dataset.row")
        did = pg.evaluate("document.querySelector('.dci-pools-body .dci-pchip-date.dci-pchip-sugg').dataset.id")
        gid = pg.evaluate("[...document.querySelectorAll('.dci-pools-body .dci-pchip-tg')].find(c => c.textContent.includes('Pub Co')).dataset.id")
        drag(pg, f'.dci-pools-body .dci-pchip-date[data-id="{did}"] .dci-chip-main', f'tr[data-row="{bass}"] .dci-c-date')
        drag(pg, f'.dci-pools-body .dci-pchip-tg[data-id="{gid}"] .dci-chip-main', f'tr[data-row="{bass}"] .dci-c-tracks')
        pg.click('[data-act=pools-toggle]'); H.settle(pg, 150)
        pg.click('[data-act=pools-toggle]'); H.settle(pg, 150)
        used = pg.evaluate(f"""[document.querySelector('.dci-pools-body .dci-pchip-date[data-id="{did}"]').classList.contains('dci-pchip-sugg'),
      document.querySelector('.dci-pools-body .dci-pchip-tg[data-id="{gid}"]').classList.contains('dci-pchip-sugg'),
      document.querySelectorAll('.dci-pools-body .dci-pchip-date.dci-pchip-sugg').length,
      JSON.parse(localStorage.getItem('dci-track-pool') || '[]').length]""")
        print('C1) nach dem Ziehen – Datum noch Vorschlag, Gruppe noch Vorschlag, weitere Daten als Vorschlag:', used[:3], '| Stil danach:', style(f'.dci-pools-body .dci-pchip-tg[data-id="{gid}"]'))
        ok_c = used[0] is False and used[1] is False and used[2] >= 1
        results.append(ok_c)

        # D) staged: commissioned on the works of tracks 1, 2 (C; 3 taken out, 4 has no work), 2 (D), 1–3 (BBC Proms);
        # "live" only on the new link of track 2
        H.stage_click(pg, least=3500)
        pg.evaluate("document.querySelectorAll('.dci-subdlg button').forEach(b => { if (/^no$|nein|not now/i.test(b.textContent.trim())) b.click(); })")
        H.settle(pg, 800)
        st = pg.evaluate("""(() => { const added = MB.relationshipEditor.state.added;
      const ids = (r) => r && r.attributes && r.attributes.__tree ? r.attributes.__tree.map(a => a.typeID || a.type.id) : [];
      const by = (lt) => added.filter(x => x.linkTypeID === lt).map(x => x.entity0.name || x.entity0.gid).sort();
      return { c889: by(889), c890: by(890), perf: added.filter(x => x.linkTypeID === 278).map(x => [x.entity0.gid.slice(-1), ids(x)]).sort() }; })()""")
        print('D1) Editor:', st)
        ok_d = st['c889'] == ['Commissioner C', 'Commissioner C', 'Commissioner D'] and st['c890'] == ['BBC Proms'] * 3 \
            and st['perf'] == [['2', [578]], ['3', []]]
        results.append(ok_d)
        print('Fehler:', errs)
        b.close()
    H.RULES_OFF = rules0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_mastering():
    """Import 3.15.1: mastering only on the release level (as MusicBrainz has it: on recordings the type is deprecated).
    Discogs names two mastering engineers: Mia Master for tracks 1–2 (CD 1, say), Max Master for tracks 3–4; the notes give
    May, June and July 2001 for mastering (cells of the column "Mastering"). May gets the track group "CD 1" (tracks 1–2),
    June "CD 2" (tracks 3–4), July none (all tracks).
    A) The rows of both are on the release level; the only other choice is "Skip" (no "Recording"), and the level says why
       on mouse-over.
    B) The cells of the column "Mastering" have no checkbox "Release level"; the column "Performance" still has it.
    C) Applied: Mia Master takes May and July, Max Master June and July – the track group only says which mastering row a
       date belongs to; no date is lost for a release-level row because of a track group."""
    import json
    from common_rows import rows_of

    orig = H.discogs_release


    def release():
        d = orig()
        ex = lambda name, role, i, tracks='': {'name': name, 'anv': '', 'role': role, 'tracks': tracks, 'id': i, 'join': ''}
        d['extraartists'] = d['extraartists'] + [ex('Mia Master', 'Mastered By', 3021, '1, 2'), ex('Max Master', 'Mastered By', 3022, '3, 4')]
        d['notes'] = 'Recorded March 2001. Mastered May 2001. Mastered June 2001. Mastered July 2001.'
        return d


    H.discogs_release = release
    H.ARTISTS[3021] = (H.uid('dddddddd', 21), 'Mia Master')
    H.ARTISTS[3022] = (H.uid('dddddddd', 22), 'Max Master')
    TRACKS = [{'id': 't12', 'name': 'CD 1', 'tracks': [0, 1]}, {'id': 't34', 'name': 'CD 2', 'tracks': [2, 3]}]
    CELLS = "[...document.querySelectorAll('.dci-dm-col[data-dmcol=mastering] .dci-dm-cell')].map(c => [c.dataset.id, c.querySelector('.dci-chip-main').textContent.trim()])"


    def group_on(pg, month, tg):
        cid = next(c for c, t in pg.evaluate(CELLS) if f'2001-{month}' in t)
        pg.locator(f'[data-act=dm-edit][data-cell="{cid}"]').first.evaluate('b => b.click()'); H.settle(pg, 200)
        pg.locator(f'[data-f=dm-tg][data-cell="{cid}"][value="{tg}"]').check(); H.settle(pg, 200)
        pg.locator(f'.dci-dm-editor [data-act=dm-edit][data-cell="{cid}"]').first.evaluate('b => b.click()'); H.settle(pg, 200)


    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        # two track groups (read when the script starts: stored, then the page loaded again)
        pg.evaluate(f"localStorage.setItem('dci-track-pool:{H.REL}', {json.dumps(json.dumps(TRACKS))})")
        pg.reload(); pg.add_script_tag(content=H.MAIN)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 800)
        print('Spalte Mastering:', pg.evaluate(CELLS))
        group_on(pg, '05', 't12')
        group_on(pg, '06', 't34')
        # A) levels
        lv = pg.evaluate("""[...document.querySelectorAll('section.dci-group')].filter(g => /Mia Master|Max Master/.test(g.querySelector('.dci-gname').textContent))
      .map(g => { const seg = g.querySelector('tr.dci-row .dci-seg'); return [g.querySelector('.dci-gname strong').textContent.trim(),
        [...seg.querySelectorAll('[data-act=level]')].map(x => x.dataset.level + (x.getAttribute('aria-pressed') === 'true' ? '*' : '')), seg.title,
        g.querySelector('tr.dci-row [data-f=type]').value]; })""")
        print('A) Ebenen:', lv)
        results.append(len(lv) == 2 and all(x[1] == ['release*', 'skip'] and 'only on this level (Release)' in x[2] for x in lv))
        # B) no "Release level" in the mastering column, still in the performance column
        rel = pg.evaluate("Object.fromEntries(['mastering', 'performance'].map(k => [k, document.querySelectorAll(`.dci-dm-col[data-dmcol=${k}] [data-f=dm-rel]`).length]))")
        cells = pg.evaluate("document.querySelectorAll('.dci-dm-col[data-dmcol=mastering] .dci-dm-cell').length")
        print('B) Checkbox „Release-Ebene“:', rel, '| Zellen Mastering:', cells)
        results.append(rel == {'mastering': 0, 'performance': 1} and cells >= 3)
        # C) applied
        pg.locator('[data-el=dates] .dci-apply').first.evaluate('b => b.click()'); H.settle(pg, 800)
        mia, mx = rows_of(pg, 'Mia Master'), rows_of(pg, 'Max Master')
        print('C) Mia Master:', mia, '| Max Master:', mx)
        results.append(sorted(x.split(' | ')[1] for x in mia) == ['2001-05', '2001-07'] and sorted(x.split(' | ')[1] for x in mx) == ['2001-06', '2001-07'])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_special():
    """Import 3.15.1: special purpose artists are left out of the comparison with the works of the artists.
    A) The release's artist credit names Various Artists (its MBID, T026), "[soundtrack]" (any name in square brackets) and
       Test Band: only Test Band is asked for its works; Various Artists' work with the title of track 4 is not offered,
       Test Band's work with the title of track 3 is.
    B) The log names each special artist once – also after the dashboard is drawn anew (a level changed).
    C) "Mapping rules" lists the table T026."""
    VA = '89ad4ac3-39f7-470e-963a-56509c546377'
    ST = H.uid('dddddddd', 61)
    TB = H.uid('dddddddd', 60)
    W3, W4 = H.uid('cccccccc', 83), H.uid('cccccccc', 84)
    H.RELEASE_AC[:] = [(VA, 'Various Artists', 'Various Artists', ' & '), (ST, '[soundtrack]', '[soundtrack]', ' & '),
                       (TB, 'Test Band', 'Test Band', '')]
    H.ARTIST_WORKS.update({VA: [{'id': W4, 'title': H.TITLES[3], 'type': 'Song', 'aliases': []}],
                           ST: [{'id': W4, 'title': H.TITLES[3], 'type': 'Song', 'aliases': []}],
                           TB: [{'id': W3, 'title': H.TITLES[2], 'type': 'Song', 'aliases': []}]})
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, f"{LOGS}.some(x => /Works of the artists compared/.test(x))", 90)
        H.settle(pg, 300)
        asked = sorted({a for _, a, _ in H.BROWSES})
        offered = {i: pg.evaluate(f"[...document.querySelectorAll('tr[data-work=\"{i}\"] .dci-same [data-act=work-pick]')].map(b => b.dataset.gid)") for i in (2, 3)}
        print('A) gefragt:', ['VA' if a == VA else 'soundtrack' if a == ST else 'Test Band' if a == TB else a[-3:] for a in asked], '| Track 3:', offered[2], '| Track 4:', offered[3])
        results.append(VA not in asked and ST not in asked and TB in asked and offered[2] == [W3] and offered[3] == [])
        # B) drawn anew: no second log line
        bass = pg.locator('section.dci-group').filter(has=pg.locator('.dci-gname strong', has_text='Bass Man')).first
        bass.locator('[data-act=level][data-level=skip]').first.click(); H.settle(pg, 1200)
        bass.locator('[data-act=level][data-level=recording]').first.click(); H.settle(pg, 1200)
        special = [x for x in pg.evaluate(LOGS) if 'special purpose' in x]
        print('B) Protokoll:', special)
        results.append(special == ['Various Artists: a special purpose artist (Various Artists, [unknown] …) – its works are not compared',
                                   '[soundtrack]: a special purpose artist (Various Artists, [unknown] …) – its works are not compared'])
        # C) the table in "Mapping rules"
        pg.locator('[data-act=rules]').first.click()
        pg.wait_for_selector('#dci-rules [data-rsect=lists]', timeout=10000)
        t026 = pg.evaluate("[...document.querySelectorAll('#dci-rules [data-rsect=lists] *')].some(e => /T026/.test(e.textContent) && /89ad4ac3-39f7-470e-963a-56509c546377/.test(e.textContent))")
        print('C) T026 im Regelfenster:', t026)
        results.append(t026)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_recheck():
    """Import 3.12.1: two fixes.
    A) "n lines not recognized" opens in the window too (the source sits in the head of the window, which moves it; a
       press on the list started moving the window, so the list never opened).
    B) Same-named works are looked up again when the writers of a track change: a pasted text names "Written by Agusti
       Fernández (2, 3)"; the name is only a suggestion, so at the import the tracks have no writers and nothing is
       searched. A click on the suggestion assigns him – his work with the title of track 2 is found then.
    C) Without a writer change nothing is searched again (no second query).
    D) A new import starts the work search anew: the results of the import before (here the linked Discogs release,
       loaded first) do not stay – the text import searches its tracks itself (it did not, before 3.12.1)."""
    AG = H.uid('dddddddd', 50)
    GID = H.uid('eeeeeeee', 70)
    H.MB_SEARCH['artist'] = [{'id': AG, 'name': 'Agustí Fernández', 'disambiguation': 'pianist', 'score': 100}]
    H.WORK_SEARCH.append({'id': GID, 'title': H.TITLES[1], 'aliases': [], 'type': 'Song',
                          'relations': [{'target-type': 'artist', 'type': 'composer', 'artist': {'id': AG, 'name': 'Agustí Fernández'}}]})
    TEXT = """Written by Agusti Fernández (2, 3)
Bass Man – bass
see you all next time"""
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
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Checks complete/.test(li.textContent))", 30)
        H.settle(pg, 500)
        # A) the list opens in the window
        inline = pg.evaluate("!!document.querySelector('.dci-inline')")
        pg.click('.dci-unrec summary'); H.settle(pg, 300)
        opened = pg.evaluate("document.querySelector('.dci-unrec').open")
        lines = pg.locator('.dci-unrec li').all_inner_texts()
        print('A) im Fenster:', not inline, '| aufgeklappt:', opened, '|', lines)
        results.append(not inline and opened and lines == ['see you all next time'])
        # D) the text import searched itself (two "Checks complete": Discogs, then the text), nothing "again" yet
        checks = [x for x in pg.locator('#dci-log li').all_inner_texts() if 'Checks complete' in x]
        again0 = [x for x in pg.locator('#dci-log li').all_inner_texts() if 'looked up again' in x]
        print('D) Prüfungen:', [c[9:] for c in checks], '| neu gesucht vor dem Klick:', len(again0))
        ok_d = len(checks) == 2 and not again0
        # B) before: no writers, no query with him; after the click: searched, found
        before = [q for q in H.WORK_QUERIES if AG in q]
        same0 = pg.locator(f'.dci-same [data-act=work-pick][data-gid="{GID}"]').count()
        # ((3.94.0) his entry – of writing credits only – among those of the works, after the others)
        pg.locator("section.dci-group:has-text('Agusti') [data-act=name-use]").first.click()
        H.wait_for(pg, f"!!document.querySelector('.dci-same [data-act=work-pick][data-gid=\"{GID}\"]')", 20)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Checks complete/.test(li.textContent)).length >= 2", 20)
        H.settle(pg, 1500)

        after = [q for q in H.WORK_QUERIES if AG in q]
        log = [x[9:] for x in pg.locator('#dci-log li').all_inner_texts() if 'looked up again' in x]
        print('B) vorher Anfragen:', len(before), 'gefunden:', same0, '| nachher Anfragen:', len(after), '|', log)
        results.append(not before and same0 == 0 and len(after) == 2 and log == ['The writers of 2 tracks changed – their same-named works are looked up again'])
        # C) nothing changes → no further query
        n = len(H.WORK_QUERIES)
        bass = pg.locator('section.dci-group').filter(has=pg.locator('.dci-gname strong', has_text='Bass Man')).first
        bass.locator('[data-act=level][data-level=skip]').first.click(); H.settle(pg, 300)
        bass.locator('[data-act=level][data-level=recording]').first.click(); H.settle(pg, 1500)
        print('C) weitere Anfragen nach Ebenen-Wechsel eines Instruments:', len(H.WORK_QUERIES) - n)
        results.append(len(H.WORK_QUERIES) == n)
        results.append(ok_d)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_engineers():
    """Credits Importer 3.31.3: the kind of engineer said twice (collected item 101).
    Discogs: "Engineer [Recording Engineer]", "Engineer [Mix Engineer]", "Engineer [Mastering Engineer]", "Engineer
    [Assistant Engineer]" → recording, mix, mastering and engineer with "assistant" – each without role credit (S047; before:
    engineer with the role credit "Recording Engineer" …)."""
    H.lt(140, '5dcc52af-7064-4051-8d62-7d80f4c3c907', 'engineer', 'artist', 'recording', (1, 526))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    orig = H.discogs_release
    roles = {'Rec Eng': 'Engineer [Recording Engineer]', 'Mix Eng': 'Engineer [Mix Engineer]', 'Mas Eng': 'Engineer [Mastering Engineer]',
             'Ass Eng': 'Engineer [Assistant Engineer]'}

    def rel():
        d = orig()
        d['extraartists'] += [{'name': n, 'anv': '', 'role': r, 'tracks': '', 'id': 3300 + k, 'join': ''} for k, (n, r) in enumerate(roles.items())]
        return d

    H.discogs_release = rel
    ROWS = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(),
      [...g.querySelectorAll('tr.dci-row')].map(tr => { const t = tr.querySelector('[data-f=type]'); const c = tr.querySelector('[data-f=role-credit]');
        return [t ? (t.options[t.selectedIndex] || {}).text : '', c ? c.value : null, [...tr.querySelectorAll('[data-f=flag]:checked, input[type=checkbox]:checked')].map(x => x.value || x.dataset.flag || '').filter(Boolean)]; })])))()"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 800)
        g = pg.evaluate(ROWS)
        got = {n: g.get(n) for n in roles}
        print('Zeilen:', got)
        # (no role credit: its field is empty or not there)
        results.append([(got[n][0][0], bool(got[n][0][1])) for n in roles] == [('recording', False), ('mix', False), ('mastering', False), ('engineer', False)]
                       and got['Ass Eng'][0][2] == ['assistant'])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_poems():
    """Credits Importer 3.31.4: poems and poetry (collected item 104).
    A) Discogs "Poems By" → lyricist on the works (a column of the works matrix, R105); "Poetry [Read By]" and "Recitation"
       → vocal spoken vocals with the role credit "poetry" / "recitation" (R106).
    B) "Poems" alone: no type until chosen, the question (Q009) with lyricist · liner notes · spoken vocals; liner notes →
       on the release with the role credit "poems"; spoken vocals → vocal spoken vocals, credited "poems"; lyricist → a column of the
       works matrix ([3.32.7] the row stays in the entry: its level is clicked through there, item 104b).
    C) A pasted text: "Poems: Jane Doe" asks the same; "Poetry by John Roe" → a column of the works matrix."""
    H.attr(9130, 'spoken vocals', 3, 3)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    for i, n in [(3061, 'Poet A'), (3062, 'Reader B'), (3063, 'Poet C'), (3064, 'Reciter D')]:
        H.ARTISTS[i] = (H.uid('dddddddd', i - 3000), n)
    orig = H.discogs_release
    roles = [('Poet A', 'Poems By', 3061), ('Reader B', 'Poetry [Read By]', 3062), ('Poet C', 'Poems', 3063), ('Reciter D', 'Recitation', 3064)]

    def rel():
        d = orig()
        d['extraartists'] += [{'name': n, 'anv': '', 'role': r, 'tracks': '', 'id': i, 'join': ''} for n, r, i in roles]
        return d

    H.discogs_release = rel
    ROW = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === name);
  if (!g) return null; const tr = g.querySelector('tr.dci-row'); if (!tr) return { rows: 0 };
  const t = tr.querySelector('[data-f=type]'); const ask = tr.querySelector('.dci-type-ask'); const p = tr.querySelector('[data-f=primary]'); const c = tr.querySelector('[data-f=role-credit]');
  const lv = tr.querySelector('[data-act=level][aria-pressed=true]');
  return { rows: g.querySelectorAll('tr.dci-row').length, id: tr.dataset.row, type: t ? (t.options[t.selectedIndex] || {}).text : '', primary: p ? p.value : '', credit: c ? c.value : '',
    level: lv ? lv.dataset.level : '', ask: ask ? ask.textContent.replace(/\\s+/g, ' ').trim() : null, opts: ask ? [...ask.querySelectorAll('[data-act=type-pick]')].map(b => b.textContent.trim()) : [],
    rules: [...tr.querySelectorAll('.dci-ruleid')].map(b => b.textContent.trim()) }; }"""
    COLS = """[...document.querySelectorAll('.dci-matrix th[data-colhead]')].map(th => (th.querySelector('.dci-mx-colname .dci-mblink, .dci-mx-colname strong') || {}).textContent.replace(/^MB/, '').trim())"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 1200)
        # A)
        cols = pg.evaluate(COLS)
        rb, rd = pg.evaluate(ROW, 'Reader B'), pg.evaluate(ROW, 'Reciter D')
        print('A) Spalten:', cols, '\n   Reader B:', rb, '\n   Reciter D:', rd)
        results.append('Poet A' in cols and [rb['type'], rb['primary'], rb['credit']] == ['vocal', 'spoken vocals', 'poetry'] and 'R106' in rb['rules']
                       and [rd['type'], rd['primary'], rd['credit']] == ['vocal', 'spoken vocals', 'recitation'])
        # B)
        c0 = pg.evaluate(ROW, 'Poet C')
        print('B) Poet C:', c0)
        results.append(c0 and c0['opts'] == ['lyricist (the words of the works)', 'liner notes (poems in the booklet)', 'spoken vocals (read out)']
                       and 'R107' in c0['rules'] and 'Q009' in c0['rules'] and 'the words of the works' in c0['ask'] and 'Poet C' not in cols)
        pg.click(f'tr[data-row="{c0["id"]}"] [data-act=type-pick][data-opt="1"]')
        H.settle(pg, 400)
        c1 = pg.evaluate(ROW, 'Poet C')
        pg.click(f'tr[data-row="{c0["id"]}"] [data-act=type-pick][data-opt="2"]')
        H.settle(pg, 400)
        c2 = pg.evaluate(ROW, 'Poet C')
        pg.click(f'tr[data-row="{c0["id"]}"] [data-act=type-pick][data-opt="0"]')
        H.settle(pg, 800)
        c3, cols3 = pg.evaluate(ROW, 'Poet C'), pg.evaluate(COLS)
        print('   liner notes:', [c1['type'], c1['level'], c1['credit']], '| spoken vocals:', [c2['type'], c2['primary'], c2['credit']], '| lyricist:', c3, cols3)
        results.append([c1['type'], c1['level'], c1['credit']] == ['liner notes', 'release', 'poems'] and [c2['type'], c2['primary'], c2['credit']] == ['vocal', 'spoken vocals', 'poems']
                       and c3 and [c3['type'], c3['level']] == ['lyricist', 'work'] and 'Poet C' in cols3)
        # C) a pasted text
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', 'Poems: Jane Doe\nPoetry by John Roe')
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.settle(pg, 1200)
        j, cols4 = pg.evaluate(ROW, 'Jane Doe'), pg.evaluate(COLS)
        print('C) Jane Doe:', j, '\n   Spalten:', cols4)
        results.append(j and len(j['opts']) == 3 and 'Q009' in j['rules'] and 'John Roe' in cols4)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_poemlevels():
    """Credits Importer 3.32.7: the type of a credit of poems follows its level (collected item 104b).
    A) "Poems By" (R105): lyricist on the works – the row stays in its entry (and in the works matrix), with all levels; the
       click on the level in the compact line goes works → recordings → release → skip → works.
    B) Recordings: vocal with spoken vocals, the role credit "poems" kept; release: no type, the question Q010 with lyricist ·
       spoken vocals · liner notes; liner notes chosen → liner notes on the release, credited "poems".
    C) Works again → lyricist; release again → liner notes again (the answer kept, no question open).
    D) "Poems" alone (R107): the question Q009 first; the level switched to recordings → spoken vocals, no question any more.
    E) "Recitation" (R106) on the release → the question Q010; spoken vocals chosen → vocal spoken vocals on the release."""
    H.attr(9130, 'spoken vocals', 3, 3)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.lt(9056, H.uid('ffffffff', 9056), 'lyricist', 'artist', 'release', (1,))
    H.lt(9057, H.uid('ffffffff', 9057), 'vocal', 'artist', 'release', (3, 1, 194, 596))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    for i, n in [(3061, 'Poet A'), (3063, 'Poet C'), (3064, 'Reciter D')]:
        H.ARTISTS[i] = (H.uid('dddddddd', i - 3000), n)
    orig = H.discogs_release
    roles = [('Poet A', 'Poems By', 3061), ('Poet C', 'Poems', 3063), ('Reciter D', 'Recitation', 3064)]

    def rel():
        d = orig()
        d['extraartists'] += [{'name': n, 'anv': '', 'role': r, 'tracks': '', 'id': i, 'join': ''} for n, r, i in roles]
        return d

    H.discogs_release = rel
    ROW = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === name);
  if (!g) return null; const tr = g.querySelector('tr.dci-row'); if (!tr) return { rows: 0 };
  const t = tr.querySelector('[data-f=type]'); const ask = tr.querySelector('.dci-type-ask'); const p = tr.querySelector('[data-f=primary]'); const c = tr.querySelector('[data-f=role-credit]');
  const lv = tr.querySelector('[data-act=level][aria-pressed=true]'); const nx = tr.querySelector('[data-act=level-next]');
  return { rows: g.querySelectorAll('tr.dci-row').length, id: tr.dataset.row, type: t ? (t.options[t.selectedIndex] || {}).text : '', primary: p ? p.value : '', credit: c ? c.value : '',
    level: lv ? lv.dataset.level : '', next: nx ? nx.dataset.next : '', ask: ask ? ask.dataset.question : null,
    opts: ask ? [...ask.querySelectorAll('[data-act=type-pick]')].map(b => b.textContent.trim()) : [],
    pressed: ask ? [...ask.querySelectorAll('[data-act=type-pick][aria-pressed=true]')].map(b => b.textContent.trim()) : [],
    levels: [...tr.querySelectorAll('[data-act=level]')].map(b => b.dataset.level) }; }"""
    COLS = """[...document.querySelectorAll('.dci-matrix th[data-colhead]')].map(th => (th.querySelector('.dci-mx-colname .dci-mblink, .dci-mx-colname strong') || {}).textContent.replace(/^MB/, '').trim())"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 1200)
        level = lambda name, lv: (pg.click(f'tr[data-row="{pg.evaluate(ROW, name)["id"]}"] [data-act=level][data-level={lv}]'), H.settle(pg, 500))
        pick = lambda name, i: (pg.click(f'tr[data-row="{pg.evaluate(ROW, name)["id"]}"] [data-act=type-pick][data-opt="{i}"]'), H.settle(pg, 500))
        # A) (the order of the clicks: below, in the compact view)
        a0, cols = pg.evaluate(ROW, 'Poet A'), pg.evaluate(COLS)
        print('A) Poet A:', a0, '| Spalten:', cols)
        ok_a = [a0['type'], a0['level']] == ['lyricist', 'work'] and 'Poet A' in cols and a0['levels'] == ['recording', 'release', 'work', 'skip']
        # B) (on the release now)
        level('Poet A', 'recording')
        a1 = pg.evaluate(ROW, 'Poet A')
        level('Poet A', 'release')
        a2 = pg.evaluate(ROW, 'Poet A')
        pick('Poet A', 2)
        a3 = pg.evaluate(ROW, 'Poet A')
        print('B) Aufnahme:', [a1['type'], a1['primary'], a1['credit']], '| Release:', [a2['type'], a2['ask'], a2['opts']], '| liner notes:', [a3['type'], a3['level'], a3['credit'], a3['pressed']])
        ok_b = [a1['type'], a1['primary'], a1['credit']] == ['vocal', 'spoken vocals', 'poems'] and a2['ask'] == 'Q010' \
            and a2['opts'] == ['lyricist (the words)', 'spoken vocals (read out)', 'liner notes (poems in the booklet)'] and a2['type'] in ('', 'Choose type …') \
            and [a3['type'], a3['level'], a3['credit']] == ['liner notes', 'release', 'poems']
        # C)
        level('Poet A', 'work')
        a4, cols4 = pg.evaluate(ROW, 'Poet A'), pg.evaluate(COLS)
        level('Poet A', 'release')
        a5 = pg.evaluate(ROW, 'Poet A')
        print('C) Werk:', [a4['type'], a4['level']], cols4, '| Release wieder:', [a5['type'], a5['pressed']])
        ok_c = [a4['type'], a4['level']] == ['lyricist', 'work'] and 'Poet A' in cols4 and a5['type'] == 'liner notes' and a5['pressed'] == ['liner notes (poems in the booklet)']
        # D)
        c0 = pg.evaluate(ROW, 'Poet C')
        level('Poet C', 'recording')
        c1 = pg.evaluate(ROW, 'Poet C')
        print('D) Poet C:', [c0['ask'], c0['level']], '→', [c1['type'], c1['primary'], c1['credit'], c1['ask']])
        ok_d = c0['ask'] == 'Q009' and [c1['type'], c1['primary'], c1['credit'], c1['ask']] == ['vocal', 'spoken vocals', 'poems', None]
        # E)
        level('Reciter D', 'release')
        d1 = pg.evaluate(ROW, 'Reciter D')
        pick('Reciter D', 1)
        d2 = pg.evaluate(ROW, 'Reciter D')
        print('E) Reciter D:', [d1['ask'], d1['type']], '→', [d2['type'], d2['primary'], d2['level'], d2['credit']])
        ok_e = d1['ask'] == 'Q010' and [d2['type'], d2['primary'], d2['level'], d2['credit']] == ['vocal', 'spoken vocals', 'release', 'recitation']
        print('Fehler:', errs)
        results.append(not errs)
        pg.close()
        # A) the click on the level in the compact line: works → recordings → release → skip → works
        ctx2 = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx2, companion=False, view='compact')
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 1200)
        seq = []
        for _ in range(5):
            r = pg.evaluate(ROW, 'Poet A')
            btn = pg.locator(f'tr[data-row="{r["id"]}"] .dci-cl-level')
            seq.append(btn.get_attribute('data-level'))
            btn.click()
            H.settle(pg, 400)
        print('A) Klicks in der kompakten Zeile:', seq)
        ok_a = ok_a and seq == ['work', 'recording', 'release', 'skip', 'work']
        print('A)', ok_a, '| B)', ok_b, '| C)', ok_c, '| D)', ok_d, '| E)', ok_e)
        results += [ok_a, ok_b, ok_c, ok_d, ok_e]
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_perftracks():
    """Credits Importer 3.31.8: performers on tracks, instruments for the release (collected item 111).
    Bass Man: "Bass" for the release, "Performer" on tracks 3 and 4; Solo Perf: "Performer" on track 2 only; Guitar Guy:
    "Guitar" for the release, no "Performer".
    A) S046 is off by default: Bass Man has Bass on all tracks and Performer on 3, 4.
    B) Switched on ("Mapping rules"): Bass Man's Bass on 3, 4 – the row says so –, no Performer row; Solo Perf keeps
       Performer on 2; Guitar Guy keeps Guitar on all tracks.
    C) Off again: as in A. D) On, and the page loaded again: at the import already as in B."""
    from common_rows import tracks_of_rows
    orig = H.discogs_release
    H.ARTISTS[3070] = (H.uid('dddddddd', 70), 'Solo Perf')

    def rel():
        d = orig()
        for i in (2, 3):
            d['tracklist'][i]['extraartists'].append({'name': 'Bass Man', 'anv': '', 'role': 'Performer', 'tracks': '', 'id': 3001, 'join': ''})
        d['tracklist'][1]['extraartists'].append({'name': 'Solo Perf', 'anv': '', 'role': 'Performer', 'tracks': '', 'id': 3070, 'join': ''})
        return d

    H.discogs_release = rel
    ROLES = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === name);
  return g ? [...g.querySelectorAll('tr.dci-row')].map(tr => [tr.querySelector('.dci-drole').dataset.raw.trim(), ((tr.querySelector('.dci-perftracks') || {}).textContent || '').trim()]) : null; }"""
    state = lambda pg: {n: [pg.evaluate(ROLES, n), tracks_of_rows(pg, n)] for n in ('Bass Man', 'Solo Perf', 'Guitar Guy')}
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 1200)
        a = state(pg)
        print('A) aus:', a)
        off = a['Bass Man'] == [[['Bass', ''], ['Performer', '']], [[1, 2, 3, 4], [3, 4]]] and a['Solo Perf'][1] == [[2]] and a['Guitar Guy'][1] == [[1, 2, 3, 4]]
        results.append(off)
        pg.click('[data-act=rules]'); H.settle(pg, 300)
        box = '#dci-rules [data-rf=tables] [data-rule-on=S046]'  # [3.32.0] also a quick switch at the top
        on0 = pg.locator(box).is_checked()
        pg.locator(box).scroll_into_view_if_needed()
        pg.check(box); H.settle(pg, 800)
        b1 = state(pg)
        print('B) an (vorher an:', on0, '):', b1)
        on = lambda x: x['Bass Man'][0] == [['Bass', 'On the tracks of the “Performer” credits on Discogs: 3, 4 (rule S046)']] and x['Bass Man'][1] == [[3, 4]] \
            and x['Solo Perf'] == [[['Performer', '']], [[2]]] and x['Guitar Guy'][1] == [[1, 2, 3, 4]]
        results.append(not on0 and on(b1))
        pg.uncheck(box); H.settle(pg, 800)
        c1 = state(pg)
        print('C) wieder aus:', c1)
        results.append(c1 == a)
        pg.check(box); H.settle(pg, 500)
        pg.close()
        pg, errs2 = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 1200)
        d1 = state(pg)
        logs = [x for x in pg.locator('#dci-log li').all_inner_texts() if 'S046' in x]
        print('D) neu geladen:', d1, '| Protokoll:', [x[9:140] for x in logs])
        results.append(on(d1) and any('Bass Man' in x and '“Performer” on 3, 4' in x for x in logs))
        print('Fehler:', errs, errs2)
        results.append(not errs and not errs2)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_mbnames():
    """Credits Importer 3.38.10 (collected item 177).
    A) Rows: "Engineer [Recording]" → "recording engineer", "Recorded By" → "recording engineer", "Mixed By" → "mixer",
       "Additional Producer" → "additional producer", "Piano" → "piano", "Saxophone [Guest]" → "guest saxophone", "Lead Vocals" →
       "lead vocals", "Remastered By" → "remastering" (MusicBrainz's attribute "re"); the tooltip "from Discogs:
       …"; the list of types: "recording engineer", "mixer", "instruments" …
    B) Ticked "additional" on the piano: "additional piano" at once.
    C) Compact: the line says "recording engineer"; the preview "Eng Man: recording engineer".
    D) Matrix view: the line of the engineer "recording engineer" (tooltip), its chip "recording engineer".
    E) Works matrix (role names, the default): "Composed By [Additional]" → the column's role "additional composer" (also its
       tooltip and the cell's chip); the roles of a cell's menu "composer", "lyricist", "writer", "publisher", "sub-publisher".
    F) The log of what is staged: "Staged: Eng Man: recording engineer → …", "… additional composer …", "… remastering …", "…
       guest saxophone …".
    [3.38.10] The phrases of all types of the test page are MusicBrainz's (mb_link_types.json)."""
    # [3.38.10] MusicBrainz's phrases of every type of the test page: the type of the same name and entities in mb_link_types.json
    # (tools/mb_link_types.py, from MusicBrainz's repository)
    MBT = [t for t in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mb_link_types.json')))['types'].values() if t.get('link_phrase') is not None]
    PH = {}
    for i, lt in H.LTS.items():
        m = [t for t in MBT if t['name'] == lt['name'] and t['type0'] == lt['type0'] and t['type1'] == lt['type1']]
        if m:
            PH[i] = (m[0]['link_phrase'], m[0]['reverse_link_phrase'])
    saved = {i: (H.LTS[i]['link_phrase'], H.LTS[i]['reverse_link_phrase']) for i in PH}
    for i, (f, r) in PH.items():
        H.LTS[i]['link_phrase'], H.LTS[i]['reverse_link_phrase'] = f, r
    # mastering on the release with MusicBrainz's attribute "re" (remastering)
    H.attr(952, 're', 952)
    H.LTS[42]['attributes']['952'] = {'min': 0, 'max': None}
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    CREDITS = [('Eng Man', 'Engineer [Recording]', 3201), ('Rec Man', 'Recorded By', 3202), ('Mix Man', 'Mixed By', 3203), ('Prod Man', 'Additional Producer', 3204),
               ('Keys Man', 'Piano', 3205), ('Sax Man', 'Saxophone [Guest]', 3206), ('Voc Man', 'Lead Vocals', 3207), ('Comp Man', 'Composed By [Additional]', 3208),
               ('Remaster Man', 'Remastered By', 3209)]
    for n, _r, i in CREDITS:
        H.ARTISTS[i] = (H.uid('dddddddd', i - 3100), n)
    orig = H.discogs_release

    def rel():
        d = orig()
        d['extraartists'] = [{'name': n, 'anv': '', 'role': r, 'tracks': '', 'id': i, 'join': ''} for n, r, i in CREDITS]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d

    H.discogs_release = rel
    ROWS = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group')].map(g => { const tr = g.querySelector('tr.dci-row'); const d = tr && tr.querySelector('.dci-drole');
      const t = tr && tr.querySelector('[data-f=type]'); return [g.querySelector('.dci-gname strong').textContent.trim(), d ? [d.textContent.trim(), d.title, d.dataset.raw,
      t ? (t.options[t.selectedIndex] || {}).text : ''] : null]; })))()"""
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
            H.settle(pg, 1000)
            a = pg.evaluate(ROWS)
            for k, v in a.items():
                print('  ', k, v)
            opts = pg.evaluate("""(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Eng Man');
              return [...g.querySelector('[data-f=type]').options].map(o => o.text); })()""")
            iopts = pg.evaluate("""(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Keys Man');
              return [...g.querySelector('[data-f=type]').options].map(o => o.text); })()""")
            print('   Typen (Eng Man):', opts, '| (Keys Man):', iopts)
            want = {'Eng Man': 'recording engineer', 'Rec Man': 'recording engineer', 'Mix Man': 'mixer', 'Prod Man': 'additional producer', 'Keys Man': 'piano',
                    'Sax Man': 'guest saxophone', 'Voc Man': 'lead vocals', 'Remaster Man': 'remastering'}
            ok_a = all(a.get(k) and a[k][0] == v for k, v in want.items()) and a['Eng Man'][1] == 'from Discogs: Engineer [Recording]' and a['Eng Man'][2] == 'Engineer [Recording]' \
                and a['Eng Man'][3] == 'recording engineer' and 'mixer' in opts and 'producer' in opts and 'instruments' in iopts and 'vocals' in iopts
            # B) "additional" on the piano
            rid = pg.evaluate("[...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Keys Man').querySelector('tr.dci-row').dataset.row")
            pg.locator(f'tr[data-row="{rid}"] [data-f=flag][value=additional]').check()
            H.settle(pg, 400)
            b1 = pg.evaluate(ROWS)['Keys Man'][0]
            print('B) additional:', b1)
            ok_b = b1 == 'additional piano'
            # C) compact, preview
            pg.click('.dci-head [data-act=view-toggle]'); H.settle(pg, 600)
            cl = pg.evaluate("""(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Eng Man');
              const b = g.querySelector('.dci-cl-role'); return b ? [b.textContent.trim(), b.title.split('\\n')[0]] : null; })()""")
            pg.click('[data-act=preview]'); H.settle(pg, 500)
            pv = pg.evaluate("[...document.querySelectorAll('[data-el=preview] li')].map(li => li.textContent.replace(/\\s+/g, ' ').trim()).filter(t => /Eng Man|Keys Man/.test(t))")
            print('C) kompakt:', cl, '| Vorschau:', pv)
            ok_c = cl == ['recording engineer', 'from Discogs: Engineer [Recording]'] and any(t.startswith('Eng Man: recording engineer') for t in pv) \
                and any(t.startswith('Keys Man: additional piano') for t in pv)
            pg.click('.dci-head [data-act=view-toggle]'); H.settle(pg, 600)
            # E) works matrix ("names", the default): the head of Comp Man's column, a cell, the roles of a cell's menu
            colkey = pg.evaluate("[...document.querySelectorAll('.dci-matrix th[data-colhead]')].find(th => th.textContent.includes('Comp Man')).dataset.colhead")
            head = pg.evaluate(f"[...document.querySelectorAll('[data-colhead=\"{colkey}\"] .dci-mx-role')].map(x => [x.textContent.trim(), x.title])")
            cell = f'.dci-matrix tr[data-work="0"] .dci-mx-cell[data-col="{colkey}"]'
            ctitle = pg.evaluate(f"(document.querySelector('{cell} .dci-mxchip') || {{}}).title || ''")
            pg.click(f'{cell} [data-act=mx-menu]'); H.settle(pg, 300)
            menu = pg.evaluate("[...document.querySelectorAll('.dci-mx-menu label.dci-check')].map(l => l.textContent.replace(/\\s+/g, ' ').trim())")
            pg.click('[data-act=mx-menu-close]'); H.settle(pg, 200)
            print('E) Werkmatrix – Kopf:', head, '| Zelle:', ctitle, '| Menü:', menu)
            ok_e = head == [['additional composer', 'additional composer – drop a track group here: this role only for the works of its tracks']] \
                and ctitle.startswith('additional composer') and 'composer' in menu and 'lyricist' in menu and 'writer' in menu and 'publisher' in menu \
                and 'sub-publisher' in menu
            # F) the log of what is staged
            H.stage_click(pg, least=3500)
            staged = pg.evaluate("[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9)).filter(t => /^Staged: (Eng Man|Comp Man|Remaster Man|Sax Man)/.test(t))")
            print('F) Protokoll:', sorted(set(t.split(' → ')[0] for t in staged)))
            ok_f = any(t.startswith('Staged: Eng Man: recording engineer → ') for t in staged) and any(t.startswith('Staged: Comp Man: additional composer → ') for t in staged) \
                and any(t.startswith('Staged: Remaster Man: remastering → ') for t in staged) and any(t.startswith('Staged: Sax Man: guest saxophone → ') for t in staged)
            print('A)', ok_a, '| B)', ok_b, '| C)', ok_c, '| E)', ok_e, '| F)', ok_f)
            print('Fehler:', errs)
            results += [ok_a, ok_b, ok_c, ok_e, ok_f, not errs]
            b.close()
        H.ENTRIES_VIEW = 'matrix'
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 1000)
            d = pg.evaluate("""(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Eng Man');
              const r = g.querySelector('.dci-em-role'); return r ? [(r.tagName === 'SELECT' ? r.selectedOptions[0] : r).textContent.trim(), r.title] : null; })()""")
            pg.click('.dci-head [data-act=view-toggle]'); H.settle(pg, 600)
            chip = pg.evaluate("""(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Eng Man');
              const c = g.querySelector('.dci-em-chipname'); return c ? c.textContent.replace(/\\s+/g, ' ').trim() : null; })()""")
            print('D) Matrix:', d, '| Chip:', chip)
            ok_d = d == ['recording engineer', 'from Discogs: Engineer [Recording]'] and chip == 'recording engineer'
            print('A)', ok_a, '| B)', ok_b, '| C)', ok_c, '| D)', ok_d)
            print('Fehler:', errs)
            results += [ok_d, not errs]
            b.close()
    finally:
        H.ENTRIES_VIEW = 'legacy'
        H.discogs_release = orig
        for i, (f, r) in saved.items():
            H.LTS[i]['link_phrase'], H.LTS[i]['reverse_link_phrase'] = f, r
        H.LTS[42]['attributes'].pop('952', None)
        H.ATTRS.pop(952, None)
        H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
        H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_assistants():
    """Credits Importer 3.39.4 (collected items K-1, K-2; rule S065).
    A) "Assistant Engineer" → engineer with "assistant" ticked (until 3.39.3 an unknown instrument); "Asst. Mixing Engineer" → mix with
       "assistant"; "Co-Arranger" → arranger with "co"; "Arranged By [Co]" → arranger with "co" (no instrument "co"); "Assistant
       Producer" as before (R023).
    B) "Assistant Arranger": arranger has no "assistant" and no role credit – nothing ticked, the row says "MusicBrainz has no
       “assistant” and no role credit for this type: “assistant arranger” goes into the edit note."; the preview "edit note only:
       “assistant arranger”".
    C) "Assistant Photographer": photography has no "assistant" but a task – credited "assistant photographer", the row says so.
       (3.39.6, review) A row added by hand as "Assistant Engineer" and typed again as "engineer": "assistant" not ticked any more."""
    for i, n in ((9421, 'co'), (9422, 'associate'), (9423, 'executive')):
        H.attr(i, n, i)
    H.lt(9501, H.uid('1a1a1a1a', 9501), 'engineer', 'artist', 'recording', (1, 526, 9422, 9421, 9423))
    H.lt(9502, H.uid('1a1a1a1a', 9502), 'arranger', 'artist', 'recording', (1, 9422, 9421))
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    CREDITS = [('Eng Ann', 'Assistant Engineer', 3301), ('Mix Ann', 'Asst. Mixing Engineer', 3302), ('Arr Co', 'Co-Arranger', 3303),
               ('Arr Br', 'Arranged By [Co]', 3304), ('Arr As', 'Assistant Arranger', 3305), ('Prod As', 'Assistant Producer', 3306),
               ('Photo As', 'Assistant Photographer', 3307)]
    for n, _r, i in CREDITS:
        H.ARTISTS[i] = (H.uid('dddddddd', i - 3100), n)
    MANUAL = H.uid('dddddddd', 3399)
    H.ARTISTS[3399] = (MANUAL, 'Man Ual')
    orig = H.discogs_release

    def rel():
        d = orig()
        d['extraartists'] = [{'name': n, 'anv': '', 'role': r, 'tracks': '', 'id': i, 'join': ''} for n, r, i in CREDITS]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d

    H.discogs_release = rel
    ROWS = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(),
      [...g.querySelectorAll('tr.dci-row')].map(r => ({ type: ((r.querySelector('[data-f=type]') || {}).selectedOptions || [])[0]?.dataset.name || '',
        flags: [...r.querySelectorAll('input[data-f=flag]:checked')].map(x => x.value), credit: (r.querySelector('[data-f=role-credit]') || {}).value ?? null,
        note: (r.querySelector('.dci-prefix-note') || { textContent: '' }).textContent.replace(/\\s+/g, ' ').replace(/ S065$/, '').trim(),
        prim: (r.querySelector('[data-f=primary]') || {}).value || '' }))])))()"""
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
            H.settle(pg, 800)
            pg.evaluate("[...document.querySelectorAll('tr.dci-row [data-act=row-open], tr.dci-row .dci-row-open')].forEach(b => b.click())")
            H.settle(pg, 400)
            g = pg.evaluate(ROWS)
            for k in [c[0] for c in CREDITS]:
                print('  ', k, g.get(k))
            one = lambda k: (g.get(k) or [{}])[0]
            results.append(one('Eng Ann').get('type') == 'engineer' and one('Eng Ann').get('flags') == ['assistant']
                           and one('Mix Ann').get('type') == 'mix' and one('Mix Ann').get('flags') == ['assistant']
                           and one('Arr Co').get('type') == 'arranger' and one('Arr Co').get('flags') == ['co']
                           and one('Arr Br').get('type') == 'arranger' and one('Arr Br').get('flags') == ['co'] and not one('Arr Br').get('prim')
                           and one('Prod As').get('type') == 'producer' and one('Prod As').get('flags') == ['assistant'] and not one('Eng Ann').get('note'))
            arr = one('Arr As')
            pg.click('[data-act=preview]') if pg.locator('[data-act=preview]').count() else None
            H.settle(pg, 500)
            prev = pg.evaluate("[...document.querySelectorAll('.dci-preview li, [data-el=preview] li')].map(l => l.textContent.replace(/\\s+/g, ' ').trim()).filter(t => /Arr As/.test(t))")
            print('B)', arr, '| Vorschau:', prev)
            results.append(arr.get('type') == 'arranger' and arr.get('flags') == [] and arr.get('note') == 'MusicBrainz has no “assistant” and no role credit for this type: “assistant arranger” goes into the edit note.'
                           and any('edit note only: “assistant arranger”' in x for x in prev))
            ph = one('Photo As')
            # (3.39.6, review) a row added by hand: "Assistant Engineer", then typed as "engineer" – no "assistant" any more
            H.manual_open(pg)
            pg.fill('[data-f=manual-artist]', f'https://musicbrainz.org/artist/{MANUAL}')
            pg.fill('[data-f=manual-role]', 'Assistant Engineer')
            pg.locator('[data-act=add-manual]').evaluate('b => b.click()')
            H.wait_for(pg, "[...document.querySelectorAll('section.dci-group')].some(g => g.querySelector('.dci-gname strong').textContent.trim() === 'Man Ual')", 20)
            H.settle(pg, 400)
            man = lambda: (pg.evaluate(ROWS).get('Man Ual') or [{}])[0]
            m1 = man()
            pg.fill('section.dci-group:has(.dci-gname strong:text-is("Man Ual")) [data-f=role-text]', 'engineer')
            pg.press('section.dci-group:has(.dci-gname strong:text-is("Man Ual")) [data-f=role-text]', 'Tab')
            H.settle(pg, 600)
            m2 = man()
            print('C) Photo:', ph, '| von Hand:', m1, '→', m2)
            results.append(m1.get('type') == 'engineer' and m1.get('flags') == ['assistant'] and m2.get('type') == 'engineer' and m2.get('flags') == [] and not m2.get('note'))
            results.append(ph.get('type') == 'photography' and ph.get('flags') == [] and ph.get('credit') == 'assistant photographer'
                           and ph.get('note') == 'MusicBrainz has no “assistant” for this type: credited “assistant photographer”.')
            print('Fehler:', errs)
            results.append(not errs)
            b.close()
    finally:
        H.discogs_release = orig
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_voices():
    """Credits Importer 3.39.5 (collected items K-3 – K-5).
    A) "Countertenor" → vocal "countertenor vocals" without role credit (until 3.39.4 an unknown instrument); "Vocals [Tenor]" →
       "tenor vocals", no role credit "tenor".
    B) "Liner Notes [Translation]" → liner notes with "translator" ticked, no role credit.
    C) "Creative Direction" for the release → the release group, creative direction (until 3.39.4 art direction on the release);
       for track 2 only → creative direction on that recording; no role credit (also not in the edit note).
    D) (3.39.6, review) "Assistant Creative Director": creative direction has no "assistant" – "assistant creative director" into the
       edit note (until then nothing, though the row said so); "Directed By" answered creative direction: on the release group (Q003;
       until then on the release, where MusicBrainz has no such type)."""
    H.attr(9601, 'countertenor vocals', 3, 3)
    H.attr(9602, 'tenor vocals', 3, 3)
    H.attr(1018, 'translator', 1018)
    H.LTS[24]['attributes']['1018'] = {'min': 0, 'max': None}
    H.lt(9511, H.uid('1a1a1a1a', 9511), 'creative direction', 'artist', 'recording', (1,))
    H.lt(9512, H.uid('1a1a1a1a', 9512), 'creative direction', 'artist', 'release_group', (1,))
    H.lt(9513, H.uid('1a1a1a1a', 9513), 'art direction', 'artist', 'release', (1, 526))
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    CREDITS = [('Counter Man', 'Countertenor', 3401, ''), ('Voc Ten', 'Vocals [Tenor]', 3402, ''), ('Liner Tr', 'Liner Notes [Translation]', 3403, ''),
               ('Cre Dir', 'Creative Direction', 3404, ''), ('Cre Trk', 'Creative Direction', 3405, '2'), ('Cre As', 'Assistant Creative Director', 3406, ''),
               ('Dir Ed', 'Directed By', 3407, '')]
    for n, _r, i, _t in CREDITS:
        H.ARTISTS[i] = (H.uid('dddddddd', i - 3100), n)
    orig = H.discogs_release

    def rel():
        d = orig()
        d['extraartists'] = [{'name': n, 'anv': '', 'role': r, 'tracks': t, 'id': i, 'join': ''} for n, r, i, t in CREDITS]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d

    H.discogs_release = rel
    ROWS = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(),
      [...g.querySelectorAll('tr.dci-row')].map(r => ({ type: ((r.querySelector('[data-f=type]') || {}).selectedOptions || [])[0]?.dataset.name || '',
        level: ([...r.querySelectorAll('[data-act=level][aria-pressed=true]')][0] || { dataset: {} }).dataset.level || '',
        flags: [...r.querySelectorAll('input[data-f=flag]:checked')].map(x => x.value), credit: (r.querySelector('[data-f=role-credit]') || {}).value ?? null,
        prim: (r.querySelector('[data-f=primary]') || {}).value || '' }))])))()"""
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
            H.settle(pg, 800)
            pg.evaluate("[...document.querySelectorAll('tr.dci-row [data-act=row-open], tr.dci-row .dci-row-open')].forEach(b => b.click())")
            H.settle(pg, 400)
            g = pg.evaluate(ROWS)
            for k in [c[0] for c in CREDITS]:
                print('  ', k, g.get(k))
            one = lambda k: (g.get(k) or [{}])[0]
            results.append(one('Counter Man').get('type') == 'vocal' and one('Counter Man').get('prim') == 'countertenor vocals' and not one('Counter Man').get('credit')
                           and one('Voc Ten').get('prim') == 'tenor vocals' and not one('Voc Ten').get('credit'))
            results.append(one('Liner Tr').get('type') == 'liner notes' and one('Liner Tr').get('flags') == ['translator'] and not one('Liner Tr').get('credit'))
            pg.click('[data-act=preview]') if pg.locator('[data-act=preview]').count() else None
            H.settle(pg, 500)
            prev = pg.evaluate("[...document.querySelectorAll('.dci-preview li, [data-el=preview] li')].map(l => l.textContent.replace(/\\s+/g, ' ').trim()).filter(t => /Cre /.test(t))")
            print('C) Vorschau:', prev)
            results.append(one('Cre Dir').get('type') == 'creative direction' and one('Cre Dir').get('level') == 'release_group'
                           and one('Cre Trk').get('type') == 'creative direction' and one('Cre Trk').get('level') == 'recording'
                           and prev and not any('edit note' in x for x in prev if x.startswith('Cre Dir') or x.startswith('Cre Trk')))
            # D)
            note = pg.evaluate("(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Cre As'); const n = g && g.querySelector('.dci-prefix-note'); return n ? n.textContent.replace(/\\s+/g, ' ').replace(/ S065$/, '').trim() : ''; })()")
            pg.evaluate("(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Dir Ed'); [...g.querySelectorAll('[data-act=type-pick]')].find(b => b.textContent.trim() === 'creative direction').click(); })()")
            H.settle(pg, 500)
            de = (pg.evaluate(ROWS).get('Dir Ed') or [{}])[0]
            print('D) Cre As:', note, '| Vorschau:', [x for x in prev if x.startswith('Cre As')], '| Dir Ed:', de)
            results.append(note == 'MusicBrainz has no “assistant” and no role credit for this type: “assistant creative director” goes into the edit note.'
                           and any('edit note only: “assistant creative director”' in x for x in prev) and de.get('type') == 'creative direction' and de.get('level') == 'release_group')
            print('Fehler:', errs)
            results.append(not errs)
            b.close()
    finally:
        H.discogs_release = orig
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_companyperson():
    """Credits Importer 3.39.6 (collected item K-6, rule S066; Q-l, Q-v): roles of "Companies, etc." Discogs gives a person.
    A) "Mixed At" → mix, "Recorded At" → recording engineer, "Mastered At" → mastering (on the release) – the person who did it, the row
       says so (until 3.39.5 unknown instruments); no place entry.
    B) "Pressed By", "Distributed By" → left out (Skip), the row says that MusicBrainz has no such relationship for a person;
       "Licensed From" stays licensor (R093)."""
    H.lt(9520, H.uid('1a1a1a1a', 9520), 'licensor', 'artist', 'release', ())
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    CREDITS = [('Mix Pers', 'Mixed At', 3501), ('Rec Pers', 'Recorded At', 3502), ('Mas Pers', 'Mastered At', 3503),
               ('Press Pers', 'Pressed By', 3504), ('Dist Pers', 'Distributed By', 3505), ('Lic Pers', 'Licensed From', 3506)]
    for n, _r, i in CREDITS:
        H.ARTISTS[i] = (H.uid('dddddddd', i - 3100), n)
    orig = H.discogs_release

    def rel():
        d = orig()
        d['extraartists'] = [{'name': n, 'anv': '', 'role': r, 'tracks': '', 'id': i, 'join': ''} for n, r, i in CREDITS]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d

    H.discogs_release = rel
    ROWS = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(),
      { place: g.className.includes('dci-kind-place'), rows: [...g.querySelectorAll('tr.dci-row')].map(r => ({ type: ((r.querySelector('[data-f=type]') || {}).selectedOptions || [])[0]?.dataset.name || '',
        level: ([...r.querySelectorAll('[data-act=level][aria-pressed=true]')][0] || { dataset: {} }).dataset.level || '',
        notes: [...r.querySelectorAll('.dci-note')].map(n => n.textContent.trim()) })) }])))()"""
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
            H.settle(pg, 800)
            pg.evaluate("[...document.querySelectorAll('tr.dci-row [data-act=row-open], tr.dci-row .dci-row-open')].forEach(b => b.click())")
            H.settle(pg, 400)
            g = pg.evaluate(ROWS)
            for k in [c[0] for c in CREDITS]:
                print('  ', k, g.get(k))
            one = lambda k: ((g.get(k) or {}).get('rows') or [{}])[0]
            at = lambda k: any('read as what the person did' in n for n in one(k).get('notes', []))
            results.append(one('Mix Pers').get('type') == 'mix' and one('Rec Pers').get('type') in ('recording', 'engineer')
                           and one('Mas Pers').get('type') == 'mastering' and one('Mas Pers').get('level') == 'release'
                           and all(at(k) for k in ('Mix Pers', 'Rec Pers', 'Mas Pers')) and not any((g.get(k) or {}).get('place') for k in ('Mix Pers', 'Rec Pers', 'Mas Pers')))
            skip = lambda k: one(k).get('level') == 'skip' and any('MusicBrainz has no such relationship for a person' in n for n in one(k).get('notes', []))
            results.append(skip('Press Pers') and skip('Dist Pers') and one('Lic Pers').get('type') == 'licensor')
            print('Fehler:', errs)
            results.append(not errs)
            b.close()
    finally:
        H.discogs_release = orig
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_listkeys():
    """Credits Importer 3.39.6 (collected item K-13): the words of the tables T001 (instrument spellings) and T058 (words offered as
    instruments) as changed by an imported file – in capitals ("Lap Steel2") – are found (in Node, with the changes in the storage)."""
    import subprocess
    node = r"""
const changes = process.argv[2];
global.localStorage = { getItem: (k) => (k === 'dci-mapping-changes' ? changes : null), setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const r = m.mapRole('Lap Steel2', []);
console.log(JSON.stringify({ cands: r.primaryCands }));
"""
    own = {'rules': {}, 'lists': {'T001': {'add': [['Lap Steel2', ['lap steel guitar']]]}}}
    out = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(own)], capture_output=True, text=True)
    print('A)', out.returncode, out.stdout.strip(), out.stderr.strip()[-300:])
    r = json.loads(out.stdout) if out.returncode == 0 else {}
    results = ['lap steel guitar' in (r.get('cands') or [])]
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_toys():
    """Credits Importer 3.39.7 (Q-j, Q-ac; list T058): Discogs "Toys" asks "as which one?" – percussion “toys” · electronic instruments
    “toys” · other instruments “toys”; "Found Objects" – percussion “found objects” · other instruments “found objects”."""
    for i, n in ((9701, 'percussion'), (9702, 'electronic instruments'), (9703, 'other instruments')):
        H.attr(i, n, 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    CREDITS = [('Toy Man', 'Toys', 3601), ('Obj Man', 'Found Objects', 3602)]
    for n, _r, i in CREDITS:
        H.ARTISTS[i] = (H.uid('dddddddd', i - 3100), n)
    orig = H.discogs_release

    def rel():
        d = orig()
        d['extraartists'] = [{'name': n, 'anv': '', 'role': r, 'tracks': '', 'id': i, 'join': ''} for n, r, i in CREDITS]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d

    H.discogs_release = rel
    ASK = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      const d = g && g.querySelector('.dci-instr-guess'); return d ? [d.textContent.replace(/\\s+/g, ' ').trim().split(' – ')[1] || '', [...d.querySelectorAll('button')].map(b => b.textContent.trim())] : null; }"""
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
            H.settle(pg, 800)
            pg.evaluate("[...document.querySelectorAll('tr.dci-row [data-act=row-open], tr.dci-row .dci-row-open')].forEach(b => b.click())")
            H.settle(pg, 400)
            t, o = pg.evaluate(ASK, 'Toy Man'), pg.evaluate(ASK, 'Obj Man')
            print('Toys:', t, '| Found Objects:', o)
            results.append(t is not None and t[1][:3] == ['percussion “toys”', 'electronic instruments “toys”', 'other instruments “toys”']
                           and o is not None and o[1][:2] == ['percussion “found objects”', 'other instruments “found objects”'])
            print('Fehler:', errs)
            results.append(not errs)
            b.close()
    finally:
        H.discogs_release = orig
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_oldfile():
    """Credits Importer 3.39.2 (review of block AU): a mapping file of an older version – without the lists T058 (INSTRUMENT_ASK)
    and T059 (TEXT_REGIONS), as when the script is installed before its file – with changes of your own to lists (also to T058 and
    T059): the script loads (the lists empty), "Ambisonic recordings by RR 2022-2025 Pacific coast" reads the field recordist and
    names "Pacific coast" as not recognized (no region); a change to T059 brings the region back. (3.40.5) A file whose T059 is a list
    of words (3.40.4): the region read. In Node, with the files copied."""
    import shutil
    import subprocess
    import tempfile
    node = r"""
const changes = process.argv[2];
global.localStorage = { getItem: (k) => (k === 'dci-mapping-changes' ? changes : null), setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const isRole = (phrase) => { const p = m.parseRoleNotation(phrase)[0]; if (!p || !p.base) return false; const r = m.mapRole(p.base, p.mods); return !!(r.rule && r.rule !== 'R096' && !r.fallback); };
const r = m.SOURCES.text.parse('Ambisonic recordings by RR 2022-2025 Pacific coast', { isRole, isCompanyRole: (x) => /recorded in/i.test(x), resolveTracks: () => null, artistNames: ['Robert Rich'] });
console.log(JSON.stringify({ credits: r.credits.map((c) => [c.who.name, c.role]), companies: r.companies.map((c) => [c.who.name, c.role]), unrec: r.unrecognized }));
"""
    results = []
    with tempfile.TemporaryDirectory() as d:
        root = H.ROOT
        for f in ('mb-vibecode-credits-importer.user.js', 'mb-vibecode-credits-importer-languages.json'):
            shutil.copy(root / f, os.path.join(d, f))
        mp = json.load(open(root / 'mb-vibecode-credits-importer-mapping.json', encoding='utf-8'))
        del mp['INSTRUMENT_ASK'], mp['TEXT_REGIONS']
        json.dump(mp, open(os.path.join(d, 'mb-vibecode-credits-importer-mapping.json'), 'w', encoding='utf-8'), ensure_ascii=False)
        run = lambda ch: subprocess.run(['node', '-e', node, os.path.join(d, 'mb-vibecode-credits-importer.user.js'), json.dumps(ch)], capture_output=True, text=True)
        own = {'rules': {}, 'lists': {'T001': {'add': [['lapsteel', ['lap steel guitar']]]}, 'T058': {'add': [['Toys', ['percussion']]]}}}
        a = run(own)
        print('A) ohne T058/T059, eigene Listen:', a.returncode, a.stdout.strip()[:300], a.stderr.strip()[-300:])
        ra = json.loads(a.stdout) if a.returncode == 0 else {}
        results.append(ra.get('credits') == [['Robert Rich', 'Field Recordings By']] and not ra.get('companies')
                       and any('Pacific coast' in u for u in ra.get('unrec', [])))
        own['lists']['T059'] = {'add': ['Pacific Coast']}
        b = run(own)
        rb = json.loads(b.stdout) if b.returncode == 0 else {}
        print('B) T059 selbst ergänzt:', b.returncode, b.stdout.strip()[:300], b.stderr.strip()[-300:])
        results.append(rb.get('companies') == [['Pacific Coast', 'Recorded In']] and not rb.get('unrec'))
        # (3.40.5, Z-RG) a mapping file of 3.40.4 – T059 a list of words: the region read as before
        mp['TEXT_REGIONS'] = ['Pacific Coast', 'West Coast']
        json.dump(mp, open(os.path.join(d, 'mb-vibecode-credits-importer-mapping.json'), 'w', encoding='utf-8'), ensure_ascii=False)
        c = run({'rules': {}, 'lists': {}})
        rc = json.loads(c.stdout) if c.returncode == 0 else {}
        print('C) T059 als Wortliste (3.40.4):', c.returncode, c.stdout.strip()[:300], c.stderr.strip()[-300:])
        results.append(rc.get('companies') == [['Pacific Coast', 'Recorded In']] and not rc.get('unrec'))
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_dbr():
    """Credits Importer 3.58.0 (collected item Z-DBR, rule S084): a Discogs detail in brackets that describes an instrument comes before it.
    A) "Piano [Acoustic]" → piano credited "acoustic piano" (marked); "Piano [Acoustic Piano]" → "acoustic piano" (not "acoustic piano piano";
       nothing shorter to give back: not marked); "Guitar [Acoustic]" → acoustic guitar (MusicBrainz has it: no role credit); "Bass [Electric]"
       → electric bass guitar credited "electric bass" (as before); "Vocals [Backing]" → background vocals credited "backing vocals" (marked;
       before: "vocals"); "Synthesizer [Moog]" keeps "Moog" (a make), "Piano [Electric, Muted]" its two details.
    B) A click on the marked role credit gives Discogs's short form "acoustic" (no longer marked); (review) typed in first, a click keeps
       what was typed.
    C) Rule S084 off: "Piano [Acoustic]" credited "acoustic" (as before)."""
    orig = H.discogs_release
    ROLES = ['Piano [Acoustic]', 'Guitar [Acoustic]', 'Bass [Electric]', 'Vocals [Backing]', 'Synthesizer [Moog]', 'Piano [Electric, Muted]']

    def rel():
        d = orig()
        d['extraartists'] += [{'name': 'Keys Guy', 'anv': '', 'role': ', '.join(ROLES), 'tracks': '', 'id': 3003, 'join': ''},
                              {'name': 'Drum Guy', 'anv': '', 'role': 'Piano [Acoustic Piano]', 'tracks': '', 'id': 3004, 'join': ''}]
        return d
    ROWS = """[...document.querySelectorAll('[data-group] tr.dci-row')]
      .map(tr => { const v = (f) => { const e = tr.querySelector('[data-f=' + f + ']'); return e ? (e.tagName === 'SELECT' ? (e.options[e.selectedIndex] || {}).text : e.value) : '-'; };
        const c = tr.querySelector('[data-f=role-credit]');
        return [tr.querySelector('.dci-drole').dataset.raw.trim(), v('primary'), v('role-credit'), !!(c && c.classList.contains('dci-rc-dbr')), tr.dataset.row]; })"""
    H.discogs_release = rel
    results = []

    def run(off):
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            if off:
                pg.evaluate("localStorage.setItem('dci-rules-off', JSON.stringify(['S084']))")
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.settle(pg, 600)
            rows = {r[0]: r for r in pg.evaluate(ROWS) if r[0] in ROLES + ['Piano [Acoustic Piano]', 'Piano [Electric]', 'Piano [Muted]']}
            after = None
            if not off and rows.get('Piano [Acoustic]'):
                pg.click(f'tr[data-row="{rows["Piano [Acoustic]"][4]}"] [data-f=role-credit]'); H.settle(pg, 300)
                after = [r for r in pg.evaluate(ROWS) if r[0] == 'Piano [Acoustic]']
                # (review) typed in, then clicked: what was typed stays
                if rows.get('Vocals [Backing]'):
                    f = f'tr[data-row="{rows["Vocals [Backing]"][4]}"] [data-f=role-credit]'
                    pg.fill(f, 'backing vocals (choir)'); H.settle(pg, 200)
                    pg.click(f); H.settle(pg, 300)
                    after += [r for r in pg.evaluate(ROWS) if r[0] == 'Vocals [Backing]']
            b.close()
            return rows, after, errs

    rows, after, errs = run(False)
    for k, r in rows.items():
        print('  ', r[:4])
    g = lambda k: tuple(rows[k][1:4]) if k in rows else None
    results.append(g('Piano [Acoustic]') == ('piano', 'acoustic piano', True) and g('Piano [Acoustic Piano]') == ('piano', 'acoustic piano', False)
                   and g('Guitar [Acoustic]') == ('acoustic guitar', '', False) and g('Bass [Electric]') == ('electric bass guitar', 'electric bass', False)
                   and g('Vocals [Backing]') == ('background vocals', 'backing vocals', True) and g('Synthesizer [Moog]')[1:] == ('Moog', False)
                   and g('Piano [Electric, Muted]') == ('piano', 'electric, muted', False) and not errs)
    print('B) nach dem Klick:', after)
    results.append(bool(after) and after[0][2] == 'acoustic' and after[0][3] is False and len(after) == 2 and after[1][2] == 'backing vocals (choir)' and after[1][3] is False)
    rows2, _, _ = run(True)
    print('C) aus:', rows2.get('Piano [Acoustic]'))
    results.append(rows2.get('Piano [Acoustic]', [None, None, None, None])[2] == 'acoustic')
    H.discogs_release = orig
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_coverdetail():
    """Credits Importer 3.62.0 (collected item Z-CVA, rule S090), in Node: "Cover [detail]" – "[Cover Art]" and "[Art]" artwork credited
    "cover art" (until 3.61.0 "cover"); "[Painting]", "[Cover Painting]" illustration, "[Photo]" photography – no credit; "[Layout]"
    design credited "layout"; "[Collage]" artwork credited "cover collage"; "Cover" alone as before ("cover"); "Cover [Design]" as S037
    ("cover design"). Rule S090 off: "[Cover Art]" credited "cover" again.
    (3.62.0, review) "[Photo By]", "[Photographs]" photography, "[Graphic Design]" design – no credit; "[Painting, Layout]" (two types)
    artwork credited "cover painting, layout". In the dashboard: the row "Cover [Photo]" photography without a role credit (not
    "cover"; until 3.61.0 "cover photo"), "Cover [Layout]" design credited "layout"."""
    import subprocess
    node = r"""
const off = process.argv[2] === 'off';
global.localStorage = { getItem: (k) => (k === 'dci-rules-off' && off ? JSON.stringify(['S090']) : null), setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const out = {};
for (const s of ['Cover [Cover Art]', 'Cover [Art]', 'Cover [Painting]', 'Cover [Cover Painting]', 'Cover [Photo]', 'Cover [Layout]', 'Cover [Collage]', 'Cover', 'Cover [Design]',
  'Cover [Photo By]', 'Cover [Photographs]', 'Cover [Graphic Design]', 'Cover [Painting, Layout]']) {
  const p = m.parseRoleNotation(s)[0];
  const r = m.mapRole(p.base, p.mods);
  out[s] = [r.types[0], r.credit];
}
console.log(JSON.stringify(out));
"""
    res = {}
    for k in ('on', 'off'):
        o = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), k], capture_output=True, text=True)
        res[k] = json.loads(o.stdout) if o.returncode == 0 else {'err': o.stderr[-300:]}
        print(k, res[k])
    want = {'Cover [Cover Art]': ['artwork', 'cover art'], 'Cover [Art]': ['artwork', 'cover art'], 'Cover [Painting]': ['illustration', ''],
            'Cover [Cover Painting]': ['illustration', ''], 'Cover [Photo]': ['photography', ''], 'Cover [Layout]': ['design', 'layout'],
            'Cover [Collage]': ['artwork', 'cover collage'], 'Cover': ['artwork', 'cover'], 'Cover [Design]': ['design', 'cover design'],
            'Cover [Photo By]': ['photography', ''], 'Cover [Photographs]': ['photography', ''], 'Cover [Graphic Design]': ['design', ''],
            'Cover [Painting, Layout]': ['artwork', 'cover painting, layout']}
    results = [res['on'] == want, res['off'].get('Cover [Cover Art]') == ['artwork', 'cover']]
    if res['on'] != want:
        print('   anders:', {k: (res['on'].get(k), v) for k, v in want.items() if res['on'].get(k) != v})
    orig = H.discogs_release

    def rel():
        d = orig()
        d['extraartists'] += [{'name': 'Keys Guy', 'anv': '', 'role': 'Cover [Photo]', 'tracks': '', 'id': 3003, 'join': ''},
                              {'name': 'Photo Guy', 'anv': '', 'role': 'Cover [Layout]', 'tracks': '', 'id': 3006, 'join': ''}]
        return d
    H.discogs_release = rel
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 600)
        rows = dict(pg.evaluate("""[...document.querySelectorAll('[data-group] tr.dci-row')].filter(tr => /^Cover/.test(tr.querySelector('.dci-drole').dataset.raw.trim()))
          .map(tr => [tr.querySelector('.dci-drole').dataset.raw.trim(), (tr.querySelector('[data-f=role-credit]') || {}).value])"""))
        b.close()
    H.discogs_release = orig
    print('Dashboard:', rows)
    results.append(rows.get('Cover [Photo]') == '' and rows.get('Cover [Layout]') == 'layout' and not errs)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_perfhints():
    """Credits Importer 3.62.0 (collected item Z-PDT, review), in Node: the words of a performance date (DATE_HINTS) – "Performed in St.
    Ann's Church … on February 22nd, 2018" and "Recorded live in Berlin, 12 May 2005" are performance; a premiere ("First performed
    12 May 1923", "Uraufgeführt am 12. Mai 1923") and a rights line ("Performance rights society GEMA 2004") are not (until the review
    of 3.62.0 all three performance)."""
    import subprocess
    node = r"""
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const out = {};
for (const t of ["Performed in St. Ann's Church, Dublin, Ireland on February 22nd, 2018.", 'Recorded live in Berlin, 12 May 2005',
  'First performed 12 May 1923.', 'Uraufgeführt am 12. Mai 1923.', 'Performance rights society GEMA 2004']) out[t] = m.findDates(t).map((x) => x.hint || '');
console.log(JSON.stringify(out));
"""
    o = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js')], capture_output=True, text=True)
    res = json.loads(o.stdout) if o.returncode == 0 else {}
    print(res or o.stderr[-300:])
    v = list(res.values())
    results = [len(v) == 5 and v[0] == ['performance'] and v[1] == ['performance'] and all(x and 'performance' not in x for x in v[2:])]
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_dedphrases():
    """Credits Importer 3.67.0 (collected item Z-DED, rule S097), in Node: the dedications of a text – "dedicated to A and B" (two),
    "In memory of", "In Memoriam:", "Homage To", "gewidmet" (after the name too), "In Erinnerung an", "Hommage an" (dedicated to);
    "A tribute to" (tribute to); "For Cecil Taylor" only as a line of its own ("Recorded for the BBC." not); "to my mother" none;
    titles: "Odes And Meditations For Cecil Taylor" a tribute, "Music For Airports" (one word) from 3.206.0 on a surname (S402) – kept only
    when artists of that name wrote works of the release (runDedications), none here.
    (review) The name ends where its capitals end ("… who passed away", a new line); "Simon & Garfunkel" one name; "the memory of", "the late
    great"; the last "For" of a title; "Sonata For Violin And Piano", "Walking To New Orleans", a track "In Memory Of Elizabeth Reed",
    "meinem Vater gewidmet", "FOR PROMOTION ONLY": none."""
    import subprocess
    node = r"""
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const cases = [['This album is dedicated to Ornette Coleman and Don Cherry.', {}], ['In memory of Peter Kowald (1944–2002).', {}], ['Dedicated to my mother.', {}],
  ['A tribute to Cecil Taylor, recorded live.', {}], ['Peter Brötzmann gewidmet.', {}], ['In Erinnerung an Peter Kowald', {}], ['Hommage an Albert Ayler', {}],
  ['Recorded for the BBC.\nFor Cecil Taylor\nThanks for listening.', {}], ['Odes And Meditations For Cecil Taylor', { title: true }], ['Music For Airports', { title: true }],
  ['In Memoriam: Don Cherry', {}], ['Homage To Monk', {}],
  ['Dedicated to Cecil Taylor who passed away in 2018.', {}], ['Dedicated to Cecil Taylor\nRecorded At Loft, Cologne', {}], ['A tribute to Simon & Garfunkel.', {}],
  ['Dedicated to the memory of Peter Kowald.', {}], ['A tribute to the late great Sun Ra.', {}], ['Songs To Sing For Cecil Taylor', { title: true }],
  ['Sonata For Violin And Piano', { title: true }], ['Walking To New Orleans', { title: true }], ['In Memory Of Elizabeth Reed', { title: true, phrases: false, titleKind: 'dedicated' }],
  ['Dieses Album ist meinem Vater gewidmet.', {}], ['FOR PROMOTION ONLY', {}]];
console.log(JSON.stringify(cases.map(([t, o]) => m.findDedications(t, o).map((d) => [d.kind, d.name, d.phrase]))));
"""
    o = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js')], capture_output=True, text=True)
    res = json.loads(o.stdout) if o.returncode == 0 else o.stderr[-300:]
    print(res)
    D, T = 'dedicated', 'tribute'
    want = [[[D, 'Ornette Coleman', 'dedicated to'], [D, 'Don Cherry', 'dedicated to']], [[D, 'Peter Kowald', 'In memory of']], [],
            [[T, 'Cecil Taylor', 'A tribute to']], [[D, 'Peter Brötzmann', 'gewidmet']], [[D, 'Peter Kowald', 'In Erinnerung an']], [[D, 'Albert Ayler', 'Hommage an']],
            [[D, 'Cecil Taylor', 'For']], [[T, 'Cecil Taylor', 'For']], [[T, 'Airports', 'For']], [[D, 'Don Cherry', 'In Memoriam']], [[D, 'Monk', 'Homage To']],
            [[D, 'Cecil Taylor', 'Dedicated to']], [[D, 'Cecil Taylor', 'Dedicated to']], [[T, 'Simon & Garfunkel', 'A tribute to']],
            [[D, 'Peter Kowald', 'Dedicated to the memory of']], [[T, 'Sun Ra', 'A tribute to']], [[T, 'Cecil Taylor', 'For']], [], [], [], [], []]
    results = [res == want]
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_dedforphrases():
    """Credits Importer 3.71.0 (collected item Z-DED2, rule S107; review), in Node: "for …" within a sentence.
    Found: "This record is for Cecil Taylor", "Song Two was composed for Ireland" (the work only), "A song for Ireland", "für Peter Kowald",
    "Für Peter Kowald komponiert" (the work), "For Cecil Taylor (1929–2018)" at the start of a line, "Also for Peter Kowald" after a
    sentence of thanks, "for Peter Kowald and Fred Anderson" (two).
    None: a production anywhere before "for" ("Recorded live at the Loft for …"), "Bonus track for Japan", a list with commas
    ("for Germany, Austria and Switzerland"), "for Japan only", a title in quotes or with capitals ("Music For Airports"), "für Kinder"
    (one word after "für"), "Für Peter Kowald aufgenommen", "Not for Promotional Use"; titles: not read so ("Songs To Sing For Cecil Taylor"
    a tribute by the title's rule, "Sonata For Violin And Piano" none)."""
    import subprocess
    node = r"""
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const cases = [['This record is for Cecil Taylor. Song Two was composed for Ireland. Mixed for Sony. Thanks for Bass Man.', {}],
  ['Recorded live at the Loft for Peter Kowald.', {}], ['Bonus track for Japan.', {}], ['Released for Germany, Austria and Switzerland.', {}],
  ['This version is for Japan only.', {}], ['A song for Ireland.', {}], ['We love "Music For Airports" by Eno.', {}], ['They love Music For Airports.', {}],
  ['Ein Lied für Kinder.', {}], ['Dieses Album ist für Peter Kowald.', {}], ['Für Peter Kowald aufgenommen.', {}], ['Für Peter Kowald komponiert.', {}],
  ['For Cecil Taylor (1929–2018)', {}], ['Not for Promotional Use.', {}], ['Songs To Sing For Cecil Taylor', { title: true }],
  ['Sonata For Violin And Piano', { title: true }], ['Many thanks to Bob. Also for Peter Kowald, who helped.', {}],
  ['This one is for Peter Kowald and Fred Anderson.', {}]];
console.log(JSON.stringify(cases.map(([t, o]) => m.findDedications(t, o).map((d) => [d.kind, d.name, !!d.viaFor, !!d.workOnly]))));
"""
    o = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js')], capture_output=True, text=True)
    res = json.loads(o.stdout) if o.returncode == 0 else o.stderr[-300:]
    print(res)
    # ([3.276.0] S721: "composed for …", "… komponiert" – the kind "composed")
    D, T, C = 'dedicated', 'tribute', 'composed'
    want = [[[D, 'Cecil Taylor', True, False], [C, 'Ireland', True, True]], [], [], [], [], [[D, 'Ireland', True, False]], [], [], [],
            [[D, 'Peter Kowald', True, False]], [], [[C, 'Peter Kowald', True, True]], [[D, 'Cecil Taylor', True, False]], [],
            [[T, 'Cecil Taylor', False, False]], [], [[D, 'Peter Kowald', True, False]], [[D, 'Peter Kowald', True, False], [D, 'Fred Anderson', True, False]]]
    results = [res == want]
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_photoname():
    """Credits Importer 3.63.0 (collected item Z-PHN, rule S091): a photographer named in the detail of a photography credit.
    A) "Photography By [Bass Man]" (Bass Man the artist of the release) → photography credited "Bass Man" (until 3.62.0 "bass man");
       "Photography By [Bass Man photographs by]" → "Bass Man" too; "Photography By [Back Cover]" as before; (review) "[Drum Guy photos]"
       – the drummer of the release, not its artist – "Drum Guy" (with the name the entry has in MusicBrainz).
    B) Rule S091 off: "bass man" as before.
    A2) (3.73.0, Z-PHN2) several people photographed: "[Bass Man & Drum Guy]" credited "Bass Man & Drum Guy"; "[Bass Man, Jane van der
       roe and Drum Guy]" → "Bass Man, Jane van der Roe and Drum Guy" (one name known: the others proper names, particles small); none
       known ("[Nobody Known & Somebody Else]"): in small letters as before."""
    orig = H.discogs_release
    # (the release artist: "Bass Man" – an artist the fixtures know, as Barry Guy for Discogs 13172763)
    H.RELEASE_AC[:] = [(H.ARTISTS[3001][0], 'Bass Man', 'Bass Man', '')]

    def rel():
        d = orig()
        d['extraartists'] += [{'name': 'Keys Guy', 'anv': '', 'role': 'Photography By [Bass Man]', 'tracks': '', 'id': 3003, 'join': ''},
                              {'name': 'Photo Guy', 'anv': '', 'role': 'Photography By [Bass Man photographs by]', 'tracks': '', 'id': 3006, 'join': ''},
                              {'name': 'Drum Guy', 'anv': '', 'role': 'Photography By [Back Cover]', 'tracks': '', 'id': 3005, 'join': ''},
                              {'name': 'Bob Producer', 'anv': '', 'role': 'Photography By [Drum Guy photos]', 'tracks': '', 'id': 3005, 'join': ''},
                              # ([Z-PHN2] 3.73.0) several people photographed
                              {'name': 'Guitar Guy', 'anv': '', 'role': 'Photography By [Bass Man & Drum Guy]', 'tracks': '', 'id': 3002, 'join': ''},
                              {'name': 'Ann Rep', 'anv': '', 'role': 'Photography By [Bass Man, Jane van der roe and Drum Guy]', 'tracks': '', 'id': 3007, 'join': ''},
                              {'name': 'Writer W', 'anv': '', 'role': 'Photography By [Nobody Known & Somebody Else]', 'tracks': '', 'id': 3008, 'join': ''}]
        return d
    H.discogs_release = rel
    ROWS = """[...document.querySelectorAll('[data-group] tr.dci-row')].filter(tr => /Photography/.test(tr.querySelector('.dci-drole').dataset.raw))
      .map(tr => [tr.querySelector('.dci-drole').dataset.raw.trim(), (tr.querySelector('[data-f=role-credit]') || {}).value])"""
    results = []

    def run(off):
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            if off:
                pg.evaluate("localStorage.setItem('dci-rules-off', JSON.stringify(['S091']))")
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.settle(pg, 600)
            rows = dict(pg.evaluate(ROWS))
            b.close()
            return rows, errs

    rows, errs = run(False)
    print('A)', rows)
    results.append(rows.get('Photography By [Bass Man]') == 'Bass Man' and rows.get('Photography By [Bass Man photographs by]') == 'Bass Man'
                   and rows.get('Photography By [Back Cover]') not in ('Bass Man', None)
                   and rows.get('Photography By [Drum Guy photos]') == 'Drum Guy' and not errs)
    # ([Z-PHN2] 3.73.0) "Bass Man & Drum Guy" with the "&"; others written with a capital (particles small); none known: as before
    print('A2)', rows.get('Photography By [Bass Man & Drum Guy]'), '|', rows.get('Photography By [Bass Man, Jane van der roe and Drum Guy]'), '|',
          rows.get('Photography By [Nobody Known & Somebody Else]'))
    results.append(rows.get('Photography By [Bass Man & Drum Guy]') == 'Bass Man & Drum Guy'
                   and rows.get('Photography By [Bass Man, Jane van der roe and Drum Guy]') == 'Bass Man, Jane van der Roe and Drum Guy'
                   and rows.get('Photography By [Nobody Known & Somebody Else]') == 'nobody known & somebody else')
    rows2, _ = run(True)
    print('B)', rows2)
    results.append(rows2.get('Photography By [Bass Man]') == 'bass man')
    H.discogs_release = orig
    H.RELEASE_AC[:] = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_annrep():
    """Credits Importer 3.72.0 (collected item Z-TST): the former smoke/t_ar.py (until 3.71.0 compared with an old log), with its
    checks: "Ann Rep" (A&R) on the release group with the task "consultant"; staged: one "A&R" (1010) to the release group
    with task=consultant."""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        row = pg.locator('.dci-group').filter(has=pg.locator('.dci-gname', has_text='Ann Rep')).first.locator('tr.dci-row').first
        lv = [row.locator('[data-act=level][aria-pressed=true]').get_attribute('data-level'), row.locator('[data-f=role-credit]').input_value()]
        print('Ebene, Task-Feld:', lv)
        results.append(lv == ['release_group', 'consultant'])
        H.stage_click(pg, least=2500)
        ar = pg.evaluate("window.__dispatched.filter(a => a.newRelationshipState && a.newRelationshipState.linkTypeID === 1010).map(a => [a.newRelationshipState.entity0.name, a.newRelationshipState.entity1.entityType, (a.newRelationshipState.attributes ? a.newRelationshipState.attributes.__tree : []).map(x => x.typeName + '=' + (x.text_value || ''))])")
        print('Vorgemerkt:', ar, '| Fehler:', errs)
        results.append(ar == [['Ann Rep', 'release_group', ['task=consultant']]] and not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_z382():
    """Credits Importer 3.82.0 (collected items Z-DEDH, Z-YTW2; rules S123, S122), in Node.
    A) Dedications with a form of address (S123): "dedicated to Mr. Polo’s incredible explorations" with "Marco Polo’s journey" in the
       text – Marco Polo (until 3.81.0 none); "the memory of Dr. King" with "Martin Luther King" – Martin Luther King; "Mr. Smith" with
       John Smith and Paul Smith, or alone – the name as written (looked up as any other); "Cecil Taylor and Mr. Brown … James Brown" –
       both; (review) "Mr Bungle" stays; "Yesterday Marco Polo" – Marco Polo; "Conor O'Brien"; "Dr. Martin Luther King" without "Dr.".
    B) Lists of songs outside YouTube (S122, a quick switch, off): a pasted text "Setlist:" / three titles – no songs while it is off
       (the lines not recognized as before), the three songs with it on; (review) not for a release of many tracks, not below "Set:",
       no names with tracks in brackets. (3.133.0: S122 removed – the songs are read in any case.)"""
    import subprocess
    node = r"""
const on = process.argv[2] === 'on';
global.localStorage = { getItem: (k) => (on && k === 'dci-rules-off' ? JSON.stringify(['+S122']) : null), setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const ded = ['This album, dedicated to Mr. Polo’s incredible explorations, is the work of an old friend. Never before has Marco Polo’s journey been brought to life.',
  'Dedicated to the memory of Dr. King. Martin Luther King spoke.', 'Dedicated to Mr. Smith. John Smith and Paul Smith played.', 'Dedicated to Mr. Smith.',
  'Dedicated to Cecil Taylor and Mr. Brown, as told by James Brown.', 'Dedicated to Mr Bungle.', 'Dedicated to Mr. Polo. Yesterday Marco Polo came home.',
  "Dedicated to Mr. O'Brien. Conor O'Brien plays.", 'Dedicated to Dr. Martin Luther King.'].map((t) => m.findDedications(t).map((d) => d.name));
const ctx = { isRole: () => false, isCompanyRole: () => false, resolveTracks: () => null, artistNames: [], titleNames: [], songsOk: true };
const r = m.SOURCES.text.parse('Setlist:\nApproach to Anywhere\nNuska\nMelting Fish', ctx);
// ((review) not for a release of many tracks, not "Set:" alone, no names with tracks)
const many = m.SOURCES.text.parse('Setlist:\nApproach to Anywhere\nNuska\nMelting Fish', { ...ctx, songsOk: false }).songs;
const strict = ['Set:\nJohn Smith\nJane Roe', 'Songs:\nJohn Smith (1, 3)\nJane Roe (2)'].map((t) => m.SOURCES.text.parse(t, ctx).songs);
console.log(JSON.stringify({ ded, songs: r.songs, unrec: r.unrecognized.length, many, strict }));
"""
    out = {}
    for mode in ('off', 'on'):
        o = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), mode], capture_output=True, text=True)
        out[mode] = json.loads(o.stdout) if o.returncode == 0 else o.stderr[-400:]
        print(mode, out[mode])
    # ((review) none or two full names: the name as written – looked up as any other ("Mr Bungle", "Dr. Dre" are names))
    a = isinstance(out['off'], dict) and out['off']['ded'] == [['Marco Polo'], ['Martin Luther King'], ['Mr. Smith'], ['Mr. Smith'], ['Cecil Taylor', 'James Brown'],
                                                             ['Mr Bungle'], ['Marco Polo'], ["Conor O'Brien"], ['Martin Luther King']]
    # ([Z-QSNAMES] 3.133.0) S122 removed: the songs are read without a switch too
    b = isinstance(out['on'], dict) and out['off']['songs'] == ['Approach to Anywhere', 'Nuska', 'Melting Fish'] and out['on']['songs'] == ['Approach to Anywhere', 'Nuska', 'Melting Fish'] \
        and out['on']['many'] == [] and out['on']['strict'] == [[], []]
    print('Ergebnis:', 'OK' if a and b else 'FEHLER', [a, b])


def case_z384():
    """Credits Importer 3.84.0 (collected items Z-WPR, Z-BTW, Z-DEDN; rules S126 – S128, D007, D028), in Node – with the review's cases.
    A) Credits: "All tracks written, performed and recorded by X" – writer, performer, recording; "Music production, mix, mastering:
       X (Mindheal)" – the artist name Mindheal; (review) a bracket that is a voice, modifier, suffix, tracks ("(Tenor)", "(Acoustic)",
       "(Jr.)", "(II)", "(UK)", "(CD2)", "(A1-B2)") no artist name; a dedication inside a credit keeps the credit ("Piano: John Smith
       (dedicated to my wife)"); "Recording made at Abbey Road by X" a place as before; "Compositions arranged by X" keeps
       [Compositions] (from 3.94.0, Z-ARRL: "Arranged By" of the works – the compositions are no detail); a dedication without a name left out, not "not recognized".
    B) Areas: "composed and produced between … in Rzeszow, Poland" – composed in and produced in; (review) "written and recorded in
       2020 in Oslo, Norway" – recorded in and, from 3.179.0, written in (S313); no "?"; "… in Rzeszow Studio, Poland" – the studio produced at, no area "Rzeszow Studio".
    C) Dates: "between February 2025 and April 2026" one period for composition and production; (review) "Recorded at Abbey Road,
       produced by George Martin, 12 March 1969" stays Performance; "between April 2026 and February 2025" the earlier first;
       "entre febrero de 2025 y abril de 2026" one period."""
    import subprocess
    node = r"""
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const MAPJ = JSON.parse(require('fs').readFileSync(process.argv[1].replace(/\.user\.js$/, '-mapping.json'), 'utf8'));
const CRE = new RegExp(MAPJ.TEXT_COMPANY_RE.$re, MAPJ.TEXT_COMPANY_RE.$flags);
const INSTR = /^(piano|guitar|bass|drums|vocals|keys)$/i;
const isRole = (r) => { try { const p = m.parseRoleNotation(r)[0]; if (!p || !p.base) return false; const x = m.mapRole(p.base, p.mods); if (INSTR.test(p.base)) return true; return !!x && !!x.rule && x.rule !== 'R096' && !x.fallback; } catch (e) { return false; } };
const isCompanyRole = (r) => { try { return CRE.test(String(r).toLowerCase().trim()) && !!(m.mapCompanyRole(r).rule); } catch (e) { return false; } };
const ctx = { isRole, isCompanyRole, resolveTracks: () => null, artistNames: [], titleNames: [] };
const P = (t) => { const r = m.SOURCES.text.parse(t, ctx); return { cr: r.credits.map((c) => [c.who.name, c.role, c.aka || '']), co: r.companies.map((c) => [c.who.name, c.role]), un: r.unrecognized, ig: (r.ignored || []).map((x) => x.why) }; };
const texts = ['All tracks written, performed and recorded by Wojciech Stecko', 'Music production, mix, mastering: Wojciech Stecko (Mindheal)',
  'Vocals: John Smith (Tenor)', 'Guitar: John Smith (Acoustic)', 'Bass: John Smith (Jr.)', 'Bass: John Smith (II)', 'Vocals: John Smith (UK)', 'Vocals: John Smith (CD2)', 'Bass: John Smith (A1-B2)',
  'Piano: John Smith (dedicated to my wife)', 'Recording made at Abbey Road by John Smith', 'Compositions arranged by Max Mustermann', 'This album is dedicated to my lovely daughter and son.',
  'Tracks were composed and produced between February 2025 and April 2026 in Rzeszow, Poland.', 'Written and recorded in 2020 in Oslo, Norway.',
  'Composed and produced between February 2025 and April 2026 in Rzeszow Studio, Poland.'];
const dates = ['Tracks were composed and produced between February 2025 and April 2026 in Rzeszow, Poland.', 'Recorded at Abbey Road, produced by George Martin, 12 March 1969',
  'between April 2026 and February 2025', 'entre febrero de 2025 y abril de 2026'].map((t) => m.findDates(t).map((f) => [f.hint, f.hints.join('+'), m.formatDateValue(f.value)]));
console.log(JSON.stringify({ p: texts.map(P), dates }));
"""
    o = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js')], capture_output=True, text=True)
    out = json.loads(o.stdout) if o.returncode == 0 else None
    if not out:
        print(o.stderr[-600:])
        print('Ergebnis: FEHLER')
        return
    p, d = out['p'], out['dates']
    for t, x in zip(range(len(p)), p):
        print('  ', t, x)
    print('  ', d)
    ws = 'Wojciech Stecko'
    a = p[0]['cr'] == [[ws, 'Written By', ''], [ws, 'Performed By', ''], [ws, 'Recorded By', '']] and [c[2] for c in p[1]['cr']] == ['Mindheal'] * 3 \
        and all(x['cr'] and all(c[2] == '' for c in x['cr']) for x in p[2:9]) and p[9]['cr'] == [['John Smith', 'Piano', '']] \
        and p[10]['co'] == [['Abbey Road', 'Recorded At']] and p[11]['cr'] == [['Max Mustermann', 'Arranged By', '']] \
        and p[12]['un'] == [] and 'dedicationNoName' in p[12]['ig']
    b = p[13]['co'] == [['Rzeszow', 'Composed In'], ['Rzeszow', 'Produced In']] and p[13]['un'] == [] and p[14]['co'] == [['Oslo', 'Written In'], ['Oslo', 'Recorded In']] and p[14]['un'] == [] \
        and p[15]['co'] == [['Rzeszow Studio', 'Produced At']]
    c = d[0] == [['production', 'composition+production', '2025-02 – 2026-04']] and d[1][0][0] == 'performance' and d[2][0][2] == '2025-02 – 2026-04' \
        and d[3] == [['', '', '2025-02 – 2026-04']]
    print('Ergebnis:', 'OK' if a and b and c else 'FEHLER', [a, b, c])


def case_engtr3109():
    """Credits Importer 3.109.0 (collected item Z-ENGTR, Q007, R004): a translation from every source is asked – liner notes with the
    attribute translator taken at once (a suggestion), the lyrics on the works. Discogs: "English Translation" (Tr Eng), "Translated By
    [German]" (Tr De), "Übersetzung" for track 2 (Tr Ue), "Translation (French)" (Tr Fr).
    A) All four: liner notes on the release, "translator" ticked, no role credit (no language anywhere); the question stays with
       "liner notes (translator)", "translator (release)" ([3.311.0] S831) and "translator (works)" (until 3.108.0 only Bandcamp asked: translator on the works, "English
       Translation" not known).
    B) Tr Eng "translator (works)": a suggestion on every work (no tracks named), the reason in the tooltip; Tr Ue: set on track 2's
       work only; Tr Ue "liner notes (translator)" again in its column of the works matrix: back on the release.
    C) Staged: Tr De and Tr Fr liner notes with translator, without a role credit."""
    import copy
    lts0, attrs0 = copy.deepcopy(H.LTS), copy.deepcopy(H.ATTRS)
    linked0 = copy.deepcopy({k: H.LINKED.get(k) for k in ('link_type', 'link_attribute_type')})
    H.attr(1018, 'translator', 1018)
    H.LTS[24]['attributes']['1018'] = {'min': 0, 'max': None}
    H.lt(9531, H.uid('1a1a1a1a', 9531), 'translator', 'artist', 'work', (1,))
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    CREDITS = [('Tr Eng', 'English Translation', 3511, ''), ('Tr De', 'Translated By [German]', 3512, ''), ('Tr Ue', 'Übersetzung', 3513, '2'),
               ('Tr Fr', 'Translation (French)', 3514, '')]
    for n, _r, i, _t in CREDITS:
        H.ARTISTS[i] = (H.uid('dddddddd', i - 3100), n)
    orig = H.discogs_release

    def rel():
        d = orig()
        d['extraartists'] = [{'name': n, 'anv': '', 'role': r, 'tracks': t, 'id': i, 'join': ''} for n, r, i, t in CREDITS]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d

    H.discogs_release = rel
    ROWS = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(),
      { ask: [...g.querySelectorAll('.dci-type-ask [data-act=type-pick]')].map(b => b.textContent.replace(/\\s+/g, ' ').trim()),
        preset: !!g.querySelector('.dci-type-ask.dci-type-preset'),
        rows: [...g.querySelectorAll('tr.dci-row')].map(r => ({ type: ((r.querySelector('[data-f=type]') || {}).selectedOptions || [])[0]?.dataset.name || '',
        level: ([...r.querySelectorAll('[data-act=level][aria-pressed=true]')][0] || { dataset: {} }).dataset.level || '',
        flags: [...r.querySelectorAll('input[data-f=flag]:checked')].map(x => x.value), credit: (r.querySelector('[data-f=role-credit]') || {}).value ?? null }))}])))()"""
    COLS = """(() => { const out = {};
  document.querySelectorAll('.dci-matrix th[data-colhead]').forEach((th) => {
    const name = (th.querySelector('.dci-mx-colname .dci-mblink, .dci-mx-colname strong') || {}).textContent.replace(/^MB/, '').trim();
    out[name] = [...document.querySelectorAll(`.dci-mx-cell[data-col="${th.dataset.colhead}"]`)].filter(c => c.classList.contains('dci-mx-on'))
      .map(c => (Number(c.closest('tr').dataset.work) + 1) + (c.classList.contains('dci-mx-sugg') ? 's' : ''));
  }); return out; })()"""
    PICK = """([name, label]) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      const b = g && [...g.querySelectorAll('.dci-type-ask [data-act=type-pick]')].find(x => x.textContent.trim().startsWith(label)); if (b) b.click(); return !!b; }"""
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
            H.settle(pg, 800)
            pg.evaluate("[...document.querySelectorAll('tr.dci-row [data-act=row-open], tr.dci-row .dci-row-open')].forEach(b => b.click())")
            H.settle(pg, 400)
            g = pg.evaluate(ROWS)
            for k in [c[0] for c in CREDITS]:
                print('A)', k, g.get(k))
            ok = lambda e: bool(e) and e['preset'] and e['ask'][:1] == ['liner notes (translator) suggested'] and e['ask'][1:] == ['translator (release)', 'translator (works)'] \
                and len(e['rows']) == 1 and e['rows'][0]['type'] == 'liner notes' and e['rows'][0]['level'] == 'release' \
                and e['rows'][0]['flags'] == ['translator'] and not e['rows'][0]['credit']
            results.append(all(ok(g.get(c[0])) for c in CREDITS))
            # B)
            pg.evaluate(PICK, ['Tr Eng', 'translator (works)'])
            H.settle(pg, 500)
            pg.evaluate(PICK, ['Tr Ue', 'translator (works)'])
            H.settle(pg, 500)
            c1 = pg.evaluate(COLS)
            key = pg.evaluate("[...document.querySelectorAll('.dci-matrix th[data-colhead]')].find(th => th.textContent.includes('Tr Eng'))?.dataset.colhead || ''")
            title = pg.evaluate(f"[...document.querySelectorAll('.dci-mx-cell[data-col=\"{key}\"] .dci-mxchip-sugg')].map(c => c.title).join(' | ')")
            print('B) Spalten:', {k: v for k, v in c1.items() if k.startswith('Tr ')}, '| Titel:', title)
            ok_b = c1.get('Tr Eng') == ['1s', '2s', '3s', '4s'] and c1.get('Tr Ue') == ['2'] and 'the translation named without tracks' in title
            # the question in the works matrix's column: back to the liner notes
            back = pg.evaluate("""() => { const th = [...document.querySelectorAll('.dci-matrix th[data-colhead]')].find(t => t.textContent.includes('Tr Ue'));
              const b = th && [...th.querySelectorAll('[data-act=mx-type-pick]')].find(x => x.textContent.trim().startsWith('liner notes')); if (b) b.click(); return !!b; }""")
            H.settle(pg, 500)
            ue = (pg.evaluate(ROWS).get('Tr Ue') or {'rows': [{}]})['rows'][0]
            c2 = pg.evaluate(COLS)
            print('   Tr Ue wieder liner notes:', back, ue, '| Spalten:', sorted(k for k in c2 if k.startswith('Tr ')))
            results.append(ok_b and back and ue.get('type') == 'liner notes' and ue.get('level') == 'release' and ue.get('flags') == ['translator']
                           and 'Tr Ue' not in c2)
            # C)
            H.stage_click(pg, least=1500)
            added = pg.evaluate("""MB.relationshipEditor.state.added.map((r) => [r.linkTypeID, ((r.entity0 || {}).name || ''), ((r.attributes && r.attributes.__tree) || []).map((x) => x.typeName + (x.credited_as ? ' [' + x.credited_as + ']' : ''))])""")
            mine = [x for x in added if x[1] in ('Tr De', 'Tr Fr')]
            print('C)', mine)
            results.append(sorted(mine) == [[24, 'Tr De', ['translator']], [24, 'Tr Fr', ['translator']]])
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


def case_engrr3111():
    """Credits Importer 3.111.0 (collected item Z-ENGRR, S018, R044): the tasks of an engineer joined in one detail. Discogs: "Engineer
    [Recording & Remix]" (Eng Rr), "Engineer [Mix and Mastering]" (Eng Mm), "Engineer [Recording / Overdubs]" (Eng Ro), "Engineer
    [Remix]" (Eng Rx), "Engineer [Live & Studio]" (Eng Ls: no tasks – one row).
    A) Eng Rr: recording and remixer (until 3.110.0 one row engineer); Eng Mm: mix and mastering; Eng Ro: recording and recording
       (overdubs) – two rows; Eng Rx: remixer; Eng Ls: one row (engineer). No role credit for the tasks."""
    import copy
    lts0 = copy.deepcopy(H.LTS)
    linked0 = copy.deepcopy(H.LINKED.get('link_type'))
    H.lt(153, H.uid('1a1a1a1a', 153), 'remixer', 'artist', 'recording', (1, 526))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    CREDITS = [('Eng Rr', 'Engineer [Recording & Remix]', 3521), ('Eng Mm', 'Engineer [Mix and Mastering]', 3522), ('Eng Ro', 'Engineer [Recording / Overdubs]', 3523),
               ('Eng Rx', 'Engineer [Remix]', 3524), ('Eng Ls', 'Engineer [Live & Studio]', 3525)]
    for n, _r, i in CREDITS:
        H.ARTISTS[i] = (H.uid('dddddddd', i - 3100), n)
    orig = H.discogs_release

    def rel():
        d = orig()
        d['extraartists'] = [{'name': n, 'anv': '', 'role': r, 'tracks': '', 'id': i, 'join': ''} for n, r, i in CREDITS]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    ROWS = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(),
      [...g.querySelectorAll('tr.dci-row')].map(r => [((r.querySelector('[data-f=type]') || {}).selectedOptions || [])[0]?.dataset.name || '', (r.querySelector('[data-f=role-credit]') || {}).value || ''])])))()"""
    results = []
    try:
        with sync_playwright() as p:
            H.ENTRIES_VIEW = 'legacy'
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 800)
            g = pg.evaluate(ROWS)
            for n, _r, _i in CREDITS:
                print('A)', n, g.get(n))
            types = lambda n: sorted(t for t, _c in g.get(n, []))
            # (the harness has no type engineer: those rows without a type)
            results.append(types('Eng Rr') == ['recording', 'remixer'] and types('Eng Mm') == ['mastering', 'mix'] and len(g.get('Eng Ro', [])) == 2
                           and g['Eng Ro'][0][0] == 'recording' and types('Eng Rx') == ['remixer'] and len(g.get('Eng Ls', [])) == 1
                           and all(not c for n in ('Eng Rr', 'Eng Mm', 'Eng Rx') for _t, c in g.get(n, [])))
            print('Fehler:', errs)
            results.append(not errs)
            b.close()
    finally:
        H.discogs_release = orig
        H.LTS.clear()
        H.LTS.update(lts0)
        H.LINKED['link_type'] = linked0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_descon3120():
    """Credits Importer 3.120.0 (collected item Z-DESCON, S186, R062): "Design Concept [Graphic Concept]" (fuhrer vienna) is graphic design
    without a role credit (until 3.119.0 design credited "graphic concept design concept"); "Design [Graphic]" (Des Graph) the same;
    "Design Concept" alone (Des Con) stays design credited "concept"; "Graphic Design" (Graph Des) graphic design as before (R072)."""
    import copy
    lts0 = copy.deepcopy(H.LTS)
    linked0 = copy.deepcopy(H.LINKED.get('link_type'))
    H.lt(125, H.uid('1a1a1a1a', 125), 'graphic design', 'artist', 'release', (1, 1150))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    CREDITS = [('fuhrer vienna', 'Design Concept [Graphic Concept]', 3531), ('Des Graph', 'Design [Graphic]', 3532), ('Des Con', 'Design Concept', 3533),
               ('Graph Des', 'Graphic Design', 3534)]
    for n, _r, i in CREDITS:
        H.ARTISTS[i] = (H.uid('dddddddd', i - 3100), n)
    orig = H.discogs_release

    def rel():
        d = orig()
        d['extraartists'] = [{'name': n, 'anv': '', 'role': r, 'tracks': '', 'id': i, 'join': ''} for n, r, i in CREDITS]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    ROWS = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(),
      [...g.querySelectorAll('tr.dci-row')].map(r => [((r.querySelector('[data-f=type]') || {}).selectedOptions || [])[0]?.dataset.name || '', (r.querySelector('[data-f=role-credit]') || {}).value || ''])])))()"""
    results = []
    try:
        with sync_playwright() as p:
            H.ENTRIES_VIEW = 'legacy'
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 800)
            g = pg.evaluate(ROWS)
            print('A)', {n: g.get(n) for n, _r, _i in CREDITS})
            results.append(g.get('fuhrer vienna') == [['graphic design', '']] and g.get('Des Graph') == [['graphic design', '']]
                           and g.get('Des Con') == [['design', 'concept']] and g.get('Graph Des') == [['graphic design', '']])
            print('Fehler:', errs)
            results.append(not errs)
            b.close()
    finally:
        H.discogs_release = orig
        H.LTS.clear()
        H.LTS.update(lts0)
        H.LINKED['link_type'] = linked0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_qsnames3133():
    """Credits Importer 3.133.0 (collected items Z-QSNAMES, Z-IMPROV), in Node: every quick switch has a short heading ("quick.name.<id>") and
    its sentence in all four languages; S122 is no rule any more (no switch, no text), S222 "Improvisations as works" is one (on); the words of
    improvisations read as composers ("All music was improvised by A, B, C, and D", "Free improvisation by …", "Improvisations: …",
    "Instant composing by …", "Improvisiert von …", "Música improvisada por …", "Echtzeitkomposition: …"), marked; "Improvisation: the art of
    listening" no credit; IMPROV_TITLE through the marks of the dashboard (t_text_lists.py improvtitle3133)."""
    import subprocess
    node = r"""
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const MAPJ = JSON.parse(require('fs').readFileSync(process.argv[1].replace(/\.user\.js$/, '-mapping.json'), 'utf8'));
const L = JSON.parse(require('fs').readFileSync(process.argv[1].replace(/\.user\.js$/, '-languages.json'), 'utf8'));
const ids = MAPJ.QUICK_SWITCHES;
const missing = [];
for (const id of ids) for (const k of [`quick.name.${id}`, `quick.${id}`]) {
  if (!m.I18N.en[k]) missing.push(`en:${k}`);
  for (const lang of ['de', 'es', 'fr']) if (!L[lang][k]) missing.push(`${lang}:${k}`);
}
const isRole = (r) => { try { const p = m.parseRoleNotation(r)[0]; if (!p || !p.base) return false; const x = m.mapRole(p.base, p.mods); return !!x && !!x.rule && x.rule !== 'R096' && !x.fallback; } catch (e) { return false; } };
const ctx = { isRole, isCompanyRole: () => false, resolveTracks: () => null, artistNames: [], titleNames: [] };
const lines = ['All music was improvised by Izumi Kimura, Artur Majewski, Barry Guy, and Ramon Lopez', 'Free improvisation by Anna Neu and Bob Roe', 'Improvisations: Anna Neu, Bob Roe',
  'Instant composing by Anna Neu', 'Improvisiert von Anna Neu und Bob Roe', 'Música improvisada por Ana Pérez', 'Echtzeitkomposition: Anna Neu', 'Improvisation: the art of listening'];
const cr = lines.map((t) => m.SOURCES.text.parse(t, ctx).credits.map((c) => [c.who.name, c.base, !!c.improv]));
console.log(JSON.stringify({ ids, missing, s122: !!m.I18N.en['quick.S122'], cr }));
"""
    o = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js')], capture_output=True, text=True)
    out = json.loads(o.stdout) if o.returncode == 0 else o.stderr[-400:]
    print('A)', out)
    C = lambda *n: [[x, 'Composed By', True] for x in n]
    ok = isinstance(out, dict) and 'S222' in out['ids'] and 'S122' not in out['ids'] and not out['missing'] and not out['s122'] \
        and out['cr'] == [C('Izumi Kimura', 'Artur Majewski', 'Barry Guy', 'Ramon Lopez'), C('Anna Neu', 'Bob Roe'), C('Anna Neu', 'Bob Roe'), C('Anna Neu'),
                          C('Anna Neu', 'Bob Roe'), C('Ana Pérez'), C('Anna Neu'), []]
    print('Ergebnis:', 'OK' if ok else 'FEHLER', [ok])


def case_improv3133r():
    """Credits Importer 3.133.0 (review of Z-IMPROV), in Node: only the composers of a line are marked ("Improvised by Anna Neu, recorded by Bob
    Roe" – the recording not); instruments in brackets read as well ("… (piano) and Bob Roe (drums)"); no names – "Impro-Jazz by …", "Improv –
    Recorded live at …", "Improvisations – Live in Berlin 2019", "Improvisation: The Art of Listening" – nothing; "Improvisé par Anna Neu,
    enregistré par Bob Roe" the composer only marked (3.249.0, S633: "enregistré par" read as the recording, as in English); another "Composed by Anna Neu" of the text keeps its own line (not marked); a space at the end;
    "Tracks 1-3 improvised by …" with its tracks; "Improvised music by …", "Improvised by: …", "Improvisierte Musik von …"; a line broken in
    two; titles: "Improvisation III", "Impro 2", "Improvisations", "Improvisation Part 1" – not "Improvisation Civil", "Improvisation in Blue"."""
    import subprocess
    node = r"""
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const isRole = (r) => { try { const p = m.parseRoleNotation(r)[0]; if (!p || !p.base) return false; const x = m.mapRole(p.base, p.mods); return (!!x && !!x.rule && x.rule !== 'R096' && !x.fallback) || /^(piano|drums)$/i.test(p.base); } catch (e) { return false; } };
const T = ['Improvised by Anna Neu, recorded by Bob Roe', 'Improvised by Anna Neu (piano) and Bob Roe (drums)', 'Impro-Jazz by Anna Neu', 'Improv – Recorded live at Moods, Zurich',
  'Improvisations – Live in Berlin 2019', 'Improvisation: The Art of Listening', 'Improvisé par Anna Neu, enregistré par Bob Roe', 'Composed by Anna Neu\nPiano - Bob Roe\nImprovised by Anna Neu',
  'All music was improvised by Anna Neu ', 'Tracks 1-3 improvised by Anna Neu', 'Improvised music by Anna Neu', 'Improvised by: Anna Neu', 'All the music on this record was\nimprovised by Anna Neu and Bob Roe',
  'Improvisierte Musik von Anna Neu'];
const out = T.map((t) => m.SOURCES.text.parse(t, { isRole, isCompanyRole: () => false, resolveTracks: (x) => (/1-3/.test(x) ? new Set([0, 1, 2]) : null), artistNames: [] })
  .credits.map((c) => `${c.who.name}|${c.base}${c.improv ? '|I' : ''}${c.tracks && c.tracks.spec ? `|${c.tracks.spec}` : ''}`));
console.log(JSON.stringify(out));
"""
    o = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js')], capture_output=True, text=True)
    out = json.loads(o.stdout) if o.returncode == 0 else o.stderr[-400:]
    print('A)', out)
    ok = out == [['Anna Neu|Composed By|I', 'Bob Roe|Recorded By'], ['Anna Neu|Composed By|I', 'Bob Roe|Composed By|I', 'Anna Neu|Piano', 'Bob Roe|Drums'], [], [], [], [],
                 ['Anna Neu|Composed By|I', 'Bob Roe|Enregistré par'], ['Anna Neu|Composed By', 'Bob Roe|Piano', 'Anna Neu|Composition By|I'], ['Anna Neu|Composed By|I'], ['Anna Neu|Composed By|I|1-3'],
                 ['Anna Neu|Composed By|I'], ['Anna Neu|Composed By|I'], ['Anna Neu|Composed By|I', 'Bob Roe|Composed By|I'], ['Anna Neu|Composed By|I']]
    print('Ergebnis:', 'OK' if ok else 'FEHLER', [ok])


def case_plural3238():
    """Credits Importer 3.238.0 (collected items Z-PLURALDETAIL, Z-CREDITCASE2; rules S585, S588): a detail that is only the role's own word
    again, and the case of a role credit.
    A) "Bass [Basses]" (one person alone): bass, the question which bass (Q001) asks, role credit "basses"; "Guitar [Guitars]" (two people):
       guitar, Q002 asks, no role credit; "Bass [Double Basses]" → double bass, "Bass [Electric Basses]" → electric bass guitar (the plural
       "-es" read as its singular).
    B) "Organ [Electric Organ]" where MusicBrainz writes "organ" small in one instrument and with a capital in another: role credit
       "electric organ" (S588; off: "electric Organ").
    C) S585 off: "[Basses]" a detail of its own – no question; "[Double Basses]" not double bass."""
    orig = H.discogs_release
    ROLES = [('A One', 'Bass [Basses]'), ('B Two', 'Guitar [Guitars]'), ('C Three', 'Guitar [Guitars]'), ('D Four', 'Bass [Double Basses]'),
             ('E Five', 'Bass [Electric Basses]'), ('F Six', 'Organ [Electric Organ]')]
    H.attr(9711, 'organ', 14, 14)
    H.attr(9712, 'electronic organ', 14, 9711)
    H.attr(9713, 'Lowrey Organ', 14, 9711)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}

    def rel():
        d = orig()
        d['extraartists'] += [{'name': n, 'anv': '', 'role': r, 'tracks': '', 'id': 3100 + i, 'join': ''} for i, (n, r) in enumerate(ROLES)]
        return d
    H.discogs_release = rel
    ROWS = """[...document.querySelectorAll('[data-group] tr.dci-row')].map(tr => { const v = (f) => { const e = tr.querySelector('[data-f=' + f + ']');
      return e ? (e.tagName === 'SELECT' ? (e.options[e.selectedIndex] || {}).text : e.value) : '-'; };
      return [(tr.closest('[data-group]').querySelector('.dci-gname strong') || {}).textContent, tr.querySelector('.dci-drole').dataset.raw.trim(), v('primary'), v('role-credit'),
        [...tr.querySelectorAll('[data-question]')].map(e => e.dataset.question).join(',')]; })"""

    def run(p, off):
        H.RULES_OFF = list(off)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 800)
        rows = {r[0]: r[2:] for r in pg.evaluate(ROWS) if any(r[1] == x[1] for x in ROLES)}
        b.close()
        return rows, errs

    results = []
    try:
        with sync_playwright() as p:
            r, errs = run(p, [])
            print('A, B)', r, errs)
            results.append(r.get('A One') == ['bass', 'basses', 'Q001'] and r.get('B Two') == ['guitar', '', 'Q002'] and r.get('C Three') == ['guitar', '', 'Q002']
                           and (r.get('D Four') or [''])[0] == 'double bass' and (r.get('E Five') or [''])[0] == 'electric bass guitar' and not errs)
            results.append((r.get('F Six') or ['', ''])[1] == 'electric organ')
            r2, _ = run(p, ['S588'])
            print('B) S588 off:', r2.get('F Six'))
            results.append((r2.get('F Six') or ['', ''])[1] == 'electric Organ')
            r3, _ = run(p, ['S585'])
            print('C) S585 off:', r3)
            results.append((r3.get('A One') or ['', '', 'x'])[2] == '' and (r3.get('D Four') or [''])[0] != 'double bass')
    finally:
        H.discogs_release = orig
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


ROWS3324 = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(),
  [...g.querySelectorAll('tr.dci-row')].map(r => ({ type: ((r.querySelector('[data-f=type]') || {}).selectedOptions || [])[0]?.dataset.name || '',
    flags: [...r.querySelectorAll('input[data-f=flag]:checked')].map(x => x.value), credit: (r.querySelector('[data-f=role-credit]') || {}).value ?? null,
    prim: (r.querySelector('[data-f=primary]') || {}).value || '',
    ask: [...r.querySelectorAll('[data-act=type-pick]')].map(b => b.textContent.replace(/\\s+/g, ' ').trim()) }))])))()"""
STAGED3324 = """(() => MB.relationshipEditor.state.added.map((r) => [(r.entity0 || {}).name || '', r.linkTypeID,
  ((r.attributes && r.attributes.__tree) || []).map((x) => x.typeName + (x.credited_as ? ' [' + x.credited_as + ']' : '')).sort().join(', ')]).sort())()"""


def dg3324(credits, act, off=()):
    """A Discogs release with these credits ([(name, role, id)]); act(pg) after the import."""
    for n, _r, i in credits:
        H.ARTISTS[i] = (H.uid('dddddddd', i - 30000), n)
    orig = H.discogs_release

    def rel():
        d = orig()
        d['extraartists'] = [{'name': n, 'anv': '', 'role': r, 'tracks': '', 'id': i, 'join': ''} for n, r, i in credits]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    undo = H.carrier_types()
    H.RULES_OFF = list(off)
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
            pg.evaluate("[...document.querySelectorAll('tr.dci-row [data-act=row-open], tr.dci-row .dci-row-open')].forEach(b => b.click())")
            H.settle(pg, 400)
            out = act(pg)
            out['errs'] = errs
            b.close()
            return out
    finally:
        H.discogs_release = orig
        H.RULES_OFF = []
        undo()


def pick3324(pg, name, label):
    """The answer of that label at the entry of that name."""
    pg.evaluate("""([n, l]) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === n);
      const b = g && [...g.querySelectorAll('[data-act=type-pick]')].find(b => b.textContent.replace(/\\s+/g, ' ').trim().startsWith(l)); if (b) b.click(); }""", [name, label])
    H.settle(pg, 500)


def case_proginst3324():
    """Credits Importer 3.324.0 (collected item F-PROGINST, rule S907, R145, R146, Q035, Q036; R045): drums or a synthesizer programmed (Discogs).
    A) "Drum Programming", "Programmed By [Drums]", "Drums [Programming]", "Drum Programmer": the instrument drum machine credited "drum programming",
       a suggestion – the question offers programming with the instrument drums; "Synthesizer [Programming]", "Programmed By [Synth]": synthesizer credited
       "synthesizer programming" (until 3.323.0 programming without an instrument, or an instrument "programming drums"); staged so.
    B) The other answers: programming with drums (drum set) credited "drums" (as S245), programming with synthesizer without a role credit; staged so.
    C) Neighbours as before: "Programmed By" alone, "Programmed By [Drums, Synthesizer]" – programming without an instrument; "Drums" alone – drums (drum
       set), no question. ("Programmed By [Strings]": since 3.327.0 programming with the strings, S917 – case progother3327.)
    D) S907 off: as until 3.323.0 – "Drum Programming" programming, no question."""
    CR = [('Dp One', 'Drum Programming', 33241), ('Dp Two', 'Programmed By [Drums]', 33242), ('Dp Three', 'Drums [Programming]', 33243),
          ('Dp Four', 'Drum Programmer', 33244), ('Sp One', 'Synthesizer [Programming]', 33245), ('Sp Two', 'Programmed By [Synth]', 33246),
          ('Pr Plain', 'Programmed By', 33247), ('Pr Strings', 'Programmed By [Strings]', 33248), ('Pr Both', 'Programmed By [Drums, Synthesizer]', 33249),
          ('Dr Plain', 'Drums', 33250)]

    def act(pg):
        out = {'a': pg.evaluate(ROWS3324)}
        H.stage(pg)
        out['a_staged'] = pg.evaluate(STAGED3324)
        pick3324(pg, 'Dp Two', 'programming (drums)')
        pick3324(pg, 'Sp One', 'programming (synthesizer)')
        out['b'] = pg.evaluate(ROWS3324)
        H.stage(pg)
        out['b_staged'] = pg.evaluate(STAGED3324)
        return out
    results = []
    a = dg3324(CR, act)
    d = dg3324(CR[:1], lambda pg: {'a': pg.evaluate(ROWS3324)}, off=['S907'])
    one = lambda o, k: (o.get(k) or [{}])[0]  # noqa: E731
    g = a['a']
    for k in [c[0] for c in CR]:
        print('  ', k, g.get(k))
    print('A) staged:', a['a_staged'])
    dm = [one(g, k) for k in ('Dp One', 'Dp Two', 'Dp Three', 'Dp Four')]
    results.append(all(x.get('type') == 'instrument' and x.get('prim') == 'drum machine' and x.get('credit') == 'drum programming'
                       and x.get('ask') == ['drum machine (credited “drum programming”) suggested', 'programming (drums)'] for x in dm))
    sy = [one(g, k) for k in ('Sp One', 'Sp Two')]
    results.append(all(x.get('type') == 'instrument' and x.get('prim') == 'synthesizer' and x.get('credit') == 'synthesizer programming'
                       and x.get('ask') == ['synthesizer (credited “synthesizer programming”) suggested', 'programming (synthesizer)'] for x in sy))
    st = {x[0]: x for x in a['a_staged']}
    results.append(st.get('Dp One', [None, None, ''])[1:] == [148, 'drum machine [drum programming]'] and st.get('Sp Two', [None, None, ''])[1:] == [148, 'synthesizer [synthesizer programming]'])
    print('B)', one(a['b'], 'Dp Two'), one(a['b'], 'Sp One'), [x for x in a['b_staged'] if x[0] in ('Dp Two', 'Sp One')])
    st = {x[0]: x for x in a['b_staged']}
    results.append(one(a['b'], 'Dp Two').get('type') == 'programming' and one(a['b'], 'Dp Two').get('prim') == 'drums (drum set)' and one(a['b'], 'Dp Two').get('credit') == 'drums'
                   and one(a['b'], 'Sp One').get('type') == 'programming' and one(a['b'], 'Sp One').get('prim') == 'synthesizer'
                   and st.get('Dp Two', [None, None, ''])[1:] == [132, 'drums (drum set) [drums]'] and st.get('Sp One', [None, None, ''])[1:] == [132, 'synthesizer']
                   and not one(a['b'], 'Sp One').get('credit'))
    print('C)', [one(g, k) for k in ('Pr Plain', 'Pr Strings', 'Pr Both', 'Dr Plain')])
    results.append(all(one(g, k).get('type') == 'programming' and not one(g, k).get('prim') and not one(g, k).get('ask') for k in ('Pr Plain', 'Pr Both'))
                   and one(g, 'Dr Plain').get('prim') == 'drums (drum set)' and not one(g, 'Dr Plain').get('ask'))
    print('D) aus:', one(d['a'], 'Dp One'))
    results.append(one(d['a'], 'Dp One').get('type') == 'programming' and not one(d['a'], 'Dp One').get('ask'))
    print('Fehler:', a['errs'], d['errs'])
    results.append(not a['errs'] and not d['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_vocalprod3324():
    """Credits Importer 3.324.0 (collected item F-VOCALPRODUCER, rule S908, R147, Q037; R026, R020): the producer of the vocals (Discogs).
    A) "Vocal Producer", "Vocals Produced By", "Producer [Vocals]", "Producer [Lead Vocals]": producer with lead vocals, a suggestion – the question offers
       the vocals themselves or no voice (3.327.0, F-VOCALPRODQ; until 3.326.0 background, choir or other vocals of the producer; until 3.323.0 an
       instrument "vocal producer", or producer without a voice); "Co-producer [Vocals]" with the attribute co; staged so.
    B) The other answers: the vocals themselves (vocal, lead vocals); no voice.
    C) Neighbours as before: "Producer" alone, "Producer [Strings]", "Producer [Vocals, Strings]" – producer without a voice, no question.
    D) S908 off: as until 3.323.0."""
    CR = [('Vp One', 'Vocal Producer', 33261), ('Vp Two', 'Vocals Produced By', 33262), ('Vp Three', 'Producer [Vocals]', 33263),
          ('Vp Four', 'Producer [Lead Vocals]', 33264), ('Vp Co', 'Co-producer [Vocals]', 33265),
          ('Pd Plain', 'Producer', 33266), ('Pd Strings', 'Producer [Strings]', 33267), ('Pd Two', 'Producer [Vocals, Strings]', 33268)]
    ASK = ['producer – lead vocals suggested', 'vocals – lead vocals', 'producer (no voice)']

    def act(pg):
        out = {'a': pg.evaluate(ROWS3324)}
        H.stage(pg)
        out['a_staged'] = pg.evaluate(STAGED3324)
        pick3324(pg, 'Vp Two', 'vocals – lead vocals')
        pick3324(pg, 'Vp Three', 'producer (no voice)')
        out['b'] = pg.evaluate(ROWS3324)
        H.stage(pg)
        out['b_staged'] = pg.evaluate(STAGED3324)
        return out
    results = []
    a = dg3324(CR, act)
    d = dg3324(CR[:3], lambda pg: {'a': pg.evaluate(ROWS3324)}, off=['S908'])
    one = lambda o, k: (o.get(k) or [{}])[0]  # noqa: E731
    g = a['a']
    for k in [c[0] for c in CR]:
        print('  ', k, g.get(k))
    print('A) staged:', a['a_staged'])
    vp = [one(g, k) for k in ('Vp One', 'Vp Two', 'Vp Three', 'Vp Four', 'Vp Co')]
    results.append(all(x.get('type') == 'producer' and x.get('prim') == 'lead vocals' and x.get('ask') == ASK for x in vp) and one(g, 'Vp Co').get('flags') == ['co'])
    st = {x[0]: x for x in a['a_staged']}
    results.append(st.get('Vp One', [None, None, ''])[1:] == [141, 'lead vocals'] and st.get('Vp Co', [None, None, ''])[1:] == [141, 'co, lead vocals'])
    st = {x[0]: x for x in a['b_staged']}
    print('B)', one(a['b'], 'Vp Two'), one(a['b'], 'Vp Three'), st.get('Vp Two'), st.get('Vp Three'))
    results.append(one(a['b'], 'Vp Two').get('prim') == 'lead vocals' and one(a['b'], 'Vp Two').get('type') == 'vocal' and one(a['b'], 'Vp Three').get('type') == 'producer'
                   and not one(a['b'], 'Vp Three').get('prim') and st.get('Vp Two', [None, None, ''])[1:] == [149, 'lead vocals'] and st.get('Vp Three', [None, None, 'x'])[1:] == [141, ''])
    print('C)', [one(g, k) for k in ('Pd Plain', 'Pd Strings', 'Pd Two')])
    results.append(all(one(g, k).get('type') == 'producer' and not one(g, k).get('prim') and not one(g, k).get('ask') for k in ('Pd Plain', 'Pd Strings', 'Pd Two')))
    print('D) aus:', [one(d['a'], k) for k in ('Vp One', 'Vp Three')])
    results.append(one(d['a'], 'Vp One').get('type') != 'producer' and one(d['a'], 'Vp Three').get('type') == 'producer' and not one(d['a'], 'Vp Three').get('prim'))
    print('Fehler:', a['errs'], d['errs'])
    results.append(not a['errs'] and not d['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_arrco3324():
    """Credits Importer 3.324.0 (collected item F-ARRCHIP, rule S906): the attributes of an arranger in the chips of the compact view (Discogs) – MusicBrainz's
    phrase names them.
    A) "Arranged By [Strings, Co]" – "strings co-arranger"; "Arranged By [Strings, Associate]" – "associate strings arranger"; "Guitar [Additional]" –
       "guitar · add." as before (a played instrument, its flag beside it).
    B) S906 off: "strings" for both (as until 3.323.0)."""
    CR = [('Co Arr', 'Arranged By [Strings, Co]', 33271), ('As Arr', 'Arranged By [Strings, Associate]', 33272), ('Gt Add', 'Guitar [Additional]', 33273)]
    CHIPS = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group[data-group]')].map(s => [s.querySelector('.dci-gname strong').textContent.trim(),
      [...s.querySelectorAll('.dci-em-chip[data-rows]')].map(c => c.textContent.replace(/\\s+/g, ' ').trim().split(/ “|▾|✕/)[0].trim())]).filter(x => x[1].length)))()"""

    def act(pg):
        pg.click('.dci-head [data-act=view-toggle]')
        H.settle(pg, 1500)
        return {'chips': pg.evaluate(CHIPS)}
    results = []
    H.ENTRIES_VIEW = 'matrix'
    try:
        a = dg3324(CR, act)
        b = dg3324(CR, act, off=['S906'])
    finally:
        H.ENTRIES_VIEW = 'legacy'
    print('A)', a['chips'])
    results.append(a['chips'].get('Co Arr') == ['strings co-arranger'] and a['chips'].get('As Arr') == ['associate strings arranger']
                   and a['chips'].get('Gt Add', [''])[0].lstrip('? ') == 'guitar · add.' and a['chips'].get('Gt Add') == b['chips'].get('Gt Add') and not a['errs'])
    print('B) aus:', b['chips'])
    results.append(b['chips'].get('Co Arr') == ['strings'] and b['chips'].get('As Arr') == ['strings'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


STAGED3327 = """(() => MB.relationshipEditor.state.added.map((r) => [(r.entity0 || {}).name || '', r.linkTypeID,
  ((r.attributes && r.attributes.__tree) || []).map((x) => x.typeName + (x.credited_as ? ' [' + x.credited_as + ']' : '') + (x.text_value ? ' = ' + x.text_value : '')).sort().join(', ')]).sort())()"""


CARRIER3327 = H.carrier_types


def eng_types3327():
    """[3.327.0] (F-LEADENGINEER) MusicBrainz's engineer of a recording and its mix as on musicbrainz.org: additional, assistant, associate, co and the task
    (the role credit) – the recording engineer without a task; gives back what to call to undo it."""
    mb = {t['id']: t for t in json.load(open(H.ROOT / 'smoke' / 'mb_link_types.json', encoding='utf-8'))['types'].values()
          if t.get('type0') == 'artist' and t.get('type1') == 'recording'}
    undo = CARRIER3327()
    for i in (138, 143):
        H.lt(i, mb[i]['gid'], mb[i]['name'], 'artist', 'recording', (1, 526, 527, 424, 1150))
        H.LTS[i].update({k: mb[i][k] for k in ('link_phrase', 'reverse_link_phrase', 'long_link_phrase')})
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    return undo


def dg3327(credits, act, off=(), types=None):
    """A Discogs release with these credits, as dg3324 – with the types `types()` gives (and undoes) instead of the carriers of 3.324.0."""
    if not types:
        return dg3324(credits, act, off=off)
    keep = H.carrier_types
    H.carrier_types = types
    try:
        return dg3324(credits, act, off=off)
    finally:
        H.carrier_types = keep


def case_progother3327():
    """Credits Importer 3.327.0 (collected items F-PROGOTHER, F-PROGLANG; rule S917, R148, Q038; S907, R045, T039): another instrument programmed (Discogs).
    A) "Bass Programming", "Programmed By [Bass]", "Programmed By [Strings]", "Strings [Programming]" and in other languages "Programación de bajo",
       "Bassprogrammierung", "Programmation des cordes": programming with the instrument (bass, strings), a suggestion – the question offers the instrument
       itself credited as programming (until 3.326.0 programming without an instrument, or an instrument "bass programming"); staged so.
    B) The other answer: the bass credited "bass programming", the strings of "Programmation des cordes" credited "strings programming"; staged so.
    C) "Programmierung", "Programación" alone: programming (a translation, no role credit; until 3.326.0 not recognized).
    D) Neighbours as before: "Programmed By [Bass, Strings]" – programming without an instrument; "Drum Programming" – the drum machine of S907; "Beat
       Programming" – no programming.
    E) S917 off: as until 3.326.0."""
    CR = [('Pg Bass', 'Bass Programming', 33281), ('Pg Bass2', 'Programmed By [Bass]', 33282), ('Pg Str', 'Programmed By [Strings]', 33283),
          ('Pg Str2', 'Strings [Programming]', 33284), ('Pg Es', 'Programación de bajo', 33285), ('Pg De', 'Bassprogrammierung', 33286),
          ('Pg Fr', 'Programmation des cordes', 33287), ('Pg Plain', 'Programmierung', 33288), ('Pg Plain2', 'Programación', 33289),
          ('Pg Two', 'Programmed By [Bass, Strings]', 33290), ('Pg Drum', 'Drum Programming', 33291), ('Pg Beat', 'Beat Programming', 33292)]

    def act(pg):
        out = {'a': pg.evaluate(ROWS3324)}
        H.stage(pg)
        out['a_staged'] = pg.evaluate(STAGED3327)
        pick3324(pg, 'Pg Bass', 'bass (credited')
        pick3324(pg, 'Pg Fr', 'strings (credited')
        out['b'] = pg.evaluate(ROWS3324)
        H.stage(pg)
        out['b_staged'] = pg.evaluate(STAGED3327)
        return out
    results = []
    a = dg3324(CR, act)
    e = dg3324([CR[0], CR[2], CR[4], CR[7]], lambda pg: {'a': pg.evaluate(ROWS3324)}, off=['S917'])
    one = lambda o, k: (o.get(k) or [{}])[0]  # noqa: E731
    g = a['a']
    for k in [c[0] for c in CR]:
        print('  ', k, g.get(k))
    print('A) staged:', a['a_staged'])
    want = {'Pg Bass': 'bass', 'Pg Bass2': 'bass', 'Pg Str': 'strings', 'Pg Str2': 'strings', 'Pg Es': 'bass', 'Pg De': 'bass', 'Pg Fr': 'strings'}
    results.append(all(one(g, k).get('type') == 'programming' and one(g, k).get('prim') == v and not one(g, k).get('credit')
                       and one(g, k).get('ask') == [f'programming ({v}) suggested', f'{v} (credited “{v} programming”)'] for k, v in want.items()))
    st = {x[0]: x for x in a['a_staged']}
    results.append(st.get('Pg Bass', [None, None, ''])[1:] == [132, 'bass'] and st.get('Pg Str', [None, None, ''])[1:] == [132, 'strings'])
    print('B)', one(a['b'], 'Pg Bass'), one(a['b'], 'Pg Fr'), [x for x in a['b_staged'] if x[0] in ('Pg Bass', 'Pg Fr')])
    st = {x[0]: x for x in a['b_staged']}
    results.append(one(a['b'], 'Pg Bass').get('type') == 'instrument' and one(a['b'], 'Pg Bass').get('credit') == 'bass programming'
                   and one(a['b'], 'Pg Fr').get('type') == 'instrument' and one(a['b'], 'Pg Fr').get('credit') == 'strings programming'
                   and st.get('Pg Bass', [None, None, ''])[1:] == [148, 'bass [bass programming]'] and st.get('Pg Fr', [None, None, ''])[1:] == [148, 'strings [strings programming]'])
    print('C)', one(g, 'Pg Plain'), one(g, 'Pg Plain2'))
    results.append(all(one(g, k).get('type') == 'programming' and not one(g, k).get('prim') and not one(g, k).get('credit') and not one(g, k).get('ask') for k in ('Pg Plain', 'Pg Plain2')))
    print('D)', one(g, 'Pg Two'), one(g, 'Pg Drum'), one(g, 'Pg Beat'))
    results.append(one(g, 'Pg Two').get('type') == 'programming' and not one(g, 'Pg Two').get('prim') and not one(g, 'Pg Two').get('ask')
                   and one(g, 'Pg Drum').get('prim') == 'drum machine' and one(g, 'Pg Beat').get('type') != 'programming')
    print('E) aus:', [one(e['a'], k) for k in ('Pg Bass', 'Pg Str', 'Pg Es', 'Pg Plain')])
    results.append(one(e['a'], 'Pg Bass').get('type') != 'programming' and one(e['a'], 'Pg Str').get('type') == 'programming' and not one(e['a'], 'Pg Str').get('prim')
                   and not one(e['a'], 'Pg Str').get('ask') and one(e['a'], 'Pg Es').get('type') != 'programming')
    print('Fehler:', a['errs'], e['errs'])
    results.append(not a['errs'] and not e['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_leadeng3327():
    """Credits Importer 3.327.0 (collected item F-LEADENGINEER; rule S918; S065): "Lead", "Chief", "Head" before an engineer's role (Discogs) – MusicBrainz's
    engineer and mix take a task (the role credit), its recording engineer none.
    A) "Lead Engineer", "Chief Engineer", "Head Engineer": engineer credited "lead engineer", "chief engineer", "head engineer" (until 3.326.0 not recognized,
       an instrument); "Lead Mixing Engineer": mix credited "lead mixing engineer"; staged with the task.
    B) "Lead Recording Engineer": recording engineer without a role credit (the type takes none).
    C) Neighbours as before: "Lead Vocals" – lead vocals; "Assistant Engineer" – engineer with the attribute assistant.
    D) S918 off: as until 3.326.0 – "Lead Engineer" no engineer."""
    CR = [('Le One', 'Lead Engineer', 33301), ('Le Chief', 'Chief Engineer', 33302), ('Le Head', 'Head Engineer', 33303), ('Le Mix', 'Lead Mixing Engineer', 33304),
          ('Le Rec', 'Lead Recording Engineer', 33305), ('Le Voc', 'Lead Vocals', 33306), ('Le Asst', 'Assistant Engineer', 33307)]

    def act(pg):
        out = {'a': pg.evaluate(ROWS3324)}
        H.stage(pg)
        out['a_staged'] = pg.evaluate(STAGED3327)
        return out
    results = []
    a = dg3327(CR, act, types=eng_types3327)
    d = dg3327(CR[:1], lambda pg: {'a': pg.evaluate(ROWS3324)}, off=['S918'], types=eng_types3327)
    one = lambda o, k: (o.get(k) or [{}])[0]  # noqa: E731
    g = a['a']
    for k in [c[0] for c in CR]:
        print('  ', k, g.get(k))
    print('A) staged:', a['a_staged'])
    want = {'Le One': ('engineer', 'lead engineer'), 'Le Chief': ('engineer', 'chief engineer'), 'Le Head': ('engineer', 'head engineer'), 'Le Mix': ('mix', 'lead mixing engineer')}
    results.append(all(one(g, k).get('type') == t and one(g, k).get('credit') == c for k, (t, c) in want.items()))
    st = {x[0]: x for x in a['a_staged']}
    results.append(st.get('Le One', [None, None, ''])[1:] == [138, 'task = lead engineer'] and st.get('Le Mix', [None, None, ''])[1:] == [143, 'task = lead mixing engineer'])
    print('B)', one(g, 'Le Rec'), st.get('Le Rec'))
    results.append(one(g, 'Le Rec').get('type') == 'recording' and not one(g, 'Le Rec').get('credit') and st.get('Le Rec', [None, None, 'x'])[1:] == [128, ''])
    print('C)', one(g, 'Le Voc'), one(g, 'Le Asst'))
    results.append(one(g, 'Le Voc').get('prim') == 'lead vocals' and one(g, 'Le Asst').get('type') == 'engineer' and one(g, 'Le Asst').get('flags') == ['assistant']
                   and not one(g, 'Le Asst').get('credit'))
    print('D) aus:', one(d['a'], 'Le One'))
    results.append(one(d['a'], 'Le One').get('type') != 'engineer')
    print('Fehler:', a['errs'], d['errs'])
    results.append(not a['errs'] and not d['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_vocalprodq3327():
    """Credits Importer 3.327.0 (collected item F-VOCALPRODQ; rule S908, Q037): the answers of "Vocal Producer" (Discogs) – producer of the lead vocals (the
    suggestion), the vocals themselves, producer without a voice (until 3.326.0 background, choir or other vocals of the producer instead of the vocals).
    A) The three answers, the first taken at once.
    B) "vocals – lead vocals": the person sings – vocal with lead vocals, no role credit; staged so."""
    CR = [('Vq One', 'Vocal Producer', 33311)]

    def act(pg):
        out = {'a': pg.evaluate(ROWS3324)}
        pick3324(pg, 'Vq One', 'vocals – lead vocals')
        # (the row is drawn anew when the focus leaves its select – a click in the page moves it, a click by script does not: read after staging)
        H.stage(pg)
        out['b_staged'] = pg.evaluate(STAGED3327)
        out['b'] = pg.evaluate(ROWS3324)
        return out
    results = []
    a = dg3324(CR, act)
    one = lambda o, k: (o.get(k) or [{}])[0]  # noqa: E731
    print('A)', one(a['a'], 'Vq One'))
    results.append(one(a['a'], 'Vq One').get('ask') == ['producer – lead vocals suggested', 'vocals – lead vocals', 'producer (no voice)']
                   and one(a['a'], 'Vq One').get('type') == 'producer')
    print('B)', one(a['b'], 'Vq One'), a['b_staged'])
    results.append(one(a['b'], 'Vq One').get('type') == 'vocal' and one(a['b'], 'Vq One').get('prim') == 'lead vocals' and not one(a['b'], 'Vq One').get('credit')
                   and {tuple(x[1:]) for x in a['b_staged'] if x[0] == 'Vq One'} == {(149, 'lead vocals')})
    print('Fehler:', a['errs'])
    results.append(not a['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_credittype3338():
    """Credits Importer 3.338.0 (collected item F-CREDITTYPE, decided 2026-12-16; rules S950 – S952; R073, S318, S325) – Discogs credits (own test data;
    graphic design and liner notes of a release as on MusicBrainz: graphic design with "additional" only, liner notes without a task):
    A) "Design, Typography" (Siri Ostby): one design with the task “typography” (until 3.337.0 design, and graphic design whose “typography” was lost).
    B) "Typography, Layout" (Lene Brandt): one design with the task “typography, layout”.
    C) "Graphic Design" alone (Pia Holm): graphic design, no task; "Design" alone (Ola Rand): design, no task; one role with two details in
       brackets ("Photography By [Back Cover]", "… [Inner Sleeve]", Tor Lind): two photography relationships, each with its detail (not one).
    D) "Liner Notes [Essay]" (Ida Berg): liner notes; the short line of the row says “essay” → edit note; staged, the edit note has the line
       "Not stored in MB" with the essay (until 3.337.0 left out in silence).
    E) S950 – S952 off: as until 3.337.0 – Siri Ostby design and graphic design “typography”; no line of the edit note for the essay."""
    orig = H.discogs_release
    ex = lambda name, role, i: {'name': name, 'anv': '', 'role': role, 'tracks': '', 'id': i, 'join': ''}  # noqa: E731
    people = {3381: 'Siri Ostby', 3382: 'Lene Brandt', 3383: 'Pia Holm', 3384: 'Ola Rand', 3385: 'Ida Berg', 3386: 'Tor Lind'}
    arts0 = dict(H.ARTISTS)
    for k, n in people.items():
        H.ARTISTS[k] = (H.uid('dddddddd', k), n)
    attrs0 = dict(H.LTS[24].get('attributes') or {})
    H.LTS[24]['attributes'] = {'1': {'min': 0, 'max': None}}  # liner notes as on MusicBrainz: "additional", no task
    H.lt(125, 'cf43b79e-3299-4b0c-9244-59ea06337107', 'graphic design', 'artist', 'release', (1,))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}

    def rel():
        d = orig()
        d['extraartists'] = [ex('Siri Ostby', 'Design, Typography', 3381), ex('Lene Brandt', 'Typography, Layout', 3382), ex('Pia Holm', 'Graphic Design', 3383),
                             ex('Ola Rand', 'Design', 3384), ex('Ida Berg', 'Liner Notes [Essay]', 3385),
                             ex('Tor Lind', 'Photography By [Back Cover]', 3386), ex('Tor Lind', 'Photography By [Inner Sleeve]', 3386)]
        return d
    ROWS = """(() => { const S = window.__S; return S.rows.filter(r => !r.company && r.level !== 'skip').map(r => [(S.artists.get(r.artistKey) || {}).name, r.raw,
      ((S.ltName && S.ltName(r)) || ''), r.roleCredit || '', r.linkTypeId]); })()"""
    CL = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(s => [...s.querySelectorAll('.dci-gname strong')].some(st => [st.dataset.name,
      st.textContent.trim()].includes(name))); return g ? [...g.querySelectorAll('.dci-cl-tonote')].map(e => e.textContent.trim()) : null; }"""

    def run(p, off=()):
        main0, ev0 = H.MAIN, H.ENTRIES_VIEW
        H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
        H.RULES_OFF = list(off)
        H.ENTRIES_VIEW = 'legacy'
        try:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False, view='compact')
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            rows = pg.evaluate(ROWS)
            lts = pg.evaluate("(() => Object.fromEntries(Object.values(MB.linkedEntities.link_type).map(l => [l.id, l.name])))()")
            cl = pg.evaluate(CL, 'Ida Berg')
            H.stage(pg)
            note = pg.evaluate("(document.getElementById('edit-note-text') || {}).value || ''")
            b.close()
            return {'rows': [[r[0], r[1], lts.get(r[4], lts.get(str(r[4]), '')), r[3]] for r in rows], 'cl': cl, 'note': note, 'errs': errs}
        finally:
            H.RULES_OFF = []
            H.MAIN, H.ENTRIES_VIEW = main0, ev0
    results = []
    H.discogs_release = rel
    try:
        with sync_playwright() as p:
            on = run(p)
            off = run(p, ('S950', 'S951', 'S952'))
    finally:
        H.discogs_release = orig
        H.LTS[24]['attributes'] = attrs0
        H.LTS.pop(125, None)
        H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
        H.ARTISTS.clear()
        H.ARTISTS.update(arts0)
    by = lambda o, n: sorted([r[2], r[3].lower()] for r in o['rows'] if r[0] == n)  # noqa: E731
    print('A)', by(on, 'Siri Ostby'), '| aus:', by(off, 'Siri Ostby'))
    results.append(by(on, 'Siri Ostby') == [['design', 'typography']])
    print('B)', by(on, 'Lene Brandt'))
    results.append(by(on, 'Lene Brandt') == [['design', 'typography, layout']])
    print('C)', by(on, 'Pia Holm'), by(on, 'Ola Rand'))
    results.append(by(on, 'Pia Holm') == [['graphic design', '']] and by(on, 'Ola Rand') == [['design', '']])
    results.append(sorted(by(on, 'Tor Lind')) == [['photography', 'back cover'], ['photography', 'inner sleeve']])
    nl = [x for x in on['note'].split('\n') if 'Ida Berg' in x or 'Essay' in x or 'essay' in x]
    print('D)', by(on, 'Ida Berg'), on['cl'], nl)
    results.append(by(on, 'Ida Berg') == [['liner notes', 'essay']] and on['cl'] and 'essay' in on['cl'][0].lower() and '→' in on['cl'][0]
                   and 'Not stored in MB' in on['note'] and any('essay' in x.lower() for x in nl))
    offnl = [x for x in off['note'].split('\n') if 'essay' in x.lower()]
    print('E)', by(off, 'Siri Ostby'), off['cl'], offnl)
    results.append(by(off, 'Siri Ostby') == [['design', ''], ['graphic design', 'typography']] and not off['cl'] and not offnl)
    print('Fehler:', on['errs'] + off['errs'])
    results.append(not on['errs'] and not off['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


run_cases(globals())
