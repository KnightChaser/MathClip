# MathClip v0.2.0 — Agentic Development Specification

## 1. Project Overview

- Project: MathClip
- Repository: https://github.com/KnightChaser/MathClip
- Current version: v0.1.2
- Target version: v0.2.0
- Target platform: Windows x64
- Development environment: Python 3.12, uv
- GUI framework: PySide6
- Inference runtime: ONNX Runtime
- Inference device: CPU
- Distribution: PyInstaller standalone single-file executable

MathClip is an offline mathematical OCR utility that converts captured mathematical expressions into editable LaTeX.

The objective of v0.2.0 is to transform the existing single-model OCR utility into a lightweight, extensible, multi-engine mathematical OCR application while preserving its existing simplicity, privacy, reliability, and standalone distribution model.

This is an incremental development project. Do not rewrite the application from scratch.

Treat the actual repository as the source of truth. The architectural descriptions in this specification are proposed directions and must be reconciled with the existing implementation.

Read and follow the existing `AGENTS.md` before performing any development work.

## 2. Primary Objectives

MathClip v0.2.0 shall introduce:

1. OCR retry using the previously captured image without requiring another screen capture.
2. User-controlled image preprocessing for OCR retry.
3. Replacement of the existing Pix2Text MFR 1.5 model with its KV-cached ONNX variant.
4. An extensible OCR engine architecture.
5. Optional downloading and installation of additional compatible OCR models.
6. Model selection through a GUI dropdown.
7. Model descriptions, installation status, and local model management.
8. GUI and usability refinements.
9. Light, Dark, and System appearance modes.
10. An About dialog and centralized version management.
11. A GitHub Releases-based software update checker.
12. Regression testing, CPU benchmarking, and standalone Windows packaging.

Preserve all existing functional capabilities, including screen capture, global hotkeys, system tray operation, LaTeX editing, local rendering, and clipboard output formats.

## 3. Target OCR Models

### 3.1. Pix2Text MFR 1.5 Cached

Status: Mandatory bundled default model.

Upstream:

https://huggingface.co/strangelab/pix2text-mfr-1.5-onnx-cache

Requirements:

- Replace the existing non-cached Pix2Text MFR 1.5 model.
- Use ONNX Runtime with CPUExecutionProvider.
- Implement the required KV-cache decoding logic according to the actual ONNX graph and reference implementation.
- Preserve recognition quality and existing LaTeX normalization behavior.
- Reset all decoding cache state between independent recognition requests.
- Do not bundle both cached and non-cached models in the final release.
- Verify licensing, provenance, artifact integrity, and model compatibility before replacement.
- Preserve the original model during development until the replacement has been validated.

The cached model must be included in MathClip.exe and must work without an internet connection.

### 3.2. PP-FormulaNet_plus-M

Status: Optional downloadable model, subject to compatibility verification.

Official model:

https://huggingface.co/PaddlePaddle/PP-FormulaNet_plus-M

Candidate ONNX distribution:

https://huggingface.co/opendatalab/MinerU-4_models_onnx/tree/main/MFR/pp_formulanet_plus_m

Requirements:

- Use an existing, verifiable ONNX distribution.
- Verify the exact model graph, required artifacts, preprocessing, tokenizer, and postprocessing.
- Do not introduce PaddlePaddle as a production dependency.
- Do not perform an independent ONNX export.
- Verify Windows x64 CPU compatibility.
- Verify the licensing and provenance of the converted model.
- Install only upon explicit user request.
- Provide an accurate model description without making unverified accuracy or performance claims.

If compatibility, licensing, or integrity cannot be established, omit this model and document the blocker.

### 3.3. RapidLaTeXOCR

Status: Optional downloadable model, subject to compatibility verification.

Upstream:

https://github.com/RapidAI/RapidLaTeXOCR

Requirements:

- Reuse the existing ONNX-based recognition pipeline where practical.
- Inspect the actual upstream inference implementation and required model artifacts.
- Minimize additional runtime dependencies.
- Verify the licensing of both the inference implementation and the model weights.
- Verify Windows x64 CPU compatibility.
- Pin all required artifacts to immutable revisions and SHA-256 digests.
- Do not perform model conversion or training.

If the model cannot be integrated cleanly into the approved architecture, omit it and document the blocker.

### 3.4. Excluded Models

The following models are explicitly excluded from v0.2.0:

- PP-FormulaNet_plus-S
- CoCa LaTeX-OCR 67M
- UniMERNet
- TexTeller
- Other unapproved OCR models

Do not investigate, convert, or integrate these models as part of the current release.

## 4. Architectural Principles

### 4.1. OCR Engine Abstraction

Introduce a common OCR engine interface that separates model-specific inference logic from the GUI.

The conceptual interface is:

```python
from typing import Protocol
from PIL import Image


class OCREngine(Protocol):
    model_id: str

    def recognize(self, image: Image.Image) -> str:
        ...

    def close(self) -> None:
        ...
```

Adapt the exact interface to the existing codebase when necessary.

The architecture should support:

- Model-specific preprocessing.
- Model-specific inference.
- Model-specific token decoding and postprocessing.
- Lazy model initialization.
- Reuse of initialized inference sessions.
- Safe engine switching.
- Explicit engine lifecycle management.
- Consistent error handling.
- CPU-only inference.
- Background execution without blocking the GUI.

Prefer keeping only one active OCR engine in memory at a time.

Do not introduce unnecessary abstraction layers, plugin frameworks, dependency injection frameworks, or generalized AI inference infrastructure.

### 4.2. OCR Worker

All potentially expensive OCR operations must execute outside the GUI thread.

Preserve or improve the existing Qt worker architecture.

Requirements:

- Prevent concurrent recognition requests.
- Associate each request with its image, selected model, and preprocessing configuration.
- Prevent stale OCR results from overwriting a newer review session.
- Prevent unsafe engine switching during inference.
- Handle initialization and inference failures gracefully.
- Maintain responsive GUI behavior.
- Release model resources safely when switching engines.

### 4.3. Proposed Package Structure

The following structure is a recommendation, not a mandatory requirement to create every file.

```text
mathclip/
├── app.py
├── capture.py
├── latex.py
├── outputs.py
├── preview.py
├── settings.py
├── version.py
├── updater.py
├── ocr/
│   ├── __init__.py
│   ├── base.py
│   ├── manager.py
│   ├── registry.py
│   ├── worker.py
│   ├── preprocessing.py
│   ├── pix2text_cached.py
│   ├── pp_formulanet.py
│   └── rapid_latex.py
├── models/
│   ├── __init__.py
│   ├── catalog.json
│   ├── store.py
│   └── downloader.py
└── ui/
    ├── __init__.py
    ├── model_manager.py
    ├── about.py
    └── theme.py
```

Avoid creating empty modules or placeholder implementations merely to match this structure.

## 5. Retry and Image Preprocessing

### 5.1. Original Image Preservation

Preserve an independent copy of the original captured image throughout the current review session.

The original image must remain unchanged by:

- OCR inference.
- Model switching.
- Image preprocessing.
- Retry operations.
- LaTeX editing.
- OCR failures.

Do not attempt to reconstruct the original image from a scaled GUI preview.

### 5.2. Retry Behavior

Provide two related actions:

**Retry**

Run recognition again using the preserved original capture and the currently selected OCR model.

**Retry with adjustments...**

Open an image preprocessing dialog that allows the user to modify the OCR input before retrying.

Retry must not invoke the screen capture overlay.

Retry must not modify the clipboard.

If the user has manually edited the LaTeX source, obtain confirmation before replacing those edits with a new OCR result.

If recognition fails, preserve the original image, previous valid OCR result, and manually edited LaTeX source.

The existing Reset to OCR action must remain separate from Retry.

### 5.3. Preprocessing Options

Implement preprocessing using Pillow and other existing approved dependencies.

Required options:

- Contrast adjustment.
- Brightness adjustment.
- Color inversion.
- Grayscale conversion.
- Automatic contrast enhancement.
- Automatic whitespace cropping.
- Adjustable image padding.
- Reset adjustments.

Provide original and processed image previews.

Suggested adjustment ranges:

| Parameter     | Range   | Default |
| ------------- | ------- | ------- |
| Contrast      | 50–250% | 100%    |
| Brightness    | 50–150% | 100%    |
| Padding       | 0–64 px | 0 px    |
| Inversion     | On/Off  | Off     |
| Grayscale     | On/Off  | Off     |
| Auto contrast | On/Off  | Off     |
| Auto crop     | On/Off  | Off     |

The default preprocessing configuration must preserve the original input.

Define and document a deterministic preprocessing operation order.

Model-specific mandatory preprocessing must occur after optional user-controlled adjustments.

Automatic cropping must handle blank images, dark backgrounds, transparent images, and low-contrast expressions without accidentally removing mathematical symbols.

Do not introduce OpenCV or another large dependency solely for basic image adjustments.

## 6. Model Catalog and Management

### 6.1. Model Catalog

Maintain a trusted local catalog of supported models.

Each model entry should contain:

- Stable model ID.
- Display name.
- Description.
- Engine implementation identifier.
- Bundled or optional status.
- Upstream repository.
- Immutable model revision.
- Model license.
- Required artifact filenames.
- Download URLs.
- Expected file sizes.
- SHA-256 digests.
- Total installation size.
- Supported runtime and device.

All production download entries must contain verified values.

Never invent checksums, revision identifiers, artifact filenames, or model capabilities.

Do not expose unverified or placeholder entries as installable models.

### 6.2. Local Storage

Use a persistent per-user application data directory for optional models.

Recommended Windows layout:

```text
%LOCALAPPDATA%\MathClip\
├── settings.json
├── models\
│   ├── pp-formulanet-plus-m\
│   │   └── revision\
│   └── rapid-latex-ocr\
│       └── revision\
└── downloads\
```

Do not store optional models inside PyInstaller's temporary extraction directory.

Do not modify the bundled default model at runtime.

Model selection and user preferences should persist across application restarts.

### 6.3. Download Security and Integrity

Model installation must be explicitly initiated by the user.

Required behavior:

- Show expected download size.
- Check available disk space.
- Download asynchronously.
- Display progress.
- Support cancellation.
- Use temporary or staging files.
- Verify expected file sizes and SHA-256 digests.
- Validate all required artifacts.
- Install atomically after successful verification.
- Reject corrupted or incomplete installations.
- Handle interrupted downloads and cleanup safely.
- Prevent path traversal and writes outside the designated model directory.

Only approved, pinned model artifacts may be downloaded.

Do not execute downloaded Python code, untrusted serialization formats, remote custom model code, or arbitrary executable files.

Downloaded model files must never contain user capture data.

### 6.4. Model Lifecycle

Model states should distinguish at least:

- Bundled.
- Not installed.
- Downloading.
- Verifying.
- Installed.
- Corrupted or unavailable.

The bundled model cannot be deleted.

If an active optional model is removed, safely release its resources and switch to the bundled default.

If a saved model selection becomes unavailable, fall back to the bundled model and inform the user.

## 7. GUI Requirements

Preserve the existing review-oriented layout.

The main window should provide:

- Capture area button.
- Retry button.
- Retry with adjustments action.
- OCR model dropdown.
- Model Manager action.
- Original capture panel.
- Rendered preview panel.
- Editable LaTeX source.
- Existing clipboard output actions.
- OCR status indicator.
- Active model identification.
- Inference duration after successful recognition.
- About and update-checking actions.

The model dropdown should provide concise model descriptions and installation status through labels, tooltips, or an adjacent description area.

Selecting a different installed model must not automatically overwrite the current LaTeX source.

Uninstalled models must not be used for recognition until installation and verification succeed.

The Model Manager should provide:

- Model name and description.
- Installation status.
- Download size.
- License and upstream source.
- Install, Cancel, Remove, and Repair actions where applicable.

Preserve accessible keyboard navigation and existing global capture shortcuts.

Support Light, Dark, and System themes without introducing an external GUI framework.

Maintain compatibility with Windows high-DPI and multi-monitor configurations.

Avoid unnecessary animation and excessive UI complexity.

## 8. About and Version Management

Introduce a single authoritative application version source.

The About dialog should display:

- MathClip logo and name.
- Current application version.
- Developer: KnightChaser.
- Application description.
- Repository link.
- GitHub Releases link.
- Third-party licensing information.
- Check for updates action.

Repository:

https://github.com/KnightChaser/MathClip

Ensure that the application version, packaging metadata, release documentation, and About dialog remain consistent.

Do not invent an application license if the repository does not currently define one.

## 9. Software Update Checker

Use the public GitHub Releases API:

```http
GET https://api.github.com/repos/KnightChaser/MathClip/releases/latest
```

The update checker must:

- Execute asynchronously.
- Use HTTPS.
- Apply explicit connection and response timeouts.
- Compare versions numerically rather than lexicographically.
- Ignore prerelease versions by default.
- Handle malformed responses, HTTP errors, network failures, and rate limits.
- Display the installed and latest available versions.
- Open the official GitHub Releases page upon user request.

Required result states:

- Up to date.
- Update available.
- Update check failed.

Manual update checking is required.

Automatic update checking is optional, disabled by default, and limited to at most one automatic check per 24 hours.

Do not embed GitHub credentials or personal access tokens.

Do not automatically download, install, or replace the application executable.

Update-checking failures must not interfere with offline OCR functionality.

## 10. Security, Privacy, and Dependency Policy

### Approved production approach

- Python 3.12 x64.
- ONNX Runtime.
- CPUExecutionProvider.
- PySide6.
- Pillow.
- NumPy.
- Existing tokenizer infrastructure.
- Existing local KaTeX rendering infrastructure.
- Python standard library wherever practical.

### Mandatory restrictions

- All OCR inference must remain local and offline.
- Never upload captured screenshots, LaTeX source, or recognition results.
- Do not introduce telemetry or analytics.
- Do not perform unexpected network requests.
- Network access is permitted only for explicitly authorized model downloads and update checks.
- Preserve SHA-256 verification of vendor resources.
- Pin model artifacts to immutable upstream revisions.
- Keep model weights, downloaded artifacts, build outputs, and temporary files out of Git.
- Do not introduce production dependencies without justification and approval.
- Preserve the standalone Windows executable distribution model.
- Preserve the existing third-party licensing and attribution obligations.
- Write code, comments, and project documentation in English.
- Preserve existing repository conventions and AGENTS.md requirements.

## 11. Explicit Non-goals

The following are outside the scope of v0.2.0:

- OCR model training or fine-tuning.
- Independent ONNX model export or conversion.
- GPU inference support.
- Production integration of PyTorch, TensorFlow, PaddlePaddle, or Transformers.
- Arbitrary user-supplied OCR models.
- Third-party inference plugins.
- Cloud OCR or external inference APIs.
- Automatic executable replacement.
- Automatic software installation.
- General-purpose image editing.
- Persistent screenshot history.
- Unnecessary architectural rewrites.
- Integration of OCR models outside the approved model list.

When an optional model cannot satisfy the compatibility, licensing, or integrity requirements, omit it rather than expanding the project scope.

## 12. Development Roadmap

Execute tasks individually and in dependency order.

Difficulty ratings are relative implementation estimates, not time or token budgets.

| ID  | Task                                          | Difficulty | Dependencies         |
| --- | --------------------------------------------- | ---------: | -------------------- |
| T00 | Baseline and Model Compatibility Verification |        3/5 | None                 |
| T01 | Retry and Image Preprocessing                 |        2/5 | T00                  |
| T02 | OCR Engine Architecture                       |        3/5 | T01                  |
| T03 | Pix2Text Cached Migration                     |        4/5 | T02                  |
| T04 | Model Catalog and Downloader                  |        3/5 | T02                  |
| T05 | PP-FormulaNet_plus-M Integration              |        3/5 | T03, T04             |
| T06 | RapidLaTeXOCR Integration                     |        2/5 | T03, T04             |
| T07 | Model Selector and Model Manager UI           |        2/5 | T03–T06              |
| T08 | GUI Refinement                                |        2/5 | T07                  |
| T09 | About and Version Management                  |        1/5 | T00                  |
| T10 | GitHub Update Checker                         |        2/5 | T09                  |
| T11 | Verification and Release Packaging            |        3/5 | All applicable tasks |

T05 and T06 may be formally marked as skipped if compatibility validation fails and the user accepts the omission.

A skipped optional model task must not prevent downstream development.

At least one additional OCR model should be validated and supported before declaring the multi-engine release complete. If neither optional model passes verification, report the release blocker and request a scope decision.

### T00 — Baseline and Model Compatibility Verification

Scope:

- Inspect the existing repository.
- Understand the existing architecture.
- Establish the current baseline.
- Evaluate the three approved OCR models.
- Identify technical, licensing, and packaging risks.
- Refine the implementation plan.

Deliverable:

A repository-specific technical analysis and compatibility report.

No application implementation changes.

### T01 — Retry and Image Preprocessing

Scope:

- Preserve the original captured image.
- Separate capture and recognition request handling.
- Implement Retry.
- Implement adjustable preprocessing and preview.
- Protect manually edited LaTeX source.

Acceptance criteria:

- Retry works without a new screen capture.
- Original image remains unchanged.
- Existing capture and clipboard behavior remains intact.
- Failed retries preserve previous valid results.
- Preprocessing has deterministic and tested behavior.

### T02 — OCR Engine Architecture

Scope:

- Introduce the common engine interface.
- Implement engine registry and manager.
- Adapt the existing OCR worker.
- Preserve current Pix2Text functionality.

Acceptance criteria:

- Existing OCR works through the new abstraction.
- GUI code does not depend directly on model-specific implementations.
- Model lifecycle and failure handling are tested.

### T03 — Pix2Text Cached Migration

Scope:

- Implement cached ONNX inference.
- Validate decoding and cache lifecycle.
- Update pinned vendor artifacts.
- Update packaging configuration.

Acceptance criteria:

- Cached model runs on Windows x64 CPU.
- No cache state leaks between independent requests.
- Recognition quality is compared against the original model.
- Warm inference performance is measured.
- The cached model becomes the bundled default only after successful validation.
- The original non-cached model is removed from final packaging.

### T04 — Model Catalog and Downloader

Scope:

- Implement catalog validation.
- Implement persistent model storage.
- Implement asynchronous downloads.
- Implement verification, cancellation, removal, and repair.

Acceptance criteria:

- Invalid and incomplete models cannot be loaded.
- Installation survives application restarts.
- Downloads are verified against pinned SHA-256 digests.
- The default model cannot be removed.

### T05 — PP-FormulaNet_plus-M Integration

Scope:

- Integrate the verified existing ONNX model.
- Implement model-specific preprocessing and decoding.
- Register the optional model.

Acceptance criteria:

- Recognition succeeds with CPUExecutionProvider.
- Required artifacts and licenses are verified.
- No PaddlePaddle or PyTorch runtime dependency is introduced.
- Model works offline after installation.

Otherwise, report the blocker and propose skipping this task.

### T06 — RapidLaTeXOCR Integration

Scope:

- Integrate the verified RapidLaTeXOCR ONNX pipeline.
- Implement model-specific preprocessing and decoding.
- Register the optional model.

Acceptance criteria:

- Recognition succeeds on Windows x64 CPU.
- Model integrity and licensing are verified.
- No unapproved runtime dependencies are introduced.
- Model works offline after installation.

Otherwise, report the blocker and propose skipping this task.

### T07 — Model Selector and Model Manager UI

Scope:

- Add the model dropdown.
- Add model descriptions and installation status.
- Implement Model Manager dialog.
- Persist model selection.
- Apply the selected engine to Capture and Retry.

Acceptance criteria:

- Users can switch between installed OCR models.
- Uninstalled models cannot be used prematurely.
- Model selection persists.
- Engine switching does not overwrite existing review results.
- Missing or removed models trigger safe fallback behavior.

### T08 — GUI Refinement

Scope:

- Improve layout, spacing, typography, and visual hierarchy.
- Implement Light, Dark, and System themes.
- Improve status messages and accessibility.
- Preserve the existing review workflow.

Acceptance criteria:

- Existing functionality remains accessible.
- Themes apply consistently to the GUI and preview.
- UI remains usable under high-DPI configurations.
- No unnecessary GUI dependency is introduced.

### T09 — About and Version Management

Scope:

- Centralize version information.
- Implement About dialog.
- Expose repository, releases, and licensing information.

Acceptance criteria:

- Version information is consistent.
- Project links work.
- Third-party attributions remain accessible.

### T10 — GitHub Update Checker

Scope:

- Implement asynchronous release checks.
- Implement stable-version comparison.
- Implement result and error states.
- Open the official releases page.

Acceptance criteria:

- Up-to-date and update-available states work correctly.
- Network failures do not block the GUI or OCR.
- Version comparisons are tested.
- No automatic installation occurs.

### T11 — Verification and Release Packaging

Scope:

- Run regression tests.
- Benchmark all successfully integrated OCR engines.
- Verify offline operation.
- Verify clean Windows execution.
- Build the standalone executable.
- Update documentation and release artifacts.

Acceptance criteria:

- Existing features pass regression tests.
- Default OCR works without internet access.
- Optional installed models work offline.
- Model switching and Retry work correctly.
- Single-file Windows x64 executable is verified.
- Unapproved models and runtimes are not bundled.
- SHA-256 release checksums are generated.
- README, THIRD_PARTY, verification documentation, and version metadata are updated.
- Known limitations are accurately documented.

Do not publish the release without explicit user authorization.

## 13. Testing and Benchmarking Requirements

Use representative mathematical expressions, including:

- Basic arithmetic and algebra.
- Fractions and nested radicals.
- Superscripts and subscripts.
- Limits and summations.
- Single and multiple integrals.
- Matrices and piecewise functions.
- Set theory notation.
- Topology and measure theory notation.
- Blackboard bold, calligraphic, and Fraktur symbols.
- Dark-background expressions.
- Low-contrast screenshots.
- Handwritten mathematical expressions.

Record where practical:

- Cold-start initialization latency.
- Warm inference latency.
- Median and P95 inference latency.
- Peak memory consumption.
- Model artifact size.
- Recognition success rate.
- Normalized LaTeX exact-match rate.
- Rendering success rate.

Use the same input images and hardware configuration when comparing models.

Do not interpret rendering success as proof of mathematical correctness.

Do not fabricate measurements or report upstream benchmark results as locally reproduced measurements.

Use deterministic test fixtures where appropriate.

## 14. Agentic Task Execution Protocol

Only execute the task explicitly authorized by the user.

For each authorized task:

1. Read the existing relevant implementation.
2. Identify dependencies and affected files.
3. Explain the intended implementation approach.
4. Make only changes necessary for the current task.
5. Run relevant tests and verification commands.
6. Review the resulting changes.
7. Produce a checkpoint report.
8. Stop execution.

Do not automatically proceed to the next task.

Do not automatically commit, push, tag, publish, or deploy changes.

Do not silently expand task scope to address unrelated issues.

When a blocker occurs:

- Investigate reasonable solutions within the approved scope.
- Record the actual blocker.
- Describe available alternatives.
- Request approval before introducing new dependencies or materially changing the architecture.

### Mandatory Checkpoint Report Format

```text
TASK ID:
TASK TITLE:

STATUS:
COMPLETED / PARTIALLY COMPLETED / BLOCKED / SKIPPED

SUMMARY:

IMPLEMENTED OR INVESTIGATED:

FILES ADDED:

FILES MODIFIED:

FILES REMOVED:

ARCHITECTURAL DECISIONS:

DEPENDENCY CHANGES:

TESTS EXECUTED:

ACTUAL TEST RESULTS:

BUILD VERIFICATION:

SECURITY AND LICENSING FINDINGS:

KNOWN LIMITATIONS:

UNRESOLVED BLOCKERS:

RECOMMENDED NEXT TASK:
```

Explicitly distinguish verified facts, assumptions, recommendations, and untested behavior.

Never claim that a Windows build, inference test, or benchmark passed unless it was actually executed.

Stop after producing the checkpoint report and wait for explicit authorization.

---

## 15. CURRENT AUTHORIZED TASK

**Execute T00 only: Baseline and Model Compatibility Verification.**

This initial task is analytical and investigative.

Do not begin implementing v0.2.0 features.

### Step 1 — Inspect the repository

Read and analyze:

- `AGENTS.md`
- `README.md`
- `THIRD_PARTY.md`
- `pyproject.toml`
- `uv.lock`
- `vendor-lock.json`
- `launcher.py`
- `mathclip/app.py`
- `mathclip/ocr.py`
- `mathclip/capture.py`
- `mathclip/preview.py`
- `mathclip/latex.py`
- `mathclip/outputs.py`
- `scripts/vendor.py`
- `scripts/build.ps1`
- `packaging/MathClip.spec`
- Existing tests.
- Existing verification documentation.
- Any additional relevant files discovered during inspection.

Determine the current Git branch, commit, application version, and working-tree status.

Do not overwrite or revert existing user changes.

### Step 2 — Analyze the existing application architecture

Explain the current:

- Application initialization process.
- Screen capture lifecycle.
- Original image ownership and lifetime.
- OCR request lifecycle.
- OCR worker thread behavior.
- Pix2Text inference and token decoding.
- Model initialization and reuse.
- LaTeX normalization.
- Local rendering pipeline.
- Clipboard output behavior.
- System tray and global hotkey integration.
- Model vendoring and checksum verification.
- PyInstaller packaging process.

Identify where each v0.2.0 feature should be integrated.

Identify potential concurrency, resource-management, regression, or packaging risks.

### Step 3 — Establish the baseline

Inspect the current Python environment and installed dependencies.

Where practical, execute the existing verification commands:

```powershell
uv sync --locked --python 3.12
uv run --no-sync python -m unittest discover -s tests -v
uv run --no-sync ruff check .
uv run --no-sync ruff format --check .
```

Verify the currently vendored model artifacts where available.

Inspect or run the existing application entry point if the environment permits.

If existing model files and suitable test images are available, measure baseline OCR initialization and warm inference performance.

Do not install unapproved packages.

Do not modify `pyproject.toml` or `uv.lock`.

Do not silently repair existing failures.

If a test cannot be executed, record the reason.

Network-dependent environment synchronization or model downloads must not occur without the necessary authorization. Prefer existing local caches during baseline verification.

### Step 4 — Investigate the three approved OCR models

Evaluate only:

1. Pix2Text MFR 1.5 Cached.
2. PP-FormulaNet_plus-M ONNX.
3. RapidLaTeXOCR.

For each model, determine:

- Exact upstream source.
- Available immutable revision.
- License and provenance.
- Required model artifacts.
- Artifact sizes.
- Availability of trustworthy SHA-256 digests.
- ONNX graph inputs and outputs.
- ONNX opset and runtime compatibility.
- Required image preprocessing.
- Required tokenizer and postprocessing.
- Autoregressive decoding requirements.
- Required external dependencies.
- Windows x64 CPU feasibility.
- Integration effort.
- PyInstaller packaging impact.
- Expected storage and memory implications.
- Known limitations.
- Recommended integration approach.

For Pix2Text Cached, specifically investigate:

- Differences between the existing decoder and cached decoder.
- Initial decoding branch.
- Subsequent cached decoding branch.
- KV-cache tensor names, shapes, and dtypes.
- Cache initialization and reset requirements.
- Compatibility with the existing encoder and tokenizer.
- Potential changes required in vendor-lock.json and the packaging specification.

For PP-FormulaNet_plus-M and RapidLaTeXOCR, determine whether integration can be completed without model conversion and without introducing unapproved production runtimes.

Inspect public metadata and reference implementations first.

If downloading model artifacts is necessary for an isolated compatibility test, obtain authorization when required, use temporary external storage, verify provenance and integrity, and do not add those artifacts to the repository.

Do not execute untrusted upstream Python scripts.

Do not perform ONNX export, model training, quantization, or architectural conversion.

### Step 5 — Produce a compatibility verdict

Classify each model using one of the following:

- VERIFIED COMPATIBLE: Required compatibility and integrity checks have actually passed.
- LIKELY COMPATIBLE: Available evidence supports integration, but local execution verification remains incomplete.
- BLOCKED: A specific unresolved requirement prevents safe integration.
- REJECTED: The model conflicts with the approved project scope.

Do not confuse upstream CPU support with demonstrated compatibility in the existing MathClip environment.

### Step 6 — Produce the technical implementation plan

Based on the actual repository analysis, report:

- Existing architecture summary.
- Current baseline test results.
- Model compatibility matrix.
- Recommended OCR engine architecture.
- Recommended model storage and integrity design.
- Retry and preprocessing integration points.
- Expected modifications to existing files.
- Necessary new modules.
- Potential dependency changes.
- Security and licensing considerations.
- Revised task dependencies, if necessary.
- Risks and release blockers.
- Recommended implementation approach for T01.

If the proposed architecture differs from this specification, explain why and request approval before implementation.

### Step 7 — Stop

T00 is complete when the technical analysis and compatibility report have been delivered.

Do not:

- Implement Retry.
- Refactor the OCR engine.
- Replace the bundled model.
- Add model download functionality.
- Change the GUI.
- Implement the update checker.
- Change application version metadata.
- Create a release.
- Begin T01.

Do not modify tracked application source files during T00.

Use temporary external locations for any authorized exploratory tests.

Deliver the analysis using the mandatory checkpoint report format.

**Stop immediately after reporting T00 results and wait for the user's explicit authorization to proceed.**
