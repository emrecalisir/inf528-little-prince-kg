"""Step a (entity linking): list Wikidata candidates for each major node, so the right QID
can be chosen by hand. Uses the public Wikidata search API (wbsearchentities).
    python final/wikidata/search_candidates.py  > final/wikidata/candidates.txt
"""
import json
import time
import urllib.parse
import urllib.request

UA = {"User-Agent": "inf528-course-project/1.0 (student project)"}
SEARCH = {  # graph node name -> search text
    "The Little Prince (book)": "The Little Prince", "Asteroid B-612": "B 612", "Earth": "Earth", "Sahara Desert": "Sahara",
    "Antoine de Saint-Exupery": "Antoine de Saint-Exupéry", "Consuelo de Saint-Exupery": "Consuelo de Saint-Exupéry",
    "Leon Werth": "Léon Werth", "Charles Lindbergh": "Charles Lindbergh", "Land Morrow Lindbergh": "Land Morrow Lindbergh",
    "Charles De Koninck": "Charles De Koninck", "Thomas De Koninck": "Thomas De Koninck",
    "Silvia Hamilton Reinhardt": "Silvia Hamilton", "Eugene Reynal": "Eugene Reynal",
    "Letter to a Hostage": "Letter to a Hostage", "Reynal & Hitchcock": "Reynal & Hitchcock",
    "The Morgan Library & Museum": "Morgan Library & Museum", "New York City": "New York City",
    "Asharoken": "Asharoken", "Quebec": "Quebec City", "Saint-Amour": "Saint-Amour Jura",
    "The Baobabs": "Adansonia",
}

def search(text):
    q = urllib.parse.urlencode({"action": "wbsearchentities", "search": text, "language": "en",
                                "limit": 6, "format": "json"})
    req = urllib.request.Request("https://www.wikidata.org/w/api.php?" + q, headers=UA)
    for attempt in range(5):  # the public API sometimes resets the connection
        try:
            time.sleep(1)
            return json.load(urllib.request.urlopen(req, timeout=30)).get("search", [])
        except OSError:
            time.sleep(3 * (attempt + 1))
    return []


def characters_of_the_book():
    """Wikidata items that are 'present in work' (P1441) The Little Prince (Q25338)."""
    q = """SELECT ?item ?itemLabel ?itemDescription WHERE {
             ?item wdt:P1441 wd:Q25338 .
             SERVICE wikibase:label { bd:serviceParam wikibase:language "en,fr". } }"""
    url = "https://query.wikidata.org/sparql?" + urllib.parse.urlencode({"query": q, "format": "json"})
    req = urllib.request.Request(url, headers=UA)
    for attempt in range(5):
        try:
            rows = json.load(urllib.request.urlopen(req, timeout=60))["results"]["bindings"]
            return [(r["item"]["value"].rsplit("/", 1)[1], r["itemLabel"]["value"],
                     r.get("itemDescription", {}).get("value", "")) for r in rows]
        except OSError:
            time.sleep(3 * (attempt + 1))
    return []

if __name__ == "__main__":
    print("## Characters of the book in Wikidata (P1441 present in work = Q25338)")
    for qid, label, desc in characters_of_the_book():
        print(f"   {qid:>10}  {label} - {desc}")
    for node, text in SEARCH.items():
        print(f"## {node}  (search: {text})")
        for h in search(text):
            print(f"   {h['id']:>10}  {h.get('label','')} - {h.get('description','')}")
