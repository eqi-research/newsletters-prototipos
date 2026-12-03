"""Gera páginas de edição a partir dos .docx convertidos pelo pandoc.

Uso: python3 build_editions.py <config.json>
"""
import json, os, re, sys, shutil
from bs4 import BeautifulSoup, NavigableString, Tag
from PIL import Image

cfg = json.load(open(sys.argv[1], encoding="utf-8"))
SITE = cfg["site"]            # pasta do repositório
BRAND = cfg["brand"]          # euqueroinvestir | capitalpolitico
C = cfg["colors"]             # primary, soft, accent
SRC = cfg["src"]              # pasta com NN.html e mediaNN/
OUTDIR = os.path.join(SITE, BRAND)
IMGDIR = os.path.join(OUTDIR, "img")
os.makedirs(IMGDIR, exist_ok=True)

tpl = open(os.path.join(OUTDIR, "edicao.html"), encoding="utf-8").read()
head_part = tpl[: tpl.index("<main")]
foot_part = tpl[tpl.index("</main>") + len("</main>"):]

CSS = """
.nl{max-width:680px;margin:0 auto;font-size:19px;line-height:1.65;color:#141414}
.nl p{margin:0 0 18px}
.nl ul,.nl ol{margin:0 0 18px;padding-left:24px}
.nl li{margin:0 0 8px}.nl li p{margin:0}
.nl a{color:PRIMARY;font-weight:500}
.nl .sec{margin:56px 0 20px;padding-top:28px;border-top:1px solid #DCDFE4;font-size:13px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:PRIMARY}
.nl .sec:first-child{margin-top:8px}
.nl h3{margin:8px 0 18px;font-size:32px;line-height:1.2;font-weight:500;letter-spacing:-.01em}
.nl h4{margin:32px 0 12px;font-size:22px;line-height:1.3;font-weight:500}
.nl figure{margin:8px 0 24px}
.nl figure img,.nl p img{display:block;max-width:100%;height:auto;border-radius:8px;margin:0 auto}
.nl figcaption,.nl .cap{font-size:13px;color:#585858;margin-top:8px}
.nl .cap{margin:-12px 0 24px}
.nl .big{margin:0 0 12px;font-size:64px;line-height:1;font-weight:700;letter-spacing:-.02em;color:PRIMARY}
.nl blockquote{margin:0 0 18px;padding:4px 0 4px 20px;border-left:3px solid ACCENT}
.nl blockquote p:last-child{margin-bottom:0}
.nl .box{background:SOFT;border-radius:8px;padding:28px;margin:8px 0 24px}
.nl .box blockquote{border:0;padding:0}
.nl .box p:last-child{margin-bottom:0}
.nl table{width:100%;border-collapse:collapse;margin:0 0 24px;font-size:16px;line-height:1.5}
.nl th,.nl td{text-align:left;vertical-align:top;padding:10px 12px;border-bottom:1px solid #DCDFE4}
.nl th p,.nl td p{margin:0 0 6px}
.nl .cta{display:inline-block;background:PRIMARY;color:#fff;font-size:15px;font-weight:500;padding:14px 22px;border-radius:4px;margin:4px 0 24px}
.nl .cta a{color:#fff;text-decoration:none}
.nl del{color:#8A8A8A}
@media (max-width:640px){.nl{font-size:17px}.nl h3{font-size:26px}.ed-title{font-size:38px!important}}
""".replace("PRIMARY", C["primary"]).replace("SOFT", C["soft"]).replace("ACCENT", C["accent"])

LABEL_RE = re.compile(r"^[A-ZÁÉÍÓÚÂÊÔÃÕÇÀÜ0-9 ?!,.:;+\-–—“”\"'()$%&/|·]{4,}$")
NUM_RE = re.compile(r"^[+\-−]?\s*(R\$|US\$)?\s*[\d.,]+\s*(%|bi|bilhões|bilhão|milhões|mi|pontos|p\.p\.)?\s*(bilhões|milhões)?$")
CAP_RE = re.compile(r"^(fonte|foto|imagem|crédito|ilustração)\b", re.I)


def text(el):
    return re.sub(r"\s+", " ", el.get_text(" ")).strip()


def only_strong(p):
    kids = [k for k in p.children if not (isinstance(k, NavigableString) and not k.strip())]
    return bool(kids) and all(isinstance(k, Tag) and k.name in ("strong", "mark") or (isinstance(k, Tag) and k.name == "br") for k in kids)


def process_images(soup, n):
    k = 0
    for img in soup.find_all("img"):
        src = img.get("src", "")
        path = os.path.join(SRC, src) if not os.path.isabs(src) else src
        if not os.path.exists(path):
            img.decompose(); continue
        k += 1
        im = Image.open(path)
        has_alpha = im.mode in ("RGBA", "LA", "P")
        im = im.convert("RGBA" if has_alpha else "RGB")
        if im.width > 1360:
            im = im.resize((1360, round(im.height * 1360 / im.width)), Image.LANCZOS)
        # fotos em JPG; gráficos/tabelas (poucas cores) em PNG
        colors = im.convert("RGB").resize((200, max(1, round(200 * im.height / im.width)))).getcolors(20000)
        is_graphic = colors is not None and len(colors) < 3000
        if is_graphic or has_alpha and not is_graphic and False:
            name = f"{n}-{k}.png"; im.save(os.path.join(IMGDIR, name), optimize=True)
        else:
            name = f"{n}-{k}.jpg"; im.convert("RGB").save(os.path.join(IMGDIR, name), quality=82, optimize=True, progressive=True)
        img["src"] = "img/" + name
        img.attrs.pop("style", None)
        if not img.get("alt"):
            img["alt"] = ""


def normalize(soup, ed):
    body = soup
    top = [el for el in body.children if isinstance(el, Tag)]
    for el in top[: ed["skip"]]:
        el.decompose()
    for t in body.find_all("mark"):
        t.unwrap()
    for t in body.find_all(["colgroup"]):
        t.decompose()
    for t in body.find_all(True):
        for a in ("id", "style", "class"):
            if a in t.attrs and t.name != "img":
                del t.attrs[a]
    for bq in body.find_all("blockquote"):
        t = text(bq)
        if not (t[:1] in "“\"'" or (bq.find("em") and len(text(bq.find("em"))) > 0.6 * len(t))):
            bq.unwrap()
    # imagens soltas dentro de parágrafo com texto: separar em figura
    for p in body.find_all("p"):
        imgs = p.find_all("img")
        if imgs and text(p):
            for img in imgs:
                fig = soup.new_tag("figure"); img.extract(); fig.append(img); p.insert_before(fig)
        elif imgs:
            p.name = "figure"
            for br in p.find_all("br"): br.decompose()
            for s in p.find_all("strong"):
                if not text(s): s.decompose()
    # legendas: parágrafo curto logo após figura
    for fig in body.find_all("figure"):
        nxt = fig.find_next_sibling()
        if nxt is not None and nxt.name == "p" and len(text(nxt)) < 90 and (CAP_RE.match(text(nxt)) or (nxt.find("em") and text(nxt.find("em")) == text(nxt))):
            nxt.name = "figcaption"; nxt.extract(); fig.append(nxt)
        # legenda em itálico dentro da própria figura
        for em in fig.find_all("em", recursive=False):
            cap = soup.new_tag("figcaption"); cap.string = text(em); em.replace_with(cap)
    # tabelas de uma coluna = caixas de destaque
    for tb in body.find_all("table"):
        cells = tb.find_all(["th", "td"])
        cols = max((len(tr.find_all(["th", "td"], recursive=False)) for tr in tb.find_all("tr")), default=0)
        cta = re.search(r"clique|baix|download|simula|recomenda|e-book|ebook|quero", text(tb), re.I)
        if cols <= 1 and not cta:
            for c in cells:
                for ch in list(c.children): tb.insert_before(ch.extract())
            tb.decompose(); continue
        if cols <= 1:
            box = soup.new_tag("div", attrs={"class": "box"})
            for c in cells:
                for ch in list(c.children): box.append(ch.extract())
            tb.replace_with(box)
    # títulos
    for h in body.find_all(["h1", "h2", "h3", "p"]):
        if h.parent is None: continue
        t = text(h)
        if not t:
            if h.name == "p" and not h.find("img"): h.decompose()
            continue
        if t in ed.get("drop", []) or re.fullmatch(r"_+", t):
            h.decompose(); continue
        if h.name == "h1":
            if NUM_RE.match(t): h.name = "p"; h.attrs = {"class": "big"}; h.string = t
            else: h.name = "h2"; h.attrs = {"class": "sec"}; h.string = t.title() if False else t
        elif h.name == "h2":
            if t.lower().startswith("bom dia") or t.lower().startswith("olá"):
                h.name = "p"; h.string = t; h.wrap(soup.new_tag("strong")) if False else None
                s = soup.new_tag("strong"); s.string = t; h.clear(); h.append(s)
            else:
                h.name = "h3"; h.string = t
        elif h.name == "h3":
            h.name = "h4"; h.string = t
        elif h.name == "p" and h.parent.name not in ("li", "blockquote", "th", "td", "div", "figure") and only_strong(h):
            strongs = [k for k in h.find_all("strong", recursive=False) if text(k)]
            if NUM_RE.match(t):
                h.attrs = {"class": "big"}; h.string = t
            elif re.match(r"^(CLIQUE|BAIXE|BAIXAR|QUERO|VER RECOMENDA)", t.upper()) and (t.upper() == t or len(t) < 40):
                h.attrs = {"class": "cta"}
                if not h.find("a"): h.string = t.strip("[] ")
            elif len(strongs) >= 2 and LABEL_RE.match(text(strongs[0])) and text(strongs[0]).upper() == text(strongs[0]) and text(strongs[1]).upper() != text(strongs[1]):
                lab = text(strongs[0]); rest = t[len(lab):].strip()
                sec = soup.new_tag("h2", attrs={"class": "sec"}); sec.string = lab
                hl = soup.new_tag("h3"); hl.string = rest
                h.insert_before(sec); h.replace_with(hl); continue
            elif LABEL_RE.match(t) and len(t) < 70 and t.upper() == t:
                h.name = "h2"; h.attrs = {"class": "sec"}; h.string = t
            elif len(t) <= 95 and "\n" not in t and not t.endswith(".") and not t.startswith("“") and not t.startswith('"'):
                if h.find("br"):
                    # "Rótulo<br>Título": vira seção + manchete
                    parts = [x.strip() for x in h.get_text("\n").split("\n") if x.strip()]
                    if len(parts) == 2:
                        sec = soup.new_tag("h2", attrs={"class": "sec"}); sec.string = parts[0]
                        hl = soup.new_tag("h3"); hl.string = parts[1]
                        h.insert_before(sec); h.replace_with(hl); continue
                h.name = "h4"; h.string = t
        elif h.name == "p" and CAP_RE.match(t) and len(t) < 80:
            h.attrs = {"class": "cap"}
    # cabeçalho h2 vazio do pandoc etc.
    for p in body.find_all("p"):
        if not text(p) and not p.find("img"): p.decompose()
    return body


def render(ed, n, prev_ed, next_ed):
    raw = open(os.path.join(SRC, f"{n}.html"), encoding="utf-8").read()
    soup = BeautifulSoup(raw, "html.parser")
    process_images(soup, n)
    body = normalize(soup, ed)
    content = str(body)
    for a, b in ed.get("fixes", []):
        assert content.count(a) == 1, (n, a)
        content = content.replace(a, b)
    badge = f"Edição #{n}"
    meta = f'<span style="font-size: 14px; color: #585858">{ed["date"]}</span>' if ed.get("date") else ""
    nav_prev = (f'<a href="edicao-{prev_ed}.html" style="text-decoration: none; padding: 8px 0; display: flex; flex-direction: column; gap: 4px"><span style="font-size: 13px; color: #585858">← Edição anterior</span><span style="font-size: 16px; font-weight: 500">{EDS[prev_ed]["title"]}</span></a>' if prev_ed else "<span></span>")
    nav_next = (f'<a href="edicao-{next_ed}.html" style="text-decoration: none; padding: 8px 0; display: flex; flex-direction: column; gap: 4px; text-align: right"><span style="font-size: 13px; color: #585858">Próxima edição →</span><span style="font-size: 16px; font-weight: 500">{EDS[next_ed]["title"]}</span></a>'
                if next_ed else '<a href="arquivo.html" style="text-decoration: none; padding: 8px 0; display: flex; flex-direction: column; gap: 4px; text-align: right"><span style="font-size: 13px; color: #585858">Arquivo</span><span style="font-size: 16px; font-weight: 500">Ver todas as edições →</span></a>')
    sub = f'<p style="margin: 0; font-size: 22px; line-height: 1.45; color: #585858">{ed["sub"]}</p>' if ed.get("sub") else ""
    main = f'''<main style="background: #FFFFFF">
<article style="max-width: 1040px; margin: 0 auto; padding: 56px 24px 88px; display: flex; flex-direction: column; gap: 28px">
<div style="max-width: 680px; width: 100%; margin: 0 auto; display: flex; flex-direction: column; gap: 16px">
<a href="arquivo.html" style="font-size: 14px; font-weight: 500; text-decoration: none; padding: 8px 0">← Todas as edições</a>
<div style="display: flex; gap: 8px; flex-wrap: wrap; align-items: center"><span style="font-size: 12px; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase; color: #FFFFFF; background: {C["primary"]}; padding: 6px 10px; border-radius: 9999px">{badge}</span>{meta}</div>
<h1 class="ed-title" style="margin: 0; font-size: 52px; line-height: 1.08; font-weight: 500; letter-spacing: -0.025em">{ed["title"]}</h1>
{sub}
</div>
<div style="max-width: 680px; width: 100%; margin: 8px auto 0; height: 1px; background: #DCDFE4"></div>
<div class="nl" style="width: 100%">
{content}
</div>
<div style="max-width: 680px; width: 100%; margin: 0 auto; display: flex; flex-direction: column; gap: 28px">
<div style="border: 1px solid {C["primary"]}; border-radius: 8px; padding: 32px; display: flex; flex-direction: column; gap: 14px; margin-top: 16px">
<h2 style="margin: 0; font-size: 26px; line-height: 1.25; font-weight: 500">Alguém te mandou esta edição?</h2>
<p style="margin: 0; font-size: 16px; line-height: 1.6; color: #585858">Receba a próxima direto no seu e-mail. É grátis.</p>
<label for="email-edicao" style="font-size: 14px; font-weight: 500">Seu melhor e-mail</label>
<div style="display: flex; flex-wrap: wrap; gap: 8px">
<input id="email-edicao" type="email" placeholder="voce@email.com" style="flex: 1 1 240px; min-width: 0; height: 52px; box-sizing: border-box; padding: 0 16px; font-family: inherit; font-size: 16px; border: 1px solid #9C9C9C; border-radius: 4px; background: #FFFFFF; color: #141414">
<a href="confirmacao.html" style="flex: 0 0 auto; display: inline-flex; align-items: center; justify-content: center; height: 52px; padding: 0 24px; box-sizing: border-box; background: {C["primary"]}; color: #FFFFFF; font-size: 16px; font-weight: 500; text-decoration: none; border-radius: 4px">Quero Receber</a>
</div>
</div>
<nav aria-label="Navegação entre edições" style="display: flex; justify-content: space-between; gap: 16px; flex-wrap: wrap; border-top: 1px solid #DCDFE4; padding-top: 24px">
{nav_prev}
{nav_next}
</nav>
</div>
</article>
</main>'''
    head = re.sub(r"<title>.*?</title>", f"<title>{BRAND_NAME} – {ed['title']}</title>", head_part)
    head = head.replace("</style>", CSS + "</style>", 1)
    open(os.path.join(OUTDIR, f"edicao-{n}.html"), "w", encoding="utf-8").write(head + main + foot_part)


EDS = cfg["editions"]
BRAND_NAME = cfg["brand_name"]
keys = sorted(EDS)
for i, n in enumerate(keys):
    render(EDS[n], n, keys[i - 1] if i else None, keys[i + 1] if i + 1 < len(keys) else None)
print("ok", keys)
