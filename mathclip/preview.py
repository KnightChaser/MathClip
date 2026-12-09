"""Local KaTeX preview with an off-the-record browser profile."""

import json
from math import ceil

from PySide6.QtCore import (
    QBuffer,
    QIODevice,
    QMarginsF,
    QSize,
    QSizeF,
    Qt,
    QUrl,
    Signal,
)
from PySide6.QtGui import QImage, QPageLayout, QPageSize, QPainter
from PySide6.QtPdf import QPdfDocument
from PySide6.QtWebEngineCore import (
    QWebEnginePage,
    QWebEngineProfile,
    QWebEngineUrlRequestInterceptor,
)
from PySide6.QtWebEngineWidgets import QWebEngineView

from .ocr import vendor_path

_PAPER_MARGIN = 16
_IMAGE_SCALE = 2
_MAX_IMAGE_PIXELS = 16_000_000

_HTML = """<!doctype html>
<meta charset="utf-8">
<link rel="stylesheet" href="katex.min.css">
<script src="katex.min.js"></script>
<style>
  html, body { width: 100%; height: 100%; margin: 0; padding: 0; overflow: hidden; }
  body { background: #fff; color: #152033; }
  body.dark { background: #1f2937; color: #f3f4f6; }
  #stage {
    width: 100%; height: 100%; box-sizing: border-box; padding: 16px;
    display: flex; align-items: center; justify-content: center; overflow: hidden;
  }
  #formula {
    font-size: 21px; transform-origin: center center; display: inline-block;
  }
  #formula .katex-display { margin: 0; }
  .image-measure {
    position: absolute; visibility: hidden; top: 0; left: 0;
    width: max-content; min-height: 0; overflow: visible;
  }
  .image-measure .katex-display { margin: 0; }
  .image-measure .katex-html > .tag { position: static; margin-left: 1em; }
  @media print {
    html, body, #stage {
      width: auto; height: auto; overflow: visible; display: block; padding: 0;
    }
    body, body.dark {
      background: #fff; color: #152033;
      padding: PRINT_MARGINpx; print-color-adjust: exact;
    }
    #formula {
      min-height: 0; width: max-content; overflow: visible;
      outline: none; transform: none !important;
    }
    .katex-display { margin: 0; }
    .katex-display > .katex { text-align: left; }
    .katex-html > .tag { position: static; margin-left: 1em; }
  }
</style>
<div id="stage"><main id="formula"></main></div>
<script>
window.setTheme = (dark) => {
  document.body.classList.toggle("dark", Boolean(dark));
};
window.formulaSize = () => {
  const source = document.getElementById("formula");
  if (!source.firstElementChild) return null;
  const clone = source.cloneNode(true);
  clone.removeAttribute("id");
  clone.style.transform = "";
  clone.classList.add("image-measure");
  document.body.appendChild(clone);
  const bounds = clone.getBoundingClientRect();
  clone.remove();
  return [bounds.width, bounds.height];
};
window.applyFitScale = () => {
  const stage = document.getElementById("stage");
  const formula = document.getElementById("formula");
  const size = window.formulaSize();
  if (!size || size[0] <= 0 || size[1] <= 0) {
    formula.style.transform = "";
    return 1.0;
  }
  const availW = Math.max(1, stage.clientWidth - 32);
  const availH = Math.max(1, stage.clientHeight - 32);
  const scale = Math.max(0.05, Math.min(availW / size[0], availH / size[1], 1.0));
  formula.style.transform = scale < 0.999 ? `scale(${scale})` : "";
  return scale;
};
window.renderFormula = (latex) => {
  const target = document.getElementById("formula");
  target.replaceChildren();
  target.style.transform = "";
  if (!latex) return "";
  if (latex.length > 16000) return "Formula is too long to preview.";
  try {
    katex.render(latex, target, {
      displayMode: true, trust: false, throwOnError: true,
      maxSize: 40, maxExpand: 500, macros: {},
    });
    window.applyFitScale();
    if (document.fonts && document.fonts.ready) {
      document.fonts.ready.then(() => window.applyFitScale());
    }
    return "";
  } catch (error) {
    target.style.transform = "";
    return String(error.message);
  }
};
(() => {
  const stage = document.getElementById("stage");
  let rafId = 0;
  if (typeof ResizeObserver !== "undefined") {
    new ResizeObserver(() => {
      if (rafId) cancelAnimationFrame(rafId);
      rafId = requestAnimationFrame(() => {
        rafId = 0;
        window.applyFitScale();
      });
    }).observe(stage);
  }
})();
</script>
""".replace("PRINT_MARGIN", str(_PAPER_MARGIN))


class _LocalRequests(QWebEngineUrlRequestInterceptor):
    def interceptRequest(self, request):
        if request.requestUrl().scheme() not in {"about", "data", "file"}:
            request.block(True)


class FormulaPreview(QWebEngineView):
    error_changed = Signal(str)
    image_available = Signal(bool)
    image_ready = Signal(QImage, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._profile = QWebEngineProfile(self)
        self._filter = _LocalRequests(self._profile)
        self._profile.setUrlRequestInterceptor(self._filter)
        self.setPage(QWebEnginePage(self._profile, self))
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
        self.setAccessibleName("Rendered formula")
        self._latex = ""
        self._dark = False
        self._ready = False
        self._revision = 0
        self._image_revision = None
        self.loadFinished.connect(self._loaded)
        base = QUrl.fromLocalFile(str(vendor_path("katex", "index.html")))
        self.setHtml(_HTML, base)

    def show_formula(self, latex):
        self._revision += 1
        self._latex = latex
        self._image_revision = None
        self.image_available.emit(False)
        if self._ready:
            self._render()

    def set_theme(self, dark: bool):
        self._dark = bool(dark)
        if self._ready:
            self.page().runJavaScript(f"window.setTheme({json.dumps(self._dark)})")

    def _loaded(self, ok):
        self._ready = ok
        if ok:
            self.page().runJavaScript(f"window.setTheme({json.dumps(self._dark)})")
            self._render()
        else:
            self.error_changed.emit("The local preview could not be loaded.")

    def _render(self):
        revision = self._revision

        def report(result):
            if revision != self._revision:
                return
            error = result if isinstance(result, str) else "The preview is unavailable."
            self.error_changed.emit(error)
            if not error and self._latex:
                self._image_revision = revision
                self.image_available.emit(True)

        source = f"window.renderFormula({json.dumps(self._latex)})"
        self.page().runJavaScript(source, report)

    def export_image(self):
        revision = self._revision
        if self._image_revision != revision:
            self.image_ready.emit(QImage(), "Wait for a valid rendered formula.")
            return
        self.page().runJavaScript(
            "JSON.stringify(window.formulaSize())",
            lambda size: self._export_pdf(size, revision),
        )

    def _export_pdf(self, size_json, revision):
        if self._revision != revision:
            self.image_ready.emit(QImage(), "The formula changed before copying.")
            return
        size = json.loads(size_json) if size_json else None
        if not size or not all(dimension > 0 for dimension in size):
            self.image_ready.emit(QImage(), "No visible formula to copy.")
            return
        # CSS pixels are 96 per inch; PDF points are 72 per inch.
        width, height = (ceil(dimension) + 2 * _PAPER_MARGIN + 2 for dimension in size)
        if width * height * _IMAGE_SCALE**2 > _MAX_IMAGE_PIXELS:
            self.image_ready.emit(
                QImage(), "The formula is too large to copy as an image."
            )
            return
        page = QPageSize(
            QSizeF(width * 0.75, height * 0.75),
            QPageSize.Unit.Point,
            "",
            QPageSize.SizeMatchPolicy.ExactMatch,
        )
        layout = QPageLayout(page, QPageLayout.Orientation.Portrait, QMarginsF())
        pixels = QSize(width * _IMAGE_SCALE, height * _IMAGE_SCALE)
        self.page().printToPdf(
            lambda data: self._receive_pdf(data, pixels, revision), layout
        )

    def _receive_pdf(self, data, size, revision):
        if revision != self._revision:
            self.image_ready.emit(QImage(), "The formula changed before copying.")
            return
        # Print the whole formula, including parts outside the visible viewport.
        buffer = QBuffer()
        buffer.setData(data)
        buffer.open(QIODevice.OpenModeFlag.ReadOnly)
        pdf = QPdfDocument()
        pdf.load(buffer)
        rendered = pdf.render(0, size) if pdf.pageCount() == 1 else QImage()
        pdf.close()
        if rendered.isNull():
            self.image_ready.emit(QImage(), "The formula image could not be rendered.")
            return
        image = QImage(rendered.size(), QImage.Format.Format_RGB32)
        image.fill(Qt.GlobalColor.white)
        painter = QPainter(image)
        painter.drawImage(0, 0, rendered)
        painter.end()
        self.image_ready.emit(image, "")
