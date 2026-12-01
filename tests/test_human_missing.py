"""Pruebas sintéticas del protocolo futuro; sin acceso a respuestas reales."""
from pathlib import Path
from types import SimpleNamespace
import copy
import tempfile
import unittest

import validacion_humana_side_b as h


class MissingEvaluationTests(unittest.TestCase):
    def setUp(self):
        self.ranks=[dict(representation=h.REPRESENTATION,profile=profile,policy=policy,
                         position=str(i),artist_mbid=aid,artist_name=aid,example_track='Sintético',
                         group='low_observed')
                    for profile in ('rock','pop')
                    for policy,artists in (('A_pop25_sin_tope','ab'),('C_pop05_sin_tope','bcd'))
                    for i,aid in enumerate(artists,1)]
        self.key=h.build_key(self.ranks)

    def row(self,pid,artist,value,profile='rock'):
        item=next(r for r in self.key if r['artist_mbid']==artist and r['profile']==profile)
        return dict(dict.fromkeys(h.RATING_FIELDS,''),participant_id=pid,profile=profile,
                    item_id=item['item_id'],relevance_1_5=value)

    def full(self,pid,values='1534',profile='rock'):
        return [self.row(pid,a,v,profile) for a,v in zip('abcd',values)]

    def test_rating_states_and_invalid_values(self):
        for v in ('1','2','3','4','5'):
            self.assertEqual(h.parse_rating(v),('valid',int(v)))
        self.assertEqual(h.parse_rating(' ne '),('ne',None))
        self.assertEqual(h.parse_rating('  '),('blank',None))
        for v in ('0','6','1.0','NaN','N/A','-1','3,5','abc',None):
            with self.assertRaises(ValueError):
                h.parse_rating(v)

    def test_union_denominators_and_overlap(self):
        report=h.analyze_records(self.key,{'P01':['rock']},{'P01':self.full('P01')})
        s=report['summary'][0]
        self.assertEqual((s['expected'],s['A_expected'],s['C_expected']),(4,2,3))
        self.assertEqual((s['mean_A'],s['mean_C'],s['mean_paired_difference_C_minus_A']),(3,4,1))
        self.assertEqual(s['complete_participants'],1)

    def test_ne_blank_missing_and_unreturned_sheet(self):
        received={'P01':self.full('P01'),
                  'P02':[self.row('P02','a','5'),self.row('P02','b','NE'),self.row('P02','c','')]}
        report=h.analyze_records(self.key,{'P01':['rock'],'P02':['rock','pop'],'P03':['rock']},received)
        summaries={s['profile']:s for s in report['summary']}
        s=summaries['rock']
        self.assertEqual((s['expected'],s['valid'],s['ne'],s['blank'],s['missing_row']),(12,5,1,1,5))
        self.assertEqual((s['assigned_participants'],s['received_sheets'],s['complete_participants'],s['excluded_participants']),(3,2,1,2))
        self.assertAlmostEqual(sum(s[k+'_share'] for k in h.STATES),1)
        self.assertAlmostEqual(s['paired_coverage'],1/3)
        self.assertEqual(s['mean_A'],3)
        self.assertEqual(summaries['pop']['missing_row'],4)
        self.assertIsNone(summaries['pop']['mean_C'])
        self.assertEqual(summaries['pop']['complete_participants'],0)
        row=next(r for r in report['coverage'] if r['participant_id']=='P02' and r['profile']=='rock')
        self.assertEqual(row['A_mean'],5)
        self.assertIsNone(row['C_mean'])
        self.assertFalse(row['paired_complete'])

    def test_no_pairs_and_all_ne_never_zero(self):
        r=h.analyze_records(self.key,{'P01':['rock']},{'P01':self.full('P01',['NE']*4)})
        s=r['summary'][0]
        self.assertEqual(s['ne'],4)
        self.assertEqual(s['valid'],0)
        self.assertIsNone(s['mean_A'])
        self.assertIsNone(s['mean_C'])
        self.assertIsNone(s['mean_paired_difference_C_minus_A'])
        self.assertIsNone(r['coverage'][0]['A_mean'])

    def test_paired_equal_weight_before_rounding(self):
        r=h.analyze_records(self.key,{'P01':['rock'],'P02':['rock']},
                            {'P01':self.full('P01'),'P02':self.full('P02','1112')})
        s=r['summary'][0]
        self.assertAlmostEqual(s['mean_A'],2)
        self.assertAlmostEqual(s['mean_C'],(4+4/3)/2)
        self.assertAlmostEqual(s['mean_paired_difference_C_minus_A'],(1+1/3)/2)

    def test_reject_invalid_duplicate_and_unassigned(self):
        row=self.row('P01','a','1')
        bad=[{'P02':[row]}, {'P01':[row,row]}, {'P01':[self.row('P01','a','0')]},
             {'P01':[self.row('P01','a','3','pop')]}, {'P01':[dict(row,participant_id='P02')]}]
        for received in bad:
            with self.assertRaises(ValueError):
                h.analyze_records(self.key,{'P01':['rock']},received)

    def test_key_duplicate_or_empty_policy(self):
        with self.assertRaises(ValueError):
            h.validate_key(self.key+[self.key[0]])
        rows=[dict(r,C_position='') for r in self.key if r['A_position']!='']
        with self.assertRaises(ValueError):
            h.validate_key(rows)

    def test_prepare_freezes_assignments_before_delivery(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'study'
            ranks=Path(tmp)/'ranks.csv'
            h.write_csv(ranks,list(self.ranks[0]),self.ranks)
            args=SimpleNamespace(out=str(out),rankings=str(ranks),dataset=None,profiles=['rock'],participant='P01')
            h.prepare(args)
            rows=h.read_csv(out/'private'/'evaluation_key.csv')
            self.assertEqual(h.read_assignments(out,rows),{'P01':['rock']})
            with self.assertRaises(FileExistsError):
                h.prepare(args)
            (out/'ratings'/'P01.csv').unlink()
            report=h.analyze(SimpleNamespace(out=str(out)))
            self.assertEqual(report['summary'][0]['missing_row'],4)
            self.assertEqual(report['summary'][0]['received_sheets'],0)
            self.assertEqual(h.read_csv(out/'analysis'/'summary_by_profile.csv')[0]['mean_A'],'')
            changed=copy.deepcopy(rows)
            changed[0]['artist_name']='alterado'
            with self.assertRaisesRegex(ValueError,'clave congelada'):
                h.read_assignments(out,changed)

    def test_no_legacy_inference_or_repository_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError,'asignaciones previas'):
                h.read_assignments(Path(tmp),self.key)
        with self.assertRaises(ValueError):
            h.private_out(h.ROOT/'data/validacion_humana_v0_3')
        with self.assertRaises(ValueError):
            h.pseudonym('nombre-apellido')

    def test_synthetic_cli_check(self):
        h.synthetic_check()

    def test_public_ui_keeps_human_evidence_withdrawn(self):
        from app_gradio import _evaluation_note
        import pandas as pd
        note=_evaluation_note(pd.DataFrame({'private':['PRIVATE_TEST_ONLY']}))
        self.assertIn('retirada',note)
        self.assertIn('NE',note)
        self.assertNotIn('PRIVATE_TEST_ONLY',note)


if __name__=='__main__':
    unittest.main()
