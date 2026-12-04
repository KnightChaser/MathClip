# Capture-to-copy milestone verification

The source run and Windows x64 single-file build were exercised on the same
Windows 11 host. The packaged run used one monitor at 120 DPI (125% scaling).
Only the EXE was copied to the runtime folder. The child process inherited
Windows-only PATH entries and an unavailable proxy for HTTP and Chromium.

1. Open the overlay from **Capture area**, press Esc, and verify that the
   clipboard is unchanged.
2. Display a printed formula in another window and invoke **Ctrl+Alt+M**.
3. Drag around the formula and wait for local Pix2Text transcription.
4. Compare the original image and render in the review window.
5. Edit the LaTeX and verify that the preview refreshes. Confirm the clipboard
   is still unchanged.
6. Choose **Copy LaTeX** and compare the Windows clipboard to the edited source.

The test formula was `i \neq 0 \neq j`. The edited source and the Windows
clipboard both contained `i \neq 0,\quad j \neq 0`.

The smoke test covers one end-to-end capture and one cancellation. A clean,
disconnected Windows VM and multi-monitor/mixed-DPI configurations remain
separate acceptance tests.
