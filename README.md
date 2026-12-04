# STRAHL · Site institucional

Site da STRAHL (www.strahl.com): tomadas e plugues industriais, caixas de medição de energia e água,
quadros de distribuição e blog. HTML, CSS e JavaScript puros, gerados por um script em Python.
Não usa banco de dados nem PHP.

## Pastas

| Pasta / arquivo | O que é | Vai para o GitHub? |
|---|---|---|
| `index-fonte.html` | Todas as páginas do site. É aqui que se edita o conteúdo | Sim |
| `blog-fonte/posts/` | Um arquivo por post do blog | Sim |
| `assets/` | Estilos (`css/`), scripts (`js/`), fotos (`images/`) e fichas para impressão (`datasheets/`) | Sim |
| `tools/` | Build que gera o site e confere links e imagens | Sim |
| `.github/workflows/` | Publicação automática do piloto | Sim |
| `site/` | **Site pronto**, gerado pelo build. É o que vai para a hospedagem | Não |
| `_material-local/` | Catálogos PDF, planilhas, zips e backups de trabalho | Não |

## Do ajuste à publicação

Uma vez só, no computador: `pip3 install pillow` (o build usa para gerar as fotos em WebP, mais leves).

1. **Editar** as fontes.
2. **Testar no computador**
   ```bash
   python3 tools/build_urls.py local
   ```
   ```bash
   python3 -m http.server 3000 --directory site
   ```
   Abrir http://localhost:3000
3. **Piloto para aprovação:** commit e *Push origin* no GitHub Desktop. O GitHub gera e publica sozinho em
   https://ismalsoares.github.io/strahl-site-1/ (aba *Actions* mostra o andamento).
4. **Publicar a versão aprovada na Hostinger**
   ```bash
   python3 tools/build_urls.py producao
   ```
   Enviar o **conteúdo** da pasta `site/` para o `public_html` do www.strahl.com (Gerenciador de Arquivos ou FTP),
   incluindo o arquivo oculto `.htaccess`. Depois, rodar o modo `local` de novo para continuar testando.

O build confere todos os links e imagens. Se algo estiver quebrado, ele para com **ERRO** e mostra o que corrigir;
nesse caso o piloto não é atualizado.

## Hospedagem (Hostinger)

- Hospedagem de sites comum. O `.htaccess` gerado no modo `producao` cuida de: endereços sem `.html`,
  redirecionamentos 301, página 404, compressão e cache.
- No painel da Hostinger, ativar **Forçar HTTPS**.
- Blog antigo (blog.strahl.com): configurar os 301 da lista `tools/blog-redirecionamentos-301.txt`.

Detalhes técnicos e padrões de conteúdo: `CLAUDE.md`.
