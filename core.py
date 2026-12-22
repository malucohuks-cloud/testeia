"""
Boilerplate compartilhado: abre a sessão logada e resolve o bot alvo.
"""
import asyncio

from telethon import TelegramClient

from config import API_ID, API_HASH, SESSION_NAME, BOT_USERNAME


async def abrir():
    """Retorna (client logado, entidade do bot alvo)."""
    client = TelegramClient(SESSION_NAME, API_ID, API_HASH)
    # 1ª vez: pede telefone + código do Telegram no terminal.
    await client.start()
    bot = await client.get_entity(BOT_USERNAME)
    return client, bot
