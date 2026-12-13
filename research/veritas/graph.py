"""Emit JSONL provenance edges for reference assets only. No inferred identity edges."""
import json
from core import read


def edges():
    for folder in ('sicily', 'kmnist'):
        for row in read(folder):
            source = row['source']
            relations = [('derived_from', source)]
            if folder == 'sicily':
                relations.append(('edited_as', row['function']))
                for field in ('TM', 'EDH', 'EDR', 'EDCS', 'PHI', 'DOI', 'inventory'):
                    if field in row['ids']:
                        relations.append(('catalogued_as', field+':'+row['ids'][field]))
            else:
                relations.append(('plate_row', row['row']))
            for relation, target in relations:
                yield dict(subject=row['id'], relation=relation, object=target,
                           evidence=source, review='pending')


if __name__ == '__main__':
    for edge in edges():
        print(json.dumps(edge))
