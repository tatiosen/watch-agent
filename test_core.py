import json
import tempfile
import unittest
from pathlib import Path

from watch_agent.core import Catalog, Store


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.store = Store(':memory:')

    def test_isolation_deduplication_and_scoped_delete(self):
        self.store.add('friends', 'Anna', 'like', 'mysteries')
        self.store.add('friends', 'Anna', 'like', 'mysteries')
        self.store.add('friends', 'Leo', 'dislike', 'horror')
        self.store.add('other', 'Anna', 'like', 'comedy')
        self.assertEqual(len(self.store.list('friends')), 2)
        anna = self.store.list('friends', 'Anna')[0]
        self.assertFalse(self.store.delete('friends', 'Leo', anna['id']))
        self.assertTrue(self.store.delete('friends', 'Anna', anna['id']))
        self.assertEqual(len(self.store.list('other', 'Anna')), 1)

    def test_invalid_memory_is_rejected(self):
        with self.assertRaises(ValueError):
            self.store.add('friends', 'Anna', 'temporary', 'tonight only')


class CatalogTests(unittest.TestCase):
    def test_constraints_and_unknown_values(self):
        titles = [
            dict(title='A', kind='series', runtime_minutes=40, rating=8.0, description='mystery', tags=[]),
            dict(title='B', kind='series', runtime_minutes=None, rating=None, description='mystery', tags=[]),
            dict(title='C', kind='movie', runtime_minutes=100, rating=6.0, description='comedy', tags=[]),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'catalog.json'
            path.write_text(json.dumps(titles))
            catalog = Catalog(path)
            self.assertEqual([x['title'] for x in catalog.search('mystery', 'series', 45, 7)], ['A'])
            self.assertEqual(len(catalog.search('mystery', 'series')), 2)
            self.assertEqual(catalog.search('comedy', 'movie', 90, 0), [])
            with self.assertRaises(ValueError):
                catalog.search(kind='documentary')


if __name__ == '__main__':
    unittest.main()
