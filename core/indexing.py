#################### SETUP ####################
from core.ds_collection import AVLTreeMap   # course-provided balanced search tree (key -> value)


#################### IMPLEMENTATION ####################
class AVLIndex:
    """
    Index on ONE field of the records (e.g. "salary").

    Internally it is an AVL tree where
        key   = a value of the field        (e.g. 52885)
        value = set of ids of every record having that value   (e.g. {1, 17, 4021})

    The index never stores the records themselves, only their ids;
    the full records stay in Storage.
    """

    # --------------- initializer ---------------
    def __init__(self, field):
        self.field = field          # name of the indexed field, e.g. "salary"
        self.tree = AVLTreeMap()    # starts empty

    # ---------- update methods ----------
    def add(self, key, rec_id):
        """Registers rec_id under key"""
        ids = self.tree.get(key)            # None if this key is not in the tree yet
        if ids is None:
            self.tree.put(key, {rec_id})
        else:
            ids.add(rec_id)                 # get() returned the tree's own set: no put needed

    def remove(self, key, rec_id):
        """Unregisters rec_id from key"""
        ids = self.tree.get(key)
        if ids is None:
            return
        ids.discard(rec_id)                 # unlike remove, doesn't fail if the id is absent
        if not ids:                         # last record with this key is gone: drop the key too,
            self.tree.remove(key)           # empty "ghost" keys would break min_key/max_key/range

    # ----------- access methods ----------
    def find(self, key):
        """Ids of all records whose field equals key (empty set if none)"""
        ids = self.tree.get(key)
        return set(ids) if ids else set()   # a copy, so callers can't modify the index's own data

    def range(self, lo, hi):
        """
        Ids of all records with lo <= value <= hi. Integer fields only:
        the course's sub_map excludes its upper bound, so hi + 1 makes hi count.

        Time: O(log n + k), k = number of ids returned
        """
        ids = []
        for entry in self.tree.sub_map(lo, hi + 1):   # entries in ascending key order
            ids.extend(entry.value)
        return ids

    def min_key(self):
        """Smallest value in the index (None if empty)"""
        entry = self.tree.first_entry       # property in the course file: no parentheses
        return entry.key if entry else None

    def max_key(self):
        """Largest value in the index (None if empty)"""
        entry = self.tree.last_entry        # property in the course file: no parentheses
        return entry.key if entry else None

    def items(self):
        """(value, set of ids) pairs in ascending order of value"""
        for entry in self.tree.entry_set():
            yield entry.key, entry.value

    def largest(self, k):
        """
        Ids of the k records with the highest values, highest first (ties in arbitrary order).
        Starts at the maximum and steps down with lower_entry.

        Time: O(k log n)
        """
        ids = []
        entry = self.tree.last_entry
        while entry is not None and len(ids) < k:
            ids.extend(entry.value)
            entry = self.tree.lower_entry(entry.key)
        return ids[:k]

    # ---------- bulk loading ----------
    def build(self, records):
        """
        Fills the index from Storage.records (user_id -> record dict).
        Called once at startup; afterwards add/remove keep the index up to date.

        Time: O(n log n), Space: O(n)
        """
        for rec_id, rec in records.items():
            self.add(rec[self.field], rec_id)