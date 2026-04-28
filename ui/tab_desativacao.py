"""Aba Desativar / Reativar."""

import threading
import customtkinter as ctk
import api

C = {
    "card":  "#161b22",
    "border":"#30363d",
    "green": "#2ea043",
    "red":   "#da3633",
    "text":  "#e6edf3",
    "muted": "#8b949e",
    "input": "#0d1117",
}

def _heading(parent, text):
    ctk.CTkLabel(parent, text=text,
                 font=ctk.CTkFont(size=20, weight="bold"),
                 text_color=C["text"]).pack(anchor="w", padx=24, pady=(24, 4))

def _subtext(parent, text):
    ctk.CTkLabel(parent, text=text,
                 font=ctk.CTkFont(size=12),
                 text_color=C["muted"]).pack(anchor="w", padx=24, pady=(0, 16))


class TabDesativacao(ctk.CTkFrame):
    def __init__(self, master, get_service, log_fn, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._get_service = get_service
        self._log = log_fn
        self._build()

    def _build(self):
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(2, weight=1)

        _heading(self, "Desativar / Reativar Usuarios")
        _subtext(self, "Cole os e-mails abaixo (um por linha) e escolha a acao.")

        # Botoes de acao
        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.grid(row=1, column=0, columnspan=2, sticky="w", padx=24, pady=(0, 12))

        self._btn_desat = ctk.CTkButton(
            btn_row, text="Desativar", width=140, height=38,
            fg_color=C["red"], hover_color="#b91c1c",
            font=ctk.CTkFont(size=13),
            command=lambda: self._executar("desativar"),
        )
        self._btn_desat.pack(side="left", padx=(0, 8))

        self._btn_reat = ctk.CTkButton(
            btn_row, text="Reativar", width=140, height=38,
            fg_color=C["green"], hover_color="#238636",
            font=ctk.CTkFont(size=13),
            command=lambda: self._executar("reativar"),
        )
        self._btn_reat.pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            btn_row, text="Limpar", width=100, height=38,
            fg_color="#30363d", hover_color="#21262d",
            font=ctk.CTkFont(size=13),
            command=self._limpar,
        ).pack(side="left")

        # Painel esquerdo — entrada
        card_in = ctk.CTkFrame(self, fg_color=C["card"], corner_radius=10)
        card_in.grid(row=2, column=0, sticky="nsew", padx=(24, 8), pady=(0, 16))
        card_in.columnconfigure(0, weight=1)
        card_in.rowconfigure(1, weight=1)

        ctk.CTkLabel(card_in, text="E-MAILS",
                     font=ctk.CTkFont(size=11, weight="bold"),
                     text_color=C["muted"]).grid(row=0, column=0, sticky="w", padx=16, pady=(14, 6))

        self._txt_emails = ctk.CTkTextbox(
            card_in, font=ctk.CTkFont(family="Courier", size=13),
            fg_color=C["input"], text_color=C["text"],
            border_width=0,
        )
        self._txt_emails.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))

        # Painel direito — resultado
        card_out = ctk.CTkFrame(self, fg_color=C["card"], corner_radius=10)
        card_out.grid(row=2, column=1, sticky="nsew", padx=(8, 24), pady=(0, 16))
        card_out.columnconfigure(0, weight=1)
        card_out.rowconfigure(1, weight=1)

        ctk.CTkLabel(card_out, text="RESULTADO",
                     font=ctk.CTkFont(size=11, weight="bold"),
                     text_color=C["muted"]).grid(row=0, column=0, sticky="w", padx=16, pady=(14, 6))

        self._txt_result = ctk.CTkTextbox(
            card_out, state="disabled",
            font=ctk.CTkFont(family="Courier", size=13),
            fg_color=C["input"], text_color=C["text"],
            border_width=0,
        )
        self._txt_result.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))

    def _get_emails(self):
        return [e.strip() for e in self._txt_emails.get("1.0", "end").splitlines() if e.strip()]

    def _limpar(self):
        self._txt_emails.delete("1.0", "end")
        self._result_clear()

    def _result_clear(self):
        self._txt_result.configure(state="normal")
        self._txt_result.delete("1.0", "end")
        self._txt_result.configure(state="disabled")

    def _result_append(self, text: str):
        self._txt_result.configure(state="normal")
        self._txt_result.insert("end", text + "\n")
        self._txt_result.see("end")
        self._txt_result.configure(state="disabled")

    def _executar(self, acao: str):
        emails = self._get_emails()
        if not emails:
            return
        svc = self._get_service()
        if not svc:
            return

        self._result_clear()
        self._btn_desat.configure(state="disabled")
        self._btn_reat.configure(state="disabled")

        def run():
            for email in emails:
                u = api.get_user(svc, email)
                if u is None:
                    self.after(0, lambda e=email: self._result_append(f"NAO ENCONTRADO   {e}"))
                    continue

                if acao == "desativar":
                    if u["suspended"]:
                        self.after(0, lambda e=email: self._result_append(f"JA SUSPENSO      {e}"))
                        continue
                    res = api.suspend_user(svc, email)
                    tag = "DESATIVADO"
                else:
                    if not u["suspended"]:
                        self.after(0, lambda e=email: self._result_append(f"JA ATIVO         {e}"))
                        continue
                    res = api.unsuspend_user(svc, email)
                    tag = "REATIVADO"

                if res.get("ok"):
                    self.after(0, lambda e=email, t=tag: self._result_append(f"{t:<16} {e}"))
                    self.after(0, lambda e=email, t=tag: self._log(f"{t}: {e}"))
                else:
                    err = res.get("erro", "?")
                    self.after(0, lambda e=email, r=err: self._result_append(f"ERRO             {e}: {r}"))
                    self.after(0, lambda e=email, r=err: self._log(f"Erro {e}: {r}", "erro"))

            self.after(0, lambda: self._btn_desat.configure(state="normal"))
            self.after(0, lambda: self._btn_reat.configure(state="normal"))

        threading.Thread(target=run, daemon=True).start()
