"""Aba Usuarios Excluidos / Restauracao."""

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
    "row_a":  "#161b22",
    "row_b":  "#1c2128",
}

COLS      = ["", "E-mail", "Data Exclusao", "Dias", "Status"]
COL_W     = [30, 260, 150, 60, 200]
COL_ALIGN = ["center", "w", "w", "center", "w"]


def _heading(parent, text):
    ctk.CTkLabel(parent, text=text,
                 font=ctk.CTkFont(size=20, weight="bold"),
                 text_color=C["text"]).pack(anchor="w", padx=24, pady=(24, 4))

def _subtext(parent, text):
    ctk.CTkLabel(parent, text=text,
                 font=ctk.CTkFont(size=12),
                 text_color=C["muted"]).pack(anchor="w", padx=24, pady=(0, 16))


class TabExcluidos(ctk.CTkFrame):
    def __init__(self, master, get_service, log_fn, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._get_service = get_service
        self._log = log_fn
        self._resultados: list[dict] = []
        self._checks: list[ctk.BooleanVar] = []
        self._row_widgets: list[list] = []
        self._build()

    def _build(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        _heading(self, "Usuarios Excluidos")
        _subtext(self, "Consulte e restaure usuarios excluidos (janela de 20 dias).")

        # Barra de busca
        bar = ctk.CTkFrame(self, fg_color=C["card"], corner_radius=10)
        bar.grid(row=1, column=0, sticky="ew", padx=24, pady=(0, 12))
        bar.columnconfigure(1, weight=1)

        ctk.CTkLabel(bar, text="E-mails a consultar:",
                     font=ctk.CTkFont(size=12), text_color=C["muted"]).grid(
            row=0, column=0, sticky="w", padx=16, pady=14)

        self._txt_emails = ctk.CTkTextbox(
            bar, height=68,
            font=ctk.CTkFont(family="Courier", size=12),
            fg_color=C["input"], text_color=C["text"], border_width=0,
        )
        self._txt_emails.grid(row=0, column=1, sticky="ew", padx=(0, 8), pady=10)

        btn_col = ctk.CTkFrame(bar, fg_color="transparent")
        btn_col.grid(row=0, column=2, padx=(0, 16))

        self._btn_consultar = ctk.CTkButton(
            btn_col, text="Consultar", width=130, height=34,
            font=ctk.CTkFont(size=13),
            command=self._consultar,
        )
        self._btn_consultar.pack(pady=(0, 6))

        self._btn_restaurar = ctk.CTkButton(
            btn_col, text="Restaurar Marcados", width=150, height=34,
            fg_color=C["green"], hover_color="#238636",
            font=ctk.CTkFont(size=13),
            command=self._restaurar,
        )
        self._btn_restaurar.pack()

        # Tabela
        self._tabela = ctk.CTkScrollableFrame(
            self, fg_color=C["card"], corner_radius=10,
            scrollbar_button_color=C["border"],
        )
        self._tabela.grid(row=2, column=0, sticky="nsew", padx=24, pady=(0, 16))

        for c, (h, w, anc) in enumerate(zip(COLS, COL_W, COL_ALIGN)):
            self._tabela.columnconfigure(c, minsize=w, weight=1 if c == 1 else 0)
            ctk.CTkLabel(
                self._tabela, text=h,
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color=C["muted"], anchor=anc,
            ).grid(row=0, column=c, sticky="ew", padx=(12 if c == 0 else 4), pady=(10, 6))

        ctk.CTkFrame(self._tabela, height=1, fg_color=C["border"]).grid(
            row=1, column=0, columnspan=len(COLS), sticky="ew", padx=8)

        self._lbl_placeholder = ctk.CTkLabel(
            self._tabela, text="Informe e-mails e clique em Consultar.",
            text_color=C["muted"], font=ctk.CTkFont(size=13),
        )
        self._lbl_placeholder.grid(row=2, column=0, columnspan=len(COLS), pady=40)

    def _get_emails(self):
        return [e.strip() for e in self._txt_emails.get("1.0", "end").splitlines() if e.strip()]

    def _limpar_tabela(self):
        for ws in self._row_widgets:
            for w in ws:
                w.destroy()
        self._row_widgets.clear()
        self._checks.clear()
        self._resultados.clear()

    def _consultar(self):
        emails = self._get_emails()
        if not emails:
            return
        svc = self._get_service()
        if not svc:
            return

        self._limpar_tabela()
        self._lbl_placeholder.configure(text="Buscando...")
        self._lbl_placeholder.grid()
        self._btn_consultar.configure(state="disabled", text="Buscando...")

        def run():
            try:
                todos = api.list_deleted_users(svc)
                resultados = []
                for email in emails:
                    match = next(
                        (u for u in todos if u["email"].lower() == email.lower()), None
                    )
                    if not match:
                        resultados.append({"email": email, "encontrado": False})
                        continue
                    dias = api.days_since_deletion(match["deletionTime"])
                    resultados.append({
                        "email": email,
                        "encontrado": True,
                        "deletionTime": match["deletionTime"],
                        "dias": dias,
                        "restauravel": dias <= 20,
                        "id": match["id"],
                    })
                self.after(0, lambda: self._mostrar(resultados))
            except Exception as e:
                self.after(0, lambda: self._lbl_placeholder.configure(text=f"Erro: {e}"))
                self.after(0, lambda: self._log(str(e), "erro"))
            finally:
                self.after(0, lambda: self._btn_consultar.configure(state="normal", text="Consultar"))

        threading.Thread(target=run, daemon=True).start()

    def _mostrar(self, resultados: list[dict]):
        self._resultados = resultados
        self._lbl_placeholder.grid_remove()

        for i, r in enumerate(resultados):
            bg = C["row_a"] if i % 2 == 0 else C["row_b"]
            row = i + 2
            ws = []

            var = ctk.BooleanVar(value=r.get("restauravel", False))
            self._checks.append(var)

            cb = ctk.CTkCheckBox(
                self._tabela, text="", variable=var, width=20,
                state="normal" if r.get("restauravel") else "disabled",
                fg_color=bg,
            )
            cb.grid(row=row, column=0, padx=12, pady=2)
            ws.append(cb)

            email_lbl = ctk.CTkLabel(self._tabela, text=r["email"],
                                     fg_color=bg, anchor="w",
                                     font=ctk.CTkFont(size=12), text_color=C["text"])
            email_lbl.grid(row=row, column=1, sticky="ew", padx=4, pady=2)
            ws.append(email_lbl)

            if not r["encontrado"]:
                sl = ctk.CTkLabel(self._tabela, text="Nao encontrado como excluido",
                                  fg_color=bg, anchor="w",
                                  font=ctk.CTkFont(size=12), text_color=C["muted"])
                sl.grid(row=row, column=2, columnspan=3, sticky="ew", padx=4, pady=2)
                ws.append(sl)
                self._row_widgets.append(ws)
                continue

            data_fmt = api._fmt_dt(r["deletionTime"])
            dl = ctk.CTkLabel(self._tabela, text=data_fmt, fg_color=bg, anchor="w",
                              font=ctk.CTkFont(size=12), text_color=C["text"])
            dl.grid(row=row, column=2, sticky="ew", padx=4, pady=2)
            ws.append(dl)

            dia_l = ctk.CTkLabel(self._tabela, text=f"{r['dias']}d",
                                 fg_color=bg, anchor="center",
                                 font=ctk.CTkFont(size=12),
                                 text_color=C["yellow"] if r["dias"] > 15 else C["text"])
            dia_l.grid(row=row, column=3, padx=4, pady=2)
            ws.append(dia_l)

            cor_status = C["green"] if r["restauravel"] else C["red"]
            txt_status = "Restauravel" if r["restauravel"] else "Prazo expirado"
            sl = ctk.CTkLabel(self._tabela, text=txt_status, fg_color=bg, anchor="w",
                              font=ctk.CTkFont(size=12), text_color=cor_status)
            sl.grid(row=row, column=4, sticky="ew", padx=4, pady=2)
            ws.append(sl)

            self._row_widgets.append(ws)

        self._log(f"Consultados: {len(resultados)} e-mails")

    def _restaurar(self):
        svc = self._get_service()
        if not svc:
            return

        para_restaurar = [
            r for r, v in zip(self._resultados, self._checks)
            if v.get() and r.get("restauravel") and r.get("id")
        ]
        if not para_restaurar:
            self._log("Nenhum usuario marcado para restaurar.", "aviso")
            return

        self._btn_restaurar.configure(state="disabled", text="Restaurando...")

        def run():
            for r in para_restaurar:
                res = api.undelete_user(svc, r["id"])
                if res.get("ok"):
                    self.after(0, lambda e=r["email"]: self._log(f"Restaurado: {e}"))
                else:
                    err = res.get("erro", "?")
                    self.after(0, lambda e=r["email"], er=err: self._log(f"Erro restaurar {e}: {er}", "erro"))

            self.after(0, lambda: self._btn_restaurar.configure(state="normal", text="Restaurar Marcados"))
            self.after(200, self._consultar)

        threading.Thread(target=run, daemon=True).start()
