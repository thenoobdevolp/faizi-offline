# Faizi EXE build recipe (PyInstaller, folder mode - recommended)
# Chalao: build_exe.bat  (ya khud: pyinstaller --noconfirm --clean Faizi.spec)
# Output: dist/Faizi/Faizi.exe  (poora dist/Faizi folder saath rakhna hai)
from PyInstaller.utils.hooks import collect_all

datas, binaries, hiddenimports = [], [], []
for pkg in ("faster_whisper", "speech_recognition", "pyttsx3"):
    d, b, h = collect_all(pkg)
    datas += d
    binaries += b
    hiddenimports += h
hiddenimports += ["pyttsx3.drivers.sapi5", "brain", "pc_control"]

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Faizi",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,          # kaali console window nahi khulegi
    icon="faizi.ico",
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="Faizi",
)
