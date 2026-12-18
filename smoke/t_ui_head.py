"""Dashboard: its head, the head of an entry, "Add entry manually", messages, the page bar (Credits Importer 3.31.1: the tests of this topic as cases, collected item 103).

Cases: head, entryhead, manualtop, msgs, bar – each the former smoke/t_<case>.py, unchanged –, [3.34.23] compacthint, [3.36.3] keys, [3.37.11] anvcredit, [3.37.15] poolbar, [3.40.3] blockac, [3.40.7] copyname, [3.40.8] headnarrow, [3.40.14] launchtools, [3.72.0] focusfields (the former t_focus.py), [3.73.0] evask, [3.170.0] chrome3170 (in the place of jump: ▲ ▼ are gone); `python3 t_ui_head.py <case> …` runs only those."""
import re

import harness as H  # noqa: F401 – used by the cases
from caserun import run_cases, sync_playwright  # noqa: F401 – the shared browser


def case_head():
    """Credits Importer 3.26.0: the head of the dashboard in one line (collected item 30).
    A) One line: title · the source (link) · "Source ▾" · "+ Supplement" · the status of the view · text size · ⚙, Mapping
       rules, Log, ⌨, ⤢, ✕ with own symbols ([3.36.5] no ⓘ) (aria-label and tooltip); no language, no window/page switch, no switches of
       the navigation in the head; the words next to the symbols only in a wide dashboard.
    B) "Source ▾": a menu with another source, "Paste text …", order of the sources, Bandcamp, "Delete stored import …";
       Escape and a click elsewhere close it (the dashboard stays open); "Paste text …" closes it and opens the text below
       the head.
    C) "+ Supplement" opens and closes the bar "Supplement with".
    D) After the installation the page bar asks for the language once (the browser's preselected: English; fr-FR:
       Français); the hint follows the choice; OK stores it and the question is gone, also after reloading. An update
       (the version of the update notice known) does not ask.
    E) The language in ⚙ Settings → General: Español – the dashboard in Spanish, the settings still open at General.
    I) [3.27.2] With the companion and no Discogs tab: "open in background" in the status stands out (purple, white, bold).
    [3.27.2] The symbol of the compact view first in the tools of the head (item 60)."""
    HEAD = """(() => { const h = document.querySelector('.dci-head'); const kids = [...h.children].filter(k => k.offsetParent !== null);
  const tops = kids.map(k => Math.round(k.getBoundingClientRect().top + k.getBoundingClientRect().height / 2));
  const btns = [...h.querySelectorAll('.dci-head-tools .dci-ibtn')].map(b => [b.dataset.act, !!b.querySelector('svg.dci-ico'), b.getAttribute('aria-label'), b.title]);
  // (3.40.6) the groups: what stands between the separators
  const groups = [...h.querySelector('.dci-head-tools').children].reduce((g, k) => { if (k.classList.contains('dci-head-sep')) g.push([]); else g[g.length - 1].push(k.dataset.act || k.className); return g; }, [[]]);
  const label = h.querySelector('.dci-hlabel');
  return { spread: Math.max(...tops) - Math.min(...tops), btns, groups, zoom: h.querySelector('[data-el=zoom]').textContent.trim(),
    lang: h.querySelectorAll('[data-f=lang]').length, place: h.querySelectorAll('[data-act=place-toggle]').length,
    switches: h.querySelectorAll('[data-sync-mode], [data-dg-status], [data-click-toggle]').length, status: !!h.querySelector('.dci-syncstatus'),
    label: getComputedStyle(label).display }; })()"""
    MENU = """(() => { const m = document.querySelector('.dci-srcmenu'); return { open: !m.hidden, aria: document.querySelector('[data-act=srcmenu]').getAttribute('aria-expanded'),
  items: [...m.querySelectorAll('[data-act], [data-f]')].map(e => e.dataset.act || e.dataset.f) }; })()"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        # D) the question of the language (first installation)
        d0 = pg.evaluate("""(() => { const q = document.getElementById('dci-langask'); return q ? [q.querySelector('input:checked').value,
      q.querySelector('.dci-langask-hint').textContent, localStorage.getItem('dci-lang-ask')] : null; })()""")
        pg.check('#dci-langask input[value=de]')
        d1 = [pg.locator('#dci-langask .dci-langask-hint').inner_text(), pg.locator('#dci-langask .dci-langask-ok').inner_text()]
        pg.click('#dci-langask .dci-langask-ok')
        H.settle(pg, 300)
        d2 = [pg.evaluate("localStorage.getItem('dci-lang')"), pg.evaluate("localStorage.getItem('dci-lang-ask')"), pg.locator('#dci-langask').count(),
              pg.locator('#dci-open').inner_text()]
        pg.reload()
        pg.add_script_tag(content=H.MAIN)
        pg.wait_for_selector('#dci-open', timeout=20000)
        d3 = [pg.locator('#dci-langask').count(), pg.locator('#dci-open').inner_text()]
        print('D) Frage:', d0, '| Deutsch gewählt:', d1, '| OK:', d2, '| neu geladen:', d3)
        results.append(d0 and d0[0] == 'en' and d0[1].startswith('Choose the language of the Credits Importer') and d0[2] == 'true'
                       and d1[0].startswith('Wähle die Sprache des Credits Importers') and d2 == ['"de"', None, 0, 'Credits importieren …'] and d3 == [0, 'Credits importieren …'])
        pg.evaluate("localStorage.setItem('dci-lang', JSON.stringify('en'))")
        pg.reload()
        pg.add_script_tag(content=H.MAIN)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 500)
        # A) one line
        a1 = pg.evaluate(HEAD)
        pg.evaluate("(() => { const p = document.querySelector('#dci-overlay .dci-panel'); p.style.width = '1700px'; p.style.left = '0px'; })()")
        pg.set_viewport_size({'width': 1800, 'height': 1000})
        H.settle(pg, 300)
        a2 = pg.evaluate(HEAD)
        print('A) Kopf:', {k: v for k, v in a1.items() if k != 'btns'}, '\n   Knöpfe:', a1['btns'], '\n   breit:', a2['spread'], a2['label'])
        # [3.27.2] the symbol of the compact view first, left of the text size (item 60); [3.36.3] ⌨ the keyboard shortcuts;
        # [3.36.5] no ⓘ any more (collected item 147c: ⚙ → ⓘ Connections); [189] (3.39.3) the statistics after ⚙; [Z-HB] (3.40.6) in groups:
        # the view | the work | help and settings | ✕ (Q-ay)
        print('   Gruppen:', a1['groups'])
        # ([Z-SEARCH] 3.137.0) 🔍 before the statistics
        # [F-HEADCOUNT] (3.170.0) what is used all the time first, the list of "More" after it (in the open for this test: H.CHROME), ✕ last;
        # the case chrome3170 has the default (words, the list folded)
        # (the head with words takes a second line where the source and its buttons are wide: no longer "one line")
        # ((3.232.0, S567) "Slim head" in "More"; (3.234.0, S573) "⚡ Fast" after it; (3.244.0, S612) "Focus" after "Compact")
        results.append([x[0] for x in a1['btns']] == ['search-open', 'rules', 'stats-open', 'settings-open', 'head-more', 'view-toggle', 'focus-toggle', 'head-shrink', 'fast-mode', 'window-reset', 'log', 'keys-open', 'help-mode', 'stored-clear', 'close']
                       and a1['groups'] == [['search-open', 'rules', 'stats-open', 'settings-open', 'dci-head-more'], ['close']]
                       and all(x[1] and x[2] and x[3] for x in a1['btns']) and a1['btns'][3][2] == 'Settings' and a1['btns'][5][2] == 'Compact' and a1['zoom'] == '100 %'
                       and a1['lang'] == 0 and a1['place'] == 0 and a1['switches'] == 0 and a1['status'] and a1['label'] == 'none'
                       and a2['label'] != 'none')
        pg.set_viewport_size({'width': 1500, 'height': 1000})
        pg.click('.dci-head [data-act=window-reset]')
        H.settle(pg, 300)
        # B) the menu
        b0 = pg.evaluate(MENU)
        pg.click('.dci-head [data-act=srcmenu]')
        H.settle(pg, 150)
        b1 = pg.evaluate(MENU)
        b1f = pg.evaluate("document.activeElement.dataset.f")
        pg.keyboard.press('Escape')
        H.settle(pg, 150)
        b2 = [pg.evaluate(MENU)['open'], pg.evaluate("document.activeElement.dataset.act"), pg.evaluate("!document.getElementById('dci-overlay').hidden")]
        H.src_menu(pg)
        pg.click('.dci-head h2')
        H.settle(pg, 150)
        b3 = pg.evaluate(MENU)['open']
        H.src_menu(pg, 'text-open')
        b4 = [pg.evaluate(MENU)['open'], pg.evaluate("!!document.querySelector('[data-el=srcpanels] [data-f=text-src]')"), pg.evaluate("!document.querySelector('.dci-head [data-f=text-src]')")]
        pg.click('[data-act=text-cancel]')
        print('B) zu:', b0, '| offen:', b1, b1f, '| Escape:', b2, '| Klick daneben offen:', b3, '| Text:', b4)
        results.append(not b0['open'] and b0['aria'] == 'false' and b1['open'] and b1['aria'] == 'true' and b1f == 'discogs-input'
                       # ([Z-BETAOFF] 3.115.0) "Text from cover art …" at first
                       and b1['items'] == ['discogs-input', 'discogs-load', 'text-open', 'ocr-open', 'srcorder-toggle', 'bc-toggle', 'wiki-bg', 'forget-open']  # ([3.149.0] Z-WIKIBG)
                       and b2 == [False, 'srcmenu', True] and b3 is False and b4 == [False, True, True])
        # C) + Supplement
        c0 = pg.evaluate("!!document.querySelector('.dci-suppbar')")
        pg.click('.dci-head [data-act=supp-open]')
        H.settle(pg, 150)
        c1 = [pg.evaluate("!!document.querySelector('[data-el=srcpanels] .dci-suppbar')"), pg.locator('.dci-head [data-act=supp-open]').get_attribute('aria-expanded')]
        pg.click('.dci-head [data-act=supp-open]')
        H.settle(pg, 150)
        c2 = pg.evaluate("!!document.querySelector('.dci-suppbar')")
        print('C) Leiste vorher:', c0, '| auf:', c1, '| wieder zu:', not c2)
        results.append(not c0 and c1 == [True, 'true'] and not c2)
        # E) the language in the settings
        H.open_settings(pg, 'general')
        pg.select_option('[data-el=settings] [data-f=lang]', 'es')
        H.settle(pg, 500)
        e1 = [pg.locator('.dci-head [data-act=settings-open]').get_attribute('aria-label'), pg.evaluate("!document.querySelector('[data-el=settings]').hidden"),
              pg.evaluate("[...document.querySelectorAll('.dci-set-tab')].filter(t => t.getAttribute('aria-selected') === 'true').map(t => t.dataset.topic)"),
              pg.locator('.dci-head [data-act=srcmenu]').inner_text().strip()]
        print('E) Spanisch:', e1)
        results.append(e1 == ['Ajustes', True, ['general'], 'Fuente'])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
        b = p.chromium.launch(args=H.LAUNCH_ARGS)

        # I) [3.27.2] with the companion and no Discogs tab: "open in background" stands out (item 65)
        ctx4 = H.new_context(b)
        pg4, errs4 = H.open_mb_edit(ctx4, companion=True)
        pg4.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg4)
        H.wait_for(pg4, "!!document.querySelector('.dci-head .dci-syncstatus [data-act=sync-open]')", 30)
        i1 = pg4.evaluate("""(() => { const b = document.querySelector('.dci-head .dci-syncstatus [data-act=sync-open]'); const st = getComputedStyle(b);
      return [b.textContent.trim(), st.backgroundColor, st.color, st.fontWeight]; })()""")
        print('I) Status-Knopf:', i1)
        results.append(i1[0] == 'open in background' and i1[1] == 'rgb(115, 109, 171)' and i1[2] == 'rgb(255, 255, 255)' and i1[3] in ('600', '700'))
        pg4.close()

        # D2) another browser language; D3) an update does not ask
        ctx2 = b.new_context(viewport={'width': 1500, 'height': 1000}, locale='fr-FR')
        H.install_routes(ctx2)
        H.add_mapping(ctx2)
        pg2, errs2 = H.open_mb_edit(ctx2, companion=False)
        pg2.wait_for_selector('#dci-open', timeout=20000)
        f1 = pg2.evaluate("(() => { const q = document.getElementById('dci-langask'); return q ? [q.querySelector('input:checked').value, q.querySelector('.dci-langask-hint').textContent.slice(0, 30)] : null; })()")
        ctx3 = H.new_context(b)
        ctx3.add_init_script("localStorage.setItem('dci-notice-version', JSON.stringify('3.25.0')); localStorage.setItem('dci-store-epoch', '4');")
        pg3, errs3 = H.open_mb_edit(ctx3, companion=False)
        pg3.wait_for_selector('#dci-open', timeout=20000)
        f2 = [pg3.locator('#dci-langask').count(), pg3.evaluate("localStorage.getItem('dci-lang-ask')")]
        print('D2) fr-FR:', f1, '| D3) Update:', f2)
        results.append(f1 == ['fr', 'Choisissez la langue du Credit'] and f2 == [0, None])
        results.append(not errs2 and not errs3)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_srctag3127():
    """Credits Importer 3.127.0 (collected items Z-SRCTAG, Z-ICONS, Z-SKIPVIS; rule S201): the badges of the sources.
    A) After each entry's name the badge of Discogs (its logo, white on black; a link to the release) – all badges the same square;
       Drum Guy's drums are in MusicBrainz: MusicBrainz too (head and row); no badges at the rows while an entry has one source; "Skip ⤼" a framed grey button; the tooltip of an entry's counter names it.
    B) A track "Song Three (Guitar Guy Remix)": Guitar Guy has Discogs and MusicBrainz in his head; his rows each their own badge – the
       remix MusicBrainz (a link to the recording), the guitar Discogs.
    C) ⚙ Settings → Appearance → Symbols: Text – the badges as words ("DG", "MB"); Emojis again – the logos.
    D) ⚙ Settings → Connections names the icons (X018: Dashboard Icons by Homarr Labs, Apache License 2.0; Simple Icons).
    E) (review) The dark theme: Discogs's black logo on a light square."""
    H.TITLES[2] = 'Song Three (Guitar Guy Remix)'
    H.lt(153, '7950be4d-13a3-48e7-906b-5af562e39544', 'remixer', 'artist', 'recording', ())
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    BADGES = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === name);
  if (!g) return null; const b = (x) => [x.dataset.src, x.getAttribute('href') || x.dataset.act || '', x.textContent.trim(), !!x.querySelector('img')];
  return { head: [...g.querySelectorAll('.dci-gname .dci-sbs [data-src]')].map(b),
    rows: [...g.querySelectorAll('.dci-sbs-row')].map(r => [...r.querySelectorAll('[data-src]')].map(x => x.dataset.src)),
    rowHrefs: [...g.querySelectorAll('.dci-sbs-row [data-src]')].map(x => [x.dataset.src, x.getAttribute('href') || '']) }; }"""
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
        # A)
        drum = pg.evaluate(BADGES, 'Drum Guy')
        sizes = pg.evaluate("[...new Set([...document.querySelectorAll('.dci-gname .dci-sb')].filter(x => x.getClientRects().length).map(x => { const r = x.getBoundingClientRect(); return Math.round(r.width) + 'x' + Math.round(r.height); }))]")
        dgbg = pg.evaluate("(() => { const x = document.querySelector('.dci-gname .dci-sb-dg'); return x ? getComputedStyle(x).backgroundColor : ''; })()")
        skip = pg.evaluate("(() => { const x = document.querySelector('.dci-gskip:not(.dci-gskip-back)'); const cs = getComputedStyle(x); return [x.textContent.trim(), cs.borderTopStyle, cs.backgroundColor]; })()")
        dots = pg.evaluate("[...document.querySelectorAll('.dci-yell-dot')].map(x => x.title).filter(t => /entry/.test(t))")
        print('A) Drum Guy:', drum, '| Größen:', sizes, '| DG:', dgbg, '| Skip:', skip, '| Zähler:', dots[:2])
        one = pg.evaluate("[...document.querySelectorAll('section.dci-group')].filter(g => g.querySelectorAll('.dci-gname .dci-sbs [data-src]').length === 1).map(g => [g.querySelector('.dci-gname strong').textContent.trim(), g.querySelectorAll('.dci-sbs-row').length])")
        print('   eine Quelle:', one)
        # (Drum Guy's drums are in MusicBrainz already: Discogs and MusicBrainz; an entry of one source has no badges at its rows)
        results.append(bool(drum) and [x[0] for x in drum['head']] == ['dg', 'mb'] and drum['head'][0][1].startswith('https://www.discogs.com/release/') and drum['head'][0][3]
                       and drum['rows'] == [['dg', 'mb']] and bool(one) and all(n == 0 for _, n in one) and sizes == ['20x20'] and dgbg == 'rgb(17, 17, 17)' and skip == ['Skip ⤼', 'solid', 'rgb(242, 243, 245)']
                       and bool(dots) and all('“Skip ⤼”' in t for t in dots))
        # B)
        gg = pg.evaluate(BADGES, 'Guitar Guy')
        print('B) Guitar Guy:', gg)
        results.append(bool(gg) and [x[0] for x in gg['head']] == ['dg', 'mb'] and sorted(gg['rows']) == [['dg'], ['mb']]
                       and ['mb', f'/recording/{H.REC[2]}'] in gg['rowHrefs'])
        # C)
        H.open_settings(pg, 'appearance')
        pg.click('[data-act=emoji-mode][data-mode=text]')
        H.settle(pg, 600)
        words = pg.evaluate(BADGES, 'Guitar Guy')
        pg.click('[data-act=emoji-mode][data-mode=emoji]')
        H.settle(pg, 600)
        back = pg.evaluate(BADGES, 'Guitar Guy')
        print('C) Text:', words['head'], '| zurück:', back['head'])
        results.append([x[2] for x in words['head']] == ['DG', 'MB'] and not any(x[3] for x in words['head']) and all(x[3] for x in back['head']))
        # E) ((review) the dark theme: the black logo on a light square)
        H.open_settings(pg, 'appearance')
        pg.evaluate("[...document.querySelectorAll('[data-act=theme-set][data-theme=dark]')].forEach(b => b.click())")
        H.settle(pg, 600)
        dark = pg.evaluate("(() => { const x = document.querySelector('.dci-gname .dci-sb-dg'); const lt = x.querySelector('.dci-sb-lt'), dk = x.querySelector('.dci-sb-dk'); return [getComputedStyle(x).backgroundColor, getComputedStyle(lt).display, getComputedStyle(dk).display]; })()")
        print('E) dunkel:', dark)
        results.append(dark == ['rgb(242, 242, 242)', 'none', 'block'])
        pg.evaluate("[...document.querySelectorAll('[data-act=theme-set][data-theme=light]')].forEach(b => b.click())")
        H.settle(pg, 300)
        # D)
        H.open_settings(pg, 'connections')
        conn = pg.evaluate("(() => { const r = document.querySelector('tr[data-conn=X018]'); return r ? r.textContent.replace(/\\s+/g, ' ') : ''; })()")
        print('D) X018:', conn[:160])
        results.append('Dashboard Icons by Homarr Labs (Apache License 2.0)' in conn and 'Simple Icons' in conn)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_entryhead():
    """Credits Importer 3.28.0: the head of an entry and the bar below "Import credits …" (collected items 61, 66).
    A) Only the tag of the source links to it (with ↗; its tooltip names the source's name) – the name is not repeated. [Z-SRCTAG] 3.127.0: the
       badge of Discogs after the name (a link to the release), the artist's page a text link "Discogs artist ↗".
    B) How the dashboard credits the entry: [3.32.2] the head shows the release's spelling "B. Man*" (Discogs credits Bass
       Man as "B. Man" on this release; collected item 100), its tooltip "Discogs: Bass Man", no chip "as “B. Man”" (until
       3.32.1: the name "Bass Man" and the chip) – [3.37.11] the chip "artist credit in MusicBrainz: “B. Man” (the Discogs
       spelling *)" instead, and the tooltip says what * means (collected item 161); the MusicBrainz name (no "credited as") – no chip. A row credited otherwise:
       "as “Bassman”" at the head (the spelling of the head not again; [3.38.11] "… for bass": only that row), the compact line of
       each row names its own credit.
    C) The bar below "Import credits …" (with the companion): the status as a badge (source link, "open in background")
       and ⚙ – no switches of the navigation any more; ⚙ opens the settings of the dashboard at "Discogs and Bandcamp view" ([3.30.5] "Source pages")."""
    orig = H.discogs_release


    def rel():
        d = orig()
        for ea in d['extraartists']:
            if ea['name'] == 'Bass Man':
                ea['anv'] = 'B. Man'
        d['extraartists'].append({'name': 'Bass Man', 'anv': 'B. Man', 'role': 'Vocals', 'tracks': '', 'id': 3001, 'join': ''})
        return d


    H.discogs_release = rel
    HEAD = """(name) => { const nm = (s) => { const x = s.querySelector('.dci-gname strong'); return x.dataset.name || x.textContent.trim(); };
  const g = [...document.querySelectorAll('section.dci-group')].find(s => nm(s) === name);
  if (!g) return null; const a = g.querySelector('.dci-idlink'); const c = g.querySelector('.dci-gcredit'); const st = g.querySelector('.dci-gname strong');
  return { link: a ? [a.textContent, a.getAttribute('href'), a.title] : null, badges: [...g.querySelectorAll('.dci-gname .dci-sbs [data-src]')].map(x => [x.dataset.src, x.getAttribute('href') || '']), chip: c && !c.hidden ? [c.textContent.trim(), c.title] : null,
    shown: [st.textContent.trim(), st.title || (st.closest('button.dci-ncy-name') || {}).title || ''] }; }"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 600)
        head = lambda name: pg.evaluate(HEAD, name)
        # A)
        a1 = head('Guitar Guy')
        print('A) Guitar Guy:', a1)
        # ([Z-SRCTAG] 3.127.0) the badge of Discogs after the name (the release), the artist's page a text link
        results.append(a1['link'] == ['Discogs artist ↗', 'https://www.discogs.com/artist/3002', 'Open on Discogs: Guitar Guy'] and a1['chip'] is None
                       and [x[0] for x in a1['badges']] == ['dg'] and a1['badges'][0][1].startswith('https://www.discogs.com/release/'))
        # B)
        b1 = head('Bass Man')
        sec = "section.dci-group:has(.dci-gname strong[data-name='Bass Man'])"
        rows = pg.locator(f'{sec} tr.dci-row')
        print('B) Bass Man:', b1, '| Zeilen:', rows.count())
        first = rows.nth(0).locator('[data-f=credit]')
        first.fill('Bassman')
        first.dispatch_event('change')
        H.settle(pg, 500)
        b2 = head('Bass Man')
        pg.click('.dci-head [data-act=view-toggle]')
        H.settle(pg, 400)
        lines = pg.evaluate(f"document.querySelector(\"{sec}\").querySelectorAll('.dci-cl-as').length")
        pg.click('.dci-head [data-act=view-toggle]')
        print('   anders credited:', b2, '| Zeilen mit eigenem Credit (kompakt):', lines)
        results.append(b1['shown'][0] == 'B. Man*' and b1['shown'][1].startswith('Discogs: Bass Man\n* – credited so on Discogs')
                       and b1['chip'] and b1['chip'][0] == 'artist credit in MusicBrainz: “B. Man” (the Discogs spelling *)'
                       and b1['chip'][1].startswith('Discogs credits “Bass Man” on this release as “B. Man”')
                       and b2['chip'] and b2['chip'][0] == 'as “Bassman” for bass' and lines == 2)
        # C) the bar below "Import credits …"
        pg.click('.dci-head [data-act=close]')
        H.settle(pg, 300)
        c1 = pg.evaluate("""(() => { const bar = document.getElementById('dci-controls'); return [!bar.hidden, bar.querySelectorAll('[data-sync-mode], [data-dg-status], [data-dg-hover], [data-click-toggle], [data-keep-marks], [data-dg-artwork]').length,
      !!bar.querySelector('.dci-syncstatus'), (bar.querySelector('.dci-syncstatus') || {}).textContent, !!bar.querySelector('[data-nav-settings]')]; })()""")
        pg.locator('#dci-controls [data-nav-settings]').click()
        H.settle(pg, 600)
        c2 = [pg.evaluate("!document.getElementById('dci-overlay').hidden"), pg.evaluate("!document.querySelector('[data-el=settings]').hidden"),
              pg.evaluate("[...document.querySelectorAll('.dci-set-tab')].filter(t => t.getAttribute('aria-selected') === 'true').map(t => t.dataset.topic)"),
              pg.evaluate("!!document.querySelector('[data-el=settings] .dci-set-pane [data-dg-status]')")]
        print('C) Leiste:', c1, '| ⚙ →', c2)
        results.append(c1[0] and c1[1] == 0 and c1[2] and 'Script Companion' in c1[3] and c1[4] and c2 == [True, True, ['discogs'], True])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_evask():
    """Credits Importer 3.73.0 (collected item Z-EVQ, rule S108): an event pasted into "Add entry manually" without a role.
    A) Right below the line: "The event “Vancouver Jazz Festival 1993, Day 2”: which relationship?" – "recorded at", "choose later"
       (no "video shot at": the release has no videos).
    B) "recorded at": the row is "recorded at" on the recordings (not the release), the entry folded to its compact lines; the
       question gone; the log says so.
    C) A release with a video (track 2): the question offers "video shot at" too (from 3.85.0 first both, by media type); "choose
       later" leaves the row as it was.
    D) Rule S108 off: no question.
    (From 3.88.0 with rule S136 off – on, an event without a role gets its rows at once.)"""
    EV = H.uid('fefefefe', 11)
    H.COMPANIES[1031] = ('event', EV, 'Vancouver Jazz Festival 1993, Day 2')
    H.lt(9001, H.uid('9e9e9e9e', 1), 'recorded at', 'event', 'recording', ())
    H.lt(9002, H.uid('9e9e9e9e', 2), 'recorded at', 'event', 'release', ())
    H.lt(9003, H.uid('9e9e9e9e', 3), 'video shot at', 'event', 'recording', ())
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    ASK = """(() => { const q = document.querySelector('[data-el=manual-evq]'); return q && !q.hidden ? { text: q.querySelector('span').textContent.trim(),
      btns: [...q.querySelectorAll('button')].map(b => b.textContent.trim()) } : null; })()"""
    ROW = """(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => /Vancouver Jazz Festival/.test(x.querySelector('.dci-gname').textContent));
      if (!g) return null; const r = g.querySelector('tr.dci-row'); const t = r.querySelector('[data-f=type]');
      return { type: t ? (t.selectedOptions[0] || {}).text : null, level: (r.querySelector('[data-act=level][aria-pressed=true]') || { dataset: {} }).dataset.level || null,
        folded: g.classList.contains('dci-gcompact'), cline: !!r.querySelector('.dci-cline') && getComputedStyle(r.querySelector('td.dci-c-cline') || r).display !== 'none' }; })()"""
    results = []

    def open_page(p, off=False):
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        # ([Z-EVL] 3.88.0) the question only with rule S136 off (on: at once, case evl388 of t_notes_companies.py)
        pg.evaluate(f"localStorage.setItem('dci-rules-off', JSON.stringify({['S108', 'S136'] if off else ['S136']}))")
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        pg.evaluate("document.querySelector('[data-el=manual]').hidden = false")
        H.manual_open(pg)
        pg.fill('[data-f=manual-artist]', f'https://musicbrainz.org/event/{EV}')
        pg.click('[data-act=add-manual]')
        H.wait_for(pg, "[...document.querySelectorAll('section.dci-group')].some(x => /Vancouver Jazz Festival/.test(x.textContent))", 20)
        H.settle(pg, 300)
        return pg, errs

    with sync_playwright() as p:
        pg, errs = open_page(p)
        a = pg.evaluate(ASK)
        print('A)', a)
        results.append(a == {'text': 'The event “Vancouver Jazz Festival 1993, Day 2”: which relationship?', 'btns': ['recorded at', 'choose later']})
        pg.click('[data-el=manual-evq] [data-type="recorded at"]')
        H.settle(pg, 400)
        r = pg.evaluate(ROW)
        logs = [x[9:] for x in pg.locator('#dci-log li').all_inner_texts() if x[9:].startswith('Event ')]
        print('B)', r, '| Frage:', pg.evaluate(ASK), '| Log:', logs)
        results.append(r and r['type'] == 'recorded at' and r['level'] == 'recording' and r['folded'] and pg.evaluate(ASK) is None
                       and logs == ['Event Vancouver Jazz Festival 1993, Day 2: recorded at (on the recordings; the level changes with a click)'] and not errs)
    H.VIDEO_TRACKS.add(1)
    with sync_playwright() as p:
        pg, errs = open_page(p)
        c = pg.evaluate(ASK)
        pg.click('[data-el=manual-evq] [data-act=manual-evq-later]')
        H.settle(pg, 300)
        r2 = pg.evaluate(ROW)
        print('C)', c, '| danach:', pg.evaluate(ASK), r2)
        # ([Z-EVA] 3.85.0, S132) audio and video: "both" first – a row for each by media type
        results.append(c and c['btns'] == ['recorded at + video shot at (by media type)', 'recorded at', 'video shot at', 'choose later'] and pg.evaluate(ASK) is None and r2 and r2['type'] != 'recorded at' and not errs)
    with sync_playwright() as p:
        pg, errs = open_page(p, off=True)
        d = pg.evaluate(ASK)
        print('D)', d)
        results.append(d is None)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_manualtop():
    """Credits Importer 3.18.0: "Add entry manually" as one line, always in view above the date pool (collected item 25).
    A) The line (title, entry, role, "Add", "?") stands in the sticky block, above "Dates & tracks"; the explanation is the
       tooltip of its title and of the entry field (no paragraph any more); the search links come with "?".
    B) Scrolled down to the works matrix (window): the line is still at the top of the dashboard, the pool below it.
    C) An entry added from there: its row is shown where it was added (scrolled into view below the sticky block, lit up).
    D) In the page (setting "In the page"): the block with the line sticks to the top of the browser window."""
    EXTRA = H.uid('dddddddd', 31)
    H.ARTISTS[3031] = (EXTRA, 'Extra Person')
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    LINE = """(() => { const st = document.querySelector('[data-el=stick]'); const m = st && st.querySelector('[data-el=manual]');
  if (!m) return null; const kids = [...st.children].map(c => c.dataset.el);
  const t = m.querySelector('.dci-manual-title'); const s = m.querySelector('[data-el=manual-search]');
  return { kids, hidden: m.hidden, title: t.textContent.trim(), tip: t.title, fieldTip: m.querySelector('[data-f=manual-artist]').title,
    fields: [...m.querySelectorAll('input, button')].map(x => x.dataset.f || x.dataset.act), paragraph: !!m.querySelector('p, h3'),
    search: s.hidden, links: s.querySelectorAll('a[target=_blank]').length }; })()"""
    POS = """(() => { const body = document.querySelector('[data-el=body]'); const m = document.querySelector('[data-el=manual]');
  const d = document.querySelector('[data-el=dates]'); const b = body.getBoundingClientRect();
  return { scrolled: Math.round(body.scrollTop), manual: Math.round(m.getBoundingClientRect().top - b.top), dates: Math.round(d.getBoundingClientRect().top - m.getBoundingClientRect().bottom),
    pad: body.style.scrollPaddingTop }; })()"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 500)
        # A) ([Z-ADDENTRYFOLD] 3.232.0, S566: opened with "＋ Entry" first)
        H.manual_open(pg)
        a1 = pg.evaluate(LINE)
        pg.locator('[data-el=manual] [data-act=manual-search]').evaluate('b => b.click()')
        a2 = pg.evaluate(LINE)
        exp = pg.locator('[data-el=manual] [data-act=manual-search]').get_attribute('aria-expanded')
        pg.locator('[data-el=manual] [data-act=manual-search]').evaluate('b => b.click()')
        print('A) Zeile:', a1)
        print('   „?“:', a2['search'], a2['links'], exp)
        results.append(a1 is not None and a1['kids'] == ['manual', 'dates'] and not a1['hidden'] and a1['title'] == 'Add entry manually'
                       and a1['tip'].startswith('Add any MusicBrainz entry') and a1['fieldTip'] == a1['tip'] and not a1['paragraph']
                       and a1['fields'] == ['manual-open', 'manual-artist', 'manual-role', 'add-manual', 'manual-search'] and a1['search'] and a1['links'] == 11
                       and a2['search'] is False and exp == 'true')
        # B) scrolled down
        pg.evaluate("document.querySelector('[data-el=works]').scrollIntoView({ block: 'start' })")
        H.settle(pg, 300)
        b1 = pg.evaluate(POS)
        print('B) gescrollt:', b1)
        results.append(b1['scrolled'] > 300 and -2 <= b1['manual'] <= 2 and 0 <= b1['dates'] <= 2 and b1['pad'].endswith('px'))
        # C) add from there
        H.manual_open(pg)
        pg.fill('[data-f=manual-artist]', f'https://musicbrainz.org/artist/{EXTRA}')
        pg.fill('[data-f=manual-role]', 'Mixed By')
        pg.locator('[data-act=add-manual]').evaluate('b => b.click()')
        H.wait_for(pg, f"{LOGS}.some(x => /Extra Person/.test(x))", 20)
        H.settle(pg, 300)
        c1 = pg.evaluate("""(() => { const g = [...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === 'Extra Person');
      const tr = g && g.querySelector('tr.dci-row'); if (!tr) return null; const st = document.querySelector('[data-el=stick]').getBoundingClientRect();
      const r = tr.getBoundingClientRect(); const body = document.querySelector('[data-el=body]').getBoundingClientRect();
      return [tr.classList.contains('dci-flash'), Math.round(r.top - st.bottom) >= 0, r.bottom <= body.bottom + 1,
        document.querySelector('[data-f=manual-artist]').value, document.querySelector('[data-f=manual-role]').value]; })()""")
        print('C) hinzugefügt:', c1, [x for x in pg.evaluate(LOGS) if 'Extra Person' in x])
        results.append(c1 is not None and c1[:3] == [True, True, True] and c1[3:] == ['', ''])
        # D) in the page
        H.toggle_place(pg)
        H.settle(pg, 500)
        pg.evaluate("window.scrollTo(0, document.querySelector('[data-el=works]').getBoundingClientRect().top + window.scrollY - 300)")
        H.settle(pg, 300)
        d1 = pg.evaluate("""(() => { const st = document.querySelector('[data-el=stick]'); const m = st.querySelector('[data-el=manual]');
      return [Math.round(window.scrollY), Math.round(st.getBoundingClientRect().top), Math.round(m.getBoundingClientRect().top), document.documentElement.style.scrollPaddingTop]; })()""")
        print('D) in der Seite:', d1)
        results.append(d1[0] > 300 and d1[1] == 0 and d1[2] >= 0 and d1[2] <= 2 and d1[3].endswith('px'))
        H.toggle_place(pg)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_msgs():
    """Credits Importer 3.27.3: the messages at the top close and fold (collected item 56).
    A) After the import two messages (dates from the notes): a line "▾ 2 messages" above them, each with ✕ (a symbol – the
       text of the message stays as it was).
    B) ✕ closes one; with one message left the fold line is gone.
    C) Two messages again (an error: "no Discogs release or Bandcamp album recognized"): "▾ 2 messages" folds them in –
       "▸ 2 messages", nothing else shown; a new warning or error unfolds them.
    D) A new import ("Delete stored import …", the release imported afresh) shows its messages again, unfolded: closed means
       until the next import."""
    # [3.30.8] the shared month of "March 1–3, 2001" no longer counts as a date without a group: a date that really has none
    _orig_rel = H.discogs_release


    def _rel():
        d = _orig_rel()
        # ([Z-RELDATE] 3.132.0) not a story's date – "The band met on 4 July 2000." is only mentioned now (S220)
        d['notes'] += ' Berlin, 4 July 2000.'
        return d


    H.discogs_release = _rel

    MSGS = """(() => { const el = document.querySelector('[data-el=msgs]'); const head = el.querySelector('.dci-msgs-fold');
  return { head: head ? head.textContent.replace(/\\s+/g, ' ').trim() : null, expanded: head ? head.getAttribute('aria-expanded') : null,
    msgs: [...el.querySelectorAll('.dci-msg')].map(m => [m.textContent.trim().slice(0, 40), !!m.querySelector('.dci-msg-x svg')]) }; })()"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 600)
        st = lambda: pg.evaluate(MSGS)
        # A)
        a1 = st()
        print('A)', a1)
        results.append(a1['head'] == '▾ 2 messages' and a1['expanded'] == 'true' and len(a1['msgs']) == 2 and all(x[1] for x in a1['msgs'])
                       and a1['msgs'][0][0].startswith('2 dates from the notes were placed'))
        # B)
        pg.click('[data-el=msgs] .dci-msg >> nth=0 >> .dci-msg-x')
        H.settle(pg, 200)
        b1 = st()
        print('B) eine geschlossen:', b1)
        results.append(b1['head'] is None and len(b1['msgs']) == 1 and b1['msgs'][0][0].startswith('1 date from the notes has no word'))
        # C) an error: two again; fold; a new error unfolds
        H.src_menu(pg)
        pg.fill('[data-f=discogs-input]', 'no release here')
        pg.click('[data-act=discogs-load]')
        H.settle(pg, 300)
        c1 = st()
        pg.click('[data-act=msgs-fold]')
        H.settle(pg, 200)
        c2 = st()
        H.src_menu(pg)
        pg.fill('[data-f=discogs-input]', 'still nothing')
        pg.click('[data-act=discogs-load]')
        H.settle(pg, 300)
        c3 = st()
        print('C) zwei:', c1['head'], '| eingeklappt:', c2, '| neuer Fehler:', c3['head'], c3['expanded'], len(c3['msgs']))
        results.append(c1['head'] == '▾ 2 messages' and c2 == {'head': '▸ 2 messages', 'expanded': 'false', 'msgs': []}
                       and c3['head'] == '▾ 3 messages' and c3['expanded'] == 'true' and len(c3['msgs']) == 3)
        pg.click('[data-act=msgs-fold]')
        H.settle(pg, 200)
        # D) a new import from scratch ("Delete stored import …"): its messages again, unfolded
        H.src_menu(pg, 'forget-open')
        pg.click('[data-act=forget-do]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 600)
        d1 = st()
        print('D) neuer Import:', d1)
        results.append(d1['head'] == '▾ 2 messages' and d1['expanded'] == 'true' and any(m[0].startswith('2 dates from the notes were placed') for m in d1['msgs']))
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_bar():
    """Page bar and pools: the language is chosen before the dashboard is opened – [3.27.1] in the question after the
    installation (the page bar has no language list any more), later in ⚙ Settings → General; "Dates & tracks"
    folds also at its bottom; folded, the date pool stays in the bar (on by default) and its dates can be dragged
    onto rows from there; drag hints; the common month/year of recording periods (D014); "Horn [French]",
    "Flugel Horn" without role credit; "Produced By" in "Companies, etc." is producer – since 3.344.0 (S969) of an artist of that name, not of a
    label (MusicBrainz has no producer of a label)."""
    import re
    from common_rows import drag, date_field

    for i, n in [(9110, 'French horn'), (9111, 'horn'), (9112, 'flugelhorn')]:
        H.attr(i, n, 14, 14)
        H.LINKED['link_attribute_type'][str(i)] = H.ATTRS[i]
    orig = H.discogs_release


    def rel():
        d = orig()
        d['notes'] += '\nOverdubs recorded June 3 to September 30, 2002.\nStrings recorded December 2003 to January 2004.'
        ex = lambda name, role, i: {'name': name, 'anv': '', 'role': role, 'tracks': '', 'id': i, 'join': ''}
        d['extraartists'] += [ex('Keys Guy', 'Horn [French], Flugel Horn', 3003)]
        d['companies'].append({'name': 'Bob Producer', 'entity_type_name': 'Produced By', 'id': 1006, 'catno': ''})
        return d


    H.discogs_release = rel
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        # 1) [3.27.1] the language: the question after the installation (no language list in the page bar), then the settings
        lab = lambda: re.sub(r'\s+', ' ', pg.locator('#dci-launcher').inner_text())
        print('1) Seitenleiste:', lab()[:120], '| Liste:', pg.locator('#dci-launcher [data-dci-lang]').count())
        ok1 = pg.locator('#dci-launcher [data-dci-lang]').count() == 0 and 'Language' not in lab()
        pg.check('#dci-langask input[value=de]')
        pg.click('#dci-langask .dci-langask-ok'); H.settle(pg, 300)
        print('   nach „Deutsch“ + OK:', lab()[:120], '| gespeichert:', pg.evaluate("localStorage.getItem('dci-lang')"))
        ok1 = ok1 and 'Credits importieren' in lab() and 'Sprache' not in lab() and pg.locator('#dci-overlay').count() == 0
        H.open_dashboard(pg)
        H.settle(pg, 300)
        H.open_settings(pg, 'general')  # [3.26.0] the language is only in the settings
        ok1 = ok1 and pg.locator('#dci-title .dci-title-full').inner_text() == 'Credits Importer' and pg.locator('[data-f=lang]').input_value() == 'de'
        pg.select_option('[data-f=lang]', 'en'); H.settle(pg, 300)
        ok1 = ok1 and 'Import credits' in lab()
        print('   Dashboard Deutsch, in den Einstellungen zurück auf Englisch → Seitenleiste:', lab()[:40], ok1)
        # 2) D014: common month / year of recording periods
        chips = [re.sub(r'\s+', ' ', c) for c in pg.evaluate("[...document.querySelectorAll('.dci-pchip-date .dci-chip-main')].map(b => __chipText(b))")]
        print('2) Pool:', chips)
        # names are made when the dates are found – here the dashboard was in German
        ok2 = any(c.startswith('Performance 1 (Monat) · 2001-03') for c in chips) and any(c.startswith('Performance 2 (Jahr) · 2002 ') for c in chips) \
            and any(c.startswith('Performance 3 · 2003-12 – 2004-01') for c in chips) and len(chips) == 6
        # 3) drag hints; folding at the bottom; folded, the date pool stays and its dates can be dragged onto rows
        hints = pg.locator('.dci-drag-hint').count()
        pg.click('.dci-pools-fold'); H.settle(pg, 200)
        kept = pg.locator('.dci-pools-kept .dci-pchip-date').count()
        print('3) Hinweise:', hints, '| unten eingeklappt → offen:', pg.locator('.dci-pools-toggle').get_attribute('aria-expanded'), '| oben behalten:', kept)
        row = pg.locator('.dci-group').filter(has=pg.locator('.dci-gname', has_text='Drum Guy')).first.locator('tr.dci-row').first
        rid = row.get_attribute('data-row')
        perf = pg.evaluate("[...document.querySelectorAll('.dci-pools-kept .dci-pchip-date')].find(c => __chipText(c).includes('Performance 1 ·')).dataset.id")
        drag(pg, f'.dci-pools-kept .dci-pchip-date[data-id="{perf}"] .dci-chip-main', f'tr[data-row="{rid}"] .dci-c-date')
        year = date_field(row, 'rd-by')
        print('   eingeklappt auf Drum Guy gezogen:', year)
        ok3 = hints == 1 and pg.locator('.dci-pools-toggle').get_attribute('aria-expanded') == 'false' and kept == len(chips) and year == '2001'
        pg.click('.dci-pools-toggle'); H.settle(pg, 150)
        pg.uncheck('[data-f=pools-keep]'); pg.click('.dci-pools-fold'); H.settle(pg, 150)
        ok3 = ok3 and pg.locator('.dci-pools-kept').count() == 0 and pg.evaluate("localStorage.getItem('dci-pools-keep')") == 'false'
        print('   „oben behalten“ aus → Pool eingeklappt weg:', pg.locator('.dci-pools-kept').count() == 0)
        # 4) instruments and producer
        def rowinfo(raw):
            tr = pg.locator('tr.dci-row').filter(has=pg.locator(f'.dci-drole[data-raw="{raw}"]')).first
            typ = tr.locator('[data-f=type]').evaluate("s => s.options[s.selectedIndex] ? s.options[s.selectedIndex].text : ''")
            prim = tr.locator('[data-f=primary]').input_value() if tr.locator('[data-f=primary]').count() else ''
            rc = tr.locator('[data-f=role-credit]').input_value() if tr.locator('[data-f=role-credit]').count() else ''
            return typ, prim, rc
        horn, flugel, prod = rowinfo('Horn [French]'), rowinfo('Flugel Horn'), rowinfo('Produced By')
        # ([F-LABELROLE] 3.344.0, S969) MusicBrainz has no producer of a label: "Produced By" of the companies an artist of that name, no company any more
        ctype = 'producer' if not pg.locator('[data-el=companies] .dci-group').filter(has=pg.locator('.dci-gname', has_text='Bob Producer')).count() else 'company'
        print('4) Horn [French]:', horn, '| Flugel Horn:', flugel, '| Produced By:', prod, '| Companies „Produced By“:', ctype)
        ok4 = horn == ('instrument', 'French horn', '') and flugel == ('instrument', 'flugelhorn', '') and prod[0] == 'producer' and ctype == 'producer'
        print('Ergebnis:', 'OK' if all([ok1, ok2, ok3, ok4]) else 'FEHLER', [ok1, ok2, ok3, ok4], '| Fehler:', errs)
        b.close()


def case_chrome3170():
    """Credits Importer 3.170.0 (F-HEADCOUNT): head and footer.
    A) Default (words): Search, Mapping rules, Statistics, Settings, More and Close in the open, each with a visible word; the view, the
       text size, the window, the log and the keyboard shortcuts are not shown until "More" is open; no ▲ ▼, no ‹ › in the footer.
    B) "More" opens its list (five entries with words), Escape closes it and the focus is on "More" again; "Compact" in it switches the view.
    C) The footer: the counters with words ("… question", "… suggestion"), a counter at 0 is not shown; "Options" is a list at full width.
    D) The incomplete rows: a click goes to the next one, Shift+click to the one before.
    E) ⚙ Settings → Appearance → "Head and footer: Symbols": no words in the head, the counters as "● n"; stored; "Words" brings them back.
    F) (F-TOOLTIPLEN) Tooltips are one sentence: no tooltip of the dashboard and the open settings (each part of one joined with " – ") is longer than 130 characters
       except those of ⓘ and the notes of the rules ("R096: …"); a switch whose tooltip has more to say has an ⓘ with the full text; "Help" (More) shows the full text of what the pointer is on in a
       line above the footer, Escape ends it."""
    results = []
    VIS = "(e) => !!e && e.getClientRects().length > 0 && getComputedStyle(e).visibility !== 'hidden'"
    HEAD = f"""(() => {{ const vis = {VIS}; const h = document.querySelector('.dci-head-tools');
      return [...h.querySelectorAll('[data-act]')].filter(vis).map(b => [b.dataset.act, (() => {{ const l = b.querySelector('.dci-hlabel'); return l && vis(l) ? l.textContent.trim() : ''; }})()]); }})()"""
    FOOT = f"""(() => {{ const vis = {VIS}; const f = document.querySelector('.dci-foot-bar');
      return {{ acts: [...new Set([...f.querySelectorAll('[data-act]')].filter(vis).map(b => b.dataset.act))], yell: [...f.querySelectorAll('.dci-yell-c')].filter(vis).map(c => c.textContent.trim()),
        zero: f.querySelectorAll('.dci-yell-zero').length, arrows: [...f.querySelectorAll('button')].filter(b => /^[‹›▲▼]$/.test(b.textContent.trim())).length,
        checks: [...f.querySelectorAll('.dci-foot-optlist input')].filter(vis).length }}; }})()"""
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        H.CHROME = None
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 500)
        a = pg.evaluate(HEAD)
        fa = pg.evaluate(FOOT)
        print('A)', a, '|', fa)
        results.append([x[0] for x in a] == ['search-open', 'rules', 'stats-open', 'settings-open', 'head-more', 'close'] and all(x[1] for x in a) and fa['arrows'] == 0
                       and not any(x in fa['acts'] for x in ('jump-top', 'jump-bottom', 'inc-prev', 'yell-prev')))
        pg.click('.dci-head [data-act=head-more]'); H.settle(pg, 200)
        b1 = pg.evaluate(HEAD)
        more = [x for x in b1 if x[0] in ('view-toggle', 'focus-toggle', 'zoom-out', 'zoom-in', 'window-reset', 'log', 'keys-open', 'help-mode')]
        pg.keyboard.press('Escape'); H.settle(pg, 200)
        b2 = [pg.evaluate(HEAD), pg.evaluate("(document.activeElement || {}).dataset && document.activeElement.dataset.act")]
        v0 = pg.evaluate("document.getElementById('dci-overlay').classList.contains('dci-compact')")
        pg.click('.dci-head [data-act=head-more]'); pg.click('.dci-head-morelist [data-act=view-toggle]'); H.settle(pg, 400)
        v1 = [pg.evaluate("document.getElementById('dci-overlay').classList.contains('dci-compact')"), pg.evaluate("document.querySelector('[data-el=head-more]').classList.contains('dci-open')")]
        print('B)', more, '| nach Escape:', len(b2[0]), b2[1], '| Ansicht:', v0, v1)
        # ((3.244.0, S612) "Focus" in "More" too)
        results.append([x[0] for x in more] == ['view-toggle', 'focus-toggle', 'zoom-out', 'zoom-in', 'window-reset', 'log', 'keys-open', 'help-mode'] and all(x[1] for x in more if not x[0].startswith('zoom'))
                       and len(b2[0]) == 6 and b2[1] == 'head-more' and v1 == [not v0, False])
        c = pg.evaluate(FOOT)
        pg.click('[data-act=foot-opts]'); H.settle(pg, 200)
        c2 = pg.evaluate(FOOT)
        pg.keyboard.press('Escape'); H.settle(pg, 200)
        print('C)', c, '| Options offen:', c2['checks'])
        results.append(all(re.search(r'^\d+ (question|suggestion|open point)s?$', y) for y in c['yell'] if not y.startswith(('🖼', 'Image'))) and len(c['yell']) >= 1
                       and c['checks'] == 0 and c2['checks'] == 2 and 'foot-opts' in c['acts'])
        pos = lambda: (re.search(r'(\d+)/(\d+)', pg.evaluate("document.querySelector('[data-el=sum]').textContent")) or [None, '0', '0'])  # noqa: E731
        inc = pg.locator('[data-el=sum] [data-act=inc-next]')
        d = []
        if inc.count():
            inc.click(); H.settle(pg, 300); d.append(pos()[1])
            inc.click(); H.settle(pg, 300); d.append(pos()[1])
            inc.click(modifiers=['Shift']); H.settle(pg, 300); d.append(pos()[1])
        print('D)', d, 'von', pos()[2] if inc.count() else '-')
        results.append(inc.count() == 1 and (d == ['1', '2', '1'] or (pos()[2] == '1' and d == ['1', '1', '1'])))
        H.open_settings(pg, 'appearance')
        pg.click('[data-act=chrome-mode][data-mode=symbols]'); H.settle(pg, 400)
        e1 = [pg.evaluate(HEAD), pg.evaluate(FOOT), pg.evaluate("localStorage.getItem('dci-chrome')")]
        pg.click('[data-act=chrome-mode][data-mode=words]'); H.settle(pg, 400)
        e2 = [pg.evaluate(HEAD), pg.evaluate(FOOT), pg.evaluate("localStorage.getItem('dci-chrome')")]
        print('E)', e1, '|', e2[1]['yell'], e2[2])
        results.append(not any(x[1] for x in e1[0]) and len(e1[0]) == 6 and all(re.search(r'^● \d+$', y) for y in e1[1]['yell'] if not y.startswith('🖼')) and e1[2] == '"symbols"'
                       and all(x[1] for x in e2[0]) and e2[1]['yell'] == c['yell'] and e2[2] is None)
        H.open_settings(pg, 'staging')
        long = pg.evaluate("[...document.querySelectorAll('#dci-overlay [title]')].filter(e => !e.matches('.dci-info') && !/^[A-Z]\\d{3}: /.test(e.title) && e.title.split(' – ').some(x => x.length > 130)).map(e => e.title.slice(0, 60))")
        info = pg.evaluate("""(() => { const cbx = document.querySelector('[data-el=settings] [data-f=fill-credits]'); const row = cbx && cbx.closest('.dci-set-row');
          const i = row && row.querySelector('.dci-set-more'); return [cbx ? cbx.closest('label').title : '', i ? i.title.length : 0]; })()""")
        pg.click('.dci-head [data-act=head-more]'); pg.click('.dci-head-morelist [data-act=help-mode]'); H.settle(pg, 200)
        strip0 = pg.evaluate("(() => { const s = document.querySelector('[data-el=help-strip]'); return [!s.hidden, s.textContent.trim().slice(0, 40)]; })()")
        pg.hover('[data-el=settings] [data-f=fill-credits]'); H.settle(pg, 200)
        strip1 = pg.evaluate("document.querySelector('[data-el=help-text]').textContent")
        pg.keyboard.press('Escape'); H.settle(pg, 200)
        strip2 = pg.evaluate("document.querySelector('[data-el=help-strip]').hidden")
        print('F) lange Tooltips:', long, '| ⓘ:', info, '| Hilfe:', strip0, len(strip1), strip1[:70], strip2)
        results.append(not long and 0 < len(info[0]) <= 130 and info[1] > 130 and strip0[0] and strip0[1].startswith('Help is on') and len(strip1) == info[1] and strip2)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_compacthint():
    """Credits Importer 3.34.23: an arrow at "Compact | Full" (collected item 143). (3.73.0, Z-CPV) The compact view is the default:
    the arrow points to the full view now.
    A) The compact view, nothing stored about the arrow: the dashboard's head shows the arrow below the symbol (its tip below the
       symbol), the text says what the full view is ("Try the full view …"); what lies below it can still be clicked.
    B) The symbol switches to full: the arrow is gone, stored; back to compact and a new page: still gone.
    C) ⚙ Settings → "Reset all settings": the compact view and the arrow are back; ✕ closes it for good (stored), ↺ of Appearance
       brings it back.
    D) (3.73.0) Who used the script before (its storage generation set) and never chose a view: the full view kept, no arrow; a
       browser that never ran the script: the compact view with the arrow; a view chosen before: no arrow.
    (3.230.0, Z-COMPACTHINT, S558) The hint says the compact view is recommended ("Compact view (recommended) – …"); in the full view of
    who used the script before and never chose a view: "The compact view is recommended – …" (with S558 off: as before)."""
    results = []
    HINT = """(() => { const h = document.querySelector('.dci-head .dci-hint-compact'); const b = document.querySelector('.dci-head [data-act=view-toggle]');
      if (!h) return null; const r = h.querySelector('.dci-hint-bubble').getBoundingClientRect(); const br = b.getBoundingClientRect();
      const tip = getComputedStyle(h.querySelector('.dci-hint-bubble'), '::before');
      return { text: h.querySelector('.dci-hint-text').textContent, below: r.top >= br.bottom - 2, near: r.right >= br.left && r.left <= br.right + 40,
        through: getComputedStyle(h).pointerEvents === 'none', tip: tip.content !== 'none' }; })()"""
    VIEW = "document.getElementById('dci-overlay').classList.contains('dci-compact') ? 'compact' : 'full'"
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False, view='compact')
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        pg.evaluate("localStorage.removeItem('dci-hint-compact')")
        H.open_dashboard(pg)
        H.settle(pg, 800)
        a = pg.evaluate(HINT)
        print('A) Pfeil:', a)
        results.append(bool(a) and a['text'].startswith('Compact view (recommended)') and a['below'] and a['near'] and a['through'] and a['tip'])
        # B) switched
        pg.click('.dci-head [data-act=view-toggle]')
        H.settle(pg, 300)
        b1 = [pg.evaluate(HINT), pg.evaluate("localStorage.getItem('dci-hint-compact')"), pg.evaluate(VIEW)]
        pg.click('.dci-head [data-act=view-toggle]')
        H.settle(pg, 300)
        b2 = pg.evaluate(HINT)
        pg.close()
        pg, errs2 = H.open_mb_edit(ctx, companion=False, view='compact')
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 800)
        b3 = pg.evaluate(HINT)
        print('B) nach dem Umschalten:', b1, '| wieder kompakt:', b2, '| neue Seite:', b3)
        results.append(b1 == [None, 'true', 'full'] and b2 is None and b3 is None)
        # C) reset all settings, ✕, ↺ of Appearance
        H.open_settings(pg)
        pg.click('[data-el=settings] [data-act=reset-open]')
        H.settle(pg, 200)
        pg.click('[data-act=reset-do]')
        H.settle(pg, 2500)
        c1 = [bool(pg.evaluate(HINT)), pg.evaluate(VIEW)]
        pg.click('.dci-head .dci-hint-compact [data-act=hint-compact-close]')
        H.settle(pg, 300)
        c2 = [pg.evaluate(HINT), pg.evaluate("localStorage.getItem('dci-hint-compact')")]
        H.open_settings(pg, 'appearance')
        pg.locator('[data-el=settings] [data-act=settings-reset]').first.evaluate('b => b.click()')
        H.settle(pg, 500)
        c3 = pg.evaluate(HINT)
        print('C) nach „Reset all“:', c1, '| ✕:', c2, '| ↺ Appearance:', bool(c3))
        results.append(c1 == [True, 'compact'] and c2 == [None, 'true'] and bool(c3))
        print('Fehler:', errs + errs2)
        results.append(not errs and not errs2)
        pg.close()
        # D) the default for who used the script before, a new browser, a view chosen before
        d = []
        for init in ("localStorage.setItem('dci-store-epoch', '4')", "", "localStorage.setItem('dci-store-epoch', '4'); localStorage.setItem('dci-view', JSON.stringify('compact'))"):
            c = H.new_context(b)
            if init:
                c.add_init_script(f"if (!localStorage.getItem('dci-view-kept') && !sessionStorage.getItem('t-init')) {{ sessionStorage.setItem('t-init', '1'); {init}; }}")
            if init:
                pg, e3 = H.open_mb_edit(c, companion=False, view=None)
            else:
                # (a browser that never ran the script: none of the harness's presets – they set its storage generation)
                pg = c.new_page()
                e3 = H.errors_of(pg)
                pg.goto(f'https://musicbrainz.org/release/{H.REL}/edit-relationships')
                pg.add_script_tag(content=H.MAIN)
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.settle(pg, 800)
            hv = pg.evaluate(HINT)
            d.append([pg.evaluate(VIEW), bool(hv), not e3])
            if hv and d[-1][0] == 'full':
                d[-1].append(hv['text'].startswith('The compact view is recommended'))
            # ((review) a second start: the same – the fresh browser stays compact)
            pg.reload()
            pg.add_script_tag(content=H.MAIN)
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.settle(pg, 800)
            d[-1].append(pg.evaluate(VIEW))
            c.close()
        print('D) vorher benutzt, neu, gewählt:', d)
        results.append(d == [['full', True, True, True, 'full'], ['compact', True, True, 'compact'], ['compact', False, True, 'compact']])
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_keys():
    """Credits Importer 3.36.3: ⌨ in the head.
    A) ⌨ (before ⤢; until 3.36.4 before ⓘ) opens the shortcuts below the head: the groups (the pages, the release editor, the dashboard, the media
       choice, the window "Text from cover art"), Alt+⇧ Shift+D, Esc, Ctrl+Alt+Enter, Alt+↑ / Alt+↓ … – the keys of this
       computer (Linux here: "Windows, Linux").
    B) Esc closes them (the dashboard stays open), the focus back on ⌨; ⌨ opens them again, ✕ closes them.
    C) As a Mac ("MacIntel"): ⌥ Option, ⌃ Control, ⌘ Command, ↩ Return."""
    KEYS = """(() => { const el = document.querySelector('#dci-overlay [data-el=keys]'); const b = document.querySelector('.dci-head [data-act=keys-open]');
      return { shown: !!el && !el.hidden, expanded: b ? b.getAttribute('aria-expanded') : null, title: b ? b.title : '',
        groups: el ? [...el.querySelectorAll('h3')].map(h => h.textContent.trim()) : [], system: el && el.querySelector('.dci-keys-head .dci-sub') ? el.querySelector('.dci-keys-head .dci-sub').textContent : '',
        keys: el ? [...el.querySelectorAll('tr th[scope=row]')].map(t => t.textContent.replace(/\\s+/g, ' ').trim()) : [] }; })()"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        pg.click('.dci-head [data-act=keys-open]')
        H.settle(pg, 300)
        a = pg.evaluate(KEYS)
        print('A)', a)
        results.append(a['shown'] and a['expanded'] == 'true' and a['title'] == 'Keyboard shortcuts' and a['system'] == 'the keys of this computer (Windows, Linux)'
                       and a['groups'] == ['On the pages of MusicBrainz with the script', 'In the release editor (Add release, Edit release)', 'In the dashboard',
                                           'In the media choice', 'In the window “Text from cover art”']
                       and a['keys'][:3] == ['Alt+⇧ Shift+D', 'Esc', 'Ctrl+Alt+Enter'] and 'Alt+↑ / Alt+↓' in a['keys'] and 'Ctrl+mouse wheel' in a['keys'])
        pg.keyboard.press('Escape')
        H.settle(pg, 300)
        b1 = [pg.evaluate(KEYS)['shown'], pg.evaluate("!document.getElementById('dci-overlay').hidden"), pg.evaluate("(document.activeElement || {}).dataset ? document.activeElement.dataset.act : ''")]
        pg.click('.dci-head [data-act=keys-open]')
        H.settle(pg, 200)
        pg.click('#dci-overlay [data-el=keys] .dci-keys-head [data-act=keys-open]')
        H.settle(pg, 200)
        b2 = pg.evaluate(KEYS)
        print('B) Esc:', b1, '| ✕:', b2['shown'], b2['expanded'])
        results.append(b1 == [False, True, 'keys-open'] and b2['shown'] is False and b2['expanded'] == 'false')
        ctx.close()
        ctx = H.new_context(b)
        ctx.add_init_script("Object.defineProperty(navigator, 'platform', { get: () => 'MacIntel' }); try { Object.defineProperty(navigator, 'userAgentData', { get: () => undefined }); } catch (e) {}")
        pg, errs2 = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        pg.click('.dci-head [data-act=keys-open]')
        H.settle(pg, 300)
        c = pg.evaluate(KEYS)
        print('C) Mac:', c['system'], c['keys'])
        results.append(c['system'] == 'the keys of this computer (Mac)' and c['keys'][:3] == ['⌥ Option+⇧ Shift+D', 'Esc', '⌃ Control+⌥ Option+↩ Return']
                       and '⌘ Command+V' in c['keys'] and '⌥ Option+↑ / ⌥ Option+↓' in c['keys'])
        print('Fehler:', errs, errs2)
        results.append(not errs and not errs2)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_anvcredit():
    """Credits Importer 3.37.11: the Discogs spelling as the artist credit in MusicBrainz, in the matrix view (collected item 161).
    A) "Ken Ansell" credited "Kenneth Ansell" on the release: the head "Kenneth Ansell*" with the chip "artist credit in MusicBrainz:
       “Kenneth Ansell” (the Discogs spelling *)"; the field "Artist credit for all roles" has it; the log names it.
    B) The credit emptied in that field: the chip goes (the MusicBrainz name), the * stays (the spelling of the release)."""
    H.ENTRIES_VIEW = 'matrix'
    orig = H.discogs_release

    def rel():
        d = orig()
        d['extraartists'].append({'name': 'Ken Ansell', 'anv': 'Kenneth Ansell', 'role': 'Engineer', 'tracks': '', 'id': 1373157, 'join': ''})
        return d

    H.discogs_release = rel
    HEAD = """(() => { const g = [...document.querySelectorAll('section.dci-group')].find(s => (s.querySelector('.dci-gname strong').dataset.name || '') === 'Ken Ansell');
      if (!g) return null; const c = g.querySelector('.dci-gcredit'); const st = g.querySelector('.dci-gname strong');
      return { shown: st.textContent.trim(), chip: c && !c.hidden ? c.textContent.trim() : null, field: (g.querySelector('[data-f=artist-credit-all]') || {}).value }; })()"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 600)
        a = pg.evaluate(HEAD)
        logs = [x[9:] for x in pg.locator('#dci-log li').all_inner_texts() if 'Discogs spellings' in x]
        print('A)', a, '| Protokoll:', logs)
        results.append(a == {'shown': 'Kenneth Ansell*', 'chip': 'artist credit in MusicBrainz: “Kenneth Ansell” (the Discogs spelling *)', 'field': 'Kenneth Ansell'}
                       and logs == ['Artist credits from the Discogs spellings (*): Kenneth Ansell (Ken Ansell)'])
        sec = "section.dci-group:has(.dci-gname strong[data-name='Ken Ansell'])"
        pg.fill(f'{sec} [data-f=artist-credit-all]', '')
        pg.click(f'{sec} [data-act=artist-credit-all]')
        H.settle(pg, 500)
        b2 = pg.evaluate(HEAD)
        print('B)', b2)
        results.append(b2 and b2['shown'] == 'Kenneth Ansell*' and b2['chip'] is None)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_spellings():
    """Credits Importer 3.38.11 (collected items 175, 176).
    A) Oliver Lake – Written-By "Lake*" on tracks 1–2, Flute and Soprano Saxophone as "Oliver Lake", Flute on track 3 as "O. Lake*":
       the head "Oliver Lake" (no "Lake*"), the chip "as “Lake” (+1)"; "Artist credit for all roles" empty.
    B) Carl Allen credited "C. Allen*" in all his roles: the head "C. Allen*", the field "C. Allen" (as before).
    C) The matrix of Oliver Lake: a column "Credited as"; flute (empty, the MusicBrainz name), soprano saxophone (empty), flute
       "O. Lake" – a line of its own.
    D) Compact: the chip of that flute "flute as “O. Lake”".
    E) "O. Lake" emptied in its line: the two flute lines join; the chip in the head "as “Lake” for writer" (only the works carry it).
    F) The place Abbey Road Studios: "Credited as for all roles"; "Abbey Road" set for all: its rows credit "Abbey Road" (until 3.38.10
       "Set for all" was taken back at the next check for a linked entry: syncSourceCredits)."""
    H.ENTRIES_VIEW = 'matrix'
    orig = H.discogs_release
    H.ARTISTS[3301] = (H.uid('dddddddd', 3301), 'Oliver Lake')
    H.ARTISTS[3302] = (H.uid('dddddddd', 3302), 'Carl Allen')
    H.attr(9201, 'flute', 14, 14)
    H.attr(9202, 'soprano saxophone', 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    ex = lambda name, role, i, anv='', tracks='': {'name': name, 'anv': anv, 'role': role, 'tracks': tracks, 'id': i, 'join': ''}

    def rel():
        d = orig()
        d['extraartists'] += [ex('Oliver Lake', 'Flute', 3301), ex('Oliver Lake', 'Soprano Saxophone', 3301), ex('Carl Allen', 'Drums', 3302, 'C. Allen'),
                              ex('Carl Allen', 'Producer', 3302, 'C. Allen')]
        for i in (0, 1):
            d['tracklist'][i]['extraartists'].append(ex('Oliver Lake', 'Written-By', 3301, 'Lake'))
        d['tracklist'][2]['extraartists'].append(ex('Oliver Lake', 'Flute', 3301, 'O. Lake'))
        return d

    H.discogs_release = rel
    SEC = "(name) => [...document.querySelectorAll('section.dci-group')].find(s => { const st = s.querySelector('.dci-gname strong'); return (st.dataset.name || st.textContent.trim()) === name; })"
    HEAD = """(name) => { const g = (%s)(name); if (!g) return null; const c = g.querySelector('.dci-gcredit'); const st = g.querySelector('.dci-gname strong');
      const f = g.querySelector('[data-f=artist-credit-all]'); return { shown: st.textContent.trim(), chip: c && !c.hidden ? c.textContent.trim() : null,
      field: f ? f.value : null, label: f ? f.closest('label').textContent.replace(/\\s+/g, ' ').trim() : null }; }""" % SEC
    LINES = """(name) => { const g = (%s)(name); if (!g) return null; return { head: [...g.querySelectorAll('.dci-em-grid thead th')].map(t => t.textContent.trim()).filter(Boolean).slice(0, 3),
      lines: [...g.querySelectorAll('tr.dci-em-line')].map(tr => [(tr.querySelector('[data-f=em-primary]') || {}).value, (tr.querySelector('[data-f=em-ac]') || {}).value]) }; }""" % SEC
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 600)
        a, b_ = pg.evaluate(HEAD, 'Oliver Lake'), pg.evaluate(HEAD, 'Carl Allen')
        print('A)', a, '\nB)', b_)
        results.append(a and a['shown'] == 'Oliver Lake' and a['chip'] == 'as “Lake” (+1)' and a['field'] == '' and a['label'] == 'Artist credit for all roles')
        results.append(b_ and b_['shown'] == 'C. Allen*' and b_['field'] == 'C. Allen')
        c = pg.evaluate(LINES, 'Oliver Lake')
        print('C)', c)
        results.append(c and c['head'][1:3] == ['Role credit', 'Credited as'] and sorted(c['lines']) == [['flute', ''], ['flute', 'O. Lake'], ['soprano saxophone', '']])
        # D) compact
        pg.click('.dci-head [data-act=view-toggle]'); H.settle(pg, 600)
        chips = pg.evaluate("(name) => { const g = (%s)(name); return g ? [...g.querySelectorAll('.dci-em-chipname')].map(x => x.textContent.replace(/\\s+/g, ' ').trim()) : null; }" % SEC, 'Oliver Lake')
        pg.click('.dci-head [data-act=view-toggle]'); H.settle(pg, 600)
        print('D) kompakt:', chips)
        results.append(bool(chips) and 'flute as “O. Lake”' in chips and 'flute' in chips)
        # E) emptied: the lines join
        sec = "section.dci-group:has(.dci-gname strong:text-is('Oliver Lake'))"
        target = pg.evaluate("(name) => { const g = (%s)(name); return [...g.querySelectorAll('tr.dci-em-line [data-f=em-ac]')].findIndex(x => x.value === 'O. Lake'); }" % SEC, 'Oliver Lake')
        f = pg.locator(f'{sec} tr.dci-em-line [data-f=em-ac]').nth(target)
        f.fill('')
        f.press('Tab')
        H.settle(pg, 600)
        e = pg.evaluate(LINES, 'Oliver Lake')
        e2 = pg.evaluate(HEAD, 'Oliver Lake')
        print('E) geleert:', e, '| Kopf:', e2)
        results.append(e and sorted(e['lines']) == [['flute', ''], ['soprano saxophone', '']] and e2['shown'] == 'Oliver Lake' and e2['chip'] == 'as “Lake” for writer')
        # F) the place
        fa = pg.evaluate(HEAD, 'Abbey Road Studios')
        psec = "section.dci-group:has(.dci-gname strong:text-is('Abbey Road Studios'))"
        pg.fill(f'{psec} [data-f=artist-credit-all]', 'Abbey Road')
        pg.click(f'{psec} [data-act=artist-credit-all]')
        H.settle(pg, 500)
        fb = pg.evaluate("(name) => { const g = (%s)(name); return [...g.querySelectorAll('[data-f=em-ac], [data-f=credit]')].map(x => x.value); }" % SEC, 'Abbey Road Studios')
        print('F) Ort:', fa, '→', fb)
        results.append(fa and fa['label'] == 'Credited as for all roles' and fa['field'] == '' and fb and set(fb) == {'Abbey Road'})
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_blockac():
    """Credits Importer 3.40.3 (collected item Z-AK; Q-ak – Q-aq): "Credited as" in the head of a block of the entries matrix.
    A) Oliver Lake – Flute and Soprano Saxophone as "Oliver Lake", Flute on track 3 as "O. Lake": the head of his instruments (three
       lines) has the field, empty with "several" and the spellings in its tooltip; Carl Allen (drums, producer – a role each block):
       none.
    B) "Lake" + Enter: every line "Lake" – the two flutes join –, the field "Lake"; the message "Credited as “Lake” for 2 roles of
       Oliver Lake" with ↶ Undo.
    C) ↶ Undo: the spellings back (flute, flute "O. Lake", soprano saxophone).
    D) "Lake" again, then a line changed by hand ("Ollie" for soprano saxophone): it keeps its own, the field "several" again;
       (review) the older ↶ then: the flutes get their spellings back, "Ollie" stays; emptied in the head (typed in, cleared, Enter):
       every line the MusicBrainz name ("Credited as the MusicBrainz name for 2 roles of Oliver Lake"), the focus in the field again.
    E) Compact: no field, the chips with their "as …" ("flute as “Lake”", "soprano saxophone as “Ollie”"; Q-an)."""
    H.ENTRIES_VIEW = 'matrix'
    orig = H.discogs_release
    H.ARTISTS[3301] = (H.uid('dddddddd', 3301), 'Oliver Lake')
    H.ARTISTS[3302] = (H.uid('dddddddd', 3302), 'Carl Allen')
    H.attr(9201, 'flute', 14, 14)
    H.attr(9202, 'soprano saxophone', 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    ex = lambda name, role, i, anv='', tracks='': {'name': name, 'anv': anv, 'role': role, 'tracks': tracks, 'id': i, 'join': ''}

    def rel():
        d = orig()
        d['extraartists'] += [ex('Oliver Lake', 'Flute', 3301), ex('Oliver Lake', 'Soprano Saxophone', 3301), ex('Carl Allen', 'Drums', 3302, 'C. Allen'),
                              ex('Carl Allen', 'Producer', 3302, 'C. Allen')]
        d['tracklist'][2]['extraartists'].append(ex('Oliver Lake', 'Flute', 3301, 'O. Lake'))
        return d

    H.discogs_release = rel
    SEC = "(name) => [...document.querySelectorAll('section.dci-group')].find(s => { const st = s.querySelector('.dci-gname strong'); return (st.dataset.name || st.textContent.trim()) === name; })"
    STATE = """(name) => { const g = (%s)(name); if (!g) return null; const f = [...g.querySelectorAll('[data-f=em-bac]')];
      return { fields: f.map(x => [x.value, x.placeholder, x.title.split('\\n').pop()]),
        lines: [...g.querySelectorAll('tr.dci-em-line')].map(tr => [(tr.querySelector('[data-f=em-primary]') || {}).value, (tr.querySelector('[data-f=em-ac]') || {}).value]).sort(),
        msg: [...document.querySelectorAll('[data-act=em-undo]')].map(x => x.closest('.dci-msg').textContent.replace(/\\s+/g, ' ').trim()) }; }""" % SEC
    sec = "section.dci-group:has(.dci-gname strong:text-is('Oliver Lake'))"
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 600)
        a = pg.evaluate(STATE, 'Oliver Lake')
        ca = pg.evaluate(STATE, 'Carl Allen')
        print('A)', a, '| Carl Allen:', ca and ca['fields'])
        results.append(a and a['fields'] == [['', 'several', 'Several spellings in this block: Oliver Lake, “O. Lake”']]
                       and a['lines'] == [['flute', ''], ['flute', 'O. Lake'], ['soprano saxophone', '']] and ca and ca['fields'] == [])
        f = pg.locator(f'{sec} [data-f=em-bac]')
        f.fill('Lake')
        f.press('Enter')
        H.settle(pg, 600)
        bb = pg.evaluate(STATE, 'Oliver Lake')
        print('B) Lake:', bb)
        results.append(bb and bb['lines'] == [['flute', 'Lake'], ['soprano saxophone', 'Lake']] and bb['fields'][0][0] == 'Lake'
                       and bb['msg'] and bb['msg'][-1].startswith('Credited as “Lake” for 2 roles of Oliver Lake') and bb['msg'][-1].endswith('↶ Undo'))
        pg.locator('[data-act=em-undo]').last.click()
        H.settle(pg, 600)
        c = pg.evaluate(STATE, 'Oliver Lake')
        print('C) Undo:', c)
        results.append(c and c['lines'] == [['flute', ''], ['flute', 'O. Lake'], ['soprano saxophone', '']] and c['fields'][0][1] == 'several' and not c['msg'])
        f = pg.locator(f'{sec} [data-f=em-bac]')
        f.fill('Lake')
        f.press('Tab')
        H.settle(pg, 600)
        i = pg.evaluate("(name) => { const g = (%s)(name); return [...g.querySelectorAll('tr.dci-em-line')].findIndex(tr => tr.querySelector('[data-f=em-primary]').value === 'soprano saxophone'); }" % SEC, 'Oliver Lake')
        lf = pg.locator(f'{sec} tr.dci-em-line').nth(i).locator('[data-f=em-ac]')
        lf.fill('Ollie')
        lf.press('Tab')
        H.settle(pg, 600)
        d1 = pg.evaluate(STATE, 'Oliver Lake')
        # E) compact: no field, each chip with its "as …" (Q-an)
        pg.click('.dci-head [data-act=view-toggle]'); H.settle(pg, 600)
        e = pg.evaluate("(name) => { const g = (%s)(name); return g ? [g.querySelectorAll('[data-f=em-bac]').length, [...g.querySelectorAll('.dci-em-chipname')].map(x => x.textContent.replace(/\\s+/g, ' ').trim())] : null; }" % SEC, 'Oliver Lake')
        pg.click('.dci-head [data-act=view-toggle]'); H.settle(pg, 600)
        # (review) the older ↶ after a change in a line: the flutes get their spellings back, the line changed by hand keeps "Ollie"
        pg.locator('[data-act=em-undo]').last.click()
        H.settle(pg, 600)
        d1u = pg.evaluate(STATE, 'Oliver Lake')
        # emptied in the head – "several" shown empty: typed in and cleared, Enter
        f = pg.locator(f'{sec} [data-f=em-bac]')
        f.fill('x')
        f.fill('')
        f.press('Enter')
        H.settle(pg, 600)
        d2 = pg.evaluate(STATE, 'Oliver Lake')
        focus = pg.evaluate("document.activeElement && document.activeElement.dataset.f")
        print('D) eine Zeile von Hand:', d1, '\n   älteres Undo danach:', d1u, '\n   geleert:', d2, '| Fokus:', focus, '\nE) kompakt:', e)
        results.append(d1 and d1['lines'] == [['flute', 'Lake'], ['soprano saxophone', 'Ollie']] and d1['fields'][0][:2] == ['', 'several']
                       and d1u and d1u['lines'] == [['flute', ''], ['flute', 'O. Lake'], ['soprano saxophone', 'Ollie']]
                       and d2 and d2['lines'] == [['flute', ''], ['soprano saxophone', '']] and d2['msg'] and d2['msg'][-1].startswith('Credited as the MusicBrainz name for 2 roles of Oliver Lake')
                       and focus == 'em-bac')
        results.append(e and e[0] == 0 and 'flute as “Lake”' in e[1] and 'soprano saxophone as “Ollie”' in e[1])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_copyname():
    """Credits Importer 3.40.7 (collected item Z-CP; Q-av, Q-aw): ⧉ next to the name of an entry without a MusicBrainz entry chosen.
    A) After the import: ⧉ at every entry not linked (also companies and places), none shown at those linked; its tooltip names it.
    B) A click: the name of the source in the clipboard (without Discogs's number), "✓" for a moment; the symbols drawn by CSS –
       the text of the head stays the name (the other test files read it).
    C) A pasted text: its names only suggested – ⧉ still shown (a suggestion is not a chosen entry); one suggestion chosen: its ⧉ goes.
    D) (3.40.8, review) The browser's clipboard refuses: copied through a selected text (as "Copy" of the log) – ✓; that refused
       too: ⚠, the tooltip and the label say so, then ⧉ again."""
    # ([3.280.0] the fixed waits kept here: the case times what it tests, or waits for another tab)
    results = []
    STATE = """(() => [...document.querySelectorAll('section.dci-group')].map(g => { const b = g.querySelector('.dci-gname .dci-copyname');
      return [g.querySelector('.dci-gname strong').textContent.trim(), (g.className.match(/dci-st-(\\w+)/) || [])[1], b ? !b.hidden : null, b ? b.dataset.name : '', b ? b.title : '']; }))()"""
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        ctx.grant_permissions(['clipboard-read', 'clipboard-write'], origin='https://musicbrainz.org')
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        pg.wait_for_timeout(800)
        a = pg.evaluate(STATE)
        linked = [x for x in a if x[1] in ('linked', 'manual')]
        open_ = [x for x in a if x[1] not in ('linked', 'manual')]
        print('A) verknüpft:', [(x[0], x[2]) for x in linked], '\n   ohne:', [(x[0], x[1], x[2], x[3]) for x in open_])
        results.append(bool(linked) and bool(open_) and all(x[2] is False for x in linked) and all(x[2] is True and x[3] == x[0].rstrip('*') for x in open_)
                       and all(x[4].startswith(f'Copy “{x[3]}”') for x in open_))
        name = open_[0][0]
        sec = f"section.dci-group:has(.dci-gname strong:text-is('{name}'))"
        pg.locator(f'{sec} .dci-gname .dci-copyname').click()
        pg.wait_for_timeout(200)
        clip = pg.evaluate("navigator.clipboard.readText()")
        mark = pg.locator(f'{sec} .dci-gname .dci-copyname').evaluate("b => getComputedStyle(b, '::before').content.replace(/\"/g, '')")
        pg.wait_for_timeout(1800)
        back = pg.locator(f'{sec} .dci-gname .dci-copyname').evaluate("b => getComputedStyle(b, '::before').content.replace(/\"/g, '')")
        head = pg.locator(f'{sec} .dci-gname').evaluate("g => g.textContent.replace(/\\s+/g, ' ').trim()")
        print('B) kopiert:', name, '→', repr(clip), '| Zeichen:', mark, '→', back, '| Text des Kopfs:', repr(head))
        results.append(clip == open_[0][3] and mark == '✓' and back == '⧉' and '⧉' not in head and '✓' not in head)
        # C) a pasted text: names are only suggested, a suggestion is not a chosen entry; once chosen, its ⧉ goes
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', 'Bass Man: bass\nNobody Known: guitar')
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        pg.wait_for_timeout(800)
        c0 = {x[0]: x for x in pg.evaluate(STATE)}
        bm = pg.evaluate("[...document.querySelectorAll('section.dci-group')].find(g => g.querySelector('.dci-gname strong').textContent.trim() === 'Bass Man').dataset.group")
        pg.click(f'section[data-group="{bm}"] [data-act=name-use]')
        pg.wait_for_timeout(500)
        c1 = {x[0]: x for x in pg.evaluate(STATE)}
        print('C) vorher:', {k: c0[k][1:3] for k in ('Bass Man', 'Nobody Known') if k in c0}, '| nach der Wahl:', {k: c1[k][1:3] for k in ('Bass Man', 'Nobody Known') if k in c1})
        results.append('Bass Man' in c0 and c0['Bass Man'][2] is True and c0.get('Nobody Known', [0, 0, None])[2] is True
                       and c1['Bass Man'][1] == 'manual' and c1['Bass Man'][2] is False and c1['Nobody Known'][2] is True)
        # D) the clipboard refuses
        nk = "section.dci-group:has(.dci-gname strong:text-is('Nobody Known')) .dci-gname .dci-copyname"
        SYMS = "b => [getComputedStyle(b, '::before').content.replace(/\"/g, ''), b.title, b.getAttribute('aria-label')]"
        pg.evaluate("""() => { navigator.clipboard.writeText = () => Promise.reject(new Error('no'));
          window.__copied = []; document.execCommand = (c) => { window.__copied.push(document.activeElement && document.activeElement.value); return window.__copyOk; }; window.__copyOk = true; }""")
        pg.locator(nk).click()
        pg.wait_for_timeout(200)
        d1 = pg.locator(nk).evaluate(SYMS) + [pg.evaluate('window.__copied')]
        pg.wait_for_timeout(1700)
        pg.evaluate('window.__copyOk = false')
        pg.locator(nk).click()
        pg.wait_for_timeout(200)
        d2 = pg.locator(nk).evaluate(SYMS)
        pg.wait_for_timeout(3200)
        d3 = pg.locator(nk).evaluate(SYMS)
        print('D) über markierten Text:', d1, '\n   abgelehnt:', d2, '\n   danach:', d3)
        results.append(d1[0] == '✓' and d1[3] == ['Nobody Known'] and d1[1] == 'Copied: “Nobody Known”' and d1[2] == d1[1]
                       and d2[0] == '⚠' and d2[1] == 'The browser did not allow copying “Nobody Known”' and d2[2] == d2[1]
                       and d3[0] == '⧉' and d3[1].startswith('Copy “Nobody Known”') and d3[2] == d3[1])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_headnarrow():
    """Credits Importer 3.40.8 (review of block BA, Z-HB): the symbols of the head in a narrow dashboard – one line while they fit
    (1500 and 600 px), two lines at 400 px with ✕ inside the dashboard (until 3.40.7 it was pushed out of it). (3.234.0) With "⚡ Fast"
    among the symbols ("More" unfolded, as the tests have it): one line from 640 px. (3.342.0) With "Clear stored …" in
    "More" (S963): from 680 px."""
    results = []
    HEAD = """(() => { const panel = document.querySelector('#dci-overlay .dci-panel').getBoundingClientRect();
      const x = document.querySelector('.dci-head [data-act=close]').getBoundingClientRect();
      const lines = new Set([...document.querySelectorAll('.dci-head-tools > button')].map(b => Math.round(b.getBoundingClientRect().top))).size;
      return { inside: x.right <= panel.right + 0.5 && x.left >= panel.left, lines }; })()"""
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 1200)
        out = {}
        for w in (1500, 680, 400):
            pg.set_viewport_size({'width': w, 'height': 900})
            H.settle(pg, 500)
            out[w] = pg.evaluate(HEAD)
        print('Kopf:', out, '| Fehler:', errs)
        results.append(out[1500] == {'inside': True, 'lines': 1} and out[680] == {'inside': True, 'lines': 1} and out[400]['inside'] and out[400]['lines'] == 2)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_capsjp3202():
    """Credits Importer 3.202.0 (collected item Z-CAPSJP, rules S385, S386): Discogs credits "SUPER ULTRA HYPER ULTIMATE-HAKO-" (Guitar)
    and "TORBEN SNEKKESTAD" (Saxophone).
    A) Japan from two places – Discogs "Country: Japan" and MusicBrainz's script "Jpan": both heads keep the capitals, "↺ normal case"
       at each (pressed), the log names the signs.
    B) Only Discogs "Country: Japan" (one sign; the release's artist in MusicBrainz is no Japanese): normal case as before.
    C) Two signs, S385 off: normal case.
    D) In Node (S386): "SUPER ULTRA HYPER ULTIMATE-HAKO- (箱) : guitar", "Kawabata Makoto (河端一) : guitar" – the names without the
       brackets, "箱" and "河端一" as their names in their own script."""
    H.ENTRIES_VIEW = 'matrix'
    orig, orig_ws = H.discogs_release, H.ws_release
    ex = lambda name, role, i: {'name': name, 'anv': '', 'role': role, 'tracks': '', 'id': i, 'join': ''}
    state = {'country': 'Japan', 'script': 'Jpan'}

    def rel():
        d = orig()
        d['country'] = state['country']
        d['extraartists'] += [ex('SUPER ULTRA HYPER ULTIMATE-HAKO-', 'Guitar', 3411), ex('TORBEN SNEKKESTAD', 'Saxophone', 3412)]
        return d

    def ws():
        d = orig_ws()
        if state['script']:
            d['text-representation'] = {'script': state['script'], 'language': 'jpn'}
        return d
    H.discogs_release = rel
    H.ws_release = ws
    SEC = "(name) => [...document.querySelectorAll('section.dci-group')].find(s => { const st = s.querySelector('.dci-gname strong'); return [st.dataset.name, st.textContent.trim()].some(x => x && x.toLowerCase() === name.toLowerCase()); })"
    HEAD = """(name) => { const g = (%s)(name); if (!g) return null; const b = g.querySelector('[data-act=case-back]');
      return [g.querySelector('.dci-gname strong').textContent.trim(), b ? b.textContent.trim() : null, b ? b.getAttribute('aria-pressed') : null]; }""" % SEC
    results = []

    def run(p, off=()):
        H.RULES_OFF = list(off)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        out = [pg.evaluate(HEAD, n) for n in ('SUPER ULTRA HYPER ULTIMATE-HAKO-', 'Torben Snekkestad')]
        logs = [x[9:] for x in pg.locator('#dci-log li').all_inner_texts() if 'Japanese, Chinese or Korean' in x]
        b.close()
        return out, logs, errs

    try:
        with sync_playwright() as p:
            out, logs, errs = run(p)
            print('A)', out, logs, errs)
            results.append(out[0] and out[0][0] == 'SUPER ULTRA HYPER ULTIMATE-HAKO-' and out[0][1] == '↺ normal case' and out[1] and out[1][0] == 'TORBEN SNEKKESTAD'
                           and len(logs) == 1 and 'the source\'s country' in logs[0] and 'script or language' in logs[0] and not errs)
            state['script'] = ''
            out, logs, errs = run(p)
            print('B)', out, logs, errs)
            results.append(out[0] and out[0][0] == 'Super Ultra Hyper Ultimate-Hako-' and out[1] and out[1][0] == 'Torben Snekkestad' and not logs and not errs)
            state['script'] = 'Jpan'
            out, logs, errs = run(p, off=['S385'])
            print('C)', out, logs, errs)
            results.append(out[1] and out[1][0] == 'Torben Snekkestad' and not logs and not errs)
        import subprocess
        js = subprocess.run(['node', '-e', """global.localStorage = { getItem: () => null, setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const r = m.SOURCES.text.parse('SUPER ULTRA HYPER ULTIMATE-HAKO- (箱) : guitar\\nKawabata Makoto (河端一) : guitar', { isRole: (x) => /guitar/.test(x), isCompanyRole: () => false,
  resolveTracks: () => null, resolveTitles: (t) => ({ indexes: new Set(), unresolved: t }), artistNames: [], trackCount: 4 });
console.log(JSON.stringify(r.credits.map((c) => [c.who.name, c.who.aka || c.aka || ''])));""", str(H.ROOT / 'mb-vibecode-credits-importer.user.js')], capture_output=True, text=True)
        d = js.stdout.strip()
        print('D)', d, js.stderr[-300:])
        results.append(d == '[["SUPER ULTRA HYPER ULTIMATE-HAKO-","箱"],["Kawabata Makoto","河端一"]]')
    finally:
        H.discogs_release, H.ws_release = orig, orig_ws
        H.RULES_OFF = []
        H.ENTRIES_VIEW = 'legacy'
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_capsnames():
    """Credits Importer 3.38.12 (F-4, rule S060).
    A) Discogs credits "TORBEN SNEKKESTAD" (Saxophone), "DJ SHADOW" (Scratches), "ABBA" (linked: MusicBrainz "ABBA"), Oliver Lake
       credited "LAKE": the heads "Torben Snekkestad" with "↺ in capitals", "DJ Shadow", "ABBA" (MusicBrainz's spelling, no button),
       "Lake*" credited "Lake" (all its roles carry it); the log "Names in capitals written in normal case (5): …" (the spellings too).
    B) "↺ in capitals" at Torben Snekkestad: the head "TORBEN SNEKKESTAD", "↺ normal case", its line credited "TORBEN SNEKKESTAD"; once
       more: "Torben Snekkestad", credited as empty again (the MusicBrainz name).
    C) Oliver Lake credited "LAKE" (head "Lake*"): "↺ in capitals" too – "LAKE*", credited "LAKE"; "DOOM" linked to MusicBrainz "MF
       DOOM" (all in capitals): the head "MF DOOM", no ↺, credited "DOOM"; a "credited as" typed by hand ("T. S.") stays at "↺ in
       capitals".
    D) In Node, personCase ([Q-a], [Q-b] 3.38.14): "AL DI MEOLA" → "Al di Meola", "DJ SHADOW" → "DJ Shadow", "MC SOLAAR" → "MC
       Solaar", "MF DOOM" → "MF Doom", "PACO DE LUCÍA" → "Paco de Lucía", "DE LA SOUL" → "De la Soul", "ED O'BRIEN" → "Ed O'Brien",
       "J. DOE" → "J. Doe", "BMS" stays, "Go KUROSAWA" → "Go Kurosawa" (normal case beside: two letters stay as they are)."""
    H.ENTRIES_VIEW = 'matrix'
    orig = H.discogs_release
    H.ARTISTS[3401] = (H.uid('dddddddd', 3401), 'ABBA')
    H.ARTISTS[3405] = (H.uid('dddddddd', 3405), 'MF DOOM')
    H.attr(9203, 'scratches', 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    ex = lambda name, role, i, anv='': {'name': name, 'anv': anv, 'role': role, 'tracks': '', 'id': i, 'join': ''}

    def rel():
        d = orig()
        d['extraartists'] += [ex('TORBEN SNEKKESTAD', 'Saxophone', 3402), ex('DJ SHADOW', 'Scratches', 3403), ex('ABBA', 'Vocals', 3401),
                              ex('Oliver Lake', 'Saxophone', 3404, 'LAKE'), ex('DOOM', 'Vocals', 3405)]
        return d

    H.discogs_release = rel
    SEC = "(name) => [...document.querySelectorAll('section.dci-group')].find(s => { const st = s.querySelector('.dci-gname strong'); return [st.dataset.name, st.textContent.trim()].includes(name); })"
    HEAD = """(name) => { const g = (%s)(name); if (!g) return null; const b = g.querySelector('[data-act=case-back]');
      return { shown: g.querySelector('.dci-gname strong').textContent.trim(), btn: b ? b.textContent.trim() : null, title: b ? b.title : null,
        ac: [...g.querySelectorAll('[data-f=em-ac]')].map(x => x.value) }; }""" % SEC
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 800)
        a = {n: pg.evaluate(HEAD, n) for n in ('Torben Snekkestad', 'DJ Shadow', 'ABBA', 'Oliver Lake')}
        logs = [x[9:] for x in pg.locator('#dci-log li').all_inner_texts() if 'normal case' in x]
        for k, v in a.items():
            print('A)', k, v)
        print('   Protokoll:', logs)
        ok_a = a['Torben Snekkestad'] and a['Torben Snekkestad']['shown'] == 'Torben Snekkestad' and a['Torben Snekkestad']['btn'] == '↺ in capitals' \
            and a['Torben Snekkestad']['title'].startswith('The source writes “TORBEN SNEKKESTAD”') and a['Torben Snekkestad']['ac'] == [''] \
            and a['DJ Shadow'] and a['DJ Shadow']['shown'] == 'DJ Shadow' and a['ABBA'] and a['ABBA']['shown'] == 'ABBA' and a['ABBA']['btn'] is None and a['ABBA']['ac'] == [''] \
            and a['Oliver Lake'] and a['Oliver Lake']['ac'] == ['Lake'] \
            and logs == ['Names in capitals written in normal case (5): TORBEN SNEKKESTAD → Torben Snekkestad, DJ SHADOW → DJ Shadow, ABBA → Abba, LAKE → Lake, DOOM → Doom – “↺ in capitals” at the entry takes the spelling of the source']
        results.append(bool(ok_a))
        sec = "section.dci-group:has(.dci-gname strong:text-is('Torben Snekkestad'))"
        pg.click(f'{sec} [data-act=case-back]')
        H.settle(pg, 600)
        b1 = pg.evaluate(HEAD, 'TORBEN SNEKKESTAD')
        sec2 = "section.dci-group:has(.dci-gname strong:text-is('TORBEN SNEKKESTAD'))"
        pg.click(f'{sec2} [data-act=case-back]')
        H.settle(pg, 600)
        b2 = pg.evaluate(HEAD, 'Torben Snekkestad')
        print('B) in Großbuchstaben:', b1, '| zurück:', b2)
        results.append(b1 and b1['shown'] == 'TORBEN SNEKKESTAD' and b1['btn'] == '↺ normal case' and b1['ac'] == ['TORBEN SNEKKESTAD']
                       and b2 and b2['shown'] == 'Torben Snekkestad' and b2['btn'] == '↺ in capitals' and b2['ac'] == [''])
        # C) [3.38.12] (review) a spelling in capitals ("LAKE"): ↺ too; "DOOM" linked to MusicBrainz "MF DOOM": its spelling, credited
        #    "DOOM"; a "credited as" typed by hand stays at "↺ in capitals"
        lsec = "section.dci-group:has(.dci-gname strong[data-name='Oliver Lake'])"
        c0 = pg.evaluate(HEAD, 'Oliver Lake')
        pg.click(f'{lsec} [data-act=case-back]'); H.settle(pg, 600)
        c1 = pg.evaluate(HEAD, 'Oliver Lake')
        pg.click(f'{lsec} [data-act=case-back]'); H.settle(pg, 600)
        doom = pg.evaluate(HEAD, 'MF DOOM')
        acf = pg.locator(f'{sec} [data-f=em-ac]').first
        acf.fill('T. S.'); acf.press('Tab'); H.settle(pg, 500)
        pg.click(f'{sec} [data-act=case-back]'); H.settle(pg, 600)
        c2 = pg.evaluate(HEAD, 'TORBEN SNEKKESTAD')
        pg.click(f"section.dci-group:has(.dci-gname strong:text-is('TORBEN SNEKKESTAD')) [data-act=case-back]"); H.settle(pg, 600)
        print('C) LAKE:', c0, '→', c1, '| DOOM:', doom, '| von Hand:', c2)
        results.append(c0 and c0['btn'] == '↺ in capitals' and c0['title'].startswith('The source writes “LAKE”') and c0['ac'] == ['Lake']
                       and c1 and c1['shown'] == 'LAKE*' and c1['ac'] == ['LAKE'] and c1['btn'] == '↺ normal case' and c1['title'] == 'Back to normal case: “Lake”'
                       and doom and doom['shown'] == 'MF DOOM' and doom['btn'] is None and doom['ac'] == ['DOOM']
                       and c2 and c2['ac'] == ['T. S.'])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    # D) [Q-a], [Q-b] (3.38.14) personCase in Node
    import json
    import subprocess
    NAMES = ['AL DI MEOLA', 'DJ SHADOW', 'MC SOLAAR', 'MF DOOM', 'PACO DE LUCÍA', 'DE LA SOUL', "ED O'BRIEN", 'J. DOE', 'BMS', 'Go KUROSAWA']
    NODE = r"""
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
console.log(JSON.stringify(JSON.parse(process.argv[2]).map((n) => m.personCase(n))));
"""
    js = subprocess.run(['node', '-e', NODE, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(NAMES)], capture_output=True, text=True)
    got = json.loads(js.stdout) if not js.returncode else js.stderr[-500:]
    print('D) personCase:', got)
    results.append(got == ['Al di Meola', 'DJ Shadow', 'MC Solaar', 'MF Doom', 'Paco de Lucía', 'De la Soul', "Ed O'Brien", 'J. Doe', 'BMS', 'Go Kurosawa'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_poolbar():
    """Credits Importer 3.37.15 (collected items 165, 166).
    A) "▲ fold" of "Dates & tracks" is in its head (no longer at its foot below the matrix); folded it reads "▼ show" at the same
       place (±1 px); the foot keeps "keep the pools in the bar when folded". [178] (3.38.13) The head is the last line of the block
       (open and folded), "▲ fold" / "▼ show" in its middle (±2 px), the arrow at the title ▲ open, ▼ folded (until 3.38.12 the head
       at the top, the fold right after the title, the arrow ▶ turned); after a click on it the focus is on it again.
    B) The date pool folded ("▸ Date pool (n)"): "+ New date" is in its bar; it opens the form below, the pool stays folded; a date
       saved there is counted. The track pool folded: "+ New track group" in its bar.
    A0) While suggestions of this import wait ("not applied yet"), the date pool folds at the first click (until 3.37.14 the
       first click did nothing visible, the second folded it).
    C) "Dates & tracks" folded with the pools kept in the bar: both pools there with "+ New date" / "+ New track group"; "+ New
       date" opens "Dates & tracks" with the form, "Cancel" folds it again – (3.239.0, S596) the form in its own window, "Dates & tracks"
       stays folded.
    (3.232.0) With Z-TRAY (S565) off (rules_off_cases.json): the bar of "Dates & tracks" as it was – folded in one line with the pools is case_head3232."""
    HEAD = """(() => { const h = document.querySelector('.dci-pools-head .dci-pools-fold'); const t = document.querySelector('.dci-pools-toggle');
      const line = document.querySelector('.dci-pools-head'); const c = (e) => { const x = e.getBoundingClientRect(); return Math.round(x.left + x.width / 2); };
      return { head: h ? [h.textContent.trim(), h.getAttribute('aria-expanded'), Math.round(h.getBoundingClientRect().left)] : null,
        middle: h && line ? Math.abs(c(h) - c(line)) : null, last: !!(line && line === line.parentElement.lastElementChild),
        chev: t ? t.querySelector('.dci-chev').textContent.trim() : null, foot: document.querySelectorAll('.dci-pools-foot .dci-pools-fold').length,
        keep: !!document.querySelector('.dci-pools-foot [data-f=pools-keep]'), open: t ? t.getAttribute('aria-expanded') : null,
        focus: !!(document.activeElement && document.activeElement.classList.contains('dci-pools-fold')) }; })()"""
    BARS = """(() => [...document.querySelectorAll('.dci-dates-bar')].map(b => ({ cls: b.className, label: (b.querySelector('.dci-pool-label') || { textContent: '' }).textContent.replace(/\\s+/g, ' ').trim(),
      kept: !!b.closest('.dci-pools-kept'), add: [...b.querySelectorAll('[data-act=pool-new], [data-act=tg-new], [data-f=tg-new-pick]')].map(x => x.dataset.act || x.dataset.f) })))()"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 800)
        if pg.evaluate(HEAD)['open'] != 'true':
            pg.click('.dci-pools-toggle')
            H.settle(pg, 300)
        # A0) the date pool, open for the suggestions of this import, folds at the first click
        forced = pg.evaluate("document.querySelector('.dci-pools-head').textContent.includes('not applied yet')")
        pg.click('[data-act=pool-fold][data-pool=dates]')
        H.settle(pg, 300)
        f1 = pg.evaluate("!!document.querySelector('.dci-pools-body .dci-pool-dates.dci-pool-folded')")
        pg.click('[data-act=pool-fold][data-pool=dates]')
        H.settle(pg, 300)
        f2 = pg.evaluate("!!document.querySelector('.dci-pools-body .dci-pool-dates.dci-pool-folded')")
        print('A0) Vorschläge offen:', forced, '| ein Klick eingeklappt:', f1, '| wieder offen:', not f2)
        results.append(forced and f1 and not f2)
        a0 = pg.evaluate(HEAD)
        pg.click('.dci-pools-head .dci-pools-fold')
        H.settle(pg, 300)
        a1 = pg.evaluate(HEAD)
        pg.click('.dci-pools-head .dci-pools-fold')
        H.settle(pg, 300)
        a2 = pg.evaluate(HEAD)
        print('A) offen:', a0, '| eingeklappt:', a1, '| wieder offen:', a2)
        # [178] (3.38.13) the line at the bottom of the block, "▲ fold" / "▼ show" in its middle, the arrow ▲ open, ▼ folded
        results.append(bool(a0['head']) and a0['head'][:2] == ['▲ fold', 'true'] and a0['last'] and a0['middle'] <= 2 and a0['chev'] == '▲' and a0['foot'] == 0 and a0['keep']
                       and a1['head'][:2] == ['▼ show', 'false'] and abs(a1['head'][2] - a0['head'][2]) <= 1 and a1['last'] and a1['middle'] <= 2 and a1['chev'] == '▼'
                       and a1['open'] == 'false' and a2['head'][:2] == ['▲ fold', 'true'] and a1['focus'] and a2['focus'])
        # B) a pool folded
        n0 = pg.evaluate("document.querySelectorAll('.dci-pools-body .dci-pchip-date').length")
        pg.click('[data-act=pool-fold][data-pool=dates]')
        H.settle(pg, 300)
        b0 = [x for x in pg.evaluate(BARS) if not x['kept']]
        pg.click('.dci-pools-body .dci-pool-folded [data-act=pool-new]')
        H.settle(pg, 300)
        form = pg.locator('[data-f=pf-by]').count()
        still = pg.evaluate("!!document.querySelector('.dci-pools-body .dci-pool-dates.dci-pool-folded')")
        pg.fill('[data-f=pf-by]', '1999')
        pg.click('[data-act=pool-save]')
        H.settle(pg, 300)
        b1 = [x for x in pg.evaluate(BARS) if not x['kept']]
        pg.click('[data-act=pool-fold][data-pool=tracks]')
        H.settle(pg, 300)
        b2 = [x for x in pg.evaluate(BARS) if not x['kept']]
        print('B) Daten eingeklappt:', b0, '| Formular:', form, still, '| gespeichert:', b1, '| Tracks eingeklappt:', b2)
        dates = lambda bars: next((x for x in bars if 'dci-pool-dates' in x['cls']), {})
        tracks = lambda bars: next((x for x in bars if 'dci-tracks-bar' in x['cls']), {})
        results.append('dci-pool-folded' in dates(b0).get('cls', '') and dates(b0).get('add') == ['pool-new'] and form == 1 and still
                       and dates(b1).get('label') == f'▸ Date pool ({n0 + 1})' and 'dci-pool-folded' in tracks(b2).get('cls', '')
                       and tracks(b2).get('add') in (['tg-new'], ['tg-new-pick']))
        pg.click('[data-act=pool-fold][data-pool=dates]')
        pg.click('[data-act=pool-fold][data-pool=tracks]')
        H.settle(pg, 300)
        # C) all folded, the pools kept in the bar
        if not pg.is_checked('[data-f=pools-keep]'):
            pg.check('[data-f=pools-keep]')
        pg.click('.dci-pools-head .dci-pools-fold')
        H.settle(pg, 300)
        c0 = [x for x in pg.evaluate(BARS) if x['kept']]
        pg.click('.dci-pools-kept .dci-pool-dates [data-act=pool-new]')
        H.settle(pg, 300)
        c1 = pg.evaluate("[!!document.querySelector('.dci-pools-body'), document.querySelectorAll('[data-f=pf-by]').length, document.activeElement && document.activeElement.dataset.f]")
        # [Z-DATEFORMPOP] (3.239.0, S596) the form in a small window: "Dates & tracks" stays folded
        pop = 'S596' not in H.RULES_OFF
        pg.click('[data-act=pool-cancel]')
        H.settle(pg, 300)
        c2 = pg.evaluate("[!!document.querySelector('.dci-pools-body'), !!document.querySelector('.dci-pools-kept')]")
        print('C) Leiste:', c0, '| + New date:', c1, '| Cancel:', c2)
        results.append(dates(c0).get('add') == ['pool-new'] and tracks(c0).get('add') in (['tg-new'], ['tg-new-pick'])
                       and c1 == [not pop, 1, 'pf-by'] and c2 == [False, True])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_head3187():
    """Credits Importer 3.187.0 (collected items Z-APPLYFOLDOVER, Z-SRCARROWHEIGHT, Z-SRCFOCUS).
    A) The head of "Dates & tracks" with dates not applied, in a narrow window: "✓ Apply & fold" lies over nothing at its left ("not
       applied", the counts), and "fold" is in the middle of the head.
    B) "Import credits …", "+ ↗" and "… from cover art" are of one height.
    C) "＋ Source": the address field has the focus."""
    orig = H.discogs_release

    def rel():
        d = orig()
        d['notes'] = 'Recorded May 3-5, 2016 at Alchemia Club, Kraków. Mixed June 2016.'
        return d
    H.discogs_release = rel
    results = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.set_viewport_size({'width': 1000, 'height': 800})
            pg.wait_for_selector('#dci-open', timeout=20000)
            hs = pg.evaluate("""(() => { const o = document.getElementById('dci-open-ocr'); o.hidden = false; o.textContent = '… from cover art';
              return ['dci-open', 'dci-open-src', 'dci-open-ocr'].map(id => Math.round(document.getElementById(id).getBoundingClientRect().height)); })()""")
            pg.evaluate("document.getElementById('dci-open-ocr').hidden = true")
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            if pg.evaluate("(document.querySelector('.dci-pools-fold') || {}).getAttribute && document.querySelector('.dci-pools-fold').getAttribute('aria-expanded')") != 'true':
                pg.click('.dci-pools-fold')
                H.settle(pg, 400)
            a1 = pg.evaluate("""(() => { const h = document.querySelector('.dci-pools-head'), af = h.querySelector('[data-act=dm-apply-fold]'), f = h.querySelector('.dci-pools-fold');
              if (!af) return null; const r = af.getBoundingClientRect(), hr = h.getBoundingClientRect(), fr = f.getBoundingClientRect();
              const over = [...h.querySelectorAll('.dci-pools-l > *, .dci-pools-r > *')].filter(el => { const x = el.getBoundingClientRect(); return x.width && x.left < r.right - 1 && x.right > r.left + 1 && x.top < r.bottom - 1 && x.bottom > r.top + 1; }).map(el => el.textContent.trim().slice(0, 30));
              return [over, Math.round((fr.left + fr.right) / 2 - (hr.left + hr.right) / 2), !!h.querySelector('.dci-dm-pending')]; })()""")
            print('A)', a1)
            results.append(a1 is not None and a1[0] == [] and abs(a1[1]) <= 6 and a1[2])
            print('B) Höhen:', hs)
            results.append(len(set(hs)) == 1)
            pg.click('.dci-head [data-act=supp-open]')
            H.settle(pg, 300)
            foc = pg.evaluate("(document.activeElement && document.activeElement.dataset.f) || ''")
            print('C) Fokus:', foc, '| Fehler:', errs)
            results.append(foc == 'supp-url' and not errs)
            b.close()
    finally:
        H.discogs_release = orig
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_launchtools():
    """Credits Importer 3.40.14 (collected item Z-LS; Q-bz): Log | Statistics · ⚙ as symbols next to "Import credits …".
    A) Without the companion: after "Import credits …", ([Z-QSP] 3.75.0) the profile and "Window | Page" three buttons with a symbol and no word – Log (until 3.40.13
       the word "Log"), a line, Statistics, ⚙ – their names as label and tooltip; the bar below (navigation) hidden.
    B) Log: the log shown and hidden, the button pressed while it is shown (as the one of the dashboard's head).
    C) Statistics: the dashboard opens with the statistics, the import not started ("Only the statistics are open – …", "Start
       import"), the focus on their heading.
    D) ⚙ (the dashboard open): ⚙ Settings open, the statistics closed, the message "Only the settings are open – …"; the dashboard
       closed, ⚙ again: open with the settings, one message only.
    E) "Start import": the import runs."""
    BAR = """(() => { const t = document.querySelector('#dci-launcher .dci-launch-tools'); if (!t) return null;
      const kids = [...t.children].map(e => e.id || e.className); const btns = [...t.querySelectorAll('button')];
      const all = [...document.querySelectorAll('#dci-launcher > *')].map(e => e.id || e.className.split(' ').slice(-1)[0]);
      return { kids, all, svg: btns.map(b => !!b.querySelector('svg.dci-ico')), text: btns.map(b => b.textContent.trim()), label: btns.map(b => b.getAttribute('aria-label')),
        title: btns.map(b => b.title.slice(0, 24)), controls: document.getElementById('dci-controls').hidden }; })()"""
    STATE = """(() => { const o = document.getElementById('dci-overlay'); const st = document.querySelector('[data-el=stats]'), se = document.querySelector('[data-el=settings]');
      return { open: !!o && !o.hidden, stats: !!st && !st.hidden, settings: !!se && !se.hidden, msgs: [...document.querySelectorAll('[data-el=msgs] .dci-msg')].map(m => m.textContent.replace(/\\s+/g, ' ').trim().slice(0, 60)),
        focus: document.activeElement && (document.activeElement.dataset.act || document.activeElement.id), rows: document.querySelectorAll('tr.dci-row').length }; })()"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.settle(pg, 500)
        a0 = pg.evaluate(BAR)
        print('A)', a0)
        results.append(a0 is not None and a0['kids'] == ['dci-log-open', 'dci-launch-sep', 'dci-stats-open', 'dci-set-open'] and a0['all'][:7] == ['dci-open', 'dci-open-src', 'dci-open-ocr', 'dci-quickfill', 'dci-profile', 'dci-place-seg', 'dci-launch-tools']  # ([3.150.0] Credit fill, hidden)
                       and a0['svg'] == [True, True, True] and a0['text'] == ['', '', ''] and a0['label'] == ['Log', 'Statistics', 'Settings']
                       and a0['title'][1].startswith('Statistics:') and a0['title'][2].startswith('All settings') and a0['controls'] is True)
        PRESSED = "document.getElementById('dci-log-open').getAttribute('aria-pressed')"
        LOGVIS = "(l => !!l && !l.hidden)(document.getElementById('dci-log'))"
        pg.click('#dci-log-open'); H.settle(pg, 300)
        b0 = [pg.evaluate(LOGVIS), pg.evaluate(PRESSED)]
        pg.click('#dci-log-open'); H.settle(pg, 300)
        b1 = [pg.evaluate(LOGVIS), pg.evaluate(PRESSED)]
        print('B) an:', b0, '| aus:', b1)
        results.append(b0 == [True, 'true'] and b1 == [False, 'false'])
        pg.click('#dci-stats-open'); H.settle(pg, 800)
        c0 = pg.evaluate(STATE)
        print('C)', c0)
        results.append(c0['open'] and c0['stats'] and not c0['settings'] and c0['msgs'] and c0['msgs'][0].startswith('Only the statistics are open')
                       and c0['focus'] == 'stats-fold' and c0['rows'] == 0)
        # (the window of the dashboard over the bar)
        pg.locator('#dci-set-open').evaluate('b => b.click()'); H.settle(pg, 500)
        d0 = pg.evaluate(STATE)
        pg.locator('#dci-overlay .dci-head [data-act=close]').evaluate('b => b.click()'); H.settle(pg, 300)
        pg.locator('#dci-set-open').evaluate('b => b.click()'); H.settle(pg, 600)
        d1 = pg.evaluate(STATE)
        print('D) ⚙:', d0, '\n   zu, ⚙:', d1)
        results.append(d0['open'] and d0['settings'] and not d0['stats'] and d0['msgs'] and d0['msgs'][0].startswith('Only the settings are open')
                       and d1['open'] and d1['settings'] and len(d1['msgs']) == 1 and d1['rows'] == 0)
        pg.click('[data-el=msgs] [data-act=start-import]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Checks complete/.test(li.textContent))", 60)
        e0 = pg.evaluate(STATE)
        print('E) Zeilen:', e0['rows'])
        results.append(e0['rows'] > 0)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_focusfields():
    """Credits Importer 3.72.0 (collected item Z-TST): the former smoke/t_focus.py (until 3.71.0 compared with an old log), with its
    checks: typing slowly into a field keeps the focus there while the dashboard redraws – the date of a row (year, month, day),
    the date of a matrix column (its ▾ menu), the date of a matrix cell (its menu: 8 fields), the field "Find dates"."""
    def check(pg, label, sel, text, scope=None):
        loc = (scope or pg).locator(sel).first
        loc.click()
        pg.keyboard.type(text, delay=120)
        H.settle(pg, 1800)
        st = pg.evaluate("""() => { const a = document.activeElement; return { f: a && a.dataset ? a.dataset.f : a && a.tagName, v: a && a.value }; }""")
        ok = st['v'] is not None and text in str(st['v'])
        print(f'{"OK " if ok else "FEHLER"} {label}: aktiv={st["f"]} Wert={st["v"]!r}')
        return ok

    # (with the script's own gap, as before: the lookups in the background still run while it types)
    H.MAIN = H.MAIN_SLOW
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        H.open_discogs(ctx)
        pg, errs = H.open_mb_edit(ctx)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "document.querySelector('[data-el=sync]').textContent.includes('connected')", 20)

        def row(name):
            return pg.locator('.dci-group').filter(has=pg.locator('.dci-gname', has_text=name)).first.locator('tr.dci-row').first
        row('Bass Man').locator('[data-act=date-open]').click()
        results.append(check(pg, 'Zeile Jahr', '[data-f=rd-by]', '2001', row('Bass Man')))
        results.append(check(pg, 'Zeile Monat', '[data-f=rd-bm]', '03', row('Bass Man')))
        results.append(check(pg, 'Zeile Tag', '[data-f=rd-bd]', '02', row('Bass Man')))
        # the column date is in the ▾ menu of the column head
        pg.locator('[data-colhead] [data-act=mx-colmenu]').first.click(); H.settle(pg, 300)
        results.append(check(pg, 'Matrix-Spalte Jahr', '[data-f=cd-by]', '1999'))
        pg.locator('[data-colhead] [data-act=mx-colmenu]').first.click(); H.settle(pg, 300)
        pg.locator('[data-act=mx-menu]').first.click(); H.settle(pg, 400)
        n = pg.locator('[data-f^=xd-]').count()
        print('Zellmenü-Felder:', n)
        results.append(n == 8)
        if n:
            results.append(check(pg, 'Matrix-Zelle Jahr', '[data-f=xd-by]', '1998'))
        pg.click('#dci-overlay .dci-head h2'); H.settle(pg, 300)
        pg.evaluate("document.querySelector('[data-el=datefind]').open = true")
        results.append(check(pg, 'Daten-Suchfeld', '[data-f=datefind]', 'Recorded 1 May 2002'))
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_eva385():
    """Credits Importer 3.85.0 (collected item Z-EVA, rule S132): an event on a release with audio and videos – track 2 a video
    (MusicBrainz's flag), track 3 "Song Three (Official Video)" without the flag.
    A) The question offers "recorded at + video shot at (by media type)" first.
    B) Chosen: two rows – "recorded at" on tracks 1 and 4, "video shot at" on tracks 2 and 3; a message names track 3 (its title says
       video, MusicBrainz has an audio recording).
    C) (review) Another event, "video shot at" chosen as such: the hint for track 3 too."""
    import common_rows as C
    EV = H.uid("fefefefe", 12)
    H.COMPANIES[1032] = ('event', EV, 'Club Night 2020')
    H.lt(9001, H.uid('9e9e9e9e', 1), 'recorded at', 'event', 'recording', ())
    H.lt(9002, H.uid('9e9e9e9e', 2), 'recorded at', 'event', 'release', ())
    H.lt(9003, H.uid('9e9e9e9e', 3), 'video shot at', 'event', 'recording', ())
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.VIDEO_TRACKS.add(1)
    old = H.TITLES[2]
    H.TITLES[2] = 'Song Three (Official Video)'
    ROWS = """(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => /Club Night 2020/.test(x.querySelector('.dci-gname').textContent));
      return g ? [...g.querySelectorAll('tr.dci-row')].map(r => { const t = r.querySelector('[data-f=type]'); return (t ? (t.selectedOptions[0] || {}).text : '') + ' ' + (r.querySelector('[data-tcount]') || {textContent: ''}).textContent.trim(); }) : null; })()"""
    results = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.evaluate("localStorage.setItem('dci-rules-off', JSON.stringify(['S136']))")  # ([Z-EVL] 3.88.0) the question
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            pg.evaluate("document.querySelector('[data-el=manual]').hidden = false")
            H.manual_open(pg)
            pg.fill('[data-f=manual-artist]', f'https://musicbrainz.org/event/{EV}')
            pg.click('[data-act=add-manual]')
            H.wait_for(pg, "[...document.querySelectorAll('section.dci-group')].some(x => /Club Night 2020/.test(x.textContent))", 20)
            H.settle(pg, 300)
            btns = pg.evaluate("[...document.querySelectorAll('[data-el=manual-evq] button')].map(b => b.dataset.type || b.dataset.act)")
            print('A)', btns)
            results.append(btns[:1] == ['both'])
            pg.click('[data-el=manual-evq] [data-type=both]')
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            pg.evaluate("[...document.querySelectorAll('section.dci-group')].find(x => /Club Night 2020/.test(x.textContent)).querySelectorAll('[data-act=row-open], [data-act=tracks-open]').forEach(b => b.click())")
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            rows = pg.evaluate(ROWS)
            tracks = C.tracks_of_rows(pg, 'Club Night 2020')
            msgs = pg.evaluate("[...document.querySelectorAll('.dci-msg')].map(m => m.textContent.replace(/\\s+/g, ' ')).filter(t => /looks like a video/.test(t))")
            print('B)', rows, tracks, msgs)
            results.append(rows is not None and len(rows) == 2 and rows[0].startswith('recorded at') and rows[1].startswith('video shot at')
                           and (not tracks or tracks == [[1, 4], [2, 3]]) and len(msgs) == 1 and 'Song Three (Official Video)' in msgs[0])
            # C) (3.85.0 review) "video shot at" chosen as such: the hint for the title-only video too
            EV2 = H.uid('fefefefe', 13)
            H.COMPANIES[1034] = ('event', EV2, 'Club Night 2021')
            pg.evaluate("document.querySelector('[data-el=manual]').hidden = false")
            H.manual_open(pg)
            pg.fill('[data-f=manual-artist]', f'https://musicbrainz.org/event/{EV2}')
            pg.click('[data-act=add-manual]')
            H.wait_for(pg, "!!document.querySelector('[data-el=manual-evq] [data-type=\"video shot at\"]')", 20)
            pg.evaluate("document.querySelectorAll('.dci-msg').forEach(m => m.remove())")
            pg.click('[data-el=manual-evq] [data-type="video shot at"]')
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            c = pg.evaluate("[...document.querySelectorAll('.dci-msg')].some(m => /looks like a video/.test(m.textContent))")
            print('C)', c)
            results.append(c)
            print('Fehler:', errs)
            results.append(not errs)
            b.close()
    finally:
        H.TITLES[2] = old
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_ncy389():
    """Credits Importer 3.89.0 (collected item Z-NCY, rule S139): Bass Man credited "B. Man" (bass, vocals), "Bassman" in MusicBrainz;
    Writer W credited "W. Writer" (works matrix).
    A) The name clicks through the spellings on all his rows: "Bass Man" (his name), "Bassman" (the field empty – the name in
       MusicBrainz), "B. Man" again (where it started; (review) the source's spellings first).
    B) ⇄ of the bass row: only that row ("Bass Man"); the name again sets both the same (the first spelling, "B. Man").
    C) ⇄ of Writer W's column in the works matrix: its "credited as" the next spelling.
    D) Rule S139 off: no button on the name, no ⇄."""
    import common_rows as C
    H.ARTISTS[3001] = (H.ARTISTS[3001][0], 'Bassman')
    orig = H.discogs_release

    def rel():
        d = orig()
        for ea in d['extraartists']:
            if ea['name'] == 'Bass Man':
                ea['anv'] = 'B. Man'
        d['extraartists'].append({'name': 'Bass Man', 'anv': 'B. Man', 'role': 'Vocals', 'tracks': '', 'id': 3001, 'join': ''})
        for t in d['tracklist']:
            for ea in t['extraartists']:
                if ea['name'] == 'Writer W':
                    ea['anv'] = 'W. Writer'
        return d
    H.discogs_release = rel
    G = "[...document.querySelectorAll('section.dci-group')].find(x => /Bass|B\\. Man/.test(x.querySelector('.dci-gname').textContent))"
    CREDITS = f"[...{G}.querySelectorAll('tr.dci-row')].map(r => {{ const f = r.querySelector('[data-f=credit]'); return f ? f.value : '?'; }})"
    results = []
    for off in (False, True):
        with sync_playwright() as p:
            H.ENTRIES_VIEW = 'legacy'
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            if off:
                pg.evaluate("localStorage.setItem('dci-rules-off', JSON.stringify(['S139']))")
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            pg.evaluate(f"{G}.querySelectorAll('[data-act=row-open]').forEach(b => b.click())")
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            if off:
                d = pg.evaluate(f"[!!{G}.querySelector('[data-act=ncy-all]'), document.querySelectorAll('[data-act=ncy-row], [data-act=mx-ncy], [data-act=ncy-line]').length]")
                print('D)', d)
                results.append(d == [False, 0])
                results.append(not errs)
                b.close()
                continue
            seen = [pg.evaluate(CREDITS)]
            for _ in range(3):
                pg.evaluate(f"{G}.querySelector('[data-act=ncy-all]').click()")
                H.wait_still(pg, "document.body.innerHTML", 10, 200)
                seen.append(pg.evaluate(CREDITS))
            focus = pg.evaluate("(document.activeElement || {}).dataset ? document.activeElement.dataset.act : ''")
            print('A)', seen, focus)
            results.append(seen == [['B. Man', 'B. Man'], ['Bass Man', 'Bass Man'], ['', ''], ['B. Man', 'B. Man']] and focus == 'ncy-all')
            pg.evaluate(f"{G}.querySelector('tr.dci-row [data-act=ncy-row]').click()")
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            b1 = pg.evaluate(CREDITS)
            pg.evaluate(f"{G}.querySelector('[data-act=ncy-all]').click()")
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            b2 = pg.evaluate(CREDITS)
            print('B)', b1, b2)
            results.append(sorted(b1) == ['B. Man', 'Bass Man'] and b2 == ['B. Man', 'B. Man'])
            col = "[...document.querySelectorAll('.dci-matrix thead th[data-colhead]')].find(th => /Writer W|W\\. Writer/.test(th.textContent))"
            c0 = pg.evaluate(f"(th => th ? th.querySelector('[data-f=mx-credit]').value : null)({col})")
            pg.evaluate(f"(th => th && th.querySelector('[data-act=mx-ncy]').click())({col})")
            H.wait_still(pg, "document.body.innerHTML", 10, 200)
            c1 = pg.evaluate(f"(th => th ? th.querySelector('[data-f=mx-credit]').value : null)({col})")
            print('C)', c0, '→', c1)
            results.append(c0 is not None and c1 is not None and c0 != c1)
            results.append(not errs)
            b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_evnote392():
    """Credits Importer 3.92.0 (collected item Z-EVL, rule S136): an event pasted into "Add entry manually" without a role, track 2 a video –
    below the line (and in the log): "Event “Club Night 2020”: recorded at on tracks 1, 3, 4 · video shot at on track 2 – the type can be
    changed in its row." (no question); the next entry added: the note gone.
    B) (review) no video: "… recorded at on all tracks – …" (not "on tracks all"); its row removed: the note gone with it."""
    EV = H.uid('fefefefe', 12)
    H.COMPANIES[1032] = ('event', EV, 'Club Night 2020')
    H.lt(9001, H.uid('9e9e9e9e', 1), 'recorded at', 'event', 'recording', ())
    H.lt(9003, H.uid('9e9e9e9e', 3), 'video shot at', 'event', 'recording', ())
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.VIDEO_TRACKS.add(1)
    EXTRA = H.uid('dddddddd', 31)
    H.ARTISTS[3031] = (EXTRA, 'Extra Person')
    NOTE = "(() => { const n = document.querySelector('[data-el=manual-evq] [data-el=ev-note]'); const q = document.querySelector('[data-el=manual-evq]'); return n && !q.hidden ? n.textContent : null; })()"
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        pg.evaluate("document.querySelector('[data-el=manual]').hidden = false")
        H.manual_open(pg)
        pg.fill('[data-f=manual-artist]', f'https://musicbrainz.org/event/{EV}')
        pg.click('[data-act=add-manual]')
        H.wait_for(pg, "[...document.querySelectorAll('section.dci-group')].some(x => /Club Night 2020/.test(x.textContent))", 20)
        H.wait_still(pg, "document.body.innerHTML", 10, 300)
        a = pg.evaluate(NOTE)
        logs = [x[9:] for x in pg.locator('#dci-log li').all_inner_texts() if x[9:].startswith('Event “Club')]
        ask = pg.evaluate("!!document.querySelector('[data-el=manual-evq] [data-act=manual-evq]')")
        pg.evaluate("document.querySelector('[data-el=manual]').hidden = false")
        H.manual_open(pg)
        pg.fill('[data-f=manual-artist]', f'https://musicbrainz.org/artist/{EXTRA}')
        pg.fill('[data-f=manual-role]', 'producer')
        pg.click('[data-act=add-manual]')
        H.wait_still(pg, "document.body.innerHTML", 10, 300)
        b2 = pg.evaluate(NOTE)
        print('A)', a, logs, ask, '| danach:', b2)
        results.append(a == 'Event “Club Night 2020”: recorded at on tracks 1, 3, 4 · video shot at on track 2 – the type can be changed in its row.'
                       and logs == [a] and not ask and b2 is None and not errs)
        b.close()
    H.VIDEO_TRACKS.discard(1)
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        pg.evaluate("document.querySelector('[data-el=manual]').hidden = false")
        H.manual_open(pg)
        pg.fill('[data-f=manual-artist]', f'https://musicbrainz.org/event/{EV}')
        pg.click('[data-act=add-manual]')
        H.wait_for(pg, "[...document.querySelectorAll('section.dci-group')].some(x => /Club Night 2020/.test(x.textContent))", 20)
        H.wait_still(pg, "document.body.innerHTML", 10, 300)
        a = pg.evaluate(NOTE)
        # ((3.190.0) the entry of that name – the question of a place on these recordings names the event too, S334)
        pg.evaluate("[...document.querySelectorAll('section.dci-group')].find(x => /Club Night 2020/.test(x.querySelector('.dci-gname strong').textContent)).querySelectorAll('[data-act=remove-row]').forEach(x => x.click())")
        H.wait_still(pg, "document.body.innerHTML", 10, 300)
        b2 = pg.evaluate(NOTE)
        print('B)', a, '| entfernt:', b2)
        results.append(a == 'Event “Club Night 2020”: recorded at on all tracks – the type can be changed in its row.' and b2 is None and not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_head393():
    """Credits Importer 3.93.0: A) (Z-TRR) tracks in short – two tracks one by one, a range from three on: "tracks 1, 3–5, 7, 8",
    "tracks 2, 3" (until 3.92.0 "1, 3–5, 7–8", "2–3"). B) (Z-BCST) "Reading …" above the sticky bar: the bar does not cover the
    bottom of its letters (g, p) – the text ends above it. C) (Z-CNAME) the bar names the companion: "Script Companion: off" (until 3.92.0 "Discogs view: off")."""
    H.REC.extend(H.uid('bbbbbbbb', i) for i in range(5, 9))
    H.TITLES[:] = ['Song One', 'Song Two', 'Song Three', 'Song Four', 'Song Five', 'Song Six', 'Song Seven', 'Song Eight']
    TEXT = """Tracks 1, 3-5, 7, 8: Jane Doe – guitar
Tracks 2-3: John Roe – piano"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        c = pg.evaluate("(document.querySelector('.dci-syncstatus') || { textContent: '' }).textContent.trim()")
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', TEXT)
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.settle(pg, 800)
        pg.click('.dci-head [data-act=view-toggle]')
        H.settle(pg, 500)
        a = pg.evaluate("""[...document.querySelectorAll('section.dci-group')].filter(g => /Jane Doe|John Roe/.test(g.textContent))
          .flatMap(g => [...g.querySelectorAll('.dci-cl-tracks')].map(x => x.textContent.trim())).sort()""")
        pg.evaluate("(() => { const el = document.querySelector('[data-el=busy]'); el.hidden = false; el.textContent = 'Reading Bandcamp …'; document.querySelector('[data-el=msgs]').innerHTML = ''; })()")
        H.settle(pg, 200)
        bb = pg.evaluate("""(() => { const el = document.querySelector('[data-el=busy]'); const rg = document.createRange(); rg.selectNodeContents(el);
          return [rg.getBoundingClientRect().bottom, document.querySelector('[data-el=stick]').getBoundingClientRect().top]; })()""")
        print('A)', a, '| B) Textende / Leiste:', bb, '| C)', c)
        results.append(a == ['tracks 1, 3–5, 7, 8', 'tracks 2, 3'])
        results.append(bb[0] <= bb[1])
        results.append(c.startswith('Script Companion: ') and not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_foot397():
    """Credits Importer 3.97.0 (collected item Z-FOOT): the run in the footer.
    A) While the import reads and compares: left in the footer's line a yellow chip with the latest step (the whole text and the
       requests done in its tooltip), filled as far as done, and the 2-px line along the top of the footer (its width the same share;
       [Z-PROG] 3.105.0: 6 px).
    B) All done: the chip green "All imports and checks done" – it stays; the line is gone; the footer as high as before (one line;
       3.112.0: measured without the [Z-YELL] counters, which together with the chip need a second line in the test window).
    C) Dark: the chip in the dark colours."""
    STATE = """(() => { const c = document.querySelector('.dci-foot [data-el=foot-run]'); const l = document.querySelector('.dci-foot [data-el=foot-line]');
      if (!c) return null; const r = c.getBoundingClientRect(); const bar = document.querySelector('.dci-foot-bar').getBoundingClientRect();
      return { hidden: c.hidden, busy: c.classList.contains('dci-foot-run-busy'), done: c.classList.contains('dci-foot-run-done'), text: c.textContent.trim(),
        title: c.title, pct: c.dataset.pct || '', bg: getComputedStyle(c).backgroundImage.slice(0, 60), color: getComputedStyle(c).color,
        line: l ? !l.hidden : null, lineH: l ? l.getBoundingClientRect().height : 0, leftOfSum: r.right <= document.querySelector('.dci-sum').getBoundingClientRect().left + 1,
        inBar: r.top >= bar.top - 1 && r.bottom <= bar.bottom + 1 }; })()"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        seen = []
        for _ in range(60):
            st = pg.evaluate(STATE)
            if st and not st['hidden'] and st['busy']:
                seen.append(st)
                if len(seen) >= 2:
                    break
            H.settle(pg, 150)
        a0 = seen[-1] if seen else None
        print('A) arbeitet:', a0)
        results.append(bool(a0) and a0['busy'] and a0['line'] and a0['lineH'] == 6 and a0['text'] and a0['text'] in a0['title'] and a0['inBar'] and a0['leftOfSum']
                       and a0['color'] == 'rgb(122, 90, 0)')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_for(pg, "(c => !!c && c.classList.contains('dci-foot-run-done'))(document.querySelector('.dci-foot [data-el=foot-run]'))", 60)
        H.settle(pg, 300)
        b0 = pg.evaluate(STATE)
        # the footer's line no higher with the chip than without it ([Z-YELLDATE] 3.112.0: the notes' dates now give this release
        # [Z-YELL] counters; chip and counters together do not fit one line of the test window, so the counters are hidden here)
        h = pg.evaluate("""(() => { const bar = document.querySelector('.dci-foot-bar'); const c = document.querySelector('[data-el=foot-run]');
          const y = document.querySelector('.dci-foot [data-el=yell]'); const yd = y ? y.style.display : ''; if (y) y.style.display = 'none';
          const with_ = bar.getBoundingClientRect().height; c.hidden = true; const without = bar.getBoundingClientRect().height; c.hidden = false;
          if (y) y.style.display = yd; return [with_, without]; })()""")
        print('B) fertig:', b0, h)
        results.append(bool(b0) and b0['done'] and not b0['busy'] and not b0['hidden'] and b0['text'] == 'All imports and checks done' and b0['line'] is False
                       and b0['pct'] == '100' and h[0] == h[1])
        ctx2 = H.new_context(b)
        ctx2.add_init_script(script="try { localStorage.setItem('dci-theme-window', JSON.stringify('dark')); } catch (e) {}")
        pg2, errs2 = H.open_mb_edit(ctx2, companion=False)
        pg2.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg2)
        H.wait_for(pg2, "(c => !!c && c.classList.contains('dci-foot-run-done'))(document.querySelector('.dci-foot [data-el=foot-run]'))", 90)
        c0 = pg2.evaluate(STATE)
        print('C) dunkel:', c0['color'])
        results.append(c0['color'] == 'rgb(191, 232, 204)')
        print('Fehler:', errs, errs2)
        results.append(not errs and not errs2)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_search3137():
    """Credits Importer 3.137.0 (collected item Z-SEARCH): the search of the dashboard.
    A) 🔍 in the head (before the statistics) and "/" (not while typing in a field) open a field at the top right, the focus in it.
    B) As you type (from two letters, no case, no accents): names of entries ("guit" → Multi Man's “Electric Guitar” chip, an entry's name
       and its MusicBrainz name one hit), the counter "1 / n"; the hit scrolled into view and lit up (.dci-search-hit).
    C) ↓ / Enter and ↑ go from hit to hit (round); no hit: "No hits"; tooltips and notes are not searched ("drag dates here").
    D) A hit hidden behind "▸ n more" (an entry's lines shown: 1): the button lit up, "(hidden)"; nothing unfolded.
    E) Esc closes the search, the dashboard stays open, the focus back on 🔍; 🔍 again opens it with the text kept."""
    CRED = [('Multi Man', 'Electric Guitar, Acoustic Guitar, Drums, Piano', 3071, ''), ('Zoë Quist', 'Bass', 3072, '')]
    for n, _r, i, _t in CRED:
        H.ARTISTS[i] = (H.uid('dddddddd', i - 2990), n)
    orig = H.discogs_release

    def rel():
        d = orig()
        d['extraartists'] = [{'name': n, 'anv': '', 'role': r, 'tracks': t, 'id': i, 'join': ''} for n, r, i, t in CRED]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    COUNT = "document.querySelector('[data-el=search-count]').textContent"
    LIT = "(() => { const h = document.querySelector('#dci-overlay .dci-search-hit'); return h ? [h.className, h.textContent.trim().slice(0, 40)] : null; })()"
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        H.ENTRIES_VIEW = 'matrix'
        ctx = H.new_context(b)
        ctx.add_init_script("if (/musicbrainz/.test(location.hostname)) { localStorage.setItem('dci-view', JSON.stringify('compact')); localStorage.setItem('dci-em-show', '1'); }")
        H.RULES_OFF = ['S833']  # ([3.312.0] F-UNFOLDALL: an unfolded entry shows all its lines – "▸ n more" only with S833 off)
        try:
            pg, errs = H.open_mb_edit(ctx, companion=False)
        finally:
            H.RULES_OFF = []
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 500)
        head = pg.evaluate("[...document.querySelectorAll('.dci-head [data-act]')].map(x => x.dataset.act)")
        order = head.index('search-open') < head.index('stats-open') if 'search-open' in head else False
        # "/" in a field of the dashboard is typed there
        H.manual_open(pg)
        pg.click('[data-f=manual-artist]')
        pg.keyboard.press('/')
        typed = pg.evaluate("document.querySelector('[data-f=manual-artist]').value")
        H.manual_open(pg)
        pg.fill('[data-f=manual-artist]', '')
        pg.locator('#dci-overlay .dci-body').click(position={'x': 3, 'y': 3})
        pg.keyboard.press('/')
        H.settle(pg, 200)
        a = pg.evaluate("({ open: !document.querySelector('[data-el=search]').hidden, focus: document.activeElement.dataset.f, pressed: document.querySelector('.dci-head [data-act=search-open]').getAttribute('aria-expanded') })")
        print('A)', order, repr(typed), a)
        results.append(order and typed == '/' and a == {'open': True, 'focus': 'search', 'pressed': 'true'})
        pg.keyboard.type('GUIT')
        H.settle(pg, 400)
        b1 = [pg.evaluate(COUNT), pg.evaluate(LIT)]
        pg.fill('[data-f=search]', 'zoe')
        H.settle(pg, 400)
        b2 = [pg.evaluate(COUNT), pg.evaluate(LIT)]
        print('B)', b1, b2)
        results.append(b1[0].startswith('1 / ') and b1[1] and 'guitar' in b1[1][1].lower() and b2[0] == '1 / 1' and b2[1] and b2[1][1] == 'Zoë Quist')
        pg.fill('[data-f=search]', 'guitar')
        H.settle(pg, 400)
        n = int(pg.evaluate(COUNT).split('/')[1].split()[0])
        seq = []
        for k in ['ArrowDown', 'Enter', 'ArrowUp']:
            pg.keyboard.press(k)
            H.settle(pg, 120)
            seq.append(pg.evaluate(COUNT).split(' (')[0])
        pg.fill('[data-f=search]', 'drag dates')
        H.settle(pg, 400)
        none = pg.evaluate(COUNT)
        print('C)', n, seq, none)
        results.append(n >= 2 and seq == ['2 / %d' % n, '%d / %d' % (min(3, n) if n >= 3 else 1, n), '2 / %d' % n] and none == 'No hits')
        pg.fill('[data-f=search]', 'piano')
        H.settle(pg, 400)
        d = [pg.evaluate(COUNT), pg.evaluate(LIT), pg.evaluate("[...document.querySelectorAll('.dci-em-chipname')].some(x => /piano/i.test(x.textContent))")]
        print('D)', d)
        results.append(d[0] == '1 / 1 (hidden)' and d[1] and 'dci-em-more' in d[1][0] and not d[2])
        pg.keyboard.press('Escape')
        H.settle(pg, 200)
        e = pg.evaluate("({ open: !document.querySelector('[data-el=search]').hidden, dash: !document.getElementById('dci-overlay').hidden, focus: document.activeElement.dataset.act || '' })")
        pg.click('.dci-head [data-act=search-open]')
        H.settle(pg, 300)
        kept = pg.evaluate("document.querySelector('[data-f=search]').value")
        print('E)', e, kept)
        results.append(e == {'open': False, 'dash': True, 'focus': 'search-open'} and kept == 'piano')
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    H.discogs_release = orig
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_search3137r():
    """Credits Importer 3.137.0 (review of Z-SEARCH): the search after the dashboard is built anew, Esc with a popover open, a role of a
    compact line (legacy).
    A) The search open, the language switched (the dashboard built anew): closed, and one click on 🔍 opens it again.
    B) The search open and "⚙ Options ▾" of the footer open: Esc closes the options first, the next the search, the dashboard stays.
    C) The view compact, the entries as before (legacy): "bass" is found at the role of its line, not hidden.
    D) "/" in a field of MusicBrainz's page is typed there; ✕ of the box puts the focus back on 🔍."""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        ctx.add_init_script("if (/musicbrainz/.test(location.hostname)) localStorage.setItem('dci-view', JSON.stringify('compact'))")
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        OPEN = "!document.querySelector('[data-el=search]').hidden"
        pg.click('.dci-head [data-act=search-open]')
        H.settle(pg, 200)
        H.open_settings(pg, 'general')
        pg.select_option('.dci-set-pane [data-f=lang]', 'de')
        H.settle(pg, 800)
        a0 = pg.evaluate(OPEN)
        pg.click('.dci-head [data-act=search-open]')
        H.settle(pg, 200)
        a1 = pg.evaluate(OPEN)
        pg.select_option('.dci-set-pane [data-f=lang]', 'en') if pg.locator('.dci-set-pane [data-f=lang]').count() else None
        H.settle(pg, 800)
        print('A) nach dem Neuaufbau offen:', a0, '| ein Klick:', a1)
        results.append(a0 is False and a1 is True)
        if not pg.evaluate(OPEN):
            pg.click('.dci-head [data-act=search-open]')
            H.settle(pg, 200)
        # ("⚙ Options ▾" is there in a dashboard narrower than about 1,100 px)
        pg.set_viewport_size({'width': 1000, 'height': 900})
        H.settle(pg, 300)
        pg.locator('[data-act=foot-opts]').evaluate('b => { b.click(); b.focus(); }')
        H.settle(pg, 200)
        b0 = pg.evaluate("!!document.querySelector('[data-act=foot-opts][aria-expanded=true]')")
        pg.keyboard.press('Escape')
        H.settle(pg, 200)
        b1 = [pg.evaluate("!!document.querySelector('[data-act=foot-opts][aria-expanded=true]')"), pg.evaluate(OPEN)]
        pg.keyboard.press('Escape')
        H.settle(pg, 200)
        b2 = [pg.evaluate(OPEN), pg.evaluate("!document.getElementById('dci-overlay').hidden")]
        print('B) Optionen offen:', b0, '| Esc – Optionen zu, Suche offen:', b1, '| dann Suche zu, Dashboard offen:', b2)
        results.append(b0 and b1 == [False, True] and b2 == [False, True])
        pg.click('.dci-head [data-act=search-open]')
        H.settle(pg, 200)
        pg.fill('[data-f=search]', 'bass')
        H.settle(pg, 400)
        c = [pg.evaluate("document.querySelector('[data-el=search-count]').textContent"), pg.evaluate("(document.querySelector('#dci-overlay .dci-search-hit') || {}).className || ''")]
        print('C)', c)
        results.append(not c[0].endswith('(hidden)') and c[0] != 'No hits' and 'dci-row' not in c[1] and c[1] != '')
        pg.click('[data-el=search] .dci-search-box [data-act=search-open]')
        H.settle(pg, 200)
        d1 = pg.evaluate("document.activeElement.dataset.act || ''")
        pg.evaluate("(() => { const i = document.createElement('input'); i.id = 'mbfield'; document.body.prepend(i); })()")
        pg.focus('#mbfield')
        pg.keyboard.press('/')
        H.settle(pg, 200)
        d2 = [pg.evaluate("document.getElementById('mbfield').value"), pg.evaluate(OPEN)]
        print('D) Fokus nach ✕:', d1, '| "/" im Feld der Seite:', d2)
        results.append(d1 == 'search-open' and d2 == ['/', False])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_head3232():
    """Credits Importer 3.232.0 (more room for the entries), at 900 px with the words in the head (the default).
    A) (Z-HEADONE, S564) The head in one line: "CI" (its name in the tooltip), the release's name with its tooltip, the companion as a
       badge (no tab: grey) with "open in background" beside it – its status still read "Script Companion: no Discogs tab" –, the tools
       as symbols (no words).
    B) (Z-ADDENTRYFOLD, S566) "＋ Entry" alone; a click opens the fields (the first focused); something typed and the focus elsewhere:
       open; emptied and left: folded again.
    C) (Z-TRAY, S565) "Dates & tracks" folded: "＋ Entry", the pools and its line together – the bar below the head at most 110 px.
    D) (Z-HEADSHRINK, S567) Scrolled down: the head slim (no companion, no tools, ▾ and ✕), ▾ shows it whole until the top; scrolled
       down again: slim; "Slim head" in "More" of the head (pressed) off: whole, stored, on again; ⚙ Settings → Appearance "Slim head
       while scrolling" off (stored): whole.
    E) The four rules off: the title "Credits Importer", the companion's sentence, the line "Add entry manually", no tray, no slim head."""
    LINE = """(() => { const h = document.querySelector('.dci-head'); const kids = [...h.querySelectorAll(':scope > h2, :scope > .dci-source > *, :scope > .dci-sync, :scope > .dci-head-tools')]
      .filter(k => k.offsetParent !== null && k.getBoundingClientRect().width > 0);
      const mids = kids.map(k => { const r = k.getBoundingClientRect(); return Math.round(r.top + r.height / 2); });
      const t = h.querySelector('h2'); const link = h.querySelector('.dci-source > a'); const badge = h.querySelector('.dci-sync-badge');
      const shown = (e) => [...e.querySelectorAll('span')].filter(x => getComputedStyle(x).display !== 'none' && !x.classList.contains('dci-vh') && !x.classList.contains('dci-title-full')
        && x.getBoundingClientRect().width > 1).map(x => x.textContent.trim()).filter(Boolean).join(' ');
      return { spread: Math.max(...mids) - Math.min(...mids), h: Math.round(h.getBoundingClientRect().height), title: [shown(t) || t.textContent.trim(), t.title],
        link: link ? !!link.title : null, badge: badge ? [badge.dataset.state, shown(badge)] : null,
        open: !!h.querySelector('.dci-syncstatus [data-act=sync-open]'), status: h.querySelector('.dci-syncstatus').textContent.trim().slice(0, 40),
        words: [...h.querySelectorAll('.dci-head-tools > .dci-ibtn .dci-hlabel')].filter(x => x.offsetParent !== null).length }; })()"""
    MAN = """(() => { const m = document.querySelector('[data-el=manual]'); const f = m.querySelector('[data-f=manual-artist]');
      return { folded: m.classList.contains('dci-manual-folded'), btn: !!m.querySelector('[data-act=manual-open]') && m.querySelector('[data-act=manual-open]').offsetParent !== null,
        field: f.offsetParent !== null, focus: document.activeElement === f }; })()"""
    SHR = """(() => { const o = document.getElementById('dci-overlay'); const vis = (s) => { const e = o.querySelector(s); return !!e && e.offsetParent !== null; };
      return { shrunk: o.classList.contains('dci-shrunk'), sync: vis('.dci-head .dci-sync'), search: vis('[data-act=search-open]'), un: vis('[data-act=head-unshrink]'),
        close: vis('.dci-head .dci-close'), h: Math.round(o.querySelector('.dci-head').getBoundingClientRect().height) }; })()"""
    SCROLL = "(y) => { document.querySelector('#dci-overlay [data-el=body]').scrollTop = y; }"
    results = []
    chrome0 = H.CHROME
    H.HEAD_SHRINK = None
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            for off in (False, True):
                H.CHROME = 'words'
                # ((3.242.0) S607 off: the line "Add entry manually" folded to "＋ Entry" as in 3.232.0 – its small window is case ui3242)
                # ((3.265.0) S700 off: "CI" in the one line as in 3.232.0 – the logo instead is case logos3265 of t_discogs.py)
                H.RULES_OFF = ['S564', 'S565', 'S566', 'S567', 'S607'] if off else ['S607', 'S700']
                ctx = b.new_context(viewport={'width': 900, 'height': 1000})
                H.install_routes(ctx)
                H.add_mapping(ctx)
                pg, errs = H.open_mb_edit(ctx)
                pg.on('dialog', lambda d: d.accept())
                pg.wait_for_selector('#dci-open', timeout=20000)
                H.open_dashboard(pg)
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
                H.settle(pg, 800)
                a = pg.evaluate(LINE)
                m0 = pg.evaluate(MAN)
                if pg.locator('.dci-pools-toggle').get_attribute('aria-expanded') == 'true':
                    pg.click('.dci-pools-toggle')
                    H.settle(pg, 300)
                pg.evaluate("document.querySelectorAll('#dci-overlay .dci-msgs .dci-x, #dci-overlay .dci-msgs [data-act=msg-close]').forEach(b => b.click())")
                H.settle(pg, 200)
                c = pg.evaluate("""(() => { const st = document.querySelector('[data-el=stick]'); const d = document.querySelector('[data-el=dates]');
                  return { h: Math.round(st.getBoundingClientRect().height), tray: d.classList.contains('dci-tray') }; })()""")
                pg.evaluate(SCROLL, 900)
                H.settle(pg, 400)
                d1 = pg.evaluate(SHR)
                if off:
                    print('E) aus:', a, m0, c, d1)
                    results.append(a['title'][0].startswith('Credits Importer') and not a['badge'] and a['status'].startswith('Script Companion: no Discogs tab')
                                   and not m0['folded'] and m0['field'] and not c['tray'] and not d1['shrunk'] and d1['search'])
                else:
                    print('A)', a)
                    results.append(a['spread'] <= 4 and a['title'] == ['CI', 'Credits Importer'] and a['link'] and a['badge'] == ['none', 'Companion'] and a['open']
                                   and a['status'].startswith('Script Companion: no Discogs tab') and a['words'] == 0)
                    pg.evaluate(SCROLL, 0)
                    H.settle(pg, 300)
                    pg.click('[data-act=manual-open]')
                    H.settle(pg, 200)
                    m1 = pg.evaluate(MAN)
                    pg.keyboard.type('abc')
                    pg.locator('#dci-overlay [data-el=toolbar]').click(position={'x': 2, 'y': 2})
                    H.settle(pg, 200)
                    m2 = pg.evaluate(MAN)
                    pg.fill('[data-f=manual-artist]', '')
                    pg.locator('#dci-overlay [data-el=toolbar]').click(position={'x': 2, 'y': 2})
                    H.settle(pg, 200)
                    m3 = pg.evaluate(MAN)
                    pg.focus('[data-f=manual-artist]') if m3['field'] else None
                    print('B)', m0, m1, m2, m3)
                    results.append(m0 == {'folded': True, 'btn': True, 'field': False, 'focus': False} and m1['field'] and m1['focus'] and m2['field'] and not m2['folded']
                                   and m3['folded'] and not m3['field'])
                    print('C)', c)
                    results.append(c['tray'] and c['h'] <= 110)
                    pg.evaluate(SCROLL, 900)
                    H.settle(pg, 400)
                    d1 = pg.evaluate(SHR)
                    pg.click('[data-act=head-unshrink]')
                    H.settle(pg, 300)
                    d2 = pg.evaluate(SHR)
                    pg.evaluate(SCROLL, 950)
                    H.settle(pg, 300)
                    d3 = pg.evaluate(SHR)
                    pg.evaluate(SCROLL, 0)
                    H.settle(pg, 300)
                    pg.evaluate(SCROLL, 900)
                    H.settle(pg, 400)
                    d4 = pg.evaluate(SHR)
                    # "Slim head" in "More": pressed; off and on again there
                    more0 = pg.evaluate("document.querySelector('.dci-head [data-act=head-shrink]').getAttribute('aria-pressed')")
                    pg.locator('.dci-head [data-act=head-shrink]').evaluate('b => b.click()')
                    H.settle(pg, 200)
                    more1 = [pg.evaluate("document.querySelector('.dci-head [data-act=head-shrink]').getAttribute('aria-pressed')"), pg.evaluate("localStorage.getItem('dci-head-shrink')"),
                             pg.evaluate("document.getElementById('dci-overlay').classList.contains('dci-shrunk')")]
                    pg.locator('.dci-head [data-act=head-shrink]').evaluate('b => b.click()')
                    H.settle(pg, 200)
                    more2 = [pg.evaluate("document.querySelector('.dci-head [data-act=head-shrink]').getAttribute('aria-pressed')"), pg.evaluate("localStorage.getItem('dci-head-shrink')")]
                    print('D2) „Slim head“ in More:', more0, more1, more2)
                    results.append(more0 == 'true' and more1 == ['false', 'false', False] and more2 == ['true', None])
                    H.open_settings(pg, 'appearance')
                    pg.uncheck('[data-el=settings] [data-set=head-shrink]')
                    H.settle(pg, 200)
                    pg.locator('.dci-head [data-act=settings-open]').evaluate('b => b.click()')
                    H.settle(pg, 300)
                    pg.evaluate(SCROLL, 0)
                    H.settle(pg, 200)
                    pg.evaluate(SCROLL, 900)
                    H.settle(pg, 400)
                    d5 = [pg.evaluate(SHR), pg.evaluate("localStorage.getItem('dci-head-shrink')")]
                    print('D) schmal:', d1, '| ▾:', d2, d3, '| wieder:', d4, '| aus:', d5)
                    results.append(d1['shrunk'] and not d1['sync'] and not d1['search'] and d1['un'] and d1['close'] and d1['h'] <= 40
                                   and not d2['shrunk'] and d2['search'] and not d3['shrunk'] and d4['shrunk'] and not d5[0]['shrunk'] and d5[1] == 'false')
                print('Fehler:', errs)
                results.append(not errs)
                ctx.close()
            b.close()
    finally:
        H.CHROME = chrome0
        H.HEAD_SHRINK = False
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_ui3242():
    """Credits Importer 3.242.0 (collected items Z-POOLONELINE, Z-ENTRYPOP, Z-ARQCOMPACT, Z-SHORTDATES2; rules S606 – S608, S610). Zooid (two
    sessions: dates and track groups in the pools), the dashboard 1100 px wide.
    A) "Dates & tracks" folded with the pools kept: ⇕ at the front of the dates; a click puts the pools in one line (remembered) – 📅 the dates,
       as many as fit, "+N ▾" for the others, ＋ ((3.243.0) six dates with the chip of the single days); 💿 the track groups; "＋ Entry" short with the MusicBrainz tag. "+N ▾" shows the N others
       (draggable); Esc closes them.
    B) "＋ Entry": a small window with one field; a text that is no MBID says so; Writer W's address adds the entry and "＋ Another role for
       Writer W" opens with its search focused – the types as chips, several in a line; a type chosen: its rows (one per date of the matrix's
       column), no empty line.
    C) The date matrix (open, "Apply"): its cells short as the pool's chips ("🎙️…"), the whole name their aria-label; the events of the
       entries (by event) the same.
    D) S606, S607 off: two lines and the fields of "Add entry manually" as before."""
    import re
    import zooid
    zooid.setup()
    ONE = """(() => { const d = document.querySelector('[data-el=dates]'); const st = document.querySelector('[data-el=stick]'); const mb = document.querySelector('.dci-manual .dci-me-mb');
      const word = document.querySelector('.dci-manual .dci-me-word');
      return { one: d.classList.contains('dci-tray-one'), on: st.classList.contains('dci-ol-on'), tog: [...document.querySelectorAll('[data-act=pool-oneline]')].map(b => b.getAttribute('aria-pressed')),
        mb: !!mb && getComputedStyle(mb).display !== 'none', word: !!word && getComputedStyle(word).display !== 'none',
        shown: [...d.querySelectorAll('[data-ol=dates] > .dci-date-chip')].filter(c => !c.hidden).length, all: d.querySelectorAll('[data-ol=dates] > .dci-date-chip').length,
        more: (d.querySelector('[data-act=ol-more][data-pool=dates]:not([hidden])') || { textContent: '' }).textContent.trim(),
        tracks: d.querySelectorAll('[data-ol=tracks] > .dci-date-chip').length, height: Math.round(d.querySelector('[data-el=oneline]') ? d.querySelector('[data-el=oneline]').getBoundingClientRect().height : 0) }; })()"""
    results = []

    def start(p, off=()):
        H.RULES_OFF = list(off)
        H.ENTRIES_VIEW = 'matrix'
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.set_viewport_size({'width': 1100, 'height': 900})
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 15, 300)
        if pg.evaluate("document.querySelector('.dci-pools-toggle').getAttribute('aria-expanded')") == 'true':
            pg.click('.dci-pools-head .dci-pools-fold')
            H.settle(pg, 300)
        return b, pg, errs
    try:
        with sync_playwright() as p:
            b, pg, errs = start(p)
            a0 = pg.evaluate(ONE)
            pg.click('[data-act=pool-oneline]')
            H.settle(pg, 300)
            a1 = pg.evaluate(ONE)
            kept = pg.evaluate("localStorage.getItem('dci-pool-oneline')")
            n = int(re.sub(r'\D', '', a1['more']) or 0)
            pop = []
            if n:
                pg.click('[data-act=ol-more][data-pool=dates]')
                H.settle(pg, 300)
                pop = pg.evaluate("[...document.querySelectorAll('[data-el=ol-pop] .dci-date-chip')].map(c => [c.getAttribute('draggable'), c.querySelector('.dci-chip-main').getAttribute('aria-label')])")
                pg.keyboard.press('Escape')
                H.settle(pg, 200)
            closed = pg.evaluate("!document.querySelector('[data-el=ol-pop]')")
            print('A)', a0, '\n  ', a1, kept, pop, closed)
            results.append(a0['tog'] == ['false'] and not a0['one'] and a1['one'] and a1['on'] and a1['tog'] == ['true'] and a1['mb'] and not a1['word'] and kept == 'true'
                           and a1['shown'] + n == a1['all'] == 6 and a1['tracks'] == 2 and a1['height'] < 40 and n >= 1 and len(pop) == n and all(x[0] == 'true' for x in pop) and closed)
            # B) the small window of "＋ Entry"
            pg.click('[data-act=manual-open]')
            H.settle(pg, 200)
            ep = pg.evaluate("(() => { const p = document.querySelector('[data-el=entry-pop]'); return p ? [p.querySelectorAll('input').length, document.activeElement && document.activeElement.dataset.f] : null; })()")
            pg.keyboard.type('nothing')
            pg.keyboard.press('Enter')
            H.settle(pg, 200)
            err = pg.evaluate("(document.querySelector('[data-el=ep-err]') || { textContent: '' }).textContent.trim()")
            pg.fill('[data-f=ep-url]', f'https://musicbrainz.org/artist/{H.ARTISTS[3007][0]}')
            pg.keyboard.press('Enter')
            H.wait_for(pg, "!!document.querySelector('[data-el=arq]')", 20)
            H.settle(pg, 300)
            arq = pg.evaluate("""(() => { const q = document.querySelector('[data-el=arq]'); const col = q.querySelector('.dci-arq-col'); const t = [...col.querySelectorAll('.dci-arq-type')];
              return { flow: q.classList.contains('dci-arq-flow'), focus: document.activeElement && document.activeElement.dataset.f, popGone: !document.querySelector('[data-el=entry-pop]'),
                sameLine: t.length > 1 && Math.abs(t[0].getBoundingClientRect().top - t[1].getBoundingClientRect().top) < 3, name: q.textContent.includes('Writer W') }; })()""")
            pg.locator('[data-el=arq] .dci-arq-type').first.click()
            H.settle(pg, 500)
            rows = pg.evaluate("""(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Writer W');
              return g ? [...g.querySelectorAll('tr.dci-row')].map(tr => (tr.querySelector('[data-f=role-text]') || { value: '?' }).value) : null; })()""")
            print('B)', ep, repr(err), arq, rows)
            results.append(ep == [1, 'ep-url'] and 'MBID' in err and arq['flow'] and arq['focus'] == 'arq-q' and arq['popGone'] and arq['sameLine'] and arq['name'] and bool(rows) and all(x == 'performer' for x in rows))
            # C) short in the matrix and at the events
            pg.click('.dci-pools-head .dci-pools-toggle')
            H.settle(pg, 300)
            cells = pg.evaluate("[...document.querySelectorAll('.dci-dm-cell .dci-dm-date > .dci-chip-main')].map(b => [b.textContent.trim(), b.getAttribute('aria-label')])")
            if pg.locator('.dci-pools-c [data-act=dm-apply-fold]').count():
                pg.click('.dci-pools-c [data-act=dm-apply-fold]')
                H.settle(pg, 500)
            evs = pg.evaluate("[...document.querySelectorAll('.dci-em-evname')].map(s => [s.textContent.trim(), s.getAttribute('title') || ''])")
            print('C)', cells[:3], evs[:3], errs)
            results.append(bool(cells) and all(c[0].startswith('🎙️') and c[1].startswith('Performance') for c in cells) and bool(evs) and any(e[0].startswith('🎙️') and e[1].startswith('Performance') for e in evs) and not errs)
            b.close()
            b, pg, errs = start(p, ['S606', 'S607'])
            d1 = pg.evaluate("[document.querySelectorAll('[data-act=pool-oneline]').length, document.querySelectorAll('.dci-pools-kept .dci-pools-col').length]")
            pg.click('[data-act=manual-open]')
            H.settle(pg, 200)
            d2 = pg.evaluate("[!!document.querySelector('[data-el=entry-pop]'), !document.querySelector('[data-el=manual]').classList.contains('dci-manual-folded'), document.activeElement && document.activeElement.dataset.f]")
            print('D)', d1, d2, errs)
            results.append(d1 == [0, 2] and d2 == [False, True, 'manual-artist'] and not errs)
            b.close()
    finally:
        H.RULES_OFF = []
        H.ENTRIES_VIEW = 'legacy'
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_ui3244():
    """Credits Importer 3.244.0 (collected items Z-FOCUS, Z-SIDERAIL, "pools side by side"; rules S612 – S614). Zooid, the browser 1600 px wide.
    A) "Focus" in "More" of the head: everything above the entries hidden (the head, the messages, "＋ Entry" and the pools, "For all rows"), the entries
       and "⤡ Focus · F" at the top right; F brings it back, F again hides it, Esc brings it back; kept for the tab.
    B) "Dates & tracks" folded: ⇥ puts "＋ Entry" and the pools in a column at the right of the entries (remembered); "Dates & tracks" opened
       brings them back above the entries while it is open; ⇤ ends the column.
    C) The pools kept in two lines on a wide line: the class of "side by side" (S613).
    D) S612, S614 off: no "Focus", no ⇥."""
    import zooid
    zooid.setup()
    ST = """(() => { const o = document.querySelector('#dci-overlay'); const vis = (sel) => { const e = o.querySelector(sel); return !!e && getComputedStyle(e).display !== 'none'; };
      const body = o.querySelector('[data-el=body]'); const stick = o.querySelector('[data-el=stick]'); const fr = o.querySelector('[data-el=entries-frame]');
      return { focus: o.classList.contains('dci-focus'), head: vis('.dci-head'), stick: vis('[data-el=stick]'), toolbar: vis('[data-el=toolbar]'), entries: vis('[data-el=entries-frame]'),
        exit: vis('.dci-focus-exit'), rail: body.classList.contains('dci-rail'), railBtn: [...o.querySelectorAll('[data-act=side-rail]')].map(b => b.textContent.trim()),
        beside: !!(stick && fr) && stick.getBoundingClientRect().left > fr.getBoundingClientRect().right - 2, wide: o.querySelector('[data-el=dates]').classList.contains('dci-tray-wide') }; })()"""
    results = []

    def start(p, off=()):
        H.RULES_OFF = list(off)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.set_viewport_size({'width': 1600, 'height': 950})
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 15, 300)
        if pg.evaluate("document.querySelector('.dci-pools-toggle').getAttribute('aria-expanded')") == 'true':
            pg.click('.dci-pools-head .dci-pools-fold')
            H.settle(pg, 300)
        return b, pg, errs
    try:
        with sync_playwright() as p:
            b, pg, errs = start(p)
            a0 = pg.evaluate(ST)
            if pg.locator('#dci-overlay .dci-head [data-act=head-more]').is_visible():  # ("More" unfolded in the tests: no such button)
                pg.click('#dci-overlay .dci-head [data-act=head-more]')
                H.settle(pg, 200)
            pg.click('#dci-overlay .dci-head [data-act=focus-toggle]')
            H.settle(pg, 300)
            a1 = pg.evaluate(ST)
            kept = pg.evaluate("sessionStorage.getItem('dci-focus')")
            pg.keyboard.press('f'); H.settle(pg, 200)
            a2 = pg.evaluate(ST)['focus']
            pg.keyboard.press('f'); H.settle(pg, 200)
            a3 = pg.evaluate(ST)['focus']
            pg.keyboard.press('Escape'); H.settle(pg, 200)
            a4 = pg.evaluate(ST)
            print('A)', a0, '\n  ', a1, kept, a2, a3, a4['focus'], a4['head'])
            results.append(not a0['focus'] and a0['head'] and a1['focus'] and not a1['head'] and not a1['stick'] and not a1['toolbar'] and a1['entries'] and a1['exit'] and kept == '1'
                           and a2 is False and a3 is True and not a4['focus'] and a4['head'])
            # B) the column at the right
            b0 = pg.evaluate(ST)
            pg.click('[data-act=side-rail]'); H.settle(pg, 400)
            b1 = pg.evaluate(ST)
            keep = pg.evaluate("localStorage.getItem('dci-side-rail')")
            pg.click('.dci-pools-head .dci-pools-toggle'); H.settle(pg, 400)
            b2 = pg.evaluate(ST)
            pg.click('.dci-pools-head .dci-pools-fold'); H.settle(pg, 400)
            b3 = pg.evaluate(ST)
            pg.click('[data-act=side-rail]'); H.settle(pg, 400)
            b4 = pg.evaluate(ST)
            print('B)', b0['railBtn'], b1['rail'], b1['beside'], keep, b2['rail'], b3['rail'], b4['rail'], b4['railBtn'])
            results.append(b0['railBtn'] == ['⇥'] and b1['rail'] and b1['beside'] and keep == 'true' and not b2['rail'] and b3['rail'] and not b4['rail'] and b4['railBtn'] == ['⇥'])
            print('C)', b4['wide'], errs)
            results.append(b4['wide'] and not errs)
            b.close()
            b, pg, errs = start(p, ['S612', 'S614'])
            d = pg.evaluate("[document.querySelectorAll('[data-act=focus-toggle]').length, document.querySelectorAll('[data-act=side-rail]').length]")
            pg.keyboard.press('f'); H.settle(pg, 200)
            d.append(pg.evaluate("document.querySelector('#dci-overlay').classList.contains('dci-focus')"))
            print('D)', d, errs)
            results.append(d == [0, 0, False] and not errs)
            b.close()
    finally:
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_ui3245():
    """Credits Importer 3.245.0 (collected items Z-ENTRYMB, Z-SUPPTIP, Z-LEVELCTRL; rules S617 – S619).
    A) "＋ MB": the word not shown, the badge shown; the entries scrolled down (the slim head): still there. S617 off: "＋ Entry", hidden then.
    B) A text added as a source ("Mastered by New Masterer", "Bass: Bass Man"): its chip "✓ added" has a tooltip of its own – what waits in its
       table (New Masterer), the rows it confirmed; after "Take over": "Taken over (1)".
    C) Ctrl + click on the level of Bob Producer's row in the compact view: a second row on the next level, the first stays; again: no third row (said).
       Ctrl + click on "Recording" of a row of the full view: a second row there.
    D) S617 – S619 off: no tooltip at the chip; Ctrl + click is a click."""
    MAIN0 = H.MAIN
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    BTN = """(() => { const b = document.querySelector('[data-act=manual-open]'); if (!b) return null; const vis = (x) => !!x && getComputedStyle(x).display !== 'none' && x.offsetParent !== null;
      return { btn: vis(b), word: vis(b.querySelector('.dci-me-word')), mb: vis(b.querySelector('.dci-me-mb')), shrunk: document.getElementById('dci-overlay').classList.contains('dci-shrunk') }; })()"""
    SCROLL = "(y) => { document.querySelector('#dci-overlay [data-el=body]').scrollTop = y; }"
    ROWS = "(name) => window.__S.rows.filter(r => (window.__S.artists.get(r.artistKey) || {}).name === name).map(r => [r.id, r.level, (r.types || [])[0] || ''])"
    TIP = "(() => { const t = document.getElementById('dci-infotip'); return t && !t.hidden ? t.innerText : ''; })()"
    TEXT = 'Mastered by New Masterer\nBass: Bass Man'
    results = []
    shrink0 = H.HEAD_SHRINK
    H.HEAD_SHRINK = None  # (the slim head as the script has it)

    def start(p, off=()):
        H.RULES_OFF = list(off)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = b.new_context(viewport={'width': 1300, 'height': 640})
        H.install_routes(ctx)
        H.add_mapping(ctx)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 15, 300)
        if pg.evaluate("document.querySelector('.dci-pools-toggle').getAttribute('aria-expanded')") == 'true':
            pg.click('.dci-pools-head .dci-pools-fold')
            H.settle(pg, 300)
        return b, pg, errs

    def supp(pg):
        H.open_supp(pg)
        pg.click('[data-act=supp-text]'); H.settle(pg, 300)
        pg.fill('[data-f=text-src]', TEXT)
        pg.click('[data-act=supp-text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Added source: /.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 300)

    def tip(pg):
        pg.mouse.move(2, 2); H.settle(pg, 150)
        pg.hover('.dci-supp-on'); H.settle(pg, 250)
        return pg.evaluate(TIP)
    try:
        with sync_playwright() as p:
            b, pg, errs = start(p)
            a0 = pg.evaluate(BTN)
            pg.evaluate(SCROLL, 900); H.settle(pg, 500)
            a1 = pg.evaluate(BTN)
            pg.evaluate(SCROLL, 0); H.settle(pg, 300)
            print('A)', a0, a1)
            results.append(a0 == {'btn': True, 'word': False, 'mb': True, 'shrunk': False} and a1['btn'] and a1['mb'] and a1['shrunk'])
            supp(pg)
            t0 = tip(pg)
            pg.click('[data-el=supp] [data-act=supp-apply]'); H.settle(pg, 800)
            t1 = tip(pg)
            print('B)', repr(t0[:300]), '\n  ', repr(t1[:300]))
            results.append(t0.startswith('From pasted text') and 'Waiting in its table (1)' in t0 and 'New Masterer' in t0 and 'Rows of the dashboard it confirmed: 1' in t0
                           and 'Taken over (1)' in t1 and 'New Masterer' in t1 and 'Waiting in its table' not in t1)
            pg.mouse.move(2, 2)
            # C) the compact view
            r0 = pg.evaluate(ROWS, 'Bob Producer')
            pg.locator('#dci-overlay .dci-head [data-act=view-toggle]').evaluate('b => b.click()'); H.settle(pg, 500)
            lv = pg.locator(f'tr[data-row="{r0[0][0]}"] [data-act=level-next]')
            lv.click(modifiers=['Control']); H.settle(pg, 500)
            r1 = pg.evaluate(ROWS, 'Bob Producer')
            pg.locator(f'tr[data-row="{r0[0][0]}"] [data-act=level-next]').click(modifiers=['Control']); H.settle(pg, 500)
            r2 = pg.evaluate(ROWS, 'Bob Producer')
            msg = pg.evaluate("[...document.querySelectorAll('#dci-overlay .dci-msgs')].map(x => x.textContent).join(' ')")
            logl = pg.evaluate("[...document.querySelectorAll('#dci-log li')].map(li => li.textContent).filter(t => /once more on/.test(t))")
            pg.locator('#dci-overlay .dci-head [data-act=view-toggle]').evaluate('b => b.click()'); H.settle(pg, 500)
            # a row of the full view with another level than its own (not Bob Producer's)
            pick = pg.evaluate("""(skip) => { for (const tr of document.querySelectorAll('tr[data-row]')) { if (skip.includes(tr.dataset.row)) continue;
              const b = [...tr.querySelectorAll('[data-act=level]')].find(x => x.getAttribute('aria-pressed') !== 'true' && x.dataset.level !== 'skip' && !x.disabled);
              if (b) return [tr.dataset.row, b.dataset.level]; } return null; }""", [x[0] for x in r2])
            who = pg.evaluate("(id) => { const r = window.__S.rows.find(x => x.id === id); return (window.__S.artists.get(r.artistKey) || {}).name; }", pick[0])
            g0 = pg.evaluate(ROWS, who)
            pg.locator(f'tr[data-row="{pick[0]}"] [data-act=level][data-level={pick[1]}]').click(modifiers=['Control']); H.settle(pg, 500)
            g1 = pg.evaluate(ROWS, who)
            print('C)', r0, r1, r2, 'has this role' in msg, logl, '\n  ', g0, g1, errs)
            results.append(len(r0) == 1 and len(r1) == 2 and r1[0] == r0[0] and r1[1][1] not in (r0[0][1], 'skip') and r2 == r1 and 'has this role' in msg and len(logl) == 1
                           and len(g1) == len(g0) + 1 and any(x[0] not in [y[0] for y in g0] and x[1] == pick[1] for x in g1) and not errs)
            b.close()
            b, pg, errs = start(p, ['S617', 'S618', 'S619'])
            d0 = pg.evaluate(BTN)
            pg.evaluate(SCROLL, 900); H.settle(pg, 500)
            d1 = pg.evaluate(BTN)
            pg.evaluate(SCROLL, 0); H.settle(pg, 300)
            supp(pg)
            dt = pg.evaluate("document.querySelector('.dci-supp-on').tagName")
            pick = pg.evaluate("""() => { for (const tr of document.querySelectorAll('tr[data-row]')) {
              const b = [...tr.querySelectorAll('[data-act=level]')].find(x => x.getAttribute('aria-pressed') !== 'true' && x.dataset.level !== 'skip' && !x.disabled);
              if (b) return [tr.dataset.row, b.dataset.level]; } return null; }""")
            n0 = pg.evaluate("window.__S.rows.length")
            pg.locator(f'tr[data-row="{pick[0]}"] [data-act=level][data-level={pick[1]}]').click(modifiers=['Control']); H.settle(pg, 500)
            g1 = [pg.evaluate("window.__S.rows.length"), pg.evaluate("(id) => window.__S.rows.find(x => x.id === id).level", pick[0])]
            print('D)', d0, d1, dt, pick, n0, g1, errs)
            results.append(d0['word'] and not d0['mb'] and not d1['btn'] and dt == 'SPAN' and g1 == [n0, pick[1]] and not errs)
            b.close()
    finally:
        H.HEAD_SHRINK = shrink0
        H.MAIN = MAIN0
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_mbtip3266():
    """Credits Importer 3.266.0 (collected item Z-MBTIP, rule S617): the tooltip of "＋ MB" shows always.
    A) The own tooltips on, "Help" off: over "＋ MB" its tooltip – "Add an entry of MusicBrainz – its URL or MBID; the role is asked next" –
       (until 3.265.0 only with "Help": its text counted as a help).
    B) S617 off ("＋ Entry"): its tooltip only with "Help", as before."""
    TIP = """(() => { const t = document.getElementById('dci-infotip'); return t && !t.hidden ? t.textContent.replace(/\\s+/g, ' ').trim() : null; })()"""
    BTN = '#dci-overlay [data-act=manual-open]'
    CENTER = "(s) => { const r = document.querySelector(s).getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }"
    results = []
    tip0 = H.TIP_DELAY
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            for off in ([], ['S617']):
                H.TIP_DELAY = '0'
                H.RULES_OFF = off
                ctx = H.new_context(b)
                pg, errs = H.open_mb_edit(ctx, companion=False)
                pg.wait_for_selector('#dci-open', timeout=20000)
                H.open_dashboard(pg)
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
                H.settle(pg, 600)
                pg.mouse.move(3, 3)
                x, y = pg.evaluate(CENTER, BTN)
                pg.mouse.move(x, y)
                H.settle(pg, 500)
                t = pg.evaluate(TIP)
                k = pg.evaluate(f"document.querySelector('{BTN}').dataset.tipKind || ''")
                print('aus' if off else 'an', '| Tooltip:', t, '| Art:', k)
                if not off:
                    results.append(bool(t) and t.startswith('Add an entry of MusicBrainz') and k == 'content' and not errs)
                else:
                    results.append(t is None and k == '' and not errs)
                ctx.close()
    finally:
        H.TIP_DELAY = tip0
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_barico3273():
    """Credits Importer 3.273.0 (collected item D5; rule S717): the questions in the bars with their symbol in a round chip, as in the windows of the
    questions.
    A) "↻ Repeat import": "Repeat the import?" with the symbol ↻ in its chip; "Delete the stored import" (menu "Source"): the bin, red.
    B) S717 off: ↻ as a sign as before, no chips."""
    ICO = """[...document.querySelectorAll('#dci-overlay [data-el=bar-ico]')].map(x => [x.closest('[data-el=repeat]') ? 'repeat' : x.closest('.dci-forget') ? 'forget' : '?',
      x.dataset.ico, x.classList.contains('dci-bar-ico-red'), !!x.querySelector('svg'), getComputedStyle(x).borderRadius])"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        for mode in ('on', 'off'):
            H.RULES_OFF = ['S717'] if mode == 'off' else []
            try:
                ctx = H.new_context(b)
                pg, errs = H.open_mb_edit(ctx, companion=False)
            finally:
                H.RULES_OFF = []
            pg.on('dialog', lambda d: d.dismiss())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            pg.click('[data-el=source] [data-act=repeat-open]')
            pg.wait_for_selector('[data-el=repeat]', timeout=5000)
            r = [pg.evaluate(ICO), pg.evaluate("document.querySelector('[data-el=repeat] .dci-repeat-h').textContent.trim()")]
            pg.click('[data-el=repeat] [data-act=repeat-cancel]')
            H.settle(pg, 200)
            H.src_menu(pg, 'forget-open')
            pg.wait_for_selector('.dci-forget', timeout=5000)
            f = pg.evaluate(ICO)
            print(mode, r, f, errs)
            if mode == 'on':
                results.append(r[0] == [['repeat', 'reset', False, True, '50%']] and f == [['forget', 'trash', True, True, '50%']] and not r[1].startswith('↻') and not errs)
            else:
                results.append(r[0] == [] and r[1].startswith('↻') and f == [] and not errs)
            ctx.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_unfoldall3312():
    """Credits Importer 3.312.0 (collected item F-UNFOLDALL; rule S833): an entry unfolded shows all its lines – "Multi Man – Electric Guitar, Acoustic
    Guitar, Drums, Piano" with one line shown (the setting "lines of an entry": 1): every chip there, no "+ n more" to unfold once more (until
    3.311.0 three hidden behind it); S833 off: as before."""
    CRED = [('Multi Man', 'Electric Guitar, Acoustic Guitar, Drums, Piano', 3071, ''), ('Zoë Quist', 'Bass', 3072, '')]
    for n, _r, i, _t in CRED:
        H.ARTISTS[i] = (H.uid('dddddddd', i - 2990), n)
    orig = H.discogs_release
    view0 = H.ENTRIES_VIEW

    def rel():
        d = orig()
        d['extraartists'] = [{'name': n, 'anv': '', 'role': r, 'tracks': t, 'id': i, 'join': ''} for n, r, i, t in CRED]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.discogs_release = rel
    SEC = "[...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Multi Man')"
    results = []

    def run(p, off=()):
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        ctx.add_init_script("if (/musicbrainz/.test(location.hostname)) { localStorage.setItem('dci-view', JSON.stringify('compact')); localStorage.setItem('dci-em-show', '1'); }")
        H.RULES_OFF = list(off)
        try:
            pg, errs = H.open_mb_edit(ctx, companion=False)
        finally:
            H.RULES_OFF = []
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        out = pg.evaluate(f"(() => {{ const g = {SEC}; return g ? [[...g.querySelectorAll('.dci-em-chipname')].map(x => x.textContent.trim()), g.querySelectorAll('.dci-em-more').length] : null; }})()")
        b.close()
        return out, errs
    try:
        H.ENTRIES_VIEW = 'matrix'
        with sync_playwright() as p:
            a, errs = run(p)
            z, _ = run(p, off=['S833'])
        print('  an:', a, errs, '| aus:', z)
        results = [bool(a) and len(a[0]) >= 4 and a[1] == 0 and not errs, bool(z) and z[1] >= 1 and len(z[0]) < len(a[0])]
    finally:
        H.discogs_release = orig
        H.ENTRIES_VIEW = view0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_levelkey3329():
    """Credits Importer 3.329.0 (rule S927; S619): Ctrl/⌘ + Enter on a level does what Ctrl/⌘ + click does.
    A) The focus on another level of a row of the full view, Ctrl + Enter: a second row there, the first stays.
    B) The tooltip of a level names both ("Ctrl/⌘ + click or Ctrl/⌘ + Enter: a second row on “Release”").
    C) Enter alone: the level switched (no copy). S927 off: Ctrl + Enter switches the level as Enter does (no copy)."""
    MAIN0 = H.MAIN
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    ROWS = "(name) => window.__S.rows.filter(r => (window.__S.artists.get(r.artistKey) || {}).name === name).map(r => [r.id, r.level])"
    PICK = """(skip) => { for (const tr of document.querySelectorAll('tr[data-row]')) { if (skip.includes(tr.dataset.row)) continue;
      const b = [...tr.querySelectorAll('[data-act=level]')].find(x => x.getAttribute('aria-pressed') !== 'true' && x.dataset.level !== 'skip' && !x.disabled);
      if (b) return [tr.dataset.row, b.dataset.level, b.title]; } return null; }"""
    WHO = "(id) => { const r = window.__S.rows.find(x => x.id === id); return (window.__S.artists.get(r.artistKey) || {}).name; }"
    results = []

    def run(p, mods, off=()):
        H.RULES_OFF = list(off)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.wait_still(pg, "document.body.innerHTML", 15, 300)
        pick = pg.evaluate(PICK, [])
        who = pg.evaluate(WHO, pick[0])
        g0 = pg.evaluate(ROWS, who)
        pg.locator(f'tr[data-row="{pick[0]}"] [data-act=level][data-level={pick[1]}]').focus()
        pg.keyboard.press(f'{mods}+Enter' if mods else 'Enter')
        H.settle(pg, 600)
        g1 = pg.evaluate(ROWS, who)
        b.close()
        return pick, g0, g1, errs
    try:
        with sync_playwright() as p:
            pick, g0, g1, errs = run(p, 'Control')
            print('A)', pick[:2], g0, g1)
            results.append(len(g1) == len(g0) + 1 and any(x[0] == pick[0] for x in g1) and any(x[0] not in [y[0] for y in g0] and x[1] == pick[1] for x in g1) and not errs)
            print('B)', pick[2])
            results.append('Ctrl/⌘ + click or Ctrl/⌘ + Enter: a second row on “' in pick[2])
            pick2, h0, h1, errs2 = run(p, '')
            pick3, k0, k1, errs3 = run(p, 'Control', off=['S927'])
            print('C)', h0, h1, '| aus:', k0, k1)
            results.append(len(h1) == len(h0) and [x for x in h1 if x[0] == pick2[0]][0][1] == pick2[1] and len(k1) == len(k0) and not errs2 and not errs3)
    finally:
        H.MAIN = MAIN0
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_namesroles3336():
    """Credits Importer 3.336.0 (collected items F-INITIALSCAPS, F-ENGTASKS, F-LANGNOCREDIT, F-NOCREDITSHOWN, decided 2026-12-15; rules S941 – S944;
    S060, S063, S018, S318) – Discogs credits (own test data; liner notes as on MusicBrainz: no field for a role credit):
    A) Credited as initials in capitals stay as written: "BSC" (Beatrix Schlepp-Conway), "GS" (Greta Sholl), "SOC" (Sean O'Carroll), "P.D.L." (Paula
       de Lima), "AJ" (Alan Jarvis); "LAKE" (Olaf Lake) is written "Lake" as before (until 3.335.0 "Soc", "Aj").
    B) "Engineer [Recording & Mixing Engineer]" (Jon Vandenberg) and "Engineer [Recording Engineer, Mixing Engineer]" (Bo Lund): a row of recording and
       one of mix each, no role credit (until 3.335.0 one engineer credited "recording & mixing engineer"); "Engineer [Assistant]" (Di Hart) one row.
    C) "Liner Notes [English]", "Vocals [German]" (Ann Field): no role credit; "Guitar [Spanish]" (Cy Moor) keeps "spanish" (an instrument).
    D) "Liner Notes [Interview]" (Ed Ross): its chip (entries as a matrix, compact) and its short line (legacy, compact) show no role credit –
       MusicBrainz's liner notes take none (until 3.335.0 “interview”); the row keeps the detail of the source; "Guitar [Spanish]" shows “spanish”.
    E) S941 – S944 off: as until 3.335.0."""
    orig = H.discogs_release
    ex = lambda name, role, i, anv='': {'name': name, 'anv': anv, 'role': role, 'tracks': '', 'id': i, 'join': ''}  # noqa: E731
    attrs0 = dict(H.LTS[24].get('attributes') or {})
    H.LTS[24]['attributes'] = {'1': {'min': 0, 'max': None}}  # liner notes as on MusicBrainz: "additional", no task
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}

    def rel():
        d = orig()
        d['extraartists'] = [ex('Beatrix Schlepp-Conway', 'Liner Notes [English]', 3361, 'BSC'), ex('Greta Sholl', 'Liner Notes [English]', 3362, 'GS'),
                             ex("Sean O'Carroll", 'Liner Notes [English]', 3363, 'SOC'), ex('Paula de Lima', 'Liner Notes [English]', 3364, 'P.D.L.'),
                             ex('Alan Jarvis', 'Photography By', 3365, 'AJ'), ex('Olaf Lake', 'Saxophone', 3366, 'LAKE'),
                             ex('Jon Vandenberg', 'Engineer [Recording & Mixing Engineer]', 3367), ex('Bo Lund', 'Engineer [Recording Engineer, Mixing Engineer]', 3368),
                             ex('Di Hart', 'Engineer [Assistant]', 3369), ex('Ann Field', 'Vocals [German]', 3370), ex('Cy Moor', 'Guitar [Spanish]', 3371),
                             ex('Ed Ross', 'Liner Notes [Interview]', 3372)]
        return d
    ROWS = """(() => { const S = window.__S; return S.rows.filter(r => !r.company && r.level !== 'skip').map(r => [(S.artists.get(r.artistKey) || {}).name, r.raw,
      (r.types || []).join('/'), r.roleCredit || '', r.credit || '']); })()"""
    CHIP = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(s => [...s.querySelectorAll('.dci-gname strong')].some(st => [st.dataset.name,
      st.textContent.trim()].includes(name))); return g ? [...g.querySelectorAll('.dci-em-chipname em, .dci-cl-credit')].map(e => e.textContent.trim()) : null; }"""

    def run(p, off=(), entries='matrix', view='full'):
        main0, ev0 = H.MAIN, H.ENTRIES_VIEW
        H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
        H.RULES_OFF = list(off)
        H.ENTRIES_VIEW = entries
        try:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False, view=view)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            out = {'rows': pg.evaluate(ROWS), 'chip': pg.evaluate(CHIP, 'Ed Ross'), 'chipCy': pg.evaluate(CHIP, 'Cy Moor'), 'errs': errs}
            b.close()
            return out
        finally:
            H.RULES_OFF = []
            H.MAIN, H.ENTRIES_VIEW = main0, ev0
    results = []
    H.discogs_release = rel
    try:
        with sync_playwright() as p:
            on = run(p, view='compact')
            onc = run(p, entries='legacy', view='compact')
            off = run(p, ('S941', 'S942', 'S943', 'S944'), view='compact')
            offc = run(p, ('S941', 'S942', 'S943', 'S944'), entries='legacy', view='compact')
    finally:
        H.discogs_release = orig
        H.LTS[24]['attributes'] = attrs0
        H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    by = lambda o, n: [r for r in o['rows'] if r[0] == n]  # noqa: E731
    credit = lambda o, n: sorted({r[4] for r in by(o, n)})  # noqa: E731
    a = {n: credit(on, n) for n in ('Beatrix Schlepp-Conway', 'Greta Sholl', "Sean O'Carroll", 'Paula de Lima', 'Alan Jarvis', 'Olaf Lake')}
    print('A)', a)
    results.append(a == {'Beatrix Schlepp-Conway': ['BSC'], 'Greta Sholl': ['GS'], "Sean O'Carroll": ['SOC'], 'Paula de Lima': ['P.D.L.'], 'Alan Jarvis': ['AJ'],
                         'Olaf Lake': ['Lake']})
    jv, bl, dh = by(on, 'Jon Vandenberg'), by(on, 'Bo Lund'), by(on, 'Di Hart')
    print('B)', jv, '|', bl, '|', dh)
    kinds = lambda rows: sorted('mix' if 'mix' in r[2].split('/') else 'recording' if 'recording' in r[2].split('/') else r[2] for r in rows)  # noqa: E731
    results.append(kinds(jv) == ['mix', 'recording'] and kinds(bl) == ['mix', 'recording'] and all(not r[3] for r in jv + bl) and len(dh) == 1)
    ln = [r for r in on['rows'] if 'Liner Notes [English]' in r[1]]
    af, cm = by(on, 'Ann Field'), by(on, 'Cy Moor')
    print('C)', [(r[0], r[3]) for r in ln], af, cm)
    results.append(len(ln) == 4 and all(not r[3] for r in ln) and len(af) == 1 and not af[0][3] and len(cm) == 1 and 'spanish' in cm[0][3].lower())
    er = by(on, 'Ed Ross')
    print('D)', er, 'Chip:', on['chip'], on['chipCy'], '| Kurzzeile:', onc['chip'], onc['chipCy'])
    results.append(len(er) == 1 and er[0][3].lower() == 'interview' and on['chip'] is not None and not any('interview' in t.lower() for t in on['chip'])
                   and any('spanish' in t.lower() for t in (on['chipCy'] or [])) and onc['chip'] is not None and not any('interview' in t.lower() for t in onc['chip'])
                   and any('spanish' in t.lower() for t in (onc['chipCy'] or [])))
    e = {'soc': credit(off, "Sean O'Carroll"), 'aj': credit(off, 'Alan Jarvis'), 'jv': [(r[2], r[3]) for r in by(off, 'Jon Vandenberg')],
         'ln': sorted({r[3].lower() for r in off['rows'] if 'Liner Notes [English]' in r[1]}), 'chip': off['chip'], 'cl': offc['chip']}
    print('E) aus:', e)
    results.append(e['soc'] == ['Soc'] and e['aj'] == ['Aj'] and len(e['jv']) == 1 and 'recording & mixing engineer' in e['jv'][0][1].lower()
                   and e['ln'] == ['english'] and any('interview' in t.lower() for t in (e['chip'] or [])) and any('interview' in t.lower() for t in (e['cl'] or [])))
    errs = [x['errs'] for x in (on, onc, off, offc)]
    print('Fehler:', errs)
    results.append(not any(errs))
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


run_cases(globals())
