from io import StringIO
from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from bo_pipeline import acquisition_settings, constraint_values, load_data, objective_vector


class CampaignTests(unittest.TestCase):
    def test_acquisition_precedence_and_aliases(self):
        self.assertEqual(acquisition_settings({}), ('EI', 2, .01))
        cfg = {'acquisition': {'default':'UCB', 'ucb_beta':4, 'ei_xi':.3}}
        self.assertEqual(acquisition_settings(cfg), ('UCB', 4, .3))
        self.assertEqual(acquisition_settings(cfg, 'PI', 0, 0), ('PI', 0, 0))
        self.assertEqual(acquisition_settings({'acquisition':{'beta':1, 'xi':.5}}), ('EI', 1, .5))
        for bad in ({'default':'BAD'}, {'beta':float('inf')}, {'xi':-1}, {'xi':True}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                acquisition_settings({'acquisition':bad})

    def test_campaign_distinguishes_text_categories_and_missing_metrics(self):
        frame = load_data(StringIO('lot,activity\n001,2\nNA,\n1,3\n'), ['lot'])
        self.assertEqual(frame.lot.tolist(), ['001', 'NA', '1'])
        with self.assertRaises(ValueError):
            objective_vector(frame, {'objective':{'metrics':{'activity':{}}}})
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            load_data(StringIO('x,activity,activity\n1,2,3\n'))

    def test_public_training_split_and_units(self):
        frame = load_data(ROOT/'examples'/'ptni_annealing'/'train.csv')
        self.assertEqual(set(frame.source_doi), {'10.3390/ma11081473'})
        self.assertEqual(set(frame.hold_h), {24})
        self.assertEqual(set(frame.anneal_C), {150, 350})
        self.assertEqual(frame.material.tolist(), ['Pt', 'Pt', 'PtNi', 'PtNi'])
        cfg = {'objective':{'metrics':{'ecsa_m2_g_Pt':{'direction':'max', 'scale':1}}},
               'constraints':[{'name':'anneal_C', 'direction':'le', 'threshold':250}]}
        np.testing.assert_allclose(objective_vector(frame, cfg), [8.1, 6.1, 11.1, 4.2])
        np.testing.assert_array_equal(constraint_values(frame, cfg), [True, False, True, False])
