# MiniDB – A Scalable Data Management System

MiniDB is an in-memory database developed for the DS115 Data Structures and Algorithms course. The project demonstrates how efficient data structures such as AVL Trees can be used to manage and query large datasets while supporting graph-based relationships and statistical analysis.

## Features

- Store over one million records in memory
- Fast CRUD operations
- AVL Tree indexing
- Efficient range queries
- Graph representation of relationships
- Graph traversal and pathfinding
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
│   ├── storage.py
│   ├── indexing.py
│   ├── query_engine.py
│   ├── graph.py
│   ├── analytics.py
│   └── ds_collection.py
│
├── data/
│   ├── dataset.csv
│   ├── edges.csv
│   └── generator.py
│
├── ui/
│   └── app.py
│
├── main.py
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

- Breadth-First Search (BFS)
- Shortest path
- Connectivity operations

### Analytics

- Minimum
- Maximum
- Average
- Median
- Top-K values

## Installation

```bash
pip install pandas numpy faker streamlit
```

## Running the application

```bash
python main.py
```

or

```bash
streamlit run ui/app.py
```

## Complexity Summary

| Operation | Complexity |
|-----------|------------|
| Insert | O(log n) |
| Delete | O(log n) |
| Search | O(log n) |
| Update | O(log n) |
| Range Query | O(log n + k) |
| Min/Max | O(log n) |
| Average | O(n) |
| Median | O(log n) |

## Technologies

- Python
- Pandas
- NumPy
- Faker
- Streamlit

## Author

Davit Meliksetyan