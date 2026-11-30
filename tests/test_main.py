import json, tempfile, unittest
from pathlib import Path
from main import enqueue, load_queue, valid_url, save_queue
class OutboxTests(unittest.TestCase):
    def test_url_validation(self):
        self.assertTrue(valid_url("https://example.com/hook")); self.assertFalse(valid_url("file:///tmp/x"))
    def test_enqueue_persists_event(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"queue.json"; event_id=enqueue(path,"https://example.com/hook",{"ok":True})
            data=load_queue(path); self.assertEqual(data[0]["id"],event_id); self.assertEqual(data[0]["payload"],{"ok":True})
    def test_rejects_non_array_queue(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"q.json"; path.write_text("{}")
            with self.assertRaises(ValueError): load_queue(path)
if __name__=="__main__": unittest.main()
