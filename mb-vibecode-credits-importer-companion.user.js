// ==UserScript==
// @name         MB x Vibecode: Credits Importer Companion
// @namespace    https://github.com/proto-beep/MBvibecode
// @version      1.29.0
// @date         2026-11-03
// @description  Companion for "MB x Vibecode: Credits Importer": connects the import dashboard with a Discogs, Bandcamp or YouTube tab (e.g. the other half of a split view), loads the release there and highlights where each credit comes from.
// @description:de Ergänzung zu „MB x Vibecode: Credits Importer“: verbindet das Import-Dashboard mit einem Discogs-, Bandcamp- oder YouTube-Tab (z. B. der anderen Hälfte einer geteilten Ansicht), lädt dort das Release und markiert, woher jeder Credit stammt.
// @description:es Complemento de «MB x Vibecode: Credits Importer»: conecta el panel de importación con una pestaña de Discogs, Bandcamp o YouTube (p. ej. la otra mitad de una vista dividida), carga allí la publicación y resalta de dónde viene cada crédito.
// @description:fr Complément de « MB x Vibecode: Credits Importer » : relie le tableau d'import à un onglet Discogs, Bandcamp ou YouTube (p. ex. l'autre moitié d'un écran partagé), y charge la parution et met en évidence l'origine de chaque crédit.
// @author       proto-beep
// @license      CC0-1.0
// @icon         data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCA2NCA2NCI+PHJlY3QgeD0iMiIgeT0iMiIgd2lkdGg9IjYwIiBoZWlnaHQ9IjYwIiByeD0iMTQiIGZpbGw9IiNlYjc0M2IiLz48cGF0aCBkPSJNMTAuNSAxOEwxNCAyMS41TDIwIDE0LjUiIGZpbGw9Im5vbmUiIHN0cm9rZT0iI2ZmZiIgc3Ryb2tlLXdpZHRoPSI0IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiLz48cmVjdCB4PSIyNSIgeT0iMTUiIHdpZHRoPSIyNyIgaGVpZ2h0PSI2IiByeD0iMyIgZmlsbD0iIzRiNDU4NSIvPjxwYXRoIGQ9Ik0xMC41IDMxTDE0IDM0LjVMMjAgMjcuNSIgZmlsbD0ibm9uZSIgc3Ryb2tlPSIjZmZmIiBzdHJva2Utd2lkdGg9IjQiIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVqb2luPSJyb3VuZCIvPjxyZWN0IHg9IjI1IiB5PSIyOCIgd2lkdGg9IjIyIiBoZWlnaHQ9IjYiIHJ4PSIzIiBmaWxsPSIjNGI0NTg1Ii8+PGNpcmNsZSBjeD0iMTUiIGN5PSI0NCIgcj0iNCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSIjZmZmIiBzdHJva2Utd2lkdGg9IjMiLz48cmVjdCB4PSIyNSIgeT0iNDEiIHdpZHRoPSIxNyIgaGVpZ2h0PSI2IiByeD0iMyIgZmlsbD0iIzRiNDU4NSIvPjwvc3ZnPg==
// @homepageURL  https://github.com/proto-beep/MBvibecode
// @supportURL   https://github.com/proto-beep/MBvibecode/issues
// @downloadURL  https://raw.githubusercontent.com/proto-beep/MBvibecode/main/mb-vibecode-credits-importer-companion.user.js
// @updateURL    https://raw.githubusercontent.com/proto-beep/MBvibecode/main/mb-vibecode-credits-importer-companion.user.js
// @match        *://musicbrainz.org/release/*/edit-relationships*
// @match        *://*.musicbrainz.org/release/*/edit-relationships*
// @match        *://musicbrainz.org/release/*
// @match        *://*.musicbrainz.org/release/*
// @match        *://www.discogs.com/*
// @match        *://discogs.com/*
// @match        *://*.bandcamp.com/*
// @match        *://www.youtube.com/*
// @match        *://m.youtube.com/*
// @match        *://*.wikipedia.org/wiki/*
// @grant        GM_setValue
// @grant        GM_getValue
// @grant        GM_deleteValue
// @grant        GM_listValues
// @grant        GM_addValueChangeListener
// @grant        GM_openInTab
// @grant        GM_xmlhttpRequest
// @connect      i.discogs.com
// @connect      bcbits.com
// @noframes
// @run-at       document-idle
// ==/UserScript==

/* global GM_setValue, GM_getValue, GM_deleteValue, GM_listValues, GM_addValueChangeListener, GM_openInTab */
(function () {
  'use strict';

  // How it works:
  // - Every Discogs and Bandcamp tab with this script writes a heartbeat into the shared userscript storage (with its
  //   site: "discogs" or "bandcamp", since 1.8.0).
  // - On the MB relationship editor this script relays between the dashboard of the main script
  //   (DOM events carrying JSON strings, which cross the page/sandbox boundary safely) and that storage.
  // - Commands go to one tab of the site of the loaded source: a visible one first (e.g. in split view), else the most
  //   recently seen.
  // The main script never needs special permissions; only this companion does.

  // [1.10.0] sent with each status (the dashboard names an older companion: several imports at once need 1.10.0)
  const COMPANION_VERSION = '1.29.0';
  const HEARTBEAT_MS = 2000;
  const STALE_MS = 7000;
  // [1.8.2] how long the status of an edit or release page in a background tab counts as alive without a new beat;
  // [1.9.1] ten minutes (before: 75 s) – a browser slows the timers of a busy page in the background down much more than
  // to once a minute (Firefox, Discogs 18973900 with three CDs and large catalogues of its artists: marks and cover box
  // went and came, collected item 105); a page that is closed or left says so at once ("pagehide", beat with ts 0)
  const BEAT_HIDDEN_MS = 600000;
  // a page in front beats every 2 s; its status counts for 8 s
  const BEAT_VISIBLE_MS = 8000;
  // [1.28.0] (Credits Importer 3.265.0, Z-COMPSTALE) the roll call: a tab in the background without a beat for this long is asked to
  // answer; one that does not answer within ROLL_WAIT_MS counts as closed
  const ROLL_AFTER_MS = 15000;
  const ROLL_WAIT_MS = 3000;
  // [1.8.2] a check of the release page that could not read MusicBrainz is tried again after this long (at most 8 times)
  const RECHECK_MS = 15000;
  // [1.8.3] how long the pointer rests on a mark before the dashboard shows its row
  const MARK_HOVER_MS = 450;
  const norm = (s) => String(s == null ? '' : s).toLowerCase().replace(/\s+/g, ' ').trim();
  /**
   * [1.10.1] A role (or the text of a credit line) for comparing: Discogs's data write "Copyright (c)" and "Phonographic
   * Copyright (p)", its page "Copyright ©" and "Phonographic Copyright ℗" (collected item Z-CR) – the signs as the letters.
   */
  const roleNorm = (s) => norm(s).replace(/©/g, '(c)').replace(/℗/g, '(p)').replace(/™/g, '(tm)');
  const isMusicBrainz = /(^|\.)musicbrainz\.org$/i.test(location.hostname);
  const isBandcamp = /(^|\.)bandcamp\.com$/i.test(location.hostname);
  // [1.11.0] (Credits Importer 3.42.8, collected item Z-YTC) the pages of a YouTube video
  const isYoutube = /(^|\.)youtube\.com$/i.test(location.hostname);
  // [1.22.0] (Credits Importer 3.149.0, collected item Z-WIKICOMP) the articles of Wikipedia: the rows of the infobox read
  const isWikipedia = /(^|\.)wikipedia\.org$/i.test(location.hostname);
  /** [1.8.0] The sites the companion shows; a tab without a site (before 1.8.0) is a Discogs tab. */
  const SITES = ['discogs', 'bandcamp', 'youtube', 'wikipedia'];
  const siteOf = (x) => (x && SITES.includes(x.site) ? x.site : 'discogs');

  // Stored data of the companion has a generation; an update that raises it clears it once
  // (2: COMPANION 1.4.2, together with Import 2.11.0; 3: COMPANION 1.4.3, together with Import 2.13.0; 4: Companion
  // 1.7.0, together with Credits Importer 3.4.0, a fresh start): the shared storage and, on Discogs, the cover box
  // settings. Raised only after asking the maintainer.
  const STORE_EPOCH = 4;
  try {
    if ((Number(GM_getValue('storeEpoch')) || 0) < STORE_EPOCH) {
      GM_listValues().forEach((key) => GM_deleteValue(key));
      GM_setValue('storeEpoch', STORE_EPOCH);
    }
  } catch (e) { /* storage not available */ }
  if (!isMusicBrainz) {
    try {
      if ((Number(localStorage.getItem('dci-store-epoch')) || 0) < STORE_EPOCH) {
        Object.keys(localStorage).filter((key) => key.startsWith('dci-')).forEach((key) => localStorage.removeItem(key));
        localStorage.setItem('dci-store-epoch', String(STORE_EPOCH));
      }
    } catch (e) { /* storage blocked */ }
  }

  // ---------------------------------------------------------------------------
  // MusicBrainz side
  // ---------------------------------------------------------------------------

  /**
   * The last status map of each release (at most 30 releases), for its MusicBrainz release page. [1.10.0] Also the one shown
   * on Discogs and Bandcamp: a map **per release** and a beat **per page** (`statusMap:<id>`, `statusBeat:<id>:<page>`) instead
   * of one for all –
   * with two imports open, both wrote the same `statusMap` and `statusBeat` every 2 s and a Discogs or Bandcamp tab saw its
   * release's status and the other one's by turns: marks and underlines went off and on (collected item 173).
   * `statusPing` tells the Discogs and Bandcamp tabs that a map changed.
   */
  const PER_RELEASE_MAX = 30;
  const mapKey = (map, pageId) => String((map && map.mbRelease) || `page-${pageId}`);
  const pingStatus = (key) => GM_setValue('statusPing', { key, ts: Date.now() });
  /** [1.10.0] The beats of the pages of a release (an editor, its release page, a second editor …): one key each, no page overwrites another. */
  const beatKeys = (key) => GM_listValues().filter((k) => String(k).startsWith(`statusBeat:${key}:`));
  const dropBeats = (key) => beatKeys(key).forEach((k) => GM_deleteValue(k));
  function keepPerRelease(map, key = map.mbRelease) {
    GM_setValue(`statusMap:${key}`, map);
    const index = [key, ...(GM_getValue('statusMapIndex') || []).filter((x) => x !== key)];
    index.slice(PER_RELEASE_MAX).forEach((x) => {
      GM_deleteValue(`statusMap:${x}`);
      dropBeats(x);
    });
    GM_setValue('statusMapIndex', index.slice(0, PER_RELEASE_MAX));
  }
  // [1.10.0] the one map and beat of all releases (until 1.9.2) are no longer read
  try {
    ['statusMap', 'statusBeat'].forEach((k) => { if (GM_getValue(k) !== undefined) GM_deleteValue(k); });
  } catch (e) { /* storage not available */ }

  function initMusicBrainzSide() {
    const send = (msg) => document.dispatchEvent(new CustomEvent('dci:from-discogs', { detail: JSON.stringify(msg) }));
    // The status marks on Discogs belong to this edit page: shown only while it is open.
    const pageId = Math.random().toString(36).slice(2, 10);
    let beatTimer = null;
    const mbRelease = (location.pathname.match(/[0-9a-f-]{36}/) || [])[0] || '';
    // [1.8.2] "hidden": a page in the background beats more slowly (the browser slows its timers down to once a minute)
    // [1.9.1] once the page is left, no beat any more: "hidden" while it closes would keep the marks for ten minutes
    let leaving = false;
    // [1.10.0] the beat of this release; "used": when this page was last in front – of two imports of the same Discogs or
    // Bandcamp release, that tab shows the one used last
    const key = mapKey({ mbRelease }, pageId);
    // (in front and worked with: focused, clicked or typed in – two tabs of a split view are both visible)
    let used = document.visibilityState === 'visible' ? Date.now() : 0;
    // the site and release of its map, in the beat: a Discogs or Bandcamp tab reads only the maps of its own release
    let beatSite = '';
    let beatRel = '';
    let beatWiki = []; // [1.22.0] the articles of Wikipedia added as a source (their marks are in the same map)
    const beatKey = `statusBeat:${key}:${pageId}`;
    const statusBeat = () => {
      if (!leaving) GM_setValue(beatKey, { pageId, release: mbRelease, ts: Date.now(), hidden: document.visibilityState === 'hidden', used, site: beatSite, releaseId: beatRel, ...(beatWiki.length ? { wiki: beatWiki } : {}) });
    };
    // worked with: said at once (once a second at most), so the tabs switch to this import without waiting for the next beat
    const markUsed = () => {
      if (document.visibilityState !== 'visible') return;
      const now = Date.now();
      const again = now - used > 1000;
      used = now;
      if (again && beatTimer) {
        statusBeat();
        pingStatus(key);
      }
    };
    ['focus', 'pointerdown', 'keydown'].forEach((t) => window.addEventListener(t, markUsed, true));
    document.addEventListener('visibilitychange', markUsed);
    document.addEventListener('visibilitychange', () => { if (beatTimer) statusBeat(); });
    window.addEventListener('pagehide', () => {
      leaving = true;
      // [1.8.2] closed: its last beat (maybe from going into the background) does not keep the marks; [1.10.0] the marks of
      // this release go at once unless its release page (where "Enter edit" leads, "status on the release page") beats for it
      GM_deleteValue(beatKey);
      pingStatus(key);
    });

    /**
     * [1.28.0] (Credits Importer 3.265.0, Z-COMPSTALE) The roll call: the tabs of the sources are asked to beat at once (the key
     * "rollCall" – a change of a value reaches a tab in the background at once, its timers are slowed down); a tab that does not answer
     * within ROLL_WAIT_MS counts as closed and its entry goes. A tab left without its "pagehide" reaching the storage (the manager lost
     * the delete – the page left in the same tab, for MusicBrainz) counted as open in the background for ten minutes before. A tab the
     * browser froze counts as closed too; it beats again once it wakes. "then": what waits for the answers (↻ reloads a tab that is there).
     */
    let roll = null;
    const rollCall = (ids, then = null) => {
      if (roll) {
        roll.ids = [...new Set([...roll.ids, ...ids])];
        if (then) roll.then.push(then);
        return;
      }
      if (!ids.length) {
        if (then) then();
        return;
      }
      roll = { ts: Date.now(), ids, then: then ? [then] : [] };
      GM_setValue('rollCall', { ts: roll.ts, from: pageId });
      setTimeout(() => {
        const r = roll;
        roll = null;
        r.ids.forEach((id) => {
          const tab = GM_getValue(`tab:${id}`);
          // [1.29.0] (Credits Importer 3.267.0, Z-TABSLEEP) a tab the browser froze (it said so: "asleep") does not answer – it is kept,
          // as asleep, for as long as a tab in the background counts (BEAT_HIDDEN_MS)
          if (tab && tab.ts < r.ts && !tab.asleep) GM_deleteValue(`tab:${id}`);
        });
        r.then.forEach((f) => f());
        status();
      }, ROLL_WAIT_MS);
    };

    const liveTabs = () => {
      const now = Date.now();
      const tabs = [];
      for (const key of GM_listValues()) {
        if (!String(key).startsWith('tab:')) continue;
        const tab = GM_getValue(key);
        // [1.11.1] (review) a tab in the background beats slowly (the browser throttles its timers – once a minute): it counts as open
        // for as long as a hidden MB page's beat does (BEAT_HIDDEN_MS); until 1.11.0 it was "closed" after 7 s
        const limit = tab && tab.visible === false ? BEAT_HIDDEN_MS : STALE_MS;
        if (tab && now - tab.ts < limit) tabs.push(tab);
        else if (!tab || now - tab.ts > BEAT_HIDDEN_MS + 60000) GM_deleteValue(key);
      }
      // [1.28.0] (Z-COMPSTALE) a tab in the background without a beat for ROLL_AFTER_MS: asked whether it is still there
      rollCall(tabs.filter((t) => t.visible === false && now - t.ts > ROLL_AFTER_MS).map((t) => t.id));
      return tabs;
    };

    // [1.8.4] the releases a tab shows: a Bandcamp track page is its album's and a release of its own (Credits Importer 3.28.1)
    const tabReleases = (t) => (Array.isArray(t.releaseIds) && t.releaseIds.length ? t.releaseIds : [t.releaseId]).map((x) => String(x || '')).filter(Boolean);

    const pickTab = (tabs, releaseId = null, site = 'discogs') => {
      // [1.8.0] Only tabs of the site (Discogs or Bandcamp) of the command; [1.29.0] (Z-TABSLEEP) not one asleep (it takes no command)
      const own = tabs.filter((t) => siteOf(t) === site && !t.asleep);
      // A tab that already shows the release comes first, then a visible one, then the last viewed one
      const same = releaseId ? own.filter((t) => tabReleases(t).includes(String(releaseId))) : [];
      // (1.11.1, counter-review) a hidden tab beats about once a minute (throttled); one whose beat is older than that may be gone
      // without "pagehide" – it comes after a tab that beats, so a jump is answered
      const fresh = (t) => t.visible || Date.now() - t.ts < 90000;
      const pool = same.length && same.some(fresh) ? same : own;
      return [...pool].sort((a, b) => (Number(fresh(b)) - Number(fresh(a))) || (Number(b.visible) - Number(a.visible)) || (b.lastVisible - a.lastVisible))[0] || null;
    };

    const status = () => {
      const tabs = liveTabs();
      const ofSite = (site) => {
        // [1.29.0] (Credits Importer 3.267.0, Z-TABSLEEP) the tabs asleep apart: "tabs" counts those awake (an older main script then says
        // "no … tab"), "asleep" those the browser froze
        const all = tabs.filter((t) => siteOf(t) === site);
        const own = all.filter((t) => !t.asleep);
        const target = pickTab(own, null, site);
        return {
          tabs: own.length,
          asleep: all.length - own.length,
          target: target && { id: target.id, visible: target.visible, releaseId: target.releaseId },
          // Releases shown in the open tabs of the site: "connected" means one of them is the dashboard's release
          releases: [...new Set(own.flatMap(tabReleases))],
        };
      };
      const sites = Object.fromEntries(SITES.map((site) => [site, ofSite(site)]));
      // The Discogs tabs as before 1.8.0 (for older main scripts), and the tabs of each site
      // [1.10.0] with the companion's version (the dashboard names an older one)
      send({ type: 'status', ...sites.discogs, sites, version: COMPANION_VERSION });
    };

    // Other scripts on the page could send these events too, so only MusicBrainz, Discogs and Bandcamp pages are opened.
    // [1.11.0] and YouTube's videos, [1.22.0] Wikipedia's articles
    const mayOpen = (url) => /^https:\/\/((beta|test)\.)?musicbrainz\.org\//.test(String(url)) || /^https:\/\/(www\.)?discogs\.com\//.test(String(url))
      || /^https:\/\/([a-z0-9-]+\.)?bandcamp\.com\//i.test(String(url)) || /^https:\/\/(www\.|m\.)?youtube\.com\/watch\?/i.test(String(url))
      // [1.22.0] and Wikipedia's articles
      || /^https:\/\/[a-z-]+\.wikipedia\.org\/wiki\//i.test(String(url));

    document.addEventListener('dci:to-discogs', (e) => {
      let msg;
      try {
        msg = JSON.parse(e.detail);
      } catch (err) {
        return;
      }
      if (msg.type === 'ping') {
        status();
        // [1.9.1] every message of the dashboard is a sign of life too (the dashboard asks every 3 s)
        if (beatTimer) statusBeat();
      } else if (msg.type === 'open') {
        if (!mayOpen(msg.url)) return;
        GM_openInTab(msg.url, { active: false, insert: true });
        setTimeout(status, 2500);
      } else if (msg.type === 'open-tabs') {
        // Background tabs for the dashboard (e.g. the works of a release); at most 50 at once.
        const urls = (Array.isArray(msg.urls) ? msg.urls : []).filter(mayOpen).slice(0, 50);
        urls.forEach((u) => GM_openInTab(u, { active: false, insert: true }));
        send({ type: 'opened', n: urls.length });
      } else if (msg.type === 'reload') {
        // [1.28.0] (Credits Importer 3.265.0, Z-COMPSTALE) the tabs of the site in the background are asked first: ↻ reloads a tab that
        // is there (none answers: the dashboard says "no … tab")
        const site = siteOf(msg);
        rollCall(liveTabs().filter((t) => !t.visible && siteOf(t) === site).map((t) => t.id), () => {
          const target = pickTab(liveTabs(), msg.releaseId, site);
          if (target) GM_setValue('cmd', { type: 'reload', target: target.id, id: Date.now(), sent: Date.now() });
        });
      } else if (msg.type === 'status-map') {
        // Status of every Discogs credit, shown on the Discogs page (all tabs of that release); [1.10.0] kept per release
        const map = { ...msg, pageId, ts: Date.now() };
        // [1.8.3] the dashboard's switch "Keep marks", for the Discogs and Bandcamp tabs when no editor is open
        if (GM_getValue('keepMarks') !== !!msg.keepAfterClose) GM_setValue('keepMarks', !!msg.keepAfterClose);
        // [1.25.0] (Credits Importer 3.227.0, Z-COMPLANG, Z-BCHIRES) the dashboard's language and "High-resolution images", for the other sites
        if (COMP_LANGS.includes(msg.lang) && GM_getValue('lang') !== msg.lang) GM_setValue('lang', msg.lang);
        if (typeof msg.hiRes === 'boolean' && GM_getValue('bcHiRes') !== msg.hiRes) GM_setValue('bcHiRes', msg.hiRes);
        keepPerRelease(map, key);
        // [1.27.0] (Credits Importer 3.264.0, Z-DGAUTH) the release's images read by the importer, for its Discogs tabs
        if (siteOf(map) === 'discogs' && Array.isArray(msg.images)) keepArtList(msg.releaseId, msg.images);
        beatSite = siteOf(map);
        beatRel = String(map.releaseId || '');
        beatWiki = (Array.isArray(map.wiki) ? map.wiki : []).map((w) => String(w.releaseId || '')).filter(Boolean);
        statusBeat();
        pingStatus(key);
        if (!beatTimer) beatTimer = setInterval(statusBeat, 2000);
      } else if (msg.type === 'forget-release') {
        // "Delete stored import" in the dashboard (Credits Importer 3.4.0): the kept status of this release goes
        const id = String(msg.mbRelease || '');
        if (!id) return;
        GM_deleteValue(`statusMap:${id}`);
        dropBeats(id);
        GM_setValue('statusMapIndex', (GM_getValue('statusMapIndex') || []).filter((x) => x !== id));
        pingStatus(id);
      } else if (msg.type === 'ocr-frame-remove') {
        // [1.18.0] (Z-COCR) a frame taken out in the dashboard: out of the large image of the Discogs tab too
        GM_setValue('cocrRemove', { frameId: String(msg.frameId || ''), ts: Date.now() });
      } else if (msg.type === 'reset-settings') {
        // "Defaults" in the dashboard: every Discogs tab (now or when opened next) forgets the cover's place and folding
        GM_setValue('artReset', Date.now());
      } else if (msg.type === 'show') {
        const live = liveTabs();
        const target = pickTab(live, msg.releaseId, siteOf(msg));
        if (!target) {
          // [1.29.0] (Z-TABSLEEP) only a tab asleep: said so
          send({ type: 'result', id: msg.id, found: live.some((t) => t.asleep && siteOf(t) === siteOf(msg)) ? 'asleep' : 'no-tab' });
          return;
        }
        GM_setValue('cmd', { ...msg, target: target.id, sent: Date.now() });
      }
    });

    GM_addValueChangeListener('result', (name, oldValue, newValue) => {
      if (newValue) send({ type: 'result', ...newValue });
    });
    // From the Discogs page back to the dashboard: a click on a status mark, a track under the mouse
    GM_addValueChangeListener('fromDiscogs', (name, oldValue, newValue) => {
      // [1.10.0] only to the import whose marks were clicked (with several imports open, each has its rows r1, r2 …)
      if (newValue && newValue.mbRelease && mbRelease && String(newValue.mbRelease) !== mbRelease) return;
      // [1.8.1] ⊘ on Bandcamp: a credit off or on again
      if (newValue && ['focus-row', 'hover-track', 'toggle-credit'].includes(newValue.type)) send(newValue);
    });
    // [1.18.0] (Z-COCR) a frame of the large image for the text from cover art – a key of its own ((review) a large image, not
    // overwritten by a mark's message), only to the import it is for, emptied once taken
    GM_addValueChangeListener('cocrCrop', (name, oldValue, v) => {
      if (!v || !v.mbRelease || !mbRelease || String(v.mbRelease) !== mbRelease) return;
      send(v);
      setTimeout(() => { if ((GM_getValue('cocrCrop') || {}).ts === v.ts) GM_deleteValue('cocrCrop'); }, 1500);
    });

    status();
  }

  // ---------------------------------------------------------------------------
  // Discogs and Bandcamp side
  // ---------------------------------------------------------------------------
  // [1.8.0] The same for both sites (heartbeat, commands, status marks, back to the dashboard); what differs is in
  // DISCOGS_SIDE and BANDCAMP_SIDE: which release the page shows, which page a command needs, how a credit is found.

  function initSourceSide(side) {
    // [1.12.0] (Z-DM) the marks follow the site's dark theme from the start
    ensureStyle();
    // sessionStorage survives navigation within the tab, so the tab keeps its id.
    let tabId = sessionStorage.getItem('dci-tab-id');
    if (!tabId) {
      tabId = Math.random().toString(36).slice(2, 10);
      sessionStorage.setItem('dci-tab-id', tabId);
    }
    let lastVisible = 0;
    // [1.29.0] (Z-TABSLEEP) frozen by the browser (from "freeze" to "resume")
    let asleep = false;
    // [1.8.4] the release of the page – and every release it belongs to (a Bandcamp track page: its album and itself)
    const releaseIds = () => (side.releaseIds ? side.releaseIds() : [side.releaseId()]).map(String).filter(Boolean);

    const beat = () => {
      const visible = document.visibilityState === 'visible';
      if (visible) lastVisible = Date.now();
      GM_setValue(`tab:${tabId}`, { id: tabId, site: side.id, ts: Date.now(), visible, lastVisible, releaseId: side.releaseId(), releaseIds: releaseIds(), ...(asleep ? { asleep: Date.now() } : {}) });
    };
    beat();
    setInterval(beat, HEARTBEAT_MS);
    document.addEventListener('visibilitychange', beat);
    window.addEventListener('pagehide', () => GM_deleteValue(`tab:${tabId}`));
    // [1.28.0] (Credits Importer 3.265.0, Z-COMPSTALE) the roll call of an MB page: answered at once with a beat
    GM_addValueChangeListener('rollCall', (name, oldValue, v) => { if (v && v.ts) beat(); });
    // [1.29.0] (Credits Importer 3.267.0, Z-TABSLEEP) the browser freezes the tab (Chrome, Edge, Opera, Brave – "freeze" before, "resume" after;
    // Firefox has neither): it says so in its entry – "asleep", not closed – and beats at once when it wakes
    document.addEventListener('freeze', () => {
      asleep = true;
      beat();
    });
    document.addEventListener('resume', () => {
      asleep = false;
      beat();
    });

    const report = (cmd, found) => GM_setValue('result', { id: cmd.id, found, ts: Date.now() });
    // [1.18.0] (Z-COCR) the frames of the large image: which dashboards are open for this release; a frame taken out there
    // [1.19.0] (Credits Importer 3.119.0, Z-COCRBC) on Bandcamp too
    if (side.id === 'discogs' || side.id === 'bandcamp') {
      cocrCtxFn = () => ({ liveMaps, currentReleaseId });
      if (side.id === 'bandcamp') bcArtInit();
      GM_addValueChangeListener('cocrRemove', (name, oldValue, v) => { if (v && v.frameId) cocrRemove(String(v.frameId), false); });
    }

    const handle = async (cmd) => {
      if (cmd.type === 'reload') {
        location.reload();
        return;
      }
      // The page the command needs: '' when this one, null when none can be loaded
      const go = side.pageFor(cmd);
      if (go === null) {
        report(cmd, 'none');
        return;
      }
      if (go) {
        // Load the release (or its page) first; the command is picked up again after the navigation.
        sessionStorage.setItem('dci-pending', JSON.stringify(cmd));
        report(cmd, 'loading');
        location.assign(go);
        return;
      }
      // "Load the release there": nothing to point at
      if (cmd.loadOnly) {
        report(cmd, 'loaded');
        return;
      }
      report(cmd, await side.locate(cmd));
    };

    GM_addValueChangeListener('cmd', (name, oldValue, cmd) => {
      if (cmd && cmd.target === tabId && siteOf(cmd) === side.id) handle(cmd);
    });

    // Status marks of the dashboard
    let lastMap = null;
    let shown = false;
    // The edit page that sent the status is still open (it reports every 3 seconds); [1.10.0] the beat of its release
    const alive = (beat) => !!(beat && Date.now() - beat.ts < (beat.hidden ? BEAT_HIDDEN_MS : BEAT_VISIBLE_MS));
    /**
     * [1.10.0] The live pages of each release, for this page's site and release: { key → { ts, used } } (the newest beat, the
     * latest use); beats long gone are removed.
     */
    const liveReleases = () => {
      const out = new Map();
      const here = releaseIds();
      const now = Date.now();
      for (const k of GM_listValues()) {
        const m = String(k).match(/^statusBeat:(.+):([^:]+)$/);
        if (!m) continue;
        const b = GM_getValue(k);
        if (!b || now - b.ts > BEAT_HIDDEN_MS + 60000) {
          GM_deleteValue(k);
          continue;
        }
        // ([1.22.0] a Wikipedia tab: also an import that added this article as a source)
        const wikiHere = side.id === 'wikipedia' && (b.wiki || []).some((x) => here.includes(String(x)));
        if (!alive(b) || (!wikiHere && ((b.site && b.site !== side.id) || (b.releaseId && !here.includes(String(b.releaseId)))))) continue;
        const cur = out.get(m[1]) || { ts: 0, used: 0 };
        out.set(m[1], { ts: Math.max(cur.ts, b.ts), used: Math.max(cur.used, b.used || 0) });
      }
      return out;
    };
    /**
     * [1.22.0] The map as this page shows it: the map of this site and release; on Wikipedia also the part for this article of a map
     * whose import added Wikipedia as a source (`wiki`: [{ releaseId, items }]); null for another page.
     */
    const viewOf = (map) => {
      if (!map) return null;
      if (siteOf(map) === side.id && releaseIds().includes(String(map.releaseId))) return map;
      const w = side.id === 'wikipedia' && Array.isArray(map.wiki) ? map.wiki.find((x) => releaseIds().includes(String(x.releaseId))) : null;
      return w ? { ...map, site: 'wikipedia', releaseId: w.releaseId, items: w.items || [], texts: [], targets: [], artwork: false } : null;
    };
    // A status map of this site and of the release this page shows
    const forHere = (map) => !!viewOf(map);
    // [1.8.4] the release a message back to the dashboard is about: the one whose marks are shown (the album or the track)
    const currentReleaseId = () => (forHere(lastMap) ? String(lastMap.releaseId) : side.releaseId());
    /**
     * [1.10.0] The imports open for this page's release (an editor or release page beating for it), the one used last first –
     * any number of imports of other releases may be open meanwhile.
     */
    const liveMaps = () => {
      if (!releaseIds().length) return [];
      return [...liveReleases()].map(([key, beat]) => ({ key, beat, map: viewOf(GM_getValue(`statusMap:${key}`)) })).filter((x) => x.map)
        .sort((a, b) => (b.beat.used - a.beat.used) || (b.beat.ts - a.beat.ts));
    };
    // [1.10.0] two imports of this release open: a small note says which one the marks are
    let multiEl = null;
    const showMulti = (n, map) => {
      if (n < 2) {
        if (multiEl) multiEl.remove();
        multiEl = null;
        return;
      }
      if (!multiEl) {
        ensureStyle();
        multiEl = document.createElement('div');
        multiEl.id = 'dci-multi';
        multiEl.setAttribute('role', 'status');
        multiEl.style.cssText = 'position:fixed;left:10px;bottom:10px;z-index:2147483000;max-width:360px;padding:4px 10px;border-radius:4px;'
          + 'background:#fff8db;color:#7a5a00;border:1px solid #e8d48a;font:12px/1.4 sans-serif;box-shadow:0 1px 4px rgba(0,0,0,.15)';
        document.body.appendChild(multiEl);
      }
      const label = ((map && map.labels) || {}).multi || '{n} imports of this release are open – the marks are those of the one used last';
      multiEl.textContent = `MB x Vibecode: ${label.replace('{n}', n)}`;
    };
    /**
     * [1.8.3] "Keep marks" (switched on in the dashboard): with no editor or release page of the release open, its last
     * status as kept for its release page (the last 30 releases).
     */
    const keptMap = () => {
      if (!GM_getValue('keepMarks')) return null;
      for (const id of GM_getValue('statusMapIndex') || []) {
        const m = viewOf(GM_getValue(`statusMap:${id}`));
        if (m && m.enabled) return m;
      }
      return null;
    };
    let artShown = false;
    // the map shown and whether a page of MusicBrainz is open for it (a click on a mark reaches the dashboard only then)
    let shownMap = null;
    let live = false;
    let shownSig = '';
    /** [1.10.0] What to show now: the import of this release used last, else the kept marks; drawn only when it changed. */
    const current = () => {
      // (an import whose marks are switched off shows none – not another one's)
      const lives = liveMaps();
      const map = lives.length ? lives[0].map : null;
      // ([1.20.0] Z-CPNOLINK: the kept marks only as switched on in the dashboard – "Keep marks")
      const use = map || keptMap();
      const sig = use && use.enabled ? `${!!map}|${use.ts}|${use.pageId}|${use.mbRelease || ''}` : '';
      return { lives, map, use, sig, art: !!map && !!map.artwork && !!side.artwork };
    };
    const showMap = (force = false) => {
      const c = current();
      showMulti(c.lives.length, c.map);
      if (!force && c.sig === shownSig && c.art === artShown) return;
      lastMap = c.map;
      shown = !!(c.use && c.use.enabled);
      live = !!c.map;
      shownMap = shown ? c.use : null;
      shownSig = c.sig;
      artShown = c.art;
      // [1.9.0] the underlines go first and come back after the marks (they are in the same texts)
      Object.values(TXT_MARK).forEach(bcUnwrap);
      side.renderStatus(shownMap);
      renderTextMarks(shownMap, side);
      if (side.artwork) renderArtwork(artShown ? c.map : null);
    };
    // [1.10.0] a map of any release changed (or a page of MusicBrainz closed)
    GM_addValueChangeListener('statusPing', () => showMap());
    if (side.artwork) {
      GM_addValueChangeListener('artReset', (name, oldValue, ts) => resetArt(ts));
      resetArt(GM_getValue('artReset'));
    }
    setTimeout(() => showMap(), 1500);
    // Discogs renders parts of the page later: mark again once the credits are there
    setTimeout(() => showMap(true), 4000);
    // The edit page was closed (or crashed): remove the marks; they come back when it reports again ([1.8.3] or the kept
    // ones are shown); [1.10.0] another import of this release in front: its marks; [1.11.0] (YouTube) drawn again when the page
    // drew its text anew
    setInterval(() => showMap(!!(side.stale && side.stale(shownMap))), 3000);
    // [1.11.0] YouTube: another video without loading a page – the beat and the marks at once
    if (side.onNavigate) {
      side.onNavigate(() => {
        beat();
        setTimeout(() => showMap(true), 800);
      });
    }
    document.addEventListener('click', (e) => {
      const mark = e.target.closest && e.target.closest('.dci-dg-mark');
      // ([1.14.0] the mark of a date or dedication line: no row of its own)
      if (!mark || !mark.dataset.row) return;
      e.preventDefault();
      e.stopPropagation();
      // only kept marks (no editor open): nothing to show or switch
      if (!live) return;
      // [1.8.3] "Click switches" (dashboard): the credit off (its row "Skip") or on again; else its row in the dashboard
      if (shownMap && shownMap.toggle) {
        GM_setValue('fromDiscogs', { type: 'toggle-credit', row: mark.dataset.row, off: !mark.classList.contains('dci-mark-off'), releaseId: currentReleaseId(), mbRelease: (shownMap && shownMap.mbRelease) || '', ts: Date.now() });
      } else {
        GM_setValue('fromDiscogs', { type: 'focus-row', row: mark.dataset.row, releaseId: currentReleaseId(), mbRelease: (shownMap && shownMap.mbRelease) || '', ts: Date.now() });
      }
    }, true);
    // [1.8.3] the pointer resting on a mark: its row in the dashboard
    let markTimer = null;
    let markEl = null;
    document.addEventListener('mouseover', (e) => {
      const found = e.target.closest && e.target.closest('.dci-dg-mark');
      const mark = found && found.dataset.row ? found : null;
      if (mark === markEl) return;
      markEl = mark;
      clearTimeout(markTimer);
      if (mark && live && shownMap && shownMap.toggle) {
        markTimer = setTimeout(() => {
          if (markEl === mark) GM_setValue('fromDiscogs', { type: 'focus-row', hover: true, row: mark.dataset.row, releaseId: currentReleaseId(), mbRelease: (shownMap && shownMap.mbRelease) || '', ts: Date.now() });
        }, MARK_HOVER_MS);
      }
    });
    let hoverTimer = null;
    let lastPos = '';
    document.addEventListener('mouseover', (e) => {
      const pos = side.trackAt(e.target);
      if (!pos || pos === lastPos) return;
      lastPos = pos;
      clearTimeout(hoverTimer);
      hoverTimer = setTimeout(() => GM_setValue('fromDiscogs', { type: 'hover-track', position: pos, releaseId: currentReleaseId(), mbRelease: (lastMap && lastMap.mbRelease) || '', ts: Date.now() }), 250);
    });

    const pending = sessionStorage.getItem('dci-pending');
    if (pending) {
      sessionStorage.removeItem('dci-pending');
      try {
        const cmd = JSON.parse(pending);
        if (Date.now() - cmd.sent < 60000) handle(cmd);
      } catch (e) { /* ignore */ }
    }
  }

  /** The Discogs release page: its release id, the tracklist, the credits found by their artist links. */
  const DISCOGS_SIDE = {
    id: 'discogs',
    artwork: true,
    releaseId: () => (location.pathname.match(/\/release\/(\d+)/) || [])[1] || '',
    pageFor(cmd) {
      if (String(cmd.releaseId) === DISCOGS_SIDE.releaseId()) return '';
      return /^\d+$/.test(String(cmd.releaseId)) ? `${location.origin}/release/${cmd.releaseId}` : null;
    },
    locate: (cmd) => locateWithRetry(cmd),
    renderStatus: (map) => renderStatus(map),
    trackAt(target) {
      const row = target.closest && (target.closest('[data-track-position]') || target.closest('#release-tracklist tr, [id*="tracklist" i] tr'));
      if (!row) return '';
      return row.getAttribute('data-track-position') || ((row.querySelector('td, th') || {}).textContent || '').trim();
    },
  };

  // --- Finding the source of a credit on the Discogs release page ---------------
  // Discogs' markup has no stable hooks for scripts. The search therefore relies on
  // artist links (/artist/<id>-…), the role text and track positions.

  const HIGHLIGHT = 'dci-discogs-highlight';

  function ensureStyle() {
    if (document.getElementById('dci-discogs-style')) return;
    const style = document.createElement('style');
    style.id = 'dci-discogs-style';
    style.textContent = `
      .${HIGHLIGHT} {
        outline: 3px solid #eb743b !important;
        outline-offset: 2px !important;
        background-color: rgba(235, 116, 59, 0.14) !important;
        scroll-margin: 120px;
      }
      .dci-dg-mark { -webkit-user-select: none; user-select: none; display: inline-block; min-width: 1.4em; margin-right: 0.35em; padding: 0 0.3em; border: 0; border-radius: 3px;
        font: bold 12px/1.5 sans-serif; text-align: center; color: #fff; cursor: pointer; vertical-align: 0.1em; }
      .dci-dg-mb { background: #2e7d4f; }
      .dci-dg-same { background: #2e7d4f; } /* [1.23.0] as "in MusicBrainz", its sign "≈" */
      .dci-dg-staged { background: #736dab; }
      .dci-dg-open { background: #8a8a8a; }
      .dci-dg-skip { background: #c4c4c4; color: #333; }
      .dci-dg-unmapped { background: #e0a800; }
      .dci-dg-pending { background: #c0392b; }
      .dci-dg-removed { background: #9a9a9a; }
      /* [1.14.0] the line of a date or a dedication the dashboard took (no credit of its own: no click) */
      .dci-bc-textmark { background: #fff; color: #736dab; box-shadow: inset 0 0 0 1px #736dab; cursor: default; font-weight: normal; }
      html.dci-site-dark .dci-bc-textmark { background: transparent; color: #b9b4e8; box-shadow: inset 0 0 0 1px #b9b4e8; }
      #dci-artwork { position: fixed; top: 72px; right: 12px; z-index: 2147483000; display: flex; flex-direction: column; align-items: flex-end; gap: 4px;
        padding: 4px; border-radius: 6px; box-shadow: 0 4px 14px rgba(0, 0, 0, 0.2);
        /* MusicBrainz colours: a frame from MB purple to MB orange */
        border: 3px solid transparent; background: linear-gradient(#fff, #fff) padding-box, linear-gradient(135deg, #ba478f, #eb743b) border-box; }
      #dci-artwork { cursor: grab; touch-action: none; user-select: none; }
      #dci-artwork.dci-art-moving, #dci-artwork.dci-art-moving * { cursor: grabbing !important; }
      #dci-artwork .dci-art-img { display: block; padding: 0; border: 0; background: none; cursor: zoom-in; }
      #dci-artwork .dci-art-img img { pointer-events: none; -webkit-user-drag: none; }
      #dci-artwork .dci-art-img img { display: block; width: 120px; max-height: 120px; object-fit: contain; }
      #dci-artwork .dci-art-toggle { border: 1px solid #c8c5d6; border-radius: 3px; background: #f7f6fb; color: #262430; font: 12px/1.4 sans-serif; padding: 0 6px; cursor: pointer; }
      #dci-artwork.dci-art-collapsed .dci-art-img, #dci-artwork.dci-art-collapsed .dci-art-nav { display: none; }
      #dci-artwork .dci-art-nav { display: flex; align-items: center; gap: 6px; font: 12px/1.4 sans-serif; color: #262430; align-self: center; }
      #dci-artwork .dci-art-nav[hidden] { display: none; }
      #dci-artwork .dci-art-nav button:disabled { opacity: .45; cursor: default; }
      /* [1.17.0] (Z-CPVA4) the image large in the page, as wide as the tab; above and below it a click goes back */
      #dci-art-big { position: fixed; inset: 0; z-index: 2147483646; background: rgba(20, 18, 28, .82); overflow: auto; display: flex; flex-direction: column; align-items: center; }
      #dci-art-big .dci-big-bar { position: sticky; top: 0; display: flex; align-items: center; gap: 8px; padding: 6px 10px; font: 13px/1.4 sans-serif; color: #fff; }
      #dci-art-big .dci-big-bar button, #dci-art-big .dci-big-tab { border: 1px solid #8e8a9e; border-radius: 3px; background: #33303f; color: #fff; font: 14px/1 sans-serif; padding: 3px 8px; cursor: pointer; text-decoration: none; }
      #dci-art-big .dci-big-bar button:disabled { opacity: .45; cursor: default; }
      #dci-art-big .dci-big-img { width: 100%; height: auto; margin: auto 0; display: block; background: #fff; }
      /* [1.18.0] (Z-COCR) the frames for the text recognition */
      #dci-art-big .dci-big-wrap { position: relative; width: 100%; margin: auto 0; }
      #dci-art-big .dci-big-wrap .dci-big-img { margin: 0; }
      /* [1.26.0] (Credits Importer 3.231.0, Z-BIGFRAME) the large view in the frame of the small one: MB purple to MB orange
        (the frames of the text recognition lie inside it, over the image) */
      #dci-art-big .dci-big-wrap { box-sizing: border-box; border: 4px solid transparent; border-radius: 4px;
        background: linear-gradient(#fff, #fff) padding-box, linear-gradient(135deg, #ba478f, #eb743b) border-box; }
      #dci-art-big .dci-cocr-layer { position: absolute; inset: 0; cursor: crosshair; touch-action: none; }
      #dci-art-big .dci-cocr-frame { position: absolute; border: 2px solid #f2c94c; background: rgba(242, 201, 76, .12); cursor: move; box-sizing: border-box; }
      #dci-art-big .dci-cocr-n { position: absolute; left: 0; top: 0; background: #f2c94c; color: #222; font: 12px/1.4 sans-serif; padding: 0 5px; }
      #dci-art-big .dci-cocr-x { position: absolute; right: 0; top: 0; border: 0; background: #b23b2e; color: #fff; font: 12px/1.4 sans-serif; padding: 0 5px; cursor: pointer; }
      #dci-art-big .dci-cocr-h { position: absolute; right: -6px; bottom: -6px; width: 12px; height: 12px; background: #f2c94c; cursor: nwse-resize; }
      #dci-art-big .dci-cocr-note { font: 12px/1.4 sans-serif; color: #ddd; margin-left: 8px; }
      #dci-art-big .dci-cocr-note.dci-cocr-warn { color: #ffd479; }
      #dci-art-big .dci-cocr-note a { color: #9ecbff; }
      #dci-artwork .dci-art-nav button { border: 1px solid #c8c5d6; border-radius: 3px; background: #f7f6fb; color: #262430; font: 13px/1 sans-serif; padding: 1px 6px; cursor: pointer; }
      html.dci-site-dark #dci-artwork .dci-art-nav { color: #ecebf2; }
      html.dci-site-dark #dci-artwork .dci-art-nav button { border-color: #4a4758; background: #33303f; color: #ecebf2; }
      .dci-dg-unmapped-line { background-color: #fff3c4 !important; }
      .dci-bc-hl { background-color: rgba(235, 116, 59, 0.22) !important; box-shadow: 0 0 0 2px rgba(235, 116, 59, 0.6); border-radius: 2px; scroll-margin: 120px; }
      /* [1.22.0] (Z-WIKICOMP) Wikipedia: the mark after the value of the infobox, its row lit up */
      .dci-wp-mark { margin-left: 4px; vertical-align: baseline; }
      tr.dci-wp-hl > th, tr.dci-wp-hl > td { background-color: rgba(235, 116, 59, 0.22) !important; }
      .dci-dg-mark.dci-mark-off { opacity: 0.55; }
      /* [1.13.0] (review) while copying: the marks not in the text */
      html.dci-copying .dci-dg-mark { display: none !important; }
      .dci-dg-offline { opacity: 0.5; }
      .dci-bc-offtext { opacity: 0.45; text-decoration: line-through; }
      /* [1.9.0] a date and a track group the dashboard uses, in its colours (dates purple, tracks orange) */
      .dci-txt-date { text-decoration: underline dashed #736dab; text-decoration-thickness: 2px; text-underline-offset: 3px; }
      .dci-txt-tracks { text-decoration: underline dashed #eb743b; text-decoration-thickness: 2px; text-underline-offset: 3px; }
      /* [1.12.0] (Credits Importer 3.46.0, Z-DM) the site shown dark (its own theme, or a dark background): the marks for it */
      html.dci-site-dark .dci-dg-skip { background: #5c5a66; color: #ecebf2; }
      html.dci-site-dark .dci-dg-staged { background: #8a84c4; }
      html.dci-site-dark .dci-dg-removed { background: #6a6874; }
      html.dci-site-dark .dci-dg-unmapped { color: #1f1d29; }
      html.dci-site-dark .dci-dg-unmapped-line { background-color: rgba(224, 168, 0, 0.22) !important; }
      html.dci-site-dark .${HIGHLIGHT} { background-color: rgba(235, 116, 59, 0.24) !important; }
      html.dci-site-dark .dci-bc-hl { background-color: rgba(235, 116, 59, 0.3) !important; }
      html.dci-site-dark #dci-artwork { background: linear-gradient(#26242e, #26242e) padding-box, linear-gradient(135deg, #ba478f, #eb743b) border-box; box-shadow: 0 4px 14px rgba(0, 0, 0, 0.6); }
      html.dci-site-dark #dci-artwork .dci-art-toggle { border-color: #4a4758; background: #33303f; color: #ecebf2; }
      html.dci-site-dark .dci-txt-date { text-decoration-color: #a9a3e0; }
      html.dci-site-dark .dci-txt-tracks { text-decoration-color: #f29a6c; }
      html.dci-site-dark #dci-multi { background: #3a3220 !important; color: #f3dc94 !important; border-color: #6b5a2a !important; }`;
    // ((1.12.0, review) a page without a head – an XML view – gets it too)
    (document.head || document.documentElement).appendChild(style);
    watchSiteDark();
    copyWithoutMarks();
  }

  /**
   * [1.13.0] (Credits Importer 3.48.0, collected item Z-MCP; Q-ex) Text copied from the page comes without the marks ("○ ● ✓"): the
   * selection without them, as plain text (laid out as the page shows it) and as HTML.
   */
  let copyWatched = false;
  function copyWithoutMarks() {
    if (copyWatched) return;
    copyWatched = true;
    document.addEventListener('copy', (e) => {
      const sel = window.getSelection && window.getSelection();
      if (!sel || !sel.rangeCount || !e.clipboardData) return;
      const box = document.createElement('div');
      for (let i = 0; i < sel.rangeCount; i++) box.appendChild(sel.getRangeAt(i).cloneContents());
      const marks = box.querySelectorAll('.dci-dg-mark');
      if (!marks.length) return;
      marks.forEach((m) => m.remove());
      // ((1.13.0, review) the text as the page shows it – the marks hidden for a moment, the selection read; the copy never goes into
      // the page: no hidden text, no element of the page started)
      const html = document.documentElement;
      html.classList.add('dci-copying');
      let text = '';
      try {
        text = sel.toString();
      } finally {
        html.classList.remove('dci-copying');
      }
      // (the links and images of the copy with their whole addresses)
      box.querySelectorAll('a[href]').forEach((a) => { a.setAttribute('href', a.href); });
      box.querySelectorAll('img[src]').forEach((img) => { img.setAttribute('src', img.src); });
      e.clipboardData.setData('text/plain', text);
      e.clipboardData.setData('text/html', box.innerHTML);
      e.preventDefault();
    }, true);
  }

  /**
   * [1.12.0] (Credits Importer 3.46.0, Z-DM; Q-eg) Whether the site is shown dark: YouTube's dark theme (html[dark]), Discogs' (a
   * class or data attribute "dark" on html or body), else the lightness of the page's background (Bandcamp's own colours,
   * a dark-mode extension). (Its own classes do not count.)
   */
  function siteDark() {
    const h = document.documentElement;
    const b = document.body;
    if (isYoutube && h.hasAttribute('dark')) return true;
    // ((1.12.0, review) whole words only: "dark", "dark-mode", "theme-dark" … – not "header-dark"; the theme attribute "dark" or "…-dark")
    const DARK_CLASSES = ['dark', 'dark-mode', 'darkmode', 'dark-theme', 'theme-dark', 'is-dark', 'night', 'night-mode'];
    const flag = (el) => !!el && (String(el.className || '').split(/\s+/).some((c) => DARK_CLASSES.includes(c.toLowerCase()))
      || ['data-theme', 'data-color-mode', 'data-color-scheme', 'data-bs-theme'].some((a) => /^(?:dark|[\w-]*[-_]dark)$/i.test(el.getAttribute(a) || '')));
    if (flag(h) || flag(b)) return true;
    const bg = (el) => {
      if (!el) return null;
      const m = rgbOf(getComputedStyle(el).backgroundColor);
      if (!m || m.length < 3 || (m.length > 3 && Number(m[3]) === 0)) return null;
      const [r, g, bl] = m.slice(0, 3).map((x) => Number(x) / 255).map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
      return 0.2126 * r + 0.7152 * g + 0.0722 * bl;
    };
    // (the first background of its own from the page's main parts on: body, html; YouTube's app; Bandcamp's page)
    const parts = [document.querySelector('ytd-app'), document.getElementById('pgBd'), b, h];
    for (const el of parts) {
      const l = bg(el);
      if (l != null) return l < 0.2;
    }
    return false;
  }
  /**
   * [1.12.0] (review) A colour as [r, g, b, a] – also oklch(), lab(), color(…) as the browser gives them (through a canvas).
   */
  let rgbCanvas = null;
  function rgbOf(css) {
    const c = String(css || '');
    if (/^rgba?\(/i.test(c)) return c.match(/[\d.]+/g);
    if (!c || c === 'transparent') return null;
    try {
      rgbCanvas = rgbCanvas || document.createElement('canvas').getContext('2d', { willReadFrequently: true });
      rgbCanvas.clearRect(0, 0, 1, 1);
      // (a colour the canvas does not know leaves the transparent one)
      rgbCanvas.fillStyle = 'rgba(0, 0, 0, 0)';
      rgbCanvas.fillStyle = c;
      rgbCanvas.fillRect(0, 0, 1, 1);
      const [r, g, b, a] = rgbCanvas.getImageData(0, 0, 1, 1).data;
      return [r, g, b, a / 255].map(String);
    } catch {
      return null;
    }
  }
  let siteDarkWatched = false;
  function watchSiteDark() {
    const apply = () => {
      try {
        document.documentElement.classList.toggle('dci-site-dark', siteDark());
      } catch {
        /* (no page yet) */
      }
    };
    apply();
    if (siteDarkWatched) return;
    siteDarkWatched = true;
    // (a theme switched while the page is open: html's and body's attributes, the system's choice)
    let t = 0;
    const later = () => {
      clearTimeout(t);
      t = setTimeout(apply, 120);
    };
    const mo = new MutationObserver(later);
    const opts = { attributes: true, attributeFilter: ['class', 'dark', 'data-theme', 'data-color-mode', 'data-color-scheme', 'style'] };
    mo.observe(document.documentElement, opts);
    if (document.body) mo.observe(document.body, opts);
    try {
      const mq = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)');
      if (mq && mq.addEventListener) mq.addEventListener('change', later);
    } catch {
      /* (no matchMedia) */
    }
  }

  function highlight(el) {
    document.querySelectorAll(`.${HIGHLIGHT}`).forEach((x) => x.classList.remove(HIGHLIGHT));
    el.classList.add(HIGHLIGHT);
    el.scrollIntoView({ block: 'center', behavior: 'smooth' });
  }

  function trackRows(position) {
    const p = norm(position);
    if (!p) return [];
    const byAttr = [...document.querySelectorAll('[data-track-position]')]
      .filter((el) => norm(el.getAttribute('data-track-position')) === p);
    if (byAttr.length) return byAttr;
    const rows = [];
    for (const row of document.querySelectorAll('tr')) {
      const first = row.querySelector('td, th');
      if (first && norm(first.textContent) === p) rows.push(row);
    }
    return rows;
  }

  /**
   * Smallest ancestor (up to 5 levels) whose text also contains the role; otherwise the list item. [1.9.2] Never beyond the
   * cell of a table (nor the item of a list): the row of a track is no line of a credit (collected item 174).
   */
  function lineOf(el, role) {
    const cell = el.closest('td, th');
    const stop = el.closest('td, th, li');
    let cur = el;
    for (let i = 0; i < 5 && cur && cur !== document.body; i++) {
      // [1.10.0] nor the cell itself: its text has every credit of the track ("Flute – Oliver Lake" and "Written-By – Lake*")
      if (cur === cell) break;
      const text = roleNorm(cur.textContent);
      if (text.length > 400) break; // do not climb into whole sections
      if (role && text.includes(role)) return cur;
      if (cur === stop) break;
      cur = cur.parentElement;
    }
    return el.closest('li') || el;
  }

  const inTracklist = (el) => !!el.closest('[data-track-position], #release-tracklist, [id*="tracklist" i]');

  // --- Cover miniature: stays at the top of the Discogs tab while it is connected with MusicBrainz ----

  /** The cover of the release page: the page's preview image (og:image), else its first Discogs image. */
  function artworkUrl() {
    const og = document.querySelector('meta[property="og:image"]');
    if (og && og.content) return og.content;
    const img = [...document.querySelectorAll('img[src*="discogs.com"]')].find((i) => !i.closest('#dci-artwork'));
    return img ? img.src : '';
  }

  /**
   * [1.15.0] (Credits Importer 3.103.0, Z-CPVA) The images of this release on the page – the cover first, then those of its gallery and
   * of the page's data – one address each (Discogs's image addresses carry their source: an image of another release, an artist or a
   * label left out).
   */
  /** [1.16.0] (Z-CPVA2) An image address of Discogs: the address, its source ([R|A|L, id]) and the key of the image (the same in every size). */
  function artKey(u) {
    const url = String(u || '').replace(/\\u002F/gi, '/').replace(/\\\//g, '/').replace(/&amp;/g, '&').replace(/[\\"]+$/, '');
    if (!/^https:\/\/i\.discogs\.com\/\S+$/.test(url)) return null;
    const parts = url.replace(/^https:\/\/i\.discogs\.com\//, '').split(/[?#]/)[0].split('/');
    const opt = parts.map((x) => /^(?:rs|g|q|h|w|f|sm|el|ex|ar):/.test(x)).lastIndexOf(true);
    const rest = (opt >= 0 ? parts.slice(opt + 1) : parts).join('');
    let src = '';
    try {
      src = atob(rest.replace(/\.[a-z]{3,4}$/i, '').replace(/-/g, '+').replace(/_/g, '/'));
    } catch (e) { /* not encoded */ }
    const kind = (src.match(/(?:^|\/)([RAL])-(\d+)-/) || []);
    return { url, kind, key: kind[1] ? src.replace(/^.*\//, '') : rest };
  }

  /**
   * [1.17.0] (Credits Importer 3.108.0, Z-CPVA3) The release's images (its page holds only the first; the others come when its gallery
   * is opened): their addresses first in the list. [1.27.0] (Credits Importer 3.264.0, Z-DGAUTH) from the importer, which reads them with
   * the user's access (Discogs' API answers 401 without one since December 2026, so the companion asks it no more): kept per release
   * ('artList:<id>'), the box drawn again when they come. None: the page's as before.
   */
  const ART_API = { id: '', list: null, loading: false, listening: '' };
  function artApiLoad(rid, done) {
    if (!rid) return;
    const take = (v) => {
      const list = ((v && Array.isArray(v.list)) ? v.list : []).map(String).filter((u) => /^https:\/\/i\.discogs\.com\//.test(u)).slice(0, 200);
      if (!list.length) return false;
      const same = ART_API.id === rid && ART_API.list && ART_API.list.join('\n') === list.join('\n');
      ART_API.id = rid;
      ART_API.list = list;
      artCache = null;
      return !same;
    };
    if (ART_API.id !== rid) {
      ART_API.id = rid;
      ART_API.list = null;
    }
    let had = false;
    try {
      had = take(GM_getValue(`artList:${rid}`));
    } catch (e) { /* storage not available */ }
    if (had && ART_API.list.length > 1) setTimeout(done, 0);
    if (ART_API.listening === rid) return;
    ART_API.listening = rid;
    try {
      GM_addValueChangeListener(`artList:${rid}`, (name, oldValue, newValue) => {
        if (ART_API.listening === rid && take(newValue) && ART_API.list.length > 1) done();
      });
    } catch (e) { /* the page's images only */ }
  }
  /** [1.27.0] (Z-DGAUTH) The images of a release sent by the importer (status map): kept for its Discogs tabs (the last 20 releases). */
  function keepArtList(releaseId, images) {
    const rid = String(releaseId || '');
    const list = (Array.isArray(images) ? images : []).map(String).filter((u) => /^https:\/\/i\.discogs\.com\//.test(u)).slice(0, 200);
    if (!/^\d+$/.test(rid) || !list.length) return;
    const old = GM_getValue(`artList:${rid}`);
    if (old && Array.isArray(old.list) && old.list.join('\n') === list.join('\n')) return;
    GM_setValue(`artList:${rid}`, { list, ts: Date.now() });
    const index = [rid, ...(GM_getValue('artListIndex') || []).filter((x) => x !== rid)];
    index.slice(20).forEach((x) => GM_deleteValue(`artList:${x}`));
    GM_setValue('artListIndex', index.slice(0, 20));
  }
  let artCache = null;
  function artworkList() {
    // ((review) once per page state: the list is made again only when the page has other images or scripts
    const sig = `${location.href}|${document.images.length}|${document.scripts.length}|${ART_API.list ? ART_API.list.length : -1}`;
    if (artCache && artCache.sig === sig) return artCache.list;
    const rid = (location.pathname.match(/\/release\/(\d+)/) || [])[1] || '';
    const og = artworkUrl();
    const seen = new Map();
    const add = (u) => {
      const k = artKey(u);
      if (!k) return;
      const { url, kind, key } = k;
      // ((review) only images of this release – one whose source is not readable only as the page's cover
      if (kind[1] ? kind[1] !== 'R' || (rid && kind[2] !== rid) : url !== og) return;
      // ((review) the larger one of the same image
      const w = (u) => Number((u.match(/\/w:(\d+)\//) || [])[1] || 0);
      if (!seen.has(key) || w(url) > w(seen.get(key))) seen.set(key, url);
    };
    add(og);
    // ([1.17.0] Z-CPVA3) the API's images of this release (each in its order, after the cover of the page)
    if (ART_API.list && ART_API.id === rid) ART_API.list.forEach(add);
    document.querySelectorAll('img[src*="i.discogs.com"]').forEach((i) => { if (!i.closest('#dci-artwork, #dci-art-big')) add(i.currentSrc || i.src); });
    document.querySelectorAll('script:not([src])').forEach((sc) => {
      const t = sc.textContent || '';
      if (t.length > 4000000 || !t.includes('i.discogs.com')) return;
      for (const mt of t.matchAll(/https:(?:\\?\/|\\u002F){2}i\.discogs\.com[^"'\s<>]*/gi)) add(mt[0]);
    });
    artCache = { sig, list: [...seen.values()] };
    return artCache.list;
  }

  // ---------------------------------------------------------------------------
  // [1.18.0] (Credits Importer 3.114.0, Z-COCR) Frames for the text from cover art: drawn on the large image (drag across it; inside a
  // frame: move it; at its corner: change it; ✕: take it out); each frame is cut out and sent at once to the dashboard of the release,
  // which reads it and adds its text to its window of the text from cover art (✕ there takes it out here too)
  // ---------------------------------------------------------------------------
  const cocr = { frames: [], n: 0, drag: null, ctx: null, images: new Map() };
  // [1.25.0] (Credits Importer 3.227.0, Z-COMPLANG) the language of the importer's dashboard ("dci-lang" on musicbrainz.org – English
  // when it was never chosen, as there), kept for the other sites; the browser's language only while the dashboard was never opened
  const COMP_LANGS = ['en', 'de', 'es', 'fr'];
  const compLang = (() => {
    try {
      if (isMusicBrainz) {
        let code = 'en';
        try { code = JSON.parse(window.localStorage.getItem('dci-lang')) || 'en'; } catch (e) { /* none */ }
        if (!COMP_LANGS.includes(code)) code = 'en';
        if (GM_getValue('lang') !== code) GM_setValue('lang', code);
        return code;
      }
      const kept = GM_getValue('lang');
      if (COMP_LANGS.includes(kept)) return kept;
    } catch (e) { /* below */ }
    const nav = String(navigator.language || '').slice(0, 2).toLowerCase();
    return COMP_LANGS.includes(nav) ? nav : 'en';
  })();
  const COMP_TEXTS = {
    hint: { en: 'Frames for the text recognition: drag across the image – each frame goes to the import dashboard at once.', de: 'Rahmen für die Texterkennung: über das Bild ziehen – jeder Rahmen geht sofort ins Import-Dashboard.', es: 'Marcos para el reconocimiento de texto: arrastra sobre la imagen; cada marco va enseguida al panel de importación.', fr: 'Cadres pour la reconnaissance de texte\u00a0: faites glisser sur l’image – chaque cadre part aussitôt vers le tableau d’import.' },
    del: { en: 'Take out the frame', de: 'Rahmen herausnehmen', es: 'Quitar el marco', fr: 'Retirer le cadre' },
    noTab: { en: 'No import dashboard open for this release.', de: 'Kein Import-Dashboard für dieses Release offen.', es: 'No hay ningún panel de importación abierto para esta publicación.', fr: 'Aucun tableau d’import ouvert pour cette parution.' },
    open: { en: 'Open the release on MusicBrainz and start the import', de: 'Release auf MusicBrainz öffnen und Import starten', es: 'Abrir la publicación en MusicBrainz e iniciar la importación', fr: 'Ouvrir la parution sur MusicBrainz et lancer l’import' },
    notLinkedBc: { en: 'This Bandcamp page is linked to no release on MusicBrainz.', de: 'Diese Bandcamp-Seite ist mit keinem Release auf MusicBrainz verknüpft.', es: 'Esta página de Bandcamp no está enlazada a ninguna publicación de MusicBrainz.', fr: 'Cette page Bandcamp n’est liée à aucune parution de MusicBrainz.' },
    notLinkedDg: { en: 'This Discogs release is linked to no release on MusicBrainz.', de: 'Dieses Discogs-Release ist mit keinem Release auf MusicBrainz verknüpft.', es: 'Esta publicación de Discogs no está enlazada a ninguna publicación de MusicBrainz.', fr: 'Cette parution Discogs n’est liée à aucune parution de MusicBrainz.' },
    search: { en: 'Search on MusicBrainz', de: 'Auf MusicBrainz suchen', es: 'Buscar en MusicBrainz', fr: 'Rechercher sur MusicBrainz' },
    failed: { en: 'The frame could not be cut out (the image could not be loaded).', de: 'Der Ausschnitt ließ sich nicht schneiden (das Bild war nicht zu laden).', es: 'No se pudo recortar el marco (no se pudo cargar la imagen).', fr: 'Le cadre n’a pas pu être découpé (l’image n’a pas pu être chargée).' },
  };
  const compText = (k) => (COMP_TEXTS[k] && (COMP_TEXTS[k][compLang] || COMP_TEXTS[k].en)) || '';
  const cocrText = {
    hint: compText('hint'),
    del: compText('del'),
    noTab: compText('noTab'),
    open: compText('open'),
    notLinked: compText(isBandcamp ? 'notLinkedBc' : 'notLinkedDg'),
    search: compText('search'),
    failed: compText('failed'),
  };

  /** The image as a bitmap of its own pixels (Discogs's images allow it, else through the userscript manager). */
  function cocrBitmap(url) {
    if (!cocr.images.has(url)) {
      cocr.images.set(url, (async () => {
        let blob = null;
        const get = async (u) => {
          let b = null;
          try {
            const r = await fetch(u, { mode: 'cors', credentials: 'omit' });
            if (r.ok) b = await r.blob();
          } catch (e) { /* not allowed: below */ }
          if (!b && typeof GM_xmlhttpRequest === 'function') {
            b = await new Promise((ok) => GM_xmlhttpRequest({ method: 'GET', url: u, responseType: 'blob', onload: (x) => ok(x.status === 200 ? x.response : null), onerror: () => ok(null), ontimeout: () => ok(null) }));
          }
          return b;
        };
        // ([1.19.0] Z-COCRBC, review) Bandcamp: the image as uploaded ("_0") for the cut-out, else the one shown ("_10")
        if (/bcbits\.com\/img\/.+_10\.\w+$/.test(url)) blob = await get(url.replace(/_10(\.\w+)$/, '_0$1'));
        if (!blob) blob = await get(url);
        if (!blob) throw new Error('image');
        return createImageBitmap(blob);
      })());
      // ((review) a failure is not kept: tried again with the next frame
      cocr.images.get(url).catch(() => cocr.images.delete(url));
    }
    return cocr.images.get(url);
  }
  /** The frame cut out (its pixels as the image has them, at most 4000 px wide) and sent. */
  async function cocrSend(f, action) {
    // ((review) to the dashboard the frame was first sent to; none open: nothing sent (the note says so)
    if (!f.mbRelease) f.mbRelease = cocrMbRelease();
    if (!f.mbRelease) return;
    // ([1.19.0] Z-COCRBC) the site the frame is from
    const base = { type: 'ocr-crop', action, frameId: f.id, n: f.n, imgN: f.imgN, releaseId: cocrCtx() ? cocrCtx().currentReleaseId() : '', site: isBandcamp ? 'bandcamp' : 'discogs', mbRelease: f.mbRelease, ts: Date.now() };
    if (action === 'remove') {
      GM_setValue('cocrCrop', base);
      return;
    }
    try {
      const bmp = await cocrBitmap(f.url);
      const sx = Math.round(f.x * bmp.width);
      const sy = Math.round(f.y * bmp.height);
      const sw = Math.max(1, Math.round(f.w * bmp.width));
      const sh = Math.max(1, Math.round(f.h * bmp.height));
      const k = Math.min(1, 4000 / sw, 4000 / sh);
      const c = document.createElement('canvas');
      c.width = Math.max(1, Math.round(sw * k));
      c.height = Math.max(1, Math.round(sh * k));
      c.getContext('2d').drawImage(bmp, sx, sy, sw, sh, 0, 0, c.width, c.height);
      if (!cocr.frames.includes(f)) return;
      GM_setValue('cocrCrop', { ...base, dataUrl: c.toDataURL('image/png') });
      f.sent = true;
      cocrNote('');
    } catch (e) {
      cocrNote(cocrText.failed);
    }
  }
  /** The dashboard's context of this page (set by the Discogs side). */
  let cocrCtxFn = null;
  const cocrCtx = () => (cocrCtxFn ? cocrCtxFn() : null);
  const cocrMbRelease = () => {
    const c = cocrCtx();
    const m = c && c.liveMaps()[0];
    return (m && m.map && m.map.mbRelease) || '';
  };
  /** No dashboard open for the release: a note – a link that opens the release on MusicBrainz with the import, or a search. */
  const cocrLookups = new Map();
  async function cocrCheckTab() {
    const c = cocrCtx();
    if (!c || c.liveMaps().length) {
      cocrNote('');
      return;
    }
    // ([1.19.0] Z-COCRBC) the Bandcamp album or track: its address
    const discogs = isBandcamp ? String(c.currentReleaseId() || '') : `https://www.discogs.com/release/${c.currentReleaseId()}`;
    if (!discogs) {
      cocrNote(cocrText.noTab);
      return;
    }
    // ((review) looked up once per release; MusicBrainz not answering (503 …) is no "not linked"
    if (!cocrLookups.has(discogs)) {
      cocrLookups.set(discogs, (async () => {
        const r = await fetch(`https://musicbrainz.org/ws/2/url?resource=${encodeURIComponent(discogs)}&inc=release-rels&fmt=json`);
        if (r.status === 404) return '';
        if (!r.ok) throw new Error(String(r.status));
        const d = await r.json();
        // ((review) Bandcamp: the release it is the download or stream of, before one it sells as a medium
        const rels = (d.relations || []).filter((x) => x.release && x.release.id);
        const rel = (isBandcamp && rels.find((x) => /download|stream/i.test(x.type || ''))) || rels[0];
        return rel ? rel.release.id : '';
      })());
      cocrLookups.get(discogs).catch(() => cocrLookups.delete(discogs));
    }
    let mbid = '';
    try {
      mbid = await cocrLookups.get(discogs);
    } catch (e) {
      cocrNote(cocrText.noTab);
      return;
    }
    if (mbid) {
      cocrNote(cocrText.noTab, `https://musicbrainz.org/release/${mbid}/edit-relationships#dci-import&src=${encodeURIComponent(discogs)}`, cocrText.open);
    } else {
      // ((review) Bandcamp: the artist too, as Discogs's heading has it
      const title = isBandcamp ? ['#name-section h3 a, #name-section h3 span', '#name-section .trackTitle, h2.trackTitle'].map((q) => (document.querySelector(q) || {}).textContent || '').join(' ')
        : (document.querySelector('h1') || {}).textContent || '';
      // ((review) the title as words (no signs of the search: "AC/DC", ":")
      const words = title.replace(/[\\/:+\-!(){}[\]^"~*?|&]+/g, ' ').replace(/\s+/g, ' ').trim();
      cocrNote(cocrText.notLinked, `https://musicbrainz.org/search?type=release&query=${encodeURIComponent(words)}`, cocrText.search);
    }
  }
  function cocrNote(text, href, label) {
    const big = document.getElementById('dci-art-big');
    const el = big && big.querySelector('.dci-cocr-note');
    if (!el) return;
    el.textContent = text || cocrText.hint;
    el.classList.toggle('dci-cocr-warn', !!text);
    if (href) {
      const a = document.createElement('a');
      a.href = href;
      a.target = '_blank';
      a.rel = 'noopener';
      a.textContent = label;
      el.append(' ', a);
    }
  }
  /** [1.25.0] (Z-BCHIRES) The address of the image shown as the page lists it ("_10" also while "_0" is shown): the frames' image. */
  const bigImgUrl = (big) => { const img = big && big.querySelector('.dci-big-img'); return img ? img.dataset.listUrl || img.getAttribute('src') : ''; };
  /** The frames of the image shown, on it. */
  function cocrDraw() {
    const big = document.getElementById('dci-art-big');
    const layer = big && big.querySelector('.dci-cocr-layer');
    if (!layer) return;
    const url = bigImgUrl(big);
    layer.innerHTML = cocr.frames.filter((f) => f.url === url).map((f) => `<div class="dci-cocr-frame" data-cocr="${f.id}" style="left:${f.x * 100}%;top:${f.y * 100}%;width:${f.w * 100}%;height:${f.h * 100}%">
      <span class="dci-cocr-n">${f.n}</span><button type="button" class="dci-cocr-x" title="${cocrText.del}" aria-label="${cocrText.del}">✕</button><span class="dci-cocr-h"></span></div>`).join('');
  }
  function cocrRemove(id, tell) {
    const f = cocr.frames.find((x) => x.id === id);
    if (!f) return;
    cocr.frames = cocr.frames.filter((x) => x !== f);
    cocrDraw();
    if (tell) cocrSend(f, 'remove');
  }
  /** Drawing, moving, changing a frame (pointer). */
  function cocrPointerDown(e) {
    if (e.button !== 0) return; // ((review) only the main button
    const layer = e.currentTarget;
    const r = layer.getBoundingClientRect();
    const px = (e.clientX - r.left) / r.width;
    const py = (e.clientY - r.top) / r.height;
    const x = e.target.closest('.dci-cocr-x');
    const el = e.target.closest('.dci-cocr-frame');
    e.preventDefault();
    e.stopPropagation();
    if (x && el) {
      cocrRemove(el.dataset.cocr, true);
      return;
    }
    const url = bigImgUrl(layer.closest('#dci-art-big'));
    let f = el ? cocr.frames.find((y) => y.id === el.dataset.cocr) : null;
    let mode = 'move';
    if (!f) {
      const box = document.getElementById('dci-artwork');
      const list = box ? JSON.parse(box.dataset.list || '[]') : [];
      f = { id: `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}`, n: ++cocr.n, imgN: Math.max(1, list.indexOf(url) + 1), url, x: px, y: py, w: 0, h: 0, sent: false };
      cocr.frames.push(f);
      mode = 'new';
    } else if (e.target.closest('.dci-cocr-h')) mode = 'size';
    cocr.drag = { f, mode, px, py, start: { x: f.x, y: f.y, w: f.w, h: f.h }, r };
    layer.setPointerCapture(e.pointerId);
  }
  function cocrPointerMove(e) {
    const d = cocr.drag;
    if (!d) return;
    if (!(e.buttons & 1)) {
      cocrPointerUp();
      return;
    }
    const px = Math.min(1, Math.max(0, (e.clientX - d.r.left) / d.r.width));
    const py = Math.min(1, Math.max(0, (e.clientY - d.r.top) / d.r.height));
    const f = d.f;
    if (d.mode === 'new') Object.assign(f, { x: Math.min(px, d.px), y: Math.min(py, d.py), w: Math.abs(px - d.px), h: Math.abs(py - d.py) });
    else if (d.mode === 'size') Object.assign(f, { w: Math.max(0.01, Math.min(1 - f.x, d.start.w + px - d.px)), h: Math.max(0.01, Math.min(1 - f.y, d.start.h + py - d.py)) });
    else Object.assign(f, { x: Math.min(1 - f.w, Math.max(0, d.start.x + px - d.px)), y: Math.min(1 - f.h, Math.max(0, d.start.y + py - d.py)) });
    cocrDraw();
  }
  function cocrPointerUp() {
    const d = cocr.drag;
    cocr.drag = null;
    if (!d) return;
    const f = d.f;
    // a click without a frame: nothing
    if (d.mode === 'new' && (f.w < 0.01 || f.h < 0.01)) {
      cocr.frames = cocr.frames.filter((x) => x !== f);
      cocr.n -= 1;
      cocrDraw();
      return;
    }
    const moved = ['x', 'y', 'w', 'h'].some((k) => Math.abs(f[k] - d.start[k]) > 0.002);
    if (d.mode !== 'new' && !moved) return;
    cocrDraw();
    cocrSend(f, d.mode === 'new' ? 'add' : 'change');
    cocrCheckTab();
  }

  /**
   * [1.19.0] (Credits Importer 3.119.0, Z-COCRBC) Bandcamp: every artwork of the page – the album's and those of the media to buy
   * (their photos) – large in the companion's view with its frames, a click on one of them opens it there (in place of Bandcamp's own
   * large image; ↗ opens it in a tab). The images: the addresses of the page's large views ("_10"; the cut-out from "_0", as uploaded), in their order.
   */
  const bcArtPage = () => { const h = bandcampPage(); return !!(h.album || h.trackUrl); };
  function bcArtList() {
    const seen = [];
    // ((review) not the artist's photo of the page's side column
    document.querySelectorAll('a.popupImage[href], #tralbumArt a[href*="bcbits.com"], .package-photo a[href*="bcbits.com"]').forEach((a) => {
      if (a.closest('.bio-pic, #bio-container, #dci-art-big')) return;
      const u = String(a.href || '').replace(/^http:/, 'https:');
      if (/bcbits\.com\/img\//.test(u) && !seen.includes(u)) seen.push(u);
    });
    return seen;
  }
  function bcArtBox() {
    let box = document.getElementById('dci-artwork');
    if (!box) {
      box = document.createElement('div');
      box.id = 'dci-artwork';
      box.hidden = true;
      box.style.display = 'none'; // (a holder of the list only: the miniature is Discogs's)
      box.innerHTML = '<img alt=""><span class="dci-art-nav"><span class="dci-art-n"></span></span>';
      document.body.appendChild(box);
    }
    box.dataset.list = JSON.stringify(bcArtList());
    return box;
  }
  function bcArtInit() {
    if (bcArtInit.done) return;
    bcArtInit.done = true;
    ensureStyle();
    document.addEventListener('click', (e) => {
      const a = e.target.closest && e.target.closest('a.popupImage[href], .package-photo a[href*="bcbits.com"]');
      // ((review) only on an album's or a track's page; [1.20.0] (Z-CPNOLINK) only with a dashboard of this release open – else
      // Bandcamp's own view of the images, with its arrows)
      if (!a || e.button !== 0 || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey || !bcArtPage()) return;
      if (!cocrCtxFn || !cocrCtxFn().liveMaps().length) return;
      const box = bcArtBox();
      const list = JSON.parse(box.dataset.list || '[]');
      const i = list.indexOf(String(a.href || '').replace(/^http:/, 'https:'));
      if (i < 0) return;
      e.preventDefault();
      e.stopImmediatePropagation();
      box.dataset.i = String(i);
      box.querySelector('img').src = list[i];
      artBigOpen(box);
    }, true);
  }

  /** [1.15.0] (Z-CPVA) The image the miniature shows (‹ ›: the others, after the last the first again); the counter "2 / 7". */
  function artShow(box, k) {
    const list = JSON.parse(box.dataset.list || '[]');
    if (!list.length) return;
    const i = ((k % list.length) + list.length) % list.length;
    box.dataset.i = String(i);
    const img = box.querySelector('img');
    if (img.getAttribute('src') !== list[i]) img.src = list[i];
    const nav = box.querySelector('.dci-art-nav');
    // ([1.17.0] Z-CPVA3) one image: the arrows greyed, "1 / 1"
    nav.hidden = false;
    nav.classList.toggle('dci-art-one', list.length < 2);
    nav.querySelectorAll('button').forEach((b) => { b.disabled = list.length < 2; });
    nav.querySelector('.dci-art-n').textContent = `${i + 1} / ${list.length}`;
    if (document.getElementById('dci-art-big')) artBigShow(i);
  }

  /**
   * [1.17.0] (Credits Importer 3.108.0, Z-CPVA4) The image of the miniature large in the page – as wide as the tab (the companion is meant
   * for a split view); ‹ › and "2 / 7" as in the miniature; a click beside the image or Esc closes it, ↗ opens it in a new tab.
   */
  function artBigOpen(box) {
    let big = document.getElementById('dci-art-big');
    let labels = {};
    try {
      labels = JSON.parse(box.dataset.labels || '{}');
    } catch (e) { /* none */ }
    if (!big) {
      big = document.createElement('div');
      big.id = 'dci-art-big';
      big.setAttribute('role', 'dialog');
      big.setAttribute('aria-modal', 'true');
      big.innerHTML = '<div class="dci-big-bar"><button type="button" class="dci-big-prev">‹</button><span class="dci-big-n"></span><button type="button" class="dci-big-next">›</button>'
        + '<a class="dci-big-tab" target="_blank" rel="noopener">↗</a><button type="button" class="dci-big-close">✕</button><span class="dci-cocr-note"></span></div>'
        // [1.18.0] (Z-COCR) the frames over the image
        + '<div class="dci-big-wrap"><img class="dci-big-img" alt=""><div class="dci-cocr-layer"></div></div>';
      document.body.appendChild(big);
      const layer = big.querySelector('.dci-cocr-layer');
      layer.addEventListener('pointerdown', cocrPointerDown);
      layer.addEventListener('pointermove', cocrPointerMove);
      layer.addEventListener('pointerup', cocrPointerUp);
      layer.addEventListener('pointercancel', cocrPointerUp);
      layer.addEventListener('lostpointercapture', () => { if (cocr.drag) cocrPointerUp(); });
      big.addEventListener('click', (e) => {
        if (e.target.closest('.dci-big-img, .dci-big-tab, .dci-big-wrap, .dci-cocr-note')) return;
        if (e.target.closest('.dci-big-prev')) return artShow(box, Number(box.dataset.i || 0) - 1);
        if (e.target.closest('.dci-big-next')) return artShow(box, Number(box.dataset.i || 0) + 1);
        artBigClose();
      });
      document.addEventListener('keydown', artBigKey, true);
    }
    big.title = labels.artBig || '';
    big.querySelector('.dci-big-close').setAttribute('aria-label', labels.artBig || 'Close');
    big.querySelector('.dci-big-tab').title = labels.artTab || '';
    big.querySelector('.dci-big-prev').setAttribute('aria-label', labels.artPrev || 'Previous image');
    big.querySelector('.dci-big-next').setAttribute('aria-label', labels.artNext || 'Next image');
    artBigShow(Number(box.dataset.i || 0));
    cocrNote('');
    cocrCheckTab();
  }
  function artBigShow(i) {
    const big = document.getElementById('dci-art-big');
    const box = document.getElementById('dci-artwork');
    if (!big || !box) return;
    const list = JSON.parse(box.dataset.list || '[]');
    const url0 = list[i] || box.querySelector('img').getAttribute('src') || '';
    // [1.25.0] (Credits Importer 3.227.0, Z-BCHIRES) Bandcamp: the image as uploaded ("_0") in place of the page's large view ("_10") –
    // "High-resolution images" of the dashboard (on unless switched off); one that does not load: the large view again
    const url = bcHiResOf(url0);
    const img = big.querySelector('.dci-big-img');
    img.dataset.listUrl = url0;
    if (img.getAttribute('src') !== url) {
      img.onerror = url !== url0 ? () => { img.onerror = null; img.src = url0; big.querySelector('.dci-big-tab').href = url0; } : null;
      img.src = url;
    }
    big.querySelector('.dci-big-tab').href = url;
    big.querySelector('.dci-big-n').textContent = `${i + 1} / ${Math.max(1, list.length)}`;
    big.querySelectorAll('.dci-big-prev, .dci-big-next').forEach((b) => { b.disabled = list.length < 2; });
    cocrDraw();
  }
  /** [1.25.0] (Z-BCHIRES) A Bandcamp image's address as uploaded ("…_0.jpg"), with "High-resolution images" on; else as it is. */
  function bcHiResOf(url) {
    let on = true;
    try { on = GM_getValue('bcHiRes') !== false; } catch (e) { /* on */ }
    return isBandcamp && on && /bcbits\.com\/img\/.+_10\.\w+$/.test(url) ? url.replace(/_10(\.\w+)$/, '_0$1') : url;
  }
  function artBigClose() {
    // ((Z-COCR 1.18.0, review) a frame being drawn: finished as it is
    if (cocr.drag) cocrPointerUp();
    const big = document.getElementById('dci-art-big');
    if (big) big.remove();
    document.removeEventListener('keydown', artBigKey, true);
  }
  function artBigKey(e) {
    if (e.key === 'Escape') {
      e.preventDefault();
      artBigClose();
      return;
    }
    // [1.24.0] (Credits Importer 3.220.0, Z-IMGARROWS2) ← / → the image before / after, after the last the first again (artShow counts
    // round); not while typing in a field of the page
    if ((e.key === 'ArrowLeft' || e.key === 'ArrowRight') && !e.ctrlKey && !e.metaKey && !e.altKey && !e.shiftKey && !artTyping(e.target)) {
      const box = document.getElementById('dci-artwork');
      if (!box || !document.getElementById('dci-art-big')) return;
      e.preventDefault();
      e.stopPropagation();
      artShow(box, Number(box.dataset.i || 0) + (e.key === 'ArrowLeft' ? -1 : 1));
    }
  }
  /** [1.24.0] Whether a key goes to a field of the page (an input, a text area, something editable). */
  const artTyping = (el) => !!(el && (el.isContentEditable || /^(?:input|textarea|select)$/i.test(el.tagName || '')));
  /** [1.24.0] (Z-IMGARROWS2) ← / → on the miniature itself (its image or its ‹ › focused): the image before / after. */
  function artBoxKey(e) {
    if ((e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') || e.ctrlKey || e.metaKey || e.altKey || e.shiftKey) return;
    const box = document.getElementById('dci-artwork');
    if (!box || !box.contains(e.target)) return;
    e.preventDefault();
    artShow(box, Number(box.dataset.i || 0) + (e.key === 'ArrowLeft' ? -1 : 1));
  }

  function renderArtwork(map) {
    let box = document.getElementById('dci-artwork');
    const url = map ? artworkUrl() : '';
    if (!url) {
      if (box) box.remove();
      return;
    }
    ensureStyle();
    const labels = map.labels || {};
    if (!box) {
      box = document.createElement('div');
      box.id = 'dci-artwork';
      box.innerHTML = '<button type="button" class="dci-art-img"><img alt=""></button><div class="dci-art-nav" hidden><button type="button" class="dci-art-prev">‹</button>'
        + '<span class="dci-art-n"></span><button type="button" class="dci-art-next">›</button></div><button type="button" class="dci-art-toggle"></button>';
      document.body.appendChild(box);
      // [1.15.0] (Z-CPVA) ‹ › only choose the image of the miniature (a click on it opens Discogs's image view, as before)
      box.querySelector('.dci-art-prev').addEventListener('click', (e) => {
        e.preventDefault();
        artShow(box, Number(box.dataset.i || 0) - 1);
      });
      box.querySelector('.dci-art-next').addEventListener('click', (e) => {
        e.preventDefault();
        artShow(box, Number(box.dataset.i || 0) + 1);
      });
      box.querySelector('.dci-art-img').addEventListener('click', (e) => {
        e.preventDefault();
        // The end of a move is not a click on the cover
        if (box.dataset.moved === '1') {
          box.dataset.moved = '';
          return;
        }
        // ([1.17.0] Z-CPVA4) large in the page (no new tab): a click beside it or Esc back to the page
        artBigOpen(box);
      });
      makeArtMovable(box);
      box.addEventListener('keydown', artBoxKey); // [1.24.0] (Z-IMGARROWS2)
      box.querySelector('.dci-art-toggle').addEventListener('click', () => {
        const collapsed = !box.classList.contains('dci-art-collapsed');
        box.classList.toggle('dci-art-collapsed', collapsed);
        try {
          localStorage.setItem('dci-art-collapsed', collapsed ? '1' : '');
        } catch (e) { /* only for this tab */ }
        artLabels(box);
      });
      try {
        box.classList.toggle('dci-art-collapsed', localStorage.getItem('dci-art-collapsed') === '1');
      } catch (e) { /* expanded */ }
    }
    box.dataset.labels = JSON.stringify(labels);
    const img = box.querySelector('img');
    // [1.17.0] (Z-CPVA3) the release's images ([1.27.0] from the importer): the box drawn again with them
    artApiLoad((location.pathname.match(/\/release\/(\d+)/) || [])[1] || '', () => {
      // ((review) the box switched off or gone while the API was asked: not drawn again
      if (document.getElementById('dci-artwork')) renderArtwork(map);
    });
    // [1.15.0] (Z-CPVA) the release's images: the one chosen stays while the list is the same
    const list = [...artworkList()];
    if (!list.length) list.push(url);
    // ((review) the image shown stays when the list changes (images loaded later)
    const shown = img.getAttribute('src');
    box.dataset.list = JSON.stringify(list);
    artShow(box, Math.max(0, list.indexOf(shown)));
    if (!img.getAttribute('src')) img.src = url;
    const prev = box.querySelector('.dci-art-prev');
    const next = box.querySelector('.dci-art-next');
    prev.title = labels.artPrev || 'Previous image';
    next.title = labels.artNext || 'Next image';
    prev.setAttribute('aria-label', prev.title);
    next.setAttribute('aria-label', next.title);
    box.querySelector('.dci-art-img').title = labels.artwork || '';
    img.alt = labels.artwork || '';
    artLabels(box);
  }

  /** "Defaults" in the dashboard: the cover box goes back to its place, unfolded (once per reset). */
  function resetArt(ts) {
    try {
      if (!ts || Number(localStorage.getItem('dci-art-reset') || 0) >= ts) return;
      localStorage.removeItem('dci-art-pos');
      localStorage.removeItem('dci-art-collapsed');
      localStorage.setItem('dci-art-reset', String(ts));
    } catch (e) {
      return;
    }
    const box = document.getElementById('dci-artwork');
    if (!box) return;
    Object.assign(box.style, { left: '', top: '', right: '' });
    box.classList.remove('dci-art-collapsed');
    artLabels(box);
  }

  /** The cover box can be dragged anywhere in the window; its place is remembered for Discogs. */
  function placeArt(box, x, y) {
    const w = box.offsetWidth || 130;
    const h = box.offsetHeight || 40;
    const left = Math.max(0, Math.min(window.innerWidth - w, x));
    const top = Math.max(0, Math.min(window.innerHeight - Math.min(h, 40), y));
    Object.assign(box.style, { left: `${left}px`, top: `${top}px`, right: 'auto' });
    return { x: left, y: top };
  }

  function makeArtMovable(box) {
    try {
      const saved = JSON.parse(localStorage.getItem('dci-art-pos') || 'null');
      if (saved && Number.isFinite(saved.x) && Number.isFinite(saved.y)) requestAnimationFrame(() => placeArt(box, saved.x, saved.y));
    } catch (e) { /* default place */ }
    box.addEventListener('pointerdown', (e) => {
      if (e.button !== 0 || e.target.closest('.dci-art-toggle, .dci-art-nav')) return;
      const r = box.getBoundingClientRect();
      const dx = e.clientX - r.left;
      const dy = e.clientY - r.top;
      const sx = e.clientX;
      const sy = e.clientY;
      let moving = false;
      const move = (ev) => {
        if (!moving && Math.abs(ev.clientX - sx) + Math.abs(ev.clientY - sy) < 5) return;
        if (!moving) {
          moving = true;
          box.classList.add('dci-art-moving');
          box.setPointerCapture(e.pointerId);
        }
        ev.preventDefault();
        placeArt(box, ev.clientX - dx, ev.clientY - dy);
      };
      const end = () => {
        box.removeEventListener('pointermove', move);
        box.removeEventListener('pointerup', end);
        box.removeEventListener('pointercancel', end);
        if (!moving) return;
        box.classList.remove('dci-art-moving');
        box.dataset.moved = '1';
        setTimeout(() => { box.dataset.moved = ''; }, 400);
        const p = box.getBoundingClientRect();
        try {
          localStorage.setItem('dci-art-pos', JSON.stringify({ x: Math.round(p.left), y: Math.round(p.top) }));
        } catch (err) { /* only for now */ }
      };
      box.addEventListener('pointermove', move);
      box.addEventListener('pointerup', end);
      box.addEventListener('pointercancel', end);
    });
    window.addEventListener('resize', () => {
      if (box.isConnected && box.style.left) placeArt(box, parseFloat(box.style.left), parseFloat(box.style.top));
    });
  }

  function artLabels(box) {
    let labels = {};
    try {
      labels = JSON.parse(box.dataset.labels || '{}');
    } catch (e) { /* none */ }
    const collapsed = box.classList.contains('dci-art-collapsed');
    const t = box.querySelector('.dci-art-toggle');
    t.textContent = collapsed ? '🖼' : '–';
    t.title = (collapsed ? labels.artworkShow : labels.artworkHide) || '';
    t.setAttribute('aria-label', t.title);
  }

  // --- Status marks: which Discogs credits are in MusicBrainz, staged, open, skipped or not mapped ----

  // [1.21.0] (Credits Importer 3.131.0, Z-CPREMOVED) removed: staged, then taken out in the relationship editor by hand – grey, not red
  // [1.23.0] (Credits Importer 3.188.0, Z-COMPMARK) same: on MusicBrainz already, written otherwise ("Chaims" – chimes) – "≈"
  const MARK_SYMBOL = { mb: '✓', staged: '●', open: '○', skip: '–', unmapped: '!', pending: '✗', removed: '✗', same: '≈' };

  /**
   * The tooltip of a mark: where (track position or role), status, note, checked; [1.8.3] switched off, and what a click
   * does ("Click switches": skip / take again, resting the pointer shows the row; else: show the row).
   */
  function markTitle(map, item, status, note, where) {
    const labels = map.labels || {};
    const checked = map.checked && (status === 'mb' || status === 'pending') ? ` (${labels.checked || ''})` : '';
    const off = item.off ? ` (${labels.isOff || ''})` : '';
    const act = map.toggle ? `${(item.off ? labels.on : labels.off) || ''}; ${labels.hover || ''}` : labels.click || '';
    return `${where ? `${where}: ` : ''}${labels[status] || status}${note ? ` ${note}` : ''}${checked}${off} – ${act}`.trim();
  }

  function renderStatus(map) {
    ensureStyle();
    document.querySelectorAll('.dci-dg-mark').forEach((m) => m.remove());
    document.querySelectorAll('.dci-dg-unmapped-line').forEach((m) => m.classList.remove('dci-dg-unmapped-line'));
    document.querySelectorAll('.dci-dg-offline').forEach((m) => m.classList.remove('dci-dg-offline'));
    if (!map || !map.enabled) return;
    expandCredits();
    // [1.8.3] lines whose marks are all switched off are greyed
    const lines = new Map();
    const place = (item, found, status, note, pos = '') => {
      const mark = document.createElement('button');
      mark.type = 'button';
      mark.className = `dci-dg-mark dci-dg-${status}${item.off ? ' dci-mark-off' : ''}`;
      mark.dataset.row = item.row;
      if (pos) mark.dataset.pos = pos;
      mark.textContent = MARK_SYMBOL[status] || '?';
      mark.title = markTitle(map, item, status, note, pos);
      // [1.9.2] never into a table row or the table itself: there the mark is a cell of its own and shifts the columns (the
      // title and its credits in the narrow column of the duration, written letter by letter downwards; collected item 174)
      if (found.el.matches && found.el.matches('tr, tbody, thead, tfoot, table')) return;
      found.el.insertBefore(mark, found.el.firstChild);
      if (item.unmapped) found.el.classList.add('dci-dg-unmapped-line');
      // (the credit's list item; the element found may be only the name inside it)
      const line = found.el.closest('li') || found.el;
      lines.set(line, (lines.get(line) !== false) && !!item.off);
    };
    for (const item of map.items || []) {
      // A credit on Discogs track lines: a mark on each of its lines, with the status of that track
      if (item.byPos && item.byPos.length) {
        let any = false;
        for (const p of item.byPos) {
          const found = findCreditAt(item, p.pos);
          if (!found) continue;
          any = true;
          place(item, found, item.unmapped ? 'unmapped' : p.status, p.note || '', p.pos);
        }
        if (any) continue;
      }
      const found = findCredit(item);
      if (!found || found.score < 3) continue;
      place(item, found, item.unmapped ? 'unmapped' : item.status, item.note || '');
    }
    lines.forEach((allOff, el) => { if (allOff) el.classList.add('dci-dg-offline'); });
  }

  /** The credit line of an artist (or label) with a role inside the Discogs line of one track. */
  function findCreditAt(cmd, position) {
    const role = roleNorm(cmd.base || cmd.role);
    const kind = cmd.labelId ? 'label' : 'artist';
    const entityId = cmd.labelId || cmd.artistId;
    if (!entityId) return null;
    const re = new RegExp(`/${kind}/${entityId}(?:[-/?#]|$)`);
    let best = null;
    for (const row of trackRows(position)) {
      for (const a of row.querySelectorAll(`a[href*="/${kind}/"]`)) {
        if (!re.test(a.getAttribute('href') || '')) continue;
        const line = lineOf(a, role);
        const score = role && roleNorm(line.textContent).includes(role) ? 3 : 1;
        // [1.9.2] in a track's line only the credit with the role ("Flute – Oliver Lake", not "Written-By – Lake*"); without
        // one the credit gets no mark there (its line in the credits keeps its own; collected item 174)
        if (role && score < 3) continue;
        if (!best || score > best.score) best = { el: line, score };
      }
    }
    return best;
  }

  /** The best matching credit line for an artist (or label) and a role, without highlighting it. */
  function findCredit(cmd) {
    const role = roleNorm(cmd.base || cmd.role);
    const full = roleNorm(cmd.role);
    const positions = (cmd.positions || []).filter(Boolean);
    const rowsForTrack = positions.flatMap(trackRows);
    const kind = cmd.labelId ? 'label' : 'artist';
    const entityId = cmd.labelId || cmd.artistId;
    if (!entityId) return null;
    const re = new RegExp(`/${kind}/${entityId}(?:[-/?#]|$)`);
    let best = null;
    for (const a of document.querySelectorAll(`a[href*="/${kind}/"]`)) {
      if (!re.test(a.getAttribute('href') || '')) continue;
      const line = lineOf(a, role);
      let score = 0;
      if (role && roleNorm(line.textContent).includes(role)) score += 3;
      // [1.9.0] two lines of one artist with the same role ("Vocals [Clean]", "Vocals [Screams]"): the one with its details
      if (full && full !== role && roleNorm(line.textContent).includes(full)) score += 2;
      if (positions.length && rowsForTrack.some((r) => r.contains(a))) score += 1;
      if (!positions.length && !inTracklist(a)) score += 1;
      if (!best || score > best.score) best = { el: line, score };
    }
    return best;
  }

  function locate(cmd) {
    const role = roleNorm(cmd.base || cmd.role);
    const positions = (cmd.positions || []).filter(Boolean);
    const rowsForTrack = positions.flatMap(trackRows);

    let anchors = [];
    // Artists link to /artist/<id>; companies ("Companies, etc.") link to /label/<id>.
    const kind = cmd.labelId ? 'label' : 'artist';
    const entityId = cmd.labelId || cmd.artistId;
    if (entityId) {
      const re = new RegExp(`/${kind}/${entityId}(?:[-/?#]|$)`);
      anchors = [...document.querySelectorAll(`a[href*="/${kind}/"]`)].filter((a) => re.test(a.getAttribute('href') || ''));
    }
    if (!anchors.length && (cmd.anv || cmd.artistName)) {
      // Credits without a Discogs artist ID: match the name (Discogs marks name variations with "*").
      const names = [cmd.anv, cmd.artistName].map(norm).filter(Boolean);
      anchors = [...document.querySelectorAll('a, span')]
        .filter((el) => !el.children.length && names.includes(norm(el.textContent).replace(/\*$/, '')));
    }

    let best = null;
    const full = roleNorm(cmd.role);
    for (const a of anchors) {
      const line = lineOf(a, role);
      let score = 0;
      if (role && roleNorm(line.textContent).includes(role)) score += 3;
      if (full && full !== role && roleNorm(line.textContent).includes(full)) score += 2; // [1.9.0] as in findCredit
      if (positions.length && rowsForTrack.some((r) => r.contains(a))) score += 3;
      if (!positions.length && !inTracklist(a)) score += 2;
      if (!best || score > best.score) best = { el: line, score };
    }
    if (best && (best.score > 0 || !role)) {
      highlight(best.el);
      return role && best.score >= 3 ? 'credit' : 'artist';
    }
    if (rowsForTrack.length) {
      highlight(rowsForTrack[0]);
      return 'track';
    }
    return 'none';
  }

  function expandCredits() {
    const buttons = document.querySelectorAll('#release-credits button, [id*="credits" i] button');
    for (const b of buttons) {
      if (b.getAttribute('aria-expanded') !== 'true' && /(show|more|mehr|alle|all)/i.test(b.textContent)) b.click();
    }
  }

  async function locateWithRetry(cmd) {
    ensureStyle();
    let result = 'none';
    // The page may still be rendering after a navigation, so try a few times.
    for (let attempt = 0; attempt < 5; attempt++) {
      result = locate(cmd);
      if (result === 'credit' || (!cmd.role && result !== 'none')) return result;
      if (attempt === 1) expandCredits();
      await new Promise((resolve) => setTimeout(resolve, 600));
    }
    return result;
  }

  // --- [1.8.0] Bandcamp: album and track pages of *.bandcamp.com --------------------------------------------------
  // The page's data ("data-tralbum") says which album it belongs to. The credits are lines of plain text (separated by
  // <br>), so a credit is found by the text of its line (and of the part of the line, "mixed by B" of "Written by A,
  // mixed by B"), as the dashboard read it. Marks go before each part, only into the credits; a credit from the "about"
  // text is shown by marking its sentence. Bandcamp shortens long texts ("more"): they are opened first.

  /** The album (its URL as the dashboard writes it), the track page (its path) and track number of this page. */
  function bandcampPage() {
    let data = null;
    const el = document.querySelector('[data-tralbum]');
    try {
      data = el ? JSON.parse(el.getAttribute('data-tralbum')) : null;
    } catch (e) { /* not an album or track page */ }
    const host = location.hostname.toLowerCase();
    const path = location.pathname.replace(/\/+$/, '');
    const slug = (u) => (String(u || '').match(/\/album\/([^/?#\s]+)/) || [])[1] || '';
    const isTrack = /^\/track\/[^/]+$/.test(path);
    const album = slug(path) || (isTrack && data ? slug(data.album_url) : '');
    const info = isTrack && data && (data.trackinfo || [])[0];
    // [1.8.4] a track page is also a release of its own (a single; Credits Importer 3.28.1 reads it as one)
    return { album: album ? `https://${host}/album/${album}` : '', trackUrl: isTrack ? `https://${host}${path}` : '', page: isTrack ? path : '',
      track: info ? String(info.track_num || '') : '' };
  }

  /**
   * [1.8.4] This page as the dashboard names the place of a credit: '' for the release's own page (the album page, or a
   * track page that is the release), else the path of the track page.
   */
  const bcPageIn = (releaseId) => {
    const h = bandcampPage();
    return h.trackUrl && h.trackUrl.toLowerCase() === String(releaseId || '').toLowerCase() ? '' : h.page;
  };

  const bcCredits = () => document.querySelector('.tralbumData.tralbum-credits') || document.querySelector('.tralbum-credits');
  const bcAbout = () => document.querySelector('.tralbumData.tralbum-about') || document.querySelector('.tralbum-about');
  /** Lower case, one unit at a time (so the text and its places on the page stay aligned). */
  const bcLow = (t) => {
    let out = '';
    for (let i = 0; i < t.length; i++) out += t[i].toLowerCase();
    return out;
  };
  const bcNeedle = (t) => bcLow(String(t || '').replace(/\s+/g, ' ').trim());
  // Not part of the text: our marks, the "..." and the "more" link of a shortened text
  const BC_SKIP = '.dci-bc-markwrap, .dci-dg-mark, .bcTruncateEllipsis, .peekaboo-ellipsis, .peekaboo-link, script, style';

  /**
   * The text of an element as it reads: lines (at <br>) of single-spaced words in lower case, and for each character
   * its text node and offset (to put a mark there or to mark a stretch).
   */
  function bcStream(root, { nl = false } = {}) {
    const st = { s: '', at: [] };
    const add = (ch, node, off) => {
      st.s += ch;
      st.at.push([node, off]);
    };
    const walk = (el) => {
      for (const n of el.childNodes) {
        if (n.nodeType === 3) {
          const t = n.nodeValue;
          for (let i = 0; i < t.length; i++) {
            // [1.11.0] YouTube's description: its lines end in "\n" of the text (no <br>)
            if (nl && t[i] === '\n') {
              if (st.s.endsWith(' ')) {
                st.s = st.s.slice(0, -1);
                st.at.pop();
              }
              if (st.s && !st.s.endsWith('\n')) add('\n', n, i);
            } else if (/\s/.test(t[i])) {
              if (st.s && !/[ \n]$/.test(st.s)) add(' ', n, i);
            } else {
              for (const c of t[i].toLowerCase()) add(c, n, i);
            }
          }
        } else if (n.nodeType === 1) {
          if (n.matches(BC_SKIP)) continue;
          // the "more" link right after the hidden rest of a shortened text
          if (n.previousElementSibling && n.previousElementSibling.classList.contains('bcTruncateMore')) continue;
          if (n.tagName === 'BR') {
            if (st.s.endsWith(' ')) {
              st.s = st.s.slice(0, -1);
              st.at.pop();
            }
            if (st.s && !st.s.endsWith('\n')) add('\n', n, -1);
          } else {
            walk(n);
          }
        }
      }
    };
    walk(root);
    return st;
  }

  /** Where a line of the dashboard starts in the text (the n-th line of the same text), -1 if not there. */
  function bcFindLine(st, line, n = 0) {
    const needle = bcNeedle(line);
    if (!needle) return -1;
    const whole = [];
    let loose = -1;
    for (let i = st.s.indexOf(needle); i >= 0; i = st.s.indexOf(needle, i + 1)) {
      const end = i + needle.length;
      if ((i === 0 || st.s[i - 1] === '\n') && (end === st.s.length || st.s[end] === '\n')) whole.push(i);
      else if (loose < 0) loose = i;
    }
    if (whole.length) return whole[Math.min(n || 0, whole.length - 1)];
    return loose;
  }

  /** The stretch of a part of a line: from its start (the first part: the line's) to its end, else the whole line. */
  function bcPartRange(st, at, ref) {
    const lineEnd = at + bcNeedle(ref.line).length;
    const part = bcNeedle(ref.part);
    const i = part ? st.s.indexOf(part, ref.pi ? at + 1 : at) : -1;
    if (i < 0 || i >= lineEnd) return [at, lineEnd];
    return [ref.pi ? i : at, Math.min(lineEnd, i + part.length)];
  }

  /** The sentence around a place of the text (up to ". ", "! ", "? " or the end of the line). */
  function bcSentence(st, pos) {
    const s = st.s;
    let a = pos;
    while (a > 0 && s[a - 1] !== '\n' && !(s[a - 1] === ' ' && /[.!?]/.test(s[a - 2] || ''))) a--;
    let b = pos;
    while (b < s.length && s[b] !== '\n' && !(/[.!?]/.test(s[b]) && (b + 1 === s.length || /[ \n]/.test(s[b + 1])))) b++;
    if (b < s.length && /[.!?]/.test(s[b])) b++;
    return [a, b];
  }

  /** Puts an element (or a fragment) before the character at a place of the text, not inside a marked stretch. */
  function bcInsert(st, pos, el) {
    const [node, off] = st.at[pos] || [];
    if (!node || off < 0) return false;
    let before = off ? node.splitText(off) : node;
    while (before.parentNode.matches && before.parentNode.matches(`.${BC_HL}, .${BC_OFF}`) && before.parentNode.firstChild === before) before = before.parentNode;
    before.parentNode.insertBefore(el, before);
    return true;
  }

  /** Marks a stretch of the text (each text node of it in a span of its own); returns the spans. */
  function bcWrap(st, from, to, cls) {
    const byNode = new Map();
    for (let i = from; i < to; i++) {
      const [node, off] = st.at[i] || [];
      if (!node || off < 0) continue;
      const r = byNode.get(node);
      byNode.set(node, r ? [Math.min(r[0], off), Math.max(r[1], off)] : [off, off]);
    }
    const spans = [];
    for (const [node, [a, b]] of [...byNode].reverse()) {
      const mid = a ? node.splitText(a) : node;
      if (b + 1 - a < mid.length) mid.splitText(b + 1 - a);
      const span = document.createElement('span');
      span.className = cls;
      mid.parentNode.insertBefore(span, mid);
      span.appendChild(mid);
      spans.unshift(span);
    }
    return spans;
  }

  function bcUnwrap(cls) {
    document.querySelectorAll(`.${cls}`).forEach((x) => {
      const parent = x.parentNode;
      x.replaceWith(...x.childNodes);
      parent.normalize();
    });
  }

  // --- [1.9.0] Dates and track groups the dashboard uses, underlined in the texts (Credits Importer 3.28.3, item 63) ---
  const TXT_MARK = { date: 'dci-txt-date', tracks: 'dci-txt-tracks' };

  /** The texts of the page by the parts the dashboard names: the notes of a Discogs release, Bandcamp's credits and "about". */
  function textRoots(side) {
    if (side.id === 'bandcamp') return { credits: bcCredits(), about: bcAbout() };
    // [1.11.0] YouTube: the video's description (the dashboard's "notes")
    if (side.id === 'youtube') return { notes: ytDescription() };
    const notes = document.querySelector('#release-notes')
      || [...document.querySelectorAll('section')].find((x) => /^notes$/i.test(((x.querySelector('h2, h3') || {}).textContent || '').trim()));
    return { notes: notes || null };
  }

  /**
   * Underlines (dashed, in its colour) each date and track group of the map's texts at its place: in its line (found as
   * the Bandcamp marks find theirs) the ni-th time, else the n-th time its text is in its part (lower case, single
   * spaces), else the last time. Only on the release's own page (on Bandcamp not on
   * another track page); stretches that overlap one already underlined are left out.
   */
  function renderTextMarks(map, side) {
    if (!map || !map.enabled || !(map.texts || []).length) return;
    if (side.id === 'bandcamp' && bcPageIn(map.releaseId)) return;
    ensureStyle();
    for (const [part, root] of Object.entries(textRoots(side))) {
      const marks = map.texts.filter((t) => t.part === part && TXT_MARK[t.kind]);
      if (!root || !marks.length) continue;
      if (side.id === 'bandcamp') bcExpand();
      if (side.id === 'youtube') ytExpand();
      const st = bcStream(root, { nl: side.id === 'youtube' });
      const places = [];
      for (const t of marks) {
        const needle = bcNeedle(t.text);
        if (!needle) continue;
        let at = -1;
        // its line first (the ln-th of the same lines), there the ni-th time; else the n-th time in the whole text
        const lineAt = t.line ? bcFindLine(st, t.line, t.ln || 0) : -1;
        if (lineAt >= 0) {
          let i = st.s.indexOf(needle, lineAt);
          for (let k = 0; i >= 0 && k < (t.ni || 0); k++) i = st.s.indexOf(needle, i + needle.length);
          if (i >= 0 && i < lineAt + bcNeedle(t.line).length) at = i;
        }
        if (at < 0) for (let k = 0, i = st.s.indexOf(needle); i >= 0 && k <= (t.n || 0); k++, i = st.s.indexOf(needle, i + needle.length)) at = i;
        if (at >= 0) places.push({ t, from: at, to: at + needle.length });
      }
      places.sort((a, b) => b.from - a.from);
      let limit = Infinity;
      for (const x of places) {
        if (x.to > limit) continue;
        bcWrap(st, x.from, x.to, TXT_MARK[x.t.kind]).forEach((span) => { span.title = x.t.title || ''; });
        limit = x.from;
      }
    }
  }

  /** Opens the shortened credits and "about" text (Bandcamp's "more"), so marks and marked sentences can be seen. */
  function bcExpand() {
    for (const root of [bcCredits(), bcAbout()]) {
      if (!root) continue;
      root.querySelectorAll('.bcTruncateMore').forEach((more) => {
        if (more.style.display !== 'none') return;
        const link = more.nextElementSibling && more.nextElementSibling.querySelector('a');
        if (link) link.click();
        if (more.style.display !== 'none') return;
        // Bandcamp's own script did not open it: shown directly, the "..." and "more" hidden
        more.style.display = '';
        if (more.nextElementSibling) more.nextElementSibling.style.display = 'none';
        const dots = more.previousElementSibling;
        if (dots && dots.querySelector('.bcTruncateEllipsis')) dots.style.display = 'none';
      });
    }
  }

  const BC_HL = 'dci-bc-hl';
  // [1.8.1] the text of a part whose credits are all switched off
  const BC_OFF = 'dci-bc-offtext';

  // [1.14.0] (Credits Importer 3.91.0, Z-BCAM) the line of a date or a dedication the dashboard took: a mark of its own
  const BC_TEXT_SYMBOL = { date: '◷', ded: '♥' };

  function renderBandcampStatus(map) {
    ensureStyle();
    // [1.14.0] (Z-BCAM) also the "about" text: its credits get their marks there (before: only shown as a sentence)
    const roots = { credits: bcCredits(), about: bcAbout() };
    Object.values(roots).filter(Boolean).forEach((root) => {
      root.querySelectorAll('.dci-bc-markwrap, .dci-dg-mark').forEach((m) => m.remove());
      root.querySelectorAll(`.${BC_OFF}`).forEach((x) => x.replaceWith(...x.childNodes));
      root.normalize();
    });
    if (!map || !map.enabled) return;
    for (const [part, root] of Object.entries(roots)) if (root) renderBandcampPart(map, part, root);
  }

  function renderBandcampPart(map, part, root) {
    const page = bcPageIn(map.releaseId);
    const about = part === 'about';
    const todo = [];
    (map.items || []).forEach((item, order) => (item.refs || []).forEach((r, k) => {
      if (!!r.about !== about || (r.page || '') !== page) return;
      todo.push({ item, r, order: order * 1000 + k });
    }));
    // [1.14.0] (Z-BCAM) the lines of the dates and dedications it took – not Bandcamp's own release date ("released …"); only on the
    // release's own page
    const lines = page ? [] : (map.texts || []).filter((t) => t.part === part && BC_TEXT_SYMBOL[t.kind] && t.line && !/^released\b/i.test(String(t.line).trim()));
    if (!todo.length && !lines.length) return;
    bcExpand();
    const st = bcStream(root);
    const places = [];
    for (const t of todo) {
      const at = bcFindLine(st, t.r.line, t.r.n);
      if (at >= 0) places.push({ ...t, range: bcPartRange(st, at, t.r) });
    }
    // a line without a credit's mark: the mark of its date at its start – of a dedication before its sentence ((review) a paragraph is
    // one line of the "about" text); one mark a place, the first in the text
    const textAt = new Map();
    for (const t of lines) {
      const at = bcFindLine(st, t.line, t.ln || 0);
      if (at < 0) continue;
      const end = at + bcNeedle(t.line).length;
      let pos = at;
      let to = end;
      if (t.kind === 'ded') {
        const i = st.s.indexOf(bcNeedle(t.text), at);
        if (i >= at && i < end) [pos, to] = [i, Math.min(end, i + bcNeedle(t.text).length)];
      }
      if (textAt.has(pos) || places.some((p) => p.range[0] >= pos && p.range[0] < to)) continue;
      textAt.set(pos, t);
    }
    places.forEach((x) => { x.pos = x.range[0]; });
    // From the end, so that the places before stay where they are; marks at the same place in their order, together
    places.sort((a, b) => b.pos - a.pos || a.order - b.order);
    const atPos = new Map();
    for (const { item, r, pos, range } of places) {
      const status = item.unmapped ? 'unmapped' : (r.status || item.status);
      const mark = document.createElement('button');
      mark.type = 'button';
      // [1.8.3] the mark itself switches the credit (no ⊘ any more); switched off: greyed
      mark.className = `dci-dg-mark dci-dg-${status} dci-bc-mark${item.off ? ' dci-mark-off' : ''}`;
      mark.dataset.row = item.row;
      mark.textContent = MARK_SYMBOL[status] || '?';
      mark.title = markTitle(map, item, status, r.note || item.note || '', item.role);
      if (!atPos.has(pos)) atPos.set(pos, { frag: document.createDocumentFragment(), range, allOff: true });
      const at = atPos.get(pos);
      at.frag.appendChild(mark);
      if (!item.off) at.allOff = false;
    }
    // From the end: a part whose credits are all off is greyed, then its marks go before it
    const all = [...atPos.entries(), ...[...textAt.entries()].map(([pos, t]) => [pos, { text: t }])].sort((a, b) => b[0] - a[0]);
    all.forEach(([pos, { frag, range, allOff, text }]) => {
      if (text) {
        const m = document.createElement('span');
        m.className = `dci-dg-mark dci-bc-mark dci-bc-textmark dci-bc-${text.kind}`;
        m.textContent = BC_TEXT_SYMBOL[text.kind];
        m.title = text.title || '';
        m.setAttribute('role', 'img');
        m.setAttribute('aria-label', text.title || text.text || '');
        bcInsert(st, pos, m);
        return;
      }
      if (allOff && range[1] > range[0]) bcWrap(st, range[0], range[1], BC_OFF);
      bcInsert(st, pos, frag);
    });
  }

  /** Shows a credit (its lines, or its sentence in the "about" text) or a track of the album. */
  function bandcampLocate(cmd) {
    ensureStyle();
    bcUnwrap(BC_HL);
    document.querySelectorAll(`.${HIGHLIGHT}`).forEach((x) => x.classList.remove(HIGHLIGHT));
    const here = { ...bandcampPage(), page: bcPageIn(cmd.releaseId) };
    const refs = (cmd.refs || []).filter((r) => (r.page || '') === here.page);
    if (refs.length) bcExpand();
    const spans = [];
    for (const r of refs) {
      const root = r.about ? bcAbout() : bcCredits();
      if (!root) continue;
      const st = bcStream(root);
      const at = bcFindLine(st, r.line, r.n);
      if (at < 0) continue;
      const [a, b] = r.about ? bcSentence(st, bcPartRange(st, at, r)[0]) : bcPartRange(st, at, r);
      spans.push(...bcWrap(st, a, b, BC_HL));
    }
    if (spans.length) {
      spans[0].scrollIntoView({ block: 'center', behavior: 'smooth' });
      return 'credit';
    }
    const pos = String((cmd.positions || []).filter(Boolean)[0] || '');
    if (pos) {
      const row = !here.page && [...document.querySelectorAll('#track_table tr.track_row_view, tr.track_row_view')]
        .find((tr) => (String(tr.getAttribute('rel') || '').match(/tracknum=(\d+)/) || [])[1] === pos);
      // [1.8.4] a track page that is the release: its only track is its title
      const title = ((here.page && here.track === pos) || (!here.page && here.trackUrl)) && document.querySelector('#name-section .trackTitle, h2.trackTitle');
      if (row || title) {
        highlight(row || title);
        return 'track';
      }
    }
    return 'none';
  }

  const BANDCAMP_SIDE = {
    id: 'bandcamp',
    artwork: false,
    releaseId: () => { const h = bandcampPage(); return h.album || h.trackUrl; },
    releaseIds: () => { const h = bandcampPage(); return [h.album, h.trackUrl].filter(Boolean); },
    /** The album page, or the track page a credit is on; null for a command that is no Bandcamp album (or track). */
    pageFor(cmd) {
      const want = String(cmd.releaseId || '');
      // [1.8.4] a release that is a track page: that page, nothing else
      if (/^https:\/\/[a-z0-9-]+\.bandcamp\.com\/track\/[^/?#\s]+$/i.test(want)) return bandcampPage().trackUrl.toLowerCase() === want.toLowerCase() ? '' : want;
      const m = want.match(/^(https:\/\/[a-z0-9-]+\.bandcamp\.com)\/album\/[^/?#\s]+$/i);
      if (!m) return null;
      const here = bandcampPage();
      const onAlbum = here.album === want;
      if (cmd.loadOnly) return onAlbum ? '' : want;
      const pages = [...new Set((cmd.refs || []).map((r) => r.page || ''))];
      const pos = String((cmd.positions || []).filter(Boolean)[0] || '');
      if (onAlbum) {
        if (pages.length && pages.includes(here.page)) return '';
        if (!pages.length && (!pos || !here.page || here.track === pos)) return '';
      }
      // a credit only on track pages: the first of them; else the album page
      const page = pages.length && !pages.includes('') ? pages[0] : '';
      return page && /^\/track\/[^/?#\s]+$/.test(page) ? `${m[1]}${page}` : want;
    },
    async locate(cmd) {
      let result = 'none';
      // The page may still be getting ready after a navigation, so try a few times.
      for (let attempt = 0; attempt < 3; attempt++) {
        result = bandcampLocate(cmd);
        if (result !== 'none') return result;
        await new Promise((resolve) => setTimeout(resolve, 500));
      }
      return result;
    },
    renderStatus: (map) => renderBandcampStatus(map),
    trackAt(target) {
      const row = target.closest && target.closest('tr.track_row_view');
      return row ? (String(row.getAttribute('rel') || '').match(/tracknum=(\d+)/) || [])[1] || '' : '';
    },
  };

  // --- [1.11.0] YouTube: the page of a video (www.youtube.com/watch?v=…; Credits Importer 3.42.8, collected item Z-YTC) ------------
  // The video's description is the dashboard's text: a credit is found by its line (and the part of the line) as on Bandcamp – the
  // lines end in "\n" of the text. YouTube shows the description folded ("…more"): it is unfolded first. YouTube is a page that
  // changes without loading (another video): the tab says which video it shows with each beat, and the marks are drawn again when
  // YouTube draws the description anew.

  /** The id of the video shown ('' on any other page of YouTube). */
  const ytVideoId = () => {
    if (!/^\/watch\/?$/.test(location.pathname)) return '';
    const v = (location.search.match(/[?&]v=([^&#]*)/) || [])[1] || '';
    return /^[A-Za-z0-9_-]{11}$/.test(v) ? v : '';
  };
  /** The description as YouTube shows it unfolded (its text, with the "\n" of its lines), else the one folded; null without. */
  function ytDescription() {
    const sels = ['ytd-watch-metadata #description-inline-expander #expanded yt-attributed-string', '#description-inline-expander #expanded yt-attributed-string',
      'ytd-text-inline-expander #expanded yt-attributed-string', '#description-inline-expander yt-attributed-string', 'ytd-watch-metadata #description yt-attributed-string',
      '#description yt-formatted-string', '#description-inner'];
    for (const sel of sels) {
      const el = document.querySelector(sel);
      if (el && el.textContent.trim()) return el;
    }
    return null;
  }
  // (review) the user folded the description ("Show less"): drawing the marks again does not unfold it (a jump still does)
  let ytFolded = false;
  document.addEventListener('click', (e) => {
    if (isYoutube && e.target.closest && e.target.closest('#description-inline-expander #collapse, ytd-text-inline-expander #collapse')) ytFolded = true;
  }, true);
  /** Unfolds the description ("…more"), so that its marks and the lines marked can be seen. */
  function ytExpand() {
    const box = document.querySelector('ytd-watch-metadata #description-inline-expander, #description-inline-expander, ytd-text-inline-expander');
    if (!box) return;
    const expanded = box.querySelector('#expanded');
    if (expanded && !expanded.hidden && expanded.offsetParent !== null) return;
    const btn = box.querySelector('#expand, tp-yt-paper-button#expand, [aria-label="Show more"]');
    if (btn) btn.click();
  }

  // how many places the last drawing marked (none: nothing to draw again); (review) how often a drawing that placed none is tried
  // again (the description comes later than the page: after loading or another video)
  let ytPlaced = 0;
  let ytTries = 5;
  function renderYoutubeStatus(map) {
    ensureStyle();
    ytPlaced = 0;
    const old = document.querySelectorAll('.dci-yt-mark');
    old.forEach((m) => m.remove());
    document.querySelectorAll(`.${BC_OFF}`).forEach((x) => x.replaceWith(...x.childNodes));
    if (!map || !map.enabled) return;
    const todo = [];
    (map.items || []).forEach((item, order) => (item.refs || []).forEach((r, k) => { if (!r.about && !(r.page || '')) todo.push({ item, r, order: order * 1000 + k }); }));
    if (!todo.length) return;
    if (!ytFolded) ytExpand();
    const root = ytDescription();
    if (!root) return;
    root.normalize();
    const st = bcStream(root, { nl: true });
    const places = [];
    for (const t of todo) {
      const at = bcFindLine(st, t.r.line, t.r.n);
      if (at >= 0) places.push({ ...t, range: bcPartRange(st, at, t.r) });
    }
    places.forEach((x) => { x.pos = x.range[0]; });
    places.sort((a, b) => b.pos - a.pos || a.order - b.order);
    const atPos = new Map();
    for (const { item, r, pos, range } of places) {
      const status = item.unmapped ? 'unmapped' : (r.status || item.status);
      const mark = document.createElement('button');
      mark.type = 'button';
      mark.className = `dci-dg-mark dci-dg-${status} dci-bc-mark dci-yt-mark${item.off ? ' dci-mark-off' : ''}`;
      mark.dataset.row = item.row;
      mark.textContent = MARK_SYMBOL[status] || '?';
      mark.title = markTitle(map, item, status, r.note || item.note || '', item.role);
      if (!atPos.has(pos)) atPos.set(pos, { frag: document.createDocumentFragment(), range, allOff: true });
      const at = atPos.get(pos);
      at.frag.appendChild(mark);
      if (!item.off) at.allOff = false;
    }
    atPos.forEach(({ frag, range, allOff }, pos) => {
      if (allOff && range[1] > range[0]) bcWrap(st, range[0], range[1], BC_OFF);
      if (bcInsert(st, pos, frag)) ytPlaced++;
    });
  }

  /** Shows a credit: its lines (or the part of the line) in the description, unfolded. */
  function youtubeLocate(cmd) {
    ensureStyle();
    bcUnwrap(BC_HL);
    const refs = (cmd.refs || []).filter((r) => !(r.page || ''));
    if (!refs.length) return 'none';
    ytFolded = false;
    ytExpand();
    const root = ytDescription();
    if (!root) return 'none';
    const spans = [];
    for (const r of refs) {
      const st = bcStream(root, { nl: true });
      const at = bcFindLine(st, r.line, r.n);
      if (at < 0) continue;
      const [a, b] = bcPartRange(st, at, r);
      spans.push(...bcWrap(st, a, b, BC_HL));
    }
    if (!spans.length) return 'none';
    spans[0].scrollIntoView({ block: 'center', behavior: 'smooth' });
    return 'credit';
  }

  const YOUTUBE_SIDE = {
    id: 'youtube',
    artwork: false,
    releaseId: ytVideoId,
    /** The video of the command (its page), '' when it is this one, null for a command that is no video. */
    pageFor(cmd) {
      const want = String(cmd.releaseId || '');
      if (!/^[A-Za-z0-9_-]{11}$/.test(want)) return null;
      return want === ytVideoId() ? '' : `https://www.youtube.com/watch?v=${want}`;
    },
    async locate(cmd) {
      let result = 'none';
      // the description may still be coming (YouTube draws it later)
      for (let attempt = 0; attempt < 6; attempt++) {
        result = youtubeLocate(cmd);
        if (result !== 'none') return result;
        await new Promise((resolve) => setTimeout(resolve, 500));
      }
      return result;
    },
    renderStatus: (map) => renderYoutubeStatus(map),
    trackAt: () => '',
    /** YouTube drew the description anew (another video, or the same again): the marks are drawn again. */
    stale: (map) => {
      if (!map || !map.enabled || !ytDescription()) return false;
      if (ytPlaced) return !document.querySelector('.dci-yt-mark');
      // (review) none placed yet although the map has places: a few more tries, then not again (lines the text no longer has)
      if (ytTries > 0 && (map.items || []).some((it) => (it.refs || []).some((r) => !r.about && !(r.page || '')))) {
        ytTries--;
        return true;
      }
      return false;
    },
    /** Another video without loading a page (YouTube's "yt-navigate-finish"): no line marked of the video before, tries anew. */
    onNavigate: (fn) => document.addEventListener('yt-navigate-finish', () => {
      bcUnwrap(BC_HL);
      ytFolded = false;
      ytTries = 5;
      fn();
    }),
  };

  // Start only after all declarations above are initialized.
  /** The release page of MusicBrainz keeps the Discogs status marks of its release alive (if switched on). */
  /**
   * MusicBrainz release page: the status marks of this release (as the dashboard last sent them) are
   * checked against what MusicBrainz now has – e.g. after "Enter edit" – and shown on Discogs while
   * this page is open. ✓ = in MusicBrainz, ✗ = staged in the editor but not (yet) in MusicBrainz.
   */
  function initReleasePage() {
    const mbRelease = (location.pathname.match(/[0-9a-f-]{36}/) || [])[0] || '';
    if (!mbRelease) return;
    const pageId = `release-${mbRelease}`;
    // [1.10.0] the map and the beat of this release (see keepPerRelease)
    const stored = () => {
      const map = GM_getValue(`statusMap:${mbRelease}`);
      return map && map.enabled && map.keepOnRelease ? map : null;
    };
    // [1.9.1] once the page is left, no beat any more (see the edit page)
    let leaving = false;
    let used = document.visibilityState === 'visible' ? Date.now() : 0;
    const markUsed = () => { if (document.visibilityState === 'visible') used = Date.now(); };
    ['focus', 'pointerdown', 'keydown'].forEach((t) => window.addEventListener(t, markUsed, true));
    document.addEventListener('visibilitychange', markUsed);
    // (its own key: an editor of this release open too beats beside it)
    const beatKey = `statusBeat:${mbRelease}:${pageId}`;
    const beat = () => {
      const map = stored();
      if (!leaving && map) GM_setValue(beatKey, { pageId, release: mbRelease, ts: Date.now(), hidden: document.visibilityState === 'hidden', used, site: siteOf(map), releaseId: String(map.releaseId || '') });
    };
    /**
     * "target|entry|type" of relationships; "seen" holds every entity the lookups returned, "works" the works
     * linked to each recording (for works that were new in the editor and had no MBID yet).
     */
    const addRels = (found, target, rels) => {
      found.seen.add(target);
      (rels || []).forEach((r) => {
        const et = r['target-type'];
        const e = et && (r[et] || r[et.replace('_', '-')]);
        if (e && e.id) found.keys.add(`${target}|${e.id}|${r['type-id']}`);
      });
    };
    const relKeys = (ws) => {
      const found = { keys: new Set(), seen: new Set(), works: new Map() };
      addRels(found, ws.id, ws.relations);
      if (ws['release-group']) addRels(found, ws['release-group'].id, ws['release-group'].relations);
      (ws.media || []).forEach((m) => (m.tracks || []).forEach((t) => {
        const rec = t.recording;
        if (!rec) return;
        addRels(found, rec.id, rec.relations);
        (rec.relations || []).forEach((r) => {
          if (r['target-type'] !== 'work' || !r.work) return;
          addRels(found, r.work.id, r.work.relations);
          found.works.set(rec.id, [...(found.works.get(rec.id) || []), r.work.id]);
        });
      }));
      return found;
    };
    /**
     * Composer, lyricist, publisher … are relationships of works. A work whose link to the recording is still an
     * open edit is not part of the release, and its credits are looked up on the work itself (one request per
     * second, at most 40 works).
     */
    const WORKS_MAX = 40;
    const addWorks = async (found, gids) => {
      for (const [n, gid] of gids.slice(0, WORKS_MAX).entries()) {
        if (n) await new Promise((resolve) => setTimeout(resolve, 1100));
        try {
          const res = await fetch(`/ws/2/work/${gid}?inc=artist-rels+label-rels&fmt=json`, { headers: { Accept: 'application/json' } });
          if (res.ok) addRels(found, gid, (await res.json()).relations);
        } catch (e) { /* stays as the release lookup has it */ }
      }
    };
    const targetsOf = (map, item) => item.mb.t.map((i) => (map.targets || [])[i]).filter(Boolean);
    const recordingsOf = (map, item) => (item.mb.r || []).map((i) => (map.targets || [])[i]).filter(Boolean);
    const has = (found, g, item) => found.keys.has(`${g}|${item.mb.e}|${item.mb.lt}`);
    /** A credit on the work of a recording (a work that was new in the editor): found on any work linked to it. */
    const onWorkOf = (found, rec, item) => (found.works.get(rec) || []).some((w) => has(found, w, item));
    let running = false;
    let retries = 0;
    let retryTimer = null;
    const check = async () => {
      if (running) return;
      running = true;
      let ok = true;
      try {
        ok = await checkOnce();
      } finally {
        running = false;
      }
      beat();
      // [1.8.2] MusicBrainz did not answer (e.g. too many requests): the last result stays, and it is tried again
      clearTimeout(retryTimer);
      if (ok === false && retries < 8) {
        retries++;
        retryTimer = setTimeout(check, RECHECK_MS);
      } else if (ok !== false) {
        retries = 0;
      }
    };
    const checkOnce = async () => {
      const map = stored();
      if (!map) return;
      let ws = null;
      try {
        const inc = 'artist-rels+label-rels+place-rels+series-rels+recordings+recording-level-rels+work-rels+work-level-rels+release-groups+release-group-level-rels';
        const res = await fetch(`/ws/2/release/${mbRelease}?inc=${inc}&fmt=json`, { headers: { Accept: 'application/json' } });
        if (res.ok) ws = await res.json();
      } catch (e) { /* not read: see below */ }
      // [1.8.2] Not read: the marks stay as they are – as the dashboard sent them, or as the last check found them
      // (before, a failed check later on put the unchecked marks back: ● instead of ✓)
      if (!ws) return false;
      const found = relKeys(ws);
      if (found) {
        // Work credits not found yet: their works (flagged by the dashboard, or not part of the release at all)
        const works = new Set();
        (map.items || []).forEach((item) => {
          if (!item.mb || !item.mb.t) return;
          targetsOf(map, item).forEach((g) => {
            if (!has(found, g, item) && (item.mb.w || !found.seen.has(g))) works.add(g);
          });
          recordingsOf(map, item).forEach((rec) => {
            if (!onWorkOf(found, rec, item)) (found.works.get(rec) || []).forEach((w) => works.add(w));
          });
        });
        await addWorks(found, [...works]);
      }
      const keys = found && found.keys;
      const items = (map.items || []).map((item) => {
        if (!keys || !item.mb || !item.mb.t) return item;
        const targets = targetsOf(map, item);
        const recs = recordingsOf(map, item);
        const total = targets.length + recs.length;
        if (!total) return item;
        const hits = targets.filter((g) => has(found, g, item)).length + recs.filter((rec) => onWorkOf(found, rec, item)).length;
        // Each Discogs track line on its own (its targets only); [1.8.0] so each place of a Bandcamp credit on a track page
        const each = (list) => list && list.map((p) => {
          const pt = (p.t || []).map((i) => (map.targets || [])[i]).filter(Boolean);
          const pr = (p.r || []).map((i) => (map.targets || [])[i]).filter(Boolean);
          const n = pt.length + pr.length;
          if (!n) return p;
          const h = pt.filter((g) => has(found, g, item)).length + pr.filter((rec) => onWorkOf(found, rec, item)).length;
          if (h === n) return { ...p, status: 'mb', note: '' };
          if (p.status === 'staged' || p.status === 'mb') return { ...p, status: 'pending', note: `${h}/${n}` };
          return p;
        });
        const byPos = each(item.byPos);
        // A Bandcamp place without targets of its own (album credits) takes the status of the whole credit
        const whole = hits === total ? { status: 'mb', note: '' }
          : item.status === 'staged' || item.status === 'mb' ? { status: 'pending', note: `${hits}/${total}` } : null;
        const refs = item.refs && each(item.refs).map((p) => (whole && !(p.t || []).length && !(p.r || []).length ? { ...p, ...whole } : p));
        const more = { byPos, ...(refs ? { refs } : {}) };
        if (hits === total) return { ...item, status: 'mb', note: '', ...more };
        if (item.status === 'staged' || item.status === 'mb') return { ...item, status: 'pending', note: `${hits}/${total}`, ...more };
        return { ...item, ...more };
      });
      // The dashboard may have sent a newer map meanwhile: only this release's marks are replaced
      const now = stored();
      if (now && now.ts === map.ts) {
        const checkedMap = { ...map, items, pageId, checked: Date.now(), ts: Date.now() };
        // [1.8.3] kept for the release: "Keep marks" shows the checked state after the release page is closed; [1.10.0] it is
        // also the map shown while this page is open
        GM_setValue(`statusMap:${mbRelease}`, checkedMap);
        pingStatus(mbRelease);
      }
      return true;
    };
    beat();
    setInterval(beat, 2000);
    document.addEventListener('visibilitychange', beat);
    check();
    // Edits can take a moment to be applied: look again a little later
    setTimeout(check, 20000);
    setTimeout(check, 60000);
    // Closed: the marks on Discogs go at once (unless the edit page of this release is still open)
    window.addEventListener('pagehide', () => {
      leaving = true;
      GM_deleteValue(beatKey);
      pingStatus(mbRelease);
    });
  }

  // --- [1.22.0] Wikipedia: an album's article (Credits Importer 3.149.0, collected item Z-WIKICOMP) -------------------------------------
  // The importer reads only the infobox: each credit is marked in the row of the infobox that names it (a producer, a studio); the
  // pointer resting on a mark shows its row in the dashboard and lights the row up here – the page does not jump.

  /** "en:Diamonds & Rust" – the article shown ('' on any other page of Wikipedia). */
  const wpArticle = () => {
    const lang = (location.hostname.match(/^([a-z]{2,3}(?:-[a-z]+)?)\./i) || [])[1] || '';
    const m = location.pathname.match(/^\/wiki\/([^?#]+)/);
    if (!lang || !m) return '';
    let title = m[1];
    try {
      title = decodeURIComponent(title);
    } catch (e) { /* as written */ }
    return `${lang.toLowerCase()}:${title.replace(/_/g, ' ')}`;
  };
  const WP_HL = 'dci-wp-hl';
  /** The rows of the infobox (the table of the article's head; fr infobox_v2/v3, it sinottico). */
  const wpRows = () => uniqEls([...document.querySelectorAll('table.infobox tr, table.infobox_v2 tr, .infobox_v3 tr, table.sinottico tr, .infobox tr')]);
  const uniqEls = (list) => list.filter((x, i) => list.indexOf(x) === i);
  const wpEsc = (x) => x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  /**
   * The row of the infobox that names one of the names – a row with a label (th) and values (td), the name a whole word there ("Can"
   * is not in "Canada"; the heading "Studio album by …" is no row of values); null if none.
   */
  function wpRowFor(names) {
    const res = (names || []).map((x) => norm(x)).filter((x) => x.length > 2).map((k) => new RegExp(`(^|[^\\p{L}\\p{N}])${wpEsc(k)}($|[^\\p{L}\\p{N}])`, 'u'));
    if (!res.length) return null;
    for (const tr of wpRows()) {
      const th = tr.querySelector('th');
      const td = tr.querySelector('td');
      if (!th || !td || th.getAttribute('colspan')) continue;
      // (the items of a list apart: "Bob Producer" and "Wiki Prod" are not "Bob ProducerWiki Prod")
      const t = norm(td.innerText || [...td.childNodes].map((n) => n.textContent).join(' '));
      if (res.some((re) => re.test(t))) return tr;
    }
    return null;
  }
  // how many marks the last drawing placed (none: nothing to draw again)
  let wpPlaced = 0;
  function renderWikipediaStatus(map) {
    ensureStyle();
    wpPlaced = 0;
    document.querySelectorAll('.dci-wp-mark').forEach((m) => m.remove());
    if (!map || !map.enabled) return;
    for (const item of map.items || []) {
      const tr = wpRowFor(item.names);
      const td = tr && tr.querySelector('td');
      if (!td) continue;
      const status = item.unmapped ? 'unmapped' : item.status;
      const mark = document.createElement('button');
      mark.type = 'button';
      mark.className = `dci-dg-mark dci-dg-${status} dci-wp-mark${item.off ? ' dci-mark-off' : ''}`;
      mark.dataset.row = item.row;
      mark.textContent = MARK_SYMBOL[status] || '?';
      mark.title = markTitle(map, item, status, item.note || '', item.role);
      td.appendChild(mark);
      wpPlaced++;
    }
  }
  // the pointer on a mark: its row of the infobox lit up (no jump)
  if (isWikipedia) {
    document.addEventListener('mouseover', (e) => {
      // ((review) only on a mark: what a jump lit up stays while the pointer moves elsewhere
      const mark = e.target.closest && e.target.closest('.dci-wp-mark');
      const tr = mark && mark.closest('tr');
      if (!tr || tr.classList.contains(WP_HL)) return;
      document.querySelectorAll(`.${WP_HL}`).forEach((x) => x.classList.remove(WP_HL));
      tr.classList.add(WP_HL);
    });
  }
  const WIKIPEDIA_SIDE = {
    id: 'wikipedia',
    artwork: false,
    releaseId: wpArticle,
    /** The article of the command, '' when it is this one, null for a command that is no article. */
    pageFor(cmd) {
      const want = String(cmd.releaseId || '');
      const m = want.match(/^([a-z]{2,3}(?:-[a-z]+)?):(.+)$/);
      if (!m) return null;
      // ((review) written as the importer writes an article's address: "/", ":" and "," as they are
      return want === wpArticle() ? '' : `https://${m[1]}.wikipedia.org/wiki/${encodeURIComponent(m[2].replace(/ /g, '_')).replace(/%2F/g, '/').replace(/%3A/g, ':').replace(/%2C/g, ',')}`;
    },
    /** A credit: its row of the infobox lit up – scrolled to only when it is out of sight. */
    async locate(cmd) {
      ensureStyle();
      document.querySelectorAll(`.${WP_HL}`).forEach((x) => x.classList.remove(WP_HL));
      const tr = wpRowFor(cmd.names || []);
      if (!tr) return 'none';
      tr.classList.add(WP_HL);
      tr.scrollIntoView({ block: 'nearest' });
      return 'credit';
    },
    renderStatus: (map) => renderWikipediaStatus(map),
    trackAt: () => '',
    // ((review) only marks drawn that are gone (Wikipedia drew the page anew) – not again and again when none fits
    stale: (map) => !!(map && map.enabled && wpPlaced && !document.querySelector('.dci-wp-mark')),
  };

  if (isMusicBrainz && /\/edit-relationships/.test(location.pathname)) initMusicBrainzSide();
  else if (isMusicBrainz) initReleasePage();
  else if (isBandcamp) initSourceSide(BANDCAMP_SIDE);
  else if (isYoutube) initSourceSide(YOUTUBE_SIDE);
  else if (isWikipedia) initSourceSide(WIKIPEDIA_SIDE);
  else initSourceSide(DISCOGS_SIDE);
})();
