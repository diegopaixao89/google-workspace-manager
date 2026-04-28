"""Aba Consulta."""

import threading
import customtkinter as ctk
import api

C = {
    "card":   "#161b22",
    "border": "#30363d",
    "green":  "#2ea043",
    "red":    "#da3633",
    "text":   "#e6edf3",
    "muted":  "#8b949e",
    "row_a":  "#161b22",
    "row_b":  "#1c2128",
}

COLS = ["Nome Completo", "E-mail", "Status", "Ultimo Login", "Criado em", "OU"]
COL_W = [220, 260, 80, 150, 140, 180]


def _heading(parent, text):
    ctk.CTkLabel(
        parent, text=text,
        font=ctk.CTkFont(size=20, weight="bold"),
        text_color=C["text"],
    ).pack(anchor="w", padx=24, pady=(24, 4))

def _subtext(parent, text):
    ctk.CTkLabel(
        parent, text=text,
        font=ctk.CTkFont(size=12),
        text_color=C["muted"],
    ).pack(anchor="w", padx=24, pady=(0, 16))


class TabConsulta(ctk.CTkFrame):
    def __init__(self, master, get_service, log_fn, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._get_service = get_service
        self._log = log_fn
        self._linhas: list[list] = []
        self._dados: list[dict] = []
        self._build()

    def _build(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        # Cabecalho
        _heading(self, "Consulta de Usuarios")
        _subtext(self, "Busque por e-mail ou nome completo.")

        # Barra de busca
        bar = ctk.CTkFrame(self, fg_color=C["card"], corner_radius=10)
        bar.grid(row=1, column=0, sticky="ew", padx=24, pady=(0, 16))
        bar.columnconfigure(1, weight=1)

        # Modo
        self._modo = ctk.StringVar(value="email")
        modo_frame = ctk.CTkFrame(bar, fg_color="transparent")
        modo_frame.grid(row=0, column=0, padx=16, pady=14)

        ctk.CTkLabel(modo_frame, text="Buscar por:", text_color=C["muted"],
                     font=ctk.CTkFont(size=12)).pack(side="left", padx=(0,10))
        ctk.CTkRadioButton(modo_frame, text="E-mail", variable=self._modo,
                           value="email", font=ctk.CTkFont(size=12)).pack(side="left", padx=4)
        ctk.CTkRadioButton(modo_frame, text="Nome", variable=self._modo,
                           value="nome", font=ctk.CTkFont(size=12)).pack(side="left", padx=4)

        self._entry = ctk.CTkEntry(
            bar, placeholder_text="Digite o e-mail ou nome...",
            height=38, font=ctk.CTkFont(size=13),
            fg_color="#0d1117", border_color=C["border"],
        )
        self._entry.grid(row=0, column=1, sticky="ew", padx=(0, 8), pady=12)
        self._entry.bind("<Return>", lambda _: self._buscar())

        self._btn_buscar = ctk.CTkButton(
            bar, text="Buscar", width=90, height=38,
            font=ctk.CTkFont(size=13),
            command=self._buscar,
        )
        self._btn_buscar.grid(row=0, column=2, padx=(0, 8), pady=12)

        self._btn_reativar = ctk.CTkButton(
            bar, text="Reativar suspensos", width=150, height=38,
            font=ctk.CTkFont(size=12),
            fg_color=C["green"], hover_color="#238636",
            command=self._reativar_suspensos,
        )
        self._btn_reativar.grid(row=0, column=3, padx=(0, 16), pady=12)

        # Tabela de resultados
        self._frame_tabela = ctk.CTkScrollableFrame(
            self, fg_color=C["card"], corner_radius=10,
            scrollbar_button_color=C["border"],
        )
        self._frame_tabela.grid(row=2, column=0, sticky="nsew", padx=24, pady=(0, 16))

        for c, (h, w) in enumerate(zip(COLS, COL_W)):
            self._frame_tabela.columnconfigure(c, minsize=w, weight=1 if c == 1 else 0)
            ctk.CTkLabel(
                self._frame_tabela, text=h,
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color=C["muted"], anchor="w",
            ).grid(row=0, column=c, sticky="ew", padx=(12 if c==0 else 4), pady=(10, 6))

        # Linha separadora do cabecalho
        sep = ctk.CTkFrame(self._frame_tabela, height=1, fg_color=C["border"])
        sep.grid(row=1, column=0, columnspan=len(COLS), sticky="ew", padx=8, pady=0)

        self._status_label = ctk.CTkLabel(
            self._frame_tabela, text="Digite um e-mail ou nome e clique em Buscar.",
            text_color=C["muted"], font=ctk.CTkFont(size=13),
        )
        self._status_label.grid(row=2, column=0, columnspan=len(COLS), pady=40)

    # ── Logica ──────────────────────────────────────────

    def _buscar(self):
        query = self._entry.get().strip()
        if not query:
            return
        self._limpar_tabela()
        self._status_label.configure(text="Buscando...")
        self._status_label.grid()
        self._btn_buscar.configure(state="disabled", text="...")

        svc = self._get_service()
        if not svc:
            return

        def run():
            try:
                if self._modo.get() == "email":
                    u = api.get_user(svc, query)
                    users = [u] if u else []
                else:
                    users = api.search_users_by_name(svc, query)
                self.after(0, lambda: self._mostrar(users, query))
            except Exception as e:
                self.after(0, lambda: self._status_label.configure(text=f"Erro: {e}"))
                self.after(0, lambda: self._log(str(e), "erro"))
            finally:
                self.after(0, lambda: self._btn_buscar.configure(state="normal", text="Buscar"))

        threading.Thread(target=run, daemon=True).start()

    def _limpar_tabela(self):
        for row_widgets in self._linhas:
            for w in row_widgets:
                w.destroy()
        self._linhas.clear()
        self._dados.clear()

    def _mostrar(self, users: list, query: str):
        if not users:
            self._status_label.configure(text=f"Nenhum usuario encontrado para '{query}'.")
            return
        self._status_label.grid_remove()
        self._dados = users

        for i, u in enumerate(users):
            row_num = i + 2  # 0=header, 1=sep, 2+= dados
            bg = C["row_a"] if i % 2 == 0 else C["row_b"]
            widgets = []

            cor_status = C["green"] if not u["suspended"] else C["red"]
            valores = [u["fullName"], u["email"], u["status"],
                       u["lastLogin"], u["createdAt"], u["orgUnitPath"]]

            for c, val in enumerate(valores):
                lbl = ctk.CTkLabel(
                    self._frame_tabela,
                    text=val or "—",
                    font=ctk.CTkFont(size=12),
                    text_color=cor_status if c == 2 else C["text"],
                    fg_color=bg,
                    anchor="w",
                )
                lbl.grid(row=row_num, column=c, sticky="ew",
                         padx=(12 if c == 0 else 4), pady=2)
                widgets.append(lbl)

            self._linhas.append(widgets)

        self._log(f"Encontrado(s): {len(users)} para '{query}'")

    def _reativar_suspensos(self):
        suspensos = [u for u in self._dados if u["suspended"]]
        if not suspensos:
            self._log("Nenhuma conta suspensa nos resultados.", "aviso")
            return
        svc = self._get_service()
        if not svc:
            return

        def run():
            for u in suspensos:
                res = api.unsuspend_user(svc, u["email"])
                if res.get("ok"):
                    self.after(0, lambda e=u["email"]: self._log(f"Reativado: {e}"))
                else:
                    self.after(0, lambda e=u["email"], r=res: self._log(
                        f"Erro ao reativar {e}: {r.get('erro')}", "erro"))
            self.after(200, self._buscar)

        threading.Thread(target=run, daemon=True).start()
