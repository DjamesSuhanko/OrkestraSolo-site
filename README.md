# Orkestra Solo

Site público Clave Sol: https://orkestra.clavesol.com.br/

Escreva a apresentação em `content/apresentacao.md`. Edite também `site.json`, `content/index.md`, `content/privacy.md` e `content/contact.md`. Ao fornecer a política definitiva, marque `privacy_ready` como `true` em `site.json`.

Instalar dependência: `python3 -m pip install -r requirements.txt`

Gerar: `python3 build.py`

Visualizar: `python3 -m http.server 8000 --directory dist`

Publicação: Actions → Publicar aplicativo → Run workflow. O primeiro commit usa `[skip ci]`; pushes posteriores em main publicam automaticamente.

DNS: CNAME do subdomínio apontando para `djamessuhanko.github.io` (somente DNS). Em Settings → Pages, habilite Enforce HTTPS quando o certificado estiver pronto.

Publique apenas conteúdo público. Nunca inclua chaves de assinatura, credenciais ou dados de usuários.

## Fundos do VideoMusic

O Orkestra Solo consulta `https://orkestra.clavesol.com.br/backgrounds/catalog.json` quando o usuário abre a galeria do Estúdio. O catálogo fica somente neste site. Os campos `thumbnail` e `url` são relativos a essa URL; ao tocar em um card, o app baixa e instala o fundo escolhido. O app confere tamanho, SHA-256, dimensões e decodificação antes de instalá-lo.

Coloque a imagem em `backgrounds/` e atualize o catálogo:

```bash
cd ~/Documents/ClaveSol/SITE/clavesol-apps/orkestrasoloapp
python3 atualizar_catalogo.py backgrounds/minha_imagem.webp
```

Também aceita apenas o nome (`minha_imagem.webp`), caminho absoluto dentro de `backgrounds/` ou várias imagens de uma vez:

```bash
python3 atualizar_catalogo.py backgrounds/orkestra_solo_steampunk.webp backgrounds/orkestra_solo_van_gogh.webp
```

Para escolher os textos do card:

```bash
python3 atualizar_catalogo.py backgrounds/orkestra_solo_van_gogh.webp \
  --titulo "Van Gogh" \
  --descricao "Fundo inspirado em Van Gogh para compor seu VideoMusic."
```

O script calcula `width`, `height`, `sizeBytes` e `sha256`, gera o ID pelo caminho/nome e inclui a imagem em `backgrounds/catalog.json`. Uma imagem já cadastrada conserva ID, título, descrição e miniatura, a menos que você passe novos textos. `--id` permite escolher o ID de uma imagem nova. Não altera os WebP, não remove outros itens, não faz commit/push nem publica. Usa a própria imagem como miniatura, seguindo o padrão atual; uma miniatura personalizada já cadastrada é preservada. A gravação do JSON é atômica e só acontece depois de processar todas as imagens solicitadas.

Requisitos do app: WebP, proporção exata **3:1** (recomendado **1200×400**), até **8 milhões de pixels** e **32 MiB** por imagem. O catálogo tem limite de **1 MiB**. O script recusa arquivos incompatíveis sem substituir o catálogo. Pillow, usado para ler a imagem, está em `requirements.txt`.

Para disponibilizar no app, inclua no commit o catálogo e os respectivos WebP e faça push para `main`. O workflow copia `backgrounds/` para `dist/backgrounds/` e publica no endereço acima. **Não edite `dist/` nem copie as imagens para o projeto Android.** Não é necessário recompilar o app; abra/atualize a galeria após a publicação.
