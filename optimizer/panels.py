"""Views for reviewing local changes and comparing device measurements."""
import json
import os
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from . import core, studio

BG, TEXT, SUB, ACCENT = "#121b30", "#edf2ff", "#afbfdb", "#42d6a2"


def bar(parent):
    frame = tk.Frame(parent, bg=BG)
    frame.pack(fill="x", pady=5)
    return frame


def label(parent, text, color=SUB):
    widget = tk.Label(parent, text=text, bg=BG, fg=color, anchor="w", justify="left",
                      font=("Segoe UI", 9), wraplength=710)
    widget.pack(fill="x", pady=4)
    return widget


def button(app, parent, title, callback, primary=False):
    app._button(parent, title, callback, primary=primary, compact=True).pack(side="left", padx=(0, 7))


def table(parent, names, widths):
    frame = tk.Frame(parent, bg=BG)
    frame.pack(fill="both", expand=True, pady=6)
    tree = ttk.Treeview(frame, columns=names, show="headings", selectmode="browse", height=6)
    for name, width in zip(names, widths):
        tree.heading(name, text=name)
        tree.column(name, width=width, minwidth=48)
    scroll = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=scroll.set)
    scroll.pack(side="right", fill="y")
    tree.pack(fill="both", expand=True)
    tree.tag_configure("marked", foreground=ACCENT)
    return tree


def save(data, filename):
    path = filedialog.asksaveasfilename(initialfile=filename, defaultextension=".json",
                                       filetypes=[("JSON", "*.json")])
    if not path:
        return
    try:
        target = Path(path)
        if target.resolve() in (core.STATE_PATH.resolve(), core.HISTORY_PATH.resolve()):
            raise ValueError("Arquivo reservado para recuperação do SK.")
        target.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except (OSError, ValueError) as exc:
        messagebox.showerror("Falha ao salvar", str(exc))


def profiles(app, parent):
    card = app._card(parent)
    card.grid(sticky="nsew")
    selected = set()
    rows = studio.preview()
    top = bar(card)
    profile = ttk.Combobox(top, values=list(studio.GROUPS), state="readonly", width=15)
    profile.current(0)
    profile.pack(side="left", padx=(0, 8))
    status = label(card, "", ACCENT)
    footer = tk.Frame(card, bg=BG)
    footer.pack(side="bottom", fill="x")
    detail = label(footer, "Selecione uma linha para ver o efeito e o valor do Registro. Espaço marca ou desmarca.")
    actions = bar(footer)
    tree = table(card, ("Usar", "Preferência", "Atual", "Destino", "Estado"), (58, 230, 110, 85, 133))
    app.review_tree = tree

    def paint():
        for key, (state, current, target) in rows.items():
            values = ("✓" if key in selected else "—", core.TWEAKS[key]["title"], current, target, state)
            tags = ("marked",) if key in selected else ()
            if tree.exists(key):
                tree.item(key, values=values, tags=tags)
            else:
                tree.insert("", "end", iid=key, values=values, tags=tags)
        status.config(text=f"{len(selected)} pendentes   •   Só este usuário   •   Backup individual   •   Alguns efeitos exigem novo login.")

    def describe(event=None):
        if tree.selection():
            key = tree.selection()[0]
            spec = core.TWEAKS[key]
            fields = ", ".join(v[1] for v in spec["values"])
            detail.config(text=f"{spec['description']}\n{studio.CATEGORIES[key]}  ·  HKCU  ·  {fields}")

    def toggle(event=None):
        if not tree.selection():
            return
        key = tree.selection()[0]
        if rows[key][0] == "Disponível":
            selected.symmetric_difference_update([key])
            paint()
        else:
            status.config(text="Somente itens disponíveis podem ser marcados. Para desfazer, use Restauração.")
        return "break"

    def choose(keys):
        selected.clear()
        selected.update(k for k in keys if rows[k][0] == "Disponível")
        paint()
        status.config(text=status.cget("text") + f"   •   {len(keys)-len(selected)} ignorados")

    def click(event):
        item = tree.identify_row(event.y)
        if item and tree.identify_column(event.x) == "#1":
            tree.selection_set(item)
            toggle()
            return "break"

    def load():
        path = filedialog.askopenfilename(filetypes=[("Perfil SK", "*.json")])
        if path:
            try:
                choose(studio.read_profile(path))
            except (ValueError, OSError) as exc:
                messagebox.showerror("Perfil inválido", str(exc))

    def export():
        if not selected:
            return status.config(text="Marque pelo menos um ajuste disponível.")
        save(dict(schema=1, items=sorted(selected)), "perfil-sk.json")

    def apply():
        if not selected:
            return status.config(text="Nenhum ajuste pendente. Use Carregar ou marque uma linha.")
        selection = {k: rows[k] for k in rows if k in selected}
        lines = [f"{core.TWEAKS[k]['title']}   {v[1]} → {v[2]}" for k, v in selection.items()]
        if not messagebox.askyesno("Aplicar ao usuário atual?", "\n".join(lines) +
                                  "\n\nUm backup de cada ajuste será salvo antes da alteração.", default="no"):
            return

        def done(results):
            if app.active_page == "Perfis":
                app.navigate("Perfis")
            messagebox.showinfo("Resultado por preferência", "\n".join(results))
            app.refresh_dashboard()
        app._run_task(lambda: studio.apply_reviewed(selection), done, message="Aplicando e verificando…")

    tree.bind("<<TreeviewSelect>>", describe)
    tree.bind("<space>", toggle)
    tree.bind("<Button-1>", click)
    tree.bind("<Double-1>", lambda e: toggle() if tree.identify_row(e.y) and tree.identify_column(e.x) != "#1" else "break")
    button(app, top, "Carregar", lambda: choose(studio.GROUPS[profile.get()]))
    button(app, top, "Limpar seleção", lambda: choose([]))
    button(app, top, "Importar", load)
    button(app, top, "Exportar", export)
    button(app, actions, "Marcar / desmarcar", toggle)
    button(app, actions, "Revisar e aplicar", apply, True)
    button(app, actions, "Restauração", lambda: app.navigate("Restauração"))
    paint()


def compare(app, parent):
    card = app._card(parent)
    card.grid(sticky="nsew")
    top = bar(card)
    label(card, "Compare amostras sob a mesma carga. CPU e RAM variam a cada leitura. A referência dura até fechar o app.")
    tree = table(card, ("Indicador", "Referência", "Agora", "Diferença"), (170, 175, 175, 110))
    app.measure_tree = tree

    def show(data):
        app.measurement = data
        if tree.winfo_exists():
            tree.delete(*tree.get_children())
            for row in studio.comparison(getattr(app, "baseline", {}), data):
                tree.insert("", "end", values=row)

    def sample():
        app._run_task(studio.measurement, show, message="Medindo o computador…")

    def pin():
        if getattr(app, "measurement", None):
            app.baseline = app.measurement.copy()
            show(app.measurement)

    def export():
        def done(data):
            data["referência"] = getattr(app, "baseline", {})
            save(data, "diagnostico-sk.json")
        app._run_task(studio.report, done, message="Gerando relatório local…")

    button(app, top, "Medir agora", sample, True)
    button(app, top, "Fixar referência", pin)
    button(app, top, "Exportar diagnóstico", export)
    if getattr(app, "measurement", None):
        show(app.measurement)
    if not app.busy:
        sample()


def inventory(app, parent):
    card = app._card(parent)
    card.grid(sticky="nsew")
    top = bar(card)
    query = tk.StringVar()
    entry = ttk.Entry(top, textvariable=query, width=25)
    entry.pack(side="left", padx=(0, 8))
    scope = ttk.Combobox(top, values=["Todos", "Usuário", "PC"], state="readonly", width=10)
    scope.current(0)
    scope.pack(side="left", padx=(0, 8))
    status = label(card, "Consultando programas registrados…")
    tree = table(card, ("Programa", "Editor", "Versão", "Escopo"), (260, 185, 115, 76))
    app.program_tree = tree
    items = []
    order = [0, False]

    def draw(*args):
        if not tree.winfo_exists():
            return
        tree.delete(*tree.get_children())
        for row in sorted(items, key=lambda r: r[order[0]].casefold(), reverse=order[1]):
            if scope.get() in ("Todos", row[3]) and query.get().casefold() in " ".join(row[:3]).casefold():
                tree.insert("", "end", values=row)
        status.config(text=f"{len(tree.get_children())} de {len(items)} registros • Busque nome, editor ou versão. Clique no título para ordenar.")

    def sort(index):
        order[:] = [index, not order[1] if order[0] == index else False]
        draw()

    def loaded(result):
        items[:] = result
        draw()

    def refresh():
        app._run_task(studio.programs, loaded, message="Lendo programas registrados…")

    for i, col in enumerate(tree["columns"]):
        tree.heading(col, command=lambda index=i: sort(index))
    query.trace_add("write", draw)
    scope.bind("<<ComboboxSelected>>", draw)
    button(app, top, "Atualizar", refresh)
    button(app, top, "Apps do Windows", lambda: os.startfile("ms-settings:appsfeatures"))
    label(card, "Somente leitura • A lista usa os registros de desinstalação e pode não incluir apps da Loja ou portáteis.")
    if app.busy:
        status.config(text="Outra leitura em andamento. Use Atualizar quando ela terminar.")
    else:
        refresh()
