import json
from typing import TypedDict

def load_json(file_path: str) -> dict:
    with open(file_path, 'r', encoding="utf-8") as f:
        return json.load(f) 
    
def dump_json(file_path: str, data: dict):
    with open(file_path, 'w', encoding="utf-8") as f:
        json.dump(data, f, indent=4)