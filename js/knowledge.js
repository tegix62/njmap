// Hand-curated knowledge layered on top of the map. Everything here is a
// starting draft: edit, delete, or add your own (in-app notes are stored
// separately and never overwrite this file).

/**
 * Road notes keyed by the short label the app shows (see roadlabel.js):
 * "I-80", "Route 46", "Route 23", "Turnpike", "Parkway", … or by a road's name.
 */
export const ROAD_NOTES = {
  'I-80':
    'East–west across North Jersey: from I-95 in Teaneck (toward the George Washington Bridge) west through Paterson, Wayne, Parsippany and Rockaway to the Delaware Water Gap.',
  'I-287':
    'Arcs around the metro area: from the Turnpike in Edison north through Piscataway, Bridgewater, Morristown and Parsippany, then up through Oakland to Mahwah and the NY Thruway.',
  'I-78': 'East–west from the Holland Tunnel through Newark and Union County, past Bridgewater and Clinton, to the Delaware River at Phillipsburg.',
  'I-280': 'Links I-80 in Parsippany with Newark, running east through Livingston, West Orange and the Oranges.',
  'I-195': 'Central Jersey east–west: from the Trenton area (Hamilton) toward the Shore, ending in Wall Township.',
  'I-295': 'Runs up the Delaware River side of South Jersey, from the Delaware Memorial Bridge to the Trenton area.',
  Turnpike:
    'The NJ Turnpike: toll road along the eastern corridor from the Delaware Memorial Bridge to the George Washington Bridge. Its exit numbers run in sequence (1–18), so they don’t tell you mileage.',
  Parkway:
    'The Garden State Parkway: from Cape May up the Shore and through Union, Essex, Passaic and Bergen to the NY line at Montvale. Exit numbers are mileposts from Cape May, so Exit 105 is about 105 miles up.',
  'AC Expressway': 'Toll road from the Philadelphia suburbs (Turnersville) to Atlantic City.',
  'Palisades Pkwy': 'Palisades Interstate Parkway: from the George Washington Bridge north along the Hudson cliffs into New York.',
  'Route 46': 'Older east–west highway that shadows I-80 through Morris, Passaic and Bergen, with traffic lights and businesses. Useful for short hops between towns along 80.',
  'Route 1': 'The old main road: Trenton past Princeton to New Brunswick, Edison and Woodbridge, then Elizabeth and Newark. Runs parallel to the Turnpike.',
  'Pulaski Skyway': 'Pulaski Skyway (Route 1&9): a free elevated route between Newark and Jersey City, next to the Turnpike extension.',
  'Route 9': 'North–south through Middlesex, Monmouth and Ocean (Old Bridge, Freehold, Howell, Lakewood), roughly parallel to the Parkway.',
  'Route 22': 'East–west through Hillside, Union, Springfield, Mountainside and on to Bridgewater, alongside I-78. Stores line it and the median.',
  'Route 202':
    'Morristown south to Bernardsville and Somerville; north from Morristown through Parsippany, Montville (Towaco), Lincoln Park and Wayne toward Oakland and Mahwah.',
  'Route 3': 'Short, busy link from Clifton through Rutherford and Secaucus (the Meadowlands) toward the Lincoln Tunnel.',
  'Route 4': 'East–west from the George Washington Bridge through Fort Lee, Englewood, Teaneck and Hackensack to Paramus.',
  'Route 10': 'East–west across Morris County from Livingston through Hanover (Whippany) and Parsippany to Roxbury.',
  'Route 17': 'North–south through Bergen County: from the Meadowlands up through Hasbrouck Heights, Paramus and Ramsey to Mahwah and the NY line.',
  'Route 18': 'From New Brunswick southeast through East Brunswick and Marlboro toward the Shore.',
  'Route 21': 'McCarter Highway: follows the Passaic River from Newark north to Clifton. A way north out of Newark that isn’t the Parkway.',
  'Route 23': 'The main road from Wayne northwest through Pequannock, Butler and Kinnelon into Sussex County (Franklin, Sussex, High Point).',
  'Route 24': 'Short freeway from I-78 at Springfield to I-287 at Morristown, past Millburn, Summit, Chatham and Madison.',
  'Route 208': 'Diagonal from Route 4 in Fair Lawn northwest to I-287 in Oakland.',
  'Route 495': 'The approach to the Lincoln Tunnel: from the Turnpike and Route 3 through Union City down the helix in Weehawken.',
};
ROAD_NOTES['I-95'] = ROAD_NOTES.Turnpike;

/**
 * Landmarks: things you see, drive to, or give directions by.
 * `town` is "<municipality full name>|<county>" and is checked against the
 * boundary data by the test script, so a landmark can't silently sit in the
 * wrong town.
 */
export const LANDMARKS = [
  { name: 'MetLife Stadium', kind: 'Stadium', pt: [-74.0745, 40.8135], town: 'East Rutherford Borough|Bergen' },
  { name: 'American Dream', kind: 'Mall', pt: [-74.069, 40.809], town: 'East Rutherford Borough|Bergen' },
  { name: 'Newark Airport', kind: 'Airport', pt: [-74.1745, 40.6895], town: 'Newark City|Essex' },
  { name: 'Prudential Center', kind: 'Arena', pt: [-74.1711, 40.7334], town: 'Newark City|Essex' },
  { name: 'Newark Penn Station', kind: 'Train station', pt: [-74.1644, 40.7347], town: 'Newark City|Essex' },
  { name: 'Red Bull Arena', kind: 'Stadium', pt: [-74.1503, 40.7369], town: 'Harrison Town|Hudson' },
  { name: 'Secaucus Junction', kind: 'Train station', pt: [-74.0753, 40.7612], town: 'Secaucus Town|Hudson' },
  { name: 'Hoboken Terminal', kind: 'Train station', pt: [-74.0275, 40.7353], town: 'Hoboken City|Hudson' },
  { name: 'Liberty State Park', kind: 'Park', pt: [-74.055, 40.704], town: 'Jersey City|Hudson' },
  { name: 'Holland Tunnel', kind: 'Tunnel', pt: [-74.038, 40.727], town: 'Jersey City|Hudson' },
  { name: 'Lincoln Tunnel', kind: 'Tunnel', pt: [-74.018, 40.764], town: 'Weehawken Township|Hudson' },
  { name: 'George Washington Bridge', kind: 'Bridge', pt: [-73.964, 40.853], town: 'Fort Lee Borough|Bergen' },
  { name: 'Garden State Plaza', kind: 'Mall', pt: [-74.076, 40.918], town: 'Paramus Borough|Bergen' },
  { name: 'Willowbrook Mall', kind: 'Mall', pt: [-74.256, 40.8848], town: 'Wayne Township|Passaic' },
  { name: 'The Mall at Short Hills', kind: 'Mall', pt: [-74.3638, 40.7403], town: 'Millburn Township|Essex' },
  { name: 'Menlo Park Mall', kind: 'Mall', pt: [-74.3355, 40.548], town: 'Edison Township|Middlesex' },
  { name: 'Bridgewater Commons', kind: 'Mall', pt: [-74.618, 40.5835], town: 'Bridgewater Township|Somerset' },
  { name: 'Jersey Gardens outlets', kind: 'Mall', pt: [-74.169, 40.66], town: 'Elizabeth City|Union' },
  { name: 'Great Falls', kind: 'Park', pt: [-74.1813, 40.9157], town: 'Paterson City|Passaic' },
  { name: 'Edison Laboratory (national park)', kind: 'Historic site', pt: [-74.2336, 40.7835], town: 'West Orange Township|Essex' },
  { name: 'Morristown Green', kind: 'Town center', pt: [-74.481, 40.7968], town: 'Morristown Town|Morris' },
  { name: 'Ramapo College', kind: 'College', pt: [-74.173, 41.082], town: 'Mahwah Township|Bergen' },
  { name: 'William Paterson University', kind: 'College', pt: [-74.198, 40.948], town: 'Wayne Township|Passaic' },
  { name: 'Rutgers (College Ave)', kind: 'College', pt: [-74.4474, 40.5008], town: 'New Brunswick City|Middlesex' },
  { name: 'Princeton University', kind: 'College', pt: [-74.6551, 40.3431], town: 'Princeton|Mercer' },
  { name: 'Six Flags Great Adventure', kind: 'Amusement park', pt: [-74.4401, 40.1376], town: 'Jackson Township|Ocean' },
  { name: 'Atlantic City Boardwalk', kind: 'Boardwalk', pt: [-74.438, 39.3555], town: 'Atlantic City|Atlantic' },
  { name: 'Sandy Hook', kind: 'Park', pt: [-74.001, 40.462], town: 'Middletown Township|Monmouth' },
  { name: 'Barnegat Lighthouse', kind: 'Lighthouse', pt: [-74.106, 39.764], town: 'Barnegat Light Borough|Ocean' },
  { name: 'Cape May Lighthouse', kind: 'Lighthouse', pt: [-74.96, 38.933], town: 'Lower Township|Cape May' },
  { name: 'High Point Monument', kind: 'Park', pt: [-74.6617, 41.3209], town: 'Montague Township|Sussex' },
  // --- generated: tools/build_nj_landmark_list.py ---
  { name: 'Teterboro Airport', kind: 'Airport', pt: [-74.0608, 40.85], town: 'Teterboro Borough|Bergen' },
  { name: 'Port Newark–Elizabeth Marine Terminal', kind: 'Port', pt: [-74.1505, 40.6816], town: 'Elizabeth City|Union' },
  { name: 'Newark Broad Street Station', kind: 'Train station', pt: [-74.1719, 40.7475], town: 'Newark City|Essex' },
  { name: 'Journal Square', kind: 'Transit hub', pt: [-74.0631, 40.7321], town: 'Jersey City|Hudson' },
  { name: 'Port Imperial', kind: 'Ferry terminal', pt: [-74.0107, 40.7767], town: 'Weehawken Township|Hudson' },
  { name: 'Bayonne Bridge', kind: 'Bridge', pt: [-74.1418, 40.6445], town: 'Bayonne City|Hudson' },
  { name: 'Goethals Bridge', kind: 'Bridge', pt: [-74.198, 40.6369], town: 'Elizabeth City|Union' },
  { name: 'Outerbridge Crossing', kind: 'Bridge', pt: [-74.2506, 40.5237], town: 'Perth Amboy City|Middlesex' },
  { name: 'Driscoll Bridge', kind: 'Bridge', pt: [-74.3013, 40.5093], town: 'Sayreville Borough|Middlesex' },
  { name: 'Metropark Station', kind: 'Train station', pt: [-74.3298, 40.5681], town: 'Woodbridge Township|Middlesex' },
  { name: 'Princeton Junction', kind: 'Train station', pt: [-74.6233, 40.3167], town: 'West Windsor Township|Mercer' },
  { name: 'Lower Trenton Bridge', kind: 'Bridge', pt: [-74.7683, 40.2105], town: 'Trenton City|Mercer' },
  { name: 'NJPAC', kind: 'Performing arts center', pt: [-74.1679, 40.7401], town: 'Newark City|Essex' },
  { name: 'Bergen Performing Arts Center', kind: 'Theater', pt: [-73.9749, 40.8953], town: 'Englewood City|Bergen' },
  { name: 'Paper Mill Playhouse', kind: 'Theater', pt: [-74.3092, 40.7278], town: 'Millburn Township|Essex' },
  { name: 'State Theatre', kind: 'Theater', pt: [-74.4446, 40.4933], town: 'New Brunswick City|Middlesex' },
  { name: 'SHI Stadium', kind: 'Stadium', pt: [-74.4653, 40.5136], town: 'Piscataway Township|Middlesex' },
  { name: 'Hinchliffe Stadium', kind: 'Stadium', pt: [-74.1811, 40.9183], town: 'Paterson City|Passaic' },
  { name: 'Yogi Berra Stadium', kind: 'Stadium', pt: [-74.1952, 40.8687], town: 'Little Falls Township|Passaic' },
  { name: 'Meadowlands Racetrack', kind: 'Racetrack', pt: [-74.0725, 40.8175], town: 'East Rutherford Borough|Bergen' },
  { name: 'PNC Bank Arts Center', kind: 'Amphitheater', pt: [-74.1756, 40.3934], town: 'Holmdel Township|Monmouth' },
  { name: 'The Stone Pony', kind: 'Music venue', pt: [-74.0006, 40.2199], town: 'Asbury Park City|Monmouth' },
  { name: 'Count Basie Center', kind: 'Theater', pt: [-74.0701, 40.349], town: 'Red Bank Borough|Monmouth' },
  { name: 'Newark Museum', kind: 'Museum', pt: [-74.1718, 40.7427], town: 'Newark City|Essex' },
  { name: 'Newark Public Library', kind: 'Library', pt: [-74.1707, 40.7446], town: 'Newark City|Essex' },
  { name: 'Montclair Art Museum', kind: 'Museum', pt: [-74.2242, 40.8186], town: 'Montclair Township|Essex' },
  { name: 'Turtle Back Zoo', kind: 'Zoo', pt: [-74.2819, 40.7675], town: 'West Orange Township|Essex' },
  { name: 'Bergen County Zoo', kind: 'Zoo', pt: [-74.0479, 40.9297], town: 'River Edge Borough|Bergen' },
  { name: 'Space Farms Zoo', kind: 'Zoo', pt: [-74.693, 41.2096], town: 'Wantage Township|Sussex' },
  { name: 'Mountain Creek', kind: 'Ski resort', pt: [-74.513, 41.181], town: 'Vernon Township|Sussex' },
  { name: 'Grounds For Sculpture', kind: 'Sculpture park', pt: [-74.717, 40.236], town: 'Hamilton Township|Mercer' },
  { name: 'Stevens Institute of Technology', kind: 'University', pt: [-74.0239, 40.7449], town: 'Hoboken City|Hudson' },
  { name: 'NJIT', kind: 'University', pt: [-74.179, 40.742], town: 'Newark City|Essex' },
  { name: 'Seton Hall University', kind: 'University', pt: [-74.2449, 40.7417], town: 'South Orange Village Township|Essex' },
  { name: 'Montclair State University', kind: 'University', pt: [-74.1987, 40.8591], town: 'Montclair Township|Essex' },
  { name: 'Kean University', kind: 'University', pt: [-74.2315, 40.679], town: 'Union Township|Union' },
  { name: 'Drew University', kind: 'University', pt: [-74.427, 40.761], town: 'Madison Borough|Morris' },
  { name: "Saint Peter's University", kind: 'University', pt: [-74.0717, 40.7272], town: 'Jersey City|Hudson' },
  { name: 'The College of New Jersey', kind: 'University', pt: [-74.7829, 40.2712], town: 'Ewing Township|Mercer' },
  { name: 'New Jersey State House', kind: 'Capitol', pt: [-74.7699, 40.2204], town: 'Trenton City|Mercer' },
  { name: 'Battle Monument', kind: 'Monument', pt: [-74.7647, 40.2258], town: 'Trenton City|Mercer' },
  { name: 'Goldman Sachs Tower', kind: 'Skyscraper', pt: [-74.0338, 40.713], town: 'Jersey City|Hudson' },
  { name: '99 Hudson Street', kind: 'Skyscraper', pt: [-74.0351, 40.7154], town: 'Jersey City|Hudson' },
  { name: 'Newark City Hall', kind: 'City hall', pt: [-74.1742, 40.7317], town: 'Newark City|Essex' },
  { name: 'National Newark Building', kind: 'Skyscraper', pt: [-74.171, 40.7367], town: 'Newark City|Essex' },
  { name: 'Cathedral Basilica (Newark)', kind: 'Cathedral', pt: [-74.1784, 40.7549], town: 'Newark City|Essex' },
  { name: 'Ironbound', kind: 'Neighborhood', pt: [-74.1611, 40.725], town: 'Newark City|Essex' },
  { name: 'Branch Brook Park', kind: 'Park', pt: [-74.1764, 40.7703], town: 'Newark City|Essex' },
  { name: 'Newport Centre', kind: 'Mall', pt: [-74.0378, 40.7269], town: 'Jersey City|Hudson' },
  { name: "Loew's Jersey Theatre", kind: 'Theater', pt: [-74.0644, 40.7322], town: 'Jersey City|Hudson' },
  { name: 'Hudson County Courthouse', kind: 'Courthouse', pt: [-74.0572, 40.7317], town: 'Jersey City|Hudson' },
  { name: "Carlo's Bakery", kind: 'Bakery', pt: [-74.0308, 40.7371], town: 'Hoboken City|Hudson' },
  { name: 'Lambert Castle', kind: 'Castle', pt: [-74.1728, 40.9], town: 'Paterson City|Passaic' },
  { name: 'Menlo Park Tower', kind: 'Monument', pt: [-74.3394, 40.5631], town: 'Edison Township|Middlesex' },
  { name: 'Bell Works', kind: 'Landmark', pt: [-74.1675, 40.3651], town: 'Holmdel Township|Monmouth' },
  { name: 'Paramus Park', kind: 'Mall', pt: [-74.0702, 40.9577], town: 'Paramus Borough|Bergen' },
  { name: 'Riverside Square', kind: 'Mall', pt: [-74.0306, 40.9064], town: 'Hackensack City|Bergen' },
  { name: 'Livingston Mall', kind: 'Mall', pt: [-74.354, 40.777], town: 'Livingston Township|Essex' },
  { name: 'Rockaway Townsquare', kind: 'Mall', pt: [-74.554, 40.907], town: 'Rockaway Township|Morris' },
  { name: 'Woodbridge Center', kind: 'Mall', pt: [-74.2992, 40.5567], town: 'Woodbridge Township|Middlesex' },
  { name: 'Freehold Raceway Mall', kind: 'Mall', pt: [-74.2946, 40.2521], town: 'Freehold Township|Monmouth' },
  { name: 'Fort Lee Historic Park', kind: 'Park', pt: [-73.963, 40.8503], town: 'Fort Lee Borough|Bergen' },
  { name: 'Overpeck County Park', kind: 'Park', pt: [-74, 40.865], town: 'Leonia Borough|Bergen' },
  { name: 'Van Saun Park', kind: 'Park', pt: [-74.0479, 40.9297], town: 'River Edge Borough|Bergen' },
  { name: 'Garret Mountain Reservation', kind: 'Park', pt: [-74.1778, 40.9006], town: 'Woodland Park Borough|Passaic' },
  { name: 'Eagle Rock Reservation', kind: 'Park', pt: [-74.24, 40.8114], town: 'West Orange Township|Essex' },
  { name: 'South Mountain Reservation', kind: 'Park', pt: [-74.2928, 40.75], town: 'Millburn Township|Essex' },
  { name: 'Watchung Reservation', kind: 'Park', pt: [-74.3733, 40.6864], town: 'Mountainside Borough|Union' },
  { name: 'Ramapo Mountain State Forest', kind: 'State forest', pt: [-74.2518, 41.0328], town: 'Oakland Borough|Bergen' },
  { name: 'Skylands Manor', kind: 'Botanical garden', pt: [-74.2372, 41.125], town: 'Ringwood Borough|Passaic' },
  { name: 'Lake Hopatcong', kind: 'Lake', pt: [-74.6333, 40.95], town: 'Jefferson Township|Morris' },
  { name: 'Great Swamp National Wildlife Refuge', kind: 'Wildlife refuge', pt: [-74.4667, 40.7083], town: 'Long Hill Township|Morris' },
  { name: 'Morristown National Historical Park', kind: 'Historic park', pt: [-74.4667, 40.7964], town: 'Morristown Town|Morris' },
  { name: 'Stokes State Forest', kind: 'State forest', pt: [-74.7973, 41.1845], town: 'Sandyston Township|Sussex' },
  { name: 'Mount Tammany', kind: 'Mountain', pt: [-75.1114, 40.9692], town: 'Knowlton Township|Warren' },
  { name: 'Worthington State Forest', kind: 'State forest', pt: [-75.0855, 40.9932], town: 'Hardwick Township|Warren' },
  { name: 'Hacklebarney State Park', kind: 'State park', pt: [-74.7322, 40.7481], town: 'Washington Township|Morris' },
  { name: 'Washington Rock', kind: 'Park', pt: [-74.4732, 40.6132], town: 'Green Brook Township|Somerset' },
  { name: 'Round Valley Reservoir', kind: 'Reservoir', pt: [-74.8227, 40.6139], town: 'Clinton Township|Hunterdon' },
  { name: 'Island Beach State Park', kind: 'State park', pt: [-74.0814, 39.9053], town: 'Berkeley Township|Ocean' },
  { name: 'Asbury Park Boardwalk', kind: 'Boardwalk', pt: [-74.0102, 40.2229], town: 'Asbury Park City|Monmouth' },
  { name: 'Seaside Heights Boardwalk', kind: 'Boardwalk', pt: [-74.0783, 39.9449], town: 'Seaside Heights Borough|Ocean' },
  { name: 'Cheesequake State Park', kind: 'State park', pt: [-74.2703, 40.435], town: 'Old Bridge Township|Middlesex' },
  { name: 'Twin Lights', kind: 'Lighthouse', pt: [-73.9858, 40.3962], town: 'Highlands Borough|Monmouth' },
  { name: 'Allaire State Park', kind: 'State park', pt: [-74.1316, 40.1621], town: 'Wall Township|Monmouth' },
  { name: 'Monmouth Battlefield', kind: 'Historic park', pt: [-74.3139, 40.2731], town: 'Manalapan Township|Monmouth' },
  { name: 'Battleship New Jersey', kind: 'Museum ship', pt: [-75.1328, 39.9392], town: 'Camden City|Camden' },
  // --- end generated ---
];

/**
 * The big highways, each with its own color everywhere in the app, so the
 * Turnpike always looks like the Turnpike. Colors avoid the blue / green /
 * red that mean "selected / right / wrong".
 * End points are checked against the town boundaries by the test script.
 */
export const HIGHWAYS = [
  {
    label: 'Turnpike',
    full: 'New Jersey Turnpike',
    color: '#7b5ea7',
    runs: 'southwest–northeast',
    ends: [
      { side: 'south', name: 'the Delaware Memorial Bridge', pt: [-75.475, 39.69], town: 'Carneys Point Township|Salem' },
      { side: 'north', name: 'the George Washington Bridge', pt: [-73.968, 40.851], town: 'Fort Lee Borough|Bergen' },
    ],
    exits: 'Exits are numbered in order, 1 to 18 (with lettered ones like 15W and 16E), so the number doesn’t tell you mileage.',
    note: 'It crosses the Parkway at Woodbridge, like an X. North of Woodbridge the Turnpike is the eastern one (Newark Airport, the Meadowlands). South of it, the Turnpike cuts southwest toward Trenton and Delaware while the Parkway heads down the Shore.',
  },
  {
    label: 'Parkway',
    full: 'Garden State Parkway',
    color: '#2e8b82',
    runs: 'south–north',
    ends: [
      { side: 'south', name: 'Cape May', pt: [-74.905, 38.955], town: 'Lower Township|Cape May' },
      { side: 'north', name: 'the New York line at Montvale', pt: [-74.045, 41.06], town: 'Montvale Borough|Bergen' },
    ],
    exits: 'Exit numbers are mileposts counted from Cape May: Exit 105 is about 105 miles up.',
    note: 'It crosses the Turnpike at Woodbridge, like an X. North of Woodbridge the Parkway swings inland through Union, the Oranges, Clifton and Paramus. South of it, the Parkway is the Shore road.',
  },
  {
    label: 'I-80',
    full: 'Interstate 80',
    color: '#c48a1e',
    runs: 'west–east',
    ends: [
      { side: 'west', name: 'the Delaware Water Gap', pt: [-75.105, 40.958], town: 'Knowlton Township|Warren' },
      { side: 'east', name: 'Teaneck (at I-95, toward the GWB)', pt: [-74.005, 40.885], town: 'Teaneck Township|Bergen' },
    ],
    exits: 'Exit numbers count miles from the Delaware River.',
    note: 'North Jersey’s east–west spine: Paterson, Wayne, Parsippany, Rockaway.',
  },
  {
    label: 'I-287',
    full: 'Interstate 287',
    color: '#9a5b2e',
    runs: 'an arc, south to north',
    ends: [
      { side: 'south', name: 'Edison (at the Turnpike)', pt: [-74.385, 40.53], town: 'Edison Township|Middlesex' },
      { side: 'north', name: 'the New York line at Mahwah', pt: [-74.165, 41.105], town: 'Mahwah Township|Bergen' },
    ],
    exits: 'Exit numbers count miles from Edison.',
    note: 'A ring around the metro area: Piscataway, Bridgewater, Morristown, Parsippany, then north through Oakland to Mahwah.',
  },
  {
    label: 'I-78',
    full: 'Interstate 78',
    color: '#7a8a2a',
    runs: 'west–east',
    ends: [
      { side: 'west', name: 'Phillipsburg (at the Delaware River)', pt: [-75.19, 40.69], town: 'Phillipsburg Town|Warren' },
      { side: 'east', name: 'the Holland Tunnel', pt: [-74.04, 40.727], town: 'Jersey City|Hudson' },
    ],
    exits: 'Exit numbers count miles from the Delaware River.',
    note: 'Central Jersey’s east–west spine: Clinton, Bridgewater, Union County, Newark.',
  },
  {
    label: 'I-295',
    full: 'Interstate 295',
    color: '#b0607e',
    runs: 'southwest–northeast, along the Delaware',
    ends: [
      { side: 'south', name: 'the Delaware Memorial Bridge', pt: [-75.47, 39.69], town: 'Carneys Point Township|Salem' },
      { side: 'north', name: 'the Trenton area', pt: [-74.82, 40.27], town: 'Ewing Township|Mercer' },
    ],
    exits: 'Exit numbers count miles from the Delaware Memorial Bridge.',
    note: 'The free alternative to the Turnpike on the Philadelphia side of South Jersey.',
  },
  {
    label: 'AC Expressway',
    full: 'Atlantic City Expressway',
    color: '#5f7286',
    runs: 'northwest–southeast',
    ends: [
      { side: 'west', name: 'Turnersville', pt: [-75.06, 39.77], town: 'Washington Township|Gloucester' },
      { side: 'east', name: 'Atlantic City', pt: [-74.44, 39.365], town: 'Atlantic City|Atlantic' },
    ],
    exits: '',
    note: 'The Philadelphia side’s road to Atlantic City. It meets the Parkway in Egg Harbor Township.',
  },
];

/** Where the big highways meet, checked against the boundaries. */
export const JUNCTIONS = [
  { a: 'Parkway', b: 'Turnpike', town: 'Woodbridge Township|Middlesex' },
  { a: 'I-287', b: 'Turnpike', town: 'Edison Township|Middlesex' },
  { a: 'I-80', b: 'Turnpike', town: 'Teaneck Township|Bergen' },
  { a: 'I-78', b: 'Turnpike', town: 'Newark City|Essex' },
  { a: 'I-195', b: 'Turnpike', town: 'Robbinsville Township|Mercer' },
  { a: 'AC Expressway', b: 'Parkway', town: 'Egg Harbor Township|Atlantic' },
];

/** Far-off places worth always being able to point to. */
export const BIG_PLACES = [
  { name: 'Manhattan (Midtown)', pt: [-73.9857, 40.7484] },
  { name: 'Philadelphia', pt: [-75.1636, 39.9526] },
  { name: 'Atlantic City', pt: [-74.4229, 39.3643] },
  { name: 'Newark Airport', pt: [-74.1745, 40.6895] },
  { name: 'Trenton', pt: [-74.7699, 40.2204] },
];

/**
 * Lakes, reservoirs, mountains and ridges. Many span several towns, so the
 * app never asks "which town is it in": questions are about where it is
 * (point to it, tap it), scored by distance. `r` = how close a tap must be (mi).
 */
export const NATURE = [
  { name: 'Lake Hopatcong', kind: 'Lake', pt: [-74.62, 40.95], r: 2.5, note: 'New Jersey’s largest lake, off I-80 in western Morris County, on the Sussex line.' },
  { name: 'Greenwood Lake', kind: 'Lake', pt: [-74.33, 41.145], r: 2.5, note: 'Long, narrow lake that crosses the New York line at West Milford.' },
  { name: 'Round Valley Reservoir', kind: 'Reservoir', pt: [-74.85, 40.62], r: 2, note: 'Deep, round reservoir in Hunterdon County, off I-78 near Lebanon.' },
  { name: 'Spruce Run Reservoir', kind: 'Reservoir', pt: [-74.93, 40.66], r: 2, note: 'Next to Round Valley, by Clinton.' },
  { name: 'Wanaque Reservoir', kind: 'Reservoir', pt: [-74.3, 41.04], r: 2.5, note: 'Big North Jersey water-supply reservoir in Passaic County, by Ringwood and West Milford.' },
  { name: 'Monksville Reservoir', kind: 'Reservoir', pt: [-74.29, 41.12], r: 2, note: 'Just upstream of the Wanaque Reservoir.' },
  { name: 'Boonton Reservoir', kind: 'Reservoir', pt: [-74.4, 40.885], r: 2, note: 'Jersey City’s water supply, by I-287 between Boonton and Parsippany.' },
  { name: 'Lake Mohawk', kind: 'Lake', pt: [-74.665, 41.02], r: 1.5, note: 'Sparta’s lake community.' },
  { name: 'Budd Lake', kind: 'Lake', pt: [-74.735, 40.87], r: 1.5, note: 'Natural lake in Mount Olive, by Route 46.' },
  { name: 'Swartswood Lake', kind: 'Lake', pt: [-74.82, 41.08], r: 1.5, note: 'Sussex County lake in Swartswood State Park.' },
  { name: 'Oradell Reservoir', kind: 'Reservoir', pt: [-74.02, 40.975], r: 1.5, note: 'On the Hackensack River in Bergen County.' },
  { name: 'Manasquan Reservoir', kind: 'Reservoir', pt: [-74.16, 40.17], r: 1.5, note: 'Monmouth County reservoir in Howell.' },
  { name: 'Union Lake', kind: 'Lake', pt: [-75.04, 39.41], r: 1.5, note: 'Large lake in Millville, Cumberland County.' },
  { name: 'Merrill Creek Reservoir', kind: 'Reservoir', pt: [-75.09, 40.73], r: 1.5, note: 'Warren County reservoir near the Delaware.' },
  { name: 'High Point', kind: 'Mountain', pt: [-74.6617, 41.3209], r: 3, note: '1,803 ft, the highest point in New Jersey, on the Kittatinny Ridge at the state’s northern tip.' },
  { name: 'Mount Tammany (Delaware Water Gap)', kind: 'Mountain', pt: [-75.12, 40.97], r: 3, note: 'The New Jersey side of the Delaware Water Gap, where I-80 crosses into Pennsylvania.' },
  { name: 'Kittatinny Ridge', kind: 'Ridge', pt: [-74.78, 41.19], r: 5, note: 'The long ridge along New Jersey’s northwest edge, from the Water Gap up to High Point (Stokes State Forest).' },
  { name: 'Garret Mountain', kind: 'Ridge', pt: [-74.183, 40.896], r: 2, note: 'Ridge-top park above Paterson with views to New York, on the Watchung ridges.' },
  { name: 'Watchung Reservation', kind: 'Ridge', pt: [-74.37, 40.685], r: 2.5, note: 'Union County’s big forested park, set between the Watchung ridges.' },
  { name: 'Ramapo Mountains', kind: 'Ridge', pt: [-74.24, 41.06], r: 4, note: 'Ridges along the New York line west of Mahwah: Ringwood, Ramapo Mountain State Forest.' },
  { name: 'The Palisades', kind: 'Ridge', pt: [-73.952, 40.885], r: 3, note: 'Cliffs along the Hudson from Fort Lee north to the New York line.' },
  { name: 'Schooley’s Mountain', kind: 'Ridge', pt: [-74.79, 40.8], r: 2.5, note: 'Morris County ridge in Washington Township, by Long Valley.' },
  { name: 'Sourland Mountain', kind: 'Ridge', pt: [-74.75, 40.46], r: 4, note: 'Wooded ridge across Somerset, Hunterdon and Mercer, near Hillsborough and Hopewell.' },
  { name: 'Jenny Jump Mountain', kind: 'Ridge', pt: [-74.93, 40.91], r: 2.5, note: 'Warren County ridge near Hope; Jenny Jump State Forest.' },
  { name: 'Bearfort Mountain', kind: 'Ridge', pt: [-74.37, 41.13], r: 2.5, note: 'Ridge in West Milford above Greenwood Lake.' },
  // GENERATED RANGES (tools/build_nj_ranges.py): do not edit by hand
  { name: 'Watchung Mountains', kind: 'Ridge', pt: [-74.33074, 40.73776], r: 9, note: 'The long basalt ridges that curve from Paterson down past the Oranges to Bound Brook; Garret Mountain, Eagle Rock, South Mountain and Washington Rock all sit on them.' },
  { name: 'Campgaw Mountain', kind: 'Mountain', pt: [-74.19977, 41.05463], r: 3, note: 'The hill between Mahwah, Oakland and Franklin Lakes with Bergen County’s ski slope on it.' },
  { name: 'High Mountain', kind: 'Mountain', pt: [-74.1984, 40.97044], r: 3, note: 'The highest of the Watchung ridges, above Wayne and North Haledon, with a view of the New York skyline.' },
  { name: 'Snake Hill', kind: 'Mountain', pt: [-74.08922, 40.75779], r: 3, note: 'The lone rock beside the Turnpike in Secaucus, rising out of the Meadowlands (Laurel Hill).' },
  { name: 'Pyramid Mountain', kind: 'Mountain', pt: [-74.38894, 40.95229], r: 3, note: 'Wooded hill between Montville, Boonton and Kinnelon, known for Tripod Rock.' },
  { name: 'Wawayanda Mountain', kind: 'Ridge', pt: [-74.45446, 41.19252], r: 3.6, note: 'The wall above Vernon Valley that the Appalachian Trail climbs; Wawayanda State Park lies on top.' },
  { name: 'Hamburg Mountain', kind: 'Ridge', pt: [-74.51649, 41.13704], r: 3.6, note: 'The Highlands ridge above Hamburg and Vernon, with the Mountain Creek ski slopes on its east side.' },
  { name: 'Sunrise Mountain', kind: 'Mountain', pt: [-74.72025, 41.21831], r: 3, note: 'A summit of the Kittatinny Ridge in Stokes State Forest, with a pavilion on top.' },
  { name: 'Scotts Mountain', kind: 'Ridge', pt: [-75.07793, 40.76503], r: 3.6, note: 'The broad Warren County ridge between Belvidere and Phillipsburg; Merrill Creek Reservoir sits on it.' },
  { name: 'Musconetcong Mountain', kind: 'Ridge', pt: [-75.04475, 40.6401], r: 4.2, note: 'The ridge along the south side of the Musconetcong valley in Hunterdon County.' },
  { name: 'Cushetunk Mountain', kind: 'Mountain', pt: [-74.82496, 40.5987], r: 3, note: 'The horseshoe of rock that holds Round Valley Reservoir, by Lebanon and I-78.' },
  { name: 'Baldpate Mountain', kind: 'Mountain', pt: [-74.89534, 40.32312], r: 3, note: 'The highest point in Mercer County, above the Delaware near Titusville.' },
  { name: 'Mount Mitchill', kind: 'Mountain', pt: [-74.00648, 40.40709], r: 3, note: 'The headland of the Atlantic Highlands above Sandy Hook: the highest ground on the Atlantic coast south of Maine.' },
  { name: 'Apple Pie Hill', kind: 'Mountain', pt: [-74.58944, 39.80735], r: 3, note: 'A sandy rise with a fire tower in the middle of the Pine Barrens: the high point of the Pinelands.' },
  { name: 'High Tor', kind: 'Mountain', pt: [-73.96597, 41.18783], r: 3, note: 'The highest point of the Palisades, above Haverstraw on the Hudson.', out: 'New York' },
  { name: 'Bear Mountain', kind: 'Mountain', pt: [-74.00373, 41.31534], r: 3, note: 'The summit above the Bear Mountain Bridge, at the south gate of the Hudson Highlands.', out: 'New York' },
  { name: 'Storm King Mountain', kind: 'Mountain', pt: [-74.00133, 41.42715], r: 3, note: 'The dome on the west bank at the north gate of the Hudson Highlands, facing Breakneck Ridge.', out: 'New York' },
  { name: 'Schunemunk Mountain', kind: 'Ridge', pt: [-74.12052, 41.38806], r: 3.6, note: 'The long double ridge west of the Thruway in Orange County, the highest ground in that county.', out: 'New York' },
  { name: 'Bellvale Mountain', kind: 'Ridge', pt: [-74.31599, 41.22747], r: 3.6, note: 'Bearfort Mountain carried on across the New York line, above the east shore of Greenwood Lake toward Warwick.', out: 'New York' },
  { name: 'Shawangunk Ridge', kind: 'Ridge', pt: [-74.32262, 41.70547], r: 8.4, note: 'The Kittatinny Ridge carried on into New York: white cliffs above the Wallkill valley ("the Gunks").', out: 'New York' },
  { name: 'Catskill Mountains', kind: 'Mountain', pt: [-74.3862, 41.99918], r: 18.0, note: 'The big mountain mass beyond the Shawangunks, about two hours north of the George Washington Bridge.', out: 'New York' },
  { name: 'Blue Mountain', kind: 'Ridge', pt: [-75.35969, 40.90408], r: 8.4, note: 'The Kittatinny Ridge carried on south-west of the Delaware Water Gap, the long wall north of the Lehigh Valley.', out: 'Pennsylvania' },
  { name: 'Pocono Mountains', kind: 'Mountain', pt: [-75.35196, 41.0422], r: 13.2, note: 'The plateau west of the Delaware Water Gap, where I-80 climbs out of New Jersey toward Scranton.', out: 'Pennsylvania' },
  { name: 'Todt Hill', kind: 'Mountain', pt: [-74.11497, 40.60053], r: 3, note: 'The spine of Staten Island, seen across the Arthur Kill and Newark Bay.', out: 'New York' },
  // END GENERATED RANGES
];
