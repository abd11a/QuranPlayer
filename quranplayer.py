"""QuranPlayer v0.2.0 — standalone Quran Playbox.
Derived from RemindUs v0.7.0.19; original transport, sequence and catalog retained.
Radix Icons: Copyright (c) 2022 WorkOS, MIT; full notice embedded below.
"""
from __future__ import annotations

import argparse
import csv
import io
import logging
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from functools import lru_cache
from pathlib import Path, PurePosixPath

# ============================================================================
# CONSTANTS AND DEFAULTS
# ============================================================================
APP_NAME            = "QuranPlayer"
APP_VERSION         = "0.2.0"
CONFIG_FILENAME     = "reciters.config"
DEFAULT_VOLUME      = 80
LOG                 = logging.getLogger("quranplayer")
_IDENTIFIER         = re.compile(r'^[A-Za-z_][A-Za-z_0-9]*$')
_DECL               = re.compile(r'^([A-Za-z_][\w]*)\s*\((.*)\)\s*$')
_ASSIGN             = re.compile(r'^([A-Za-z_][\w]*)\s*=\s*(.*?)\s*$')
_TIME_TOKENS        = re.compile(r'\{([^{}]+)\}')
_SURAH_TOKENS       = {'n', 'nn', 'nnn'}

APP_QSS = """QTableWidget, QPlainTextEdit, QTextBrowser#aboutReadme { background: #1F222C;
    color: #F5F6FA; border: 1px solid #3F4452; gridline-color: #333B44;
    alternate-background-color: #242A32; selection-background-color: #0000C2;
    selection-color: #FFFFFF; }
QTableWidget { color: #01F002; selection-color: #01F002; }
QTableWidget::item { padding: 2px 5px; color: #01F002; }
QTableWidget::item:selected { color: #01F002; background: #0000C2; }
QHeaderView::section { background: #363946; color: #F4F5FA; padding: 2px 6px; font-weight: 600; border: 1px solid #252833; border-top-color: #565865; border-bottom-color: #151722; }
QPushButton:focus, QToolButton:focus { border-color: #81A9EA; }
QScrollBar:vertical { background: #262835; width: 12px; margin: 0; border: 1px solid #141722; }
QScrollBar::handle:vertical { background: #666879; min-height: 26px; margin: 1px;
    border-top: 1px solid #8A8B9B; border-left: 1px solid #848595;
    border-bottom: 1px solid #222431; border-right: 1px solid #222431; border-radius: 2px; }
QScrollBar::handle:vertical:hover { background: #77798A; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; border: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
QScrollBar:horizontal { background: #262835; height: 12px; margin: 0; border: 1px solid #141722; }
QScrollBar::handle:horizontal { background: #666879; min-width: 26px; margin: 1px;
    border-top: 1px solid #8A8B9B; border-left: 1px solid #848595;
    border-bottom: 1px solid #222431; border-right: 1px solid #222431; border-radius: 2px; }
QScrollBar::handle:horizontal:hover { background: #77798A; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; border: 0; }
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal { background: transparent; }
QToolButton#rowPreviewButton {
    background: transparent; border: 1px solid transparent; border-radius: 3px;
    padding: 2px; min-width: 0; min-height: 0;
}
QToolButton#rowPreviewButton:hover:enabled {
    background: #454757; border: 1px solid #777987;
}
QToolButton#rowPreviewButton:pressed:enabled {
    background: #303240; border: 1px solid #777987;
}
QToolButton#rowPreviewButton:disabled {
    background: transparent; border: 1px solid transparent;
}
QLineEdit { background: #1B1E28; color: #F5F6FA; border: 1px solid #606273; border-radius: 3px; padding: 5px 8px; selection-background-color: #0000C2; selection-color: #FFFFFF; }
QLineEdit:focus { border-color: #92A6D0; }
QWidget#root, QDialog, QMainWindow { background: #22232D; color: #F5F6FA; }
QLabel { color: #F5F6FA; }
QLabel#playboxHeading { color: #B8BDD0; font-weight: bold; letter-spacing: 1px; }
QLabel#playboxTitle { color: #FFFFFF; font-size: 18px; font-weight: bold; }
QLabel#playboxFilename { color: #01F002; }
QFrame#playboxCard { background: #1C1F28; border: 1px solid #555667; border-radius: 3px; }
QPushButton, QToolButton#playboxPlaylistToggle { background: #414250; color: #FFFFFF;
    border: 1px solid #555667; border-top: 1px solid #777988; border-radius: 3px; padding: 4px 9px; }
QPushButton:hover, QToolButton#playboxPlaylistToggle:hover { background: #353746; }
QPushButton:pressed, QToolButton#playboxPlaylistToggle:pressed { background: #1C1F28; border-top-color: #555667; }
QPushButton:disabled { color: #858A99; background: #30313B; }
QToolButton#playboxPlaylistToggle:checked, QPushButton#playboxMode:checked { background: #243D69; color: #80B0FF; }
QSlider::groove:horizontal { background: #555667; height: 5px; }
QSlider::handle:horizontal { background: #01F002; border: 1px solid #555667; width: 11px; margin: -5px 0; }
QStatusBar { background: #22232D; color: #C1C3D0; }
QStatusBar QLabel { color: #C1C3D0; }
QSplitter::handle { background: #414253; }
"""

RADIX_SVG = {'loop': '<svg xmlns="http://www.w3.org/2000/svg" width="15" height="15" viewBox="0 0 15 15"><path '
         'fill="white" d="M1.5 7a.5.5 0 0 1 .5.5A3.5 3.5 0 0 0 5.5 11h7.293l-1.147-1.146l-.064-.078a.5.5 0 0 '
         '1 .693-.694l.079.065l2 2a.5.5 0 0 1 0 .707l-2 2a.5.5 0 1 1-.708-.707L12.793 12H5.5A4.5 4.5 0 0 1 1 '
         '7.5a.5.5 0 0 1 .5-.5m1.225-5.918a.5.5 0 0 1 .693.694l-.065.078L2.207 3H9.5A4.5 4.5 0 0 1 14 '
         '7.5a.5.5 0 0 1-1 0A3.5 3.5 0 0 0 9.5 4H2.207l1.146 1.147l.065.078a.5.5 0 0 '
         '1-.693.693l-.079-.064l-2-2a.5.5 0 0 1 0-.707l2-2z"/></svg>\n',
 'loop_one': '<svg xmlns="http://www.w3.org/2000/svg" width="15" height="15" viewBox="0 0 15 15"><path '
             'fill="white" d="M1.5 7a.5.5 0 0 1 .5.5A3.5 3.5 0 0 0 5.5 11h7.293l-1.147-1.146l-.064-.078a.5.5 '
             '0 0 1 .693-.694l.079.065l2 2a.5.5 0 0 1 0 .707l-2 2a.5.5 0 1 1-.708-.707L12.793 12H5.5A4.5 4.5 '
             '0 0 1 1 7.5a.5.5 0 0 1 .5-.5m1.225-5.918a.5.5 0 0 1 .693.694l-.065.078L2.207 3H9.5A4.5 4.5 0 0 '
             '1 14 7.5a.5.5 0 0 1-1 0A3.5 3.5 0 0 0 9.5 4H2.207l1.146 1.147l.065.078a.5.5 0 0 '
             '1-.693.693l-.079-.064l-2-2a.5.5 0 0 1 0-.707l2-2z"/><path d="M6 6.5 L7.5 5.5 V9.5 M6 9.5 H9" '
             'fill="none" stroke="white" stroke-linecap="round" stroke-width="1"/></svg>\n',
 'open_in_new_window': '<svg xmlns="http://www.w3.org/2000/svg" width="15" height="15" viewBox="0 0 15 '
                       '15"><path fill="white" d="M8.5 6q.049 0 '
                       '.098.009q.076.017.142.054q.061.034.114.083q.05.052.082.113A.5.5 0 0 1 9 6.5v3a.5.5 0 '
                       '0 1-1 0V7.707l-5.146 5.147a.5.5 0 1 1-.708-.707L7.293 7H5.5a.5.5 0 0 1 0-1zM12 2a1 1 '
                       '0 0 1 1 1v9a1 1 0 0 1-1 1H8.5a.5.5 0 0 1 0-1H12V3H3v3.5a.5.5 0 0 1-1 0V3a1 1 0 0 1 '
                       '1-1z"/></svg>\n',
 'pause': '<svg xmlns="http://www.w3.org/2000/svg" width="15" height="15" viewBox="0 0 15 15"><path '
          'fill="white" d="M5.5 2.2a.55.55 0 0 1 .55.55v9.5a.55.55 0 1 1-1.1 0v-9.5a.55.55 0 0 1 .55-.55m4 '
          '0a.55.55 0 0 1 .55.55v9.5a.55.55 0 1 1-1.1 0v-9.5a.55.55 0 0 1 .55-.55"/></svg>\n',
 'play': '<svg xmlns="http://www.w3.org/2000/svg" width="15" height="15" viewBox="0 0 15 15"><path '
         'fill="white" d="M3.242 2.322a.5.5 0 0 1 .491-.015l9 4.75a.5.5 0 0 1 0 .885l-9 4.75A.5.5 0 0 1 3 '
         '12.25v-9.5a.5.5 0 0 1 .242-.428M4 11.42l7.428-3.92L4 3.579z"/></svg>\n',
 'reload': '<svg xmlns="http://www.w3.org/2000/svg" width="15" height="15" viewBox="0 0 15 15"><path '
           'fill="white" fill-rule="evenodd" d="M1.85 7.5c0-2.835 2.21-5.65 5.65-5.65c2.778 0 4.152 2.056 '
           '4.737 3.15H10.5a.5.5 0 0 0 0 1h3a.5.5 0 0 0 .5-.5v-3a.5.5 0 0 0-1 0v1.813C12.296 3.071 10.666.85 '
           '7.5.85C3.437.85.85 4.185.85 7.5s2.587 6.65 6.65 6.65c1.944 0 3.562-.77 4.714-1.942a6.8 6.8 0 0 0 '
           '1.428-2.167a.5.5 0 1 0-.925-.38a5.8 5.8 0 0 1-1.216 1.846c-.971.99-2.336 1.643-4.001 1.643c-3.44 '
           '0-5.65-2.815-5.65-5.65" clip-rule="evenodd"/></svg>\n',
 'stop': '<svg xmlns="http://www.w3.org/2000/svg" width="15" height="15" viewBox="0 0 15 15"><path '
         'fill="white" d="M12 2a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H3a1 1 0 0 1-1-1V3a1 1 0 0 1 1-1zM3 '
         '12h9V3H3z"/></svg>\n',
 'track_next': '<svg xmlns="http://www.w3.org/2000/svg" width="15" height="15" viewBox="0 0 15 15"><path '
               'fill="white" d="M12.5 2.2a.55.55 0 0 1 .55.55v9.5a.55.55 0 1 1-1.1 0V7.716a.5.5 0 0 '
               '1-.217.226l-9 4.75A.5.5 0 0 1 2 12.25v-9.5a.5.5 0 0 1 .733-.443l9 4.75a.5.5 0 0 1 '
               '.217.227V2.75a.55.55 0 0 1 .55-.55M3 11.42l7.428-3.92L3 3.579z"/></svg>\n',
 'track_previous': '<svg xmlns="http://www.w3.org/2000/svg" width="15" height="15" viewBox="0 0 15 15"><path '
                   'fill="white" d="M12.5 2.2a.55.55 0 0 1 .55.55v9.5a.55.55 0 1 1-1.1 0V7.716a.5.5 0 0 '
                   '1-.217.226l-9 4.75A.5.5 0 0 1 2 12.25v-9.5a.5.5 0 0 1 .733-.443l9 4.75a.5.5 0 0 1 '
                   '.217.227V2.75a.55.55 0 0 1 .55-.55M3 11.42l7.428-3.92L3 3.579z" transform="translate(15 '
                   '0) scale(-1 1)"/></svg>\n'}

RADIX_LICENSE = """Radix Icons — sun, moon, menu, reload and transport assets
Source: https://github.com/radix-ui/icons
Project: https://www.radix-ui.com/icons
Copyright (c) 2022 WorkOS
Licensed under the MIT License.
Transport SVG paths from Radix Icons (via Iconset and Plainicons).
Previous is a mirrored Next glyph; Repeat One adds a custom vector numeral.
Reload glyph from the Radix Icons collection in Iconify (radix-icons:reload).
Open In New Window glyph from Radix Icons (via https://iconset.io/icons/radix-icons/open-in-new-window).
PNG masks are rendered from the included SVGs.

MIT License

Copyright (c) 2022 WorkOS

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""

SURAH_CSV = """"number","name","english_meaning"
1,"Al-Faatiha","The Opening"
2,"Al-Baqara","The Cow"
3,"Aal-i-Imraan","The Family of 'Imraan"
4,"An-Nisaa","The Women"
5,"Al-Maaida","The Table Spread with Food"
6,"Al-An'aam","The Cattle"
7,"Al-A'raaf","The Heights (or the Wall with Elevations)"
8,"Al-Anfaal","The Spoils of War"
9,"At-Tawba","The Repentance"
10,"Yunus","(Prophet) Jonah"
11,"Hud","(Prophet) Hud"
12,"Yusuf","(Prophet) Joseph"
13,"Ar-Ra'd","The Thunder"
14,"Ibrahim","(Prophet) Abraham"
15,"Al-Hijr","The Rocky Tract"
16,"An-Nahl","The Bees"
17,"Al-Israa","The Journey by Night"
18,"Al-Kahf","The Cave"
19,"Maryam","Mary (Mother of Jesus)"
20,"Taa-Haa",
21,"Al-Anbiyaa","The Prophets"
22,"Al-Hajj","The Pilgrimage"
23,"Al-Muminoon","The Believers"
24,"An-Noor","The Light"
25,"Al-Furqaan","The Criterion"
26,"Ash-Shu'araa","The Poets"
27,"An-Naml","The Ants"
28,"Al-Qasas","The Narration"
29,"Al-Ankaboot","The Spider"
30,"Ar-Room","The Romans"
31,"Luqman","(Prophet) Luqmaan"
32,"As-Sajda","The Prostration"
33,"Al-Ahzaab","The Confederates"
34,"Saba","Sheba"
35,"Faatir","The Originator of Creation"
36,"Ya-Seen",
37,"As-Saaffaat","Those Ranged in Ranks"
38,"Saad",
39,"Az-Zumar","The Groups"
40,"Al-Ghaafir / Mu'min","The Forgiver / The Believer"
41,"Fussilat","They Are Explained in Detail"
42,"Ash-Shura","The Consultation"
43,"Az-Zukhruf","The Gold Adornments"
44,"Ad-Dukhaan","The Smoke"
45,"Al-Jaathiya","The Kneeling"
46,"Al-Ahqaf","The Curved Sand-Hills"
47,"Muhammad","(Prophet) Muhammad"
48,"Al-Fath","The Victory"
49,"Al-Hujuraat","The Dwellings"
50,"Qaaf",
51,"Adh-Dhaariyat","The Winds that Scatter"
52,"At-Tur","The Mount"
53,"An-Najm","The Star"
54,"Al-Qamar","The Moon"
55,"Ar-Rahmaan","The Most Gracious"
56,"Al-Waaqia","The Event"
57,"Al-Hadid","Iron"
58,"Al-Mujaadila","The Woman Who Disputes"
59,"Al-Hashr","The Gathering"
60,"Al-Mumtahana","The Woman That Examines"
61,"As-Saff","The Row or the Rank"
62,"Al-Jumu'a","Friday"
63,"Al-Munaafiqoon","The Hypocrites"
64,"At-Taghaabun","Mutual Loss and Gain"
65,"At-Talaaq","The Divorce"
66,"At-Tahrim","The Prohibition"
67,"Al-Mulk","The Dominion"
68,"Al-Qalam","The Pen"
69,"Al-Haaqqa","The Inevitable"
70,"Al-Ma'aarij","The Ways of Ascent"
71,"Nooh","(Prophet) Noah"
72,"Al-Jinn","The Jinn"
73,"Al-Muzzammil","The One Wrapped in Garments"
74,"Al-Muddaththir","The One Enveloped"
75,"Al-Qiyaama","The Resurrection"
76,"Al-Insaan","Man"
77,"Al-Mursalaat","Those Sent Forth"
78,"An-Naba","The News"
79,"An-Naazi'aat","Those Who Pull Out"
80,"Abasa","He Frowned"
81,"At-Takwir","Winding Round and Losing Its Light"
82,"Al-Infitaar","The Cleaving"
83,"Al-Mutaffifin","Those Who Deal in Fraud"
84,"Al-Inshiqaaq","The Splitting Asunder"
85,"Al-Burooj","The Big Stars"
86,"At-Taariq","The Night-Comer"
87,"Al-A'laa","The Most High"
88,"Al-Ghaashiya","The Overwhelming"
89,"Al-Fajr","The Break of Day or the Dawn"
90,"Al-Balad","The City"
91,"Ash-Shams","The Sun"
92,"Al-Lail","The Night"
93,"Ad-Dhuhaa","The Forenoon; After Sunrise"
94,"Ash-Sharh","The Opening Forth"
95,"At-Tin","The Fig"
96,"Al-Alaq","The Clot"
97,"Al-Qadr","The Night of Decree"
98,"Al-Bayyina","The Clear Evidence"
99,"Az-Zalzala","The Earthquake"
100,"Al-Aadiyaat","Those That Run"
101,"Al-Qaari'a","The Striking Hour"
102,"At-Takaathur","The Piling Up / The Emulous Desire"
103,"Al-Asr","The Time"
104,"Al-Humaza","The Slanderer"
105,"Al-Fil","The Elephant"
106,"Quraish",
107,"Al-Maa'un","The Small Kindnesses"
108,"Al-Kawthar","A River in Paradise"
109,"Al-Kaafiroon","The Disbelievers"
110,"An-Nasr","The Help"
111,"Al-Masad","The Palm Fiber"
112,"Al-Ikhlaas","The Sincerity"
113,"Al-Falaq","The Daybreak"
114,"An-Naas","Mankind"
"""


# ============================================================================
# STREAM SECURITY AND TRANSPORT — FROM REMINDUS
# ============================================================================

"""Explicit, deny-by-default policy for RemindUs play() HTTPS sources.

This module has no GUI or network side effects. Only hostnames explicitly present
in the configured allowlist (or matching an explicit *.suffix entry) qualify.
"""

import ipaddress
from urllib.parse import SplitResult, urlsplit


class StreamPolicyError(ValueError):
    """A remote source fails the configured streaming security policy."""


_DOMAIN = re.compile(r"^[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?$", re.I)


def is_remote(value: object) -> bool:
    """Detect URL-shaped media, including unsupported schemes for rejection."""
    return isinstance(value, str) and bool(re.match(r"^[a-z][a-z0-9+.-]*://", value, re.I))


def parse_allowlist(value: str) -> tuple[str, ...]:
    """Parse exact domains and explicit wildcard subdomains; empty denies all."""
    if not isinstance(value, str):
        raise StreamPolicyError("allowed_play_domains must be a string")
    domains: list[str] = []
    for entry in value.split(','):
        host = entry.strip().lower().rstrip('.')
        if not host:
            if entry.strip() or not value.strip():
                continue
            raise StreamPolicyError("Empty domain in allowed_play_domains")
        suffix = host[2:] if host.startswith('*.') else host
        if (not _DOMAIN.fullmatch(suffix) or '..' in suffix or '.' not in suffix
                or any(len(label) > 63 or not label or label.startswith('-') or label.endswith('-')
                       for label in suffix.split('.'))):
            raise StreamPolicyError(f"Invalid allowed_play_domains entry: {host!r}")
        try:
            ipaddress.ip_address(suffix)
        except ValueError:
            pass
        else:
            raise StreamPolicyError("IP addresses are not permitted in the public domain allowlist")
        if host not in domains:
            domains.append(host)
    return tuple(domains)


def check_https_url(url: str, domains: tuple[str, ...]) -> SplitResult:
    """Validate syntax and domain. Actual DNS/IP checks occur at connection time."""
    if not isinstance(url, str) or len(url) > 4096 or any(ord(c) < 32 or ord(c) == 127 for c in url):
        raise StreamPolicyError("Invalid stream URL")
    try:
        parsed = urlsplit(url)
        host = (parsed.hostname or '').lower().rstrip('.')
        port = parsed.port
    except ValueError as exc:
        raise StreamPolicyError("Invalid stream URL") from exc
    if parsed.scheme.lower() != 'https':
        raise StreamPolicyError("External streaming requires HTTPS")
    if parsed.username is not None or parsed.password is not None or '@' in parsed.netloc:
        raise StreamPolicyError("Credentials and userinfo in stream URLs are not permitted")
    if not host or not _DOMAIN.fullmatch(host) or '..' in host or '.' not in host:
        raise StreamPolicyError("Stream host must be a valid public DNS name")
    if port not in (None, 443):
        raise StreamPolicyError("External streaming is restricted to HTTPS port 443")
    if parsed.fragment:
        raise StreamPolicyError("Stream URLs may not contain fragments")
    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        raise StreamPolicyError("IP-literal stream hosts are not permitted")
    if not any(host == entry or (entry.startswith('*.') and host.endswith(entry[1:])
                                    and host != entry[2:]) for entry in domains):
        raise StreamPolicyError(f"Stream hostname {host!r} is not in allowed_play_domains")
    return parsed


def safe_source_label(url: str) -> str:
    """Hide credentials, URL query tokens, paths, and fragments from logs/errors."""
    try:
        parsed = urlsplit(url)
        return parsed.hostname or 'unrecognized host'
    except ValueError:
        return 'unrecognized host'


def sanitized_url(url: str) -> str:
    """Display URL without a possibly sensitive query string."""
    try:
        parts = urlsplit(url)
        return parts._replace(query='', fragment='').geturl()
    except ValueError:
        return '(invalid stream URL)'


"""Loopback-only, streamed HTTPS transport with enforcement at the network edge.

Qt Multimedia receives audio from an ephemeral localhost HTTP endpoint. Its
request can never redirect it to a remote host. This transport follows HTTPS
redirects itself, checks every hostname, resolves public IPs, and dials one
validated IP directly (no second DNS resolution or implicit proxy).

No remote response body is saved to disk or accumulated in memory; audio is
forwarded in bounded blocks. HTTP Range is forwarded for seek operations.
"""

import http.client
import queue
import secrets
import socket
import ssl
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urljoin


CONNECT_TIMEOUT = 10
READ_TIMEOUT = 15
MAX_REDIRECTS = 4
BLOCK_SIZE = 64 * 1024
COOLDOWN_SECONDS = 15 * 60


class _PinnedHTTPSConnection(http.client.HTTPSConnection):
    def __init__(self, hostname: str, ip: str) -> None:
        super().__init__(hostname, port=443, timeout=READ_TIMEOUT,
                         context=ssl.create_default_context())
        self._pinned_ip = ip

    def connect(self) -> None:
        raw = socket.create_connection((self._pinned_ip, 443), timeout=CONNECT_TIMEOUT)
        try:
            raw.settimeout(READ_TIMEOUT)
            self.sock = self._context.wrap_socket(raw, server_hostname=self.host)
        except BaseException:
            raw.close()
            raise


def _resolve_public_address(hostname: str) -> str:
    """Never dial private, link-local, multicast or otherwise non-global IPs."""
    addresses = socket.getaddrinfo(hostname, 443, type=socket.SOCK_STREAM)
    if not addresses:
        raise StreamPolicyError('No DNS addresses returned')
    candidates = []
    for _family, _type, _proto, _canon, sockaddr in addresses:
        address = ipaddress.ip_address(sockaddr[0])
        if not address.is_global or address.is_multicast or address.is_reserved:
            raise StreamPolicyError('DNS returned a non-public address; stream refused')
        candidates.append(str(address))
    return candidates[0]


def _open_remote(url: str, domains: tuple[str, ...], *, range_header: str | None = None):
    """Return (connection, response), handling only authorized HTTPS redirects."""
    target = url
    for hop in range(MAX_REDIRECTS + 1):
        parsed = check_https_url(target, domains)
        host = parsed.hostname
        ip = _resolve_public_address(host)
        connection = _PinnedHTTPSConnection(host, ip)
        path = parsed.path or '/'
        if parsed.query:
            path += '?' + parsed.query
        headers = {'Host': host, 'User-Agent': f'{APP_NAME}/{APP_VERSION}',
                   'Accept': 'audio/*,application/octet-stream',
                   'Accept-Encoding': 'identity', 'Connection': 'close'}
        if range_header:
            headers['Range'] = range_header
        try:
            connection.request('GET', path, headers=headers)
            response = connection.getresponse()
        except BaseException:
            connection.close()
            raise
        if response.status in (301, 302, 303, 307, 308):
            location = response.getheader('Location')
            connection.close()
            if not location or hop == MAX_REDIRECTS:
                raise StreamPolicyError('Stream redirect missing or exceeds the redirect limit')
            target = urljoin(target, location)
            # Validate before starting the next network connection.
            check_https_url(target, domains)
            continue
        return connection, response
    raise StreamPolicyError('Too many stream redirects')


class StreamGateway:
    """One limited local proxy, with one live per-track capability token."""

    def __init__(self, allowed_domains: tuple[str, ...]) -> None:
        self.domains = tuple(allowed_domains)
        self._lock = threading.Lock()
        self._token: str | None = None
        self._source: str | None = None
        self._cooldown: dict[str, float] = {}
        self._errors: queue.SimpleQueue[tuple[str, str]] = queue.SimpleQueue()
        gateway = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = 'HTTP/1.0'  # Close after each streamed response.

            def log_message(self, _format: str, *_args: object) -> None:
                pass  # Never log the untrusted remote URL or local access token.

            def do_HEAD(self) -> None:
                self._serve(send_body=False)

            def do_GET(self) -> None:
                self._serve(send_body=True)

            def _serve(self, *, send_body: bool) -> None:
                with gateway._lock:
                    allowed = gateway._token is not None and self.path == '/' + gateway._token
                    source = gateway._source if allowed else None
                    token = gateway._token if allowed else None
                if not source:
                    self.send_error(404)
                    return
                host = safe_source_label(source)
                with gateway._lock:
                    blocked = gateway._cooldown.get(host, 0) > time.monotonic()
                if blocked:
                    gateway._record_error(token, 'Streaming temporarily blocked by host cooldown')
                    self.send_error(503, 'Source temporarily rate-limited')
                    return
                range_header = self.headers.get('Range')
                if range_header and (len(range_header) > 128 or not range_header.startswith('bytes=')):
                    gateway._record_error(token, 'Invalid streaming range request')
                    self.send_error(416)
                    return
                connection = None
                try:
                    connection, response = _open_remote(source, gateway.domains, range_header=range_header)
                    if response.status == 429:
                        with gateway._lock:
                            gateway._cooldown[host] = time.monotonic() + COOLDOWN_SECONDS
                        LOG.warning('Streaming host rate-limited (HTTP 429): %s', host)
                    if response.status not in (200, 206):
                        gateway._record_error(token, f'Stream failed (HTTP {response.status}) at {host}')
                        LOG.warning('Streaming HTTP %s from %s', response.status, host)
                        self.send_error(502, 'Remote media unavailable')
                        return
                    self.send_response(response.status)
                    for name in ('Content-Type', 'Content-Length', 'Content-Range', 'Accept-Ranges'):
                        value = response.getheader(name)
                        if value and '\n' not in value and '\r' not in value:
                            self.send_header(name, value)
                    self.send_header('Cache-Control', 'no-store')
                    self.send_header('Connection', 'close')
                    self.end_headers()
                    if send_body:
                        expected = response.getheader('Content-Length')
                        expected_length = int(expected) if expected and expected.isdigit() else None
                        forwarded = 0
                        still_current = True
                        while True:
                            chunk = response.read(BLOCK_SIZE)
                            if not chunk:
                                break
                            with gateway._lock:
                                still_current = gateway._token is not None and self.path == '/' + gateway._token
                            if not still_current:
                                break
                            self.wfile.write(chunk)
                            forwarded += len(chunk)
                        if (expected_length is not None and forwarded < expected_length
                                and still_current):
                            gateway._record_error(token, 'Stream terminated before the declared content length')
                except (OSError, ssl.SSLError, StreamPolicyError, http.client.HTTPException) as exc:
                    # Avoid leaking query strings, credentials or application secrets.
                    # A playback Stop closes the local socket deliberately. Do not
                    # report cancellation as a network or decoder failure.
                    with gateway._lock:
                        still_current = gateway._token is not None and self.path == '/' + gateway._token
                    if still_current:
                        gateway._record_error(token, f'Stream connection failed at {host} ({type(exc).__name__})')
                        LOG.warning('Stream transport failure at %s: %s', host, type(exc).__name__)
                    if not self.wfile.closed:
                        try:
                            self.send_error(502, 'Remote stream could not be read')
                        except (OSError, ConnectionError):
                            pass
                finally:
                    if connection is not None:
                        connection.close()

        self._server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self._server.daemon_threads = True
        self._thread = threading.Thread(target=self._server.serve_forever, name='QuranPlayerHTTPS', daemon=True)
        self._thread.start()

    def _record_error(self, token: str | None, message: str) -> None:
        # Attribute the error to the request, never the next track’s token.
        if token:
            self._errors.put((token, message))

    def pop_error(self) -> str | None:
        """Return an error for the active track, ignoring stale seek/stop errors."""
        with self._lock:
            active = self._token
        while not self._errors.empty():
            token, message = self._errors.get_nowait()
            if active and token == active:
                return message
        return None

    def set_source(self, url: str) -> str:
        check_https_url(url, self.domains)
        with self._lock:
            self._token = secrets.token_urlsafe(32)
            self._source = url
            token = self._token
        return f'http://127.0.0.1:{self._server.server_port}/{token}'

    def revoke(self) -> None:
        with self._lock:
            self._token = None
            self._source = None

    def close(self) -> None:
        self.revoke()
        self._server.shutdown()
        self._server.server_close()
        self._thread.join(timeout=1)


# ============================================================================
# SURAH CATALOG AND CONFIGURATION
# ============================================================================

@dataclass(frozen=True)
class Surah:
    number: int
    name: str
    english_meaning: str


@lru_cache(maxsize=1)
def load_catalog() -> dict[int, Surah]:
    """Load and verify all 114 catalog records, without network access."""
    path = Path('embedded surah_names.csv')
    with io.StringIO(SURAH_CSV) as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ['number', 'name', 'english_meaning']:
            raise ValueError(f'{path.name}: expected number,name,english_meaning columns')
        catalog: dict[int, Surah] = {}
        for row in reader:
            number = int(row['number'])
            if number in catalog or not 1 <= number <= 114:
                raise ValueError(f'{path.name}: duplicate or invalid Surah number {number}')
            name = row['name'].strip()
            if not name:
                raise ValueError(f'{path.name}: missing name for Surah {number}')
            catalog[number] = Surah(number, name, row['english_meaning'].strip())
        if set(catalog) != set(range(1, 115)):
            raise ValueError(f'{path.name}: expected exactly Surah numbers 1–114')
    return catalog


def display_title(number: int, reciter_title: str) -> str:
    """Create a title from the curated catalog; blank meanings stay blank."""
    surah = load_catalog()[number]
    meaning = f' ({surah.english_meaning})' if surah.english_meaning else ''
    return f'Surah {surah.name}{meaning} — {reciter_title}'


def render_reciter_pattern(pattern: str, number: int) -> str:
    """Substitute Surah number using only {n}/{nn}/{nnn}, no Python format syntax."""
    if type(number) is not int or not 1 <= number <= 114:
        raise ValueError('surah must be an integer from 1 to 114')
    values = {'{nnn}': f'{number:03d}', '{nn}': f'{number:02d}', '{n}': str(number)}
    for placeholder, value in values.items():
        pattern = pattern.replace(placeholder, value)
    return pattern


def strip_comments(line: str) -> str:
    """Remove Pascal brace and // comments outside quoted strings."""
    result = []
    quote = None
    escaped = False
    in_brace = False
    pos = 0
    while pos < len(line):
        char = line[pos]
        if in_brace:
            if char == '}':
                in_brace = False
        elif quote:
            result.append(char)
            if escaped:
                escaped = False
            elif char == '\\':
                escaped = True
            elif char == quote:
                quote = None
        elif char in ('"', "'"):
            quote = char
            result.append(char)
        elif char == '{':
            in_brace = True
        elif line[pos:pos + 2] == '//':
            break
        else:
            result.append(char)
        pos += 1
    if in_brace:
        raise ValueError('Unclosed {comment}')
    if quote:
        raise ValueError('Unclosed quoted string')
    return ''.join(result).strip()


def split_args(body: str) -> list[str]:
    """Split named arguments without splitting quoted commas or parentheses."""
    parts, token = [], []
    quote = None
    escaped = False
    depth = 0
    for char in body:
        if quote:
            token.append(char)
            if escaped:
                escaped = False
            elif char == '\\':
                escaped = True
            elif char == quote:
                quote = None
        elif char in ('"', "'"):
            quote = char
            token.append(char)
        elif char == '(':
            depth += 1
            token.append(char)
        elif char == ')':
            depth -= 1
            if depth < 0:
                raise ValueError('Unexpected closing parenthesis')
            token.append(char)
        elif char == ',' and depth == 0:
            if not ''.join(token).strip():
                raise ValueError('Empty parameter between commas')
            parts.append(''.join(token).strip())
            token = []
        else:
            token.append(char)
    if quote or depth:
        raise ValueError('Unclosed string or parentheses')
    if not ''.join(token).strip() and body.strip():
        raise ValueError('Trailing comma or missing parameter')
    if ''.join(token).strip():
        parts.append(''.join(token).strip())
    return parts


def scalar(value: str):
    """Parse only RemindUs scalars; no Python escape sequences or expressions."""
    value = value.strip()
    if not value:
        raise ValueError('Missing value after =')
    if value[0] in ('"', "'"):
        quote = value[0]
        if len(value) < 2 or value[-1] != quote:
            raise ValueError('Unterminated quoted value')
        output = []
        index = 1
        while index < len(value) - 1:
            char = value[index]
            if char == '\\':
                index += 1
                if index >= len(value) - 1 or value[index] not in ('\\', '"', "'"):
                    raise ValueError('Unsupported escape: only escaped backslashes and quotation marks are permitted')
                output.append(value[index])
            elif char == quote:
                raise ValueError('Unescaped quote inside string')
            else:
                output.append(char)
            index += 1
        return ''.join(output)
    if value.casefold() in ('true', 'false'):
        return value.casefold() == 'true'
    if re.fullmatch(r'-?\d+', value):
        return int(value)
    if _IDENTIFIER.fullmatch(value):
        return value
    raise ValueError(f'Invalid value {value!r}; use quotation marks for text')


def _media_safe(value: str) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError('Media filename must be a nonempty string')
    if any(ord(character) < 32 or ord(character) == 127 for character in value):
        raise ValueError('Media filename must not contain control characters')
    if re.match(r'^[A-Za-z][A-Za-z0-9+.-]*:', value):
        raise ValueError('Local media cannot contain URL schemes or drive prefixes')
    path = PurePosixPath(value.replace('\\', '/'))
    if path.is_absolute() or '..' in path.parts or re.match(r'^[A-Za-z]:', value):
        raise ValueError('Local media must be relative to media/ and contain no .. segments')


def _validate_reciter_pattern(pattern: str, domains: tuple[str, ...]) -> None:
    """Validate only the three integer placeholders and authorize sample URLs."""
    if not isinstance(pattern, str) or not pattern:
        raise ValueError('reciter pattern must be a nonempty quoted string')
    found = set(_TIME_TOKENS.findall(pattern))
    if not found or not found <= _SURAH_TOKENS:
        raise ValueError('reciter pattern requires {n}, {nn}, or {nnn}; no other placeholders are supported')
    if '{' in _TIME_TOKENS.sub('', pattern) or '}' in _TIME_TOKENS.sub('', pattern):
        raise ValueError('Unknown or unclosed reciter placeholder; use {n}, {nn}, or {nnn}')
    if is_remote(pattern):
        # Authorize the template and generated destination without fetching it.
        for surah in (1, 114):
            check_https_url(render_reciter_pattern(pattern, surah), domains)
    else:
        _media_safe(pattern)
        for surah in (1, 114):
            _media_safe(render_reciter_pattern(pattern, surah))


@dataclass
class Configuration:
    source: Path
    reciters: dict[str, dict] = field(default_factory=dict)
    domains: tuple[str, ...] = ()
    diagnostics: list[str] = field(default_factory=list)

    @property
    def valid(self) -> bool:
        return not self.diagnostics


def load_config(path: Path) -> Configuration:
    """Read only the reciter/allowlist subset; unrelated lines are not executed."""
    config = Configuration(Path(path).resolve())
    try:
        lines = config.source.read_text(encoding='utf-8-sig').splitlines()
    except (OSError, UnicodeError) as error:
        config.diagnostics.append(f'Cannot read configuration: {error}')
        return config
    relevant = re.compile(r'^\s*(?:\{[^}]*\}\s*)*(?:reciter|allowed_play_domains)\b', re.I)
    allowlist_seen = False
    resource_lines = {}
    for number, raw in enumerate(lines, 1):
        if not relevant.match(raw):
            continue
        try:
            line = strip_comments(raw)
            declaration = _DECL.fullmatch(line)
            assignment = _ASSIGN.fullmatch(line)
            if assignment and assignment.group(1) == 'allowed_play_domains':
                if allowlist_seen:
                    raise ValueError('Duplicate allowed_play_domains setting')
                allowlist_seen = True
                text = assignment.group(2)
                if not text.startswith(('"', "'")):
                    raise ValueError('allowed_play_domains must be a quoted string')
                config.domains = parse_allowlist(scalar(text))
                continue
            if not declaration or declaration.group(1).lower() != 'reciter':
                raise ValueError('Expected reciter(...) or allowed_play_domains="..."')
            options = {}
            for token in split_args(declaration.group(2)):
                match = _ASSIGN.fullmatch(token)
                if not match:
                    raise ValueError('Expected named reciter parameter')
                key, text = match.groups()
                if key not in ('name', 'title', 'pattern') or key in options:
                    raise ValueError(f'Unknown or duplicate reciter parameter: {key}')
                if key in ('title', 'pattern') and not text.startswith(('"', "'")):
                    raise ValueError(f'{key} must be a quoted string')
                options[key] = scalar(text)
            if not {'name', 'pattern'} <= options.keys():
                raise ValueError('reciter requires name and pattern')
            name = options['name']
            if not isinstance(name, str) or not _IDENTIFIER.fullmatch(name):
                raise ValueError('Resource name must be an identifier')
            if name in config.reciters:
                raise ValueError(f'Duplicate reciter name {name!r}')
            config.reciters[name] = options
            resource_lines[name] = number
        except ValueError as error:
            config.diagnostics.append(f'Line {number}: {error}')
    for name, reciter in config.reciters.items():
        try:
            _validate_reciter_pattern(reciter['pattern'], config.domains)
        except ValueError as error:
            config.diagnostics.append(f'Line {resource_lines[name]}: {error}')
    return config


# ============================================================================
# PLAYBACK SEQUENCE — FROM REMINDUS
# ============================================================================

@dataclass(frozen=True, order=True)
class Occurrence:
    at: datetime
    rule_index: int
    title: str = field(compare=False)
    kind: str = field(compare=False)
    audio: Path | str = field(compare=False)  # str only for validated play() HTTPS streams
    override: bool = field(compare=False, default=False)
    play_count: int = field(compare=False, default=1)  # -1 == continuous
    snooze_seconds: int = field(compare=False, default=0)
    player: str = field(compare=False, default="dialog")
    on_busy: str = field(compare=False, default="queue")


def media_path(config: Configuration, value: str) -> Path | str:
    if is_remote(value):
        return value
    return config.source.parent / 'media' / value.replace('\\', '/')


def sample_for_reciter(config: Configuration, reciter_name: str,
                       surah_number: int) -> Occurrence:
    """Resolve a manual recording without adding a rule or scheduling an event."""
    if not config.valid:
        raise ValueError('Cannot play from invalid configuration')
    reciter = config.reciters[reciter_name]
    audio = media_path(config, render_reciter_pattern(reciter['pattern'], surah_number))
    return Occurrence(datetime.now(), -1,
                      display_title(surah_number, reciter.get('title', reciter_name)),
                      'play', audio, player='playbox')


def available_reciter_surahs(config: Configuration, reciter_name: str) -> tuple[int, ...]:
    """Return canonical local file availability, or the unprobed online catalog."""
    pattern = config.reciters[reciter_name]['pattern']
    if is_remote(pattern):
        return tuple(range(1, 115))
    return tuple(number for number in range(1, 115)
                 if media_path(config, render_reciter_pattern(pattern, number)).is_file())


class PlaybackMode(Enum):
    BY_RECITER = "By Reciter"
    BY_SURAH   = "By Surah"


class RepeatMode(Enum):
    OFF = "off"
    ONE = "one"
    ALL = "all"


@dataclass
class QuranSequence:
    """A manual listening session, separate from the scheduled FIFO."""

    tracks: tuple[Occurrence, ...]
    index: int
    repeat_mode: RepeatMode
    surah_numbers: tuple[int, ...]
    reciter_names: tuple[str, ...]

    def __post_init__(self) -> None:
        if not self.tracks or not 0 <= self.index < len(self.tracks):
            raise ValueError("Expected recordings and a valid selection")
        if (len(self.surah_numbers) != len(self.tracks)
                or len(self.reciter_names) != len(self.tracks)
                or not all(1 <= n <= 114 for n in self.surah_numbers)
                or len(set(zip(self.reciter_names, self.surah_numbers))) != len(self.tracks)):
            raise ValueError("Expected unique reciter/Surah pairs matching the tracks")

    @classmethod
    def for_selection(cls, config: Configuration, mode: PlaybackMode,
                      name: str, number: int, repeat_mode: RepeatMode,
                      *, current_track: Occurrence | None = None) -> QuranSequence | None:
        """Build an unfiltered sequence; optionally keep the exact active recording."""
        if not config.valid or name not in config.reciters or not 1 <= number <= 114:
            return None
        if mode is PlaybackMode.BY_RECITER:
            numbers = available_reciter_surahs(config, name)
            if current_track is not None:
                numbers = tuple(sorted(set(numbers) | {number}))
            pairs = tuple((name, n) for n in numbers)
        else:
            pairs = tuple((reciter, number) for reciter, definition in config.reciters.items()
                          if (is_remote(definition['pattern'])
                              or media_path(config, render_reciter_pattern(definition['pattern'], number)).is_file()
                              or (reciter == name and current_track is not None)))
        selected = (name, number)
        if selected not in pairs:
            return None
        tracks = tuple(current_track if pair == selected and current_track is not None
                       else sample_for_reciter(config, *pair) for pair in pairs)
        return cls(tracks, pairs.index(selected), repeat_mode,
                   tuple(n for _, n in pairs), tuple(r for r, _ in pairs))

    @property
    def current(self) -> Occurrence:
        return self.tracks[self.index]

    def target(self, step: int = 1, *, completed: bool = False) -> int | None:
        if completed and self.repeat_mode is RepeatMode.ONE:
            return self.index
        target = self.index + step
        if self.repeat_mode is RepeatMode.ALL:
            return target % len(self.tracks)
        return target if 0 <= target < len(self.tracks) else None


# ============================================================================
# QT MULTIMEDIA AND PLAYBOX CONTROLS
# ============================================================================

from PySide6.QtCore import Qt, Signal, QSize, QSettings, QByteArray, QObject, QUrl, QTimer, QEvent, QPoint
from PySide6.QtGui import QBrush, QColor, QIcon, QPainter, QPen, QKeySequence, QShortcut, QPixmap, QDesktopServices, QPalette
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QFrame, QHBoxLayout, QLabel, QMessageBox,
    QPushButton, QSlider, QToolButton, QVBoxLayout, QWidget,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView,
    QLineEdit, QSplitter, QStatusBar, QButtonGroup,
)

"""Independent Qt Multimedia channel for long-form RemindUs play() sessions."""

from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer

STREAM_STALL_SECONDS = 30


class LongFormAudio(QObject):
    finished = Signal()
    failed = Signal(str)
    position_changed = Signal(int)
    duration_changed = Signal(int)
    state_changed = Signal()
    stream_status_changed = Signal(str)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.output = QAudioOutput(self)
        self.output.setVolume(0.8)
        self.player = QMediaPlayer(self)
        self.player.setAudioOutput(self.output)
        self.player.positionChanged.connect(self.position_changed.emit)
        self.player.durationChanged.connect(self.duration_changed.emit)
        self.player.playbackStateChanged.connect(lambda _state: self.state_changed.emit())
        self.player.mediaStatusChanged.connect(self._media_status)
        self.player.errorOccurred.connect(self._media_error)
        self._active = False
        self._pause_requested = False
        self._remaining = 0
        self._infinite = False
        self._gateway: StreamGateway | None = None
        self._streaming = False
        self._last_stream_position = 0
        self._last_stream_progress = time.monotonic()
        # EndOfMedia is emitted from inside Qt Multimedia’s state transition.
        # Return to the event loop before a listener loads another recording.
        self._finish_timer = QTimer(self)
        self._finish_timer.setSingleShot(True)
        self._finish_timer.timeout.connect(self.finished.emit)
        self._stream_watchdog = QTimer(self)
        self._stream_watchdog.setInterval(250)
        self._stream_watchdog.timeout.connect(self._poll_stream_errors)

    @property
    def active(self) -> bool:
        return self._active

    @property
    def paused(self) -> bool:
        # Qt's playback-state signal can arrive after pause()/play() returns.
        # Reflect the user's requested state immediately in the Playbox controls.
        return self._active and self._pause_requested

    def start(self, path: Path | str, count: int = 1,
              *, allowed_domains: tuple[str, ...] = ()) -> bool:
        """Start local audio or a validated streaming URL; never download to disk."""
        if count == 0 or count < -1:
            raise ValueError("Playback count must be positive or -1")
        self.stop()
        self._streaming = is_remote(path)
        if self._streaming:
            try:
                check_https_url(path, allowed_domains)
                if self._gateway is None or self._gateway.domains != allowed_domains:
                    if self._gateway is not None:
                        self._gateway.close()
                    self._gateway = StreamGateway(allowed_domains)
                source = QUrl(self._gateway.set_source(path))
            except (StreamPolicyError, OSError) as exc:
                LOG.warning('Streaming source rejected at %s (%s)', safe_source_label(path), type(exc).__name__)
                return False
            LOG.info('Opening HTTPS audio stream from %s', safe_source_label(path))
            self.stream_status_changed.emit('Connecting to HTTPS stream...')
            self._last_stream_position = 0
            self._last_stream_progress = time.monotonic()
            self._stream_watchdog.start()
        elif isinstance(path, Path) and path.is_file():
            source = QUrl.fromLocalFile(str(path.resolve()))
            LOG.info('Long-form local playback started: %s', path)
        else:
            LOG.error('Scheduled audio file missing: %s', path)
            return False
        self._remaining = max(0, count - 1)
        self._infinite = count == -1
        self._pause_requested = False
        self._active = True
        self.player.setSource(source)
        # setSource can report an error synchronously; do not restart failed audio.
        if self._active:
            self.player.play()
        self.state_changed.emit()
        return True

    def _poll_stream_errors(self) -> None:
        if not self._active or not self._streaming or self._gateway is None:
            return
        error = self._gateway.pop_error()
        if not error:
            if self.paused:
                # An intentional Pause is not a network stall.
                self._last_stream_progress = time.monotonic()
            else:
                position = self.player.position()
                if position != self._last_stream_position:
                    self._last_stream_position = position
                    self._last_stream_progress = time.monotonic()
                elif time.monotonic() - self._last_stream_progress >= STREAM_STALL_SECONDS:
                    error = 'HTTPS stream stalled for 30 seconds'
        if error:
            self._active = False
            self._pause_requested = False
            self._stream_watchdog.stop()
            self.player.stop()
            self.failed.emit(error)
            self.state_changed.emit()

    def _media_status(self, status: QMediaPlayer.MediaStatus) -> None:
        if not self._active:
            return
        if self._streaming:
            if status == QMediaPlayer.MediaStatus.StalledMedia:
                self.stream_status_changed.emit('Buffering... (connection stalled)')
            elif status == QMediaPlayer.MediaStatus.BufferingMedia:
                self.stream_status_changed.emit('Buffering HTTPS stream...')
            elif status in (QMediaPlayer.MediaStatus.BufferedMedia, QMediaPlayer.MediaStatus.LoadedMedia):
                self.stream_status_changed.emit('Streaming')
        if status != QMediaPlayer.MediaStatus.EndOfMedia:
            return
        if self._infinite or self._remaining:
            if not self._infinite:
                self._remaining -= 1
            self.player.setPosition(0)
            self.player.play()
            return
        self._active = False
        self._pause_requested = False
        self._stream_watchdog.stop()
        LOG.info("Long-form track completed")
        self._finish_timer.start(0)
        self.state_changed.emit()

    def _media_error(self, error: QMediaPlayer.Error, detail: str) -> None:
        if not self._active or error == QMediaPlayer.Error.NoError:
            return
        self._active = False
        self._pause_requested = False
        self._stream_watchdog.stop()
        LOG.error("Long-form media decoder error: %s", type(error).__name__)
        self.failed.emit("HTTPS stream could not be played" if self._streaming
                         else (detail or "Audio backend could not play this recording"))
        self.state_changed.emit()

    def toggle_pause(self) -> bool:
        if not self._active:
            return False
        self._pause_requested = not self._pause_requested
        if self._pause_requested:
            self.player.pause()
        else:
            self.player.play()
        self.state_changed.emit()
        return self._pause_requested

    def seek(self, position_ms: int) -> None:
        if self._active and self.player.isSeekable():
            duration = self.player.duration()
            self.player.setPosition(max(0, min(int(position_ms), duration)))

    def set_volume(self, percent: int) -> None:
        self.output.setVolume(max(0.0, min(1.0, percent / 100.0)))

    def stop(self) -> None:
        self._active = False
        self._pause_requested = False
        self._remaining = 0
        self._infinite = False
        self._streaming = False
        self._finish_timer.stop()
        self._stream_watchdog.stop()
        if self._gateway is not None:
            self._gateway.revoke()
        self.player.stop()
        # Release the old decoder/source even when repeating the same URL/file.
        self.player.setSource(QUrl())
        self.state_changed.emit()

    def close(self) -> None:
        self.stop()
        if self._gateway is not None:
            self._gateway.close()
            self._gateway = None


def _clock(ms: int) -> str:
    seconds = max(0, ms // 1000)
    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02}"


class SegmentedSeekBar(QWidget):
    """A flat, recessed Winamp-style segmented track with click/drag seeking."""

    seek_requested = Signal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.duration_ms = 0
        self.position_ms = 0
        self.seekable = False
        self.dark = True
        self.setMinimumHeight(21)
        self.setFixedHeight(21)
        self.setToolTip("Click or drag to seek within the recording")
        self._dragging = False

    def set_progress(self, position: int, duration: int, seekable: bool) -> None:
        self.position_ms = max(0, position)
        self.duration_ms = max(0, duration)
        self.seekable = seekable
        self.setCursor(Qt.CursorShape.PointingHandCursor if seekable else Qt.CursorShape.ArrowCursor)
        self.update()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        # Thin, square, recessed 3D frame, not a gradient slider.
        dark = self.dark
        painter.fillRect(self.rect(), QColor("#171923" if dark else "#E6E9F0"))
        painter.setPen(QPen(QColor("#0D0F16" if dark else "#8792A2"), 1))
        painter.drawRect(self.rect().adjusted(0, 0, -1, -1))
        painter.setPen(QPen(QColor("#505466" if dark else "#FFFFFF"), 1))
        painter.drawLine(1, self.height()-2, self.width()-2, self.height()-2)

        left, top = 5, 6
        usable = max(0, self.width() - 10)
        block = 5
        stride = block + 2
        count = usable // stride
        filled = round(count * min(1, self.position_ms / self.duration_ms)) if self.duration_ms else 0
        for i in range(count):
            painter.fillRect(left + i * stride, top, block, 8,
                             QColor("#01F002" if dark else "#3479B9") if i < filled
                             else QColor("#383D4A" if dark else "#BAC6D2"))
        painter.end()

    def _seek_at(self, x: float) -> None:
        if self.seekable and self.duration_ms > 0:
            fraction = max(0.0, min(1.0, (x - 5) / max(1, self.width()-10)))
            self.seek_requested.emit(round(self.duration_ms * fraction))

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self.seekable:
            self._dragging = True
            self._seek_at(event.position().x())
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._dragging:
            self._seek_at(event.position().x())
            event.accept()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        self._dragging = False
        super().mouseReleaseEvent(event)


@lru_cache(maxsize=32)
def _transport_icon(name: str, color: str) -> QIcon:
    """Render the original embedded Radix SVG with the current icon color."""
    renderer = QSvgRenderer(QByteArray(RADIX_SVG[name].encode('utf-8')))
    pixmap = QPixmap(60, 60)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    renderer.render(painter)
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
    painter.fillRect(pixmap.rect(), QColor(color))
    painter.end()
    return QIcon(pixmap)


# ============================================================================
# WINDOWS TASKBAR INTEGRATION (optional; no additional dependencies)
# ============================================================================

if sys.platform == 'win32':
    import ctypes
    from ctypes import wintypes
    import struct
    import subprocess
    import uuid

    class _GUID(ctypes.Structure):
        _fields_ = [('data', ctypes.c_ubyte * 16)]

        @classmethod
        def from_string(cls, value):
            return cls.from_buffer_copy(uuid.UUID(value).bytes_le)

    class _PropertyKey(ctypes.Structure):
        _fields_ = [('fmtid', _GUID), ('pid', ctypes.c_uint32)]

    class _VariantValue(ctypes.Union):
        # The counted-array members of PROPVARIANT determine its native size.
        _fields_ = [('text', ctypes.c_void_p), ('storage', ctypes.c_void_p * 2)]

    class _PropVariant(ctypes.Structure):
        _fields_ = [('vt', ctypes.c_uint16), ('reserved', ctypes.c_uint16 * 3),
                    ('value', _VariantValue)]

    class _ThumbButton(ctypes.Structure):
        _fields_ = [('dwMask', ctypes.c_uint32), ('iId', ctypes.c_uint32),
                    ('iBitmap', ctypes.c_uint32), ('hIcon', wintypes.HICON),
                    ('szTip', ctypes.c_wchar * 260), ('dwFlags', ctypes.c_uint32)]

    def _com_call(interface, index, result_type, argument_types, *args):
        """Invoke a documented COM vtable entry using the Windows calling convention."""
        table = ctypes.cast(interface, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        method = ctypes.WINFUNCTYPE(result_type, ctypes.c_void_p, *argument_types)(table[index])
        return method(interface, *args)

    def _check_hresult(result, operation):
        if result < 0:
            raise OSError(f'{operation} failed (HRESULT 0x{result & 0xFFFFFFFF:08X})')

    class _WindowsTaskbar:
        """Shell integration only: the Playbox remains the owner of playback state."""

        APP_ID = 'QuranPlayer.Desktop'
        WM_COMMAND = 0x0111
        THBN_CLICKED = 0x1800
        BUTTON_IDS = (101, 102, 103, 104)
        TBPF_NOPROGRESS = 0
        TBPF_INDETERMINATE = 1
        TBPF_NORMAL = 2
        TBPF_PAUSED = 8

        def __init__(self, window):
            self.window = window
            self.hwnd = 0
            self.ready_hwnd = 0
            self.identity_hwnd = 0
            self.interface = ctypes.c_void_p()
            self.icons = {}
            self.button_state = None
            self.progress_state = None
            self.closed = False
            self.com_initialized = False
            self.user32 = ctypes.WinDLL('user32')
            self.ole32 = ctypes.WinDLL('ole32')
            self.shell32 = ctypes.WinDLL('shell32')
            self.user32.RegisterWindowMessageW.argtypes = [wintypes.LPCWSTR]
            self.user32.RegisterWindowMessageW.restype = wintypes.UINT
            self.created_message = self.user32.RegisterWindowMessageW('TaskbarButtonCreated')
            if not self.created_message:
                raise OSError('Could not register TaskbarButtonCreated')
            self.user32.CreateIconFromResourceEx.argtypes = [ctypes.c_void_p, wintypes.DWORD,
                wintypes.BOOL, wintypes.DWORD, ctypes.c_int, ctypes.c_int, wintypes.UINT]
            self.user32.CreateIconFromResourceEx.restype = wintypes.HICON
            self.user32.DestroyIcon.argtypes = [wintypes.HICON]
            self.user32.DestroyIcon.restype = wintypes.BOOL
            self.ole32.CoInitializeEx.argtypes = [ctypes.c_void_p, wintypes.DWORD]
            self.ole32.CoInitializeEx.restype = ctypes.c_int32
            self.ole32.CoUninitialize.argtypes = []
            self.ole32.CoUninitialize.restype = None
            self.ole32.CoCreateInstance.argtypes = [ctypes.POINTER(_GUID), ctypes.c_void_p,
                wintypes.DWORD, ctypes.POINTER(_GUID), ctypes.POINTER(ctypes.c_void_p)]
            self.ole32.CoCreateInstance.restype = ctypes.c_int32
            self.shell32.SHGetPropertyStoreForWindow.argtypes = [wintypes.HWND,
                ctypes.POINTER(_GUID), ctypes.POINTER(ctypes.c_void_p)]
            self.shell32.SHGetPropertyStoreForWindow.restype = ctypes.c_int32
            _check_hresult(self.ole32.CoInitializeEx(None, 2), 'CoInitializeEx')
            self.com_initialized = True
            self.timer = QTimer(window)
            self.timer.setInterval(500)
            self.timer.timeout.connect(self._tick)
            self.timer.start()

        def _set_identity(self, hwnd):
            # Window-level properties tell Explorer exactly what to pin and relaunch.
            executable = Path(sys.executable).absolute()
            if getattr(sys, 'frozen', False):
                command = [str(executable)]
                icon = executable
            else:
                script = Path(__file__).resolve()
                pythonw = executable.with_name('pythonw.exe')
                command = [str(pythonw if pythonw.is_file() else executable), str(script)]
                icon = script.with_name('QuranPlayer.ico')
            command.extend(['--load', str(self.window.config_path)])
            properties = [(2, subprocess.list2cmdline(command)), (4, APP_NAME)]
            if icon.is_file():
                resource = -1 if getattr(sys, 'frozen', False) else 0
                properties.append((3, f'{icon},{resource}'))
            # Set AppUserModelID last, after relaunch properties are in place.
            properties.append((5, self.APP_ID))
            self.identity_hwnd = hwnd
            self._write_properties(hwnd, properties)

        def _write_properties(self, hwnd, properties):
            store = ctypes.c_void_p()
            iid = _GUID.from_string('886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99')
            _check_hresult(self.shell32.SHGetPropertyStoreForWindow(hwnd, ctypes.byref(iid),
                           ctypes.byref(store)), 'SHGetPropertyStoreForWindow')
            try:
                for pid, text in properties:
                    key = _PropertyKey(_GUID.from_string('9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3'), pid)
                    value = _PropVariant()
                    if text is not None:
                        buffer = ctypes.create_unicode_buffer(text)
                        value.vt = 31  # VT_LPWSTR; SetValue copies the value.
                        value.value.text = ctypes.cast(buffer, ctypes.c_void_p).value
                    # Otherwise VT_EMPTY removes the property.
                    _check_hresult(_com_call(store, 6, ctypes.c_int32,
                        (ctypes.POINTER(_PropertyKey), ctypes.POINTER(_PropVariant)),
                        ctypes.byref(key), ctypes.byref(value)), 'IPropertyStore.SetValue')
                # The window property store applies SetValue immediately; no Commit required.
            finally:
                _com_call(store, 2, ctypes.c_uint32, ())

        def detach_identity(self):
            if self.identity_hwnd:
                hwnd, self.identity_hwnd = self.identity_hwnd, 0
                try:
                    self._write_properties(hwnd, [(pid, None) for pid in (5, 4, 3, 2)])
                except Exception as exc:
                    LOG.warning('Windows taskbar property cleanup unavailable: %s', exc)

        def attach(self):
            """Apply pin identity before showing the window or after HWND recreation."""
            if self.closed:
                return
            hwnd = int(self.window.winId())
            if hwnd != self.hwnd:
                self.hwnd = hwnd
                self.ready_hwnd = 0
                self._release_interface()
            if hwnd != self.identity_hwnd:
                self.detach_identity()
                try:
                    self._set_identity(hwnd)
                except Exception as exc:
                    LOG.warning('Windows taskbar pin identity unavailable: %s', exc)

        def _release_interface(self):
            if self.interface.value:
                _com_call(self.interface, 2, ctypes.c_uint32, ())
                self.interface = ctypes.c_void_p()
            self.button_state = self.progress_state = None

        def _native_icon(self, name):
            if name in self.icons:
                return self.icons[name]
            # Encode a small 32-bit RT_ICON DIB directly from our Radix SVG.
            # The bottom-up BGRA pixels and padded AND mask are the Win32 icon format.
            from PySide6.QtGui import QImage
            size = 32
            color = '#FFFFFF'
            try:
                import winreg
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                    r'Software\Microsoft\Windows\CurrentVersion\Themes\Personalize') as key:
                    if winreg.QueryValueEx(key, 'SystemUsesLightTheme')[0]:
                        color = '#202124'
            except OSError:
                pass
            image = _transport_icon(name, color).pixmap(size, size).toImage().convertToFormat(QImage.Format.Format_ARGB32)
            if image.width() != size or image.height() != size:
                image = image.scaled(size, size)
            pixels = bytes(image.constBits())
            stride = image.bytesPerLine()
            rows = [pixels[y*stride:y*stride+size*4] for y in range(size-1, -1, -1)]
            mask = bytearray()
            for row in rows:
                for x in range(0, size, 8):
                    mask.append(sum(1 << (7-bit) for bit in range(8) if row[(x+bit)*4+3] == 0))
            dib = struct.pack('<IiiHHIIiiII', 40, size, size*2, 1, 32, 0,
                              size*size*4, 0, 0, 0, 0) + b''.join(rows) + bytes(mask)
            buffer = ctypes.create_string_buffer(dib)
            handle = self.user32.CreateIconFromResourceEx(buffer, len(dib), True, 0x00030000, size, size, 0)
            if not handle:
                raise OSError(f'Could not create taskbar icon: {name}')
            self.icons[name] = handle
            return handle

        def _buttons(self):
            window = self.window
            active = window.audio.active
            playing = active and not window.audio.paused
            modal = QApplication.activeModalWidget() is not None
            return (
                ('track_previous', window.previous_button.accessibleName(), not modal and window.previous_button.isEnabled()),
                ('pause' if playing else 'play', 'Pause' if playing else 'Play', not modal and (active or window.pause_button.isEnabled())),
                ('stop', 'Stop', not modal and active),
                ('track_next', window.next_button.accessibleName(), not modal and window.next_button.isEnabled()),
            )

        def _write_buttons(self, add=False):
            state = self._buttons()
            if not add and state == self.button_state:
                return
            buttons = (_ThumbButton * len(state))()
            for button, button_id, (name, tip, enabled) in zip(buttons, self.BUTTON_IDS, state):
                button.dwMask = 0x02 | 0x04 | 0x08  # THB_ICON | THB_TOOLTIP | THB_FLAGS
                button.iId = button_id
                button.hIcon = self._native_icon(name)
                button.szTip = tip
                button.dwFlags = 0 if enabled else 1  # THBF_ENABLED / THBF_DISABLED
            # ITaskbarList3: ThumbBarAddButtons = 15, ThumbBarUpdateButtons = 16.
            _check_hresult(_com_call(self.interface, 15 if add else 16, ctypes.c_int32,
                (wintypes.HWND, wintypes.UINT, ctypes.POINTER(_ThumbButton)),
                self.hwnd, len(buttons), buttons), 'Taskbar thumbnail buttons')
            self.button_state = state

        def _write_progress(self):
            audio = self.window.audio
            duration = audio.player.duration()
            if not audio.active:
                state, position, total = self.TBPF_NOPROGRESS, 0, 0
            elif duration <= 0:
                state, position, total = (self.TBPF_NOPROGRESS if audio.paused else self.TBPF_INDETERMINATE), 0, 0
            else:
                state = self.TBPF_PAUSED if audio.paused else self.TBPF_NORMAL
                position, total = max(0, min(audio.player.position(), duration)), duration
            current = (state, position, total)
            if current == self.progress_state:
                return
            if self.progress_state is None or self.progress_state[0] != state:
                _check_hresult(_com_call(self.interface, 10, ctypes.c_int32,
                    (wintypes.HWND, ctypes.c_uint32), self.hwnd, state), 'SetProgressState')
            if total:
                _check_hresult(_com_call(self.interface, 9, ctypes.c_int32,
                    (wintypes.HWND, ctypes.c_uint64, ctypes.c_uint64), self.hwnd, position, total), 'SetProgressValue')
            self.progress_state = current

        def _on_created(self, hwnd):
            if self.closed or self.window._closing or hwnd != int(self.window.winId()):
                return
            self.attach()
            self._release_interface()
            try:
                clsid = _GUID.from_string('56FDF344-FD6D-11D0-958A-006097C9A090')
                iid = _GUID.from_string('EA1AFB91-9E28-4B86-90E9-9E9F8A5EEA84')
                _check_hresult(self.ole32.CoCreateInstance(ctypes.byref(clsid), None, 1,
                    ctypes.byref(iid), ctypes.byref(self.interface)), 'Create ITaskbarList3')
                _check_hresult(_com_call(self.interface, 3, ctypes.c_int32, ()), 'ITaskbarList.HrInit')
                try:
                    self._write_buttons(add=True)
                except OSError:
                    # Explorer can send a duplicate creation notification for an existing toolbar.
                    self._write_buttons()
                self._write_progress()
                self.ready_hwnd = hwnd
            except Exception as exc:
                LOG.warning('Windows taskbar toolbar unavailable: %s', exc)
                self.ready_hwnd = 0
                self._release_interface()

        def _tick(self):
            if self.closed or self.window._closing:
                return
            try:
                if self.window.isVisible():
                    self.attach()
                if self.ready_hwnd and self.interface.value:
                    self._write_buttons()
                    self._write_progress()
            except Exception as exc:
                LOG.warning('Windows taskbar update unavailable: %s', exc)
                self.ready_hwnd = 0
                self._release_interface()

        def _dispatch(self, button_id):
            if self.closed or self.window._closing or QApplication.activeModalWidget() is not None:
                return
            index = self.BUTTON_IDS.index(button_id)
            if not self._buttons()[index][2]:
                return
            window = self.window
            if index == 0:
                window._step(-1)
            elif index == 1:
                # Taskbar controls address the actual recording, not a browsed row.
                if window.audio.active:
                    paused = window.audio.toggle_pause()
                    window._status('Paused' if paused else 'Playing')
                else:
                    window._play_or_pause()
            elif index == 2:
                window.stop()
            else:
                window._step(1)
            self._tick()

        def native_event(self, message):
            if self.closed:
                return False
            msg = wintypes.MSG.from_address(int(message))
            if msg.message == self.created_message:
                hwnd = int(msg.hwnd)
                QTimer.singleShot(0, lambda: self._on_created(hwnd))
            elif msg.message == self.WM_COMMAND and (msg.wParam >> 16) & 0xFFFF == self.THBN_CLICKED:
                button_id = msg.wParam & 0xFFFF
                if button_id in self.BUTTON_IDS and int(msg.hwnd) == self.ready_hwnd:
                    QTimer.singleShot(0, lambda: self._dispatch(button_id))
                    return True
            return False

        def close(self):
            if self.closed:
                return
            self.closed = True
            self.timer.stop()
            if self.interface.value and self.ready_hwnd:
                _com_call(self.interface, 10, ctypes.c_int32,
                    (wintypes.HWND, ctypes.c_uint32), self.hwnd, self.TBPF_NOPROGRESS)
            self._release_interface()
            self.detach_identity()
            for handle in self.icons.values():
                self.user32.DestroyIcon(handle)
            self.icons.clear()
            if self.com_initialized:
                self.ole32.CoUninitialize()
                self.com_initialized = False


# ============================================================================
# STANDALONE PLAYBOX WINDOW
# ============================================================================

class WindowSurfaceDrag(QObject):
    """Event filter that initiates a window move without consuming clicks."""

    def __init__(self, window: QWidget, surfaces: tuple[QWidget, ...]) -> None:
        super().__init__(window)
        self._window = window
        self.enabled = True
        self._surfaces = frozenset(surfaces)
        self._press_position: QPoint | None = None
        self._window_origin: QPoint | None = None
        self._fallback_dragging = False
        for surface in surfaces:
            surface.installEventFilter(self)

    def _reset(self) -> None:
        self._press_position = None
        self._window_origin = None
        self._fallback_dragging = False

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if not self.enabled:
            self._reset()
            return False
        if watched not in self._surfaces:
            return super().eventFilter(watched, event)

        kind = event.type()
        if kind == QEvent.Type.MouseButtonPress:
            if event.button() == Qt.MouseButton.LeftButton:
                # A disabled child control can propagate a press to its parent.
                # Never convert that press into a window drag.
                child = watched.childAt(event.position().toPoint())
                if child is not None and child not in self._surfaces:
                    self._reset()
                    return False
                self._press_position = event.globalPosition().toPoint()
                self._window_origin = self._window.pos()
                self._fallback_dragging = False
            return False

        if kind == QEvent.Type.MouseMove:
            if self._press_position is None:
                return False
            if not (event.buttons() & Qt.MouseButton.LeftButton):
                self._reset()
                return False
            point = event.globalPosition().toPoint()
            delta = point - self._press_position
            if not self._fallback_dragging:
                if delta.manhattanLength() < QApplication.startDragDistance():
                    return False
                # The OS handles movement, snapping and Wayland's restrictions
                # when it supports QWindow.startSystemMove(). Do not invoke it
                # on press: ordinary clicks and font-picker double-clicks must
                # remain available.
                handle = self._window.windowHandle()
                if handle is not None and handle.startSystemMove():
                    self._reset()
                    return True
                if self._window.isMaximized() or self._window.isFullScreen():
                    self._reset()
                    return False
                self._fallback_dragging = True
            if self._window_origin is not None:
                self._window.move(self._window_origin + delta)
            return True

        if kind == QEvent.Type.MouseButtonRelease:
            if event.button() == Qt.MouseButton.LeftButton:
                moved = self._fallback_dragging
                self._reset()
                return moved

        if kind in (QEvent.Type.WindowDeactivate, QEvent.Type.Hide):
            self._reset()
        return False


class PlayboxDialog(QMainWindow):
    """Quran-only Playbox: browse without interrupting the current recording."""

    def __init__(self, config_path: Path) -> None:
        super().__init__()
        self._taskbar = None
        self.config_path = config_path.resolve()
        self.config = Configuration(self.config_path)
        self.preferences = QSettings(APP_NAME, APP_NAME)
        self.sequence: QuranSequence | None = None
        self.reciter_name: str | None = None
        self.browse_numbers: tuple[int, ...] = ()
        self.browse_reciters: tuple[str, ...] = ()
        self.playback_mode = PlaybackMode.BY_RECITER
        self.repeat_mode = RepeatMode.OFF
        self.resume_track: tuple[str, int, int] | None = None
        self.pending_seek = 0
        self._changing_track = False
        self._closing = False
        self._expanded_height = 580
        self.audio = LongFormAudio(self)
        self.setWindowTitle(f'{APP_NAME} v{APP_VERSION}')
        self.setWindowIcon(_transport_icon('play', '#01F002'))
        self.setMinimumWidth(540)
        self.resize(850, self._expanded_height)
        self._build_interface()
        self.audio.position_changed.connect(self._refresh_progress)
        self.audio.duration_changed.connect(self._refresh_progress)
        self.audio.state_changed.connect(self._refresh_controls)
        self.audio.player.seekableChanged.connect(self._refresh_progress)
        self.audio.finished.connect(self._on_finished)
        self.audio.failed.connect(self._on_failure)
        self.audio.stream_status_changed.connect(self._stream_status)
        self._restore_preferences()
        self.reload_config(initial=True)
        self.save_timer = QTimer(self)
        self.save_timer.setInterval(5000)
        self.save_timer.timeout.connect(self._save_preferences)
        self.save_timer.start()

    def nativeEvent(self, event_type, message):
        if getattr(self, '_taskbar', None) is not None and bytes(event_type) == b'windows_generic_MSG':
            try:
                if self._taskbar.native_event(message):
                    return True, 0
            except Exception as exc:
                LOG.warning('Windows taskbar event unavailable: %s', exc)
        return False, 0

    def _build_interface(self) -> None:
        panel = QWidget(self)
        panel.setObjectName('root')
        self.setCentralWidget(panel)
        root = QVBoxLayout(panel)
        root.setContentsMargins(14, 12, 14, 10)
        root.setSpacing(8)
        top = QHBoxLayout()
        heading = QLabel('QURANPLAYER  ·  PLAYBOX')
        heading.setObjectName('playboxHeading')
        top.addWidget(heading)
        top.addStretch()
        self.pin_button = QPushButton('Always on Top')
        self.pin_button.setCheckable(True)
        self.pin_button.toggled.connect(self._set_pinned)
        top.addWidget(self.pin_button)
        root.addLayout(top)

        card = QFrame(panel)
        card.setObjectName('playboxCard')
        body = QVBoxLayout(card)
        body.setSpacing(8)
        self.title_label = QLabel('No recording playing')
        self.title_label.setObjectName('playboxTitle')
        self.title_label.setWordWrap(True)
        self.title_label.setTextFormat(Qt.TextFormat.PlainText)
        body.addWidget(self.title_label)
        self.filename_label = QLabel('—')
        self.filename_label.setObjectName('playboxFilename')
        self.filename_label.setTextFormat(Qt.TextFormat.PlainText)
        self.filename_label.setWordWrap(True)
        body.addWidget(self.filename_label)
        self.seek_bar = SegmentedSeekBar(card)
        self.seek_bar.seek_requested.connect(self._seek)
        body.addWidget(self.seek_bar)
        progress = QHBoxLayout()
        self.elapsed_label = QLabel('00:00:00 elapsed')
        self.remaining_label = QLabel('−00:00:00 remaining')
        progress.addWidget(self.elapsed_label)
        progress.addStretch()
        progress.addWidget(self.remaining_label)
        body.addLayout(progress)
        root.addWidget(card)

        controls = QHBoxLayout()
        self.previous_button = QPushButton()
        self.pause_button = QPushButton()
        self.stop_button = QPushButton()
        self.next_button = QPushButton()
        self.repeat_button = QPushButton()
        for button, icon, label, callback in (
            (self.previous_button, 'track_previous', 'Previous Surah', lambda: self._step(-1)),
            (self.pause_button, 'play', 'Play', self._play_or_pause),
            (self.stop_button, 'stop', 'Stop', self.stop),
            (self.next_button, 'track_next', 'Next Surah', lambda: self._step(1)),
            (self.repeat_button, 'loop', 'No Repeat', self._cycle_repeat),
        ):
            button.setIcon(_transport_icon(icon, '#FFFFFF'))
            button.setIconSize(QSize(20, 20))
            button.setAccessibleName(label)
            button.clicked.connect(callback)
            controls.addWidget(button)
        self.playlist_toggle = QToolButton()
        self.playlist_toggle.setObjectName('playboxPlaylistToggle')
        self.playlist_toggle.setText('Playlist')
        self.playlist_toggle.setCheckable(True)
        self.playlist_toggle.setChecked(True)
        controls.addWidget(self.playlist_toggle)
        self.mode_buttons = QButtonGroup(self)
        self.mode_buttons.setExclusive(True)
        for mode in PlaybackMode:
            button = QPushButton(mode.value)
            button.setObjectName('playboxMode')
            button.setCheckable(True)
            button.setChecked(mode is self.playback_mode)
            button.clicked.connect(lambda _checked=False, selected=mode: self._set_mode(selected))
            self.mode_buttons.addButton(button)
            controls.addWidget(button)
        controls.addStretch()
        controls.addWidget(QLabel('Volume'))
        self.volume_slider = QSlider(Qt.Orientation.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setFixedWidth(95)
        self.volume_slider.setAccessibleName('Volume')
        self.volume_slider.valueChanged.connect(self.audio.set_volume)
        controls.addWidget(self.volume_slider)
        root.addLayout(controls)
        self.repeat_label = QLabel('No Repeat')
        root.addWidget(self.repeat_label)

        self.library = QSplitter(Qt.Orientation.Horizontal)
        self.reciter_panel = QWidget()
        reciter_layout = QVBoxLayout(self.reciter_panel)
        reciter_layout.setContentsMargins(0, 0, 0, 0)
        self.reciters_list = QTableWidget(0, 2)
        self.reciters_list.setHorizontalHeaderLabels(['Reciter', 'Play'])
        self.reciters_list.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        self.reciters_list.horizontalHeader().resizeSection(1, 48)
        self.reciters_list.setColumnHidden(1, True)
        self.reciters_list.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.reciters_list.setMinimumWidth(140)
        reciter_layout.addWidget(self.reciters_list, 1)
        self.reciter_notice = QLabel('')
        self.reciter_notice.setWordWrap(True)
        reciter_layout.addWidget(self.reciter_notice)
        self.reciter_notice.hide()
        self.library.addWidget(self.reciter_panel)
        self.surah_panel = QWidget()
        right_layout = QVBoxLayout(self.surah_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        self.surah_search = QLineEdit()
        self.surah_search.setPlaceholderText('Search Surahs…')
        self.surah_search.setClearButtonEnabled(True)
        right_layout.addWidget(self.surah_search)
        self.surah_list = QTableWidget(0, 4)
        self.surah_list.setHorizontalHeaderLabels(['No.', 'Surah', 'Meaning', 'Play'])
        self.surah_list.setAccessibleName('Quran playlist')
        header = self.surah_list.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        header.resizeSection(3, 48)
        right_layout.addWidget(self.surah_list, 1)
        self.surah_notice = QLabel('')
        self.surah_notice.setWordWrap(True)
        right_layout.addWidget(self.surah_notice)
        self.surah_notice.hide()
        self.library.addWidget(self.surah_panel)
        self.library.setStretchFactor(0, 1)
        self.library.setStretchFactor(1, 2)
        self.library.setSizes([250, 550])
        root.addWidget(self.library, 1)
        for table in (self.reciters_list, self.surah_list):
            table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
            table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
            table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
            table.setAlternatingRowColors(True)
            table.verticalHeader().hide()
            table.verticalHeader().setDefaultSectionSize(28)
        self.reciters_list.currentItemChanged.connect(self._reciter_changed)
        self.surah_search.textChanged.connect(self._filter_surahs)
        self.surah_list.currentItemChanged.connect(self._surah_changed)
        self.surah_list.cellDoubleClicked.connect(self._play_row)
        self.reciters_list.cellDoubleClicked.connect(self._play_reciter_row)
        self.playlist_toggle.toggled.connect(self._toggle_playlist)

        foot = QHBoxLayout()
        self.config_label = QLabel(self.config_path.name)
        self.config_label.setTextFormat(Qt.TextFormat.PlainText)
        foot.addWidget(self.config_label)
        foot.addStretch()
        edit_button = QPushButton('Edit Config')
        edit_button.clicked.connect(self._edit_config)
        foot.addWidget(edit_button)
        reload_button = QPushButton('Reload')
        reload_button.setIcon(_transport_icon('reload', '#D9DBEA'))
        reload_button.clicked.connect(lambda: self.reload_config())
        foot.addWidget(reload_button)
        close_button = QPushButton('Close')
        close_button.clicked.connect(self.close)
        foot.addWidget(close_button)
        root.addLayout(foot)
        statusbar = QStatusBar(self)
        self.setStatusBar(statusbar)
        self.status_label = QLabel('Ready')
        self.status_label.setWordWrap(True)
        self.status_label.setTextFormat(Qt.TextFormat.PlainText)
        statusbar.addWidget(self.status_label, 1)
        escape = QShortcut(QKeySequence(Qt.Key.Key_Escape), self)
        escape.setAutoRepeat(False)
        escape.activated.connect(self.close)
        self.surface_drag = WindowSurfaceDrag(self, (
            panel, heading, card, self.title_label, self.filename_label,
            self.elapsed_label, self.remaining_label, self.repeat_label,
            self.config_label, self.status_label, self.surah_notice, self.reciter_notice,
        ))

    def _status(self, message: str, *, error: bool = False) -> None:
        self.status_label.setStyleSheet('color: #FF7959; font-weight: bold;' if error else '')
        self.status_label.setText(message)
        if error:
            LOG.error('%s', message)

    def _restore_preferences(self) -> None:
        self.volume_slider.setValue(self.preferences.value('volume', DEFAULT_VOLUME, type=int))
        self.audio.set_volume(self.volume_slider.value())
        geometry = self.preferences.value('geometry')
        if isinstance(geometry, QByteArray):
            self.restoreGeometry(geometry)
        try:
            self.repeat_mode = RepeatMode(self.preferences.value('repeat', 'off', type=str))
        except ValueError:
            self.repeat_mode = RepeatMode.OFF
        self.pin_button.setChecked(self.preferences.value('pinned', False, type=bool))
        self._expanded_height = max(440, self.preferences.value('expanded_height', 580, type=int))

    def _preference_prefix(self) -> str:
        # Independent listening positions for each configuration file.
        import hashlib
        key = hashlib.sha256(str(self.config_path).encode('utf-8')).hexdigest()
        return f'configs/{key}/'

    def _save_preferences(self) -> None:
        self.preferences.setValue('volume', self.volume_slider.value())
        self.preferences.setValue('geometry', self.saveGeometry())
        self.preferences.setValue('expanded_height', self.height() if self.library.isVisible() else self._expanded_height)
        self.preferences.setValue('repeat', self.repeat_mode.value)
        self.preferences.setValue('pinned', self.pin_button.isChecked())
        prefix = self._preference_prefix()
        if self.sequence is not None and self.reciter_name:
            track = (self.reciter_name, self.sequence.surah_numbers[self.sequence.index],
                     (self.pending_seek or self.audio.player.position()) if self.audio.active else 0)
        elif self.resume_track is not None:
            track = self.resume_track
        else:
            track = (self._selected_reciter() or '', self._selected_surah() or 1, 0)
        for key, value in zip(('reciter', 'surah', 'position'), track):
            self.preferences.setValue(prefix + key, value)
        self.preferences.sync()

    def _set_pinned(self, enabled: bool) -> None:
        was_visible = self.isVisible()
        if self._taskbar is not None:
            self._taskbar.detach_identity()
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, enabled)
        self.pin_button.setStyleSheet('background: #243D69; color: #80B0FF;' if enabled else '')
        if was_visible:
            if self._taskbar is not None:
                self._taskbar.attach()
            self.show()

    def _toggle_playlist(self, visible: bool) -> None:
        if not visible:
            self._expanded_height = self.height()
        self.library.setVisible(visible)
        self.centralWidget().layout().activate()
        self.resize(self.width(), max(self.minimumSizeHint().height(), self._expanded_height if visible else self.minimumSizeHint().height()))

    def _edit_config(self) -> None:
        if not self.config_path.is_file():
            self._status(f'Configuration not found: {self.config_path}', error=True)
            return
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.config_path))):
            self._status(f'Open in your text editor: {self.config_path}', error=True)

    def reload_config(self, *, initial: bool = False) -> None:
        candidate = load_config(self.config_path)
        selected_reciter = self._selected_reciter()
        selected_surah = self._selected_surah()
        if initial:
            prefix = self._preference_prefix()
            selected_reciter = self.preferences.value(prefix + 'reciter', '', type=str)
            selected_surah = self.preferences.value(prefix + 'surah', 1, type=int)
            position = max(0, self.preferences.value(prefix + 'position', 0, type=int))
            if selected_reciter and position:
                self.resume_track = (selected_reciter, selected_surah, position)
        unchanged = (candidate.valid and candidate.reciters == self.config.reciters
                     and tuple(candidate.reciters) == tuple(self.config.reciters)
                     and candidate.domains == self.config.domains)
        if not unchanged and self.sequence is not None:
            self.audio.stop()
            self.sequence = None
            self.reciter_name = None
            self.pending_seek = 0
            self.resume_track = None
            self.title_label.setText('No recording playing')
            self.filename_label.setText('—')
        self.config = candidate
        if self.resume_track and (not candidate.valid or self.resume_track[0] not in candidate.reciters):
            self.resume_track = None
        self._refresh_library(selected_reciter, selected_surah)
        if not candidate.valid:
            self._status('\n'.join(candidate.diagnostics), error=True)
        elif not candidate.reciters:
            self._status('No reciters configured. Add reciter() declarations and Reload.')
        elif not unchanged or not self.audio.active:
            self._status(f'Loaded {len(candidate.reciters)} reciter(s) · {self.config_path.name}')
        self._refresh_controls()

    def _selected_reciter(self) -> str | None:
        item = self.reciters_list.item(self.reciters_list.currentRow(), 0)
        return item.data(Qt.ItemDataRole.UserRole) if item is not None else None

    def _selected_surah(self) -> int | None:
        item = self.surah_list.item(self.surah_list.currentRow(), 0)
        return item.data(Qt.ItemDataRole.UserRole) if item is not None else None

    def _set_mode(self, mode: PlaybackMode) -> None:
        if mode is self.playback_mode:
            return
        name, number = self._selected_reciter(), self._selected_surah()
        if self.sequence is not None:
            current = self.sequence
            name = current.reciter_names[current.index]
            number = current.surah_numbers[current.index]
            # Preserve the actual occurrence and do not touch the media engine.
            replacement = QuranSequence.for_selection(
                self.config, mode, name, number, self.repeat_mode,
                current_track=current.current)
            if replacement is not None:
                self.sequence = replacement
        self.playback_mode = mode
        by_reciter = mode is PlaybackMode.BY_RECITER
        self.library.insertWidget(0, self.reciter_panel if by_reciter else self.surah_panel)
        self.library.setStretchFactor(0, 1)
        self.library.setStretchFactor(1, 2 if by_reciter else 1)
        self.library.setSizes([250, 550] if by_reciter else [460, 340])
        self.reciters_list.setColumnHidden(1, by_reciter)
        self.surah_list.setColumnHidden(3, not by_reciter)
        self.previous_button.setAccessibleName('Previous Surah' if by_reciter else 'Previous reciter')
        self.next_button.setAccessibleName('Next Surah' if by_reciter else 'Next reciter')
        # A filter must not hide the recording we are aligning the new mode to.
        query = self.surah_search.text().strip().casefold()
        if self.sequence is not None and query:
            surah = load_catalog()[number]
            label = f'{number:03d} {surah.name} {surah.english_meaning}'.casefold()
            matches = query.lstrip('0') == str(number) if query.isdecimal() else query in label
        else:
            matches = True
        if not matches:
            was_blocked = self.surah_search.blockSignals(True)
            self.surah_search.clear()
            self.surah_search.blockSignals(was_blocked)
        self._refresh_library(name, number)
        self._select_current_row()
        self._refresh_controls()

    def _refresh_library(self, name: str | None, number: int | None) -> None:
        if self.playback_mode is PlaybackMode.BY_RECITER:
            self._refresh_reciters(preferred=name)
            self._refresh_surahs(preferred=number)
        else:
            self._refresh_surahs(preferred=number, refresh_reciters=False)
            self._refresh_reciters(preferred=name)
        self._refresh_controls()

    def _reciter_changed(self, *_args) -> None:
        if self.playback_mode is PlaybackMode.BY_RECITER:
            self._refresh_surahs()
        else:
            self._refresh_controls()

    def _surah_changed(self, *_args) -> None:
        if self.playback_mode is PlaybackMode.BY_SURAH:
            self._refresh_reciters()
        self._refresh_controls()

    def _refresh_reciters(self, *, preferred: str | None = None) -> None:
        if preferred is None:
            preferred = self._selected_reciter()
        by_reciter = self.playback_mode is PlaybackMode.BY_RECITER
        number = self._selected_surah()
        names = []
        if self.config.valid:
            for name, reciter in self.config.reciters.items():
                pattern = reciter['pattern']
                if (by_reciter or (number is not None and (is_remote(pattern)
                        or media_path(self.config, render_reciter_pattern(pattern, number)).is_file()))):
                    names.append(name)
        self.browse_reciters = tuple(names)
        self.reciters_list.blockSignals(True)
        self.reciters_list.setRowCount(0)
        for name in names:
            reciter = self.config.reciters[name]
            source = 'Online' if is_remote(reciter['pattern']) else 'Local'
            item = QTableWidgetItem(f"{reciter.get('title', name)} ({source})")
            item.setData(Qt.ItemDataRole.UserRole, name)
            row = self.reciters_list.rowCount()
            self.reciters_list.insertRow(row)
            self.reciters_list.setItem(row, 0, item)
            if not by_reciter:
                button = QToolButton()
                button.setObjectName('rowPreviewButton')
                button.setIconSize(QSize(15, 15))
                button.setIcon(_transport_icon('play', '#D9DBEA'))
                button.setAccessibleName(f"Play {reciter.get('title', name)}")
                button.clicked.connect(lambda _checked=False, r=name: self._play_reciter_action(r))
                self.reciters_list.setCellWidget(row, 1, button)
            if name == preferred:
                self.reciters_list.selectRow(row)
        if self.reciters_list.currentRow() < 0 and self.reciters_list.rowCount():
            self.reciters_list.selectRow(0)
        selected = self.reciters_list.item(self.reciters_list.currentRow(), 0)
        if selected is not None:
            self.reciters_list.scrollToItem(selected)
        self.reciters_list.blockSignals(False)
        notice = 'No recordings available for the selected Surah.' if not by_reciter and not names else ''
        self.reciter_notice.setText(notice)
        self.reciter_notice.setVisible(bool(notice))

    def _refresh_surahs(self, *_args, preferred: int | None = None,
                        refresh_reciters: bool = True) -> None:
        name = self._selected_reciter()
        if self.playback_mode is PlaybackMode.BY_RECITER:
            self.browse_numbers = available_reciter_surahs(self.config, name) if name and self.config.valid else ()
            if preferred is None and name == self.reciter_name and self.sequence is not None:
                preferred = self.sequence.surah_numbers[self.sequence.index]
        else:
            self.browse_numbers = tuple(range(1, 115)) if self.config.valid and self.config.reciters else ()
        self._filter_surahs(preferred=preferred, refresh_reciters=refresh_reciters)

    def _filter_surahs(self, *_args, preferred: int | None = None,
                       refresh_reciters: bool = True) -> None:
        if preferred is None:
            preferred = self._selected_surah()
        query = self.surah_search.text().strip().casefold()
        catalog = load_catalog()
        by_reciter = self.playback_mode is PlaybackMode.BY_RECITER
        self.surah_list.blockSignals(True)
        self.surah_list.setRowCount(0)
        for number in self.browse_numbers:
            surah = catalog[number]
            label = f'{number:03d} {surah.name} {surah.english_meaning}'
            if query and (query.lstrip('0') != str(number) if query.isdecimal() else query not in label.casefold()):
                continue
            row = self.surah_list.rowCount()
            self.surah_list.insertRow(row)
            for col, value in enumerate((f'{number:03d}', surah.name, surah.english_meaning, '')):
                item = QTableWidgetItem(value)
                item.setData(Qt.ItemDataRole.UserRole, number)
                self.surah_list.setItem(row, col, item)
            if by_reciter:
                button = QToolButton()
                button.setObjectName('rowPreviewButton')
                button.setIconSize(QSize(15, 15))
                button.setIcon(_transport_icon('play', '#D9DBEA'))
                button.setAccessibleName(f'Play Surah {number}')
                button.clicked.connect(lambda _checked=False, n=number: self._play_row_action(n))
                self.surah_list.setCellWidget(row, 3, button)
            if number == preferred:
                self.surah_list.selectRow(row)
        if self.surah_list.currentRow() < 0 and self.surah_list.rowCount():
            self.surah_list.selectRow(0)
        selected = self.surah_list.item(self.surah_list.currentRow(), 0)
        if selected is not None:
            self.surah_list.scrollToItem(selected)
        self.surah_list.blockSignals(False)
        notice = '' if self.surah_list.rowCount() else ('No Surahs match the filter.' if self.browse_numbers else 'No matching local recordings or reciters found.')
        self.surah_notice.setText(notice)
        self.surah_notice.setVisible(bool(notice))
        if not by_reciter and refresh_reciters:
            self._refresh_reciters()
        self._refresh_controls()

    def _play_row_action(self, number: int) -> None:
        self._play_selection(number, self._selected_reciter(), toggle_current=True)

    def _play_row(self, row: int, column: int) -> None:
        item = self.surah_list.item(row, 0)
        if self.playback_mode is PlaybackMode.BY_RECITER and item is not None and column != 3:
            self._play_row_action(item.data(Qt.ItemDataRole.UserRole))

    def _play_reciter_action(self, name: str) -> None:
        self._play_selection(self._selected_surah(), name, toggle_current=True)

    def _play_reciter_row(self, row: int, column: int) -> None:
        item = self.reciters_list.item(row, 0)
        if self.playback_mode is PlaybackMode.BY_SURAH and item is not None and column != 1:
            self._play_reciter_action(item.data(Qt.ItemDataRole.UserRole))

    def _play_or_pause(self) -> None:
        name, number = self._selected_reciter(), self._selected_surah()
        if self.audio.active and (name is None or number is None):
            paused = self.audio.toggle_pause()
            self._status('Paused' if paused else 'Playing')
        elif name and number is not None:
            self._play_selection(number, name, toggle_current=True)
        elif self.sequence is not None:
            self._start_current()

    def _play_selection(self, number: int | None, name: str | None = None,
                        *, toggle_current: bool = False) -> None:
        if name is None:
            name = self._selected_reciter()
        if not self.config.valid or name is None or number is None:
            return
        if (toggle_current and self.audio.active and self.sequence is not None
                and name == self.sequence.reciter_names[self.sequence.index]
                and number == self.sequence.surah_numbers[self.sequence.index]):
            paused = self.audio.toggle_pause()
            self._status('Paused' if paused else 'Playing')
            return
        sequence = QuranSequence.for_selection(self.config, self.playback_mode, name, number, self.repeat_mode)
        if sequence is None:
            self._status('Recording unavailable.', error=True)
            return
        self.sequence = sequence
        self._select_current_row()
        resume = 0
        if self.resume_track and self.resume_track[:2] == (name, number):
            resume = self.resume_track[2]
        self.resume_track = None
        self._start_current(resume)

    def _select_current_row(self) -> None:
        if self.sequence is None:
            return
        name = self.sequence.reciter_names[self.sequence.index]
        number = self.sequence.surah_numbers[self.sequence.index]
        if self.playback_mode is PlaybackMode.BY_RECITER:
            if name != self._selected_reciter():
                return
            table, key = self.surah_list, number
        else:
            if number != self._selected_surah():
                return
            table, key = self.reciters_list, name
        for row in range(table.rowCount()):
            item = table.item(row, 0)
            if item.data(Qt.ItemDataRole.UserRole) == key:
                table.selectRow(row)
                table.scrollToItem(item)
                return

    def _start_current(self, resume: int = 0) -> None:
        if not self.config.valid or self.sequence is None:
            return
        track = self.sequence.current
        self.reciter_name = self.sequence.reciter_names[self.sequence.index]
        self._changing_track = True
        self.pending_seek = 0
        self.audio.stop()
        self.title_label.setText(track.title)
        self.filename_label.setText(safe_source_label(track.audio) + ' · Online' if is_remote(track.audio) else track.audio.name + ' · Local')
        self._status('Connecting to HTTPS stream...' if is_remote(track.audio) else 'Playing local audio')
        self.pending_seek = resume
        self._changing_track = False
        if not self.audio.start(track.audio, allowed_domains=self.config.domains):
            self._on_failure('Recording unavailable or streaming source rejected')
        self._refresh_progress()
        self._refresh_controls()

    def _seek(self, position: int) -> None:
        self.pending_seek = 0
        self.audio.seek(position)

    def _refresh_progress(self, *_args) -> None:
        if self._changing_track:
            return
        player = self.audio.player
        if self.pending_seek and self.audio.active and player.isSeekable() and player.duration() > 0:
            position = self.pending_seek
            self.pending_seek = 0
            self.audio.seek(position if position < player.duration() else 0)
        position, duration = player.position(), player.duration()
        self.seek_bar.set_progress(position, duration, self.audio.active and player.isSeekable())
        self.elapsed_label.setText(f'{_clock(position)} elapsed')
        self.remaining_label.setText(f'−{_clock(max(0, duration-position))} remaining' if duration > 0 else 'Duration unknown')

    def _refresh_controls(self, *_args) -> None:
        sequence = self.sequence
        number = self._selected_surah()
        current_number = sequence.surah_numbers[sequence.index] if sequence else None
        name = self._selected_reciter()
        current_name = sequence.reciter_names[sequence.index] if sequence else None
        browsing_other = name is not None and number is not None and (name != current_name or number != current_number)
        playing = self.audio.active and not self.audio.paused and not browsing_other
        self.pause_button.setEnabled(self.config.valid and (self.audio.active or (name is not None and number is not None) or sequence is not None))
        self.pause_button.setIcon(_transport_icon('pause' if playing else 'play', '#FFFFFF'))
        self.pause_button.setAccessibleName('Pause' if playing else 'Play')
        self.stop_button.setEnabled(self.audio.active)
        by_reciter = self.playback_mode is PlaybackMode.BY_RECITER
        keys = self.browse_numbers if by_reciter else self.browse_reciters
        selected = number if by_reciter else name
        for button, step in ((self.previous_button, -1), (self.next_button, 1)):
            if sequence is not None:
                enabled = sequence.target(step) is not None
            elif selected in keys:
                index = keys.index(selected) + step
                enabled = self.repeat_mode is RepeatMode.ALL or 0 <= index < len(keys)
            else:
                enabled = False
            button.setEnabled(self.config.valid and enabled)
        label = {RepeatMode.OFF: 'No Repeat', RepeatMode.ONE: 'Repeat One', RepeatMode.ALL: 'Repeat All'}[self.repeat_mode]
        self.repeat_label.setText(label)
        self.repeat_button.setAccessibleName(f'{label} — cycle repeat mode')
        self.repeat_button.setIcon(_transport_icon('loop_one' if self.repeat_mode is RepeatMode.ONE else 'loop', '#FFFFFF' if self.repeat_mode is RepeatMode.OFF else '#80B0FF'))
        self.repeat_button.setStyleSheet('' if self.repeat_mode is RepeatMode.OFF else 'background: #243D69;')
        for table, play_col, current_key, same_selector in (
                (self.surah_list, 3, current_number, name == current_name),
                (self.reciters_list, 1, current_name, number == current_number)):
            for row in range(table.rowCount()):
                item = table.item(row, 0)
                button = table.cellWidget(row, play_col)
                active = (self.audio.active and same_selector and item is not None
                          and item.data(Qt.ItemDataRole.UserRole) == current_key and button is not None)
                if button is not None:
                    button.setIcon(_transport_icon('pause' if active and not self.audio.paused else 'play', '#D9DBEA'))
                for col in range(play_col):
                    cell = table.item(row, col)
                    if cell is not None:
                        cell.setBackground(QBrush(QColor('#243D69')) if active else QBrush())

    def _cycle_repeat(self) -> None:
        modes = list(RepeatMode)
        self.repeat_mode = modes[(modes.index(self.repeat_mode) + 1) % len(modes)]
        if self.sequence is not None:
            self.sequence.repeat_mode = self.repeat_mode
        self._refresh_controls()

    def _step(self, step: int) -> None:
        if self.sequence is not None:
            target = self.sequence.target(step)
            if target is not None:
                self.sequence.index = target
                self._select_current_row()
                self._start_current()
        else:
            by_reciter = self.playback_mode is PlaybackMode.BY_RECITER
            name, number = self._selected_reciter(), self._selected_surah()
            keys = self.browse_numbers if by_reciter else self.browse_reciters
            selected = number if by_reciter else name
            if selected in keys:
                target = keys.index(selected) + step
                if self.repeat_mode is RepeatMode.ALL:
                    target %= len(keys)
                if 0 <= target < len(keys):
                    if by_reciter:
                        self._play_selection(keys[target], name)
                    else:
                        self._play_selection(number, keys[target])

    def _on_finished(self) -> None:
        if self._closing or self.sequence is None:
            return
        target = self.sequence.target(completed=True)
        if target is None:
            self.pending_seek = 0
            self._status('Playback completed. Press Play to listen again.')
            self._refresh_controls()
        else:
            self.sequence.index = target
            self._select_current_row()
            self._start_current()

    def _on_failure(self, error: str) -> None:
        if self._closing:
            return
        self.pending_seek = 0
        self.audio.stop()
        self._status(f'[Error] {error}. Press Play to retry or Next to continue.', error=True)
        self._refresh_controls()

    def _stream_status(self, message: str) -> None:
        if not self._closing and not self.audio.paused:
            self._status(message)

    def stop(self) -> None:
        self.pending_seek = 0
        self.resume_track = None
        self.audio.stop()
        self._status('Playback stopped. Press Play to restart this Surah.')
        self._refresh_progress()
        self._refresh_controls()

    def closeEvent(self, event) -> None:
        if self._closing:
            event.accept()
            return
        if self.audio.active:
            was_playing = not self.audio.paused
            previous_status = self.status_label.text()
            if was_playing:
                self.audio.toggle_pause()
                self._status('Playback paused — confirm closing Playbox')
            confirmation = QMessageBox(self)
            confirmation.setIcon(QMessageBox.Icon.Question)
            confirmation.setWindowTitle('Stop playback?')
            confirmation.setText('Stop playback and close QuranPlayer?')
            stop_button = confirmation.addButton('Stop && Close', QMessageBox.ButtonRole.DestructiveRole)
            keep_button = confirmation.addButton('Keep Playing', QMessageBox.ButtonRole.RejectRole)
            confirmation.setDefaultButton(keep_button)
            confirmation.setEscapeButton(keep_button)
            confirmation.exec()
            if confirmation.clickedButton() is not stop_button:
                if was_playing and self.audio.active and self.audio.paused:
                    self.audio.toggle_pause()
                self._status(previous_status)
                event.ignore()
                return
        self._closing = True
        self.save_timer.stop()
        self._save_preferences()
        self.audio.close()
        if self._taskbar is not None:
            self._taskbar.close()
        event.accept()


# ============================================================================
# APPLICATION ENTRY POINT
# ============================================================================


def main() -> int:
    parser = argparse.ArgumentParser(description='Standalone Quran Playbox')
    parser.add_argument('--load', type=Path, metavar='FILENAME', help='Load reciters and allowed domains from this configuration')
    args = parser.parse_args()
    base = Path(sys.executable if getattr(sys, 'frozen', False) else __file__).resolve().parent
    config_path = args.load if args.load is not None else base / CONFIG_FILENAME
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
    # Give Windows a stable application identity before creating any Qt windows.
    # Otherwise a script launch can inherit the Python interpreter's taskbar icon.
    if sys.platform == 'win32':
        import ctypes
        try:
            result = ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('QuranPlayer.Desktop')
            if result != 0:
                LOG.warning('Could not set Windows application identity (HRESULT: 0x%08X)', result & 0xFFFFFFFF)
        except (AttributeError, OSError) as exc:
            LOG.warning('Could not set Windows application identity: %s', exc)
    app = QApplication([sys.argv[0]])
    app.setWindowIcon(_transport_icon('play', '#01F002'))
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)
    app.setStyle('Fusion')
    palette = QPalette()
    for role, color in (
        (QPalette.ColorRole.Window, '#22232D'), (QPalette.ColorRole.WindowText, '#F5F6FA'),
        (QPalette.ColorRole.Base, '#1F222C'), (QPalette.ColorRole.AlternateBase, '#242A32'),
        (QPalette.ColorRole.Text, '#F5F6FA'), (QPalette.ColorRole.Button, '#414250'),
        (QPalette.ColorRole.ButtonText, '#FFFFFF'), (QPalette.ColorRole.Highlight, '#0000C2'),
        (QPalette.ColorRole.HighlightedText, '#01F002'),
    ):
        palette.setColor(role, QColor(color))
    app.setPalette(palette)
    app.setStyleSheet(APP_QSS)
    window = PlayboxDialog(config_path)
    if sys.platform == 'win32':
        try:
            window._taskbar = _WindowsTaskbar(window)
            window._taskbar.attach()
        except Exception as exc:
            LOG.warning('Windows taskbar integration unavailable: %s', exc)
    window.show()
    try:
        return app.exec()
    finally:
        if window._taskbar is not None:
            window._taskbar.close()


if __name__ == '__main__':
    sys.exit(main())
