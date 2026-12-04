"""Monta a pasta site/ (o que vai para a hospedagem) e confere se nada está quebrado.

Chamado por tools/build_urls.py depois de gerar as páginas:
- copia assets/ para site/assets/ (sem PDFs, planilhas e arquivos do sistema);
- troca fotos que ainda não existem pela foto substituta indicada no onerror (evita downloads com erro);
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
            if rel not in vistos:
                os.remove(os.path.join(pasta, a))
        if not os.listdir(pasta):
            os.rmdir(pasta)


def _hash(caminho):
    return hashlib.md5(open(caminho, 'rb').read()).hexdigest()[:10]


def ajustar_html(out):
    v_css = _hash(os.path.join(out, 'assets/css/main.css'))
    v_js = _hash(os.path.join(out, 'assets/js/main.js'))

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
