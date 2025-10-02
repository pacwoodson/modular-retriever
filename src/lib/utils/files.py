import json

def read_file(file_path):
    with open(file_path, 'r') as file:
        return file.read()

def write_file(file_path, content):
    with open(file_path, 'w') as file:
        file.write(content)

def read_json(file_path):
    raw = read_file(file_path)
    return json.loads(raw)

def write_json(data, file_path):
    dump = json.dumps(data)
    with open(file_path, 'w') as file:
        file.write(dump)
