#!/usr/bin/env python3
"""Add Start/Stop controls to the existing Accessibility inspector without replacing it."""
from pathlib import Path

service = Path("android-source/coc-builder-assistant/app/src/main/java/com/example/cocbuilder/AutoAttackAccessibilityService.kt")
if not service.exists():
    raise SystemExit(f"ERROR: Accessibility service not found: {service}")

s = service.read_text(encoding="utf-8")

# Idempotency: if both controls already exist, leave the source untouched.
if 'text = "START"' in s and 'text = "STOP"' in s and "private var isRunning = false" in s:
    print("Accessibility Start/Stop controls already present; no changes made.")
    raise SystemExit(0)

state_marker = '    private var foregroundPackage = "Belum terdeteksi"'
if state_marker not in s:
    raise SystemExit("ERROR: Accessibility service state marker not found; refusing to replace existing service.")
s = s.replace(state_marker, state_marker + '\n    private var isRunning = false', 1)

event_marker = '    override fun onAccessibilityEvent(event: AccessibilityEvent?) {'
if event_marker not in s:
    raise SystemExit("ERROR: Accessibility event handler not found; refusing to replace existing service.")
s = s.replace(event_marker, event_marker + '\n        if (!isRunning) return', 1)

button_marker = '        val inspect = Button(this).apply {'
buttons = '''        val start = Button(this).apply {
            text = "START"
            setOnClickListener {
                isRunning = true
                setStatus("START aktif — pemantauan Accessibility berjalan.")
            }
        }
        val stop = Button(this).apply {
            text = "STOP"
            setOnClickListener {
                isRunning = false
                setStatus("STOP — pemantauan dihentikan.")
            }
        }
'''
if button_marker not in s:
    raise SystemExit("ERROR: Inspector button insertion point not found; refusing to replace existing UI.")
s = s.replace(button_marker, buttons + button_marker, 1)

view_marker = '        root.addView(status)\n        root.addView(inspect)'
if view_marker not in s:
    raise SystemExit("ERROR: Inspector view layout marker not found; refusing to replace existing UI.")
s = s.replace(view_marker, '        root.addView(status)\n        root.addView(start)\n        root.addView(stop)\n        root.addView(inspect)', 1)

service.write_text(s, encoding="utf-8")
print("Added Start/Stop controls while preserving Inspector and existing panel functions.")
