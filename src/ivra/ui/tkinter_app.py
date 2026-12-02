"""Tkinter desktop application for the IVRA Phase 2 runtime."""

from __future__ import annotations

import logging
import queue
import threading
import tkinter as tk
from tkinter import messagebox, ttk

from ivra.actions.desktop import DesktopController
from ivra.audio.segmenter import AudioSegmenter, SegmenterConfig
from ivra.commands.models import CommandIntent
from ivra.commands.parser import parse_command
from ivra.config import Settings
from ivra.feedback.tts import VoiceFeedback
from ivra.speech.base import SpeechEngine
from ivra.speech.factory import create_speech_engine

logger = logging.getLogger(__name__)


class IVRAApplication:
    """Own the Tk UI and coordinate microphone, ASR, commands, and spoken feedback."""

    def __init__(self, root: tk.Tk, settings: Settings) -> None:
        self.root = root
        self.settings = settings
        self.root.title("IVRA — Iron Voice Recognising Agent")
        self.root.geometry("760x540")
        self.root.minsize(640, 460)

        self._ui_queue: queue.Queue[tuple[str, object]] = queue.Queue()
        self._stop_event = threading.Event()
        self._worker: threading.Thread | None = None
        self._engine: SpeechEngine | None = None
        self._closing = False
        self._voice = VoiceFeedback()
        self._desktop = DesktopController()

        self.status = tk.StringVar(value="Ready — press Start Listening")
        self.transcript = tk.StringVar(value="Waiting for speech…")
        self._build_ui()
        self.root.after(100, self._process_ui_queue)

    def _build_ui(self) -> None:
        outer = ttk.Frame(self.root, padding=18)
        outer.pack(fill="both", expand=True)

        ttk.Label(outer, text="IVRA", font=("Segoe UI", 27, "bold")).pack(anchor="w")
        ttk.Label(
            outer,
            text="IRON VOICE RECOGNISING AGENT  •  PHASE 2  •  OFFLINE MODE",
            font=("Segoe UI", 9),
        ).pack(anchor="w", pady=(0, 16))

        status_frame = ttk.LabelFrame(outer, text="System status", padding=12)
        status_frame.pack(fill="x")
        ttk.Label(status_frame, textvariable=self.status, font=("Segoe UI", 10)).pack(anchor="w")

        speech_frame = ttk.LabelFrame(outer, text="Recognised speech", padding=12)
        speech_frame.pack(fill="both", expand=True, pady=12)
        ttk.Label(
            speech_frame,
            textvariable=self.transcript,
            font=("Segoe UI", 12),
            wraplength=680,
            justify="left",
        ).pack(anchor="w", fill="x")

        controls = ttk.Frame(outer)
        controls.pack(fill="x")
        self.start_button = ttk.Button(
            controls, text="Start Listening", command=self.start_listening
        )
        self.start_button.pack(side="left")
        self.stop_button = ttk.Button(
            controls, text="Stop Listening", command=self.stop_listening, state="disabled"
        )
        self.stop_button.pack(side="left", padx=8)
        ttk.Button(controls, text="Exit", command=self.close).pack(side="right")

        ttk.Label(
            outer,
            text=(
                'Say: "IVRA open Notepad"  •  "IVRA click"  •  '
                '"IVRA type hello from IVRA"'
            ),
            font=("Segoe UI", 9),
        ).pack(anchor="w", pady=(14, 0))
        ttk.Label(
            outer,
            text="Emergency failsafe: move the mouse to the top-left corner.",
            font=("Segoe UI", 8),
        ).pack(anchor="w", pady=(5, 0))

    def _post(self, kind: str, value: object) -> None:
        """Send thread-safe updates to the Tk main thread."""
        if not self._closing:
            self._ui_queue.put((kind, value))

    def _process_ui_queue(self) -> None:
        if self._closing:
            return
        try:
            while True:
                kind, value = self._ui_queue.get_nowait()
                if kind == "status":
                    self.status.set(str(value))
                elif kind == "transcript":
                    self.transcript.set(str(value))
                elif kind == "listening":
                    active = bool(value)
                    self.start_button.configure(state="disabled" if active else "normal")
                    self.stop_button.configure(state="normal" if active else "disabled")
        except queue.Empty:
            pass
        self.root.after(100, self._process_ui_queue)

    def start_listening(self) -> None:
        """Start one managed audio/recognition worker."""
        if self._worker is not None and self._worker.is_alive():
            return
        self._stop_event.clear()
        self._post("status", "Preparing offline speech recognition…")
        self._post("listening", True)
        self._worker = threading.Thread(
            target=self._listen_loop,
            name="ivra-listener",
            daemon=True,
        )
        self._worker.start()

    def stop_listening(self) -> None:
        """Request a clean stop of the microphone worker."""
        self._stop_event.set()
        self._post("status", "Stopping microphone…")

    def _listen_loop(self) -> None:
        audio_queue: queue.Queue[bytes] = queue.Queue(
            maxsize=self.settings.audio_queue_blocks
        )
        dropped_blocks = 0
        dropped_lock = threading.Lock()

        worker_failed = False
        try:
            try:
                import sounddevice as sd
            except ImportError as exc:
                raise RuntimeError(
                    "Microphone support is not installed. Run setup.bat."
                ) from exc

            engine = self._engine
            if engine is None:
                self._post("status", f"Loading {self.settings.asr_backend} speech model…")
                engine = create_speech_engine(self.settings)
                engine.load()
                self._engine = engine
            segmenter = AudioSegmenter(
                SegmenterConfig(
                    sample_rate=self.settings.sample_rate,
                    block_size=self.settings.audio_block_size,
                    min_speech_rms=self.settings.min_speech_rms,
                    noise_multiplier=self.settings.noise_multiplier,
                    silence_ms=self.settings.silence_ms,
                    min_utterance_ms=self.settings.min_utterance_ms,
                    max_utterance_seconds=self.settings.max_utterance_seconds,
                    pre_roll_ms=self.settings.pre_roll_ms,
                )
            )

            def audio_callback(indata, frames, time_info, status) -> None:
                nonlocal dropped_blocks
                if status:
                    logger.warning("Microphone status: %s", status)
                block = bytes(indata)
                try:
                    audio_queue.put_nowait(block)
                except queue.Full:
                    # Drop the oldest block to bound memory and keep live audio current.
                    try:
                        audio_queue.get_nowait()
                    except queue.Empty:
                        pass
                    try:
                        audio_queue.put_nowait(block)
                    except queue.Full:
                        pass
                    with dropped_lock:
                        dropped_blocks += 1

            self._post("status", "Listening offline — say ‘IVRA’ before a command.")
            with sd.RawInputStream(
                samplerate=self.settings.sample_rate,
                blocksize=self.settings.audio_block_size,
                dtype="int16",
                channels=1,
                device=self.settings.audio_device,
                callback=audio_callback,
            ):
                while not self._stop_event.is_set():
                    try:
                        block = audio_queue.get(timeout=0.25)
                    except queue.Empty:
                        continue

                    utterance = segmenter.feed(block)
                    if utterance is None:
                        continue

                    self._post("status", "Transcribing speech offline…")
                    result = engine.transcribe(utterance, self.settings.sample_rate)
                    phrase = result.text.strip()
                    if not phrase:
                        self._post("status", "Listening — no clear speech detected.")
                        continue

                    self._post("transcript", phrase)
                    if self.settings.log_transcripts:
                        logger.info("Recognized speech: %s", phrase)
                    else:
                        logger.debug("A speech utterance was recognized (text logging disabled).")

                    intent = parse_command(phrase)
                    if intent is None:
                        self._post("status", "Listening — wake word not detected.")
                        continue
                    self._handle_intent(intent)

                    with dropped_lock:
                        current_dropped = dropped_blocks
                    if current_dropped:
                        self._post(
                            "status",
                            f"Listening — audio queue recovered after dropping {current_dropped} block(s).",
                        )
        except Exception as exc:
            worker_failed = True
            logger.exception("IVRA listening worker failed.")
            self._post("status", f"Microphone/recognition error: {exc}")
        finally:
            self._stop_event.set()
            self._post("listening", False)
            if not worker_failed:
                self._post("status", "Listening stopped.")

    def _handle_intent(self, intent: CommandIntent) -> None:
        """Run only validated intents and report all outcomes to the user."""
        if intent.name == "wake_only":
            self._voice.speak("Yes?")
            self._post("status", "Wake word detected — waiting for a command.")
            return

        if intent.name == "stop_listening":
            self._voice.speak("Listening stopped.")
            self._post("status", "Listening stopped by voice command.")
            self._stop_event.set()
            return

        self._post("status", f"Command: {intent.name.replace('_', ' ')}")
        try:
            result = self._desktop.execute(intent)
            self._post("status", result.message)
            self._voice.speak(result.message)
        except Exception as exc:
            if type(exc).__name__ == "FailSafeException":
                self._post("status", "Emergency mouse failsafe activated.")
                self._voice.speak("Emergency stop.")
            else:
                logger.exception("Command execution failed.")
                self._post("status", f"Command error: {exc}")
                self._voice.speak("I could not complete that command.")

    def close(self) -> None:
        """Stop the worker and close the desktop application."""
        if self._closing:
            return
        self._closing = True
        self._stop_event.set()
        self._voice.close()
        self.root.destroy()


def run_desktop_app(settings: Settings) -> None:
    """Create and run the Tk application."""
    root = tk.Tk()
    app = IVRAApplication(root, settings)
    root.protocol("WM_DELETE_WINDOW", app.close)
    root.mainloop()
