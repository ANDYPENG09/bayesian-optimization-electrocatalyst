import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from trace_utils import TraceRecorder


class TraceTests(unittest.TestCase):
    def test_parent_chain_and_siblings(self):
        tr = TraceRecorder()
        with tr.span('root'):
            with tr.span('fit'):
                with tr.span('objective'):
                    tr.record_output('fitted')
            with tr.span('select'):
                pass
        root, fit, obj, select = tr.spans
        self.assertIsNone(root.parent_id)
        self.assertEqual(fit.parent_id, root.span_id)
        self.assertEqual(obj.parent_id, fit.span_id)
        self.assertEqual(select.parent_id, root.span_id)
        self.assertEqual(obj.output_summary, 'fitted')

    def test_failed_span_reports_type_without_exception_payload(self):
        tr = TraceRecorder()
        with self.assertRaises(ValueError):
            with tr.span('root'):
                with tr.span('read'):
                    raise ValueError('input details')
        self.assertEqual([s.status for s in tr.spans], ['error', 'error'])
        self.assertEqual([s.notes for s in tr.spans], ['ValueError', 'ValueError'])
        self.assertTrue(all(s.duration_ms >= 0 for s in tr.spans))
