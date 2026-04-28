"""Aba Grupos de E-mail."""

import threading
import customtkinter as ctk
import api

C = {
    "card":   "#161b22",
    "border": "#30363d",
    "green":  "#2ea043",
    "red":    "#da3633",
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


class TabGrupos(ctk.CTkFrame):
    def __init__(self, master, get_service, log_fn, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._get_service = get_service
        self._log = log_fn
        self._grupos: list[dict] = []
        self._build()

    def _build(self):
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(1, weight=1)

        _heading(self, "Grupos de E-mail")
        _subtext(self, "Gerencie membros e crie novos grupos no Google Workspace.")

        # ── Painel esquerdo — acoes ──
        left = ctk.CTkFrame(self, fg_color="transparent")
        left.grid(row=1, column=0, sticky="nsew", padx=(24, 8), pady=(0, 16))
        left.columnconfigure(0, weight=1)
        left.rowconfigure(0, weight=0)
        left.rowconfigure(1, weight=1)

        # Card — Adicionar/Remover membro
        card_membro = ctk.CTkFrame(left, fg_color=C["card"], corner_radius=10)
        card_membro.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        card_membro.columnconfigure(1, weight=1)

        ctk.CTkLabel(card_membro, text="GERENCIAR MEMBROS",
                     font=ctk.CTkFont(size=11, weight="bold"),
                     text_color=C["muted"]).grid(
            row=0, column=0, columnspan=2, sticky="w", padx=16, pady=(14, 8))

        ctk.CTkLabel(card_membro, text="Grupo:", font=ctk.CTkFont(size=12),
                     text_color=C["muted"]).grid(row=1, column=0, sticky="e", padx=(16, 8), pady=6)
        self._ddl_grupo = ctk.CTkOptionMenu(
            card_membro, values=["Carregando..."],
            height=34, fg_color="#21262d",
            button_color="#1f6aa5",
            font=ctk.CTkFont(size=12),
        )
        self._ddl_grupo.grid(row=1, column=1, sticky="ew", padx=(0, 16), pady=6)

        ctk.CTkLabel(card_membro, text="E-mails:", font=ctk.CTkFont(size=12),
                     text_color=C["muted"], anchor="ne").grid(
            row=2, column=0, sticky="ne", padx=(16, 8), pady=(6, 0))
        self._txt_users = ctk.CTkTextbox(
            card_membro, height=80,
            font=ctk.CTkFont(family="Courier", size=12),
            fg_color=C["input"], text_color=C["text"], border_width=0,
        )
        self._txt_users.grid(row=2, column=1, sticky="ew", padx=(0, 16), pady=6)

        btn_membro = ctk.CTkFrame(card_membro, fg_color="transparent")
        btn_membro.grid(row=3, column=0, columnspan=2, pady=(4, 14))

        self._btn_add = ctk.CTkButton(
            btn_membro, text="Adicionar", width=120, height=34,
            fg_color=C["green"], hover_color="#238636",
            font=ctk.CTkFont(size=13),
            command=lambda: self._processar("adicionar"),
        )
        self._btn_add.pack(side="left", padx=6)

        self._btn_rem = ctk.CTkButton(
            btn_membro, text="Remover", width=120, height=34,
            fg_color=C["red"], hover_color="#b91c1c",
            font=ctk.CTkFont(size=13),
            command=lambda: self._processar("remover"),
        )
        self._btn_rem.pack(side="left", padx=6)

        self._btn_atualizar = ctk.CTkButton(
            btn_membro, text="Atualizar Grupos", width=140, height=34,
            fg_color="#30363d", hover_color="#21262d",
            font=ctk.CTkFont(size=13),
            command=self._carregar_grupos,
        )
        self._btn_atualizar.pack(side="left", padx=6)

        # Card — Criar grupo
        card_criar = ctk.CTkFrame(left, fg_color=C["card"], corner_radius=10)
        card_criar.grid(row=1, column=0, sticky="nsew", pady=(0, 0))
        card_criar.columnconfigure(1, weight=1)

        ctk.CTkLabel(card_criar, text="CRIAR NOVO GRUPO",
                     font=ctk.CTkFont(size=11, weight="bold"),
                     text_color=C["muted"]).grid(
            row=0, column=0, columnspan=2, sticky="w", padx=16, pady=(14, 8))

        ctk.CTkLabel(card_criar, text="E-mail:", font=ctk.CTkFont(size=12),
                     text_color=C["muted"]).grid(row=1, column=0, sticky="e", padx=(16, 8), pady=6)
        self._entry_email_grupo = ctk.CTkEntry(
            card_criar, placeholder_text="grupo@dominio.com.br",
            height=34, fg_color=C["input"], border_color=C["border"],
            font=ctk.CTkFont(size=12),
        )
        self._entry_email_grupo.grid(row=1, column=1, sticky="ew", padx=(0, 16), pady=6)

        ctk.CTkLabel(card_criar, text="Nome:", font=ctk.CTkFont(size=12),
                     text_color=C["muted"]).grid(row=2, column=0, sticky="e", padx=(16, 8), pady=6)
        self._entry_nome_grupo = ctk.CTkEntry(
            card_criar, placeholder_text="Nome do grupo (opcional)",
            height=34, fg_color=C["input"], border_color=C["border"],
            font=ctk.CTkFont(size=12),
        )
        self._entry_nome_grupo.grid(row=2, column=1, sticky="ew", padx=(0, 16), pady=6)

        self._btn_criar = ctk.CTkButton(
            card_criar, text="Criar Grupo", width=130, height=34,
            font=ctk.CTkFont(size=13),
            command=self._criar_grupo,
        )
        self._btn_criar.grid(row=3, column=1, sticky="w", padx=(0, 16), pady=(4, 14))

        # ── Painel direito — resultado ──
        right = ctk.CTkFrame(self, fg_color=C["card"], corner_radius=10)
        right.grid(row=1, column=1, sticky="nsew", padx=(8, 24), pady=(0, 16))
        right.columnconfigure(0, weight=1)
        right.rowconfigure(1, weight=1)

        ctk.CTkLabel(right, text="RESULTADO",
                     font=ctk.CTkFont(size=11, weight="bold"),
                     text_color=C["muted"]).grid(row=0, column=0, sticky="w", padx=16, pady=(14, 6))

        self._txt_result = ctk.CTkTextbox(
            right, state="disabled",
            font=ctk.CTkFont(family="Courier", size=12),
            fg_color=C["input"], text_color=C["text"], border_width=0,
        )
        self._txt_result.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))

        # Aviso de permissoes
        self._aviso = ctk.CTkFrame(right, fg_color="#2d1f00", corner_radius=8)
        self._aviso.grid(row=2, column=0, sticky="ew", padx=12, pady=(0, 12))
        ctk.CTkLabel(
            self._aviso,
            text="Grupos indisponivel — adicione\nadmin.directory.group na delegacao.",
            text_color=C["yellow"], font=ctk.CTkFont(size=11),
        ).pack(padx=10, pady=8)
        self._aviso.grid_remove()

    def on_show(self):
        if not self._grupos:
            self._carregar_grupos()

    def _reset_cache(self):
        self._grupos.clear()

    def _result_append(self, text: str):
        self._txt_result.configure(state="normal")
        self._txt_result.insert("end", text + "\n")
        self._txt_result.see("end")
        self._txt_result.configure(state="disabled")

    def _carregar_grupos(self):
        svc = self._get_service()
        if svc is None:
            self._aviso.grid()
            return
        self._aviso.grid_remove()
        self._btn_atualizar.configure(state="disabled", text="Carregando...")

        def run():
            try:
                grupos = api.list_groups(svc)
                self._grupos = grupos
                values = [g["email"] for g in grupos] or ["(sem grupos)"]

                def update():
                    self._ddl_grupo.configure(values=values)
                    if values:
                        self._ddl_grupo.set(values[0])
                    self._btn_atualizar.configure(state="normal", text="Atualizar Grupos")
                    self._log(f"Grupos carregados: {len(grupos)}")
                self.after(0, update)
            except Exception as e:
                self.after(0, lambda: self._btn_atualizar.configure(state="normal", text="Atualizar Grupos"))
                self.after(0, lambda: self._log(str(e), "erro"))

        threading.Thread(target=run, daemon=True).start()

    def _get_usuarios(self):
        return [e.strip() for e in self._txt_users.get("1.0", "end").splitlines() if e.strip()]

    def _processar(self, acao: str):
        grupo = self._ddl_grupo.get()
        usuarios = self._get_usuarios()
        if not usuarios or grupo in ("Carregando...", "(sem grupos)"):
            return
        svc = self._get_service()
        if not svc:
            return

        self._btn_add.configure(state="disabled")
        self._btn_rem.configure(state="disabled")

        def run():
            for email in usuarios:
                if acao == "adicionar":
                    res = api.add_member(svc, grupo, email)
                    if res.get("ok"):
                        self.after(0, lambda e=email: self._result_append(f"ADICIONADO       {e}"))
                        self.after(0, lambda e=email: self._log(f"Adicionado {e} -> {grupo}"))
                    elif res.get("erro") == "ja_membro":
                        self.after(0, lambda e=email: self._result_append(f"JA MEMBRO        {e}"))
                    else:
                        err = res.get("erro", "?")
                        self.after(0, lambda e=email, r=err: self._result_append(f"ERRO             {e}: {r}"))
                else:
                    res = api.remove_member(svc, grupo, email)
                    if res.get("ok"):
                        self.after(0, lambda e=email: self._result_append(f"REMOVIDO         {e}"))
                        self.after(0, lambda e=email: self._log(f"Removido {e} de {grupo}"))
                    elif res.get("erro") == "nao_era_membro":
                        self.after(0, lambda e=email: self._result_append(f"NAO ERA MEMBRO   {e}"))
                    else:
                        err = res.get("erro", "?")
                        self.after(0, lambda e=email, r=err: self._result_append(f"ERRO             {e}: {r}"))

            self.after(0, lambda: self._btn_add.configure(state="normal"))
            self.after(0, lambda: self._btn_rem.configure(state="normal"))

        threading.Thread(target=run, daemon=True).start()

    def _criar_grupo(self):
        email = self._entry_email_grupo.get().strip()
        nome = self._entry_nome_grupo.get().strip()
        if not email:
            return
        svc = self._get_service()
        if not svc:
            return

        self._btn_criar.configure(state="disabled", text="Criando...")

        def run():
            res = api.create_group(svc, email, nome)
            if res.get("ok"):
                self.after(0, lambda: self._result_append(f"CRIADO           {email}"))
                self.after(0, lambda: self._log(f"Grupo criado: {email}"))
                self.after(0, self._carregar_grupos)
                self.after(0, lambda: self._entry_email_grupo.delete(0, "end"))
                self.after(0, lambda: self._entry_nome_grupo.delete(0, "end"))
            else:
                err = res.get("erro", "?")
                self.after(0, lambda: self._result_append(f"ERRO             {email}: {err}"))
                self.after(0, lambda: self._log(f"Erro criar grupo: {err}", "erro"))
            self.after(0, lambda: self._btn_criar.configure(state="normal", text="Criar Grupo"))

        threading.Thread(target=run, daemon=True).start()
