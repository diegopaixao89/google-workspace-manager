"""Gerenciador Google Workspace — aplicacao desktop nativa.

Layout: sidebar (240px) | conteudo | log strip (80px)
"""

import threading
from datetime import datetime

import customtkinter as ctk

import auth
from config import WINDOW_TITLE, WINDOW_SIZE
from ui.tab_consulta import TabConsulta
from ui.tab_criacao import TabCriacao
from ui.tab_desativacao import TabDesativacao
from ui.tab_excluidos import TabExcluidos
from ui.tab_grupos import TabGrupos
from ui.tab_reset import TabReset

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# Paleta de cores
C = {
    "sidebar":      "#161b22",
    "sidebar_item": "#21262d",
    "active":       "#1f6aa5",
    "active_hover": "#1a5c94",
    "hover":        "#30363d",
    "content":      "#0d1117",
    "card":         "#161b22",
    "border":       "#30363d",
    "green":        "#2ea043",
    "red":          "#da3633",
    "text":         "#e6edf3",
    "muted":        "#8b949e",
    "log_bg":       "#0d1117",
}

NAV_ITEMS = [
    ("Consulta",          "consulta"),
    ("Criacao de Acesso", "criacao"),
    ("Desativar/Reativar","desativacao"),
    ("Reset de Senha",    "reset"),
    ("Grupos de E-mail",  "grupos"),
    ("Usuarios Excluidos","excluidos"),
]


class NavButton(ctk.CTkButton):
    def __init__(self, master, label, key, on_click, **kwargs):
        super().__init__(
            master,
            text=f"  {label}",
            anchor="w",
            height=38,
            corner_radius=6,
            fg_color="transparent",
            hover_color=C["hover"],
            text_color=C["muted"],
            font=ctk.CTkFont(size=13),
            command=lambda: on_click(key),
            **kwargs,
        )
        self._key = key

    def set_active(self, active: bool):
        if active:
            self.configure(
                fg_color=C["active"],
                hover_color=C["active_hover"],
                text_color=C["text"],
                font=ctk.CTkFont(size=13, weight="bold"),
            )
        else:
            self.configure(
                fg_color="transparent",
                hover_color=C["hover"],
                text_color=C["muted"],
                font=ctk.CTkFont(size=13, weight="normal"),
            )


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title(WINDOW_TITLE)
        self.geometry(WINDOW_SIZE)
        self.minsize(960, 640)
        self.configure(fg_color=C["content"])

        try:
            self._paineis = auth.carregar_paineis()
        except Exception as e:
            self._mostrar_erro_fatal(f"Erro ao carregar credenciais:\n{e}")
            return

        self._painel_atual: auth.PainelAuth = self._paineis[0]
        self._nav_buttons: dict[str, NavButton] = {}
        self._pages: dict[str, ctk.CTkFrame] = {}
        self._pagina_ativa = ""

        self._build_layout()
        self._navegar("consulta")
        self._testar_conexao()

    # ─────────────────────────────────────────────────────
    #  BUILD
    # ─────────────────────────────────────────────────────

    def _build_layout(self):
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)
        self.rowconfigure(1, weight=0)

        self._build_sidebar()
        self._build_content()
        self._build_log()

    def _build_sidebar(self):
        sb = ctk.CTkFrame(self, width=240, corner_radius=0, fg_color=C["sidebar"])
        sb.grid(row=0, column=0, sticky="nsew")
        sb.grid_propagate(False)
        sb.columnconfigure(0, weight=1)

        # Logo / titulo
        header = ctk.CTkFrame(sb, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=12, pady=(20, 16))

        ctk.CTkLabel(
            header,
            text="Google Workspace",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=C["text"],
        ).pack(anchor="w")
        ctk.CTkLabel(
            header,
            text="Gerenciador",
            font=ctk.CTkFont(size=12),
            text_color=C["muted"],
        ).pack(anchor="w")

        # Separador
        ctk.CTkFrame(sb, height=1, fg_color=C["border"]).grid(
            row=1, column=0, sticky="ew", padx=12, pady=(0, 12)
        )

        # Painel selector
        panel_frame = ctk.CTkFrame(sb, fg_color=C["sidebar_item"], corner_radius=8)
        panel_frame.grid(row=2, column=0, sticky="ew", padx=12, pady=(0, 4))
        panel_frame.columnconfigure(0, weight=1)

        ctk.CTkLabel(
            panel_frame, text="Painel ativo",
            font=ctk.CTkFont(size=11), text_color=C["muted"]
        ).grid(row=0, column=0, sticky="w", padx=10, pady=(8, 2))

        self._ddl_painel = ctk.CTkOptionMenu(
            panel_frame,
            values=[p.nome for p in self._paineis],
            command=self._trocar_painel,
            fg_color=C["hover"],
            button_color=C["active"],
            button_hover_color=C["active_hover"],
            text_color=C["text"],
            font=ctk.CTkFont(size=12),
            height=32,
        )
        self._ddl_painel.set(self._painel_atual.nome)
        self._ddl_painel.grid(row=1, column=0, sticky="ew", padx=8, pady=(0, 4))

        self._lbl_conexao = ctk.CTkLabel(
            panel_frame,
            text="● Conectando...",
            font=ctk.CTkFont(size=11),
            text_color=C["muted"],
        )
        self._lbl_conexao.grid(row=2, column=0, sticky="w", padx=10, pady=(2, 8))

        # Separador
        ctk.CTkFrame(sb, height=1, fg_color=C["border"]).grid(
            row=3, column=0, sticky="ew", padx=12, pady=12
        )

        # Nav items
        nav_frame = ctk.CTkFrame(sb, fg_color="transparent")
        nav_frame.grid(row=4, column=0, sticky="ew", padx=8)
        nav_frame.columnconfigure(0, weight=1)

        ctk.CTkLabel(
            nav_frame, text="  NAVEGACAO",
            font=ctk.CTkFont(size=10), text_color=C["muted"]
        ).grid(row=0, column=0, sticky="w", pady=(0, 4))

        for i, (label, key) in enumerate(NAV_ITEMS):
            btn = NavButton(nav_frame, label, key, self._navegar)
            btn.grid(row=i + 1, column=0, sticky="ew", pady=2)
            self._nav_buttons[key] = btn

        # Aviso de permissoes (parte inferior)
        self._frame_aviso_perm = ctk.CTkFrame(sb, fg_color=C["sidebar_item"], corner_radius=8)
        self._frame_aviso_perm.grid(row=5, column=0, sticky="sew", padx=12, pady=12)
        sb.rowconfigure(5, weight=1)
        self._lbl_aviso_perm = ctk.CTkLabel(
            self._frame_aviso_perm,
            text="",
            font=ctk.CTkFont(size=10),
            text_color=C["muted"],
            wraplength=200,
            justify="left",
        )
        self._lbl_aviso_perm.pack(padx=8, pady=8)

    def _build_content(self):
        self._content_frame = ctk.CTkFrame(
            self, corner_radius=0, fg_color=C["content"]
        )
        self._content_frame.grid(row=0, column=1, sticky="nsew")
        self._content_frame.columnconfigure(0, weight=1)
        self._content_frame.rowconfigure(0, weight=1)

        svc = self._get_service
        svc_ext = self._get_service_ext
        log = self._log

        pages = {
            "consulta":   TabConsulta(self._content_frame,   get_service=svc, log_fn=log),
            "criacao":    TabCriacao(self._content_frame,    get_service=svc_ext, get_service_user=svc, log_fn=log),
            "desativacao":TabDesativacao(self._content_frame,get_service=svc, log_fn=log),
            "reset":      TabReset(self._content_frame,      get_service=svc, log_fn=log),
            "grupos":     TabGrupos(self._content_frame,     get_service=svc_ext, log_fn=log),
            "excluidos":  TabExcluidos(self._content_frame,  get_service=svc, log_fn=log),
        }

        for key, frame in pages.items():
            frame.grid(row=0, column=0, sticky="nsew")
            self._pages[key] = frame

    def _build_log(self):
        log_bar = ctk.CTkFrame(
            self, height=82, corner_radius=0,
            fg_color=C["sidebar"], border_width=0
        )
        log_bar.grid(row=1, column=0, columnspan=2, sticky="ew")
        log_bar.columnconfigure(0, weight=1)
        log_bar.grid_propagate(False)

        ctk.CTkLabel(
            log_bar, text="LOG",
            font=ctk.CTkFont(size=10, weight="bold"),
            text_color=C["muted"],
        ).grid(row=0, column=0, sticky="w", padx=12, pady=(6, 0))

        self._txt_log = ctk.CTkTextbox(
            log_bar, height=52, state="disabled",
            font=ctk.CTkFont(family="Courier", size=11),
            fg_color=C["log_bg"],
            text_color=C["muted"],
            border_width=0,
        )
        self._txt_log.grid(row=1, column=0, sticky="ew", padx=8, pady=(0, 6))

    # ─────────────────────────────────────────────────────
    #  NAVEGACAO
    # ─────────────────────────────────────────────────────

    def _navegar(self, key: str):
        for k, btn in self._nav_buttons.items():
            btn.set_active(k == key)

        if self._pagina_ativa and self._pagina_ativa in self._pages:
            self._pages[self._pagina_ativa].grid_remove()

        self._pages[key].grid()
        self._pagina_ativa = key

        # callbacks de aba
        page = self._pages[key]
        if hasattr(page, "on_show"):
            page.on_show()

    # ─────────────────────────────────────────────────────
    #  SERVICE
    # ─────────────────────────────────────────────────────

    def _get_service(self):
        try:
            return self._painel_atual.service
        except Exception as e:
            self._log(f"Erro ao obter service: {e}", "erro")
            return None

    def _get_service_ext(self):
        svc = self._painel_atual.service_ext
        if svc is None and self._painel_atual._ext_tried:
            self._log(
                "Scopes de grupos/OUs nao configurados. Adicione na delegacao de dominio.",
                "aviso",
            )
        return svc

    def _trocar_painel(self, nome: str):
        painel = next((p for p in self._paineis if p.nome == nome), None)
        if not painel:
            return
        self._painel_atual = painel
        self._log(f"Painel alterado: {nome}")
        # Reseta caches de abas
        for key in ("criacao", "grupos"):
            page = self._pages.get(key)
            if page and hasattr(page, "_reset_cache"):
                page._reset_cache()
        self._testar_conexao()

    def _testar_conexao(self):
        self._lbl_conexao.configure(text="● Conectando...", text_color=C["muted"])
        self._lbl_aviso_perm.configure(text="")

        def run():
            ok = self._painel_atual.testar_conexao()
            ext_ok = self._painel_atual._ext_available  # testa em background
            # (service_ext ja foi chamado no testar_conexao indiretamente — nao, precisa chamar)
            if not self._painel_atual._ext_tried:
                self._painel_atual.service_ext  # dispara a verificacao

            def update():
                if ok:
                    self._lbl_conexao.configure(
                        text="● Conectado", text_color=C["green"]
                    )
                    self._log(
                        f"Conectado: {self._painel_atual.nome} ({self._painel_atual.admin_email})"
                    )
                else:
                    self._lbl_conexao.configure(
                        text="● Falha na conexao", text_color=C["red"]
                    )
                    self._log(f"Falha: {self._painel_atual.nome}", "erro")

                if not self._painel_atual._ext_available:
                    self._lbl_aviso_perm.configure(
                        text="Grupos e OUs indisponiveis.\nAdicione scopes na delegacao de dominio.",
                        text_color=C["muted"],
                    )

            self.after(0, update)

        threading.Thread(target=run, daemon=True).start()

    # ─────────────────────────────────────────────────────
    #  LOG
    # ─────────────────────────────────────────────────────

    def _log(self, mensagem: str, nivel: str = "ok"):
        hora = datetime.now().strftime("%H:%M:%S")
        prefixo = {"ok": "OK  ", "erro": "ERR ", "aviso": "WARN"}.get(nivel, "    ")
        linha = f"{hora}  {prefixo}  {mensagem}"

        def update():
            self._txt_log.configure(state="normal")
            self._txt_log.insert("end", linha + "\n")
            self._txt_log.see("end")
            self._txt_log.configure(state="disabled")

        try:
            self.after(0, update)
        except Exception:
            pass

    def _mostrar_erro_fatal(self, msg: str):
        ctk.CTkLabel(
            self, text=msg, text_color=C["red"],
            font=ctk.CTkFont(size=14),
        ).pack(expand=True)


if __name__ == "__main__":
    App().mainloop()
