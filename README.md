# Agente de Instagram — Ludicora Press

Agente autónomo que gere a conta de Instagram da editora: planeia o calendário,
cria imagens e legendas, publica, e responde a comentários e mensagens.
Corre como **tarefa agendada no Claude** (sessão cloud) sobre este repositório.

```
CLAUDE.md               instruções do agente (a rotina e as regras)
config.json             IDs da conta, limites, cores
marca/voz.md            ✏️ tom de voz e mix de conteúdos
marca/catalogo.md       ✏️ livros, citações aprovadas, links, eventos
marca/regras.md         ✏️ o que responder, esconder ou escalar
calendario/             plano de publicações (o agente atualiza)
media/                  imagens publicadas (servidas ao Instagram por URL público)
registo/                histórico de publicações e respostas
relatorios/             relatório de cada execução, com secção "⚠️ Para o editor"
scripts/ig.py           cliente da API Graph da Meta
scripts/cartao.py       gerador de imagens 1080×1350
```

## Configuração (uma vez)

### 1. App na Meta
1. Em <https://developers.facebook.com/apps> cria uma app (tipo **Business**).
2. Acrescenta os produtos **Instagram** (API com login do Facebook) e **Messenger**
   (para as mensagens do Instagram).
3. No **Graph API Explorer**, escolhe a app e gera um token de utilizador com:
   `instagram_basic`, `instagram_content_publish`, `instagram_manage_comments`,
   `instagram_manage_messages`, `instagram_manage_insights`, `pages_show_list`,
   `pages_read_engagement`, `pages_manage_metadata`, `business_management`.
4. Troca-o por um token de longa duração (Access Token Debugger → "Extend").
5. No Explorer, com esse token: `GET /me/accounts` → copia o `id` e o `access_token`
   da Página da Ludicora Press. **Este token de Página é o que o agente usa** (não expira).
6. `GET /{id-da-pagina}?fields=instagram_business_account` → copia o id da conta de Instagram.

> Nota: com a app em modo de desenvolvimento, publicar e gerir comentários na tua
> própria conta funciona. Para responder a DMs de qualquer pessoa, a Meta pode exigir
> "Advanced Access" ao `instagram_manage_messages` (App Review + verificação da empresa).

### 2. Este repositório
- Preenche `config.json` (`ig_user_id`, `page_id`, `media_base_url` com o teu utilizador GitHub).
- O repositório tem de ser **público**: a Meta vai buscar as imagens a
  `raw.githubusercontent.com`. Por isso, não ponhas aqui dados pessoais nem segredos.
- Preenche `marca/voz.md`, `marca/catalogo.md` e revê `marca/regras.md`.

### 3. Ambiente cloud do Claude
- Permitir o host `graph.facebook.com` na rede do ambiente.
- Guardar o token de Página como segredo de rede para `graph.facebook.com`
  (cabeçalho `Authorization: Bearer`). O token nunca fica no código.

### 4. Tarefa agendada
Duas execuções por dia (manhã e fim de tarde), cada uma numa sessão nova sobre este
repositório, com o prompt: *"Executa a rotina do CLAUDE.md."*

## Testar sem publicar
```
python3 scripts/ig.py --dry-run publicar-imagem exemplos/teste-citacao.jpg "Legenda"
python3 scripts/cartao.py citacao /tmp/x.jpg "Uma citação" --autor "Autor" --livro "Livro"
```

## Parar o agente
Desativa a tarefa agendada no Claude, ou escreve `PAUSA` na primeira linha de
`calendario/calendario.md` (o agente não publica nem responde enquanto lá estiver).
