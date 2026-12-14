"""ANEIRA mainstream affirmation regression tests. Run: python -m unittest dashboard.test_affirmation_intelligence"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from cryptography.fernet import Fernet

# Independent disposable database, never a member's real database.
TEMP = tempfile.TemporaryDirectory(prefix='aneira_affirmation_tests_')
os.environ['ANEIRA_DATABASE'] = str(Path(TEMP.name) / 'test.sqlite3')
os.environ['ANEIRA_ENCRYPTION_KEY'] = Fernet.generate_key().decode()
os.environ['ANEIRA_INSECURE_LOCAL'] = '1'
os.environ.pop('GEMINI_API_KEY', None)  # Offline fallback.

import storage
from dashboard import affirmation_intelligence as intelligence
from dashboard import daily_affirmation_engine as legacy
from dashboard.router import UniversalDailyCheckin, _save_checkin_and_affirmation


def checkin(n):
    return UniversalDailyCheckin(timezone_offset=0,feelings=['Focused'],other_feeling='',
        energy=3+n%3,stress=8-n%3,clarity=8,physical=6,
        sleep_hours=6.5,sleep_quality='Fair',focus=['Finances'],
        custom_focus='finances and self-care',reflection='finishing one work task')


class IntelligenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        storage.init(); intelligence.init()
        cls.first=storage.register('one@aneira.test','testpass1234')
        cls.second=storage.register('two@aneira.test','testpass1234')

    def test_01_five_days_and_canonical(self):
        previous=[]
        for n in range(5):
            day=(date.today()-timedelta(days=5-n)).isoformat()
            p=checkin(n)
            affirmation=intelligence.compose_daily(self.first,p,day)
            for old in previous:
                self.assertLess(legacy.similarity(old['full_text'],affirmation['full_text']),.52)
            self.assertFalse(any(x in affirmation['full_text'].casefold() for x in legacy.BANNED))
            self.assertIn(affirmation['lead_in'],legacy.LEADS)
            record={'universal_version':1,'local_date':day,**p.model_dump(),
                    'affirmation':affirmation['full_text']}
            saved=_save_checkin_and_affirmation(self.first,'checkin-'+day,record,affirmation,day,1000+n)
            canonical=intelligence.load_daily(self.first,day)
            self.assertEqual(saved['full_text'],canonical['full_text'])
            self.assertEqual(canonical['full_text'],record['affirmation'])
            self.assertIsNone(intelligence.load_daily(self.second,day))
            previous.append(saved)
        self.assertEqual(len({x['mirror_id'] for x in previous}),5)
        self.assertGreaterEqual(len({x['lead_in'] for x in previous}),3)
        with storage.connect() as conn:
            self.assertEqual(conn.execute('SELECT count(*) FROM daily_affirmations WHERE member_id=?',(self.first,)).fetchone()[0],5)

    def test_02_calibration_bridge_vault_delete_and_isolation(self):
        day=date.today().isoformat()
        record=intelligence.calibrate(self.first,'Overwhelmed','Nervous System Reset','','',False,day)
        self.assertTrue(record['high_activation'])
        self.assertEqual([x['type'] for x in record['cards']],list(intelligence.CARD_TYPES))
        self.assertTrue(all(x['text'] for x in record['cards']))
        new=intelligence.calibrate(self.first,'Overwhelmed','Nervous System Reset','','',False,day,record['id'])
        self.assertNotEqual(record['cards'],new['cards'])
        self.assertNotEqual(record['id'],new['id'])
        self.assertIsNone(intelligence.load_calibration(self.second,record['id']))
        card=intelligence.vault_add(self.first,record['id'],'mantra')
        self.assertEqual(len(intelligence.vault_list(self.first)),1)
        self.assertEqual(intelligence.vault_list(self.second),[])
        self.assertFalse(intelligence.vault_delete(self.second,card['id']))
        self.assertTrue(intelligence.vault_delete(self.first,card['id']))
        self.assertEqual(intelligence.vault_list(self.first),[])
        self.assertGreaterEqual(intelligence.calibration_patterns(self.first)['total'],2)
        self.assertEqual(intelligence.calibration_patterns(self.second)['total'],0)

    def test_03_banned_output_and_invented_proofs_excluded(self):
        day=date.today().isoformat()
        board=intelligence._blackboard(self.second,'Steady','Hard Boundary','','',day,False)
        self.assertFalse(board['proofs'])
        result=intelligence.calibrate(self.second,'Steady','Hard Boundary','','',False,day)
        combined=' '.join(c['text'] for c in result['cards'])
        self.assertFalse(any(word in combined.casefold() for word in intelligence.BANNED))
        self.assertNotIn('completed goal',combined.lower())
        self.assertNotIn('recorded routine',combined.lower())

    def test_04_legacy_recovery_records_unmodified(self):
        # Existing DV kind is deliberately not read or written by the mainstream engine.
        dv={'result':{'topic':'dv-affirmation'},'text':'private original record'}
        storage.save(self.first,'interactive_affirmation','recovery-do-not-edit',dv)
        intelligence.calibrate(self.first,'Drained','Relief','','',False,date.today().isoformat())
        self.assertEqual(storage.load(self.first,'interactive_affirmation','recovery-do-not-edit'),dv)

    @classmethod
    def tearDownClass(cls):
        TEMP.cleanup()


if __name__=='__main__':unittest.main()
