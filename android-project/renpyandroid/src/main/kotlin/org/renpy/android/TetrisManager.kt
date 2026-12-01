package org.renpy.android

import android.annotation.SuppressLint
import android.os.Handler
import android.os.Looper
import android.os.SystemClock
import android.util.Log
import android.view.KeyEvent
import android.view.LayoutInflater
import android.view.MotionEvent
import android.view.View

@SuppressLint("StaticFieldLeak")
object TetrisManager {
    private const val TAG = "TetrisManager"
    private var tetrisView: View? = null
    private val handler = Handler(Looper.getMainLooper())
    private val activeRepeaters = mutableMapOf<Int, Runnable>()

    @JvmStatic
    fun showTetrisOverlay() {
        val activity = PythonSDLActivity.mActivity ?: return

        activity.runOnUiThread {
            if (tetrisView != null) return@runOnUiThread

            val inflater = LayoutInflater.from(activity)
            val view = inflater.inflate(R.layout.tetris_overlay, activity.mFrameLayout, false)
            tetrisView = view

            setupButtonListeners(view, activity)

            activity.mFrameLayout.addView(view)
            Log.d(TAG, "Tetris overlay shown")
        }
    }

    @JvmStatic
    fun hideTetrisOverlay() {
        val activity = PythonSDLActivity.mActivity ?: return

        activity.runOnUiThread {
            stopAllRepeaters()
            tetrisView?.let {
                activity.mFrameLayout.removeView(it)
                tetrisView = null
                Log.d(TAG, "Tetris overlay hidden")
            }
        }
    }

    private fun stopAllRepeaters() {
        activeRepeaters.values.forEach { handler.removeCallbacks(it) }
        activeRepeaters.clear()
    }

    private fun stopRepeater(buttonId: Int) {
        activeRepeaters.remove(buttonId)?.let { handler.removeCallbacks(it) }
    }

    private fun setupButtonListeners(view: View, activity: PythonSDLActivity) {
        val buttonMap = mapOf(
            R.id.btn_tetris_rotate to KeyEvent.KEYCODE_DPAD_UP,
            R.id.btn_tetris_left to KeyEvent.KEYCODE_DPAD_LEFT,
            R.id.btn_tetris_right to KeyEvent.KEYCODE_DPAD_RIGHT,
            R.id.btn_tetris_down to KeyEvent.KEYCODE_DPAD_DOWN,
            R.id.btn_tetris_hard_drop to KeyEvent.KEYCODE_SPACE,
            R.id.btn_tetris_hold to KeyEvent.KEYCODE_Q,
            R.id.btn_tetris_swap to KeyEvent.KEYCODE_E
        )

        val repeatDelays = mapOf(
            R.id.btn_tetris_left to Pair(160L, 55L),
            R.id.btn_tetris_right to Pair(160L, 55L),
            R.id.btn_tetris_down to Pair(100L, 45L)
        )

        for ((buttonId, keyCode) in buttonMap) {
            val button = view.findViewById<View>(buttonId)
            button?.setOnTouchListener { v, event ->
                when (event.actionMasked) {
                    MotionEvent.ACTION_DOWN -> {
                        stopRepeater(buttonId)
                        injectKeyEvent(activity, KeyEvent.ACTION_DOWN, keyCode, 0)
                        v.isPressed = true

                        val repeatCfg = repeatDelays[buttonId]
                        if (repeatCfg != null) {
                            val (dasMs, arrMs) = repeatCfg
                            var count = 1
                            val r = object : Runnable {
                                override fun run() {
                                    if (tetrisView != null && v.isPressed) {
                                        injectKeyEvent(activity, KeyEvent.ACTION_DOWN, keyCode, count++)
                                        handler.postDelayed(this, arrMs)
                                    }
                                }
                            }
                            activeRepeaters[buttonId] = r
                            handler.postDelayed(r, dasMs)
                        }
                    }
                    MotionEvent.ACTION_UP, MotionEvent.ACTION_CANCEL -> {
                        stopRepeater(buttonId)
                        injectKeyEvent(activity, KeyEvent.ACTION_UP, keyCode, 0)
                        v.isPressed = false
                    }
                }
                true
            }
        }
    }

    private fun injectKeyEvent(activity: PythonSDLActivity, action: Int, keyCode: Int, repeat: Int) {
        val now = SystemClock.uptimeMillis()
        val event = KeyEvent(now, now, action, keyCode, repeat)
        activity.dispatchKeyEvent(event)
    }
}
