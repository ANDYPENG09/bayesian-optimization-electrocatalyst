import sys
import tempfile
import unittest
from pathlib import Path
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from import_analyzer_results import join_results
from data_io import from_csv, merge_sources

class ImportTests(unittest.TestCase):
    def test_ambiguous_source_header_and_shifted_rows_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p/'design.csv').write_text('sample_id,x\n001,10\n')
            for text in ('sample_id,qc_status,ma,ma\n001,Good,1,2\n',
                         'sample_id,qc_status,ma, ma \n001,Good,1,2\n',
                         'sample_id,qc_status\njunk,001,Good\n',
                         'sample_id,qc_status\n001\n'):
                (p/'results.csv').write_text(text)
                with self.subTest(text=text), self.assertRaises(ValueError):
                    join_results(p/'design.csv',p/'results.csv',p/'out.csv')
            self.assertFalse((p/'out.csv').exists())

    def test_preserve_literal_ids_and_quoted_fields(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p/'design.csv').write_text('\ufeffsample_id, x \n001,1\nNA,2\n1,3\n', encoding='utf-8')
            (p/'results.csv').write_text('sample_id,qc_status,note\n1,Good,"a,b"\nNA,Invalid,\n001,Good,"a\nb"\n')
            join_results(p/'design.csv',p/'results.csv',p/'out.csv')
            rows = from_csv(p/'out.csv')
            self.assertEqual(rows.sample_id.tolist(), ['001', 'NA', '1'])
            self.assertEqual(rows.x.tolist(), [1,2,3])
            self.assertEqual(rows.note.tolist(), ['a\nb', '', 'a,b'])

    def test_merge_uses_most_complete_whole_record(self):
        a = pd.DataFrame({'sample_id':['A','B'], 'x':[1,2], 'y':[' ',3]})
        b = pd.DataFrame({'sample_id':['B','A'], 'x':[4,5], 'y':[6,7]})
        merged = merge_sources(a,b)
        self.assertEqual(merged.values.tolist(), [['A',5,7],['B',2,3]])
        with self.assertRaisesRegex(ValueError, 'sample_id'):
            merge_sources(a, pd.DataFrame({'x':[1]}))

    def test_join_preserves_order_units_and_qc(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            pd.DataFrame({'sample_id':['b','a'],'pH':[2,1]}).to_csv(p/'design.csv',index=False)
            pd.DataFrame({'sample_id':['a','b'],'ma_0_9V_A_mg':[.4,.5],'qc_status':['Good','Invalid']}).to_csv(p/'results.csv',index=False)
            r=join_results(p/'design.csv',p/'results.csv',p/'out.csv')
            self.assertEqual(r.sample_id.tolist(),['b','a'])
            self.assertEqual(r.ma_0_9V_A_mg.tolist(),[.5,.4])
            self.assertEqual(r.qc_status.tolist(),['Invalid','Good'])
    def test_mismatched_duplicate_and_ambiguous_ids(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);pd.DataFrame({'sample_id':['a','b'],'pH':[1,2]}).to_csv(p/'design.csv',index=False)
            for frame in [pd.DataFrame({'sample_id':['a','c'],'qc_status':['Good']*2}),pd.DataFrame({'sample_id':['a','a'],'qc_status':['Good']*2}),pd.DataFrame({'sample_id':['a','b'],'pH':[3,4],'qc_status':['Good']*2})]:
                frame.to_csv(p/'results.csv',index=False)
                with self.assertRaises(ValueError):join_results(p/'design.csv',p/'results.csv',p/'out.csv')
            self.assertFalse((p/'out.csv').exists())
