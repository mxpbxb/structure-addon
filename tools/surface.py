"""How often the surface structures come, and in which biomes: the last step of gen.py, and safe to run
again by itself on content/ (python3 tools/surface.py [content folder]).

Spacing and separation are in chunks. A biome list naming a biome that isn't there is dropped whole by
the game, so every modded biome is listed as optional."""
import json
import os
import sys

# set: (spacing, separation), in chunks; one structure for each square of spacing x spacing.
SETS = {
    'reccomplex/surface': (44, 16),
    'generatormods/surface': (44, 16),
    'generatormods/great_walls': (48, 18),
    'generatormods/ca_ruins': (56, 20),
    'generatormods/walled_cities': (128, 48),
    'ancientstructures/german_buildings': (88, 32),
    'ancientstructures/japanese_buildings': (88, 32),
    'ancientstructures/mayan_buildings': (88, 32),
    'ancientstructures/roman_buildings': (88, 32),
}
# No start this close (in chunks) to a village or to a set listed before it.
APART = 4

# Deserts, badlands and wastelands: the bright, fancy buildings stay out of them, and sand walls and
# sandstone cities come twice as often, by sets of their own beside the ones above.
DRY = '''minecraft:desert minecraft:badlands minecraft:eroded_badlands minecraft:wooded_badlands'''.split()
DRY_MODDED = '''biomesoplenty:wasteland biomesoplenty:wasteland_steppe biomesoplenty:lush_desert biomesoplenty:dryland'''.split()
NOT_DRY = ['generatormods:has_structure/tower_dungeon_wizards', 'reccomplex:has_structure/joker_tower', 'reccomplex:has_structure/elven_pond']
# set: (as often as, salt, {structure: weight})
DRY_SETS = {
    'generatormods/dry_walls': ('generatormods/great_walls', 731400938, {
        'wall_sandstone_wall': 5, 'wall_asiatic_wall': 2, 'wall_sandstone_wall_castle_defenders': 1}),
    'generatormods/dry_cities': ('generatormods/walled_cities', 731400939, {
        'city_sandstone_city': 2, 'city_ruined_sandstone_city': 1}),
}

# The mainland: the overworld but its oceans, rivers and caves (and no other dimension's biomes).
LAND = '''mushroom_fields stony_shore swamp mangrove_swamp snowy_slopes snowy_plains snowy_beach
windswept_gravelly_hills grove windswept_hills snowy_taiga windswept_forest taiga plains meadow beach forest
old_growth_spruce_taiga flower_forest birch_forest dark_forest pale_garden savanna_plateau savanna jungle badlands
desert wooded_badlands jagged_peaks stony_peaks ice_spikes dappled_forest old_growth_pine_taiga sunflower_plains
old_growth_birch_forest sparse_jungle bamboo_jungle eroded_badlands windswept_savanna cherry_grove frozen_peaks'''.split()

# The game's own tags, as the lists here use them, without what other mods add to them.
TAGS = {
    'is_overworld': LAND,
    'is_forest': '''forest flower_forest birch_forest old_growth_birch_forest dark_forest pale_garden grove
        cherry_grove dappled_forest'''.split(),
    'is_taiga': 'taiga snowy_taiga old_growth_pine_taiga old_growth_spruce_taiga'.split(),
    'is_jungle': 'bamboo_jungle jungle sparse_jungle'.split(),
    'is_savanna': 'savanna savanna_plateau windswept_savanna'.split(),
    'is_badlands': 'badlands eroded_badlands wooded_badlands'.split(),
    'is_hill': 'windswept_hills windswept_forest windswept_gravelly_hills'.split(),
    'is_beach': 'beach snowy_beach'.split(),
}

# Biomes O' Plenty's mainland biomes, each by the vanilla biome whose structures suit it.
LIKE = {
    'plains': 'field pasture prairie shrubland highland moor origin_valley rocky_shrubland',
    'sunflower_plains': 'lavender_field overgrown_greens kerria_field lily_field rose_field spider_lily_field',
    'forest': 'woodland orchard forested_field mediterranean_forest pumpkin_patch seasonal_forest maple_woods',
    'flower_forest': 'mystic_grove',
    'cherry_grove': 'snowblossom_grove',
    'dark_forest': 'old_growth_woodland ominous_woods',
    'taiga': 'coniferous_forest fir_clearing dead_forest hot_springs',
    'old_growth_spruce_taiga': 'redwood_forest old_growth_dead_forest',
    'snowy_taiga': 'snowy_coniferous_forest snowy_fir_clearing snowy_maple_woods auroral_garden',
    'snowy_plains': 'cold_desert tundra muskeg wintry_origin_valley',
    'jungle': 'rainforest rocky_rainforest tropics subtropics',
    'sparse_jungle': 'fungal_jungle floodplain',
    'savanna': 'lush_savanna scrubland',
    'desert': 'dryland lush_desert',
    'badlands': 'wasteland wasteland_steppe',
    'swamp': 'bayou bog marsh wetland',
    'stony_peaks': 'crag jade_cliffs volcano volcanic_plains',
    'beach': 'dune_beach gravel_beach',
}


def biomes(values):
    """`values` with the game's tags spelled out and the Biomes O' Plenty biomes that suit them."""
    known = {b for v in LIKE.values() for b in v.split()}
    names, own = [], set()
    for v in values:
        v = v['id'] if isinstance(v, dict) else v
        if v.startswith('#minecraft:'):
            names += TAGS[v[11:]]
        elif v.startswith('minecraft:'):
            names.append(v[10:])
        elif v.startswith('biomesoplenty:') and v[14:] in known:
            own.add(v[14:])
    names = sorted(set(names) & set(LAND))
    modded = sorted(own | {b for n in names for b in LIKE.get(n, '').split()})
    return ['minecraft:' + n for n in names] + [{'id': 'biomesoplenty:' + b, 'required': False} for b in modded]


def load(path):
    with open(path) as f:
        return json.load(f)


def save(path, data):
    with open(path, 'w', newline='\n') as f:
        json.dump(data, f, indent=2)
        f.write('\n')


def apply(out):
    data = os.path.join(out, 'data')
    tags, before = set(), ['minecraft:villages']
    for name, (spacing, separation) in SETS.items():
        ns, short = name.split('/')
        path = os.path.join(data, ns, 'worldgen/structure_set', short + '.json')
        d = load(path)
        place = d['placement']
        place.pop('frequency', None)
        place.update(spacing=spacing, separation=separation)
        place['horizon:exclusion_zone'] = {'other_sets': list(before), 'chunk_count': APART, 'their_zones': False}
        before.append('%s:%s' % (ns, short))
        save(path, d)
        for s in d['structures']:
            sns, sname = s['structure'].split(':')
            tags.add(load(os.path.join(data, sns, 'worldgen/structure', sname + '.json'))['biomes'])
    for name, (like, salt, chosen) in DRY_SETS.items():
        ns, short = name.split('/')
        spacing, separation = SETS[like]
        place = {'type': 'minecraft:random_spread', 'salt': salt, 'separation': separation, 'spacing': spacing,
                 'spread_type': 'triangular',
                 'horizon:exclusion_zone': {'other_sets': list(before), 'chunk_count': APART, 'their_zones': False}}
        before.append('%s:%s' % (ns, short))
        for structure in chosen:
            d = load(os.path.join(data, ns, 'worldgen/structure', structure + '.json'))
            d['biomes'] = '#%s:dry' % ns
            save(os.path.join(data, ns, 'worldgen/structure', 'dry_' + structure + '.json'), d)
        save(os.path.join(data, ns, 'worldgen/structure_set', short + '.json'), {
            'placement': place,
            'structures': [{'structure': '%s:dry_%s' % (ns, s), 'weight': w} for s, w in chosen.items()]})
    save(os.path.join(data, 'generatormods/tags/worldgen/biome/dry.json'),
         {'values': DRY + [{'id': b, 'required': False} for b in DRY_MODDED]})
    while tags:
        ns, name = tags.pop()[1:].split(':')
        path = os.path.join(data, ns, 'tags/worldgen/biome', name + '.json')
        d = load(path)
        own = [v for v in d['values'] if isinstance(v, str) and v.startswith('#' + ns + ':')]
        if own:
            tags.update(own)
            continue
        d['values'] = biomes(d['values'])
        if '%s:%s' % (ns, name) in NOT_DRY:
            d['values'] = [v for v in d['values'] if (v['id'] if isinstance(v, dict) else v) not in DRY + DRY_MODDED]
        save(path, d)


if __name__ == '__main__':
    apply(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'content'))
