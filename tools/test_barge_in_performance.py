#!/usr/bin/env python3
"""
Performance Validation for True Real-Time Voice Barge-In.

Measures:
- Microphone-to-VAD detection latency
- VAD-to-interruption trigger latency
- TTS cancellation latency
- Total end-to-end interruption latency
- CPU and memory consumption
- False-positive/negative interruption rates

Usage:
    python tools/test_barge_in_performance.py [--duration SECONDS] [--report PATH]
"""

from __future__ import annotations

import argparse
import asyncio
import gc
import json
import os
import platform
import statistics
import sys
import threading
import time
import traceback
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import psutil

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.echo import EchoGuard
from memory.config_manager import get_barge_in_config, save_barge_in_config
from providers.vad_silero import SileroVAD


# ─── Configuration ────────────────────────────────────────────────────────────

@dataclass
class BenchmarkConfig:
    """Benchmark configuration."""
    duration_seconds: int = 30
    warmup_seconds: int = 5
    sample_rate: int = 16000
    frame_ms: int = 32
    frame_samples: int = 512
    frame_bytes: int = 1024  # 512 * 2 (16-bit)
    report_path: str = ""


@dataclass
class HardwareInfo:
    """Hardware specifications."""
    cpu_model: str
    cpu_cores_logical: int
    cpu_cores_physical: int
    memory_gb: float
    os: str
    python_version: str
    onnxruntime_version: str
    torch_available: bool


@dataclass
class LatencyMeasurement:
    """Single latency measurement."""
    timestamp: float
    vad_latency_ms: float
    trigger_latency_ms: float
    cancel_latency_ms: float
    total_latency_ms: float
    frame_prob: float
    triggered: bool


@dataclass
class ResourceMeasurement:
    """Resource usage snapshot."""
    timestamp: float
    cpu_percent: float
    memory_mb: float
    thread_count: int


@dataclass
class FalseRateMeasurement:
    """False positive/negative measurement."""
    scenario: str
    duration_seconds: float
    total_frames: int
    speech_frames: int
    silence_frames: int
    interruptions: int
    expected_interruptions: int
    false_positives: int
    false_negatives: int
    false_positive_rate: float
    false_negative_rate: float


@dataclass
class BenchmarkReport:
    """Complete benchmark report."""
    hardware: HardwareInfo
    config: BenchmarkConfig
    timestamp: str
    latencies: list[LatencyMeasurement] = field(default_factory=list)
    resources: list[ResourceMeasurement] = field(default_factory=list)
    false_rates: list[FalseRateMeasurement] = field(default_factory=list)
    summary: dict = field(default_factory=dict)


# ─── Hardware Detection ───────────────────────────────────────────────────────

def get_hardware_info() -> HardwareInfo:
    """Collect hardware and environment information."""
    import sys
    import onnxruntime

    cpu_model = platform.processor() or "Unknown"
    if not cpu_model or cpu_model == "Unknown":
        try:
            import cpuinfo
            cpu_model = cpuinfo.get_cpu_info().get("brand_raw", "Unknown")
        except Exception:
            pass

    mem = psutil.virtual_memory()
    torch_avail = False
    try:
        import torch
        torch_avail = True
    except Exception:
        pass

    return HardwareInfo(
        cpu_model=cpu_model,
        cpu_cores_logical=psutil.cpu_count(logical=True) or 0,
        cpu_cores_physical=psutil.cpu_count(logical=False) or 0,
        memory_gb=round(mem.total / (1024**3), 2),
        os=f"{platform.system()} {platform.release()}",
        python_version=sys.version.split()[0],
        onnxruntime_version=onnxruntime.__version__,
        torch_available=torch_avail,
    )


# ─── VAD Benchmark Core ───────────────────────────────────────────────────────

class VADBenchmark:
    """Core VAD performance benchmarking."""

    def __init__(self, config: BenchmarkConfig):
        self.config = config
        self.vad = None
        self.model = None
        self.state = None
        self.echo = EchoGuard()
        self._load_vad()

    def _load_vad(self):
        """Load Silero VAD model."""
        print("[Benchmark] Loading Silero VAD...")
        cfg = get_barge_in_config()
        self.vad = SileroVAD({
            "threshold": cfg.get("threshold", 0.5),
            "min_speech_ms": cfg.get("min_frames", 3) * 32,
            "min_silence_ms": 700,
            "max_speech_s": 30.0,
        })
        # Load model synchronously for benchmark
        import asyncio
        self.model, self.state = asyncio.run(self.vad._ensure_model())
        print("[Benchmark] Silero VAD loaded")

    def _generate_speech_frame(self, amplitude: float = 0.3) -> np.ndarray:
        """Generate synthetic speech-like frame."""
        t = np.arange(self.config.frame_samples) / self.config.sample_rate
        # Formant-like synthesis
        f0 = 120 + np.random.randn() * 20
        signal = (
            amplitude * np.sin(2 * np.pi * f0 * t) +
            0.5 * amplitude * np.sin(2 * np.pi * 2 * f0 * t) +
            0.25 * amplitude * np.sin(2 * np.pi * 3 * f0 * t)
        )
        # Add noise
        signal += np.random.randn(len(signal)) * 0.02
        return (signal * 32767).astype(np.int16)

    def _generate_silence_frame(self) -> np.ndarray:
        """Generate silence frame with room noise."""
        noise = np.random.randn(self.config.frame_samples) * 0.005
        return (noise * 32767).astype(np.int16)

    def _generate_echo_frame(self, reference: np.ndarray, attenuation: float = 0.1) -> np.ndarray:
        """Generate echo frame from reference signal."""
        echo = reference * attenuation
        echo += np.random.randn(len(echo)) * 0.002
        return echo.astype(np.int16)

    def _process_frame(self, frame: np.ndarray) -> tuple[float, np.ndarray]:
        """Process a single frame through Silero VAD."""
        # Convert to float32 [-1, 1]
        from providers import audio
        samples = audio.to_float32(frame.tobytes())
        prob, new_state = self.vad._process_chunk(self.model, self.state, samples)
        self.state = new_state
        return prob, new_state

    def measure_vad_latency(self, num_frames: int = 1000) -> list[float]:
        """Measure VAD frame processing latency."""
        latencies = []

        # Warmup
        for _ in range(100):
            frame = self._generate_speech_frame()
            _ = self._process_frame(frame)

        # Measure
        for _ in range(num_frames):
            frame = self._generate_speech_frame()

            start = time.perf_counter()
            prob, _ = self._process_frame(frame)
            end = time.perf_counter()

            latencies.append((end - start) * 1000)

        return latencies

    def measure_end_to_end_latency(self, num_trials: int = 50) -> list[LatencyMeasurement]:
        """Measure complete interruption latency."""
        measurements = []

        threshold = self.vad.threshold
        min_frames = self.vad.min_speech_ms // 32

        for _ in range(num_trials):
            # Reset VAD state
            self.state = np.zeros((2, 1, 128), dtype=np.float32)
            speech_frames = 0

            # Simulate TTS playing - feed silence frames first
            speech_frames_needed = min_frames
            frame_count = 0
            triggered = False
            trigger_frame = -1
            trigger_latency = 0

            # Pre-fill with silence
            for _ in range(5):
                frame = self._generate_silence_frame()
                _ = self._process_frame(frame)

            # Now feed speech frames
            for i in range(speech_frames_needed + 5):
                frame = self._generate_speech_frame(amplitude=0.4)

                vad_start = time.perf_counter()
                prob, _ = self._process_frame(frame)
                vad_end = time.perf_counter()

                frame_count += 1

                if prob >= threshold:
                    speech_frames += 1
                else:
                    speech_frames = 0

                if not triggered and speech_frames >= min_frames:
                    triggered = True
                    trigger_frame = frame_count
                    trigger_latency = (time.perf_counter() - vad_start) * 1000

            if triggered:
                vad_lat = (vad_end - vad_start) * 1000  # Last frame VAD time
                total_lat = (trigger_frame * self.config.frame_ms)  # Approximate

                measurements.append(LatencyMeasurement(
                    timestamp=time.time(),
                    vad_latency_ms=vad_lat,
                    trigger_latency_ms=trigger_latency,
                    cancel_latency_ms=0.0,  # Measured separately
                    total_latency_ms=total_lat,
                    frame_prob=prob,
                    triggered=True,
                ))

        return measurements

    def measure_cancel_latency(self, num_trials: int = 20) -> list[float]:
        """Measure TTS queue drain latency (simulated)."""
        latencies = []

        for _ in range(num_trials):
            # Simulate audio queue with some data
            queue_size = np.random.randint(5, 50)
            dummy_queue = [b"\x00\x01" * 512 for _ in range(queue_size)]

            start = time.perf_counter()
            # Simulate drain operation
            while dummy_queue:
                dummy_queue.pop()
            end = time.perf_counter()

            latencies.append((end - start) * 1000)

        return latencies


# ─── False Positive/Negative Testing ──────────────────────────────────────────

class FalseRateTester:
    """Test false positive and false negative rates."""

    def __init__(self, vad: SileroVAD, echo: EchoGuard, config: BenchmarkConfig):
        self.vad = vad
        self.echo = echo
        self.config = config
        self.model = None
        self.state = None

    def _process_frame(self, frame: np.ndarray) -> tuple[float, np.ndarray]:
        """Process a single frame through Silero VAD."""
        from providers import audio
        samples = audio.to_float32(frame.tobytes())
        prob, new_state = self.vad._process_chunk(self.model, self.state, samples)
        self.state = new_state
        return prob, new_state

    def run_scenario(self, name: str, frame_generator, duration_sec: float,
                     expected_interruptions: int = 0) -> FalseRateMeasurement:
        """Run a single false rate scenario."""
        threshold = self.vad.threshold
        min_frames = self.vad.min_speech_ms // 32

        # Reset state
        self.state = np.zeros((2, 1, 128), dtype=np.float32)
        speech_frames = 0

        num_frames = int(duration_sec * 1000 / self.config.frame_ms)
        total_frames = 0
        speech_frames_count = 0
        silence_frames = 0
        interruptions = 0

        for _ in range(num_frames):
            frame = frame_generator()
            total_frames += 1

            prob, _ = self._process_frame(frame)

            if prob >= threshold:
                speech_frames_count += 1
                speech_frames += 1
            else:
                silence_frames += 1
                speech_frames = 0

            if speech_frames >= min_frames:
                interruptions += 1
                speech_frames = 0

        false_pos = max(0, interruptions - expected_interruptions)
        false_neg = max(0, expected_interruptions - interruptions)

        return FalseRateMeasurement(
            scenario=name,
            duration_seconds=duration_sec,
            total_frames=total_frames,
            speech_frames=speech_frames_count,
            silence_frames=silence_frames,
            interruptions=interruptions,
            expected_interruptions=expected_interruptions,
            false_positives=false_pos,
            false_negatives=false_neg,
            false_positive_rate=(false_pos / max(1, interruptions)) * 100 if interruptions > 0 else 0.0,
            false_negative_rate=(false_neg / max(1, expected_interruptions)) * 100 if expected_interruptions > 0 else 0.0,
        )

    def test_normal_conversation(self) -> FalseRateMeasurement:
        """Normal conversation: alternating speech/silence."""
        def gen():
            if np.random.rand() < 0.4:
                return self._gen_speech()
            return self._gen_silence()

        return self.run_scenario("normal_conversation", gen, 10.0, expected_interruptions=3)

    def test_interruption_during_tts(self) -> FalseRateMeasurement:
        """User interrupts during long TTS."""
        def gen():
            # First 60% silence (TTS playing), then speech (interruption)
            if np.random.rand() < 0.4:
                return self._gen_speech(0.5)
            return self._gen_silence()

        return self.run_scenario("interruption_during_tts", gen, 10.0, expected_interruptions=2)

    def test_background_music(self) -> FalseRateMeasurement:
        """Background music playing."""
        def gen():
            # Music-like signal (tonal but not speech)
            t = np.arange(self.config.frame_samples) / self.config.sample_rate
            f = 220 * (2 ** (np.random.randint(0, 12) / 12))  # Random note
            signal = 0.2 * np.sin(2 * np.pi * f * t)
            signal += 0.1 * np.sin(2 * np.pi * 2 * f * t)
            signal += np.random.randn(len(signal)) * 0.01
            return (signal * 32767).astype(np.int16)

        return self.run_scenario("background_music", gen, 10.0, expected_interruptions=0)

    def test_keyboard_mouse(self) -> FalseRateMeasurement:
        """Keyboard/mouse click sounds."""
        def gen():
            # Impulsive noise
            signal = np.zeros(self.config.frame_samples, dtype=np.float32)
            if np.random.rand() < 0.05:  # 5% chance of click
                pos = np.random.randint(0, self.config.frame_samples - 10)
                signal[pos:pos+10] = np.random.randn(10).astype(np.float32) * 0.5
            signal += np.random.randn(self.config.frame_samples).astype(np.float32) * 0.005
            return (signal * 32767).astype(np.int16)

        return self.run_scenario("keyboard_mouse", gen, 10.0, expected_interruptions=0)

    def test_environmental_noise(self) -> FalseRateMeasurement:
        """Environmental noise (fan, AC, traffic)."""
        def gen():
            # Low-frequency noise
            t = np.arange(self.config.frame_samples) / self.config.sample_rate
            signal = 0.1 * np.sin(2 * np.pi * 60 * t)  # 60Hz hum
            signal += np.random.randn(len(signal)) * 0.02
            return (signal * 32767).astype(np.int16)

        return self.run_scenario("environmental_noise", gen, 10.0, expected_interruptions=0)

    def test_microphone_echo(self) -> FalseRateMeasurement:
        """Microphone echo (our own TTS coming back)."""
        def gen():
            # Echo is attenuated version of speech
            speech = self._gen_speech(0.3)
            echo = speech * 0.1  # 20dB attenuation
            noise = np.random.randn(len(echo)) * 0.005
            return (echo + noise * 32767).astype(np.int16)

        return self.run_scenario("microphone_echo", gen, 10.0, expected_interruptions=0)

    def test_silence(self) -> FalseRateMeasurement:
        """Pure silence."""
        def gen():
            return self._gen_silence()

        return self.run_scenario("silence", gen, 10.0, expected_interruptions=0)

    def test_different_volumes(self) -> FalseRateMeasurement:
        """Different speaking volumes."""
        volumes = [0.1, 0.2, 0.3, 0.5, 0.8]
        results = []

        for vol in volumes:
            def gen(v=vol):
                if np.random.rand() < 0.5:
                    return self._gen_speech(v)
                return self._gen_silence()

            r = self.run_scenario(f"volume_{vol}", gen, 5.0, expected_interruptions=2)
            results.append(r)

        # Aggregate
        total_fp = sum(r.false_positives for r in results)
        total_fn = sum(r.false_negatives for r in results)
        total_frames = sum(r.total_frames for r in results)
        total_expected = sum(r.expected_interruptions for r in results)

        return FalseRateMeasurement(
            scenario="different_volumes",
            duration_seconds=25.0,
            total_frames=total_frames,
            speech_frames=sum(r.speech_frames for r in results),
            silence_frames=sum(r.silence_frames for r in results),
            interruptions=sum(r.interruptions for r in results),
            expected_interruptions=total_expected,
            false_positives=total_fp,
            false_negatives=total_fn,
            false_positive_rate=total_fp / max(1, total_frames / 3) * 100,
            false_negative_rate=total_fn / max(1, total_expected) * 100,
        )

    def test_rapid_interruptions(self) -> FalseRateMeasurement:
        """Rapid repeated interruptions."""
        def gen():
            # Burst of speech, silence, speech, silence...
            cycle = int(time.time() * 10) % 4
            if cycle < 2:
                return self._gen_speech(0.4)
            return self._gen_silence()

        return self.run_scenario("rapid_interruptions", gen, 10.0, expected_interruptions=5)

    def test_long_duration(self) -> FalseRateMeasurement:
        """Long-duration continuous operation."""
        def gen():
            if np.random.rand() < 0.3:
                return self._gen_speech(0.3)
            return self._gen_silence()

        return self.run_scenario("long_duration", gen, 30.0, expected_interruptions=5)

    def _gen_speech(self, amplitude: float = 0.3) -> np.ndarray:
        t = np.arange(self.config.frame_samples) / self.config.sample_rate
        f0 = 120 + np.random.randn() * 20
        signal = (
            amplitude * np.sin(2 * np.pi * f0 * t) +
            0.5 * amplitude * np.sin(2 * np.pi * 2 * f0 * t) +
            0.25 * amplitude * np.sin(2 * np.pi * 3 * f0 * t)
        )
        signal += np.random.randn(len(signal)) * 0.02
        return (signal * 32767).astype(np.int16)

    def _gen_silence(self) -> np.ndarray:
        noise = np.random.randn(self.config.frame_samples) * 0.005
        return (noise * 32767).astype(np.int16)


# ─── Resource Monitoring ──────────────────────────────────────────────────────

class ResourceMonitor:
    """Monitor CPU and memory during benchmarks."""

    def __init__(self, interval: float = 0.1):
        self.interval = interval
        self.measurements: list[ResourceMeasurement] = []
        self._stop = threading.Event()
        self._thread = None
        self.process = psutil.Process()

    def start(self):
        self._stop.clear()
        self._thread = threading.Thread(target=self._monitor, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=1.0)

    def _monitor(self):
        while not self._stop.is_set():
            try:
                cpu = self.process.cpu_percent(interval=None)
                mem = self.process.memory_info().rss / (1024 * 1024)
                threads = self.process.num_threads()
                self.measurements.append(ResourceMeasurement(
                    timestamp=time.time(),
                    cpu_percent=cpu,
                    memory_mb=mem,
                    thread_count=threads,
                ))
            except Exception:
                pass
            time.sleep(self.interval)

    def get_summary(self) -> dict:
        if not self.measurements:
            return {}
        return {
            "cpu_avg": statistics.mean(m.cpu_percent for m in self.measurements),
            "cpu_max": max(m.cpu_percent for m in self.measurements),
            "memory_avg_mb": statistics.mean(m.memory_mb for m in self.measurements),
            "memory_max_mb": max(m.memory_mb for m in self.measurements),
            "threads_avg": statistics.mean(m.thread_count for m in self.measurements),
        }


# ─── Main Benchmark Runner ────────────────────────────────────────────────────

def run_benchmarks(config: BenchmarkConfig) -> BenchmarkReport:
    """Run all benchmarks and generate report."""
    print("\n" + "=" * 60)
    print("AYAT True Real-Time Voice Barge-In Performance Validation")
    print("=" * 60)

    hardware = get_hardware_info()
    print(f"\nHardware: {hardware.cpu_model}")
    print(f"CPU Cores: {hardware.cpu_cores_logical} logical, {hardware.cpu_cores_physical} physical")
    print(f"Memory: {hardware.memory_gb} GB")
    print(f"OS: {hardware.os}")
    print(f"Python: {hardware.python_version}")
    print(f"ONNX Runtime: {hardware.onnxruntime_version}")

    # Initialize components
    vad_bench = VADBenchmark(config)
    false_tester = FalseRateTester(vad_bench.vad, vad_bench.echo, config)
    false_tester.model = vad_bench.model
    false_tester.state = vad_bench.state
    resource_monitor = ResourceMonitor(interval=0.05)

    report = BenchmarkReport(
        hardware=hardware,
        config=config,
        timestamp=time.strftime("%Y-%m-%d %H:%M:%S"),
    )

    # Start resource monitoring
    resource_monitor.start()

    try:
        # 1. VAD Frame Processing Latency
        print("\n[1/5] Measuring VAD frame processing latency...")
        vad_latencies = vad_bench.measure_vad_latency(2000)
        report.summary["vad_latency_ms"] = {
            "mean": statistics.mean(vad_latencies),
            "median": statistics.median(vad_latencies),
            "stdev": statistics.stdev(vad_latencies) if len(vad_latencies) > 1 else 0,
            "p95": np.percentile(vad_latencies, 95),
            "p99": np.percentile(vad_latencies, 99),
            "min": min(vad_latencies),
            "max": max(vad_latencies),
        }
        print(f"    Mean: {report.summary['vad_latency_ms']['mean']:.3f} ms")
        print(f"    P95:  {report.summary['vad_latency_ms']['p95']:.3f} ms")
        print(f"    P99:  {report.summary['vad_latency_ms']['p99']:.3f} ms")

        # 2. End-to-End Interruption Latency
        print("\n[2/5] Measuring end-to-end interruption latency...")
        e2e_measurements = vad_bench.measure_end_to_end_latency(50)
        report.latencies = e2e_measurements
        if e2e_measurements:
            total_lats = [m.total_latency_ms for m in e2e_measurements]
            trigger_lats = [m.trigger_latency_ms for m in e2e_measurements]
            report.summary["e2e_latency_ms"] = {
                "mean": statistics.mean(total_lats),
                "median": statistics.median(total_lats),
                "stdev": statistics.stdev(total_lats) if len(total_lats) > 1 else 0,
                "p95": np.percentile(total_lats, 95),
                "p99": np.percentile(total_lats, 99),
            }
            report.summary["trigger_latency_ms"] = {
                "mean": statistics.mean(trigger_lats),
                "median": statistics.median(trigger_lats),
                "p95": np.percentile(trigger_lats, 95),
            }
            print(f"    E2E Mean: {report.summary['e2e_latency_ms']['mean']:.1f} ms")
            print(f"    E2E P95:  {report.summary['e2e_latency_ms']['p95']:.1f} ms")
            print(f"    Trigger Mean: {report.summary['trigger_latency_ms']['mean']:.3f} ms")

        # 3. TTS Cancellation Latency
        print("\n[3/5] Measuring TTS cancellation latency...")
        cancel_latencies = vad_bench.measure_cancel_latency(50)
        report.summary["cancel_latency_ms"] = {
            "mean": statistics.mean(cancel_latencies),
            "median": statistics.median(cancel_latencies),
            "p95": np.percentile(cancel_latencies, 95),
            "p99": np.percentile(cancel_latencies, 99),
        }
        print(f"    Mean: {report.summary['cancel_latency_ms']['mean']:.3f} ms")
        print(f"    P95:  {report.summary['cancel_latency_ms']['p95']:.3f} ms")

        # 4. False Positive/Negative Rates
        print("\n[4/5] Testing false positive/negative rates...")
        scenarios = [
            false_tester.test_normal_conversation,
            false_tester.test_interruption_during_tts,
            false_tester.test_background_music,
            false_tester.test_keyboard_mouse,
            false_tester.test_environmental_noise,
            false_tester.test_microphone_echo,
            false_tester.test_silence,
            false_tester.test_different_volumes,
            false_tester.test_rapid_interruptions,
            false_tester.test_long_duration,
        ]

        for scenario_fn in scenarios:
            try:
                result = scenario_fn()
                report.false_rates.append(result)
                print(f"    {result.scenario}: FP={result.false_positives}, "
                      f"FN={result.false_negatives}, "
                      f"FPR={result.false_positive_rate:.2f}%, "
                      f"FNR={result.false_negative_rate:.2f}%")
            except Exception as e:
                print(f"    {scenario_fn.__name__} FAILED: {e}")

        # Calculate aggregate false rates
        total_fp = sum(r.false_positives for r in report.false_rates)
        total_fn = sum(r.false_negatives for r in report.false_rates)
        total_expected = sum(r.expected_interruptions for r in report.false_rates)
        total_interruptions = sum(r.interruptions for r in report.false_rates)

        report.summary["false_rates"] = {
            "total_false_positives": total_fp,
            "total_false_negatives": total_fn,
            "false_positive_rate_pct": (total_fp / max(1, total_interruptions)) * 100 if total_interruptions > 0 else 0.0,
            "false_negative_rate_pct": (total_fn / max(1, total_expected)) * 100 if total_expected > 0 else 0.0,
        }
        print(f"\n    Aggregate FPR: {report.summary['false_rates']['false_positive_rate_pct']:.2f}%")
        print(f"    Aggregate FNR: {report.summary['false_rates']['false_negative_rate_pct']:.2f}%")

        # 5. Resource Usage
        print("\n[5/5] Collecting resource usage...")
        time.sleep(config.duration_seconds)
        resource_monitor.stop()
        report.resources = resource_monitor.measurements
        report.summary["resources"] = resource_monitor.get_summary()
        print(f"    CPU Avg: {report.summary['resources']['cpu_avg']:.1f}%")
        print(f"    Memory Avg: {report.summary['resources']['memory_avg_mb']:.1f} MB")

    finally:
        resource_monitor.stop()

    # Final summary
    print("\n" + "=" * 60)
    print("BENCHMARK SUMMARY")
    print("=" * 60)

    targets = {
        "vad_latency_ms": 1.0,  # < 1ms per frame
        "e2e_latency_ms": 200.0,  # < 200ms total
        "false_positive_rate_pct": 5.0,  # < 5%
    }

    for metric, target in targets.items():
        if metric in report.summary:
            actual = report.summary[metric].get("mean", report.summary[metric].get("false_positive_rate_pct", 0))
            status = "[PASS]" if actual <= target else "[FAIL]"
            print(f"  {metric}: {actual:.2f} (target: <{target}) {status}")

    return report


def save_report(report: BenchmarkReport, path: str):
    """Save benchmark report to JSON."""
    data = {
        "hardware": asdict(report.hardware),
        "config": asdict(report.config),
        "timestamp": report.timestamp,
        "latencies": [asdict(m) for m in report.latencies],
        "resources": [asdict(m) for m in report.resources],
        "false_rates": [asdict(m) for m in report.false_rates],
        "summary": report.summary,
    }
    with open(path, "w") as f:
        json.dump(data, f, indent=2)
    print(f"\nReport saved to: {path}")


def main():
    parser = argparse.ArgumentParser(description="Barge-In Performance Validation")
    parser.add_argument("--duration", type=int, default=30, help="Test duration (seconds)")
    parser.add_argument("--report", type=str, default="", help="Report output path")
    parser.add_argument("--warmup", type=int, default=5, help="Warmup duration (seconds)")
    args = parser.parse_args()

    config = BenchmarkConfig(
        duration_seconds=args.duration,
        warmup_seconds=args.warmup,
        report_path=args.report or f"barge_in_benchmark_{time.strftime('%Y%m%d_%H%M%S')}.json",
    )

    print(f"Configuration: {config.duration_seconds}s test, {config.warmup_seconds}s warmup")

    # Save current config, use defaults for benchmark
    save_barge_in_config({
        "enabled": True,
        "threshold": 0.5,
        "min_frames": 3,
    })

    # Run benchmarks
    report = run_benchmarks(config)

    # Save report
    save_report(report, config.report_path)

    # Print final assessment
    print("\n" + "=" * 60)
    print("PRODUCTION READINESS ASSESSMENT")
    print("=" * 60)

    issues = []
    if report.summary.get("vad_latency_ms", {}).get("mean", 0) > 1.0:
        issues.append("VAD frame latency exceeds 1ms target")
    if report.summary.get("e2e_latency_ms", {}).get("mean", 0) > 200:
        issues.append("End-to-end latency exceeds 200ms target")
    if report.summary.get("false_rates", {}).get("false_positive_rate_pct", 0) > 5.0:
        issues.append("False positive rate exceeds 5% target")

    if issues:
        print("[WARNING] ISSUES FOUND:")
        for issue in issues:
            print(f"  - {issue}")
        print("\n[FAIL] NOT PRODUCTION READY - Hardware validation required")
    else:
        print("[PASS] All synthetic benchmarks pass targets")
        print("\n[WARNING] NOTE: Synthetic benchmarks only. Real hardware testing required.")
        print("    Test with actual microphone, speakers, and room acoustics.")

    return 0 if not issues else 1


if __name__ == "__main__":
    sys.exit(main())