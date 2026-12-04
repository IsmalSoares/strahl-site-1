"""Blog STRAHL: gera blog/index.html e uma página por post a partir de blog-fonte/posts/*.html.

Cada post é um arquivo com um cabeçalho entre <!-- e --> e o texto em HTML simples logo abaixo:

    <!--
    titulo: Como escolher a tomada industrial certa
    descricao: Até 158 caracteres. É o texto que aparece no Google.
    data: 2026-12-04
    atualizado: 2026-12-04
    categoria: Produtos            (Produtos, Lançamentos, Institucional ou Transparência)
    capa: assets/images/blog/SLUG/capa.jpg
    capa_alt: Descrição da foto de capa
    linhas: cekton, storm-block    (páginas de linha citadas; viram cartões no fim do post)
    url_antiga: https://blog.strahl.com/SLUG/   (só para posts que vieram do WordPress)
    -->
    <p>Primeiro parágrafo…</p>
    <h2>Subtítulo</h2>

O nome do arquivo é o endereço do post: blog-fonte/posts/SLUG.html -> www.strahl.com/blog/SLUG
Links para páginas do site: href="linhas/storm-block-ip67" ou href="blog/OUTRO-SLUG" (sem .html).
Chamado por tools/build_urls.py.
"""
import datetime, email.utils, glob, html, json, math, os, re

PASTA = 'blog-fonte/posts'
CATEGORIAS = ['Produtos', 'Lançamentos', 'Institucional', 'Transparência']
MESES = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro']

# cartões das linhas citadas no post: página -> (selo, nome, foto)
LINHAS = {
    'cekton': ('Tomadas e plugues', 'Linha Cekton', 'assets/images/cekton/produto_3076ck_principal.jpg'),
    'storm-block': ('Linha IP67', 'Storm Block', 'assets/images/Storm%20Block/banner-produto.jpg'),
    'data-block': ('Data centers', 'Data Block', 'assets/images/data-block/Data-Block-Plugue-e-Acoplamento-Azul.jpg'),
    'mining-termoplastica': ('Bloqueio mecânico', 'Mining Block', 'assets/images/mining/BM-4206.jpg'),
    'schuko': ('Padrão alemão', 'Linha Schuko', 'assets/images/Schuko/133zBC.jpg'),
    'unidades-combinadas': ('Tomada e proteção', 'Unidades Combinadas', 'assets/images/unidadescombinadas/2910-Fechada.jpg'),
    'qd': ('Distribuição', 'Quadros de Distribuição', 'assets/images/QDs/Abertura-de-linha-QDs.jpg'),
    'hidrometro': ('Medição de água', 'Caixas para Hidrômetro', 'assets/images/Caixas-de-Medicao-de-Agua/01-Caixas-para-Hidrometro/Caixas-para-Hidrometro-abertura.jpg'),
    'caixas-passagem': ('Instalação', 'Caixas de Passagem', 'assets/images/Caixas-e-Centros-de-Medicao/06-Caixas-de-Passagem-e-Distribuicao/Caixas-de-Passagem-abertura.jpg'),
    'caixas-individuais': ('Medição de energia', 'Caixas de Medição Individuais', 'assets/images/Caixas-e-Centros-de-Medicao/05-Caixas-de-Medicao-Individuais/Caixas-Individuais-abertura.jpg'),
    'cmas': ('Medição de energia', 'CMAs', 'assets/images/Caixas-e-Centros-de-Medicao/01-CMAs/CMA-abertura.jpg'),
}


def _texto(h):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h))).strip()


def _data_br(d):
    a, m, dia = d.split('-')
    return f'{int(dia)} de {MESES[int(m) - 1]} de {a}'


def carregar(root):
    posts = []
    for f in glob.glob(os.path.join(root, PASTA, '*.html')):
        s = open(f, encoding='utf-8').read()
        m = re.match(r'\s*<!--(.*?)-->\s*', s, re.S)
        assert m, f'{f}: falta o cabeçalho <!-- titulo: ... -->'
        meta = dict((k.strip(), v.strip()) for k, v in re.findall(r'^\s*([a-z_]+):(.*)$', m.group(1), re.M))
        for k in ('titulo', 'descricao', 'data', 'categoria'):
            assert meta.get(k), f'{f}: falta "{k}" no cabeçalho'
        corpo = s[m.end():].strip()
        p = dict(meta)
        p['slug'] = os.path.basename(f)[:-5]
        p['rota'] = 'blog/' + p['slug']
        p['corpo'] = corpo
        p['linhas'] = [x.strip() for x in meta.get('linhas', '').split(',') if x.strip()]
        p['atualizado'] = meta.get('atualizado') or meta['data']
        palavras = len(_texto(re.sub(r'<script\b.*?</script>', ' ', corpo, flags=re.S)).split())
        p['leitura'] = max(1, math.ceil(palavras / 200))
        p['texto'] = _texto(re.sub(r'<script\b.*?</script>', ' ', corpo, flags=re.S))
        posts.append(p)
    posts.sort(key=lambda p: p['data'], reverse=True)
    return posts


def _links(h, ctx):
    """href="blog/slug" e href="linhas/..." ganham .html no modo local."""
    rotas = set(ctx['ROTAS'].values())
    def troca(m):
        alvo = m.group(1)
        if alvo.startswith('blog/') and alvo != 'blog/':
            return f'href="{alvo}{ctx["EXT"]}"'
        if alvo in rotas and alvo:
            return f'href="{alvo}{ctx["EXT"]}"'
        return m.group(0)
    return re.sub(r'href="([a-z0-9/-]*)"', troca, h)


def _cabeca(ctx, titulo, desc, rota, imagem=None, tipo='website'):
    h = ctx['ajusta_cabeca']('home', titulo, desc, rota)
    h = h.replace('<meta property="og:type" content="website">', f'<meta property="og:type" content="{tipo}">', 1)
    if imagem:
        h = h.replace('<link rel="canonical"', f'<meta property="og:image" content="{ctx["DOMINIO"]}{imagem}">\n<link rel="canonical"', 1)
    if rota == 'blog/':
        h = h.replace('</head>', f'<link rel="alternate" type="application/rss+xml" title="Blog STRAHL" href="{ctx["DOMINIO"]}blog/feed.xml">\n</head>', 1)
    return h


def _menu_ativo(h):
    return h.replace('class="nav-link" id="nav-blog"', 'class="nav-link active" id="nav-blog"')


def _cartao(p, ctx, grande=False):
    capa = f'<img src="{p["capa"]}" alt="{html.escape(p.get("capa_alt") or p["titulo"])}" loading="lazy">' if p.get('capa') else ''
    return (f'<a class="blog-card{" blog-card--destaque" if grande else ""}" href="{p["rota"]}{ctx["EXT"]}" data-cat="{html.escape(p["categoria"])}">'
            f'<span class="blog-card-img">{capa}</span>'
            f'<span class="blog-card-body"><span class="blog-cat">{html.escape(p["categoria"])}</span>'
            f'<strong>{html.escape(p["titulo"])}</strong>'
            f'<span class="blog-card-resumo">{html.escape(p["descricao"])}</span>'
            f'<span class="blog-meta">{_data_br(p["data"])} · {p["leitura"]} min de leitura</span></span></a>')


def _pagina(ctx, cabeca, bloco):
    pagina = cabeca + '<main id="main-content">\n' + bloco + '\n</main>\n\n' + ctx['rodape']
    return _menu_ativo(ctx['links_reais'](pagina))


def _grava(ctx, rota_arquivo, conteudo):
    destino = os.path.join(ctx['ROOT'], rota_arquivo)
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    open(destino, 'w', encoding='utf-8').write(conteudo)


def gerar(ctx, posts):
    D, EXT = ctx['DOMINIO'], ctx['EXT']
    # limpa posts antigos gerados (post apagado da fonte some do site)
    pasta = os.path.join(ctx['ROOT'], 'blog')
    if os.path.isdir(pasta):
        for f in glob.glob(os.path.join(pasta, '*.html')):
            os.remove(f)

    # ── página inicial do blog ──
    usadas = [c for c in CATEGORIAS if any(p['categoria'] == c for p in posts)]
    chips = '<button class="blog-filtro active" data-cat="" onclick="blogFiltro(this)">Todos</button>' + ''.join(
        f'<button class="blog-filtro" data-cat="{html.escape(c)}" onclick="blogFiltro(this)">{html.escape(c)}</button>' for c in usadas)
    # destaque: o post mais recente que não seja relatório obrigatório (Transparência)
    destaque = next((p for p in posts if p['categoria'] != 'Transparência'), posts[0])
    lista = _cartao(destaque, ctx, True) + ''.join(_cartao(p, ctx) for p in posts if p is not destaque)
    ld = {'@context': 'https://schema.org', '@type': 'Blog', 'name': 'Blog STRAHL', 'url': D + 'blog/',
          'publisher': {'@type': 'Organization', 'name': 'STRAHL', 'url': D},
          'blogPost': [{'@type': 'BlogPosting', 'headline': p['titulo'], 'url': D + p['rota'], 'datePublished': p['data']} for p in posts[:20]]}
    bloco = f'''<div class="page active blog-page" id="page-blog">
  <div class="breadcrumb"><div class="breadcrumb-inner"><span onclick="goTo('home')">Home</span><span class="sep">/</span><span class="current">Blog</span></div></div>
  <section class="blog-hero">
    <div class="container">
      <div class="section-label" style="color:#fff;opacity:.75">Blog STRAHL</div>
      <h1>Conteúdo técnico sobre <span>instalações elétricas</span></h1>
      <p>Guias de produtos, normas, instalação e notícias da STRAHL, fabricante brasileiro de materiais elétricos desde 1986.</p>
    </div>
  </section>
  <section class="py-section" style="background:var(--gray-bg)">
    <div class="container">
      <div class="blog-filtros" role="group" aria-label="Filtrar por categoria">{chips}</div>
      <div class="blog-grid">{lista}</div>
    </div>
  </section>
  <script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</div>'''
    cab = _cabeca(ctx, 'Blog STRAHL | Tomadas Industriais, Caixas de Medição e Instalações Elétricas',
                  'Guias técnicos, normas e novidades sobre tomadas e plugues industriais, caixas de medição de energia e água e quadros de distribuição. Blog da STRAHL.',
                  'blog/')
    _grava(ctx, 'blog/index.html', _pagina(ctx, cab, bloco))

    # ── um arquivo por post ──
    for i, p in enumerate(posts):
        corpo = _links(p['corpo'], ctx)
        rel = [q for q in posts if q is not p and q['categoria'] == p['categoria']][:3]
        if len(rel) < 3:
            rel += [q for q in posts if q is not p and q not in rel][:3 - len(rel)]
        cards_linhas = ''.join(
            f'<div class="lr-rel" onclick="goTo(\'{pid}\')"><img src="{LINHAS[pid][2]}" alt="{LINHAS[pid][1]}" loading="lazy">'
            f'<div class="lr-rel-body"><span>{LINHAS[pid][0]}</span><h3>{LINHAS[pid][1]}</h3></div></div>'
            for pid in p['linhas'] if pid in LINHAS)
        sec_linhas = (f'''<div class="blog-linhas"><h2 class="blog-sub">Linhas citadas neste artigo</h2><div class="lr-related">{cards_linhas}</div></div>'''
                      if cards_linhas else '')
        capa = (f'<figure class="blog-capa"><img src="{p["capa"]}" alt="{html.escape(p.get("capa_alt") or p["titulo"])}"></figure>'
                if p.get('capa') else '')
        ld = {'@context': 'https://schema.org', '@type': 'BlogPosting', 'headline': p['titulo'][:110],
              'description': p['descricao'], 'datePublished': p['data'], 'dateModified': p['atualizado'],
              'mainEntityOfPage': D + p['rota'], 'inLanguage': 'pt-BR', 'articleSection': p['categoria'],
              'author': {'@type': 'Organization', 'name': 'STRAHL', 'url': D},
              'publisher': {'@type': 'Organization', 'name': 'STRAHL', 'url': D}}
        if p.get('capa'):
            ld['image'] = D + p['capa']
        trilha = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Home', 'item': D},
            {'@type': 'ListItem', 'position': 2, 'name': 'Blog', 'item': D + 'blog/'},
            {'@type': 'ListItem', 'position': 3, 'name': p['titulo'], 'item': D + p['rota']}]}
        kit_titulo = html.escape(re.sub('[\'"]', '', p['titulo']))
        atualizado = (f' · atualizado em {_data_br(p["atualizado"])}' if p['atualizado'] > p['data'] else '')
        bloco = f'''<div class="page active blog-page" id="page-blog-post">
  <div class="breadcrumb"><div class="breadcrumb-inner"><span onclick="goTo('home')">Home</span><span class="sep">/</span><a href="blog/">Blog</a><span class="sep">/</span><span class="current">{html.escape(p["titulo"])}</span></div></div>
  <article class="blog-art">
    <div class="blog-art-head">
      <a class="blog-cat" href="blog/?categoria={html.escape(p["categoria"])}">{html.escape(p["categoria"])}</a>
      <h1>{html.escape(p["titulo"])}</h1>
      <p class="blog-meta">Por STRAHL · <time datetime="{p["data"]}">{_data_br(p["data"])}</time>{atualizado} · {p["leitura"]} min de leitura</p>
    </div>
    {capa}
    <div class="blog-corpo">
{corpo}
    </div>
    <aside class="blog-cta">
      <div>
        <strong>Precisa de ajuda para especificar?</strong>
        <p>A equipe técnica da STRAHL indica o produto certo para a sua instalação.</p>
      </div>
      <div class="blog-cta-botoes">
        <a class="btn-primary" href="https://api.whatsapp.com/send/?phone=551150393999&amp;text=Ol%C3%A1%2C%20vim%20pelo%20Blog%20STRAHL" target="_blank" rel="noopener">FALAR NO WHATSAPP</a>
        <button class="btn-secondary" onclick="abrirKitTecnico('Blog: {kit_titulo}')">SOLICITAR KIT TÉCNICO</button>
      </div>
    </aside>
    {sec_linhas}
  </article>
  <section class="py-section" style="background:var(--gray-bg)">
    <div class="container">
      <h2 class="blog-sub">Leia também</h2>
      <div class="blog-grid blog-grid--3">{"".join(_cartao(q, ctx) for q in rel)}</div>
      <p style="text-align:center;margin-top:28px"><a class="btn-secondary" href="blog/">VER TODOS OS ARTIGOS</a></p>
    </div>
  </section>
  <script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
  <script type="application/ld+json">{json.dumps(trilha, ensure_ascii=False)}</script>
</div>'''
        cab = _cabeca(ctx, f'{p["titulo"]} | Blog STRAHL', p['descricao'], p['rota'], p.get('capa'), 'article')
        _grava(ctx, p['rota'] + '.html', _pagina(ctx, cab, bloco))

    # ── feed RSS (para leitores de notícias e para o Google Discover) ──
    itens = ''.join(
        f'<item><title>{html.escape(p["titulo"])}</title><link>{D}{p["rota"]}</link><guid>{D}{p["rota"]}</guid>'
        f'<pubDate>{email.utils.format_datetime(datetime.datetime.fromisoformat(p["data"] + "T09:00:00-03:00"))}</pubDate><category>{html.escape(p["categoria"])}</category>'
        f'<description>{html.escape(p["descricao"])}</description></item>' for p in posts[:30])
    _grava(ctx, 'blog/feed.xml', f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>Blog STRAHL</title>'
                                 f'<link>{D}blog/</link><description>Conteúdo técnico da STRAHL</description><language>pt-BR</language>{itens}</channel></rss>\n')

    # ── lista para o administrador do blog antigo configurar os redirecionamentos 301 ──
    linhas = [f'{p["url_antiga"]}  ->  {D}{p["rota"]}' for p in posts if p.get('url_antiga')]
    linhas.append(f'https://blog.strahl.com/  ->  {D}blog/')
    linhas.append(f'https://blog.strahl.com/category/*  ->  {D}blog/')
    open(os.path.join(ctx['ROOT'], 'tools/blog-redirecionamentos-301.txt'), 'w', encoding='utf-8').write(
        'Redirecionamentos 301 do blog antigo (blog.strahl.com) para o site novo.\n'
        'Configurar no servidor do blog antigo quando o site novo estiver em www.strahl.com.\n\n' + '\n'.join(linhas) + '\n')
    return ['blog/'] + [p['rota'] for p in posts]
