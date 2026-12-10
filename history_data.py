# History section data: the largest earthquakes since 1900.
# Backbone (magnitude, date, time, coordinates, depth) from the USGS
# "20 Largest Earthquakes in the World Since 1900" list and the USGS
# earthquake catalog (ComCat). Impact figures (deaths, damage, tsunami)
# only from USGS, NOAA/NCEI, the US Coast Guard, or NASA, as noted in
# each entry's sources. Photographs are public-domain US government
# images (or Commons files tagged public domain), credited per photo.
# Entries are in hub-table order: USGS ranks 1-20, with the 2025
# Kamchatka M8.8 inserted after the other 8.8s, and San Francisco 1906
# last as a featured extra (it is not in the top 20 by magnitude).

QUAKES = [
    {
        "slug": "valdivia-chile-1960", "rank": 1, "mag": 9.5,
        "place_label": "Valdivia, Chile",
        "event_name": "Valdivia Earthquake",
        "aka": "The largest earthquake ever recorded",
        "date_iso": "1960-05-22", "date_label": "May 22, 1960",
        "lat": -38.14, "lon": -73.41, "depth_km": 25,
        "desc": "The magnitude 9.5 Valdivia, Chile earthquake of May 22, "
                "1960 — the largest ever recorded. USGS facts and "
                "public-domain NOAA photographs.",
        "facts": [
            ("Magnitude", "9.5 — the largest ever measured by instruments"),
            ("Date & time", "May 22, 1960 — 19:11 UTC (3:11 PM local)"),
            ("Location", "Off the coast of southern Chile, near Valdivia"),
            ("Deaths", "About 1,655 (USGS)"),
            ("Left homeless", "About 2 million people (USGS)"),
            ("Tsunami", "Waves up to 25 m (82 ft) on the Chilean coast; "
                         "reached Hawaii about 15 hours later"),
        ],
        "paras": [
            "On a Sunday afternoon in May 1960, the Nazca plate lurched "
            "beneath South America along the Peru–Chile Trench, off the "
            "coast of southern Chile. The resulting magnitude 9.5 "
            "megathrust earthquake is still the largest ever recorded — "
            "no instrument has measured a bigger one since.",
            "The quake set off a tsunami that battered the Chilean coast, "
            "then crossed the whole Pacific. At Isla Mocha, the runup "
            "reached 25 metres. About 15 hours later the waves reached "
            "Hilo, Hawaii — 10,000 km from the epicenter — where 61 "
            "people were killed, 537 buildings destroyed and damage "
            "totaled $23 million (NOAA).",
        ],
        "photos": [
            {"file": "valdivia-1.jpg",
             "alt": "Collapsed buildings in Valdivia, Chile, 1960",
             "caption": "Collapsed buildings in Valdivia after the "
                        "earthquake.",
             "credit": "Photo: NOAA / National Geophysical Data Center — "
                       "public domain."},
            {"file": "valdivia-2.jpg",
             "alt": "Ship wrecked by the tsunami on Isla Mocha, Chile, 1960",
             "caption": "A ship wrecked by the tsunami on Isla Mocha, "
                        "north of Valdivia. The tsunami runup here was "
                        "25 m (more than 82 ft).",
             "credit": "Photo: Pierre St. Amand, NOAA / NGDC — public "
                       "domain."},
        ],
        "sources": "USGS, “20 Largest Earthquakes in the World Since "
                   "1900” and “10 Largest Earthquakes Ever Recorded”; "
                   "NOAA National Centers for Environmental Information, "
                   "hazard image archive; NOAA Pacific Marine "
                   "Environmental Laboratory, Hilo tsunami report.",
        "featured": True,
        "feat_text": "The largest earthquake ever recorded. Its tsunami "
                     "crossed the entire Pacific and killed 61 people in "
                     "Hawaii, 10,000 km away.",
    },
    {
        "slug": "prince-william-sound-alaska-1964", "rank": 2, "mag": 9.2,
        "place_label": "Prince William Sound, Alaska",
        "event_name": "Great Alaska Earthquake",
        "aka": "The largest earthquake in US history",
        "date_iso": "1964-03-27", "date_label": "March 27, 1964",
        "lat": 60.91, "lon": -147.34, "depth_km": 25,
        "desc": "The magnitude 9.2 Prince William Sound, Alaska "
                "earthquake of March 27, 1964 — the largest in US "
                "history. USGS facts and public-domain photographs of "
                "Anchorage.",
        "facts": [
            ("Magnitude", "9.2 — the second largest ever recorded"),
            ("Date & time", "March 27, 1964 — 5:36 PM local "
                            "(March 28, 03:36 UTC), Good Friday"),
            ("Location", "Prince William Sound, southern Alaska"),
            ("Deaths", "131 (USGS) — 122 by the tsunami, 9 by the "
                       "shaking"),
            ("Damage", "$311 million in 1964 dollars — about $2.3 "
                       "billion in 2013 dollars (USGS)"),
            ("Ground movement", "Land near Montague Island rose as much "
                                "as 33 feet; other areas sank below sea "
                                "level"),
        ],
        "paras": [
            "Just after 5:30 PM on Good Friday 1964, the ground under "
            "south-central Alaska began to shake — and kept shaking for "
            "minutes. The M9.2 Prince William Sound earthquake remains "
            "the largest in US history and the second largest ever "
            "recorded anywhere.",
            "In Anchorage, the shaking triggered landslides that "
            "swallowed whole blocks. At Fourth Avenue, the ground "
            "dropped 11 feet. The Turnagain Heights bluff slid toward "
            "the sea, reducing many of the city's finer homes to "
            "rubble. Underwater landslides generated local tsunamis "
            "that wrecked the waterfronts of Seward, Valdez and "
            "Kodiak.",
        ],
        "photos": [
            {"file": "alaska-1.jpg",
             "alt": "Partly collapsed J.C. Penney building, Anchorage, 1964",
             "caption": "The five-story J.C. Penney building at 5th "
                        "Avenue and Downing Street, Anchorage, partly "
                        "collapsed by the earthquake. Note the undamaged "
                        "buildings nearby.",
             "credit": "Photo: US Geological Survey Library (DDS-21) — "
                       "public domain."},
            {"file": "alaska-2.jpg",
             "alt": "Collapse of Fourth Avenue, Anchorage, 1964",
             "caption": "Collapse of Fourth Avenue near C Street, "
                        "Anchorage, caused by a landslide. Before the "
                        "earthquake, the sidewalk at left was at street "
                        "level with the right; the sunken block (the "
                        "graben) dropped 11 feet.",
             "credit": "Photo: US Army, via Wikimedia Commons — public "
                       "domain."},
            {"file": "alaska-3.jpg",
             "alt": "Landslide damage in Turnagain Heights, Anchorage, 1964",
             "caption": "Landslide damage in the Turnagain Heights "
                        "neighborhood of Anchorage. The slide devastated "
                        "about 130 acres and destroyed about 75 houses "
                        "(USGS).",
             "credit": "Photo: US Geological Survey, via Wikimedia "
                       "Commons — public domain."},
        ],
        "sources": "USGS, “Largest Earthquake in Alaska” and “1964 "
                   "Alaska Earthquake Damage Photos” (Earth Science "
                   "Photographs, USGS Library, DDS-21, 1995); USGS, "
                   "“20 Largest Earthquakes in the World Since 1900.”",
        "featured": True,
        "feat_text": "The largest earthquake in US history. Anchorage "
                     "was torn by landslides; the coast rose as much as "
                     "33 feet in minutes.",
    },
    {
        "slug": "sumatra-andaman-2004", "rank": 3, "mag": 9.1,
        "place_label": "Northern Sumatra, Indonesia",
        "event_name": "Sumatra–Andaman Islands Earthquake",
        "aka": "The Boxing Day earthquake and tsunami",
        "date_iso": "2004-12-26", "date_label": "December 26, 2004",
        "lat": 3.30, "lon": 95.98, "depth_km": 30,
        "desc": "The magnitude 9.1 Sumatra–Andaman earthquake of "
                "December 26, 2004 and the Indian Ocean tsunami. USGS "
                "and NOAA facts.",
        "facts": [
            ("Magnitude", "9.1 — tied for third largest ever recorded"),
            ("Date & time", "December 26, 2004 — 00:58 UTC"),
            ("Location", "Off the west coast of northern Sumatra"),
            ("Depth", "30 km"),
            ("Deaths", "More than 283,100 killed and 1,126,900 "
                       "displaced across 10 countries (USGS); NOAA's "
                       "database lists 227,899 confirmed deaths — the "
                       "two official tallies differ"),
            ("Damage", "$10 billion (NOAA)"),
            ("Tsunami", "Runup of more than 36 m in northern Sumatra; "
                        "the deadliest tsunami in recorded history "
                        "(USGS)"),
        ],
        "paras": [
            "The M9.1 megathrust earthquake off northern Sumatra on "
            "December 26, 2004 generated the deadliest tsunami in "
            "recorded history, with runup exceeding 36 m near the "
            "source. Banda Aceh was struck 15–20 minutes after the "
            "quake (USGS).",
            "USGS puts the toll at more than 283,100 killed and over "
            "1.1 million displaced across 10 countries; NOAA's "
            "database lists 227,899 confirmed deaths and estimates "
            "$10 billion in damage. Both tallies are official; they "
            "were compiled differently and have never been fully "
            "reconciled.",
        ],
        "photos": [
            {"file": "sumatra-1.jpg",
             "alt": "Aerial view of the devastation around Banda Aceh, "
                    "2005",
             "caption": "Aerial view of the devastation surrounding "
                        "Banda Aceh, Sumatra, seen from a US Navy "
                        "helicopter on January 1, 2005 — six days after "
                        "the tsunami.",
             "credit": "US Navy photo by Photographer's Mate Airman "
                       "Patrick M. Bonafede — public domain."},
            {"file": "sumatra-2.jpg",
             "alt": "A Sumatran coastal village in ruins after the "
                    "2004 tsunami",
             "caption": "A village near the coast of Sumatra, "
                        "southwest of Banda Aceh, lies in ruins after "
                        "the tsunami (January 2, 2005).",
             "credit": "US Navy photo by Photographer's Mate 2nd "
                       "Class Philip A. McDaniel — public domain."},
        ],
        "sources": "USGS impact summary and Open-File Report "
                   "2010-1152; NOAA National Centers for "
                   "Environmental Information, Significant Earthquake "
                   "Database; USGS, “20 Largest Earthquakes in the "
                   "World Since 1900.”",
        "featured": True,
        "feat_text": "The deadliest tsunami in recorded history — "
                     "more than 283,100 people killed across 10 "
                     "countries (USGS).",
    },
    {
        "slug": "tohoku-japan-2011", "rank": 4, "mag": 9.1,
        "place_label": "Honshu, Japan",
        "event_name": "Tohoku Earthquake",
        "aka": "The Great East Japan earthquake and tsunami",
        "date_iso": "2011-03-11", "date_label": "March 11, 2011",
        "lat": 38.30, "lon": 142.37, "depth_km": 29,
        "desc": "The magnitude 9.1 Tohoku, Japan earthquake of March "
                "11, 2011 and its tsunami. USGS and NOAA facts.",
        "facts": [
            ("Magnitude", "9.1 — tied for third largest ever recorded"),
            ("Date & time", "March 11, 2011 — 05:46 UTC (2:46 PM "
                            "local)"),
            ("Location", "Near the east coast of Honshu, Japan"),
            ("Depth", "29 km"),
            ("Deaths", "At least 15,703 killed and 4,647 missing "
                       "(USGS)"),
            ("Damage", "Total economic loss estimated at $309 "
                       "billion (USGS)"),
            ("Tsunami", "Pacific-wide; maximum runup of 37.88 m at "
                        "Miyako (USGS)"),
        ],
        "paras": [
            "The M9.1 Tohoku earthquake of March 11, 2011 sent a "
            "Pacific-wide tsunami into Japan's northeast coast, "
            "reaching a maximum runup of 37.88 m at Miyako (USGS). "
            "USGS records at least 15,703 deaths, 4,647 missing, and "
            "332,395 buildings destroyed or damaged.",
            "USGS estimates the total economic loss at $309 billion, "
            "including severe damage to nuclear reactors near "
            "Okuma.",
        ],
        "photos": [
            {"file": "tohoku-1.jpg",
             "alt": "Aerial view of tsunami damage in Rikuzentakata, "
                    "Japan, 2011",
             "caption": "Aerial view of tsunami damage in "
                        "Rikuzentakata, Iwate Prefecture, on March "
                        "15, 2011.",
             "credit": "US Navy photo by Mass Communication "
                       "Specialist 3rd Class Alexander Tidd — public "
                       "domain."},
            {"file": "tohoku-2.jpg",
             "alt": "US Navy helicopter over the flooded port of "
                    "Sendai, 2011",
             "caption": "A US Navy helicopter flies over the flooded "
                        "port of Sendai during relief operations on "
                        "March 12, 2011 — the day after the tsunami.",
             "credit": "US Navy photo 110312-N-0000X-003 — public "
                       "domain."},
        ],
        "sources": "USGS event page impact summary (event "
                   "official20110311054624120_30); USGS, “20 Largest "
                   "Earthquakes in the World Since 1900.”",
        "featured": True,
        "feat_text": "A 37.9 m tsunami, more than 15,700 deaths, "
                     "and $309 billion in economic losses (USGS).",
    },
    {
        "slug": "kamchatka-russia-1952", "rank": 5, "mag": 9.0,
        "place_label": "Kamchatka, Russia",
        "event_name": "Kamchatka Earthquake",
        "aka": "The first magnitude 9 ever recorded",
        "date_iso": "1952-11-04", "date_label": "November 4, 1952",
        "lat": 52.62, "lon": 159.78, "depth_km": 21.6,
        "desc": "The magnitude 9.0 Kamchatka, Russia earthquake of "
                "November 4, 1952. USGS and NOAA facts.",
        "facts": [
            ("Magnitude", "9.0"),
            ("Date & time", "November 4, 1952 — 16:58 UTC"),
            ("Location", "Off the east coast of the Kamchatka "
                         "Peninsula, Russia"),
            ("Depth", "About 22 km"),
            ("Deaths", "No verified official total — the toll near "
                       "the source was suppressed in the Soviet era "
                       "(see below)"),
            ("Damage", "$800,000–$1,000,000 in Hawaii, in 1952 "
                       "dollars; no deaths in Hawaii (NGDC)"),
            ("Tsunami", "Run-ups as high as 12 m near Severo-Kurilsk; "
                        "6.1 m on the island of Hawaii (NOAA / "
                        "NGDC)"),
        ],
        "paras": [
            "The M9.0 Kamchatka earthquake of November 4, 1952 caused "
            "little damage from shaking — intensity was modest near "
            "the source — but generated a Pacific-wide tsunami with "
            "run-ups as high as 12 m along the Paramushir coast and "
            "significant damage to Severo-Kurilsk (NOAA). Waves "
            "averaged 6–7 m along some 700 km of the Kamchatka and "
            "Kuril coasts.",
            "The waves crossed the Pacific to Hawaii, where a 6.1 m "
            "wave destroyed the bridge to Coconut Island in Hilo Bay "
            "and property damage ran to about $1 million in 1952 "
            "dollars — but no one in Hawaii was killed (NGDC). The "
            "death toll near the source was suppressed in the Soviet "
            "era and has never been officially confirmed; published "
            "estimates vary widely, so this page does not print one "
            "as fact.",
        ],
        "photos": [],
        "sources": "NOAA National Weather Service, International "
                   "Tsunami Information Center; NOAA National "
                   "Geophysical Data Center historical account "
                   "(Lander & Lockridge); USGS, “20 Largest "
                   "Earthquakes in the World Since 1900.”",
    },
    {
        "slug": "maule-chile-2010", "rank": 6, "mag": 8.8,
        "place_label": "Bio-Bio, Chile",
        "event_name": "Maule Earthquake",
        "aka": "The 2010 Chile earthquake",
        "date_iso": "2010-02-27", "date_label": "February 27, 2010",
        "lat": -36.12, "lon": -72.90, "depth_km": 22.9,
        "desc": "The magnitude 8.8 Maule, Chile earthquake of February "
                "27, 2010. USGS and NOAA facts.",
        "facts": [
            ("Magnitude", "8.8"),
            ("Date & time", "February 27, 2010 — 06:34 UTC (3:34 AM "
                            "local)"),
            ("Location", "Offshore Bio-Bio, Chile"),
            ("Depth", "About 23 km"),
            ("Deaths", "At least 523, about 12,000 injured and some "
                       "800,000 displaced (USGS); 156 of the deaths "
                       "were caused by the tsunami (NOAA)"),
            ("Damage", "Total economic loss of $30 billion; 370,000 "
                       "houses damaged (USGS)"),
            ("Tsunami", "Wave heights up to 29 m on the Chilean "
                        "coast, highest at Constitución and Isla "
                        "Mocha (NOAA)"),
        ],
        "paras": [
            "The M8.8 Maule earthquake struck off central Chile on "
            "February 27, 2010, rupturing roughly 450 × 160 km of "
            "the plate boundary and killing at least 523 people "
            "(USGS). Some 800,000 people were displaced, and USGS "
            "counts 370,000 houses, 4,000 schools and 79 hospitals "
            "damaged, with total economic losses of $30 billion.",
            "Its tsunami reached 29 m on the Chilean coast (NOAA) "
            "and killed 156 people; it damaged buildings and roads "
            "at Concepción, Constitución, Dichato and Pichilemu, "
            "and damaged boats and a dock as far away as San Diego, "
            "California (USGS).",
        ],
        "photos": [],
        "sources": "USGS Earthquake Summary poster for the 2010 "
                   "Maule event; NOAA/UNESCO International Tsunami "
                   "Information Center event summary; USGS, “20 "
                   "Largest Earthquakes in the World Since 1900.”",
    },
    {
        "slug": "ecuador-colombia-1906", "rank": 7, "mag": 8.8,
        "place_label": "Ecuador–Colombia",
        "event_name": "Ecuador–Colombia Earthquake",
        "aka": "The 1906 Ecuador–Colombia earthquake",
        "date_iso": "1906-01-31", "date_label": "January 31, 1906",
        "lat": 0.96, "lon": -79.37, "depth_km": 20,
        "desc": "The magnitude 8.8 Ecuador–Colombia earthquake of "
                "January 31, 1906. USGS and NOAA facts.",
        "facts": [
            ("Magnitude", "8.8"),
            ("Date & time", "January 31, 1906 — 15:36 UTC"),
            ("Location", "Near the coast of Ecuador"),
            ("Depth", "20 km"),
            ("Deaths", "About 1,000, killed by the tsunami in "
                       "Colombia (NOAA); USGS gives a range of "
                       "500–1,500 between Río Verde, Ecuador and "
                       "Micay, Colombia"),
            ("Tsunami", "Maximum runup of 5 m at Tumaco, Colombia, "
                        "and 1.8 m at Hilo, Hawaii; observed along "
                        "the entire coast of Central America, in "
                        "Mexico, California and Japan (NOAA / NGDC)"),
        ],
        "paras": [
            "The M8.8 Ecuador–Colombia earthquake of January 31, "
            "1906 generated a tsunami that killed about 1,000 people "
            "in Colombia (NOAA); USGS gives a range of 500–1,500 "
            "deaths between Río Verde, Ecuador and Micay, Colombia. "
            "Runup reached 5 m at Tumaco, and the tsunami was "
            "observed along the entire Central American coast, in "
            "Mexico, California, Hawaii and Japan.",
        ],
        "photos": [],
        "sources": "NOAA National Centers for Environmental "
                   "Information, “Historical Tsunamis” and the "
                   "Significant Earthquake Database; USGS earthquake "
                   "catalog.",
    },
    {
        "slug": "kamchatka-russia-2025", "rank": None, "mag": 8.8,
        "place_label": "Kamchatka, Russia",
        "event_name": "Kamchatka Earthquake",
        "aka": "The strongest earthquake since 2011",
        "date_iso": "2025-07-29", "date_label": "July 29, 2025",
        "lat": 52.49, "lon": 160.24, "depth_km": 35,
        "desc": "The magnitude 8.8 Kamchatka, Russia earthquake of "
                "July 29, 2025 — the strongest in the world since 2011. "
                "USGS facts.",
        "facts": [
            ("Magnitude", "8.8 — tied for sixth largest ever recorded"),
            ("Date & time", "July 29, 2025 — 23:24 UTC"),
            ("Location", "Off the east coast of the Kamchatka "
                         "Peninsula, Russia"),
            ("Depth", "35 km"),
            ("Deaths", "None reported (USGS); 4 people injured in "
                       "Kamchatka Krai"),
            ("Damage", "At least 1,400 homes damaged near "
                       "Petropavlovsk-Kamchatsky and at least 106 "
                       "buildings damaged at Severo-Kurilsk (USGS)"),
            ("Tsunami", "Measured across the Pacific: maximum "
                        "run-up of 18 m at Vestnik Bay, Russia; 1.74 "
                        "m at Kahului, Hawaii and 1.13 m at Crescent "
                        "City, California (NOAA)"),
        ],
        "paras": [
            "The M8.8 earthquake off Kamchatka on July 29, 2025 was "
            "the largest earthquake worldwide since Tohoku in 2011 "
            "(USGS). It injured 4 people in Kamchatka Krai, with no "
            "deaths reported by USGS, and damaged at least 1,400 "
            "homes near Petropavlovsk-Kamchatsky and at least 106 "
            "buildings at Severo-Kurilsk.",
            "Its tsunami was measured across the Pacific — from an "
            "18 m run-up at Vestnik Bay in Russia to 1.74 m at "
            "Kahului, Hawaii and 1.13 m at Crescent City, California "
            "(NOAA). The largest deep-ocean (DART) amplitude, 0.9 m, "
            "was the second largest ever recorded (NOAA).",
        ],
        "photos": [],
        "sources": "USGS event page and impact summary (event "
                   "us6000qw60); NOAA National Weather Service, "
                   "International Tsunami Information Center event "
                   "page.",
    },
    {
        "slug": "rat-islands-alaska-1965", "rank": 8, "mag": 8.7,
        "place_label": "Rat Islands, Alaska",
        "event_name": "Rat Islands Earthquake",
        "aka": "A giant quake almost nobody felt",
        "date_iso": "1965-02-04", "date_label": "February 4, 1965",
        "lat": 51.25, "lon": 178.72, "depth_km": 30.3,
        "desc": "The magnitude 8.7 Rat Islands, Alaska earthquake of "
                "February 4, 1965 — a Pacific-wide tsunami, but no "
                "recorded deaths. USGS facts.",
        "facts": [
            ("Magnitude", "8.7"),
            ("Date & time", "February 4, 1965 — 05:01 UTC"),
            ("Location", "Rat Islands, Aleutian Islands, Alaska"),
            ("Depth", "About 30 km"),
            ("Deaths", "None recorded in USGS/NOAA records"),
            ("Damage", "About $10,000 — tsunami flooding on Amchitka "
                       "Island (USGS)"),
            ("Tsunami", "Waves of 30–35 ft on Shemya Island; recorded "
                        "across the Pacific (USGS)"),
        ],
        "paras": [
            "The M8.7 Rat Islands earthquake of February 4, 1965 is one "
            "of the largest earthquakes ever recorded in the United "
            "States (USGS). It generated a Pacific-wide tsunami that "
            "reached 30–35 ft on Shemya Island, yet caused only minor "
            "flooding damage at Amchitka and cracked runways on Shemya "
            "and Attu — and no recorded deaths — because the western "
            "Aleutians were so sparsely populated.",
        ],
        "photos": [],
        "sources": "USGS, “Today in Earthquake History” (February 4) "
                   "and the USGS earthquake catalog; NOAA National "
                   "Centers for Environmental Information, tsunami "
                   "database.",
    },
    {
        "slug": "assam-tibet-1950", "rank": 9, "mag": 8.6,
        "place_label": "Assam–Tibet",
        "event_name": "Assam–Tibet Earthquake",
        "aka": "One of the largest earthquakes ever recorded on land",
        "date_iso": "1950-08-15", "date_label": "August 15, 1950",
        "lat": 28.36, "lon": 96.45, "depth_km": 15,
        "desc": "The magnitude 8.6 Assam–Tibet earthquake of August 15, "
                "1950. USGS counts 1,526 deaths. USGS facts.",
        "facts": [
            ("Magnitude", "8.6"),
            ("Date & time", "August 15, 1950 — 14:09 UTC"),
            ("Location", "Eastern Xizang–India border region (Assam–"
                         "Tibet)"),
            ("Depth", "15 km"),
            ("Deaths", "1,526 (USGS) — at least 780 of them in eastern "
                       "Tibet"),
            ("Tsunami", "None — an inland earthquake"),
        ],
        "paras": [
            "The M8.6 Assam–Tibet earthquake of August 15, 1950 is one "
            "of the largest earthquakes in the world and among the "
            "largest ever recorded on land (USGS). USGS counts 1,526 "
            "deaths, with at least 780 killed in eastern Tibet, where "
            "many buildings collapsed amid sandblows, ground cracks "
            "and large landslides. In the Medog area, the village of "
            "Yedong slid into the Yarlung Zangbo (Brahmaputra) River "
            "and was washed away.",
        ],
        "photos": [],
        "sources": "USGS, “Today in Earthquake History” (August 15) "
                   "and the USGS earthquake catalog.",
    },
    {
        "slug": "sumatra-2012", "rank": 10, "mag": 8.6,
        "place_label": "Offshore Northern Sumatra",
        "event_name": "Wharton Basin Earthquake",
        "aka": "The largest strike-slip earthquake ever recorded",
        "date_iso": "2012-04-11", "date_label": "April 11, 2012",
        "lat": 2.33, "lon": 93.06, "depth_km": 20,
        "desc": "The magnitude 8.6 Wharton Basin earthquake off "
                "Sumatra, April 11, 2012. USGS facts.",
        "facts": [
            ("Magnitude", "8.6"),
            ("Date & time", "April 11, 2012 — 08:38 UTC"),
            ("Location", "Off the west coast of northern Sumatra, in "
                         "the Wharton Basin"),
            ("Depth", "20 km"),
            ("Deaths", "10 (USGS) — 2 killed by the earthquake and 8 "
                       "who died of heart attacks in Aceh; 12 injured"),
            ("Tsunami", "31 cm at Meulaboh, Indonesia — small, because "
                        "the fault moved sideways rather than up and "
                        "down (USGS)"),
        ],
        "paras": [
            "The April 11, 2012 M8.6 earthquake off the west coast of "
            "northern Sumatra occurred as strike-slip faulting within "
            "the oceanic lithosphere of the Indo-Australia plate, and "
            "was followed two hours later by an M8.2 event (USGS). "
            "Despite its size, its horizontal fault motion displaced "
            "little water, so the tsunami was only 31 cm at Meulaboh. "
            "USGS reports at least 2 people killed and 8 more dead of "
            "heart attacks in Aceh, with 12 injured.",
        ],
        "photos": [],
        "sources": "USGS, “Today in Earthquake History” (April 11) and "
                   "the USGS earthquake catalog.",
    },
    {
        "slug": "nias-sumatra-2005", "rank": 11, "mag": 8.6,
        "place_label": "Nias, Northern Sumatra",
        "event_name": "Nias–Simeulue Earthquake",
        "aka": "Three months after the 2004 disaster",
        "date_iso": "2005-03-28", "date_label": "March 28, 2005",
        "lat": 2.09, "lon": 97.11, "depth_km": 30,
        "desc": "The magnitude 8.6 Nias–Simeulue earthquake off "
                "Sumatra, March 28, 2005. USGS reports at least 1,303 "
                "deaths.",
        "facts": [
            ("Magnitude", "8.6"),
            ("Date & time", "March 28, 2005 — 16:09 UTC"),
            ("Location", "Northern Sumatra, Indonesia, beneath the "
                         "islands of Nias and Simeulue"),
            ("Depth", "30 km"),
            ("Deaths", "At least 1,303 (USGS) — at least 1,000 on "
                       "Nias, 100 on Simeulue, 200 in the Banyak "
                       "Islands and 3 near Meulaboh"),
            ("Tsunami", "About 3 m on Simeulue, damaging the port and "
                        "airport (USGS)"),
        ],
        "paras": [
            "Three months after the December 2004 disaster, an M8.6 "
            "earthquake struck off northern Sumatra on March 28, 2005, "
            "beneath the islands of Nias and Simeulue (USGS). Shaking "
            "did most of the killing: USGS reports at least 1,000 dead "
            "on Nias, 100 on Simeulue, 200 in the Banyak Islands and 3 "
            "near Meulaboh. Its tsunami was far smaller than 2004's, "
            "reaching about 3 m on Simeulue, where it damaged the port "
            "and airport.",
        ],
        "photos": [
            {"file": "nias-1.jpg",
             "alt": "Men standing in the rubble of a home on Nias, 2005",
             "caption": "Indonesian men stand among the rubble of a "
                        "home on Nias destroyed by the March 28, 2005 "
                        "earthquake (photographed April 4, 2005, during "
                        "the USNS Mercy relief deployment).",
             "credit": "US Navy photo by Photographer's Mate 2nd Class "
                       "Jeffrey Russell — public domain."},
        ],
        "sources": "USGS earthquake impact summary and the USGS "
                   "earthquake catalog.",
    },
    {
        "slug": "andreanof-islands-alaska-1957", "rank": 12, "mag": 8.6,
        "place_label": "Andreanof Islands, Alaska",
        "event_name": "Andreanof Islands Earthquake",
        "aka": "The longest Aleutian rupture on record",
        "date_iso": "1957-03-09", "date_label": "March 9, 1957",
        "lat": 51.50, "lon": -175.63, "depth_km": 25,
        "desc": "The magnitude 8.6 Andreanof Islands, Alaska "
                "earthquake of March 9, 1957 and its Pacific-wide "
                "tsunami. USGS facts.",
        "facts": [
            ("Magnitude", "8.6"),
            ("Date & time", "March 9, 1957 — 14:22 UTC"),
            ("Location", "Andreanof Islands, Aleutian Islands, "
                         "Alaska"),
            ("Depth", "25 km"),
            ("Deaths", "None recorded from the shaking in the "
                       "USGS/NOAA catalog"),
            ("Damage", "About $5 million in Hawaii from the tsunami "
                       "(USGS)"),
            ("Tsunami", "15 m at Scotch Cap, Unimak Island; 8 m at "
                        "Sand Bay (USGS)"),
        ],
        "paras": [
            "The M8.6 Andreanof Islands earthquake of March 9, 1957 "
            "ruptured the central Aleutian arc; USGS notes its roughly "
            "1,200 km rupture was the longest aftershock zone of any "
            "historic Aleutian event. It destroyed two bridges on "
            "Adak, damaged houses and a dock on Umnak, and was "
            "followed by the eruption of Mount Vsevidof, dormant for "
            "200 years (USGS). Its tsunami reached 15 m at Scotch Cap "
            "and caused about $5 million of damage in Hawaii, yet the "
            "official catalog records no direct deaths.",
        ],
        "photos": [],
        "sources": "USGS, Earthquake History of the United States "
                   "(Coffman & von Hake), via the NOAA/NCEI catalog; "
                   "USGS earthquake catalog.",
    },
    {
        "slug": "unimak-island-alaska-1946", "rank": 13, "mag": 8.6,
        "place_label": "Unimak Island, Alaska",
        "event_name": "Unimak Island Earthquake",
        "aka": "The April Fools' Day tsunami",
        "date_iso": "1946-04-01", "date_label": "April 1, 1946",
        "lat": 53.49, "lon": -162.83, "depth_km": 15,
        "desc": "The magnitude 8.6 Unimak Island, Alaska earthquake "
                "of April 1, 1946. Its tsunami destroyed Scotch Cap "
                "Lighthouse and killed 159 people in Hawaii. NOAA "
                "facts and a public-domain photograph from Hilo.",
        "facts": [
            ("Magnitude", "8.6"),
            ("Date & time", "April 1, 1946 — 12:29 UTC"),
            ("Location", "South of Unimak Island, Aleutian Islands, "
                         "Alaska"),
            ("Depth", "15 km"),
            ("Deaths", "159 in Hawaii, plus the 5 keepers of Scotch "
                       "Cap Lighthouse (NOAA / US Coast Guard)"),
            ("Damage", "$26 million in Hawaii, in 1946 dollars "
                       "(NOAA)"),
            ("Tsunami", "Waves over 100 ft destroyed Scotch Cap "
                        "Lighthouse within minutes; the tsunami reached "
                        "Hilo, Hawaii in under 5 hours (NOAA)"),
        ],
        "paras": [
            "On April 1, 1946, an M8.6 earthquake south of Unimak "
            "Island in the Aleutians generated one of the most "
            "destructive Pacific-wide tsunamis on record (NOAA). "
            "Within minutes, waves over 100 feet high destroyed the "
            "Scotch Cap Lighthouse — a reinforced-concrete station "
            "whose base stood about 90 feet above sea level — and "
            "killed its five-man Coast Guard crew.",
            "Less than five hours later the tsunami struck Hawaii, "
            "killing 159 people — 96 of them in Hilo — and causing "
            "$26 million in damage (NOAA). NOAA calls it the worst "
            "natural disaster in Hawaiian history to that date.",
        ],
        "photos": [
            {"file": "unimak-1.jpg",
             "alt": "People running from the 1946 tsunami in Hilo, Hawaii",
             "caption": "People run from the approaching tsunami in "
                        "Hilo, Hawaii, on April 1, 1946; the wave is "
                        "visible just left of the man's head at right "
                        "of center.",
             "credit": "Photo courtesy of the Pacific Tsunami Museum, "
                       "Hilo; via USGS / Wikimedia Commons — public "
                       "domain."},
        ],
        "sources": "NOAA, “Tsunami! The Great Waves” (NOAA Library); "
                   "International Tsunami Information Center (NOAA); "
                   "US Coast Guard Historian, Scotch Cap Light; USGS "
                   "earthquake catalog.",
        "featured": True,
        "feat_text": "Its tsunami smashed a lighthouse 100 feet above "
                     "the sea, then crossed the Pacific and killed 159 "
                     "people in Hawaii.",
    },
]

QUAKES += [
    {
        "slug": "banda-sea-1938", "rank": 14, "mag": 8.5,
        "place_label": "Banda Sea, Indonesia",
        "event_name": "Banda Sea Earthquake",
        "aka": "A giant quake with a surprisingly small tsunami",
        "date_iso": "1938-02-01", "date_label": "February 1, 1938",
        "lat": -5.05, "lon": 131.61, "depth_km": 25,
        "desc": "The magnitude 8.5 Banda Sea earthquake of February "
                "1, 1938 — no recorded deaths. NOAA facts.",
        "facts": [
            ("Magnitude", "8.5"),
            ("Date & time", "February 1, 1938 — 19:04 UTC"),
            ("Location", "Banda Sea, Indonesia"),
            ("Depth", "25 km"),
            ("Deaths", "None recorded (NOAA)"),
            ("Damage", "24 houses destroyed; NOAA classifies the "
                       "tsunami damage as moderate"),
            ("Tsunami", "Maximum water height 1.0 m, at Banda Elat "
                        "and Tual in the Kai Islands (NOAA)"),
        ],
        "paras": [
            "One of the largest earthquakes ever recorded, the M8.5 "
            "Banda Sea earthquake of February 1, 1938 was felt as far "
            "away as Darwin, Australia, yet caused no recorded deaths. "
            "Despite its size, the tsunami it generated was small — "
            "NOAA's database documents a maximum water height of only "
            "1.0 m in the Kai Islands — though it still destroyed 24 "
            "houses.",
        ],
        "photos": [],
        "sources": "NOAA National Centers for Environmental "
                   "Information, Global Historical Tsunami Database "
                   "and Global Significant Earthquake Database; USGS "
                   "earthquake catalog.",
    },
    {
        "slug": "atacama-chile-1922", "rank": 15, "mag": 8.5,
        "place_label": "Atacama, Chile",
        "event_name": "Atacama (Vallenar) Earthquake",
        "aka": "The 1922 Vallenar earthquake",
        "date_iso": "1922-11-11", "date_label": "November 11, 1922",
        "lat": -28.29, "lon": -69.85, "depth_km": 70,
        "desc": "The magnitude 8.5 Atacama, Chile earthquake of "
                "November 11, 1922. NOAA records 700 deaths. NOAA "
                "facts and a public-domain photograph of Vallenar.",
        "facts": [
            ("Magnitude", "8.5"),
            ("Date & time", "November 11, 1922 — 04:32 UTC "
                            "(November 10 local)"),
            ("Location", "Atacama, Chile, near Vallenar"),
            ("Depth", "70 km"),
            ("Deaths", "700 (NOAA) — about 200 of them from the "
                       "tsunami"),
            ("Damage", "Severe — NOAA estimates $5–24 million in "
                       "1922 dollars"),
            ("Tsunami", "Maximum water height 5.5 m; devastated the "
                        "ports of Chañaral, Caldera and Coquimbo, and "
                        "was observed across the Pacific (NOAA)"),
        ],
        "paras": [
            "A great megathrust earthquake (USGS: M8.5, 94 km ENE of "
            "Vallenar) devastated Chile's Atacama Region from Copiapó "
            "to Coquimbo, with maximum intensity XI. NOAA records 700 "
            "deaths and severe damage of $5–24 million. Its tsunami — "
            "possibly amplified by a submarine landslide, since the "
            "epicenter was inland — struck the Chilean coast hard, "
            "killed about 200 people, and crossed the Pacific.",
        ],
        "photos": [
            {"file": "atacama-1.jpg",
             "alt": "Collapsed houses in Vallenar, Chile, 1922",
             "caption": "Collapsed houses at Calle Prat con Brasil, "
                        "in the centre of Vallenar, destroyed by the "
                        "1922 earthquake.",
             "credit": "Photo: Gustavo Bruzzone Rocco, via Wikimedia "
                       "Commons — public domain."},
        ],
        "sources": "NOAA National Centers for Environmental "
                   "Information, Global Significant Earthquake Database "
                   "and Global Historical Tsunami Database; USGS "
                   "earthquake catalog.",
    },
    {
        "slug": "kuril-islands-1963", "rank": 16, "mag": 8.5,
        "place_label": "Kuril Islands, Russia",
        "event_name": "Kuril Islands Earthquake",
        "aka": "A Pacific-wide tsunami from an empty coast",
        "date_iso": "1963-10-13", "date_label": "October 13, 1963",
        "lat": 44.87, "lon": 149.48, "depth_km": 35,
        "desc": "The magnitude 8.5 Kuril Islands earthquake of "
                "October 13, 1963 — no recorded deaths or damage. "
                "USGS and NOAA facts.",
        "facts": [
            ("Magnitude", "8.5"),
            ("Date & time", "October 13, 1963 — 05:17 UTC"),
            ("Location", "Kuril Islands, off Etorofu (Iturup) "
                         "Island"),
            ("Depth", "35 km"),
            ("Deaths", "None recorded (USGS)"),
            ("Damage", "None recorded (USGS)"),
            ("Tsunami", "Maximum water height 4.5 m; observed in "
                        "Japan, Hawaii, Alaska, Canada and the US West "
                        "Coast (NOAA)"),
        ],
        "paras": [
            "This M8.5 megathrust earthquake ruptured a section of "
            "the Kuril–Kamchatka Trench off Etorofu (Iturup) Island "
            "in the remote Kuril chain. Because the area was so "
            "sparsely populated, USGS records no deaths, injuries, "
            "or damage. It generated a Pacific-wide tsunami that "
            "reached 4.5 m locally and was observed in Japan, "
            "Hawaii, Alaska, Canada, and the US West Coast.",
        ],
        "photos": [],
        "sources": "USGS earthquake catalog; NOAA National Centers "
                   "for Environmental Information, Global Historical "
                   "Tsunami Database.",
    },
    {
        "slug": "kamchatka-russia-1923", "rank": 17, "mag": 8.4,
        "place_label": "Kamchatka, Russia",
        "event_name": "Kamchatka Earthquake",
        "aka": "The 1923 Kamchatka earthquake and tsunami",
        "date_iso": "1923-02-03", "date_label": "February 3, 1923",
        "lat": 54.49, "lon": 160.47, "depth_km": 15,
        "desc": "The magnitude 8.4 Kamchatka, Russia earthquake of "
                "February 3, 1923. Its tsunami reached Hawaii. NOAA "
                "facts.",
        "facts": [
            ("Magnitude", "8.4"),
            ("Date & time", "February 3, 1923 — 16:01 UTC"),
            ("Location", "Near the east coast of the Kamchatka "
                         "Peninsula, Russia"),
            ("Depth", "15 km"),
            ("Deaths", "3 — all from the tsunami: 2 in Kamchatka and "
                       "1 in Hawaii (NOAA)"),
            ("Damage", "$1.5 million (NOAA)"),
            ("Tsunami", "Maximum water height 8.0 m at Kolygir Bay, "
                        "Kamchatka; still 6.1 m at Hilo, Hawaii "
                        "(NOAA)"),
        ],
        "paras": [
            "A shallow M8.4 earthquake off Kamchatka's east coast "
            "struck the sparsely populated Russian Far East near the "
            "Kuril–Kamchatka Trench. Shaking damage was limited, but "
            "the tsunami it sent across the Pacific reached 8 m in "
            "Kamchatka and 6.1 m in Hawaii, where it killed a "
            "fisherman at Hilo. NOAA records just 3 deaths and $1.5 "
            "million in damage.",
        ],
        "photos": [],
        "sources": "NOAA National Centers for Environmental "
                   "Information, Global Significant Earthquake Database "
                   "and Global Historical Tsunami Database; USGS "
                   "earthquake catalog.",
    },
    {
        "slug": "southern-sumatra-2007", "rank": 18, "mag": 8.4,
        "place_label": "Southern Sumatra, Indonesia",
        "event_name": "Bengkulu Earthquake",
        "aka": "The 2007 Bengkulu earthquake",
        "date_iso": "2007-09-12", "date_label": "September 12, 2007",
        "lat": -4.44, "lon": 101.37, "depth_km": 34,
        "desc": "The magnitude 8.4 southern Sumatra (Bengkulu) "
                "earthquake of September 12, 2007. USGS reports 25 "
                "deaths and over 56,000 buildings damaged.",
        "facts": [
            ("Magnitude", "8.4"),
            ("Date & time", "September 12, 2007 — 11:10 UTC"),
            ("Location", "Southern Sumatra, Indonesia, 122 km "
                         "southwest of Bengkulu"),
            ("Depth", "34 km"),
            ("Deaths", "25 killed and at least 161 injured; 56,425 "
                       "buildings damaged or destroyed (USGS)"),
            ("Tsunami", "Maximum wave 5 m at Serangai, north of "
                        "Bengkulu; observed at 56 points in 11 "
                        "countries (NOAA)"),
        ],
        "paras": [
            "This thrust-faulting earthquake on the Australian–Sunda "
            "plate boundary, 122 km southwest of Bengkulu (USGS), "
            "was the fourth earthquake above magnitude 7.8 on or near "
            "the plate boundaries offshore western Sumatra within a "
            "decade. USGS reports 25 deaths, at least 161 injuries, "
            "and over 56,000 buildings damaged or destroyed. Its "
            "tsunami was modest for its size, peaking at 5 m near "
            "Serangai.",
        ],
        "photos": [],
        "sources": "USGS event summary and earthquake catalog; NOAA "
                   "National Centers for Environmental Information, "
                   "Global Historical Tsunami Database.",
    },
    {
        "slug": "arequipa-peru-2001", "rank": 19, "mag": 8.4,
        "place_label": "Southern Peru",
        "event_name": "Arequipa Earthquake",
        "aka": "The 2001 southern Peru earthquake",
        "date_iso": "2001-06-23", "date_label": "June 23, 2001",
        "lat": -16.27, "lon": -73.64, "depth_km": 33,
        "desc": "The magnitude 8.4 Arequipa, Peru earthquake of June "
                "23, 2001 and its tsunami at Camaná. USGS facts.",
        "facts": [
            ("Magnitude", "8.4"),
            ("Date & time", "June 23, 2001 — 20:33 UTC"),
            ("Location", "Near the coast of southern Peru"),
            ("Depth", "33 km"),
            ("Deaths", "At least 75, including 26 killed by the "
                       "tsunami; 2,687 injured and 64 more missing in "
                       "the Camaná–Chala area (USGS)"),
            ("Damage", "17,510 homes destroyed and 35,549 damaged "
                       "(USGS)"),
            ("Tsunami", "Runup of about 7 m near Camaná, surging "
                        "more than 1 km inland (USGS)"),
        ],
        "paras": [
            "A M8.4 thrust earthquake on the Nazca–South American "
            "plate boundary off southern Peru strongly shook the "
            "Arequipa–Camaná–Tacna area, damaging many historic "
            "buildings in Arequipa and triggering landslides that "
            "blocked highways. USGS records at least 75 deaths and "
            "over 53,000 homes destroyed or damaged. Its local "
            "tsunami devastated the Camaná–Chala coast, killing 26 "
            "people, leaving 64 missing, and surging more than a "
            "kilometre inland.",
        ],
        "photos": [],
        "sources": "USGS, “Today in Earthquake History” (June 23) "
                   "and the USGS event summary; NASA Earth from Space "
                   "(ISS004-E-6128 description).",
    },
    {
        "slug": "sanriku-japan-1933", "rank": 20, "mag": 8.4,
        "place_label": "Sanriku, Japan",
        "event_name": "Sanriku Earthquake",
        "aka": "A moderate shaking, a monstrous tsunami",
        "date_iso": "1933-03-02", "date_label": "March 2, 1933",
        "lat": 39.21, "lon": 144.59, "depth_km": 15,
        "desc": "The magnitude 8.4 Sanriku, Japan earthquake of "
                "March 2, 1933. Its tsunami reached 29 m; NOAA "
                "records 3,022 deaths.",
        "facts": [
            ("Magnitude", "8.4"),
            ("Date & time", "March 2, 1933 — 17:31 UTC (March 3 "
                            "local)"),
            ("Location", "Off the east coast of Honshu, Japan, about "
                         "290 km east of Kamaishi"),
            ("Depth", "15 km"),
            ("Deaths", "3,022 — almost all from the tsunami "
                       "(NOAA)"),
            ("Damage", "More than 7,000 homes destroyed by the "
                       "tsunami (USGS)"),
            ("Tsunami", "Maximum water height 29 m — one of the "
                        "largest in Japanese records; 28.7 m at "
                        "Ōfunato (NOAA / USGS)"),
        ],
        "paras": [
            "An unusual outer-rise, normal-faulting earthquake "
            "within the Pacific Plate, about 290 km east of Kamaishi "
            "(USGS), this M8.4 event produced only moderate shaking "
            "on land — but generated one of the largest tsunamis in "
            "Japanese records. Waves approaching 29 m struck the "
            "Sanriku coast, destroying more than 7,000 homes. "
            "NOAA's database records 3,022 deaths, almost all from "
            "the tsunami rather than the shaking.",
        ],
        "photos": [
            {"file": "sanriku-1.jpg",
             "alt": "Ōfunato Bay, Japan, after the 1933 tsunami",
             "caption": "Massakichō Town, Ōfunato Bay, Iwate, Japan, "
                        "after the 1933 Sanriku earthquake and "
                        "tsunami.",
             "credit": "Source: Iwate Prefectural Government, via "
                       "Wikimedia Commons — public domain."},
        ],
        "sources": "NOAA National Centers for Environmental "
                   "Information, Global Historical Tsunami Database; "
                   "USGS historical earthquake summary and earthquake "
                   "catalog.",
    },
    {
        "slug": "san-francisco-1906", "rank": None, "mag": 7.9,
        "place_label": "San Francisco, California",
        "event_name": "San Francisco Earthquake",
        "aka": "The quake that started earthquake science",
        "date_iso": "1906-04-18", "date_label": "April 18, 1906",
        "lat": 37.75, "lon": -122.55, "depth_km": None,
        "desc": "The magnitude 7.9 San Francisco earthquake of April "
                "18, 1906 — the quake that started earthquake science. "
                "USGS facts and George Lawrence's famous kite "
                "photograph of the ruins.",
        "facts": [
            ("Magnitude", "7.9"),
            ("Date & time", "April 18, 1906 — 5:12 AM local"),
            ("Fault", "San Andreas Fault — a rupture nearly 300 "
                      "miles long"),
            ("Felt", "From southern Oregon to Los Angeles"),
            ("Aftermath", "Fires burned for days and destroyed much "
                          "of the city"),
        ],
        "paras": [
            "At 5:12 on a spring morning in 1906, the San Andreas "
            "Fault ruptured along nearly 300 miles of California. "
            "The shaking lasted less than a minute, but the fires "
            "that followed burned for days. It was the first "
            "earthquake in the United States to be scientifically "
            "studied — and the first natural disaster to be "
            "thoroughly documented in photographs.",
        ],
        "photos": [
            {"file": "sf-1.jpg",
             "alt": "San Francisco in ruins, kite photograph by "
                    "George R. Lawrence, 1906",
             "caption": "“San Francisco in Ruins” — the city on May "
                        "28, 1906, about six weeks after the "
                        "earthquake and fire, photographed by George "
                        "R. Lawrence from a camera lifted some 1,000 "
                        "feet above the bay by a train of kites. "
                        "Market Street runs from the Ferry Building, "
                        "center foreground, toward Twin Peaks.",
             "credit": "Photo: George R. Lawrence, Library of "
                       "Congress (LC-DIG-ppmsca-07823) — public "
                       "domain."},
            {"file": "sf-2.jpg",
             "alt": "Ruins near Post and Grant Avenue, San "
                    "Francisco, 1906",
             "caption": "Ruins in the vicinity of Post and Grant "
                        "Avenue. Much of the city's destruction came "
                        "from the fires, which burned out of control "
                        "after water mains broke in the shaking.",
             "credit": "Photograph from 1906, via Wikimedia Commons "
                       "— public domain."},
        ],
        "sources": "USGS, “M 7.9 April 18, 1906 San Francisco "
                   "Earthquake” and “Facing the Great Disaster” (USGS "
                   "GIP-31); Library of Congress, Prints and "
                   "Photographs Division.",
        "featured": True,
        "feat_text": "Not the biggest — the most famous. The quake "
                     "that started earthquake science, and the first "
                     "disaster documented in photographs.",
    },
]
