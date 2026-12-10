# -*- mode: python ; coding: utf-8 -*-
# PyInstaller 打包配置：pyinstaller RYMachineDocKit.spec
import os
from PyInstaller.utils.hooks import collect_submodules

# PyMuPDF 2.x 首次 import 会加载 layout/onnx 模型与 yaml；
# 不打包这些资源，exe 里渲染 PDF 会报 No such file or directory: ...layout/resources/onnx/...
_datas = [('app/resources', 'resources')]
try:
    import pymupdf
    _res = os.path.join(os.path.dirname(pymupdf.__file__), 'layout', 'resources')
    if os.path.isdir(_res):
        _datas.append((_res, os.path.join('pymupdf', 'layout', 'resources')))
except ImportError:
    pass

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=_datas,
    hiddenimports=['app.modules.pdf_extract', 'app.modules.pdf_edit',
                   'app.modules.pdf_to_image', 'app.modules.file_classify',
                   'app.modules.batch_rename'] + collect_submodules('pymupdf'),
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
    name='RYMachineDocKit',
    icon=None,
    console=False,
    disable_windowed_traceback=False,
)
