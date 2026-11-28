"""Paleta e utilitários compartilhados pelos SVGs do perfil (tema cyberpunk amarelo + ciano)."""

from html import escape
from string import Template

BG = "#0b0b0b"
PANEL = "#141414"
LINE = "#2a2a2a"
BORDER = "#333333"  # bordas dos cards: neutras, o destaque fica nos detalhes
SOFT = "#a0a0a0"    # texto secundário um pouco mais claro que MUTED
# Papéis das cores: amarelo = identidade, ciano = dados, vermelho = só alertas, resto em cinza.
YEL = "#fcee0a"
CYAN = "#00f0ff"
RED = "#ff003c"
TEXT = "#e6e6e6"
MUTED = "#7a7a7a"
FONT = "'JetBrains Mono','Fira Code','Cascadia Code',Consolas,'Courier New',monospace"

# Largura aproximada de um caractere monoespaçado, como fração do tamanho da fonte.
CHAR = 0.6


def esc(text):
    return escape(str(text), quote=True)


def css(source):
    """CSS com $YEL, $CYAN etc. substituídos pelas cores da paleta."""
    return Template(source).substitute(
        BG=BG, PANEL=PANEL, LINE=LINE, YEL=YEL, CYAN=CYAN, RED=RED, TEXT=TEXT, MUTED=MUTED, FONT=FONT
    )


# Animações reutilizadas: aparecer (.o), cursor piscando (.cur) e respeito a "reduzir movimento".
BASE_CSS = css(
    """
text{font-family:$FONT;white-space:pre}
.o{opacity:0;animation:o .01s linear forwards}
@keyframes o{to{opacity:1}}
.cur{animation:bl 1s steps(1) infinite}
@keyframes bl{50%{opacity:0}}
@media (prefers-reduced-motion: reduce){
  *{animation:none!important}
  .o{opacity:1}
  .tp{display:none}
}
"""
)


def cut(x, y, w, h, c):
    """Retângulo com os cantos superior-esquerdo e inferior-direito cortados."""
    return f"M{x + c},{y} H{x + w} V{y + h - c} L{x + w - c},{y + h} H{x} V{y + c} Z"


def scanlines(w, h, opacity=0.035):
    return (
        '<defs><pattern id="sl" width="4" height="4" patternUnits="userSpaceOnUse">'
        f'<rect width="4" height="1" fill="#ffffff" opacity="{opacity}"/></pattern></defs>'
        f'<rect width="{w}" height="{h}" fill="url(#sl)" pointer-events="none"/>'
    )


def glow_filter(fid="gw", blur=4):
    return (
        f'<filter id="{fid}" x="-40%" y="-40%" width="180%" height="180%">'
        f'<feGaussianBlur stdDeviation="{blur}" result="b"/>'
        '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
    )


def hazard(x, y, w, h, pid="hz"):
    """Faixa de listras diagonais amarelas e pretas."""
    return (
        f'<defs><pattern id="{pid}" width="14" height="14" patternUnits="userSpaceOnUse" '
        f'patternTransform="rotate(45)"><rect width="7" height="14" fill="{YEL}"/></pattern></defs>'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#{pid})" opacity=".9"/>'
    )


def spans(parts):
    """[(cor, texto), ...] -> <tspan>s."""
    return "".join(f'<tspan fill="{c}">{esc(t)}</tspan>' for c, t in parts)


def svg(w, h, body, label, extra_css=""):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-label="{esc(label)}"><title>{esc(label)}</title>'
        f"<style>{BASE_CSS}{extra_css}</style>{body}</svg>\n"
    )
