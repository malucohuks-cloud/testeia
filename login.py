"""
Passo 1 do fluxo: cria/valida a sessão da sua conta secundária.

Uso:  python login.py

Ele vai pedir (no terminal, nunca envie a ninguém):
  - numero de telefone (com DDI, ex.: +55...)
  - codigo que chega no proprio Telegram
  - senha do 2FA, se você tiver

Se aparecer seu nome no final, a sessão está criada (arquivo
magic_session.session) e as outras ferramentas param de pedir codigo.
"""
from telethon.sync import TelegramClient

from config import API_ID, API_HASH, SESSION_NAME, BOT_USERNAME, checar_config


def main():
    checar_config()
    with TelegramClient(SESSION_NAME, API_ID, API_HASH) as client:
        eu = client.get_me()
        bot = client.get_entity(BOT_USERNAME)
        print("=" * 50)
        print(f"Logado OK: {eu.first_name} (@{eu.username})")
        print(f"Bot alvo visivel como: {bot.first_name} ({bot.username})")
        print("=" * 50)
        print("\nProximos passos:")
        print("  python recon.py       -> mapear botoes/callbacks do bot")
        print("  python test_pix.py   -> testar valores estranhos no /pix")
        print("  python watch.py      -> capturar mensagens/entregas do bot")
        print("  python exploit.py    -> reenvia/forja um callback (uso avancado)")


if __name__ == "__main__":
    main()
