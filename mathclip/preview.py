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
    font-size: 21px; transform-origin: center center;
    display: inline-block; flex-shrink: 0;
  }
  #formula .katex-display { margin: 0; }
  .image-measure {
    position: absolute; visibility: hidden; top: 0; left: 0;
    font-size: 21px; width: max-content; min-height: 0; overflow: visible;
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
window.zoomState = { mode: "fit", scale: 1.0, panX: 0, panY: 0 };
window.applyTransform = () => {
  const stage = document.getElementById("stage");
  const formula = document.getElementById("formula");
  const size = window.formulaSize();
  if (!size || size[0] <= 0 || size[1] <= 0) {
    formula.style.transform = "";
    stage.style.cursor = "default";
    document.title = "zoom:100";
    return 100;
  }
  const scaledW = size[0] * window.zoomState.scale;
  const scaledH = size[1] * window.zoomState.scale;
  const maxPanX = Math.max(0, (scaledW - stage.clientWidth + 32) / 2);
  const maxPanY = Math.max(0, (scaledH - stage.clientHeight + 32) / 2);
  window.zoomState.panX = Math.max(-maxPanX, Math.min(maxPanX, window.zoomState.panX));
  window.zoomState.panY = Math.max(-maxPanY, Math.min(maxPanY, window.zoomState.panY));
  formula.style.transform =
    `translate(${window.zoomState.panX}px, ${window.zoomState.panY}px) ` +
    `scale(${window.zoomState.scale})`;
  const pannable = maxPanX > 1 || maxPanY > 1;
  stage.style.cursor = pannable ? "grab" : "default";
  const pct = Math.round(window.zoomState.scale * 100);
  document.title = `zoom:${pct}`;
  return pct;
};
window.applyFitScale = () => {
  const stage = document.getElementById("stage");
  const size = window.formulaSize();
  if (!size || size[0] <= 0 || size[1] <= 0) {
    window.zoomState.scale = 1.0;
    window.zoomState.panX = 0;
    window.zoomState.panY = 0;
    window.applyTransform();
    return 1.0;
  }
  if (window.zoomState.mode === "fit") {
    const availW = Math.max(1, stage.clientWidth - 32);
    const availH = Math.max(1, stage.clientHeight - 32);
    window.zoomState.scale = Math.max(
      0.05, Math.min(availW / size[0], availH / size[1], 1.0)
    );
    window.zoomState.panX = 0;
    window.zoomState.panY = 0;
  }
  window.applyTransform();
  return window.zoomState.scale;
};
window.setZoomMode = (mode, scale) => {
  window.zoomState.mode = mode === "manual" ? "manual" : "fit";
  if (window.zoomState.mode === "manual") {
    window.zoomState.scale = Math.max(0.25, Math.min(4.0, scale || 1.0));
  }
  window.applyFitScale();
  return Math.round(window.zoomState.scale * 100);
};
window.zoomBy = (factor) => {
  window.zoomState.mode = "manual";
  window.zoomState.scale = Math.max(
    0.25, Math.min(4.0, window.zoomState.scale * factor)
  );
  return window.applyTransform();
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
  let dragging = false;
  let lastX = 0;
  let lastY = 0;
  if (typeof ResizeObserver !== "undefined") {
    new ResizeObserver(() => {
      if (rafId) cancelAnimationFrame(rafId);
      rafId = requestAnimationFrame(() => {
        rafId = 0;
        window.applyFitScale();
      });
    }).observe(stage);
  }
  stage.addEventListener("wheel", (event) => {
    event.preventDefault();
    window.zoomBy(event.deltaY < 0 ? 1.15 : 1 / 1.15);
  }, { passive: false });
  stage.addEventListener("mousedown", (event) => {
    if (event.button !== 0) return;
    dragging = true;
    lastX = event.clientX;
    lastY = event.clientY;
    stage.style.cursor = "grabbing";
  });
  window.addEventListener("mousemove", (event) => {
    if (!dragging) return;
    window.zoomState.panX += event.clientX - lastX;
    window.zoomState.panY += event.clientY - lastY;
    lastX = event.clientX;
    lastY = event.clientY;
    window.applyTransform();
  });
  window.addEventListener("mouseup", () => {
    if (!dragging) return;
    dragging = false;
    window.applyTransform();
  });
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
    zoom_changed = Signal(int)
    ready_changed = Signal(bool)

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
        self._load_completed = False
        self._revision = 0
        self._image_revision = None
        self.loadFinished.connect(self._loaded)
        self.titleChanged.connect(self._on_title_changed)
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

    def zoom_in(self):
        if self._ready:
            self.page().runJavaScript("window.zoomBy(1.15)", self._emit_zoom)

    def zoom_out(self):
        if self._ready:
            self.page().runJavaScript("window.zoomBy(1 / 1.15)", self._emit_zoom)

    def reset_fit(self):
        if self._ready:
            self.page().runJavaScript("window.setZoomMode('fit')", self._emit_zoom)

    def _emit_zoom(self, pct):
        if isinstance(pct, (int, float)):
            self.zoom_changed.emit(int(round(pct)))

    def _on_title_changed(self, title: str):
        if title.startswith("zoom:"):
            try:
                pct = int(title.removeprefix("zoom:"))
            except ValueError:
                return
            self.zoom_changed.emit(pct)

    @property
    def is_ready(self) -> bool:
        return self._load_completed

    def _loaded(self, ok):
        self._ready = ok
        self._load_completed = True
        if ok:
            self.page().runJavaScript(f"window.setTheme({json.dumps(self._dark)})")
            self._render()
        else:
            self.error_changed.emit("The local preview could not be loaded.")
        self.ready_changed.emit(bool(ok))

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
