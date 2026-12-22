"""
Passo 2 do fluxo: mapeia automaticamente o menu do bot.

Uso:  python recon.py

O que ele faz:
  1. Envia /start e lê as ultimas mensagens do bot
  2. Percorre os botões (nivel 1 e nivel 2), clicando neles
  3. Registra TUDO em recon_log.json:
       - caminho percorrido (ex.: /start -> BLACK -> Comprar produto 5)
       - o callback_data escondido atras de cada botao
       - o id da mensagem (necessario para o exploit.py)
       - as respostas do bot (inclusive mensagens editadas)

AVISO: ele VAI clicar em botoes, incluindo "Comprar". Com saldo zero,
comprar normalmente só responde "saldo insuficiente" — e isso é util:
a resposta pode revelar o formato do callback de compra.
Ele também pode abrir QR Codes de Pix — NAO PAGUE NENHUM deles.

Seguranca:
  - no maximo 2 niveis de click (LIMITE_PROFUNDIDADE abaixo)
  - nunca clica duas vezes no mesmo botao da mesma mensagem
"""
import asyncio
import hashlib
import json

from telethon.sync import TelegramClient

from config import API_ID, API_HASH, SESSION_NAME, BOT_USERNAME, checar_config

LIMITE_PROFUNDIDADE = 2
ARQUIVO_LOG = "recon_log.json"
PAUSA_SEGUNDOS = 3

log = []
clicados = set()


def registrar(tipo, **info):
    registro = {"tipo": tipo, **info}
    log.append(registro)
    resumo = " | ".join(str(v) for v in info.values())
    print(f"[{tipo}] {resumo}")
    with open(ARQUIVO_LOG, "w", encoding="utf-8") as f:
        json.dump(log, f, ensure_ascii=False, indent=2)


def resumo_texto(msg):
    return (msg.message or "(sem texto)")[:300].replace("\n", " / ")


def hash_mensagem(msg):
    alvo = (msg.message or "") + repr(sorted(str(b) for linha in (msg.buttons or []) for b in linha))
    return hashlib.md5(alvo.encode("utf-8", errors="replace")).hexdigest()


def listar_botoes(msg):
    if not msg or not getattr(msg, "buttons", None):
        return []
    return [botao for linha in msg.buttons for botao in linha]


async def main():
    checar_config()
    vistos = {}  # msg.id -> hash atual do conteudo

    async with TelegramClient(SESSION_NAME, API_ID, API_HASH) as client:
        async def ultimas_mensagens():
            return await client.get_messages(BOT_USERNAME, limit=10)

        print(f"Iniciando recon de {BOT_USERNAME}... (Ctrl+C para parar)")

        registrar("acao", detalhe="enviado /start")
        await client.send_message(BOT_USERNAME, "/start")
        await asyncio.sleep(PAUSA_SEGUNDOS + 1)

        fila = []  # (msg_id, profundidade, caminho)
        for m in await ultimas_mensagens():
            if m.id not in vistos:
                vistos[m.id] = hash_mensagem(m)
                registrar("mensagem", id=m.id, texto=resumo_texto(m))
                if listar_botoes(m):
                    fila.append((m.id, 0, ["/start"]))

        while fila:
            msg_id, prof, caminho = fila.pop(0)
            msg = await client.get_messages(BOT_USERNAME, ids=msg_id)
            for botao in listar_botoes(msg):
                data = None
                if botao.data:
                    data = botao.data.decode("utf-8", errors="replace")
                nome = botao.text or botao.url or "(sem rotulo)"
                registrar(
                    "botao",
                    caminho=" -> ".join(caminho + [nome]),
                    callback=data,
                    url=botao.url,
                    msg_id=msg_id,
                )

                if data is None or (msg_id, data) in clicados or prof >= LIMITE_PROFUNDIDADE:
                    continue

                clicados.add((msg_id, data))
                try:
                    await botao.click()
                except Exception as erro:
                    registrar("erro_clique", botao=nome, erro=str(erro)[:200])
                    continue

                await asyncio.sleep(PAUSA_SEGUNDOS)

                # respostas novas (mensagens criadas depois do clique)
                for m in await ultimas_mensagens():
                    if m.id not in vistos:
                        vistos[m.id] = hash_mensagem(m)
                        registrar("resposta", id=m.id, texto=resumo_texto(m))
                        if listar_botoes(m):
                            fila.append((m.id, prof + 1, caminho + [nome]))

                # edicao da mensagem clicada (conteudo trocado no lugar)
                depois = await client.get_messages(BOT_USERNAME, ids=msg_id)
                if depois and hash_mensagem(depois) != vistos[msg_id]:
                    vistos[msg_id] = hash_mensagem(depois)
                    registrar("mensagem_editada", id=msg_id, texto=resumo_texto(depois))

        print(f"\nRecon concluido. Log completo salvo em {ARQUIVO_LOG}.")
        print("Revise principalmente:")
        print('  - entradas "[botao]" com "callback": procure por callbacks de')
        print("    compra (buy/comprar/produto/BLACK) e de confirmacao de pagamento')
        print("  - o campo "msg_id" junto do callback: voce usa isso no exploit.py')


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nInterrompido. O que ja foi coletado esta no recon_log.json.")
