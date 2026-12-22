"""
Recon v3 — navegação por cliques com "replay" (usado pelo auto.py).

Descoberta da rodada 2: o bot EDITA a mensagem do menu a cada clique. O
teclado inline daquela mensagem é SUBSTITUÍDO pelo teclado do menu novo
— os botões "irmãos" deixam de existir. Clicar neles então falha com
"DataInvalidError: Encrypted data invalid". Foi por isso que, na rodada
2, só funcionou o 1º clique de cada ramo.

Correção v3: cada ramo é explorado a partir de uma mensagem NOVA
(/start novo, novo msg_id) e o caminho inteiro é reclicado do zero.
Assim todo clique é sempre feito sobre um teclado válido.

Extra: a espera fixa de 20s virou espera "inteligente" — consulta a
mensagem a cada 2s e segue assim que o bot responder (ou desiste ao
chegar no limite de ESPERA_SEGUNDOS).

Limites: 80 cliques no total, profundidade 3, estado repetido não desce
(evita loop de « volta).
"""
import asyncio
import json
import os
import time

from telethon.tl.functions.messages import GetBotCallbackAnswerRequest

from config import LOG_DIR, ESPERA_SEGUNDOS

CLIQUES_MAXIMOS = 80
PROFUNDIDADE_MAXIMA = 3
INTERVALO_POLL = 2.0


def extrair_botoes(msg):
    """Retorna [{'text': str, 'data': str}] — só botões inline (com callback)."""
    resultado = []
    if msg is None or not getattr(msg, "buttons", None):
        return resultado
    for linha in msg.buttons:
        for b in linha:
            data = getattr(b, "data", None)
            if data is None:
                continue
            resultado.append({
                "text": getattr(b, "text", ""),
                "data": data.decode("utf-8", "replace") if isinstance(data, bytes) else str(data),
            })
    return resultado


def resumo(msg):
    """Retrato de uma mensagem do bot para os logs."""
    if msg is None:
        return None
    return {
        "texto": (msg.text or "")[:800],
        "botoes": extrair_botoes(msg),
    }


def chave(msg):
    """Assinatura do estado (texto completo + callbacks) p/ detectar mudança."""
    if msg is None:
        return None
    return ((msg.text or ""), tuple(b["data"] for b in extrair_botoes(msg)))


async def pegar_msg(client, bot, msg_id):
    """Re-busca UMA mensagem específica (para ver se ela foi editada)."""
    m = await client.get_messages(bot, ids=[msg_id])
    if isinstance(m, list):
        m = m[0] if m else None
    return m


async def clicar(client, bot, msg_id, data):
    """Clica num botão inline. Retorna texto de erro ou None."""
    try:
        await client(GetBotCallbackAnswerRequest(
            peer=bot, msg_id=msg_id, data=data.encode()))
        return None
    except Exception as e:
        return f"{type(e).__name__}: {str(e)[:300]}"


async def aguardar_mudanca(client, bot, msg_id, antes, timeout):
    """Espera a mensagem mudar (poll a cada 2s). Retorna a mensagem atual."""
    fim = time.time() + timeout
    while time.time() < fim:
        await asyncio.sleep(INTERVALO_POLL)
        atual = await pegar_msg(client, bot, msg_id)
        if atual is not None and chave(atual) != antes:
            return atual
    return await pegar_msg(client, bot, msg_id)


async def mandar_start(client, bot):
    """Envia /start e devolve a mensagem fresca do menu (a que tem botões)."""
    enviado = await client.send_message(bot, "/start")
    fim = time.time() + ESPERA_SEGUNDOS
    while time.time() < fim:
        await asyncio.sleep(INTERVALO_POLL)
        ms = await client.get_messages(bot, limit=10)
        com_botoes = [m for m in ms if m.id > enviado.id and extrair_botoes(m)]
        if com_botoes:
            return com_botoes[-1]
    return None


async def recon(client, bot):
    os.makedirs(LOG_DIR, exist_ok=True)
    log = {
        "estados": [],
        "callbacks_unicos": {},
        "menu_inicial": [],
        "cliques_totais": 0,
        "erros": [],
    }

    fila = [()]      # caminhos (tuplas de callback) ainda a explorar
    vistos = set()   # caminhos já explorados
    assinaturas = {} # assinatura do estado -> 1º caminho que o produziu
    cliques = 0

    while fila and cliques < CLIQUES_MAXIMOS:
        caminho = fila.pop(0)
        if caminho in vistos:
            continue
        vistos.add(caminho)

        msg = await mandar_start(client, bot)
        if msg is None:
            log["erros"].append(f"/start sem resposta (caminho {list(caminho)})")
            break
        if not caminho:
            log["menu_inicial"] = [resumo(msg)]

        atual = msg
        antes = chave(atual)
        erro_ultimo = None
        for data in caminho:
            if cliques >= CLIQUES_MAXIMOS:
                break
            cliques += 1
            erro_ultimo = await clicar(client, bot, atual.id, data)
            novo = await aguardar_mudanca(client, bot, atual.id, antes, ESPERA_SEGUNDOS)
            if novo is None:
                erro_ultimo = erro_ultimo or "mensagem sumiu após o clique"
                atual = None
                break
            atual = novo
            antes = chave(atual)

        rotulo = " > ".join(caminho) if caminho else "/start (menu inicial)"
        print(f"[recon] {rotulo}")

        log["estados"].append({
            "caminho": list(caminho),
            "estado": resumo(atual),
            "erro": erro_ultimo,
        })
        for data in caminho:
            entrada = log["callbacks_unicos"].setdefault(data, {"acoes": []})
            if rotulo not in entrada["acoes"]:
                entrada["acoes"].append(rotulo)

        if atual is None:
            continue
        sig = chave(atual)
        if sig in assinaturas:
            continue  # estado repetido (ex.: « volta) — não desce
        assinaturas[sig] = caminho

        if len(caminho) < PROFUNDIDADE_MAXIMA:
            for b in extrair_botoes(atual):
                d = b["data"]
                if d in caminho:
                    continue
                novo_caminho = caminho + (d,)
                if novo_caminho not in vistos and novo_caminho not in fila:
                    fila.append(novo_caminho)

    log["cliques_totais"] = cliques
    with open(os.path.join(LOG_DIR, "recon_log.json"), "w", encoding="utf-8") as f:
        json.dump(log, f, ensure_ascii=False, indent=2)
    print(f"[recon] pronto: {len(log['estados'])} estados, "
          f"{len(log['callbacks_unicos'])} callbacks únicos, "
          f"{cliques} cliques -> logs/recon_log.json")
    return log
