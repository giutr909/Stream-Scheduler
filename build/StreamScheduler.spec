# -*- mode: python ; coding: utf-8 -*-
# PyInstaller: gera dist/StreamScheduler/StreamScheduler.exe (pasta, sem console).
import os

import googleapiclient
from PyInstaller.utils.hooks import collect_submodules

ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))
PKG = os.path.join(ROOT, "stream_scheduler")

# Só o documento de descoberta do YouTube (o pacote traz centenas de APIs).
youtube_discovery = os.path.join(
    os.path.dirname(googleapiclient.__file__), "discovery_cache", "documents", "youtube.v3.json"
)

a = Analysis(
    [os.path.join(ROOT, "run.py")],
    pathex=[ROOT],
    datas=[
        (os.path.join(PKG, "static"), "stream_scheduler/static"),
        (os.path.join(PKG, "assets"), "stream_scheduler/assets"),
        (youtube_discovery, "googleapiclient/discovery_cache/documents"),
    ],
    hiddenimports=collect_submodules("uvicorn") + ["pystray._win32", "multipart", "python_multipart"],
    excludes=["tkinter", "pydoc_data"],  # unittest é usado pelo pyparsing (httplib2)
    noarchive=False,
)
# O hook do googleapiclient coleta todos os ~600 documentos de descoberta: fica só o do YouTube.
a.datas = [d for d in a.datas
           if "discovery_cache/documents/" not in d[0].replace("\\", "/") or d[0].endswith("youtube.v3.json")]
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="StreamScheduler",
    icon=os.path.join(SPECPATH, "icon.ico"),
    console=False,
    upx=False,
)

coll = COLLECT(exe, a.binaries, a.datas, name="StreamScheduler", upx=False)
