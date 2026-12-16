"""Native dark dashboard for SK Optimizer."""

from __future__ import annotations

import threading
import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox, ttk

from . import core, updater, panels, studio
from .version import VERSION

BG = "#0b1020"
SIDE = "#0e1528"
SURFACE = "#121b30"
SURFACE_2 = "#17233b"
LINE = "#23314d"
TEXT = "#edf2ff"
MUTED = "#8ea0bf"
PURPLE = "#8064ff"
PURPLE_HOVER = "#927dff"
GREEN = "#42d6a2"
YELLOW = "#f4bc55"
RED = "#f07183"
BLUE = "#64aaff"


class RoundedButton(tk.Canvas):
    def __init__(self, parent, text, command, *, primary=False, nav=False, compact=False):
        self.text = text
        self.command = command
        self.primary = primary
        self.nav = nav
        self.active = False
        self.hovered = False
        self.text_font = tkfont.Font(root=parent, family="Segoe UI", size=9,
                                     weight="bold" if primary or nav else "normal")
        horizontal = 26 if not compact else 20
        self.canvas_width = 184 if nav else max(80, self.text_font.measure(text) + horizontal)
        self.canvas_height = 38 if not compact else 32
        super().__init__(parent, width=self.canvas_width, height=self.canvas_height,
                         bg=parent.cget("bg"), highlightthickness=0, bd=0,
                         cursor="hand2", takefocus=True)
        self.bind("<Configure>", lambda _event: self._draw())
        self.bind("<Enter>", self._enter)
        self.bind("<Leave>", self._leave)
        self.bind("<Button-1>", self._click)
        self.bind("<Return>", self._click)
        self.bind("<space>", self._click)
        self.bind("<FocusIn>", self._draw)
        self.bind("<FocusOut>", self._draw)
        self._draw()

    def set_active(self, active: bool):
        self.active = active
        self._draw()

    def _enter(self, _event):
        self.hovered = True
        self._draw()

    def _leave(self, _event):
        self.hovered = False
        self._draw()

    def _click(self, _event=None):
        self.command()
        return "break"

    def _draw(self):
        if not self.winfo_exists():
            return
        self.delete("all")
        width = max(self.canvas_width, self.winfo_width())
        height = max(self.canvas_height, self.winfo_height())
        if self.nav:
            fill = SURFACE_2 if self.active or self.hovered else SIDE
            text_color = TEXT if self.active or self.hovered else MUTED
            border = "#433978" if self.active else fill
            anchor = "w"
            text_x = 15
        else:
            fill = (PURPLE_HOVER if self.hovered else PURPLE) if self.primary else (
                "#21304d" if self.hovered else SURFACE_2)
            text_color = "white" if self.primary else TEXT
            border = fill
            anchor = "center"
            text_x = width / 2
        radius = 9
        self._rounded_shape(1, 1, width - 1, height - 1, radius, border)
        if border != fill:
            self._rounded_shape(2, 2, width - 2, height - 2, radius - 1, fill)
        if self.focus_get() == self:
            self._rounded_shape(0, 0, width, height, radius + 1, "", PURPLE_HOVER)
        self.create_text(text_x, height / 2, text=self.text, fill=text_color,
                         font=self.text_font, anchor=anchor)

    def _rounded_shape(self, x1, y1, x2, y2, radius, fill, outline=None):
        options = {"fill": fill, "outline": outline or fill, "width": 1 if outline else 0}
        self.create_rectangle(x1 + radius, y1, x2 - radius, y2, **options)
        self.create_rectangle(x1, y1 + radius, x2, y2 - radius, **options)
        for x, y in ((x1, y1), (x2 - radius * 2, y1),
                     (x1, y2 - radius * 2), (x2 - radius * 2, y2 - radius * 2)):
            self.create_oval(x, y, x + radius * 2, y + radius * 2, **options)


class OptimizerApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title("SK Optimizer")
        root.geometry("1180x760")
        root.minsize(1020, 680)
        root.configure(bg=BG)
        root.option_add("*Font", ("Segoe UI", 10))
        self.snapshot = None
        self.tweaks = {}
        self.busy = False
        self.active_page = "Início"
        self.cleanup_rows = []
        self.plan_by_label = {}
        self.latest_update = None
        self._style()
        self._layout()
        self.navigate("Início")
        self.root.after(100, self.refresh_dashboard)
        self.root.after(8000, self._refresh_timer)

    def _style(self):
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("Treeview", background=SURFACE, fieldbackground=SURFACE,
                        foreground=TEXT, rowheight=30, borderwidth=0,
                        font=("Segoe UI", 9))
        style.map("Treeview", background=[("selected", "#352d62")],
                  foreground=[("selected", "#ffffff")])
        style.configure("Treeview.Heading", background=SURFACE_2, foreground=MUTED,
                        relief="flat", borderwidth=0, padding=(9, 8),
                        font=("Segoe UI", 9, "bold"))
        style.map("Treeview.Heading", background=[("active", SURFACE_2)])
        style.configure("Vertical.TScrollbar", background=SURFACE_2, troughcolor=SURFACE,
                        bordercolor=SURFACE, arrowcolor=MUTED)
        style.configure("Horizontal.TScrollbar", background=SURFACE_2, troughcolor=SURFACE,
                        bordercolor=SURFACE, arrowcolor=MUTED)
        style.configure("Optimizer.Horizontal.TProgressbar", troughcolor=SURFACE_2,
                        background=PURPLE, bordercolor=SURFACE_2, lightcolor=PURPLE,
                        darkcolor=PURPLE)
        style.configure("Plan.TCombobox", fieldbackground=SURFACE_2, background=SURFACE_2,
                        foreground=TEXT, arrowcolor=MUTED, bordercolor=LINE, padding=8)
        style.map("Plan.TCombobox", fieldbackground=[("readonly", SURFACE_2)],
                  foreground=[("readonly", TEXT)])

    def _layout(self):
        shell = tk.Frame(self.root, bg=BG)
        shell.pack(fill="both", expand=True)
        shell.grid_columnconfigure(1, weight=1)
        shell.grid_rowconfigure(0, weight=1)

        self.sidebar = tk.Frame(shell, bg=SIDE, width=218, padx=14, pady=18)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)

        brand = tk.Frame(self.sidebar, bg=SIDE)
        brand.pack(fill="x", padx=4, pady=(0, 28))
        tk.Label(brand, text="SK", bg=PURPLE, fg="white", font=("Segoe UI", 14, "bold"),
                 width=3, height=1).pack(side="left", padx=(0, 10))
        brand_text = tk.Frame(brand, bg=SIDE)
        brand_text.pack(side="left", fill="x")
        tk.Label(brand_text, text="SK Optimizer", bg=SIDE, fg=TEXT,
                 font=("Segoe UI", 12, "bold")).pack(anchor="w")
        tk.Label(brand_text, text=f"v{VERSION} · Windows", bg=SIDE, fg=MUTED,
                 font=("Segoe UI", 8)).pack(anchor="w", pady=(2, 0))

        tk.Label(self.sidebar, text="FERRAMENTAS", bg=SIDE, fg="#657797",
                 font=("Segoe UI", 8, "bold"), anchor="w").pack(fill="x", padx=8, pady=(0, 8))
        self.nav_buttons = {}
        for name, icon in (("Início", "⌂"), ("Diagnóstico", "◉"), ("Otimização", "✦"),
                           ("Perfis", "≡"), ("Comparar", "↔"), ("Programas", "▤"),
                           ("Atualizações", "↻"),
                           ("Inicialização", "↗"), ("Limpeza", "⌁"), ("Restauração", "⟲")):
            button = RoundedButton(self.sidebar, f"  {icon}    {name}",
                                   lambda page=name: self.navigate(page), nav=True)
            button.pack(fill="x", pady=2)
            self.nav_buttons[name] = button

        bottom = tk.Frame(self.sidebar, bg=SIDE)
        bottom.pack(side="bottom", fill="x")
        tk.Frame(bottom, bg=LINE, height=1).pack(fill="x", pady=(0, 12))
        self.sidebar_computer = tk.Label(bottom, text="Preparando diagnóstico…", bg=SIDE,
                                         fg=MUTED, justify="left", anchor="w",
                                         wraplength=178, font=("Segoe UI", 8))
        self.sidebar_computer.pack(fill="x", padx=8, pady=(0, 8))
        tk.Label(bottom, text="A exclusão de arquivos é permanente.",
                 bg=SIDE, fg="#7486a5", justify="left", anchor="w",
                 wraplength=178, font=("Segoe UI", 8)).pack(fill="x", padx=8)

        self.main = tk.Frame(shell, bg=BG, padx=28, pady=20)
        self.main.grid(row=0, column=1, sticky="nsew")
        self.main.grid_columnconfigure(0, weight=1)
        self.main.grid_rowconfigure(2, weight=1)
        self.topline = tk.Frame(self.main, bg=BG)
        self.topline.grid(row=0, column=0, sticky="ew")
        self.page_title = tk.Label(self.topline, text="Visão geral", bg=BG, fg=TEXT,
                                   font=("Segoe UI", 20, "bold"))
        self.page_title.pack(side="left")
        self.refresh_button = self._button(self.topline, "Atualizar dados", self.refresh_dashboard)
        self.refresh_button.pack(side="right")
        self.page_subtitle = tk.Label(self.main, text="", bg=BG, fg=MUTED,
                                      font=("Segoe UI", 9))
        self.page_subtitle.grid(row=1, column=0, sticky="w", pady=(5, 16))
        self.page_area = tk.Frame(self.main, bg=BG)
        self.page_area.grid(row=2, column=0, sticky="nsew")
        self.page_area.grid_columnconfigure(0, weight=1)
        self.page_area.grid_rowconfigure(0, weight=1)
        self.status_bar = tk.Frame(self.main, bg=BG)
        self.status_bar.grid(row=3, column=0, sticky="ew", pady=(10, 0))
        tk.Frame(self.status_bar, bg=LINE, height=1).pack(fill="x", pady=(0, 8))
        self.status_text = tk.Label(self.status_bar, text="Pronto", bg=BG, fg=MUTED,
                                    font=("Segoe UI", 8), anchor="w")
        self.status_text.pack(side="left")
        tk.Label(self.status_bar, text=f"v{VERSION} · Prévia para VM", bg=BG, fg="#7284a3",
                 font=("Segoe UI", 8)).pack(side="right")

    def _button(self, parent, text, command, primary=False, compact=False):
        return RoundedButton(parent, text, command, primary=primary, compact=compact)

    def _card(self, parent, padx=17, pady=15):
        return tk.Frame(parent, bg=SURFACE, padx=padx, pady=pady,
                        highlightthickness=1, highlightbackground=LINE)

    def _section_title(self, parent, title, subtitle=None):
        tk.Label(parent, text=title, bg=SURFACE, fg=TEXT,
                 font=("Segoe UI", 11, "bold"), anchor="w").pack(fill="x")
        if subtitle:
            tk.Label(parent, text=subtitle, bg=SURFACE, fg=MUTED,
                     font=("Segoe UI", 8), anchor="w", justify="left",
                     wraplength=600).pack(fill="x", pady=(5, 0))

    def _set_status(self, text: str, color=MUTED):
        if self.root.winfo_exists():
            self.status_text.config(text=text, fg=color)

    def _run_task(self, operation, success, failure=None, message="Processando…"):
        if self.busy:
            self._set_status("Aguarde a operação atual.", YELLOW)
            return
        self.busy = True
        self._set_status(message, BLUE)

        def worker():
            try:
                result = operation()
            except Exception as error:
                callback = lambda error=error: self._task_failed(error, failure)
            else:
                callback = lambda result=result: self._task_succeeded(result, success)
            try:
                self.root.after(0, callback)
            except tk.TclError:
                pass

        threading.Thread(target=worker, name="SKOptimizer-Worker", daemon=True).start()

    def _task_succeeded(self, result, callback):
        self.busy = False
        self._set_status("Concluído", GREEN)
        if callback:
            callback(result)

    def _task_failed(self, error, callback):
        self.busy = False
        detail = str(error) or "Falha desconhecida."
        if callback:
            callback(detail)
        else:
            self._set_status(detail, RED)
            messagebox.showerror("Não foi possível concluir", detail, parent=self.root)

    def _refresh_timer(self):
        if not self.root.winfo_exists():
            return
        if not self.busy and self.active_page == "Início":
            self.refresh_dashboard()
        self.root.after(8000, self._refresh_timer)

    def refresh_dashboard(self):
        def loaded(data):
            self.snapshot = data["snapshot"]
            self.tweaks = data["tweaks"]
            self.sidebar_computer.config(text=f"{self.snapshot['computer']}\n{self.snapshot['os']}")
            if self.active_page == "Início":
                self.navigate("Início", keep_status=True)
            elif self.active_page == "Otimização":
                self.navigate("Otimização", keep_status=True)
            elif self.active_page == "Restauração":
                self.navigate("Restauração", keep_status=True)

        def failed(error):
            self._set_status(error, RED)
            if self.snapshot is None:
                self.sidebar_computer.config(text="Não foi possível ler este Windows.")

        def collect():
            return {"snapshot": core.system_snapshot(), "tweaks": core.tweak_status()}

        self._run_task(collect, loaded, failed, "Lendo informações do computador…")

    def navigate(self, page: str, keep_status=False):
        self.active_page = page
        for name, button in self.nav_buttons.items():
            button.set_active(name == page)
        for child in self.page_area.winfo_children():
            child.destroy()
        for row in range(5):
            self.page_area.grid_rowconfigure(row, weight=int(row == 0))
        self.page_area.grid_columnconfigure(0, weight=1)
        configs = {
            "Perfis": ("Perfis", "Carregue um conjunto ou marque uma preferência por vez. Nada muda antes da confirmação.", lambda p: panels.profiles(self, p)),
            "Comparar": ("Antes e depois", "Medições locais • Variações pontuais não comprovam ganho de desempenho.", lambda p: panels.compare(self, p)),
            "Programas": ("Programas instalados", "Inventário dos aplicativos registrados pelo Windows.", lambda p: panels.inventory(self, p)),
            "Início": ("Visão geral", "Resumo do seu computador e das alterações feitas pelo SK Optimizer.", self._home_page),
            "Diagnóstico": ("Diagnóstico", "Verificações locais. Esta página só consulta o estado do Windows.", self._diagnostic_page),
            "Otimização": ("Otimização", "Ajustes opcionais para este usuário, com estado anterior salvo para restauração.", self._optimization_page),
            "Atualizações": ("Atualizações", "Confira a versão publicada e atualize este executável sem acumular downloads.", self._update_page),
            "Inicialização": ("Inicialização", "Veja os aplicativos configurados para abrir junto com o Windows.", self._startup_page),
            "Limpeza": ("Limpeza", "Revise os arquivos temporários antigos antes de excluir qualquer item.", self._cleanup_page),
            "Restauração": ("Restauração", "Reaplique os estados salvos antes das mudanças feitas pelo aplicativo.", self._restore_page),
        }
        title, subtitle, builder = configs[page]
        self.page_title.config(text=title)
        self.page_subtitle.config(text=subtitle)
        try:
            builder(self.page_area)
        except (OSError, ValueError, RuntimeError) as exc:
            for widget in self.page_area.winfo_children():
                widget.destroy()
            self._message_card(self.page_area, "Não foi possível abrir esta página", str(exc))
            self._set_status("Verifique os dados locais e tente novamente.", RED)
            return
        if not keep_status:
            self._set_status("Pronto")

    def _update_page(self, parent):
        card = self._card(parent, padx=22, pady=20)
        card.grid(row=0, column=0, sticky="new")
        self._section_title(card, "Atualização do SK Optimizer",
                            "O app consulta o release oficial e verifica o SHA-256 do executável antes de instalar.")
        tk.Label(card, text=f"Versão instalada: {VERSION}", bg=SURFACE, fg=TEXT,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(18, 4))
        packaged = updater.is_packaged()
        tk.Label(card, text=("Atualização integrada disponível para este .exe."
                             if packaged else "Executado pelo código-fonte; instalação automática funciona no .exe publicado."),
                 bg=SURFACE, fg=MUTED, font=("Segoe UI", 8), justify="left").pack(anchor="w")
        self.update_result = tk.Label(card, text="Verifique se há uma versão mais recente.",
                                      bg=SURFACE, fg=BLUE, font=("Segoe UI", 9),
                                      justify="left", wraplength=650)
        self.update_result.pack(anchor="w", pady=(13, 14))
        actions = tk.Frame(card, bg=SURFACE)
        actions.pack(anchor="w")
        self._button(actions, "Verificar atualizações", self._check_updates,
                     primary=True).pack(side="left")
        if packaged:
            self._button(actions, "Atualizar e reiniciar", self._install_update).pack(side="left", padx=(8, 0))
        if self.latest_update:
            self._show_update_result(self.latest_update)

    def _check_updates(self):
        self._run_task(updater.check_latest, self._show_update_result,
                       self._update_failed, "Consultando o release no GitHub…")

    def _show_update_result(self, result):
        self.latest_update = result
        if not hasattr(self, "update_result") or not self.update_result.winfo_exists():
            return
        if result["available"]:
            text = f"Nova versão disponível: {result['latest_version']} · {core.format_bytes(result['size'])}. Clique em Atualizar e reiniciar para substituir este executável."
            color = GREEN
        else:
            text = f"Você já está na versão mais recente ({VERSION})."
            color = GREEN
        self.update_result.config(text=text, fg=color)

    def _update_failed(self, detail):
        if hasattr(self, "update_result") and self.update_result.winfo_exists():
            self.update_result.config(text=detail, fg=RED)
        self._set_status(detail, RED)

    def _install_update(self):
        update = self.latest_update
        if not update or not update.get("available"):
            self._set_status("Verifique primeiro se há uma atualização disponível.", YELLOW)
            return
        if not messagebox.askyesno(
            "Atualizar o aplicativo",
            f"Baixar a versão {update['latest_version']}, validar o arquivo e substituir este .exe? O app será fechado e reaberto ao concluir.",
            parent=self.root,
        ):
            return

        def scheduled(message):
            self._set_status(message, GREEN)
            self.root.after(600, self.root.destroy)

        self._run_task(lambda: updater.download_and_schedule(update), scheduled,
                       self._update_failed, "Baixando e verificando o executável…")

    def _home_page(self, parent):
        if not self.snapshot:
            self._message_card(parent, "Lendo o estado do Windows…", "O painel atualiza em segundo plano.")
            return
        data = self.snapshot
        stats = tk.Frame(parent, bg=BG)
        stats.grid(row=0, column=0, sticky="ew")
        parent.grid_rowconfigure(1, weight=1)
        for col in range(4):
            stats.grid_columnconfigure(col, weight=1, uniform="stat")
        self._metric(stats, 0, "Processador", f"{data['cpu_percent']:.0f}%", "Uso no momento", PURPLE)
        self._metric(stats, 1, "Memória", f"{data['memory']['used_percent']}%",
                     f"{core.format_bytes(data['memory']['available_bytes'])} disponível", BLUE)
        self._metric(stats, 2, "Armazenamento", f"{data['disk']['used_percent']:.0f}%",
                     f"{core.format_bytes(data['disk']['free_bytes'])} livre", GREEN)
        self._metric(stats, 3, "Tempo ligado", core.uptime_label(data["uptime_seconds"]),
                     data["active_plan_name"], YELLOW, value_size=13)

        columns = tk.Frame(parent, bg=BG)
        columns.grid(row=1, column=0, sticky="nsew", pady=(16, 0))
        columns.grid_columnconfigure(0, weight=6)
        columns.grid_columnconfigure(1, weight=4)
        columns.grid_rowconfigure(0, weight=1)

        system = self._card(columns)
        system.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        self._section_title(system, "Estado do computador", data["computer"])
        self._key_value(system, "Sistema", f"{data['os']} · {data['version']}")
        self._key_value(system, "Plano de energia", data["active_plan_name"])
        self._key_value(system, "Memória instalada", core.format_bytes(data["memory"]["total_bytes"]))
        self._key_value(system, "Disco do sistema", f"{data['disk']['drive']} · {core.format_bytes(data['disk']['free_bytes'])} livres")
        self._key_value(system, "Ajustes rastreados", str(len(core.saved_changes())))
        tk.Label(system, text="Os indicadores são informativos; o SK Optimizer não promete FPS adicional.",
                 bg=SURFACE, fg=MUTED, font=("Segoe UI", 8), wraplength=540,
                 justify="left").pack(anchor="w", pady=(18, 0))

        quick = self._card(columns)
        quick.grid(row=0, column=1, sticky="nsew")
        self._section_title(quick, "Acesso rápido", "Escolha uma área para continuar.")
        for title, text, page, color in (
            ("Executar diagnóstico", "Confira memória e armazenamento.", "Diagnóstico", BLUE),
            ("Revisar otimizações", "Veja os ajustes que podem ser aplicados.", "Otimização", PURPLE),
            ("Analisar temporários", "Faça uma prévia antes de limpar.", "Limpeza", GREEN),
        ):
            row = tk.Frame(quick, bg=SURFACE)
            row.pack(fill="x", pady=(15, 0))
            tk.Label(row, text="●", bg=SURFACE, fg=color, font=("Segoe UI", 11)).pack(side="left", padx=(0, 8))
            words = tk.Frame(row, bg=SURFACE)
            words.pack(side="left", fill="x", expand=True)
            tk.Label(words, text=title, bg=SURFACE, fg=TEXT, font=("Segoe UI", 9, "bold")).pack(anchor="w")
            tk.Label(words, text=text, bg=SURFACE, fg=MUTED, font=("Segoe UI", 8)).pack(anchor="w", pady=(2, 0))
            tk.Button(row, text="Abrir  ›", command=lambda p=page: self.navigate(p), bg=SURFACE,
                      fg=PURPLE_HOVER, activebackground=SURFACE, activeforeground=TEXT,
                      relief="flat", bd=0, cursor="hand2", font=("Segoe UI", 8, "bold")).pack(side="right")

        activity = self._card(parent)
        activity.grid(row=2, column=0, sticky="ew", pady=(12, 0))
        self._section_title(activity, "Atividade recente")
        items = core.history(3)
        if not items:
            tk.Label(activity, text="Nenhuma alteração registrada ainda.", bg=SURFACE,
                     fg=MUTED, font=("Segoe UI", 8)).pack(anchor="w", pady=(10, 0))
        else:
            for item in items:
                tk.Label(activity, text=f"{item.get('time', '')}   ·   {item.get('action', '')}   ·   {item.get('title', '')}",
                         bg=SURFACE, fg=TEXT, font=("Segoe UI", 8), anchor="w").pack(fill="x", pady=(8, 0))

    def _metric(self, parent, column, title, value, detail, color, value_size=20):
        card = self._card(parent, padx=15, pady=12)
        card.grid(row=0, column=column, sticky="nsew", padx=(0 if column == 0 else 8, 0))
        tk.Label(card, text=title.upper(), bg=SURFACE, fg=MUTED,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w")
        tk.Label(card, text=value, bg=SURFACE, fg=TEXT,
                 font=("Segoe UI", value_size, "bold")).pack(anchor="w", pady=(5, 2))
        tk.Label(card, text=detail, bg=SURFACE, fg=color, font=("Segoe UI", 8),
                 anchor="w", wraplength=190).pack(anchor="w")

    def _key_value(self, parent, key, value):
        row = tk.Frame(parent, bg=SURFACE)
        row.pack(fill="x", pady=(13, 0))
        tk.Label(row, text=key, bg=SURFACE, fg=MUTED, font=("Segoe UI", 9)).pack(side="left")
        tk.Label(row, text=value, bg=SURFACE, fg=TEXT, font=("Segoe UI", 9, "bold"),
                 anchor="e", justify="right", wraplength=300).pack(side="right")

    def _message_card(self, parent, title, message):
        card = self._card(parent)
        card.grid(row=0, column=0, sticky="ew")
        self._section_title(card, title, message)

    def _diagnostic_page(self, parent):
        top = self._card(parent)
        top.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        self._section_title(top, "Verificações do sistema", "O diagnóstico é somente de leitura e não muda configurações.")
        self._button(top, "Verificar novamente", self._load_diagnostics, primary=True).pack(anchor="e", pady=(10, 0))
        self.diagnostic_list = self._card(parent)
        self.diagnostic_list.grid(row=1, column=0, sticky="nsew")
        parent.grid_rowconfigure(1, weight=1)
        if self.snapshot:
            self._render_diagnostics(core.diagnostics(self.snapshot))
        else:
            tk.Label(self.diagnostic_list, text="Aguardando dados do computador…", bg=SURFACE,
                     fg=MUTED).pack(anchor="w")

    def _load_diagnostics(self):
        self._run_task(lambda: core.diagnostics(), self._render_diagnostics,
                       message="Verificando o computador…")

    def _render_diagnostics(self, checks):
        if not hasattr(self, "diagnostic_list") or not self.diagnostic_list.winfo_exists():
            return
        for child in self.diagnostic_list.winfo_children():
            child.destroy()
        labels = {"ok": ("OK", GREEN), "attention": ("ATENÇÃO", YELLOW), "failed": ("FALHOU", RED)}
        for item in checks:
            label, color = labels[item["state"]]
            row = tk.Frame(self.diagnostic_list, bg=SURFACE)
            row.pack(fill="x", pady=8)
            tk.Label(row, text=label, bg=SURFACE, fg=color, width=10, anchor="w",
                     font=("Segoe UI", 8, "bold")).pack(side="left", anchor="n")
            detail = tk.Frame(row, bg=SURFACE)
            detail.pack(side="left", fill="x", expand=True)
            tk.Label(detail, text=item["title"], bg=SURFACE, fg=TEXT,
                     font=("Segoe UI", 9, "bold")).pack(anchor="w")
            tk.Label(detail, text=item["detail"], bg=SURFACE, fg=MUTED,
                     font=("Segoe UI", 8)).pack(anchor="w", pady=(3, 0))
            if item["action"]:
                tk.Label(detail, text=item["action"], bg=SURFACE, fg=YELLOW,
                         font=("Segoe UI", 8), justify="left", wraplength=650).pack(anchor="w", pady=(3, 0))

    def _optimization_page(self, parent):
        notice = tk.Frame(parent, bg="#25213f", padx=14, pady=11,
                          highlightthickness=1, highlightbackground="#41356e")
        notice.grid(row=0, column=0, sticky="ew", pady=(0, 13))
        tk.Label(notice, text="AJUSTES OPCIONAIS", bg="#25213f", fg="#c7baff",
                 font=("Segoe UI", 8, "bold")).pack(anchor="w")
        tk.Label(notice, text="Cada ajuste atua no usuário atual. O estado anterior é salvo para restauração.",
                 bg="#25213f", fg="#b5accf", font=("Segoe UI", 8)).pack(anchor="w", pady=(3, 0))

        grid = tk.Frame(parent, bg=BG)
        grid.grid(row=1, column=0, sticky="nsew")
        grid.grid_columnconfigure(0, weight=1, uniform="opt")
        grid.grid_columnconfigure(1, weight=1, uniform="opt")
        for index, key in enumerate(("game_mode", "transparency")):
            info = self.tweaks.get(key, core.TWEAKS[key])
            self._tweak_card(grid, index % 2, index // 2, key, info)

        power = self._card(parent)
        power.grid(row=2, column=0, sticky="ew", pady=(12, 0))
        self._section_title(power, "Plano de energia", "Selecione apenas um plano que já está instalado no Windows.")
        controls = tk.Frame(power, bg=SURFACE)
        controls.pack(fill="x", pady=(13, 0))
        self.plan_value = tk.StringVar()
        choices = []
        self.plan_by_label = {}
        if self.snapshot:
            for plan in self.snapshot["plans"]:
                label = plan["name"] + (" · atual" if plan["active"] else "")
                choices.append(label)
                self.plan_by_label[label] = plan["guid"]
                if plan["active"]:
                    self.plan_value.set(label)
        self.plan_combo = ttk.Combobox(controls, state="readonly", textvariable=self.plan_value,
                                       values=choices, style="Plan.TCombobox", width=38)
        self.plan_combo.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self._button(controls, "Aplicar plano", self._apply_power_plan, primary=True).pack(side="left")
        self._button(controls, "Restaurar anterior", self._restore_power_plan).pack(side="left", padx=(8, 0))

    def _tweak_card(self, parent, column, row, key, info):
        card = self._card(parent)
        card.grid(row=row, column=column, sticky="nsew", padx=(0, 8) if column == 0 else (4, 0), pady=(0, 10))
        applied = info.get("applied", False)
        heading = tk.Frame(card, bg=SURFACE)
        heading.pack(fill="x")
        tk.Label(heading, text=info["title"], bg=SURFACE, fg=TEXT,
                 font=("Segoe UI", 11, "bold")).pack(side="left")
        tk.Label(heading, text="APLICADO" if applied else "DISPONÍVEL", bg=SURFACE,
                 fg=GREEN if applied else MUTED, font=("Segoe UI", 7, "bold")).pack(side="right")
        tk.Label(card, text=info["description"], bg=SURFACE, fg=MUTED,
                 font=("Segoe UI", 8), justify="left", wraplength=370).pack(anchor="w", pady=(8, 12))
        buttons = tk.Frame(card, bg=SURFACE)
        buttons.pack(fill="x")
        if applied:
            self._button(buttons, "Restaurar", lambda k=key: self._restore_tweak(k)).pack(side="left")
        else:
            self._button(buttons, "Aplicar", lambda k=key: self._apply_tweak(k), primary=True).pack(side="left")

    def _apply_tweak(self, key):
        if not messagebox.askyesno("Confirmar preferência", core.TWEAKS[key]["description"] +
                                    "\n\nSalvar o estado anterior e aplicar agora?", default="no"):
            return
        self._run_task(lambda: core.apply_tweak(key), self._after_tweak, message="Salvando o estado e aplicando…")

    def _restore_tweak(self, key):
        self._run_task(lambda: core.restore_tweak(key), self._after_tweak, message="Restaurando valores…")

    def _after_tweak(self, message):
        self._set_status(message, GREEN)
        self.refresh_dashboard()

    def _apply_power_plan(self):
        guid = self.plan_by_label.get(self.plan_value.get())
        if not guid:
            self._set_status("Selecione um plano de energia.", YELLOW)
            return
        if self.snapshot and guid == self.snapshot["active_plan_guid"]:
            self._set_status("Esse plano já está ativo.", YELLOW)
            return
        previous = self.snapshot["active_plan_name"] if self.snapshot else "Atual"
        if not messagebox.askyesno("Trocar plano de energia", f"{previous} → {self.plan_value.get()}\n\nO plano anterior será salvo.", default="no"):
            return
        self._run_task(lambda: core.set_power_plan(guid), self._after_tweak,
                       message="Salvando o plano atual…")

    def _restore_power_plan(self):
        self._run_task(core.restore_power_plan, self._after_tweak, message="Restaurando o plano anterior…")

    def _startup_page(self, parent):
        card = self._card(parent)
        card.grid(row=0, column=0, sticky="nsew")
        card.grid_rowconfigure(1, weight=1)
        card.grid_columnconfigure(0, weight=1)
        top = tk.Frame(card, bg=SURFACE)
        top.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        top.grid_columnconfigure(0, weight=1)
        title = tk.Frame(top, bg=SURFACE)
        title.grid(row=0, column=0, sticky="ew")
        self._section_title(title, "Aplicativos na inicialização", "Itens do usuário podem ser desativados e reativados; entradas do computador são somente leitura.")
        self._button(top, "Atualizar lista", self._load_startup, compact=True).grid(row=0, column=1, sticky="ne", padx=(12, 0))
        columns = ("name", "scope", "state", "command")
        table = ttk.Treeview(card, columns=columns, show="headings", selectmode="browse")
        for name, title, width in (("name", "NOME", 190), ("scope", "LOCAL", 145),
                                   ("state", "ESTADO", 105), ("command", "COMANDO / CAMINHO", 500)):
            table.heading(name, text=title)
            table.column(name, width=width, minwidth=100, stretch=name == "command")
        scroll = ttk.Scrollbar(card, orient="vertical", command=table.yview)
        table.configure(yscrollcommand=scroll.set)
        table.grid(row=1, column=0, sticky="nsew")
        scroll.grid(row=1, column=1, sticky="ns")
        self.startup_table = table
        self.startup_rows = {}
        self.startup_source = []
        self.startup_query = tk.StringVar()
        self.startup_filter = tk.StringVar(value="Todos")
        actions = tk.Frame(card, bg=SURFACE)
        actions.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        self._button(actions, "Desativar selecionado", self._disable_startup, primary=True).pack(side="left")
        self._button(actions, "Reativar selecionado", self._restore_startup).pack(side="left", padx=(8, 0))
        ttk.Entry(actions, textvariable=self.startup_query, width=17).pack(side="left", padx=8)
        ttk.Combobox(actions, textvariable=self.startup_filter, width=14, state="readonly",
                     values=["Todos", "Editáveis", "Somente leitura", "Desativados"]).pack(side="left")
        for var in (self.startup_query, self.startup_filter):
            var.trace_add("write", lambda *_: self._render_startup(self.startup_source))
        self._load_startup()

    def _load_startup(self):
        self._run_task(core.startup_entries, self._render_startup,
                       message="Lendo locais de inicialização…")

    def _render_startup(self, entries):
        if not hasattr(self, "startup_table") or not self.startup_table.winfo_exists():
            return
        self.startup_source = entries
        mode = self.startup_filter.get()
        query = self.startup_query.get().casefold()
        entries = [e for e in entries if query in (e["name"] + " " + e["command"]).casefold()
                   and (mode == "Todos" or (mode == "Editáveis" and e.get("manageable"))
                        or (mode == "Somente leitura" and not e.get("manageable"))
                        or (mode == "Desativados" and not e.get("enabled", True)))]
        self.startup_table.delete(*self.startup_table.get_children())
        self.startup_rows = {}
        for index, entry in enumerate(entries):
            iid = str(index)
            self.startup_rows[iid] = entry
            state = "Ativado" if entry.get("enabled", True) else "Desativado"
            self.startup_table.insert("", "end", iid=iid,
                                      values=(entry["name"], entry["scope"], state, entry["command"]))
        self._set_status(f"{len(entries)} de {len(self.startup_source)} entradas · busque pelo nome ou comando", GREEN)

    def _selected_startup_entry(self):
        if not hasattr(self, "startup_table") or not self.startup_table.winfo_exists():
            return None
        selection = self.startup_table.selection()
        return self.startup_rows.get(selection[0]) if selection else None

    def _disable_startup(self):
        entry = self._selected_startup_entry()
        if not entry:
            self._set_status("Selecione um item da inicialização.", YELLOW)
            return
        if not entry.get("manageable"):
            self._set_status("Esse item é somente leitura; só altero entradas do usuário atual.", YELLOW)
            return
        if not entry.get("enabled", True):
            self._set_status("Esse item já está desativado. Use Reativar selecionado para restaurá-lo.", YELLOW)
            return
        if not messagebox.askyesno(
            "Desativar inicialização",
            f"Impedir que {entry['name']} inicie automaticamente para este usuário? O valor original será salvo para restauração.",
            parent=self.root,
        ):
            return
        self._run_task(lambda: core.disable_startup_entry(entry["id"]),
                       lambda message: self._startup_changed(message),
                       message="Salvando a entrada e desativando…")

    def _restore_startup(self):
        entry = self._selected_startup_entry()
        if not entry:
            self._set_status("Selecione um item da inicialização.", YELLOW)
            return
        if entry.get("enabled", True):
            self._set_status("Esse item já está ativado.", YELLOW)
            return
        self._run_task(lambda: core.restore_startup_entry(entry["id"]),
                       lambda message: self._startup_changed(message),
                       message="Reativando a entrada salva…")

    def _restore_saved_startup(self, entry_id):
        self._run_task(lambda: core.restore_startup_entry(entry_id),
                       lambda message: self._startup_changed(message),
                       message="Reativando a entrada salva…")

    def _startup_changed(self, message):
        self._set_status(message, GREEN)
        self._load_startup()
        if self.active_page == "Restauração":
            self._render_restore_list()

    def _cleanup_page(self, parent):
        card = self._card(parent)
        card.grid(row=0, column=0, sticky="nsew")
        card.grid_rowconfigure(2, weight=1)
        card.grid_columnconfigure(0, weight=1)
        top = tk.Frame(card, bg=SURFACE)
        top.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        top.grid_columnconfigure(0, weight=1)
        title = tk.Frame(top, bg=SURFACE)
        title.grid(row=0, column=0, sticky="ew")
        self._section_title(title, "Temporários do usuário", "Prévia limitada aos 2.000 maiores arquivos elegíveis.")
        buttons = tk.Frame(top, bg=SURFACE)
        buttons.grid(row=0, column=1, sticky="ne", padx=(12, 0))
        self._button(buttons, "Analisar", self._scan_temp, compact=True).pack(side="left", padx=(0, 7))
        self.clean_button = self._button(buttons, "Excluir selecionados", self._clean_selected,
                                         primary=True, compact=True)
        self.clean_button.pack(side="left")
        filters = tk.Frame(card, bg=SURFACE)
        filters.grid(row=3, column=0, sticky="ew", pady=(10, 0))
        self.temp_age = tk.StringVar(value="7")
        self.temp_type = tk.StringVar(value="Todos")
        self.temp_query = tk.StringVar()
        self.temp_source = []
        self.scan_cancel = threading.Event()
        tk.Label(filters, text="Mais de", bg=SURFACE, fg=MUTED).pack(side="left")
        age = ttk.Combobox(filters, textvariable=self.temp_age, values=["7","14","30","60","90"], state="readonly", width=4)
        age.pack(side="left", padx=5)
        tk.Label(filters, text="dias   •   Filtrar", bg=SURFACE, fg=MUTED).pack(side="left")
        ttk.Entry(filters, textvariable=self.temp_query, width=17).pack(side="left", padx=6)
        ttk.Combobox(filters, textvariable=self.temp_type, state="readonly", width=13,
                     values=["Todos", "Temporários", "Logs", "Despejos", "Caches", "Cópias", "Outros"]).pack(side="left")
        self._button(filters, "Cancelar análise", self.scan_cancel.set, compact=True).pack(side="right")
        for var in (self.temp_query, self.temp_type):
            var.trace_add("write", lambda *_: self._render_temp(self.temp_source))
        age.bind("<<ComboboxSelected>>", lambda _: self._render_temp([]))
        self.cleanup_summary = tk.Label(card, text="Faça uma análise para ver o que pode ser removido.",
                                        bg=SURFACE, fg=MUTED, font=("Segoe UI", 8), anchor="w")
        self.cleanup_summary.grid(row=1, column=0, sticky="ew", pady=(0, 9))
        columns = ("path", "size", "modified")
        table = ttk.Treeview(card, columns=columns, show="headings", selectmode="extended")
        for key, label, width in (("path", "ARQUIVO", 590), ("size", "TAMANHO", 110), ("modified", "MODIFICADO", 150)):
            table.heading(key, text=label)
            table.column(key, width=width, minwidth=100, stretch=key == "path")
        scroll = ttk.Scrollbar(card, orient="vertical", command=table.yview)
        table.configure(yscrollcommand=scroll.set)
        table.grid(row=2, column=0, sticky="nsew")
        scroll.grid(row=2, column=1, sticky="ns")
        self.cleanup_table = table
        self.cleanup_rows = []

    def _scan_temp(self):
        if self.busy:
            return
        cancel = self.scan_cancel
        cancel.clear()
        days = int(self.temp_age.get())
        def done(items):
            if not self.cleanup_table.winfo_exists() or cancel is not self.scan_cancel:
                return
            if cancel.is_set() or str(days) != self.temp_age.get():
                self._set_status("Análise cancelada ou período alterado. Analise novamente.", YELLOW)
                return
            self._render_temp(items)
        self._run_task(lambda: core.scan_temp_files(days, cancel), done,
                       message="Analisando arquivos temporários antigos…")

    def _render_temp(self, items):
        if not hasattr(self, "cleanup_table") or not self.cleanup_table.winfo_exists():
            return
        self.temp_source = items
        items = [i for i in items if self.temp_query.get().casefold() in i["path"].casefold()
                 and self.temp_type.get() in ("Todos", studio.temp_group(i["path"]))]
        self.cleanup_rows = items
        self.cleanup_table.delete(*self.cleanup_table.get_children())
        total = 0
        for index, item in enumerate(items):
            total += item["size"]
            self.cleanup_table.insert("", "end", iid=str(index), values=(item["path"],
                                        core.format_bytes(item["size"]), item["modified"]))
        self.cleanup_summary.config(text=f"{len(items)} arquivos · até {core.format_bytes(total)} · selecione o que deseja revisar")
        def summary(_event):
            selected = self.cleanup_table.selection()
            size = sum(self.cleanup_rows[int(i)]["size"] for i in selected)
            self.cleanup_summary.config(text=f"{len(items)} visíveis · {core.format_bytes(total)}   /   {len(selected)} selecionados · {core.format_bytes(size)}")
        self.cleanup_table.bind("<<TreeviewSelect>>", summary)
        self._set_status("Prévia concluída; nenhum arquivo foi excluído.", GREEN)

    def _clean_selected(self):
        if not hasattr(self, "cleanup_table"):
            return
        indices = [int(item) for item in self.cleanup_table.selection()]
        if not indices:
            self._set_status("Selecione arquivos na lista primeiro.", YELLOW)
            return
        selected = [self.cleanup_rows[index] for index in indices if index < len(self.cleanup_rows)]
        amount = sum(item["size"] for item in selected)
        if not messagebox.askyesno(
            "Confirmar exclusão",
            f"Excluir {len(selected)} arquivo(s) selecionado(s) da pasta temporária do usuário?\n\n"
            f"Tamanho total: {core.format_bytes(amount)}\n\nEssa ação não pode ser desfeita.",
            parent=self.root,
        ):
            return

        def done(result):
            removed, freed, failures = result
            messagebox.showinfo("Limpeza concluída", f"{removed} arquivos removidos · {core.format_bytes(freed)} em arquivos", parent=self.root)
            if failures:
                messagebox.showwarning("Alguns arquivos foram ignorados", "\n".join(failures[:8]), parent=self.root)
            if self.active_page == "Limpeza":
                self._scan_temp()

        days = int(self.temp_age.get())
        self._run_task(lambda: core.clean_temp_files(selected, days), done,
                       message="Excluindo os arquivos selecionados…")

    def _restore_page(self, parent):
        parent.grid_rowconfigure(0, weight=0)
        intro = self._card(parent)
        intro.grid(row=0, column=0, sticky="ew")
        self._section_title(intro, "Alterações salvas", "O app mantém cópias locais dos valores anteriores para cada ajuste aplicado.")
        self._button(intro, "Restaurar tudo", self._restore_everything).pack(anchor="e", pady=(10, 0))
        holder = tk.Frame(parent, bg=BG)
        holder.grid(row=1, column=0, sticky="nsew", pady=(12, 0))
        canvas = tk.Canvas(holder, bg=BG, highlightthickness=0)
        scroll = ttk.Scrollbar(holder, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        canvas.pack(fill="both", expand=True)
        self.restore_list = tk.Frame(canvas, bg=BG)
        slot = canvas.create_window((0, 0), window=self.restore_list, anchor="nw")
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(slot, width=e.width))
        self.restore_list.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        parent.grid_rowconfigure(1, weight=1)
        self._render_restore_list()

    def _render_restore_list(self):
        if not hasattr(self, "restore_list") or not self.restore_list.winfo_exists():
            return
        for child in self.restore_list.winfo_children():
            child.destroy()
        changes = core.saved_changes()
        if not changes:
            self._message_card(self.restore_list, "Nada para restaurar", "Você ainda não aplicou ajustes pelo SK Optimizer.")
            return
        for item in changes:
            card = self._card(self.restore_list, padx=15, pady=12)
            card.pack(fill="x", pady=(0, 9))
            tk.Label(card, text=item["title"], bg=SURFACE, fg=TEXT,
                     font=("Segoe UI", 10, "bold")).pack(side="left")
            if item["kind"] == "power":
                action = self._restore_power_plan
            elif item["kind"] == "startup":
                action = lambda k=item["id"]: self._restore_saved_startup(k)
            else:
                action = lambda k=item["id"]: self._restore_tweak(k)
            self._button(card, "Restaurar", action, compact=True).pack(side="right")

    def _restore_everything(self):
        changes = core.saved_changes()
        if not changes:
            self._set_status("Nada para restaurar.")
            return
        if not messagebox.askyesno("Restaurar ajustes", f"Restaurar {len(changes)} ajuste(s) para o estado salvo anteriormente?\n\nArquivos excluídos não são recuperados.", parent=self.root):
            return

        def done(results):
            self._render_restore_list()
            failed = any(result.startswith("Falha em ") for result in results)
            self._set_status("Restauração parcial." if failed else "Restauração concluída.", YELLOW if failed else GREEN)
            messagebox.showinfo("Resultado da restauração", "\n".join(results), parent=self.root)
            self.refresh_dashboard()

        self._run_task(core.restore_all, done, message="Restaurando ajustes…")


def run():
    root = tk.Tk()
    OptimizerApp(root)
    root.mainloop()
