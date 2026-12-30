from pathlib import Path

root = Path(SPECPATH).resolve().parent
vendor = root / "vendor"
icon = root / "mathclip" / "assets" / "mathclip.ico"
model_files = (
    "encoder_model.onnx",
    "decoder_model.onnx",
    "decoder_model_merged.onnx",
    "tokenizer.json",
    "generation_config.json",
)
files = [(str(vendor / "pix" / name), "vendor/pix") for name in model_files]
files += [
    (str(icon), "mathclip/assets"),
    (str(root / "mathclip" / "models" / "catalog.json"), "mathclip/models"),
    (str(vendor / "katex"), "vendor/katex"),
    (str(root / "THIRD_PARTY.md"), "vendor"),
]
a = Analysis(
    [str(root / "launcher.py")],
    pathex=[str(root)],
    datas=files,
    excludes=["torch", "transformers"],
)
pyz = PYZ(a.pure)
splash = Splash(
    str(root / "mathclip" / "assets" / "splash.png"),
    binaries=a.binaries,
    datas=a.datas,
    text_pos=(24, 134),
    text_size=8,
    text_color="#94a3b8",
    text_default="Extracting runtime files...",
    minify_script=True,
    always_on_top=True,
)
exe = EXE(
    pyz,
    a.scripts,
    splash,
    splash.binaries,
    a.binaries,
    a.datas,
    name="MathClip",
    console=False,
    upx=False,
    icon=str(icon),
    manifest=str(root / "packaging" / "MathClip.manifest"),
)
