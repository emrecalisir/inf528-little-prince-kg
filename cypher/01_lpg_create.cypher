// INF 528 Assignment 4 - The Little Prince
// Task 1: Labeled Property Graph (LPG), written by hand from the source text
// (Wikipedia, "The Little Prince": introduction, Plot, Inspirations).
// No classes or ontology at this stage.
// Run on an empty database.

// ---------- Characters of the story ----------
CREATE (prince:Character {name: 'The Little Prince', role: 'protagonist', description: 'A young boy who left his asteroid to explore the universe'})
CREATE (narrator:Character {name: 'The Narrator', role: 'aircraft pilot', description: 'A pilot whose plane crashes in the Sahara desert'})
CREATE (rose:Character {name: 'The Rose', role: 'flower', description: 'Vain but loved flower that grew on the prince\'s asteroid'})
CREATE (fox:Character {name: 'The Fox', role: 'animal', description: 'Wants to be tamed and teaches that what is essential is seen with the heart'})
CREATE (snake:Character {name: 'The Snake', role: 'animal', description: 'Claims it can send the prince back home'})
CREATE (flower:Character {name: 'The Desert Flower', role: 'flower', description: 'Says men have no roots and are blown around by the wind'})
CREATE (astronomer:Character {name: 'The Turkish Astronomer', role: 'astronomer', description: 'Discovered asteroid B-612; ignored until he wore a European suit'})
CREATE (switchman:Character {name: 'The Railway Switchman', role: 'switchman', description: 'Describes passengers who rush from place to place'})
CREATE (merchant:Character {name: 'The Merchant', role: 'merchant', description: 'Sells a pill that removes the need to drink for a week, saving 53 minutes'})

// ---------- The six adults, each alone on a small planet ----------
CREATE (king:Character:Inhabitant {name: 'The King', role: 'king', description: 'Claims everyone is his subject; only gives orders that can be followed'})
CREATE (conceited:Character:Inhabitant {name: 'The Conceited Man', role: 'conceited man', description: 'Wants only to be admired'})
CREATE (tippler:Character:Inhabitant {name: 'The Tippler', role: 'tippler', description: 'Drinks to forget the shame of drinking'})
CREATE (businessman:Character:Inhabitant {name: 'The Businessman', role: 'businessman', description: 'Counts the stars in order to own them'})
CREATE (lamplighter:Character:Inhabitant {name: 'The Lamplighter', role: 'lamplighter', description: 'Lights and puts out his lamp every 30 seconds'})
CREATE (geographer:Character:Inhabitant {name: 'The Geographer', role: 'geographer', description: 'Records what explorers see but has never explored his own planet'})

// ---------- Planets and places ----------
CREATE (b612:Place:Planet {name: 'Asteroid B-612', size: 'house-sized', features: 'three tiny volcanoes (two active, one dormant), baobab seeds'})
CREATE (kingPlanet:Place:Planet {name: 'Planet of the King', visit_order: 1})
CREATE (conceitedPlanet:Place:Planet {name: 'Planet of the Conceited Man', visit_order: 2})
CREATE (tipplerPlanet:Place:Planet {name: 'Planet of the Tippler', visit_order: 3})
CREATE (businessPlanet:Place:Planet {name: 'Planet of the Businessman', visit_order: 4})
CREATE (lampPlanet:Place:Planet {name: 'Planet of the Lamplighter', visit_order: 5, sunsets_per_day: 1440, day_length: '1 minute'})
CREATE (geoPlanet:Place:Planet {name: 'Planet of the Geographer', visit_order: 6})
CREATE (earth:Place:Planet {name: 'Earth', visit_order: 7})
CREATE (sahara:Place {name: 'Sahara Desert', type: 'desert'})
CREATE (roseGarden:Place {name: 'Rose Garden', type: 'garden', description: 'A row of rosebushes on Earth'})
CREATE (well:Place {name: 'The Well', type: 'well', description: 'Found at dawn on the eighth day; saves the narrator and the prince'})

// ---------- Real people behind the story ----------
CREATE (author:RealPerson {name: 'Antoine de Saint-Exupery', occupation: 'writer and aviator', nationality: 'French'})
CREATE (consuelo:RealPerson {name: 'Consuelo de Saint-Exupery', nationality: 'Salvadoran'})
CREATE (silvia:RealPerson {name: 'Silvia Hamilton Reinhardt', city: 'New York City'})

// ---------- Where characters live ----------
CREATE (prince)-[:LIVES_ON]->(b612)
CREATE (rose)-[:LIVES_ON]->(b612)
CREATE (king)-[:LIVES_ON]->(kingPlanet)
CREATE (conceited)-[:LIVES_ON]->(conceitedPlanet)
CREATE (tippler)-[:LIVES_ON]->(tipplerPlanet)
CREATE (businessman)-[:LIVES_ON]->(businessPlanet)
CREATE (lamplighter)-[:LIVES_ON]->(lampPlanet)
CREATE (geographer)-[:LIVES_ON]->(geoPlanet)
CREATE (fox)-[:LIVES_ON]->(earth)
CREATE (snake)-[:LIVES_ON]->(earth)
CREATE (flower)-[:LIVES_ON]->(earth)
CREATE (switchman)-[:LIVES_ON]->(earth)
CREATE (merchant)-[:LIVES_ON]->(earth)

// ---------- The prince's journey ----------
CREATE (prince)-[:VISITED {order: 1}]->(kingPlanet)
CREATE (prince)-[:VISITED {order: 2}]->(conceitedPlanet)
CREATE (prince)-[:VISITED {order: 3}]->(tipplerPlanet)
CREATE (prince)-[:VISITED {order: 4}]->(businessPlanet)
CREATE (prince)-[:VISITED {order: 5}]->(lampPlanet)
CREATE (prince)-[:VISITED {order: 6}]->(geoPlanet)
CREATE (prince)-[:VISITED {order: 7}]->(earth)
CREATE (prince)-[:VISITED]->(sahara)
CREATE (prince)-[:VISITED]->(roseGarden)

// ---------- Places inside places ----------
CREATE (sahara)-[:LOCATED_ON]->(earth)
CREATE (roseGarden)-[:LOCATED_ON]->(earth)
CREATE (well)-[:LOCATED_ON]->(sahara)

// ---------- Encounters written explicitly in the text (on Earth) ----------
CREATE (prince)-[:MET]->(narrator)
CREATE (prince)-[:MET]->(snake)
CREATE (prince)-[:MET]->(flower)
CREATE (prince)-[:MET]->(fox)
CREATE (prince)-[:MET]->(switchman)
CREATE (prince)-[:MET]->(merchant)

// ---------- Feelings and bonds ----------
CREATE (prince)-[:LOVES]->(rose)
CREATE (prince)-[:TAMED]->(rose)
CREATE (prince)-[:TAMED]->(fox)

// ---------- Other events ----------
CREATE (astronomer)-[:DISCOVERED]->(b612)
CREATE (geographer)-[:RECOMMENDED]->(earth)
CREATE (narrator)-[:CRASHED_IN]->(sahara)
CREATE (narrator)-[:FOUND]->(well)
CREATE (snake)-[:BIT]->(prince)

// ---------- Real-world inspirations ----------
CREATE (consuelo)-[:INSPIRED]->(rose)
CREATE (silvia)-[:INSPIRED]->(fox)
CREATE (author)-[:INSPIRED]->(narrator)
CREATE (author)-[:MARRIED_TO]->(consuelo);
