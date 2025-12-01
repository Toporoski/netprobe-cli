from __future__ import annotations
import platform
import shutil
import subprocess
from typing import List, Tuple, Optional


def run_command(cmd: List[str], timeout: Optional[int] = None) -> Tuple[int, str, str]:
    """Executa um comando do sistema e retorna (returncode, stdout, stderr)."""
    proc = subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=timeout,
        shell=False,
    )
    return proc.returncode, proc.stdout, proc.stderr


def which_or_raise(names: List[str]) -> str:
    """Retorna o caminho do primeiro binário existente em `names` ou levanta FileNotFoundError."""
    for name in names:
        path = shutil.which(name)
        if path:
            return path
    raise FileNotFoundError(f"Nenhum binário encontrado: {names}")


def current_os() -> str:
    """Retorna o sistema operacional em minúsculas: 'windows', 'linux' ou 'darwin'."""
    return platform.system().lower()