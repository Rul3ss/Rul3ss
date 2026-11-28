"""Gera os SVGs animados fixos do perfil em assets/.

Uso:  python scripts/assets.py
Rode de novo sempre que mudar algum texto daqui ou o nome em perfil.json.
"""

import json
import math
from pathlib import Path

from cyber import (
    BG, BORDER, CHAR, CYAN, LINE, MUTED, PANEL, RED, SOFT, TEXT, YEL,
    css, cut, esc, glow_filter, hazard, scanlines, spans, svg,
)

ROOT = Path(__file__).resolve().parent.parent
CONFIG = json.loads((ROOT / "perfil.json").read_text(encoding="utf-8"))
OUT = ROOT / "assets"

HOST = "lucas@neon-grid"

# Títulos das seções, na ordem em que aparecem no README.
SECOES = ["SOBRE_MIM", "STACK", "PROJETOS", "ESTATISTICAS", "CONTRIBUICOES"]


# --------------------------------------------------------------------------- terminal
def terminal():
    W, H = 1000, 400
    fs = 16
    cw = fs * CHAR
    x0 = 30
    prompt = [(SOFT, HOST), (MUTED, ":"), (CYAN, "~"), (MUTED, "$ ")]
    px = x0 + len(HOST + ":~$ ") * cw

    body = []
    t = 0.4

    def comando(y, cmd):
        nonlocal t
        n = len(cmd)
        dur = n * 0.07
        body.append(f'<text x="{x0}" y="{y}" font-size="{fs}" class="o" style="animation-delay:{t:.2f}s">'
                    f'{spans(prompt + [(TEXT, cmd)])}</text>')
        w = n * cw + 14
        body.append(f'<rect class="tp" x="{px:.1f}" y="{y - fs - 2}" width="{w:.1f}" height="{fs + 8}" fill="{BG}" '
                    f'style="animation:tp{n} {dur:.2f}s steps({n}) {t + 0.3:.2f}s forwards"/>')
        keyframes.add(f"@keyframes tp{n}{{to{{transform:translateX({w:.1f}px)}}}}")
        t += 0.3 + dur + 0.25

    def saida(y, html, size=fs, extra=""):
        nonlocal t
        body.append(f'<text x="{x0}" y="{y}" font-size="{size}" class="o" style="animation-delay:{t:.2f}s" {extra}>{html}</text>')
        t += 0.25

    keyframes = set()

    # janela
    body.append(f'<path d="{cut(1, 1, W - 2, H - 2, 22)}" fill="{BG}" stroke="{YEL}" stroke-width="2"/>')
    body.append(f'<path d="M23,1 H{W - 1} V44 H1 V23 Z" fill="{YEL}"/>')
    body.append(f'<text x="40" y="29" font-size="14" font-weight="700" fill="{BG}">{esc(HOST.upper())} // ~ // BASH</text>')
    body.append(f'<rect x="{W - 122}" y="17" width="12" height="12" fill="{BG}"/>')
    body.append(f'<text x="{W - 30}" y="29" font-size="14" font-weight="700" fill="{BG}" text-anchor="end">ONLINE</text>')

    # d20 em wireframe (lado direito)
    cx, cy, r = 840, 190, 92
    hexa = [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in (-90, -30, 30, 90, 150, 210)]
    rt = r * 0.56
    tri = [(cx + rt * math.cos(math.radians(a)), cy + rt * math.sin(math.radians(a))) for a in (-90, 30, 150)]
    pts = lambda p: " ".join(f"{x:.1f},{y:.1f}" for x, y in p)
    arestas = [(0, 0), (0, 1), (0, 5), (1, 1), (1, 2), (1, 3), (2, 3), (2, 4), (2, 5)]
    linhas = "".join(f'<line x1="{tri[a][0]:.1f}" y1="{tri[a][1]:.1f}" x2="{hexa[b][0]:.1f}" y2="{hexa[b][1]:.1f}"/>' for a, b in arestas)
    body.append(f"<defs>{glow_filter('gw', 5)}</defs>")
    body.append(f'<circle cx="{cx}" cy="{cy}" r="122" fill="none" stroke="{CYAN}" stroke-opacity=".35" stroke-dasharray="3 11" class="spin"/>')
    body.append(
        f'<g class="float"><g filter="url(#gw)" fill="none" stroke="{CYAN}" stroke-width="2" stroke-linejoin="round">'
        f'<polygon points="{pts(hexa)}"/><polygon points="{pts(tri)}"/>{linhas}</g>'
        f'<text x="{cx}" y="{cy + 12}" font-size="28" font-weight="800" fill="{YEL}" text-anchor="middle">20</text></g>'
    )
    body.append(f'<text x="{cx}" y="352" font-size="13" fill="{MUTED}" text-anchor="middle">// back-end · ia · rpg</text>')

    # sessão
    comando(88, "whoami")
    nome = esc(CONFIG["nome"].upper())
    body.append(
        f'<g class="o" style="animation-delay:{t:.2f}s" font-size="34" font-weight="800">'
        f'<text x="{x0}" y="128" fill="{CYAN}" class="gc">{nome}</text>'
        f'<text x="{x0}" y="128" fill="{RED}" class="gr">{nome}</text>'
        f'<text x="{x0}" y="128" fill="{YEL}" class="gb">{nome}</text></g>'
    )
    t += 0.35
    comando(168, "cat foco.txt")
    saida(196, spans([(TEXT, "Full Stack"), (MUTED, "  //  "), (CYAN, "Back-end"), (MUTED, "  //  "), (TEXT, "Inteligência Artificial")]))
    comando(236, "./rolar.sh --d20")
    saida(264, spans([(MUTED, "[d20] >> "), (CYAN, "20"), (MUTED, " :: "), (RED, "ACERTO CRÍTICO")]))
    comando(304, "./boot_carreira.sh")

    # barra de carregamento segmentada
    body.append(f'<text x="{x0}" y="332" font-size="{fs}" fill="{MUTED}" class="o" style="animation-delay:{t:.2f}s">[</text>')
    for i in range(20):
        body.append(f'<rect x="{44 + i * 14}" y="319" width="11" height="15" fill="{CYAN}" class="o" '
                    f'style="animation-delay:{t + 0.08 * i:.2f}s"/>')
    t += 0.08 * 20
    body.append(f'<text x="326" y="332" font-size="{fs}" class="o" style="animation-delay:{t:.2f}s">'
                f'{spans([(MUTED, "] "), (CYAN, "100%")])}</text>')
    t += 0.3
    body.append(f'<text x="410" y="332" font-size="{fs}" class="o" style="animation-delay:{t:.2f}s">'
                f'{spans([(YEL, "[ OK ] "), (TEXT, "pronto pra novos desafios")])}</text>')
    t += 0.4
    body.append(f'<text x="{x0}" y="372" font-size="{fs}" class="o" style="animation-delay:{t:.2f}s">{spans(prompt)}</text>')
    body.append(f'<g class="o" style="animation-delay:{t:.2f}s"><rect x="{px:.1f}" y="358" width="10" height="18" fill="{YEL}" class="cur"/></g>')

    body.append(scanlines(W, H))

    extra = css(
        """
.spin{transform-box:fill-box;transform-origin:center;animation:sp 30s linear infinite}
@keyframes sp{to{transform:rotate(360deg)}}
.float{animation:fl 7s ease-in-out infinite}
@keyframes fl{50%{transform:translateY(-5px)}}
.gc,.gr{opacity:0}
.gc{animation:gc 9s steps(1) infinite}
.gr{animation:gr 9s steps(1) infinite}
.gb{animation:gb 9s steps(1) infinite}
@keyframes gc{0%,95%{opacity:0;transform:none}95.5%{opacity:.9;transform:translate(-4px,-1px)}96.8%{opacity:.9;transform:translate(3px,1px)}98%,100%{opacity:0;transform:none}}
@keyframes gr{0%,95%{opacity:0;transform:none}95.5%{opacity:.9;transform:translate(4px,1px)}96.8%{opacity:.9;transform:translate(-3px,0)}98%,100%{opacity:0;transform:none}}
@keyframes gb{0%,95.5%{transform:none}96%{transform:translate(2px,0)}97%{transform:translate(-2px,0)}98%,100%{transform:none}}
"""
    ) + "".join(sorted(keyframes))
    return svg(W, H, "".join(body), f"{HOST}:~$ whoami — {CONFIG['nome']}", extra)


# --------------------------------------------------------------------------- editor
KW, DEC, ID, STR, PUN, COM, TYP = SOFT, YEL, TEXT, CYAN, MUTED, MUTED, CYAN

CODIGO = [
    [(KW, "import "), (PUN, "{ "), (ID, "Module"), (PUN, " } "), (KW, "from "), (STR, "'@nestjs/common'"), (PUN, ";")],
    [],
    [(DEC, "@Module"), (PUN, "({")],
    [(ID, "  imports"), (PUN, ": ["), (TYP, "EngComputacao"), (PUN, ", "), (TYP, "InteligenciaArtificial"), (PUN, "],")],
    [(ID, "  controllers"), (PUN, ": ["), (TYP, "FullStackController"), (PUN, "],")],
    [(ID, "  providers"), (PUN, ": ["), (TYP, "BackendService"), (PUN, ", "), (TYP, "ApiService"), (PUN, ", "), (TYP, "DbService"), (PUN, "],")],
    [(ID, "  exports"), (PUN, ": ["), (TYP, "CafeService"), (PUN, "],")],
    [(PUN, "})")],
    [(KW, "export class "), (YEL, "LucasModule"), (PUN, " {}")],
    [],
    [(COM, "// TODO: rolar iniciativa antes do deploy")],
]


def editor():
    W, H = 560, 372
    body = [f'<path d="{cut(1, 1, W - 2, H - 2, 16)}" fill="{BG}" stroke="{BORDER}" stroke-width="2"/>']
    body.append(f'<path d="M17,1 H{W - 1} V38 H1 V17 Z" fill="{PANEL}"/>')
    body.append(f'<path d="M1,17 L17,1 H60 L48,9 H11 L1,25 Z" fill="{YEL}"/>')
    body.append(f'<text x="22" y="27" font-size="12" font-weight="700" fill="{SOFT}">EDITOR</text>')
    body.append(f'<text x="80" y="27" font-size="12" fill="{MUTED}">// lucas.module.ts</text>')
    # abas
    body.append(f'<rect x="1" y="38" width="{W - 2}" height="32" fill="{PANEL}"/>')
    body.append(f'<rect x="1" y="38" width="172" height="32" fill="{BG}"/><rect x="1" y="38" width="172" height="2" fill="{YEL}"/>')
    body.append(f'<text x="14" y="59" font-size="11" font-weight="800" fill="{CYAN}">TS</text>')
    body.append(f'<text x="36" y="59" font-size="13" fill="{TEXT}">lucas.module.ts</text>')
    body.append(f'<text x="190" y="59" font-size="13" fill="{MUTED}">rpg.service.ts</text>')
    body.append(f'<rect x="1" y="70" width="{W - 2}" height="1" fill="{LINE}"/>')

    for i, linha in enumerate(CODIGO):
        y = 98 + i * 22
        body.append(f'<text x="34" y="{y}" font-size="12" fill="{MUTED}" opacity=".55" text-anchor="end">{i + 1}</text>')
        if linha:
            body.append(f'<text x="48" y="{y}" font-size="13.5" class="ln" style="animation-delay:{0.3 + i * 0.22:.2f}s">{spans(linha)}</text>')

    y_cur = 98 + (len(CODIGO) - 1) * 22
    x_cur = 48 + len("// TODO: rolar iniciativa antes do deploy") * 13.5 * CHAR + 4
    body.append(f'<g class="o" style="animation-delay:{0.3 + len(CODIGO) * 0.22:.2f}s">'
                f'<rect x="{x_cur:.1f}" y="{y_cur - 13}" width="8" height="17" fill="{YEL}" class="cur"/></g>')

    # barra de status
    body.append(f'<path d="M1,340 H{W - 1} V{H - 17} L{W - 17},{H - 1} H1 Z" fill="{PANEL}"/>')
    body.append(f'<rect x="1" y="340" width="{W - 2}" height="1" fill="{LINE}"/>')
    body.append(f'<text x="14" y="360" font-size="12">{spans([(SOFT, "⎇ main   "), (CYAN, "✓ build ok"), (MUTED, "   0 bugs (por enquanto)")])}</text>')
    body.append(f'<text x="{W - 28}" y="360" font-size="12" fill="{MUTED}" text-anchor="end">TypeScript</text>')
    body.append(scanlines(W, H, 0.03))

    extra = """
.ln{opacity:0;animation:ln .35s ease-out forwards}
@keyframes ln{from{opacity:0;transform:translateX(-6px)}to{opacity:1;transform:none}}
@media (prefers-reduced-motion: reduce){.ln{opacity:1}}
"""
    return svg(W, H, "".join(body), "lucas.module.ts", extra)


# --------------------------------------------------------------------------- títulos
def titulo(n, nome):
    W, H = 1000, 64
    fs = 22
    body = [f'<path d="{cut(1, 1, W - 2, H - 2, 14)}" fill="{BG}" stroke="{LINE}" stroke-width="2"/>']
    body.append(f'<path d="M15,1 H84 L68,{H - 1} H1 V15 Z" fill="{YEL}"/>')
    body.append(f'<text x="22" y="41" font-size="24" font-weight="800" fill="{BG}">{n:02d}</text>')
    label = spans([(MUTED, "// "), (TEXT, nome), (CYAN, "()")])
    body.append(f'<text x="96" y="40" font-size="{fs}" font-weight="700">{label}</text>')
    fim = 96 + len(f"// {nome}()") * fs * CHAR
    x1 = fim + 24
    x2 = W - 110
    body.append(
        f'<defs><linearGradient id="lg" x1="0" x2="1"><stop offset="0" stop-color="{YEL}"/>'
        f'<stop offset="1" stop-color="{YEL}" stop-opacity="0"/></linearGradient></defs>'
    )
    # a linha "se desenha" uma única vez ao carregar, e depois fica parada
    body.append(f'<rect x="{x1:.1f}" y="32" width="{x2 - x1:.1f}" height="2" fill="url(#lg)" class="draw"/>')
    body.append(f'<text x="{W - 24}" y="38" font-size="12" fill="{MUTED}" text-anchor="end">[SEC_{n:02d}]</text>')
    body.append(scanlines(W, H, 0.03))
    extra = """
.draw{transform-box:fill-box;transform-origin:left;animation:dr 1.2s cubic-bezier(.6,0,.2,1) .2s both}
@keyframes dr{from{transform:scaleX(0)}to{transform:scaleX(1)}}
"""
    return svg(W, H, "".join(body), f"{n:02d}. {nome.lower()}()", extra)


# --------------------------------------------------------------------------- rodapé
def rodape():
    W, H = 1000, 130
    fs = 17
    body = [f'<path d="{cut(1, 1, W - 2, H - 2, 18)}" fill="{BG}" stroke="{BORDER}" stroke-width="2"/>']
    prompt = [(SOFT, HOST), (MUTED, ":"), (CYAN, "~"), (MUTED, "$ ")]
    body.append(f'<text x="30" y="46" font-size="{fs}">{spans(prompt + [(TEXT, "exit")])}</text>')
    msg = [(RED, "[ CONEXÃO ENCERRADA ] "), (TEXT, "valeu pela visita, volte sempre ;)")]
    body.append(f'<text x="30" y="80" font-size="{fs}">{spans(msg)}</text>')
    fim = 30 + len("[ CONEXÃO ENCERRADA ] valeu pela visita, volte sempre ;)") * fs * CHAR
    body.append(f'<rect x="{fim + 6:.1f}" y="65" width="10" height="19" fill="{YEL}" class="cur"/>')
    body.append(f'<text x="{W - 30}" y="80" font-size="13" fill="{MUTED}" text-anchor="end">[ processo finalizado com código 0 ]</text>')
    body.append(hazard(30, 100, 220, 10))
    body.append(f'<rect x="262" y="104" width="{W - 292}" height="2" fill="{LINE}"/>')
    body.append(scanlines(W, H, 0.03))
    return svg(W, H, "".join(body), "Valeu pela visita!")


def main():
    OUT.mkdir(exist_ok=True)
    arquivos = {"terminal.svg": terminal(), "editor.svg": editor(), "rodape.svg": rodape()}
    for i, nome in enumerate(SECOES, 1):
        arquivos[f"h-{nome.lower()}.svg"] = titulo(i, nome)
    for nome, conteudo in arquivos.items():
        (OUT / nome).write_text(conteudo, encoding="utf-8")
        print("gerado", OUT.name + "/" + nome)


if __name__ == "__main__":
    main()
