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
    args = parser.parse_args()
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
        ui.run()


if __name__ == "__main__":
    main()
