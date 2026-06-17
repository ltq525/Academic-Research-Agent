from ddgs import DDGS

results = DDGS().text("Datawhale Hello Agents", max_results=5)

for item in results:
    print(item)