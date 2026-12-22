"""
Vigilância (usado pelo auto.py; também roda sozinho).

Observa o bot por um tempo e arquiva TODA mensagem nova que ele mandar
em entregas/ — inclusive o produto, se alguma manipulação passar.
"""
import asyncio
import json
import os
import time
from datetime import datetime

from config import ESPERA_SEGUNDOS, ENTREGAS_DIR


async def vigiar(client, bot, duracao=120):
    os.makedirs(ENTREGAS_DIR, exist_ok=True)
    recentes = await client.get_messages(bot, limit=1)
    ultimo_id = recentes[0].id if recentes else 0
    entregas = []
    print(f"[watch] vigiando o bot por {duracao}s... (Ctrl+C para parar)")

    fim = time.monotonic() + duracao
    while time.monotonic() < fim:
        await asyncio.sleep(ESPERA_SEGUNDOS)
        recentes = await client.get_messages(bot, limit=15)
        for m in recentes:
            if m.id <= ultimo_id:
                continue
            ultimo_id = m.id
            nome = f"entrega_{m.id}_{datetime.now():%Y%m%d_%H%M%S}.txt"
            caminho = os.path.join(ENTREGAS_DIR, nome)
            with open(caminho, "w", encoding="utf-8") as f:
                f.write(m.text or "")
            reg = {"id": m.id, "arquivo": caminho, "media": None}
            try:
                if m.media:
                    reg["media"] = await client.download_media(m, file=ENTREGAS_DIR)
            except Exception as e:
                reg["erro_media"] = f"{type(e).__name__}: {str(e)[:200]}"
            entregas.append(reg)
            print(f"[watch] NOVA mensagem do bot: {caminho}")

    with open(os.path.join(ENTREGAS_DIR, "watch_log.json"), "w", encoding="utf-8") as f:
        json.dump(entregas, f, ensure_ascii=False, indent=2)
    print(f"[watch] fim: {len(entregas)} mensagens capturadas em {ENTREGAS_DIR}/")
    return entregas


if __name__ == "__main__":
    import json
    import sys
    from core import abrir

    async def _main():
        dur = int(sys.argv[1]) if len(sys.argv) > 1 else 300
        client, bot = await abrir()
        try:
            await vigiar(client, bot, duracao=dur)
        finally:
            await client.disconnect()

    asyncio.run(_main())
