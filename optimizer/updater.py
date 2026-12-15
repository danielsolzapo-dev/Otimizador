"""Verificação e atualização do executável publicado no GitHub Releases."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
import uuid

from . import core
from .version import REPOSITORY, VERSION

API_URL = f"https://api.github.com/repos/{REPOSITORY}/releases/latest"
MAX_ASSET_SIZE = 200 * 1024 * 1024


class UpdateError(RuntimeError):
    pass


def is_packaged() -> bool:
    return bool(getattr(sys, "frozen", False))


def _request(url: str, timeout: int = 20):
    request = urllib.request.Request(
        url,
        headers={"Accept": "application/vnd.github+json", "User-Agent": "SK-Optimizer"},
    )
    try:
        return urllib.request.urlopen(request, timeout=timeout)
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        raise UpdateError(f"Não foi possível acessar o GitHub: {error}") from error


def _version_tuple(tag: str) -> tuple[int, int, int]:
    match = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", tag)
    if not match:
        raise UpdateError(f"A versão publicada '{tag}' não segue o formato esperado.")
    return tuple(int(part) for part in match.groups())


def check_latest() -> dict:
    if platform.machine().lower() not in ("amd64", "x86_64"):
        raise UpdateError("O atualizador está disponível apenas para Windows 64 bits.")
    with _request(API_URL) as response:
        release = json.load(response)
    if release.get("draft") or release.get("prerelease"):
        raise UpdateError("O GitHub não retornou um release estável.")
    tag = str(release.get("tag_name", ""))
    remote_version = _version_tuple(tag)
    expected_name = f"SKOptimizer-v{tag.lstrip('v')}-windows-x64.exe"
    asset = next((item for item in release.get("assets", []) if item.get("name") == expected_name), None)
    if not asset:
        raise UpdateError("O release mais recente ainda não contém o executável Windows x64.")
    download_url = str(asset.get("browser_download_url", ""))
    if not download_url.startswith("https://github.com/"):
        raise UpdateError("O link do executável não pertence ao GitHub oficial.")
    digest = str(asset.get("digest", ""))
    if not re.fullmatch(r"sha256:[0-9a-fA-F]{64}", digest):
        raise UpdateError("O GitHub não forneceu um SHA-256 válido para o executável.")
    size = int(asset.get("size", 0))
    if size <= 0 or size > MAX_ASSET_SIZE:
        raise UpdateError("O tamanho do executável publicado é inválido.")
    return {
        "current_version": VERSION,
        "latest_version": tag.lstrip("v"),
        "available": remote_version > _version_tuple(VERSION),
        "release_url": str(release.get("html_url", "")),
        "asset_name": expected_name,
        "download_url": download_url,
        "digest": digest.split(":", 1)[1].lower(),
        "size": size,
    }


def download_and_schedule(update: dict) -> str:
    if not is_packaged():
        raise UpdateError("O autoatualizador funciona na versão .exe publicada; execução pelo Python é somente para desenvolvimento.")
    if not update.get("available"):
        raise UpdateError("O aplicativo já está na versão mais recente.")

    current_exe = Path(sys.executable).resolve()
    if current_exe.suffix.lower() != ".exe" or not current_exe.is_file():
        raise UpdateError("Não foi possível localizar o executável em execução.")
    # Evita expansão de variáveis e comandos inesperados em caminhos de lote.
    if any(char in str(current_exe) for char in "%!\"\r\n"):
        raise UpdateError("O caminho do aplicativo tem caracteres incompatíveis com a atualização automática. Mova o .exe para uma pasta simples e tente novamente.")

    write_probe = current_exe.with_name(f".SKOptimizer-{uuid.uuid4().hex}.probe")
    try:
        with write_probe.open("xb") as probe:
            probe.write(b"ok")
    except OSError as error:
        raise UpdateError("Sem permissão para substituir o executável nesta pasta. Mova o app para uma pasta do seu usuário e tente de novo.") from error
    finally:
        try:
            write_probe.unlink(missing_ok=True)
        except OSError:
            pass

    update_dir = core.APP_DIR / "updates"
    update_dir.mkdir(parents=True, exist_ok=True)
    download_path = update_dir / f"{uuid.uuid4().hex}.download"
    staged_path = current_exe.with_name(f".SKOptimizer-{uuid.uuid4().hex}.exe")
    try:
        digest = hashlib.sha256()
        received = 0
        with _request(update["download_url"], timeout=60) as response, download_path.open("wb") as output:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                received += len(chunk)
                if received > MAX_ASSET_SIZE:
                    raise UpdateError("O download ultrapassou o limite permitido.")
                digest.update(chunk)
                output.write(chunk)
        if received != update["size"]:
            raise UpdateError("O tamanho do download não corresponde ao informado pelo GitHub.")
        if digest.hexdigest().lower() != update["digest"]:
            raise UpdateError("A verificação SHA-256 falhou. O executável não será instalado.")
        shutil.copyfile(download_path, staged_path)
    except Exception:
        try:
            staged_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise
    finally:
        try:
            download_path.unlink(missing_ok=True)
        except OSError:
            pass

    script = update_dir / f"apply-{uuid.uuid4().hex}.cmd"
    if any(char in str(staged_path) for char in "%!\"\r\n"):
        staged_path.unlink(missing_ok=True)
        raise UpdateError("A pasta do aplicativo tem caracteres incompatíveis com a atualização automática.")
    pid = os.getpid()
    script_text = (
        "@echo off\r\n"
        "chcp 65001 >nul\r\n"
        "setlocal DisableDelayedExpansion\r\n"
        "set tries=0\r\n"
        ":wait_for_app\r\n"
        f'tasklist /FI "PID eq {pid}" /NH | find "{pid}" >nul\r\n'
        "if errorlevel 1 goto replace_app\r\n"
        "set /a tries+=1\r\n"
        "if %tries% geq 90 goto failed\r\n"
        "timeout /t 1 /nobreak >nul\r\n"
        "goto wait_for_app\r\n"
        ":replace_app\r\n"
        "timeout /t 2 /nobreak >nul\r\n"
        f'move /Y "{staged_path}" "{current_exe}" >nul\r\n'
        "if errorlevel 1 goto failed\r\n"
        f'start "" "{current_exe}"\r\n'
        "del \"%~f0\"\r\n"
        "exit /b 0\r\n"
        ":failed\r\n"
        f'echo Falha ao substituir o executavel. O arquivo novo continua em "{staged_path}". > "{core.APP_DIR / "update-error.txt"}"\r\n'
        "del \"%~f0\"\r\n"
        "exit /b 1\r\n"
    )
    try:
        script.write_text(script_text, encoding="utf-8-sig")
        subprocess.Popen(
            ["cmd.exe", "/d", "/c", "call", str(script)],
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            close_fds=True,
        )
    except OSError as error:
        staged_path.unlink(missing_ok=True)
        script.unlink(missing_ok=True)
        raise UpdateError(f"Não foi possível iniciar a instalação da atualização: {error}") from error
    return f"A versão {update['latest_version']} foi verificada e será instalada ao fechar o app."
