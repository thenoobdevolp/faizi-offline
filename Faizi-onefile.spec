# Faizi EXE build recipe (PyInstaller, single-file mode)
# Output: dist/Faizi.exe  (ek hi file, lekin khulne mein slow aur
# antivirus kabhi kabhi tang karta hai - folder mode behtar hai)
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
    a.binaries,
    a.datas,
    [],
    name="Faizi",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    icon="faizi.ico",
)
