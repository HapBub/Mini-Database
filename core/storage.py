#################### SETUP ####################
import pandas as pd

# expected type of every field (user_id is not listed: storage assigns it itself)
SCHEMA = {
    "name": str,
    "job_title": str,
    "company": str,
    "city": str,
    "years_experience": int,
    "salary": int,
}

#################### IMPLEMENTATION ####################
class Storage:
    """Raw records as a dict (user_id -> record). Validates input; knows nothing about indexes."""

    # --------------- initializer ---------------
    def __init__(self):
        self.records = {}   # user_id -> record dict
        self.next_id = 1    # next unused id; only ever goes up

    # ---------- internal validator ----------
    @staticmethod
    def _check_types(values):
        """Raises ValueError if a value has the wrong type for its field"""
        for field, value in values.items():
            expected = SCHEMA[field]
            # bool counts as int in Python, so it is rejected explicitly
            if not isinstance(value, expected) or isinstance(value, bool):
                raise ValueError(f"{field} must be {expected.__name__}, got {value!r}")

    # ---------- data loader ----------
    def load_csv(self, path):
        """Replaces the content with a csv file (needs a user_id column; rows aren't validated)"""
        df = pd.read_csv(path)
        self.records = {r["user_id"]: r for r in df.to_dict("records")}
        self.next_id = max(self.records) + 1  # max instead of len: ids may have gaps, never overwrite one

    # ----------- access method(s) ----------
    def get(self, user_id):
        """Returns the record, or None if it doesn't exist"""
        return self.records.get(user_id)

    # ---------- update methods ----------
    def insert(self, record):
        """
        Stores a new record under a fresh user_id and returns it.
        Raises ValueError (nothing changes) on missing fields or wrong types.
        """
        # validate first: nothing changes unless the record is complete and correctly typed
        missing = set(SCHEMA) - set(record)
        if missing:
            raise ValueError(f"Missing field(s): {sorted(missing)}")
        self._check_types({field: record[field] for field in SCHEMA})

        user_id = self.next_id  # always larger than any existing id, so it can't collide
        self.next_id += 1
        record = {**record, "user_id": user_id}  # copy of the record with the assigned user_id
        self.records[user_id] = record
        return record

    def delete(self, user_id):
        """Returns the removed record (the engine needs its old values), or None"""
        return self.records.pop(user_id, None)

    def update(self, user_id, **changes):
        """
        Returns the OLD values of the changed fields (None if no such user).
        Raises ValueError (nothing changes) on unknown fields or wrong types.
        """
        record = self.records.get(user_id)
        if record is None: return None
        changes.pop("user_id", None)              # the key can't be changed

        # validate first: unknown names before types, since _check_types looks names up in SCHEMA
        unknown = set(changes) - set(SCHEMA)
        if unknown:
            raise ValueError(f"Unknown field(s): {sorted(unknown)}")
        self._check_types(changes)

        old = {field: record[field] for field in changes}     # old values, needed to fix the indexes
        record.update(changes)
        return old