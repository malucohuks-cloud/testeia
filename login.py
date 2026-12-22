"""
Login único. Rode UMA vez:

    python login.py

Na primeira vez ele pede o telefone da sua conta SECUNDÁRIA e o código
que o Telegram manda nela. Depois disso a sessão fica salva no arquivo
`magic_session.session` e nenhum outro script pede login de novo.
"""
import asyncio

from core import abrir


async def main():
    client, bot = await abrir()
    try:
        me = await client.get_me()
        print(f"PRONTO: logado como {me.first_name} (+{me.phone})")
    finally:
        await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
