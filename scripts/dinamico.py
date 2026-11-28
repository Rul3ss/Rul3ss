"""Gera os SVGs que dependem dos seus dados do GitHub (roda no GitHub Actions).

Gera em dist/:
  stats.svg          números do último ano + streaks
  langs.svg          linguagens mais usadas nos seus repositórios
  repo-1.svg ...     um card por projeto listado em perfil.json
  contribuicoes.svg  gráfico de contribuições em 0 e 1 sendo "compilado"

Uso:
  GITHUB_TOKEN=... python scripts/dinamico.py          (dados reais)
  python scripts/dinamico.py --publico --out pasta      (seus dados reais sem token, para a prévia local)
  python scripts/dinamico.py --demo --out pasta         (dados de exemplo)
"""

import argparse
import datetime as dt
import json
import os
import random
import urllib.request
from pathlib import Path

from cyber import (
    BG, BORDER, CHAR, CYAN, LINE, MUTED, PANEL, SOFT, TEXT, YEL,
    cut, esc, glow_filter, scanlines, spans, svg,
)

ROOT = Path(__file__).resolve().parent.parent
CONFIG = json.loads((ROOT / "perfil.json").read_text(encoding="utf-8"))
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]

QUERY = """
query($login: String!) {
  user(login: $login) {
    login
    followers { totalCount }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date weekday contributionCount contributionLevel } }
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      totalCount
      nodes {
        name
        stargazerCount
        primaryLanguage { name color }
        languages(first: 10, orderBy: { field: SIZE, direction: DESC }) { edges { size node { name color } } }
      }
    }
  }
}
"""

NIVEL = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}


# --------------------------------------------------------------------------- dados
def buscar(usuario, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": usuario}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": "perfil-cyber"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        resp = json.load(r)
    if resp.get("errors"):
        raise SystemExit(f"Erro da API do GitHub: {resp['errors']}")
    u = resp["data"]["user"]
    cc = u["contributionsCollection"]
    dias = [
        {"data": d["date"], "dia_semana": d["weekday"], "qtd": d["contributionCount"], "nivel": NIVEL[d["contributionLevel"]]}
        for w in cc["contributionCalendar"]["weeks"]
        for d in w["contributionDays"]
    ]
    return {
        "total": cc["contributionCalendar"]["totalContributions"],
        "commits": cc["totalCommitContributions"] + cc["restrictedContributionsCount"],
        "prs": cc["totalPullRequestContributions"],
        "issues": cc["totalIssueContributions"],
        "estrelas": sum(r["stargazerCount"] for r in u["repositories"]["nodes"]),
        "repos": u["repositories"]["totalCount"],
        "dias": dias,
        "repositorios": u["repositories"]["nodes"],
    }


def _get(url, accept="application/vnd.github+json"):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (perfil-cyber)", "Accept": accept})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


CACHE = ROOT / ".cache" / "dados-publicos.json"


def publico(usuario):
    """Dados reais sem token, só para a prévia local.

    A API sem token aceita 60 chamadas por hora. Se o limite estourar, usa a última
    leitura salva em .cache/ e atualiza só o gráfico de contribuições (que não tem limite).
    """
    import urllib.error

    dias = contribuicoes_publicas(usuario)
    try:
        dados = api_publica(usuario)
        CACHE.parent.mkdir(exist_ok=True)
        CACHE.write_text(json.dumps(dados), encoding="utf-8")
    except urllib.error.HTTPError as e:
        if not CACHE.exists():
            raise SystemExit(f"API do GitHub recusou ({e.code}) e não há cache. Tente de novo em 1 hora.")
        print(f"aviso: API do GitHub recusou ({e.code}); usando dados salvos em {CACHE.name}")
        dados = json.loads(CACHE.read_text(encoding="utf-8"))
    dados["dias"] = dias
    dados["total"] = sum(d["qtd"] for d in dias)
    return dados


def contribuicoes_publicas(usuario):
    import re

    html = _get(f"https://github.com/users/{usuario}/contributions", "text/html")
    qtd_por_id = {}
    for m in re.finditer(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]*)</tool-tip>', html):
        n = re.match(r"(\d+) contribution", m.group(2))
        qtd_por_id[m.group(1)] = int(n.group(1)) if n else 0
    dias = []
    for m in re.finditer(r"<td[^>]*data-date[^>]*>", html):
        tag = m.group(0)
        data = re.search(r'data-date="([^"]+)"', tag).group(1)
        nivel = int(re.search(r'data-level="(\d)"', tag).group(1))
        ident = re.search(r'id="([^"]+)"', tag).group(1)
        dia_semana = (dt.date.fromisoformat(data).weekday() + 1) % 7
        dias.append({"data": data, "dia_semana": dia_semana, "qtd": qtd_por_id.get(ident, 0), "nivel": nivel})
    return dias


def api_publica(usuario):
    api = "https://api.github.com"
    repos =[r for r in json.loads(_get(f"{api}/users/{usuario}/repos?per_page=100&type=owner")) if not r["fork"]]
    repositorios = []
    for r in repos:
        langs = json.loads(_get(f"{api}/repos/{usuario}/{r['name']}/languages"))
        repositorios.append({
            "name": r["name"],
            "stargazerCount": r["stargazers_count"],
            "primaryLanguage": {"name": r["language"], "color": ""} if r["language"] else None,
            "languages": {"edges": [{"size": s, "node": {"name": n, "color": ""}} for n, s in langs.items()]},
        })

    desde = (dt.date.today() - dt.timedelta(days=365)).isoformat()
    def contar(q, tipo="issues"):
        return json.loads(_get(f"{api}/search/{tipo}?q={q}&per_page=1"))["total_count"]
    return {
        "commits": contar(f"author:{usuario}+author-date:>{desde}", "commits"),
        "prs": contar(f"author:{usuario}+type:pr+created:>{desde}"),
        "issues": contar(f"author:{usuario}+type:issue+created:>{desde}"),
        "estrelas": sum(r["stargazerCount"] for r in repositorios),
        "repos": len(repositorios),
        "repositorios": repositorios,
    }


def demo():
    """Dados falsos, só para ver o visual sem token."""
    rnd = random.Random(7)
    hoje = dt.date.today()
    inicio = hoje - dt.timedelta(days=364 + (hoje.weekday() + 1) % 7)
    dias = []
    d = inicio
    while d <= hoje:
        qtd = 0 if rnd.random() < 0.55 else rnd.choice([1, 1, 2, 3, 4, 6, 9, 14])
        nivel = 0 if qtd == 0 else 1 if qtd < 3 else 2 if qtd < 5 else 3 if qtd < 9 else 4
        dias.append({"data": d.isoformat(), "dia_semana": (d.weekday() + 1) % 7, "qtd": qtd, "nivel": nivel})
        d += dt.timedelta(days=1)
    langs = [("TypeScript", 640000), ("HTML", 920000), ("Python", 90000), ("CSS", 110000), ("C", 60000), ("Java", 40000), ("Verilog", 30000)]
    repos = [
        {"name": p["repo"], "stargazerCount": rnd.randint(0, 3), "primaryLanguage": {"name": "TypeScript", "color": "#3178c6"},
         "languages": {"edges": []}}
        for p in CONFIG["projetos"]
    ]
    repos.append({"name": "x", "stargazerCount": 0, "primaryLanguage": None,
                  "languages": {"edges": [{"size": s, "node": {"name": n, "color": "#fff"}} for n, s in langs]}})
    return {"total": sum(x["qtd"] for x in dias), "commits": 380, "prs": 12, "issues": 4, "estrelas": 4, "repos": 20,
            "dias": dias, "repositorios": repos}


def streaks(dias):
    ordenados = sorted(dias, key=lambda d: d["data"])
    maior = atual = 0
    for d in ordenados:
        atual = atual + 1 if d["qtd"] > 0 else 0
        maior = max(maior, atual)
    # streak atual: conta para trás a partir de hoje (se hoje ainda está zerado, começa de ontem)
    seq = 0
    resto = ordenados[:-1] if ordenados and ordenados[-1]["qtd"] == 0 else ordenados
    for d in reversed(resto):
        if d["qtd"] == 0:
            break
        seq += 1
    return seq, maior


# --------------------------------------------------------------------------- cards
def moldura(W, H, titulo):
    b = [f'<path d="{cut(1, 1, W - 2, H - 2, 16)}" fill="{BG}" stroke="{BORDER}" stroke-width="2"/>']
    b.append(f'<path d="M17,1 H{W - 1} V36 H1 V17 Z" fill="{PANEL}"/>')
    b.append(f'<path d="M1,17 L17,1 H60 L48,9 H11 L1,25 Z" fill="{YEL}"/>')
    b.append(f'<rect x="1" y="36" width="{W - 2}" height="1" fill="{LINE}"/>')
    b.append(f'<text x="22" y="24" font-size="13" font-weight="700">{titulo}</text>')
    return b


def card_stats(d, usuario):
    W, H = 490, 216
    atual, maior = streaks(d["dias"])
    titulo = spans([(SOFT, "STATS"), (MUTED, " :: "), (MUTED, usuario.upper())])
    b = moldura(W, H, titulo)
    itens = [
        ("contribuições", d["total"]), ("streak atual", f"{atual}d"),
        ("commits", d["commits"]), ("maior streak", f"{maior}d"),
        ("pull requests", d["prs"]), ("estrelas", d["estrelas"]),
        ("issues", d["issues"]), ("repos públicos", d["repos"]),
    ]
    for i, (rotulo, valor) in enumerate(itens):
        col, lin = i % 2, i // 2
        x = 24 + col * 236
        y = 72 + lin * 36
        destaque = i == 0
        atraso = 0.2 + i * 0.1
        b.append(f'<g class="o" style="animation-delay:{atraso:.2f}s">'
                 f'<rect x="{x}" y="{y - 14}" width="2" height="18" fill="{CYAN if destaque else LINE}"/>'
                 f'<text x="{x + 12}" y="{y}" font-size="13" fill="{MUTED}">{esc(rotulo)}</text>'
                 f'<text x="{x + 214}" y="{y}" font-size="16" font-weight="800" fill="{CYAN if destaque else TEXT}" text-anchor="end">{esc(valor)}</text></g>')
    b.append(f'<text x="24" y="{H - 14}" font-size="11" fill="{MUTED}">contagens do último ano · atualizado a cada 12h</text>')
    b.append(scanlines(W, H, 0.03))
    return svg(W, H, "".join(b), f"Estatísticas de {usuario}")


def card_langs(d, ocultar):
    W, H = 490, 216
    total = {}
    for r in d["repositorios"]:
        for e in r["languages"]["edges"]:
            nome = e["node"]["name"]
            if nome.lower() in {o.lower() for o in ocultar}:
                continue
            total[nome] = total.get(nome, 0) + e["size"]
    soma = sum(total.values()) or 1
    top = sorted(total.items(), key=lambda kv: -kv[1])[:6]
    titulo = spans([(SOFT, "LINGUAGENS"), (MUTED, " :: "), (MUTED, f"TOP {len(top)}")])
    b = moldura(W, H, titulo)
    segs = 20
    for i, (nome, tam) in enumerate(top):
        y = 66 + i * 24
        pct = tam / soma * 100
        cheios = max(1, round(pct / 100 * segs))
        cor = CYAN
        b.append(f'<text x="24" y="{y}" font-size="13" fill="{TEXT}" class="o" style="animation-delay:{0.15 + i * 0.12:.2f}s">{esc(nome)}</text>')
        for s in range(segs):
            x = 150 + s * 13
            if s < cheios:
                b.append(f'<rect x="{x}" y="{y - 11}" width="10" height="12" fill="{cor}" class="o" '
                         f'style="animation-delay:{0.25 + i * 0.12 + s * 0.03:.2f}s"/>')
            else:
                b.append(f'<rect x="{x}" y="{y - 11}" width="10" height="12" fill="{LINE}"/>')
        b.append(f'<text x="{W - 24}" y="{y}" font-size="13" font-weight="700" fill="{TEXT}" text-anchor="end" class="o" '
                 f'style="animation-delay:{0.3 + i * 0.12 + cheios * 0.03:.2f}s">{pct:.1f}%</text>')
    b.append(f'<text x="24" y="{H - 14}" font-size="11" fill="{MUTED}">por tamanho de código nos repositórios públicos</text>')
    b.append(scanlines(W, H, 0.03))
    return svg(W, H, "".join(b), "Linguagens mais usadas")


def quebrar(texto, max_chars):
    linhas, atual = [], ""
    for p in texto.split():
        if len(atual) + len(p) + 1 > max_chars and atual:
            linhas.append(atual)
            atual = p
        else:
            atual = f"{atual} {p}".strip()
    if atual:
        linhas.append(atual)
    return linhas[:2]


def card_repo(projeto, repo, i):
    W, H = 490, 160
    b = [f'<path d="{cut(1, 1, W - 2, H - 2, 16)}" fill="{BG}" stroke="{BORDER}" stroke-width="2"/>']
    b.append(f'<path d="M1,17 L17,1 H60 L48,9 H11 L1,25 Z" fill="{YEL}"/>')
    b.append(f'<text x="{W - 22}" y="26" font-size="11" fill="{MUTED}" text-anchor="end">[PRJ_{i:02d}]</text>')
    nome = projeto.get("titulo") or projeto["repo"]
    b.append(f'<text x="22" y="46" font-size="19" font-weight="800">{spans([(MUTED, "▸ "), (YEL, nome)])}</text>')
    for j, linha in enumerate(quebrar(projeto.get("descricao", ""), 54)):
        b.append(f'<text x="22" y="{70 + j * 19}" font-size="13" fill="{TEXT}">{esc(linha)}</text>')
    x = 22
    for tag in projeto.get("stack", []):
        w = len(tag) * 11 * CHAR + 16
        if x + w > W - 22:
            break
        b.append(f'<path d="{cut(x, 104, w, 20, 5)}" fill="none" stroke="{LINE}"/>'
                 f'<text x="{x + w / 2:.1f}" y="118" font-size="11" fill="{SOFT}" text-anchor="middle">{esc(tag)}</text>')
        x += w + 6
    estrelas = repo["stargazerCount"] if repo else 0
    lang = (repo or {}).get("primaryLanguage") or {}
    rodape = [(CYAN, f"★ {estrelas}")]
    if lang.get("name"):
        rodape += [(MUTED, "   ◆ "), (TEXT, lang["name"])]
    b.append(f'<text x="22" y="146" font-size="12">{spans(rodape)}</text>')
    b.append(f'<text x="{W - 22}" y="146" font-size="12" fill="{MUTED}" text-anchor="end">abrir repo ↗</text>')
    b.append(scanlines(W, H, 0.03))
    return svg(W, H, "".join(b), f"Projeto {nome}")


def card_contribuicoes(d):
    W = 1000
    dias = sorted(d["dias"], key=lambda x: x["data"])
    # agrupa em colunas (semanas), começando no domingo
    colunas, atual = [], []
    for dia in dias:
        if dia["dia_semana"] == 0 and atual:
            colunas.append(atual)
            atual = []
        atual.append(dia)
    if atual:
        colunas.append(atual)
    n = len(colunas)
    x0, y0, passo, alto = 40, 92, (W - 80) / n, 18
    H = y0 + 6 * alto + 52
    T = 7.0  # segundos para a varredura atravessar o gráfico
    cores = {1: "#8a8200", 2: "#c4b900", 3: YEL, 4: "#fffa9e"}

    b = [f'<path d="{cut(1, 1, W - 2, H - 2, 20)}" fill="{BG}" stroke="{BORDER}" stroke-width="2"/>']
    b.append(f'<path d="M1,21 L21,1 H70 L58,10 H13 L1,29 Z" fill="{YEL}"/>')
    b.append(f'<text x="30" y="40" font-size="15">{spans([(MUTED, "> "), (TEXT, "compilando contribuições"), (MUTED, " --ano")])}</text>')
    b.append(f'<text x="{W - 30}" y="40" font-size="15" text-anchor="end">{spans([(CYAN, str(d["total"])), (MUTED, " contribuições no último ano")])}</text>')

    mes_anterior, col_rotulo = None, -9
    for c, col in enumerate(colunas):
        m = int(col[-1]["data"][5:7])
        if m != mes_anterior:
            if c - col_rotulo >= 3 and c < n - 2:
                b.append(f'<text x="{x0 + c * passo:.1f}" y="{y0 - 22}" font-size="11" fill="{MUTED}">{MESES[m - 1]}</text>')
                col_rotulo = c
            mes_anterior = m
        atraso = c / n * T
        for dia in col:
            x = x0 + c * passo + passo / 2
            y = y0 + dia["dia_semana"] * alto
            if dia["nivel"]:
                b.append(f'<text x="{x:.1f}" y="{y}" font-size="13" font-weight="800" fill="{cores[dia["nivel"]]}" '
                         f'text-anchor="middle" class="b1" style="animation-delay:{atraso:.2f}s;--c:{cores[dia["nivel"]]}">1</text>')
            else:
                b.append(f'<text x="{x:.1f}" y="{y}" font-size="13" fill="#262626" text-anchor="middle" class="b0" '
                         f'style="animation-delay:{atraso:.2f}s">0</text>')

    topo, base = y0 - 16, y0 + 6 * alto + 6
    b.append(f"<defs>{glow_filter('gw', 4)}</defs>")
    b.append(f'<rect x="{x0}" y="{topo}" width="3" height="{base - topo}" fill="{CYAN}" filter="url(#gw)" class="scan" '
             f'style="--d:{W - 80:.1f}px"/>')

    atual_s, maior_s = streaks(dias)
    yb = H - 22
    b.append(f'<text x="30" y="{yb}" font-size="12">{spans([(SOFT, "[ build ok ] "), (MUTED, f"streak atual {atual_s}d  ::  maior streak {maior_s}d")])}</text>')
    legenda = [(MUTED, "menos ")] + [(cores[k], "1") for k in (1, 2, 3, 4)] + [(MUTED, " mais")]
    b.append(f'<text x="{W - 30}" y="{yb}" font-size="12" font-weight="800" text-anchor="end">{spans(legenda)}</text>')
    b.append(scanlines(W, H, 0.03))
    extra = f"""
.scan{{animation:sc {T}s linear infinite}}
@keyframes sc{{from{{transform:translateX(0)}}to{{transform:translateX(var(--d))}}}}
.b1{{animation:b1 {T}s linear infinite}}
@keyframes b1{{0%{{fill:#ffffff}}3%{{fill:{CYAN}}}9%,100%{{fill:var(--c)}}}}
.b0{{animation:b0 {T}s linear infinite}}
@keyframes b0{{0%{{fill:#4a4a4a}}6%,100%{{fill:#262626}}}}
"""
    return svg(W, H, "".join(b), "Contribuições do último ano em binário", extra)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true", help="usa dados de exemplo em vez da API")
    ap.add_argument("--publico", action="store_true", help="usa seus dados reais sem token (para a prévia local)")
    ap.add_argument("--out", default=str(ROOT / "dist"))
    args = ap.parse_args()

    usuario = os.environ.get("GH_USER") or CONFIG["usuario"]
    if args.demo:
        dados = demo()
    elif args.publico:
        dados = publico(usuario)
    else:
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            raise SystemExit("Defina GITHUB_TOKEN (ou use --demo).")
        dados = buscar(usuario, token)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    arquivos = {
        "stats.svg": card_stats(dados, usuario),
        "langs.svg": card_langs(dados, CONFIG.get("ocultar_linguagens", [])),
        "contribuicoes.svg": card_contribuicoes(dados),
    }
    por_nome = {r["name"].lower(): r for r in dados["repositorios"]}
    for i, p in enumerate(CONFIG["projetos"], 1):
        arquivos[f"repo-{i}.svg"] = card_repo(p, por_nome.get(p["repo"].lower()), i)
    for nome, conteudo in arquivos.items():
        (out / nome).write_text(conteudo, encoding="utf-8")
        print("gerado", nome)


if __name__ == "__main__":
    main()
