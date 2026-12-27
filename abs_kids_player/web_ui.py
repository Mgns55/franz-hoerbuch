"""Look and behaviour of the setup web app (Franz / Franz Pro).

Kept apart from ``setup_server`` so the styles and the script are plain text
(no ``str.format`` brace doubling). ``setup_server`` renders the markup.

Design: purple body and yellow knobs of the logo; dark "now playing" stage,
light or dark everything else (follows the phone); bottom dock with five
sections; settings save the moment they change.
"""

from __future__ import annotations

# 24 x 24 stroke icons (round caps), drawn for this page.
ICON_PATHS = {
    "now": '<path d="M3 14h3a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-7a9 9 0 0 1 18 0v7a2 2 0 0 1-2 2h-1a2 2 0 0 1-2-2v-3a2 2 0 0 1 2-2h3"/>',
    "listening": '<path d="M3 3v18h18"/><path d="M8 17v-4"/><path d="M13 17V7"/><path d="M18 17v-7"/>',
    "settings": '<path d="M4 21v-7M4 10V3M12 21v-9M12 8V3M20 21v-5M20 12V3M1 14h6M9 8h6M17 16h6"/>',
    "connections": '<path d="M5 12.55a11 11 0 0 1 14.08 0"/><path d="M1.42 9a16 16 0 0 1 21.16 0"/><path d="M8.53 16.11a6 6 0 0 1 6.95 0"/><path d="M12 20h.01"/>',
    "system": '<rect x="4" y="4" width="16" height="16" rx="2.5"/><rect x="9" y="9" width="6" height="6" rx="1"/><path d="M9 1.5v2.5M15 1.5v2.5M9 20v2.5M15 20v2.5M20 9h2.5M20 15h2.5M1.5 9H4M1.5 15H4"/>',
    "back30": '<path d="M3.5 12a8.5 8.5 0 1 0 2.6-6.1L3.5 8.5"/><path d="M3.5 3.5v5h5"/>',
    "fwd30": '<path d="M20.5 12a8.5 8.5 0 1 1-2.6-6.1l2.6 2.6"/><path d="M20.5 3.5v5h-5"/>',
    "vol-low": '<path d="M11 5 6 9H2.5v6H6l5 4V5z"/>',
    "vol-high": '<path d="M11 5 6 9H2.5v6H6l5 4V5z"/><path d="M15.5 8.5a5 5 0 0 1 0 7"/><path d="M19 5a10 10 0 0 1 0 14"/>',
    "moon": '<path d="M20.5 14.5A8.5 8.5 0 1 1 9.5 3.5a7 7 0 0 0 11 11z"/>',
    "heat": '<path d="M14 14.5V5a2.5 2.5 0 0 0-5 0v9.5a4.5 4.5 0 1 0 5 0z"/><path d="M11.5 9v8"/>',
    "speaker": '<rect x="5" y="2.5" width="14" height="19" rx="2.5"/><circle cx="12" cy="14.5" r="3.5"/><path d="M12 6.5h.01"/>',
    "headphones": '<path d="M3 14h3a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-7a9 9 0 0 1 18 0v7a2 2 0 0 1-2 2h-1a2 2 0 0 1-2-2v-3a2 2 0 0 1 2-2h3"/>',
    "user": '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
    "wifi": '<path d="M5 12.55a11 11 0 0 1 14.08 0"/><path d="M1.42 9a16 16 0 0 1 21.16 0"/><path d="M8.53 16.11a6 6 0 0 1 6.95 0"/><path d="M12 20h.01"/>',
    "server": '<rect x="3" y="3.5" width="18" height="7" rx="2"/><rect x="3" y="13.5" width="18" height="7" rx="2"/><path d="M7 7h.01M7 17h.01"/>',
    "bluetooth": '<path d="m7 7 10 10-5 5V2l5 5L7 17"/>',
    "battery": '<rect x="2" y="7" width="17" height="10" rx="2.5"/><path d="M22 11v2"/>',
    "home": '<path d="M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z"/>',
    "speed": '<path d="M12 14l4-4"/><path d="M3.3 17a9.5 9.5 0 1 1 17.4 0"/>',
    "stack": '<path d="m12 3 9 5-9 5-9-5 9-5z"/><path d="m3 13 9 5 9-5"/>',
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "sort": '<path d="M3 6h13M3 12h9M3 18h5"/><path d="M18 9v12M15 18l3 3 3-3"/>',
    "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
    "screen": '<rect x="2.5" y="4" width="19" height="13" rx="2"/><path d="M8 21h8M12 17v4"/>',
    "click": '<circle cx="12" cy="12" r="8.5"/><path d="M12 7v5"/>',
    "voice": '<path d="M12 2.5a3 3 0 0 0-3 3v6a3 3 0 0 0 6 0v-6a3 3 0 0 0-3-3z"/><path d="M19 10.5v1a7 7 0 0 1-14 0v-1M12 18.5V22"/>',
    "podcast": '<circle cx="12" cy="11" r="2"/><path d="M8.5 15.5a5 5 0 1 1 7 0"/><path d="M5.6 18.4a9 9 0 1 1 12.8 0"/><path d="M12 13v8"/>',
    "download": '<path d="M12 3v12M7 10l5 5 5-5M5 21h14"/>',
    "power": '<path d="M12 2.5v9"/><path d="M18.4 6.6a9 9 0 1 1-12.8 0"/>',
    "reset": '<path d="M3 6h18M8 6V4h8v2M19 6l-1 14H6L5 6"/>',
    "disk": '<ellipse cx="12" cy="5.5" rx="8" ry="3"/><path d="M4 5.5v13c0 1.7 3.6 3 8 3s8-1.3 8-3v-13"/><path d="M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/>',
    "globe": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18"/><path d="M12 3a14 14 0 0 1 0 18a14 14 0 0 1 0-18z"/>',
    "chip": '<rect x="4" y="4" width="16" height="16" rx="2.5"/><rect x="9" y="9" width="6" height="6" rx="1"/><path d="M9 1.5v2.5M15 1.5v2.5M9 20v2.5M15 20v2.5M20 9h2.5M20 15h2.5M1.5 9H4M1.5 15H4"/>',
    "chevron": '<path d="m6 9 6 6 6-6"/>',
    "book": '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20V2.5H6.5A2.5 2.5 0 0 0 4 5v14.5z"/><path d="M4 19.5A2.5 2.5 0 0 0 6.5 22H20v-5"/>',
    "close": '<path d="M18 6 6 18M6 6l12 12"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "share": '<path d="M12 3v12"/><path d="m7 8 5-5 5 5"/><path d="M5 12v7a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-7"/>',
}

# Little stars left and right of the cover, lit while the night timer runs: (left %, top %, size px)
NIGHT_SKY = '<div class="night-sky">' + "".join(
    f'<i style="left:{x}%;top:{y}%;width:{size}px;height:{size}px;animation-delay:-{index * 0.7:.1f}s"></i>'
    for index, (x, y, size) in enumerate((
        (4, 6, 15), (9, 18, 9), (3, 30, 12), (8, 42, 8), (91, 5, 12), (88, 15, 8), (93, 26, 14), (22, 1.5, 8), (74, 1.2, 9),
    ))
) + "</div>"

FILLED_ICONS = {
    "play": '<path d="M8 5.2v13.6a1 1 0 0 0 1.53.85l10.9-6.8a1 1 0 0 0 0-1.7L9.53 4.35A1 1 0 0 0 8 5.2z"/>',
    "pause": '<rect x="6" y="4.5" width="4.2" height="15" rx="1.3"/><rect x="13.8" y="4.5" width="4.2" height="15" rx="1.3"/>',
}


def icon(name: str, css_class: str = "icon") -> str:
    if name in FILLED_ICONS:
        return (
            f'<svg class="{css_class}" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" '
            f'data-icon="{name}">{FILLED_ICONS[name]}</svg>'
        )
    return (
        f'<svg class="{css_class}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICON_PATHS[name]}</svg>'
    )


STYLES = r"""
:root {
  color-scheme: light dark;
  --bg: #f4f1f9;
  --bg-elev: #ffffff;
  --bg-sunken: #ebe6f3;
  --text: #19131f;
  --text-2: #5d5470;
  --text-3: #6e6582;
  --line: rgba(45, 20, 80, 0.10);
  --purple: #7c4db8;
  --purple-deep: #4a2878;
  --purple-ink: #5d33a0;
  --purple-soft: rgba(124, 77, 184, 0.12);
  --yellow: #f7c928;
  --yellow-ink: #2a1f00;
  --ok: #1d9a68;
  --warn: #c98a00;
  --bad: #d2443a;
  --bad-soft: rgba(210, 68, 58, 0.12);
  --shadow-s: 0 1px 2px rgba(35, 15, 70, 0.06);
  --shadow-m: 0 1px 2px rgba(35, 15, 70, 0.05), 0 10px 30px rgba(35, 15, 70, 0.08);
  --glass: rgba(255, 255, 255, 0.74);
  --glass-line: rgba(45, 20, 80, 0.08);
  --r-xl: 28px;
  --r-l: 20px;
  --r-m: 14px;
  --r-s: 10px;
  --ease: cubic-bezier(.2, .8, .2, 1);
  --bounce: cubic-bezier(.3, 1.45, .5, 1);
  --font: -apple-system, BlinkMacSystemFont, "SF Pro Text", "Inter", "Segoe UI", Roboto, "Helvetica Neue", system-ui, sans-serif;
  --font-display: -apple-system, BlinkMacSystemFont, "SF Pro Display", "Inter", "Segoe UI", Roboto, system-ui, sans-serif;
  --safe-top: env(safe-area-inset-top, 0px);
  --safe-bottom: env(safe-area-inset-bottom, 0px);
  --dock-h: 63px;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #0e0916;
    --bg-elev: #19122a;
    --bg-sunken: #130d20;
    --text: #f3eefb;
    --text-2: #b6a9ca;
    --text-3: #9a8eb1;
    --line: rgba(255, 255, 255, 0.075);
    --purple: #a77bf3;
    --purple-ink: #c8a8ff;
    --purple-soft: rgba(167, 123, 243, 0.16);
    --bad: #ff6b5e;
    --bad-soft: rgba(255, 107, 94, 0.14);
    --ok: #3fd39a;
    --shadow-s: none;
    --shadow-m: 0 0 0 1px rgba(255, 255, 255, 0.04), 0 12px 32px rgba(0, 0, 0, 0.35);
    --glass: rgba(26, 18, 40, 0.72);
    --glass-line: rgba(255, 255, 255, 0.08);
  }
}
* { box-sizing: border-box; }
[hidden] { display: none !important; }
html { -webkit-text-size-adjust: 100%; text-size-adjust: 100%; }
/* The page itself never scrolls, only .page inside it: on an iPhone the bars that are fixed to a
   scrolling page can come loose and wander up with it. */
html { height: 100%; overflow: hidden; background: var(--bg); }
body {
  margin: 0;
  position: fixed; inset: 0;
  background: var(--bg);
  color: var(--text);
  font: 16px/1.45 var(--font);
  -webkit-font-smoothing: antialiased;
  -webkit-tap-highlight-color: transparent;
  overflow: hidden;
}
.page { position: absolute; inset: 0; overflow-x: hidden; overflow-y: auto; overscroll-behavior-y: contain; }
button, input, select { font: inherit; color: inherit; }
button { cursor: pointer; }
a { color: var(--purple-ink); }
code {
  font: 0.88em ui-monospace, "SF Mono", Menlo, monospace;
  background: var(--bg-sunken);
  border-radius: 6px;
  padding: 1px 6px;
  overflow-wrap: anywhere;
}
.sr-only {
  position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px;
  overflow: hidden; clip: rect(0, 0, 0, 0); white-space: nowrap; border: 0;
}
.icon { width: 22px; height: 22px; flex: none; }
:focus-visible { outline: 3px solid var(--yellow); outline-offset: 2px; border-radius: 10px; }

/* ---------- top bar ---------- */
.topbar {
  position: sticky; top: 0; z-index: 20;
  padding: calc(var(--safe-top) + 10px) 20px 10px;
  display: flex; align-items: center; gap: 12px;
  background: color-mix(in srgb, var(--bg) 82%, transparent);
  -webkit-backdrop-filter: saturate(180%) blur(20px);
  backdrop-filter: saturate(180%) blur(20px);
  transition: box-shadow .2s var(--ease);
}
.topbar.is-scrolled { box-shadow: 0 1px 0 var(--line); }
.app-brand { display: flex; align-items: center; gap: 10px; min-width: 0; flex: 1; }
.app-logo { display: block; flex: none; line-height: 0; }
.app-logo img { height: 38px; width: auto; display: block; }
.pro-badge { display: inline-flex; align-items: center; height: 22px; padding: 0 9px; border-radius: 999px; background: var(--yellow); color: #2E1946; font-size: 12px; font-weight: 800; letter-spacing: .04em; }
.device-name { font-size: 13px; font-weight: 600; color: var(--text-3); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.status-pills { display: flex; gap: 6px; flex: none; }
.pill {
  display: inline-flex; align-items: center; gap: 5px;
  height: 28px; padding: 0 10px;
  border-radius: 999px;
  background: var(--bg-elev);
  box-shadow: var(--shadow-s), inset 0 0 0 1px var(--line);
  font-size: 13px; font-weight: 600; font-variant-numeric: tabular-nums;
  color: var(--text-2);
}
.pill .icon { width: 16px; height: 16px; }
.pill .dot { width: 8px; height: 8px; border-radius: 50%; background: var(--ok); box-shadow: 0 0 0 3px color-mix(in srgb, var(--ok) 22%, transparent); }
.pill.is-bad .dot { background: var(--bad); box-shadow: 0 0 0 3px var(--bad-soft); }
.battery-glyph { position: relative; width: 24px; height: 12px; border-radius: 3.5px; border: 1.6px solid currentColor; opacity: .9; }
.battery-glyph::after { content: ""; position: absolute; right: -4px; top: 3px; width: 2px; height: 4px; border-radius: 0 2px 2px 0; background: currentColor; }
.battery-glyph i { position: absolute; left: 1.5px; top: 1.5px; bottom: 1.5px; border-radius: 1.5px; background: currentColor; width: calc((100% - 3px) * var(--level, .5)); }
.pill.is-low { color: var(--bad); }
.pill.is-charging { color: var(--ok); }

/* ---------- layout ---------- */
main.app-main {
  width: min(100%, 600px);
  margin: 0 auto;
  padding: 4px 16px calc(var(--dock-h) + var(--safe-bottom) + 92px);
}
/* a new page: its blocks arrive one after the other, all within a third of a second */
.tab-panel > * { animation: panel-in .3s var(--ease) both; }
.tab-panel > :nth-child(2) { animation-delay: 30ms; }
.tab-panel > :nth-child(3) { animation-delay: 60ms; }
.tab-panel > :nth-child(4) { animation-delay: 90ms; }
.tab-panel > :nth-child(n+5) { animation-delay: 120ms; }
.tab-panel.is-flying > .stage { animation: none; }
.tab-panel[hidden] { display: none; }
@keyframes panel-in { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }
.page-title {
  margin: 10px 4px 18px;
  font: 700 32px/1.1 var(--font-display);
  letter-spacing: -0.025em;
}
.section-label {
  margin: 26px 16px 8px;
  font-size: 13px; font-weight: 600; letter-spacing: .02em;
  text-transform: uppercase;
  color: var(--text-3);
}
.section-foot { margin: 8px 16px 0; font-size: 13px; color: var(--text-3); }
.notice {
  display: flex; gap: 12px; align-items: flex-start;
  margin: 8px 0 14px; padding: 14px 16px;
  border-radius: var(--r-m);
  background: var(--purple-soft); color: var(--text);
  font-size: 15px;
}
/* ---------- problems: what is wrong and what helps ---------- */
.problems:empty, body:not([data-tab="overview"]) .problems { display: none; }
.problem .chev { color: var(--text-3); transition: transform .25s var(--ease); }
.problem[open] .chev { transform: rotate(180deg); }
.problems { display: grid; gap: 10px; margin-bottom: 14px; }
.problem { background: var(--bg-elev); border-radius: var(--r-l); box-shadow: inset 0 0 0 2px var(--bad), var(--shadow-m); overflow: hidden; }
.problem.mild { box-shadow: inset 0 0 0 1px var(--line), var(--shadow-m); }
.problem summary { display: flex; align-items: center; gap: 12px; padding: 12px 16px; min-height: 56px; cursor: pointer; list-style: none; }
.problem summary::-webkit-details-marker { display: none; }
.problem summary img { width: 58px; height: auto; flex: none; }
.problem-title { flex: 1; min-width: 0; }
.problem-title strong { display: block; font-size: 16px; line-height: 1.3; }
.problem-title small { font-size: 13px; color: var(--text-3); }
.problem-body { padding: 0 16px 16px; font-size: 15px; line-height: 1.45; }
.problem-body p { margin: 0; }
.problem-body h4 { margin: 14px 0 4px; font-size: 13.5px; color: var(--text-3); font-weight: 600; }
.problem-body ol { margin: 0; padding-left: 20px; display: grid; gap: 6px; }
.problem-body code { display: block; font-size: 12.5px; overflow-wrap: anywhere; background: var(--bg-sunken); border-radius: var(--r-s); padding: 8px 10px; user-select: all; -webkit-user-select: all; }
.notice.error { background: var(--bad-soft); }
.notice > div { flex: 1; overflow-wrap: anywhere; }
.notice button { border: 0; background: none; padding: 2px; color: var(--text-3); }

/* ---------- now playing stage ---------- */
.stage {
  position: relative; isolation: isolate;
  border-radius: var(--r-xl);
  padding: 26px 22px 22px;
  color: #fff;
  background: radial-gradient(120% 80% at 50% 0%, #4a2878 0%, #26143f 55%, #150c24 100%);
  box-shadow: 0 24px 60px rgba(40, 14, 80, .35);
  text-align: center;
}
.stage-bg { position: absolute; inset: 0; z-index: -2; overflow: hidden; border-radius: inherit; }
.stage-backdrop {
  position: absolute; inset: -40px;
  background-position: center; background-size: cover;
  filter: blur(40px) saturate(160%);
  opacity: 0; transform: scale(1.15);
  transition: opacity .8s var(--ease);
}
.stage-backdrop.is-visible { opacity: .75; }
.stage[data-playing="1"] .stage-backdrop.is-visible { animation: drift 16s ease-in-out infinite alternate; }
@keyframes drift { from { transform: scale(1.15); } to { transform: scale(1.3) rotate(5deg); } }
.night-sky { position: absolute; inset: 0; opacity: 0; transition: opacity .8s var(--ease); }
.night-sky i {
  position: absolute; background: #ffe9a3;
  clip-path: polygon(50% 0, 61% 39%, 100% 50%, 61% 61%, 50% 100%, 39% 61%, 0 50%, 39% 39%);
  animation: twinkle 3.2s ease-in-out infinite; animation-play-state: paused;
}
.stage[data-night="1"] .night-sky { opacity: 1; z-index: 1; }
.stage[data-night="1"] .night-sky i { animation-play-state: running; }
@keyframes twinkle { 50% { opacity: .25; transform: scale(.7); } }
.stage::after {
  content: ""; position: absolute; inset: 0; z-index: -1; border-radius: inherit;
  background: linear-gradient(180deg, rgba(14, 6, 26, .10) 0%, rgba(14, 6, 26, .55) 55%, rgba(14, 6, 26, .82) 100%);
}
.cover-wrap { position: relative; width: min(68vw, 270px); margin: 4px auto 22px; }
.cover {
  position: relative;
  width: 100%; aspect-ratio: 1;
  border-radius: 18px; overflow: hidden;
  background: rgba(255, 255, 255, .06);
  box-shadow: 0 22px 50px rgba(0, 0, 0, .45), 0 0 0 1px rgba(255, 255, 255, .08) inset;
  transition: transform .5s var(--bounce);
}
.stage[data-playing="0"] .cover { transform: scale(.92); }
.cover img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; opacity: 0; transition: opacity .5s var(--ease); }
.cover img.is-loaded { opacity: 1; }
.cover-fallback { position: absolute; inset: 0; display: grid; place-items: center; }
.cover-fallback img { position: static; width: 82%; height: auto; opacity: 1; filter: drop-shadow(0 10px 18px rgba(0, 0, 0, .35)); }
.stage[data-has-session="1"] .franz-idle, .stage[data-has-session="0"] .franz-play { display: none; }
.cover-fallback img.franz-idle { width: 100%; height: 100%; object-fit: cover; filter: none; }
/* nothing playing: the stage takes the colour of the standby animation, so Franz floats freely */
.stage[data-has-session="0"] { background: #410D50; }
.stage[data-has-session="0"]::after { background: none; }
.stage[data-has-session="0"] .cover { background: #410D50; box-shadow: none; transform: none; }
.mini-art img.mini-franz { position: absolute; inset: 3px; width: calc(100% - 6px); height: auto; top: 50%; transform: translateY(-50%); }
.notice-franz { width: 54px; height: auto; flex: none; margin: -6px 0 -6px -4px; }
.empty-franz { width: 150px; height: auto; display: block; margin: 0 auto 6px; }
/* Franz sits on the corner of the cover and listens along */
.buddy {
  position: absolute; z-index: 6; right: -34px; bottom: -20px; width: 104px; padding: 0; border: 0; background: none;
  opacity: 0; transform: scale(.3) translateY(20px); transform-origin: 50% 90%; visibility: hidden;
  transition: opacity .2s, transform .45s var(--bounce), visibility 0s .45s;
}
.stage.has-cover[data-has-session="1"] .buddy { opacity: 1; transform: none; visibility: visible; transition-delay: .12s, .12s, 0s; }
.buddy-body { display: block; transform-origin: 50% 92%; }
.buddy img { display: block; width: 100%; height: auto; }
.stage[data-playing="1"] .buddy-body { animation: bob 1.7s ease-in-out infinite; }
.stage[data-night="1"] .buddy-body, .stage[data-asleep="1"] .buddy-body { animation: breathe 4.5s ease-in-out infinite; }
@keyframes bob { 0%, 100% { transform: rotate(-5deg); } 25%, 75% { transform: translateY(-4px); } 50% { transform: rotate(5deg); } }
@keyframes breathe { 50% { transform: scale(1.03, .96); } }
.buddy-z { position: absolute; right: 26px; top: -2px; display: none; color: #fff; font: 700 17px/1 var(--font-display); }
.stage[data-night="1"] .buddy-z, .stage[data-asleep="1"] .buddy-z { display: block; }
/* deep sleep: the display is off, so Franz snores a little louder and the cover rests in the dark */
.stage[data-asleep="1"] .buddy-z { font-size: 24px; }
.stage[data-asleep="1"] .buddy-z i + i { font-size: 18px; }
.cover img[data-cover] { transition: opacity .5s var(--ease), filter .6s var(--ease); }
.stage[data-asleep="1"] .cover img[data-cover] { filter: brightness(.62) saturate(.8); }
.buddy-z i { position: absolute; font-style: normal; opacity: 0; animation: snooze 4.5s ease-out infinite; }
.buddy-z i + i { animation-delay: 2.2s; font-size: 13px; }
@keyframes snooze { 15% { opacity: .95; } 80%, 100% { opacity: 0; transform: translate(-10px, -34px) scale(1.25); } }
.note { position: absolute; z-index: 3; pointer-events: none; color: var(--yellow); font: 700 24px/1 var(--font-display); }
.eyebrow {
  margin: 0 0 6px;
  font-size: 12px; font-weight: 700; letter-spacing: .09em; text-transform: uppercase;
  color: var(--yellow);
  min-height: 1em;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.chapter-open {
  display: inline-flex; align-items: center; justify-content: center; gap: 4px; max-width: 100%;
  min-height: 44px; margin: -14px 0 -8px; padding: 0 10px; border: 0; border-radius: 12px; background: none; font-family: inherit;
}
.chapter-open span { min-width: 0; overflow: hidden; text-overflow: ellipsis; }
.chapter-open .chapter-left { flex: none; font-variant-numeric: tabular-nums; }
.chapter-left[hidden] { display: none; }
.chapter-left::before { content: "\00b7"; margin: 0 3px 0 1px; }
.chapter-open .icon { width: 16px; height: 16px; flex: none; transition: transform .25s var(--ease); }
.chapter-open:active .icon { transform: translateY(3px); }
.chapter-open:disabled .icon { display: none; }

/* ---------- chapters ---------- */
.sheet {
  width: min(100%, 560px); max-width: none; max-height: min(78dvh, 720px); margin: auto auto 0; padding: 0;
  border: 0; border-radius: var(--r-xl) var(--r-xl) 0 0; background: var(--bg-elev); color: var(--text); overflow: hidden;
}
.sheet[open] { display: flex; flex-direction: column; }
.sheet::backdrop { background: rgba(14, 9, 22, .55); }
.sheet-head { display: flex; align-items: center; justify-content: space-between; padding: 18px 16px 12px 20px; border-bottom: 1px solid var(--line); }
.sheet-head h2 { margin: 0; font: 700 22px/1.2 var(--font-display); }
.chapter-list { margin: 0; padding: 8px 8px calc(16px + var(--safe-bottom)); list-style: none; overflow-y: auto; overscroll-behavior: contain; }
.chapter-list button {
  width: 100%; min-height: 52px; padding: 8px 12px; display: flex; align-items: center; gap: 12px; text-align: left;
  border: 0; border-radius: var(--r-m); background: none; color: var(--text); font: 500 16px/1.3 var(--font);
  transition: background .25s var(--ease), transform .12s;
}
.chapter-list button:active { transform: scale(.985); background: var(--bg-sunken); }
.chapter-list .number { width: 28px; flex: none; text-align: center; color: var(--text-3); font-variant-numeric: tabular-nums; }
.chapter-list .name { flex: 1; min-width: 0; overflow-wrap: anywhere; }
.chapter-list .length { flex: none; font-size: 14px; color: var(--text-3); font-variant-numeric: tabular-nums; }
.chapter-list .is-now button { background: var(--purple-soft); font-weight: 700; }
.wave { display: inline-flex; align-items: flex-end; gap: 2px; height: 16px; }
.wave i { width: 4px; height: 100%; border-radius: 2px; background: var(--purple); transform: scaleY(.3); transform-origin: bottom; }
.wave.is-playing i { animation: wave .9s ease-in-out infinite alternate; }
.wave i:nth-child(2) { animation-delay: -.35s !important; }
.wave i:nth-child(3) { animation-delay: -.6s !important; }
@keyframes wave { to { transform: scaleY(1); } }

/* ---------- books ---------- */
.book-open {
  width: 100%; margin-top: 16px; padding: 12px 16px; min-height: 60px; display: flex; align-items: center; gap: 12px; text-align: left;
  border: 0; border-radius: var(--r-l); background: var(--bg-elev); color: var(--text); box-shadow: var(--shadow-m); font-family: inherit;
  transition: transform .15s var(--ease);
}
.book-open:active { transform: scale(.98); }
.book-open .row-text { flex: 1; min-width: 0; }
/* the books that were begun, right on the start page */
.recent { margin-top: 16px; border-radius: var(--r-l); background: var(--bg-elev); box-shadow: var(--shadow-m); overflow: hidden; }
.recent .book-open { margin: 0; background: none; box-shadow: none; }
.recent-all { font-size: 14px; font-weight: 600; color: var(--purple-ink); white-space: nowrap; margin-right: -6px; }
.recent-all[hidden] { display: none; }
.recent-row { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; padding: 2px 16px 16px; }
.recent-row[hidden] { display: none; }
.recent-book { min-width: 0; padding: 0; border: 0; background: none; color: var(--text); font-family: inherit; text-align: left; transition: transform .15s var(--ease); display: flex; flex-direction: column; }
.recent-book:active { transform: scale(.95); }
.recent-book .book-art { width: 100%; height: auto; aspect-ratio: 1; border-radius: 12px; }
.recent-book .book-art img:first-child { width: 70%; }
.recent-book .meter { height: 4px; }
.recent-book .meter i { background: var(--yellow); }
.recent-book strong { margin-top: 6px; font-size: 13px; line-height: 1.3; font-weight: 600; overflow: hidden; display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; overflow-wrap: anywhere; }
.book-open strong { display: block; font-size: 16px; font-weight: 600; }
.book-open small { display: block; font-size: 14px; color: var(--text-3); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.book-open small[hidden] { display: none; }
.book-open > .icon { width: 18px; height: 18px; color: var(--text-3); transform: rotate(-90deg); }
.sheet-back { width: 44px; height: 44px; margin: -6px 2px -6px -12px; flex: none; display: grid; place-items: center; border: 0; border-radius: 12px; background: none; color: var(--purple-ink); }
.sheet-back .icon { width: 24px; height: 24px; transform: rotate(90deg); }
#books-title { flex: 1; min-width: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; padding-right: 12px; }
.folder .book-head > .icon { width: 18px; height: 18px; flex: none; color: var(--text-3); transform: rotate(-90deg); }
.folder .book-art { overflow: visible; margin-top: 8px; background: none; }
.folder .book-art::before, .folder .book-art::after { content: ""; position: absolute; border-radius: 10px; background: var(--purple); height: 20px; }
.folder .book-art::before { left: 10px; right: 10px; top: -8px; opacity: .35; }
.folder .book-art::after { left: 5px; right: 5px; top: -4px; opacity: .65; }
.folder .book-art img { z-index: 1; }
.folder .book-art img:first-child { width: 60px; height: 60px; padding: 8px; border-radius: 12px; background: #2c1650; object-fit: contain; }
.folder .book-art .book-cover { border-radius: 12px; z-index: 2; }
.sheet.tall { height: min(88dvh, 860px); max-height: none; }
.book-search { padding: 12px 16px 8px; }
.book-list { flex: 1; min-height: 0; overflow-y: auto; overscroll-behavior: contain; padding: 0 8px calc(16px + var(--safe-bottom)); }
.book-list h3 { margin: 16px 12px 6px; font-size: 14px; font-weight: 600; color: var(--text-3); }
.book { border-radius: var(--r-m); transition: background .25s var(--ease); }
.book.is-open { background: var(--purple-soft); }
.book-head {
  width: 100%; min-height: 76px; padding: 8px 12px; display: flex; align-items: center; gap: 14px; text-align: left;
  border: 0; border-radius: var(--r-m); background: none; color: var(--text); font-family: inherit; transition: transform .12s;
}
.book-head:active { transform: scale(.985); }
.book-art { position: relative; width: 60px; height: 60px; flex: none; border-radius: 12px; overflow: hidden; background: #2c1650; display: grid; place-items: center; }
.book-art img { width: 42px; height: auto; }
.book-art .book-cover { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; opacity: 0; transition: opacity .3s; }
.book-art .book-cover.is-loaded { opacity: 1; }
.book-text { flex: 1; min-width: 0; }
.book-text strong { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; font-size: 16px; font-weight: 600; line-height: 1.3; overflow-wrap: anywhere; }
.book-text > span:not(.meter) { display: block; font-size: 14px; color: var(--text-3); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.book-text small { display: block; font-size: 13px; font-weight: 600; color: var(--purple-ink); }
.book-text small:empty { display: none; }
.book-text .meter { display: block; height: 4px; margin-top: 5px; }
.book-choice { display: flex; gap: 10px; padding: 4px 12px 12px; overflow: hidden; }
.book-choice .btn { flex: 1; padding: 0 10px; }
.book-none { margin: 40px 20px; text-align: center; color: var(--text-2); }

/* ---------- music from Music Assistant ---------- */
.music {
  display: grid; grid-template-columns: 84px minmax(0, 1fr) auto; align-items: center; gap: 4px 12px;
  margin-bottom: 14px; padding: 12px 16px 6px 10px; border-radius: var(--r-xl); color: #fff;
  background: linear-gradient(135deg, #5d33a0, #2c1650); box-shadow: var(--shadow-m);
}
.music.hidden { display: none; }
.music-franz { position: relative; display: block; }
.music-franz img { display: block; width: 84px; height: auto; transform-origin: 50% 100%; }
.music[data-playing="1"] .music-franz img { animation: sway 1.1s ease-in-out infinite alternate; }
@keyframes sway { from { transform: rotate(-4deg); } to { transform: rotate(4deg) translateY(-3px); } }
.music-franz i { position: absolute; right: 2px; top: 14px; font: 700 18px/1 var(--font-display); color: var(--yellow); opacity: 0; }
.music[data-playing="1"] .music-franz i { animation: note 2.8s ease-out infinite; }
.music-franz i + i { right: 14px; animation-delay: 1.4s !important; }
@keyframes note { 15% { opacity: 1; } 75%, 100% { opacity: 0; transform: translate(12px, -26px) rotate(14deg); } }
.music-text small { display: block; font-size: 13px; color: rgba(255, 255, 255, .8); }
.music-text strong { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; font-size: 17px; line-height: 1.25; overflow-wrap: anywhere; }
.music-text span { display: block; font-size: 14px; color: rgba(255, 255, 255, .8); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.music { position: relative; isolation: isolate; overflow: hidden; }
.music-art { position: relative; display: block; width: 84px; }
.music-cover { display: none; }
.music-bg { position: absolute; inset: 0; z-index: -1; opacity: 0; transition: opacity .8s var(--ease); background-position: center; background-size: cover; filter: blur(40px) saturate(150%) brightness(.5); transform: scale(1.4); }
.music.has-cover .music-bg { opacity: .9; }
.music:not(.is-big).has-cover .music-cover { display: block; width: 72px; height: 72px; margin: 0 auto; object-fit: cover; border-radius: 12px; }
.music:not(.is-big).has-cover .music-franz { display: none; }
/* the music is what the page is about */
.music.is-big {
  grid-template-columns: minmax(0, 1fr); justify-items: center; gap: 0; padding: 26px 22px 16px; text-align: center;
  background: radial-gradient(120% 80% at 50% 0%, #6a3bb4 0%, #3a1d68 55%, #1c0f33 100%); box-shadow: 0 24px 60px rgba(40, 14, 80, .35);
}
.music.is-big .music-art { width: min(68vw, 270px); aspect-ratio: 1; margin: 4px auto 26px; display: grid; place-items: center; }
.music.is-big .music-franz { width: 82%; }
.music.is-big .music-franz img { width: 100%; filter: drop-shadow(0 14px 24px rgba(0, 0, 0, .35)); }
.music.is-big .music-franz i { font-size: 34px; right: -4px; top: 6px; }
.music.is-big .music-franz i + i { right: 26px; }
.music.is-big.has-cover .music-cover { display: block; position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; border-radius: 18px; box-shadow: 0 22px 50px rgba(0, 0, 0, .45); transition: transform .5s var(--bounce); }
.music.is-big.has-cover[data-playing="0"] .music-cover { transform: scale(.92); }
.music.is-big.has-cover .music-franz { position: absolute; right: -20px; bottom: -14px; width: 84px; }
.music.is-big.has-cover .music-franz i { font-size: 22px; }
.music.is-big .music-text { width: 100%; }
.music.is-big .music-text small { margin-bottom: 6px; font-size: 14px; font-weight: 600; color: var(--yellow); }
.music.is-big .music-text strong { font: 700 24px/1.2 var(--font-display); letter-spacing: -0.02em; }
.music.is-big .music-text span { margin-top: 6px; font-size: 16px; }
.music.is-big .play-button { width: 80px; height: 80px; margin: 22px 0 14px; }
.music.is-big .play-button .icon { width: 34px; height: 34px; }
.music.is-big .music-volume { width: 100%; padding: 0 4px; }
.tab-panel.is-flying > .music { animation: none; }
.book-rest { margin-top: 16px; padding: 10px 14px 10px 12px; display: flex; align-items: center; gap: 12px; border-radius: var(--r-l); background: var(--bg-elev); box-shadow: var(--shadow-m); }
.book-rest .book-art { width: 48px; height: 48px; }
.book-rest .row-text { flex: 1; min-width: 0; }
.book-rest small { display: block; font-size: 13px; color: var(--text-3); }
.book-rest strong { display: block; font-size: 15px; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.mini-art img[data-mini-music] { background: #3a1d68; }
.mini-art img.is-franz { inset: 3px; width: calc(100% - 6px); height: calc(100% - 6px); object-fit: contain; }
.play-button.small { width: 52px; height: 52px; }
.play-button.small .icon { width: 24px; height: 24px; }
.music-volume { grid-column: 1 / -1; display: flex; align-items: center; gap: 12px; min-height: 44px; padding-left: 8px; }
.music-volume .icon { width: 20px; height: 20px; flex: none; color: rgba(255, 255, 255, .8); }
.stage-title {
  margin: 0;
  font: 700 24px/1.2 var(--font-display);
  letter-spacing: -0.02em;
  text-wrap: balance;
  overflow-wrap: anywhere;
}
.stage-author { margin: 6px 0 0; color: rgba(255, 255, 255, .72); font-size: 16px; }
.stage-hint { margin: 10px auto 0; max-width: 30ch; color: rgba(255, 255, 255, .7); font-size: 15px; }
.progress { margin: 22px 2px 6px; }
.progress-track { position: relative; height: 6px; border-radius: 3px; background: rgba(255, 255, 255, .18); overflow: hidden; }
.progress-fill { position: absolute; inset: 0 auto 0 0; width: 0; border-radius: 3px; background: linear-gradient(90deg, #ffe07a, var(--yellow)); transition: width 1s linear; }
.scrub { position: relative; }
.scrub .progress-track { transition: transform .2s var(--ease); }
.scrub.is-held .progress-track { transform: scaleY(1.9); }
.scrub.is-held .progress-fill { transition: none; }
.scrub.is-jumping .progress-fill { transition: width .35s var(--ease); }
input[type="range"].scrubber {
  position: absolute; left: -15px; right: -15px; top: 50%; width: calc(100% + 30px); height: 44px; margin: -22px 0 0;
  background: none; -webkit-appearance: none; appearance: none; cursor: pointer;
}
.scrubber::-webkit-slider-runnable-track { height: 44px; background: none; }
.scrubber::-webkit-slider-thumb {
  -webkit-appearance: none; width: 30px; height: 44px; border: 0;
  background: radial-gradient(circle, #fff 0 6.5px, transparent 7.2px); transition: transform .2s var(--bounce);
  border-radius: 0; box-shadow: none;          /* iPhone gives the handle a shadow of its own: a grey box */
}
.scrubber:active::-webkit-slider-thumb { transform: scale(1.6); }
.scrubber::-moz-range-track { background: none; }
.scrubber::-moz-range-thumb { width: 30px; height: 44px; border: 0; border-radius: 0; background: radial-gradient(circle, #fff 0 6.5px, transparent 7.2px); }
.progress-times span { transition: transform .2s var(--ease), color .2s; transform-origin: left top; }
.scrub.is-held + .progress-times [data-time-elapsed] { transform: scale(1.45); color: #fff; font-weight: 700; }
.progress-times { display: flex; justify-content: space-between; margin-top: 8px; font-size: 12.5px; font-variant-numeric: tabular-nums; color: rgba(255, 255, 255, .66); }
.transport { display: flex; align-items: center; justify-content: center; gap: 26px; margin: 14px 0 18px; }
.transport form { margin: 0; }
.seek-button {
  position: relative; width: 56px; height: 56px; border: 0; border-radius: 50%;
  display: grid; place-items: center;
  background: rgba(255, 255, 255, .10); color: #fff;
  transition: transform .15s var(--ease), background .2s;
}
.seek-button .icon { width: 30px; height: 30px; stroke-width: 1.8; }
.seek-button b { position: absolute; font-size: 10px; font-weight: 800; top: 50%; left: 50%; transform: translate(-50%, -40%); }
.seek-button:active { transform: scale(.9); background: rgba(255, 255, 255, .18); }
.play-button {
  width: 80px; height: 80px; border: 0; border-radius: 50%;
  display: grid; place-items: center;
  background: var(--yellow); color: var(--yellow-ink);
  box-shadow: 0 10px 30px rgba(247, 201, 40, .38), inset 0 -3px 0 rgba(0, 0, 0, .12);
  transition: transform .15s var(--ease), box-shadow .2s;
}
.seek-float { position: absolute; left: 50%; top: 0; font-size: 15px; font-weight: 800; color: var(--yellow); pointer-events: none; }
.play-button .icon { width: 34px; height: 34px; }
.play-button [data-icon="play"] { transform: translateX(2px); }
.play-button:active { transform: scale(.93); }
.play-button:disabled { opacity: .7; }
.play-button.is-pending { animation: pulse 1s ease-in-out infinite; }
@keyframes pulse { 50% { box-shadow: 0 10px 40px rgba(247, 201, 40, .65); } }
.volume-form { display: flex; align-items: center; gap: 12px; margin: 0; padding: 0 4px; }
.volume-form .icon { width: 20px; height: 20px; color: rgba(255, 255, 255, .7); }
.volume-percent { min-width: 44px; text-align: right; font-size: 14px; font-weight: 700; font-variant-numeric: tabular-nums; color: rgba(255, 255, 255, .85); }
input[type="range"].volume-slider {
  --value: 50%;
  flex: 1; height: 28px; margin: 0; background: transparent;
  -webkit-appearance: none; appearance: none;
}
.volume-slider::-webkit-slider-runnable-track {
  height: 6px; border-radius: 3px;
  background: linear-gradient(90deg, #fff var(--value), rgba(255, 255, 255, .2) var(--value));
}
.volume-slider::-moz-range-track { height: 6px; border-radius: 3px; background: rgba(255, 255, 255, .2); }
.volume-slider::-moz-range-progress { height: 6px; border-radius: 3px; background: #fff; }
.volume-slider::-webkit-slider-thumb {
  -webkit-appearance: none; width: 24px; height: 24px; margin-top: -9px; border-radius: 50%;
  background: #fff; box-shadow: 0 2px 10px rgba(0, 0, 0, .35); border: 0;
}
.volume-slider::-moz-range-thumb { width: 24px; height: 24px; border-radius: 50%; background: #fff; border: 0; box-shadow: 0 2px 10px rgba(0, 0, 0, .35); }
.stage .hidden, .hidden { display: none !important; }

/* ---------- quick controls ---------- */
.quick { margin-top: 16px; }
.quick-part { padding: 14px 0; }
.quick-part:first-child { padding-top: 0; }
.quick-part:last-child { padding-bottom: 0; }
.quick-part + .quick-part { border-top: 1px solid var(--line); }
/* one line of choices; a light tile glides to the chosen one */
.quick .chips { position: relative; gap: 2px; padding: 3px; border-radius: 14px; background: var(--bg-sunken); }
.quick .chips:not(.is-many) { flex-wrap: nowrap; }
.quick .chip { position: relative; min-width: 0; min-height: 44px; padding: 0 6px; border-radius: 11px; background: none; white-space: nowrap; font-size: 14px; }
.quick .chip.is-active { box-shadow: none; }
.quick .chips .thumb { position: absolute; left: 0; top: 0; border-radius: 11px; background: var(--purple); width: var(--w, 0); height: var(--h, 0); transform: translate(var(--x, 0), var(--y, 0)); }
.quick .chips.is-ready .thumb { transition: transform .32s var(--bounce), width .28s var(--ease); }
.quick .chips.has-thumb .chip.is-active { background: none; }
/* ---------- how long today ---------- */
.limit-card { margin-bottom: 16px; }
.limit-head { display: flex; align-items: center; gap: 12px; min-height: 44px; }
.limit-head strong { flex: 1; font-size: 16px; font-weight: 600; }
.limit-head form { margin: 0; }
.limit-today { padding-top: 12px; }
.limit-card[data-on="0"] .limit-today { display: none; }
.limit-left { display: flex; align-items: baseline; gap: 8px; margin: 0 0 8px; font-variant-numeric: tabular-nums; }
.limit-left b { font-size: 22px; font-weight: 700; }
.limit-left span { font-size: 14px; color: var(--text-3); }
.limit-today .meter { height: 8px; margin: 0; border-radius: 4px; }
.limit-today .meter i { background: var(--yellow); transition: width .5s var(--ease); }
.limit-more { display: flex; gap: 8px; margin-top: 14px; }
.limit-more .chip { flex: 1; min-height: 44px; white-space: nowrap; }
.limit-help { margin: 12px 0 0; font-size: 13.5px; line-height: 1.4; color: var(--text-3); }
.limit-note { display: flex; align-items: center; gap: 12px; margin-top: 16px; }
.limit-note.hidden { display: none; }
.limit-note strong { display: block; font-size: 16px; font-weight: 600; }
.limit-note small { display: block; font-size: 14px; color: var(--text-3); }
.limit-note .row-text { flex: 1; min-width: 0; }
/* ---------- all well? one line, the details below it ---------- */
.health { margin-top: 16px; }
.health summary { display: flex; align-items: center; gap: 12px; min-height: 60px; padding: 10px 16px; border-radius: var(--r-l); background: var(--bg-elev); box-shadow: var(--shadow-m); cursor: pointer; list-style: none; }
.health summary::-webkit-details-marker { display: none; }
.health strong { display: block; font-size: 15px; font-weight: 600; }
.health small { display: block; font-size: 13px; color: var(--text-3); font-variant-numeric: tabular-nums; }
.health small:empty { display: none; }
.health summary .tile-icon { background: #1d8a5c; }
.health[data-ok="0"] summary .tile-icon { background: #d13b30; }
.health[data-ok="0"] summary .tile-icon .icon { display: none; }
.health[data-ok="0"] summary .tile-icon::after { content: "!"; font: 800 18px/1 var(--font-display); }
.health summary > .icon { width: 18px; height: 18px; flex: none; color: var(--text-3); transition: transform .25s var(--ease); }
.health[open]:not([data-closing]) summary > .icon { transform: rotate(180deg); }
.quick-card {
  background: var(--bg-elev); border-radius: var(--r-l);
  box-shadow: var(--shadow-m);
  padding: 14px 14px 14px 16px;
}
.quick-head { display: flex; align-items: center; gap: 10px; margin-bottom: 12px; }
.quick-head strong { font-size: 15px; font-weight: 600; flex: 1; }
.quick-head .meta { font-size: 13px; color: var(--purple-ink); font-weight: 600; font-variant-numeric: tabular-nums; }
.tile-icon {
  width: 30px; height: 30px; border-radius: 9px; flex: none;
  display: grid; place-items: center;
  background: var(--purple); color: #fff;
}
.tile-icon .icon { width: 18px; height: 18px; }
.tile-icon.yellow { background: var(--yellow); color: var(--yellow-ink); }
.tile-icon.green { background: #24a36f; }
.tile-icon.blue { background: #3a7bea; }
.tile-icon.grey { background: #8e88a0; }
.tile-icon.red { background: #e0473c; }
.tile-icon.night { background: #2c2350; color: var(--yellow); }
.chips { display: flex; flex-wrap: wrap; gap: 8px; }
.chip {
  flex: 1 1 auto; min-height: 40px; padding: 0 14px;
  display: inline-flex; align-items: center; justify-content: center; gap: 6px;
  border: 0; border-radius: 12px;
  background: var(--bg-sunken); color: var(--text);
  font-size: 14.5px; font-weight: 600;
  transition: background .2s var(--ease), color .2s, transform .12s;
}
.chip .icon { width: 17px; height: 17px; }
.chip:active { transform: scale(.96); }
.chip.is-active { background: var(--purple); color: #fff; box-shadow: 0 6px 16px color-mix(in srgb, var(--purple) 35%, transparent); }
.status-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; margin-top: 12px; }
.status-tile {
  background: var(--bg-elev); border-radius: var(--r-l); box-shadow: var(--shadow-m);
  padding: 14px; min-width: 0;
  display: flex; flex-direction: column; gap: 10px;
}
.status-tile .label { font-size: 13px; color: var(--text-3); font-weight: 600; }
.status-tile .value { font-size: 15px; font-weight: 600; line-height: 1.3; overflow-wrap: anywhere; }
.status-tile .value strong { font-weight: 600; }
.status-tile .ok, .ok { color: var(--ok); }
.status-tile .bad, .bad { color: var(--bad); }
.status-tile:last-child:nth-child(odd) { grid-column: 1 / -1; }
.status-tile .warn { color: var(--warn); }
.tile-note { margin-top: 6px; font-size: 13px; color: var(--text-3); font-variant-numeric: tabular-nums; }
.meter { height: 6px; margin-top: 8px; border-radius: 3px; background: var(--bg-sunken); overflow: hidden; }
.meter i { display: block; height: 100%; border-radius: 3px; background: var(--purple); transition: width .6s var(--ease); }

/* ---------- grouped lists (settings) ---------- */
.group {
  background: var(--bg-elev); border-radius: var(--r-l); box-shadow: var(--shadow-m);
  overflow: hidden;
}
.row {
  position: relative;
  display: flex; align-items: center; gap: 12px;
  min-height: 56px; padding: 11px 16px;
}
.group > :not(:first-child).row::before, .group > details:not(:first-child)::before, details > .row::before {
  content: ""; position: absolute; top: 0; left: 58px; right: 0; height: 1px; background: var(--line);
}
.row.stack { flex-direction: column; align-items: stretch; gap: 12px; }
.row.stack > .row-head { display: flex; align-items: center; gap: 12px; }
.row-text { flex: 1; min-width: 0; }
.row-title { font-size: 16px; font-weight: 500; line-height: 1.3; }
.row-sub { font-size: 13.5px; color: var(--text-3); margin-top: 2px; overflow-wrap: anywhere; }
.row form { margin: 0; }
.row-sub.ok { color: var(--ok); }
.row-sub.bad { color: var(--bad); }
.row-value { color: var(--text-3); font-size: 15px; text-align: right; }

/* switch */
.toggle-button {
  position: relative; flex: none;
  width: 51px; height: 31px; padding: 0; border: 0; border-radius: 999px;
  background: color-mix(in srgb, var(--text-3) 38%, transparent);
  transition: background .25s var(--ease);
}
.toggle-button::after {
  content: ""; position: absolute; top: 2px; left: 2px;
  width: 27px; height: 27px; border-radius: 50%;
  background: #fff; box-shadow: 0 3px 8px rgba(0, 0, 0, .18), 0 1px 1px rgba(0, 0, 0, .12);
  transition: transform .3s var(--bounce), width .2s var(--ease);
}
.toggle-button:active::after { width: 32px; }
.toggle-button.is-on:active::after { transform: translateX(15px); }
.toggle-button.is-on { background: var(--purple); }
.toggle-button.is-on::after { transform: translateX(20px); }

/* segmented control */
.segmented {
  display: flex; padding: 3px; gap: 2px;
  border-radius: 11px; background: var(--bg-sunken);
}
.segmented label { flex: 1; position: relative; margin: 0; }
.segmented input { position: absolute; opacity: 0; inset: 0; margin: 0; cursor: pointer; }
.segmented span {
  display: flex; align-items: center; justify-content: center;
  min-height: 34px; padding: 0 6px; border-radius: 8px;
  font-size: 14px; font-weight: 600; color: var(--text-2);
  text-align: center; line-height: 1.15;
  transition: background .2s var(--ease), color .2s, box-shadow .2s;
}
.segmented input:checked + span { background: var(--bg-elev); color: var(--purple-ink); box-shadow: 0 2px 8px rgba(30, 10, 60, .14); }
@media (prefers-color-scheme: dark) { .segmented input:checked + span { background: #2d2242; color: #fff; } }
/* with script: one light tile glides to the choice */
.segmented { position: relative; }
.segmented .thumb {
  position: absolute; left: 0; top: 3px; bottom: 3px; border-radius: 8px; background: var(--bg-elev);
  box-shadow: 0 2px 8px rgba(30, 10, 60, .14); width: var(--w, 0); transform: translateX(var(--x, 0));
}
.segmented.is-ready .thumb { transition: transform .28s var(--ease), width .25s var(--ease); }
.segmented.has-thumb input:checked + span { background: none; box-shadow: none; }
.segmented span { position: relative; }
@media (prefers-color-scheme: dark) { .segmented .thumb { background: #2d2242; } }
.segmented input:focus-visible + span { outline: 3px solid var(--yellow); }

select.select, input.field, .field {
  width: 100%; min-height: 44px; padding: 10px 12px;
  border: 1px solid var(--line); border-radius: 12px;
  background: var(--bg-sunken); color: var(--text);
  font-size: 16px;
  -webkit-appearance: none; appearance: none;
}
select.select {
  padding-right: 34px;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%238d84a0' stroke-width='2.4' stroke-linecap='round'%3E%3Cpath d='m6 9 6 6 6-6'/%3E%3C/svg%3E");
  background-repeat: no-repeat; background-position: right 10px center; background-size: 16px;
}
.select.compact { width: auto; min-width: 104px; min-height: 36px; padding: 6px 30px 6px 12px; font-size: 15px; font-weight: 600; color: var(--purple-ink); background-color: var(--purple-soft); border: 0; }
.field:focus, select.select:focus { outline: none; border-color: var(--purple); box-shadow: 0 0 0 3px var(--purple-soft); }
label.field-label { display: block; margin: 14px 0 6px; font-size: 13.5px; font-weight: 600; color: var(--text-2); }
.stepper { display: inline-flex; align-items: center; gap: 8px; }
.stepper input { width: 72px; text-align: center; font-weight: 600; }

/* buttons */
.btn {
  display: inline-flex; align-items: center; justify-content: center; gap: 8px;
  min-height: 48px; width: 100%; padding: 0 18px;
  border: 0; border-radius: 14px;
  background: var(--purple); color: #fff;
  font-size: 16px; font-weight: 600;
  transition: transform .12s var(--ease), filter .2s;
}
.btn:active { transform: scale(.98); filter: brightness(.95); }
.btn .icon { width: 19px; height: 19px; }
.btn.secondary { background: var(--purple-soft); color: var(--purple-ink); }
.btn.danger { background: var(--bad-soft); color: var(--bad); }
.btn.danger.solid { background: var(--bad); color: #fff; }
.btn.yellow { background: var(--yellow); color: var(--yellow-ink); }
.btn.small { width: auto; min-height: 36px; padding: 0 14px; border-radius: 10px; font-size: 14.5px; }
.btn-row { display: flex; gap: 10px; margin-top: 12px; }
.btn-row > * { flex: 1; }
.card-body { padding: 16px; }
.card-body p { margin: 0 0 12px; color: var(--text-2); font-size: 15px; }
.card-body p:last-child { margin-bottom: 0; }

/* disclosure */
details.disclosure > summary {
  list-style: none; cursor: pointer;
  display: flex; align-items: center; gap: 12px;
  min-height: 56px; padding: 11px 16px;
}
details.disclosure > summary::-webkit-details-marker { display: none; }
details.disclosure > summary .chev { margin-left: auto; color: var(--text-3); transition: transform .25s var(--ease); }
details.disclosure[open] > summary .chev { transform: rotate(180deg); }
details.disclosure { position: relative; }
.disclosure-body { padding: 0 16px 16px; }
.badge {
  display: inline-flex; align-items: center; height: 22px; padding: 0 8px;
  border-radius: 999px; font-size: 12px; font-weight: 700;
  background: var(--purple-soft); color: var(--purple-ink);
}
.badge.ok { background: color-mix(in srgb, var(--ok) 16%, transparent); color: var(--ok); }
.badge.bad { background: var(--bad-soft); color: var(--bad); }

/* confirmations */
.confirmation-panel {
  margin: 0 16px 16px; padding: 14px;
  border-radius: var(--r-m); background: var(--bg-sunken);
  animation: panel-in .25s var(--ease);
}
.confirmation-panel strong { display: block; margin-bottom: 4px; }
.confirmation-panel p { margin: 0 0 12px; color: var(--text-2); font-size: 14.5px; }
.confirmation-actions { display: flex; gap: 10px; }
.confirmation-actions > * { flex: 1; }
.confirmation-actions form { margin: 0; }
.confirmation-actions .btn { width: 100%; }

/* listening */
.listen-card { background: var(--bg-elev); border-radius: var(--r-l); box-shadow: var(--shadow-m); padding: 18px 18px 16px; margin-bottom: 14px; }
.listen-head { display: flex; align-items: center; gap: 12px; }
.avatar {
  width: 44px; height: 44px; border-radius: 50%; flex: none;
  display: grid; place-items: center;
  background: linear-gradient(145deg, #9b6cd6, #4a2878); color: var(--yellow);
  font: 700 19px/1 var(--font-display);
}
.listen-head h3 { margin: 0; font: 650 19px/1.2 var(--font-display); letter-spacing: -0.01em; }
.listen-head p { margin: 2px 0 0; font-size: 13.5px; color: var(--text-3); }
.listen-stats { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin: 16px 0 6px; }
.stat { background: var(--bg-sunken); border-radius: 14px; padding: 10px 12px; }
.stat b { display: block; white-space: nowrap; font: 700 20px/1.1 var(--font-display); font-variant-numeric: tabular-nums; letter-spacing: -0.01em; }
.stat span { font-size: 12px; color: var(--text-3); font-weight: 600; }
.bars { display: grid; grid-template-columns: repeat(7, 1fr); gap: 8px; align-items: end; height: 120px; margin: 40px 2px 4px; }
.bar { display: flex; flex-direction: column; align-items: center; gap: 6px; height: 100%; justify-content: flex-end; }
.bar i {
  display: block; width: 100%; max-width: 30px; min-height: 4px; border-radius: 7px;
  background: color-mix(in srgb, var(--purple) 55%, transparent);
  transform-origin: bottom; animation: grow .55s var(--bounce) both;
}
.bar.is-today i { background: var(--yellow); }
.bar { position: relative; cursor: pointer; }
.bar.is-picked i { background: var(--purple); }
.bar-value {
  position: absolute; z-index: 2; bottom: calc(100% + 2px); left: 50%; transform: translateX(-50%); white-space: nowrap;
  padding: 5px 10px; border-radius: 10px; background: var(--text); color: var(--bg); font-size: 13px; font-weight: 600; pointer-events: none;
}
.bar:nth-child(-n+2) .bar-value { left: 0; transform: none; }
.bar:nth-child(n+6) .bar-value { left: auto; right: 0; transform: none; }
.bar span { font-size: 11.5px; color: var(--text-3); font-weight: 600; }
.bar.is-today span { color: var(--text); }
@keyframes grow { from { transform: scaleY(0); } }
.top-books { list-style: none; margin: 14px 0 0; padding: 0; counter-reset: rank; }
.top-books li { display: flex; align-items: baseline; gap: 10px; padding: 9px 0; border-top: 1px solid var(--line); font-size: 15px; }
.top-books li::before { counter-increment: rank; content: counter(rank); width: 18px; font-weight: 700; color: var(--purple-ink); }
.top-books li span:first-child { flex: 1; min-width: 0; }
.top-books li span:last-child { color: var(--text-3); font-size: 13.5px; font-variant-numeric: tabular-nums; white-space: nowrap; }
.empty { text-align: center; padding: 36px 20px; color: var(--text-3); }
.empty .icon { width: 40px; height: 40px; color: var(--purple); margin-bottom: 8px; }

/* podcasts */
.podcast-row { display: flex; gap: 10px; align-items: flex-start; padding: 12px 16px; position: relative; }
.podcast-row + .podcast-row::before { content: ""; position: absolute; top: 0; left: 16px; right: 0; height: 1px; background: var(--line); }
.podcast-row > div { flex: 1; min-width: 0; }
.podcast-meta { margin-top: 6px; font-size: 13px; color: var(--text-3); overflow-wrap: anywhere; }
.icon-button {
  width: 44px; height: 44px; flex: none; border: 0; border-radius: 12px;
  display: grid; place-items: center; background: var(--bg-sunken); color: var(--text-3);
}
.icon-button .icon { width: 18px; height: 18px; }

/* system */
.version-hero { display: flex; align-items: center; gap: 14px; padding: 18px 16px; }
.version-hero img { width: 54px; height: 54px; border-radius: 13px; box-shadow: 0 6px 16px rgba(40, 14, 80, .3); }
.version-hero strong { display: block; font: 700 22px/1.1 var(--font-display); letter-spacing: -0.01em; }
.system-update-status { display: block; margin-top: 3px; font-size: 14px; color: var(--text-3); }
.update-clock { margin: 0 16px 16px; padding: 16px; display: grid; grid-template-columns: 96px minmax(0, 1fr); align-items: center; gap: 12px 16px; border-radius: var(--r-l); background: linear-gradient(135deg, #5d33a0, #2c1650); color: #fff; }
.update-clock img { width: 96px; height: auto; transform-origin: 50% 100%; animation: sway 1.4s ease-in-out infinite alternate; }
.update-clock small { display: block; font-size: 14px; color: rgba(255, 255, 255, .8); }
.update-clock strong { display: block; font: 700 38px/1.15 var(--font-display); letter-spacing: -0.02em; font-variant-numeric: tabular-nums; }
.update-clock .meter { grid-column: 1 / -1; margin: 0; height: 8px; border-radius: 4px; background: rgba(255, 255, 255, .2); }
.update-clock .meter i { border-radius: 4px; background: var(--yellow); transition: width 1s linear; }
.update-clock p { grid-column: 1 / -1; margin: 0; font-size: 14px; }
.system-update-description { margin: 0 16px 14px; font-size: 14px; color: var(--text-2); }
.update-action { padding: 0 16px; }
.update-action .btn { margin-bottom: 16px; }
.footer-note { margin: 32px 0 0; text-align: center; font-size: 13px; color: var(--text-3); }
.footer-note svg { width: 22px; height: auto; vertical-align: -6px; margin-right: 6px; }

/* ---------- tab bar: fixed across the full width (like VinylPilot) ---------- */
.dock {
  position: absolute; z-index: 40;
  left: 0; right: 0; bottom: 0;
  display: grid; grid-template-columns: repeat(5, 1fr);
  padding: 6px 8px calc(6px + var(--safe-bottom));
  background: var(--glass);
  -webkit-backdrop-filter: saturate(180%) blur(20px);
  backdrop-filter: saturate(180%) blur(20px);
  border-top: 1px solid var(--glass-line);
}
.dock-mark {
  position: absolute; top: -1px; left: 8px; width: calc((100% - 16px) / 5); height: 3px; pointer-events: none;
  transform: translateX(calc(var(--tab, 0) * 100%)); transition: transform .36s var(--bounce);
}
.dock-mark::after { content: ""; display: block; width: 28px; height: 3px; margin: 0 auto; border-radius: 0 0 3px 3px; background: var(--purple-ink); }
.tab-button {
  display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 3px;
  min-width: 0; min-height: 50px; border: 0; background: none; padding: 6px 2px;
  color: var(--text-3);
  font-size: 11px; font-weight: 600; letter-spacing: 0;
  border-radius: 12px;
  transition: color .2s var(--ease);
}
.tab-button .dock-icon { display: grid; place-items: center; }
.tab-button .icon { width: 24px; height: 24px; stroke-width: 1.8; }
.tab-button.is-active { color: var(--purple-ink); }
.tab-button.is-active .icon { stroke-width: 2.2; }
.tab-button span:last-child { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 100%; }
@media (min-width: 700px) {
  .dock { padding-left: calc(50% - 300px); padding-right: calc(50% - 300px); }
  .dock-mark { left: calc(50% - 300px); width: 120px; }
}

/* ---------- mini player ---------- */
.mini-player {
  position: absolute; z-index: 39;
  left: 50%; transform: translateX(-50%) translateY(0);
  bottom: calc(var(--safe-bottom) + var(--dock-h) + 10px);
  width: min(calc(100% - 28px), 500px);
  display: flex; align-items: center; gap: 12px;
  padding: 8px 8px 8px 8px;
  border-radius: 18px;
  background: rgba(30, 18, 48, .88); color: #fff;
  -webkit-backdrop-filter: saturate(180%) blur(20px);
  backdrop-filter: saturate(180%) blur(20px);
  box-shadow: 0 12px 30px rgba(20, 6, 40, .35);
  transition: opacity .25s var(--ease), transform .25s var(--ease);
}
.mini-player.is-hidden { opacity: 0; pointer-events: none; transform: translateX(-50%) translateY(12px); visibility: hidden; }
.mini-open { flex: 1; min-width: 0; display: flex; align-items: center; gap: 12px; border: 0; background: none; color: inherit; text-align: left; padding: 0; }
.mini-art { width: 42px; height: 42px; border-radius: 9px; flex: none; overflow: hidden; background: rgba(255, 255, 255, .08); position: relative; }
.mini-art img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }
.mini-text { min-width: 0; }
.mini-text strong, .mini-text span { display: block; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.mini-text strong { font-size: 14.5px; font-weight: 600; }
.mini-text span { font-size: 12.5px; color: rgba(255, 255, 255, .65); }
.mini-play { width: 42px; height: 42px; flex: none; border: 0; border-radius: 50%; display: grid; place-items: center; background: var(--yellow); color: var(--yellow-ink); }
.mini-play:active { transform: scale(.92); }
.mini-play { transition: transform .15s var(--ease); }
.mini-play .icon { width: 20px; height: 20px; }
.mini-play [data-icon="play"] { transform: translateX(1px); }

/* ---------- toast ---------- */
.toast {
  position: absolute; z-index: 60; left: 50%;
  top: calc(var(--safe-top) + 12px);
  transform: translate(-50%, -20px); opacity: 0; pointer-events: none;
  display: flex; align-items: center; gap: 8px;
  padding: 10px 16px; border-radius: 999px;
  background: rgba(25, 16, 40, .92); color: #fff;
  font-size: 14.5px; font-weight: 600;
  box-shadow: 0 10px 30px rgba(0, 0, 0, .25);
  transition: opacity .25s var(--ease), transform .25s var(--ease);
  max-width: calc(100% - 32px);
}
.toast .icon { width: 18px; height: 18px; color: var(--yellow); }
.toast.is-visible { opacity: 1; transform: translate(-50%, 0); transition: opacity .2s, transform .4s var(--bounce); }
.toast .icon path { stroke-dasharray: 30; stroke-dashoffset: 30; }
.toast.is-visible .icon path { stroke-dashoffset: 0; transition: stroke-dashoffset .35s .12s var(--ease); }
.toast.is-error .icon { color: #ff8a80; }

@media (min-width: 700px) {
  .page-title { font-size: 36px; }
  .status-grid { grid-template-columns: repeat(4, 1fr); }
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation: none !important; transition: none !important; }
}
"""


SCRIPT = r"""
(function () {
  "use strict";
  var T = JSON.parse(document.getElementById("ui-texts").textContent);
  var csrfToken = document.querySelector('meta[name="chapter-csrf-token"]').getAttribute("content");
  var tabButtons = Array.prototype.slice.call(document.querySelectorAll("[data-tab-target]"));
  var tabPanels = document.querySelectorAll("[data-tab-panel]");
  var tabStorageKey = "chapter-admin-tab";
  var latest = null;
  var page = $("[data-page]");           /* what scrolls */
  var awakeUntil = 0;                  /* touched here: awake, although the player has not said so yet */
  var pendingPlaybackAction = null;
  var volumeTimer = null;
  var volumeTouchedAt = 0;
  var lastCoverId = null;
  var toastTimer = null;
  var started = false;                 // the first page appears at once, only later changes move
  var scrubber = document.querySelector("[data-scrubber]");

  if (window.location.pathname !== "/" && window.history && window.history.replaceState) {
    window.history.replaceState(null, "", "/");   // a reload never sends a form again
  }

  function $(selector, root) { return (root || document).querySelector(selector); }
  function $all(selector, root) { return Array.prototype.slice.call((root || document).querySelectorAll(selector)); }
  function haptic() { if (navigator.vibrate) { try { navigator.vibrate(8); } catch (error) {} } }

  function showToast(text, isError) {
    var toast = $("[data-toast]");
    if (!toast) { return; }
    toast.querySelector("span").textContent = text;
    toast.classList.toggle("is-error", Boolean(isError));
    toast.classList.add("is-visible");
    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(function () { toast.classList.remove("is-visible"); }, isError ? 3600 : 1800);
  }

  /* ---------- motion ---------- */
  var calm = window.matchMedia ? window.matchMedia("(prefers-reduced-motion: reduce)") : {matches: false};
  var SOFT = "cubic-bezier(.2, .8, .2, 1)";
  var BOUNCE = "cubic-bezier(.3, 1.45, .5, 1)";
  function move(element, frames, options) {
    if (!element || !element.animate || calm.matches) { return null; }
    return element.animate(frames, options);
  }
  function pop(element, size) {
    return move(element, [{transform: "scale(1)"}, {transform: "scale(" + (size || 1.08) + ")", offset: .35}, {transform: "scale(1)"}],
      {duration: 320, easing: "ease-out"});
  }
  /* The same thing on both pages is one thing: it travels from its old place to the new one. */
  function boxOf(element) {
    if (!element) { return null; }
    var box = element.getBoundingClientRect();
    return box.width > 0 ? box : null;
  }
  function flyFrom(element, from, duration, easing, radius) {
    var to = boxOf(element);
    if (!from || !to) { return; }
    var size = from.width / to.width;
    var start = {
      transformOrigin: "0 0", zIndex: 5,
      transform: "translate(" + (from.left - to.left) + "px," + (from.top - to.top) + "px) scale(" + size + ")"
    };
    var end = {transformOrigin: "0 0", zIndex: 5, transform: "none"};
    if (radius) { start.borderRadius = radius[0] / size + "px"; end.borderRadius = radius[1] + "px"; }
    move(element, [start, end], {duration: duration, easing: easing});
  }
  /* Each tab's picture does once what it stands for. */
  function actOut(button) {
    var svg = button.querySelector("svg");
    if (!svg || calm.matches) { return; }
    var parts = Array.prototype.slice.call(svg.children);
    var name = button.getAttribute("data-tab-target");
    function each(list, frames, gap) {
      list.forEach(function (part, index) {
        part.style.transformBox = "fill-box";
        part.style.transformOrigin = "50% 100%";
        move(part, frames, {duration: 380, delay: index * gap, easing: BOUNCE, fill: "backwards"});
      });
    }
    if (name === "listening") { each(parts.slice(1), [{transform: "scaleY(.1)"}, {transform: "none"}], 60); }
    else if (name === "connections") { each([parts[3], parts[2], parts[0], parts[1]], [{opacity: .1}, {opacity: 1}], 80); }
    else if (name === "system") { move(svg, [{transform: "rotate(-90deg)"}, {transform: "none"}], {duration: 420, easing: BOUNCE}); }
    else if (name === "settings") { move(svg, [{transform: "scaleY(-1)"}, {transform: "none"}], {duration: 380, easing: BOUNCE}); }
    else { move(svg, [{transform: "none"}, {transform: "rotate(-14deg)"}, {transform: "rotate(11deg)"}, {transform: "none"}], {duration: 460, easing: "ease-in-out"}); }
  }
  /* Rows open in place instead of jumping. */
  document.addEventListener("click", function (event) {
    var summary = event.target.closest ? event.target.closest("summary") : null;
    var details = summary && summary.parentElement;
    if (!details || details.tagName !== "DETAILS" || !details.animate || calm.matches) { return; }
    event.preventDefault();
    var closing = details.open && !details.hasAttribute("data-closing");
    var from = details.getBoundingClientRect().height;
    if (details.folding) { details.folding.cancel(); }
    var to;
    if (closing) {
      details.setAttribute("data-closing", "");
      to = summary.getBoundingClientRect().height;
    } else {
      details.removeAttribute("data-closing");
      details.open = true;
      to = details.getBoundingClientRect().height;
    }
    details.style.overflow = "hidden";
    var folding = details.animate([{height: from + "px"}, {height: to + "px"}], {duration: closing ? 200 : 320, easing: SOFT});
    details.folding = folding;
    folding.onfinish = function () {
      if (closing) { details.open = false; }
      details.removeAttribute("data-closing");
      details.style.overflow = "";
      details.folding = null;
    };
  });
  /* One light tile glides under the chosen option. */
  function placeThumbs() {
    $all(".segmented").forEach(function (box) {
      var chosen = box.querySelector("input:checked");
      var label = chosen && chosen.parentElement;
      if (!label || !label.offsetWidth) { return; }
      var thumb = box.querySelector(".thumb");
      if (!thumb) {
        thumb = document.createElement("i");
        thumb.className = "thumb";
        box.insertBefore(thumb, box.firstChild);
        box.classList.add("has-thumb");
        window.requestAnimationFrame(function () { window.requestAnimationFrame(function () { box.classList.add("is-ready"); }); });
      }
      thumb.style.setProperty("--x", label.offsetLeft + "px");
      thumb.style.setProperty("--w", label.offsetWidth + "px");
    });
  }
  function placeChipThumbs() {
    $all(".quick .chips").forEach(function (box) {
      var chosenChip = box.querySelector(".chip.is-active");
      if (!chosenChip || !chosenChip.offsetWidth) { return; }
      var thumb = box.querySelector(".thumb");
      if (!thumb) {
        thumb = document.createElement("i");
        thumb.className = "thumb";
        box.insertBefore(thumb, box.firstChild);
        box.classList.add("has-thumb");
        window.requestAnimationFrame(function () { window.requestAnimationFrame(function () { box.classList.add("is-ready"); }); });
      }
      [["--x", chosenChip.offsetLeft], ["--y", chosenChip.offsetTop], ["--w", chosenChip.offsetWidth], ["--h", chosenChip.offsetHeight]].forEach(function (size) {
        thumb.style.setProperty(size[0], size[1] + "px");
      });
    });
  }
  window.addEventListener("resize", placeChipThumbs);
  document.addEventListener("change", placeThumbs);
  window.addEventListener("resize", placeThumbs);

  /* listening time: numbers count up, a tapped day tells its minutes */
  function countUp() {
    if (calm.matches) { return; }
    $all(".stat b").forEach(function (element) {
      var text = element.getAttribute("data-final") || element.textContent;
      element.setAttribute("data-final", text);
      var clock = text.match(/^(\d+):(\d+)( .*)$/);
      var plain = text.match(/^(\d+)( .*)$/);
      if (!clock && !plain) { return; }
      var total = clock ? Number(clock[1]) * 60 + Number(clock[2]) : Number(plain[1]);
      var started = null;
      function step(now) {
        if (started === null) { started = now; }
        var part = Math.min(1, (now - started) / 550);
        var value = Math.round(total * (1 - Math.pow(1 - part, 3)));
        element.textContent = part >= 1 ? text
          : clock ? Math.floor(value / 60) + ":" + twoDigit(value % 60) + clock[3] : value + plain[2];
        if (part < 1) { window.requestAnimationFrame(step); }
      }
      window.requestAnimationFrame(step);
    });
  }
  function clearBar() {
    $all(".bar.is-picked").forEach(function (bar) { bar.classList.remove("is-picked"); });
    $all(".bar-value").forEach(function (bubble) { bubble.remove(); });
  }
  document.addEventListener("click", function (event) {
    var bar = event.target.closest ? event.target.closest("[data-bar]") : null;
    var same = bar && bar.classList.contains("is-picked");
    clearBar();
    if (!bar || same) { return; }
    haptic();
    bar.classList.add("is-picked");
    var bubble = document.createElement("b");
    bubble.className = "bar-value";
    bubble.textContent = bar.getAttribute("title");
    bar.appendChild(bubble);
    move(bubble, [{opacity: 0, translate: "0 8px"}, {opacity: 1, translate: "0 0"}], {duration: 220, easing: BOUNCE});
    move(bar.querySelector("i"), [{transform: "scaleY(.9)"}, {transform: "scaleY(1.05)"}, {transform: "none"}], {duration: 300, easing: "ease-out"});
  });

  /* ---------- Franz on the cover ---------- */
  var buddy = $("[data-buddy]");
  var buddyMood = "normal";
  var buddyBusyUntil = 0;
  function showBuddy(mood) {
    if (!buddy || buddyMood === mood) { return; }
    buddyMood = mood;
    buddy.querySelector("img").src = "/assets/franz/" + mood + "-dark.png";
    move(buddy.querySelector("img"), [{transform: "scale(1.12, .84)"}, {transform: "scale(.95, 1.07)"}, {transform: "none"}],
      {duration: 340, easing: "ease-out"});
  }
  function updateBuddy() {
    if (Date.now() < buddyBusyUntil || !latest || !latest.hasSession) { return; }
    showBuddy(latest.asleep || latest.sleepTimer || (limitReached() && !latest.isPlaying) ? "sleep" : (latest.isPlaying ? "play" : "normal"));
  }
  function sendNotes(count) {
    var wrap = $(".cover-wrap");
    if (!wrap || calm.matches || document.hidden || document.body.getAttribute("data-tab") !== "overview") { return; }
    for (var index = 0; index < count; index += 1) {
      var note = document.createElement("span");
      note.className = "note";
      note.setAttribute("aria-hidden", "true");
      note.textContent = index % 2 ? "\u266B" : "\u266A";
      note.style.right = (18 - index * 16) + "px";
      note.style.bottom = "62px";
      wrap.appendChild(note);
      var side = index % 2 ? 16 : -14;
      var flight = move(note, [
        {opacity: 0, transform: "translate(0, 0) scale(.5)"},
        {opacity: 1, transform: "translate(" + side + "px, -34px) rotate(" + side + "deg)", offset: .3},
        {opacity: 0, transform: "translate(" + (-side / 2) + "px, -112px) rotate(" + (-side) + "deg)"}
      ], {duration: 1700, delay: index * 170, easing: "ease-out", fill: "both"});
      if (flight) { flight.onfinish = (function (element) { return function () { element.remove(); }; })(note); } else { note.remove(); }
    }
  }
  window.setInterval(function () { if (latest && latest.isPlaying && !latest.sleepTimer) { sendNotes(1); } }, 5200);
  if (buddy) {
    var greetings = ["excited", "surprised", "listen", "thinking"];
    var greeting = 0;
    buddy.addEventListener("click", function () {
      haptic();
      if (latest && latest.asleep) { postPlayer({action: "wake"}); }
      buddyBusyUntil = Date.now() + 1500;
      showBuddy(greetings[greeting]);
      greeting = (greeting + 1) % greetings.length;
      move(buddy.querySelector(".buddy-body"), [
        {transform: "scale(1.1, .85)"}, {transform: "translateY(-30px) scale(.95, 1.08) rotate(-6deg)", offset: .4},
        {transform: "scale(1.08, .9)", offset: .8}, {transform: "none"}
      ], {duration: 620, easing: "ease-in-out"});
      sendNotes(3);
      window.setTimeout(updateBuddy, 1520);
    });
  }

  /* What the page is about: the music while it is on and no book is talking, else the book. */
  function musicLeads() {
    return Boolean(latest) && (latest.music === "playing" || latest.music === "paused") && !latest.isPlaying && !chosen;
  }
  function heroCover() { return musicLeads() ? $("[data-music-art]") : $(".cover"); }
  function heroPlay() { return musicLeads() ? $("[data-music-toggle]") : $(".stage .play-button"); }

  /* ---------- tabs (bottom dock) ---------- */
  function tabExists(tabName) { return Boolean($('[data-tab-target="' + tabName + '"]')); }
  function activateTab(tabName, moveFocus) {
    if (!tabExists(tabName)) { tabName = "overview"; }
    var before = document.body.getAttribute("data-tab");
    var changed = started && before !== tabName;
    var playing = Boolean(latest && (latest.hasSession || musicLeads()));
    var toNow = changed && playing && tabName === "overview";
    var fromNow = changed && playing && before === "overview";
    var coverFrom = toNow ? boxOf($(".mini-art")) : (fromNow ? boxOf(heroCover()) : null);
    var playFrom = toNow ? boxOf($(".mini-play")) : (fromNow ? boxOf(heroPlay()) : null);
    if (coverFrom && (coverFrom.bottom < 60 || coverFrom.top > window.innerHeight)) { coverFrom = null; }   // scrolled away
    if (playFrom && (playFrom.bottom < 60 || playFrom.top > window.innerHeight)) { playFrom = null; }
    tabButtons.forEach(function (button) {
      var active = button.getAttribute("data-tab-target") === tabName;
      button.classList.toggle("is-active", active);
      button.setAttribute("aria-selected", active ? "true" : "false");
      button.setAttribute("tabindex", active ? "0" : "-1");
      if (active && moveFocus) { button.focus(); }
    });
    var dock = $(".dock");
    if (dock) {
      dock.style.setProperty("--tab", String(tabButtons.map(function (b) { return b.getAttribute("data-tab-target"); }).indexOf(tabName)));
    }
    // stays until the next change: taking it away would start the entrance again
    if (changed) { $("#panel-overview").classList.toggle("is-flying", toNow); }
    tabPanels.forEach(function (panel) { panel.hidden = panel.getAttribute("data-tab-panel") !== tabName; });
    document.body.setAttribute("data-tab", tabName);
    try { window.localStorage.setItem(tabStorageKey, tabName); } catch (error) {}
    if (changed) { page.scrollTo(0, 0); }
    var mini = $("[data-mini-player]");
    if (mini && (toNow || fromNow)) { mini.style.transition = "none"; }
    updateMiniPlayer();
    if (toNow) {
      flyFrom(heroCover(), coverFrom, 420, "cubic-bezier(.25, 1.15, .4, 1)", [9, 18]);
      flyFrom(heroPlay(), playFrom, 380, "cubic-bezier(.25, 1.15, .4, 1)");
    } else if (fromNow) {
      flyFrom($(".mini-art"), coverFrom, 340, SOFT, [18, 9]);
      flyFrom($(".mini-play"), playFrom, 340, SOFT);
      move($(".mini-text"), [{opacity: 0}, {opacity: 1}], {duration: 180, delay: 80, fill: "backwards"});
    }
    if (mini) { window.setTimeout(function () { mini.style.transition = ""; }, 60); }
    placeThumbs();
    clearBar();
    if (changed && tabName === "listening") { countUp(); }
  }
  function savedTab() {
    try { return window.localStorage.getItem(tabStorageKey) || "overview"; } catch (error) { return "overview"; }
  }
  tabButtons.forEach(function (button, index) {
    button.addEventListener("click", function () {
      haptic();
      var again = button.classList.contains("is-active");
      if (!again) { actOut(button); }
      activateTab(button.getAttribute("data-tab-target"), false);
      if (again) { page.scrollTo({top: 0, behavior: calm.matches ? "auto" : "smooth"}); }
    });
    button.addEventListener("keydown", function (event) {
      var nextIndex = index;
      if (event.key === "ArrowRight") { nextIndex = (index + 1) % tabButtons.length; }
      else if (event.key === "ArrowLeft") { nextIndex = (index - 1 + tabButtons.length) % tabButtons.length; }
      else if (event.key === "Home") { nextIndex = 0; }
      else if (event.key === "End") { nextIndex = tabButtons.length - 1; }
      else { return; }
      event.preventDefault();
      activateTab(tabButtons[nextIndex].getAttribute("data-tab-target"), true);
    });
  });
  $all("[data-open-tab]").forEach(function (element) {
    element.addEventListener("click", function () { activateTab(element.getAttribute("data-open-tab"), false); page.scrollTo(0, 0); });
  });

  var topbar = $(".topbar");
  page.addEventListener("scroll", function () {
    if (topbar) { topbar.classList.toggle("is-scrolled", page.scrollTop > 4); }
  }, {passive: true});
  /* a browser finds its place again after a reload only for the page as a whole */
  window.addEventListener("pagehide", function () {
    try { window.sessionStorage.setItem("franz-place", document.body.getAttribute("data-tab") + ":" + Math.round(page.scrollTop)); } catch (error) {}
  });
  window.addEventListener("load", function () {
    try {
      var place = (window.sessionStorage.getItem("franz-place") || "").split(":");
      if (place[0] === document.body.getAttribute("data-tab")) { page.scrollTop = Number(place[1]) || 0; }
    } catch (error) {}
  });

  /* ---------- talking to the player ---------- */
  function encodeForm(fields) {
    var parts = [];
    for (var key in fields) {
      if (Object.prototype.hasOwnProperty.call(fields, key)) {
        parts.push(encodeURIComponent(key) + "=" + encodeURIComponent(fields[key]));
      }
    }
    return parts.join("&");
  }
  function post(url, body) {
    return fetch(url, {
      method: "POST",
      credentials: "same-origin",
      headers: {"Content-Type": "application/x-www-form-urlencoded", "X-Requested-With": "fetch"},
      body: body
    }).then(function (response) {
      if (response.status === 403) {          // player restarted: fresh page, fresh token
        window.location.reload();
        throw new Error("expired");
      }
      if (!response.ok) { throw new Error("HTTP " + response.status); }
      return response;
    });
  }
  function postPlayer(fields) {
    fields["csrf_token"] = csrfToken;
    if (limitReached() && /^(play|play_book|chapter)$/.test(fields.action)) { showToast(T.enoughToday, true); }
    awakeUntil = Date.now() + 4000;
    if (latest && latest.asleep) { applyPlayerStatus(latest); }
    return post("/player", encodeForm(fields)).then(function () {
      window.setTimeout(refreshPlayerStatus, 300);
      window.setTimeout(refreshPlayerStatus, 1200);
    }).catch(function (error) {
      if (error.message !== "expired") { showToast(T.unreachable, true); }
    });
  }

  /* ---------- now playing ---------- */
  function twoDigit(value) { value = String(value); return value.length < 2 ? "0" + value : value; }
  function formatDuration(seconds) {
    seconds = Math.max(0, Math.floor(seconds || 0));
    var hours = Math.floor(seconds / 3600);
    var minutes = Math.floor((seconds % 3600) / 60);
    var secs = seconds % 60;
    if (hours) { return hours + ":" + twoDigit(minutes) + ":" + twoDigit(secs); }
    return minutes + ":" + twoDigit(secs);
  }
  function livePosition(status) {
    var currentTime = Number(status.currentTime || 0);
    if (status.isPlaying && Number(status.updatedAt || 0) > 0) {
      currentTime += Math.max(0, Date.now() / 1000 - Number(status.updatedAt));
    }
    var duration = Number(status.duration || 0);
    return duration > 0 ? Math.min(currentTime, duration) : currentTime;
  }
  function renderLivePlayerTime() {
    if (!latest || !latest.hasSession) { return; }
    var position = livePosition(latest);
    var duration = Number(latest.duration || 0);
    var elapsed = $("[data-time-elapsed]");
    if (scrubber && scrubber.parentElement.classList.contains("is-held")) { return; }
    var remaining = $("[data-time-remaining]");
    var fill = $("[data-progress-fill]");
    var meta = $("[data-now-playing-meta]");
    if (elapsed) { elapsed.textContent = formatDuration(position); }
    if (remaining) { remaining.textContent = duration > 0 ? "-" + formatDuration(duration - position) : ""; }
    if (scrubber) { scrubber.max = String(Math.max(1, Math.floor(duration))); scrubber.value = String(Math.floor(position)); }
    if (fill) { fill.style.width = duration > 0 ? (100 * position / duration).toFixed(2) + "%" : "0%"; }
    if (meta) { meta.textContent = duration > 0 ? formatDuration(position) + " / " + formatDuration(duration) : formatDuration(position); }
    var chapterLeft = $("[data-chapter-left]");
    var toEnd = Number(latest.chapterEnd || 0) - position;
    chapterLeft.hidden = !(latest.chapterCount > 1) || !(toEnd > 0) || Boolean(jump);
    if (!chapterLeft.hidden) { chapterLeft.textContent = T.minutesLeft.replace("{n}", String(Math.ceil(toEnd / 60))); }
    var sleepMeta = $("[data-sleep-meta]");
    if (sleepMeta && latest.sleepTimer && latest.sleepTimer !== "chapter" && latest.isPlaying) {
      var left = Math.max(0, Number(latest.sleepRemaining || 0) - Math.max(0, Date.now() / 1000 - Number(latest.updatedAt || 0)));
      sleepMeta.textContent = T.minutesLeft.replace("{n}", String(Math.max(1, Math.ceil(left / 60))));
    }
  }
  function setPlayIcon(button, playing) {
    if (!button) { return; }
    var use = playing ? "pause" : "play";
    var template = document.getElementById("icon-" + use);
    var current = button.querySelector("svg");
    if (template && current && current.getAttribute("data-icon") !== use) {
      var next = template.content.firstElementChild.cloneNode(true);
      current.replaceWith(next);
      move(next, [{opacity: .2, scale: ".4", rotate: "-60deg"}, {opacity: 1, scale: "1", rotate: "0deg"}], {duration: 300, easing: BOUNCE});
    }
    button.setAttribute("aria-label", playing ? T.pause : T.play);
  }
  function setCover(status) {
    var itemId = status.hasSession ? (status.itemId || "") : "";
    if (itemId === lastCoverId) { return; }
    lastCoverId = itemId;
    var url = status.hasSession ? (status.coverUrl || "") : "";
    var image = $("[data-cover]");
    var backdrop = $("[data-cover-backdrop]");
    var mini = $("[data-mini-cover]");
    if (image) { image.classList.remove("is-loaded"); }
    var stage = $("[data-now-playing]");
    if (stage) { stage.classList.remove("has-cover"); }
    if (backdrop) { backdrop.classList.remove("is-visible"); }
    if (mini) { mini.hidden = true; }
    var rest = $("[data-rest-cover]");
    if (rest) { rest.classList.remove("is-loaded"); }
    if (!url) {
      if (image) { image.removeAttribute("src"); }
      return;
    }
    var probe = new Image();
    probe.onload = function () {
      if (lastCoverId !== itemId) { return; }
      if (image) { image.src = url; image.classList.add("is-loaded"); }
      if (stage) { stage.classList.add("has-cover"); }
      if (backdrop) { backdrop.style.backgroundImage = "url('" + url + "')"; backdrop.classList.add("is-visible"); }
      if (mini) { mini.src = url; mini.hidden = false; }
      var resting = $("[data-rest-cover]");
      if (resting) { resting.src = url; resting.classList.add("is-loaded"); }
    };
    probe.src = url;
  }
  function setChoice(group, value) {
    $all("[data-" + group + "]").forEach(function (chip) {
      var active = chip.getAttribute("data-" + group) === value;
      chip.classList.toggle("is-active", active);
      chip.setAttribute("aria-pressed", active ? "true" : "false");
    });
    placeChipThumbs();
  }
  /* After a jump the player needs a moment: do not fall back to the old place meanwhile. */
  var jump = null;
  function jumpTo(position) {
    latest.currentTime = Math.max(0, Math.min(position, Number(latest.duration) || position));
    latest.updatedAt = Date.now() / 1000;
    jump = {itemId: latest.itemId, until: Date.now() + 4000};
    var box = $(".scrub");
    if (box) {
      box.classList.add("is-jumping");
      window.setTimeout(function () { box.classList.remove("is-jumping"); }, 400);
    }
    renderLivePlayerTime();
  }
  function applyPlayerStatus(status) {
    status = withChosen(status);
    if (Date.now() < awakeUntil) { status.asleep = false; }     // just touched: Franz wakes at once
    if (jump && latest) {
      if (Date.now() > jump.until || status.itemId !== jump.itemId) { jump = null; }
      else if (Math.abs(livePosition(status) - livePosition(latest)) < 6) { jump = null; }
      else { status.currentTime = livePosition(latest); status.updatedAt = Date.now() / 1000; }
    }
    keepRecent(latest, status);
    var newBook = latest && latest.hasSession && status.hasSession && latest.title !== status.title;
    latest = status;
    var stage = $("[data-now-playing]");
    var title = $("[data-now-playing-title]");
    var author = $("[data-now-playing-author]");
    var chapter = $("[data-now-playing-chapter]");
    var actionInput = $("[data-playback-action]");
    var actionButton = $("[data-playback-button]");
    var slider = $("[data-volume-slider]");
    var percent = $("[data-volume-percent]");
    if (stage) {
      stage.setAttribute("data-has-session", status.hasSession ? "1" : "0");
      stage.setAttribute("data-playing", status.isPlaying ? "1" : "0");
      stage.setAttribute("data-asleep", status.asleep ? "1" : "0");
      buddy.setAttribute("aria-label", status.asleep ? T.wakeFranz : T.helloFranz);
      $(".franz-play").src = "/assets/franz/" + (status.asleep ? "sleep" : "play") + "-dark.png";
      stage.setAttribute("data-night", status.hasSession && status.sleepTimer ? "1" : "0");
    }
    $all("[data-session-only]").forEach(function (element) { element.classList.toggle("hidden", !status.hasSession); });
    var standby = $("[data-standby]");
    if (standby && !status.hasSession && !standby.getAttribute("src")) {
      standby.setAttribute("src", standby.getAttribute("data-src"));     // loaded only when nothing plays
    }
    $all("[data-idle-only]").forEach(function (element) { element.classList.toggle("hidden", Boolean(status.hasSession)); });
    if (title) { title.textContent = status.hasSession ? status.title : T.nothingPlaying; }
    if (author) { author.textContent = status.hasSession ? (status.author || "") : ""; }
    if (chapter) { chapter.textContent = status.hasSession ? (status.chapter || "") : ""; }
    if (newBook) {
      [chapter, title, author].forEach(function (line, index) {
        move(line, [{opacity: 0, transform: "translateY(10px)"}, {opacity: 1, transform: "none"}],
          {duration: 320, delay: index * 35, easing: SOFT, fill: "backwards"});
      });
    }
    var opener = $("[data-chapters-open]");
    if (opener) { opener.disabled = !status.hasSession || !(status.chapterCount > 1); }
    if (sheet && sheet.open) {
      if (chapterData && status.itemId === chapterData.itemId) { markChapter(chapterAt(livePosition(status))); } else { closeChapters(); }
    }
    applyMusic(status);
    applyNext(status);
    showRecent();
    applyLimit(status);
    setCover(status);
    updateBuddy();
    if (status.hasSession && actionInput && actionButton) {
      if (pendingPlaybackAction) {
        var reached = pendingPlaybackAction === "play" ? status.isPlaying : !status.isPlaying;
        if (reached) { pendingPlaybackAction = null; }
      }
      if (!pendingPlaybackAction) {
        actionInput.value = status.isPlaying ? "pause" : "play";
        actionButton.disabled = false;
        actionButton.classList.remove("is-pending");
        setPlayIcon(actionButton, status.isPlaying);
      }
    } else {
      pendingPlaybackAction = null;
    }
    if (slider && document.activeElement !== slider && Date.now() - volumeTouchedAt > 1500) {
      slider.value = status.volumePercent;
      paintVolume();
    }
    if (percent && document.activeElement !== slider && Date.now() - volumeTouchedAt > 1500) {
      percent.textContent = status.volumePercent + "%";
    }
    setChoice("sleep-choice", status.sleepTimer || "");
    var sleepMeta = $("[data-sleep-meta]");
    if (sleepMeta) {
      sleepMeta.textContent = status.sleepTimer === "chapter" ? T.atChapterEnd : (status.sleepTimer ? "" : "");
    }
    setChoice("output-choice", status.output || "speaker");
    setChoice("profile-choice", status.profile || "");
    var battery = $("[data-battery]");
    if (battery) {
      var level = Number(status.batteryPercent);
      battery.hidden = !(level >= 0);
      if (level >= 0) {
        battery.querySelector("[data-battery-text]").textContent = level + " %";
        battery.style.setProperty("--level", String(Math.max(0.06, level / 100)));
        battery.classList.toggle("is-low", level <= 15 && !status.charging);
        battery.classList.toggle("is-charging", Boolean(status.charging));
        battery.setAttribute("aria-label", T.battery + " " + level + " %" + (status.charging ? ", " + T.charging : ""));
      }
    }
    renderLivePlayerTime();
    updateMiniPlayer();
  }
  /* ---------- music from Music Assistant ---------- */
  var musicTouchedAt = 0;
  var musicWish = null;
  function musicActive() { return Boolean(latest) && (latest.music === "playing" || latest.music === "paused"); }
  var musicCoverShown = "";
  function setMusicCover(address) {
    if (address === musicCoverShown) { return; }
    musicCoverShown = address;
    var card = $("[data-music]");
    card.classList.remove("has-cover");
    if (!address) { return; }
    var probe = new Image();
    probe.onload = function () {
      if (musicCoverShown !== address) { return; }
      $("[data-music-cover]").src = address;
      $("[data-music-backdrop]").style.backgroundImage = "url('" + address + "')";
      card.classList.add("has-cover");
      updateMiniPlayer();
    };
    probe.src = address;
  }
  function toggleMusic() {
    if (!musicActive()) { return; }
    haptic();
    var play = $("[data-music]").getAttribute("data-playing") !== "1";
    musicWish = {phase: play ? "playing" : "paused", until: Date.now() + 5000};
    applyMusic(latest);
    updateMiniPlayer();
    postPlayer({action: play ? "music_play" : "music_pause"});
  }
  function applyMusic(status) {
    var card = $("[data-music]");
    if (!card) { return; }
    if (musicWish && (status.music === musicWish.phase || Date.now() > musicWish.until)) { musicWish = null; }
    var phase = musicWish ? musicWish.phase : status.music;
    var active = phase === "playing" || phase === "paused";
    if (active && card.classList.contains("hidden")) {
      card.classList.remove("hidden");
      move(card, [{opacity: 0, transform: "translateY(-16px) scale(.97)"}, {opacity: 1, transform: "none"}], {duration: 420, easing: SOFT});
    } else if (!active) { card.classList.add("hidden"); }
    card.setAttribute("data-playing", phase === "playing" ? "1" : "0");
    var leads = musicLeads();
    var stage = $("[data-now-playing]");
    if (card.classList.contains("is-big") !== leads) {
      card.classList.toggle("is-big", leads);
      stage.classList.toggle("hidden", leads);
      move(leads ? card : stage, [{opacity: 0, transform: "scale(.96)"}, {opacity: 1, transform: "none"}], {duration: 420, easing: SOFT});
    }
    var rest = $("[data-book-rest]");
    rest.classList.toggle("hidden", !leads || !status.hasSession);
    $("[data-rest-title]").textContent = status.title || "";
    setMusicCover(status.musicCover || "");
    var name = $("[data-music-title]");
    if (name.textContent !== (status.musicTitle || T.music)) {
      name.textContent = status.musicTitle || T.music;
      move(name, [{opacity: 0, transform: "translateY(8px)"}, {opacity: 1, transform: "none"}], {duration: 320, easing: SOFT});
    }
    $("[data-music-artist]").textContent = status.musicArtist || "";
    setPlayIcon($("[data-music-toggle]"), phase === "playing");
    var volume = $("[data-music-volume]");
    if (Date.now() - musicTouchedAt > 2500) {
      volume.value = status.musicVolume;
      volume.style.setProperty("--value", status.musicVolume + "%");
    }
    $all("[data-listening-only]").forEach(function (element) { element.classList.toggle("hidden", !status.hasSession && !active); });
    $all("[data-music-phase]").forEach(function (row) { if (T.musicPhases[status.music]) { row.textContent = T.musicPhases[status.music]; } });
    var tile = $("[data-music-state]");
    if (tile) { tile.className = "value " + (T.musicStates[status.music] || ""); }
  }
  if ($("[data-music]")) {
    $("[data-music-toggle]").addEventListener("click", function () {
      toggleMusic();
      pop($("[data-music-toggle]"), 1.08);
    });
    $("[data-rest-play]").addEventListener("click", function () { togglePlayback(); applyPlayerStatus(latest); });
    var musicTimer = null;
    $("[data-music-volume]").addEventListener("input", function () {
      var volume = this.value;
      this.style.setProperty("--value", volume + "%");
      musicTouchedAt = Date.now();
      window.clearTimeout(musicTimer);
      musicTimer = window.setTimeout(function () { postPlayer({action: "music_volume", volume: volume}); }, 120);
    });
  }

  /* ---------- sheets from below ---------- */
  function slideUp(box) {
    box.showModal();
    move(box, [{transform: "translateY(100%)"}, {transform: "none"}], {duration: 420, easing: SOFT});
  }
  function slideDown(box) {
    if (!box || !box.open) { return; }
    var slide = move(box, [{transform: "none"}, {transform: "translateY(100%)"}], {duration: 240, easing: "cubic-bezier(.4, 0, 1, 1)", fill: "forwards"});
    if (slide) { slide.onfinish = function () { box.close(); slide.cancel(); }; } else { box.close(); }
  }
  function prepareSheet(box, closer) {
    closer.addEventListener("click", function () { slideDown(box); });
    box.addEventListener("cancel", function (event) { event.preventDefault(); slideDown(box); });
    box.addEventListener("click", function (event) { if (event.target === box) { slideDown(box); } });
  }

  /* ---------- books ---------- */
  var shelf = $("[data-books]");
  var books = [];
  var openBook = "";
  var chosen = null;                   /* waiting for the player: {id, title, author, cover, until} */
  function make(tag, name, text) {
    var element = document.createElement(tag);
    if (name) { element.className = name; }
    if (text !== undefined) { element.textContent = text; }
    return element;
  }
  function plain(text) { return String(text).toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, ""); }
  function bookState(book) {
    if (latest && latest.hasSession && latest.itemId === book.id) { return T.playingNow; }
    if (latest && latest.nextId === book.id) { return T.upNext; }
    if (book.finished) { return T.finished; }
    if (book.position > 0 && book.duration > book.position) { return T.left.replace("{t}", formatDuration(book.duration - book.position)); }
    return "";
  }
  var openSeries = "";                 /* the folder that is open */
  var shelfPlace = 0;                  /* where the list was before */
  function inSeries(name) { return books.filter(function (book) { return book.series === name; }); }
  function coverArt(address) {
    var art = make("span", "book-art");
    var franz = make("img"); franz.src = "/assets/franz/play-dark.png"; franz.alt = "";
    art.appendChild(franz);
    if (address) {
      var cover = make("img", "book-cover"); cover.loading = "lazy"; cover.alt = "";
      cover.onload = function () { cover.classList.add("is-loaded"); };
      cover.onerror = function () { cover.remove(); };
      cover.src = address;
      art.appendChild(cover);
    }
    return art;
  }
  /* the same place the player's menu goes to: begun, else the first one not heard yet */
  function goOnIn(list) {
    var at = list.findIndex(function (book) { return book.position > 0; });
    if (at < 0) { at = list.findIndex(function (book) { return !book.finished; }); }
    return Math.max(0, at);
  }
  function folderRow(name) {
    var list = inSeries(name);
    var row = make("div", "book folder");
    var head = make("button", "book-head");
    head.type = "button";
    head.appendChild(coverArt(list[goOnIn(list)].cover));
    var text = make("span", "book-text");
    text.appendChild(make("strong", "", name));
    var heard = list.filter(function (book) { return book.finished; }).length;
    text.appendChild(make("span", "", T.inFolder.replace("{n}", list.length) + (heard ? " \u00b7 " + T.heard.replace("{n}", heard) : "")));
    if (list.some(function (book) { return latest && latest.hasSession && latest.itemId === book.id; })) { text.appendChild(make("small", "", T.playingNow)); }
    head.appendChild(text);
    head.appendChild($("[data-books-back] svg").cloneNode(true));
    head.addEventListener("click", function () { haptic(); shelfPlace = $("[data-book-list]").scrollTop; showSeries(name); });
    row.appendChild(head);
    return row;
  }
  function showSeries(name) {
    var back = !name;
    openSeries = name;
    fillBooks();
    var list = $("[data-book-list]");
    if (back) { list.scrollTop = shelfPlace; }
    else {
      var next = list.children[goOnIn(inSeries(name))];
      if (next) { list.scrollTop = next.offsetTop - list.offsetTop - list.clientHeight / 3; }
      $("[data-books-back]").focus({preventScroll: true});
    }
    [list, $("#books-title")].forEach(function (part) {
      move(part, [{opacity: 0, transform: "translateX(" + (back ? -36 : 36) + "px)"}, {opacity: 1, transform: "none"}], {duration: 300, easing: SOFT});
    });
  }
  /* "Folge 12: ..." already says its number */
  function numbered(book) {
    var said = book.short.split(/[^0-9.,]+/).map(Number).indexOf(Number(book.part)) >= 0;
    return (book.part && !said ? book.part + " \u00b7 " : "") + book.short;
  }
  function bookRow(book, inside) {
    var row = make("div", "book");
    row.setAttribute("data-book", book.id);
    var head = make("button", "book-head");
    head.type = "button";
    head.setAttribute("aria-expanded", "false");
    head.appendChild(coverArt(book.cover));
    var text = make("span", "book-text");
    text.appendChild(make("strong", "", inside ? numbered(book) : book.title));
    if (book.author) { text.appendChild(make("span", "", book.author)); }
    text.appendChild(make("small", "", bookState(book)));
    if (book.position > 0 && book.duration > 0) {
      var bar = make("span", "meter"); var fill = make("i"); fill.style.width = Math.round(100 * book.position / book.duration) + "%";
      bar.appendChild(fill); text.appendChild(bar);
    }
    head.appendChild(text);
    head.addEventListener("click", function () { toggleBook(row, book); });
    row.appendChild(head);
    return row;
  }
  function toggleBook(row, book) {
    haptic();
    var old = $(".book-choice", shelf);
    if (old) {
      old.parentElement.firstChild.setAttribute("aria-expanded", "false");
      old.parentElement.classList.remove("is-open");
      old.remove();
      if (openBook === book.id) { openBook = ""; return; }
    }
    openBook = book.id;
    row.classList.add("is-open");
    row.firstChild.setAttribute("aria-expanded", "true");
    var choice = make("div", "book-choice");
    var now = make("button", "btn yellow", T.listenNow);
    now.type = "button";
    now.addEventListener("click", function () { playBook(book); });
    choice.appendChild(now);
    if (latest && latest.hasSession && latest.itemId !== book.id) {
      var waiting = latest.nextId === book.id;
      var later = make("button", "btn secondary", waiting ? T.notNext : T.listenNext);
      later.type = "button";
      later.addEventListener("click", function () { nextBook(waiting ? null : book); });
      choice.appendChild(later);
    }
    row.appendChild(choice);
    move(choice, [{height: "0px", opacity: 0}, {height: choice.offsetHeight + "px", opacity: 1}], {duration: 260, easing: SOFT});
    choice.scrollIntoView({block: "nearest", behavior: calm.matches ? "auto" : "smooth"});
  }
  function fillBooks() {
    var list = $("[data-book-list]");
    var words = plain($("[data-book-search]").value).split(/\s+/).filter(Boolean);
    list.textContent = "";
    openBook = "";
    $("[data-books-back]").hidden = !openSeries;
    $(".book-search").hidden = Boolean(openSeries);
    $("#books-title").textContent = openSeries || T.books;
    if (openSeries) {
      inSeries(openSeries).forEach(function (book) { list.appendChild(bookRow(book, true)); });
      return;
    }
    function group(title, some) {
      if (!some.length) { return; }
      if (title) { list.appendChild(make("h3", "", title)); }
      some.forEach(function (book) { list.appendChild(bookRow(book)); });
    }
    if (words.length) {
      var hits = books.filter(function (book) {
        var text = plain(book.title + " " + book.author);
        return words.every(function (word) { return text.indexOf(word) >= 0; });
      });
      group("", hits);
      if (!hits.length) { list.appendChild(make("p", "book-none", T.noHits)); }
    } else {
      var begun = books.filter(function (book) { return book.position > 0; });
      group(T.goOn, begun);
      if (begun.length) { list.appendChild(make("h3", "", T.allBooks)); }
      var shown = {};
      books.forEach(function (book) {
        if (!book.series) { if (!(book.position > 0)) { list.appendChild(bookRow(book)); } return; }
        if (!shown["s" + book.series]) { shown["s" + book.series] = true; list.appendChild(folderRow(book.series)); }
      });
      if (!books.length) { list.appendChild(make("p", "book-none", T.noBooks)); }
    }
    list.scrollTop = 0;
  }
  function openBooks() {
    if (!shelf || !shelf.showModal) { return; }
    haptic();
    fetch("/library", {credentials: "same-origin", cache: "no-store"})
      .then(function (response) { if (!response.ok) { throw new Error(); } return response.json(); })
      .then(function (data) {
        if (shelf.open) { return; }
        books = data.books;
        openSeries = "";
        $("[data-book-search]").value = "";
        slideUp(shelf);
        fillBooks();
      })
      .catch(function () { showToast(T.unreachable, true); });
  }
  function playBook(book) {
    haptic();
    if (!latest.hasSession || latest.itemId !== book.id) {
      chosen = {id: book.id, title: book.title, author: book.author, cover: book.cover.replace("&small=1", ""), until: Date.now() + 20000};
    }
    postPlayer({action: "play_book", item: book.id});
    slideDown(shelf);
    applyPlayerStatus(latest);
  }
  function nextBook(book) {
    haptic();
    latest.nextId = book ? book.id : "";
    latest.nextTitle = book ? book.title : "";
    applyNext(latest);
    postPlayer({action: "next_book", item: latest.nextId}).then(function () { showToast(book ? T.nextSet : T.nextOff); });
    slideDown(shelf);
    var line = $("[data-next-line]");
    if (book) { move(line, [{opacity: 0, transform: "translateY(8px)"}, {opacity: 1, transform: "none"}], {duration: 360, delay: 200, easing: SOFT, fill: "backwards"}); }
  }
  function applyNext(status) {
    $("[data-next-line]").hidden = !status.nextId;
    $("[data-next-title]").textContent = status.nextTitle || "";
  }
  /* The player needs a few seconds to fetch a book: show it at once and wait for it. */
  function withChosen(status) {
    if (!chosen) { return status; }
    if (status.itemId === chosen.id || Date.now() > chosen.until) { chosen = null; return status; }
    var shown = {};
    Object.keys(status).forEach(function (key) { shown[key] = status[key]; });
    shown.hasSession = true; shown.title = chosen.title; shown.author = chosen.author;
    shown.itemId = chosen.id; shown.coverUrl = chosen.cover; shown.chapter = T.fetching;
    shown.chapterCount = 0; shown.isPlaying = false; shown.currentTime = 0; shown.duration = 0;
    return shown;
  }
  /* ---------- the parents' limit for one day ---------- */
  function limitReached() { return Boolean(latest && latest.limitLeft === 0); }
  function applyLimit(status) {
    $("[data-limit-note]").classList.toggle("hidden", status.limitLeft !== 0);
    var card = $("[data-limit-card]");
    var on = status.limitLeft >= 0;
    var left = Math.ceil(Math.max(0, status.limitLeft) / 60);
    var words = function (minutes) { return minutes < 60 ? minutes + " min" : Math.floor(minutes / 60) + (minutes % 60 ? ":" + String(minutes % 60).padStart(2, "0") : "") + " h"; };
    $("[data-limit-left]", card).textContent = !on ? T.freeToday : (left ? T.stillLeft.replace("{time}", words(left)) : T.enoughToday);
    $("[data-limit-of]", card).textContent = on ? T.ofToday.replace("{time}", words(status.limitMinutes)) : "";
    $("[data-limit-meter]", card).style.width = (on && status.limitMinutes ? Math.min(100, 100 - 100 * status.limitLeft / (60 * status.limitMinutes)) : 0) + "%";
    $(".limit-more", card).hidden = !on;
  }
  $all("[data-more-time]").forEach(function (button) {
    button.addEventListener("click", function () {
      haptic(); pop(button, 1.08);
      var minutes = button.getAttribute("data-more-time");
      postPlayer({action: "more_time", minutes: minutes}).then(function () {
        showToast(minutes === "0" ? T.freeToday : T.moreTime.replace("{n}", minutes));
      });
    });
  });
  $("[data-limit-card] select").addEventListener("change", function () {
    $("[data-limit-card]").setAttribute("data-on", this.value === "0" ? "0" : "1");
  });
  /* ---------- begun books on the start page: one tap goes on ---------- */
  var recent = [];
  try { recent = JSON.parse(document.getElementById("recent-books").textContent).books; } catch (error) {}
  var recentShown = null;
  function showRecent() {
    var row = $("[data-recent]");
    var some = recent.filter(function (book) { return !(latest && latest.hasSession && latest.itemId === book.id); }).slice(0, 3);
    var key = some.map(function (book) { return book.id; }).join("|");
    if (key === recentShown) { return; }
    var first = recentShown === null;
    recentShown = key;
    row.textContent = "";
    row.hidden = !some.length;
    $("[data-recent-all]").hidden = !some.length;
    $("[data-recent-title]").textContent = some.length ? T.goOn : T.chooseBook;
    some.forEach(function (book, index) {
      var button = make("button", "recent-book");
      button.type = "button";
      button.setAttribute("aria-label", T.goOn + ": " + book.title);
      button.appendChild(coverArt(book.cover));
      var bar = make("span", "meter"); var fill = make("i");
      fill.style.width = (book.duration > 0 ? Math.round(100 * book.position / book.duration) : 0) + "%";
      bar.appendChild(fill); button.appendChild(bar);
      button.appendChild(make("strong", "", book.short || book.title));
      button.addEventListener("click", function () { playBook(book); page.scrollTo({top: 0, behavior: calm.matches ? "auto" : "smooth"}); });
      row.appendChild(button);
      if (!first) { move(button, [{opacity: 0, transform: "translateY(10px)"}, {opacity: 1, transform: "none"}], {duration: 320, delay: index * 45, easing: SOFT, fill: "backwards"}); }
    });
  }
  /* The book that was left stands first at once; the player's own list follows some minutes later. */
  function keepRecent(old, now) {
    if (!old || !old.hasSession || !old.itemId || old.itemId === now.itemId) { return; }
    if (chosen && old.itemId === chosen.id) { return; }
    var known = recent.filter(function (book) { return book.id === old.itemId; })[0] || {};
    var place = livePosition(old);
    recent = recent.filter(function (book) { return book.id !== old.itemId; });
    if (place > 5 && old.duration > 0 && place < old.duration - 30) {
      recent.unshift({id: old.itemId, title: old.title, short: known.short || "", author: old.author || "", cover: old.coverUrl ? old.coverUrl.replace(/&small=1$/, "") + "&small=1" : "", position: place, duration: old.duration});
    }
  }
  function loadRecent() {
    fetch("/library/recent", {credentials: "same-origin", cache: "no-store"})
      .then(function (response) { if (!response.ok) { throw new Error(); } return response.json(); })
      .then(function (data) { recent = data.books; recentShown = recentShown === null ? null : "?"; showRecent(); })
      .catch(function () {});
  }
  if (shelf) {
    $("[data-books-open]").addEventListener("click", openBooks);
    $("[data-book-search]").addEventListener("input", fillBooks);
    $("[data-books-back]").addEventListener("click", function () { haptic(); showSeries(""); });
    prepareSheet(shelf, $("[data-books-close]"));
  }

  /* ---------- chapters ---------- */
  var sheet = $("[data-chapters]");
  var chapterData = null;
  function chapterAt(position) {
    var found = 0;
    (chapterData ? chapterData.chapters : []).forEach(function (chapter, index) { if (position >= chapter.start) { found = index; } });
    return found;
  }
  function markChapter(index) {
    $all("[data-chapter-list] li").forEach(function (row, at) {
      var now = at === index;
      if (now === row.classList.contains("is-now")) { return; }
      row.classList.toggle("is-now", now);
      if (now) { row.firstChild.setAttribute("aria-current", "true"); } else { row.firstChild.removeAttribute("aria-current"); }
      var number = $(".number", row);
      number.textContent = now ? "" : String(at + 1);
      if (now) {
        var wave = document.createElement("span");
        wave.className = "wave is-playing";
        wave.appendChild(document.createElement("i")); wave.appendChild(document.createElement("i")); wave.appendChild(document.createElement("i"));
        number.appendChild(wave);
      }
    });
    $all("[data-chapter-list] .wave").forEach(function (wave) { wave.classList.toggle("is-playing", Boolean(latest && latest.isPlaying)); });
  }
  function fillChapters() {
    var list = $("[data-chapter-list]");
    list.textContent = "";
    chapterData.chapters.forEach(function (chapter, index) {
      var row = document.createElement("li");
      var button = document.createElement("button");
      button.type = "button";
      [["number", String(index + 1)], ["name", chapter.title || T.chapter + " " + (index + 1)],
        ["length", formatDuration(chapter.end - chapter.start)]].forEach(function (part) {
        var span = document.createElement("span");
        span.className = part[0];
        span.textContent = part[1];
        button.appendChild(span);
      });
      button.addEventListener("click", function () { chooseChapter(index); });
      row.appendChild(button);
      list.appendChild(row);
    });
  }
  function openChapters() {
    if (!sheet || !sheet.showModal || !latest || !latest.hasSession) { return; }
    haptic();
    fetch("/player/chapters", {credentials: "same-origin", cache: "no-store"})
      .then(function (response) { if (!response.ok) { throw new Error(); } return response.json(); })
      .then(function (data) {
        if (sheet.open || data.itemId !== latest.itemId || !data.chapters.length) { return; }
        chapterData = data;
        fillChapters();
        markChapter(chapterAt(livePosition(latest)));
        slideUp(sheet);
        var now = $(".is-now", sheet);
        var list = $("[data-chapter-list]");
        if (now) { list.scrollTop = now.offsetTop - list.offsetTop - list.clientHeight / 3; }
      })
      .catch(function () { showToast(T.unreachable, true); });
  }
  function closeChapters() { slideDown(sheet); }
  function chooseChapter(index) {
    var chapter = chapterData.chapters[index];
    if (!latest || latest.itemId !== chapterData.itemId) { closeChapters(); return; }
    haptic();
    latest.isPlaying = true;
    markChapter(index);
    jumpTo(chapter.start);
    pendingPlaybackAction = "play";
    var label = $("[data-now-playing-chapter]");
    label.textContent = chapter.title;
    move(label, [{opacity: 0, transform: "translateY(10px)"}, {opacity: 1, transform: "none"}], {duration: 320, easing: SOFT});
    setPlayIcon($("[data-playback-button]"), true);
    postPlayer({action: "chapter", index: index, item: chapterData.itemId});
    window.setTimeout(closeChapters, 260);
  }
  if (sheet) {
    $("[data-chapters-open]").addEventListener("click", openChapters);
    prepareSheet(sheet, $("[data-chapters-close]"));
  }

  function updateMiniPlayer() {
    var mini = $("[data-mini-player]");
    if (!mini) { return; }
    var onNow = document.body.getAttribute("data-tab") === "overview";
    var music = musicLeads();
    var show = Boolean(latest && (latest.hasSession || music)) && !onNow;
    mini.classList.toggle("is-hidden", !show);
    mini.setAttribute("aria-hidden", show ? "false" : "true");
    var picture = $("[data-mini-music]");
    picture.hidden = !music;
    if (music) {
      var covered = $("[data-music]").classList.contains("has-cover");
      var source = covered ? musicCoverShown : "/assets/franz/play-dark.png";
      picture.classList.toggle("is-franz", !covered);
      if (picture.getAttribute("src") !== source) { picture.src = source; }
      $("[data-mini-title]").textContent = latest.musicTitle || T.music;
      $("[data-mini-sub]").textContent = latest.musicArtist || T.musicHere;
      setPlayIcon($("[data-mini-play]"), $("[data-music]").getAttribute("data-playing") === "1");
      return;
    }
    if (!latest || !latest.hasSession) { return; }
    $("[data-mini-title]").textContent = latest.title;
    $("[data-mini-sub]").textContent = latest.chapter || latest.author || "";
    setPlayIcon($("[data-mini-play]"), latest.isPlaying);
  }
  function togglePlayback() {
    if (!latest || !latest.hasSession) { return; }
    var action = latest.isPlaying ? "pause" : "play";
    haptic();
    pendingPlaybackAction = action;
    var button = $("[data-playback-button]");
    if (button) { button.classList.add("is-pending"); setPlayIcon(button, action === "play"); }
    latest.isPlaying = action === "play";
    latest.updatedAt = Date.now() / 1000;
    latest.currentTime = livePosition(latest);
    updateMiniPlayer();
    var stage = $("[data-now-playing]");
    if (stage) { stage.setAttribute("data-playing", action === "play" ? "1" : "0"); }      // starts with the tap
    updateBuddy();
    if (action === "play") { sendNotes(3); }
    postPlayer({action: action});
  }
  var playbackForm = $("[data-playback-form]");
  if (playbackForm) {
    playbackForm.addEventListener("submit", function (event) { event.preventDefault(); togglePlayback(); });
  }
  var miniPlay = $("[data-mini-play]");
  if (miniPlay) { miniPlay.addEventListener("click", function () { if (musicLeads()) { toggleMusic(); } else { togglePlayback(); } }); }
  $all("[data-seek]").forEach(function (button) {
    button.addEventListener("click", function () {
      if (!latest || !latest.hasSession) { return; }
      haptic();
      var seconds = Number(button.getAttribute("data-seek"));
      jumpTo(livePosition(latest) + seconds);
      var turn = seconds < 0 ? -1 : 1;
      move(button.querySelector("svg"), [{transform: "none"}, {transform: "rotate(" + turn * 360 + "deg)"}], {duration: 520, easing: SOFT});
      var float = document.createElement("span");
      float.className = "seek-float";
      float.textContent = (turn < 0 ? "\u2212" : "+") + "30";
      button.appendChild(float);
      var rise = move(float, [{opacity: 0, transform: "translate(-50%, 0) scale(.7)"}, {opacity: 1, transform: "translate(-50%, -24px)", offset: .3},
        {opacity: 0, transform: "translate(-50%, -40px)"}], {duration: 800, easing: "ease-out"});
      if (rise) { rise.onfinish = function () { float.remove(); }; } else { float.remove(); }
      postPlayer({action: "seek", seconds: seconds});
    });
  });

  if (scrubber) {
    scrubber.addEventListener("input", function () {
      if (!latest || !latest.hasSession) { return; }
      var duration = Number(latest.duration || 0);
      var value = Number(scrubber.value);
      scrubber.parentElement.classList.add("is-held");
      $("[data-progress-fill]").style.width = duration > 0 ? (100 * value / duration).toFixed(2) + "%" : "0%";
      $("[data-time-elapsed]").textContent = formatDuration(value);
      $("[data-time-remaining]").textContent = "-" + formatDuration(duration - value);
    });
    scrubber.addEventListener("change", function () {
      scrubber.parentElement.classList.remove("is-held");
      if (!latest || !latest.hasSession) { return; }
      haptic();
      var position = Number(scrubber.value);
      jumpTo(position);
      postPlayer({action: "seek_to", position: position});
    });
    ["pointercancel", "blur"].forEach(function (name) {
      scrubber.addEventListener(name, function () { scrubber.parentElement.classList.remove("is-held"); renderLivePlayerTime(); });
    });
  }

  var slider = $("[data-volume-slider]");
  var volumePercent = $("[data-volume-percent]");
  function paintVolume() {
    if (slider) { slider.style.setProperty("--value", slider.value + "%"); }
  }
  if (slider) {
    paintVolume();
    slider.addEventListener("input", function () {
      volumeTouchedAt = Date.now();
      paintVolume();
      if (volumePercent) { volumePercent.textContent = slider.value + "%"; }
      window.clearTimeout(volumeTimer);
      volumeTimer = window.setTimeout(function () { postPlayer({action: "volume", volume: slider.value}); }, 120);
    });
    slider.addEventListener("change", function () {
      volumeTouchedAt = Date.now();
      window.clearTimeout(volumeTimer);
      postPlayer({action: "volume", volume: slider.value});
    });
  }

  $all("[data-sleep-choice]").forEach(function (chip) {
    chip.addEventListener("click", function () {
      var choice = chip.getAttribute("data-sleep-choice");
      if (!latest || (!latest.hasSession && (!musicActive() || choice === "chapter"))) { showToast(T.startFirst, true); return; }
      haptic();
      setChoice("sleep-choice", choice);
      latest.sleepTimer = choice;
      pop(chip, 1.07);
      var stage = $("[data-now-playing]");
      if (stage) { stage.setAttribute("data-night", choice ? "1" : "0"); }
      updateBuddy();
      var moon = chip.closest(".quick-part").querySelector(".tile-icon svg");
      move(moon, [{transform: "none"}, {transform: "rotate(-28deg) scale(1.2)"}, {transform: "rotate(16deg)"}, {transform: "none"}], {duration: 620, easing: "ease-in-out"});
      latest.sleepRemaining = choice === "15" || choice === "30" ? Number(choice) * 60 : 0;
      latest.updatedAt = Date.now() / 1000;
      postPlayer({action: "sleep_timer", choice: choice}).then(function () {
        showToast(choice ? T.sleepSet : T.sleepOff);
      });
      renderLivePlayerTime();
    });
  });
  $all("[data-output-choice]").forEach(function (chip) {
    chip.addEventListener("click", function () {
      haptic();
      var output = chip.getAttribute("data-output-choice");
      setChoice("output-choice", output);
      pop(chip, 1.05);
      postPlayer({action: "output", output: output});
    });
  });
  $all("[data-profile-choice]").forEach(function (chip) {
    chip.addEventListener("click", function () {
      haptic();
      var name = chip.getAttribute("data-profile-choice");
      setChoice("profile-choice", name);
      pop(chip, 1.05);
      postPlayer({action: "profile", name: name}).then(function () {
        showToast(T.switchingProfile.replace("{name}", name));
        window.setTimeout(loadRecent, 8000);             /* the player fetches the other child's books */
      });
    });
  });
  var miniOpen = $("[data-mini-open]");
  if (miniOpen) { miniOpen.addEventListener("click", function () { activateTab("overview", false); }); }

  function refreshPlayerStatus() {
    fetch("/player/status?_=" + Date.now(), {credentials: "same-origin", cache: "no-store"})
      .then(function (response) { return response.ok ? response.json() : null; })
      .then(function (status) { if (status) { applyPlayerStatus(status); } })
      .catch(function () {});
  }
  var fallbackPollTimer = null;
  var sseStatusReceived = false;
  function startFallbackPolling() {
    if (fallbackPollTimer) { return; }
    fallbackPollTimer = window.setInterval(refreshPlayerStatus, 1500);
    refreshPlayerStatus();
  }
  function startPlayerEventStream() {
    if (!window.EventSource) { startFallbackPolling(); return; }
    try {
      var source = new EventSource("/player/events");
      source.onmessage = function (event) {
        try { applyPlayerStatus(JSON.parse(event.data)); sseStatusReceived = true; } catch (error) {}
      };
      source.onerror = function () {
        window.setTimeout(function () { if (!sseStatusReceived) { startFallbackPolling(); } }, 4000);
      };
    } catch (error) {
      startFallbackPolling();
    }
  }
  document.addEventListener("visibilitychange", function () {
    if (document.visibilityState === "visible") { refreshPlayerStatus(); }
  });

  /* ---------- settings save on change ---------- */
  function flipToggle(form, on) {
    var button = form.querySelector(".toggle-button");
    var input = form.querySelector('input[name="enabled"]');
    if (button) { button.classList.toggle("is-on", on); button.setAttribute("aria-pressed", on ? "true" : "false"); }
    if (input) { input.value = on ? "0" : "1"; }
  }
  function submitAsync(form) {
    var isToggle = form.classList.contains("toggle-form") && form.querySelector('input[name="enabled"]');
    var turningOn = isToggle ? form.querySelector('input[name="enabled"]').value === "1" : false;
    var body = new URLSearchParams(new FormData(form)).toString();
    if (isToggle) { haptic(); flipToggle(form, turningOn); }
    post(form.getAttribute("action"), body).then(function () {
      if (form.hasAttribute("data-reload")) { window.location.reload(); return; }
      showToast(form.getAttribute("data-done") || T.saved);
    }).catch(function (error) {
      if (isToggle) { flipToggle(form, !turningOn); }
      if (error.message !== "expired") { showToast(T.notSaved, true); }
    });
  }
  $all("form[data-async]").forEach(function (form) {
    form.addEventListener("submit", function (event) { event.preventDefault(); submitAsync(form); });
    if (form.hasAttribute("data-autosave")) {
      form.addEventListener("change", function () { submitAsync(form); });
    }
  });

  /* ---------- confirmations ---------- */
  function closeConfirmation(panelName, restoreFocus) {
    var panel = $('[data-confirm-panel="' + panelName + '"]');
    var trigger = $('[data-confirm-trigger="' + panelName + '"]');
    if (panel) { panel.hidden = true; }
    if (trigger) {
      trigger.setAttribute("aria-expanded", "false");
      if (restoreFocus) { trigger.focus(); }
    }
  }
  $all("[data-confirm-trigger]").forEach(function (trigger) {
    trigger.addEventListener("click", function () {
      var panelName = trigger.getAttribute("data-confirm-trigger");
      $all("[data-confirm-panel]").forEach(function (panel) { closeConfirmation(panel.getAttribute("data-confirm-panel"), false); });
      var panel = $('[data-confirm-panel="' + panelName + '"]');
      if (!panel) { return; }
      panel.hidden = false;
      trigger.setAttribute("aria-expanded", "true");
      var cancelButton = panel.querySelector("[data-confirm-cancel]");
      if (cancelButton) { cancelButton.focus(); }
    });
  });
  $all("[data-confirm-cancel]").forEach(function (button) {
    button.addEventListener("click", function () {
      var panel = button.closest("[data-confirm-panel]");
      if (panel) { closeConfirmation(panel.getAttribute("data-confirm-panel"), true); }
    });
  });
  $all("[data-dismiss]").forEach(function (button) {
    button.addEventListener("click", function () { var box = button.closest(".notice"); if (box) { box.remove(); } });
  });

  /* ---------- podcasts ---------- */
  var podcastRows = $("[data-podcast-rows]");
  function attachPodcastRemoveButtons() {
    $all("[data-remove-podcast-row]").forEach(function (button) {
      if (button.getAttribute("data-bound") === "1") { return; }
      button.setAttribute("data-bound", "1");
      button.addEventListener("click", function () {
        var row = button.closest(".podcast-row");
        if (row) { row.remove(); }
        if (podcastRows && !podcastRows.querySelector(".podcast-row")) { addPodcastRow(""); }
      });
    });
  }
  function addPodcastRow(value) {
    if (!podcastRows) { return; }
    var template = document.getElementById("podcast-row-template");
    var row = template.content.firstElementChild.cloneNode(true);
    var input = row.querySelector("input");
    input.value = value || "";
    podcastRows.appendChild(row);
    attachPodcastRemoveButtons();
    input.focus();
  }
  var addPodcastRowButton = $("[data-add-podcast-row]");
  if (addPodcastRowButton) { addPodcastRowButton.addEventListener("click", function () { addPodcastRow(""); }); }
  attachPodcastRemoveButtons();

  /* ---------- software update ---------- */
  var systemUpdatePollTimer = null;
  var softwareUpdateWasInstalling = false;
  /* the countdown runs on the phone, so it goes on while the web page itself restarts */
  var updateEnds = 0;
  var updateLasts = 0;
  function showUpdateClock() {
    var clock = $("[data-update-clock]");
    if (!clock) { return; }
    var running = softwareUpdateWasInstalling && updateLasts > 0;
    if (running && clock.hidden) { move(clock, [{opacity: 0, transform: "translateY(12px)"}, {opacity: 1, transform: "none"}], {duration: 420, easing: SOFT}); }
    clock.hidden = !running;
    if (!running) { return; }
    var left = Math.max(0, Math.round((updateEnds - Date.now()) / 1000));
    $("[data-update-label]").textContent = left ? T.readyIn : T.oneMoment;
    $("[data-update-time]").textContent = left ? Math.floor(left / 60) + ":" + twoDigit(left % 60) : T.almostDone;
    $("[data-update-bar]").style.width = (left ? Math.min(97, 100 * (1 - left / updateLasts)) : 97) + "%";
  }
  window.setInterval(showUpdateClock, 1000);
  function applySystemUpdateStatus(status) {
    var statusText = $("[data-system-update-status]");
    var description = $("[data-system-update-description]");
    var trigger = $("[data-system-update-trigger]");
    var versionText = $("[data-system-update-version]");
    var badge = $("[data-update-badge]");
    var latestVersion = status.latestVersion ? "v" + status.latestVersion : "";
    if (!statusText || !description) { return; }
    if (status.phase === "installing") {
      softwareUpdateWasInstalling = true;
      if (typeof status.remainingSeconds === "number") {
        var ends = Date.now() + status.remainingSeconds * 1000;
        if (status.remainingSeconds > 0 && Math.abs(ends - updateEnds) > 2500) { updateEnds = ends; }     /* no jumping by a second */
        updateLasts = status.expectedSeconds;
      }
    }
    if (softwareUpdateWasInstalling && (status.phase === "completed" || (status.phase === "current" && !status.updateAvailable))) {
      softwareUpdateWasInstalling = false;
      window.location.replace("/");
      return;
    }
    var updateServiceIsRestarting = softwareUpdateWasInstalling && status.phase === "available" && status.updateAvailable;
    if (status.phase === "installing") {
      statusText.textContent = latestVersion ? "Installing " + latestVersion + "..." : "Installing update...";
      description.textContent = status.message || "Installing the latest stable release. Chapter will restart its services when ready.";
    } else if (updateServiceIsRestarting) {
      statusText.textContent = "Finishing update...";
      description.textContent = "Chapter is restarting with the newly installed version.";
    } else if (status.phase === "failed") {
      softwareUpdateWasInstalling = false;
      statusText.textContent = "Update failed";
      description.textContent = status.message || "The software update did not finish.";
    } else if (status.phase === "error") {
      statusText.textContent = softwareUpdateWasInstalling ? "Finishing update..." : "Update check needs attention";
      description.textContent = softwareUpdateWasInstalling
        ? "Waiting for the Chapter web service to restart."
        : (status.message || "Chapter could not check for software updates.");
    } else if (status.updateAvailable) {
      statusText.textContent = latestVersion + " available";
      description.textContent = "A newer stable version of Chapter is ready to install.";
    } else {
      statusText.textContent = "Up to date";
      description.textContent = "";
    }
    description.hidden = !description.textContent.trim();
    showUpdateClock();
    if (badge) { badge.hidden = !(status.updateAvailable && !softwareUpdateWasInstalling); }
    if (versionText) { versionText.textContent = latestVersion || "the latest release"; }
    if (trigger) {
      trigger.hidden = softwareUpdateWasInstalling || !status.updateAvailable;
      var label = trigger.querySelector("span");
      if (label) { label.textContent = latestVersion ? "Update to " + latestVersion : "Update"; }
      if (trigger.hidden) { closeConfirmation("update", false); }
    }
    window.clearTimeout(systemUpdatePollTimer);
    systemUpdatePollTimer = window.setTimeout(
      refreshSystemUpdateStatus,
      softwareUpdateWasInstalling ? 2000 : (status.phase === "error" ? 5000 : 900000)
    );
  }
  function refreshSystemUpdateStatus() {
    fetch("/system/update/status", {credentials: "same-origin", cache: "no-store"})
      .then(function (response) { if (!response.ok) { throw new Error(); } return response.json(); })
      .then(applySystemUpdateStatus)
      .catch(function () {
        applySystemUpdateStatus({
          phase: "error",
          latestVersion: "",
          updateAvailable: false,
          message: "Chapter could not check for software updates. It will try again automatically."
        });
      });
  }

  /* ---------- start ---------- */
  var initial = document.getElementById("initial-status");
  if (initial) { try { applyPlayerStatus(JSON.parse(initial.textContent)); } catch (error) {} }
  activateTab(savedTab(), false);
  started = true;
  refreshSystemUpdateStatus();
  /* ---------- all well? ---------- */
  function updateHealth() {
    var box = $("[data-health]");
    if (!box) { return; }
    var bad = $all(".status-tile", box).filter(function (tile) { return tile.querySelector(".value.bad"); });
    box.setAttribute("data-ok", bad.length ? "0" : "1");
    var title = $("[data-health-title]");
    var words = bad.length ? T.needsLook : T.allFine;
    if (title.textContent !== words) { title.textContent = words; }
    var heat = $("[data-temperature]").textContent;
    var free = $("[data-memory-free]").textContent;
    $("[data-health-note]").textContent = bad.length
      ? bad.map(function (tile) { return tile.querySelector(".label").textContent; }).join(", ")
      : [heat, free === "\u2013" ? free : free + " " + T.free].filter(function (part) { return part !== "\u2013"; }).join(" \u00b7 ");
  }
  updateHealth();
  showRecent();
  /* ---------- memory and temperature ---------- */
  function refreshVitals() {
    if (document.hidden || document.body.getAttribute("data-tab") !== "overview" || !$("[data-memory-bar]")) { return; }
    fetch("/system/vitals", {credentials: "same-origin", cache: "no-store"})
      .then(function (response) { if (!response.ok) { throw new Error(); } return response.json(); })
      .then(function (now) {
        if (now.memoryTotal) {
          $("[data-memory-free]").textContent = (now.memoryTotal - now.memoryUsed) + " MB";
          $("[data-memory-used]").textContent = now.memoryUsed + " / " + now.memoryTotal + " MB";
          $("[data-memory-swapped]").textContent = now.swapped + " MB";
          $("[data-memory-bar]").style.width = Math.round(100 * now.memoryUsed / now.memoryTotal) + "%";
        }
        var heat = $("[data-temperature]");
        heat.textContent = now.temperature === null ? "\u2013" : now.temperature + " \u00b0C";
        heat.className = "value " + now.heat;
        updateHealth();
      })
      .catch(function () {});
  }
  window.setInterval(refreshVitals, 5000);

  var problemBox = document.querySelector("[data-problems]");
  var problemHtml = null;
  function refreshProblems() {
    if (document.hidden || !problemBox) { return; }
    fetch("/problems", {credentials: "same-origin", cache: "no-store"})
      .then(function (response) { if (!response.ok) { throw new Error(); } return response.text(); })
      .then(function (markup) {
        if (markup === problemHtml) { return; }          /* keep what the reader has opened */
        var first = problemHtml === null;
        problemHtml = markup;
        if (first && problemBox.childElementCount === (markup.match(/data-problem=/g) || []).length) { return; }
        problemBox.innerHTML = markup;
      })
      .catch(function () {});
  }
  refreshProblems();
  window.setInterval(refreshProblems, 20000);
  document.addEventListener("visibilitychange", refreshProblems);
  startPlayerEventStream();
  refreshPlayerStatus();
  window.setInterval(renderLivePlayerTime, 1000);
  if ("serviceWorker" in navigator && window.isSecureContext) {
    navigator.serviceWorker.register("/sw.js").catch(function () {});
  }
})();
"""


def script(csrf_field_name: str) -> str:
    return SCRIPT.replace("__CSRF_FIELD__", csrf_field_name)


# Texts the script shows itself (translated by setup_server before sending).
SCRIPT_TEXTS = {
    "nothingPlaying": "Nothing playing",
    "play": "Play",
    "pause": "Pause",
    "saved": "Saved",
    "notSaved": "Not saved – is the player on?",
    "unreachable": "The player does not answer",
    "minutesLeft": "{n} min left",
    "atChapterEnd": "at the end of the chapter",
    "sleepSet": "Night timer set",
    "sleepOff": "Night timer off",
    "startFirst": "Start a book first",
    "switchingProfile": "Switching to {name}",
    "battery": "Battery",
    "charging": "charging",
    "music": "Music",
    "musicHere": "Music on Franz",
    "chapter": "Chapter",
    "playingNow": "Playing now",
    "upNext": "Up next",
    "finished": "Finished",
    "left": "{t} left",
    "listenNow": "Listen now",
    "listenNext": "Listen next",
    "notNext": "Not next",
    "nextSet": "Starts after this book",
    "nextOff": "Nothing planned next",
    "chooseBook": "Choose a book",
    "allFine": "Everything is fine",
    "needsLook": "Something needs a look",
    "free": "free",
    "freeToday": "No limit today",
    "enoughToday": "Enough for today",
    "stillLeft": "{time} left",
    "ofToday": "of {time} today",
    "moreTime": "{n} more minutes",
    "goOn": "Go on listening",
    "allBooks": "All books",
    "books": "Books",
    "inFolder": "{n} books",
    "heard": "{n} heard",
    "noHits": "No book found",
    "noBooks": "No books here yet. Is Audiobookshelf connected?",
    "readyIn": "Ready in about",
    "oneMoment": "One more moment",
    "almostDone": "Almost done",
    "wakeFranz": "Wake Franz",
    "helloFranz": "Say hello to Franz",
    "fetching": "Franz is getting the book",
}
