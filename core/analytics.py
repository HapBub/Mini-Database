#################### IMPLEMENTATION ####################
class Analytics:
    """
    Statistics over the engine's records.
    Uses the AVL indexes where they help (min, max, median, top-K); average and group statistics scan the storage.
    """

    # --------------- initializer ---------------
    def __init__(self, engine):
        self.engine = engine

    # ---------- statistics on one indexed field ----------
    def min_max(self, field):
        """(smallest, largest) value of an indexed field.   Time: O(log n)"""
        index = self.engine.indexes[field]
        return index.min_key(), index.max_key()

    def average(self, field):
        """Mean of a field (None if there are no records).   Time: O(n)"""
        records = self.engine.storage.records
        if not records:
            return None
        return sum(record[field] for record in records.values()) / len(records)

    def median(self, field):
        """
        Median of an indexed field (None if there are no records), without sorting the records:
        the index already lists the values in order, so we walk it and count ids until the middle.
        Time: O(d), d = number of distinct values
        """
        n = len(self.engine.storage.records)
        if n == 0:
            return None
        lower_pos, upper_pos = (n - 1) // 2, n // 2     # the same position when n is odd
        seen = 0
        lower_value = None
        for value, ids in self.engine.indexes[field].items():
            seen += len(ids)                            # this value covers positions up to seen - 1
            if lower_value is None and seen > lower_pos:
                lower_value = value
            if seen > upper_pos:
                return value if value == lower_value else (lower_value + value) / 2

    def top_k(self, field, k=10):
        """Records with the k highest values of an indexed field, highest first.   Time: O(k log n)"""
        ids = self.engine.indexes[field].largest(k)
        return [self.engine.storage.get(i) for i in ids]

    # ---------- statistics per group ----------
    def group_stats(self, group_field="job_title", value_field="salary"):
        """
        Count, average and median of value_field for every value of group_field,
        as a list of dicts, highest median first.
        Time: O(n log n) (one pass to group, then each group is sorted)
        """
        groups = {}
        for record in self.engine.storage.records.values():
            groups.setdefault(record[group_field], []).append(record[value_field])
        stats = []
        for group, values in groups.items():
            values.sort()
            n = len(values)
            middle = n // 2
            median = values[middle] if n % 2 else (values[middle - 1] + values[middle]) / 2
            stats.append({"group": group, "count": n, "average": round(sum(values) / n, 1), "median": median})
        return sorted(stats, key=lambda row: row["median"], reverse=True)