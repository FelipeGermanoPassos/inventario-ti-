"""Inventário TI — app desktop com um botão."""
from __future__ import annotations

import threading
import tkinter as tk
from tkinter import ttk, messagebox

from collector import collect
from config import APP_NAME, APP_VERSION
from sender import SendError, send


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(APP_NAME)
        self.geometry("460x260")
        self.resizable(False, False)

        frame = ttk.Frame(self, padding=24)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text=APP_NAME, font=("", 18, "bold")).pack(pady=(0, 8))
        ttk.Label(
            frame,
            text=(
                "Clique no botão abaixo para enviar as informações\n"
                "do seu computador para o inventário da empresa."
            ),
            justify="center",
        ).pack(pady=(0, 16))

        self.button = ttk.Button(
            frame, text="Mapear meu equipamento", command=self._on_click
        )
        self.button.pack(pady=4, ipadx=8, ipady=4)

        self.progress = ttk.Progressbar(frame, mode="indeterminate", length=320)

        self.status = ttk.Label(frame, text="", foreground="#555")
        self.status.pack(pady=(16, 0))

        ttk.Label(
            frame, text=f"v{APP_VERSION}", foreground="#999", font=("", 10)
        ).pack(side="bottom", anchor="e", pady=(8, 0))

    def _set_status(self, text: str, color: str = "#555") -> None:
        self.status.config(text=text, foreground=color)

    def _start_loading(self, text: str) -> None:
        self.button.config(state="disabled")
        self.progress.pack(pady=(12, 0))
        self.progress.start(10)
        self._set_status(text)

    def _stop_loading(self) -> None:
        self.progress.stop()
        self.progress.pack_forget()
        self.button.config(state="normal")

    def _on_click(self) -> None:
        self._start_loading("Coletando informações do computador…")
        threading.Thread(target=self._run_job, daemon=True).start()

    def _run_job(self) -> None:
        try:
            data = collect()
            self.after(0, lambda: self._set_status("Enviando ao servidor…"))
            send(data)
        except SendError as e:
            self.after(0, lambda: self._on_error(str(e)))
            return
        except Exception as e:
            self.after(0, lambda: self._on_error(f"Erro inesperado: {e}"))
            return
        self.after(0, self._on_success)

    def _on_success(self) -> None:
        self._stop_loading()
        self._set_status("✓ Enviado com sucesso. Pode fechar.", "#1a7f37")
        self.button.config(text="Enviado", state="disabled")
        messagebox.showinfo(
            APP_NAME,
            "Informações enviadas com sucesso.\nObrigado!",
        )

    def _on_error(self, msg: str) -> None:
        self._stop_loading()
        self._set_status("✗ Falha no envio", "#cf222e")
        messagebox.showerror(APP_NAME, f"Não foi possível enviar:\n\n{msg}")


def main() -> None:
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
