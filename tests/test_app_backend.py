"""End-to-end smoke tests for LogSentinel backend parsing, model scoring, and explainability."""
from pathlib import Path
import sys
import unittest

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.components.visuals import render_highlighted_log_html
from src.data.log_parser import LogParserEngine
from src.models.explainer import explain_deeplog_session, explain_transformer_session
from src.models.loaders import load_profile_models, score_sessions


class TestLogSentinelPipeline(unittest.TestCase):
    """Verify HDFS and BGL end-to-end inference and explainability on unseen sample logs."""

    def test_hdfs_demo_pipeline(self) -> None:
        parser = LogParserEngine(ROOT_DIR / "checkpoints", system="HDFS")
        self.assertEqual(len(parser.templates), 45)

        sample_text = (ROOT_DIR / "app" / "samples" / "hdfs_mixed_demo.log").read_text(encoding="utf-8")
        sessions, stats = parser.parse_raw_text(sample_text)
        self.assertEqual(len(sessions), 7)
        self.assertEqual(stats["unseen_events"], 0)

        models = load_profile_models(ROOT_DIR, system="HDFS")
        tf_scores = score_sessions(models["Transformer"], [s.sequence for s in sessions])
        dl_scores = score_sessions(models["DeepLog"], [s.sequence for s in sessions])
        self.assertEqual(len(tf_scores), 7)
        self.assertEqual(len(dl_scores), 7)

        # Check explainability + safe HTML escaping on the first anomaly (blk_6279226377833208445)
        attack_sess = next(s for s in sessions if s.session_id == "blk_6279226377833208445")
        tf_exp = explain_transformer_session(models["Transformer"], attack_sess.sequence)
        dl_exp = explain_deeplog_session(models["DeepLog"], attack_sess.sequence)
        self.assertTrue(tf_exp.is_anomaly)
        self.assertAlmostEqual(float(tf_exp.weights.sum()), 1.0, places=5)

        html_out = render_highlighted_log_html(
            attack_sess.events, attack_sess.raw_lines, parser.templates, tf_exp, dl_exp
        )
        self.assertIn("E33", html_out)

        # Check silent early termination session (blk_10161372395851679: 2 INFO lines -> <EOS> flagged!)
        early_sess = next(s for s in sessions if s.session_id == "blk_10161372395851679")
        dl_early = explain_deeplog_session(models["DeepLog"], early_sess.sequence)
        self.assertTrue(dl_early.is_anomaly)
        self.assertEqual(dl_early.steps[-1].event, "<EOS>")

    def test_bgl_demo_pipeline(self) -> None:
        parser = LogParserEngine(ROOT_DIR / "checkpoints", system="BGL")
        self.assertEqual(len(parser.templates), 400)

        sample_text = (ROOT_DIR / "app" / "samples" / "bgl_mixed_demo.log").read_text(encoding="utf-8")
        sessions, _ = parser.parse_raw_text(sample_text)
        self.assertEqual(len(sessions), 5)

        models = load_profile_models(ROOT_DIR, system="BGL")
        tf_scores = score_sessions(models["Transformer"], [s.sequence for s in sessions])
        dl_scores = score_sessions(models["DeepLog"], [s.sequence for s in sessions])

        # Window index 2 is W202272 (known hardware machine check -> Transformer flags it)
        self.assertGreaterEqual(float(tf_scores[2]), models["Transformer"].threshold)
        # Window index 4 is W202856 (unseen drift fault -> DeepLog flags it)
        self.assertGreater(float(dl_scores[4]), models["DeepLog"].threshold)

    def test_streamlit_ui_headless(self) -> None:
        from streamlit.testing.v1 import AppTest

        at = AppTest.from_file(str(ROOT_DIR / "app" / "app.py"), default_timeout=30)
        at.run()
        self.assertEqual(len(at.exception), 0, f"UI exceptions on HDFS: {at.exception}")
        # Switch system profile selectbox to BGL and re-run
        at.sidebar.selectbox[0].select("BGL").run()
        self.assertEqual(len(at.exception), 0, f"UI exceptions on BGL: {at.exception}")
        print("UI warnings count:", len(at.warning))


if __name__ == "__main__":
    unittest.main(verbosity=2)
