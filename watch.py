"""
Passo 5 do fluxo: vigia e arquiva tudo que o bot mandar para voce.

Uso:  python watch.py

Enquanto ele roda, voce usa seu Telegram normalmente (na conta
secundaria) e conversa com o bot. O script captura:

  - toda mensagem que o bot enviar (nova ou editada)
  - texto completo arquivado em entregas/<data-hora>_<id>.txt
  - log resumido em watch_log.jsonl

Objetivo: se algum dia uma compra for liberada (por saldo real ou por
qualquer teste dos outros scripts), o "produto" — que hoje e entregue
como texto normal no Telegram — fica salvo no disco automaticamente,
sem risco de voce perder o conteudo.

So captura mensagens do BOT ALVO, nao da sua conversa privada.

IMPORTANTE: rode este script sozinho. Duas ferramentas nao podem usar
a mesma sessao ao mesmo tempo.
"""
import asyncio
import json
import os
import time

from telethon import TelegramClient, events

from config import API_ID, API_HASH, SESSION_NAME, BOT_USERNAME, checar_config

PASTA_ENTREGAS = "entregas"
ARQUIVO_LOG = "watch_log.jsonl"


def registrar_log(registro):
    with open(ARQUIVO_LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(registro, ensure_ascii=False) + "\n")


async def main():
    checar_config()
    os.makedirs(PASTA_ENTREGAS, exist_ok=True)

    client = TelegramClient(SESSION_NAME, API_ID, API_HASH, receive_updates=True)
    await client.start()
    bot = await client.get_entity(BOT_USERNAME)
    print(f"Vigiando mensagens de {bot.first_name} ({bot.username})...")
    print("Use seu Telegram normalmente. Ctrl+C aqui para parar.\n")

    async def capturar(mensagem, tipo):
        texto = mensagem.message or ""
        tem_midia = mensagem.media is not None
        arquivo_txt = None
        if texto:
            nome = time.strftime("%Y%m%d_%H%M%S") + f"_{mensagem.id}.txt"
            caminho = os.path.join(PASTA_ENTREGAS, nome)
            with open(caminho, "w", encoding="utf-8") as f:
                f.write(texto)
            arquivo_txt = caminho
        registro = {
            "tipo": tipo,
            "id": mensagem.id,
            "quando": mensagem.date.isoformat() if mensagem.date else None,
            "trecho": texto[:200],
            "tem_midia": tem_midia,
            "salvo_em": arquivo_txt,
        }
        registrar_log(registro)
        print(f"[{tipo}] (id {mensagem.id}) texto salvo: {arquivo_txt}")
        print(f"     trecho: {texto[:120]!r}\n")

    @client.on(events.NewMessage(incoming=True, from_users=bot.id))
    async def nova(event):
        await capturar(event.message, "mensagem_nova")

    @client.on(events.MessageEdited(incoming=True, from_users=bot.id))
    async def editada(event):
        await capturar(event.message, "mensagem_editada")

    await client.run_until_disconnected()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nVigia encerrado. Veja watch_log.jsonl e a pasta entregas/.")
