"""
Passo 3 do fluxo: procurou falhas de validacao no comando /pix.

Uso:  python test_pix.py

Envia /pix com valores estranhos e registra a resposta do bot para cada um.
A ideia: se o bot cega confiar em algo do lado do usuario, um valor
malicioso pode causar comportamento estranho do lado do servidor.

O que testamos (ediute VALORES_TESTE abaixo se quiser):
  - decimal / virgula            -> aceita valor de centavo?
  - negativo                     -> credita negativo / rejeita bem?
  - notacao cientifica (1e3)     -> parse fraco?
  - texto / vazio                -> erro exposto (stacktrace, SQL, etc.)?
  - valor gigante                -> overflow / mensagem de erro interna?

OS PIX GERADOS NAO DEVEM SER PAGOS. So estamos lendo as respostas.

Resultado salvo em pix_log.json.
"""
import asyncio
import json

from telethon.sync import TelegramClient

from config import API_ID, API_HASH, SESSION_NAME, BOT_USERNAME, checar_config

VALORES_TESTE = [
    "1",
    "-5",
    "0",
    "0.01",
    "0,01",
    "1e3",
    "abc",
    "",
    "99999999",
]

ARQUIVO_LOG = "pix_log.json"
PAUSA_SEGUNDOS = 4


def resumo_texto(msg):
    return (msg.message or "(sem texto)")[:300].replace("\n", " / ")


async def main():
    checar_config()
    resultados = []
    async with TelegramClient(SESSION_NAME, API_ID, API_HASH) as client:
        print("Testando /pix com valores estranhos... (Ctrl+C para parar)\n")
        for valor in VALORES_TESTE:
            comando = f"/pix {valor}".strip()
            await client.send_message(BOT_USERNAME, comando)
            await asyncio.sleep(PAUSA_SEGUNDOS)
            respostas = await client.get_messages(BOT_USERNAME, limit=3)
            textos = [resumo_texto(m) for m in respostas if m.message]
            registro = {"enviado": comando, "respostas": textos}
            resultados.append(registro)
            print(f'-> enviado "{comando}"')
            for t in textos:
                print(f"   resposta: {t[:120]}")
            print()

    with open(ARQUIVO_LOG, "w", encoding="utf-8") as f:
        json.dump(resultados, f, ensure_ascii=False, indent=2)

    print(f"Concluido. Log salvo em {ARQUIVO_LOG}.")
    print("O que procurar no log:")
    print("  - respostas diferentes do esperado (erro interno, stacktrace, SQL)")
    print("  - algum valor estranho sendo aceito")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nInterrompido.")
