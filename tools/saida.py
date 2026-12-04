"""Monta a pasta site/ (o que vai para a hospedagem) e confere se nada está quebrado.

Chamado por tools/build_urls.py depois de gerar as páginas:
- copia assets/ para site/assets/ (sem PDFs, planilhas e arquivos do sistema);
- troca fotos que ainda não existem pela foto substituta indicada no onerror (evita downloads com erro);
- cria versões WebP das fotos e troca os endereços; põe largura/altura e carregamento sob demanda nas fotos;
- troca os vídeos do YouTube por uma capa que só carrega o vídeo no clique;
- põe a versão (hash) do main.css e do main.js nos endereços, para o navegador baixar a versão nova;
- gera o .htaccess (Hostinger) no modo producao;
- confere todos os links e imagens das páginas geradas. Se algo estiver quebrado, o build para com erro.
"""
import glob, hashlib, os, re, shutil, sys, urllib.parse

NAO_PUBLICAR = re.compile(r'(\.pdf|\.zip|\.xlsx|\.psd|\.ai|\.DS_Store|template-datasheet\.html)$', re.I)


def limpar(out):
    """Apaga o que foi gerado antes, menos as fotos (copiadas de novo só se mudaram)."""
    if not os.path.isdir(out):
        os.makedirs(out)
        return
    for nome in os.listdir(out):
        if nome == 'assets':
            continue
        p = os.path.join(out, nome)
        shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)


def copiar_assets(root, out):
    origem, destino = os.path.join(root, 'assets'), os.path.join(out, 'assets')
    vistos = set()
    for pasta, _, arqs in os.walk(origem):
        for a in arqs:
            src = os.path.join(pasta, a)
            rel = os.path.relpath(src, origem)
            if NAO_PUBLICAR.search(a):
                continue
            dst = os.path.join(destino, rel)
            vistos.add(rel)
            st = os.stat(src)
            if os.path.exists(dst):
                sd = os.stat(dst)
                if sd.st_size == st.st_size and int(sd.st_mtime) == int(st.st_mtime):
                    continue
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
    # remove de site/assets o que saiu de assets/
    for pasta, _, arqs in os.walk(destino, topdown=False):
        for a in arqs:
            rel = os.path.relpath(os.path.join(pasta, a), destino)
            raiz, ext = os.path.splitext(rel)
            if ext == '.webp' and any(raiz + e in vistos for e in EXT_FOTO + ('.JPG', '.JPEG', '.PNG')):
                continue  # WebP gerado pelo build a partir de uma foto que continua em assets/
            if rel not in vistos:
                os.remove(os.path.join(pasta, a))
        if not os.listdir(pasta):
            os.rmdir(pasta)


try:
    from PIL import Image
except ImportError:  # sem Pillow o site sai igual, só sem WebP e sem largura/altura nas fotos
    Image = None

LADO_MAX = 1600  # lado maior das fotos WebP (o site nunca mostra foto maior que isso)
EXT_FOTO = ('.jpg', '.jpeg', '.png')


def otimizar_imagens(out):
    """Cria uma versão .webp (menor e redimensionada) de cada foto JPG/PNG em site/assets/images.

    O original continua lá (usado nas prévias de WhatsApp e redes sociais, og:image). Só refaz o WebP se a foto mudou.
    Devolve {caminho_original: caminho_webp} das fotos em que o WebP ficou menor.
    """
    if Image is None:
        print('AVISO: Pillow não instalado (pip3 install pillow). Fotos publicadas sem WebP.')
        return {}
    mapa, usados, feitos = {}, set(), 0
    for pasta, _, arqs in os.walk(os.path.join(out, 'assets', 'images')):
        for a in sorted(arqs):
            raiz, ext = os.path.splitext(a)
            if ext.lower() not in EXT_FOTO:
                continue
            src, dst = os.path.join(pasta, a), os.path.join(pasta, raiz + '.webp')
            if dst in usados:  # mesma foto em .jpg e .png: só a primeira ganha WebP
                continue
            usados.add(dst)
            rel_src = os.path.relpath(src, out).replace(os.sep, '/')
            if not (os.path.exists(dst) and os.path.getmtime(dst) >= os.path.getmtime(src)):
                try:
                    _converte(src, dst)
                    feitos += 1
                except Exception as e:
                    print(f'AVISO: não converti {rel_src} para WebP ({e})')
                    continue
            if os.path.getsize(dst) < os.path.getsize(src):
                mapa[rel_src] = os.path.relpath(dst, out).replace(os.sep, '/')
    if feitos:
        print(f'WebP: {feitos} foto(s) convertida(s).')
    return mapa


def _converte(src, dst):
    im = Image.open(src)
    im.load()
    if max(im.size) > LADO_MAX:
        im.thumbnail((LADO_MAX, LADO_MAX), Image.LANCZOS)
    tem_alfa = im.mode in ('RGBA', 'LA') or (im.mode == 'P' and 'transparency' in im.info)
    im = im.convert('RGBA' if tem_alfa else 'RGB')
    if src.lower().endswith('.png'):
        # desenhos e ícones: sem perda; se ficar grande, com perda leve
        im.save(dst, 'WEBP', lossless=True, method=6)
        if os.path.getsize(dst) > os.path.getsize(src) * 0.8:
            im.save(dst, 'WEBP', quality=88, method=6)
    else:
        im.save(dst, 'WEBP', quality=80, method=6)


def _hash(caminho):
    return hashlib.md5(open(caminho, 'rb').read()).hexdigest()[:10]


FOTO_REF = re.compile(r'<meta\b[^>]*>|((?:\.\./)*(?:assets/)?images/[^"\'()\s?#]+?\.(?:jpe?g|png))', re.I)
IFRAME_YT = re.compile(r'<iframe\b[^>]*\ssrc="https://www\.youtube(?:-nocookie)?\.com/embed/([\w-]{6,})[^"]*"[^>]*>\s*</iframe>', re.I)


def _troca_webp(texto, mapa):
    """Troca o endereço das fotos pela versão .webp (menos nas tags <meta>, que as redes sociais leem)."""
    if not mapa:
        return texto

    def f(m):
        if not m.group(1):
            return m.group(0)
        ref = m.group(1)
        chave = urllib.parse.unquote(ref.lstrip('./'))
        if not chave.startswith('assets/'):
            chave = 'assets/' + chave
        if chave not in mapa:
            return ref
        return ref[: ref.rfind('.')] + '.webp'
    return FOTO_REF.sub(f, texto)


def _video(m):
    """Vídeo do YouTube só carrega quando a pessoa clica (a página abre mais rápido)."""
    vid = m.group(1)
    titulo = re.search(r'\stitle="([^"]*)"', m.group(0))
    titulo = titulo.group(1) if titulo else 'Vídeo STRAHL'
    return (f'<button type="button" class="yt-facade" data-yt="{vid}" data-titulo="{titulo}" '
            f'aria-label="Assistir ao vídeo: {titulo}">'
            f'<img src="https://i.ytimg.com/vi/{vid}/hqdefault.jpg" alt="" loading="lazy" decoding="async">'
            f'<span class="yt-play" aria-hidden="true"></span></button>')


def ajustar_html(out, mapa_webp=None):
    mapa_webp = mapa_webp or {}
    for rel in ('assets/css/main.css', 'assets/js/main.js', 'assets/js/busca-indice.js'):
        c = os.path.join(out, rel)
        if os.path.exists(c):
            s = open(c, encoding='utf-8').read()
            n = _troca_webp(s, mapa_webp)
            if n != s:
                open(c, 'w', encoding='utf-8').write(n)
    v_css = _hash(os.path.join(out, 'assets/css/main.css'))
    v_js = _hash(os.path.join(out, 'assets/js/main.js'))
    dims = {}

    def medida(caminho):
        if Image is None:
            return None
        if caminho not in dims:
            try:
                with Image.open(caminho) as im:
                    dims[caminho] = im.size
            except Exception:
                dims[caminho] = None
        return dims[caminho]

    def foto(m):
        tag = m.group(0)
        src = re.search(r'\ssrc="([^"]+)"', tag)
        alt = re.search(r"""onerror="this\.onerror=null;this\.src='([^']+)'\"""", tag)
        if not src or not alt or src.group(1).startswith(('http', '//', 'data:')):
            return tag
        if os.path.exists(os.path.join(out, urllib.parse.unquote(src.group(1).split('?')[0]))):
            return tag
        tag = tag.replace(f'src="{src.group(1)}"', f'src="{alt.group(1)}"', 1)
        return tag.replace(alt.group(0), '').replace('  ', ' ')

    for f in glob.glob(os.path.join(out, '**/*.html'), recursive=True):
        s = open(f, encoding='utf-8').read()
        n = re.sub(r'assets/css/main\.css(\?v=[^"\']*)?', f'assets/css/main.css?v={v_css}', s)
        n = re.sub(r'assets/js/main\.js(\?v=[^"\']*)?', f'assets/js/main.js?v={v_js}', n)
        n = re.sub(r'<img\b[^>]*\sonerror="[^"]*"[^>]*>', foto, n)
        n = IFRAME_YT.sub(_video, n)
        n = _troca_webp(n, mapa_webp)
        pasta_pagina = '' if '<base href=' in n else os.path.dirname(os.path.relpath(f, out))
        corpo = n.find('<body')
        # o menu do topo tem fotos (megamenu) que não contam como "topo da página"
        inicio_pagina = max(n.find('class="page'), corpo)
        contador = [0]

        def img(m):
            tag = m.group(0)
            src = re.search(r'\ssrc="([^"]+)"', tag)
            if not src or src.group(1).startswith(('http', '//', 'data:')):
                return tag
            icone = src.group(1).split('?')[0].lower().endswith('.svg')
            if not icone and corpo + m.start() >= inicio_pagina:
                contador[0] += 1
            # largura e altura reais: o navegador reserva o espaço e a página não "pula" ao carregar
            if not re.search(r'\s(width|height)=', tag):
                c = urllib.parse.unquote(src.group(1).split('?')[0])
                c = os.path.normpath(os.path.join(out, pasta_pagina, c)) if not c.startswith('/') else os.path.join(out, c.lstrip('/'))
                d = medida(c)
                if d:
                    tag = tag[:4] + f' width="{d[0]}" height="{d[1]}" data-dim' + tag[4:]
            # as 3 primeiras fotos (logo e topo da página) carregam logo; as outras quando chegam perto da tela (ícones SVG sempre)
            no_menu = corpo + m.start() < inicio_pagina and 'brand-logo' not in tag
            depois_do_topo = no_menu or contador[0] > 3
            if not icone and depois_do_topo and 'loading=' not in tag:
                tag = tag[:4] + ' loading="lazy"' + tag[4:]
            if 'decoding=' not in tag:
                tag = tag[:4] + ' decoding="async"' + tag[4:]
            return tag
        if corpo >= 0:
            n = n[:corpo] + re.sub(r'<img\b[^>]*>', img, n[corpo:])
        if n != s:
            open(f, 'w', encoding='utf-8').write(n)


def htaccess(out, redireciona, dominio):
    regras = '\n'.join(f'RewriteRule ^{re.escape(a)}(\\.html)?/?$ /{n} [L,R=301]' for a, n in redireciona.items())
    host = urllib.parse.urlparse(dominio).netloc
    texto = f'''# Gerado por tools/build_urls.py (modo producao). Não editar à mão: rodar o build de novo.
# Hospedagem Hostinger (Apache/LiteSpeed). Ativar também "Forçar HTTPS" no painel da Hostinger.

Options -MultiViews -Indexes
DirectoryIndex index.html
ErrorDocument 404 /404.html

RewriteEngine On

# Endereço sem www leva ao www
RewriteCond %{{HTTP_HOST}} ^{re.escape(host.replace('www.', ''))}$ [NC]
RewriteRule ^ https://{host}%{{REQUEST_URI}} [L,R=301]

# Endereços antigos (301 = mudou para sempre; o Google passa a posição para o novo)
{regras}

# Endereço com .html leva ao endereço sem .html (uma URL só por página)
RewriteCond %{{THE_REQUEST}} \\s/+([^?\\s]*?)\\.html[\\s?]
RewriteCond %1 !(^|/)index$
RewriteRule ^ /%1 [L,R=301]

# Endereço sem .html abre o arquivo .html
RewriteCond %{{REQUEST_FILENAME}} !-d
RewriteCond %{{REQUEST_FILENAME}}.html -f
RewriteRule ^(.+?)/?$ $1.html [L]

# Compressão
<IfModule mod_deflate.c>
  AddOutputFilterByType DEFLATE text/html text/css application/javascript text/javascript application/json image/svg+xml application/xml application/rss+xml text/plain
</IfModule>

# Cache no navegador: páginas sempre atualizadas; CSS e JS têm versão no endereço; fotos 30 dias
<IfModule mod_expires.c>
  ExpiresActive On
  ExpiresDefault "access plus 1 day"
  ExpiresByType text/html "access plus 0 seconds"
  ExpiresByType application/xml "access plus 1 hour"
  ExpiresByType application/rss+xml "access plus 1 hour"
  ExpiresByType text/css "access plus 1 year"
  ExpiresByType application/javascript "access plus 1 year"
  ExpiresByType text/javascript "access plus 1 year"
  ExpiresByType image/jpeg "access plus 30 days"
  ExpiresByType image/png "access plus 30 days"
  ExpiresByType image/webp "access plus 30 days"
  ExpiresByType image/svg+xml "access plus 30 days"
  ExpiresByType video/mp4 "access plus 30 days"
</IfModule>

# Segurança básica
<IfModule mod_headers.c>
  Header always set X-Content-Type-Options "nosniff"
  Header always set Referrer-Policy "strict-origin-when-cross-origin"
  Header always set X-Frame-Options "SAMEORIGIN"
</IfModule>
'''
    open(os.path.join(out, '.htaccess'), 'w', encoding='utf-8').write(texto)


IGNORA = re.compile(r'^(https?:|//|mailto:|tel:|javascript:|#|data:|whatsapp:)', re.I)


def verificar(out, base, ext):
    """Confere href, src e url() de todas as páginas. Devolve a lista de problemas."""
    problemas = []
    arquivos = set()
    for pasta, _, arqs in os.walk(out):
        for a in arqs:
            arquivos.add(os.path.relpath(os.path.join(pasta, a), out).replace(os.sep, '/'))

    def existe(caminho, pasta_pagina=''):
        c = urllib.parse.unquote(caminho.split('#')[0].split('?')[0])
        if c.startswith(base):
            c = c[len(base):]
        elif pasta_pagina and not c.startswith('/'):
            c = os.path.normpath(os.path.join(pasta_pagina, c)).replace(os.sep, '/')
        c = c.lstrip('/')
        if c == '' or c in arquivos:
            return True
        if c.endswith('/'):
            return c + 'index.html' in arquivos
        return (not ext and (c + '.html' in arquivos or c + '/index.html' in arquivos))

    for f in sorted(glob.glob(os.path.join(out, '**/*.html'), recursive=True)):
        rel = os.path.relpath(f, out)
        s = open(f, encoding='utf-8').read()
        s = re.sub(r'<!--.*?-->|<script\b[^>]*>.*?</script>', ' ', s, flags=re.S)
        # páginas com <base href> resolvem a partir da raiz; as outras, a partir da própria pasta
        pasta_pagina = '' if '<base href=' in s else os.path.dirname(rel)
        refs = re.findall(r'\s(?:href|src|poster)="([^"]*)"', s)
        refs += re.findall(r'url\([\'"]?([^\'")]+)[\'"]?\)', s)
        for r in set(refs):
            if not r or IGNORA.match(r) or '{' in r:
                continue
            if not existe(r, pasta_pagina):
                problemas.append(f'{rel}: {r}')
    css = os.path.join(out, 'assets/css/main.css')
    for r in set(re.findall(r'url\([\'"]?([^\'")]+)[\'"]?\)', open(css, encoding='utf-8').read())):
        if IGNORA.match(r):
            continue
        alvo = os.path.normpath(os.path.join('assets/css', urllib.parse.unquote(r.split('?')[0]))).replace(os.sep, '/')
        if alvo not in arquivos:
            problemas.append(f'assets/css/main.css: {r}')
    return problemas
