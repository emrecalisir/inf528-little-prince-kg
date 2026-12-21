// INF 528 Final Project - The Little Prince, full-scale graph
// Task 1: Labeled Property Graph written by hand (Cypher CREATE) from the expanded source text:
// the whole Wikipedia article "The Little Prince" (Plot, Inspirations, Background, Manuscript, Dedication),
// about 4x the text used in Assignment 4. Every node carries the labels of its class and of the
// parent classes (e.g. :Place:Planet:Asteroid), so it can be matched to the ontology later.
// Run on an empty database.

// ================= Story: characters =================
CREATE (prince:Character {name: 'The Little Prince', role: 'protagonist', description: 'A young boy who left his asteroid to explore the universe'})
CREATE (narrator:Character {name: 'The Narrator', role: 'aircraft pilot', description: 'A pilot whose plane crashes in the Sahara desert'})
CREATE (astronomer:Character {name: 'The Turkish Astronomer', role: 'astronomer', description: 'Discovered asteroid B-612; ignored until he wore a European suit'})
CREATE (switchman:Character {name: 'The Railway Switchman', role: 'switchman', description: 'Describes passengers who rush from place to place; only children look out of the windows'})
CREATE (merchant:Character {name: 'The Merchant', role: 'merchant', description: 'Sells a pill that removes the need to drink for a week'})

// the six adults, each alone on a small planet (class Inhabitant)
CREATE (king:Character:Inhabitant {name: 'The King', role: 'king', description: 'Claims everyone is his subject; only gives orders that can be followed'})
CREATE (conceited:Character:Inhabitant {name: 'The Conceited Man', role: 'conceited man', description: 'Wants only to be admired'})
CREATE (tippler:Character:Inhabitant {name: 'The Tippler', role: 'tippler', description: 'Drinks to forget the shame of drinking'})
CREATE (businessman:Character:Inhabitant {name: 'The Businessman', role: 'businessman', description: 'Counts the stars in order to own them'})
CREATE (lamplighter:Character:Inhabitant {name: 'The Lamplighter', role: 'lamplighter', description: 'Lights and puts out his lamp every 30 seconds'})
CREATE (geographer:Character:Inhabitant {name: 'The Geographer', role: 'geographer', description: 'Records what explorers see but has never explored his own planet'})

// animals (class Animal)
CREATE (fox:Character:Animal {name: 'The Fox', description: 'Wants to be tamed; teaches that what is essential is seen with the heart'})
CREATE (snake:Character:Animal {name: 'The Snake', description: 'Claims it can send the prince back home'})
CREATE (sheep:Character:Animal {name: 'The Sheep', description: 'The sheep the prince asks for; drawn inside a crate'})
CREATE (boa:Character:Animal {name: 'The Boa Constrictor', description: 'Shown in the narrator\'s first drawing, digesting an elephant'})
CREATE (elephant:Character:Animal {name: 'The Elephant', description: 'Eaten by the boa constrictor in the first drawing'})

// flowers (class Flower)
CREATE (rose:Character:Flower {name: 'The Rose', description: 'Vain but loved flower that grew on the prince\'s asteroid'})
CREATE (desertFlower:Character:Flower {name: 'The Desert Flower', description: 'Says men have no roots and are blown around by the wind'})
CREATE (gardenRoses:Character:Flower {name: 'The Garden Roses', description: 'A row of rosebushes that look just like the prince\'s rose', count: 'about five thousand'})

// ================= Story: places =================
CREATE (b612:Place:Planet:Asteroid {name: 'Asteroid B-612', size: 'house-sized', features: 'three tiny volcanoes (two active, one dormant), baobab seeds'})
CREATE (kingPlanet:Place:Planet {name: 'Planet of the King', visit_order: 1})
CREATE (conceitedPlanet:Place:Planet {name: 'Planet of the Conceited Man', visit_order: 2})
CREATE (tipplerPlanet:Place:Planet {name: 'Planet of the Tippler', visit_order: 3})
CREATE (businessPlanet:Place:Planet {name: 'Planet of the Businessman', visit_order: 4})
CREATE (lampPlanet:Place:Planet {name: 'Planet of the Lamplighter', visit_order: 5, sunsets_per_day: 1440, day_length: '1 minute'})
CREATE (geoPlanet:Place:Planet {name: 'Planet of the Geographer', visit_order: 6})
CREATE (earth:Place:Planet {name: 'Earth', visit_order: 7})
CREATE (sahara:Place:EarthPlace {name: 'Sahara Desert', type: 'desert'})
CREATE (roseGarden:Place:EarthPlace {name: 'Rose Garden', type: 'garden'})
CREATE (mountain:Place:EarthPlace {name: 'The High Mountain', type: 'mountain', description: 'The highest mountain the prince had ever seen; only his echo answered'})
CREATE (well:Place:EarthPlace {name: 'The Well', type: 'well', description: 'Found at dawn on the eighth day after the crash'})

// ================= Story: objects =================
CREATE (drawing1:Object:Drawing {name: 'Drawing Number One', description: 'A boa constrictor digesting an elephant; grown-ups think it is a hat', drawn_at_age: 6})
CREATE (drawing2:Object:Drawing {name: 'Drawing Number Two', description: 'The inside of the boa constrictor'})
CREATE (crate:Object:Drawing {name: 'The Crate Drawing', description: 'A crate with the sheep inside, drawn after three failed sheep'})
CREATE (globe:Object:Artifact {name: 'The Glass Globe', description: 'Protects the rose from the cold'})
CREATE (screen:Object:Artifact {name: 'The Screen', description: 'Protects the rose from the wind'})
CREATE (lampPost:Object:Artifact {name: 'The Lamp Post', description: 'Lit and put out every 30 seconds'})
CREATE (airplane:Object:Artifact {name: 'The Airplane', description: 'The narrator\'s plane, repaired in the desert'})
CREATE (pill:Object:Artifact {name: 'The Thirst Pill', description: 'Removes the need to drink for a week', minutes_saved_per_week: 53})
CREATE (volcanoes:Object:NaturalFeature {name: 'The Three Volcanoes', count: 3, active: 2, description: 'Two active, one dormant; cleaned by the prince'})
CREATE (baobabs:Object:NaturalFeature {name: 'The Baobabs', description: 'Trees that would overrun the asteroid if not pulled out'})
CREATE (stars:Object:NaturalFeature {name: 'The Stars', description: 'Counted by the businessman; at the end they all seem to laugh'})

// ================= Real world: people, places, works, organizations =================
CREATE (author:RealPerson {name: 'Antoine de Saint-Exupery', occupation: 'writer and aviator', nationality: 'French'})
CREATE (consuelo:RealPerson {name: 'Consuelo de Saint-Exupery', nationality: 'Salvadoran'})
CREATE (silvia:RealPerson {name: 'Silvia Hamilton Reinhardt', description: 'Close friend of the author in New York'})
CREATE (werth:RealPerson {name: 'Leon Werth', occupation: 'writer and art critic', born: 1878, died: 1955})
CREATE (elizabeth:RealPerson {name: 'Elizabeth Reynal', description: 'Suggested that the author write a children\'s book'})
CREATE (eugene:RealPerson {name: 'Eugene Reynal', occupation: 'publisher'})
CREATE (thomas:RealPerson {name: 'Thomas De Koninck', description: 'Eight-year-old boy with blond curly hair met in Quebec in 1942'})
CREATE (charlesDK:RealPerson {name: 'Charles De Koninck', occupation: 'philosopher'})
CREATE (land:RealPerson {name: 'Land Morrow Lindbergh', description: 'Golden-haired son of Charles Lindbergh, met on Long Island in 1939'})
CREATE (lindbergh:RealPerson {name: 'Charles Lindbergh', occupation: 'aviator'})

CREATE (nyc:RealPlace {name: 'New York City'})
CREATE (asharoken:RealPlace {name: 'Asharoken', description: 'Long Island village of the Bevin House, where most of the book was written'})
CREATE (quebec:RealPlace {name: 'Quebec'})
CREATE (saintAmour:RealPlace {name: 'Saint-Amour', description: 'Village in the Jura where Werth spent the war'})

CREATE (book:Work {name: 'The Little Prince (book)', original_title: 'Le Petit Prince', year: 1943})
CREATE (hostage:Work {name: 'Letter to a Hostage', original_title: 'Lettre a un otage'})
CREATE (manuscript:Work {name: 'The Original Manuscript', pages: 140, description: 'The only known complete handwritten draft'})

CREATE (publisher:Organization {name: 'Reynal & Hitchcock', type: 'publisher'})
CREATE (morgan:Organization {name: 'The Morgan Library & Museum', type: 'library and museum'})

// ================= Story relationships =================
// where characters live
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
CREATE (desertFlower)-[:LIVES_ON]->(earth)
CREATE (switchman)-[:LIVES_ON]->(earth)
CREATE (merchant)-[:LIVES_ON]->(earth)
CREATE (gardenRoses)-[:GROWS_IN]->(roseGarden)

// the journey (the Sahara visit is NOT written here: rule R3 infers it from the well)
CREATE (prince)-[:VISITED {order: 1}]->(kingPlanet)
CREATE (prince)-[:VISITED {order: 2}]->(conceitedPlanet)
CREATE (prince)-[:VISITED {order: 3}]->(tipplerPlanet)
CREATE (prince)-[:VISITED {order: 4}]->(businessPlanet)
CREATE (prince)-[:VISITED {order: 5}]->(lampPlanet)
CREATE (prince)-[:VISITED {order: 6}]->(geoPlanet)
CREATE (prince)-[:VISITED {order: 7}]->(earth)
CREATE (prince)-[:VISITED]->(mountain)
CREATE (prince)-[:VISITED]->(roseGarden)
CREATE (prince)-[:VISITED]->(well)
CREATE (narrator)-[:VISITED]->(well)

// places inside places (rule R2 makes this transitive)
CREATE (sahara)-[:LOCATED_ON]->(earth)
CREATE (roseGarden)-[:LOCATED_ON]->(earth)
CREATE (mountain)-[:LOCATED_ON]->(earth)
CREATE (well)-[:LOCATED_ON]->(sahara)

// things on planets
CREATE (b612)-[:HAS]->(volcanoes)
CREATE (b612)-[:HAS]->(baobabs)
CREATE (lampPlanet)-[:HAS]->(lampPost)

// encounters written in the text
CREATE (prince)-[:MET]->(narrator)
CREATE (prince)-[:MET]->(snake)
CREATE (prince)-[:MET]->(desertFlower)
CREATE (prince)-[:MET]->(fox)
CREATE (prince)-[:MET]->(switchman)
CREATE (prince)-[:MET]->(merchant)

// feelings, bonds, lessons
CREATE (prince)-[:LOVES]->(rose)
CREATE (prince)-[:TAMED]->(rose)
CREATE (prince)-[:TAMED]->(fox)
CREATE (fox)-[:TAUGHT]->(prince)
CREATE (rose)-[:RESEMBLES]->(gardenRoses)

// care for the rose and the asteroid
CREATE (prince)-[:MADE]->(globe)
CREATE (prince)-[:MADE]->(screen)
CREATE (globe)-[:PROTECTS]->(rose)
CREATE (screen)-[:PROTECTS]->(rose)
CREATE (prince)-[:TENDS]->(volcanoes)
CREATE (prince)-[:TENDS]->(baobabs)

// drawings
CREATE (narrator)-[:DREW]->(drawing1)
CREATE (narrator)-[:DREW]->(drawing2)
CREATE (narrator)-[:DREW]->(crate)
CREATE (drawing1)-[:DEPICTS]->(boa)
CREATE (drawing1)-[:DEPICTS]->(elephant)
CREATE (drawing2)-[:DEPICTS]->(boa)
CREATE (crate)-[:DEPICTS]->(sheep)
CREATE (boa)-[:ATE]->(elephant)
CREATE (prince)-[:WANTS]->(sheep)
CREATE (sheep)-[:EATS]->(baobabs)

// other events
CREATE (astronomer)-[:DISCOVERED]->(b612)
CREATE (geographer)-[:RECOMMENDED]->(earth)
CREATE (lamplighter)-[:LIGHTS]->(lampPost)
CREATE (businessman)-[:COUNTS]->(stars)
CREATE (merchant)-[:SELLS]->(pill)
CREATE (narrator)-[:CRASHED_IN]->(sahara)
CREATE (narrator)-[:REPAIRED]->(airplane)
CREATE (narrator)-[:FOUND]->(well)
CREATE (snake)-[:BIT]->(prince)

// ================= Real-world relationships =================
CREATE (consuelo)-[:INSPIRED]->(rose)
CREATE (silvia)-[:INSPIRED]->(fox)
CREATE (author)-[:INSPIRED]->(narrator)
CREATE (thomas)-[:INSPIRED]->(prince)
CREATE (land)-[:INSPIRED]->(prince)
CREATE (author)-[:MARRIED_TO]->(consuelo)
CREATE (charlesDK)-[:PARENT_OF]->(thomas)
CREATE (lindbergh)-[:PARENT_OF]->(land)
CREATE (author)-[:FRIEND_OF]->(werth)
CREATE (author)-[:FRIEND_OF]->(silvia)
CREATE (elizabeth)-[:MARRIED_TO]->(eugene)
CREATE (elizabeth)-[:ENCOURAGED]->(author)

CREATE (author)-[:WROTE]->(book)
CREATE (author)-[:ILLUSTRATED]->(book)
CREATE (author)-[:WROTE]->(hostage)
CREATE (author)-[:WROTE]->(manuscript)
CREATE (manuscript)-[:DRAFT_OF]->(book)
CREATE (book)-[:DEDICATED_TO]->(werth)
CREATE (hostage)-[:DEDICATED_TO]->(werth)
CREATE (book)-[:WRITTEN_IN]->(asharoken)
CREATE (book)-[:WRITTEN_IN]->(nyc)
CREATE (publisher)-[:PUBLISHED]->(book)
CREATE (eugene)-[:WORKED_AT]->(publisher)
CREATE (silvia)-[:OWNED]->(manuscript)
CREATE (morgan)-[:ACQUIRED {year: 1968}]->(manuscript)

CREATE (author)-[:LIVED_IN]->(nyc)
CREATE (author)-[:LIVED_IN]->(asharoken)
CREATE (consuelo)-[:LIVED_IN]->(nyc)
CREATE (author)-[:STAYED_IN {year: 1942, weeks: 5}]->(quebec)
CREATE (charlesDK)-[:LIVED_IN]->(quebec)
CREATE (werth)-[:LIVED_IN]->(saintAmour)
CREATE (silvia)-[:LIVED_IN]->(nyc)
CREATE (morgan)-[:LOCATED_IN]->(nyc);
