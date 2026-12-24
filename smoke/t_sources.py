"""Sources: the adapter, several linked releases, supplementing, the tracks of a source (Credits Importer 3.31.1: the tests of this topic as cases, collected item 103).

Cases: adapter, links, supp, tracksfit, indextracks (3.35.1), repeat (3.40.16) – each the former smoke/t_<case>.py, unchanged; `python3 t_sources.py <case> …` runs only those."""
import os
import urllib.parse
import harness as H  # noqa: F401 – used by the cases
H.NO_ANIM = True  # [3.77.0] (Z-FLK) reading and mapping: no transitions or animations to wait for
from caserun import run_cases, sync_playwright  # noqa: F401 – the shared browser


def case_adapter():
    """Import 3.0.0: the source adapter. Only the Discogs adapter reads Discogs; it delivers a neutral release
    (tracks, credits as "who – role as written – details – tracks", companies, series, notes, format words), and the
    core works with that alone.
    A) Boundary: outside the adapter the script touches no Discogs data (no Discogs API or URLs, no Discogs JSON).
    B) The adapter on its own (Node): the neutral release of a Discogs release with headings, an index track, track
       lists ("A1 to A3", an unknown position), name variations and numbered names; the core groups it (S018 splits
       engineer tasks, a person's identical roles are merged across tracks); the "Add artist" seed.
    C) In the dashboard, everything that goes through the adapter: aliases, a series with its parent label, the forms
       for a new artist (members, URLs), label, series and work with their edit notes, the edit note's source, "live"
       from the format, the US date order, the Discogs tab; choosing among two linked releases, a typed URL, a
       release Discogs does not have, a typed text without a release.
    D) Update from 2.19.1 (generation 3): no reset in 3.0.0; since 3.5.0 the fresh start (generation 4) resets once, the
       notice shows the milestones from 3.0.0 on and says so – from 3.158.0 (Z-MILESTONES) the newest five and
       "and n more milestones". An update within generation 4 resets nothing.
    PARTS=C runs only C (C passes on Import 2.19.1 too: nothing visible changed)."""
    import json
    import os
    import re
    import subprocess
    import urllib.parse

    PARTS = os.environ.get('PARTS', 'ABCD')
    results = []

    # --- A) boundary --------------------------------------------------------------------------------------
    if 'A' in PARTS:
        src = H.MAIN
        a0 = src.index('// --- Source adapter: Discogs')
        a1 = src.index('// --- From the neutral release to the dashboard')
        i18n_end = src.index('  // 2. Mapping register')
        outside = src[i18n_end:a0] + src[a1:]
        code = '\n'.join(l for l in outside.splitlines() if not l.strip().startswith(('//', '*', '/*')))
        hits = {w: len(re.findall(w, code)) for w in [r'api\.discogs\.com', r'discogs\.com/', r'extraartists', r'entity_type_name', r'tracklist',
                                                      r'sub_tracks', r'\bea\.', r'S\.discogs\b', r'S\.discogsId', r'fetchDiscogs', r'cleanDiscogsName']}
        print('A) Discogs außerhalb des Adapters:', {k: v for k, v in hits.items() if v} or 'nichts')
        results.append(not any(hits.values()))

    # --- B) the adapter on its own (Node) ------------------------------------------------------------------
    if 'B' in PARTS:
        ex = lambda name, role, i, tracks='', anv='': {'name': name, 'anv': anv, 'role': role, 'tracks': tracks, 'id': i, 'join': ''}
        fixture = {
            'id': 77, 'title': 'Edge', 'country': 'US', 'notes': 'Recorded live at X.',
            'formats': [{'name': 'Vinyl', 'descriptions': ['LP', 'Live'], 'text': 'Gatefold'}],
            'series': [{'name': 'Series A', 'id': 501, 'catno': 'Vol. 3'}, {'name': 'No Id', 'catno': '1'}],
            'extraartists': [ex('Eng (2)', 'Engineer [Mix, Recording, Assistant], Producer', 11), ex('Nobody', 'Guitar', 0), ex('', 'Bass', 0),
                             ex('Ranger', 'Drums', 12, 'A1 to A3, B9'), ex('Ranger', 'Drums', 12, 'B1'), ex('NoRole', '', 13),
                             ex('Anv Guy', 'Vocals', 14, '', 'A. Guy'), ex('Sub', 'Piano', 15, 'C1a')],
            'tracklist': [
                {'position': '', 'title': 'Side A', 'type_': 'heading'},
                {'position': 'A1', 'title': 'One', 'type_': 'track', 'extraartists': [ex('Ranger', 'Drums', 12)]},
                {'position': 'A2', 'title': 'Two', 'type_': 'track', 'extraartists': [ex('Eng (2)', 'Engineer [Mix, Recording]', 11)]},
                {'position': 'A3', 'title': 'Three', 'type_': 'track'},
                {'position': 'B1', 'title': 'Four', 'type_': 'track', 'extraartists': [ex('Ranger', 'Drums', 12)]},
                {'position': 'C1', 'title': 'Suite', 'type_': 'index', 'sub_tracks': [
                    {'position': 'C1a', 'title': 'a', 'extraartists': [ex('Sub2', 'Viola', 16)]}, {'position': 'C1b', 'title': 'b'}]},
                {'position': '', 'title': 'NoPos', 'type_': 'track', 'extraartists': [ex('P', 'Flute', 17)]},
            ],
            'companies': [{'name': 'Pub (3)', 'entity_type_name': 'Published By', 'id': 21, 'catno': ' X1 '},
                          {'name': 'Pub (3)', 'entity_type_name': 'Copyright (c)', 'id': 21},
                          {'name': 'NoId Co', 'entity_type_name': 'Recorded At', 'id': 0},
                          {'name': '', 'entity_type_name': 'Pressed By', 'id': 22}, {'name': 'NoRole', 'entity_type_name': '', 'id': 23}],
        }
        js = """
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const d = JSON.parse(process.argv[2]);
const rel = m.DISCOGS.toRelease(d, 77);
const ser = (x) => JSON.parse(JSON.stringify(x, (k, v) => (v instanceof Set ? [...v] : v instanceof Map ? [...v.keys()] : v)));
const groups = m.groupCredits(rel.credits).map((g) => ({ ...g, roles: [...g.roles.values()].map((r) => ({ raw: r.role.raw, anv: r.anv, all: r.allTracks,
  idx: [...r.indexes].sort(), specs: r.specs, pos: r.positions, un: r.unresolved, split: r.role.splitFrom || '' })) }));
const seed = m.buildArtistSeed({ name: 'X', sourceUrl: 'https://www.discogs.com/artist/5', sourceLinkTypeId: 180,
  person: { name: 'Y', urls: ['https://y.example', 'no url', 'https://www.discogs.com/artist/5'] }, typeId: 2,
  rels: [{ mbid: 'm1', linkTypeId: 103, backward: true, ended: true }], editNote: 'note' });
console.log(JSON.stringify({ rel: ser(rel), groups: ser(groups), companies: ser(m.groupCompanies(rel.companies)), seed,
  links: m.DISCOGS.releaseLinks([{ 'target-type': 'url', url: { resource: 'https://www.discogs.com/release/12-X' } }, { 'target-type': 'url', url: { resource: 'https://www.discogs.com/master/5' } }]),
  ids: ['https://www.discogs.com/release/12563517-Peter-Evans', 'r99', '42', 'abc'].map(m.DISCOGS.parseReleaseId),
  keys: ['http://discogs.com/artist/7-Name', 'https://www.discogs.com/label/9', 'https://example.org/artist/1'].map(m.DISCOGS.urlKey) }));
"""
        out = json.loads(subprocess.run(['node', '-e', js, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(fixture)],
                                        capture_output=True, text=True, check=True).stdout)
        rel, groups, comps = out['rel'], out['groups'], out['companies']
        cred = lambda name, role: next((c for c in rel['credits'] if c['who']['rawName'] == name and c['role'] == role), None)
        eng, rng, sub, sub2, flute = cred('Eng (2)', 'Engineer [Mix, Recording, Assistant]'), cred('Ranger', 'Drums'), cred('Sub', 'Piano'), cred('Sub2', 'Viola'), cred('P', 'Flute')
        print('B1) Tracks:', [(t['position'], t['aliases']) for t in rel['tracks']])
        print('    Eng:', eng, '\n    Ranger:', rng['tracks'], '| Sub:', sub['tracks'], '| Sub2:', sub2['tracks'], '| P:', flute['tracks'])
        print('    tags', rel['tags'], '| series', rel['series'], '| url', rel['url'], '| ohne Rolle:', cred('NoRole', ''))
        ok_b = [t['position'] for t in rel['tracks']] == ['A1', 'A2', 'A3', 'B1', 'C1', ''] and rel['tracks'][4]['aliases'] == ['C1a', 'C1b'] \
            and eng['who'] == {'id': 11, 'name': 'Eng', 'rawName': 'Eng (2)', 'links': ['https://www.discogs.com/artist/11']} \
            and eng['base'] == 'Engineer' and eng['details'] == ['Mix', 'Recording', 'Assistant'] and eng['tracks'] == {'all': True} \
            and rng['tracks'] == {'indexes': [0, 1, 2], 'spec': 'A1 to A3, B9', 'unresolved': ['B9']} and sub['tracks']['indexes'] == [4] \
            and sub2['tracks'] == {'indexes': [4], 'position': 'C1'} and flute['tracks'] == {'indexes': [5], 'position': '6'} \
            and cred('NoRole', '') is not None and not any(c['who']['rawName'] == '' for c in rel['credits']) \
            and cred('Anv Guy', 'Vocals')['credited'] == 'A. Guy' and rel['tags'] == ['vinyl', 'lp', 'live', 'gatefold'] \
            and rel['series'] == [{'id': 501, 'name': 'Series A', 'number': 'Vol. 3', 'links': ['https://www.discogs.com/label/501']}] \
            and rel['url'] == 'https://www.discogs.com/release/77' and rel['id'] == '77' and rel['country'] == 'US'
        g = {x['rawName']: x for x in groups}
        print('B2) Gruppen:', {k: [(r['raw'], r['anv'], r['pos'] or r['specs'] or 'all') for r in v['roles']] for k, v in g.items()})
        ok_b = ok_b and [r['raw'] for r in g['Eng (2)']['roles']] == ['Engineer [Mix, Assistant]', 'Engineer [Recording, Assistant]', 'Producer', 'Engineer [Mix]', 'Engineer [Recording]'] \
            and g['Eng (2)']['roles'][0]['split'] == 'Engineer [Mix, Recording, Assistant]' and g['Eng (2)']['roles'][3]['pos'] == ['A2'] \
            and len(g['Ranger']['roles']) == 1 and g['Ranger']['roles'][0]['idx'] == [0, 1, 2, 3] and g['Ranger']['roles'][0]['specs'] == ['A1 to A3, B9', 'B1'] \
            and g['Ranger']['roles'][0]['pos'] == ['A1', 'B1'] and g['Ranger']['roles'][0]['un'] == ['B9'] and not g['Ranger']['roles'][0]['all'] \
            and g['NoRole']['roles'] == [] and g['Nobody']['dId'] == 0 and g['Nobody']['links'] == [] and '' not in g
        # 3.17.0: "refs" – where a company is at its source (lines of a text or Bandcamp; none from Discogs)
        print('B3) Firmen:', [(c['name'], c['rawName'], c['links'], c['roles']) for c in comps])
        ok_b = ok_b and [(c['name'], c['dId']) for c in comps] == [('Pub', 21), ('NoId Co', 0)] \
            and comps[0]['roles'] == [{'role': 'Published By', 'catno': 'X1', 'tracks': None, 'refs': []}, {'role': 'Copyright (c)', 'catno': '', 'tracks': None, 'refs': []}] and comps[1]['links'] == []
        seed = dict((k, v) for k, v in out['seed'])
        print('B4) Seed:', out['seed'], '\n    Links:', out['links'], '| IDs:', out['ids'], '| URL-Schlüssel:', out['keys'])
        ok_b = ok_b and seed.get('edit-artist.name') == 'Y' and seed.get('edit-artist.url.0.text') == 'https://www.discogs.com/artist/5' \
            and seed.get('edit-artist.url.0.link_type_id') == '180' and seed.get('edit-artist.url.1.text') == 'https://y.example' and 'edit-artist.url.2.text' not in seed \
            and seed.get('rels.0.backward') == '1' and seed.get('rels.0.ended') == '1' and seed.get('edit-artist.edit_note') == 'note' \
            and out['links'] == [{'id': '12', 'url': 'https://www.discogs.com/release/12-X'}] and out['ids'] == ['12563517', '99', '42', ''] \
            and out['keys'] == ['https://www.discogs.com/artist/7', 'https://www.discogs.com/label/9', '']
        results.append(bool(ok_b))

    # --- C) in the dashboard --------------------------------------------------------------------------------
    if 'C' in PARTS:
        H.ARTISTS[3021] = (H.uid('dddddddd', 21), 'Real Name')
        ex = lambda name, role, i, tracks='': {'name': name, 'anv': '', 'role': role, 'tracks': tracks, 'id': i, 'join': ''}
        orig_rel = H.discogs_release

        def rel():
            d = orig_rel()
            d['country'] = 'US'
            d['formats'] = [{'name': 'CD', 'qty': '1', 'descriptions': ['Album', 'Live']}]
            d['series'] = [{'name': 'Test Series', 'id': 601, 'catno': 'Vol. 3'}]
            d['extraartists'] += [ex('Alias Guy', 'Guitar', 3020), ex('New Group (2)', 'Bass', 3030)]
            return d

        H.discogs_release = rel
        H.DG_API['/artists/3020'] = {'id': 3020, 'name': 'Alias Guy', 'aliases': [{'id': 3021, 'name': 'Real Name'}]}
        H.DG_API['/artists/3030'] = {'id': 3030, 'name': 'New Group (2)', 'aliases': [], 'urls': ['https://newgroup.example', 'no url'],
                                     'members': [{'id': 3001, 'name': 'Bass Man', 'active': False}, {'id': 3998, 'name': 'Ghost (3)', 'active': True}]}
        H.DG_API['/labels/601'] = {'id': 601, 'name': 'Test Series', 'parent_label': {'id': 1003, 'name': 'Pub Co'}}
        for i, n in [(578, 'live')]:
            H.attr(i, n, i)
        H.lt(278, H.LTS[278]['gid'], 'performance', 'recording', 'work', (578,))
        H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
        H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
        group = lambda pg, name: pg.evaluate(f"[...document.querySelectorAll('section.dci-group')].find(g => g.querySelector('.dci-gname strong').textContent === {name!r}).dataset.group")

        def form(pg, sel):
            pg.click(sel)
            pg.wait_for_selector('[data-el=sub]:not([hidden])', timeout=20000)
            url = pg.evaluate("document.querySelector('[data-el=sub-frame]').src")
            info = pg.evaluate("document.querySelector('[data-el=sub-info]').innerHTML")
            pg.click('[data-act=sub-close]')
            H.settle(pg, 200)
            q = urllib.parse.urlparse(url)
            return q.path, dict(urllib.parse.parse_qsl(q.query)), info

        note_ok = lambda note, src: note.startswith(f'Source: {src}\nPrefilled by MB x Vibecode: Credits Importer v') and note.endswith(' from Discogs.')
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=True)
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.settle(pg, 800)
            logs = pg.locator('#dci-log li').all_inner_texts()
            # C1) aliases
            ag = group(pg, 'Alias Guy')
            alias = pg.evaluate(f"[...document.querySelectorAll('section[data-group=\"{ag}\"] [data-act=alias-use]')].map(b => b.dataset.mbid)")
            src_link = pg.evaluate(f"(() => {{ const a = document.querySelector('section[data-group=\"{ag}\"] .dci-idlink'); return [a.href, a.textContent.trim()]; }})()")
            print('C1) Alias:', alias, '| Protokoll:', [x[9:] for x in logs if 'Alias Guy' in x][-1:], '| Link:', src_link)
            ok1 = alias == [H.ARTISTS[3021][0]] and src_link == ['https://www.discogs.com/artist/3020', 'Discogs artist ↗']  # [3.28.0] only the tag (item 61); [Z-SRCTAG] 3.127.0 a text link
            # C2) series with its parent label, and its form
            sg = group(pg, 'Test Series')
            slabel = pg.evaluate(f"(() => {{ const s = document.querySelector('section[data-group=\"{sg}\"] .dci-series-label'); return s ? [...s.querySelectorAll('a')].map(a => [a.href, a.textContent]) : null; }})()")
            path, q, _ = form(pg, f'section[data-group="{sg}"] [data-act=other-create]')
            print('C2) Serie:', slabel, '|', path, {k: v for k, v in q.items() if k != 'edit-series.edit_note'})
            ok2 = slabel and slabel[0] == ['https://www.discogs.com/label/1003', 'DiscogsPub Co'] and slabel[1][0].endswith(f'/label/{H.COMPANIES[1003][1]}') \
                and path == '/series/create' and q.get('edit-series.name') == 'Test Series' and q.get('edit-series.url.0.text') == 'https://www.discogs.com/label/601' \
                and 'edit-series.url.0.link_type_id' not in q and q.get('rels.0.target') == H.COMPANIES[1003][1] and q.get('rels.0.backward') == '1' \
                and note_ok(q.get('edit-series.edit_note', ''), 'https://www.discogs.com/label/601')
            # C3) a new artist (a group): members, URLs, edit note
            ng = group(pg, 'New Group')
            path, q, info = form(pg, f'section[data-group="{ng}"] [data-act=artist-create]')
            print('C3) Artist:', path, {k: v for k, v in q.items() if k != 'edit-artist.edit_note'}, '| nicht in MB:', re.findall(r'href="([^"]+)"[^>]*>([^<]+)<', info))
            ok3 = path == '/artist/create' and q.get('edit-artist.name') == 'New Group' and q.get('edit-artist.type_id') == '2' \
                and q.get('edit-artist.url.0.text') == 'https://www.discogs.com/artist/3030' and q.get('edit-artist.url.0.link_type_id') == '180' \
                and q.get('edit-artist.url.1.text') == 'https://newgroup.example' and 'edit-artist.url.2.text' not in q \
                and q.get('rels.0.target') == H.ARTISTS[3001][0] and q.get('rels.0.backward') == '1' and q.get('rels.0.ended') == '1' \
                and note_ok(q.get('edit-artist.edit_note', ''), 'https://www.discogs.com/artist/3030') \
                and ('https://www.discogs.com/artist/3998', 'Ghost') in re.findall(r'href="([^"]+)"[^>]*>([^<]+)<', info)
            # C4) a new label
            gp = group(pg, 'Ghost Pub')
            path, q, _ = form(pg, f'section[data-group="{gp}"] [data-act=company-create][data-et=label]')
            print('C4) Label:', path, {k: v for k, v in q.items() if k != 'edit-label.edit_note'})
            ok4 = path == '/label/create' and q.get('edit-label.name') == 'Ghost Pub' and q.get('edit-label.url.0.text') == 'https://www.discogs.com/label/1005' \
                and q.get('edit-label.url.0.link_type_id') == '217' and note_ok(q.get('edit-label.edit_note', ''), 'https://www.discogs.com/label/1005')
            # C5) a new work: edit note with the release
            # ([3.52.0] the form is in the menu "＋ New ▾" of the row)
            pg.locator('tr[data-work="1"] [data-act=mx-newmenu]').evaluate('b => b.click()'); H.settle(pg, 200)
            path, q, _ = form(pg, 'tr[data-work="1"] [data-act=work-create]')
            print('C5) Werk:', path, q.get('edit-work.name'), repr(q.get('edit-work.edit_note', '')[:140]))
            ok5 = path == '/work/create' and q.get('edit-work.edit_note', '').startswith('Source: https://www.discogs.com/release/1234\nPrefilled by') \
                and q.get('edit-work.edit_note', '').endswith('; writers from Discogs credits.')
            # C6) live from the format; the US date order (rule test)
            hint = pg.evaluate("(document.querySelector('tr[data-work=\"0\"] .dci-wpill[data-attr=live]') || {}).title || ''")
            pg.click('[data-act=rules]'); H.settle(pg, 200)
            pg.fill('#dci-rules [data-rf=test]', 'Recorded 1/11/2022'); H.settle(pg, 200)
            res = re.sub(r'\s+', ' ', pg.locator('#dci-rules [data-rf=result]').inner_text())
            pg.click('#dci-rules [data-rules-close]')
            print('C6) li?:', hint[:80], '| Datum (US):', res[:90])
            ok6 = 'Discogs calls the release live (format)' in hint and '2022-01-11' in res
            # C7) source, edit note, Discogs tab
            src = pg.evaluate("(() => { const a = document.querySelector('[data-el=source] a'); return [a.href, a.textContent.trim()]; })()")
            H.stage_click(pg, least=3500)
            pg.evaluate("document.querySelectorAll('.dci-subdlg button').forEach(b => { if (/^no$|nein|not now/i.test(b.textContent.trim())) b.click(); })")
            note = pg.evaluate("document.getElementById('edit-note-text').value")
            opened_before = pg.evaluate("(window.__opened || []).length")
            pg.click('[data-el=sync] [data-act=sync-open]'); H.settle(pg, 600)
            opened = pg.evaluate("window.__opened || []")
            print('C7) Quelle:', src, '| Notiz:', [l for l in note.splitlines() if l.startswith('Source') or 'from Discogs' in l][:2], '| Discogs-Tab:', opened[opened_before:])
            ok7 = src[0] == 'https://www.discogs.com/release/1234' and 'Testalbum' in src[1] and 'Source: https://www.discogs.com/release/1234' in note.splitlines() \
                and any(re.search(r'added \d+ credit relationships? from Discogs \(', l) for l in note.splitlines()) \
                and opened[opened_before:] == ['https://www.discogs.com/release/1234']
            print('    Fehler:', errs)
            results.append(all([ok1, ok2, ok3, ok4, ok5, ok6, ok7]) and not errs)
            print('    C1–C7:', [ok1, ok2, ok3, ok4, ok5, ok6, ok7])

            # C8) two linked releases: choose one, a typed URL, a release Discogs does not have, text without a release
            orig_ws = H.ws_release

            def ws():
                d = orig_ws()
                d['relations'].append({'target-type': 'url', 'type': 'discogs', 'url': {'resource': 'https://www.discogs.com/release/999'}})
                return d

            H.ws_release = ws
            pg2, errs2 = H.open_mb_edit(ctx, companion=False)
            pg2.on('dialog', lambda d: d.accept())
            pg2.wait_for_selector('#dci-open', timeout=20000)
            pg2.click('#dci-open')
            # [3.24.0] two linked Discogs releases: the dialog – 999 cannot be read, 1234 is preselected
            pg2.wait_for_selector('[data-el=links]:not([hidden])', timeout=20000)
            H.wait_for(pg2, "![...document.querySelectorAll('[data-el=links] [data-lel=count]')].some(s => /counting/.test(s.textContent))", 60)
            best = pg2.evaluate("[...document.querySelectorAll('[data-el=links] .dci-link-best .dci-link-name')].map(s => s.textContent.trim())")
            pg2.click('[data-el=links] [data-lf=remember]')
            pg2.click('[data-el=links] [data-lact=ok]')
            pg2.wait_for_selector('[data-f=discogs-pick]', timeout=20000, state='attached')
            opts = pg2.evaluate("[...document.querySelectorAll('[data-f=discogs-pick] option')].map(o => o.textContent.trim())")
            H.wait_for(pg2, "[...document.querySelectorAll('#dci-log li')].some(li => /Checks complete/.test(li.textContent))", 60)
            rows = pg2.locator('tr.dci-row').count()
            H.src_menu(pg2)
            pg2.fill('[data-f=discogs-input]', 'https://www.discogs.com/release/999-Some-Title')
            # ([3.52.0] waited for: the message takes about 1.7 s, more than the 1.5 s waited before)
            pg2.click('[data-act=discogs-load]')
            pg2.wait_for_function("[...document.querySelectorAll('.dci-msg')].some(m => /999/.test(m.textContent))", timeout=15000)
            err999 = [m for m in pg2.locator('.dci-msg').all_inner_texts() if '999' in m]
            H.src_menu(pg2)
            pg2.fill('[data-f=discogs-input]', 'no release here')
            pg2.click('[data-act=discogs-load]'); H.settle(pg2, 500)
            msgs = pg2.locator('.dci-msg').all_inner_texts()
            print('C8) Dialog vorgewählt:', best, '| Auswahl:', opts, '| Zeilen nach Wahl:', rows, '| 999:', err999[:1], '| Text ohne Release:', [m[:60] for m in msgs][-1:])
            ok8 = opts == ['Choose a Discogs release …', 'Discogs 1234', 'Discogs 999'] or (opts[1:] == ['Discogs 1234', 'Discogs 999'])
            ok8 = ok8 and best == ['Discogs 1234'] and rows > 5 and err999 and len(msgs) >= 1 and not errs2
            results.append(bool(ok8))
            b.close()
    # --- D) update from 2.19.1: the fresh start of 3.5.0 (generation 4); within generation 4 no reset -------------
    if 'D' in PARTS:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.wait_for_selector('#dci-open', timeout=20000)
            pg.evaluate("""() => { const set = (k, v) => localStorage.setItem(k, JSON.stringify(v));
          set('dci-notice-version', '2.19.1'); localStorage.setItem('dci-store-epoch', '3'); set('dci-lang', 'en'); set('dci-wattr-long', true);
          set('dci-user-rules', [{ id: 'U001', kind: 'instrument', discogs: 'gtr', instrument: 'guitar' }]); set('dci-date-pool:x', [{ id: 'd1' }]); }""")
            before = pg.evaluate("Object.keys(localStorage).filter(k => k.startsWith('dci-')).sort()")
            pg.reload(); pg.add_script_tag(content=H.MAIN); pg.wait_for_selector('#dci-open', timeout=20000); H.settle(pg, 300)
            after = pg.evaluate("Object.keys(localStorage).filter(k => k.startsWith('dci-')).sort()")
            n = re.sub(r'\s+', ' ', pg.locator('#dci-notice').inner_text()) if pg.locator('#dci-notice').count() else ''
            print('D) Update von 2.19.1 – Speicher vorher:', before, '| nachher:', after)
            print('   Nachricht:', n[:220])
            # ([Z-QSP] 3.75.0) the profiles (made at the first start above) are kept too; ([Z-MILESTONES-SCRIPT] 3.231.0) the newest five milestones (3.239.0: 3.239.0 – 3.232.0; 3.242.0: 3.242.0 – 3.234.0; 3.244.0: 3.244.0 – 3.235.0; 3.257.0: 3.257.0 – 3.237.0; 3.260.0: 3.260.0 – 3.239.0; 3.264.0: 3.264.0 – 3.242.0; 3.293.0: 3.292.0 – 3.244.0; 3.312.0: 3.312.0 – 3.260.0; 3.315.0: 3.315.0 – 3.264.0; 3.335.0: 3.333.0 – 3.292.0; 3.347.0: 3.347.0 – 3.297.0)
            ok_d = after == ['dci-notice-version', 'dci-profile', 'dci-profiles', 'dci-store-epoch', 'dci-updated-from', 'dci-view-kept'] and pg.locator('#dci-notice li').count() == 5 and 'Credits Importer 3.347.0' in n and 'Credits Importer 3.333.0' in n and 'Credits Importer 3.297.0' in n \
                and 'Credits Importer 3.292.0' not in n and re.search(r'and \d+ more milestones', n) \
                and 'Import 2.19.0' not in n and 'reset once' in n and pg.evaluate("localStorage.getItem('dci-store-epoch')") == '4'
            # within generation 4 (as if 3.5.0 ran before): nothing is reset
            pg.evaluate("""() => { const set = (k, v) => localStorage.setItem(k, JSON.stringify(v)); localStorage.removeItem('dci-updated-from');
          set('dci-notice-version', '3.5.0'); set('dci-wattr-long', true); set('dci-date-pool:x', [{ id: 'd1' }]); }""")
            before2 = pg.evaluate("Object.keys(localStorage).filter(k => k.startsWith('dci-')).sort()")
            pg.reload(); pg.add_script_tag(content=H.MAIN); pg.wait_for_selector('#dci-open', timeout=20000); H.settle(pg, 300)
            after2 = pg.evaluate("Object.keys(localStorage).filter(k => k.startsWith('dci-')).sort()")
            print('   innerhalb Generation 4 – vorher:', before2, '| nachher:', after2)
            results.append(ok_d and set(before2) <= set(after2) and not errs)
            b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_links():
    """Credits Importer 3.24.0: several linked releases of one source (collected item 51).
    A release linked to three Discogs releases: 1234, 1240 (more credits) and 999 (Discogs does not have it).
    A) The dialog "This release is linked to 3 Discogs releases" lists them; each is read in the background and counted
       (credits, companies, tracks); 999 "could not be read"; 1240 has the most data: bold, "most data", preselected.
    B) "Open all in background tabs": the three Discogs pages in background tabs (GM_openInTab, not active).
    C) "Import": Discogs 1240 is loaded, the log says it was chosen from three, the choice is remembered for this release;
       opened again, the dashboard loads 1240 at once (no dialog).
    D) Another choice by hand (1234, "Remember" unticked): 1234 is loaded, nothing remembered. E) "Cancel": the message
       "… Choose one above.", nothing loaded."""
    dg = H.discogs_release()
    more = dict(dg, id=1240, title='Testalbum (deluxe)')
    more['extraartists'] = dg['extraartists'] + [{'name': 'Keys Guy', 'anv': '', 'role': 'Piano', 'tracks': '', 'id': 3003, 'join': ''},
                                                 {'name': 'Guitar Guy', 'anv': '', 'role': 'Mandolin', 'tracks': '', 'id': 3002, 'join': ''},
                                                 {'name': 'Bass Man', 'anv': '', 'role': 'Arranged By', 'tracks': '', 'id': 3001, 'join': ''}]
    H.DG_API['/releases/1240'] = more
    H.DG_API['/releases/999'] = None
    orig_ws = H.ws_release


    def ws(full=False):
        d = orig_ws(full)
        d['relations'] += [{'target-type': 'url', 'type': 'discogs', 'url': {'resource': 'https://www.discogs.com/release/1240'}},
                           {'target-type': 'url', 'type': 'discogs', 'url': {'resource': 'https://www.discogs.com/release/999'}}]
        return d


    H.ws_release = ws
    DLG = """(() => { const d = document.querySelector('[data-el=links]'); if (!d || d.hidden) return null;
  return { title: d.querySelector('h3').textContent.trim(), rows: [...d.querySelectorAll('.dci-link-opt')].map(r => ({ name: r.querySelector('.dci-link-name').textContent.trim(),
    count: r.querySelector('[data-lel=count]').textContent.trim(), best: r.classList.contains('dci-link-best') && !r.querySelector('.dci-link-bestmark').hidden,
    bold: getComputedStyle(r.querySelector('.dci-link-name')).fontWeight, checked: r.querySelector('input').checked })) }; })()"""
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    SOURCE = "document.querySelector('[data-el=source]').innerText.replace(/\\s+/g, ' ').slice(0, 40)"
    results = []


    def open_dlg(pg):
        pg.evaluate("() => { window.__tabs = []; window.GM_openInTab = (u, o) => { window.__tabs.push([u, o]); }; }")
        pg.click('#dci-open')
        pg.wait_for_selector('[data-el=links]:not([hidden])', timeout=20000)
        H.wait_for(pg, "![...document.querySelectorAll('[data-el=links] [data-lel=count]')].some(s => /counting/.test(s.textContent))", 60)
        H.settle(pg, 300)
        return pg.evaluate(DLG)


    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        # A)
        d = open_dlg(pg)
        print('A)', d['title'])
        for r in d['rows']:
            print('   ', r)
        rows = {r['name']: r for r in d['rows']}
        ok_a = d['title'] == 'This release is linked to 3 Discogs releases' and list(rows) == ['Discogs 1234', 'Discogs 1240', 'Discogs 999'] \
            and rows['Discogs 1240']['best'] and rows['Discogs 1240']['checked'] and rows['Discogs 1240']['bold'] == '700' \
            and not rows['Discogs 1234']['best'] and rows['Discogs 1234']['bold'] != '700' \
            and rows['Discogs 1240']['count'].startswith('“Testalbum (deluxe)” – credits: ') and 'tracks: 4' in rows['Discogs 1240']['count'] \
            and rows['Discogs 999']['count'].startswith('could not be read')
        results.append(ok_a)
        # B)
        pg.click('[data-el=links] [data-lact=tabs]')
        H.settle(pg, 300)
        tabs = pg.evaluate('window.__tabs')
        print('B) Hintergrund-Tabs:', tabs)
        results.append([t[0] for t in tabs] == ['https://www.discogs.com/release/1234', 'https://www.discogs.com/release/1240', 'https://www.discogs.com/release/999']
                       and all(t[1] and t[1].get('active') is False for t in tabs))
        # C)
        pg.click('[data-el=links] [data-lact=ok]')
        H.wait_for(pg, f"{LOGS}.some(x => /Import complete/.test(x))", 60)
        H.settle(pg, 500)
        src = pg.evaluate(SOURCE)
        chosen = [x for x in pg.evaluate(LOGS) if 'Chosen from' in x]
        kept = pg.evaluate(f"(JSON.parse(localStorage.getItem('dci-source-pick') || '{{}}')['{H.REL}'] || {{}}).id")
        print('C) Quelle:', src, '| Protokoll:', chosen, '| gemerkt:', kept)
        ok_c = 'Discogs 1240' in src and chosen == ['Chosen from 3 linked Discogs releases: Discogs 1240'] and kept == '1240'
        pg.reload()
        pg.add_script_tag(content=H.MAIN)
        pg.wait_for_selector('#dci-open', timeout=20000)
        pg.click('#dci-open')
        H.wait_for(pg, f"{LOGS}.some(x => /Source chosen for this release before/.test(x))", 60)
        H.wait_for(pg, "/Discogs 1240/.test(document.querySelector('[data-el=source]').innerText)", 60)
        H.settle(pg, 500)
        again = [pg.evaluate(SOURCE), pg.evaluate("!document.querySelector('[data-el=links]') || document.querySelector('[data-el=links]').hidden"),
                 [x for x in pg.evaluate(LOGS) if 'chosen' in x.lower()]]
        print('   neu geöffnet:', again)
        ok_c = ok_c and 'Discogs 1240' in again[0] and again[1] and any('Source chosen for this release before: Discogs' in x for x in again[2])
        results.append(ok_c)
        # D) another choice, not remembered
        pg.evaluate("localStorage.removeItem('dci-source-pick')")
        pg.reload()
        pg.add_script_tag(content=H.MAIN)
        pg.wait_for_selector('#dci-open', timeout=20000)
        open_dlg(pg)
        pg.click("[data-el=links] input[name=dci-link-pick][value='0']")
        pg.click('[data-el=links] [data-lf=remember]')
        pg.click('[data-el=links] [data-lact=ok]')
        H.wait_for(pg, "/Discogs 1234/.test(document.querySelector('[data-el=source]').innerText)", 60)
        H.settle(pg, 800)
        d1 = [pg.evaluate(SOURCE), pg.evaluate("localStorage.getItem('dci-source-pick')")]
        print('D) von Hand 1234, nicht gemerkt:', d1)
        results.append('Discogs 1234' in d1[0] and d1[1] is None)
        # E) cancel
        pg.reload()
        pg.add_script_tag(content=H.MAIN)
        pg.wait_for_selector('#dci-open', timeout=20000)
        open_dlg(pg)
        pg.click('[data-el=links] [data-lact=cancel]')
        H.settle(pg, 500)
        msgs = pg.locator('.dci-msg').all_inner_texts()
        e1 = [any('linked to 3 Discogs releases. Choose one above.' in m for m in msgs), pg.locator('tr.dci-row').count()]
        print('E) Abbrechen:', e1)
        results.append(e1 == [True, 0])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_supp():
    """Import 3.5.0 (stage 2, variant B): a second source supplements the loaded one, on request only.
    A) Discogs is loaded (physical media); "Supplement with" offers the linked Bandcamp album and a text; nothing is read
       from Bandcamp and no marks are shown before a click.
    B) "＋ Bandcamp …": the list "Supplements from Bandcamp" – a new role for an entry (Guitar Guy, trumpet on track 2), new
       entries (Anna Viola, all tracks; Test Band, found via its Bandcamp link), a row that differs (Keys Guy, synth: Discogs track 2,
       Bandcamp 1–2; not selected: Discogs stays; from 3.116.0 marked "more tracks", Z-SUPPMSG), a line not recognized; Bass Man's bass is
       confirmed: marks DG BC.
    C) Test Band unticked, "Take over selected": Guitar Guy gets the trumpet row (mark BC), Anna Viola becomes an entry
       with a name suggestion; Test Band, the differing row and the line not recognized stay in the list.
    D) Staged: the edit note names the album ("Also from"), what came only from Bandcamp and where the sources differ.
    E) "Delete stored import …": the source chosen for the release, the supplement and the log go, the source is imported
       anew (no marks, no list).
    F) The old script on the page: this one stays out and says so; started second, it warns after 3 s.
    G) Import 3.8.0: a source the release does not link to, typed into the field of "Supplement with" (another Bandcamp
       album): it supplements like a linked one; the loaded source itself is refused.
    B3) Credits Importer 3.143.0 (collected item Z-SUPPNAME): "＋ Source" in the head, "Add a source:" with "Add" for an address, the list
       "From the added source: Bandcamp", the source "✓ added", in the log "Added source: Bandcamp – …"; no "supplement" in the log.
    B2) Credits Importer 3.132.0 (collected item Z-SUPPTOGGLE): with the supplement loaded, "+ Supplement" folds the bar (until 3.131.0 it
       stayed open) – the button keeps "BC ✓", the list of the supplement stays – and opens it again."""
    # ([3.280.0] the fixed waits kept here: the case times what it tests, or waits for another tab)
    import re

    H.attr(9120, 'trumpet', 14, 14)
    H.attr(9121, 'viola', 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    ALBUM = 'https://testband.bandcamp.com/album/testalbum'
    BAND = 'https://testband.bandcamp.com/'
    H.ARTISTS[3040] = (H.uid('dddddddd', 40), 'Test Band')
    H.BC_ARTISTS[BAND] = H.ARTISTS[3040]
    H.RELEASE_AC[:] = [(H.ARTISTS[3040][0], 'Test Band', 'Test Band', '')]
    H.MB_SEARCH['artist'] = [{'id': H.uid('dddddddd', 42), 'name': 'Anna Viola', 'disambiguation': 'violist', 'score': 100}]
    # ((3.152.0) her entry in MusicBrainz's /ws/js/entity, so that her relationships are staged: the edit note names only what is in the editor
    # – until 3.151.0 it named her although staging her failed)
    H.JS_ARTISTS[H.uid('dddddddd', 42)] = (3942, 'Anna Viola')
    CREDITS = 'Bass Man – bass\nTrumpet: Guitar Guy (track 2)\nKeys Guy – synth (tracks 1–2)\nViola: Anna Viola\nTest Band – guitar\nSee you on tour.'
    OTHER = 'https://otherband.bandcamp.com/album/live'
    H.BC_PAGES[OTHER] = H.bc_page({'artist': 'Other Band', 'current': {'title': 'Live', 'credits': 'Bass Man – bass\nTrumpet: Drum Guy (track 3)', 'about': ''},
                                   'trackinfo': [{'track_num': i + 1, 'title': t} for i, t in enumerate(H.TITLES)]})
    H.BC_PAGES[ALBUM] = H.bc_page({'artist': 'Test Band', 'current': {'title': 'Testalbum', 'credits': CREDITS, 'about': ''},
                                   'trackinfo': [{'track_num': i + 1, 'title': t} for i, t in enumerate(H.TITLES)]})
    orig_ws = H.ws_release


    def ws():
        d = orig_ws()
        d['relations'].append({'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}})
        return d


    H.ws_release = ws
    logs = lambda pg, pat: [x[9:] for x in pg.locator('#dci-log li').all_inner_texts() if re.search(pat, x)]
    done = lambda pg, n: H.wait_for(pg, f"[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= {n}", 90)
    SUPP = """[...document.querySelectorAll('.dci-supp-row')].map(tr => [tr.querySelector('.dci-supp-kind').textContent.trim(),
  (tr.children[2].querySelector('strong') || tr.children[2]).textContent.trim(), tr.querySelector('input').checked,
  // ([Z-SUPPTABLE] 3.148.0) the column of the added source: its line and "(tracks …)"
  ((tr.children[5].textContent.replace(/\\s+/g, ' ').trim().match(/\\(([^()]*)\\)$/) || [])[1] || '')])"""
    MARKS = """(name, role) => { const g = [...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === name);
  if (!g) return null; const tr = [...g.querySelectorAll('tr.dci-row')].find(t => t.querySelector('.dci-drole').dataset.raw.trim() === role);
  // ([Z-SRCTAG] 3.127.0) the badges of the row's sources (DG, BC …) and the marks of what differs
  const SH = { dg: 'DG', bc: 'BC', yt: 'YT', text: 'TXT', mb: 'MB', ocr: 'OCR' };
  return tr ? [...tr.querySelectorAll('.dci-srcmarks [data-src], .dci-srcmark')].map(m => m.dataset.src ? SH[m.dataset.src] : m.textContent.trim()) : 'no row'; }"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        pg.wait_for_timeout(500)
        # A) on request only; [3.26.0] the bar only on "+ Supplement" in the head
        closed = pg.evaluate("[!document.querySelector('.dci-suppbar'), document.querySelector('.dci-head [data-act=supp-open]').getAttribute('aria-expanded')]")
        H.open_supp(pg)
        print('A) vor „Ergänzen“ zu:', closed)
        bar = pg.evaluate("[...document.querySelectorAll('.dci-suppbar .dci-supp-btn')].map(b => b.textContent.trim())")
        a_ok = closed == [True, 'false'] and bar == ['＋ Bandcamp testband.bandcamp.com/album/testalbum', '＋ 📄Text …', '＋ 🖼️Images …'] and pg.evaluate("document.querySelector('[data-el=supp]').hidden") \
            and not pg.evaluate("window.__gmXhr.length") and not pg.locator('.dci-srcmark').count()
        print('A) Leiste:', bar, '| Bandcamp-Abrufe:', pg.evaluate("window.__gmXhr.length"), '| Marken:', pg.locator('.dci-srcmark').count())
        results.append(a_ok)
        # B) the list
        pg.click('[data-act=supp-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Added source: Bandcamp/.test(li.textContent))", 60)
        H.wait_for(pg, "!document.querySelector('[data-el=busy]').textContent", 30)
        pg.wait_for_timeout(500)
        items = pg.evaluate(SUPP)
        summary = pg.locator('.dci-supp-head span').first.inner_text()
        hints = pg.evaluate("[...document.querySelectorAll('.dci-supp-row-entry')].map(tr => tr.children[6].textContent.replace(/\\s+/g, ' ').trim())")
        m_bass = pg.evaluate(f"({MARKS})('Bass Man', 'Bass')")
        m_keys = pg.evaluate(f"({MARKS})('Keys Guy', 'Synth')")
        print('B)', summary, '\n  ', items, '\n   Hinweise:', hints, '| Bass Man:', m_bass, '| Keys Guy:', m_keys)
        kinds = {(k, n): (sel, t) for k, n, sel, t in items}
        # ([Z-SUPPTABLE] 3.148.0) more tracks: more precise – preselected
        b_ok = kinds.get(('new role', 'Guitar Guy')) == (True, 'tracks 2') and kinds.get(('new entry', 'Anna Viola')) == (True, 'all tracks') \
            and kinds.get(('new entry', 'Test Band')) == (True, 'all tracks') and kinds.get(('more tracks', 'Keys Guy'), (None, ''))[0] is True \
            and '1, 2' in kinds.get(('more tracks', 'Keys Guy'), (None, ''))[1] and ('not recognized', 'See you on tour.') not in kinds \
            and any(k == 'not recognized' for k, *_ in items) and summary.startswith('confirmed: 1 · new: 3 · differing: 1 · not recognized: 1') \
            and m_bass == ['DG', 'BC'] and m_keys == ['BC ≠'] and any('suggestion: Anna Viola (violist)' in h for h in hints) \
            and any('via the Bandcamp link: Test Band' in h for h in hints)
        results.append(b_ok)
        # [Z-SUPPTOGGLE] (3.132.0) the bar folds on "+ Supplement" also while a supplement is loaded (the button keeps "BC ✓"), and opens again
        f0 = pg.evaluate("[!!document.querySelector('.dci-suppbar'), document.querySelector('.dci-head [data-act=supp-open]').getAttribute('aria-expanded')]")
        pg.click('.dci-head [data-act=supp-open]')
        pg.wait_for_timeout(200)
        f1 = pg.evaluate("[!!document.querySelector('.dci-suppbar'), document.querySelector('.dci-head [data-act=supp-open]').getAttribute('aria-expanded'), document.querySelector('.dci-head [data-act=supp-open]').textContent.replace(/\\s+/g, ' ').trim(), !document.querySelector('[data-el=supp]').hidden]")
        pg.click('.dci-head [data-act=supp-open]')
        pg.wait_for_timeout(200)
        f2 = pg.evaluate("!!document.querySelector('.dci-suppbar')")
        print('B2) Leiste geladen:', f0, '| zu:', f1, '| wieder auf:', f2)
        results.append(f0 == [True, 'true'] and f1[:2] == [False, 'false'] and f1[2].endswith('BC ✓') and f1[3] and f2)
        # [Z-SUPPNAME] (3.143.0; answers of 2026-11-13 16:43, 16:46) the second source is "＋ Source" / "added source" ("supplemented" only
        # for what MusicBrainz had): the button of the head, the bar, its field, the list, the source loaded, the log
        nm = pg.evaluate("""(() => { const h = document.querySelector('.dci-head [data-act=supp-open]');
          return [h.querySelector('span').textContent.trim(), h.title.slice(0, 22), (document.querySelector('.dci-suppbar strong') || {}).textContent,
            ((document.querySelector('.dci-suppbar [data-act=supp-url]') || {}).textContent || '').trim(),
            ((document.querySelector('.dci-supp-fold') || {}).textContent || '').replace(/\\s+/g, ' ').trim(),
            ((document.querySelector('.dci-supp-on') || {}).textContent || '').replace(/\\s+/g, ' ').trim()]; })()""")
        nlog = logs(pg, 'Added source: Bandcamp – ')
        print('B3) Namen:', nm, '|', nlog[:1])
        results.append(nm[:4] == ['Source', 'Add a second source to', 'Add a source:', 'Add'] and nm[4].endswith('From the added source: Bandcamp')
                       and nm[5].endswith('✓ added') and bool(nlog) and not logs(pg, '[Ss]upplement'))
        # C) Test Band and Keys Guy unticked, take over
        pg.evaluate("[...document.querySelectorAll('.dci-supp-row')].find(tr => tr.textContent.includes('Test Band')).querySelector('input').click()")
        pg.evaluate("[...document.querySelectorAll('.dci-supp-row')].find(tr => tr.textContent.includes('Keys Guy')).querySelector('input').click()")
        pg.wait_for_timeout(200)
        pg.click('[data-act=supp-apply]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Used from Bandcamp: 2/.test(li.textContent))", 30)
        # the name search of the new entry runs after MusicBrainz's rate limit (slower when many tests run at once)
        H.wait_for(pg, "[...document.querySelectorAll('section.dci-group')].some(s => s.querySelector('.dci-gname strong').textContent.trim() === 'Anna Viola' && s.querySelector('[data-act=name-use]'))", 30)
        pg.wait_for_timeout(500)
        m_gg = pg.evaluate(f"({MARKS})('Guitar Guy', 'Trumpet')")
        anna = pg.evaluate("[...document.querySelectorAll('section.dci-group')].filter(s => s.querySelector('.dci-gname strong').textContent.trim() === 'Anna Viola').map(s => [s.className.match(/dci-st-(\\w+)/)[1], [...s.querySelectorAll('[data-act=name-use]')].map(b => b.textContent.trim())])")
        left = pg.evaluate(SUPP)
        print('C) Guitar Guy Trumpet:', m_gg, '| Anna Viola:', anna, '| bleibt:', [(k, n) for k, n, *_ in left])
        c_ok = m_gg == ['BC'] and anna and anna[0][0] == 'missing' and anna[0][1] == ['Anna Viola (violist)'] \
            and [(k, n) for k, n, *_ in left] == [('more tracks', 'Keys Guy'), ('new entry', 'Test Band'), ('not recognized', '–')]
        results.append(c_ok)
        # D) staged: the edit note
        pg.evaluate("[...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === 'Anna Viola').querySelector('[data-act=name-use]').click()")
        pg.wait_for_timeout(300)
        H.stage_click(pg, least=3500)
        pg.evaluate("document.querySelectorAll('.dci-subdlg button').forEach(b => { if (/^no$|nein|not now/i.test(b.textContent.trim())) b.click(); })")
        note = pg.evaluate("document.getElementById('edit-note-text').value").splitlines()
        print('D) Notiz:', [l for l in note if not l.startswith('Script')][:6])
        # ([F-NOTECOUNT] 3.152.0) the relationships of the added source counted apart
        d_ok = note[0] == 'Source: https://www.discogs.com/release/1234' and note[1] == f'Also from: {ALBUM}' \
            and any('; added 5 credit relationships from Bandcamp (5 recording)' in l for l in note) \
            and any(l.startswith('1 credit also in Bandcamp; added from Bandcamp only: Guitar Guy, trumpet (tracks 2); Anna Viola, viola (all tracks).') for l in note) \
            and any(l.startswith('Sources differ: Keys Guy, synthesizer – Discogs: 2, Bandcamp: 1, 2; kept Discogs') for l in note)
        results.append(d_ok)
        # G) a typed source that is not linked
        H.open_supp(pg)
        pg.fill('[data-f=supp-url]', 'https://www.discogs.com/release/1234')
        pg.click('[data-act=supp-url]'); pg.wait_for_timeout(400)
        same = pg.locator('.dci-msg').all_inner_texts()
        H.open_supp(pg)
        pg.fill('[data-f=supp-url]', OTHER + '?from=x')
        pg.click('[data-act=supp-url]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Added source: Bandcamp/.test(li.textContent)).length >= 2", 60)
        H.wait_for(pg, "!document.querySelector('[data-el=busy]').textContent", 30)
        pg.wait_for_timeout(500)
        chip = pg.locator('.dci-supp-on').all_inner_texts()
        items_g = pg.evaluate(SUPP)
        print('G) gleiche Quelle:', [m for m in same if 'already' in m][:1], '| Chip:', chip, '| Liste:', [(k, n, t) for k, n, _, t in items_g])
        g_ok = any('That is the source loaded already.' in m for m in same) and chip and 'otherband.bandcamp.com/album/live' in chip[0] \
            and ('new role', 'Drum Guy', 'tracks 3') in [(k, n, t) for k, n, _, t in items_g]
        results.append(g_ok)
        # E) delete the stored import
        H.src_menu(pg)
        pg.select_option('[data-f=discogs-pick]', 'discogs|1234')
        done(pg, 2)
        pg.wait_for_timeout(500)
        picked = pg.evaluate(f"Object.keys(JSON.parse(localStorage.getItem('dci-source-pick') || '{{}}'))")
        H.src_menu(pg, 'forget-open')
        asked = pg.locator('.dci-forget strong').inner_text()
        pg.click('[data-act=forget-do]')
        done(pg, 1)
        pg.wait_for_timeout(800)
        after = pg.evaluate("localStorage.getItem('dci-source-pick')")
        first = pg.locator('#dci-log li').first.inner_text()
        print('E) gewählt vorher:', picked, '|', asked, '| nachher:', after, '| Protokoll beginnt:', first[9:80], '| Liste:',
              pg.evaluate("document.querySelector('[data-el=supp]').hidden"), '| Marken:', pg.locator('.dci-srcmark').count())
        e_ok = picked == [H.REL] and asked == 'Delete the stored import of this release?' and after is None and 'Stored import of this release deleted' in first \
            and pg.evaluate("document.querySelector('[data-el=supp]').hidden") and not pg.locator('.dci-srcmark').count() \
            and not logs(pg, 'Added source:') and bool(logs(pg, 'Import complete'))
        results.append(e_ok)
        print('Fehler:', errs)
        results.append(not errs)
        # F) the old script on the page
        old = ctx.new_page()
        old.goto(f'https://musicbrainz.org/release/{H.REL}/edit-relationships')
        old.add_script_tag(content="const s = document.createElement('style'); s.id = 'dci-styles'; document.head.appendChild(s);")
        old.add_script_tag(content=H.MAIN)
        old.wait_for_timeout(800)
        f1 = [old.locator('#dci-twice').count(), old.locator('#dci-open').count()]
        second, _ = H.open_mb_edit(ctx, companion=False)
        second.wait_for_selector('#dci-open', timeout=20000)
        second.evaluate("const s = document.createElement('style'); s.id = 'dci-styles'; document.head.appendChild(s);")
        second.wait_for_timeout(3500)
        f2 = second.locator('#dci-twice').inner_text() if second.locator('#dci-twice').count() else ''
        print('F) zuerst das alte:', f1, '| danach:', f2[:90])
        results.append(f1 == [1, 0] and f2.startswith('Two importer scripts are running on this page'))
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_supptable3148():
    """Credits Importer 3.148.0 (collected items Z-SUPPTABLE, Z-SRCTRUST, Z-OCRNAMES): the table of an added source and the trust of the
    sources. Discogs imported (with "J. Olski – Artwork", not in MusicBrainz); Bandcamp added: "Bass Man – bass" (the same),
    "Twelve-String Guitar: Guitar Guy" (Discogs: guitar – an instrument below it), "Keys Guy – synth (tracks 1, 3)" (Discogs: track 2 –
    a contradiction) and "Artwork: James Olski" (the full name of J. Olski).
    A) One table: Kind, Name, MB relationship, a column for Discogs, one for Bandcamp, "MusicBrainz has". Only the more precise
       instrument (preselected), the contradiction (preselected: Bandcamp is above Discogs in the trust; below it "⚖ Bandcamp chosen
       over Discogs: higher in the trust of the sources (⚙ Settings → Sources)") and the full name (preselected) – no new entry James
       Olski, no row for Bass Man or the artwork (confirmed: 2).
    B) ⚙ Settings → Sources: "Trust of the sources" – MusicBrainz first (fixed), then Text from images, Wikidata, Wikipedia, Bandcamp,
       Discogs, YouTube, Pasted text; ▲ of Discogs: stored, logged; the contradiction now unticked, "Discogs chosen over Bandcamp".
       Ticked by hand and "↺ Default order": stored no more, the tick by hand stays, "Bandcamp chosen over Discogs" again.
    C) The link of the reason opens ⚙ Settings at "Sources".
    D) Taken over: Guitar Guy plays the twelve-string guitar, Keys Guy tracks 1 and 3, the entry is called James Olski; staged, the
       edit note says so ("took Bandcamp (more precise)", "(full name)").
    E) The names of a supplement: initials ("J. Olski" – "James Olski", "J. S. Bach") and slips of reading an image ("Drurn" – "Drum",
       "0" – "o", "l" – "I" – "1") in the script's own functions (Node).
    (3.235.0) Run with S575 off (rules_off_cases.json): with it, "tracks 1, 3" against "track 2" are no contradiction – the tracks of
    both (smoke/t_twosources.py)."""
    import json
    import re
    import subprocess

    H.attr(9131, 'twelve-string guitar', 14, 229)
    H.attr(9132, 'fretless bass', 14, 70)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    ALBUM = 'https://testband.bandcamp.com/album/testalbum'
    BAND = 'https://testband.bandcamp.com/'
    H.ARTISTS[3040] = (H.uid('dddddddd', 40), 'Test Band')
    H.BC_ARTISTS[BAND] = H.ARTISTS[3040]
    H.RELEASE_AC[:] = [(H.ARTISTS[3040][0], 'Test Band', 'Test Band', '')]
    H.MB_SEARCH['artist'] = [{'id': H.uid('dddddddd', 43), 'name': 'James Olski', 'disambiguation': 'painter', 'score': 100}]
    H.JS_ARTISTS[H.uid('dddddddd', 43)] = (3943, 'James Olski')  # (3.152.0) staged: named in the edit note
    dg = H.discogs_release()
    dg['extraartists'].append({'name': 'J. Olski', 'anv': '', 'role': 'Artwork', 'tracks': '', 'id': 3098, 'join': ''})
    H.DG_API[f'/releases/{H.DISCOGS_ID}'] = dg
    CREDITS = 'Bass Man – bass\nTwelve-String Guitar: Guitar Guy\nKeys Guy – synth (tracks 1, 3)\nArtwork: James Olski\nFretless Bass: Bass Man (track 2)'
    H.BC_PAGES[ALBUM] = H.bc_page({'artist': 'Test Band', 'current': {'title': 'Testalbum', 'credits': CREDITS, 'about': ''},
                                   'trackinfo': [{'track_num': i + 1, 'title': t} for i, t in enumerate(H.TITLES)]})
    orig_ws = H.ws_release

    def ws():
        d = orig_ws()
        d['relations'].append({'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}})
        return d

    H.ws_release = ws
    ROWS = """[...document.querySelectorAll('.dci-supp-row')].map(tr => [tr.querySelector('.dci-supp-kind').textContent.trim(),
      (tr.children[2].querySelector('strong') || tr.children[2]).textContent.trim(), tr.querySelector('input').checked,
      tr.children[4].textContent.replace(/\\s+/g, ' ').trim(), tr.children[5].textContent.replace(/\\s+/g, ' ').trim()])"""
    WHY = "[...document.querySelectorAll('.dci-supp-why')].map(tr => tr.textContent.replace(/\\s+/g, ' ').trim())"
    TRUST = "[...document.querySelectorAll('[data-srctrust] li')].map(li => li.textContent.replace(/[▲▼🔒⠿]/g, '').replace(/\\s+/g, ' ').trim())"
    logs = lambda pg, pat: [x[9:] for x in pg.locator('#dci-log li').all_inner_texts() if re.search(pat, x)]
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 500)
        H.open_supp(pg)
        pg.click('[data-act=supp-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Added source: Bandcamp/.test(li.textContent))", 60)
        H.wait_for(pg, "!document.querySelector('[data-el=busy]').textContent", 30)
        H.settle(pg, 500)
        heads = pg.evaluate("[...document.querySelectorAll('.dci-supp-table thead th')].map(th => th.textContent.trim())")
        rows = pg.evaluate(ROWS)
        why = pg.evaluate(WHY)
        summary = pg.locator('.dci-supp-head span').first.inner_text()
        print('A)', heads, '\n  ', rows, '\n   Grund:', why, '|', summary)
        by = {(k, n): (sel, m, a) for k, n, sel, m, a in rows}
        g = by.get(('more precise', 'Guitar Guy'), (None, '', ''))
        k = by.get(('differs', 'Keys Guy'), (None, '', ''))
        o = by.get(('full name', 'J. Olski'), (None, '', ''))
        # ((review) the fretless bass on one of Bass Man's tracks: a new role there, not his bass on every track made more precise)
        results.append(heads == ['Use', 'Kind', 'Name', 'MB relationship', 'Discogs', 'Bandcamp', 'MusicBrainz has'] and len(rows) == 4
                       and by.get(('new role', 'Bass Man'), (None,))[0] is True and ('more precise', 'Bass Man') not in by
                       and g[0] is True and 'guitar (all tracks)' in g[1] and 'Twelve-String Guitar: Guitar Guy' in g[2] and 'twelve-string guitar' in g[2]
                       and k[0] is True and '(tracks 2)' in k[1] and '(tracks 1, 3)' in k[2] and o[0] is True and o[1] == 'J. Olski' and o[2] == 'James Olski'
                       and why == ['⚖ Bandcamp chosen over Discogs: higher in the trust of the sources (⚙ Settings → Sources)']
                       and summary == 'confirmed: 2 · new: 1 · differing: 1 · not recognized: 0 · more precise: 2')
        # B) the trust list
        H.open_settings(pg, 'sources')
        t0 = pg.evaluate(TRUST)
        fixed = pg.evaluate("[document.querySelector('[data-srctrust] li').getAttribute('aria-disabled'), !document.querySelector('[data-srctrust] li:first-child [data-act]'), !!document.querySelector('[data-act=srctrust-reset]:disabled')]")
        pg.click('[data-act=srctrust-move][data-src=discogs][data-dir="-1"]')
        H.settle(pg, 200)
        t1 = pg.evaluate(TRUST)
        stored = pg.evaluate("JSON.parse(localStorage.getItem('dci-source-trust') || 'null')")
        k1 = [x for x in pg.evaluate(ROWS) if x[1] == 'Keys Guy']
        why1 = pg.evaluate(WHY)
        lg = logs(pg, 'Trust of the sources:')
        print('B) Liste:', t0, fixed, '| ▲ Discogs:', t1[4:6], stored, '| Keys Guy:', k1[0][2] if k1 else None, why1, '| Log:', lg[:1])
        results.append(t0 == ['MusicBrainz', 'Text from images', 'Wikidata', 'Wikipedia', 'Bandcamp', 'Discogs', 'YouTube', 'Pasted text'] and fixed == ['true', True, True]
                       and t1[4:6] == ['Discogs', 'Bandcamp'] and stored[:5] == ['ocr', 'wikidata', 'wikipedia', 'discogs', 'bandcamp'] and k1 and k1[0][2] is False
                       and why1 == ['⚖ Discogs chosen over Bandcamp: higher in the trust of the sources (⚙ Settings → Sources)']
                       and lg and lg[0].startswith('Trust of the sources: MusicBrainz › Text from images › Wikidata › Wikipedia › Discogs › Bandcamp'))
        pg.evaluate("[...document.querySelectorAll('.dci-supp-row')].find(tr => tr.textContent.includes('Keys Guy')).querySelector('input').click()")
        H.settle(pg, 200)
        pg.click('[data-act=srctrust-reset]')
        H.settle(pg, 200)
        t2 = pg.evaluate(TRUST)
        stored2 = pg.evaluate("localStorage.getItem('dci-source-trust')")
        k2 = [x for x in pg.evaluate(ROWS) if x[1] == 'Keys Guy']
        why2 = pg.evaluate(WHY)
        print('B2) ↺:', t2[4:6], stored2, '| Keys Guy:', k2[0][2] if k2 else None, why2)
        results.append(t2 == t0 and stored2 is None and k2 and k2[0][2] is True and why2 and why2[0].startswith('⚖ Bandcamp chosen over Discogs'))
        # C) the link of the reason
        pg.locator('.dci-head [data-act=settings-open]').evaluate('b => b.click()')
        H.settle(pg, 200)
        H.open_settings(pg, 'general')
        pg.locator('.dci-head [data-act=settings-open]').evaluate('b => b.click()')
        H.settle(pg, 200)
        pg.click('.dci-supp-why [data-act=trust-open]')
        H.settle(pg, 300)
        c = pg.evaluate("[!document.querySelector('[data-el=settings]').hidden, (document.querySelector('[data-el=settings] .dci-set-tab[aria-selected=true]') || {}).dataset.topic, !!document.querySelector('[data-srctrust]')]")
        print('C) Einstellungen:', c)
        results.append(c == [True, 'sources', True])
        pg.locator('.dci-head [data-act=settings-open]').evaluate('b => b.click()')
        H.settle(pg, 200)
        # D) taken over and staged
        pg.click('[data-act=supp-apply]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Used from Bandcamp: 4/.test(li.textContent))", 30)
        # the full name looked up again: its suggestion chosen (the edit note names only what has a MusicBrainz entry)
        H.wait_for(pg, "[...document.querySelectorAll('section.dci-group')].some(s => s.querySelector('.dci-gname strong').textContent.trim() === 'James Olski' && s.querySelector('[data-act=name-use]'))", 30)
        pg.evaluate("[...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === 'James Olski').querySelector('[data-act=name-use]').click()")
        H.settle(pg, 800)
        # ((3.152.0) the artwork's type chosen, so that it is staged – the edit note names only what is in the editor)
        pg.select_option("section.dci-group:has(.dci-gname strong:text-is('James Olski')) tr.dci-row [data-f=type]", label='design')
        H.settle(pg, 300)
        names = pg.evaluate("[...document.querySelectorAll('section.dci-group .dci-gname strong')].map(s => s.textContent.trim())")
        gg = pg.evaluate("[...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === 'Guitar Guy').querySelector('[data-f=primary]').value")
        left = pg.evaluate("document.querySelectorAll('.dci-supp-row').length")
        H.stage_click(pg, least=3500)
        pg.evaluate("document.querySelectorAll('.dci-subdlg button').forEach(b => { if (/^no$|nein|not now/i.test(b.textContent.trim())) b.click(); })")
        note = pg.evaluate("document.getElementById('edit-note-text').value")
        print('D) Namen:', names, '| Guitar Guy:', gg, '| übrig:', left, '| Notiz:', [l for l in note.splitlines() if 'differ' in l or 'precise' in l])
        results.append('James Olski' in names and 'J. Olski' not in names and gg == 'twelve-string guitar' and left == 0
                       and 'Sources differ: Keys Guy, synthesizer – Discogs: 2, Bandcamp: 1, 3; took Bandcamp.' in note
                       and 'More precise in Bandcamp: Guitar Guy, instrument · guitar → instrument · twelve-string guitar; J. Olski → James Olski (full name).' in note)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    # E) the functions of the names (Node)
    src = H.MAIN
    fold = ''.join(re.search(rf"\n  const {n} = .*?;\n", src).group(0) for n in ('norm', 'nameKey', 'ocrFold'))
    ini = re.search(r"\n  function initialsMatch\(k1, k2\) \{.*?\n  \}\n", src, re.S).group(0)
    js = fold + ini + """
const out = [ocrFold('Drurn Guy') === ocrFold('Drum Guy'), ocrFold('B0b Ian') === ocrFold('Bob lan'), ocrFold('Anna 1ee') === ocrFold('Anna Lee'),
  ocrFold('Bob Produser') === ocrFold('Bob Producer'), ocrFold('Ilse Berg') === ocrFold('Lise Berg'), ocrFold('Kai Ito') === ocrFold('Kal Ito'), ocrFold('DRURN GUY') === ocrFold('Drum Guy'), initialsMatch('j olski', 'james olski'), initialsMatch('james olski', 'j olski'),
  initialsMatch('j s bach', 'johann sebastian bach'), initialsMatch('a smith', 'b smith'), initialsMatch('j olski', 'james olsen'),
  initialsMatch('olski', 'james olski'), initialsMatch('j sebastian bach', 'johann s bach'), initialsMatch('james olski', 'james olski')];
console.log(JSON.stringify(out));"""
    e = json.loads(subprocess.run(['node', '-e', js], capture_output=True, text=True).stdout)
    print('E) Namen:', e)
    results.append(e == [True, True, True, False, False, False, True, 1, -1, 1, None, None, None, None, 0])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_wiki3149():
    """Credits Importer 3.149.0 (collected items Z-WIKI, Z-WIKISUPP, Z-WIKILINK, Z-WIKIDATA, Z-WIKIBG, Z-WIKILANGS): Wikipedia's infobox as a
    source. The release group links to the Wikidata item Q900 (articles en, de, fi); en: recorded "March 2001" at Abbey Road Studios,
    producers Bob Producer and Wiki Prod, label Sony, genres, a track list of three and a bonus track; de: "1.–3. März 2001"; Wikidata:
    producers Q910 (Bob Producer) and Q911 (Wiki Prod, linked to MusicBrainz).
    A) In the background after the import (Discogs): "Wikipedia read in the background: …Q900", added as "Wikipedia (all languages)".
       The table: Bob Producer and Abbey Road Studios differ (tracks 1–3 – only the main track list – against all), Wikipedia chosen
       over Discogs by the trust; Wiki Prod a new entry found through its Wikidata link. (3.235.0, S575) Bob Producer "fewer tracks": Discogs
       names no tracks for him – the tracks Wikipedia names (narrowed, preselected; the trust only for the studio, a company). Below its head: read en · de, the main track
       list, fi as not read; the label Sony as a hint.
    B) The date of the more precise language (de) is in the dates of the notes.
    C) Source ▾ "Wikipedia in the background" switched off: stored, logged.
    D) An article as the source (its address in Source ▾): its rows, the languages below the head; no background reading then.
    E) Node: templates, lists and dates of wikitext; two languages merged – the more precise date, a contradiction kept; (review) dates
       with a month's name, links to other languages, a template not closed, French track lists, one line a producer."""
    import json
    import re
    import subprocess

    H.MB_EXTRA[H.RG] = [{'target-type': 'url', 'type': 'wikidata', 'url': {'resource': 'https://www.wikidata.org/wiki/Q900'}}]
    EN = """{{Infobox album
| name = Testalbum
| recorded = March 2001<ref>x</ref>
| studio = [[Abbey Road Studios]], London
| producer = {{hlist|[[Bob Producer]]|[[Wiki Prod]]}}
| label = [[Sony Music|Sony]]
| genre = {{hlist|[[Rock music|Rock]]|Pop}}
}}
{{Track listing
| title1 = Song One | title2 = Song Two | title3 = Song Three
}}
{{Track listing
| headline = Bonus tracks
| title4 = Song Four
}}"""
    DE = """{{Infobox Musikalbum
| Aufnahme = 1.–3. März 2001
| Studio = [[Abbey Road Studios]]
}}"""
    H.WIKI_PAGES[('en', 'Testalbum (album)')] = {'text': EN, 'qid': 'Q900', 'langlinks': [('de', 'Testalbum'), ('fi', 'Testalbumi')]}
    H.WIKI_PAGES[('de', 'Testalbum')] = {'text': DE, 'qid': 'Q900'}
    H.WD_ITEMS['Q900'] = {'claims': {'P162': ['Q910', 'Q911']}, 'sitelinks': {'enwiki': 'Testalbum (album)', 'dewiki': 'Testalbum', 'fiwiki': 'Testalbumi'}}
    H.WD_ITEMS['Q910'] = {'labels': {'en': 'Bob Producer'}}
    H.WD_ITEMS['Q911'] = {'labels': {'en': 'Wiki Prod'}}
    H.WIKI_QIDS[('en', 'Abbey Road Studios')] = 'Q920'
    H.WEB_URLS['https://www.wikidata.org/wiki/Q911'] = (H.uid('dddddddd', 51), 'Wiki Prod')
    ROWS = """[...document.querySelectorAll('.dci-supp-row')].map(tr => [tr.querySelector('.dci-supp-kind').textContent.trim(),
      (tr.children[2].querySelector('strong') || tr.children[2]).textContent.trim(), tr.querySelector('input').checked, tr.children[5].textContent.replace(/\\s+/g, ' ').trim(),
      tr.children[6].textContent.replace(/\\s+/g, ' ').trim()])"""
    logs = lambda pg, pat: [x[9:] for x in pg.locator('#dci-log li').all_inner_texts() if re.search(pat, x)]
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Added source: Wikipedia/.test(li.textContent))", 90)
        H.wait_for(pg, "!document.querySelector('[data-el=busy]').textContent", 30)
        H.settle(pg, 1500)
        rows = pg.evaluate(ROWS)
        why = pg.evaluate("[...document.querySelectorAll('.dci-supp-why')].map(tr => tr.textContent.replace(/\\s+/g, ' ').trim())")
        langs = pg.evaluate("[...document.querySelectorAll('[data-el=supp] [data-el=wiki-langs] p')].map(p => p.textContent.replace(/\\s+/g, ' ').trim())")
        hint = pg.evaluate("(document.querySelector('[data-el=supp] [data-el=label-hint]') || {}).textContent || ''")
        on = pg.evaluate("[...document.querySelectorAll('.dci-supp-on')].map(x => x.textContent.replace(/\\s+/g, ' ').trim())")
        bg = logs(pg, 'Wikipedia read in the background')
        print('A)', bg[:1], on, '\n  ', rows, '\n   Grund:', why, '\n   Sprachen:', langs, '| Hinweis:', hint.strip()[:90])
        by = {(k, n): (sel, a, m) for k, n, sel, a, m in rows}
        results.append(bool(bg) and 'Q900' in bg[0] and any('Wikipedia (all languages) ✓ added' in x for x in on)
                       and by.get(('fewer tracks', 'Bob Producer'), (None,))[0] is True and by.get(('fewer tracks', 'Bob Producer'), (0, ''))[1].endswith('(tracks 1, 2, 3)')
                       and by.get(('differs', 'Abbey Road Studios'), (None,))[0] is True
                       and by.get(('new entry', 'Wiki Prod'), (None,))[0] is True and 'Wiki Prod' in by.get(('new entry', 'Wiki Prod'), (0, '', ''))[2]
                       and why and why.count('Discogs names no tracks for it – the tracks Wikipedia names') == 1
                       and all(w.startswith('⚖ Wikipedia chosen over Discogs') for w in why if not w.startswith('Discogs names no tracks'))
                       and langs and langs[0].startswith('Read from Wikipedia: en · de · for the 3 tracks of the main track list') and any('not read by the script: fi' in x for x in langs)
                       and 'Sony' in hint)
        # B) the date of the more precise language among the dates of the notes
        dates = pg.evaluate("document.getElementById('dci-overlay').textContent")
        found = '2001-03-01' in dates or '1.–3. März 2001' in dates
        print('B) Datum im Dashboard:', found)
        results.append(found)
        # C) the switch in Source ▾
        H.src_menu(pg)
        c0 = pg.evaluate("document.querySelector('[data-f=wiki-bg]').checked")
        pg.click('[data-f=wiki-bg]')
        H.settle(pg, 200)
        c1 = [pg.evaluate("localStorage.getItem('dci-wiki-bg')"), logs(pg, 'Wikipedia in the background: off')]
        print('C) Schalter:', c0, c1)
        results.append(c0 is True and c1[0] == 'false' and bool(c1[1]))
        # D) an article as the source
        H.src_menu(pg)
        pg.fill('[data-f=discogs-input]', 'https://en.wikipedia.org/wiki/Testalbum_(album)')
        pg.click('[data-act=discogs-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
        H.settle(pg, 1500)
        names = pg.evaluate("[...document.querySelectorAll('section.dci-group .dci-gname strong')].map(s => s.textContent.trim())")
        langs2 = pg.evaluate("[...document.querySelectorAll('[data-el=wiki-langs] p')].map(p => p.textContent.replace(/\\s+/g, ' ').trim())")
        print('D) Einträge:', names, '| Sprachen:', langs2)
        results.append(set(names) >= {'Bob Producer', 'Wiki Prod', 'Abbey Road Studios'} and 'Song' not in ' '.join(names)
                       and langs2 and langs2[0].startswith('Read from Wikipedia: en') and len(logs(pg, 'Wikipedia read in the background')) == 1)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    # E) Node
    js = """global.localStorage = { getItem: () => null, setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]); const W = m.SOURCES.wikipedia;
const t = W.wikiTemplates('{{Infobox album | recorded = {{start date|1975|1|16}} | producer = {{flatlist|\\n* [[A B|Ann B]]\\n* C D}} | studio = [[X Studio]]<br />[[Y Hall]], Paris <!-- c -->}}')[0];
const links = []; const prod = W.wikiPlain(t.params.producer, links);
const a = (lang, rec) => ({ lang, box: true, links: [], values: { recorded: [rec], studio: [], venue: [], producer: [], label: [], genre: [] } });
const mg = W.mergeArticles([a('en', 'January 1975'), a('de', '16. Januar 1975'), a('fr', '1974')]);
const more = ['{{dts|1975|April|23}}', '{{date|23|avril|1975}}', '{{ill|Jan Nowak|pl|Jan Nowak (muzyk)}}', '{{仮リンク|山田太郎|en|Taro Yamada}}', '{{sortname|Ann|Lee}}', 'A &amp; B&#39;s &quot;C&quot;']
  .map((x) => W.wikiPlain(x).join('|'));
const broken = W.wikiTemplates('{{cite web|url=x\\n{{Infobox album | producer = Z}}').map((x) => x.name);
const fr = W.wikiTemplates('{{Liste des titres | titre1 = Un | titre2 = Deux }}')[0];
console.log(JSON.stringify([t.name, W.wikiPlain(t.params.recorded), prod, links.map((l) => l.title), W.wikiPlain(t.params.studio), mg.values.recorded, mg.values.recordedAlt, mg.conflicts.length,
  W.pageId('https://de.m.wikipedia.org/wiki/Diamonds_%26_Rust'), W.urlKey('http://wikidata.org/entity/q42'), more, broken, Object.keys(fr.params),
  W.infoboxText({ producer: ['Earth, Wind & Fire', 'X'] }, '')]));"""
    out = subprocess.run(['node', '-e', js, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'mb-vibecode-credits-importer.user.js')], capture_output=True, text=True)
    print('E)', out.stdout.strip(), out.stderr[-300:])
    e = json.loads(out.stdout or 'null')
    results.append(e == ['Infobox album', ['1975-01-16'], ['Ann B', 'C D'], ['A B'], ['X Studio', 'Y Hall, Paris'], ['16. Januar 1975'], ['1974'], 1,
                         'de:Diamonds & Rust', 'https://www.wikidata.org/wiki/Q42',
                         ['1975 April 23', '23 avril 1975', 'Jan Nowak', '山田太郎', 'Ann Lee', 'A & B\'s "C"'], ['Infobox album'], ['titre1', 'titre2'],
                         'Produced by Earth, Wind & Fire\nProduced by X'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_suppwords3188():
    """Credits Importer 3.188.0 (collected item Z-SUPPWORDS; rules S326, S327): Discogs imported – Lucia Guy "Drums, Percussion,
    Electronics [Cracklebox], Voice" and "Liner Notes [Spanish]", Bass Man "Bass"; her instruments put on the release. Bandcamp added:
    "Lucia Guy - drums, percussion, cracklebox, voice", "Bass Man - bass", "Spanish liner notes, Lucia Guy" (a line the reader cannot
    read) and "Great sleeve notes, John Unknown".
    A) Nothing new: no row "new role" for cracklebox, voice or bass – the same words as Discogs's, whatever the rules make of them and
       although the rows stand on the release now.
    B) The safety net: "Spanish liner notes, Lucia Guy" is not "not recognized" – below the table "1 line recognised as known", with
       the entry and role it was matched to and the rule S327; the line with the unknown name stays "not recognized"."""
    ALBUM = 'https://testband.bandcamp.com/album/testalbum'
    BAND = 'https://testband.bandcamp.com/'
    H.ARTISTS[3040] = (H.uid('dddddddd', 40), 'Test Band')
    H.BC_ARTISTS[BAND] = H.ARTISTS[3040]
    H.RELEASE_AC[:] = [(H.ARTISTS[3040][0], 'Test Band', 'Test Band', '')]
    H.ARTISTS[3401] = (H.uid('dddddddd', 3401), 'Lucia Guy')
    dg = H.discogs_release()
    dg['extraartists'] = [{'name': 'Lucia Guy', 'anv': '', 'role': 'Drums, Percussion, Electronics [Cracklebox], Voice', 'tracks': '', 'id': 3401, 'join': ''},
                          {'name': 'Lucia Guy', 'anv': '', 'role': 'Liner Notes [Spanish]', 'tracks': '', 'id': 3401, 'join': ''},
                          {'name': 'Bass Man', 'anv': '', 'role': 'Bass', 'tracks': '', 'id': 3003, 'join': ''}]
    for tr_ in dg['tracklist']:
        tr_['extraartists'] = []
    dg['companies'] = []
    H.DG_API[f'/releases/{H.DISCOGS_ID}'] = dg
    CREDITS = 'Lucia Guy - drums, percussion, cracklebox, voice\nBass Man - bass\nSpanish liner notes, Lucia Guy\nGreat sleeve notes, John Unknown'
    H.BC_PAGES[ALBUM] = H.bc_page({'artist': 'Test Band', 'current': {'title': 'Testalbum', 'credits': CREDITS, 'about': ''},
                                   'trackinfo': [{'track_num': i + 1, 'title': x} for i, x in enumerate(H.TITLES)]})
    orig_ws = H.ws_release

    def ws():
        d = orig_ws()
        d['relations'].append({'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}})
        return d

    H.ws_release = ws
    ROWS = """[...document.querySelectorAll('.dci-supp-row')].map(tr => [tr.querySelector('.dci-supp-kind').textContent.trim(),
      (tr.children[2].querySelector('strong') || tr.children[2]).textContent.trim(), tr.children[5].textContent.replace(/\\s+/g, ' ').trim()])"""
    results = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 500)
            key = pg.evaluate("(name) => [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name).dataset.group", 'Lucia Guy')
            pg.click(f'section[data-group="{key}"] [data-act=insts-set][data-insts=release]')
            H.settle(pg, 500)
            H.open_supp(pg)
            pg.click('[data-act=supp-load]')
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Added source: Bandcamp/.test(li.textContent))", 60)
            H.wait_for(pg, "!document.querySelector('[data-el=busy]').textContent", 30)
            H.settle(pg, 500)
            rows = pg.evaluate(ROWS)
            summary = pg.locator('.dci-supp-head span').first.inner_text()
            print('A)', rows, '|', summary)
            results.append(not any(r[0] in ('new role', 'new entry') for r in rows) and 'new: 0' in summary)
            known = pg.evaluate("[...document.querySelectorAll('[data-el=supp-known] li')].map(li => li.textContent.replace(/\\s+/g, ' ').trim())")
            head = pg.evaluate("((document.querySelector('[data-el=supp-known] summary') || {}).textContent || '').replace(/\\s+/g, ' ').trim()")
            print('B)', known, '|', head, '| Fehler:', errs)
            results.append(known == ['Spanish liner notes, Lucia Guy → Lucia Guy: Liner Notes [Spanish]'] and head.startswith('1 line recognised as known') and 'S327' in head
                           and [r[0] for r in rows] == ['not recognized'] and 'John Unknown' in rows[0][2] and not errs)
            b.close()
    finally:
        H.ws_release = orig_ws
        H.DG_API.pop(f'/releases/{H.DISCOGS_ID}', None)
        H.BC_PAGES.pop(ALBUM, None)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_wikisemi3187():
    """Credits Importer 3.187.0 (collected item Z-WIKISEMI): Wikipedia's infobox with two periods in "recorded" ("December 11–12, 2015;
    May 26–27, 2016") and a studio, on a release of three media whose Discogs notes give each disc its days.
    A) Wikipedia's studio is read (confirmed by the notes' studio) – until 3.186.0 the line with two periods was not read at all.
    B) No date "Date 1" without a group in the pool, no message about a date without a word of its group; the days of the notes stay
       on their discs."""
    import re
    media0 = H.MEDIA
    H.MEDIA = [1, 1, 2]
    orig = H.discogs_release

    def rel():
        d = orig()
        d['notes'] = ('All music recorded ... at Orange Music Sound Studios in West Orange, New Jersey, on May 27, 2016 (Disc 1), May 26, 2016 (Disc 2) and '
                      'December 11 & 12, 2015 (Disc 3)')
        d['companies'] = []
        return d
    H.discogs_release = rel
    H.MB_EXTRA[H.RG] = [{'target-type': 'url', 'type': 'wikidata', 'url': {'resource': 'https://www.wikidata.org/wiki/Q901'}}]
    H.WIKI_PAGES[('en', 'Sacred Ceremonies')] = {'text': """{{Infobox album
| name = Sacred Ceremonies
| recorded = December 11–12, 2015; May 26–27, 2016
| studio = Orange Music Sound Studios, West Orange, New Jersey
}}""", 'qid': 'Q901', 'langlinks': []}
    H.WD_ITEMS['Q901'] = {'claims': {}, 'sitelinks': {'enwiki': 'Sacred Ceremonies'}}
    results = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Added source: Wikipedia/.test(li.textContent))", 90)
            H.wait_for(pg, "!document.querySelector('[data-el=busy]').textContent", 30)
            H.settle(pg, 1500)
            added = [x[9:] for x in pg.locator('#dci-log li').all_inner_texts() if re.search('Added source: Wikipedia', x)]
            print('A)', added)
            results.append(bool(added) and '1 confirmed' in added[0] and '0 not recognized' in added[0])
            pool = pg.evaluate(f"JSON.parse(localStorage.getItem('dci-date-pool:{H.REL}') || '[]').map(d => d.name || '')")
            msgs = ' '.join(pg.locator('#dci-overlay .dci-msg').all_inner_texts())
            mx = pg.evaluate(f"JSON.parse(localStorage.getItem('dci-date-matrix:{H.REL}') || '{{}}')")
            print('B) Pool:', pool, '| Zellen Performance:', len([c for c in mx.get('cells', []) if c['col'] == 'performance']), '| Fehler:', errs)
            results.append(not any(n.startswith('Date ') for n in pool) and 'no word naming its group' not in msgs and len([c for c in mx.get('cells', []) if c['col'] == 'performance']) == 5 and not errs)
            b.close()
    finally:
        H.discogs_release = orig
        H.MEDIA = media0
        H.MB_EXTRA.pop(H.RG, None)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_wikifail3149():
    """Credits Importer 3.149.0 (review of Z-WIKIBG): the release group's Wikidata item has no article with an album's infobox – the
    background reading says so in the log only: no error at the top, the messages of the import stay, no added source."""
    import re
    H.MB_EXTRA[H.RG] = [{'target-type': 'url', 'type': 'wikidata', 'url': {'resource': 'https://www.wikidata.org/wiki/Q901'}}]
    H.WD_ITEMS['Q901'] = {'sitelinks': {'enwiki': 'Nothing here'}}
    H.WIKI_PAGES[('en', 'Nothing here')] = {'text': 'Nothing here is a word.'}
    logs = lambda pg, pat: [x[9:] for x in pg.locator('#dci-log li').all_inner_texts() if re.search(pat, x)]
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Wikipedia in the background: not read/.test(li.textContent))", 90)
        H.settle(pg, 500)
        err = pg.evaluate("[...document.querySelectorAll('[data-el=msgs] .dci-msg-error')].map(m => m.textContent.trim())")
        supp = pg.evaluate("document.querySelector('[data-el=supp]').hidden")
        print('Protokoll:', logs(pg, 'Wikipedia in the background')[:2], '| Fehler oben:', err, '| keine Quelle:', supp)
        results.append(bool(logs(pg, 'not read – No infobox')) and not err and supp)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_quickfill3150():
    """Credits Importer 3.150.0 (collected items Z-QUICKFILL, Z-QUICKFILL2; Beta): "Credit fill" in the relationship editor.
    A) Off at first: no button; ⚙ Settings → Beta is no longer greyed and has its switch (off).
    B) Switched on: "Credit fill" beside "Import credits …", stored.
    C) Track 1 has Drum Guy (drums) and its work, tracks 2–4 nothing: the window offers drums for tracks 2, 3, 4 ("as tracks 1 have
       them"); "Fill all" adds the three relationships to the editor, the edit note names the recording copied from; the statistics
       count it only once MusicBrainz has them after "Enter edit" (3.152.0, F-QFSTATS – fable3152 C). (3.195.0, Z-QFHIDE, S352) Then
       every recording has relationships: the button goes.
    D) Track 2 has another credit than track 1: nothing is filled ("do not all have the same (1, 2)").
    E) (Z-QUICKFILL2) No track of the release has a relationship: the recordings of another release of the group with the same title
       give theirs (Bob Producer for "Song One" and "Song Two"); the others stay empty (said).
    F) Node: the title without its part – "Suite (Part 2)", "Suite, Pt. 3", "Song (B)", "Movement II" – and none in "Plan" or "Track 10";
       a work of another track linked to a track whose title is its title without the part ("partial")."""
    import json
    import os
    import re
    import subprocess
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    ADDED = """MB.relationshipEditor.state.added.map(r => [r.linkTypeID, (r.entity0 || {}).gid, (r.entity1 || {}).gid])"""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        a0 = pg.evaluate("document.getElementById('dci-quickfill').hidden")
        H.open_dashboard(pg)
        H.wait_for(pg, f"{LOGS}.some(x => /Import complete/.test(x))", 60)
        H.open_settings(pg, 'staging')
        # ([Z-QFBETA] 3.156.0) under "Staging" now, "Beta" greyed (none at the moment)
        a1 = pg.evaluate("[document.querySelector('[data-el=settings] .dci-set-tab[data-topic=beta]').getAttribute('aria-disabled'), (document.querySelector('[data-set=qf-on]') || {}).checked]")
        print('A) Knopf versteckt:', a0, '| Beta:', a1)
        results.append(a0 is True and a1 == [None, False])  # ([F-ANNOCLEAN] 3.343.0, S966: Beta has a setting again – not that of Credit fill)
        pg.click('[data-set=qf-on]')
        H.settle(pg, 200)
        b1 = [pg.evaluate("document.getElementById('dci-quickfill').hidden"), pg.evaluate("document.getElementById('dci-quickfill').textContent"), pg.evaluate("localStorage.getItem('dci-beta-qf')")]
        print('B) an:', b1)
        results.append(b1 == [False, 'Fill empty recordings', 'true'])
        pg.evaluate("document.getElementById('dci-quickfill').click()")
        H.wait_for(pg, "!!document.querySelector('#dci-qf [data-qf=fill]')", 30)
        c0 = pg.evaluate("document.getElementById('dci-qf').innerText.replace(/\\s+/g, ' ')")
        before = len(pg.evaluate(ADDED))
        pg.evaluate("document.querySelector('#dci-qf [data-qf=fill]').click()")
        H.wait_for(pg, "/relationships added/.test(document.getElementById('dci-qf').textContent)", 30)
        added = pg.evaluate(ADDED)[before:]
        note = pg.evaluate("document.getElementById('edit-note-text').value")
        stats = pg.evaluate("JSON.parse(localStorage.getItem('dci-qf-stats') || '[]')")
        print('C)', c0[:240], '\n   neu:', added, '\n   Notiz:', note[-200:], '| Statistik:', stats)
        recs = sorted(x[2] for x in added)
        results.append('3 relationships for 3 tracks without any: as tracks 1 have them.' in c0 and 'Track 2: Song Two' in c0 and 'drums (drum set) · Drum Guy' in c0
                       and len(added) == 3 and all(x[0] == 148 and x[1] == H.ARTISTS[3004][0] for x in added) and recs == sorted(H.REC[1:4])
                       and f'Fill empty recordings: relationships copied from the MusicBrainz recording https://musicbrainz.org/recording/{H.REC[0]} to tracks 2, 3, 4.' in note
                       and stats == [])  # ([F-QFSTATS] 3.152.0) counted once MusicBrainz has them after "Enter edit" (fable3152 C)
        # C2) (review) again: what is staged in the editor counts – nothing to fill, nothing staged twice
        pg.evaluate("document.querySelector('#dci-qf [data-qf=close]').click()")
        pg.evaluate("document.getElementById('dci-quickfill').click()")
        H.wait_for(pg, "/nothing to fill/.test((document.getElementById('dci-qf') || {}).textContent || '')", 30)
        c2 = [pg.evaluate("document.getElementById('dci-qf').innerText.replace(/\\s+/g, ' ')"), len(pg.evaluate(ADDED)) - before]
        print('C2) nochmal:', c2)
        results.append('staged in the editor' in c2[0] and c2[1] == 3)
        # C3) ([Z-QFHIDE] 3.195.0, S352) every recording has relationships now (staged): the button goes
        try:
            H.wait_for(pg, "document.getElementById('dci-quickfill').hidden === true", 12)
            c3 = True
        except Exception:
            c3 = False
        print('C3) Knopf weg:', c3)
        results.append(c3)
        # D) another credit on track 2
        H.MB_EXTRA[H.REC[1]] = [{'target-type': 'artist', 'type': 'producer', 'type-id': H.LTS[141]['gid'], 'attributes': [], 'attribute-values': {},
                                 'artist': {'id': H.ARTISTS[3005][0], 'name': 'Bob Producer'}}]
        pg2, errs2 = H.open_mb_edit(ctx, companion=False)
        pg2.wait_for_selector('#dci-quickfill:not([hidden])', timeout=20000)
        pg2.evaluate("document.getElementById('dci-quickfill').click()")
        H.wait_for(pg2, "/not all have the same/.test((document.getElementById('dci-qf') || {}).textContent || '')", 30)
        d1 = pg2.evaluate("document.getElementById('dci-qf').innerText.replace(/\\s+/g, ' ')")
        print('D)', d1[:200])
        results.append('(1, 2)' in d1 and not pg2.evaluate("!!document.querySelector('#dci-qf [data-qf=fill]')"))
        pg2.close()
        # E) from another release of the release group
        orig = H.ws_release
        OTHER = H.uid('eeeeeeee', 1)

        def ws(full=False):
            d = orig(full)
            for m in d['media']:
                for k, t in enumerate(m['tracks']):
                    t['recording']['relations'] = []
                    t['length'] = 180000 + 1000 * k  # (the lengths compared: 3 seconds apart at most)
            return d
        H.ws_release = ws
        H.MB_EXTRA.pop(H.REC[1], None)
        prod = lambda: [{'target-type': 'artist', 'type': 'producer', 'type-id': H.LTS[141]['gid'], 'attributes': [], 'attribute-values': {}, 'artist': {'id': H.ARTISTS[3005][0], 'name': 'Bob Producer'}}]
        H.GROUP_RELEASES[OTHER] = {'id': OTHER, 'media': [{'position': 1, 'tracks': [
            {'position': 1, 'number': '1', 'title': 'Song One', 'length': 181500, 'recording': {'id': H.uid('cccccccc', 91), 'title': 'Song One', 'relations': prod()}},
            {'position': 2, 'number': '2', 'title': 'Song Two', 'length': 181000, 'recording': {'id': H.uid('cccccccc', 92), 'title': 'Song Two', 'relations': prod()}},
            # (the same title, 10 seconds longer: another recording)
            {'position': 3, 'number': '3', 'title': 'Song Three', 'length': 192000, 'recording': {'id': H.uid('cccccccc', 93), 'title': 'Song Three', 'relations': prod()}}]}]}
        pg3, errs3 = H.open_mb_edit(ctx, companion=False)
        pg3.wait_for_selector('#dci-quickfill:not([hidden])', timeout=20000)
        pg3.evaluate("document.getElementById('dci-quickfill').click()")
        H.wait_for(pg3, "!!document.querySelector('#dci-qf [data-qf=fill]')", 40)
        e1 = pg3.evaluate("document.getElementById('dci-qf').innerText.replace(/\\s+/g, ' ')")
        b3 = len(pg3.evaluate(ADDED))
        pg3.evaluate("document.querySelector('#dci-qf [data-qf=fill]').click()")
        H.wait_for(pg3, "/relationships added/.test(document.getElementById('dci-qf').textContent)", 30)
        e2 = pg3.evaluate(ADDED)[b3:]
        note3 = pg3.evaluate("document.getElementById('edit-note-text').value")
        print('E)', e1[:260], '| neu:', e2, '| Notiz:', note3[-160:])
        results.append('from the recordings of the same title and length on other releases of the release group' in e1 and 'tracks 3, 4 – they stay empty' in e1
                       and sorted(x[2] for x in e2) == sorted(H.REC[0:2]) and all(x[0] == 141 for x in e2) and 'other releases of the release group' in note3)
        print('Fehler:', errs, errs2, errs3)
        results.append(not errs and not errs2 and not errs3)
        b.close()
    # F) Node
    src = H.MAIN
    fn = ''.join(re.search(rf"\n  const {n} = .*?;\n", src).group(0) for n in ('norm', 'nameKey', 'uniq')) + src[src.index('\n  const QF_WORDS'):src.index('\n  const QF_KINDS')] \
        + re.search(r"\n  function qfWorksFor\(track, sources, siblings = \[\]\) \{.*?\n  \}\n", src, re.S).group(0)
    js = fn + """
const sib = ['Song A', 'Song B', 'Movement I', 'Movement II'];
const st = ['Suite (Part 2)', 'Suite, Pt. 3', 'Suite - Teil 2', 'Suite – Part Two', 'Song (B)', 'Song B', 'Movement II', 'Movement (III)', 'Plan', 'Track 10', 'Plan B', 'Rocky IV', 'You and I']
  .map((t) => { const x = qfStem(t, sib); return x.part ? `${x.stem}#${x.no}` : '-'; });
const w = qfWorksFor({ title: 'Suite (Part 2)' }, [{ works: [{ work: { id: 'w1', title: 'Suite' } }, { work: { id: 'w2', title: 'Other' } }] }]).map((x) => [x.rel.work.id, x.partial]);
const w2 = qfWorksFor({ title: 'Song (Part 2)' }, [{ works: [{ work: { id: 'a', title: 'Song (Part 2)' } }, { work: { id: 'b', title: 'Song' } }] }]).map((x) => [x.rel.work.id, x.partial]);
const w3 = qfWorksFor({ title: 'Intro' }, [{ works: [{ work: { id: 'a', title: 'Intro' } }] }, { works: [{ work: { id: 'b', title: 'Intro' } }] }]).length;
console.log(JSON.stringify([st, w, w2, w3]));"""
    out = subprocess.run(['node', '-e', js], capture_output=True, text=True)
    print('F)', out.stdout.strip(), out.stderr[-300:])
    results.append(json.loads(out.stdout or 'null') == [['Suite#2', 'Suite#3', 'Suite#2', 'Suite#2', 'Song#b', 'Song#b', 'Movement#2', 'Movement#3', '-', '-', '-', '-', '-'],
                                                        [['w1', True]], [['a', False]], 0])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_fable3151():
    """Credits Importer 3.151.0 (Fable review: integrity of the data).
    A) The edit note names only what can be staged: Keys Guy has no MusicBrainz entry, his tracks are taken from Bandcamp – he is not
       in "Sources differ" (until 3.150.0: "Keys Guy … took Bandcamp"). (3.235.0, S575) both sources name tracks: "more tracks", those of both.
    B) "Reset all settings" also forgets how the statistics are shown (folded cards, with or without creating, lengths of)."""
    ALBUM = 'https://testband.bandcamp.com/album/testalbum'
    BAND = 'https://testband.bandcamp.com/'
    H.ARTISTS[3040] = (H.uid('dddddddd', 40), 'Test Band')
    H.BC_ARTISTS[BAND] = H.ARTISTS[3040]
    H.RELEASE_AC[:] = [(H.ARTISTS[3040][0], 'Test Band', 'Test Band', '')]
    H.ARTISTS.pop(3003)
    H.MB_SEARCH['artist'] = []
    H.BC_PAGES[ALBUM] = H.bc_page({'artist': 'Test Band', 'current': {'title': 'Testalbum', 'credits': 'Bass Man – bass\nKeys Guy – synth (tracks 1, 3)', 'about': ''},
                                   'trackinfo': [{'track_num': i + 1, 'title': t} for i, t in enumerate(H.TITLES)]})
    orig_ws = H.ws_release

    def ws():
        d = orig_ws()
        d['relations'].append({'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}})
        return d

    H.ws_release = ws
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        ctx.add_init_script("if (!sessionStorage.getItem('t-once')) { sessionStorage.setItem('t-once', '1'); localStorage.setItem('dci-stats-dur', '\"with\"'); "
                            "localStorage.setItem('dci-stats-len-of', '\"release\"'); localStorage.setItem('dci-stats-fold', '{\"cards\":[\"sources\"],\"groups\":[]}'); }")
        pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 500)
        H.open_supp(pg)
        pg.click('[data-act=supp-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Added source: Bandcamp/.test(li.textContent))", 60)
        H.wait_for(pg, "!document.querySelector('[data-el=busy]').textContent", 30)
        rows = pg.evaluate("[...document.querySelectorAll('.dci-supp-row')].map(tr => [tr.querySelector('.dci-supp-kind').textContent.trim(), tr.children[2].textContent.trim().slice(0, 8), tr.querySelector('input').checked])")
        pg.click('[data-act=supp-apply]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Used from Bandcamp/.test(li.textContent))", 30)
        H.stage_click(pg, least=3500)
        pg.evaluate("document.querySelectorAll('.dci-subdlg button').forEach(b => { if (/^no$|nein|not now/i.test(b.textContent.trim())) b.click(); })")
        note = pg.evaluate("document.getElementById('edit-note-text').value")
        print('A) Tabelle:', rows, '| Notiz:', [l for l in note.splitlines() if 'Bandcamp' in l or 'differ' in l])
        results.append(any(r[0] == 'more tracks' and r[1].startswith('Keys Guy') and r[2] for r in rows) and 'Keys Guy' not in note and '1 credit also in Bandcamp' in note)
        # B) reset all settings
        before = pg.evaluate("['dci-stats-dur', 'dci-stats-len-of', 'dci-stats-fold'].map(k => localStorage.getItem(k) !== null)")
        H.open_reset(pg)
        pg.click('[data-act=reset-do]'); H.settle(pg, 2500)
        # ([F-TESTFLAKY] 3.296.0) the stored value itself is waited for – a quiet page does not say that it was written
        H.wait_ok(pg, "['dci-stats-dur', 'dci-stats-len-of', 'dci-stats-fold'].every(k => localStorage.getItem(k) === null)", 10)
        after = pg.evaluate("['dci-stats-dur', 'dci-stats-len-of', 'dci-stats-fold'].map(k => localStorage.getItem(k))")
        print('B) vorher:', before, '| nachher:', after)
        results.append(before == [True, True, True] and after == [None, None, None])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_fable3152():
    """Credits Importer 3.152.0 (the proposals of the Fable review, F-…).
    A) (F-RESETPROFILE) A profile of your own in use: "Reset all settings of the profile “<name>” to their defaults?"; "Standard" in use:
       "Reset all settings to their defaults?".
    B) (F-NOTESTAGED) Staged, then Bass Man's relationships taken out in the editor by hand: at "Enter edit" the edit note counts them no
       more ("Done: added N … from Discogs" one per relationship fewer, the recordings too).
    C) (F-NOTESTAGED, F-QFSTATS) Credit fill on tracks 2–4, then track 3's relationship taken out by hand: nothing counted when staged; at
       "Enter edit" its line names tracks 2, 4; once MusicBrainz has them, the statistics count 2 relationships on 2 tracks and the job goes.
    D) (F-WALK, Node) The index of the editor's state: a relationship beyond 400,000 steps is found (not "cut"); one edited is found as it
       is now, not as its _original; a new state object is walked anew.
    E) (F-WSJS, Node) mbFetch: a network error – once more, then found; twice – "MusicBrainz did not answer …"; with a pace the second
       request waits."""
    import json
    import re
    import subprocess
    ENTER_EDIT = """(() => { if (document.getElementById('test-enter-edit')) return; const ta = document.getElementById('edit-note-text'); const f = document.createElement('form');
  f.addEventListener('submit', (e) => e.preventDefault()); ta.parentNode.insertBefore(f, ta); f.appendChild(ta); const btn = document.createElement('button');
  btn.type = 'submit'; btn.className = 'submit positive'; btn.textContent = 'Enter edit'; btn.id = 'test-enter-edit'; f.appendChild(btn); })()"""
    DONE = "(document.getElementById('edit-note-text').value.split('\\n').find(l => l.startsWith('Done: ')) || '')"
    BASS = H.ARTISTS[3001][0]
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        # A) the profile named in the question
        H.open_settings(pg, 'profiles')
        pg.click('[data-el=settings] [data-act=profile-new]')
        H.settle(pg, 500)
        name = pg.evaluate("(() => { const id = JSON.parse(localStorage.getItem('dci-profile')); return (JSON.parse(localStorage.getItem('dci-profiles')).find(p => p.id === id) || {}).name; })()")
        H.open_reset(pg)
        a1 = pg.evaluate("document.querySelector('[data-el=reset-ask]').textContent")
        pg.click('[data-act=reset-cancel]')
        pg.select_option('#dci-profile', 'std')
        H.settle(pg, 800)
        H.open_reset(pg)
        a2 = pg.evaluate("document.querySelector('[data-el=reset-ask]').textContent")
        pg.click('[data-act=reset-cancel]')
        print('A)', name, '|', a1, '|', a2)
        results.append(bool(name) and a1 == f'Reset all settings of the profile “{name}” to their defaults?' and a2 == 'Reset all settings to their defaults?')
        # ((3.252.0, S653) "Standard" has "Stage with open questions (must)" off: on again, as the harness has it)
        H.open_settings(pg, 'staging')
        pg.evaluate("document.querySelector('[data-el=settings] [data-f=stage-open-must]').click()")
        # B) staged, Bass Man's relationships taken out by hand, "Enter edit"
        pg.locator('.dci-head [data-act=settings-open]').evaluate('b => b.click()')
        H.settle(pg, 200)
        H.stage_click(pg, least=3500)
        pg.evaluate("document.querySelectorAll('.dci-subdlg button').forEach(b => { if (/^no$|nein|not now/i.test(b.textContent.trim())) b.click(); })")
        d0 = pg.evaluate(DONE)
        gone = pg.evaluate(f"""(() => {{ const st = MB.relationshipEditor.state; const out = st.added.filter(r => [(r.entity0 || {{}}).gid, (r.entity1 || {{}}).gid].includes('{BASS}'));
          MB.relationshipEditor.state = {{ ...st, added: st.added.filter(r => !out.includes(r)) }};
          return out.map(r => [(r.entity0 || {{}}).entityType, (r.entity1 || {{}}).entityType]); }})()""")
        pg.evaluate(ENTER_EDIT)
        pg.evaluate("document.getElementById('test-enter-edit').click()")
        H.settle(pg, 800)
        d1 = pg.evaluate(DONE)
        num = lambda s, what: int((re.search(rf'(\d+) {what}', s) or [0, 0])[1])
        print('B) vorher:', d0, '| von Hand heraus:', gone, '| nachher:', d1)
        n_rec = sum(1 for g in gone if 'recording' in g)
        results.append(len(gone) > 0 and num(d1, 'credit relationships? from Discogs') == num(d0, 'credit relationships? from Discogs') - len(gone)
                       and num(d1, 'recording') == num(d0, 'recording') - n_rec)
        print('Fehler:', errs)
        results.append(not errs)
        pg.close()
        # C) Credit fill: counted once MusicBrainz has it
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.open_settings(pg, 'staging')
        if not pg.evaluate("document.querySelector('[data-set=qf-on]').checked"):
            pg.click('[data-set=qf-on]')
        H.settle(pg, 200)
        pg.evaluate("document.getElementById('dci-quickfill').click()")
        H.wait_for(pg, "!!document.querySelector('#dci-qf [data-qf=fill]')", 30)
        pg.evaluate("document.querySelector('#dci-qf [data-qf=fill]').click()")
        H.wait_for(pg, "/relationships added/.test(document.getElementById('dci-qf').textContent)", 30)
        c0 = pg.evaluate("JSON.parse(localStorage.getItem('dci-qf-stats') || '[]')")
        rec3 = H.REC[2]
        pg.evaluate(f"""(() => {{ const st = MB.relationshipEditor.state;
          MB.relationshipEditor.state = {{ ...st, added: st.added.filter(r => ![(r.entity0 || {{}}).gid, (r.entity1 || {{}}).gid].includes('{rec3}')) }}; }})()""")
        added = pg.evaluate("MB.relationshipEditor.state.added.filter(r => r.entity0 && r.entity1).map(r => ({ lt: r.linkTypeID, e0: r.entity0.gid, e1: r.entity1.gid }))")
        recs = {g: [] for g in H.REC}
        for r in added:
            for x, y in ((r['e0'], r['e1']), (r['e1'], r['e0'])):
                if x in recs:
                    recs[x].append({'linkTypeID': r['lt'], 'target': {'gid': y}})
                    break
        H.WS_JS_RELEASE.clear()
        H.WS_JS_RELEASE.update({'gid': H.REL, 'relationships': [], 'releaseGroup': {'secondaryTypeIDs': []},
                                'mediums': [{'position': 1, 'tracks': [{'number': str(i + 1), 'recording': {'gid': g, 'comment': '', 'relationships': recs[g]}} for i, g in enumerate(H.REC)]}]})
        pg.evaluate(ENTER_EDIT)
        pg.evaluate("document.getElementById('test-enter-edit').click()")
        H.wait_ok(pg, "JSON.parse(localStorage.getItem('dci-qf-stats') || '[]').length > 0", 15)
        note = [l for l in pg.evaluate("document.getElementById('edit-note-text').value").splitlines() if l.startswith('Fill empty recordings')]
        c1 = pg.evaluate("JSON.parse(localStorage.getItem('dci-qf-stats') || '[]')")
        job = pg.evaluate(f"localStorage.getItem('dci-qf-job:{H.REL}')")
        print('C) gleich nach dem Füllen:', c0, '| Notiz:', note, '| Statistik:', c1, '| Auftrag:', job)
        results.append(c0 == [] and len(note) == 1 and note[0].endswith('to tracks 2, 4.') and len(c1) == 1 and c1[0]['rels'] == 2 and c1[0]['tracks'] == 2 and job is None)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    # D) the index of the editor's state (Node)
    src = H.MAIN
    walk = src[src.index('  const EDITOR_WALK_MAX'):src.index('  /** True if a relationship state in the editor carries the expected date. */')]
    between = re.search(r"\n  function statesBetween\(root, gidA, gidB, ltId\) \{.*?\n  \}\n", src, re.S).group(0)
    js = walk + between + """
const big = { filler: Array.from({ length: 300000 }, (_, i) => ({ a: i, b: [i] })), rel: { id: -7, linkTypeID: 148, entity0: { gid: 'a' }, entity1: { gid: 'r' } } };
const o1 = {}; const f1 = findRelationshipStates(big, new Set([-7]), o1);
const orig = { id: 5, linkTypeID: 148, entity0: { gid: 'a' }, entity1: { gid: 'r' }, attributes: 'old' };
const st = { list: [{ id: 5, linkTypeID: 148, entity0: { gid: 'a' }, entity1: { gid: 'r' }, attributes: 'new', _original: orig }] };
const sb = statesBetween(st, 'a', 'r', 148).map((x) => x.attributes);
const st2 = { list: [] };
const gone = findRelationshipStates(st2, new Set([5])).size;
console.log(JSON.stringify([f1.has(-7), !!o1.cut, editorRelIndex(big).steps > 400000, sb, gone, findRelationshipStates(st, new Set([5])).get(5).attributes]));"""
    out = subprocess.run(['node', '-e', js], capture_output=True, text=True)
    print('D)', out.stdout.strip(), out.stderr[-300:])
    results.append(json.loads(out.stdout or 'null') == [True, False, True, ['new'], 0, 'new'])
    # E) mbFetch (Node)
    fetch_src = src[src.index('  const MB_FETCH_MS'):src.index('  /** [F-WSJS] (3.152.0) The pause between two lookups')]
    js = """const sleep = (ms) => new Promise((r) => setTimeout(r, ms)); const tr = (k) => (k === 'err.mbNet' ? 'MusicBrainz did not answer' : k);
let n = 0; let fail = 1; const starts = [];
global.fetch = async (url) => { n++; starts.push(Date.now()); if (fail-- > 0) throw new TypeError('network'); return { ok: true, url }; };
""" + fetch_src + """
(async () => {
  const r1 = await mbFetch('/a'); const n1 = n;
  fail = 2; n = 0; let err = ''; try { await mbFetch('/b'); } catch (e) { err = e.message; } const n2 = n;
  fail = 0; starts.length = 0; await Promise.all([mbFetch('/c', {}, { pace: 200 }), mbFetch('/d', {}, { pace: 200 })]);
  console.log(JSON.stringify([r1.ok, n1, err, n2, starts[1] - starts[0] >= 190]));
})();"""
    out = subprocess.run(['node', '-e', js], capture_output=True, text=True, timeout=60)
    print('E)', out.stdout.strip(), out.stderr[-300:])
    results.append(json.loads(out.stdout or 'null') == [True, 2, 'MusicBrainz did not answer', 2, True])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_tracksfit():
    """Credits Importer 3.24.1: the tracks of a source compared with MusicBrainz's – their number and their titles (collected
    item 52; S030, T038).
    A) The dialog of three linked Discogs releases: 1240 has the most credits but five tracks – yellow "differs from the
       MusicBrainz release: 5 tracks instead of 4"; preselected (bold) is 1234, the most data among those whose tracks fit,
       marked "most data with matching tracks"; 999 cannot be read.
    B) 1240 imported anyway: the yellow message in the dashboard ("… 5 tracks instead of 4 …") and in the log.
    C) Every import: titles with small differences ("Song One (Remastered)", "The Song Two", "Song Three – Live",
       "song four") fit – no message; D) two titles quite different ("Intro", "Outro") – "2 of 4 titles differ", with the
       titles in the message."""
    import copy

    dg = H.discogs_release()
    more = copy.deepcopy(dg)
    more.update(id=1240, title='Testalbum (deluxe)')
    more['extraartists'] += [{'name': 'Keys Guy', 'anv': '', 'role': 'Piano', 'tracks': '', 'id': 3003, 'join': ''},
                             {'name': 'Guitar Guy', 'anv': '', 'role': 'Mandolin', 'tracks': '', 'id': 3002, 'join': ''}]
    more['tracklist'].append({'position': '5', 'title': 'Bonus Track', 'type_': 'track', 'duration': '3:00', 'extraartists': []})
    H.DG_API['/releases/1240'] = more
    H.DG_API['/releases/999'] = None
    near = copy.deepcopy(dg)
    near.update(id=1250)
    for t, title in zip(near['tracklist'], ['Song One (Remastered)', 'The Song Two', 'Song Three – Live', 'song four']):
        t['title'] = title
    H.DG_API['/releases/1250'] = near
    far = copy.deepcopy(dg)
    far.update(id=1260)
    for t, title in zip(far['tracklist'], ['Intro', 'Outro', 'Song Three', 'Song Four']):
        t['title'] = title
    H.DG_API['/releases/1260'] = far
    orig_ws = H.ws_release
    LINKS = [1240, 999]


    def ws(full=False):
        d = orig_ws(full)
        d['relations'] = [r for r in d['relations'] if not (LINKS and LINKS[0] in (1250, 1260))] + \
            [{'target-type': 'url', 'type': 'discogs', 'url': {'resource': f'https://www.discogs.com/release/{i}'}} for i in LINKS]
        return d


    H.ws_release = ws
    DLG = """(() => { const d = document.querySelector('[data-el=links]'); if (!d || d.hidden) return null;
  return [...d.querySelectorAll('.dci-link-opt')].map(r => ({ name: r.querySelector('.dci-link-name').textContent.trim(),
    warn: r.querySelector('[data-lel=tracks]').hidden ? '' : r.querySelector('[data-lel=tracks]').textContent.trim(),
    warnBg: getComputedStyle(r.querySelector('[data-lel=tracks]')).backgroundColor,
    best: r.classList.contains('dci-link-best') ? r.querySelector('.dci-link-bestmark').textContent.trim() : '', checked: r.querySelector('input').checked })); })()"""
    MSG = "[...document.querySelectorAll('.dci-msg-tracks')].map(m => [m.textContent.replace(/\\s+/g, ' ').trim(), getComputedStyle(m).backgroundColor])"
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    results = []


    def dashboard(ctx, links):
        LINKS[:] = links
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        return pg, errs


    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        # A)
        pg, errs = dashboard(ctx, [1240, 999])
        pg.click('#dci-open')
        pg.wait_for_selector('[data-el=links]:not([hidden])', timeout=20000)
        H.wait_for(pg, "![...document.querySelectorAll('[data-el=links] [data-lel=count]')].some(s => /counting/.test(s.textContent))", 60)
        H.settle(pg, 300)
        rows = {r['name']: r for r in pg.evaluate(DLG)}
        for r in rows.values():
            print('   ', r)
        ok_a = rows['Discogs 1240']['warn'] == 'differs from the MusicBrainz release: 5 tracks instead of 4' and rows['Discogs 1240']['warnBg'] == 'rgb(255, 248, 219)' \
            and rows['Discogs 1234']['best'] == 'most data with matching tracks' and rows['Discogs 1234']['checked'] and not rows['Discogs 1240']['best'] \
            and rows['Discogs 1234']['warn'] == '' and rows['Discogs 999']['warn'] == ''
        print('A)', ok_a)
        results.append(ok_a)
        # B) 1240 anyway
        pg.click("[data-el=links] input[name=dci-link-pick][value='1']")
        pg.click('[data-el=links] [data-lf=remember]')
        pg.click('[data-el=links] [data-lact=ok]')
        H.wait_for(pg, "/Discogs 1240/.test(document.querySelector('[data-el=source]').innerText)", 60)
        H.wait_for(pg, f"{LOGS}.some(x => /Import complete/.test(x))", 60)
        msg = pg.evaluate(MSG)
        logs = [x for x in pg.evaluate(LOGS) if 'Tracks differ' in x or 'tracks differ' in x]
        print('B) Meldung:', msg, '\n   Protokoll:', logs)
        ok_b = len(msg) == 1 and msg[0][0].startswith('Discogs differs from the MusicBrainz release: 5 tracks instead of 4. Tracks are matched in order') \
            and msg[0][1] == 'rgb(255, 248, 219)' and any('Discogs 1240: tracks differ from MusicBrainz – 5 tracks instead of 4' in x for x in logs) \
            and any(x.startswith('Tracks differ from MusicBrainz: Discogs – 5 tracks instead of 4') for x in logs)
        results.append(ok_b)
        print('Fehler:', errs)
        results.append(not errs)
        pg.close()
        # C) small differences: no message; D) two titles quite different
        for name, links in [('C', [1250]), ('D', [1260])]:
            pg, errs = dashboard(ctx, links)
            pg.evaluate("localStorage.removeItem('dci-source-pick')")
            pg.click('#dci-open')
            H.wait_for(pg, f"/Discogs {links[0]}/.test(document.querySelector('[data-el=source]').innerText)", 60)
            H.wait_for(pg, f"{LOGS}.some(x => /Import complete/.test(x))", 60)
            msg = pg.evaluate(MSG)
            print(f'{name}) Discogs {links[0]}:', msg)
            if name == 'C':
                results.append(msg == [])
            else:
                results.append(len(msg) == 1 and 'Discogs differs from the MusicBrainz release: 2 of 4 titles differ (1: “Intro” ≠ “Song One”; 2: “Outro” ≠ “Song Two”)' in msg[0][0])
            print('Fehler:', errs)
            results.append(not errs)
            pg.close()
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_indextracks():
    """Credits Importer 3.35.1 (collected item 145): index tracks of Discogs whose sub-tracks are on tracks of their own.
    A) The release as on Discogs: three index tracks "First Encounter" (A1, A2, B1, B2), "Organic" (C1, C2, D – a whole side),
       "Trisect" (E1 … F2) – 13 tracks (before: 3), each with its work; the index's credit on its four tracks, a sub-track's on
       its own, "C1 to D, F2" on 5–7 and 13.
    B) As before: parts of one track ("C1a", "C1b" – from 3.35.1 with the position C1) and an index with a position of its own are
       one track; sub-tracks without positions too; "4a, 4b, 5" – two tracks (4 with 4a, 4b); sides "AA", "AB" – two tracks.
    C) In the dashboard: the four tracks of the test release under one index track – no message about the tracks, a credit on
       "B1" on the third recording."""
    import json
    import subprocess
    sub = lambda p, t, ea=None: {'position': p, 'title': t, 'type_': 'track', 'extraartists': ea or []}
    ex = lambda name, role, i, tracks='': {'name': name, 'anv': '', 'role': role, 'tracks': tracks, 'id': i, 'join': ''}
    rel_a = {'id': 3139201, 'title': 'X', 'tracklist': [
        {'position': '', 'title': 'First Encounter', 'type_': 'index', 'extraartists': [ex('Comp A', 'Composed By', 1)],
         'sub_tracks': [sub('A1', 'First Encounter'), sub('A2', 'Two In One Pt. 1'), sub('B1', 'Two In One Pt. 2'), sub('B2', 'Twenty-First-Century Blues')]},
        {'position': '', 'title': 'Organic', 'type_': 'index', 'sub_tracks': [sub('C1', 'Just'), sub('C2', 'One Way'), sub('D', 'Ontology', [ex('Sax B', 'Saxophone', 2)])]},
        {'position': '', 'title': 'Trisect', 'type_': 'index', 'sub_tracks': [sub('E1', 'Introduction'), sub('E2', 'Phase One'), sub('E3', 'Phase Two'),
                                                                            sub('E4', 'Phase Three'), sub('F1', 'Transition'), sub('F2', 'Phase Four / Coda')]}],
        'extraartists': [ex('Bass C', 'Bass', 3, 'C1 to D, F2')]}
    rel_b = {'id': 2, 'title': 'Y', 'tracklist': [
        {'position': '', 'title': 'Suite', 'type_': 'index', 'sub_tracks': [sub('C1a', 'a'), sub('C1b', 'b')]},
        {'position': '2', 'title': 'Own', 'type_': 'index', 'sub_tracks': [sub('2a', 'x'), sub('3', 'y')]},
        {'position': '', 'title': 'Loose', 'type_': 'index', 'sub_tracks': [sub('', 'p'), sub('', 'q')]},
        {'position': '', 'title': 'Mixed', 'type_': 'index', 'sub_tracks': [sub('4a', 'm'), sub('4b', 'n'), sub('5', 'o')]},
        {'position': '', 'title': 'Single', 'type_': 'index', 'sub_tracks': [sub('AA', 'Side AA'), sub('AB', 'Side AB')]}]}
    js = """
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const out = JSON.parse(process.argv[2]).map((d) => { const r = m.DISCOGS.toRelease(d, d.id);
  return { tracks: r.tracks.map((t) => [t.position, t.title, t.aliases, t.work || '']), credits: r.credits.map((c) => [c.who.name, c.role, (c.tracks.indexes || []).slice().sort((a, b) => a - b), !!c.tracks.all]) }; });
console.log(JSON.stringify(out));
"""
    a, bb = json.loads(subprocess.run(['node', '-e', js, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps([rel_a, rel_b])],
                                      capture_output=True, text=True, check=True).stdout)
    print('A) Tracks:', [(t[0], t[3]) for t in a['tracks']])
    print('   Credits:', a['credits'])
    comp = [c[2] for c in a['credits'] if c[0] == 'Comp A']
    ok_a = [t[0] for t in a['tracks']] == ['A1', 'A2', 'B1', 'B2', 'C1', 'C2', 'D', 'E1', 'E2', 'E3', 'E4', 'F1', 'F2'] \
        and a['tracks'][6][1:] == ['Ontology', [], 'Organic'] and a['tracks'][12][3] == 'Trisect' \
        and comp == [[0], [1], [2], [3]] and ['Sax B', 'Saxophone', [6], False] in a['credits'] and ['Bass C', 'Bass', [4, 5, 6, 12], False] in a['credits']
    print('B) Tracks:', bb['tracks'])
    ok_b = [(t[0], t[2]) for t in bb['tracks']] == [('C1', ['C1a', 'C1b']), ('2', ['2a', '3']), ('', []), ('4', ['4a', '4b']), ('5', []), ('AA', []), ('AB', [])] \
        and bb['tracks'][3][1] == 'm / n' and bb['tracks'][0][1] == 'Suite'
    # C) the dashboard
    orig = H.discogs_release

    def rel():
        d = orig()
        tl = d['tracklist']
        for t, pos in zip(tl, ['A1', 'A2', 'B1', 'B2']):
            t['position'] = pos
        d['tracklist'] = [{'position': '', 'title': 'The Suite', 'type_': 'index', 'sub_tracks': tl}]
        d['extraartists'] = [{'name': 'Bass Man', 'anv': '', 'role': 'Bass', 'tracks': 'B1', 'id': 3001, 'join': ''}]
        d['companies'] = []
        return d
    H.discogs_release = rel
    results = [ok_a, ok_b]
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
            msg = pg.evaluate("[...document.querySelectorAll('.dci-msg-tracks')].map(m => m.textContent.trim())")
            tracks = pg.evaluate("""(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Bass Man');
              const tr = g && g.querySelector('tr.dci-row'); return tr ? [...g.querySelectorAll(`tr[data-tracksrow="${tr.dataset.row}"] input[data-f=track]`)].filter(c => c.checked).map(c => Number(c.dataset.i)) : null; })()""")
            print('C) Meldung zu den Tracks:', msg, '| Bass Man auf:', tracks)
            results.append(msg == [] and tracks == [2])
            print('Fehler:', errs)
            results.append(not errs)
            b.close()
    finally:
        H.discogs_release = orig
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_repeat():
    """Credits Importer 3.40.16 (collected item Z-RI; Q-bw): "↻ Repeat import" next to "Source ▾".
    A) In the head right after "Source ▾" ("↻ Repeat import", a tooltip); a click: the question below the head – "Keep my changes"
       preselected and focused, "Start afresh"; Cancel closes it (the focus back on the button).
    B) Bass Man credited "fretless", Photo Guy's row taken out (✕), "Apply" in the date matrix (the bar folds); a new credit at the
       source meanwhile (Jane Roe – Tambourine): ↻ with "Keep my changes" – the source read again (one more request to Discogs), Jane
       Roe there, Bass Man still "fretless", Photo Guy without a row, "Dates & tracks" open again (Z-PF2); the log says so.
    C) ↻ with "Start afresh" (the choice kept while the head is drawn anew): Bass Man without credit, Photo Guy's row back.
       (3.40.17, review) A new work planned for track 2 is kept with "Keep my changes", gone with "Start afresh"; the question
       closes when "Delete stored import …" is opened. (3.201.0, Z-REPEATLOOK) The two ways are cards, the big button names the
       way chosen ("↻ Repeat, keeping my changes" / "↻ Repeat afresh"), Enter in the question repeats."""
    H.DM_FOLD = True
    orig = H.discogs_release
    ROWS = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      return g ? [...g.querySelectorAll('tr.dci-row')].map(tr => (tr.querySelector('[data-f=role-credit]') || { value: '-' }).value) : null; }"""
    row_of = "(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name); const t = g && g.querySelector('tr.dci-row'); return t ? t.dataset.row : ''; }"
    HEAD = "[...document.querySelector('[data-el=source]').children].map(e => e.classList.contains('dci-srcwrap') ? 'srcmenu' : (e.dataset.act || e.className.split(' ')[0]))"
    ASK = """(() => { const q = document.querySelector('[data-el=repeat]'); if (!q) return null;
      return [q.querySelector('strong').textContent, [...q.querySelectorAll('label')].map(l => [l.querySelector('strong').textContent.trim(), l.querySelector('input').checked]), document.activeElement && document.activeElement.value,
        q.querySelector('[data-act=repeat-do]').textContent.trim()]; })()"""
    OPEN = "document.querySelector('.dci-pools-toggle').getAttribute('aria-expanded')"
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        dg = []
        ctx.on('request', lambda r: dg.append(r.url) if 'api.discogs.com/releases' in r.url else None)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 800)
        head = pg.evaluate(HEAD)
        btn = pg.locator('[data-el=source] [data-act=repeat-open]')
        a0 = [' '.join(btn.inner_text().split()), btn.get_attribute('title').startswith('Read the source again and look up its entries in MusicBrainz anew')]
        btn.click(); H.settle(pg, 300)
        a1 = pg.evaluate(ASK)
        pg.click('[data-el=repeat] [data-act=repeat-cancel]'); H.settle(pg, 200)
        a2 = [pg.evaluate(ASK), pg.evaluate("document.activeElement && document.activeElement.dataset.act")]
        print('A) Kopf:', head, a0, '| Frage:', a1, '| Abbrechen:', a2)
        i = head.index('srcmenu') if 'srcmenu' in head else -9
        results.append(head[i + 1:i + 2] == ['repeat-open'] and a0 == ['↻ Repeat import', True])
        results.append(a1 == ['Repeat the import?', [['Keep my changes', True], ['Start afresh', False]], 'keep', '↻ Repeat, keeping my changes'] and a2 == [None, 'repeat-open'])
        # B)
        r = pg.evaluate(row_of, 'Bass Man')
        pg.fill(f'tr.dci-row[data-row="{r}"] [data-f=role-credit]', 'fretless')
        pg.press(f'tr.dci-row[data-row="{r}"] [data-f=role-credit]', 'Tab')
        photo = pg.evaluate(row_of, 'Photo Guy')
        pg.click(f'tr.dci-row[data-row="{photo}"] [data-act=remove-row]')
        H.settle(pg, 300)
        pg.click('[data-act=dm-apply]'); H.settle(pg, 600)
        b0 = pg.evaluate(OPEN)
        PLANNED = "!!document.querySelector('.dci-matrix tr[data-work=\"1\"][data-mrow^=\"p:\"]')"
        pg.click('tr[data-work="1"] [data-act=work-pending]'); H.settle(pg, 300)
        p0 = pg.evaluate(PLANNED)

        def rel():
            d = orig()
            d['extraartists'] = d['extraartists'] + [{'name': 'Jane Roe', 'anv': '', 'role': 'Tambourine', 'tracks': '', 'id': 3099, 'join': ''}]
            return d
        H.discogs_release = rel
        n0 = len(dg)
        pg.click('[data-el=source] [data-act=repeat-open]'); H.settle(pg, 200)
        pg.click('[data-el=repeat] [data-act=repeat-do]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 60)
        H.settle(pg, 1200)
        b1 = [len(dg) - n0, pg.evaluate(ROWS, 'Jane Roe'), pg.evaluate(ROWS, 'Bass Man'), pg.evaluate(ROWS, 'Photo Guy'), pg.evaluate(OPEN),
              [x[9:] for x in pg.locator('#dci-log li').all_inner_texts() if 'Import repeated' in x], [p0, pg.evaluate(PLANNED)]]
        print('B) gefaltet:', b0, '| ↻ behalten:', b1)
        results.append(b0 == 'false' and b1[0] == 1 and b1[1] is not None and len(b1[1]) == 1 and b1[2] == ['fretless'] and b1[3] is None
                       and b1[4] == 'true' and b1[5] == ['Import repeated – your changes are kept'] and b1[6] == [True, True])
        # C)
        pg.click('[data-el=source] [data-act=repeat-open]'); H.settle(pg, 200)
        # (3.40.17, review) one question at a time
        H.src_menu(pg, 'forget-open'); H.settle(pg, 200)
        one = [pg.evaluate("!!document.querySelector('[data-el=repeat]')"), pg.evaluate("!!document.querySelector('.dci-forget:not(.dci-repeat)')")]
        pg.click('[data-act=forget-cancel]'); H.settle(pg, 200)
        pg.click('[data-el=source] [data-act=repeat-open]'); H.settle(pg, 200)
        pg.click('[data-el=repeat] label:has(input[value=fresh])')
        go = pg.locator('[data-el=repeat] [data-act=repeat-do]').inner_text().strip()
        pg.click('[data-el=source] [data-act=srcmenu]'); H.settle(pg, 150)
        pg.click('[data-el=source] [data-act=srcmenu]'); H.settle(pg, 150)
        kept = pg.locator('[data-el=repeat] input[value=fresh]').is_checked()
        # [Z-REPEATLOOK] (3.201.0) Enter in the question repeats
        pg.focus('[data-el=repeat] input[value=fresh]')
        pg.keyboard.press('Enter')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 3", 60)
        H.settle(pg, 1200)
        c1 = [pg.evaluate(ROWS, 'Bass Man'), pg.evaluate(ROWS, 'Photo Guy'), [x[9:] for x in pg.locator('#dci-log li').all_inner_texts() if 'Import repeated' in x][-1:]]
        c2 = pg.evaluate(PLANNED)
        print('C) eine Frage:', one, '| Wahl nach „Source ▾“:', kept, go, '| ↻ neu:', c1, '| neues Werk:', c2)
        results.append(one == [False, True] and kept and go == '↻ Repeat afresh' and c2 is False and c1[0] == [''] and c1[1] is not None and len(c1[1]) == 1 and c1[2] == ['Import repeated afresh – everything held of this release is forgotten (works created in MusicBrainz stay known)'])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_aliascap():
    """Credits Importer 3.44.1 (collected item Z-ALC; Q-ea, Q-ec, Q-ek): Discogs aliases looked up per import – at most the number of
    ⚙ Settings → Sources (here 2; default 12), those with the most rows first; a message says how many; the others have "Discogs
    aliases …" at their entries, a click looks up that one (its suggestion follows)."""
    orig_rel = H.discogs_release
    ex = lambda name, role, i: {'name': name, 'anv': '', 'role': role, 'tracks': '', 'id': i, 'join': ''}

    def rel():
        d = orig_rel()
        d['extraartists'] += [ex('Alias One', 'Guitar', 3041), ex('Alias Two', 'Bass', 3042), ex('Alias Two', 'Organ', 3042), ex('Alias Two', 'Piano', 3042),
                              ex('Alias Three', 'Drums', 3043), ex('Alias Four', 'Flute', 3044), ex('Alias Four', 'Oboe', 3044)]
        return d
    H.discogs_release = rel
    # (3.44.1, review) Alias Four: Discogs answers with an error – it keeps its button, the message counts the ones looked up
    H.DG_API['/artists/3044'] = None
    for i, al in [(3041, 3051), (3042, 3052), (3043, 3053)]:
        H.DG_API[f'/artists/{i}'] = {'id': i, 'name': f'A{i}', 'aliases': [{'id': al, 'name': f'Real {i}'}]}
        H.ARTISTS[al] = (H.uid('dddddddd', al - 2000), f'Real {i}')
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        asked = []
        ctx.on('request', lambda r: asked.append(int(r.url.rsplit('/', 1)[1])) if '/artists/' in r.url and 'api.discogs.com' in r.url and r.url.rsplit('/', 1)[1].isdigit() else None)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.evaluate("localStorage.setItem('dci-alias-max', '3')")
        pg.reload(); pg.add_script_tag(content=H.MAIN)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, f"{LOGS}.some(x => /Import complete/.test(x))", 90)
        H.settle(pg, 800)
        a0 = list(asked)
        msg = [m for m in pg.locator('.dci-msg').all_inner_texts() if 'Discogs aliases looked up' in m]
        btn = pg.evaluate("[...document.querySelectorAll('section.dci-group')].filter(g => g.querySelector('[data-act=aliases-fetch]')).map(g => g.querySelector('.dci-gname strong').textContent.trim())")
        print('A) gefragt:', a0, '| Meldung:', msg, '| Knopf bei:', btn)
        # three asked by their rows (Alias Two 3, Alias Four 2, Alias One 1 – Alias Three 1 comes later in the dashboard); Alias Four
        # failed: 2 of 4 looked up, the button at Alias Four and Alias Three
        results.append(a0 == [3042, 3044, 3041] and msg and 'for 2 of 4 artists' in msg[0] and sorted(btn) == ['Alias Four', 'Alias Three'])
        sec = pg.evaluate("[...document.querySelectorAll('section.dci-group')].find(g => g.querySelector('.dci-gname strong').textContent.trim() === 'Alias Three').dataset.group")
        pg.click(f'section[data-group="{sec}"] [data-act=aliases-fetch]')
        H.wait_for(pg, f"!!document.querySelector('section[data-group=\"{sec}\"] [data-act=alias-use]')", 20)
        sugg = pg.evaluate(f"[...document.querySelectorAll('section[data-group=\"{sec}\"] [data-act=alias-use]')].map(b => b.textContent.trim())")
        print('B) nach Klick gefragt:', asked[len(a0):], '| Vorschlag:', sugg, '| Fehler:', errs)
        results.append(asked[len(a0):] == [3043] and sugg and sugg[0].startswith('Real 3043') and not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_alias3108():
    """Credits Importer 3.108.0 (collected item Z-ALIAS): "Create artist …" fills in "performs as" for Discogs's aliases MusicBrainz has.
    A) Pseudo Man (Discogs "Real Name": Real Person; alias Real Person, in MusicBrainz): "Real Person performs as Pseudo Man" – the
       relationship "is person" backward; the dialog names it.
    B) Plain Guy (no real name; alias Stage Name, in MusicBrainz): not filled in – the dialog asks who the person is; "Plain Guy performs
       as Stage Name" chosen: the form again, with it (forward).
    C) Some Group (a group; alias Other Group in MusicBrainz): only named, not filled in.
    D) (review) B's answer reaches the form opened "in a window"; answered again with the window open, the window gets the new form
       (the frame stays empty – no second form)."""
    import urllib.parse
    ex = lambda name, role, i: {'name': name, 'anv': '', 'role': role, 'tracks': '', 'id': i, 'join': ''}
    orig_rel = H.discogs_release
    for i, n in ((3041, 'Real Person'), (3043, 'Stage Name'), (3045, 'Other Group')):
        H.ARTISTS[i] = (H.uid('dddddddd', i), n)

    def rel():
        d = orig_rel()
        d['extraartists'] += [ex('Pseudo Man', 'Guitar', 3040), ex('Plain Guy', 'Bass', 3042), ex('Some Group', 'Drums', 3044)]
        return d
    H.discogs_release = rel
    H.DG_API['/artists/3040'] = {'id': 3040, 'name': 'Pseudo Man', 'realname': 'Real Person', 'aliases': [{'id': 3041, 'name': 'Real Person'}]}
    H.DG_API['/artists/3042'] = {'id': 3042, 'name': 'Plain Guy', 'aliases': [{'id': 3043, 'name': 'Stage Name'}]}
    H.DG_API['/artists/3044'] = {'id': 3044, 'name': 'Some Group', 'aliases': [{'id': 3045, 'name': 'Other Group'}], 'members': [{'id': 3999, 'name': 'Nobody', 'active': True}]}
    group = lambda pg, name: pg.evaluate(f"[...document.querySelectorAll('section.dci-group')].find(g => g.querySelector('.dci-gname strong').textContent === {name!r}).dataset.group")
    q = lambda url: dict(urllib.parse.parse_qsl(urllib.parse.urlparse(url).query))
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
            out = {}
            for name in ('Pseudo Man', 'Plain Guy', 'Some Group'):
                pg.click(f'section[data-group="{group(pg, name)}"] [data-act=artist-create]')
                pg.wait_for_selector('[data-el=sub]:not([hidden])', timeout=20000)
                url = pg.evaluate("document.querySelector('[data-el=sub-frame]').src")
                info = pg.evaluate("document.querySelector('[data-el=sub-info]').textContent")
                asks = pg.evaluate("[...document.querySelectorAll('[data-el=sub-info] [data-act=alias-dir]')].map(b => b.textContent)")
                after = None
                if asks:
                    pg.click('[data-el=sub-info] [data-act=alias-dir][data-dir=fwd]')
                    H.settle(pg, 400)
                    after = pg.evaluate("document.querySelector('[data-el=sub-frame]').src")
                    # D) (review) "open in window" after the answer: the window has it; answered again with the window open – the
                    #    window loads the new form, the frame stays empty
                    with ctx.expect_page() as pinfo:
                        pg.click('[data-act=sub-window]')
                    popup = pinfo.value
                    popup.wait_for_load_state()
                    win1 = popup.url
                    pg.click('[data-el=sub-info] [data-act=alias-dir][data-dir=back]')
                    H.settle(pg, 800)
                    win2, frame2 = popup.url, pg.evaluate("document.querySelector('[data-el=sub-frame]').src")
                    popup.close()
                    out['win'] = (q(win1), q(win2), frame2)
                    print('D) Fenster:', {k: v for k, v in q(win1).items() if k.startswith('rels')}, {k: v for k, v in q(win2).items() if k.startswith('rels')}, '| Rahmen:', frame2)
                pg.click('[data-act=sub-close]')
                H.settle(pg, 200)
                out[name] = (q(url), ' '.join(info.split()), asks, q(after) if after else None)
                print(name, {k: v for k, v in out[name][0].items() if k.startswith('rels')}, '|', out[name][1][:200], '|', asks, '|', {k: v for k, v in (out[name][3] or {}).items() if k.startswith('rels')})
            a, bb, c = out['Pseudo Man'], out['Plain Guy'], out['Some Group']
            results.append(a[0].get('rels.0.target') == H.ARTISTS[3041][0] and a[0].get('rels.0.type') == '108' and a[0].get('rels.0.backward') == '1'
                           and '“performs as” to Real Person' in a[1] and not a[2])
            results.append('rels.0.target' not in bb[0] and bb[2] == ['Plain Guy performs as Stage Name', 'Stage Name performs as Plain Guy', 'not taken']
                           and bb[3] and bb[3].get('rels.0.target') == H.ARTISTS[3043][0] and bb[3].get('rels.0.type') == '108' and 'rels.0.backward' not in bb[3])
            results.append(not any(v == H.ARTISTS[3045][0] for v in c[0].values()) and 'Other Group' in c[1] and not c[2])
            w1, w2, f2 = out['win']
            results.append(w1.get('rels.0.target') == H.ARTISTS[3043][0] and 'rels.0.backward' not in w1 and w2.get('rels.0.backward') == '1' and f2 == 'about:blank')
            print('Fehler:', errs)
            results.append(not errs)
            b.close()
    finally:
        H.discogs_release = orig_rel
        for i in (3041, 3043, 3045):
            H.ARTISTS.pop(i, None)
        for k in ('/artists/3040', '/artists/3042', '/artists/3044'):
            H.DG_API.pop(k, None)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_artdates3141():
    """Credits Importer 3.141.0 (collected item Z-ARTDATES, rule S238; answers of 2026-11-13 09:28, 09:32): "Create artist" from Discogs takes
    the dates of the profile – however it is written.
    A) "Born: July 28th, 1952" → begin 1952-07-28, no end.
    B) "Born December 17th, 1941, in the district of Lawrence Hall in rural St. Ann, Jamaica, and passed away on August 24th, 2017." →
       1941-12-17 – 2017-08-24, ended.
    C) "Born: 9 October 1940 in Liverpool, … son of [a3405982]. \r\nDied: 8 December 1980 in NYC, NY, USA." → 1940-10-09 – 1980-12-08.
    D) "Born: 27 November 1942, Seattle, USA – Died: 18 September 1970, London, UK." → 1942-11-27 – 1970-09-18.
    E) Bach's long profile ("… was born on March 21, 1685 in Eisenach … the mid-20th century … He died on July 28, 1750.") → 1685-03-21 –
       1750-07-28.
    F) "Jane Doe (1952–2010) was a singer." → 1952 – 2010 (the years only).
    G) Only someone else's ("His father died in 1950.") → no dates. H) A group: "Formed in 1965 in London. Disbanded in 1980." → 1965 – 1980.
    I) The dialog says "the dates … (from the Discogs profile)". J) Rule S238 off: no dates."""
    import urllib.parse
    BACH = ("Johann Sebastian Bach was born on March 21, 1685 in Eisenach, Thuringia, Germany. A prolific German composer and organist, his sacred "
            "and secular works drew together the strands of the baroque genre. From 1723 until his death he was Thomascantor at Leipzig.\r\n\r\n"
            "In a scholarly context, the appearance of “BWV” … Established in the mid-20th century through the Bach-Werke-Verzeichnis, BWV numbers "
            "provide a standardized system.\r\n\r\nRevered for their intellectual depth, J.S. Bach's works include the Brandenburg concertos. He died on July 28, 1750.")
    PEOPLE = [(3101, 'Larry Marshall', 'Born: July 28th, 1952', 'A', ('1952', '7', '28'), None),
              (3102, 'Leroy Sibbles', 'Born December 17th, 1941, in the district of Lawrence Hall in rural St. Ann, Jamaica, and passed away on August 24th, 2017.', 'B', ('1941', '12', '17'), ('2017', '8', '24')),
              (3103, 'John Lennon', 'Born: 9 October 1940 in Liverpool, Lancashire, UK, son of [a3405982]. \r\nDied: 8 December 1980 in NYC, NY, USA.', 'C', ('1940', '10', '9'), ('1980', '12', '8')),
              (3104, 'Jimi Hendrix', 'Born: 27 November 1942, Seattle, USA – Died: 18 September 1970, London, UK.', 'D', ('1942', '11', '27'), ('1970', '9', '18')),
              (3105, 'Johann Sebastian Bach', BACH, 'E', ('1685', '3', '21'), ('1750', '7', '28')),
              (3106, 'Jane Doe', 'Jane Doe (1952–2010) was a singer.', 'F', ('1952', None, None), ('2010', None, None)),
              (3107, 'Sonny Son', 'Jazz pianist. His father died in 1950.', 'G', None, None)]
    orig = H.discogs_release

    def rel():
        d = orig()
        ex = lambda name, role, i: {'name': name, 'anv': '', 'role': role, 'tracks': '', 'id': i, 'join': ''}
        d['extraartists'] = [ex(n, 'Piano', i) for i, n, *_ in PEOPLE] + [ex('Old Group', 'Performer', 3108)]
        return d
    H.discogs_release = rel
    for i, n, prof, *_ in PEOPLE:
        H.DG_API[f'/artists/{i}'] = {'id': i, 'name': n, 'profile': prof, 'aliases': [], 'urls': []}
    H.DG_API['/artists/3108'] = {'id': 3108, 'name': 'Old Group', 'profile': 'Formed in 1965 in London. Disbanded in 1980.', 'aliases': [], 'urls': [],
                                 'members': [{'id': 3999, 'name': 'Somebody', 'active': False}]}

    def form(pg, name):
        sel = f"section.dci-group:has(.dci-gname strong:text-is('{name}')) [data-act=artist-create]"
        pg.locator(sel).first.click()
        pg.wait_for_selector('[data-el=sub]:not([hidden])', timeout=20000)
        url = pg.evaluate("document.querySelector('[data-el=sub-frame]').src")
        info = pg.evaluate("document.querySelector('[data-el=sub-info]').textContent")
        pg.click('[data-act=sub-close]')
        H.settle(pg, 200)
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(url).query))
        d = lambda k: (q.get(f'edit-artist.period.{k}_date.year'), q.get(f'edit-artist.period.{k}_date.month'), q.get(f'edit-artist.period.{k}_date.day'))
        return d('begin'), d('end'), q.get('edit-artist.period.ended'), info

    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        for off in (False, True):
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda dl: dl.accept())
            if off:
                pg.evaluate("localStorage.setItem('dci-rules-off', JSON.stringify(['S238']))")
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 800)
            for i, n, prof, run, beg, end in PEOPLE + [(3108, 'Old Group', '', 'H', ('1965', None, None), ('1980', None, None))]:
                bg, en, ended, info = form(pg, n.replace(' (2)', ''))
                print(f'{run})' if not off else f'J{run})', n, bg, en, ended, '|', info[:140].replace('\n', ' '))
                none = (None, None, None)
                if off:
                    results.append(bg == none and en == none and not ended)
                else:
                    results.append(bg == (beg or none) and en == (end or none) and (ended == '1') == bool(end))
                    if run == 'B':
                        results.append('the dates 1941-12-17 – 2017-08-24 (from the Discogs profile)' in info)
            print('Fehler:', errs)
            results.append(not errs)
            ctx.close()
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_artdates3141r():
    """Credits Importer 3.141.0 (review of Z-ARTDATES): no dates of someone else, none that are no dates of birth or death.
    A) "Guitarist of Metallica (1983–2001)." – none; B) "Not to be confused with John Smith, born 1950." – none; C) "Discography:\n* 1985 Debut" –
    none; D) "He was born on May 2, 1950 in Ohio." – 1950-05-02; E) "Ann Bee (b. 1930, d. 2001) was a pianist." – 1930 – 2001; F) "Geboren am
    3. Mai 1950 in Köln." – 1950-05-03; G) a group "Split up in 1995 and re-formed in 2005." – no begin (re-formed is none), no end (split
    up names no year right after it… it does: 1995)."""
    import urllib.parse
    PEOPLE = [(3201, 'Kirk Ham', 'Guitarist of Metallica (1983–2001).', 'A', None, None),
              (3202, 'John Smyth', 'Not to be confused with John Smith, born 1950.', 'B', None, None),
              (3203, 'Disco Kid', 'Discography:\n* 1985 Debut album\n† 1999 Memorial', 'C', None, None),
              (3204, 'Ohio Man', 'He was born on May 2, 1950 in Ohio.', 'D', ('1950', '5', '2'), None),
              (3205, 'Ann Bee', 'Ann Bee (b. 1930, d. 2001) was a pianist.', 'E', ('1930', None, None), ('2001', None, None)),
              (3206, 'Hans Koeln', 'Geboren am 3. Mai 1950 in Köln.', 'F', ('1950', '5', '3'), None)]
    orig = H.discogs_release

    def rel():
        d = orig()
        ex = lambda name, role, i: {'name': name, 'anv': '', 'role': role, 'tracks': '', 'id': i, 'join': ''}
        d['extraartists'] = [ex(n, 'Piano', i) for i, n, *_ in PEOPLE] + [ex('Reform Band', 'Performer', 3207)]
        return d
    H.discogs_release = rel
    for i, n, prof, *_ in PEOPLE:
        H.DG_API[f'/artists/{i}'] = {'id': i, 'name': n, 'profile': prof, 'aliases': [], 'urls': []}
    H.DG_API['/artists/3207'] = {'id': 3207, 'name': 'Reform Band', 'profile': 'Split up in 1995 and re-formed in 2005.', 'aliases': [], 'urls': [],
                                 'members': [{'id': 3998, 'name': 'Somebody', 'active': False}]}
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda dl: dl.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 800)
        none = (None, None, None)
        for i, n, prof, run, beg, end in PEOPLE + [(3207, 'Reform Band', '', 'G', None, ('1995', None, None))]:
            sel = f"section.dci-group:has(.dci-gname strong:text-is('{n}')) [data-act=artist-create]"
            pg.locator(sel).first.click()
            pg.wait_for_selector('[data-el=sub]:not([hidden])', timeout=20000)
            q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(pg.evaluate("document.querySelector('[data-el=sub-frame]').src")).query))
            pg.click('[data-act=sub-close]')
            H.settle(pg, 200)
            d = lambda k: (q.get(f'edit-artist.period.{k}_date.year'), q.get(f'edit-artist.period.{k}_date.month'), q.get(f'edit-artist.period.{k}_date.day'))
            print(f'{run})', n, d('begin'), d('end'))
            results.append(d('begin') == (beg or none) and d('end') == (end or none))
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_video3164():
    """Credits Importer 3.164.0 (proposals F-VIDEOLEVEL, F-DJMIX, F-PRECLEVEL; rules S296, S297). Discogs with "Video Director – Vid Dir",
    "Cameras – Cam Op" and "Mixed By – Mix Guy" for the whole release.
    A) No track is a video: the video director and the camera work are on the release (the camera work was on the recordings).
    B) Every track is a video: both on the recordings (the video director was on the release).
    C) The release group is a DJ mix: "Mixed By" asks – the engineer of the mix or the DJ-mix. Without that type it is the mix, not asked.
    D) ℗: on the recordings; with the quick switch S297 on, on the release."""
    for i, (name, t1) in enumerate([('video director', 'release'), ('video director', 'recording'), ('mix-DJ', 'release')]):
        H.lt(1310 + i, f'1d4c0b5b-0000-4000-8000-00000000131{i}', name, 'artist', t1, ())
    H.lt(1313, '1d4c0b5b-0000-4000-8000-000000001313', 'phonographic copyright', 'label', 'recording', ())
    # (MusicBrainz's own name of "miscellaneous support" – the fixture names it in full)
    H.lt(1314, '1d4c0b5b-0000-4000-8000-000000001314', 'misc', 'artist', 'release', (1150,))
    H.lt(1315, '1d4c0b5b-0000-4000-8000-000000001315', 'misc', 'artist', 'recording', (1150,))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    orig, orig_ws = H.discogs_release, H.ws_release
    ex = lambda name, role, i: {'name': name, 'anv': '', 'role': role, 'tracks': '', 'id': i, 'join': ''}  # noqa: E731
    rg = {'types': []}

    def rel():
        d = orig()
        d['extraartists'] += [ex('Vid Dir', 'Video Director', 3101), ex('Cam Op', 'Cameras', 3102), ex('Mix Guy', 'Mixed By', 3103)]
        return d

    def ws(full=False):
        d = orig_ws(full)
        d['release-group'] = dict(d['release-group'], **{'secondary-types': rg['types']})
        return d
    H.discogs_release, H.ws_release = rel, ws
    ROWS = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(),
      [...g.querySelectorAll('tr.dci-row')].map(r => [(r.querySelector('.dci-drole') || { dataset: {} }).dataset.raw || '',
        (r.querySelector('[data-act=level][aria-pressed=true]') || { dataset: {} }).dataset.level || '', /on a DJ mix/.test(r.textContent)])])))()"""
    results = []

    def run(b, rules=None):
        ctx = H.new_context(b)
        if rules:
            ctx.add_init_script(f"if (location.host === 'musicbrainz.org') localStorage.setItem('dci-rules-off', JSON.stringify({rules}));")
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 1200)
        got = pg.evaluate(ROWS)
        ctx.close()
        return got, errs
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            a, errs = run(b)
            print('A)', a.get('Vid Dir'), a.get('Cam Op'), a.get('Mix Guy'), '| ℗', [r for r in a.get('Sony', []) if 'Phonographic' in r[0]], errs)
            results.append(a.get('Vid Dir') == [['Video Director', 'release', False]] and a.get('Cam Op') == [['Cameras', 'release', False]]
                           and a.get('Mix Guy') == [['Mixed By', 'recording', False]] and not errs)
            results.append([r[1] for r in a.get('Sony', []) if 'Phonographic' in r[0]] == ['recording'])
            H.VIDEO_TRACKS.update(range(len(H.TITLES)))
            bv, errs = run(b)
            print('B)', bv.get('Vid Dir'), bv.get('Cam Op'), errs)
            results.append(bv.get('Vid Dir') == [['Video Director', 'recording', False]] and bv.get('Cam Op') == [['Cameras', 'recording', False]] and not errs)
            H.VIDEO_TRACKS.clear()
            rg['types'] = ['DJ-mix']
            c, errs = run(b)
            print('C)', c.get('Mix Guy'), errs)
            results.append(len(c.get('Mix Guy') or []) == 1 and c['Mix Guy'][0][0] == 'Mixed By' and c['Mix Guy'][0][2] is True and not errs)
            rg['types'] = []
            d, errs = run(b, "['+S297']")
            print('D)', [r for r in d.get('Sony', []) if 'Phonographic' in r[0]], errs)
            results.append([r[1] for r in d.get('Sony', []) if 'Phonographic' in r[0]] == ['release'] and not errs)
            b.close()
    finally:
        H.discogs_release, H.ws_release = orig, orig_ws
        H.VIDEO_TRACKS.clear()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_videotracks3169():
    """Credits Importer 3.169.0 (Z-VIDEOTRACKS; corrects F-VIDEOLEVEL of 3.164.0). Discogs with "Video Director – Vid Dir" and "Cameras –
    Cam Op" for the whole release of four tracks.
    A) Tracks 1 and 2 are videos, 3 and 4 are not: both credits on the recordings – of tracks 1 and 2 only (3.164.0 put them on the release).
    B) No track is a video: on the release. C) All four are videos: on the recordings, all four tracks."""
    for i, (name, t1) in enumerate([('video director', 'release'), ('video director', 'recording')]):
        H.lt(1320 + i, f'1d4c0b5b-0000-4000-8000-00000000132{i}', name, 'artist', t1, ())
    H.lt(1324, '1d4c0b5b-0000-4000-8000-000000001324', 'misc', 'artist', 'release', (1150,))
    H.lt(1325, '1d4c0b5b-0000-4000-8000-000000001325', 'misc', 'artist', 'recording', (1150,))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    orig = H.discogs_release
    ex = lambda name, role, i: {'name': name, 'anv': '', 'role': role, 'tracks': '', 'id': i, 'join': ''}  # noqa: E731

    def rel():
        d = orig()
        d['extraartists'] += [ex('Vid Dir', 'Video Director', 3101), ex('Cam Op', 'Cameras', 3102)]
        return d
    H.discogs_release = rel
    ROWS = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(),
      [...g.querySelectorAll('tr.dci-row')].map(r => [(r.querySelector('[data-act=level][aria-pressed=true]') || { dataset: {} }).dataset.level || '', 0,
        (r.querySelector('.dci-c-tracks') || { textContent: '' }).textContent.replace(/\\s+/g, ' ').trim().slice(0, 60)])])))()"""
    results = []

    def run(b, videos):
        H.VIDEO_TRACKS.clear()
        H.VIDEO_TRACKS.update(videos)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.settle(pg, 1200)
        got = pg.evaluate(ROWS)
        ctx.close()
        return got, errs
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            for tag, videos in (('A)', [0, 1]), ('B)', []), ('C)', [0, 1, 2, 3])):
                got, errs = run(b, videos)
                print(tag, got.get('Vid Dir'), got.get('Cam Op'), errs)
                want = {'A)': ('recording', '2 of 4 tracks'), 'B)': ('release', ''), 'C)': ('recording', '4 of 4 tracks')}[tag]
                ok = lambda rows: len(rows or []) == 1 and rows[0][0] == want[0] and (want[1] in rows[0][2] if want[1] else 'tracks' not in rows[0][2].replace('Tracks and status', ''))  # noqa: E731
                results.append(ok(got.get('Vid Dir')) and ok(got.get('Cam Op')) and not errs)
            b.close()
    finally:
        H.discogs_release = orig
        H.VIDEO_TRACKS.clear()
    print('Ergebnis:', 'OK' if results and all(results) else 'FEHLER', results)


def case_freshall3209():
    """Credits Importer 3.209.0 (collected item Z-FRESHALL, rule S410): "Remember changes" on. Bass Man credited "fretless", a track
    group "Side A" made by hand – then "↻ Repeat import" → "Start afresh".
    A) After it: no credit, the track pool and the date pool without what was made by hand; nothing of them in the browser's storage.
    B) The page loaded again and imported: still nothing of it.
    C) S410 off (as 3.208.0): the track group stays – after the repeat and after the page is loaded again.
    D) (3.210.0, Z-FRESHALL2, S413) the source and the media chosen for the release: forgotten by "Start afresh"; with S413 off kept."""
    ROWS = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      return g ? [...g.querySelectorAll('tr.dci-row')].map(tr => (tr.querySelector('[data-f=role-credit]') || { value: '-' }).value) : null; }"""
    row_of = "(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name); const t = g && g.querySelector('tr.dci-row'); return t ? t.dataset.row : ''; }"
    TG = "[...document.querySelectorAll('.dci-pools-body .dci-pchip-tg')].map(c => c.textContent.replace(/\\s+/g, ' ').trim())"
    STORE = f"['dci-track-pool:{H.REL}', 'dci-remember:{H.REL}'].map(k => localStorage.getItem(k))"
    rem0, view0 = H.REMEMBER, H.ENTRIES_VIEW

    def run(p, off=()):
        H.RULES_OFF = list(off)
        H.REMEMBER = True
        H.ENTRIES_VIEW = 'legacy'
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)

        def start():
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.settle(pg, 800)
            return pg, errs
        pg, errs = start()
        r = pg.evaluate(row_of, 'Bass Man')
        pg.fill(f'tr.dci-row[data-row="{r}"] [data-f=role-credit]', 'fretless')
        pg.press(f'tr.dci-row[data-row="{r}"] [data-f=role-credit]', 'Tab')
        pg.click('[data-act=tg-new]')
        pg.fill('[data-f=tg-name]', 'Side A')
        pg.check('[data-f=tg-track][data-i="0"]')
        pg.click('[data-act=tg-save]')
        H.settle(pg, 1500)
        before = [pg.evaluate(ROWS, 'Bass Man'), pg.evaluate(TG)]
        pg.evaluate(f"""() => {{ for (const k of ['dci-source-pick', 'dci-media-sel']) {{ const a = JSON.parse(localStorage.getItem(k) || '{{}}') || {{}};
          a['{H.REL}'] = k === 'dci-source-pick' ? {{ source: 'discogs', id: '1', at: Date.now() }} : {{ media: [1], release: true, at: Date.now() }}; localStorage.setItem(k, JSON.stringify(a)); }} }}""")
        pg.click('[data-el=source] [data-act=repeat-open]'); H.settle(pg, 200)
        pg.click('[data-el=repeat] label:has(input[value=fresh])')
        pg.click('[data-el=repeat] [data-act=repeat-do]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 60)
        H.settle(pg, 1500)
        after = [pg.evaluate(ROWS, 'Bass Man'), pg.evaluate(TG), pg.evaluate(STORE),
                 pg.evaluate(f"['dci-source-pick', 'dci-media-sel'].map(k => !!(JSON.parse(localStorage.getItem(k) || '{{}}') || {{}})['{H.REL}'])")]
        pg.close()
        pg, errs2 = start()
        again = [pg.evaluate(ROWS, 'Bass Man'), pg.evaluate(TG)]
        b.close()
        return before, after, again, errs + errs2

    results = []
    try:
        with sync_playwright() as p:
            before, after, again, errs = run(p)
            print('A)', before, '→', after)
            picks_on = after[3]
            results.append(before[0] == ['fretless'] and any('Side A' in x for x in before[1]) and after[0] == [''] and not any('Side A' in x for x in after[1])
                           and after[2][0] is None and 'fretless' not in (after[2][1] or ''))
            print('B)', again, errs)
            results.append(again[0] == [''] and not any('Side A' in x for x in again[1]) and not errs)
            before, after, again, errs = run(p, off=['S410'])
            print('C)', after[:2], again, errs)
            results.append(any('Side A' in x for x in after[1]) and any('Side A' in x for x in again[1]) and not errs)
            before, after, again, errs = run(p, off=['S413'])
            print('D)', picks_on, after[3], errs)
            results.append(picks_on == [False, False] and after[3] == [True, True] and not errs)
    finally:
        H.REMEMBER, H.ENTRIES_VIEW = rem0, view0
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_noteallsupp3214():
    """Credits Importer 3.214.0 (collected item Z-NOTEALLSUPP, rule S432): the edit note names every source added – three added by hand to
    the state: a Bandcamp album that added nothing, a text pasted in that confirmed Bass Man's bass, a text read from images that added
    nothing.
    A) "Also read: https://x.bandcamp.com/album/y", "Also from: text pasted in", "Also read: text from images" above "Script:" (until
       3.213.0 only sources with an address that added something).
    B) S432 off: none of them."""
    main0 = H.MAIN
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    SETUP = """() => { const S = window.__S;
      S.suppSources.set('BCX', { name: 'Bandcamp', url: 'https://x.bandcamp.com/album/y', ocr: false });
      S.suppSources.set('TXX', { name: 'the text', url: '', ocr: false, text: 'Bass Man – bass' });
      S.suppSources.set('OCX', { name: 'the cover art', url: '', ocr: true });
      const a = [...S.artists.values()].find(x => x.name === 'Bass Man');
      S.rows.filter(r => r.artistKey === a.key && r.level !== 'skip').forEach(r => { r.confirmedBy = new Set(['TXX']); }); }"""

    def run(p, off=()):
        H.RULES_OFF = list(off)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 800)
        pg.evaluate(SETUP)
        H.stage_click(pg, least=3000)
        pg.evaluate("document.querySelectorAll('.dci-subdlg button').forEach(b => { if (/^no$|nein|not now/i.test(b.textContent.trim())) b.click(); })")
        note = pg.evaluate("document.getElementById('edit-note-text').value").splitlines()
        b.close()
        return note, errs
    results = []
    try:
        with sync_playwright() as p:
            note, errs = run(p)
            head = note[:note.index(next(l for l in note if l.startswith('Script:')))] if any(l.startswith('Script:') for l in note) else note
            print('A)', head, errs)
            results.append(head[1:] == ['Also read: https://x.bandcamp.com/album/y', 'Also from: text pasted in', 'Also read: text from images'] and not errs)
            note2, errs2 = run(p, off=['S432'])
            print('B)', [l for l in note2 if l.startswith('Also')])
            results.append(not [l for l in note2 if l.startswith('Also')] and not errs2)
    finally:
        H.MAIN = main0
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_rgsources3214():
    """Credits Importer 3.214.0 (collected item Z-RGSOURCES, rule S433): two other releases of the release group – a CD linking a Discogs
    release (INTAKT 151) and a vinyl edition linking a Bandcamp album and the Discogs release once more.
    A) "＋ Source": the bar has "＋ sources of other releases (2)", folded; a click shows "Discogs 7777 · CD · INTAKT 151" and the Bandcamp
       album with "2×Vinyl"; the release's own links stay where they were.
    B) The Bandcamp album of the other edition added: its mix credit not ticked, marked "Another edition … – decide yourself"; the
       bass ticked as usual.
    C) S433 off: no such button."""
    import common_rows as C  # noqa: F401
    ALBUM = 'https://otheredition.bandcamp.com/album/vinyl'
    H.BC_PAGES[ALBUM] = H.bc_page({'artist': 'Test Band', 'current': {'title': 'Testalbum', 'credits': 'Mixed by Mix Person\nTrumpet: Guitar Guy (track 2)', 'about': ''},
                                   'trackinfo': [{'track_num': i + 1, 'title': t} for i, t in enumerate(H.TITLES)]})
    H.attr(9120, 'trumpet', 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    url = lambda u: {'target-type': 'url', 'type': 'discogs', 'url': {'resource': u}}
    H.RG_BROWSE[:] = [
        {'id': H.uid('cdcdcdcd', 1), 'country': 'CH', 'media': [{'format': 'CD'}], 'label-info': [{'catalog-number': 'INTAKT 151'}],
         'relations': [url('https://www.discogs.com/release/7777-x')]},
        {'id': H.uid('cdcdcdcd', 2), 'media': [{'format': 'Vinyl'}, {'format': 'Vinyl'}], 'label-info': [],
         'relations': [url(ALBUM), url('https://www.discogs.com/release/7777-x')]}]

    def run(p, off=()):
        H.RULES_OFF = list(off)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 1500)
        H.open_supp(pg)
        btn = pg.evaluate("(document.querySelector('[data-act=rg-src-toggle]') || {}).textContent || ''").strip()
        shown, items = [], []
        if btn:
            folded = pg.evaluate("!document.querySelector('.dci-supp-rg')")
            pg.click('[data-act=rg-src-toggle]')
            H.settle(pg, 300)
            shown = [folded] + pg.evaluate("[...document.querySelectorAll('.dci-supp-rg [data-act=supp-load]')].map(b => b.textContent.replace(/\\s+/g, ' ').trim())")
            pg.locator('.dci-supp-rg [data-act=supp-load]', has_text='Bandcamp').first.click()
            H.wait_for(pg, "document.querySelectorAll('.dci-supp-row').length > 0", 30)
            H.settle(pg, 500)
            items = pg.evaluate("[...document.querySelectorAll('.dci-supp-row')].map(tr => [tr.textContent.includes('Mix Person') ? 'mix' : tr.textContent.includes('Guitar Guy') ? 'trumpet' : '?', !!(tr.querySelector('input') || {}).checked, !!tr.querySelector('.dci-supp-must')])")
        b.close()
        return btn, shown, items, errs
    results = []
    try:
        with sync_playwright() as p:
            btn, shown, items, errs = run(p)
            print('A)', btn, shown, errs)
            results.append(btn == '＋ sources of other releases (2)' and shown[:1] == [True] and len(shown) == 3
                           and any('7777 · CD · INTAKT 151' in x for x in shown[1:]) and any('Bandcamp' in x and '2×Vinyl' in x for x in shown[1:]) and not errs)
            print('B)', items)
            results.append(['mix', False, True] in items and ['trumpet', True, False] in items)
            btn2, _, _, errs2 = run(p, off=['S433'])
            print('C)', repr(btn2))
            results.append(btn2 == '' and not errs2)
    finally:
        H.RG_BROWSE[:] = []
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_links3238():
    """Credits Importer 3.238.0 (collected items Z-LINKAUTO, Z-SRCTABORDER; rules S591, S590): a release linked to three Discogs releases –
    1234, 1240 (more credits) and 999 (Discogs does not have it).
    A) "+ ↗" before the dashboard is open: no dialog – each read and counted, Discogs 1240 (the most relationships) imported, the log says so;
       nothing remembered for the release; the background tab opens Discogs 1240, the page the import took (GM_openInTab).
    B) S590 off: the tab opens the first link at once (Discogs 1234), whatever the import takes.
    C) S591 off: the dialog that compares them (3.24.0)."""
    dg = H.discogs_release()
    more = dict(dg, id=1240, title='Testalbum (deluxe)')
    more['extraartists'] = dg['extraartists'] + [{'name': 'Keys Guy', 'anv': '', 'role': 'Piano', 'tracks': '', 'id': 3003, 'join': ''},
                                                 {'name': 'Guitar Guy', 'anv': '', 'role': 'Mandolin', 'tracks': '', 'id': 3002, 'join': ''}]
    H.DG_API['/releases/1240'] = more
    H.DG_API['/releases/999'] = None
    orig_ws = H.ws_release

    def ws(full=False):
        d = orig_ws(full)
        d['relations'] += [{'target-type': 'url', 'type': 'discogs', 'url': {'resource': 'https://www.discogs.com/release/1240'}},
                           {'target-type': 'url', 'type': 'discogs', 'url': {'resource': 'https://www.discogs.com/release/999'}}]
        return d
    H.ws_release = ws
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    SOURCE = "document.querySelector('[data-el=source]').innerText.replace(/\\s+/g, ' ').slice(0, 40)"
    TABS = "(window.__gmTabs || []).map(t => t[0]).concat(window.__o || []).filter(Boolean)"
    results = []

    def run(p, off):
        H.RULES_OFF = list(off)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        pg.evaluate("window.__o = []; window.open = (u) => { window.__o.push(u); return null; }")
        pg.evaluate("document.getElementById('dci-open-src').click()")
        return b, pg, errs

    try:
        with sync_playwright() as p:
            b, pg, errs = run(p, [])
            H.wait_for(pg, f"{LOGS}.some(x => /Import complete/.test(x))", 90)
            H.settle(pg, 500)
            src = pg.evaluate(SOURCE)
            auto = [x for x in pg.evaluate(LOGS) if 'linked Discogs pages' in x]
            tabs = pg.evaluate(TABS)
            kept = pg.evaluate("localStorage.getItem('dci-source-pick')")
            dlg = pg.evaluate("!!document.querySelector('[data-el=links]:not([hidden]) .dci-link-opt')")
            print('A)', src, '|', auto, '|', tabs, '| gemerkt:', kept, '| Dialog:', dlg, errs)
            results.append('Discogs 1240' in src and len(auto) == 1 and 'Discogs 1240 taken' in auto[0] and tabs == ['https://www.discogs.com/release/1240']
                           and kept is None and not dlg and not errs)
            b.close()
            b, pg, errs = run(p, ['S590'])
            H.wait_for(pg, f"{LOGS}.some(x => /Import complete/.test(x))", 90)
            tabs2 = pg.evaluate(TABS)
            print('B) S590 off:', tabs2)
            results.append(tabs2 == ['https://www.discogs.com/release/1234'])
            b.close()
            b, pg, errs = run(p, ['S591'])
            pg.wait_for_selector('[data-el=links]:not([hidden])', timeout=30000)
            print('C) S591 off: Dialog da')
            results.append(True)
            b.close()
    finally:
        H.ws_release = orig_ws
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_overall3241():
    """Credits Importer 3.241.0 (collected item Z-TRACKOVERALL, rule S601): two CDs of 11 and 10 tracks, Discogs numbers them "1-1" … "2-10".
    "Producer [Session Originally Produced For VARA Radio By] – Aad Bos" and "Recorded By – Jan Schelling" on tracks "16 to 21", "Bass – Bass Man"
    on "3 to 5", "Synth – Keys Guy" on "25"; the notes: "2-5 to 2-10 recorded November 9, 1964 in Hilversum, The Netherlands." and a line
    "Mastered By – Mas Ter (tracks 12-14)".
    A) 16 to 21 = 2-5 to 2-10 for both, confirmed by the notes: no mark, the log says so once. 3 to 5 = 1-3 to 1-5 (not confirmed): yellow,
       "Counted through: 3 to 5 = 1-3 to 1-5 – please check". "25": beyond the last track – "Not matched: 25". The notes' "tracks 12-14":
       2-1 to 2-3, yellow.
    B) S601 off: "Not matched: 16 to 21" as before."""
    T = [f'Take {i + 1}' for i in range(21)]
    rec0, titles0, media0, dg0 = list(H.REC), list(H.TITLES), H.MEDIA, H.discogs_release
    H.TITLES[:] = T
    H.REC[:] = [H.uid('bbbbbbbb', i) for i in range(1, 22)]
    H.MEDIA = [11, 10]
    POS = [f'1-{i + 1}' for i in range(11)] + [f'2-{i + 1}' for i in range(10)]
    ex = lambda name, role, i, tracks: {'name': name, 'anv': '', 'role': role, 'tracks': tracks, 'id': i, 'join': ''}  # noqa: E731

    def dg():
        d = dg0()
        d['notes'] = ('2-5 to 2-10 recorded November 9, 1964 in Hilversum, The Netherlands.\n'
                      'Mastered By – Mas Ter (tracks 12-14)')
        d['extraartists'] = [ex('Aad Bos', 'Producer [Session Originally Produced For VARA Radio By]', 3201, '16 to 21'),
                             ex('Jan Schelling', 'Recorded By', 3202, '16 to 21'), ex('Bass Man', 'Bass', 3001, '3 to 5'),
                             ex('Keys Guy', 'Synth', 3003, '25')]
        for i, t in enumerate(d['tracklist']):
            t['position'] = POS[i]
            t['extraartists'] = []
        return d
    H.discogs_release = dg
    ROWS = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(),
      [...g.querySelectorAll('tr.dci-row')].map(r => [(r.querySelector('.dci-drole') || { dataset: {} }).dataset.raw || '',
        (r.querySelector('.dci-c-tracks') || { textContent: '' }).textContent.replace(/\\s+/g, ' ').trim().slice(0, 40),
        [...r.querySelectorAll('.dci-warn')].map(x => x.textContent.trim()).join(' | ')])])))()"""
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.replace(/\\s+/g, ' ').trim())"
    results = []

    def run(p, off=()):
        H.RULES_OFF = list(off)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, f"{LOGS}.some(x => /Import complete/.test(x))", 90)
        H.settle(pg, 800)
        got, logs = pg.evaluate(ROWS), pg.evaluate(LOGS)
        b.close()
        return got, logs, errs
    try:
        with sync_playwright() as p:
            got, logs, errs = run(p)
            ov = [x for x in logs if 'counted through' in x]
            print('A)', got.get('Aad Bos'), got.get('Jan Schelling'), got.get('Bass Man'), got.get('Keys Guy'), got.get('Mas Ter'), '|', ov, errs)
            first = lambda k: (got.get(k) or [['', '', '']])[0]  # noqa: E731
            results.append('6 of 21' in first('Aad Bos')[1] and not first('Aad Bos')[2] and '6 of 21' in first('Jan Schelling')[1] and not first('Jan Schelling')[2])
            results.append(len([x for x in ov if '16 to 21 = 2-5 to 2-10' in x and 'notes name them' in x]) == 1)
            results.append('3 of 21' in first('Bass Man')[1] and 'Counted through: 3 to 5 = 1-3 to 1-5 – please check' in first('Bass Man')[2])
            results.append('Not matched: 25' in first('Keys Guy')[2])
            results.append('Counted through: 12-14 = 2-1 to 2-3 – please check' in first('Mas Ter')[2] and not errs)
            got2, logs2, errs2 = run(p, ['S601'])
            print('B)', got2.get('Aad Bos'), errs2)
            results.append('Not matched: 16 to 21' in ((got2.get('Aad Bos') or [['', '', '']])[0][2]) and not any('counted through' in x for x in logs2) and not errs2)
    finally:
        H.REC[:], H.TITLES[:], H.MEDIA = rec0, titles0, media0
        H.discogs_release = dg0
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_supplink3241():
    """Credits Importer 3.241.0 (collected item Z-SUPPLINK, rule S604): a pasted text "Bass Man – bass", "New Drummer – drums" (no entries of
    MusicBrainz by name), then "+ Source" with the release's Discogs page (Bass Man and New Drummer there with their Discogs entries).
    A) Bass Man takes his Discogs entry: "found via Discogs link" (MusicBrainz has that link); the log says so; no line "new entry" for him.
    B) New Drummer (MusicBrainz has no artist with his Discogs link): "Create artist" fills in the Discogs link and his web address of Discogs
       ("not in MusicBrainz yet" in the log).
    C) S604 off: Bass Man stays without an entry of MusicBrainz."""
    import urllib.parse
    TEXT = 'Bass Man – bass\nNew Drummer – drums'
    H.MB_SEARCH['artist'] = []
    H.DG_API['/artists/3301'] = {'id': 3301, 'name': 'New Drummer', 'profile': '', 'urls': ['https://newdrummer.example/'], 'aliases': []}
    dg0 = H.discogs_release

    def dg():
        d = dg0()
        d['extraartists'].append({'name': 'New Drummer', 'anv': '', 'role': 'Drums', 'tracks': '', 'id': 3301, 'join': ''})
        return d
    H.discogs_release = dg
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.replace(/\\s+/g, ' ').trim())"
    BADGE = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === name);
      return g ? [g.querySelector('.dci-badge'), g.querySelector('[data-el=match-via]')].map(x => (x || { textContent: '' }).textContent.replace(/\\s+/g, ' ').trim()).filter(Boolean).join(' · ') : null; }"""  # (3.295.0: the badge "linked" and, after "change", how it was found)
    results = []

    def run(p, off=()):
        H.RULES_OFF = list(off)
        H.ENTRIES_VIEW = 'legacy'
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, f"{LOGS}.some(x => /Import complete/.test(x))", 60)
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', TEXT)
        pg.click('[data-act=text-load]')
        H.wait_for(pg, f"{LOGS}.filter(x => /Import complete/.test(x)).length >= 2", 90)
        H.wait_still(pg, "document.body.innerHTML", 15, 400)
        H.open_supp(pg)
        bar = pg.evaluate("[...document.querySelectorAll('.dci-suppbar .dci-supp-btn')].map(b => b.textContent.trim())")
        pg.locator('.dci-suppbar [data-act=supp-load]', has_text='Discogs').first.click()
        H.wait_for(pg, f"{LOGS}.some(x => /Added source: Discogs/.test(x))", 60)
        H.wait_for(pg, "!document.querySelector('[data-el=busy]').textContent", 30)
        H.wait_still(pg, "document.body.innerHTML", 15, 400)
        out = {'bar': bar, 'bass': pg.evaluate(f"({BADGE})('Bass Man')"), 'drum': pg.evaluate(f"({BADGE})('New Drummer')"), 'logs': [x for x in pg.evaluate(LOGS) if 'linked with its Discogs' in x],
               'items': pg.evaluate("[...document.querySelectorAll('.dci-supp-row')].map(tr => [tr.querySelector('.dci-supp-kind').textContent.trim(), tr.children[2].textContent.trim().slice(0, 12)])")}
        if not off:
            gid = pg.evaluate("[...document.querySelectorAll('section.dci-group')].filter(g => g.querySelector('.dci-gname strong').textContent.trim() === 'New Drummer').map(g => g.dataset.group)[0]")
            pg.click(f'section[data-group="{gid}"] [data-act=artist-create]')
            pg.wait_for_selector('[data-el=sub]:not([hidden])', timeout=20000)
            url = pg.evaluate("document.querySelector('[data-el=sub-frame]').src")
            q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(url).query))
            out['urls'] = [q.get('edit-artist.url.0.text'), q.get('edit-artist.url.1.text')]
        b.close()
        return out, errs
    try:
        with sync_playwright() as p:
            a, errs = run(p)
            print('A/B)', a, errs)
            results.append('found via Discogs link' in (a['bass'] or '') and any('Bass Man: linked with its Discogs entry' in x and '→ Bass Man' in x for x in a['logs'])
                           and not any(k == 'new entry' and n.startswith('Bass Man') for k, n in a['items']))
            results.append(any('New Drummer: linked with its Discogs entry' in x and 'not in MusicBrainz yet' in x for x in a['logs']) and 'Discogs link' in (a['drum'] or '')
                           and a.get('urls') == ['https://www.discogs.com/artist/3301', 'https://newdrummer.example/'] and not errs)
            c, errs2 = run(p, ['S604'])
            print('C)', c, errs2)
            results.append('found via' not in (c['bass'] or '') and not c['logs'] and not errs2)
    finally:
        H.RULES_OFF = []
        H.discogs_release = dg0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_videocopy3241():
    """Credits Importer 3.241.0 (collected item Z-VIDEOCOPY, rule S605): Discogs "Copyright (c) – Sony" on a release of four tracks.
    A) Every track a video: Sony's © on the recordings – "video copyright", the note says why. ([3.362.0] F-VIDEOCOPYMIX) Tracks 1 and 2 only: © on the release.
    B) There the level "Release": copyright (©) on the release; "Recording": video copyright on the two videos.
    C) No video: © on the release as before. D) S605 off, videos: on the release."""
    H.lt(1330, '1d4c0b5b-0000-4000-8000-000000001330', 'copyright', 'label', 'release', ())
    H.lt(1331, '1d4c0b5b-0000-4000-8000-000000001331', 'video copyright', 'label', 'recording', ())
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    orig = H.discogs_release

    def rel():
        d = orig()
        d['companies'].append({'name': 'Sony', 'entity_type_name': 'Copyright (c)', 'id': 1001, 'catno': ''})
        return d
    H.discogs_release = rel
    ROW = """(() => { const g = [...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === 'Sony');
      if (!g) return null; return [...g.querySelectorAll('tr.dci-row')].filter(r => /^Copyright/.test((r.querySelector('.dci-drole') || { dataset: {} }).dataset.raw || '')).map(r => [
        (r.querySelector('[data-act=level][aria-pressed=true]') || { dataset: {} }).dataset.level || '',
        (r.querySelector('.dci-drole') || { textContent: '' }).textContent.trim(),
        (r.querySelector('.dci-c-tracks') || { textContent: '' }).textContent.replace(/\\s+/g, ' ').trim().slice(0, 40), /video recordings/.test(r.textContent)]); })()"""
    results = []

    def run(b, videos, off=(), clicks=False):
        H.RULES_OFF = list(off)
        H.VIDEO_TRACKS.clear()
        H.VIDEO_TRACKS.update(videos)
        H.ENTRIES_VIEW = 'legacy'
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 800)
        got = [pg.evaluate(ROW)]
        if clicks:
            for lv in ('release', 'recording'):
                sel = "[...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === 'Sony')"
                pg.evaluate(f"(() => {{ const g = {sel}; const r = [...g.querySelectorAll('tr.dci-row')].find(r => /^Copyright/.test(r.querySelector('.dci-drole').dataset.raw)); r.querySelector('[data-act=level][data-level={lv}]').click(); }})()")
                H.settle(pg, 500)
                got.append(pg.evaluate(ROW))
        ctx.close()
        return got, errs
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            a, errs = run(b, [0, 1], clicks=True)
            print('A/B)', a, errs)
            results.append(a[0] and a[0][0][0] == 'release' and 'video' not in a[0][0][1].lower() and not errs)
            v, errs = run(b, [0, 1, 2, 3])
            print('A) alle Videos:', v, errs)
            results.append(v[0] and v[0][0][0] == 'recording' and 'video' in v[0][0][1].lower() and v[0][0][3] and not errs)
            results.append(a[1] and a[1][0][0] == 'release' and 'video' not in a[1][0][1].lower() and a[2] and a[2][0][0] == 'recording' and '2 of 4' in a[2][0][2])
            c, errs = run(b, [])
            print('C)', c, errs)
            results.append(c[0] and c[0][0][0] == 'release' and 'video' not in c[0][0][1].lower() and not errs)
            d, errs = run(b, [0, 1], off=['S605'])
            print('D)', d, errs)
            results.append(d[0] and d[0][0][0] == 'release' and not errs)
            b.close()
    finally:
        H.discogs_release = orig
        H.VIDEO_TRACKS.clear()
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if results and all(results) else 'FEHLER', results)


def case_order3246():
    """Credits Importer 3.246.0 (collected item Z-ORDER, rule S620): the release group links to the Wikidata item Q900 (as case wiki3149).
    A) Wikipedia is read beside the import and compared within it: "Added source: Wikipedia" before "Import complete"; read once.
    B) "⚡ Fast": the import does not wait for it – compared after "Import complete" (still read once, added as before).
    C) S620 off: compared after "Import complete" (as until 3.245.0)."""
    import re
    H.MB_EXTRA[H.RG] = [{'target-type': 'url', 'type': 'wikidata', 'url': {'resource': 'https://www.wikidata.org/wiki/Q900'}}]
    EN = """{{Infobox album
| name = Testalbum
| recorded = March 2001
| studio = [[Abbey Road Studios]], London
| producer = {{hlist|[[Bob Producer]]|[[Wiki Prod]]}}
}}"""
    H.WIKI_PAGES[('en', 'Testalbum (album)')] = {'text': EN, 'qid': 'Q900', 'langlinks': []}
    H.WD_ITEMS['Q900'] = {'claims': {'P162': ['Q910', 'Q911']}, 'sitelinks': {'enwiki': 'Testalbum (album)'}}
    H.WD_ITEMS['Q910'] = {'labels': {'en': 'Bob Producer'}}
    H.WD_ITEMS['Q911'] = {'labels': {'en': 'Wiki Prod'}}
    H.WEB_URLS['https://www.wikidata.org/wiki/Q911'] = (H.uid('dddddddd', 51), 'Wiki Prod')
    FAST = "if (localStorage.getItem('dci-fast') === null && !sessionStorage.getItem('dci-t')) { localStorage.setItem('dci-fast', 'true'); sessionStorage.setItem('dci-t', '1'); }"
    results = []

    def run(p, off=(), init=''):
        H.RULES_OFF = list(off)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        if init:
            ctx.add_init_script("if (/musicbrainz/.test(location.hostname)) {" + init + " }")
        pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Added source: Wikipedia/.test(li.textContent))", 90)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
        H.settle(pg, 800)
        lines = pg.locator('#dci-log li').all_inner_texts()
        idx = lambda pat: next((i for i, x in enumerate(lines) if re.search(pat, x)), -1)  # noqa: E731
        out = {'supp': idx('Added source: Wikipedia'), 'done': idx('Import complete'), 'bg': len([x for x in lines if 'Wikipedia read in the background' in x]),
               'on': pg.evaluate("[...document.querySelectorAll('.dci-supp-on')].map(x => x.textContent.replace(/\\s+/g, ' ').trim())"), 'errs': errs}
        b.close()
        return out
    try:
        with sync_playwright() as p:
            a = run(p)
            print('A)', a)
            results.append(0 <= a['supp'] < a['done'] and a['bg'] == 1 and any('Wikipedia (all languages) ✓ added' in x for x in a['on']) and not a['errs'])
            f = run(p, init=FAST)
            print('B)', f)
            results.append(0 <= f['done'] < f['supp'] and f['bg'] == 1 and any('Wikipedia (all languages)' in x for x in f['on']) and not f['errs'])
            c = run(p, off=['S620'])
            print('C)', c)
            results.append(0 <= c['done'] < c['supp'] and c['bg'] == 1 and not c['errs'])
    finally:
        H.MB_EXTRA.pop(H.RG, None)
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_order3262():
    """Credits Importer 3.262.0 (collected item Z-ORDER2, rule S694): the release group links to the Wikidata item Q900 (as case order3246);
    Discogs answers late (2.5 s), so Wikipedia is read before the source looks up its entries.
    A) Wikipedia's Wikidata addresses (Bob Producer Q910, Wiki Prod Q911) go into the source's request url?resource=… (the log says so); no
       request of Wikipedia's addresses alone; Wikipedia added before "Import complete", Wiki Prod found by its link.
    B) S694 off: a request of Wikipedia's addresses of its own (one request more); the same entries, the same added source.
    C) Wikipedia late (3 s), Discogs at once: the source does not wait – no merging, Wikipedia's addresses in a request of their own; the same entries."""
    import re
    H.MB_EXTRA[H.RG] = [{'target-type': 'url', 'type': 'wikidata', 'url': {'resource': 'https://www.wikidata.org/wiki/Q900'}}]
    EN = """{{Infobox album
| name = Testalbum
| recorded = March 2001
| studio = [[Abbey Road Studios]], London
| producer = {{hlist|[[Bob Producer]]|[[Wiki Prod]]}}
}}"""
    H.WIKI_PAGES[('en', 'Testalbum (album)')] = {'text': EN, 'qid': 'Q900', 'langlinks': []}
    H.WD_ITEMS['Q900'] = {'claims': {'P162': ['Q910', 'Q911']}, 'sitelinks': {'enwiki': 'Testalbum (album)'}}
    H.WD_ITEMS['Q910'] = {'labels': {'en': 'Bob Producer'}}
    H.WD_ITEMS['Q911'] = {'labels': {'en': 'Wiki Prod'}}
    H.WEB_URLS['https://www.wikidata.org/wiki/Q911'] = (H.uid('dddddddd', 51), 'Wiki Prod')
    LATE = """(() => { let f; Object.defineProperty(window, 'GM_xmlhttpRequest', { configurable: true, get() { return f; },
      set(v) { f = (d) => (PAT.test(d.url) ? setTimeout(() => v(d), MS) : v(d)); } }); })();"""
    # (Discogs's API by fetch: held back 2.5 s)
    DG = """(() => { const f0 = window.fetch; window.fetch = (u, o) => (/api\\.discogs\\.com\\/releases\\//.test(String((u && u.url) || u))
      ? new Promise((res) => setTimeout(res, 2500)).then(() => f0(u, o)) : f0(u, o)); })();"""
    WP = LATE.replace('PAT', '/wikipedia\\.org|wikidata\\.org/').replace('MS', '3000')
    STATE = """() => ({ arts: [...window.__S.artists.values()].map(a => [a.name, a.mbid || '', a.status]).sort((x, y) => (x[0] + x[1]).localeCompare(y[0] + y[1])),
      supp: ((window.__S.supp || {}).items || []).map(it => [it.kind || '', it.name || (it.g && it.g.name) || '', (it.mbids || []).join(','), it.artistKey || '']).sort((x, y) => x.join('|').localeCompare(y.join('|'))) })"""
    results = []
    main0 = H.MAIN

    def run(p, off=(), init=''):
        H.RULES_OFF = list(off)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        if init:
            ctx.add_init_script("if (/musicbrainz/.test(location.hostname)) {" + init + " }")
        urls = []
        pg, errs = H.open_mb_edit(ctx, companion=False, gm_xhr=True)
        pg.on('request', lambda r: urls.append(urllib.parse.unquote(r.url)) if '/ws/2/url?' in r.url else None)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Added source: Wikipedia/.test(li.textContent))", 90)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 90)
        H.settle(pg, 1000)
        lines = pg.locator('#dci-log li').all_inner_texts()
        idx = lambda pat: next((i for i, x in enumerate(lines) if re.search(pat, x)), -1)  # noqa: E731
        wd = [u for u in urls if 'wikidata.org' in u]
        out = {'supp': idx('Added source: Wikipedia'), 'done': idx('Import complete'), 'with': [x for x in lines if 'together with the source' in x],
               'n': len(urls), 'wdAlone': len([u for u in wd if 'discogs.com' not in u]), 'wdWith': len([u for u in wd if 'discogs.com' in u]),
               'res': max([u.count('resource=') for u in urls] or [0]), 'state': pg.evaluate(STATE), 'errs': errs}
        b.close()
        return out
    try:
        H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
        with sync_playwright() as p:
            a = run(p, init=DG)
            print('A)', {k: v for k, v in a.items() if k != 'state'}, '\n  ', a['state'])
            wp = [x for x in a['state']['arts'] if x[0] == 'Wiki Prod']
            results.append(0 <= a['supp'] < a['done'] and len(a['with']) == 1 and 'its 2 Wikidata addresses' in a['with'][0] and a['wdWith'] >= 1 and a['wdAlone'] == 0
                           and not a['errs'] and (wp == [] or wp[0][1] == H.uid('dddddddd', 51)))
            bb = run(p, off=['S694'], init=DG)
            print('B)', {k: v for k, v in bb.items() if k != 'state'})
            results.append(not bb['with'] and bb['wdAlone'] == 1 and bb['wdWith'] == 0 and bb['n'] == a['n'] + 1 and bb['state'] == a['state'] and not bb['errs'])
            c = run(p, init=WP)
            print('C)', {k: v for k, v in c.items() if k != 'state'})
            results.append(not c['with'] and c['wdAlone'] == 1 and c['wdWith'] == 0 and c['state'] == a['state'] and not c['errs'])
    finally:
        H.MB_EXTRA.pop(H.RG, None)
        H.RULES_OFF = []
        H.MAIN = main0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


TS3325_A = ' (live, Maxwell’s, Hoboken, NJ, 17 January 1991)'
TS3325_B = ' (live, Citi Club, Boston, 18 May 1991)'
TS3325_SONGS = ['The Lung', 'The Wagon', 'Green Mind', 'Thumb', 'Blowing It / I Live for That Look', 'Severed Lips', 'No Bones', 'Water']


def titles3325(p, titles, rec_titles=None, off=(), act=None):
    """[3.325.0] A release of two media (5 + 3 tracks) without a link to import from (Dinosaur Jr. "Bouncing Off the Walls", in our own words): its track
    titles, its recordings' titles (rec_titles, else the same); MusicBrainz has the place Citi Club in Boston, none named Maxwell’s. act(pg) after the start."""
    keep = (list(H.REC), list(H.TITLES), H.MEDIA, H.ws_release, H.MAIN, H.MB_SEARCH.get('place'), H.MB_SEARCH.get('area'))
    H.REC[:] = [H.uid('bbbbbbbb', i) for i in range(1, len(titles) + 1)]
    H.TITLES[:] = titles
    H.MEDIA = [5, 3]
    H.MB_SEARCH['place'] = [{'id': H.uid('c1c1c1c1', 3325), 'name': 'Citi Club', 'area': {'name': 'Boston'}}]
    H.MB_SEARCH['area'] = [{'id': H.uid('a2a2a2a2', 3325), 'name': 'Hoboken', 'type': 'City'}, {'id': H.uid('a2a2a2a2', 3326), 'name': 'Boston', 'type': 'City'}]
    ws0 = keep[3]

    def ws(full=False):
        d = ws0(full)
        d['relations'] = []  # (no Discogs, no Bandcamp: nothing to import from)
        for m in d.get('media', []):
            for t in m.get('tracks', []):
                k = H.REC.index(t['recording']['id']) if t.get('recording', {}).get('id') in H.REC else -1
                if rec_titles and k >= 0:
                    t['recording']['title'] = rec_titles[k]
        return d
    H.ws_release = ws
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    H.RULES_OFF = list(off)
    try:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        pg.click('#dci-open')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /MusicBrainz loaded/.test(li.textContent))", 60)
        H.settle(pg, 1500)
        out = act(pg)
        out['errs'] = errs
        b.close()
        return out
    finally:
        H.REC[:] = keep[0]
        H.TITLES[:] = keep[1]
        H.MEDIA, H.ws_release, H.MAIN = keep[2], keep[3], keep[4]
        for k, v in (('place', keep[5]), ('area', keep[6])):
            if v is None:
                H.MB_SEARCH.pop(k, None)
            else:
                H.MB_SEARCH[k] = v
        H.RULES_OFF = []


def titles3325_act(pg):
    """The start message and the menu; "Only the titles of this release" clicked (if offered): the text read, its rows, dates, live tracks, the log."""
    out = {'msg': pg.evaluate("[...document.querySelectorAll('.dci-msg')].map(m => [m.textContent.replace(/\\s+/g, ' ').trim(), [...m.querySelectorAll('button[data-act]')].map(b => b.dataset.act)])"),
           'menu': pg.evaluate("[...document.querySelectorAll('#dci-srcmenu [data-act]')].map(b => b.dataset.act)")}
    btn = pg.locator('.dci-msg [data-act=titles-load]')
    if not btn.count():
        return out
    btn.first.click()
    try:
        H.answer_media(pg)
    except Exception:
        pass
    H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 1", 60)
    H.settle(pg, 4000)
    out.update({
        'text': pg.evaluate("(window.__S.textInput || {}).text || ''"),
        'note': pg.evaluate("(window.__S.release || {}).noteSource || ''"),
        'rows': pg.evaluate("window.__S.rows.filter(r => r.level !== 'skip').map(r => [(window.__S.artists.get(r.artistKey) || {}).name, (r.types || []).join('/'), [...r.tracks].sort((a, b) => a - b).map(i => i + 1).join(',')]).sort()"),
        'hits': pg.evaluate("Object.fromEntries([...window.__S.artists.values()].map(a => [a.name, (a.nameHits || []).map(h => h.mbid)]))"),
        'unrec': pg.evaluate("(window.__S.release || {}).unrecognized || []"),
        'cells': pg.evaluate("((window.__S.dm || {}).cells || []).map(c => [((window.__S.datePool.find(d => d.id === c.date) || {}).begin || {}), (c.tgs || []).map(id => [...(((window.__S.trackPool || []).find(g => g.id === id) || {}).tracks || [])].map(i => i + 1).sort((a, b) => a - b).join(','))]).map(([d, t]) => [[d.year, d.month, d.day].join('-'), t.join(' ')]).sort()"),
        'live': pg.evaluate("[...((window.__S.liveAuto || {}).tracks || new Map()).entries()].map(([i, w]) => (i + 1) + ':' + w)"),
        'log': pg.evaluate("[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9)).filter(t => /S912|S913/.test(t))"),
    })
    # the live comments proposed (⚙ Settings → Staging), as the seed script writes them
    H.open_settings(pg, 'staging')
    pg.locator('[data-el=settings] [data-set=live-comments]').check()
    # (the place and the city linked as offered: a comment needs MusicBrainz's entries)
    for mb in (H.uid('c1c1c1c1', 3325), H.uid('a2a2a2a2', 3325)):
        m = pg.locator(f'[data-act=name-use][data-mbid="{mb}"]')
        if m.count():
            m.first.evaluate('x => x.click()')
            H.settle(pg, 1500)
    try:
        H.wait_ok(pg, "!!document.querySelector('[data-el=livecom] [data-f=livecom-text]')", 15)
    except Exception:
        pass
    out['comments'] = pg.evaluate("[...document.querySelectorAll('[data-el=livecom] [data-f=livecom-text]')].map(x => x.value)")
    return out


def case_titlesource3325():
    """Credits Importer 3.325.0 (collected items F-TITLESOURCE, F-TITLEVENUE; rules S912, S913; S021, S663; Dinosaur Jr. "Bouncing Off the Walls: The Green Mind
    Tour 1991" – no link to import from): the titles say where and when the recordings were made – "The Lung (live, Maxwell’s, Hoboken, NJ, 17 January 1991)" on
    tracks 1-1 to 1-5, "(live, Citi Club, Boston, 18 May 1991)" on 2-1 to 2-3.
    A) The start says there is no link – with the button "Only the titles of this release (MusicBrainz)"; "Source ▾" has it too. Clicked: the text "Recorded live in
       Hoboken, NJ, on 1991-01-17 (tracks 1-1 to 1-5)" / "Recorded live at Citi Club, Boston, on 1991-05-18 (tracks 2-1 to 2-3)" – MusicBrainz has no place
       Maxwell’s in Hoboken (said in the log, S913): Hoboken recorded in on 1–5; Citi Club recorded at on 6–8, MusicBrainz's place offered; the dates on their
       tracks (Performance: 1991-01-17 on 1–5, 1991-05-18 on 6–8); every track live by its title (S021); nothing not recognized; the edit note names "the track
       titles of this release in MusicBrainz"; with live comments proposed and the entries linked: "live, 1991‐01‐17 …" (the area's names from MusicBrainz),
       "live, 1991‐05‐18: Citi Club …" (track 1-1 keeps the link MusicBrainz has to its work – not live). Until 3.324.0 nothing but "Enter a URL above or paste
       a text".
    B) Only the recordings' titles say it ("The Lung - Live, Maxwell's, …"), the tracks' are plain: the same.
    C) Neighbours: plain titles ("I Live for That Look" among them), "(live acoustic)": no button, no menu item.
    D) S913 off: Maxwell’s recorded at (a place). E) S912 off: no button (as until 3.324.0)."""
    TA = [t + (TS3325_A if i < 5 else TS3325_B) for i, t in enumerate(TS3325_SONGS)]
    TR = [t + (" - Live, Maxwell's, Hoboken, NJ, 17 January 1991" if i < 5 else ' - Live, Citi Club, Boston, 18 May 1991') for i, t in enumerate(TS3325_SONGS)]
    results = []
    with sync_playwright() as p:
        a = titles3325(p, TA, act=titles3325_act)
        b = titles3325(p, TS3325_SONGS, rec_titles=TR, act=titles3325_act)
        c = titles3325(p, TS3325_SONGS, act=titles3325_act)
        c2 = titles3325(p, [t + ' (live acoustic)' for t in TS3325_SONGS], act=titles3325_act)
        d = titles3325(p, TA, act=titles3325_act, off=['S913'])
        e = titles3325(p, TA, act=titles3325_act, off=['S912'])
    TEXT = ('Recorded live in Hoboken, NJ, on 1991-01-17 (tracks 1-1 to 1-5)\n'
            'Recorded live at Citi Club, Boston, on 1991-05-18 (tracks 2-1 to 2-3)')
    for k, v in a.items():
        print('A)', k, v)
    results.append(any('titles-load' in m[1] and m[0].startswith('This release is not linked') for m in a['msg']) and 'titles-load' in a['menu'])
    results.append(a.get('text') == TEXT and a.get('rows') == [['Citi Club', 'recorded at', '6,7,8'], ['Hoboken', 'recorded in', '1,2,3,4,5']]
                   and H.uid('c1c1c1c1', 3325) in a['hits'].get('Citi Club', []) and a.get('cells') == [['1991-1-17', '1,2,3,4,5'], ['1991-5-18', '6,7,8']]
                   and sorted(a.get('live', [])) == sorted(f'{i}:title' for i in range(1, 9)) and not a.get('unrec')
                   and a.get('note') == 'the track titles of this release in MusicBrainz'
                   and any('Maxwell’s: no place of MusicBrainz in Hoboken, NJ' in t for t in a.get('log', [])) and not a['errs'])
    results.append(len(a.get('comments', [])) == 2 and a['comments'][0].startswith('live, 1991‐01‐17') and a['comments'][1].startswith('live, 1991‐05‐18: Citi Club'))
    print('B)', b.get('text'), b.get('rows'))
    results.append(b.get('text') == TEXT)
    results.append(b.get('rows') == a.get('rows') and b.get('cells') == a.get('cells') and not b['errs'])
    print('C)', c['msg'], c['menu'], '|', c2['msg'], c2['menu'])
    results.append(not any('titles-load' in m[1] for m in c['msg'] + c2['msg']) and 'titles-load' not in c['menu'] + c2['menu'])
    print('D) aus:', d.get('text'), d.get('rows'))
    results.append((d.get('text') or '').startswith('Recorded live at Maxwell’s, Hoboken, NJ, on 1991-01-17 (tracks 1-1 to 1-5)')
                   and ['Maxwell’s', 'recorded at', '1,2,3,4,5'] in (d.get('rows') or []))
    print('E) aus:', e['msg'], e['menu'])
    results.append(not any('titles-load' in m[1] for m in e['msg']) and 'titles-load' not in e['menu'] and 'text' not in e)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)



def case_titlelang3325():
    """Credits Importer 3.325.0 (collected item F-TITLESOURCE, rule S912): titles in the languages of the word lists, read in Node (titleFacts).
    A) "(en vivo, Teatro Caupolicán, Santiago, 12 de mayo de 2001)", "(dal vivo, Bloom, Mezzago, 13 settembre 1991)", "(ao vivo no Circo Voador, Rio de Janeiro,
       1998)" (the city "Rio de Janeiro", not the month), "[live, Studio X, Berlin, 2001-03-01]", "- Live, Maxwell's, …", "(live in Berlin, Germany, 1991)" (a city
       only), "(en directo)", "(Live Version)" (live only).
    B) Neighbours: "I Live for That Look", "Song - live forever", "(live acoustic)", "(en vivo y en directo con amigos)" – nothing.
    C) S912 off: nothing."""
    import json as _json
    import subprocess
    node = r"""
const off = process.argv[3];
global.localStorage = { getItem: (k) => (k === 'dci-rules-off' && off ? JSON.stringify([off]) : null), setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
console.log(JSON.stringify(JSON.parse(process.argv[2]).map((t) => m.titleFacts(t))));
"""
    A = ['Song (en vivo, Teatro Caupolicán, Santiago, 12 de mayo de 2001)', 'Song (dal vivo, Bloom, Mezzago, 13 settembre 1991)',
         'Song (ao vivo no Circo Voador, Rio de Janeiro, 1998)', 'Song [live, Studio X, Berlin, 2001-03-01]', "Thumb - Live, Maxwell's, Hoboken, NJ, 17 January 1991",
         'Song (live in Berlin, Germany, 1991)', 'Song (en directo)', 'Song (Live Version)']
    B = ['I Live for That Look', 'Song - live forever', 'Song (live acoustic)', 'Song (en vivo y en directo con amigos)']

    def run(titles, off=''):
        out = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), _json.dumps(titles), off], capture_output=True, text=True)
        return _json.loads(out.stdout) if out.returncode == 0 else out.stderr[-300:]
    a, b, c = run(A), run(B), run(A, 'S912')
    f = lambda x: [x['venue'], x['city'], x['date']] if isinstance(x, dict) else x  # noqa: E731
    print('A)', [f(x) for x in a] if isinstance(a, list) else a)
    print('B)', b, '| C) aus:', c)
    results = [isinstance(a, list) and [f(x) for x in a] == [['Teatro Caupolicán', 'Santiago', '2001-05-12'], ['Bloom', 'Mezzago', '1991-09-13'], ['Circo Voador', 'Rio de Janeiro', '1998'],
                                                            ['Studio X', 'Berlin', '2001-03-01'], ["Maxwell's", 'Hoboken, NJ', '1991-01-17'], ['', 'Berlin, Germany', '1991'],
                                                            ['', '', ''], ['', '', '']],
               b == [None, None, None, None], c == [None] * len(A)]
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_wikiprose3334():
    """Credits Importer 3.334.0 (collected item F-WIKIPROSE; rule S936; T068): Wikipedia's section of the players read beside the infobox.
    A) In the background (the release group's Wikidata item): the English article's infobox and its "Personnel" – Jane Roe (drums), Max Mold (bass
       guitar) new entries, below "=== Production ===" Bob Producer the producer; "Reception" after it not read; the log says it ("Personnel" (en), 4
       lines).
    B) The reader inside the page, an article each without an infobox, a heading each: "Besetzung", "Musiciens", "Personal", "Formazione",
       "Bezetting", "Medverkande", "Skład", "パーソネル", "Credits and personnel" – Jane Roe read from each.
    C) ⚙ Settings → Sources, "Wikipedia: also read the section “Personnel”" off (on at first; apart from "Wikipedia in the background"): the
       infobox only – an article without one an error, as until 3.333.0.
    D) S936 off: no setting, the infobox only."""
    H.MB_EXTRA[H.RG] = [{'target-type': 'url', 'type': 'wikidata', 'url': {'resource': 'https://www.wikidata.org/wiki/Q930'}}]
    EN = """{{Infobox album
| name = Testalbum
| recorded = March 2001
| producer = [[Bob Producer]]
}}
Testalbum is the second record of the band.

== Personnel ==
* [[Jane Roe]] – drums
* Max Mold – bass guitar
=== Production ===
* [[Bob Producer]] – producer

== Reception ==
* Ann Critic – praise in a magazine
"""
    heads = {'de': ('Besetzung', 'Schlagzeug'), 'fr': ('Musiciens', 'batterie'), 'es': ('Personal', 'batería'), 'it': ('Formazione', 'batteria'),
             'nl': ('Bezetting', 'drums'), 'sv': ('Medverkande', 'trummor'), 'pl': ('Skład', 'perkusja'), 'ja': ('パーソネル', 'drums'), 'en': ('Credits and personnel', 'drums')}
    H.WIKI_PAGES[('en', 'Testalbum (album)')] = {'text': EN, 'qid': 'Q930'}
    H.WD_ITEMS['Q930'] = {'claims': {}, 'sitelinks': {'enwiki': 'Testalbum (album)'}}
    for lang, (h, word) in heads.items():
        H.WIKI_PAGES[(lang, f'Proseprobe {lang}')] = {'text': f"Ein Album.\n\n== {h} ==\n* [[Jane Roe]] – {word}\n\n== Notes ==\n* Max Mold – {word}\n", 'qid': ''}
    main0 = H.MAIN
    H.MAIN = H.MAIN.replace('  function sourceContext() {', '  window.__dci = { get SOURCES() { return SOURCES; }, ctx: () => sourceContext() };\n  function sourceContext() {', 1)
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    READ = """async (id) => { try { const r = await window.__dci.SOURCES.wikipedia.release(id, window.__dci.ctx());
      return { c: r.credits.map(c => [c.who.name, c.role]), prose: r.wikiProse || null }; } catch (e) { return { error: String(e.message || e) }; } }"""
    ITEMS = "(window.__S.supp ? window.__S.supp.items : []).filter(it => it.kind !== 'unrec').map(it => [it.kind, it.name || (window.__S.artists.get(it.artistKey) || {}).name || '', it.line || ''])"

    def run(p, off=()):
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
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Added source: Wikipedia/.test(li.textContent))", 90)
        H.wait_for(pg, "!document.querySelector('[data-el=busy]').textContent", 30)
        H.settle(pg, 1000)
        out = {'items': pg.evaluate(ITEMS), 'log': pg.evaluate("[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9)).filter(t => /\\(S936\\)/.test(t))")}
        out['langs'] = {lang: pg.evaluate(READ, f'{lang}:Proseprobe {lang}') for lang in heads}
        H.open_settings(pg, 'sources')
        out['box'] = pg.evaluate("(() => { const x = document.querySelector('[data-f=wiki-prose]'); return x ? x.checked : null; })()")
        if out['box'] is not None:
            pg.click('[data-f=wiki-prose]')
            H.settle(pg, 300)
            out['stored'] = pg.evaluate("localStorage.getItem('dci-wiki-prose')")
            out['bg'] = pg.evaluate("localStorage.getItem('dci-wiki-bg')")
        out['offEn'] = pg.evaluate(READ, 'en:Testalbum (album)')
        out['offDe'] = pg.evaluate(READ, 'de:Proseprobe de')
        out['errs'] = errs
        b.close()
        return out
    results = []
    try:
        with sync_playwright() as p:
            a = run(p)
            names = {x[1] for x in a['items']}
            print('A)', a['items'], a['log'])
            results.append({'Jane Roe', 'Max Mold'} <= names and 'Ann Critic' not in names and any('Wikipedia (en): the section “Personnel” read too – 4 lines' in x for x in a['log']))
            print('B)', a['langs'])
            results.append(all(['Jane Roe'] == [c[0] for c in r.get('c', [])] and (r.get('prose') or {}).get('n') == 1 for r in a['langs'].values()))
            print('C)', a['box'], a.get('stored'), a.get('bg'), a['offEn'], a['offDe'])
            results.append(a['box'] is True and a.get('stored') == 'false' and a.get('bg') is None and [c[0] for c in a['offEn'].get('c', [])] == ['Bob Producer']
                           and 'error' in a['offDe'])
            d = run(p, off=['S936'])
            print('D)', d['box'], d['items'], d['langs'].get('de'))
            results.append(d['box'] is None and 'Jane Roe' not in {x[1] for x in d['items']} and 'error' in d['langs'].get('de', {}))
            print('Fehler:', a['errs'], d['errs'])
            results.append(not a['errs'] and not d['errs'])
    finally:
        H.MAIN = main0
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_srclayers3346():
    """Credits Importer 3.346.0 (collected item F-SRCLAYERS, decided 2026-12-18; rule S973; S962, S960, S148, S575, S604) – what each added source
    changed, kept apart. Discogs imported (with "J. Olski – Artwork", not in MusicBrainz); Bandcamp added and all of its table taken: Guitar Guy's
    guitar made more precise (twelve-string guitar), Keys Guy's synth on more tracks (Discogs: track 2, Bandcamp: 1 and 3 – the tracks of both,
    S575), the full name of J. Olski (James Olski), Bass Man's bass confirmed and his fretless bass on track 2 new.
    A) Guitar Guy: Bandcamp switched off at the entry – the guitar again (the row says "As before Bandcamp: its switch is off at the entry", the
       log counts it); on again: the twelve-string guitar.
    B) Keys Guy: Bandcamp off – track 2 only; on – 1, 2, 3. Discogs off (the source imported) – what Bandcamp says: 1 and 3; on again – 1, 2, 3.
    C) Keys Guy, the tracks changed by hand (track 1 only), then Bandcamp off: they stay (a change of yours wins).
    D) Bass Man: Bandcamp off – the bass stays with Bandcamp's logo greyed at its row, the fretless bass (only Bandcamp gives it) on Skip, its logo
       greyed too; the lines of the edit note leave out what Bandcamp gave him.
    E) The entry of the full name: Bandcamp off – "J. Olski" again; on – "James Olski".
    F) "↶ Import" at Keys Guy (its switches on): the rows as they came with Bandcamp's tracks on them again (1, 2, 3) – since 3.347.0 (S975) Bandcamp,
       added after the import, switched off by it: track 2.
    H) What is remembered for the release ("Remember changes") has the layers of Keys Guy's synth row.
    G) S973 off: Bandcamp off at Guitar Guy holds nothing back – the twelve-string guitar stays (as until 3.345.0)."""
    H.attr(9131, 'twelve-string guitar', 14, 229)
    H.attr(9132, 'fretless bass', 14, 70)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    ALBUM = 'https://testband.bandcamp.com/album/testalbum'
    BAND = 'https://testband.bandcamp.com/'
    H.ARTISTS[3040] = (H.uid('dddddddd', 40), 'Test Band')
    H.BC_ARTISTS[BAND] = H.ARTISTS[3040]
    H.RELEASE_AC[:] = [(H.ARTISTS[3040][0], 'Test Band', 'Test Band', '')]
    H.MB_SEARCH['artist'] = [{'id': H.uid('dddddddd', 43), 'name': 'James Olski', 'disambiguation': 'painter', 'score': 100}]
    dg = H.discogs_release()
    dg['extraartists'].append({'name': 'J. Olski', 'anv': '', 'role': 'Artwork', 'tracks': '', 'id': 3098, 'join': ''})
    dg_api0 = H.DG_API.get(f'/releases/{H.DISCOGS_ID}')
    H.DG_API[f'/releases/{H.DISCOGS_ID}'] = dg
    CREDITS = 'Bass Man – bass\nTwelve-String Guitar: Guitar Guy\nKeys Guy – synth (tracks 1, 3)\nArtwork: James Olski\nFretless Bass: Bass Man (track 2)'
    H.BC_PAGES[ALBUM] = H.bc_page({'artist': 'Test Band', 'current': {'title': 'Testalbum', 'credits': CREDITS, 'about': ''},
                                   'trackinfo': [{'track_num': i + 1, 'title': t} for i, t in enumerate(H.TITLES)]})
    orig_ws = H.ws_release

    def ws():
        d = orig_ws()
        d['relations'].append({'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}})
        return d

    SEC = "(name) => [...document.querySelectorAll('section.dci-group')].find(s => ((s.querySelector('.dci-gname strong') || {}).textContent || '').trim() === name)"
    ROWS = """(name) => { const S = window.__S; return S.rows.filter(r => (S.artists.get(r.artistKey) || {}).name === name).map(r => [r.level, r.primaryText || (r.types || []).join('+'),
      [...(r.tracks || [])].sort().join('.')].join('|')).sort(); }"""
    TOGGLE = ("([name, k]) => { const s = (" + SEC + ")(name); const b = s && s.querySelector('[data-act=esrc-toggle][data-src=' + k + '], [data-el=origins] [data-sw=entry][data-src=' + k + ']'); if (!b) return false;"
              " if (b.dataset.act === 'esrc-toggle') b.click(); else b.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, ctrlKey: true })); return true; }")  # (3.347.0, S975: Ctrl/⌘ + click)
    NOTES = "(name) => { const s = (" + SEC + ")(name); return s ? [...s.querySelectorAll('[data-el=lyoff]')].map(x => x.textContent.trim()) : []; }"
    GREY = "(name) => { const s = (" + SEC + ")(name); return s ? [...s.querySelectorAll('[data-el=row-origins] .dci-sb-off')].map(x => x.dataset.src + ':' + x.getAttribute('title')) : []; }"

    def run(p, off=()):
        main0 = H.MAIN
        if 'window.__S = {' not in H.MAIN:
            H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
        H.MAIN = H.MAIN.replace('  function suppNoteLines(ns = null) {', '  window.__dciNote = () => suppNoteLines().join("\\n");\n  function suppNoteLines(ns = null) {', 1)
        H.MAIN = H.MAIN.replace('  function rememberSnapshot() {', '  window.__dciRem = () => rememberSnapshot();\n  function rememberSnapshot() {', 1)
        H.RULES_OFF = list(off)
        out = {}
        try:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            pg, errs = H.open_mb_edit(H.new_context(b), companion=False, gm_xhr=True)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            H.open_supp(pg)
            pg.click('[data-act=supp-load]')
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Added source: Bandcamp/.test(li.textContent))", 60)
            H.wait_for(pg, "!document.querySelector('[data-el=busy]').textContent", 30)
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            pg.click('[data-act=supp-apply]')
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Used from Bandcamp/.test(li.textContent))", 30)
            H.wait_still(pg, "document.body.innerHTML", 15, 500)
            gg = lambda: pg.evaluate(ROWS, 'Guitar Guy')  # noqa: E731
            kg = lambda: pg.evaluate(ROWS, 'Keys Guy')  # noqa: E731
            out['g0'], out['k0'] = gg(), kg()
            # A) Guitar Guy
            out['ga'] = pg.evaluate(TOGGLE, ['Guitar Guy', 'bc'])
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            out['g1'], out['gn1'] = gg(), pg.evaluate(NOTES, 'Guitar Guy')
            out['glog'] = pg.evaluate("[...document.querySelectorAll('#dci-log li')].map(li => li.textContent).filter(t => /values as before/.test(t)).map(t => t.replace(/^\\S+\\s+/, ''))")
            if off:
                out['errs'] = errs
                b.close()
                return out
            pg.evaluate(TOGGLE, ['Guitar Guy', 'bc'])
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            out['g2'], out['gn2'] = gg(), pg.evaluate(NOTES, 'Guitar Guy')
            # B) Keys Guy: Bandcamp off and on, Discogs off and on
            for k, key in (('bc', 'k1'), ('bc', 'k2'), ('dg', 'k3'), ('dg', 'k4')):
                pg.evaluate(TOGGLE, ['Keys Guy', k])
                H.wait_still(pg, "document.body.innerHTML", 10, 300)
                out[key] = kg()
            # C) changed by hand, then Bandcamp off
            pg.evaluate("""(() => { const S = window.__S; const r = S.rows.find(x => (S.artists.get(x.artistKey) || {}).name === 'Keys Guy');
              r.tracks = new Set([0]); r.suggested = new Set([0]); })()""")
            pg.evaluate(TOGGLE, ['Keys Guy', 'bc'])
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            out['k5'] = kg()
            pg.evaluate(TOGGLE, ['Keys Guy', 'bc'])
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            # D) Bass Man
            out['b0'] = pg.evaluate(ROWS, 'Bass Man')
            out['note0'] = pg.evaluate("window.__dciNote()")
            out['ba'] = pg.evaluate(TOGGLE, ['Bass Man', 'bc'])
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            out['b1'], out['bgrey'] = pg.evaluate(ROWS, 'Bass Man'), pg.evaluate(GREY, 'Bass Man')
            out['note1'] = pg.evaluate("window.__dciNote()")
            pg.evaluate(TOGGLE, ['Bass Man', 'bc'])
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            # E) the full name
            NAME = "(() => { const S = window.__S; return [...S.artists.values()].filter(a => /Olski/.test(a.name || '') && S.rows.some(r => r.artistKey === a.key)).map(a => a.name); })()"
            out['e0'] = pg.evaluate(NAME)
            out['ea'] = pg.evaluate(TOGGLE, ['James Olski', 'bc'])
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            out['e1'] = pg.evaluate(NAME)
            pg.evaluate(TOGGLE, ['J. Olski', 'bc'])
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            out['e2'] = pg.evaluate(NAME)
            # F) ↶ Import at Keys Guy
            pg.evaluate(f"(() => {{ const b = ({SEC})('Keys Guy').querySelector('[data-act=entry-reset]'); if (b) b.click(); }})()")
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            out['k6'] = kg()
            out['rem'] = pg.evaluate("""(() => { const S = window.__S; const r = S.rows.find(x => (S.artists.get(x.artistKey) || {}).name === 'Keys Guy' && /synth/.test(x.primaryText || ''));
              const x = (window.__dciRem().rows || []).find(y => y.i === r.id); return !!(x && x.d && x.d.layers && /"tracks"/.test(x.d.layers)); })()""")
            out['errs'] = errs
            b.close()
            return out
        finally:
            H.RULES_OFF = []
            H.MAIN = main0
    results = []
    H.ws_release = ws
    try:
        with sync_playwright() as p:
            on = run(p)
            off = run(p, ('S973',))
    finally:
        H.ws_release = orig_ws
        H.MB_SEARCH.clear()
        if dg_api0 is None:
            H.DG_API.pop(f'/releases/{H.DISCOGS_ID}', None)
        else:
            H.DG_API[f'/releases/{H.DISCOGS_ID}'] = dg_api0
    for k, v in on.items():
        print(k, v)
    print('off', off)
    results.append(on['ga'] and any('|twelve-string guitar|' in x for x in on['g0']) and any('|guitar|' in x for x in on['g1'])
                   and not any('twelve' in x for x in on['g1']) and on['gn1'] == ['As before Bandcamp: its switch is off at the entry']
                   and any(t.startswith('Guitar Guy: Bandcamp switched off at the entry – values as before it: 1') for t in on['glog']))
    results.append(on['g2'] == on['g0'] and on['gn2'] == [])
    synth = lambda rows: [x.split('|')[2] for x in rows if 'synth' in x]  # noqa: E731
    results.append(synth(on['k0']) == ['0.1.2'] and synth(on['k1']) == ['1'] and synth(on['k2']) == ['0.1.2'] and synth(on['k3']) == ['0.2'] and synth(on['k4']) == ['0.1.2'])
    results.append(synth(on['k5']) == ['0'])
    results.append(on['ba'] and any(x.startswith('recording|bass|') for x in on['b1']) and any(x.startswith('skip|fretless bass|') for x in on['b1'])
                   and len(on['bgrey']) == 2 and all(x.startswith('bc:Bandcamp: switched off at the entry') for x in on['bgrey']) and 'Bass Man' in on['note0'] and 'Bass Man' not in on['note1'])
    results.append(on['e0'] == ['James Olski'] and on['ea'] and on['e1'] == ['J. Olski'] and on['e2'] == ['James Olski'])
    results.append(synth(on['k6']) == ['1'])  # ([F-SRCTOGGLE] 3.347.0, S975) Bandcamp switched off by "↶ Import"
    results.append(on['rem'] is True)
    results.append(not on['errs'])
    results.append(off['ga'] and any('twelve' in x for x in off['g1']) and off['gn1'] == [] and not off['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_srctoggle3347():
    """Credits Importer 3.347.0 (collected items F-RESETWHEN, F-SRCTOGGLE, decided 2026-12-18; rules S974, S975; S960, S962, S973) – the release
    of srclayers3346: Discogs imported, Bandcamp added and its table taken.
    A) Right after the import no entry has "↶ Import"; a click that only opens something leaves it so; Keys Guy's synth set on Skip by a click:
       "↶ Import" there (not at the others). "↶ Import": gone; "↷ Restore": back.
    B) Bandcamp taken: "↶ Import" at Guitar Guy (the added source changed him). The logos in his head are links again (no buttons of their own);
       Ctrl/⌘ + click on Bandcamp's: off at the entry (greyed, aria-pressed false) – the guitar again; once more: the twelve-string guitar.
    C) Keys Guy, Ctrl/⌘ + click on Bandcamp's logo at the synth row: track 2 only, the row says "As before Bandcamp: switched off at this row", the
       logo in the head stays on; Ctrl/⌘ + Enter on the logo of the row: tracks 1 – 3 again, the focus on it still.
    D) Bass Man's bass (Discogs, confirmed by Bandcamp): Discogs off at the row – it stays (Bandcamp gives it), Discogs's logo greyed; Bandcamp off
       at the same row then: refused (one source stays on).
    E) "↶ Import" at Guitar Guy: Bandcamp – added after the import – switched off at the entry (greyed), the guitar; Ctrl/⌘ + click on its logo: the
       twelve-string guitar again. "↶ Import" at Bass Man: the switches of his rows gone, his fretless bass (only Bandcamp) on Skip.
    F) S974 and S975 off: "↶ Import" at every entry right after the import; the logos of a head with two sources are switches of their own (S962)."""
    H.attr(9131, 'twelve-string guitar', 14, 229)
    H.attr(9132, 'fretless bass', 14, 70)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    ALBUM = 'https://testband.bandcamp.com/album/testalbum'
    BAND = 'https://testband.bandcamp.com/'
    H.ARTISTS[3040] = (H.uid('dddddddd', 40), 'Test Band')
    H.BC_ARTISTS[BAND] = H.ARTISTS[3040]
    H.RELEASE_AC[:] = [(H.ARTISTS[3040][0], 'Test Band', 'Test Band', '')]
    H.MB_SEARCH['artist'] = [{'id': H.uid('dddddddd', 43), 'name': 'James Olski', 'disambiguation': 'painter', 'score': 100}]
    dg = H.discogs_release()
    dg['extraartists'].append({'name': 'J. Olski', 'anv': '', 'role': 'Artwork', 'tracks': '', 'id': 3098, 'join': ''})
    dg_api0 = H.DG_API.get(f'/releases/{H.DISCOGS_ID}')
    H.DG_API[f'/releases/{H.DISCOGS_ID}'] = dg
    CREDITS = 'Bass Man – bass\nTwelve-String Guitar: Guitar Guy\nKeys Guy – synth (tracks 1, 3)\nArtwork: James Olski\nFretless Bass: Bass Man (track 2)'
    H.BC_PAGES[ALBUM] = H.bc_page({'artist': 'Test Band', 'current': {'title': 'Testalbum', 'credits': CREDITS, 'about': ''},
                                   'trackinfo': [{'track_num': i + 1, 'title': t} for i, t in enumerate(H.TITLES)]})
    orig_ws = H.ws_release

    def ws():
        d = orig_ws()
        d['relations'].append({'target-type': 'url', 'type': 'purchase for download', 'url': {'resource': ALBUM}})
        return d

    SEC = "(name) => [...document.querySelectorAll('section.dci-group')].find(s => ((s.querySelector('.dci-gname strong') || {}).textContent || '').trim() === name)"
    ROWS = """(name) => { const S = window.__S; return S.rows.filter(r => (S.artists.get(r.artistKey) || {}).name === name).map(r => [r.level, r.primaryText || (r.types || []).join('+'),
      [...(r.tracks || [])].sort().join('.')].join('|')).sort(); }"""
    RESETS = "(() => [...document.querySelectorAll('section.dci-group')].filter(s => s.querySelector('[data-act=entry-reset]')).map(s => s.querySelector('.dci-gname strong').textContent.trim()).sort())()"
    CTRL = ("([name, sel]) => { const s = (" + SEC + ")(name); const b = s && s.querySelector(sel); if (!b) return false;"
            " b.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, ctrlKey: true })); return true; }")
    HEAD = ("(name) => { const s = (" + SEC + ")(name); return s ? [...s.querySelectorAll('[data-el=origins] .dci-sb')].map(b => [b.tagName.toLowerCase(), b.dataset.src, b.dataset.act || '',"
            " b.dataset.sw || '', b.getAttribute('aria-pressed') || '', b.classList.contains('dci-sb-off')].join(':')) : []; }")
    ROWLOGO = ("([name, what, k]) => { const s = (" + SEC + ")(name); const tr = s && [...s.querySelectorAll('tr.dci-row')].find(t => t.textContent.includes(what));"
               " const b = tr && tr.querySelector('[data-el=row-origins] .dci-sb[data-src=' + k + ']'); return b ? [b.dataset.sw || '', b.classList.contains('dci-sb-off'), b.getAttribute('title')] : null; }")
    ROWCTRL = ("([name, what, k]) => { const s = (" + SEC + ")(name); const tr = s && [...s.querySelectorAll('tr.dci-row')].find(t => t.textContent.includes(what));"
               " const b = tr && tr.querySelector('[data-el=row-origins] .dci-sb[data-src=' + k + ']'); if (!b) return false;"
               " b.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, ctrlKey: true })); return true; }")
    NOTES = "(name) => { const s = (" + SEC + ")(name); return s ? [...s.querySelectorAll('[data-el=lyoff], [data-el=esrcoff]')].map(x => x.textContent.trim()) : []; }"

    def still(pg):
        H.wait_still(pg, "document.body.innerHTML", 10, 300)

    def run(p, off=()):
        main0 = H.MAIN
        if 'window.__S = {' not in H.MAIN:
            H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
        H.RULES_OFF = list(off)
        out = {}
        try:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            pg, errs = H.open_mb_edit(H.new_context(b), companion=False, gm_xhr=True)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            out['a0'] = pg.evaluate(RESETS)
            if off:
                H.open_supp(pg)
                pg.click('[data-act=supp-load]')
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Added source: Bandcamp/.test(li.textContent))", 60)
                H.wait_for(pg, "!document.querySelector('[data-el=busy]').textContent", 30)
                still(pg)
                pg.click('[data-act=supp-apply]')
                H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Used from Bandcamp/.test(li.textContent))", 30)
                still(pg)
                out['fhead'] = pg.evaluate(HEAD, 'Guitar Guy')
                out['errs'] = errs
                b.close()
                return out
            # A) a click that only opens, then a level set
            pg.evaluate(f"(() => {{ const b = ({SEC})('Keys Guy').querySelector('[data-act=row-open], [data-act=infotip]'); if (b) b.click(); }})()")
            still(pg)
            out['a1'] = pg.evaluate(RESETS)
            out['alv'] = pg.evaluate(f"(() => {{ const b = ({SEC})('Keys Guy').querySelector('tr.dci-row [data-act=level][data-level=skip]'); if (b) b.click(); return !!b; }})()")
            still(pg)
            out['a2'] = pg.evaluate(RESETS)
            pg.evaluate(f"({SEC})('Keys Guy').querySelector('[data-act=entry-reset]').click()")
            still(pg)
            out['a3'] = pg.evaluate(RESETS)
            pg.evaluate("[...document.querySelectorAll('#dci-overlay [data-act=drop-undo]')].pop().click()")
            still(pg)
            out['a4'] = pg.evaluate(RESETS)
            pg.evaluate(f"({SEC})('Keys Guy').querySelector('[data-act=entry-reset]').click()")
            still(pg)
            # B) Bandcamp added and taken
            H.open_supp(pg)
            pg.click('[data-act=supp-load]')
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Added source: Bandcamp/.test(li.textContent))", 60)
            H.wait_for(pg, "!document.querySelector('[data-el=busy]').textContent", 30)
            still(pg)
            pg.click('[data-act=supp-apply]')
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Used from Bandcamp/.test(li.textContent))", 30)
            H.wait_still(pg, "document.body.innerHTML", 15, 500)
            out['b0'] = pg.evaluate(RESETS)
            out['bh0'] = pg.evaluate(HEAD, 'Guitar Guy')
            out['bc1'] = pg.evaluate(CTRL, ['Guitar Guy', '[data-el=origins] .dci-sb[data-src=bc]'])
            still(pg)
            out['bh1'], out['bg1'] = pg.evaluate(HEAD, 'Guitar Guy'), pg.evaluate(ROWS, 'Guitar Guy')
            pg.evaluate(CTRL, ['Guitar Guy', '[data-el=origins] .dci-sb[data-src=bc]'])
            still(pg)
            out['bg2'] = pg.evaluate(ROWS, 'Guitar Guy')
            # C) a row of Keys Guy
            out['c0'] = pg.evaluate(ROWLOGO, ['Keys Guy', 'synth', 'bc'])
            out['cc'] = pg.evaluate(ROWCTRL, ['Keys Guy', 'synth', 'bc'])
            still(pg)
            out['c1'], out['cn1'] = pg.evaluate(ROWS, 'Keys Guy'), pg.evaluate(NOTES, 'Keys Guy')
            out['ch1'], out['cl1'] = pg.evaluate(HEAD, 'Keys Guy'), pg.evaluate(ROWLOGO, ['Keys Guy', 'synth', 'bc'])
            pg.evaluate(f"(() => {{ const s = ({SEC})('Keys Guy'); const tr = [...s.querySelectorAll('tr.dci-row')].find(t => t.textContent.includes('synth')); tr.querySelector('[data-el=row-origins] .dci-sb[data-src=bc]').focus(); }})()")
            pg.keyboard.press('Control+Enter')
            still(pg)
            out['c2'] = pg.evaluate(ROWS, 'Keys Guy')
            out['cfocus'] = pg.evaluate("(() => { const b = document.activeElement; return b ? [b.dataset.sw || '', b.dataset.src || '', !!b.closest('[data-el=row-origins]')] : null; })()")
            # D) Bass Man's bass
            out['dd'] = pg.evaluate(ROWCTRL, ['Bass Man', 'bass', 'dg'])
            still(pg)
            out['d1'], out['dl1'] = pg.evaluate(ROWS, 'Bass Man'), pg.evaluate(ROWLOGO, ['Bass Man', 'bass', 'dg'])
            pg.evaluate(ROWCTRL, ['Bass Man', 'bass', 'bc'])
            still(pg)
            out['d2'], out['dl2'] = pg.evaluate(ROWS, 'Bass Man'), pg.evaluate(ROWLOGO, ['Bass Man', 'bass', 'bc'])
            # E) ↶ Import at Guitar Guy, at Bass Man
            pg.evaluate(f"({SEC})('Guitar Guy').querySelector('[data-act=entry-reset]').click()")
            still(pg)
            out['e1'], out['eh1'] = pg.evaluate(ROWS, 'Guitar Guy'), pg.evaluate(HEAD, 'Guitar Guy')
            pg.evaluate(CTRL, ['Guitar Guy', '[data-el=origins] .dci-sb[data-src=bc]'])
            still(pg)
            out['e2'] = pg.evaluate(ROWS, 'Guitar Guy')
            pg.evaluate(f"({SEC})('Bass Man').querySelector('[data-act=entry-reset]').click()")
            still(pg)
            out['e3'] = pg.evaluate(ROWS, 'Bass Man')
            out['e3s'] = pg.evaluate("(() => { const S = window.__S; return S.rows.filter(r => (S.artists.get(r.artistKey) || {}).name === 'Bass Man' && (r.rsrcOff || r.rsrcOn)).length; })()")
            out['errs'] = errs
            b.close()
            return out
        finally:
            H.RULES_OFF = []
            H.MAIN = main0
    results = []
    H.ws_release = ws
    try:
        with sync_playwright() as p:
            on = run(p)
            off = run(p, ('S974', 'S975'))
    finally:
        H.ws_release = orig_ws
        H.MB_SEARCH.clear()
        if dg_api0 is None:
            H.DG_API.pop(f'/releases/{H.DISCOGS_ID}', None)
        else:
            H.DG_API[f'/releases/{H.DISCOGS_ID}'] = dg_api0
    for k, v in on.items():
        print(k, v)
    print('off', off)
    synth = lambda rows: [x.split('|')[2] for x in rows if 'synth' in x]  # noqa: E731
    results.append(on['a0'] == [] and on['a1'] == [] and on['alv'] and on['a2'] == ['Keys Guy'] and on['a3'] == [] and on['a4'] == ['Keys Guy'])
    results.append('Guitar Guy' in on['b0'] and 'a:bc::entry:true:false' in on['bh0'] and not any(':esrc-toggle:' in x for x in on['bh0'])
                   and on['bc1'] and 'a:bc::entry:false:true' in on['bh1'] and any('|guitar|' in x for x in on['bg1']) and any('twelve' in x for x in on['bg2']))
    results.append(on['c0'] is not None and on['c0'][0] == 'rows' and on['c0'][1] is False and on['cc'] and synth(on['c1']) == ['1']
                   and on['cn1'] == ['As before Bandcamp: switched off at this row'] and 'a:bc::entry:true:false' in on['ch1']
                   and on['cl1'] is not None and on['cl1'][1] is True and on['cl1'][2].startswith('Bandcamp: switched off at this row')
                   and synth(on['c2']) == ['0.1.2'] and on['cfocus'] == ['rows', 'bc', True])
    results.append(on['dd'] and any(x.startswith('recording|bass|') for x in on['d1']) and on['dl1'] is not None and on['dl1'][1] is True
                   and any(x.startswith('recording|bass|') for x in on['d2']) and on['dl2'] is not None and on['dl2'][1] is False)
    results.append(any('|guitar|' in x for x in on['e1']) and not any('twelve' in x for x in on['e1']) and 'a:bc::entry:false:true' in on['eh1']
                   and any('twelve' in x for x in on['e2']) and any(x.startswith('skip|fretless bass|') for x in on['e3'])
                   and any(x.startswith('recording|bass|') for x in on['e3']) and on['e3s'] == 0)
    results.append(not on['errs'])
    results.append(len(off['a0']) >= 3 and any(':esrc-toggle:' in x for x in off['fhead']) and not off['errs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


run_cases(globals())
