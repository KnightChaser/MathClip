"""Local KaTeX preview with an off-the-record browser profile."""

import json

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtWebEngineCore import (
    QWebEnginePage,
    QWebEngineProfile,
    QWebEngineUrlRequestInterceptor,
)
from PySide6.QtWebEngineWidgets import QWebEngineView

from .ocr import vendor_path

_HTML = """<!doctype html>
<meta charset="utf-8">
<link rel="stylesheet" href="katex.min.css">
<script src="katex.min.js"></script>
<style>
  body { margin: 0; padding: 20px; background: #fff; color: #152033; }
  main { min-height: 80px; font-size: 21px; overflow: auto; }
</style>
<main id="formula"></main>
<script>
window.renderFormula = (latex) => {
  const target = document.getElementById("formula");
  target.replaceChildren();
  if (!latex) return "";
  if (latex.length > 16000) return "Formula is too long to preview.";
  try {
    katex.render(latex, target, {
      displayMode: true, trust: false, throwOnError: true,
      maxSize: 40, maxExpand: 500, macros: {},
    });
    return "";
  } catch (error) {
    return String(error.message);
  }
};
</script>
"""


class _LocalRequests(QWebEngineUrlRequestInterceptor):
    def interceptRequest(self, request):
        if request.requestUrl().scheme() not in {"about", "data", "file"}:
            request.block(True)


class FormulaPreview(QWebEngineView):
    error_changed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._profile = QWebEngineProfile(self)
        self._filter = _LocalRequests(self._profile)
        self._profile.setUrlRequestInterceptor(self._filter)
        self.setPage(QWebEnginePage(self._profile, self))
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
        self.setAccessibleName("Rendered formula")
        self._latex = ""
        self._ready = False
        self._revision = 0
        self.loadFinished.connect(self._loaded)
        base = QUrl.fromLocalFile(str(vendor_path("katex", "index.html")))
        self.setHtml(_HTML, base)

    def show_formula(self, latex):
        self._revision += 1
        self._latex = latex
        if self._ready:
            self._render()

    def _loaded(self, ok):
        self._ready = ok
        if ok:
            self._render()
        else:
            self.error_changed.emit("The local preview could not be loaded.")

    def _render(self):
        revision = self._revision

        def report(result):
            if revision == self._revision:
                self.error_changed.emit(
                    result
                    if isinstance(result, str)
                    else "The local preview is unavailable."
                )

        source = f"window.renderFormula({json.dumps(self._latex)})"
        self.page().runJavaScript(source, report)
