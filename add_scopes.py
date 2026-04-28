"""Automatiza adicao de scopes na Domain-Wide Delegation usando perfis Chrome existentes.

Execucao:
  1. Feche o Chrome completamente
  2. python add_scopes.py

Estrategia: launch_persistent_context() aponta para o perfil Chrome ja autenticado
de cada admin. O dispositivo e reconhecido como confiavel, evitando challenge/dp e
challenge/ipp que bloqueavam a abordagem anterior com browser novo.
"""

import asyncio
import json
import os
import subprocess

from playwright.async_api import async_playwright, Page, TimeoutError as PwTimeout

# ── Configuracoes ─────────────────────────────────────

CRED_DIR    = r"C:\Users\diego.paixao\Desktop\Automação desativação de acessos claude\credenciais"
CHROME_DATA = r"C:\Users\diego.paixao\AppData\Local\Google\Chrome\User Data"

SCOPES = ",".join([
    "https://www.googleapis.com/auth/admin.directory.user",
    "https://www.googleapis.com/auth/admin.directory.group",
    "https://www.googleapis.com/auth/admin.directory.orgunit",
    "https://www.googleapis.com/auth/admin.directory.domain.readonly",
])

# Mapeamento: admin_email -> pasta do perfil Chrome
PERFIS = {
    "diego.paixao@raizeducacao.com.br":  "Default",
    "diego.paixao@escolasap.com.br":     "Profile 3",
    "diego.paixao@colegioapogeu.com.br": "Profile 12",
    "diego.paixao@escolaintegra.com":    "Profile 15",
}

# Senhas dos admins (usadas quando a sessao expira)
SENHAS_ADMIN = {
    "diego.paixao@raizeducacao.com.br":  "260794Amand@3",
    "diego.paixao@escolasap.com.br":     "260794Amand@1",
    "diego.paixao@colegioapogeu.com.br": "260794Amand@1",
    "diego.paixao@escolaintegra.com":    "260794Amand@1",
}

with open(os.path.join(CRED_DIR, "paineis.json"), encoding="utf-8") as f:
    PAINEIS = json.load(f)["paineis"]


# ── Utilitarios ────────────────────────────────────────

def log(msg: str):
    print(f"  {msg}", flush=True)


def ss_path(nome: str, sufixo: str = "") -> str:
    return f"screenshot_{nome.replace(' ', '_')}{sufixo}.png"


def verificar_chrome_fechado():
    """Avisa e aguarda se o Chrome estiver aberto (lock de perfil impede uso pelo Playwright)."""
    resultado = subprocess.run(["tasklist"], capture_output=True, text=True)
    if "chrome.exe" not in resultado.stdout.lower():
        return

    print("\nATENCAO: Chrome esta aberto. Feche todos os processos antes de continuar.")
    input("Pressione Enter apos fechar o Chrome...")

    resultado2 = subprocess.run(["tasklist"], capture_output=True, text=True)
    if "chrome.exe" in resultado2.stdout.lower():
        print("Chrome ainda esta aberto. Encerrando script.")
        raise SystemExit(1)


# ── Login automatico ───────────────────────────────────

async def fazer_login(page: Page, email: str, senha: str) -> bool:
    """Faz login no Google quando a sessao expira."""
    log(f"Fazendo login com {email}...")
    try:
        # Campo de email
        campo_email = page.locator('input[type="email"]')
        await campo_email.wait_for(timeout=10000)
        await campo_email.fill(email)
        await page.wait_for_timeout(500)

        # Botao Next apos email
        for sel in ['button:has-text("Next")', 'button:has-text("Avançar")',
                    'button:has-text("Proximo")', '#identifierNext', 'button[type="submit"]']:
            try:
                btn = page.locator(sel).first
                if await btn.is_visible():
                    await btn.click()
                    break
            except Exception:
                pass

        await page.wait_for_timeout(3000)

        # Verificar se apareceu selecao de conta (escolher conta)
        try:
            li = page.locator(f'[data-identifier="{email}"]').first
            if await li.is_visible(timeout=3000):
                await li.click()
                await page.wait_for_timeout(2000)
        except Exception:
            pass

        # Campo de senha — usar seletor especifico para evitar strict mode (existe campo oculto)
        for sel_senha in ['input[name="Passwd"]', 'input[aria-label*="senha" i]',
                          'input[aria-label*="password" i]', 'input[autocomplete="current-password"]']:
            try:
                campo_senha = page.locator(sel_senha).first
                await campo_senha.wait_for(state="visible", timeout=8000)
                await campo_senha.fill(senha)
                log("Senha preenchida.")
                break
            except Exception:
                pass
        else:
            log("Campo de senha nao encontrado.")
            return False

        await page.wait_for_timeout(500)

        # Botao Next apos senha
        for sel in ['#passwordNext', 'button:has-text("Next")', 'button:has-text("Avancar")',
                    'button:has-text("Entrar")', 'button[type="submit"]']:
            try:
                btn = page.locator(sel).first
                if await btn.is_visible():
                    await btn.click()
                    break
            except Exception:
                pass

        # Aguardar navegacao (login ou 2FA)
        await page.wait_for_timeout(6000)

        # Verificar se pediu 2FA ou desafio
        url = page.url
        log(f"URL apos senha: {url[:80]}...")
        if "accounts.google.com" in url:
            log("2FA solicitado — complete a verificacao na janela do Chrome aberta.")
            log("Aguardando ate 120 segundos para voce aprovar no celular/app...")
            try:
                # Aguardar URL comecar com admin.google.com (nao apenas conter nos params)
                await page.wait_for_url(
                    lambda u: u.startswith("https://admin.google.com"),
                    timeout=120000,
                )
                log("2FA concluido. Prosseguindo...")
            except Exception:
                url_atual = page.url
                log(f"Tempo esgotado aguardando 2FA. URL atual: {url_atual[:80]}")
                await page.screenshot(path=ss_path(email.split("@")[1].split(".")[0], "_2fa"))
                return False

        url = page.url
        if not url.startswith("https://admin.google.com"):
            log(f"Login nao concluido. URL: {url[:80]}")
            await page.screenshot(path=ss_path(email.split("@")[1].split(".")[0], "_login_falhou"))
            return False

        log("Login realizado com sucesso.")
        return True

    except Exception as e:
        log(f"Erro no login: {e}")
        return False


# ── Navegacao DWD ──────────────────────────────────────

async def ir_para_dwd(page: Page, nome: str, admin_email: str) -> bool:
    log("Navegando para Domain-Wide Delegation...")
    try:
        await page.goto(
            "https://admin.google.com/ac/owl/domainwidedelegation",
            wait_until="domcontentloaded",
            timeout=30000,
        )
        await page.wait_for_timeout(3000)
    except Exception as e:
        log(f"Erro ao navegar: {e}")
        return False

    url = page.url
    log(f"URL: {url}")

    if "accounts.google.com" in url or "signin" in url:
        log("Sessao expirada — tentando login automatico...")
        senha = SENHAS_ADMIN.get(admin_email, "")
        if not senha:
            log(f"Senha nao configurada para {admin_email}.")
            await page.screenshot(path=ss_path(nome, "_login_erro"))
            return False

        logado = await fazer_login(page, admin_email, senha)
        if not logado:
            await page.screenshot(path=ss_path(nome, "_login_erro"))
            return False

        # Apos login, navegar novamente para DWD
        log("Navegando para DWD apos login...")
        try:
            await page.goto(
                "https://admin.google.com/ac/owl/domainwidedelegation",
                wait_until="domcontentloaded",
                timeout=30000,
            )
            await page.wait_for_timeout(4000)
        except Exception as e:
            log(f"Erro ao navegar para DWD apos login: {e}")
            return False

        url = page.url
        log(f"URL apos login: {url}")

        if "accounts.google.com" in url or "signin" in url:
            log("Login falhou — ainda redirecionado para autenticacao.")
            await page.screenshot(path=ss_path(nome, "_login_falhou"))
            return False

    await page.screenshot(path=ss_path(nome, "_dwd"))
    return True


# ── Configurar entrada DWD ─────────────────────────────

async def configurar_dwd(page: Page, client_id: str, nome: str) -> bool:
    conteudo = await page.content()
    existe   = client_id in conteudo
    log(f"Client_id ja cadastrado: {existe}")

    if existe:
        log("Editando entrada existente...")
        abriu = await _abrir_edicao_existente(page, client_id)
        if not abriu:
            log("Edicao falhou — tentando Add new (sobrescreve)...")
            if not await _clicar_add_new(page):
                return False
            await _preencher_form(page, client_id, preencher_id=True)
        else:
            await _preencher_form(page, client_id, preencher_id=False)
    else:
        log("Criando nova entrada...")
        if not await _clicar_add_new(page):
            return False
        await _preencher_form(page, client_id, preencher_id=True)

    salvo = await _salvar(page)
    await page.wait_for_timeout(2000)
    await _confirmar_dialogo(page)
    await page.screenshot(path=ss_path(nome, "_final"))
    return salvo


async def _abrir_edicao_existente(page: Page, client_id: str) -> bool:
    # Estrategia 1: localiza linha pelo client_id e clica no botao de edicao
    try:
        cell = page.get_by_text(client_id, exact=False).first
        await cell.wait_for(timeout=5000)
        row = cell.locator("xpath=ancestor::tr").first
        btn = row.locator("button").last
        await btn.click()
        await page.wait_for_timeout(2000)
        return True
    except Exception:
        pass

    # Estrategia 2: botao edit generico por aria-label
    for sel in ['[aria-label="Edit"]', '[aria-label="Editar"]', '[title="Edit"]']:
        try:
            btn = page.locator(sel).first
            if await btn.is_visible():
                await btn.click()
                await page.wait_for_timeout(2000)
                return True
        except Exception:
            pass

    return False


async def _clicar_add_new(page: Page) -> bool:
    for sel in [
        'button:has-text("Add new")',
        'button:has-text("Adicionar")',
        'button:has-text("Add")',
        '[aria-label="Add new"]',
        '[aria-label="Adicionar novo"]',
    ]:
        try:
            btn = page.locator(sel).first
            await btn.wait_for(timeout=6000)
            await btn.click()
            await page.wait_for_timeout(2000)
            log("Clicou em Add new.")
            return True
        except Exception:
            pass

    log("Botao Add new nao encontrado.")
    return False


async def _preencher_form(page: Page, client_id: str, preencher_id: bool):
    await page.wait_for_timeout(1000)

    if preencher_id:
        for sel in [
            'input[placeholder*="client" i]',
            'input[aria-label*="Client ID" i]',
            'input[aria-label*="ID" i]',
            'dialog input[type="text"]:first-of-type',
        ]:
            try:
                campo = page.locator(sel).first
                await campo.wait_for(timeout=4000)
                await campo.clear()
                await campo.fill(client_id)
                log(f"Client ID preenchido: {client_id}")
                break
            except Exception:
                pass

    for sel in [
        'textarea[aria-label*="scope" i]',
        'textarea[placeholder*="scope" i]',
        'dialog textarea',
        '[role="dialog"] textarea',
        'textarea',
    ]:
        try:
            campo = page.locator(sel).first
            await campo.wait_for(timeout=4000)
            await campo.clear()
            await campo.fill(SCOPES)
            log("Scopes preenchidos.")
            break
        except Exception:
            pass


async def _salvar(page: Page) -> bool:
    for sel in [
        'button:has-text("Authorize")',
        'button:has-text("Autorizar")',
        'button:has-text("Save")',
        'button:has-text("Salvar")',
        '[aria-label="Authorize"]',
        'button[type="submit"]',
    ]:
        try:
            btn = page.locator(sel).first
            await btn.wait_for(timeout=4000)
            if await btn.is_visible():
                await btn.click()
                await page.wait_for_timeout(3000)
                log("Salvo.")
                return True
        except Exception:
            pass

    log("Botao salvar nao encontrado.")
    return False


async def _confirmar_dialogo(page: Page):
    for sel in [
        'button:has-text("Replace")',
        'button:has-text("Substituir")',
        'button:has-text("OK")',
        'button:has-text("Yes")',
        'button:has-text("Sim")',
    ]:
        try:
            btn = page.locator(sel).first
            if await btn.is_visible():
                await btn.click()
                log(f"Dialogo confirmado: {sel}")
                await page.wait_for_timeout(2000)
                return
        except Exception:
            pass


# ── Processar um painel ────────────────────────────────

async def processar_painel(pw, painel: dict) -> bool:
    nome        = painel["nome"]
    admin_email = painel["admin_email"]
    perfil      = PERFIS.get(admin_email)

    # Ler client_id do JSON do service account deste painel
    with open(os.path.join(CRED_DIR, painel["arquivo"]), encoding="utf-8") as f:
        cred = json.load(f)
    client_id = cred["client_id"]

    print(f"\n{'='*55}")
    print(f"  PAINEL : {nome}")
    print(f"  Admin  : {admin_email}")
    print(f"  Perfil : {perfil}")
    print(f"  Client : {client_id}")
    print(f"{'='*55}")

    if not perfil:
        log(f"ERRO: Nenhum perfil Chrome mapeado para {admin_email}")
        return False

    perfil_dir = os.path.join(CHROME_DATA, perfil)
    if not os.path.isdir(perfil_dir):
        log(f"ERRO: Diretorio do perfil nao encontrado: {perfil_dir}")
        return False

    ctx = None
    ok  = False
    try:
        # Abre o perfil Chrome existente — ja autenticado, dispositivo confiavel
        ctx = await pw.chromium.launch_persistent_context(
            user_data_dir=perfil_dir,
            channel="chrome",
            headless=False,
            args=["--start-maximized", "--disable-blink-features=AutomationControlled"],
        )
        page = await ctx.new_page()

        chegou = await ir_para_dwd(page, nome, admin_email)
        if not chegou:
            log(f"Nao foi possivel acessar o Admin Console para {admin_email}.")
            return False

        ok = await configurar_dwd(page, client_id, nome)
        log("Concluido com sucesso." if ok else "Concluido com falha.")

    except Exception as e:
        log(f"ERRO: {e}")
        if ctx and ctx.pages:
            try:
                await ctx.pages[-1].screenshot(path=ss_path(nome, "_erro"))
            except Exception:
                pass
    finally:
        if ctx:
            await ctx.close()

    return ok


# ── Main ───────────────────────────────────────────────

async def main():
    print("\nAutomacao DWD — Perfis Chrome Persistentes")
    print(f"Scopes:\n  " + "\n  ".join(SCOPES.split(",")))

    verificar_chrome_fechado()

    resultados: dict[str, bool] = {}

    async with async_playwright() as pw:
        for painel in PAINEIS:
            ok = await processar_painel(pw, painel)
            resultados[painel["nome"]] = ok
            await asyncio.sleep(2)

    print("\n" + "="*55)
    print("  RESULTADO FINAL")
    print("="*55)
    for nome, ok in resultados.items():
        print(f"  {nome}: {'OK' if ok else 'FALHOU'}")

    # Testa se os scopes foram aceitos pela API
    print("\nTestando conexoes com service_ext (group/orgunit/domain)...")
    import sys
    sys.path.insert(0, ".")
    import auth
    paineis_auth = auth.carregar_paineis()
    for p in paineis_auth:
        p.reset()
        p.service_ext  # dispara verificacao (chama domains().list())
        status = "scopes OK" if p._ext_available else "scopes PENDENTES"
        print(f"  {p.nome}: {status}")


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    asyncio.run(main())
