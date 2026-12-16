"""Windows installation media tools. Never format or repartition a device."""
from pathlib import Path
import hashlib
import shutil
import os
import subprocess
from .gttools import PS

ADK = (Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) /
       "Windows Kits/10/Assessment and Deployment Kit/Deployment Tools/amd64/Oscdimg/oscdimg.exe")


def file_hash(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def validate_source(root):
    if not all((root/name).is_file() for name in ("setup.exe", "sources/boot.wim", "boot/etfsboot.com", "efi/microsoft/boot/efisys.bin")):
        raise ValueError("Escolha a raiz de uma mídia de instalação do Windows x64 com BIOS e UEFI.")
    images = [root/"sources"/("install."+ext) for ext in ("wim","esd","swm")]
    image = next((p for p in images if p.is_file()), None)
    if not image:
        raise ValueError("Não encontrei install.wim, install.esd ou install.swm.")
    return image


def copy_new(src, dest, *, empty=True):
    src, dest = src.resolve(), dest.resolve()
    if src.is_relative_to(dest) or dest.is_relative_to(src):
        raise ValueError("Origem e destino não podem conter um ao outro.")
    if dest.exists() and empty and any(dest.iterdir()):
        raise ValueError("Use uma pasta de destino vazia.")
    files = []
    def fail(error):
        raise error
    for folder, dirs, names in os.walk(src, onerror=fail):
        folder = Path(folder)
        for item in dirs + names:
            path = folder/item
            if path.is_symlink() or getattr(os.path, "isjunction", lambda _: False)(path):
                raise ValueError("A pasta contém links ou junções.")
        for item in names:
            f = folder/item
            target = dest/f.relative_to(src)
            if target.exists():
                raise ValueError("Nenhum arquivo existente será sobrescrito.")
            files.append((f, target, f.stat().st_size))
    if not files:
        raise ValueError("Pasta vazia ou indisponível.")
    if shutil.disk_usage(dest if dest.exists() else dest.parent).free < sum(n for _,_,n in files):
        raise ValueError("Espaço livre insuficiente.")
    for f, target, _ in files:
        target.parent.mkdir(parents=True, exist_ok=True)
        with f.open("rb") as origin, target.open("xb") as output:
            shutil.copyfileobj(origin, output, 1024*1024)
    return len(files)


class Media:
    def __init__(self, window):
        self.window = window
        self.root = None
        self.iso = None

    def dialog(self, kind, **kwargs):
        from webview import FileDialog
        val = self.window.create_file_dialog(getattr(FileDialog, kind), **kwargs)
        if not val:
            raise ValueError("Seleção cancelada.")
        return Path(val if isinstance(val, str) else val[0]).resolve()

    def command(self, action):
        if action == "info":
            return {"adk": ADK.exists(), "root": str(self.root or ""), "iso": str(self.iso or "")}
        if action == "select":
            selected = self.dialog("OPEN", file_types=("ISO (*.iso)",))
            if selected.suffix.lower() != ".iso" or not selected.is_file():
                raise ValueError("Selecione uma imagem ISO.")
            self.iso = selected
            return selected.name + " • SHA-256\n" + file_hash(selected)
        if action in ("mount","unmount"):
            if not self.iso:
                raise ValueError("Selecione a ISO primeiro.")
            script = ("Mount-DiskImage -ImagePath $env:SK_ISO -Access ReadOnly -ErrorAction Stop | Out-Null"
                      if action == "mount" else "Dismount-DiskImage -ImagePath $env:SK_ISO -ErrorAction Stop")
            subprocess.run([str(PS), "-NoProfile", "-NonInteractive", "-Command", script],
                           env={**os.environ, "SK_ISO": str(self.iso)}, creationflags=subprocess.CREATE_NO_WINDOW,
                           timeout=120, check=True, capture_output=True)
            return "Imagem montada. Selecione a unidade em Extrair mídia." if action == "mount" else "Imagem desmontada."
        if action in ("source","extract"):
            src = self.dialog("FOLDER")
            image = validate_source(src)
            if action == "extract":
                dst = self.dialog("FOLDER")
                copy_new(src, dst)
                src = dst
            self.root = src
            return f"{src} • {image.name} • {image.stat().st_size/2**30:.2f} GiB"
        if not self.root:
            raise ValueError("Selecione ou extraia uma mídia antes.")
        validate_source(self.root)
        if action == "drivers":
            folder = self.dialog("FOLDER")
            if not next(folder.rglob("*.inf"), None):
                raise ValueError("Não encontrei drivers INF.")
            count = copy_new(folder, self.root/"$WinPEDriver$")
            return f"{count} arquivos de driver adicionados à mídia de instalação."
        if action == "create":
            if not ADK.is_file():
                raise ValueError("Instale as Ferramentas de Implantação do ADK da Microsoft.")
            dest = self.dialog("SAVE", save_filename="SK-Windows.iso", file_types=("ISO (*.iso)",))
            if dest.exists() or dest.suffix.lower() != ".iso" or dest.is_relative_to(self.root):
                raise ValueError("Use um nome ISO novo fora da origem.")
            boot = f"-bootdata:2#p0,e,b{self.root/'boot/etfsboot.com'}#pEF,e,b{self.root/'efi/microsoft/boot/efisys.bin'}"
            subprocess.run([str(ADK), "-m", "-o", "-u2", "-udfver102", boot, str(self.root), str(dest)],
                           check=True, capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW, timeout=5400)
            return f"{dest}\nSHA-256 • {file_hash(dest)}"
        if action == "usb":
            import ctypes
            dest = self.dialog("FOLDER")
            if not dest.is_mount() or ctypes.windll.kernel32.GetDriveTypeW(str(dest)) != 2:
                raise ValueError("Escolha a raiz de uma unidade removível vazia.")
            if not self.window.create_confirmation_dialog("Copiar mídia", f"Copiar os arquivos para {dest}? A unidade não será formatada."):
                raise ValueError("Cópia cancelada.")
            count = copy_new(self.root, dest)
            return f"{count} arquivos copiados. A inicialização depende da formatação prévia e do firmware."
        raise ValueError("Ação de mídia desconhecida.")
