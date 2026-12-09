# MathClip v0.2.1 — UI/UX Polish after v0.2.0 major upgrade

## 1. Objective

MathClip v0.2.0 has reached the pre-packaging stage following the implementation of the main development roadmap.

The purpose of this refinement phase is to improve visual consistency, layout behavior, usability, information hierarchy, and overall desktop application quality.

This is a UI/UX refinement phase, not a new feature development phase.

Preserve the existing OCR engines, inference behavior, model management, image processing algorithms, update checker, clipboard output formats, and other functional subsystems.

Use the existing PySide6, Qt, and KaTeX infrastructure. Do not introduce a new GUI framework or unnecessary dependencies.

Read the existing `AGENTS.md`, development specification, and relevant source files before making changes.

Inspect the actual current implementation rather than relying exclusively on previously proposed architecture.

## 2. Mandatory Git and Execution Policy

Apply the following policy throughout this refinement phase:

**One independently defined improvement = one Git commit.**

Each task below must produce exactly one focused local Git commit upon successful completion.

Before starting:

- Inspect the current branch, HEAD commit, and working-tree status.
- Identify existing staged, unstaged, and untracked user changes.
- Do not overwrite, discard, revert, or silently commit unrelated changes.
- Do not use `git add .` indiscriminately.
- Stage only the changes belonging to the current UI/UX task.

For each task:

1. Inspect the relevant implementation.
2. Identify the underlying UI or layout problem.
3. Implement the smallest coherent solution.
4. Run relevant tests and visual verification.
5. Review the diff.
6. Create one local Git commit.
7. Record the commit hash, actual verification results, and known limitations.
8. Stop and wait for authorization before starting another task.

Do not combine multiple numbered improvements into a single commit.

Do not create empty commits for skipped or blocked tasks.

Do not amend, squash, rebase, or rewrite existing commits without explicit authorization.

Do not push, create tags, publish releases, or begin final packaging automatically.

This phase explicitly authorizes task-specific local commits, overriding the previous prohibition against automatic local commits for these tasks only.

## 3. Visual Design Direction

Maintain MathClip's existing identity as a compact, professional mathematical productivity utility.

Preserve:

- The existing dark navy and slate color palette.
- The existing cyan accent color where appropriate.
- The current application icon.
- The existing review-oriented workflow.
- Native Windows desktop behavior.
- Light, Dark, and System appearance modes.

Improve:

- Visual hierarchy.
- Spatial efficiency.
- Alignment.
- Typography.
- Responsive layouts.
- Interaction consistency.
- Accessibility.
- Theme consistency.

Prefer restrained, functional desktop application design over decorative effects.

Avoid unnecessary gradients, animations, oversized cards, excessive shadows, and excessive rounded containers.

---

## UI-01 — Align Original Capture and Rendered Preview

Difficulty: 2/5

Inspect the existing layouts of the Original capture and Rendered preview sections.

Currently, the two panels have inconsistent header positions, content start positions, widths, and heights.

Requirements:

- Both panel headers must share the same vertical alignment.
- Both content viewports must begin at the same Y-coordinate.
- Both viewports must have the same height.
- Default panel widths should follow a balanced 1:1 ratio.
- Provide consistent outer margins, internal padding, and border styling.
- Header actions must not change the height of one panel independently.
- Move panel-specific actions into a consistent header or footer toolbar.
- Provide a small, intentional gap or splitter between the panels.
- Preserve aspect ratios and avoid stretching captured images.

Use shared layout constraints, equal stretch factors, or an appropriate splitter rather than fragile fixed pixel positions.

Acceptance criteria:

- Both panels remain vertically aligned when the window is resized.
- Long and short mathematical expressions do not cause asymmetric panel sizing.
- Alignment remains correct in all appearance modes and supported DPI configurations.

Commit message:

`fix(ui): align original capture and rendered preview panels`

---

## UI-02 — Fit Rendered Preview to Available Space

Difficulty: 4/5

The rendered mathematical expression is currently displayed at a size that may exceed the available viewport, causing portions of the expression to be clipped or inaccessible without scrolling.

Implement automatic fit-to-view behavior.

Requirements:

- Display the entire rendered mathematical expression by default.
- Calculate the natural dimensions of the rendered KaTeX content.
- Scale it down proportionally when its natural dimensions exceed the available viewport.
- Consider both available width and height.
- Preserve the mathematical expression's aspect ratio.
- Center the expression horizontally and vertically where appropriate.
- Recalculate the fitted scale when the viewport changes size.
- Recalculate it after the LaTeX content changes and finishes rendering.
- Do not unnecessarily enlarge short expressions beyond their normal display size.
- Avoid layout feedback loops, flickering, and repeated resize events.

A conceptual fit calculation is:

    fit_scale = min(
        available_width / content_width,
        available_height / content_height,
        1.0
    )

Handle empty content, rendering errors, zero-sized viewports, multiline expressions, matrices, fractions, and exceptionally wide or tall expressions safely.

Use the actual rendering completion and font-loading behavior of the existing preview implementation.

Do not change the LaTeX source to make an expression fit.

Do not reduce the resolution or quality of copied rendered images merely because the preview is displayed at a reduced scale.

Acceptance criteria:

- Wide equations are fully visible at the default view.
- Tall matrices and multiline aligned environments fit inside the available viewport.
- No unnecessary scrollbars appear in fit mode.
- Preview scaling does not alter the original LaTeX source or existing image export behavior.

Commit message:

`feat(ui): automatically fit rendered equations to the preview viewport`

---

## UI-03 — Add Consistent Zoom and Pan Interactions

Difficulty: 3/5

Improve navigation within both the Original capture and Rendered preview panels.

Requirements:

- Support mouse-wheel zoom.
- Support mouse dragging to pan enlarged content.
- Prefer cursor-centered zoom where practical.
- Provide visible Zoom In and Zoom Out controls.
- Provide a Fit to View action.
- Provide a visible zoom percentage.
- Support a reasonable minimum and maximum zoom level.
- Prevent the user from permanently losing the content outside the viewport.
- Use consistent interaction behavior across both panels.
- Show appropriate mouse cursors when panning is available.

Suggested zoom modes:

- Fit to View.
- Actual Size or 100%.
- Manual Zoom.

Treat Fit to View as a persistent viewport mode rather than a one-time scaling operation.

When the viewport is resized:

- Fit mode should automatically recalculate the appropriate scale.
- Manual zoom mode should preserve the selected zoom level where practical.

When a new capture is created, reset both viewports to Fit mode.

When an existing LaTeX expression is edited, preserve manual zoom where practical without preventing the user from returning to Fit mode.

For the Original capture, preserve the original image pixels and avoid destructive resampling.

For the Rendered preview, zoom and pan must affect only presentation.

Do not use global application zoom to implement preview zoom.

Do not introduce an additional browser engine or image viewer dependency.

Acceptance criteria:

- Both panels support intuitive mouse interaction.
- Fit to View restores the complete visible expression.
- Manual zoom does not interfere with the LaTeX editor.
- Panning does not activate screen capture or modify OCR data.
- Existing Copy image behavior remains independent of viewport zoom and pan.

Commit message:

`feat(ui): add zoom and pan controls to comparison viewports`

---

## UI-04 — Improve Section Typography and Visual Hierarchy

Difficulty: 1/5

Improve the presentation of section titles throughout the application.

Apply consistent typography to:

- Original capture.
- Rendered preview.
- LaTeX source.
- Original and Processed image sections in the Retry dialog.
- Model Manager section headings.
- About dialog headings.

Requirements:

- Section headings must be visually distinct from ordinary labels.
- Increase heading font size moderately.
- Use medium or semibold font weight.
- Maintain consistent heading margins.
- Use subdued secondary text for metadata and explanatory labels.
- Avoid making every label bold.
- Avoid hardcoded font sizes that behave poorly under high-DPI scaling.

Suggested hierarchy at 100% display scaling:

- Main section headings: approximately 14–16 px equivalent.
- Normal interface text: approximately 13–14 px equivalent.
- Secondary metadata: approximately 11–12 px equivalent.

Adapt these values to the existing application font and Qt scaling behavior.

Acceptance criteria:

- Major sections can be identified immediately.
- Heading styles remain consistent across windows and dialogs.
- Text is readable at different display scaling settings.

Commit message:

`style(ui): strengthen section typography and visual hierarchy`

---

## UI-05 — Remove Excessive Whitespace and Improve Layout Resizing

Difficulty: 2/5

The main window currently contains unnecessary vertical space between the image comparison row and the LaTeX source section.

Improve overall space utilization.

Requirements:

- Inspect existing layout margins, spacing, stretch factors, and widget size policies.
- Remove unintended blank space between major sections.
- Avoid excessive vertical padding.
- Maintain enough separation to distinguish independent content areas.
- Ensure both preview panels and the LaTeX editor use the available window space efficiently.
- Introduce a vertical QSplitter between the comparison area and the LaTeX editor if appropriate.
- Allow users to allocate more space to visual comparison or source editing.
- Provide reasonable minimum heights for both areas.
- Prevent controls from becoming inaccessible when the window is resized.

Suggested logical spacing system:

- Closely related elements: 4–6 px.
- Standard spacing: 8 px.
- Major section separation: 12–16 px.
- Outer window margins: 12–16 px.

These values are visual guidelines, not mandatory fixed pixel dimensions.

If splitter state persistence is implemented, reuse the existing settings infrastructure and safely handle invalid or outdated saved geometry.

Acceptance criteria:

- No large unexplained blank region appears between the preview and editor.
- The layout responds naturally to window resizing.
- The user can allocate more space to the preview or editor.
- Existing controls remain accessible.

Commit message:

`fix(ui): optimize vertical spacing and resizable content layout`

---

## UI-06 — Refine the Main Toolbar and Action Hierarchy

Difficulty: 2/5

The main toolbar currently contains many similarly weighted controls in a single horizontal row.

Improve its organization without removing functionality.

Group controls logically:

Capture and recognition:

- Capture area.
- Retry.
- Retry with adjustments.

OCR configuration:

- Model selector.
- Model Manager.

Application preferences:

- Appearance mode.
- About.

Requirements:

- Visually distinguish primary and secondary actions.
- Make Capture area the primary recognition action.
- Consider implementing Retry and Retry with adjustments as a split button or a compact dropdown.
- Reduce unnecessarily long labels where their meaning remains clear.
- Add tooltips to abbreviated or icon-only actions.
- Keep the selected OCR model visible.
- Avoid using excessive width for installation status information.
- Use subtle separators between logical action groups.
- Ensure the toolbar remains usable when the window becomes narrower.
- Do not silently hide essential actions.
- Ensure disabled, focused, hovered, and pressed states remain distinguishable.

Similarly, make Copy LaTeX visually prominent among the output actions.

The Markdown output actions may be grouped into a dropdown if this reduces clutter without sacrificing keyboard accessibility or adding unnecessary friction.

Preserve all existing action semantics and shortcuts.

Acceptance criteria:

- The toolbar has a clear visual and functional hierarchy.
- Primary capture and copy actions are immediately recognizable.
- All existing actions remain accessible.
- Controls do not overlap or become clipped at reasonable window sizes.

Commit message:

`refactor(ui): organize toolbar actions and primary controls`

---

## UI-07 — Improve LaTeX Source Editor Presentation

Difficulty: 2/5

Refine the existing LaTeX source editor without changing its underlying editing or normalization behavior.

Requirements:

- Use a readable monospace font.
- Prefer an existing system font such as Cascadia Mono or Consolas, with a suitable fallback.
- Maintain appropriate font scaling under Windows DPI settings.
- Use comfortable internal padding.
- Provide sufficient text and selection contrast.
- Preserve normal text selection, editing, undo, redo, and clipboard behavior.
- Keep long LaTeX expressions readable.
- Preserve explicit line breaks and whitespace in the underlying source.
- Ensure visual line wrapping does not modify the actual text.
- Improve focus indicators.
- Make the distinction between the editable source and read-only preview obvious.

Do not implement automatic LaTeX reformatting, syntax correction, a complete code editor, or a new syntax parsing subsystem during this task.

Acceptance criteria:

- Long LaTeX expressions remain comfortable to inspect and edit.
- Visual wrapping does not change copied LaTeX.
- The editor remains usable in all appearance modes.
- Existing rendering and clipboard output behavior is unchanged.

Commit message:

`style(ui): improve LaTeX source editor readability`

---

## UI-08 — Refine Retry with Adjustments Dialog

Difficulty: 2/5

The current Retry dialog provides the required controls, but the image preview region occupies a disproportionately large portion of the dialog.

Improve the balance between preview content and preprocessing controls.

Requirements:

- Align the Original and Processed panels.
- Provide equal viewport dimensions.
- Reuse existing fit-to-view and navigation components where practical.
- Maintain sufficient preview size without wasting vertical space.
- Organize Contrast, Brightness, and Padding into a consistent form layout.
- Align all slider labels, slider tracks, and numeric value indicators.
- Provide consistent spacing between slider rows.
- Ensure current adjustment values remain clearly visible.
- Organize Invert colors, Grayscale, Auto contrast, and Auto crop into a logical control group.
- Visually separate adjustment controls from dialog actions.
- Emphasize Retry OCR as the primary action.
- Keep Cancel and Reset adjustments visually secondary.
- Ensure preview refreshes do not unexpectedly change viewport zoom or pan.
- Preserve keyboard navigation and Escape-to-cancel behavior where appropriate.

Do not change the actual image preprocessing algorithms or parameter semantics.

Acceptance criteria:

- The dialog is usable without unnecessary scrolling at reasonable window sizes.
- Both image previews remain aligned.
- Adjustment values are easy to read.
- Existing retry behavior and original-image preservation remain unchanged.

Commit message:

`style(ui): refine retry adjustment dialog layout`

---

## UI-09 — Refine Model Manager Cards

Difficulty: 2/5

The current Model Manager uses individual model cards, but nested text widgets appear to have separate dark rectangular backgrounds, creating an inconsistent striped appearance.

Improve the visual structure of model entries.

Requirements:

- Use a consistent background for each model card.
- Ensure labels and metadata inherit the parent card background where appropriate.
- Inspect overly broad Qt stylesheet selectors that may apply backgrounds to child QLabel widgets.
- Use a clear model title.
- Display Bundled, Installed, Not installed, Downloading, or other existing states consistently.
- Present model descriptions using readable typography.
- Present size, license, and source information as secondary metadata.
- Align model actions consistently.
- Maintain consistent spacing and card padding.
- Avoid unnecessary nested borders.
- Allow long descriptions to wrap naturally.
- Avoid clipping when the dialog becomes narrower.
- Preserve existing download progress and error indications.

Use compact status indicators rather than giving every metadata field excessive visual emphasis.

Do not change the supported model list, artifact integrity policy, download mechanism, or model lifecycle behavior.

Acceptance criteria:

- Model cards have a visually unified background.
- Model names and installation states are immediately recognizable.
- Descriptions and metadata are readable.
- Existing installation and removal functionality remains unchanged.

Commit message:

`style(ui): improve model manager card presentation`

---

## UI-10 — Refine About Dialog Information Architecture

Difficulty: 1/5

Improve the organization of the About dialog.

The current dialog displays a large third-party notices section that visually dominates the application identity and version information.

Requirements:

- Present the application icon, name, version, and description as a compact identity section.
- Keep developer information visible.
- Present repository and GitHub Releases links consistently.
- Make Check for updates easy to locate.
- Improve alignment and spacing of footer actions.
- Move third-party notices into a secondary tab, expandable section, or clearly accessible dedicated dialog if appropriate.
- Ensure all existing legal notices and corresponding-source information remain accessible.
- Preserve existing external links.
- Use a readable scrollable document area for long notices.
- Apply the active theme consistently to license documents and tables.

Do not remove, truncate, or conceal legally required information.

Do not modify license text or source version references without separately verifying their accuracy.

Do not alter update-checking logic.

Acceptance criteria:

- Application identity is the primary visual focus.
- Third-party notices remain readily accessible.
- Update checking is easy to discover.
- The dialog is compact and visually balanced.

Commit message:

`style(ui): refine about dialog information hierarchy`

---

## UI-11 — Consolidate Status Information and Feedback

Difficulty: 2/5

The current main window displays recognition feedback near the editor and global hotkey availability information separately at the bottom.

Improve the consistency of status presentation.

Requirements:

- Establish a clear status bar or equivalent dedicated status area.
- Present OCR state, recognition duration, and relevant warnings consistently.
- Distinguish normal, busy, success, and error states.
- Avoid redundant status messages.
- Avoid displaying a keyboard shortcut as available when hotkey registration has failed.
- Show global hotkey availability accurately.
- Use icons and text together where helpful.
- Do not communicate errors through color alone.
- Avoid layout shifts when status messages change.
- Preserve useful information without overwhelming the user.

Suggested status messages:

    Ready
    Loading OCR model...
    Recognizing...
    Recognition complete · 5.26 s
    Recognition failed
    Ctrl+Alt+M unavailable

Long error descriptions may be presented through an existing details mechanism or tooltip.

Do not change global hotkey registration behavior, OCR scheduling, or error-handling semantics.

Acceptance criteria:

- Current application state is immediately understandable.
- Hotkey warnings are visible without being unnecessarily disruptive.
- Status messages remain consistent throughout the recognition workflow.

Commit message:

`style(ui): consolidate status messages and interaction feedback`

---

## UI-12 — Theme Consistency and Responsive Layout Audit

Difficulty: 3/5

Perform the final visual consistency audit across all application windows.

Inspect:

- Main Window.
- Capture-related UI.
- Retry with adjustments dialog.
- Model Manager.
- About dialog.
- Existing update-checking dialogs.
- Existing error and confirmation dialogs.

Requirements:

- Ensure consistent background and foreground colors.
- Ensure readable borders and separators.
- Review scrollbar appearance in Qt widgets and embedded web previews.
- Remove unintended widget-specific background rectangles.
- Verify dropdown menus and popups.
- Verify disabled controls and focus indicators.
- Verify selected text visibility.
- Verify tooltip readability.
- Verify slider and checkbox appearance.
- Ensure KaTeX preview colors remain compatible with the active appearance mode.
- Maintain appropriate contrast in Light, Dark, and System modes.
- Avoid using pure white scrollbars inside dark-themed content where styling is supported.
- Avoid fragile global stylesheet rules that inadvertently affect unrelated widgets.
- Preserve native Windows title-bar behavior where appropriate.

Test representative window sizes and Windows display scaling configurations.

Suggested verification configurations:

- 1280 × 720.
- 1920 × 1080.
- 2560 × 1440.
- 100%, 125%, 150%, and 200% display scaling, where available.

Inspect behavior with both short and complex multiline mathematical expressions.

Do not claim that unavailable display configurations have been tested.

Acceptance criteria:

- Application dialogs have a consistent visual identity.
- No obvious theme-related rendering defects remain.
- Controls remain accessible at supported window sizes.
- No functional regression is introduced.
- Remaining platform-specific visual limitations are documented.

Commit message:

`style(ui): unify themes and responsive layout behavior`

---

## 4. Mandatory Verification

After each improvement, execute relevant existing automated tests and inspect the affected UI.

Where supported by the current repository, run:

    uv run --no-sync python -m unittest discover -s tests -v
    uv run --no-sync ruff check .
    uv run --no-sync ruff format --check .

Adapt commands to the actual project configuration.

Use representative test content:

- Short inline equations.
- Wide equations.
- Tall fractions.
- Nested radicals.
- Matrices.
- Multiline aligned environments.
- Long mathematical expressions containing textual annotations.
- Low-resolution captured images.
- Dark-background captured images.

Specifically verify that presentation changes do not affect:

- OCR recognition results.
- Original captured images.
- Existing LaTeX normalization.
- Model selection and installation.
- Clipboard output contents.
- Copy image quality and semantics.
- Offline operation.
- Existing update checker behavior.
- Standalone packaging compatibility.

Do not claim visual verification based exclusively on automated unit tests.

Where practical, capture before-and-after screenshots for visually significant improvements.

Do not add temporary screenshots, generated artifacts, or unrelated files to Git.

## 5. Checkpoint Report

After completing each individual task, report:

    TASK ID:
    TASK TITLE:
    STATUS:

    OBSERVED UI/UX PROBLEM:
    ROOT CAUSE:
    IMPLEMENTED IMPROVEMENT:

    FILES ADDED:
    FILES MODIFIED:
    FILES REMOVED:

    VISUAL VERIFICATION:
    AUTOMATED TESTS:
    ACTUAL TEST RESULTS:

    FUNCTIONAL REGRESSION CHECK:
    KNOWN LIMITATIONS:

    GIT COMMIT HASH:
    GIT COMMIT MESSAGE:

    RECOMMENDED NEXT TASK:

Explicitly distinguish verified behavior from untested assumptions.

If the current task cannot be completed safely, report the blocker without creating an empty or misleading commit.

Do not proceed to another task automatically.

## 6. Initial Authorized Task

Begin with UI-01 only.

First inspect the current main window implementation, relevant layout structures, existing preview components, and theme configuration.

Identify why the Original capture and Rendered preview panels currently have inconsistent geometry.

Implement the smallest coherent correction, verify it, and create the corresponding local Git commit.

Do not implement automatic scaling, zoom and pan, typography changes, toolbar redesign, or other subsequent tasks during UI-01.

Stop immediately after providing the UI-01 checkpoint report.

Final packaging will be authorized separately after the UI/UX refinement phase has been reviewed.
