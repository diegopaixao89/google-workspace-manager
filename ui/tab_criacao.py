"""Aba Criacao de Acesso."""

import threading
import unicodedata
import re
import customtkinter as ctk
import api
from config import SENHAS

C = {
    "card":   "#161b22",
    "card2":  "#1c2128",
    "border": "#30363d",
    "green":  "#2ea043",
    "yellow": "#d29922",
    "text":   "#e6edf3",
    "muted":  "#8b949e",
    "input":  "#0d1117",
}

def _heading(parent, text):
    ctk.CTkLabel(parent, text=text,
                 font=ctk.CTkFont(size=20, weight="bold"),
                 text_color=C["text"]).pack(anchor="w", padx=24, pady=(24, 4))

def _subtext(parent, text):
    ctk.CTkLabel(parent, text=text,
                 font=ctk.CTkFont(size=12),
                 text_color=C["muted"]).pack(anchor="w", padx=24, pady=(0, 16))

def _field_label(parent, text, row):
    ctk.CTkLabel(parent, text=text, font=ctk.CTkFont(size=12),
                 text_color=C["muted"], anchor="e").grid(
        row=row, column=0, sticky="e", padx=(16, 8), pady=8)


class TabCriacao(ctk.CTkFrame):
    def __init__(self, master, get_service, get_service_user, log_fn, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._get_service = get_service          # service_ext (pode ser None)
        self._get_service_user = get_service_user # service user (sempre disponivel)
        self._log = log_fn
        self._ous: list[str] = []
        self._dominios: list[str] = []
        self._emails_existentes: list[str] = []
        self._build()

    def _build(self):
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(1, weight=1)

        _heading(self, "Criacao de Acesso")
        _subtext(self, "Preencha os dados para criar um novo usuario no Google Workspace.")

        # ── Formulario ──
        form_card = ctk.CTkFrame(self, fg_color=C["card"], corner_radius=10)
        form_card.grid(row=1, column=0, sticky="nsew", padx=(24, 8), pady=(0, 16))
        form_card.columnconfigure(1, weight=1)

        # Nome
        _field_label(form_card, "Nome Completo", 0)
        self._entry_nome = ctk.CTkEntry(
            form_card, placeholder_text="Ex: Maria da Silva Santos",
            height=36, fg_color=C["input"], border_color=C["border"],
            font=ctk.CTkFont(size=13),
        )
        self._entry_nome.grid(row=0, column=1, sticky="ew", padx=(0, 16), pady=8)

        # Dominio
        _field_label(form_card, "Dominio", 1)
        self._ddl_dominio = ctk.CTkOptionMenu(
            form_card, values=["Carregando..."],
            command=self._on_dominio_change,
            height=36, fg_color="#21262d",
            button_color="#1f6aa5",
            font=ctk.CTkFont(size=13),
        )
        self._ddl_dominio.grid(row=1, column=1, sticky="ew", padx=(0, 16), pady=8)

        # OU
        _field_label(form_card, "Unidade Organizacional", 2)
        self._ddl_ou = ctk.CTkOptionMenu(
            form_card, values=["Carregando..."],
            height=36, fg_color="#21262d",
            button_color="#1f6aa5",
            font=ctk.CTkFont(size=13),
        )
        self._ddl_ou.grid(row=2, column=1, sticky="ew", padx=(0, 16), pady=8)

        # Senha
        _field_label(form_card, "Senha", 3)
        senha_frame = ctk.CTkFrame(form_card, fg_color="transparent")
        senha_frame.grid(row=3, column=1, sticky="ew", padx=(0, 16), pady=8)

        self._ddl_senha = ctk.CTkOptionMenu(
            senha_frame,
            values=[SENHAS["PADRAO"], SENHAS["ALUNO"], "Outra..."],
            command=self._on_senha,
            height=36, fg_color="#21262d",
            button_color="#1f6aa5",
            font=ctk.CTkFont(size=13),
            width=200,
        )
        self._ddl_senha.pack(side="left")

        self._entry_senha_custom = ctk.CTkEntry(
            senha_frame, placeholder_text="Digite a senha",
            height=36, fg_color=C["input"], border_color=C["border"],
            font=ctk.CTkFont(size=13), width=180,
        )
        self._entry_senha_custom.pack(side="left", padx=(8, 0))
        self._entry_senha_custom.pack_forget()

        # Alterar no 1o acesso
        _field_label(form_card, "Alterar no 1º acesso", 4)
        self._alterar_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(form_card, text="", variable=self._alterar_var).grid(
            row=4, column=1, sticky="w", padx=(0, 16), pady=8
        )

        # Email gerado
        _field_label(form_card, "E-mail gerado", 5)
        self._entry_email = ctk.CTkEntry(
            form_card, state="disabled",
            placeholder_text="—",
            height=36,
            fg_color=C["card2"],
            border_color=C["border"],
            font=ctk.CTkFont(size=13),
            text_color=C["green"],
        )
        self._entry_email.grid(row=5, column=1, sticky="ew", padx=(0, 16), pady=8)

        # Botoes
        btn_frame = ctk.CTkFrame(form_card, fg_color="transparent")
        btn_frame.grid(row=6, column=0, columnspan=2, pady=(8, 16))

        self._btn_gerar = ctk.CTkButton(
            btn_frame, text="Gerar E-mail", width=130, height=36,
            fg_color="#30363d", hover_color="#21262d",
            font=ctk.CTkFont(size=13),
            command=self._gerar_email,
        )
        self._btn_gerar.pack(side="left", padx=6)

        self._btn_criar = ctk.CTkButton(
            btn_frame, text="Criar Usuario", width=130, height=36,
            font=ctk.CTkFont(size=13),
            command=self._criar,
        )
        self._btn_criar.pack(side="left", padx=6)

        self._btn_atualizar = ctk.CTkButton(
            btn_frame, text="Atualizar Listas", width=140, height=36,
            fg_color="#30363d", hover_color="#21262d",
            font=ctk.CTkFont(size=13),
            command=self._carregar_listas,
        )
        self._btn_atualizar.pack(side="left", padx=6)

        # ── Painel direito — aviso + log ──
        right = ctk.CTkFrame(self, fg_color="transparent")
        right.grid(row=1, column=1, sticky="nsew", padx=(8, 24), pady=(0, 16))
        right.columnconfigure(0, weight=1)
        right.rowconfigure(1, weight=1)

        self._aviso_card = ctk.CTkFrame(right, fg_color="#2d1f00", corner_radius=8)
        self._aviso_card.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        self._lbl_aviso = ctk.CTkLabel(
            self._aviso_card,
            text="Grupos e OUs precisam de scopes adicionais.\nVeja o aviso na barra lateral.",
            text_color=C["yellow"], font=ctk.CTkFont(size=12),
            justify="left",
        )
        self._lbl_aviso.pack(padx=12, pady=10, anchor="w")
        self._aviso_card.grid_remove()

        log_card = ctk.CTkFrame(right, fg_color=C["card"], corner_radius=10)
        log_card.grid(row=1, column=0, sticky="nsew")
        log_card.columnconfigure(0, weight=1)
        log_card.rowconfigure(1, weight=1)

        ctk.CTkLabel(log_card, text="HISTORICO",
                     font=ctk.CTkFont(size=11, weight="bold"),
                     text_color=C["muted"]).grid(row=0, column=0, sticky="w", padx=16, pady=(14, 6))

        self._txt_log = ctk.CTkTextbox(
            log_card, state="disabled",
            font=ctk.CTkFont(family="Courier", size=12),
            fg_color=C["input"], text_color=C["text"], border_width=0,
        )
        self._txt_log.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))

    def on_show(self):
        if not self._ous and not self._dominios:
            self._carregar_listas()

    def _reset_cache(self):
        self._ous.clear()
        self._dominios.clear()
        self._emails_existentes.clear()

    def _on_senha(self, val):
        if val == "Outra...":
            self._entry_senha_custom.pack(side="left", padx=(8, 0))
        else:
            self._entry_senha_custom.pack_forget()

    def _on_dominio_change(self, dominio):
        self._emails_existentes = []
        svc = self._get_service_user()
        if not svc:
            return
        def run():
            try:
                self._emails_existentes = api.get_existing_emails_by_domain(svc, dominio)
            except Exception:
                pass
        threading.Thread(target=run, daemon=True).start()

    def _carregar_listas(self):
        svc = self._get_service()
        if svc is None:
            # sem service_ext — mostra aviso
            self._aviso_card.grid()
            return
        self._aviso_card.grid_remove()
        self._btn_atualizar.configure(state="disabled", text="Carregando...")

        def run():
            try:
                ous = api.list_orgunits(svc)
                doms = api.list_domains(svc)
                ous_f = [o for o in ous if "aluno" not in o.lower()] or ous
                doms_f = [d for d in doms if "aluno" not in d.lower()] or doms
                self._ous = ous_f
                self._dominios = doms_f

                def update():
                    self._ddl_ou.configure(values=self._ous or ["(sem OUs)"])
                    if self._ous:
                        self._ddl_ou.set(self._ous[0])
                    self._ddl_dominio.configure(values=self._dominios or ["(sem dominios)"])
                    if self._dominios:
                        self._ddl_dominio.set(self._dominios[0])
                        self._on_dominio_change(self._dominios[0])
                    self._btn_atualizar.configure(state="normal", text="Atualizar Listas")
                    self._log("OUs e dominios carregados.")
                self.after(0, update)
            except Exception as e:
                self.after(0, lambda: self._btn_atualizar.configure(state="normal", text="Atualizar Listas"))
                self.after(0, lambda: self._log(str(e), "erro"))

        threading.Thread(target=run, daemon=True).start()

    def _gerar_email(self):
        nome = self._entry_nome.get().strip()
        dominio = self._ddl_dominio.get()
        if not nome or dominio in ("Carregando...", "(sem dominios)"):
            return
        try:
            email = api.gerar_email(nome, dominio, self._emails_existentes)
            self._entry_email.configure(state="normal")
            self._entry_email.delete(0, "end")
            self._entry_email.insert(0, email)
            self._entry_email.configure(state="disabled")
            self._log(f"E-mail gerado: {email}")
        except ValueError as e:
            self._log(str(e), "aviso")

    def _get_senha(self):
        v = self._ddl_senha.get()
        return self._entry_senha_custom.get().strip() if v == "Outra..." else v

    def _log_historico(self, text: str):
        self._txt_log.configure(state="normal")
        self._txt_log.insert("end", text + "\n")
        self._txt_log.see("end")
        self._txt_log.configure(state="disabled")

    def _criar(self):
        nome = self._entry_nome.get().strip()
        ou = self._ddl_ou.get()
        senha = self._get_senha()

        self._entry_email.configure(state="normal")
        email = self._entry_email.get().strip()
        self._entry_email.configure(state="disabled")

        if not all([nome, ou, senha]):
            self._log("Preencha todos os campos.", "aviso")
            return

        if not email:
            self._gerar_email()
            self._entry_email.configure(state="normal")
            email = self._entry_email.get().strip()
            self._entry_email.configure(state="disabled")
        if not email:
            return

        svc = self._get_service_user()
        if not svc:
            return

        nome_clean = re.sub(r"[^a-zA-Z\s]", "",
                            "".join(c for c in unicodedata.normalize("NFD", nome)
                                    if unicodedata.category(c) != "Mn" or c in " ")).strip()
        parts = nome_clean.split()
        given = parts[0] if parts else nome
        family = " ".join(parts[1:]) if len(parts) > 1 else given
        alterar = self._alterar_var.get()

        self._btn_criar.configure(state="disabled", text="Criando...")

        def run():
            res = api.create_user(svc, email, given, family, ou, senha, change_at_login=alterar)
            if res.get("ok"):
                self.after(0, lambda: self._log_historico(f"OK: {email}"))
                self.after(0, lambda: self._log(f"Usuario criado: {email}"))
                self.after(0, self._limpar_form)
            else:
                err = res.get("erro", "?")
                self.after(0, lambda: self._log_historico(f"ERRO: {email} -> {err}"))
                self.after(0, lambda: self._log(f"Erro ao criar {email}: {err}", "erro"))
            self.after(0, lambda: self._btn_criar.configure(state="normal", text="Criar Usuario"))

        threading.Thread(target=run, daemon=True).start()

    def _limpar_form(self):
        self._entry_nome.delete(0, "end")
        self._entry_email.configure(state="normal")
        self._entry_email.delete(0, "end")
        self._entry_email.configure(state="disabled")
