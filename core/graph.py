#################### SETUP ####################
import pandas as pd

from core.ds_collection import ArrayQueue, LinkedStack, HeapPriorityQueue   # course-provided structures


#################### IMPLEMENTATION ####################
class Graph:
    """
    Undirected connection graph stored as an adjacency dict: user_id -> list of connected user_ids.
    Stores ids only (names, salaries... stay in Storage). Users without any connection have no entry.
    """

    # --------------- initializer ---------------
    def __init__(self):
        self.adj = {}

    # ---------- loading ----------
    def load_edges(self, path):
        """Replaces the graph with the edges of a csv file (columns user_id, connected_id)"""
        df = pd.read_csv(path)
        self.adj = {}
        for u, v in zip(df["user_id"].tolist(), df["connected_id"].tolist()):   # tolist: plain ints, faster
            # edges.csv is already free of duplicates and self-loops, so no checks (speed);
            # each file row is ONE friendship but must be stored in both directions
            self.adj.setdefault(u, []).append(v)
            self.adj.setdefault(v, []).append(u)

    # ---------- update methods ----------
    def add_edge(self, u, v):
        """Connects u and v in both directions; ignores self-loops and existing edges"""
        if u == v or v in self.adj.get(u, ()):
            return
        self.adj.setdefault(u, []).append(v)
        self.adj.setdefault(v, []).append(u)

    def remove_edge(self, u, v):
        """Disconnects u and v (nothing happens if they weren't connected)"""
        if v in self.adj.get(u, ()):
            self.adj[u].remove(v)
            self.adj[v].remove(u)

    def remove_node(self, user_id):
        """Removes a user and all their connections (call it when a user is deleted)"""
        for friend in self.adj.pop(user_id, []):
            self.adj[friend].remove(user_id)    # otherwise the deleted user stays in friends' lists

    # ----------- access methods ----------
    def neighbors(self, user_id):
        """The user's connections (empty list if none); a copy, so callers can't alter the graph"""
        return list(self.adj.get(user_id, ()))

    def degree(self, user_id):
        """Number of connections"""
        return len(self.adj.get(user_id, ()))

    # ---------- graph algorithms ----------
    def shortest_path(self, start, goal):
        """
        BFS with the course's ArrayQueue: list of user ids from start to goal with the fewest hops,
        or None if not connected.
        Time: O(V + E) worst case (stops as soon as goal is reached)
        """
        if start == goal:
            return [start]
        parent = {start: None}          # node -> node we came from; doubles as the visited set
        # every node is enqueued at most once, so this capacity can never overflow
        queue = ArrayQueue(capacity=len(self.adj) + 1)
        queue.enqueue(start)
        while not queue.is_empty:
            node = queue.dequeue()
            for friend in self.adj.get(node, ()):
                if friend not in parent:
                    parent[friend] = node
                    if friend == goal:  # walk the parents back to start
                        path = [goal]
                        while parent[path[-1]] is not None:
                            path.append(parent[path[-1]])
                        return path[::-1]
                    queue.enqueue(friend)
        return None

    def connected_components(self, node_ids=None):
        """
        Sizes of all connected components, largest first.
        node_ids: every user id, so users with no connections count as components of size 1
        (the graph doesn't know them); defaults to the users that have at least one connection.
        Iterative DFS with the course's LinkedStack (no recursion: the giant component has ~1M nodes).
        Time: O(V + E)
        """
        if node_ids is None:
            node_ids = self.adj
        seen = set()
        sizes = []
        stack = LinkedStack()           # empty again after each component, so it is reused
        for start in node_ids:
            if start in seen:
                continue
            seen.add(start)
            stack.push(start)
            size = 0
            while not stack.is_empty:
                node = stack.pop()
                size += 1
                for friend in self.adj.get(node, ()):
                    if friend not in seen:
                        seen.add(friend)
                        stack.push(friend)
            sizes.append(size)
        return sorted(sizes, reverse=True)

    def top_connected(self, k):
        """
        The k users with the most connections, as (user_id, degree), most connected first.
        Keeps the k best so far in the course's HeapPriorityQueue (a min-heap keyed by degree):
        a user only enters the heap if they beat the current smallest of the k.
        Time: O(V log k)
        """
        if k <= 0:
            return []
        heap = HeapPriorityQueue()
        for user_id, friends in self.adj.items():
            degree = len(friends)
            if len(heap) < k or degree > heap.min.key:
                heap.insert(degree, user_id)
                if len(heap) > k:
                    heap.remove_min()   # drop the weakest
        top = []
        while not heap.is_empty:        # the heap yields smallest degree first
            entry = heap.remove_min()
            top.append((entry.value, entry.key))
        return top[::-1]