"""SK Optimizer desktop application and read-only report interface."""
import argparse
import json
from pathlib import Path

from optimizer import studio, ui
from optimizer.version import VERSION


def main():
    parser = argparse.ArgumentParser(description="SK Optimizer " + VERSION)
    parser.add_argument("--report", type=Path, help="Criar diagnóstico JSON sem aplicar alterações.")
    parser.add_argument("--preview", type=Path, help="Restringir o relatório a um perfil JSON.")
    parser.add_argument("--check-ui", action="store_true", help="Testar a interface sem aplicar alterações.")
    args = parser.parse_args()
    if args.check_ui:
        from optimizer.desktop import check_ui
        raise SystemExit(check_ui())
    if args.report:
        keys = studio.read_profile(args.preview) if args.preview else None
        report = studio.report()
        if keys:
            report["preferências"] = {k: report["preferências"][k] for k in keys}
        with args.report.open("x", encoding="utf-8") as handle:
            json.dump(report, handle, ensure_ascii=False, indent=2)
    elif args.preview:
        parser.error("--preview requer --report")
    else:
        from optimizer import desktop
        try:
            desktop.run()
        except Exception as error:
            from tkinter import messagebox
            messagebox.showwarning("SK Optimizer", f"WebView2 indisponível. Abrindo a interface clássica.\n{error}")
            ui.run()


if __name__ == "__main__":
    main()
