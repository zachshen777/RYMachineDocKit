"""PDF 转图片：按页渲染 PDF 为 PNG / JPG，支持单文件、文件夹批量、页码范围与 DPI 设置。"""
from __future__ import annotations

import os
from dataclasses import dataclass, field

# 复用提取模块的 PDF 收集逻辑，保持「单文件/文件夹」口径一致
from ..pdf_extract.logic import collect_pdfs


@dataclass
class ConvertResult:
    files: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    pdf_count: int = 0


def parse_pages(spec: str, page_count: int) -> list[int]:
    """页码范围：空/all=全部；1,3,5-8=指定页（1 起）。"""
    spec = (spec or "").strip().lower()
    if spec in ("", "all", "全部"):
        return list(range(1, page_count + 1))
    pages: set[int] = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            pages.update(range(int(a), int(b) + 1))
        else:
            pages.add(int(part))
    bad = [p for p in pages if p < 1 or p > page_count]
    if bad:
        raise ValueError(f"页码超出范围：{sorted(bad)}（共 {page_count} 页）")
    return sorted(pages)


def _out_dir_for(source: str, out_root: str, pdf: str, single: bool) -> str:
    """单文件：out_root/<PDF主名>/；文件夹：out_root/<相对目录>/<PDF主名>/。"""
    stem = os.path.splitext(os.path.basename(pdf))[0]
    if single:
        return os.path.join(out_root, stem + "-图片")
    rel_dir = os.path.relpath(os.path.dirname(pdf), source)
    rel_dir = "" if rel_dir == "." else rel_dir
    return os.path.join(out_root, rel_dir, stem + "-图片")


def convert_pdf(pdf: str, out_dir: str, fmt: str = "png", dpi: int = 150,
                pages_spec: str = "", quality: int = 92) -> list[str]:
    """转换单个 PDF，返回生成的文件路径列表。"""
    import fitz  # PyMuPDF

    ext = "jpg" if fmt.lower() == "jpg" else "png"
    os.makedirs(out_dir, exist_ok=True)
    written: list[str] = []
    stem = os.path.splitext(os.path.basename(pdf))[0]
    with fitz.open(pdf) as doc:
        targets = parse_pages(pages_spec, doc.page_count)
        for pno in targets:
            page = doc[pno - 1]
            pix = page.get_pixmap(dpi=dpi, colorspace=fitz.csRGB, alpha=False)
            out = os.path.join(out_dir, f"{stem}_第{pno:03d}页.{ext}")
            if ext == "jpg":
                with open(out, "wb") as f:
                    f.write(pix.tobytes("jpeg", jpg_quality=max(1, min(100, quality))))
            else:
                pix.save(out)
            written.append(out)
    return written


def run_convert(worker, sources: list[str], out_root: str, fmt: str, dpi: int,
                pages_spec: str, quality: int, recursive: bool = True) -> ConvertResult:
    """Worker 线程入口：批量转换。"""
    pdfs: list[str] = []
    for s in sources:
        pdfs.extend(collect_pdfs(s, recursive))
    if not pdfs:
        raise ValueError("没有找到 PDF 文件")
    result = ConvertResult()
    total = len(pdfs)
    for i, pdf in enumerate(pdfs, 1):
        worker.progress.emit(int((i - 1) / total * 100), f"正在转换 {os.path.basename(pdf)}（{i}/{total}）")
        try:
            single = len(sources) == 1 and os.path.isfile(sources[0])
            out_dir = _out_dir_for(sources[0] if single else sources[0], out_root, pdf, single)
            result.files.extend(convert_pdf(pdf, out_dir, fmt, dpi, pages_spec, quality))
            result.pdf_count += 1
        except Exception as e:  # noqa: BLE001
            result.errors.append(f"{os.path.basename(pdf)}：{e}")
    worker.progress.emit(100, f"转换完成：{result.pdf_count} 个 PDF，{len(result.files)} 张图片")
    return result
