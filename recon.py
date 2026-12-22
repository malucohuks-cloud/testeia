"""
Reconhecimento (usado pelo auto.py).

Navega pelos menus do bot CLICANDO de verdade nos botões com a sua
conta e registra o `callback_data` — o código interno que anda por trás
de cada botão — junto com o que o bot responde.

Limites de segurança: profundidade 2 de menus e no máximo 25 cliques.
"""
import asyncio
import json
import os

from telethon.tl.functions.messages import GetBotCallbackAnswerRequest

from config import LOG_DIR, ESPERA_SEGUNDOS

PROFUNDIDADE_MAXIMA = 2
CLIQUES_MAXIMOS = 25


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


def extrair_teclado(msg):
    """Textos dos botões de TECLADO (reply keyboard).
    Nesses, "clicar" equivale a ENVIAR o texto como mensagem.
    Ex.: botão 'BLACK' -> o cliente manda a palavra 'BLACK' pro bot.
    """
    resultado = []
    if msg is None or not getattr(msg, "buttons", None):
        return resultado
    for linha in msg.buttons:
        for b in linha:
            if getattr(b, "data", None) is None and getattr(b, "text", None):
                resultado.append(b.text)
    return resultado


def resumo(msg):
    """Retrato de uma mensagem do bot para os logs."""
    if msg is None:
        return "(sem resposta)"
    return {
        "texto": (msg.text or "")[:800],
        "botoes": extrair_botoes(msg),
        "teclado": extrair_teclado(msg),
    }


async def recon(client, bot):
    os.makedirs(LOG_DIR, exist_ok=True)
    log = {"acoes": [], "callbacks_unicos": {}}
    vistos = set()
    cliques = 0

    async def explorar(msg, caminho, profundidade):
        nonlocal cliques
        if msg.id in vistos or cliques >= CLIQUES_MAXIMOS:
            return
        vistos.add(msg.id)
        for botao in extrair_botoes(msg):
            if cliques >= CLIQUES_MAXIMOS:
                break
            data = botao["data"]
            acao = {
                "acao": caminho + [botao["text"]],
                "callback": data,
                "msg_id_origem": msg.id,
                "respostas": [],
                "erro": None,
            }
            log["callbacks_unicos"].setdefault(data, {
                "msg_ids": [],
                "acoes": [],
            })
            if msg.id not in log["callbacks_unicos"][data]["msg_ids"]:
                log["callbacks_unicos"][data]["msg_ids"].append(msg.id)
            log["callbacks_unicos"][data]["acoes"].append(" > ".join(acao["acao"]))

            cliques += 1
            print(f"[recon] clique {cliques}/{CLIQUES_MAXIMOS}: {' > '.join(acao['acao'])}")
            try:
                await client(GetBotCallbackAnswerRequest(
                    peer=bot, msg_id=msg.id, data=data.encode()))
            except Exception as e:
                acao["erro"] = f"{type(e).__name__}: {str(e)[:300]}"
            await asyncio.sleep(ESPERA_SEGUNDOS)

            recentes = await client.get_messages(bot, limit=10)
            for m in recentes:
                if m.id <= msg.id:
                    continue
                acao["respostas"].append(resumo(m))
                if profundidade < PROFUNDIDADE_MAXIMA:
                    await explorar(m, acao["acao"], profundidade + 1)
            log["acoes"].append(acao)

    # /start
    enviado = await client.send_message(bot, "/start")
    await asyncio.sleep(ESPERA_SEGUNDOS)
    recentes = await client.get_messages(bot, limit=10)
    iniciais = [m for m in recentes if m.id > enviado.id]
    if not iniciais:
        await asyncio.sleep(ESPERA_SEGUNDOS)
        recentes = await client.get_messages(bot, limit=10)
        iniciais = [m for m in recentes if m.id > enviado.id]

    log["menu_inicial"] = [resumo(m) for m in iniciais]

    # Botões de teclado: o clique real = ENVIAR o texto. Muitos bots de
    # loja usam esse formato (ex.: botão 'BLACK'). Enviamos cada texto
    # como sonda e registramos o que o bot responde, até a profundidade 2.
    sondas_fixas = [
        "BLACK", "Black", "black", "produtos", "Produtos",
        "saldo", "Saldo", "/saldo", "Comprar", "comprar",
        "/pix", "/help", "/restart",
    ]
    vistos_texto = set()

    async def sondar(texto, origem):
        nonlocal cliques
        if texto in vistos_texto or cliques >= CLIQUES_MAXIMOS:
            return []
        vistos_texto.add(texto)
        cliques += 1
        print(f"[recon] sonda {cliques}/{CLIQUES_MAXIMOS}: enviar {texto!r} ({origem})")
        env = await client.send_message(bot, texto)
        await asyncio.sleep(ESPERA_SEGUNDOS)
        recentes = await client.get_messages(bot, limit=10)
        novas = [m for m in recentes if m.id > env.id]
        registro = {
            "acao": [texto],
            "tipo": "teclado/sonda",
            "respostas": [resumo(m) for m in novas],
            "erro": None,
        }
        log["acoes"].append(registro)
        return novas

    # Nível 1: textos que aparecem no teclado do menu inicial.
    textos_n1 = []
    for m in iniciais:
        for t in extrair_teclado(m):
            if t not in textos_n1:
                textos_n1.append(t)
    for t in textos_n1 + sondas_fixas:
        novas = await sondar(t, "menu inicial")
        # Nível 2: teclados que surgiram como resposta.
        for m in novas:
            for t2 in extrair_teclado(m):
                if t2 not in vistos_texto:
                    await sondar(t2, "resposta da sonda anterior")

    for m in iniciais:
        await explorar(m, ["/start"], 1)
    log["cliques_totais"] = cliques

    with open(os.path.join(LOG_DIR, "recon_log.json"), "w", encoding="utf-8") as f:
        json.dump(log, f, ensure_ascii=False, indent=2)
    print(f"[recon] pronto: {cliques} cliques, "
          f"{len(log['callbacks_unicos'])} callbacks únicos -> logs/recon_log.json")
    return log
