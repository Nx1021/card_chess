import json

with open(r'src\theme\button.json', 'r') as f:
    data = json.load(f)
    print(data)
    