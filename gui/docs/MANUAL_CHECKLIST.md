# Manual check: native dialogs and New Session

Run the app with `Start-AI-Agent-PyWebView.command`, then check each item.

## Native file dialogs

- [ ] Click Read Document. A native file dialog opens. Select a .txt or .pdf. Text appears in the prompt box.
- [ ] Click Read Document, then Cancel. Terminal shows "Cancelled." No crash.
- [ ] Click Read Image. Select a PNG/JPG with text. Terminal shows "OCR done: N chars" and text appears in the prompt box.
- [ ] Click Read Image on an image with no text. Terminal shows a yellow "No text found by OCR" warning. No crash.
- [ ] Click Save Session. A native save dialog opens. Save a .md file. Terminal shows "Saved: <path>".
- [ ] Click Save Session, then Cancel. Terminal shows "Cancelled." No crash.

## New Session

- [ ] Start a long query (chat mode). While it streams, click New Session. Streaming stops. Chat clears. Prompt box clears. No stale lines appear after.
- [ ] Start Run Command with `ping -c 10 127.0.0.1`. While it runs, click New Session. Command stops. Chat clears. No stale lines appear after.
- [ ] Click New Session when idle. Chat clears. Terminal shows "New session started."

## Permissions

- [ ] Click Read Screen. If macOS asks for Screen Recording permission, grant it and retry. Terminal shows app name and OCR text.

## Cancellation

- [ ] Start a long query (chat mode). While it streams, click Cancel (or type "batal"). Streaming stops within a few seconds. Terminal shows "Cancelled." No crash. No stale lines appear after.
- [ ] Start Run Command with `ping -c 10 127.0.0.1`. While it runs, click Cancel. Command stops. Terminal shows "Cancelled." No crash.

Report any failure with the exact error text.
