# MB x Vibecode: Credits Importer

<img src="images/credits-importer-logo.svg" width="64" height="64" alt="Logo of the Credits Importer: a list of credits in MusicBrainz purple"> <img src="images/credits-importer-companion-logo.svg" width="64" height="64" alt="Logo of the companion: a list of credits with ticks in MusicBrainz orange">

A userscript for [MusicBrainz](https://musicbrainz.org). It reads the credits of a release – from Discogs, Bandcamp, YouTube, Wikipedia, a pasted text or a scanned booklet – and stages them as relationships in MusicBrainz's release relationship editor.

**It never submits anything.** It only stages; you review and click "Enter edit".

> Created with AI: the script and its documentation were written by Claude (Anthropic). Check what it stages before you submit.

## Install

1. Install [Violentmonkey](https://violentmonkey.github.io/) or [Tampermonkey](https://www.tampermonkey.net/).
2. Open the script and your script manager offers to install it:
   [mb-vibecode-credits-importer.user.js](https://raw.githubusercontent.com/proto-beep/MBvibecode/main/mb-vibecode-credits-importer.user.js)
3. Optional, the companion – it shows on the Discogs, Bandcamp or YouTube page what was taken over:
   [mb-vibecode-credits-importer-companion.user.js](https://raw.githubusercontent.com/proto-beep/MBvibecode/main/mb-vibecode-credits-importer-companion.user.js)

Updates come by themselves through the script manager.

## Use

1. Open a release on MusicBrainz → **Edit relationships**.
2. Click **Import credits …**. The linked source is read; without one, choose it in **Source ▾**.
3. Check the entries: link the people, labels and places to MusicBrainz, answer what is marked orange.
4. **Stage**, look at the result in the editor, then **Enter edit**.

The footer counts what is still open: **must** (orange) before staging, **may** (yellow) suggestions.

## What it does

- **Sources:** Discogs, Bandcamp (also its track pages and the texts of its editions), YouTube descriptions, Wikipedia's infobox, any pasted text, text from cover art (booklets, back covers). More sources can be added; contradictions are shown, the sources of the release's other editions offered.
- **Entries as a matrix:** each person, label or place with its roles and the events (date, tracks, level).
- **Works matrix:** works found, linked or created, with their writers and publishers; **✨ Answer all** for the open questions.
- **Dates and tracks:** dates from every text, by drag & drop onto roles and works.
- **Compared with MusicBrainz:** what is there already is skipped; dates are supplemented, conflicts shown.
- **Fill empty recordings:** tracks without relationships get the credits the other tracks share.
- **Mapping rules:** every rule can be switched; quick switches for the common ones; profiles.
- **The log:** what was read, what was left out on purpose and why, and how long each step of an import took.
- In English, German, Spanish and French; light or dark.

## What's new

| Version | |
|---|---|
| 3.347 | Sources on and off per entry and per row (Ctrl/⌘ + click on the logo) |
| 3.333 | Only link: “＋ Add a source” links names to MusicBrainz by evidence – a short list, one line of differences a name |
| 3.315 | Date matrix: a column once it has a date, “＋ Column” for the rest; new columns (remix, arrangement, video …) |
| 3.312 | Lines left out: each once with marks of its origin, what “＋ Add” takes marked – pieces to leave out; review links |
| 3.297 | Short questions with “Why?”, answers as buttons, “for all … of this import”; what is answered folds into one green line |
| 3.292 | The questions of an entry as one numbered list: must and may, the answers below each; quiet when on Skip on purpose |
| 3.264 | Discogs with your own access (token, or key and secret); without one only if you allow it, from its public pages (companion 1.27) |
| 3.260 | Own tooltips in the dashboard: a delay to choose, by keyboard and long press, “… more”; help texts only with “Help” |
| 3.257 | Texts in nine languages: Italian, Portuguese, Dutch, Swedish and Polish too – instruments, roles, places, tracks |
| 3.244 | Focus on the entries (F); “＋ Entry” and the pools in a column at the right of a wide window (⇥) |
| 3.242 | The pools in one line (⇕); “＋ Entry” a small window – its role asked next; roles as chips; short dates everywhere |
| 3.239 | Shorter pools: symbols and badges; Mastering and Remastering one column; date forms in a small window; ⓘ at once |
| 3.237 | A tidier toolbar: “For all rows” and “Show”; the date matrix’s help in one line |
| 3.235 | Two sources complete each other: Discogs’s performers per track, Bandcamp’s instruments in its titles – both ways |
| 3.234 | “⚡ Fast”: an import without the lookups in the background – the artists’ works on a click |
| 3.232 | More room for the entries: the head in one line, “＋ Entry” and the pools beside it, a slim head while scrolling |
| 3.231 | A click on “3 new relationships” goes to them one by one; the filter “Only new relationships”; the companion’s large image in MusicBrainz colours (companion 1.26) |
| 3.230 | The times of an import in the log: which steps took how long, per source |
| 3.227 | The companion in the dashboard’s language, Bandcamp’s artwork in high resolution (companion 1.25) |
| 3.226 | “✨ Answer all”: a tie decided by the recordings in MusicBrainz, each work to open with ↗ |
| 3.223 | The lines left out on purpose in one table, in the mapping file |
| 3.220 | “✨ Answer all” grouped by its reasons, covers of a tribute; ←/→ in the companion’s artwork |

All milestones and every version: [changelog](mb-vibecode-credits-importer-CHANGELOG.md).

## More

- [Full reference](mb-vibecode-credits-importer-v3.349.0-README.md) – every feature and setting in detail; long, written to be searched (and for AI assistants working on the code).
- [Companion](mb-vibecode-credits-importer-companion-v1.29.0-README.md)
- [Changelog](mb-vibecode-credits-importer-CHANGELOG.md) · [Code changes](mb-vibecode-credits-importer-CODE-CHANGES.md)
- Problems and ideas: [issues](https://github.com/proto-beep/MBvibecode/issues)

## License

Public domain, [CC0 1.0](LICENSE).
