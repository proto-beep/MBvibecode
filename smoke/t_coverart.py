"""Text from cover art (Credits Importer 3.34.1, collected item E3; until 3.114 a beta): ⚙ Settings → Sources, "Source ▾ → Text from cover art …",
the images of the Cover Art Archive, the text recognition (a stand-in of Tesseract.js served as from jsDelivr), the text
corrected and imported.

Cases: ocrsetting, ocrpick, ocrrun, ocrerror, [3.34.2] ocrframes, [3.34.5] ocrown, [3.34.6] ocrpdf, [3.34.7] ocrdiscogs, [3.34.8] ocrstart, [3.34.9] ocrpeek, [3.34.10] ocrload, [3.34.11] ocrzoom, [3.34.12] ocrlocate, [3.34.13] ocrthumbs, [3.34.14] ocrwindow, ocrtextfit, [3.34.15] ocrauto, [3.34.16] ocrmore, [3.34.17] ocrremember, [3.34.22] ocrorigin, [3.34.24] ocrentry, [3.37.4] ocrlinepeek, [3.37.5] ocrkeep, [3.37.6] ocrnonsense; `python3 t_coverart.py <case> …` runs only those."""
import json
import re

import harness as H  # noqa: F401 – used by the cases
from caserun import run_cases, sync_playwright  # noqa: F401 – the shared browser

# the images of the release: Front, Back, Booklet (a page in portrait), Tray (only 500 px), Medium
ART = [(11, ['Front'], '', 1500, 1500), (12, ['Back'], '', 1500, 1500), (13, ['Booklet'], 'p. 4–5', 1246, 1634),
       (14, ['Tray'], '', 500, 500), (15, ['Medium'], '', 1200, 1200)]
# what the stand-in reads, piece by piece (Back, Booklet, Tray), as Tesseract gives it: empty lines, © for ℗, "-" for "–"
TEXTS = [
    {'text': 'Music and cover art by j4vaman\n\nMastered by Ann Lee at Calyx Mastering, Berlin\n\n© & © 2017 Vivarium Recordings\n',
     'words': [{'text': 'Music', 'confidence': 95}, {'text': 'Calyx', 'confidence': 88}]},
    {'text': 'Marc D. Rusch - double bass\n\nDrum Guy — drums\n', 'words': [{'text': 'Rusch', 'confidence': 91}]},
    {'text': 'PRODUCED BY 808 PRODUCER\n', 'words': [{'text': '808', 'confidence': 31}, {'text': ':', 'confidence': 10}]},
]
DIALOG = """(() => { const el = document.getElementById('dci-ocr'); if (!el) return null;
  return { head: el.querySelector('.dci-ocr-head').innerText.replace(/\\s+/g, ' ').trim(),
    cards: [...el.querySelectorAll('.dci-ocr-card')].map(c => [c.querySelector('.dci-ocr-type > span:last-child').textContent.trim(), c.querySelector('input').checked, c.innerText.includes('rarely has credits')]),
    langs: [...el.querySelectorAll('[data-ocr-lang]')].filter(x => x.checked).map(x => x.dataset.ocrLang),
    run: (el.querySelector('[data-ocr=run], [data-ocr=frames]') || {}).textContent, body: el.querySelector('.dci-ocr-body').innerText.replace(/\\s+/g, ' ').trim() }; })()"""


def beta_on(ctx, auto=True):
    """[3.34.15] "Auto-select" on (no image is ticked otherwise) unless auto=False; ([Z-BETAOFF] 3.115.0) the text from cover art
    is on at first – until 3.114 this switched the beta on."""
    if auto:
        ctx.add_init_script("localStorage.setItem('dci-ocr-auto', 'true');")


def drag_img(pg, x0, y0, x1, y1):
    """[3.34.14] A drag on the frames view, in the pixels of the image's canvas – the view's size follows the window."""
    pg.wait_for_function("(() => { const v = document.querySelector('#dci-ocr [data-ocr-view]'); return !!(v && v.dataset.k); })()")
    box = pg.locator('#dci-ocr [data-ocr-view]').bounding_box()
    k, w = pg.evaluate("(() => { const v = document.querySelector('#dci-ocr [data-ocr-view]'); return [Number(v.dataset.k), v.width]; })()")
    f = k * box['width'] / w

    def at(x, y):
        return box['x'] + x * f, box['y'] + y * f
    pg.mouse.move(*at(x0, y0))
    pg.mouse.down()
    for i in range(1, 6):
        pg.mouse.move(*at(x0 + (x1 - x0) * i / 5, y0 + (y1 - y0) * i / 5))
    pg.mouse.up()
    H.settle(pg, 150)


def case_ocrsetting():
    """[3.34.1] The switch of the text from cover art; [Z-BETAOFF] (3.115.0) out of the beta.
    A) Nothing stored: ⚙ Settings → Sources has "Text from cover art" on (with its switches below it); "Source ▾" has the item
       "Text from cover art …" without "beta"; the tab "Beta" greyed out with its tooltip, a click opens nothing, the arrow keys pass it; the switch of the
       beta of before ("dci-beta-ocr") is forgotten at start.
    B) Switched off: stored (false), the item and "… from cover art" gone. C) "↺ Defaults of this topic" (Sources): on again,
       nothing stored, the item back. The connections name the Cover Art Archive (X013) and Tesseract.js (X014)."""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        ctx.add_init_script("if (!sessionStorage.getItem('t-once')) { sessionStorage.setItem('t-once', '1'); localStorage.setItem('dci-beta-ocr', 'true'); }")
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        item = "(() => { const b = document.querySelector('#dci-overlay .dci-srcmenu [data-act=ocr-open]'); return b ? b.textContent.trim() : null; })()"
        btn = "(() => { const b = document.getElementById('dci-open-ocr'); return !!b && !b.hidden; })()"
        H.open_settings(pg, 'sources')
        sw = pg.locator('[data-el=settings] [data-set=ocr-on]')
        a = [sw.is_checked(), pg.evaluate(item), pg.evaluate(btn), pg.evaluate("localStorage.getItem('dci-beta-ocr')"),
             pg.evaluate("[...document.querySelectorAll('[data-el=settings] [data-set=ocr-preload], [data-el=settings] [data-set=ocr-auto], [data-el=settings] [data-set=ocr-front]')].length"),
             pg.evaluate("(() => { const t = document.querySelector('[data-el=settings] .dci-set-tab[data-topic=beta]'); return [t.getAttribute('aria-disabled'), t.title, getComputedStyle(t).cursor]; })()")]
        # ((review) a click on it opens nothing – 3.150.0: it opens the tab)
        pg.click('[data-el=settings] .dci-set-tab[data-topic=beta]', force=True)
        H.settle(pg, 200)
        a.append(pg.evaluate("document.querySelector('[data-el=settings] .dci-set-tab[aria-selected=true]').dataset.topic"))
        pg.focus('[data-el=settings] .dci-set-tab[data-topic=dates]')
        pg.keyboard.press('ArrowDown')
        H.settle(pg, 200)
        a.append(pg.evaluate("document.querySelector('[data-el=settings] .dci-set-tab[aria-selected=true]').dataset.topic"))
        H.open_settings(pg, 'sources')
        sw = pg.locator('[data-el=settings] [data-set=ocr-on]')
        sw.uncheck()
        H.settle(pg, 300)
        b1 = [pg.evaluate("localStorage.getItem('dci-ocr-on')"), pg.evaluate(item), pg.evaluate(btn)]
        pg.click('[data-el=settings] [data-act=settings-reset][data-topic=sources]')
        H.settle(pg, 400)
        c1 = [pg.evaluate("localStorage.getItem('dci-ocr-on')"), pg.locator('[data-el=settings] [data-set=ocr-on]').is_checked(), pg.evaluate(item), pg.evaluate(btn)]
        H.open_settings(pg, 'connections')
        conn = pg.evaluate("[...document.querySelectorAll('[data-conn=X013], [data-conn=X014]')].map(r => r.innerText.replace(/\\s+/g, ' ').slice(0, 60))")
        print('A) an:', a, '| aus:', b1, '| zurückgesetzt:', c1, '| Verbindungen:', conn)
        # ([Z-QUICKFILL] 3.150.0) the tab "Beta" can be chosen again (Credit fill); ([Z-QFBETA] 3.156.0) greyed again – "Fill empty recordings"
        # is under "Staging" now
        results.append(a == [True, 'Text from cover art …', True, None, 3, [None, '', 'pointer'], 'beta', 'cache']  # ([F-ANNOCLEAN] 3.343.0, S966: Beta has a setting)
                       and b1 == ['false', None, False] and c1 == [None, True, 'Text from cover art …', True]
                       and len(conn) == 2 and conn[0].startswith('Cover Art Archive') and conn[1].startswith('Tesseract.js'))
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_ocrpick():
    """The images of the release: in the order of the Cover Art Archive, Back,
    Booklet and Tray ticked, Front and Medium not ("rarely has credits"); English ticked (German too with a German
    dashboard); "Recognize text in 3 images"; a click on a card ticks it. A release without images says so."""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        H.COVER_ART = list(ART)
        ctx = H.new_context(b)
        beta_on(ctx)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
        a = pg.evaluate(DIALOG)
        print('A)', a)
        results.append(a['cards'] == [['Front', False, True], ['Back', True, False], ['Booklet', True, False], ['Tray', True, False], ['Medium', False, True]]
                       and a['langs'] == ['en'] and a['run'] == 'Next: frames for 3 images →' and '5 images on the Cover Art Archive' in a['head'])
        pg.click('#dci-ocr [data-ocr-sel="4"]')
        H.settle(pg, 150)
        b1 = pg.evaluate(DIALOG)
        pg.keyboard.press('Escape')
        H.settle(pg, 200)
        gone = pg.evaluate("!document.getElementById('dci-ocr')")
        print('B) Medium dazu:', b1['run'], '| Escape:', gone)
        results.append(b1['run'] == 'Next: frames for 4 images →' and gone)
        # German dashboard: German ticked too; no images
        H.COVER_ART = []
        ctx2 = H.new_context(b)
        beta_on(ctx2)
        ctx2.add_init_script("localStorage.setItem('dci-lang', JSON.stringify('de'));")
        pg2, errs2 = H.open_mb_edit(ctx2, companion=False)
        pg2.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg2)
        H.src_menu(pg2, 'ocr-open')
        H.settle(pg2, 1200)
        c1 = pg2.evaluate(DIALOG)
        print('C) ohne Bilder:', c1['body'])
        results.append(c1['body'] == 'This release has no images on the Cover Art Archive.' or 'Cover Art Archive' in c1['body'])
        print('Fehler:', errs, errs2)
        results.append(not errs and not errs2)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_ocrrun():
    """Reading (the test of 2026-10-28): Tesseract.js loaded once from jsDelivr, one worker for English; Back, Booklet and
    Tray read whole – the Tray (500 px) enlarged ×3 (1500 × 1500 read) with a warning; the text corrected: "© & ©" → "℗ & ©",
    "-" and "—" between name and role → "–", no empty lines – and the corrections named; "808" listed as read with little
    certainty, a click selects it in the text; the worker ends. The text changed by hand ("808" → "Bob") and imported: the
    source is the text "Cover Art Archive images (Back, Booklet, Tray), read with text recognition" with j4vaman, Vivarium
    Recordings and Bob Producer."""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        H.COVER_ART = list(ART)
        ctx = H.new_context(b)
        beta_on(ctx)
        ctx.add_init_script('window.__ocrTexts = %s;' % json.dumps(TEXTS))
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
        pg.uncheck('#dci-ocr [data-ocr-framefirst]')  # [3.34.2] no frames: the whole images
        pg.click('#dci-ocr [data-ocr=run]')
        pg.wait_for_selector('#dci-ocr [data-ocr-text]', timeout=20000)
        res = pg.evaluate("""(() => { const el = document.getElementById('dci-ocr');
          return { texts: [...el.querySelectorAll('[data-ocr-text]')].map(t => t.value), heads: [...el.querySelectorAll('.dci-ocr-res h3')].map(h => h.textContent.trim()),
            warn: [...el.querySelectorAll('.dci-ocr-warn')].map(w => w.textContent.trim()), unsure: [...el.querySelectorAll('[data-ocr-word]')].map(w => w.textContent),
            fixed: [...el.querySelectorAll('.dci-ocr-res .dci-sub')].map(x => x.textContent.trim()).filter(t => t.startsWith('Corrected')),
            ocr: window.__ocr }; })()""")
        libs = [u for u in H.TESSERACT_REQUESTS if u.endswith('tesseract.min.js')]
        print('A) Texte:', res['texts'])
        print('   Köpfe:', res['heads'], '| Warnung:', res['warn'], '| unsicher:', res['unsure'], '| korrigiert:', res['fixed'])
        print('   Aufrufe:', res['ocr'], '| Bibliothek:', libs)
        results.append(res['texts'] == ['Music and cover art by j4vaman\nMastered by Ann Lee at Calyx Mastering, Berlin\n℗ & © 2017 Vivarium Recordings',
                                        'Marc D. Rusch – double bass\nDrum Guy – drums', 'PRODUCED BY 808 PRODUCER']
                       and res['heads'][:2] == ['Back', 'Booklet “p. 4–5”'] and res['warn'] == ['Only 500 × 500 px – read enlarged; names can come out wrong.']
                       and res['unsure'] == ['808'] and res['fixed'] == ['Corrected after reading: ℗ read as © (1)', 'Corrected after reading: dash between a name and a role (2)']
                       and res['ocr']['calls'] == [[1500, 1500], [1246, 1634], [1500, 1500]] and res['ocr']['langs'] == ['eng'] and res['ocr']['created'] == 1
                       and res['ocr']['terminated'] == 1 and len(libs) == 1 and libs[0] == 'https://cdn.jsdelivr.net/npm/tesseract.js@5.1.1/dist/tesseract.min.js')
        pg.click('#dci-ocr [data-ocr-word="808"]')
        sel = pg.evaluate("(() => { const t = document.querySelector('#dci-ocr [data-ocr-text=\"2:0\"]'); return [document.activeElement === t, t.value.slice(t.selectionStart, t.selectionEnd)]; })()")
        pg.fill('#dci-ocr [data-ocr-text="2:0"]', 'Produced by Bob Producer')
        pg.click('#dci-ocr [data-ocr=import]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.settle(pg, 1000)
        c = pg.evaluate("""[!document.getElementById('dci-ocr'), document.querySelector('[data-el=source]').innerText.replace(/\\s+/g, ' ').trim(),
          [...document.querySelectorAll('section.dci-group .dci-gname strong')].map(x => x.textContent.trim())]""")
        print('B) Auswahl:', sel, '| übernommen:', c)
        results.append(sel == [True, '808'] and c[0] and 'Cover Art Archive images (Back, Booklet, Tray), read with text recognition' in c[1]
                       and all(n in c[2] for n in ('j4vaman', 'Vivarium Recordings', 'Bob Producer', 'Marc D. Rusch')))
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_ocrerror():
    """Tesseract.js cannot be loaded (jsDelivr answers 404): the window says so ("The text recognition could not be loaded
    (…tesseract.min.js) – the page or the browser may not allow it.") and stays at the images; the log names it."""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        H.COVER_ART = list(ART)
        H.TESSERACT_FAKE = False
        ctx = H.new_context(b)
        beta_on(ctx)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
        pg.uncheck('#dci-ocr [data-ocr-framefirst]')
        pg.click('#dci-ocr [data-ocr=run]')
        pg.wait_for_selector('#dci-ocr .dci-ocr-err', timeout=20000)
        a = [pg.evaluate("document.querySelector('#dci-ocr .dci-ocr-err').textContent"), pg.locator('#dci-ocr .dci-ocr-card').count(),
             pg.evaluate("[...document.querySelectorAll('#dci-log li')].map(li => li.textContent).filter(t => /Text from cover art: The text recognition/.test(t)).length")]
        print('A)', a)
        results.append(a[0].startswith('The text recognition could not be loaded (https://cdn.jsdelivr.net/npm/tesseract.js@5.1.1/dist/tesseract.min.js)') and a[1] == 5 and a[2] == 1)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_ocrframes():
    """[3.34.2] Frames around the credits: "Draw a
    frame around the credits on each image" is ticked – "Next: frames for 3 images →". The Back (1500 px) in a view of 560 px: a
    frame dragged across it (1200 × 300 px), its corner moved (1200 × 375), a second frame (600 × 225) moved by dragging inside it;
    the image says "2 frames". The Booklet turned right and read whole; the Tray left out – "Recognize text in 2 images". Read:
    the two frames of the Back in their order, then the whole turned Booklet (1634 × 1246); the Tray not. "← Images": the Tray
    is ticked again, the frames of the Back stay."""
    results = []
    STATE = """(() => { const el = document.getElementById('dci-ocr'); const v = el.querySelector('[data-ocr-view]');
      return { head: el.querySelector('.dci-ocr-head .dci-sub').textContent.trim(), view: v ? [v.width, v.height] : null,
        thumbs: [...el.querySelectorAll('.dci-ocr-thumb')].map(t => t.innerText.replace(/\\s+/g, ' ').trim()),
        mode: (el.querySelector('[data-ocr-mode]:checked') || {}).dataset?.ocrMode, run: (el.querySelector('[data-ocr=run]') || {}).textContent }; })()"""
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        H.COVER_ART = list(ART)
        ctx = H.new_context(b)
        beta_on(ctx)
        ctx.add_init_script('window.__ocrTexts = %s;' % json.dumps(TEXTS))
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
        a0 = [pg.locator('#dci-ocr [data-ocr-framefirst]').is_checked(), pg.locator('#dci-ocr [data-ocr=frames]').inner_text()]
        pg.click('#dci-ocr [data-ocr=frames]')
        pg.wait_for_selector('#dci-ocr [data-ocr-view]', timeout=10000)
        a1 = pg.evaluate(STATE)

        drag_img(pg, 150, 900, 1350, 1200)
        drag_img(pg, 1350, 1200, 1350, 1275)
        drag_img(pg, 150, 150, 750, 375)
        drag_img(pg, 400, 270, 475, 270)
        b1 = pg.evaluate(STATE)
        print('A) vorher:', a0, '| Rückseite:', a1)
        print('B) zwei Rahmen:', b1)
        results.append(a0 == [True, 'Next: frames for 3 images →'] and a1['view'][0] == a1['view'][1] > 560 and a1['head'] == 'frames · image 1 of 3 · Back'
                       and a1['mode'] == 'frames' and b1['thumbs'][0] == 'Back 2 frames' and b1['mode'] == 'frames')
        pg.click('#dci-ocr [data-ocr=next]')
        pg.wait_for_selector('#dci-ocr [data-ocr-view]', timeout=10000)
        H.settle(pg, 200)
        c0 = pg.evaluate(STATE)
        pg.click('#dci-ocr [data-ocr=rotr]')
        H.settle(pg, 150)
        pg.check('#dci-ocr [data-ocr-mode=whole]')
        H.settle(pg, 150)
        c1 = pg.evaluate(STATE)
        pg.click('#dci-ocr [data-ocr=next]')
        H.settle(pg, 600)
        pg.check('#dci-ocr [data-ocr-mode=skip]')
        H.settle(pg, 150)
        c2 = pg.evaluate(STATE)
        print('C) Booklet:', c0['view'], '→ gedreht:', c1['view'], c1['thumbs'], '| Tray:', c2['thumbs'][2], c2['run'])
        results.append(abs(c0['view'][0] / c0['view'][1] - 1246 / 1634) < 0.01 and c0['view'][1] > 620 and abs(c1['view'][0] / c1['view'][1] - 1634 / 1246) < 0.01 and c1['thumbs'][1] == 'Booklet the whole image'
                       and c2['thumbs'][2] == 'Tray left out' and c2['run'] == 'Recognize text in 2 images')
        pg.click('#dci-ocr [data-ocr=run]')
        pg.wait_for_selector('#dci-ocr [data-ocr-text]', timeout=20000)
        d = pg.evaluate("[window.__ocr.calls, [...document.querySelectorAll('#dci-ocr .dci-ocr-res h3')].map(h => h.textContent.trim())]")
        pg.click('#dci-ocr [data-ocr=back]')
        H.settle(pg, 200)
        e1 = pg.evaluate(DIALOG)['cards']
        pg.click('#dci-ocr [data-ocr=frames]')
        pg.wait_for_selector('#dci-ocr .dci-ocr-thumb', timeout=10000)
        e2 = pg.evaluate(STATE)['thumbs']
        print('D) gelesen:', d, '| zurück:', e1, e2)
        results.append(d[0] == [[1200, 375], [600, 225], [1634, 1246]] and d[1] == ['Back', 'Booklet “p. 4–5”']
                       and [c[1] for c in e1] == [False, True, True, True, False] and e2[0] == 'Back 2 frames' and e2[2].startswith('Tray'))
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_ocrown():
    """[3.34.5] "All images" and own images (collected items 125, 123).
    A) "All images (5)" half ticked (3 of 5); a click ticks all (Next: frames for 5 images), again none (the button off), again all.
    B) Files chosen: an image is a card of its own (its name, "your file", ticked); a text file is left out with a message.
    C) An image pasted (Ctrl+V) and one dropped onto the window: cards "pasted image 1" and "drop.png"; "remove" takes the pasted
       one out again (its card not ticked by the click).
    D) An address: Enter adds it ("images.example.org/…/back cover.png", "by its address"); a wrong one and the same one twice
       are refused with a message.
    E) An address whose site does not let the script read it: reading says so ("save the image and choose it as a file").
    F) The own images read (the release's unticked): the file whole, the dropped 800 px image enlarged ×3, the address' image;
       imported, the source names "own image files (booklet-scan.png, drop.png); images from https://…, read with text recognition".
       Without images on the Cover Art Archive the window says so and offers the own images."""
    import base64
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        H.COVER_ART = list(ART)
        ctx = H.new_context(b)
        beta_on(ctx)
        texts = [{'text': 'Music by Ann Lee\n', 'words': []}, {'text': 'Drums – Drum Guy\n', 'words': []}, {'text': 'Mastered by Bob Producer\n', 'words': []}]
        ctx.add_init_script('window.__ocrTexts = %s;' % json.dumps(texts))
        ctx.route('https://images.example.org/**', lambda r: r.fulfill(body=H.png_of(1200, 1200), content_type='image/png', headers={'Access-Control-Allow-Origin': '*'}))
        ctx.route('https://nocors.example.org/**', lambda r: r.abort())  # (the tests' browser does not check CORS: a site that refuses)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
        ALL = "(() => { const a = document.querySelector('#dci-ocr [data-ocr-all]'); const r = document.querySelector('#dci-ocr [data-ocr=run], #dci-ocr [data-ocr=frames]'); return [a.parentElement.textContent.trim(), a.checked, a.indeterminate, r.textContent, r.disabled]; })()"
        a0 = pg.evaluate(ALL)
        pg.click('#dci-ocr [data-ocr-all]')
        a1 = pg.evaluate(ALL)
        pg.click('#dci-ocr [data-ocr-all]')
        a2 = pg.evaluate(ALL)
        pg.click('#dci-ocr [data-ocr-all]')
        a3 = pg.evaluate(ALL)
        print('A) alle:', a0, a1, a2, a3)
        results.append(a0 == ['All images (5)', False, True, 'Next: frames for 3 images →', False] and a1[1:] == [True, False, 'Next: frames for 5 images →', False]
                       and a2[1:] == [False, False, 'Next: frames for 0 images →', True] and a3[1] is True)
        CARDS = "[...document.querySelectorAll('#dci-ocr .dci-ocr-owncard')].map(c => [c.querySelector('.dci-ocr-type > span:last-child').textContent.trim(), c.querySelector('input').checked, c.querySelector('.dci-sub').textContent.replace(/\\s+/g, ' ').trim()])"
        ERR = "(document.querySelector('#dci-ocr .dci-ocr-err[role=alert]') || {}).textContent || ''"
        pg.set_input_files('#dci-ocr [data-ocr-files]', files=[{'name': 'booklet-scan.png', 'mimeType': 'image/png', 'buffer': H.png_of(1400, 1800)},
                                                              {'name': 'notes.txt', 'mimeType': 'text/plain', 'buffer': b'credits'}])
        H.settle(pg, 300)
        b1 = [pg.evaluate(CARDS), pg.evaluate(ERR)]
        print('B) Dateien:', b1)
        results.append(b1[0] == [['booklet-scan.png', True, 'your file remove']] and b1[1] == 'Not an image or a PDF, left out: notes.txt')
        png = base64.b64encode(H.png_of(800, 600)).decode()
        pg.evaluate("""(b64) => { const bytes = Uint8Array.from(atob(b64), c => c.charCodeAt(0)); const dt = new DataTransfer();
          dt.items.add(new File([bytes], 'image.png', { type: 'image/png' })); document.body.dispatchEvent(new ClipboardEvent('paste', { clipboardData: dt, bubbles: true })); }""", png)
        H.settle(pg, 300)
        dt = pg.evaluate_handle("""(b64) => { const bytes = Uint8Array.from(atob(b64), c => c.charCodeAt(0)); const d = new DataTransfer();
          d.items.add(new File([bytes], 'drop.png', { type: 'image/png' })); return d; }""", png)
        pg.dispatch_event('#dci-ocr', 'dragover', {'dataTransfer': dt})
        pg.dispatch_event('#dci-ocr', 'drop', {'dataTransfer': dt})
        H.settle(pg, 300)
        c1 = pg.evaluate(CARDS)
        pg.click('#dci-ocr .dci-ocr-owncard:nth-child(7) [data-ocr-remove]')
        H.settle(pg, 200)
        c2 = pg.evaluate(CARDS)
        print('C) eingefügt, gezogen:', c1, '| entfernt:', c2)
        results.append([x[0] for x in c1] == ['booklet-scan.png', 'pasted image 1', 'drop.png'] and all(x[1] for x in c1)
                       and [x[0] for x in c2] == ['booklet-scan.png', 'drop.png'])
        pg.fill('#dci-ocr [data-ocr-url]', 'https://images.example.org/scans/back%20cover.png')
        pg.press('#dci-ocr [data-ocr-url]', 'Enter')
        H.settle(pg, 200)
        d1 = pg.evaluate(CARDS)
        pg.fill('#dci-ocr [data-ocr-url]', 'ftp://example.org/x.png')
        pg.click('#dci-ocr [data-ocr=url]')
        H.settle(pg, 200)
        d2 = pg.evaluate(ERR)
        pg.fill('#dci-ocr [data-ocr-url]', 'https://images.example.org/scans/back%20cover.png')
        pg.click('#dci-ocr [data-ocr=url]')
        H.settle(pg, 200)
        d3 = pg.evaluate(ERR)
        print('D) Adresse:', d1[-1], '| falsch:', d2, '| doppelt:', d3)
        results.append(d1[-1] == ['images.example.org/…/back cover.png', True, 'by its address remove'] and d2.startswith('Not the address of an image: ftp://example.org/x.png')
                       and d3 == 'This address is in the list already.')
        # E) a site without permission: only that image, no frames
        pg.fill('#dci-ocr [data-ocr-url]', 'https://nocors.example.org/x.png')
        pg.press('#dci-ocr [data-ocr-url]', 'Enter')
        H.settle(pg, 200)
        pg.uncheck('#dci-ocr [data-ocr-framefirst]')
        pg.click('#dci-ocr [data-ocr-all]')  # all ticked → none
        if pg.evaluate("document.querySelector('#dci-ocr [data-ocr-all]').checked"):
            pg.click('#dci-ocr [data-ocr-all]')
        pg.check('#dci-ocr .dci-ocr-owncard:last-child input')
        pg.click('#dci-ocr [data-ocr=run]')
        H.settle(pg, 1500)
        e1 = pg.evaluate("(document.querySelector('#dci-ocr .dci-ocr-err') || {}).textContent || ''")
        print('E) ohne Erlaubnis:', e1)
        results.append(e1 == 'The image at https://nocors.example.org/x.png could not be read – the site does not let the script read it. Save the image and choose it as a file.')
        pg.click('#dci-ocr .dci-ocr-owncard:last-child [data-ocr-remove]')
        H.settle(pg, 200)
        # F) the own images read and imported
        for k in range(pg.locator('#dci-ocr .dci-ocr-owncard').count()):
            pg.check(f'#dci-ocr .dci-ocr-owncard >> nth={k} >> input')
            H.settle(pg, 100)
        f0 = pg.evaluate("[...document.querySelectorAll('#dci-ocr .dci-ocr-card input')].map(i => i.checked)")
        pg.click('#dci-ocr [data-ocr=run]')
        pg.wait_for_selector('#dci-ocr [data-ocr-text]', timeout=20000)
        f1 = pg.evaluate("""[[...document.querySelectorAll('#dci-ocr .dci-ocr-res h3')].map(h => h.textContent.trim()), window.__ocr.calls,
          [...document.querySelectorAll('#dci-ocr .dci-ocr-warn')].length]""")
        pg.click('#dci-ocr [data-ocr=import]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.settle(pg, 800)
        f2 = pg.evaluate("document.querySelector('[data-el=source]').innerText.replace(/\\s+/g, ' ').trim()")
        print('F) gewählt:', f0, '| gelesen:', f1, '| Quelle:', f2[:260])
        results.append(f0 == [False] * 5 + [True] * 3 and f1[0] == ['booklet-scan.png', 'drop.png', 'images.example.org/…/back cover.png']
                       and f1[1] == [[1400, 1800], [2400, 1800], [1200, 1200]] and f1[2] == 1
                       and 'own image files (booklet-scan.png, drop.png); images from https://images.example.org/scans/back%20cover.png, read with text recognition' in f2)
        # without images on the Cover Art Archive
        H.COVER_ART = []
        ctx2 = H.new_context(b)
        beta_on(ctx2)
        pg2, errs2 = H.open_mb_edit(ctx2, companion=False)
        pg2.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg2)
        H.src_menu(pg2, 'ocr-open')
        pg2.wait_for_selector('#dci-ocr [data-ocr-files]', state='attached', timeout=10000)
        g = pg2.evaluate("[document.querySelector('#dci-ocr .dci-ocr-body > p').textContent, !!document.querySelector('#dci-ocr [data-ocr-url]'), !!document.querySelector('#dci-ocr [data-ocr-size]')]")
        print('G) ohne Bilder im CAA:', g)
        results.append(g == ['This release has no images on the Cover Art Archive.', True, False])
        print('Fehler:', errs, errs2)
        results.append(not errs and not errs2)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_ocrpdf():
    """[3.34.6] A booklet as PDF (collected item 123), with the real pdf.js (a local copy
    served as from jsDelivr).
    A) A PDF chosen: pdf.js loaded from jsDelivr (and its worker); each page a card – "booklet.pdf · p. 1" "PDF page with its own
       text", p. 2 (a drawing only) "PDF page (an image)", p. 3 with its own text.
    B) Frames: p. 1 and p. 2 without, on p. 3 (two columns) a frame around the left one.
    C) Read: p. 1 from its own text, in its order, the dash corrected ("Marc D. Rusch – double bass"), "Read from the PDF's own
       text"; p. 2 by the text recognition (the page at 2400 px); p. 3 from its own text, only the left column, line by line. The
       text recognition is started once, only for p. 2.
    D) Imported: the source "PDF booklet.pdf (p. 1, 2, 3), read with text recognition".
    E) A PDF by its address ([3.37.5] the window opened again as it was left – the three texts –, "↺ Start over" first): its
       pages "images.example.org/…/booklet.pdf · p. 1" …; a file that is no PDF named "bad.pdf" is named as not opened."""
    import base64
    results = []
    pdf = H.pdf_of([[(40, 380, 14, 'Booklet'), (40, 350, 12, 'Credits'), (40, 330, 12, 'Marc D. Rusch - double bass'), (40, 310, 12, 'Recorded at the Iridium, New York')],
                    None,
                    [(30, 300, 12, 'Drums - Drum Guy'), (230, 300, 12, 'Piano - Keys Guy'), (30, 280, 12, 'Bass - Bass Man'), (230, 280, 12, 'Organ - Org Guy')]])
    CARDS = "[...document.querySelectorAll('#dci-ocr .dci-ocr-owncard')].map(c => [c.querySelector('.dci-ocr-type > span:last-child').textContent.trim(), c.querySelector('input').checked, c.querySelector('.dci-sub').textContent.replace(' remove', '').trim()])"
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        H.COVER_ART = []
        ctx = H.new_context(b)
        beta_on(ctx)
        ctx.add_init_script('window.__ocrTexts = %s;' % json.dumps([{'text': 'Producer - Bob Producer\n', 'words': []}]))
        ctx.route('https://images.example.org/**', lambda r: r.fulfill(body=pdf, content_type='application/pdf', headers={'Access-Control-Allow-Origin': '*'}))
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr [data-ocr-files]', state='attached', timeout=10000)
        pg.set_input_files('#dci-ocr [data-ocr-files]', files=[{'name': 'booklet.pdf', 'mimeType': 'application/pdf', 'buffer': pdf}])
        H.wait_for(pg, "document.querySelectorAll('#dci-ocr .dci-ocr-owncard').length === 3 && !document.querySelector('#dci-ocr [data-ocr-pdfstatus]')", 30)
        a = [pg.evaluate(CARDS), sorted({u.split('/legacy/build/')[-1] for u in H.PDFJS_REQUESTS if '/legacy/build/' in u})]
        print('A) Seiten:', a)
        # [3.34.15] "Auto-select" (on in the tests): the pages whose own text has credits; the drawing ticked by hand
        results.append(a[0] == [['booklet.pdf · p. 1', True, 'PDF page with its own text'], ['booklet.pdf · p. 2', False, 'PDF page (an image)'],
                                ['booklet.pdf · p. 3', True, 'PDF page with its own text']] and a[1] == ['pdf.min.mjs', 'pdf.worker.min.mjs'])
        pg.check('#dci-ocr [data-ocr-sel="1"]')
        pg.click('#dci-ocr [data-ocr=frames]')
        pg.wait_for_selector('#dci-ocr [data-ocr-view]', timeout=20000)
        pg.click('#dci-ocr [data-ocr=next]')
        pg.wait_for_selector('#dci-ocr [data-ocr-view]', timeout=20000)
        pg.click('#dci-ocr [data-ocr=next]')
        pg.wait_for_selector('#dci-ocr [data-ocr-view]', timeout=20000)
        H.settle(pg, 300)
        vw = pg.evaluate("document.querySelector('#dci-ocr [data-ocr-view]').width")
        drag_img(pg, 100, 600, 1200, 850)
        b1 = pg.evaluate("[...document.querySelectorAll('#dci-ocr .dci-ocr-thumb')].map(t => t.innerText.replace(/\\s+/g, ' ').trim())")
        print('B) Rahmen:', b1, '| Ansicht:', vw)
        results.append(vw > 560 and b1[2].endswith('1 frame'))
        pg.click('#dci-ocr [data-ocr=run]')
        pg.wait_for_selector('#dci-ocr [data-ocr-text]', timeout=30000)
        c = pg.evaluate("""(() => { const el = document.getElementById('dci-ocr');
          return { texts: [...el.querySelectorAll('[data-ocr-text]')].map(t => t.value), heads: [...el.querySelectorAll('.dci-ocr-res h3')].map(h => h.textContent.trim()),
            direct: [...el.querySelectorAll('.dci-ocr-res')].map(r => r.innerText.includes("Read from the PDF's own text")), ocr: window.__ocr }; })()""")
        print('C) Texte:', c['texts'], '| direkt:', c['direct'], '| Erkennung:', c['ocr'])
        results.append(c['texts'] == ['Booklet\nCredits\nMarc D. Rusch – double bass\nRecorded at the Iridium, New York', 'Producer – Bob Producer', 'Drums – Drum Guy\nBass – Bass Man']
                       and c['heads'] == ['booklet.pdf · p. 1', 'booklet.pdf · p. 2', 'booklet.pdf · p. 3'] and c['direct'] == [True, False, True]
                       and c['ocr']['created'] == 1 and c['ocr']['calls'] == [[2400, 2400]])
        pg.click('#dci-ocr [data-ocr=import]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.settle(pg, 800)
        d = pg.evaluate("document.querySelector('[data-el=source]').innerText.replace(/\\s+/g, ' ').trim()")
        print('D) Quelle:', d[:200])
        results.append('PDF booklet.pdf (p. 1, 2, 3), read with text recognition' in d)
        # E) by its address; a file that is no PDF
        H.src_menu(pg, 'ocr-open')
        # [3.37.5] as it was left; started over (asked, accepted)
        pg.wait_for_selector('#dci-ocr [data-ocr-text]', timeout=10000)
        kept = pg.evaluate("[...document.querySelectorAll('#dci-ocr [data-ocr-text]')].map(t => t.value.split('\\n')[0])")
        pg.click('#dci-ocr [data-ocr=restart]')
        pg.wait_for_selector('#dci-ocr [data-ocr-url]', timeout=10000)
        print('E) wie verlassen:', kept)
        pg.fill('#dci-ocr [data-ocr-url]', 'https://images.example.org/scans/booklet.pdf')
        pg.press('#dci-ocr [data-ocr-url]', 'Enter')
        H.wait_for(pg, "document.querySelectorAll('#dci-ocr .dci-ocr-owncard').length === 3 && !document.querySelector('#dci-ocr [data-ocr-pdfstatus]')", 30)
        e1 = pg.evaluate(CARDS)
        pg.set_input_files('#dci-ocr [data-ocr-files]', files=[{'name': 'bad.pdf', 'mimeType': 'application/pdf', 'buffer': b'no pdf at all'}])
        H.wait_for(pg, "!!document.querySelector('#dci-ocr .dci-ocr-err[role=alert]')", 30)
        e2 = pg.evaluate("document.querySelector('#dci-ocr .dci-ocr-err[role=alert]').textContent")
        print('E) Adresse:', e1, '| kaputt:', e2)
        results.append([x[0] for x in e1] == ['images.example.org/…/booklet.pdf · p. 1', 'images.example.org/…/booklet.pdf · p. 2', 'images.example.org/…/booklet.pdf · p. 3']
                       and e2.startswith('bad.pdf could not be opened as a PDF:') and kept == ['Booklet', 'Producer – Bob Producer', 'Drums – Drum Guy'])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def discogs_image(rel, n, size):
    """[3.34.7] An address of i.discogs.com as Discogs writes them: options, then the file "R-<release>-…" in base64, in parts."""
    import base64
    b64 = base64.urlsafe_b64encode(f'discogs-database-images/R-{rel}-1600000000-{1000 + n}.jpeg'.encode()).decode().rstrip('=')
    parts = '/'.join(b64[i:i + 16] for i in range(0, len(b64), 16))
    return f'https://i.discogs.com/sig{n}{size}/rs:fit/g:sm/q:90/h:{size}/w:{size}/{parts}.jpeg'


def case_ocrdiscogs():
    """[3.34.7] Discogs images only on request (collected item 123).
    A) Opened: nothing of Discogs is fetched; "Load Discogs images (r<id>)" for the release linked to this one.
    B) A click: the release's page on discogs.com is read – its two images, each once at its largest size (600 px, not the 150 px
       thumbnails), not the image of another release on the page; cards "Discogs r<id> · 1" "from Discogs", ticked; the button off.
    C) The address of another Discogs release typed: its image; the same again refused.
    D) Read: the 600 px images enlarged ×3 (1800 × 1800) with the warning; imported, the source names
       "images of Discogs release https://www.discogs.com/release/<id>".
    [3.264.0] (Z-DGAUTH) Discogs' pages are read only with the user's leave now (S695, S696; case dgimages3131 and t_discogs.py): this case
    keeps the reading of the page's images as until 3.263.0 – the rule S695 off."""
    results = []
    H.RULES_OFF = list(H.RULES_OFF or []) + ['S695']
    rel = H.DISCOGS_ID
    page = ('<html><body><img src="%s"><img src="%s"><img src="%s"><img src="%s"><a><img src="%s"></a></body></html>'
            % (discogs_image(rel, 1, 150), discogs_image(rel, 1, 600), discogs_image(rel, 2, 600), discogs_image(rel, 2, 150), discogs_image(999, 1, 600)))
    other = '<html><body><img src="%s"></body></html>' % discogs_image(4242, 1, 600)
    pages = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        H.COVER_ART = list(ART)
        ctx = H.new_context(b)
        beta_on(ctx)
        ctx.add_init_script('window.__ocrTexts = %s;' % json.dumps([{'text': 'Credits by Discogs\n', 'words': []}] * 3))

        def dg_page(route):
            pages.append(route.request.url)
            body = page if route.request.url.endswith(f'/release/{rel}') else other
            return route.fulfill(body=body, content_type='text/html', headers={'Access-Control-Allow-Origin': '*'})
        ctx.route('https://www.discogs.com/release/**', dg_page)
        ctx.route('https://i.discogs.com/**', lambda r: r.fulfill(body=H.png_of(600, 600), content_type='image/png', headers={'Access-Control-Allow-Origin': '*'}))
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
        a = [pg.evaluate("[...document.querySelectorAll('#dci-ocr [data-ocr-discogs]')].map(x => x.textContent.trim())"), list(pages)]
        print('A) Knopf:', a)
        results.append(a == [[f'Load Discogs images (r{rel})'], []])
        CARDS = "[...document.querySelectorAll('#dci-ocr .dci-ocr-owncard')].map(c => [c.querySelector('.dci-ocr-type > span:last-child').textContent.trim(), c.querySelector('input').checked, c.querySelector('.dci-sub').textContent.replace(' remove', '').trim()])"
        pg.click('#dci-ocr [data-ocr-discogs]')
        H.wait_for(pg, "document.querySelectorAll('#dci-ocr .dci-ocr-owncard').length === 2", 20)
        b1 = [pg.evaluate(CARDS), pg.evaluate("[...document.querySelectorAll('#dci-ocr .dci-ocr-owncard img:not(.dci-sbi img)')].map(i => i.getAttribute('src').match(/h:(\\d+)/)[1])"),
              pg.evaluate("document.querySelector('#dci-ocr [data-ocr-discogs]').disabled"), list(pages)]
        print('B) Discogs:', b1)
        # [3.34.15] not ticked (no choice beforehand)
        results.append(b1[0] == [[f'Discogs r{rel} · 1', False, 'from Discogs'], [f'Discogs r{rel} · 2', False, 'from Discogs']] and b1[1] == ['600', '600'] and b1[2]
                       and b1[3] == [f'https://www.discogs.com/release/{rel}'])
        pg.fill('#dci-ocr [data-ocr-url]', 'https://www.discogs.com/de/release/4242-Other-Band-Other-Album')
        pg.press('#dci-ocr [data-ocr-url]', 'Enter')
        H.wait_for(pg, "document.querySelectorAll('#dci-ocr .dci-ocr-owncard').length === 3", 20)
        pg.fill('#dci-ocr [data-ocr-url]', 'https://www.discogs.com/release/4242')
        pg.press('#dci-ocr [data-ocr-url]', 'Enter')
        H.settle(pg, 300)
        c1 = [pg.evaluate(CARDS)[-1], pg.evaluate("(document.querySelector('#dci-ocr .dci-ocr-err[role=alert]') || {}).textContent || ''")]
        print('C) andere Adresse:', c1)
        results.append(c1 == [['Discogs r4242 · 1', False, 'from Discogs'], 'This address is in the list already.'])
        # D) read the release's two Discogs images
        pg.uncheck('#dci-ocr [data-ocr-framefirst]')
        if pg.evaluate("document.querySelector('#dci-ocr [data-ocr-all]').checked"):
            pg.click('#dci-ocr [data-ocr-all]')
        else:
            pg.click('#dci-ocr [data-ocr-all]')
            pg.click('#dci-ocr [data-ocr-all]')
        for k in range(2):
            pg.check(f'#dci-ocr .dci-ocr-owncard >> nth={k} >> input')
            H.settle(pg, 100)
        pg.click('#dci-ocr [data-ocr=run]')
        pg.wait_for_selector('#dci-ocr [data-ocr-text]', timeout=20000)
        d1 = pg.evaluate("[window.__ocr.calls, document.querySelectorAll('#dci-ocr .dci-ocr-warn').length]")
        pg.click('#dci-ocr [data-ocr=supp]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Text from cover art: .*images of Discogs release/.test(li.textContent))", 30)
        d2 = pg.evaluate("[...document.querySelectorAll('#dci-log li')].map(li => li.textContent).filter(t => /Text from cover art: .*images of Discogs release/.test(t))")
        print('D) gelesen:', d1, '| Log:', d2)
        results.append(d1 == [[[1800, 1800], [1800, 1800]], 2] and any(f'images of Discogs release https://www.discogs.com/release/{rel}, read with text recognition' in t for t in d2))
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_dgimages3131():
    """Credits Importer 3.131.0 (collected items Z-DGIMAGES, Z-SUPPALL): "Load Discogs images" takes all images from Discogs's API (as the
    companion does), at their size there – the page of the release not read; and "＋ Supplement" offers the images too.
    A) Discogs's API gives three images (1200 px): three cards "Discogs r<id> · 1 … 3", no request for the release's page.
    B) An API without images: the page as before (its two images). [3.264.0] (Z-DGAUTH, S695, S696) the API without an access gives no
       addresses of images: with "Read Discogs pages" on, the page of the release and its gallery (the page has the first image only).
    C) "＋ Supplement": "＋ 🖼️ Images …" beside "＋ Text …"; a click opens the window of the text from cover art."""
    results = []
    rel = H.DISCOGS_ID
    page = '<html><body><img src="%s"><img src="%s"></body></html>' % (discogs_image(rel, 1, 600), discogs_image(rel, 2, 600))
    orig = H.discogs_release

    def run(with_images):
        pages = []
        if not with_images:
            # ([3.264.0] the pages of discogs.com with their data: the release, its gallery with both images)
            H.DG_WEB_MODE = 'dsdata'
            H.DG_WEB_RELEASES[rel] = dict(orig(), images=[{'type': 'primary', 'uri': discogs_image(rel, k, 600)} for k in (1, 2)])

        def dgrel():
            d = orig()
            if with_images:
                d['images'] = [{'type': 'primary', 'uri': discogs_image(rel, k, 1200), 'width': 1200, 'height': 1200} for k in (1, 2, 3)]
            return d
        H.discogs_release = dgrel
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            H.COVER_ART = list(ART)
            ctx = H.new_context(b)
            beta_on(ctx)

            def dg_page(route):
                pages.append(route.request.url)
                return route.fulfill(body=page, content_type='text/html', headers={'Access-Control-Allow-Origin': '*'})
            if with_images:
                ctx.route('https://www.discogs.com/release/**', dg_page)
            ctx.route('https://i.discogs.com/**', lambda r: r.fulfill(body=H.png_of(600, 600), content_type='image/png', headers={'Access-Control-Allow-Origin': '*'}))
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            if not with_images:
                pg.evaluate("localStorage.setItem('dci-dg-pages', 'true')")
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            supp = None
            if with_images:
                pg.click('[data-act=supp-open]')
                H.settle(pg, 300)
                supp = pg.evaluate("[...document.querySelectorAll('.dci-suppbar .dci-supp-btn')].map(b => [b.dataset.act, b.textContent.replace(/\\s+/g, ' ').trim()])")
                pg.click('.dci-suppbar [data-act=ocr-open]')
            else:
                H.src_menu(pg, 'ocr-open')
            pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
            pg.click('#dci-ocr [data-ocr-discogs]')
            H.wait_for(pg, "document.querySelectorAll('#dci-ocr .dci-ocr-owncard').length >= 2", 20)
            H.settle(pg, 500)
            cards = pg.evaluate("[...document.querySelectorAll('#dci-ocr .dci-ocr-owncard')].map(c => c.querySelector('.dci-ocr-type > span:last-child').textContent.trim())")
            b.close()
            return cards, list(pages) if with_images else [p for p, _ in H.DG_WEB_CALLS], supp, errs
    try:
        cards, pages, supp, errs = run(True)
        print('A)', cards, pages, '\nC)', supp)
        results.append(cards == [f'Discogs r{rel} · {k}' for k in (1, 2, 3)] and pages == [] and not errs)
        results.append(supp and ['supp-text', '＋ 📄Text …'] in supp and ['ocr-open', '＋ 🖼️Images …'] in supp)
        cards2, pages2, _, _ = run(False)
        print('B)', cards2, pages2)
        results.append(cards2 == [f'Discogs r{rel} · {k}' for k in (1, 2)] and pages2[-2:] == [f'/release/{rel}', f'/release/{rel}-Test-Band-Testalbum/image/SW1hZ2U61'])
    finally:
        H.discogs_release = orig
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_ocrstart():
    """[3.34.8] "… from cover art" beside "Import credits …" (collected item 124).
    A) ([Z-BETAOFF] 3.115.0: on at first) "… from cover art" (until 3.114 with "beta"), joined to "Import credits …".
    B) A click: the dashboard without the import (nothing asked of Discogs, nothing imported), a message that offers "Start
       import", and the window of the text recognition with the release's images; "Load Discogs images (r1234)" from the
       release's links (asked of MusicBrainz).
    C) Read and "Import this text": the release is loaded with the text as its source ("Cover Art Archive images (Back, Booklet,
       Tray), read with text recognition") – still nothing of Discogs; the message is gone.
    D) Switched off in ⚙ Settings → Sources (until 3.114 Beta): the button goes."""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        H.COVER_ART = list(ART)
        ctx0 = H.new_context(b)
        pg0, errs0 = H.open_mb_edit(ctx0, companion=False)
        pg0.wait_for_selector('#dci-open', timeout=20000)
        H.settle(pg0, 500)
        a0 = pg0.evaluate("(() => { const b = document.getElementById('dci-open-ocr'); return !!b && !b.hidden && b.offsetParent !== null; })()")
        ctx = H.new_context(b)
        beta_on(ctx)
        ctx.add_init_script('window.__ocrTexts = %s;' % json.dumps(TEXTS))
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        reqs = []
        pg.on('request', lambda r: reqs.append(r.url))
        pg.wait_for_selector('#dci-open-ocr', state='visible', timeout=20000)
        a1 = pg.evaluate("""(() => { const o = document.getElementById('dci-open-src'), b = document.getElementById('dci-open-ocr'); const r1 = o.getBoundingClientRect(), r2 = b.getBoundingClientRect();
          return [b.firstChild.textContent.trim(), !!b.querySelector('.dci-beta-tag'), Math.round(r2.left - r1.right), getComputedStyle(o).borderTopRightRadius]; })()""")
        print('A) Beta aus – Knopf:', a0, '| an:', a1)
        results.append(a0 and a1 == ['… from cover art', False, -1, '0px'])   # (3.186.0, Z-SRCARROW: joined to "+ ↗", which stands right beside "Import credits …")
        pg.click('#dci-open-ocr')
        pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=15000)
        pg.wait_for_selector('#dci-ocr [data-ocr-discogs]', timeout=15000)
        b1 = pg.evaluate("""[!document.getElementById('dci-overlay').hidden, [...document.querySelectorAll('[data-el=msgs] .dci-msg')].map(m => [m.textContent.replace(/\\s+/g, ' ').trim().slice(0, 120), !!m.querySelector('[data-act=start-import]')]),
          [...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent)), document.querySelectorAll('#dci-ocr .dci-ocr-card').length,
          [...document.querySelectorAll('#dci-ocr [data-ocr-discogs]')].map(x => x.textContent.trim())]""")
        dg = [u for u in reqs if 'discogs.com' in u]
        print('B) Dashboard:', b1, '| Discogs:', dg[:3])
        results.append(b1[0] and len(b1[1]) == 1 and b1[1][0][0].startswith('The import of this release has not started – the text read from the cover art') and b1[1][0][1]
                       and not b1[2] and b1[3] == 5 and b1[4] == ['Load Discogs images (r%s)' % H.DISCOGS_ID] and not dg)
        pg.uncheck('#dci-ocr [data-ocr-framefirst]')
        pg.click('#dci-ocr [data-ocr=run]')
        pg.wait_for_selector('#dci-ocr [data-ocr-text]', timeout=20000)
        c0 = pg.evaluate("!!document.querySelector('#dci-ocr [data-ocr=supp]')")
        pg.click('#dci-ocr [data-ocr=import]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
        H.settle(pg, 1000)
        c1 = pg.evaluate("""[document.querySelector('[data-el=source]').innerText.replace(/\\s+/g, ' ').trim(), [...document.querySelectorAll('section.dci-group .dci-gname strong')].map(x => x.textContent.trim()),
          [...document.querySelectorAll('[data-el=msgs] .dci-msg')].some(m => /has not started/.test(m.textContent))]""")
        dg = [u for u in reqs if 'discogs.com' in u]
        print('C) Quelle:', c1[0][:120], '| Einträge:', c1[1][:6], '| Hinweis noch da:', c1[2], '| Ergänzen vorher:', c0, '| Discogs:', dg[:3])
        results.append('Cover Art Archive images (Back, Booklet, Tray), read with text recognition' in c1[0] and 'j4vaman' in c1[1] and not c1[2] and not c0 and not dg)
        H.open_settings(pg, 'sources')
        pg.uncheck('[data-el=settings] [data-set=ocr-on]')
        H.settle(pg, 300)
        d1 = pg.evaluate("document.getElementById('dci-open-ocr').hidden")
        print('D) Beta aus – Knopf weg:', d1)
        results.append(d1)
        print('Fehler:', errs0, errs)
        results.append(not errs0 and not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_ocrsupp3115():
    """Credits Importer 3.115.0 (collected item Z-OCRSUPP): supplementing comes first.
    A) Discogs imported, the text read: "＋ Supplement the import with it" is the main button (filled), "Import this text" plain, its
       tooltip says it replaces the import.
    B) "Import this text": the question names Discogs; "Cancel": nothing happens – the window stays, Discogs stays the source.
    C) Asked again, "OK": the text replaces the import (the source is the text read)."""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        H.COVER_ART = list(ART)
        ctx = H.new_context(b)
        beta_on(ctx)
        ctx.add_init_script('window.__ocrTexts = %s;' % json.dumps(TEXTS))
        pg, errs = H.open_mb_edit(ctx, companion=False)
        asked = []
        answer = {'ok': False}

        def on_dialog(d):
            asked.append(d.message)
            if answer['ok']:
                d.accept()
            else:
                d.dismiss()
        pg.on('dialog', on_dialog)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        src0 = pg.evaluate("document.querySelector('[data-el=source]').innerText.replace(/\\s+/g, ' ').trim()")
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
        pg.uncheck('#dci-ocr [data-ocr-framefirst]')
        pg.click('#dci-ocr [data-ocr=run]')
        pg.wait_for_selector('#dci-ocr [data-ocr-text]', timeout=20000)
        a = pg.evaluate("""(() => { const s = document.querySelector('#dci-ocr [data-ocr=supp]'), i = document.querySelector('#dci-ocr [data-ocr=import]');
          return [s.classList.contains('dci-apply'), i.classList.contains('dci-apply'), i.title, !!(s.compareDocumentPosition(i) & Node.DOCUMENT_POSITION_PRECEDING)]; })()""")
        print('A) Knöpfe:', a)
        results.append(a[0] and not a[1] and a[2].startswith('Replaces the import') and a[3])
        pg.click('#dci-ocr [data-ocr=import]')
        H.settle(pg, 800)
        b1 = [asked[:], pg.evaluate("!!document.querySelector('#dci-ocr [data-ocr-text]')"),
              pg.evaluate("document.querySelector('[data-el=source]').innerText.replace(/\\s+/g, ' ').trim()") == src0]
        print('B) gefragt:', [m[:70] for m in b1[0]], '| Fenster und Quelle wie vorher:', b1[1:])
        results.append(len(b1[0]) == 1 and b1[0][0].startswith('“Import this text” replaces the import of Discogs') and b1[1] and b1[2] and 'Discogs' in src0)
        answer['ok'] = True
        pg.click('#dci-ocr [data-ocr=import]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.settle(pg, 800)
        c1 = pg.evaluate("document.querySelector('[data-el=source]').innerText.replace(/\\s+/g, ' ').trim()")
        print('C) Quelle:', c1[:120], '| gefragt:', [m[:90] for m in asked])
        results.append(len(asked) == 2 and 'read with text recognition' in c1)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_suppnav3116():
    """Credits Importer 3.116.0 (collected items Z-SUPPMSG, Z-SUPPNAV): a supplement read from the cover art says what it brings and
    can be found in the dashboard. Discogs imported; the images say "Drum Guy – drums", "Produced by Bob Produser" (one letter
    off), "Anna Neu – piano" (Back), "Written by Writer Z" (Booklet; Discogs: Composed By on track 3 – (review) a writer is very
    similar only on the same tracks: here a new role) and "Bass Man – bass" (Tray).
    A) "＋ Supplement": the message at the top "2 new · 3 there already or very similar" (no button with it), in the window (which
       stays open); the log has the supplement's line; the list offers Anna Neu and Writer Z's writer (both chosen), nothing else.
    B) Taken over: "🖼️ 2 ‹ ›" in the footer; 🖼️ at the heads of Anna Neu, Drum Guy, Bob Producer, Bass Man and Writer Z, not of
       Keys Guy; › goes to Anna Neu (flashing); "From the cover art · Back" at Anna Neu, "… · Tray" at Bass Man (a line said again),
       (review) "… · Booklet" at Writer Z (his row on the works).
    C) "🖼️ Only from images": only the entries with 🖼️ shown; off: all again.
    D) The same images again with only "Drum Guy – drums": "nothing new – 1 there already or very similar. Nothing was changed.";
       nothing to take over.
    Credits Importer 3.148.0 (collected item Z-OCRNAMES): "Drurn Guy" (rn read for m) is Drum Guy – no row; "Bob Produser" (one letter
    off, no slip of reading) is offered as "check the spelling" (read from an image), not to tick: "… 2 new · 1 to check (read from
    an image) · 3 there already or very similar"."""
    import copy
    texts = copy.deepcopy(TEXTS)
    texts[0]['text'] = 'Drurn Guy - drums\n\nProduced by Bob Produser\n\nAnna Neu - piano\n'
    texts[1]['text'] = 'Written by Writer Z\n'
    texts[2]['text'] = 'Bass Man - bass\n'
    SECS = "[...document.querySelectorAll('section.dci-group')].filter(s => s.getClientRects().length).map(s => (s.querySelector('.dci-gname strong') || {}).textContent)"
    OCRDOTS = "[...document.querySelectorAll('section.dci-group')].filter(s => s.querySelector('.dci-ocr-dot')).map(s => (s.querySelector('.dci-gname strong') || {}).textContent).sort()"
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        H.COVER_ART = list(ART)
        ctx = H.new_context(b)
        beta_on(ctx)
        ctx.add_init_script('window.__ocrTexts = %s;' % json.dumps(texts))
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
        pg.uncheck('#dci-ocr [data-ocr-framefirst]')
        pg.click('#dci-ocr [data-ocr=run]')
        pg.wait_for_selector('#dci-ocr [data-ocr-text]', timeout=20000)
        pg.click('#dci-ocr [data-ocr=supp]')
        H.wait_for(pg, "(n => !!n && !/Adding the source/.test(n.textContent))(document.querySelector('#dci-ocr [data-el=ocr-suppnote]'))", 30)
        H.settle(pg, 500)
        a = pg.evaluate("""[[...document.querySelectorAll('[data-el=msgs] .dci-msg')].map(m => m.textContent.replace(/\\s+/g, ' ').trim()).filter(t => /^Added source:/.test(t)),
          document.querySelector('#dci-ocr [data-el=ocr-suppnote]').textContent.trim(),
          [...document.querySelectorAll('#dci-log li')].map(li => li.textContent).filter(t => /Added source: Text – 3 confirmed, 2 new/.test(t)).length,
          [...document.querySelectorAll('[data-el=supp] .dci-supp-row')].map(r => [r.querySelector('td:nth-child(3) strong') ? r.querySelector('td:nth-child(3) strong').textContent.trim() : '', r.className.replace('dci-supp-row ', ''), r.querySelector('input').checked])]""")
        print('A) Meldung:', a[0], '| Fenster:', a[1], '| Protokoll:', a[2], '| Liste:', a[3])
        want = 'Added source: the cover art – 2 new · 1 to check (read from an image) · 3 there already or very similar.'
        results.append(len(a[0]) == 1 and a[0][0].startswith(want) and not a[0][0].endswith('To the editor') and a[1].startswith(want) and a[2] == 1
                       and sorted(a[3]) == [['Anna Neu', 'dci-supp-row-entry', True], ['Bob Producer', 'dci-supp-row-spell', False], ['Writer Z', 'dci-supp-row-role', True]])
        pg.click('#dci-ocr [data-ocr=close]')
        pg.click('[data-el=supp] [data-act=supp-apply]')
        H.settle(pg, 1500)
        H.wait_still(pg, "document.body.innerHTML", 10, 300)
        b1 = [pg.evaluate("(c => c ? c.querySelector('.dci-yell-n').textContent.trim() : null)(document.querySelector('[data-el=yell] .dci-ocrnav-c'))"), pg.evaluate(OCRDOTS)]
        if b1[0]:
            pg.click('[data-el=yell] .dci-ocrnav-c [data-act=ocr-next].dci-yell-n')
        H.settle(pg, 300)
        b2 = pg.evaluate("(f => f ? (f.closest('section.dci-group').querySelector('.dci-gname strong') || {}).textContent : null)(document.querySelector('.dci-flash'))")
        # the image a line comes from, at the head of its entry (as for the rows of an import of the cover art)
        b3 = pg.evaluate("[...document.querySelectorAll('section.dci-group')].filter(s => s.querySelector('.dci-gcoverfrom')).map(s => [(s.querySelector('.dci-gname strong') || {}).textContent, s.querySelector('.dci-gcoverfrom').textContent.trim()]).sort()")
        print('B) Fußzeile:', b1[0], '| 🖼️ an:', b1[1], '| › zu:', b2, '| Bild:', b3)
        results.append(b1[0] == '🖼️ 2' and b1[1] == ['Anna Neu', 'Bass Man', 'Bob Producer', 'Drum Guy', 'Writer Z'] and b2 == 'Anna Neu'
                       and dict(b3).get('Anna Neu', '').startswith('From the cover art · Back') and dict(b3).get('Bass Man', '').startswith('From the cover art · Tray')
                       and dict(b3).get('Writer Z', '').startswith('From the cover art · Booklet'))
        all0 = pg.evaluate(SECS)
        pg.check('[data-el=ocr-filter] input[data-f=filter-ocr]')
        H.settle(pg, 300)
        c1 = sorted(pg.evaluate(SECS))
        pg.uncheck('[data-el=ocr-filter] input[data-f=filter-ocr]')
        H.settle(pg, 300)
        c2 = pg.evaluate(SECS)
        print('C) nur Bilder:', c1, '| aus:', len(c2), 'von', len(all0))
        results.append(c1 == b1[1] and len(c2) == len(all0) and 'Keys Guy' in all0)
        # D) the window again (kept at its result), its texts changed by hand: only Drum Guy
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr [data-ocr-text]', timeout=10000)
        boxes = pg.locator('#dci-ocr [data-ocr-text]')
        for k in range(boxes.count()):
            boxes.nth(k).fill('Drum Guy - drums' if k == 0 else '')
        pg.click('#dci-ocr [data-ocr=supp]')
        H.wait_for(pg, "(n => !!n && /nothing new/.test(n.textContent))(document.querySelector('#dci-ocr [data-el=ocr-suppnote]'))", 30)
        H.settle(pg, 300)
        d1 = pg.evaluate("""[document.querySelector('#dci-ocr [data-el=ocr-suppnote]').textContent.trim(),
          [...document.querySelectorAll('[data-el=msgs] .dci-msg')].filter(m => /nothing new/.test(m.textContent)).length,
          document.querySelectorAll('[data-el=supp] .dci-supp-row').length, !!document.querySelector('[data-el=supp] [data-act=supp-apply]')]""")
        print('D) nichts Neues:', d1)
        results.append(d1[0] == 'Added source: the cover art – nothing new (1 there already or very similar). Nothing was changed.' and d1[1] == 1 and d1[2] == 0 and not d1[3])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_tcpmulti3117():
    """Credits Importer 3.117.0 (collected item Z-TCPMULTI, rule S179): surnames alone in the brackets after a title, from the cover art as a
    supplement of the Discogs import: "1. Song One (Man - Guy) 3'10".
    A) "Man": one person of the dashboard with that last name (Bass Man) – the writer's row of track 1 joins his entry (no entry "Man").
    B) "Guy": four of them (Guitar Guy, Keys Guy, Drum Guy, Photo Guy) – the entry "Guy" asks which one ("Guy: which person of that
       name?", the four to choose); chosen: Drum Guy, linked."""
    import copy
    texts = copy.deepcopy(TEXTS)
    texts[0]['text'] = "1. Song One (Man - Guy) 3'10\n"
    texts[1]['text'] = ''
    texts[2]['text'] = ''
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        H.COVER_ART = list(ART)
        ctx = H.new_context(b)
        beta_on(ctx)
        ctx.add_init_script('window.__ocrTexts = %s;' % json.dumps(texts))
        H.RULES_OFF = ['+S869']  # [3.318.0] (S869) composers from the titles: a quick switch, off by default
        pg, errs = H.open_mb_edit(ctx, companion=False)
        H.RULES_OFF = []
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
        pg.uncheck('#dci-ocr [data-ocr-framefirst]')
        pg.click('#dci-ocr [data-ocr=run]')
        pg.wait_for_selector('#dci-ocr [data-ocr-text]', timeout=20000)
        pg.click('#dci-ocr [data-ocr=supp]')
        H.wait_for(pg, "(n => !!n && !/Adding the source/.test(n.textContent))(document.querySelector('#dci-ocr [data-el=ocr-suppnote]'))", 30)
        pg.click('#dci-ocr [data-ocr=close]')
        pg.click('[data-el=supp] [data-act=supp-apply]')
        H.settle(pg, 2000)
        H.wait_still(pg, "document.body.innerHTML", 10, 300)
        NAMES = "[...document.querySelectorAll('section.dci-group')].map(s => (s.querySelector('.dci-gname strong') || {}).textContent)"
        names = pg.evaluate(NAMES)
        print('A) Einträge:', names)
        # (the writer's row from the cover art is his: 🖼️ at his entry)
        wcol = pg.evaluate("[...document.querySelectorAll('section.dci-group')].filter(s => (s.querySelector('.dci-gname strong') || {}).textContent === 'Bass Man' && s.querySelector('.dci-ocr-dot')).length")
        print('   Bass Man in den Werken:', wcol)
        results.append('Man' not in names and 'Guy' in names and wcol == 1)
        sec = "[...document.querySelectorAll('section.dci-group')].find(s => (s.querySelector('.dci-gname strong') || {}).textContent === 'Guy')"
        b1 = pg.evaluate("(s => s ? [s.querySelector('.dci-gmatch').innerText.replace(/\\s+/g, ' ').trim(), [...s.querySelectorAll('select[data-f=artist-pick] option')].map(o => o.textContent.trim()).slice(1)] : null)(%s)" % sec)
        print('B) Frage:', b1)
        results.append(bool(b1) and b1[0].startswith('Guy: which person of that name?') and 'several of that name' in b1[0] and sorted(b1[1]) == ['Drum Guy', 'Guitar Guy', 'Keys Guy', 'Photo Guy'])
        pg.evaluate("(s => { const sel = s.querySelector('select[data-f=artist-pick]'); sel.value = [...sel.options].find(o => o.textContent.trim() === 'Drum Guy').value; sel.dispatchEvent(new Event('change', { bubbles: true })); })(%s)" % sec)
        H.settle(pg, 800)
        b2 = pg.evaluate("[...document.querySelectorAll('section.dci-group')].filter(s => (s.querySelector('.dci-gname strong') || {}).textContent === 'Guy').map(s => s.querySelector('.dci-gmatch').innerText.replace(/\\s+/g, ' ').trim())")
        print('   gewählt:', b2)
        results.append(len(b2) == 1 and 'Drum Guy' in b2[0])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_ocrpeek():
    """[3.34.9] Images in their proportions, larger on mouse-over (collected item 129).
    A) The tiles of the images are alike (square), each image whole in its tile (contain, nothing cut off).
    B) The mouse rests on the Booklet (1246 × 1634): after a short pause (300 ms) its larger view beside the tile – the 1200 px image of
       the Cover Art Archive, in its proportions, its longer side 480 px; the mouse leaves: gone.
    C) In the frames step the small images beside the view are whole too and show the larger view; an own file (300 × 800)
       is shown larger (480 px high)."""
    results = []
    PEEK = """(() => { const el = document.getElementById('dci-ocr-peek'); if (!el || el.hidden) return null; const i = el.querySelector('img'); const r = el.getBoundingClientRect();
      return { src: i.getAttribute('src'), w: Math.round(i.getBoundingClientRect().width), h: Math.round(i.getBoundingClientRect().height), left: Math.round(r.left), right: Math.round(r.right),
        label: el.querySelector('span').textContent }; })()"""
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        H.COVER_ART = list(ART)
        ctx = H.new_context(b)
        beta_on(ctx)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr .dci-ocr-card img:not(.dci-sbi img)', timeout=10000)
        H.settle(pg, 500)
        a = pg.evaluate("""[...document.querySelectorAll('#dci-ocr .dci-ocr-card img:not(.dci-sbi img)')].map(i => { const r = i.getBoundingClientRect(); return [Math.round(r.width), Math.round(r.height), getComputedStyle(i).objectFit]; })""")
        print('A) Kacheln:', a)
        results.append(len(a) == 5 and len({(w, h) for w, h, _ in a}) == 1 and a[0][0] == a[0][1] and all(f == 'contain' for _, _, f in a))
        card = pg.locator('#dci-ocr .dci-ocr-card img:not(.dci-sbi img)').nth(2)
        card.hover()
        H.settle(pg, 100)
        b0 = pg.evaluate(PEEK)
        H.settle(pg, 700)
        b1 = pg.evaluate(PEEK)
        cr = card.bounding_box()
        pg.mouse.move(5, 5)
        H.settle(pg, 200)
        b2 = pg.evaluate(PEEK)
        print('B) sofort:', b0, '| nach der Pause:', b1, '| Kachel rechts:', round(cr['x'] + cr['width']), '| weg:', b2)
        # (b0: right after the mouse came – not checked, a slow machine may need longer than the pause to get there)
        results.append(b1 and b1['src'].endswith('/13-1200.jpg') and b1['h'] == 480 and abs(b1['w'] - round(480 * 1246 / 1634)) <= 2
                       and (b1['left'] >= cr['x'] + cr['width'] or b1['right'] <= cr['x']) and b1['label'] == 'Booklet' and b2 is None)
        # C) an own file and the frames step
        pg.set_input_files('#dci-ocr [data-ocr-files]', files=[{'name': 'narrow.png', 'mimeType': 'image/png', 'buffer': H.png_of(300, 800)}])
        H.settle(pg, 300)
        pg.locator('#dci-ocr .dci-ocr-owncard img:not(.dci-sbi img)').hover()
        H.settle(pg, 800)
        c1 = pg.evaluate(PEEK)
        pg.mouse.move(5, 5)
        pg.click('#dci-ocr [data-ocr=frames]')
        pg.wait_for_selector('#dci-ocr [data-ocr-view]', timeout=10000)
        th = pg.locator('#dci-ocr .dci-ocr-thumb img').nth(1)
        th.hover()
        H.settle(pg, 800)
        c2 = pg.evaluate(PEEK)
        c3 = pg.evaluate("getComputedStyle(document.querySelector('#dci-ocr .dci-ocr-thumb img')).objectFit")
        print('C) eigene Datei:', c1, '| Rahmen-Schritt:', c2, c3)
        results.append(c1 and c1['src'].startswith('blob:') and c1['h'] == 480 and c1['w'] == 180 and c2 and c2['src'].endswith('-1200.jpg') and c3 == 'contain')
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_ocrload():
    """[3.34.10] Loading the images: how far, and ahead (collected item 128).
    A) The window opened: the previews counted ("Previews: 0 of 5 loaded") until they are there; the three images ticked are
       loaded ahead, two at a time – Back and Booklet "loading …", Tray "waiting to load"; Front and Medium nothing.
    B) Tray unticked: out of the queue, never asked for; Booklet unticked while it loads ahead: it stops; Back comes: "loaded".
    C) ⚙ Settings → Sources "Load the images ticked ahead" off ([3.34.15] the default – on for A and B): opened again ([3.37.5] as it
       was left, so "↺ Start over" first), nothing is loaded ahead; the frames step loads the image itself and shows it loading in the view, then draws it; [3.34.15] after
       "Next" the others ticked come too, two at a time, the one shown first (Back, Booklet loading, the Tray waiting)."""
    results = []
    held = []
    CARD = "(() => Object.fromEntries([...document.querySelectorAll('#dci-ocr .dci-ocr-card')].map(c => [c.querySelector('.dci-ocr-type > span:last-child').textContent.trim(), (c.querySelector('.dci-ocr-load:not([hidden]) .dci-ocr-loadtext') || {}).textContent || ''])))()"
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        H.COVER_ART = list(ART)
        ctx = H.new_context(b)
        beta_on(ctx)
        # [3.34.15] loading ahead is off by default: on for A and B
        ctx.add_init_script("if (!sessionStorage.getItem('t-preload')) { localStorage.setItem('dci-ocr-preload', 'true'); sessionStorage.setItem('t-preload', '1'); }")
        ctx.route(re.compile(r'https://coverartarchive\.org/release/[^/]+/\d+(-250)?\.jpg$'), lambda r: held.append(r))
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
        H.settle(pg, 600)
        orig = lambda: sorted(r.request.url.rsplit('/', 1)[1] for r in held if not r.request.url.endswith('-250.jpg'))
        a = [pg.evaluate("(document.querySelector('#dci-ocr [data-ocr-previews]:not([hidden])') || {}).textContent || ''"), pg.evaluate(CARD), orig()]
        print('A) Vorschau:', a[0], '| Kacheln:', a[1], '| Originale angefragt:', a[2])
        results.append(a[0] == 'Previews: 0 of 5 loaded' and a[1] == {'Front': '', 'Back': 'loading …', 'Booklet': 'loading …', 'Tray': 'waiting to load', 'Medium': ''}
                       and a[2] == ['12.jpg', '13.jpg'])
        pg.uncheck('#dci-ocr [data-ocr-sel="3"]')
        H.settle(pg, 200)
        pg.uncheck('#dci-ocr [data-ocr-sel="2"]')
        H.settle(pg, 300)
        b1 = pg.evaluate(CARD)
        for r in [r for r in held if r.request.url.endswith('/12.jpg') or r.request.url.endswith('-250.jpg')]:
            r.fallback()
        H.settle(pg, 800)
        b2 = [pg.evaluate(CARD), orig(), pg.evaluate("(document.querySelector('#dci-ocr [data-ocr-previews]:not([hidden])') || {}).textContent || ''")]
        print('B) abgehakt:', b1, '| Back da:', b2)
        results.append(b1 == {'Front': '', 'Back': 'loading …', 'Booklet': '', 'Tray': '', 'Medium': ''} and b2[0]['Back'] == 'loaded' and b2[0]['Booklet'] == ''
                       and b2[1] == ['12.jpg', '13.jpg'] and b2[2] == '')
        pg.click('#dci-ocr [data-ocr=close]')
        # C) loading ahead off
        held.clear()
        H.open_settings(pg, 'sources')
        c0 = pg.evaluate("[!!document.querySelector('[data-el=settings] [data-set=ocr-preload]'), document.querySelector('[data-el=settings] [data-set=ocr-preload]').checked]")
        pg.uncheck('[data-el=settings] [data-set=ocr-preload]')
        H.settle(pg, 200)
        stored = pg.evaluate("localStorage.getItem('dci-ocr-preload')")
        H.src_menu(pg, 'ocr-open')
        # [3.37.5] as it was left: started over (asked, accepted)
        pg.wait_for_selector('#dci-ocr [data-ocr=restart]', timeout=10000)
        pg.click('#dci-ocr [data-ocr=restart]')
        pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
        H.settle(pg, 600)
        c1 = [orig(), pg.evaluate(CARD)]
        pg.click('#dci-ocr [data-ocr=frames]')
        pg.wait_for_selector('#dci-ocr .dci-ocr-viewwait .dci-ocr-load:not([hidden])', timeout=10000)
        H.settle(pg, 300)
        THUMBS = "Object.fromEntries([...document.querySelectorAll('#dci-ocr .dci-ocr-thumb')].map(t => [t.querySelector('strong').textContent, (t.querySelector('.dci-ocr-load:not([hidden]) .dci-ocr-loadtext') || {}).textContent || '']))"
        c2 = [pg.evaluate("document.querySelector('#dci-ocr .dci-ocr-viewwait').innerText.replace(/\\s+/g, ' ').trim()"), orig(), pg.evaluate(THUMBS)]
        for r in list(held):
            r.fallback()
        pg.wait_for_selector('#dci-ocr [data-ocr-view]', timeout=10000)
        print('C) Schalter:', c0, stored, '| geöffnet:', c1, '| Rahmen-Schritt:', c2)
        # [3.34.15] after "Next" all images ticked are loaded, two at a time, the one shown first (the Tray waits)
        results.append(c0 == [True, True] and stored is None and c1[0] == [] and set(c1[1].values()) == {''}
                       and c2[0] == 'Loading the image … loading …' and c2[1] == ['12.jpg', '13.jpg']
                       and c2[2] == {'Back': 'loading …', 'Booklet': 'loading …', 'Tray': 'waiting to load'})
        print('Fehler:', errs)
        results.append(not errs)
        for r in held:
            try:
                r.abort()
            except Exception:
                pass
        # requests the page gave up while held: no handler left waiting for them
        ctx.unroute_all(behavior='ignoreErrors')
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_ocrthumbs():
    """[3.34.13] The images beside the frames clicked (collected item 132; before, a click on them went nowhere).
    A) Frames for the Back, Booklet, Tray: a click on the Tray shows it ("image 3 of 3 · Tray", marked as current); a frame drawn
       on it.
    B) The Booklet chosen with the keyboard (Enter on its small image), then the Back by a click: each shown; the Tray keeps its
       frame.
    C) Read: the Back and the Booklet whole, of the Tray only its frame (×3: a small image)."""
    results = []
    HEAD = "[document.querySelector('#dci-ocr .dci-ocr-head .dci-sub').textContent.trim(), [...document.querySelectorAll('#dci-ocr .dci-ocr-thumb')].map(t => [t.getAttribute('aria-current'), t.innerText.replace(/\\s+/g, ' ').trim()])]"
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        H.COVER_ART = list(ART)
        ctx = H.new_context(b)
        beta_on(ctx)
        ctx.add_init_script('window.__ocrTexts = %s;' % json.dumps(TEXTS))
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
        pg.click('#dci-ocr [data-ocr=frames]')
        pg.wait_for_selector('#dci-ocr [data-ocr-view]', timeout=10000)

        def shown(what):
            H.wait_for(pg, "(() => { const h = document.querySelector('#dci-ocr .dci-ocr-head .dci-sub'); return h && h.textContent.includes(%s) && !!document.querySelector('#dci-ocr [data-ocr-view]'); })()" % json.dumps(what), 15)
            H.settle(pg, 150)
            return pg.evaluate(HEAD)
        a0 = pg.evaluate(HEAD)
        pg.click('#dci-ocr [data-ocr-cur="2"]')
        a1 = shown('Tray')
        drag_img(pg, 50, 50, 450, 150)
        a2 = pg.evaluate(HEAD)
        print('A) zuerst:', a0, '| Tray angeklickt:', a1, '| Rahmen:', a2[1][2])
        results.append(a0[0] == 'frames · image 1 of 3 · Back' and a1[0] == 'frames · image 3 of 3 · Tray'
                       and [x[0] for x in a1[1]] == ['false', 'false', 'true'] and a2[1][2][1] == 'Tray 1 frame')
        pg.focus('#dci-ocr [data-ocr-cur="1"]')
        pg.keyboard.press('Enter')
        b1 = shown('Booklet')
        pg.click('#dci-ocr [data-ocr-cur="0"]')
        b2 = shown('Back')
        print('B) Tastatur:', b1[0], '| Klick:', b2[0], '| Tray:', b2[1][2])
        results.append(b1[0] == 'frames · image 2 of 3 · Booklet' and b2[0] == 'frames · image 1 of 3 · Back' and b2[1][2][1] == 'Tray 1 frame')
        pg.click('#dci-ocr [data-ocr=run]')
        pg.wait_for_selector('#dci-ocr [data-ocr-text]', timeout=20000)
        c = pg.evaluate('window.__ocr.calls')
        print('C) gelesen:', c)
        results.append(c == [[1500, 1500], [1246, 1634], [1200, 300]])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_ocrwindow():
    """[3.34.14] The window "Text from cover art" (collected item 134).
    A) The same size in every step: the bar at its foot at the same place while choosing, beside the frames of the Back, the
       Booklet, the Tray (there "Next image →" is greyed out, not gone) and while checking the text.
    B) The image of the frames step takes the room there (the Back larger than the 560 px before, square); the window made
       smaller at its lower right corner: the image smaller, the size remembered.
    C) Moved by its head; closed and opened again: at the same place, of the same size.
    D) [3.34.18] It stays above the dashboard (collected item 138): a click into the dashboard, the rules opened as a window of
       their own (⚙ → Appearance: in a window), a click into them and into the log – the window is still in front (the point at
       its head is its own, its z-index the highest).
    E) [3.34.23] ⚙ Settings → Sources "Keep “Text from cover art” in front of the dashboard" (138b; on by default) switched off: a
       click into the dashboard brings the dashboard in front of it (stored false); on again: the window in front at once."""
    results = []
    FOOT = "(() => { const w = document.getElementById('dci-ocr'); const f = w.querySelector('.dci-ocr-foot').getBoundingClientRect(); const r = w.getBoundingClientRect(); return [Math.round(f.top), Math.round(f.bottom), [r.left, r.top, r.width, r.height].map(Math.round)]; })()"
    VIEW = "(() => { const v = document.querySelector('#dci-ocr [data-ocr-view]'); return v ? [v.width, v.height] : null; })()"
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        H.COVER_ART = list(ART)
        ctx = H.new_context(b)
        beta_on(ctx)
        ctx.add_init_script('window.__ocrTexts = %s;' % json.dumps(TEXTS))
        ctx.add_init_script("localStorage.setItem('dci-rules-place', JSON.stringify('window'))")  # D) the rules as a window
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
        H.settle(pg, 300)
        feet = [('pick', pg.evaluate(FOOT))]
        pg.click('#dci-ocr [data-ocr=frames]')
        views = []
        for i, what in enumerate(['Back', 'Booklet', 'Tray']):
            H.wait_for(pg, "(() => { const h = document.querySelector('#dci-ocr .dci-ocr-head .dci-sub'); return h && h.textContent.includes(%s) && !!document.querySelector('#dci-ocr [data-ocr-view]'); })()" % json.dumps(what), 15)
            H.settle(pg, 250)
            feet.append((what, pg.evaluate(FOOT)))
            views.append(pg.evaluate(VIEW))
            if i < 2:
                pg.click('#dci-ocr [data-ocr=next]')
        last_next = pg.evaluate("(() => { const n = document.querySelector('#dci-ocr [data-ocr=next]'); return n ? n.disabled : null; })()")
        pg.click('#dci-ocr [data-ocr=run]')
        pg.wait_for_selector('#dci-ocr [data-ocr-text]', timeout=20000)
        H.settle(pg, 300)
        feet.append(('result', pg.evaluate(FOOT)))
        print('A) Fußleiste:', feet, '| „Next image" am Ende gesperrt:', last_next)
        results.append(len({tuple(f[1][:2]) for f in feet}) == 1 and len({tuple(f[1][2]) for f in feet}) == 1 and last_next is True
                       and feet[0][1][1] <= 1000)
        print('   Ansichten:', views)
        results.append(views[0][0] == views[0][1] > 600 and abs(views[1][0] / views[1][1] - 1246 / 1634) < 0.01 and views[2] == [500, 500])
        # B) smaller at the lower right corner (the image of the Back again)
        pg.click('#dci-ocr [data-ocr=back]')
        pg.click('#dci-ocr [data-ocr=frames]')
        pg.wait_for_selector('#dci-ocr [data-ocr-view]', timeout=10000)
        H.settle(pg, 300)
        r0 = pg.evaluate(FOOT)[2]
        v0 = pg.evaluate(VIEW)
        pg.mouse.move(r0[0] + r0[2] - 3, r0[1] + r0[3] - 3)
        pg.mouse.down()
        pg.mouse.move(r0[0] + r0[2] - 303, r0[1] + r0[3] - 253, steps=6)
        pg.mouse.up()
        H.settle(pg, 700)
        # ((3.289.0) the new size is stored a moment after the page is still – on a slow machine about every third run read the old one)
        H.wait_for(pg, "((JSON.parse(localStorage.getItem('dci-geom:ocr') || 'null') || {}).w || 9999) < 1300", 5)
        r1 = pg.evaluate(FOOT)[2]
        v1 = pg.evaluate(VIEW)
        g1 = pg.evaluate("JSON.parse(localStorage.getItem('dci-geom:ocr') || 'null')")
        print('B) Fenster', r0, '→', r1, '| Bild', v0, '→', v1, '| gemerkt', g1)
        results.append(r1[2] < r0[2] - 200 and r1[3] < r0[3] - 150 and v1[0] < v0[0] and v1[0] == v1[1] and g1 and abs(g1['w'] - r1[2]) <= 1 and abs(g1['h'] - r1[3]) <= 1)
        # C) moved by its head, closed and opened again
        hb = pg.locator('#dci-ocr .dci-ocr-head h2').bounding_box()
        pg.mouse.move(hb['x'] + 20, hb['y'] + 8)
        pg.mouse.down()
        pg.mouse.move(hb['x'] + 140, hb['y'] + 68, steps=6)
        pg.mouse.up()
        H.settle(pg, 200)
        r2 = pg.evaluate(FOOT)[2]
        pg.click('#dci-ocr [data-ocr=back]')
        pg.click('#dci-ocr [data-ocr=close]')
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
        H.settle(pg, 300)
        r3 = pg.evaluate(FOOT)[2]
        print('C) verschoben', r2, '| wieder geöffnet', r3)
        results.append(abs(r2[0] - r1[0] - 120) <= 2 and abs(r2[1] - r1[1] - 60) <= 2 and r3 == r2)
        # D) above the dashboard, the rules and the log
        TOP = "(() => { const w = document.getElementById('dci-ocr').getBoundingClientRect(); const e = document.elementFromPoint(w.left + w.width / 2, w.top + 12); return !!(e && e.closest('#dci-ocr')); })()"
        DOWN = "(sel) => { const e = document.querySelector(sel); if (e) e.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true })); return !!e; }"
        top = [pg.evaluate(TOP)]
        pg.evaluate(DOWN, '#dci-overlay .dci-panel')
        top.append(pg.evaluate(TOP))
        pg.evaluate("document.querySelector('.dci-head [data-act=rules]').click()")
        pg.wait_for_selector('#dci-rules [data-rsect=roles]', timeout=10000)
        H.settle(pg, 300)
        top.append(pg.evaluate(TOP))
        pg.evaluate(DOWN, '#dci-rules')
        top.append(pg.evaluate(TOP))
        log = pg.evaluate(DOWN, '#dci-log')
        top.append(pg.evaluate(TOP))
        zs = pg.evaluate("['dci-ocr', 'dci-overlay', 'dci-rules', 'dci-log'].map(id => { const e = document.getElementById(id); return e ? getComputedStyle(e).zIndex : null; })")
        docked = pg.evaluate("document.getElementById('dci-rules').classList.contains('dci-rules-docked')")
        print('D) vorn:', top, '| Log:', log, '| Regeln angedockt:', docked, '| z-index (OCR, Dashboard, Regeln, Log):', zs)
        results.append(all(top) and not docked and int(zs[0]) > max(int(z) for z in zs[1:] if z and z != 'auto'))
        # E) [3.34.23] ⚙ Settings → Sources "Keep … in front" off (138b): a click into the dashboard brings it in front; on again: the
        #    window in front at once
        H.open_settings(pg)
        pg.locator('[data-el=settings] .dci-set-tab[data-topic=sources]').evaluate('b => b.click()')
        H.settle(pg, 150)
        sw = pg.locator('[data-el=settings] [data-set=ocr-front]')
        e0 = sw.is_checked()
        sw.evaluate('x => x.click()')
        H.settle(pg, 200)
        pg.evaluate(DOWN, '#dci-overlay .dci-panel')
        e1 = [pg.evaluate(TOP), pg.evaluate("localStorage.getItem('dci-ocr-front')")]
        sw.evaluate('x => x.click()')
        H.settle(pg, 200)
        e2 = [pg.evaluate(TOP), pg.evaluate("localStorage.getItem('dci-ocr-front')")]
        print('E) Einstellung an:', e0, '| aus, Klick ins Dashboard – Fenster vorn:', e1, '| wieder an:', e2)
        results.append(e0 is True and e1 == [False, 'false'] and e2 == [True, None])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_ocrtextfit():
    """[3.34.14] A) The hint "Reads best: text on a plain, even background …" while choosing and beside the frames (collected
    item 135). B) Each text field as high as its text (collected item 130):
    one line – a low field (two lines high, lower than its image); six lines typed – it grows, no scroll bar. C) Many words read uncertainly on the Back (5 of
    7): a yellow box names it ("Many words were read uncertainly in: Back") with the hint, the part is marked and says "5 of 7
    words"; the Booklet (1 of 6) not."""
    results = []
    texts = [{'text': 'Muzic bv Ann Lea\nMasterd bv Bob\n', 'words': [{'text': w, 'confidence': c} for w, c in
             [('Muzic', 30), ('bv', 20), ('Ann', 90), ('Lea', 40), ('Masterd', 35), ('bv', 25), ('Bob', 92)]]},
             {'text': 'Drums - Drum Guy\n', 'words': [{'text': w, 'confidence': c} for w, c in
              [('Drums', 95), ('Drum', 96), ('Guy', 40), ('Bass', 90), ('Man', 91), ('Keys', 93)]]}]
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        H.COVER_ART = list(ART)
        ctx = H.new_context(b)
        beta_on(ctx)
        ctx.add_init_script('window.__ocrTexts = %s;' % json.dumps(texts))
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
        PLAIN = "(document.querySelector('#dci-ocr [data-ocr-plain]') || {}).textContent || ''"
        a0 = pg.evaluate(PLAIN)
        pg.uncheck('#dci-ocr [data-ocr-sel="3"]')
        pg.click('#dci-ocr [data-ocr=frames]')
        pg.wait_for_selector('#dci-ocr [data-ocr-view]', timeout=10000)
        a1 = pg.evaluate(PLAIN)
        print('A) Hinweis:', a0, '|', a1 == a0)
        results.append(a0.startswith('Reads best: text on a plain, even background') and a1 == a0)
        pg.click('#dci-ocr [data-ocr=run]')
        pg.wait_for_selector('#dci-ocr [data-ocr-text="1:0"]', timeout=20000)
        H.settle(pg, 300)
        H_ = "(() => { const t = document.querySelector('#dci-ocr [data-ocr-text=\"1:0\"]'); const c = document.querySelector('#dci-ocr [data-ocr-zoom=\"1:0\"]'); return [Math.round(t.getBoundingClientRect().height), Math.round(c.getBoundingClientRect().height), t.scrollHeight <= t.clientHeight + 1]; })()"
        b0 = pg.evaluate(H_)
        pg.click('#dci-ocr [data-ocr-text="1:0"]')
        pg.keyboard.press('Control+End')
        for line in ['Bass – Bass Man', 'Keys – Keys Guy', 'Organ – Org Guy', 'Piano – Piano Man', 'Guitar – Guitar Guy', 'Violin – Violin Guy']:
            pg.keyboard.press('Enter')
            pg.keyboard.type(line)
        b1 = pg.evaluate(H_)
        print('B) Textfeld (Höhe, Bild, ohne Rollbalken): eine Zeile', b0, '| sieben Zeilen', b1)
        results.append(b0[0] < 80 and b0[0] < b0[1] and b0[2] and b1[0] > b0[0] + 80 and b1[2])
        c = pg.evaluate("""(() => { const el = document.getElementById('dci-ocr'); const box = el.querySelector('[data-ocr-busy]');
          return { box: box ? box.innerText.replace(/\\s+/g, ' ').trim() : null, parts: [...el.querySelectorAll('[data-ocr-part]')].map(p => [p.dataset.ocrPart, p.classList.contains('dci-ocr-busypart'), (p.querySelector('.dci-ocr-busyline') || {}).textContent || '']) }; })()""")
        print('C) gelb:', c)
        results.append(c['box'] and c['box'].startswith('Many words were read uncertainly in: Back Text on a plain, even background reads best')
                       and c['parts'] == [['0:0', True, '5 of 7 words read uncertainly here – see the hint above'], ['1:0', False, '']])
        pg.click('#dci-ocr [data-ocr-goto="0:0"]')
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_ocrauto():
    """[3.34.15] No image ticked at first; "Auto-select" (collected item 136); loading ahead at most 24 (collected item 128b).
    A) Opened: nothing ticked ("0 of 5 images"), "Next" greyed out, "Auto-select" not pressed.
    B) "Auto-select": pressed, Back, Booklet, Tray ticked (Front and Medium not), stored.
    C) The Booklet unticked and the Front ticked by hand; "Auto-select" off: the Back and the Tray untick again – the Booklet stays
       unticked, the Front ticked.
    D) ⚙ Settings → Sources "Auto-select the images with credits" switched on while the window is open: the window's switch is
       pressed and the images are ticked at once ([3.37.5] the window as it was left: the Front ticked by hand stays); closed and
       opened again: as it was left.
    E) 30 booklet pages, loading ahead on: two load, 22 more wait, the last 6 are not loaded ahead."""
    results = []
    TICKS = "Object.fromEntries([...document.querySelectorAll('#dci-ocr .dci-ocr-card')].map(c => [c.querySelector('.dci-ocr-type > span:last-child').textContent.trim(), c.querySelector('input').checked]))"
    AUTO = "(() => { const b = document.querySelector('#dci-ocr [data-ocr=auto]'); return b ? b.getAttribute('aria-pressed') : null; })()"
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        H.COVER_ART = list(ART)
        ctx = H.new_context(b)
        beta_on(ctx, auto=False)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
        foot = "document.querySelector('#dci-ocr .dci-ocr-foot').innerText.replace(/\\s+/g, ' ').trim()"
        a = [pg.evaluate(TICKS), pg.evaluate(AUTO), pg.evaluate(foot), pg.evaluate("document.querySelector('#dci-ocr [data-ocr=frames]').disabled")]
        print('A) geöffnet:', a)
        results.append(set(a[0].values()) == {False} and a[1] == 'false' and a[2].startswith('0 of 5 images') and a[3] is True)
        pg.click('#dci-ocr [data-ocr=auto]')
        bb = [pg.evaluate(TICKS), pg.evaluate(AUTO), pg.evaluate("localStorage.getItem('dci-ocr-auto')")]
        print('B) Auto-select:', bb)
        results.append(bb[0] == {'Front': False, 'Back': True, 'Booklet': True, 'Tray': True, 'Medium': False} and bb[1] == 'true' and bb[2] == 'true')
        pg.uncheck('#dci-ocr [data-ocr-sel="2"]')
        pg.check('#dci-ocr [data-ocr-sel="0"]')
        pg.click('#dci-ocr [data-ocr=auto]')
        c = [pg.evaluate(TICKS), pg.evaluate(AUTO), pg.evaluate("localStorage.getItem('dci-ocr-auto')")]
        print('C) aus:', c)
        results.append(c[0] == {'Front': True, 'Back': False, 'Booklet': False, 'Tray': False, 'Medium': False} and c[1] == 'false' and c[2] is None)
        pg.click('#dci-ocr [data-ocr=close]')
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
        # the settings below the window: clicked there directly
        H.open_settings(pg)
        pg.locator('[data-el=settings] .dci-set-tab[data-topic=sources]').evaluate('b => b.click()')
        H.settle(pg, 150)
        pg.locator('[data-el=settings] [data-set=ocr-auto]').evaluate('x => x.click()')
        H.settle(pg, 200)
        d1 = [pg.evaluate(TICKS), pg.evaluate(AUTO)]
        # opened again ([3.34.18] the window stays in front of the dashboard: closed first, then from its menu)
        pg.click('#dci-ocr [data-ocr=close]')
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
        d2 = pg.evaluate(TICKS)
        print('D) Einstellung an:', d1, '| wieder geöffnet:', d2)
        want = {'Front': True, 'Back': True, 'Booklet': True, 'Tray': True, 'Medium': False}
        results.append(d1 == [want, 'true'] and d2 == want)
        print('Fehler:', errs)
        results.append(not errs)
        pg.close()
        # E) 30 booklet pages, loading ahead on
        held = []
        ctx2 = H.new_context(b)
        beta_on(ctx2)
        ctx2.add_init_script("localStorage.setItem('dci-ocr-preload', 'true');")
        H.COVER_ART = [(100 + i, ['Booklet'], f'p. {i + 1}', 1200, 1200) for i in range(30)]
        ctx2.route(re.compile(r'https://coverartarchive\.org/release/[^/]+/\d+\.jpg$'), lambda r: held.append(r))
        pg, errs = H.open_mb_edit(ctx2, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
        H.settle(pg, 800)
        loads = pg.evaluate("[...document.querySelectorAll('#dci-ocr .dci-ocr-card')].map(c => (c.querySelector('.dci-ocr-load:not([hidden]) .dci-ocr-loadtext') || {}).textContent || '')")
        print('E) Kacheln:', {x: loads.count(x) for x in set(loads)}, '| angefragt:', len(held), '| die letzten sechs:', loads[24:])
        results.append(loads[:2] == ['loading …'] * 2 and loads[2:24] == ['waiting to load'] * 22 and loads[24:] == [''] * 6 and len(held) == 2)
        print('Fehler:', errs)
        results.append(not errs)
        for r in held:
            try:
                r.abort()
            except Exception:
                pass
        ctx2.unroute_all(behavior='ignoreErrors')
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_ocrmore():
    """[3.34.16] Large collections a part at a time (collected item 131 (beside the frames, PDF pages)).
    A) 30 images, nothing ticked: 12 shown, only their previews asked for, "Load 12 more (18 not shown yet)"; "All shown (12)"
       beside "All images (30)".
    B) Load more: 24 shown (24 previews); "All shown (24)" ticks those 24 – "24 of 30 images"; Load more: 30, the button and
       "All shown" gone.
    C) Beside the frames: 12 small images and "Load 12 more"; clicked: 24.
    D) "Auto-select" on with 30 booklet pages: all ticked, so all shown.
    E) A PDF of 15 pages, each "Mastered by …" ([3.37.5] each time after "↺ Start over"): with Auto-select all ticked and shown; without, 12 of its pages shown, "Load 3
       more (3 not shown yet)"."""
    results = []
    thumbs = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        H.COVER_ART = [(200 + i, ['Booklet' if i % 3 else 'Back'], f'p. {i + 1}', 1200, 1200) for i in range(30)]
        ctx = H.new_context(b)
        beta_on(ctx, auto=False)
        ctx.on('request', lambda r: thumbs.append(r.url) if re.search(r'coverartarchive\.org/release/[^/]+/\d+-250\.jpg$', r.url) else None)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
        H.settle(pg, 500)
        ST = """(() => { const el = document.getElementById('dci-ocr'); const m = el.querySelector('[data-ocr=more]'); const lab = (sel) => { const x = el.querySelector(sel); return x ? x.closest('label').textContent.trim() : null; };
          return { cards: el.querySelectorAll('.dci-ocr-card').length, more: m ? m.textContent.trim() : null, all: lab('[data-ocr-all]'), shown: lab('[data-ocr-shown]'),
            foot: el.querySelector('.dci-ocr-foot .dci-sub').textContent.trim() }; })()"""
        a = [pg.evaluate(ST), len(set(thumbs))]
        print('A) geöffnet:', a)
        results.append(a[0] == {'cards': 12, 'more': 'Load 12 more (18 not shown yet)', 'all': 'All images (30)', 'shown': 'All shown (12)', 'foot': '0 of 30 images'} and a[1] == 12)
        pg.click('#dci-ocr [data-ocr=more]')
        H.settle(pg, 400)
        b1 = [pg.evaluate(ST), len(set(thumbs))]
        pg.check('#dci-ocr [data-ocr-shown]')
        b2 = pg.evaluate(ST)
        pg.click('#dci-ocr [data-ocr=more]')
        H.settle(pg, 300)
        b3 = pg.evaluate(ST)
        print('B) mehr:', b1, '| alle gezeigten:', b2, '| alle:', b3)
        results.append(b1[0]['cards'] == 24 and b1[0]['more'] == 'Load 6 more (6 not shown yet)' and b1[1] == 24 and b1[0]['shown'] == 'All shown (24)'
                       and b2['foot'] == '24 of 30 images' and b3['cards'] == 30 and b3['more'] is None and b3['shown'] is None)
        pg.click('#dci-ocr [data-ocr=frames]')
        pg.wait_for_selector('#dci-ocr .dci-ocr-thumb', timeout=10000)
        TH = "[document.querySelectorAll('#dci-ocr .dci-ocr-thumb').length, (document.querySelector('#dci-ocr [data-ocr=morethumbs]') || {}).textContent || null]"
        c1 = pg.evaluate(TH)
        pg.click('#dci-ocr [data-ocr=morethumbs]')
        c2 = pg.evaluate(TH)
        print('C) Rahmen-Leiste:', c1, '→', c2)
        results.append(c1 == [12, 'Load 12 more (12 not shown yet)'] and c2 == [24, None])
        pg.click('#dci-ocr [data-ocr=back]')
        pg.click('#dci-ocr [data-ocr=close]')
        # D) Auto-select with 30 booklet pages
        H.COVER_ART = [(300 + i, ['Booklet'], f'p. {i + 1}', 1200, 1200) for i in range(30)]
        pg.evaluate("localStorage.setItem('dci-ocr-auto', 'true')")
        print('Fehler:', errs)
        results.append(not errs)
        pg.close()
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
        d = pg.evaluate(ST)
        print('D) Auto-select:', d)
        results.append(d['cards'] == 30 and d['more'] is None and d['foot'] == '30 of 30 images')
        pg.evaluate("localStorage.removeItem('dci-ocr-auto')")
        pg.click('#dci-ocr [data-ocr=close]')
        # E) a PDF of 15 pages
        H.COVER_ART = []
        pdf = H.pdf_of([[(40, 380, 14, f'Page {i + 1}'), (40, 350, 12, 'Mastered by Bob Producer')] for i in range(15)])
        H.src_menu(pg, 'ocr-open')
        # [3.37.5] as it was left: started over (asked, accepted)
        pg.wait_for_selector('#dci-ocr [data-ocr=restart]', timeout=10000)
        pg.click('#dci-ocr [data-ocr=restart]')
        pg.wait_for_selector('#dci-ocr [data-ocr-files]', state='attached', timeout=10000)
        pg.set_input_files('#dci-ocr [data-ocr-files]', files=[{'name': 'long.pdf', 'mimeType': 'application/pdf', 'buffer': pdf}])
        H.wait_for(pg, "!document.querySelector('#dci-ocr [data-ocr-pdfstatus]') && document.querySelectorAll('#dci-ocr .dci-ocr-owncard').length >= 15", 40)
        e1 = pg.evaluate("[document.querySelectorAll('#dci-ocr .dci-ocr-owncard').length, document.querySelectorAll('#dci-ocr .dci-ocr-owncard input:checked').length]")
        # Auto-select off: its ticks go, the pages shown stay
        pg.click('#dci-ocr [data-ocr=auto]')
        pg.click('#dci-ocr [data-ocr=close]')
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr [data-ocr=restart]', timeout=10000)
        pg.click('#dci-ocr [data-ocr=restart]')
        pg.wait_for_selector('#dci-ocr [data-ocr-files]', state='attached', timeout=10000)
        pg.set_input_files('#dci-ocr [data-ocr-files]', files=[{'name': 'long.pdf', 'mimeType': 'application/pdf', 'buffer': pdf}])
        H.wait_for(pg, "!document.querySelector('#dci-ocr [data-ocr-pdfstatus]') && !!document.querySelector('#dci-ocr [data-ocr=more]')", 40)
        e2 = pg.evaluate("[document.querySelectorAll('#dci-ocr .dci-ocr-owncard').length, document.querySelector('#dci-ocr [data-ocr=more]').textContent.trim()]")
        print('E) PDF, Auto-select an (gezeigt, angehakt):', e1, '| aus:', e2)
        results.append(e1 == [15, 15] and e2 == [12, 'Load 3 more (3 not shown yet)'])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_ocrremember():
    """[3.34.17] The frames remembered for each release and image (collected item 133).
    A) Two frames on the Back, the Booklet turned right and read whole; the window closed: both stored for the release.
    B) Opened again ([3.37.5] as it was left – "↺ Start over": the frames stored stay): beside the frames "Back 2 frames",
       "Booklet the whole image" (before it is loaded); read: the Back's two
       frames as drawn, the Booklet whole and turned.
    C) The 1200 px copy chosen: the frames fit it (×0.8), the Booklet still turned.
    D) "Delete stored import …" forgets them; ([Z-BETAOFF] 3.115.0, review) ⚙ Settings → Sources → Reset keeps them (until 3.114
       the reset of "Beta" forgot all)."""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        H.COVER_ART = list(ART)
        ctx = H.new_context(b)
        beta_on(ctx)
        ctx.add_init_script('window.__ocrTexts = %s;' % json.dumps(TEXTS))
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
        pg.uncheck('#dci-ocr [data-ocr-sel="3"]')
        pg.click('#dci-ocr [data-ocr=frames]')
        pg.wait_for_selector('#dci-ocr [data-ocr-view]', timeout=10000)
        drag_img(pg, 150, 900, 1350, 1200)
        drag_img(pg, 150, 150, 750, 375)
        pg.click('#dci-ocr [data-ocr=next]')
        H.wait_for(pg, "(document.querySelector('#dci-ocr .dci-ocr-head .dci-sub') || {}).textContent.includes('Booklet') && !!document.querySelector('#dci-ocr [data-ocr-view]')", 15)
        pg.click('#dci-ocr [data-ocr=rotr]')
        pg.check('#dci-ocr [data-ocr-mode=whole]')
        pg.click('#dci-ocr [data-ocr=close]')
        STORE = "JSON.parse(localStorage.getItem('dci-ocr-frames') || 'null')"
        a = pg.evaluate(STORE)
        rel = a and a.get(H.REL)
        print('A) gespeichert:', rel and rel['imgs'])
        results.append(rel and rel['imgs'] == {'caa:12': {'f': [[0.1, 0.6, 0.8, 0.2], [0.1, 0.1, 0.4, 0.15]], 'turn': 0, 'mode': 'frames'},
                                                'caa:13': {'f': [], 'turn': 1, 'mode': 'whole'}})
        H.src_menu(pg, 'ocr-open')
        # [3.37.5] as it was left: "↺ Start over" (asked, accepted) – the frames stored stay
        pg.wait_for_selector('#dci-ocr [data-ocr=restart]', timeout=10000)
        pg.click('#dci-ocr [data-ocr=restart]')
        pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
        pg.uncheck('#dci-ocr [data-ocr-sel="3"]')
        pg.click('#dci-ocr [data-ocr=frames]')
        pg.wait_for_selector('#dci-ocr .dci-ocr-thumb', timeout=10000)
        b1 = pg.evaluate("[...document.querySelectorAll('#dci-ocr .dci-ocr-thumb')].map(t => t.querySelector('strong').textContent + ' ' + t.querySelector('span').textContent)")
        pg.wait_for_selector('#dci-ocr [data-ocr-view]', timeout=10000)
        pg.click('#dci-ocr [data-ocr=run]')
        pg.wait_for_selector('#dci-ocr [data-ocr-text]', timeout=20000)
        b2 = pg.evaluate('window.__ocr.calls')
        print('B) wieder geöffnet:', b1, '| gelesen:', b2)
        results.append(b1 == ['Back 2 frames', 'Booklet the whole image'] and b2 == [[1200, 300], [600, 225], [1634, 1246]])
        pg.click('#dci-ocr [data-ocr=back]')
        pg.check('#dci-ocr [data-ocr-size="1200"]')
        pg.click('#dci-ocr [data-ocr=frames]')
        pg.wait_for_selector('#dci-ocr [data-ocr-view]', timeout=10000)
        H.settle(pg, 200)
        pg.click('#dci-ocr [data-ocr=run]')
        H.wait_for(pg, "window.__ocr.calls.length >= 6", 20)
        c = pg.evaluate('window.__ocr.calls.slice(3)')
        print('C) 1200 px:', c)
        results.append(c == [[960, 240], [480, 180], [1200, 915]])
        pg.click('#dci-ocr [data-ocr=close]')
        H.src_menu(pg, 'forget-open')
        pg.click('[data-act=forget-do]')
        H.settle(pg, 1500)
        d1 = pg.evaluate(STORE)
        pg.evaluate("localStorage.setItem('dci-ocr-frames', JSON.stringify({ 'x': { t: 1, imgs: { 'caa:1': { f: [], turn: 1, mode: 'frames' } } } }))")
        H.open_settings(pg, 'sources')
        pg.click('[data-el=settings] [data-act=settings-reset][data-topic=sources]')
        H.settle(pg, 300)
        d2 = pg.evaluate(STORE)
        print('D) vergessen:', d1, '| Quellen zurückgesetzt:', d2)
        results.append(d1 is None and d2 == {'x': {'t': 1, 'imgs': {'caa:1': {'f': [], 'turn': 1, 'mode': 'frames'}}}})
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_ocrzoom():
    """[3.34.11] Each part read beside its text, with zoom (collected item 130).
    A) The Back with two frames, the Booklet whole: in "check the text" (the window wide: 3.34.14, the same in every step) the Back has two parts ("Frame 1",
       "Frame 2"), each its part of the image (fitted, the image there) beside its own text; the Booklet one part.
    B) + zooms in (×1.5), − back, Ctrl + wheel and a double click zoom in at the mouse, ⤢ fits again.
    C) A part's text changed: imported with the others in their order."""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        H.COVER_ART = list(ART)
        ctx = H.new_context(b)
        beta_on(ctx)
        texts = [{'text': 'Music by Ann Lee\n', 'words': []}, {'text': 'Drums – Drum Guy\n', 'words': []}, {'text': 'Mastered by Bob Producer\n', 'words': []}]
        ctx.add_init_script('window.__ocrTexts = %s;' % json.dumps(texts))
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
        pg.uncheck('#dci-ocr [data-ocr-sel="3"]')
        pg.click('#dci-ocr [data-ocr=frames]')
        pg.wait_for_selector('#dci-ocr [data-ocr-view]', timeout=10000)

        drag_img(pg, 150, 150, 1350, 450)
        drag_img(pg, 150, 900, 750, 1200)
        pg.click('#dci-ocr [data-ocr=run]')
        pg.wait_for_selector('#dci-ocr [data-ocr-zoom]', timeout=20000)
        H.settle(pg, 300)
        A = """(() => { const el = document.getElementById('dci-ocr'); const parts = [...el.querySelectorAll('[data-ocr-part]')];
          return { width: Math.round(el.getBoundingClientRect().width),
            parts: parts.map(p => { const c = p.querySelector('canvas'); const t = p.querySelector('textarea'); const g = c.getContext('2d');
              const d = g.getImageData(Math.round(c.width / 2), Math.round(c.height / 2), 1, 1).data; const cr = c.getBoundingClientRect(), tr = t.getBoundingClientRect();
              return [p.dataset.ocrPart, (p.querySelector('.dci-ocr-parttext strong') || {}).textContent || '', t.value, [d[0], d[1], d[2]], Math.round(cr.right) <= Math.round(tr.left), Number(c.dataset.k).toFixed(3)]; }) }; })()"""
        a = pg.evaluate(A)
        print('A) Breite:', a['width'], '| Teile:', a['parts'])
        results.append(a['width'] > 1100 and [x[:3] for x in a['parts']] == [['0:0', 'Frame 1', 'Music by Ann Lee'], ['0:1', 'Frame 2', 'Drums – Drum Guy'], ['1:0', '', 'Mastered by Bob Producer']]
                       and all(x[3] == [240, 236, 228] and x[4] for x in a['parts']))
        K = "Number(document.querySelector('#dci-ocr [data-ocr-zoom=\"1:0\"]').dataset.k)"
        k0 = pg.evaluate(K)
        pg.click('#dci-ocr [data-ocr-z=in][data-ocr-zfor="1:0"]')
        k1 = pg.evaluate(K)
        pg.click('#dci-ocr [data-ocr-z=out][data-ocr-zfor="1:0"]')
        k2 = pg.evaluate(K)
        c = pg.locator('#dci-ocr [data-ocr-zoom="1:0"]')
        bb = c.bounding_box()
        pg.mouse.move(bb['x'] + bb['width'] / 3, bb['y'] + bb['height'] / 3)
        pg.keyboard.down('Control')
        pg.mouse.wheel(0, -100)
        pg.keyboard.up('Control')
        H.settle(pg, 150)
        k3 = pg.evaluate(K)
        c.dblclick(position={'x': bb['width'] / 2, 'y': bb['height'] / 2})
        k4 = pg.evaluate(K)
        pg.mouse.move(bb['x'] + bb['width'] / 2, bb['y'] + bb['height'] / 2)
        pg.mouse.down()
        pg.mouse.move(bb['x'] + bb['width'] / 2 + 60, bb['y'] + bb['height'] / 2 + 40, steps=4)
        pg.mouse.up()
        pg.click('#dci-ocr [data-ocr-z=fit][data-ocr-zfor="1:0"]')
        k5 = pg.evaluate(K)
        print('B) Zoom: Einpassen', round(k0, 3), '| +', round(k1, 3), '| −', round(k2, 3), '| Strg+Rad', round(k3, 3), '| Doppelklick', round(k4, 3), '| ⤢', round(k5, 3))
        results.append(abs(k1 - k0 * 1.5) < 1e-6 and abs(k2 - k0) < 1e-6 and abs(k3 - k0 * 1.25) < 1e-6 and abs(k4 - k0 * 2.5) < 1e-6 and abs(k5 - k0) < 1e-6)
        pg.fill('#dci-ocr [data-ocr-text="0:1"]', 'Drums – Drum Guy\nBass – Bass Man')
        pg.click('#dci-ocr [data-ocr=import]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.settle(pg, 800)
        c1 = pg.evaluate("[...document.querySelectorAll('section.dci-group .dci-gname strong')].map(x => x.textContent.trim())")
        print('C) Einträge:', c1)
        results.append(all(n in c1 for n in ('Ann Lee', 'Drum Guy', 'Bass Man', 'Bob Producer')))
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_ocrlocate():
    """[3.34.12] Where a line or a word is in the image (collected item 130b).
    A) The Back with a frame (on its canvas at 150, 150; read as it is), the Tray whole (500 px: read ×3). "Bob", read
       uncertainly twice, clicked: its first place selected in the text, marked in the image and zoomed in on; clicked again:
       its second place.
    B) The caret in the Back's text: Ctrl + Home – the first line marked where Tesseract read it and ([3.34.15])
       zoomed in on, ↓ – the second, zoomed in on as a whole; ⤢: fitted, the mark still drawn there; a letter taken away: still the line; the line replaced by
       other words: no mark.
    C) A click into the Tray's text: its line marked, its place read ×3 brought back to the canvas; the dash corrected in the
       text ("Drums – Drum Guy") and the line still found.
    D) A PDF page read from its own text: the caret in its third line marks that line's place on the page drawn."""
    results = []
    ZQ = """((key) => { const c = document.querySelector(`#dci-ocr [data-ocr-zoom="${key}"]`); const ta = document.querySelector(`#dci-ocr [data-ocr-text="${key}"]`);
      const n = (x) => (x || '').split(',').map(Number);
      const out = { mark: c.dataset.mark ? n(c.dataset.mark) : null, kind: c.dataset.markKind || '', k: Number(c.dataset.k), view: n(c.dataset.view), box: n(c.dataset.box),
        sel: [ta.selectionStart, ta.selectionEnd], active: document.activeElement === ta };
      if (out.mark) { const [mx, my, mw, mh] = out.mark; const [vx, vy] = out.view; const dpr = c.width / c.clientWidth;
        const px = c.getContext('2d').getImageData(Math.round((mx + mw / 2 - vx) * out.k * dpr), Math.round((my + mh / 2 - vy) * out.k * dpr), 1, 1).data;
        out.px = [px[0], px[1], px[2]]; }
      return out; })"""
    inside = lambda z: z['mark'] and z['view'] and z['mark'][0] >= z['view'][0] - 1 and z['mark'][1] >= z['view'][1] - 1 and z['mark'][0] + z['mark'][2] <= z['view'][0] + z['view'][2] + 1 and z['mark'][1] + z['mark'][3] <= z['view'][1] + z['view'][3] + 1
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        H.COVER_ART = list(ART)
        ctx = H.new_context(b)
        beta_on(ctx)
        texts = [{'text': 'Music by Bob Lee\nMastered by Bob Producer\n',
                  'lines': [{'text': 'Music by Bob Lee\n', 'bbox': {'x0': 20, 'y0': 30, 'x1': 600, 'y1': 80}},
                            {'text': 'Mastered by Bob Producer\n', 'bbox': {'x0': 20, 'y0': 150, 'x1': 900, 'y1': 200}}],
                  'words': [{'text': 'Music', 'confidence': 95, 'bbox': {'x0': 20, 'y0': 30, 'x1': 200, 'y1': 80}},
                            {'text': 'Bob', 'confidence': 40, 'bbox': {'x0': 300, 'y0': 30, 'x1': 380, 'y1': 80}},
                            {'text': 'Bob', 'confidence': 45, 'bbox': {'x0': 400, 'y0': 150, 'x1': 480, 'y1': 200}}]},
                 {'text': 'Drums - Drum Guy\n', 'lines': [{'text': 'Drums - Drum Guy\n', 'bbox': {'x0': 300, 'y0': 600, 'x1': 900, 'y1': 690}}], 'words': []}]
        ctx.add_init_script('window.__ocrTexts = %s;' % json.dumps(texts))
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
        pg.uncheck('#dci-ocr [data-ocr-sel="2"]')
        pg.click('#dci-ocr [data-ocr=frames]')
        pg.wait_for_selector('#dci-ocr [data-ocr-view]', timeout=10000)
        drag_img(pg, 150, 150, 1350, 450)
        pg.click('#dci-ocr [data-ocr=run]')
        pg.wait_for_selector('#dci-ocr [data-ocr-zoom="1:0"]', timeout=20000)
        H.settle(pg, 300)
        z0 = pg.evaluate(ZQ, '0:0')
        pg.click('#dci-ocr [data-ocr-word="Bob"][data-ocr-in="0:0"]')
        z1 = pg.evaluate(ZQ, '0:0')
        pg.click('#dci-ocr [data-ocr-word="Bob"][data-ocr-in="0:0"]')
        z2 = pg.evaluate(ZQ, '0:0')
        print('A) Teil', z0['box'], 'Einpassen', round(z0['k'], 3), '| Bob 1:', z1['sel'], z1['kind'], z1['mark'], round(z1['k'], 3), inside(z1), z1['px'],
              '| Bob 2:', z2['sel'], z2['mark'], inside(z2))
        results.append(z0['box'] == [150, 150, 1200, 300] and z0['mark'] is None
                       and z1['active'] and z1['sel'] == [9, 12] and z1['kind'] == 'word' and z1['mark'] == [450, 180, 80, 50] and z1['k'] > z0['k'] * 1.5 and inside(z1)
                       and z1['px'] != [240, 236, 228] and z2['sel'] == [29, 32] and z2['mark'] == [550, 300, 80, 50] and inside(z2))
        ta = '#dci-ocr [data-ocr-text="0:0"]'
        pg.focus(ta)
        pg.keyboard.press('Control+Home')
        b1 = pg.evaluate(ZQ, '0:0')
        pg.keyboard.press('ArrowDown')
        b2 = pg.evaluate(ZQ, '0:0')
        pg.click('#dci-ocr [data-ocr-z=fit][data-ocr-zfor="0:0"]')
        b3 = pg.evaluate(ZQ, '0:0')
        pg.focus(ta)
        pg.keyboard.press('Control+End')
        pg.keyboard.press('Backspace')
        b4 = pg.evaluate(ZQ, '0:0')
        pg.keyboard.press('Shift+Home')
        pg.keyboard.type('Liner notes by somebody else')
        b5 = pg.evaluate(ZQ, '0:0')
        print('B) Zeile 1:', b1['kind'], b1['mark'], inside(b1), '| Zeile 2:', b2['mark'], b2['view'], inside(b2), round(b2['k'], 3), '| ⤢:', round(b3['k'], 3), b3['mark'], b3['px'],
              '| ohne r:', b4['mark'], '| andere Wörter:', b5['mark'])
        results.append(b1['kind'] == 'line' and b1['mark'] == [170, 180, 580, 50] and inside(b1) and b1['k'] > z0['k'] and b2['mark'] == [170, 300, 880, 50] and inside(b2) and b2['k'] > z0['k']
                       and abs(b3['k'] - z0['k']) < 1e-6 and b3['mark'] == [170, 300, 880, 50] and b3['px'] != [240, 236, 228]
                       and b4['mark'] == [170, 300, 880, 50] and b5['mark'] is None)
        pg.click('#dci-ocr [data-ocr-text="1:0"]', position={'x': 12, 'y': 8})
        c1 = pg.evaluate(ZQ, '1:0')
        tv = pg.input_value('#dci-ocr [data-ocr-text="1:0"]')
        print('C) Tray:', repr(tv), c1['kind'], c1['mark'], c1['box'])
        results.append(tv == 'Drums – Drum Guy' and c1['kind'] == 'line' and c1['mark'] == [100, 200, 200, 30] and c1['box'] == [0, 0, 500, 500])
        print('Fehler:', errs)
        results.append(not errs)
        pg.close()
        # D) a PDF page with its own text
        pdf = H.pdf_of([[(40, 380, 14, 'Booklet'), (40, 350, 12, 'Credits'), (60, 330, 12, 'Marc D. Rusch - double bass')]])
        H.COVER_ART = []
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr [data-ocr-files]', state='attached', timeout=10000)
        pg.set_input_files('#dci-ocr [data-ocr-files]', files=[{'name': 'credits.pdf', 'mimeType': 'application/pdf', 'buffer': pdf}])
        H.wait_for(pg, "document.querySelectorAll('#dci-ocr .dci-ocr-owncard').length === 1 && !document.querySelector('#dci-ocr [data-ocr-pdfstatus]')", 30)
        pg.click('#dci-ocr [data-ocr=frames]')
        pg.wait_for_selector('#dci-ocr [data-ocr-view]', timeout=20000)
        pg.click('#dci-ocr [data-ocr=run]')
        pg.wait_for_selector('#dci-ocr [data-ocr-zoom="0:0"]', timeout=20000)
        H.settle(pg, 300)
        pg.focus('#dci-ocr [data-ocr-text="0:0"]')
        pg.keyboard.press('Control+End')
        d1 = pg.evaluate(ZQ, '0:0')
        tv = pg.input_value('#dci-ocr [data-ocr-text="0:0"]')
        k = d1['box'][2] / 420
        m = d1['mark'] or [0, 0, 0, 0]
        print('D) PDF:', repr(tv), '| Seite', d1['box'], 'Maßstab', round(k, 3), '| Zeile 3:', d1['kind'], m, '| erwartet x', round(60 * k), 'Grundlinie', round(90 * k))
        results.append(tv == 'Booklet\nCredits\nMarc D. Rusch – double bass' and d1['kind'] == 'line' and abs(m[0] - 60 * k) < 2 * k and m[1] < 90 * k < m[1] + m[3]
                       and 10 * k < m[3] < 16 * k and m[2] > 100 * k)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_ocrorigin():
    """[3.34.22] Rows from the text read keep their image and the place of their line (collected item 130c).
    A) Back and Tray read whole ("Mixed by Bob Lee", "Mastered by Bob Producer" on the Back, "Drums - Drum Guy" on the Tray,
       each line with its place) and imported: the rows say "From the cover art · Back" (Bob Lee, Bob Producer) and "… · Tray"
       (Drum Guy), each with ⓘ.
    B) ⓘ at Bob Lee: the crop of its line – a JPEG in memory (data: address), not larger than 640 × 160, with "Back: Mixed by
       Bob Lee" below it; ⓘ again hides it.
    C) A line changed so much that its place is not found ("Drums - Drum Guy" → "Bass – Ann Other" before the import): "From
       the cover art · Tray" without ⓘ.
    D) Another text pasted afterwards: its rows say nothing of the cover art."""
    results = []
    ROWS = """(() => [...document.querySelectorAll('tr.dci-row')].map(tr => { const g = tr.closest('section.dci-group'); const f = tr.querySelector('.dci-coverfrom');
      return [g ? g.querySelector('.dci-gname strong').textContent.trim() : '', tr.querySelector('.dci-drole').dataset.raw.trim(), f ? [...f.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join('').replace(/\\s+/g, ' ').trim() : '',
        !!(f && f.querySelector('[data-act=cover-crop]')), tr.dataset.row]; }))()"""
    texts = [{'text': 'Mixed by Bob Lee\nMastered by Bob Producer\n',
              'lines': [{'text': 'Mixed by Bob Lee\n', 'bbox': {'x0': 20, 'y0': 30, 'x1': 600, 'y1': 80}},
                        {'text': 'Mastered by Bob Producer\n', 'bbox': {'x0': 20, 'y0': 150, 'x1': 900, 'y1': 200}}], 'words': []},
             {'text': 'Drums - Drum Guy\n', 'lines': [{'text': 'Drums - Drum Guy\n', 'bbox': {'x0': 300, 'y0': 600, 'x1': 900, 'y1': 690}}], 'words': []}]
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        H.COVER_ART = list(ART)
        for change in (False, True):
            ctx = H.new_context(b)
            beta_on(ctx)
            ctx.add_init_script('window.__ocrTexts = %s;' % json.dumps(texts))
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.src_menu(pg, 'ocr-open')
            pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
            pg.uncheck('#dci-ocr [data-ocr-sel="2"]')
            pg.uncheck('#dci-ocr [data-ocr-framefirst]')
            pg.click('#dci-ocr [data-ocr=run]')
            pg.wait_for_selector('#dci-ocr [data-ocr-text="1:0"]', timeout=20000)
            H.settle(pg, 300)
            if change:
                pg.fill('#dci-ocr [data-ocr-text="1:0"]', 'Bass – Ann Other')
            pg.click('#dci-ocr [data-ocr=import]')
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
            H.settle(pg, 1000)
            rows = pg.evaluate(ROWS)
            for r in rows:
                print('   ', r)
            by = {r[0]: r for r in rows}
            if not change:
                ok_a = by.get('Bob Lee', [''] * 5)[2:4] == ['From the cover art · Back', True] and by.get('Bob Producer', [''] * 5)[2:4] == ['From the cover art · Back', True] \
                    and by.get('Drum Guy', [''] * 5)[2:4] == ['From the cover art · Tray', True]
                print('A) Herkunft:', ok_a)
                results.append(ok_a)
                sec = f'tr.dci-row[data-row="{by["Bob Lee"][4]}"]' if 'Bob Lee' in by else 'tr.none'
                pg.locator(f'{sec} [data-act=cover-crop]').first.evaluate('b => b.click()')
                H.settle(pg, 400)
                crop = pg.evaluate("""(sel) => { const f = document.querySelector(sel + ' .dci-coverfrom'); const im = f && f.querySelector('.dci-coverfrom-crops img');
                  return im ? [im.src.slice(0, 23), im.naturalWidth, im.naturalHeight, f.querySelector('figcaption').textContent, f.querySelector('[data-act=cover-crop]').getAttribute('aria-expanded')] : null; }""", sec)
                pg.locator(f'{sec} [data-act=cover-crop]').first.evaluate('b => b.click()')
                H.settle(pg, 300)
                gone = pg.evaluate("(sel) => !document.querySelector(sel + ' .dci-coverfrom-crops')", sec)
                print('B) Ausschnitt:', crop, '| wieder zu:', gone)
                results.append(bool(crop) and crop[0] == 'data:image/jpeg;base64,' and 0 < crop[1] <= 640 and 0 < crop[2] <= 160
                               and crop[3] == 'Back: Mixed by Bob Lee' and crop[4] == 'true' and gone)
                # D) another text
                H.src_menu(pg, 'text-open')
                pg.fill('[data-f=text-src]', 'Mixed by Bob Lee')
                pg.click('[data-act=text-load]')
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 3", 90)
                H.settle(pg, 1000)
                rows2 = pg.evaluate(ROWS)
                print('D) anderer Text:', rows2)
                results.append(bool(rows2) and all(r[2] == '' for r in rows2))
            else:
                ann = by.get('Ann Other', [''] * 5)
                print('C) geändert:', ann)
                results.append(ann[2:4] == ['From the cover art · Tray', False] and by.get('Bob Lee', [''] * 5)[3] is True)
            print('Fehler:', errs)
            results.append(not errs)
            pg.close()
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_ocrlinepeek():
    """[3.37.4] The lines not recognized and left out, from the cover art: each in the image while the mouse rests on it
    (collected item 154).
    A) The Back read whole ("Mixed by Bob Lee", a line not recognized, "Thanks to all our friends") and imported: both lists
       mark their line (data-line-peek, focusable) and say "hover over one to see it in the image".
    B) The mouse on the line not recognized: after a moment the cut-out of its line below it – a JPEG, "Back: …", with about a
       line around it (higher than the crop of ⓘ: 50 px of text → more than 120 px); the mouse away: gone.
    C) The line left out reached with the keyboard (focus): its cut-out at once; the focus away: gone.
    D) Another text pasted afterwards: its lines have no cut-out."""
    results = []
    TEXT = 'Mixed by Bob Lee\nQqzx Vrrt Plmnk\nThanks to all our friends\n'
    texts = [{'text': TEXT,
              'lines': [{'text': 'Mixed by Bob Lee\n', 'bbox': {'x0': 20, 'y0': 30, 'x1': 600, 'y1': 80}},
                        {'text': 'Qqzx Vrrt Plmnk\n', 'bbox': {'x0': 40, 'y0': 400, 'x1': 700, 'y1': 450}},
                        {'text': 'Thanks to all our friends\n', 'bbox': {'x0': 40, 'y0': 900, 'x1': 1100, 'y1': 950}}], 'words': []}]
    LISTS = """(() => ['.dci-unrec', '.dci-ignored'].map(sel => { const d = document.querySelector(sel); if (!d) return null;
      return { lines: [...d.querySelectorAll('li:not(.dci-ign-group)')].map(li => [li.textContent.replace(/\\s+/g, ' ').trim(), li.dataset.linePeek || '', li.tabIndex]),
        hint: !!d.querySelector('.dci-linepeek-hint') }; }))()"""
    PEEK = """(() => { const el = document.getElementById('dci-line-peek'); if (!el || el.hidden) return null; const im = el.querySelector('img');
      return { n: el.querySelectorAll('figure').length, src: im.src.slice(0, 23), w: im.naturalWidth, h: im.naturalHeight, cap: el.querySelector('figcaption').textContent,
        top: el.getBoundingClientRect().top }; })()"""
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        H.COVER_ART = list(ART)
        ctx = H.new_context(b)
        beta_on(ctx)
        ctx.add_init_script('window.__ocrTexts = %s;' % json.dumps(texts))
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
        for k in ('2', '3'):
            if pg.locator(f'#dci-ocr [data-ocr-sel="{k}"]').count():
                pg.uncheck(f'#dci-ocr [data-ocr-sel="{k}"]')
        pg.uncheck('#dci-ocr [data-ocr-framefirst]')
        pg.click('#dci-ocr [data-ocr=run]')
        pg.wait_for_selector('#dci-ocr [data-ocr-text="0:0"]', timeout=20000)
        H.settle(pg, 300)
        pg.click('#dci-ocr [data-ocr=import]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.settle(pg, 1000)
        pg.evaluate("document.querySelectorAll('.dci-unrec, .dci-ignored').forEach(d => { d.open = true; })")
        H.settle(pg, 200)
        lists = pg.evaluate(LISTS)
        print('A)', lists)
        un, ig = lists[0] or {'lines': [], 'hint': False}, lists[1] or {'lines': [], 'hint': False}
        ok_a = [x[1] for x in un['lines']] == ['Qqzx Vrrt Plmnk'] and un['lines'][0][2] == 0 and un['hint'] \
            and [x[1] for x in ig['lines']] == ['Thanks to all our friends'] and ig['hint']
        # B) the mouse
        li = pg.locator('.dci-unrec li[data-line-peek]').first
        before = pg.evaluate(PEEK)
        li.hover()
        H.settle(pg, 700)
        peek = pg.evaluate(PEEK)
        lib = li.bounding_box()
        pg.mouse.move(5, 5)
        H.settle(pg, 300)
        gone = pg.evaluate(PEEK)
        print('B) vorher:', before, '| Zeile:', peek, '| unter der Zeile:', lib and peek and peek['top'] >= lib['y'] + lib['height'] - 1, '| weg:', gone)
        ok_b = before is None and bool(peek) and peek['n'] == 1 and peek['src'] == 'data:image/jpeg;base64,' and peek['cap'] == 'Back: Qqzx Vrrt Plmnk' \
            and 0 < peek['w'] <= 720 and 120 < peek['h'] <= 280 and peek['top'] >= lib['y'] + lib['height'] - 1 and gone is None
        # C) the keyboard
        pg.locator('.dci-ignored li[data-line-peek]').first.focus()
        H.settle(pg, 200)
        peek2 = pg.evaluate(PEEK)
        pg.evaluate("document.activeElement.blur()")
        H.settle(pg, 200)
        gone2 = pg.evaluate(PEEK)
        print('C) Fokus:', peek2, '| weg:', gone2)
        ok_c = bool(peek2) and peek2['cap'] == 'Back: Thanks to all our friends' and gone2 is None
        # D) another text
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', TEXT)
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 3", 90)
        H.settle(pg, 1000)
        lists2 = pg.evaluate(LISTS)
        print('D)', lists2)
        ok_d = bool(lists2[0]) and all(x[1] == '' for x in lists2[0]['lines']) and not lists2[0]['hint'] and bool(lists2[1]) and all(x[1] == '' for x in lists2[1]['lines'])
        print('A)', ok_a, '| B)', ok_b, '| C)', ok_c, '| D)', ok_d)
        results += [ok_a, ok_b, ok_c, ok_d]
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_ocrkeep():
    """[3.37.5] The window "Text from cover art" kept (collected item 155).
    A) The Back and an own file "credits.png" read (whole), the Back's text changed ("Mixed by Bob Leeds"), imported: the window
       goes; opened again: the texts as left (nothing read again), both images drawn beside them; the log says so.
    B) The page loaded again (⚙ Cache "Remember …" on, the tests' default): opened – the texts as left, the Back loaded anew and
       drawn, "An own file was used: credits.png – add it again …"; credits.png added again there: the note goes, the texts stay,
       its image is drawn; "Back": its card ticked, with its preview; "To the texts read →" goes back to them.
    B2) (after a review) The release's images at 1200 px: back at the texts, the Back's part fits the smaller image.
    B3) (after a review) The list of the release fails after a reload (HTTP 500), the window closed: what is stored stays – loaded
        again, the texts are back.
    C) "↺ Start over" (asked, accepted): the images of the release as at first (Auto-select), no own card, nothing stored.
    D) Remembering off: read, the page loaded again, opened – as at first (kept only until the reload), nothing stored."""
    results = []
    texts = [{'text': 'Mixed by Bob Lee\n', 'lines': [{'text': 'Mixed by Bob Lee\n', 'bbox': {'x0': 20, 'y0': 30, 'x1': 600, 'y1': 80}}], 'words': []},
             {'text': 'Saxophone - Ann Blow\n', 'lines': [{'text': 'Saxophone - Ann Blow\n', 'bbox': {'x0': 40, 'y0': 100, 'x1': 700, 'y1': 150}}], 'words': []}]
    FILE = [{'name': 'credits.png', 'mimeType': 'image/png', 'buffer': H.png_of(900, 700)}]
    TEXTS = "[...document.querySelectorAll('#dci-ocr [data-ocr-text]')].map(t => t.value)"
    DRAWN = "[...document.querySelectorAll('#dci-ocr [data-ocr-zoom]')].map(c => !!c.dataset.box)"
    NOTE = "(document.querySelector('#dci-ocr [data-ocr-missing]') || {}).textContent"
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.replace(/\\s+/g, ' ').trim()).filter(t => /Text from cover art: (opened again|as left|started over)/.test(t))"
    TICKS = "Object.fromEntries([...document.querySelectorAll('#dci-ocr .dci-ocr-card')].map(c => [c.querySelector('.dci-ocr-type > span:last-child').textContent.trim(), c.querySelector('input').checked]))"
    STORED = f"localStorage.getItem('dci-ocr:{H.REL}')"

    def reload(pg):
        pg.reload(); pg.add_script_tag(content=H.MAIN)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 500)

    def read(pg, own=True):
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
        for k in ('2', '3'):
            pg.uncheck(f'#dci-ocr [data-ocr-sel="{k}"]')
        if own:
            pg.set_input_files('#dci-ocr [data-ocr-files]', files=FILE)
            pg.wait_for_selector('#dci-ocr .dci-ocr-owncard', timeout=10000)
        pg.uncheck('#dci-ocr [data-ocr-framefirst]')
        pg.click('#dci-ocr [data-ocr=run]')
        pg.wait_for_selector(f'#dci-ocr [data-ocr-text="{1 if own else 0}:0"]', timeout=20000)
        H.settle(pg, 300)

    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        H.COVER_ART = list(ART)
        ctx = H.new_context(b)
        beta_on(ctx)
        ctx.add_init_script('window.__ocrTexts = %s;' % json.dumps(texts))
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        read(pg)
        pg.fill('#dci-ocr [data-ocr-text="0:0"]', 'Mixed by Bob Leeds')
        pg.click('#dci-ocr [data-ocr=import]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        gone = pg.evaluate("!document.getElementById('dci-ocr')")
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr [data-ocr-text]', timeout=10000)
        H.settle(pg, 300)
        a = [gone, pg.evaluate(TEXTS), pg.evaluate('window.__ocr.calls.length'), pg.evaluate(DRAWN), pg.evaluate(LOGS)]
        print('A) weg:', a[0], '| Texte:', a[1], '| gelesen:', a[2], '| gezeichnet:', a[3], '| Protokoll:', a[4])
        want = ['Mixed by Bob Leeds', 'Saxophone – Ann Blow']
        results.append(a[0] and a[1] == want and a[2] == 2 and a[3] == [True, True] and any('opened again as it was left' in t for t in a[4]))
        # B) the page loaded again
        pg.click('#dci-ocr [data-ocr=close]')
        reload(pg)
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr [data-ocr-text]', timeout=10000)
        H.wait_for(pg, "(() => { const c = document.querySelector('#dci-ocr [data-ocr-zoom=\"0:0\"]'); return !!(c && c.dataset.box); })()", 20)
        b1 = [pg.evaluate(TEXTS), pg.evaluate(DRAWN), pg.evaluate(NOTE), pg.evaluate(LOGS), pg.evaluate('window.__ocr ? window.__ocr.calls.length : 0')]
        print('B) Texte:', b1[0], '| gezeichnet:', b1[1], '| Hinweis:', b1[2], '| Protokoll:', b1[3], '| gelesen:', b1[4])
        pg.set_input_files('#dci-ocr [data-ocr-missing] [data-ocr-files]', files=FILE)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-ocr [data-ocr-zoom]')].every(c => !!c.dataset.box)", 20)
        b2 = [pg.evaluate(NOTE), pg.evaluate(TEXTS), pg.evaluate(DRAWN)]
        pg.click('#dci-ocr [data-ocr=back]')
        pg.wait_for_selector('#dci-ocr .dci-ocr-owncard', timeout=10000)
        b3 = pg.evaluate("[...document.querySelectorAll('#dci-ocr .dci-ocr-owncard')].map(c => [c.querySelector('.dci-ocr-type > span:last-child').textContent.trim(), c.querySelector('input').checked, !!c.querySelector('img:not(.dci-sbi img)'), c.classList.contains('dci-ocr-gone')])")
        pg.click('#dci-ocr [data-ocr=toresult]')
        pg.wait_for_selector('#dci-ocr [data-ocr-text]', timeout=10000)
        b4 = pg.evaluate(TEXTS)
        print('   wieder hinzugefügt:', b2, '| Karte:', b3, '| zurück zu den Texten:', b4)
        results.append(b1[0] == want and b1[1] == [True, False] and (b1[2] or '').startswith('An own file was used: credits.png – add it again')
                       and any('as left for this release – 2 images chosen, 2 texts read' in t for t in b1[3]) and b1[4] == 0
                       and b2[0] is None and b2[1] == want and b2[2] == [True, True] and b3 == [['credits.png', True, True, False]] and b4 == want)
        # B2) another size: the places of the texts fit it
        BOX = "(document.querySelector('#dci-ocr [data-ocr-zoom=\"0:0\"]') || { dataset: {} }).dataset.box || ''"
        box0 = pg.evaluate(BOX)
        pg.click('#dci-ocr [data-ocr=back]')
        pg.check('#dci-ocr [data-ocr-size="1200"]')
        pg.click('#dci-ocr [data-ocr=toresult]')
        H.wait_for(pg, "(%s) && (%s) !== '%s'" % (BOX, BOX, box0), 20)
        box1 = pg.evaluate(BOX)
        print('B2) Stelle:', box0, '→', box1)
        results.append(box0 == '0,0,1500,1500' and box1 == '0,0,1200,1200')
        # B3) the list of the release fails after a reload
        pg.click('#dci-ocr [data-ocr=close]')
        fail = re.compile(r'https://coverartarchive\.org/release/[0-9a-f-]{36}/?$')
        ctx.route(fail, lambda r: r.fulfill(status=500, body='Server Error', headers={'Access-Control-Allow-Origin': '*'}))
        reload(pg)
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr .dci-ocr-err', timeout=10000)
        pg.click('#dci-ocr [data-ocr=close]')
        ctx.unroute(fail)
        reload(pg)
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr [data-ocr-text]', timeout=10000)
        b5 = pg.evaluate(TEXTS)
        print('B3) Liste fehlgeschlagen, danach:', b5)
        results.append(b5 == want)
        # C) started over
        pg.click('#dci-ocr [data-ocr=restart]')
        pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
        c = [pg.evaluate(TICKS), pg.evaluate("document.querySelectorAll('#dci-ocr .dci-ocr-owncard').length"), pg.evaluate(STORED), pg.evaluate(LOGS)]
        print('C) neu:', c)
        results.append(c[0] == {'Front': False, 'Back': True, 'Booklet': True, 'Tray': True, 'Medium': False} and c[1] == 0 and c[2] is None
                       and any('started over' in t for t in c[3]))
        # D) remembering off
        pg.click('#dci-ocr [data-ocr=close]')
        pg.evaluate("localStorage.setItem('dci-remember-on', 'false')")
        reload(pg)
        # (what C's window stored when its page was left goes too)
        pg.evaluate(f"localStorage.removeItem('dci-ocr:{H.REL}')")
        read(pg, own=False)
        pg.click('#dci-ocr [data-ocr=close]')
        d0 = pg.evaluate(STORED)
        reload(pg)
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
        d = [d0, pg.evaluate(TICKS), pg.evaluate("document.querySelectorAll('#dci-ocr [data-ocr-text]').length")]
        print('D) ohne Merken:', d)
        results.append(d[0] is None and d[1] == {'Front': False, 'Back': True, 'Booklet': True, 'Tray': True, 'Medium': False} and d[2] == 0)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_ocrnonsense():
    """[3.37.6] "Remove nonsensical words and signs" (collected item 156).
    A) Back and Tray read; the Back's switch: "~" and "|" at the end of a line go, a line of signs only goes, the words read
       uncertainly without a vowel ("Rrrt", "Qx") go – "Jo" (uncertain, a word), "»", "|" between words, "℗" and "Grmbl" (read
       surely) stay; "6 removed" ([3.144.0] the "|" at the end of the first line goes when it is read – S243), the buttons of "Rrrt" and "Qx" struck through; the Tray and the switch for all untouched.
    B) A word added by hand ("Smith" after "Jo"), the switch again: everything comes back where it was – "Rrrt" after "Jo", the
       line of signs in its place –, "Smith" stays; no number, nothing struck through.
    C) The switch in the bar: both images ("7 removed"), both switches pressed; again: all back.
    D) Imported while on: the text imported has none of it (the producer is "Jo Smith")."""
    results = []
    back = 'Mixed by Bob Lee ~ |\nMastered by Ann Lee » Photos: Dirk Glawe\n=- ‘ ~\nProduced by Jo Rrrt and Qx\nDrums | Bass: Ann Blow\n℗ 1998 Grmbl Records\n'
    texts = [{'text': back, 'words': [{'text': 'Rrrt', 'confidence': 30}, {'text': 'Qx', 'confidence': 20}, {'text': 'Jo', 'confidence': 30}, {'text': 'Grmbl', 'confidence': 90}]},
             {'text': 'Saxophone - Ann Blow ~\n', 'words': []}]
    TXT = "[...document.querySelectorAll('#dci-ocr [data-ocr-text]')].map(t => t.value)"
    SW = """(() => { const el = document.getElementById('dci-ocr'); const st = (b) => b ? b.getAttribute('aria-pressed') : null; const tx = (k) => (el.querySelector(`[data-ocr-cleann="${k}"]`) || {}).textContent || '';
      return { back: [st(el.querySelector('[data-ocr-clean="0"]')), tx(0)], tray: [st(el.querySelector('[data-ocr-clean="1"]')), tx(1)], all: [st(el.querySelector('[data-ocr=clean-all]')), tx('all')],
        cut: [...el.querySelectorAll('.dci-ocr-word-cut')].map(b => b.textContent) }; })()"""
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        H.COVER_ART = list(ART)
        ctx = H.new_context(b)
        beta_on(ctx)
        ctx.add_init_script('window.__ocrTexts = %s;' % json.dumps(texts))
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
        pg.uncheck('#dci-ocr [data-ocr-sel="2"]')
        pg.uncheck('#dci-ocr [data-ocr-framefirst]')
        pg.click('#dci-ocr [data-ocr=run]')
        pg.wait_for_selector('#dci-ocr [data-ocr-text="1:0"]', timeout=20000)
        H.settle(pg, 300)
        t0 = pg.evaluate(TXT)
        pg.click('#dci-ocr [data-ocr-clean="0"]')
        a = [pg.evaluate(TXT), pg.evaluate(SW)]
        print('A) vorher:', t0, '\n   an:', a)
        want = 'Mixed by Bob Lee\nMastered by Ann Lee » Photos: Dirk Glawe\nProduced by Jo and\nDrums | Bass: Ann Blow\n℗ 1998 Grmbl Records'
        results.append(a[0] == [want, t0[1]] and a[1]['back'] == ['true', '6 removed'] and a[1]['tray'] == ['false', ''] and a[1]['all'] == ['false', '']
                       and sorted(a[1]['cut']) == ['Qx', 'Rrrt'])
        # B) changed by hand, then back
        pg.fill('#dci-ocr [data-ocr-text="0:0"]', want.replace('by Jo and', 'by Jo Smith and'))
        pg.click('#dci-ocr [data-ocr-clean="0"]')
        bb = [pg.evaluate(TXT), pg.evaluate(SW)]
        print('B) zurück:', bb)
        results.append(bb[0][0] == t0[0].replace('by Jo Rrrt and Qx', 'by Jo Rrrt Smith and Qx') and bb[1]['back'] == ['false', ''] and bb[1]['cut'] == [])
        # C) all images
        pg.click('#dci-ocr [data-ocr=clean-all]')
        c1 = [pg.evaluate(TXT), pg.evaluate(SW)]
        pg.click('#dci-ocr [data-ocr=clean-all]')
        c2 = [pg.evaluate(TXT), pg.evaluate(SW)]
        print('C) alle:', c1, '\n   wieder:', c2)
        results.append(c1[0][1] == 'Saxophone – Ann Blow' and c1[1]['back'] == ['true', '6 removed'] and c1[1]['tray'] == ['true', '1 removed']
                       and c1[1]['all'] == ['true', '7 removed'] and c2[0] == bb[0] and c2[1]['all'] == ['false', ''] and c2[1]['back'][0] == 'false' and c2[1]['tray'][0] == 'false')
        # D) imported while on
        pg.click('#dci-ocr [data-ocr=clean-all]')
        pg.click('#dci-ocr [data-ocr=import]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.settle(pg, 500)
        names = pg.evaluate("[...document.querySelectorAll('section.dci-group .dci-gname strong')].map(e => e.textContent.trim())")
        print('D) Einträge:', names)
        results.append('Jo Smith' in names and not any('Rrrt' in n or 'Qx' in n for n in names))
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_ocrentry():
    """[3.34.24] The origin from the cover art in the head of an entry (collected item 130d).
    A) Bob Lee on the Back ("Mixed by Bob Lee") and on the Tray ("Bob Lee - drums"): the head of his entry says "From the cover
       art · Back, Tray" with ⓘ; each of his rows names its own image.
    B) ⓘ in the head: the crops of both lines (Back, Tray) below it; ⓘ again hides them. An entry from a pasted text afterwards:
       nothing in its head."""
    results = []
    texts = [{'text': 'Mixed by Bob Lee\n', 'lines': [{'text': 'Mixed by Bob Lee\n', 'bbox': {'x0': 20, 'y0': 30, 'x1': 600, 'y1': 80}}], 'words': []},
             {'text': 'Bob Lee - drums\n', 'lines': [{'text': 'Bob Lee - drums\n', 'bbox': {'x0': 300, 'y0': 600, 'x1': 900, 'y1': 690}}], 'words': []}]
    HEAD = """(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Bob Lee');
      if (!g) return null; const f = g.querySelector('.dci-gcoverfrom .dci-coverfrom');
      return { head: f ? [...f.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join('').trim() : '', btn: !!(f && f.querySelector('[data-act=cover-crop-entry]')),
        crops: f ? [...f.querySelectorAll('.dci-coverfrom-crops figcaption')].map(c => c.textContent) : [],
        rows: [...g.querySelectorAll('tr.dci-row .dci-coverfrom')].map(x => [...x.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join('').trim()) }; })()"""
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        H.COVER_ART = list(ART)
        ctx = H.new_context(b)
        beta_on(ctx)
        ctx.add_init_script('window.__ocrTexts = %s;' % json.dumps(texts))
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
        pg.uncheck('#dci-ocr [data-ocr-sel="2"]')
        pg.uncheck('#dci-ocr [data-ocr-framefirst]')
        pg.click('#dci-ocr [data-ocr=run]')
        pg.wait_for_selector('#dci-ocr [data-ocr-text="1:0"]', timeout=20000)
        H.settle(pg, 300)
        pg.click('#dci-ocr [data-ocr=import]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.settle(pg, 1000)
        a = pg.evaluate(HEAD)
        print('A) Kopf:', a)
        results.append(bool(a) and a['head'] == 'From the cover art · Back, Tray' and a['btn'] and sorted(a['rows']) == ['From the cover art · Back', 'From the cover art · Tray'])
        pg.locator('.dci-gcoverfrom [data-act=cover-crop-entry]').first.evaluate('b => b.click()')
        H.settle(pg, 400)
        b1 = pg.evaluate(HEAD)
        pg.locator('.dci-gcoverfrom [data-act=cover-crop-entry]').first.evaluate('b => b.click()')
        H.settle(pg, 300)
        b2 = pg.evaluate(HEAD)
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', 'Mixed by Bob Lee')
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 3", 90)
        H.settle(pg, 1000)
        b3 = pg.evaluate(HEAD)
        print('B) ⓘ:', b1 and b1['crops'], '| zu:', b2 and b2['crops'], '| anderer Text:', b3)
        results.append(bool(b1) and b1['crops'] == ['Back: Mixed by Bob Lee', 'Tray: Bob Lee – drums'] and b2['crops'] == [] and bool(b3) and b3['head'] == '' and b3['rows'] == [])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_bcimages3141():
    """Credits Importer 3.141.0 (collected items Z-BCIMAGES, Z-SUPPICONS; answers of 2026-11-13 09:38, 09:43): Bandcamp's images in the window
    of the text from cover art, the symbols of the sources.
    A) Discogs loaded, a Bandcamp album linked: "Supplement with" – each button with the symbol of its source (Bandcamp's logo, 📄, 🖼️).
    B) The window: the Cover Art Archive's cards with MusicBrainz's symbol, "Load Discogs images (r…)" with Discogs's, "Load Bandcamp images
       (testband.bandcamp.com/album/testalbum)" with Bandcamp's; nothing of Bandcamp read before the click.
    C) The click: the cover and the photo of the vinyl edition – "Bandcamp · cover", "Bandcamp · 2", not ticked, "from Bandcamp", Bandcamp's symbol;
       1200 px addresses of f4.bcbits.com.
    D) Bandcamp loaded (the release links only to it): its images there at once (no button); E) Symbols: Text – words instead."""
    BAND = 'https://testband.bandcamp.com'
    ALBUM = f'{BAND}/album/testalbum'
    TRACKS = [{'track_num': i + 1, 'title': t, 'title_link': f'/track/song-{i + 1}', 'duration': 180.0} for i, t in enumerate(H.TITLES)]
    H.ARTISTS[3040] = (H.uid('dddddddd', 40), 'Test Band')
    H.BC_ARTISTS[BAND + '/'] = H.ARTISTS[3040]
    H.BC_PAGES[ALBUM] = H.bc_html({'artist': 'Test Band', 'art_id': 1234567890, 'packages': [{'title': 'Vinyl LP', 'arts': [{'image_id': 22222}]}],
                                   'current': {'title': 'Testalbum', 'credits': 'Mixed by Jane Roe'}, 'trackinfo': TRACKS}, ALBUM)
    orig_ws = H.ws_release
    MODE = {'discogs': True}

    def ws(full=False):
        d = orig_ws(full)
        if not MODE['discogs']:
            d['relations'] = [r for r in d['relations'] if not (r.get('url') and 'discogs.com' in r['url']['resource'])]
            for m in d['media']:
                m['format'] = 'Digital Media'
        d['relations'].append({'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}})
        return d
    H.ws_release = ws
    CARDS = """[...document.querySelectorAll('#dci-ocr .dci-ocr-owncard')].map(c => [c.querySelector('.dci-ocr-type > span:last-child').textContent.trim(), c.querySelector('input').checked,
      c.querySelector('.dci-sub').textContent.replace(' remove', '').trim(), (c.querySelector('.dci-sbi') || {}).className || '', c.querySelector('img').getAttribute('src')])"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        for run in ('A', 'D', 'E'):
            MODE['discogs'] = run == 'A'
            H.COVER_ART = list(ART)
            ctx = H.new_context(b)
            beta_on(ctx)
            if run == 'E':
                ctx.add_init_script("localStorage.setItem('dci-emoji-text', 'true');")
            bcimg = []
            ctx.route('https://f4.bcbits.com/**', lambda r: (bcimg.append(r.request.url), r.fulfill(body=H.png_of(1200, 1200), content_type='image/jpeg', headers={'Access-Control-Allow-Origin': '*'}))[1])
            pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 600)
            if run == 'A':
                H.open_supp(pg)
                supp = pg.evaluate("[...document.querySelectorAll('.dci-suppbar .dci-supp-btn')].map(x => [x.textContent.replace(/\\s+/g, ' ').trim(), (x.querySelector('.dci-sbi') || {}).className || ''])")
                print('A)', supp)
                results.append(len(supp) == 3 and 'dci-sbi-bc' in supp[0][1] and supp[0][0] == '＋ Bandcamp testband.bandcamp.com/album/testalbum'
                               and supp[1][0] == '＋ 📄Text …' and 'dci-sbi-text' in supp[1][1] and supp[2][0] == '＋ 🖼️Images …' and 'dci-sbi-ocr' in supp[2][1])
            H.src_menu(pg, 'ocr-open')
            pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
            H.settle(pg, 400)
            caa = pg.evaluate("[...document.querySelectorAll('#dci-ocr .dci-ocr-card:not(.dci-ocr-owncard) .dci-sbi')].map(x => x.className)")
            btns = pg.evaluate("[...document.querySelectorAll('#dci-ocr [data-ocr-discogs], #dci-ocr [data-ocr-bandcamp]')].map(x => [x.textContent.replace(/\\s+/g, ' ').trim(), (x.querySelector('.dci-sbi') || {}).className])")
            if run == 'A':
                print('B)', caa[:2], btns, '| Bandcamp vorher:', bcimg)
                results.append(len(caa) == len(ART) and all('dci-sbi-mb' in c for c in caa) and len(btns) == 2 and 'dci-sbi-dg' in btns[0][1]
                               and btns[1][0] == 'Load Bandcamp images (testband.bandcamp.com/album/testalbum)' and 'dci-sbi-bc' in btns[1][1])
                pg.click('#dci-ocr [data-ocr-bandcamp]')
                H.wait_for(pg, "document.querySelectorAll('#dci-ocr .dci-ocr-owncard').length === 2", 20)
            cards = pg.evaluate(CARDS)
            print(f'{"C" if run == "A" else run})', cards, btns if run != 'A' else '')
            want = [['Bandcamp · cover', False, 'from Bandcamp', 'https://f4.bcbits.com/img/a1234567890_16.jpg'],
                    ['Bandcamp · 2', False, 'from Bandcamp', 'https://f4.bcbits.com/img/0000022222_16.jpg']]
            results.append([[c[0], c[1], c[2], c[4]] for c in cards] == want and all('dci-sbi-bc' in c[3] for c in cards))
            if run == 'D':
                results.append(not any('data-ocr-bandcamp' in str(x) or 'Bandcamp' in x[0] for x in btns))
            if run == 'E':
                words = pg.evaluate("[...document.querySelectorAll('#dci-ocr .dci-sbi')].map(x => x.textContent.trim())")
                print('E) Wörter:', sorted(set(words)))
                results.append({'MB', 'BC'} <= set(words) and all('dci-sbi-word' in c[3] for c in cards))
            print('Fehler:', errs)
            results.append(not errs)
            ctx.close()
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_ocrpipe3144():
    """Credits Importer 3.144.0 (collected item Z-PIPE, rule S243; answers of 2026-11-13 17:17, 2026-11-14 11:14): a stroke of the artwork
    read as "|" at the edge of a line – "Spirit Room Series Vol.247 |", "| Marc D. Rusch – double bass", a line "¦" alone – is taken out
    ("stroke of the artwork at the edge of a line taken out (3)"); the series is recognized (S164) and "|" inside a line stays
    ("A | B – drums"). With S243 off the text is as read."""
    results = []
    texts = [{'text': 'Spirit Room Series Vol.247 |\n¦ |\n| Marc D. Rusch - double bass\nA | B - drums\n', 'words': [{'text': 'Rusch', 'confidence': 91}]}]
    for off in (False, True):
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            H.COVER_ART = [(12, ['Back'], '', 1500, 1500)]
            ctx = H.new_context(b)
            beta_on(ctx)
            ctx.add_init_script('window.__ocrTexts = %s;' % json.dumps(texts))
            if off:
                ctx.add_init_script("localStorage.setItem('dci-rules-off', JSON.stringify(['S243']));")
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.src_menu(pg, 'ocr-open')
            pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
            pg.uncheck('#dci-ocr [data-ocr-framefirst]')
            pg.click('#dci-ocr [data-ocr=run]')
            pg.wait_for_selector('#dci-ocr [data-ocr-text]', timeout=20000)
            res = pg.evaluate("""(() => { const el = document.getElementById('dci-ocr');
              return [[...el.querySelectorAll('[data-ocr-text]')].map(t => t.value), [...el.querySelectorAll('.dci-ocr-res .dci-sub')].map(x => x.textContent.trim()).filter(t => t.startsWith('Corrected'))]; })()""")
            print('S243 aus' if off else 'S243 an', res)
            if off:
                results.append(res[0] == ['Spirit Room Series Vol.247 |\n¦ |\n| Marc D. Rusch – double bass\nA | B – drums'] and not any('stroke' in x for x in res[1]))
            else:
                results.append(res[0] == ['Spirit Room Series Vol.247\nMarc D. Rusch – double bass\nA | B – drums']
                               and res[1] == ['Corrected after reading: dash between a name and a role (2) · stroke of the artwork at the edge of a line removed (3)'])
                pg.click('#dci-ocr [data-ocr=import]')
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
                H.settle(pg, 1000)
                names = pg.evaluate("[...document.querySelectorAll('section.dci-group .dci-gname strong')].map(x => x.textContent.trim())")
                print('   Einträge:', names)
                results.append('Spirit Room Series' in names and 'Marc D. Rusch' in names)
            print('Fehler:', errs)
            results.append(not errs)
            b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_imgarrows3218():
    """Credits Importer 3.218.0 (collected item Z-IMGARROWS, S457): the images of "Text from cover art" (Back, Booklet, Tray), step frames.
    A) → shows the next image, → after the last the first again; ← before the first the last.
    C) S457 off: → changes nothing."""
    results = []
    HEAD = "document.querySelector('#dci-ocr .dci-ocr-head .dci-sub').textContent.trim()"

    def run(p, off=()):
        H.RULES_OFF = list(off)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        H.COVER_ART = list(ART)
        ctx = H.new_context(b)
        beta_on(ctx)
        ctx.add_init_script('window.__ocrTexts = %s;' % json.dumps(TEXTS))
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
        pg.click('#dci-ocr [data-ocr=frames]')
        pg.wait_for_selector('#dci-ocr [data-ocr-view]', timeout=10000)
        pg.evaluate("document.activeElement && document.activeElement.blur()")
        seen = [pg.evaluate(HEAD)]
        for key in ['ArrowRight', 'ArrowRight', 'ArrowRight', 'ArrowLeft']:
            pg.keyboard.press(key)
            H.settle(pg, 250)
            seen.append(pg.evaluate(HEAD))
        return b, pg, errs, seen

    with sync_playwright() as p:
        b, pg, errs, seen = run(p)
        print('A)', seen)
        img = [s.rsplit(' · ', 1)[-1] for s in seen]
        results.append(img == ['Back', 'Booklet', 'Tray', 'Back', 'Tray'])
        b.close()
        b, pg, errs2, seen2 = run(p, ['S457'])
        print('C)', seen2)
        results.append(len(set(seen2)) == 1)
        results.append(not errs and not errs2)
        b.close()
    H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_otherissues3273():
    """Credits Importer 3.273.0 (collected item Z-OTHERISSUES; rule S714): the artwork of the other issues of the release group in the window of the
    text from cover art. The group has four other releases: a CD (3 images) and a 12" vinyl (2 images, linked to Discogs 777) with four tracks like
    this release, a CD of five tracks and a 2×CD of 2 + 2 – those two left out.
    A) "Other issues of this release group": the CD first (most images), then the vinyl and its Discogs release; the warning.
    B) "Images of 12" Vinyl …": two cards, not ticked, "Another issue: …".
    C) One of them ticked with this release's images: "Read … on its own", no "Read"; "All images" ticks only this release's.
    D) The two read alone: the warning, only "＋ Add as suggestions" (no "Import").
    E) The list "From the artwork of 12" Vinyl · DR 001 · DE 2026": nothing ticked; "A2" carried over by its title (track 2); "B1" ("Bonus Song",
       not on this release) named above the list: Anna Neu's line ("B1") and Bob Bass's ("A1, B1") cannot be taken; "Take all" counts one.
    F) The tracks of New Person's line struck out, "Take": New Person on all four tracks; the log names the issue.
    G) S714 off: no other issues."""
    import copy
    OI = {k: f'99999999-0000-4000-8000-00000000000{k}' for k in range(1, 5)}
    rel = lambda k, fmt, counts, n, catno, links=(): {'id': OI[k], 'title': 'Testalbum', 'country': 'DE', 'date': '2026', 'cover-art-archive': {'count': n, 'artwork': n > 0},
                                                     'media': [{'position': i + 1, 'format': fmt, 'track-count': c} for i, c in enumerate(counts)],
                                                     'label-info': [{'catalog-number': catno}],
                                                     'relations': [{'target-type': 'url', 'type': 'discogs', 'url': {'resource': f'https://www.discogs.com/release/{d}'}} for d in links]}
    browse = [rel(1, '12" Vinyl', [4], 2, 'DR 001', ['777']), rel(2, 'CD', [4], 3, 'DR 002'), rel(3, 'CD', [5], 9, 'DR 003'), rel(4, 'CD', [2, 2], 4, 'DR 004')]
    vinyl = {'id': OI[1], 'media': [{'position': 1, 'format': '12" Vinyl', 'tracks': [{'number': n, 'position': k + 1, 'title': t} for k, (n, t) in
                                                                                       enumerate([('A1', 'Song One'), ('A2', 'Song Two'), ('B1', 'Bonus Song'), ('B2', 'Song Four')])]}]}
    texts = [{'text': 'Drum Guy - drums\n\nNew Person - tenor saxophone (A2)\n\nAnna Neu - piano (B1)\n\nBob Bass - bass guitar (A1, B1)\n', 'words': []}, {'text': '', 'words': []}]
    LABEL = '12" Vinyl · DR 001 · DE 2026'
    rg0, other0, art0 = copy.deepcopy(H.RG_BROWSE), dict(H.OTHER_RELEASES), dict(H.OTHER_ART)
    results = []
    try:
        H.RG_BROWSE[:] = browse
        H.OTHER_RELEASES[OI[1]] = vinyl
        H.OTHER_ART.update({OI[1]: [(31, ['Back'], '', 1500, 1500), (32, ['Booklet'], '', 1500, 1500)], OI[2]: [(33, ['Front'], '', 1500, 1500)]})
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            for mode in ('on', 'off'):
                H.COVER_ART = list(ART)
                H.RULES_OFF = ['S714'] if mode == 'off' else []
                try:
                    ctx = H.new_context(b)
                    beta_on(ctx)
                    ctx.add_init_script('window.__ocrTexts = %s; window.__S0 = 1;' % json.dumps(texts))
                    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1) if 'window.__S = {' not in H.MAIN else H.MAIN
                    pg, errs = H.open_mb_edit(ctx, companion=False)
                finally:
                    H.RULES_OFF = []
                pg.on('dialog', lambda d: d.accept())
                pg.wait_for_selector('#dci-open', timeout=20000)
                H.open_dashboard(pg)
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
                H.src_menu(pg, 'ocr-open')
                pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
                if mode == 'off':
                    H.settle(pg, 1500)
                    g = pg.evaluate("!!document.querySelector('#dci-ocr [data-el=ocr-issues]')")
                    print('G) aus:', g, errs)
                    results.append(not g and not errs)
                    ctx.close()
                    continue
                H.wait_for(pg, "!!document.querySelector('#dci-ocr [data-el=ocr-issues]')", 20)
                a = pg.evaluate("""[[...document.querySelectorAll('#dci-ocr [data-el=ocr-issues] button')].map(x => x.textContent.replace(/\\s+/g, ' ').trim()),
                  (document.querySelector('#dci-ocr [data-el=ocr-issues] [data-el=oi-hint]') || {}).textContent || '']""")
                print('A)', a)
                results.append(a[0] == ['Images of CD · DR 002 · DE 2026 (3)', f'Images of {LABEL} (2)', f'Discogs 777 ({LABEL})'] and a[1].startswith('Artwork of another issue – check whether'))
                pg.click(f'#dci-ocr [data-ocr-issue="{OI[1]}"]')
                H.wait_for(pg, "document.querySelectorAll('#dci-ocr [data-el=oi-mark]').length === 2", 20)
                CARDS = "[...document.querySelectorAll('#dci-ocr .dci-ocr-card')].filter(c => c.querySelector('[data-el=oi-mark]')).map(c => [c.querySelector('.dci-ocr-type > span:last-child').textContent.trim(), c.querySelector('input').checked, c.querySelector('[data-el=oi-mark]').textContent.trim()])"
                b1 = pg.evaluate(CARDS)
                print('B)', b1, pg.evaluate(f"document.querySelector('#dci-ocr [data-ocr-issue=\"{OI[1]}\"]').disabled"))
                results.append(b1 == [[f'Back · {LABEL}', False, f'Another issue: {LABEL}'], [f'Booklet · {LABEL}', False, f'Another issue: {LABEL}']])
                pg.uncheck('#dci-ocr [data-ocr-framefirst]')
                ix = pg.evaluate("[...document.querySelectorAll('#dci-ocr .dci-ocr-card')].map((c, i) => c.querySelector('[data-el=oi-mark]') ? Number(c.dataset.ocrCard) : -1).filter(i => i >= 0)")
                pg.check(f'#dci-ocr [data-ocr-sel="{ix[0]}"]')
                H.settle(pg, 300)
                c1 = pg.evaluate("[(document.querySelector('#dci-ocr [data-el=oi-mix]') || {}).textContent || '', document.querySelector('#dci-ocr [data-ocr=run]').disabled]")
                pg.click('#dci-ocr [data-ocr-all]')
                H.settle(pg, 200)
                if not pg.evaluate("document.querySelector('#dci-ocr [data-ocr-all]').checked"):
                    pg.click('#dci-ocr [data-ocr-all]')
                    H.settle(pg, 200)
                c2 = pg.evaluate("window.__S.ocr.images.map(im => [!!im.issue, im.sel])")
                print('C)', c1, c2)
                results.append(c1[0].startswith('Read the artwork of another issue on its own') and c1[1] and all(sel != iss for iss, sel in c2 if True) and any(sel for _, sel in c2))
                # D) only the two of the vinyl
                for i in pg.evaluate("[...document.querySelectorAll('#dci-ocr .dci-ocr-card')].filter(c => c.querySelector('input:checked')).map(c => Number(c.dataset.ocrCard))"):
                    pg.uncheck(f'#dci-ocr [data-ocr-sel="{i}"]')
                for i in ix:
                    pg.check(f'#dci-ocr [data-ocr-sel="{i}"]')
                H.settle(pg, 200)
                pg.click('#dci-ocr [data-ocr=run]')
                pg.wait_for_selector('#dci-ocr [data-ocr-text]', timeout=20000)
                d1 = pg.evaluate("""[!!document.querySelector('#dci-ocr [data-el=oi-hint]'), !!document.querySelector('#dci-ocr [data-ocr=import]'),
                  (document.querySelector('#dci-ocr [data-ocr=supp]') || {}).textContent || '']""")
                print('D)', d1)
                results.append(d1 == [True, False, '＋ Add as suggestions'])
                pg.click('#dci-ocr [data-ocr=supp]')
                H.wait_for(pg, "!!document.querySelector('[data-el=supp] .dci-supp-row')", 30)
                H.settle(pg, 500)
                pg.click('#dci-ocr [data-ocr=close]')
                ROWS = """[...document.querySelectorAll('[data-el=supp] .dci-supp-row')].map(r => [(r.querySelector('td:nth-child(3) strong') || {}).textContent || '', r.querySelector('input').checked,
                  (r.querySelector('[data-act=oi-take]') || {}).disabled, [...r.querySelectorAll('[data-act=oi-strike]')].map(x => x.textContent.trim()), (r.querySelector('[data-el=oi-miss]') || {}).textContent || ''])"""
                e1 = pg.evaluate("""[(document.querySelector('[data-el=supp] .dci-supp-fold') || {}).textContent || '', (document.querySelector('[data-el=supp] [data-el=oi-hint]') || {}).textContent || '',
                  (document.querySelector('[data-el=supp] [data-el=oi-misslist]') || {}).textContent || '', (document.querySelector('[data-el=supp] [data-act=oi-take-all]') || {}).textContent || '']""")
                e2 = sorted(pg.evaluate(ROWS))
                print('E)', e1, '\\n  ', e2)
                np = next((r for r in e2 if r[0] == 'New Person'), None)
                bb = next((r for r in e2 if r[0] == 'Bob Bass'), None)
                an = next((r for r in e2 if r[0] == 'Anna Neu'), None)
                results.append(e1[0].endswith(f'From the artwork of {LABEL}') and e1[1].startswith('Artwork of another issue') and 'B1 “Bonus Song”' in e1[2] and e1[3] == 'Take all (1)'
                               and bool(np) and np[1] is False and np[2] is False and np[3] == ['New Person', 'saxophone', 'tracks 2'] and np[4] == ''
                               and bool(bb) and bb[2] is True and 'B1 “Bonus Song”' in bb[4] and bool(an) and an[2] is True and 'B1 “Bonus Song”' in an[4])
                # F) the tracks struck out, taken
                pg.click("[data-el=supp] .dci-supp-row:has(strong:text-is('New Person')) [data-act=oi-strike][data-part=tracks]")
                H.settle(pg, 200)
                pg.click("[data-el=supp] .dci-supp-row:has(strong:text-is('New Person')) [data-act=oi-take]")
                H.settle(pg, 1200)
                f1 = pg.evaluate("window.__S.rows.filter(r => (window.__S.artists.get(r.artistKey) || {}).name === 'New Person').map(r => [r.raw, [...r.tracks].length, r.dAllTracks])")
                f2 = pg.evaluate("[...document.querySelectorAll('#dci-log li')].map(li => li.textContent).filter(t => /the artwork of another issue of the release group/.test(t)).length")
                print('F)', f1, f2, errs)
                results.append(f1 == [['tenor saxophone', 4, True]] and f2 >= 1 and not errs)
                ctx.close()
            b.close()
    finally:
        H.RG_BROWSE[:] = rg0
        H.OTHER_RELEASES.clear()
        H.OTHER_RELEASES.update(other0)
        H.OTHER_ART.clear()
        H.OTHER_ART.update(art0)
        H.COVER_ART = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_winask3273():
    """Credits Importer 3.273.0 (collected item D5; rule S716): a question asked from the window of the text from cover art (a window of the script
    outside the dashboard) in the look of the dashboard's questions, over that window – until 3.272.0 the browser's.
    A) Images ticked, "Start over": over the window "Start over?" with its symbol, its sentence, "Start over" red, "Cancel"; Cancel: nothing changed;
       again and "Start over": started over (the log says so).
    B) S716 off: the browser's question."""
    LOGN = "[...document.querySelectorAll('#dci-log li')].filter(li => /started over/.test(li.textContent)).length"
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        for mode in ('on', 'off'):
            H.COVER_ART = list(ART)
            H.RULES_OFF = ['S716'] if mode == 'off' else []
            try:
                ctx = H.new_context(b)
                beta_on(ctx)
                pg, errs = H.open_mb_edit(ctx, companion=False)
            finally:
                H.RULES_OFF = []
            msgs = []
            pg.on('dialog', lambda d: (msgs.append(d.message), d.dismiss()))
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.src_menu(pg, 'ocr-open')
            pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
            H.settle(pg, 400)
            if mode == 'off':
                pg.click('#dci-ocr [data-ocr=restart]')
                H.settle(pg, 600)
                c = [msgs[:1], pg.evaluate("!!document.querySelector('.dci-winask:not([hidden])')"), pg.evaluate(LOGN)]
                print('B) aus:', c, errs)
                results.append(len(c[0]) == 1 and c[0][0].startswith('Start over?') and not c[1] and c[2] == 0 and not errs)
                ctx.close()
                continue
            pg.evaluate("document.documentElement.setAttribute('data-noauto', '')")
            n0 = pg.evaluate("document.querySelectorAll('#dci-ocr .dci-ocr-card input:checked').length")
            pg.click('#dci-ocr [data-ocr=restart]')
            pg.wait_for_selector('#dci-ocr .dci-winask:not([hidden]) .dci-ask2', timeout=5000)
            a = pg.evaluate("""(() => { const w = document.querySelector('#dci-ocr .dci-winask'), r = w.getBoundingClientRect(), o = document.getElementById('dci-ocr').getBoundingClientRect();
              return [w.querySelector('h3').textContent, !!w.querySelector('.dci-dgask-key svg'), w.querySelector('#dci-ask-text').textContent.trim().slice(0, 40),
                w.querySelector('.dci-dgask-main').textContent, w.querySelector('.dci-dgask-main').classList.contains('dci-ask2-red'), w.querySelector('[data-ask=no]').textContent,
                Math.abs(r.left - o.left) < 2 && Math.abs(r.top - o.top) < 2 && Math.abs(r.width - o.width) < 2, document.activeElement === w.querySelector('.dci-dgask-main')]; })()""")
            pg.click('#dci-ocr .dci-winask [data-ask=no]')
            H.settle(pg, 300)
            a2 = [pg.evaluate("document.querySelector('#dci-ocr .dci-winask').hidden"), pg.evaluate("document.querySelectorAll('#dci-ocr .dci-ocr-card input:checked').length"), pg.evaluate(LOGN)]
            pg.click('#dci-ocr [data-ocr=restart]')
            pg.wait_for_selector('#dci-ocr .dci-winask:not([hidden]) .dci-ask2', timeout=5000)
            pg.click('#dci-ocr .dci-winask .dci-dgask-main')
            H.settle(pg, 800)
            a3 = [pg.evaluate(LOGN), msgs]
            print('A)', a, '\n  ', n0, a2, a3, errs)
            results.append(a == ['Start over?', True, 'The images chosen, the texts read and yo', 'Start over', True, 'Cancel', True, True]
                           and n0 > 0 and a2 == [True, n0, 0] and a3 == [1, []] and not errs)
            ctx.close()
        b.close()
    H.COVER_ART = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_ocrlink3306():
    """Credits Importer 3.306.0 (collected item F-OCRSRCLINK; rule S791): the source of an import read from the Cover Art Archive's images names
    where each image can be looked at. Back, Booklet and Tray read and imported as in ocrrun.
    A) The edit note's source: "Cover Art Archive images (Back, Booklet, Tray), read with text recognition (https://coverartarchive.org/release/
       …/12.jpg, …/13.jpg, …/14.jpg)" – the addresses of the three images read; the head of the dashboard names the source without them.
    B) S791 off: without the addresses, as until 3.305.0."""
    results = []
    main0 = H.MAIN
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)

    def run(p, off=()):
        H.RULES_OFF = list(off)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        H.COVER_ART = list(ART)
        ctx = H.new_context(b)
        beta_on(ctx)
        ctx.add_init_script('window.__ocrTexts = %s;' % json.dumps(TEXTS))
        try:
            pg, errs = H.open_mb_edit(ctx, companion=False)
        finally:
            H.RULES_OFF = []
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr .dci-ocr-card', timeout=10000)
        pg.uncheck('#dci-ocr [data-ocr-framefirst]')
        pg.click('#dci-ocr [data-ocr=run]')
        pg.wait_for_selector('#dci-ocr [data-ocr-text]', timeout=20000)
        pg.click('#dci-ocr [data-ocr=import]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.settle(pg, 800)
        out = pg.evaluate("[window.__S.release.noteSource, document.querySelector('[data-el=source]').innerText.replace(/\\s+/g, ' ').trim()]")
        b.close()
        return out, errs
    try:
        with sync_playwright() as p:
            (note, head), errs = run(p)
            print('A)', note, '|', head[:160], errs)
            m = re.match(r'^Cover Art Archive images \(Back, Booklet, Tray\), read with text recognition \((.+)\)$', note)
            links = m.group(1).split(', ') if m else []
            results.append(len(links) == 3 and all(re.match(r'^https://coverartarchive\.org/release/[0-9a-f-]+/1[234]\.\w+$', u) for u in links) and 'https://' not in head and not errs)
            (note2, _h), errs2 = run(p, off=['S791'])
            print('B)', note2, errs2)
            results.append(note2 == 'Cover Art Archive images (Back, Booklet, Tray), read with text recognition' and not errs2)
    finally:
        H.MAIN = main0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_dgonce3330():
    """Credits Importer 3.330.0 (decided 2026-12-14; rule S928; S695, S696): the release on Discogs read once per import.
    A) Discogs imported (one request for /releases/1234), then "Load Discogs images" (text from cover art): its images from what the import read –
       no second request; the log says so ("read once already in this import"). Until 3.329.0 a second request.
    B) "↻ Repeat import": the release read afresh (one more request); its images asked again take that one (no further request).
    C) S928 off: "Load Discogs images" asks Discogs again, as until 3.329.0."""
    rel = H.DISCOGS_ID
    orig = H.discogs_release
    main0 = H.MAIN
    H.MAIN = H.MAIN.replace('  DISCOGS.setHooks({ ask: dgAskPages, note: dgNote });', '  DISCOGS.setHooks({ ask: dgAskPages, note: dgNote });\n  window.__dg = DISCOGS;', 1)

    def dgrel():
        d = orig()
        d['images'] = [{'type': 'primary', 'uri': discogs_image(rel, k, 1200), 'width': 1200, 'height': 1200} for k in (1, 2)]
        return d
    calls = lambda: len([c for c in H.DG_API_CALLS if c[0] == f'/releases/{rel}'])  # noqa: E731

    def images(pg):
        H.src_menu(pg, 'ocr-open')
        pg.wait_for_selector('#dci-ocr [data-ocr-discogs]', timeout=15000)
        pg.click('#dci-ocr [data-ocr-discogs]')
        H.wait_for(pg, "document.querySelectorAll('#dci-ocr .dci-ocr-owncard').length >= 2", 20)
        H.settle(pg, 300)
        n = pg.evaluate("document.querySelectorAll('#dci-ocr .dci-ocr-owncard').length")
        pg.evaluate("(() => { const x = document.querySelector('#dci-ocr [data-ocr=close]') || document.querySelector('#dci-ocr .dci-ocr-close'); if (x) x.click(); })()")
        H.settle(pg, 300)
        return n

    def run(p, off=()):
        H.DG_API_CALLS.clear()
        H.RULES_OFF = list(off)
        try:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            ctx.route('https://i.discogs.com/**', lambda r: r.fulfill(body=H.png_of(600, 600), content_type='image/png', headers={'Access-Control-Allow-Origin': '*'}))
            pg, errs = H.open_mb_edit(ctx, companion=False)
        finally:
            H.RULES_OFF = []
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        out = {'import': calls()}
        out['cards'] = images(pg)
        out['after'] = calls()
        out['log'] = pg.evaluate("[...document.querySelectorAll('#dci-log li')].map(li => li.textContent).filter(t => /read once already/.test(t)).length")
        if not off:
            pg.click('[data-el=source] [data-act=repeat-open]')
            H.settle(pg, 200)
            pg.click('[data-el=repeat] [data-act=repeat-do]')
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            out['repeat'] = calls()
            out['cards2'] = pg.evaluate("window.__dg.pageImages('%s').then(l => l.length)" % rel)
            out['after2'] = calls()
        out['errs'] = errs
        b.close()
        return out
    results = []
    H.discogs_release = dgrel
    try:
        with sync_playwright() as p:
            a = run(p)
            print('A)', a)
            results.append(a['import'] == 1 and a['cards'] == 2 and a['after'] == 1 and a['log'] >= 1)
            print('B)', a.get('repeat'), a.get('cards2'), a.get('after2'))
            results.append(a.get('repeat') == 2 and a.get('cards2') == 2 and a.get('after2') == 2)
            c = run(p, off=['S928'])
            print('C)', c)
            results.append(c['import'] == 1 and c['cards'] == 2 and c['after'] == 2 and c['log'] == 0)
            print('Fehler:', a['errs'], c['errs'])
            results.append(not a['errs'] and not c['errs'])
    finally:
        H.discogs_release = orig
        H.MAIN = main0
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


run_cases(globals())
