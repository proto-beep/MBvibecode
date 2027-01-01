"""Test harness: a mock MusicBrainz relationship editor, MB release page and Discogs release page.

The userscript manager's shared storage (GM_*) is replaced by a small local HTTP server, so the
companion script on several pages shares its values as it does in Tampermonkey.
"""
import html as _html
import json
import os
import re
import threading
import time
import unicodedata
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAIN = (ROOT / 'mb-vibecode-credits-importer.user.js').read_text()
# [3.33.1] the script's version (@version), for tests that name it (the files' versions follow it)
VERSION = re.search(r'^// @version\s+(\S+)', MAIN, re.M).group(1)
# [3.33.0] the mapping file (@resource mapping): every MusicBrainz page of a context gets it as the userscript manager gives it
# (GM_getResourceText); a test can leave it out (MAPPING_SHIM_OFF) to see the script fetch it or say it is missing
MAPPING_TEXT = (ROOT / 'mb-vibecode-credits-importer-mapping.json').read_text()
MAPPING_SHIM_OFF = False
# [3.34.0] the languages file the same way (German, Spanish, French); LANGUAGES_SHIM_OFF leaves it out
LANGUAGES_TEXT = (ROOT / 'mb-vibecode-credits-importer-languages.json').read_text()
LANGUAGES_SHIM_OFF = False
RAW_GITHUB = {}
# [3.34.1] the Cover Art Archive (text from cover art, beta): the release's images [(id, types, comment, width, height)] –
# their files are PNGs of that size; CAA_REQUESTS records what was asked for. TESSERACT_FAKE: jsDelivr serves a stand-in of
# Tesseract.js (window.__ocrTexts: [{text, words}] per piece read, in order; window.__ocr records the calls)
COVER_ART = []
# [3.273.0] (Z-OTHERISSUES) the images of other releases on the Cover Art Archive: mbid → [(id, types, comment, width, height)]
OTHER_ART = {}
CAA_REQUESTS = []
TESSERACT_FAKE = True
TESSERACT_REQUESTS = []
# [3.34.6] pdf.js for booklets as PDF: jsDelivr serves the real pdfjs-dist from a local copy (npm), whatever version the script
# names; PDFJS_REQUESTS records what was asked for. Without a local copy jsDelivr answers 404 for it.
PDFJS_DIR = next((d for d in (Path('/opt/npm-tools/node_modules/pdfjs-dist'), Path.home() / '.npm-global/lib/node_modules/pdfjs-dist',
                              ROOT / 'node_modules' / 'pdfjs-dist') if (d / 'package.json').exists()), None)
PDFJS_REQUESTS = []
FAKE_TESSERACT = """window.__ocr = window.__ocr || { calls: [], langs: null, created: 0, terminated: 0 };
window.Tesseract = { createWorker: async (langs, oem, opts) => { const o = window.__ocr; o.langs = langs; o.created++;
  return { recognize: async (img) => { const k = o.calls.length; o.calls.push([img.width, img.height]);
      if (opts && opts.logger) { opts.logger({ status: 'recognizing text', progress: 0.5 }); opts.logger({ status: 'recognizing text', progress: 1 }); }
      await new Promise((r) => setTimeout(r, 30));
      const texts = window.__ocrTexts || []; const t = texts[k] || texts[texts.length - 1] || { text: '' };
      return { data: { text: t.text, words: t.words || [], lines: t.lines || [] } }; },
    terminate: async () => { o.terminated++; } }; } };"""
_PNGS = {}


def png_of(w, h, rgb=(240, 236, 228)):
    """A PNG of one colour (the images of the Cover Art Archive in the tests)."""
    import struct
    import zlib
    if (w, h) not in _PNGS:
        raw = b''.join(b'\x00' + bytes(rgb) * w for _ in range(h))
        chunk = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
        _PNGS[(w, h)] = (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
                         + chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b''))
    return _PNGS[(w, h)]


def pdf_of(pages, w=420, h=420):
    """[3.34.6] A small PDF: per page a list of lines (x, y, size, text) – a text of its own, in Helvetica – or None (only a
    drawing, like a scanned page: no text)."""
    body = {1: b'<< /Type /Catalog /Pages 2 0 R >>',
            2: ('<< /Type /Pages /Kids [%s] /Count %d >>' % (' '.join(f'{4 + 2 * i} 0 R' for i in range(len(pages))), len(pages))).encode(),
            3: b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>'}
    esc = lambda t: t.replace('\\', '\\\\').replace('(', '\\(').replace(')', '\\)')
    for i, lines in enumerate(pages):
        if lines is None:
            stream = b'0.85 0.85 0.85 rg 20 20 %d %d re f' % (w - 40, h - 40)
        else:
            stream = ('BT ' + ' '.join(f'/F1 {s} Tf 1 0 0 1 {x} {y} Tm ({esc(t)}) Tj' for x, y, s, t in lines) + ' ET').encode('cp1252')
        body[4 + 2 * i] = f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {w} {h}] /Resources << /Font << /F1 3 0 R >> >> /Contents {5 + 2 * i} 0 R >>'.encode()
        body[5 + 2 * i] = b'<< /Length %d >>\nstream\n' % len(stream) + stream + b'\nendstream'
    out = b'%PDF-1.4\n'
    offsets = {}
    for k in sorted(body):
        offsets[k] = len(out)
        out += f'{k} 0 obj\n'.encode() + body[k] + b'\nendobj\n'
    xref = len(out)
    n = max(body) + 1
    out += f'xref\n0 {n}\n0000000000 65535 f \n'.encode() + b''.join(f'{offsets[k]:010d} 00000 n \n'.encode() for k in range(1, n))
    out += f'trailer\n<< /Size {n} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n'.encode()
    return out


RAW_REQUESTS = []
# [3.107.0, Z-ITREE] the instruments' tree of the workflow (the data branch): made of the instruments of ATTRS (root 14) and these
# "type of" pairs (parent attribute id, child attribute id); ITREE_OFF: not there (404) – MusicBrainz is asked instead
# (/ws/2/instrument/<gid>?inc=instrument-rels: INSTRUMENT_RELS gid → [(parent or child gid, 'backward' when it is the parent)])
ITREE_PATH = '/proto-beep/MBvibecode/stats/stats/mb-vibecode-credits-importer-instruments.json'
ITREE_EDGES = []
ITREE_DERIVED = []  # [3.283.0] "derived from" pairs (the instrument derived from, the derived one) – the file's key `derived`
ITREE_OFF = [False]
INSTRUMENT_RELS = {}
INSTRUMENT_REQUESTS = []
ITREE_REQUESTS = []


def itree_file():
    inst = sorted(((a['gid'], a['name']) for a in ATTRS.values() if a.get('root_id') == 14 and a['id'] != 14), key=lambda x: (x[1], x[0]))
    at = {g: k for k, (g, _n) in enumerate(inst)}
    gid = lambda i: ATTRS[i]['gid'] if i in ATTRS else None
    pairs = [[at[gid(a)], at[gid(b)]] for a, b in ITREE_EDGES if gid(a) in at and gid(b) in at]
    der = [[at[gid(a)], at[gid(b)]] for a, b in ITREE_DERIVED if gid(a) in at and gid(b) in at]
    return json.dumps({'format': 'mb-vibecode-instrument-tree', 'version': 1, 'dump': 'test', 'instruments': [list(x) for x in inst], 'subtype': pairs,
                       **({'derived': der} if der else {}),
                       'changes': [{'dump': 'test', 'added': ['tzouras'], 'removed': [], 'moved': [], 'renamed': []}]})
SYNC = (ROOT / 'mb-vibecode-credits-importer-companion.user.js').read_text()
# [3.31.1] The script asks MusicBrainz's web service at most once every 1.1 s (MusicBrainz's rate limit). The test server
# is local, so the tests use a short gap: an import takes about 1 s instead of 11 s. DCI_MB_GAP (milliseconds) sets it;
# 0 keeps the script's own gap. Only the copy of the script the tests load is changed, never the file.
MB_GAP = int(os.environ.get('DCI_MB_GAP', '25'))
MAIN_SLOW = MAIN
if MB_GAP:
    assert MAIN.count('lastMbRequest + 1100') == 1, 'the gap between requests to MusicBrainz is no longer where the tests expect it'
    MAIN = MAIN.replace('lastMbRequest + 1100', f'lastMbRequest + {MB_GAP}')

REL = 'aaaaaaaa-1111-4111-8111-000000000001'
RG = 'aaaaaaaa-1111-4111-8111-0000000000ff'
DISCOGS_ID = 1234


def uid(prefix, n):
    return f'{prefix}-0000-4000-8000-{n:012d}'


REC = [uid('bbbbbbbb', i) for i in range(1, 5)]
WORK1 = uid('cccccccc', 1)
TITLES = ['Song One', 'Song Two', 'Song Three', 'Song Four']

# Discogs artist id -> (MB gid, name)
ARTISTS = {
    3001: (uid('dddddddd', 1), 'Bass Man'), 3002: (uid('dddddddd', 2), 'Guitar Guy'), 3003: (uid('dddddddd', 3), 'Keys Guy'),
    3004: (uid('dddddddd', 4), 'Drum Guy'), 3005: (uid('dddddddd', 5), 'Bob Producer'), 3006: (uid('dddddddd', 6), 'Photo Guy'),
    3007: (uid('dddddddd', 7), 'Writer W'), 3008: (uid('dddddddd', 8), 'Ann Rep'), 3009: (uid('dddddddd', 9), 'Writer Z'),
}
# Discogs label id -> (entity type, MB gid, name)
COMPANIES = {
    1001: ('label', uid('eeeeeeee', 1), 'Sony'), 1002: ('place', uid('eeeeeeee', 2), 'Abbey Road Studios'),
    1003: ('label', uid('eeeeeeee', 3), 'Pub Co'), 1004: ('label', uid('eeeeeeee', 4), 'Other Pub'),
}

# --- MB.linkedEntities -------------------------------------------------------------------------
ATTRS = {}


# [3.319.0] (F-ANDLASTWORD) the aliases MusicBrainz has for some instruments in every language (smoke/data/mb_instrument_aliases.json, from its
# web service): on MusicBrainz the relationship editor knows them ("sintetizador" is synthesizer) – a case that wants the instruments as on
# MusicBrainz calls mb_aliases() (or sets MB_ALIASES = True before its instruments are made); older cases keep them without (DCI_MB_ALIASES=1
# gives them to every case)
MB_ALIASES = bool(os.environ.get('DCI_MB_ALIASES'))
try:
    MB_ALIAS_DATA = {k: v for k, v in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'mb_instrument_aliases.json'),
                                                    encoding='utf-8')).items() if not k.startswith('_')}
except OSError:
    MB_ALIAS_DATA = {}


def attr(i, name, root, parent=None, free=False, aliases=None):
    if MB_ALIASES and name in MB_ALIAS_DATA:
        aliases = list(dict.fromkeys([*(aliases or []), *MB_ALIAS_DATA[name]]))
    ATTRS[i] = {'id': i, 'gid': uid('a77a0000', i), 'name': name, 'root_id': root, 'parent_id': parent,
                'free_text': free, 'creditable': not free, 'instrument_aliases': aliases or []}


def mb_aliases(on=True):
    """[3.319.0] The instruments of the test setup with (on) or without MusicBrainz's aliases; gives back what to call to undo it."""
    global MB_ALIASES
    before = {i: list(a['instrument_aliases']) for i, a in ATTRS.items()}
    was = MB_ALIASES
    MB_ALIASES = on
    if on:
        for a in ATTRS.values():
            if a['name'] in MB_ALIAS_DATA:
                a['instrument_aliases'] = list(dict.fromkeys([*a['instrument_aliases'], *MB_ALIAS_DATA[a['name']]]))

    def undo():
        global MB_ALIASES
        MB_ALIASES = was
        for i, al in before.items():
            if i in ATTRS:
                ATTRS[i]['instrument_aliases'] = al
    return undo


attr(14, 'instrument', 14)
for i, n, al in [(229, 'guitar', []), (78, 'electric guitar', []), (75, 'acoustic guitar', []), (70, 'bass', []),
                 (9102, 'double bass', ['upright bass', 'contrabass']), (74, 'electric bass guitar', []),
                 (9103, 'acoustic bass guitar', []), (9104, 'synthesizer', ['synth']), (9105, 'drums (drum set)', ['drums', 'drum set']),
                 (180, 'piano', []), (9106, 'saxophone', []), (9107, 'alto saxophone', [])]:
    attr(i, n, 14, 14, aliases=al)
attr(3, 'vocal', 3)
attr(4, 'lead vocals', 3, 3)
attr(5, 'background vocals', 3, 3)
attr(1, 'additional', 1)
attr(526, 'assistant', 526)
attr(194, 'guest', 194)
attr(596, 'solo', 596)
attr(1150, 'task', 1150, free=True)

LTS = {}


# [3.38.10] Instruments and voices with MusicBrainz's phrase ("{additional} {guest} {solo} {instrument:%|instruments}"): a row
# is named by its instrument ("bass", "guest saxophone", as on musicbrainz.org); only the bare form keeps the type's name
# ("instrument", not "instruments"), so that the list of types reads as before. The other types: their name (t_mapping.py
# mbnames and t_register.py use all of MusicBrainz's phrases: mb_link_types.json).
PHRASE_OF = {'instrument': '{additional} {guest} {solo} {instrument:%|instrument}', 'vocal': '{additional} {guest} {solo} {vocal:%|vocal}'}


def lt(i, gid, name, t0, t1, attrs=(), dates=True, deprecated=False):
    ph = PHRASE_OF.get(name, name) if t0 == 'artist' else name
    LTS[i] = {'id': i, 'gid': gid, 'name': name, 'type0': t0, 'type1': t1, 'has_dates': dates, 'description': name,
              'deprecated': deprecated, 'attributes': {str(a): {'min': 0, 'max': None} for a in attrs},
              'link_phrase': ph, 'reverse_link_phrase': ph, 'long_link_phrase': ph}


lt(148, '59054b12-01ac-43ee-a618-285fd397e461', 'instrument', 'artist', 'recording', (14, 1, 194, 596))
lt(149, '0fdbe3c6-7700-4a31-ae54-b53f06ae1cfa', 'vocal', 'artist', 'recording', (3, 1, 194, 596))
lt(141, '5c0ceac3-feb4-41f0-868d-dc06f6e27fc0', 'producer', 'artist', 'recording', (1, 526))
lt(143, '3e3102e1-1896-4f50-b5b2-dd9824e46efe', 'mix', 'artist', 'recording', (1, 526))
lt(128, 'a01ee869-80a8-45ef-9447-c59e91aa7926', 'recording', 'artist', 'recording', (1, 526))
# as on MusicBrainz (3.15.1): mastering on recordings is deprecated ("Please add mastering engineers at the release level")
lt(136, '30adb2d7-dbcb-4393-9230-2098510ddd64', 'mastering', 'artist', 'recording', (1, 526), deprecated=True)
lt(42, '84453d28-c3e8-4864-9aae-25aa968bcf3e', 'mastering', 'artist', 'release', (1, 526))
lt(129, 'b367fae0-c4b0-48b9-a40c-f3ae4c02cffc', 'miscellaneous support', 'artist', 'recording', (1150,))
lt(156, '628a9658-f54c-4142-b0c0-95f031b544da', 'performer', 'artist', 'recording', (1, 194, 596))
lt(928, '9c02ea37-7680-4fb5-8555-e330c7aa885b', 'design', 'artist', 'release', (1, 526, 1150))
lt(20, '0b58dc9b-9c49-4b19-bb58-9c06d41c8fbf', 'photography', 'artist', 'release', (1, 1150))
lt(24, '01323b2c-6f62-4b7e-af29-7e0d7d6f7b20', 'liner notes', 'artist', 'release', (1150,))
lt(30, '8bf377ba-8d71-4ecc-97f2-7bb2d8a2a75f', 'producer', 'artist', 'release', (1, 526))
lt(62, '25dd0db4-189f-436c-a610-aacb979f13e2', 'artists and repertoire', 'artist', 'release', (1150,))
lt(1010, '25dd0db4-189f-436c-a610-aacb979f1300', 'artists and repertoire', 'artist', 'release_group', (1150,))
# (3.210.0, D039) field recordings on recordings, as on MusicBrainz (the test's own gid)
lt(1011, 'c5f5e6a1-1f0b-4d4b-9a4e-0f1e1d2c3011', 'field recordist', 'artist', 'recording', (1, 526))
lt(63, '0b63af5e-85b2-4891-8234-f4b0ea7d6d0f', 'miscellaneous support', 'artist', 'release', (1150,))
lt(168, 'd59d99ea-23d4-4a80-b066-edca32ee158f', 'composer', 'artist', 'work', (1,))
lt(165, '3e48faba-ec01-47fd-8e89-30e81161661c', 'lyricist', 'artist', 'work', (1,))
lt(167, 'a255bca1-b157-4518-9108-7b147dc3fc68', 'writer', 'artist', 'work', (1,))
lt(297, 'd3fd781c-5894-47e2-8c12-86cc0e2c8d08', 'arranger', 'artist', 'work', (1,))
lt(208, 'c2b5f9b1-9b8b-4c45-8a2e-6b9c5f6a1b01', 'publishing', 'label', 'work', ())
# [3.31.5] as on MusicBrainz: a person's publishing of a work (artist–work "publishing", "published / publisher"); on the
# release a label is "published" – its parent "publishing" there is a grouping without a description
lt(161, 'a442b140-830b-30b0-a4aa-2e36f098b6aa', 'publishing', 'artist', 'work', ())
lt(32, '25858332-bf31-4ad6-85b6-6a3bccebf02e', 'published', 'label', 'release', ())
lt(359, 'cee6eeeb-14f5-4079-9789-632b46acfd33', 'publishing', 'label', 'release', ())
LTS[359]['description'] = ''
lt(711, '7387c5a2-9abe-4515-b667-9eb5ed4dd4ce', 'phonographic copyright', 'label', 'release', ())
lt(708, '2ed5b5e5-1a2b-4c8b-9b5b-1c2d3e4f5a6b', 'copyright', 'label', 'release', ())
# ((3.272.0, Z-PLACEINST) as on MusicBrainz: "recorded at" of a place has additional, instrument and vocal)
lt(693, 'ad462279-14b0-4180-9b58-571d0eef7c51', 'recorded at', 'place', 'recording', (1, 14, 3))
lt(694, '11d74801-1493-4a5d-bc0f-4ddc537acddb', 'mixed at', 'place', 'recording', ())
# [3.40.12] an area of a recording ("Recorded in Hiroshima"), as on MusicBrainz (Z-AP: its date from the matrix)
lt(698, '37ef3a0c-cac3-4172-b09b-4ca98d2857fc', 'recorded in', 'area', 'recording', ())
lt(278, 'a3005666-a872-32c3-ad06-98af558e99b0', 'performance', 'recording', 'work', ())
lt(180, '04a5b104-a4c2-4bac-99a1-7b837c37d9e4', 'discogs', 'artist', 'url', (), False)
lt(217, '5b987f87-25bc-4a2d-b3f1-3618795b8207', 'discogs', 'label', 'url', (), False)
lt(705, '1c140ac8-8dc2-449e-92cb-52c90d525640', 'discogs', 'place', 'url', (), False)



def carrier_types():
    """[3.324.0] (F-ARRCHIP, F-PROGINST, F-VOCALPRODUCER) MusicBrainz's types of a recording that carry an instrument or a voice – programming,
    instrument arranger, vocal arranger, instrument technician; producer with a voice – with MusicBrainz's phrases (mb_link_types.json; the
    technician's as on musicbrainz.org, the test's own id), and the instruments and voices their answers name; gives back what to call to undo it."""
    mb = {t['id']: t for t in json.load(open(ROOT / 'smoke' / 'mb_link_types.json', encoding='utf-8'))['types'].values()
          if t.get('type0') == 'artist' and t.get('type1') == 'recording'}
    keep = (dict(LTS), dict(ATTRS), dict(LINKED['link_type']), dict(LINKED['link_attribute_type']))
    for i, n in [(527, 'associate'), (424, 'co')]:
        attr(i, n, i)
    for i, n in [(13, 'choir vocals'), (461, 'other vocals')]:
        attr(i, n, 3, 3)
    for i, n in [(9620, 'drum machine'), (9621, 'wind instruments'), (9622, 'strings')]:
        attr(i, n, 14, 14)
    for i, attrs in [(132, (1, 526, 527, 14)), (158, (1, 527, 14, 424)), (298, (1, 527, 3, 424)), (141, (1, 526, 424, 3))]:
        lt(i, mb[i]['gid'], mb[i]['name'], 'artist', 'recording', attrs)
        LTS[i].update({k: mb[i][k] for k in ('link_phrase', 'reverse_link_phrase', 'long_link_phrase')})
    lt(9623, uid('1a1a1a1a', 9623), 'instrument technician', 'artist', 'recording', (14,))
    LTS[9623].update({'link_phrase': '{instrument:%|instruments} technician for', 'reverse_link_phrase': '{instrument:%|instruments} technician',
                      'long_link_phrase': 'was the {instrument:%|instruments} technician for'})
    LINKED['link_type'] = {str(k): v for k, v in LTS.items()}
    LINKED['link_attribute_type'] = {str(k): v for k, v in ATTRS.items()}

    def undo():
        LTS.clear(); LTS.update(keep[0])
        ATTRS.clear(); ATTRS.update(keep[1])
        LINKED['link_type'] = keep[2]
        LINKED['link_attribute_type'] = keep[3]
    return undo


LINKED = {
    'link_type': {str(k): v for k, v in LTS.items()},
    'link_attribute_type': {str(k): v for k, v in ATTRS.items()},
    'work_type': {'17': {'id': 17, 'name': 'Song'}, '1': {'id': 1, 'name': 'Aria'}},
    'language': {'120': {'id': 120, 'name': 'English', 'frequency': 2}, '486': {'id': 486, 'name': '[No lyrics]', 'frequency': 2}},
}

# --- MusicBrainz web service -------------------------------------------------------------------


# [3.124.0] (Z-WEBDOM) the web addresses of an artist or a label in MusicBrainz: mbid → [url]
ENTITY_URLS = {}

# [3.100.0] the labels of the release in MusicBrainz ("label-info"): (mbid, name)
RELEASE_LABELS = []


# [3.165.0] (W-HEADSLIM, W-COLHEAD) the works matrix "everything in the open" for the tests written before the compact heads (a test of the
# compact default sets MX_HEADS = None)
MX_HEADS = 'full'
MX_HEADS_PRESET = "(v) => { if (localStorage.getItem('dci-mx-heads') === null) localStorage.setItem('dci-mx-heads', JSON.stringify(v)); }"
# [3.170.0] (F-HEADCOUNT) head and footer with everything in the open ("More" and "Options" unfolded, the counters as "● n") for the tests
# written before; a test of the default (words) sets CHROME = None
CHROME = 'full'
CHROME_PRESET = "(v) => { if (localStorage.getItem('dci-chrome') === null) localStorage.setItem('dci-chrome', JSON.stringify(v)); }"
# [3.232.0] (Z-HEADSHRINK, S567) the head stays whole when the entries are scrolled (the tests written before click its buttons after
# scrolling); a test of the slim head sets HEAD_SHRINK = None (the default: on)
HEAD_SHRINK = False
HEAD_SHRINK_PRESET = "(v) => { if (localStorage.getItem('dci-head-shrink') === null) localStorage.setItem('dci-head-shrink', JSON.stringify(v)); }"
# [3.252.0] (Z-MUSTGATE, S653) "Stage" with questions (must) still open, as before, for the tests written before (they stage with entries not
# linked); a test of the gate sets STAGE_OPEN_MUST = None (the default: Stage waits)
STAGE_OPEN_MUST = True
STAGE_OPEN_MUST_PRESET = "(v) => { if (localStorage.getItem('dci-stage-open-must') === null) localStorage.setItem('dci-stage-open-must', JSON.stringify(v)); }"
# [3.260.0] (Z-INFOTIP2, S691) the browser's tooltips (the title attributes stay), as before, for the tests written before (they read and hover
# titles); a test of the own tooltips sets TIP_DELAY = None (the default: 0.4 s) or a delay ('0' …)
TIP_DELAY = 'native'
TIP_DELAY_PRESET = "(v) => { if (localStorage.getItem('dci-tip-delay') === null) localStorage.setItem('dci-tip-delay', JSON.stringify(v)); }"


def ws_release(full=False):
    tracks = []
    for i, gid in enumerate(REC):
        rels = []
        if i == 0:
            rels.append({'target-type': 'work', 'type': 'performance', 'type-id': LTS[278]['gid'], 'attributes': [],
                         'work': {'id': WORK1, 'title': TITLES[0], 'relations': [
                             {'target-type': 'artist', 'type': 'composer', 'type-id': LTS[168]['gid'], 'attributes': [],
                              'artist': {'id': ARTISTS[3007][0], 'name': 'Writer W'}}] + ([] if WORK_RELS_DIRECT_ONLY else MB_EXTRA.get(WORK1, []))}})
        # Already in MusicBrainz: Drum Guy plays drums on track 1
        if i == 0:
            rels.append({'target-type': 'artist', 'type': 'instrument', 'type-id': LTS[148]['gid'], 'attributes': ['drums (drum set)'],
                         'attribute-values': {}, 'artist': {'id': ARTISTS[3004][0], 'name': 'Drum Guy'}})
        tracks.append({'position': i + 1, 'number': str(i + 1), 'title': TITLES[i],
                       'recording': {'id': gid, 'title': TITLES[i], 'relations': rels + MB_EXTRA.get(gid, []), **({'video': True} if i in VIDEO_TRACKS else {}),
                                     # [3.177.0] the recording's own artists (classical crediting: the track is the composer's)
                                     **({'artist-credit': [{'name': n, 'joinphrase': '', 'artist': {'id': g, 'name': n}} for g, n in REC_AC[i]]} if i in REC_AC else {})},
                       **({'artist-credit': [{'name': n, 'joinphrase': '', 'artist': {'id': g, 'name': n}} for g, n in TRACK_AC[i]]} if i in TRACK_AC else {})})
    return {'id': REL, 'title': REL_TITLE, 'date': '2001', 'text-representation': {'language': 'eng'}, **({'annotation': REL_ANNOTATION} if REL_ANNOTATION else {}),
            'release-group': {'id': RG, 'title': 'Testalbum', 'relations': MB_EXTRA.get(RG, [])},
            # ((3.212.0) a fifth value: the artist's type – "Group", "Person" …)
            'artist-credit': [{'name': x[2], 'joinphrase': x[3], 'artist': {'id': x[0], 'name': x[1], **({'type': x[4]} if len(x) > 4 else {})}} for x in RELEASE_AC],
            # ([3.124.0] Z-CATNO: a third value, its catalogue number)
            **({'label-info': [{'catalog-number': x[2] if len(x) > 2 else '', 'label': {'id': x[0], 'name': x[1]}} for x in RELEASE_LABELS]} if RELEASE_LABELS else {}),
            'relations': [{'target-type': 'url', 'type': 'discogs', 'url': {'resource': f'https://www.discogs.com/release/{DISCOGS_ID}'}}]
            + MB_EXTRA.get(REL, []),
            'media': split_media(tracks, 'title') if full else [trim_medium(m) for m in split_media(tracks, 'title')]}


def trim_medium(m):
    """[3.21.1] A medium as the release lookup gives it (WS_DROP_TRACKS: without tracks, WS_NO_RELS: recordings without relationships)."""
    if m['position'] in WS_DROP_TRACKS:
        return dict(m, tracks=[])
    if m['position'] in WS_NO_RELS:
        return dict(m, tracks=[dict(t, recording={k: v for k, v in t['recording'].items() if k != 'relations'}) for t in m['tracks']])
    return m


# MB artist–label "personal publisher" relationships (as the web service names them)
PP_TYPE = 'personal publisher'
PERSONAL_PUBLISHERS = [
    {'label': uid('eeeeeeee', 3), 'lname': 'Pub Co', 'artist': uid('dddddddd', 7), 'name': 'Writer W'},
    # a personal publisher of Writer W that Discogs does not name (suggestion only)
    {'label': uid('eeeeeeee', 9), 'lname': 'Hidden Pub', 'artist': uid('dddddddd', 7), 'name': 'Writer W'},
]

# Track counts per medium (None: one medium with all tracks)
MEDIA = None
# [3.89.0] the format of the media (MusicBrainz's name: 'CD', '12" Vinyl', 'Digital Media' …)
MEDIA_FORMAT = 'CD'
# [3.256.0] the titles of the media in MusicBrainz (None: none)
MEDIA_TITLES = None
# [3.42.3] the release's title in MusicBrainz (S073: a name of a text equal to it is no person)
REL_TITLE = 'Testalbum'

# Answers of the Discogs API for a test: path ("/artists/3030") → JSON (None: 404)
DG_API = {}
# [3.264.0] (Z-DGAUTH) a clearly fake Discogs access, kept in the manager's storage of every page with the storage shim (companion):
# the old Discogs cases read the API with it, as the script does now. None: no access. Never a real one (tools/review_checks.py privacy).
DG_ACCESS = {'token': 'TESTONLYfakeDiscogsToken0000000000000000'}  # (3.301.0, S774) 40 letters and digits, as a token of Discogs
DG_ACCESS_KEY = 'dci-discogs-access'
# the API as Discogs answers since December 2026 ('auth': 401 without the access above – a wrong one 401 too); None: as before
DG_API_AUTH = None
# what the API was asked: (path, Authorization header or None); a status for a path (429, 503 …)
DG_API_CALLS = []
DG_API_STATUS = {}
# the pages of discogs.com: 'dsdata' – the release (discogs_release / DG_WEB_RELEASES), artists and labels (DG_API) with their data in
# <script id="dsdata"> as Discogs' pages have them; None: the page without it (as before). DG_WEB_BLOCK: {'login', 'anon'} answered as a
# page of Cloudflare (403) – with the browser's cookies, without them; DG_WEB_CALLS: (path, anonymous)
DG_WEB_MODE = None
DG_WEB_BLOCK = set()
DG_WEB_CALLS = []
DG_WEB_RELEASES = {}
# an invented user signed in on discogs.com: in the page's data as Discogs has it (viewer, collection) – never taken by the script
DG_VIEWER = 'zzInventedDiscogsUser42'
# Bandcamp for a test: page URL ("https://band.bandcamp.com/album/x") → HTML; band page URL → (MB gid, MB name)
BC_PAGES = {}
BC_ARTISTS = {}
# [3.41.13] YouTube for a test: the id of a video → its page (yt_page)
YT_PAGES = {}
# The release's artist credit (below its title): [(MB gid, MB name, name as credited, join phrase)]
RELEASE_AC = []
# [3.17.3] lookups to fail: {'release': n} – the next n lookups of the release answer 503; [3.49.0] {'worksearch': n} – work searches 400
WS_FAIL = {}
# [3.355.0] (F-MBBUSY) MusicBrainz busy: [[pattern, n, status, retry_after]] – the next n requests to /ws/2/ whose path and query match the pattern
# answer that status (503, 429) with "Retry-After" (None: without); requests made: WS_BUSY_HITS
# [3.365.0] (F-BUSYWHO) a fifth value: "X-RateLimit-Who" of that answer ("global", "search-shed", an address …); patterns of /ws/js/ too
WS_BUSY = []
WS_BUSY_HITS = []
# [3.355.0] (F-AMBIGHELP) more entries of MusicBrainz with a link of Discogs: ('artist' | 'label', Discogs id) → [relations of the url]
URL_EXTRA = {}


def yt_desc_html(description):
    """[3.42.8] The description of a video as YouTube draws it (2025/26): folded ("…more") – the first lines in
    "#attributed-snippet-text", the whole text in "#expanded" (hidden until "#expand" is clicked) – a text with its "\n", a link
    in a span of its own."""
    import html as _html
    def body(text):
        out = []
        for part in re.split(r'(https?://\S+)', text):
            if re.match(r'https?://', part):
                out.append(f'<span class="yt-core-attributed-string--link-inherit-color"><a class="yt-core-attributed-string__link" href="{_html.escape(part)}">{_html.escape(part)}</a></span>')
            elif part:
                out.append(_html.escape(part))
        return ''.join(out)
    first = '\n'.join(description.split('\n')[:2])
    return ('<ytd-text-inline-expander id="description-inline-expander">'
            f'<div id="attributed-snippet-text"><span class="yt-core-attributed-string">{body(first)}</span></div>'
            '<tp-yt-paper-button id="expand" onclick="var b=this.parentNode;b.querySelector(\'#expanded\').hidden=false;'
            'b.querySelector(\'#attributed-snippet-text\').hidden=true;b.querySelector(\'#collapse\').hidden=false;this.hidden=true;">…more</tp-yt-paper-button>'
            f'<div id="expanded" hidden><yt-attributed-string><span class="yt-core-attributed-string" style="white-space:pre-wrap">{body(description)}</span></yt-attributed-string></div>'
            '<tp-yt-paper-button id="collapse" hidden onclick="var b=this.parentNode;b.querySelector(\'#expanded\').hidden=true;'
            'b.querySelector(\'#attributed-snippet-text\').hidden=false;b.querySelector(\'#expand\').hidden=false;this.hidden=true;">Show less</tp-yt-paper-button>'
            '</ytd-text-inline-expander>')


def yt_page(vid, title, channel, description, dom=False):
    """[3.41.13] A YouTube video page with its data as YouTube writes it ("var ytInitialPlayerResponse = {…};" in a script);
    [3.42.8] dom: with the description drawn as YouTube does (yt_desc_html), for the companion."""
    data = {'videoDetails': {'videoId': vid, 'title': title, 'author': channel, 'shortDescription': description}, 'microformat': {}}
    meta = f'<ytd-watch-metadata><div id="description">{yt_desc_html(description)}</div></ytd-watch-metadata>' if dom else ''
    return (f'<!doctype html><html><head><meta charset="utf-8"><title>{title} - YouTube</title></head><body><script>var ytInitialPlayerResponse = {json.dumps(data)};'
            f'var meta = document.createElement("meta");</script><div id="player"></div>{meta}</body></html>')


def bc_page(data, band=None):
    """A Bandcamp album or track page with its data in "data-tralbum" (as Bandcamp writes it, HTML-escaped); [3.22.1] with
    band (the name of the account) also "data-band" and "og:site_name", as Bandcamp writes them."""
    import html as _html
    meta = f'<meta property="og:site_name" content="{_html.escape(band, quote=True)}">' if band else ''
    band_attr = f' data-band="{_html.escape(json.dumps({"id": 1, "name": band}), quote=True)}"' if band else ''
    return (f'<!doctype html><html><head><title>Bandcamp</title>{meta}</head><body>'
            f'<script type="text/javascript" src="tralbum.js" data-tralbum="{_html.escape(json.dumps(data), quote=True)}"{band_attr}></script>'
            '<h2 class="trackTitle">x</h2></body></html>')


def bc_html(data, url, about_cut=None, credits_cut=None, released='January 1, 2020'):
    """[3.17.0] A Bandcamp album or track page built like Bandcamp's own (as on real pages saved on 2026-10-17): the
    track table (album), the "about" and "credits" texts (lines separated by <br>, the credits after "released …"),
    Bandcamp's shortening of long texts ("..." and a hidden rest with "more", cut after about_cut/credits_cut
    characters), and the page data in "data-tralbum"."""
    import html as _html
    cur = data.get('current', {})
    track_page = '/track/' in url
    data = dict(data, url=url, item_type='track' if track_page else 'album')

    def lines(text):
        return '\n<br>\n'.join(_html.escape(x, quote=False) for x in re.split(r'\r?\n', text))

    def body(text, cut):
        if cut is None or cut >= len(text):
            return lines(text)
        return (lines(text[:cut]) + '<span><span class="bcTruncateEllipsis">...</span></span>'
                f'<span class="bcTruncateMore" style="display:none">{lines(text[cut:])}</span><span>&nbsp; <a>more</a></span>')

    tracks = '' if track_page else '<table class="track_list track_table" id="track_table"><tbody>' + ''.join(
        f'<tr class="track_row_view linked" rel="tracknum={t["track_num"]}"><td class="track-number-col"><div class="track_number secondaryText">{t["track_num"]}.</div></td>'
        f'<td class="title-col"><div class="title"><a href="{t.get("title_link", "")}"><span class="track-title">{_html.escape(t["title"])}</span></a></div></td></tr>'
        for t in data.get('trackinfo', [])) + '</tbody></table>'
    head = (f'from <a href="{data.get("album_url", "")}">Testalbum</a>, released {released}\n<br><span style="opacity: 0.7;">published {released}<br></span>'
            if track_page else f'released {released}\n<br><span style="opacity: 0.7;">published {released}<br></span><br><br>')
    about = f'<h3 class="about-label">about</h3><div class="tralbumData tralbum-about">{body(cur["about"], about_cut)}</div>' if cur.get('about') else ''
    credits = f'<h3 class="credits-label">credits</h3><div class="tralbumData tralbum-credits">{head}{body(cur.get("credits") or "", credits_cut)}</div>'
    return ('<!doctype html><html><head><meta charset="utf-8"><title>Bandcamp</title></head><body>'
            f'<div id="name-section"><h2 class="trackTitle">{_html.escape(cur.get("title", ""))}</h2></div>{tracks}'
            f'<div class="tralbumData">{about}{credits}</div>'
            f'<script type="text/javascript" data-tralbum="{_html.escape(json.dumps(data), quote=True)}"></script></body></html>')


# GM_xmlhttpRequest as a userscript manager gives it (with fetch); the calls are recorded in window.__gmXhr
GM_XHR_SHIM = """window.__gmXhr = []; window.__gmDg = [];
window.GM_xmlhttpRequest = (d) => { if (/mb-vibecode-credits-importer-instruments\.json/.test(d.url)) window.__gmTree = (window.__gmTree || 0) + 1;
  else if (/^https:\/\/(?:api|www)\.discogs\.com\//.test(d.url)) window.__gmDg.push({ url: d.url, anonymous: !!d.anonymous, auth: !!(d.headers && d.headers.Authorization) });
  else window.__gmXhr.push(d.url);
  const h = { ...(d.headers || {}), ...(d.anonymous ? { 'x-test-anonymous': '1' } : {}) };
  fetch(d.url, { headers: h, credentials: 'omit' }).then((r) => (d.responseType === 'blob' ? r.blob().then((b) => d.onload({ status: r.status, response: b }))
    : r.text().then((t) => d.onload({ status: r.status, responseText: t })))).catch(() => d.onerror && d.onerror()); };"""


def split_media(tracks, title_key):
    sizes = MEDIA or [len(tracks)]
    out, k = [], 0
    for pos, n in enumerate(sizes, 1):
        part = []
        for j, t in enumerate(tracks[k:k + n]):
            t = dict(t)
            t['position'] = j + 1
            t['number'] = str(j + 1)
            part.append(t)
        # [3.21.1] the medium's id and number of tracks, as MusicBrainz gives them (web service: "track-count", page data: track_count)
        out.append({'position': pos, 'format': MEDIA_FORMAT, title_key: (MEDIA_TITLES[pos - 1] if MEDIA_TITLES and pos - 1 < len(MEDIA_TITLES) else ''), 'tracks': part, 'id': 4500 + pos,
                    ('track-count' if title_key == 'title' else 'track_count'): n})
        k += n
    return out


# [3.21.1] media whose tracks the release lookup leaves out (positions), media whose recordings come without relationships
# (MusicBrainz leaves them out with very many recordings), and MB's own pages of tracks (/ws/js/tracks/<medium id>)
WS_DROP_TRACKS = set()
WS_NO_RELS = set()
JS_TRACKS_PAGE = 100
JS_TRACKS_CALLS = []


def ws_to_js_rel(r):
    """A relationship of the web service as MB's relationship editor has it in its JSON."""
    et = r['target-type']
    e = r.get(et) or {}
    lt_id = next((k for k, v in LTS.items() if v['gid'] == r.get('type-id')), None)
    by_name = {v['name']: v for v in ATTRS.values()}
    attrs = []
    for a in r.get('attributes', []):
        if a in by_name:
            x = {'type': {'gid': by_name[a]['gid']}}
            if a in (r.get('attribute-values') or {}):
                x['text_value'] = r['attribute-values'][a]
            # ((3.272.0, Z-RCUPDATE) the credit of an instrument as MusicBrainz's JSON has it)
            if a in (r.get('attribute-credits') or {}):
                x['credited_as'] = r['attribute-credits'][a]
            attrs.append(x)
    return {'id': 1, 'linkTypeID': lt_id, 'backward': et == 'artist', 'target_type': et, 'attributes': attrs,
            'entity0_credit': r.get('target-credit', '') if et == 'artist' else '', 'entity1_credit': '', 'begin_date': None, 'end_date': None, 'ended': False,
            'target': {'entityType': et, 'gid': e.get('id'), 'name': e.get('name') or e.get('title'),
                       'relationships': [ws_to_js_rel(x) for x in e.get('relations', [])]}}


def js_tracks(medium_id, page):
    """MB's own page of tracks of a medium (/ws/js/tracks/<id>?page=N), with the relationships of the recordings."""
    JS_TRACKS_CALLS.append((medium_id, page))
    media = ws_release(full=True)['media']
    m = next((x for x in media if x['id'] == medium_id), None)
    tracks = m['tracks'] if m else []
    part = tracks[(page - 1) * JS_TRACKS_PAGE:page * JS_TRACKS_PAGE]
    more = page * JS_TRACKS_PAGE < len(tracks)
    return {'linked_entities': {'link_type': {}, 'link_attribute_type': {}},
            'pager': {'current_page': page, 'next_page': page + 1 if more else None},
            'tracks': [{'id': 7000 + t['position'], 'position': t['position'], 'number': t['number'], 'name': t['title'],
                        # [3.43.1] the track's artist credit as MB's JSON has it (artistCredit.names[].artist.gid)
                        'artistCredit': {'names': [{'name': c['name'], 'joinPhrase': c.get('joinphrase', ''), 'artist': {'gid': c['artist']['id'], 'name': c['artist']['name']}} for c in t.get('artist-credit', [])]},
                        'recording': {'entityType': 'recording', 'gid': t['recording']['id'], 'name': t['recording']['title'],
                                      'relationships': [ws_to_js_rel(r) for r in t['recording'].get('relations', [])]}} for t in part]}


# Relationships "submitted" in a test (as if "Enter edit" had been clicked): target gid -> relations
MB_EXTRA = {}
# [3.39.9] "member of band": group mbid → [member mbids]; the artists of a track (its index → [(mbid, name)])
BAND_MEMBERS = {}
# [3.146.0] the attributes of a membership ("member of band" with instruments): (group, member) → ['drums', 'vocals']
MEMBER_ATTRS = {}
# [3.40.1] "is person" (IS_PERSON: legal name → [performance names]) in both directions
IS_PERSON = {}
# [3.73.0] positions (0-based) whose recordings are videos (MusicBrainz's `video`)
VIDEO_TRACKS = set()
TRACK_AC = {}
# [3.177.0] track index → [(gid, name)]: the artists of the recording (Z-CLASSICCREDIT)
REC_AC = {}
# True: submitted relationships of the work are missing in the release lookup (e.g. its link is still an open
# edit) and only a lookup of the work itself has them. WORK_LOOKUPS records those lookups.
WORK_RELS_DIRECT_ONLY = False
WORK_LOOKUPS = []


# [3.41.6] the titles of other works of MusicBrainz a test knows (gid → title; a work created in its form, say)
WORK_TITLES = {}


def ws_work(gid):
    WORK_LOOKUPS.append(gid)
    rels = list(MB_EXTRA.get(gid, []))
    if gid == WORK1:
        rels = [{'target-type': 'artist', 'type': 'composer', 'type-id': LTS[168]['gid'], 'attributes': [],
                 'artist': {'id': ARTISTS[3007][0], 'name': 'Writer W'}}] + rels
    return {'id': gid, 'title': TITLES[0] if gid == WORK1 else WORK_TITLES.get(gid, 'x'), 'relations': rels}


# MB search answers beyond ARTISTS / COMPANIES for a test: kind → [{'id', 'name', 'disambiguation', 'aliases'}]
MB_SEARCH = {}
# [3.331.0] (F-LINKONLY) the aliases MusicBrainz has of an artist, label or place: mbid → [names] (the search by MBID gives them)
ALIASES = {}
# works the MusicBrainz work search finds (3.12.1): {'id', 'title', 'aliases': [{'name'}], 'relations': [artist rels]};
# a work is found when one of its artists is named in the query (arid:…)
WORK_SEARCH = []
WORK_QUERIES = []
# works of an artist (3.15.0): browse "work?artist=" → artist gid → [{'id', 'title', 'aliases': [{'name'}]}];
# browse "recording?artist=" → artist gid → [{'title', 'work': {'id', 'title'}}] (a work may be missing) or a number
# (that many recordings without works – a large catalogue). BROWSES records the browse requests (kind, artist, offset).
ARTIST_WORKS = {}
# [3.153.0] (Z-HOMESTUDIO) the places of an artist in MusicBrainz: mbid → [(place gid, name, relationship type)]
ARTIST_PLACES = {}
# [3.154.0] (Z-FIRSTNAME) relationships between artists (mbid → [(type, direction, gid, name)]) and the releases a search finds: [(mbid, year,
# artist mbid)] – read as GROUP_RELEASES
ARTIST_RELS = {}
RELEASE_SEARCH = []
# [3.54.0] /ws/2/artist/<gid>: what MusicBrainz has of an artist (gid → fields of the answer) and the lookups made (gid, query)
ARTIST_INFO = {}
# [3.363.0] (F-WHOLABEL) a label and a place as MusicBrainz's web service gives them: mbid → { name, type, area, life-span, address, aliases, relations }
LABEL_INFO = {}
PLACE_INFO = {}
# [3.332.0] (F-LINKONLY) an artist's relationships to releases: mbid → [release mbid] (the lookup with release-rels gives them)
ARTIST_RELEASES = {}
ARTIST_LOOKUPS = []
ARTIST_RECORDINGS = {}
BROWSES = []


def ws_browse(kind, query):
    q = urllib.parse.parse_qs(query)
    artist, offset, limit = q.get('artist', [''])[0], int(q.get('offset', ['0'])[0]), int(q.get('limit', ['25'])[0])
    BROWSES.append((kind, artist, offset))
    if kind == 'work':
        works = ARTIST_WORKS.get(artist, [])
        # [3.247.0] (Z-AWNOREC, S621) asked with the relationships of the artists – as MusicBrainz answers (find_by_artist): the works related
        # to the artist (a composer relationship, unless 'performed') and those of the artist's recordings (ARTIST_RECORDINGS, none of their own);
        # a number: that many works of the artist (a large catalogue)
        if 'artist-rels' in q.get('inc', [''])[0]:
            if isinstance(works, int):
                works = [{'id': uid('99999996', k), 'title': f'Work {k}', 'aliases': []} for k in range(works)]
            rel = lambda w: [] if w.get('performed') else [{'target-type': 'artist', 'type': 'composer', 'direction': 'backward', 'artist': {'id': artist, 'name': ''}}]  # noqa: E731
            out = [{**w, 'relations': rel(w)} for w in works]
            seen = {w['id'] for w in out}
            recs = ARTIST_RECORDINGS.get(artist, [])
            for r in recs if isinstance(recs, list) else []:
                w = r.get('work')
                if w and w['id'] not in seen:
                    seen.add(w['id'])
                    out.append({'id': w['id'], 'title': w.get('title', ''), 'type': w.get('type', ''), 'aliases': [], 'relations': []})
            return {'work-count': len(out), 'work-offset': offset, 'works': out[offset:offset + limit]}
        if isinstance(works, int):
            works = []
        return {'work-count': len(works), 'work-offset': offset, 'works': works[offset:offset + limit]}
    # [3.247.0] (Z-AWNOREC, S621) the recordings of a work with their artists: those of ARTIST_RECORDINGS and the recordings MB_EXTRA links to
    # the work (other artists)
    if q.get('work'):
        wid = q['work'][0]
        BROWSES.append(('recording-of-work', wid, offset))
        found = []
        for a, recs in ARTIST_RECORDINGS.items():
            for r in recs if isinstance(recs, list) else []:
                if (r.get('work') or {}).get('id') == wid:
                    # ([3.323.0] F-COVEROLDER) with its first date ('date' of the recording, if any)
                    found.append({'id': uid('99999995', len(found)), 'title': r['title'], 'artist-credit': [{'name': '', 'joinphrase': '', 'artist': {'id': a, 'name': ''}}],
                                  **({'first-release-date': r['date']} if r.get('date') else {})})
        for x in MB_EXTRA.get(wid, []):
            if x.get('target-type') == 'recording' and x.get('recording'):
                found.append({'id': x['recording']['id'], 'title': x['recording'].get('title', ''), 'artist-credit': []})
        return {'recording-count': len(found), 'recording-offset': offset, 'recordings': found[offset:offset + limit]}
    recs = ARTIST_RECORDINGS.get(artist, [])
    if isinstance(recs, int):
        page = [{'id': uid('99999999', k), 'title': f'Recording {k}', 'relations': []} for k in range(offset, min(recs, offset + limit))]
        return {'recording-count': recs, 'recording-offset': offset, 'recordings': page}
    page = [{'id': uid('99999998', offset + k), 'title': r['title'],
             'relations': [{'target-type': 'work', 'type': 'performance', 'work': r['work']}] if r.get('work') else []}
            for k, r in enumerate(recs[offset:offset + limit])]
    return {'recording-count': len(recs), 'recording-offset': offset, 'recordings': page}
# Areas of the places in COMPANIES, for the search with an area ("Abbey Road Studios, London")
PLACE_AREAS = {'Abbey Road Studios': 'London'}
# [3.22.2] areas: the area each one is part of (gid → name)
AREA_PARENTS = {}
# [3.32.9] places and areas with what they are part of (live comments, item 113): PLACE_AREAS place gid → area gid; AREA_INFO
# area gid → {'name', 'type', 'iso1': [...], 'iso2': [...], 'parent': gid}
PLACE_AREAS = {}
# [3.88.0] events with their places (Z-FPL2): gid → {'name', 'begin', 'end', 'aliases', 'places': [(place gid, name)]}
EVENT_INFO = {}
AREA_INFO = {}
# [3.32.10] MusicBrainz's /ws/js/release/<gid>?inc=rels recordings (a test sets the answer) and the edits sent to /ws/js/edit/create
WS_JS_RELEASE = {}
EDITS_POSTED = []
EDIT_HOLD = None  # [3.277.0] a list: the requests to /ws/js/edit/create are kept there unanswered – the test answers them (F-LIVEPOSTTIME)


def fold(x):
    """A name as MusicBrainz' search compares it: lower case, without accents and punctuation."""
    x = unicodedata.normalize('NFD', str(x).lower())
    return ' '.join(re.sub(r'[^\w]+', ' ', ''.join(c for c in x if not unicodedata.combining(c))).split())


def ws_search(kind, query):
    """MB search over the known artists and companies, and MB_SEARCH: a phrase ("artist:"Name"") finds that name,
    words ("artist:(a AND b) OR alias:(a AND b)") every name or alias with all of them (accents do not count)."""
    q = urllib.parse.parse_qs(query).get('query', [''])[0]
    # [3.319.0] (F-AREAABBR) an area by its ISO code ("iso:XE"): those of MB_SEARCH['area'] with that code
    iso = re.match(r'^\s*iso:(\w+)\s*$', q)
    if kind == 'area' and iso:
        hits = [x for x in MB_SEARCH.get('area', []) if iso.group(1) in x.get('iso-3166-1-codes', []) + x.get('iso-3166-2-codes', [])]
        return {'areas': hits, 'count': len(hits)}
    # [3.308.0] (F-TITLECITY) the events of an artist ("arid:<mbid>"): those of MB_SEARCH['event'] with that MBID in 'arids'
    if kind == 'event' and 'arid:' in q:
        ids = set(re.findall(r'arid:([0-9a-f-]{36})', q))
        hits = [x for x in MB_SEARCH.get('event', []) if ids & set(x.get('arids', []))]
        return {'events': hits, 'count': len(hits)}
    # [3.331.0] (F-LINKONLY) entries by their MBIDs ("arid:<mbid> OR arid:<mbid>", "laid:", "pid:") with their aliases (ALIASES)
    by_id = set(re.findall(r'\b(?:arid|laid|pid):([0-9a-f-]{36})', q))
    if by_id and kind in ('artist', 'label', 'place'):
        pool = list(ARTISTS.values()) if kind == 'artist' else [(g, n) for et, g, n in COMPANIES.values() if et == kind]
        pool += [(x['id'], x['name']) for x in MB_SEARCH.get(kind, [])]
        # ([3.356.0] F-LINKDOUBT) with what ARTIST_INFO has of it: the dates of its life, its area, type and comment (as MusicBrainz's search)
        hits = [{'id': g, 'name': n, 'score': 100, 'aliases': [{'name': a} for a in ALIASES.get(g, [])],
                 **{k: v for k, v in ARTIST_INFO.get(g, {}).items() if k in ('life-span', 'area', 'type', 'disambiguation')}} for g, n in pool if g in by_id]
        return {kind + 's': hits, 'count': len(hits)}
    words = re.search(r':\(([^)]*)\)', q)
    if words:
        need = [fold(w) for w in words.group(1).split(' AND ') if w.strip()]
        names = lambda x: [x['name']] + [a['name'] for a in x.get('aliases', [])]
        hit = lambda x: any(all(w in fold(n).split() for w in need) for n in names(x))
    # ([3.146.0] up to the first quotation mark that ends the phrase: "artist:"A B" OR alias:"A B"" is the name "A B")
    m = re.search(r'"((?:[^"\\]|\\.)*)"', q)
    name = (m.group(1) if m else q.split(':', 1)[-1]).replace('\\"', '"').strip().lower()
    items = []
    if kind == 'artist':
        items += [{'id': g, 'name': n, 'disambiguation': '', 'score': 100} for g, n in ARTISTS.values()]
    else:
        items += [{'id': g, 'name': n, 'disambiguation': '', 'score': 100, **({'area': {'name': PLACE_AREAS[n]}} if n in PLACE_AREAS else {})}
                  for et, g, n in COMPANIES.values() if et == kind]
    items += MB_SEARCH.get(kind, [])
    if words:
        hits = [x for x in items if hit(x)]
        # a place in an area ("place:(…) AND area:(…)"); [3.22.0] in a search of areas "area:" is the name itself
        area = kind != 'area' and re.search(r'area:\(([^)]*)\)', q)
        if area:
            want = [fold(w) for w in area.group(1).split(' AND ') if w.strip()]
            hits = [x for x in hits if all(w in fold((x.get('area') or {}).get('name', '')).split() for w in want)]
    else:
        hits = [x for x in items if x['name'].lower() == name or any(a['name'].lower() == name for a in x.get('aliases', []))
                or (PHRASE_IN_NAME and name and f' {fold(name)} ' in f' {fold(x["name"])} ')]
    # [3.42.4] the web service names the list of series "series"
    return {('series' if kind == 'series' else kind + 's'): hits, 'count': len(hits)}


# [3.335.0] (F-WRITERPUBLINK) a phrase finds the names it is a part of, word by word ("Lund" – "Lund Music"), as MusicBrainz's search; off: only that name
PHRASE_IN_NAME = False
# [3.21.0] web profiles MusicBrainz has for artists: url → (gid, name)
WEB_URLS = {}
# [3.149.0] (Z-WIKILINK) other entities MusicBrainz has a link of (a Wikidata item of a place): url → (entity type, gid, name)
WEB_ENTITIES = {}
# [3.149.0] (Z-WIKI) Wikipedia: (lang, title) → {'text': wikitext, 'qid': 'Q…', 'langlinks': [(lang, title)]}; the Wikidata items of
# linked articles (lang, title) → 'Q…'; Wikidata: 'Q…' → {'claims': {'P162': ['Q…']}, 'sitelinks': {'enwiki': 'Title'}, 'labels': {'en': '…'}}
WIKI_PAGES = {}
WIKI_QIDS = {}
# [3.149.0] (Z-WIKICOMP) the page of an article as Wikipedia shows it: (lang, title) → its HTML (the companion's tab)
WIKI_HTML = {}
# [3.150.0] (Z-QUICKFILL2) other releases of the release group: mbid → the release as the web service gives it
GROUP_RELEASES = {}
# [3.322.0] (F-CATNONEXTLINE) the catalogue numbers of a label's releases: label mbid → [catalogue number]
LABEL_CATNOS = {}
# [3.214.0] (Z-RGSOURCES) more releases of the group in the browse of the release group, as MusicBrainz gives them (url-rels, labels, media)
RG_BROWSE = []
# [3.273.0] (Z-OTHERISSUES) other releases looked up by their MBID (release/<mbid>?inc=recordings): mbid → the web service's answer
OTHER_RELEASES = {}
WD_ITEMS = {}
# [3.250.0] (Z-AREAUP) Wikidata's search: text → [{'id': 'Q…', 'label': …, 'description': …}]
WD_SEARCH = {}


def ws_url(query):
    qs = urllib.parse.parse_qs(query)
    out = []
    for res in qs.get('resource', []):
        if res in WEB_ENTITIES:
            et, gid, name = WEB_ENTITIES[res]
            out.append({'resource': res, 'relations': [{'target-type': et, et: {'id': gid, 'name': name, 'disambiguation': ''}}]})
            continue
        if res in WEB_URLS:
            gid, name = WEB_URLS[res]
            out.append({'resource': res, 'relations': [{'target-type': 'artist', 'artist': {'id': gid, 'name': name, 'disambiguation': 'artist with this link'}}]})
            continue
        bc = re.match(r'https?://([a-z0-9-]+\.bandcamp\.com)/?$', res)
        if bc and res in BC_ARTISTS:
            gid, name = BC_ARTISTS[res]
            out.append({'resource': res, 'relations': [{'target-type': 'artist', 'artist': {'id': gid, 'name': name, 'disambiguation': ''}}]})
            continue
        m = re.search(r'discogs\.com/(artist|label)/(\d+)', res)
        if not m:
            continue
        kind, i = m.group(1), int(m.group(2))
        rels = []
        if kind == 'artist' and i in ARTISTS:
            rels.append({'target-type': 'artist', 'artist': {'id': ARTISTS[i][0], 'name': ARTISTS[i][1], 'disambiguation': ''}})
        if kind == 'label' and i in COMPANIES:
            et, gid, name = COMPANIES[i]
            rels.append({'target-type': et, et: {'id': gid, 'name': name, 'disambiguation': ''}})
        rels += URL_EXTRA.get((kind, i), [])  # [3.355.0] (F-AMBIGHELP)
        if rels:
            out.append({'resource': res, 'relations': rels})
    return {'urls': out} if out else None


def js_entity(gid):
    for i, (g, n) in ARTISTS.items():
        if g == gid:
            return {'entityType': 'artist', 'id': i, 'gid': g, 'name': n, 'comment': '', 'sort_name': n}
    for i, (et, g, n) in COMPANIES.items():
        if g == gid:
            return {'entityType': et, 'id': i, 'gid': g, 'name': n, 'comment': ''}
    if gid == WORK1:
        return {'entityType': 'work', 'id': 7001, 'gid': gid, 'name': TITLES[0], 'comment': ''}
    # [3.49.0] works of MusicBrainz a test adds (gid → (id, title))
    if gid in JS_WORKS:
        return {'entityType': 'work', 'id': JS_WORKS[gid][0], 'gid': gid, 'name': JS_WORKS[gid][1], 'comment': ''}
    # [3.152.0] artists of MusicBrainz only /ws/js/entity knows (not the searches): gid → (id, name)
    if gid in JS_ARTISTS:
        return {'entityType': 'artist', 'id': JS_ARTISTS[gid][0], 'gid': gid, 'name': JS_ARTISTS[gid][1], 'comment': '', 'sort_name': JS_ARTISTS[gid][1]}
    return None


JS_WORKS = {}
JS_ARTISTS = {}


WORK_FORM = """<html><body><form>
<select name="edit-work.type_id"><option value=""></option><option value="17">Song</option><option value="1">Aria</option></select>
<select name="edit-work.languages.0"><optgroup label="Frequently used"><option value="120">English</option>
<option value="486">[No lyrics]</option></optgroup></select></form></body></html>"""

# --- Discogs -------------------------------------------------------------------------------------


def discogs_release():
    ex = lambda name, role, i, tracks='': {'name': name, 'anv': '', 'role': role, 'tracks': tracks, 'id': i, 'join': ''}
    return {
        'id': DISCOGS_ID, 'title': 'Testalbum', 'country': 'UK', 'year': 2001,
        'notes': 'Recorded March 1–3, 2001 at Abbey Road Studios. Mixed May 2001.',
        'artists': [{'name': 'Test Band', 'id': 2999, 'anv': '', 'role': '', 'join': ''}],
        'labels': [{'name': 'Sony', 'id': 1001, 'catno': 'X1', 'entity_type_name': 'Label'}],
        'companies': [{'name': 'Sony', 'entity_type_name': 'Phonographic Copyright (p)', 'id': 1001, 'catno': ''},
                      {'name': 'Abbey Road Studios', 'entity_type_name': 'Recorded At', 'id': 1002, 'catno': ''},
                      {'name': 'Pub Co', 'entity_type_name': 'Published By', 'id': 1003, 'catno': ''},
                      {'name': 'Other Pub', 'entity_type_name': 'Published By', 'id': 1004, 'catno': ''},
                      {'name': 'Ghost Pub', 'entity_type_name': 'Published By', 'id': 1005, 'catno': ''}],
        'extraartists': [ex('Bass Man', 'Bass', 3001), ex('Guitar Guy', 'Guitar', 3002), ex('Keys Guy', 'Synth', 3003, '2'),
                         ex('Drum Guy', 'Drums', 3004), ex('Bob Producer', 'Produced By', 3005), ex('Photo Guy', 'Photography By', 3006),
                         ex('Ann Rep', 'A&R Consultant', 3008)],
        'tracklist': [{'position': str(i + 1), 'title': t, 'type_': 'track', 'duration': '3:00',
                       'extraartists': [ex('Writer W', 'Written-By', 3007)] if i < 2 else [ex('Writer Z', 'Composed By', 3009)] if i == 2 else []}
                      for i, t in enumerate(TITLES)],
    }


def discogs_page():
    rows = ''.join(
        f'<tr data-track-position="{i + 1}"><td>{i + 1}</td><td>{t}'
        + ('<div>Written-By – <a href="/artist/3007-Writer-W">Writer W</a></div>' if i < 2 else '') + '</td></tr>'
        for i, t in enumerate(TITLES))
    credits = [('Bass', 3001, 'Bass Man'), ('Guitar', 3002, 'Guitar Guy'), ('Synth', 3003, 'Keys Guy'), ('Drums', 3004, 'Drum Guy'),
               ('Produced By', 3005, 'Bob Producer'), ('Photography By', 3006, 'Photo Guy'), ('A&amp;R Consultant', 3008, 'Ann Rep')]
    lis = ''.join(f'<li><span>{r}</span> – <a href="/artist/{i}-{n.replace(" ", "-")}">{n}</a></li>' for r, i, n in credits)
    # [Companion 1.10.1] the page writes "Phonographic Copyright ℗" (Discogs's data "(p)"), as the real page does (collected item Z-CR)
    comp = ''.join(f'<li><span>{r}</span> – <a href="/label/{i}-x">{n}</a></li>' for r, i, n in
                   [('Phonographic Copyright ℗', 1001, 'Sony'), ('Recorded At', 1002, 'Abbey Road Studios'), ('Published By', 1003, 'Pub Co')])
    return (f'<!doctype html><html><head><meta charset="utf-8"><title>Discogs</title>'
            f'<meta property="og:image" content="https://i.discogs.com/cover-{DISCOGS_ID}.png"></head><body><h1>Test Band – Testalbum</h1>'
            f'<div class="gallery"><a href="/release/{DISCOGS_ID}-Test-Band-Testalbum/image/1"><img src="https://i.discogs.com/cover-{DISCOGS_ID}.png" width="40"></a></div>'
            f'<section id="release-tracklist"><table>{rows}</table></section>'
            f'<section id="release-credits"><ul>{lis}</ul><h2>Companies, etc.</h2><ul>{comp}</ul></section></body></html>')


def dg_auth_header(acc=None):
    a = acc or DG_ACCESS or {}
    return f"Discogs token={a['token']}" if a.get('token') else f"Discogs key={a.get('key')}, secret={a.get('secret')}" if a.get('key') else ''


def _snake(name):
    return re.sub(r'[^A-Z0-9]+', '_', re.sub(r'\s*\((?:p|c)\)$', '', str(name)).upper()).strip('_')


def _secs(d):
    m = re.match(r'^(\d+):(\d{1,2})$', str(d or ''))
    return int(m.group(1)) * 60 + int(m.group(2)) if m else None


def dsdata_of(rel, kind='release', gallery=False, viewer=True):
    """[3.264.0] (Z-DGPAGE) The data of a page of discogs.com (<script id="dsdata">: Apollo's cache) for a release, an artist or a label
    of the API's form – as Discogs' pages have it (2026-12): references, LabelRelationship by labelRole, Barcode, ReleaseCredit, Track with
    TrackCredit and SubTrack, the notes as HTML, the first image (the gallery: all); with what the script must never take (the user signed
    in, collection, wantlist, listings, marketplace, recommendations)."""
    d = {}
    def artist_ref(x):
        i = int(x.get('id') or 0)
        if not i:
            return None
        key = 'Artist:{"discogsId":%d}' % i
        d.setdefault(key, {'__typename': 'Artist', 'discogsId': i, 'siteUrl': f'/artist/{i}-x', 'name': x.get('name') or ''})
        return {'__ref': key}
    def label_ref(x):
        i = int(x.get('id') or 0)
        key = 'Label:{"discogsId":%d}' % i
        d.setdefault(key, {'__typename': 'Label', 'discogsId': i, 'siteUrl': f'/label/{i}-x', 'name': x.get('name') or ''})
        return {'__ref': key}
    def credit(x, typ):
        return {'__typename': typ, 'displayName': x.get('name') or '', 'artist': artist_ref(x), 'nameVariation': x.get('anv') or None,
                'creditRole': x.get('role') or '', **({'applicableTracks': x.get('tracks') or None} if typ == 'ReleaseCredit' else {})}
    def html_of(text):
        t = _html.escape(str(text or ''), quote=False)
        t = re.sub(r'\[a=([^\]]+)\]', lambda m: f'<a href="https://www.discogs.com/artist/1-{m.group(1).replace(" ", "-")}"  target="_blank">{m.group(1)}</a>', t)
        return t.replace('\n', '<br>')
    if viewer:
        d['ROOT_QUERY'] = {'__typename': 'Query', 'viewer': {'__ref': 'User:{"id":"VXNlcjox"}'}}
        d['User:{"id":"VXNlcjox"}'] = {'__typename': 'User', 'id': 'VXNlcjox', 'username': DG_VIEWER, 'avatarUrl': f'https://i.discogs.com/avatar/{DG_VIEWER}.jpg'}
    else:
        d['ROOT_QUERY'] = {'__typename': 'Query', 'viewer': None}
    if kind == 'release':
        rid = int(rel['id'])
        n = [0]
        def track(t, sub=False):
            n[0] += 1
            key = ('SubTrack' if sub else 'Track') + ':{"id":"T%d-%d"}' % (rid, n[0])
            typ = {'heading': 'HEADING', 'index': 'INDEX'}.get(t.get('type_'), 'TRACK')
            x = {'__typename': 'SubTrack' if sub else 'Track', 'id': 'T%d-%d' % (rid, n[0]), 'title': t.get('title') or '',
                 'position': t.get('position') or None, 'durationInSeconds': _secs(t.get('duration')), 'primaryArtists': [],
                 'trackCredits': [credit(c, 'TrackCredit') for c in t.get('extraartists') or []]}
            if not sub:
                x['trackType'] = typ
                x['subTracks'] = [track(st, True) for st in t.get('sub_tracks') or []] or None
            d[key] = x
            return {'__ref': key}
        images = [im.get('uri') for im in rel.get('images') or [] if im.get('uri')]
        img_refs = []
        for k, u in enumerate(images if gallery else images[:1]):
            info = 'ImageInfo:{"sourceUrl":"%s"}' % u
            d[info] = {'__typename': 'ImageInfo', 'sourceUrl': u, 'webpUrl': u, 'width': 600, 'height': 600}
            ik = 'Image:{"id":"SW1hZ2U6%d"}' % (k + 1)
            d[ik] = {'__typename': 'Image', 'id': 'SW1hZ2U6%d' % (k + 1), 'nsfw': False, 'fullsize': {'__ref': info}, 'tiny': {'__ref': info}, 'thumbnail': {'__ref': info}}
            img_refs.append({'__typename': 'ImagesEdge', 'node': {'__ref': ik}})
        labels = ([{'__typename': 'LabelRelationship', 'catalogNumber': l.get('catno') or None, 'labelRole': 'LABEL', 'displayName': l.get('name'), 'label': label_ref(l)} for l in rel.get('labels') or []]
                  + [{'__typename': 'LabelRelationship', 'catalogNumber': l.get('catno') or None, 'labelRole': 'SERIES', 'displayName': l.get('name'), 'label': label_ref(l)} for l in rel.get('series') or []]
                  + [{'__typename': 'LabelRelationship', 'catalogNumber': c.get('catno') or None, 'labelRole': _snake(c.get('entity_type_name')), 'displayName': c.get('name'), 'label': label_ref(c)}
                     for c in rel.get('companies') or []])
        key = 'Release:{"discogsId":%d}' % rid
        d['Release:{"discogsId":99999999}'] = {'__typename': 'Release', 'discogsId': 99999999, 'title': 'Another release (recommended)', 'siteUrl': '/release/99999999-x'}
        d[key] = {
            '__typename': 'Release', 'discogsId': rid, 'title': rel.get('title') or '', 'blockedFromSale': False,
            'formats': [{'__typename': 'Format', 'name': f.get('name'), 'quantity': str(f.get('qty') or '1'), 'description': f.get('descriptions') or [], 'text': f.get('text') or None}
                        for f in rel.get('formats') or []],
            'listings({"first":0})': {'__typename': 'ListingsConnection', 'totalCount': 3}, 'lowestForSalePrice': {'amount': 12.5, 'currency': 'EUR'},
            'statistics': {'have': 10, 'want': 4}, 'dataQuality': 'CORRECT', 'visibility': 'PUBLIC',
            'siteUrl': f'/release/{rid}-Test-Band-Testalbum', 'country': rel.get('country') or '', 'released': str(rel.get('released') or rel.get('year') or ''),
            ('images({"first":2000})' if gallery else 'images({"first":1})'): {'__typename': 'ImagesConnection', 'edges': img_refs, 'totalCount': len(images)},
            'labels': labels,
            'collectionItems({"first":1})': {'edges': [{'node': {'notes': f'private note of {DG_VIEWER}', 'folder': 'Uncategorized'}}]} if viewer else {'edges': []},
            'inWantlist': viewer, 'myListings({"first":0})': {'totalCount': 0},
            'masterRelease': None,
            'barcodes': [{'__typename': 'Barcode', 'type': _snake(x.get('type')) if _snake(x.get('type')) != 'MATRIX_RUNOUT' else 'MATRIX_RUNOUT', 'description': x.get('description') or None, 'value': x.get('value') or ''}
                         for x in rel.get('identifiers') or []],
            'contributors': [{'username': DG_VIEWER}] if viewer else [],
            'releaseCredits': [credit(c, 'ReleaseCredit') for c in rel.get('extraartists') or []],
            'primaryArtists': [{'__typename': 'PrimaryArtist', 'displayName': a.get('name'), 'artist': artist_ref(a), 'nameVariation': a.get('anv') or None, 'joiningText': a.get('join') or ''}
                               for a in rel.get('artists') or []],
            'genres': rel.get('genres') or [], 'styles': rel.get('styles') or [],
            'notes': {'__typename': 'DiscogsMarkup', 'html({"allowUserAts":false,"allowUsers":false})': html_of(rel.get('notes'))},
            'tracks': [track(t) for t in rel.get('tracklist') or []],
            'marketplaceListings': [], 'videos': [], 'lists({"first":20})': {'totalCount': 0},
            'recommendations({"first":10})': {'edges': [{'node': {'__ref': 'Release:{"discogsId":99999999}'}}]},
            'reviews:{}': {'edges': [{'node': {'author': DG_VIEWER, 'text': 'great'}}]} if viewer else {'edges': []},
        }
        d['ROOT_QUERY'][f'release({{"discogsId":{rid}}})'] = {'__ref': key}
    elif kind == 'artist':
        i = int(rel['id'])
        key = 'Artist:{"discogsId":%d}' % i
        members = [{'__typename': 'GroupMember', 'artist': artist_ref(m), 'isActive': m.get('active', True)} for m in rel.get('members') or []]
        aliases = [artist_ref(a) for a in rel.get('aliases') or []]
        d[key] = {'__typename': 'Artist', 'discogsId': i, 'name': rel.get('name') or '', 'siteUrl': f'/artist/{i}-x', 'realName': rel.get('realname') or None,
                  'profile': {'__typename': 'DiscogsMarkup', 'html': html_of(rel.get('profile'))}, 'urls': rel.get('urls') or [],
                  'groups': [{'__typename': 'Group', 'discogsId': g['id'], 'isActive': g.get('active', True), 'name': g.get('name'), 'siteUrl': f"/artist/{g['id']}-x"} for g in rel.get('groups') or []],
                  'members': members, 'aliases': aliases, 'nameVariations': rel.get('namevariations') or [],
                  'listings({"last":0})': {'totalCount': 0}, 'videos': []}
    else:
        i = int(rel['id'])
        key = 'Label:{"discogsId":%d}' % i
        parent = rel.get('parent_label')
        d[key] = {'__typename': 'Label', 'discogsId': i, 'name': rel.get('name') or '', 'profile': {'__typename': 'DiscogsMarkup', 'html': html_of(rel.get('profile'))},
                  'contactInfo': {'__typename': 'DiscogsMarkup', 'html': html_of(rel.get('contact_info'))}, 'urls': rel.get('urls') or [],
                  'parentLabel': None, 'subLabels': [], 'siteUrl': f'/label/{i}-x'}
        if parent:
            pk = 'Label:{"discogsId":%d}' % int(parent['id'])
            d[pk] = {'__typename': 'Label', 'discogsId': int(parent['id']), 'name': ''}  # (the page has its reference only)
            d[key]['parentLabel'] = {'__ref': pk}
    return d


def dsdata_page(data, title='Discogs'):
    """A page of discogs.com with its data (as Discogs writes it: one script of JSON, "<" escaped)."""
    js = json.dumps({'data': data}, ensure_ascii=False).replace('<', '\\u003c')
    return (f'<!doctype html><html><head><meta charset="utf-8"><title>{_html.escape(title)}</title></head><body><div id="app"></div>'
            f'<script id="dsdata" type="application/json">{js}</script></body></html>')


def dg_web_page(path):
    """[3.264.0] The page of discogs.com for a path (DG_WEB_MODE 'dsdata'): a release (with its gallery), an artist, a label; None: 404."""
    m = re.match(r'^/release/(\d+)(?:-[^/]*)?(/image/[^/]+)?/?$', path)
    if m:
        rid = int(m.group(1))
        rel = DG_WEB_RELEASES.get(rid) or (discogs_release() if rid == DISCOGS_ID else DG_API.get(f'/releases/{rid}'))
        return dsdata_page(dsdata_of(rel, 'release', gallery=bool(m.group(2))), rel.get('title') or '') if rel else None
    m = re.match(r'^/(artist|label)/(\d+)', path)
    if m:
        x = DG_API.get(f'/{m.group(1)}s/{m.group(2)}')
        if x is None:
            x = {'id': int(m.group(2)), 'name': 'x', 'aliases': [], 'members': [], 'groups': []} if m.group(1) == 'artist' else None
        return dsdata_page(dsdata_of(x, m.group(1))) if x else None
    return None


# --- Pages ---------------------------------------------------------------------------------------

# [3.188.0] (Z-DSUPDATES) the test editor's state follows a dispatch later, as MusicBrainz's does (a case sets it)
ASYNC_EDITOR = False


def mb_edit_page():
    mediums = split_media([
        {'position': i + 1, 'number': str(i + 1), 'name': t,
         'recording': {'entityType': 'recording', 'gid': g, 'id': 5001 + i, 'name': t}} for i, (t, g) in enumerate(zip(TITLES, REC))], 'name')
    entity = {'entityType': 'release', 'gid': REL, 'id': 4001, 'name': 'Testalbum', 'mediums': mediums,
              'releaseGroup': {'entityType': 'release_group', 'gid': RG, 'id': 4101, 'name': 'Testalbum'}}
    async_js = 'true' if ASYNC_EDITOR else 'false'
    return f"""<!doctype html><html lang="en"><head><title>Edit relationships</title></head><body>
<div id="content"><h1>Testalbum</h1><div class="tabs"><a href="#">Overview</a></div>
<div id="editor">relationship editor</div><textarea id="edit-note-text"></textarea></div>
<script>
window.__dispatched = []; window.__removed = [];
let nextRelId = -1;
window.MB = {{
  linkedEntities: {json.dumps(LINKED)},
  tree: {{ fromDistinctAscArray: (a) => ({{ __tree: a }}) }},
  relationshipEditor: {{
    state: {{ entity: {json.dumps(entity)}, added: [], expandedMediums: new Map(), loadedTracks: new Map() }},
    getRelationshipStateId: () => nextRelId--,
    // [3.188.0] (Z-DSUPDATES) as MusicBrainz's editor: with ASYNC_EDITOR the state follows a dispatch only later (React reduces the
    // actions in their order and publishes the new state after the next render), not within the call
    dispatch(a) {{
      if ({async_js} && !this.__reducing) {{
        (this.__queue = this.__queue || []).push(a);
        if (!this.__timer) this.__timer = setTimeout(() => {{ this.__timer = null; const q = this.__queue; this.__queue = []; this.__reducing = true; try {{ q.forEach((x) => this.dispatch(x)); }} finally {{ this.__reducing = false; }} }}, 25);
        return;
      }}
      window.__dispatched.push(a);
      const st = this.state;
      if (a.type === 'update-relationship-state') {{
        const added = [...st.added];
        const oldId = a.oldRelationshipState ? a.oldRelationshipState.id : (a.newRelationshipState || {{}}).id;
        const i = added.findIndex((x) => x.id === oldId);
        if (a.newRelationshipState) {{ if (i >= 0) added[i] = a.newRelationshipState; else added.push(a.newRelationshipState); }}
        else if (i >= 0) added.splice(i, 1);
        // Relationships already in MusicBrainz (a test may put some into "existingRels"): changed ones leave it
        const existingRels = (st.existingRels || []).filter((x) => x.id !== oldId);
        this.state = {{ ...st, added, existingRels }};
      }} else if (a.type === 'remove-relationship') {{
        window.__removed.push(a.relationship);
        this.state = {{ ...st, added: st.added.filter((x) => x.id !== a.relationship.id) }};
      }}
    }},
  }},
}};
</script></body></html>"""


def mb_release_page():
    return '<!doctype html><html lang="en"><head><title>Testalbum</title></head><body><div id="content"><h1>Testalbum</h1></div></body></html>'


# [3.19.0] The release editor ("Edit release" /release/<MBID>/edit, "Add release" /release/add), built like MusicBrainz's
# own (2026-10): tabs, the external links editor (#external-links-editor: saved links as a.url, the last row an input),
# the buttons with "Enter edit" (#enter-edit, shown only on the tab "Edit note") and MB.releaseEditor.submissionInProgress
# (a knockout observable). Helpers for a test: __tab('edit-note'), __submit(gid, fail) (as "Enter edit" does: in progress,
# then the release page – or false again on an error); the release a new release becomes: window.__gid (default REL).
EDITOR_LINKS = {'edit': [f'https://www.discogs.com/release/{DISCOGS_ID}'], 'add': []}
# [3.19.1] a seeded "redirect_uri" (Harmony: its "Release Actions"): kind → URL; "Enter edit" then goes there with ?…&release_mbid=
EDITOR_REDIRECT = {}


def mb_release_editor_page(kind):
    links = EDITOR_LINKS.get(kind, [])
    rows = ''.join(f'<tr class="external-link-item"><td></td><td class="link-actions"></td><td><a class="url " href="{u}" target="_blank">{u}</a></td></tr>'
                   for u in links)
    rows += '<tr class="external-link-item"><td></td><td class="link-actions"></td><td><input class="value with-button" type="url" placeholder="Add link" value=""></td></tr>'
    title = 'Add release' if kind == 'add' else 'Testalbum'
    return f"""<!doctype html><html lang="en"><head><title>{title}</title></head><body><div id="content"><h1>{title}</h1>
<div id="release-editor"><ul><li><a href="#information">Release information</a></li><li><a href="#edit-note">Edit note</a></li></ul>
<div id="information"><table class="row-form" id="external-links-editor"><tbody>{rows}</tbody></table></div>
<div id="edit-note" style="display: none;"><textarea id="edit-note-text"></textarea></div>
<div class="buttons"><button type="button" id="enter-edit" class="positive" style="display: none;">Enter edit</button>
<button type="button" class="negative">Cancel</button><button type="button" data-click="nextTab">Next »</button></div></div></div>
<script>
(function () {{
  function obs(v) {{ const subs = []; const f = function (x) {{ if (!arguments.length) return v; v = x; subs.forEach((s) => s(x)); }};
    f.subscribe = (s) => subs.push(s); return f; }}
  window.MB = {{ releaseEditor: {{ submissionInProgress: obs(false), rootField: {{ release: obs({{}}) }}, redirectURI: {json.dumps(EDITOR_REDIRECT.get(kind, ''))} }} }};
  window.__tab = (id) => {{ for (const t of ['information', 'edit-note']) document.getElementById(t).style.display = t === id ? '' : 'none';
    document.getElementById('enter-edit').style.display = id === 'edit-note' ? '' : 'none'; }};
  window.__submit = (gid, fail) => {{ MB.releaseEditor.submissionInProgress(true);
    setTimeout(() => {{ if (fail) {{ MB.releaseEditor.submissionInProgress(false); return; }}
      if (MB.releaseEditor.redirectURI) {{ const a = document.createElement('a'); a.href = MB.releaseEditor.redirectURI;
        a.search += /^\\?/.test(a.search) ? '&' : '?'; a.search += 'release_mbid=' + gid; window.location.href = a.href; return; }}
      window.location.pathname = '/release/' + gid; }}, 300); }};
  document.getElementById('enter-edit').addEventListener('click', () => window.__submit(window.__gid || '{REL}', window.__fail));
}})();
</script></body></html>"""


def open_mb_any(ctx, url, gm_xhr=True, all_tabs=False):
    """[3.19.0] A MusicBrainz tab whose pages all get the main script (as a userscript manager does), also after a
    navigation of the page itself; only in the page, not in its frames. [3.19.1] Also on Harmony's pages; all_tabs: in every
    tab of the context (also those a link opens)."""
    pg = ctx.new_page()
    errs = errors_of(pg)
    # [3.19.2] GM_openInTab: the tabs the script opens are recorded in window.__gmTabs ([url, options])
    tabs = "window.__gmTabs = []; window.GM_openInTab = (url, opts) => { window.__gmTabs.push([url, opts || null]); return null; };"
    view = "if (/^musicbrainz\\.org$/.test(location.hostname)) { (%s)('full'); (%s)(%s); (%s)(%s); (%s)(%s); %s }" % (VIEW_PRESET, ENTRIES_PRESET, json.dumps(ENTRIES_VIEW), REMEMBER_PRESET, json.dumps(REMEMBER), DM_FOLD_PRESET, json.dumps(DM_FOLD),
                                                                                                               ('(%s)(%s);' % (IGN_ORDER_PRESET, json.dumps(IGN_ORDER)) if IGN_ORDER else '') + ('(%s)(%s);' % (MX_HEADS_PRESET, json.dumps(MX_HEADS)) if MX_HEADS else '') + ('(%s)(%s);' % (CHROME_PRESET, json.dumps(CHROME)) if CHROME else '') + ('(%s)(%s);' % (HEAD_SHRINK_PRESET, json.dumps(HEAD_SHRINK)) if HEAD_SHRINK is not None else '') + ('(%s)(%s);' % (STAGE_OPEN_MUST_PRESET, json.dumps(STAGE_OPEN_MUST)) if STAGE_OPEN_MUST is not None else '') + ('(%s)(%s);' % (TIP_DELAY_PRESET, json.dumps(TIP_DELAY)) if TIP_DELAY is not None else '')
                                                                                                               # ([3.301.0] the rules a case switches off on every MusicBrainz page too – the release page reads them: S767)
                                                                                                               + ('(%s)(%s);' % (RULES_PRESET, json.dumps(preset_ids())) if preset_ids() else ''))
    codes = ([GM_XHR_SHIM] if gm_xhr else []) + [tabs, view, MAIN]
    (ctx if all_tabs else pg).add_init_script(script="if (window.top === window && /^(musicbrainz\\.org|harmony\\.pulsewidth\\.org\\.uk)$/.test(location.hostname)) window.addEventListener('DOMContentLoaded', () => {"
                       " for (const code of %s) { const s = document.createElement('script'); s.textContent = code; document.documentElement.appendChild(s); } });"
                       % json.dumps(codes))
    pg.goto(url)
    return pg, errs


# --- Shared GM storage ---------------------------------------------------------------------------

class Store:
    def __init__(self):
        self.data = {}
        self.changes = []
        self.v = 0
        self.lock = threading.Lock()

    def set(self, k, val):
        with self.lock:
            old = self.data.get(k)
            self.data[k] = val
            self.v += 1
            self.changes.append({'v': self.v, 'k': k, 'old': old, 'new': val})

    def delete(self, k):
        with self.lock:
            old = self.data.pop(k, None)
            self.v += 1
            self.changes.append({'v': self.v, 'k': k, 'old': old, 'new': None})


STORE = Store()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, obj):
        body = json.dumps(obj).encode()
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST')
        self.send_header('Access-Control-Allow-Headers', '*')
        self.send_header('Access-Control-Allow-Private-Network', 'true')
        self.end_headers()

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        if u.path == '/get':
            self._send(STORE.data.get(q['k'][0]))
        elif u.path == '/list':
            self._send(list(STORE.data.keys()))
        elif u.path == '/version':
            self._send(STORE.v)
        elif u.path == '/changes':
            since = int(q['since'][0])
            self._send([c for c in STORE.changes if c['v'] > since])
        else:
            self._send(None)

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        n = int(self.headers.get('Content-Length') or 0)
        body = self.rfile.read(n).decode() if n else ''
        if u.path == '/set':
            STORE.set(q['k'][0], json.loads(body) if body else None)
        elif u.path == '/del':
            STORE.delete(q['k'][0])
        self._send(True)


SERVER = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
threading.Thread(target=SERVER.serve_forever, daemon=True).start()
PORT = SERVER.server_address[1]

GM_SHIM = """(function () {
  const BASE = 'http://127.0.0.1:%d';
  // [3.185.0] (Z-HANGNIGHT) a page that is being left asks the store nothing more: a synchronous request sent while the navigation
  // to the next page waits to be answered by the test (request interception) never came back, nor did the navigation – every call
  // to that page then waited for ever ("ytview", "cpremoved3131" stood still, about one run in five). The real GM storage is not
  // a request. A navigation that does not happen after all: asked again after 3 s.
  let leaving = false;
  window.addEventListener('beforeunload', () => { leaving = true; setTimeout(() => { leaving = false; }, 3000); });
  window.addEventListener('pagehide', () => { leaving = true; });
  const req = (m, p, body) => {
    if (leaving) return m === 'GET' && /^\/(?:list|changes)/.test(p) ? '[]' : m === 'GET' && p === '/version' ? '0' : 'null';
    const x = new XMLHttpRequest(); x.open(m, BASE + p, false); x.send(body == null ? null : body); return x.responseText;
  };
  window.GM_getValue = (k, d) => { const v = JSON.parse(req('GET', '/get?k=' + encodeURIComponent(k))); return v == null ? d : v; };
  window.GM_setValue = (k, v) => { req('POST', '/set?k=' + encodeURIComponent(k), JSON.stringify(v === undefined ? null : v)); };
  window.GM_deleteValue = (k) => { req('POST', '/del?k=' + encodeURIComponent(k), ''); };
  window.GM_listValues = () => JSON.parse(req('GET', '/list'));
  const listeners = [];
  window.GM_addValueChangeListener = (k, fn) => { listeners.push([k, fn]); return listeners.length; };
  let since = JSON.parse(req('GET', '/version'));
  setInterval(() => {
    const ch = JSON.parse(req('GET', '/changes?since=' + since));
    for (const c of ch) {
      since = Math.max(since, c.v);
      listeners.filter(([k]) => k === c.k).forEach(([, fn]) => { try { fn(c.k, c.old, c.new, true); } catch (e) { console.error(e); } });
    }
  }, 150);
  window.GM_openInTab = (url) => { (window.__opened = window.__opened || []).push(url); };
})();""" % PORT


def json_route(route, obj, status=200):
    if obj is None:
        route.fulfill(status=404, body='{}', content_type='application/json', headers={'Access-Control-Allow-Origin': '*'})
    else:
        route.fulfill(status=status, body=json.dumps(obj), content_type='application/json', headers={'Access-Control-Allow-Origin': '*'})


def install_routes(ctx):
    def mb(route):
        u = urllib.parse.urlparse(route.request.url)
        p = u.path
        if p == f'/release/{REL}/edit-relationships':
            return route.fulfill(body=mb_edit_page(), content_type='text/html')
        if p == f'/release/{REL}':
            return route.fulfill(body=mb_release_page(), content_type='text/html')
        if p == f'/release/{REL}/edit':
            return route.fulfill(body=mb_release_editor_page('edit'), content_type='text/html')
        if p == f'/release/{REL}/edit-annotation':
            return route.fulfill(body=ANNO_EDIT_PAGE, content_type='text/html')
        if p == '/release/add':
            return route.fulfill(body=mb_release_editor_page('add'), content_type='text/html')
        # [3.355.0] (F-MBBUSY) MusicBrainz busy for some requests
        if p.startswith(('/ws/2/', '/ws/js/')) and WS_BUSY:
            full = p + ('?' + u.query if u.query else '')
            for b in WS_BUSY:
                if b[1] > 0 and re.search(b[0], full):
                    b[1] -= 1
                    WS_BUSY_HITS.append((full, b[2]))
                    return route.fulfill(status=b[2], body='{}', content_type='application/json', headers={**({'Retry-After': str(b[3])} if b[3] is not None else {}), **({'X-RateLimit-Who': b[4]} if len(b) > 4 else {})})
        # [3.107.0, Z-ITREE] an instrument's "type of" relationships (when the tree of the workflow is not there)
        m = re.match(r'/ws/2/instrument/([0-9a-f-]{36})$', p)
        if m:
            INSTRUMENT_REQUESTS.append(m.group(1))
            name = next((a['name'] for a in ATTRS.values() if a['gid'] == m.group(1)), '')
            rels = [{'type': 'subtype', 'type-id': '40b2bd3f-1457-3ceb-810d-57f87f0f74f0', 'direction': d, 'target-type': 'instrument',
                     'instrument': {'id': g, 'name': next((a['name'] for a in ATTRS.values() if a['gid'] == g), '')}} for g, d in INSTRUMENT_RELS.get(m.group(1), [])]
            return json_route(route, {'id': m.group(1), 'name': name, 'relations': rels})
        if p == f'/ws/2/release/{REL}':
            # [3.17.3] a test can let the next lookups of the release fail (MusicBrainz busy: 503)
            if WS_FAIL.get('release', 0) > 0:
                WS_FAIL['release'] -= 1
                return route.fulfill(status=503, body='{}', content_type='application/json')
            return json_route(route, ws_release())
        # [3.150.0] (Z-QUICKFILL2) the other releases of the release group: browsed by it, each read as the web service gives it
        # [3.154.0] (Z-FIRSTNAME) a search of releases: "arid:<mbid> AND date:[from TO to]"
        if p == '/ws/2/release' and 'query=' in u.query:
            q = urllib.parse.parse_qs(u.query).get('query', [''])[0]
            ar = (re.search(r'arid:([0-9a-f-]{36})', q) or [None, ''])[1]
            yr = re.search(r'date:\[(\d{4}) TO (\d{4})\]', q)
            hits = [r for r in RELEASE_SEARCH if r[2] == ar and (not yr or int(yr.group(1)) <= r[1] <= int(yr.group(2)))]
            return json_route(route, {'releases': [{'id': g, 'date': str(y), 'release-group': {'id': g}} for g, y, _ in hits], 'count': len(hits)})
        # [3.322.0] (F-CATNONEXTLINE) the releases of a label, browsed, with their catalogue numbers (LABEL_CATNOS: label mbid → [catalogue number])
        if p == '/ws/2/release' and 'label=' in u.query:
            lab = urllib.parse.parse_qs(u.query).get('label', [''])[0]
            return json_route(route, {'releases': [{'id': uid('99999994', k), 'label-info': [{'catalog-number': c, 'label': {'id': lab, 'name': ''}}]}
                                                   for k, c in enumerate(LABEL_CATNOS.get(lab, []))], 'release-count': len(LABEL_CATNOS.get(lab, []))})
        if p == '/ws/2/release' and 'release-group=' in u.query:
            return json_route(route, {'releases': [{'id': REL}] + [{'id': k} for k in GROUP_RELEASES] + RG_BROWSE})
        if p.startswith('/ws/2/release/') and p[len('/ws/2/release/'):] in OTHER_RELEASES:
            return json_route(route, OTHER_RELEASES[p[len('/ws/2/release/'):]])
        if p.startswith('/ws/2/release/') and p[len('/ws/2/release/'):] in GROUP_RELEASES:
            return json_route(route, GROUP_RELEASES[p[len('/ws/2/release/'):]])
        m = re.match(r'/ws/2/label/([0-9a-f-]{36})', p)
        if m:
            # [3.124.0] (Z-WEBDOM) its web addresses in MusicBrainz (ENTITY_URLS: mbid → [url])
            if m.group(1) in LABEL_INFO:
                return json_route(route, {'id': m.group(1), **LABEL_INFO[m.group(1)]})
            return json_route(route, {'id': m.group(1), 'relations': ([r for r in PERSONAL_PUBLISHERS if r['label'] == m.group(1) and False] or [
                {'target-type': 'artist', 'type': PP_TYPE, 'direction': 'backward', 'begin': r.get('begin'), 'end': r.get('end'),
                 'artist': {'id': r['artist'], 'name': r['name']}} for r in PERSONAL_PUBLISHERS if r['label'] == m.group(1)])
                + [{'target-type': 'url', 'type': 'official homepage', 'url': {'resource': x}} for x in ENTITY_URLS.get(m.group(1), [])]})
        m = re.match(r'/ws/2/artist/([0-9a-f-]{36})', p)
        if m:
            # [3.39.9] "member of band" (BAND_MEMBERS: group → [member mbids]) in both directions
            a = m.group(1)
            band = [{'target-type': 'artist', 'type': 'member of band', 'direction': 'backward', 'artist': {'id': x, 'name': x}, 'attributes': MEMBER_ATTRS.get((a, x), [])} for x in BAND_MEMBERS.get(a, [])]
            band += [{'target-type': 'artist', 'type': 'member of band', 'direction': 'forward', 'artist': {'id': g, 'name': g}} for g, ms in BAND_MEMBERS.items() if a in ms]
            # [3.40.1] "is person" (IS_PERSON: legal name → [performance names]) in both directions
            band += [{'target-type': 'artist', 'type': 'is person', 'direction': 'backward', 'artist': {'id': x, 'name': x}} for x in IS_PERSON.get(a, [])]
            band += [{'target-type': 'artist', 'type': 'is person', 'direction': 'forward', 'artist': {'id': p, 'name': p}} for p, xs in IS_PERSON.items() if a in xs]
            # [3.54.0] the artist's data (ARTIST_INFO: type, gender, life-span, area, begin-area, country); ARTIST_LOOKUPS the lookups
            ARTIST_LOOKUPS.append((a, u.query))
            return json_route(route, {'id': a, **ARTIST_INFO.get(a, {}), 'relations': [
                {'target-type': 'label', 'type': PP_TYPE, 'direction': 'forward', 'label': {'id': r['label'], 'name': r['lname']}}
                for r in PERSONAL_PUBLISHERS if r['artist'] == a] + band
                + [{'target-type': 'url', 'type': 'official homepage', 'url': {'resource': x}} for x in ENTITY_URLS.get(a, [])]
                # [3.153.0] (Z-HOMESTUDIO) places of the artist (ARTIST_PLACES: mbid → [(place gid, name, type)])
                + [{'target-type': 'place', 'type': ty, 'direction': 'forward', 'place': {'id': g, 'name': n}} for g, n, ty in ARTIST_PLACES.get(a, [])]
                # [3.154.0] (Z-FIRSTNAME) other relationships between artists (ARTIST_RELS: mbid → [(type, direction, gid, name)]; 3.321.0: a fifth
                # element True – the relationship ended, a former member)
                + [{'target-type': 'artist', 'type': t[0], 'direction': t[1], 'artist': {'id': t[2], 'name': t[3]}, 'ended': bool(t[4]) if len(t) > 4 else False}
                   for t in ARTIST_RELS.get(a, [])]
                + [{'target-type': 'release', 'type': 'instrument', 'direction': 'forward', 'release': {'id': r, 'title': ''}} for r in ARTIST_RELEASES.get(a, [])]})
        m = re.match(r'/ws/2/work/([0-9a-f-]{36})', p)
        if m:
            return json_route(route, ws_work(m.group(1)))
        if p.startswith('/ws/2/release-group/'):
            return json_route(route, {'id': RG, 'relations': MB_EXTRA.get(RG, [])})
        if p in ('/ws/2/work', '/ws/2/recording') and ('artist' in urllib.parse.parse_qs(u.query) or (p == '/ws/2/recording' and 'work' in urllib.parse.parse_qs(u.query))):
            return json_route(route, ws_browse(p.rsplit('/', 1)[1], u.query))
        if p == '/ws/2/work':
            q = urllib.parse.parse_qs(u.query).get('query', [''])[0]
            WORK_QUERIES.append(q)
            # [3.49.0] (review) a search that fails (WS_FAIL['worksearch']: the next n answer 400, as a query MusicBrainz cannot read)
            if WS_FAIL.get('worksearch', 0) > 0:
                WS_FAIL['worksearch'] -= 1
                return route.fulfill(status=400, body='{"error": "bad query"}', content_type='application/json')
            ids = set(re.findall(r'arid:([0-9a-f-]{36})', q))
            # [3.49.0] also by the names of its artists (artist:"Sun Ra")
            names = set(fold(n) for n in re.findall(r'artist:"([^"]+)"', q))

            # [3.63.0] as the search of MusicBrainz: a phrase is found in a longer name too (artist:"Monk" → "Thelonious Monk"); ([3.357.0] its letters
            # with and without accents alike: "Handel" → "Georg Friedrich Händel")
            def in_name(name):
                tok = fold(name).split()
                return any(tok[k:k + len(n.split())] == n.split() for n in names for k in range(len(tok)))
            return json_route(route, {'works': [dict(w, score=100) for w in WORK_SEARCH
                                                if any(r.get('artist', {}).get('id') in ids or in_name(r.get('artist', {}).get('name', '')) for r in w.get('relations', []))]})
        # [3.88.0] an event with its aliases and places (EVENT_INFO: gid → {'name', 'begin', 'end', 'places': [(gid, name)]}; others: 404)
        m = re.match(r'/ws/2/event/([0-9a-f-]{36})$', p)
        if m and m.group(1) in EVENT_INFO:
            e = EVENT_INFO[m.group(1)]
            return json_route(route, {'id': m.group(1), 'name': e.get('name', ''), 'aliases': [{'name': n} for n in e.get('aliases', [])],
                                      'life-span': {'begin': e.get('begin'), 'end': e.get('end')},
                                      'relations': [{'type': 'held at', 'target-type': 'place', 'place': {'id': g, 'name': n}} for g, n in e.get('places', [])]})
        # [3.32.9] a place with its area; an area with its type, ISO codes and the area it is part of (AREA_INFO)
        m = re.match(r'/ws/2/place/([0-9a-f-]{36})$', p)
        if m and m.group(1) in PLACE_INFO:
            return json_route(route, {'id': m.group(1), **PLACE_INFO[m.group(1)]})
        if m and m.group(1) in PLACE_AREAS:
            a = AREA_INFO.get(PLACE_AREAS[m.group(1)], {})
            return json_route(route, {'id': m.group(1), 'area': {'id': PLACE_AREAS[m.group(1)], 'name': a.get('name', '')}})
        m = re.match(r'/ws/2/area/([0-9a-f-]{36})$', p)
        if m and m.group(1) in AREA_INFO:
            a = AREA_INFO[m.group(1)]
            par = a.get('parent')
            return json_route(route, {'id': m.group(1), 'name': a['name'], 'type': a.get('type', ''), 'iso-3166-1-codes': a.get('iso1', []), 'iso-3166-2-codes': a.get('iso2', []),
                                      'relations': [{'type': 'part of', 'direction': 'backward', 'target-type': 'area',
                                                     'area': {'id': par, 'name': AREA_INFO.get(par, {}).get('name', '')}}] if par else []})
        # [3.32.10] the release with the relationships of its recordings, as MusicBrainz's own pages read it
        if p == f'/ws/js/release/{REL}' and WS_JS_RELEASE:
            return json_route(route, WS_JS_RELEASE)
        if p == '/ws/js/edit/create' and route.request.method == 'POST':
            EDITS_POSTED.append(json.loads(route.request.post_data or '{}'))
            if EDIT_HOLD is not None:
                EDIT_HOLD.append(route)
                return None
            return json_route(route, {'edits': [{'edit_type': 72, 'response': 1, 'edit_id': 9000 + len(EDITS_POSTED)}]})
        # [3.22.2] an area with the area it is part of (AREA_PARENTS: gid → name)
        m = re.match(r'/ws/2/area/([0-9a-f-]{36})$', p)
        if m:
            parent = AREA_PARENTS.get(m.group(1))
            return json_route(route, {'id': m.group(1), 'relations': [{'type': 'part of', 'direction': 'backward', 'target-type': 'area',
                                                                       'area': {'id': uid('aaaaaaaa', 1), 'name': parent}}] if parent else []})
        m = re.match(r'/ws/2/(artist|label|place|area|event|series)$', p)
        if m:
            return json_route(route, ws_search(m.group(1), u.query))
        if p == '/ws/2/url':
            return json_route(route, ws_url(u.query))
        m = re.match(r'/ws/js/tracks/(\d+)$', p)
        if m:
            return json_route(route, js_tracks(int(m.group(1)), int((urllib.parse.parse_qs(u.query).get('page') or ['1'])[0])))
        m = re.match(r'/ws/js/entity/([0-9a-f-]{36})', p)
        if m:
            return json_route(route, js_entity(m.group(1)))
        if p == '/work/create':
            return route.fulfill(body=WORK_FORM, content_type='text/html')
        return route.fulfill(status=404, body='')

    def dg_api(route):
        p = urllib.parse.urlparse(route.request.url).path
        auth = route.request.headers.get('authorization')
        DG_API_CALLS.append((p, auth))
        # [3.264.0] (Z-DGAUTH) as Discogs since December 2026: only with the (fake) access
        if DG_API_AUTH == 'auth' and auth != dg_auth_header():
            return json_route(route, {'message': 'You must authenticate to access this resource.'}, status=401)
        if p in DG_API_STATUS:
            return json_route(route, {'message': 'status of the test'}, status=DG_API_STATUS[p])
        # a test's own answers (path → JSON, None: 404)
        if p in DG_API:
            return json_route(route, DG_API[p])
        if p == f'/releases/{DISCOGS_ID}':
            return json_route(route, discogs_release())
        m = re.match(r'/(artists|labels)/(\d+)', p)
        if m:
            return json_route(route, {'id': int(m.group(2)), 'name': 'x', 'aliases': [], 'members': [], 'groups': []})
        return json_route(route, None)

    def dg_web(route):
        p = urllib.parse.urlparse(route.request.url).path
        cors = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*'}
        if DG_WEB_MODE == 'dsdata':
            anon = route.request.headers.get('x-test-anonymous') == '1'
            DG_WEB_CALLS.append((p, anon))
            if ('anon' if anon else 'login') in DG_WEB_BLOCK:
                return route.fulfill(status=403, body='<!doctype html><html><head><title>Just a moment...</title></head><body>Cloudflare</body></html>',
                                     content_type='text/html', headers=cors)
            page = dg_web_page(p)
            if page is None:
                return route.fulfill(status=404, body='<!doctype html><html><body>404</body></html>', content_type='text/html', headers=cors)
            return route.fulfill(body=page, content_type='text/html', headers=cors)
        if p.startswith(f'/release/{DISCOGS_ID}'):
            return route.fulfill(body=discogs_page(), content_type='text/html')
        return route.fulfill(body='<!doctype html><html><body><h1>Discogs</h1></body></html>', content_type='text/html')

    ctx.route('https://musicbrainz.org/**', mb)

    def harmony(route):
        # [3.19.1] Harmony's "Release Actions", built like its own page (2026-10): actions as div.action with an icon
        u = urllib.parse.urlparse(route.request.url)
        if u.path != '/release/actions':
            return route.fulfill(status=404, body='')
        mbid = urllib.parse.parse_qs(u.query).get('release_mbid', [''])[0]
        rel = f'https://musicbrainz.org/release/{mbid}'
        acts = ('<div class="action"><svg class="icon"></svg><p><a href="../release?x=1">Switch to Release Lookup</a></p></div>'
                f'<div class="action"><svg class="icon"></svg><p><a href="{rel}">Open in MusicBrainz</a></p></div>'
                f'<div class="action"><svg class="icon"></svg><div><p><a href="{rel}/add-cover-art">Add cover art</a></p></div></div>'
                '<figure class="cover-image">cover</figure>') if mbid else '<form><input name="release_mbid"></form>'
        return route.fulfill(body=f'<!doctype html><html><head><title>Release Actions – Harmony</title></head><body><main><h2>Release Actions</h2>{acts}</main></body></html>',
                             content_type='text/html')
    ctx.route('https://harmony.pulsewidth.org.uk/**', harmony)

    # [3.33.0] files on GitHub (RAW_GITHUB: path → text; others 404), e.g. the mapping file the script fetches itself
    def raw_github(route):
        u = urllib.parse.urlparse(route.request.url)
        # ([3.107.0, Z-ITREE] the instruments' tree of the data branch counted apart: ITREE_REQUESTS)
        (ITREE_REQUESTS if u.path == ITREE_PATH else RAW_REQUESTS).append(route.request.url)
        text = RAW_GITHUB.get(u.path)
        if text is None and u.path == ITREE_PATH and not ITREE_OFF[0]:
            text = itree_file()
        if text is None:
            return route.fulfill(status=404, body='404: Not Found', headers={'Access-Control-Allow-Origin': '*'})
        return route.fulfill(body=text, content_type='text/plain', headers={'Access-Control-Allow-Origin': '*'})
    ctx.route('https://raw.githubusercontent.com/**', raw_github)

    # [3.34.1] the Cover Art Archive: /release/<mbid> (the list, 404 without images) and the files (<id>.jpg, <id>-250.jpg, -1200.jpg)
    def caa(route):
        u = urllib.parse.urlparse(route.request.url)
        CAA_REQUESTS.append(u.path)
        cors = {'Access-Control-Allow-Origin': '*'}
        m = re.match(r'^/release/([0-9a-f-]{36})/?$', u.path)
        if m:
            art = COVER_ART if m.group(1) == REL else OTHER_ART.get(m.group(1), [])
            if not art:
                return route.fulfill(status=404, body='Not Found', headers=cors)
            base = f'http://coverartarchive.org/release/{m.group(1)}'
            images = [{'id': i, 'types': types, 'front': 'Front' in types, 'back': 'Back' in types, 'comment': comment, 'approved': True, 'edit': 1,
                       'image': f'{base}/{i}.jpg', 'thumbnails': {'250': f'{base}/{i}-250.jpg', '500': f'{base}/{i}-500.jpg', '1200': f'{base}/{i}-1200.jpg',
                                                                  'small': f'{base}/{i}-250.jpg', 'large': f'{base}/{i}-500.jpg'}}
                      for i, types, comment, w, h in art]
            return route.fulfill(body=json.dumps({'images': images, 'release': f'https://musicbrainz.org/release/{m.group(1)}'}), content_type='application/json', headers=cors)
        m = re.match(r'^/release/[0-9a-f-]{36}/(\d+)(?:-(\d+))?\.jpg$', u.path)
        hit = m and next((x for x in COVER_ART + [y for v in OTHER_ART.values() for y in v] if str(x[0]) == m.group(1)), None)
        if not hit:
            return route.fulfill(status=404, body='Not Found', headers=cors)
        w, h = hit[3], hit[4]
        if m.group(2):
            k = min(1, int(m.group(2)) / max(w, h))
            w, h = max(1, round(w * k)), max(1, round(h * k))
        return route.fulfill(body=png_of(w, h), content_type='image/png', headers=cors)
    ctx.route('https://coverartarchive.org/**', caa)

    def jsdelivr(route):
        m = re.match(r'^https://cdn\.jsdelivr\.net/npm/pdfjs-dist@[^/]+/(.+)$', route.request.url)
        if m:
            PDFJS_REQUESTS.append(route.request.url)
            f = PDFJS_DIR / m.group(1) if PDFJS_DIR else None
            if f and f.is_file():
                return route.fulfill(body=f.read_bytes(), content_type='text/javascript' if f.suffix in ('.mjs', '.js') else 'application/octet-stream',
                                     headers={'Access-Control-Allow-Origin': '*'})
            return route.fulfill(status=404, body='', headers={'Access-Control-Allow-Origin': '*'})
        TESSERACT_REQUESTS.append(route.request.url)
        if TESSERACT_FAKE and '/tesseract.js@' in route.request.url and route.request.url.endswith('/tesseract.min.js'):
            return route.fulfill(body=FAKE_TESSERACT, content_type='application/javascript', headers={'Access-Control-Allow-Origin': '*'})
        return route.fulfill(status=404, body='', headers={'Access-Control-Allow-Origin': '*'})
    ctx.route('https://cdn.jsdelivr.net/**', jsdelivr)
    ctx.route('https://api.discogs.com/**', dg_api)
    ctx.route('https://www.discogs.com/**', dg_web)

    def bc_web(route):
        u = urllib.parse.urlparse(route.request.url)
        page = BC_PAGES.get(f'{u.scheme}://{u.netloc}{u.path}')
        if page is None:
            return route.fulfill(status=404, body='', headers={'Access-Control-Allow-Origin': '*'})
        return route.fulfill(body=page, content_type='text/html', headers={'Access-Control-Allow-Origin': '*'})

    ctx.route(re.compile(r'https://[a-z0-9-]+\.bandcamp\.com/.*'), bc_web)

    def yt_web(route):
        u = urllib.parse.urlparse(route.request.url)
        vid = (urllib.parse.parse_qs(u.query).get('v') or [''])[0]
        page = YT_PAGES.get(vid) if u.path == '/watch' else None
        if page is None:
            return route.fulfill(status=404, body='', headers={'Access-Control-Allow-Origin': '*'})
        return route.fulfill(body=page, content_type='text/html', headers={'Access-Control-Allow-Origin': '*'})

    ctx.route('https://www.youtube.com/**', yt_web)

    # [3.149.0] (Z-WIKI) Wikipedia's API (an article: its wikitext, Wikidata item and other languages; linked articles: their items)
    def wp_api(route):
        u = urllib.parse.urlparse(route.request.url)
        lang = u.netloc.split('.')[0]
        q = dict(urllib.parse.parse_qsl(u.query))
        hdr = {'Access-Control-Allow-Origin': '*'}
        if u.path.startswith('/wiki/'):
            title = urllib.parse.unquote(u.path[6:]).replace('_', ' ')
            page = WIKI_HTML.get((lang, title))
            if page is None:
                return route.fulfill(status=404, body='', headers=hdr)
            return route.fulfill(body=page, content_type='text/html', headers=hdr)
        if u.path != '/w/api.php':
            return route.fulfill(status=404, body='', headers=hdr)
        titles = q.get('titles', '').split('|')
        if 'revisions' in q.get('prop', ''):
            pg = WIKI_PAGES.get((lang, titles[0]))
            if pg is None:
                return json_route(route, {'query': {'pages': [{'title': titles[0], 'missing': True}]}})
            page = {'title': titles[0], 'revisions': [{'slots': {'main': {'content': pg['text']}}}],
                    'langlinks': [{'lang': a, 'title': b} for a, b in pg.get('langlinks', [])]}
            if pg.get('qid'):
                page['pageprops'] = {'wikibase_item': pg['qid']}
            return json_route(route, {'query': {'pages': [page]}})
        pages = [dict({'title': t}, **({'pageprops': {'wikibase_item': WIKI_QIDS[(lang, t)]}} if (lang, t) in WIKI_QIDS else {})) for t in titles if t]
        return json_route(route, {'query': {'pages': pages}})

    ctx.route(re.compile(r'https://[a-z-]+\.wikipedia\.org/.*'), wp_api)

    def wd_web(route):
        u = urllib.parse.urlparse(route.request.url)
        m = re.match(r'/wiki/Special:EntityData/(Q\d+)\.json', u.path)
        if m:
            it = WD_ITEMS.get(m.group(1))
            if it is None:
                return route.fulfill(status=404, body='', headers={'Access-Control-Allow-Origin': '*'})
            claims = {p: [{'mainsnak': {'datavalue': {'value': {'id': x}}}} for x in v] for p, v in it.get('claims', {}).items()}
            return json_route(route, {'entities': {m.group(1): {'claims': claims, 'sitelinks': {k: {'title': t} for k, t in it.get('sitelinks', {}).items()}}}})
        if u.path == '/w/api.php':
            q = dict(urllib.parse.parse_qsl(u.query))
            # [3.250.0] (Z-AREAUP) Wikidata's search of items: WD_SEARCH (text → [{'id', 'label', 'description'}])
            if q.get('action') == 'wbsearchentities':
                return json_route(route, {'search': WD_SEARCH.get(q.get('search', ''), [])})
            ents = {i: {'labels': {k: {'value': v} for k, v in WD_ITEMS.get(i, {}).get('labels', {}).items()}} for i in q.get('ids', '').split('|') if i}
            return json_route(route, {'entities': ents})
        return route.fulfill(status=404, body='', headers={'Access-Control-Allow-Origin': '*'})

    ctx.route('https://www.wikidata.org/**', wd_web)
    png = bytes.fromhex('89504e470d0a1a0a0000000d4948445200000001000000010806000000'
                        '1f15c4890000000d49444154789c6360f8cf00000301010018dd8db40000000049454e44ae426082')
    ctx.route('https://i.discogs.com/**', lambda route: route.fulfill(body=png, content_type='image/png'))


LAUNCH_ARGS = ['--disable-web-security',
               '--disable-features=BlockInsecurePrivateNetworkRequests,PrivateNetworkAccessSendPreflights,PrivateNetworkAccessRespectPreflightResults']


def add_mapping(ctx):
    """[3.33.0] The mapping file as the userscript manager gives it (@resource mapping: GM_getResourceText), unless
    MAPPING_SHIM_OFF; [3.34.0] the languages file too (@resource languages), unless LANGUAGES_SHIM_OFF. For a context made
    without new_context (another browser language, a screenshot) as well."""
    files = {}
    if not MAPPING_SHIM_OFF:
        files['mapping'] = MAPPING_TEXT
    if not LANGUAGES_SHIM_OFF:
        files['languages'] = LANGUAGES_TEXT
    if files:
        ctx.add_init_script(script="if (typeof window.GM_getResourceText !== 'function') { const files = %s; window.GM_getResourceText = (name) => (name in files ? files[name] : null); }"
                            % json.dumps(files))


def _goto_again(page):
    first = page.goto
    # (what the page still waits for when a navigation does not end: printed with the note)
    pending = {}
    page.on('request', lambda r: pending.__setitem__(id(r), r.url))
    page.on('requestfinished', lambda r: pending.pop(id(r), None))
    page.on('requestfailed', lambda r: pending.pop(id(r), None))

    def waiting():
        return sorted(set(u[:90] for u in pending.values()))[:8]

    def goto(url, **kw):
        for attempt in (1, 2, 3):
            try:
                return first(url, **kw)
            except Exception as e:  # noqa: BLE001 – only the timeout is tried again
                if 'Timeout' not in str(e) or attempt == 3:
                    raise
                print(f'   (navigation to {url} did not end – attempt {attempt + 1}; from {page.url[:70]}; still waiting for: {waiting()})')
    page.goto = goto
    first_reload = page.reload

    def reload(**kw):
        for attempt in (1, 2, 3):
            try:
                return first_reload(**kw)
            except Exception as e:  # noqa: BLE001
                if 'Timeout' not in str(e) or attempt == 3:
                    raise
                print(f'   (loading the page again did not end – attempt {attempt + 1}; {page.url[:70]}; still waiting for: {waiting()})')
    page.reload = reload


def new_context(browser):
    extra = {'reduced_motion': 'reduce'} if NO_ANIM else {}
    ctx = browser.new_context(viewport={'width': 1500, 'height': 1000}, accept_downloads=True, **extra)
    # [3.173.0] (F-TESTWAITS) on a busy computer a navigation now and then never ends ("load" does not come: tracksdrop,
    # marksrelease, once a whole file stood still) – a page of this context tries a second and a third time
    ctx.on('page', _goto_again)
    if NO_ANIM:
        ctx.add_init_script(script=f'({NO_ANIM_INIT})({json.dumps(NO_ANIM_CSS)})')
    install_routes(ctx)
    add_mapping(ctx)
    # [3.273.0] (Z-GLOBALSET, S718) a new context is a new browser: the settings MusicBrainz keeps in the manager's storage too start empty
    for k in ('dci-lang', 'dci-tip-delay', 'dci-rules-off'):
        STORE.data.pop(k, None)
    ctx.add_init_script(script=CHIP_TEXT_INIT)
    # [3.268.0] (Z-ASKLOOK, S705) the questions the browser asked until 3.267.0 are asked in the dashboard: answered as a browser's question was
    ctx.expose_binding('__dciDialog', _dci_dialog)
    ctx.add_init_script(script=ASK_DIALOG_INIT)
    return ctx


# [3.268.0] (Z-ASKLOOK, S705; D4) The questions the browser asked until 3.267.0 (confirm) are windows of the dashboard now ([3.273.0] Z-WINASK, S716:
# also over the windows of the script). For the cases written
# before, such a window is answered as its browser's question was: each handler a case gave the page for "dialog" (pg.on / pg.once) is called
# with a dialog of the window's text (data-msg: the browser's text) – accept() clicks the main answer, dismiss() the last; with none: the last
# (Playwright dismisses a browser's question nobody handles). A case of the new windows (an attribute data-noauto on <html>) answers itself.
from playwright.sync_api._generated import Page as _SyncPage

_page_on0, _page_once0 = _SyncPage.on, _SyncPage.once


def _page_on(self, event, f):
    if event == 'dialog':
        self._impl_obj.__dict__.setdefault('_dci_dialogs', []).append([f, False])
    return _page_on0(self, event, f)


def _page_once(self, event, f):
    if event == 'dialog':
        self._impl_obj.__dict__.setdefault('_dci_dialogs', []).append([f, True])
    return _page_once0(self, event, f)


_SyncPage.on, _SyncPage.once = _page_on, _page_once


class _AskDialog:
    """What a case's handler gets for a question of the dashboard: as Playwright's dialog of the browser."""
    type = 'confirm'
    default_value = ''

    def __init__(self, message):
        self.message = message
        self.answer = None

    def accept(self, prompt_text=None):
        self.answer = 'accept'

    def dismiss(self):
        self.answer = 'dismiss'


def _dci_dialog(source, message):
    page = source.get('page')
    impl = getattr(page, '_impl_obj', page)
    handlers = getattr(impl, '_dci_dialogs', None) or []
    d = _AskDialog(message)
    for h in list(handlers):
        try:
            h[0](d)
        except Exception as e:  # the case's handler: as with a dialog of the browser
            print('dialog handler:', e)
        if h[1]:
            handlers.remove(h)
    return d.answer or 'dismiss'


ASK_DIALOG_INIT = """(() => { if (window.top !== window) return; const seen = new WeakSet();
  new MutationObserver(() => { const p = document.querySelector('#dci-overlay [data-el=ask] .dci-ask2[data-msg], .dci-winask .dci-ask2[data-msg]');
    if (!p || seen.has(p) || document.documentElement.hasAttribute('data-noauto') || !window.__dciDialog) return; seen.add(p);
    window.__dciDialog(p.dataset.msg).then((a) => { if (!p.isConnected) return; const b = a === 'accept' ? p.querySelector('.dci-dgask-main') : p.querySelector('[data-ask=no]'); if (b) b.click(); });
  }).observe(document, { childList: true, subtree: true }); })();"""


# [3.239.0] (Z-POOLCOMPACT, S592, S593) the chips of the pools are short ("🎙️1 · 2016-05-27/28 5"); their whole text is their aria-label
# ("Performance 1 · 2016-05-27 – 2016-05-28 – 5 rows"). The cases written before read the text as it was ("Performance 1 · 2016-05-27 –
# 2016-05-28 5 rows") with window.__chipText(chip or its button) – in every page of a context, also after a reload
CHIP_TEXT_INIT = ("""window.__chipText = (el) => { const b = el.matches('.dci-chip-main') ? el : el.querySelector('.dci-chip-main');
  const l = b && b.getAttribute('aria-label'); if (!l) return el.textContent;
  const old = l.replace(/ – (\\d+ (?:rows?|tracks?))$/, ' $1'); return b === el ? old : el.textContent.replace(b.textContent, ' ' + old + ' '); };""")


# ((3.77.0, review) every error of a page in this run of a case: caserun does not run a case again that had one)
PAGE_ERRORS = []


def errors_of(pg):
    errs = []

    def on_error(e):
        # [3.173.0] (F-TESTWAITS) the storage of the test page (GM values through a local server, synchronously) cannot answer while
        # the page goes – an error of the test page, not of the script (a userscript manager stores without a request)
        if 'Synchronous XHR in page dismissal' in str(e) and '127.0.0.1' in str(e):
            return
        errs.append(str(e))
        PAGE_ERRORS.append(str(e))
    pg.on('pageerror', on_error)
    return errs


def with_companion(pg):
    pg.add_script_tag(content=GM_SHIM)
    pg.add_script_tag(content=SYNC)


# [3.27.0] the tests were written for the full view of the entries; the compact view has a test of its own ([3.27.2] full is
# the default again – the preset stays, harmless)
# [3.34.23] … and the arrow at "Compact | Full" (item 143) as seen – it stands below the head; t_ui_head.py compacthint tests it
VIEW_PRESET = "(v) => { if (!localStorage.getItem('dci-store-epoch')) localStorage.setItem('dci-store-epoch', '4'); if (localStorage.getItem('dci-view') === null) localStorage.setItem('dci-view', JSON.stringify(v)); if (localStorage.getItem('dci-hint-compact') === null) localStorage.setItem('dci-hint-compact', 'true'); }"
# [3.34.29] the entries as before ("legacy": a row per role, nothing joined) for the cases written before E4; the cases of the
# matrix set ENTRIES_VIEW = 'matrix' (the default of the script) before they open the page
ENTRIES_VIEW = 'legacy'
# (with the generation of the stored data: without it the script clears what is stored when it starts)
ENTRIES_PRESET = "(v) => { if (v !== 'legacy' || localStorage.getItem('dci-entries-view') !== null) return; if (!localStorage.getItem('dci-store-epoch')) localStorage.setItem('dci-store-epoch', '4'); localStorage.setItem('dci-entries-view', JSON.stringify(v)); }"

# [3.36.0] what is stored for a release (pools, matrix, the choices of the import, the rows) is only remembered with
# ⚙ Settings → Cache → "Remember changes and import settings per release" (off by default); the tests written before it
# expect it on: REMEMBER = True switches it on before the script starts (unless the browser has it stored already); the cases
# of t_ui_settings.py 'cache' set REMEMBER = False to see the script's default
REMEMBER = True
# [3.342.0] (F-LOOKUPCACHE, S963) the look-ups kept in the browser: off in the tests (each page asks the harness anew, as before) – a case of the
# store sets LOOKUP_CACHE = True (the script's default: a day); a page that set its own time keeps it
LOOKUP_CACHE = False
# [3.345.0] (F-LEAVEWARN, S972) the browser's question before the page goes after an import: off in the tests (they reload and leave pages) – a case of
# it sets LEAVE_WARN = True (the script's default)
LEAVE_WARN = False
LEAVE_PRESET = ("(on) => { const k = 'dci-leave-warn'; if (on) { if (localStorage.getItem(k) === 'false') localStorage.removeItem(k); }"
                " else if (localStorage.getItem(k) === null) localStorage.setItem(k, 'false'); }")
# [3.343.0] (F-ANNOCOPY, S965) the annotation of the release (/ws/2/release/<gid>?inc=annotation): a text, or None (none)
REL_ANNOTATION = None
# [3.343.0] (F-ANNOCLEAN, S966) MusicBrainz's form "Edit annotation" of the release, as plain as its fields
ANNO_EDIT_PAGE = ('<!doctype html><html><head><title>Edit annotation</title></head><body><div id="content"><h1>Edit annotation</h1><form method="post">'
                  '<textarea name="edit-annotation.text" rows="10"></textarea><input name="edit-annotation.changelog" type="text">'
                  '<button type="submit">Enter edit</button></form></div></body></html>')
LOOKUP_PRESET = ("(on) => { const k = 'dci-lookup-hours'; if (on) { if (localStorage.getItem(k) === '0') localStorage.removeItem(k); }"
                 " else if (localStorage.getItem(k) === null) localStorage.setItem(k, '0'); }")
REMEMBER_PRESET = "(on) => { if (!on || localStorage.getItem('dci-remember-on') !== null) return; if (!localStorage.getItem('dci-store-epoch')) localStorage.setItem('dci-store-epoch', '4'); localStorage.setItem('dci-remember-on', 'true'); }"


# [3.32.0] built-in rules switched off before the script starts, unless the browser has stored switched rules already
# (e.g. ['D022'] for the cases about periods and "choose", written before D022 placed what the days have in common)
# [3.40.9] "Fold bar after Apply" (Z-PF, on in the script) off for the cases written before it: they work on in the open bar
# after "Apply"; a case of the folding sets DM_FOLD = True
DM_FOLD = False
# [3.217.0] the lines left out are grouped by reason by default (S449); the cases written before read them as one list in the
# order of the page – IGN_ORDER = 'why' (or None) for the cases of the grouping
IGN_ORDER = 'page'
IGN_ORDER_PRESET = "(v) => { if (v && localStorage.getItem('dci-ign-order') === null) localStorage.setItem('dci-ign-order', JSON.stringify(v)); }"
DM_FOLD_PRESET = "(on) => { if (on || localStorage.getItem('dci-dm-fold') !== null) return; if (!localStorage.getItem('dci-store-epoch')) localStorage.setItem('dci-store-epoch', '4'); localStorage.setItem('dci-dm-fold', 'false'); }"

# [3.57.0] rule S083 (an existing work is not supplemented) was off for every case: many cases stage work credits on WORK1, a work
# MusicBrainz has. [3.171.0] (F-TESTSWITCH) The cases run with the rules as a new installation has them; only the cases named in
# rules_off_cases.json (per test file) run with S083 off – those that test what is staged on an existing work. caserun.py sets
# RULES_OFF for them; DCI_RULES_SURVEY=1 runs every case with the defaults (to see which cases need the list).
RULES_OFF = []
try:
    RULES_OFF_CASES = {} if os.environ.get('DCI_RULES_SURVEY') else json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rules_off_cases.json'), encoding='utf-8'))
except OSError:
    RULES_OFF_CASES = {}
# ([3.297.0] the list the harness wrote for SHORT_Q alone – ["S763"] – counts as "not set": a later page of the same context with RULES_OFF gets its list)
# ([3.310.0] so the list of the harness's own defaults – S763, D045 – in any combination)
RULES_PRESET = "(ids) => { const cur = localStorage.getItem('dci-rules-off'); if (cur === null || /^\\[(?:\"(?:S763|D045|S835|S836|S837|S838|S839|S842|S843|S844|S845|S846|S847|D050)\",?)*\\]$/.test(cur)) localStorage.setItem('dci-rules-off', JSON.stringify(ids)); }"
# [3.297.0] (S763) the questions of the entries in their short form ("Which “Bass”?" · Why?): older cases keep the long questions they read
# (the rule off, as before 3.297.0); a case of the short questions sets SHORT_Q = None (the default of the script: on)
SHORT_Q = False
# [3.310.0] (D045, F-JOINDATES) "Listed dates → periods" (on in the script, 0: every listed date single): older cases keep the fixed rules before it
# (up to three days single, four or more a period – D036; "September and October" a period – D007) – the rule off; a case of listed dates sets
# JOIN_DATES = None (the default of the script)
JOIN_DATES = False
# [3.312.0] (S835, F-LEFTOUTLOOK) the new list of the lines left out (each line once with marks of its origin): older cases read the list as before –
# the rule off; a case of the new list sets LEFTOUT_LOOK = None
LEFTOUT_LOOK = False
# [3.313.0] (F-QS-DATEMERGE, F-DATEWHOLE, F-QS-OTHERTRAP; S836 – S839) the two questions of the dates, the question of a cell of the date matrix and Mix,
# Production and Composition only with their tick: the cases until 3.312.0 keep the three switches, the tick "Release level" and the ▾ – the
# rules off; a case of the new ones sets DATE_WHOLE = None
DATE_WHOLE = False
# [3.315.0] (F-DATECOLS; S842 – S847, D050) the columns of the date matrix on demand with "＋ Column", the new columns and "Recording session", the
# cells of the release level below their question, two answers for a single date, D045 set by its question only, the town of a studio dotted:
# the cases until 3.314.0 keep the matrix as it was – the rules off; a case of the new ones sets DM_COLS = None
DM_COLS = False
DM_COLS_IDS = ('S842', 'S843', 'S844', 'S845', 'S846', 'S847', 'D050')


def preset_ids():
    """The rules the harness switches off for a page: the case's RULES_OFF and its own defaults (S763, D045).
    [3.364.0] (F-TESTDEFAULTS) DCI_REAL_DEFAULTS=1: the case's RULES_OFF alone – every case with the defaults of a new installation (README-tests.md)."""
    if os.environ.get('DCI_REAL_DEFAULTS') == '1':
        return list(RULES_OFF)
    return (list(RULES_OFF) + (['S763'] if SHORT_Q is False and 'S763' not in RULES_OFF else []) + (['D045'] if JOIN_DATES is False and 'D045' not in RULES_OFF else []) + (['S835'] if LEFTOUT_LOOK is False and 'S835' not in RULES_OFF else [])
            + ([x for x in ('S836', 'S837', 'S838', 'S839') if x not in RULES_OFF] if DATE_WHOLE is False else [])
            + ([x for x in DM_COLS_IDS if x not in RULES_OFF] if DM_COLS is False else []))


# [3.77.0] (collected item Z-FLK) set True by the files that test reading and mapping (no UI): transitions and animations off
NO_ANIM = False
# ((3.77.0, review) the script scrolls smoothly in JavaScript (behavior: 'smooth'), which CSS does not change: transitions and
# animations only; the context also asks for reduced motion)
NO_ANIM_CSS = '*, *::before, *::after { transition: none !important; animation: none !important; }'
# ((review) also after a reload: the style is put in every document of the context as it starts)
NO_ANIM_INIT = ("(css) => { const put = () => { if (document.getElementById('dci-test-noanim')) return; const s = document.createElement('style'); "
                "s.id = 'dci-test-noanim'; s.textContent = css; (document.head || document.documentElement).appendChild(s); }; "
                "if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', put); else put(); }")


def open_mb_edit(ctx, companion=True, gm_xhr=False, view='full'):
    pg = ctx.new_page()
    errs = errors_of(pg)
    pg.goto(f'https://musicbrainz.org/release/{REL}/edit-relationships')
    if view:
        pg.evaluate(VIEW_PRESET, view)
    pg.evaluate(ENTRIES_PRESET, ENTRIES_VIEW)
    pg.evaluate(REMEMBER_PRESET, REMEMBER)
    pg.evaluate(LOOKUP_PRESET, LOOKUP_CACHE)
    pg.evaluate(LEAVE_PRESET, LEAVE_WARN)
    pg.evaluate(DM_FOLD_PRESET, DM_FOLD)
    if MX_HEADS:
        pg.evaluate(MX_HEADS_PRESET, MX_HEADS)
    if CHROME:
        pg.evaluate(CHROME_PRESET, CHROME)
    if HEAD_SHRINK is not None:
        pg.evaluate(HEAD_SHRINK_PRESET, HEAD_SHRINK)
    if STAGE_OPEN_MUST is not None:
        pg.evaluate(STAGE_OPEN_MUST_PRESET, STAGE_OPEN_MUST)
    if TIP_DELAY is not None:
        pg.evaluate(TIP_DELAY_PRESET, TIP_DELAY)
    if IGN_ORDER:
        pg.evaluate(IGN_ORDER_PRESET, IGN_ORDER)
    if preset_ids():
        pg.evaluate(RULES_PRESET, preset_ids())
    if companion:
        with_companion(pg)
        # [3.264.0] (Z-DGAUTH) the (fake) Discogs access of the user, in the manager's storage
        if DG_ACCESS and DG_ACCESS_KEY not in STORE.data:
            STORE.set(DG_ACCESS_KEY, json.dumps(DG_ACCESS))
    if gm_xhr:
        pg.add_script_tag(content=GM_XHR_SHIM)
    # [3.77.0] (Z-FLK) the files of reading and mapping: no transitions or animations (nothing to wait for); UI files keep them
    if NO_ANIM:
        pg.add_style_tag(content=NO_ANIM_CSS)
    pg.add_script_tag(content=MAIN)
    return pg, errs


def open_discogs(ctx):
    pg = ctx.new_page()
    errs = errors_of(pg)
    pg.goto(f'https://www.discogs.com/release/{DISCOGS_ID}-Test-Band-Testalbum')
    with_companion(pg)
    return pg, errs


def open_bandcamp(ctx, url):
    """[3.17.0] A Bandcamp tab with the companion; it stays with the companion when it loads another page."""
    pg = ctx.new_page()
    errs = errors_of(pg)
    # only in the page itself, not in its frames (@noframes)
    pg.add_init_script(script="if (window.top === window) window.addEventListener('DOMContentLoaded', () => { for (const code of [%s, %s]) {"
                       " const s = document.createElement('script'); s.textContent = code; document.documentElement.appendChild(s); } });"
                       % (json.dumps(GM_SHIM), json.dumps(SYNC)))
    pg.goto(url)
    return pg, errs


def open_wikipedia(ctx, url):
    """[3.149.0] A Wikipedia tab with the companion (as open_youtube)."""
    return open_youtube(ctx, url)


def open_youtube(ctx, url):
    """[3.42.8] A YouTube tab with the companion (as open_bandcamp)."""
    pg = ctx.new_page()
    errs = errors_of(pg)
    pg.add_init_script(script="if (window.top === window) window.addEventListener('DOMContentLoaded', () => { for (const code of [%s, %s]) {"
                       " const s = document.createElement('script'); s.textContent = code; document.documentElement.appendChild(s); } });"
                       % (json.dumps(GM_SHIM), json.dumps(SYNC)))
    pg.goto(url)
    return pg, errs


def submit_staged(pg, leave_out=0):
    """As if "Enter edit" had been clicked: MusicBrainz gets what is staged (except the last \"leave_out\")."""
    added = pg.evaluate("MB.relationshipEditor.state.added.filter(r => r.entity1 && r.entity1.gid && r.entity0 && r.entity0.gid)"
                        ".map(r => ({lt: r.linkTypeID, e0: r.entity0.gid, e0t: r.entity0.entityType, e1: r.entity1.gid}))")
    keep = added[:len(added) - leave_out] if leave_out else added
    for r in keep:
        lt = LTS[r['lt']]
        et = r['e0t']
        MB_EXTRA.setdefault(r['e1'], []).append({'target-type': et, 'type': lt['name'], 'type-id': lt['gid'], 'attributes': [],
                                                 et: {'id': r['e0'], 'name': 'x'}})
    return added[len(keep):]


def open_mb_release(ctx):
    pg = ctx.new_page()
    errs = errors_of(pg)
    pg.goto(f'https://musicbrainz.org/release/{REL}')
    with_companion(pg)
    return pg, errs


def open_reset(pg):
    """[3.25.0] "↺ Reset all settings …" is in the settings (below their tabs): the settings open, then the question."""
    if pg.evaluate("!document.querySelector('[data-el=settings]') || document.querySelector('[data-el=settings]').hidden"):
        pg.locator('.dci-head [data-act=settings-open]').evaluate('b => b.click()')
        settle(pg, 200)
    pg.click('[data-el=settings] [data-act=reset-open]')
    settle(pg, 150)


def wait_for(pg, js, timeout=30):
    pg.wait_for_function(js, timeout=timeout * 1000)


def stage(pg, timeout=25, settle=300):
    """[3.160.0, review run 3] Clicks "Stage in the relationship editor" and waits until the log says "Staging complete" once more
    (not a fixed time: from 3.152.0 the editor's lookups pause between requests, and cases that waited 1.5 s read the editor
    too early). Returns whether it came; the case goes on either way and prints what it finds."""
    count = "[...document.querySelectorAll('#dci-log li')].filter(li => /Staging complete|Eintragen abgeschlossen|Übernehmen abgeschlossen/.test(li.textContent)).length"
    n = pg.evaluate(count)
    pg.click('[data-act=apply]')
    ok = wait_ok(pg, f"{count} > {n}", timeout)
    pg.wait_for_timeout(settle)  # (the fixed wait: its length is the caller's)
    return ok


def stage_click(pg, timeout=25, settle=400, least=1000):
    """[3.171.0] (F-TESTWAITS) Clicks "Stage in the relationship editor" and waits until the dashboard is no longer busy and its log
    stands still (the staging done, or a question asked before it) – at least `least` ms (the time the case waited before), and longer
    on a busy computer: a fixed time was too short there. For the cases that clicked and waited a fixed time; a case that needs
    "Staging complete" uses stage()."""
    start = time.time()
    pg.click('[data-act=apply]')
    pg.wait_for_timeout(250)  # (the fixed wait: the busy mark comes after it)
    ok = wait_ok(pg, "(() => { const b = document.querySelector('#dci-overlay [data-el=busy]'); return !b || b.hidden; })()", timeout)
    wait_still(pg, "document.querySelectorAll('#dci-log li').length", 10, settle)
    rest = least - (time.time() - start) * 1000
    if rest > 0:
        pg.wait_for_timeout(rest)  # (the fixed wait: at least `least`)
    return ok


REMEMBER_AT = """(() => { let at = 0; for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i); if (!/^dci-remember:/.test(k)) continue;
  try { const v = JSON.parse(localStorage.getItem(k)); for (const s of Object.values((v && v.by) || {})) at = Math.max(at, (s && s.at) || 0); } catch (e) { /* not JSON */ } } return at; })()"""


def remember_mark(pg):
    """[3.173.0] (F-TESTWAITS) The time of the page before a change that is to be remembered – for wait_remembered()."""
    return pg.evaluate('Date.now()')


def wait_remembered(pg, mark, timeout=20, settle=200):
    """[3.173.0] (F-TESTWAITS) Waits until what was changed after `mark` is stored for this release (the snapshot of "remember" is
    newer than the mark) – the script stores a second after the last change, later on a busy computer: a fixed 1.6 s was too short."""
    ok = wait_ok(pg, f"{REMEMBER_AT} >= {int(mark)}", timeout)
    pg.wait_for_timeout(settle)  # (the fixed wait: its length is the caller's)
    return ok


def wait_ok(pg, js, timeout=30):
    """[3.77.0] (Z-FLK, review) As wait_for, but True / False instead of an exception: the case goes on and prints what it measured."""
    try:
        wait_for(pg, js, timeout)
        return True
    except Exception:
        return False


def wait_still(pg, js, timeout=15, ms=150):
    """[3.77.0] (Z-FLK, review) Waits until the value of `js` (an expression) stays the same for `ms` milliseconds – a smooth scroll
    or a page still drawing has ended. True / False."""
    return wait_ok(pg, f"(async () => {{ const a = JSON.stringify({js}); await new Promise(r => setTimeout(r, {ms})); return a === JSON.stringify({js}); }})()", timeout)


def answer_media(pg, text=None, release=True, remember=False):
    """Media choice before the import (releases with several media): media as text ("1-2, 4"), release level, remember."""
    pg.wait_for_selector('[data-el=media] [data-mact=ok]', timeout=30000)
    if text is not None:
        pg.fill('[data-el=media] [data-mf=text]', text)
    box = pg.locator('[data-el=media] [data-mf=release]')
    if box.is_checked() != release:
        box.click()
    if remember:
        pg.check('[data-el=media] [data-mf=remember]')
    pg.click('[data-el=media] [data-mact=ok]')


def open_dashboard(pg, media=None):
    """Opens the dashboard and waits until the import is checked; with several media the choice is answered
    (default: all media with the release level, as before; media=False leaves the dialog open)."""
    pg.click('#dci-open')
    if MEDIA and len(MEDIA) > 1 and media is not False:
        answer_media(pg, **(media or {}))
    if media is False:
        return
    wait_for(pg, "[...document.querySelectorAll('#dci-log li')].some(li => /Checks complete|Prüfungen abgeschlossen/.test(li.textContent))", 60)


def src_menu(pg, act=None):
    """[3.26.0] The menu "Source ▾" in the head (a linked source, another source, paste text, the order of the sources,
    Bandcamp, "Leave out the about text", delete the stored import): opened if closed, then `act` clicked in it."""
    if pg.evaluate("(() => { const m = document.querySelector('#dci-overlay .dci-srcmenu'); return !m || m.hidden; })()"):
        pg.click('#dci-overlay [data-act=srcmenu]')
        settle(pg, 150)
    if act:
        pg.click(f'#dci-overlay .dci-srcmenu [data-act={act}]')
        settle(pg, 150)


def open_supp(pg):
    """[3.26.0] "+ Supplement" in the head opens the bar "Supplement with" (open anyway while a supplement is loaded)."""
    if not pg.evaluate("!!document.querySelector('#dci-overlay .dci-suppbar')"):
        pg.click('#dci-overlay [data-act=supp-open]')
        settle(pg, 150)


def toggle_place(pg):
    """[3.26.0] Window ⇄ in the page with the switch of the page bar (the head of the dashboard has none any more)."""
    pg.locator('#dci-launcher [data-place][aria-pressed=false]').evaluate('b => b.click()')
    settle(pg, 300)


def manual_open(pg):
    """[3.232.0] (Z-ADDENTRYFOLD, S566) "Add entry manually" is folded to "＋ Entry": its fields opened (nothing when they are open or the
    rule is off). [3.242.0] (Z-ENTRYPOP, S607) "＋ Entry" opens a small window instead: the cases written before use the fields of the line
    (as with S607 off) – the window closed, the line unfolded."""
    pg.evaluate("""(() => { const b = document.querySelector('#dci-overlay [data-act=manual-open]'); if (b && b.getAttribute('aria-expanded') !== 'true') b.click();
      const pop = document.querySelector('#dci-overlay [data-el=entry-pop]');
      if (pop) { const x = pop.querySelector('[data-act=ep-close]'); if (x) x.click(); const m = document.querySelector('#dci-overlay [data-el=manual]'); if (m) m.classList.remove('dci-manual-folded'); } })()""")


def open_settings(pg, tab=None):
    """⚙ Settings opened (if closed), at the tab `tab` if given ([3.26.0] the language is only there)."""
    if pg.evaluate("!document.querySelector('[data-el=settings]') || document.querySelector('[data-el=settings]').hidden"):
        pg.locator('.dci-head [data-act=settings-open]').evaluate('b => b.click()')
        settle(pg, 200)
    if tab:
        pg.click(f'[data-el=settings] .dci-set-tab[data-topic={tab}]')
        settle(pg, 150)


# [3.42.1] the date of an event in the head of an entry's matrix (a button since Z-EDM): its text, '' without a date
EV_DATES = """(sel) => [...document.querySelectorAll(sel + ' th.dci-em-ev button.dci-em-evdate')].map(x => x.classList.contains('dci-cl-has') ? x.textContent.trim() : '')"""


def ev_date(pg, scope, text, inline=False):
    """[3.42.1] The date of an event set (Z-EDM): MusicBrainz's fields (begin, end) filled from "2001-06-05", "2001-03" (begin and
    end alike) or "2001-03-02 – 2001-03-20" and applied – in the head of the event (scope: the entry's section; its fields opened first) or,
    inline, in an opened event."""
    if not inline:
        pg.click(f'{scope} th.dci-em-ev button.dci-em-evdate')
        settle(pg, 200)
    box = f'{scope} .dci-em-evedit [data-evdate]' if inline else f'{scope} th.dci-em-ev [data-evdate]'
    # (one date: begin and end the same, as a date typed into the field was read until 3.42.0)
    parts = text.split(' – ') if ' – ' in text else [text, text]
    for pre, val in (('b', parts[0]), ('e', parts[1])):
        y, m, d = (val.split('-') + ['', '', ''])[:3]
        for k, v in (('y', y), ('m', m), ('d', d)):
            pg.fill(f'{box} [data-f=ed-{pre}{k}]', v)
    pg.click(f'{box} [data-act=em-evdate-apply]')


def open_stats(pg):
    """[189] (3.39.3) The statistics opened below the head (their own button next to ⚙; until 3.39.2 a tab of ⚙ Settings)."""
    if pg.evaluate("!document.querySelector('[data-el=stats]') || document.querySelector('[data-el=stats]').hidden"):
        pg.locator('.dci-head [data-act=stats-open]').evaluate('b => b.click()')
        settle(pg, 200)


def nav_switch(pg, attr):
    """[3.28.0] A switch of the navigation (data-dg-artwork, data-click-toggle, data-keep-marks …): only in ⚙ Settings →
    Discogs and Bandcamp view now (the bar below "Import credits …" has the status only)."""
    open_settings(pg, 'discogs')
    pg.locator(f'[data-el=settings] [{attr}]').evaluate('b => b.click()')
    settle(pg, 150)


# [3.280.0] (F-TESTWAITS) instead of a fixed wait: until the page has been still for a part of the time – no change of its DOM –, at
# least half of it (at most 0.5 s), at most twice the time (a second more for short ones). Faster on an idle computer, patient on a
# busy one. A page without the observer (a context of its own), a page that navigates or closes: the fixed wait as before.
SETTLE_INIT = ("(() => { if (window.__dciMut) return; window.__dciMut = { t: performance.now() }; "
               "const mo = new MutationObserver(() => { window.__dciMut.t = performance.now(); }); "
               "const go = () => mo.observe(document.documentElement, { subtree: true, childList: true, attributes: true, characterData: true }); "
               "if (document.documentElement) go(); else document.addEventListener('readystatechange', go, { once: true }); })()")
SETTLE_JS = ("async ([quiet, limit]) => { if (!window.__dciMut) return false; const t0 = performance.now(); "
             "for (;;) { const now = performance.now(); if (now - Math.max(window.__dciMut.t, t0) >= quiet || now - t0 >= limit) return true; "
             "await new Promise((r) => setTimeout(r, 30)); } }")
SETTLE_OFF = os.environ.get('DCI_SETTLE') == '0'


def settle(pg, ms):
    ms = int(ms)
    if ms <= 0:
        return
    if not SETTLE_OFF:
        try:
            if not pg.evaluate('!!window.__dciMut'):
                pg.evaluate(SETTLE_INIT)
            if pg.evaluate(SETTLE_JS, [max(80, min(ms // 2, 500)), max(ms * 2, ms + 1000)]):
                return
        except Exception:  # noqa: BLE001 – the page navigates or is gone: the fixed wait
            pass
    pg.wait_for_timeout(ms)  # (the fixed wait)
