# Configuração global do toolkit.
# AVISO: API_ID/API_HASH ficam salvos neste arquivo. Se este repositório
# ficar público algum dia, gire (regenere) as credenciais em my.telegram.org.

API_ID = 37402714
API_HASH = "24315e20079388326913bd0f7280311c"

BOT_USERNAME = "@MagicStorePr3mium_bot"

# Nome do arquivo de sessão (criado depois do login.py, não mexa).
SESSION_NAME = "magic_session"

# Pasta dos logs e das entregas capturadas.
LOG_DIR = "logs"
ENTREGAS_DIR = "entregas"

# Segundos de espera por resposta do bot após cada ação.
# Bots lentos/dados sob carga podem responder depois de 6s e o toolkit
# anotaria "nada" na frente de uma resposta que estava a caminho.
ESPERA_SEGUNDOS = 20
