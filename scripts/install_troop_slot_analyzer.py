#!/usr/bin/env python3
"""Install a visual feature extractor for the lower Clash of Clans troop bar."""
from pathlib import Path

root = Path("android-source/coc-builder-assistant/app/src/main/java/com/example/cocbuilder")
root.mkdir(parents=True, exist_ok=True)
target = root / "TroopSlotAnalyzer.kt"
target.write_text(r'''package com.example.cocbuilder

import android.graphics.Bitmap
import android.graphics.Rect
import kotlin.math.abs

/**
 * First-stage troop-bar locator.
 *
 * It samples evenly spaced candidate cells in the lower HUD and computes visual
 * descriptors for later template matching. It does NOT identify troop names,
 * infer reliable quantities, or perform game input.
 */
object TroopSlotAnalyzer {
    data class SlotFeature(
        val index: Int,
        val bounds: Rect,
        val meanRed: Int,
        val meanGreen: Int,
        val meanBlue: Int,
        val edgeDensity: Float,
        val brightnessVariance: Float
    )

    /**
     * CoC's troop deployment bar is normally near the bottom of the battle HUD.
     * slotCount is deliberately supplied by the caller until dynamic slot-boundary
     * detection and troop-icon classification are implemented.
     */
    fun analyze(bitmap: Bitmap, slotCount: Int = 12): List<SlotFeature> {
        if (bitmap.isRecycled || bitmap.width < 100 || bitmap.height < 100) return emptyList()
        val count = slotCount.coerceIn(1, 20)
        val left = (bitmap.width * 0.02f).toInt()
        val right = (bitmap.width * 0.98f).toInt()
        val top = (bitmap.height * 0.805f).toInt()
        val bottom = (bitmap.height * 0.985f).toInt()
        val usableWidth = right - left
        val usableHeight = bottom - top
        if (usableWidth < count * 8 || usableHeight < 8) return emptyList()

        return (0 until count).mapNotNull { index ->
            val x0 = left + usableWidth * index / count
            val x1 = left + usableWidth * (index + 1) / count
            val bounds = Rect(x0, top, x1, bottom)
            describe(bitmap, index, bounds)
        }
    }

    private fun describe(bitmap: Bitmap, index: Int, rect: Rect): SlotFeature? {
        val stepX = ((rect.width()) / 18).coerceAtLeast(1)
        val stepY = ((rect.height()) / 12).coerceAtLeast(1)
        var red = 0L
        var green = 0L
        var blue = 0L
        var brightnessSum = 0.0
        var brightnessSquared = 0.0
        var samples = 0
        var edges = 0
        var comparisons = 0
        var y = rect.top
        while (y < rect.bottom) {
            var x = rect.left
            while (x < rect.right) {
                val pixel = bitmap.getPixel(x, y)
                val r = (pixel shr 16) and 0xff
                val g = (pixel shr 8) and 0xff
                val b = pixel and 0xff
                val luminance = (r * 0.299 + g * 0.587 + b * 0.114)
                red += r
                green += g
                blue += b
                brightnessSum += luminance
                brightnessSquared += luminance * luminance
                samples++

                val nx = (x + stepX).coerceAtMost(rect.right - 1)
                val ny = (y + stepY).coerceAtMost(rect.bottom - 1)
                val px = bitmap.getPixel(nx, y)
                val py = bitmap.getPixel(x, ny)
                val lx = (((px shr 16) and 0xff) * 0.299 +
                    ((px shr 8) and 0xff) * 0.587 + (px and 0xff) * 0.114)
                val ly = (((py shr 16) and 0xff) * 0.299 +
                    ((py shr 8) and 0xff) * 0.587 + (py and 0xff) * 0.114)
                if (abs(luminance - lx) > 28 || abs(luminance - ly) > 28) edges++
                comparisons += 2
                x += stepX
            }
            y += stepY
        }
        if (samples == 0) return null
        val mean = brightnessSum / samples
        val variance = (brightnessSquared / samples - mean * mean).coerceAtLeast(0.0)
        return SlotFeature(
            index = index,
            bounds = bounds,
            meanRed = (red / samples).toInt(),
            meanGreen = (green / samples).toInt(),
            meanBlue = (blue / samples).toInt(),
            edgeDensity = if (comparisons == 0) 0f else edges.toFloat() / comparisons,
            brightnessVariance = variance.toFloat()
        )
    }
}
''', encoding="utf-8")
print("Troop slot visual feature extractor installed.")
