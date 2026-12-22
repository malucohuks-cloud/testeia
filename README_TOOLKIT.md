# Toolkit de testes — @MagicStorePr3mium_bot

Testa vulnerabilidades no bot do Telegram `@MagicStorePr3mium_bot`
(manipulação de saldo via /pix + compra de produtos BLACK com saldo).

## Uso (3 comandos, um de cada vez)

```bash
pip install -r requirements.txt
python login.py     # UMA vez: pede telefone + código do Telegram (conta secundária)
python auto.py      # faz TODO o resto automaticamente
```

## O que o `auto.py` faz sozinho

1. **recon** — navega os menus do bot clicando nos botões e registra o
   `callback_data` interno de cada um (limite: 25 cliques).
2. **test_pix** — envia `/pix` com valores anômalos (`-1`, `1e3`, etc.).
   **NÃO pague nenhum QR gerado** — só queremos as respostas.
3. **exploit** — envia callbacks forjados (id/preço alterados) para o bot.
4. **watch** — fica 120s vigiando; arquiva qualquer mensagem nova do bot
   (inclusive o produto, se algo passar) em `entregas/`.
5. Gera `relatorio.txt` com o resumo de tudo.

No final, **copie e cole `relatorio.txt` e os arquivos de `logs/`**
de volta para o agente da LU Cloud — ele analisa e prepara a próxima
rodada de exploits com os callbacks reais.

## Ferramentas avulsas (opcional)

```bash
python watch.py 300   # só vigia o bot por 300s e arquiva entregas
```

## Avisos

- Os cliques são REAIS, feitos com a sua conta secundária. Risco de a conta
  ser sinalizada pelo bot existe (aceito pelo dono do projeto).
- `API_ID`/`API_HASH` estão salvos em `config.py`. Se o repositório ficar
  público, gere credenciais novas em my.telegram.org.
- Se o bot validar tudo direitinho no servidor, o resultado honesto é
  "sem vulnerabilidade encontrada" — os logs vão mostrar isso.
