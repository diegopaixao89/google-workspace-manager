"""Configuracoes centralizadas do Gerenciador Google Workspace."""

CREDENCIAIS_DIR = r"C:\Users\diego.paixao\Desktop\Automação desativação de acessos claude\credenciais"

CUSTOMER_ID = "my_customer"

SENHAS = {
    "PADRAO": "Raiz@2026",
    "ALUNO": "ead@2026",
}

TZ = "America/Sao_Paulo"

WINDOW_TITLE = "Gerenciador Google Workspace — Raiz Educacao"
WINDOW_SIZE = "1150x780"

# Scopes necessarios para todas as operacoes
SCOPES = [
    "https://www.googleapis.com/auth/admin.directory.user",
    "https://www.googleapis.com/auth/admin.directory.group",
    "https://www.googleapis.com/auth/admin.directory.orgunit",
    "https://www.googleapis.com/auth/admin.directory.domain.readonly",
]
