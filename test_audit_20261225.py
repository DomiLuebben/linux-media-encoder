# -*- coding: utf-8 -*-
"""Regression tests for the audit of 2026-12-25; media is encoded for real."""

import os
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import QMimeData, QPointF, Qt, QUrl
from PyQt6.QtGui import QDropEvent, QImage
from PyQt6.QtWidgets import QApplication, QMessageBox

import mainwindow
import presets
from export_settings_dialog import ExportSettingsDialog


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)


def write_exif_jpeg(path, orientation):
    """300x200 JPEG with an EXIF orientation tag, built without extra packages."""
    plain = path + ".plain.jpg"
    ffmpeg("-f", "lavfi", "-i", "color=red:s=300x200", "-frames:v", "1", plain)
    with open(plain, "rb") as handle:
        data = handle.read()
    os.remove(plain)
    tiff = (b"II*\x00\x08\x00\x00\x00\x01\x00\x12\x01\x03\x00\x01\x00\x00\x00"
            + bytes([orientation]) + b"\x00\x00\x00\x00\x00\x00\x00")
    body = b"Exif\x00\x00" + tiff
    with open(path, "wb") as handle:
        handle.write(data[:2] + b"\xff\xe1" + (len(body) + 2).to_bytes(2, "big") + body + data[2:])


class AuditCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication(sys.argv)
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dir = cls.tmp.name
        cls.clip = os.path.join(cls.dir, "clip.mp4")
        ffmpeg("-f", "lavfi", "-i", "testsrc=s=320x180:d=0.4:r=25",
               "-c:v", "libx264", "-pix_fmt", "yuv420p", cls.clip)
        cls.portrait = os.path.join(cls.dir, "portrait.mp4")
        ffmpeg("-display_rotation", "90", "-i", cls.clip, "-c", "copy", cls.portrait)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        patcher = patch.object(mainwindow.MainWindow, "_notify", lambda *a, **k: None)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.window = mainwindow.MainWindow()
        self.addCleanup(self.window.deleteLater)

    def wait(self, condition, timeout=10):
        end = time.monotonic() + timeout
        while not condition() and time.monotonic() < end:
            self.app.processEvents()
            time.sleep(0.005)
        self.assertTrue(condition(), "timed out")

    def add(self, path):
        self.window._add_file_to_queue(path)
        job = self.window.jobs[-1]
        self.wait(lambda: "source_size" in job)
        return job


class RotationTest(AuditCase):
    def test_phone_video_uses_displayed_size(self):
        self.assertEqual(self.add(self.portrait)["source_size"], (180, 320))
        self.assertEqual(self.add(self.clip)["source_size"], (320, 180))

    def test_dialog_uses_displayed_size(self):
        dialog = ExportSettingsDialog(self.portrait, "/tmp/x.mp4", dict(presets.PRESETS["Schnell 720p30 (MP4 H.264)"]))
        self.addCleanup(dialog.deleteLater)
        self.wait(lambda: dialog._probe_done)
        self.assertEqual((dialog.source_info["width"], dialog.source_info["height"]), (180, 320))
        dialog.done(0)

    def test_exif_photo_preview_matches_ffmpeg(self):
        photo = os.path.join(self.dir, "photo.jpg")
        write_exif_jpeg(photo, 6)
        job = self.add(photo)
        self.assertEqual(job["source_size"], (200, 300))
        self.assertEqual(self.window._rotated_source_dims(0), (200, 300))
        out = os.path.join(self.dir, "photo.png")
        ffmpeg(*presets.get_ffmpeg_args(photo, out, job["settings"])[1:])
        image = QImage(out)
        self.assertEqual((image.width(), image.height()), (200, 300))

    def test_dialog_preview_follows_job_rotation(self):
        photo = os.path.join(self.dir, "plain.png")
        ffmpeg("-f", "lavfi", "-i", "color=red:s=300x200", "-frames:v", "1", photo)
        settings = dict(presets.PRESETS["PNG (Bild) - Verlustfrei"], rotate=90)
        dialog = ExportSettingsDialog(photo, "/tmp/x.png", settings)
        self.addCleanup(dialog.deleteLater)
        self.wait(lambda: dialog._probe_done and dialog.preview_frame_path)
        shown = dialog.preview_label.pixmap()
        self.assertLess(shown.width(), shown.height())
        self.assertEqual(dialog._rotated_source_size(), (200, 300))
        dialog.done(0)


class CropTest(AuditCase):
    CROP = {"x": 0, "y": 20, "w": 320, "h": 140}

    def test_video_crop_survives_presets_and_formats(self):
        job = self.add(self.clip)
        for box, text in ((self.window.combo_preset, "Schnell 720p30 (MP4 H.264)"),
                          (self.window.combo_preset, "YouTube 720p HD"),
                          (self.window.combo_format, "VP9 (WebM)")):
            with self.subTest(text=text):
                job["settings"]["crop"] = dict(self.CROP)
                box.setCurrentText(text)
                self.assertEqual(job["settings"].get("crop"), self.CROP)

    def test_explicit_stream_copy_stays_a_copy(self):
        job = self.add(self.clip)
        job["settings"]["crop"] = dict(self.CROP)
        self.window.combo_preset.setCurrentText("Stream-Kopie (Verlustfrei)")
        args = presets.get_ffmpeg_args(self.clip, "o.mkv", job["settings"])
        self.assertEqual(args[args.index("-c:v") + 1], "copy")


class QueueTest(AuditCase):
    def test_panel_is_unlocked_after_the_run(self):
        job = self.add(self.clip)
        job["output_file"] = os.path.join(self.dir, "unlock.mp4")
        self.window._on_start_queue()
        self.assertFalse(self.window.settings_widget.isEnabled())
        self.wait(lambda: not self.window.is_running)
        self.assertEqual(job["status"], "Fertig")
        self.assertTrue(self.window.settings_widget.isEnabled())

    def test_file_dropped_mid_run_never_overwrites(self):
        existing = os.path.join(self.dir, "clip_lme.mp4")
        with open(existing, "wb") as handle:
            handle.write(b"keep me")
        self.addCleanup(os.remove, existing)
        self.window.is_running = True
        self.window._add_file_to_queue(self.clip)
        self.window._add_file_to_queue(self.clip)
        self.window.is_running = False
        names = [os.path.basename(j["output_file"]) for j in self.window.jobs]
        self.assertEqual(names, ["clip_lme_1.mp4", "clip_lme_2.mp4"])

    def test_declined_overwrite_keeps_finished_status(self):
        job = self.add(self.clip)
        job["status"] = "Fertig"
        job["output_file"] = self.portrait
        with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.No):
            self.window._start_single_job(0)
        self.assertEqual(job["status"], "Fertig")

    def test_duplicate_output_explains_itself(self):
        for _ in range(2):
            self.add(self.clip)["output_file"] = os.path.join(self.dir, "same.mp4")
        with patch.object(self.window, "_process_next_job"):
            self.window._on_start_queue()
        self.assertIn("same.mp4", self.window.jobs[1]["error_tail"])
        self.window.is_running = False

    def test_dialog_result_is_dropped_once_the_job_runs(self):
        job = self.add(self.clip)
        target = job["output_file"]

        def start_behind_dialog(_dialog):
            job["status"] = "Codiert..."
            return 1

        with patch.object(ExportSettingsDialog, "exec", start_behind_dialog), \
             patch.object(ExportSettingsDialog, "get_results", return_value=("/tmp/other.mp4", {})), \
             patch.object(QMessageBox, "information") as info:
            self.window._open_export_settings_dialog_for_row(0)
        info.assert_called_once()
        self.assertEqual(job["output_file"], target)

    def test_unreadable_folder_can_be_dropped(self):
        mime = QMimeData()
        mime.setUrls([QUrl.fromLocalFile(self.dir)])
        event = QDropEvent(QPointF(5, 5), Qt.DropAction.CopyAction, mime,
                           Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
        with patch("mainwindow.os.listdir", side_effect=PermissionError):
            self.window.dropEvent(event)
        self.assertEqual(self.window.jobs, [])


class OpusTest(AuditCase):
    def test_surround_layouts_encode_to_opus(self):
        for layout, channels in (("5.1(side)", 6), ("stereo", 2), ("mono", 1)):
            with self.subTest(layout=layout):
                source = os.path.join(self.dir, "in.ac3")
                target = os.path.join(self.dir, "out.webm")
                ffmpeg("-f", "lavfi", "-i", f"anullsrc=cl={layout},atrim=duration=0.3", "-c:a", "ac3", source)
                settings = {"container": "webm", "video_codec": "none",
                            "audio_codec": "libopus", "audio_bitrate": "128k"}
                ffmpeg(*presets.get_ffmpeg_args(source, target, settings)[1:])
                probe = subprocess.run(
                    ["ffprobe", "-v", "error", "-show_entries", "stream=channels", "-of", "csv=p=0", target],
                    capture_output=True, text=True, check=True)
                self.assertEqual(int(probe.stdout), channels)


if __name__ == "__main__":
    unittest.main()
