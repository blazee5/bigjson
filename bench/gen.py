import json, os, random, sys

folder = sys.argv[1]
random.seed(1)
rows = [
    json.dumps({
        "id": i,
        "user": {"name": f"user {i}", "email": f"u{i}@example.com", "tags": ["a", 'b"q', random.random()]},
        "items": [{"sku": f"S{random.randrange(9999)}", "qty": random.randrange(9), "note": "line {brace} [x] \\ end"} for _ in range(5)],
        "ok": True,
        "price": random.random() * 100,
        "nothing": None,
    })
    for i in range(4000)
]
block = ",\n".join(rows)
copies = 1_000_000_000 // len(block)


def write(name, head, tail):
    with open(os.path.join(folder, name), "w") as f:
        f.write(head + "[\n")
        for i in range(copies):
            f.write((",\n" if i else "") + block)
        f.write("\n]" + tail + "\n")


write("flat.json", "", "")
write("nested.json", '{"meta": {"version": 1}, "data": {"rows": ', ', "total": %d}}' % (copies * len(rows)))
