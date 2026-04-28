"""Autenticacao via Service Account com Domain-Wide Delegation.

Dois niveis de scope:
  - SCOPES_USER  -> admin.directory.user apenas (ja configurado na delegacao)
  - SCOPES_FULL  -> inclui group/orgunit/domain (precisa adicionar na delegacao)

Se SCOPES_FULL nao estiver autorizado, service_ext retorna None e as abas
de Grupos/Criacao exibem aviso de permissao.
"""

import json
import os

from google.oauth2 import service_account
from googleapiclient.discovery import build

from config import CREDENCIAIS_DIR

SCOPES_USER = [
    "https://www.googleapis.com/auth/admin.directory.user",
]

SCOPES_FULL = [
    "https://www.googleapis.com/auth/admin.directory.user",
    "https://www.googleapis.com/auth/admin.directory.group",
    "https://www.googleapis.com/auth/admin.directory.orgunit",
    "https://www.googleapis.com/auth/admin.directory.domain.readonly",
]


def _build_service(creds_path: str, admin_email: str, scopes: list):
    creds = service_account.Credentials.from_service_account_file(
        creds_path, scopes=scopes
    )
    return build(
        "admin", "directory_v1",
        credentials=creds.with_subject(admin_email),
        cache_discovery=False,
    )


class PainelAuth:
    def __init__(self, nome: str, arquivo: str, admin_email: str):
        self.nome = nome
        self.arquivo = arquivo
        self.admin_email = admin_email
        self._service = None
        self._service_ext = None
        self._ext_tried = False
        self._ext_available = False

    @property
    def creds_path(self) -> str:
        return os.path.join(CREDENCIAIS_DIR, self.arquivo)

    @property
    def service(self):
        """Service com scope minimal (user). Sempre funciona se a delegacao basica estiver configurada."""
        if self._service is None:
            self._service = _build_service(self.creds_path, self.admin_email, SCOPES_USER)
        return self._service

    @property
    def service_ext(self):
        """Service com scopes completos (groups + orgunits + domains).
        Retorna None se os scopes nao estiverem configurados na delegacao.
        """
        if not self._ext_tried:
            self._ext_tried = True
            try:
                svc = _build_service(self.creds_path, self.admin_email, SCOPES_FULL)
                # Faz uma chamada leve para confirmar que os scopes estao autorizados
                svc.domains().list(customer="my_customer").execute()
                self._service_ext = svc
                self._ext_available = True
            except Exception:
                self._service_ext = None
                self._ext_available = False
        return self._service_ext

    def testar_conexao(self) -> bool:
        """Testa conexao basica (scope user apenas)."""
        try:
            self.service.users().get(userKey=self.admin_email).execute()
            return True
        except Exception:
            return False

    def reset(self):
        """Descarta services em cache ao trocar de painel."""
        self._service = None
        self._service_ext = None
        self._ext_tried = False
        self._ext_available = False


def carregar_paineis() -> list[PainelAuth]:
    config_path = os.path.join(CREDENCIAIS_DIR, "paineis.json")
    with open(config_path, encoding="utf-8") as f:
        config = json.load(f)
    return [PainelAuth(**p) for p in config["paineis"]]
