"""
Recon v2 — navegação por CLIQUES em botões inline (usado pelo auto.py).

Descoberta da rodada 1: esse bot responde aos cliques EDITANDO a
mensagem de origem (o menu em si), não enviando mensagens novas. A
versão anterior só registrava mensagens novas — via "nada" mesmo quando
o menu tinha mudado de verdade. O v2, após cada clique:

  1. re-busca a mensagem de origem e registra o NOVO texto e os NOVOS
     botões (o estado real do menu após o clique);
  2. também busca mensagens novas (alertas, QRs, entregas etc.);
  3. segue clicando nos botões do menu editado, com guarda contra loops
     (mesma mensagem + mesmo callback nunca clica 2x);
  4. repete cliques que falharem (timeout / "encrypted data invalid"
     costumam ser transitórios e resolver na 2ª tentativa).

Limites de segurança: no máximo 30 cliques no total.
"""
import asyncio
import json
import os

from telethon.tl.functions.messages import GetBotCallbackAnswerRequest

from config import LOG_DIR, ESPERA_SEGUNDOS

CLIQUES_MAXIMOS = 30
TENTATIVAS_POR_CLIQUE = 3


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
        return "(sem resposta)"
    return {
        "texto": (msg.text or "")[:800],
        "botoes": extrair_botoes(msg),
    }


async def pegar_msg(client, bot, msg_id):
    """Re-busca UMA mensagem específica (para ver se ela foi editada)."""
    m = await client.get_messages(bot, ids=[msg_id])
    if isinstance(m, list):
        m = m[0] if m else None
    return m


async def clicar(client, bot, msg_id, data):
    """Clica num botão inline, repetindo se der erro transitório."""
    ultimo_erro = None
    for tentativa in range(TENTATIVAS_POR_CLIQUE):
        try:
            await client(GetBotCallbackAnswerRequest(
                peer=bot, msg_id=msg_id, data=data.encode()))
            return None
        except Exception as e:
            ultimo_erro = e
            if tentativa < TENTATIVAS_POR_CLIQUE - 1:
                await asyncio.sleep(3)
    return f"{type(ultimo_erro).__name__}: {str(ultimo_erro)[:300]}"


async def recon(client, bot):
    os.makedirs(LOG_DIR, exist_ok=True)
    log = {"acoes": [], "callbacks_unicos": {}, "menu_inicial": []}
    cliques = 0
    vistos = set()  # (msg_id, callback) já clicados — evita loop de menus

    recentes = await client.get_messages(bot, limit=20)
    ultima_id_nova = recentes[0].id if recentes else 0

    async def capturar_novas():
        nonlocal ultima_id_nova
        ms = await client.get_messages(bot, limit=15)
        novas = [m for m in ms if m.id > ultima_id_nova]
        if novas:
            ultima_id_nova = max(ultima_id_nova, novas[0].id)
        return novas

    async def processar(msg, caminho, profundidade):
        nonlocal cliques
        if msg is None or profundidade > 6:
            return
        for botao in extrair_botoes(msg):
            if cliques >= CLIQUES_MAXIMOS or profundidade > 6:
                return
            data = botao["data"]
            chave = (msg.id, data)
            if chave in vistos:
                continue
            vistos.add(chave)
            cliques += 1

            acao = {
                "acao": caminho + [botao["text"]],
                "callback": data,
                "msg_id_origem": msg.id,
                "erro": None,
                "estado_antes": resumo(msg),
                "mensagens_novas": [],
                "estado_apos": None,
            }
            log["callbacks_unicos"].setdefault(data, {"msg_ids": [], "acoes": []})
            if msg.id not in log["callbacks_unicos"][data]["msg_ids"]:
                log["callbacks_unicos"][data]["msg_ids"].append(msg.id)
            log["callbacks_unicos"][data]["acoes"].append(" > ".join(acao["acao"]))

            print(f"[recon] clique {cliques}/{CLIQUES_MAXIMOS}: {' > '.join(acao['acao'])}")
            erro = await clicar(client, bot, msg.id, data)
            if erro:
                acao["erro"] = erro
            await asyncio.sleep(ESPERA_SEGUNDOS)

            # 1) mensagens novas que o bot mandou em reação
            novas = await capturar_novas()
            acao["mensagens_novas"] = [resumo(m) for m in novas]

            # 2) o estado da mensagem de origem APÓS o clique (menu editado)
            atual = await pegar_msg(client, bot, msg.id)
            acao["estado_apos"] = resumo(atual) if atual else "(mensagem sumiu)"
            log["acoes"].append(acao)

            mudou = acao["estado_apos"] != acao["estado_antes"]
            # 3) o menu editado revelou botões novos -> continua por eles
            if atual is not None and mudou and extrair_botoes(atual):
                await processar(atual, acao["acao"], profundidade + 1)
            # 4) submenus que vieram como mensagens novas
            for m in novas:
                if extrair_botoes(m):
                    await processar(m, acao["acao"], profundidade + 1)

    # /start -> menu inicial
    enviado = await client.send_message(bot, "/start")
    await asyncio.sleep(ESPERA_SEGUNDOS)
    recentes = await client.get_messages(bot, limit=15)
    iniciais = [m for m in recentes if m.id > enviado.id]
    if not iniciais:
        await asyncio.sleep(ESPERA_SEGUNDOS)
        recentes = await client.get_messages(bot, limit=15)
        iniciais = [m for m in recentes if m.id > enviado.id]

    log["menu_inicial"] = [resumo(m) for m in iniciais]
    if iniciais:
        ultima_id_nova = max(ultima_id_nova, max(m.id for m in iniciais))
        await processar(iniciais[-1], ["/start"], 1)

    log["cliques_totais"] = cliques
    with open(os.path.join(LOG_DIR, "recon_log.json"), "w", encoding="utf-8") as f:
        json.dump(log, f, ensure_ascii=False, indent=2)
    print(f"[recon] pronto: {cliques} cliques, "
          f"{len(log['callbacks_unicos'])} callbacks únicos -> logs/recon_log.json")
    return log
