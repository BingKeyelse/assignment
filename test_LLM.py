import requests, json

url = "http://192.168.1.25:11434/api/generate"
payload = {
    "model": "gemma3:12b",
    "prompt": "Xin chào, bạn là ai?",
    "stream": True   # ← bật streaming
}

response = requests.post(url, json=payload, stream=True)
for line in response.iter_lines():
    if line:
        chunk = json.loads(line)
        print(chunk["response"], end="", flush=True)
        if chunk.get("done"):
            break
print()
