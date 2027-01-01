"""Settings: tabs, the menu, the symbols of the head pressed (until 3.36.4: the bridge to ⚙), settings without an import, reset, the update notice (Credits Importer 3.31.1: the tests of this topic as cases, collected item 103).

Cases: settabs, settings, pressed (until 3.36.4: bridge), ui305, reset, notice, cache (3.36.0), cache2 (3.36.1), logdiag (3.36.2), stats (3.38.0), statsmore (3.38.1), statsdev (3.38.2), statsbutton (3.39.3), statswhere (3.40.14) – each the former smoke/t_<case>.py, unchanged; statsgenres (3.42.6); versions (3.51.0), [3.75.0] profiles, [3.76.0] statio; `python3 t_ui_settings.py <case> …` runs only those."""
import json
import re
import time
import harness as H  # noqa: F401 – used by the cases
from caserun import run_cases, sync_playwright  # noqa: F401 – the shared browser


def case_settabs():
    """Credits Importer 3.25.0: the settings as tabs (collected items 42, 41, 40).
    A) "⚙ Settings" folds the settings out and in (only the gear: no "Close" inside); eight tabs, "General" chosen ([3.29.2] nine: "Appearance" after "General").
    B) Keys: ↓ the next tab ("Appearance"; chosen, focused), End the last, Home the first.
    C) The tab is remembered (here "Texts", with "Show the web links …" and a button to "Mapping rules"); after reloading
       the settings open on it.
    D) The ⓘ in the head opens the settings at "ⓘ Connections": a table of the connections ([3.32.10] twelve, [3.34.6] sixteen) (Harmony with its home page,
       kind, what the script does, permissions, since).
    E) "↺ Reset all settings …" below the tabs shows the question in the settings (no tab chosen); "Cancel" goes back to
       the tab. The head has no "↺ Defaults" any more.
    F) A narrow dashboard: the tabs stand in a row above the content.
    G) [3.27.2] A click on the heading "Settings" (a tooltip, no link look) folds them in; the focus goes to ⚙ (item 57)."""
    SET = "document.querySelector('[data-el=settings]')"
    TABS = f"[...{SET}.querySelectorAll('.dci-set-tab')].map(b => [b.dataset.topic, b.getAttribute('aria-selected'), document.activeElement === b])"
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        # A)
        gear = '.dci-head [data-act=settings-open]'
        pg.click(gear)
        H.settle(pg, 300)
        t1 = pg.evaluate(TABS)
        a = [pg.evaluate(f"!{SET}.hidden"), pg.evaluate(f"{SET}.querySelectorAll('[data-act=settings-open]').length"), pg.locator(gear).get_attribute('aria-expanded')]
        pg.click(gear)
        H.settle(pg, 200)
        a.append(pg.evaluate(f"{SET}.hidden"))
        print('A) Tabs:', [(t, s) for t, s, _ in t1], '| offen, Schließen innen, aria, wieder zu:', a)
        # ([Z-CONN2] 3.108.0) "ⓘ MusicBrainz" after "ⓘ Connections"; ([Z-SETTABS2] 3.137.0) "Beta" last, "Developer" only in developer mode
        results.append([t for t, _, _ in t1] == ['general', 'profiles', 'appearance', 'sources', 'texts', 'discogs', 'works', 'staging', 'dates', 'cache', 'connections', 'musicbrainz', 'beta']
                       and [t for t, s, _ in t1 if s == 'true'] == ['general'] and a == [True, 0, 'true', True])
        # B) keys
        pg.click(gear)
        H.settle(pg, 200)
        pg.focus('[data-el=settings] .dci-set-tab[data-topic=general]')
        pg.keyboard.press('ArrowDown')
        H.settle(pg, 150)
        k1 = [(t, f) for t, s, f in pg.evaluate(TABS) if s == 'true']
        pg.keyboard.press('End')
        H.settle(pg, 150)
        k2 = [(t, f) for t, s, f in pg.evaluate(TABS) if s == 'true']
        pg.keyboard.press('Home')
        H.settle(pg, 150)
        k3 = [(t, f) for t, s, f in pg.evaluate(TABS) if s == 'true']
        print('B) ↓:', k1, '| Ende:', k2, '| Pos1:', k3)
        results.append(k1 == [('profiles', True)] and  # ([Z-QSP] 3.75.0) Profiles after General
                       k2 == [('beta', True)] and k3 == [('general', True)])  # ([F-ANNOCLEAN] 3.343.0, S966: Beta has a setting again)  # ([Z-SETTABS2] 3.137.0) the last that can be chosen ([Z-QUICKFILL] 3.150.0: Beta again; [Z-QFBETA] 3.156.0: greyed again)
        # C) remembered
        pg.click('[data-el=settings] .dci-set-tab[data-topic=texts]')
        H.settle(pg, 200)
        c1 = [pg.evaluate("localStorage.getItem('dci-settings-tab')"), pg.evaluate(f"!!{SET}.querySelector('.dci-set-pane [data-set=weblinks-show]')"),
              pg.evaluate(f"!!{SET}.querySelector('.dci-set-pane [data-act=rules]')")]
        pg.reload()
        pg.add_script_tag(content=H.MAIN)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        pg.click(gear)
        H.settle(pg, 300)
        c2 = [t for t, s, _ in pg.evaluate(TABS) if s == 'true']
        print('C) gespeichert, Links-Einstellung, Regeln-Knopf:', c1, '| nach Neuladen gewählt:', c2)
        results.append(c1 == ['"texts"', True, True] and c2 == ['texts'])
        pg.click(gear)
        # D) the connections ([3.36.5] the ⓘ in the head is gone, collected item 147c: ⚙ → ⓘ Connections)
        H.open_settings(pg, 'connections')
        H.settle(pg, 300)
        d1 = pg.evaluate(f"""(() => {{ const rows = [...{SET}.querySelectorAll('.dci-conn tbody tr[data-conn]')];
      const h = rows.find(r => r.dataset.conn === 'X005');
      return [rows.length, h ? [...h.cells].map(c => c.textContent.trim().slice(0, 40)) : null, h ? h.querySelector('a').href : '',
        [...{SET}.querySelectorAll('.dci-set-tab')].filter(b => b.getAttribute('aria-selected') === 'true').map(b => b.dataset.topic)]; }})()""")
        print('D) Verbindungen:', d1)
        # (3.41.13: X017 YouTube; 3.127.0: X018 the icons; 3.149.0: X019 Wikipedia, X020 Wikidata)
        results.append(d1[0] == 20 and d1[1][0] == 'Harmony' and d1[1][1] == 'Tool' and d1[1][2].startswith('Adds “Edit relationships with Credits')
                       and d1[1][3].startswith('@match harmony.pulsewidth.org.uk') and d1[1][4] == '3.19.1' and d1[2] == 'https://harmony.pulsewidth.org.uk/'
                       and d1[3] == ['connections'])
        # E) reset all, in the settings
        pg.click('[data-el=settings] .dci-set-tab[data-topic=works]')
        pg.click('[data-el=settings] [data-act=reset-open]')
        H.settle(pg, 200)
        e1 = [pg.evaluate(f"!!{SET}.querySelector('.dci-set-pane [data-el=reset] [data-act=reset-do]')"),
              [t for t, s, _ in pg.evaluate(TABS) if s == 'true'], pg.evaluate("document.activeElement.dataset.act")]
        pg.click('[data-el=settings] [data-act=reset-cancel]')
        H.settle(pg, 200)
        e2 = [pg.evaluate(f"!!{SET}.querySelector('[data-el=reset]')"), [t for t, s, _ in pg.evaluate(TABS) if s == 'true'],
              pg.evaluate("document.querySelectorAll('.dci-head [data-act=reset-open]').length")]
        print('E) Frage in den Einstellungen, gewählt, Fokus:', e1, '| nach Abbrechen:', e2)
        results.append(e1 == [True, [], 'reset-cancel'] and e2 == [False, ['works'], 0])
        # F) narrow
        tops = f"[...{SET}.querySelectorAll('.dci-set-tab')].slice(0, 2).map(b => Math.round(b.getBoundingClientRect().top))"
        wide = pg.evaluate(tops)
        pg.evaluate("(() => { const p = document.querySelector('#dci-overlay .dci-panel'); p.style.width = '470px'; })()")
        H.settle(pg, 400)
        narrow = pg.evaluate(tops)
        print('F) breit (oben):', wide, '| schmal:', narrow)
        results.append(wide[0] != wide[1] and narrow[0] == narrow[1])
        # G) [3.27.2] the heading "Settings" folds them in (item 57)
        if pg.evaluate(f"{SET}.hidden"):
            pg.click(gear)
            H.settle(pg, 200)
        title = pg.locator('[data-el=settings] .dci-set-title')
        g1 = [title.inner_text(), title.get_attribute('title'), pg.evaluate("getComputedStyle(document.querySelector('[data-el=settings] .dci-set-title')).textDecorationLine")]
        title.click()
        H.settle(pg, 200)
        g2 = [pg.evaluate(f"{SET}.hidden"), pg.locator(gear).get_attribute('aria-expanded'), pg.evaluate("document.activeElement.dataset.act")]
        print('G) Überschrift:', g1, '| danach zu, aria, Fokus:', g2)
        results.append(g1 == ['Settings', 'Fold the settings in (as ⚙ does)', 'none'] and g2 == [True, 'false', 'settings-open'])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_compsettings3201():
    """Credits Importer 3.201.0 (collected items Z-COMPSETTINGS, Z-INSTSWORD).
    A) No companion seen in this browser: ⚙ → "Source pages" shows only the line "The Script Companion has not been seen …" with the
       link to install it – none of its switches.
    B) The companion reports itself: its switches; "Artwork" among them (the import from Discogs or not), with the hint "Only on Discogs".
    C) The button of an entry with two instruments without tracks: "⑃ on the release level + instrument family on the tracks", its tooltip
       with the example."""
    orig = H.discogs_release
    H.ENTRIES_VIEW = 'legacy'

    def rel():
        d = orig()
        d['extraartists'] = [{'name': 'Jane Roe', 'anv': '', 'role': 'Guitar, Bass', 'tracks': '', 'id': 3301, 'join': ''}]
        d['companies'] = []
        for t in d['tracklist']:
            t['extraartists'] = []
        return d
    H.ARTISTS[3301] = (H.uid('dddddddd', 3301), 'Jane Roe')
    H.discogs_release = rel
    PANE = """(() => { const t = document.querySelector('[data-el=settings] .dci-set-pane'); const n = t.querySelector('[data-el=comp-none]'); const a = t.querySelector('[data-dg-artwork]');
      return [n ? n.textContent.trim().slice(0, 50) : '', n && n.querySelector('a') ? n.querySelector('a').href.split('/').pop() : '', t.querySelectorAll('[data-dg-status], [data-dg-hover], [data-click-toggle]').length,
        !!a, a ? a.closest('.dci-set-row').textContent.includes('Only on Discogs') : false]; })()"""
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
            # ([Z-ENTRYHEADLOOK2] 3.295.0, S762) the switch is drawn once the question of the instruments is answered
            pg.evaluate("""(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Jane Roe');
              const no = g && g.querySelector('.dci-insts-sugg [data-act=insts-no]'); if (no) no.click(); })()""")
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            btn = pg.evaluate("""(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Jane Roe');
              const b = g && g.querySelector('.dci-insts-seg [data-act=insts-set][data-insts=release]'); return b ? [b.textContent.trim(), b.title] : null; })()""")
            H.open_settings(pg, 'discogs')
            a = pg.evaluate(PANE)
            print('A)', a)
            results.append(a[0].startswith('The Script Companion has not been seen') and a[1] == 'mb-vibecode-credits-importer-companion.user.js' and a[2] == 0 and not a[3])
            pg.evaluate("localStorage.setItem('dci-companion-seen', JSON.stringify({ version: '1.23.0', at: Date.now() }))")
            pg.click('[data-el=settings] .dci-set-tab[data-topic=general]'); H.settle(pg, 150)
            pg.click('[data-el=settings] .dci-set-tab[data-topic=discogs]'); H.settle(pg, 150)
            bb = pg.evaluate(PANE)
            print('B)', bb)
            results.append(bb[0] == '' and bb[2] >= 3 and bb[3] and bb[4])
            print('C)', btn, '| Fehler:', errs)
            results.append(bool(btn) and btn[0] == '⑃ on the release level + instrument family on the tracks' and 'string instruments on the tracks' in btn[1] and not errs)
            b.close()
    finally:
        H.discogs_release = orig
        H.ENTRIES_VIEW = 'legacy'
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_settings():
    """Import 3.16.0: the menu "Settings" and the stored works of the artists.
    A) "⚙ Settings" in the head opens the menu: [3.25.0] eight tabs, "General" chosen; "Works" shows its defaults (on, 4000 with "= 40 requests,
       about 44 s per artist", 10 seconds, 900 entries, 7 days).
    B) Shared switches: "apply automatically" ticked in the menu ticks the switch below the date matrix (and is stored);
       "add role credits" ticked in the footer shows ticked in the menu.
    C) A value: 2,000 per artist is stored (with the new cost), 2,050 becomes 2,100 (steps of 100); a topic's "↺" asks and
       sets the topic back (the stored keys go).
    D) The works read are kept beyond reloading the page: loaded again, the release artist is not asked again ("from the
       store", the work is offered again); the menu says "7 artists stored" (release artist, writers, musicians); "Clear the
       stored works" asks and empties it –
       loaded again, the artist is asked again.
    E) Switched off ("Compare …" unticked, stored): after loading again nothing is asked, no hit is offered.
    F) A button of the Discogs view in the menu ("Track highlight") switches the same setting as the one in the head."""
    TB = H.uid('dddddddd', 60)
    W4 = H.uid('cccccccc', 94)
    H.RELEASE_AC[:] = [(TB, 'Test Band', 'Test Band', '')]
    H.ARTIST_WORKS.update({TB: [{'id': W4, 'title': H.TITLES[3], 'type': 'Song', 'aliases': []}]})
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    SET = "document.querySelector('[data-el=settings]')"
    results = []


    def open_set(pg, topic=None):
        """[3.25.0] the settings open, the tab of a topic chosen (one at a time)."""
        if pg.evaluate(f"{SET}.hidden"):
            pg.locator('.dci-head [data-act=settings-open]').evaluate('b => b.click()'); H.settle(pg, 300)
        if topic and pg.locator(f'[data-act=settings-topic][data-topic={topic}]').get_attribute('aria-selected') != 'true':
            pg.locator(f'[data-act=settings-topic][data-topic={topic}]').evaluate('b => b.click()'); H.settle(pg, 200)


    def load(pg, wait_compare=True):
        """Loads the page again (the log of the release is kept: the lines of this load are the ones after those before)."""
        word = 'Works of the artists compared' if wait_compare else 'Checks complete'
        n = len([x for x in pg.evaluate(LOGS) if word in x])
        pg.reload(); pg.add_script_tag(content=H.MAIN)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, f"{LOGS}.filter(x => x.includes('{word}')).length > {n}", 90)
        H.settle(pg, 500)


    def offered(pg):
        return pg.evaluate("[...document.querySelectorAll('tr[data-work=\"3\"] .dci-same [data-act=work-pick]')].map(b => b.dataset.gid)")


    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        # ([Z-COMPSETTINGS] 3.201.0) the companion seen before: its switches in ⚙ → Source pages
        pg.evaluate("localStorage.setItem('dci-companion-seen', JSON.stringify({ version: '1.23.0', at: Date.now() }))")
        DIALOGS = []
        pg.on('dialog', lambda d: (DIALOGS.append(d.message), d.accept()))
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, f"{LOGS}.some(x => /Works of the artists compared/.test(x))", 90)
        H.settle(pg, 300)
        # A) the menu
        open_set(pg)
        topics = pg.evaluate(f"[...{SET}.querySelectorAll('[data-act=settings-topic]')].map(b => [b.dataset.topic, b.getAttribute('aria-selected')])")
        open_set(pg, 'works')
        vals = pg.evaluate(f"""(() => {{ const s = {SET}; const v = (k) => s.querySelector('[data-set=' + k + ']');
      return [v('aw-on').checked, v('awMax').value, v('awSlowSec').value, v('awSlowN').value, v('awDays').value, s.querySelector('[data-el=aw-cost]').textContent]; }})()""")
        print('A) Themen:', topics, '| Werke:', vals)
        results.append([t for t, _ in topics] == ['general', 'profiles', 'appearance', 'sources', 'texts', 'discogs', 'works', 'staging', 'dates', 'cache', 'connections', 'musicbrainz', 'beta']
                       and [t for t, e in topics if e == 'true'] == ['general']
                       and vals == [True, '4000', '10', '900', '7', '= 40 requests, about 44 s per artist'])
        # B) shared switches
        open_set(pg, 'dates')
        pg.locator('[data-el=settings] [data-f=dm-auto]').check(); H.settle(pg, 400)
        below = pg.evaluate("[...document.querySelectorAll('[data-f=dm-auto]')].filter(x => !x.closest('[data-el=settings]')).map(x => x.checked)")
        stored = pg.evaluate("localStorage.getItem('dci-dm-auto')")
        open_set(pg, 'staging')
        pg.locator('footer [data-f=fill-credits]').evaluate('x => x.click()'); H.settle(pg, 400)
        menu_fill = pg.evaluate(f"{SET}.querySelector('[data-f=fill-credits]').checked")
        print('B) „automatisch anwenden“ unter der Matrix:', below, '| gespeichert:', stored, '| „Rollen-Credits“ im Menü nach Klick unten:', menu_fill)
        results.append(below == [True] and stored == 'true' and menu_fill is True)
        # C) a value, steps, a topic's reset
        open_set(pg, 'works')
        f = pg.locator('[data-el=settings] [data-set=awMax]')
        f.fill('2000'); f.press('Enter'); H.settle(pg, 300)
        v1 = [pg.evaluate("localStorage.getItem('dci-aw-max')"), pg.evaluate(f"{SET}.querySelector('[data-el=aw-cost]').textContent")]
        f = pg.locator('[data-el=settings] [data-set=awMax]')
        f.fill('2050'); f.press('Enter'); H.settle(pg, 300)
        v2 = pg.evaluate("localStorage.getItem('dci-aw-max')")
        DIALOGS.clear()
        pg.locator('[data-el=settings] [data-act=settings-reset][data-topic=works]').evaluate('b => b.click()'); H.settle(pg, 400)
        v3 = [pg.evaluate("localStorage.getItem('dci-aw-max')"), pg.evaluate(f"{SET}.querySelector('[data-set=awMax]').value")]
        asked = list(DIALOGS)
        print('C) 2000:', v1, '| 2050 →', v2, '| ↺ Werke:', asked, v3)
        results.append(v1 == ['2000', '= 20 requests, about 22 s per artist'] and v2 == '2100' and asked and '“Works”' in asked[0] and v3 == [None, '4000'])
        # D) kept beyond reloading
        n0 = len([1 for k, a, _ in H.BROWSES if a == TB])
        load(pg)
        n1 = len([1 for k, a, _ in H.BROWSES if a == TB])
        stored_log = [x for x in pg.evaluate(LOGS) if 'Test Band' in x and 'from the store' in x]
        hit = offered(pg)
        open_set(pg, 'works')
        H.settle(pg, 500)
        count = pg.evaluate(f"({SET}.querySelector('[data-act=aw-clear]').parentElement.textContent || '').replace(/\\s+/g, ' ').trim()")
        DIALOGS.clear()
        pg.locator('[data-el=settings] [data-act=aw-clear]').evaluate('b => b.click()'); H.settle(pg, 600)
        asked = list(DIALOGS)
        cleared = [x for x in pg.evaluate(LOGS) if 'Stored works cleared' in x]
        load(pg)
        n2 = len([1 for k, a, _ in H.BROWSES if a == TB])
        print('D) Anfragen an Test Band:', n0, '→ nach Neuladen', n1, '→ nach Leeren und Neuladen', n2, '|', stored_log, '| Treffer:', hit == [W4])
        print('   Menü:', count, '| Frage:', asked, '|', cleared)
        results.append(n0 == 1 and n1 == 1 and n2 == 2 and len(stored_log) == 1  # ((3.247.0, S621) one request: the works, no recordings)
                       and 'Test Band: 1 work from the store' in stored_log[0]
                       and hit == [W4] and '7 artists stored' in count and asked and 'of 7 artists' in asked[0] and cleared == ['Stored works cleared (7 artists)'])
        # E) switched off
        open_set(pg, 'works')
        pg.locator('[data-el=settings] [data-set=aw-on]').uncheck(); H.settle(pg, 300)
        off_stored = pg.evaluate("localStorage.getItem('dci-aw-on')")
        nb = len(H.BROWSES)
        load(pg, wait_compare=False)
        H.settle(pg, 2500)
        print('E) aus – gespeichert:', off_stored, '| neue Anfragen:', len(H.BROWSES) - nb, '| Treffer Track 4:', offered(pg))
        results.append(off_stored == 'false' and len(H.BROWSES) == nb and offered(pg) == [])
        # F) a button of the Discogs view in the menu
        open_set(pg, 'discogs')
        before = pg.evaluate("localStorage.getItem('dci-dg-hover')")
        pg.locator('[data-el=settings] [data-dg-hover]').evaluate('b => b.click()'); H.settle(pg, 400)
        # ([Z-SETTABS2] 3.137.0) a switch in the menu (a checkbox)
        after = [pg.evaluate("localStorage.getItem('dci-dg-hover')"), pg.evaluate("[...document.querySelectorAll('[data-el=settings] [data-dg-hover]')].map(b => String(b.checked))")]
        print('F) Track-Hervorhebung:', before, '→', after)
        results.append(after[0] == 'false' and after[1] and all(x == 'false' for x in after[1]))
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_pressed():
    """Credits Importer 3.36.5 (until 3.36.4 the case "bridge", 3.30.4): the symbols of the head show what is open, without a bridge
    (collected items 147, 149).
    A) ⚙ Settings open: ⚙ pressed (tinted), no bridge (until 3.36.4: a strip from the symbol to the box of the settings).
    B) Every tab: the tab joins the side of the content and reaches into its frame – at 100 % and at 90 % text size; [3.34.3]
       the content as high as it can be: at the top of the tabs, or (too short for that) just low enough that the tab joins it
       with a little side below it; its upper left corner square only where the tab joins at the top.
    C) "Mapping rules" in the dashboard: their symbol pressed, no bridge; ⚙ not pressed.
    D) The log: its symbol pressed while it is shown, not when hidden; ⌨ pressed while the shortcuts are open; A−, A+, ⤢ and ✕
       never.
    E) Both closed: nothing pressed.
    F) Switches show their choice: "Entries: Matrix | Legacy" in the settings and "by event | by role" at an entry – the chosen
       button filled purple with white text, the other white."""
    BR = """(act) => { const btn = document.querySelector('.dci-head [data-act=' + act + ']'); const box = act === 'rules' ? document.querySelector('[data-el=rules-dock]') : document.querySelector('[data-el=settings]');
  return { expanded: btn.getAttribute('aria-expanded'), bg: getComputedStyle(btn).backgroundColor, after: getComputedStyle(btn, '::after').content,
    before: box ? getComputedStyle(box, '::before').content : 'none', bridgeClass: btn.className.includes('bridge') || (!!box && box.className.includes('bridge')) }; }"""
    TABS = """(() => { const el = document.querySelector('[data-el=settings]'); const paneEl = el.querySelector('.dci-set-pane'); const pane = paneEl.getBoundingClientRect();
  const sel = el.querySelector('.dci-set-tab[aria-selected=true]').getBoundingClientRect(); const first = el.querySelector('.dci-set-tab').getBoundingClientRect();
  return { above: Math.round((pane.top - sel.top) * 10) / 10, below: Math.round((pane.bottom - sel.bottom) * 10) / 10, into: Math.round(sel.right - pane.left),
    margin: parseFloat(paneEl.style.marginTop) || 0, atTabsTop: Math.abs(pane.top - first.top) <= 1, joinedTop: paneEl.classList.contains('dci-set-joined-top'),
    corner: getComputedStyle(paneEl).borderTopLeftRadius }; })()"""
    HEAD = """(() => [...document.querySelectorAll('.dci-head .dci-headbtn')].map(b => [b.dataset.act || b.textContent.trim(), b.getAttribute('aria-pressed') || b.getAttribute('aria-expanded') || '',
  getComputedStyle(b).backgroundColor]))()"""
    SEG = """(sel) => [...document.querySelectorAll(sel)].slice(0, 2).map(b => [b.textContent.trim(), b.getAttribute('aria-pressed'), getComputedStyle(b).backgroundColor, getComputedStyle(b).color])"""
    TINT, WHITE, PURPLE = 'rgb(236, 235, 246)', 'rgb(255, 255, 255)', 'rgb(115, 109, 171)'
    def tab_ok(t):
        # the tab within the side of the content, a little side below it; as high as can be; the corner square only at a join at the top
        return (t['above'] <= 1 and t['below'] >= 4.5 and 0 <= t['into'] <= 3 and (t['atTabsTop'] or abs(t['below'] - 6) <= 1)
                and t['joinedTop'] == (abs(t['above']) <= 1) and (t['corner'] == '0px') == t['joinedTop'])
    no_bridge = lambda x: x['after'] in ('none', 'normal') and x['before'] in ('none', 'normal') and not x['bridgeClass']
    # ([Z-BETAOFF] 3.115.0) not "Beta": greyed out, no tab to open
    TOPICS = ['general', 'appearance', 'sources', 'texts', 'discogs', 'works', 'staging', 'dates', 'cache', 'connections']
    results = []
    # (the matrix of the entries, for "by event | by role")
    H.ENTRIES_VIEW = 'matrix'
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.set_viewport_size({'width': 1400, 'height': 900})
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 600)
        # A)
        H.open_settings(pg, 'general')
        H.settle(pg, 300)
        a1 = pg.evaluate(BR, 'settings-open')
        print('A) ⚙:', a1)
        results.append(a1['expanded'] == 'true' and a1['bg'] == TINT and no_bridge(a1))
        # B)
        b1 = {}
        for t in TOPICS:
            H.open_settings(pg, t)
            H.settle(pg, 150)
            b1[t] = pg.evaluate(TABS)
        pg.click('[data-act=zoom-out]')
        H.settle(pg, 300)
        b2 = {}
        for t in ('discogs', 'staging', 'dates'):
            H.open_settings(pg, t)
            H.settle(pg, 150)
            b2[t] = pg.evaluate(TABS)
        pg.click('[data-act=zoom-in]')
        H.settle(pg, 300)
        print('B) Inhalt und Reiter (100 %):', b1, '\n   90 %:', b2)
        results.append(all(tab_ok(t) for t in list(b1.values()) + list(b2.values()))
                       # the list of the connections from the top, its tab in the middle; the first tab joins at the top; a short one lower
                       and b1['connections']['margin'] == 0 and b1['connections']['above'] < -100 and b1['connections']['below'] > 100
                       and b1['general']['joinedTop'] and not b1['discogs']['joinedTop'])
        # F) the switch "Entries" in the settings (Appearance)
        H.open_settings(pg, 'appearance')
        H.settle(pg, 200)
        f1 = pg.evaluate(SEG, '[data-el=settings] [data-act=entries-view]')
        # C)
        pg.click('.dci-head [data-act=rules]')
        H.settle(pg, 400)
        c1, c2 = pg.evaluate(BR, 'rules'), pg.evaluate(BR, 'settings-open')
        print('C) Regeln:', c1, '| ⚙:', c2)
        results.append(c1['expanded'] == 'true' and c1['bg'] == TINT and no_bridge(c1) and c2['expanded'] == 'false' and c2['bg'] == WHITE)
        # D) the log (shown when the dashboard opens), ⌨ and the symbols that only do something
        if pg.evaluate("document.getElementById('dci-log').hidden"):
            pg.click('.dci-head [data-act=log]')
            H.settle(pg, 300)
        d1 = {x[0]: x[1:] for x in pg.evaluate(HEAD)}
        shown = pg.evaluate("!document.getElementById('dci-log').hidden")
        pg.click('.dci-head [data-act=log]')
        H.settle(pg, 300)
        d2 = {x[0]: x[1:] for x in pg.evaluate(HEAD)}
        hidden = pg.evaluate("document.getElementById('dci-log').hidden")
        pg.click('.dci-head [data-act=keys-open]')
        H.settle(pg, 300)
        d3 = {x[0]: x[1:] for x in pg.evaluate(HEAD)}
        pg.click('.dci-head [data-act=keys-open]')
        H.settle(pg, 200)
        print('D) Log an:', shown, d1.get('log'), '| zu:', hidden, d2.get('log'), '| ⌨:', d3.get('keys-open'), '| A−, A+, ⤢:', [d3.get(k) for k in ('zoom-out', 'zoom-in', 'window-reset')])
        results.append(shown and hidden and d1['log'] == ['true', TINT] and d2['log'] == ['false', WHITE] and d3['keys-open'] == ['true', TINT]
                       and all(d3[k][0] == '' for k in ('zoom-out', 'zoom-in', 'window-reset')) and 'connections-open' not in d3)
        # E)
        pg.click('.dci-head [data-act=rules]')
        H.settle(pg, 300)
        e1, e2 = pg.evaluate(BR, 'rules'), pg.evaluate(BR, 'settings-open')
        print('E) zu:', [e1['expanded'], e2['expanded'], e1['bg']])
        results.append(e1['expanded'] == 'false' and e2['expanded'] == 'false' and e1['bg'] == WHITE)
        # F) "by event | by role" at an entry of the compact matrix
        pg.click('.dci-head [data-act=view-toggle]')
        H.settle(pg, 500)
        f2 = pg.evaluate(SEG, '.dci-em-by button')
        print('F) Entries:', f1, '| by event / by role:', f2)
        seg_ok = lambda f: len(f) == 2 and [x[1] for x in f].count('true') == 1 and all((x[2], x[3]) == ((PURPLE, WHITE) if x[1] == 'true' else (WHITE, 'rgb(38, 36, 48)')) for x in f)
        results.append(seg_ok(f1) and seg_ok(f2))
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    H.ENTRIES_VIEW = 'legacy'
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_settingsscroll():
    """Credits Importer 3.34.3: scrolling up in the dashboard with ⚙ Settings → ⓘ Connections open and "Dates & tracks"
    expanded (collected item 122).
    A) Scrolled down, then up in small steps with the wheel: never back down, up to the top (until 3.34.2 every scroll event took
       the margin of the settings' content away and set it again; the browser's scroll anchoring answered by scrolling back,
       278px, again and again).
    B) Scrolling does not touch the margin of the content (no new value while nothing changes)."""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 800)
        if pg.evaluate("document.querySelector('.dci-pools-toggle').getAttribute('aria-expanded')") != 'true':
            pg.click('.dci-pools-toggle')
            H.settle(pg, 300)
        H.open_settings(pg, 'connections')
        H.settle(pg, 500)
        pg.evaluate("""(() => { window.__tr = []; window.__styles = 0; const body = document.querySelector('#dci-overlay [data-el=body]');
      body.addEventListener('scroll', () => window.__tr.push(Math.round(body.scrollTop)), { passive: true });
      new MutationObserver((ms) => { window.__styles += ms.length; }).observe(document.querySelector('.dci-set-pane'), { attributes: true, attributeFilter: ['style', 'class'] }); })()""")
        box = pg.locator('[data-el=settings] .dci-set-pane').bounding_box()
        pg.mouse.move(box['x'] + 50, box['y'] + 50)
        for _ in range(12):
            pg.mouse.wheel(0, 300)
            H.settle(pg, 50)
        H.settle(pg, 400)
        down = pg.evaluate("document.querySelector('#dci-overlay [data-el=body]').scrollTop")
        pg.evaluate("window.__tr = []")
        for _ in range(int(down / 15) + 20):
            pg.mouse.wheel(0, -15)
            H.settle(pg, 30)
        H.settle(pg, 500)
        tr = pg.evaluate("window.__tr")
        top = pg.evaluate("document.querySelector('#dci-overlay [data-el=body]').scrollTop")
        back = [(tr[i - 1], tr[i]) for i in range(1, len(tr)) if tr[i] > tr[i - 1]]
        print('A) unten:', down, '| zurück nach unten gesprungen:', back[:5], '| oben:', top)
        results.append(down > 1500 and not back and top == 0)
        styles = pg.evaluate("window.__styles")
        print('B) Änderungen am Inhalt beim Scrollen:', styles)
        results.append(styles == 0)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_ui305():
    """Credits Importer 3.30.5: ⚙ below "Import credits …" opens only the settings, the tab "Source pages", tracks typed into
    a track group (collected items 88, 90; the maintainer's answers of 2026-10-25 02:28).
    A) Before any import: ⚙ in the bar below "Import credits …" opens the dashboard with its settings at "Source pages"
       (until 3.30.4 "Discogs and Bandcamp view"; the tab key stays "discogs") – the import does not start (no request to
       Discogs, nothing in the log about it); a message says so and offers "Start import". German: "Quellseiten".
    B) "Start import" in the message: the import runs, the message is gone.
    C) A new track group: the field "Tracks:" next to "Name" – "1-2, 4" ticks tracks 1, 2 and 4; ticks changed by hand show
       in the field ("1–3, 4" → "1–4"); "9" (no track of the release) is named in red and the group is not saved; "2-3"
       saves a group of tracks 2 and 3. Editing a group shows its tracks in the field."""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=True)
        pg.on('dialog', lambda d: d.accept())
        reqs = []
        pg.on('request', lambda r: reqs.append(r.url))
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.settle(pg, 800)
        # A) settings only
        pg.locator('#dci-controls [data-nav-settings]').click()
        H.settle(pg, 1500)
        a1 = pg.evaluate("""(() => { const o = document.getElementById('dci-overlay'); const tab = document.querySelector('.dci-set-tab[aria-selected=true]');
      return [!!o && !o.hidden, !document.querySelector('[data-el=settings]').hidden, tab ? [tab.dataset.topic, tab.textContent.trim()] : null,
        [...document.querySelectorAll('[data-el=msgs] .dci-msg')].map(m => [m.textContent.replace(/\\s+/g, ' ').trim().slice(0, 80), !!m.querySelector('[data-act=start-import]')]),
        document.querySelector('[data-el=toolbar]').hidden, [...document.querySelectorAll('#dci-log li')].some(li => /Import complete|Reading/.test(li.textContent))]; })()""")
        dg = [u for u in reqs if '/releases/' in u or 'discogs' in u.lower() and '/api' in u]
        print('A) nur Einstellungen:', a1, '| Anfragen an Discogs:', dg[:3])
        results.append(a1[0] and a1[1] and a1[2] == ['discogs', 'Source pages'] and len(a1[3]) == 1 and a1[3][0][1]
                       and 'has not started' in a1[3][0][0] and a1[4] and not a1[5] and not dg)
        # B) start the import from the message
        pg.click('[data-el=msgs] [data-act=start-import]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 800)
        b1 = pg.evaluate("[[...document.querySelectorAll('[data-el=msgs] .dci-msg')].some(m => /has not started/.test(m.textContent)), document.querySelectorAll('section.dci-group').length]")
        print('B) nach „Start import“ – Hinweis noch da, Einträge:', b1)
        results.append(not b1[0] and b1[1] > 3)
        # C) tracks typed into a track group
        if pg.evaluate("document.querySelector('.dci-pools-toggle').getAttribute('aria-expanded')") != 'true':
            pg.click('.dci-pools-toggle')
            H.settle(pg, 300)
        pg.click('[data-act=tg-new]')
        H.settle(pg, 300)
        TICKS = "[...document.querySelectorAll('.dci-track-form input[data-f=tg-track]')].filter(c => c.checked).map(c => Number(c.dataset.i) + 1)"
        f = pg.locator('.dci-track-form input[data-f=tg-text]')
        f.fill('1-2, 4')
        H.settle(pg, 200)
        c1 = [pg.evaluate(TICKS), pg.evaluate("document.activeElement.dataset.f")]
        pg.locator('.dci-track-form input[data-f=tg-track][data-i="2"]').check()
        H.settle(pg, 200)
        c2 = [pg.evaluate(TICKS), f.input_value()]
        f.fill('9')
        H.settle(pg, 200)
        c3 = [pg.evaluate(TICKS), pg.locator('.dci-track-form .dci-err').inner_text()]
        pg.click('[data-act=tg-save]')
        H.settle(pg, 300)
        c4 = [pg.evaluate("!!document.querySelector('.dci-track-form')"), pg.locator('.dci-track-form .dci-err').inner_text()]
        f = pg.locator('.dci-track-form input[data-f=tg-text]')
        f.fill('2-3')
        H.settle(pg, 200)
        f.press('Enter')
        H.settle(pg, 400)
        pool = pg.evaluate(f"JSON.parse(localStorage.getItem('dci-track-pool:{H.REL}') || '[]').map(g => [g.name, g.tracks])")
        gid = pg.evaluate("(document.querySelector('[data-act=tg-edit]') || {dataset: {}}).dataset.id")
        pg.click(f'[data-act=tg-edit][data-id="{gid}"]')
        H.settle(pg, 300)
        c5 = pg.locator('.dci-track-form input[data-f=tg-text]').input_value()
        print('C) „1-2, 4“:', c1, '| Häkchen 3 dazu:', c2, '| „9“:', c3, '| Speichern mit „9“:', c4, '| „2-3“ gespeichert:', pool, '| bearbeiten:', c5)
        results.append(c1 == [[1, 2, 4], 'tg-text'] and c2 == [[1, 2, 3, 4], '1–4'] and c3[0] == [1, 2, 3, 4] and '9' in c3[1]
                       and c4[0] and '9' in c4[1] and pool == [['Tracks 2, 3', [1, 2]]] and c5 == '2, 3')
        # German name of the tab
        pg.click('[data-act=tg-cancel]')
        H.open_settings(pg, 'general')
        pg.select_option('[data-el=settings] [data-f=lang]', 'de')
        H.settle(pg, 600)
        de = pg.evaluate("document.querySelector('.dci-set-tab[data-topic=discogs]').textContent.trim()")
        print('   Deutsch:', de)
        results.append(de == 'Quellseiten')
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_reset():
    """“↺ Reset all settings …” (⚙ Settings; until 3.24 “↺ Defaults” in the head): all settings back to their defaults (language, text size, switches, matrix and pool options,
    the cover box on Discogs through the companion); own rules and stored pools only when ticked; the list of
    created works never."""
    import re

    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        dg, dg_errs = H.open_discogs(ctx)
        dg.evaluate("localStorage.setItem('dci-art-pos', JSON.stringify({x: 5, y: 5})); localStorage.setItem('dci-art-collapsed', '1')")
        pg, errs = H.open_mb_edit(ctx)
        pg.evaluate("""() => { const set = (k, v) => localStorage.setItem(k, JSON.stringify(v));
      set('dci-sync-mode', 'hover'); set('dci-dg-artwork', false); set('dci-dm-auto', true); set('dci-fill-credits', true);
      set('dci-role-codes', 'gema'); set('dci-user-rules', [{ id: 'U001', kind: 'role', on: true, discogs: 'Foo', type: 'performer', level: 'recording' }]);
      set('dci-rules-off', ['R001']); set('dci-date-pool:other', [{ id: 'd1', name: 'X', begin: { year: 1999 }, end: { year: 1999 }, ended: true }]);
      set('dci-created-works:other', [{ i: 0, gid: 'g' }]);
      // (3.43.4, full review P5/P6) the edit note "Simple" (its key was left out of the reset), the entries as "Legacy" and no joining
      // (the storage was cleared, the running dashboard kept them)
      set('dci-edit-note', 'simple'); set('dci-entries-view', 'legacy'); set('dci-join', false); }""")
        pg.reload(); H.with_companion(pg); pg.add_script_tag(content=H.MAIN)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.open_settings(pg, 'general')  # [3.26.0] the language is only in the settings
        pg.select_option('[data-f=lang]', 'de'); H.settle(pg, 300)
        pg.click('[data-act=zoom-in]'); pg.click('[data-act=zoom-in]')
        pg.click('.dci-pools-toggle'); H.settle(pg, 150)
        keys = lambda: pg.evaluate("Object.keys(localStorage).filter(k => k.startsWith('dci-') && !k.startsWith('dci-geom')).sort()")
        print('Vorher:', keys(), '| Titel:', pg.locator('#dci-title .dci-title-full').inner_text(), '| Zoom:', pg.locator('[data-el=zoom]').inner_text())
        # 1) settings and own rules, not the pools
        H.open_reset(pg); H.settle(pg, 150)
        print('1) Dialog:', re.sub(r'\s+', ' ', pg.locator('[data-el=reset]').inner_text())[:260])
        pg.check('[data-f=reset-rules]')
        pg.click('[data-act=reset-do]'); H.settle(pg, 2500)
        after = keys()
        art = dg.evaluate("[localStorage.getItem('dci-art-pos'), localStorage.getItem('dci-art-collapsed')]")
        print('   Nachher:', after)
        print('   Titel:', pg.locator('#dci-title .dci-title-full').inner_text(), '| Zoom:', pg.locator('[data-el=zoom]').inner_text(), '| Meldung:', [m for m in pg.locator('.dci-msg').all_inner_texts() if 'defaults' in m])
        print('   Cover auf Discogs (Position, eingeklappt):', art, '| Daten & Tracks offen:', pg.locator('.dci-pools-toggle').get_attribute('aria-expanded'),
              '| automatisch anwenden:', pg.locator('[data-f=dm-auto]').is_checked() if pg.locator('[data-f=dm-auto]').count() else '–')
        # [3.36.0] what is remembered for a release (its rows, the index of the releases) is no setting either
        # [3.39.0] the line of the release page: the dashboard's number of a release is no setting either
        settings = [k for k in after if not re.match(r'dci-(date-pool|date-matrix|track-pool|created-works|remember|gap|gap-exact):', k) and k not in ('dci-store-epoch', 'dci-notice-version', 'dci-lang-ask', 'dci-remember-index', 'dci-gap-instruments', 'dci-gap-last', 'dci-update-check', 'dci-companion-seen', 'dci-view-kept', 'dci-profile', 'dci-profiles', 'dci-itree', 'dci-itree-live', 'dci-mb-pace')]  # ([Z-ITREE] 3.107.0) the instruments' tree: data  # (3.51.0) the versions on GitHub and the companion last seen: data  # (3.43.1) 'dci-gap-last': the time of the last Discogs request (the pace), no setting; [3.26.0] the question of the language is no setting; (3.40.0) MusicBrainz's instruments for the release page: data
        # (3.43.4) the running dashboard draws the defaults at once: entries as a matrix (lines of a block), joining on, the edit note "Full"
        live = pg.evaluate("[!!document.querySelector('.dci-em-line, .dci-em-cl'), (document.querySelector('[data-f=join-auto]') || {}).checked, (document.querySelector('[data-act=edit-note-mode][aria-pressed=true]') || {}).dataset ? (document.querySelector('[data-act=edit-note-mode][aria-pressed=true]') || {}).dataset.mode : null]")
        print('   im Dashboard (Matrix, Join, Edit note):', live)
        ok1 = set(settings) <= {'dci-log-open'} and 'dci-date-pool:other' in after and 'dci-created-works:other' in after \
            and pg.locator('#dci-title .dci-title-full').inner_text() == 'Credits Importer' and pg.locator('[data-el=zoom]').inner_text() == '100 %' \
            and art == [None, None] and live[0] is True and live[1] in (True, None) and live[2] in ('full', None)
        # 2) with the pools: the stored pools of all releases go, the created works stay
        H.open_reset(pg); H.settle(pg, 150)
        pg.check('[data-f=reset-pools]')
        pg.click('[data-act=reset-do]'); H.settle(pg, 800)
        print('2) mit Pools:', keys())
        ok2 = 'dci-date-pool:other' not in keys() and 'dci-created-works:other' in keys()
        print('Ergebnis:', 'OK' if ok1 and ok2 else 'FEHLER', [ok1, ok2], '| Fehler:', errs, dg_errs)
        b.close()


def case_notice():
    """Update notice and the one-time reset of stored data: a first installation shows no notice; an update from a
    version before 2.11.0 clears all settings and data once (the list of created works stays) and shows the latest
    milestones with a note about the reset; closing it is remembered; an update from 2.9.0 shows the milestones
    since then; the notice follows the language; an update from 2.12.0 (storage generation 2) resets once more
    (generation 4, Credits Importer 3.5.0: a fresh start, the list of created works too). The companion clears its shared
    storage and the cover settings once."""
    import re

    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        keys = lambda: pg.evaluate("Object.keys(localStorage).filter(k => k.startsWith('dci-')).sort()")
        notice = lambda: re.sub(r'\s+', ' ', pg.locator('#dci-notice').inner_text()) if pg.locator('#dci-notice').count() else None
        reload = lambda: (pg.reload(), pg.add_script_tag(content=H.MAIN), pg.wait_for_selector('#dci-open', timeout=20000), H.settle(pg, 300))
        print('1) Erstinstallation – Nachricht:', notice(), '| Speicher:', keys())
        ok1 = notice() is None and 'dci-notice-version' in keys() and 'dci-store-epoch' in keys()
        # 2) as if 2.10.0 ran before: old settings, own rules, pools, created works
        pg.evaluate("""() => { localStorage.clear(); const set = (k, v) => localStorage.setItem(k, JSON.stringify(v));
      set('dci-lang', 'de'); set('dci-user-rules', [{ id: 'U001' }]); set('dci-rules-off', ['R001']); set('dci-stamp-overwrite', false);
      set('dci-date-pool:x', [{ id: 'd1' }]); set('dci-created-works:x', [{ i: 0, gid: 'g' }]); set('dci-place', 'page'); }""")
        pg.evaluate("sessionStorage.setItem('dci-work-options', '{}')")
        reload()
        print('2) Update von 2.10.0 – Speicher:', keys(), '| Sitzung:', pg.evaluate("Object.keys(sessionStorage).filter(k => k.startsWith('dci-'))"))
        print('   Nachricht:', notice())
        n = notice() or ''
        ok2 = [k for k in keys() if k not in ('dci-profile', 'dci-profiles')] == ['dci-notice-version', 'dci-store-epoch', 'dci-updated-from', 'dci-view-kept'] or set(keys()) - {'dci-profile', 'dci-profiles'} == {'dci-store-epoch', 'dci-updated-from', 'dci-view-kept'}  # ([Z-CPV] 3.73.0)
        # [3.34.0] the three newest milestones: 3.34.0, 3.33.0, 3.32.0; [3.35.0] 3.35.0, 3.34.0, 3.33.0; [3.36.0] 3.36.0, 3.35.0, 3.34.0;
        # [3.37.0] 3.37.0, 3.36.0, 3.35.0
        # ([Z-MILESTONES] 3.158.0) the milestones anew: the latest three are 3.157.0, 3.155.0 and 3.150.0
        # ([Z-MILESTONES-SCRIPT] 3.231.0) the milestones of 3.161.0 – 3.231.0 added; (3.232.0) the latest three are 3.232.0, 3.231.0 and 3.230.0; (3.237.0) 3.237.0, 3.235.0 and 3.234.0; (3.239.0) 3.239.0, 3.237.0 and 3.235.0; (3.242.0) 3.242.0, 3.239.0 and 3.237.0; (3.244.0) 3.244.0, 3.242.0 and 3.239.0; (3.257.0) 3.257.0, 3.244.0 and 3.242.0; (3.260.0) 3.260.0, 3.257.0 and 3.244.0; (3.264.0) 3.264.0, 3.260.0 and 3.257.0
        # ((3.293.0) 3.292.0, 3.264.0 and 3.260.0)
        # ((3.299.0) 3.297.0, 3.292.0 and 3.264.0; (3.312.0) 3.312.0, 3.297.0 and 3.292.0)
        # ((3.315.0) 3.315.0, 3.312.0 and 3.297.0; (3.335.0) 3.333.0, 3.315.0 and 3.312.0; (3.347.0) 3.347.0, 3.333.0 and 3.315.0)
        ok2 = ok2 and 'what’s new' in n and 'Credits Importer 3.333.0' in n and 'Only link: “＋ Add a source” links names' in n and 'Credits Importer 3.315.0' in n and 'Date matrix: a column once it has a date' in n and 'Credits Importer 3.347.0' in n and 'Sources on and off per entry and per row' in n and 'Credits Importer 3.312.0' not in n and 'reset once' in n
        # 3) closing is remembered
        pg.click('#dci-notice .dci-notice-x'); H.settle(pg, 200)
        reload()
        print('3) geschlossen, neu geladen – Nachricht:', notice(), '| gesehen:', pg.evaluate("localStorage.getItem('dci-notice-version')"))
        ok3 = notice() is None and 'dci-updated-from' not in keys()
        # 4) update from 2.9.0, dashboard language German: the milestones since then, in German
        pg.evaluate("localStorage.setItem('dci-notice-version', JSON.stringify('2.9.0')); localStorage.setItem('dci-lang', JSON.stringify('de'))")
        reload()
        print('4) Update von 2.9.0 (Deutsch):', notice())
        n = notice() or ''
        # ([Z-MILESTONES] 3.158.0) the newest five of those since 2.9.0, the others counted ("und n weitere Meilensteine")
        # ((3.257.0) the newest five: 3.257.0, 3.244.0, 3.242.0, 3.239.0, 3.237.0; (3.260.0) 3.260.0 – 3.239.0; (3.264.0) 3.264.0 – 3.242.0)
        # ((3.293.0) 3.292.0 – 3.244.0)
        # ((3.299.0) 3.297.0 – 3.257.0; (3.312.0) 3.312.0 – 3.260.0; (3.315.0) 3.315.0 – 3.264.0; (3.335.0) 3.333.0 – 3.292.0; (3.347.0) 3.347.0 – 3.297.0)
        ok4 = 'das ist neu' in n and 'Credits Importer 3.333.0' in n and 'Nur verknüpfen: „＋ Add a source“' in n and 'Credits Importer 3.315.0' in n and 'Datums-Matrix: eine Spalte erst mit einem Datum' in n and 'Credits Importer 3.312.0' in n and 'Die ausgelassenen Zeilen: jede einmal' in n and 'Credits Importer 3.297.0' in n and 'Kurze Fragen mit „Warum?“' in n and 'Credits Importer 3.347.0' in n and 'Quellen je Eintrag und je Zeile' in n and 'Credits Importer 3.292.0' not in n and 'weitere Meilensteine' in n and 'Daten des Skripts einmal zurückgesetzt' not in n
        # 4b) update from 2.12.0 (generation 2): reset once more, the milestone of 2.13.0 and the note about the reset
        pg.click('#dci-notice .dci-notice-x'); H.settle(pg, 100)
        pg.evaluate("""() => { const set = (k, v) => localStorage.setItem(k, JSON.stringify(v));
      set('dci-notice-version', '2.12.0'); localStorage.setItem('dci-store-epoch', '2'); set('dci-pools-keep', false); set('dci-lang', 'en'); }""")
        reload()
        n = notice() or ''
        print('4b) Update von 2.12.0:', keys(), '|', n[:160])
        ok4 = ok4 and 'Credits Importer 3.297.0' in n and 'more milestones' in n and 'Import 2.11.0' not in n and 'reset once' in n and 'dci-pools-keep' not in keys() \
            and pg.evaluate("localStorage.getItem('dci-store-epoch')") == '4'
        # 5) the companion: shared storage and the cover box settings on Discogs are cleared once
        dg, dg_errs = H.open_discogs(ctx)
        H.settle(dg, 500)
        dg.evaluate("""() => { GM_deleteValue('storeEpoch'); GM_setValue('statusMapIndex', ['x']); GM_setValue('statusMap:x', { a: 1 });
      localStorage.setItem('dci-art-pos', '{"x":5,"y":5}'); localStorage.removeItem('dci-store-epoch'); }""")
        H.settle(dg, 300)
        dg.reload(); H.with_companion(dg); H.settle(dg, 1200)
        # ([F-TESTFLAKY] 3.296.0) the stored value itself is waited for – a quiet page does not say that it was written
        H.wait_ok(dg, "GM_getValue('storeEpoch') === 4", 15)
        gm = dg.evaluate("[GM_getValue('statusMapIndex'), GM_getValue('statusMap:x'), GM_getValue('storeEpoch'), localStorage.getItem('dci-art-pos'), localStorage.getItem('dci-store-epoch')]")
        print('5) Companion nach Update:', gm)
        ok5 = gm[0] is None and gm[1] is None and gm[2] == 4 and gm[3] is None and gm[4] == '4'
        print('Ergebnis:', 'OK' if all([ok1, ok2, ok3, ok4, ok5]) else 'FEHLER', [ok1, ok2, ok3, ok4, ok5], '| Fehler:', errs, dg_errs)
        b.close()


def case_cache():
    """Credits Importer 3.36.0 (collected item 146): remembered per release.
    A) The script's default: ⚙ Settings → "Cache" (after Beta), "Remember changes and import settings per release" off, 50
       releases, "Forget all …" not to click, "0 releases · 0.0 KB · all data of the script in this browser: … KB".
    B) Off: a role credit typed (Bass Man "fretless"), Photo Guy taken out (Skip), a date in the pool – the page loaded again:
       all as from the source, nothing of the release stored (no pool, no rows).
    C) On: what the tab holds stored at once ("1 release · … KB"); the same changes, the page loaded again: they come back
       (the log says so).
    D) The source changed (Photo Guy no longer credited, Bass Man "Electric Bass"): what was changed of their lines is left out
       ("2 remembered changes no longer fit the source"), the pool date is there.
    E) The number 0: the switch goes off; ticked again: 50.
    F) Another release stored before (a pool of its own, used earlier): with 1 release to remember it is forgotten – when something
       is stored next (3.36.1; not at each step of the field).
    G) "Forget all remembered releases …" (asked): nothing of the release stored any more, "0 releases"."""
    import re
    H.REMEMBER = False
    rel_key = lambda p: f'dci-{p}:{H.REL}'
    CACHE = """(() => { const pane = document.querySelector('.dci-set-pane'); const tabs = [...document.querySelectorAll('.dci-set-tab')].map(t => t.textContent.trim());
      const sw = pane && pane.querySelector('[data-set=remember]'); const n = pane && pane.querySelector('[data-set=remember-max]');
      const f = pane && pane.querySelector('[data-act=remember-forget]'); const z = pane && pane.querySelector('[data-el=remember-size]');
      return { tabs, on: sw ? sw.checked : null, max: n ? n.value : null, forget: f ? !f.disabled : null, size: z ? z.textContent.replace(/\\s+/g, ' ').trim() : '' }; })()"""
    ROWS = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      return g ? [...g.querySelectorAll('tr.dci-row')].map(tr => [(tr.querySelector('[data-act=level][aria-pressed=true]') || { dataset: {} }).dataset.level, (tr.querySelector('[data-f=role-credit]') || { value: '-' }).value]) : null; }"""
    orig = H.discogs_release
    results = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())

            def load():
                pg.wait_for_selector('#dci-open', timeout=20000)
                H.open_dashboard(pg)
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
                H.settle(pg, 1200)

            def again():
                # (3.39.6) the log of the tab survives the reload: wait for one more "Import complete" (until then the old line was
                # enough, and the rows were read before the import had taken over what was remembered)
                n0 = pg.evaluate("[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length")
                pg.reload()
                pg.add_script_tag(content=H.MAIN)
                pg.wait_for_selector('#dci-open', timeout=20000)
                H.open_dashboard(pg)
                H.wait_for(pg, f"[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length > {n0}", 60)
                H.settle(pg, 1200)

            def change():
                bass = pg.evaluate("(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Bass Man'); return g.querySelector('tr.dci-row').dataset.row; })()")
                pg.fill(f'tr.dci-row[data-row="{bass}"] [data-f=role-credit]', 'fretless')
                pg.press(f'tr.dci-row[data-row="{bass}"] [data-f=role-credit]', 'Tab')
                photo = pg.evaluate("(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Photo Guy'); return g.querySelector('tr.dci-row').dataset.row; })()")
                pg.click(f'tr.dci-row[data-row="{photo}"] [data-act=level][data-level=skip]')
                if pg.locator('.dci-pools-toggle').get_attribute('aria-expanded') != 'true':
                    pg.click('.dci-pools-toggle')
                pg.click('[data-act=pool-new]')
                pg.fill('[data-f=pf-name]', 'Kept')
                pg.fill('[data-f=pf-by]', '2019')
                pg.click('[data-act=pool-save]')
                H.settle(pg, 1600)
            state = lambda: (pg.evaluate(ROWS, 'Bass Man'), pg.evaluate(ROWS, 'Photo Guy'), pg.evaluate("[...document.querySelectorAll('.dci-pchip-date')].map(c => c.textContent.replace(/\\s+/g, ' ').trim()).filter(t => /Kept/.test(t)).length"))
            stored = lambda: pg.evaluate("(keys) => keys.filter(k => localStorage.getItem(k) !== null)", [rel_key('date-pool'), rel_key('remember'), 'dci-remember-index'])
            load()
            H.open_settings(pg, 'cache')
            a = pg.evaluate(CACHE)
            print('A) Cache:', a)
            # [189] (3.39.3) no tab "Statistics" any more (their own button)
            results.append(a['tabs'][-4:] == ['Cache', 'ⓘ Connections', 'ⓘ MusicBrainz', 'Beta'] and a['on'] is False and a['max'] == '50' and a['forget'] is False
                           and re.match(r'^0 releases · 0\.0 KB · all data of the script in this browser: \d+\.\d KB$', a['size']) is not None)
            change()
            b0 = state()
            again()
            b1 = state()
            print('B) aus – geändert:', b0, '| neu geladen:', b1, '| gespeichert:', stored())
            results.append(b0 == ([['recording', 'fretless']], [['skip', '-']], 1) and b1 == ([['recording', '']], [['release', '']], 0) and stored() == [])
            H.open_settings(pg, 'cache')
            pg.click('.dci-set-pane [data-set=remember]')
            H.settle(pg, 500)
            c0 = pg.evaluate(CACHE)
            change()
            again()
            c1 = state()
            logl = pg.evaluate("[...document.querySelectorAll('#dci-log li')].map(li => li.textContent).filter(t => /remembered change/.test(t))")
            print('C) an:', c0, '| neu geladen:', c1, '| Log:', logl, '| gespeichert:', stored())
            results.append(c0['on'] is True and c0['size'].startswith('1 release · ') and c1 == ([['recording', 'fretless']], [['skip', '-']], 1)
                           and bool(logl) and stored() == [rel_key('date-pool'), rel_key('remember'), 'dci-remember-index'])

            def rel2():
                d = orig()
                d['extraartists'] = [x for x in d['extraartists'] if x['name'] != 'Photo Guy']
                for x in d['extraartists']:
                    if x['name'] == 'Bass Man':
                        x['role'] = 'Electric Bass'
                return d
            H.discogs_release = rel2
            again()
            d1 = state()
            msg = pg.evaluate("[...document.querySelectorAll('.dci-msg')].map(m => m.textContent.replace(/\\s+/g, ' ').trim()).filter(t => /no longer fit/.test(t))")
            print('D) Quelle geändert:', d1, '| Meldung:', msg)
            results.append(d1[1] is None and d1[0] and d1[0][0][1] != 'fretless' and d1[2] == 1 and bool(msg) and msg[0].startswith('2 remembered changes no longer fit the source'))
            H.discogs_release = orig
            H.open_settings(pg, 'cache')
            pg.fill('.dci-set-pane [data-set=remember-max]', '0')
            pg.press('.dci-set-pane [data-set=remember-max]', 'Tab')
            H.settle(pg, 400)
            e0 = pg.evaluate(CACHE)
            e0s = pg.evaluate("localStorage.getItem('dci-remember-on')")
            pg.click('.dci-set-pane [data-set=remember]')
            H.settle(pg, 400)
            e1 = pg.evaluate(CACHE)
            print('E) 0:', e0['on'], e0['max'], e0s, '| wieder an:', e1['on'], e1['max'])
            results.append(e0['on'] is False and e0['max'] == '0' and e0s is None and e1['on'] is True and e1['max'] == '50')
            other = '11111111-2222-4333-8444-555555555555'
            pg.evaluate("(id) => { localStorage.setItem('dci-date-pool:' + id, JSON.stringify([{ id: 'd1', name: 'Old' }]));"
                        " localStorage.setItem('dci-remember-index', JSON.stringify([[id, 1]])); }", other)
            pg.fill('.dci-set-pane [data-set=remember-max]', '1')
            pg.press('.dci-set-pane [data-set=remember-max]', 'Tab')
            H.settle(pg, 400)
            # [3.36.1] the oldest go when something is stored next (not at each step of the field)
            f0 = pg.evaluate("(id) => localStorage.getItem('dci-date-pool:' + id) !== null", other)
            pg.click('[data-act=pool-new]')
            pg.fill('[data-f=pf-name]', 'Next')
            pg.fill('[data-f=pf-by]', '2020')
            pg.click('[data-act=pool-save]')
            H.settle(pg, 400)
            f1 = pg.evaluate("(id) => [localStorage.getItem('dci-date-pool:' + id), JSON.parse(localStorage.getItem('dci-remember-index') || '[]').map(x => x[0])]", other)
            print('F) anderes Release: noch da', f0, '| nach dem Speichern:', f1)
            results.append(f0 and f1[0] is None and f1[1] == [H.REL])
            pg.click('.dci-set-pane [data-act=remember-forget]')
            H.settle(pg, 500)
            g1 = pg.evaluate(CACHE)
            print('G) vergessen:', g1['size'], '| gespeichert:', stored())
            results.append(g1['size'].startswith('0 releases · ') and stored() == [] and g1['forget'] is False)
            print('Fehler:', errs)
            results.append(not errs)
            b.close()
    finally:
        H.discogs_release = orig
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_cache2():
    """Credits Importer 3.36.1 (the review of 3.36.0): remembered per release – removed rows, another source, a tab opened while off.
    A) On: Bass Man credited "fretless", Photo Guy's row removed (✕) – the page loaded again: "fretless", Photo Guy without a row
       (before: his row came back as a new line of the source).
    B) A pasted text imported (another source of the release), the page loaded again: Bass Man still "fretless" – the text has a
       snapshot of its own (before: it replaced the one of Discogs).
    C) Off, the page loaded again (nothing read: Bass Man without credit); switched on: a message "This release was remembered
       before …" with "Load the page again"; a credit typed meanwhile is not stored (what was remembered is not written over);
       loaded again: "fretless" back."""
    H.REMEMBER = True
    ROWS = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      return g ? [...g.querySelectorAll('tr.dci-row')].map(tr => [(tr.querySelector('[data-act=level][aria-pressed=true]') || { dataset: {} }).dataset.level, (tr.querySelector('[data-f=role-credit]') || { value: '-' }).value]) : null; }"""
    row_of = "(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name); const t = g && g.querySelector('tr.dci-row'); return t ? t.dataset.row : ''; }"
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())

        def load():
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            # ([3.173.0] F-TESTWAITS) what was remembered is drawn after "Import complete" – on a busy computer later than the 1.2 s
            # this waited: until the rows and their role credits stand still
            H.settle(pg, 1200)
            H.wait_still(pg, "[...document.querySelectorAll('#dci-overlay [data-f=role-credit]')].map(e => e.value).join('|') + document.querySelectorAll('#dci-overlay tr.dci-row').length", 20, 1500)

        def again():
            pg.reload()
            pg.add_script_tag(content=H.MAIN)
            load()

        def credit(text):
            r = pg.evaluate(row_of, 'Bass Man')
            pg.fill(f'tr.dci-row[data-row="{r}"] [data-f=role-credit]', text)
            pg.press(f'tr.dci-row[data-row="{r}"] [data-f=role-credit]', 'Tab')
        load()
        mark = H.remember_mark(pg)
        credit('fretless')
        photo = pg.evaluate(row_of, 'Photo Guy')
        pg.click(f'tr.dci-row[data-row="{photo}"] [data-act=remove-row]')
        # ([3.173.0] F-TESTWAITS) until it is stored, not a fixed 1.6 s
        H.settle(pg, 1200)
        H.wait_remembered(pg, mark)
        again()
        a1 = (pg.evaluate(ROWS, 'Bass Man'), pg.evaluate(ROWS, 'Photo Guy'))
        print('A) neu geladen:', a1)
        results.append(a1[0] == [['recording', 'fretless']] and not a1[1])
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', 'Jane Roe – guitar')
        pg.click('[data-act=text-load]')
        mark = H.remember_mark(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.settle(pg, 1200)
        H.wait_remembered(pg, mark)
        jane = pg.evaluate(ROWS, 'Jane Roe')
        again()
        b1 = pg.evaluate(ROWS, 'Bass Man')
        print('B) Text:', jane, '| neu geladen:', b1)
        results.append(bool(jane) and b1 == [['recording', 'fretless']])
        H.open_settings(pg, 'cache')
        pg.click('.dci-set-pane [data-set=remember]')
        H.settle(pg, 300)
        again()
        c0 = pg.evaluate(ROWS, 'Bass Man')
        H.open_settings(pg, 'cache')
        pg.click('.dci-set-pane [data-set=remember]')
        H.settle(pg, 300)
        msg = pg.evaluate("[...document.querySelectorAll('.dci-msg')].map(m => m.textContent.replace(/\\s+/g, ' ').trim()).filter(t => /remembered before/.test(t))")
        credit('typed meanwhile')
        H.settle(pg, 1600)
        again()
        c1 = pg.evaluate(ROWS, 'Bass Man')
        print('C) aus, neu geladen:', c0, '| Meldung:', msg, '| an, neu geladen:', c1)
        results.append(c0 == [['recording', '']] and bool(msg) and 'Load the page again' in msg[0] and c1 == [['recording', 'fretless']])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_logdiag():
    """Credits Importer 3.36.2: the diagnosis in the log as a setting – [171] (3.38.5) "Developer mode".
    A) The log open: no "Start diagnosis"; ⚙ Settings → General "Developer mode" off (until 3.38.4 "Diagnosis in the log").
    B) On: the button in the log, stored (dci-dev).
    C) Diagnosis started, the setting off: it stops (the log says so), the button goes.
    D) On again, "↺ Defaults" of General (3.136.0: of Developer; [Z-SETTABS2] 3.137.0 General again): off, no button.
    E) [3.38.5] Taken over: with "Developer statistics" (dci-stats-dev, 3.38.2) or "Diagnosis in the log" (dci-log-diag) on before,
       "Developer mode" is on – the button in the log –, the old keys are gone; both off before: off."""
    DIAGBTN = "!!document.querySelector('#dci-log [data-log-act=diag]')"
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.open_settings(pg, 'general')
        a = [pg.evaluate(DIAGBTN), pg.locator('.dci-set-pane [data-set=dev-mode]').is_checked(),
             pg.evaluate("document.querySelector('.dci-set-pane [data-set=dev-mode]').closest('label').textContent.trim()")]
        pg.click('.dci-set-pane [data-set=dev-mode]')
        H.settle(pg, 300)
        b1 = [pg.evaluate(DIAGBTN), pg.evaluate("localStorage.getItem('dci-dev')")]
        pg.evaluate("document.querySelector('#dci-log [data-log-act=diag]').click()")  # the log window may lie below the dashboard
        H.settle(pg, 700)
        c0 = pg.evaluate("(document.querySelector('#dci-log [data-log-act=diag]') || {}).textContent || ''")
        pg.click('.dci-set-pane [data-set=dev-mode]')
        H.settle(pg, 300)
        c1 = [pg.evaluate(DIAGBTN), pg.evaluate("[...document.querySelectorAll('#dci-log li')].some(li => /Diagnosis stopped/.test(li.textContent))"), pg.evaluate("localStorage.getItem('dci-dev')")]
        pg.click('.dci-set-pane [data-set=dev-mode]')
        H.settle(pg, 300)
        pg.click('.dci-set-pane [data-act=settings-reset][data-topic=general]')
        H.settle(pg, 500)
        d1 = [pg.evaluate(DIAGBTN), pg.locator('.dci-set-pane [data-set=dev-mode]').is_checked(), pg.evaluate("localStorage.getItem('dci-dev')")]
        print('A) Standard:', a, '| B) an:', b1, '| C) gestartet:', c0, '→ aus:', c1, '| D) zurückgesetzt:', d1)
        results.append(a == [False, False, 'Developer mode'] and b1 == [True, 'true'] and c0 == 'Stop diagnosis' and c1 == [False, True, None] and d1 == [False, False, None])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    # E) the old switches taken over
    for old, want in ((('dci-stats-dev', 'true'),), True), ((('dci-log-diag', 'true'), ('dci-stats-dev', 'false')), True), ((('dci-log-diag', 'false'),), False):
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            ctx.add_init_script("try { if (!sessionStorage.getItem('t-seeded')) { %s sessionStorage.setItem('t-seeded', '1'); } } catch (e) {}"
                                % ' '.join(f"localStorage.setItem('{k}', '{v}');" for k, v in old))
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.open_settings(pg, 'general')
            e = [pg.evaluate(DIAGBTN), pg.locator('.dci-set-pane [data-set=dev-mode]').is_checked(),
                 pg.evaluate("[localStorage.getItem('dci-dev'), localStorage.getItem('dci-log-diag'), localStorage.getItem('dci-stats-dev')]")]
            print('E) vorher', old, '→', e)
            results.append(e == [want, want, ['true' if want else None, None, None]] and not errs)
            b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


# [E8] (3.38.0) the statistics: helpers
ENTER_EDIT = """(() => { if (document.getElementById('test-enter-edit')) return; const ta = document.getElementById('edit-note-text'); const f = document.createElement('form');
  f.addEventListener('submit', (e) => e.preventDefault()); ta.parentNode.insertBefore(f, ta); f.appendChild(ta); const btn = document.createElement('button');
  btn.type = 'submit'; btn.className = 'submit positive'; btn.textContent = 'Enter edit'; btn.id = 'test-enter-edit'; f.appendChild(btn); })()"""
STAT_COUNT = """() => new Promise((res) => { const q = indexedDB.open('dci-stats', 1); q.onupgradeneeded = () => q.result.createObjectStore('subs', { keyPath: 'id' });
  q.onsuccess = () => { const tx = q.result.transaction('subs', 'readonly'); const g = tx.objectStore('subs').getAll(); g.onsuccess = () => res(g.result); g.onerror = () => res(null); };
  q.onerror = () => res(null); })"""


def js_release_of(added):
    """/ws/js/release of the test release with the relationships staged in the editor (as MusicBrainz has them after "Enter edit")."""
    recs = {g: [] for g in H.REC}
    rel = []
    for r in added:
        for a, b in ((r['e0'], r['e1']), (r['e1'], r['e0'])):
            if a in recs:
                recs[a].append({'linkTypeID': r['lt'], 'target': {'gid': b}})
                break
            if a == H.REL:
                rel.append({'linkTypeID': r['lt'], 'target': {'gid': b}})
                break
    return {'gid': H.REL, 'relationships': rel, 'releaseGroup': {'secondaryTypeIDs': []},
            'mediums': [{'position': 1, 'tracks': [{'number': str(i + 1), 'recording': {'gid': g, 'comment': '', 'relationships': recs[g]}} for i, g in enumerate(H.REC)]}]}


def case_stats():
    """Credits Importer 3.38.0 (E8, milestone "Statistics").
    A) ⚙ Settings → "Statistics" (after "Cache"): "Collect statistics" on, nothing counted yet. [189] (3.39.3) the statistics' own
       button next to ⚙, no tab "Statistics" any more. [Z-SC] (3.40.14) "Collect statistics" in ⚙ Settings → Cache, the statistics
       say it is on.
    B) Everything staged, "Enter edit": the relationships in MusicBrainz's /ws/js/release – counted once (log "Statistics: n
       relationships confirmed by MusicBrainz and counted"; the job gone; one record in the database dci-stats with the time from
       the first import).
    C) The tab: 1 release, n relationships, 100 % new, the release had relationships before or was empty, the times; over months
       (this month), over days (today); the most frequent artists, instruments, types.
    D) "Reset all settings" with "keep statistics" (ticked): kept; unticked: deleted.
    E) Switched off (from 3.40.14 in ⚙ Settings → Cache): "Enter edit" makes no job.
    F) The release page MusicBrainz shows after "Enter edit": a job waiting there is counted – a relationship not in MusicBrainz is
       left out, and so is one MusicBrainz had before ("n0": no more of its kind than before); the time until the page began to load.
       F2) A job with nothing to look up there (a supplement): counted at once on the release page shown right after "Enter edit"."""
    # ([3.280.0] the fixed waits kept here: the case times what it tests, or waits for another tab)
    import re
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        pg.wait_for_timeout(800)
        # [189] (3.39.3) the statistics with their own button: no tab of ⚙ Settings any more
        H.open_settings(pg)
        tabs = pg.evaluate("[...document.querySelectorAll('[data-el=settings] .dci-set-tab')].map(t => t.dataset.topic)")
        H.open_stats(pg)
        pg.wait_for_timeout(400)
        # [Z-SC] (3.40.14) "Collect statistics" in ⚙ Settings → Cache
        # ([3.61.0, Z-STL] the sentence in the tooltip of "Collecting: on")
        a = pg.evaluate("[!!document.querySelector('[data-el=stats-empty]'), (document.querySelector('[data-el=stats-where]') || {title: ''}).title.startsWith('Statistics are being collected')]")
        print('A) Reiter:', tabs, '| leer, an:', a)
        results.append(tabs[-4:] == ['cache', 'connections', 'musicbrainz', 'beta'] and 'statistics' not in tabs and a == [True, True])
        # B) staged, "Enter edit"
        H.stage_click(pg, least=2500)
        pg.evaluate("document.querySelectorAll('.dci-subdlg button').forEach(b => { if (/^no$|nein|not now/i.test(b.textContent.trim())) b.click(); })")
        pg.wait_for_timeout(800)
        added = pg.evaluate("MB.relationshipEditor.state.added.filter(r => r.entity0 && r.entity1).map(r => ({ lt: r.linkTypeID, e0: r.entity0.gid, e1: r.entity1.gid }))")
        H.WS_JS_RELEASE.clear()
        H.WS_JS_RELEASE.update(js_release_of(added))
        pg.evaluate(ENTER_EDIT)
        pg.evaluate("document.getElementById('test-enter-edit').click()")
        pg.wait_for_timeout(2500)
        logs = pg.evaluate("[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.replace(/\\s+/g, ' ').trim()).filter(t => /Statistics/.test(t))")
        job = pg.evaluate(f"localStorage.getItem('dci-stat-job:{H.REL}')")
        recs = pg.evaluate(STAT_COUNT)
        n = len(added)
        print('B) gestagt:', n, '| Protokoll:', logs, '| Auftrag:', job, '| Datensätze:', [(r['mbid'], len(r['rels']), r['ms'] is not None, r['src']) for r in recs or []])
        results.append(n > 0 and any(f'Statistics: {n} relationships confirmed by MusicBrainz and counted' in t for t in logs) and job is None
                       and recs is not None and len(recs) == 1 and len(recs[0]['rels']) == n and recs[0]['ms'] is not None and recs[0]['ms'] > 0 and recs[0]['src'] == 'discogs'
                       and recs[0]['rel'] is not None and 'before' in recs[0]['rel'])
        # C) the tab
        H.open_settings(pg, 'cache')
        H.open_stats(pg)
        pg.wait_for_timeout(500)
        TILES = "Object.fromEntries([...document.querySelectorAll('.dci-stats-tile')].map(t => [t.dataset.stat, t.querySelector('.dci-stats-num').textContent.trim()]))"
        tiles = pg.evaluate(TILES)
        month = pg.evaluate("(() => { const d = new Date(); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0'); })()")
        day = pg.evaluate("(() => { const d = new Date(); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); })()")
        rows_m = pg.evaluate("[...document.querySelectorAll('[data-el=stats-periods] tbody tr')].map(t => [...t.children].map(c => c.textContent.trim()))")
        pg.click('[data-act=stats-period][data-period=day]')
        pg.wait_for_timeout(300)
        rows_d = pg.evaluate("[...document.querySelectorAll('[data-el=stats-periods] tbody tr')].map(t => [...t.children].map(c => c.textContent.trim()))")
        # ([3.61.0, Z-STL] up to ten each, the first three shown: those)
        tops = pg.evaluate("Object.fromEntries(['artists', 'instr', 'types'].map(k => [k, [...document.querySelectorAll(`[data-el=stats-top-${k}] li:not([hidden])`)].map(li => li.textContent.replace(/\\s+/g, ' ').trim())]))")
        stored = pg.evaluate("localStorage.getItem('dci-stats-period')")
        print('C) Kacheln:', tiles, '\n   Monate:', rows_m, '| Tage:', rows_d, stored, '\n   Top:', tops)
        results.append(tiles.get('releases') == '1' and tiles.get('rels') == str(n) and tiles.get('newSupp') == '100 % / 0 %' and tiles.get('lvl.release') in ('100 % / 0 %', '0 % / 100 %')
                       and re.match(r'^\d+ % / \d+ %$', tiles.get('lvl.recording', '')) is not None and 'before' not in tiles  # ([Z-SUPPREL] 3.145.0: the levels)
                       and tiles.get('created') == '2'  # ([Z-CREATED] 3.145.0: the two works created in the editor at "Enter edit") and bool(re.match(r'^[\d.,]+ (s|min)', tiles.get('perRelease', ''))) and bool(re.match(r'^[\d.,]+ (s|min)', tiles.get('perRel', '')))
                       and len(rows_m) == 1 and rows_m[0][0] == month and rows_m[0][1] == '1' and rows_m[0][2] == str(n) and rows_m[0][3] == '100 %'
                       and len(rows_d) == 1 and rows_d[0][0] == day and stored == '"day"'
                       and bool(tops['artists'] and tops['instr'] and tops['types']))
        # D) reset all settings: kept, then deleted
        H.open_reset(pg)
        pg.wait_for_timeout(150)
        keep = pg.is_checked('[data-f=reset-keepstats]')
        pg.click('[data-act=reset-do]')
        pg.wait_for_timeout(1200)
        d1 = len(pg.evaluate(STAT_COUNT) or [])
        H.open_reset(pg)
        pg.wait_for_timeout(150)
        pg.uncheck('[data-f=reset-keepstats]')
        pg.click('[data-act=reset-do]')
        pg.wait_for_timeout(1200)
        d2 = len(pg.evaluate(STAT_COUNT) or [])
        print('D) behalten angehakt:', keep, '| danach:', d1, '| ohne Haken:', d2)
        results.append(keep and d1 == 1 and d2 == 0)
        # E) off: no job
        H.open_settings(pg, 'cache')
        pg.wait_for_timeout(300)
        pg.uncheck('[data-el=settings] [data-set=stats-on]')
        pg.wait_for_timeout(200)
        off = pg.evaluate("localStorage.getItem('dci-stats-on')")
        pg.evaluate("document.getElementById('test-enter-edit').click()")
        pg.wait_for_timeout(800)
        job_e = pg.evaluate(f"localStorage.getItem('dci-stat-job:{H.REL}')")
        print('E) aus:', off, '| Auftrag:', job_e)
        results.append(off == 'false' and job_e is None)
        print('Fehler:', errs)
        results.append(not errs)
        pg.close()
        # F) the release page
        rec_gid = H.REC[1]
        found = next((x for x in js_release_of(added)['mediums'][0]['tracks'] if x['recording']['gid'] == rec_gid), None)
        tgt = found['recording']['relationships'][0] if found and found['recording']['relationships'] else {'linkTypeID': 148, 'target': {'gid': H.uid('dddddddd', 1)}}
        job = {'armedAt': 0, 'rec': {'v': 1, 'mbid': H.REL, 'start': 0, 'rel': {'before': 0}, 'src': 'discogs', 'supp': [], 'ocr': None, 'rels': [
            {'k': 'n', 'lt': 'instrument', 'lv': 'recording', 'et': 'artist', 'tg': tgt['target']['gid'], 'tn': 'X', 'i': ['guitar'], 'v': [], 'd': '', 'ds': '', 'rc': 0, 'ac': 0, 'ru': '', 'lk': 'link', 'nw': 0,
             'c': {'on': 'recording', 'src': rec_gid, 'lt': tgt['linkTypeID'], 'tgt': tgt['target']['gid']}},
            {'k': 'n', 'lt': 'instrument', 'lv': 'recording', 'et': 'artist', 'tg': 'nope', 'tn': 'Y', 'i': [], 'v': [], 'd': '', 'ds': '', 'rc': 0, 'ac': 0, 'ru': '', 'lk': 'link', 'nw': 0,
             'c': {'on': 'recording', 'src': rec_gid, 'lt': 1, 'tgt': 'nope'}},
            {'k': 'n', 'lt': 'instrument', 'lv': 'recording', 'et': 'artist', 'tg': tgt['target']['gid'], 'tn': 'Z', 'i': [], 'v': [], 'd': '', 'ds': '', 'rc': 0, 'ac': 0, 'ru': '', 'lk': 'link', 'nw': 0,
             'c': {'on': 'recording', 'src': rec_gid, 'lt': tgt['linkTypeID'], 'tgt': tgt['target']['gid'], 'n0': 1}}]}}
        rp, errs2 = H.open_mb_any(ctx, f'https://musicbrainz.org/release/{H.REL}')
        rp.evaluate("(job) => { job.armedAt = Date.now(); job.rec.start = Date.now() - 60000; localStorage.setItem('dci-stat-job:%s', JSON.stringify(job)); }" % H.REL, job)
        rp.reload()
        rp.wait_for_timeout(16000)
        recs_f = rp.evaluate(STAT_COUNT) or []
        job_f = rp.evaluate(f"localStorage.getItem('dci-stat-job:{H.REL}')")
        print('F) Release-Seite:', [(len(r['rels']), r['ms']) for r in recs_f], '| Auftrag:', job_f, '| Fehler:', errs2)
        results.append(len(recs_f) == 1 and len(recs_f[0]['rels']) == 1 and recs_f[0]['rels'][0]['tn'] == 'X' and 'c' not in recs_f[0]['rels'][0]
                       and 60000 <= recs_f[0]['ms'] < 75000 and job_f is None and not errs2)
        # F2) nothing to look up: at once
        job2 = {'armedAt': 0, 'rec': {'v': 1, 'mbid': H.REL, 'start': 0, 'rel': {'before': 1}, 'src': 'discogs', 'supp': [], 'ocr': None, 'rels': [
            {'k': 's', 'lt': 'instrument', 'lv': 'recording', 'et': 'artist', 'tg': 'g', 'tn': 'S', 'i': [], 'v': [], 'd': 'year', 'ds': 'hand', 'rc': 0, 'ac': 0, 'ru': '', 'lk': 'link', 'nw': 0}]}}
        rp.evaluate("(job) => { job.armedAt = Date.now(); job.rec.start = Date.now() - 1000; localStorage.setItem('dci-stat-job:%s', JSON.stringify(job)); }" % H.REL, job2)
        rp.reload()
        rp.wait_for_timeout(2500)
        recs_f2 = rp.evaluate(STAT_COUNT) or []
        print('F2) ohne Nachschlagbares:', [(len(r['rels']), r['rels'][0]['k']) for r in recs_f2])
        results.append(len(recs_f2) == 2 and any(r['rels'][0]['k'] == 's' for r in recs_f2))
        H.WS_JS_RELEASE.clear()
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


STAT_SEED = """(recs) => new Promise((res) => { const q = indexedDB.open('dci-stats', 1); q.onupgradeneeded = () => q.result.createObjectStore('subs', { keyPath: 'id' });
  q.onsuccess = () => { const tx = q.result.transaction('subs', 'readwrite'); const st = tx.objectStore('subs'); st.clear(); recs.forEach((r) => st.put(r));
    tx.oncomplete = () => res(true); tx.onerror = () => res(false); }; q.onerror = () => res(false); })"""


def stat_rel(k, lt, lv, et, tg, tn, i=(), d='', ds='', lk='', ru='', nw=0):
    return {'k': k, 'lt': lt, 'lv': lv, 'et': et, 'tg': tg, 'tn': tn, 'i': list(i), 'v': [], 'd': d, 'ds': ds, 'rc': 0, 'ac': 0, 'ru': ru, 'lk': lk, 'nw': nw}



def case_stats3192():
    """Credits Importer 3.192.0 (collected items Z-STATBORN, Z-STATNEW): seeded submissions.
    A) The artists' card: "Born" (people, characters) apart from "Founded" (groups, orchestras, choirs), an artist without a type apart.
    B) "Dedications and tributes": on the release group 1, on works 2, tribute 1.
    C) "✨ Answer all": 5 answers, 1 changed by hand (20 %); by kind work 3, suite 2 – one import counted once (its second submission
       not again).
    D) "Helpers used": promotional suggestions offered 4 / taken 3; Compared with MusicBrainz the same 2, a typo only 1, taken anyway 1;
       label pages 2 / links 3 / headquarters 1; "Instruments → release level" 5.
    E) Suites and medleys: parts per suite 2.5."""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        now = pg.evaluate("Date.now()")
        ga = ['aaaaaaaa-0000-4000-8000-0000000001%02d' % k for k in range(1, 5)]
        cache = {ga[0]: ['Person', 'Female', 1930, 1990, 'US', '', now], ga[1]: ['Group', '', 1965, None, 'GB', '', now],
                 ga[2]: ['Choir', '', 1882, None, 'DE', '', now], ga[3]: ['', '', 1971, None, '', '', now]}
        pg.evaluate("(c) => { localStorage.setItem('dci-stats-artists', JSON.stringify(c)); localStorage.setItem('dci-stats-on', 'false'); }", cache)

        def r4(lt, lv, et, tg, tn):
            x = stat_rel('n', lt, lv, et, tg, tn)
            x.update({'rt': [], 'al': 0, 'dy': None})
            return x
        rel = {'title': 'A', 'year': 2001, 'country': 'XW', 'formats': ['CD'], 'labels': [], 'before': 0, 'media': 1, 'rgp': 'Album', 'rgs': [], 'lang': 'eng', 'script': 'Latn', 'lens': []}
        x = {'suites': {'n': 2, 'parts': 5}, 'magic': {'n': 5, 'changed': 1, 'kinds': {'work': 3, 'suite': 2}}, 'promo': {'offered': 4, 'taken': 3},
             'dsup': {'same': 2, 'typo': 1, 'anyway': 1}, 'lc': {'pages': 2, 'links': 3, 'hq': 1}, 'instsAuto': 5}
        rels = [r4('instrument', 'recording', 'artist', ga[0], 'Ann'), r4('producer', 'recording', 'artist', ga[1], 'The Group'), r4('vocal', 'recording', 'artist', ga[2], 'The Choir'),
                r4('producer', 'recording', 'artist', ga[3], 'Who'), r4('dedicated to', 'release_group', 'artist', ga[0], 'Ann'), r4('dedication', 'work', 'artist', ga[0], 'Ann'),
                r4('dedication', 'work', 'artist', ga[1], 'The Group'), r4('tribute', 'release_group', 'artist', ga[1], 'The Group')]
        recs = [{'v': 3, 'id': 'm1:1', 'mbid': 'm1', 'at': now - 1000, 'start': now - 5000, 'ms': None, 'src': 'discogs', 'supp': [], 'rel': rel, 'own': 0, 'ocr': None, 'rels': rels, 'x': x},
                {'v': 3, 'id': 'm1:2', 'mbid': 'm1', 'at': now, 'start': now - 5000, 'ms': None, 'src': 'discogs', 'supp': [], 'rel': rel, 'own': 0, 'ocr': None, 'rels': [], 'x': x}]
        seeded = pg.evaluate(STAT_SEED, recs)
        H.open_dashboard(pg)
        H.settle(pg, 600)
        H.open_stats(pg)
        if pg.locator('[data-act=stats-scope][data-scope=local]').count():
            pg.click('[data-act=stats-scope][data-scope=local]')
        H.settle(pg, 1500)
        CARD = "(k) => (c => c ? [...c.querySelectorAll('h5, li, p')].map(x => x.textContent.replace(/\\s+/g, ' ').trim()) : null)(document.querySelector(`[data-el=stats-${k}]`))"
        a, bd, c, d, e = [pg.evaluate(CARD, k) for k in ('artists', 'dedications', 'magic', 'helpers', 'suites')]
        print('Gesät:', seeded, '\nA)', a, '\nB)', bd, '\nC)', c, '\nD)', d, '\nE)', e)
        ai = a or []
        k = lambda s: ai.index(s) if s in ai else -1
        results.append(k('Born (people, characters)') >= 0 and k('Founded (groups, orchestras, choirs)') > k('Born (people, characters)') and k('Begun, type unknown') > 0
                       and k('1930s 1') in range(k('Born (people, characters)'), k('Founded (groups, orchestras, choirs)'))
                       and k('1960s 1') > k('Founded (groups, orchestras, choirs)') and k('1880s 1') > k('Founded (groups, orchestras, choirs)') and k('1970s 1') > k('Begun, type unknown'))
        results.append(bd == ['dedicated – on the release group 1', 'dedicated – on works 2', 'tribute 1'])
        results.append(c == ['5 answers – 1 of them (20 %) changed by hand before “Enter edit”', 'Works 3', 'Suites 2'])
        results.append(d == ['Promotional texts', 'suggestions offered 4', 'taken 3', 'Compared with MusicBrainz', 'the same 2', 'a typo only 1', 'taken anyway 1',
                             'Label pages prefilled', 'pages 2', 'links 3', 'headquarters 1', 'Instruments → release level', 'entries placed by the switch 5'])
        results.append(bool(e) and 'parts per suite 2.5' in e and not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_stats3258():
    """Credits Importer 3.258.0 (collected items Z-STATLANG, Z-STATASK, Z-STATGATE, Z-STATSPECIAL, Z-STATFOUND2, Z-STATMEMBER, Z-STATFAST, Z-STATPAGE,
    Z-STATORIGIN; rules S686, S687): seeded submissions – two imports of 3.258.0 (m1 with "⚡ Fast", m2 without), one of before (m3).
    A) "Role credits and credited as": translated, by language – Spanish 4, Italian 1; "counted from 3.258.0" in the card's tooltip (m3 has none).
    B) "Decisions": the questions without a number – artwork of an edition 1 yes · 0 no · 1 open, composer in a title 1 · 1 · 0, the same work 2 · 0 · 1.
    C) "Helpers used": "member of band" filled in 2, "＋ member of" opened 1; "⚡ Fast" 1 of 2 imports (50 %), the time per release with it 1 min,
       without 3 min.
    D) "Sources": the texts pasted – BigO 2, Booklet 1. "How the entries were found": chosen from a suggestion of Wikidata 1, by a web link 1.
    E) "The artists of the relationships": [unknown] 2 (of m1 and of m3, before 3.258.0 too), [traditional] 1 (a name in square brackets).
    F) "Lines left out, by reason": "Web page around the credits 6" (its reasons in the tooltip), "a line of the track list 2" as before.
    G) "Developer mode": "Stage" waited in 1 of 2 submissions: 2 times, 5 questions (at most 3 at once).
    H) The rules off (S686, S687): none of these lines; the reasons of the web page each a line of its own."""
    results = []
    UNK = '125ec42a-7229-4250-afc5-e057484327fe'

    def run(off=()):
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            # (Developer mode and the statistics not collecting, before the script starts)
            ctx.add_init_script(script="try { localStorage.setItem('dci-dev', 'true'); localStorage.setItem('dci-stats-on', 'false'); } catch (e) {}")
            H.RULES_OFF = list(off)
            try:
                pg, errs = H.open_mb_edit(ctx, companion=False)
            finally:
                H.RULES_OFF = []
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            now = pg.evaluate("Date.now()")
            rel = {'title': 'A', 'year': 2001, 'country': 'XW', 'formats': ['CD'], 'labels': [], 'before': 0, 'media': 1, 'rgp': 'Album', 'rgs': [], 'lang': 'eng', 'script': 'Latn', 'lens': []}

            def r5(lt, tg, tn, lk=''):
                x = stat_rel('n', lt, 'recording', 'artist', tg, tn, lk=lk)
                x.update({'rt': [], 'al': 0, 'dy': None})
                return x
            base = {'suites': {}, 'works': {}, 'genres': [], 'live': {}, 'gaps': {}, 'decisions': [], 'may': {'yes': 0, 'no': 0, 'open': 0}}
            x1 = dict(base, out={'pageDate': 1, 'releaseTitle': 2, 'link': 1, 'lineage': 1, 'withList': 1, 'tracklist': 2}, v258=1, trl={'es': 3, 'it': 1},
                      asks={'ed': {'y': 1, 'n': 0, 'o': 1}, 'tb': {'y': 1, 'n': 1, 'o': 0}, 'sw': {'y': 2, 'n': 0, 'o': 0}}, member={'filled': 2, 'opened': 0}, fast=1, to=['BigO'])
            x2 = dict(base, out={}, v258=1, trl={'es': 1}, asks={'ed': {'y': 0, 'n': 0, 'o': 0}, 'tb': {'y': 0, 'n': 0, 'o': 0}, 'sw': {'y': 0, 'n': 0, 'o': 1}},
                      member={'filled': 0, 'opened': 1}, fast=0, to=['Booklet', 'BigO'])
            x3 = dict(base, out={})
            mb = lambda k: 'aaaaaaaa-0000-4000-8000-0000000002%02d' % k
            recs = [{'v': 3, 'id': f'{mb(1)}:1', 'mbid': mb(1), 'at': now - 9000, 'start': now - 90000, 'ms': 60000, 'src': 'text', 'supp': [], 'rel': rel, 'own': 0, 'ocr': None,
                     'dev': {'unrec': [], 'dupes': 0, 'gate': {'n': 2, 'q': 5, 'max': 3}}, 'x': x1,
                     'rels': [r5('instrument', UNK, '[unknown]'), r5('producer', 'g-area', 'Brisbane', 'wikidata'), r5('mix', 'g-web', 'Cole', 'web')]},
                    {'v': 3, 'id': f'{mb(2)}:1', 'mbid': mb(2), 'at': now - 8000, 'start': now - 80000, 'ms': 180000, 'src': 'text', 'supp': [], 'rel': rel, 'own': 0, 'ocr': None,
                     'dev': {'unrec': [], 'dupes': 0}, 'x': x2, 'rels': [r5('vocal', 'g-trad', '[traditional]'), r5('producer', 'g-p', 'Pat')]},
                    {'v': 3, 'id': f'{mb(3)}:1', 'mbid': mb(3), 'at': now - 7000, 'start': now - 70000, 'ms': 120000, 'src': 'discogs', 'supp': [], 'rel': rel, 'own': 0, 'ocr': None,
                     'dev': {'unrec': [], 'dupes': 0}, 'x': x3, 'rels': [r5('instrument', UNK, '[unknown]')]}]
            seeded = pg.evaluate(STAT_SEED, recs)
            H.open_dashboard(pg)
            H.settle(pg, 600)
            H.open_stats(pg)
            if pg.locator('[data-act=stats-scope][data-scope=local]').count():
                pg.click('[data-act=stats-scope][data-scope=local]')
            H.settle(pg, 1500)
            CARD = "(k) => (c => c ? [...c.querySelectorAll('h5, li, p')].map(x => x.textContent.replace(/\\s+/g, ' ').trim()) : null)(document.querySelector(`[data-el=stats-${k}]`))"
            out = {k: pg.evaluate(CARD, k) or [] for k in ('credits', 'decisions', 'helpers', 'sources', 'found', 'artists', 'leftout', 'dev-gate')}
            out['pageTip'] = pg.evaluate("(document.querySelector('[data-el=stats-leftout-page]') || {}).title || ''")
            out['since'] = pg.evaluate("(document.querySelector('[data-el=stats-credits] .dci-stats-cardhead') || {}).title || ''")
            out['seeded'] = seeded
            out['errs'] = errs
            b.close()
            return out

    a = run()
    for k, v in a.items():
        print('  ', k, v)
    has = lambda k, *w: all(x in a[k] for x in w)
    results.append(a['seeded'] and has('credits', 'Translated roles and instruments, by language', 'Spanish 4', 'Italian 1') and 'Counted from 3.258.0 on' in a['since'])
    results.append(has('decisions', 'Questions without a number', 'Artwork of an edition 1 yes · 0 no · 1 open', 'Composer named in a title 1 yes · 1 no · 0 open',
                       'One work for the same title 2 yes · 0 no · 1 open'))
    results.append(has('helpers', '“member of band”', 'filled in when creating an artist 2', '“＋ member of” opened 1', '⚡ Fast', '1 of 2 imports (50 %)')
                   and any(x.startswith('Time per release: 1') and 'with it, 3' in x for x in a['helpers']))
    results.append(has('sources', 'Pasted texts, by where they are from', 'BigO 2', 'Booklet 1')
                   and has('found', 'chosen from a suggestion of Wikidata (the area around) 1', 'chosen by a web link of the text 1'))
    results.append(has('artists', 'Special purpose artists', '[unknown] 2', '[traditional] 1'))
    results.append(has('leftout', 'Web page around the credits 6') and not any(x.startswith('the date of the page') for x in a['leftout'])
                   and 'lineage' in a['pageTip'].lower() and a['pageTip'].count(':') == 5)
    results.append(a['dev-gate'][-1:] == ['1 of 2 submissions waited: 2 times, 5 open questions (at most 3 at once)'] and not a['errs'])
    o = run(off=('S686', 'S687'))
    print('H)', {k: o[k] for k in ('credits', 'decisions', 'found', 'artists', 'leftout', 'dev-gate')})
    results.append(not any('3.258.0' in x or 'Special purpose' in x or 'without a number' in x or 'Wikidata' in x for k in ('credits', 'decisions', 'found', 'artists') for x in o[k])
                   and not any('Web page around' in x for x in o['leftout']) and len(o['leftout']) >= 6 and o['dev-gate'] == [] and not o['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_records3195():
    """Credits Importer 3.195.0 (collected item Z-STATTOP, rule S351): seeded submissions of two releases.
    A) The card "Records": the release with the most relationships "Big Release" (5, a link to it), the recording with the most "Rec Two" (3,
       a link, its release), the release with the most artists "Big Release" (3), the longest time "Slow Release" (10 min), the most works
       created at once 4 ("Slow Release"), the day with the most relationships.
    B) Rule S351 off: no card."""
    results = []
    with sync_playwright() as p:
        for off in (False, True):
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            if off:
                ctx.add_init_script("if (/musicbrainz/.test(location.hostname)) localStorage.setItem('dci-rules-off', JSON.stringify(['S351']));")
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            now = pg.evaluate("Date.now()")
            pg.evaluate("() => localStorage.setItem('dci-stats-on', 'false')")
            R1, R2 = 'aaaaaaaa-1111-4000-8000-000000000001', 'aaaaaaaa-1111-4000-8000-000000000002'
            REC1, REC2 = 'bbbbbbbb-1111-4000-8000-000000000001', 'bbbbbbbb-1111-4000-8000-000000000002'

            def r4(lt, lv, et, tg, tn, src=None):
                x = stat_rel('n', lt, lv, et, tg, tn)
                x.update({'rt': [], 'al': 0, 'dy': None})
                if src:
                    x['c'] = {'on': lv, 'src': src, 'lt': 1, 'tgt': tg, 'n0': 0}
                return x
            ga = ['cccccccc-0000-4000-8000-0000000001%02d' % k for k in range(1, 5)]
            rel = lambda title: {'title': title, 'year': 2001, 'country': 'XW', 'formats': ['CD'], 'labels': [], 'before': 0, 'media': 1, 'rgp': 'Album', 'rgs': [], 'lang': 'eng', 'script': 'Latn', 'lens': []}
            big = [r4('instrument', 'recording', 'artist', ga[0], 'A', REC1), r4('instrument', 'recording', 'artist', ga[1], 'B', REC2), r4('instrument', 'recording', 'artist', ga[2], 'C', REC2),
                   r4('producer', 'recording', 'artist', ga[0], 'A', REC2), r4('design', 'release', 'artist', ga[1], 'B', R1)]
            slow = [r4('instrument', 'recording', 'artist', ga[3], 'D', 'bbbbbbbb-1111-4000-8000-000000000009')]
            recs = [{'v': 3, 'id': f'{R1}:1', 'mbid': R1, 'at': now - 86400000, 'start': now - 86400000 - 120000, 'idle': 0, 'ms': 120000, 'src': 'discogs', 'supp': [], 'rel': rel('Big Release'),
                     'own': 0, 'ocr': None, 'rels': big, 'x': {'recTitles': {REC2: 'Rec Two', REC1: 'Rec One'}, 'works': {'linked': 1, 'created': 1, 'pending': 0}}},
                    {'v': 3, 'id': f'{R2}:1', 'mbid': R2, 'at': now, 'start': now - 600000, 'idle': 0, 'ms': 600000, 'src': 'discogs', 'supp': [], 'rel': rel('Slow Release'),
                     'own': 0, 'ocr': None, 'rels': slow, 'x': {'works': {'linked': 4, 'created': 4, 'pending': 0}}}]
            pg.evaluate(STAT_SEED, recs)
            H.open_dashboard(pg)
            H.settle(pg, 600)
            H.open_stats(pg)
            if pg.locator('[data-act=stats-scope][data-scope=local]').count():
                pg.click('[data-act=stats-scope][data-scope=local]')
            H.settle(pg, 1500)
            card = pg.evaluate("""(() => { const c = document.querySelector('[data-el=stats-toprecords]'); return c ? [...c.querySelectorAll('li')].map(li => [li.textContent.replace(/\\s+/g, ' ').trim(),
              [...li.querySelectorAll('a')].map(a => a.getAttribute('href'))]) : null; })()""")
            print('B)' if off else 'A)', card, errs)
            if off:
                results.append(card is None and not errs)
            else:
                c = card or []
                txt = [x[0] for x in c]
                results.append(len(c) == 6 and txt[0] == 'Release with the most relationships Big Release 5' and c[0][1] == [f'/release/{R1}']
                               and txt[1] == 'Recording with the most relationships Rec Two (Big Release) 3' and c[1][1] == [f'/recording/{REC2}', f'/release/{R1}']
                               and txt[2] == 'Release with the most artists Big Release 3' and txt[3].startswith('Longest time on a release Slow Release 10')
                               and txt[4] == 'Most works created at once Slow Release 4' and txt[5].startswith('Day with the most relationships ') and txt[5].endswith(' 5')
                               and not errs)
            b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_statsbutton():
    """Credits Importer 3.39.3 (collected item 189): the statistics with their own button in the head.
    A) The button (a bar chart, "Statistics") right after ⚙ Settings, not pressed; no tab "Statistics" in ⚙ Settings any more – a tab
       "statistics" remembered from before shows "General".
    B) A click: the statistics below the head (their heading, "Collect statistics" – no switch of the developer mode there; [Z-SC]
       (3.40.14) no switch at all: "Collect statistics" in ⚙ Settings → Cache), the button pressed (tinted).
    C) ⚙ Settings opened: the statistics close; the statistics opened again: ⚙ closes. The mapping rules in the dashboard opened: the
       statistics close; the statistics opened: the rules close.
    D) The heading folds them in, the focus on the button.
    (3.40.6) The button in the group of help and settings: Statistics · ⌨ · ⚙ (Z-HB); "this browser only" in the head of the
    statistics, its tooltip says why (Z-ST)."""
    HEAD = """(() => [...document.querySelectorAll('.dci-head .dci-headbtn')].map(b => b.dataset.act))()"""
    STATE = """(() => { const st = document.querySelector('[data-el=stats]'), se = document.querySelector('[data-el=settings]'), r = document.querySelector('[data-el=rules-dock]');
      const btn = document.querySelector('.dci-head [data-act=stats-open]');
      return { stats: !st.hidden, settings: !se.hidden, rules: !!document.querySelector('#dci-rules.dci-rules-docked:not([hidden])'), pressed: btn.getAttribute('aria-expanded'),
        bg: getComputedStyle(btn).backgroundColor, title: btn.title, label: btn.getAttribute('aria-label'), svg: !!btn.querySelector('svg'),
        heading: (st.querySelector('.dci-set-title') || { textContent: '' }).textContent.trim(),
        local: (st.querySelector('.dci-stats-local') || { textContent: '' }).textContent.trim(), localTitle: (st.querySelector('.dci-stats-local') || {}).title || '', switches: [...st.querySelectorAll('[data-set]')].map(x => x.dataset.set),
        tabs: [...se.querySelectorAll('.dci-set-tab')].map(t => t.dataset.topic), tab: (se.querySelector('.dci-set-tab[aria-selected=true]') || { dataset: {} }).dataset.topic }; })()"""
    TINT = 'rgb(236, 235, 246)'
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        ctx.add_init_script("localStorage.setItem('dci-settings-tab', JSON.stringify('statistics'))")
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 600)
        head = pg.evaluate(HEAD)
        a0 = pg.evaluate(STATE)
        H.open_settings(pg)
        a1 = pg.evaluate(STATE)
        print('A) Kopf:', head, '| zu:', {k: a0[k] for k in ('stats', 'pressed', 'title', 'label', 'svg')}, '| Reiter:', a1['tabs'], a1['tab'])
        # (3.40.6, Z-HB) with ⌨ and ⚙ in the group of help and settings: Statistics · ⌨ · ⚙; [3.170.0] (F-HEADCOUNT) Rules · Statistics · Settings
        i = head.index('settings-open') if 'settings-open' in head else -9
        results.append(head[i - 2:i] == ['rules', 'stats-open'] and not a0['stats'] and a0['pressed'] == 'false' and a0['svg'] and a0['label'] == 'Statistics'
                       and a0['title'].startswith('Statistics:') and 'statistics' not in a1['tabs'] and a1['tab'] == 'general')
        # B) and C) – ⚙ is open now: the statistics close it
        pg.click('.dci-head [data-act=stats-open]')
        H.settle(pg, 500)
        b1 = pg.evaluate(STATE)
        print('B) offen:', b1)
        # (3.40.6, Z-ST) "this browser only" in the head of the statistics (Q-au)
        results.append(b1['stats'] and not b1['settings'] and b1['pressed'] == 'true' and b1['bg'] == TINT and b1['heading'] == 'Statistics'
                       and b1['switches'] == [] and b1['local'] == 'this browser only' and b1['localTitle'].startswith('These statistics are kept only in this browser'))
        pg.click('.dci-head [data-act=settings-open]')
        H.settle(pg, 300)
        c1 = pg.evaluate(STATE)
        pg.click('.dci-head [data-act=rules]')
        H.settle(pg, 400)
        c2 = pg.evaluate(STATE)
        pg.click('.dci-head [data-act=stats-open]')
        H.settle(pg, 400)
        c3 = pg.evaluate(STATE)
        pg.click('.dci-head [data-act=rules]')
        H.settle(pg, 400)
        c4 = pg.evaluate(STATE)
        print('C) ⚙:', [c1[k] for k in ('stats', 'settings', 'pressed')], '| Regeln:', [c2[k] for k in ('stats', 'settings', 'rules')],
              '| Statistik:', [c3[k] for k in ('stats', 'rules')], '| Regeln wieder:', [c4[k] for k in ('stats', 'rules', 'pressed')])
        results.append(not c1['stats'] and c1['settings'] and c1['pressed'] == 'false' and c2['rules'] and not c2['stats'] and not c2['settings']
                       and c3['stats'] and not c3['rules'] and c4['rules'] and not c4['stats'] and c4['pressed'] == 'false')
        # D)
        pg.click('.dci-head [data-act=stats-open]')
        H.settle(pg, 300)
        pg.click('[data-el=stats] [data-act=stats-fold]')
        H.settle(pg, 300)
        d1 = pg.evaluate(STATE)
        focus = pg.evaluate("document.activeElement && document.activeElement.dataset.act")
        print('D) gefaltet:', d1['stats'], d1['pressed'], '| Fokus:', focus)
        results.append(not d1['stats'] and d1['pressed'] == 'false' and focus == 'stats-open')
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_statswhere():
    """Credits Importer 3.40.14 (collected item Z-SC): "Collect statistics" in ⚙ Settings → Cache (until 3.40.13 at the top of the
    statistics).
    A) The statistics: no switch; at their top a grey line "Statistics are being collected – switched on and off in ⚙ Settings →
       Cache"; ⚙ Settings → Cache has the box, ticked.
    B) "⚙ Settings → Cache" in that line clicked: the statistics closed, ⚙ Settings open at Cache (remembered), the focus on the box.
    C) Unticked there (stored false, the log says so); the statistics opened again: "Collecting statistics is off – nothing new is
       counted. …".
    D) ↺ of the topic Cache: ticked again (nothing stored).
    [3.61.0, Z-STL] in the head line: "Collecting: on ⚙" (the sentence in its tooltip)."""
    WHERE = "(x => x ? [x.className, x.textContent.replace(/\\s+/g, ' ').trim(), x.title] : null)(document.querySelector('[data-el=stats] [data-el=stats-where]'))"
    BOX = "(b => b ? b.checked : null)(document.querySelector('[data-el=settings] [data-set=stats-on]'))"
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 600)
        H.open_stats(pg)
        H.settle(pg, 400)
        a0 = [pg.evaluate(WHERE), pg.evaluate("document.querySelectorAll('[data-el=stats] [data-set]').length"),
              pg.evaluate("getComputedStyle(document.querySelector('[data-el=stats-where]')).color")]
        print('A)', a0)
        results.append(a0[0] is not None and 'dci-sub' in a0[0][0] and a0[0][1] == 'Collecting: on ⚙'
                       and a0[0][2] == 'Statistics are being collected – switched on and off in ⚙ Settings → Cache' and a0[1] == 0)
        pg.click('[data-el=stats] [data-act=stats-where]')
        H.settle(pg, 400)
        b0 = [pg.evaluate("!document.querySelector('[data-el=stats]').hidden"), pg.evaluate("!document.querySelector('[data-el=settings]').hidden"),
              pg.evaluate("(document.querySelector('[data-el=settings] .dci-set-tab[aria-selected=true]') || {dataset: {}}).dataset.topic"),
              pg.evaluate("localStorage.getItem('dci-settings-tab')"), pg.evaluate("document.activeElement && document.activeElement.dataset.set"), pg.evaluate(BOX)]
        print('B)', b0)
        results.append(b0 == [False, True, 'cache', '"cache"', 'stats-on', True])
        pg.uncheck('[data-el=settings] [data-set=stats-on]')
        H.settle(pg, 300)
        c0 = [pg.evaluate("localStorage.getItem('dci-stats-on')"), [x[9:] for x in pg.locator('#dci-log li').all_inner_texts() if 'Collect statistics' in x][-1:]]
        H.open_stats(pg)
        H.settle(pg, 400)
        c1 = pg.evaluate(WHERE)
        print('C)', c0, c1)
        results.append(c0[0] == 'false' and c0[1] == ['Setting “Collect statistics”: off'] and c1 is not None
                       and c1[1] == 'Collecting: off ⚙' and c1[2] == 'Collecting statistics is off – nothing new is counted. Switched on and off in ⚙ Settings → Cache')
        H.open_settings(pg, 'cache')
        pg.click('[data-el=settings] [data-act=settings-reset][data-topic=cache]')
        H.settle(pg, 400)
        d0 = [pg.evaluate("localStorage.getItem('dci-stats-on')"), pg.evaluate(BOX)]
        print('D)', d0)
        results.append(d0 == [None, True])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_statsmore():
    """Credits Importer 3.38.1 (E8): the further statistics of the tab,
    from three stored submissions of two releases (today, yesterday, three days ago).
    Sources (Discogs, pasted text, text from cover art; with a supplement 1) · how the entries were found (unique: link 2, name 1,
    hand 1, created 1) · dates (3 of 8 = 38 %, day / month / year 1 each, notes 2, by hand 1; the place Zojoji Hall) · levels
    (recording 7, release 1; works linked 1) · the releases at their first submission (1980s, 1990s; CD 2, Vinyl 1; JP, CA; ECM,
    Intakt) · when (7 weekdays, 24 hours; days in a row now 2, longest 2; most in a day 5 yesterday; most for a release 5 "A";
    fastest 24 s per relationship) · instruments (3; first used in 30 days: all; used once: double bass, taishōgoto) · text from
    cover art (1 submission, 2 images, 10 lines, 3 words) · own rules (2; U001: 1)."""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        now = pg.evaluate("Date.now()")
        day = 86400000
        relA = {'title': 'A', 'year': 1985, 'country': 'JP', 'formats': ['CD'], 'labels': ['ECM'], 'before': 0}
        relB = {'title': 'B', 'year': 1993, 'country': 'CA', 'formats': ['CD', 'Vinyl'], 'labels': ['Intakt'], 'before': 3}
        recs = [
            {'v': 1, 'id': 'a:1', 'mbid': 'm1', 'at': now - day, 'start': now - day - 120000, 'ms': 120000, 'src': 'discogs', 'supp': ['bandcamp'], 'rel': relA, 'own': 2, 'ocr': None,
             'rels': [stat_rel('n', 'instrument', 'recording', 'artist', 'g1', 'Jane', ['piano'], 'day', 'notes', 'link', 'R001'),
                      stat_rel('n', 'instrument', 'recording', 'artist', 'g2', 'Joe', ['taishōgoto'], 'year', 'hand', 'search', 'U001'),
                      stat_rel('n', 'recorded at', 'recording', 'place', 'p1', 'Zojoji Hall', lk='link'),
                      stat_rel('s', 'performance', 'recording', 'work', 'w1', 'Song'),
                      stat_rel('n', 'producer', 'release', 'artist', 'g1', 'Jane', lk='link')]},
            {'v': 1, 'id': 'b:2', 'mbid': 'm2', 'at': now, 'start': now - 30000, 'ms': 30000, 'src': 'ocr', 'supp': [], 'rel': relB, 'own': 2,
             'ocr': {'supp': False, 'images': 2, 'lines': 10, 'corrected': 3},
             'rels': [stat_rel('n', 'instrument', 'recording', 'artist', 'g3', 'Ann', ['piano'], 'month', 'notes', 'hand'),
                      stat_rel('n', 'instrument', 'recording', 'artist', 'g4', 'Bob', ['double bass'], lk='created', nw=1)]},
            {'v': 1, 'id': 'b:3', 'mbid': 'm2', 'at': now - 3 * day, 'start': None, 'ms': None, 'src': 'text', 'supp': [], 'rel': relB, 'own': 1, 'ocr': None,
             'rels': [stat_rel('n', 'instrument', 'recording', 'artist', 'g3', 'Ann', ['piano'], lk='hand')]},
        ]
        seeded = pg.evaluate(STAT_SEED, recs)
        H.open_dashboard(pg)
        H.settle(pg, 600)
        H.open_stats(pg)
        H.settle(pg, 600)
        CARDS = """Object.fromEntries([...document.querySelectorAll('.dci-stats-card')].map(c => [c.dataset.el.replace('stats-', ''),
          [...c.querySelectorAll('li, p')].map(x => x.textContent.replace(/\\s+/g, ' ').trim())
            .concat([...c.querySelectorAll('tbody tr')].map(t => `${t.children[0].textContent.trim()} ${t.children[1].textContent.trim()}`))]))"""
        # ([Z-STD] 3.45.0: "Sources" a table – its source and its releases)
        c = pg.evaluate(CARDS)
        cols = pg.evaluate("[...document.querySelectorAll('[data-el=stats-when] .dci-stats-cols')].map(x => x.querySelectorAll('.dci-stats-col').length)")
        yday = pg.evaluate("(() => { const d = new Date(Date.now() - 86400000); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); })()")
        for k, v in c.items():
            print(f'   {k}:', v)
        print('Gesät:', seeded, '| Balken:', cols)
        ok = lambda k, *want: all(w in c.get(k, []) for w in want)
        results.append(seeded and ok('sources', 'Discogs 1', 'pasted text 1', 'text from cover art 1', 'with an added source: 1')
                       and c.get('found') == ['through the link of the source 2', 'by their name 1', 'chosen by hand 1', 'newly created 1'])
        results.append(ok('dates', '38 % with a date (3 of 8)', 'day 1', 'month only 1', 'year only 1', 'found in the notes or the text 2', 'given by hand 1', 'Zojoji Hall 1')
                       and ok('levels', 'Recording 7', 'Release 1', 'works linked: 1'))
        results.append(ok('releases', '1980s 1', '1990s 1', 'CD 2', 'Vinyl 1', 'JP 1', 'CA 1', 'ECM 1', 'Intakt 1'))
        # ([3.61.0, Z-STL] the streaks in one line)
        # ((3.99.0) the submissions of today, yesterday and three days ago: in one week or two (a Monday to Wednesday: two), in one
        # month or two (the 1st to the 3rd) – the runs as the calendar has them)
        import datetime as dt
        td = dt.date.today()
        ds = [td, td - dt.timedelta(1), td - dt.timedelta(3)]
        nw, nm = len({d - dt.timedelta(d.weekday()) for d in ds}), len({(d.year, d.month) for d in ds})
        results.append(cols == [7, 24] and ok('when', f'In a row (now / longest): days 2 / 2 · weeks {nw} / {nw} · months {nm} / {nm}', f'Most in a day: 5 relationships ({yday})', 'Most for a release: 5 relationships (A)',
                                             'Fastest: 24 s per relationship (A, 5 relationships)'))
        results.append(ok('instruments', 'Different instruments: 3', 'First used in the last 30 days: double bass, piano, taishōgoto', 'Used only once (2): double bass, taishōgoto')
                       and ok('ocr', 'submissions with text from cover art: 1', 'images read: 2', 'lines used: 10', 'words changed by hand: 3')
                       and ok('own', 'Own rules now: 2 – relationships from them:', 'U001 1'))
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_statsb10():
    """Credits Importer 3.53.0 (Block 10: Z-STK, Z-WKD, Z-STH, Z-GOF, Z-ALI, Z-RLS, Z-LNG, Z-RDU) – seven submissions of six releases
    seeded, the clock of the page fixed on Wednesday, 2026-06-17 (the 15th, 16th, 17th of June; the 9th and 10th; 15 May; 21 April).
    A) When you work: days in a row now 3, longest 3; weeks (from Monday) now 2, longest 2; months now 3, longest 3; the most active
       weekday by relationships Wednesday (5), by "Enter edit" Tuesday (4).
    B) Role credits and credited as: 60 % (3 of 5 with instruments or vocals), 18 % (2 of 11 – (review) relationships with artists,
       labels, places), found through an alias 13 % (1 of 8 – (review) artists); the role credits used most "lead" 2, "solo" 1;
       "Counted from 3.53.0 on" (records of 3.52.0).
    C) Media and types (each release once, its first record of 3.53.0 – (review) also for a release first submitted with 3.52.0): single
       4, several 2; Album 3, EP 1, Single 1, no primary type 1; Live 3, Compilation 1. Language and script: English 3, German 1,
       [No linguistic content] 1, [Artificial (Other)] 1; Latin 4, not set 1, [Multiple scripts] 1.
    D) Recording lengths: median 3:10 (8 recordings), per release 3:20 (5 releases – the median of each release's median); Average:
       3:06 and 2:56 (remembered).
    E) ⚙ Settings → Cache "Show when you work" off: no weekdays, hours, streaks, most active weekday or "Most in a day" – a line says
       so; the most for a release stays.
    F) "Show “Global”" off (with "Global" chosen before): no "This browser | Global", only this browser, nothing loaded from GitHub;
       (review) the choice "Global" and the copy of the global statistics are not kept."""
    import datetime
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        ctx.clock.set_fixed_time(datetime.datetime(2026, 6, 17, 12, 0, 0))
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        at = lambda *ymdh: pg.evaluate("([y, m, d, h]) => new Date(y, m - 1, d, h).getTime()", list(ymdh))
        rel = lambda title, media, rgp, rgs, lang, script, lens: {'title': title, 'year': 2001, 'country': 'XW', 'formats': ['CD'], 'labels': [], 'before': 0,
                                                                   'media': media, 'rgp': rgp, 'rgs': rgs, 'lang': lang, 'script': script, 'lens': lens}
        rA = rel('A', 2, 'Album', ['Live'], 'eng', 'Latn', [180000, 240000])

        def r3(k, lt, lv, et, tg, tn, i=(), v=(), rc=0, ac=0, rt=(), al=0):
            x = stat_rel(k, lt, lv, et, tg, tn, i)
            x.update({'v': list(v), 'rc': rc, 'ac': ac, 'rt': list(rt), 'al': al})
            return x

        def rec(n, ymd, mbid, relinfo, rels, v=3):
            return {'v': v, 'id': f'{mbid}:{n}', 'mbid': mbid, 'at': at(*ymd, 10), 'start': None, 'ms': None, 'src': 'discogs', 'supp': [], 'rel': relinfo, 'own': 0, 'ocr': None, 'rels': rels}
        recs = [
            rec(1, (2026, 6, 17), 'm1', rA, [r3('n', 'instrument', 'recording', 'artist', 'g1', 'Ann', ['piano'], rc=1, ac=1, rt=['lead'], al=1),
                                             r3('n', 'instrument', 'recording', 'artist', 'g2', 'Bob', ['bass']), r3('n', 'producer', 'release', 'artist', 'g5', 'Cid')]),
            rec(2, (2026, 6, 16), 'm2', rel('B', 1, 'Album', [], 'deu', 'Latn', [200000]), [r3('n', 'vocal', 'recording', 'artist', 'g3', 'Dee', v=['lead vocals'], rc=1, rt=['lead'])]),
            rec(3, (2026, 6, 15), 'm3', rel('C', 1, '', ['Compilation', 'Live'], 'zxx', '', []), [r3('n', 'producer', 'release', 'artist', 'g4', 'Eve'),
                                                                                             r3('n', 'performance', 'recording', 'work', 'w9', 'Song')]),
            rec(4, (2026, 6, 10), 'm4', {'title': 'D', 'year': 1999, 'country': 'XW', 'formats': ['CD'], 'labels': [], 'before': 0},
                [stat_rel('n', 'instrument', 'recording', 'artist', 'g6', 'Fay', ['drums'])], v=2),
            rec(5, (2026, 5, 15), 'm1', rA, [r3('n', 'producer', 'release', 'artist', 'g1', 'Ann')]),
            rec(6, (2026, 4, 21), 'm5', rel('E', 1, 'EP', [], 'eng', 'Latn', [300000, 100000, 200000]), [r3('n', 'instrument', 'recording', 'artist', 'g7', 'Gil', ['guitar'], rc=1, ac=1, rt=['solo'])]),
            rec(7, (2026, 6, 9), 'm6', rel('F', 3, 'Album', ['Live'], 'qaa', 'Qaaa', [150000]), [r3('n', 'producer', 'release', 'artist', 'g8', 'Hal')]),
            # (review) a release first submitted with 3.52.0, then with 3.53.0: counted from its record of 3.53.0
            rec(8, (2026, 6, 9), 'm7', {'title': 'G', 'year': 2000, 'country': 'XW', 'formats': ['CD'], 'labels': [], 'before': 0},
                [stat_rel('n', 'producer', 'release', 'artist', 'g9', 'Ida')], v=2),
            rec(9, (2026, 6, 17), 'm7', rel('G', 1, 'Single', [], 'eng', 'Latn', [120000]), [r3('n', 'producer', 'release', 'artist', 'g10', 'Jon')]),
        ]
        pg.evaluate("localStorage.setItem('dci-stats-scope', JSON.stringify('global'))")
        seeded = pg.evaluate(STAT_SEED, recs)
        H.open_dashboard(pg)
        H.settle(pg, 600)
        pg.evaluate("localStorage.setItem('dci-stats-scope', 'null')")
        H.open_stats(pg)
        H.settle(pg, 300)
        # (the scope remembered as "Global": "This browser" first)
        if pg.locator('[data-act=stats-scope][data-scope=local]').count():
            pg.click('[data-act=stats-scope][data-scope=local]'); H.settle(pg, 400)
        # ((3.65.0, Z-CFT) "Counted from … on" is the tooltip of the card's head: taken with its texts)
        CARD = "(k) => (c => c ? [...c.querySelectorAll('li, p')].map(x => x.textContent.replace(/\\s+/g, ' ').trim()).concat([(c.querySelector('.dci-stats-cardhead[data-since]') || {}).title].filter(Boolean)) : null)(document.querySelector(`[data-el=stats-${k}]`))"
        card = lambda k: pg.evaluate(CARD, k)
        a0 = card('when')
        print('Gesät:', seeded, '\nA)', a0)
        results.append(seeded and all(x in a0 for x in ['In a row (now / longest): days 3 / 3 · weeks 2 / 2 · months 3 / 3',
                                                        'Most active weekday by relationships: Wednesday (5)', 'Most active weekday by “Enter edit”: Tuesday (4)']))
        b0 = card('credits')
        print('B)', b0)
        # ((review) credited as: of artists, labels and places – not the work; an alias: of artists)
        results.append(b0 is not None and all(x in b0 for x in ['With a role credit: 60 % (3 of 5 with instruments or vocals)', 'Credited as: 18 % (2 of 11)',
                                                                  'Entries found through an alias: 13 % (1 of 8)', 'lead 2', 'solo 1', 'Counted from 3.53.0 on – the imports before do not hold it.']))
        c0, c1 = card('media'), card('script')
        print('C)', c0, '|', c1)
        results.append(c0 is not None and all(x in c0 for x in ['single medium 4', 'several media 2', 'Album 3', 'EP 1', 'Single 1', 'no primary type 1', 'Live 3', 'Compilation 1'])
                       and c1 is not None and all(x in c1 for x in ['English 3', 'German 1', '[No linguistic content] 1', '[Artificial (Other)] 1', 'Latin 4', 'not set 1', '[Multiple scripts] 1']))
        d0 = card('lengths')
        pg.click('[data-el=stats-lengths] [data-act=stats-len-view][data-view=mean]'); H.settle(pg, 300)
        d1 = [card('lengths'), pg.evaluate("localStorage.getItem('dci-stats-len')")]
        print('D)', d0, '|', d1)
        # ((review) per release: the median of each release's median too)
        results.append(d0 is not None and 'A recording: 3:10 (8 recordings)' in d0 and 'Per release (its recordings): 3:20 (5 releases)' in d0
                       and 'A recording: 3:06 (8 recordings)' in d1[0] and 'Per release (its recordings): 2:56 (5 releases)' in d1[0] and d1[1] == '"mean"')
        # E) when you work switched off
        H.open_settings(pg, 'cache')
        pg.click('[data-el=settings] [data-set=stats-daily]'); H.settle(pg, 300)
        H.open_stats(pg); H.settle(pg, 300)
        e0 = [card('when'), pg.evaluate("document.querySelectorAll('[data-el=stats-when] .dci-stats-cols').length"), pg.evaluate("localStorage.getItem('dci-stats-daily')")]
        print('E)', e0)
        results.append(e0[1] == 0 and e0[2] == 'false' and not any(('in a row:' in x or 'weekday by' in x or x.startswith('Most in a day')) for x in e0[0])
                       and any(x.startswith('When you work (hours, weekdays, days / weeks / months in a row, the most active weekday, the most in a day) is not shown') for x in e0[0]) and any(x.startswith('Most for a release') for x in e0[0]))
        # F) "Global" switched off
        pg.evaluate("localStorage.setItem('dci-stats-scope', JSON.stringify('global'))")
        H.open_settings(pg, 'cache')
        n0 = len([u for u in H.RAW_REQUESTS if 'global' in u]) if hasattr(H, 'RAW_REQUESTS') else 0
        pg.click('[data-el=settings] [data-set=stats-global-on]'); H.settle(pg, 300)
        H.open_stats(pg); H.settle(pg, 500)
        f0 = [pg.evaluate("document.querySelectorAll('[data-act=stats-scope]').length"), pg.evaluate("!!document.querySelector('.dci-stats-local')"),
              pg.evaluate("!!document.querySelector('[data-el=stats-when]')"), pg.evaluate("localStorage.getItem('dci-stats-global-on')"),
              (len([u for u in H.RAW_REQUESTS if 'global' in u]) if hasattr(H, 'RAW_REQUESTS') else 0) - n0]
        print('F)', f0)
        f1 = [pg.evaluate("localStorage.getItem('dci-stats-scope')"), pg.evaluate("localStorage.getItem('dci-stats-global')")]
        print('   gespeichert:', f1)
        results.append(f0 == [0, True, True, 'false', 0] and f1 == [None, None])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_statsrec():
    """Credits Importer 3.53.0 (Z-RLS, Z-LNG, Z-RDU, Z-ALI): what a submission records of the release and its relationships. The
    release of the harness with a release group "Album" + "Live", the script Latin and lengths for three of its four recordings;
    everything staged, "Enter edit": the record (version 3) holds the number of media (1), "Album", ["Live"], "eng", "Latn", the three
    lengths; each relationship its role credits ("rt") and whether its entry was found through an alias ("al")."""
    results = []
    orig = H.ws_release

    def ws(full=False):
        d = orig(full)
        d['release-group'] = dict(d['release-group'], **{'primary-type': 'Album', 'secondary-types': ['Live']})
        d['text-representation'] = {'language': 'eng', 'script': 'Latn'}
        for m in d['media']:
            for t in m['tracks']:
                if t['position'] != 4:
                    t['recording'] = dict(t['recording'], length=180000 + 1000 * t['position'])
        return d

    H.ws_release = ws
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 800)
        H.stage_click(pg, least=2500)
        pg.evaluate("document.querySelectorAll('.dci-subdlg button').forEach(b => { if (/^no$|nein|not now/i.test(b.textContent.trim())) b.click(); })")
        H.settle(pg, 800)
        added = pg.evaluate("MB.relationshipEditor.state.added.filter(r => r.entity0 && r.entity1).map(r => ({ lt: r.linkTypeID, e0: r.entity0.gid, e1: r.entity1.gid }))")
        H.WS_JS_RELEASE.clear()
        H.WS_JS_RELEASE.update(js_release_of(added))
        pg.evaluate(ENTER_EDIT)
        pg.evaluate("document.getElementById('test-enter-edit').click()")
        H.settle(pg, 2500)
        recs = pg.evaluate(STAT_COUNT) or []
        r = recs[0] if recs else {}
        rel = r.get('rel') or {}
        print('Datensatz:', r.get('v'), {k: rel.get(k) for k in ('media', 'rgp', 'rgs', 'lang', 'script', 'lens')}, '| rt/al:', [(x.get('rt'), x.get('al')) for x in r.get('rels', [])][:4])
        results.append(len(recs) == 1 and r.get('v') == 3 and rel.get('media') == 1 and rel.get('rgp') == 'Album' and rel.get('rgs') == ['Live'] and rel.get('lang') == 'eng'
                       and rel.get('script') == 'Latn' and sorted(rel.get('lens') or []) == [181000, 182000, 183000]
                       and r.get('rels') and all(isinstance(x.get('rt'), list) and x.get('al') in (0, 1) for x in r['rels']))
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_statsart():
    """Credits Importer 3.54.0 (Block 11: Z-AST, Z-PLS).
    A) Seeded: two submissions with five artists, four of them looked up before (a person 1930 – 1990 of Chicago, US; a group 1965 –
       1972 of GB; a person born 1985 in Hamburg; an orchestra founded 1882 in Berlin); collecting switched off (nothing looked up):
       "Artists as MusicBrainz has them: 4 of 5", one not looked up yet; type Person 2, Group 1, Orchestra 1; gender Female 1, Male 1;
       born or founded 1930s, 1960s, 1980s, 1880s; Germany 2, United States 1, United Kingdom 1; Chicago, Hamburg, Berlin; the centuries
       1800–1899 1, 1900–1999 4, 2000–2099 2; posthumous 2 of 3 (by the date of the relationship, else the release's year; (review) a
       relationship with a date from before 3.54.0 – no year in the record – left out). Labels used most ECM 2, Intakt 1 – (review) by
       their MBID: two labels "Twin" are two; places Abbey Road 2.
    B) (review) Collecting on, the statistics opened: the fifth artist looked up in the background of the dashboard ("5 of 5", a woman
       born 1900, not ended: (review) 1900–1999 and 2000–2099 – a person at most 120 years); the begin area a region (ISO 3166-2) is no
       town.
    C) (review) A submission counted (on the editor's page or the release page), a new page of the editor with the import checked:
       its artists looked up then (/ws/2/artist/<gid> without inc), kept with type, gender, years, country and town; an artist kept
       before (Writer Z) not again, none twice; "Delete statistics …" deletes them too."""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        now = pg.evaluate("Date.now()")
        ga = ['aaaaaaaa-0000-4000-8000-0000000000%02d' % k for k in range(1, 6)]
        cache = {ga[0]: ['Person', 'Female', 1930, 1990, 'US', 'Chicago', now], ga[1]: ['Group', '', 1965, 1972, 'GB', '', now],
                 ga[2]: ['Person', 'Male', 1985, None, 'DE', 'Hamburg', now], ga[3]: ['Orchestra', '', 1882, None, 'DE', 'Berlin', now]}
        pg.evaluate("(c) => { localStorage.setItem('dci-stats-artists', JSON.stringify(c)); localStorage.setItem('dci-stats-on', 'false'); }", cache)

        def r4(lt, et, tg, tn, dy=None, d=''):
            x = stat_rel('n', lt, 'recording', et, tg, tn, d=d)
            x.update({'rt': [], 'al': 0, 'dy': dy})
            return x
        old = stat_rel('n', 'instrument', 'recording', 'artist', ga[1], 'The Group', d='year')  # (3.53.0: a date, no "dy")
        rel = {'title': 'A', 'year': 2001, 'country': 'XW', 'formats': ['CD'], 'labels': [], 'before': 0, 'media': 1, 'rgp': 'Album', 'rgs': [], 'lang': 'eng', 'script': 'Latn', 'lens': []}
        recs = [{'v': 3, 'id': 'm1:1', 'mbid': 'm1', 'at': now - 86400000, 'start': None, 'ms': None, 'src': 'discogs', 'supp': [], 'rel': rel, 'own': 0, 'ocr': None,
                 'rels': [r4('instrument', 'artist', ga[0], 'Ann', 1995), r4('producer', 'artist', ga[1], 'The Group'), r4('vocal', 'artist', ga[2], 'Cid', 2020), r4('producer', 'artist', ga[4], 'Dee'),
                          r4('phonographic copyright', 'label', 'l1', 'ECM'), r4('published', 'label', 'l1', 'ECM'), r4('copyright', 'label', 'l2', 'Intakt'),
                          r4('copyright', 'label', 'l3', 'Twin'), r4('copyright', 'label', 'l4', 'Twin'),
                          r4('recorded at', 'place', 'p1', 'Abbey Road'), r4('mixed at', 'place', 'p1', 'Abbey Road')]},
                {'v': 3, 'id': 'm2:2', 'mbid': 'm2', 'at': now, 'start': None, 'ms': None, 'src': 'discogs', 'supp': [], 'rel': dict(rel, title='B'), 'own': 0, 'ocr': None,
                 'rels': [r4('instrument', 'artist', ga[0], 'Ann', 1985), r4('performing orchestra', 'artist', ga[3], 'The Orchestra'), old]}]
        seeded = pg.evaluate(STAT_SEED, recs)
        H.ARTIST_INFO[ga[4]] = {'type': 'Person', 'gender': 'Female', 'life-span': {'begin': '1900', 'ended': False},
                                'begin-area': {'name': 'Bavaria', 'iso-3166-2-codes': ['DE-BY']}, 'area': {'name': 'Germany', 'iso-3166-1-codes': ['DE']}}
        H.open_dashboard(pg)
        H.settle(pg, 600)
        H.open_stats(pg)
        if pg.locator('[data-act=stats-scope][data-scope=local]').count():
            pg.click('[data-act=stats-scope][data-scope=local]')
        H.settle(pg, 1500)
        # ((3.65.0, Z-CFT) "Counted from … on" is the tooltip of the card's head: taken with its texts)
        CARD = "(k) => (c => c ? [...c.querySelectorAll('li, p')].map(x => x.textContent.replace(/\\s+/g, ' ').trim()).concat([(c.querySelector('.dci-stats-cardhead[data-since]') || {}).title].filter(Boolean)) : null)(document.querySelector(`[data-el=stats-${k}]`))"
        mine = lambda: [g for g, q in H.ARTIST_LOOKUPS if 'inc=' not in q]
        a0, a1 = pg.evaluate(CARD, 'artists'), pg.evaluate(CARD, 'labelsplaces')
        print('Gesät:', seeded, '\nA)', a0, '\n  ', a1, '| nachgeschlagen:', mine())
        want = ['Artists as MusicBrainz has them: 4 of 5', '1 not looked up yet – in the background while the dashboard is open (one a second, at most 60 a time)', 'Person 2', 'Group 1', 'Orchestra 1',
                'Female 1', 'Male 1', '1930s 1', '1960s 1', '1980s 1', '1880s 1', 'Germany 2', 'United States 1', 'United Kingdom 1', 'Chicago 1', 'Hamburg 1', 'Berlin 1',
                '1800–1899 1', '1900–1999 4', '2000–2099 2', 'Posthumous: 2 of 3 relationships of artists who had died or broken up (by the date of the relationship, else of the release)']
        print('   fehlt:', [x for x in want if x not in (a0 or [])])
        results.append(seeded and a0 is not None and all(x in a0 for x in want) and a1 == ['ECM 2', 'Intakt 1', 'Twin 1', 'Twin 1', 'Abbey Road 2'] and not mine())
        # B) collecting on: the fifth looked up in the background
        H.open_settings(pg, 'cache')
        pg.click('[data-el=settings] [data-set=stats-on]'); H.settle(pg, 200)
        pg.evaluate("localStorage.removeItem('dci-stats-on')")
        H.open_stats(pg)
        pg.evaluate("document.querySelector('[data-act=stats-period][data-period=day]') && document.querySelector('[data-act=stats-period][data-period=day]').click()")
        H.wait_for(pg, "!!JSON.parse(localStorage.getItem('dci-stats-artists') || '{}')['%s']" % ga[4], 30)
        H.settle(pg, 800)
        b0 = [pg.evaluate("JSON.parse(localStorage.getItem('dci-stats-artists'))['%s']" % ga[4])[:6], pg.evaluate(CARD, 'artists')]
        print('B)', b0)
        results.append(b0[0] == ['Person', 'Female', 1900, None, 'DE', ''] and b0[1] and 'Artists as MusicBrainz has them: 5 of 5' in b0[1]
                       and '1900–1999 5' in b0[1] and '2000–2099 3' in b0[1] and mine() == [ga[4]])
        # C) a submission counted; a new page of the editor: its artists looked up once the import is checked
        bm, ww, wz = H.ARTISTS[3001][0], H.ARTISTS[3007][0], H.ARTISTS[3009][0]
        pg.evaluate("([g, t]) => { const o = JSON.parse(localStorage.getItem('dci-stats-artists')); o[g] = ['Person', '', 1960, null, 'FR', '', t]; localStorage.setItem('dci-stats-artists', JSON.stringify(o)); }", [wz, now])
        H.ARTIST_INFO[bm] = {'type': 'Person', 'gender': 'Male', 'life-span': {'begin': '1950-04-01', 'end': '2010', 'ended': True}, 'country': 'US',
                             'area': {'name': 'United States', 'iso-3166-1-codes': ['US']}, 'begin-area': {'name': 'Memphis'}}
        H.ARTIST_INFO[ww] = {'type': 'Group', 'life-span': {'begin': '1977', 'ended': False}, 'area': {'name': 'Germany', 'iso-3166-1-codes': ['DE']},
                             'begin-area': {'name': 'Germany', 'iso-3166-1-codes': ['DE']}}
        H.stage_click(pg, least=2500)
        pg.evaluate("document.querySelectorAll('.dci-subdlg button').forEach(b => { if (/^no$|nein|not now/i.test(b.textContent.trim())) b.click(); })")
        H.settle(pg, 800)
        added = pg.evaluate("MB.relationshipEditor.state.added.filter(r => r.entity0 && r.entity1).map(r => ({ lt: r.linkTypeID, e0: r.entity0.gid, e1: r.entity1.gid }))")
        H.WS_JS_RELEASE.clear()
        H.WS_JS_RELEASE.update(js_release_of(added))
        pg.evaluate(ENTER_EDIT)
        pg.evaluate("document.getElementById('test-enter-edit').click()")
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /confirmed by MusicBrainz and counted/.test(li.textContent))", 30)
        n0 = len(mine())
        pg2, errs2 = H.open_mb_edit(ctx, companion=False)
        pg2.on('dialog', lambda d: d.accept())
        pg2.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg2)
        H.wait_for(pg2, "(() => { const o = JSON.parse(localStorage.getItem('dci-stats-artists') || '{}'); return !!o['%s'] && !!o['%s']; })()" % (bm, ww), 60)
        H.settle(pg2, 3000)
        kept = pg2.evaluate("JSON.parse(localStorage.getItem('dci-stats-artists') || '{}')")
        looked = mine()[n0:]
        print('C) nachgeschlagen:', len(looked), '| Bass Man:', kept.get(bm, [])[:6], '| Writer W:', kept.get(ww, [])[:6], '| Writer Z:', wz in looked)
        c0 = kept.get(bm, [])[:6] == ['Person', 'Male', 1950, 2010, 'US', 'Memphis'] and kept.get(ww, [])[:6] == ['Group', '', 1977, None, 'DE', ''] \
            and len(looked) == len(set(looked)) and bm in looked and wz not in looked and kept.get(wz, [])[:6] == ['Person', '', 1960, None, 'FR', '']
        H.open_settings(pg2, 'cache')
        pg2.click('[data-el=settings] [data-act=stats-delete]'); H.settle(pg2, 800)
        # ([F-TESTFLAKY] 3.296.0) the stored value itself is waited for – a quiet page does not say that it was written
        H.wait_ok(pg2, "localStorage.getItem('dci-stats-artists') === null", 10)
        gone = pg2.evaluate("localStorage.getItem('dci-stats-artists')")
        print('   gelöscht:', gone)
        results.append(c0 and gone is None)
        print('Fehler:', errs, errs2)
        results.append(not errs and not errs2)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_statsmore2():
    """Credits Importer 3.41.14 (collected items Z-STS, Z-STA, Z-STW, Z-STG, Z-STQ, Z-STL, Z-STV, Z-STC; Q-cv, Q-cw): the cards of
    3.41.14, for everyone (not only in "Developer mode"), from four stored submissions – one of 3.41.13 (v 1) and three of 3.41.14:
    A) "Suites and medleys": suites 2, created in MusicBrainz 1, found in MusicBrainz 1, added by hand 1, their parts 5, medleys split 1,
       "parts" relationships 3 · "Attributes": live 2, additional 1, medley 1, movement 3 · "Works": linked 4, created 1, new in the
       editor 2 · "Genres and styles": Jazz 2 (once a release), Free Jazz 1 · "Decisions": 3 answers – Q012: spoken vocals …, Q002:
       electric guitar 2 · "Live": 2 links, 3 comments · "Gaps closed": 4 role credits, 2 dates, 1 attribute · "Worked together":
       Ann & Bob (2 releases; a pair on one release only is not listed). The cards that need 3.41.14 say "Counted from 3.41.14 on".
       (3.41.15, review) A record with the import's own list of answers counts them once a row (Q002 once, not three times; Q012 "skip
       the role" – a row without a relationship – too): 5 answers.
    B) A real submission (the release of the harness, staged, "Enter edit"): its record is v 2, with x (suites, works, genres, live,
       gaps, (3.41.15) decisions) and the attributes of each relationship (a) – until 3.41.13 none of them; (3.41.15, review) its works
       are the links with recordings it holds (until 3.41.14 the stagings counted)."""
    import re
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        now = pg.evaluate("Date.now()")
        rel = {'title': 'A', 'year': 2020, 'country': 'US', 'formats': ['CD'], 'labels': ['L'], 'before': 0}

        def r2(i, mbid, rels, x):
            return {'v': 2, 'id': f'x:{i}', 'mbid': mbid, 'at': now - i * 1000, 'start': None, 'ms': 1000, 'src': 'discogs', 'supp': [], 'rel': rel, 'own': 0, 'ocr': None, 'x': x, 'rels': rels}

        def rl(tn, tg, a=(), q=(), et='artist', lt='instrument'):
            d = stat_rel('n', lt, 'recording', et, tg, tn)
            d['a'] = list(a)
            d['q'] = [{'q': k, 'a': v} for k, v in q]
            return d
        X = lambda **kw: {'suites': kw.get('suites', {}), 'works': kw.get('works', {}), 'genres': kw.get('genres', []), 'live': kw.get('live', {}), 'gaps': kw.get('gaps', {})}
        recs = [
            {'v': 1, 'id': 'old:1', 'mbid': 'm0', 'at': now - 9000, 'start': None, 'ms': 1000, 'src': 'discogs', 'supp': [], 'rel': rel, 'own': 0, 'ocr': None,
             'rels': [stat_rel('n', 'instrument', 'recording', 'artist', 'g9', 'Zed')]},
            r2(1, 'm1', [rl('Ann', 'g1', ['additional'], [('Q002', 'electric guitar')]), rl('Bob', 'g2'), rl('Cy', 'g3'),
                         rl('Song', 'w1', ['live'], et='work', lt='performance'), rl('Suite', 'w2', ['movement'], et='work', lt='parts'), rl('Suite', 'w2', ['movement'], et='work', lt='parts')],
               X(suites={'n': 1, 'created': 1, 'parts': 3}, works={'linked': 3, 'created': 1, 'pending': 2}, genres=['jazz', 'free jazz'], live={'comments': 2}, gaps={'credits': 3, 'dates': 2})),
            r2(2, 'm2', [rl('Ann', 'g1', q=[('Q002', 'electric guitar')]), rl('Bob', 'g2', q=[('Q012', 'spoken vocals (credited “host”)')]),
                         rl('Song', 'w3', ['live', 'medley'], et='work', lt='performance'), rl('Suite', 'w4', ['movement'], et='work', lt='parts')],
               X(suites={'n': 1, 'found': 1, 'manual': 1, 'parts': 2, 'medleys': 1}, works={'linked': 1}, genres=['jazz'], live={'comments': 1}, gaps={'credits': 1, 'attrs': 1})),
            # the same release again (a supplement): its genres not counted twice
            r2(3, 'm2', [rl('Dee', 'g4')], X(genres=['jazz'])),
            # (3.41.15, review) the import's own list of answers, once a row: one answer of a row of three relationships, one that skipped
            r2(4, 'm3', [rl('Eve', 'g5', q=[('Q002', 'electric guitar')]), rl('Eve', 'g5', q=[('Q002', 'electric guitar')]), rl('Eve', 'g5', q=[('Q002', 'electric guitar')])],
               dict(X(), decisions=[{'q': 'Q002', 'a': 'electric guitar'}, {'q': 'Q012', 'a': 'skip the role'}])),
        ]
        seeded = pg.evaluate(STAT_SEED, recs)
        H.open_dashboard(pg)
        H.settle(pg, 600)
        H.open_stats(pg)
        H.settle(pg, 600)
        # ((3.65.0, Z-CFT) "Counted from … on" is the tooltip of the card's head – no line in the card)
        CARDS = """Object.fromEntries([...document.querySelectorAll('.dci-stats-card')].map(c => [c.dataset.el.replace('stats-', ''),
          [...c.querySelectorAll('li, p')].map(x => x.textContent.replace(/\\s+/g, ' ').trim()).concat([(c.querySelector('.dci-stats-cardhead[data-since]') || {}).title].filter(Boolean))]))"""
        c = pg.evaluate(CARDS)
        nsince = pg.evaluate("document.querySelectorAll('.dci-stats-since').length")
        for k in ('suites', 'attrs', 'works2', 'genres', 'decisions', 'live', 'gaps', 'together'):
            print(f'   {k}:', c.get(k))
        since = 'Counted from 3.41.14 on – the imports before do not hold it.'
        ok = lambda k, *want: all(w in c.get(k, []) for w in want)
        results.append(seeded and ok('suites', 'suites 2', 'created in MusicBrainz 1', 'found in MusicBrainz 1', 'added by hand 1', 'their parts 5', 'medleys split 1', '“parts” relationships 3', since)
                       and ok('attrs', 'movement 3', 'live 2', 'additional 1', 'medley 1', since))
        results.append(ok('works2', 'linked with recordings 4', 'of them created in MusicBrainz’s form 1', 'new works in the relationship editor 2', since)
                       and ok('genres', 'Jazz 2', 'Free Jazz 1', since) and ok('decisions', '5 answers to the questions of the script', 'Q002: electric guitar 3', 'Q012: spoken vocals (credited “host”) 1', 'Q012: skip the role 1')
                       and since not in c.get('decisions', []) and nsince == 0)
        results.append(ok('live', 'recordings linked live with their works 2', 'live comments set 3', since)
                       and ok('gaps', 'role credits added 4', 'dates added 2', 'attributes added to links of recordings and works 1', since)
                       and c.get('together') == ['Ann & Bob 2'])
        # B) a real submission
        H.open_stats(pg)
        pg.evaluate(STAT_SEED, [])
        H.stage_click(pg, least=2500)
        pg.evaluate("document.querySelectorAll('.dci-subdlg button').forEach(b => { if (/^no$|nein|not now/i.test(b.textContent.trim())) b.click(); })")
        H.settle(pg, 800)
        added = pg.evaluate("MB.relationshipEditor.state.added.filter(r => r.entity0 && r.entity1).map(r => ({ lt: r.linkTypeID, e0: r.entity0.gid, e1: r.entity1.gid }))")
        H.WS_JS_RELEASE.clear()
        H.WS_JS_RELEASE.update(js_release_of(added))
        pg.evaluate(ENTER_EDIT)
        pg.evaluate("document.getElementById('test-enter-edit').click()")
        H.settle(pg, 2500)
        recs2 = pg.evaluate(STAT_COUNT) or []
        r = recs2[0] if recs2 else {}
        print('B)', r.get('v'), r.get('x'), [it.get('a') for it in r.get('rels', [])][:6])
        perf = [it for it in r.get('rels', []) if it.get('k') == 'n' and it.get('lt') == 'performance' and it.get('et') == 'work']
        # ((3.42.6, Z-STG2) and the tags of Bandcamp)
        # ([3.53.0] version 3: the release's media, types, language, script and lengths; role credits and aliases)
        results.append(len(recs2) == 1 and r.get('v') == 3 and set((r.get('x') or {}).keys()) == {'suites', 'works', 'genres', 'bcTags', 'live', 'gaps', 'decisions', 'out', 'may', 'magic', 'promo', 'dsup', 'lc', 'instsAuto', 'recTitles',
                                                                                    'v258', 'trl', 'asks', 'member', 'fast', 'v261'}  # ([Z-STATNEW] 3.192.0 the five last; [Z-STATTOP] 3.195.0 recTitles; [3.258.0] S686 the five before; [3.261.0] S693 v261)
                       and (r.get('x') or {}).get('asks') == {'ed': {'y': 0, 'n': 0, 'o': 0}, 'tb': {'y': 0, 'n': 0, 'o': 0}, 'sw': (r.get('x') or {}).get('asks', {}).get('sw')}
                       and (r.get('x') or {}).get('member') == {'filled': 0, 'opened': 0} and (r.get('x') or {}).get('fast') == 0
                       and all(isinstance(it.get('a'), list) for it in r.get('rels', []))
                       # (3.41.15, review) the works from what is submitted: the links of the record, those of new works without a gid
                       and (r.get('x') or {}).get('works') == {'linked': len(perf), 'created': 0, 'pending': len([it for it in perf if not it.get('tg')])} and len(perf) >= 1
                       and isinstance((r.get('x') or {}).get('decisions'), list))
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_stats3131():
    """Credits Importer 3.131.0 (collected item Z-STATS): five more cards, from three stored submissions of 3.131.0.
    A) "Where the relationships come from": Discogs 40 % (2), MusicBrainz 40 % (2), pasted text 20 % (1) (by the first source of each row besides
       MusicBrainz);
       "Lines left out, by reason": a line of the track list 3, the edition 1; "Supplemented instead of new": 40 % (2 of 5), dates added 2,
       of them dates onto links with works 1; "Suggestions that may be confirmed": confirmed 2, declined 1, left open 1; "Remixes and
       commissions": remixers 1, "remix of" 1, commissioned 1.
       (review) A second round of the same import does not count its lines left out and suggestions again.
    B) A real submission: its record has the lines left out and the suggestions (x.out, x.may), each relationship where its row came from (o)."""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        now = pg.evaluate("Date.now()")
        rel = {'title': 'A', 'year': 2020, 'country': 'US', 'formats': ['CD'], 'labels': ['L'], 'before': 0}

        def rl(k, lt, tg, o, f=None, et='artist', lv='recording'):
            d = stat_rel(k, lt, lv, et, tg, 'x')
            d['o'] = o
            if f is not None:
                d['f'] = f
            return d

        def r3(i, rels, out, may, mbid=None, start=None):
            return {'v': 3, 'id': f'y:{i}', 'mbid': mbid or f'm{i}', 'at': now - i * 1000, 'start': start, 'ms': 1000, 'src': 'discogs', 'supp': [], 'rel': rel, 'own': 0, 'ocr': None,
                    'x': {'suites': {}, 'works': {}, 'genres': [], 'live': {}, 'gaps': {}, 'decisions': [], 'out': out, 'may': may}, 'rels': rels}
        recs = [
            r3(1, [rl('n', 'remixer', 'g1', ['dg']), rl('n', 'remix', 'r2', ['mb'], et='recording'), rl('s', 'performance', 'w1', ['dg', 'mb'], ['dates'], et='work')],
               {'tracklist': 2, 'edition': 1}, {'yes': 1, 'no': 1, 'open': 0}, start=now - 9000),
            # (review) a second round of the same import ("Enter edit" again): what it left out and its suggestions not counted again
            r3(3, [], {'tracklist': 2, 'edition': 1}, {'yes': 1, 'no': 1, 'open': 0}, mbid='m1', start=now - 9000),
            r3(2, [rl('n', 'commissioned', 'w2', ['text'], et='label', lv='work'), rl('s', 'instrument', 'g3', ['mb', 'mb'], ['dates'])],
               {'tracklist': 1}, {'yes': 1, 'no': 0, 'open': 1}),
        ]
        seeded = pg.evaluate(STAT_SEED, recs)
        H.open_dashboard(pg)
        H.settle(pg, 600)
        H.open_stats(pg)
        H.settle(pg, 600)
        CARDS = """Object.fromEntries([...document.querySelectorAll('.dci-stats-card')].map(c => [c.dataset.el.replace('stats-', ''),
          [...c.querySelectorAll('li, p')].map(x => x.textContent.replace(/\\s+/g, ' ').trim()).concat([(c.querySelector('.dci-stats-cardhead[data-since]') || {}).title].filter(Boolean))]))"""
        c = pg.evaluate(CARDS)
        for k in ('origins', 'leftout', 'suppl', 'may', 'remixes'):
            print(f'   {k}:', c.get(k))
        ok = lambda k, *want: all(w in c.get(k, []) for w in want)
        results.append(seeded and ok('origins', 'Discogs 40 % (2)', 'pasted text 20 % (1)', 'MusicBrainz 40 % (2)') and ok('leftout', 'a line of the track list 3', 'the edition (no relationship) 1')
                       and ok('suppl', '40 % supplemented (2 of 5 relationships): MusicBrainz had them – the dashboard added to them', 'dates added 2', 'of them dates onto links with works 1')
                       and ok('may', 'confirmed (✓) (50 %) 2', 'declined (✕) (25 %) 1', 'left open (taken as suggested) (25 %) 1')
                       and ok('remixes', 'remixers 1', '“remix of” 1', 'commissioned 1'))
        H.open_stats(pg)
        pg.evaluate(STAT_SEED, [])
        H.stage_click(pg, least=2500)
        pg.evaluate("document.querySelectorAll('.dci-subdlg button').forEach(b => { if (/^no$|nein|not now/i.test(b.textContent.trim())) b.click(); })")
        H.settle(pg, 800)
        added = pg.evaluate("MB.relationshipEditor.state.added.filter(r => r.entity0 && r.entity1).map(r => ({ lt: r.linkTypeID, e0: r.entity0.gid, e1: r.entity1.gid }))")
        H.WS_JS_RELEASE.clear()
        H.WS_JS_RELEASE.update(js_release_of(added))
        pg.evaluate(ENTER_EDIT)
        pg.evaluate("document.getElementById('test-enter-edit').click()")
        H.settle(pg, 2500)
        recs2 = pg.evaluate(STAT_COUNT) or []
        r = recs2[0] if recs2 else {}
        x = r.get('x') or {}
        print('B)', x.get('out'), x.get('may'), [it.get('o') for it in r.get('rels', [])][:5])
        results.append(len(recs2) == 1 and isinstance(x.get('out'), dict) and set((x.get('may') or {}).keys()) == {'yes', 'no', 'open'}
                       and all(isinstance(it.get('o'), list) for it in r.get('rels', [])) and any('dg' in (it.get('o') or []) for it in r.get('rels', [])) and not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_statsgenres():
    """Credits Importer 3.42.6 (collected item Z-STG2; Q-dj, Q-do): "Genres and styles" with Bandcamp's tags.
    A) In Node: the tags of a Bandcamp album page – its tag links without the tag of the artist's place ("Nashville" of "Nashville,
       Tennessee"); without links the "keywords" of its JSON-LD (also without the place).
    B) Three stored submissions – Discogs jazz, free jazz with Bandcamp jazz, ambient; Discogs jazz with Bandcamp ambient, drone; one of
       3.41.14 (genres only): "Combined" first – Jazz 3 (its tooltip "Discogs 3 · Bandcamp 1"; once a release, also when both name it),
       Ambient 2, Drone 1, Free Jazz 1 (3.65.0, Z-GNC: every word capitalised); "Separate": Discogs (Jazz 3, Free Jazz 1) and Bandcamp (Ambient 2, Drone 1, Jazz 1) – remembered
       (dci-stats-genres) when the statistics are shown again; "Combined" again: forgotten (the default)."""
    import json
    import subprocess
    NODE = r"""
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const links = '<div id="band-name-location"><span class="title">Ross McReynolds</span><span class="location secondaryText">Nashville, Tennessee</span></div>'
  + '<div class="tralbumData tralbum-tags tralbum-tags-nu"><span class="tags-inline-label">tags:</span> <a class="tag" href="https://bandcamp.com/discover/ambient">ambient</a>'
  + '<a class="tag" href="https://bandcamp.com/discover/jazz">jazz</a> <a class="tag" href="https://bandcamp.com/discover/nashville">Nashville</a> <a class="tag" href="https://bandcamp.com/discover/new-age">new age</a></div>';
const ld = '<span class="location secondaryText">Berlin, Germany</span><script type="application/ld+json">{"@type":"MusicAlbum","keywords":["drone","Berlin","field recordings","drone"]}</script>';
console.log(JSON.stringify([m.SOURCES.bandcamp.pageTags(links), m.SOURCES.bandcamp.pageTags(ld), m.SOURCES.bandcamp.pageTags('<p>none</p>')]));
"""
    a = json.loads(subprocess.run(['node', '-e', NODE, str(H.ROOT / 'mb-vibecode-credits-importer.user.js')], capture_output=True, text=True, check=True).stdout)
    print('A) Node:', a)
    results = [a == [['ambient', 'jazz', 'new age'], ['drone', 'field recordings'], []]]
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        now = pg.evaluate("Date.now()")
        rel = {'title': 'A', 'year': 2020, 'country': 'US', 'formats': ['CD'], 'labels': ['L'], 'before': 0}

        def r2(i, mbid, x):
            return {'v': 2, 'id': f'x:{i}', 'mbid': mbid, 'at': now - i * 1000, 'start': None, 'ms': 1000, 'src': 'discogs', 'supp': ['bandcamp'], 'rel': rel, 'own': 0, 'ocr': None,
                    'x': {'suites': {}, 'works': {}, 'live': {}, 'gaps': {}, **x}, 'rels': [stat_rel('n', 'instrument', 'recording', 'artist', f'g{i}', 'Ann')]}
        recs = [r2(1, 'm1', {'genres': ['jazz', 'free jazz'], 'bcTags': ['jazz', 'ambient']}), r2(2, 'm2', {'genres': ['jazz'], 'bcTags': ['ambient', 'drone']}),
                r2(3, 'm3', {'genres': ['jazz']})]
        seeded = pg.evaluate(STAT_SEED, recs)
        H.open_dashboard(pg)
        H.settle(pg, 600)
        H.open_stats(pg)
        H.settle(pg, 600)
        CARD = """(() => { const c = document.querySelector('[data-el=stats-genres]'); return { seg: [...c.querySelectorAll('[data-act=stats-genres-view]')].map(x => x.textContent.trim() + (x.getAttribute('aria-pressed') === 'true' ? ' ✓' : '')),
          heads: [...c.querySelectorAll('h5')].map(x => x.textContent.trim()), items: [...c.querySelectorAll('li')].map(x => [x.textContent.replace(/\\s+/g, ' ').trim(), x.title || '']) }; })()"""
        b1 = pg.evaluate(CARD)
        print('B) Combined:', b1)
        results.append(seeded and b1['seg'] == ['Combined ✓', 'Separate'] and not b1['heads']
                       and b1['items'] == [['Jazz 3', 'Discogs 3 · Bandcamp 1'], ['Ambient 2', 'Bandcamp 2'], ['Drone 1', 'Bandcamp 1'], ['Free Jazz 1', 'Discogs 1']])
        pg.click('[data-el=stats-genres] [data-act=stats-genres-view][data-view=separate]')
        H.settle(pg, 500)
        b2 = pg.evaluate(CARD)
        # ([F-TESTFLAKY] 3.296.0) the stored value itself is waited for – a quiet page does not say that it was written
        H.wait_ok(pg, "localStorage.getItem('dci-stats-genres') === '\"separate\"'", 10)
        stored = pg.evaluate("localStorage.getItem('dci-stats-genres')")
        # the statistics closed and shown again
        pg.locator('.dci-head [data-act=stats-open]').evaluate('b => b.click()')
        H.settle(pg, 300)
        H.open_stats(pg)
        H.settle(pg, 600)
        b3 = pg.evaluate(CARD)
        print('   Separate:', b2, '| gespeichert:', stored, '| wieder:', b3['seg'])
        results.append(b2['seg'] == ['Combined', 'Separate ✓'] and b2['heads'] == ['Discogs', 'Bandcamp']
                       and [x[0] for x in b2['items']] == ['Jazz 3', 'Free Jazz 1', 'Ambient 2', 'Drone 1', 'Jazz 1'] and stored == '"separate"' and b3['seg'] == ['Combined', 'Separate ✓'])
        pg.click('[data-el=stats-genres] [data-act=stats-genres-view][data-view=combined]')
        H.settle(pg, 500)
        b4 = pg.evaluate(CARD)
        # ([F-TESTFLAKY] 3.296.0) the stored value itself is waited for – a quiet page does not say that it was written
        H.wait_ok(pg, "localStorage.getItem('dci-stats-genres') === null", 10)
        stored2 = pg.evaluate("localStorage.getItem('dci-stats-genres')")
        print('   Combined wieder:', b4['seg'], stored2)
        results.append(b4['seg'] == ['Combined ✓', 'Separate'] and stored2 is None)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_conngroups():
    """Credits Importer 3.42.0 (collected item Z-CONS; Q-dl): ⚙ Settings → ⓘ Connections in groups, each with its heading – Sources
    (Discogs, Bandcamp, pasted text, images by their address, YouTube) · Websites (MusicBrainz, GitHub, Cover Art Archive) · Tools &
    scripts (Harmony, the companion, the old name, the two scripts of the live comments) · Resources (Tesseract.js, pdf.js) ·
    Userscript managers · Links; by number within a group (until 3.41.15 one list by number)."""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 400)
        H.open_settings(pg, 'connections')
        H.settle(pg, 300)
        g = pg.evaluate("""[...document.querySelectorAll('[data-el=settings] .dci-conn tbody')].map(t => [t.dataset.connGroup, t.querySelector('.dci-conn-group th').textContent.trim(),
          [...t.querySelectorAll('tr[data-conn]')].map(r => r.dataset.conn)])""")
        print('A)', g)
        results.append(g == [['sources', 'Sources', ['X002', 'X003', 'X004', 'X015', 'X017', 'X019', 'X020']],  # ([3.149.0] Wikipedia, Wikidata)
                        ['sites', 'Websites', ['X001', 'X010', 'X013']],
                             ['tools', 'Tools & scripts', ['X005', 'X006', 'X007', 'X011', 'X012']], ['resources', 'Resources', ['X014', 'X016', 'X018']],
                             ['managers', 'Userscript managers', ['X008']], ['links', 'Links', ['X009']]])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_statsdelete():
    """Credits Importer 3.42.0 (collected item Z-DS): "Delete statistics …" in ⚙ Settings → Cache, next to "Collect statistics", with
    the number of submissions counted; the statistics themselves have no button and no word about deleting (until 3.41.15 the button
    was at their bottom). Clicked (asked first): deleted, the number 0 and the button off."""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        now = pg.evaluate("Date.now()")
        rec = {'v': 1, 'id': 'a:1', 'mbid': 'm1', 'at': now, 'start': None, 'ms': 1000, 'src': 'discogs', 'supp': [], 'rel': None, 'own': 0, 'ocr': None,
               'rels': [stat_rel('n', 'instrument', 'recording', 'artist', 'g1', 'Jane', ['piano'])]}
        pg.evaluate(STAT_SEED, [rec, dict(rec, id='a:2')])
        H.open_dashboard(pg)
        H.settle(pg, 500)
        H.open_stats(pg)
        H.settle(pg, 500)
        a0 = [pg.evaluate("!!document.querySelector('[data-el=stats] [data-act=stats-delete]')"), pg.evaluate("/[Dd]elet/.test(document.querySelector('[data-el=stats]').textContent)")]
        H.open_settings(pg, 'cache')
        H.settle(pg, 500)
        a1 = pg.evaluate("[(document.querySelector('[data-el=settings] [data-act=stats-delete]') || {}).textContent || null, (document.querySelector('[data-el=stats-stored]') || {}).textContent || null]")
        pg.click('[data-el=settings] [data-act=stats-delete]'); H.settle(pg, 600)
        a2 = [pg.evaluate("(document.querySelector('[data-el=stats-stored]') || {}).textContent || null"), pg.evaluate("document.querySelector('[data-el=settings] [data-act=stats-delete]').disabled"),
              (lambda x: -1 if x is None else len(x))(pg.evaluate(STAT_COUNT))]
        print('A) in der Statistik:', a0, '| ⚙ Cache:', a1, '| gelöscht:', a2)
        results.append(a0 == [False, False] and a1 == ['Delete statistics …', 'Submissions counted: 2'] and a2 == ['Submissions counted: 0', True, 0])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_statsdev():
    """Credits Importer 3.38.2 (E8): the developer statistics.
    A) A real submission: "Guitar" answered (electric guitar, Q002), a role credit typed by hand (Bass Man) – its record has, per
       relationship, what was changed by hand ("roleCredit" for Bass Man, none for the others – an answer is no change) and the answers;
       and for the import what was not recognized and the duplicates avoided.
    B) [3.38.5] "Developer mode" (⚙ Settings → General) off by default: not shown, no switch of their own; on: from stored submissions – taken over 57 % /
       changed 43 % of 7 (role credit, tracks, date, row added by hand); the rules whose suggestion was changed most (R096 1 of 2,
       R001 1 of 3; a row added by hand is no change of a rule); not recognized (kalimba 2 – once per release –, buddha machine 1);
       the answers (Q002: electric guitar 2 (67 %), acoustic guitar 1 (33 %); no instrument of MusicBrainz: typo 1); duplicates
       avoided 3 (once per release)."""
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
        ROW = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
          const tr = g && g.querySelector('tr.dci-row'); return tr ? tr.dataset.row : null; }"""
        gid = pg.evaluate(ROW, 'Guitar Guy')
        pg.locator(f'tr[data-row="{gid}"] [data-act=instr-pick][data-instr="electric guitar"]').first.click()
        H.settle(pg, 300)
        bid = pg.evaluate(ROW, 'Bass Man')
        pg.fill(f'tr[data-row="{bid}"] [data-f=role-credit]', 'four-string')
        pg.press(f'tr[data-row="{bid}"] [data-f=role-credit]', 'Tab')
        H.settle(pg, 300)
        H.stage_click(pg, least=2500)
        pg.evaluate("document.querySelectorAll('.dci-subdlg button').forEach(b => { if (/^no$|nein|not now/i.test(b.textContent.trim())) b.click(); })")
        H.settle(pg, 800)
        added = pg.evaluate("MB.relationshipEditor.state.added.filter(r => r.entity0 && r.entity1).map(r => ({ lt: r.linkTypeID, e0: r.entity0.gid, e1: r.entity1.gid }))")
        H.WS_JS_RELEASE.clear()
        H.WS_JS_RELEASE.update(js_release_of(added))
        pg.evaluate(ENTER_EDIT)
        pg.evaluate("document.getElementById('test-enter-edit').click()")
        H.settle(pg, 2500)
        recs = pg.evaluate(STAT_COUNT) or []
        rels = recs[0]['rels'] if recs else []
        gg = [r for r in rels if r['tn'] == 'Guitar Guy' and r['lt'] == 'instrument']
        bm = [r for r in rels if r['tn'] == 'Bass Man' and r['lt'] == 'instrument']
        others = [r for r in rels if r not in gg and r not in bm]
        dev = recs[0].get('dev') if recs else None
        print('A) Guitar Guy:', [(r['h'], r['q']) for r in gg], '| Bass Man:', [(r['h'], r['q']) for r in bm], '| andere h:', sorted({tuple(r['h']) for r in others}), '| dev:', dev)
        results.append(bool(gg) and all(r['h'] == [] and r['q'] == [{'q': 'Q002', 'a': 'electric guitar'}] for r in gg)
                       and bool(bm) and all('roleCredit' in r['h'] for r in bm) and all(r['h'] == [] for r in others)
                       and dev is not None and isinstance(dev.get('unrec'), list) and isinstance(dev.get('dupes'), int))
        # B) the switch and the display
        rel = lambda h, ru='', q=(): {'k': 'n', 'lt': 'instrument', 'lv': 'recording', 'et': 'artist', 'tg': 'g', 'tn': 'X', 'i': [], 'v': [], 'd': '', 'ds': '', 'rc': 0, 'ac': 0,
                                       'ru': ru, 'lk': 'link', 'nw': 0, 'h': list(h), 'q': list(q)}
        now = pg.evaluate("Date.now()")
        seed = [
            {'v': 1, 'id': 'a:1', 'mbid': 'm1', 'at': now - 3000, 'start': None, 'ms': None, 'src': 'discogs', 'supp': [], 'rel': None, 'own': 0, 'ocr': None,
             'dev': {'unrec': ['kalimba', 'buddha machine'], 'dupes': 2},
             'rels': [rel([], 'R001'), rel(['roleCredit'], 'R001'), rel(['added']), rel([], 'R096', [{'q': 'Q002', 'a': 'electric guitar'}]), rel([], '', [{'q': 'guess', 'a': 'typo'}])]},
            {'v': 1, 'id': 'a:2', 'mbid': 'm1', 'at': now - 2000, 'start': None, 'ms': None, 'src': 'discogs', 'supp': [], 'rel': None, 'own': 0, 'ocr': None,
             'dev': {'unrec': ['kalimba'], 'dupes': 5}, 'rels': [rel(['tracks', 'date'], 'R096', [{'q': 'Q002', 'a': 'acoustic guitar'}])]},
            {'v': 1, 'id': 'c:3', 'mbid': 'm3', 'at': now - 1000, 'start': None, 'ms': None, 'src': 'discogs', 'supp': [], 'rel': None, 'own': 0, 'ocr': None,
             'dev': {'unrec': ['kalimba'], 'dupes': 1}, 'rels': [rel([], 'R001', [{'q': 'Q002', 'a': 'electric guitar'}])]},
        ]
        pg.evaluate(STAT_SEED, seed)
        H.open_settings(pg, 'cache')
        H.open_stats(pg)
        H.settle(pg, 500)
        # [171] (3.38.5) shown in "Developer mode" (⚙ Settings → General; until 3.38.4 a switch of its own here)
        b0 = pg.evaluate("[!!document.querySelector('.dci-stats-dev'), !!document.querySelector('[data-set=stats-dev]')]")
        H.open_settings(pg, 'general')  # ([Z-SETTABS2] 3.137.0) the switch in General again
        pg.check('.dci-set-pane [data-set=dev-mode]')
        H.settle(pg, 300)
        H.open_stats(pg)
        H.settle(pg, 500)
        stored = pg.evaluate("localStorage.getItem('dci-dev')")
        CARDS = """Object.fromEntries([...document.querySelectorAll('.dci-stats-dev .dci-stats-card')].map(c => [c.dataset.el.replace('stats-dev-', ''),
          [...c.querySelectorAll('li, p, h5')].map(x => x.textContent.replace(/\\s+/g, ' ').trim())]))"""
        c = pg.evaluate(CARDS)
        for k, v in c.items():
            print(f'   {k}:', v)
        print('B) vorher (Abschnitt, Schalter):', b0, '| gespeichert:', stored)
        results.append(b0 == [False, False] and stored == 'true'
                       and c.get('auto') == ['57 % as suggested, 43 % changed by hand (of 7 relationships)', 'role credit 1', 'tracks 1', 'date 1', 'row added by hand 1']
                       and c.get('rules') == ['R096 1 of 2 changed (50 %)', 'R001 1 of 3 changed (33 %)']
                       and c.get('unrec') == ['kalimba 2', 'buddha machine 1']
                       and c.get('answers') == ['No instrument of MusicBrainz', 'a similar instrument (typo) 1 (100 %)', 'Q002', 'electric guitar 2 (67 %)', 'acoustic guitar 1 (33 %)']
                       and c.get('dupes') == ['Relationships MusicBrainz had already, not staged again: 3'])
        print('Fehler:', errs)
        results.append(not errs)
        H.WS_JS_RELEASE.clear()
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_editnote():
    """Credits Importer 3.41.9 (collected item Z-EN; Q-cp), 3.42.0 (Z-EN2, Q-dk: no "None"): the edit note in ⚙ Settings → Staging only.
    A) The footer has no checkbox "edit note" any more (until 3.41.8 "⚙ Options": edit note · fill role credits · ≤ 500 per
       staging); ⚙ Settings → Staging: "Edit note: Full | Simple" (until 3.41.15 also "None"), Full pressed; each option's tooltip
       lists what it writes.
    B) Full, staged: Source, Script, "Done: added … credit relationships from Discogs …" in the edit note; (3.41.15, review) Simple
       chosen then: the block is the simple one at once (until 3.41.14 only at the next staging – "Enter edit" before it sent the full one).
    C) Simple (stored "simple"; the page opened anew), staged: the block of the script is only "Source: …" and "Script: … v…" – no
       "Done:"; the form of a new work: "Source: …" and "Script: …" (no "writers from Discogs credits").
    D) (3.42.0) "none" stored by 3.41.9 – 3.41.15: read as Simple (Simple pressed, the form of a new work with Source and Script); the
       entry skipped before (Bass Man) taken again and staged: the simple block. ↺ of the topic: Full again (nothing stored)."""
    import urllib.parse
    results = []
    NOTE = "document.getElementById('edit-note-text').value"

    def stage(pg):
        H.stage_click(pg, least=3000)
        pg.evaluate("document.querySelectorAll('.dci-subdlg button').forEach(b => { if (/^no$|nein|not now/i.test(b.textContent.trim())) b.click(); })")
        H.settle(pg, 300)

    def work_form(pg):
        # (the first track without a work that offers one: what is staged is remembered for the next page)
        # ([3.52.0] the form is in the menu "＋ New ▾" of the row)
        pg.locator('tr[data-work] [data-act=mx-newmenu]').first.evaluate('b => b.click()'); H.settle(pg, 200)
        pg.locator('tr[data-work] [data-act=work-create]').first.evaluate('b => b.click()')
        pg.wait_for_selector('[data-el=sub]:not([hidden])', timeout=20000)
        url = pg.evaluate("document.querySelector('[data-el=sub-frame]').src")
        pg.click('[data-act=sub-close]'); H.settle(pg, 200)
        return dict(urllib.parse.parse_qsl(urllib.parse.urlparse(url).query))

    def mode(pg, m):
        H.open_settings(pg, 'staging')
        pg.click(f'[data-el=settings] [data-act=edit-note-mode][data-mode={m}]'); H.settle(pg, 200)
        stored = pg.evaluate("localStorage.getItem('dci-edit-note')")
        pg.locator('.dci-head [data-act=settings-open]').evaluate('b => b.click()'); H.settle(pg, 200)
        return stored

    def page(ctx):
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 800)
        return pg, errs
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = page(ctx)
        foot = pg.evaluate("[...document.querySelectorAll('.dci-foot-optlist label')].map(l => l.textContent.trim())")
        H.open_settings(pg, 'staging')
        seg = pg.evaluate("""[...document.querySelectorAll('[data-el=settings] [data-act=edit-note-mode]')].map(b => [b.dataset.mode, b.textContent.trim(), b.getAttribute('aria-pressed'), b.title])""")
        # ([3.170.0] F-TOOLTIPLEN) the tooltips are one sentence; what the edit note holds is behind the ⓘ after the choice
        seg_more = pg.evaluate("""(() => { const b = document.querySelector('[data-el=settings] [data-act=edit-note-mode]'); const i = b && b.closest('.dci-set-ctl, .dci-set-row').querySelector('.dci-set-more'); return i ? i.title : ''; })()""")
        pg.locator('.dci-head [data-act=settings-open]').evaluate('b => b.click()'); H.settle(pg, 200)
        print('A) Fuß:', foot, '| Einstellung:', [x[:3] for x in seg])
        print('   Tooltips:', [x[3].split('\n') for x in seg])
        results.append(foot == ['fill role credits', '≤ 500 per staging'] and [x[:3] for x in seg] == [['full', 'Full', 'true'], ['simple', 'Simple', 'false']]
                       and all(0 < len(x[3]) <= 130 for x in seg) and seg_more.startswith('Full: ') and '\n\nSimple: ' in seg_more
                       and '– Done: ' in seg_more.split('\n\nSimple: ')[0] and '– Not stored in MB: ' in seg_more.split('\n\nSimple: ')[0]
                       and '– Script: its name and version' in seg_more.split('\n\nSimple: ')[1] and '– Done' not in seg_more.split('\n\nSimple: ')[1])
        stage(pg)
        b0 = pg.evaluate(NOTE).splitlines()
        print('B)', b0[:4])
        results.append(b0[0] == 'Source: https://www.discogs.com/release/1234' and b0[1].startswith('Script: MB x Vibecode: Credits Importer v') and any(l.startswith('Done: added ') for l in b0))
        # [Z-SUPPREL] (3.145.0) the levels: the release (MusicBrainz has only its Discogs link) new, the recordings supplemented (MusicBrainz
        # has their drums and their works) – right after "Done:"
        lv = [l for l in b0 if l.startswith(('Supplemented: ', 'New: '))]
        print('B) Ebenen:', lv)
        results.append(len(lv) == 1 and b0.index(lv[0]) == next(i for i, l in enumerate(b0) if l.startswith('Done: ')) + 1
                       and re.search(r'^Supplemented: (?:the release group, )?\d+ of \d+ recordings?\. New: (?:.*)the release\b', lv[0]) is not None)
        st1 = mode(pg, 'simple')
        # (3.41.15, review) the block written follows the setting at once (no new staging needed)
        b1 = pg.evaluate(NOTE).splitlines()
        print('B2) gleich danach:', b1)
        results.append(len(b1) == 2 and b1[0] == 'Source: https://www.discogs.com/release/1234' and b1[1].startswith('Script: '))
        pg.close()
        pg, errs2 = page(ctx)
        key = pg.evaluate("[...document.querySelectorAll('section.dci-group')].find(g => g.querySelector('.dci-gname strong').textContent.trim() === 'Bass Man').querySelector('[data-act=entry-skip]').dataset.skipkey")
        pg.locator(f'[data-act=entry-skip][data-skipkey="{key}"]').evaluate('b => b.click()'); H.settle(pg, 300)
        q1 = work_form(pg)
        stage(pg)
        c0 = pg.evaluate(NOTE).splitlines()
        n1 = q1.get('edit-work.edit_note') or ''
        print('C)', st1, c0, '| Werk:', repr(n1))
        results.append(st1 == '"simple"' and len(c0) == 2 and c0[0] == 'Source: https://www.discogs.com/release/1234' and c0[1].startswith('Script: MB x Vibecode')
                       and n1.split('\n')[0] == 'Source: https://www.discogs.com/release/1234' and n1.split('\n')[1:2] and n1.split('\n')[1].startswith('Script: MB x Vibecode')
                       and 'writers' not in n1)
        # D) "none" of 3.41.9 – 3.41.15 stored: Simple
        pg.evaluate("localStorage.setItem('dci-edit-note', JSON.stringify('none'))")
        pg.close()
        pg, errs3 = page(ctx)
        H.open_settings(pg, 'staging')
        d3 = pg.evaluate("[...document.querySelectorAll('[data-el=settings] [data-act=edit-note-mode]')].map(b => [b.dataset.mode, b.getAttribute('aria-pressed')])")
        pg.locator('.dci-head [data-act=settings-open]').evaluate('b => b.click()'); H.settle(pg, 200)
        q2 = work_form(pg)
        stage(pg)
        d0 = pg.evaluate(NOTE).splitlines()
        H.open_settings(pg, 'staging')
        pg.click('[data-el=settings] [data-act=settings-reset][data-topic=staging]'); H.settle(pg, 300)
        d1 = [pg.evaluate("localStorage.getItem('dci-edit-note')"), pg.evaluate("document.querySelector('[data-el=settings] [data-act=edit-note-mode][aria-pressed=true]').dataset.mode")]
        # ((3.252.0, S653) the reset of the tab switches "Stage with open questions (must)" off too: on again for E, as the harness has it)
        pg.evaluate("document.querySelector('[data-el=settings] [data-f=stage-open-must]').click()")
        n2 = q2.get('edit-work.edit_note') or ''
        print('D)', d3, d0, '| Werk:', repr(n2), '| ↺:', d1)
        results.append(d3 == [['full', 'false'], ['simple', 'true']] and len(d0) == 2 and d0[1].startswith('Script: ')
                       and n2.split('\n')[1:2] and n2.split('\n')[1].startswith('Script: ') and d1 == [None, 'full'])
        # E) (3.43.4, full review P5) "Done:" says what is staged now: Photo Guy's row on "Skip" and staged again (his relationship
        # taken out of the editor) – "added n"; the row back on the release and staged – "added n+1" (until 3.43.3 the note was not
        # written anew after a removal, and its count only ever grew: n+2 then)
        import re as _re
        pg.locator('.dci-head [data-act=settings-open]').evaluate('b => b.click()'); H.settle(pg, 200)
        ROWLEVEL = "(lv) => [...document.querySelectorAll('section.dci-group')].find(g => g.querySelector('.dci-gname strong').textContent.trim() === 'Photo Guy').querySelector('tr.dci-row [data-act=level][data-level=' + lv + ']').click()"
        done = lambda: [l for l in pg.evaluate(NOTE).splitlines() if l.startswith('Done:')]
        num = lambda e: int(_re.search(r'added (\d+) credit', e[0]).group(1)) if e and _re.search(r'added (\d+) credit', e[0]) else None
        pg.evaluate(ROWLEVEL, 'skip'); H.settle(pg, 400)
        stage(pg)
        e1 = done()
        pg.evaluate(ROWLEVEL, 'release'); H.settle(pg, 400)
        stage(pg)
        e2 = done()
        print('E) Photo Guy ausgelassen:', e1, '| wieder dabei:', e2)
        results.append(num(e1) is not None and num(e2) == num(e1) + 1)
        print('Fehler:', errs, errs2, errs3)
        results.append(not errs and not errs2 and not errs3)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_statstime():
    """Credits Importer 3.45.0 (collected item Z-STD; Q-du, Q-el, Q-eo, Q-ep): the time of an import without its pauses, and the times
    per source.
    A) ⚙ Settings → Cache: "Pauses not counted from (seconds)" beside "Collect statistics" (here 2). Imported, 3 s without a click,
       then a click; staged, "Enter edit": the record has the pause (idle ≥ 3 s) and its time without it (work = until "Enter edit"
       minus the pause; ms as before).
    B) Stored records – Discogs: 1 min (2 relationships), 2 min (4, with a Bandcamp supplement), an old one of 5 min (1; no work: its ms);
       Bandcamp: 30 s (3): the card "Sources" per source the releases, the time per release and per relationship and the releases with a
       supplement – Median (the default): Discogs 3 · 2 min 0 s · 30 s · 1 · 2 min 0 s; Bandcamp 1 · 30 s · 10 s; Average: Discogs
       2 min 40 s per release, 2 min 0 s per relationship – remembered (dci-stats-time).
    Review of 3.45.0:
    C) The same page, a pause of 3.4 s – meanwhile the script scrolls (its log, the page) – then straight "Enter edit" (with no other click before it):
       the pause counts (idle ≥ 3 s, the script's scrolling is no work), and the second record counts from the first "Enter edit" on
       (start = its time, idle not the first one's again).
    D) A second round of the first Discogs release (30 s, 1 relationship): the release counts once (Discogs 3, not 4); Median
       2 min 0 s · 30 s; Average 2 min 50 s per release and all the time by all the relationships per relationship (510 s / 8 =
       1 min 4 s, as the tile); "with a supplement: 1" (releases).
    E) The field shows what was stored: 100000 → 86400."""
    # ([3.280.0] the fixed waits kept here: the case times what it tests, or waits for another tab)
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.evaluate("localStorage.setItem('dci-stats-idle', '2')")
        pg.reload(); pg.add_script_tag(content=H.MAIN)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.open_settings(pg, 'cache')
        field = pg.evaluate("(() => { const on = document.querySelector('[data-el=settings] [data-set=stats-on]'); const f = document.querySelector('[data-el=settings] [data-set=stats-idle]'); if (!on || !f) return null; const rows = [...document.querySelectorAll('[data-el=settings] .dci-set-row, [data-el=settings] li, [data-el=settings] p')]; return [f.value, on.compareDocumentPosition(f) & 4 ? 'after' : 'before']; })()")
        IDLE = '[data-el=settings] [data-set=stats-idle]'
        pg.fill(IDLE, '100000'); pg.dispatch_event(IDLE, 'change'); pg.wait_for_timeout(200)
        norm = [pg.eval_on_selector(IDLE, 'e => e.value'), pg.evaluate("localStorage.getItem('dci-stats-idle')")]
        pg.fill(IDLE, '2'); pg.dispatch_event(IDLE, 'change'); pg.wait_for_timeout(200)
        print('E) Feld nach 100000:', norm)
        results.append(norm == ['86400', '86400'])
        H.open_settings(pg, 'cache')
        pg.wait_for_timeout(3200)  # a pause (no click, no key, no scrolling)
        H.stage_click(pg, least=2500)
        pg.evaluate("document.querySelectorAll('.dci-subdlg button').forEach(b => { if (/^no$|nein|not now/i.test(b.textContent.trim())) b.click(); })")
        pg.wait_for_timeout(800)
        added = pg.evaluate("MB.relationshipEditor.state.added.filter(r => r.entity0 && r.entity1).map(r => ({ lt: r.linkTypeID, e0: r.entity0.gid, e1: r.entity1.gid }))")
        H.WS_JS_RELEASE.clear()
        H.WS_JS_RELEASE.update(js_release_of(added))
        pg.evaluate(ENTER_EDIT)
        pg.evaluate("document.getElementById('test-enter-edit').click()")
        pg.wait_for_timeout(2500)
        recs = pg.evaluate(STAT_COUNT) or []
        r0 = recs[0] if recs else {}
        print('A) Feld:', field, '| Datensatz: idle', r0.get('idle'), 'work', r0.get('work'), 'ms', r0.get('ms'))
        results.append(field == ['2', 'after'] and r0.get('idle', 0) >= 3000 and r0.get('work') is not None and r0.get('ms') is not None and r0['work'] <= r0['ms'] - 3000)
        # C) a pause with the script's scrolling, then straight "Enter edit"
        pg.wait_for_timeout(1700)
        scrolled = pg.evaluate("""(() => { let n = 0; const on = () => { n++; }; document.addEventListener('scroll', on, true);
          document.querySelectorAll('#dci-log *, #dci-overlay *').forEach((el) => { if (el.scrollHeight > el.clientHeight + 5) { el.scrollTop = el.scrollTop > 0 ? 0 : 40; } });
          window.scrollBy(0, window.scrollY > 0 ? -60 : 60); document.body.click();
          return new Promise((res) => setTimeout(() => { document.removeEventListener('scroll', on, true); res(n); }, 200)); })()""")
        pg.wait_for_timeout(1500)
        pg.evaluate("document.getElementById('test-enter-edit').click()")
        pg.wait_for_timeout(2500)
        recs = sorted(pg.evaluate(STAT_COUNT) or [], key=lambda r: r.get('at', 0))
        r1 = recs[1] if len(recs) > 1 else {}
        arm0 = int(str(r0.get('id', ':0')).split(':')[-1] or 0)
        print('C) Skript-Scrolls:', scrolled, '| zweiter Datensatz: start', r1.get('start'), '(erstes Enter edit', arm0, ') idle', r1.get('idle'), 'work', r1.get('work'))
        results.append(scrolled > 0 and r1.get('start') == arm0 and 3000 <= r1.get('idle', 0) <= int(str(r1.get('id', ':0')).split(':')[-1] or 0) - arm0 and r1.get('work') is not None and r1['work'] < 2000)
        # B) stored records (a fresh browser context: its own database)
        ctx2 = H.new_context(b)
        pg, errs2 = H.open_mb_edit(ctx2, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        errs = errs + errs2
        now = pg.evaluate("Date.now()")
        rel = {'title': 'A', 'year': 2020, 'country': 'US', 'formats': ['CD'], 'labels': ['L'], 'before': 0}

        def rec(i, src, n, work=None, ms=None, supp=(), mbid=None):
            r = {'v': 2, 'id': f't:{i}', 'mbid': mbid or f'm{i}', 'at': now - i * 1000, 'start': now - 9999999, 'ms': ms if ms is not None else (work or 0) + 5000, 'src': src, 'supp': list(supp),
                 'rel': rel, 'own': 0, 'ocr': None, 'x': {'suites': {}, 'works': {}, 'live': {}, 'gaps': {}}, 'rels': [stat_rel('n', 'instrument', 'recording', 'artist', f'g{i}{k}', 'Ann') for k in range(n)]}
            if work is not None:
                r['work'] = work
            return r
        recs = [rec(1, 'discogs', 2, work=60000), rec(2, 'discogs', 4, work=120000, supp=['bandcamp']), rec(3, 'discogs', 1, ms=300000), rec(4, 'bandcamp', 3, work=30000),
                rec(5, 'discogs', 1, work=30000, mbid='m1')]
        seeded = pg.evaluate(STAT_SEED, recs)
        H.open_dashboard(pg)
        pg.wait_for_timeout(600)
        H.open_stats(pg)
        pg.wait_for_timeout(700)
        TABLE = "[...document.querySelectorAll('[data-el=stats-sources] .dci-stats-srct tbody tr')].map(t => [...t.children].map(c => c.textContent.replace(/\\s+/g, ' ').trim()))"
        b1 = pg.evaluate(TABLE)
        pg.click('[data-el=stats-sources] [data-act=stats-time-view][data-view=mean]')
        pg.wait_for_timeout(500)
        b2 = pg.evaluate(TABLE)
        stored = pg.evaluate("localStorage.getItem('dci-stats-time')")
        supp = pg.evaluate("(() => { const p = document.querySelector('[data-el=stats-sources] p.dci-sub'); return p ? p.textContent.trim() : null; })()")
        print('B/D) Median:', b1, '| Durchschnitt:', b2, '| gespeichert:', stored, '|', supp, '| Fehler:', errs)
        results.append(seeded and b1 == [['Discogs', '3', '2 min 0 s', '30 s', '1 · 2 min 0 s'], ['Bandcamp', '1', '30 s', '10 s', '–']]
                       and b2[0][:4] == ['Discogs', '3', '2 min 50 s', '1 min 4 s'] and stored == '"mean"' and supp == 'with an added source: 1' and not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_statsdur():
    """Credits Importer 3.65.0 (collected item Z-DUR, rule S095): the times without the time of creating new entries.
    A) "Create artist …" for "Nobody Known", 1.5 s until MusicBrainz shows the new artist (the entry linked): the record of "Enter edit"
       holds that time (cr ≥ 1.5 s, at most its work time).
    B) Stored records (1 min with 20 s of creating, 2 relationships; 2 min without, 4): "Without new entries" first – time per release
       1 min 20 s, per relationship 27 s; "With new entries" – 1 min 30 s and 30 s, remembered (dci-stats-dur); the card "Sources" too.
    C) "Global" has no such switch; rule S095 off: no switch, the times with everything (as before)."""
    results = []
    orig = H.discogs_release
    NEW = H.uid('dddddddd', 78)

    def rel():
        d = orig()
        d['extraartists'] += [{'name': 'Nobody Known', 'anv': '', 'role': 'Vocals', 'tracks': '', 'id': 3999, 'join': ''}]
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
            key = pg.evaluate("[...document.querySelectorAll('section.dci-group')].find(g => g.querySelector('.dci-gname strong').textContent === 'Nobody Known').dataset.group")
            pg.locator(f'section.dci-group[data-group="{key}"] [data-act=artist-create]').evaluate('b => b.click()')
            pg.wait_for_selector('[data-el=sub]:not([hidden])', timeout=20000)
            H.settle(pg, 1500)
            pg.evaluate(f"document.querySelector('[data-el=sub-frame]').src = 'https://musicbrainz.org/artist/{NEW}'")
            H.settle(pg, 2600)
            H.stage_click(pg, least=2500)
            pg.evaluate("document.querySelectorAll('.dci-subdlg button').forEach(b => { if (/^no$|nein|not now/i.test(b.textContent.trim())) b.click(); })")
            H.settle(pg, 800)
            added = pg.evaluate("MB.relationshipEditor.state.added.filter(r => r.entity0 && r.entity1).map(r => ({ lt: r.linkTypeID, e0: r.entity0.gid, e1: r.entity1.gid }))")
            H.WS_JS_RELEASE.clear()
            H.WS_JS_RELEASE.update(js_release_of(added))
            pg.evaluate(ENTER_EDIT)
            pg.evaluate("document.getElementById('test-enter-edit').click()")
            H.settle(pg, 2500)
            recs = pg.evaluate(STAT_COUNT) or []
            r0 = recs[0] if recs else {}
            print('A) Datensatz: cr', r0.get('cr'), 'work', r0.get('work'), '| Fehler:', errs)
            results.append(r0.get('cr', 0) >= 1500 and r0.get('work') is not None and r0['cr'] <= r0['work'] and not errs)
            # B) stored records (a fresh context)
            ctx2 = H.new_context(b)
            pg, errs2 = H.open_mb_edit(ctx2, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            now = pg.evaluate("Date.now()")
            rl = {'title': 'A', 'year': 2020, 'country': 'US', 'formats': ['CD'], 'labels': ['L'], 'before': 0}

            def rec(i, n, work, cr=0):
                r = {'v': 3, 'id': f't:{i}', 'mbid': f'm{i}', 'at': now - i * 1000, 'start': now - 9999999, 'ms': work + 5000, 'work': work, 'src': 'discogs', 'supp': [],
                     'rel': rl, 'own': 0, 'ocr': None, 'x': {'suites': {}, 'works': {}, 'live': {}, 'gaps': {}}, 'rels': [stat_rel('n', 'instrument', 'recording', 'artist', f'g{i}{k}', 'Ann') for k in range(n)]}
                if cr:
                    r['cr'] = cr
                return r
            pg.evaluate(STAT_SEED, [rec(1, 2, 60000, cr=20000), rec(2, 4, 120000)])
            H.open_dashboard(pg)
            H.settle(pg, 600)
            H.open_stats(pg)
            H.settle(pg, 600)
            TILES = """(() => ({ rel: (document.querySelector('[data-stat=perRelease] .dci-stats-num') || {}).textContent, per: (document.querySelector('[data-stat=perRel] .dci-stats-num') || {}).textContent,
              seg: [...document.querySelectorAll('[data-act=stats-dur]')].map(b => b.textContent.trim() + (b.getAttribute('aria-pressed') === 'true' ? ' ✓' : '')),
              src: [...document.querySelectorAll('[data-el=stats-sources] .dci-stats-srct tbody tr')].map(t => [...t.children].map(c => c.textContent.replace(/\\s+/g, ' ').trim()).slice(2, 4)) }))()"""
            b1 = pg.evaluate(TILES)
            pg.click('[data-act=stats-dur][data-view=with]')
            H.settle(pg, 400)
            b2 = pg.evaluate(TILES)
            # ([F-TESTFLAKY] 3.296.0) the stored value itself is waited for – a quiet page does not say that it was written
            H.wait_ok(pg, "localStorage.getItem('dci-stats-dur') === '\"with\"'", 10)
            stored = pg.evaluate("localStorage.getItem('dci-stats-dur')")
            print('B) ohne:', b1, '| mit:', b2, '| gespeichert:', stored)
            # (per release: (40 s + 120 s) / 2 = 1 min 20 s; per relationship: 160 s / 6 = 27 s – with: 180 s / 2, 180 s / 6)
            results.append(b1['seg'] == ['Without new entries ✓', 'With new entries'] and b1['rel'] == '1 min 20 s' and b1['per'] == '27 s'
                           and b2['rel'] == '1 min 30 s' and b2['per'] == '30 s' and stored == '"with"' and b2['seg'] == ['Without new entries', 'With new entries ✓']
                           and b1['src'] != b2['src'])
            # C) Global: no switch; the rule off: none either, the times with everything
            pg.click('[data-act=stats-dur][data-view=without]')
            H.settle(pg, 300)
            pg.click('[data-el=stats] [data-act=stats-scope][data-scope=global]')
            H.settle(pg, 600)
            c1 = pg.locator('[data-act=stats-dur]').count()
            pg.click('[data-el=stats] [data-act=stats-scope][data-scope=local]')
            H.settle(pg, 300)
            pg.evaluate("localStorage.setItem('dci-rules-off', JSON.stringify(['S095']))")
            pg.reload(); pg.add_script_tag(content=H.MAIN)
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.settle(pg, 500)
            H.open_stats(pg)
            H.settle(pg, 600)
            c2 = pg.evaluate(TILES)
            print('C) Global-Schalter:', c1, '| Regel aus:', c2)
            results.append(c1 == 0 and c2['seg'] == [] and c2['rel'] == '1 min 30 s' and not errs2)
            b.close()
    finally:
        H.discogs_release = orig
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_globalgroups():
    """Credits Importer 3.65.0 (collected item Z-GLB): "Global" as "This browser".
    A) The head in one line: ⓘ (its texts: all users, only numbers; "Fold all" / "Open all"), "Dump of 2026-11-08", "Load again".
    B) The groups Overview (over time, the lists), Who (credits, artists), Releases (media, script, lengths) – each folds.
    C) A list of more than four (six versions): the first three, "+ 3 more" shows the rest.
    D) "Fold all": every card of Global folded – (review) those of "This browser" not (Global folds by keys of its own, "g:…")."""
    results = []
    PATH = '/proto-beep/MBvibecode/stats/stats/mb-vibecode-credits-importer-global.json'
    data = {'script': 'MB x Vibecode: Credits Importer', 'dump': '20261108-002222', 'totals': {'edits': 10, 'submissions': 2, 'editors': 1},
            'by_month': {'2026-11': {'edits': 10, 'submissions': 2, 'editors': 1}},
            'by_version': {f'3.6{k}.0': {'edits': k + 1} for k in range(6)}, 'by_source': {'discogs': 2},
            'credits': {'credited_as': {'n': 1, 'of': 4}}, 'core': {
                'dump': '20261108-002222', 'artists': {'n': 3, 'of': 4, 'types': {'Person': 2}, 'genders': {}, 'decades': {}, 'countries': {}, 'towns': {}, 'centuries': {}, 'posthumous': {'n': 0, 'of': 0}},
                'releases': {'n': 2, 'media': {'single': 2}, 'rg_primary': {'Album': 2}, 'rg_secondary': {}, 'languages': {'eng': 2}, 'scripts': {'Latn': 2}},
                'lengths': {'recordings': 2, 'median_ms': 150000, 'mean_ms': 150000.0}, 'role_credits': {'n': 2, 'of': 5}}}
    H.RAW_GITHUB[PATH] = json.dumps(data)
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.open_stats(pg)
        pg.click('[data-act=stats-scope][data-scope=global]')
        H.wait_for(pg, "!!document.querySelector('[data-el=stats-global-core]')", 20)
        head = pg.evaluate("""(() => { const h = document.querySelector('.dci-stats-head [data-el=stats-headline]');
          return h ? { info: !!h.querySelector('[data-act=stats-info]'), where: (h.querySelector('[data-el=stats-global-head]') || {}).textContent, reload: !!h.querySelector('[data-act=stats-global-reload]') } : null; })()""")
        pg.click('[data-el=stats-headline] [data-act=stats-info]')
        H.settle(pg, 300)
        pop = pg.evaluate("(() => { const x = document.querySelector('[data-el=stats-info]'); return x ? [x.textContent.includes('All users of the script'), !!x.querySelector('[data-act=stats-fold-all]')] : null; })()")
        print('A)', head, pop)
        results.append(head and head['info'] and head['reload'] and 'Dump of 2026-11-08' in head['where'] and pop == [True, True])
        groups = pg.evaluate("[...document.querySelectorAll('[data-el=stats-global-core] .dci-stats-group')].map(g => [g.dataset.group, [...g.querySelectorAll('.dci-stats-card')].map(c => c.dataset.card)])")
        print('B)', groups)
        # ((review) folded by keys of their own: "g:…")
        results.append(groups == [['g:overview', []], ['g:who', ['g:credits', 'g:artists']], ['g:releases', ['g:media', 'g:script', 'g:lengths']]])
        ver = lambda: pg.evaluate("[...document.querySelectorAll('[data-el=stats-global-versions] li')].filter(li => !li.hidden).length")
        c0 = ver()
        more = pg.evaluate("(() => { const b = document.querySelector('[data-el=stats-global-core] [data-act=stats-list-more]'); return b ? b.textContent.trim() : null; })()")
        pg.click('[data-el=stats-global-core] [data-act=stats-list-more]')
        H.settle(pg, 300)
        c1 = ver()
        print('C)', c0, more, c1)
        results.append(c0 == 3 and more == '+ 3 more' and c1 == 6)
        # (ⓘ is still open: its "Fold all")
        pg.click('[data-el=stats-info] [data-act=stats-fold-all]')
        H.settle(pg, 400)
        folded = pg.evaluate("[...document.querySelectorAll('[data-el=stats-global-core] .dci-stats-card')].map(c => c.classList.contains('dci-stats-folded'))")
        # ((review) "This browser" keeps its cards open
        pg.click('[data-el=stats] [data-act=stats-scope][data-scope=local]')
        H.settle(pg, 400)
        local = pg.evaluate("[...document.querySelectorAll('.dci-stats-card')].filter(c => c.classList.contains('dci-stats-folded')).length")
        print('D)', folded, '| This browser gefaltet:', local, errs)
        results.append(folded and all(folded) and local == 0 and not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


# [Z-DM] (3.46.0) the texts of a part with their contrast to their background (below 3: listed)
CONTRAST = """(sel) => { const lum = (c) => (c.match(/[\\d.]+/g) || ['255', '255', '255']).slice(0, 3).map(Number).map((x) => x / 255).map((v) => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
  const L = (c) => { const [r, g, b] = lum(c); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  const bgOf = (el) => { for (let e = el; e; e = e.parentElement) { const b = getComputedStyle(e).backgroundColor; const m = b.match(/[\\d.]+/g); if (m && (m.length < 4 || Number(m[3]) > 0.5)) return b; } return 'rgb(255, 255, 255)'; };
  const root = document.querySelector(sel); const bad = []; let n = 0;
  root.querySelectorAll('*').forEach((el) => { if (!el.offsetParent) return; if (![...el.childNodes].some((t) => t.nodeType === 3 && t.textContent.trim())) return;
    const cs = getComputedStyle(el); if (cs.visibility === 'hidden' || Number(cs.opacity) < 0.6) return; n++;
    const a = L(cs.color) + 0.05; const b = L(bgOf(el)) + 0.05; const r = Math.max(a, b) / Math.min(a, b);
    if (r < 3) bad.push([Math.round(r * 100) / 100, el.className, el.textContent.trim().slice(0, 30)]); });
  return { n, bad }; }"""
# the computed colours of every element of the dashboard (to compare the light theme with and without the dark stylesheet)
COLORS = """() => [...document.querySelectorAll('#dci-overlay *, #dci-pagebar *')].map((el) => { const cs = getComputedStyle(el); return [cs.color, cs.backgroundColor, cs.borderTopColor, cs.outlineColor].join('|'); }).join(';')"""


def case_theme():
    """Credits Importer 3.46.0 (collected item Z-DM; Q-eb, Q-ed, Q-ee, Q-em): the dark theme.
    A) By default (the system light): ⚙ Appearance – "Theme as a window" Auto, "Theme in the page" Light; nothing dark; the light
       theme as before (every colour of the dashboard and the page bar the same with and without the dark stylesheet).
    B) As a window: Dark → the dashboard (a window) dark – its ground dark, no text below a contrast of 3 –, the page bar light; the
       colours of the levels lighter, their ink dark; stored.
    C) In the page: the dashboard light (the page: Light); the page Dark → it and the page bar dark.
    D) The page Auto: follows the system while it changes (dark → dark, light → light).
    E) "Colours of their own for the dark theme": the pickers begin with the lighter colours; a colour chosen → on the dashboard and
       stored (dci-level-palette-dark); ↺ → made from the light ones again.
    F) "Defaults of this topic": the themes as by default, nothing dark.
    Review of 3.46.0:
    G) The dark stylesheet only once a part is dark (none before), switched off when none is; after dark and back every colour of the
       dashboard as at the start; each rule of it read by the browser (as many as written); the flash of a chip has dark keyframes.
    H) White text on a text colour as its ground (the mark of the best match, "Apply" under the pointer): contrast ≥ 3 in the dark.
    I) The tags beside the pickers of the dark theme in their dark colours, also with the dashboard light.
    J) "Reset all settings": no colours of their own for the dark theme any more (dark again: the lighter colours)."""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        DK = "[...document.documentElement.classList].filter(c => c.startsWith('dci-dk-'))"
        PRESSED = "(w) => [...document.querySelectorAll(`[data-el=settings] [data-el=theme-${w}] button[aria-pressed=true]`)].map(b => b.dataset.theme)"
        GROUND = "(sel) => getComputedStyle(document.querySelector(sel)).backgroundColor"
        H.open_settings(pg, 'appearance')
        a = [pg.evaluate(f"({PRESSED})('window')"), pg.evaluate(f"({PRESSED})('page')"), pg.evaluate(DK)]
        pg.mouse.move(5, 5)
        H.settle(pg, 200)
        # ([3.173.0] F-TESTWAITS) the dashboard still fills after "Import complete" (lookups; the footer's chip turns from "checking" to
        # done) – the colours are compared once the checks are done and it stands still
        done = H.wait_ok(pg, "!!document.querySelector('#dci-overlay .dci-foot-run-done, #dci-overlay .dci-foot-chip-ok')", 25)
        H.wait_still(pg, f"({COLORS})()", 20, 1200)
        print('   Prüfungen fertig (Fuß):', done)
        light1 = pg.evaluate(COLORS)
        g0 = pg.evaluate("!!document.getElementById('dci-styles-dark')")
        print('A) gedrückt:', a, '| dunkles Stylesheet vorher:', g0)
        results.append(a == [['auto'], ['light'], []] and len(light1) > 1000)
        # G) dark and back: the light theme as at the start; the dark stylesheet read rule by rule
        pg.click('[data-el=settings] [data-act=theme-set][data-where=window][data-theme=dark]')
        H.settle(pg, 300)
        sheet = pg.evaluate("(() => { const d = document.getElementById('dci-styles-dark'); return [d.textContent.split('\\n').length, d.sheet.cssRules.length, d.disabled, /@keyframes dci-chip-flash-dk/.test(d.textContent)]; })()")
        # (as a window Auto again – the system light)
        pg.click('[data-el=settings] [data-act=theme-set][data-where=window][data-theme=auto]')
        pg.mouse.move(5, 5)
        # ([3.171.0] F-TESTWAITS) not after a fixed 300 ms: until the colours stand still (their transitions end later on a busy computer)
        H.wait_still(pg, f"({COLORS})()", 20, 1200)
        light2 = pg.evaluate(COLORS)
        g1 = [pg.evaluate("document.getElementById('dci-styles-dark').disabled"), pg.evaluate(DK)]
        print('G) Regeln geschrieben/gelesen, aus, Blitz:', sheet, '| wieder hell:', g1, 'gleich:', light1 == light2)
        if light1 != light2:
            la, lb = str(light1), str(light2)
            i = next((k for k in range(min(len(la), len(lb))) if la[k] != lb[k]), min(len(la), len(lb)))
            print('   verschieden ab', i, 'von', len(la), len(lb), '|', la[max(0, i - 120):i + 120], '→', lb[max(0, i - 120):i + 120])
        results.append(g0 is False and sheet[0] == sheet[1] and sheet[0] > 500 and sheet[2] is False and sheet[3] and g1 == [True, []] and light1 == light2)
        # B) as a window: dark
        pg.click('[data-el=settings] [data-act=theme-set][data-where=window][data-theme=dark]')
        H.settle(pg, 300)
        con = pg.evaluate(f"({CONTRAST})('#dci-overlay')")
        lv = pg.evaluate("[getComputedStyle(document.getElementById('dci-overlay')).getPropertyValue('--dci-lvl-recording').trim(), getComputedStyle(document.getElementById('dci-overlay')).getPropertyValue('--dci-lvl-recording-ink').trim()]")
        bb = [pg.evaluate(DK)[:1], pg.evaluate(f"({GROUND})('#dci-overlay .dci-panel')"), pg.evaluate(f"({GROUND})('#dci-open')"), pg.evaluate("localStorage.getItem('dci-theme-window')"), lv, con['n'], con['bad'][:6]]
        print('B) als Fenster dunkel:', bb)
        results.append(bb[0] == ['dci-dk-overlay'] and bb[1] == 'rgb(28, 28, 28)' and bb[2] == 'rgb(255, 255, 255)' and bb[3] == '"dark"'
                       and lv[0] not in ('', '#2f6db5') and lv[1] == '#1f1d29' and con['n'] > 300 and not con['bad'])
        # H) white text on a text colour as its ground: the best match's mark; "Apply" under the pointer
        PAIR = """(el) => { const lum = (c) => (c.match(/[\\d.]+/g) || []).slice(0, 3).map(Number).map((x) => x / 255).map((v) => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
          const L = (c) => { const [r, g, b] = lum(c); return 0.2126 * r + 0.7152 * g + 0.0722 * b; }; const cs = getComputedStyle(el);
          const a = L(cs.color) + 0.05; const b = L(cs.backgroundColor) + 0.05; return Math.round((Math.max(a, b) / Math.min(a, b)) * 100) / 100; }"""
        best = pg.evaluate(f"""(() => {{ const m = document.createElement('span'); m.className = 'dci-link-bestmark'; m.textContent = 'best'; document.querySelector('#dci-overlay .dci-panel').appendChild(m);
          const r = ({PAIR})(m); m.remove(); return r; }})()""")
        pg.hover('[data-act=apply]')
        H.settle(pg, 300)
        hov = pg.eval_on_selector('[data-act=apply]', PAIR)
        pg.mouse.move(5, 5)
        print('H) Kontrast bestmark / Apply unter dem Zeiger:', best, hov)
        results.append(best >= 3 and hov >= 3)
        # C) in the page
        pg.click('[data-el=settings] [data-act=place-toggle]')
        H.settle(pg, 500)
        c1 = ['dci-dk-overlay' in pg.evaluate(DK), pg.evaluate(f"({GROUND})('#dci-overlay .dci-panel')")]
        H.open_settings(pg, 'appearance') if not pg.query_selector('[data-el=settings]') else None
        pg.click('[data-el=settings] [data-act=theme-set][data-where=page][data-theme=dark]')
        H.settle(pg, 300)
        c2 = ['dci-dk-overlay' in pg.evaluate(DK), 'dci-dk-open' in pg.evaluate(DK), pg.evaluate(f"({GROUND})('#dci-open')") != 'rgb(255, 255, 255)']
        con2 = pg.evaluate(f"({CONTRAST})('#dci-pagebar')")
        print('C) in der Seite:', c1, '→ Seite dunkel:', c2, con2['bad'][:4])
        results.append(c1 == [False, 'rgb(255, 255, 255)'] and c2 == [True, True, True] and not con2['bad'])
        # D) the page Auto: as the system
        pg.click('[data-el=settings] [data-act=theme-set][data-where=page][data-theme=auto]')
        H.settle(pg, 300)
        d0 = 'dci-dk-overlay' in pg.evaluate(DK)
        pg.emulate_media(color_scheme='dark')
        H.settle(pg, 300)
        d1 = 'dci-dk-overlay' in pg.evaluate(DK)
        pg.emulate_media(color_scheme='light')
        H.settle(pg, 300)
        d2 = 'dci-dk-overlay' in pg.evaluate(DK)
        print('D) Auto:', d0, d1, d2, pg.evaluate("localStorage.getItem('dci-theme-page')"))
        results.append([d0, d1, d2] == [False, True, False] and pg.evaluate("localStorage.getItem('dci-theme-page')") == '"auto"')
        # E) colours of their own (the dashboard dark again: in the page, dark)
        pg.click('[data-el=settings] [data-act=theme-set][data-where=page][data-theme=dark]')
        H.settle(pg, 300)
        auto = pg.evaluate("getComputedStyle(document.getElementById('dci-overlay')).getPropertyValue('--dci-lvl-recording').trim()")
        pg.check('[data-el=settings] [data-set=dark-colors]')
        H.settle(pg, 300)
        PICK = '[data-el=settings] [data-el=dark-levels] input[data-level=recording]'
        e0 = pg.eval_on_selector(PICK, 'e => e.value')
        pg.eval_on_selector(PICK, "e => { e.value = '#ff8800'; e.dispatchEvent(new Event('input', { bubbles: true })); e.dispatchEvent(new Event('change', { bubbles: true })); }")
        H.settle(pg, 300)
        e1 = [pg.evaluate("getComputedStyle(document.getElementById('dci-overlay')).getPropertyValue('--dci-lvl-recording').trim()"), pg.evaluate("localStorage.getItem('dci-level-palette-dark')"),
              pg.evaluate("localStorage.getItem('dci-dark-colors')"), pg.evaluate("localStorage.getItem('dci-level-palette')")]
        pg.click('[data-el=settings] [data-el=dark-levels] [data-act=dark-colors-reset]')
        H.settle(pg, 300)
        e2 = [pg.evaluate("getComputedStyle(document.getElementById('dci-overlay')).getPropertyValue('--dci-lvl-recording').trim()"), pg.evaluate("localStorage.getItem('dci-level-palette-dark')"),
              pg.eval_on_selector(PICK, 'e => e.value')]
        print('E) eigene Farben:', auto, e0, e1, e2)
        results.append(e0 == auto and e1 == ['#ff8800', '{"recording":"#ff8800"}', 'true', None] and e2 == [auto, None, auto])
        # I) the tags beside the dark pickers in their dark colours – also with the dashboard light (the page Light)
        pg.click('[data-el=settings] [data-act=theme-set][data-where=page][data-theme=light]')
        H.settle(pg, 300)
        CHIP = "getComputedStyle(document.querySelector('[data-el=settings] [data-el=dark-levels] .dci-cl-level[data-level=recording]')).backgroundColor"
        i0 = pg.evaluate(CHIP)
        pg.eval_on_selector(PICK, "e => { e.value = '#00aa00'; e.dispatchEvent(new Event('input', { bubbles: true })); }")
        H.settle(pg, 200)
        i1 = pg.evaluate(CHIP)
        pg.eval_on_selector(PICK, "e => e.dispatchEvent(new Event('change', { bubbles: true }))")
        H.settle(pg, 200)
        rgb = lambda h: f'rgb({int(h[1:3], 16)}, {int(h[3:5], 16)}, {int(h[5:7], 16)})'
        print('I) Marke neben der Auswahl (Dashboard hell):', i0, '→', i1, '| hell wäre', rgb('#2f6db5'))
        results.append(i0 == rgb(auto) and i1 == 'rgb(0, 170, 0)')
        # J) "Reset all settings": no colours of their own any more
        pg.click('[data-el=settings] [data-act=reset-open]')
        H.settle(pg, 300)
        rs = pg.query_selector('[data-el=settings] [data-act=reset-do]')
        if rs:
            rs.click()
            H.settle(pg, 1000)
        H.open_settings(pg, 'appearance')
        pg.click('[data-el=settings] [data-act=theme-set][data-where=window][data-theme=dark]')
        H.settle(pg, 300)
        j = [bool(rs), pg.evaluate("getComputedStyle(document.getElementById('dci-overlay')).getPropertyValue('--dci-lvl-recording').trim()"),
             pg.evaluate("localStorage.getItem('dci-level-palette-dark')"), pg.evaluate("!!document.querySelector('[data-el=settings] [data-set=dark-colors]:checked')")]
        print('J) nach „Reset all“:', j, '(hell gemacht:', auto, ')')
        results.append(j == [True, auto, None, False])
        # F) the defaults of the topic
        pg.click('[data-el=settings] [data-act=settings-reset][data-topic=appearance]')
        H.settle(pg, 600)
        f = [pg.evaluate(DK), [pg.evaluate(f"localStorage.getItem('{k}')") for k in ('dci-theme-window', 'dci-theme-page', 'dci-dark-colors', 'dci-level-palette-dark')]]
        print('F) Standard:', f, '| Fehler:', errs)
        results.append(f == [[], [None, None, None, None]] and not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_globalcore():
    """Credits Importer 3.55.0 (collected item Z-AGS; Q-fl, Q-fr): "Global" with the section of MusicBrainz's core dump (read once a
    week by the workflow) and "credited as" of every run.
    A) The file with "credits" and "core": a line with the date of the core dump; role credits 40 % (2 of 5), credited as 25 % (1 of 4);
       the artists (3 of 4; Person 2, Group 1; Female 1; 1930s …; Germany 2, United States 1; Chicago 1; the centuries in the order of
       time – (review) 1800–1899 1, 1900–1999 3, 2000–2099 4; posthumous 1 of 2; [3.258.0] the special purpose artists [unknown] 3, [traditional] 1), the releases (2; several media 1, single medium 1; Album 1, no primary type 1; Live 1), English 1, not set
       1, Latin 2; recording lengths median 2:30 (2 recordings), average 2:30.
    B) A file without them (before 3.55.0): a line that they come with the weekly reading; no card of "credited as".
    C) [3.61.0, Z-RDU2] "Release" in the card of the lengths: the whole length of a release (median 10:00 of 1 release, average 10:00);
       a file of the core pass before 3.61.0 (no `releases`): a line that they come with the next pass."""
    results = []
    PATH = '/proto-beep/MBvibecode/stats/stats/mb-vibecode-credits-importer-global.json'
    base = {'script': 'MB x Vibecode: Credits Importer', 'dump': '20261108-002222', 'totals': {'edits': 10, 'submissions': 2, 'editors': 1}}
    data = dict(base, credits={'credited_as': {'n': 1, 'of': 4}}, core={
        'dump': '20261108-002222', 'artists': {'n': 3, 'of': 4, 'types': {'Person': 2, 'Group': 1}, 'genders': {'Female': 1}, 'decades': {'1930s': 1, '1960s': 1, '1980s': 1},
                                               'countries': {'DE': 2, 'US': 1}, 'towns': {'Chicago': 1}, 'centuries': {'1800': 1, '1900': 3, '2000': 4}, 'posthumous': {'n': 1, 'of': 2},
                                               'special': {'[unknown]': 3, '[traditional]': 1}},  # ([Z-STATSPECIAL] 3.258.0)
        'releases': {'n': 2, 'media': {'multi': 1, 'single': 1}, 'rg_primary': {'Album': 1, '-': 1}, 'rg_secondary': {'Live': 1}, 'languages': {'eng': 1, '-': 1}, 'scripts': {'Latn': 2}},
        'lengths': {'recordings': 2, 'median_ms': 150000, 'mean_ms': 150000.0, 'releases': 1, 'release_median_ms': 600000, 'release_mean_ms': 600000.0}, 'role_credits': {'n': 2, 'of': 5}})
    old = json.loads(json.dumps(data))
    for k in ('releases', 'release_median_ms', 'release_mean_ms'):
        old['core']['lengths'].pop(k)
    CARD = "(k) => (c => c ? (c.matches('p') ? [c] : [...c.querySelectorAll('li, p')]).map(x => x.textContent.replace(/\\s+/g, ' ').trim()) : null)(document.querySelector(`[data-el=stats-global-${k}]`))"
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        for k, d in (('A', data), ('B', base)):
            H.RAW_GITHUB[PATH] = json.dumps(d)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda dd: dd.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.open_stats(pg)
            pg.click('[data-act=stats-scope][data-scope=global]')
            H.wait_for(pg, "!!document.querySelector('[data-el=stats-global-core]')", 20)
            got = {x: pg.evaluate(CARD, x) for x in ('corehead', 'credits', 'artists', 'media', 'script', 'lengths', 'nocore')}
            print(k, got)
            if k == 'A':
                results.append(got['corehead'] == ["From MusicBrainz's database dump of 2026-11-08 (read once a week): the artists, releases and recordings of all edits with the script."]
                               and got['credits'] == ['With a role credit: 40 % (2 of 5 with instruments or vocals)', 'Credited as: 25 % (1 of 4)']
                               and all(x in got['artists'] for x in ['Artists: 3 (of 4 in the relationships)', 'Person 2', 'Group 1', 'Female 1', '1930s 1', 'Germany 2', 'United States 1',
                                                                     'Chicago 1', 'Posthumous: 1 of 2 relationships of artists who had died or broken up (by the date of the relationship)',
                                                                     '[unknown] 3', '[traditional] 1'])  # ([Z-STATSPECIAL] 3.258.0, S686: the special purpose artists)
                               and all(x in got['media'] for x in ['Releases: 2', 'several media 1', 'single medium 1', 'Album 1', 'no primary type 1', 'Live 1'])
                               # ((review) the centuries in the order of time, not by their numbers)
                               and [x for x in got['artists'] if '99 ' in x] == ['1800–1899 1', '1900–1999 3', '2000–2099 4']
                               and got['script'] == ['English 1', 'not set 1', 'Latin 2'] and got['lengths'] == ['A recording – median: 2:30 (2 recordings)', 'A recording – average: 2:30']
                               and got['nocore'] is None and not errs)
            else:
                results.append(got['nocore'] == ["The artists, releases and recordings of all users come with the weekly reading of MusicBrainz's database dump."]
                               and got['credits'] is None and got['artists'] is None and not errs)
            ctx.close()
        # C) the whole length of the releases (3.61.0), and a file of the core pass before it
        rl = []
        for d in (data, old):
            H.RAW_GITHUB[PATH] = json.dumps(d)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.wait_for_selector('#dci-open', timeout=20000)
            pg.evaluate("localStorage.setItem('dci-stats-len-of', JSON.stringify('release'))")
            H.open_dashboard(pg)
            H.open_stats(pg)
            pg.click('[data-act=stats-scope][data-scope=global]')
            H.wait_for(pg, "!!document.querySelector('[data-el=stats-global-core]')", 20)
            rl.append(pg.evaluate(CARD, 'lengths'))
            ctx.close()
        print('C)', rl)
        results.append(rl == [['A release (its whole length) – median: 10:00 (1 releases)', 'A release (its whole length) – average: 10:00'],
                              ['The whole lengths of the releases come with the next weekly pass of the core dump.']])
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_globalstats():
    """Credits Importer 3.47.0 (collected item Z-GST; Q-eq, Q-ey, Q-ez, Q-es): the statistics of all users ("Global").
    A) Statistics → "This browser | Global": Global loads the file of the workflow (raw.githubusercontent.com, branch "stats"): the
       date of the dump, tiles (edits, submissions, editors, credit relationships, works linked), the months (newest first; 1
       editor as it is), versions (newest first), sources, relationship types, levels, kinds of edits, status; remembered.
    B) Opened again (a new page): from this browser's copy – no second download within a day; "Load again" downloads it anew.
    C) Not there (404) and no copy: says so; a copy and a failure: the copy, with a line that it is the last one.
    D) "Reset all settings": this browser again.
    Review of 3.47.0:
    E) A file with gaps (a month null, a version "3.47" beside "3.47.1", status 8, the sources "pasted text", "cover art text",
       "unknown"): the panel is shown – versions in order, the sources by their names (the others together), status 8 as it is.
    F) Switched with the keyboard: the focus stays on "Global".
    G) A copy older than a day: loaded anew."""
    results = []
    PATH = '/proto-beep/MBvibecode/stats/stats/mb-vibecode-credits-importer-global.json'
    data = {'script': 'MB x Vibecode: Credits Importer', 'dump': '20261104-002222', 'since': '2026-09-01',
            'totals': {'edits': 4911, 'submissions': 68, 'editors': 1},
            'by_month': {'2026-10': {'edits': 4577, 'submissions': 60, 'editors': 1}, '2026-11': {'edits': 334, 'submissions': 8, 'editors': 1}},
            'by_version': {'0.9.2': {'edits': 45, 'submissions': 1}, '3.9.0': {'edits': 5, 'submissions': 1}, '3.41.15': {'edits': 64, 'submissions': 3}, '3.21.0': {'edits': 800, 'submissions': 9}},
            'by_edit_type': {'90 Add relationship': 4612, '41 Add work': 260}, 'by_status': {'applied': 4900, 'open': 11},
            'by_relationship_type': {'instrument': 1454, 'composer': 414}, 'by_source': {'discogs': 55, 'bandcamp': 12, 'youtube': 1},
            'done': {'credit relationships': 4291, 'works linked': 320}, 'done_by_level': {'recording': 3362, 'work': 513, 'release': 414, 'release group': 2}}
    H.RAW_GITHUB[PATH] = json.dumps(data)
    n_req = lambda: len([u for u in H.RAW_REQUESTS if PATH in u])
    G = """(() => { const q = (s) => [...document.querySelectorAll(s)].map((x) => x.textContent.replace(/\\s+/g, ' ').trim());
      return { head: q('[data-el=stats-global-head]'), tiles: q('[data-stat^=g-] .dci-stats-num'), months: [...document.querySelectorAll('[data-el=stats-global-months] tbody tr')].map((r) => [...r.children].map((c) => c.textContent.trim()).join(' ')),
        versions: q('[data-el=stats-global-versions] li'), sources: q('[data-el=stats-global-sources] li'), status: q('[data-el=stats-global-status] li'),
        levels: q('[data-el=stats-global-levels] li'), local: !!document.querySelector('.dci-stats-local'), none: !!document.querySelector('[data-el=stats-global-none]'),
        old: !!document.querySelector('[data-el=stats-global-old]') }; })()"""
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.settle(pg, 500)
            H.open_stats(pg)
            H.settle(pg, 300)
            pg.click('[data-el=stats] [data-act=stats-scope][data-scope=global]')
            H.settle(pg, 800)
            a = pg.evaluate(G)
            print('A) Global:', a, '| gespeichert:', pg.evaluate("localStorage.getItem('dci-stats-scope')"), '| Abrufe:', n_req())
            results.append('2026-11-04' in (a['head'] or [''])[0] and a['tiles'] == ['4,911', '68', '1', '4,291', '320']
                           and a['months'] == ['2026-11 334 8 1', '2026-10 4,577 60 1'] and a['versions'] == ['3.41.15 64', '3.21.0 800', '3.9.0 5', '0.9.2 45']
                           and a['sources'] == ['Discogs 55', 'Bandcamp 12', 'YouTube 1'] and a['status'] == ['applied 4,900', 'open 11']
                           and a['levels'][0] == 'Recording 3,362' and not a['local'] and pg.evaluate("localStorage.getItem('dci-stats-scope')") == '"global"' and n_req() == 1)
            # B) a new page: the copy of this browser; "Load again"
            pg.reload(); pg.add_script_tag(content=H.MAIN)
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.settle(pg, 500)
            H.open_stats(pg)
            H.settle(pg, 500)
            b1 = [pg.evaluate(G)['tiles'][:1], n_req()]
            pg.click('[data-el=stats] [data-act=stats-global-reload]')
            H.settle(pg, 800)
            b2 = n_req()
            print('B) neue Seite:', b1, '| neu geladen:', b2)
            results.append(b1 == [['4,911'], 1] and b2 == 2)
            # C) not there: with the copy – the copy and the line; without it – says so
            del H.RAW_GITHUB[PATH]
            pg.click('[data-el=stats] [data-act=stats-global-reload]')
            H.settle(pg, 800)
            c1 = pg.evaluate(G)
            pg.evaluate("localStorage.removeItem('dci-stats-global')")
            pg.reload(); pg.add_script_tag(content=H.MAIN)
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.settle(pg, 500)
            H.open_stats(pg)
            H.settle(pg, 800)
            c2 = pg.evaluate(G)
            print('C) mit Kopie:', c1['tiles'][:1], c1['old'], '| ohne:', c2['none'], c2['tiles'])
            results.append(c1['tiles'][:1] == ['4,911'] and c1['old'] and c2['none'] and not c2['tiles'])
            # D) the topic's defaults
            H.open_settings(pg, 'general')
            pg.click('[data-el=settings] [data-act=reset-open]')
            H.settle(pg, 300)
            pg.click('[data-el=settings] [data-act=reset-do]')
            H.settle(pg, 1000)
            H.open_stats(pg)
            H.settle(pg, 300)
            d = [pg.evaluate("localStorage.getItem('dci-stats-scope')"), pg.evaluate("[...document.querySelectorAll('[data-act=stats-scope][aria-pressed=true]')].map(b => b.dataset.scope)")]
            print('D) Standard:', d)
            results.append(d == [None, ['local']])
            # E) a file with gaps
            bad = dict(data, by_month={'2026-10': None, '2026-11': {'edits': 3}}, by_version={'3.47': {'edits': 2}, '3.47.1': {'edits': 1}, '3.46.0': None, '3.47.0': {'edits': 4}},
                       by_status={'applied': 5, '8': 1}, by_source={'discogs': 4, 'pasted text': 2, 'cover art text': 1, 'unknown': 1, 'other': 1})
            H.RAW_GITHUB[PATH] = json.dumps(bad)
            pg.evaluate("localStorage.removeItem('dci-stats-global')")
            H.open_stats(pg)
            H.settle(pg, 300)
            pg.click('[data-el=stats] [data-act=stats-scope][data-scope=global]')
            H.settle(pg, 300)
            # (the last load failed – C: loaded anew by hand)
            pg.click('[data-el=stats] [data-act=stats-global-reload]')
            H.settle(pg, 800)
            e = pg.evaluate(G)
            print('E) Lücken:', e['months'], e['versions'], e['sources'], e['status'])
            results.append(e['months'] == ['2026-11 3 0 0', '2026-10 0 0 0'] and e['versions'] == ['3.47.1 1', '3.47.0 4', '3.47 2', '3.46.0 0']
                           and e['sources'] == ['Discogs 4', 'pasted text 2', 'other 2', 'text from cover art 1'] and e['status'] == ['applied 5', '8 1'])
            # F) the keyboard
            pg.focus('[data-el=stats] [data-act=stats-scope][data-scope=local]')
            pg.keyboard.press('Enter')
            H.settle(pg, 300)
            pg.focus('[data-el=stats] [data-act=stats-scope][data-scope=global]')
            pg.keyboard.press('Enter')
            H.settle(pg, 500)
            f = [pg.evaluate("document.activeElement && document.activeElement.dataset.scope"), pg.evaluate("localStorage.getItem('dci-stats-scope')")]
            print('F) Fokus nach Enter:', f)
            results.append(f == ['global', '"global"'])
            # G) a copy older than a day
            n0 = n_req()
            pg.evaluate("(() => { const c = JSON.parse(localStorage.getItem('dci-stats-global')); c.at = Date.now() - 25 * 3600 * 1000; localStorage.setItem('dci-stats-global', JSON.stringify(c)); })()")
            pg.reload(); pg.add_script_tag(content=H.MAIN)
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.settle(pg, 500)
            H.open_stats(pg)
            H.settle(pg, 800)
            g = n_req() - n0
            print('G) alte Kopie → neu geladen:', g, '| Fehler:', errs)
            results.append(g == 1 and not errs)
            b.close()
    finally:
        H.RAW_GITHUB.pop(PATH, None)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_darkmeaning():
    """Credits Importer 3.48.0 (collected item Z-DMY; Q-et, Q-fd): in the dark theme the colours of meaning by hand (variant A) – a
    suggestion in the date pool on a muted amber ground with light yellow text (also the text of its parts), the cell of the date
    matrix found automatically likewise; no text below a contrast of 3; the light theme as before.
    Review of 3.48.0: the dashed line of a suggestion at least 3:1 to its ground; the grip of the chip keeps its own colour."""
    CHIP = """(() => { const c = document.querySelector('#dci-overlay .dci-date-chip.dci-pchip-sugg'); if (!c) return null; const inner = c.querySelector('.dci-chip-main');
      const cs = getComputedStyle(c); return [cs.backgroundColor, getComputedStyle(inner || c).color, cs.borderTopColor]; })()"""
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 400)
        light = pg.evaluate(CHIP)
        H.open_settings(pg, 'appearance')
        pg.click('[data-el=settings] [data-act=theme-set][data-where=window][data-theme=dark]')
        H.settle(pg, 400)
        dark = pg.evaluate(CHIP)
        con = pg.evaluate(f"({CONTRAST})('#dci-overlay')")
        print('hell:', light, '| dunkel:', dark, '| unter 3:', con['bad'][:4], '| Fehler:', errs)
        grip = pg.evaluate("(() => { const g = document.querySelector('#dci-overlay .dci-date-chip.dci-pchip-sugg .dci-chip-grip'); return g ? getComputedStyle(g).color : null; })()")
        print('Griff:', grip)
        ok = light == ['rgb(255, 248, 219)', light[1], 'rgb(224, 165, 38)'] and dark == ['rgb(58, 48, 23)', 'rgb(242, 217, 140)', 'rgb(184, 146, 47)'] and not con['bad'] \
            and grip not in (None, 'rgb(242, 217, 140)') and not errs
        b.close()
    print('Ergebnis:', 'OK' if ok else 'FEHLER', [ok])



def case_versions():
    """Credits Importer 3.51.0 (collected item Z-VER; Q-fm, Q-fs): the versions in the head of ⚙ Settings.
    A) GitHub (main) has the script 9.9.9 and the companion 1.99.0 (the head of each file, its "@version"): "Credits Importer <this> ·
       mapping file <this> · Companion …"; beside the script and the companion "⚠ 9.9.9 available" / "⚠ 1.99.0 available", each a link to
       its file on GitHub. The companion (not running) as it last reported itself: "Companion 1.13.0 (last seen …)".
    B) Opened again: GitHub is not asked again (once a day); with the versions of this release no ⚠.
    C) No companion ever seen: "Companion: not connected".
    D) (3.51.0, review) A browser that cannot store the check: GitHub asked once in the session, not again and again (before: about 25
       requests a second while ⚙ Settings was open); the head of the mapping file read too."""
    results = []
    base = '/proto-beep/MBvibecode/main/'
    H.RAW_GITHUB[base + 'mb-vibecode-credits-importer.user.js'] = '// ==UserScript==\n// @name         x\n// @version      9.9.9\n// ==/UserScript==\n'
    H.RAW_GITHUB[base + 'mb-vibecode-credits-importer-companion.user.js'] = '// ==UserScript==\n// @version      1.99.0\n'
    VERS = "(() => { const v = document.querySelector('[data-el=versions]'); return v ? [v.textContent.replace(/\\s+/g, ' ').trim(), [...v.querySelectorAll('a.dci-ver-up')].map(a => a.getAttribute('href').split('/').pop())] : null; })()"
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        pg.evaluate("localStorage.setItem('dci-companion-seen', JSON.stringify({ version: '1.13.0', at: Date.now() - 3600000 }))")
        H.RAW_REQUESTS.clear()
        H.open_dashboard(pg)
        H.settle(pg, 600)
        H.open_settings(pg)
        H.wait_for(pg, "!!document.querySelector('[data-el=versions] a.dci-ver-up')", 20)
        a = pg.evaluate(VERS)
        n1 = len([u for u in H.RAW_REQUESTS if 'user.js' in u or 'mapping.json?t=' in u])
        print('A)', a, '| Abrufe:', n1)
        results.append(a is not None and a[0].startswith(f'Credits Importer {H.VERSION}') and f'mapping file {H.VERSION}' in a[0] and '9.9.9 available' in a[0]
                       and 'Companion 1.13.0 (last seen' in a[0] and '1.99.0 available' in a[0]
                       and a[1] == ['mb-vibecode-credits-importer.user.js', 'mb-vibecode-credits-importer-companion.user.js'] and n1 == 3)
        reopen = lambda: [pg.locator('.dci-head [data-act=settings-open]').evaluate('b => b.click()'), H.settle(pg, 250),
                          pg.locator('.dci-head [data-act=settings-open]').evaluate('b => b.click()'), H.settle(pg, 400)]
        reopen()
        n1b = len([u for u in H.RAW_REQUESTS if 'user.js' in u or 'mapping.json?t=' in u])
        pg.evaluate("localStorage.setItem('dci-update-check', JSON.stringify({ at: Date.now(), script: '" + H.VERSION + "', companion: '1.13.0' }))")
        reopen()
        bb = pg.evaluate(VERS)
        n2 = len([u for u in H.RAW_REQUESTS if 'user.js' in u or 'mapping.json?t=' in u])
        print('B)', bb, '| Abrufe:', n2)
        results.append(bb is not None and not bb[1] and n2 == n1 and n1b == n1)
        pg.evaluate("localStorage.removeItem('dci-companion-seen')")
        reopen()
        c = pg.evaluate(VERS)
        print('C)', c)
        results.append(c is not None and 'Companion: not connected' in c[0])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        ctx.add_init_script("(() => { const set = Storage.prototype.setItem; Storage.prototype.setItem = function (k, v) { if (k === 'dci-update-check') throw new Error('QuotaExceededError'); return set.call(this, k, v); }; })()")
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.RAW_REQUESTS.clear()
        H.open_dashboard(pg)
        H.settle(pg, 600)
        H.open_settings(pg)
        H.settle(pg, 3000)
        n = len([u for u in H.RAW_REQUESTS if 'user.js' in u or 'mapping.json?t=' in u])
        d = pg.evaluate(VERS)
        print('D) Abrufe in 3 s:', n, '|', d)
        results.append(n == 3 and d is not None and '9.9.9 available' in d[0])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_statscompact():
    """Credits Importer 3.61.0 (collected items Z-STL after the mockup "Statistics Compact", Z-RDU2).
    A) S1 – the head in one line: the period, ⓘ, "Collecting: on ⚙"; the two sentences only in ⓘ (with "Fold all cards", "Open all cards").
    B) S2 – the tiles a flat bar: number and word, the line below in the tooltip ("2 × “Enter edit”").
    C) S3 – the groups Overview · When · What · Who · Releases · Sources in that order; "Over time" and the top lists in Overview (S5).
    D) S4 – a card folded: one line (its name, its first entry); remembered (dci-stats-fold), still folded when shown again; a group
       folded: one line with its main numbers. "Fold all cards" folds every card, "Open all cards" opens them (nothing stored).
    E) S4 – a list of more than four: the first three, "+ n more", a click shows the rest ("– fewer").
    F) S6 – the bars of weekdays and hours at most 32 px; the streaks in one line.
    G) Z-RDU2 – lengths: "Recording | Release"; Release: the whole length of each release (remembered)."""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        now = pg.evaluate("Date.now()")
        day = 86400000
        relA = {'title': 'A', 'year': 1985, 'country': 'JP', 'formats': ['CD'], 'labels': ['ECM'], 'before': 0, 'media': 1, 'lens': [100000, 200000, 300000], 'whole': 600000}
        relB = {'title': 'B', 'year': 1993, 'country': 'CA', 'formats': ['CD'], 'labels': ['Intakt'], 'before': 0, 'media': 1, 'lens': [600000, 600000], 'whole': 1200000}
        names = ['Ann', 'Bob', 'Cid', 'Dan', 'Eve', 'Fay']
        recs = [
            {'v': 1, 'id': 'a:1', 'mbid': 'm1', 'at': now - day, 'start': now - day - 60000, 'ms': 60000, 'src': 'discogs', 'supp': [], 'rel': relA, 'own': 0, 'ocr': None,
             'rels': [stat_rel('n', 'instrument', 'recording', 'artist', f'g{k}', n, [i], lk='link') for k, (n, i) in enumerate(zip(names, ['piano', 'bass', 'drums', 'flute', 'harp', 'organ']))]},
            {'v': 1, 'id': 'b:2', 'mbid': 'm2', 'at': now, 'start': now - 30000, 'ms': 30000, 'src': 'discogs', 'supp': [], 'rel': relB, 'own': 0, 'ocr': None,
             'rels': [stat_rel('n', 'producer', 'release', 'artist', 'g1', 'Ann', lk='link')]},
        ]
        pg.evaluate(STAT_SEED, recs)
        H.open_dashboard(pg)
        H.settle(pg, 600)
        H.open_stats(pg)
        H.settle(pg, 600)
        HEAD = """(() => { const h = document.querySelector('[data-el=stats] [data-el=stats-headline]'); if (!h) return null;
          return { period: !!h.querySelector('[data-act=stats-period]'), info: !!h.querySelector('[data-act=stats-info]'), where: (h.querySelector('[data-el=stats-where]') || {}).textContent,
            hintShown: [...document.querySelectorAll('[data-el=stats] p')].some(p => /Counted once MusicBrainz/.test(p.textContent)), top: Math.round(h.getBoundingClientRect().height) }; })()"""
        a0 = pg.evaluate(HEAD)
        pg.click('[data-el=stats] [data-act=stats-info]'); H.settle(pg, 300)
        a1 = pg.evaluate("(() => { const x = document.querySelector('[data-el=stats-info]'); return x ? [x.textContent.replace(/\\s+/g, ' ').trim().slice(0, 40), !!x.querySelector('[data-act=stats-fold-all]'), !!x.querySelector('[data-act=stats-open-all]')] : null; })()")
        print('A)', a0, a1)
        results.append(a0 and a0['period'] and a0['info'] and a0['where'].strip() == 'Collecting: on ⚙' and not a0['hintShown'] and a0['top'] <= 40
                       and a1 and a1[1] and a1[2])
        tiles = pg.evaluate("[...document.querySelectorAll('[data-el=stats] .dci-stats-tile')].map(t => [t.dataset.stat, t.querySelectorAll('.dci-sub').length, t.title, Math.round(t.getBoundingClientRect().height)])")
        print('B)', tiles)
        results.append(tiles and all(t[1] == 0 for t in tiles) and any(t[0] == 'releases' and '“Enter edit”' in t[2] for t in tiles) and max(t[3] for t in tiles) <= 52)
        groups = pg.evaluate("[...document.querySelectorAll('[data-el=stats] .dci-stats-group')].map(g => g.dataset.group)")
        ov = pg.evaluate("(() => { const g = document.querySelector('[data-group=overview]'); return g ? [!!g.querySelector('[data-el=stats-periods]'), g.querySelectorAll('.dci-stats-list').length] : null; })()")
        print('C)', groups, ov)
        results.append(groups == ['overview', 'when', 'what', 'who', 'releases', 'sources'] and ov == [True, 3])
        pg.click('[data-el=stats-dates] [data-act=stats-card]'); H.settle(pg, 300)
        # ((review) the focus stays on that card's button)
        foc = pg.evaluate("(document.activeElement && document.activeElement.dataset.card) || ''")
        d0 = pg.evaluate("(() => { const c = document.querySelector('[data-el=stats-dates]'); return [c.classList.contains('dci-stats-folded'), (c.querySelector('.dci-stats-sum') || {}).textContent, c.querySelectorAll('li').length]; })()")
        st = pg.evaluate("localStorage.getItem('dci-stats-fold')")
        H.open_stats(pg); H.settle(pg, 200); H.open_stats(pg); H.settle(pg, 400)
        d1 = pg.evaluate("document.querySelector('[data-el=stats-dates]').classList.contains('dci-stats-folded')")
        pg.click('[data-group=who] [data-act=stats-group]'); H.settle(pg, 300)
        d2 = pg.evaluate("(() => { const g = document.querySelector('[data-group=who]'); return [g.classList.contains('dci-stats-gfolded'), !!g.querySelector('.dci-stats-card'), (g.querySelector('.dci-stats-sum') || {}).textContent || '']; })()")
        # ((review) "Fold all cards" while Who is folded: its cards folded too once it is opened)
        if not pg.locator('[data-el=stats-info]').count():
            pg.click('[data-el=stats] [data-act=stats-info]'); H.settle(pg, 200)
        pg.click('[data-el=stats-info] [data-act=stats-fold-all]'); H.settle(pg, 300)
        pg.click('[data-group=who] [data-act=stats-group]'); H.settle(pg, 300)
        d3 = pg.evaluate("[document.querySelectorAll('[data-el=stats] .dci-stats-card').length, document.querySelectorAll('[data-el=stats] .dci-stats-card.dci-stats-folded').length]")
        if not pg.locator('[data-el=stats-info]').count():
            pg.click('[data-el=stats] [data-act=stats-info]'); H.settle(pg, 200)
        pg.click('[data-el=stats-info] [data-act=stats-open-all]'); H.settle(pg, 300)
        d4 = [pg.evaluate("document.querySelectorAll('[data-el=stats] .dci-stats-card.dci-stats-folded').length"), pg.evaluate("localStorage.getItem('dci-stats-fold')")]
        print('D)', foc, d0, st, d1, d2, d3, d4)
        results.append(foc == 'dates' and d0[0] and d0[1] and d0[2] == 0 and st == '{"cards":["dates"],"groups":[]}' and d1 and d2[0] and not d2[1] and d2[2]
                       and d3[0] > 5 and d3[0] == d3[1] and d4 == [0, None])
        e0 = pg.evaluate("(() => { const l = document.querySelector('[data-el=stats-top-instr]') ; const c = document.querySelector('[data-el=stats-instruments]');"
                         " const L = document.querySelector('[data-el=stats-top-artists]'); return L ? [[...L.querySelectorAll('li')].filter(li => !li.hidden).length, (L.querySelector('[data-act=stats-list-more]') || {}).textContent] : null; })()")
        pg.click('[data-el=stats-top-artists] [data-act=stats-list-more], [data-group=overview] [data-act=stats-list-more]')
        H.settle(pg, 300)
        e1 = pg.evaluate("(() => { const L = document.querySelector('[data-el=stats-top-artists]'); return L ? [[...L.querySelectorAll('li')].filter(li => !li.hidden).length, (document.querySelector('[data-group=overview] [data-act=stats-list-more]') || {}).textContent] : null; })()")
        print('E)', e0, e1)
        f0 = pg.evaluate("Math.max(...[...document.querySelectorAll('[data-el=stats-when] .dci-stats-colbar')].map(x => parseFloat(x.style.height) || 0))")
        f1 = pg.evaluate("[...document.querySelectorAll('[data-el=stats-when] [data-el=stats-streaks]')].map(x => x.textContent.trim())")
        print('F)', f0, f1)
        results.append(f0 <= 32 and len(f1) == 1 and f1[0].startswith('In a row (now / longest): days'))
        pg.click('[data-el=stats-lengths] [data-act=stats-len-of][data-view=release]'); H.settle(pg, 300)
        g0 = [pg.evaluate("[...document.querySelectorAll('[data-el=stats-lengths] li')].map(x => x.textContent.trim())"), pg.evaluate("localStorage.getItem('dci-stats-len-of')")]
        print('G)', g0)
        # (median of 10:00 and 20:00: 15:00)
        results.append(g0[0] == ['A release (its whole length): 15:00 (2 releases)'] and g0[1] == '"release"')
        results.append(e0 == [3, '+ 3 more'] and e1 == [6, '– fewer'])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_profiles():
    """Credits Importer 3.75.0 (collected items Z-QSP, Z-QTA; rule S110): profiles of the settings and the quick switches.
    The browser has used the script (the view "full", S078 switched off).
    A) "Profile 1" made from what is stored, the active one; the choice "Standard | Profile 1" in the bar above the import button,
       before "Window | In the page"; S078 is a quick switch ("Instruments only on the tracks of the track artist").
    B) "Standard" chosen with the dashboard open: the compact view and S078 on at once (the defaults); the log says so.
    C) A setting changed under "Standard" ("Show the box “Dedications & tributes”" off): a new profile "Profile 2 · <date time>",
       now the active one; "Standard" unchanged (back to it: the box on).
    D) "Profile 1" again: full, S078 off; "Profile 2": compact, the box off.
    E) ⚙ Settings → Profiles: "Profile 2 …" renamed "Jazz" (the bar too); exported (a file with both); imported again: "Profile 1 (2)",
       "Jazz (2)"; the log of imports and exports (General, folded) has both lines, its symbol [-] → [E] → [I] shows one each.
    F) The active profile "Jazz" deleted: "Standard" is used.
    G) "Reset all settings" with "Delete all your profiles": none left, "Standard" active.
    (review) H) Loaded again, the dashboard opened: still "Standard", no profile made. I) The quick switch S078 switched under
    "Standard" (the window "Mapping rules"): a new profile "Profile 1 · …" with S078 off."""
    import json
    H.RULES_OFF = ['S078']
    PROFS = "JSON.parse(localStorage.getItem('dci-profiles') || '[]').map(p => p.name)"
    ACTIVE = "JSON.parse(localStorage.getItem('dci-profile') || 'null')"
    PICK = """(() => { const s = document.getElementById('dci-profile'); const seg = document.querySelector('#dci-launcher .dci-place-seg');
      return s ? { opts: [...s.options].map(o => o.textContent), sel: s.selectedOptions[0].textContent, before: !!(s.compareDocumentPosition(seg) & Node.DOCUMENT_POSITION_FOLLOWING) } : null; })()"""
    STATE = """[document.getElementById('dci-overlay').classList.contains('dci-compact') ? 'compact' : 'full',
      (JSON.parse(localStorage.getItem('dci-rules-off') || '[]')).includes('S078') ? 'S078 off' : 'S078 on',
      document.querySelector('[data-el=dedbox]') && !document.querySelector('[data-el=dedbox]').hidden ? 'box' : 'no box']"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        a = [pg.evaluate(PROFS), pg.evaluate(ACTIVE), pg.evaluate(PICK)]
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        a.append(pg.evaluate(STATE))
        print('A)', a)
        results.append(a[0] == ['Profile 1'] and a[1] == 'p1' and a[2] == {'opts': ['Standard', 'Profile 1'], 'sel': 'Profile 1', 'before': True} and a[3] == ['full', 'S078 off', 'box'])
        pg.select_option('#dci-profile', 'std')
        H.settle(pg, 800)
        b1 = [pg.evaluate(STATE), pg.evaluate(ACTIVE), [x[9:] for x in pg.locator('#dci-log li').all_inner_texts() if 'Profile “' in x]]
        print('B)', b1)
        results.append(b1[0] == ['compact', 'S078 on', 'box'] and b1[1] == 'std' and 'Profile “Standard” used' in b1[2])
        H.open_settings(pg, 'appearance')
        pg.locator('[data-el=settings] [data-set=ded-box]').evaluate('b => b.click()')
        H.settle(pg, 500)
        c1 = [pg.evaluate(PROFS), pg.evaluate(ACTIVE), pg.evaluate(PICK), pg.evaluate(STATE)]
        print('C)', c1)
        results.append(len(c1[0]) == 2 and c1[0][1].startswith('Profile 2 · 20') and c1[1] != 'std' and c1[2]['sel'] == c1[0][1] and c1[3] == ['compact', 'S078 on', 'no box'])
        p2 = c1[1]
        pg.select_option('#dci-profile', 'std')
        H.settle(pg, 500)
        c2 = pg.evaluate(STATE)
        pg.select_option('#dci-profile', 'p1')
        H.settle(pg, 800)
        d1 = pg.evaluate(STATE)
        pg.select_option('#dci-profile', p2)
        H.settle(pg, 800)
        d2 = pg.evaluate(STATE)
        print('C) Standard wieder:', c2, '| D) Profile 1:', d1, '| Profile 2:', d2)
        results.append(c2 == ['compact', 'S078 on', 'box'] and d1 == ['full', 'S078 off', 'box'] and d2 == ['compact', 'S078 on', 'no box'])
        # E) rename, export, import, the log
        H.open_settings(pg, 'profiles')
        inp = pg.locator(f'[data-el=settings] [data-f=profile-name][data-id="{p2}"]')
        inp.fill('Jazz')
        inp.press('Tab')
        H.settle(pg, 300)
        e0 = pg.evaluate(PICK)
        with pg.expect_download() as dl:
            pg.click('[data-el=settings] [data-act=profile-export]')
        path = dl.value.path()
        data = json.loads(open(path, encoding='utf-8').read())
        # ([3.77.0] Z-FLK) the profiles imported (the file is read in the background), not a time; (3.114.0) the file given once more
        # when the settings were drawn anew just then (the input replaced: no import, nothing in the log) – about one run in three
        for _ in range(3):
            pg.set_input_files('[data-el=settings] [data-profiles-import]', path)
            if H.wait_ok(pg, "(JSON.parse(localStorage.getItem('dci-profiles') || '[]') || []).length >= 4", 6):
                break
        e1 = [pg.evaluate(PROFS), e0['opts'], [x['name'] for x in data['profiles']], data['format']]
        H.open_settings(pg, 'general')
        pg.click('[data-el=settings] .dci-iolog > summary')
        H.settle(pg, 300)
        LOGQ = "[...document.querySelectorAll('[data-el=settings] .dci-iolist li')].map(li => li.querySelector('.dci-iodir').textContent)"
        io = [pg.evaluate(LOGQ)]
        for _ in range(3):
            pg.click('[data-el=settings] [data-act=io-filter]')
            H.settle(pg, 200)
            io.append([pg.evaluate("document.querySelector('[data-el=settings] [data-act=io-filter]').textContent"), pg.evaluate(LOGQ)])
        print('E)', e1, '| Log:', io)
        results.append(e0['sel'] == 'Jazz' and e1[0] == ['Profile 1', 'Jazz', 'Profile 1 (2)', 'Jazz (2)'] and e1[2] == ['Profile 1', 'Jazz'] and e1[3] == 'mb-vibecode-profiles'
                       and io[0] == ['⇩ I', '⇧ E'] and io[1] == ['[E]', ['⇧ E']] and io[2] == ['[I]', ['⇩ I']] and io[3] == ['[-]', ['⇩ I', '⇧ E']])
        # F) the active one deleted
        H.open_settings(pg, 'profiles')
        pg.click(f'[data-el=settings] [data-act=profile-delete][data-id="{p2}"]')
        H.settle(pg, 600)
        f1 = [pg.evaluate(PROFS), pg.evaluate(ACTIVE), pg.evaluate(STATE)]
        print('F)', f1)
        results.append(f1[0] == ['Profile 1', 'Profile 1 (2)', 'Jazz (2)'] and f1[1] == 'std' and f1[2] == ['compact', 'S078 on', 'box'])
        # G) reset all: all profiles deleted
        H.open_reset(pg)
        H.settle(pg, 150)
        pg.check('[data-f=reset-prof][value=all]')
        pg.click('[data-act=reset-do]')
        H.settle(pg, 1200)
        g1 = [pg.evaluate(PROFS), pg.evaluate(ACTIVE), pg.evaluate(PICK)['opts']]
        print('G)', g1, '| Fehler:', errs)
        results.append(g1 == [[], 'std', ['Standard']] and not errs)
        # H) (review) "Standard" stays when the page is loaded again and the dashboard opened (nothing changed)
        pg.reload()
        pg.add_script_tag(content=H.MAIN)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 800)
        h1 = [pg.evaluate(PROFS), pg.evaluate(ACTIVE)]
        # I) (review) a quick switch under "Standard" (the window "Mapping rules"): a new profile with it
        pg.locator('.dci-head [data-act=rules]').first.evaluate('b => b.click()')
        H.wait_for(pg, "!!document.querySelector('[data-qs-toggle=S078]')", 15)
        # ([Z-QSSCOPE] 3.156.0) stored – and so in a profile – only with its box "permanent" ticked
        pg.locator('[data-qs-perm=S078]').first.evaluate('b => b.click()')
        H.settle(pg, 300)
        pg.locator('[data-qs-toggle=S078]').first.evaluate('b => b.click()')
        H.settle(pg, 600)
        i1 = [pg.evaluate(PROFS), pg.evaluate(ACTIVE) != 'std', pg.evaluate("JSON.parse(localStorage.getItem('dci-profiles'))[0].quick.S078")]
        print('H) wieder geladen:', h1, '| I) Schnellschalter:', i1)
        results.append(h1 == [[], 'std'] and len(i1[0]) == 1 and i1[0][0].startswith('Profile 1 · ') and i1[1] and i1[2] is False)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_statio():
    """Credits Importer 3.76.0 (collected item Z-SCV, rule S111): the statistics of this browser exported and imported (⚙ Settings → Cache).
    A) Two records: "⇧ Export statistics (JSON)" – a file with both, whole; "⇧ Export as CSV" – a byte order mark, a head line and one
       line per relationship (3), separated by semicolons; (review) the title of the release a column, the times of a record on its
       first line only, a name beginning "=" kept as text ('=…); the purpose of each said beside them.
    B) One record deleted, a file imported with the two records, one of them twice, and three not readable (an id not of its release,
       a relationship that is no object, an instrument list that is no list): 1 record added, 2 here already, 3 not readable; the
       statistics have both again and are drawn (3 relationships).
    C) A file that is no file of statistics: said so, nothing added. The log of imports and exports: I (rejected), I, E (CSV), E (JSON)."""
    import json
    import tempfile
    now = 1762500000000
    ID1, ID2 = f'{H.REL}:{now}', f'{H.REL}:{now + 1000}'
    recs = [{'v': 3, 'id': ID1, 'mbid': H.REL, 'at': now, 'start': now - 60000, 'ms': 60000, 'src': 'discogs', 'supp': [], 'rel': {'title': 'Cascades', 'before': 0},
             'own': 0, 'ocr': None,
             'rels': [stat_rel('n', 'instrument', 'recording', 'artist', 'g1', 'Jane; "J"', ['piano']), stat_rel('n', 'producer', 'release', 'artist', 'g2', '=Joe')]},
            {'v': 3, 'id': ID2, 'mbid': H.REL, 'at': now + 1000, 'start': None, 'ms': None, 'src': 'text', 'supp': [], 'rel': None, 'own': 0, 'ocr': None,
             'rels': [stat_rel('n', 'recorded at', 'recording', 'place', 'p1', 'Zojoji Hall')]}]
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        pg.evaluate(STAT_SEED, recs)
        H.open_dashboard(pg)
        H.settle(pg, 600)
        H.open_settings(pg, 'cache')
        H.settle(pg, 500)
        purpose = pg.evaluate("(document.querySelector('[data-el=settings] .dci-statio') || {}).parentElement ? document.querySelector('[data-el=settings] .dci-statio').parentElement.textContent.replace(/\\s+/g, ' ') : ''")
        with pg.expect_download() as dl:
            pg.click('[data-el=settings] [data-act=stats-export][data-kind=json]')
        jpath = dl.value.path()
        data = json.loads(open(jpath, encoding='utf-8').read())
        with pg.expect_download() as dl2:
            pg.click('[data-el=settings] [data-act=stats-export][data-kind=csvx]')  # ([Z-STATSJSON] 3.145.0: "CSV (Excel)")
        raw = open(dl2.value.path(), encoding='utf-8').read()
        csv = raw.lstrip('\ufeff').splitlines()
        rows = [ln.split(';') for ln in csv]
        print('A) JSON:', data['format'], [r['id'] for r in data['submissions']], '| CSV:', csv[:3], len(csv), '| BOM:', raw.startswith('\ufeff'), '| Zweck:', 'other programs' in purpose)
        head = rows[0]
        sec = head.index('seconds of the record') if 'seconds of the record' in head else -1
        # ([Z-STATSJSON] 3.145.0) the JSON in format 2 (submissions, relationships)
        results.append(data['format'] == 'mb-vibecode-statistics' and data['format_version'] == 2 and sorted(r['id'] for r in data['submissions']) == [ID1, ID2] and data['submissions'][0]['relationships']
                       and raw.startswith('\ufeff') and csv[0].startswith('id;record;confirmed;release;release title;source;kind;relationship') and len(csv) == 4
                       and '"Jane; ""J"""' in csv[1] and ";'=Joe;" in csv[2] and ';Cascades;' in csv[1] and sec > 0
                       and csv[1].split(';')[-2] == '60' and csv[2].split(';')[-2] == '' and 'other programs' in purpose and 'several browsers' in purpose)
        pg.evaluate(STAT_SEED, recs[:1])
        bad = [{**recs[1], 'id': '00000000-0000-0000-0000-000000000000:5'}, {**recs[1], 'id': f'{H.REL}:7', 'at': 7, 'rels': [1]},
               {**recs[1], 'id': f'{H.REL}:8', 'at': 8, 'rels': [{**recs[1]['rels'][0], 'i': 5}]}]
        tmp = tempfile.mkdtemp()
        fpath = f'{tmp}/stats.json'
        # (a file of format 1, as exported until 3.144.0: still read)
        json.dump({'format': 'mb-vibecode-statistics', 'version': 1, 'records': recs + [recs[1]] + bad}, open(fpath, 'w', encoding='utf-8'))
        pg.set_input_files('[data-el=settings] [data-stats-import]', fpath)
        pg.wait_for_function("(document.querySelector('[data-el=settings] [data-el=statio-status]') || {}).textContent && /added/.test(document.querySelector('[data-el=settings] [data-el=statio-status]').textContent)", timeout=10000)
        b1 = [pg.evaluate("document.querySelector('[data-el=settings] [data-el=statio-status]').textContent"), sorted(r['id'] for r in pg.evaluate(STAT_COUNT))]
        H.open_stats(pg)
        pg.wait_for_selector('.dci-stats-tile', timeout=10000)
        tiles = pg.evaluate("Object.fromEntries([...document.querySelectorAll('.dci-stats-tile')].map(t => [t.dataset.stat, t.querySelector('.dci-stats-num').textContent.trim()]))")
        print('B)', b1, '| Kacheln:', tiles)
        results.append(b1[0] == 'stats.json'.join(['1 record added from ', ' (2 here already, 3 not readable)']) and b1[1] == [ID1, ID2] and tiles.get('rels') == '3')
        H.open_settings(pg, 'cache')
        H.settle(pg, 300)
        pg.set_input_files('[data-el=settings] [data-stats-import]', dl2.value.path())
        H.settle(pg, 800)
        c0 = pg.evaluate("document.querySelector('[data-el=settings] [data-el=statio-status]').textContent")
        H.open_settings(pg, 'general')
        pg.click('[data-el=settings] .dci-iolog > summary')
        H.settle(pg, 300)
        io = pg.evaluate("[...document.querySelectorAll('[data-el=settings] .dci-iolist li')].map(li => li.textContent.replace(/\\s+/g, ' ').trim())")
        print('C)', c0, '| Log:', io, '| Fehler:', errs)
        results.append(c0.endswith('is no file of statistics (JSON exported by this script)') and len(io) == 4 and io[0].startswith('⇩ I') and 'rejected' in io[0]
                       and io[1].startswith('⇩ I') and 'statistics (JSON)' in io[1] and '1 imported, 5 skipped' in io[1] and io[2].startswith('⇧ E')
                       and 'statistics (CSV)' in io[2] and io[3].startswith('⇧ E') and not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_dnda387():
    """Credits Importer 3.87.0 (collected item Z-DNDA): ⚙ Settings → Dates & tracks → "Drag & drop" – the five switches exactly below
    each other: their left edges, the line between "adds" and "replaces" and their right edges the same in every row (until 3.86.0 each
    switch right after its text). Narrow (520 px): the place above its switch."""
    results = []
    GEO = """[...document.querySelectorAll('[data-el=settings] [data-el=drop-grid] .dci-seg')].map(s => { const b = s.querySelectorAll('button');
      const r = s.getBoundingClientRect(); return [Math.round(r.left), Math.round(b[0].getBoundingClientRect().right), Math.round(r.right), Math.round(r.top)]; })"""
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.open_settings(pg, 'dates')
        g = pg.evaluate(GEO)
        print('A)', g)
        same = lambda k: len({x[k] for x in g}) == 1
        results.append(len(g) == 5 and same(0) and same(1) and same(2))
        pg.set_viewport_size({'width': 520, 'height': 900})
        H.settle(pg, 300)
        n = pg.evaluate("""(() => { const p = document.querySelector('[data-el=drop-grid] .dci-drop-place').getBoundingClientRect();
          const s = document.querySelector('[data-el=drop-grid] .dci-seg').getBoundingClientRect(); return s.top >= p.bottom - 1; })()""")
        print('B)', n)
        results.append(n)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_srr391():
    """Credits Importer 3.91.0 (collected item Z-SRR, rule S143): the card "Per release" (group Releases).
    A) This browser – release m1 (5 relationships: 4 on recordings, 1 on the release; 4 recordings) and m2 (two submissions: 2 + 1 on
       recordings; 2 recordings): relationships 4 / 4, on Recording 3.5 / 3.5, on Release 0.5 / 0.5, recordings 3 / 3, relationships per
       recording 1.25 / 1.25 (average / median).
    B) Global (per_release of the edit dump, the core's recordings): its numbers in the card "Per release".
    C) Rule S143 off: no card."""
    results = []
    PATH = '/proto-beep/MBvibecode/stats/stats/mb-vibecode-credits-importer-global.json'
    data = {'script': 'MB x Vibecode: Credits Importer', 'dump': '20261108-002222', 'totals': {'edits': 10, 'submissions': 2, 'editors': 1},
            'by_month': {'2026-11': {'edits': 10, 'submissions': 2, 'editors': 1}}, 'by_version': {'3.91.0': {'edits': 10}}, 'by_source': {'discogs': 2},
            'per_release': {'n': 2, 'rels': {'mean': 2.0, 'median': 2.0}, 'by_level': {'recording': {'mean': 1.5, 'median': 1.5}, 'release': {'mean': 0.5, 'median': 0.5}}},
            'credits': {'credited_as': {'n': 1, 'of': 4}}, 'records': {'day': {'d': '2026-11-03', 'n': 7}, 'works': {'n': 2, 'd': '2026-11-04'}}, 'core': {
                'records': {'rel': {'mbid': 'aaaaaaaa-2222-4000-8000-000000000001', 'title': 'Top Release', 'n': 9}, 'rec': {'gid': 'bbbbbbbb-2222-4000-8000-000000000001', 'title': 'Top Rec', 'n': 4}},
                'dump': '20261108-002222', 'artists': {'n': 3, 'of': 4, 'types': {'Person': 2}, 'genders': {}, 'decades': {}, 'countries': {}, 'towns': {}, 'centuries': {}, 'posthumous': {'n': 0, 'of': 0}},
                'releases': {'n': 2, 'media': {'single': 2}, 'rg_primary': {'Album': 2}, 'rg_secondary': {}, 'languages': {'eng': 2}, 'scripts': {'Latn': 2}},
                'lengths': {'recordings': 2, 'median_ms': 150000, 'mean_ms': 150000.0}, 'role_credits': {'n': 2, 'of': 5},
                'per_release': {'n': 2, 'recordings': {'mean': 2.0, 'median': 2.0}, 'rels_per_recording': {'mean': 0.8333, 'median': 0.8333}}}}
    H.RAW_GITHUB[PATH] = json.dumps(data)
    CARD = """(sel) => { const c = document.querySelector(sel); return c ? [...c.querySelectorAll('tbody tr')].map(t => [...t.children].map(x => x.textContent.trim()).join(' | ')) : null; }"""
    for off in (False, True):
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            if off:
                pg.evaluate("localStorage.setItem('dci-rules-off', JSON.stringify(['S143']))")
            pg.wait_for_selector('#dci-open', timeout=20000)
            now = pg.evaluate("Date.now()")
            rel1 = {'title': 'A', 'year': 1985, 'country': 'JP', 'formats': ['CD'], 'labels': ['ECM'], 'before': 0, 'recs': 4}
            rel2 = {'title': 'B', 'year': 1993, 'country': 'CA', 'formats': ['CD'], 'labels': ['Intakt'], 'before': 0, 'recs': 2}
            ins = lambda g: stat_rel('n', 'instrument', 'recording', 'artist', g, 'X', ['piano'])
            recs = [{'v': 3, 'id': 'a:1', 'mbid': 'm1', 'at': now - 9000, 'start': now - 20000, 'ms': 11000, 'src': 'discogs', 'supp': [], 'rel': rel1, 'own': 0, 'ocr': None,
                     'rels': [ins('g1'), ins('g2'), ins('g3'), ins('g4'), stat_rel('n', 'producer', 'release', 'artist', 'g5', 'P')]},
                    {'v': 3, 'id': 'b:1', 'mbid': 'm2', 'at': now - 5000, 'start': now - 8000, 'ms': 3000, 'src': 'discogs', 'supp': [], 'rel': rel2, 'own': 0, 'ocr': None,
                     'rels': [ins('g1'), ins('g2')]},
                    {'v': 3, 'id': 'b:2', 'mbid': 'm2', 'at': now - 1000, 'start': now - 2000, 'ms': 1000, 'src': 'text', 'supp': [], 'rel': rel2, 'own': 0, 'ocr': None,
                     'rels': [ins('g3')]}]
            pg.evaluate(STAT_SEED, recs)
            H.open_dashboard(pg)
            H.settle(pg, 600)
            H.open_stats(pg)
            H.settle(pg, 600)
            a = pg.evaluate(CARD, '[data-el=stats-perrelease]')
            grp = pg.evaluate("(c => c ? c.closest('.dci-stats-group').dataset.group : null)(document.querySelector('[data-el=stats-perrelease]'))")
            if off:
                print('C)', a)
                results.append(a is None)
                results.append(not errs)
                b.close()
                continue
            pg.click('[data-act=stats-scope][data-scope=global]')
            H.wait_for(pg, "!!document.querySelector('[data-el=stats-global-core]')", 20)
            gl = pg.evaluate(CARD, '[data-el=stats-global-perrelease]')
            # ([Z-STATTOP] 3.195.0, S351) the records of all users
            grec = pg.evaluate("(c => c ? [...c.querySelectorAll('li')].map(li => [li.textContent.replace(/\\s+/g, ' ').trim(), [...li.querySelectorAll('a')].map(x => x.getAttribute('href'))]) : null)(document.querySelector('[data-el=stats-global-gtoprecords]'))")
            print('A)', grp, a)
            print('B)', gl, grec)
            results.append(grec == [['Release with the most relationships Top Release 9', ['/release/aaaaaaaa-2222-4000-8000-000000000001']],
                                    ['Recording with the most relationships Top Rec 4', ['/recording/bbbbbbbb-2222-4000-8000-000000000001']],
                                    ['Most works created at once 2026-11-04 2', []], ['Day with the most relationships 2026-11-03 7', []]])
            results.append(grp == 'releases' and a == ['Relationships | 4 | 4', 'on Recording | 3.5 | 3.5', 'on Release | 0.5 | 0.5', 'Recordings | 3 | 3', 'Relationships per recording | 1.3 | 1.3'])
            results.append(gl == ['Relationships | 2 | 2', 'on Recording | 1.5 | 1.5', 'on Release | 0.5 | 0.5', 'Recordings | 2 | 2', 'Relationships per recording | 0.8 | 0.8'])
            results.append(not errs)
            b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_profnew3108():
    """Credits Importer 3.108.0 (collected item Z-PROFNEW): "＋ New profile" in ⚙ Settings → Profiles – a copy of the profile in use.
    A) "Profile 1" in use (full view, S078 off): "＋ New profile" → "Profile 2 · <date time>", in use at once, its name field focused;
       the settings as before (full, S078 off); the log "a copy of “Profile 1”".
    B) "Standard" chosen, "＋ New profile" → "Profile 3 · …" with the defaults (compact, S078 on); a setting changed there stays in it
       ("Standard" unchanged)."""
    H.RULES_OFF = ['S078']
    PROFS = "JSON.parse(localStorage.getItem('dci-profiles') || '[]').map(p => p.name)"
    ACTIVE = "JSON.parse(localStorage.getItem('dci-profile') || 'null')"
    STATE = """[document.getElementById('dci-overlay').classList.contains('dci-compact') ? 'compact' : 'full',
      (JSON.parse(localStorage.getItem('dci-rules-off') || '[]')).includes('S078') ? 'S078 off' : 'S078 on']"""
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
            H.open_settings(pg, 'profiles')
            pg.click('[data-el=settings] [data-act=profile-new]')
            H.settle(pg, 500)
            a = [pg.evaluate(PROFS), pg.evaluate(ACTIVE), pg.evaluate(STATE),
                 pg.evaluate("document.activeElement && document.activeElement.dataset.f === 'profile-name' ? document.activeElement.value : null"),
                 [x[9:] for x in pg.locator('#dci-log li').all_inner_texts() if 'a copy of' in x]]
            print('A)', a)
            results.append(len(a[0]) == 2 and a[0][0] == 'Profile 1' and a[0][1].startswith('Profile 2 · 20') and a[1] not in ('p1', 'std') and a[2] == ['full', 'S078 off']
                           and a[3] == a[0][1] and any('a copy of “Profile 1”' in x for x in a[4]))
            pg.select_option('#dci-profile', 'std')
            H.settle(pg, 800)
            H.open_settings(pg, 'profiles')
            pg.click('[data-el=settings] [data-act=profile-new]')
            H.settle(pg, 500)
            p3 = pg.evaluate(ACTIVE)
            b1 = [pg.evaluate(PROFS), pg.evaluate(STATE)]
            H.open_settings(pg, 'appearance')
            pg.locator('[data-el=settings] [data-set=ded-box]').evaluate('b => b.click()')
            H.settle(pg, 500)
            b2 = [pg.evaluate(PROFS), pg.evaluate(ACTIVE) == p3, pg.evaluate("JSON.parse(localStorage.getItem('dci-profiles')).find(p => p.name.startsWith('Profile 3')).values['dci-ded-box']")]
            print('B)', b1, b2, '| Fehler:', errs)
            results.append(len(b1[0]) == 3 and b1[0][2].startswith('Profile 3 · ') and b1[1] == ['compact', 'S078 on'] and len(b2[0]) == 3 and b2[1] and b2[2] == 'false' and not errs)
            b.close()
    finally:
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_devtab3108():
    """Credits Importer 3.108.0 (collected items Z-DEVTAB, Z-CONN2): the tabs "ⓘ MusicBrainz" and "Developer".
    A) Without developer mode: "ⓘ MusicBrainz" after "ⓘ Connections" (seven lines – API, /ws/js, the relationship editor, the release page,
       the forms, the dumps, the Cover Art Archive – each with its link, reads/writes and its details folded); no "Developer".
    B) Developer mode: "Developer" last – developer mode, "Line of the release page: show why …", "Compared with MusicBrainz: show why …",
       "Start diagnosis", "Developer statistics …", the instruments' tree (from the file of the dump "test", its change "tzouras");
       Sources without the switches. "Start diagnosis" pressed; "Developer statistics …" opens the statistics."""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.open_settings(pg, 'musicbrainz')
        tabs = pg.evaluate("[...document.querySelectorAll('[data-el=settings] .dci-set-tab')].map(b => b.dataset.topic)")
        rows = pg.evaluate("""[...document.querySelectorAll('[data-el=settings] tr[data-mbdata]')].map(r => [r.dataset.mbdata, (r.querySelector('a') || {}).href || '',
          (r.querySelector('[data-rw]') || {}).dataset.rw, !!r.querySelector('details:not([open]) summary')])""")
        print('A)', tabs[-3:], rows)
        results.append(tabs[-3:] == ['connections', 'musicbrainz', 'beta'] and [r[0] for r in rows] == ['ws2', 'wsjs', 'editor', 'page', 'forms', 'dump', 'caa']
                       and all(r[1].startswith('https://') and r[3] for r in rows) and dict((r[0], r[2]) for r in rows)['wsjs'] == 'both')
        pg.evaluate("localStorage.setItem('dci-dev', 'true')")
        pg.reload()
        pg.add_script_tag(content=H.MAIN)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 800)
        H.open_settings(pg, 'sources')
        src = pg.locator('[data-el=settings] [data-set=gap-why], [data-el=settings] [data-set=dsup-why]').count()
        H.open_settings(pg, 'developer')
        tabs2 = pg.evaluate("[...document.querySelectorAll('[data-el=settings] .dci-set-tab')].map(b => b.dataset.topic)")
        dev = pg.evaluate("""(() => { const s = document.querySelector('[data-el=settings]'); return ['dev-mode', 'gap-why', 'dsup-why'].map(k => !!s.querySelector(`[data-set=${k}]`))
          .concat([!!s.querySelector('[data-act=dev-diag]'), !!s.querySelector('[data-act=dev-stats]'), (s.querySelector('[data-el=dev-tree]') || {}).textContent || '']); })()""")
        pg.click('[data-el=settings] [data-act=dev-diag]')
        H.settle(pg, 300)
        diag = pg.locator('[data-el=settings] [data-act=dev-diag]').get_attribute('aria-pressed')
        pg.click('[data-el=settings] [data-act=dev-diag]')
        H.settle(pg, 300)
        pg.click('[data-el=settings] [data-act=dev-stats]')
        H.settle(pg, 800)
        stats = pg.evaluate("!!document.querySelector('[data-el=stats]') && !document.querySelector('[data-el=stats]').hidden")
        tree = ' '.join(dev[5].split())
        print('B)', src, tabs2[-3:], dev[:5], tree[:200], diag, stats, '| Fehler:', errs)
        results.append(src == 0 and tabs2[-3:] == ['musicbrainz', 'beta', 'developer'] and dev[:5] == [False, True, True, True, True]
                       and 'dump test' in tree and 'tzouras' in tree and diag == 'true' and stats and not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_settabs3136():
    """Credits Importer 3.136.0 (collected item Z-SETTABS): the tabs with subheadings (not folding), in an order of priority –
    General: Language, Log; Appearance: Window, Colours, Entries, Symbols and boxes, Mapping rules; Sources: Order of the sources, Release
    editor and release page, MusicBrainz search, Text from cover art; Works: Lookups of works, Works matrix, Suites; Staging: Staging and its
    limits, Edit note, Live comments, Open items; Cache: Remember, Statistics. The matrix of an entry (events shared, lines shown, compact by,
    attributes) under Appearance → Entries, no more under Staging; "Developer mode" only in the tab "Developer" (always there); the switch of
    the works matrix "Performance dates onto linked works" also under Works → Works matrix (stored as in the matrix)."""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        heads = {}
        sets = {}
        for tab in ('general', 'appearance', 'sources', 'works', 'staging', 'cache'):
            H.open_settings(pg, tab)
            H.settle(pg, 200)
            heads[tab] = pg.evaluate("[...document.querySelectorAll('.dci-set-pane .dci-set-h')].map(h => h.textContent.trim())")
            sets[tab] = pg.evaluate("[...document.querySelectorAll('.dci-set-pane [data-set], .dci-set-pane [data-act]')].map(x => x.dataset.set || x.dataset.act)")
        print('A)', heads)
        # ([Z-SETTABS2] 3.137.0) General with "Developer" (its switch), Sources with "Discogs & Bandcamp"
        results.append(heads['general'] == ['Language', 'Log', 'Stored', 'Import', 'Developer'] and heads['appearance'] == ['Window', 'Colours', 'Entries', 'Symbols and boxes', 'Mapping rules']
                       and heads['sources'][:5] == ['Order of the sources', 'Trust of the sources', 'Release editor and release page', 'Discogs & Bandcamp', 'MusicBrainz search']  # ([3.148.0] Z-SRCTRUST)
                       and heads['works'] == ['Lookups of works', 'Works matrix', 'Suites', '✨ Answer all']  # ([Z-WORKMAGIC] 3.155.0) and heads['staging'][0] == 'Staging and its limits'
                       and 'Live comments' in heads['staging'] and heads['cache'] == ['Remember', 'Statistics'] and not pg.evaluate("!!document.querySelector('.dci-set-pane details')"))
        moved = ['ev-shared', 'em-show', 'em-by-default', 'em-attr']
        print('B) Appearance:', [x for x in sets['appearance'] if x in moved], '| Staging:', [x for x in sets['staging'] if x in moved],
              '| dev-mode in General:', 'dev-mode' in sets['general'])
        results.append(all(x in sets['appearance'] for x in moved) and not any(x in sets['staging'] for x in moved)
                       and 'dev-mode' in sets['general'] and 'work-dates' in sets['works'])
        H.open_settings(pg, 'works')
        pg.uncheck('.dci-set-pane [data-set=work-dates]')
        H.settle(pg, 300)
        stored = pg.evaluate("localStorage.getItem('dci-work-dates')")
        print('C) work-dates aus:', stored)
        results.append(stored == 'false')
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_settabs3137():
    """Credits Importer 3.137.0 (collected item Z-SETTABS2): the settings in two columns ("A compact").
    A) Appearance: every setting a row of two columns – its name right-aligned without a colon ("View", "Layout", "Symbols"), its choices in
       one line, all starting at the same place; switches in the right column.
    B) A dot after a name that differs from the default, its tooltip the default ("Default: Compact"); none at the defaults.
    C) Short names with an explanation below ("Offer the order of the entries" – “Order:” in the line “Level for all rows”).
    D) A switch below the one it depends on, greyed out and not to be used while that is off ("Also when nothing seems to be missing",
       "Relationships per round"); the colours of the levels indented below their switch.
    E) The tabs: "Developer" only in developer mode, its switch in General; then last, after "Beta". Sources: "Discogs & Bandcamp" with the
       track pages of Bandcamp and the aliases of Discogs.
    F) The messages of the import hidden while the settings are open (back when they close).
    G) Source pages: the switches of the companion as switches ("Discogs status" off: stored).
    H) A narrow menu: the name above its choices."""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        # ([Z-COMPSETTINGS] 3.201.0) the companion seen before: its switches in ⚙ → Source pages
        pg.evaluate("localStorage.setItem('dci-companion-seen', JSON.stringify({ version: '1.23.0', at: Date.now() }))")
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        pg.set_viewport_size({'width': 1400, 'height': 1000})
        msgs0 = pg.evaluate("[...document.querySelectorAll('[data-el=msgs] .dci-msg')].filter(m => m.getClientRects().length).length")
        H.open_settings(pg, 'appearance')
        H.settle(pg, 300)
        a = pg.evaluate("""(() => { const pane = document.querySelector('.dci-set-pane');
          const rows = [...pane.querySelectorAll('.dci-set-row')];
          const fields = rows.filter(r => r.classList.contains('dci-set-field'));
          const lefts = new Set(fields.map(r => Math.round(r.querySelector('.dci-set-ctl').getBoundingClientRect().left)));
          const names = fields.map(r => r.querySelector('.dci-set-lbl').textContent.trim()).filter(Boolean);
          const al = fields.filter(r => r.querySelector('.dci-set-lbl').textContent.trim()).map(r => getComputedStyle(r.querySelector('.dci-set-lbl')).textAlign);
          const segs = [...pane.querySelectorAll('.dci-set-ctl > .dci-seg')].map(x => x.getBoundingClientRect().height);
          return { all: rows.length === fields.length, lefts: [...lefts], names, colon: names.some(n => /:$/.test(n)), al: [...new Set(al)], oneLine: Math.max(...segs) < 40 }; })()""")
        print('A)', a['all'], a['lefts'], a['colon'], a['al'], a['oneLine'], a['names'][:12])
        results.append(a['all'] and len(a['lefts']) == 1 and not a['colon'] and a['al'] == ['right'] and a['oneLine']
                       and all(x in a['names'] for x in ['View', 'Layout', 'Symbols', 'Place']))
        DOTS = "[...document.querySelectorAll('.dci-set-pane .dci-set-dot')].map(d => [d.closest('.dci-set-row').querySelector('.dci-set-lbl').textContent.trim() || d.closest('.dci-set-row').textContent.trim(), d.title])"
        b1 = pg.evaluate(DOTS)
        pg.click('.dci-set-pane [data-act=view][data-view=compact]')
        H.settle(pg, 300)
        b2 = pg.evaluate(DOTS)
        print('B)', b1, '→', b2)
        results.append(['View', 'Default: Compact'] in b1 and not any(x[0] == 'View' for x in b2))
        c = pg.evaluate("""(() => { const cb = document.querySelector('.dci-set-pane [data-f=sort-on]').closest('.dci-set-row');
          return [cb.querySelector('label').textContent.trim(), (cb.querySelector('.dci-set-hint') || {}).textContent]; })()""")
        print('C)', c)
        results.append(c == ['Offer the order of the entries', '“Order:” in the line “Level for all rows”'])
        H.open_settings(pg, 'sources')
        pg.uncheck('.dci-set-pane [data-set=gap-on]')
        H.settle(pg, 300)
        H.open_settings(pg, 'staging')
        pg.uncheck('.dci-set-pane [data-f=stage-cap]')
        H.settle(pg, 300)
        d1 = pg.evaluate("(() => { const i = document.querySelector('.dci-set-pane [data-set=cap-limit]'); return [i.disabled, i.closest('.dci-set-row').classList.contains('dci-set-off')]; })()")
        H.open_settings(pg, 'sources')
        d2 = pg.evaluate("(() => { const i = document.querySelector('.dci-set-pane [data-set=gap-none]'); const r = i.closest('.dci-set-row'); return [i.disabled, r.classList.contains('dci-set-sub'), r.classList.contains('dci-set-off'), getComputedStyle(r.querySelector('.dci-set-ctl')).opacity]; })()")
        pg.check('.dci-set-pane [data-set=gap-on]')
        pg.check('.dci-set-pane [data-f=stage-cap]') if pg.locator('.dci-set-pane [data-f=stage-cap]').count() else None
        H.settle(pg, 300)
        d3 = pg.evaluate("document.querySelector('.dci-set-pane [data-set=gap-none]').disabled")
        H.open_settings(pg, 'appearance')
        # ([Z-E9REVIEW] 3.263.0) the colours one after the other (flex), wrapping where they do not fit (before: a grid of four)
        d4 = pg.evaluate("(() => { const p = document.querySelector('.dci-set-pane .dci-lvl-pick').closest('.dci-set-row'); return [p.classList.contains('dci-set-sub'), getComputedStyle(p.querySelector('.dci-lvl-pick')).display]; })()")
        # ((review) "Ask before the work lookups from …" counts for every work lookup: not greyed out with the lookups of the artists' works off
        H.open_settings(pg, 'works')
        pg.uncheck('.dci-set-pane [data-set=aw-on]')
        H.settle(pg, 300)
        d5 = pg.evaluate("[document.querySelector('.dci-set-pane [data-set=awAsk]').disabled, document.querySelector('.dci-set-pane [data-set=awMax]').disabled]")
        pg.check('.dci-set-pane [data-set=aw-on]')
        H.settle(pg, 300)
        H.open_settings(pg, 'appearance')
        print('D)', d1, d2, d3, d4, d5)
        results.append(d1 == [True, True] and d2[:3] == [True, True, True] and float(d2[3]) < 1 and d3 is False and d4 == [True, 'flex'] and d5 == [False, True])
        TABS = "[...document.querySelectorAll('.dci-set-tab')].map(t => t.dataset.topic)"
        e1 = pg.evaluate(TABS)
        H.open_settings(pg, 'general')
        devrow = pg.evaluate("!!document.querySelector('.dci-set-pane [data-set=dev-mode]')")
        pg.check('.dci-set-pane [data-set=dev-mode]')
        H.settle(pg, 300)
        e2 = pg.evaluate(TABS)
        H.open_settings(pg, 'developer')
        e3 = pg.evaluate("({ dev: !!document.querySelector('.dci-set-pane [data-set=dev-mode]'), tools: !!document.querySelector('.dci-set-pane [data-set=gap-why]') })")
        H.open_settings(pg, 'general')
        pg.uncheck('.dci-set-pane [data-set=dev-mode]')
        H.settle(pg, 300)
        H.open_settings(pg, 'sources')
        e4 = pg.evaluate("""(() => { const h = [...document.querySelectorAll('.dci-set-pane .dci-set-h')]; const i = h.findIndex(x => x.textContent.trim() === 'Discogs & Bandcamp');
          if (i < 0) return null; const sets = []; let n = h[i].nextElementSibling; while (n && !n.matches('.dci-set-h')) { n.querySelectorAll('[data-set], [data-f]').forEach(x => sets.push(x.dataset.set || x.dataset.f)); n = n.nextElementSibling; } return sets; })()""")
        print('E)', e1[-3:], devrow, e2[-3:], e3, e4)
        results.append('developer' not in e1 and e1[-1] == 'beta' and devrow and e2[-2:] == ['beta', 'developer'] and e3 == {'dev': False, 'tools': True}
                       and e4 == ['bc-tracks', 'alias-max'])
        f1 = pg.evaluate("[...document.querySelectorAll('[data-el=msgs] .dci-msg')].filter(m => m.getClientRects().length).length")
        pg.locator('.dci-head [data-act=settings-open]').evaluate('b => b.click()')
        H.settle(pg, 300)
        f2 = pg.evaluate("[...document.querySelectorAll('[data-el=msgs] .dci-msg')].filter(m => m.getClientRects().length).length")
        print('F)', msgs0, f1, f2)
        results.append(msgs0 >= 1 and f1 == 0 and f2 == msgs0)
        H.open_settings(pg, 'discogs')
        g0 = pg.evaluate("(() => { const i = document.querySelector('.dci-set-pane input[type=checkbox][data-dg-status]'); return i ? i.checked : null; })()")
        pg.click('.dci-set-pane input[data-dg-status]')
        H.settle(pg, 300)
        g1 = [pg.evaluate("localStorage.getItem('dci-dg-status')"), pg.evaluate("document.querySelector('.dci-set-pane input[data-dg-status]').checked"),
              pg.evaluate("!!document.querySelector('.dci-set-pane input[data-dg-status]').closest('.dci-set-row').querySelector('.dci-set-dot')")]
        print('G)', g0, g1)
        results.append(g0 is True and g1 == ['false', False, True])
        pg.set_viewport_size({'width': 480, 'height': 1000})
        H.settle(pg, 400)
        H.open_settings(pg, 'appearance')
        h = pg.evaluate("""(() => { const r = [...document.querySelectorAll('.dci-set-pane .dci-set-field')].find(x => x.querySelector('.dci-set-lbl').textContent.trim() === 'Layout');
          const l = r.querySelector('.dci-set-lbl').getBoundingClientRect(), c = r.querySelector('.dci-set-ctl').getBoundingClientRect(); return [c.top >= l.bottom - 1, Math.abs(c.left - l.left) < 3]; })()""")
        print('H)', h)
        results.append(h == [True, True])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_gstnew3139():
    """Credits Importer 3.139.0 (collected item Z-GSTNEW): "Global" with what the dump gives of the statistics of 3.131.0 – What: "Supplemented
    instead of new" (the share of the submissions with a supplement of another source, by that source, dates and role credits added) and
    "Remixes and commissions"; Sources: "Sources of the submissions" (with their supplements, "Discogs + Bandcamp"). A file of before has none."""
    results = []
    PATH = '/proto-beep/MBvibecode/stats/stats/mb-vibecode-credits-importer-global.json'
    data = {'script': 'MB x Vibecode: Credits Importer', 'dump': '20261115-002222', 'totals': {'edits': 10, 'submissions': 2, 'editors': 1},
            'by_month': {'2026-11': {'edits': 10, 'submissions': 2, 'editors': 1}}, 'by_version': {'3.139.0': {'edits': 10}}, 'by_source': {'discogs': 2},
            'supplements': {'bandcamp': 1}, 'done': {'credit relationships': 8, 'dates added': 3, 'role credits added': 2},
            'supplemented': {'n': 1, 'of': 2}, 'source_mix': {'discogs+bandcamp': 1, 'discogs': 1, 'other': 1, 'pasted text+x': 0, 'zzz': 1}, 'remixes': {'remixer': 2, 'remix_of': 1, 'commissioned': 0},
            'credits': {'credited_as': {'n': 1, 'of': 4}}}
    H.RAW_GITHUB[PATH] = json.dumps(data)
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.open_stats(pg)
        pg.click('[data-act=stats-scope][data-scope=global]')
        H.wait_for(pg, "!!document.querySelector('[data-el=stats-global-core]')", 20)
        groups = pg.evaluate("[...document.querySelectorAll('[data-el=stats-global-core] .dci-stats-group')].map(g => [g.dataset.group, [...g.querySelectorAll('.dci-stats-card')].map(c => c.dataset.card)])")
        TXT = "(k) => { const c = document.querySelector(`[data-el=stats-global-core] .dci-stats-card[data-card='g:${k}']`); return c ? [...c.querySelectorAll('p, li')].map(x => x.textContent.replace(/\\s+/g, ' ').trim()) : null; }"
        texts = {k: pg.evaluate(f"({TXT})('{k}')") for k in ('suppl', 'remixes', 'gsources', 'gsupp')}
        print('A)', groups, '\n  ', texts)
        # ((review) "Supplemented by another source" a card of its own; "Supplemented instead of new" as in this browser
        results.append(['g:what', ['g:suppl', 'g:remixes']] in groups and ['g:sources', ['g:gsources', 'g:gsupp']] in groups)
        results.append(texts['gsupp'] == ['50 % of the submissions with an added source (1 of 2)', 'Bandcamp 1']
                       and texts['suppl'] == ['dates added to relationships in MusicBrainz 3', 'role credits added to relationships in MusicBrainz 2'])
        results.append(texts['remixes'] and 'remixers 2' in texts['remixes'] and '“remix of” 1' in texts['remixes'])
        # ((review) the same label once, its numbers together: "other" and an unknown kind)
        results.append(texts['gsources'] == ['other 2', 'Discogs + Bandcamp 1', 'Discogs 1', 'pasted text + other 0'])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_setdot3142():
    """Credits Importer 3.142.0 (collected item Z-SETDOT; answer of 2026-11-13 09:28): the dot of a setting not on its default in a column of its
    own between the name and the choices – always there, so nothing moves when it comes or goes.
    A) Appearance: every row of a setting has the slot; the name's right edge and the choices' left edge the same with and without the dot
       ("View": Full ↔ Compact), the dot between them.
    B) A switch (Sources → "Show the line …"): its box at the same place with and without the dot.
    C) A narrow dashboard: the dot right after the name, the choices below at the name's left edge."""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        pg.set_viewport_size({'width': 1400, 'height': 1000})
        H.open_settings(pg, 'appearance')
        H.settle(pg, 300)
        POS = """(sel) => { const r = document.querySelector(sel).closest('.dci-set-row'); const l = r.querySelector('.dci-set-lbl').getBoundingClientRect(),
          c = r.querySelector('.dci-set-ctl').getBoundingClientRect(), d = r.querySelector('.dci-set-dot'); const dr = d && d.getBoundingClientRect();
          return { lr: Math.round(l.right), cl: Math.round(c.left), dot: !!d, between: !!d && dr.left >= l.right - 1 && dr.right <= c.left + 1 }; }"""
        slots = pg.evaluate("[...document.querySelectorAll('.dci-set-pane .dci-set-field')].every(r => r.querySelector(':scope > .dci-set-dotslot'))")
        a1 = pg.evaluate(POS, '.dci-set-pane [data-act=view][data-view=compact]')
        pg.click('.dci-set-pane [data-act=view][data-view=compact]')
        H.settle(pg, 300)
        a2 = pg.evaluate(POS, '.dci-set-pane [data-act=view][data-view=compact]')
        print('A)', slots, a1, a2)
        results.append(slots and a1['dot'] != a2['dot'] and a1['lr'] == a2['lr'] and a1['cl'] == a2['cl'] and (a1['between'] or a2['between']))
        H.open_settings(pg, 'sources')
        BOX = """() => { const i = document.querySelector('.dci-set-pane [data-set=gap-on]'); const r = i.getBoundingClientRect();
          return [Math.round(r.left), !!i.closest('.dci-set-row').querySelector('.dci-set-dot')]; }"""
        b1 = pg.evaluate(BOX)
        pg.click('.dci-set-pane [data-set=gap-on]')
        H.settle(pg, 300)
        b2 = pg.evaluate(BOX)
        pg.click('.dci-set-pane [data-set=gap-on]')
        print('B)', b1, b2)
        results.append(b1[0] == b2[0] and b1[1] != b2[1])
        pg.set_viewport_size({'width': 480, 'height': 1000})
        H.settle(pg, 400)
        H.open_settings(pg, 'appearance')
        c = pg.evaluate("""(() => { const r = [...document.querySelectorAll('.dci-set-pane .dci-set-field')].find(x => x.querySelector('.dci-set-dot') && x.querySelector('.dci-set-lbl').textContent.trim());
          if (!r) return null; const l = r.querySelector('.dci-set-lbl').getBoundingClientRect(), c = r.querySelector('.dci-set-ctl').getBoundingClientRect(),
          d = r.querySelector('.dci-set-dot').getBoundingClientRect(); return [d.left >= l.right - 1, Math.abs(d.top - l.top) < 12, c.top >= l.bottom - 1, Math.abs(c.left - l.left) < 3]; })()""")
        print('C)', c)
        results.append(c == [True, True, True, True])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_uniq3142():
    """Credits Importer 3.142.0 (collected item Z-UNIQ, rule S241; answer of 2026-11-13 12:28): "Linked entries" in the group "who".
    A) Two submissions: Ann (twice), Bob (made new), the label L, the place P (twice), a work W: "different artists 2 · 1 new", "different labels 1",
       "different places 1", "different areas 0", "different events 0", "different works 1".
    B) "Global": the card from the file's `linked` (no "new"); a file of before without it: no card."""
    results = []
    PATH = '/proto-beep/MBvibecode/stats/stats/mb-vibecode-credits-importer-global.json'
    data = {'script': 'MB x Vibecode: Credits Importer', 'dump': '20261115-002222', 'totals': {'edits': 10, 'submissions': 2, 'editors': 1},
            'by_month': {'2026-11': {'edits': 10, 'submissions': 2, 'editors': 1}}, 'by_version': {'3.142.0': {'edits': 10}}, 'by_source': {'discogs': 2},
            'linked': {'artist': {'n': 7}, 'label': {'n': 2}, 'place': {'n': 1}, 'area': {'n': 0}, 'event': {'n': 1}, 'work': {'n': 3}}}
    H.RAW_GITHUB[PATH] = json.dumps(data)
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        now = pg.evaluate("Date.now()")
        rel = {'title': 'A', 'year': 2020, 'country': 'US', 'formats': ['CD'], 'labels': ['L'], 'before': 0}
        mk = lambda i, rels: {'v': 3, 'id': f't:{i}', 'mbid': f'm{i}', 'at': now - i * 1000, 'start': now - 99999, 'ms': 5000, 'src': 'discogs', 'supp': [], 'rel': rel,
                              'own': 0, 'ocr': None, 'x': {'suites': {}, 'works': {}, 'live': {}, 'gaps': {}}, 'rels': rels}
        recs = [mk(1, [stat_rel('n', 'instrument', 'recording', 'artist', 'gA', 'Ann'), stat_rel('n', 'producer', 'release', 'artist', 'gB', 'Bob', nw=1),
                       stat_rel('n', 'phonographic copyright', 'release', 'label', 'gL', 'L'), stat_rel('n', 'recorded at', 'recording', 'place', 'gP', 'P')]),
                mk(2, [stat_rel('n', 'instrument', 'recording', 'artist', 'gA', 'Ann'), stat_rel('n', 'recorded at', 'recording', 'place', 'gP', 'P'),
                       stat_rel('n', 'performance', 'recording', 'work', 'gW', 'W')])]
        pg.evaluate(STAT_SEED, recs)
        H.open_dashboard(pg)
        H.settle(pg, 600)
        H.open_stats(pg)
        H.settle(pg, 700)
        groups = pg.evaluate("[...document.querySelectorAll('.dci-stats-group')].map(g => [g.dataset.group, [...g.querySelectorAll('.dci-stats-card')].map(c => c.dataset.card)])")
        LI = "(sel) => [...document.querySelectorAll(sel + ' [data-el=stats-uniq] li')].map(x => x.textContent.replace(/\\s+/g, ' ').trim())"
        a = pg.evaluate(LI, ".dci-stats-card[data-card='linked']")
        print('A)', [g for g in groups if g[0] == 'who'], a)
        results.append(any(g[0] == 'who' and g[1][:1] == ['linked'] for g in groups)
                       and a == ['different artists 2 · 1 new', 'different labels 1', 'different places 1', 'different areas 0', 'different events 0', 'different works 1'])
        pg.click('[data-act=stats-scope][data-scope=global]')
        H.wait_for(pg, "!!document.querySelector('[data-el=stats-global-core]')", 20)
        g = pg.evaluate(LI, "[data-el=stats-global-core] .dci-stats-card[data-card='g:glinked']")
        print('B)', g)
        results.append(g == ['different artists 7', 'different labels 2', 'different places 1', 'different areas 0', 'different events 1', 'different works 3'])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_statsjson3145():
    """Credits Importer 3.145.0 (collected items Z-STATSJSON, Z-SUPPREL, Z-CREATED; answers of 2026-11-13 16:22 – 2026-11-14 11:11): the
    statistics readable to other programs, the levels new or supplemented, every entry made new.
    A) The tiles: release groups, releases, recordings "new / supplemented" (a record of before: its release by what MusicBrainz had,
       the rest "not noted"); "entries newly created in MusicBrainz" 3 – a label and a series noted when MusicBrainz confirmed them,
       an artist of a submission – by kind in its tooltip.
    B) ⇧ JSON: format 2 as its JSON Schema describes it ($schema, snake_case, RFC 3339, status "new", levels, created_entries).
    C) ⇧ CSV: two files after RFC 4180 (submissions, relationships: one line each, a name with a quote quoted); ⇧ JSON Lines: one relationship a
       line; ⇧ Data Package: the two CSV files of today with their columns.
    D) The JSON imported into another browser: the same records as stored here, the entries made new with them."""
    import tempfile
    import jsonschema
    now = 1762500000000
    ID1, ID2 = f'{H.REL}:{now}', f'{H.REL}:{now + 1000}'
    A1, L1, S1 = H.uid('dddddddd', 71), H.uid('eeeeeeee', 72), H.uid('eeeeeeee', 73)
    recs = [{'v': 3, 'id': ID1, 'mbid': H.REL, 'at': now, 'start': now - 60000, 'ms': 61500, 'src': 'discogs', 'supp': ['text'], 'rel': {'title': 'Cascades', 'before': 0},
             'own': 0, 'ocr': None, 'lvl': {'release_group': 'n', 'release': 's', 'recording': {'n': 2, 's': 1}},
             'rels': [stat_rel('n', 'instrument', 'recording', 'artist', A1, 'Jane; "J"', ['piano'], nw=1, lk='created'), stat_rel('s', 'producer', 'release', 'artist', 'g2', 'Joe', d='year')]},
            {'v': 3, 'id': ID2, 'mbid': H.REL, 'at': now + 1000, 'start': None, 'ms': None, 'src': 'text', 'supp': [], 'rel': {'title': 'Cascades', 'before': 3}, 'own': 0, 'ocr': None,
             'rels': [stat_rel('n', 'recorded at', 'recording', 'place', 'p1', 'Zojoji Hall')]}]
    made = [{'at': now - 5000, 'et': 'label', 'tg': L1}, {'at': now - 4000, 'et': 'series', 'tg': S1}]
    schema = json.load(open(H.ROOT / 'schemas' / 'mb-vibecode-statistics-2.schema.json', encoding='utf-8'))
    RFC = re.compile(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}[+-]\d{2}:\d{2}$')
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        pg.evaluate(STAT_SEED, recs)
        pg.evaluate("(m) => localStorage.setItem('dci-stats-made', JSON.stringify(m))", made)
        H.open_dashboard(pg)
        H.settle(pg, 600)
        H.open_stats(pg)
        pg.wait_for_selector('.dci-stats-tile', timeout=10000)
        tiles = pg.evaluate("Object.fromEntries([...document.querySelectorAll('.dci-stats-tile')].map(t => [t.dataset.stat, [t.querySelector('.dci-stats-num').textContent.trim(), t.title]]))")
        print('A)', {k: v for k, v in tiles.items() if k.startswith('lvl') or k == 'created'})
        results.append(tiles.get('lvl.release_group', [''])[0] == '100 % / 0 %' and tiles.get('lvl.release', [''])[0] == '0 % / 100 %'
                       and tiles.get('lvl.recording', [''])[0] == '67 % / 33 %' and '1 submission of before 3.145.0 not noted' in tiles.get('lvl.recording', ['', ''])[1] and 'not noted' not in tiles.get('lvl.release_group', ['', ''])[1]
                       and tiles.get('created', [''])[0] == '3' and 'labels 1' in tiles['created'][1] and 'series 1' in tiles['created'][1] and 'artists 1' in tiles['created'][1]
                       and 'before' not in tiles)
        H.open_settings(pg, 'cache')
        H.settle(pg, 400)
        with pg.expect_download() as d0:
            pg.click('[data-el=settings] [data-act=stats-export][data-kind=json]')
        data = json.loads(open(d0.value.path(), encoding='utf-8').read())
        errs_s = [e.message for e in jsonschema.Draft202012Validator(schema).iter_errors(data)]
        s1 = next(x for x in data['submissions'] if x['id'] == ID1)
        print('B)', d0.value.suggested_filename, data['format'], data['format_version'], errs_s[:3], s1['submitted_at'], s1['levels'], s1['relationships'][0]['status'], len(data['created_entries']))
        results.append(data['$schema'].endswith('/schemas/mb-vibecode-statistics-2.schema.json') and data['format_version'] == 2 and not errs_s
                       and RFC.match(s1['submitted_at']) and RFC.match(data['exported_at']) and s1['duration_s'] == 61.5 and s1['release_mbid'] == H.REL
                       and s1['levels'] == {'release_group': 'new', 'release': 'supplemented', 'recording': {'new': 2, 'supplemented': 1}}
                       and s1['relationships'][0]['status'] == 'new' and s1['relationships'][1]['status'] == 'supplemented' and s1['relationships'][0]['target_created_in_dashboard'] is True
                       and s1['added_sources'] == ['text'] and len(data['created_entries']) == 2 and RFC.match(data['created_entries'][0]['created_at']))
        results[-1] = bool(results[-1])
        # ((review) the id of the type of its two entities: "producer" of a release, not of a recording
        tids = [x.get('type_id') for x in s1['relationships']]
        print('B) Typ-IDs:', tids)
        results.append(tids == [H.LTS[148]['gid'], H.LTS[30]['gid']])
        with pg.expect_download() as c1:
            pg.click('[data-el=settings] [data-act=stats-export][data-kind=csv]')
        with pg.expect_download() as c2:
            pass
        subs_csv = open(c1.value.path(), encoding='utf-8').read()
        rels_csv = open(c2.value.path(), encoding='utf-8').read()
        with pg.expect_download() as j1:
            pg.click('[data-el=settings] [data-act=stats-export][data-kind=jsonl]')
        jl = [json.loads(x) for x in open(j1.value.path(), encoding='utf-8').read().splitlines() if x.strip()]
        with pg.expect_download() as p1:
            pg.click('[data-el=settings] [data-act=stats-export][data-kind=dp]')
        dp = json.loads(open(p1.value.path(), encoding='utf-8').read())
        import csv as csvmod
        import io
        srows = list(csvmod.reader(io.StringIO(subs_csv)))
        rrows = list(csvmod.reader(io.StringIO(rels_csv)))
        names = [c1.value.suggested_filename, c2.value.suggested_filename]
        print('C)', names, srows[0][:5], len(srows), rrows[0][:6], len(rrows), '| JSONL:', len(jl), jl[0].get('status'), '| DP:', [(r['name'], r['path']) for r in dp['resources']])
        results.append(not subs_csv.startswith('\ufeff') and srows[0][:4] == ['submission_id', 'release_mbid', 'release_title', 'submitted_at'] and len(srows) == 3
                       and len(rrows) == 4 and '"Jane; ""J"""' in rels_csv and any(r[rrows[0].index('target_name')] == 'Jane; "J"' for r in rrows[1:])
                       and len(jl) == 3 and jl[0]['status'] in ('new', 'supplemented') and isinstance(jl[0]['instruments'], list) and isinstance(jl[0]['target_created_in_dashboard'], bool)
                       and dp['profile'] == 'tabular-data-package' and sorted(r['path'] for r in dp['resources']) == sorted(names)
                       and all(len(r['schema']['fields']) == len((srows if r['name'] == 'submissions' else rrows)[0]) for r in dp['resources']))
        b.close()
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs2 = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        pg.evaluate(STAT_SEED, [])
        H.open_dashboard(pg)
        H.settle(pg, 500)
        H.open_settings(pg, 'cache')
        H.settle(pg, 300)
        fpath = tempfile.mkdtemp() + '/stats.json'
        json.dump(data, open(fpath, 'w', encoding='utf-8'))
        pg.set_input_files('[data-el=settings] [data-stats-import]', fpath)
        pg.wait_for_function("(document.querySelector('[data-el=settings] [data-el=statio-status]') || {}).textContent && /added/.test(document.querySelector('[data-el=settings] [data-el=statio-status]').textContent)", timeout=10000)
        back = sorted(pg.evaluate(STAT_COUNT), key=lambda r: r['id'])
        made2 = pg.evaluate("JSON.parse(localStorage.getItem('dci-stats-made') || '[]')")
        same = json.dumps(back, sort_keys=True) == json.dumps(sorted(recs, key=lambda r: r['id']), sort_keys=True)
        print('D) gleich:', same, '| angelegt:', made2)
        if not same:
            print('   zurück:', json.dumps(back, sort_keys=True)[:600])
            print('   vorher:', json.dumps(sorted(recs, key=lambda r: r['id']), sort_keys=True)[:600])
        results.append(same and sorted(x['tg'] for x in made2) == sorted([L1, S1]) and not errs and not errs2)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_glevels3145():
    """Credits Importer 3.145.0 (collected items Z-SUPPREL, Z-CREATED): "Global" with the levels of the edit notes – "New or supplemented"
    (release groups, releases, recordings) first in "What" – and "Created with the dashboard" (by kind) in "Who"."""
    results = []
    PATH = '/proto-beep/MBvibecode/stats/stats/mb-vibecode-credits-importer-global.json'
    data = {'format': 'mb-vibecode-credits-importer-global', 'format_version': 2, 'script': 'MB x Vibecode: Credits Importer', 'dump': '20261115-002222',
            'totals': {'edits': 10, 'submissions': 2, 'editors': 1}, 'by_month': {'2026-11': {'edits': 10, 'submissions': 2, 'editors': 1}},
            'done': {'credit relationships': 8}, 'levels': {'release_group': {'new': 1, 'supplemented': 1}, 'release': {'new': 2, 'supplemented': 0},
                                                            'recording': {'new': 3, 'supplemented': 1}},
            'created': {'artist': 2, 'label': 1, 'place': 0, 'series': 0, 'event': 0, 'work': 3}}
    H.RAW_GITHUB[PATH] = json.dumps(data)
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.open_stats(pg)
        pg.click('[data-act=stats-scope][data-scope=global]')
        H.wait_for(pg, "!!document.querySelector('[data-el=stats-global-core]')", 20)
        groups = pg.evaluate("[...document.querySelectorAll('[data-el=stats-global-core] .dci-stats-group')].map(g => [g.dataset.group, [...g.querySelectorAll('.dci-stats-card')].map(c => c.dataset.card)])")
        TXT = "(k) => { const c = document.querySelector(`[data-el=stats-global-core] .dci-stats-card[data-card='g:${k}']`); return c ? [...c.querySelectorAll('li')].map(x => x.textContent.replace(/\\s+/g, ' ').trim()) : null; }"
        texts = {k: pg.evaluate(f"({TXT})('{k}')") for k in ('glevels', 'gcreated')}
        print('A)', groups, texts)
        results.append(any(g == 'g:what' and c[:1] == ['g:glevels'] for g, c in groups) and any(g == 'g:who' and 'g:gcreated' in c for g, c in groups)
                       and texts['glevels'] == ['release groups new / supplemented 50 % / 50 %', 'releases new / supplemented 100 % / 0 %', 'recordings new / supplemented 75 % / 25 %']
                       and texts['gcreated'] == ['works 3', 'artists 2', 'labels 1'] and not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_setsearch3161():
    """Credits Importer 3.161.0 (collected item Z-SETSEARCH): the search of ⚙ Settings.
    A) 🔍 in the head of the settings opens a field; "fill empty" lists "Staging · … → Fill empty recordings"; Enter goes to the tab Staging,
       the setting is lit and its switch has the focus; the search stays open.
    B) "dark" finds the theme settings of Appearance; "profil" the tab Profiles ("Tab Profiles"); "xyzzy" nothing ("No hits").
    C) "/" with the settings open opens their search (not the dashboard's); Esc closes it, the magnifier has the focus.
    D) German: "sprache" finds the language setting, and so does the English "language" (a text not translated yet is found by its English)."""
    HITS = "[...document.querySelectorAll('[data-el=set-search-hits] button, [data-el=set-search-hits] .dci-sub')].map(b => b.textContent.replace(/\\s+/g, ' ').trim())"
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.open_settings(pg, 'general')
        pg.click('[data-el=settings] [data-act=set-search-open]')
        H.settle(pg, 200)
        pg.fill('[data-f=set-search]', 'fill empty')
        H.settle(pg, 250)
        a0 = pg.evaluate(HITS)
        pg.keyboard.press('Enter')
        H.settle(pg, 400)
        a1 = pg.evaluate("""(() => { const s = document.querySelector('[data-el=settings]'); const lit = s.querySelector('.dci-search-hit');
          return [(s.querySelector('[role=tab][aria-selected=true]') || {}).textContent, lit ? lit.textContent.replace(/\\s+/g, ' ').trim().slice(0, 21) : null,
            document.activeElement.dataset.set || '', !!s.querySelector('[data-f=set-search]')]; })()""")
        print('A)', a0, a1)
        results.append(len(a0) == 1 and a0[0].startswith('Staging') and a0[0].endswith('→ Fill empty recordings') and a1 == ['Staging', 'Fill empty recordings', 'qf-on', True])
        got = {}
        for q in ('dark', 'profil', 'xyzzy'):
            pg.fill('[data-f=set-search]', q)
            H.settle(pg, 250)
            got[q] = pg.evaluate(HITS)
        print('B)', got)
        results.append(len(got['dark']) >= 2 and all(x.startswith('Appearance') for x in got['dark'][:2]) and 'Tab Profiles' in got['profil'] and got['xyzzy'] == ['No hits'])
        pg.keyboard.press('Escape')
        H.settle(pg, 200)
        c0 = pg.evaluate("[!!document.querySelector('[data-f=set-search]'), document.activeElement.dataset.act || '']")
        pg.evaluate("document.activeElement.blur()")
        pg.locator('.dci-set-title').focus()
        pg.keyboard.press('/')
        H.settle(pg, 250)
        c1 = pg.evaluate("[!!document.querySelector('[data-el=settings] [data-f=set-search]'), document.activeElement.dataset.f || '', !!document.querySelector('[data-el=search] input')]")
        print('C)', c0, c1)
        results.append(c0 == [False, 'set-search-open'] and c1 == [True, 'set-search', False])
        pg.keyboard.press('Escape')
        H.open_settings(pg, 'general')
        pg.select_option('[data-el=settings] [data-set=lang], [data-el=settings] select[data-f=lang]', 'de') if pg.locator('[data-el=settings] [data-set=lang], [data-el=settings] select[data-f=lang]').count() else pg.evaluate("localStorage.setItem('dci-lang', JSON.stringify('de'))")
        H.settle(pg, 400)
        if pg.evaluate("localStorage.getItem('dci-lang')") != '"de"':
            pg.evaluate("localStorage.setItem('dci-lang', JSON.stringify('de'))")
        pg.reload(); pg.add_script_tag(content=H.MAIN); pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        pg.locator('.dci-head [data-act=settings-open]').evaluate('b => b.click()')
        H.settle(pg, 400)
        pg.click('[data-el=settings] [data-act=set-search-open]')
        d = {}
        for q in ('sprache', 'language'):
            pg.fill('[data-f=set-search]', q)
            H.settle(pg, 250)
            d[q] = pg.evaluate(HITS)
        print('D)', d)
        results.append(len(d['sprache']) >= 1 and len(d['language']) >= 1 and d['sprache'][0] == d['language'][0] and d['sprache'][0].endswith('Sprache'))
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_tips3260():
    """Credits Importer 3.260.0 (collected items Z-INFOTIP2, Z-STATSINCE; rules S691, S692): the own tooltips of the dashboard and its windows.
    A) The mouse (default 0.4 s): the release's link in the head – no tooltip after 0.15 s, its own tooltip (the release's name) after 0.6 s; the
       browser's taken (no title, the text as the link's description). The pointer away: still there after 0.1 s, gone after 0.5 s.
    B) Scrolled (the entries): gone at once.
    C) The keyboard: the link focused – its tooltip at once; Esc closes it (the focus stays).
    D) A touch held 0.5 s on the title: its tooltip, the touch let go is no click; a short tap: a click, no tooltip.
    E) Help (⚙ Settings → Appearance "Tooltips", its tooltip a help with a full text): nothing while "Help" is off; with "Help": the short
       sentence and "… more (click or i)", the line above the footer the full text; i: the full text; Esc: gone, "Help" still on; a click
       into the tooltip: the full text, the pointer away – still there after 0.5 s (a second), gone after 1.3 s.
    F) "Tooltips: Browser's" (stored): the titles back, no own tooltip; "0 s": at once.
    G) (Z-STATSINCE) Statistics, seeded (an import of 3.258.0 and one before): the headings of the sections of 3.258.0 a tooltip "Counted from
       3.258.0 on …" (content, by the keyboard too); the card's heading keeps it.
    H) The rules off (S691, S692): the browser's tooltips (the title stays), no "Tooltips" in the settings, the headings without tooltip."""
    # ([3.280.0] the fixed waits kept here: the case times what it tests, or waits for another tab)
    results = []
    tip0, main0 = H.TIP_DELAY, H.MAIN
    TIP = """(() => { const t = document.getElementById('dci-infotip'); return t && !t.hidden && t.classList.contains('dci-tip2')
      ? [...t.querySelectorAll('p')].map(p => p.textContent.trim()) : null; })()"""
    CENTER = "(s) => { const r = document.querySelector(s).getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }"
    LINK = '#dci-overlay .dci-head .dci-source > a'
    TOUCH = """([s, type]) => { const el = document.querySelector(s); const r = el.getBoundingClientRect(); const o = { bubbles: true, cancelable: true, composed: true,
      pointerType: 'touch', pointerId: 7, isPrimary: true, clientX: r.left + 5, clientY: r.top + r.height / 2 };
      if (type === 'click') return el.dispatchEvent(new MouseEvent('click', o)); return el.dispatchEvent(new PointerEvent(type, o)); }"""

    def page(p, off=(), seed=None):
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        if seed is not None:
            ctx.add_init_script(script="try { localStorage.setItem('dci-stats-on', 'false'); } catch (e) {}")
        H.RULES_OFF = list(off)
        try:
            pg, errs = H.open_mb_edit(ctx, companion=False)
        finally:
            H.RULES_OFF = []
        pg.wait_for_selector('#dci-open', timeout=20000)
        if seed is not None:
            pg.evaluate(STAT_SEED, seed)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        pg.wait_for_timeout(500)
        return b, pg, errs

    def seeded():
        now = int(time.time() * 1000)
        rel = {'title': 'A', 'year': 2001, 'country': 'XW', 'formats': ['CD'], 'labels': [], 'before': 0, 'media': 1, 'rgp': 'Album', 'rgs': [], 'lang': 'eng', 'script': 'Latn', 'lens': []}
        base = {'suites': {}, 'works': {}, 'genres': [], 'live': {}, 'gaps': {}, 'decisions': [], 'may': {'yes': 0, 'no': 0, 'open': 0}}
        x1 = dict(base, out={}, v258=1, trl={'es': 2}, asks={'ed': {'y': 1, 'n': 0, 'o': 0}, 'tb': {'y': 0, 'n': 0, 'o': 0}, 'sw': {'y': 0, 'n': 0, 'o': 0}},
                  member={'filled': 1, 'opened': 0}, fast=1, to=['BigO'])
        mb = lambda k: 'aaaaaaaa-0000-4000-8000-0000000003%02d' % k  # noqa: E731
        r = stat_rel('n', 'producer', 'recording', 'artist', 'g-p', 'Pat')
        r.update({'rt': [], 'al': 0, 'dy': None})
        return [{'v': 3, 'id': f'{mb(1)}:1', 'mbid': mb(1), 'at': now - 9000, 'start': now - 90000, 'ms': 60000, 'src': 'text', 'supp': [], 'rel': rel, 'own': 0, 'ocr': None,
                 'dev': {'unrec': [], 'dupes': 0}, 'x': x1, 'rels': [r]},
                {'v': 3, 'id': f'{mb(2)}:1', 'mbid': mb(2), 'at': now - 8000, 'start': now - 80000, 'ms': 120000, 'src': 'discogs', 'supp': [], 'rel': rel, 'own': 0, 'ocr': None,
                 'dev': {'unrec': [], 'dupes': 0}, 'x': dict(base, out={}), 'rels': [r]}]

    def stats(pg):
        H.open_stats(pg)
        if pg.locator('[data-act=stats-scope][data-scope=local]').count():
            pg.click('[data-act=stats-scope][data-scope=local]')
        pg.wait_for_timeout(1500)
        return pg.evaluate("""() => { const c = document.querySelector('[data-el=stats-credits]'); if (!c) return null; const h = [...c.querySelectorAll('h5')];
          const head = c.querySelector('.dci-stats-cardhead');
          return { h5: h.map(x => [x.textContent.trim(), x.getAttribute('title') || x.dataset.dciTip || '', x.getAttribute('tabindex'), x.dataset.tipKind || '']),
            head: (head.getAttribute('title') || head.dataset.dciTip || '') }; }""")

    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    try:
        with sync_playwright() as p:
            H.TIP_DELAY = None
            b, pg, errs = page(p)
            # A) the mouse
            t0 = pg.evaluate(f"document.querySelector('{LINK}').title")
            x, y = pg.evaluate(CENTER, LINK)
            pg.mouse.move(x, y)
            pg.wait_for_timeout(150)
            a1 = pg.evaluate(TIP)
            pg.wait_for_timeout(450)
            a2 = pg.evaluate(TIP)
            a3 = pg.evaluate(f"(e => [e.getAttribute('title'), e.dataset.dciTip, e.getAttribute('aria-description'), e.dataset.dciTipK])(document.querySelector('{LINK}'))")
            pg.mouse.move(3, 3)
            pg.wait_for_timeout(100)
            a4 = pg.evaluate(TIP)
            pg.wait_for_timeout(400)
            a5 = pg.evaluate(TIP)
            print('A)', repr(t0), a1, a2, a3, a4, a5)
            results.append(bool(t0) and a1 is None and a2 == [t0] and a3 == [None, t0, t0, 'content'] and a4 == [t0] and a5 is None)
            # B) scrolled
            pg.mouse.move(x, y)
            pg.wait_for_timeout(600)
            b1 = pg.evaluate(TIP)
            pg.evaluate("window.dispatchEvent(new Event('scroll')); document.querySelector('#dci-overlay [data-el=body]').dispatchEvent(new Event('scroll'))")
            pg.wait_for_timeout(80)
            b2 = pg.evaluate(TIP)
            pg.mouse.move(3, 3)
            pg.wait_for_timeout(500)
            print('B)', b1, b2)
            results.append(b1 == [t0] and b2 is None)
            # C) the keyboard
            pg.keyboard.press('Shift')
            pg.evaluate(f"document.querySelector('{LINK}').focus()")
            pg.wait_for_timeout(60)
            c1 = [pg.evaluate(TIP), pg.evaluate(f"document.querySelector('{LINK}').matches(':focus-visible')")]
            pg.keyboard.press('Escape')
            pg.wait_for_timeout(100)
            c2 = [pg.evaluate(TIP), pg.evaluate(f"document.activeElement === document.querySelector('{LINK}')"), pg.evaluate("!document.getElementById('dci-overlay').hidden")]
            pg.evaluate("document.activeElement.blur()")
            print('C)', c1, c2)
            results.append(c1 == [[t0], True] and c2 == [None, True, True])
            # D) touch (on the link: the head itself moves the window)
            pg.evaluate(f"""window.__clk = 0; document.getElementById('dci-overlay').addEventListener('click', (e) => {{ if (e.target.closest('{LINK}')) {{ window.__clk++; e.preventDefault(); }} }})""")
            pg.evaluate(TOUCH, [LINK, 'pointerdown'])
            pg.wait_for_timeout(250)
            d1 = pg.evaluate(TIP)
            pg.wait_for_timeout(450)
            d2 = pg.evaluate(TIP)
            pg.evaluate(TOUCH, [LINK, 'pointerup'])
            pg.evaluate(TOUCH, [LINK, 'click'])
            d3 = [pg.evaluate(TIP), pg.evaluate("window.__clk")]
            pg.evaluate(TOUCH, [LINK, 'pointerdown'])
            pg.wait_for_timeout(100)
            pg.evaluate(TOUCH, [LINK, 'pointerup'])
            pg.evaluate(TOUCH, [LINK, 'click'])
            pg.wait_for_timeout(700)
            d4 = [pg.evaluate(TIP), pg.evaluate("window.__clk")]
            print('D)', d1, d2, d3, d4)
            results.append(d1 is None and d2 == [t0] and d3 == [[t0], 0] and d4 == [None, 1])
            # E) help
            H.open_settings(pg, 'appearance')
            LBL = '[data-act=tip-delay]'
            MARK = """() => { const b = document.querySelector('[data-act=tip-delay]'); const l = b.closest('.dci-set-row').querySelector('.dci-set-lbl');
              l.setAttribute('data-t', '1'); l.scrollIntoView({ block: 'center' }); return [l.getAttribute('title') || l.dataset.dciTip, b.closest('.dci-seg').querySelectorAll('button').length]; }"""
            lbl = pg.evaluate(MARK)
            LB = '[data-t="1"]'
            lx, ly = pg.evaluate(CENTER, LB)
            pg.mouse.move(lx, ly)
            pg.wait_for_timeout(700)
            e1 = [pg.evaluate(TIP), pg.evaluate(f"document.querySelector('{LB}').dataset.dciTipK")]
            pg.mouse.move(3, 3)
            pg.evaluate("document.querySelector('[data-act=help-mode]').click()")
            pg.wait_for_timeout(300)
            pg.evaluate(MARK)
            lx, ly = pg.evaluate(CENTER, LB)
            pg.mouse.move(lx, ly)
            pg.wait_for_timeout(700)
            e2 = [pg.evaluate(TIP), pg.evaluate("(document.querySelector('[data-el=help-text]') || {}).textContent || ''")]
            pg.keyboard.press('i')
            pg.wait_for_timeout(100)
            e3 = pg.evaluate(TIP)
            pg.keyboard.press('Escape')
            pg.wait_for_timeout(100)
            e4 = [pg.evaluate(TIP), pg.evaluate("window.__S.helpMode")]
            pg.mouse.move(3, 3)
            pg.wait_for_timeout(100)
            pg.evaluate(MARK)
            lx, ly = pg.evaluate(CENTER, LB)
            pg.mouse.move(lx, ly)
            pg.wait_for_timeout(700)
            tx, ty = pg.evaluate(CENTER, '#dci-infotip')
            pg.mouse.move(tx, ty)
            pg.wait_for_timeout(100)
            pg.mouse.down(); pg.mouse.up()
            pg.wait_for_timeout(100)
            e5 = pg.evaluate(TIP)
            pg.mouse.move(3, 3)
            pg.wait_for_timeout(500)
            e6 = pg.evaluate(TIP)
            pg.wait_for_timeout(800)
            e7 = pg.evaluate(TIP)
            pg.evaluate("document.querySelector('[data-act=help-mode]').click()")
            print('E)', lbl, e1, '\n  ', e2, '\n  ', e3, e4, '\n  ', e5, e6, e7)
            short, full = lbl[0] or '', e2[1]
            results.append(lbl[1] == 6 and bool(short) and e1 == [None, 'help'] and e2[0] == [short, '… more (click or i)'] and len(full) > len(short) + 40
                           and e3 == [full] and e4 == [None, True] and e5 == [full] and e6 == [full] and e7 is None)
            # F) "Browser's", "0 s"
            pg.click('[data-act=tip-delay][data-v=native]')
            pg.wait_for_timeout(300)
            f1 = [pg.evaluate("localStorage.getItem('dci-tip-delay')"), pg.evaluate(f"document.querySelector('{LINK}').getAttribute('title')"),
                  pg.evaluate("document.querySelectorAll('[data-dci-tip]').length")]
            x, y = pg.evaluate(CENTER, LINK)
            pg.mouse.move(x, y)
            pg.wait_for_timeout(700)
            f2 = [pg.evaluate(TIP), pg.evaluate(f"document.querySelector('{LINK}').getAttribute('title')")]
            pg.mouse.move(3, 3)
            pg.click('[data-act=tip-delay][data-v="0"]')
            pg.wait_for_timeout(300)
            pg.mouse.move(x, y)
            pg.wait_for_timeout(60)
            f3 = [pg.evaluate("localStorage.getItem('dci-tip-delay')"), pg.evaluate(TIP)]
            print('F)', f1, f2, f3, errs)
            results.append(f1 == ['"native"', t0, 0] and f2 == [None, t0] and f3 == ['"0"', [t0]] and not errs)
            b.close()
            # G) the statistics
            recs = seeded()
            b, pg, errs = page(p, seed=recs)
            g = stats(pg)
            hb = pg.locator('[data-el=stats-credits] h5[tabindex]').first
            hb.hover()
            pg.wait_for_timeout(700)
            g1 = pg.evaluate(TIP)
            pg.mouse.move(3, 3)
            pg.wait_for_timeout(500)
            pg.keyboard.press('Shift')
            pg.evaluate("document.querySelector('[data-el=stats-credits] h5[tabindex]').focus()")
            pg.wait_for_timeout(60)
            g2 = pg.evaluate(TIP)
            print('G)', g, g1, g2, errs)
            since = 'Counted from 3.258.0 on'
            ours = [h for h in g['h5'] if h[0].startswith('Translated')] if g else []
            results.append(bool(g) and len(ours) == 1 and all(h[1].startswith(since) and h[2] == '0' and h[3] == 'content' for h in ours) and since in g['head']
                           and g1 and g1[0].startswith(since) and g2 == g1 and not errs)
            b.close()
            # H) the rules off
            H.TIP_DELAY = '0'
            b, pg, errs = page(p, off=['S691', 'S692'], seed=recs)
            x, y = pg.evaluate(CENTER, LINK)
            pg.mouse.move(x, y)
            pg.wait_for_timeout(300)
            h1 = [pg.evaluate(TIP), pg.evaluate(f"document.querySelector('{LINK}').getAttribute('title')")]
            pg.mouse.move(3, 3)
            g = stats(pg)
            H.open_settings(pg, 'appearance')
            h2 = pg.locator('[data-act=tip-delay]').count()
            print('H)', h1, h2, g, errs)
            results.append(h1 == [None, t0] and h2 == 0 and bool(g) and len(g['h5']) >= 2 and all(h[1] == '' and h[2] is None for h in g['h5']) and since in g['head'] and not errs)
            b.close()
    finally:
        H.TIP_DELAY, H.MAIN = tip0, main0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_found3261():
    """Credits Importer 3.261.0 (collected item Z-STATFOUND3, rule S693): "How the entries were found" – the link of the source by its source.
    A) An import from Discogs, staged, "Enter edit": its record says 3.261.0 (v261); each relationship whose entry was found by its link
       names the source (ls "discogs"), the others none.
    B) Seeded – an import of 3.261.0 (links of Discogs 2, Bandcamp 1, Wikipedia 1; by name 1; a web link 1) and one before (a link 1, by hand 1):
       "through the link of the source: Discogs 2" first (by their number), Bandcamp 1, YouTube 0, Wikipedia 1, "… (before 3.261.0) 1",
       the others as before; "Counted from 3.261.0 on" in the tooltip of the four new lines and of the card.
    C) The rule off: one line "through the link of the source 5"."""
    results = []
    LINES = """() => [...document.querySelectorAll('[data-el=stats-found] li')].map(li => [li.dataset.found || '', li.textContent.replace(/\\s+/g, ' ').trim(),
      li.getAttribute('title') || li.dataset.dciTip || ''])"""
    with sync_playwright() as p:
        # A) a real import
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 800)
        H.stage_click(pg, least=2500)
        pg.evaluate("document.querySelectorAll('.dci-subdlg button').forEach(b => { if (/^no$|nein|not now/i.test(b.textContent.trim())) b.click(); })")
        H.settle(pg, 800)
        added = pg.evaluate("MB.relationshipEditor.state.added.filter(r => r.entity0 && r.entity1).map(r => ({ lt: r.linkTypeID, e0: r.entity0.gid, e1: r.entity1.gid }))")
        H.WS_JS_RELEASE.clear()
        H.WS_JS_RELEASE.update(js_release_of(added))
        pg.evaluate(ENTER_EDIT)
        pg.evaluate("document.getElementById('test-enter-edit').click()")
        H.settle(pg, 2500)
        recs = pg.evaluate(STAT_COUNT) or []
        rels = [it for r in recs for it in r['rels']]
        a = [len(recs), [r.get('x', {}).get('v261') for r in recs], sorted({(it.get('lk'), it.get('ls')) for it in rels}, key=str)]
        print('A)', a, errs)
        results.append(a[0] == 1 and a[1] == [1] and ('link', 'discogs') in a[2] and all((lk == 'link') == (ls is not None) for lk, ls in a[2]) and not errs)
        b.close()

        def run(off=()):
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            ctx.add_init_script(script="try { localStorage.setItem('dci-stats-on', 'false'); } catch (e) {}")
            H.RULES_OFF = list(off)
            try:
                pg, errs = H.open_mb_edit(ctx, companion=False)
            finally:
                H.RULES_OFF = []
            pg.wait_for_selector('#dci-open', timeout=20000)
            now = int(time.time() * 1000)
            rel = {'title': 'A', 'year': 2001, 'country': 'XW', 'formats': ['CD'], 'labels': [], 'before': 0, 'media': 1, 'rgp': 'Album', 'rgs': [], 'lang': 'eng', 'script': 'Latn', 'lens': []}
            base = {'suites': {}, 'works': {}, 'genres': [], 'live': {}, 'gaps': {}, 'decisions': [], 'may': {'yes': 0, 'no': 0, 'open': 0}}

            def r5(tg, lk, ls=None):
                x = stat_rel('n', 'producer', 'recording', 'artist', tg, tg, lk=lk)
                x.update({'rt': [], 'al': 0, 'dy': None})
                if ls:
                    x['ls'] = ls
                return x
            x1 = dict(base, out={}, v258=1, v261=1, trl={}, asks={'ed': {'y': 0, 'n': 0, 'o': 0}, 'tb': {'y': 0, 'n': 0, 'o': 0}, 'sw': {'y': 0, 'n': 0, 'o': 0}},
                      member={'filled': 0, 'opened': 0}, fast=0)
            mb = lambda k: 'aaaaaaaa-0000-4000-8000-0000000004%02d' % k  # noqa: E731
            recs = [{'v': 3, 'id': f'{mb(1)}:1', 'mbid': mb(1), 'at': now - 9000, 'start': now - 90000, 'ms': 60000, 'src': 'discogs', 'supp': [], 'rel': rel, 'own': 0, 'ocr': None,
                     'dev': {'unrec': [], 'dupes': 0}, 'x': x1,
                     'rels': [r5('g-d1', 'link', 'discogs'), r5('g-d2', 'link', 'discogs'), r5('g-b', 'link', 'bandcamp'), r5('g-w', 'link', 'wikipedia'), r5('g-s', 'search'), r5('g-web', 'web')]},
                    {'v': 3, 'id': f'{mb(2)}:1', 'mbid': mb(2), 'at': now - 8000, 'start': now - 80000, 'ms': 120000, 'src': 'discogs', 'supp': [], 'rel': rel, 'own': 0, 'ocr': None,
                     'dev': {'unrec': [], 'dupes': 0}, 'x': dict(base, out={}), 'rels': [r5('g-o', 'link'), r5('g-h', 'hand')]}]
            pg.evaluate(STAT_SEED, recs)
            H.open_dashboard(pg)
            H.settle(pg, 600)
            H.open_stats(pg)
            if pg.locator('[data-act=stats-scope][data-scope=local]').count():
                pg.click('[data-act=stats-scope][data-scope=local]')
            H.settle(pg, 1500)
            more = pg.locator('[data-el=stats-found] [data-act=stats-list-more]')
            if more.count():
                more.click()
                H.settle(pg, 300)
            out = [pg.evaluate(LINES), pg.evaluate("(document.querySelector('[data-el=stats-found] .dci-stats-cardhead') || {}).title || ''"), errs]
            b.close()
            return out
        lines, head, errs = run()
        print('B)', lines, '|', head, errs)
        since = 'Counted from 3.261.0 on'
        want = [['ls-discogs', 'through the link of the source: Discogs 2'], ['ls-bandcamp', 'through the link of the source: Bandcamp 1'],
                ['ls-wikipedia', "through the link of the source: Wikipedia (the person's Wikidata) 1"], ['link-old', 'through the link of the source (before 3.261.0) 1'],
                ['search', 'by their name 1'], ['web', 'chosen by a web link of the text 1'], ['hand', 'chosen by hand 1'], ['ls-youtube', 'through the link of the source: YouTube 0']]
        got = [x[:2] for x in lines]
        results.append(all(w in got for w in want) and got[0] == want[0] and got.index(want[3]) < got.index(['ls-youtube', 'through the link of the source: YouTube 0'])
                       and all(x[2].startswith(since) for x in lines if x[0].startswith('ls-')) and all(not x[2] for x in lines if not x[0].startswith('ls-'))
                       and since in head and not errs)
        lines, head, errs = run(['S693'])
        print('C)', lines, errs)
        results.append(['', 'through the link of the source 5', ''] in lines and not any(x[0] for x in lines) and not errs)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_asklook3268():
    """Credits Importer 3.268.0 (D4, rule S705): the questions the browser asked (confirm) in the dashboard, in the look of the Discogs question.
    A) "Delete statistics …": a bin in a red chip, "Delete all statistics?", the browser's sentence ("… This cannot be undone."), "Delete" filled
       in red and focused, "Cancel"; Esc – nothing deleted; again, "Delete" – deleted (0 counted).
    B) "↺" of a topic (Appearance, Symbols: Text before): ↺ in a red chip, "Reset these settings?", "This cannot be undone." below its
       sentence, "Reset" red; "Cancel" – still text; "Reset" – back to symbols.
    C) S705 off: the browser's question (its text as before), no window in the dashboard."""
    Q = """(() => { const d = document.querySelector('#dci-overlay [data-el=ask]'); const p = d && !d.hidden && d.querySelector('.dci-ask2'); if (!p) return null;
      const main = p.querySelector('.dci-dgask-main'); const chip = p.querySelector('.dci-dgask-key');
      return { icon: p.dataset.ask2, title: p.querySelector('h3').textContent.trim(), text: p.querySelector('#dci-ask-text').textContent.replace(/\\s+/g, ' ').trim(),
        undo: !!p.querySelector('.dci-ask2-undo'), main: [main.dataset.ask, main.textContent.trim(), getComputedStyle(main).backgroundColor],
        chip: getComputedStyle(chip).backgroundColor, btns: [...p.querySelectorAll('[data-ask]')].map(b => b.dataset.ask),
        focus: document.activeElement && document.activeElement.dataset.ask, msg: p.dataset.msg }; })()"""
    STORED = "(document.querySelector('[data-el=stats-stored]') || {}).textContent || null"
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        for off in (False, True):
            H.RULES_OFF = ['S705'] if off else []
            try:
                ctx = H.new_context(b)
                pg, errs = H.open_mb_edit(ctx, companion=False)
                asked = []
                if off:
                    pg.on('dialog', lambda d: (asked.append(d.message), d.accept()))
                pg.wait_for_selector('#dci-open', timeout=20000)
                pg.evaluate("document.documentElement.setAttribute('data-noauto', '')")
                now = pg.evaluate("Date.now()")
                rec = {'v': 1, 'id': 'a:1', 'mbid': 'm1', 'at': now, 'start': None, 'ms': 1000, 'src': 'discogs', 'supp': [], 'rel': None, 'own': 0, 'ocr': None,
                       'rels': [stat_rel('n', 'instrument', 'recording', 'artist', 'g1', 'Jane', ['piano'])]}
                pg.evaluate(STAT_SEED, [rec, dict(rec, id='a:2')])
                H.open_dashboard(pg)
                H.settle(pg, 500)
                H.open_settings(pg, 'cache')
                H.settle(pg, 400)
                pg.click('[data-el=settings] [data-act=stats-delete]')
                H.settle(pg, 400)
                a = pg.evaluate(Q)
                if off:
                    print('C) aus: Fenster', a, '| Browser:', asked, '|', pg.evaluate(STORED))
                    results.append(a is None and len(asked) == 1 and asked[0].startswith('Delete all statistics (submissions counted: 2)?') and pg.evaluate(STORED) == 'Submissions counted: 0' and not errs)
                    ctx.close()
                    continue
                pg.keyboard.press('Escape')
                H.settle(pg, 300)
                a_esc = [pg.evaluate(Q), pg.evaluate(STORED)]
                pg.click('[data-el=settings] [data-act=stats-delete]')
                H.settle(pg, 300)
                pg.click('#dci-overlay [data-el=ask] .dci-dgask-main')
                H.settle(pg, 600)
                a_del = pg.evaluate(STORED)
                print('A)', a, '| Esc:', a_esc, '| gelöscht:', a_del)
                results.append(a and a['icon'] == 'trash' and a['title'] == 'Delete all statistics?' and 'This cannot be undone.' in a['text'] and not a['undo']
                               and a['main'] == ['yes', 'Delete', 'rgb(179, 38, 30)'] and a['chip'] == 'rgb(253, 236, 234)' and a['btns'] == ['yes', 'no'] and a['focus'] == 'yes'
                               and a['msg'].startswith('Delete all statistics (submissions counted: 2)?') and a_esc == [None, 'Submissions counted: 2'] and a_del == 'Submissions counted: 0')
                # B)
                H.open_settings(pg, 'appearance')
                pg.click('[data-act=emoji-mode][data-mode=text]')
                H.settle(pg, 300)
                pg.click('[data-el=settings] [data-act=settings-reset][data-topic=appearance]')
                H.settle(pg, 300)
                bq = pg.evaluate(Q)
                pg.click('#dci-overlay [data-el=ask] [data-ask=no]')
                H.settle(pg, 300)
                still = pg.evaluate("document.getElementById('dci-overlay').classList.contains('dci-emtext')")
                pg.click('[data-el=settings] [data-act=settings-reset][data-topic=appearance]')
                H.settle(pg, 300)
                pg.click('#dci-overlay [data-el=ask] .dci-dgask-main')
                H.settle(pg, 500)
                back = pg.evaluate("document.getElementById('dci-overlay').classList.contains('dci-emtext')")
                print('B)', bq, '| nach Cancel noch Text:', still, '| nach Reset Text:', back)
                results.append(bq and bq['icon'] == 'reset' and bq['title'] == 'Reset these settings?' and bq['undo'] and bq['text'].endswith('This cannot be undone.')
                               and bq['main'][:2] == ['yes', 'Reset'] and still and not back and not errs)
            finally:
                H.RULES_OFF = []
            ctx.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_asklook3269():
    """Credits Importer 3.269.0 (D4 part 2, rule S705): the other questions of the browser in the dashboard.
    A) The release imported on opening the dashboard, the text "Design by Jane Nine" loaded: ⚠ in a red chip, "Discard the selection?", its
       sentence, "Discard" red; Esc – the rows stay; again, "Discard" – the text imported.
    B) The entry linked to a label, its kind "artist": the choice shows "label" while asked, ⚠ in a purple chip (not red), "Change the kind?",
       "Change the kind" filled (not red); "Cancel" – still the label, the choice open; again, "Change the kind" – an artist, the link let go.
    C) S705 off: the browser's questions (A, B), as before."""
    LAB = H.uid('eeeeeeee', 3269)
    H.MB_SEARCH['label'] = [{'id': LAB, 'name': 'Jane Nine Design', 'type': 'Production', 'disambiguation': '', 'score': 100}]
    H.MB_SEARCH['artist'] = []
    H.lt(1171, H.uid('1a1a1a1a', 1171), 'design', 'label', 'release', ())
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    Q = """(() => { const d = document.querySelector('#dci-overlay [data-el=ask]'); const p = d && !d.hidden && d.querySelector('.dci-ask2'); if (!p) return null;
      const main = p.querySelector('.dci-dgask-main'); const chip = p.querySelector('.dci-dgask-key');
      return { icon: p.dataset.ask2, title: p.querySelector('h3').textContent.trim(), text: p.querySelector('#dci-ask-text').textContent.replace(/\\s+/g, ' ').trim(),
        main: [main.dataset.ask, main.textContent.trim(), getComputedStyle(main).backgroundColor], chip: getComputedStyle(chip).backgroundColor,
        btns: [...p.querySelectorAll('[data-ask]')].map(b => [b.dataset.ask, b.textContent.trim()]), focus: document.activeElement && document.activeElement.dataset.ask }; })()"""
    SEC = "[...document.querySelectorAll('section.dci-group')].find(s => /Jane Nine/.test(s.querySelector('.dci-gname strong').textContent))"
    STATE = f"""(() => {{ const g = {SEC}; if (!g) return null;
      return {{ kind: (g.className.match(/dci-kind-(\\w+)/) || [])[1] || '', sel: (g.querySelector('[data-f=match-kind]') || {{}}).value || '',
        link: (g.querySelector('.dci-mblink') || {{}}).href || '' }}; }})()"""
    NAMES = "[...document.querySelectorAll('section.dci-group .dci-gname strong')].map(s => s.textContent.trim())"
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        for off in (False, True):
            H.RULES_OFF = ['S705'] if off else []
            try:
                ctx = H.new_context(b)
                pg, errs = H.open_mb_edit(ctx, companion=False)
                asked = []
                if off:
                    pg.on('dialog', lambda d: (asked.append(d.message), d.accept()))
                pg.wait_for_selector('#dci-open', timeout=20000)
                pg.evaluate("document.documentElement.setAttribute('data-noauto', '')")
                H.open_dashboard(pg)

                def load(text, n):
                    H.src_menu(pg, 'text-open')
                    pg.fill('[data-f=text-src]', text)
                    pg.click('[data-act=text-load]')
                    if n:
                        H.wait_for(pg, f"[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= {n}", 90)
                        H.settle(pg, 800)
                DONE = "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= %d"
                H.wait_for(pg, DONE % 1, 90)
                H.settle(pg, 800)
                sec = lambda: pg.locator('section.dci-group', has=pg.locator('.dci-gname strong', has_text='Jane Nine')).first
                if off:
                    load('Design by Jane Nine', 2)
                else:
                    # A) the release imported on opening; a text instead
                    load('Design by Jane Nine', 0)
                    H.settle(pg, 500)
                    a = pg.evaluate(Q)
                    pg.keyboard.press('Escape')
                    H.settle(pg, 400)
                    a_esc = [pg.evaluate(Q), len(pg.evaluate(NAMES)), 'Jane Nine' in pg.evaluate(NAMES)]
                    load('Design by Jane Nine', 0)
                    H.settle(pg, 500)
                    pg.click('#dci-overlay [data-el=ask] .dci-dgask-main')
                    H.wait_for(pg, DONE % 2, 90)
                    H.settle(pg, 800)
                    a_new = pg.evaluate(NAMES)
                    print('A)', a, '| Esc:', a_esc, '| verworfen:', a_new)
                    results.append(bool(a) and a['icon'] == 'warn' and a['title'] == 'Discard the selection?' and 'will be discarded' in a['text']
                                   and a['main'] == ['yes', 'Discard', 'rgb(179, 38, 30)'] and a['chip'] == 'rgb(253, 236, 234)' and a['focus'] == 'yes'
                                   and a['btns'] == [['yes', 'Discard'], ['no', 'Cancel']] and a_esc[0] is None and a_esc[1] > 3 and not a_esc[2]
                                   and a_new == ['Jane Nine'])
                # B) linked to the label, then "artist"
                sec().locator('[data-f=match-kind]').select_option('label'); H.settle(pg, 800)
                sec().locator('[data-f=artist-input]').fill('Jane Nine')
                sec().locator('[data-f=artist-input]').press('Enter')
                H.wait_for(pg, f"(() => {{ const g = {SEC}; return !!g && !!g.querySelector('.dci-mbs [data-act=mbs-use]'); }})()", 20)
                sec().locator('[data-act=mbs-use]').first.click(); H.settle(pg, 600)
                b0 = pg.evaluate(STATE)
                sec().locator('[data-act=artist-edit]').first.click(); H.settle(pg, 300)
                sec().locator('[data-f=match-kind]').select_option('artist'); H.settle(pg, 600)
                if off:
                    c1 = pg.evaluate(STATE)
                    print('C) aus: Fenster', pg.evaluate(Q), '| Browser:', asked, '|', c1)
                    results.append(pg.evaluate(Q) is None and len(asked) == 2 and 'will be discarded' in asked[0] and 'Jane Nine Design' in asked[1] and c1['kind'] != 'label' and not c1['link'] and not errs)
                    ctx.close()
                    continue
                b1 = [pg.evaluate(Q), pg.evaluate(STATE)]
                pg.click('#dci-overlay [data-el=ask] [data-ask=no]')
                H.settle(pg, 400)
                b2 = dict(pg.evaluate(STATE), editOpen=not sec().locator('[data-act=artist-edit]').count())
                sec().locator('[data-f=match-kind]').select_option('artist'); H.settle(pg, 600)
                pg.click('#dci-overlay [data-el=ask] .dci-dgask-main')
                H.settle(pg, 800)
                b3 = pg.evaluate(STATE)
                print('B)', b0, '|', b1, '| Cancel:', b2, '| geändert:', b3, '| Fehler:', errs)
                q = b1[0] or {}
                results.append(LAB in b0['link'] and q.get('icon') == 'warn' and q.get('title') == 'Change the kind?' and 'Jane Nine Design' in q.get('text', '')
                               and (q.get('main') or [])[:2] == ['yes', 'Change the kind'] and (q.get('main') or ['', '', ''])[2] != 'rgb(179, 38, 30)'
                               and q.get('chip') != 'rgb(253, 236, 234)' and b1[1]['sel'] == 'label'
                               and b2['kind'] == 'label' and b2['sel'] == 'label' and b2['editOpen'] and b3['kind'] != 'label' and not b3['link'] and not errs)
            finally:
                H.RULES_OFF = []
            ctx.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_asklook3270():
    """Credits Importer 3.270.0 (D4 part 3, rule S706): the dialogs "Choose media" and "Several linked releases" and the bars of the dashboard.
    A) Two media: the dialog with the head of the questions – a disc in its chip, the title, the sentence below it –, "OK" filled (purple),
       "Cancel" quiet; the list of media stays.
    B) "Delete stored import …": the bar stays a bar ("Delete the stored import …?" bold), "Delete" red with "This cannot be undone.", "Cancel"
       quiet; "↻ Repeat import": its button filled, "Cancel" quiet.
    C) The question of the works (3 tracks without a work and more – the setting at 3): "Look up works" filled, "Not now" quiet.
    D) A release linked to three Discogs releases (as case links of t_sources.py; S591 off): the dialog with a link in its chip, "Import" filled.
    E) S706 off: the head and the buttons as before (no chip, "OK" small)."""
    HEAD = """(sel) => { const d = document.querySelector(sel); if (!d || d.hidden) return null; const h = d.querySelector('.dci-sub-head');
      const ok = d.querySelector('[data-mact=ok], [data-lact=ok]'); const no = d.querySelector('[data-mact=cancel], [data-lact=cancel]');
      return { chip: !!h.querySelector('.dci-dgask-key svg'), title: h.querySelector('h3').textContent.trim(), first: (d.querySelector('.dci-media-body p') || {}).textContent || '',
        ok: [ok.className, getComputedStyle(ok).backgroundColor], no: no.className, list: d.querySelectorAll('.dci-media-btn, .dci-link-opt').length }; }"""
    BTN = """(sel) => { const b = document.querySelector(sel); return b ? [b.className, getComputedStyle(b).backgroundColor, b.textContent.trim()] : null; }"""
    PURPLE, RED = 'rgb(75, 69, 133)', 'rgb(179, 38, 30)'
    results = []
    media0 = H.MEDIA
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            for off in (False, True):
                H.RULES_OFF = ['S706'] if off else []
                H.MEDIA = [2, 2]
                ctx = H.new_context(b)
                pg, errs = H.open_mb_edit(ctx, companion=False)
                pg.wait_for_selector('#dci-open', timeout=20000)
                H.open_dashboard(pg, media=False)
                pg.wait_for_selector('[data-el=media] [data-mact=ok]', timeout=30000)
                a = pg.evaluate(HEAD, '[data-el=media]')
                if off:
                    print('E) aus:', a)
                    results.append(bool(a) and not a['chip'] and a['ok'][0] == 'dci-small' and a['no'] == 'dci-textbtn' and a['list'] == 2)
                    ctx.close()
                    continue
                print('A)', a)
                results.append(bool(a) and a['chip'] and a['title'] and a['first'] and a['ok'] == ['dci-dgask-main', PURPLE] and a['no'] == 'dci-dgask-quiet' and a['list'] == 2)
                H.answer_media(pg)
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
                H.settle(pg, 600)
                # B) the bars
                H.src_menu(pg, 'forget-open')
                b1 = [pg.evaluate(BTN, '[data-act=forget-do]'), pg.evaluate(BTN, '[data-act=forget-cancel]'),
                      pg.evaluate("(document.querySelector('.dci-forget .dci-ask2-undo') || {}).textContent || ''"), pg.evaluate("(document.querySelector('.dci-forget strong') || {}).textContent || ''")]
                pg.click('[data-act=forget-cancel]')
                H.settle(pg, 300)
                pg.click('[data-act=repeat-open]')
                H.settle(pg, 300)
                b2 = [pg.evaluate(BTN, '[data-act=repeat-do]'), pg.evaluate(BTN, '[data-act=repeat-cancel]')]
                pg.click('[data-act=repeat-cancel]')
                H.settle(pg, 300)
                print('B) Löschen:', b1, '| Wiederholen:', b2, '| Fehler:', errs)
                results.append(b1[0][0] == 'dci-dgask-main dci-ask2-red' and b1[0][1] == RED and b1[1][0] == 'dci-dgask-quiet' and b1[2] == 'This cannot be undone.'
                               and b1[3].startswith('Delete the stored import') and b2[0][0] == 'dci-dgask-main' and b2[0][1] == PURPLE and b2[1][0] == 'dci-dgask-quiet' and not errs)
                ctx.close()
            # C) the question of the works
            H.RULES_OFF = []
            H.MEDIA = media0
            ctx = H.new_context(b)
            ctx.add_init_script("localStorage.setItem('dci-aw-ask', '3');")
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.wait_for_selector('#dci-open', timeout=20000)
            pg.click('#dci-open')
            ok = H.wait_ok(pg, "!!document.querySelector('[data-el=works-ask]')", 60)
            c = [pg.evaluate(BTN, '[data-el=works-ask] [data-act=mx-lookups][data-on="1"]'), pg.evaluate(BTN, '[data-el=works-ask] [data-act=mx-lookups][data-on="0"]')]
            print('C)', ok, c, '| Fehler:', errs)
            results.append(ok and c[0][0] == 'dci-dgask-main' and c[0][1] == PURPLE and c[1][0] == 'dci-dgask-quiet' and not errs)
            ctx.close()
            # D) two linked Discogs releases
            # (as case links of t_sources.py: the dialog when the script does not take one itself)
            dg = H.discogs_release()
            more = dict(dg, id=1240, title='Testalbum (deluxe)')
            more['extraartists'] = dg['extraartists'] + [{'name': 'Keys Guy', 'anv': '', 'role': 'Piano', 'tracks': '', 'id': 3003, 'join': ''}]
            H.DG_API['/releases/1240'] = more
            H.DG_API['/releases/999'] = None
            orig_ws = H.ws_release

            def ws(full=False):
                d = orig_ws(full)
                d['relations'] += [{'target-type': 'url', 'type': 'discogs', 'url': {'resource': 'https://www.discogs.com/release/1240'}},
                                   {'target-type': 'url', 'type': 'discogs', 'url': {'resource': 'https://www.discogs.com/release/999'}}]
                return d
            H.ws_release = ws
            H.RULES_OFF = ['S591']  # (the dialog that compares them; on: the one with the most relationships taken)
            try:
                ctx = H.new_context(b)
                pg, errs = H.open_mb_edit(ctx, companion=False)
                pg.wait_for_selector('#dci-open', timeout=20000)
                pg.click('#dci-open')
                pg.wait_for_selector('[data-el=links]:not([hidden])', timeout=20000)
                d = pg.evaluate(HEAD, '[data-el=links]')
                print('D)', d)
                results.append(bool(d) and d['chip'] and '3 Discogs releases' in d['title'] and d['ok'] == ['dci-dgask-main', PURPLE] and d['no'] == 'dci-dgask-quiet' and d['list'] == 3)
                ctx.close()
            finally:
                H.ws_release = orig_ws
                H.DG_API.pop('/releases/1240', None)
                H.DG_API.pop('/releases/999', None)
        finally:
            H.RULES_OFF = []
            H.MEDIA = media0
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_infotip3276():
    """Credits Importer 3.276.0: an ⓘ is there for its tooltip only – its tooltip appears without "Help" (until 3.275.0 a text of help was
    kept back and the browser's tooltip was taken away: nothing appeared at "ⓘ How to get an access").
    A) ⚙ Settings → Discogs access, "ⓘ How to get an access": the pointer on it – the tooltip with the steps; "Help" is off.
    B) The same in ⚙ Settings → Connections.
    C) A button's help (the "Tooltips" control of Appearance) is still kept back without "Help"."""
    results = []
    tip0 = H.TIP_DELAY
    TIP = """(() => { const t = document.getElementById('dci-infotip'); return t && !t.hidden && t.classList.contains('dci-tip2') ? t.textContent.trim() : null; })()"""
    CENTER = "(s) => { const el = document.querySelector(s); el.scrollIntoView({ block: 'center' }); const r = el.getBoundingClientRect(); return [r.left + 8, r.top + r.height / 2]; }"
    try:
        with sync_playwright() as p:
            H.TIP_DELAY = None
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            out = []
            for tab, how in (('discogs', 'mouse'), ('connections', 'mouse')):
                H.open_settings(pg)
                pg.evaluate("(t) => document.querySelector(`[data-el=settings] .dci-set-tab[data-topic=${t}]`).click()", tab)
                sel = '[data-el=settings] .dci-conn-guide'
                pg.wait_for_selector(sel, state='attached', timeout=5000)
                if how == 'mouse':
                    pg.mouse.move(2, 2)
                    x, y = pg.evaluate(CENTER, sel)
                    pg.mouse.move(x, y)
                else:
                    pg.evaluate("(s) => document.querySelector(s).focus()", sel)
                try:
                    H.wait_for(pg, TIP + ' !== null', 3)
                except Exception:  # noqa: BLE001 – the result says it
                    pass
                out.append((pg.evaluate(TIP) or '')[:60])
                pg.keyboard.press('Escape') if how == 'focus' else pg.mouse.move(2, 2)
                H.wait_for(pg, TIP + ' === null', 3)
            helpmode = pg.evaluate("document.querySelector('#dci-overlay').classList.contains('dci-helpmode')")
            # C) help of a control: kept back
            pg.evaluate("document.querySelector('[data-el=settings] .dci-set-tab[data-topic=appearance]').click()")
            H.settle(pg, 200)
            c = '[data-el=settings] [data-act=tip-delay], [data-el=settings] [data-f=tip-delay]'
            kept = None
            if pg.locator(c).count():
                x, y = pg.evaluate(CENTER, c)
                pg.mouse.move(x, y)
                H.settle(pg, 900)
                kept = pg.evaluate(TIP)
            print('A/B)', out, helpmode, 'C)', kept, errs)
            results.append(all(len(t) > 20 for t in out) and not helpmode and kept is None and not errs)
            b.close()
    finally:
        H.TIP_DELAY = tip0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


run_cases(globals())
