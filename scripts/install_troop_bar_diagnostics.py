#!/usr/bin/env python3
"""Install troop-bar visual diagnostics without conflicting with the live-frame analyzer."""
from pathlib import Path

service = Path("android-source/coc-builder-assistant/app/src/main/java/com/example/cocbuilder/ScreenCaptureForegroundService.kt")
if not service.exists():
    raise SystemExit(f"ERROR: screen capture service not found: {service}")
s = service.read_text(encoding="utf-8")

# The current MediaProjection service already analyzes the lower troop-bar area
# directly from each captured frame. Do not inject the older OCR-bitmap hook too.
if "analyzeTroopBar(image)" in s and "private fun analyzeTroopBar(" in s:
    print("Troop-bar live-frame diagnostics already installed; skipping legacy OCR hook.")
else:
    old = 'report("OCR: $screenState; resolusi ${w} × ${h}. Teks: ${if (recognized.isBlank()) "belum ada teks terbaca" else recognized}")'
    new = 'val slotDiagnostics = analyzeBottomHud(bitmap)\n                                        report("OCR: $screenState; resolusi ${w} × ${h}. Teks: ${if (recognized.isBlank()) "belum ada teks terbaca" else recognized}. $slotDiagnostics")'
    if "analyzeBottomHud(bitmap)" not in s:
        if old not in s:
            raise SystemExit("ERROR: OCR report insertion point not found and live-frame analyzer is absent")
        s = s.replace(old, new, 1)
    marker = "    private fun bitmapFromImage("
    helper = r'''    private fun analyzeBottomHud(bitmap: Bitmap): String {
        return try {
            val width = bitmap.width
            val height = bitmap.height
            if (width < 20 || height < 20) return "Analisis bar pasukan: gambar terlalu kecil."
            val yStart = (height * 0.76f).toInt().coerceIn(0, height - 1)
            val yEnd = (height * 0.97f).toInt().coerceIn(yStart + 1, height)
            val scores = FloatArray(width)
            val stepY = ((yEnd - yStart) / 18).coerceAtLeast(1)
            for (x in 1 until width) {
                var total = 0L
                var count = 0
                var y = yStart
                while (y < yEnd) {
                    val a = bitmap.getPixel(x - 1, y)
                    val b = bitmap.getPixel(x, y)
                    total += (kotlin.math.abs(android.graphics.Color.red(a) - android.graphics.Color.red(b)) +
                        kotlin.math.abs(android.graphics.Color.green(a) - android.graphics.Color.green(b)) +
                        kotlin.math.abs(android.graphics.Color.blue(a) - android.graphics.Color.blue(b))).toLong()
                    count++
                    y += stepY
                }
                scores[x] = if (count > 0) total.toFloat() / count else 0f
            }
            val peaks = (2 until width - 2).filter { x ->
                scores[x] >= 28f && scores[x] >= scores[x - 1] && scores[x] >= scores[x + 1]
            }.take(12)
            if (peaks.isEmpty()) "Analisis bar pasukan: batas slot belum jelas."
            else "Analisis bar bawah: ${peaks.size} batas visual kandidat."
        } catch (e: Exception) {
            "Analisis bar pasukan gagal: ${e.javaClass.simpleName}."
        }
    }

'''
    if "private fun analyzeBottomHud" not in s:
        if marker not in s:
            raise SystemExit("ERROR: bitmap helper insertion point not found")
        s = s.replace(marker, helper + marker, 1)
    service.write_text(s, encoding="utf-8")
    print("Installed legacy troop-bar OCR diagnostics.")
