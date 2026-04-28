"""Todas as operacoes da Google Admin Directory API.

Cada funcao recebe `service` (objeto do googleapiclient) e parametros especificos.
Retornam dicts ou listas — nunca objetos opacos.
"""

from datetime import datetime, timezone
from typing import Optional

from googleapiclient.errors import HttpError

from config import CUSTOMER_ID, TZ


# ─────────────────────────────────────────────
#  HELPERS
# ─────────────────────────────────────────────

def _fmt_dt(iso: str) -> str:
    """Formata string ISO 8601 para dd/MM/yyyy HH:mm no fuso de SP."""
    if not iso or iso == "1970-01-01T00:00:00.000Z":
        return "Nunca fez login"
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        import pytz
        tz = pytz.timezone(TZ)
        local = dt.astimezone(tz)
        return local.strftime("%d/%m/%Y %H:%M")
    except Exception:
        return iso[:16]


def _map_user(u: dict) -> dict:
    name = u.get("name", {})
    full_name = name.get("fullName") or (
        (name.get("givenName", "") + " " + name.get("familyName", "")).strip()
    )
    return {
        "fullName": full_name,
        "email": u.get("primaryEmail", ""),
        "status": "Suspenso" if u.get("suspended") else "Ativo",
        "lastLogin": _fmt_dt(u.get("lastLoginTime", "")),
        "createdAt": _fmt_dt(u.get("creationTime", "")),
        "orgUnitPath": u.get("orgUnitPath", "/"),
        "id": u.get("id", ""),
        "suspended": u.get("suspended", False),
        "deletionTime": u.get("deletionTime", ""),
    }


def _handle_http(e: HttpError, email: str = "") -> dict:
    if e.resp.status == 404:
        return {"erro": "nao_encontrado", "email": email}
    if e.resp.status == 403:
        return {"erro": "sem_permissao", "email": email}
    return {"erro": str(e), "email": email}


# ─────────────────────────────────────────────
#  USUARIOS
# ─────────────────────────────────────────────

def get_user(service, email: str) -> Optional[dict]:
    """Retorna dados do usuario ou None se nao encontrado."""
    try:
        return _map_user(service.users().get(userKey=email.strip()).execute())
    except HttpError as e:
        if e.resp.status == 404:
            return None
        raise


def search_users_by_name(service, query: str) -> list[dict]:
    """Busca usuarios por nome (query pode ser parcial)."""
    results = []
    page_token = None
    # usa apenas o primeiro token como seed para a API
    seed = query.strip().split()[0] if query.strip() else query
    while True:
        resp = service.users().list(
            customer=CUSTOMER_ID,
            maxResults=200,
            pageToken=page_token,
            query=f"name:'{seed}'",
        ).execute()
        results.extend(_map_user(u) for u in resp.get("users", []))
        page_token = resp.get("nextPageToken")
        if not page_token:
            break

    # filtra localmente para todos os termos
    tokens = _tokenize_name(query)
    if len(tokens) >= 2:
        results = [u for u in results if _all_tokens_in_name(tokens, u["fullName"])]
    return results


def _strip_accents(s: str) -> str:
    import unicodedata
    return "".join(
        c for c in unicodedata.normalize("NFD", s)
        if unicodedata.category(c) != "Mn"
    )


def _tokenize_name(q: str) -> list[str]:
    stop = {"de", "da", "do", "das", "dos", "e"}
    return [
        t for t in _strip_accents(q.lower()).split()
        if t and t not in stop
    ]


def _all_tokens_in_name(tokens: list[str], full_name: str) -> bool:
    name_norm = " " + _strip_accents(full_name.lower()) + " "
    return all((" " + t + " " in name_norm or t in name_norm) for t in tokens)


def suspend_user(service, email: str) -> dict:
    """Suspende o usuario. Retorna {'ok': True} ou {'erro': ...}."""
    try:
        service.users().update(
            userKey=email.strip(), body={"suspended": True}
        ).execute()
        return {"ok": True, "email": email}
    except HttpError as e:
        return _handle_http(e, email)


def unsuspend_user(service, email: str) -> dict:
    """Reativa o usuario."""
    try:
        service.users().update(
            userKey=email.strip(), body={"suspended": False}
        ).execute()
        return {"ok": True, "email": email}
    except HttpError as e:
        return _handle_http(e, email)


def reset_password(service, email: str, password: str, change_at_login: bool = True) -> dict:
    """Reseta a senha do usuario."""
    try:
        service.users().patch(
            userKey=email.strip(),
            body={"password": password, "changePasswordAtNextLogin": change_at_login},
        ).execute()
        return {"ok": True, "email": email}
    except HttpError as e:
        return _handle_http(e, email)


def create_user(
    service,
    email: str,
    given_name: str,
    family_name: str,
    ou: str,
    password: str,
    change_at_login: bool = True,
) -> dict:
    """Cria novo usuario."""
    try:
        service.users().insert(
            body={
                "primaryEmail": email,
                "name": {"givenName": given_name, "familyName": family_name},
                "password": password,
                "changePasswordAtNextLogin": change_at_login,
                "orgUnitPath": ou if ou.startswith("/") else "/" + ou,
            }
        ).execute()
        return {"ok": True, "email": email}
    except HttpError as e:
        return _handle_http(e, email)


# ─────────────────────────────────────────────
#  LISTAS (OUs e Dominios)
# ─────────────────────────────────────────────

def list_orgunits(service) -> list[str]:
    try:
        resp = service.orgunits().list(
            customerId=CUSTOMER_ID, type="all", orgUnitPath="/"
        ).execute()
        return sorted(ou["orgUnitPath"] for ou in resp.get("organizationUnits", []))
    except HttpError:
        return []


def list_domains(service) -> list[str]:
    try:
        resp = service.domains().list(customer=CUSTOMER_ID).execute()
        return sorted(d["domainName"] for d in resp.get("domains", []))
    except HttpError:
        return []


def get_existing_emails_by_domain(service, domain: str) -> list[str]:
    """Lista todos os e-mails de um dominio (para checar duplicatas)."""
    emails = []
    page_token = None
    while True:
        resp = service.users().list(
            domain=domain, maxResults=500, pageToken=page_token
        ).execute()
        emails.extend(
            u["primaryEmail"].lower() for u in resp.get("users", [])
        )
        page_token = resp.get("nextPageToken")
        if not page_token:
            break
    return emails


# ─────────────────────────────────────────────
#  GERACAO DE EMAIL
# ─────────────────────────────────────────────

def _sanitize_part(s: str) -> str:
    import re
    return re.sub(r"[^a-z]", "", _strip_accents(s.lower()))


def _split_name(full_name: str) -> list[str]:
    stop = {"de", "da", "do", "das", "dos", "e"}
    return [
        p for p in _strip_accents(full_name.lower()).split()
        if p and p not in stop
    ]


def gerar_email(full_name: str, domain: str, existing: list[str]) -> str:
    """Gera e-mail no padrao primeiro.sobrenome@dominio, alternando sobrenomes se necessario."""
    parts = _split_name(full_name)
    if len(parts) < 2:
        raise ValueError("Nome insuficiente (precisa de nome + sobrenome)")
    first = _sanitize_part(parts[0])
    surnames = [_sanitize_part(p) for p in parts[1:] if _sanitize_part(p)]
    for surname in reversed(surnames):
        candidate = f"{first}.{surname}@{domain}".lower()
        if candidate not in existing:
            return candidate
    raise ValueError("Todos os sobrenomes ja estao em uso neste dominio")


# ─────────────────────────────────────────────
#  GRUPOS
# ─────────────────────────────────────────────

def list_groups(service) -> list[dict]:
    """Retorna lista de {'email', 'name', 'directMembersCount'}."""
    groups = []
    page_token = None
    while True:
        resp = service.groups().list(
            customer=CUSTOMER_ID, maxResults=200, pageToken=page_token
        ).execute()
        for g in resp.get("groups", []):
            groups.append({
                "email": g.get("email", ""),
                "name": g.get("name", ""),
                "membersCount": g.get("directMembersCount", "0"),
            })
        page_token = resp.get("nextPageToken")
        if not page_token:
            break
    return sorted(groups, key=lambda g: g["email"])


def create_group(service, email: str, name: str = "") -> dict:
    try:
        service.groups().insert(
            body={"email": email, "name": name or email}
        ).execute()
        return {"ok": True, "email": email}
    except HttpError as e:
        return _handle_http(e, email)


def add_member(service, group_email: str, user_email: str) -> dict:
    try:
        service.members().insert(
            groupKey=group_email,
            body={"email": user_email, "role": "MEMBER"},
        ).execute()
        return {"ok": True}
    except HttpError as e:
        if "already" in str(e).lower():
            return {"ok": False, "erro": "ja_membro"}
        return _handle_http(e, user_email)


def remove_member(service, group_email: str, user_email: str) -> dict:
    try:
        service.members().delete(groupKey=group_email, memberKey=user_email).execute()
        return {"ok": True}
    except HttpError as e:
        if "notFound" in str(e) or e.resp.status == 404:
            return {"ok": False, "erro": "nao_era_membro"}
        return _handle_http(e, user_email)


# ─────────────────────────────────────────────
#  USUARIOS EXCLUIDOS
# ─────────────────────────────────────────────

def list_deleted_users(service) -> list[dict]:
    """Lista todos os usuarios excluidos (showDeleted=True)."""
    users = []
    page_token = None
    while True:
        resp = service.users().list(
            customer=CUSTOMER_ID,
            showDeleted=True,
            maxResults=500,
            pageToken=page_token,
        ).execute()
        users.extend(_map_user(u) for u in resp.get("users", []))
        page_token = resp.get("nextPageToken")
        if not page_token:
            break
    return users


def undelete_user(service, user_id: str, ou: str = "/") -> dict:
    """Restaura usuario excluido pelo ID interno do Google."""
    try:
        service.users().undelete(
            userKey=user_id, body={"orgUnitPath": ou}
        ).execute()
        return {"ok": True}
    except HttpError as e:
        return _handle_http(e, user_id)


def days_since_deletion(deletion_time_iso: str) -> int:
    """Retorna quantos dias se passaram desde a exclusao."""
    if not deletion_time_iso:
        return 999
    dt = datetime.fromisoformat(deletion_time_iso.replace("Z", "+00:00"))
    now = datetime.now(timezone.utc)
    return (now - dt).days
