# Protótipos das newsletters

Site estático publicado pelo GitHub Pages. Conteúdo fictício.

## Estrutura
- `index.html`: página inicial com as duas newsletters
- `euqueroinvestir/` e `capitalpolitico/`, cada uma com:
  - `index.html`: Home editorial
  - `edicao.html`: página da edição
  - `arquivo.html`: arquivo de edições
  - `assinar.html`: landing de captação
  - `confirmacao.html`: confirmação de inscrição
- `assets/fonts/`: Aeonik (400, 500, 700)

Os links entre páginas são relativos, então o site funciona em qualquer endereço.

## Edições reais
- `euqueroinvestir/edicao-01.html` a `edicao-08.html`: edições beta de Mercados, convertidas dos .docx da equipe. Imagens em `euqueroinvestir/img/`.
- O Arquivo e o card "Última edição" da Home apontam para essas páginas. `edicao.html` continua como modelo de layout.
- `_ferramentas/`: scripts de conversão (pandoc → `build_editions.py` → `update_lists.py`) e a configuração com título, linha fina e data de cada edição.
