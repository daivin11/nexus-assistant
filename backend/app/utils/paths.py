"""Local path authorization, with Windows handles pinning every ancestor.

FILE_SHARE_READ only prevents rename/write while inspecting the tree. Reparse
points are rejected, including junctions. This MVP intentionally targets Windows.
"""

import ctypes
import os
import stat
from contextlib import ExitStack, contextmanager
from ctypes import wintypes
from pathlib import Path


def is_link(path):
    info = path.lstat()
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & 0x400)


def authorized_path(roots, key, relative=""):
    if key not in roots:
        raise ValueError("Diretório não autorizado.")
    root = Path(roots[key])
    if not root.is_absolute() or str(root).startswith(("\\\\", "//")):
        raise ValueError("A raiz precisa ser um diretório local absoluto.")
    part = Path(relative)
    if part.is_absolute() or part.drive or ".." in part.parts or ":" in relative:
        raise ValueError("Caminho fora da raiz autorizada.")
    root = Path(os.path.abspath(root))
    target = Path(os.path.abspath(root / part))
    for path in [*reversed(target.parents), target]:
        if is_link(path):
            raise ValueError("Links simbólicos e junctions não são permitidos.")
    # Keep the authorized lexical path: resolving here would trust a junction
    # swapped in after lstat. pinned_path must open these exact names instead.
    if not target.is_relative_to(root):
        raise ValueError("Caminho fora da raiz autorizada.")
    return root, target


@contextmanager
def _pin(path, read=False):
    if os.name != "nt":
        raise ValueError("A análise segura de arquivos deste MVP requer Windows.")
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateFileW.argtypes = [
        wintypes.LPCWSTR,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.LPVOID,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.HANDLE,
    ]
    kernel.CreateFileW.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.GetFinalPathNameByHandleW.argtypes = [
        wintypes.HANDLE,
        wintypes.LPWSTR,
        wintypes.DWORD,
        wintypes.DWORD,
    ]
    # Zero desired access does NOT participate in share-mode protection on Windows.
    # GENERIC_READ makes the no-write/no-delete sharing contract effective.
    handle = kernel.CreateFileW(str(path), 0x80000000, 1, None, 3, 0x02200000, None)
    if handle == wintypes.HANDLE(-1).value:
        raise OSError("Arquivo indisponível ou em uso.")
    try:
        buffer = ctypes.create_unicode_buffer(32768)
        count = kernel.GetFinalPathNameByHandleW(handle, buffer, len(buffer), 0)
        if not count or count >= len(buffer):
            raise ValueError("Não foi possível validar o caminho final.")
        final = buffer.value.removeprefix("\\\\?\\")
        if os.path.normcase(final) != os.path.normcase(str(path)) or is_link(path):
            raise ValueError("Redirecionamento de caminho bloqueado.")
        yield handle
    finally:
        kernel.CloseHandle(handle)


@contextmanager
def pinned_path(roots, key, relative="", read=False):
    root, path = authorized_path(roots, key, relative)
    with ExitStack() as stack:
        # Pin from volume root down; subsequent names cannot be redirected.
        for parent in reversed(path.parents):
            stack.enter_context(_pin(parent))
        handle = stack.enter_context(_pin(path, read=read))
        if not path.is_relative_to(root):
            raise ValueError("Caminho fora da raiz autorizada.")
        yield path, handle


@contextmanager
def safe_reader(roots, key, relative):
    import msvcrt

    with pinned_path(roots, key, relative, read=True) as (path, handle):
        # Duplicate so fd owns a separate handle while _pin retains its lock.
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.GetCurrentProcess.restype = wintypes.HANDLE
        kernel.DuplicateHandle.argtypes = [
            wintypes.HANDLE,
            wintypes.HANDLE,
            wintypes.HANDLE,
            ctypes.POINTER(wintypes.HANDLE),
            wintypes.DWORD,
            wintypes.BOOL,
            wintypes.DWORD,
        ]
        process = kernel.GetCurrentProcess()
        duplicate = wintypes.HANDLE()
        if not kernel.DuplicateHandle(process, handle, process, ctypes.byref(duplicate), 0, False, 2):
            raise OSError("Não foi possível abrir o arquivo com segurança.")
        fd = msvcrt.open_osfhandle(duplicate.value, os.O_RDONLY | os.O_BINARY)
        with os.fdopen(fd, "rb") as stream:
            yield path, stream
