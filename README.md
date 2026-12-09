<img src="mathclip/assets/mathclip.png" alt="MathClip logo" width="128">

# MathClip

MathClip is a Windows utility that turns formulas on your screen into editable
LaTeX. It is useful when a PDF, slide, or web page only gives you a rendered
formula. Recognition and preview run locally.

[English](#english) · [한국어](#한국어)

![MathClip showing the original capture, rendered preview, LaTeX editor, and copy buttons](docs/mathclip-review.png)

**Handwritten OCR.** The same integral, handwritten twice.

| Lower limit misread as `-x` | Lower limit correctly read as `-\infty` |
| --- | --- |
| ![Handwritten integral with the lower limit rendered as minus x](docs/mathclip-handwritten-review.png) | ![Handwritten integral with the lower limit rendered as minus infinity](docs/mathclip-handwritten-correct.png) |

Compare the rendered preview with the original before copying, and correct
any misread symbols in **LaTeX source**.

## English

### Get started

Download `MathClip.exe` from [Releases](https://github.com/KnightChaser/MathClip/releases/tag/v0.2.0)
and run it on Windows x64. MathClip was tested on Windows 11. The executable
includes its runtime and model, so running it requires no network connection
or separate Python, Node.js, or TeX installation.

1. Click **Capture area** or press **Ctrl+Alt+M** and drag around one formula.
   Press **Esc** to cancel the capture.
2. Compare the **Original capture** and **Rendered preview**. Edit the
   **LaTeX source** if the OCR missed a character, a symbol, or a group.
   Use **Retry** or **Retry with adjustments…** to re-run OCR on the original
   capture (with optional contrast, brightness, inversion, grayscale,
   auto-contrast, auto-crop, and padding) without capturing again.
   Use **Reset to OCR** to restore the original transcription.
3. Switch between the bundled **Pix2Text MFR 1.5** (default), **Pix2Text MFR 1.5 (Cached)**,
   or optional downloadable **PP-FormulaNet_plus-M** via the model dropdown and
   **Models…** manager. Choose **System**, **Light**, or **Dark** appearance
   from the theme selector, and use **About** to view third-party notices or
   check for updates.
4. Choose the copy format you need:

   | Button | Clipboard output |
   | --- | --- |
   | **Copy LaTeX** | The current LaTeX source |
   | **Copy Unicode** | Plain text for supported formulas. Layout or styling loss requires confirmation. Unsupported formulas leave the clipboard unchanged. |
   | **Copy Markdown inline** | Inline math wrapped in single dollar signs |
   | **Copy Markdown block** | Display math wrapped in double dollar signs on separate lines |
   | **Copy image** | The whole rendered formula on a white background, with padding. It includes portions outside the visible preview. |

The close button hides MathClip in the system tray so the capture shortcut
stays available. Choose **Exit** from the tray menu to quit. OCR can produce
valid LaTeX that differs from the screenshot, so review the result before
using it.

### Build from source

Use 64-bit Windows and PowerShell. Install [uv](https://docs.astral.sh/uv/)
if needed, then reopen PowerShell:

```powershell
winget install --id astral-sh.uv -e
```

From the repository root:

```powershell
.\scripts\build.ps1
```

The script uses Python 3.12, installs the versions in `uv.lock`, fetches the
pinned model and renderer assets, and verifies their SHA-256 hashes against
`vendor-lock.json`. A first build needs internet access if dependencies or
assets are missing. After they are cached, use `.\scripts\build.ps1 -Offline`.
If your uv executable is outside PATH, pass its full path with `-Uv`.
Before rebuilding, exit MathClip from the tray so Windows can replace the EXE.

The result is `dist\MathClip.exe`. Build output includes the absolute path,
size, and SHA-1, SHA-256, and SHA-512 digests. The same digests are written to
`dist\MathClip.sha1`, `dist\MathClip.sha256`, and `dist\MathClip.sha512`.
For a downloaded EXE, use `Get-FileHash .\MathClip.exe -Algorithm SHA256`
and compare it with the first field in the matching `MathClip.sha256` release asset.
SHA-1 is provided for compatibility.

### Dependencies

| Component | What MathClip uses it for |
| --- | --- |
| Python 3.12 and uv | Build environment and dependency management. The packaged EXE includes Python. |
| Pix2Text MFR 1.5, ONNX Runtime, and tokenizers | OCR model, local CPU inference, and decoding into LaTeX |
| PySide6, Qt Widgets, Qt WebEngine, and Qt PDF | Windows review interface, local preview, and full-formula image export |
| KaTeX | Rendering LaTeX with bundled scripts, styles, and fonts |
| Pillow and NumPy | Image capture and OCR image preparation |
| PyInstaller | Bundling the app and its runtime dependencies into one EXE. Supporting files are extracted to a temporary folder at runtime. |

See [third-party resources](THIRD_PARTY.md) for upstream projects, source,
and licensing information. To run the source and check changes:

```powershell
uv sync --locked --python 3.12
uv run --no-sync python scripts/vendor.py
uv run --no-sync python launcher.py
uv run --no-sync python -m unittest discover -s tests -v
uv run --no-sync ruff check .
uv run --no-sync ruff format --check .
```

## 한국어

### 무엇을 하는 프로그램인가요?

MathClip은 화면에 표시된 수식을 캡처해 편집 가능한 LaTeX로 변환하는 Windows
유틸리티입니다. PDF나 발표 자료, 웹페이지에서 수식 원본을 복사하기 어려울 때
쓸 수 있습니다. 수식 인식과 미리보기는 PC에서 처리합니다.

### 사용법

[릴리스](https://github.com/KnightChaser/MathClip/releases/tag/v0.2.0)에서
`MathClip.exe`를 내려받아 Windows x64에서 실행하세요. Windows 11에서
동작을 확인했습니다. 실행 파일에 런타임과 모델이 포함되어 있어 인터넷
연결이나 별도의 Python, Node.js, TeX 설치 없이 사용할 수 있습니다.

1. **Capture area**를 누르거나 **Ctrl+Alt+M**을 누른 뒤 수식 하나를
   드래그해 선택합니다. 캡처를 취소하려면 **Esc**를 누릅니다.
2. 왼쪽 **Original capture**와 오른쪽 **Rendered preview**를 비교합니다.
   인식 결과에 잘못된 글자, 기호, 괄호가 있으면 **LaTeX source**에서
   수정합니다. **Reset to OCR**로 최초 인식 결과를 불러올 수 있습니다.
3. 필요한 형식으로 복사합니다.

   | 버튼 | 클립보드에 복사되는 내용 |
   | --- | --- |
   | **Copy LaTeX** | 편집기에 있는 LaTeX 소스 |
   | **Copy Unicode** | 지원되는 수식의 일반 텍스트 표현. 배치나 글꼴 정보가 사라지는 경우 확인을 요청합니다. 미지원 수식은 기존 클립보드를 유지합니다. |
   | **Copy Markdown inline** | 수식 양쪽에 달러 기호 하나씩 붙인 인라인 수식 |
   | **Copy Markdown block** | 위아래 줄에 달러 기호 두 개씩 붙인 블록 수식 |
   | **Copy image** | 흰 배경과 여백이 있는 수식 이미지. 미리보기 영역을 넘어가는 부분도 포함합니다. |

창의 닫기 버튼을 누르면 단축키를 계속 쓸 수 있도록 시스템 트레이에
남습니다. 프로그램을 종료하려면 트레이 메뉴에서 **Exit**를 선택하세요.
OCR 결과가 정상적으로 렌더링되더라도 원본과 다른 기호가 들어갈 수 있으니
복사 전에 비교해 주세요.

### 소스에서 빌드하기

64비트 Windows와 PowerShell을 사용합니다.
[uv](https://docs.astral.sh/uv/)가 없다면 설치한 다음 PowerShell을 새로 엽니다.

```powershell
winget install --id astral-sh.uv -e
```

저장소 루트에서 실행합니다.

```powershell
.\scripts\build.ps1
```

스크립트가 Python 3.12와 `uv.lock`에 고정된 패키지를 준비합니다.
모델과 렌더러를 내려받아 `vendor-lock.json`의 SHA-256으로 확인한 뒤
`dist\MathClip.exe`를 만듭니다. 처음 빌드할 때 누락된 패키지나 리소스를
받으려면 인터넷 연결이 필요합니다. 캐시가 준비된 뒤에는
`.\scripts\build.ps1 -Offline`으로 빌드할 수 있습니다.
uv가 PATH에 없다면 `-Uv`로 실행 파일의 절대 경로를 지정하세요.
다시 빌드할 때는 기존 MathClip을 트레이에서 종료해야 EXE를 교체할 수 있습니다.

빌드가 끝나면 콘솔에 EXE의 경로와 크기, SHA-1·SHA-256·SHA-512가 표시됩니다.
같은 값이 `dist\MathClip.sha1`, `dist\MathClip.sha256`, `dist\MathClip.sha512`
에도 저장됩니다. 내려받은 EXE를 검증할 때는
`Get-FileHash .\MathClip.exe -Algorithm SHA256`의 결과를 같은 릴리스에
있는 `MathClip.sha256` 파일의 첫 번째 값과 비교하세요. SHA-1은 호환성
목적으로 제공합니다.

### 외부 의존성

| 구성 요소 | 역할 |
| --- | --- |
| Python 3.12, uv | 빌드 환경과 패키지 관리. 배포 EXE에는 Python 런타임이 포함됩니다. |
| Pix2Text MFR 1.5, ONNX Runtime, tokenizers | 수식 인식, 로컬 CPU 추론, LaTeX 문자열 복원 |
| PySide6, Qt Widgets, Qt WebEngine, Qt PDF | Windows 검토 창, 로컬 수식 미리보기, 전체 수식의 이미지 출력 |
| KaTeX | 로컬 스크립트·스타일·글꼴을 이용한 LaTeX 렌더링 |
| Pillow, NumPy | 이미지 캡처와 OCR 입력 준비 |
| PyInstaller | 프로그램과 런타임을 단일 EXE로 묶습니다. 실행 시 지원 파일을 임시 폴더에 풉니다. |

각 프로젝트의 출처와 라이선스는 [외부 의존성 안내](THIRD_PARTY.md)에서
확인할 수 있습니다. 소스 실행과 테스트는 위 영문 개발 명령을 그대로
사용하면 됩니다.
