import json
from pathlib import Path
import subprocess
import sys
import unittest

CLI=Path(__file__).resolve().parents[1]/'tools'/'nb_reload_acceptance.py'

class ReloadAcceptanceTest(unittest.TestCase):
    def play(self,track,mode='confirmed'):
        data=subprocess.check_output([sys.executable,'-B',str(CLI),'--track',track,'--mode',mode],text=True)
        return [json.loads(row) for row in data.splitlines()]

    def test_city_rollback_reopens_only_after_fresh_commit(self):
        track,=self.play('city')
        p={r['phase']:r for r in track['points']}
        for phase in ('reserved_not_applied','restored_checkpoint','stale_old_receipt'):
            self.assertFalse(p[phase]['shortcut_available'])
        self.assertTrue(p['restored_checkpoint']['ordinary_market_available'])
        before=[r for r in track['points'] if r['phase']=='before_fresh_observation']
        self.assertEqual([(r['epoch'],r['reply']) for r in before],[(1,'inspect'),(2,'inspect')])
        self.assertEqual(p['duplicate_rejected']['receipt'],'unmatched')
        self.assertEqual(p['stale_old_turn']['receipt'],'unmatched')
        self.assertEqual(p['stale_old_receipt']['receipt'],'unmatched')
        for phase in ('first_applied','fresh_receipt_applied'):
            self.assertEqual(p[phase]['receipt'],'lifted')
            self.assertTrue(p[phase]['shortcut_available'])
        self.assertEqual((p['first_quay']['reply'],p['second_quay']['reply']),('reached_quay','reached_quay'))
        self.assertEqual((p['first_quay']['committed_lifts'],p['second_quay']['committed_lifts']),(1,2))
        self.assertEqual((p['first_quay']['epoch'],p['second_quay']['epoch']),(1,2))

    def test_committed_parcel_is_per_slot_and_never_duplicated(self):
        track,=self.play('errand')
        p={r['phase']:r for r in track['points']}
        self.assertEqual(p['before_delivery']['result'],'parcel_not_delivered')
        self.assertEqual(p['before_delivery']['options'],['present_package'])
        self.assertEqual(p['delivered']['options'],['ask_about_stew'])
        self.assertEqual(p['same_slot_still_delivered']['options'],['ask_about_stew'])
        for phase in ('pick_up_repeat_rejected','copy_rejected','delivery_repeat_rejected',
                      'foreign_slot_rejected','foreign_previous_lineage_still_rejected',
                      'foreign_scope_stale','same_slot_still_delivered','foreign_remains_undelivered'):
            self.assertIs(p[phase]['receipt'],False)
        self.assertEqual(p['foreign_slot_rejected']['result'],'ordinary_conversation')
        self.assertEqual(p['no_duplicate_parcel']['result'],'parcel_delivered')
        for phase in ('no_duplicate_parcel','same_slot_still_delivered'):
            self.assertEqual((p[phase]['committed_pickups'],p[phase]['committed_deliveries']),(1,1))
        self.assertEqual(p['foreign_remains_undelivered']['result'],'parcel_not_delivered')
        self.assertEqual((p['foreign_remains_undelivered']['committed_pickups'],
                          p['foreign_remains_undelivered']['committed_deliveries']),(1,0))

    def test_two_negative_receipts_recover_without_claiming_native(self):
        both=self.play('all','retry')
        self.assertEqual(both,self.play('all','retry'))
        self.assertEqual([r['track'] for r in both],['city','errand'])
        for t in both:
            self.assertTrue(t['synthetic'])
            self.assertFalse(t['engine_changed'])
            self.assertFalse(t['native_verified'])
            self.assertFalse(t['actual_save_loaded'])
        city,errand=({r['phase']:r for r in t['points']} for t in both)
        self.assertEqual(city['blocked_receipt']['receipt'],'blocked')
        self.assertFalse(city['blocked_receipt']['shortcut_available'])
        self.assertIs(errand['unconfirmed_reservation_lost']['receipt'],False)
        self.assertIs(errand['stale_pickup_at_current_scene']['receipt'],False)
        self.assertEqual(errand['picked_up']['committed_pickups'],1)
