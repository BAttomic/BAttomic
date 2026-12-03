"""Gera os cartões SVG do perfil (assets/*.svg) com dados atuais do GitHub."""
import base64, json, os, re, urllib.request
from html import escape

USER = "BAttomic"
QUERY = """query($u:String!){user(login:$u){
contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount weekday}}}}}}"""


def graphql(query):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"u": USER}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "profile-cards"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)["data"]["user"]


user = graphql(QUERY)
cal = user["contributionsCollection"]["contributionCalendar"]
weeks = cal["weeks"]
days = [d for w in weeks for d in w["contributionDays"]]
total = cal["totalContributions"]
peak = max(d["contributionCount"] for d in days) or 1
active = sum(d["contributionCount"] > 0 for d in days)
best = run = 0
for d in days:
    run = run + 1 if d["contributionCount"] else 0
    best = max(best, run)
PRIVATE_QUERY = """query($u:String!){user(login:$u){
pullRequests{totalCount} merged:pullRequests(states:MERGED){totalCount}
repositoriesContributedTo(contributionTypes:[COMMIT,PULL_REQUEST],includeUserRepositories:true){totalCount}
repositories(first:100,ownerAffiliations:OWNER,isFork:false){totalCount nodes{languages(first:20){edges{size node{name color}}}}}}}"""
CACHE = "assets/dados.json"
if os.environ.get("INCLUDE_PRIVATE") == "1":
    p = graphql(PRIVATE_QUERY)
    langs = {}
    for repo in p["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            item = langs.setdefault(e["node"]["name"], [0, e["node"]["color"] or ACCENT])
            item[0] += e["size"]
    whole = sum(v[0] for v in langs.values()) or 1
    # só números agregados vão para o repositório: nenhum nome de repositório privado
    data = {"prs": p["pullRequests"]["totalCount"], "merged": p["merged"]["totalCount"],
            "contributed": p["repositoriesContributedTo"]["totalCount"], "repos": p["repositories"]["totalCount"],
            "languages": [[n, round(100 * s / whole, 1), c] for n, (s, c) in sorted(langs.items(), key=lambda kv: -kv[1][0])]}
    # O token somente leitura não enxerga organizações: esses totais só crescem, nunca regridem
    # abaixo do último valor salvo (medido com acesso completo).
    if os.path.exists(CACHE):
        with open(CACHE, encoding="utf-8") as f:
            last = json.load(f)
        for key in ("prs", "merged", "contributed"):
            data[key] = max(data[key], last[key])
    os.makedirs("assets", exist_ok=True)
    with open(CACHE, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
with open(CACHE, encoding="utf-8") as f:
    data = json.load(f)

br = lambda n: f"{n:,}".replace(",", ".")

SANS = "Inter,-apple-system,'Segoe UI',Ubuntu,Arial,sans-serif"
MONO = "'Geist Mono','IBM Plex Mono','SFMono-Regular',Consolas,Menlo,monospace"
# mesmos tokens do portfólio (assets/css/style.css do site)
BG, SIDE, CARD, LINE = "#1f1f1f", "#181818", "#242424", "#2f2f2f"
INK, SOFT, MUTED, ACCENT, OK = "#ffffff", "#b1b1b1", "#8f8f8f", "#f7f4be", "#5aee6c"


def card(name, w, h, body, label):
    """Moldura comum: superfície plana, borda fina e cantos de 8px, como no portfólio."""
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(label)}">
<defs><clipPath id="f"><rect width="{w}" height="{h}" rx="8"/></clipPath></defs>
<style>text{{font-family:{SANS};fill:{INK}}}.mono{{font-family:{MONO}}}.dim{{fill:{MUTED}}}.soft{{fill:{SOFT}}}.hi{{fill:{ACCENT}}}
.in{{animation:in .8s cubic-bezier(.16,1,.3,1) backwards}}@keyframes in{{from{{opacity:0;transform:translateY(8px)}}}}
.t{{transform-box:fill-box;transform-origin:50% 100%;animation:rise 1.4s cubic-bezier(.16,1,.3,1) backwards}}@keyframes rise{{from{{transform:scaleY(.04)}}}}
.bar{{transform-box:fill-box;transform-origin:left;animation:grow 1.3s cubic-bezier(.2,.7,.2,1) backwards}}@keyframes grow{{from{{transform:scaleX(0)}}}}
.pulse{{animation:pulse 2s ease-in-out infinite}}@keyframes pulse{{50%{{opacity:.35}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
<g clip-path="url(#f)"><rect width="{w}" height="{h}" fill="{BG}"/>{body}</g>
<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="7.5" fill="none" stroke="{LINE}"/>
</svg>
'''
    with open(f"assets/{name}.svg", "w", encoding="utf-8", newline="\n") as f:
        f.write(svg)


# ---------- visitas ----------
VISITS_FILE = "assets/visitas.txt"
try:
    r = urllib.request.Request(f"https://komarev.com/ghpvc/?username={USER}&style=flat-square", headers={"User-Agent": "profile-cards"})
    with urllib.request.urlopen(r, timeout=30) as resp:
        visits = re.findall(r">\s*([\d,]+)\s*</text>", resp.read().decode())[-1]
    visits = visits.replace(",", ".")
    with open(VISITS_FILE, "w", encoding="utf-8") as f:
        f.write(visits)
except (OSError, IndexError):
    visits = open(VISITS_FILE, encoding="utf-8").read().strip()

# ---------- topo ----------
os.makedirs("assets", exist_ok=True)
photo = base64.b64encode(open("assets/foto.jpg", "rb").read()).decode()
ABOUT = ["Automatizo processos e construo sistemas que tiram trabalho manual",
         "do caminho: plataformas de dados, painéis, agentes de IA e a",
         "infraestrutura segura que mantém tudo no ar."]
about = "".join(f'<text x="86" y="{230 + i * 24}" font-size="14" class="mono soft">{t}</text>' for i, t in enumerate(ABOUT))
gutter = "".join(f'<text x="38" y="{70 + i * 22}" font-size="11" text-anchor="end" class="mono" style="fill:#555">{i + 1}</text>' for i in range(11))
card("hero", 860, 300, f'''<rect width="860" height="44" fill="{SIDE}"/><path d="M0 44H860M56 44V300" stroke="{LINE}"/>
<rect x="22" y="15" width="3" height="14" fill="{ACCENT}" class="pulse"/>
<text x="33" y="27" font-size="12.5" font-weight="600" class="mono">bernardo.dev</text>
<text x="150" y="27" font-size="12.5" class="mono dim">work.done</text><text x="243" y="27" font-size="12.5" class="mono dim">blog.share</text>
<rect x="592" y="11" width="108" height="23" rx="4" fill="{OK}" fill-opacity=".15"/><circle cx="605" cy="22.500" r="3" fill="{OK}" class="pulse"/>
<text x="615" y="26.500" font-size="11.5" class="mono" style="fill:{OK}">Disponível</text>
<text x="838" y="27" font-size="12" text-anchor="end" class="mono dim">Viçosa, MG · UTC−3</text>
<g transform="translate(462 14)" fill="none" stroke="{MUTED}" stroke-width="1.4"><path d="M1 8.500C4 3 14 3 17 8.500C14 14 4 14 1 8.500Z"/><circle cx="9" cy="8.500" r="2.3"/></g>
<text x="580" y="27" font-size="12" text-anchor="end" class="mono dim">{visits} visitas</text>
{gutter}
<g class="in"><text x="84" y="104" font-size="38" font-weight="800" letter-spacing="-1">Desenvolvedor Back-End &amp;</text>
<text x="84" y="147" font-size="38" font-weight="800" letter-spacing="-1" class="hi">Analista de Dados</text>
<text x="86" y="192" font-size="16" font-weight="700">Bernardo Cordeiro Motta</text>{about}</g>
<clipPath id="av"><circle cx="722" cy="170" r="82"/></clipPath>
<image href="data:image/jpeg;base64,{photo}" x="612" y="82" width="220" height="220" clip-path="url(#av)"/>''', "Bernardo Cordeiro Motta, desenvolvedor back-end e analista de dados. " + " ".join(ABOUT))

# ---------- botões ----------
ICONS = {
    "portfolio": '<circle cx="11" cy="11" r="9.5"/><path d="M1.5 11h19M11 1.5c3 2.6 4 6 4 9.5s-1 6.900-4 9.5c-3-2.600-4-6-4-9.500s1-6.900 4-9.500"/>',
    "linkedin": '<rect x="1.5" y="1.5" width="19" height="19" rx="4"/><path d="M6.500 9.500v6.500M6.500 6v.2M11 16V9.500M11 12.500c0-4 5-4 5 0V16"/>',
    "email": '<rect x="1.5" y="4" width="19" height="14" rx="3"/><path d="M3 6.500l8 6 8-6"/>',
    "whatsapp": '<path d="M2 20.500l1.400-4.600a9.500 9.500 0 1 1 3.400 3.300z"/><path d="M7.500 7c-.5 4 3.5 8 7.500 7.500l.8-1.800-2.600-1.2-1 1.2c-1.600-.7-2.5-1.600-3.200-3.100l1.1-1L9 6z"/>',
    "curriculo": '<path d="M4 1.500h9.500L18 6v14.500H4zM13 2v5h5M7.500 11.500h7M7.500 15.500h7"/>',
}
for i, (slug, label) in enumerate([("portfolio", "Portfólio"), ("linkedin", "LinkedIn"), ("email", "E-mail"), ("whatsapp", "WhatsApp"), ("curriculo", "Currículo")]):
    main = slug == "portfolio"
    ink = SIDE if main else INK
    fill = ACCENT if main else CARD
    edge = ACCENT if main else "#3a3a3a"
    width = len(label) * 8.4 + 32
    start = (164 - width) / 2
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="172" height="50" viewBox="0 0 172 50" role="img" aria-label="{label}">'
           f'<rect x="{2 * i + .5}" y=".5" width="163" height="49" rx="6" fill="{fill}" stroke="{edge}"/>'
           f'<g transform="translate({start + 2 * i:.0f} 14)" fill="none" stroke="{ink}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{ICONS[slug]}</g>'
           f'<text x="{start + 2 * i + 32:.0f}" y="30.5" font-family="{MONO}" font-size="14" font-weight="600" fill="{ink}">{label}</text></svg>')
    with open(f"assets/botao-{slug}.svg", "w", encoding="utf-8", newline="\n") as f:
        f.write(svg)

# ---------- cidade ----------
WX, WY, DX, DY = 9.6, 5.55, -9.6, 5.55
OX, OY = 316, 82


def pt(w, d, h=0):
    return (OX + w * WX + d * DX, OY + w * WY + d * DY - h)


def poly(p, fill, extra=""):
    return f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in p)}" fill="{fill}"{extra}/>'


TONES = [("#8d8b72", "#615f4f", "#474639"), ("#b5b28f", "#7d7b63", "#5a5948"),
         ("#d8d5a9", "#959375", "#6c6a55"), ("#f7f4be", "#b3b18a", "#838165")]
city = []
for wi, w in enumerate(weeks):
    for day in w["contributionDays"]:
        wd, n = day["weekday"], day["contributionCount"]
        base = [pt(wi, wd), pt(wi + .9, wd), pt(wi + .9, wd + .9), pt(wi, wd + .9)]
        if not n:
            city.append(poly(base, "#2c2c2c"))
            continue
        r = (n / peak) ** .55
        h = 7 + r * 112
        top_c, left_c, right_c = TONES[min(3, int(r * 4.2))]
        top = [(x, y - h) for x, y in base]
        city.append(f'<g class="t" style="animation-delay:{wi * .022:.2f}s">'
                    f'{poly([top[3], top[2], base[2], base[3]], left_c)}{poly([top[1], top[2], base[2], base[1]], right_c)}{poly(top, top_c)}</g>')

MONTHS = "jan fev mar abr mai jun jul ago set out nov dez".split()
labels, last = [], None
for wi, w in enumerate(weeks):
    m = int(w["contributionDays"][0]["date"][5:7])
    if m != last and 2 < wi < len(weeks) - 2:
        x, y = pt(wi, 7)
        labels.append(f'<text x="{x - 12:.0f}" y="{y + 20:.0f}" font-size="11.5" text-anchor="end" class="dim">{MONTHS[m - 1]}</text>')
    last = m
peak_date = next(d["date"] for d in days if d["contributionCount"] == peak)
facts = [(f"{active} dias", "com atividade"), (f"{best} dias", "seguidos, a maior sequência"),
         (f"{peak} contribuições", f"no dia recorde, {int(peak_date[8:])} de {MONTHS[int(peak_date[5:7]) - 1]}")]
side = "".join(f'<text x="34" y="{262 + i * 52}" font-size="17" font-weight="700">{v}</text>'
               f'<text x="34" y="{281 + i * 52}" font-size="12.5" class="dim">{l}</text>' for i, (v, l) in enumerate(facts))
card("city", 860, 470, f'''{"".join(city)}{"".join(labels)}
<g class="in"><text x="34" y="52" font-size="23" font-weight="800">Cidade de contribuições</text>
<text x="34" y="124" font-size="56" font-weight="800" letter-spacing="-1">{br(total)}</text>
<text x="34" y="149" font-size="14.5" class="dim">contribuições no último ano</text>
{side}</g>
<text x="34" y="442" font-size="11.5" class="dim">Contribuição = commit, pull request, issue ou revisão.</text>
<text x="826" y="52" font-size="12.5" text-anchor="end" class="dim">cada torre é um dia</text>''', f"{total} contribuições no último ano")

# ---------- números ----------
stats = [(str(data["merged"]), "pull requests mesclados", f'de {data["prs"]} abertos', ACCENT),
         (str(data["contributed"]), "repositórios com código meu", "públicos e privados", INK),
         (str(data["repos"]), "repositórios próprios", "públicos e privados", INK),
         (f"{total / max(active, 1):.1f}".replace(".", ","), "contribuições por dia ativo", "média do último ano", INK)]
cols = "".join(
    f'<g class="in" style="animation-delay:{i * .1:.1f}s"><text x="{48 + i * 201}" y="118" font-size="44" font-weight="800" style="fill:{c}">{v}</text>'
    f'<text x="{48 + i * 201}" y="143" font-size="12.5" font-weight="700">{l}</text>'
    f'<text x="{48 + i * 201}" y="161" font-size="11.5" class="dim">{x}</text></g>'
    for i, (v, l, x, c) in enumerate(stats))
months = {}
for d in days:
    months[d["date"][:7]] = months.get(d["date"][:7], 0) + d["contributionCount"]
series = list(months.items())[-12:]
top_month = max(v for _, v in series) or 1
bars = ""
for i, (key, v) in enumerate(series):
    x, h = 48 + i * 65, max(3, 105 * v / top_month)
    bars += (f'<rect x="{x}" y="{338 - h:.0f}" width="49" height="{h:.0f}" rx="6" fill="{ACCENT if v == top_month else "#55543f"}" class="t" style="animation-delay:{i * .06:.2f}s"/>'
             f'<text x="{x + 24.5}" y="{330 - h:.0f}" font-size="12" font-weight="700" text-anchor="middle">{v}</text>'
             f'<text x="{x + 24.5}" y="358" font-size="11.5" text-anchor="middle" class="dim">{MONTHS[int(key[5:]) - 1]}</text>')
card("stats", 860, 382, f'<text x="48" y="62" font-size="23" font-weight="800">Em números</text>{cols}'
     f'<path d="M48 184H812" stroke="{LINE}"/><text x="48" y="208" font-size="12.5" class="dim">Contribuições por mês</text>{bars}',
     "Pull requests, repositórios e contribuições por mês")

# ---------- projetos ----------
PROJECTS = [
    ("eficaz", "Eficaz · Plataforma de dados", ["Integrações, painéis, CRM de WhatsApp", "e API interna: 22 apps em 8 semanas."], "Docker Swarm · PostgreSQL · Next.js"),
    ("saas", "BAttomic · SaaS", ["CRM multi-tenant com agentes de IA,", "fluxos, campanhas e cobrança."], "Next.js · TypeScript · MongoDB"),
    ("ticketflow", "TicketFlow · TCC", ["Ingressos com QR Code dinâmico,", "check-in offline e fila de espera."], "Next.js · MongoDB · Playwright"),
    ("desk", "B_Attomic Desk", ["Terminais SSH, sessões do Claude Code", "e transferências confirmadas."], "Rust · SSH · app nativo"),
]
for slug, title, lines, tags in PROJECTS:
    shot = base64.b64encode(open(f"assets/img/{slug}.jpg", "rb").read()).decode()
    text = "".join(f'<text x="22" y="{290 + i * 20}" font-size="12.5" class="mono soft">{escape(t)}</text>' for i, t in enumerate(lines))
    card(f"projeto-{slug}", 424, 372, f'''<rect width="424" height="372" fill="{CARD}"/><filter id="pb"><feColorMatrix type="saturate" values="0"/></filter>
<image href="data:image/jpeg;base64,{shot}" x="0" y="0" width="424" height="220" filter="url(#pb)"/>
<path d="M0 220H424" stroke="{LINE}"/>
<text x="22" y="260" font-size="19" font-weight="800">{escape(title)}</text>{text}
<text x="22" y="347" font-size="11.5" class="mono hi">{escape(tags)}</text>
<path d="M386 342h18m-7-7 7 7-7 7" fill="none" stroke="{ACCENT}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>''', f"{title}: {' '.join(lines)}")

# ---------- linguagens ----------
top = [list(x) for x in data["languages"][:6]]
rest = round(100 - sum(p for _, p, _ in top), 1)
if rest > 0:
    top = top + [["Outras", rest, "#94a3b8"]]
for item, color in zip(top, ["#f7f4be", "#5aee6c", "#ff8a5c", "#5cb8ff", "#c79bff", "#ff7aa8", "#6b6b6b"]):
    item[2] = color
x, bar, legend = 48.0, "", ""
for i, (n, p, c) in enumerate(top):
    w = 764 * p / 100
    bar += f'<rect x="{x:.1f}" y="86" width="{max(w - 2, 1):.1f}" height="24" fill="{c}"/>'
    x += w
    lx, ly = 48 + (i % 4) * 196, 148 + (i // 4) * 34
    legend += (f'<circle cx="{lx + 6}" cy="{ly - 5}" r="6" fill="{c}"/><text x="{lx + 20}" y="{ly}" font-size="14" font-weight="600">{escape(n)}'
               f'<tspan dx="8" class="mono dim" font-weight="400">{str(p).replace(".", ",")}%</tspan></text>')
card("linguagens", 860, 210, f'<text x="48" y="60" font-size="23" font-weight="800">Linguagens</text>'
     f'<text x="812" y="60" font-size="12.5" text-anchor="end" class="dim">repositórios próprios, públicos e privados</text>'
     f'<clipPath id="lb"><rect x="48" y="86" width="764" height="24" rx="12"/></clipPath><g clip-path="url(#lb)"><g class="bar">{bar}</g></g>{legend}',
     "Linguagens: " + ", ".join(f"{n} {p}%" for n, p, _ in top))
# ---------- o que eu faço (mesmos quatro blocos do site) ----------
DOES = [
    ('Automação', ['WhatsApp, CRMs e', 'agentes de IA'], '<rect x="3" y="7" width="16" height="12" rx="3"/><path d="M11 7V3M8 12v1M14 12v1"/>'),
    ('Infra & segurança', ['Docker, backup', 'testado e LGPD'], '<rect x="3" y="3" width="16" height="7" rx="2"/><rect x="3" y="12" width="16" height="7" rx="2"/><path d="M7 6.500h.1M7 15.500h.1"/>'),
    ('Web & APIs', ['Next.js, Node.js', 'e Python'], '<path d="M7 6l-5 5 5 5M15 6l5 5-5 5M13 4L9 18"/>'),
    ('Dados & painéis', ['Metas, previsão', 'e Power BI'], '<path d="M3 3v16h16M6 14l4-5 3 3 5-6"/>'),
]
tiles = ""
for i, (title, lines, icon) in enumerate(DOES):
    x = i * 217
    text = "".join(f'<text x="{x + 18}" y="{94 + j * 18}" font-size="12.5" class="soft">{escape(t)}</text>' for j, t in enumerate(lines))
    tiles += (f'<rect x="{x + .5}" y=".5" width="208" height="124" rx="8" fill="{CARD}" stroke="{LINE}"/>'
              f'<g transform="translate({x + 18} 18)" fill="none" stroke="{ACCENT}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{icon}</g>'
              f'<text x="{x + 18}" y="68" font-size="15" font-weight="700">{escape(title)}</text>{text}')
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="860" height="125" viewBox="0 0 860 125" role="img" aria-label="O que eu faço">'
       f'<style>text{{font-family:{SANS};fill:{INK}}}.soft{{fill:{SOFT}}}</style>{tiles}</svg>')
with open("assets/faco.svg", "w", encoding="utf-8", newline="\n") as f:
    f.write(svg)

# ---------- formação ----------
STUDIES = [("2020 - 2023", "Incompleto", ["Bacharelado", "em Matemática"], "UFV · Federal de Viçosa", MUTED),
           ("2024 - 2026", "Formado", ["Análise e Desenvolvimento", "de Sistemas"], "UniViçosa", ACCENT),
           ("2026 - hoje", "Em andamento", ["Licenciatura", "em Matemática"], "FAVENI · EAD", OK)]
line = f'<path d="M36 100H824" stroke="{LINE}" stroke-width="2"/><path d="M36 100H592" stroke="{ACCENT}" stroke-opacity=".55" stroke-width="2" class="bar"/>'
steps = ""
for i, (when, status, course, school, color) in enumerate(STUDIES):
    x = 36 + i * 278
    pulse = ' class="pulse"' if status == "Em andamento" else ""
    fill = BG if status == "Incompleto" else color
    steps += (f'<g class="in" style="animation-delay:{.2 + i * .25:.2f}s">'
              f'<text x="{x - 8}" y="80" font-size="12" class="mono dim">{when}</text>'
              f'<circle cx="{x}" cy="100" r="13" fill="{color}" fill-opacity=".16"{pulse}/>'
              f'<circle cx="{x}" cy="100" r="6.500" fill="{fill}" stroke="{color}" stroke-width="2"/>'
              f'<text x="{x - 8}" y="143" font-size="16" font-weight="700">{course[0]}</text>'
              f'<text x="{x - 8}" y="164" font-size="16" font-weight="700">{course[1]}</text>'
              f'<text x="{x - 8}" y="190" font-size="12.5" class="soft">{school}</text>'
              f'<text x="{x - 8}" y="213" font-size="11.5" class="mono" style="fill:{color}">{status}</text></g>')
card("formacao", 860, 236, f'<text x="28" y="42" font-size="23" font-weight="800">Formação</text>{line}{steps}',
     "Formação: " + "; ".join(f"{' '.join(c)}, {sc}, {w}, {st}" for w, st, c, sc, _ in STUDIES))
print(total, active, best, peak, peak_date, data["merged"], data["contributed"], data["repos"], top)


# ---------- bloco "Projetos em destaque" ----------
# GitHub só permite um link por imagem, então o bloco é montado em fatias que se encostam no README
# (título, quatro projetos e botão). Cada fatia desenha o seu pedaço do fundo e da borda.
def fatia(name, w, h, body, edges, label):
    """edges: caminho SVG com os trechos da borda externa que passam por esta fatia."""
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(label)}">'
           f'<style>text{{font-family:{SANS};fill:{INK}}}.mono{{font-family:{MONO}}}.dim{{fill:{MUTED}}}.hi{{fill:{ACCENT}}}'
           f'.pulse{{animation:pulse 2s ease-in-out infinite}}@keyframes pulse{{50%{{opacity:.35}}}}</style>'
           f'{body}<path d="{edges}" fill="none" stroke="{LINE}"/></svg>')
    with open(f"assets/{name}.svg", "w", encoding="utf-8", newline="\n") as f:
        f.write(svg + "\n")


fatia("titulo-projetos", 860, 76,
      f'<path d="M0 76V8Q0 0 8 0H852Q860 0 860 8V76Z" fill="{BG}"/>'
      f'<rect x="22" y="26" width="4" height="26" rx="1" fill="{ACCENT}" class="pulse"/>'
      f'<text x="40" y="47" font-size="23" font-weight="800">Projetos em <tspan class="hi">destaque</tspan></text>'
      f'<text x="838" y="45" font-size="12.5" text-anchor="end" class="mono dim">work.done · automação e escalabilidade</text>',
      "M.5 76V8Q.5 .5 8 .5H852Q859.5 .5 859.5 8V76", "Projetos em destaque")

for i, (slug, title, lines, _) in enumerate(PROJECTS):
    path = f"assets/projeto-{slug}.svg"
    left = i % 2 == 0
    card_svg = open(path, encoding="utf-8").read()
    card_svg = card_svg.replace('width="424" height="372"', f'x="{22 if left else 8}" y="0" width="400" height="351"', 1)
    fatia(f"projeto-{slug}", 430, 367, f'<rect width="430" height="367" fill="{BG}"/>{card_svg}',
          "M.5 0V367" if left else "M429.5 0V367", f"{title}: {' '.join(lines)}")

fatia("botao-projetos", 860, 84,
      f'<path d="M0 0H860V76Q860 84 852 84H8Q0 84 0 76Z" fill="{BG}"/>'
      f'<rect x="22.5" y="6.5" width="815" height="54" rx="6" fill="{CARD}" stroke="{ACCENT}" stroke-opacity=".5"/>'
      f'<text x="418" y="39" font-size="15" font-weight="600" text-anchor="middle" class="mono hi">Ver todos os projetos</text>'
      f'<path d="M526 34h22m-8-8 8 8-8 8" fill="none" stroke="{ACCENT}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>',
      "M.5 0V76Q.5 83.5 8 83.5H852Q859.5 83.5 859.5 76V0", "Ver todos os projetos")
