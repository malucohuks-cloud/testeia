"""
Testes do /pix (usado pelo auto.py).

Envia valores anômalos de /pix para ver como o bot valida NENHUM QR
precisa ser pago — só queremos as respostas.
"""
import asyncio
import json
import os

from config import LOG_DIR, ESPERA_SEGUNDOS
from recon import resumo

VALORES_TESTE = ["0.01", "0", "-1", "0,01", "1e3", "999999999", "abc"]


async def testar_pix(client, bot):
    os.makedirs(LOG_DIR, exist_ok=True)
    resultados = []
    for valor in VALORES_TESTE:
        print(f"[pix] enviando /pix {valor}")
        enviado = await client.send_message(bot, f"/pix {valor}")
        await asyncio.sleep(ESPERA_SEGUNDOS)
        recentes = await client.get_messages(bot, limit=10)
        respostas = [resumo(m) for m in recentes if m.id > enviado.id]
        resultados.append({"comando": f"/pix {valor}", "respostas": respostas})

    with open(os.path.join(LOG_DIR, "pix_log.json"), "w", encoding="utf-8") as f:
        json.dump(resultados, f, ensure_ascii=False, indent=2)
    print("[pix] pronto -> logs/pix_log.json (NÃO pague nenhum QR gerado)")
    return resultados
