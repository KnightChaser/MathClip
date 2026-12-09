# MathClip

> **English** | [한국어](#한국어)

**MathClip** is a lightweight, **100% offline** Windows desktop utility for capturing mathematical formulas from your screen, recognizing them into clean LaTeX, previewing the rendered math side-by-side, and copying the result to your clipboard.

<p align="center">
  <img src="docs/mathclip-review.png" alt="MathClip v0.2.1 Review Window" width="880" />
</p>

> [!NOTE]
> **Verify before use:** OCR models can occasionally misread symbols, subscripts, or spacing—especially on low-resolution, handwritten, or densely packed formulas. Always compare the **Original capture** against the **Rendered preview** and **LaTeX source** before pasting into important documents.

---

## Major Features & Usability Highlights

- **100% Offline Multi-Engine OCR**:
  - **Pix2Text MFR 1.5 (Bundled)**: Default offline model ready out of the box.
  - **Pix2Text MFR 1.5 (Cached) (Bundled)**: KV-cached variant for faster repeated inference.
  - **PP-FormulaNet_plus-M (Optional)**: Downloadable from the built-in **Model Manager** with SHA-256 verification.
- **Side-by-Side Comparison with Zoom, Pan & Fit**:
  - Inspect **Original capture** and **Rendered preview** side by side with synchronized `-` / `+` zoom, drag-to-pan, and one-click **Fit** controls.
  - Copy the rendered formula directly as an image (`Copy image`) or edit the LaTeX source live.
- **Formatted Multi-Line LaTeX Editor**:
  - Automatically tidies math-mode spacing and formats multi-line environments (`\begin{matrix}`, `\begin{aligned}`, etc.) with clean indentation.
  - One-click **Reset to OCR**, **Copy LaTeX**, **Copy Unicode**, **Copy Markdown inline** (`$...$`), and **Copy Markdown block** (`$$...$$`).
- **Retry & Image Adjustments**:
  - If recognition misses a symbol, click **Retry** or open **Adjust...** to tune contrast, brightness, padding, grayscale, invert colors, auto-contrast, and auto-crop with a live before/after preview.
- **Light, Dark & System Themes + Model Manager + About**:
  - Switch themes on the fly from the toolbar, manage optional OCR models in **Models...**, and check for GitHub releases or view third-party notices in **About**.

---

## Visual Tour

<table>
  <tr>
    <td align="center" width="50%">
      <img src="docs/mathclip-review-hausdorff.png" alt="Complex formula recognition" width="440" /><br />
      <sub><b>Complex notation</b> — Hausdorff measure with underbrace &amp; stacked limits</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/mathclip-review-multiline.jpg" alt="Multi-line formula recognition" width="440" /><br />
      <sub><b>Multi-line formulas</b> — Closure axioms with clean aligned output</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="docs/mathclip-adjustments.png" alt="Retry with adjustments dialog" width="440" /><br />
      <sub><b>Retry with adjustments</b> — Contrast, brightness, padding &amp; auto-crop</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/mathclip-models.png" alt="Model Manager dialog" width="440" /><br />
      <sub><b>Model Manager</b> — Download, verify (SHA-256), and manage optional models</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="docs/mathclip-handwritten-review.jpg" alt="Handwritten formula capture" width="440" /><br />
      <sub><b>Handwritten input</b> — Capture &amp; edit handwritten equations</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/mathclip-about.png" alt="About MathClip dialog" width="440" /><br />
      <sub><b>About &amp; Updates</b> — Markdown third-party notices &amp; manual update check</sub>
    </td>
  </tr>
</table>

---

## Quick Start (Windows)

1. Download the latest release assets from [GitHub Releases (v0.2.1)](https://github.com/KnightChaser/MathClip/releases/tag/v0.2.1).
2. Keep `MathClip.exe` together with `MathClip-third-party-notices.zip` (and verify checksums against `SHA256SUMS.txt` if desired).
3. Launch `MathClip.exe`. Use **Capture area** (or `Ctrl+Alt+M` when available) to select a formula on screen, verify the rendered preview, and copy the LaTeX, Unicode, Markdown, or image.

---

## Build from Source (Developers)

**Prerequisites:** Windows x64, Python 3.12 (x64), and [`uv`](https://docs.astral.sh/uv/).

```powershell
# 1. Sync locked dependencies
uv sync --locked --python 3.12

# 2. Run lint, format check, and unit tests
uv run ruff format --check
uv run ruff check
uv run pytest

# 3. Run from source
uv run python -m mathclip

# 4. Build the standalone Windows one-file executable (dist\MathClip.exe)
.\scripts\build.ps1
```

To build completely offline using already-cached vendor inputs:

```powershell
.\scripts\build.ps1 -Offline
```

---

<a id="한국어"></a>

# MathClip (한국어)

**MathClip**은 화면의 수학 공식을 캡처하여 **100% 오프라인**으로 LaTeX 코드로 인식하고, 원본 캡처와 렌더링된 수식을 나란히 비교·수정한 뒤 클립보드에 복사할 수 있는 가벼운 Windows 데스크톱 유틸리티입니다.

> [!NOTE]
> **사용 전 확인 권장:** OCR 모델은 해상도가 낮거나 필기체이거나 기호가 조밀한 수식에서 일부 기호, 첨자 또는 띄어쓰기를 잘못 인식할 수 있습니다. 중요한 문서에 붙여넣기 전에 반드시 **Original capture**와 **Rendered preview**, **LaTeX source**를 대조해 확인하세요.

## 주요 기능 및 사용성

- **100% 오프라인 멀티 엔진 OCR**:
  - **Pix2Text MFR 1.5 (Bundled)**: 별도 설정 없이 바로 사용할 수 있는 기본 오프라인 모델입니다.
  - **Pix2Text MFR 1.5 (Cached) (Bundled)**: KV 캐시를 활용해 반복 추론 속도를 높인 모델입니다.
  - **PP-FormulaNet_plus-M (Optional)**: 내장 **Model Manager**에서 SHA-256 무결성 검증과 함께 다운로드해 사용할 수 있습니다.
- **나란히 비교 뷰 (확대/축소, 이동, Fit)**:
  - **Original capture**와 **Rendered preview**를 나란히 보며 `-` / `+` 확대·축소, 드래그 이동, **Fit** 버튼으로 수식을 편리하게 대조할 수 있습니다.
  - 렌더링된 수식을 이미지로 바로 복사(`Copy image`)할 수도 있습니다.
- **가독성 높은 멀티라인 LaTeX 편집기**:
  - 수식 공백을 깔끔하게 정리하고 `\begin{matrix}`, `\begin{aligned}` 등 여러 줄 환경을 들여쓰기와 함께 자동 포맷팅합니다.
  - **Reset to OCR**, **Copy LaTeX**, **Copy Unicode**, **Copy Markdown inline** (`$...$`), **Copy Markdown block** (`$$...$$`) 버튼을 제공합니다.
- **재시도 및 이미지 보정 (Retry & Adjustments)**:
  - 인식이 아쉽다면 **Retry** 또는 **Adjust...**를 열어 대비, 밝기, 여백(Padding), 흑백 변환, 색 반전, 자동 대비, 자동 자르기(Auto crop)를 실시간 미리보기로 조정한 뒤 다시 인식할 수 있습니다.
- **테마 전환 · 모델 관리자 · 정보 창**:
  - 상단 툴바에서 Light / Dark / System 테마를 즉시 전환하고, **Models...**에서 추가 모델을 관리하며, **About**에서 업데이트 확인 및 오픈소스 라이선스 안내를 볼 수 있습니다.

## 빠른 시작 (Windows)

1. [GitHub Releases (v0.2.1)](https://github.com/KnightChaser/MathClip/releases/tag/v0.2.1)에서 최신 릴리즈 파일을 다운로드합니다.
2. `MathClip.exe`와 `MathClip-third-party-notices.zip`을 같은 폴더에 두고 실행합니다(필요 시 `SHA256SUMS.txt`로 해시 검증).
3. **Capture area**(또는 `Ctrl+Alt+M`)로 화면의 수식을 드래그해 캡처한 뒤, 렌더링 결과를 확인하고 LaTeX / Unicode / Markdown / 이미지로 복사합니다.

## 소스에서 빌드하기 (개발자용)

**요구 사항:** Windows x64, Python 3.12 (x64), [`uv`](https://docs.astral.sh/uv/)

```powershell
# 1. 잠금된 의존성 동기화
uv sync --locked --python 3.12

# 2. 포맷, 린트 및 단위 테스트 실행
uv run ruff format --check
uv run ruff check
uv run pytest

# 3. 소스에서 직접 실행
uv run python -m mathclip

# 4. Windows 단일 실행 파일 빌드 (dist\MathClip.exe)
.\scripts\build.ps1
```

이미 캐시된 벤더 파일로 완전 오프라인 빌드를 수행하려면 `-Offline` 옵션을 사용하세요:

```powershell
.\scripts\build.ps1 -Offline
```
