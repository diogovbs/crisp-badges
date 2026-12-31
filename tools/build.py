"""Generate the badge drawings and badges.json.

Usage: python tools/build.py [--base URL]
"""

import argparse
import base64
import json
import math
import re
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "badges"
LOGOS = ROOT / "logos"
DONE = {}
LIMIT = 308  # The app shows badges 16 px high and at most 88 px wide.
BASE = "https://raw.githubusercontent.com/diogovbs/crisp-badges/main/"
FONT = TTFont(ROOT / "tools" / "SairaSemiCondensed-Bold.ttf")
GLYPHS, CMAP, CAP = FONT.getGlyphSet(), FONT.getBestCmap(), FONT["OS/2"].sCapHeight
WHITE, GOLD, BLUE, GREEN, LILAC, PINK, ORANGE = "#FFFFFF", "#FFD35C", "#93CBFF", "#7CEBC5", "#CDB5FF", "#FF9AD5", "#FF9B3D"
# Each family has its own box and outline, so related badges read as a group.
BOXES = {
    GOLD: ("#2B220B", "#7A6120"), BLUE: ("#0E2136", "#2F6190"), GREEN: ("#0C2A21", "#2A7359"),
    LILAC: ("#211938", "#5E4B99"), PINK: ("#33142A", "#8E3F70"),
}
LETTER, SMALL = 32, 29  # Letter height, and how far it may shrink before a long name gets narrower.

# Word, box colour and letter colour.
LEVELS = {
    6: ("BEST", "#F4C64E", "#2A1E00"),
    5: ("EXCELLENT", "#7A4DFF", "#FFFFFF"),
    4: ("GREAT", "#6CB4FF", "#04203D"),
    3: ("GOOD", "#4FD69C", "#04261A"),
    2: ("FAIR", "#FFFFFF", "#1A1D25"),
    1: ("AVOID", "#FF6A5C", "#330603"),
}
UNKNOWN = "#AEB6C6"
UNKNOWN_BACK = "#1A1D25"


def text(value, x, height, ink, squeeze=1):
    scale, advance, shapes = height / CAP, 0, []
    for char in value:
        glyph = GLYPHS[CMAP[ord(char)]]
        pen = SVGPathPen(GLYPHS, ntos=lambda v: f"{v:.0f}")
        glyph.draw(pen)
        if pen.getCommands():
            shapes.append(f'<path transform="translate({advance} 0)" d="{pen.getCommands()}"/>')
        advance += glyph.width + 18
    body = "".join(shapes)
    return (
        f'<g fill="{ink}" transform="translate({x:.2f} {32 + height / 2:.2f}) scale({scale * squeeze:.5f} {-scale:.5f})">{body}</g>',
        (advance - 18) * scale * squeeze,
    )


def save(name, width, body):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" height="56" viewBox="0 4 {width:.0f} 56">{body}</svg>\n'
    (OUT / f"{name}.svg").write_text(svg, encoding="utf-8", newline="\n")
    return f"badges/{name}.svg"


def fit(name, draw):
    """Shrink, then narrow the lettering until the badge fits the app's width limit."""
    if name in DONE:
        return DONE[name]
    height, squeeze = LETTER, 1.0
    while (drawn := draw(height, squeeze))[0] > LIMIT:
        if height > SMALL:
            height -= 0.5
        else:
            squeeze -= 0.01
    DONE[name] = save(name, *drawn)
    return DONE[name]


def signal(level, ink):
    """Signal bars like a phone's: five lit for Best, none for Avoid."""
    return "".join(
        f'<rect x="{16 + i * 11}" y="{40 - i * 7}" width="8" height="{12 + i * 7}" rx="1.5" fill="{ink}"'
        + ("/>" if i < level - 1 else ' opacity=".25"/>')
        for i in range(5)
    )


def verdict(level):
    word, fill, ink = LEVELS[level]

    def draw(height, squeeze):
        label, length = text(word, 82, 30, ink, squeeze)  # Every level gets the same size.
        width = length + 96
        return width, f'<rect y="4" width="{width:.0f}" height="56" rx="14" fill="{fill}"/>{signal(level, ink)}{label}'

    return fit(word.lower(), draw)


def unknown():
    """The same shape as a level, but outlined, with a question mark instead of a signal."""

    def draw(height, squeeze):
        mark, _ = text("?", 21, 34, UNKNOWN)
        label, length = text("UNKNOWN", 58, 30, UNKNOWN, squeeze)
        width = length + 77
        return width, f'<rect x="2" y="6" width="{width - 4:.0f}" height="52" rx="12" fill="{UNKNOWN_BACK}" stroke="{UNKNOWN}" stroke-width="4"/>{mark}{label}'

    return fit("unknown", draw)


def stroke(shapes, color, width):
    return f'<g fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round">{shapes}</g>'


RAYS = "".join(
    f'<path d="M{15 + 11 * math.cos(k * math.pi / 4):.1f} {15 + 11 * math.sin(k * math.pi / 4):.1f}'
    f'L{15 + 14 * math.cos(k * math.pi / 4):.1f} {15 + 14 * math.sin(k * math.pi / 4):.1f}"/>'
    for k in range(8)
)
# Mostly solid shapes: thin outlines blur at the app's size. b is the box colour, for cut-outs.
ICONS = {
    "disc": lambda c, b: (
        f'<circle cx="15" cy="15" r="14.5" fill="{c}"/><circle cx="15" cy="15" r="5" fill="{b}"/>'
        f'<path d="M15 15L4 6A14.5 14.5 0 0 1 10 1.4ZM15 15L26 24A14.5 14.5 0 0 1 20 28.6Z" fill="{b}" opacity=".55"/>'
    ),
    "globe": lambda c, b: stroke('<circle cx="15" cy="15" r="13"/><path d="M2 15H28M15 2C7 10 7 20 15 28C23 20 23 10 15 2"/>', c, 3.4),
    "tv": lambda c, b: stroke('<rect x="2" y="3" width="26" height="18" rx="3"/><path d="M15 21V27M8 27.5H22"/>', c, 3.8),
    "sun": lambda c, b: stroke(RAYS, c, 3.8) + f'<circle cx="15" cy="15" r="6.5" fill="{c}"/>',
    "wave": lambda c, b: stroke('<path d="M3 12V18M9 7V23M15 2V28M21 8V22M27 12V18"/>', c, 4),
    "speaker": lambda c, b: (
        f'<path d="M2 11H8L16 4V26L8 19H2Z" fill="{c}" stroke="{c}" stroke-width="2.5" stroke-linejoin="round"/>'
        + stroke('<path d="M21.5 10.5Q24.5 15 21.5 19.5M26 6Q31 15 26 24"/>', c, 3.4)
    ),
    "stack": lambda c, b: f'<rect x="1" y="13" width="28" height="16" rx="3" fill="{c}"/>' + stroke('<path d="M5 8H25M9 2.5H21"/>', c, 3.6),
    "clap": lambda c, b: (
        f'<rect x="1" y="13" width="28" height="16" rx="3" fill="{c}"/><g transform="rotate(-14 2 11)">'
        f'<rect x="1" y="3.5" width="28" height="7.5" rx="2" fill="{c}"/><path d="M8 3L12 11.5M17 3L21 11.5" stroke="{b}" stroke-width="3"/></g>'
    ),
}


def spec(name, icon, color, parts):
    fill, edge = BOXES[color]

    def draw(height, squeeze):
        x, body = 49, f'<g transform="translate(11 17)">{ICONS[icon](color, fill)}</g>'
        for index, (value, ink) in enumerate(parts):
            shape, length = text(value, x, height, ink, squeeze)
            body += shape
            x += length + (12 if index < len(parts) - 1 else 0)
        box = f'<rect x="1.5" y="5.5" width="{x + 9:.0f}" height="53" rx="13" fill="{fill}" stroke="{edge}" stroke-width="3"/>'
        return x + 12, box + body

    return fit(name, draw)


def warning(name, value):
    """Solid for a poor or wrong file, an outline for something to know before playing it."""
    ink, fill = ("#2A1200", ORANGE) if value in SERIOUS else (ORANGE, "#2C1604")

    def draw(height, squeeze):
        shape, length = text(value, 57, height, ink, squeeze)
        return length + 69, (
            f'<rect x="1.5" y="5.5" width="{length + 66:.0f}" height="53" rx="13" fill="{fill}" stroke="{ORANGE}" stroke-width="3"/>'
            f'<g transform="translate(-7 0)"><path d="M36 17L54 47H18Z" fill="{ink}" stroke="{ink}" stroke-width="4" stroke-linejoin="round"/>'
            f'<path d="M36 26V36M36 41V42.5" stroke="{fill}" stroke-width="4.5" stroke-linecap="round"/></g>{shape}'
        )

    return fit(name, draw)


def brand(entry):
    logo = LOGOS / f"{entry['logo']}.png" if "logo" in entry else None
    solid = entry["group"] == "service"

    def draw(height, squeeze):
        start = 63 if logo else 14
        shape, length = text(entry["name"], start, height, WHITE if solid else "#D5DAE4", squeeze)
        width = start + length + 11
        if solid:
            body = f'<rect y="4" width="{width:.0f}" height="56" rx="14" fill="#3D4660"/>{shape}'
        else:
            body = f'<rect x="1.5" y="5.5" width="{width - 3:.0f}" height="53" rx="13" fill="#14161C" stroke="#454C5C" stroke-width="3"/>{shape}'
        if logo:
            data = base64.b64encode(logo.read_bytes()).decode()
            body += (
                '<clipPath id="c"><rect y="4" width="56" height="56" rx="14"/></clipPath>'
                f'<image y="4" width="56" height="56" clip-path="url(#c)" href="data:image/png;base64,{data}"/>'
                '<rect x="1.25" y="5.25" width="53.5" height="53.5" rx="12.75" fill="none" stroke="#5A6375" stroke-width="2.5"/>'
            )
        return width, body

    return fit(f"{entry['group']}-{slug(entry['label'])}", draw)


def slug(value):
    return re.sub(r"[^a-z0-9]+", "-", value.lower().replace("+", "plus")).strip("-")


RESOLUTIONS = [("4K", "2160p"), ("1440", "1440p"), ("1080", "1080p"), ("720", "720p"), ("576", "576p"), ("480", "480p"), ("360", "360p")]
SOURCES = [
    ("REMUX", "disc", r"BluRay REMUX"),
    ("BLU-RAY", "disc", r"BluRay"),
    ("WEB", "globe", r"WEB-DL"),
    ("WEBRIP", "globe", r"WEBRip"),
    ("HDTV", "tv", r"HDTV"),
    ("DVD", "disc", r"DVD(?:Rip| REMUX)"),
    ("HDRIP", "tv", r"(?:HC )?HD-?Rip"),
]
HDR10_PLUS = r"\bHDR10[ ._-]?(?:\+|p(?:lus)?\b)"
HDR = [
    ("DV", "HDR10+", rf"^(?=.*\bDV\b)(?=.*{HDR10_PLUS})"),
    ("DV", "HDR10", r"^(?=.*\bDV\b)(?=.*\bHDR10(?!\+))"),
    ("DV", "HDR", r"^(?=.*\bDV\b)(?=.*\bHDR\b)"),
    ("DV", "", r"\bDV\b"),
    ("HDR10+", "", HDR10_PLUS),
    ("HDR10", "", r"\bHDR10\b(?!\+)"),
    ("HDR", "", r"\bHDR\b"),
    ("HLG", "", r"\bHLG\b"),
]
# Name, AIOStreams value, spelling in file names.
AUDIO = [
    ("ATMOS", "Atmos", r"atmos(?![a-z])"),
    ("DTS:X", "DTS:X", r"\bdts[ ._:-]?x\b"),
    ("TRUEHD", "TrueHD", r"true-?hd"),
    ("DTS-HD", r"DTS-HD(?: MA| HRA?)?", r"\bdts[ ._-]?(?:hd[ ._-]?(?:ma|hra?|master)|hd\b|ma(?:\b|\d))"),
    ("FLAC", "FLAC", r"\bflac"),
    ("PCM", "PCM", r"\bl?pcm\b"),
    ("DTS", "DTS(?:-ES)?", r"\bdts"),
    ("DD+", r"DD\+", r"\b(?:ddp|dd\+|e-?ac-?3)"),
    ("DD", "DD", r"\b(?:ac-?3|dd[ ._]?[1257][ ._]?[01]\b)"),
    ("AAC", "AAC", r"\baac"),
    ("OPUS", "OPUS", r"\bopus\b"),
]
TAG = r"(?:(?:Atmos|TrueHD|DTS(?::X|-ES|-HD(?: MA| HRA?)?)?|DD\+?|AAC|FLAC|PCM|OPUS|\d\.\d) )*?"
CHANNELS = ["7.1", "6.1", "5.1", "2.0", ""]
# Screen readers read the labels, so short forms are written out.
SHOWN = {"UK": "UKR"}  # UK reads as United Kingdom.
SERIOUS = {"CAM", "UPSCALED", "EXTRAS", "LOW BITRATE"}
SPOKEN = {"DV": "Dolby Vision", "DD+": "Dolby Digital Plus", "DD": "Dolby Digital", "B&W": "Black and white"}
EDITIONS = [
    ("IMAX", r"^IMAX(?: Edition)?$", "editions"),
    ("OPEN MATTE", r"\bopen[ ._-]?matte\b", "filename"),
    ("DIRECTOR'S CUT", r"^Director's Cut$", "editions"),
    ("FINAL CUT", r"\b(?:19|20)\d\d\b.{0,60}\bfinal[ ._-]?cut\b", "filename"),
    ("EXTENDED", r"^Extended(?: Edition)?$", "editions"),
    ("UNRATED", r"\bunrated\b", "filename"),
    ("UNCUT", r"\buncut\b(?![ ._-]*gems)", "filename"),
    ("THEATRICAL", r"^Theatrical$", "editions"),
    ("ULTIMATE", r"^Ultimate Edition$", "editions"),
    ("SPECIAL EDITION", r"\bspecial[ ._-]edition\b", "filename"),
    ("COLLECTOR'S", r"^Collector's Edition$", "editions"),
    ("ANNIVERSARY", r"^Anniversary Edition$", "editions"),
    ("CRITERION", r"\bcriterion\b", "filename"),
    ("REMASTERED", r"^Remastered$", "editions"),
]
COMPACT = {"verdict", "picture", "hdr", "audio", "language", "warning", "codec", "bitrate", "p2p"}
RELATED = {"PT": "PT-BR", "PT-BR": "PT", "ES": "LATINO", "LATINO": "ES"}
YEAR = r"(?:19|20)\d{2}\b"
DETAILS = rf"(?:{YEAR}|\bS\d{{2}}|\b\d{{3,4}}p\b).*"
AI = r"(?:^|[^a-z0-9])ai[ ._-]?(?:enhanc|upscal|uprez)|\b(?:2160p|1080p|4k)[ ._-](?:hdr[ ._-])?ai(?![a-z0-9])|(?:19|20)\d{2}\b.*\b(?:upscaled?|ups(?:uhd|hd|4k))\b"
CAMERA = rf"{YEAR}.*\b(?:screener|dvdscr|bdscr|hdcam|camrip|hdts|telesync)\b"
# Files that also hold the original audio are left out.
DUBBED = r"^(?!.*(?:\borig|\bdual\b|\bmulti|\bjapanese\b|(?:[^b]|[^e]b)[ ._]DL[ ._])).*\b(?:dub|dubbed)\b"
# Most of these words are also titles, such as the series "Extras", so the position in the name matters.
EXTRAS = (
    r"[ ._-]sample(?:-\w+)?(?:\.\w{2,4})?$"
    rf"|{YEAR}.*[ ._-]trailer\b(?![ ._-]park)|[ ._-]trailer(?:\.\w{{2,4}})?$"
    rf"|(?:{YEAR}|\bS\d{{2}}(?:-S?\d{{2}})?|\bseason[ ._-]?\d{{1,2}})\)?[ ._-]+(?:extras|featurettes?|bonus)\b"
    r"|\bbonus[ ._-]dis[ck]\b"
)
LOW = r"^Crisp Low Bitrate$"
USENET = r"(?<![\s\S])(?:stremio-)?usenet(?! (?:easynews|nzbdav|altmount|stremthru_newz)(?!\S))(?!\S)"
# For names without a resolution. Releases in HD say so, and x265, 10-bit and FLAC files are often HD without saying it.
DISC = r"\bcomplete[ ._-](?:\w+[ ._-])?blu-?ray\b|\bBD[ ._-]?(?:untouched|25|50)\b"
LOW_RES = (
    r"^(?!.*(?:[xh][ ._]?265|hevc|av1|10[ ._-]?bit|flac)).*"
    r"(?:\b(?:bd|br|hd|web|web-?dl|hdtv|tv|sat|dvd)[ ._-]?rip\b|\b(?:web|hdtv|pdtv|dsr)[ ._-][xh][ ._]?264\b|\b(?:xvid|divx)\b|\.avi$)"
)
MONO = rf"{YEAR}.*(?:\bblack[ ._-]*(?:and|&|n)?[ ._-]*(?:white|chrome)\b|\bB&W\b)|{YEAR}\)?[ ._-]noir\b"
HARDSUB = rf"\b(?:hard[ ._-]?(?:coded[ ._-]?)?sub(?:s|bed)?|korsubs?)\b|{YEAR}.*[ ._-]HC[ ._-]"
# Single files, episodes and names such as "Galaxy S24" are not season packs.
SEASON = (
    rf"^(?!.*(?:{EXTRAS}))"
    r"(?!.*\.(?:mkv|mp4|m4v|avi|mov|wmv|ts|m2ts)$)(?!.*S\d{1,2}[ ._-]*E\d)(?!.*galaxy[ ._-]S\d)"
    r".*(?:[^a-z0-9]S\d{2}(?![a-z0-9])(?![ ._-]*(?:E(?:P[ ._-]?)?\d|Joy\b)| - \d{2,4}\b)"
    r"|\bseasons?[ ._-]?\d{1,2}\b(?![ ._-]*(?:E(?:P[ ._-]?)?\d|episode|extra)))"
)
# AIOStreams lists "Portuguese" next to "Portuguese (Brazil)", so the name decides which one it is.
BRAZIL = r"Portuguese \(Brazil\)|\bdublado\b|bludv|wolverdon|lapumia|comando[ ._-]?(?:torrents|4k|\.?to\b|la\b)"
PORTUGAL = r"\bpt[ ._-]?pt\b|european[ ._-]portuguese|portuguese[ ._-]\(?(?:portugal|european)"
LANGUAGES = [
    ("English", "EN"), ("Portuguese", "PT"), ("Portuguese (Brazil)", "PT-BR"),
    ("Latino", "LATINO"), ("Spanish", "ES"), ("French", "FR"), ("German", "DE"), ("Italian", "IT"), ("Japanese", "JA"),
    ("Korean", "KO"), ("Chinese", "ZH"), ("Hindi", "HI"), ("Tamil", "TA"), ("Telugu", "TE"), ("Malayalam", "ML"),
    ("Kannada", "KN"), ("Bengali", "BN"), ("Punjabi", "PA"), ("Marathi", "MR"), ("Gujarati", "GU"), ("Russian", "RU"),
    ("Ukrainian", "UK"), ("Polish", "PL"), ("Dutch", "NL"), ("Swedish", "SV"), ("Norwegian", "NO"), ("Danish", "DA"),
    ("Finnish", "FI"), ("Icelandic", "IS"), ("Czech", "CS"), ("Slovak", "SK"), ("Hungarian", "HU"), ("Romanian", "RO"), ("Bulgarian", "BG"),
    ("Serbian", "SR"), ("Croatian", "HR"), ("Slovenian", "SL"), ("Greek", "EL"), ("Turkish", "TR"), ("Arabic", "AR"),
    ("Hebrew", "HE"), ("Persian", "FA"), ("Thai", "TH"), ("Vietnamese", "VI"), ("Indonesian", "ID"), ("Malay", "MS"),
    ("Lithuanian", "LT"), ("Latvian", "LV"), ("Estonian", "ET"),
]


def rules(preferred=()):
    video = ["resolution", "quality", "visualTags"]

    def rule(label, match, fields, group, image, color):
        return {"label": label, "match": match, "fields": fields, "group": group, "color": color, "image": image}

    images = {level: verdict(level) for level in LEVELS}
    avoid = [
        (r"^(?:CAM|TS|TC|SCR|HC HD-Rip)$", ["quality"]),
        (r"^Upscaled$", ["visualTags"]),
        (AI, ["filename"]),
        (EXTRAS, ["filename"]),
        (CAMERA, ["filename"]),
        (r"^(?:XviD|DivX)$", ["encode"]),
        (r"^(?:576|480|360|240|144)p$", ["resolution"]),
    ]
    for match, fields in avoid:
        yield rule("Quality: Avoid", match, fields, "verdict", images[1], LEVELS[1][1])
    dynamic = r"(?:HDR|HLG|\bDV\b)"
    yield rule("Quality: Fair", LOW, ["rseMatched"], "verdict", images[2], LEVELS[2][1])
    yield rule("Quality: Best", r"^2160p BluRay REMUX\b", video, "verdict", images[6], LEVELS[6][1])
    yield rule("Quality: Excellent", rf"^2160p (?:BluRay|WEB-DL)\b.*{dynamic}|^1080p BluRay REMUX\b", video, "verdict", images[5], LEVELS[5][1])
    yield rule("Quality: Great", rf"^(?:2160p|1440p) (?:BluRay|WEB-DL)\b|^1080p (?:BluRay|WEB-DL)\b.*{dynamic}", video, "verdict", images[4], LEVELS[4][1])
    yield rule("Quality: Good", r"^(?:2160p|1440p)\b|^1080p (?:BluRay|WEB-DL)\b", video, "verdict", images[3], LEVELS[3][1])
    yield rule("Quality: Fair", r"^(?:1080p|720p)\b", video, "verdict", images[2], LEVELS[2][1])
    yield rule("Quality: Avoid", r"^DVD(?:Rip| REMUX)$", ["quality"], "verdict", images[1], LEVELS[1][1])
    yield rule("Quality: Excellent", r"^BluRay REMUX$", ["quality"], "verdict", images[5], LEVELS[5][1])
    yield rule("Quality: Good", DISC, ["filename"], "verdict", images[3], LEVELS[3][1])
    yield rule("Quality: Avoid", LOW_RES, ["filename"], "verdict", images[1], LEVELS[1][1])
    yield rule("Quality: Unknown", r"\S", ["filename", "folderName"], "verdict", unknown(), UNKNOWN)

    warnings = [
        ("Extras or sample", "EXTRAS", EXTRAS, ["filename"]),
        ("Cinema recording", "CAM", r"^(?:CAM|TS|TC|SCR)$", ["quality"]),
        ("Cinema recording", "CAM", CAMERA, ["filename"]),
        ("Upscaled", "UPSCALED", r"^Upscaled$", ["visualTags"]),
        ("Upscaled", "UPSCALED", AI, ["filename"]),
        ("3D", "3D", r"^(?:3D|(?:[HF](?:ull|alf)?-?)?(?:SBS|OU|TAB))$", ["visualTags"]),
        ("Burned-in subtitles", "HARDSUB", HARDSUB, ["filename"]),
        ("Dubbed", "DUBBED", DUBBED, ["filename"]),
    ]
    for label, word, match, fields in warnings:
        yield rule(f"Warning: {label}", match, fields, "warning", warning("warn-" + slug(word), word), ORANGE)
    # Takes the place of the plain Dolby Vision badge.
    only = r"^(?:\d+p )?WEB(?:-DL|Rip) (?=.*\bDV\b)(?!.*(?:HDR(?!ip)|HLG|SDR))"
    yield rule("Warning: Dolby Vision only", only, video + ["filename"], "hdr", warning("warn-dv-only", "DV ONLY"), ORANGE)
    yield rule("Warning: AV1", r"^AV1$", ["encode"], "codec", warning("warn-av1", "AV1"), ORANGE)

    yield rule("Warning: Direct torrent", r"^p2p$", ["type"], "p2p", warning("warn-p2p", "P2P"), ORANGE)

    # Badges can't see the size. This needs the rule from the README in AIOStreams.
    yield rule("Warning: Low bitrate", LOW, ["rseMatched"], "bitrate", warning("warn-low-bitrate", "LOW BITRATE"), ORANGE)

    picture = ["resolution", "quality"]
    for name, value in RESOLUTIONS:
        for source, icon, pattern in SOURCES:
            image = spec(f"{slug(name)}-{slug(source)}", icon, GOLD, [(name, WHITE), (source, GOLD)])
            yield rule(f"{name} {source}", rf"^{value} {pattern}$", picture, "picture", image, GOLD)
        yield rule(name, rf"^{value}$", ["resolution"], "picture", spec(slug(name), "tv", GOLD, [(name, WHITE)]), GOLD)
    for source, icon, pattern in SOURCES:
        yield rule(source, rf"^{pattern}$", ["quality"], "picture", spec(slug(source), icon, GOLD, [(source, GOLD)]), GOLD)

    for name, extra, pattern in HDR:
        parts = [(name, BLUE)] + ([(extra, WHITE)] if extra else [])
        label = f"{name} {extra}".strip()
        yield rule(f"{SPOKEN.get(name, name)} {extra}".strip(), pattern, ["visualTags"] + (["filename"] if HDR10_PLUS in pattern else []), "hdr", spec(slug(label), "sun", BLUE, parts), BLUE)

    def sound(name, match):
        for channel in CHANNELS:
            parts = [(name, GREEN)] + ([(channel, WHITE)] if channel else [])
            label = f"{name} {channel}".strip()
            number = re.escape(channel)
            # The name only counts when AIOStreams lists no channels.
            count = rf"(?={TAG}{number}(?: |$)|(?!{TAG}\d\.\d(?: |$)).*\D{number}(?!\d))" if channel else ""
            image = spec("audio-" + slug(label), "wave", GREEN, parts)
            yield rule(f"{SPOKEN.get(name, name)} {channel}".strip(), rf"^{match}{count}", ["audioTags", "audioChannels", "filename"], "audio", image, GREEN)

    # AIOStreams can miss Atmos when it reads the file itself, so the name counts too, but not a title such as "Atmos".
    placed = rf"(?:{DETAILS}|(?:true-?hd|\bddp|\bdd\+|\be-?ac-?3).*)"
    few = TAG.replace("*?", "{0,6}?")  # Any number of tags would be slow on long names.
    yield from sound("ATMOS", rf"(?={TAG}Atmos(?: |$)|(?=.*{AUDIO[0][2]}){few}(?:TrueHD|DD\+) .*{placed}{AUDIO[0][2]})")
    for name, value, _ in AUDIO[1:]:
        yield from sound(name, rf"(?={TAG}{value}(?: |$))")
    for name, _, spelling in AUDIO:
        yield from sound(name, rf"(?=.*{DETAILS}{spelling})")
    for channel in CHANNELS[:-1]:
        image = spec("audio-" + slug(channel), "wave", GREEN, [(channel, WHITE)])
        yield rule(f"{channel} sound", rf"\b{re.escape(channel)}\b", ["audioChannels"], "audio", image, GREEN)

    first = [entry for code in preferred for entry in LANGUAGES if entry[1] == code]

    def language(label, code, match, group, fields=("languages",)):
        return rule(label, match, list(fields), "language " + group, spec("lang-" + slug(code), "speaker", PINK, [(SHOWN.get(code, code), WHITE)]), PINK)

    for name, code in first + [entry for entry in LANGUAGES if entry not in first]:
        if code == "PT":
            kinds = [("Portuguese (Portugal)", "PT-PT", PORTUGAL), ("Portuguese (Brazil)", "PT-BR", BRAZIL)]
            if tuple(preferred[:1]) != ("PT",):
                kinds.reverse()
            for kind, short, sign in kinds:
                match = rf"(?=.*\bPortuguese\b)(?=.*(?:{sign}))"
                match = rf"^(?:{match}|.*\bdublado\b)" if short == "PT-BR" else "^" + match
                yield language(kind, short, match, "PT", ("languages", "filename"))
        if code != "PT-BR":
            yield language(name, code, rf"^{name}$", code)
    # Left out when the list names two languages or more, where both kinds of Portuguese count as one.
    # The start is written without ^, because the app also tries patterns with ^ or $ on each value alone.
    named = r"(?<!\S)(?!(?:Multi|Dual|Audio|Dubbed|Original|Unknown|Portuguese|\(Brazil\))(?!\S))\S+(?!\S)"
    few = rf"(?<![\s\S])(?!.*{named}.* (?:{named}|Portuguese))(?!.*Portuguese.* {named})"
    yield language("Several languages", "MULTI", rf"{few}(?=.*\bMulti\b)", "several")
    yield language("Dual audio", "DUAL", rf"{few}(?=.*\bDual Audio\b)", "several")

    yield rule("Season pack", SEASON, ["filename"], "pack", spec("season-pack", "stack", LILAC, [("SEASON PACK", WHITE)]), LILAC)
    for word, match, field in [("B&W", MONO, "filename"), *EDITIONS]:
        yield rule(SPOKEN.get(word, word), match, [field], "edition", spec("cut-" + slug(word), "clap", LILAC, [(word, WHITE)]), LILAC)
    best = {"label": "SeaDex Best", "group": "source", "name": "SEADEX BEST", "logo": "seadex"}
    yield rule("SeaDex Best", r"^SeaDex Best$", ["seadex"], "seadex", brand(best), LILAC)

    entries = json.loads((ROOT / "tools" / "sources.json").read_text(encoding="utf-8"))
    # Services that also do torrents don't say which one it is. The start is written without ^, as above.
    usenet = next(entry for entry in entries if entry["label"] == "Usenet")
    yield rule("Usenet", USENET, ["type", "service"], "type", brand(usenet), "#C3C9D6")
    for entry in entries:
        yield rule(entry["label"], entry["match"], entry["fields"], entry["group"], brand(entry), "#C3C9D6")


def write(name, base, preferred=(), groups=None):
    badges = [dict(rule, image=base + rule["image"]) for rule in rules(preferred) if not groups or rule["group"].split()[0] in groups]
    lines = ",\n".join(json.dumps(badge, ensure_ascii=False) for badge in badges)
    (ROOT / name).write_text('{"badges": [\n' + lines + "\n]}\n", encoding="utf-8", newline="\n")
    return badges


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default=BASE)
    base = parser.parse_args().base
    OUT.mkdir(exist_ok=True)
    for folder in ("languages", "compact"):
        (ROOT / folder).mkdir(exist_ok=True)
    badges = write("badges.json", base)
    write("compact.json", base, groups=COMPACT)
    for _, code in LANGUAGES:
        order = [code] + ([RELATED[code]] if code in RELATED else [])
        write(f"languages/{slug(code)}.json", base, order)
        write(f"compact/{slug(code)}.json", base, order, COMPACT)
    print(len(badges), "badges")


if __name__ == "__main__":
    main()
