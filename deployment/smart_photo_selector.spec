# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller 打包配置：单文件可执行文件（C 负责）。

用法（仓库根目录）：
    .venv\\Scripts\\python.exe -m PyInstaller --clean --noconfirm deployment/smart_photo_selector.spec

数据文件映射说明：
- backend / algorithms：Python 模块，靠 hiddenimports 一并收集。
- frontend/dist：前端构建产物，映射到 _MEIPASS/frontend/dist，由启动器设置 SPS_FRONTEND_DIST。
- models/checkpoints：权重同时放两处：
    1) _MEIPASS/models/checkpoints  —— 供 SPS_CHECKPOINT_DIR 使用；
    2) _MEIPASS/algorithms/models/checkpoints —— 供 model_loader.py 的 DEFAULT_CHECKPOINT_DIR
       （parents[2] 为 algorithms/）在算法内部未读环境变量时兜底。
- 不打入无关权重 .download 副本。

注意：onefile 首次启动会解压到临时目录，含 torch 的包体较大，启动约需数秒。
"""

from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

ROOT = Path(SPECPATH).resolve()  # SPECPATH 就是 spec 所在目录 deployment/

datas = collect_data_files("clip")  # CLIP 运行时需要搜 BPE 词表 bpe_simple_vocab_16e6.txt.gz
datas += [
    (str(ROOT.parent / "backend"), "backend"),
    (str(ROOT.parent / "algorithms"), "algorithms"),
    (str(ROOT.parent / "frontend" / "dist"), "frontend/dist"),
]
ckpt = ROOT.parent / "models" / "checkpoints"
for name in ("ViT-B-32.pt", "sa_0_4_vit_b_32_linear.pth"):
    src = ckpt / name
    if src.is_file():
        datas.append((str(src), "models/checkpoints"))
        datas.append((str(src), "algorithms/models/checkpoints"))

hiddenimports = []
for module in ("backend", "algorithms", "uvicorn", "clip", "torch", "torchvision", "ftfy"):
    hiddenimports += collect_submodules(module)

a = Analysis(
    [str(ROOT / "launcher.py")],
    pathex=[str(ROOT.parent)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["matplotlib", "pandas", "scipy", "jupyter", "notebook"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="智能选片系统",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
