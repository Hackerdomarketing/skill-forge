"""Descubra o sistema e a pasta Documentos do cliente sem criar diretórios."""
from __future__ import annotations

import os
from pathlib import Path
import platform
import re


def detectar_sistema() -> str:
    """Verifique o ambiente em que o instalador realmente está rodando."""
    nome = platform.system()
    try:
        return {"Darwin": "macOS", "Windows": "Windows", "Linux": "Linux"}[nome]
    except KeyError:
        raise RuntimeError(f"Sistema operacional sem suporte: {nome or 'desconhecido'}. Instalação cancelada.") from None


def _documentos_windows() -> Path:
    # FOLDERID_Documents aponta para a pasta atual, inclusive em outra unidade
    # ou no OneDrive. KF_FLAG_DONT_VERIFY consulta sem exigir que já exista.
    import ctypes
    import uuid

    folder = uuid.UUID("FDD39AD0-238F-46AF-ADB4-6C85480369C7").bytes_le
    path = ctypes.c_wchar_p()
    try:
        status = ctypes.windll.shell32.SHGetKnownFolderPath(folder, 0x4000, None, ctypes.byref(path))
        if status or not path.value:
            raise OSError(f"Windows não informou a pasta Documentos (código {status}). Informe o destino.")
        return Path(path.value)
    finally:
        ctypes.windll.ole32.CoTaskMemFree(path)


def _documentos_linux(home: Path) -> Path | None:
    """Leia a configuração XDG como dados. Nunca execute o arquivo de shell."""
    config = Path(os.environ.get("XDG_CONFIG_HOME", ""))
    if not config.is_absolute():
        config = home / ".config"
    try:
        lines = (config / "user-dirs.dirs").read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return None
    for line in lines:
        if not re.match(r"^\s*XDG_DOCUMENTS_DIR\s*=", line):
            continue
        entry = re.fullmatch(r'\s*XDG_DOCUMENTS_DIR\s*=\s*"(.*)"\s*(?:#.*)?', line)
        if not entry:
            raise ValueError("XDG_DOCUMENTS_DIR inválido. Informe o destino.")
        raw = re.sub(r'\\(["$`\\])', r'\1', entry[1])
        if raw.startswith("$HOME/"):
            target = home / raw[6:].lstrip("/")
        else:
            target = Path(raw)
        if not target.is_absolute() or target in (home, Path(target.anchor)) or ".." in target.parts:
            raise ValueError("Documentos desativado ou inválido no Linux. Informe o destino.")
        return target
    return None


def pasta_documentos(sistema: str, destino: Path | None = None) -> Path:
    """Prefira o destino informado. Consulte Documentos apenas para dados do usuário."""
    if destino is not None:
        return Path(destino).expanduser().resolve()
    if sistema == "Windows":
        return _documentos_windows()
    home = Path.home()
    if sistema == "Linux":
        xdg = _documentos_linux(home)
        if xdg is not None:
            return xdg
        if not (home / "Documents").exists() and (home / "Documentos").is_dir():
            return home / "Documentos"
    elif sistema != "macOS":
        raise ValueError(f"Sistema operacional sem suporte: {sistema}")
    return home / "Documents"
