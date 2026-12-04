# STRAHL — Site Institucional

## Stack
HTML/CSS/JS puro, sem framework. Um build em Python gera o site estático na pasta `site/`
(biblioteca padrão + Pillow para as fotos WebP: `pip3 install pillow`; sem Pillow o site sai sem WebP).
Sem banco de dados e sem PHP: qualquer hospedagem de arquivos serve (oficial: Hostinger).

## Estrutura de pastas
```
strahl-site/
├── index-fonte.html          ← FONTE: todas as páginas juntas (é aqui que se edita o conteúdo)
├── blog-fonte/posts/         ← FONTE: um arquivo por post do blog
├── assets/                   ← FONTE: css/main.css, js/main.js, images/, datasheets/ (impressão)
│   └── images/<linha>/       ← pastas em minúsculas-com-hífen, sem espaço nem acento
├── tools/
│   ├── build_urls.py         ← gera o site (ROTAS, SEO, 404, sitemap, robots)
│   ├── blog.py               ← gera o blog
│   ├── saida.py              ← copia assets, .htaccess, confere links e imagens
│   └── blog-redirecionamentos-301.txt
├── .github/workflows/piloto.yml  ← GitHub gera e publica o piloto a cada push
├── site/                     ← GERADO pelo build. Vai para a hospedagem. Não editar, não vai para o GitHub
├── _material-local/          ← catálogos PDF, planilhas, zips, backups. Só no computador (fora do GitHub)
├── README.md · CLAUDE.md · AGENTS.md
```
Nunca colocar no `assets/` arquivos internos (.pdf, .xlsx, .zip): o `.gitignore` bloqueia e o build não publica.
Nomes novos de pasta e arquivo: minúsculas, hífen no lugar de espaço, sem acento (o servidor da Hostinger
diferencia maiúsculas de minúsculas; o Mac não, então um erro de maiúscula só aparece no ar).

## Páginas
Cada página é um `<div class="page" id="page-NOME">` dentro do `index-fonte.html`; o build gera um arquivo por página
conforme a tabela `ROTAS` (ex.: `page-storm-block` → `site/linhas/storm-block-ip67.html`).

## Fluxo: correção → aprovação → publicação
1. **Editar** as fontes (`index-fonte.html`, `blog-fonte/`, `assets/`).
2. **Testar no computador:** `python3 tools/build_urls.py local` e abrir http://localhost:3000
   (servidor: `python3 -m http.server 3000 --directory site`).
3. **Piloto (aprovação):** commit e push pelo GitHub Desktop na branch `site/paginas-ricas-segmentos`.
   O GitHub Actions roda o build no modo `teste` e publica em https://ismalsoares.github.io/strahl-site-1/.
4. **Publicar na Hostinger (só versão aprovada):** `python3 tools/build_urls.py producao` e enviar o CONTEÚDO
   da pasta `site/` (inclusive o arquivo oculto `.htaccess`) para o `public_html` do www.strahl.com.
   Depois rodar `python3 tools/build_urls.py local` de novo para voltar a testar no computador.
- O build confere todos os links e imagens. Se houver algo quebrado ele para com **ERRO** e lista o que corrigir;
  no GitHub o piloto não é atualizado. Nada quebrado chega ao ar.
- Histórico/backup: cada commit no GitHub é uma versão que pode ser recuperada.

## Build: detalhes
- Modos: `local` (links com `.html`), `teste` (piloto, com noindex), `producao` (www.strahl.com, sem noindex, com `.htaccess`).
- As URLs mantêm as já indexadas do strahl.com (`/linhas/...`). A tabela `ROTAS` fica em `tools/build_urls.py`
  e em `assets/js/main.js` (as duas precisam ser iguais). Endereços antigos: `REDIRECIONA` (vira 301 no `.htaccess`).
- Fotos: continuar colocando JPG/PNG em `assets/images/` e citando o .jpg/.png no `index-fonte.html`. O build cria a versão
  WebP (lado maior até 1600 px), troca os endereços no site, põe `width`/`height` reais e `loading="lazy"` (menos nas
  3 primeiras fotos da página). As tags `<meta>` (og:image) continuam com o JPG, que as redes sociais leem melhor.
  Só refaz o WebP de foto que mudou (o primeiro build depois de apagar `site/` leva cerca de 1 minuto).
- Vídeos do YouTube: colar o `<iframe>` normal (embed). O build troca por uma capa leve; o vídeo (youtube-nocookie)
  só carrega quando a pessoa clica.
- Versão do CSS/JS: o build põe sozinho `?v=<hash>` no `main.css` e `main.js` (não precisa trocar à mão).
- Fotos que ainda não existem com `onerror="this.onerror=null;this.src='OUTRA.jpg'"`: o build já aponta para a substituta.
- Blog (`www.strahl.com/blog/`): cada post é um arquivo `blog-fonte/posts/SLUG.html` (cabeçalho com titulo,
  descricao, data, categoria, capa, linhas; depois o texto em HTML simples). Imagens em `assets/images/blog/SLUG/`.
  O build (`tools/blog.py`) gera `blog/index.html`, um arquivo por post, `blog/feed.xml`, entra no sitemap e na
  pesquisa. Os 26 posts vieram do WordPress antigo (blog.strahl.com); a lista de redirecionamentos 301 para o
  servidor antigo fica em `tools/blog-redirecionamentos-301.txt`.
- Conteúdo guardado fora do ar: o que estiver entre `<!--OCULTO-->` e `<!--/OCULTO-->` no `index-fonte.html` não vai
  para o site. Hoje: homologação COPASA (textos, SKU CX-UMA/COPASA e foto; contador da Home de 5+ para 4+) e a faixa
  "Empresas que usam as Caixas de Medição de Água". Para voltar a mostrar, apagar só os marcadores.
- Pesquisa do site: o build gera `site/assets/js/busca-indice.js` com o texto de cada página e post. O arquivo só é
  baixado quando a pessoa clica no campo. Código em `main.js` (funções `busca*`).

## Navegação
Links internos: `onclick="goTo('nome-da-pagina')"`; o build troca por link real (`href`) para o Google.
Novas páginas devem:
1. Adicionar `<div class="page" id="page-NOME">...</div>` no `index-fonte.html`
2. Adicionar a rota em `ROTAS` (em `tools/build_urls.py` e em `assets/js/main.js`)
3. Adicionar link no menu com `onclick="goTo('NOME')"`

## Padrão visual
- Cores: vermelho (#c0392b) = 380-440V | azul (#2e6da4) = 220-240V | navy (#1a2744)
- Fonte: Barlow + Barlow Condensed (Google Fonts)
- Ícones: Material Symbols Outlined (Google)
- Sem framework CSS — estilos todos em main.css

## Convenções
- Todo conteúdo em português brasileiro
- Sem dependências externas de imagem (tudo local em assets/images/)

## Contexto do produto
STRAHL é fabricante brasileiro de materiais elétricos industriais.
Linha Cekton = plugues e tomadas industriais (principal linha do site).
3076/CK = plugue 16A 2P+T · 4079/CK = plugue 16A 3P+T (9h, 220-240V) · 5276/CK = plugue 32A 3P+N+T.

---

## ▶ COMO GERAR UM NOVO DATASHEET (leia isto antes de qualquer trabalho)

### Passo 0 — Arquivos que o usuário fornece
Todos ficam em `assets/images/cekton/CODIGOzCK/` (pasta já criada pelo usuário):
- `imagem_CODIGOzCK-principal.jpg` — 1200×1200px JPEG
- `imagem_CODIGOzCK-frente.jpg`
- `imagem_CODIGOzCK-lateral.jpg`
- `imagem_CODIGOzCK-traseira.jpg`
- `desenho_CODIGOzCK.png` — desenho técnico exportado como PNG
- `CODIGOzCK-Referencia.pdf` — PDF de referência com specs

### Passo 1 — Gerar thumbs (bash, ImageMagick)
```bash
BASE=assets/images/cekton/CODIGOzCK
for pos in principal frente lateral traseira; do
  convert "$BASE/imagem_CODIGOzCK-${pos}.jpg" -resize 300x300 -quality 85 "$BASE/thumb_CODIGOzCK-${pos}.jpg"
done
```

### Passo 2 — Criar arquivo de impressão
Copiar `assets/datasheets/template-datasheet.html` para `datasheet-CODIGOck-print.html`
e substituir todos os `{{PLACEHOLDER}}` (ver lista no topo do template).

### Passo 3 — Adicionar página ao index-fonte.html
Copiar o bloco de um datasheet existente (ex: page-datasheet-5276) e substituir:
- ID da div: `id="page-datasheet-NOME"`
- Referências de imagem: `cekton/CODIGOzCK/imagem_CODIGOzCK-*.jpg`
- Referências de thumb: `cekton/CODIGOzCK/thumb_CODIGOzCK-*.jpg`
- Referência do desenho: `cekton/CODIGOzCK/desenho_CODIGOzCK.png`
- Função JS da galeria: `dsCODIGOSetImg`
- Link do botão Comprar: `variant_id=XXXX`
- Link do botão Baixar PDF: `datasheet-CODIGOck-print.html`
- Todos os valores técnicos (corrente, polos, tensão, IP, IK, etc.)

### Passo 4 — Adicionar função de galeria no main.js
```javascript
function dsCODIGOSetImg(thumb, src) {
  document.querySelectorAll('#page-datasheet-NOME .ds-thumb').forEach(function(t) { t.classList.remove('active'); });
  thumb.classList.add('active');
  var main = document.getElementById('ds-CODIGO-main-photo');
  if (main) main.src = src;
}
```

### Passo 5 — Adicionar SKU na tabela da Linha Cekton
No index-fonte.html, seção `page-cekton`, adicionar linha com:
```html
<td><a class="sku featured" href="javascript:void(0)" onclick="goTo('datasheet-NOME')">CODIGO/CK</a></td>
```

### Passo 6 — Commit e push no branch correto
```bash
git checkout -b datasheet/CODIGOck
git add assets/images/cekton/CODIGOzCK/ assets/datasheets/datasheet-CODIGOck-print.html index-fonte.html assets/js/main.js
git commit -m "feat: adiciona datasheet CODIGO/CK"
git push origin datasheet/CODIGOck
```

---

## Padrão de imagens (novo — a partir de 5276/CK)
Cada produto tem sua própria pasta `assets/images/cekton/CODIGOzCK/` com:

| Arquivo | Dimensão | Fornecido por |
|---|---|---|
| `imagem_CODIGOzCK-principal.jpg` | 1200×1200px | Usuário |
| `imagem_CODIGOzCK-frente.jpg` | 1200×1200px | Usuário |
| `imagem_CODIGOzCK-lateral.jpg` | 1200×1200px | Usuário |
| `imagem_CODIGOzCK-traseira.jpg` | 1200×1200px | Usuário |
| `thumb_CODIGOzCK-principal.jpg` | 300×300px | Gerado (Claude) |
| `thumb_CODIGOzCK-frente.jpg` | 300×300px | Gerado (Claude) |
| `thumb_CODIGOzCK-lateral.jpg` | 300×300px | Gerado (Claude) |
| `thumb_CODIGOzCK-traseira.jpg` | 300×300px | Gerado (Claude) |
| `desenho_CODIGOzCK.png` | — | Usuário (exportado do CAD/PDF) |
| `CODIGOzCK-Referencia.pdf` | — | Usuário |

**Nota:** 3076/CK e 4079/CK ainda usam o padrão antigo (`produto_CODIGOCK_*.jpg`).
Migrar quando houver atualização das imagens desses produtos.

## Bitola do cabo por corrente nominal (usar em todo datasheet e página)
| Corrente nominal | Bitola do cabo |
|---|---|
| 16A | 2,5 a 4 mm² |
| 32A | 4 a 6 mm² |
| 63A | 10 a 16 mm² |
| 125A | 35 a 50 mm² |
| 200A | 70 a 95 mm² |
| 250A | 95 mm² |
| 300A | 120 mm² |

## Tabela de variant_id (Loja STRAHL)
| Produto | variant_id |
|---|---|
| 3076/CK | 2409 |
| 4079/CK | 2419 |
| 5276/CK | 2471 |

## Workflow de equipe
- Branch padrão: `datasheet/CODIGOck` — nunca commitar direto no main
- PR aberto no GitHub → Ismael revisa e aprova → merge
- Repositório: github.com/strahl-web/strahl-site
- Guia para novos membros: Google Drive strahlmkt@gmail.com → STRAHL-Site/Datasheets/Referencias/
