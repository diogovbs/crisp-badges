# Crisp Badges

Badges for the [AIOStreams](https://github.com/Viren070/AIOStreams) app that tell you which version to pick, instead of only listing what is in it.

![The six levels, from Best with five bars to Avoid with none, and Unknown](docs/levels.png)

Every version gets one level. The bars work like a phone's signal: five for the best picture, none for a version to avoid.

![Example results](docs/preview.png)

## Install

In the AIOStreams app, open the badge settings and link this address:

```
https://raw.githubusercontent.com/diogovbs/crisp-badges/main/badges.json
```

If another badge pack is linked, remove it first, or both will show.

### Compact

Only the level, warnings, picture, HDR, sound and audio languages. It suits phones:

```
https://raw.githubusercontent.com/diogovbs/crisp-badges/main/compact.json
```

### Your language first

Every language in a file gets its own badge. To see yours before the others, link this address instead, with your language code at the end:

```
https://raw.githubusercontent.com/diogovbs/crisp-badges/main/languages/fr.json
```

For the compact version, use `compact` instead of `languages`:

```
https://raw.githubusercontent.com/diogovbs/crisp-badges/main/compact/fr.json
```

Codes: `en` `pt` `pt-br` `latino` `es` `fr` `de` `it` `ja` `ko` `zh` `hi` `ta` `te` `ml` `kn` `bn` `pa` `mr` `gu` `ru` `uk` `pl` `nl` `sv` `no` `da` `fi` `is` `cs` `sk` `hu` `ro` `bg` `sr` `hr` `sl` `el` `tr` `ar` `he` `fa` `th` `vi` `id` `ms` `lt` `lv` `et`.

## Levels

The level only looks at the picture, never at the sound. The file size only counts if you add the [low bitrate rule](#low-bitrate-warning).

| Level | Picture |
|---|---|
| Best | 4K Remux |
| Excellent | 4K Blu-ray or WEB-DL with HDR, 1080p Remux |
| Great | Other 4K Blu-ray or WEB-DL, 1440p Blu-ray or WEB-DL, 1080p Blu-ray or WEB-DL with HDR |
| Good | Other 4K and 1440p, other 1080p Blu-ray or WEB-DL |
| Fair | Other 1080p, 720p |
| Avoid | Cinema recordings, upscaled video, DVDs, old XviD files, samples and extras, below 720p |
| Unknown | The name doesn't say enough to judge it |

Some names give no resolution. A full Blu-ray disc then counts as 1080p Blu-ray, a Blu-ray Remux as 1080p Remux, and an x264 or AVI rip as below 720p, because HD rips normally state their resolution. Anything else is Unknown. A DVD whose name states a higher resolution gets that resolution's level.

## Warnings

Solid orange means a poor or wrong file. An orange outline is something to know before you play it.

| Badge | Meaning |
|---|---|
| DV ONLY | A web release that lists Dolby Vision and no HDR10. Colours can look wrong on a screen without Dolby Vision. |
| AV1 | A newer video format. Many older TVs, streaming sticks and phones can't play it, or they stutter. |
| EXTRAS | A sample, a trailer or a bonus disc, not the film or episode itself. |
| DUBBED | The name says the audio is dubbed. Not shown when the name also mentions the original audio. |
| LOW BITRATE | A small file for its resolution, so the picture may look blocky or soft. Needs [one extra rule](#low-bitrate-warning). |
| P2P | A direct torrent, not played through a debrid service. Other people in the torrent can see your IP address unless you use a VPN. |
| HARDSUB | Subtitles are part of the picture and can't be turned off. |
| 3D | Shows two pictures side by side, or one above the other, on a normal screen. |
| UPSCALED | A smaller picture that was enlarged, often with AI. |
| CAM | Recorded in a cinema, or a leaked screener. |

### Low bitrate warning

Badges can't see the file size, but AIOStreams' own rules can. To get this warning:

1. In the AIOStreams configurator, open **Filters → Stream Expression → Ranked Stream Expressions**.
2. Add this rule with score `0`, so it doesn't change the order of your results:

```
/* Crisp Low Bitrate */ runtime > 0 ? merge(size(resolution(streams, '2160p'), 1, runtime * 60000000), size(encode(resolution(streams, '1080p'), 'HEVC', 'AV1'), 1, runtime * 18750000), size(negate(encode(resolution(streams, '1080p'), 'HEVC', 'AV1'), resolution(streams, '1080p')), 1, runtime * 26250000)) : []
```

3. Save, then fetch fresh versions in the app.

It marks 4K under 8 Mbps, 1080p HEVC or AV1 under 2.5 Mbps, and other 1080p under 3.5 Mbps. These files get Fair at most, even though a well-made small file can look better than that.

## Everything else

- **Picture, HDR and sound:** resolution with source, Dolby Vision and HDR type, audio format with channels. When AIOStreams misses Atmos, HDR10+ or the sound format, the file name decides.
- **SeaDex Best:** the release [SeaDex](https://releases.moe) recommends for that anime.
- **Season pack:** the name is for a whole season, not one episode.
- **Editions:** IMAX, Open Matte, Director's Cut, Final Cut, Extended, Unrated, Uncut, Theatrical, Ultimate, Special, Collector's, Anniversary, Criterion, Remastered and black-and-white versions (`B&W`).
- **Audio language:** 49 languages, one badge for each one in the file. No badge means AIOStreams found no language.
- **Services:** 18 debrid, Usenet and torrent services. `USENET` also shows next to a service such as TorBox when the file comes from Usenet.
- **Sources:** 56 indexers and addons.

Each kind has its own colour: gold for picture, blue for HDR, green for sound, pink for language, lilac for editions and season packs, and orange for warnings. Services are solid grey and sources have an outline.

## Good to know

- Most details come from the file name, so a badly named file can get the wrong badges. For some files, AIOStreams reads the video itself.
- `PT-BR` and `PT-PT` show when the name says so, or when it comes from a well-known Brazilian site. A plain `PT` can be either.
- `LATINO` only shows when the file says so. Otherwise it is `ES`.
- A file with many languages gets many badges, and a few files list more than ten.
- `MULTI` and `DUAL` mean the file says it has several languages, or two, without naming them all. `FR` `MULTI` is French and others.
- `P2P`, and `USENET` next to a service, need an AIOStreams app from 31 December 2026 or later. Older ones leave them out.
- HEVC and H.264 are left out to keep the line short.

## Change it

The drawings and packs are generated. Edit `tools/build.py`, or `tools/sources.json` for sources and services, then run:

```
pip install -r requirements.txt
python tools/build.py
node tools/check.mjs
```

The last command checks the rules, the pictures and the example results in `tools/examples.json`. GitHub runs it on every change, and once a week it also tries the packs with AIOStreams' own code. Use `--base` to point the images at your own copy.

To add a source or service, put its official logo in `logos/` as a square PNG of 80 pixels, then add a line to `tools/sources.json`.

Everything on `main` is live, so changes go to `dev` first and only reach `main` when the check passes. Pictures in `badges/` are never deleted once published, because people can have a saved copy of a pack that uses them.

## Licence

The code and the original drawings are under the [MIT licence](LICENSE). The lettering uses [Saira Semi Condensed](https://fonts.google.com/specimen/Saira+Semi+Condensed), under the [Open Font Licence](tools/OFL.txt).

The logos in `logos/`, which also appear inside `badges/source-*.svg` and `badges/service-*.svg`, belong to their owners and are not covered by that licence. They only identify where a version comes from. This project is not affiliated with any of them, nor with AIOStreams.
