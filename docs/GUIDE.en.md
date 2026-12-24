# Info · agent guide


## 1. Connection and boundaries

Control is allowed only with the computer owner's permission. Enter the pairing code provided by the owner from the terminal, select Sign in, then Connect screen. The owner approves screen capture and mouse/keyboard control on their computer: in the Linux system dialog or the local Windows/macOS terminal. On macOS, Screen Recording and Accessibility permissions are required. Do not guess the code, bypass the system dialog, include the code in a report or save it in instructions. Make sure the toolbar says Connected. Keep the server terminal open until the owner asks to stop.


## 2. Workflow

1. Look at a fresh frame. Take coordinates only from the actual desktop image, excluding black bars and toolbar buttons.

2. Identify the visible object and the necessary actions. Combine short independent actions when the outcomes are clear, such as clicking two known items while holding Ctrl. Never continue blindly when the previous step should open a new window.

3. After a group of actions, inspect a fresh frame and verify the expected result. If the new screen is not yet visible, wait for the next update and check again: the stream can lag. Do not repeat an action just because the old frame has not changed.


## 3. Two-click drag

**One item:** select Two-click drag, click the item (marker 1 appears), then click a free destination on the desktop. Do not move the cursor across the entire screen or use lengthy browser drag animations.

**Multiple items:** activate the on-screen Ctrl button (it lights up), left-click several files, then deactivate Ctrl (the highlight disappears). Verify selection. Select Two-click drag, click one of the selected files, then a free destination. The server moves the items while holding the left mouse button. Do not click a selected file normally after releasing Ctrl outside drag mode: this can clear the selection.

Before the second click, cancel using Esc or Cancel; the mode expires after 15 seconds of inactivity. Settings offers three speeds: fast 565 ms, normal 755 ms, slow 1145 ms. These are internal delays, not frame update times. If the pointer moved but the icons did not, wait for more frames, check free space and selection, then try slow mode. Do not repeat a drag without verification.


## 4. Text and keys

Focus the target field with a normal click. For Cyrillic, select **Russian** in the visible desktop's system keyboard menu, then RU in the toolbar. For Latin characters, select English (US) and EN. Keep Caps Lock off. The ⇄ button sends the OS shortcut: Super/Win+Space or Ctrl+Space on macOS. If the shortcut is customized, switch the layout manually and verify the system indicator.

Enter text in the toolbar field and select Type; Enter is not sent automatically. For mixed RU/EN text, send separate parts and explicitly switch layouts. Use Ctrl/Alt/Shift/Super, Keys (including Enter and arrows), or ABC (on-screen letters). On touch devices, use RMB for right click and Hold for regular dragging. System shortcuts can also be remapped in Settings.

If text did not arrive, check focus, the matching RU/EN layout, and whether the frame is current. Do not immediately repeat input, as that could duplicate text.


## 5. Ending the session

When the task is done, report the actual result to the owner, not an assumption. Disconnect ends screen capture and input; Sign out also revokes the browser session. If the connection is lost, capture closes automatically after about 10 seconds.

For installation and platform-specific requirements, see [Platform guide](GUIDE.platforms.md).
