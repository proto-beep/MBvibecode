"""Texts from Bandcamp's credits of 2026-11 ("Intentions", "Throats"; Credits Importer 3.48.0 –): lines read in Node with the text
adapter, as t_textcorpus.py does (the roles: the register and a few instruments as MusicBrainz has them).

Cases: hyphen, ignorelines, linernotes (3.48.0), rolesplit, roles, places, oldmarks, exceptread, exceptworks, exceptlayouts, rolesplit2,
exceptworks2 (3.49.0); prose, trackartists, prose2, trackartists2 (3.50.0); placecredit (3.51.0); `python3 t_text_lists.py <case> …` runs only those."""
import json
import os
import re
import subprocess
import tempfile
import harness as H  # noqa: F401 – used by the cases
H.NO_ANIM = True  # [3.77.0] (Z-FLK) reading and mapping: no transitions or animations to wait for
from caserun import run_cases, sync_playwright  # noqa: F401 – the shared browser

NODE = r"""
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const isRole = (phrase) => { const p = m.parseRoleNotation(phrase)[0]; if (!p || !p.base || /\d/.test(p.base)) return false;
  const r = m.mapRole(p.base, p.mods); return !!(r.rule && r.rule !== 'R096' && !r.fallback) || !!r.translated
  || /^(?:additional\s+)?(piano|bass|guitar|drums|vocals|synth|synths|saxophone|trumpet|flute|harp|rhodes|percussion|jaw harp|highland bagpipes|bagpipes|sampler|analog synthesizer|electronic valve instrument|juno|evi|double bass|bass guitar|baritone electric guitar)$/i.test(p.base); };
const isCompanyRole = (role) => /copyright|phonographic|published|rights society|distributed|recorded at|mixed at|mastered at|recorded in|mixed in|produced in|broadcast by/i.test(role) && !!m.mapCompanyRole(role).rule;
const trackSet = (n) => (spec) => {
  const set = new Set();
  for (const part of String(spec).trim().split(/\s*(?:,|&|\band\b)\s*/)) {
    const r = part.match(/^(\d+)\s*(?:[-–—]|to)\s*(\d+)$/);
    const a = r ? Number(r[1]) : Number(part);
    const b = r ? Number(r[2]) : Number(part);
    if (!a || !b || b < a || b > n) return null;
    for (let i = a; i <= b; i++) set.add(i - 1);
  }
  return set.size ? set : null;
};
const out = JSON.parse(process.argv[2]).map((c) => {
  (c.off || []).forEach((id) => m.setRuleOff && m.setRuleOff(id, true));
  const r = m.SOURCES.text.parse(c.text, { isRole, isCompanyRole, resolveTracks: trackSet(c.tracks || 14), artistNames: c.artists || [], titleNames: c.titles || [] });
  return { credits: r.credits.map((x) => [x.who.name, x.role, ...(x.tracks && x.tracks.spec ? [x.tracks.spec] : [])]),
    companies: r.companies.map((x) => [x.who.name, x.role, ...(x.entity ? [x.entity] : [])]), unrecognized: r.unrecognized, ignored: r.ignored.map((i) => [i.why, i.text]) };
});
console.log(JSON.stringify(out));
"""


def read(cases):
    """Each case ({text, tracks?, artists?, titles?}) through the text adapter."""
    js = subprocess.run(['node', '-e', NODE, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(cases)], capture_output=True, text=True)
    if js.returncode:
        print(js.stderr[-1500:])
        return [None] * len(cases)
    return json.loads(js.stdout)


def case_hyphen():
    """Credits Importer 3.48.0 (collected item Z-HYP): "Name -roles" – a dash with a space only before it – is "Name – roles"
    ("Makigami Koichi -harmonic overtone singing, jaw harp", "Ayako Koichi -jaw harp"); names with a dash stay whole
    ("Jean-Pierre Dupont - piano").
    Review of 3.48.0: not with a colon ("Jean -Michel Jarre: piano" read as before), not when no role follows ("Mary -Kate Olsen,
    vocals" gives no role "Kate Olsen"), not in "by" lines ("Written by Lennon -McCartney" keeps the name)."""
    got = read([{'text': 'Makigami Koichi -jaw harp, piano'}, {'text': 'Ayako Koichi -jaw harp'}, {'text': 'Jean-Pierre Dupont - piano'},
                {'text': 'Jean -Michel Jarre: piano'}, {'text': 'Mary -Kate Olsen, vocals'}, {'text': 'Written by Lennon -McCartney'}])
    for g in got:
        print('  ', g and g['credits'], g and g['unrecognized'])
    ok = [g['credits'] for g in got] == [[['Makigami Koichi', 'jaw harp'], ['Makigami Koichi', 'piano']], [['Ayako Koichi', 'jaw harp']], [['Jean-Pierre Dupont', 'piano']],
                                         [['Jean -Michel Jarre', 'piano']], [], [['Lennon -McCartney', 'Written By']]]
    print('Ergebnis:', 'OK' if ok else 'FEHLER', [ok])


def case_ignorelines():
    """Credits Importer 3.48.0 (collected item Z-IGN): lines without credits are left out as such, not "not recognized": the heading
    "credits", Bandcamp's "released January 13, 2022" and "published January 13, 2022", a definition ("Intention (n.) /ɪnˈtɛnʃən/")
    and its explanation in the next line, a line of gratitude ("infinite gratitude to the family, friends … Mama, Dada …").
    Review of 3.48.0: a credit after a definition is read ("John Doe (guitar)"); "Björk (v)" of a jazz list is no definition
    ("Sjón (lyrics)" read); a block of publishers ends at "released …" ("John Doe - guitar" no publisher)."""
    text = """Intention (n.) /ɪnˈtɛnʃən/
A thing intended; purpose, determination, wish, desire, resolution, ambition, dream.

credits
 released January 13, 2022
published January 13, 2022

Mastered by David Allen

infinite gratitude to the family, friends, collaborators, cities, and scenes that have supported and shaped this journey... Mama, Dada, Augie"""
    g = read([{'text': text}])[0]
    print('  ', g)
    more = read([{'text': 'Intention (n.)\nJohn Doe (guitar)'}, {'text': 'Björk (v)\nSjón (lyrics)'}, {'text': 'Publishers:\nX Music (BMI)\nreleased January 13, 2022\nJohn Doe - guitar'}])
    for x in more:
        print('  ', x and x['credits'], x and x['ignored'])
    ok = g is not None and g['credits'] == [['David Allen', 'Mastered By']] and not g['unrecognized'] \
        and [i[0] for i in g['ignored']] == ['definition', 'definition', 'heading', 'releaseDate', 'releaseDate', 'thanks'] \
        and more[0]['credits'] == [['John Doe', 'guitar']] and more[1]['credits'] == [['Sjón', 'lyrics']] and more[2]['credits'] == [['John Doe', 'guitar']]
    print('Ergebnis:', 'OK' if ok else 'FEHLER', [ok])


def case_linernotes():
    """Credits Importer 3.48.0 (collected item Z-LIN): "Notes by Marcus J. Moore:" – liner notes of Marcus J. Moore; the text of the
    notes after it (sentences, also with "by" in a long one) is left out as such, not read as credits nor listed as not recognized;
    a credit line among it is read ("Mastered by David Allen").
    Review of 3.48.0: a long sentence with credits after it, "Recorded at Studio X, Berlin, in May 2021." and "John Doe played guitar."
    are read – only what gives nothing is left out."""
    text = """Notes by Marcus J. Moore:

The record is a warm and patient album that maps the ground between leaving a city, finding a new one and trusting the process.

The opening song, produced by a friend from the old neighbourhood, sets the tone with bright keys and a chime that never stops.

“What if I spend time with my music?” she remembers asking herself.

In the end the album becomes its own kind of freedom.
Mastered by David Allen"""
    g = read([{'text': text}])[0]
    print('  ', g)
    more = read([{'text': 'Notes by Marcus J. Moore:\nThe record is a warm and patient album that maps the ground between leaving a city and trusting the process.\n'
                          'Produced by Jane Roe and mixed by Bob Smith at Studio X in London in 2020 for the label of the old friends from the city.\n'
                          'Recorded at Studio X, Berlin, in May 2021.\nJohn Doe played guitar.'}])[0]
    print('  ', more)
    ok = g is not None and g['credits'] == [['Marcus J. Moore', 'Notes'], ['David Allen', 'Mastered By']] and not g['unrecognized'] \
        and [i[0] for i in g['ignored']] == ['linerNotes'] * 4 \
        and ['Jane Roe', 'Produced By'] in more['credits'] and ['Bob Smith', 'Mixed By'] in more['credits'] and ['John Doe', 'guitar'] in more['credits'] \
        and ['Studio X', 'Recorded At'] in more['companies'] and [i[0] for i in more['ignored']] == ['linerNotes']
    print('Ergebnis:', 'OK' if ok else 'FEHLER', [ok])


def case_rolesplit():
    """Credits Importer 3.49.0 (collected item Z-RTL): several roles with their own tracks in one line – "ghalani of Greenwood - bass
    (3, 7, 8, 9), additional bass (11)", "megiapa - production (2-14), vocals (1-14)": each role on its tracks; one track list for
    all ("Will Miller - trumpet, EVI, additional piano (7)") stays as it was."""
    got = read([{'text': 'ghalani of Greenwood - bass (3, 7, 8, 9), additional bass (11)'}, {'text': 'megiapa - production (2-14), vocals (1-14)'},
                {'text': 'Will Miller - trumpet, EVI, additional piano (7)'}])
    for g in got:
        print('  ', g and g['credits'], g and g['unrecognized'])
    ok = got[0]['credits'] == [['ghalani of Greenwood', 'bass', '3, 7, 8, 9'], ['ghalani of Greenwood', 'additional bass', '11']] \
        and got[1]['credits'] == [['megiapa', 'production', '2-14'], ['megiapa', 'vocals', '1-14']] \
        and got[2]['credits'] == [['Will Miller', 'trumpet', '7'], ['Will Miller', 'EVI', '7'], ['Will Miller', 'additional piano', '7']] \
        and not any(g['unrecognized'] for g in got)
    print('Ergebnis:', 'OK' if ok else 'FEHLER', [ok])


def case_roles():
    """Credits Importer 3.49.0 (collected item Z-ROL; Q-eu, Q-fa, Q-fe): production and instrumental production – producer; composition –
    composer; "vocal sample" – samples from artist (R109; "contains samples by"); "drums / drum sample" of one person – drums and
    sampler; harmonic overtone singing – a voice (R011); Juno – analog synthesizer, credited "Juno" ([3.81.0] by R113, a model – its
    alias first); EVI – electronic valve instrument;
    highland bagpipes – Great Highland bagpipe."""
    node = r"""
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const out = ['production', 'instrumental production', 'composition', 'vocal sample', 'harmonic overtone singing', 'Juno', 'EVI', 'highland bagpipes'].map((r) => {
  const p = m.parseRoleNotation(r)[0]; const x = m.mapRole(p.base, p.mods); return [r, x.rule, x.types, (x.primaryCands || [])[0] || ''];
});
out.push(['juno credit', m.fixedRoleCredit('Juno', 'analog synthesizer')]);
console.log(JSON.stringify(out));
"""
    js = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js')], capture_output=True, text=True)
    if js.returncode:
        print(js.stderr[-1200:])
    got = json.loads(js.stdout) if not js.returncode else []
    for g in got:
        print('  ', g)
    lines = read([{'text': 'Mekala Session - drums / drum sample (2, 11,13)'}, {'text': 'Juliana Markwardt - vocal sample (2)'}])
    print('  ', lines[0]['credits'], lines[1]['credits'])
    want = [['production', 'R026', ['producer'], ''], ['instrumental production', 'R026', ['producer'], ''], ['composition', 'R003', ['composer', 'writer'], ''],
            ['vocal sample', 'R109', ['samples from artist'], ''], ['harmonic overtone singing', 'R011', ['vocal'], 'harmonic overtone singing'],
            ['Juno', 'R113', ['instrument'], 'analog synthesizer'], ['EVI', 'R135', ['instrument'], 'wind synthesizer'],  # ([3.276.0] R135, Q031: a wind synthesizer credited "EVI")
            ['highland bagpipes', 'R096', ['instrument'], 'great highland bagpipe'], ['juno credit', 'Juno']]
    ok = got == want and lines[0]['credits'] == [['Mekala Session', 'drums', '2, 11,13'], ['Mekala Session', 'sampler', '2, 11,13']] \
        and lines[1]['credits'] == [['Juliana Markwardt', 'vocal sample', '2']]
    print('Ergebnis:', 'OK' if ok else 'FEHLER', [ok])


def case_places():
    """Credits Importer 3.49.0 (collected item Z-RPB): "Recorded and produced by megiapa between Chicago and Los Angeles" – megiapa recorded
    and produced, Chicago and Los Angeles recorded in (no names "megiapa between Chicago", "Los Angeles"); "Additional recording by Viraj
    Gandhi at Chakram's Aarti HQ" – the place recorded at (the verb after "additional"); "Artwork and photos by megiapa"."""
    got = read([{'text': 'Recorded and produced by megiapa between Chicago and Los Angeles'}, {'text': "Additional recording by Viraj Gandhi at Chakram's Aarti HQ"},
                {'text': 'Artwork and photos by megiapa'}])
    for g in got:
        print('  ', g and g['credits'], g and g['companies'], g and g['unrecognized'])
    ok = got[0]['credits'] == [['megiapa', 'Recorded By'], ['megiapa', 'Produced By']] and got[0]['companies'] == [['Chicago', 'Recorded In'], ['Los Angeles', 'Recorded In']] \
        and got[1]['credits'] == [['Viraj Gandhi', 'Additional recording']] and got[1]['companies'] == [["Chakram's Aarti HQ", 'Recorded At']] \
        and got[2]['credits'] == [['megiapa', 'Artwork By'], ['megiapa', 'Photos By']]
    print('Ergebnis:', 'OK' if ok else 'FEHLER', [ok])


def case_oldmarks():
    """Credits Importer 3.49.0 (S069, from Z-BUL): a text copied with the companion's marks before 1.13.0 kept them out – several and
    without a space ("○○○○Telemakus - harp (8)", "○Aankha Neal - additional vocals (5,13)", "✓●Bass Man - bass"): the names without
    them."""
    got = read([{'text': '○○○○Telemakus - harp (8)\n○Aankha Neal - additional vocals (5,13)\n✓●Bass Man - bass'}])[0]
    print('  ', got and got['credits'])
    ok = got is not None and [c[0] for c in got['credits']] == ['Telemakus', 'Aankha Neal', 'Bass Man'] and not got['unrecognized']
    print('Ergebnis:', 'OK' if ok else 'FEHLER', [ok])


EXCEPT_TEXT = """All compositions and lyrics by Writer W except:

Song Two
Written by Kevin Toney
Originally performed by The Blackbyrds

Song Three
End quote from Space Is the Place by Sun Ra

Song Four
Written by Charles Stepney and Richard Rudolph
Originally performed by The New Rotary Connection
Arranged by Mocky

Recorded and produced by Writer W between Chicago and Los Angeles"""


TITLES_NODE_SCOPE = "resolveTracks: trackSet(c.tracks || 14), trackCount: c.count || 0, resolveTitles: c.titles ? ((ts) => { const ix = new Set(); const un = []; ts.forEach((t) => { const k = c.titles.findIndex((x) => x.toLowerCase() === t.toLowerCase()); if (k >= 0) ix.add(k); else un.push(t); }); return { indexes: ix, unresolved: un }; }) : null,"


def read_titles(cases):
    """Like read, with the titles of the tracks (c.titles) and their number (c.count) – credits with their track indexes ('all'), their
    part and its number, covers and quotes."""
    node = NODE.replace("resolveTracks: trackSet(c.tracks || 14),", TITLES_NODE_SCOPE)
    node = node.replace("credits: r.credits.map((x) => [x.who.name, x.role, ...(x.tracks && x.tracks.spec ? [x.tracks.spec] : [])]),",
                        "credits: r.credits.map((x) => [x.who.name, x.role, x.tracks && x.tracks.indexes ? x.tracks.indexes.join(',') : 'all']), parts: r.credits.map((x) => [x.part, x.pi]), covers: r.covers.map((x) => [x.title, x.by, x.arranged]), quotes: r.quotes.map((x) => [x.title, x.work, x.by]),")
    js = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(cases)], capture_output=True, text=True)
    if js.returncode:
        print(js.stderr[-1500:])
        return [None] * len(cases)
    return json.loads(js.stdout)


def case_exceptlayouts():
    """Review of 3.49.0 (collected item Z-EXC): the blocks of "All … by X except:" in other layouts, in Node.
    A) blocks without empty lines between them – each title starts its block ("Song Three" no line not recognized, B on track 3 only);
    B) an empty line between a title and its credits – they stay with it (A not on all tracks);
    C) the title with its number, in quotation marks, with a colon ("2. “Song Two”:");
    D) two headers ("All music by A except:" … "All lyrics by B except:") – each with its own blocks, A not lost;
    E) a title of no track of the release – the header not read (listed as not recognized), X on no track;
    F) "Originally recorded by The Blackbyrds in 1975", "… (1975)": a cover, never a credit of this release; "End quote from Stand by Me
       by Ben E. King" – the work up to the last "by"; "Original Mix" no cover."""
    T = ['Song One', 'Song Two', 'Song Three', 'Song Four']
    texts = ['All compositions by X except:\nSong Two\nWritten by A\nSong Three\nWritten by B',
             'All compositions by X except:\nSong Two\n\nWritten by A',
             'All compositions by X except:\n2. “Song Two”:\nWritten by A',
             'All music by A except:\nSong Two\nComposed by C\n\nAll lyrics by B except:\nSong Three\nLyrics by D',
             'All compositions by X except:\nSong Nine\nWritten by A',
             'All compositions by X except:\nSong Two\nOriginally recorded by The Blackbyrds in 1975\nOriginally performed by The Blackbyrds (1975)\nEnd quote from Stand by Me by Ben E. King\n\nSong Three\nOriginal Mix']
    got = read_titles([{'text': t, 'titles': T, 'count': 4} for t in texts])
    for g in got:
        print('  ', g and g['credits'], g and g['unrecognized'], g and g['covers'], g and g['quotes'])
    if None in got:
        print('Ergebnis: FEHLER', [False])
        return
    srt = lambda g: sorted(g['credits'])
    ok = [srt(got[0]) == [['A', 'Written By', '1'], ['B', 'Written By', '2'], ['X', 'Composed By', '0,3']] and not got[0]['unrecognized'],
          srt(got[1]) == [['A', 'Written By', '1'], ['X', 'Composed By', '0,2,3']],
          srt(got[2]) == [['A', 'Written By', '1'], ['X', 'Composed By', '0,2,3']],
          srt(got[3]) == [['A', 'Composed By', '0,2,3'], ['B', 'Lyrics By', '0,1,3'], ['C', 'Composed By', '1'], ['D', 'Lyrics By', '2']],
          not any(c[0] == 'X' for c in got[4]['credits']) and 'All compositions by X except:' in got[4]['unrecognized'],
          srt(got[5]) == [['X', 'Composed By', '0,3']] and got[5]['covers'] == [['Song Two', 'The Blackbyrds', False], ['Song Two', 'The Blackbyrds', False]]
          and got[5]['quotes'] == [['Song Two', 'Stand by Me', 'Ben E. King']] and got[5]['unrecognized'] == ['Original Mix']]
    print('Ergebnis:', 'OK' if all(ok) else 'FEHLER', ok)


def case_rolesplit2():
    """Review of 3.49.0 (collected item Z-RTL): each part of the line marked where it stands (its own text and number – the companion
    finds it in the line: before, "Name - additional bass" was found nowhere); a part not read named ("→ ? “guitar (2019)”", before
    the whole line); "vocals (1), and backing vocals (2)" – both (before: backing vocals lost). [Z-ROL] "vocals, vocal samples": material
    sampled (R109), no sampler. [Z-RPB] "between Takes at Studio X and Home": no areas – the place recorded at stays (as in 3.48.0)."""
    got = read_titles([{'text': 'ghalani of Greenwood - bass (3, 7, 8, 9), additional bass (11)', 'tracks': 14},
                       {'text': 'Jane Roe - guitar (2019), bass (3)', 'tracks': 14},
                       {'text': 'Jane Roe - vocals (1), and backing vocals (2)', 'tracks': 14},
                       {'text': 'Jane Roe - vocals, vocal samples', 'tracks': 14},
                       {'text': 'Recorded by X between Takes at Studio X and Home', 'tracks': 14}])
    for g in got:
        print('  ', g and g['credits'], g and g['parts'], g and g['companies'], g and g['unrecognized'])
    if None in got:
        print('Ergebnis: FEHLER', [False])
        return
    ok = [got[0]['parts'] == [['ghalani of Greenwood - bass (3, 7, 8, 9)', 0], ['additional bass (11)', 1]],
          got[1]['credits'] == [['Jane Roe', 'bass', '2']] and got[1]['unrecognized'] == ['Jane Roe - guitar (2019), bass (3) → ? “guitar (2019)”'],
          got[2]['credits'] == [['Jane Roe', 'vocals', '0'], ['Jane Roe', 'backing vocals', '1']],
          [c[1] for c in got[3]['credits']] == ['vocals', 'vocal samples'],
          not any(c[1] == 'Recorded In' for c in got[4]['companies']) and ['Studio X and Home', 'Recorded At'] in got[4]['companies']]
    print('Ergebnis:', 'OK' if all(ok) else 'FEHLER', ok)


def case_exceptread():
    """Credits Importer 3.49.0 (collected item Z-EXC; Q-ev, Q-fb, Q-fg, Q-fi): "All compositions and lyrics by X except:" and the blocks
    of the tracks below it, in Node. X composer and lyricist of the other tracks only; "Written by" in a block for its track;
    "Originally performed by …" no credit (a cover of the track; with "Arranged by" on its track an arrangement); "End quote from
    Space Is the Place by Sun Ra" no credit (a quote of the track); the titles and those lines left out as such. [Z-RPB] "between
    Chicago and Los Angeles": two areas recorded in, the name without them."""
    titles = ['Song One', 'Song Two', 'Song Three', 'Song Four']
    node = NODE.replace("resolveTracks: trackSet(c.tracks || 14),", "resolveTracks: trackSet(c.tracks || 14), trackCount: c.count || 0, resolveTitles: c.titles ? ((ts) => { const ix = new Set(); const un = []; ts.forEach((t) => { const k = c.titles.findIndex((x) => x.toLowerCase() === t.toLowerCase()); if (k >= 0) ix.add(k); else un.push(t); }); return { indexes: ix, unresolved: un }; }) : null,")
    node = node.replace("credits: r.credits.map((x) => [x.who.name, x.role, ...(x.tracks && x.tracks.spec ? [x.tracks.spec] : [])]),",
                        "credits: r.credits.map((x) => [x.who.name, x.role, x.tracks && x.tracks.indexes ? x.tracks.indexes.join(',') : 'all']), covers: r.covers.map((x) => [x.title, x.by, x.arranged]), quotes: r.quotes.map((x) => [x.title, x.work, x.by]),")
    js = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps([{'text': EXCEPT_TEXT, 'titles': titles, 'count': 4}])], capture_output=True, text=True)
    if js.returncode:
        print(js.stderr[-1500:])
    g = json.loads(js.stdout)[0] if not js.returncode else None
    print('  ', g)
    # ([3.279.0] S727: "Song Three" has only a quote below it – no exception: Writer W composed it too)
    ok = g is not None and sorted(g['credits']) == sorted([['Kevin Toney', 'Written By', '1'], ['Charles Stepney', 'Written By', '3'], ['Richard Rudolph', 'Written By', '3'],
                                                         ['Mocky', 'Arranged By', '3'], ['Writer W', 'Recorded By', 'all'], ['Writer W', 'Produced By', 'all'],
                                                         ['Writer W', 'Composed By', '0,2'], ['Writer W', 'Lyrics By', '0,2']]) \
        and g['covers'] == [['Song Two', 'The Blackbyrds', False], ['Song Four', 'The New Rotary Connection', True]] and g['quotes'] == [['Song Three', 'Space Is the Place', 'Sun Ra']] \
        and sorted(g['companies']) == [['Chicago', 'Recorded In'], ['Los Angeles', 'Recorded In']] and not g['unrecognized'] \
        and [i[0] for i in g['ignored']] == ['exceptTitle', 'cover', 'exceptTitle', 'quote', 'exceptTitle', 'cover']
    print('Ergebnis:', 'OK' if ok else 'FEHLER', [ok])


def case_exceptworks():
    """Credits Importer 3.49.0 (collected item Z-EXC; Q-ev, Q-ff, Q-fg, Q-fh, Q-fi): the same text pasted in the dashboard.
    A) Writer W composer and lyricist only of track 1 (the works matrix), Kevin Toney writer of track 2, the writers and the arranger of
       track 4 on it; The Blackbyrds and The New Rotary Connection no entry (no performers of this release).
    B) The works matrix: track 2 "Cover – originally performed by The Blackbyrds"; track 4 an arrangement – "Arrangement of “Song Four”" with the
       original found. (3.351.0, F-QUOTESTRAD) Track 3's "End quote from Space Is the Place by Sun Ra" says nothing of the words: a suggestion to
       confirm once the track has a work – its new work has a language of lyrics: music or lyrics, none suggested; the lyrics chosen and
       confirmed (✓) here.
    C) New works for tracks 2–4, staged: track 2's link with "cover" (567), track 4's without; the work of track 3 "quotes lyrics
       from" Space Is the Place (1047, it is entity0), the original of track 4 "has arrangement" its new work (350, the original is
       entity0); the edit note names the covers and the arrangement. (Review of 3.49.0: the original entity0 by its id – the new work has
       its name too –, the quoting work entity0; the edit note counts both: "linked 2 works with the works they arrange or quote".)"""
    SUNRA = H.uid('5a5a5a5a', 1)
    SPACE = H.uid('cccccccc', 90)
    ORIG4 = H.uid('cccccccc', 91)
    STEPNEY = H.uid('5a5a5a5a', 2)
    H.lt(350, '51975ed8-bbfa-486b-9f28-5947f4370299', 'arrangement', 'work', 'work', ())
    H.lt(1047, 'c8283596-6ad1-4e09-8d49-3a7f7a1b1047', 'lyrical quotation', 'work', 'work', ())
    for i, n in [(567, 'cover'), (578, 'live')]:
        H.attr(i, n, i)
    H.lt(278, H.LTS[278]['gid'], 'performance', 'recording', 'work', (567, 578))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.WORK_SEARCH[:] = [{'id': SPACE, 'title': 'Space Is the Place', 'aliases': [], 'relations': [{'target-type': 'artist', 'type': 'composer', 'artist': {'id': SUNRA, 'name': 'Sun Ra'}}]},
                        {'id': ORIG4, 'title': 'Song Four', 'aliases': [], 'relations': [{'target-type': 'artist', 'type': 'composer', 'artist': {'id': STEPNEY, 'name': 'Charles Stepney'}}]}]
    H.JS_WORKS.update({SPACE: (7090, 'Space Is the Place'), ORIG4: (7091, 'Song Four')})
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    ENTRIES = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group')].map(g => [(g.querySelector('.dci-gname strong').dataset.name || g.querySelector('.dci-gname strong').textContent.trim()),
      [...g.querySelectorAll('tr.dci-row')].map(tr => [tr.querySelector('.dci-drole').dataset.raw.trim(), (tr.querySelector('[data-tcount]') || { textContent: '' }).textContent.trim()])])))()"""
    NOTES = "[...document.querySelectorAll('tr[data-work] .dci-mx-wnote')].map(n => [n.closest('tr').dataset.work, n.dataset.wnote, n.dataset.wstate || '', n.textContent.replace(/\\s+/g, ' ').trim()])"
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', EXCEPT_TEXT)
        pg.click('[data-act=text-load]')
        H.wait_for(pg, f"{LOGS}.filter(x => /Import complete/.test(x)).length >= 2", 60)
        H.settle(pg, 2500)
        e = pg.evaluate(ENTRIES)
        mx = pg.evaluate("(() => { const heads = [...document.querySelectorAll('th.dci-mx-col')].map(t => t.textContent.replace(/\\s+/g, ' ').trim()); return { heads, rows: [...document.querySelectorAll('tr[data-work]')].map(tr => [tr.dataset.work, [...tr.querySelectorAll('td[data-col]')].map(td => td.className + '|' + td.textContent.trim())]) }; })()")
        on = lambda word: sorted(r[0] for r in mx['rows'] if any('dci-mx-on' in c.split('|')[0] and c.split('|')[1].startswith(word) for c in r[1]))
        print('A) Einträge:', sorted(e), '| Werke-Matrix composer+lyricist:', on('composerlyricist'), '| writer:', on('writer'), '| arranger:', on('arranger'))
        results.append('The Blackbyrds' not in e and 'The New Rotary Connection' not in e and on('composerlyricist') == ['0'] and on('writer') == ['1', '3'] and on('arranger') == ['3'])
        H.wait_for(pg, f"{NOTES}.every(n => n[2] !== 'search')", 30)
        n = pg.evaluate(NOTES)
        print('B)', n)
        results.append([x[:3] for x in n] == [['1', 'cover', ''], ['3', 'cover', ''], ['3', 'arrangement', 'found']]
                       and 'The Blackbyrds' in n[0][3])
        for i in (1, 2, 3):
            btn = pg.query_selector(f'tr[data-work="{i}"] [data-act=work-pending]')
            if btn:
                btn.click()
                H.settle(pg, 400)
        # ([F-QUOTESTRAD] 3.351.0) the suggestion of track 3 (its new work has a language of lyrics: music or lyrics, none suggested) – the lyrics chosen,
        # confirmed
        sg = pg.evaluate("(() => { const s = document.querySelector('tr[data-work=\"2\"] .dci-mx-arrsugg'); return s ? s.textContent.replace(/\s+/g, ' ').trim() : ''; })()")
        print('   Vorschlag:', sg)
        results.append('quotes music or lyrics from Space Is the Place' in sg)
        pg.evaluate("document.querySelector('tr[data-work=\"2\"] .dci-mx-arrsugg [data-act=wq-kind][data-kind=lyrics]').click()")
        H.settle(pg, 400)
        pg.evaluate("document.querySelector('tr[data-work=\"2\"] .dci-mx-arrsugg [data-act=arr-ok]').click()")
        H.settle(pg, 400)
        H.stage_click(pg, least=3500)
        pg.evaluate("document.querySelectorAll('.dci-subdlg button').forEach(b => { if (/^no$|nein|not now/i.test(b.textContent.trim())) b.click(); })")
        H.settle(pg, 800)
        st = pg.evaluate(f"""(() => {{ const ids = (r) => r && r.attributes && r.attributes.__tree ? r.attributes.__tree.map(a => a.typeID || a.type.id) : [];
          const added = MB.relationshipEditor.state.added;
          return {{ links: added.filter(x => x.linkTypeID === 278).map(x => [x.entity1 && x.entity1.name, ids(x)]),
            wrel: added.filter(x => x.linkTypeID === 350 || x.linkTypeID === 1047).map(x => [x.linkTypeID, x.entity0 && x.entity0.name, x.entity1 && x.entity1.name]),
            wrel0: added.filter(x => x.linkTypeID === 350 || x.linkTypeID === 1047).map(x => [x.linkTypeID, x.entity0 && x.entity0.gid]),
            note: (document.getElementById('edit-note-text') || {{ value: '' }}).value }}; }})()""")
        print('C)', st['links'], st['wrel'], '| Notiz:', [ln for ln in st['note'].split('\n') if any(w in ln for w in ('Cover', 'Arrangement', 'Quotes'))])
        links = dict((a, b2) for a, b2 in st['links'])
        # ((3.49.0, review) the direction by the original's id: both works are named "Song Four")
        print('   entity0:', st['wrel0'])
        results.append(links.get('Song Two') == [567] and links.get('Song Four') == [] and sorted(st['wrel']) == sorted([[1047, 'Song Three', 'Space Is the Place'], [350, 'Song Four', 'Song Four']])
                       and [ORIG4] == [g for t, g in st['wrel0'] if t == 350] and SPACE not in [g for t, g in st['wrel0']]
                       and 'linked 2 works with the works they arrange or quote' in st['note']
                       and 'Cover: “Song Two” – originally performed by The Blackbyrds' in st['note'] and 'Arrangement: “Song Four”' in st['note'])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_exceptworks2():
    """Review of 3.49.0 (collected item Z-EXC): what is not staged.
    A) Track 3's work in MusicBrainz quotes Space Is the Place already, track 4 is linked to the original itself: neither is staged
       (no work with itself, no relationship twice) – the notes say so ("already", "a work of its own").
    B) An arranged cover without a writer in its block: not looked up by its title alone ("look for the original by hand"); a search that
       fails is no "not found" (the edit note does not say so).
    C) A text without entries pasted after it ("Thanks to all our friends."): nothing of the first one stays (notes, edit note).
    D) The text as a supplement ("＋ Text …" after "Mastered by Jane Roe"): its covers and quotes are taken over with its credits."""
    SUNRA = H.uid('5a5a5a5a', 1)
    SPACE = H.uid('cccccccc', 90)
    ORIG4 = H.uid('cccccccc', 91)
    W3 = H.uid('cccccccc', 92)
    STEPNEY = H.uid('5a5a5a5a', 2)
    H.lt(350, '51975ed8-bbfa-486b-9f28-5947f4370299', 'arrangement', 'work', 'work', ())
    H.lt(1047, 'c8283596-6ad1-4e09-8d49-3a7f7a1b1047', 'lyrical quotation', 'work', 'work', ())
    for i, n in [(567, 'cover'), (578, 'live')]:
        H.attr(i, n, i)
    H.lt(278, H.LTS[278]['gid'], 'performance', 'recording', 'work', (567, 578))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.WORK_SEARCH[:] = [{'id': SPACE, 'title': 'Space Is the Place', 'aliases': [], 'relations': [{'target-type': 'artist', 'type': 'composer', 'artist': {'id': SUNRA, 'name': 'Sun Ra'}}]},
                        {'id': ORIG4, 'title': 'Song Four', 'aliases': [], 'relations': [{'target-type': 'artist', 'type': 'composer', 'artist': {'id': STEPNEY, 'name': 'Charles Stepney'}}]}]
    H.JS_WORKS.update({SPACE: (7090, 'Space Is the Place'), ORIG4: (7091, 'Song Four'), W3: (7092, 'Song Three')})
    H.WORK_TITLES.update({ORIG4: 'Song Four', W3: 'Song Three'})
    perf = lambda w, title, rels: {'target-type': 'work', 'type': 'performance', 'type-id': H.LTS[278]['gid'], 'attributes': [], 'work': {'id': w, 'title': title, 'relations': rels}}
    H.MB_EXTRA[H.REC[2]] = [perf(W3, 'Song Three', [{'target-type': 'work', 'type': 'lyrical quotation', 'type-id': H.LTS[1047]['gid'], 'direction': 'forward', 'attributes': [],
                                                       'work': {'id': SPACE, 'title': 'Space Is the Place'}}])]
    H.MB_EXTRA[H.REC[3]] = [perf(ORIG4, 'Song Four', [{'target-type': 'artist', 'type': 'composer', 'type-id': H.LTS[168]['gid'], 'attributes': [], 'artist': {'id': STEPNEY, 'name': 'Charles Stepney'}}])]
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    NOTES = "[...document.querySelectorAll('tr[data-work] .dci-mx-wnote')].map(n => [n.closest('tr').dataset.work, n.dataset.wnote, n.dataset.wstate || '', n.textContent.replace(/\\s+/g, ' ').trim()])"
    ADDED = """(() => { const added = MB.relationshipEditor.state.added; return { wrel: added.filter(x => x.linkTypeID === 350 || x.linkTypeID === 1047).map(x => [x.linkTypeID, x.entity0 && x.entity0.name]),
      note: (document.getElementById('edit-note-text') || { value: '' }).value }; })()"""
    TEXT_B = """All compositions and lyrics by Writer W except:

Song Two
Originally performed by The Blackbyrds
Arranged by Mocky

Song Three
End quote from Space Is the Place by Sun Ra
"""
    results = []

    def paste(pg, text, n):
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', text)
        pg.click('[data-act=text-load]')
        if n:
            H.wait_for(pg, f"{LOGS}.filter(x => /Import complete/.test(x)).length >= {n}", 60)
        H.settle(pg, 2500 if n else 6000)

    def apply(pg, track='1'):
        # (a new work for a track: something to stage, the edit note written)
        pg.evaluate("(t) => document.querySelectorAll('[data-act=work-pending]').forEach((x) => { if (x.closest('tr').dataset.work === t) x.click(); })", track)
        H.settle(pg, 600)
        H.stage_click(pg, least=3500)
        pg.evaluate("document.querySelectorAll('.dci-subdlg button').forEach(b => { if (/^no$|nein|not now/i.test(b.textContent.trim())) b.click(); })")
        H.settle(pg, 800)
        return pg.evaluate(ADDED)

    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        paste(pg, EXCEPT_TEXT, 2)
        H.wait_for(pg, f"{NOTES}.every(n => n[2] !== 'search')", 30)
        n = pg.evaluate(NOTES)
        print('A)', n)
        st = apply(pg)
        print('   gestaged:', st['wrel'])
        q = [x for x in n if x[1] == 'quote']
        a = [x for x in n if x[1] == 'arrangement']
        results.append(q and q[0][2] == 'found' and 'already' in q[0][3] and a and a[0][2] == 'found' and 'a work of its own' in a[0][3] and st['wrel'] == [])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    H.MB_EXTRA.pop(H.REC[2], None)
    H.MB_EXTRA.pop(H.REC[3], None)
    H.WS_FAIL['worksearch'] = 99  # ([3.358.0] F-WORKFAIL: a search that failed is asked once more – all of them fail, until 0 below)
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.WORK_QUERIES[:] = []
        paste(pg, TEXT_B, 2)
        H.wait_for(pg, f"{NOTES}.every(n => n[2] !== 'search')", 30)
        n = pg.evaluate(NOTES)
        print('B)', n, '| Suchen:', [x for x in H.WORK_QUERIES if 'Song Two' in x or 'Space' in x])
        st = apply(pg)
        lines = [ln for ln in st['note'].split('\n') if 'not found' in ln]
        print('   Notiz:', lines)
        # ([F-QUOTESTRAD] 3.351.0) the quotation a suggestion now: no mark while the track has no work
        results.append([x[:3] for x in n if x[1] != 'cover'] == [['1', 'arrangement', 'noWriter']]
                       and not any('Song Two' in x for x in H.WORK_QUERIES) and not lines)
        paste(pg, 'Thanks to all our friends.', 0)
        n2 = pg.evaluate(NOTES)
        st2 = apply(pg, '2')
        tail = st2['note'].split('Script:')[-1]
        print('C)', n2, [ln for ln in tail.split('\n') if 'Cover' in ln or 'Arrangement' in ln or 'Quotes' in ln])
        # ([F-QUOTESTRAD] 3.351.0) the suggestion of the quotation stays through another import (as those of S453) – its search failed
        results.append([x[:3] for x in n2] == [['2', 'music', 'error']] and 'Cover:' not in tail and 'Arrangement:' not in tail)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    H.WS_FAIL['worksearch'] = 0
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        paste(pg, 'Mastered by Jane Roe', 2)
        H.open_supp(pg)
        pg.click('[data-act=supp-text]')
        H.settle(pg, 300)
        pg.fill('[data-f=text-src]', EXCEPT_TEXT)
        pg.click('[data-act=supp-text-load]')
        H.wait_for(pg, "!!document.querySelector('[data-act=supp-apply]')", 30)
        H.settle(pg, 800)
        pg.click('[data-act=supp-apply]')
        H.settle(pg, 1500)
        H.wait_for(pg, f"{NOTES}.length > 0 && {NOTES}.every(n => n[2] !== 'search')", 30)
        n3 = pg.evaluate(NOTES)
        print('D)', [x[:3] for x in n3])
        # ([F-QUOTESTRAD] 3.351.0) the quotation a suggestion: no mark while track 3 has no work
        results.append([x[:3] for x in n3] == [['1', 'cover', ''], ['3', 'cover', ''], ['3', 'arrangement', 'found']])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_prose():
    """Credits Importer 3.50.0 (collected item Z-PRO, S079): "Experimental highland bagpipes (David Watson), with guests Makigami Koichi vocal
    and jaw harp, and SHelley Hirsch vocal." – David Watson highland bagpipes, Makigami Koichi vocal and jaw harp as a guest, Shelley Hirsch
    (S059: two capitals before small letters a slip – "SHelley") vocal as a guest; "Recorded live at Café Oto, with special guests …" – the
    words before "with" read as usual (the place); "with guests from all over the world" no credit; names as "DAngelo" stay."""
    got = read([{'text': 'Experimental highland bagpipes (David Watson), with guests Makigami Koichi vocal and jaw harp, and SHelley Hirsch vocal.'},
                {'text': 'Recorded live at Café Oto, with special guests Jane Roe saxophone and John Doe piano and drums.'},
                {'text': 'A record with guests from all over the world.'}, {'text': 'DAngelo Smith - vocals'}, {'text': 'JOhn Doe - bass'}])
    for g in got:
        print('  ', g and g['credits'], g and g['companies'], g and g['unrecognized'])
    if None in got:
        print('Ergebnis: FEHLER', [False])
        return
    ok = [got[0]['credits'] == [['David Watson', 'highland bagpipes'], ['Makigami Koichi', 'vocal [Guest]'], ['Makigami Koichi', 'jaw harp [Guest]'], ['Shelley Hirsch', 'vocal [Guest]']]
          and not got[0]['unrecognized'],
          got[1]['credits'] == [['Jane Roe', 'saxophone [Guest]'], ['John Doe', 'piano [Guest]'], ['John Doe', 'drums [Guest]']] and got[1]['companies'] == [['Café Oto', 'Recorded At']],
          not got[2]['credits'] and bool(got[2]['unrecognized']),
          got[3]['credits'] == [['DAngelo Smith', 'vocals']] and got[4]['credits'] == [['John Doe', 'bass']]]
    print('Ergebnis:', 'OK' if all(ok) else 'FEHLER', ok)


def case_trackartists():
    """Credits Importer 3.50.0 (collected item Z-TAR, S078; the maintainer: "die artists teil der recording artists sind und daher leicht den
    korrekten tracks zugeordnet werden können"): the Throats credits pasted on a release whose tracks name their artists – David Watson on
    all, Makigami Koichi on tracks 2 and 4, Ayako Koichi on track 3.
    A) Makigami Koichi's harmonic overtone singing and jaw harp on tracks 2 and 4, Ayako Koichi's jaw harp on track 3 (said at the row,
       rule S078); David Watson's highland bagpipes and composition on all four.
    B) S078 switched off: all on all tracks again; on: as in A."""
    WATSON, MAKIGAMI, AYAKO = H.uid('7a7a7a7a', 1), H.uid('7a7a7a7a', 2), H.uid('7a7a7a7a', 3)
    H.TRACK_AC.update({0: [(WATSON, 'David Watson')], 1: [(WATSON, 'David Watson'), (MAKIGAMI, 'Makigami Koichi')],
                       2: [(WATSON, 'David Watson'), (AYAKO, 'Ayako Koichi')], 3: [(WATSON, 'David Watson'), (MAKIGAMI, 'Makigami Koichi')]})
    TEXT = 'David Watson - highland bagpipes, composition\nMakigami Koichi -harmonic overtone singing, jaw harp\nAyako Koichi -jaw harp'
    H.attr(9201, 'jaw harp', 14, 14)
    H.attr(9202, 'Great Highland bagpipe', 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    ROWS = """(() => [...document.querySelectorAll('section.dci-group')].flatMap(g => [...g.querySelectorAll('tr.dci-row')].map(tr => [
      (g.querySelector('.dci-gname strong').dataset.name || g.querySelector('.dci-gname strong').textContent.trim()), tr.querySelector('.dci-drole').dataset.raw.trim(),
      (tr.querySelector('[data-tcount]') || { textContent: '' }).textContent.trim(),
      (tr.querySelector('.dci-tartracks') || { textContent: '' }).textContent.trim()])))()"""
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
        H.wait_for(pg, f"{LOGS}.filter(x => /Import complete/.test(x)).length >= 2", 60)
        H.settle(pg, 1500)
        r = pg.evaluate(ROWS)
        print('A)', r)
        by = {(n, role): (t, note) for n, role, t, note in r}
        a_ok = by.get(('Makigami Koichi', 'harmonic overtone singing'), ('', ''))[0] == '2 of 4 tracks' and by.get(('Makigami Koichi', 'jaw harp'), ('', ''))[0] == '2 of 4 tracks' \
            and 'artist: 2, 4 (rule S078)' in by.get(('Makigami Koichi', 'jaw harp'), ('', ''))[1] \
            and by.get(('Ayako Koichi', 'jaw harp'), ('', ''))[0] == '1 of 4 tracks' and 'artist: 3 (rule S078)' in by.get(('Ayako Koichi', 'jaw harp'), ('', ''))[1] \
            and by.get(('David Watson', 'highland bagpipes'), ('', ''))[0] == '4 of 4 tracks' and not by.get(('David Watson', 'highland bagpipes'), ('', 'x'))[1] \
            and by.get(('David Watson', 'composition'), ('', ''))[0] != '2 of 4 tracks'
        results.append(a_ok)
        pg.click('[data-act=rules]'); H.settle(pg, 300)
        box = '#dci-rules [data-rf=tables] [data-rule-on=S078]'
        pg.locator(box).scroll_into_view_if_needed()
        pg.uncheck(box); H.settle(pg, 800)
        r2 = pg.evaluate(ROWS)
        pg.check(box); H.settle(pg, 800)
        r3 = pg.evaluate(ROWS)
        print('B) aus:', r2, '\n   an:', r3)
        results.append(all(t in ('4 of 4 tracks', '') and not note for n, role, t, note in r2) and r3 == r)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)




def case_tarrec3200():
    """Credits Importer 3.200.0 (collected item Z-TARRECORDING, S381): classical crediting – track 1 is credited to its composer (H. I. F.
    Biber), its recording to Maya Homburger; track 2 names Percy Pursglove; tracks 3 and 4 the band.
    A) Maya Homburger's piano (the test's instruments; her violin in the real case) on tracks 1, 3 and 4 (her recording, the band's tracks), not on all four; Percy Pursglove's double bass on 2–4.
    B) S381 off: Maya Homburger's piano on all four (named on no track's own credit), as until 3.199.0."""
    BAND, MAYA, PERCY, BIBER = H.uid('7c7c7c7c', 1), H.uid('7c7c7c7c', 2), H.uid('7c7c7c7c', 3), H.uid('7c7c7c7c', 4)
    H.RELEASE_AC[:] = [(BAND, 'Blue Shroud Collective', 'Blue Shroud Collective', '')]
    H.TRACK_AC.update({0: [(BIBER, 'H. I. F. Biber')], 1: [(PERCY, 'Percy Pursglove')], 2: [(BAND, 'Blue Shroud Collective')], 3: [(BAND, 'Blue Shroud Collective')]})
    H.REC_AC.update({0: [(MAYA, 'Maya Homburger')]})
    TEXT = 'Maya Homburger - piano\nPercy Pursglove - double bass'
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    ROWS = """(() => [...document.querySelectorAll('section.dci-group')].flatMap(g => [...g.querySelectorAll('tr.dci-row')].map(tr => [
      (g.querySelector('.dci-gname strong').dataset.name || g.querySelector('.dci-gname strong').textContent.trim()), tr.querySelector('.dci-drole').dataset.raw.trim(),
      (tr.querySelector('[data-tcount]') || { textContent: '' }).textContent.trim(),
      (tr.querySelector('.dci-tartracks') || { textContent: '' }).textContent.trim()])))()"""
    results = []

    def read(p, off=()):
        H.RULES_OFF = list(off)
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
        H.settle(pg, 1500)
        r = pg.evaluate(ROWS)
        b.close()
        return {(n, role): (t, note) for n, role, t, note in r}, errs

    try:
        with sync_playwright() as p:
            by, errs = read(p)
            print('A)', by, errs)
            results.append(by.get(('Maya Homburger', 'piano'), ('', ''))[0] == '3 of 4 tracks' and by.get(('Percy Pursglove', 'double bass'), ('', ''))[0] == '3 of 4 tracks' and not errs)
            by, errs = read(p, off=['S381'])
            print('B)', by, errs)
            results.append(by.get(('Maya Homburger', 'piano'), ('', ''))[0] == '4 of 4 tracks' and not errs)
    finally:
        H.RULES_OFF = []
        H.REC_AC.clear()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_onetrack3200():
    """Credits Importer 3.200.0 (collected item Z-INSTSONETRACK, S382): "Song Two ( w Makigami )"; the credits
    "Makigami Koichi -harmonic overtone singing, jaw harp" and "Experimental highland bagpipes (David Watson), with guests Makigami Koichi
    vocal and jaw harp."; the quick switch S339 ("Instruments → release level") on.
    A) Makigami Koichi on track 2 only, all his instruments there – nothing on the release; "⑃ on the release …" greyed, its tooltip says why.
    B) One jaw harp, one voice (harmonic overtone singing) – no second jaw harp, no bare "vocal".
    C) S382 off: on the release by the quick switch (as until 3.199.0). (Two rows of one instrument: case guestdup3200 of t_entries.)"""
    TEXT = ('Makigami Koichi -harmonic overtone singing, jaw harp\n'
            'Experimental highland bagpipes (David Watson), with guests Makigami Koichi vocal and jaw harp.')
    H.attr(9201, 'jaw harp', 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    titles0 = list(H.TITLES)
    H.TITLES[1] = 'Song Two ( w Makigami )'
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    ROWS = """(() => [...document.querySelectorAll('section.dci-group')].flatMap(g => [...g.querySelectorAll('tr.dci-row')].map(tr => [
      (g.querySelector('.dci-gname strong').dataset.name || g.querySelector('.dci-gname strong').textContent.trim()), tr.querySelector('.dci-drole').dataset.raw.trim(),
      ((tr.querySelector('[data-act=level][aria-pressed=true]') || { dataset: {} }).dataset.level || ''),
      (tr.querySelector('[data-tcount]') || { textContent: '' }).textContent.trim()])))()"""
    BTN = """(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Makigami Koichi');
      const b = g && g.querySelector('[data-act=insts-set][data-insts=release]'); return b ? [b.disabled, b.title] : null; })()"""
    results = []

    def read(p, off=()):
        H.RULES_OFF = list(off)
        H.ENTRIES_VIEW = 'legacy'
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.evaluate("localStorage.setItem('dci-rules-off', JSON.stringify(['+S339'].concat(JSON.parse(localStorage.getItem('dci-rules-off') || '[]'))))")
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', TEXT)
        pg.click('[data-act=text-load]')
        H.wait_for(pg, f"{LOGS}.filter(x => /Import complete/.test(x)).length >= 2", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        r = [x for x in pg.evaluate(ROWS) if x[0] == 'Makigami Koichi']
        btn = pg.evaluate(BTN)
        b.close()
        return r, btn, errs

    try:
        with sync_playwright() as p:
            r, btn, errs = read(p)
            print('A/B)', r, btn, errs)
            results.append(bool(r) and all(x[2] == 'recording' and x[3] == '1 of 4 tracks' for x in r) and (btn is None or (btn[0] and 'one track only' in btn[1])))
            raws = sorted(x[1] for x in r)
            results.append(len([x for x in raws if 'jaw harp' in x]) == 1 and not any(x.startswith('vocal') for x in raws) and not errs)
            r, btn, errs = read(p, off=['S382', 'S537'])  # (3.225.0: S537 keeps a voice beside one instrument on its tracks too)
            print('C)', r, btn, errs)
            results.append(any(x[2] == 'release' for x in r) and not errs)
    finally:
        H.RULES_OFF = []
        H.TITLES[:] = titles0
        H.ENTRIES_VIEW = 'legacy'
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_poetics3203():
    """Credits Importer 3.203.0 (collected items Z-POETICS, Z-ALIASTYPO, Z-INSTLINK; rules S387–S390): the credits of "Poetics of Frø"
    (Bandcamp, pasted) – "Mats Gustafsson - fluteophone, piano", "Recorded, January 18, 2024, L’Auditori de Barcelona By Ferran Conangla",
    "Mastered, Mixed Ferran Conangla at FCM Studios,", "Photography : Gustafsson_Guy_(c)_Sabrina Richmann_Ruhrtriennale 2023",
    "Compact Disc (CD): cardboard gatefold sleeve"; MusicBrainz has Tonette with the alias "flutophone".
    A) Entries: Ferran Conangla (recorded, mastered, mixed by), Sabrina Richmann (photography), L’Auditori de Barcelona and FCM Studios;
       none of these lines "not recognized"; the package line left out; no date 2023 in the pool.
    B) "fluteophone": Tonette suggested at once, credited "fluteophone"; the question names the alias ("Tonette – alias “flutophone”").
    C) "↗" after Tonette and piano in the row (MusicBrainz's instrument page, new tab); ⚙ → Appearance "Links to MusicBrainz's
       instrument pages" off: none.
    D) The matrix of the entry: the chip "Tonette “fluteophone”" (no "?"), with its ↗."""
    TEXT = ('Mats Gustafsson - fluteophone, piano\n'
            'Recorded, January 18, 2024, L’Auditori de Barcelona By Ferran Conangla\n'
            'Mastered, Mixed Ferran Conangla at FCM Studios,\n'
            'Photography : Gustafsson_Guy_(c)_Sabrina Richmann_Ruhrtriennale 2023\n'
            'Compact Disc (CD): cardboard gatefold sleeve')
    H.attr(9301, 'Tonette', 14, 14, aliases=['flutophone'])
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    MATS = """(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Mats Gustafsson');
      return g ? [...g.querySelectorAll('tr.dci-row')].map(tr => [(tr.querySelector('[data-f=primary]') || {}).value || '', (tr.querySelector('[data-f=role-credit]') || {}).value || '',
        (tr.querySelector('.dci-instr-guess') || { textContent: '' }).textContent.replace(/\\s+/g, ' ').trim(),
        [...tr.querySelectorAll('a.dci-instlink')].map(a => a.href.split('/').pop())]) : null; })()"""
    results = []
    try:
        with sync_playwright() as p:
            H.ENTRIES_VIEW = 'legacy'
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
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            names = pg.evaluate("[...document.querySelectorAll('section.dci-group .dci-gname strong')].map(s => s.textContent.trim())")
            un = pg.evaluate("[...document.querySelectorAll('[data-el=unrec] li, .dci-unrec li')].map(li => li.textContent.trim().slice(0, 40))")
            page = pg.evaluate("document.getElementById('dci-overlay').textContent")
            pool = pg.evaluate(f"JSON.parse(localStorage.getItem('dci-date-pool:{H.REL}') || '[]').map(d => JSON.stringify(d.begin))")
            print('A)', names, '| nicht erkannt:', un, '| Pool:', pool)
            results.append(all(n in names for n in ('Ferran Conangla', 'Sabrina Richmann', 'FCM Studios')) and any('Auditori' in n for n in names)
                           and not any(w in ' '.join(un) for w in ('Recorded', 'Mastered', 'Photography', 'Compact Disc')) and 'cardboard gatefold sleeve' in page
                           and not any('2023' in x for x in pool))
            m = pg.evaluate(MATS)
            print('B/C)', m, '| Fehler:', errs)
            tone = [r for r in (m or []) if r[0] == 'Tonette']
            results.append(bool(tone) and tone[0][1] == 'fluteophone' and 'alias “flutophone”' in tone[0][2])
            results.append(bool(tone) and tone[0][3] == [H.ATTRS[9301]['gid']] or (bool(tone) and H.ATTRS[9301]['gid'] in tone[0][3]))
            H.open_settings(pg, 'appearance')
            pg.locator('[data-el=settings] [data-set=inst-links]').evaluate('b => b.click()')
            H.settle(pg, 300)
            off = pg.evaluate("document.querySelectorAll('section.dci-group a.dci-instlink').length")
            print('   Links aus:', off)
            results.append(off == 0 and not errs)
            b.close()
            # D) the matrix of the entry: the chip "Tonette “fluteophone”" without "?", its ▾ with the other answers
            H.ENTRIES_VIEW = 'matrix'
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
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            pg.click('.dci-head [data-act=view-toggle]')
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            chips = pg.evaluate("""(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Mats Gustafsson');
              return g ? [...g.querySelectorAll('.dci-em-chip')].map(c => [c.querySelector('.dci-em-chipname').textContent.replace(/\\s+/g, ' ').trim(), !!c.querySelector('.dci-em-chipq'), !!c.querySelector('a.dci-instlink')]) : null; })()""")
            print('D)', chips, errs)
            t = [c for c in (chips or []) if c[0].startswith('Tonette')]
            results.append(bool(t) and t[0][0] == 'Tonette “fluteophone”' and t[0][2] and not errs)
            b.close()
    finally:
        H.ENTRIES_VIEW = 'legacy'
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_wettuna3204():
    """Credits Importer 3.204.0 (collected item Z-WETTUNA, rules S392, S393): Wet Tuna's Bandcamp credits pasted – names and instruments in
    capitals, lists with "/", lines broken after "/", words of fantasy, a line about the Lagniappe Sessions.
    A) Every name with its instruments – ARP Odyssey and Korg synth as synthesizer, envelope filter and effectors as effects, amplified
       percussion and rhythm necklace as percussion, Synare as electronic drum set, space drums as drums (each credited as written);
       Coot's two percussion words one relationship ("⧉ amplified percussion, rhythm necklace").
    B) Left out: MULTIPLE INFINITIES, LOW END THEORY, VIBRATION (fantasy), the line about the lagniappe session (from 3.205.0 on, S394: the
       series "Lagniappe Sessions"); nothing "not recognized"."""
    TEXT = open(str(H.ROOT.parent / 'notes' / 'testdaten' / 'bandcamp-wettuna-eaud5.txt'), encoding='utf-8').read() if (H.ROOT.parent / 'notes' / 'testdaten' / 'bandcamp-wettuna-eaud5.txt').exists() else None
    TEXT = TEXT or ('digital version of our lagniappe session...much obliged aquarium drunkard xoxo ∞\n\n'
                    'MATT VALENTINE: GUITAR/VOCAL/EFFECTORS/ \nARP ODYSSEY/PERCUSSION/PROGRAMMING/ \nMULTIPLE INFINITIES \n\n'
                    'ERIKA ELDER: SYNTHESIZERS/VOCAL/ELECTRIC PIANO/ \nSPACE DRUMS/SYNARE/PERCUSSION \n\n'
                    'JIM BLISS: BASS/ENVELOPE FILTER/KORG SYNTH/ VOCAL/PERCUSSION/LOW END THEORY \n\n'
                    'COOT: CONGAS/AMPLIFIED PERCUSSION/RHYTHM NECKLACE/VIBRATION')
    for i, n in ((9311, 'effects'), (9312, 'percussion'), (9313, 'electric piano'), (9314, 'congas'), (9315, 'electronic drum set')):
        H.attr(i, n, 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    CHIPS = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(),
      [...g.querySelectorAll('.dci-em-chip .dci-em-chipname')].map(c => c.textContent.replace(/\\s+/g, ' ').trim())])))()"""
    results = []
    try:
        with sync_playwright() as p:
            H.ENTRIES_VIEW = 'matrix'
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
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            pg.click('.dci-head [data-act=view-toggle]')
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            ch = pg.evaluate(CHIPS)
            un = pg.evaluate("[...document.querySelectorAll('[data-el=unrec] li, .dci-unrec li')].map(li => li.textContent.trim().slice(0, 50))")
            page = pg.evaluate("document.getElementById('dci-overlay').textContent")
            for k, v in ch.items():
                print('A)', k, v)
            print('B) nicht erkannt:', un, '| Fehler:', errs)
            all_ = ' | '.join(' '.join(v) for v in ch.values())
            want = ['synthesizer “ARP Odyssey”', 'synthesizer “Korg synth”', 'effects “envelope filter”', 'effects “effectors”', 'electronic drum set “Synare”',
                    'drums (drum set) “space drums”']
            missing = [w for w in want if w.lower() not in all_.lower()]
            coot = ' '.join(next((v for k, v in ch.items() if k.lower() == 'coot'), []))
            print('   fehlt:', missing, '| Coot:', coot)
            results.append(not missing and 'amplified percussion, rhythm necklace' in coot.lower())
            results.append(not un and all(w in page for w in ('MULTIPLE INFINITIES', 'LOW END THEORY', 'VIBRATION', 'agniappe')) and not errs)
            b.close()
    finally:
        H.ENTRIES_VIEW = 'legacy'
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_bandtracks3183():
    """Credits Importer 3.183.0 (collected item Z-BANDTRACKS, S078): a release of the "Blue Shroud Collective" whose tracks 1 and 2 name single
    players (Maya Homburger; Maya Homburger & Barry Guy) and whose tracks 3 and 4 are credited to the band.
    A) Maya Homburger's piano on tracks 1–4 (named on 1 and 2, the band's tracks exclude nobody): all four – no narrowing; Barry
       Guy's bass on tracks 2, 3 and 4; Percy Pursglove's saxophone, named on no track, on all four as before.
    B) With the members of the band listed in the text (a heading "Blue Shroud Collective:" above Maya Homburger and Percy Pursglove), Barry Guy – not among
       them – stays on track 2 only."""
    BAND, MAYA, BARRY = H.uid('7b7b7b7b', 1), H.uid('7b7b7b7b', 2), H.uid('7b7b7b7b', 3)
    H.RELEASE_AC[:] = [(BAND, 'Blue Shroud Collective', 'Blue Shroud Collective', '')]
    H.TRACK_AC.update({0: [(MAYA, 'Maya Homburger')], 1: [(MAYA, 'Maya Homburger'), (BARRY, 'Barry Guy')], 2: [(BAND, 'Blue Shroud Collective')], 3: [(BAND, 'Blue Shroud Collective')]})
    TEXT = 'Maya Homburger - piano\nBarry Guy - double bass\nPercy Pursglove - saxophone'
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    ROWS = """(() => [...document.querySelectorAll('section.dci-group')].flatMap(g => [...g.querySelectorAll('tr.dci-row')].map(tr => [
      (g.querySelector('.dci-gname strong').dataset.name || g.querySelector('.dci-gname strong').textContent.trim()), tr.querySelector('.dci-drole').dataset.raw.trim(),
      (tr.querySelector('[data-tcount]') || { textContent: '' }).textContent.trim(),
      (tr.querySelector('.dci-tartracks') || { textContent: '' }).textContent.trim()])))()"""
    results = []

    def read(p, text):
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', text)
        pg.click('[data-act=text-load]')
        H.wait_for(pg, f"{LOGS}.filter(x => /Import complete/.test(x)).length >= 2", 60)
        H.settle(pg, 1500)
        r = pg.evaluate(ROWS)

        b.close()
        return {(n, role): (t, note) for n, role, t, note in r}, errs

    with sync_playwright() as p:
        by, errs = read(p, TEXT)
        print('A)', by, errs)
        results.append(by.get(('Maya Homburger', 'piano'), ('', ''))[0] == '4 of 4 tracks' and by.get(('Barry Guy', 'double bass'), ('', ''))[0] == '3 of 4 tracks'
                       and 'artist: 2–4' in by.get(('Barry Guy', 'double bass'), ('', ''))[1] and by.get(('Percy Pursglove', 'saxophone'), ('', ''))[0] == '4 of 4 tracks' and not errs)
        by, errs = read(p, 'Blue Shroud Collective:\nMaya Homburger - piano\nPercy Pursglove - saxophone\n\nBarry Guy - double bass')
        print('B)', by, errs)
        results.append(by.get(('Barry Guy', 'double bass'), ('', ''))[0] == '1 of 4 tracks' and 'artist: 2 (rule S078)' in by.get(('Barry Guy', 'double bass'), ('', ''))[1] and not errs)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_capscredit3191():
    """Credits Importer 3.191.0 (collected item Z-CAPSCREDIT, rule S341), in Node: a headline all in capitals is read for its credits
    through the names the text knows otherwise.
    A) "… WITH NEW LINER NOTES BY JASON WEISS IN CONVERSATION WITH JAMES QUINLAN" and, further down, "Thanks to Jason Weiss …": liner
       notes by Jason Weiss as a suggestion (promo); James Quinlan (a credit of the text) is not swallowed into the name.
    B) A name that stands nowhere else ("PHOTOS BY NOBODY KNOWN"): nothing read.
    C) Rule S341 off: nothing read from the headline."""
    import subprocess
    node = r"""
const off = process.argv[2] === 'off';
global.localStorage = { getItem: (k) => (off && k === 'dci-rules-off' ? JSON.stringify(['S341']) : null), setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const isRole = (phrase) => { const p = m.parseRoleNotation(phrase)[0]; if (!p || !p.base || /\d/.test(p.base)) return false; const r = m.mapRole(p.base, p.mods); return !!(r.rule && r.rule !== 'R096' && !r.fallback) || !!r.translated; };
const T = ['DON CHERRY - SUNRISE - LEGENDARY 1977 CONCERT WITH NEW LINER NOTES BY JASON WEISS IN CONVERSATION WITH JAMES QUINLAN\n\nConcert produced by James Quinlan\nPhotography by Keith Hodkinson\nThanks to Jason Weiss for his help.',
  'SUNRISE WITH LINER NOTES BY JASON WEISS AND PHOTOS BY NOBODY KNOWN\n\nDrums: Bob Drummer'];
console.log(JSON.stringify(T.map((x) => { const r = m.SOURCES.text.parse(x, { isRole, isCompanyRole: () => false, resolveTracks: () => null, resolveTitles: () => null });
  return (r.credits || []).map((c) => [c.who.name, c.role, !!c.promo]); })));
"""
    def run(arg):
        o = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), arg], capture_output=True, text=True)
        return json.loads(o.stdout) if o.returncode == 0 else o.stderr[-300:]
    on, off = run('on'), run('off')
    print('A/B)', on, '\nC)', off)
    results = [isinstance(on, list) and ['Jason Weiss', 'Liner Notes', True] in on[0] and not any('Quinlan' in c[0] and c[2] for c in on[0]) and len([c for c in on[0] if c[2]]) == 1,
               isinstance(on, list) and not any(c[2] for c in on[1]),
               isinstance(off, list) and not any(c[2] for c in off[0])]
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_prose2():
    """Review of 3.50.0 (collected item Z-PRO, S079; S059): what the sentence reader must not do.
    A) the words before "with" hold credits – "Highland bagpipes (David Watson), drums (Ann Lee), with guests …" keeps David Watson's
       bagpipes; "Recorded at Loft, Cologne by Jane Roe; drums (Ann Lee), with guests …" keeps the recording credit and the place;
    B) no place, event or make as a person: "Solo piano (Tokyo)", "(Live At The Village Vanguard)", "… and Fender Rhodes", "Gibson Les Paul
       guitar", "Jane Bass vocals" – not read (the line as before); "Highland bagpipes (tracks 1-2), …" no person "tracks 1-2";
    C) a guest not read – "… and Tim Berne" – nothing of the sentence (all or nothing);
    D) more forms of guests: "With special guests: Jane Roe (bass, vocals), John Doe (guitar)", "With guests Oliver Lake on saxophone",
       "Drums (Ann Lee) – with guests …";
    E) S059: Dutch IJ and names as "TJay" stay ("Rob IJzerman", "IJsbrand Kok", "TJay Smith"), "SHelley" → "Shelley"."""
    cases = ['Highland bagpipes (David Watson), drums (Ann Lee), with guests Bob Fay piano',
             'Recorded at Loft, Cologne by Jane Roe; drums (Ann Lee), with guests Bob Fay piano',
             'Solo piano (Tokyo), with guests Ann Lee drums', 'An evening of piano (Live At The Village Vanguard), with guests Ann Lee drums',
             'with guests John Doe piano and Fender Rhodes', 'A set with guests Gibson Les Paul guitar', 'With guest Jane Bass vocals',
             'Highland bagpipes (tracks 1-2), with guests Bob Fay piano',
             'A night with guests Jane Roe saxophone and Tim Berne',
             'With special guests: Jane Roe (bass, vocals), John Doe (guitar)', 'With guests Oliver Lake on saxophone', 'Drums (Ann Lee) – with guests Bob Fay piano',
             'Rob IJzerman - bass', 'IJsbrand Kok - piano', 'TJay Smith - drums', 'SHelley Hirsch - vocals']
    got = read([{'text': t} for t in cases])
    for c, g in zip(cases, got):
        print('  ', c[:50].ljust(50), '|', g and g['credits'], g and g['companies'], g and g['unrecognized'])
    if None in got:
        print('Ergebnis: FEHLER', [False])
        return
    names = lambda g: sorted(set(c[0] for c in g['credits']))
    ok = [['David Watson', 'Highland bagpipes'] in got[0]['credits'] and ['Ann Lee', 'drums'] in got[0]['credits'],
          ['Jane Roe', 'Recorded By'] in got[1]['credits'] and ['Loft', 'Recorded At'] in got[1]['companies'],
          all('Tokyo' not in names(g) and 'Fender' not in names(g) and 'Gibson Les Paul' not in names(g) and 'Jane' not in names(g)
              and not any(n.startswith('Live At') or n.startswith('tracks') for n in names(g)) for g in got[2:8]),
          got[8]['credits'] == [] and got[8]['unrecognized'],
          got[9]['credits'] == [['Jane Roe', 'bass [Guest]'], ['Jane Roe', 'vocals [Guest]'], ['John Doe', 'guitar [Guest]']]
          and got[10]['credits'] == [['Oliver Lake', 'saxophone [Guest]']] and got[11]['credits'] == [['Ann Lee', 'Drums'], ['Bob Fay', 'piano [Guest]']],
          [g['credits'][0][0] for g in got[12:]] == ['Rob IJzerman', 'IJsbrand Kok', 'TJay Smith', 'Shelley Hirsch']]
    ok = [bool(x) for x in ok]
    print('Ergebnis:', 'OK' if all(ok) else 'FEHLER', ok)


def case_loopsart3183():
    """Credits Importer 3.183.0 (collected items Z-LOOPSDRONES, Z-ARTWORKLINE, Z-BYBREAK, Z-NOCREDITTYPE; R128–R130, Q025–Q027, S316–S318).
    A) "Jane Roe: Drones and loops, piano": drones and loops are the instrument effects (a suggestion of their questions), not a drum
       machine and no unknown instrument.
    B) "Original artwork - Albert Irvin, COMET, 1988 / Screenprint with woodblock, …": an entry Albert Irvin with the role
       "Original artwork" (artwork suggested), no entry "Original artwork", no woodblock; the rest is left out.
    C) "All music composed and recorded by" / empty line / "Stefano Musso in Spring 2023.": Stefano Musso, Composed By and Recorded By.
    D) "Liner Notes [Spanish] - Lucía Martínez" (as Discogs writes it, pasted): the row asks nothing about "Spanish"."""
    H.attr(9301, 'effects', 14, 14)
    H.attr(9302, 'sampler', 14, 14)
    H.attr(9303, 'drum machine', 14, 14)
    H.attr(9304, 'wood block', 14, 14, aliases=['woodblock'])
    H.lt(9401, 'f8bd5f6f-0d4b-4d4b-9f3c-000000009401', 'artwork', 'artist', 'release', (1,))
    H.lt(9402, 'f8bd5f6f-0d4b-4d4b-9f3c-000000009402', 'illustration', 'artist', 'release', (1,))
    H.LTS[24]['attributes'] = {'1': {'min': 0, 'max': None}}   # liner notes as on MusicBrainz: "additional" (and "translator"), no task
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    TEXT = ('Jane Roe: Drones and loops, piano\n'
            'Original artwork - Albert Irvin, COMET, 1988 / Screenprint with woodblock, edition of 75, Advanced Graphics, London\n'
            'All music composed and recorded by\n\nStefano Musso in Spring 2023.\n'
            'Liner Notes [Spanish] - Lucía Martínez')
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    ROWS = """(() => [...document.querySelectorAll('section.dci-group')].flatMap(g => [...g.querySelectorAll('tr.dci-row')].map(tr => [
      (g.querySelector('.dci-gname strong').dataset.name || g.querySelector('.dci-gname strong').textContent.trim()), tr.querySelector('.dci-drole').dataset.raw.trim(),
      ((tr.querySelector('[data-f=primary]') || {}).value || ''), ((tr.querySelector('[data-f=roleCredit]') || {}).value || ''),
      ((tr.querySelector('[data-f=type]') || {}).selectedOptions || [{ textContent: '' }])[0].textContent.trim(),
      !!tr.querySelector('.dci-case-note'), !!tr.querySelector('.dci-typeask, [data-act=type-pick]')])))()"""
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
        H.wait_for(pg, f"{LOGS}.filter(x => /Import complete/.test(x)).length >= 2", 60)
        H.settle(pg, 1500)
        H.legacy_view(pg) if hasattr(H, 'legacy_view') else None
        r = pg.evaluate(ROWS)
        for x in r:
            print('  ', x)
        by = {(n, role): rest for n, role, *rest in r}
        names = {n for n, *_ in r}
        jr = {role.lower(): rest for (n, role), rest in by.items() if n == 'Jane Roe'}
        print('A)', jr)
        results.append(jr.get('drones', [''])[0] == 'effects' and jr.get('loops', [''])[0] == 'effects' and 'drum machine' not in [v[0] for v in jr.values()])
        print('B)', sorted(names))
        results.append('Albert Irvin' in names and 'Original artwork' not in names and not any('wood' in (v[0] or '') for v in by.values())
                       and by.get(('Albert Irvin', 'Original artwork By'), ['', '', ''])[2] == 'artwork')
        sm = sorted(role for (n, role) in by if n == 'Stefano Musso')
        print('C)', sm)
        results.append('Recorded By' in sm)   # (Composed By: in the works matrix)
        ln = [rest for (n, role), rest in by.items() if n == 'Lucía Martínez']
        print('D)', ln, errs)
        results.append(len(ln) == 1 and not ln[0][3] and not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_askroles3276():
    """Credits Importer 3.276.0 (proposals F-CHORUSHARP, F-EVI of review run 4; R134–R136, Q030–Q032). Discogs: Jane Roe "Chorus",
    John Doe "EVI", Mary Poe "Harp"; the release has the genre given (a text has no genres: the harp, not asked).
    A) Blues: "Chorus" background vocals (taken at once), choir vocals to choose; "EVI" a wind synthesizer credited "EVI", electronic
       instruments and other instruments to choose; "Harp" stays the harp and asks: the harp or a harmonica.
    B) The answers: choir vocals; other instruments credited "EVI"; a harmonica credited "harp".
    C) Classical: "Harp" is the harp, not asked. D) The questions off (Q030–Q032): background vocals, a wind synthesizer, the harp – no question."""
    for i, n, root in [(9311, 'choir vocals', 3), (9312, 'wind synthesizer', 14), (9313, 'electronic instruments', 14), (9314, 'other instruments', 14),
                       (9315, 'harp', 14), (9316, 'harmonica', 14)]:
        H.attr(i, n, root, root)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    orig = H.discogs_release
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    ROWS = """(() => Object.fromEntries([...document.querySelectorAll('section.dci-group')].flatMap(g => [...g.querySelectorAll('tr.dci-row')].map(tr => [
      tr.querySelector('.dci-drole').dataset.raw.trim().toLowerCase(), [((tr.querySelector('[data-f=primary]') || {}).value || ''), ((tr.querySelector('[data-f=role-credit]') || {}).value || ''),
      ((tr.querySelector('[data-f=type]') || {}).selectedOptions || [{ textContent: '' }])[0].textContent.trim(),
      [...tr.querySelectorAll('[data-act=type-pick]')].map(b => b.textContent.replace(/\\s+/g, ' ').trim().replace(/ ?[★✓].*$/, ''))]])).filter(([k]) => ['chorus', 'evi', 'harp'].includes(k))))()"""
    PICK = """([role, n]) => { const tr = [...document.querySelectorAll('tr.dci-row')].find(t => t.querySelector('.dci-drole').dataset.raw.trim().toLowerCase() === role);
      const b = tr && tr.querySelector(`[data-act=type-pick][data-opt="${n}"]`); if (b) b.click(); return !!b; }"""
    results = []

    def run(p, genre, off=()):
        def dg():
            d = orig()
            d['genres'], d['styles'] = [genre], []
            d['extraartists'] += [{'name': n, 'anv': '', 'role': r, 'tracks': '', 'id': 93760 + k, 'join': ''}
                                  for k, (n, r) in enumerate([('Jane Roe', 'Chorus'), ('John Doe', 'EVI'), ('Mary Poe', 'Harp')])]
            return d
        H.discogs_release = dg
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        H.RULES_OFF = list(off)
        try:
            pg, errs = H.open_mb_edit(ctx, companion=False)
        finally:
            H.RULES_OFF = []
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, f"{LOGS}.filter(x => /Import complete/.test(x)).length >= 1", 60)
        pg.evaluate("document.querySelectorAll('section.dci-group [data-act=row-open]').forEach(b => b.click())")
        H.wait_still(pg, "document.body.innerHTML", 10, 300)
        return b, pg, errs

    try:
        H.ENTRIES_VIEW = 'legacy'
        with sync_playwright() as p:
            b, pg, errs = run(p, 'Blues')
            a = pg.evaluate(ROWS)
            print('A)', a, errs)
            results.append(a.get('chorus', [''])[0] == 'background vocals' and [x.split(' (')[0].replace(' suggested', '') for x in a['chorus'][3]] == ['background vocals', 'choir vocals']
                           and a.get('evi', ['', ''])[:2] == ['wind synthesizer', 'EVI'] and [x.split(' (')[0] for x in a['evi'][3]] == ['wind synthesizer', 'electronic instruments', 'other instruments']
                           and a.get('harp', ['', ''])[:2] == ['harp', ''] and [x.split(' (')[0] for x in a['harp'][3]] == ['harp', 'harmonica'] and not errs)
            ok = [pg.evaluate(PICK, ['chorus', 1]), pg.evaluate(PICK, ['evi', 2]), pg.evaluate(PICK, ['harp', 1])]
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            b1 = pg.evaluate(ROWS)
            print('B)', ok, b1, errs)
            results.append(all(ok) and b1['chorus'][0] == 'choir vocals' and b1['evi'][:2] == ['other instruments', 'EVI'] and b1['harp'][:2] == ['harmonica', 'harp'] and not errs)
            b.close()
            b, pg, errs = run(p, 'Classical')
            c = pg.evaluate(ROWS)
            print('C)', c.get('harp'), errs)
            results.append(c.get('harp', ['', '', '', ['x']])[0] == 'harp' and c['harp'][3] == [] and not errs)
            b.close()
            b, pg, errs = run(p, 'Blues', off=('Q030', 'Q031', 'Q032'))
            d = pg.evaluate(ROWS)
            print('D)', d, errs)
            results.append(d.get('chorus', [''])[0] == 'background vocals' and d.get('evi', ['', ''])[:2] == ['wind synthesizer', 'EVI'] and d.get('harp', [''])[0] == 'harp'
                           and not any(v[3] for v in d.values()) and not errs)
            b.close()
    finally:
        H.discogs_release = orig
        for i in range(9311, 9317):
            H.ATTRS.pop(i, None)
        H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_drumword3286():
    """Credits Importer 3.286.0 (collected items F-DRUMWORD, F-FIRSTWORDINST, F-WASP; R138, Q033, S743). Discogs: Jane Roe "Wanking
    Monkey Drum", "Talking Drum", "Tribal Drums", "Live Drums"; John Doe "Shakuhachi Flute", "Wasp". MusicBrainz has talking drum,
    membranophone, shakuhachi (an end-blown flute, a flute in the instruments' tree), flute, synthesizer.
    A) "Wanking Monkey Drum" and "Tribal Drums": membranophone, credited as written, with the question (membranophone | drums); "Talking
       Drum": MusicBrainz's talking drum, no credit, no question; "Live Drums": the drum set as before; "Shakuhachi Flute": the
       shakuhachi credited "shakuhachi flute"; "Wasp": a synthesizer credited "Wasp".
    B) The question answered "drums (drum set)": the drum set credited "wanking monkey drum".
    C) R138 and S743 off: the drum set for both drums, the flute for the shakuhachi (as until 3.285.0).
    D) (review) A name that ends in "Drum" or "Drums" is a name: a pasted text "Bob Drum - drums" / "Bass – John Drums" – Bob Drum plays
       the drums, John Drums the bass (the first draft read "Bob Drum" as a drum and "- drums" as the name)."""
    import copy
    attrs0 = copy.deepcopy(H.ATTRS)
    linked0 = copy.deepcopy(H.LINKED.get('link_attribute_type'))
    for i, n in [(9331, 'talking drum'), (9332, 'membranophone'), (9333, 'shakuhachi'), (9334, 'end-blown flute'), (9335, 'flute')]:
        H.attr(i, n, 14, 14)
    H.ITREE_EDGES[:] = [(9335, 9334), (9334, 9333)]
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    orig = H.discogs_release
    WORDS = ['wanking monkey drum', 'talking drum', 'tribal drums', 'live drums', 'shakuhachi flute', 'wasp']
    ROWS = """(words) => Object.fromEntries([...document.querySelectorAll('section.dci-group')].flatMap(g => [...g.querySelectorAll('tr.dci-row')].map(tr => [
      tr.querySelector('.dci-drole').dataset.raw.trim().toLowerCase(), [((tr.querySelector('[data-f=primary]') || {}).value || ''), ((tr.querySelector('[data-f=role-credit]') || {}).value || ''),
      [...tr.querySelectorAll('[data-act=type-pick]')].map(b => b.textContent.replace(/\\s+/g, ' ').trim().replace(/ ?[★✓].*$/, '').split(' (credited')[0].replace(' suggested', ''))]])).filter(([k]) => words.includes(k)))"""
    PICK = """([role, n]) => { const tr = [...document.querySelectorAll('tr.dci-row')].find(t => t.querySelector('.dci-drole').dataset.raw.trim().toLowerCase() === role);
      const b = tr && tr.querySelector(`[data-act=type-pick][data-opt="${n}"]`); if (b) b.click(); return !!b; }"""
    results = []

    def run(p, off=()):
        def dg():
            d = orig()
            d['extraartists'] += [{'name': n, 'anv': '', 'role': r, 'tracks': '', 'id': 93860 + k, 'join': ''}
                                  for k, (n, r) in enumerate([('Jane Roe', 'Wanking Monkey Drum, Talking Drum, Tribal Drums, Live Drums'), ('John Doe', 'Shakuhachi Flute, Wasp')])]
            return d
        H.discogs_release = dg
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        H.RULES_OFF = list(off)
        try:
            pg, errs = H.open_mb_edit(ctx, companion=False)
        finally:
            H.RULES_OFF = []
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        pg.evaluate("document.querySelectorAll('section.dci-group [data-act=row-open]').forEach(b => b.click())")
        H.wait_still(pg, "document.body.innerHTML", 10, 300)
        return b, pg, errs
    try:
        H.ENTRIES_VIEW = 'legacy'
        with sync_playwright() as p:
            b, pg, errs = run(p)
            a = pg.evaluate(ROWS, WORDS)
            print('A)', a, errs)
            Q = ['membranophone', 'drums (drum set)']
            results.append(a.get('wanking monkey drum') == ['membranophone', 'wanking monkey drum', Q] and a.get('tribal drums') == ['membranophone', 'tribal drums', Q]
                           and a.get('talking drum') == ['talking drum', '', []] and a.get('live drums', [''])[0] == 'drums (drum set)' and a['live drums'][2] == []
                           and a.get('shakuhachi flute') == ['shakuhachi', 'shakuhachi flute', []] and a.get('wasp') == ['synthesizer', 'Wasp', []] and not errs)
            ok = pg.evaluate(PICK, ['wanking monkey drum', 1])
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            b1 = pg.evaluate(ROWS, WORDS)
            print('B)', ok, b1.get('wanking monkey drum'), errs)
            results.append(ok and b1['wanking monkey drum'][:2] == ['drums (drum set)', 'wanking monkey drum'] and not errs)
            b.close()
            b, pg, errs = run(p, off=('R138', 'S743'))
            c = pg.evaluate(ROWS, WORDS)
            print('C)', c, errs)
            results.append(c.get('wanking monkey drum', [''])[0] == 'drums (drum set)' and c.get('tribal drums', [''])[0] == 'drums (drum set)'
                           and c.get('shakuhachi flute', [''])[0] == 'flute' and not any(v[2] for v in c.values()) and not errs)
            b.close()
            # D)
            H.discogs_release = orig
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            pg, errs = H.open_mb_edit(H.new_context(b), companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.src_menu(pg, 'text-open')
            pg.fill('[data-f=text-src]', "Bob Drum - drums\nBass – John Drums")
            pg.click('[data-act=text-load]')
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            d = pg.evaluate("""[...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(),
              [...g.querySelectorAll('.dci-drole')].map(x => x.dataset.raw.trim())])""")
            unrec = pg.evaluate("[...document.querySelectorAll('.dci-unrec li')].map(l => l.textContent.trim())")
            print('D)', d, unrec, errs)
            results.append(sorted(x for x in d if x[1]) == [['Bob Drum', ['drums']], ['John Drums', ['Bass']]] and not unrec and not errs)
            b.close()
    finally:
        H.discogs_release = orig
        H.ATTRS.clear()
        H.ATTRS.update(attrs0)
        H.LINKED['link_attribute_type'] = linked0
        H.ITREE_EDGES.clear()
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_small3286():
    """Credits Importer 3.286.0 (collected items F-DOTCOMMA, F-NAMECASE, F-FINALMIX, F-ARTWORKCOLON, F-TITLESBY, F-ZWSP, F-TRACKLISTHEAD;
    rules S742, S744 – S749), read by the reader inside the dashboard's page (the release has "Song One" … "Song Four").
    A) "Fred Laird - guitar, melodica. organ, voice": melodica and organ, two roles (S742).
    B) "PStan Batcow - organ" with "PStan Batcow plays …" below: the name as written twice stays (S744); "SHelley Smith - organ" (once):
       "Shelley Smith" as before.
    C) "All tracks final mix by Lost Harbours and mastered by Jane Doe.": the mix and the mastering (S745).
    D) "Artwork: Photography and Art created by Katie O’Neill": photography and art by her (S746).
    E) "Artwork by Eric Quach; titles by Aidan Girt": the artwork; "titles by Aidan Girt" left out as "titlesBy", nothing unrecognized (S747).
    F) "… and producer James Quinlan" with two zero-width spaces after the name and "Concert produced by James Quinlan": one name (S748).
    G) "Tracklist" / "1. Song One 23.11", "Side 1" / "Song Two 16.38", "Track list:" / "Something Else 6.14": all left out, nothing
       unrecognized (S749).
    H) The rules off: A one role "melodica. organ", B "Pstan Batcow", C no mix, D and G unrecognized lines, E the whole line
       unrecognized, F two names."""
    import copy
    main0 = H.MAIN
    attrs0 = copy.deepcopy(H.ATTRS)
    linked0 = copy.deepcopy(H.LINKED.get('link_attribute_type'))
    for i, n in enumerate(['melodica', 'organ']):
        H.attr(9340 + i, n, 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.MAIN = H.MAIN.replace('  function sourceContext() {', '  window.__dci = { get SOURCES() { return SOURCES; }, ctx: () => sourceContext() };\n  function sourceContext() {', 1)
    READ = """(text) => { const r = window.__dci.SOURCES.text.toRelease({ text }, window.__dci.ctx());
      return { c: r.credits.map(c => [c.who.name, c.role]), un: r.unrecognized.length, ign: r.ignored.map(x => [x.text, x.why]) }; }"""
    T = {
        'a': 'Fred Laird - guitar, melodica. organ, voice',
        'b': 'PStan Batcow - organ\nSHelley Smith - organ\n\nPStan Batcow plays on the title track.',
        'c': 'All tracks final mix by Lost Harbours and mastered by Jane Doe.',
        'd': 'Artwork: Photography and Art created by Katie O’Neill',
        'e': 'Artwork by Eric Quach; titles by Aidan Girt',
        'f': 'Licensed by the Estate and producer James Quinlan\u200b\u200b.\nConcert produced by James Quinlan',
        'g': 'Tracklist\n1. Song One 23.11\n\nSide 1\nSong Two 16.38\n\nTrack list:\nSomething Else 6.14',
    }
    results = []

    def read(p, off=()):
        H.RULES_OFF = list(off)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            return {k: pg.evaluate(READ, v) for k, v in T.items()}, errs
        finally:
            b.close()
            H.RULES_OFF = []
    try:
        with sync_playwright() as p:
            r, errs = read(p)
            for k in 'abcdefg':
                print(k.upper() + ')', r[k])
            names = lambda k: [x[0] for x in r[k]['c']]  # noqa: E731
            results.append(r['a']['c'] == [['Fred Laird', 'guitar'], ['Fred Laird', 'melodica'], ['Fred Laird', 'organ'], ['Fred Laird', 'voice']])
            results.append(names('b') == ['PStan Batcow', 'Shelley Smith'])
            results.append(r['c']['c'] == [['Lost Harbours', 'Mixed By'], ['Jane Doe', 'Mastered By']] and not r['c']['un'])
            results.append(r['d']['c'] == [['Katie O’Neill', 'Photography By'], ['Katie O’Neill', 'Art']] and not r['d']['un'])
            results.append(r['e']['c'] == [['Eric Quach', 'Artwork By']] and ['titles by Aidan Girt', 'titlesBy'] in r['e']['ign'] and not r['e']['un'])
            results.append(set(names('f')) == {'James Quinlan'})
            results.append(not r['g']['un'] and not r['g']['c'] and sorted(w for _t, w in r['g']['ign']) == ['heading', 'heading', 'heading', 'scantrack', 'scantrack', 'scantrack'] and not errs)
            o, errs = read(p, ['S742', 'S744', 'S745', 'S746', 'S747', 'S748', 'S749'])
            print('H)', o['a']['c'], [x[0] for x in o['b']['c']], o['c']['c'], o['d']['un'], o['e']['un'], sorted(set(x[0] for x in o['f']['c'])), o['g']['un'], errs)
            results.append(['Fred Laird', 'melodica. organ'] in o['a']['c'] and o['b']['c'][0][0] == 'Pstan Batcow' and o['c']['c'] == [['Jane Doe', 'Mastered By']]
                           and o['d']['un'] == 1 and o['e']['un'] == 1 and len(set(x[0] for x in o['f']['c'])) == 2 and o['g']['un'] >= 2 and not errs)
    finally:
        H.MAIN = main0
        H.ATTRS.clear()
        H.ATTRS.update(attrs0)
        H.LINKED['link_attribute_type'] = linked0
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_samerole3188():
    """Credits Importer 3.188.0 (collected item Z-SAMEROLECREDIT; rule S325): "Drum Guy: Drones and loops" – both the instrument effects.
    MusicBrainz takes an instrument of a person once per target, so the two are one relationship.
    A) The chips of the two rows say so: "⧉ “drones and loops”" (the role credit the relationship is staged with).
    B) Staged: one relationship per recording, effects credited "drones and loops" (the source's own joining, not "drones, loops")."""
    H.attr(9301, 'effects', 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    results = []
    try:
        with sync_playwright() as p:
            H.ENTRIES_VIEW = 'matrix'
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.src_menu(pg, 'text-open')
            pg.fill('[data-f=text-src]', 'Drum Guy: Drones and loops')
            pg.click('[data-act=text-load]')
            H.wait_for(pg, f"{LOGS}.filter(x => /Import complete/.test(x)).length >= 2", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            # (the compact view of the entry: its chips)
            pg.evaluate("(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => /Drum Guy/.test(x.querySelector('.dci-gname strong').textContent)); const f = g && g.querySelector('[data-act=group-fold][aria-expanded=true]'); if (f) f.click(); })()")
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            chips = pg.evaluate("[...document.querySelectorAll('.dci-em-chipjoin')].map(x => x.textContent.trim())")
            print('A)', chips)
            results.append(len(chips) == 2 and all('drones and loops' in c for c in chips))
            H.stage_click(pg, least=2500)
            added = pg.evaluate("""MB.relationshipEditor.state.added.filter((r) => (r.entity0 || {}).name === 'Drum Guy').map((r) => ((r.attributes && r.attributes.__tree) || [])
              .map((x) => (x.typeName || x.type.name) + (x.credited_as ? ' [' + x.credited_as + ']' : '')).sort().join(', '))""")
            print('B)', added, '| Fehler:', errs)
            results.append(added == ['effects [drones and loops]'] * 4 and not errs)
            b.close()
    finally:
        H.ENTRIES_VIEW = 'legacy'
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_edition3187():
    """Credits Importer 3.187.0 (collected items Z-BCPROMO, Z-BCCONDITION, Z-BCEDITION, Z-LINERNOTE, Z-FORLABEL, Z-TITLEGUEST, Z-HONORARY;
    rules S320–S323).
    A) A pasted text of an edition: several people in one line are a person each; "Mastered by David Hachour Colorsound Studio, Paris"
       is the engineer and the studio; "Mandala (Front cover) by Moki Cherry courtesy of …" is Moki Cherry; "Liner Note translation:
       Sarah Claman"; "Produced by Lucía Martínez for Fundacja Słuchaj" is the producer and the label – no entry "Glen Moore: Bass",
       "Paris" or "Lucía Martínez for Fundacja Słuchaj".
    B) The name of the edition, "CD, wrapped as new", "Special price!!!!!! …" and the selling points are left out, not "not recognized".
    C) The credits only the selling points name (Keith Hodkinson, Jason Weiss) are suggestions on Skip; "Take all from descriptions"
       takes both.
    D) The title "Song Two ( w Makigami )": Makigami Koichi's jaw harp on track 2 only, the row says why (S322).
    E) Discogs "Producer [Honorary]": producer on the release, credited "honorary producer"."""
    TEXT = ('Artist - Title - Deluxe 2-LP set with Gatefold sleeve\n'
            'CD, wrapped as new\n'
            'Special price!!!!!! Three excellent duos !!!!!!\n'
            '- Legendary performance officially released for the 1st time\n'
            '- unseen concert pictures by Keith Hodkinson\n'
            '- Original artwork featuring new liner notes by Jason Weiss in conversation with James Quinlan\n'
            'Glen Moore: Bass - Paul McCandless: Piano - Ralph Towner: Guitar\n'
            'Mastered by David Hachour Colorsound Studio, Paris\n'
            'Mandala (Front cover) by Moki Cherry courtesy of the Moki Cherry Estate\n'
            'Liner Note translation: Sarah Claman\n'
            'Produced by Lucía Martínez for Fundacja Słuchaj\n'
            'Makigami Koichi: jaw harp')
    H.attr(9201, 'jaw harp', 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    titles0 = list(H.TITLES)
    H.TITLES[1] = 'Song Two ( w Makigami )'
    orig = H.discogs_release
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    ROWS = """(() => [...document.querySelectorAll('section.dci-group')].flatMap(g => [...g.querySelectorAll('tr.dci-row')].map(tr => [
      (g.querySelector('.dci-gname strong').dataset.name || g.querySelector('.dci-gname strong').textContent.trim()), tr.querySelector('.dci-drole').dataset.raw.trim(),
      ((tr.querySelector('[data-act=level][aria-pressed=true]') || { dataset: {} }).dataset.level || ''), ((tr.querySelector('[data-f=roleCredit]') || {}).value || ''),
      (tr.querySelector('[data-tcount]') || { textContent: '' }).textContent.trim(), (tr.querySelector('.dci-tartracks') || { textContent: '' }).textContent.trim()])))()"""
    results = []
    try:
        with sync_playwright() as p:
            H.ENTRIES_VIEW = 'legacy'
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
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            r = pg.evaluate(ROWS)
            names = {x[0] for x in r}
            print('A)', sorted(names))
            results.append({'Glen Moore', 'Paul McCandless', 'Ralph Towner', 'David Hachour', 'Moki Cherry', 'Sarah Claman', 'Lucía Martínez', 'Colorsound Studio', 'Fundacja Słuchaj'} <= names
                           and not ({'Glen Moore: Bass', 'Paris', 'Lucía Martínez for Fundacja Słuchaj', 'David Hachour Colorsound Studio'} & names))
            page = pg.evaluate("document.getElementById('dci-overlay').textContent")
            un = pg.evaluate("[...document.querySelectorAll('[data-el=unrec] li, .dci-unrec li')].map(li => li.textContent.trim().slice(0, 60))")
            left = [w for w in ('wrapped as new', 'Special price', 'Legendary performance', 'Deluxe 2-LP set') if w in page]
            print('B) ausgelassen genannt:', left, '| nicht erkannt:', un)
            results.append(len(left) == 4 and not any(w in ' '.join(un) for w in ('wrapped', 'Special price', 'Legendary', 'Deluxe')))
            by = {x[0]: x for x in r}
            held = pg.evaluate("[...document.querySelectorAll('[data-el=uncr][data-promo]')].map(n => [n.closest('section').querySelector('.dci-gname strong').textContent.trim(), !!n.querySelector('[data-act=promo-all]')])")
            print('C) Vorschläge:', held, '| Ebenen:', by.get('Keith Hodkinson', [0, 0, ''])[2], by.get('Jason Weiss', [0, 0, ''])[2])
            ok_c = sorted(h[0] for h in held) == ['Jason Weiss', 'Keith Hodkinson'] and all(h[1] for h in held) and by['Keith Hodkinson'][2] == 'skip' and by['Jason Weiss'][2] == 'skip'
            pg.click('[data-act=promo-all]')
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            by2 = {x[0]: x for x in pg.evaluate(ROWS)}
            print('   nach „Take all from descriptions“:', by2['Keith Hodkinson'][2], by2['Jason Weiss'][2], '| Hinweise übrig:', pg.locator('[data-el=uncr][data-promo]').count())
            results.append(ok_c and by2['Keith Hodkinson'][2] != 'skip' and by2['Jason Weiss'][2] != 'skip' and pg.locator('[data-el=uncr][data-promo]').count() == 0)
            mk = by.get('Makigami Koichi')
            print('D)', mk, '| Fehler:', errs)
            results.append(bool(mk) and mk[4] == '1 of 4 tracks' and 'S322' in mk[5] and not errs)
            b.close()

            def rel():
                d = orig()
                d['extraartists'] = [{'name': 'Benne Vischer', 'anv': '', 'role': 'Producer [Honorary]', 'tracks': '', 'id': 3391, 'join': ''}]
                return d
            H.ARTISTS[3391] = (H.uid('dddddddd', 3391), 'Benne Vischer')
            H.discogs_release = rel
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, f"{LOGS}.some(x => /Import complete/.test(x))", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            bv = [x for x in pg.evaluate(ROWS) if x[0] == 'Benne Vischer']
            note = pg.evaluate("(() => { const g = [...document.querySelectorAll('section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === 'Benne Vischer'); return g ? g.textContent.includes('honorary producer') : false; })()")
            print('E)', bv, '| „honorary producer“ im Eintrag:', note, '| Fehler:', errs)
            results.append(len(bv) == 1 and bv[0][2] == 'release' and note and not errs)
            b.close()
    finally:
        H.TITLES[:] = titles0
        H.discogs_release = orig
        H.ENTRIES_VIEW = 'legacy'
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_srcbtn3184():
    """Credits Importer 3.184.0 (collected item Z-SRCTABBTN), 3.186.0 (Z-SRCARROW): "+ ↗", a small field right beside "Import credits …"
    in the page bar (before "… from cover art"), opens the dashboard and with it the source of the import (without the companion: a new
    tab), and says so in the bar."""
    results = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        txt = pg.locator('#dci-open-src').inner_text()
        order = pg.evaluate("[...document.querySelectorAll('#dci-launcher > button')].slice(0, 3).map(b => b.id)")
        width = pg.evaluate("[document.getElementById('dci-open-src').getBoundingClientRect().width, document.getElementById('dci-open').getBoundingClientRect().width]")
        pg.evaluate("window.__o = []; window.open = (u) => { window.__o.push(u); return null; }")
        pg.evaluate("document.getElementById('dci-open-src').click()")
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.settle(pg, 500)
        # ((3.238.0, S590) opened when the import has chosen its source – in a background tab by GM_openInTab where there is one)
        opened = [u for u in pg.evaluate("window.__o.concat((window.__gmTabs || []).map(t => t[0]))") if u]
        shown = pg.evaluate("(() => { const o = document.getElementById('dci-overlay'); return !!o && !o.hidden; })()")
        print('A)', txt, '|', order, '|', width, '|', opened, '| Dashboard offen:', shown, '|', errs)
        results.append(txt.strip() == '+ ↗' and order == ['dci-open', 'dci-open-src', 'dci-open-ocr'] and width[0] < width[1] / 2)
        results.append(len(opened) == 1 and 'discogs.com' in opened[0] and shown and not errs)
        # with the dashboard open: only the tab
        pg.evaluate("window.__o = []; document.getElementById('dci-open-src').click()")
        H.settle(pg, 500)
        again = [u for u in pg.evaluate("window.__o") if u]
        status = pg.locator('#dci-launch-status').inner_text()
        shown2 = pg.evaluate("(() => { const o = document.getElementById('dci-overlay'); return !!o && !o.hidden; })()")
        print('B)', again, '|', status, '| Dashboard offen:', shown2)
        results.append(len(again) == 1 and 'discogs.com' in status and shown2)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_trackartists2():
    """Review of 3.50.0 (collected item Z-TAR, S078).
    A) Not for other roles: Ayako Koichi's recording (an engineer) stays on all tracks, her jaw harp on track 3.
    B) Tracks changed by hand stay when S078 is switched off (Makigami Koichi's jaw harp on track 2 only); the other rows go back to all.
    C) Linked and staged: the edit note says where the tracks come from ("Tracks from the artist credits of the tracks in MusicBrainz:
       Ayako Koichi (jaw harp): 3")."""
    WATSON, MAKIGAMI, AYAKO = H.uid('7a7a7a7a', 1), H.uid('7a7a7a7a', 2), H.uid('7a7a7a7a', 3)
    H.TRACK_AC.update({0: [(WATSON, 'David Watson')], 1: [(WATSON, 'David Watson'), (MAKIGAMI, 'Makigami Koichi')],
                       2: [(WATSON, 'David Watson'), (AYAKO, 'Ayako Koichi')], 3: [(WATSON, 'David Watson'), (MAKIGAMI, 'Makigami Koichi')]})
    H.attr(9201, 'jaw harp', 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.ARTISTS[9303] = (AYAKO, 'Ayako Koichi')  # (her entity for the relationship editor)
    TEXT = 'Makigami Koichi -jaw harp\nAyako Koichi -jaw harp, recording'
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    ROWS = """(() => [...document.querySelectorAll('section.dci-group')].flatMap(g => [...g.querySelectorAll('tr.dci-row')].map(tr => [
      (g.querySelector('.dci-gname strong').dataset.name || g.querySelector('.dci-gname strong').textContent.trim()), tr.querySelector('.dci-drole').dataset.raw.trim(),
      (tr.querySelector('[data-tcount]') || { textContent: '' }).textContent.trim(), (tr.querySelector('.dci-tartracks') || { textContent: '' }).textContent.trim(), tr.dataset.row])))()"""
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
        H.wait_for(pg, f"{LOGS}.filter(x => /Import complete/.test(x)).length >= 2", 60)
        H.settle(pg, 1500)
        r = pg.evaluate(ROWS)
        print('A)', [x[:4] for x in r])
        by = {(x[0], x[1]): x for x in r}
        results.append(by[('Ayako Koichi', 'recording')][2] == '4 of 4 tracks' and by[('Ayako Koichi', 'jaw harp')][2] == '1 of 4 tracks'
                       and by[('Makigami Koichi', 'jaw harp')][2] == '2 of 4 tracks')
        rid = by[('Makigami Koichi', 'jaw harp')][4]
        pg.click(f'tr[data-row="{rid}"] [data-act=tracks-toggle]'); H.settle(pg, 200)
        pg.click(f'tr[data-tracksrow="{rid}"] input[data-f=track][data-i="3"]'); H.settle(pg, 300)
        pg.click('[data-act=rules]'); H.settle(pg, 300)
        box = '#dci-rules [data-rf=tables] [data-rule-on=S078]'
        pg.locator(box).scroll_into_view_if_needed()
        pg.uncheck(box); H.settle(pg, 800)
        r2 = {(x[0], x[1]): x for x in pg.evaluate(ROWS)}
        print('B)', [x[:4] for x in r2.values()])
        results.append(r2[('Makigami Koichi', 'jaw harp')][2] == '1 of 4 tracks' and r2[('Ayako Koichi', 'jaw harp')][2] == '4 of 4 tracks'
                       and not any(x[3] for x in r2.values()))
        pg.check(box); H.settle(pg, 800)
        pg.keyboard.press('Escape'); H.settle(pg, 200)
        pg.evaluate("document.querySelectorAll('#dci-rules [data-act=rules-close], #dci-rules .dci-close').forEach(b => b.click())")
        H.settle(pg, 300)
        pg.evaluate("""[...document.querySelectorAll('section.dci-group')].filter(g => /Ayako/.test(g.textContent)).forEach(g => { const b = g.querySelector('[data-act=name-use]'); if (b) b.click(); })""")
        H.settle(pg, 2500)
        H.stage_click(pg, least=3500)
        pg.evaluate("document.querySelectorAll('.dci-subdlg button').forEach(b => { if (/^no$|nein|not now/i.test(b.textContent.trim())) b.click(); })")
        H.settle(pg, 800)
        note = pg.evaluate("(document.getElementById('edit-note-text') || { value: '' }).value")
        line = [ln for ln in note.split('\n') if 'artist credits of the tracks' in ln]
        print('C)', line)
        results.append(line == ['Tracks from the artist credits of the tracks in MusicBrainz: Ayako Koichi (jaw harp): 3.'])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_placecredit():
    """Credits Importer 3.51.0 (collected item Z-PCR, S080; Q-gd): the "credited as" of a place or label linked to MusicBrainz, in Node
    (sourceCreditFor): "Sound Development Studio, Zürich" for MusicBrainz's "Sound Development Studio" – none (before: the whole name);
    "Sound Development Studios, Zürich" with the area Zürich – "Sound Development Studios"; "Studio, Zürich" for "Studio Zürich" – kept
    (the town is part of MusicBrainz's name); "Loft, Cologne, Germany" for "Loft" – none; another name ("Other Name") – kept whole.
    Review of 3.51.0: no legal form, "Jr.", room or single letter is an area ("Blue Note, Inc.", "Power Station, Studio A", "Sammy Davis,
    Jr.", "Studio A, B, C" kept); a venue named after its town ("Sydney Opera House, Sydney") – none; "Loft, Cologne (DE)" – none; a
    comma at the end ("Studio X,") – none; an artist (no company: "Davis, Sammy") untouched."""
    js = subprocess.run(['node', '-e', """
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const c = (name, mb, area) => m.sourceCreditFor({}, { company: true, name, mbName: mb, area });
const r = (name, mb) => m.sourceCreditFor({}, { company: false, name, mbName: mb });
console.log(JSON.stringify([c('Sound Development Studio, Zürich', 'Sound Development Studio'), c('Sound Development Studios, Zürich', 'Sound Development Studio', 'Zürich'),
  c('Studio, Zürich', 'Studio Zürich'), c('Loft, Cologne, Germany', 'Loft'), c('Sound Development Studio, Zürich', 'Other Name'),
  c('Blue Note, Inc.', 'Blue Note'), c('Power Station, Studio A', 'Power Station'), c('Sammy Davis, Jr.', 'Sammy Davis'), c('Studio A, B, C', 'Studio A'),
  c('Sydney Opera House, Sydney', 'Sydney Opera House'), c('Loft, Cologne (DE)', 'Loft'), c('Studio X,', 'Studio X'), r('Davis, Sammy', 'Sammy Davis')]));
""", str(H.ROOT / 'mb-vibecode-credits-importer.user.js')], capture_output=True, text=True)
    if js.returncode:
        print(js.stderr[-1500:])
        print('Ergebnis: FEHLER', [False])
        return
    got = json.loads(js.stdout)
    print('  ', got)
    ok = got == ['', 'Sound Development Studios', 'Studio, Zürich', '', 'Sound Development Studio, Zürich',
                 'Blue Note, Inc.', 'Power Station, Studio A', 'Sammy Davis, Jr.', 'Studio A, B, C', '', '', '', 'Davis, Sammy']
    print('Ergebnis:', 'OK' if ok else 'FEHLER', [ok])



def case_namesroles():
    """Credits Importer 3.59.0 (collected item Z-TBY; S085, S087), in Node: a name and its roles without a dash, the heading of a group.
    "The Quartet:" a group's heading (its members the names below it up to "+"), "Special guests:" and "Strings:" not; "Jane Roe piano",
    "John Doe tenor saxophone, flute", "Mary Major vocals on “Bonu”" (the title: its track), "Ann Ray piano (vocals on “Bumper”)" (two
    credits, vocals on track 3 only); "Recorded live at Studio X" and "Thanks to Bob Stone" are no names with roles; "Special guests:"
    left out as a heading of the credits."""
    text = ('The Quartet:\nJane Roe piano\nJohn Doe tenor saxophone, flute\n+\nSpecial guests:\nMary Major vocals on “Bonu”\n'
            'Ann Ray piano (vocals on “Bumper”)\nRecorded live at Studio X\nThanks to Bob Stone\nStrings:')
    titles = ['Blessed Ones The Eternal Truth', 'Bonu', 'Bumper', 'Dance Of The Evil Toys']
    node = NODE.replace("resolveTracks: trackSet(c.tracks || 14),", "resolveTracks: trackSet(c.tracks || 14), trackCount: c.count || 0, resolveTitles: c.titles ? ((ts) => { const ix = new Set(); const un = []; ts.forEach((t) => { const k = c.titles.findIndex((x) => x.toLowerCase() === t.toLowerCase()); if (k >= 0) ix.add(k); else un.push(t); }); return { indexes: ix, unresolved: un }; }) : null,")
    node = node.replace("credits: r.credits.map((x) => [x.who.name, x.role, ...(x.tracks && x.tracks.spec ? [x.tracks.spec] : [])]),",
                        "credits: r.credits.map((x) => [x.who.name, x.role, x.tracks && x.tracks.indexes ? x.tracks.indexes.join(',') : 'all']), groups: r.groups,")
    node = node.replace("|baritone electric guitar)$/i.test(p.base); };", "|baritone electric guitar|tenor saxophone|strings?)$/i.test(p.base); };")
    js = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps([{'text': text, 'titles': titles, 'count': 4}])], capture_output=True, text=True)
    if js.returncode:
        print(js.stderr[-1500:])
    g = json.loads(js.stdout)[0] if not js.returncode else None
    print('  ', g)
    ok = g is not None and sorted(g['credits']) == sorted([['Jane Roe', 'piano', 'all'], ['John Doe', 'tenor saxophone', 'all'], ['John Doe', 'flute', 'all'],
                                                         ['Mary Major', 'vocals', '1'], ['Ann Ray', 'piano', 'all'], ['Ann Ray', 'vocals', '2']]) \
        and [x['name'] for x in g['groups']] == ['The Quartet'] and g['groups'][0]['members'] == ['Jane Roe', 'John Doe'] \
        and ['groupHeading', 'The Quartet:'] in g['ignored'] and ['separator', '+'] in g['ignored'] \
        and ['heading', 'Special guests:'] in g['ignored'] and g['unrecognized'] == ['Strings:'] and 'Strings:' not in [i[1] for i in g['ignored'] if i[0] == 'groupHeading'] \
        and 'Recorded live at Studio X' not in [c[0] for c in g['credits']] \
        and not any(c[0].startswith('Thanks') for c in g['credits'])
    print('Ergebnis:', 'OK' if ok else 'FEHLER', [ok])



def case_namesroles2():
    """Credits Importer 3.59.0 (review of Z-TBY), in Node – what must stay as before: the title of an "except" block ("Song Two:") is no
    group; "Go Kurosawa plays guitar, bass and drums" keeps its name; "Eric Revis bass and Nasheet Waits drums" is not one person with an
    instrument "Nasheet Waits drums"; "Fender Rhodes organ" is no artist; "organ" after a separator is no role of the name above;
    "Volume 2:" is no group, "Besetzung:" a heading; the members of a group are its players ("Recorded by Joe Engineer" is none)."""
    titles = ['Song One', 'Song Two', 'Song Three', 'Song Four']
    cases = [
        'All songs written by megiapa except:\nSong Two:\nWritten by John Roe',
        'Go Kurosawa plays guitar, bass and drums',
        'Eric Revis bass and Nasheet Waits drums',
        'Fender Rhodes organ',
        'Eric Revis - piano\n+\norgan',
        'Volume 2:\nJane Roe piano\n\nBesetzung:\nJohn Doe bass',
        'The Trio:\nJane Roe piano\nRecorded by Joe Engineer',
    ]
    node = NODE.replace("resolveTracks: trackSet(c.tracks || 14),", "resolveTracks: trackSet(c.tracks || 14), trackCount: c.count || 0, resolveTitles: c.titles ? ((ts) => { const ix = new Set(); const un = []; ts.forEach((t) => { const k = c.titles.findIndex((x) => x.toLowerCase() === t.toLowerCase()); if (k >= 0) ix.add(k); else un.push(t); }); return { indexes: ix, unresolved: un }; }) : null,")
    node = node.replace("credits: r.credits.map((x) => [x.who.name, x.role, ...(x.tracks && x.tracks.spec ? [x.tracks.spec] : [])]),",
                        "credits: r.credits.map((x) => [x.who.name, x.role, x.tracks && x.tracks.indexes ? x.tracks.indexes.join(',') : 'all']), groups: r.groups,")
    node = node.replace("|baritone electric guitar)$/i.test(p.base); };", "|baritone electric guitar|organ)$/i.test(p.base); };")
    js = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps([{'text': t, 'titles': titles, 'count': 4} for t in cases])], capture_output=True, text=True)
    if js.returncode:
        print(js.stderr[-1500:])
    g = json.loads(js.stdout) if not js.returncode else None
    for x in g or []:
        print('  ', x)
    names = lambda k: [c[0] for c in g[k]['credits']]
    ok = g is not None and ['John Roe', 'Written By', '1'] in g[0]['credits'] and not g[0]['groups'] \
        and 'Go Kurosawa -' not in names(1) and 'Eric Revis' not in names(2) and 'Fender Rhodes' not in names(3) \
        and g[4]['credits'] == [['Eric Revis', 'piano', 'all']] \
        and not g[5]['groups'] and ['heading', 'Besetzung:'] in g[5]['ignored'] and 'Volume 2:' in g[5]['unrecognized'] \
        and [x['members'] for x in g[6]['groups']] == [['Jane Roe']]
    print('Ergebnis:', 'OK' if ok else 'FEHLER', [ok])



def case_tcpread():
    """Credits Importer 3.60.0 (collected item Z-TCP, rule S088), in Node: a track list with the composers in brackets after the titles.
    "1 Blessed Ones The Eternal Truth (Orrin Evans)", "2 Bonu (Oliver Lake)", "3. Bumper (Tarbaby)", "Dance Of The Evil Toys (Eric Revis /
    Nasheet Waits)" – each name writes its track (marked as such); "Bonu (live)", "Song Nine (Jane Roe)" (no track of the release) and
    "Bumper (Jane Roe, vocals)" are not read so."""
    text = ('1 Blessed Ones The Eternal Truth (Orrin Evans)\n2 Bonu (Oliver Lake)\n3. Bumper (Tarbaby)\nDance Of The Evil Toys (Eric Revis / Nasheet Waits)\n'
            'Bonu (live)\nSong Nine (Jane Roe)\nBumper (Jane Roe, vocals)')
    titles = ['Blessed Ones The Eternal Truth', 'Bonu', 'Bumper', 'Dance Of The Evil Toys']
    node = NODE.replace("resolveTracks: trackSet(c.tracks || 14),", "resolveTracks: trackSet(c.tracks || 14), trackCount: c.count || 0, resolveTitles: c.titles ? ((ts) => { const ix = new Set(); const un = []; ts.forEach((t) => { const k = c.titles.findIndex((x) => x.toLowerCase() === t.toLowerCase()); if (k >= 0) ix.add(k); else un.push(t); }); return { indexes: ix, unresolved: un }; }) : null,")
    node = node.replace("credits: r.credits.map((x) => [x.who.name, x.role, ...(x.tracks && x.tracks.spec ? [x.tracks.spec] : [])]),",
                        "credits: r.credits.map((x) => [x.who.name, x.role, x.tracks && x.tracks.indexes ? x.tracks.indexes.join(',') : 'all', !!x.titleComposer]),")
    node = node.replace('getItem: () => null,', 'getItem: (k) => (k === "dci-rules-off" ? \'["+S869"]\' : null),', 1)  # [3.318.0] (S869) a quick switch, off by default
    js = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps([{'text': text, 'titles': titles, 'count': 4}])], capture_output=True, text=True)
    if js.returncode:
        print(js.stderr[-1500:])
    g = json.loads(js.stdout)[0] if not js.returncode else None
    print('  ', g)
    ok = g is not None and g['credits'] == [['Orrin Evans', 'Written-By', '0', True], ['Oliver Lake', 'Written-By', '1', True], ['Tarbaby', 'Written-By', '2', True],
                                            ['Eric Revis', 'Written-By', '3', True], ['Nasheet Waits', 'Written-By', '3', True]] \
        and g['unrecognized'] == ['Bonu (live)', 'Song Nine (Jane Roe)', 'Bumper (Jane Roe, vocals)']
    print('Ergebnis:', 'OK' if ok else 'FEHLER', [ok])



def case_tcpread2():
    """Credits Importer 3.60.0 (review of Z-TCP), in Node: brackets after a title that are no composers stay as before – a place
    ("Bonu (Tokyo)"), "(Hidden Track)", "(Traditional)", "(Inspired By John Coltrane)"; a rights society is left out ("(Oliver Lake/BMI)"
    → Oliver Lake); single words joined by "&" are one name ("(Earth, Wind & Fire)", "(Simon & Garfunkel)"); a length after it is fine
    ("(Oliver Lake) 6:12"); a single word only in a numbered list ("Bonu (Tokyo)" none); the members of the band after a track named
    after it are no composers ("Tarbaby (Orrin Evans, Eric Revis)");
    a title only by its start is not enough ("Blessed Ones (Village Vanguard)")."""
    titles = ['Blessed Ones The Eternal Truth', 'Bonu', 'Bumper', 'Tarbaby', 'Paix']
    cases = ['Bonu (Tokyo)', 'Bonu (Hidden Track)', 'Bumper (Traditional)', 'Bumper (Inspired By John Coltrane)', 'Paix (Oliver Lake/BMI)',
             'Bonu (Earth, Wind & Fire)', 'Bumper (Simon & Garfunkel)', '2 Bonu (Oliver Lake) 6:12', 'Tarbaby (Orrin Evans, Eric Revis)', 'Blessed Ones (Village Vanguard)']
    node = NODE.replace("resolveTracks: trackSet(c.tracks || 14),", "resolveTracks: trackSet(c.tracks || 14), trackCount: c.count || 0, resolveTitles: c.titles ? ((ts) => { const ix = new Set(); const un = []; ts.forEach((t) => { const k = c.titles.findIndex((x) => x.toLowerCase() === t.toLowerCase()); if (k >= 0) ix.add(k); else un.push(t); }); return { indexes: ix, unresolved: un }; }) : null,")
    node = node.replace("credits: r.credits.map((x) => [x.who.name, x.role, ...(x.tracks && x.tracks.spec ? [x.tracks.spec] : [])]),",
                        "credits: r.credits.map((x) => [x.who.name, x.tracks && x.tracks.indexes ? x.tracks.indexes.join(',') : 'all', !!x.titleComposer]),")
    node = node.replace('getItem: () => null,', 'getItem: (k) => (k === "dci-rules-off" ? \'["+S869"]\' : null),', 1)  # [3.318.0] (S869) a quick switch, off by default
    js = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'),
                         json.dumps([{'text': t, 'titles': titles, 'count': 5, 'artists': ['Tarbaby']} for t in cases])], capture_output=True, text=True)
    if js.returncode:
        print(js.stderr[-1500:])
    g = json.loads(js.stdout) if not js.returncode else None
    tc = [[c[:2] for c in x['credits'] if c[2]] for x in g] if g else None
    for t, x in zip(cases, tc or []):
        print('  ', t, '→', x)
    ok = tc == [[], [], [], [], [['Oliver Lake', '4']], [['Earth, Wind & Fire', '1']], [['Simon & Garfunkel', '2']], [['Oliver Lake', '1']], [], []]
    print('Ergebnis:', 'OK' if ok else 'FEHLER', [ok])



def case_tcplabel3117():
    """Credits Importer 3.117.0 (collected items Z-TCPMULTI, Z-TCPLEN, Z-TCPNEXT, Z-TCPWRAP, Z-OCRTITLE, Z-OCRP; rules S179 – S182), in Node:
    the labels of "You Ain't No Friend Of Mine!" as the cover's reading gives them.
    A) Side A: "(Scott - Carter)" two names; lengths 5'54 and 533 (after the bracket) and 7'26 left out.
    B) Side B: the release's title "YOU AIN'T NO FRIEND OF MINE |" left out as such (3.317.0, S864: without the pipe); "(H. Bullock)" on the line below its track; a title
       over two lines with its length in between ("… where did we go 506" / "wrong ? (Idris Muhammad)"); "P1978 – Fantasy Records" ℗.
    C) Not joined: a track line and a publisher's bracket below it ("(Harms Inc.-ASCAP)"); "7. Boeing 747" keeps its number (the track
       is "Boeing 747") and gets "(Jane Roe)" below it; a name with a dash in it stays one ("(Jean-Luc Ponty)"); "Ortega y Gasset" one name."""
    titles = ['Disco Man', 'Seesaw', 'The Doc', 'You Ain’t No Friend of Mine!', 'Tell Me, Where Did We Go Wrong?', 'Big Foot', 'Boeing 747', 'Alpha', 'Gamma']
    a = "1. Disco man (Scott - Carter) 5'54\n2. Seesaw (G. T'Nig) 533\n3. The doc (Mike Wolff) 7'26"
    b = ("YOU AIN'T NO FRIEND OF MINE |\n1. You ain't no friend of mine! 645\n(H. Bullock)\n2. Tell me, where did we go 506\nwrong ? (Idris Muhammad)\n"
         "3. Big foot (Sakinah Muhammad) 7'47\nP1978 – Fantasy Records")
    c = "1. Alpha\n(Harms Inc.-ASCAP)\n\n7. Boeing 747\n(Jane Roe)\n\n9. Gamma (Jean-Luc Ponty; José Ortega y Gasset)"
    node = NODE.replace("resolveTracks: trackSet(c.tracks || 14),", "resolveTracks: trackSet(c.tracks || 14), trackCount: c.count || 0, releaseTitle: c.releaseTitle || '', "
                        "resolveTitles: c.titles ? ((ts) => { const k = (x) => String(x).toLowerCase().replace(/[^a-z0-9]+/g, ''); const ix = new Set(); const un = []; ts.forEach((t) => { const i = c.titles.findIndex((x) => k(x) === k(t)); if (i >= 0) ix.add(i); else un.push(t); }); return { indexes: ix, unresolved: un }; }) : null,")
    node = node.replace("credits: r.credits.map((x) => [x.who.name, x.role, ...(x.tracks && x.tracks.spec ? [x.tracks.spec] : [])]),",
                        "credits: r.credits.map((x) => [x.who.name, x.tracks && x.tracks.indexes ? x.tracks.indexes.map((i) => i + 1).join(',') : x.tracks && x.tracks.set ? [...x.tracks.set].map((i) => i + 1).join(',') : 'all']),")
    base = {'titles': titles, 'count': len(titles), 'releaseTitle': 'You Ain’t No Friend of Mine!'}
    cases = [dict(base, text=a), dict(base, text=b), dict(base, text=c)]
    node = node.replace('getItem: () => null,', 'getItem: (k) => (k === "dci-rules-off" ? \'["+S869"]\' : null),', 1)  # [3.318.0] (S869) a quick switch, off by default
    js = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(cases)], capture_output=True, text=True)
    if js.returncode:
        print(js.stderr[-1500:])
    g = json.loads(js.stdout) if not js.returncode else None
    for x in g or []:
        print('  ', x)
    ok = g is not None and g[0]['credits'] == [['Scott', '1'], ['Carter', '1'], ["G. T'Nig", '2'], ['Mike Wolff', '3']] and not g[0]['unrecognized'] \
        and g[1]['credits'] == [['H. Bullock', '4'], ['Idris Muhammad', '5'], ['Sakinah Muhammad', '6']] and ['Fantasy Records', 'Phonographic Copyright (p)'] in [x[:2] for x in g[1]['companies']] \
        and ['releaseTitle', "YOU AIN'T NO FRIEND OF MINE"] in g[1]['ignored'] and not g[1]['unrecognized'] \
        and ['Jean-Luc Ponty', '9'] in g[2]['credits'] and ['José Ortega y Gasset', '9'] in g[2]['credits'] and ['Jane Roe', '7'] in g[2]['credits'] \
        and not any(x[0].startswith('Harms') for x in g[2]['credits']) and '(Harms Inc.-ASCAP)' in g[2]['unrecognized']
    print('Ergebnis:', 'OK' if ok else 'FEHLER', [ok])



def case_liccourt3118():
    """Credits Importer 3.118.0 (collected items Z-LICCOURT, Z-PCSPLIT; rules S183, S184), in Node: Bandcamp's credits of Wewantsounds.
    A) "℗ 2026 James Quinlan © 2026 WEWANTSOUNDS. Licensed Courtesy of James Quinlan and the Don Cherry Estate.": ℗ James Quinlan,
       © WEWANTSOUNDS, a licensor each: James Quinlan, Don Cherry Estate ("the" left out).
    B) "© 2026 WEWANTSOUNDS. See you on tour.": the © read, the sentence after it alone not recognized.
    C) "Licensed by courtesy of Sony Music Entertainment" a licensor; "Licensed to Ace Records" and "Courtesy of Blue Note Records" as before."""
    texts = ['℗ 2026 James Quinlan © 2026 WEWANTSOUNDS. Licensed Courtesy of James Quinlan and the Don Cherry Estate. ', '© 2026 WEWANTSOUNDS. See you on tour.',
             'Licensed by courtesy of Sony Music Entertainment\nLicensed to Ace Records\nCourtesy of Blue Note Records']
    g = read([{'text': t} for t in texts])
    for x in g or []:
        print('  ', x)
    # (the licensors among the credits or the companies: this test's role check of companies does not know "licensed")
    co = lambda k: sorted([x[:2] for x in g[k]['companies']] + [x[:2] for x in g[k]['credits']])
    ok = g is not None and co(0) == sorted([['James Quinlan', 'Phonographic Copyright (p)'], ['WEWANTSOUNDS', 'Copyright (c)'], ['James Quinlan', 'Licensed From'], ['Don Cherry Estate', 'Licensed From']]) \
        and not g[0]['unrecognized'] and co(1) == [['WEWANTSOUNDS', 'Copyright (c)']] and g[1]['unrecognized'] == ['See you on tour'] \
        and co(2) == sorted([['Sony Music Entertainment', 'Licensed From'], ['Ace Records', 'Licensed to']]) and 'Courtesy of Blue Note Records' in g[2]['unrecognized']
    print('Ergebnis:', 'OK' if ok else 'FEHLER', [ok])



def case_ocrc3120():
    """Credits Importer 3.120.0 (collected item Z-OCRC, S187), in Node: "C1978 – Fantasy Records" and "C 1978 Fantasy Records" (a cover's ©
    read as C) are © 1978 Fantasy Records; "C 2000 Watt Amp 5" (digits after the name) and "Cole 1978 X" stay as they are."""
    g = read([{'text': t} for t in ['C1978 – Fantasy Records', 'C 1978 Fantasy Records', 'C 2000 Watt Amp 5', 'Cole 1978 X']])
    for x in g or []:
        print('  ', x)
    ok = g is not None and [x['companies'] for x in g[:2]] == [[['Fantasy Records', 'Copyright (c)']]] * 2 \
        and not g[2]['companies'] and not g[3]['companies'] and g[2]['unrecognized'] == ['C 2000 Watt Amp 5']
    print('Ergebnis:', 'OK' if ok else 'FEHLER', [ok])



def case_studio3120r():
    """Credits Importer 3.120.0 (review of Z-STUDIO, S188, and Z-DESCON, S186), in Node: a studio this text names as a place too
    ("Recorded at Foo Studios, London." / "Photography by Foo Studios") keeps its art role as a credit (a recording studio is no label);
    "Cover Photography by Bar Studio" a label with photography, "Design [Graphic] by Baz Studio" with graphic design. R062 takes
    "graphic" only for a design role with nothing else in its details: "Art Direction [Graphic Design]" stays art direction (R080),
    "Logo Design [Graphic]" design credited "logo" (R101), "Design [Graphic, Cover]" stays R077."""
    g = read([{'text': t} for t in ['Recorded at Foo Studios, London.\nPhotography by Foo Studios', 'Cover Photography by Bar Studio', 'Design [Graphic] by Baz Studio']])
    for x in g or []:
        print('  ', x)
    ok = g is not None and g[0]['credits'] == [['Foo Studios', 'Photography By']] and g[0]['companies'] == [['Foo Studios', 'Recorded At']] \
        and g[1]['companies'] == [['Bar Studio', 'Photography By', 'label']] and g[2]['companies'] == [['Baz Studio', 'Graphic Design By', 'label']]
    js = subprocess.run(['node', '-e', """const m = require(process.argv[1]); console.log(JSON.stringify([['Design Concept', ['Graphic Concept']], ['Art Direction', ['Graphic Design']],
      ['Logo Design', ['Graphic']], ['Design', ['Graphic', 'Cover']]].map(([b, d]) => { const r = m.mapRole(b, d); return [r.rule, r.types[0], r.credit || '']; })));""",
                         str(H.ROOT / 'mb-vibecode-credits-importer.user.js')], capture_output=True, text=True)
    roles = json.loads(js.stdout) if not js.returncode else None
    print('   R062:', roles)
    ok2 = roles == [['R062', 'graphic design', ''], ['R080', 'art direction', ''], ['R101', 'design', 'logo'], ['R077', 'design', '']]
    print('Ergebnis:', 'OK' if ok and ok2 else 'FEHLER', [ok, ok2])


def case_dtrk3121r():
    """Credits Importer 3.121.0 (review of Z-DTRK, S189), in Node: "1-1 to 1-2 recorded September 3rd, 1964" / "Live at Club Montmartre,
    Copenhagen, Denmark" – the place on 1-1, 1-2; "1-1 to 1-2 produced by Teo Macero" / "Live at Birdland, New York" – a producer, the
    place not joined to his line (no "recorded live by"); "1-1 to 1-2 recorded May 1, 1964" / "In Memory Of John Coltrane" – no place."""
    cases = ['1-1 to 1-2 recorded September 3rd, 1964\nLive at Club Montmartre, Copenhagen, Denmark',
             '1-1 to 1-2 produced by Teo Macero\nLive at Birdland, New York',
             '1-1 to 1-2 recorded May 1, 1964\nIn Memory Of John Coltrane']
    node = NODE.replace("resolveTracks: trackSet(c.tracks || 14),", "resolveTracks: (spec) => (/^1-1\\s+to\\s+1-2$/.test(String(spec).trim()) ? Object.assign(new Set([0, 1]), { spec }) : null),")
    node = node.replace("companies: r.companies.map((x) => [x.who.name, x.role, ...(x.entity ? [x.entity] : [])]),",
                        "companies: r.companies.map((x) => [x.who.name, x.role, x.tracks ? [...(x.tracks.indexes || x.tracks.set || [])].join(',') : 'all']),")
    js = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps([{'text': t} for t in cases])], capture_output=True, text=True)
    if js.returncode:
        print(js.stderr[-1500:])
    g = json.loads(js.stdout) if not js.returncode else None
    for t, x in zip(cases, g or []):
        print('  ', t.replace('\n', ' / ')[:60], '→', x['credits'], x['companies'], x['unrecognized'])
    ok = g is not None and g[0]['companies'] == [['Club Montmartre', 'Recorded At', '0,1']] \
        and [c[:2] for c in g[1]['credits']] == [['Teo Macero', 'Produced By']] and not any('live' in c[1].lower() for c in g[1]['credits']) \
        and not any('Memory' in c[0] for c in g[2]['companies'])
    print('Ergebnis:', 'OK' if ok else 'FEHLER', [ok])


def case_prodfor3122r():
    """Credits Importer 3.122.0 (review of Z-PRODFOR, S191, and Z-RSD, S192), in Node, DISCOGS.toRelease: "Producer [Assistant, For Radio
    Bremen (2)]" stays an assistant producer (Radio Bremen a label); "Executive-Producer [For Atlantic]" executive; "Producer [For VARA,
    For BBC]" both; "Producer [For The Album \"Foo\"]", "Production Manager [For EMI]", "Mixed By [For X Records]" no label; VARA Radio
    listed under "Companies, etc." as "Produced For" not twice. Format "RSD Black Friday" and "Cassette Store Day": both series, no
    "Limited Edition", "Reissue"."""
    js = subprocess.run(['node', '-e', r"""
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {} };
const M = require(process.argv[1]);
const tl = []; for (let i = 1; i <= 22; i++) tl.push({ position: String(i), title: 'T' + i, type_: 'track' });
const ex = (name, id, role, tracks = '') => ({ name, id, role, tracks, anv: '', join: '' });
const d = { id: 1, title: 'x', tracklist: tl, extraartists: [ex('Aad Bos', 11, 'Producer [Session Originally Produced For VARA Radio By]', '16 to 21'),
  ex('Pete', 13, 'Producer [Assistant, For Radio Bremen (2)]'), ex('Exec', 14, 'Executive-Producer [For Atlantic]'), ex('Two', 21, 'Producer [For VARA, For BBC]'),
  ex('Al', 20, 'Producer [For The Album "Foo"]'), ex('PM', 19, 'Production Manager [For EMI]'), ex('Mix', 18, 'Mixed By [For X Records]')],
  companies: [{ name: 'VARA Radio', id: 99, entity_type_name: 'Produced For', catno: '' }],
  formats: [{ name: 'Vinyl', descriptions: ['LP', 'Limited Edition', 'Reissue'], text: 'RSD Black Friday' }, { name: 'Cassette', descriptions: ['Cassette Store Day'], text: '' }], released: '2025-11-28' };
const r = M.DISCOGS.toRelease(d, 1);
console.log(JSON.stringify({ credits: r.credits.map((c) => [c.who.name, c.role]), companies: r.companies.map((c) => [c.who.name, c.role]), series: r.series.map((x) => x.name) }));
""", str(H.ROOT / 'mb-vibecode-credits-importer.user.js')], capture_output=True, text=True)
    if js.returncode:
        print(js.stderr[-1500:])
    g = json.loads(js.stdout) if not js.returncode else None
    print('  ', g)
    cr = dict((n, r) for n, r in (g or {}).get('credits', []))
    co = (g or {}).get('companies', [])
    ok = g is not None and cr.get('Pete') == 'Producer [Assistant]' and cr.get('Aad Bos') == 'Producer' and cr.get('Exec') == 'Executive-Producer' and cr.get('Two') == 'Producer' \
        and sorted(n for n, r in co if r.endswith('For')) == ['Atlantic', 'BBC', 'Radio Bremen', 'VARA', 'VARA Radio'] and [n for n, r in co].count('VARA Radio') == 1 \
        and ['Atlantic', 'Executive Produced For'] in co and not any(n in ('The Album "Foo"', 'EMI', 'X Records') for n, r in co) \
        and sorted(g['series']) == ['Cassette Store Day', 'Record Store Day']
    print('Ergebnis:', 'OK' if ok else 'FEHLER', [ok])


def case_text3128r():
    """Credits Importer 3.128.0 (collected items Z-PROSE, Z-MASTERAT, Z-MIXMASTERAT, Z-TRACKLINE, Z-TITLELINE, Z-LIMITED, Z-BILING, Z-PHOTOS,
    Z-SUPPORTED, Z-PROSETEXT; S202–S208), in Node – each line on its own:
    A) "… to be replaced by newer tracks more in keeping with …" no credit (left out as prose); B) "Mixing & Mastering by Ferran Conangla at
    FCM Studio, Barcelona" – FCM Studio mixed at and mastered at; C) "1. String Fables 9,14", "5. Agora 7, 49", "Total Time: 59,41",
    "3. Flying Teapot - including: …" (a title of the release) left out as a track list; D) "Limited to 100 copies." left out (edition);
    E) "Inspelad live på Skjul Fyra Sex i Göteborg/recorded live at Skjul Fyra Sex in Gothenburg, Sweden." – recorded at Skjul Fyra Sex,
    the Swedish half left out (translation); F) "Photos: Barry Guy by Francesca Pfeffer, Jordina Millà by Aina Lesan" – two photographers,
    credited "photo of …"; G) "Supported by: Departament de Cultura … & Gesellschaft …" – two labels, credited "support"; H) "Liner notes:
    Maciej Lewenstein" and "Maciej Lewenstein" below – its signature."""
    titles = ['String Fables', 'Nuc', 'Flying Teapot - Including: In a Session Not C ~ IAO Chant From the Melting Paraiso U.F.O.', 'Decodification', 'Agora']
    node = NODE.replace("artistNames: c.artists || [], titleNames: c.titles || [] });",
                        "artistNames: c.artists || [], titleNames: c.titles || [], trackTitles: c.titles || null, trackCount: (c.titles || []).length });")
    node = node.replace("companies: r.companies.map((x) => [x.who.name, x.role, ...(x.entity ? [x.entity] : [])]),",
                        "companies: r.companies.map((x) => [x.who.name, x.role, x.roleCredit || '']), ignoredWhy: r.ignored.map((x) => x.why),")
    node = node.replace("credits: r.credits.map((x) => [x.who.name, x.role",
                        "credits: r.credits.map((x) => [x.who.name, x.role, x.roleCredit || ''")
    cases = ['A few of the tracks originally performed at Roadburn have been lost along the way, to be replaced by newer tracks more in keeping with the rest of the album’s mood.',
             'Mixing & Mastering by Ferran Conangla at FCM Studio, Barcelona',
             '1. String Fables 9,14\n5. Agora 7, 49\nTotal Time: 59,41\n3. Flying Teapot - including: In A session Not C ~ IAO Chant From The Melting Paraiso U.F.O.',
             'Limited to 100 copies.',
             'Inspelad live på Skjul Fyra Sex i Göteborg/recorded live at Skjul Fyra Sex in Gothenburg, Sweden.',
             'Photos: Barry Guy by Francesca Pfeffer, Jordina Millà by Aina Lesan',
             'Supported by: Departament de Cultura de la Generalitat de Catalunya & Gesellschaft zur Verwetrung von Leistungsschutzrechten',
             'Liner notes: Maciej Lewenstein\nMaciej Lewenstein']
    js = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps([{'text': t, 'titles': titles} for t in cases])],
                        capture_output=True, text=True)
    if js.returncode:
        print(js.stderr[-1500:])
    g = json.loads(js.stdout) if not js.returncode else None
    for t, x in zip(cases, g or []):
        print('  ', t[:60].replace('\n', ' / '), '→', x['credits'], x['companies'], x['ignoredWhy'], x['unrecognized'])
    ok = g is not None
    if ok:
        co = lambda k: [c[:2] for c in g[k]['companies']]
        ok = (not g[0]['credits'] and g[0]['ignoredWhy'] == ['prose'] and not g[0]['unrecognized']
              and ['FCM Studio', 'Mixed At'] in co(1) and ['FCM Studio', 'Mastered At'] in co(1)
              and g[2]['ignoredWhy'] == ['tracklist'] * 4 and not g[2]['unrecognized']
              and g[3]['ignoredWhy'] == ['edition']
              and co(4) == [['Skjul Fyra Sex', 'Recorded At']] and g[4]['ignoredWhy'] == ['translation']
              and sorted(c[:3] for c in g[5]['companies'] + g[5]['credits']) == [['Aina Lesan', 'Photography By', 'photo of Jordina Millà'], ['Francesca Pfeffer', 'Photography By', 'photo of Barry Guy']]
              and [c[1:] for c in g[6]['companies']] == [['Supported By', 'support']] * 2 and len(g[6]['companies']) == 2
              and g[7]['ignoredWhy'] == ['signature'] and not g[7]['unrecognized'])
    print('Ergebnis:', 'OK' if ok else 'FEHLER', [ok])


def case_members3129():
    """Credits Importer 3.129.0 (Z-MEMBERBLOCK S211, Z-FANTASYROLE S212, Z-MEMBERCREATE S213, Z-DEDPLACE S214), in Node: A) "HIBUSHIBIRE are",
    an empty line, three members with their roles – a group of three, "speed guru" left out as fantasy, Jane Doe guitar; B) "Acid Mothers Temple
    & The Melting Paraiso U.F.O. -at the time of this live recording were:" – one group, "&" in its name; C) "Qien Pudiera are Camila Chapelle
    and Lucia Reyes" – the group with both; D) 'Dedicated to ~Namba~ ~Bears"~' – left out as a dedication, nothing not recognized; E) "John
    Roe: Bass/Vocal/Mermaid Mountain" – "Mermaid Mountain" left out as fantasy, bass and vocals kept."""
    node = NODE.replace("unrecognized: r.unrecognized, ignored: r.ignored.map((i) => [i.why, i.text]) };",
                        "unrecognized: r.unrecognized, ignored: r.ignored.map((i) => [i.why, i.text]), groups: (r.groups || []).map((g) => [g.name, g.members]) };")
    cases = [{'text': 'HIBUSHIBIRE are\n\nJane Doe - guitar\nJohn Roe - bass, speed guru\nMax Moe - drums', 'artists': ['HIBUSHIBIRE']},
             {'text': 'Acid Mothers Temple & The Melting Paraiso U.F.O. -at the time of this live recording were:\nJane Doe - guitar\nJohn Roe - drums'},
             {'text': 'Qien Pudiera are Camila Chapelle and Lucia Reyes', 'artists': ['Qien Pudiera']},
             {'text': 'Recorded live at Namba Bears, Osaka\nDedicated to ~Namba~ ~Bears"~'},
             {'text': 'John Roe: Bass/Vocal/Mermaid Mountain'}]
    js = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(cases)], capture_output=True, text=True)
    if js.returncode:
        print(js.stderr[-1500:])
    g = json.loads(js.stdout) if not js.returncode else None
    for c, x in zip(cases, g or []):
        print('  ', c['text'][:50].replace('\n', ' / '), '→', x['credits'][:6], x['groups'], [i[0] for i in x['ignored']], x['unrecognized'])
    ok = g is not None
    if ok:
        grp = lambda k, name: next((m for n, m in g[k]['groups'] if n == name), None)
        why = lambda k: [i[0] for i in g[k]['ignored']]
        ok = (sorted(grp(0, 'HIBUSHIBIRE') or []) == ['Jane Doe', 'John Roe', 'Max Moe'] and 'fantasy' in why(0)
              and ['Jane Doe', 'guitar'] in [c[:2] for c in g[0]['credits']] and not g[0]['unrecognized']
              and grp(1, 'Acid Mothers Temple & The Melting Paraiso U.F.O.') is not None
              and sorted(grp(2, 'Qien Pudiera') or []) == ['Camila Chapelle', 'Lucia Reyes']
              and 'dedication' in why(3) and not g[3]['unrecognized']
              and 'fantasy' in why(4) and {c[1].lower() for c in g[4]['credits'] if c[0] == 'John Roe'} >= {'bass'}
              and not any('Mermaid' in c[1] for c in g[4]['credits']))
    print('Ergebnis:', 'OK' if ok else 'FEHLER', [ok])


def case_members3129r():
    """Credits Importer 3.129.0 (review of S211, S212, S214), in Node: A) "The songs are" and "Live Sound Crew were:" no heading of a group;
    B) "Guitar – John Doe ~ Jane Roe ~ Max Moe": the tildes between names stay (no name "John Doe  Jane Roe  Max Moe"); C) "John Doe (piano, synth, Buddha
    machine)" nothing left out as fantasy; D) a sentence "… on the Pacific coast" no fantasy."""
    node = NODE.replace("unrecognized: r.unrecognized, ignored: r.ignored.map((i) => [i.why, i.text]) };",
                        "unrecognized: r.unrecognized, ignored: r.ignored.map((i) => [i.why, i.text]), groups: (r.groups || []).map((g) => [g.name, g.members]) };")
    cases = [{'text': 'The songs are\nJane Doe - guitar\nJohn Roe - bass\n\nLive Sound Crew were:\nMax Moe - drums'},
             {'text': 'Guitar – John Doe ~ Jane Roe ~ Max Moe'},
             {'text': 'John Doe (piano, synth, Buddha machine)'},
             {'text': 'Jane Doe - field recordings, guitar\nAll field recordings were made by Jane Doe on the Pacific coast'}]
    js = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(cases)], capture_output=True, text=True)
    if js.returncode:
        print(js.stderr[-1500:])
    g = json.loads(js.stdout) if not js.returncode else None
    for c, x in zip(cases, g or []):
        print('  ', c['text'][:50].replace('\n', ' / '), '→', x['credits'][:6], x['groups'], [i[0] for i in x['ignored']], x['unrecognized'])
    ok = g is not None
    if ok:
        why = lambda k: [i[0] for i in g[k]['ignored']]
        ok = (not g[0]['groups'] and 'groupHeading' not in why(0)
              and not any('Doe  Jane' in c[0] or 'Doe Jane' in c[0] for c in g[1]['credits'])
              and 'fantasy' not in why(2) and 'fantasy' not in why(3))
    print('Ergebnis:', 'OK' if ok else 'FEHLER', [ok])


def case_text3128rr():
    """Credits Importer 3.128.0 (review of S203–S208), in Node: A) "Recorded and mixed by Jane Doe at Studio X/Mastered by John Roe at Studio
    Y" – no half left out as a translation (two English halves); B) "1. Song Two (Jane Doe) 5:32" no line of a track list; C) "Limited
    edition of 300 copies, cover art by Jane Doe" – not left out as an edition; D) "Supported by Jane Doe on drums" – no label "Jane Doe on drums";
    E) "all songs written, performed and recorded by sophie in her bedroom over the winter of the year" – "sophie" kept; F) "Jane Doe (alto
    saxophone, flute, …)" with 20 words – no prose."""
    node = NODE.replace("artistNames: c.artists || [], titleNames: c.titles || [] });",
                        "artistNames: c.artists || [], titleNames: c.titles || [], trackTitles: c.titles || null, trackCount: (c.titles || []).length });")
    node = node.replace("companies: r.companies.map((x) => [x.who.name, x.role, ...(x.entity ? [x.entity] : [])]),",
                        "companies: r.companies.map((x) => [x.who.name, x.role]), ignoredWhy: r.ignored.map((x) => x.why),")
    cases = ['Recorded and mixed by Jane Doe at Studio X/Mastered by John Roe at Studio Y',
             '1. Song Two (Jane Doe) 5:32',
             'Limited edition of 300 copies, cover art by Jane Doe',
             'Supported by Jane Doe on drums',
             'all songs written, performed and recorded by sophie in her bedroom over the winter of the year',
             'Jane Doe (alto saxophone, flute, clarinet, bass clarinet, piccolo, recorder, tin whistle, oboe, english horn, bassoon, contrabassoon, soprano saxophone)']
    js = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps([{'text': t, 'titles': ['Song One', 'Song Two']} for t in cases])],
                        capture_output=True, text=True)
    if js.returncode:
        print(js.stderr[-1500:])
    g = json.loads(js.stdout) if not js.returncode else None
    for t, x in zip(cases, g or []):
        print('  ', t[:50], '→', x['credits'][:4], x['companies'], x['ignoredWhy'], x['unrecognized'])
    ok = g is not None
    if ok:
        ok = ('translation' not in g[0]['ignoredWhy']
              and 'tracklist' not in g[1]['ignoredWhy']
              and 'edition' not in g[2]['ignoredWhy']
              and not any(c[1] == 'Supported By' for c in g[3]['companies'])
              and any(c[0] == 'sophie' for c in g[4]['credits'])
              and 'prose' not in g[5]['ignoredWhy'])
    print('Ergebnis:', 'OK' if ok else 'FEHLER', [ok])


def case_rmx3126r():
    """Credits Importer 3.126.0 (review of Z-RMXTITLE, S200), in Node – remixParts: the names of remixers in titles. "(Stereo Remix)",
    "(2009 Stereo Remix)", "(The Remix)", "(In Dub)", "(Disco Dub)", "(Acoustic Remix)", "(2nd Remix)", "(Remix)", "(Extended Mix)",
    "(Radio Edit)", "(Live)" no name; "(Extended TVAM Remix)" TVAM; "(Radio Edit - TVAM Remix)" TVAM; "(Above & Beyond Remix)" one name;
    "[Remix by Jane Roe & John Doe]" two; "(X feat. Y Remix)" X; "(Moby's Remix)" Moby; "(Dub Syndicate Remix)" Dub Syndicate."""
    titles = ['A (Stereo Remix)', 'A (2009 Stereo Remix)', 'A (The Remix)', 'A (In Dub)', 'A (Disco Dub)', 'A (Acoustic Remix)', 'A (2nd Remix)',
              'A (Remix)', 'A (Extended Mix)', 'A (Radio Edit)', 'A (Live)', 'A (Extended TVAM Remix)', 'A (Radio Edit - TVAM Remix)',
              'A (Above & Beyond Remix)', 'A [Remix by Jane Roe & John Doe]', 'A (X feat. Y Remix)', "A (Moby's Remix)", 'A (Dub Syndicate Remix)']
    want = [[]] * 7 + [[], None, None, None, ['TVAM'], ['TVAM'], ['Above & Beyond'], ['Jane Roe', 'John Doe'], ['X'], ['Moby'], ['Dub Syndicate']]
    node = r"""
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
console.log(JSON.stringify(JSON.parse(process.argv[2]).map((t) => { const p = m.remixParts(t); return p ? p.names : null; })));
"""
    js = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(titles)], capture_output=True, text=True)
    if js.returncode:
        print(js.stderr[-1500:])
    got = json.loads(js.stdout) if not js.returncode else None
    for t, g, w in zip(titles, got or [], want):
        print('  ', t, '→', g, '' if g == w else f'(erwartet {w})')
    ok = got == want
    print('Ergebnis:', 'OK' if ok else 'FEHLER', [ok])


def case_exc3125r():
    """Credits Importer 3.125.0 (review of Z-EXCEPTC, S199), in Node – tracks "A", "Salt and Pepper", "This Is Us", "A (X Remix)":
    lower-case credit lines one below the other stay apart; "Music by Jane Doe, written for Radio Birdman" keeps Jane Doe's credit;
    "This piece was commissioned by John Smith" no label; "Composed for the Holland Festival." at the start a commission (all tracks
    but the remix); "All except 'Salt and Pepper' and 'This Is Us' were commissioned for the Roadburn Festival 2025" – track 1 only;
    "All tracks composed by Jane Doe and commissioned by the BBC" no commission of a label "BBC"."""
    titles = ['A', 'Salt and Pepper', 'This Is Us', 'A (X Remix)']
    node = NODE.replace("artistNames: c.artists || [], titleNames: c.titles || [] });",
                        "artistNames: c.artists || [], titleNames: c.titles || [], trackCount: c.titles ? c.titles.length : 0, trackTitles: c.titles || null, resolveTitles: c.titles ? ((ts) => { const ix = new Set(); const un = []; ts.forEach((t) => { const k = c.titles.findIndex((x) => x.toLowerCase() === t.toLowerCase()); if (k >= 0) ix.add(k); else un.push(t); }); return { indexes: ix, unresolved: un }; }) : null });")
    node = node.replace("companies: r.companies.map((x) => [x.who.name, x.role, ...(x.entity ? [x.entity] : [])]),",
                        "companies: r.companies.map((x) => [x.who.name, x.role, x.tracks ? [...(x.tracks.indexes || [])].map((i) => i + 1).join(',') : 'all', (x.date || {}).by || '']),")
    cases = ['jane doe - guitar and vocals and the\nbob roe - drums and percussion',
             'Music by Jane Doe, written for Radio Birdman',
             'This piece was commissioned by John Smith',
             'Composed for the Holland Festival.',
             "All except 'Salt and Pepper' and 'This Is Us' were commissioned for the Roadburn Festival 2025",
             'All tracks composed by Jane Doe and commissioned by the BBC']
    js = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps([{'text': t, 'titles': titles} for t in cases])],
                        capture_output=True, text=True)
    if js.returncode:
        print(js.stderr[-1500:])
    g = json.loads(js.stdout) if not js.returncode else None
    for t, x in zip(cases, g or []):
        print('  ', t.replace('\n', ' / '), '→', x['credits'], x['companies'], x['unrecognized'])
    ok = g is not None
    if ok:
        ok = [x[0] for x in g[0]['credits']] == ['jane doe', 'bob roe'] or len({x[0] for x in g[0]['credits']}) == 2
        ok = ok and any(x[0] == 'Jane Doe' for x in g[1]['credits']) \
            and not any(x[1] == 'Commissioned By' for x in g[2]['companies']) \
            and g[3]['companies'] == [['Holland Festival', 'Commissioned By', '1,2,3', '']] \
            and g[4]['companies'] == [['Roadburn Festival', 'Commissioned By', '1', '2025']] \
            and not any(x[0] == 'BBC' and x[1] == 'Commissioned By' and x[2] != 'all' for x in g[5]['companies']) and any(x[0] == 'Jane Doe' for x in g[5]['credits'])
    print('Ergebnis:', 'OK' if ok else 'FEHLER', [ok])


def case_qp3124r():
    """Credits Importer 3.124.0 (review of Z-QPBAND, Z-CPYEAR, Z-CATNO, Z-INMEM, Z-WEBDOM), in Node:
    names with a dot stay names ("Mixed by J.Media", "Mastered by Studio.One"); "Special guest John Smith : vocals (3)" – vocals
    [Guest] on track 3; "Guest Vocals : Jane Doe" – no name "Jane Doe [Guest]"; "The band is joined by Jane Doe : vocals" – no members;
    "Copyright 2026" alone not read as ©; the catalogue number "001": "2001" is none (left out as before: no letters), "001" is;
    "In memory of John Doe, who played drums on track 3" no dedication-only line; "castlesin.space" a website."""
    node = NODE.replace("artistNames: c.artists || [], titleNames: c.titles || [] });", "artistNames: c.artists || [], titleNames: c.titles || [], catnos: c.catnos || [] });")
    node = node.replace("credits: r.credits.map((x) => [x.who.name, x.role, ...(x.tracks && x.tracks.spec ? [x.tracks.spec] : [])]),",
                        "credits: r.credits.map((x) => [x.who.name, x.role, ...(x.tracks && x.tracks.spec ? [x.tracks.spec] : []), ...((x.details || []).length ? [x.details.join('+')] : [])]),")
    cases = [{'text': 'Mixed by J.Media\nMastered by Studio.One'},
             {'text': 'Special guest John Smith : vocals (3)'},
             {'text': 'Guest Vocals : Jane Doe'},
             {'text': 'The band is joined by Jane Doe : vocals', 'artists': ['The Band']},
             {'text': 'Copyright 2026', 'catnos': ['001']},
             {'text': '2001\n001', 'catnos': ['001']},
             {'text': 'castlesin.space'}]
    js = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(cases)], capture_output=True, text=True)
    if js.returncode:
        print(js.stderr[-1500:])
    g = json.loads(js.stdout) if not js.returncode else None
    for c, x in zip(cases, g or []):
        print('  ', c['text'].replace('\n', ' / '), '→', x['credits'], x['companies'], x['unrecognized'], x['ignored'])
    ok = g is not None
    if ok:
        ok = [x[0] for x in g[0]['credits']] == ['J.Media', 'Studio.One'] \
            and any(x[0] == 'John Smith' and 'Guest' in (x[-1] if len(x) > 2 else '') for x in g[1]['credits']) and not g[1]['unrecognized'] \
            and not any('[Guest]' in x[0] for x in g[2]['credits']) \
            and not any(i[0] == 'members' for i in g[3]['ignored']) \
            and not g[4]['companies'] \
            and [i[1] for i in g[5]['ignored'] if i[0] == 'catno'] == ['001'] \
            and [i[0] for i in g[6]['ignored']] == ['web']
    print('Ergebnis:', 'OK' if ok else 'FEHLER', [ok])


def case_tbl392r():
    """Credits Importer 3.92.0 (review of Z-TBL, rule S145), in Node: the block of a track's title holds its "Name: roles" lines only.
    A tracklist above the credits ("1. Opening" …, "Side A" / "A1 Opening" …, bare titles) opens no block – the credits below are of all
    tracks; a line that is no "Name: roles" ("Mixed by …") ends a block; a band's name above its members ("Black Sabbath", a track of
    that name) opens none; a position beyond the tracks ("12.") none; a quoted title of no track ends the block before it."""
    titles = ['Opening', 'Love', 'Closing', 'Black Sabbath']
    cases = ['Tracklist:\n1. Opening\n2. Love\n3. Closing\n\nCredits:\nJohn Smith: guitar\nMixed by Bob Roe',
             '"Opening"\nJohn Smith: guitar\n"Love"\nJane Doe: piano\n\nMixed by Bob Roe\nMastered by Carl Poe',
             'Side A\nA1 Opening\nA2 Love\nSide B\nB1 Closing\n\nJohn Smith: guitar',
             'Love\nPeace\nClosing\n\nJohn Smith: guitar',
             'Black Sabbath\nOzzy Osbourne: vocals\nTony Iommi: guitar',
             '12. "Bonus Song"\nJohn Smith: guitar',
             '"Opening"\nJohn Smith: guitar\n\n"Bonus Song"\nJane Doe: piano']
    node = NODE.replace("resolveTracks: trackSet(c.tracks || 14),", "resolveTracks: trackSet(c.tracks || 14), trackCount: c.count || 0, resolveTitles: c.titles ? ((ts) => { const ix = new Set(); const un = []; ts.forEach((t) => { const k = c.titles.findIndex((x) => x.toLowerCase() === t.toLowerCase()); if (k >= 0) ix.add(k); else un.push(t); }); return { indexes: ix, unresolved: un }; }) : null,")
    node = node.replace("credits: r.credits.map((x) => [x.who.name, x.role, ...(x.tracks && x.tracks.spec ? [x.tracks.spec] : [])]),",
                        "credits: r.credits.map((x) => [x.who.name, x.tracks ? [...(x.tracks.set || x.tracks.indexes || [])].map((i) => i + 1).join(',') || 'all' : 'all']),")
    js = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'),
                         json.dumps([{'text': t, 'titles': titles, 'count': 4} for t in cases])], capture_output=True, text=True)
    if js.returncode:
        print(js.stderr[-1500:])
    g = json.loads(js.stdout) if not js.returncode else None
    got = [x['credits'] for x in g] if g else None
    for t, x in zip(cases, got or []):
        print('  ', t.replace('\n', ' / ')[:70], '→', x)
    ok = got == [[['John Smith', 'all'], ['Bob Roe', 'all']], [['John Smith', '1'], ['Jane Doe', '2'], ['Bob Roe', 'all'], ['Carl Poe', 'all']],
                 [['John Smith', 'all']], [['John Smith', 'all']], [['Ozzy Osbourne', 'all'], ['Tony Iommi', 'all']], [['John Smith', 'all']],
                 [['John Smith', '1'], ['Jane Doe', 'all']]]
    print('Ergebnis:', 'OK' if ok else 'FEHLER', [ok])


def case_z381():
    """Credits Importer 3.81.0 (collected items Z-OTR, Z-SLD, Z-SYN, Z-POR, Z-RAD, Z-YTT; rules S119 – S121, R112, R113).
    A) "Andy Becker - Baritone Electric Guitar on track 2 & 6, Synth on track 2", "Joe Davin - Bass Guitar on track 2,4,6, Double Bass
       on track 3": each role with its tracks (S120; until 3.80.0 "? “Bass Guitar on track 2”, “4”, “6”").
    B) Roles (Node): "Juno 101", "Korg Minilogue" – synthesizer (R113), "Roland TR-808" – drum machine, "Akai MPC 2000XL" – sampler, each
       credited as written; "Appalachian/Hammered Dulcimer" – Appalachian dulcimer and hammered dulcimer (S119); "Piano/Keys" stays two;
       "Album portraits", "Portraits" – photography on the release, credited "album portraits" / "portraits" (R112).
    C) "This was recorded by Norwegian State radio, at …": the radio a label – recording and broadcast (S121), no "This was" (until 3.80.0
       its role credit); "It was mixed by Jane Roe": Jane Roe mix, no detail.
    D) Songs of a video (Z-YTT): "Anoyo Drive 00:32" / "Melting 13:37" / "Iyo no Hito 23:16" (the time last, no heading) – three songs;
       "Doors 19:00" / "Support 20:00" / "Main act 21:00" – a schedule, no songs."""
    got = read([{'text': 'Andy Becker - Baritone Electric Guitar on track 2 & 6, Synth on track 2'},
                {'text': 'Joe Davin - Bass Guitar on track 2,4,6, Double Bass on track 3'},
                {'text': 'This was recorded by Norwegian State radio, at the Hennie-Onstad art centre outside Oslo on September 11th 1983.'},
                {'text': 'It was mixed by Jane Roe.'},
                {'text': 'Album portraits by Selina Mayer'}])
    for g in got:
        print('  ', g and g['credits'], g and g['companies'], g and g['unrecognized'])
    a = got[0]['credits'] == [['Andy Becker', 'Baritone Electric Guitar', '2 & 6'], ['Andy Becker', 'Synth', '2']] \
        and got[1]['credits'] == [['Joe Davin', 'Bass Guitar', '2,4,6'], ['Joe Davin', 'Double Bass', '3']] and not got[0]['unrecognized'] and not got[1]['unrecognized']
    c = ['Norwegian State radio', 'Recorded By', 'label'] in got[2]['companies'] and ['Norwegian State radio', 'Broadcast By', 'label'] in got[2]['companies'] \
        and not any('This was' in x[1] for x in got[2]['credits'] + got[2]['companies']) and got[3]['credits'] == [['Jane Roe', 'Mixed By']]
    por = got[4]['credits'] == [['Selina Mayer', 'Album portraits By']]
    node = r"""
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const one = (r) => { const p = m.parseRoleNotation(r)[0]; const x = m.mapRole(p.base, p.mods); return [r, x.rule, x.types, (x.primaryCands || []).slice(-1)[0] || '', x.credit, x.level]; };
const isRole = (phrase) => { const p = m.parseRoleNotation(phrase)[0]; return !!p && /^(appalachian dulcimer|hammered dulcimer|piano|keys|dulcimer)$/i.test(p.base); };
const split = m.SOURCES.text.parse('Tsinder Ash - Appalachian/Hammered Dulcimer, Piano/Keys', { isRole, isCompanyRole: () => false, resolveTracks: () => null, artistNames: [], titleNames: [] });
console.log(JSON.stringify({ roles: ['Juno 101', 'Korg Minilogue', 'Roland TR-808', 'Akai MPC 2000XL', 'Album portraits by', 'Portraits', 'Piano'].map(one),
  split: split.credits.map((x) => x.role) }));
"""
    js = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js')], capture_output=True, text=True)
    if js.returncode:
        print(js.stderr[-1500:])
    b0 = json.loads(js.stdout) if not js.returncode else {'roles': [], 'split': []}
    for r in b0['roles']:
        print('  ', r)
    print('   split:', b0['split'])
    want = [['Juno 101', 'R113', ['instrument'], 'synthesizer', 'Juno 101', 'recording'], ['Korg Minilogue', 'R113', ['instrument'], 'synthesizer', 'Korg Minilogue', 'recording'],
            ['Roland TR-808', 'R113', ['instrument'], 'drum machine', 'Roland TR-808', 'recording'], ['Akai MPC 2000XL', 'R113', ['instrument'], 'sampler', 'Akai MPC 2000XL', 'recording'],
            ['Album portraits by', 'R112', ['photography'], '', 'Album portraits by', 'release'], ['Portraits', 'R112', ['photography'], '', 'Portraits', 'release'],
            ['Piano', 'R096', ['instrument'], 'piano', '', 'recording']]
    b = b0['roles'] == want and b0['split'] == ['Appalachian Dulcimer', 'Hammered Dulcimer', 'Piano', 'Keys']
    songs = r"""
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const ctx = { isRole: () => false, isCompanyRole: () => false, resolveTracks: () => null, artistNames: [], titleNames: [], songs: true };
console.log(JSON.stringify(['Anoyo Drive 00:32\nMelting 13:37\nIyo no Hito 23:16', 'Doors 19:00\nSupport 20:00\nMain act 21:00'].map((t) => m.SOURCES.text.parse(t, ctx).songs)));
"""
    js2 = subprocess.run(['node', '-e', songs, str(H.ROOT / 'mb-vibecode-credits-importer.user.js')], capture_output=True, text=True)
    d0 = json.loads(js2.stdout) if not js2.returncode else None
    print('   songs:', d0, js2.stderr[-300:])
    d = d0 == [['Anoyo Drive', 'Melting', 'Iyo no Hito'], []]
    print('A)', a, '| B)', b, '| C)', c, '| portraits:', por, '| D)', d)
    print('Ergebnis:', 'OK' if a and b and c and por and d else 'FEHLER', [a, b, c, por, d])


def case_improv3133():
    """Credits Importer 3.133.0 (collected item Z-IMPROV, S222): a pasted text "All music was improvised by Anna Neu and Bob Roe" – both
    composers of the works (rows "Composed By" on the work level, columns of the works matrix), marked "improvisation" at the head of their
    entries, their columns and each track of the matrix (the line quoted); a track titled "Improvisation III" alone is marked too (by its title).
    B) S222 off: the line left out ("improvisations"), no composer, no mark."""
    H.TITLES[:] = ['Song One', 'Improvisation III', 'Song Three', 'Song Four']
    TEXT = "All music was improvised by Anna Neu and Bob Roe\nAnna Neu – piano\nBob Roe – drums"
    ROWS = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === name);
  return g ? [!!g.querySelector('.dci-gname .dci-improv-mark'), ...[...g.querySelectorAll('tr.dci-row')].map(r => r.querySelector('.dci-drole').dataset.raw.trim())] : null; }"""
    MX = "[...document.querySelectorAll('[data-el=works] tr[data-work]')].map(tr => [tr.dataset.work, (tr.querySelector('.dci-mx-title .dci-improv-mark') || {}).title || ''])"
    COLS = "[...document.querySelectorAll('[data-el=works] th[data-colhead]')].map(th => [th.querySelector('.dci-mx-colname').textContent.replace(/\\s+/g, ' ').trim(), !!th.querySelector('.dci-improv-mark')])"
    results = []
    for off in (False, True):
        H.RULES_OFF[:] = (['S222'] if off else [])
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
            H.settle(pg, 2500)
            anna = pg.evaluate(ROWS, 'Anna Neu')
            mx = pg.evaluate(MX)
            ign = pg.evaluate("[...document.querySelectorAll('.dci-ign-why')].map(x => x.textContent.replace(/^–\\s*/, '').trim())")
            cols = pg.evaluate(COLS)
            print('B)' if off else 'A)', 'Anna Neu:', anna, '| Matrix:', mx, '| Spalten:', cols, '| ausgelassen:', ign)
            if not off:
                results.append(anna is not None and anna[0] and any('Anna Neu' in n and m for n, m in cols) and any('Bob Roe' in n and m for n, m in cols)
                               and len(mx) == 4 and all('All music was improvised by Anna Neu and Bob Roe' in t for _, t in mx))
            else:
                results.append(anna is not None and not anna[0] and not any('Anna Neu' in n for n, m in cols) and not any(t for _, t in mx)
                               and 'improvisations (no works: switched off)' in ign)
            print('Fehler:', errs)
            results.append(not errs)
            b.close()
    H.RULES_OFF[:] = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_improvtitle3133():
    """Credits Importer 3.133.0 (Z-IMPROV, S222): without a line of improvisations, a track titled "Improvisation III" (and "Impro 2") is marked
    "improvisation" in the works matrix by its title; "Improvisation in Blue" and ((review) "Improvisation Civil" are no such titles."""
    H.TITLES[:] = ['Improvisation Civil', 'Improvisation III', 'Impro 2', 'Improvisation in Blue']
    TEXT = "Anna Neu – piano\nBob Roe – drums"
    MX = "[...document.querySelectorAll('[data-el=works] tr[data-work]')].map(tr => (tr.querySelector('.dci-mx-title .dci-improv-mark') || {}).title || '')"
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
        H.settle(pg, 2000)
        mx = pg.evaluate(MX)
        print('A) Matrix:', mx)
        results.append(mx == ['', 'Improvisation – by its title: “Improvisation III”', 'Improvisation – by its title: “Impro 2”', ''])
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_dgexcl3134():
    """Credits Importer 3.134.0 (collected items Z-DGEXCL, Z-LINEUPALL; rules S150, S159, S175, S054, S217 for every free text), a pasted text:
    A) "Arranged by Cid Doe" – the arranger on the works (a column of the works matrix; until 3.133.0 on the recordings: Discogs only).
    B) "Producer: Anna Neu" and "Produced by Anna Neu" – one row (nothing twice; until 3.133.0 two).
    C) "Recorded at Tonart Studio" and "Mixed at Tonart" – one place Tonart Studio with both rows (no entry "Tonart").
    D) "Design: Cyclical Dreams" with "℗ 2024 Cyclical Dreams" – the label Cyclical Dreams (artwork of a label; until 3.133.0 Discogs only).
    E) The lineup (Anna Neu bass, Bob Roe drums, Cid Doe guitar) and lines of tracks ("Track 2: Anna Neu – double bass", "Track 3: Bob Roe –
       drums, Cid Doe – guitar"): the question "Lineup and track credits (pasted text)" (until 3.133.0 Discogs only).
    (review) "Design: Cyclical Dreams" becomes the label only as MusicBrainz's label (a text's ℗ line may name a person)."""
    H.TITLES[:] = ['One', 'Two', 'Three', 'Four']
    H.COMPANIES[913401] = ('place', H.uid('eeeeeeee', 9134), 'Tonart Studio')
    H.COMPANIES[913402] = ('label', H.uid('1abe1000', 9134), 'Cyclical Dreams')
    import copy
    lts0, linked0 = copy.deepcopy(H.LTS), copy.deepcopy(H.LINKED.get('link_type'))
    for i, name in ((1170, 'artwork'), (1171, 'design'), (1172, 'graphic design'), (1173, 'illustration'), (1174, 'art direction'), (1175, 'photography')):
        H.lt(i, H.uid('1aaa0000', i), name, 'label', 'release', ())
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    TEXT = """Anna Neu – bass
Bob Roe – drums
Cid Doe – guitar
Track 2: Anna Neu – double bass
Track 3: Bob Roe – drums, Cid Doe – guitar
Arranged by Cid Doe
Producer: Anna Neu
Produced by Anna Neu
Recorded at Tonart Studio
Mixed at Tonart
Design: Cyclical Dreams
℗ 2024 Cyclical Dreams
Photography: Jane Doe
© 2024 Jane Doe"""
    ROWS = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === name);
  return g ? { kind: (g.className.match(/dci-kind-(\\w+)/) || [])[1] || '', rows: [...g.querySelectorAll('tr.dci-row')].map(r => [r.querySelector('.dci-drole').dataset.raw.trim(),
    (r.querySelector('[data-f=credit]') || { value: '' }).value, (r.querySelector('[data-act=level][aria-pressed=true]') || { dataset: {} }).dataset.level || '']) } : null; }"""
    COLS = "[...document.querySelectorAll('[data-el=works] th[data-colhead] .dci-mx-colname')].map(x => x.textContent.replace(/\\s+/g, ' ').trim())"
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
        H.settle(pg, 2500)
        pg.evaluate("document.querySelectorAll('tr.dci-row [data-act=row-open], tr.dci-row .dci-row-open').forEach(b => b.click())")
        H.settle(pg, 500)
        cols = pg.evaluate(COLS)
        anna = pg.evaluate(ROWS, 'Anna Neu')
        place = pg.evaluate(ROWS, 'Tonart Studio')
        tonart = pg.evaluate(ROWS, 'Tonart')
        cd = pg.evaluate(ROWS, 'Cyclical Dreams')
        jd = pg.evaluate(ROWS, 'Jane Doe')
        box = pg.evaluate("(document.querySelector('[data-el=dglineup] strong') || {}).textContent || ''")
        print('A) Spalten:', cols)
        print('B) Anna Neu:', anna)
        print('C) Tonart Studio:', place, '| Tonart:', tonart, pg.evaluate("[...document.querySelectorAll('section.dci-group')].filter(g => /Tonart/.test(g.textContent)).map(g => g.querySelector('.dci-gname').textContent.replace(/\\s+/g, ' ').slice(0, 120) + ' | ' + [...g.querySelectorAll('tr.dci-row')].map(r => r.textContent.replace(/\\s+/g, ' ').slice(0, 100)).join(' # '))"))
        print('D) Cyclical Dreams:', cd, '| Cid Doe:', pg.evaluate(ROWS, 'Cid Doe'))
        print('E) Frage:', box)
        results.append(any('Cid Doe' in c for c in cols))
        results.append(bool(anna) and sum(1 for r in anna['rows'] if r[0] in ('Producer', 'Produced By')) == 1)
        results.append(bool(place) and place['kind'] == 'place' and sorted(r[0] for r in place['rows']) == ['Mixed At', 'Recorded At'] and not tonart)
        print('   Jane Doe:', jd)
        results.append(bool(cd) and cd['kind'] == 'label' and bool(jd) and jd['kind'] == 'artist')
        results.append(box == 'Who plays on which tracks? (pasted text: lineup and track credits)')  # (3.220.0, S468)
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    H.LTS.clear()
    H.LTS.update(lts0)
    H.LINKED['link_type'] = linked0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_dgexcl3134r():
    """Credits Importer 3.134.0 (review of Z-DGEXCL, Z-LINEUPALL), a pasted text: "Produced by John Smith (track 1)" and "Producer: John Smith
    (track 3)" two rows (lines of tracks of one text); "Photography: Ann Lee" and "Cover photo: Ann Lee" not left out as the same line (another role credit) – one photography with the task "cover
    photo" since 3.338.0 (S952); "Michael Novak" and
    "Michal Novak" two people; lines of tracks that only add ("Track 2: Anna Neu – vocals", "Track 3: Bob Roe – percussion") ask no lineup
    question; "Vocals on tracks 2, 4 by Jane Doe, arranged by Writer Z" – the arranger stays on the recordings."""
    H.TITLES[:] = ['One', 'Two', 'Three', 'Four']
    TEXT = """Produced by John Smith (track 1)
Producer: John Smith (track 3)
Photography: Ann Lee
Cover photo: Ann Lee
Michael Novak – piano
Michal Novak – piano
Anna Neu – bass
Bob Roe – drums
Track 2: Anna Neu – vocals
Track 3: Bob Roe – percussion
Vocals on tracks 2, 4 by Jane Doe, arranged by Writer Z"""
    ROWS = """(name) => { const g = [...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === name);
  return g ? [...g.querySelectorAll('tr.dci-row')].map(tr => [tr.querySelector('.dci-drole').dataset.raw.trim(),
    [...document.querySelectorAll(`tr[data-tracksrow="${tr.dataset.row}"] input[data-f=track]:checked`)].map(c => Number(c.dataset.i) + 1)]) : null; }"""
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
        H.settle(pg, 2500)
        pg.evaluate("document.querySelectorAll('tr.dci-row [data-act=row-open], tr.dci-row .dci-row-open').forEach(b => b.click())")
        H.settle(pg, 500)
        js = pg.evaluate(ROWS, 'John Smith')
        al = pg.evaluate(ROWS, 'Ann Lee')
        names = pg.evaluate("[...document.querySelectorAll('section.dci-group .dci-gname strong')].map(x => x.textContent.trim())")
        box = pg.evaluate("!!document.querySelector('[data-el=dglineup]')")
        wz = pg.evaluate(ROWS, 'Writer Z')
        print('A) John Smith:', js, '| Ann Lee:', al, '| Novak:', [n for n in names if 'Novak' in n], '| Frage:', box, '| Writer Z:', wz)
        # ((3.134.0) two lines of tracks of one text stay two credits – the blocks of tracks of a text name a person per track)
        results.append(js is not None and len(js) == 2 and sorted(r[1] for r in js) == [[1], [3]])
        results.append(al is not None and len(al) == 1 and al[0][0] == 'Photography')  # ((3.338.0) S952: one, with the task)
        results.append(sorted(n for n in names if 'Novak' in n) == ['Michael Novak', 'Michal Novak'])
        results.append(not box)
        results.append(wz is not None and any(r[0] == 'Arranged By' for r in wz))
        print('Fehler:', errs)
        results.append(not errs)
        b.close()
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_freetext3146():
    """Credits Importer 3.146.0 (collected items Z-PROMO … Z-AFFIL, rules S246–S262; asked 2026-11-14 13:10 and 2026-11-16 07:31, answers
    up to 2026-11-16 08:23), in Node – free texts of every source:
    A) Aumega Project (Bandcamp): "More X on Y & Z - RECORDS" with titles and links below – other releases and links (no credit, no
       "turntable"); the genres line and "Aumega Project - AP - 0432" (the label's page; MusicBrainz has no number) left out; "Thanks to
       Potatoe Jones for again contributing electric violin, viola and guitar." – three credits, additional, marked; James Olski artwork.
    B) Carton Records: "name | instrument" read; names in small letters in the usual spelling ("Romain de Ferron", as written kept);
       "with the help of aurore debret on change" – assistant mixing on “Change”; "artwork by A (watercolors, drawings) and B
       (infographic)" – illustration [watercolors, drawings], design [infographic]; "omertà logo by …" – logo; the coproduction – the
       labels (left out); "supports: cnm, scpp and drac aura" – supported by (S208); nothing not recognized.
    C) Heilung: "Recording Line-Up:" and three names – performers (members, lineup), the heading left out.
    D) maya ongaku (YouTube): "maya ongaku are" + the names below – performers; the part after "************" – all other releases and
       links; "Label : …" left out; "(WWW)" and "(StudioMASS)" companies after a name (no part of it) – StudioMASS mastered at too.
    E) The first paragraph of prose with "(Blue Souls)" is prose. F) Not taken: "Jane Doe - Music" (a role), "Line-up:" with roles
       below, "Thanks to X for everything", "A | B" without roles, "Mixed by X, with the help of Y" without a track. G) S246–S262 off: as before."""
    node = r"""
const OFF = process.argv[3] ? JSON.parse(process.argv[3]) : null;
global.localStorage = { getItem: (k) => (OFF && k === 'dci-rules-off' ? JSON.stringify(OFF) : null), setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const isRole = (phrase) => { const p = m.parseRoleNotation(phrase)[0]; if (!p || !p.base || /\d/.test(p.base)) return false;
  const r = m.mapRole(p.base, p.mods); return !!(r.rule && r.rule !== 'R096' && !r.fallback) || !!r.translated
  || /^(?:additional\s+)?(piano|bass|guitar|drums|vocals|voice|synth|synthesizers|keyboards|electronics|metallophone|percussions?|violin|electric violin|viola|performer)$/i.test(p.base); };
const isCompanyRole = (role) => /copyright|phonographic|published|distributed|recorded at|mixed at|mastered at|engineered at|produced at|supported by/i.test(role) && !!m.mapCompanyRole(role).rule;
const out = JSON.parse(process.argv[2]).map((c) => {
  const r = m.SOURCES.text.parse(c.text, { isRole, isCompanyRole, resolveTracks: () => null, artistNames: c.artists || [], titleNames: c.titles || [],
    trackTitles: c.titles || [], labelNames: c.labels || [], catnos: c.catnos || [] });
  return { credits: r.credits.map((x) => [x.who.name, x.role, (x.tracks && x.tracks.spec) || '', x.thanksFor ? 'thanks' : '', x.lineup ? 'lineup' : '', x.affil || '', x.who.caseFrom || '']),
    companies: r.companies.map((x) => [x.who.name, x.role]), unrecognized: r.unrecognized, ignored: r.ignored.map((i) => [i.why, i.text, i.catno || '', (i.labels || []).join('|')]) };
});
console.log(JSON.stringify(out));
"""
    AUM = ('Kosmische Musik, Krautrock, Synthwave (U.S.A.)\nwww.aumegaproject.com/artists/yakuza-jacuzzi\n\n'
           'Thanks to Potatoe Jones for again contributing electric violin, viola and guitar.\nArtwork by James Olski\n\n'
           'More Yakuza Jacuzzi on Aumega Project & 23 STAB WOUNDS - RECORDS\nSquid Business\naumegaproject.bandcamp.com/album/squid-business\n'
           'Bazooka\n23stabwounds-records.bandcamp.com/album/bazooka\nSame\n23stabwounds-records.bandcamp.com/album/yakuza-jacuzzi\n\n'
           'Aumega Project - AP - 0432\n')
    CARTON = ('pierre bujeau | guitar\nromain de ferron | keyboards, synthesizers, electronics\nflorence giroud | voice, metallophone\n'
              'jonathan grandcollot | drums, percussions, electronics\nromain hervault | bass\njérémie sauvage | bass\n\n'
              'recorded by manu laffeach at chaudelande studio\n'
              'all tracks mixed by romain hervault and antoine bellini, with the help of aurore debret on change\n'
              'mastering by jose guerrero at plataforma continental mastering\n'
              'artwork by florence giroud (watercolors, drawings) and pierre bujeau (infographic)\nomertà logo by jérémie sauvage\n\n'
              'this album is a coproduction between carton records, standard in-fi & zamzamrec\n\nsupports: cnm, scpp and drac aura\n')
    HEIL = 'Produced, engineered, mixed and mastered at LAVA Studio by Christopher Juul.\n\nRecording Line-Up:\nKai Uwe Faust\nChristopher Juul\nMaria Franz\n'
    YT = ('maya ongaku are\nTsutomu Sonoda, Shoei Ikeda, Ryota Takano\n\nLighting : Saki Ichijo (WWW)\nMix : Tsutomu Sonoda\n'
          'Mastering : Soushi Mizuno (StudioMASS)\nLabel : Bayon production, Guruguru Brain\n\n************ ************ ************\n'
          '1st EP『Electronic Phantoms』\nJapan : (https://shop.example.jp/items/66...)\nStream & Download : ( https://maya.example.to/EP_m)\n\n'
          '≪Follow “maya ongaku” Here ≫\n・Instagram : ( https://www.instagram.com/maya_ongaku... )\n≪Info≫\n・linktree : ( https://x.gd/juQVN )\n')
    PROSE = ('Without premeditation nor haste, Omertà re-emerges with its third album, Âmes Bleues (Blue Souls), gracefully deepening its own unique furrow, '
             'between lyrically rich songs and singular harmonic explorations.\n\nAfter ambling through the Corsican air currents and immersing itself in smoke, '
             'Omertà continues to unfold its geographical and sensory music, seemingly finding its reach in the suspension inherent in the subtle tension it produces.\n\nThe group expands its sonic palette with soothing and psychedelic harmonic '
             'sequences, summoning the infinitely poetic through fluid, repetitive motifs transmogrified into songs.\n\nThis latest album invites us to '
             'transcend, to observe the world in its purest form, from the height of church steeples or simply to contemplate a sky that already contains everything.\n')
    NEG = ('Jane Doe - Music\n\nLine-up:\nAl Bee – guitar\nCy Dee – drums\n\nThanks to Ed Eff for everything.\n\nApples | Pears\n\n'
           'Mixed by Gus Hay, with the help of Ian Jay\n')
    # (review) what must stay a credit
    NEG2 = ('Heilung are:\nKai Uwe Faust – vocals\n\nGuitar - John Doe https://johndoe.bandcamp.com\n\n***\n\nMastered by Max Mast\nwww.maxmast.com/mastering\n\n'
            'Debut album produced by Pro Ducer (www.producer.com)\n\nVocals – Bob Smith (UK)\n\nRecorded and mixed by Al Bee, assisted by Cy Dee\n\n'
            'Support: Sue Port, Ann Other\n\nMary Whitehouse, Tom Moorhouse\n\nProduced by Joe Bloggs at Sun Studio - SUN 123\n\n'
            'Thanks to Tim Tom for contributing guitar.\n\nTim Tom – guitar\n')
    OFF = ['S246', 'S247', 'S248', 'S249', 'S250', 'S251', 'S252', 'S253', 'S254', 'S255', 'S256', 'S257', 'S258', 'S259', 'S260', 'S261', 'S262']
    cases = [{'text': AUM, 'artists': ['More Yakuza Jacuzzi'], 'labels': ['Aumega Project']},
             {'text': CARTON, 'artists': ['Omertà'], 'titles': ['Intermède', 'Bleuité', 'Change']},
             {'text': HEIL, 'artists': ['Heilung']},
             {'text': YT, 'artists': ['maya ongaku']},
             {'text': PROSE, 'artists': ['Omertà'], 'titles': ['Âmes Bleues']},
             {'text': NEG, 'artists': ['Somebody']},
             {'text': NEG2, 'artists': ['Heilung'], 'catnos': ['SUN 123']}]
    off_cases = [{'text': AUM, 'artists': ['More Yakuza Jacuzzi'], 'labels': ['Aumega Project']},
                 {'text': CARTON, 'artists': ['Omertà'], 'titles': ['Change']}]
    g = []
    for cs, off in ((cases, None), (off_cases, OFF)):
        js = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(cs)] + ([json.dumps(off)] if off else []), capture_output=True, text=True)
        if js.returncode:
            print(js.stderr[-2000:])
            print('Ergebnis: FEHLER [node]')
            return
        g += json.loads(js.stdout)
    for k, x in enumerate(g):
        print(f'-- {k}', 'credits:', x['credits'])
        print('   companies:', x['companies'], '| unrecognized:', x['unrecognized'])
        print('   ignored:', [i[0] for i in x['ignored']], [i[2:] for i in x['ignored'] if i[2] or i[3]])
    results = []
    a, c, h, y, pr, ng, n2, aoff, coff = g
    why = lambda x: [i[0] for i in x['ignored']]
    cr = lambda x, name: [r for r in x['credits'] if r[0] == name]
    # A)
    results.append(why(a).count('promo') == 7 and 'genres' in why(a) and ['catnoNew', 'Aumega Project - AP - 0432', 'AP-0432', ''] in a['ignored']
                   and not a['unrecognized'] and [r[1] for r in cr(a, 'Potatoe Jones')] == ['Additional electric violin', 'Additional viola', 'Additional guitar']
                   and all(r[3] == 'thanks' for r in cr(a, 'Potatoe Jones')) and [r[1] for r in cr(a, 'James Olski')] == ['Artwork By']
                   and not any('Yakuza' in r[0] or 'STAB' in r[0] for r in a['credits']))
    # B)
    names = {r[0] for r in c['credits']}
    results.append({'Pierre Bujeau', 'Romain de Ferron', 'Florence Giroud', 'Jonathan Grandcollot', 'Romain Hervault', 'Jérémie Sauvage', 'Aurore Debret'} <= names
                   and ['Romain de Ferron', 'keyboards', '', '', '', '', 'romain de ferron'] in c['credits']
                   and any(r[0] == 'Aurore Debret' and r[1] == 'assistant mixing' and r[2] == '“change”' for r in c['credits'])
                   and any(r[0] == 'Florence Giroud' and r[1] == 'Illustration [watercolors, drawings]' for r in c['credits'])
                   and any(r[0] == 'Pierre Bujeau' and r[1].startswith('Design [infographic]') for r in c['credits'])
                   and any(r[0] == 'Jérémie Sauvage' and r[1].startswith('Logo') for r in c['credits'])
                   and ['labels', 'this album is a coproduction between carton records, standard in-fi & zamzamrec', '', 'carton records|standard in-fi|zamzamrec'] in c['ignored']
                   and [x for x in c['companies'] if x[1] == 'Supported By'] == [['cnm', 'Supported By'], ['scpp', 'Supported By'], ['drac aura', 'Supported By']]
                   and not c['unrecognized'])
    # C)
    results.append([r[0] for r in h['credits'] if r[4] == 'lineup'] == ['Kai Uwe Faust', 'Christopher Juul', 'Maria Franz'] and 'heading' in why(h) and not h['unrecognized'])
    # D)
    results.append([r[0] for r in y['credits'] if r[1] == 'Performer'] == ['Tsutomu Sonoda', 'Shoei Ikeda', 'Ryota Takano']
                   and why(y).count('promo') == 8 and 'labels' in why(y) and not y['unrecognized']
                   and ['Saki Ichijo', 'Lighting', '', '', '', 'WWW', ''] in y['credits'] and any(r[0] == 'Soushi Mizuno' and r[5] == 'StudioMASS' for r in y['credits'])
                   and ['StudioMASS', 'Mastered At'] in y['companies'])
    # E)
    results.append(why(pr).count('prose') == 4 and not pr['unrecognized'])
    # F)
    results.append(any(r[0] == 'Jane Doe' for r in ng['credits']) and not any(r[4] == 'lineup' for r in ng['credits']) and ['Al Bee', 'guitar', '', '', '', '', ''] in ng['credits']
                   and 'thanks' in why(ng) and 'Apples | Pears' in ng['unrecognized'] and not any(r[0] == 'Ian Jay' and 'assistant' in r[1] and r[2] for r in ng['credits']))
    # F2) (review)
    f2 = [[r[0], r[1]] for r in n2['credits']]
    print('F2)', f2, n2['companies'], why(n2), n2['unrecognized'])
    results.append(['Kai Uwe Faust', 'vocals'] in f2 and ['John Doe', 'Guitar'] in f2 and any(r[0] == 'Max Mast' for r in f2) and any(r[0] == 'Pro Ducer' for r in f2)
                   and ['Bob Smith', 'Vocals', '', '', '', '', ''] in n2['credits'] and ['Cy Dee', 'assistant recording'] in f2 and ['Cy Dee', 'assistant mixing'] in f2
                   and not any(x[1] == 'Supported By' for x in n2['companies']) and 'genres' not in why(n2) and any(r[0] == 'Joe Bloggs' for r in f2)
                   and 'catno' not in why(n2) and ['Tim Tom', 'guitar'] in f2 and not any(r[3] for r in n2['credits']) and 'thanks' in why(n2))
    # G)
    results.append('promo' not in why(aoff) and 'genres' not in why(aoff) and not any(r[3] for r in aoff['credits'])
                   and any('|' in u for u in coff['unrecognized']) and not any(r[6] for r in coff['credits']))
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_video3147():
    """Credits Importer 3.147.0 (collected items Z-VIDEOCREW, Z-YMDDOT, Z-LIVEEVENT; rules R119, S263, S264, D035; answers of 2026-11-16 07:31,
    07:46), in Node: A) the roles of a video – "DP" cinematographer, "VJ" VJ, "PA" sound credited "PA", "PA Assistant" sound with assistant,
    "Live Production" producer credited "live production", "Title Logo" design credited as written, "Colorist" and "Stage" miscellaneous
    support credited as written, "Promoter" left out (Skip); with S263 off "Colorist" left out (Skip), "DP" still cinematographer; "Edited By"
    stays editor, "Management" misc. B) "2024.12.15", "2024/12/15", "2024年12月15日" are days, "2024年3月" a month, "2024.13.15" none.
    C) "“Water Dream” at Electronic Phantoms Tour 2024" / "SHIBUYA WWWX 2024.12.15": a live head (song, event, venue, day), both lines
    left out as such; with S264 off not."""
    node = r"""
const OFF = process.argv[2] ? JSON.parse(process.argv[2]) : null;
global.localStorage = { getItem: (k) => (OFF && k === 'dci-rules-off' ? JSON.stringify(OFF) : null), setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const roles = ['DP', 'VJ', 'PA', 'PA Assistant', 'Live Production', 'Title Logo', 'Colorist', 'Stage', 'Promoter', 'Edited By', 'Management', 'Cinematographer', 'Lighting', 'Lighting Design', 'Hair', 'Booking'];
const map = Object.fromEntries(roles.map((r) => { const x = m.mapRole(r, []); return [r, [x.rule, x.types, x.flags, x.credit, x.level]]; }));
const dates = Object.fromEntries(['2024.12.15', '2024/12/15', '2024年12月15日', '2024年3月', '2024.13.15', 'v2024.1.2', 'Firmware 2023.10.1', '2024.12.15-2024.12.16', '2024年12月15日〜16日'].map((t) => [t, m.findDates(t).map((d) => [d.rule, d.value.begin])]));
const isRole = (phrase) => { const p = m.parseRoleNotation(phrase)[0]; if (!p || !p.base) return false; const r = m.mapRole(p.base, p.mods); return !!(r.rule && r.rule !== 'R096' && !r.fallback); };
const r = m.SOURCES.text.parse('“Water Dream” at Electronic Phantoms Tour 2024\nSHIBUYA WWWX 2024.12.15\n\nMix : Tsutomu Sonoda\n', { isRole, isCompanyRole: () => false, resolveTracks: () => null, artistNames: ['maya ongaku'] });
// ((review) no live head: a dated credit below, "from the album", and a stage that is no person
const neg = ['“Water Dream” at Tour 2024\nMix: Tsutomu Sonoda 2024.12.15', '“Song” from the forthcoming LP out 2024.12.15', 'Stage: Main Stage\nLocations: Berlin, Paris']
  .map((t) => m.SOURCES.text.parse(t, { isRole, isCompanyRole: () => false, resolveTracks: () => null, artistNames: [] }))
  .map((x) => ({ live: x.liveHeads, credits: x.credits.map((c) => [c.who.name, c.role]) }));
const one = m.SOURCES.text.parse('“Song” live at Café Oto, 12 May 2019', { isRole, isCompanyRole: () => false, resolveTracks: () => null, artistNames: [] }).liveHeads;
console.log(JSON.stringify({ map, dates, live: r.liveHeads, ignored: r.ignored.map((i) => i.why), unrec: r.unrecognized, neg, one }));
"""
    outs = []
    for off in (None, ['S263', 'S264']):
        js = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js')] + ([json.dumps(off)] if off else []), capture_output=True, text=True)
        if js.returncode:
            print(js.stderr[-2000:])
            print('Ergebnis: FEHLER [node]')
            return
        outs.append(json.loads(js.stdout))
    on, off = outs
    for k, v in on['map'].items():
        print('  ', k, v, '| S263 aus:', off['map'][k])
    print('B)', on['dates'])
    print('C)', on['live'], on['ignored'], on['unrec'], '| S264 aus:', off['live'], off['unrec'])
    print('D)', on['neg'], on['one'], '| S263 aus:', off['map']['Lighting'], off['map']['Hair'])
    mp, mo = on['map'], off['map']
    results = [
        mp['DP'][0] == 'R119' and mp['DP'][1] == ['cinematographer'] and mp['Cinematographer'][1] == ['cinematographer']
        and mp['PA'][1] == ['sound'] and mp['PA'][3] == 'PA' and mp['PA Assistant'][1] == ['sound'] and 'assistant' in mp['PA Assistant'][2]
        and mp['Live Production'][1] == ['producer'] and mp['Live Production'][3] == 'live production' and 'design' in mp['Title Logo'][1] and mp['Title Logo'][3] == 'Title Logo'
        and mp['Colorist'][1] == ['misc'] and mp['Colorist'][3] == 'Colorist' and mp['Stage'][1] == ['misc'] and mp['Promoter'][4] == 'skip'
        and mp['Edited By'][1] == ['editor'] and mp['Management'][1] == ['misc'],
        mo['Colorist'][4] == 'skip' and mo['Colorist'][1] == [] and mo['DP'][1] == ['cinematographer'],
        [x[0] for x in on['dates']['2024.12.15']] == ['D035'] and on['dates']['2024.12.15'][0][1] == {'year': 2024, 'month': 12, 'day': 15}
        and on['dates']['2024/12/15'][0][1]['day'] == 15 and on['dates']['2024年12月15日'][0][1]['day'] == 15
        and on['dates']['2024年3月'][0][1] == {'year': 2024, 'month': 3, 'day': None} and not on['dates']['2024.13.15'],
        len(on['live']) == 1 and on['live'][0]['song'] == 'Water Dream' and on['live'][0]['event'] == 'Electronic Phantoms Tour 2024' and on['live'][0]['venue'] == 'SHIBUYA WWWX'
        and on['live'][0]['date']['begin'] == {'year': 2024, 'month': 12, 'day': 15} and on['ignored'].count('liveHead') == 2 and not on['unrec'],
        not off['live'] and len(off['unrec']) == 2,
        # D) (review) VJ misc; ([3.276.0] S722) S263 off leaves out the old misc words too (until 3.275.0 R095 kept them: videooff3276 has both);
        # "Lighting Design" misc, "Booking" booking; versions no dates; periods
        mp['VJ'][1] == ['misc'] and mp['VJ'][3] == 'VJ' and mo['Lighting'][1] == [] and mo['Lighting'][0] == 'R119' and mo['Hair'][4] == 'skip'
        and mp['Lighting Design'][1] == ['misc'] and mp['Booking'][0] == 'R087'
        and not on['dates']['v2024.1.2'] and not on['dates']['Firmware 2023.10.1']
        and on['dates']['2024.12.15-2024.12.16'][0][1]['day'] == 15 and on['dates']['2024年12月15日〜16日'][0][0] == 'D035',
        not on['neg'][0]['live'] and not on['neg'][1]['live']
        and not any(c[0] in ('Main Stage', 'Berlin', 'Paris') for c in on['neg'][2]['credits'])
        and len(on['one']) == 1 and on['one'][0]['venue'] == 'Café Oto' and on['one'][0]['event'] == '',
    ]
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_texts3194():
    """Credits Importer 3.194.0 (collected items Z-SHOPMORE, Z-COMMISSIONED, Z-PACKAGEDESIGN, Z-KIRAMEKI, Z-LITTLEINST; rules S345–S348, S350),
    in Node: A) the shop's lines of gurugurubrain / Castles in Space left out as "shop", the line that goes on below them too; B) Industrial
    Growth: the commission of the line that names its tracks (all but "Heavy Industry" and "Industrial Unrest"), no date, no "Netherlands",
    the sentence of the prose left out as the same commission; C) "Glass mastered CD edition … digisleeve designed by Gordon Chapman-Fox" –
    design by him, no role credit; D) ☆Kirameki Melody☆: "all music is improvised" – both guitarists composers (improvisations), the heading
    of the group, "recorded live at environment 0g (Osaka ) 5th Aug. 2025" – the place environment 0g; E) "Instruments [Little Instruments]"
    – the role "Little Instruments"; F) with S345–S348 off as before."""
    node = r"""
const OFF = process.argv[2] ? JSON.parse(process.argv[2]) : null;
global.localStorage = { getItem: (k) => (OFF && k === 'dci-rules-off' ? JSON.stringify(OFF) : null), setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const isRole = (phrase) => { const p = m.parseRoleNotation(phrase)[0]; if (!p || !p.base) return false; const r = m.mapRole(p.base, p.mods); return !!(r.rule && r.rule !== 'R096' && !r.fallback) || /^(?:guitars?|bass|drums|synth|fx)$/i.test(p.base); };
const isCompanyRole = (role) => /copyright|phonographic|published|recorded at|mixed at|mastered at|commissioned/i.test(role);
const titles = ['This Machine', 'The Wire', 'Heavy Industry', 'Parkside', 'Industrial Unrest'];
const resolveTitles = (ts) => { const ix = new Set(); const un = []; ts.forEach((x) => { const i = titles.findIndex((y) => y.toLowerCase() === String(x).toLowerCase()); if (i >= 0) ix.add(i); else un.push(x); }); return { indexes: ix, unresolved: un }; };
const ctx = { isRole, isCompanyRole, resolveTracks: () => null, resolveTitles, trackTitles: titles, artistNames: [] };
const parse = (t, c = ctx) => m.SOURCES.text.parse(t, c);
const shop = parse('Also available on our webstore: gurugurubrain.space\n\nPLEASE SEE OUR SHIPPING POLICY IF YOU ARE NOT LOCATED IN EUROPE, UK OR USA AND WANT TRACKING NUMBER AND INSURANCE : gurugurubrain.bandcamp.com/policies\n\nPlease allow for time taken while we await delivery from the pressing plant.\n\nThis is an exclusive bandcamp edition of 180 copies.\nAnd I\'m keeping two of them for the CiS archive. 🙂');
const rb = parse("The majority of the album is part of a suite that was commissioned by Roadburn Festival for the 2024 outing in Tilburg, Netherlands. The recorded album version of it has been in gestation since then.\n\nWritten, performed and produced by Gordon Chapman-Fox.\nAll tracks except 'Heavy Industry' and 'Industrial Unrest' were\ncomposed and commissioned for the 2025 Roadburn Festival.");
const pk = parse('Glass mastered CD edition of "Industrial Growth" housed in our six panel digisleeve designed by Gordon Chapman-Fox.');
const ki = parse('☆Kirameki Melody☆ (⭐︎きらめきメロディ⭐︎) :\nSUPER ULTRA HYPER ULTIMATE-HAKO- (箱) : guitar\nKawabata Makoto (河端一) : guitar\n\nall music is improvised\nrecorded live at environment 0g (Osaka ) 5th Aug. 2025\nproduced & edited by Kawabata Makoto', { ...ctx, trackTitles: [] });
const li = m.parseRoleNotation('Instruments [Little Instruments]')[0];
const out = (r) => ({ credits: r.credits.map((c) => [c.who.name, c.role, c.improv ? 'improv' : '']), companies: r.companies.map((c) => [c.who.name, c.role, c.tracks ? c.tracks.indexes : null, c.date || null]),
  unrec: r.unrecognized.map((u) => String(u.line || u)), ignored: r.ignored.map((i) => [i.why, String(i.text || '').slice(0, 40)]) });
console.log(JSON.stringify({ shop: out(shop), rb: out(rb), pk: out(pk), ki: out(ki), li: [li.base, li.mods] }));
"""
    outs = []
    for off in (None, ['S345', 'S346', 'S347', 'S348', 'S350']):
        js = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js')] + ([json.dumps(off)] if off else []), capture_output=True, text=True)
        if js.returncode:
            print(js.stderr[-2000:])
            print('Ergebnis: FEHLER [node]')
            return
        outs.append(json.loads(js.stdout))
    on, off = outs
    for k in ('shop', 'rb', 'pk', 'ki', 'li'):
        print(k, on[k], '\n   aus:', off[k])
    results = [
        not on['shop']['unrec'] and [w for w, _ in on['shop']['ignored']] == ['shop', 'shop', 'shop', 'edition', 'shop'] and len(off['shop']['unrec']) >= 4,
        on['rb']['companies'] == [['Roadburn Festival', 'Commissioned By', [0, 1, 3], None]] and not any(c[0] == 'Netherlands' for c in on['rb']['credits'] + on['rb']['companies'])
        and any(w == 'commissionAgain' for w, _ in on['rb']['ignored']),
        on['pk']['credits'] == [['Gordon Chapman-Fox', 'Design By', '']] and off['pk']['credits'] != on['pk']['credits'],
        sorted(c[0] for c in on['ki']['credits'] if c[1] == 'Composed By' and c[2] == 'improv') == ['Kawabata Makoto', 'SUPER ULTRA HYPER ULTIMATE-HAKO-']
        and any(c[0] == 'environment 0g' and c[1] == 'Recorded At' for c in on['ki']['companies']) and not on['ki']['unrec']
        and any(w == 'groupHeading' for w, _ in on['ki']['ignored']),
        on['li'] == ['Little Instruments', []] and off['li'][0] == 'Instruments',
    ]
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_texts3197():
    """Credits Importer 3.197.0 (collected items Z-COMMISSIONPROSE, Z-PARTSCOPE; rules S346, S361), in Node: A) the sentence of the prose
    alone ("The majority of the album is part of a suite that was commissioned by Roadburn Festival …") – the commission is read (before,
    it was left out as the same as itself), marked "The majority of the album"; B) "Most of the songs were mixed by John Smith." – Mixed By,
    marked, no role credit from the words before it; "Mixed by John Smith." not marked; C) "Saxophon: Jane Doe (teilweise)" marked
    "teilweise"; "Jane Doe - saxophone (tracks 1, 2)" (its tracks) not; D) S361 off: none marked."""
    node = r"""
const OFF = process.argv[2] ? JSON.parse(process.argv[2]) : null;
global.localStorage = { getItem: (k) => (OFF && k === 'dci-rules-off' ? JSON.stringify(OFF) : null), setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const isRole = (phrase) => { const p = m.parseRoleNotation(phrase)[0]; if (!p || !p.base) return false; const r = m.mapRole(p.base, p.mods); return !!(r.rule && r.rule !== 'R096' && !r.fallback) || /^(?:saxophone|saxophon)$/i.test(p.base); };
const isCompanyRole = (role) => /commissioned/i.test(role);
const ctx = { isRole, isCompanyRole, resolveTracks: () => new Set([0, 1]), resolveTitles: () => null, artistNames: [], trackCount: 5 };
const one = (t) => { const r = m.SOURCES.text.parse(t, ctx); return [...r.credits.map((c) => [c.who.name, c.role, c.partScope || '']), ...r.companies.map((c) => [c.who.name, c.role, c.partScope || ''])]; };
console.log(JSON.stringify(['The majority of the album is part of a suite that was commissioned by Roadburn Festival for the 2024 outing in Tilburg, Netherlands.',
  'Most of the songs were mixed by John Smith.', 'Mixed by John Smith.', 'Saxophon: Jane Doe (teilweise)', 'Jane Doe - saxophone (tracks 1, 2)'].map(one)));
"""
    outs = []
    for off in (None, ['S361']):
        js = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js')] + ([json.dumps(off)] if off else []), capture_output=True, text=True)
        if js.returncode:
            print(js.stderr[-2000:])
            print('Ergebnis: FEHLER [node]')
            return
        outs.append(json.loads(js.stdout))
    on, off = outs
    print('an: ', on, '\naus:', off)
    results = [
        on[0] == [['Roadburn Festival', 'Commissioned By', 'The majority of the album']],
        on[1] == [['John Smith', 'Mixed By', 'Most of the songs']] and on[2] == [['John Smith', 'Mixed By', '']],
        on[3] == [['Jane Doe', 'Saxophon', 'teilweise']] and on[4] == [['Jane Doe', 'saxophone', '']],
        all(x[2] == '' for r in off for x in r),
    ]
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_booklets3198():
    """Credits Importer 3.198.0 (collected items Z-INSTRNONAME, Z-SHAREDHEADFIX, Z-EQUIPMENT, Z-INSTRTYPO, Z-TITLEWRITTEN, Z-NAMEDASHTRACKS,
    Z-SURNAMESHARED, Z-FORLABEL, Z-PCLICENSE, Z-LEGALMORE; rules S362–S370), in Node – lines of five booklets:
    A) "BHAJAN BHOY is Ajay Saggar." + "Instrumentation : harmonium, guitar, bass guitar, piano, thumb piano." – Ajay Saggar plays each (not
       "guitar" a name, not "bass guitar" credited "guitar"); without the sentence: credits without a name (asked).
    B) "…; equipment: farfisa, ems London." left out as equipment; "Moog Syntheziser" a row that asks (no fantasy).
    C) "'Brain In A Fish Tank' written by Simon Posford, Raja Ram," / "Michele Adamson and Abigail Gorton" – four writers of track 1 only;
       "Track 2 written by Edgar Froese." – track 2.
    D) "Pete Callard - Electric Guitar on tracks 3, 5. Acoustic guitar on tracks 2, 3" – both, with their tracks.
    E) "Produced by Edgar Froese" + "…composed by Edgar and Jerome Froese." – Edgar Froese and Jerome Froese, no role credit;
       "Produced by Edgar Froese for Virgin Records;" in a paragraph – Produced For Virgin Records.
    F) "P&C 2026 Water Damage under license to 12XU and Cardinal Fuzz." – ℗ and © Water Damage, licensed to both; "Published by Water Damage
       the band from Texas LLC."; "… written by Scott Asheton ©BMG Rights Management, Warner Chappell Music, Inc." – publishers, not writers.
    G) "Barcode: 630883005627", "LC 02112", "UK: TAND 5", "The copyright in this recording is owned by …" left out as legal;
       "℗2013 Twisted Records Ltd. TWSCD45" – Twisted Records Ltd.
    H) S362–S370 off: as before (A: the line not recognized)."""
    node = r"""
const OFF = process.argv[2] ? JSON.parse(process.argv[2]) : null;
global.localStorage = { getItem: (k) => (OFF && k === 'dci-rules-off' ? JSON.stringify(OFF) : null), setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const WORDS = /^(?:harmonium|guitar|bass guitar|piano|thumb piano|organ|keyboards|electric guitar|acoustic guitar|drums|vocals|flute)$/i;
const isRole = (phrase) => { const p = m.parseRoleNotation(phrase)[0]; if (!p || !p.base || /\d/.test(p.base)) return false; const r = m.mapRole(p.base, p.mods); return !!(r.rule && r.rule !== 'R096' && !r.fallback) || WORDS.test(p.base); };
const isCompanyRole = (role) => /copyright|phonographic|published|recorded at|licensed|produced for/i.test(role);
const titles = ['Brain in a Fish Tank', 'Second', 'Third', 'Fourth', 'Fifth'];
const resolveTitles = (ts) => { const ix = new Set(); const un = []; ts.forEach((x) => { const i = titles.findIndex((y) => y.toLowerCase() === String(x).toLowerCase()); if (i >= 0) ix.add(i); else un.push(x); }); return { indexes: ix, unresolved: un }; };
const resolveTracks = (s) => { const set = new Set(); String(s).replace(/\b(?:tracks?)\b/gi, '').split(/\s*(?:,|&|\band\b)\s*/).forEach((x) => { const n = Number(x); if (n) set.add(n - 1); }); return set.size ? set : null; };
const ctx = { isRole, isCompanyRole, resolveTracks, resolveTitles, trackTitles: titles, artistNames: ['Bhajan Bhoy'], trackCount: 5 };
const read = (t) => { const r = m.SOURCES.text.parse(t, ctx); return { cr: r.credits.map((c) => [c.who.name, c.role, c.tracks && c.tracks.all ? 'all' : [...((c.tracks && c.tracks.indexes) || c.tracks || [])], c.guess ? 'guess' : '']),
  co: r.companies.map((c) => [c.who.name, c.role]), ig: r.ignored.map((i) => i.why), un: r.unrecognized.length }; };
console.log(JSON.stringify({
  a: read('BHAJAN BHOY is Ajay Saggar.\n\nInstrumentation : harmonium, guitar, bass guitar, piano, thumb piano.'),
  a2: read('Instrumentation : harmonium, guitar, piano.'),
  b: read('Produced by Tangerine Dream; Engineer: Phil Becque; equipment: farfisa, ems London.\nChris Franke: Moog Syntheziser, Keyboards'),
  c: read("'Brain In A Fish Tank' written by Simon Posford, Raja Ram,\nMichele Adamson and Abigail Gorton\nTrack 2 written by Edgar Froese."),
  d: read('Pete Callard - Electric Guitar on tracks 3, 5. Acoustic guitar on tracks 2, 3'),
  e: read('Produced by Edgar Froese\nThe entire music material has been originally composed by Edgar and Jerome Froese.\nRecorded in December 1973 at the Manor; Produced by Edgar Froese for Virgin Records; Engineer: Phil Becque'),
  f: read('P&C 2026 Water Damage under license to 12XU and Cardinal Fuzz.\nPublished by Water Damage the band from Texas LLC.\n"Brain in a Fish Tank" written by Scott Asheton ©BMG Rights Management, Warner Chappell Music, Inc.'),
  g: read('Barcode: 630883005627\nLC 02112\nUK: TAND 5\nThe copyright in this recording is owned by Virgin Records Ltd ℗ 1974 Virgin Records Ltd\n℗2013 Twisted Records Ltd. TWSCD45'),
}));
"""
    outs = []
    for off in (None, ['S362', 'S363', 'S364', 'S365', 'S366', 'S367', 'S368', 'S369', 'S370']):
        js = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js')] + ([json.dumps(off)] if off else []), capture_output=True, text=True)
        if js.returncode:
            print(js.stderr[-2000:])
            print('Ergebnis: FEHLER [node]')
            return
        outs.append(json.loads(js.stdout))
    on, off = outs
    for k in on:
        print(k, on[k], '\n   aus:', off[k])
    a, b, c, d, e, f, g = (on[k] for k in 'abcdefg')
    results = [
        sorted(x[1] for x in a['cr'] if x[0] == 'Ajay Saggar') == sorted(['Performer', 'harmonium', 'guitar', 'bass guitar', 'piano', 'thumb piano']) and not a['un']
        and all(x[0] == '' for x in on['a2']['cr']) and len(on['a2']['cr']) == 3,
        'equipment' in b['ig'] and not any(x[0] in ('farfisa', 'ems London') for x in b['cr']) and any(x[0] == 'Chris Franke' and 'Syntheziser' in x[1] for x in b['cr']),
        sorted(x[0] for x in c['cr'] if x[2] == [0]) == ['Abigail Gorton', 'Michele Adamson', 'Raja Ram', 'Simon Posford'] and ['Edgar Froese', 'Written By', [1], ''] in c['cr'] and not c['un'],
        ['Pete Callard', 'Electric Guitar', [2, 4], ''] in d['cr'] and ['Pete Callard', 'Acoustic guitar', [1, 2], ''] in d['cr'],
        ['Edgar Froese', 'Composed By', 'all', ''] in e['cr'] and ['Jerome Froese', 'Composed By', 'all', ''] in e['cr'] and ['Virgin Records', 'Produced For'] in e['co']
        and not any('for Virgin' in x[0] for x in e['cr']),
        ['Water Damage', 'Phonographic Copyright (p)'] in f['co'] and ['12XU', 'Licensed To'] in f['co'] and ['Cardinal Fuzz', 'Licensed To'] in f['co']
        and ['Water Damage the band from Texas LLC', 'Published By'] in f['co'] and ['BMG Rights Management', 'Published By'] in f['co']
        and not any('BMG' in x[0] or x[0] == 'Inc' for x in f['cr']),
        g['ig'].count('legal') >= 4 and any(x[0].rstrip('.') == 'Twisted Records Ltd' and x[1] == 'Phonographic Copyright (p)' for x in g['co']) and not g['un'],
        off['a']['un'] == 1 and not any(x[1] == 'harmonium' for x in off['a']['cr']),
    ]
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_booklets3199():
    """Credits Importer 3.199.0 (collected items Z-COLUMNLINEUP, Z-SIDEHEAD, Z-TRACKDOTTIME, Z-REELTRACKS, Z-INITIALWRITERS, Z-ARTWORKMORE,
    Z-REMASTERPREFIX, Z-LIVEQUOTEPLACE, Z-TOURCREW, Z-LOGOTEXT; rules S371–S380), in Node – lines of booklets:
    A) a lineup in two columns ("Edgar Froese Keyboards & Electronic Instruments", "Zlatko "Z-Man" Perica Electric & Acoustic Guitar").
    B) "SIDE A" a heading, "Side C: Reel 43: Down on the Street" a line of the track list; "Electronics on Reel 45, 38 and 41." / "Electric
       Bass on Reel 43." – tracks 1, 2, 4 and track 3 of the same person; "“Down on the Street” written by …" – track 3.
    C) "Phaedra 16.45", "Mysterious Semblance At The Strand" / "Of Nightmares 10.35" – a track list (nothing not recognized).
    D) "Flashflood (J.Froese/E.Froese) TDI /Warner/Chappel" – Jerome and Edgar Froese writers of that track; TDI publisher of both tracks once.
    E) "CD Label image by X", "CD Front Cover by X ( from the … Series)", "Sleeve Booklet Photography by A and B", "Original Mask Sculpture …".
    F) "High definition digital remastering by X at Y", "DQC™ Mastering by X at Y", "Recorded live on April 23th 1997 at the "Dome …" in the
       city of Zabrze in Poland during …".
    G) A tour's crew left out, its recording engineer kept ("FOH Mix" left out); "CARDINAL FUZZ" (a label), "REPAIR" (the title), headings,
       the homepage, "This Live set runs without breaks or pauses." left out.
    H) S371–S380 off: the lineup and the crew not read as before."""
    node = r"""
const OFF = process.argv[2] ? JSON.parse(process.argv[2]) : null;
global.localStorage = { getItem: (k) => (OFF && k === 'dci-rules-off' ? JSON.stringify(OFF) : null), setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const WORDS = /^(?:keyboards|electronic instruments|electric guitar|acoustic guitar|percussion|electronics|electric bass)$/i;
const isRole = (phrase) => { const p = m.parseRoleNotation(phrase)[0]; if (!p || !p.base || /\d/.test(p.base)) return false; const r = m.mapRole(p.base, p.mods); return !!(r.rule && r.rule !== 'R096' && !r.fallback) || WORDS.test(p.base); };
const isCompanyRole = (role) => /copyright|phonographic|published|recorded at|mastered at|remastered at|licensed/i.test(role);
const mk = (titles, extra = {}) => ({ isRole, isCompanyRole, artistNames: ['Test Band'], trackCount: titles.length, trackTitles: titles, tracks: titles.map((title, i) => ({ title, pos: String(i + 1), length: (extra.lengths || [])[i] || 200000 })),
  resolveTracks: (s) => { const set = new Set(); String(s).replace(/\b(?:tracks?)\b/gi, '').split(/\s*(?:,|&|\band\b)\s*/).forEach((x) => { const n = Number(x); if (n && n <= titles.length) set.add(n - 1); }); return set.size ? set : null; },
  resolveTitles: (ts) => { const ix = new Set(); const un = []; ts.forEach((x) => { const k = String(x).toLowerCase(); const i = titles.findIndex((y) => y.toLowerCase() === k || y.toLowerCase().endsWith(': ' + k)); if (i >= 0) ix.add(i); else un.push(x); }); return { indexes: ix, unresolved: un }; },
  ...extra });
const read = (t, ctx) => { const r = m.SOURCES.text.parse(t, ctx); return { cr: r.credits.map((c) => [c.who.name, c.role, c.tracks && c.tracks.all ? 'all' : [...((c.tracks && c.tracks.indexes) || c.tracks || [])]]),
  co: r.companies.map((c) => [c.who.name, c.role, c.tracks ? [...(c.tracks.indexes || [])] : null]), ig: r.ignored.map((i) => i.why), un: r.unrecognized.map(String) }; };
const reel = ['Reel 45', 'Reel 38', 'Reel 43: Down on the Street', 'Reel 41'];
console.log(JSON.stringify({
  a: read('Edgar Froese Keyboards & Electronic Instruments\nZlatko "Z-Man" Perica Electric & Acoustic Guitar', mk(['A', 'B'])),
  b: read('REPAIR\n\nSide A: Reel 45\nSide C: Reel 43: Down on the Street\n\nRicardo Dias Gomes: Electronics on Reel 45, 38 and 41.\nElectric Bass on Reel 43.\n\n"Down on the Street" written by David Alexander and Scott Asheton', mk(reel, { releaseTitle: 'Repair' })),
  b2: read('SIDE A\n1) Africa Cup Of Nations (5,51)\n2) Palidena (3,56)\n\nCARDINAL FUZZ', mk(['Africa Cup of Nations', 'Palidena'], { labelNames: ['Cardinal Fuzz'] })),
  c: read('Phaedra 16.45\nMysterious Semblance At The Strand\nOf Nightmares 10.35', mk(['Phaedra', 'Mysterious Semblance at the Strand of Nightmares'], { lengths: [1005000, 635000] })),
  d: read('Flashflood (J.Froese/E.Froese) TDI /Warner/Chappel\nFiretongues (J.Froese/E.Froese) TDI/ BMG/UFA\n\nProduced by Edgar Froese\nKeyboards: Jerome Froese', mk(['Flashflood', 'Firetongues'])),
  e: read('CD Label image by Amygdalah\nCD Front Cover by Edgar Froese ( from the "Le Réveil matin" Series)\nSleeve Booklet Photography by Monika Froese and Jim Rakete\nOriginal Mask Sculpture and various other instruments designed and created by Sat Ram Bradley', mk(['A'])),
  f: read("High definition digital remastering by Simon Heyworth at Chop 'Em Out, London 1994\nDQC™ Mastering by Jerome Froese at Eastgate Studios Berlin\nRecorded live on April 23th 1997 at the \"Dome Muziki i Tanca\" in the city of Zabrze in Poland during Tangerine Dream's Eurotour 1997.", mk(['A'])),
  g: read("Tangerine Dream's lineup on this live recording:\n\nTangerine Dream Crew on the European Tour 1997\nRecording engineer and FOH Mix: Dave Dixon. (Equipment: Concert Sound London).\nStage Monitoring: Kerry Lewis. Guitar Technician to Zlatko Perica: John Norris\nTour Promoter: Modern World Agency.\n\nPlease visit the official Tangerine Dream homepage: http://www.example.org/td/\nThis Live set runs without breaks or pauses.", mk(['A'])),
}));
"""
    outs = []
    for off in (None, ['S371', 'S372', 'S373', 'S374', 'S375', 'S376', 'S377', 'S378', 'S379', 'S380']):
        js = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js')] + ([json.dumps(off)] if off else []), capture_output=True, text=True)
        if js.returncode:
            print(js.stderr[-2000:])
            print('Ergebnis: FEHLER [node]')
            return
        outs.append(json.loads(js.stdout))
    on, off = outs
    for k in on:
        print(k, on[k], '\n   aus:', off[k])
    a, b, b2, c, d, e, f, g = (on[k] for k in ('a', 'b', 'b2', 'c', 'd', 'e', 'f', 'g'))
    results = [
        ['Edgar Froese', 'Keyboards', 'all'] in a['cr'] and ['Zlatko "Z-Man" Perica', 'Acoustic Guitar', 'all'] in a['cr'] and not a['un'],
        ['Ricardo Dias Gomes', 'Electronics', [0, 1, 3]] in b['cr'] and ['Ricardo Dias Gomes', 'Electric Bass', [2]] in b['cr'] and ['David Alexander', 'Written By', [2]] in b['cr']
        and 'title' in b['ig'] and b['ig'].count('tracklist') == 2 and not b['un'],
        'heading' in b2['ig'] and 'logo' in b2['ig'] and not b2['un'],
        not c['un'] and c['ig'].count('scantrack') == 2,
        ['Jerome Froese', 'Written By', [0]] in d['cr'] and ['Edgar Froese', 'Written By', [1]] in d['cr'] and ['TDI', 'Published By', [0, 1]] in d['co']
        and ['Warner/Chappel', 'Published By', [0]] in d['co'] and ['BMG/UFA', 'Published By', [1]] in d['co'] and not d['un'],
        any(x[0] == 'Amygdalah' and 'CD label image' in x[1] for x in e['cr']) and any(x[0] == 'Edgar Froese' and x[1] == 'CD Front Cover By' for x in e['cr'])
        and ['Jim Rakete', 'Sleeve Booklet Photography By', 'all'] in e['cr'] and 'sculpture' in e['ig'] and not e['un'],
        any(x[0] == 'Simon Heyworth' and 'emaster' in x[1] for x in f['cr']) and any(x[0] == 'Jerome Froese' and 'aster' in x[1] for x in f['cr'])
        and any(x[0] == 'Dome Muziki i Tanca' and x[1] == 'Recorded At' for x in f['co']) and not f['un'],
        any(x[0] == 'Dave Dixon' and x[1].lower().startswith('recording engineer') for x in g['cr']) and g['ig'].count('tourCrew') == 3 and 'foh' in g['ig']
        and 'website' in g['ig'] and 'prose' in g['ig'] and 'heading' in g['ig'] and not g['un'],
        len(off['a']['un']) == 2 and 'tourCrew' not in off['g']['ig'],
    ]
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_texts3205():
    """Credits Importer 3.205.0 (collected items Z-SESSIONSERIES, Z-PROSOCIETY, Z-POETICS2; rules S394–S396): pasted credits of
    "Poetics of Frø" (back cover) and a line about the Lagniappe Sessions.
    A) "Mats Gustafsson (STIM / NcB), Barry Guy (PRS, PPL), Jordina Milla (GEMA)": the three composers (work level, all tracks); no
       society entered; "Jane Doe (PPL), John Roe (GVL)" stays unrecognized (performers' societies only).
    B) "Cover art; sPl@t!": sPl@t! with artwork, credited "cover art".
    C) "RELATIVE PITCH RECORDS RPRI285" (the release: Relative Pitch Records, RPR1285): left out as label and catalogue number.
    D) "digital version of our lagniappe session…": MusicBrainz searched for "Lagniappe Sessions" (one recording series of that name):
       linked at once, all recordings part of it, no number; S394 off: left out as in 3.204.0."""
    TEXT = ('digital version of our lagniappe session...much obliged aquarium drunkard xoxo\n\n'
            'Mats Gustafsson (STIM / NcB), Barry Guy (PRS, PPL), Jordina Milla (GEMA)\n'
            'Jane Doe (PPL), John Roe (GVL)\n'
            'Cover art; sPl@t!\n'
            'RELATIVE PITCH RECORDS RPRI285')
    rl0 = list(H.RELEASE_LABELS)
    H.RELEASE_LABELS[:] = [(H.uid('eeeeeeee', 77), 'Relative Pitch Records', 'RPR1285')]
    H.lt(9930, H.uid('1a1a1a1a', 9930), 'artwork', 'artist', 'release', (1, 1150))
    H.lt(9931, H.uid('1a1a1a1a', 9931), 'part of', 'recording', 'series', ())
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    H.MB_SEARCH['series'] = [{'id': H.uid('5e5e5e5e', 77), 'name': 'Lagniappe Sessions', 'type': 'Recording series', 'disambiguation': '', 'score': 100}]
    main0 = H.MAIN
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    ROWS = """() => window.__S.rows.map(r => { const a = window.__S.artists.get(r.artistKey) || {}; return { name: a.name, types: r.types || [],
      credit: r.roleCredit || r.creditFromRole || '', level: r.level, notes: r.notes || [], n: r.tracks ? r.tracks.size : 0, lt: r.linkTypeId || null }; })"""

    def run(p, off=()):
        H.RULES_OFF = list(off)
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
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        H.settle(pg, 800)
        rows = pg.evaluate(ROWS)
        un = pg.evaluate("[...document.querySelectorAll('[data-el=unrec] li, .dci-unrec li')].map(li => li.textContent.trim().slice(0, 60))")
        page = pg.evaluate("document.getElementById('dci-overlay').textContent")
        b.close()
        return rows, un, page, errs

    results = []
    try:
        with sync_playwright() as p:
            rows, un, page, errs = run(p)
            of = lambda n: [r for r in rows if r['name'] == n]
            comp = {n: [(r['types'][:1], r['level'], r['n']) for r in of(n)] for n in ('Mats Gustafsson', 'Barry Guy', 'Jordina Milla')}
            print('A)', comp, '| nicht erkannt:', un)
            results.append(all(v and v[0][0] == ['composer'] and v[0][1] == 'work' and v[0][2] == len(H.TITLES) for v in comp.values())
                           and not any(r['name'] in ('STIM', 'GEMA', 'PRS', 'NcB') for r in rows) and any('Jane Doe' in u for u in un))
            sp = of('sPl@t!')
            print('B)', sp)
            results.append(len(sp) == 1 and sp[0]['types'][:1] == ['artwork'] and sp[0]['credit'] == 'cover art')
            print('C) RPRI285 auf der Seite:', 'RPRI285' in page, not any('RPRI285' in u for u in un))
            results.append('RPRI285' in page and not any('RPRI285' in u for u in un))
            ser = [r for r in rows if 'Lagniappe' in (r['name'] or '')]
            print('D)', ser, errs)
            results.append(bool(ser) and ser[0]['notes'] == ['seriesSession'] and ser[0]['level'] == 'recording' and ser[0]['n'] == len(H.TITLES) and ser[0]['lt'] == 9931 and not errs)
            rows2, un2, page2, errs2 = run(p, off=['S394'])
            ser2 = [r for r in rows2 if 'Lagniappe' in (r['name'] or '')]
            print('D) ohne S394:', ser2, 'lagniappe' in page2)
            results.append(not ser2 and 'lagniappe' in page2 and not errs2)
    finally:
        H.MAIN = main0
        H.RELEASE_LABELS[:] = rl0
        H.MB_SEARCH.pop('series', None)
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_quoteworks3217():
    """Credits Importer 3.217.0 (collected item Z-QUOTEWORKS, rule S453): a pasted text – "György Kurtág's miniatures as they appear within
    "Song One":" and below it "Elegie", "Hommage à J.S.B.", "Missing Piece". Track 1 is linked to a work in MusicBrainz; MusicBrainz has
    Kurtág's Elegie once and two works "Hommage à J.S.B.".
    A) At track 1 of the works matrix: "quotes music from" Elegie and Hommage à J.S.B. (a list of the two), each with ✓; none for
       "Missing Piece"; no entry György Kurtág.
    B) Both confirmed and staged: two relationships "quotes music from" (the work of track 1 with each) – on a work MusicBrainz has; the
       edit note names "Missing Piece" as not found.
    C) S453 off: nothing of it."""
    KURTAG = H.uid('5a5a5a5a', 30)
    EL, H1, H2 = H.uid('cccccccc', 130), H.uid('cccccccc', 131), H.uid('cccccccc', 132)
    lts0 = dict(H.LTS)
    H.lt(1050, 'c8283596-6ad1-4e09-8d49-3a7f7a1b1050', 'musical quotation', 'work', 'work', ())
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    k = lambda: [{'target-type': 'artist', 'type': 'composer', 'artist': {'id': KURTAG, 'name': 'György Kurtág'}}]
    ws0 = list(H.WORK_SEARCH)
    H.WORK_SEARCH[:] = [{'id': EL, 'title': 'Elegie', 'aliases': [], 'relations': k()},
                        {'id': H1, 'title': 'Hommage à J.S.B.', 'disambiguation': 'Játékok I', 'aliases': [], 'relations': k()},
                        {'id': H2, 'title': 'Hommage à J.S.B.', 'disambiguation': 'Játékok III', 'aliases': [], 'relations': k()}]
    H.JS_WORKS.update({EL: (7130, 'Elegie'), H1: (7131, 'Hommage à J.S.B.'), H2: (7132, 'Hommage à J.S.B.')})
    TEXT = 'Piano: Ann Key\n\nGyörgy Kurtág\'s miniatures as they appear within "Song One":\n"Elegie", "Hommage à J.S.B.", "Missing Piece".'
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    SUGG = "[...document.querySelectorAll('tr[data-work=\"0\"] .dci-mx-arrsugg')].map(n => [n.textContent.replace(/\\s+/g, ' ').trim(), n.querySelectorAll('select option').length])"

    def run(p, off=()):
        H.RULES_OFF = list(off)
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
        H.settle(pg, 3000)
        sugg = pg.evaluate(SUGG)
        names = pg.evaluate("[...document.querySelectorAll('section.dci-group .dci-gname strong')].map(s => s.textContent.trim())")
        st = None
        if sugg:
            for _ in range(4):
                btn = pg.query_selector('tr[data-work="0"] .dci-mx-arrsugg [data-act=arr-ok]')
                if not btn:
                    break
                btn.click()
                H.settle(pg, 300)
            H.stage_click(pg, least=3500)
            pg.evaluate("document.querySelectorAll('.dci-subdlg button').forEach(b => { if (/^no$|nein|not now/i.test(b.textContent.trim())) b.click(); })")
            H.settle(pg, 800)
            st = pg.evaluate("""(() => ({ q: MB.relationshipEditor.state.added.filter(x => x.linkTypeID === 1050).map(x => [x.entity0 && x.entity0.gid, x.entity1 && x.entity1.gid]),
              note: (document.getElementById('edit-note-text') || { value: '' }).value }))()""")
        b.close()
        return sugg, names, st, errs
    results = []
    try:
        with sync_playwright() as p:
            sugg, names, st, errs = run(p)
            print('A)', sugg, [n for n in names if 'Kurt' in n])
            results.append(len(sugg) == 2 and any('Elegie' in x[0] for x in sugg) and any(x[1] == 2 for x in sugg) and not any('Missing' in x[0] for x in sugg)
                           and not [n for n in names if 'Kurt' in n])
            print('B)', st and st['q'], st and [ln for ln in st['note'].split('\n') if 'Quotes music' in ln], errs)
            results.append(bool(st) and len(st['q']) == 2 and all(H.WORK1 in pair for pair in st['q']) and 'Quotes music from “Missing Piece”' in st['note'] and not errs)
            sugg2, names2, st2, errs2 = run(p, off=['S453'])
            print('C)', sugg2)
            results.append(not sugg2 and not errs2)
    finally:
        H.WORK_SEARCH[:] = ws0
        H.LTS.clear(); H.LTS.update(lts0)
        H.LINKED['link_type'] = {str(k2): v for k2, v in H.LTS.items()}
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)




def case_texts3218():
    """Credits Importer 3.218.0 (collected items Z-LICENSEDBY, Z-RELTITLEINFO; rules S454, S455): a pasted text of the Bandcamp page of
    "Sunrise" (Don Cherry), shortened – "- Licensed by the Don Cherry Estate and James Quinlan", "Licensed by the Don Cherry Estate and
    producer James Quinlan."; the release's title in MusicBrainz "Sunrise - with Collin Walcott & Leon Thomas + Oregon - Live in Ypsilanti,
    MI, 1977", the text crediting Collin Walcott (piano) only.
    A) Licensors: Don Cherry Estate and James Quinlan (both lines), James Quinlan producer too; nothing not recognized of those lines.
    B) From the release's title: Leon Thomas and Oregon performers (Collin Walcott not again), Ypsilanti recorded in, 1977 in the date pool;
       said in the log, with the tick that turns it off.
    C) S454 and S455 off: the licence lines not recognized; nothing from the title."""
    TEXT = """Collin Walcott: Piano
- Licensed by the Don Cherry Estate and James Quinlan
Licensed by the Don Cherry Estate and producer James Quinlan."""
    t0 = H.REL_TITLE
    H.REL_TITLE = 'Sunrise - with Collin Walcott & Leon Thomas + Oregon - Live in Ypsilanti, MI, 1977'
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    ROLES = """[...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(),
      [...g.querySelectorAll('tr.dci-row')].map(r => (r.querySelector('.dci-drole') || { dataset: { raw: '' } }).dataset.raw.trim())])"""

    def run(p, off=()):
        H.RULES_OFF = list(off)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', TEXT)
        pg.click('[data-act=text-load]')
        try:
            H.wait_for(pg, f"{LOGS}.filter(x => /Import complete/.test(x)).length >= 2", 60)
        except Exception:
            print('   Log:', pg.evaluate(LOGS)[:30], errs)
            raise
        H.settle(pg, 1500)
        roles = {}
        for n, r in pg.evaluate(ROLES):
            roles.setdefault(n, []).extend(r)
        logs = pg.evaluate(LOGS)
        unrec = pg.evaluate("[...document.querySelectorAll('.dci-unrec li, [data-el=unrecognized] li')].map(li => li.textContent.replace(/\\s+/g, ' ').trim())")
        pool = pg.evaluate(f"JSON.parse(localStorage.getItem('dci-date-pool:{H.REL}') || '[]')")
        years = sorted({str(d['begin'].get('year')) for d in pool})
        b.close()
        return roles, logs, unrec, years, errs

    results = []
    try:
        with sync_playwright() as p:
            roles, logs, unrec, years, errs = run(p)
            print('A) Einträge:', roles)
            print('   nicht erkannt:', unrec)
            lic = lambda n: [r for r in roles.get(n, []) if 'licen' in r.lower()]
            results.append(bool(lic('Don Cherry Estate')) and bool(lic('James Quinlan')) and any('produc' in r.lower() for r in roles.get('James Quinlan', []))
                           and not any('Licensed' in u for u in unrec))
            said = [x for x in logs if 'release' in x.lower() and 'title' in x.lower() and 'Ypsilanti' in x]
            print('B) Log:', said, '| Jahre:', years)
            results.append(bool(roles.get('Leon Thomas')) and bool(roles.get('Oregon')) and len(roles.get('Collin Walcott', [])) == 1
                           and any('In' in r for r in roles.get('Ypsilanti', [])) and '1977' in years and bool(said) and 'release title' in said[0])
            results.append(not errs)
            roles2, logs2, unrec2, years2, errs2 = run(p, ['S454', 'S455'])
            print('C) Einträge:', sorted(roles2), '| nicht erkannt:', unrec2, '| Jahre:', years2)
            results.append('Leon Thomas' not in roles2 and 'Ypsilanti' not in roles2 and '1977' not in years2 and not errs2)
    finally:
        H.REL_TITLE = t0
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)



def case_eaglestone3228():
    """Credits Importer 3.228.0 (collected items Z-IMPROVISED, Z-NAMEURL, Z-EDITIONLINES, Z-INITIALS; rules S546 – S549): a pasted text of the
    Bandcamp page of "Blood" (Eaglestone), with the text of its CD edition.
    A) "Music composed, improvised and recorded by Caleb R.K. Williams": composer, recorded by and a performer credited "improvised" with its
       note at the row (S546); nothing not recognized.
    B) "Art "La Chute" by Alison Flora : www.alison-flora.com": her credit with the site as her link (S547) – "Create artist" fills it in as
       "official homepage" (link type 183).
    C) "CDr Limited Edition / hand made." (edition) and "WARNING! NO SHIPPING TO THE U.S." (shop) left out with their reasons (S548);
       "Improvised by Jane R.K. Doe" – the whole name (S549).
    D) Off: the first line not recognized, no link (the two edition lines are left out by the block of a shop there anyway)."""
    TEXT = """TESC204

Music composed, improvised and recorded by Caleb R.K. Williams

Art "La Chute" by Alison Flora : www.alison-flora.com

CDr Limited Edition / hand made.
WARNING! NO SHIPPING TO THE U.S.
Improvised by Jane R.K. Doe"""
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    ROLES = """[...document.querySelectorAll('section.dci-group')].map(g => [g.querySelector('.dci-gname strong').textContent.trim(),
      [...g.querySelectorAll('tr.dci-row')].map(r => (r.querySelector('.dci-drole') || { dataset: { raw: '' } }).dataset.raw.trim()),
      [...g.querySelectorAll('.dci-note')].map(n => n.textContent.trim())])"""
    main0 = H.MAIN
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)

    def run(p, off=()):
        H.RULES_OFF = list(off)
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
        H.settle(pg, 1500)
        roles, notes = {}, {}
        for n, r, nt in pg.evaluate(ROLES):
            notes.setdefault(n, []).extend(nt)
        for n, r in pg.evaluate("window.__S.rows.map(r => [(window.__S.artists.get(r.artistKey) || {}).name, r.raw])"):
            roles.setdefault(n, []).append(r)
        unrec = pg.evaluate("(window.__S.release.unrecognized || []).slice()")
        ign = pg.evaluate("(window.__S.release.ignored || []).map(x => [x.text || x, x.why || ''])")
        links = pg.evaluate("[...window.__S.artists.values()].filter(a => a.name === 'Alison Flora').map(a => a.links || [])")
        b.close()
        return roles, notes, unrec, ign, links, errs

    results = []
    try:
        with sync_playwright() as p:
            roles, notes, unrec, ign, links, errs = run(p)
            print('A)', roles.get('Caleb R.K. Williams'), notes.get('Caleb R.K. Williams'), '| nicht erkannt:', unrec)
            cw = [r.lower() for r in roles.get('Caleb R.K. Williams', [])]
            results.append(any('compos' in r for r in cw) and any('record' in r for r in cw) and any('improvised' in r for r in cw)
                           and any('improvised' in n for n in notes.get('Caleb R.K. Williams', [])) and not any('Caleb' in u for u in unrec))
            print('B)', roles.get('Alison Flora'), links)
            results.append(bool(roles.get('Alison Flora')) and links and 'https://www.alison-flora.com/' in links[0])
            print('C)', ign, sorted(roles))
            results.append(['CDr Limited Edition / hand made.', 'edition'] in ign and ['WARNING! NO SHIPPING TO THE U.S.', 'shop'] in ign
                           and 'Jane R.K. Doe' in roles and not errs)
            roles2, notes2, unrec2, ign2, links2, errs2 = run(p, ['S546', 'S547', 'S548', 'S549'])
            print('D)', unrec2, links2, sorted(roles2))
            results.append(any('improvised' in u for u in unrec2) and not (links2 and links2[0]) and not errs2)
    finally:
        H.MAIN = main0
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_dashes3285():
    """Credits Importer 3.285.0 (collected items F-NAMEDASHROLE, F-PERSONNELLINE, F-NAMEDASHDATE, F-NAMESDASHDATE, F-EXCEPTHELP,
    F-TITLECOLONNAME; rules S737 – S741): lines of Bandcamp credits written in a way of their own, read by the reader inside the
    dashboard's page (its real context; the release has "Song One" … "Song Four").
    A) "Performed by Aidan Girt - Drums & Eric Quach - Guitar": each name with its instrument (S737).
    B) "Recorded by Aidan Girt - Between 2021 & 2023 in the Mile-Ex & The Lower Laurentians, QC": Aidan Girt recorded; recorded in Mile-Ex
       and in Lower Laurentians (S739). "Mixed & mastered by Aidan Girt & Eric Quach - February 2026": both, each role (S739).
    C) "Personnel: Oxgoat & Sikander Louse": two performers (S738).
    D) "All songs written by Lost Harbours (R Thompson), except with additional help on:" and its block: Lost Harbours the writer of
       all; Emma Reed additional flute and clarinet on track 2, Sabine Moore additional vocals, production, mixing on track 3, Arvis Ahuns
       (no title in his line) additional mixing on track 3 too; the line after the block is read as ever (S740).
    E) "Song Three: Emma Reed (Pettaluck) – Flute / Clarinet" alone: flute and clarinet on track 3 (S741).
    F) Not touched: "Mixed by Ann Lee - Blue Room Studio" (S735), "Personnel" above "Don Cherry: Pocket Trumpet, Flute".
    G) S737 – S741 off: as until 3.284.0 – "Aidan Girt - Drums" a performer, "Aidan Girt -" recorded, no Eric Quach in the mix, the
       personnel line not recognized, "Song Three: Emma Reed" a name."""
    import copy
    main0 = H.MAIN
    attrs0 = copy.deepcopy(H.ATTRS)
    linked0 = copy.deepcopy(H.LINKED.get('link_attribute_type'))
    for i, n in enumerate(['flute', 'clarinet', 'pocket trumpet']):
        H.attr(9320 + i, n, 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.MAIN = H.MAIN.replace('  function sourceContext() {', '  window.__dci = { get SOURCES() { return SOURCES; }, ctx: () => sourceContext() };\n  function sourceContext() {', 1)
    READ = """(text) => { const r = window.__dci.SOURCES.text.toRelease({ text }, window.__dci.ctx());
      const tr = (c) => { const t = c.tracks; return !t || t.all ? 'all' : (t.indexes || []).map(i => i + 1).join(','); };
      return { c: r.credits.map(c => [c.who.name, c.role, tr(c)]), co: r.companies.map(c => [c.who.name, c.role]), un: r.unrecognized.length }; }"""
    T = {
        'a': 'Performed by Aidan Girt - Drums & Eric Quach - Guitar',
        'b': 'Recorded by Aidan Girt - Between 2021 & 2023 in the Mile-Ex & The Lower Laurentians, QC\nMixed & mastered by Aidan Girt & Eric Quach - February 2026',
        'c': 'Personnel: Oxgoat & Sikander Louse',
        'd': 'All songs written by Lost Harbours (R Thompson), except with additional help on:\nSong Two: Emma Reed (Pettaluck) – Flute / Clarinet\n'
             'Song Three: Sabine Moore (Waterflower) – vocals, production, and mixing.\nArvis Ahuns (EIII) – mixing\nAll tracks mixed by Lost Harbours and mastered by Jane Doe.',
        'e': 'Song Three: Emma Reed (Pettaluck) – Flute / Clarinet',
        'f': 'Mixed by Ann Lee - Blue Room Studio\n\nPersonnel\nDon Cherry: Pocket Trumpet, Flute',
    }
    results = []

    def read(p, off=()):
        H.RULES_OFF = list(off)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            ctx = H.new_context(b)
            pg, errs = H.open_mb_edit(ctx, companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
            return {k: pg.evaluate(READ, v) for k, v in T.items()}, errs
        finally:
            b.close()
            H.RULES_OFF = []
    try:
        with sync_playwright() as p:
            r, errs = read(p)
            print('A)', r['a'])
            results.append(r['a']['c'] == [['Aidan Girt', 'Drums', 'all'], ['Eric Quach', 'Guitar', 'all']] and not r['a']['un'])
            print('B)', r['b'])
            results.append(r['b']['c'] == [['Aidan Girt', 'Recorded By', 'all'], ['Aidan Girt', 'Mixed By', 'all'], ['Aidan Girt', 'Mastered By', 'all'],
                                           ['Eric Quach', 'Mixed By', 'all'], ['Eric Quach', 'Mastered By', 'all']]
                           and r['b']['co'] == [['Mile-Ex', 'Recorded In'], ['Lower Laurentians', 'Recorded In']] and not r['b']['un'])
            print('C)', r['c'])
            results.append(r['c']['c'] == [['Oxgoat', 'Performed By', 'all'], ['Sikander Louse', 'Performed By', 'all']] and not r['c']['un'])
            print('D)', r['d'])
            d = r['d']['c']
            results.append(d[0][0] == 'Lost Harbours' and d[0][2] == 'all'
                           and d[1:8] == [['Emma Reed', 'additional Flute', '2'], ['Emma Reed', 'additional Clarinet', '2'], ['Sabine Moore', 'additional vocals', '3'],
                                          ['Sabine Moore', 'additional production', '3'], ['Sabine Moore', 'additional mixing', '3'], ['Arvis Ahuns', 'additional mixing', '3'],
                                          ['Lost Harbours', 'Mixed By', 'all']] and ['Jane Doe', 'Mastered By', 'all'] in d and not r['d']['un'])
            print('E)', r['e'])
            results.append(r['e']['c'] == [['Emma Reed', 'Flute', '3'], ['Emma Reed', 'Clarinet', '3']] and not r['e']['un'])
            print('F)', r['f'], errs)
            results.append(r['f']['c'] == [['Ann Lee', 'Mixed By', 'all'], ['Don Cherry', 'Pocket Trumpet', 'all'], ['Don Cherry', 'Flute', 'all']]
                           and r['f']['co'] == [['Blue Room Studio', 'Mixed At']] and not errs)
            o, errs = read(p, ['S737', 'S738', 'S739', 'S740', 'S741'])
            print('G)', o['a']['c'], o['b']['c'], o['c'], o['e']['c'], errs)
            results.append(o['a']['c'][0][0] == 'Aidan Girt - Drums' and o['b']['c'][0][0] == 'Aidan Girt -'
                           and o['c']['un'] == 1 and o['e']['c'][0][0] == 'Song Three: Emma Reed' and not errs)
    finally:
        H.MAIN = main0
        H.ATTRS.clear()
        H.ATTRS.update(attrs0)
        H.LINKED['link_attribute_type'] = linked0
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_aeoc3229():
    """Credits Importer 3.229.0 (collected items Z-TWOCOLS, Z-BRACKETINSTS, Z-COMMABREAK, Z-FESTAPOS, Z-DIRECTION, Z-VOCALKIND, Z-SPOKENWORD;
    rules S550 – S555): the back cover of "The Sixth Decade – From Paris to Paris" (Art Ensemble of Chicago) as the text recognition reads
    it – two columns in one line, the percussion's instruments in a bracket line, a sentence broken after a comma.
    A) Two columns: each person their roles ("TOMEKA REID: cello BRETT CARSON: piano" – cello for her, piano for him); "vocal (bass)" bass
       vocals, "vocal (soprano)" soprano vocals, "spoken word" spoken vocals credited "spoken word", "direction" asked as "Directed By"
       credited "direction"; none of these lines not recognized.
    B) "FAMOUDOU DON MOYE: drums, percussions" / "(congas, djembé, dundun, gongs, congo bells, bendir, triangles, thai bells)": drums and
       percussion on the recordings, the bracket's instruments on the release, credited as written where that is not MusicBrainz's name;
       "dundun" the dunun (S556), "congo bells" and "thai bells" bell credited so (S035; one relationship at staging, S325); a word the
       harness does not know ("shekere", added for the case) asked with percussion offered first – not taken.
    C) "… Maison des Arts de Créteil," / "Créteil, France, as part of Festival Sons d’hiver": one sentence (nothing not recognized); the
       festival is "Festival Sons d’hiver".
    D) Off: the lines not recognized as before."""
    TEXT = """ROSCOE MITCHELL: sopranino and alto saxophones
FAMOUDOU DON MOYE: drums, percussions
(congas, djembé, dundun, gongs, congo bells, bendir, triangles, thai bells, shekere)
MOOR MOTHER: spoken word ROCO CORDOVA: vocal (bass)
ERINA NEWKIRK: vocal (soprano) NICOLE MITCHELL: flutes, piccolo
HUGH RAGIN: trumpet, flugelhorn SIMON SIEGER: trombone, tuba
JEAN COOK: violin EDDY KWON: viola
TOMEKA REID: cello BRETT CARSON: piano
SILVIA BOLOGNESI: double bass Junius PAUL: double bass
JARIBU SHAHID: double bass, bass STEED COWART: direction

Recorded live by Olivier Gascoin on February 7 2020 at Maison des Arts de Créteil,
Créteil, France, as part of Festival Sons d’hiver"""
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    added = [(9300, 'percussion', 14, 14), (9301, 'conga', 14, 9300), (9302, 'djembe', 14, 9300), (9303, 'gong', 14, 9300), (9304, 'bendir', 14, 9300),
             (9305, 'triangle', 14, 9300), (9306, 'bell', 14, 9300), (9307, 'dunun', 14, 9300), (9310, 'violin', 14, 14), (9311, 'viola', 14, 14), (9312, 'cello', 14, 14), (9313, 'trumpet', 14, 14),
             (9314, 'flugelhorn', 14, 14), (9315, 'trombone', 14, 14), (9316, 'tuba', 14, 14), (9317, 'flute', 14, 14), (9318, 'piccolo', 14, 14),
             (9319, 'sopranino saxophone', 14, 14), (9320, 'spoken vocals', 3, 3), (9321, 'soprano vocals', 3, 3), (9322, 'bass vocals', 3, 3)]
    for i, n, r, par in added:
        H.attr(i, n, r, par)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    # MusicBrainz's instrument on the release (44), for this case only (caserun restores the harness)
    H.lt(44, '67555849-61e5-455b-96e3-29733f0115f5', 'instrument', 'artist', 'release', (14, 1, 194, 596))
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    main0 = H.MAIN
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    ROWS = """window.__S.rows.map(r => [(window.__S.artists.get(r.artistKey) || {}).name, r.raw, r.level, r.roleCredit || '', r.primaryText || '',
      r.instrGuess ? (r.instrGuess.offered || r.instrGuess.options || []).slice(0, 2) : null])"""

    def run(p, off=()):
        H.RULES_OFF = list(off)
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
        H.settle(pg, 1500)
        rows = pg.evaluate(ROWS)
        unrec = pg.evaluate("(window.__S.release.unrecognized || []).slice()")
        fest = pg.evaluate("(document.querySelector('[data-el=festival], .dci-festival') || document.body).textContent.match(/Festival recording:[^.]*/) || ['']")[0]
        b.close()
        return rows, unrec, fest, errs

    results = []
    try:
        with sync_playwright() as p:
            rows, unrec, fest, errs = run(p)
            by = lambda n: [r for r in rows if (r[0] or '').lower() == n.lower()]
            for n in ['TOMEKA REID', 'BRETT CARSON', 'MOOR MOTHER', 'ROCO CORDOVA', 'ERINA NEWKIRK', 'STEED COWART', 'FAMOUDOU DON MOYE']:
                print('  ', n, by(n))
            print('   nicht erkannt:', unrec, '| Festival:', fest)
            tr = by('TOMEKA REID')
            results.append(len(tr) == 1 and 'BRETT' not in tr[0][1] and [r[4] for r in by('BRETT CARSON')] == ['piano']
                           and any(r[4] == 'spoken vocals' and r[3] == 'spoken word' for r in by('MOOR MOTHER'))
                           and any(r[4] == 'bass vocals' for r in by('ROCO CORDOVA')) and any(r[4] == 'soprano vocals' for r in by('ERINA NEWKIRK'))
                           and any(r[3] == 'direction' for r in by('STEED COWART')) and not any(':' in u for u in unrec))
            fm = by('FAMOUDOU DON MOYE')
            lv = {r[4] or r[1]: r[2] for r in fm}
            print('B)', lv)
            results.append(lv.get('drums (drum set)') == 'recording' and lv.get('percussion') == 'recording'
                           and all(lv.get(x) == 'release' for x in ['conga', 'gong', 'bendir', 'triangle', 'dunun'])
                           and any(r[4] == 'conga' and r[3] == 'congas' for r in fm)
                           and any(r[4] == 'dunun' and r[3] == 'dundun' for r in fm) and len([r for r in fm if r[4] == 'bell' and r[2] == 'release']) == 2
                           and {r[3] for r in fm if r[4] == 'bell'} == {'congo bells', 'thai bells'}
                           and any(r[1] == 'shekere' and r[5] and r[5][0] == 'percussion' and r[4] != 'percussion' for r in fm) and not errs)
            results.append(not any('Créteil' in u for u in unrec) and 'Sons d’hiver' in fest)
            rows2, unrec2, fest2, errs2 = run(p, ['S550', 'S551', 'S552', 'S553', 'S554', 'S555'])
            print('D)', unrec2, fest2)
            results.append(any('TOMEKA REID' in u or 'BRETT' in u for u in unrec2 + [r[1] for r in rows2]) and any('Créteil, France' in u for u in unrec2)
                           and 'Sons d’hiver' not in fest2 and not errs2)
    finally:
        H.MAIN = main0
        H.RULES_OFF = []
        for i, *_ in added:
            H.ATTRS.pop(i, None)
        H.LTS.pop(44, None)
        H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
        H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_ensmedia3255():
    """Credits Importer 3.255.0 (collected items Z-ENSMEDIA, Z-ROLETRACKSNAME, Z-EDITIONART2; S666 – S670), a release of two CDs (3 + 1 tracks).
    A) Tracks of a medium written with it, ensembles, roles before their tracks and name:
       "Ensemble Vocal Alix Bourbon (CD1 3; CD2 1)" – choir vocals on 1-3 and 2-1 (until 3.254.0 a role "Ensemble" of "Vocal Alix Bourbon");
       "Choir: Chœur de Chambre Nord (CD1 2, 3)" – on 1-2, 1-3 (until 3.254.0 on all tracks); "Ann Blow - violin on CD 1, track 3", "Kim Lowe - trumpet,
       CD 2 tracks 1"; "Orchestre de Chambre de Paris" – orchestra; "Ensemble Modern" – asked (Q016), an artist of track 1 in MusicBrainz: on Skip, not
       asked (S668); "Bass on tracks 1, 3: Jane Roe"; "Jim Rye: guitar on tracks 2; piano on 3" (S669); the release's artist alone a title line.
    B) A name alone in a lineup (S474): "lineup", asked (Q016); the release's artist alone in it: left out (S668).
    C) "Cover art for the 2014 reissue by Ann Blow" (S670): the artwork of that edition, on Skip with the question of S652 (a pasted text)."""
    EM = H.uid('dddddddd', 3901)
    H.MEDIA = [3, 1]
    for i, n in ((9811, 'violin'), (9812, 'trumpet'), (9813, 'bass'), (9814, 'guitar'), (9815, 'piano'), (9816, 'soprano saxophone')):
        H.attr(i, n, 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.ARTISTS[3901] = (EM, 'Ensemble Modern')
    tac0 = dict(H.TRACK_AC)
    H.TRACK_AC[0] = [(EM, 'Ensemble Modern')]
    main0 = H.MAIN
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    ROWS = """window.__S.rows.map(r => [(window.__S.artists.get(r.artistKey) || {}).name, r.raw, (r.types || []).join('/'), [...r.tracks].sort((a, b) => a - b).map(i => i + 1).join(','),
      r.primaryText || '', r.level, r.ruleId || '', (r.notes || []).join(','), r.edAsk ? r.edAsk.edition : ''])"""
    results = []

    def load(b, text, rel_ac):
        H.RELEASE_AC[:] = rel_ac
        ctx = H.new_context(b)
        pg, errs = H.open_mb_edit(ctx, companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', text)
        pg.click('[data-act=text-load]')
        for _ in range(20):
            H.settle(pg, 500)
            if pg.evaluate("!!document.querySelector('[data-mact=all]')"):
                pg.click('[data-mact=all]'); H.settle(pg, 200); pg.click('[data-mact=ok]'); break
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete|Text read/.test(li.textContent)).length >= 2", 60)
        H.wait_still(pg, "document.body.innerHTML", 8, 500)
        rows = pg.evaluate(ROWS)
        unrec = pg.evaluate("(window.__S.release || {}).unrecognized || []")
        ign = pg.evaluate("((window.__S.release || {}).ignored || []).map(x => [x.why, x.text])")
        ctx.close()
        return rows, unrec, ign, errs

    LAF = [(H.uid('dddddddd', 3900), 'Les Arts Florissants', 'Les Arts Florissants', '', 'Group')]
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            rows, unrec, ign, errs = load(b, """Les Arts Florissants
Ensemble Vocal Alix Bourbon (CD1 3; CD2 1)
Choir: Chœur de Chambre Nord (CD1 2, 3)
Ann Blow - violin on CD 1, track 3
Kim Lowe - trumpet, CD 2 tracks 1
Orchestre de Chambre de Paris
Ensemble Modern
Bass on tracks 1, 3: Jane Roe
Jim Rye: guitar on tracks 2; piano on 3""", LAF)
            by = lambda n: sorted([r[1], r[3], r[4], r[5]] for r in rows if r[0] == n)
            for n in ('Ensemble Vocal Alix Bourbon', 'Chœur de Chambre Nord', 'Ann Blow', 'Kim Lowe', 'Orchestre de Chambre de Paris', 'Ensemble Modern', 'Jane Roe', 'Jim Rye'):
                print(f'  {n}:', [r[1:] for r in rows if r[0] == n])
            print('A) nicht erkannt:', unrec, '| ausgelassen:', ign, '| Fehler:', errs)
            em = [r for r in rows if r[0] == 'Ensemble Modern']
            results.append(by('Ensemble Vocal Alix Bourbon') == [['Choir', '3,4', 'choir vocals', 'recording']] and by('Chœur de Chambre Nord') == [['Choir', '2,3', 'choir vocals', 'recording']]
                           and by('Ann Blow') == [['violin', '3', 'violin', 'recording']] and by('Kim Lowe') == [['trumpet', '4', 'trumpet', 'recording']]
                           and [r[2] for r in rows if r[0] == 'Orchestre de Chambre de Paris'][:1] in (['performing orchestra'], ['orchestra'], ['performing orchestra/orchestra'])
                           and len(em) == 1 and em[0][6] == 'R111' and em[0][5] == 'skip' and 'performerKnown' in em[0][7]
                           and by('Jane Roe') == [['Bass', '1,3', 'bass', 'recording']] and sorted((r[1], r[3]) for r in rows if r[0] == 'Jim Rye') == [('guitar', '2'), ('piano', '3')]
                           and not any(r[0] in ('Vocal Alix Bourbon', 'Les Arts Florissants') for r in rows) and ['releaseArtist', 'Les Arts Florissants'] in ign and not unrec and not errs)
            LINEUP = 'Ben Dwyer – guitar\nPercy Pursglove\nTorben Snekkestad – soprano saxophone'
            rows, unrec, ign, errs = load(b, LINEUP, LAF)
            pp = [r for r in rows if r[0] == 'Percy Pursglove']
            print('B) Percy Pursglove:', [r[1:] for r in pp], '| nicht erkannt:', unrec)
            rows2, unrec2, ign2, errs2 = load(b, LINEUP, [(H.uid('dddddddd', 3902), 'Percy Pursglove', 'Percy Pursglove', '', 'Person')])
            print('   als Release-Artist:', [r[1:] for r in rows2 if r[0] == 'Percy Pursglove'], ign2)
            results.append(len(pp) == 1 and pp[0][1] == 'lineup' and pp[0][6] == 'R111' and not unrec and not errs
                           and not any(r[0] == 'Percy Pursglove' for r in rows2) and any(w == 'performerKnown' and 'Percy Pursglove' in t for w, t in ign2) and not errs2)
            rows, unrec, ign, errs = load(b, 'Cover art for the 2014 reissue by Ann Blow', LAF)
            ab = [r for r in rows if r[0] == 'Ann Blow']
            print('C) Ann Blow:', [r[1:] for r in ab], '| nicht erkannt:', unrec)
            results.append(len(ab) == 1 and ab[0][5] == 'skip' and 'reissue' in ab[0][8].lower() and not unrec and not errs)
            b.close()
    finally:
        H.MAIN = main0
        H.MEDIA = None
        H.TRACK_AC.clear(); H.TRACK_AC.update(tac0)
        H.ARTISTS.pop(3901, None)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_broadcast3255():
    """Credits Importer 3.255.0 (collected item Z-BROADCASTSERIES, S672): "FM radio broadcast by “Battiti dal Vivo”, Radio3 RAI".
    A) MusicBrainz has a recording series "Battiti dal Vivo": linked, all recordings part of it (as a session series, S394), Radio3 RAI the broadcaster.
    B) MusicBrainz has none: no series offered (no "Create series"), the log says so; the broadcaster's credit as before."""
    TEXT = 'FM radio broadcast by “Battiti dal Vivo”, Radio3 RAI\nBarry Guy – double bass'
    H.lt(9931, H.uid('1a1a1a1a', 9931), 'part of', 'recording', 'series', ())
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    main0 = H.MAIN
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    ROWS = """() => window.__S.rows.map(r => { const a = window.__S.artists.get(r.artistKey) || {}; return { name: a.name, types: r.types || [],
      credit: r.roleCredit || r.creditFromRole || '', level: r.level, notes: r.notes || [], n: r.tracks ? r.tracks.size : 0, lt: r.linkTypeId || null }; })"""

    def run(p):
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
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        H.settle(pg, 1500)
        rows = pg.evaluate(ROWS)
        logs = pg.evaluate(LOGS)
        b.close()
        return rows, logs, errs

    results = []
    try:
        with sync_playwright() as p:
            H.MB_SEARCH['series'] = [{'id': H.uid('5e5e5e5e', 78), 'name': 'Battiti dal Vivo', 'type': 'Recording series', 'disambiguation': '', 'score': 100}]
            rows, logs, errs = run(p)
            ser = [r for r in rows if r['name'] == 'Battiti dal Vivo']
            rai = [r for r in rows if 'RAI' in (r['name'] or '')]
            print('A)', ser, '| RAI:', [(r['types'], r['credit']) for r in rai], errs)
            results.append(len(ser) == 1 and ser[0]['level'] == 'recording' and ser[0]['notes'] == ['seriesSession'] and ser[0]['n'] == len(H.TITLES) and bool(rai) and not errs)
            H.MB_SEARCH.pop('series', None)
            rows, logs, errs = run(p)
            ser = [r for r in rows if r['name'] == 'Battiti dal Vivo']
            print('B)', ser, [x for x in logs if 'Battiti' in x], errs)
            results.append(not ser and any('Battiti dal Vivo' in x and 'none of this name' in x for x in logs) and not errs)
    finally:
        H.MAIN = main0
        H.MB_SEARCH.pop('series', None)
        H.LTS.pop(9931, None)
        H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_nameinst3294():
    """Credits Importer 3.294.0 (collected items F-NAMEINSTAND, F-CPAND, F-PLACESCITY, F-SUPERVISOR; rules S758 – S761, R025, R095, T052), read
    by the reader inside the dashboard's page, then in the dashboard (the default look: compact lines with chips).
    A) Capitals (S758): "Eric Revis bass and Nasheet Waits drums" two persons; after a comma the same two, the second one marked (comma,
       of Eric Revis); no mark when another line has the name, when the list ends "and Name instrument", below "Personnel:"; a make or
       model stays the instrument of the person before ("Fender Rhodes piano", "Gretsch Duo Jet guitar"), so does "French horn"; "Ann Red
       French horn" is a person.
    B) Small letters (S759): two persons in a line – both marked (small); one alone – not recognized; one alone whose name another
       line has – read, no mark; two lines below each other – both marked; "eric revis bass" above "percussion" – both lines not
       recognized; "tibetan singing bowls and wanking monkey drum" – not recognized, no person.
    C) ℗ / © (S760): "© & ℗ Cold Dew & WV Sorcerer Productions" – two holders with both signs, marked as a guess; a part the text has
       alone elsewhere – two holders, no mark; "Simon & Schuster" and "Hall & Oates Records" – one holder.
    D) Places (S761): "Recorded at Blue Room Studio & Red Barn, Leeds" – Leeds the area of both; each place with its own town keeps it.
    E) "various / assorted / misc. percussion" stay the role as written (the dashboard: percussion, credited so).
    F) The rules off: A one person with "Nasheet Waits drums" as an instrument, B not recognized, C one holder, D the area at the last
       place only.
    G) The dashboard: Nasheet Waits asks "a person, or an instrument of Eric Revis?" – "An instrument of Eric Revis" moves the row there,
       credited "Nasheet Waits drums"; the persons written small have ✓ / ✕ – ✕ sets the entry on Skip and puts its line back among those
       not recognized; the two holders have ✓ / ✕ – ✕ makes one holder of the whole name with both signs; "Production Supervisor" is a
       producer credited "production supervisor", "Taiwanese Lyrics Proofreading" miscellaneous support on the release credited
       "Taiwanese lyrics proofreading"; the three kinds of percussion are percussion, credited as written."""
    import copy
    main0 = H.MAIN
    view0 = H.ENTRIES_VIEW
    attrs0 = copy.deepcopy(H.ATTRS)
    linked0 = copy.deepcopy(H.LINKED.get('link_attribute_type'))
    for i, n in enumerate(['violin', 'soprano saxophone', 'percussion', 'membranophone', 'singing bowl', 'French horn', 'trumpet']):
        H.attr(9350 + i, n, 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.MAIN = H.MAIN.replace('  function sourceContext() {', '  window.__dci = { get SOURCES() { return SOURCES; }, ctx: () => sourceContext() };\n  function sourceContext() {', 1)
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    READ = """(text) => { const r = window.__dci.SOURCES.text.toRelease({ text }, window.__dci.ctx());
      return { c: r.credits.map(c => [c.who.name, c.role, c.nameGuess ? c.nameGuess.kind + (c.nameGuess.of ? ':' + c.nameGuess.of : '') : '']),
        co: (r.companies || []).map(c => [c.who.name, c.role.replace(/ \\(.\\)$/, ''), c.who.area || '', c.pcGuess ? 'guess' : '']), un: r.unrecognized }; }"""
    T = {
        'a1': 'Eric Revis bass and Nasheet Waits drums',
        'a2': 'Eric Revis bass, Nasheet Waits drums',
        'a3': 'Eric Revis bass, Nasheet Waits drums\nProduced by Nasheet Waits',
        'a4': 'Orrin Evans piano, Eric Revis bass and Nasheet Waits drums',
        'a5': 'Personnel: Eric Revis bass, Nasheet Waits drums',
        'a6': 'Bob Blue guitar and Fender Rhodes piano',
        'a7': 'Bob Blue guitar and Gretsch Duo Jet guitar',
        'a8': 'Bob Blue trumpet and French horn',
        'a9': 'Bob Blue trumpet and Ann Red French horn',
        'b1': 'eric revis bass and nasheet waits drums',
        'b2': 'eric revis bass',
        'b3': 'eric revis bass\nmixed by Eric Revis',
        'b4': 'eric revis bass\nnasheet waits drums',
        'b5': 'eric revis bass\npercussion',
        'b6': 'tibetan singing bowls and wanking monkey drum',
        'c1': '© & ℗ Cold Dew & WV Sorcerer Productions',
        'c2': '© 2020 Cold Dew & WV Sorcerer\nProduced by Cold Dew',
        'c3': '© 2020 Simon & Schuster',
        'c4': '© 2021 Hall & Oates Records',
        'd1': 'Recorded at Blue Room Studio & Red Barn, Leeds',
        'd2': 'Recorded at Blue Room Studio, Leeds and Red Barn Studio, York',
        'e1': 'Bob Blue - various percussion, assorted percussion, misc. percussion',
    }
    DASH = ('Eric Revis bass, Nasheet Waits drums\n\njean luc de ponty violin and steve lacy soprano saxophone\n\n© & ℗ Cold Dew & WV Sorcerer Productions\n'
            'Production Supervisor: Bob Blue\nTaiwanese Lyrics Proofreading: Ann Red\nCy Green - various percussion, assorted percussion, misc. percussion')
    BOXES = """Object.fromEntries([...document.querySelectorAll('#dci-overlay section.dci-group')].map(s => [s.querySelector('.dci-gname strong').textContent.trim(),
      [...s.querySelectorAll('[data-el=nameguess], [data-el=holderguess]')].map(x => x.innerText.replace(/\\s+/g, ' ').trim()).join(' ¦ ')]))"""
    ROWS = """Object.fromEntries([...window.__S.artists.values()].map(a => [a.name, window.__S.rows.filter(r => r.artistKey === a.key).map(r =>
      [r.level, (r.types || []).join('+'), r.primaryText || '', r.roleCredit || ''].join('|'))]).filter(([, v]) => v.length))"""
    UNREC = "(window.__S.release.unrecognized || []).map(String)"
    CLICK = """([name, sel]) => { const s = [...document.querySelectorAll('#dci-overlay section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      const b = s && s.querySelector(sel); if (b) b.click(); return !!b; }"""
    results = []

    def page(p, off=()):
        H.RULES_OFF = list(off)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            pg, errs = H.open_mb_edit(H.new_context(b), companion=False, view='compact')
        finally:
            H.RULES_OFF = []
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        return b, pg, errs
    try:
        H.ENTRIES_VIEW = 'matrix'
        with sync_playwright() as p:
            b, pg, errs = page(p)
            r = {k: pg.evaluate(READ, v) for k, v in T.items()}
            for k in T:
                print(k + ')', r[k])
            two = [['Eric Revis', 'bass', ''], ['Nasheet Waits', 'drums', '']]
            # A
            results.append(r['a1']['c'] == two and not r['a1']['un'])
            results.append(r['a2']['c'] == [two[0], ['Nasheet Waits', 'drums', 'comma:Eric Revis']] and not r['a2']['un'])
            results.append(r['a3']['c'] == two + [['Nasheet Waits', 'Produced By', '']])
            results.append(r['a4']['c'] == [['Orrin Evans', 'piano', '']] + two and r['a5']['c'] == two)
            results.append(r['a6']['c'] == [['Bob Blue', 'guitar', ''], ['Bob Blue', 'Fender Rhodes piano', '']] and r['a7']['c'] == [['Bob Blue', 'guitar', ''], ['Bob Blue', 'Gretsch Duo Jet guitar', '']])
            results.append(r['a8']['c'] == [['Bob Blue', 'trumpet', ''], ['Bob Blue', 'French horn', '']] and r['a9']['c'] == [['Bob Blue', 'trumpet', ''], ['Ann Red', 'French horn', '']])
            # B
            small = [['Eric Revis', 'bass', 'small'], ['Nasheet Waits', 'drums', 'small']]
            results.append(r['b1']['c'] == small and not r['b1']['un'] and r['b4']['c'] == small and not r['b4']['un'])
            results.append(not r['b2']['c'] and r['b2']['un'] == ['eric revis bass'])
            results.append(r['b3']['c'] == [['Eric Revis', 'bass', ''], ['Eric Revis', 'Mixed By', '']] and not r['b3']['un'])
            results.append(not r['b5']['c'] and sorted(r['b5']['un']) == ['eric revis bass', 'percussion'])
            results.append(not r['b6']['c'] and r['b6']['un'] == [T['b6']])
            # C
            results.append(sorted(r['c1']['co']) == sorted([[n, s, '', 'guess'] for n in ('Cold Dew', 'WV Sorcerer Productions') for s in ('Phonographic Copyright', 'Copyright')]))
            # ((3.302.0, S777) Cold Dew is named as the producer too: its © a credit of the artist, WV Sorcerer the company)
            results.append(r['c2']['co'] == [['WV Sorcerer', 'Copyright', '', '']] and ['Cold Dew', 'Copyright (c)', ''] in r['c2']['c'])
            results.append(r['c3']['co'] == [['Simon & Schuster', 'Copyright', '', '']] and r['c4']['co'] == [['Hall & Oates Records', 'Copyright', '', '']])
            # D
            results.append(r['d1']['co'] == [['Blue Room Studio', 'Recorded At', 'Leeds', ''], ['Red Barn', 'Recorded At', 'Leeds', '']])
            results.append(r['d2']['co'] == [['Blue Room Studio', 'Recorded At', 'Leeds', ''], ['Red Barn Studio', 'Recorded At', 'York', '']])
            # E
            results.append([x[1] for x in r['e1']['c']] == ['various percussion', 'assorted percussion', 'misc. percussion'])
            print('errs', errs)
            results.append(not errs)
            # G) the dashboard
            H.src_menu(pg, 'text-open')
            pg.fill('[data-f=text-src]', DASH)
            pg.click('[data-act=text-load]')
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 60)
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            g0 = pg.evaluate(BOXES)
            rows0 = pg.evaluate(ROWS)
            print('G0)', g0, '\n   ', rows0)
            results.append(g0.get('Eric Revis') == '' and g0.get('Nasheet Waits') == '“Nasheet Waits drums”: a person, or an instrument of Eric Revis? A person An instrument of Eric Revis')
            results.append(g0.get('Jean Luc de Ponty', '').startswith('“jean luc de ponty violin”: read as the person Jean Luc de Ponty with an instrument') and g0['Jean Luc de Ponty'].endswith('✓ ✕')
                           and g0.get('Steve Lacy', '').endswith('✓ ✕'))
            PC = '“Cold Dew & WV Sorcerer Productions”: read as two holders – Cold Dew and WV Sorcerer Productions. ✓ ✕'
            results.append(g0.get('Cold Dew') == PC and g0.get('WV Sorcerer Productions') == PC)
            results.append(rows0.get('Bob Blue') == ['recording|producer||production supervisor'] and rows0.get('Ann Red') == ['release|misc||Taiwanese lyrics proofreading'])
            results.append(rows0.get('Cy Green') == ['recording|instrument|percussion|various percussion', 'recording|instrument|percussion|assorted percussion', 'recording|instrument|percussion|misc. percussion'])
            # "An instrument of Eric Revis"
            ok1 = pg.evaluate(CLICK, ['Nasheet Waits', '[data-act=ng-inst]'])
            H.wait_for(pg, "![...window.__S.rows].some(r => window.__S.artists.get(r.artistKey).name === 'Nasheet Waits')", 20)
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            rows1 = pg.evaluate(ROWS)
            print('G1)', ok1, rows1.get('Eric Revis'), rows1.get('Nasheet Waits'))
            results.append(ok1 and rows1.get('Eric Revis') == ['recording|instrument|bass|', 'recording|instrument|drums (drum set)|Nasheet Waits drums'] and 'Nasheet Waits' not in rows1)
            # ✕ at a person written small; ✓ at the other
            ok2 = pg.evaluate(CLICK, ['Steve Lacy', '[data-el=nameguess] [data-act=yell-no]'])
            H.wait_for(pg, "(window.__S.release.unrecognized || []).length > 0", 20)
            ok3 = pg.evaluate(CLICK, ['Jean Luc de Ponty', '[data-el=nameguess] [data-act=yell-ok]'])
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            g2 = pg.evaluate(BOXES)
            rows2 = pg.evaluate(ROWS)
            un2 = pg.evaluate(UNREC)
            print('G2)', ok2, ok3, g2.get('Steve Lacy'), '|', g2.get('Jean Luc de Ponty'), rows2.get('Steve Lacy'), un2)
            results.append(ok2 and ok3 and un2 == ['jean luc de ponty violin and steve lacy soprano saxophone'] and rows2.get('Steve Lacy', ['x'])[0].startswith('skip|')
                           and rows2.get('Jean Luc de Ponty', [''])[0].startswith('recording|') and '✓ ↺' in g2.get('Jean Luc de Ponty', '') and not g2.get('Steve Lacy'))
            # ✕ at the holders: one holder of the whole name
            ok4 = pg.evaluate(CLICK, ['Cold Dew', '[data-el=holderguess] [data-act=yell-no]'])
            H.wait_for(pg, "[...window.__S.artists.values()].some(a => a.name === 'Cold Dew & WV Sorcerer Productions')", 20)
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            rows3 = pg.evaluate(ROWS)
            g3 = pg.evaluate(BOXES)
            print('G3)', ok4, {k: v for k, v in rows3.items() if 'Cold' in k or 'Sorcerer' in k}, [k for k in g3 if 'Cold' in k or 'Sorcerer' in k], errs)
            results.append(ok4 and sorted(x.split('|')[1].split('+')[0] for x in rows3.get('Cold Dew & WV Sorcerer Productions', [])) == ['copyright', 'phonographic copyright']
                           and 'Cold Dew' not in rows3 and 'WV Sorcerer Productions' not in rows3 and [k for k in g3 if 'Cold' in k or 'Sorcerer' in k] == ['Cold Dew & WV Sorcerer Productions']
                           and not g3['Cold Dew & WV Sorcerer Productions'] and not errs)
            b.close()
            # F) the rules off
            b, pg, errs = page(p, off=('S758', 'S759', 'S760', 'S761'))
            o = {k: pg.evaluate(READ, T[k]) for k in ('a1', 'b1', 'b6', 'c1', 'd1')}
            print('F)', o, errs)
            results.append(o['a1']['c'] == [['Eric Revis', 'bass', ''], ['Eric Revis', 'Nasheet Waits drums', '']] and not o['b1']['c'] and o['b1']['un'] == [T['b1']]
                           and o['b6'] == r['b6']
                           and o['c1']['co'] == [['Cold Dew & WV Sorcerer Productions', 'Phonographic Copyright', '', ''], ['Cold Dew & WV Sorcerer Productions', 'Copyright', '', '']]
                           and o['d1']['co'] == [['Blue Room Studio', 'Recorded At', '', ''], ['Red Barn', 'Recorded At', 'Leeds', '']] and not errs)
            b.close()
    finally:
        H.MAIN = main0
        H.ENTRIES_VIEW = view0
        H.ATTRS.clear()
        H.ATTRS.update(attrs0)
        H.LINKED['link_attribute_type'] = linked0
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_leftout3299():
    """Credits Importer 3.299.0 (collected item F-OBILINES; rule S765; S517, S548) and the makers added to PROPER_WORDS (F-MAKERS):
    A) the text of an edition – "- 12\" 千草藍 herbarium blue LP", "- 6-panel trifold cover, …", "- w* obi & lyrics", "- limited edition of
       200 (…)": all four left out on purpose (edition, package, package, edition), nothing "not recognized".
    B) "Instagram: @wv_sorcerer_productions", "IG: @someband", "@someband_official", "w/ obi & lyrics", "obi strip": left out (web,
       web, web, package, package).
    C) a credit stays a credit: "X: Bass" is read (no address of a network), "Lyrics by Ann Red" too.
    D) makers: "Anna Beispiel guitar, Nord Stage piano" and "Ben Muster bass, Epiphone Casino guitar" – the second part is an instrument
       of the person, no person "Nord Stage" / "Epiphone Casino".
    E) S765 (and S773, 3.301.0) off: the lines of A are not recognized again ("- 12\" 千草藍 herbarium blue LP", "- w* obi & lyrics")."""
    main0 = H.MAIN
    attrs0 = dict(H.ATTRS)
    linked0 = H.LINKED.get('link_attribute_type')
    for i, n in enumerate(['piano', 'guitar', 'bass', 'drums (drum set)']):
        H.attr(9370 + i, n, 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.MAIN = H.MAIN.replace('  function sourceContext() {', '  window.__dci = { get SOURCES() { return SOURCES; }, ctx: () => sourceContext() };\n  function sourceContext() {', 1)
    READ = """(text) => { const r = window.__dci.SOURCES.text.toRelease({ text }, window.__dci.ctx());
      return { c: (r.credits || []).map(c => [c.who.name, c.role]), un: (r.unrecognized || []).map(String), ig: (r.ignored || []).map(x => [String(x.line || x.text || x), x.why || '']) }; }"""
    T = {
        'a': '- 12" 千草藍 herbarium blue LP\n- 6-panel trifold cover, printed on 350 gsm heavy stock\n- w* obi & lyrics\n- limited edition of 200 (from WV Sorcerer)',
        'b': 'Instagram: @wv_sorcerer_productions\nIG: @someband\n@someband_official\nw/ obi & lyrics\nobi strip',
        'c': 'X: Bass\nLyrics by Ann Red',
        'd': 'Anna Beispiel guitar, Nord Stage piano\nBen Muster bass, Epiphone Casino guitar',
    }
    results = []

    def page(p, off=()):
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
        return b, pg, errs
    try:
        with sync_playwright() as p:
            b, pg, errs = page(p)
            r = {k: pg.evaluate(READ, v) for k, v in T.items()}
            for k in T:
                print(k + ')', r[k])
            why = lambda k: [w for _l, w in r[k]['ig']]
            results.append(not r['a']['un'] and not r['a']['c'] and sorted(why('a')) == ['edition', 'edition', 'package', 'package'])
            results.append(not r['b']['un'] and not r['b']['c'] and sorted(why('b')) == ['package', 'package', 'web', 'web', 'web'])
            results.append(['X', 'Bass'] in r['c']['c'] and any(c[0] == 'Ann Red' for c in r['c']['c']) and not r['c']['ig'])
            results.append(sorted(n for n, _r in r['d']['c']) == ['Anna Beispiel', 'Anna Beispiel', 'Ben Muster', 'Ben Muster'] and ['Anna Beispiel', 'Nord Stage piano'] in r['d']['c'] and ['Ben Muster', 'Epiphone Casino guitar'] in r['d']['c'])
            b.close()
            b, pg, errs = page(p, off=['S765', 'S773'])  # ((3.301.0) S773 leaves "- 12\" … LP" out as an edition too)
            e = pg.evaluate(READ, T['a'])
            print('E)', e, errs)
            results.append(sorted(e['un']) == ['- 12" 千草藍 herbarium blue LP', '- w* obi & lyrics'] and not errs)
            b.close()
    finally:
        H.MAIN = main0
        H.ATTRS.clear()
        H.ATTRS.update(attrs0)
        H.LINKED['link_attribute_type'] = linked0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_texts3301():
    """Credits Importer 3.301.0 (collected items F-WITHLYRICS, F-WITHCLAUSE, F-PRESSEDAT, F-EDITIONEX; rules S771 – S773):
    A) "with <role> by <names>" a credit of its own: "with lyrics by Anna Beispiel" (lyrics by), "Music by Tom Test, with lyrics by Anna
       Beispiel." (both), "with words and music by …", "with arrangements by …", "Mixed by Tom Test with additional mixing by Anna Beispiel."
    B) "Pressed at Pallas in Germany with lacquers cut by Daniel K at SST." – Pallas pressed by, Daniel K the lacquer cut, SST lacquer cut at
       (until 3.300.0 "Daniel K – Pressed By"); "Pressed at Pallas in Germany." alone; the line of an edition before it in the same line.
    C) editions: "LP Edition of 1000 ex., 12” 140 gram black vinyl in a classic old style tip-on record jacket.", "140g Limited Edition
       "Crystal Clear" color vinyl …", "Edition of 300 pcs, 12″ 180g vinyl …" – left out as "edition" (with the package), not "not
       recognized" nor "promo".
    D) what stays: "Recorded with love by Tom Test." not recognized as before, "with Anna Beispiel" (S657), "Produced by Tom Test with Anna
       Beispiel." both producers.
    E) S771 – S773 off: as until 3.300.0."""
    main0 = H.MAIN
    H.MAIN = H.MAIN.replace('  function sourceContext() {', '  window.__dci = { get SOURCES() { return SOURCES; }, ctx: () => sourceContext() };\n  function sourceContext() {', 1)
    READ = """(text) => { const r = window.__dci.SOURCES.text.toRelease({ text }, window.__dci.ctx());
      return { c: (r.credits || []).map(c => [c.who.name, c.role]), co: (r.companies || []).map(c => [c.who ? c.who.name : c.name, c.role]),
        un: (r.unrecognized || []).map(String), ig: (r.ignored || []).map(x => [String(x.line || x.text || x), x.why || '', x.pkgWhy || '']) }; }"""
    T = {
        'a1': 'with lyrics by Anna Beispiel', 'a2': 'Music by Tom Test, with lyrics by Anna Beispiel.', 'a3': 'with words and music by Tom Test',
        'a4': 'with arrangements by Tom Test', 'a5': 'Mixed by Tom Test with additional mixing by Anna Beispiel.',
        'b1': 'Pressed at Pallas in Germany with lacquers cut by Daniel K at SST.', 'b2': 'Pressed at Pallas in Germany.',
        'b3': '140g Limited Edition "Crystal Clear" color vinyl inside a heavyweight jacket, with IARC OBI strip and poly-lined innersleeve. Pressed at Pallas in Germany with lacquers cut by Daniel K at SST.',
        'c1': 'LP Edition of 1000 ex., 12” 140 gram black vinyl in a classic old style tip-on record jacket.',
        'c2': '140g Limited Edition "Crystal Clear" color vinyl inside a heavyweight jacket, with IARC OBI strip and poly-lined innersleeve.',
        'c3': 'Edition of 300 pcs, 12″ 180g vinyl in a tip-on jacket.',
        'd1': 'Recorded with love by Tom Test.', 'd2': 'with Anna Beispiel', 'd3': 'Produced by Tom Test with Anna Beispiel.',
    }
    results = []

    def page(p, off=()):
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
        return b, pg, errs
    try:
        with sync_playwright() as p:
            b, pg, errs = page(p)
            r = {k: pg.evaluate(READ, v) for k, v in T.items()}
            for k in T:
                print(k + ')', r[k])
            names = lambda k: sorted(f'{n}|{x}' for n, x in r[k]['c'])  # noqa: E731
            cos = lambda k: sorted(f'{n}|{x}' for n, x in r[k]['co'])  # noqa: E731
            results.append(names('a1') == ['Anna Beispiel|Lyrics By'] and names('a2') == ['Anna Beispiel|Lyrics By', 'Tom Test|Music By']
                           and names('a3') == ['Tom Test|Music By', 'Tom Test|Words By'] and names('a4') == ['Tom Test|Arrangements By']
                           and names('a5') == ['Anna Beispiel|Additional mixing', 'Tom Test|Mixed By'] and not any(r[k]['un'] for k in ('a1', 'a2', 'a3', 'a4', 'a5')))
            results.append(names('b1') == ['Daniel K|Cut By [Lacquers]'] and cos('b1') == ['Pallas|Pressed By', 'SST|Lacquer cut At'] and cos('b2') == ['Pallas|Pressed By']
                           and cos('b3') == ['Pallas|Pressed By', 'SST|Lacquer cut At'] and [w for _l, w, _p in r['b3']['ig']] == ['edition'] and not r['b2']['un'] and not r['b3']['un'])
            results.append(all(not r[k]['un'] and [w for _l, w, _p in r[k]['ig']] == ['edition'] for k in ('c1', 'c2', 'c3'))
                           and all([x for _l, _w, x in r[k]['ig']] == ['package'] for k in ('c1', 'c2')))
            results.append(r['d1']['un'] == ['Recorded with love by Tom Test.'] and [w for _l, w, _p in r['d2']['ig']] == ['withOnly']
                           and names('d3') == ['Anna Beispiel|Produced By', 'Tom Test|Produced By'] and not errs)
            b.close()
            b, pg, errs = page(p, off=['S771', 'S772', 'S773'])
            e = {k: pg.evaluate(READ, T[k]) for k in ('a1', 'b1', 'c1')}
            print('E)', e)
            results.append(bool(e['a1']['un']) and [n for n, _x in e['b1']['co']] == ['Daniel K'] and bool(e['c1']['un']))
            b.close()
    finally:
        H.MAIN = main0
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_holder3302():
    """Credits Importer 3.302.0 (collected item F-HOLDERARTIST; rule S777): an explicit ℗ / © / licence line that names an artist of the
    release is a credit of that artist (artist – release: phonographic copyright, copyright, licensor), not a company.
    A) "Concert produced by James Quinlan" / "℗ 2026 James Quinlan © 2026 WEWANTSOUNDS. Licensed Courtesy of James Quinlan and the Don Cherry
       Estate.": James Quinlan producer, ℗ and licensor as credits; WEWANTSOUNDS © and Don Cherry Estate licensor stay companies.
    B) "Guitar – Tom Test" / "© & ℗ Tom Test & WV Sorcerer Productions 2026": Tom Test ℗ and © as credits, WV Sorcerer Productions a company.
    C) "Produced by Anna Beispiel" / "℗ 2026 Some Label Records": a company as before (no artist of that name).
    D) The pasted text A): James Quinlan's entry has the rows phonographic copyright and licensor (artist – release); no label entry of that name.
    E) S777 off: as until 3.301.0 (companies)."""
    main0 = H.MAIN
    H.MAIN = (H.MAIN.replace('  function sourceContext() {', '  window.__dci = { get SOURCES() { return SOURCES; }, ctx: () => sourceContext() };\n  function sourceContext() {', 1)
              .replace('  const S = {', '  const S = window.__S = {', 1))
    READ = """(text) => { const r = window.__dci.SOURCES.text.toRelease({ text }, window.__dci.ctx());
      return { c: (r.credits || []).map(c => c.who.name + '|' + c.role).sort(), co: (r.companies || []).map(c => (c.who ? c.who.name : c.name) + '|' + c.role).sort(), un: (r.unrecognized || []).map(String) }; }"""
    T = {
        'a': 'Concert produced by James Quinlan\n℗ 2026 James Quinlan © 2026 WEWANTSOUNDS. Licensed Courtesy of James Quinlan and the Don Cherry Estate.',
        'b': 'Guitar – Tom Test\n© & ℗ Tom Test & WV Sorcerer Productions 2026',
        'c': 'Produced by Anna Beispiel\n℗ 2026 Some Label Records',
    }
    ROWS = """window.__S.rows.filter(r => r.level !== 'skip').map(r => [(window.__S.artists.get(r.artistKey) || {}).name, !!r.company, (r.types || []).join('/'), r.level])"""
    results = []

    def page(p, off=()):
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
        H.settle(pg, 600)
        return b, pg, errs

    def paste(pg, text):
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', text)
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        return pg.evaluate(ROWS)
    try:
        with sync_playwright() as p:
            b, pg, errs = page(p)
            r = {k: pg.evaluate(READ, v) for k, v in T.items()}
            for k in T:
                print(k + ')', r[k])
            # ([F-CONCERTROLE] 3.349.0, R026) "Concert produced by": the producer credited "concert production" (until 3.348.0 "Produced By [Concert]")
            results.append(r['a']['c'] == ['James Quinlan|Concert produced By', 'James Quinlan|Licensed From', 'James Quinlan|Phonographic Copyright (p)']
                           and r['a']['co'] == ['Don Cherry Estate|Licensed From', 'WEWANTSOUNDS|Copyright (c)'] and not r['a']['un'])
            results.append(r['b']['c'] == ['Tom Test|Copyright (c)', 'Tom Test|Guitar', 'Tom Test|Phonographic Copyright (p)']
                           and r['b']['co'] == ['WV Sorcerer Productions|Copyright (c)', 'WV Sorcerer Productions|Phonographic Copyright (p)'] and not r['b']['un'])
            results.append(r['c']['c'] == ['Anna Beispiel|Produced By'] and r['c']['co'] == ['Some Label Records|Phonographic Copyright (p)'])
            d = paste(pg, T['a'])
            jq = sorted(x[2] for x in d if x[0] == 'James Quinlan')
            print('D)', d, errs)
            results.append(all(not x[1] for x in d if x[0] == 'James Quinlan') and 'phonographic copyright' in jq and 'licensor' in jq and 'producer' in jq and not errs)
            b.close()
            b, pg, errs = page(p, off=['S777'])
            e = {k: pg.evaluate(READ, T[k]) for k in ('a', 'b')}
            print('E)', e)
            results.append(e['a']['c'] == ['James Quinlan|Concert produced By'] and 'James Quinlan|Phonographic Copyright (p)' in e['a']['co']
                           and e['b']['c'] == ['Tom Test|Guitar'] and 'Tom Test|Copyright (c)' in e['b']['co'] and not errs)
            b.close()
    finally:
        H.MAIN = main0
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)

def case_recbystudio3307():
    """Credits Importer 3.307.0 (collected item F-RECBYLABEL; rule S795): "Recorded By" is a label's relationship – by the wording.
    A) "Recorded by Deep Tone Studio", "Recorded By – Deep Tone Studio", "Recorded live by Sonic Recordings": the label of that name ("Recorded By",
       entity label), no person.
    B) "Recorded by Deep Tone Studio at Abbey Road Studios, London": the label Deep Tone Studio, the place Abbey Road Studios recorded at.
    C) "Recorded by John Smith at Deep Tone Studio": John Smith (a person, "Recorded By"), Deep Tone Studio recorded at; "Recorded at Deep Tone
       Studio": the place.
    D) S795 off: "Recorded by Deep Tone Studio" a person's credit, as until 3.306.0."""
    texts = ['Recorded by Deep Tone Studio', 'Recorded By – Deep Tone Studio', 'Recorded live by Sonic Recordings', 'Recorded by Deep Tone Studio at Abbey Road Studios, London',
             'Recorded by John Smith at Deep Tone Studio', 'Recorded at Deep Tone Studio']
    got = read([{'text': t} for t in texts])
    node_off = NODE.replace("getItem: () => null", "getItem: (k) => (k === 'dci-rules-off' ? '[\"S795\"]' : null)", 1)
    js = subprocess.run(['node', '-e', node_off, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps([{'text': texts[0]}])], capture_output=True, text=True)
    got += json.loads(js.stdout) if not js.returncode else [{'credits': None, 'companies': None}]
    for t, g in zip(texts + ['(S795 off) ' + texts[0]], got):
        print('  ', t, '→', g and g['credits'], g and g['companies'])
    lab = lambda n: [n, 'Recorded By', 'label']  # noqa: E731
    results = [got[0]['companies'] == [lab('Deep Tone Studio')] and not got[0]['credits'],
               got[1]['companies'] == [lab('Deep Tone Studio')] and not got[1]['credits'],
               got[2]['companies'] == [lab('Sonic Recordings')] and not got[2]['credits'],
               lab('Deep Tone Studio') in got[3]['companies'] and any(c[0] == 'Abbey Road Studios' and c[1] == 'Recorded At' for c in got[3]['companies']) and not got[3]['credits'],
               got[4]['credits'] == [['John Smith', 'Recorded By']] and [c[:2] for c in got[4]['companies']] == [['Deep Tone Studio', 'Recorded At']],
               [c[:2] for c in got[5]['companies']] == [['Deep Tone Studio', 'Recorded At']] and not got[5]['credits'],
               got[6]['credits'] == [['Deep Tone Studio', 'Recorded By']] and not got[6]['companies']]
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_threeplaces3307():
    """Credits Importer 3.307.0 (collected item F-THREEPLACES; rule S797; S761): "Recorded at Blue Room Studio, Red Barn Studio and Green Door
    Studio, Leeds" – three places, each with the area Leeds (until 3.306.0 Red Barn Studio was the area of Blue Room Studio and lost); "Blue
    Room Studio, Leeds and Green Door Studio, York" each its city; "Friends and Neighbors, Brooklyn" one place."""
    node = NODE.replace("companies: r.companies.map((x) => [x.who.name, x.role, ...(x.entity ? [x.entity] : [])])", "companies: r.companies.map((x) => [x.who.name, x.role, x.who.area || ''])", 1)
    texts = ['Recorded at Blue Room Studio, Red Barn Studio and Green Door Studio, Leeds', 'Recorded at Blue Room Studio, Leeds and Green Door Studio, York', 'Recorded at Friends and Neighbors, Brooklyn']
    js = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps([{'text': t} for t in texts])], capture_output=True, text=True)
    got = json.loads(js.stdout) if not js.returncode else [{'companies': None}] * 3
    for t, g in zip(texts, got):
        print('  ', t, '→', g['companies'])
    results = [got[0]['companies'] == [['Blue Room Studio', 'Recorded At', 'Leeds'], ['Red Barn Studio', 'Recorded At', 'Leeds'], ['Green Door Studio', 'Recorded At', 'Leeds']],
               got[1]['companies'] == [['Blue Room Studio', 'Recorded At', 'Leeds'], ['Green Door Studio', 'Recorded At', 'York']],
               got[2]['companies'] == [['Friends and Neighbors', 'Recorded At', 'Brooklyn']]]
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_reading3309():
    """Credits Importer 3.309.0 – reading (collected items F-ONTITLEPAREN, F-FANTASYAMP, F-STARNAME, F-PAGEDATES, F-ROLEBYCOLON, F-WHEREPRINTED,
    F-HOLDERSIGNYEAR, F-CHANT; rules S812, S814, S817, S819, S821 – S823, S816), the text recognition alone (Node), each rule also switched off:
    A) S812 "Tsuyama Atsushi: chant (on La Nóvia)" – track 4; "Jane Roe: guitar (on Pink Lady & Dark Star)" – tracks 2, 3; "(on vinyl only)",
       "(on Unknown Song)" as before (not recognized).
    B) S814 "guitar, voice, kisses & hugs", "guitar, kisses and hugs" – one name of fantasy left out; "mixing & mastering" two roles.
    C) S817 "Mitsuko ☆ Tabata: guitar" one name (with the star); "Kawabata Makoto ☆ Higashi Hiroshi: guitar" two (until 3.308.0 one name);
       the parts named alone in the text ("Mitsuko: bass", "Tabata: piano") – two; a release artist "Mitsuko Tabata" – one.
    D) S819 "modified June 24, 2020" a date of the page (until 3.308.0 shop), "Tokio, Japan" as the first line left out.
    E) S821 "Cover Photo By: Ann Poe", "Photo by: Bob Roe", "Jane Doe - cover photo by".
    F) S822, S823 "Euphorium Records © 2024 [on back cover; on booklet back]", "© 2024 Euphorium Records [on disc]" – © of Euphorium Records
       (until 3.308.0 an entry "[on back cover; on booklet back]" and "Euphorium Records [on disc]"); "Name ℗ 2024".
    G) S816 "chant" asks (chantAsk) in an English text, not in a French one ("Marie Dupont : chant, guitare")."""
    T = ['Crystallized Encephalon', 'Pink Lady', 'Dark Star', 'La Nóvia']
    texts = [
        {'text': 'Tsuyama Atsushi: chant (on La Nóvia)\nJane Roe: guitar (on Pink Lady & Dark Star)\nAnn Poe: bass (on vinyl only)\nBob Doe: drums (on Unknown Song)', 'titles': T, 'count': 4},
        {'text': 'Mitsuko ☆ Tabata: guitar, voice, kisses & hugs\nJane Roe: guitar, kisses and hugs\nBob Doe: mixing & mastering'},
        {'text': 'Mitsuko ☆ Tabata: guitar, voice\nKawabata Makoto ☆ Higashi Hiroshi: guitar'},
        {'text': 'Mitsuko ☆ Tabata: guitar\nMitsuko: bass\nTabata: piano'},
        {'text': 'Mitsuko ☆ Tabata: guitar', 'artists': ['Mitsuko Tabata']},
        {'text': 'Tokio, Japan\nBob Doe: guitar\nmodified June 24, 2020\npublished September 15, 2017'},
        {'text': 'Cover Photo By: Ann Poe\nPhoto by: Bob Roe\nJane Doe - cover photo by'},
        {'text': 'Euphorium Records © 2024 [on back cover; on booklet back]\n© 2024 Euphorium Records [on disc]\nOther Label ℗ 2023'},
    ]
    on = read_titles(texts)
    # (the rules off: the switches the script reads from its storage – in Node a stub that answers them)
    global NODE
    node0 = NODE
    NODE = NODE.replace("getItem: () => null", "getItem: (k) => (k === 'dci-rules-off' ? JSON.stringify(['S812', 'S814', 'S817', 'S819', 'S821', 'S822', 'S823']) : null)", 1)
    try:
        off = read_titles(texts)
    finally:
        NODE = node0
    for t, a, b in zip(texts, on, off):
        print('  ', t['text'].replace('\n', ' | ')[:90])
        print('     an:', a and (a['credits'], a['companies'], a['unrecognized'], a['ignored']))
        print('     aus:', b and (b['credits'], b['companies'], b['unrecognized'], b['ignored']))
    if None in on or None in off:
        print('Ergebnis: FEHLER', [False])
        return
    cr = lambda r: [tuple(x) for x in r['credits']]  # noqa: E731
    co = lambda r: [tuple(x[:2]) for x in r['companies']]  # noqa: E731
    ok_a = (('Tsuyama Atsushi', 'chant', '3') in cr(on[0]) and ('Jane Roe', 'guitar', '1,2') in cr(on[0])
            and on[0]['unrecognized'] == ['Ann Poe: bass (on vinyl only)', 'Bob Doe: drums (on Unknown Song)']
            and not any(n == 'Tsuyama Atsushi' for n, *_ in cr(off[0])) and 'Tsuyama Atsushi: chant (on La Nóvia)' in off[0]['unrecognized'])
    ok_b = (cr(on[1]) == [('Mitsuko ☆ Tabata', 'guitar', 'all'), ('Mitsuko ☆ Tabata', 'voice', 'all'), ('Jane Roe', 'guitar', 'all'), ('Bob Doe', 'mixing', 'all'), ('Bob Doe', 'mastering', 'all')]
            and [w for w, _ in on[1]['ignored']] == ['fantasy', 'fantasy'] and 'kisses & hugs (Mitsuko ☆ Tabata)' in [x for _, x in on[1]['ignored']]
            and ('Mitsuko ☆ Tabata', 'kisses', 'all') in cr(off[1]))
    ok_c = (cr(on[2]) == [('Mitsuko ☆ Tabata', 'guitar', 'all'), ('Mitsuko ☆ Tabata', 'voice', 'all'), ('Kawabata Makoto', 'guitar', 'all'), ('Higashi Hiroshi', 'guitar', 'all')]
            and ('Kawabata Makoto ☆ Higashi Hiroshi', 'guitar', 'all') in cr(off[2]) and ('Mitsuko ☆ Tabata', 'piano', 'all') in cr(off[3])
            and cr(on[3]) == [('Mitsuko', 'guitar', 'all'), ('Tabata', 'guitar', 'all'), ('Mitsuko', 'bass', 'all'), ('Tabata', 'piano', 'all')]
            and cr(on[4]) == [('Mitsuko ☆ Tabata', 'guitar', 'all')])
    ok_d = (('pageDate', 'modified June 24, 2020') in [tuple(x) for x in on[5]['ignored']] and ('townAlone', 'Tokio, Japan') in [tuple(x) for x in on[5]['ignored']]
            and not on[5]['unrecognized'] and ('shop', 'modified June 24, 2020') in [tuple(x) for x in off[5]['ignored']] and 'Tokio, Japan' in off[5]['unrecognized'])
    ok_e = (cr(on[6]) == [('Ann Poe', 'Cover Photo', 'all'), ('Bob Roe', 'Photo', 'all'), ('Jane Doe', 'Cover photo', 'all')] and not on[6]['unrecognized']
            and len(off[6]['unrecognized']) == 3)
    ok_f = (co(on[7]) == [('Euphorium Records', 'Copyright (c)'), ('Euphorium Records', 'Copyright (c)'), ('Other Label', 'Phonographic Copyright (p)')] and not on[7]['unrecognized']
            and ('[on back cover; on booklet back]', 'Copyright (c)') in co(off[7]))
    node = NODE.replace("credits: r.credits.map((x) => [x.who.name, x.role, ...(x.tracks && x.tracks.spec ? [x.tracks.spec] : [])]),", "credits: r.credits.map((x) => [x.who.name, x.role, !!x.chantAsk]),", 1)
    g = [{'text': 'Tsuyama Atsushi: chant\nJane Roe: guitar'}, {'text': 'Marie Dupont : chant, guitare\nPaul Roux : basse'}]
    js = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(g)], capture_output=True, text=True)
    node_off = node.replace("getItem: () => null", "getItem: (k) => (k === 'dci-rules-off' ? JSON.stringify(['S816']) : null)", 1)
    js2 = subprocess.run(['node', '-e', node_off, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(g[:1])], capture_output=True, text=True)
    gg = json.loads(js.stdout) + json.loads(js2.stdout) if not js.returncode and not js2.returncode else [{'credits': None}] * 3
    print('   G)', [x['credits'] for x in gg])
    ok_g = (gg[0]['credits'] == [['Tsuyama Atsushi', 'chant', True], ['Jane Roe', 'guitar', False]] and [x[2] for x in gg[1]['credits'] or []] == [False, False, False]
            and gg[2]['credits'] == [['Tsuyama Atsushi', 'chant', False], ['Jane Roe', 'guitar', False]])
    results = [ok_a, ok_b, ok_c, ok_d, ok_e, ok_f, ok_g]
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_barryguy3316():
    """Credits Importer 3.316.0 (Barry Guy "Plays", Maya Recordings; rules S848 – S852; decided 2026-12-10) – the text adapter in Node, the about text and
    the credits of the page as one text (data/barryguy3316.json; the about text in other words).
    A) "Live recordings from the seventies apart from “Memo I“ recorded on August 1, 2000, by Tryggvi Tryggvason and “Anaklasis”, live recording
       from 2003." – Tryggvi Tryggvason recorded track 4 only; no person "Live Recording"; the rest left out as dates of the recordings (S848).
    B) "All tracks mastered by Ferran Conangla, Barcelona." – mastering Ferran Conangla, "Mastered In" Barcelona (S849); "Barry Guy" below the first
       person's prose: liner notes (S852); "… photographs on the inside of the gatefold … by the great photographer Jim Four": photography credited
       "inside gatefold" (S850); "“Ausdrücke – Rondo für einen Clown” by Hubert Stuppner" in a sentence: the composer of track 2, a suggestion (S851).
    C) More of S849: "Recorded and mixed by Jane Roe (Leeds)" – recorded in and mixed in Leeds; "Jane Roe – mastering, Berlin"; "Mastered by Bob
       Katz, Spain" – Spain where he is from (left out); "Mastered by Bob Katz, Bernie Grundman" – two people (as before); S849 off: Barcelona a person.
    D) S848 with "except"; S852 not below prose in the third person ("Barry Guy is a bassist …")."""
    import json as _json
    d = _json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'barryguy3316.json'), encoding='utf-8'))
    js = r"""
const off = JSON.parse(process.argv[3]);
global.localStorage = { getItem: (k) => (k === 'dci-rules-off' ? JSON.stringify(off) : null), setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const isRole = (phrase) => { const p = m.parseRoleNotation(phrase)[0]; if (!p || !p.base || /\d/.test(p.base)) return false;
  const r = m.mapRole(p.base, p.mods); return !!(r.rule && r.rule !== 'R096' && !r.fallback) || !!r.translated || /^(?:additional\s+)?(piano|bass|guitar|drums|double bass)$/i.test(p.base); };
const isCompanyRole = (role) => /copyright|phonographic|published|rights society|distributed|recorded at|mixed at|mastered at|(?:recorded|mixed|mastered|remixed|engineered|edited|produced|arranged) in|broadcast by/i.test(role) && !!m.mapCompanyRole(role).rule;
console.log(JSON.stringify(JSON.parse(process.argv[2]).map((c) => {
  const r = m.SOURCES.text.parse(c.text, { isRole, isCompanyRole, resolveTracks: () => null, trackCount: c.titles.length, artistNames: ['Barry Guy'], titleNames: c.titles,
    resolveTitles: (ts) => { const ix = new Set(); const un = []; ts.forEach((t) => { const k = c.titles.findIndex((x) => x.toLowerCase() === t.toLowerCase()); if (k >= 0) ix.add(k); else un.push(t); }); return { indexes: ix, unresolved: un }; } });
  return { credits: r.credits.map((x) => [x.who.name, x.role, x.tracks && x.tracks.indexes ? [...x.tracks.indexes].join(',') : 'all', x.promo ? 'promo' : '']),
    companies: r.companies.map((x) => [x.who.name, x.role]), unrecognized: r.unrecognized, ignored: r.ignored.map((i) => [i.why, i.text]) };
})));"""
    T = d['titles']

    def run(texts, off=()):
        out = subprocess.run(['node', '-e', js, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps([{'text': t, 'titles': T} for t in texts]), json.dumps(list(off))], capture_output=True, text=True)
        if out.returncode:
            print(out.stderr[-1500:])
            return [None] * len(texts)
        return json.loads(out.stdout)
    full = run([d['about'] + '\n\ncredits\n' + d['credits']])[0]
    print('A/B)', full['credits'], '\n     ', full['companies'], '\n      unrec', full['unrecognized'], '\n      left out', [i for i in full['ignored'] if i[0] in ('recDate', 'origin')])
    cr = full['credits']
    results = [['Tryggvi Tryggvason', 'Recorded By', '3', ''] in cr and not any(c[0] == 'Live Recording' for c in cr)
               and ['recDate', 'Live recordings from the seventies'] in full['ignored'] and ['recDate', '“Anaklasis”, live recording from 2003'] in full['ignored'],
               ['Ferran Conangla', 'Mastered By', 'all', ''] in cr and ['Barcelona', 'Mastered In'] in full['companies'] and not any(c[0] == 'Barcelona' for c in cr)
               and ['Barry Guy', 'Liner Notes', 'all', ''] in cr and ['Jim Four', 'Photography [Inside Gatefold]', 'all', ''] in cr and ['Hubert Stuppner', 'Composed By', '1', 'promo'] in cr
               and not full['unrecognized']]
    more = run(['Recorded and mixed by Jane Roe (Leeds).', 'Jane Roe – mastering, Berlin', 'Mastered by Bob Katz, Spain.', 'Mastered by Bob Katz, Bernie Grundman.'])
    off = run(['All tracks mastered by Ferran Conangla, Barcelona.'], off=['S849'])
    print('C)', [(x['credits'], x['companies'], [i for i in x['ignored'] if i[0] == 'origin']) for x in more], '\n   aus:', off[0]['credits'], off[0]['companies'])
    results.append(more[0]['companies'] == [['Leeds', 'Recorded In'], ['Leeds', 'Mixed In']] and [c[:2] for c in more[0]['credits']] == [['Jane Roe', 'Recorded By'], ['Jane Roe', 'Mixed By']]
                   and more[1]['companies'] == [['Berlin', 'Mastered In']] and [c[:2] for c in more[1]['credits']] == [['Jane Roe', 'mastering']]
                   and [c[:2] for c in more[2]['credits']] == [['Bob Katz', 'Mastered By']] and ['origin', 'Spain'] in more[2]['ignored'] and not more[2]['companies']
                   and sorted(c[0] for c in more[3]['credits']) == ['Bernie Grundman', 'Bob Katz'] and not more[3]['companies']
                   and any(c[0] == 'Barcelona' for c in off[0]['credits']) and not off[0]['companies'])
    exc = run(['All tracks recorded live in 1977 except “Memo I” recorded by Tryggvi Tryggvason.',
               'Barry Guy is a bassist and composer from London whose work bridges improvised and written music for more than fifty years now.\n\nBarry Guy'])
    print('D)', exc[0]['credits'], exc[1]['credits'], exc[1]['ignored'][-1:])
    results.append(exc[0]['credits'] == [['Tryggvi Tryggvason', 'Recorded By', '3', '']] and not any(c[1] == 'Liner Notes' for c in exc[1]['credits']))
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_colonlines3317():
    """Credits Importer 3.317.0 (rules S857 – S862, D052, D053; decided 2026-12-10; Duo & Solo, Da Vinci Classics) – lines "<head>: <what>" that say when
    and where, in Node: every form tried on 2026-12-10 (data/colon3317.json: 89 + 37 + 34 lines and 13 more) and what the text reader reads of it –
    the persons with their roles, the places and areas, the suggestions held (promo), the names asked as a broadcaster's (bcName), the places of a
    person's tracks (subjectOf), the lines not recognized. UPDATE=1 writes the readings anew (after a change that is meant).
    A) As stored – among them "Recording: September 30, 2023, Sotto il Mare Studio Recording, Madonna dell'uva secca (Verona), Italy": the place Sotto il
       Mare Studio (until 3.316.0 four persons); "Recording: John Smith, September 2023": John Smith; "Aufnahme: Hans Müller": the recording engineer;
       "Toningenieur: Hans Müller, Studio F, Radio Bremen": the place Studio F; "Recording producer: Jane Doe": the producer; "Mixing: NDR" asked;
       "Abbey Road Studios: John Smith" a suggestion; "Barry Guy: recorded … at Sotto il Mare Studio" the place of his tracks.
    B) The rules off (S857 – S862): as 3.316.0 – four persons of the first line, "Designed in Japan" not left out."""
    import json as _json
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'colon3317.json')
    d = _json.load(open(path, encoding='utf-8'))
    js = r"""
const off = JSON.parse(process.argv[3]);
global.localStorage = { getItem: (k) => (k === 'dci-rules-off' ? JSON.stringify(off) : null), setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const isRole = (phrase) => { const p = m.parseRoleNotation(phrase)[0]; if (!p || !p.base || /\d/.test(p.base)) return false;
  const r = m.mapRole(p.base, p.mods); return !!(r.rule && r.rule !== 'R096' && !r.fallback) || !!r.translated || /^(?:additional\s+)?(piano|bass|guitar|drums|double bass|violin|synthesizer)$/i.test(p.base); };
const isCompanyRole = (role) => /copyright|phonographic|published|rights society|distributed|recorded at|mixed at|mastered at|(?:recorded|mixed|mastered|remixed|engineered|edited|produced|arranged|printed|manufactured|pressed|made) in|broadcast by/i.test(role) && !!m.mapCompanyRole(role).rule;
const trackSet = (n) => (spec) => { const set = new Set();
  for (const part of String(spec).replace(/\b(?:tracks?)\b/gi, '').trim().split(/\s*(?:,|&|\band\b)\s*/)) { if (!part) continue;
    const r = part.match(/^(\d+)\s*(?:[-–—]|to)\s*(\d+)$/); const a = r ? Number(r[1]) : Number(part); const b = r ? Number(r[2]) : Number(part);
    if (!a || !b || b < a || b > n) return null; for (let i = a; i <= b; i++) set.add(i - 1); }
  return set.size ? set : null; };
console.log(JSON.stringify(JSON.parse(process.argv[2]).map((c) => {
  const r = m.SOURCES.text.parse(c.text, { isRole, isCompanyRole, resolveTracks: trackSet(4), trackCount: 4, artistNames: c.artists || [], labelNames: c.labels || [], titleNames: [],
    resolveTitles: () => ({ indexes: new Set(), unresolved: [] }) });
  return { credits: r.credits.map((x) => [x.who.name, x.role, ...(x.promo ? ['promo'] : []), ...(x.bcName ? ['bc'] : [])]),
    companies: r.companies.map((x) => [x.who.name, x.role, ...(x.tracks && x.tracks.indexes ? ['tracks ' + [...x.tracks.indexes].map((i) => i + 1).join(',')] : []), ...(x.subjectOf ? ['of ' + x.subjectOf.join(', ')] : [])]), unrecognized: r.unrecognized.length,
    ignored: r.ignored.map((i) => i.why).filter((w) => w === 'designedIn') };
})));"""

    def run(cases, off=()):
        out = subprocess.run(['node', '-e', js, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(cases), json.dumps(list(off))], capture_output=True, text=True)
        if out.returncode:
            print(out.stderr[-1500:])
            return None
        return json.loads(out.stdout)
    got = run(d['lines'])
    if got is None:
        print('Ergebnis: FEHLER [Node]')
        return False
    if os.environ.get('UPDATE') == '1':
        for c, g in zip(d['lines'], got):
            c['read'] = g
        _json.dump(d, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('Ergebnis: OK [neu geschrieben]')
        return True
    diff = [(c['id'], c['text'], c.get('read'), g) for c, g in zip(d['lines'], got) if c.get('read') != g]
    for x in diff[:12]:
        print('   ≠', x[0], x[1].replace('\n', ' ⏎ ')[:70], '\n      gespeichert:', x[2], '\n      jetzt:      ', x[3])
    print(f'A) {len(d["lines"])} Zeilen, verschieden: {len(diff)}')
    results = [not diff]
    first = run([d['lines'][0], next(c for c in d['lines'] if c['id'] == 'x7')], off=['S857', 'S858', 'S859', 'S860', 'S861', 'S862', 'S849'])
    print('B)', first)
    results.append(first is not None and sorted(c[0] for c in first[0]['credits']) == ['Italy', "Madonna dell'uva secca", 'September 30', 'Sotto il Mare Studio Recording'] and not first[1]['ignored'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_credits3318():
    """Credits Importer 3.318.0 (collected items F-TITLEFUZZY, F-EXCEPTBY, F-QUOTESLINE, F-LAYOUTSPACE; rules S871 – S874; decided 2026-12-11) – in Node, the
    tracks of "Winter Boogie" (MusicBrainz: "Swing It Wide", "Trincle Tincle"):
    A) The credits of Bandcamp: "6. Trinkle Tinkle" left out with MusicBrainz's spelling; "All Music by A (GEMA) and B (TONO) except “Trinkle Tinkle” by
       Thelonious Monk.": A and B on tracks 1 – 5, Monk on 6, no rights society; the quotation line left out as a quotation (two of it: track 1 "Green
       Chimneys", track 3 "Reflections", both by Thelonious Monk); "Cover and lay out by": cover, layout.
    B) More forms: "except “T” (Name)", "…, except “T” composed by Name", "except track 6 by Name", "apart from", "save for"; "lay-out"; "“Song” quotes “X”
       (Name)".
    C) The rules off: as 3.317.0 – the first name on all tracks, the others lost; the lines not recognized."""
    TITLES = ['Winter Boogie Part 1', 'Winter Boogie Part 2', 'What Time Do We Meet?', 'Swing It Wide', 'Sweeping Tongues', 'Trincle Tincle']
    WB = ('1. Winter Boogie part 1\n2. Winter Boogie part 2\n3. What time do we meet?\n4. Swing it wide!\n5. Sweeping Tongues\n6. Trinkle Tinkle\n\n'
          'All Music by Alexander von Schlippenbach (GEMA) and Paal Nilssen-Love (TONO) except “Trinkle Tinkle” by Thelonious Monk.\n'
          'Track 1 has quotes from “Green Chimneys”, track 3 from “Reflections”; both by Thelonious Monk.\nCover and lay out by Lasse Marhaug')
    js = r"""
const off = JSON.parse(process.argv[3]);
global.localStorage = { getItem: (k) => (k === 'dci-rules-off' ? JSON.stringify(off) : null), setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const isRole = (phrase) => { const p = m.parseRoleNotation(phrase)[0]; if (!p || !p.base || /\d/.test(p.base)) return false;
  const r = m.mapRole(p.base, p.mods); return !!(r.rule && r.rule !== 'R096' && !r.fallback) || !!r.translated; };
const isCompanyRole = (role) => /copyright|phonographic|published|rights society|recorded at|recorded in/i.test(role) && !!m.mapCompanyRole(role).rule;
const T = JSON.parse(process.argv[4]);
const trackSet = (spec) => { const set = new Set(); for (const part of String(spec).replace(/\b(?:tracks?)\b/gi, '').trim().split(/\s*(?:,|&|\band\b)\s*/)) { const n = Number(part); if (!n || n > T.length) return null; set.add(n - 1); } return set.size ? set : null; };
const resolveTitles = (ts) => { const ix = new Set(); const un = []; ts.forEach((t) => { const k = T.findIndex((x) => x.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ' ').trim() === String(t).toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ' ').trim()); if (k >= 0) ix.add(k); else un.push(t); }); return { indexes: ix, unresolved: un }; };
console.log(JSON.stringify(JSON.parse(process.argv[2]).map((text) => {
  const r = m.SOURCES.text.parse(text, { isRole, isCompanyRole, resolveTracks: trackSet, trackCount: T.length, artistNames: [], titleNames: T, trackTitles: T, resolveTitles });
  return { credits: r.credits.map((x) => [x.who.name, x.role, x.tracks && x.tracks.indexes ? x.tracks.indexes.map((i) => i + 1).join(',') : 'all']),
    companies: r.companies.map((x) => x.who.name), unrec: r.unrecognized, ignored: r.ignored.map((i) => [i.why, i.text, ...(i.mb ? [i.mb] : [])]),
    quotes: (r.quotes || []).map((q) => [q.work, q.by, [...q.scope.set].map((i) => i + 1).join(',')]) };
})));"""

    def run(texts, off=()):
        out = subprocess.run(['node', '-e', js, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(texts), json.dumps(list(off)), json.dumps(TITLES)], capture_output=True, text=True)
        if out.returncode:
            print(out.stderr[-1500:])
            return None
        return json.loads(out.stdout)
    MORE = ['All compositions by John Doe except “Swing It Wide” (Thelonious Monk).', 'All tracks composed by John Doe, except “Swing It Wide” composed by Thelonious Monk',
            'Music by Jane Roe and John Doe, except track 6 by Thelonious Monk.', 'Music by Jane Roe apart from “Swing It Wide” by Thelonious Monk',
            'Music by Jane Roe save for “Swing It Wide” by Thelonious Monk', 'Cover and lay-out by Lasse Marhaug', '“Sweeping Tongues” quotes “Green Chimneys” (Thelonious Monk).']
    got = run([WB] + MORE)
    results = []
    if got is None:
        print('Ergebnis: FEHLER [Node]')
        return False
    a = got[0]
    print('A)', a['credits'], a['companies'], a['unrec'], '\n  ', a['ignored'], a['quotes'])
    results.append(sorted(a['credits']) == sorted([['Alexander von Schlippenbach', 'Music By', '1,2,3,4,5'], ['Paal Nilssen-Love', 'Music By', '1,2,3,4,5'], ['Thelonious Monk', 'Music By', '6'],
                                                    ['Lasse Marhaug', 'Cover By', 'all'], ['Lasse Marhaug', 'Layout', 'all']])
                   and not a['companies'] and not a['unrec'] and ['trackTitleSpelled', '6. Trinkle Tinkle', 'Trincle Tincle'] in a['ignored']
                   and a['quotes'] == [['Green Chimneys', 'Thelonious Monk', '1'], ['Reflections', 'Thelonious Monk', '3']])
    want = [[['John Doe', 'Compositions', '1,2,3,5,6'], ['Thelonious Monk', 'Compositions', '4']], [['John Doe', 'Composed By', '1,2,3,5,6'], ['Thelonious Monk', 'Composed By', '4']],
            [['Jane Roe', 'Music By', '1,2,3,4,5'], ['John Doe', 'Music By', '1,2,3,4,5'], ['Thelonious Monk', 'Music By', '6']],
            [['Jane Roe', 'Music By', '1,2,3,5,6'], ['Thelonious Monk', 'Music By', '4']], [['Jane Roe', 'Music By', '1,2,3,5,6'], ['Thelonious Monk', 'Music By', '4']],
            [['Lasse Marhaug', 'Cover By', 'all'], ['Lasse Marhaug', 'Layout', 'all']], []]
    print('B)', [g['credits'] for g in got[1:]], got[-1]['quotes'])
    results.append([g['credits'] for g in got[1:]] == want and got[-1]['quotes'] == [['Green Chimneys', 'Thelonious Monk', '5']] and not any(g['unrec'] for g in got[1:]))
    c = run([WB], off=['S871', 'S872', 'S873', 'S874'])[0]
    print('C)', c['credits'], c['unrec'])
    results.append([x for x in c['credits'] if x[0] != 'Lasse Marhaug'] == [['Alexander von Schlippenbach', 'All Music By', 'all']] and '6. Trinkle Tinkle' in c['unrec']
                   and 'Cover and lay out by Lasse Marhaug' in c['unrec'] and any(u.startswith('Track 1 has quotes') for u in c['unrec']))
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_quoteline3318():
    """Credits Importer 3.318.0 (collected item F-QUOTESLINE; rule S873; S453; decided 2026-12-11): a pasted text – "Track 1 has quotes from “Elegie” and
    “Hommage à J.S.B.”; both by György Kurtág." Track 1 is linked to a work in MusicBrainz; MusicBrainz has Kurtág's Elegie once and two works "Hommage à J.S.B.".
    A) At track 1 of the works matrix "quotes music from" Elegie and Hommage à J.S.B. (two to choose from); no entry György Kurtág (until 3.317.0 the line
       not recognized).
    B) S873 off: nothing of it, the line not recognized."""
    KURTAG = H.uid('5a5a5a5a', 30)
    EL, H1, H2 = H.uid('cccccccc', 130), H.uid('cccccccc', 131), H.uid('cccccccc', 132)
    lts0 = dict(H.LTS)
    H.lt(1050, 'c8283596-6ad1-4e09-8d49-3a7f7a1b1050', 'musical quotation', 'work', 'work', ())
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    k = lambda: [{'target-type': 'artist', 'type': 'composer', 'artist': {'id': KURTAG, 'name': 'György Kurtág'}}]  # noqa: E731
    ws0 = list(H.WORK_SEARCH)
    H.WORK_SEARCH[:] = [{'id': EL, 'title': 'Elegie', 'aliases': [], 'relations': k()},
                        {'id': H1, 'title': 'Hommage à J.S.B.', 'disambiguation': 'Játékok I', 'aliases': [], 'relations': k()},
                        {'id': H2, 'title': 'Hommage à J.S.B.', 'disambiguation': 'Játékok III', 'aliases': [], 'relations': k()}]
    H.JS_WORKS.update({EL: (7130, 'Elegie'), H1: (7131, 'Hommage à J.S.B.'), H2: (7132, 'Hommage à J.S.B.')})
    TEXT = 'Piano: Ann Key\n\nTrack 1 has quotes from “Elegie” and “Hommage à J.S.B.”; both by György Kurtág.'
    LOGS = "[...document.querySelectorAll('#dci-log li')].map(li => li.textContent.slice(9))"
    SUGG = "(w) => [...document.querySelectorAll(`tr[data-work=\"${w}\"] .dci-mx-arrsugg`)].map(n => [n.textContent.replace(/\\s+/g, ' ').trim(), n.querySelectorAll('select option').length])"

    def run(p, off=()):
        H.RULES_OFF = list(off)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        pg, errs = H.open_mb_edit(H.new_context(b), companion=False)
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', TEXT)
        pg.click('[data-act=text-load]')
        H.wait_for(pg, f"{LOGS}.filter(x => /Import complete/.test(x)).length >= 2", 60)
        H.settle(pg, 3000)
        out = {'s0': pg.evaluate(f"({SUGG})(0)"), 's1': pg.evaluate(f"({SUGG})(1)"),
               'all': pg.evaluate("[...document.querySelectorAll('.dci-mx-arrsugg')].map(n => [(n.closest('tr') || {dataset: {}}).dataset.work, (n.closest('tr') || {dataset: {}}).dataset.track, n.textContent.replace(/\\s+/g, ' ').trim()])"),
               'names': pg.evaluate("[...document.querySelectorAll('section.dci-group .dci-gname strong')].map(s => s.textContent.trim())"),
               'unrec': pg.evaluate("(window.__S && window.__S.release && window.__S.release.unrecognized) || []") if False else pg.evaluate("[...document.querySelectorAll('[data-el=unrec] li, .dci-unrec li')].map(l => l.textContent)"), 'errs': errs}
        b.close()
        return out
    results = []
    try:
        with sync_playwright() as p:
            a = run(p)
            print('A)', a['all'], a['s0'], a['s1'], [n for n in a['names'] if 'Kurt' in n], a['errs'])
            results.append(len(a['s0']) == 2 and any('Elegie' in x[0] for x in a['s0']) and any(x[1] == 2 for x in a['s0']) and not [n for n in a['names'] if 'Kurt' in n] and not a['errs'])
            b = run(p, off=['S873'])
            print('B)', b['s0'], b['s1'], [u[:40] for u in b['unrec']])
            results.append(not b['s0'] and not b['s1'] and any('quotes from' in u for u in b['unrec']))
    finally:
        H.WORK_SEARCH[:] = ws0
        H.LTS.clear()
        H.LTS.update(lts0)
        H.LINKED['link_type'] = {str(k2): v for k2, v in H.LTS.items()}
        H.RULES_OFF = []
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_credits3320():
    """Credits Importer 3.320.0 (collected items F-PLACEYEARTAIL, F-ORIGINALART, F-ARTPIECE, F-EDITIONCOVER, F-PROMOLAST, F-YEARPUBSOC; rules S881 – S885;
    decided 2026-12-11) – in Node, the texts of Steve Roach "Sounds From Where" and their neighbours:
    A) The credits: "Recorded at the Timehouse 2026," – Timehouse; "Original art on each cover (300) by Steve" – artwork, "on each cover (300)" the
       edition; "2026 Soundquest Music BMI" – Soundquest Music (asked: ©, ℗ or the publisher; 2026) and BMI; nothing not recognized.
    B) "… art piece created by Steve between 2021 and 2026." – artwork; "… no other physical release … once they are gone." and its neighbours in
       English, German, Spanish, French, Italian – left out ("no reprint"); "Reissue of the 1975 album.", "Second pressing." are none of them.
    C) The text of the CD: "Handmade printed cover by Steve, numbered. signed LTD 300 copies. Every cover is an original creation." – artwork;
       "numbered.", "signed LTD 300 copies." the edition; the last sentence prose.
    D) Neighbours: "Recorded at Timehouse, 2026", "Recorded at 35 Street Studio", "Recorded at Studio 2 2019" (Studio 2); "Handmade CD sleeve by Sam
       Giles" (design, "sleeve"); "The artwork was created by Jane Roe in 2020."; "Original artwork - Albert Irvin, COMET, 1988" and "Original Oil on
       Canvas Cover Artwork by Ann Lee" as before; "℗ 2026 Soundquest Music BMI" – ℗ Soundquest Music, BMI; "Soundquest Music (BMI)" – the publisher
       as before; "2019 Bar Songs-ASCAP" – asked as A; "℗ & © 2026 Soundquest Music BMI" – ℗ and © Soundquest Music (S777), BMI; "Soundquest
       Music-BMI" – the publisher as before.
    E) The rules off (and S896 of 3.322.0, which reads a year and a name too): as 3.319.0 – the lines not recognized."""
    js = r"""
const off = JSON.parse(process.argv[3]);
global.localStorage = { getItem: (k) => (k === 'dci-rules-off' ? JSON.stringify(off) : null), setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const isRole = (phrase) => { const p = m.parseRoleNotation(phrase)[0]; if (!p || !p.base || /\d/.test(p.base)) return false;
  const r = m.mapRole(p.base, p.mods); return !!(r.rule && r.rule !== 'R096' && !r.fallback) || !!r.translated; };
const isCompanyRole = (role) => /copyright|phonographic|published|rights society|recorded at|recorded in/i.test(role) && !!m.mapCompanyRole(role).rule;
console.log(JSON.stringify(JSON.parse(process.argv[2]).map((text) => {
  const r = m.SOURCES.text.parse(text, { isRole, isCompanyRole, resolveTracks: () => null, trackCount: 1, artistNames: [], titleNames: ['Sounds From Where'], trackTitles: ['Sounds From Where'] });
  return { credits: r.credits.map((x) => [x.who.name, x.role, ...(x.roleCredit ? [x.roleCredit] : []), ...(x.physArt ? ['physArt'] : [])]),
    companies: r.companies.map((x) => [x.who.name, x.role, ...(x.yhAsk ? [x.yhAsk.year] : [])]), unrec: r.unrecognized, ignored: r.ignored.map((i) => [i.why, i.text]) };
})));"""

    def run(texts, off=()):
        out = subprocess.run(['node', '-e', js, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(texts), json.dumps(list(off))], capture_output=True, text=True)
        if out.returncode:
            print(out.stderr[-1500:])
            return None
        return json.loads(out.stdout)
    CREDITS = 'Recorded at the Timehouse 2026, \nOriginal art on each cover (300) by Steve\nMastered by Steve\nInsert card design by Nathan Youngblood\n2026 Soundquest Music BMI'
    ABOUT = 'Every cover is a one-of-a-kind handmade printed art piece created by Steve between 2021 and 2026.\nThere will be no other physical release on any medium once they are gone.'
    NOREP = ['This edition will not be repressed.', 'One-time pressing.', 'No second edition.', "Once they're gone, they're gone.", 'Keine Nachpressung.', 'Edición única.',
             'Pas de réédition.', 'Nessuna ristampa.']
    NOT = ['Reissue of the 1975 album.', 'Second pressing.']
    CD = 'Handmade printed cover by Steve, numbered. signed LTD 300 copies. Every cover is an original creation.'
    MORE = ['Recorded at Timehouse, 2026', 'Recorded at 35 Street Studio', 'Recorded at Studio 2 2019', 'Handmade CD sleeve by Sam Giles', 'The artwork was created by Jane Roe in 2020.',
            'Original artwork - Albert Irvin, COMET, 1988', 'Original Oil on Canvas Cover Artwork by Ann Lee', '℗ 2026 Soundquest Music BMI', 'Soundquest Music (BMI)', '2019 Bar Songs-ASCAP',
            '℗ & © 2026 Soundquest Music BMI', 'Soundquest Music-BMI']
    got = run([CREDITS, ABOUT, '\n'.join(NOREP), '\n'.join(NOT), CD] + MORE)
    results = []
    if got is None:
        print('Ergebnis: FEHLER [Node]')
        return False
    a, b, n1, n2, c = got[:5]
    print('A)', a)
    results.append(['Steve', 'Artwork By', 'physArt'] in a['credits'] and ['Timehouse', 'Recorded At'] in a['companies'] and ['Soundquest Music', 'Published By', '2026'] in a['companies']
                   and ['BMI', 'Rights Society'] in a['companies'] and not a['unrec'] and ['edition', 'on each cover (300)'] in a['ignored'])
    print('B)', b, '|', n1['ignored'], '|', n2)
    results.append(['Steve', 'Artwork By', 'physArt'] in b['credits'] and not b['unrec'] and [i[0] for i in b['ignored']] == ['noReprint']
                   and [i[0] for i in n1['ignored']] == ['noReprint'] * len(NOREP) and not n1['unrec'] and not any(i[0] == 'noReprint' for i in n2['ignored']))
    print('C)', c)
    results.append(c['credits'] == [['Steve', 'Artwork By', 'physArt']] and ['edition', 'numbered.'] in c['ignored'] and ['edition', 'signed LTD 300 copies.'] in c['ignored']
                   and ['prose', 'Every cover is an original creation.'] in c['ignored'] and not c['unrec'])
    d = got[5:]
    print('D)', [(g['credits'], g['companies'], g['unrec']) for g in d])
    want = [([], [['Timehouse', 'Recorded At']]), ([], [['35 Street Studio', 'Recorded At']]), ([], [['Studio 2', 'Recorded At']]), ([['Sam Giles', 'Design By', 'sleeve']], []),
            ([['Jane Roe', 'Artwork By']], []), ([['Albert Irvin', 'Original artwork By']], []), ([['Ann Lee', 'Illustration']], []),
            ([], [['Soundquest Music', 'Phonographic Copyright (p)'], ['BMI', 'Rights Society']]), ([], [['BMI', 'Rights Society'], ['Soundquest Music', 'Published By']]),
            ([], [['Bar Songs', 'Published By', '2019'], ['ASCAP', 'Rights Society']]),
            ([], [['Soundquest Music', 'Phonographic Copyright (p)'], ['Soundquest Music', 'Copyright (c)'], ['BMI', 'Rights Society']]),
            ([], [['Soundquest Music', 'Published By'], ['BMI', 'Rights Society']])]
    results.append([(g['credits'], sorted(g['companies'])) for g in d] == [(x, sorted(y)) for x, y in want] and not any(g['unrec'] for g in d))
    e = run([CREDITS, ABOUT, CD, 'Recorded at Studio 2 2019', '℗ 2026 Soundquest Music BMI'], off=['S881', 'S882', 'S884', 'S885', 'S896'])
    print('E)', [g['unrec'] for g in e], e[4]['companies'])
    results.append({'Recorded at the Timehouse 2026,', 'Original art on each cover (300) by Steve', '2026 Soundquest Music BMI'} <= set(e[0]['unrec'])
                   and CD in e[2]['unrec'] and 'Recorded at Studio 2 2019' in e[3]['unrec'] and ['Soundquest Music BMI', 'Phonographic Copyright (p)'] in e[4]['companies'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_improv3321():
    """Credits Importer 3.321.0 (collected item F-IMPROVALLLANG, rule S887; S348, S650, S222) – in Node: "all improvised" in the languages of the word
    lists, the players of any form of line the composers (marked as improvisations).
    A) "Esta canción fue improvisada en su totalidad" with "Name- instrument" lines; "I, II, III por el diablo y todos sus amigos" left out with it.
    B) "All music is improvised." (colon lines), "All music was completely improvised." (dash lines), "Komplett improvisiert.", "Entièrement improvisé.",
       "Interamente improvvisato.", "Toda la música es improvisada.", Portuguese, Italian ("Tutti i brani …"), Dutch, Swedish, Norwegian, Polish – the
       players composers.
    C) Neighbours: "Partly improvised.", "Improvised solos.", "I improvised the intro." – no composers (not recognized as before); "Improvisations by A and B" – only those; a text
       that names a composer ("Music by Ann Lee") – nobody more.
    D) S887 off: the Spanish line left out without composers, the dash lines' text not recognized (as until 3.320.0)."""
    node = NODE.replace("credits: r.credits.map((x) => [x.who.name, x.role, ...(x.tracks && x.tracks.spec ? [x.tracks.spec] : [])]),",
                        "credits: r.credits.map((x) => [x.who.name, x.role, x.improv ? 'improv' : '']),").replace(
        "global.localStorage = { getItem: () => null,", "global.localStorage = { getItem: (k) => (k === 'dci-rules-off' ? process.env.DCI_OFF || null : null),", 1)

    def run(texts, off=()):
        out = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps([{'text': t} for t in texts])],
                             capture_output=True, text=True, env={**os.environ, 'DCI_OFF': json.dumps(list(off))})
        if out.returncode:
            print(out.stderr[-1500:])
            return None
        return [{'comp': [[c[0], c[2]] for c in r['credits'] if c[1].lower().startswith(('composed', 'music'))], 'unrec': r['unrecognized'], 'ignored': [x[0] if isinstance(x, list) else x for x in r.get('ignored', [])]}
                for r in json.loads(out.stdout)]
    DILES = 'Raúl Ponce Ramírez- Batería y sintetizador\nJerónimo García Elizondo-Guitarra\n\nEsta canción fue improvisada en su totalidad\nI, II, III por el diablo y todos sus amigos'
    B = ['Ann Lee: guitar\nBo Rae: drums\n\nAll music is improvised.', 'Ann Lee - guitar\nBo Rae - drums\nAll music was completely improvised.',
         'Ann Lee: Gitarre\nBo Rae: Schlagzeug\nKomplett improvisiert.', 'Ann Lee: guitare\nBo Rae: batterie\nEntièrement improvisé.',
         'Ann Lee: chitarra\nBo Rae: batteria\nInteramente improvvisato.', 'Ann Lee: guitarra\nBo Rae: batería\nToda la música es improvisada.',
         'Ann Lee: guitar\nBo Rae: drums\nTodas as músicas foram totalmente improvisadas.', 'Ann Lee: guitar\nBo Rae: drums\nTutti i brani sono stati improvvisati.',
         'Ann Lee: guitar\nBo Rae: drums\nAlle nummers zijn volledig geïmproviseerd.', 'Ann Lee: guitar\nBo Rae: drums\nAll musik är helt improviserad.',
         'Ann Lee: guitar\nBo Rae: drums\nAll musikk er fritt improvisert.', 'Ann Lee: guitar\nBo Rae: drums\nWszystkie utwory zostały w całości improwizowane.']
    C = ['Ann Lee: guitar\nBo Rae: drums\nPartly improvised.\nImprovised solos.\nI improvised the intro.', 'Improvisations by Ann Lee and Bo Rae\nCy Dee: piano', 'Ann Lee: guitar\nMusic by Ann Lee\nAll music is improvised.']
    got = run([DILES] + B + C)
    results = []
    if got is None:
        print('Ergebnis: FEHLER [Node]')
        return False
    print('A)', got[0])
    results.append(got[0]['comp'] == [['Raúl Ponce Ramírez', 'improv'], ['Jerónimo García Elizondo', 'improv']] and not got[0]['unrec'] and got[0]['ignored'] == ['improvisations', 'improvisations'])
    nb = len(B) + 1
    print('B)', [g['comp'] for g in got[1:nb]], [g['unrec'] for g in got[1:nb]])
    results.append(all(g['comp'] == [['Ann Lee', 'improv'], ['Bo Rae', 'improv']] and not g['unrec'] for g in got[1:nb]))
    c = got[nb:]
    print('C)', c)
    results.append(c[0]['comp'] == [] and c[0]['unrec'] == ['Partly improvised.', 'Improvised solos.', 'I improvised the intro.'] and c[1]['comp'] == [['Ann Lee', 'improv'], ['Bo Rae', 'improv']]
                   and c[2]['comp'] == [['Ann Lee', '']])
    d = run([DILES, B[1]], off=['S887'])
    print('D)', d)
    results.append(d[0]['comp'] == [] and 'I, II, III por el diablo y todos sus amigos' in d[0]['unrec'] and d[1]['comp'] == [] and 'All music was completely improvised.' in d[1]['unrec'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_parts3322():
    """Credits Importer 3.322.0 (collected items F-PKGWORDS, F-TYPOSWAP2, F-PARTROLE, F-YEARNAMEONLY, F-CATNONEXTLINE; rules S892 – S896) – in Node,
    reading the text (the checks with MusicBrainz: t_sources_bandcamp confront3322).
    A) S893: "Compact Disc (CD): Factory pressed two CD set with full colour on-disc labels, in a double digipack.", "Compact Disc (CD): Double
       digipak", "2CD set in a 6-panel digipak", "Compact Disc (CD): Two CD set.", "Full colour on-disc labels.", "Factory pressed CD.",
       "Doppel-CD im Digipak, werkseitig gepresst.", "Double CD en digipack.", "CD doble en digipak con etiquetas impresas.", "Doppio CD in digipak."
       – about the package. Neighbours: "Two CD set by Ann Lee" (a name: not recognized, as before), "Digipak design by Ann Lee" (design, as before).
    B) S892: "Procuded by Mark Wastell" – Produced By, the typo said; "Prodcued by Ann Lee", "Mastred by Bo Rae" as before; "Lycirs by Cy Dee" (six
       letters, one between) not recognized.
    C) S894: "Booklet photography by Bo Rae" – photography credited "booklet photography"; "Inlay photography by Di Fe", "Booklet notes by Ed Gu"
       (liner notes, "booklet notes"), "Tray card by Cy Dee" (design, "tray card"), "Insert card by Fa Ho"; "Booklet by Gi Ja" stays the booklet
       editor, "Sleeve notes by Ka Le" the liner notes, "Inlay design by Lo Mu" design credited "inlay design" (as before).
    D) S896: "2026 Soundquest Music" – a company asked (labelOnly, the year its date); "2026 Tour", "2026 Remaster" not recognized; "2026 Soundquest
       Music BMI" as before (S885).
    E) S895: "Confront Recordings" (a label of the release) / "core 69" – a candidate ("catnoCand"); "core 69" below another line, "Track 1" below
       the label – not; the release's own number below the label – "catno" as before (S196).
    F) S892 – S896 off: as until 3.321.0 (the package lines, "Procuded", the part roles, "2026 Soundquest Music", "core 69" not recognized)."""
    node = NODE.replace("global.localStorage = { getItem: () => null,", "global.localStorage = { getItem: (k) => (k === 'dci-rules-off' ? process.env.DCI_OFF || null : null),", 1).replace(
        "const r = m.SOURCES.text.parse(c.text, { isRole, isCompanyRole, resolveTracks: trackSet(c.tracks || 14), artistNames: c.artists || [], titleNames: c.titles || [] });",
        "const r = m.SOURCES.text.parse(c.text, { isRole, isCompanyRole, resolveTracks: trackSet(c.tracks || 14), artistNames: c.artists || [], titleNames: c.titles || [], labelNames: c.labels || [], catnos: c.catnos || [] });").replace(
        "return { credits: r.credits.map((x) => [x.who.name, x.role, ...(x.tracks && x.tracks.spec ? [x.tracks.spec] : [])]),",
        "const mr = (role) => { const p = m.parseRoleNotation(role)[0] || { base: role, mods: [] }; const q = m.mapRole(p.base, p.mods); return [(q.types || [])[0] || '', q.credit || '']; };\n"
        "  return { credits: r.credits.map((x) => [x.who.name, x.role, ...mr(x.role), (x.typos || []).map((t) => t.written + '>' + t.read).join(',')]),").replace(
        "companies: r.companies.map((x) => [x.who.name, x.role, ...(x.entity ? [x.entity] : [])]), unrecognized: r.unrecognized, ignored: r.ignored.map((i) => [i.why, i.text]) };",
        "companies: r.companies.map((x) => [x.who.name, x.role, x.yhAsk ? `${x.yhAsk.year}${x.yhAsk.labelOnly ? ' label' : ''}` : '']), unrecognized: r.unrecognized, ignored: r.ignored.map((i) => [i.why, i.text, i.catno || '', i.label || '']) };")

    def run(cases, off=()):
        out = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(cases)],
                             capture_output=True, text=True, env={**os.environ, 'DCI_OFF': json.dumps(list(off))})
        if out.returncode:
            print(out.stderr[-1500:])
            return None
        return json.loads(out.stdout)
    PKG = ['Compact Disc (CD): Factory pressed two CD set with full colour on-disc labels, in a double digipack.', 'Compact Disc (CD): Double digipak',
           '2CD set in a 6-panel digipak', 'Compact Disc (CD): Two CD set.', 'Full colour on-disc labels.', 'Factory pressed CD.',
           'Doppel-CD im Digipak, werkseitig gepresst.', 'Double CD en digipack.', 'CD doble en digipak con etiquetas impresas.', 'Doppio CD in digipak.']
    TYPO = ['Procuded by Mark Wastell', 'Prodcued by Ann Lee', 'Mastred by Bo Rae', 'Lycirs by Cy Dee']
    PART = ['Booklet photography by Bo Rae', 'Inlay photography by Di Fe', 'Booklet notes by Ed Gu', 'Tray card by Cy Dee', 'Insert card by Fa Ho',
            'Booklet by Gi Ja', 'Sleeve notes by Ka Le', 'Inlay design by Lo Mu']
    YEAR = ['2026 Soundquest Music', '2026 Tour', '2026 Remaster', '2026 Soundquest Music BMI']
    CAT = [{'text': 'Confront Recordings\ncore 69', 'labels': ['Confront Recordings']}, {'text': 'Thanks to everyone\ncore 69', 'labels': ['Confront Recordings']},
           {'text': 'Confront Recordings\nTrack 1', 'labels': ['Confront Recordings']}, {'text': 'Confront Recordings\ncore 69', 'labels': ['Confront Recordings'], 'catnos': ['core 69']}]
    cases = [{'text': t} for t in PKG + ['Two CD set by Ann Lee', 'Digipak design by Ann Lee'] + TYPO + PART + YEAR] + CAT
    results = []
    on, off = run(cases), run(cases, off=['S892', 'S893', 'S894', 'S895', 'S896'])
    if on is None or off is None:
        print('Ergebnis: FEHLER [Node]')
        return False
    k = 0
    a = on[k:k + len(PKG) + 2]
    k += len(PKG) + 2
    print('A)', [x['ignored'] for x in a[:len(PKG)]], a[-2:])
    results.append(all(x['ignored'] and x['ignored'][0][0] == 'package' and not x['unrecognized'] and not x['credits'] for x in a[:len(PKG)])
                   and a[-2]['unrecognized'] == ['Two CD set by Ann Lee'] and a[-1]['credits'][0][:4] == ['Ann Lee', 'Digipak design By', 'design', 'digipak design'])
    b = on[k:k + len(TYPO)]
    k += len(TYPO)
    print('B)', [x['credits'] for x in b], [x['unrecognized'] for x in b])
    results.append(b[0]['credits'] == [['Mark Wastell', 'Produced By', 'producer', '', 'Procuded>Produced']] and b[1]['credits'][0][:2] == ['Ann Lee', 'Produced By']
                   and b[2]['credits'][0][:2] == ['Bo Rae', 'Mastered By'] and b[3]['unrecognized'] == ['Lycirs by Cy Dee'])
    c = on[k:k + len(PART)]
    k += len(PART)
    print('C)', [x['credits'] for x in c])
    want = [['Bo Rae', 'photography', 'booklet photography'], ['Di Fe', 'photography', 'inlay photography'], ['Ed Gu', 'liner notes', 'booklet notes'],
            ['Cy Dee', 'design', 'tray card'], ['Fa Ho', 'design', 'insert card'], ['Gi Ja', 'booklet editor', ''], ['Ka Le', 'liner notes', ''],
            ['Lo Mu', 'design', 'inlay design']]
    results.append([[x['credits'][0][0], x['credits'][0][2], x['credits'][0][3]] if x['credits'] else None for x in c] == want)
    d = on[k:k + len(YEAR)]
    k += len(YEAR)
    print('D)', [x['companies'] for x in d], [x['unrecognized'] for x in d])
    results.append(d[0]['companies'] == [['Soundquest Music', 'Published By', '2026 label']] and d[1]['unrecognized'] == ['2026 Tour']
                   and d[2]['unrecognized'] == ['2026 Remaster'] and d[3]['companies'][0] == ['Soundquest Music', 'Published By', '2026'])
    e = on[k:k + len(CAT)]
    print('E)', [x['ignored'] for x in e], [x['unrecognized'] for x in e])
    results.append(['catnoCand', 'core 69', 'core 69', 'Confront Recordings'] in e[0]['ignored'] and not e[0]['unrecognized']
                   and 'core 69' in e[1]['unrecognized'] and not any(i[0] == 'catnoCand' for x in e[1:3] for i in x['ignored'])
                   and any(i[0] == 'catno' and i[1] == 'core 69' for i in e[3]['ignored']))
    f = off
    print('F)', [x['unrecognized'] for x in f[:1]], f[len(PKG) + 2]['unrecognized'], f[len(PKG) + 2 + len(TYPO)]['unrecognized'], f[-len(CAT) - len(YEAR)]['unrecognized'], f[-len(CAT)]['unrecognized'])
    results.append(f[0]['unrecognized'] == [PKG[0]] and f[len(PKG) + 2]['unrecognized'] == ['Procuded by Mark Wastell']
                   and f[len(PKG) + 2 + len(TYPO)]['unrecognized'] == ['Booklet photography by Bo Rae'] and f[-len(CAT) - len(YEAR)]['unrecognized'] == ['2026 Soundquest Music']
                   and f[-len(CAT)]['unrecognized'] == ['core 69'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_parts3323():
    """Credits Importer 3.323.0 (collected item F-FEATTRACKPAGE, rule S899; S872 with T032) – in Node, reading the text (Bandcamp's track pages and the
    cover rules: t_sources_bandcamp feattrack3323, coverformer3323).
    A) The text of one track (a track page): "Feat Mabe Fratti", "Feat. Mabe Fratti", "ft. Mabe Fratti & Ana Pérez", "Featuring Mabe Fratti", "With Mabe
       Fratti" – guests of that track, no credit and no line not recognized (left out as read, "trackGuest"); "Feat. Lu Gómez (voz)" – Lu Gómez with
       "voz" (until 3.322.0 the name "Feat. Lu Gómez"). A text of the release: "Track 2: feat. Ana Pérez" – a guest of track 2.
       Neighbours: "with love to everyone" (a track page) and "Feat Mabe Fratti" in a text of the release without a track – as before.
    B) S872 and T032: "All Music by Ann Lee and Bo Rae except “Song Four” by Cy Dee https://www.discogs.com/artist/3050-Cy-Dee" – Cy Dee on "Song Four",
       his Discogs page his link (until 3.322.0 the names "Cy Dee https" and "artist").
    C) S899 off: "Feat Mabe Fratti" of a track page no guest of the track (since 3.359.0 left out as names alone, S657; "Feat. Lu Gómez (voz)" read by S055)."""
    node = NODE.replace("global.localStorage = { getItem: () => null,", "global.localStorage = { getItem: (k) => (k === 'dci-rules-off' ? process.env.DCI_OFF || null : null),", 1).replace(
        "const r = m.SOURCES.text.parse(c.text, { isRole, isCompanyRole, resolveTracks: trackSet(c.tracks || 14), artistNames: c.artists || [], titleNames: c.titles || [] });",
        "const r = m.SOURCES.text.parse(c.text, { isRole, isCompanyRole, resolveTracks: trackSet(c.tracks || 14), artistNames: c.artists || [], titleNames: c.titles || [], oneTrack: !!c.one, "
        "trackCount: c.count || 0, resolveTitles: c.titles ? ((ts) => { const ix = new Set(); const un = []; ts.forEach((t) => { const k = c.titles.findIndex((x) => x.toLowerCase() === t.toLowerCase()); if (k >= 0) ix.add(k); else un.push(t); }); return { indexes: ix, unresolved: un }; }) : null });").replace(
        "return { credits: r.credits.map((x) => [x.who.name, x.role, ...(x.tracks && x.tracks.spec ? [x.tracks.spec] : [])]),",
        "return { guests: (r.trackGuests || []).map((g) => [g.name, g.tracks && g.tracks.indexes ? [...g.tracks.indexes].join(',') : '']),\n"
        "    credits: r.credits.map((x) => [x.who.name, x.role, x.tracks && x.tracks.indexes ? [...x.tracks.indexes].join(',') : '', (x.who.links || []).join(' ')]),")

    def run(cases, off=()):
        out = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(cases)],
                             capture_output=True, text=True, env={**os.environ, 'DCI_OFF': json.dumps(list(off))})
        if out.returncode:
            print(out.stderr[-1500:])
            return None
        return json.loads(out.stdout)
    FEAT = ['Feat Mabe Fratti', 'Feat. Mabe Fratti', 'ft. Mabe Fratti & Ana Pérez', 'Featuring Mabe Fratti', 'With Mabe Fratti']
    cases = ([{'text': t, 'one': True} for t in FEAT] + [{'text': 'Feat. Lu Gómez (voz)', 'one': True}, {'text': 'Track 2: feat. Ana Pérez', 'tracks': 4},
             {'text': 'with love to everyone', 'one': True}, {'text': 'Feat Mabe Fratti'},
             {'text': 'All Music by Ann Lee and Bo Rae except “Song Four” by Cy Dee https://www.discogs.com/artist/3050-Cy-Dee', 'titles': ['Song One', 'Song Two', 'Song Three', 'Song Four'], 'count': 4}])
    results = []
    on, off = run(cases), run(cases, off=['S899'])
    if on is None or off is None:
        print('Ergebnis: FEHLER [Node]')
        return False
    a = on[:len(FEAT)]
    print('A)', [(x['guests'], x['credits'], x['unrecognized'], [i[0] for i in x['ignored']]) for x in a])
    results.append([x['guests'] for x in a] == [[['Mabe Fratti', '']], [['Mabe Fratti', '']], [['Mabe Fratti', ''], ['Ana Pérez', '']], [['Mabe Fratti', '']], [['Mabe Fratti', '']]]
                   and all(not x['credits'] and not x['unrecognized'] and [i[0] for i in x['ignored']] == ['trackGuest'] for x in a))
    lu, t2, love, alb, ex = on[len(FEAT):]
    print('A2)', lu['credits'], lu['unrecognized'], '|', t2['guests'], t2['unrecognized'], '|', love, '|', alb)
    results.append(lu['credits'] == [['Lu Gómez', 'voz', '', '']] and not lu['unrecognized'] and t2['guests'] == [['Ana Pérez', '1']] and not t2['unrecognized'])
    lu0, t20, love0, alb0, ex0 = off[len(FEAT):]
    results.append(love == love0 and alb == alb0 and not love['guests'] and not alb['guests'])
    print('B)', ex['credits'], ex['unrecognized'])
    results.append(ex['credits'] == [['Ann Lee', 'Music By', '0,1,2', ''], ['Bo Rae', 'Music By', '0,1,2', ''], ['Cy Dee', 'Music By', '3', 'https://www.discogs.com/artist/3050']]
                   and not ex['unrecognized'])
    print('C)', off[0]['unrecognized'], off[0]['guests'], lu0['credits'], t20['unrecognized'])
    results.append(not off[0]['credits'] and [i[0] for i in off[0]['ignored']] == ['withOnly'] and not off[0]['guests'] and lu0['credits'] == [['Lu Gómez', 'voz', '', '']] and not t20['guests'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_artlines3326():
    """Credits Importer 3.326.0 (collected items F-MISSINGFIRST, F-ARTDIMS; rules S914, S916; S050) – in Node, reading the text (Barry Guy "Five Fizzles for
    Samuel Beckett", NoBusiness, Bandcamp).
    A) "ixed and mastered by Arūnas Zujus at MAMAstudios" – the first letter missing: mixed and mastered by Arūnas Zujus, at MAMAstudios (until 3.325.0 not
       recognized); "ixed by Jane Roe" – mixed.
    B) "Painting by Albert Irvin, BRADY 1986, acrylic on canvas, 60 x 72 in / 152.4 x 182.9 cm" – Albert Irvin only (until 3.325.0 also "60 x 72 in");
       "Painting by Jane Roe, Oil on Canvas, 30 x 40 ft", "… 60 × 72 cm" – Jane Roe only.
    C) Neighbours as before: "Mxed and mastered by …" (another letter missing in four) not recognized; "astered by Jane Roe" (S050 as before) mastered;
       "Painting by Jane Roe and Studio 54" – both names.
    D) S914, S916 off: as until 3.325.0."""
    cases = [{'text': 'ixed and mastered by Arūnas Zujus at MAMAstudios'}, {'text': 'ixed by Jane Roe'},
             {'text': 'Painting by Albert Irvin, BRADY 1986, acrylic on canvas, 60 x 72 in / 152.4 x 182.9 cm'}, {'text': 'Painting by Jane Roe, Oil on Canvas, 30 x 40 ft'},
             {'text': 'Painting by Jane Roe, 60 × 72 cm'},
             {'text': 'Mxed and mastered by Arūnas Zujus at MAMAstudios'}, {'text': 'astered by Jane Roe'}, {'text': 'Painting by Jane Roe and Studio 54'}]
    node = NODE.replace("global.localStorage = { getItem: () => null,", "global.localStorage = { getItem: (k) => (k === 'dci-rules-off' ? process.env.DCI_OFF || null : null),", 1)

    def run(off=()):
        out = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(cases)],
                             capture_output=True, text=True, env={**os.environ, 'DCI_OFF': json.dumps(list(off))})
        if out.returncode:
            print(out.stderr[-1500:])
            return None
        return json.loads(out.stdout)
    on, off = run(), run(['S914', 'S916'])
    results = []
    if not on or not off:
        print('Ergebnis: FEHLER (Node)')
        return False
    for c, r in zip(cases, on):
        print('  ', c['text'], '→', r['credits'], r['companies'], r['unrecognized'])
    names = lambda r: [x[0] for x in r['credits']]  # noqa: E731
    results.append(on[0]['credits'] == [['Arūnas Zujus', 'Mixed By'], ['Arūnas Zujus', 'Mastered By']] and on[0]['companies'] == [['MAMAstudios', 'Mixed At'], ['MAMAstudios', 'Mastered At']]
                   and not on[0]['unrecognized'] and on[1]['credits'] == [['Jane Roe', 'Mixed By']])
    results.append(names(on[2]) == ['Albert Irvin'] and names(on[3]) == ['Jane Roe'] and names(on[4]) == ['Jane Roe'])
    results.append(on[5]['unrecognized'] == ['Mxed and mastered by Arūnas Zujus at MAMAstudios'] and on[6]['credits'] == [['Jane Roe', 'Mastered By']]
                   and names(on[7]) == ['Jane Roe', 'Studio 54'])
    print('D) aus:', off[0]['unrecognized'], names(off[2]), names(off[4]))
    results.append(off[0]['unrecognized'] == ['ixed and mastered by Arūnas Zujus at MAMAstudios'] and names(off[2]) == ['Albert Irvin', '60 x 72 in'] and names(off[4]) == ['Jane Roe', '60 × 72 cm'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def node3327(cases, off=()):
    """The cases through the text adapter in Node, with these rules switched off."""
    node = NODE.replace("global.localStorage = { getItem: () => null,", "global.localStorage = { getItem: (k) => (k === 'dci-rules-off' ? process.env.DCI_OFF || null : null),", 1)
    out = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(cases)],
                         capture_output=True, text=True, env={**os.environ, 'DCI_OFF': json.dumps(list(off))})
    if out.returncode:
        print(out.stderr[-1500:])
        return None
    return json.loads(out.stdout)


def case_thanksintro3327():
    """Credits Importer 3.327.0 (collected item F-THANKSINTRO; rule S919; T030) – in Node, reading the text: a sentence that thanks the names below it,
    with a colon at its end.
    A) "For their patience and good company we want to thank:" and the line of names below it – both left out as thanks, up to the empty line (until 3.326.0
       both not recognized); the line after the empty line is read ("Mixed by Sam Pike").
    B) In the languages of the word lists: "Wir danken:", "Queremos agradecer a:", "Nous tenons à remercier :", "Vorremmo ringraziare:", "Vi vill tacka:",
       "Dziękujemy:", "Wij willen graag bedanken:" – each with its names left out as thanks.
    C) Neighbours as before: "Thanks:" and "Special thanks to:" with names below – the names not left out as thanks (they may be the players).
    D) S919 off: as until 3.326.0."""
    intro = 'For their patience and good company we want to thank:\nAnn Lee, Bo Ek, and the whole studio crew; our families.\n\nMixed by Sam Pike'
    langs = ['Wir danken:\nAnn Lee und Bo Ek', 'Queremos agradecer a:\nAnn Lee y Bo Ek', 'Nous tenons à remercier :\nAnn Lee et Bo Ek',
             'Vorremmo ringraziare:\nAnn Lee e Bo Ek', 'Vi vill tacka:\nAnn Lee och Bo Ek', 'Dziękujemy:\nAnn Lee i Bo Ek', 'Wij willen graag bedanken:\nAnn Lee en Bo Ek']
    nb = ['Thanks:\nAnn Lee\nBo Ek', 'Special thanks to:\nAnn Lee, Bo Ek']
    cases = [{'text': t} for t in [intro, *langs, *nb]]
    on, off = node3327(cases), node3327(cases[:1], off=['S919'])
    results = []
    if not on or not off:
        print('Ergebnis: FEHLER (Node)')
        return False
    for c, r in zip(cases, on):
        print('  ', c['text'].replace('\n', ' / '), '→', r['credits'], r['unrecognized'], r['ignored'])
    thanks = lambda r: [t for w, t in r['ignored'] if w == 'thanks']  # noqa: E731
    results.append(thanks(on[0]) == intro.split('\n')[:2] and on[0]['credits'] == [['Sam Pike', 'Mixed By']] and not on[0]['unrecognized'])
    results.append(all(thanks(r) == t.split('\n') and not r['unrecognized'] for r, t in zip(on[1:8], langs)))
    results.append(all(not any(x in thanks(r) for x in ('Ann Lee', 'Bo Ek', 'Ann Lee, Bo Ek')) for r in on[8:10]))
    print('D) aus:', off[0]['unrecognized'], thanks(off[0]))
    results.append(intro.split('\n')[0] in off[0]['unrecognized'] and not thanks(off[0]))
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_forcompany3327():
    """Credits Importer 3.327.0 (collected item F-FORCOMPANY; rule S920; S735, S188) – in Node, reading the text: the company a person worked for.
    A) "Art direction and design by Jordan Butcher for Studio Workhorse" – Jordan Butcher art direction and design; Studio Workhorse the studio of the art
       (a label) with the same roles, marked as the person's company (until 3.326.0 one name "Jordan Butcher for Studio Workhorse").
    B) "Mastered by Ann Lee for ECM" – Ann Lee, ECM mastered for (a label; mastered at until 3.358.0); "Gemischt von Sam Pike für Tonstudio Nord" – Sam Pike, Tonstudio Nord mixed at.
    C) Neighbours as before: "Photography by Kim Day for the vinyl edition", "Lyrics by Ann Lee for Maria".
    D) S920 off: as until 3.326.0."""
    texts = ['Art direction and design by Jordan Butcher for Studio Workhorse', 'Mastered by Ann Lee for ECM', 'Gemischt von Sam Pike für Tonstudio Nord',
             'Photography by Kim Day for the vinyl edition', 'Lyrics by Ann Lee for Maria']
    cases = [{'text': t} for t in texts]
    on, off = node3327(cases), node3327(cases, off=['S920'])
    results = []
    if not on or not off:
        print('Ergebnis: FEHLER (Node)')
        return False
    for t, r in zip(texts, on):
        print('  ', t, '→', r['credits'], r['companies'], r['unrecognized'])
    results.append(on[0]['credits'] == [['Jordan Butcher', 'Art direction'], ['Jordan Butcher', 'Design By']]
                   and on[0]['companies'] == [['Studio Workhorse', 'Art Direction By', 'label'], ['Studio Workhorse', 'Designed By', 'label']])
    results.append(on[1]['credits'] == [['Ann Lee', 'Mastered By']] and on[1]['companies'] == [['ECM', 'Mastered For', 'label']]
                   and on[2]['credits'] == [['Sam Pike', 'Mixed By']] and on[2]['companies'] == [['Tonstudio Nord', 'Mixed At']])
    print('C)', on[3], on[4])
    results.append(on[3] == off[3] and on[4] == off[4] and [x[0] for x in on[4]['credits']] == ['Ann Lee for Maria'])
    print('D) aus:', off[0]['credits'], off[1]['credits'])
    results.append([x[0] for x in off[0]['credits']] == ['Jordan Butcher for Studio Workhorse'] * 2 and not off[0]['companies'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


DATES3328 = r"""
global.localStorage = { getItem: (k) => (k === 'dci-rules-off' ? process.env.DCI_OFF || null : k === 'dci-join-dates-n' ? process.env.DCI_JOIN || null : null),
  setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const ym = (d) => (d ? [d.year, d.month].join('-') : '');
console.log(JSON.stringify(JSON.parse(process.argv[2]).map((t) => m.findDates(t).map((x) => [x.text, x.multi ? x.multi.map((y) => ym(y.begin)) : [ym(x.value.begin), ym(x.value.end)]]))));
"""


def dates3328(texts, off=(), join=0):
    """The dates found in each text (Node): [text found, the months of a list – or begin and end]."""
    out = subprocess.run(['node', '-e', DATES3328, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(texts)], capture_output=True, text=True,
                         env={**os.environ, 'DCI_OFF': json.dumps(list(off)), 'DCI_JOIN': json.dumps(join)})
    if out.returncode:
        print(out.stderr[-1500:])
        return None
    return json.loads(out.stdout)


def case_monthlist3328():
    """Credits Importer 3.328.0 (collected item F-MONTHSPAN; rule D055; D045, D007) – in Node, the date finder: months listed before a year.
    A) "Recorded … during July and August of 2017" – July and August 2017 (until 3.327.0 the year alone); "June, July and August 2017" – June, July
       and August (until 3.327.0 June dropped); "julio y agosto de 2017", "luglio e agosto 2017", "juli en augustus 2017", "juli och augusti 2017" – both
       months (until 3.327.0 "e", "en", "och" no "and": August alone).
    B) D045 decides as before: its number 2 – "June, July and August 2017" one period June – August, two months still single.
    C) Neighbours as before: "July–August 2017", "from July to August 2017", "between July and August 2017" one period; "July 2017 and August 2018" two
       dates; "September 30 and October 1, 2023" two days.
    D) D055 off: as until 3.327.0."""
    texts = ['Recorded at Studio G Brooklyn during July and August of 2017', 'June, July and August 2017', 'julio y agosto de 2017', 'luglio e agosto 2017',
             'juli en augustus 2017', 'juli och augusti 2017', 'July–August 2017', 'from July to August 2017', 'between July and August 2017',
             'July 2017 and August 2018', 'September 30 and October 1, 2023']
    on, two, off = dates3328(texts), dates3328(texts[:2], join=2), dates3328(texts[:4], off=['D055'])
    results = []
    if not on or not two or not off:
        print('Ergebnis: FEHLER (Node)')
        return False
    for t, r in zip(texts, on):
        print('  ', t, '→', r)
    results.append(on[0] == [['July and August of 2017', ['2017-7', '2017-8']]] and on[1] == [['June, July and August 2017', ['2017-6', '2017-7', '2017-8']]]
                   and all(r[0][1] == ['2017-7', '2017-8'] for r in on[2:6]))
    print('B)', two)
    results.append(two[0][0][1] == ['2017-7', '2017-8'] and two[1][0][1] == ['2017-6', '2017-8'])
    results.append(all(r == [[r[0][0], ['2017-7', '2017-8']]] for r in on[6:9]) and [x[1] for x in on[9]] == [['2017-7', '2017-7'], ['2018-8', '2018-8']]
                   and len(on[10]) == 1)
    print('D) aus:', off)
    results.append(off[0][0][0] == '2017' and off[1][0][0] == 'July and August 2017' and off[3][0][0] == 'agosto 2017')
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_catnoorigin3328():
    """Credits Importer 3.328.0 (collected items F-CATNOSHORT, F-NAMESLASHAREA; rules S923, S924; S895, S790) – in Node, reading the text.
    A) "NBEP 2", "ABC-12" – a line that may be a catalogue number: left out, to be asked (until 3.327.0 not recognized).
    B) Neighbours as before: "CD 2", "VOL 3", "PART 2", "core 69" (no label above it) not recognized; "SIDE 1" a heading.
    C) "Written and produced by Dask / UK, Tyldesley, Greater Manchester." – where Dask comes from, left out as before, with Dask and the town Tyldesley.
    D) S923, S924 off: as until 3.327.0."""
    cases = [{'text': 'NBEP 2\nMixed by Sam Pike'}, {'text': 'ABC-12'}, {'text': 'CD 2\nVOL 3\nPART 2\ncore 69\nSIDE 1'},
             {'text': 'Written and produced by Dask / UK, Tyldesley, Greater Manchester.'}]
    node = NODE.replace("ignored: r.ignored.map((i) => [i.why, i.text])", "ignored: r.ignored.map((i) => [i.why, i.text, i.originOf || '', i.area || ''])", 1)
    node = node.replace("global.localStorage = { getItem: () => null,", "global.localStorage = { getItem: (k) => (k === 'dci-rules-off' ? process.env.DCI_OFF || null : null),", 1)

    def run(off=()):
        out = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(cases)], capture_output=True, text=True,
                             env={**os.environ, 'DCI_OFF': json.dumps(list(off))})
        if out.returncode:
            print(out.stderr[-1500:])
            return None
        return json.loads(out.stdout)
    on, off = run(), run(['S923', 'S924'])
    results = []
    if not on or not off:
        print('Ergebnis: FEHLER (Node)')
        return False
    for c, r in zip(cases, on):
        print('  ', c['text'].replace('\n', ' / '), '→', r['credits'], r['unrecognized'], r['ignored'])
    results.append(['catnoMaybe', 'NBEP 2', '', ''] in on[0]['ignored'] and not on[0]['unrecognized'] and on[0]['credits'] == [['Sam Pike', 'Mixed By']]
                   and ['catnoMaybe', 'ABC-12', '', ''] in on[1]['ignored'])
    results.append(on[2]['unrecognized'] == ['CD 2', 'VOL 3', 'PART 2', 'core 69'] and not any(x[0] == 'catnoMaybe' for x in on[2]['ignored']))
    results.append(['origin', '/ UK, Tyldesley, Greater Manchester', 'Dask', 'Tyldesley'] in on[3]['ignored'])
    print('D) aus:', off[0]['unrecognized'], off[3]['ignored'])
    results.append(off[0]['unrecognized'] == ['NBEP 2'] and ['origin', '/ UK, Tyldesley, Greater Manchester', '', ''] in off[3]['ignored'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


WP3329 = r"""
global.localStorage = { getItem: (k) => (k === 'dci-rules-off' ? process.env.DCI_OFF || null : null), setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const isRole = (phrase) => { const p = m.parseRoleNotation(phrase)[0]; if (!p || !p.base || /\d/.test(p.base)) return false;
  const r = m.mapRole(p.base, p.mods); return !!(r.rule && r.rule !== 'R096' && !r.fallback) || !!r.translated; };
const isCompanyRole = (role) => /copyright|phonographic|published|rights society|distributed|recorded at|mixed at|mastered at/i.test(role) && !!m.mapCompanyRole(role).rule;
const out = JSON.parse(process.argv[2]).map((t) => { const r = m.SOURCES.text.parse(t, { isRole, isCompanyRole, resolveTracks: () => null, artistNames: [], titleNames: [] });
  return { credits: r.credits.map((x) => x.who.name), pubs: r.companies.filter((x) => x.role === 'Published By').map((x) => [x.who.name, x.pubOf || '']),
    socs: r.companies.filter((x) => x.role === 'Rights Society').map((x) => x.who.name), ign: r.ignored.map((x) => [x.why, x.parts || '']) }; });
console.log(JSON.stringify(out));
"""


def case_writerbracket3329():
    """Credits Importer 3.329.0 (collected item F-WRITERPUB; rule S925; S045, S161) – in Node, reading the text: a writer's bracket with a rights society.
    A) "All compositions by Daniel Carter, Sabir Mateen (Ribas, BMI), William Parker (Centering Music BMI) and Lou Grassi (Elgee, BMI)" – Ribas the
       publisher of Sabir Mateen, Centering Music of William Parker, Elgee of Lou Grassi; BMI the society (until 3.328.0 the publishers went without a word).
    B) The other ways and languages: "(Ek Music-GEMA)", "(Day Tunes / SOCAN)", "Música: Ana Ruiz (Editorial Sur, SGAE)", "Musik: Jan Berg (Berg Verlag,
       GEMA)", "Paroles : Léa Roux (Éditions Roux, SACEM)"; "All compositions by Barry Guy (PRS, MCPS)" – both societies (until 3.328.0 none).
    C) What is not read of such a bracket among the lines left out: "(Lee Songs/Admin by Sony, ASCAP)" – Lee Songs, "Admin by Sony" left out.
    D) Neighbours as before: "Composed by Tom Ray (BMI)" the society; "Composed by Tom Ray (USA)" no publisher.
    E) S925 off: as until 3.328.0."""
    texts = ['All compositions by Daniel Carter, Sabir Mateen (Ribas, BMI), William Parker (Centering Music BMI) and Lou Grassi (Elgee, BMI)',
             'Composed by Bo Ek (Ek Music-GEMA)', 'Written by Kim Day (Day Tunes / SOCAN)', 'Música: Ana Ruiz (Editorial Sur, SGAE)', 'Musik: Jan Berg (Berg Verlag, GEMA)',
             'Paroles : Léa Roux (Éditions Roux, SACEM)', 'All compositions by Barry Guy (PRS, MCPS)', 'Music by Ann Lee (Lee Songs/Admin by Sony, ASCAP)',
             'Composed by Tom Ray (BMI)', 'Composed by Tom Ray (USA)']

    def run(off=()):
        r = subprocess.run(['node', '-e', WP3329, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(texts)], capture_output=True, text=True,
                           env={**os.environ, 'DCI_OFF': json.dumps(list(off))})
        if r.returncode:
            print(r.stderr[-1500:])
            return None
        return json.loads(r.stdout)
    on, off = run(), run(['S925'])
    results = []
    if not on or not off:
        print('Ergebnis: FEHLER (Node)')
        return False
    for t, r in zip(texts, on):
        print('  ', t, '→', r)
    results.append(on[0]['pubs'] == [['Ribas', 'Sabir Mateen'], ['Centering Music', 'William Parker'], ['Elgee', 'Lou Grassi']] and set(on[0]['socs']) == {'BMI'}
                   and on[0]['credits'] == ['Daniel Carter', 'Sabir Mateen', 'William Parker', 'Lou Grassi'])
    results.append(on[1]['pubs'] == [['Ek Music', 'Bo Ek']] and on[2]['pubs'] == [['Day Tunes', 'Kim Day']] and on[3]['pubs'] == [['Editorial Sur', 'Ana Ruiz']]
                   and on[4]['pubs'] == [['Berg Verlag', 'Jan Berg']] and on[5]['pubs'] == [['Éditions Roux', 'Léa Roux']] and on[6]['socs'] == ['PRS', 'MCPS'] and not on[6]['pubs'])
    results.append(on[7]['pubs'] == [['Lee Songs', 'Ann Lee']] and ['writerBracket', 'Admin by Sony'] in on[7]['ign'])
    results.append(on[8]['socs'] == ['BMI'] and not on[8]['pubs'] and not on[9]['pubs'] and on[9]['credits'] == ['Tom Ray'])
    print('E) aus:', off[0], off[3], off[6])
    results.append(not off[0]['pubs'] and not off[3]['pubs'] and not off[6]['socs'])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_pressedlang3338():
    """Credits Importer 3.338.0 (collected item F-PRESSEDLANG, decided 2026-12-16; rule S949; T028, T039, S633) – in Node, reading the text (own test
    data, invented companies): the roles of the making of a release in every language of the word lists.
    A) Pressed: "Prensado por Disco Sur", "Pressé par Pressage Lumière", "Stampato da Stamperia Alta", "Gepresst von Nordpress", "Gepreßt bei Nordpress",
       "Geperst door Persbedrijf Oost", "Pressad av Skivpress Nord", "Presset av Platepress", "Tłoczone przez Tłocznia Wisła" – each "Pressed By" (until
       3.337.0 not recognized, Swedish only as a slip of spelling).
    B) Manufactured, printed, distributed: "Fabricado por Fábrica Sur", "Hergestellt bei Werk Nord", "Fabriqué par Usine Claire", "Impreso por Gráficas
       Llano", "Gedruckt von Druckhaus Lindner", "Imprimé par Imprimerie Claire", "Vertrieben von Klangvertrieb" – Manufactured By, Printed By, Distributed By.
    C) As a word before a colon or a dash: "Pressung: Nordpress", "Pressage : Pressage Lumière", "Druck: Druckhaus Lindner", "Pressing – Nordpress".
    D) The countries: "Hecho en México", "Gedruckt in Deutschland", "Prensado en España" – Made In, Printed In, Pressed In.
    E) "Glass mastered by Glaswerk Nord": the company's glass mastering (until 3.337.0 a person "Mastered By [Glass]").
    F) Two sentences in one line: "Prensado por Disco Sur. Impreso por Gráficas Llano." – both.
    G) Neighbours as before: "Druck und Gestaltung von Ann Lee" (prose: nothing of a company), "Grabado por Ana Ruiz" (a person, Recorded By), "Printed in
       Germany", "Pressed by Nordpress".
    H) S949 off: "Prensado por Disco Sur" and "Pressung: Nordpress" not recognized, as until 3.337.0."""
    import json
    import os
    import subprocess
    node = r"""
global.localStorage = { getItem: (k) => (k === 'dci-rules-off' ? process.env.DCI_OFF || null : null), setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const map = JSON.parse(require('fs').readFileSync(process.argv[1].replace(/\.user\.js$/, '-mapping.json'), 'utf8'));
const re = new RegExp(map.TEXT_COMPANY_RE.$re, map.TEXT_COMPANY_RE.$flags);
const norm = (s) => String(s || '').toLowerCase().replace(/\s+/g, ' ').trim();
const isRole = (phrase) => { const p = m.parseRoleNotation(phrase)[0]; if (!p || !p.base || /\d/.test(p.base)) return false;
  const r = m.mapRole(p.base, p.mods); return !!(r.rule && r.rule !== 'R096' && !r.fallback) || !!r.translated; };
const isCompanyRole = (role) => re.test(norm(role)) && !!m.mapCompanyRole(role).rule;
console.log(JSON.stringify(JSON.parse(process.argv[2]).map((t) => { const r = m.SOURCES.text.parse(t, { isRole, isCompanyRole, resolveTracks: () => null, artistNames: [], titleNames: [] });
  return { c: r.credits.map((x) => [x.who.name, x.role]), co: r.companies.map((x) => [x.who.name, x.role]), un: r.unrecognized }; })));
"""

    def go(texts, off=()):
        out = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(texts)], capture_output=True, text=True,
                             env={**os.environ, 'DCI_OFF': json.dumps(list(off))})
        if out.returncode:
            print(out.stderr[-1500:])
            return None
        return json.loads(out.stdout)
    A = [('Prensado por Disco Sur', 'Disco Sur'), ('Pressé par Pressage Lumière', 'Pressage Lumière'), ('Stampato da Stamperia Alta', 'Stamperia Alta'),
         ('Gepresst von Nordpress', 'Nordpress'), ('Gepreßt bei Nordpress', 'Nordpress'), ('Geperst door Persbedrijf Oost', 'Persbedrijf Oost'),
         ('Pressad av Skivpress Nord', 'Skivpress Nord'), ('Presset av Platepress', 'Platepress'), ('Tłoczone przez Tłocznia Wisła', 'Tłocznia Wisła')]
    B = [('Fabricado por Fábrica Sur', 'Fábrica Sur', 'Manufactured By'), ('Hergestellt bei Werk Nord', 'Werk Nord', 'Manufactured By'),
         ('Fabriqué par Usine Claire', 'Usine Claire', 'Manufactured By'), ('Impreso por Gráficas Llano', 'Gráficas Llano', 'Printed By'),
         ('Gedruckt von Druckhaus Lindner', 'Druckhaus Lindner', 'Printed By'), ('Imprimé par Imprimerie Claire', 'Imprimerie Claire', 'Printed By'),
         ('Vertrieben von Klangvertrieb', 'Klangvertrieb', 'Distributed By')]
    C = [('Pressung: Nordpress', 'Nordpress', 'Pressed By'), ('Pressage : Pressage Lumière', 'Pressage Lumière', 'Pressed By'),
         ('Druck: Druckhaus Lindner', 'Druckhaus Lindner', 'Printed By'), ('Pressing – Nordpress', 'Nordpress', 'Pressed By')]
    D = [('Hecho en México', 'México', 'Made In'), ('Gedruckt in Deutschland', 'Deutschland', 'Printed In'), ('Prensado en España', 'España', 'Pressed In')]
    texts = [x[0] for x in A + B + C + D] + ['Glass mastered by Glaswerk Nord', 'Prensado por Disco Sur. Impreso por Gráficas Llano.',
                                            'Druck und Gestaltung von Ann Lee', 'Grabado por Ana Ruiz', 'Printed in Germany', 'Pressed by Nordpress']
    on = go(texts)
    off = go(['Prensado por Disco Sur', 'Pressung: Nordpress'], ['S949'])
    results = []
    if on is None or off is None:
        print('Ergebnis: FEHLER (Node)')
        return False
    for t, r in zip(texts, on):
        print('  ', t, '→', r)
    k = 0
    results.append(all(on[k + i]['co'] == [[n, 'Pressed By']] and not on[k + i]['c'] for i, (_, n) in enumerate(A)))
    k += len(A)
    results.append(all(on[k + i]['co'] == [[n, r]] and not on[k + i]['c'] for i, (_, n, r) in enumerate(B)))
    k += len(B)
    results.append(all(on[k + i]['co'] == [[n, r]] for i, (_, n, r) in enumerate(C)))
    k += len(C)
    results.append(all(on[k + i]['co'] == [[n, r]] for i, (_, n, r) in enumerate(D)))
    k += len(D)
    results.append(on[k]['co'] == [['Glaswerk Nord', 'Glass Mastered By']] and not on[k]['c'])
    results.append(on[k + 1]['co'] == [['Disco Sur', 'Pressed By'], ['Gráficas Llano', 'Printed By']])
    results.append(not on[k + 2]['co'] and on[k + 3]['c'] == [['Ana Ruiz', 'Recorded By']] and on[k + 4]['co'] == [['Germany', 'Printed In']]
                   and on[k + 5]['co'] == [['Nordpress', 'Pressed By']])
    print('H) aus:', off)
    results.append(all(not r['co'] and r['un'] for r in off))
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_pluralask3339():
    """Credits Importer 3.339.0 (collected items F-PLURALES, F-PLURALASK, decided 2026-12-16; rules S955, S956) – in Node, the roles of the credits:
    A) The plurals of the words of the questions are read as their word and marked plural – "Guitars" (Guitar, credited as written), "Basses",
       "Bass Guitars", "Bouzoukis", "Acoustic Basses", "Harps", and of the relationship questions "Altos" (R102), "Tenors" (R121), "Sopranos" (R123),
       "Bugles" (R124), "EVIs" (R135) – until 3.338.0 each an instrument of its own word (no question).
    B) In other languages, as a translation: "Gitarren", "guitarras", "guitares", "chitarre", "gitaren", "gitary", "Harfen", "arpas", "bajos", "bassi".
    C) "Boxes" alone has the candidate "box" (S955: "-es" after x).
    D) Neighbours: "Guitar", "Horns", "Keyboards", "Voices" are not marked plural.
    E) S955, S956 off: "Guitars" not plural (its own word first), "Basses" without "bass" among its candidates."""
    import json
    import os
    import subprocess
    node = r"""
global.localStorage = { getItem: (k) => (k === 'dci-rules-off' ? process.env.DCI_OFF || null : null), setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
console.log(JSON.stringify(JSON.parse(process.argv[2]).map((w) => { const r = m.mapRole(w, []);
  return [w, !!r.plural, r.pluralOf || '', r.rule || '', r.translatedBase || '', (r.primaryCands || []).slice(0, 4)]; })));
"""

    def go(words, off=()):
        out = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(words)], capture_output=True, text=True,
                             env={**os.environ, 'DCI_OFF': json.dumps(list(off))})
        if out.returncode:
            print(out.stderr[-1500:])
            return None
        return json.loads(out.stdout)
    A = [('Guitars', 'Guitar', ''), ('Basses', 'Bass', ''), ('Bass Guitars', 'Bass Guitar', ''), ('Bouzoukis', 'Bouzouki', ''), ('Acoustic Basses', 'Acoustic Bass', ''),
         ('Harps', 'Harp', 'R136'), ('Altos', 'Alto', 'R102'), ('Tenors', 'Tenor', 'R121'), ('Sopranos', 'Soprano', 'R123'), ('Bugles', 'Bugle', 'R124'), ('EVIs', 'EVI', 'R135')]
    B = [('Gitarren', 'Guitar'), ('guitarras', 'Guitar'), ('guitares', 'Guitar'), ('chitarre', 'Guitar'), ('gitaren', 'Guitar'), ('gitary', 'Guitar'), ('Harfen', 'Harp'),
         ('arpas', 'Harp'), ('bajos', 'Bass'), ('bassi', 'Bass')]
    words = [x[0] for x in A] + [x[0] for x in B] + ['Boxes', 'Guitar', 'Horns', 'Keyboards', 'Voices']
    on = go(words)
    off = go(['Guitars', 'Basses'], ['S955', 'S956'])
    if on is None or off is None:
        print('Ergebnis: FEHLER (Node)')
        return False
    for r in on:
        print('  ', r)
    results = []
    results.append(all(r[1] and r[2] == of and (not rule or r[3] == rule) and r[4] in ('', of) for r, (_, of, rule) in zip(on, A)))
    k = len(A)
    results.append(all(r[1] and r[2] == of and r[4] == of for r, (_, of) in zip(on[k:], B)))
    k += len(B)
    results.append('box' in on[k][5])
    results.append(not any(r[1] for r in on[k + 1:]))
    print('E) aus:', off)
    results.append(not off[0][1] and off[0][5][:1] == ['guitars'] and 'bass' not in off[1][5])
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_answerback3341():
    """Credits Importer 3.341.0 (collected item F-ANSWERBACK, decided 2026-12-16; rule S961; S758, S759, S760) – a pasted text (own test data, as in
    3.294.0): "Eric Revis bass, Nasheet Waits drums", two persons written small, "© & ℗ Cold Dew & WV Sorcerer Productions". Each answer there and
    back:
    A) "An instrument of Eric Revis": the row goes to Eric Revis, whose entry says "“Nasheet Waits drums” read as an instrument of Eric Revis" with
       "↶ A person"; clicked: Nasheet Waits an entry again, with the question (until 3.340.0 ↶ only in the message).
    B) "A person": the question goes, "“Nasheet Waits drums”: a person · ↶ Ask again"; clicked: the question again.
    C) ✕ at Steve Lacy (written small, not a person): the entry on Skip, its line among those not recognized; the entry taken again: the line no
       longer there, the question again.
    D) ✕ of the two holders: one holder "Cold Dew & WV Sorcerer Productions" with "↶ Two holders"; clicked: Cold Dew and WV Sorcerer Productions
       again, each with the question.
    E) S961 off: after "An instrument of …" no ↶ at the entry."""
    import copy
    main0 = H.MAIN
    view0 = H.ENTRIES_VIEW
    attrs0 = copy.deepcopy(H.ATTRS)
    linked0 = copy.deepcopy(H.LINKED.get('link_attribute_type'))
    for i, n in enumerate(['violin', 'soprano saxophone', 'percussion', 'membranophone', 'singing bowl', 'French horn', 'trumpet']):
        H.attr(9350 + i, n, 14, 14)
    H.LINKED['link_attribute_type'] = {str(k): v for k, v in H.ATTRS.items()}
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    DASH = 'Eric Revis bass, Nasheet Waits drums\n\njean luc de ponty violin and steve lacy soprano saxophone\n\n© & ℗ Cold Dew & WV Sorcerer Productions\n'
    BOXES = """Object.fromEntries([...document.querySelectorAll('#dci-overlay section.dci-group')].map(s => [s.querySelector('.dci-gname strong').textContent.trim(),
      [...s.querySelectorAll('[data-el=nameguess], [data-el=holderguess], [data-el=ngback], [data-el=pcback]')].map(x => x.innerText.replace(/\\s+/g, ' ').trim()).join(' ¦ ')]))"""
    ENT = """Object.fromEntries([...window.__S.artists.values()].map(a => [a.name, window.__S.rows.filter(r => r.artistKey === a.key).map(r => r.level).join(',')]).filter(([, v]) => v))"""
    UNREC = "(window.__S.release.unrecognized || []).map(String)"
    CLICK = """([name, sel]) => { const s = [...document.querySelectorAll('#dci-overlay section.dci-group')].find(x => x.querySelector('.dci-gname strong').textContent.trim() === name);
      const b = s && s.querySelector(sel); if (b) b.click(); return !!b; }"""
    results = []

    def page(p, off=()):
        H.RULES_OFF = list(off)
        b = p.chromium.launch(args=H.LAUNCH_ARGS)
        try:
            pg, errs = H.open_mb_edit(H.new_context(b), companion=False, view='compact')
        finally:
            H.RULES_OFF = []
        pg.on('dialog', lambda d: d.accept())
        pg.wait_for_selector('#dci-open', timeout=20000)
        H.open_dashboard(pg)
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Import complete/.test(li.textContent))", 60)
        H.src_menu(pg, 'text-open')
        pg.fill('[data-f=text-src]', DASH)
        pg.click('[data-act=text-load]')
        H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 60)
        H.wait_still(pg, "document.body.innerHTML", 10, 400)
        return b, pg, errs

    def click(pg, name, sel):
        ok = pg.evaluate(CLICK, [name, sel])
        pg.wait_for_timeout(200)
        H.wait_still(pg, "document.body.innerHTML", 10, 300)
        return ok
    try:
        H.ENTRIES_VIEW = 'matrix'
        with sync_playwright() as p:
            b, pg, errs = page(p)
            g0 = pg.evaluate(BOXES)
            print('0)', g0)
            q = '“Nasheet Waits drums”: a person, or an instrument of Eric Revis? A person An instrument of Eric Revis'
            results.append(g0.get('Nasheet Waits') == q)
            # A
            a1 = click(pg, 'Nasheet Waits', '[data-act=ng-inst]')
            g1, e1 = pg.evaluate(BOXES), pg.evaluate(ENT)
            a2 = click(pg, 'Eric Revis', '[data-el=ngback] [data-act=ng-back]')
            g2, e2 = pg.evaluate(BOXES), pg.evaluate(ENT)
            print('A)', a1, g1.get('Eric Revis'), e1.get('Nasheet Waits'), '|', a2, g2.get('Nasheet Waits'), g2.get('Eric Revis'), e2.get('Nasheet Waits'))
            results.append(a1 and 'Nasheet Waits' not in e1 and g1.get('Eric Revis') == '“Nasheet Waits drums” read as an instrument of Eric Revis ↶ A person'
                           and a2 and e2.get('Nasheet Waits') == 'recording' and g2.get('Nasheet Waits') == q and not g2.get('Eric Revis'))
            # B
            b1 = click(pg, 'Nasheet Waits', '[data-act=ng-person]')
            g3 = pg.evaluate(BOXES)
            b2 = click(pg, 'Nasheet Waits', '[data-el=ngback] [data-act=ng-person-back]')
            g4 = pg.evaluate(BOXES)
            print('B)', b1, g3.get('Nasheet Waits'), '|', b2, g4.get('Nasheet Waits'))
            results.append(b1 and g3.get('Nasheet Waits') == '“Nasheet Waits drums”: a person ↶ Ask again' and b2 and g4.get('Nasheet Waits') == q)
            # C
            c1 = click(pg, 'Steve Lacy', '[data-el=nameguess] [data-act=yell-no]')
            un1, e3 = pg.evaluate(UNREC), pg.evaluate(ENT)
            key = pg.evaluate("[...window.__S.artists.values()].find(a => a.name === 'Steve Lacy').key")
            pg.evaluate(f"document.querySelector('[data-act=entry-unskip][data-skipkey=\"{key}\"]').click()")
            pg.wait_for_timeout(200)
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            un2, e4, g5 = pg.evaluate(UNREC), pg.evaluate(ENT), pg.evaluate(BOXES)
            print('C)', c1, un1, e3.get('Steve Lacy'), '|', un2, e4.get('Steve Lacy'), g5.get('Steve Lacy'))
            results.append(c1 and un1 == ['jean luc de ponty violin and steve lacy soprano saxophone'] and e3.get('Steve Lacy') == 'skip'
                           and un2 == [] and e4.get('Steve Lacy') == 'recording' and g5.get('Steve Lacy', '').endswith('✓ ✕'))
            # D
            d1 = click(pg, 'Cold Dew', '[data-el=holderguess] [data-act=yell-no]')
            H.wait_for(pg, "[...window.__S.artists.values()].some(a => a.name === 'Cold Dew & WV Sorcerer Productions')", 20)
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            g6 = pg.evaluate(BOXES)
            d2 = click(pg, 'Cold Dew & WV Sorcerer Productions', '[data-el=pcback] [data-act=pc-back]')
            g7, e5 = pg.evaluate(BOXES), pg.evaluate(ENT)
            PC = '“Cold Dew & WV Sorcerer Productions”: read as two holders – Cold Dew and WV Sorcerer Productions. ✓ ✕'
            print('D)', d1, g6.get('Cold Dew & WV Sorcerer Productions'), '|', d2, g7.get('Cold Dew'), g7.get('WV Sorcerer Productions'), sorted(k for k in e5 if 'Cold' in k or 'Sorcerer' in k))
            results.append(d1 and g6.get('Cold Dew & WV Sorcerer Productions') == 'One holder: “Cold Dew & WV Sorcerer Productions” ↶ Two holders'
                           and d2 and g7.get('Cold Dew') == PC and g7.get('WV Sorcerer Productions') == PC
                           and sorted(k for k in e5 if 'Cold' in k or 'Sorcerer' in k) == ['Cold Dew', 'WV Sorcerer Productions'])
            print('errs', errs)
            results.append(not errs)
            b.close()
            # E
            b, pg, errs = page(p, off=('S961',))
            e1 = click(pg, 'Nasheet Waits', '[data-act=ng-inst]')
            g8 = pg.evaluate(BOXES)
            print('E)', e1, g8.get('Eric Revis'), errs)
            results.append(e1 and not g8.get('Eric Revis') and not errs)
            b.close()
    finally:
        H.MAIN = main0
        H.ENTRIES_VIEW = view0
        H.ATTRS.clear()
        H.ATTRS.update(attrs0)
        H.LINKED['link_attribute_type'] = linked0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_rmxback3341():
    """Credits Importer 3.341.0 (collected item F-ANSWERBACK; rule S961; S200) – MusicBrainz's tracks "Cold Valley", "Warm Field", "Cold Valley (Nori
    Remix)" (own test data), a pasted text "Written and performed by Ada Moss.":
    A) Nori asks "Take the remixer?"; "Take": its row on the recordings, "✓ The remixer is taken · ↶ Take back", its "remix of" taken.
    B) "↶ Take back": the row on Skip again, the question again, the "remix of" not taken (until 3.340.0 no way back)."""
    rec0, titles0 = list(H.REC), list(H.TITLES)
    lts0 = dict(H.LTS)
    linked0 = H.LINKED.get('link_type')
    H.REC[:] = [H.uid('bbbbbbbb', 3410 + i) for i in range(1, 4)]
    H.TITLES[:] = ['Cold Valley', 'Warm Field', 'Cold Valley (Nori Remix)']
    H.lt(153, '7950be4d-13a3-48e7-906b-5af562e39544', 'remixer', 'artist', 'recording', ())
    H.lt(230, 'bfbdb55a-b857-473a-8f2e-a9c09e45c3f5', 'remix', 'recording', 'recording', ())
    H.LINKED['link_type'] = {str(k): v for k, v in H.LTS.items()}
    main0 = H.MAIN
    H.MAIN = H.MAIN.replace('  const S = {', '  const S = window.__S = {', 1)
    SEC = "(name) => [...document.querySelectorAll('section.dci-group')].find(s => s.querySelector('.dci-gname strong').textContent.trim() === name)"
    ST = f"""(() => {{ const g = ({SEC})('Nori'); const S = window.__S; const a = [...S.artists.values()].find(x => x.name === 'Nori');
      return {{ ask: !!(g && g.querySelector('[data-act=rmx-take]')), took: g && g.querySelector('[data-el=rmxtook]') ? g.querySelector('[data-el=rmxtook]').innerText.replace(/\\s+/g, ' ').trim() : '',
        lv: S.rows.filter(r => r.artistKey === a.key).map(r => r.level).join(','), of: (S.remixOf || []).filter(x => x.key === a.key).map(x => !!x.taken) }}; }})()"""
    results = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=H.LAUNCH_ARGS)
            pg, errs = H.open_mb_edit(H.new_context(b), companion=False)
            pg.on('dialog', lambda d: d.accept())
            pg.wait_for_selector('#dci-open', timeout=20000)
            H.open_dashboard(pg)
            H.src_menu(pg, 'text-open')
            pg.fill('[data-f=text-src]', 'Written and performed by Ada Moss.')
            pg.click('[data-act=text-load]')
            H.wait_for(pg, "[...document.querySelectorAll('#dci-log li')].filter(li => /Import complete/.test(li.textContent)).length >= 2", 90)
            H.wait_still(pg, "document.body.innerHTML", 10, 400)
            s0 = pg.evaluate(ST)
            pg.evaluate(f"({SEC})('Nori').querySelector('[data-act=rmx-take]').click()")
            pg.wait_for_timeout(200)
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            s1 = pg.evaluate(ST)
            ok = pg.evaluate(f"(() => {{ const b = ({SEC})('Nori').querySelector('[data-act=rmx-untake]'); if (b) b.click(); return !!b; }})()")
            pg.wait_for_timeout(200)
            H.wait_still(pg, "document.body.innerHTML", 10, 300)
            s2 = pg.evaluate(ST)
            print('0)', s0, '\nA)', s1, '\nB)', ok, s2, errs)
            results.append(s0['ask'] and s0['lv'] == 'skip' and s0['of'] == [False])
            results.append(not s1['ask'] and s1['took'] == '✓ The remixer is taken ↶ Take back' and s1['lv'] == 'recording' and s1['of'] == [True])
            results.append(ok and s2['ask'] and not s2['took'] and s2['lv'] == 'skip' and s2['of'] == [False] and not errs)
            b.close()
    finally:
        H.MAIN = main0
        H.REC[:] = rec0
        H.TITLES[:] = titles0
        H.LTS.clear()
        H.LTS.update(lts0)
        H.LINKED['link_type'] = linked0
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)


def case_bluetext3357():
    """Credits Importer 3.357.0 (collected items F-RUNONLABELS, F-PHOTONOTES, F-MIXBY, F-DURINGFEST, F-EVENTSTAFF, F-BANDHEAD, F-POEMLYR, F-FRAGQUOTE;
    decided 2026-12-21; rules S269, S277, S849, S378, S056, S087, S315, S873) – in Node, a text written as Barry Guy's "The Blue Shroud" is (own words,
    names made up): the credits in one paragraph, the about text with a poem and fragments, track 2 named with two works.
    A) "… Lea Sommer Photos: …" and "… 2019) Cover art and graphic design: …" – lines of their own: liner notes, photography, cover art, graphic design;
       each photographer with the rest of the bracket as credit, its year as date ("live at Kranich-Festival", 2018).
    B) "Mixed by A and B, Hamburg, April 10, 11, 2019, and by C, May 2, 3, 2019." – A and B with April 10–11, C with May 2–3, mixed in Hamburg; no
       person "Hamburg" or "April 10".
    C) "… during the Kranich Festival Hamburg organised by … at the Ludwig Weber Concert Studio of North Radio." – recorded at that studio; the
       organiser and "Festival director: …, Curator: …, Coordination: …" left out with their reasons; nothing not recognized.
    D) "Nordlicht Ensemble" alone above the lineup: the heading of the group, its three members.
    E) The about text: Mette Holm "poem" (the question of poems); track 2 quotes "Canon in D" (Johann Pachelbel) and "Lascia ch’io pianga" (G.F. Handel).
    F) Neighbours: "Mixed by Max Weller, Jonas Pohl." two persons; "A poem by Mette Holm is printed in the booklet." no poem; "Anna Berg: Voice, Kai
       Lund: Voice" (no role before the second colon), "Studio Nord" above a lineup (no word of a group) and "Recorded at the Hall of North Radio during
       the tour." (a name of seven words with small words in it) as with the rules off.
    G) The rules off: as 3.356.0."""
    js = r"""
const off = JSON.parse(process.argv[3]);
global.localStorage = { getItem: (k) => (k === 'dci-rules-off' ? JSON.stringify(off) : null), setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const isRole = (phrase) => { const p = m.parseRoleNotation(phrase)[0]; if (!p || !p.base || /\d/.test(p.base)) return false;
  const r = m.mapRole(p.base, p.mods); return !!(r.rule && r.rule !== 'R096' && !r.fallback) || !!r.translated; };
const isCompanyRole = (role) => /copyright|phonographic|published|rights society|recorded at|recorded in|mixed at|mixed in/i.test(role) && !!m.mapCompanyRole(role).rule;
const titles = ['Nordlicht', 'Trailer (Part 2 *** J. Pachelbel, “Canon in D” *** G.F. Handel “Lascia ch’io pianga”)'];
console.log(JSON.stringify(JSON.parse(process.argv[2]).map((text) => {
  const r = m.SOURCES.text.parse(text, { isRole, isCompanyRole, resolveTracks: () => null, trackCount: 2, artistNames: ['Anna Berg'], titleNames: titles, trackTitles: titles, tracks: titles.map((t) => ({ title: t })) });
  return { credits: r.credits.map((x) => [x.who.name, x.role, x.roleCredit || '', x.date ? [x.date.by, x.date.bm || '', x.date.bd || '', x.date.ed || ''].join('-') : '']),
    companies: r.companies.map((x) => [x.who.name, x.role]), unrec: r.unrecognized, ignored: r.ignored.map((i) => i.why),
    quotes: (r.quotes || []).map((q) => [[...q.scope.set].join(','), q.work, q.by]), groups: (r.groups || []).map((g) => [g.name, (g.members || []).length]) };
})));"""
    CREDITS = ('Nordlicht Ensemble\n\nAnna Berg: Voice, Director\nTom Ries: Voice\nKai Lund: Voice\n\nComposition by Anna Berg (GEMA). Recorded March 3, 4, 2019, during '
               'the Kranich Festival Hamburg organised by the North Music Foundation at the Ludwig Weber Concert Studio of North Radio. Festival director: Paul '
               'Wiese, Curator: Lea Sommer, Coordination: Ida Krone. Recording engineers: Max Weller and Jonas Pohl. Mixed by Max Weller and Jonas Pohl, Hamburg, '
               'April 10, 11, 2019, and by Ole Brandt, May 2, 3, 2019. Liner notes: Anna Berg, Lea Sommer Photos: Nina Falk (Portrait Anna Berg), Jan Roth (live at '
               'Kranich-Festival 2018), Eva Stern (photo of the band, 2019) Cover art and graphic design: Lukas Mohr. Produced by Anna Berg.')
    ABOUT = ('Anna Berg weaves baroque music and a poem by the Danish writer Mette Holm into the piece. She has turned the poem into songs for the singer Tom '
             'Ries. Fragments of compositions by Johann Pachelbel and G.F. Handel are woven into the work.')
    NB = ['Mixed by Max Weller, Jonas Pohl.', 'A poem by Mette Holm is printed in the booklet.', 'Anna Berg: Voice, Kai Lund: Voice',
          'Studio Nord\n\nAnna Berg: Voice\nTom Ries: Voice', 'Recorded at the Hall of North Radio during the tour.']
    OFF = ['S269', 'S277', 'S849', 'S378', 'S056', 'S087', 'S873', 'Q009']

    def run(texts, off=()):
        out = subprocess.run(['node', '-e', js, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(texts), json.dumps(list(off))], capture_output=True, text=True)
        if out.returncode:
            print(out.stderr[-1500:])
            return None
        return json.loads(out.stdout)
    got = run([CREDITS, ABOUT] + NB)
    old = run([CREDITS, ABOUT] + NB, OFF)
    if got is None or old is None:
        print('Ergebnis: FEHLER [Node]')
        return False
    a, e = got[0], got[1]
    for k, x in enumerate(got):
        print(k, x)
    cr = {(c[0], c[1]): c[2:] for c in a['credits']}
    results = []
    results.append(cr.get(('Nina Falk', 'Photos')) == ['Portrait Anna Berg', ''] and cr.get(('Jan Roth', 'Photos')) == ['live at Kranich-Festival', '2018---']
                   and cr.get(('Eva Stern', 'Photos')) == ['photo of the band', '2019---'] and ('Lukas Mohr', 'Cover art') in cr and ('Lukas Mohr', 'graphic design') in cr
                   and ('Lea Sommer', 'Liner notes') in cr)
    results.append(cr.get(('Max Weller', 'Mixed By')) == ['', '2019-4-10-11'] and cr.get(('Jonas Pohl', 'Mixed By')) == ['', '2019-4-10-11']
                   and cr.get(('Ole Brandt', 'Mixed By')) == ['', '2019-5-2-3'] and ['Hamburg', 'Mixed In'] in a['companies']
                   and not any(c[0] in ('Hamburg', 'April 10') for c in a['credits']))
    results.append(['Ludwig Weber Concert Studio of North Radio', 'Recorded At'] in a['companies'] and 'festOrganiser' in a['ignored'] and 'eventStaff' in a['ignored']
                   and not a['unrec'])
    results.append(a['groups'] == [['Nordlicht Ensemble', 3]])
    results.append(e['credits'] == [['Mette Holm', 'Poem', 'poem', '']] and e['quotes'] == [['1', 'Canon in D', 'Johann Pachelbel'], ['1', 'Lascia ch’io pianga', 'G.F. Handel']])
    n = got[2:]
    on = old[2:]
    results.append([c[0] for c in n[0]['credits']] == ['Max Weller', 'Jonas Pohl'] and not n[1]['credits'] and n[2] == on[2] and not n[3]['groups'] and n[3] == on[3]
                   and n[4] == on[4] and not n[4]['companies'])
    oa, oe = old[0], old[1]
    print('G)', oa['unrec'], oe['credits'], oe['quotes'], oa['groups'])
    results.append(not any(c[0] == 'Nina Falk' for c in oa['credits']) and 'prose' in oa['ignored'] and not oe['credits'] and not oe['quotes'] and not oa['groups'] and any(c[0] == 'Hamburg' for c in oa['credits']))
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


NAMETAIL3359_JS = r"""
const off = JSON.parse(process.argv[3]);
global.localStorage = { getItem: (k) => (k === 'dci-rules-off' ? JSON.stringify(off) : null), setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const find = (o) => { if (!o || typeof o !== 'object') return null; if (o.TEXT_COMPANY_RE) return o.TEXT_COMPANY_RE.$re; for (const v of Object.values(o)) { const x = find(v); if (x) return x; } return null; };
const TC = new RegExp(find(JSON.parse(require('fs').readFileSync(process.argv[1].replace('importer.user.js', 'importer-mapping.json'), 'utf8'))));
const isRole = (phrase) => { const p = m.parseRoleNotation(phrase)[0]; if (!p || !p.base || /\d/.test(p.base)) return false;
  const r = m.mapRole(p.base, p.mods); return !!(r.rule && r.rule !== 'R096' && !r.fallback) || !!r.translated || /^(?:piano|bass|guitar|drums|vocals|saxophone)$/i.test(p.base); };
const isCompanyRole = (role) => TC.test(String(role).toLowerCase().replace(/[()]/g, '').trim()) && !!m.mapCompanyRole(role).rule;
const trackSet = (spec) => { const x = String(spec).split(/\s*(?:,|&|\band\b)\s*/).map(Number); return x.every((n) => n >= 1 && n <= 4) ? new Set(x.map((n) => n - 1)) : null; };
console.log(JSON.stringify(JSON.parse(process.argv[2]).map((text) => {
  const r = m.SOURCES.text.parse(text, { isRole, isCompanyRole, resolveTracks: trackSet, trackCount: 4, artistNames: ['Test Band'], titleNames: ['Alpha', 'Beta', 'Gamma', 'Delta'] });
  return [r.credits.map((x) => `${x.who.name}|${x.role}`).join('; '), r.companies.map((x) => `${x.who.name}${x.who.area ? ` (${x.who.area})` : ''}|${x.role}${x.personCo ? '|held' : ''}`).join('; '),
    r.unrecognized.length, r.ignored.map((x) => `${x.why}:${x.names ? [].concat(x.names).join('+') : x.text}`).join('; ')];
})));"""


def nametail3359_run(texts, off=()):
    out = subprocess.run(['node', '-e', NAMETAIL3359_JS, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(texts), json.dumps(list(off))], capture_output=True, text=True)
    if out.returncode:
        print(out.stderr[-1500:])
        return None
    return dict(zip(texts, json.loads(out.stdout)))


def case_nametail3359():
    """Credits Importer 3.359.0 (collected items F-NAMEDATE, F-NAMETAIL, F-BYATCITY, F-NOTAPLACE, F-FEATLINE; decided 2026-12-23) – in Node, names made up.
    What stands after the name of a "… by" is read as behind a colon, in every spelling and language:
    A) F-NAMEDATE (S349, S505, S420, S422): a date in any form is none of the names; a month after one word is ("Ann May 2019"); "April March",
       "August Born, May Winter" stay persons.
    B) F-NAMETAIL, town (S849, S637): ", Berlin, Germany", ", London, UK", " / Berlin", " – Berlin", "(Berlin, 2019)", ", Berlin 2019" – "mastered in"; a country
       alone, "USA" too, left out (origin); photographs and artwork: the town left out (decided 2026-12-23); "A, B", "A / B", "Moby, Ozzy", a "Berlin" the
       text has as a player stay names.
    C) F-NAMETAIL, studio (S262, S735): behind ",", "/", "–", "@", in brackets – "mixed at", the town its area; "Jim Hall", "Eric Church" are persons.
    D) F-NAMETAIL, company (S920, S368, S417): "for", "at", "/" – held on Skip ("the company of X"); "Produced by X for Y Records" stays "produced for".
    E) F-BYATCITY (S202): "… at Studio, Berlin and mastered by B at Studio, Hamburg", "Produced by A, B and mixed by C" – both credits with their studios.
    F) The same in German, French, Spanish, Italian (S633).
    G) F-NOTAPLACE (S859): "Studio assistant:", "Audio editing:", "House engineer:" … no place; "Haus Nord Studio, Verona: recording" one;
       "Mixing engineer: X – Studio Nord": mixed at (until 3.358.0 recorded at).
    H) F-FEATLINE (S055): "featuring X (saxophone)", "feat. X on saxophone": the instrument; names alone left out with their reason.
    I) The rules off: as 3.358.0 for one line of each."""
    M, X, R = 'Ann Lee|Mastered By', 'Ann Lee|Mixed By', 'Ann Lee|Recorded By'
    want = {}
    # A
    for t in ('August 2022', '3 March 2019', 'March 3, 2019', '03/2019', 'Spring 2020', '2019-03-03', '03.04.2019', 'January 5th-7th 2019', 'March - April 2019'):
        want[f'Mastered by Ann Lee, {t}'] = [M, '', 0, '']
        want[f'Mastered by Ann Lee {t}'] = [M, '', 0, '']
    want.update({
        'Mixed by Ann Lee and Bo Ek, March 2019': [f'{X}; Bo Ek|Mixed By', '', 0, ''],
        'Recorded by Ann Lee in Berlin, March 2019': [R, 'Berlin|Recorded In', 0, ''],
        'Published by Nordlicht Music, March 2023': ['', 'Nordlicht Music|Published By', 0, ''],
        'Published by Nordlicht Music, Berlin, Germany': ['', 'Nordlicht Music (Berlin, Germany)|Published By', 0, ''],
        'Pressed at Nordpress, Germany': ['', 'Nordpress (Germany)|Pressed By', 0, ''],
        'Mixed by Ann May 2019': ['Ann May|Mixed By', '', 0, ''],
        'Mastered by Julia June 2021': ['Julia June|Mastered By', '', 0, ''],
        'Artwork by Julia May, 2019': ['Julia May|Artwork By', '', 0, ''],
        'Mixed by Moby, March 2019': ['Moby|Mixed By', '', 0, ''],
        'Mixed by April March': ['April March|Mixed By', '', 0, ''],
        'Mixed by August Born, May Winter': ['August Born|Mixed By; May Winter|Mixed By', '', 0, ''],
        'Mixed by Ann Lee 2022': [X, '', 0, ''],
        # B
        'Mastered by Ann Lee, Berlin': [M, 'Berlin|Mastered In', 0, ''],
        'Mastered by Ann Lee, Berlin, Germany': [M, 'Berlin (Germany)|Mastered In', 0, ''],
        'Mastered by Ann Lee, London, UK.': [M, 'London (UK)|Mastered In', 0, ''],
        'Mastered by Ann Lee / Berlin': [M, 'Berlin|Mastered In', 0, ''],
        'Mastered by Ann Lee – Berlin': [M, 'Berlin|Mastered In', 0, ''],
        'Mastered by Ann Lee, 2022, Berlin': [M, 'Berlin|Mastered In', 0, ''],
        'Mastered by Ann Lee, Berlin 2019': [M, 'Berlin|Mastered In', 0, ''],
        'Mastered by Ann Lee (Berlin, 2019)': [M, 'Berlin|Mastered In', 0, ''],
        'Mixed by Ann Lee, Brooklyn, NY, USA': [X, 'Brooklyn (New York, United States)|Mixed In', 0, ''],
        'Mixed by Ann Lee, Germany': [X, '', 0, 'origin:Germany'],
        'Mixed by Ann Lee, USA': [X, '', 0, 'origin:USA'],
        'Mixed by Ann Lee, Deutschland': [X, '', 0, 'origin:Deutschland'],
        'Photos by Ann Lee, Berlin': ['Ann Lee|Photos By', '', 0, 'origin:Berlin'],
        'Artwork by Ann Lee, Hamburg, Germany': ['Ann Lee|Artwork By', '', 0, 'origin:Hamburg, Germany'],
        'Mixed by Ann Lee, Bo Ek': [f'{X}; Bo Ek|Mixed By', '', 0, ''],
        'Mixed by Ann Lee / Bo Ek': [f'{X}; Bo Ek|Mixed By', '', 0, ''],
        'Mixed by Moby, Ozzy': ['Moby|Mixed By; Ozzy|Mixed By', '', 0, ''],
        'Berlin: guitar\nMixed by Ann Lee, Berlin': [f'Berlin|guitar; {X}; Berlin|Mixed By', '', 0, ''],
        # C
        'Mixed by Ann Lee, Tonstudio Nord': [X, 'Tonstudio Nord|Mixed At', 0, ''],
        'Mixed by Ann Lee, Tonstudio Nord, Berlin': [X, 'Tonstudio Nord (Berlin)|Mixed At', 0, ''],
        'Mixed by Ann Lee / Tonstudio Ost': [X, 'Tonstudio Ost|Mixed At', 0, ''],
        'Mixed by Ann Lee – Tonstudio Mitte': [X, 'Tonstudio Mitte|Mixed At', 0, ''],
        'Mixed by Ann Lee @ Tonstudio Nord': [X, 'Tonstudio Nord|Mixed At', 0, ''],
        'Mixed by Ann Lee (Tonstudio Nord, Berlin)': [X, 'Tonstudio Nord (Berlin)|Mixed At', 0, ''],
        'Mixed by Ann Lee (Skye Mastering), Berlin': [X, 'Skye Mastering (Berlin)|Mixed At', 0, ''],
        'Mixed by Ann Lee, Jim Hall, Eric Church': [f'{X}; Jim Hall|Mixed By; Eric Church|Mixed By', '', 0, ''],
        # D
        'Mixed by Ann Lee for Nordlicht Records': [X, 'Nordlicht Records|Mixed For|held', 0, ''],
        'Mixed by Ann Lee for Studio Nord': [X, 'Studio Nord|Mixed At|held', 0, ''],
        'Written by Ann Lee for Nordlicht Music': ['Ann Lee|Written By', 'Nordlicht Music|Published By|held', 0, ''],
        'Design by Ann Lee at Remake Design': ['Ann Lee|Design By', 'Remake Design|Designed By|held', 0, ''],
        'Design by Ann Lee / Remake': ['Ann Lee|Design By', 'Remake|Designed By|held', 0, ''],
        'Produced by Ann Lee for Nordlicht Records': ['Ann Lee|Produced By', 'Nordlicht Records|Produced For', 0, ''],
        'Mastered by Ann Lee for the vinyl edition': [M, '', 1, ''],
        # E
        'Mixed by Ann Lee at Tonstudio Nord, Berlin and mastered by Bo Ek at Studio West, Hamburg':
            [f'{X}; Bo Ek|Mastered By', 'Tonstudio Nord (Berlin)|Mixed At; Studio West (Hamburg)|Mastered At', 0, ''],
        'Mixed by Ann Lee at Tonstudio Nord, Berlin, and mastered by Bo Ek at Studio West':
            [f'{X}; Bo Ek|Mastered By', 'Tonstudio Nord (Berlin)|Mixed At; Studio West|Mastered At', 0, ''],
        'Produced by Ann Lee, Bo Ek and mixed by Cam Fox': ['Ann Lee|Produced By; Bo Ek|Produced By; Cam Fox|Mixed By', '', 0, ''],
        'Produced by Ann Lee, mixed and mastered by Cam Fox': ['Ann Lee|Produced By; Cam Fox|Mixed By; Cam Fox|Mastered By', '', 0, ''],
        # F
        'Aufgenommen von Ann Lee, März 2019': [R, '', 0, ''],
        'Gemischt von Ann Lee im April 2019': [X, '', 0, ''],
        'Mixé par Ann Lee, mai 2019': [X, '', 0, ''],
        'Gemischt von Ann Lee im Studio Nord, Berlin und gemastert von Bo Ek im Studio West, Hamburg':
            [f'{X}; Bo Ek|Mastered By', 'Studio Nord (Berlin)|Mixed At; Studio West (Hamburg)|Mastered At', 0, ''],
        'Mezclado por Ann Lee en Estudio Norte, Madrid y masterizado por Bo Ek en Madrid':
            [f'{X}; Bo Ek|Mastered By', 'Estudio Norte (Madrid)|Mixed At; Madrid|Mastered In', 0, ''],
        'Enregistré par Ann Lee à Berlin, mai 2019 et mixé par Bo Ek': [f'{R}; Bo Ek|Mixed By', 'Berlin|Recorded In', 0, ''],
        'Registrato da Ann Lee a Milano': [R, 'Milano|Recorded In', 0, ''],
        'Aufgenommen von Ann Lee und Bo Ek': [f'{R}; Bo Ek|Recorded By', '', 0, ''],
        # G
        'Studio assistant: Ann Lee': ['', '', 1, ''],
        'Studio musicians: Ann Lee, Bo Ek': ['', '', 1, ''],
        'Asistente de estudio: Ann Lee': ['', '', 1, ''],
        'Audio editing: Ann Lee': ['Ann Lee|Editing [Audio editing]', '', 0, ''],
        'Sound editor: Ann Lee': ['Ann Lee|Editing [Sound editor]', '', 0, ''],
        'House engineer: Ann Lee': ['Ann Lee|Engineer [House engineer]', '', 0, ''],
        'Radio producer: Ann Lee': ['Ann Lee|Producer [Radio producer]', '', 0, ''],
        'House piano: Ann Lee': ['Ann Lee|Piano [House piano]', '', 0, ''],
        'Haus Nord Studio, Verona: recording': ['', 'Haus Nord Studio (Verona)|Recorded At', 0, ''],
        'Sound engineer: Ann Lee – Studio Nord': ['Ann Lee|Sound engineer', 'Studio Nord|Recorded At', 0, ''],
        'House engineer: Ann Lee, Studio Nord, Berlin': ['Ann Lee|Engineer [House engineer]', 'Studio Nord (Berlin)|Recorded At', 0, ''],
        'Mixing engineer: Ann Lee – Studio Nord': ['Ann Lee|Mixing engineer', 'Studio Nord|Mixed At', 0, ''],
        'Recording and Mixing Engineer: Ann Lee, Studio Nord': ['Ann Lee|Recording; Ann Lee|Mixing Engineer', 'Studio Nord|Recorded At; Studio Nord|Mixed At', 0, ''],
        'Studio Nord, Berlin: Ann Lee (engineer)': ['Ann Lee|Engineer', 'Studio Nord (Berlin)|Recorded At', 0, ''],
        'Mixing Studio: Tonstudio Nord': ['', 'Tonstudio Nord|Mixed At', 0, ''],
        # H
        'featuring Ann Lee (saxophone)': ['Ann Lee|saxophone', '', 0, ''],
        'Feat. Ann Lee on saxophone': ['Ann Lee|saxophone', '', 0, ''],
        'ft. Ann Lee (saxophone) and Bo Ek (drums)': ['Ann Lee|Saxophone; Bo Ek|Drums', '', 0, ''],
        'featuring Ann Lee and Bo Ek': ['', '', 0, 'withOnly:Ann Lee+Bo Ek'],
        'with Ann Lee (saxophone)': ['Ann Lee|saxophone', '', 0, ''],
    })
    got = nametail3359_run(list(want))
    if got is None:
        print('Ergebnis: FEHLER [Node]')
        return False
    bad = [(k, got[k], v) for k, v in want.items() if got[k] != v]
    for b in bad:
        print('  anders:', *b, sep='\n     ')
    off = nametail3359_run(['Mastered by Ann Lee, 3 March 2019', 'Mastered by Ann Lee, Berlin, Germany', 'Mixed by Ann Lee, Tonstudio Nord', 'Design by Ann Lee at Remake Design',
                            'Produced by Ann Lee, Bo Ek and mixed by Cam Fox', 'Studio assistant: Ann Lee', 'Feat. Ann Lee on saxophone'],
                           ['S349', 'S849', 'S262', 'S920', 'S202', 'S859', 'S055'])
    old = [x[0] for x in (off or {}).values()]
    print('aus:', old)
    results = [not bad, len(want) > 80, old[:2] == ['Ann Lee|Mastered By; 3 March|Mastered By', 'Ann Lee|Mastered By; Berlin|Mastered By; Germany|Mastered By'],
               old[2:5] == ['Ann Lee|Mixed By; Tonstudio Nord|Mixed By', 'Ann Lee|Design By', 'Ann Lee|Produced By']]
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_trackforms3360():
    """Credits Importer 3.360.0 (collected items F-TRACKFORMS, F-PLACETRACKS, F-PCTRACKS; decided 2026-12-23; rules S074, S526, S669, S470, S628) – in Node, names
    made up, a release of four tracks: the tracks of a line however they are written.
    A) In brackets behind a name: "(tr. 1, 3)", "(#1, #3)", "[1, 3]", "(1+3)", "(T1, T3)", "(Track 1 only)", in German, Spanish, French; "(except 2)" and its kin the other
       tracks; "(all other tracks)" those no bracket before it names.
    B) Without brackets: "Guitar: X 1, 3; Y 2, 4", "X - guitar 1, 3; bass 2, 4", "for track 3"; one number is the name's ("Maroon 5", "Studio 54", "Ann Lee 3").
    C) Before the line and in the middle: "1, 3: X - guitar", "Bass on tracks 1 and 3 by X", "Tracks 1 & 3 mixed by A, 2 & 4 by B", "Titel 1, 3 gemischt von A, 2, 4 von B".
    D) F-PLACETRACKS: several places, each on its tracks – also with towns, dates, their own work, in four languages; the tracks of a person are its place's too.
    E) F-PCTRACKS: ℗ on its tracks, several ℗ in a line; © without them; "all others ℗".
    F) Neighbours as before: dates ("March 1, 3, 2019"), a track list, an edition's numbers, gear ("Juno 6, 60"), "[2]" alone.
    G) S074 off: as 3.359.0 for one line of each."""
    G, M = 'Ann Lee|Guitar|1,3', 'Ann Lee|Mixed By|1,3; Bo Ek|Mixed By|2,4'
    P13, P24 = 'Tonstudio Nord|Recorded At|1,3', 'Studio West|Recorded At|2,4'
    want = {
        # A
        **{f'Guitar: Ann Lee ({x})': [G, '', 0] for x in ('tr. 1, 3', 'trk 1, 3', 'trks. 1, 3', '#1, #3', '#1, 3', 'T1, T3', '1+3', '1/3', 'on 1, 3', 'Titel 1, 3', 'temas 1, 3', 'titres 1, 3', 'tracks 1 and 3')},
        'Guitar: Ann Lee [1, 3]': [G, '', 0],
        'Ann Lee - guitar [1, 3]': ['Ann Lee|guitar|1,3', '', 0],
        'Guitar: Ann Lee (Track 1 only)': ['Ann Lee|Guitar|1', '', 0],
        **{f'Guitar: Ann Lee ({x})': ['Ann Lee|Guitar|1,3,4', '', 0] for x in ('except 2', 'except track 2', 'all tracks except 2', 'all except 2', 'außer 2', 'excepto 2', 'sauf 2', 'not on track 2')},
        'Mixed by Ann Lee except track 4': ['Ann Lee|Mixed By|1,2,3', '', 0],
        'Piano: Ann Lee (tracks 1, 3), Bo Ek (all other tracks)': ['Ann Lee|Piano|1,3; Bo Ek|Piano|2,4', '', 0],
        'Ann Lee: guitar (all tracks except 2), bass (2)': ['Ann Lee|guitar|1,3,4; Ann Lee|bass|2', '', 0],
        'Ann Lee: guitar, bass (1, 3), drums': ['Ann Lee|guitar|; Ann Lee|drums|; Ann Lee|bass|1,3', '', 0],
        'Ann Lee (1, 3) - guitar': ['Ann Lee|guitar|1,3', '', 0],
        # B
        'Guitar: Ann Lee 1, 3': [G, '', 0],
        'Guitar: Ann Lee 1, 3; Bo Ek 2, 4': [f'{G}; Bo Ek|Guitar|2,4', '', 0],
        'Guitar: Ann Lee #1, #3': [G, '', 0],
        'Ann Lee - guitar 1, 3; bass 2, 4': ['Ann Lee|guitar|1,3; Ann Lee|bass|2,4', '', 0],
        'Ann Lee: guitar on 1 & 3, bass on 2': ['Ann Lee|guitar|1,3; Ann Lee|bass|2', '', 0],
        'Ann Lee – gitaar op 1 en 3': ['Ann Lee|gitaar|1,3', '', 0],
        'Ann Lee - gitarr på 1 och 3': ['Ann Lee|gitarr|1,3', '', 0],
        'Ann Lee - gitara w utworach 1 i 3': ['Ann Lee|gitara|1,3', '', 0],
        'Mastered by Ann Lee for track 3': ['Ann Lee|Mastered By|3', '', 0],
        'Guitar: Maroon 5': ['Maroon 5|Guitar|', '', 0],
        'Mixed by Studio 54': ['Studio 54|Mixed By|', '', 0],
        'Drums: Ann Lee 3': ['Ann Lee 3|Drums|', '', 0],
        # C
        '1, 3: Ann Lee - guitar': ['Ann Lee|guitar|1,3', '', 0],
        '1 & 3: guitar by Ann Lee': [G, '', 0],
        'Bass on tracks 1 and 3 by Ann Lee': ['Ann Lee|Bass|1,3', '', 0],
        'Bass (tracks 1, 3) by Ann Lee': ['Ann Lee|Bass|1,3', '', 0],
        'Tracks 1 & 3 mixed by Ann Lee, 2 & 4 by Bo Ek': [M, '', 0],
        'Tracks 1 and 3 mixed by Ann Lee; tracks 2 and 4 by Bo Ek': [M, '', 0],
        'Titel 1, 3 gemischt von Ann Lee, 2, 4 von Bo Ek': [M, '', 0],
        'All tracks mixed by Ann Lee except 2 by Bo Ek': ['Ann Lee|Mixed By|1,3,4; Bo Ek|Mixed By|2', '', 0],
        # D
        'Recorded at Tonstudio Nord (tracks 1, 3) and Studio West (2, 4)': ['', f'{P13}; {P24}', 0],
        'Recorded at Tonstudio Nord, tracks 1, 3, and Studio West, tracks 2, 4': ['', f'{P13}; {P24}', 0],
        'Recorded at Tonstudio Nord, Berlin, March 2019 (tracks 1, 3) and Studio West, Hamburg, April 2019 (tracks 2, 4)':
            ['', 'Tonstudio Nord (Berlin)|Recorded At|1,3; Studio West (Hamburg)|Recorded At|2,4', 0],
        'Recorded at Tonstudio Nord (tracks 1, 3), mixed at Studio West (tracks 2, 4)': ['', f'{P13}; Studio West|Mixed At|2,4', 0],
        'Recorded at Tonstudio Nord (1, 3) and mixed at Studio West': ['', f'{P13}; Studio West|Mixed At|', 0],
        'Recorded by Ann Lee (1, 3) at Tonstudio Nord': ['Ann Lee|Recorded By|1,3', P13, 0],
        'Recorded by Ann Lee (tracks 1, 3) at Tonstudio Nord and Bo Ek (tracks 2, 4) at Studio West': ['Ann Lee|Recorded By|1,3; Bo Ek|Recorded By|2,4', f'{P13}; {P24}', 0],
        'Recorded by Ann Lee at Tonstudio Nord (1, 3) and Studio West (2, 4)': ['Ann Lee|Recorded By|', f'{P13}; {P24}', 0],
        'Tracks 1, 3 recorded at Tonstudio Nord, 2, 4 at Studio West': ['', f'{P13}; {P24}', 0],
        'Recorded in Berlin (tracks 1, 3) and Hamburg (tracks 2, 4)': ['', 'Berlin|Recorded In|1,3; Hamburg|Recorded In|2,4', 0],
        'Aufgenommen im Studio Nord (Titel 1, 3) und Studio West (Titel 2, 4)': ['', f'Studio Nord|Recorded At|1,3; {P24}', 0],
        'Grabado en Estudio Norte (temas 1, 3) y Estudio Sur (temas 2, 4)': ['', 'Estudio Norte|Recorded At|1,3; Estudio Sur|Recorded At|2,4', 0],
        'Enregistré au Studio Nord (titres 1, 3) et au Studio West (titres 2, 4)': ['', f'Studio Nord|Recorded At|1,3; {P24}', 0],
        'Registrato presso Studio Nord (brani 1, 3) e Studio West (brani 2, 4)': ['', f'Studio Nord|Recorded At|1,3; {P24}', 0],
        'Recorded at Tonstudio Nord and Studio West': ['', 'Tonstudio Nord|Recorded At|; Studio West|Recorded At|', 0],
        # E
        '℗ 2026 Nord Records (tracks 1, 3)': ['', 'Nord Records|Phonographic Copyright (p)|1,3', 0],
        'Tracks 1, 3 ℗ 2026 Nord Records': ['', 'Nord Records|Phonographic Copyright (p)|1,3', 0],
        '℗ 2026 Nord Records (1, 3), ℗ 2020 Blue Barn (2, 4)': ['', 'Nord Records|Phonographic Copyright (p)|1,3; Blue Barn|Phonographic Copyright (p)|2,4', 0],
        'Tracks 1, 2 ℗ 1987 Nord Records. Tracks 3, 4 ℗ 1990 Blue Barn.': ['', 'Nord Records|Phonographic Copyright (p)|1,2; Blue Barn|Phonographic Copyright (p)|3,4', 0],
        'Track 2 ℗ 2020 Blue Barn, all others ℗ 2026 Nord Records': ['', 'Blue Barn|Phonographic Copyright (p)|2; Nord Records|Phonographic Copyright (p)|1,3,4', 0],
        '℗ & © 2026 Nord Records (tracks 1, 3)': ['', 'Nord Records|Phonographic Copyright (p)|1,3; Nord Records|Copyright (c)|', 0],
        '© 2026 Nord Records (tracks 1, 3)': ['', 'Nord Records|Copyright (c)|', 0],
        '℗ 2026 Nord Records, © 2026 Blue Barn': ['', 'Nord Records|Phonographic Copyright (p)|; Blue Barn|Copyright (c)|', 0],
        '℗ 2026 Nord Records': ['', 'Nord Records|Phonographic Copyright (p)|', 0],
        # F
        'Recorded by Ann Lee March 1, 3, 2019': ['Ann Lee|Recorded By|', '', 0],
        '2. Beta 3:45': ['', '', 0],
        '3. Gamma [2]': ['', '', 1],
        'Limited to 300 copies (1/300)': ['', '', 0],
        'Synth: Ann Lee (Juno 6, 60)': ['Ann Lee|Synth|', '', 0],
        'Mixed by Ann Lee (1, 3) and Bo Ek (2, 4)': [M, '', 0],
        'Lyrics by Ann Lee on tracks 1, 3': ['Ann Lee|Lyrics By|1,3', '', 0],
    }
    js = NAMETAIL3359_JS.replace("|saxophone)$/i", "|saxophone|synth)$/i").replace(
        "return [r.credits.map((x) => `${x.who.name}|${x.role}`).join('; '),",
        "const tr = (x) => (x.tracks && x.tracks.indexes ? x.tracks.indexes.map((i) => i + 1).join(',') : '');\n  return [r.credits.map((x) => `${x.who.name}|${x.role}|${tr(x)}`).join('; '),").replace(
        "|${x.role}${x.personCo ? '|held' : ''}`", "|${x.role}|${tr(x)}`").replace(
        "const x = String(spec).split(/\\s*(?:,|&|\\band\\b)\\s*/).map(Number);",
        "const x = String(spec).split(/\\s*(?:,|&|\\band\\b)\\s*/).flatMap((p) => { const r = p.match(/^(\\d+)\\s*(?:-|to)\\s*(\\d+)$/); return r ? Array.from({ length: r[2] - r[1] + 1 }, (_, k) => Number(r[1]) + k) : [Number(p)]; });").replace("titleNames: ['Alpha'", "resolveTitles: () => null, titleNames: ['Alpha'")

    def run(texts, off=()):
        out = subprocess.run(['node', '-e', js, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(texts), json.dumps(list(off))], capture_output=True, text=True)
        if out.returncode:
            print(out.stderr[-1500:])
            return None
        return dict(zip(texts, json.loads(out.stdout)))
    got = run(list(want))
    if got is None:
        print('Ergebnis: FEHLER [Node]')
        return False
    bad = [(k, got[k][:3], v) for k, v in want.items() if got[k][:3] != v]
    for b in bad:
        print('  anders:', *b, sep='\n     ')
    off = run(['Guitar: Ann Lee 1, 3', '1, 3: Ann Lee - guitar', 'Recorded at Tonstudio Nord (tracks 1, 3) and Studio West (2, 4)', '℗ 2026 Nord Records (tracks 1, 3)'], ['S074', 'S470'])
    old = [x[:2] for x in (off or {}).values()]
    print('aus:', old)
    results = [not bad, len(want) > 70, old == [['Ann Lee 1|Guitar|', ''], ['3: Ann Lee|guitar|', ''], ['', 'Tonstudio Nord|Recorded At|2,4; Studio West|Recorded At|2,4'],
                                               ['', 'Nord Records|Phonographic Copyright (p)|']]]
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


SENTENCES3360 = {
    'Recorded by Ann Lee': 'Ann Lee|Recorded By', 'Recorded at Studio Nord': 'Studio Nord|Recorded At', 'Recorded by Ann Lee at Studio Nord': 'Ann Lee|Recorded By; Studio Nord|Recorded At',
    'Recorded by Ann Lee at Studio Nord, Berlin': 'Ann Lee|Recorded By; Studio Nord (Berlin)|Recorded At', 'Recorded March 2019 at Studio Nord': 'Studio Nord|Recorded At',
    'Recorded between May and June 2019 at Studio Nord': 'Studio Nord|Recorded At', 'Recorded live at Club Mitte, Hamburg': 'Club Mitte (Hamburg)|Recorded At',
    'Mixed and mastered by Bo Ek': 'Bo Ek|Mixed By; Bo Ek|Mastered By', 'Mixed by Bo Ek at Studio West': 'Bo Ek|Mixed By; Studio West|Mixed At', 'Mastered at Studio West': 'Studio West|Mastered At',
    'Produced by Cam Fox and Dee Gray': 'Cam Fox|Produced By; Dee Gray|Produced By', 'Mixing engineer: Bo Ek': 'Bo Ek|Mixing engineer', 'Recording engineer: Dee Gray': 'Dee Gray|Recording engineer',
    'Engineer: Dee Gray': 'Dee Gray|Engineer', 'Guitar: Eli Hart': 'Eli Hart|Guitar', 'Eli Hart: guitar, vocals': 'Eli Hart|guitar; Eli Hart|vocals', 'Eli Hart - guitar': 'Eli Hart|guitar',
    'Eli Hart (guitar)': 'Eli Hart|guitar', 'Guitar by Eli Hart': 'Eli Hart|Guitar', 'Mastering: Fay Moor': 'Fay Moor|Mastering', 'Recording: Fay Moor': 'Fay Moor|Recording',
    'Photography: Gus Lind': 'Gus Lind|Photography', 'Photos by Gus Lind': 'Gus Lind|Photos By', 'Design: Hal Mann, Ida Nord': 'Hal Mann|Design; Ida Nord|Design', 'All songs written by Jon Pell': 'Jon Pell|All songs written By',
    'Music by Jon Pell, lyrics by Kim Rask': 'Jon Pell|Music By; Kim Rask|Lyrics By', 'Liner notes: Lou Senn': 'Lou Senn|Liner notes', 'Aufgenommen von Ann Lee': 'Ann Lee|Recorded By',
    'Gemischt von Bo Ek im Studio West': 'Bo Ek|Mixed By; Studio West|Mixed At', 'Grabado por Ann Lee': 'Ann Lee|Recorded By', 'Enregistré par Ann Lee au Studio Nord': 'Ann Lee|Recorded By; Studio Nord|Recorded At',
    '℗ 2020 Nord Records': 'Nord Records|Phonographic Copyright (p)', 'Executive producer: Max Tal': 'Max Tal|Executive producer',
}


def sentences3360_pairs(sep):
    """Every two of SENTENCES3360 in one line, joined by sep: the pairs read otherwise than the two alone."""
    set_of = lambda x: {y.lower().replace(' by', '') for y in x.split('; ') if y}  # noqa: E731
    ks = list(SENTENCES3360)
    texts = [f'{a}{sep}{b}' for a in ks for b in ks if a != b]
    got = nametail3359_run(ks + texts)
    if got is None:
        return ['Node'], 0
    bad = [(k, got[k][:3], v) for k, v in SENTENCES3360.items() if set_of(f'{got[k][0]}; {got[k][1]}') != set_of(v)]
    for a in ks:
        for b in ks:
            if a != b:
                g = got[f'{a}{sep}{b}']
                if set_of(f'{g[0]}; {g[1]}') != set_of(SENTENCES3360[a]) | set_of(SENTENCES3360[b]):
                    bad.append((f'{a}{sep}{b}', g[:3]))
    return bad, len(texts)


def case_sentences3360():
    """Credits Importer 3.360.0 (F-SENTENCELINES; rules T029, S524, S474) – in Node, names made up. Several credits in one line, each a sentence:
    A) "Recorded by Ann Lee. Guitar: Bo Ek", "Recorded at Studio Nord. Mixing engineer: Bo Ek" – every pair of 33 statements in one line gives what the two give alone
       (until 3.359.0 two of five pairs lost a name, or gave a place "Studio Nord. Mixing engineer").
    B) "Recording engineer: Ann Lee, mixed and mastered by Bo Ek at Studio West": the place is that of the second work; "… by Bo Ek" / "at Studio West." on the next line: of all
       its works; a paragraph with a sentence that is no credit stays whole; "Eli Hart - guitar" / "Aufgenommen von Ann Lee" – no name "Ann Lee – lineup"."""
    bad, n = sentences3360_pairs('. ')
    for b in bad[:12]:
        print('  anders:', *b, sep='\n     ')
    print('Paare:', n, 'anders:', len(bad))
    want = {
        'Recording engineer: Ann Lee, mixed and mastered by Bo Ek at Studio West, Berlin.': ['Ann Lee|Recording engineer; Bo Ek|Mixed By; Bo Ek|Mastered By', 'Studio West (Berlin)|Mixed At; Studio West (Berlin)|Mastered At'],
        'Guitar: Ann Lee, Bo Ek, recorded at Studio Nord': ['Ann Lee|Guitar; Bo Ek|Guitar', 'Studio Nord|Recorded At'],
        'Ann Lee: guitar, recorded by Bo Ek': ['Ann Lee|guitar; Bo Ek|Recorded By', ''],
        'Mixed and mastered in September 2019 by Bo Ek\nat Studio West Berlin.': ['Bo Ek|Mixed By; Bo Ek|Mastered By', 'Studio West Berlin|Mixed At; Studio West Berlin|Mastered At'],
        'Eli Hart - guitar\nAufgenommen von Ann Lee': ['Eli Hart|guitar; Ann Lee|Recorded By', ''],
        'Eli Hart - guitar\nAnn Lee\nBo Ek - bass': ['Eli Hart|guitar; Ann Lee|lineup; Bo Ek|bass', ''],
        'Mixed by Dr. Ann Lee. Mastered by J. S. Moor.': ['Dr. Ann Lee|Mixed By; J. S. Moor|Mastered By', ''],
        'Tracks 1, 3: recorded by Ann Lee. Mixed by Bo Ek.': None,
        'Recorded 4. February 2019 by Ann Lee. Guitar: Bo Ek.': ['Ann Lee|Recorded By; Bo Ek|Guitar', ''],
        'Composition by Ann Lee. Recorded March 3, 4, 2019, during the Kranich Festival Hamburg at the Weber Concert Studio.': ['Ann Lee|Composition By', 'Weber Concert Studio|Recorded At'],
    }
    got = nametail3359_run(list(want)) or {}
    odd = [(k, got.get(k), v) for k, v in want.items() if v is not None and (got.get(k) or [])[:2] != v]
    for b in odd:
        print('  anders:', *b, sep='\n     ')
    results = [not bad and n > 1000, not odd and bool(got)]
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


HEADS3361_JS = NAMETAIL3359_JS.replace("|saxophone)$/i", "|saxophone|synth|keys|percussion|cello)$/i").replace(
    "return [r.credits.map((x) => `${x.who.name}|${x.role}`).join('; '),", r"""const ty = (x) => m.parseRoles(x.role).map((p) => { const q = m.mapRole(p.base, p.mods); return [(q.types || [])[0] || '?', ...(q.flags || [])].join('+'); }).join('&');
  const tr = (x) => (x.tracks && x.tracks.indexes ? `(${x.tracks.indexes.map((i) => i + 1).join(',')})` : '');
  return [r.credits.map((x) => `${x.who.name}|${ty(x)}${tr(x)}`).join('; '),""")


def heads3361_run(texts, off=()):
    out = subprocess.run(['node', '-e', HEADS3361_JS, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(texts), json.dumps(list(off))], capture_output=True, text=True)
    if out.returncode:
        print(out.stderr[-1500:])
        return None
    return dict(zip(texts, json.loads(out.stdout)))


def case_heads3361():
    """Credits Importer 3.361.0 (collected items F-HEADSPLIT, F-PARTICIPLE, F-ROLESBYLANG, F-TEXTMUSIC, F-IMPROVREC, F-COPROD, F-SOUNDDESIGN; decided 2026-12-23;
    rules S120, S076, S546, S504, S527, S681, S751, S250, S506, S004) – in Node, names made up. Each line: "name|MusicBrainz's type+attributes".
    A) F-HEADSPLIT: several heads in a line between commas and slashes, roles first, names first, both; what stands before the next head goes with it; brackets.
    B) F-PARTICIPLE: what was done before the colon, after a dash, in brackets – in five languages; dates, places, titles are none of it.
    C) F-ROLESBYLANG: nouns with "von", "de", "di", "av", "van", "d'", joined by the "and" of nine languages; "Musik und Arrangement: X" keeps the music.
    D) F-TEXTMUSIC: "Text" beside the music is the lyrics; alone, or with pictures, the liner notes to ask (R100).
    E) F-IMPROVREC: "Improvised and recorded by" – the performer too, also with a place and a date behind; in three languages; "… at Studio" without a person as before.
    F) F-COPROD: a person's co-production; the labels' one left out, in the languages too; "executive production".
    G) F-SOUNDDESIGN: a design that is a role of its own, with "by" as with a colon, in the languages; other designs as before.
    H) The rules off: as 3.360.0 for a line of each."""
    V, G, B, D = 'Ann Lee|vocal', 'Bo Ek|instrument', 'Bo Ek|instrument', 'Cam Fox|instrument'
    want = {
        # A
        'Mixing: Ann Lee, Mastering: Bo Ek': ['Ann Lee|mix; Bo Ek|mastering', ''],
        'Vocals: Ann Lee / Guitar: Bo Ek': [f'{V}; {G}', ''],
        'Vocals: Ann Lee, Guitar: Bo Ek': [f'{V}; {G}', ''],
        'Vocals, guitar: Ann Lee, Bass, keys: Bo Ek, Drums: Cam Fox': [f'{V}; Ann Lee|instrument; {B}; {B}; {D}', ''],
        'Vocals: Ann Lee and Bo Ek, Drums: Cam Fox': [f'{V}; Bo Ek|vocal; {D}', ''],
        'Vocals: Ann Lee, Bo Ek': [f'{V}; Bo Ek|vocal', ''],
        'Ann Lee: vocals, Bo Ek: guitar': [f'{V}; {G}', ''],
        'Ann Lee: vocals, guitar, Bo Ek, Cam Fox: drums': [f'{V}; Ann Lee|instrument; {B}; {D}', ''],
        'Ann Lee - vocals, Bo Ek - guitar, bass': [f'{V}; {G}; {B}', ''],
        'Ann Lee – vocals / Bo Ek – guitar': [f'{V}; {G}', ''],
        'Guitar - Ann Lee, Bass - Bo Ek': [f'Ann Lee|instrument; {B}', ''],
        'Vocals: Ann Lee, Bo Ek: bass': [f'{V}; {B}', ''],
        'Guitar: Ann Lee (tracks 1, 3), Bass: Bo Ek': [f'Ann Lee|instrument(1,3); {B}', ''],
        'Recording: Studio Nord, Mixing: Ann Lee': ['Ann Lee|mix', 'Studio Nord|Recorded At'],
        'Recorded by: Ann Lee, Mastered at: Studio Nord': ['Ann Lee|recording', 'Studio Nord|Mastered at'],
        'Label: Nordlicht, Mastering: Ann Lee': ['Ann Lee|mastering', ''],
        # (S302: a task in capitals above its names)
        'EXECUTIVE PRODUCERS\nAnn Lee & Bo Ek (Nordlicht)': ['Ann Lee|producer+executive; Bo Ek|producer+executive', ''],
        'PHOTOGRAPHY\nAnn Lee, Bo Ek\n\nMIXING\nCam Fox': ['Ann Lee|photography; Bo Ek|photography; Cam Fox|mix', ''],
        'VOCALS\nAnn Lee\nBASS\nBo Ek': ['Ann Lee|vocal; Bo Ek|instrument', ''],
        'Music (Ann Lee), Artwork (Bo Ek)': ['Ann Lee|composer; Bo Ek|artwork', ''],
        'Live: Berlin, Paris: Night': ['', ''],
        'Ann Lee: in Berlin, Bo Ek: in Hamburg': ['', ''],
        # B
        **{f'{w}: Ann Lee': [f'Ann Lee|{t}', ''] for w, t in (('Composed', 'composer'), ('Arranged', 'arranger'), ('Written', 'writer'), ('Compiled', 'compiler'), ('Performed', 'performer'),
                                                              ('Conducted', 'conductor'), ('Illustrated', 'illustration'), ('Words', 'lyricist'), ('Mixed', 'mix'), ('Komponiert', 'composer'),
                                                              ('Compuesto', 'composer'), ('Composé', 'composer'), ('Arrangiato', 'arranger'), ('Gearrangeerd', 'arranger'))},
        'Written, produced: Ann Lee': ['Ann Lee|writer; Ann Lee|producer', ''],
        'Written & Produced: Ann Lee': ['Ann Lee|writer; Ann Lee|producer', ''],
        'Composed - Ann Lee': ['Ann Lee|composer', ''],
        'Ann Lee - recorded': ['Ann Lee|recording', ''],
        'Ann Lee - mixed, mastered': ['Ann Lee|mix; Ann Lee|mastering', ''],
        'Ann Lee: mixed, mastered': ['Ann Lee|mix; Ann Lee|mastering', ''],
        'Ann Lee (recorded, mixed)': ['Ann Lee|recording; Ann Lee|mix', ''],
        'Ann Lee - produced and mixed': ['Ann Lee|producer; Ann Lee|mix', ''],
        'Ann Lee - words': ['Ann Lee|lyricist', ''],
        'Published: Nordlicht Music': ['', 'Nordlicht Music|Published By'],
        'Track 1: Ann Lee - recorded': ['Ann Lee|recording(1)', ''],
        'Recorded: June 2019': ['', ''],
        'Recorded: Studio Nord': ['', 'Studio Nord|Recorded At'],
        'Written: Berlin, 2019': ['', ''],
        'Composed: Spring 2020': ['', ''],
        'Alpha - composed': ['', ''],
        'Played: Alpha': ['', ''],
        # C
        'Musik und Arrangement: Ann Lee': ['Ann Lee|composer; Ann Lee|arranger', ''],
        'Musik und Arrangement von Ann Lee': ['Ann Lee|composer; Ann Lee|arranger', ''],
        'Text & Musik von Ann Lee': ['Ann Lee|lyricist; Ann Lee|composer', ''],
        'Alle Musik von Ann Lee, alle Texte von Bo Ek': ['Ann Lee|composer; Bo Ek|lyricist', ''],
        'Música de Ann Lee': ['Ann Lee|composer', ''],
        'Música y arreglos de Ann Lee': ['Ann Lee|composer; Ann Lee|arranger', ''],
        'Musique et arrangements par Ann Lee': ['Ann Lee|composer; Ann Lee|arranger', ''],
        "Paroles et musique d'Ann Lee": ['Ann Lee|lyricist; Ann Lee|composer', ''],
        'Testi e musica di Ann Lee': ['Ann Lee|lyricist; Ann Lee|composer', ''],
        'Letra e música de Ann Lee': ['Ann Lee|lyricist; Ann Lee|composer', ''],
        'Tekst en muziek van Ann Lee': ['Ann Lee|lyricist; Ann Lee|composer', ''],
        'Musikk og tekst: Ann Lee': ['Ann Lee|composer; Ann Lee|lyricist', ''],
        'Text och musik av Ann Lee': ['Ann Lee|lyricist; Ann Lee|composer', ''],
        'Muzyka i słowa: Ann Lee': ['Ann Lee|composer; Ann Lee|lyricist', ''],
        'Aufnahme und Mix von Ann Lee': ['Ann Lee|recording; Ann Lee|mix', ''],
        # D
        'Musik und Text: Ann Lee': ['Ann Lee|composer; Ann Lee|lyricist', ''],
        'Music and text by Ann Lee': ['Ann Lee|composer; Ann Lee|lyricist', ''],
        'Music: Ann Lee, Text: Bo Ek': ['Ann Lee|composer; Bo Ek|lyricist', ''],
        'Music by Ann Lee, text by Bo Ek': ['Ann Lee|composer; Bo Ek|lyricist', ''],
        'Ann Lee (music), Bo Ek (text)': ['Ann Lee|composer; Bo Ek|lyricist', ''],
        'Ann Lee - text, music, vocals': ['Ann Lee|lyricist; Ann Lee|composer; Ann Lee|vocal', ''],
        'Text by Ann Lee': ['Ann Lee|?', ''],
        'Texte von Ann Lee': ['Ann Lee|lyricist', ''],
        'Text and photos by Bo Ek, music by Ann Lee': ['Bo Ek|?; Bo Ek|photography; Ann Lee|composer', ''],
        'Photo: Ann Lee, Text: Bo Ek': ['Ann Lee|photography; Bo Ek|?', ''],
        # E
        'Improvised and recorded by Ann Lee': ['Ann Lee|recording; Ann Lee|performer', ''],
        'Improvised & recorded by Ann Lee at Studio Nord in June 2019': ['Ann Lee|recording; Ann Lee|performer', 'Studio Nord|Recorded At'],
        'Improvised and recorded by Ann Lee, mixed by Bo Ek': ['Ann Lee|recording; Bo Ek|mix; Ann Lee|performer', ''],
        'Improvised and recorded in Berlin by Ann Lee': ['Ann Lee|recording; Ann Lee|performer', 'Berlin|Recorded In'],
        'Improvisiert und aufgenommen von Ann Lee': ['Ann Lee|recording; Ann Lee|performer', ''],
        'Improvisado y grabado por Ann Lee': ['Ann Lee|recording; Ann Lee|performer', ''],
        'Improvisé et enregistré par Ann Lee': ['Ann Lee|recording; Ann Lee|performer', ''],
        'Improvised and recorded at Studio Nord': ['', 'Studio Nord|Recorded At'],
        'Improvised by Ann Lee': ['Ann Lee|composer', ''],
        # F
        **{t: ['Ann Lee|producer+co', ''] for t in ('Co-production by Ann Lee', 'Co-production: Ann Lee', 'Coproduction by Ann Lee', 'Ann Lee - co-production', 'In co-production with Ann Lee',
                                                    'Koproduktion: Ann Lee', 'Coproducción de Ann Lee', 'Coproduction : Ann Lee', 'Co-produced by Ann Lee')},
        'Co-production by Ann Lee and Bo Ek': ['Ann Lee|producer+co; Bo Ek|producer+co', ''],
        'Ann Lee: guitar, co-production': ['Ann Lee|instrument; Ann Lee|producer+co', ''],
        **{t: ['', '', 0, 'labels'] for t in ('This album is a co-production between Nordlicht Records and Blue Barn', 'Co-production by Nordlicht Records', 'In co-production with Nordlicht Records',
                                              'Eine Koproduktion von Nordlicht Records und Blue Barn', 'Una coproducción de Nordlicht Records y Blue Barn')},
        'A Nordlicht / Blue Barn co-production': ['', '', 0, 'labelInfo'],
        'Executive production by Ann Lee': ['Ann Lee|producer+executive', ''],
        'Producción ejecutiva: Ann Lee': ['Ann Lee|producer+executive', ''],
        'Production by Ann Lee': ['Ann Lee|producer', ''],
        # G
        **{t: ['Ann Lee|sound effects', ''] for t in ('Sound design by Ann Lee', 'Sound design: Ann Lee', 'Sound designed by Ann Lee', 'Sounddesign von Ann Lee', 'Diseño de sonido: Ann Lee')},
        **{t: ['Ann Lee|misc', ''] for t in ('Stage design by Ann Lee', 'Lighting design by Ann Lee', 'Costume design: Ann Lee', 'Set design by Ann Lee', 'Bühnenbild: Ann Lee', 'Vestuario: Ann Lee',
                                             'Lichtdesign von Ann Lee', 'Text Editor: Ann Lee')},
        'Set and costume design by Ann Lee': ['Ann Lee|misc; Ann Lee|misc', ''],
        'Sound and lighting design by Ann Lee': ['Ann Lee|sound effects; Ann Lee|misc', ''],
        **{t: ['Ann Lee|design', ''] for t in ('Cover design by Ann Lee', 'Design by Ann Lee', 'Package design by Ann Lee')},
        'Graphic design by Ann Lee': ['Ann Lee|graphic design', ''],
        'Infographic by Ann Lee': ['Ann Lee|graphic design', ''],
        'Infografik von Ann Lee': ['Ann Lee|graphic design', ''],
    }
    got = heads3361_run(list(want))
    if got is None:
        print('Ergebnis: FEHLER [Node]')
        return False
    bad = []
    for k, v in want.items():
        g = got[k]
        if [sorted(x.split('; ')) for x in g[:2]] != [sorted(x.split('; ')) for x in v[:2]] or (len(v) > 2 and (g[2] != v[2] or not g[3].startswith(v[3] + ':'))):
            bad.append((k, g, v))
    for x in bad:
        print('  anders:', *x, sep='\n     ')
    off = heads3361_run(['Mixing: Ann Lee, Mastering: Bo Ek', 'Composed: Ann Lee', 'Music and text by Ann Lee', 'Co-production by Ann Lee', 'Sound design by Ann Lee'],
                        ['S120', 'S076', 'S527', 'S250', 'S004', 'S849'])
    old = [x[:2] for x in (off or {}).values()]
    print('aus:', old)
    results = [not bad, len(want) > 110, old[0][0] == 'Ann Lee|mix' and old[1] == ['', ''] and old[2] == ['Ann Lee|composer; Ann Lee|?', '']]
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_statements3361():
    """Credits Importer 3.361.0 (F-STATEMENTS; rules T029, T054, S120) – in Node, names made up. Several credits in one sentence, joined by a sign or a comma:
    A) ";", "/", "•", "|", "–": every pair of 33 statements in one line gives what the two give alone (a comma: before a new head with a capital).
    B) Lists of names, players and roles stay one: "Design: A, B", "Guitar: A, B (bass)", "A: guitar, vocals", "Photos by A / B"."""
    results = []
    for sep in ('; ', ' / ', ' • ', ' | ', ' – ', ', '):
        bad, n = sentences3360_pairs(sep)
        print(f'[{sep}]', n, 'anders:', len(bad), bad[:3])
        results.append(not bad and n > 1000)
    want = {
        'Design: Ann Lee, Bo Ek, Cam Fox': ['Ann Lee|Design; Bo Ek|Design; Cam Fox|Design', ''],
        'Ann Lee: guitar, vocals, bass': ['Ann Lee|guitar; Ann Lee|vocals; Ann Lee|bass', ''],
        'Photos by Ann Lee / Bo Ek': ['Ann Lee|Photos By; Bo Ek|Photos By', ''],
        'Recorded at Studio Nord, Berlin, Germany': ['', 'Studio Nord (Berlin)|Recorded At'],
        'Mixed by Ann Lee, Bo Ek, Cam Fox': ['Ann Lee|Mixed By; Bo Ek|Mixed By; Cam Fox|Mixed By', ''],
        'Produced by Ann Lee, Engineer: Bo Ek, Guitar: Cam Fox, Dee Gray': ['Ann Lee|Produced By; Bo Ek|Engineer; Cam Fox|Guitar; Dee Gray|Guitar', ''],
    }
    got = nametail3359_run(list(want)) or {}
    odd = [(k, got.get(k), v) for k, v in want.items() if (got.get(k) or [])[:2] != v]
    for b in odd:
        print('  anders:', *b, sep='\n     ')
    results.append(not odd and bool(got))
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


PARTS3362_JS = HEADS3361_JS.replace("return [(q.types || [])[0] || '?', ...(q.flags || [])].join('+'); }).join('&');",
                                    "return [[(q.types || [])[0] || '?', ...(q.flags || [])].join('+'), x.guess ? 'asks' : q.credit || ''].filter(Boolean).join('/'); }).join('&');")


def parts3362_run(texts, off=()):
    out = subprocess.run(['node', '-e', PARTS3362_JS, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(texts), json.dumps(list(off))], capture_output=True, text=True)
    if out.returncode:
        print(out.stderr[-1500:])
        return None
    return dict(zip(texts, json.loads(out.stdout)))


def case_parts3362():
    """Credits Importer 3.362.0 (collected items F-PARTCREDIT, F-WORDEACH, F-DEDLISTED, F-DAYSLASH, F-DECADETRACKS; decided 2026-12-23) – in Node, names made up.
    A) F-PARTCREDIT (S894, S277, S376, R068): a part of the cover before a role of the artwork – credited with the whole designation, as written; alone "front cover"; several
       parts one role; in brackets behind the role; after a ©; German, Spanish, French, Italian. What stays: "Booklet: X" the booklet editor, "Cover: X", "Cover art",
       "Cover design", "CD artwork" (the medium), "Cover and layout", "Cover, booklet photography", "Cover and liner notes" two roles each.
    B) S064: "Photo © 2019 X" the photographer, no © of the release; "Design by X © 2019 Y Records" its ©.
    C) F-WORDEACH (S479, S212, S051): each unknown word of a list on its own – asked as an instrument, a name of fantasy left out, the rest named; before the name and in lists of
       brackets too; a word alone not recognized; towns in a list named, not asked.
    D) F-DEDLISTED (S197, S097, S721): a line that says a dedication and nothing else is left out as such, in the languages of the texts; "For Booking Contact", "For my mother",
       "Per Olov Ek", "Guitar for X" stay listed.
    E) F-DATELINE (S858, D051): lines that only say when are not "not recognized".
    F) F-DAYSLASH (D013) and the decades (D051) in findDates.
    G) The rules off: as 3.361.0 for one line of each."""
    P, A, L = 'photography', 'artwork', 'illustration'
    want = {
        # A
        **{f'{w} by Ann Lee': [f'Ann Lee|{t}/{w[:1].lower() if w[:2] not in ("CD", "LP") else w[:1]}{w[1:]}', '', 0, ''] for w, t in (
            ('Inside cover photography', P), ('Inside cover photo', P), ('Front cover photo', P), ('Back cover photography', P), ('Booklet photography', P), ('Cover photography', P), ('Cover photo', P),
            ('Front cover', A), ('Back cover', A), ('Front cover art', A), ('Back cover art', A), ('CD front cover', A), ('Liner photo', P), ('Tray photo', P), ('Band photo', P), ('Live photos', P),
            ('Studio photos', P), ('Press photo', P), ('Portrait photo', P), ('Label art', A), ('Cover image', A), ('Cover art', A), ('Cover painting', L), ('Cover design', 'design'), ('Front cover design', 'design'),
            ('Cover & inner page illustration', L), ('Cover and booklet illustrations', L), ('Front and back cover', A), ('Front, back and inside cover photos', P), ('Sleeve booklet photography', P),
            ('Cover and booklet design', 'design'), ('CD booklet photos', P))},
        **{f'{w}: Ann Lee': [f'Ann Lee|{t}/{w.lower()}', '', 0, ''] for w, t in (('Front cover art', A), ('Back cover', A), ('Inside cover', A), ('Liner photos', P), ('Gatefold photo', P), ('Front and back cover', A))},
        'Ann Lee: front cover photo': ['Ann Lee|photography/front cover photo', '', 0, ''],
        'Ann Lee - inside cover photography': ['Ann Lee|photography/inside cover photography', '', 0, ''],
        'Front cover photo: Ann Lee / Back cover photo: Bo Ek': ['Ann Lee|photography/front cover photo; Bo Ek|photography/back cover photo', '', 0, ''],
        'Photography (booklet) by Ann Lee': ['Ann Lee|photography/booklet photography', '', 0, ''],
        'Photography (booklet): Ann Lee': ['Ann Lee|photography/booklet photography', '', 0, ''],
        'Photos (inside) by Ann Lee': ['Ann Lee|photography/inside photos', '', 0, ''],
        'Photography (front & back) by Ann Lee': ['Ann Lee|photography/front & back photography', '', 0, ''],
        'Fotos (Booklet): Ann Lee': ['Ann Lee|photography/booklet photos', '', 0, ''],
        **{f'{w}: Ann Lee': ['Ann Lee|photography/cover photo', '', 0, ''] for w in ('Titelfoto', 'Umschlagfoto', 'Foto de portada', 'Photo de couverture', 'Foto di copertina', 'Foto da capa')},
        'Coverfoto von Ann Lee': ['Ann Lee|photography/cover photo', '', 0, ''],
        'Bandfoto: Ann Lee': ['Ann Lee|photography/band photo', '', 0, ''],
        'Foto da capa por Ann Lee': ['Ann Lee|photography/cover photo', '', 0, ''],
        'Contraportada: Ann Lee': ['Ann Lee|artwork/back cover', '', 0, ''],
        'Layout, front and back cover: Ann Lee': ['Ann Lee|design; Ann Lee|artwork/front and back cover', '', 0, ''],
        'Booklet: Ann Lee': ['Ann Lee|booklet editor', '', 0, ''],
        'Cover: Ann Lee': ['Ann Lee|artwork/cover', '', 0, ''],
        'CD artwork by Ann Lee': ['Ann Lee|artwork', '', 0, ''],
        'LP photos by Ann Lee': ['Ann Lee|photography', '', 0, ''],
        'Cover and layout by Ann Lee': ['Ann Lee|artwork/cover; Ann Lee|design', '', 0, ''],
        'Cover, booklet photography by Ann Lee': ['Ann Lee|artwork/cover; Ann Lee|photography/booklet photography', '', 0, ''],
        'Cover and liner notes by Ann Lee': ['Ann Lee|artwork/cover; Ann Lee|liner notes', '', 0, ''],
        'Photography (Berlin) by Ann Lee': ['', '', 1, ''],
        # B
        'Photo © 2019 Ann Lee': ['Ann Lee|photography', '', 0, ''],
        'Front cover photo © Ann Lee': ['Ann Lee|photography/front cover photo', '', 0, ''],
        'Booklet photos © 2019 Ann Lee, used with permission': ['Ann Lee|photography/booklet photos', '', 0, 'permission:used with permission'],
        'Design by Bo Ek © 2019 Nordlicht Records': ['Bo Ek|design', 'Nordlicht Records|Copyright (c)', 0, ''],
        '℗ 2019 Nordlicht Records © 2020 Blue Barn': ['', 'Nordlicht Records|Phonographic Copyright (p); Blue Barn|Copyright (c)', 0, ''],
        # C
        'Ann Lee: guitar, zorbaphone, speed guru': ['Ann Lee|instrument; Ann Lee|instrument/asks', '', 0, 'fantasy:speed guru (Ann Lee: guitar, zorbaphone, speed guru)'],
        'Ann Lee (guitar, zorbaphone, speed guru)': ['Ann Lee|instrument; Ann Lee|instrument/asks', '', 0, 'fantasy:speed guru (Ann Lee (guitar, zorbaphone, speed guru))'],
        'Ann Lee: guitar, zorbaphone, wobblehorn': ['Ann Lee|instrument; Ann Lee|instrument/asks; Ann Lee|instrument/asks', '', 0, ''],
        'Ann Lee (guitar, zorbaphone), Bo Ek (drums, speed guru)': ['Ann Lee|instrument; Ann Lee|instrument/asks; Bo Ek|instrument', '', 0, 'fantasy:speed guru (Bo Ek)'],
        'Guitar, bass, zorbaphone: Ann Lee': ['Ann Lee|instrument; Ann Lee|instrument; Ann Lee|instrument/asks', '', 0, ''],
        'Guitar, bass, zorbaphone by Ann Lee': ['Ann Lee|instrument; Ann Lee|instrument; Ann Lee|instrument/asks', '', 0, ''],
        'Produced, mixed, dreamed by Ann Lee': ['Ann Lee|producer; Ann Lee|mix', '', 1, ''],
        'Guitar, Berlin, Hamburg: Ann Lee': ['Ann Lee|instrument', '', 1, ''],
        'Ann Lee: guitar, Berlin, Hamburg': ['Ann Lee|instrument', '', 1, ''],
        'Ann Lee: guitar, zorbaphone': ['Ann Lee|instrument; Ann Lee|instrument/asks', '', 0, ''],
        'Ann Lee: guitar, speed guru': ['Ann Lee|instrument', '', 0, 'fantasy:speed guru (Ann Lee)'],
        'Ann Lee: zorbaphone': ['', '', 1, ''],
        'Ann Lee - zorbaphone': ['', '', 1, ''],
        'Guitar, bass by Ann Lee and Bo Ek': ['Ann Lee|instrument; Ann Lee|instrument; Bo Ek|instrument; Bo Ek|instrument', '', 0, ''],
        # D
        **{t: ['', '', 0, f'dedication:{t}'] for t in ('For Ann Lee', 'Written for Ann Lee', 'Composed for Ann Lee', 'For Ann Lee and Bo Ek', 'Für Ann Lee', 'Pour Ann Lee', 'Para Ann Lee', 'Dla Ann Lee',
                                                       'Compuesto para Ann Lee', 'Écrit pour Ann Lee', 'Scritto per Ann Lee', 'This album is dedicated to Ann Lee and Bo Ek.', 'For Ann Lee (1950–2019)',
                                                       'Dedicated to Ann Lee', 'In memory of Ann Lee')},
        **{t: ['', '', 1, ''] for t in ('For my mother', 'For Booking Contact', 'For Sale', 'For Promotional Use Only', 'Per Olov Ek', 'Guitar for Ann Lee', 'Composed for string quartet', 'Recorded for Ann Lee')},
        # E
        **{t: ['', '', 0, ''] for t in ('Recorded June 2019', 'Aufgenommen im Mai 2018', 'Mixed in the late 1990s', 'Track 2 recorded in the late 1970s', 'Enregistré en juin 2019')},
        'Recorded with love': ['', '', 1, ''],
    }
    got = parts3362_run(list(want))
    if got is None:
        print('Ergebnis: FEHLER [Node]')
        return False
    # (what the switched-off © of a company or a town says is not the point here: the whole line must be equal)
    bad = [(k, got[k], v) for k, v in want.items() if got[k] != v]
    for x in bad:
        print('  anders:', *x, sep='\n     ')
    off = parts3362_run(['Front cover photo by Ann Lee', 'Ann Lee: guitar, zorbaphone, speed guru', 'Guitar, bass, zorbaphone: Ann Lee', 'For Ann Lee'], ['S894', 'S479', 'S197'])
    old = [x[:3] for x in (off or {}).values()]
    print('aus:', old)
    node = r"""
global.localStorage = { getItem: () => null, setItem() {}, removeItem() {}, key: () => null, length: 0 };
const m = require(process.argv[1]);
const f = (d) => (d ? [d.year, d.month, d.day].filter(Boolean).join('-') : '');
console.log(JSON.stringify(JSON.parse(process.argv[2]).map((t) => m.findDates(t).map((x) => { const v = x.value || x; return x.multi ? x.multi.map((y) => f(y.begin || y) + (y.end && f(y.end) !== f(y.begin) ? '…' + f(y.end) : '')).join(',')
  : f(v.begin) + (v.end && f(v.end) !== f(v.begin) ? '…' + f(v.end) : ''); }).join(' | '))));"""
    dates = {'Recorded 16./17./18. Juni 2018': '2018-6-16,2018-6-17,2018-6-18', 'June 16/17/18/19 2018': '2018-6-16,2018-6-17,2018-6-18,2018-6-19', '16+17+18 June 2018': '2018-6-16,2018-6-17,2018-6-18',
             'June 16/17 2018': '2018-6-16,2018-6-17',
             '16/18/21 June 2018': '2018-6-16,2018-6-18,2018-6-21', '5/6/2018': '2018-6-5', '2020/2021': '2020…2021', 'in the late 1970s': '1970…1979', 'negli anni settanta': '1970…1979', 'nos anos 70': '1970…1979',
             'jaren zeventig': '1970…1979', 'på 1970-tallet': '1970…1979'}
    out = subprocess.run(['node', '-e', node, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), json.dumps(list(dates))], capture_output=True, text=True)
    d = dict(zip(dates, json.loads(out.stdout))) if not out.returncode else {}
    for k in dates:
        print('  ', k, '→', d.get(k))
    results = [not bad, len(want) > 110, d == dates,
               'front cover photo' not in old[0][0] and old[1][2] == 1 and old[2][0] == 'Ann Lee|instrument' and old[3][2] == 1]
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


FORMS3364_JS = HEADS3361_JS.replace('|saxophone|synth', '|saxophone|violin|synth').replace("console.log(JSON.stringify(JSON.parse(process.argv[2]).map(", "console.log(JSON.stringify(JSON.parse(require('fs').readFileSync(process.argv[2], 'utf8')).map(")
# (everything the reader knows of a line, for silentloss3364: names, notes at the entry, places, what is left out or not recognized)
ALL3364_JS = FORMS3364_JS[:FORMS3364_JS.index("const ty = (x) =>")] + """return [JSON.stringify([r.credits.map((c) => [c.who.name, c.who.rawName, c.role, c.credited, c.aka, c.affil, c.roleCredit]), r.companies.map((c) => [c.who.name, c.who.area, c.role, c.affilOf]),
    r.unrecognized, r.ignored, r.covers, r.series, r.trackGuests, r.events, r.festivals].map((x) => x || []))];
})));"""

ROLES3364 = [  # (before "by", the noun, MusicBrainz's type)
    ('Mixed', 'Mixing', 'mix'), ('Mastered', 'Mastering', 'mastering'), ('Recorded', 'Recording', 'recording'), ('Produced', 'Producer', 'producer'), ('Engineered', 'Engineer', 'engineer'),
    ('Edited', 'Editing', 'editor'), ('Remixed', 'Remix', 'remixer'), ('Programmed', 'Programming', 'programming'), ('Lacquer cut', 'Lacquer cut', 'lacquer cut'), ('Co-produced', 'Co-producer', 'producer+co'),
    ('Executive production', 'Executive producer', 'producer+executive'), ('Additional production', 'Additional production', 'producer+additional'), ('Composed', 'Composer', 'composer'), ('Music', 'Music', 'composer'),
    ('Written', 'Writer', 'writer'), ('Arranged', 'Arranger', 'arranger'), ('Lyrics', 'Lyrics', 'lyricist'), ('Words', 'Words', 'lyricist'), ('Translated', 'Translation', 'translator'),
    ('Conducted', 'Conductor', 'conductor'), ('Guitar', 'Guitar', 'instrument'), ('Vocals', 'Vocals', 'vocal'), ('Photography', 'Photography', 'photography'), ('Photos', 'Photos', 'photography'),
    ('Front cover photo', 'Front cover photo', 'photography'), ('Design', 'Design', 'design'), ('Layout', 'Layout', 'design'), ('Artwork', 'Artwork', 'artwork'), ('Cover', 'Cover', 'artwork'),
    ('Illustration', 'Illustration', 'illustration'), ('Liner notes', 'Liner notes', 'liner notes'), ('Sound design', 'Sound design', 'sound effects'), ('Stage design', 'Stage design', 'misc')]
TAILS3364 = {'': '', 'town': ', Berlin', 'town, country': ', Berlin, Germany', 'country': ', Germany', 'studio': ', Tonstudio Nord', 'at studio': ' at Tonstudio Nord', 'in town': ' in Oslo', 'in town, country': ' in Oslo, Norway', 'label': ' for Nordlicht Records',
             'tracks': ' (tracks 1, 3)', 'date': ', March 2019', 'year': ' 2019', 'two': ' and Bo Ek', '(town)': ' (Berlin)', '(town, country)': ' (Berlin, Germany)', '(studio)': ' (Tonstudio Nord)', '(year)': ' (2019)'}
FORMS3364 = {'by': '{b} by {x}', 'by colon': '{b} by: {x}', 'colon': '{n}: {x}', 'dash': '{n} - {x}', 'en dash': '{n} – {x}', 'next to': '{n} {x}'}
AFTER3364 = {'name colon': '{x}: {l}', 'name dash': '{x} - {l}', 'name bracket': '{x} ({l})'}
LANGS3364 = {  # ("by", "and", "at a studio", the country, a date, tracks, "in"; what was done, the noun, MusicBrainz's type)
    'de': ('von', 'und', 'im Tonstudio Nord', 'Deutschland', 'März 2019', 'Titel 1, 3', 'in', [
        ('Gemischt', 'Mischung', 'mix'), ('Gemastert', 'Mastering', 'mastering'), ('Aufgenommen', 'Aufnahme', 'recording'), ('Produziert', 'Produzent', 'producer'),
        ('Komponiert', 'Komponist', 'composer'), ('Musik', 'Musik', 'composer'), ('Texte', 'Texte', 'lyricist'), ('Arrangiert', 'Arrangement', 'arranger'), ('Fotos', 'Fotos', 'photography'),
        ('Gestaltung', 'Gestaltung', 'design'), ('Cover', 'Cover', 'artwork')]),
    'es': ('por', 'y', 'en Estudio Norte', 'España', 'marzo de 2019', 'temas 1, 3', 'en', [
        ('Mezclado', 'Mezcla', 'mix'), ('Masterizado', 'Masterización', 'mastering'), ('Grabado', 'Grabación', 'recording'), ('Producido', 'Producción', 'producer'),
        ('Compuesto', 'Compositor', 'composer'), ('Música', 'Música', 'composer'), ('Letra', 'Letra', 'lyricist'), ('Arreglos', 'Arreglos', 'arranger'), ('Fotografía', 'Fotografía', 'photography'),
        ('Diseño', 'Diseño', 'design'), ('Portada', 'Portada', 'artwork')]),
    'fr': ('par', 'et', 'au Studio Nord', 'France', 'mars 2019', 'titres 1, 3', 'à', [
        ('Mixé', 'Mixage', 'mix'), ('Masterisé', 'Mastering', 'mastering'), ('Enregistré', 'Enregistrement', 'recording'), ('Produit', 'Production', 'producer'),
        ('Composé', 'Compositeur', 'composer'), ('Musique', 'Musique', 'composer'), ('Paroles', 'Paroles', 'lyricist'), ('Arrangements', 'Arrangements', 'arranger'),
        ('Photos', 'Photos', 'photography'), ('Conception graphique', 'Conception graphique', 'graphic design'), ('Pochette', 'Pochette', 'artwork')]),
    'it': ('da', 'e', 'allo Studio Nord', 'Italia', 'marzo 2019', 'brani 1, 3', 'a', [
        ('Mixato', 'Missaggio', 'mix'), ('Masterizzato', 'Mastering', 'mastering'), ('Registrato', 'Registrazione', 'recording'), ('Prodotto', 'Produzione', 'producer'),
        ('Composto', 'Compositore', 'composer'), ('Musica', 'Musica', 'composer'), ('Testi', 'Testi', 'lyricist'), ('Arrangiato', 'Arrangiamenti', 'arranger'),
        ('Fotografie', 'Fotografie', 'photography'), ('Grafica', 'Grafica', 'graphic design'), ('Copertina', 'Copertina', 'artwork')]),
    'pt': ('por', 'e', 'no Estúdio Norte', 'Portugal', 'março de 2019', 'faixas 1, 3', 'em', [
        ('Misturado', 'Mistura', 'mix'), ('Masterizado', 'Masterização', 'mastering'), ('Gravado', 'Gravação', 'recording'), ('Produzido', 'Produção', 'producer'),
        ('Composto', 'Compositor', 'composer'), ('Música', 'Música', 'composer'), ('Letras', 'Letras', 'lyricist'), ('Arranjos', 'Arranjos', 'arranger'), ('Fotografia', 'Fotografia', 'photography'),
        ('Design gráfico', 'Design gráfico', 'graphic design'), ('Capa', 'Capa', 'artwork')]),
    'nl': ('door', 'en', 'in Studio Noord', 'Nederland', 'maart 2019', 'nummers 1, 3', 'in', [
        ('Gemixt', 'Mix', 'mix'), ('Gemasterd', 'Mastering', 'mastering'), ('Opgenomen', 'Opname', 'recording'), ('Geproduceerd', 'Productie', 'producer'), ('Gecomponeerd', 'Componist', 'composer'),
        ('Muziek', 'Muziek', 'composer'), ('Teksten', 'Teksten', 'lyricist'), ('Gearrangeerd', 'Arrangementen', 'arranger'), ('Fotografie', 'Fotografie', 'photography'),
        ('Ontwerp', 'Ontwerp', 'design'), ('Hoes', 'Hoes', 'artwork')]),
}
# what is read otherwise on purpose: the rule and why
MEANT3364 = {
    'town': ('S849', 'a town alone after a comma, behind work that is none of a studio nor of the artwork: "Ann Lee, Berlin" may be two names ("Moby, Ozzy") – both stay names'),
    'maker': ('S303', '"Guitar Ann Lee (2019)": the maker of an instrument and its year, in a booklet'),
}
STUDIO3364 = {'mix', 'mastering', 'recording', 'producer', 'engineer', 'editor', 'remixer', 'programming', 'lacquer cut', 'producer+co', 'producer+executive', 'producer+additional', 'arranger'}
ART3364 = {'photography', 'design', 'artwork', 'illustration'}


def forms3364_cases():
    """(role, form, tail) → (the line, MusicBrainz's type)."""
    cases = {}
    for b, n, t in ROLES3364:
        low = n[0].lower() + n[1:]
        for f, fm in FORMS3364.items():
            say = lambda x: fm.format(b=b, n=n, x=x)  # noqa: E731
            for k, tail in TAILS3364.items():
                cases[(n, f, k)] = (say('Ann Lee' + tail), t)
            for k in ('', 'town, country', 'studio', 'date'):
                cases[(n, f, 'tracks before, ' + k)] = ('Tracks 1, 3: ' + say('Ann Lee' + TAILS3364[k]), t)
                if k:
                    cases[(n, f, 'tracks at the name, ' + k)] = (say('Ann Lee (tracks 1, 3)' + TAILS3364[k]), t)
        for f, fm in AFTER3364.items():
            cases[(n, f, '')] = (fm.format(x='Ann Lee', l=low), t)
            cases[(n, f, 'tracks before, ')] = ('Tracks 1, 3: ' + fm.format(x='Ann Lee', l=low), t)
    return cases


def langs3364_cases():
    """(language, noun, form, tail) → (the line, MusicBrainz's type)."""
    cases = {}
    for lg, (by, an, at, co, da, tr, inn, roles) in LANGS3364.items():
        forms = {'by': '{b} ' + by + ' {x}', 'colon': '{n}: {x}', 'dash': '{n} - {x}', 'en dash': '{n} – {x}', 'next to': '{n} {x}'}
        tails = {'': '', 'town, country': f', Berlin, {co}', 'country': f', {co}', 'studio': ', ' + at.split(' ', 1)[1], 'at studio': ' ' + at, 'in town': f' {inn} Oslo', 'tracks': f' ({tr})', 'date': f', {da}', 'year': ' 2019',
                 'two': f' {an} Bo Ek', '(town)': ' (Berlin)', '(town, country)': f' (Berlin, {co})'}
        for b, n, t in roles:
            for f, fm in forms.items():
                for k, tail in tails.items():
                    cases[(lg, n, f, k)] = (fm.format(b=b, n=n, x='Ann Lee' + tail), t)
    return cases


def forms3364_run(js, texts, off=()):
    """The reading of each line (the lines go over a file: there are thousands)."""
    with tempfile.NamedTemporaryFile('w', suffix='.json', encoding='utf-8', delete=False) as f:
        json.dump(texts, f)
    try:
        out = subprocess.run(['node', '-e', js, str(H.ROOT / 'mb-vibecode-credits-importer.user.js'), f.name, json.dumps(list(off))], capture_output=True, text=True)
    finally:
        os.unlink(f.name)
    if out.returncode:
        print(out.stderr[-1500:])
        return None
    return json.loads(out.stdout)


def case_formmatrix3364():
    """Credits Importer 3.364.0 (collected item F-FORMMATRIX; decided 2026-12-23; rules S849, S262, S735, S349, S420, S422, S417, S053, T025, S277, S303, S633) – in Node, names made up.
    A) 33 roles, each in six forms ("by", "by:", ":", "-", "–", the name next to the role) with what may stand after the name (a town, a country, a studio, "at", "for", tracks,
       a date, a year, a second name; in brackets too), with tracks before the line, and behind the name (":", "-", brackets): every line names the person with the role and
       its tracks and nobody else. What is meant to be read otherwise is in MEANT3364 with its rule; a line there that is read like the others fails too.
       What stands behind the name – place, town, company, what is left out – is the same in each form as behind "by".
    B) What the forms show besides: the town of a studio's work "mixed in", a studio "mixed at"; a photographer's town and studio left out with their reason; a place nothing takes named.
    C) Neighbours: "Mastering Studio Nord, Berlin" mastered at; "Music Hall Nord" no composer; "Guitar X, vocals" both roles; "Music X, Lyrics Y"; "im", "en" before a studio;
       "Written: Berlin, 2019" no writer; "Photos: X (Portrait Y)" keeps its credit.
    D) S849 off: "Producer: X, Berlin, Germany" as 3.363.0 – three producers.
    E) The same in German, Spanish, French, Italian, Portuguese and Dutch: eleven roles each, five forms, twelve tails ("von", "por" …; "im Tonstudio", "no Estúdio"; "e", "en" for "and";
       "(Titel 1, 3)"); nothing of a line lost. Neighbours: "Grabación: X en Buenos Aires" a town; "João Costa e Silva" one person; "Komponist X lebt in Berlin …" no credit."""
    cases = forms3364_cases()
    got = forms3364_run(FORMS3364_JS, [c[0] for c in cases.values()])
    if got is None:
        print('Ergebnis: FEHLER [Node]')
        return False
    bad, meant, stale = [], 0, []
    for ((n, f, k), (text, t)), g in zip(cases.items(), got):
        want = f'Ann Lee|{t}' + ('(1,3)' if k.startswith('tracks') else '') + (f'; Bo Ek|{t}' if k == 'two' else '')
        why = 'town' if k == 'town' and t not in STUDIO3364 and t not in ART3364 and not n.endswith('design') else 'maker' if (n, f, k) == ('Guitar', 'next to', '(year)') else ''
        if why:
            meant += 1
            if g[0] == want:
                stale.append((text, MEANT3364[why][0]))
        elif g[0] != want:
            bad.append((text, g, want))
    print('A)', len(cases), 'lines;', len(bad), 'read otherwise;', meant, 'meant so,', len(stale), 'of them read like the others')
    for x in bad[:25]:
        print('   ', x)
    print('   ', stale[:5])
    results = [len(cases) > 4500 and not bad and not stale]
    read = dict(zip(cases, got))
    other = []
    for (n, f, k), g in read.items():
        if f in AFTER3364 or f == 'by' or k == '(town)' or (n == 'Engineer' and 'studio' in k) or (n == 'Lacquer cut' and k.startswith('in town')) or (n, f, k) == ('Guitar', 'next to', '(year)'):
            continue  # (one name in brackets: S262; "Engineer: X, Studio Y" – recorded there, S862; the town of "Lacquer cut by X in Oslo" is not read)
        ref = read[(n, 'by', k)]
        if [ref[1], ref[2] > 0, ref[3]] != [g[1], g[2] > 0, g[3]]:
            other.append((cases[(n, f, k)][0], g[1:], ref[1:]))
    print('   places and what is left out, other than behind "by":', len(other), other[:12])
    results.append(not other)
    want = {
        'Mixing: Ann Lee, Berlin, Germany': ['Ann Lee|mix', 'Berlin (Germany)|Mixed In', 0, ''],
        'Mixing Ann Lee, Berlin': ['Ann Lee|mix', 'Berlin|Mixed In', 0, ''],
        'Mixing: Ann Lee (Berlin)': ['Ann Lee|mix', 'Berlin|Mixed At', 0, ''],  # (one name in brackets: its kind – place, label, artist name – in the dashboard, S262)
        'Mixing – Ann Lee, Tonstudio Nord, Berlin': ['Ann Lee|mix', 'Tonstudio Nord (Berlin)|Mixed At', 0, ''],
        'Mixing Ann Lee at Tonstudio Nord': ['Ann Lee|mix', 'Tonstudio Nord|Mixed At', 0, ''],
        'Tracks 1, 3: Mixing: Tonstudio Nord, Berlin': ['', 'Tonstudio Nord (Berlin)|Mixed At', 0, ''],
        'Photography: Ann Lee, Berlin': ['Ann Lee|photography', '', 0, 'origin:Berlin'],
        'Photos: Ann Lee (Berlin, Germany)': ['Ann Lee|photography', '', 0, 'origin:Berlin, Germany'],
        'Lyrics by Ann Lee, Tonstudio Nord': ['Ann Lee|lyricist', '', 0, 'studioOf:Tonstudio Nord'],
        'Composed by Ann Lee at Tonstudio Nord': ['Ann Lee|composer', '', 1, ''],
        'Design by Ann Lee (tracks 1, 3), Studio Nord': ['Ann Lee|design(1,3)', 'Studio Nord|Designed By|held', 0, ''],
    }
    near = {
        'Mastering Studio Nord, Berlin': ['', 'Studio Nord (Berlin)|Mastered At', 0, ''],
        'Music Hall Nord': ['', '', 1, ''],
        'Music Hall Nord, Berlin': ['', '', 1, ''],
        'Guitar Ann Lee, vocals': ['Ann Lee|instrument; Ann Lee|vocal', '', 0, ''],
        'Guitar Ann Lee, Bo Ek': ['Ann Lee|instrument; Bo Ek|instrument', '', 0, ''],
        'Music Ann Lee, Lyrics Bo Ek': ['Ann Lee|composer; Bo Ek|lyricist', '', 0, ''],
        'Guitar Ann Lee, Bass Bo Ek, Drums Cam Fox': ['Ann Lee|instrument; Bo Ek|instrument; Cam Fox|instrument', '', 0, ''],
        'Mastering: Ann Lee im Tonstudio Nord': ['Ann Lee|mastering', 'Tonstudio Nord|Mastered At', 0, ''],
        'Mezcla: Ann Lee en Estudio Norte': ['Ann Lee|mix', 'Estudio Norte|Mixed At', 0, ''],
        'Mixed by Ann Lee in Tonstudio Nord': ['Ann Lee|mix', 'Tonstudio Nord|Mixed At', 0, ''],
        'Mixed by Ann Lee in Berlin': ['Ann Lee|mix', 'Berlin|Mixed In', 0, ''],
        'Written: Berlin, 2019': ['', '', 1, ''],
        'Design: Studio Nord, Berlin': ['Studio Nord|design', '', 0, 'origin:Berlin'],  # (until 3.363.0 recorded at Studio Nord)
        'Artwork: Studio Nord': ['Studio Nord|artwork', '', 0, ''],
        'Piano: Teatro Nord, Verona': ['', 'Teatro Nord (Verona)|Recorded At', 0, ''],
        'Toningenieur: Ann Lee, Studio F': ['Ann Lee|sound', 'Studio F|Recorded At', 0, ''],
        'Opptak: mai 2019': ['', '', 0, ''],
        'Pintura: “Sol” de Ann Lee': ['Ann Lee|illustration', '', 0, 'artTitle:“Sol”'],
        'Photos: Ann Lee (Portrait Bo Ek)': ['Ann Lee|photography', '', 0, ''],
        'Cover art: Ann Lee “Alpha Night” 1988': ['', '', 1, ''],
    }
    for mark, w in (('B', want), ('C', near)):
        g = dict(zip(w, forms3364_run(FORMS3364_JS, list(w)) or []))
        wrong = {t: g.get(t) for t in w if g.get(t) is None or g[t][:2] != w[t][:2] or (g[t][2] > 0) != (w[t][2] > 0) or (w[t][3] and g[t][3] != w[t][3])}
        print(f'{mark})', len(w), 'lines, wrong:', wrong)
        results.append(not wrong)
    off = forms3364_run(FORMS3364_JS, ['Producer: Ann Lee, Berlin, Germany'], off=['S849'])
    print('D)', off)
    results.append(bool(off) and off[0][0].count('|producer') == 3)
    lang = langs3364_cases()
    got = forms3364_run(FORMS3364_JS, [c[0] for c in lang.values()]) or []
    bad = []
    for ((lg, n, f, k), (text, t)), g in zip(lang.items(), got):
        want = f'Ann Lee|{t}' + ('(1,3)' if k == 'tracks' else '') + (f'; Bo Ek|{t}' if k == 'two' else '')
        place = {'studio': 'Nor|Noord', 'at studio': 'Nor|Noord', 'town, country': 'Berlin', '(town, country)': 'Berlin', 'in town': 'Oslo'}.get(k, '')
        if g[0] != want or (place and g[2] == 0 and not re.search(place, f'{g[1]} {g[3]}')):
            bad.append((text, g, want))
    near = {'Grabación: Ann Lee en Buenos Aires': 'Ann Lee|recording', 'Voz: João Costa e Silva': 'João Costa e Silva|vocal', 'Komponist Ann Lee lebt in Berlin und schreibt Lieder.': '',
            'Sång: Ann Lee och Bo Ek, Stockholm, Sverige': 'Ann Lee|vocal; Bo Ek|vocal', 'Foto: Ann Lee i Oslo': 'Ann Lee|photography', 'Aufnahme: Tonstudio Nord, Bremen': '', 'Aufnahmen: Jesus-Kirche, Berlin': ''}
    g2 = dict(zip(near, [x[0] for x in forms3364_run(FORMS3364_JS, list(near)) or []]))
    print('E)', len(lang), 'lines;', len(bad), 'read otherwise', bad[:12], {t: g2.get(t) for t in near if g2.get(t) != near[t]})
    results.append(len(got) == len(lang) > 3900 and not bad and g2 == near)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


def case_silentloss3364():
    """Credits Importer 3.364.0 (collected items F-FORMMATRIX, F-WORDEACH; decided 2026-12-23) – nothing said is lost without a word, in Node: every name of a line – a person, a town, a
    country, a studio, a label – is in its reading: an entry, a note at one, left out with its reason, or not recognized.
    A) The lines of formmatrix3364.
    B) Every line of the stored corpora (text_corpus.json, parse_golden_texts.json) alone. No names are: the role and the verb at the start, a title in quotation marks or in
       brackets behind the credit, "All music", the end of a sentence taken for a surname ("X. Text"), codes and headings – those left are in KNOWN with what they are."""
    MONTH = re.compile(r'^(?:January|February|March|April|May|June|July|August|September|October|November|December|Januar|Februar|März|Mai|Juni|Juli|Oktober|Dezember|Spring|Summer|Autumn|Fall|Winter)$', re.I)
    NAME = re.compile(r"\b[A-ZÀ-Þ][\wÀ-ÿ'’-]+(?:\s+(?:de|da|van|von|der|la|le)\s+[A-ZÀ-Þ][\wÀ-ÿ'’-]+|\s+[A-ZÀ-Þ][\wÀ-ÿ'’-]+)*")
    KNOWN = {
        'heading or its name': ['Publishers', 'Rights Societies', 'Linn', 'German', 'II'],
        'a code or the format': ['Maya Recordings DDD', 'MCD', 'CD1', 'CD2', 'Disc'],
        'said of the recording, not of a person': ['No AI', 'All', 'He', 'BIEM'],
        'the verb or the role': ['Recordd', 'Recorded', 'Grabado', 'Aufgenommen', 'Enregistré', 'Registrato', 'Gravado', 'Gemischt', 'Recitation', 'Mixed', 'Special', 'Text', 'Produced', 'Graphic', 'Poetry',
                                 'Cover von Kim Kroll', 'Linernotes von Mia Moll'],
        'a title': ['Walk', 'Faith', 'Stand', 'Me', 'Phenomenology'],
        'whose the picture is ("courtesy of …", cut off since 3.21.0)': ['Albert Irvin Estate'],
        'written otherwise in the reading': ['YUKI KASAI Konzertmeisterin'],
    }
    known = {w for ws in KNOWN.values() for w in ws}

    def lost(texts):
        got = forms3364_run(ALL3364_JS, texts)
        out = []
        for t, g in zip(texts, got or []):
            low = g[0].lower()
            said = re.sub(r"[“\"„«‘][^”\"“»]*?[”\"“»']|‘[^’']*['’]|'[^']*'", ' ', t)  # (titles in quotation marks)
            for m in NAME.finditer(said):
                words = [w for w in m.group(0).split() if not MONTH.match(w)]
                if not words or (not said[:m.start()].strip() and re.match(r'^\s*\S+(?:\s+\S+){0,4}\s*(?:by\b|:|\s[-–]\s)', said) and m.group(0).split()[0] == said.split()[0].rstrip(':')):
                    continue  # (the role at the start)
                nm = ' '.join(words)
                if nm.lower() not in low and not all(re.split(r'-(?=BMI$|ASCAP$|SESAC$)', w)[0].lower() in low for w in words):
                    out.append((nm, t[:110]))
        return out if got is not None else None
    forms = list(dict.fromkeys(c[0] for c in forms3364_cases().values()))
    a = lost(forms)
    print('A)', len(forms), 'lines, lost:', None if a is None else len(a), (a or [])[:12])
    here = os.path.dirname(os.path.abspath(__file__))
    lines = []

    def walk(o):
        if isinstance(o, str):
            lines.extend(x for x in o.split('\n') if 6 < len(x.strip()) < 400)
        else:
            for v in (o.values() if isinstance(o, dict) else o if isinstance(o, list) else []):
                walk(v)
    walk([x['text'] for x in json.load(open(os.path.join(here, 'text_corpus.json'), encoding='utf-8'))['lines']])
    walk([x['text'] for x in json.load(open(os.path.join(here, 'parse_golden_texts.json'), encoding='utf-8'))['texts']])
    lines = list(dict.fromkeys(lines))
    b = lost(lines)
    new = [x for x in b or [] if x[0] not in known]
    print('B)', len(lines), 'lines, lost:', None if b is None else len(b), 'not known:', new[:20])
    results = [a == [], b is not None and not new and len(lines) > 400]
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


ROLENOUNS3364 = {  # MusicBrainz's type → the words of the languages
    'composer': 'Komponist Komponistin Compositor Compositora Compositeur Compositrice Compositore Componist Kompositör Tonsättare Kompozytor',
    'arranger': 'Arrangeur Arrangeurin Arreglista Arrangeuse Arrangiatore Arranjador Arrangör Arrangør Aranżer',
    'lyricist': 'Texter Texterin Textdichter Letrista Parolier Paroliere Tekstschrijver Textförfattare Tekstforfatter',
    'photography': 'Fotograf Fotografin Fotógrafo Photographe Fotografo Fotograaf Zdjęcie',
    'design': 'Designer Gestalter Gestaltung Diseñador Vormgever Ontwerper Formgivare Maquetación Covergestaltung Omslagsdesign',
    'graphic design': 'Grafiker Grafikerin Grafikdesigner Graphiste Grafico',
    'illustration': 'Illustrator Illustratorin Illustrationen Zeichnung Zeichnungen Ilustrador Ilustraciones Dibujos Illustrateur Dessins Illustratore Disegni Ilustrações Desenhos Tekeningen Teckning Tegninger Rysunki '
                    'Gemälde Pintura Peinture Pittura Schilderij Målning Maleri',
    'vocal': 'Sänger Sängerin Cantante Chanteur Chanteuse Cantora Zanger Zangeres Sångare',
    'performer': 'Interpret Interpreten Intérpretes Interprètes Interpreti',
    'engineer': 'Ingeniero Ingénieur Ingegnere Engenheiro',
    'conductor': 'Dirigent Dirigente Dyrygent',
    'orchestrator': 'Orchestrierung Orquestación Orchestrazione Orquestração Orkestratie Orkestrering',
    'recording': 'Aufnahme Aufnahmen Tonaufnahme Opptak Innspilling Optagelse',
    'translator': 'Übersetzer Traductor Traducteur Traduttore Tłumacz',
    'liner notes': 'Begleittext Einführungstext',
}


def case_rolenouns3364():
    """Credits Importer 3.364.0 (found by F-FORMMATRIX; T039, S633, S678) – in Node, names made up: the persons and the works as nouns, in the languages of the word lists.
    A) "Komponist: X", "Komponist - X", "X - Komponist", "Komponist von X, Berlin"-like tails, "Gitarre, Komponist: X" lists: MusicBrainz's type of each word (until 3.363.0 more than a
       hundred of these words were not recognized; "Designer:", "Illustrator:" neither).
    B) Lists: "Komponist, Texter, Arrangeur: X", "Compositor y arreglista: X", "Compositeur et arrangeur: X".
    C) Neighbours: prose with such a word is no credit; "Aufnahme: Tonstudio Nord" a place; "Edición limitada" none."""
    want = {}
    for t, words in ROLENOUNS3364.items():
        for w in words.split():
            want[f'{w}: Ann Lee'] = want[f'{w} - Ann Lee'] = want[f'Ann Lee - {w}'] = want[f'{w}: Ann Lee (tracks 1, 3), Tonstudio Nord'] = t
    got = forms3364_run(FORMS3364_JS, list(want))
    if got is None:
        print('Ergebnis: FEHLER [Node]')
        return False
    bad = {x: g for (x, t), g in zip(want.items(), got) if g[0] not in (f'Ann Lee|{t}', f'Ann Lee|{t}(1,3)', f'Ann Lee|{t}+additional')}
    print('A)', len(want), 'lines, wrong:', len(bad), dict(list(bad.items())[:20]))
    results = [len(want) > 400 and not bad]
    lists = {
        'Komponist, Texter, Arrangeur: Ann Lee': 'Ann Lee|composer; Ann Lee|lyricist; Ann Lee|arranger',
        'Komponist und Texter: Ann Lee': 'Ann Lee|composer; Ann Lee|lyricist',
        'Compositor y arreglista: Ann Lee': 'Ann Lee|composer; Ann Lee|arranger',
        'Compositeur et arrangeur: Ann Lee': 'Ann Lee|composer; Ann Lee|arranger',
        'Fotos und Gestaltung von Ann Lee': 'Ann Lee|photography; Ann Lee|design',
        'Desenho e fotografia: Ann Lee': 'Ann Lee|illustration; Ann Lee|photography',
        'Zeichnung: Ann Lee, Foto: Bo Ek': 'Ann Lee|illustration; Bo Ek|photography',
    }
    near = {'Die Komponistin Ann Lee und der Fotograf Bo Ek danken Cam Fox.': '', 'El compositor Ann Lee nació en Madrid.': '', 'Aufnahme: Tonstudio Nord, Bremen': '', 'Edición limitada': ''}
    for mark, w in (('B', lists), ('C', near)):
        g = {x: y[0] for x, y in zip(w, forms3364_run(FORMS3364_JS, list(w)) or [])}
        wrong = {x: g.get(x) for x in w if g.get(x) != w[x]}
        print(f'{mark})', len(w), 'lines, wrong:', wrong)
        results.append(not wrong)
    print('Ergebnis:', 'OK' if all(results) else 'FEHLER', results)
    return all(results)


run_cases(globals())
