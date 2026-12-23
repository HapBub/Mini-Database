# MiniDB – A Scalable Data Management System

MiniDB is an in-memory database developed for the DS115 Data Structures and Algorithms course. The project demonstrates how efficient data structures such as AVL Trees can be used to manage and query large datasets while supporting graph-based relationships and statistical analysis.

## Screenshots

![Range query compared with a full scan](images/range-query.png)
![Shortest path between two users](images/shortest-path.png)

## Features

- Store over one million records in memory
- Fast CRUD operations
- AVL Tree indexing
- Efficient range queries
- Graph representation of relationships
- Shortest path, connected components and most-connected users
- Statistical analytics
- Streamlit web interface

## Dataset

The dataset represents a professional social network.

Each record contains:

- user_id
- name
- job_title
- company
- city
- years_experience
- salary

Connections between users are stored separately as an edge list.

The dataset is generated using:

- Faker
- NumPy
- Pandas

## Project Structure

```
project/
│
├── core/
│   ├── __init__.py
│   ├── storage.py
│   ├── indexing.py
│   ├── query_engine.py
│   ├── graph.py
│   ├── analytics.py
│   └── ds_collection.py
│
├── data/
│   ├── generator.py
│   ├── dataset.csv      (generated, not in the repo)
│   └── edges.csv        (generated, not in the repo)
│
├── ui/
│   └── app.py
│
├── images/
├── main.py
├── requirements.txt
├── Report.pdf
└── README.md
```

## Indexed Fields

The following fields are indexed using AVL Trees:

- user_id
- salary
- years_experience

## Supported Operations

### Storage

- Insert
- Delete
- Update
- Search

### Queries

- Exact search
- Range search

### Graph

- Shortest path (breadth-first search)
- Connected components (iterative depth-first search)
- Most connected users (heap)

### Analytics

- Minimum
- Maximum
- Average
- Median
- Top-K values

## Getting Started

Install the dependencies:

```bash
pip install -r requirements.txt
```

Generate the dataset (only needed once):

```bash
python data/generator.py
```

Run the app:

```bash
python main.py
```

Loading 1M records and building the indexes can take 1–2 minutes.

## Complexity Summary

n = records, k = results returned, d = distinct values of a field, V = users, E = connections.

| Operation | Complexity |
|-----------|------------|
| Insert | O(log n) |
| Delete | O(log n), plus removing the user's connections |
| Update | O(log n) |
| Search by indexed field | O(log n + k) |
| Range Query | O(log n + k) |
| Min/Max | O(log n) |
| Average | O(n) |
| Median | O(d) |
| Top-K values | O(k log n) |
| Shortest path | O(V + E) |
| Connected components | O(V + E), plus sorting the sizes |
| Most connected users | O(V log k) |

## Technologies

- Python
- Pandas
- NumPy
- Faker
- Streamlit

## Credits

`core/ds_collection.py` (AVL tree, queue, stack and heap priority queue) was provided by the DS115 course.

## Author

Davit Meliksetyan