#################### SETUP ####################
from core.storage import Storage
from core.indexing import AVLIndex
from core.graph import Graph
from core.analytics import Analytics

INDEXED_FIELDS = ["user_id", "salary", "years_experience"]


#################### IMPLEMENTATION ####################
class QueryEngine:
    """Owns the storage and the indexes, and keeps them in sync on every change."""

    # --------------- initializer ---------------
    def __init__(self, csv_path, edges_path=None):
        self.storage = Storage()
        self.storage.load_csv(csv_path)
        self.indexes = {field: AVLIndex(field) for field in INDEXED_FIELDS}
        for index in self.indexes.values():
            index.build(self.storage.records)
        self.graph = Graph()
        if edges_path is not None:
            self.graph.load_edges(edges_path)
        self.analytics = Analytics(self)

    # ---------- read methods ----------
    def search(self, user_id):
        """Returns a list with the user's record (empty if not found)"""
        ids = self.indexes["user_id"].find(user_id)
        return [self.storage.get(i) for i in ids]

    def search_by(self, field, value):
        """Returns the records whose indexed field equals value"""
        ids = self.indexes[field].find(value)
        return [self.storage.get(i) for i in ids]

    def range_query(self, field, lo, hi, limit=100):
        """Returns (total matches for lo <= field <= hi, records of the first `limit` matches)"""
        ids = self.indexes[field].range(lo, hi)
        return len(ids), [self.storage.get(i) for i in ids[:limit]]

    # ---------- write methods (storage first, then every index) ----------
    def insert(self, record):
        """Stores a new record and indexes it; returns it. Raises ValueError (nothing changes) if invalid"""
        rec = self.storage.insert(record)
        for field, index in self.indexes.items():
            index.add(rec[field], rec["user_id"])
        return rec

    def delete(self, user_id):
        """Removes a user from the storage and every index; returns the record (None if not found)"""
        rec = self.storage.delete(user_id)      # storage first: it returns the old values the indexes need
        if rec is None:
            return None
        for field, index in self.indexes.items():
            index.remove(rec[field], user_id)
        self.graph.remove_node(user_id)         # a deleted user must not stay in friends' lists
        return rec

    def update(self, user_id, **changes):
        """Updates fields and moves the user to their new index keys; returns the record (None if not found)"""
        old = self.storage.update(user_id, **changes)   # old values of the changed fields
        if old is None:
            return None
        rec = self.storage.get(user_id)
        for field, old_value in old.items():
            if field in self.indexes and old_value != rec[field]:   # only indexed fields that really changed
                self.indexes[field].remove(old_value, user_id)
                self.indexes[field].add(rec[field], user_id)
        return rec

    # ---------- graph methods ----------
    def _records(self, ids):
        """Records of the given ids (ids without a record are skipped)"""
        records = (self.storage.get(i) for i in ids)
        return [record for record in records if record is not None]

    def connections(self, user_id):
        """Records of the user's connections"""
        return self._records(self.graph.neighbors(user_id))

    def connect(self, u, v):
        """Connects two existing users. Raises ValueError for unknown users or u == v"""
        if u == v:
            raise ValueError("A user can't be connected to themselves")
        for user_id in (u, v):
            if self.storage.get(user_id) is None:
                raise ValueError(f"User {user_id} doesn't exist")
        self.graph.add_edge(u, v)

    def disconnect(self, u, v):
        """Removes the connection between u and v (if any)"""
        self.graph.remove_edge(u, v)

    def shortest_path(self, start, goal):
        """Records of the users on a shortest chain of connections, or None (no chain / unknown user)"""
        if self.storage.get(start) is None or self.storage.get(goal) is None:
            return None
        path = self.graph.shortest_path(start, goal)
        return None if path is None else self._records(path)

    def top_connected(self, k=10):
        """(record, number of connections) of the k most connected users"""
        pairs = [(self.storage.get(i), degree) for i, degree in self.graph.top_connected(k)]
        return [(record, degree) for record, degree in pairs if record is not None]

    def components(self):
        """Sizes of the connected components, largest first (users with no connection count as size 1)"""
        return self.graph.connected_components(node_ids=self.storage.records)