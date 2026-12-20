#!/usr/bin/env python3
"""Build assets/graph.svg, the project graph in the profile README.

Node size follows GitHub stars (fetched with `gh`); traits below are the
cross-links the animation cycles through. Reuses the font in terminal.svg.
Usage: python3 scripts/build_graph.py
"""
import json, math, re, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
W, H = 720, 590
CENTER = (320, 262)

# label, GitHub repo name (None = organization), x, y, side the label sits on
HUBS = {
    "agents": (232, 148, [("polyharness", "polyharness", 176, 84, "l"),
                          ("deepdive", "deepdive", 148, 130, "l"),
                          ("ai-agent-map", "ai-agent-map", 138, 176, "l")]),
    "apps": (222, 330, [("owlscope", "owlscope", 130, 240, "l"),
                        ("cuvee", "cuvee", 122, 286, "l"),
                        ("podcast2go", "podcast2go", 124, 332, "l"),
                        ("ArtWise", "ArtWise-ChatGPT-App", 136, 378, "l"),
                        ("livebrief", "livebrief", 166, 424, "l")]),
    "tools": (416, 160, [("ai-hackathon-guide", "ai-hackathon-guide", 462, 84, "r"),
                         ("claude-code-toolkit", "claude-code-toolkit", 498, 126, "r"),
                         ("anti-vibe-writing", "anti-vibe-writing", 518, 170, "r"),
                         ("hardstock-design", "hardstock-design", 526, 214, "r"),
                         ("crypto-trident", "crypto-trident", 526, 258, "r")]),
    "creative": (420, 356, [("VibeRave", "VibeRave", 522, 310, "r"),
                            ("VibeRave-Live", "VibeRave-Live", 514, 352, "r"),
                            ("GRAVOFF", "gravoff", 500, 394, "r"),
                            ("pixel-story-video-skill", "pixel-story-video-skill", 476, 436, "r")]),
    "orgs": (320, 424, [("Freead-Life", None, 222, 490, "b"),
                        ("agentagora", None, 320, 502, "b"),
                        ("VCbrain", None, 418, 490, "b")]),
}
TRAITS = [
    ("voice", ["podcast2go", "livebrief", "pixel-story-video-skill", "VibeRave-Live", "VibeRave"]),
    ("claude-code", ["pixel-story-video-skill", "hardstock-design", "anti-vibe-writing", "claude-code-toolkit"]),
    ("discovery", ["owlscope", "ai-agent-map", "ai-hackathon-guide", "agentagora"]),
    ("self-improving", ["polyharness", "cuvee"]),
]
SLOT = 5  # seconds per trait


def stars():
    out = subprocess.run(["gh", "repo", "list", "weijt606", "--limit", "200", "--visibility", "public",
                          "--json", "name,stargazerCount"], capture_output=True, text=True, check=True).stdout
    return {r["name"]: r["stargazerCount"] for r in json.loads(out)}


def curve(a, b, pull):
    """Quadratic curve whose control point is pulled toward the center."""
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    cx, cy = mx + (CENTER[0] - mx) * pull, my + (CENTER[1] - my) * pull
    return f"M{a[0]} {a[1]}Q{cx:.0f} {cy:.0f} {b[0]} {b[1]}"


def label(name, x, y, r, side, cls):
    dx, dy, anchor = {"l": (-r - 8, 6, "end"), "r": (r + 8, 6, "start"), "b": (0, r + 20, "middle")}[side]
    return f'<text class="{cls}" x="{x + dx:.0f}" y="{y + dy:.0f}" text-anchor="{anchor}">{name}</text>'


def main():
    font = re.search(r"@font-face\{.*?\}", (ROOT / "assets/terminal.svg").read_text()).group(0)
    star = stars()
    nodes, edges, dots, hubs = {}, [], [], []
    for hub, (hx, hy, leaves) in HUBS.items():
        edges.append(f'<path class="trunk" d="{curve(CENTER, (hx, hy), 0)}"/>')
        hubs.append(f'<rect class="hub" x="{hx - 4}" y="{hy - 4}" width="8" height="8"/>'
                    f'<text class="hl" x="{hx}" y="{hy - 11}" text-anchor="middle">{hub}/</text>')
        for name, repo, x, y, side in leaves:
            r = 5 if repo is None else 4 + 0.65 * math.sqrt(star[repo])
            nodes[name] = (x, y, r, side)
            edges.append(f'<path class="edge" d="{curve((hx, hy), (x, y), 0.08)}"/>')
            cls = "node org" if repo is None else "node"
            dots.append(f'<circle class="{cls}" cx="{x}" cy="{y}" r="{r:.1f}"/>' + label(name, x, y, r, side, "nl"))

    queries = []
    for i, (trait, members) in enumerate(TRAITS):
        g = [f'<g class="q q{i}">']
        for a, b in zip(members, members[1:]):
            g.append(f'<path class="link" pathLength="1" d="{curve(nodes[a][:2], nodes[b][:2], 0.45)}"/>')
        for m in members:
            x, y, r, side = nodes[m]
            g.append(f'<circle class="hit" cx="{x}" cy="{y}" r="{r:.1f}"/>'
                     f'<circle class="ring" cx="{x}" cy="{y}" r="{r + 4:.1f}"/>' + label(m, x, y, r, side, "on"))
        g.append(f'<text class="cmd" x="40" y="571">graph --trait {trait}</text>'
                 f'<text class="count" x="696" y="571" text-anchor="end">{len(members)} linked</text></g>')
        queries.append("".join(g))

    total, on = SLOT * len(TRAITS), 100 / len(TRAITS)
    delays = "".join(f".q{i},.q{i} .link{{animation-delay:{i * SLOT}s}}" for i in range(len(TRAITS)))
    css = f"""{font}
text{{font-family:"VT323","Courier New",monospace;font-size:20px;white-space:pre}}
path{{fill:none}}
.trunk{{stroke:#3fbf5f;stroke-width:1.5;opacity:.55}}.edge{{stroke:#4f6b56;opacity:.75}}
.hub{{fill:#3fbf5f}}.hl{{fill:#6f9478;stroke:#0a0e0b;stroke-width:5px;paint-order:stroke}}
.node{{fill:#6f9478}}.org{{fill:#0a0e0b;stroke:#6f9478;stroke-width:2}}.nl{{fill:#9fb8a4}}
.link{{stroke:#ffcc66;stroke-width:1.5;stroke-dasharray:1;animation:draw {total}s ease-out infinite backwards}}
.hit{{fill:#ffcc66}}.ring{{fill:none;stroke:#ffcc66;opacity:.5}}.on{{fill:#e9ffdc}}
.cmd{{fill:#5cff8a}}.count{{fill:#ffcc66}}
.q{{opacity:0;animation:show {total}s linear infinite}}{delays}
@keyframes show{{0%{{opacity:0}}1.5%,{on - 1.5:g}%{{opacity:1}}{on:g}%,100%{{opacity:0}}}}
@keyframes draw{{0%{{stroke-dashoffset:1}}7%,100%{{stroke-dashoffset:0}}}}
@media (prefers-reduced-motion:reduce){{.q,.link{{animation:none}}.q0{{opacity:1}}}}"""
    cx, cy = CENTER
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Graph of weijt606's projects">
<defs><style>{css}</style>
<pattern id="scan" width="1" height="3" patternUnits="userSpaceOnUse"><rect width="1" height="1" fill="#000" opacity="0.22"/></pattern></defs>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="8" fill="#0a0e0b" stroke="#1d2b21"/>
<text x="24" y="30" fill="#4f6b56">weijt606@mars — graph</text><text x="696" y="30" fill="#4f6b56" text-anchor="end">node size = stars</text>
<path d="M1 42H{W - 1}M1 548H{W - 1}" stroke="#1d2b21"/>
{"".join(edges)}
{"".join(dots)}
{"".join(hubs)}
<text x="24" y="571" fill="#3fbf5f">$</text>
{chr(10).join(queries)}
<rect x="{cx - 42}" y="{cy - 15}" width="84" height="30" fill="#0a0e0b" stroke="#5cff8a" stroke-width="1.5"/>
<text x="{cx}" y="{cy + 6}" fill="#5cff8a" text-anchor="middle">weijt606</text>
<rect width="{W}" height="{H}" rx="8" fill="url(#scan)"/>
</svg>
"""
    (ROOT / "assets/graph.svg").write_text(svg)


if __name__ == "__main__":
    main()
