"""
Probe: existe API para configurar DWD sem browser?
Testa endpoints do Admin SDK usando o service account ja autenticado.
"""

import json, os, requests, sys
sys.path.insert(0, ".")
from config import CREDENCIAIS_DIR as CRED_DIR
from google.oauth2 import service_account
from google.auth.transport.requests import Request

with open(os.path.join(CRED_DIR, "paineis.json"), encoding="utf-8") as f:
    PAINEIS = json.load(f)["paineis"]

SCOPES_FULL = [
    "https://www.googleapis.com/auth/admin.directory.user",
    "https://www.googleapis.com/auth/admin.directory.group",
    "https://www.googleapis.com/auth/admin.directory.orgunit",
    "https://www.googleapis.com/auth/admin.directory.domain.readonly",
    "https://www.googleapis.com/auth/cloud-platform",
]

SCOPES_USER = ["https://www.googleapis.com/auth/admin.directory.user"]

def get_token(creds_path, admin_email, scopes=SCOPES_USER):
    creds = service_account.Credentials.from_service_account_file(
        creds_path, scopes=scopes
    ).with_subject(admin_email)
    creds.refresh(Request())
    return creds.token


def probe_discovery():
    """Busca todos os metodos do Admin SDK e filtra os relevantes para DWD."""
    print("\n=== DISCOVERY DOCUMENT ===")
    r = requests.get(
        "https://www.googleapis.com/discovery/v1/apis/admin/directory_v1/rest",
        timeout=15
    )
    doc = r.json()

    keywords = ["delegate", "scope", "client", "oauth", "service", "token", "whitelist", "owl"]

    def search(resources, path=""):
        for name, res in resources.items():
            full_path = f"{path}.{name}" if path else name
            matched = any(k in full_path.lower() for k in keywords)
            for method_name, method in res.get("methods", {}).items():
                if matched or any(k in method_name.lower() for k in keywords):
                    print(f"  {full_path}.{method_name}  ->  {method.get('httpMethod','?')} {method.get('path','?')}")
            if "resources" in res:
                search(res["resources"], full_path)

    search(doc.get("resources", {}))


def probe_endpoints(painel):
    """Tenta endpoints especificos para gerenciar DWD via API."""
    name       = painel["nome"]
    admin      = painel["admin_email"]
    arquivo    = os.path.join(CRED_DIR, painel["arquivo"])
    token      = get_token(arquivo, admin)
    domain     = admin.split("@")[1]

    with open(arquivo) as f:
        client_id = json.load(f)["client_id"]

    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    SCOPES_STR = ",".join([
        "https://www.googleapis.com/auth/admin.directory.user",
        "https://www.googleapis.com/auth/admin.directory.group",
        "https://www.googleapis.com/auth/admin.directory.orgunit",
        "https://www.googleapis.com/auth/admin.directory.domain.readonly",
    ])

    endpoints = [
        # Verificar token basico
        ("GET",  f"https://admin.googleapis.com/admin/directory/v1/customer/my_customer", None),
        # Tentar endpoints de DWD (guesses documentados e semi-documentados)
        ("GET",  f"https://admin.googleapis.com/admin/directory/v1/customer/my_customer/domainScopeClients", None),
        ("POST", f"https://admin.googleapis.com/admin/directory/v1/customer/my_customer/domainScopeClients",
            {"clientId": client_id, "scopes": SCOPES_STR.split(",")}),
        ("GET",  f"https://admin.googleapis.com/admin/directory/v1/customer/my_customer/apps/oauth/allowedClients", None),
        ("POST", f"https://admin.googleapis.com/admin/directory/v1/customer/my_customer/apps/oauth/allowedClients",
            {"clientId": client_id, "oauth_scopes": SCOPES_STR}),
        # Admin SDK v2 / cloudidentity
        ("GET",  f"https://cloudidentity.googleapis.com/v1/customers/my_customer", None),
        # Reports style
        ("GET",  f"https://admin.googleapis.com/admin/directory/v1/customer/my_customer/domains", None),
    ]

    print(f"\n--- {name} ({domain}) ---")
    for method, url, body in endpoints:
        try:
            if method == "GET":
                resp = requests.get(url, headers=headers, timeout=10)
            else:
                resp = requests.post(url, headers=headers, json=body, timeout=10)
            status = resp.status_code
            snippet = resp.text[:120].replace("\n", " ")
            marker = "OK" if status < 300 else ("DENIED" if status in (401, 403) else "ERR")
            print(f"  [{marker}] {status}  {method} {url.split('/')[-1]}")
            if status < 300:
                print(f"         {snippet}")
        except Exception as e:
            print(f"  [EXC] {method} .../{url.split('/')[-1]} -> {e}")


if __name__ == "__main__":
    probe_discovery()
    # Testa apenas no primeiro painel para nao spammar
    probe_endpoints(PAINEIS[0])
