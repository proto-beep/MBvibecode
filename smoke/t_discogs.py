"""Discogs access (Credits Importer 3.264.0, milestone; collected items Z-DGAUTH, Z-SETDETAILS): since December 2026 Discogs' API answers
only a request with an access (401 "You must authenticate"). The tests use a clearly fake access (harness.DG_ACCESS, "TESTONLY…") and an
invented user signed in on discogs.com (harness.DG_VIEWER) – never real ones.

Cases: dgpage3264 (the pages in the API's form, Node), dgorder3264 (the order, the question), dgrejected3264 (an access rejected),
dgsettings3264 (⚙ → Source pages), dgconn3264 (⚙ → Connections), dggap3264 (the release page), dgprofile3264 (profiles, export, import),
dgprivacy3264 (the access and the user never where they must not be), setdetails3264 (▸ Details stays open); [3.265.0] dgask3265 (the
question in its own look), logos3265 (the logos), mblogo3265 (the MusicBrainz logo at the links to MusicBrainz);
`python3 t_discogs.py <case> …` runs only those."""
import json
import re
import subprocess
import time
import urllib.parse
import harness as H  # noqa: F401 – used by the cases
from caserun import run_cases, sync_playwright  # noqa: F401 – the shared browser

FAKE = H.DG_ACCESS['token']

# a release with what the API has and its page must give the same: a heading, an index track with sub-tracks, track lists, name variations,
# numbered names, credits on tracks, labels, a series, companies by their role, identifiers, formats, notes with a linked artist, images
RICH = {
    'id': 4711, 'title': 'Edge & Co', 'country': 'US', 'released': '2024-08-00', 'genres': ['Jazz'], 'styles': ['Free Jazz'],
    'notes': 'Recorded live at X.\nMixed by [a=Anna Mixer] at Y & Z.\n\nComes with a <b>card</b>.',
    'formats': [{'name': 'Vinyl', 'qty': '2', 'descriptions': ['LP', 'Live'], 'text': 'Gatefold'}],
    'labels': [{'name': 'Lab Rec (2)', 'id': 400, 'catno': 'LR 1'}],
    'series': [{'name': 'Series A', 'id': 501, 'catno': 'Vol. 3'}],
    'identifiers': [{'type': 'Barcode', 'value': '0 12345 67890 5', 'description': 'Text'}, {'type': 'Label Code', 'value': 'LC 12345'},
                    {'type': 'Matrix / Runout', 'value': 'LR-1-A 5/20/2024', 'description': 'Side A'}],
    'extraartists': [
        {'name': 'Eng (2)', 'anv': '', 'role': 'Engineer [Mix, Recording, Assistant], Producer', 'tracks': '', 'id': 11},
        {'name': 'Ranger', 'anv': '', 'role': 'Drums', 'tracks': 'A1 to A3, B9', 'id': 12},
        {'name': 'Anv Guy', 'anv': 'A. Guy', 'role': 'Vocals', 'tracks': '', 'id': 14},
        {'name': 'Sub', 'anv': '', 'role': 'Piano', 'tracks': 'C1a', 'id': 15},
        {'name': 'Nobody', 'anv': '', 'role': 'Guitar', 'tracks': '', 'id': 0},
    ],
    'tracklist': [
        {'position': '', 'title': 'Side A', 'type_': 'heading', 'duration': ''},
        {'position': 'A1', 'title': 'One', 'type_': 'track', 'duration': '3:05', 'extraartists': [{'name': 'Ranger', 'anv': '', 'role': 'Drums', 'id': 12}]},
        {'position': 'A2', 'title': 'Two', 'type_': 'track', 'duration': '10:00', 'extraartists': [{'name': 'Eng (2)', 'anv': 'E.', 'role': 'Engineer [Mix, Recording]', 'id': 11}]},
        {'position': 'A3', 'title': 'Three', 'type_': 'track', 'duration': ''},
        {'position': 'B1', 'title': 'Four', 'type_': 'track', 'duration': '1:00'},
        {'position': 'C1', 'title': 'Suite', 'type_': 'index', 'duration': '', 'sub_tracks': [
            {'position': 'C1a', 'title': 'a', 'type_': 'track', 'duration': '', 'extraartists': [{'name': 'Sub2', 'anv': '', 'role': 'Viola', 'id': 16}]},
            {'position': 'C1b', 'title': 'b', 'type_': 'track', 'duration': ''}]},
    ],
    'companies': [{'name': 'Pub (3)', 'entity_type_name': 'Published By', 'id': 21, 'catno': 'X1'},
                  {'name': 'Pub (3)', 'entity_type_name': 'Copyright (c)', 'id': 21, 'catno': ''},
                  {'name': 'Sound Lab', 'entity_type_name': 'Phonographic Copyright (p)', 'id': 22, 'catno': ''},
                  {'name': 'Studio Q', 'entity_type_name': 'Recorded At', 'id': 23, 'catno': ''},
                  {'name': 'Cut Co', 'entity_type_name': 'Lacquer Cut At', 'id': 24, 'catno': ''}],
    'images': [{'type': 'primary', 'uri': 'https://i.discogs.com/aaa/rs:fit/w:600/R-4711-1.jpeg'},
               {'type': 'secondary', 'uri': 'https://i.discogs.com/bbb/rs:fit/w:600/R-4711-2.jpeg'},
               {'type': 'secondary', 'uri': 'https://i.discogs.com/ccc/rs:fit/w:600/R-4711-3.jpeg'}],
}


def node(js, *args):
    out = subprocess.run(['node', '-e', js, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), *args], capture_output=True, text=True)
    if out.returncode:
        print(out.stderr[-2000:])
    return json.loads(out.stdout or 'null')


def case_dgpage3264():
    """Credits Importer 3.264.0 (collected item Z-DGAUTH, rule S696): the pages of discogs.com in the API's form (Node).
    A) A release – its page made from the API's data as Discogs' pages hold it (dsdata: references, LabelRelationship by role,
       Barcode, ReleaseCredit, Track / SubTrack with their credits, the notes as HTML) – gives the same release in the dashboard as
       the API: tracks with heading and index, credits with their tracks and name variations, labels, series, companies, label codes,
       runouts, notes ("[a=Name]"), tags, genres and styles. The harness' test release too.
    B) Nothing of the user signed in there (the invented user, his note in the collection, his review) is in what is taken.
    C) An artist's page: name, real name, profile, links, members (with "active"), groups, aliases, name variations; a label's page:
       profile, contact, links, its parent label (by its id; its name from its own page).
    D) Not the page of the release (another release, a page without data, Cloudflare's): null – no guessing."""
    results = []
    pages = {'rich': H.dsdata_of(RICH), 'test': H.dsdata_of(H.discogs_release())}
    js = r"""
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const x = JSON.parse(process.argv[2]);
const ser = (v) => JSON.parse(JSON.stringify(v, (k, y) => (y instanceof Set ? [...y] : y instanceof Map ? [...y.keys()] : y)));
const out = {};
for (const [k, [api, page, id]] of Object.entries(x.pairs)) {
  const conv = m.DISCOGS.pageRelease(page, id);
  out[k] = { api: ser(m.DISCOGS.toRelease(api, id)), page: ser(m.DISCOGS.toRelease(conv, id)), conv };
}
out.artist = m.DISCOGS.pageArtist(x.artist, 3030);
out.label = m.DISCOGS.pageLabel(x.label, 601);
out.none = [m.DISCOGS.pageRelease(x.pairs.rich[1], 999), m.DISCOGS.pageRelease({}, 4711), m.DISCOGS.pageArtist(x.pairs.rich[1], 3030), m.DISCOGS.pageLabel(x.artist, 601)];
console.log(JSON.stringify(out));
"""
    artist = {'id': 3030, 'name': 'New Group (2)', 'realname': '', 'profile': 'Formed 1999 by [a=Jo Doe].\nActive in Berlin.', 'urls': ['https://newgroup.example'],
              'members': [{'id': 31, 'name': 'Jo Doe', 'active': True}, {'id': 32, 'name': 'Max Roe', 'active': False}], 'groups': [],
              'aliases': [{'id': 33, 'name': 'Other Name'}], 'namevariations': ['NG']}
    person = {'id': 3031, 'name': 'Jo Doe', 'realname': 'Johanna Doe', 'profile': 'Born 1970.', 'urls': [], 'members': [],
              'groups': [{'id': 3030, 'name': 'New Group (2)', 'active': True}], 'aliases': [], 'namevariations': []}
    label = {'id': 601, 'name': 'Test Series', 'profile': 'A series.', 'contact_info': 'Street 1\n10115 Berlin', 'urls': ['https://series.example'],
             'parent_label': {'id': 1003, 'name': 'DiscogsPub Co'}}
    arg = {'pairs': {k: [api, pages[k], api['id']] for k, api in [('rich', RICH), ('test', H.discogs_release())]},
           'artist': H.dsdata_of(artist, 'artist'), 'label': H.dsdata_of(label, 'label')}
    out = node(js, json.dumps(arg))
    # A)
    for k in ('rich', 'test'):
        a, p = out[k]['api'], out[k]['page']
        diff = sorted(f for f in set(a) | set(p) if a.get(f) != p.get(f))
        print(f'A) {k}: Felder', len(a), '| verschieden:', diff)
        for f in diff:
            print('   ', f, 'API:', json.dumps(a.get(f))[:300], '\n    ', f, 'Seite:', json.dumps(p.get(f))[:300])
        results.append(not diff and len(a['credits']) >= 7 and len(a['tracks']) >= 4)
    rich = out['rich']['page']
    print('   rich: Tracks', [(t['position'], t.get('aliases')) for t in rich['tracks']], '| Notizen', json.dumps(rich['notes']), '| Labelcodes', rich['labelCodes'],
          '| Runouts', rich['runouts'], '| Firmen', sorted({c['role'] for c in rich['companies']}))
    results.append([t['position'] for t in rich['tracks']] == ['A1', 'A2', 'A3', 'B1', 'C1'] and '[a=Anna Mixer]' in rich['notes'] and 'Y & Z' in rich['notes']
                   and rich['labelCodes'] == ['12345'] and rich['runouts'] == ['LR-1-A 5/20/2024']
                   and sorted({c['role'] for c in rich['companies']}) == ['Copyright (c)', 'Lacquer Cut At', 'Phonographic Copyright (p)', 'Published By', 'Recorded At']
                   and out['rich']['conv']['images'] == [{'type': 'secondary', 'uri': RICH['images'][0]['uri']}])
    # B)
    blob = json.dumps(out)
    print('B) der angemeldete Nutzer im Ergebnis:', H.DG_VIEWER in blob, '| Empfehlung (anderes Release):', 'Another release' in blob)
    results.append(H.DG_VIEWER not in blob and 'Another release' not in blob and 'private note' not in blob)
    # C)
    ar, lb = out['artist'], out['label']
    print('C) Artist:', ar)
    print('   Label:', lb)
    results.append(ar['name'] == 'New Group (2)' and ar['members'] == [{'id': 31, 'name': 'Jo Doe', 'active': True}, {'id': 32, 'name': 'Max Roe', 'active': False}]
                   and ar['aliases'] == [{'id': 33, 'name': 'Other Name'}] and ar['urls'] == ['https://newgroup.example'] and ar['profile'] == 'Formed 1999 by [a=Jo Doe].\nActive in Berlin.'
                   and ar['namevariations'] == ['NG'] and lb['contact_info'] == 'Street 1\n10115 Berlin' and lb['parent_label'] == {'id': 1003, 'name': ''}
                   and lb['urls'] == ['https://series.example'] and lb['profile'] == 'A series.')
    pr = node(js.replace("out.artist = m.DISCOGS.pageArtist(x.artist, 3030);", "out.artist = m.DISCOGS.pageArtist(x.artist, 3031);"),
              json.dumps({**arg, 'artist': H.dsdata_of(person, 'artist')}))['artist']
    print('   Person:', pr)
    results.append(pr['realname'] == 'Johanna Doe' and pr['groups'] == [{'id': 3030, 'name': 'New Group (2)', 'active': True}] and pr['members'] == [])
    # D)
    print('D) keine Seite des Releases:', out['none'])
    results.append(out['none'] == [None, None, None, None])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
ASK = """(() => { const d = document.querySelector('#dci-overlay [data-el=ask]'); if (!d || d.hidden) return null;
  return { title: d.querySelector('h3').textContent.trim(), btns: [...d.querySelectorAll('[data-ask]')].map(b => [b.dataset.ask, b.textContent.trim()]),
    inputs: d.querySelectorAll('input, textarea, select').length, links: [...d.querySelectorAll('a')].map(a => a.href), text: d.querySelector('#dci-ask-text').textContent }; })()"""
DONE = "[...document.querySelectorAll('#dci-log li')].some(li => /Checks complete/.test(li.textContent))"
ERR = "[...document.querySelectorAll('#dci-overlay .dci-msg-error')].map(m => m.textContent.trim())"


def dg_open(ctx, access=True, pages=None):
    """A relationship editor with the companion's storage (the access: the harness' fake one, or none), Discogs' requests recorded."""
    if not access:
        H.STORE.delete(H.DG_ACCESS_KEY)
    keep = H.DG_ACCESS
    if not access:
        H.DG_ACCESS = None
    try:
        pg, errs = H.open_mb_edit(ctx, gm_xhr=True)
    finally:
        H.DG_ACCESS = keep
    pg.on('dialog', lambda d: d.accept())
    pg.wait_for_selector('#dci-open', timeout=20000)
    # (no lookups of aliases: each one a request every 2.5 s)
    pg.evaluate("() => { localStorage.setItem('dci-alias-max', '0'); localStorage.removeItem('dci-gap-last'); }")
    if pages is not None:
        pg.evaluate("(on) => on ? localStorage.setItem('dci-dg-pages', 'true') : localStorage.removeItem('dci-dg-pages')", pages)
    return pg, errs


def start(pg):
    """Opens the dashboard; waits for the question, the end of the import or an error: 'ask', 'done', 'error'."""
    pg.click('#dci-open')
    H.wait_for(pg, f"!!({ASK}) || {DONE} || ({ERR}).length > 0", 90)
    return 'ask' if pg.evaluate(ASK) else 'done' if pg.evaluate(DONE) else 'error'


def answer(pg, v):
    # ([3.265.0] S699) "This time" and "Always" are in the part folded below the line: unfolded first
    if pg.evaluate(f"!!document.querySelector('#dci-overlay [data-el=ask] [data-ask=\"{v}\"]')?.closest('[hidden]')"):
        pg.click('#dci-overlay [data-el=ask] [data-dgask-fold]')
    pg.click(f'#dci-overlay [data-el=ask] [data-ask="{v}"]')
    H.wait_for(pg, f"{DONE} || ({ERR}).length > 0 || !document.querySelector('#dci-overlay [data-el=ask]').hidden && false", 90)
    H.settle(pg, 300)


def case_dgorder3264():
    """Credits Importer 3.264.0 (milestone; collected item Z-DGAUTH, rules S695, S696): the order of the requests to Discogs, with Discogs'
    API answering only with an access (as since December 2026).
    A) With the (fake) access: the release through the API with "Authorization: Discogs token=…" (the manager's request, without the
       browser's cookies); no page of discogs.com; the log: "read through its API with your access".
    B) Without one: the API asked as before (401), then the question – "Discogs needs an access", its four answers ("Enter access" first;
       [3.265.0] S699: "Cancel" second, "This time" and "Always" in the folded part), no field for the access in it, the links to Discogs'
       settings for developers and its terms of service. "This time public": the page
       of the release, with the browser's login there – the import as with the API (the same rows); the log says so.
    C) Next import: the API not asked again (a day), the question again ("this time" only for the import) – "Cancel": an error naming the
       access, with "⚙ → Discogs access" beside it; no page read.
    D) "Always public": "Read Discogs pages" switched on (⚙ → Source pages); the next import asks nothing.
    E) The page with the login answered by Cloudflare (403): the same page without the login – the log says "without a login".
    F) Both refused: "Discogs page not readable" – two requests, no third.
    G) "Enter access": ⚙ Settings at "Source pages", its field for the token focused; the import stopped."""
    results = []
    H.DG_API_AUTH = 'auth'
    H.DG_WEB_MODE = 'dsdata'
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        # A)
        pg, errs = dg_open(ctx)
        st = start(pg)
        rows_a = pg.locator('#dci-overlay tr[data-row]').count()
        calls = list(H.DG_API_CALLS)
        gm = pg.evaluate('window.__gmDg')
        logs = pg.evaluate(LOGS)
        print('A) Ende:', st, '| Zeilen:', rows_a, '| API:', [(c[0], c[1] == H.dg_auth_header()) for c in calls], '| GM:', gm[:2], '| Seiten:', H.DG_WEB_CALLS)
        print('   Protokoll:', [x for x in logs if 'Discogs (' in x])
        results.append(st == 'done' and rows_a > 5 and calls and all(c[1] == H.dg_auth_header() for c in calls) and not H.DG_WEB_CALLS
                       and gm and all(x['auth'] and x['anonymous'] for x in gm) and any('read through its API with your access' in x for x in logs) and not errs)
        pg.close()
        # B)
        H.DG_API_CALLS.clear()
        pg, errs = dg_open(ctx, access=False)
        st = start(pg)
        ask = pg.evaluate(ASK)
        print('B) Frage:', st, ask and ask['title'], ask and ask['btns'], '| Felder:', ask and ask['inputs'], '| Links:', ask and ask['links'])
        print('   API vorher:', H.DG_API_CALLS, '| Seiten:', H.DG_WEB_CALLS)
        results.append(st == 'ask' and ask['title'] == 'Discogs needs an access' and [x[0] for x in ask['btns']] == ['settings', 'cancel', 'once', 'always']
                       and ask['btns'][0][1] == 'Enter access' and ask['btns'][2][1] == 'This time' and ask['inputs'] == 0
                       and 'https://www.discogs.com/settings/developers' in ask['links'] and any('Terms-of-Service' in x for x in ask['links'])
                       and H.DG_API_CALLS == [('/releases/1234', None)] and not H.DG_WEB_CALLS)
        answer(pg, 'once')
        rows_b = pg.locator('#dci-overlay tr[data-row]').count()
        logs = pg.evaluate(LOGS)
        print('   danach: Zeilen', rows_b, '| Seiten:', H.DG_WEB_CALLS, '| Protokoll:', [x for x in logs if 'Discogs' in x][-4:], '| Fehler:', pg.evaluate(ERR))
        results.append(rows_b == rows_a and H.DG_WEB_CALLS[:1] == [('/release/1234', False)] and pg.evaluate(DONE)
                       and any('read from its pages on discogs.com (with your login there' in x for x in logs)
                       and pg.evaluate("localStorage.getItem('dci-dg-pages')") is None and not errs)
        pg.close()
        # C)
        H.DG_API_CALLS.clear()
        H.DG_WEB_CALLS.clear()
        pg, errs = dg_open(ctx, access=False)
        st = start(pg)
        answer(pg, 'cancel')
        err = pg.evaluate(ERR)
        print('C) Frage wieder:', st, '| API:', H.DG_API_CALLS, '| Seiten:', H.DG_WEB_CALLS, '| Fehler:', err)
        go = pg.locator('#dci-overlay .dci-msg-error [data-act=dg-acc-go]').count()
        print('   mit „⚙ → Discogs access“:', go)
        results.append(st == 'ask' and not H.DG_API_CALLS and not H.DG_WEB_CALLS and err and 'Discogs needs an access' in err[0] and go == 1 and not errs)
        pg.close()
        # D)
        pg, errs = dg_open(ctx, access=False)
        st = start(pg)
        answer(pg, 'always')
        on = pg.evaluate("localStorage.getItem('dci-dg-pages')")
        pg.close()
        pg, errs = dg_open(ctx, access=False)
        st2 = start(pg)
        print('D) Schalter:', on, '| nächster Import:', st2, '| Seiten:', H.DG_WEB_CALLS)
        results.append(st == 'ask' and on == 'true' and st2 == 'done' and not errs)
        pg.close()
        # E)
        H.DG_WEB_CALLS.clear()
        H.DG_WEB_BLOCK = {'login'}
        pg, errs = dg_open(ctx, access=False)
        st = start(pg)
        logs = pg.evaluate(LOGS)
        print('E) Ende:', st, '| Seiten:', H.DG_WEB_CALLS[:3], '| Protokoll:', [x for x in logs if 'pages on discogs' in x])
        results.append(st == 'done' and H.DG_WEB_CALLS[:2] == [('/release/1234', False), ('/release/1234', True)]
                       and any('(without a login)' in x for x in logs) and not errs)
        pg.close()
        # F)
        H.DG_WEB_CALLS.clear()
        H.DG_WEB_BLOCK = {'login', 'anon'}
        pg, errs = dg_open(ctx, access=False)
        st = start(pg)
        H.settle(pg, 500)
        err = pg.evaluate(ERR)
        print('F) Ende:', st, '| Seiten:', H.DG_WEB_CALLS, '| Fehler:', err)
        results.append(st == 'error' and H.DG_WEB_CALLS == [('/release/1234', False), ('/release/1234', True)] and err and 'Discogs page not readable' in err[0]
                       and 'HTTP 403' in err[0])
        pg.close()
        # G)
        H.DG_WEB_BLOCK = set()
        pg, errs = dg_open(ctx, access=False, pages=False)
        st = start(pg)
        answer(pg, 'settings')
        H.settle(pg, 400)
        g = pg.evaluate("""[document.querySelector('[data-el=settings] .dci-set-tab[aria-selected=true], [data-el=settings] .dci-set-tab.dci-set-tab-on')?.dataset.topic || '',
          document.activeElement && document.activeElement.dataset.dgacc || '', !document.querySelector('[data-el=settings]').hidden]""")
        err = pg.evaluate(ERR)
        print('G) Einstellungen:', g, '| Fehler:', err)
        results.append(st == 'ask' and g[1:] == ['token', True] and err and not errs)
        pg.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_dgrejected3264():
    """Credits Importer 3.264.0 (collected item Z-DGAUTH, rule S695, H2): an access Discogs rejects (401). The import says so – a message
    "Discogs rejected your access" with "Check it" (⚙ → Source pages), the log a warning – and goes on as without one: the question,
    titled "Discogs rejected your access". "This time public": the page. The API not asked again with it on this page."""
    results = []
    H.DG_API_AUTH = 'auth'
    H.DG_WEB_MODE = 'dsdata'
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = dg_open(ctx)
        # (after the companion's first start, which empties the shared storage of the harness)
        pg.evaluate("GM_setValue('dci-discogs-access', JSON.stringify({ token: 'TESTONLYwrongFakeToken0000' }))")
        st = start(pg)
        ask = pg.evaluate(ASK)
        print('A) Frage:', st, ask and ask['title'], '| API:', [(c[0], bool(c[1])) for c in H.DG_API_CALLS])
        results.append(st == 'ask' and ask['title'] == 'Discogs rejected your access' and [(c[0], bool(c[1])) for c in H.DG_API_CALLS] == [('/releases/1234', True)])
        answer(pg, 'once')
        logs = pg.evaluate(LOGS)
        msgs = pg.evaluate("[...document.querySelectorAll('#dci-overlay .dci-msg')].map(m => m.textContent.trim())")
        print('B) Protokoll:', [x for x in logs if 'Discogs' in x][-3:], '| Nachrichten:', msgs, '| Seiten:', H.DG_WEB_CALLS)
        results.append(pg.evaluate(DONE) and any('Discogs rejected your access' in x for x in logs) and H.DG_WEB_CALLS[:1] == [('/release/1234', False)]
                       and len(H.DG_API_CALLS) == 1 and not errs)
        pg.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


SET = "[data-el=settings]"
STATE = "document.querySelector('[data-el=dg-acc-state]') && document.querySelector('[data-el=dg-acc-state]').textContent"
MSG = "document.querySelector('[data-el=dg-acc-msg]') && document.querySelector('[data-el=dg-acc-msg]').textContent"
GMACC = "window.GM_getValue('dci-discogs-access', null)"


def case_dgsettings3264():
    """Credits Importer 3.264.0 (collected item Z-DGAUTH, rule S695): ⚙ Settings → Source pages, "Discogs access".
    A) The access of the harness: "Token entered (hidden)" – three masked fields (password), empty; the token nowhere in the settings.
    B) "Check": one request with it to the API – "Discogs accepts it", the state says when.
    C) "Remove": none entered, the manager's storage empty, nothing of it in localStorage.
    D) A key and its secret typed: leaving a field draws nothing anew (the text stays); "Save": kept by the manager (not in localStorage), the
       fields empty again, "Key and secret entered (hidden)"; checked at once – Discogs rejects them here: said, and in the state.
    E) A token that is none ("abc def") and Enter: "nothing saved", the access as it was. A token and Enter: saved, accepted.
    F) "Read Discogs pages (not recommended)": off by default, its terms of service below it; switched on: stored (a setting, profiles).
    G) The companion's switches below it (without the companion: its line under "Companion")."""
    results = []
    H.DG_API_AUTH = 'auth'
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = dg_open(ctx)
        start(pg)
        H.open_settings(pg, 'discogs')
        # A)
        a = pg.evaluate(f"""[{STATE}, [...document.querySelectorAll('[data-dgacc]')].map(i => [i.dataset.dgacc, i.type, i.value, i.placeholder]),
          document.querySelector('{SET}').innerHTML.includes('{FAKE}')]""")
        print('A)', a)
        results.append(a[0] == 'Token entered (hidden).' and [x[:3] for x in a[1]] == [['token', 'password', ''], ['key', 'password', ''], ['secret', 'password', '']]
                       and a[1][0][3] == '••••••••' and not a[2])
        # B)
        H.DG_API_CALLS.clear()
        pg.click('[data-act=dg-acc-check]')
        H.wait_for(pg, f"/accepts|rejected|answer/.test({MSG} || '')", 20)
        bb = [pg.evaluate(MSG), pg.evaluate(STATE), list(H.DG_API_CALLS)]
        print('B)', bb)
        results.append(bb[0] == 'Discogs accepts it.' and 'Discogs accepts it.' in bb[1] and bb[2] == [('/releases/1', H.dg_auth_header())])
        # C)
        pg.click('[data-act=dg-acc-remove]')
        H.settle(pg, 300)
        c = [pg.evaluate(STATE), pg.evaluate(GMACC), pg.evaluate("JSON.stringify(Object.assign({}, localStorage)).includes('TESTONLY')")]
        print('C)', c)
        results.append(c[0] == 'None entered.' and not c[1] and not c[2])
        # D)
        pg.fill('[data-dgacc=key]', 'TESTONLYfakeKey00001')
        pg.fill('[data-dgacc=secret]', 'TESTONLYfakeSecret0000000000001')
        pg.click('[data-dgacc=key]')
        pg.keyboard.press('Tab')
        H.settle(pg, 300)
        kept = pg.evaluate("[document.querySelector('[data-dgacc=key]').value, document.querySelector('[data-dgacc=secret]').value]")
        H.DG_API_CALLS.clear()
        pg.click('[data-act=dg-acc-save]')
        H.wait_for(pg, f"/accepts|rejected|answer/.test({MSG} || '')", 20)
        d = [kept, pg.evaluate(GMACC), pg.evaluate("[...document.querySelectorAll('[data-dgacc]')].map(i => i.value)"), pg.evaluate(STATE), pg.evaluate(MSG), list(H.DG_API_CALLS),
             pg.evaluate("JSON.stringify(Object.assign({}, localStorage)).includes('TESTONLY')")]
        print('D)', d)
        results.append(d[0] == ['TESTONLYfakeKey00001', 'TESTONLYfakeSecret0000000000001'] and json.loads(d[1]) == {'key': 'TESTONLYfakeKey00001', 'secret': 'TESTONLYfakeSecret0000000000001'}
                       and d[2] == ['', '', ''] and d[3].startswith('Key and secret entered (hidden).') and 'rejected' in d[3] and d[4] == 'Discogs rejected it (HTTP 401).'
                       and d[5] == [('/releases/1', 'Discogs key=TESTONLYfakeKey00001, secret=TESTONLYfakeSecret0000000000001')] and not d[6])
        # E)
        pg.fill('[data-dgacc=token]', 'abc def')
        pg.press('[data-dgacc=token]', 'Enter')
        H.settle(pg, 300)
        e1 = [pg.evaluate(MSG), json.loads(pg.evaluate(GMACC))]
        pg.fill('[data-dgacc=token]', FAKE)
        pg.press('[data-dgacc=token]', 'Enter')
        H.wait_for(pg, f"/accepts|rejected|answer/.test({MSG} || '')", 20)
        e2 = [pg.evaluate(MSG), json.loads(pg.evaluate(GMACC)), pg.evaluate(STATE)]
        print('E)', e1, e2)
        results.append(e1[0].startswith('Neither a token nor a key') and 'key' in e1[1] and e2[0] == 'Discogs accepts it.' and e2[1] == {'token': FAKE}
                       and e2[2].startswith('Token entered (hidden).'))
        # F)
        f0 = pg.evaluate("[document.querySelector('input[data-set=dg-pages]').checked, document.querySelector('input[data-set=dg-pages]').closest('.dci-set-row').nextElementSibling.textContent]")
        pg.click('input[data-set=dg-pages]')
        H.settle(pg, 300)
        f1 = pg.evaluate("[localStorage.getItem('dci-dg-pages'), document.querySelector('input[data-set=dg-pages]').checked]")
        print('F)', f0, f1)
        results.append(f0[0] is False and 'terms of service' in f0[1] and f1 == ['true', True])
        # G)
        g = pg.evaluate(f"[...document.querySelectorAll('{SET} h4.dci-set-h')].map(h => h.textContent)")
        print('G)', g)
        results.append(g[:2] == ['Discogs access', 'Navigation'] and not errs)
        pg.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_dgconn3264():
    """Credits Importer 3.264.0 (collected item Z-DGAUTH, rule S695): ⚙ Settings → ⓘ Connections, the row of Discogs: its terms of service
    (reading its pages automatically is forbidden) with their link; "How to get an access" with the steps in its tooltip (both addresses of
    Discogs: its settings for developers, its documentation of the authentication) and both links; "⚙ → Discogs access" opens the field of
    the token. Its permissions name GM_getValue / GM_setValue; the managers' row too."""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = dg_open(ctx)
        start(pg)
        H.open_settings(pg, 'connections')
        row = pg.evaluate("""(() => { const r = document.querySelector('tr[data-conn=X002]'); const g = r.querySelector('.dci-conn-guide');
          return { text: r.querySelector('.dci-conn-dg').textContent.replace(/\\s+/g, ' ').trim(), links: [...r.querySelectorAll('.dci-conn-dg a')].map(a => a.href),
            tip: g.getAttribute('title') || g.dataset.dciTip || '', perms: r.querySelector('code').textContent,
            mgr: document.querySelector('tr[data-conn=X008] code').textContent }; })()""")
        print('A)', row)
        results.append('terms of service forbid reading its pages automatically' in row['text']
                       and row['links'] == ['https://support.discogs.com/hc/en-us/articles/360009334333-Terms-of-Service', 'https://www.discogs.com/settings/developers',
                                            'https://www.discogs.com/developers#page:authentication']
                       and 'https://www.discogs.com/settings/developers' in row['tip'] and 'https://www.discogs.com/developers#page:authentication' in row['tip']
                       and 'Create an Application' in row['tip'] and 'GM_getValue / GM_setValue' in row['perms'] and 'GM_getValue / GM_setValue' in row['mgr'])
        pg.click('tr[data-conn=X002] [data-act=dg-acc-go]')
        H.settle(pg, 400)
        bb = pg.evaluate("[document.activeElement && document.activeElement.dataset.dgacc || '', !!document.querySelector('[data-el=settings] .dci-set-tab[data-topic=discogs][aria-selected=true]')]")
        print('B) ⚙ → Discogs access:', bb)
        results.append(bb == ['token', True] and not errs)
        pg.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_dggap3264():
    """Credits Importer 3.264.0 (collected item Z-DGAUTH, rule S697): the line of the release page with Discogs answering only with an access.
    A) No access, the pages not allowed: for everyone (no developer mode) "Discogs access needed …" below the title, with the link to Discogs'
       settings for developers; ✕ hides it for 30 days – loaded again: no line.
    B) "Read Discogs pages" on: the line counts the credits of the page of the release (as with the API).
    C) Discogs saying no (429): developer mode names why – "(too many requests, HTTP 429)".
    D) What 3.263.0 and before kept of Discogs saying no is forgotten once: the release asked again."""
    REL = H.REL
    results = []
    H.DG_API_AUTH = 'auth'
    H.DG_WEB_MODE = 'dsdata'
    NEED = """(() => { const b = document.querySelector('.dci-gapneed'); return b ? { need: b.dataset.need, text: b.querySelector('[data-gap-text]').textContent,
      link: (b.querySelector('a') || {}).href || '', after: document.querySelector('#content h1').nextElementSibling === b } : null; })()"""
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pr, errs = H.open_mb_any(ctx, f'https://musicbrainz.org/release/{REL}')
        H.wait_for(pr, "!!document.querySelector('.dci-gapneed')", 30)
        a = pr.evaluate(NEED)
        print('A)', a, '| API:', H.DG_API_CALLS, '| Seiten:', H.DG_WEB_CALLS)
        ok_a = a and a['need'] == 'need' and a['text'].startswith('Discogs access needed:') and a['link'] == 'https://www.discogs.com/settings/developers' and a['after'] \
            and not H.DG_WEB_CALLS
        pr.click('.dci-gapneed [data-gap=close]')
        H.settle(pr, 200)
        pr.reload()
        H.settle(pr, 3000)
        hid = [pr.locator('.dci-gapneed').count(), pr.locator('.dci-gapline').count(), bool(pr.evaluate("localStorage.getItem('dci-gap-need-hide')"))]
        print('   ✕, neu geladen:', hid)
        results.append(bool(ok_a) and hid == [0, 0, True])
        # B)
        pr.evaluate("localStorage.setItem('dci-dg-pages', 'true'); localStorage.removeItem('dci-gap-last')")
        pr.reload()
        H.wait_for(pr, "!!document.querySelector('.dci-gapline:not(.dci-gapneed)')", 30)
        bb = pr.evaluate("document.querySelector('.dci-gapline span').textContent")
        print('B)', bb, '| Seiten:', H.DG_WEB_CALLS)
        results.append(bb.startswith('Discogs: about ') and ('/release/1234', False) in H.DG_WEB_CALLS)
        # C)
        pr.evaluate("Object.keys(localStorage).filter(k => k.startsWith('dci-gap:')).forEach(k => localStorage.removeItem(k)); localStorage.removeItem('dci-dg-pages');"
                    " localStorage.removeItem('dci-dg-open-no'); localStorage.setItem('dci-dev', 'true'); localStorage.setItem('dci-gap-why', 'true')")
        H.DG_API_AUTH = None
        H.DG_API_STATUS['/releases/1234'] = 429
        pr.reload()
        H.wait_for(pr, "!!document.querySelector('.dci-gapwhy[data-why=dgFailed]')", 30)
        c = pr.evaluate("[document.querySelector('.dci-gapwhy').textContent, JSON.parse(localStorage.getItem('dci-gap:' + location.pathname.split('/')[2]) || 'null')]")
        print('C)', c)
        results.append('(too many requests, HTTP 429)' in c[0] and c[1] and c[1].get('failStatus') == 429 and c[1].get('failWhy') == 'limit')
        # D)
        del H.DG_API_STATUS['/releases/1234']
        pr.evaluate("localStorage.removeItem('dci-gap-v264'); localStorage.removeItem('dci-dev')")
        pr.reload()
        H.wait_for(pr, "!!document.querySelector('.dci-gapline')", 30)
        d = pr.evaluate("[localStorage.getItem('dci-gap-v264'), document.querySelector('.dci-gapline span').textContent]")
        print('D)', d)
        results.append(d[0] == 'true' and d[1].startswith('Discogs: about ') and not errs)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_setdetails3264():
    """Credits Importer 3.264.0 (collected item Z-SETDETAILS, rule S698): "▸ Details" in ⚙ Settings → MusicBrainz opens and stays open (until
    3.263.0 the settings were drawn anew after the click and it closed at once) – after 0.6 s, and after a switch of another tab was used
    (the settings drawn anew). Switched off: as before (closed again)."""
    results = []
    DET = "[...document.querySelectorAll('[data-el=settings] details')].map(d => d.open)"
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        for off in (False, True):
            pg, errs = dg_open(ctx)
            if off:
                pg.evaluate("localStorage.setItem('dci-rules-off', JSON.stringify(['S698']))")
            start(pg)
            H.open_settings(pg, 'musicbrainz')
            pg.locator('[data-el=settings] details summary').nth(1).click()
            H.settle(pg, 600)
            a = pg.evaluate(DET)
            # a switch of the dashboard (drawn anew): the log's visibility in the footer
            pg.evaluate("document.querySelector('[data-el=settings] .dci-set-tab[data-topic=musicbrainz]').click()")
            H.settle(pg, 400)
            bb = pg.evaluate(DET)
            print('aus' if off else 'an', '– nach 0,6 s:', a[:3], '| neu gezeichnet:', bb[:3])
            if off:
                results.append(a[1] is False)
            else:
                results.append(a[1] is True and bb[1] is True and a.count(True) == 1 and not errs)
            pg.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def export_profiles(pg, tick=False):
    """⚙ → Profiles: "Export" (with "Export my Discogs access too" ticked or not) – the file's text, the box afterwards."""
    H.open_settings(pg, 'profiles')
    if not pg.locator('[data-el=settings] [data-act=profile-export]:not([disabled])').count():
        pg.click('[data-el=settings] [data-act=profile-new]')
        H.settle(pg, 300)
    warn = None
    if tick:
        pg.click('[data-el=settings] input[data-f=prof-exp-access]')
        H.settle(pg, 300)
        warn = pg.evaluate("document.querySelector('[data-el=prof-exp-warn]') && document.querySelector('[data-el=prof-exp-warn]').textContent")
    with pg.expect_download() as dl:
        pg.click('[data-el=settings] [data-act=profile-export]')
    text = open(dl.value.path(), encoding='utf-8').read()
    H.settle(pg, 300)
    box = pg.evaluate("(() => { const b = document.querySelector('[data-el=settings] input[data-f=prof-exp-access]'); return b ? b.checked : null; })()")
    return text, dl.value.suggested_filename, warn, box


def case_dgprofile3264():
    """Credits Importer 3.264.0 (collected item Z-DGAUTH, rule S695): profiles and the Discogs access.
    A) "Read Discogs pages" is a setting of the profiles (its key in the profile); the access never is.
    B) Export without "Export my Discogs access too": no access in the file.
    C) Ticked: its warning ("… do not pass it on"); the file ("…-with-discogs-access.json") holds the access once; the box off again at once.
    D) Import of that file: asked first – "No": the access stays as it is; again, "Take it": taken (kept by the manager, not in localStorage)."""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = dg_open(ctx)
        start(pg)
        # A, B) (the switch used as a user does: kept in the active profile)
        H.open_settings(pg, 'discogs')
        pg.click('[data-el=settings] input[data-set=dg-pages]')
        H.settle(pg, 300)
        text, name, _, _ = export_profiles(pg)
        data = json.loads(text)
        vals = data['profiles'][0]['values']
        print('A) Profil:', {k: v for k, v in vals.items() if 'dg' in k or 'discogs' in k}, '| B) Datei:', name, '| Zugang darin:', FAKE in text, 'discogsAccess' in data)
        results.append(vals.get('dci-dg-pages') == 'true' and not any('access' in k for k in vals) and FAKE not in text and 'discogsAccess' not in data)
        # C)
        text, name, warn, box = export_profiles(pg, tick=True)
        data = json.loads(text)
        print('C) Datei:', name, '| Warnung:', warn, '| Zugang:', data.get('discogsAccess'), text.count(FAKE), '| Haken danach:', box)
        results.append(name.endswith('-with-discogs-access.json') and warn == '⚠ The file then contains your Discogs access – do not pass it on.'
                       and data.get('discogsAccess') == {'token': FAKE} and text.count(FAKE) == 1 and box is False)
        # D)
        other = dict(data, discogsAccess={'token': 'TESTONLYotherFakeToken0001'})
        path = str(H.ROOT / 'smoke' / '.dg-profile-test.json')
        open(path, 'w', encoding='utf-8').write(json.dumps(other))
        try:
            got = []
            for yes in (False, True):
                pg.set_input_files('[data-el=settings] [data-profiles-import]', path)
                H.wait_for(pg, f"!!({ASK})", 10)
                ask = pg.evaluate(ASK)
                pg.click(f'#dci-overlay [data-el=ask] [data-ask="{"yes" if yes else "no"}"]')
                H.settle(pg, 300)
                got.append([ask['title'], json.loads(pg.evaluate(GMACC))])
        finally:
            import os
            os.remove(path)
        print('D)', got, '| localStorage:', pg.evaluate("JSON.stringify(Object.assign({}, localStorage)).includes('TESTONLY')"))
        results.append(got == [['Take the Discogs access?', {'token': FAKE}], ['Take the Discogs access?', {'token': 'TESTONLYotherFakeToken0001'}]]
                       and not pg.evaluate("JSON.stringify(Object.assign({}, localStorage)).includes('TESTONLY')") and not errs)
        pg.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


IDB_DUMP = """async () => {
  const names = (indexedDB.databases ? (await indexedDB.databases()).map(d => d.name) : ['dci-stats']).filter(Boolean);
  const out = {};
  for (const name of names) {
    const db = await new Promise((res, rej) => { const r = indexedDB.open(name); r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error); });
    for (const st of [...db.objectStoreNames]) {
      out[name + '/' + st] = await new Promise((res) => { const r = db.transaction(st).objectStore(st).getAll(); r.onsuccess = () => res(r.result); r.onerror = () => res(null); });
    }
    db.close();
  }
  return JSON.stringify(out);
}"""


def case_dgprivacy3264():
    """Credits Importer 3.264.0 (collected item Z-DGAUTH, rules S695, S696): the privacy test of the Discogs access – a clearly fake access
    (TESTONLY…) and an invented user signed in on discogs.com (in the data of its pages, as Discogs has it: viewer, collection, reviews) are
    never where they must not be. Two imports: through the API with the access; from the page (the access rejected, "This time public").
    A) Not in the log (shown and kept), not in localStorage or sessionStorage, not in the statistics (IndexedDB), not in the console.
    B) Not in the edit note: its source the plain address of the release (https://www.discogs.com/release/1234 – not the page's address, no
       access, no login).
    C) Not in a request to another host: the access only to api.discogs.com (in its header), the user nowhere.
    D) Not on the dashboard: the fields of the access empty (masked), the access not in its HTML.
    E) Not in an export of the profiles without "Export my Discogs access too" – with it: only there."""
    results = []
    H.DG_API_AUTH = 'auth'
    H.DG_WEB_MODE = 'dsdata'
    secrets = [FAKE, H.DG_VIEWER]
    reqs = []
    console = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        ctx.on('request', lambda r: reqs.append((r.url, json.dumps(r.headers), r.post_data or '')))
        found = {}

        def look(pg, where):
            # the log (shown and kept), both storages, the statistics, the console
            blobs = {'log': pg.evaluate(f"({LOGS}).join('\\n')"), 'localStorage': pg.evaluate("JSON.stringify(Object.assign({}, localStorage))"),
                     'sessionStorage': pg.evaluate("JSON.stringify(Object.assign({}, sessionStorage))"), 'statistics': pg.evaluate(IDB_DUMP),
                     'console': '\n'.join(console), 'dashboard': pg.evaluate("document.querySelector('#dci-overlay').outerHTML")}
            for k, v in blobs.items():
                hits = [x for x in secrets if x in v]
                if hits:
                    found.setdefault(f'{where}: {k}', hits)

        # 1) through the API with the access
        pg, errs = dg_open(ctx)
        pg.on('console', lambda m: console.append(m.text))
        start(pg)
        H.stage_click(pg, least=2500)
        pg.evaluate("document.querySelectorAll('.dci-subdlg button').forEach(b => { if (/^no$|nein|not now/i.test(b.textContent.trim())) b.click(); })")
        note1 = pg.evaluate("document.getElementById('edit-note-text').value")
        look(pg, 'API')
        text0, _, _, _ = export_profiles(pg)
        H.open_settings(pg, 'discogs')
        fields = pg.evaluate("[...document.querySelectorAll('[data-dgacc]')].map(i => i.value)")
        look(pg, 'API, settings')
        pg.close()
        # 2) the page of the release: the access rejected (Discogs' API takes another one), "This time public"
        keep = H.DG_ACCESS
        H.DG_ACCESS = {'token': 'TESTONLYanotherFakeToken0000'}
        try:
            pg, errs2 = dg_open(ctx)
        finally:
            H.DG_ACCESS = keep
        pg.on('console', lambda m: console.append(m.text))
        pg.evaluate(f"GM_setValue('dci-discogs-access', JSON.stringify({{ token: '{FAKE}' }}))")
        H.DG_ACCESS = {'token': 'TESTONLYanotherFakeToken0000'}  # (what the API takes now: the access of the page is rejected)
        st = start(pg)
        answer(pg, 'once')
        H.DG_ACCESS = keep
        H.stage_click(pg, least=2500)
        pg.evaluate("document.querySelectorAll('.dci-subdlg button').forEach(b => { if (/^no$|nein|not now/i.test(b.textContent.trim())) b.click(); })")
        note2 = pg.evaluate("document.getElementById('edit-note-text').value")
        look(pg, 'page')
        text1, _, _, _ = export_profiles(pg)
        text2, _, _, _ = export_profiles(pg, tick=True)
        pg.close()
        # A, D)
        print('A/D) gefunden:', found or 'nichts', '| Felder:', fields, '| Seite gelesen:', st, H.DG_WEB_CALLS[:1])
        results.append(not found and fields == ['', '', ''] and st == 'ask' and H.DG_WEB_CALLS[:1] == [('/release/1234', False)])
        # B)
        src = [[l for l in n.splitlines() if l.startswith('Source')] for n in (note1, note2)]
        print('B) Quelle der Edit Note:', src, '| geheim darin:', [x for x in secrets if x in note1 + note2])
        results.append(src == [['Source: https://www.discogs.com/release/1234']] * 2 and not any(x in note1 + note2 for x in secrets))
        # C)
        # (the harness' own server of the manager's storage – GM_setValue in a real manager is no request – is not counted)
        store = f'http://127.0.0.1:{H.PORT}/'
        bad = [(u[:80], [x for x in secrets if x in u + h + d]) for u, h, d in reqs
               if any(x in u + h + d for x in secrets) and not u.startswith(store) and not (u.startswith('https://api.discogs.com/') and H.DG_VIEWER not in u + h + d)]
        to_api = [u for u, h, d in reqs if FAKE in h and u.startswith('https://api.discogs.com/')]
        print('C) Anfragen mit Geheimem anderswohin:', bad or 'keine', '| mit dem Zugang an die API:', len(to_api), '| Anfragen:', len(reqs))
        results.append(not bad and len(to_api) == 2)
        # E)
        print('E) Export ohne Haken:', [x in text0 + text1 for x in secrets], '| mit:', text2.count(FAKE), H.DG_VIEWER in text2)
        results.append(not any(x in text0 + text1 for x in secrets) and text2.count(FAKE) == 1 and H.DG_VIEWER not in text2 and not errs and not errs2)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


DGASK = """(() => { const d = document.querySelector('#dci-overlay [data-el=ask]'); const p = d && !d.hidden && d.querySelector('.dci-dgask'); if (!p) return null;
  const cs = (el, k) => el ? getComputedStyle(el)[k] : null; const vis = (el) => !!(el && el.offsetParent !== null);
  const main = p.querySelector('.dci-dgask-main'); const fold = p.querySelector('[data-dgask-fold]'); const box = p.querySelector('.dci-dgask-pages');
  return { kind: p.dataset.dgask, title: p.querySelector('h3').textContent.trim(), key: vis(p.querySelector('.dci-dgask-key svg')), text: p.querySelector('#dci-ask-text').textContent,
    main: [main.dataset.ask, main.textContent.trim(), cs(main, 'backgroundColor'), cs(main, 'color')], quiet: [...p.querySelectorAll('.dci-dgask-quiet')].map(b => [b.dataset.ask, b.textContent.trim()]),
    how: [...p.querySelectorAll('a.dci-dgask-how')].map(a => [a.textContent.trim(), a.href, a.target]), fold: [fold.getAttribute('aria-expanded'), fold.textContent.replace(/\\s+/g, ' ').trim()],
    open: vis(box), boxText: box.textContent.replace(/\\s+/g, ' ').trim(), boxColors: [cs(box, 'backgroundColor'), cs(box, 'borderTopColor')],
    pg: [...box.querySelectorAll('[data-ask]')].map(b => [b.dataset.ask, b.textContent.trim(), vis(b), !!b.title]), terms: [...box.querySelectorAll('a')].map(a => a.href),
    focus: document.activeElement && (document.activeElement.dataset.ask || document.activeElement.dataset.dgaskFold !== undefined && 'fold' || document.activeElement.className) }; })()"""
TABS = """(n) => { const out = []; for (let i = 0; i < n; i++) { document.activeElement.dispatchEvent(new KeyboardEvent('keydown', { key: 'Tab', bubbles: true }));
  const a = document.activeElement; out.push(a.dataset.ask || (a.dataset.dgaskFold !== undefined ? 'fold' : a.tagName === 'A' ? 'link' : a.tagName)); } return out; }"""


def case_dgask3265():
    """Credits Importer 3.265.0 (collected item Z-DGASKUI, rule S699): the question of Discogs in its own look (mockup B).
    A) Without an access: "Discogs needs an access" beside a key in a round chip; one sentence (only your own access – a token, or key
       and secret –, it stays in your userscript manager and goes only to api.discogs.com); "Enter access" filled in MB purple with white
       text and focused, "Cancel" quiet, the link "How to get an access" to Discogs' settings for developers (a new tab); below a line
       "Continue without an access (not recommended)" – folded: "This time" and "Always" not shown, Tab goes round the four shown.
    B) Unfolded: the yellow box (the suggestions' yellow, their amber line) – the public pages of discogs.com, with the login there first,
       then without, Discogs' terms of service forbid reading them automatically (linked) –, "This time" and "Always" (each with its
       tooltip), in the round of Tab too; folded again: hidden again. "This time": the page of the release read, the import done.
    C) The next import: the question folded again (each time it opens). Esc: "Cancel" (an error naming the access, no page read).
    D) An access Discogs rejected: "Discogs rejected your access", "Check access" – ⚙ Settings at "Source pages", its "Check" focused.
    E) S699 off: the question as in 3.264.0 – four buttons in a row ("Enter access", "This time public …", "Always public …", "Cancel")."""
    results = []
    H.DG_API_AUTH = 'auth'
    H.DG_WEB_MODE = 'dsdata'
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        # A)
        pg, errs = dg_open(ctx, access=False, pages=False)
        st = start(pg)
        a = pg.evaluate(DGASK)
        tabs = pg.evaluate(TABS, 5)
        print('A)', st, a and {k: a[k] for k in ('kind', 'title', 'key', 'main', 'quiet', 'how', 'fold', 'open', 'pg', 'focus')})
        print('   Text:', a and a['text'], '| Tab:', tabs)
        results.append(st == 'ask' and a and a['kind'] == 'none' and a['title'] == 'Discogs needs an access' and a['key']
                       and 'only with your own access – a token, or key and secret' in a['text'] and 'goes only to api.discogs.com' in a['text']
                       and a['main'] == ['settings', 'Enter access', 'rgb(75, 69, 133)', 'rgb(255, 255, 255)'] and a['quiet'] == [['cancel', 'Cancel']]
                       and a['how'] == [['How to get an access', 'https://www.discogs.com/settings/developers', '_blank']]
                       and a['fold'] == ['false', 'Continue without an access (not recommended)'] and not a['open'] and [x[2] for x in a['pg']] == [False, False]
                       and a['focus'] == 'settings' and tabs == ['cancel', 'link', 'fold', 'settings', 'cancel'])
        # B)
        pg.click('#dci-overlay [data-dgask-fold]')
        H.settle(pg, 150)
        b1 = pg.evaluate(DGASK)
        pg.focus('#dci-overlay .dci-dgask-main')
        tabs = pg.evaluate(TABS, 6)
        pg.click('#dci-overlay [data-dgask-fold]')
        H.settle(pg, 150)
        b2 = pg.evaluate(DGASK)
        print('B) auf:', b1 and [b1['fold'][0], b1['open'], b1['boxText'], b1['boxColors'], b1['pg'], b1['terms']], '| Tab:', tabs, '| zu:', b2 and [b2['fold'][0], b2['open']])
        results.append(b1 and b1['fold'][0] == 'true' and b1['open'] and 'Reads the public pages of discogs.com instead – first with your login there, then without.' in b1['boxText']
                       and 'terms of service forbid reading them automatically' in b1['boxText'] and b1['boxColors'] == ['rgb(255, 248, 219)', 'rgb(224, 165, 38)']
                       and [x[:3] for x in b1['pg']] == [['once', 'This time', True], ['always', 'Always', True]] and all(x[3] for x in b1['pg'])
                       and any('Terms-of-Service' in x for x in b1['terms']) and tabs == ['cancel', 'link', 'fold', 'link', 'once', 'always']
                       and b2 and b2['fold'][0] == 'false' and not b2['open'])
        answer(pg, 'once')
        logs = pg.evaluate(LOGS)
        print('   „This time“: Seiten', H.DG_WEB_CALLS[:1], '| fertig:', pg.evaluate(DONE))
        results.append(pg.evaluate(DONE) and H.DG_WEB_CALLS[:1] == [('/release/1234', False)] and any('read from its pages on discogs.com' in x for x in logs) and not errs)
        pg.close()
        # C)
        H.DG_WEB_CALLS.clear()
        pg, errs = dg_open(ctx, access=False, pages=False)
        st = start(pg)
        c = pg.evaluate(DGASK)
        pg.keyboard.press('Escape')
        H.settle(pg, 500)
        err = pg.evaluate(ERR)
        print('C) wieder zu:', st, c and [c['fold'][0], c['open']], '| Esc:', err, '| Seiten:', H.DG_WEB_CALLS)
        results.append(st == 'ask' and c and c['fold'][0] == 'false' and not c['open'] and err and 'Discogs needs an access' in err[0] and not H.DG_WEB_CALLS and not errs)
        pg.close()
        # D)
        pg, errs = dg_open(ctx)
        pg.evaluate("GM_setValue('dci-discogs-access', JSON.stringify({ token: 'TESTONLYwrongFakeToken0000' }))")
        st = start(pg)
        d = pg.evaluate(DGASK)
        pg.click('#dci-overlay .dci-dgask-main')
        H.settle(pg, 500)
        g = pg.evaluate("""[document.querySelector('[data-el=settings] .dci-set-tab[aria-selected=true]')?.dataset.topic || '', document.activeElement && document.activeElement.dataset.act || '',
          !document.querySelector('[data-el=settings]').hidden]""")
        print('D) abgelehnt:', st, d and [d['kind'], d['title'], d['main'][:2]], d and d['text'], '| Einstellungen:', g)
        results.append(st == 'ask' and d and d['kind'] == 'rejected' and d['title'] == 'Discogs rejected your access' and d['main'][:2] == ['settings', 'Check access']
                       and 'did not accept the access entered in ⚙ Settings → Source pages' in d['text'] and g == ['discogs', 'dg-acc-check', True] and not errs)
        pg.close()
        # E)
        H.RULES_OFF = ['S699']
        try:
            pg, errs = dg_open(ctx, access=False, pages=False)
            st = start(pg)
            e = pg.evaluate(ASK)
            new = pg.evaluate("!!document.querySelector('#dci-overlay .dci-dgask')")
        finally:
            H.RULES_OFF = []
        print('E) aus:', st, e and e['btns'], '| neues Aussehen:', new)
        results.append(st == 'ask' and e and [x[0] for x in e['btns']] == ['settings', 'once', 'always', 'cancel'] and e['btns'][1][1] == 'This time public (not recommended)' and not new and not errs)
        pg.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


LOGOS = """(() => { const o = document.getElementById('dci-overlay'); const h = o.querySelector('#dci-title'); const r = (el) => el ? Math.round(el.getBoundingClientRect().width) : 0;
  const logo = (el) => { const s = el && el.querySelector('svg.dci-logo'); return s ? [s.querySelector('rect').getAttribute('fill'), r(s), s.getAttribute('aria-hidden')] : null; };
  const badge = o.querySelector('.dci-sync-badge');
  return { title: logo(h), full: [h.querySelector('.dci-title-full').textContent, r(h.querySelector('.dci-title-full'))], ci: !!h.querySelector('.dci-title-short'), tip: h.title,
    badge: badge ? [logo(badge), badge.textContent.replace(/\\s+/g, ' ').trim()] : null, one: !!o.querySelector('.dci-head.dci-head-one'),
    all: o.querySelectorAll('svg.dci-logo').length }; })()"""


def case_logos3265():
    """Credits Importer 3.265.0 (collected item Z-LOGO, rule S700): the logos of the script and of the companion.
    A) The head in one line (S564): the importer's logo (MB purple) instead of "CI" – the name still in the tooltip and for screen readers
       (hidden, 1 px); the companion's logo (MB orange) in the badge "Companion"; both only pictures (aria-hidden).
    B) ⚙ Settings → Source pages: the companion's logo at the heading of its part.
    C) The head in two lines (S564 off): the logo before the title "Credits Importer", shown.
    D) S700 off: no logo – "CI" in the one line, the badge without one.
    E) The Discogs tab of the companion: no logo there."""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        for off in ([], ['S564'], ['S700']):
            H.RULES_OFF = off
            try:
                ctx = H.new_context(b)
                dg, dgerr = H.open_discogs(ctx)
                H.settle(dg, 800)
                pg, errs = dg_open(ctx)
                st = start(pg)
                H.wait_for(pg, "document.querySelector('[data-el=sync]').textContent.includes('connected')", 20)
                a = pg.evaluate(LOGOS)
                H.open_settings(pg, 'discogs')
                H.settle(pg, 300)
                sett = pg.evaluate("""[...document.querySelectorAll('[data-el=settings] h4.dci-set-h')].filter(h => h.querySelector('svg.dci-logo')).map(h => [h.dataset.el, h.textContent.trim(),
                  h.querySelector('svg.dci-logo rect').getAttribute('fill')])""")
                on_dg = dg.evaluate("document.querySelectorAll('svg.dci-logo, .dci-logo').length")
            finally:
                H.RULES_OFF = []
            print(off or 'an', st, a, '| Einstellungen:', sett, '| auf Discogs:', on_dg)
            if not off:
                results.append(st == 'done' and a['one'] and a['title'] == ['#4b4585', 22, 'true'] and not a['ci'] and a['full'] == ['Credits Importer', 1] and a['tip'] == 'Credits Importer'
                               and a['badge'] and a['badge'][0] == ['#eb743b', 16, 'true'] and a['badge'][1].endswith('Companion') and sett == [['set-nav', 'Navigation', '#eb743b']]
                               and on_dg == 0 and not errs)
            elif off == ['S564']:
                results.append(st == 'done' and not a['one'] and a['title'] == ['#4b4585', 24, 'true'] and a['full'][0] == 'Credits Importer' and a['full'][1] > 60 and not a['ci']
                               and a['badge'] is None and sett == [['set-nav', 'Navigation', '#eb743b']] and not errs)
            else:
                results.append(st == 'done' and a['one'] and a['title'] is None and a['ci'] and a['badge'] and a['badge'][0] is None and a['all'] == 0 and sett == [] and not errs)
            ctx.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


MBMARKS = """(() => { const o = document.getElementById('dci-overlay'); const links = [...o.querySelectorAll('a.dci-mblink')];
  const first = (a) => { const f = a.firstElementChild; return f ? (f.matches('img.dci-mbico') ? ['logo', f.getAttribute('src').slice(0, 40), f.alt] : f.matches('.dci-src-mb') ? ['badge', f.textContent] : ['other', f.className]) : ['none']; };
  const btn = o.querySelector('[data-act=manual-open] .dci-me-mb');
  return { n: links.length, kinds: [...new Set(links.map(a => first(a)[0]))], srcs: [...new Set(links.map(a => first(a)[1]))].length, alts: [...new Set(links.map(a => first(a)[2]))],
    btn: btn ? [btn.tagName, btn.getAttribute('aria-hidden'), btn.getAttribute('alt')] : null, badges: o.querySelectorAll('.dci-src-mb').length,
    cols: o.querySelectorAll('.dci-mx-colname a.dci-mblink > img.dci-mbico').length, h: (() => { const i = o.querySelector('a.dci-mblink img.dci-mbico'); return i ? Math.round(i.getBoundingClientRect().height) : 0; })() }; })()"""


def case_mblogo3265():
    """Credits Importer 3.265.0 (collected item Z-MBLOGO, rule S701): the links to MusicBrainz entries and "＋ MB" show the MusicBrainz logo
    stored for the sources (the one of their badges) instead of the purple badge "MB".
    A) The entries: every link to MusicBrainz starts with the logo – the same picture as the badge of the source MusicBrainz – read "MB" by
       screen readers; "＋ MB" with the logo (hidden for screen readers: the button says "Entry"); no purple badge anywhere.
    B) The matrix of the entries: the names of its columns too.
    C) ⚙ Settings → Appearance → Symbols: Text: the word "MB" as before (the purple badge) – "＋ MB" too, at once.
    D) S701 off: the purple badge "MB" everywhere, no logo."""
    import base64
    src = open(H.ROOT / 'mb-vibecode-credits-importer.user.js', encoding='utf-8').read()
    mb = re.search(r"\n    mb: '(data:image/png;base64,[^']+)'", src).group(1)
    png = base64.b64decode(mb.split(',', 1)[1])
    results = []
    view0 = H.ENTRIES_VIEW
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            for part in ('A', 'B', 'C', 'D'):
                H.ENTRIES_VIEW = 'matrix' if part == 'B' else 'legacy'
                H.RULES_OFF = ['S701'] if part == 'D' else []
                ctx = H.new_context(b)
                pg, errs = dg_open(ctx)
                st = start(pg)
                H.settle(pg, 400)
                if part == 'C':
                    H.open_settings(pg, 'appearance')
                    pg.click('[data-act=emoji-mode][data-mode=text]')
                    H.settle(pg, 400)
                m = pg.evaluate(MBMARKS)
                full = pg.evaluate("(() => { const i = document.querySelector('#dci-overlay a.dci-mblink img.dci-mbico'); return i ? i.getAttribute('src') : ''; })()")
                print(part, st, m, '| dasselbe Bild:', full == mb, len(png))
                if part == 'A':
                    results.append(st == 'done' and m['n'] >= 3 and m['kinds'] == ['logo'] and m['srcs'] == 1 and full == mb and m['alts'] == ['MB'] and m['badges'] == 0
                                   and m['btn'] == ['IMG', 'true', ''] and 14 <= m['h'] <= 22 and not errs)
                elif part == 'B':
                    results.append(st == 'done' and m['cols'] >= 2 and m['kinds'] == ['logo'] and m['badges'] == 0 and not errs)
                else:
                    results.append(st == 'done' and m['n'] >= 3 and m['kinds'] == ['badge'] and m['badges'] >= m['n'] and m['btn'] and m['btn'][0] == 'SPAN' and not errs)
                ctx.close()
        finally:
            H.ENTRIES_VIEW = view0
            H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_dgstore3277():
    """Credits Importer 3.277.0 (proposal F-DGSTORE of review run 4): the Discogs adapter keeps its three values through a store handed
    in from outside – the same keys of the browser's storage as before.
    A) The script's section 3 (sources, text recognition) names the browser's storage nowhere (the check "purity" of tools/review_checks.py).
    B) An import with the access: 'dci-gap-last' holds the time of the last request (written through the store).
    C) Without an access, the API says 401: 'dci-dg-open-no' is written; "Always" at the question: 'dci-dg-pages' is true, the pages are read."""
    import importlib.util
    import time
    spec = importlib.util.spec_from_file_location('review_checks', str(H.ROOT / 'tools' / 'review_checks.py'))
    rc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rc)
    found = rc.check_purity()
    print('A)', found)
    results = [found == []]
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        t0 = int(time.time() * 1000) - 2000
        pg, errs = dg_open(ctx)
        how = start(pg)
        last = pg.evaluate("Number(localStorage.getItem('dci-gap-last'))")
        print('B)', how, last >= t0, errs)
        results.append(how == 'done' and last >= t0 and not errs)
        b.close()
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        auth0, web0 = H.DG_API_AUTH, H.DG_WEB_MODE
        try:
            H.DG_API_AUTH, H.DG_WEB_MODE = 'auth', 'dsdata'
            pg, errs = dg_open(ctx, access=False, pages=False)
            pg.evaluate("localStorage.removeItem('dci-dg-open-no'); localStorage.removeItem('dci-dg-pages')")
            how = start(pg)
            no = pg.evaluate("Number(localStorage.getItem('dci-dg-open-no'))")
            if how == 'ask':
                answer(pg, 'always')
            pages = pg.evaluate("localStorage.getItem('dci-dg-pages')")
            done = pg.evaluate(DONE)
            print('C)', how, no >= t0, pages, done, errs)
            results.append(how == 'ask' and no >= t0 and pages == 'true' and done)
        finally:
            H.DG_API_AUTH, H.DG_WEB_MODE = auth0, web0
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_autofill3301():
    """Credits Importer 3.301.0 (collected item F-AUTOFILLNAME; rule S774): no field of the script is filled in by a browser or a password manager.
    A) the dashboard with ⚙ → Source pages open: every text field has autocomplete ("off"; the fields of the access "new-password") and the words
       of 1Password and LastPass; the field of "Source" too.
    B) a token that is not 40 letters and digits (what a browser may fill in) is not saved and never sent: "This is not a token of Discogs …";
       a token of 40 letters and digits is.
    C) S774 off: the access fields "off" as until 3.300.0, a short token saved."""
    results = []
    FIELDS = """(() => [...document.querySelectorAll('#dci-overlay input, #dci-overlay textarea')].filter(x => !['checkbox', 'radio', 'range', 'file', 'color', 'button', 'submit', 'hidden'].includes(x.type))
      .map(x => [x.dataset.dgacc || x.dataset.f || x.name || x.type, x.getAttribute('autocomplete'), x.hasAttribute('data-1p-ignore'), x.getAttribute('data-lpignore')]))()"""
    SHORT = 'TESTONLYshortToken12345'
    with sync_playwright() as p:
        for off in ((), ('S774',)):
            H.RULES_OFF = list(off)
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            try:
                ctx = H.new_context(b)
                pg, errs = dg_open(ctx, access=False)
            finally:
                H.RULES_OFF = []
            start(pg)
            H.src_menu(pg, 'text-open')
            H.settle(pg, 300)
            H.open_settings(pg, 'discogs')
            H.settle(pg, 400)
            f = pg.evaluate(FIELDS)
            dg = [x for x in f if x[0] in ('token', 'key', 'secret')]
            H.DG_API_CALLS.clear()
            pg.fill('[data-dgacc=token]', SHORT)
            pg.press('[data-dgacc=token]', 'Enter')
            H.settle(pg, 600)
            short = [pg.evaluate(MSG), pg.evaluate(GMACC), list(H.DG_API_CALLS)]
            print('off' if off else 'A/B', len(f), [x for x in f if x[1] not in ('off', 'new-password')], dg, short, errs)
            if not off:
                results.append(len(f) >= 4 and all(x[1] in ('off', 'new-password') and x[2] and x[3] == 'true' for x in f) and [x[1] for x in dg] == ['new-password'] * 3
                               and any(x[0] == 'text-src' for x in f) and not errs)
                pg.fill('[data-dgacc=token]', FAKE)
                pg.press('[data-dgacc=token]', 'Enter')
                H.wait_for(pg, f"/accepts|rejected|answer/.test({MSG} || '')", 20)
                ok = [pg.evaluate(MSG), pg.evaluate(GMACC)]
                print('B)', ok)
                results.append(short[0] == 'This is not a token of Discogs (40 letters and digits) – nothing saved. Did the browser fill in a password?' and not short[1] and not short[2]
                               and ok[0] == 'Discogs accepts it.' and json.loads(ok[1]) == {'token': FAKE})
            else:
                results.append([x[1] for x in dg] == ['off'] * 3 and json.loads(short[1] or 'null') == {'token': SHORT})
            b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_lcprivacy3342():
    """Credits Importer 3.342.0 (collected item F-LOOKUPCACHE, rule S963; Z-DGAUTH) – the privacy test of the look-ups kept: an import through Discogs'
    API with a clearly fake access (TESTONLY…), the look-ups kept (aliases of Discogs read):
    A) The store "dci-lookups" holds answers of MusicBrainz ("mb|…") and pages of Discogs' artists ("dg|artists/…") – the access is in none of them,
       neither in a key nor in an answer; nor in the log, the statistics, localStorage or an export of the profiles.
    B) The page loaded again: no request for those artists to Discogs (from the store) – the access only in the header of the requests that go."""
    results = []
    H.DG_API_AUTH = 'auth'
    orig = H.discogs_release

    def rel():
        d = orig()
        # (an artist MusicBrainz does not find by its Discogs link: its aliases read from Discogs – its page)
        d['extraartists'] = list(d.get('extraartists') or []) + [{'name': 'Una Known', 'anv': '', 'role': 'Guitar', 'tracks': '', 'id': 3430, 'join': ''}]
        return d
    H.discogs_release = rel
    lc0 = H.LOOKUP_CACHE
    H.LOOKUP_CACHE = True
    reqs = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            ctx.on('request', lambda r: reqs.append((r.url, json.dumps(r.headers))))
            pg, errs = dg_open(ctx)
            pg.evaluate("localStorage.setItem('dci-alias-max', '3')")
            st = start(pg)
            H.wait_still(pg, "document.body.innerHTML", 10, 500)
            pg.wait_for_timeout(3000)
            dump = json.loads(pg.evaluate(IDB_DUMP))
            lc = dump.get('dci-lookups/kv') or []
            keys = [x['k'] for x in lc]
            blob = json.dumps(dump) + pg.evaluate(f"({LOGS}).join('\\n')") + pg.evaluate("JSON.stringify(Object.assign({}, localStorage))")
            text0, _, _, _ = export_profiles(pg)
            n1 = len([u for u, _ in reqs if u.startswith('https://api.discogs.com/artists/')])
            pg.close()
            del reqs[:]
            pg, errs2 = dg_open(ctx)
            pg.evaluate("localStorage.setItem('dci-alias-max', '3')")
            st2 = start(pg)
            H.wait_still(pg, "document.body.innerHTML", 10, 500)
            pg.wait_for_timeout(3000)
            n2 = len([u for u, _ in reqs if u.startswith('https://api.discogs.com/artists/')])
            leak = [u[:80] for u, h in reqs if FAKE in u + h and not u.startswith('https://api.discogs.com/')]
            b.close()
    finally:
        H.LOOKUP_CACHE = lc0
        H.discogs_release = orig
    print('A)', st, len(keys), [k for k in keys if k.startswith('dg|')][:4], '| Zugang darin:', FAKE in blob, FAKE in text0)
    print('B)', st2, 'Discogs-Artists erst:', n1, 'dann:', n2, '| anderswohin:', leak, errs, errs2)
    results.append(st == 'done' and any(k.startswith('mb|') for k in keys) and any(k.startswith('dg|artists/') for k in keys))
    results.append(FAKE not in blob and FAKE not in text0 and not any(FAKE in k for k in keys))
    results.append(st2 == 'done' and n1 >= 1 and n2 == 0 and not leak and not errs and not errs2)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_whoprivacy3363():
    """Credits Importer 3.363.0 (collected item F-WHOLABEL; S977, S963; Z-DGAUTH) – the privacy test of the Discogs profile in the pop-up "who is it": an import through Discogs'
    API with a clearly fake access (TESTONLY…), the profile of a linked artist opened:
    A) His page is read with the access in the header of that request only, once; its text stands in the pop-up.
    B) The access is nowhere else: not in the pop-up, the look-ups kept (key or answer), the log, the statistics, localStorage, an export – nor in a request to another host."""
    results = []
    H.DG_API_AUTH = 'auth'
    H.DG_API['/artists/3001'] = {'id': 3001, 'name': 'Bass Man', 'realname': 'Bernt Nord', 'profile': 'Plays the bass.'}
    lc0 = H.LOOKUP_CACHE
    H.LOOKUP_CACHE = True
    reqs = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            ctx.on('request', lambda r: reqs.append((r.url, json.dumps(r.headers))))
            pg, errs = dg_open(ctx)
            st = start(pg)
            H.wait_still(pg, "document.body.innerHTML", 10, 500)
            pg.evaluate("[...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === 'Bass Man').querySelector('[data-tip-from=who]').click()")
            H.wait_for(pg, "!!document.querySelector('#dci-infotip [data-el=who-dg]')", 20)
            n0 = len([u for u, _ in reqs if u.startswith('https://api.discogs.com/artists/3001')])
            pg.evaluate("document.querySelector('#dci-infotip [data-el=who-dg] summary').click()")
            H.wait_for(pg, "/Plays the bass/.test(document.getElementById('dci-infotip').textContent)", 30)
            tip = pg.evaluate("document.getElementById('dci-infotip').innerHTML")
            pg.wait_for_timeout(800)
            own = [h for u, h in reqs if u.startswith('https://api.discogs.com/artists/3001')]
            dump = pg.evaluate(IDB_DUMP)
            blob = dump + pg.evaluate(f"({LOGS}).join('\\n')") + pg.evaluate("JSON.stringify(Object.assign({}, localStorage)) + JSON.stringify(Object.assign({}, sessionStorage))") + tip
            text0, _, _, _ = export_profiles(pg)
            leak = [u[:80] for u, h in reqs if FAKE in u + h and not u.startswith('https://api.discogs.com/')]
            inurl = [u[:80] for u, _ in reqs if FAKE in u]
            b.close()
    finally:
        H.LOOKUP_CACHE = lc0
        H.DG_API.pop('/artists/3001', None)
    print('A)', st, n0, len(own), 'Bernt Nord' in tip, 'Plays the bass.' in tip, '| im Kopf:', [FAKE in h for h in own], errs)
    print('B) Zugang darin:', FAKE in blob, FAKE in text0, leak, inurl, '| Antwort behalten:', 'artists/3001' in dump)
    results.append(st == 'done' and n0 == 0 and len(own) == 1 and 'Bernt Nord' in tip and 'Plays the bass.' in tip and all(FAKE in h for h in own) and not errs)
    results.append(FAKE not in blob and FAKE not in text0 and not leak and not inurl and 'artists/3001' in dump)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


run_cases(globals())
