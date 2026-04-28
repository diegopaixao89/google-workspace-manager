"""Aba Reset de Senha."""

import threading
import customtkinter as ctk
import api
from config import SENHAS

C = {
    "card":  "#161b22",
    "border":"#30363d",
    "green": "#2ea043",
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


class TabReset(ctk.CTkFrame):
    def __init__(self, master, get_service, log_fn, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._get_service = get_service
        self._log = log_fn
        self._build()

    def _build(self):
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(2, weight=1)

        _heading(self, "Reset de Senha")
        _subtext(self, "Redefine a senha dos usuarios listados abaixo.")

        # Opcoes
        opts = ctk.CTkFrame(self, fg_color=C["card"], corner_radius=10)
        opts.grid(row=1, column=0, columnspan=2, sticky="ew", padx=24, pady=(0, 12))

        inner = ctk.CTkFrame(opts, fg_color="transparent")
        inner.pack(padx=16, pady=14, anchor="w")

        ctk.CTkLabel(inner, text="Senha:", font=ctk.CTkFont(size=13),
                     text_color=C["muted"]).grid(row=0, column=0, sticky="w", padx=(0, 12))

        self._senha_var = ctk.StringVar(value=SENHAS["PADRAO"])
        self._ddl_senha = ctk.CTkOptionMenu(
            inner,
            values=[SENHAS["PADRAO"], SENHAS["ALUNO"], "Outra..."],
            variable=self._senha_var,
            command=self._on_senha,
            width=200, height=34,
            fg_color="#21262d",
            button_color="#1f6aa5",
            font=ctk.CTkFont(size=13),
        )
        self._ddl_senha.grid(row=0, column=1, padx=(0, 12))

        self._entry_outra = ctk.CTkEntry(
            inner, placeholder_text="Digite a senha",
            width=180, height=34,
            fg_color=C["input"], border_color=C["border"],
            font=ctk.CTkFont(size=13),
        )
        self._entry_outra.grid(row=0, column=2, padx=(0, 24))
        self._entry_outra.grid_remove()

        self._alterar_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            inner, text="Alterar no 1º acesso",
            variable=self._alterar_var,
            font=ctk.CTkFont(size=13),
        ).grid(row=0, column=3, padx=(0, 24))

        self._btn_reset = ctk.CTkButton(
            inner, text="Resetar Senhas", width=150, height=34,
            font=ctk.CTkFont(size=13),
            command=self._executar,
        )
        self._btn_reset.grid(row=0, column=4, padx=(0, 8))

        ctk.CTkButton(
            inner, text="Limpar", width=90, height=34,
            fg_color="#30363d", hover_color="#21262d",
            font=ctk.CTkFont(size=13),
            command=self._limpar,
        ).grid(row=0, column=5)

        # Entrada e resultado
        card_in = ctk.CTkFrame(self, fg_color=C["card"], corner_radius=10)
        card_in.grid(row=2, column=0, sticky="nsew", padx=(24, 8), pady=(0, 16))
        card_in.columnconfigure(0, weight=1)
        card_in.rowconfigure(1, weight=1)

        ctk.CTkLabel(card_in, text="E-MAILS",
                     font=ctk.CTkFont(size=11, weight="bold"),
                     text_color=C["muted"]).grid(row=0, column=0, sticky="w", padx=16, pady=(14, 6))
        self._txt_emails = ctk.CTkTextbox(
            card_in, font=ctk.CTkFont(family="Courier", size=13),
            fg_color=C["input"], text_color=C["text"], border_width=0,
        )
        self._txt_emails.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))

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
            fg_color=C["input"], text_color=C["text"], border_width=0,
        )
        self._txt_result.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))

    def _on_senha(self, val):
        if val == "Outra...":
            self._entry_outra.grid()
        else:
            self._entry_outra.grid_remove()

    def _get_senha(self):
        v = self._senha_var.get()
        return self._entry_outra.get().strip() if v == "Outra..." else v

    def _get_emails(self):
        return [e.strip() for e in self._txt_emails.get("1.0", "end").splitlines() if e.strip()]

    def _result_append(self, text: str):
        self._txt_result.configure(state="normal")
        self._txt_result.insert("end", text + "\n")
        self._txt_result.see("end")
        self._txt_result.configure(state="disabled")

    def _limpar(self):
        self._txt_emails.delete("1.0", "end")
        self._txt_result.configure(state="normal")
        self._txt_result.delete("1.0", "end")
        self._txt_result.configure(state="disabled")

    def _executar(self):
        emails = self._get_emails()
        senha = self._get_senha()
        if not emails or not senha:
            self._log("Informe e-mails e senha.", "aviso")
            return
        svc = self._get_service()
        if not svc:
            return

        alterar = self._alterar_var.get()
        self._btn_reset.configure(state="disabled", text="Processando...")
        self._txt_result.configure(state="normal")
        self._txt_result.delete("1.0", "end")
        self._txt_result.configure(state="disabled")

        def run():
            for email in emails:
                res = api.reset_password(svc, email, senha, change_at_login=alterar)
                if res.get("ok"):
                    self.after(0, lambda e=email: self._result_append(f"OK               {e}"))
                    self.after(0, lambda e=email: self._log(f"Senha resetada: {e}"))
                else:
                    err = res.get("erro", "?")
                    self.after(0, lambda e=email, r=err: self._result_append(f"ERRO             {e}: {r}"))
                    self.after(0, lambda e=email, r=err: self._log(f"Erro reset {e}: {r}", "erro"))
            self.after(0, lambda: self._btn_reset.configure(state="normal", text="Resetar Senhas"))

        threading.Thread(target=run, daemon=True).start()
