"""PDF 转图片页面：单文件/文件夹批量转换，PNG/JPG、DPI、页码范围、输出目录。"""
from __future__ import annotations

import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFileDialog, QHBoxLayout, QLabel, QLineEdit,
    QListWidget, QListWidgetItem, QProgressBar, QPushButton, QSpinBox,
    QVBoxLayout, QWidget,
)

from ...ui import common
from . import logic


class PdfToImagePage(QWidget):
    def __init__(self):
        super().__init__()
        self._worker = None
        self._last_out = ""
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 16)
        root.setSpacing(12)

        root.addWidget(common.page_header(
            "PDF 转图片",
            "把 PDF 每页渲染为 PNG / JPG 图片。支持单个文件或整个文件夹批量转换，可设置 DPI、页码范围和 JPG 质量；输出按「PDF 主名-图片」分目录保存，原文件不变。"))

        cfg, cv = common.card("转换设置")
        src_row = QHBoxLayout()
        src_row.addWidget(QLabel("来源"))
        self.src_edit = QLineEdit()
        self.src_edit.setPlaceholderText("选择 PDF 文件或包含 PDF 的文件夹")
        b_file = QPushButton("选文件")
        b_dir = QPushButton("选文件夹")
        b_file.clicked.connect(self._pick_file)
        b_dir.clicked.connect(self._pick_dir)
        src_row.addWidget(self.src_edit, 1)
        src_row.addWidget(b_file)
        src_row.addWidget(b_dir)
        cv.addLayout(src_row)

        opt_row = QHBoxLayout()
        opt_row.addWidget(QLabel("格式"))
        self.fmt_combo = QComboBox()
        self.fmt_combo.addItems(["PNG", "JPG"])
        self.fmt_combo.currentIndexChanged.connect(
            lambda i: self.quality_spin.setEnabled(i == 1))
        opt_row.addWidget(self.fmt_combo)
        opt_row.addSpacing(12)
        opt_row.addWidget(QLabel("DPI"))
        self.dpi_spin = QSpinBox()
        self.dpi_spin.setRange(72, 600)
        self.dpi_spin.setValue(150)
        self.dpi_spin.setSingleStep(10)
        opt_row.addWidget(self.dpi_spin)
        opt_row.addSpacing(12)
        opt_row.addWidget(QLabel("JPG 质量"))
        self.quality_spin = QSpinBox()
        self.quality_spin.setRange(1, 100)
        self.quality_spin.setValue(92)
        self.quality_spin.setEnabled(False)
        opt_row.addWidget(self.quality_spin)
        opt_row.addSpacing(12)
        opt_row.addWidget(QLabel("页码范围"))
        self.pages_edit = QLineEdit()
        self.pages_edit.setPlaceholderText("留空=全部；如 1,3,5-8")
        self.pages_edit.setFixedWidth(160)
        opt_row.addWidget(self.pages_edit)
        self.rec_cb = QCheckBox("包含子文件夹")
        self.rec_cb.setChecked(True)
        opt_row.addWidget(self.rec_cb)
        opt_row.addStretch(1)
        cv.addLayout(opt_row)

        out_row = QHBoxLayout()
        out_row.addWidget(QLabel("输出目录"))
        self.out_edit = QLineEdit()
        self.out_edit.setPlaceholderText("留空 = 在每个 PDF 旁边生成「主名-图片」文件夹")
        b_out = QPushButton("浏览…")
        b_out.clicked.connect(self._pick_out)
        out_row.addWidget(self.out_edit, 1)
        out_row.addWidget(b_out)
        cv.addLayout(out_row)
        root.addWidget(cfg)

        act_row = QHBoxLayout()
        self.run_btn = QPushButton("开始转换")
        self.run_btn.setObjectName("primaryBtn")
        self.run_btn.setCursor(Qt.PointingHandCursor)
        self.run_btn.clicked.connect(self._run)
        self.open_btn = QPushButton("打开输出目录")
        self.open_btn.setEnabled(False)
        self.open_btn.clicked.connect(self._open_out)
        self.progress = QProgressBar()
        self.progress.setFixedWidth(240)
        self.status = QLabel("就绪")
        self.status.setObjectName("hint")
        act_row.addWidget(self.run_btn)
        act_row.addWidget(self.open_btn)
        act_row.addStretch(1)
        act_row.addWidget(self.status)
        act_row.addWidget(self.progress)
        root.addLayout(act_row)

        self.result_list = QListWidget()
        self.result_list.setAlternatingRowColors(True)
        root.addWidget(self.result_list, 1)

    # ---------------- 交互 ----------------
    def _pick_file(self):
        p, _ = QFileDialog.getOpenFileName(self, "选择 PDF 文件", "", "PDF 文件 (*.pdf)")
        if p:
            self.src_edit.setText(p)

    def _pick_dir(self):
        p = QFileDialog.getExistingDirectory(self, "选择文件夹", self.src_edit.text() or "")
        if p:
            self.src_edit.setText(p)

    def _pick_out(self):
        p = QFileDialog.getExistingDirectory(self, "选择输出目录")
        if p:
            self.out_edit.setText(p)

    def _run(self):
        src = self.src_edit.text().strip()
        if not src or not os.path.exists(src):
            common.error(self, "请先选择存在的 PDF 文件或文件夹")
            return
        out_root = self.out_edit.text().strip()
        if not out_root:
            out_root = os.path.join(os.path.dirname(src), "PDF图片输出")
        self._last_out = out_root
        self._set_busy(True)
        self.progress.setValue(0)
        self.status.setText("转换中…")
        self.result_list.clear()
        self._worker = common.Worker(
            logic.run_convert, [src], out_root,
            self.fmt_combo.currentText().lower(), self.dpi_spin.value(),
            self.pages_edit.text().strip(), self.quality_spin.value(),
            self.rec_cb.isChecked(), parent=self)
        self._worker.progress.connect(self._on_progress)
        self._worker.done.connect(self._on_done)
        self._worker.failed.connect(self._on_failed)
        self._worker.start()

    def _on_progress(self, pct, msg):
        self.progress.setValue(pct)
        self.status.setText(msg)

    def _on_done(self, result: logic.ConvertResult):
        self._set_busy(False)
        self.progress.setValue(100)
        for f in result.files:
            QListWidgetItem(f, self.result_list)
        msg = f"完成：{result.pdf_count} 个 PDF → {len(result.files)} 张图片：{self._last_out}"
        if result.errors:
            msg += f"（{len(result.errors)} 个失败）"
            common.info(self, "\n".join(result.errors[:10]), title="部分文件转换失败")
        self.status.setText(msg)
        self.open_btn.setEnabled(True)

    def _on_failed(self, msg):
        self._set_busy(False)
        self.status.setText("失败")
        common.error(self, msg)

    def _open_out(self):
        if self._last_out and os.path.isdir(self._last_out):
            os.startfile(self._last_out)
        else:
            common.error(self, "输出目录不存在")

    def _set_busy(self, busy: bool):
        self.run_btn.setEnabled(not busy)
        self.run_btn.setText("转换中…" if busy else "开始转换")
