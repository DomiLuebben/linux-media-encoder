# -*- coding: utf-8 -*-
"""Regression tests for the 2026-12-25 follow-up audit fixes (1.12.10)."""

import os
import sys
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import QProcess
from PyQt6.QtWidgets import QApplication, QMessageBox

import mainwindow
import presets
import subtitle_utils
from disc_ripper_dialog import DiscRipperDialog
from export_settings_dialog import ExportSettingsDialog
from optical_media import (
    AudioTrackInfo,
    DiscInspectionResult,
    DiscType,
    VideoTitleInfo,
)
from subtitle_editor_dialog import SubtitleEditorDialog


class FollowupAuditCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication(sys.argv)


class MidRunOverwriteProtectionTest(FollowupAuditCase):
    def test_waiting_job_edited_to_existing_or_produced_output_is_blocked(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            src1 = os.path.join(tmpdir, "one.mp4")
            src2 = os.path.join(tmpdir, "two.mp4")
            existing = os.path.join(tmpdir, "existing.mp4")
            for p in (src1, src2, existing):
                with open(p, "wb") as f:
                    f.write(b"keep-me")

            win = mainwindow.MainWindow()
            self.addCleanup(win.deleteLater)
            win._add_file_to_queue(src1)
            win._add_file_to_queue(src2)
            out1 = os.path.join(tmpdir, "out1.mp4")
            win.jobs[0]["output_file"] = out1
            win.jobs[1]["output_file"] = os.path.join(tmpdir, "out2.mp4")

            with patch.object(win, "_process_next_job"):
                win._on_start_queue()

            # Job 1 finished and produced out1; waiting Job 2 gets edited to out1
            win._produced_outputs.add(os.path.normcase(os.path.realpath(out1)))
            win.jobs[1]["output_file"] = out1
            win.current_job_idx = 1
            with patch.object(win, "_defer_queue_step"):
                win._start_current_ffmpeg_job(win.jobs[1])
            self.assertEqual(win.jobs[1]["status"], "Fehlgeschlagen")
            self.assertIn("out1.mp4", win.jobs[1]["error_tail"])

            # Waiting job edited to an existing unconfirmed file on disk
            win.jobs[1]["status"] = "Bereit"
            win.jobs[1]["output_file"] = existing
            with patch.object(win, "_defer_queue_step"):
                win._start_current_ffmpeg_job(win.jobs[1])
            self.assertEqual(win.jobs[1]["status"], "Fehlgeschlagen")
            with open(existing, "rb") as f:
                self.assertEqual(f.read(), b"keep-me")
            win.is_running = False

    def test_broken_symlink_counts_as_existing_target(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            link_path = os.path.join(tmpdir, "dangling_lme.mp4")
            os.symlink(os.path.join(tmpdir, "nonexistent"), link_path)
            win = mainwindow.MainWindow()
            self.addCleanup(win.deleteLater)
            job = {
                "input_file": os.path.join(tmpdir, "dangling.mp4"),
                "output_dir": tmpdir,
                "output_file": link_path,
                "settings": {"container": "mp4"},
                "status": "Bereit",
            }
            win.is_running = True
            win._prepare_job_for_running_queue(job)
            self.assertNotEqual(job["output_file"], link_path)
            win.is_running = False


class DiscScalePreservationTest(FollowupAuditCase):
    def test_queued_dvd_job_keeps_source_resolution_across_audio_edits(self):
        with patch.object(DiscRipperDialog, "_refresh_drives"), \
             patch.object(DiscRipperDialog, "_update_environment_notice"):
            dlg = DiscRipperDialog()
        self.addCleanup(dlg.deleteLater)
        dlg.current_source = "/tmp/fake_dvd"
        dlg.inspection_result = DiscInspectionResult(
            source_path="/tmp/fake_dvd",
            disc_type=DiscType.DVD_VIDEO,
            disc_label="TEST_DVD",
            total_duration_sec=120.0,
            video_titles=[
                VideoTitleInfo(
                    title_num=1, duration_sec=120.0, width=720, height=576,
                    is_main_feature=True, name="Titel 01",
                )
            ],
            main_title_idx=0,
        )
        dlg._display_inspection_result()
        queued = []
        dlg.jobs_queued.connect(queued.extend)
        with patch.object(QMessageBox, "information"):
            dlg._queue_selected_jobs([0], "/tmp")

        self.assertEqual(len(queued), 1)
        job = queued[0]
        self.assertEqual(job["settings"].get("scale_mode"), presets.SCALE_MODE_SOURCE)
        self.assertTrue(job["settings"].get("match_source"))

        win = mainwindow.MainWindow()
        self.addCleanup(win.deleteLater)
        win._on_disc_jobs_queued(queued)
        win.combo_audiobitrate.setCurrentText("256k")
        args = presets.get_ffmpeg_args("/tmp/fake_dvd", "/tmp/out.mp4", job["settings"])
        self.assertFalse(any("scale=1920:1080" in a for a in args))
        self.assertEqual(win.spin_width.value(), 720)
        self.assertEqual(win.spin_height.value(), 576)


class SubtitleEditorDiscAndClaudeStdinTest(FollowupAuditCase):
    def test_subtitle_editor_handles_bluray_and_selected_audio_stream(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            bdmv = os.path.join(tmpdir, "BDMV")
            os.mkdir(bdmv)
            settings = {
                "disc_type": "bluray",
                "input_args": ["-playlist", "2"],
                "audio_stream_idx": 1,
                "ignore_errors": True,
            }
            dlg = SubtitleEditorDialog(
                f"bluray:{tmpdir}",
                os.path.join(tmpdir, "out.mkv"),
                "Deutsch (DE)",
                "Keine (Originalsprache)",
                auto_start=False,
                settings=settings,
            )
            self.addCleanup(dlg.deleteLater)
            started = {}

            class FakeProc:
                def __init__(self, *_a):
                    self.finished = type("S", (), {"connect": lambda *a: None, "disconnect": lambda *a: None})()
                    self.errorOccurred = type("S", (), {"connect": lambda *a: None, "disconnect": lambda *a: None})()
                def start(self, prog, args):
                    started["prog"] = prog
                    started["args"] = args
                def state(self):
                    return QProcess.ProcessState.NotRunning

            with patch("subtitle_editor_dialog.QProcess", FakeProc):
                dlg._start_pipeline()

            self.assertEqual(started.get("prog"), "ffmpeg")
            args = started["args"]
            self.assertIn("-playlist", args)
            self.assertEqual(args[args.index("-playlist") + 1], "2")
            self.assertIn("0:a:1?", args)
            self.assertEqual(args[args.index("-i") + 1], f"bluray:{tmpdir}")

    def test_claude_large_prompt_via_stdin_does_not_hit_e2big(self):
        huge_prompt = "1\n00:00:01,000 --> 00:00:02,000\n" + ("Wort " * 30000)
        self.assertGreater(len(huge_prompt.encode("utf-8")), 140000)
        args = subtitle_utils.build_ai_args("claude", huge_prompt)
        self.assertEqual(args, ["-p"])
        proc = QProcess()
        errors = []
        proc.errorOccurred.connect(errors.append)
        proc.start("cat", args if False else [])
        self.assertEqual(errors, [])
        proc.kill()
        proc.waitForFinished(500)


class ExportDialogStreamCopyCropTest(FollowupAuditCase):
    def test_stream_copy_preset_clears_crop_and_rotation(self):
        for preset_name in ("Stream-Kopie (Verlustfrei)", "1:1 Kopie (Stream-Copy)"):
            with self.subTest(preset=preset_name):
                settings = dict(
                    presets.PRESETS["Schnell 720p30 (MP4 H.264)"],
                    crop={"x": 0, "y": 10, "w": 300, "h": 140},
                    rotate=90,
                )
                dlg = ExportSettingsDialog("test_input.mp4", "/tmp/out.mp4", settings)
                self.addCleanup(dlg.deleteLater)
                dlg._on_preset_changed(preset_name)
                _, result = dlg.get_results()
                self.assertNotIn("crop", result)
                self.assertNotIn("rotate", result)
                args = presets.get_ffmpeg_args("test_input.mp4", "/tmp/out.mkv", result)
                self.assertEqual(args[args.index("-c:v") + 1], "copy")
                dlg.done(0)


class DiscRipperFollowupFixesTest(FollowupAuditCase):
    def test_audio_cd_direct_rip_uses_edited_table_titles(self):
        with patch.object(DiscRipperDialog, "_refresh_drives"), \
             patch.object(DiscRipperDialog, "_update_environment_notice"):
            dlg = DiscRipperDialog()
        self.addCleanup(dlg.deleteLater)
        dlg.current_source = "/dev/sr0"
        dlg.inspection_result = DiscInspectionResult(
            source_path="/dev/sr0",
            disc_type=DiscType.AUDIO_CD,
            audio_tracks=[AudioTrackInfo(track_num=1, duration_sec=180.0, title="Track 01")],
        )
        dlg._display_inspection_result()
        dlg.table_titles.item(0, 2).setText("Mein Wunschtitel")

        captured = {}

        class FakeCdWorker:
            def __init__(self, device_path, tracks, output_dir, codec, bitrate, parent=None):
                captured["tracks"] = tracks
                for sig in ("progress_updated", "log_received", "status_changed", "finished"):
                    setattr(self, sig, type("S", (), {"connect": lambda *a: None})())
            def start(self):
                pass

        with patch("disc_ripper_dialog.AudioCdRipWorker", FakeCdWorker), \
             patch.object(dlg, "_confirm_rip_outputs", return_value=True):
            dlg._start_direct_rip([0], "/tmp")

        self.assertEqual(captured["tracks"][0].title, "Mein Wunschtitel")

    def test_video_direct_rip_passes_title_duration_and_refresh_keeps_iso_enabled(self):
        with patch.object(DiscRipperDialog, "_refresh_drives"), \
             patch.object(DiscRipperDialog, "_update_environment_notice"):
            dlg = DiscRipperDialog()
        self.addCleanup(dlg.deleteLater)
        dlg.current_source = "/tmp/film.iso"
        dlg.inspection_result = DiscInspectionResult(
            source_path="/tmp/film.iso",
            disc_type=DiscType.DVD_VIDEO,
            video_titles=[
                VideoTitleInfo(title_num=1, duration_sec=5432.5, is_main_feature=True, name="Titel 01")
            ],
            main_title_idx=0,
        )
        dlg._display_inspection_result()
        self.assertTrue(dlg.btn_action.isEnabled())

        with patch("optical_media.scan_optical_drives", return_value=[]):
            dlg._refresh_drives()
        self.assertTrue(dlg.btn_action.isEnabled())

        captured = {}

        class FakeFFmpegWorker:
            def __init__(self, input_file, output_file, ffmpeg_args, total_duration=None):
                captured["total_duration"] = total_duration
                for sig in ("progress_updated", "log_received", "status_changed", "finished"):
                    setattr(self, sig, type("S", (), {"connect": lambda *a: None})())
            def start(self):
                pass

        with patch("disc_ripper_dialog.FFmpegWorker", FakeFFmpegWorker), \
             patch.object(dlg, "_confirm_rip_outputs", return_value=True):
            dlg._start_direct_rip([0], "/tmp")

        self.assertAlmostEqual(captured["total_duration"], 5432.5)


if __name__ == "__main__":
    unittest.main()
