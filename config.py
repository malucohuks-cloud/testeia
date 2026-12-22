# ==============================================================
# CONFIGURACAO — EDITE ESTE ARQUIVO ANTES DE USAR AS FERRAMENTAS
# ==============================================================

# 1) Vá em https://my.telegram.org -> "API development tools"
# 2) Crie um app e copie o api_id (número) e o api_hash (texto longo)
# ATENCAO: nunca compartilhe o API_HASH com ninguém (nem comigo)
API_ID = 0            # exemplo: 12345678
API_HASH = ""         # exemplo: "abcdef123456..."

# Nome do arquivo de sessão que será criado no login.
# Use a CONTA SECUNDARIA do seu Telegram, nunca a principal.
SESSION_NAME = "magic_session"

# Bot alvo
BOT_USERNAME = "@MagicStorePr3mium_bot"

# Categoria de produto que interessa
CATEGORIA_PRODUTO = "BLACK"


def checar_config():
    """Impede as ferramentas de rodarem com config vazia."""
    if not API_ID or not API_HASH:
        raise SystemExit(
            "\n[ERRO] Edite o arquivo config.py primeiro:\n"
            "  1. Acesse https://my.telegram.org (login com sua conta secundaria)\n"
            "  2. 'API development tools' -> crie um app\n"
            "  3. Copie o api_id e o api_hash para o config.py\n"
        )
