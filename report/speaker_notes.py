"""Speaker notes for the 9 slides (English script + short Turkish glossary for the presenter).

Each term is explained in plain words the first time it appears.
"""

NOTES = [
    # 1 title
    ("Good morning. My topic is number 7, The Little Prince.\n\n"
     "The assignment is built on one formula: LPG plus ontology plus inference equals a knowledge graph.\n"
     "- An LPG, a Labeled Property Graph, is the kind of graph Neo4j stores: nodes (things, like the Fox), "
     "relationships between them (like 'the Prince met the Fox'), labels that say what kind of node it is "
     "(Character, Planet), and properties, which are key-value details such as a name or a date.\n"
     "- An ontology is a small formal dictionary of meaning: which kinds of things exist and which "
     "relationships are allowed between which kinds.\n"
     "- Inference means using a rule to add a fact that was not written down, but follows from the facts we have.\n\n"
     "I will show the graph before and after this transformation, and then a chatbot that answers questions from "
     "the graph and says whether each answer was written in the book or produced by a rule.",
     "LPG = etiketli özellik graph'ı (Neo4j'nin tuttuğu graph türü) · node = düğüm (bir şey) · relationship = ilişki "
     "(iki şeyi bağlayan ok) · label = etiket (düğümün türü) · property = özellik (ad, tarih gibi bilgi) · "
     "ontology = kavramların ve izin verilen ilişkilerin resmi sözlüğü · inference = çıkarım (kuralla yeni bilgi üretmek)"),

    # 2 topic and plan
    ("The source text is the English Wikipedia article on The Little Prince: the introduction, the plot and the "
     "inspirations sections, about five pages. The story fits a graph very naturally: a prince leaves his asteroid "
     "B-612, visits six small planets with one adult on each, then lands on Earth, where he meets the snake, the fox "
     "and the pilot. The photos show the real people behind the story: Saint-Exupéry himself, a pilot who crashed "
     "in the Sahara in 1935, and his wife Consuelo, who inspired the Rose.\n\n"
     "The work has three steps, the same as the assignment:\n"
     "1. Build the LPG by hand with Cypher. Cypher is Neo4j's query language; CREATE is the command that adds nodes "
     "and relationships.\n"
     "2. Write an ontology in RDFS. RDFS, RDF Schema, is a simple W3C standard for ontologies: it lets us say "
     "'these are the classes', 'this class is a kind of that class', and 'this relationship goes from this class to "
     "that class'. I wrote it in Python with the rdflib library and loaded it into Neo4j with rdflib-neo4j, a library "
     "that copies RDF data into Neo4j. Then I added a consistency check and an inference rule.\n"
     "3. Build a GraphRAG chatbot in Python on Google Colab.",
     "source text = kaynak metin · Cypher = Neo4j'nin sorgu dili · CREATE = düğüm/ilişki ekleme komutu · "
     "RDFS = ontoloji yazmak için basit W3C standardı · rdflib = Python'da RDF/ontoloji kütüphanesi · "
     "rdflib-neo4j = ontolojiyi Neo4j'e aktaran kütüphane · Colab = Google'ın tarayıcıda çalışan Python ortamı"),

    # 3 LPG
    ("Task 1 is the Labeled Property Graph. From the text I first wrote a flat list of facts, for example "
     "'The Little Prince VISITED Planet of the King', and then turned each fact into a Cypher CREATE statement by "
     "hand. Nothing was downloaded or generated from a ready-made graph.\n\n"
     "The result has 29 nodes and 43 relationships of 13 types. A relationship type is the name of the arrow, such "
     "as LIVES_ON, VISITED, MET or TAMED.\n\n"
     "This graph answers direct questions, because the answer is stored as an edge: which planets did the prince "
     "visit and in which order, who lives on Earth, who inspired the Rose.\n\n"
     "But it cannot answer: did the prince meet the King? The book never says 'met' for the six small planets, so "
     "there is no MET edge. We humans know he met him, because the King is the only person on that planet. The graph "
     "does not have that knowledge: it has no idea what kind of character the King is. That gap is what the "
     "ontology and the rule will fill.",
     "flat list = düz liste (her satır bir gerçek) · statement = komut · relationship type = ilişki türü / okun adı · "
     "edge = kenar, yani ilişki · direct question = graph'ta doğrudan yazılı cevabı olan soru"),

    # 3b LPG full screen
    ("The same graph, full screen, so you can read it. In the middle is the Little Prince. On the right are the six small "
     "planets he visited, each with the one adult who lives there; on the left are Earth and the characters he meets "
     "there; the purple nodes are the real people behind the book.\n\n"
     "Notice what is missing: there is no arrow from the prince to the King, the Conceited Man or any of the six "
     "adults. The prince visited their planets, but the book never says he met them.",
     "full screen = tam ekran · node = düğüm · arrow = ok (ilişki) · purple = mor (gerçek kişiler)"),

    # 4 ontology
    ("Task 2 starts with the ontology. It has two parts.\n\n"
     "First, classes, which are the kinds of things: Character, Place and RealPerson, the real people behind the "
     "book. Two classes are sub-classes: Inhabitant is a kind of Character (the six adults who each live alone on a "
     "small planet), and Planet is a kind of Place. 'Sub-class' simply means 'is a kind of'.\n\n"
     "Second, properties, which in RDFS means relationship types. Each of our 13 relationship types has a domain and "
     "a range. The domain says what kind of node the arrow may start from; the range says what kind of node it may "
     "point to. For example LIVES_ON has domain Character and range Planet: only a character can live on something, "
     "and only on a planet.\n\n"
     "The box on the left is the ontology written in Turtle, a plain-text format for RDF. I loaded it into Neo4j "
     "with rdflib-neo4j, so each class becomes a node in the database. Then every story node gets an INSTANCE_OF "
     "relationship to its class node: the King is INSTANCE_OF Inhabitant.\n\n"
     "With that, I wrote a check query: for every relationship, is the start node of the right class, and is the "
     "end node of the right class? Sub-classes count, so a Planet is accepted where a Place is required. All 43 "
     "relationships passed. To prove the check works, I added a wrong edge on purpose, Saint-Exupéry lives on the "
     "Well; the query caught both errors: a real person is not a Character, and a well is not a Planet.",
     "class = sınıf (şeylerin türü) · sub-class = alt sınıf ('bir tür ...') · property (RDFS'te) = ilişki türü · "
     "domain = okun çıkabileceği sınıf (kimden) · range = okun gidebileceği sınıf (kime) · Turtle = ontolojiyi "
     "yazmak için düz metin biçimi · INSTANCE_OF = 'şu sınıfın bir örneğidir' bağı · violation = kural ihlali"),

    # 5 inference
    ("Now the inference rule. In plain words: if someone visited a planet, and an Inhabitant lives on that planet, "
     "then they met. In logic: VISITED(c, p) and LIVES_ON(i, p) and Inhabitant(i) imply MET(c, i).\n\n"
     "Why only Inhabitants? Because the rule is an assumption that is true only for the small one-person planets. "
     "On Earth, visiting does not mean meeting everyone who lives there. The class from the ontology is what lets "
     "the rule make this distinction; the plain LPG could not.\n\n"
     "The rule is a Cypher query that creates the new MET relationships and marks each one with the property "
     "inferred: true, plus the rule's name, so we can always tell an inferred fact from a written one. It created "
     "six new relationships: the prince met the King, the Conceited Man, the Tippler, the Businessman, the "
     "Lamplighter and the Geographer. They are the red dashed arrows.\n\n"
     "So the before/after: in the LPG stage I could not answer whether the prince met the King, because that was "
     "never written. After the ontology and the rule, the MET relationship is part of the graph, and the question "
     "has an answer. The prince's meetings went from 6, all written in the book, to 12: 6 written plus 6 inferred.",
     "inference rule = çıkarım kuralı · imply (⇒) = 'ise o halde' · assumption = varsayım (kuralın doğru olduğu "
     "koşul) · inferred: true = 'bu ilişkiyi kural üretti' işareti · explicit = kitapta açıkça yazan"),

    # 5b KG full screen
    ("Here is the knowledge graph after the rule, in the same layout, so you can compare it with the graph from "
     "before. The red dashed arrows are the six new MET relationships created by rule R1: the prince met the King, the "
     "Conceited Man, the Tippler, the Businessman, the Lamplighter and the Geographer. Each red arrow passes between "
     "two planets and ends at an inhabitant. Everything else is unchanged; the rule only adds facts, it never edits "
     "the written ones.",
     "layout = yerleşim · red dashed = kırmızı kesikli · rule R1 = çıkarım kuralı · unchanged = değişmedi"),

    # 6 chatbot design
    ("Task 3 is the chatbot. It follows the GraphRAG pattern from the lecture. RAG means Retrieval-Augmented "
     "Generation: before the language model answers, we retrieve real facts and put them in its prompt, so it does "
     "not invent an answer, which is called hallucination. GraphRAG uses a graph as the source of those facts.\n\n"
     "The specific method is Text2Cypher: the language model translates the user's question into a Cypher query.\n"
     "The flow on the slide: the user asks a question; the model receives the graph schema, meaning the list of node "
     "labels, relationship types with their direction, and properties, and writes one query; Neo4j runs it; the "
     "result goes back to the model, which writes a short answer using only those facts.\n\n"
     "Three safety details. The query runner only allows reading, never changing the graph. If Neo4j rejects the "
     "query, the error message is sent back to the model once to fix it. And the last line of every answer, "
     "'Source', is computed by the code from the inferred values, not by the model, so it cannot be wrong.\n\n"
     "For the tests I used a free model that runs on my laptop, qwen3 with 8 billion parameters, through Ollama, a "
     "tool for running models locally. In the Colab notebook you can also use an API key, or copy the prompt into "
     "any chat window and paste the answer back.",
     "RAG = önce gerçek bilgiyi getirip sonra cevap üretmek · retrieval = bilgi getirme · hallucination = modelin "
     "uydurması · Text2Cypher = soruyu Cypher sorgusuna çevirmek · schema = graph'ın yapısı (etiketler, ilişki "
     "türleri, özellikler) · prompt = modele verilen talimat metni · read-only = yalnızca okuma · Ollama = modeli "
     "bilgisayarda çalıştıran araç · parameter = modelin büyüklük ölçüsü"),

    # 7 examples
    ("Here are two real answers from the chatbot, with the exact Cypher the model wrote.\n\n"
     "Did the Little Prince meet the King? The query finds a MET relationship whose inferred value is true. So the "
     "answer is yes, and the source line says it was produced by the inference rule. This fact is not in the book; "
     "it comes from the graph's reasoning.\n\n"
     "Did the Little Prince meet the Fox? The query has the same shape, but inferred is false. So the answer is yes, "
     "and the source line says it comes from a relationship written in the book.\n\n"
     "Making this difference visible, explicit versus inferred, is exactly what the assignment asked for.",
     "explicit = kitapta yazan · inferred = kuralla çıkarılan · query shape = sorgunun kalıbı"),

    # 8 errors
    ("We tested eight questions of six types: information about one entity, the relationship between two "
     "characters, path-finding, listing, comparison, and explicit versus inferred meetings. We ran the whole set "
     "four times while improving the prompt.\n\n"
     "With the first prompt, only 3 of 8 questions produced a query that even ran. The main mistakes, from the table:\n"
     "- The model read a property from a relationship it had not named. In Cypher you must give a relationship a "
     "variable name, like m, before you can read m.inferred.\n"
     "- It used old syntax, size of a pattern, which Neo4j 5 removed; the new form is COUNT with braces.\n"
     "- For 'how is X connected to Y' it guessed a MARRIED_TO edge instead of searching for a path; we gave it a "
     "shortestPath template, which finds the shortest chain of relationships between two nodes.\n"
     "- Two errors were in the answer, not the query: the model read 'inferred false' as 'did not meet', and in a "
     "path it lost the direction of an arrow. Each got one rule, and the source line moved into the code.\n\n"
     "The fix was a few clear rules plus two example question-and-query pairs in the prompt, which is called "
     "few-shot prompting. After that, all eight queries ran on the first try.",
     "variable = değişken (ilişkiye verilen kısa ad) · syntax = yazım kuralı · shortestPath = iki düğüm arasındaki en "
     "kısa ilişki zinciri · few-shot prompting = prompt'a birkaç örnek koymak · baseline = ilk, düzeltilmemiş hal"),

    # 9 conclusion
    ("Limitations. First, rule R1 is an assumption: it holds for this story's one-person planets, it is not a "
     "general law. Second, the graph is small and hand-made, so it covers only the main plot. Third, RDFS does not "
     "reason by itself inside Neo4j; we use sub-class, domain and range only through our Cypher queries, there is "
     "no automatic reasoner. Fourth, an 8-billion-parameter model needs explicit rules, and its wording can still be "
     "imprecise.\n\n"
     "Conclusion. The ontology gave the graph two things the LPG did not have: a way to validate every relationship, "
     "and a safe basis for inference. The rule added six facts, so a question that the LPG could not answer is now "
     "answerable, and the chatbot tells you whether each answer was written in the book or inferred.\n\n"
     "The photo shows the book in many of its more than 600 languages. Thank you, I am happy to take questions.",
     "limitation = sınırlılık · reasoner = otomatik çıkarım yapan yazılım · validate = doğrulamak · "
     "general law = her durumda geçerli kural"),
]


def text(i: int) -> str:
    script, tr = NOTES[i]
    return f"{script}\n\nTerimler (TR): {tr}"
