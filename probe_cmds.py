"""
Envia comandos "escondidos" e registra o que o bot responder.

Muitos bots de loja têm comandos de admin/promoção que qualquer conta
consegue usar (/painel, /addsaldo, /cupom...). Uma linha, sem cliques.

Uso:  python probe_cmds.py
"""
import asyncio
import json
import os

from config import LOG_DIR, ESPERA_SEGUNDOS
from core import abrir
from recon import resumo

COMANDOS = [
    "/id", "/saldo", "/perfil", "/conta", "/meusdados",
    "/painel", "/adm", "/admin", "/gerenciar", "/config",
    "/addsaldo", "/adicionar", "/creditar", "/bonus", "/add",
    "/cupom", "/promo", "/promocao", "/desconto",
    "/estoque", "/comprar", "/produtos", "/catalogo", "/shop",
    "/ajuda", "/suporte", "/afiliados", "/indicacao",
    "/reset", "/status", "/ping", "/version",
]


async def main():
    os.makedirs(LOG_DIR, exist_ok=True)
    client, bot = await abrir()
    saida = []
    try:
        for cmd in COMANDOS:
            enviado = await client.send_message(bot, cmd)
            await asyncio.sleep(ESPERA_SEGUNDOS)
            recentes = await client.get_messages(bot, limit=8)
            respostas = [resumo(m) for m in recentes if m.id > enviado.id]
            saida.append({"comando": cmd, "respostas": respostas})
            print(f"{cmd} -> {len(respostas)} resposta(s)")
    finally:
        await client.disconnect()

    caminho = os.path.join(LOG_DIR, "probe_cmds.json")
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(saida, f, ensure_ascii=False, indent=2)
    print(f"Pronto -> {caminho}. Cole o conteúdo aqui.")


if __name__ == "__main__":
    asyncio.run(main())
