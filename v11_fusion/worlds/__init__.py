"""Registry of the worlds of V11. Every world gives the same interface to the one abstract network:
a perspective laid into the graph (instance nodes with labels and relations), options with imagined consequences,
the teacher's shape (training only), and the references without learning."""
from .grid import GridMaze, GridMind
from .states import GraphWorld, SatWorld, SymbolWorld, CarWorld, make_mind
from .symbolic import TextWorld, TextMind, VoterWorld, VoterMind
from .gguftext import GTextWorld, GTextMind, GTextMind2, GTextMind3

FAMILIES = {}


def register(name, make, mind, sizes, test_sizes=None, title=''):
    FAMILIES[name] = dict(make=make, mind=mind, sizes=sizes, test_sizes=test_sizes or sizes, title=title)


register('maze2d', lambda seed, size: GridMaze(seed, size, 2), lambda w: GridMind(w, 'maze2d'), [7, 9], [7, 9, 11], 'Labirint 2D')
register('maze3d', lambda seed, size: GridMaze(seed, size, 3), lambda w: GridMind(w, 'maze3d'), [5], [5, 7], 'Labirint 3D')
register('dynamic', lambda seed, size: GridMaze(seed, size, 2, dynamic=True), lambda w: GridMind(w, 'dynamic'), [9], [9], 'Labirint cu uși care se mișcă singure')
register('graph', lambda seed, size: GraphWorld(seed), lambda w: make_mind('graph', w), [0], [0], 'Graf de stări cu reguli ascunse')
register('sat', lambda seed, size: SatWorld(seed), lambda w: make_mind('sat', w), [0], [0], 'Constrângeri logice (3-SAT)')
register('symbols', lambda seed, size: SymbolWorld(seed), lambda w: make_mind('symbols', w), [0], [0], 'Joc de simboluri (rescriere)')
register('car', lambda seed, size: CarWorld(seed, size), lambda w: make_mind('car', w), [7], [7, 9], 'Mașină pe pistă')
register('text', lambda seed, size: TextWorld(seed, split='train' if size == 0 else 'test'), lambda w: TextMind(w), [0], [1], 'Text (corpusul Verbatim)')
register('voter', lambda seed, size: VoterWorld(seed), lambda w: VoterMind(w), [0], [0], 'Yes/No voter')
from .plan import PlanWorld, PlanMind
register('plan', lambda seed, size: PlanWorld(seed, 'train' if size == 0 else 'test'), lambda w: PlanMind(w, teacher=(w.split == 'train')), [0], [1], 'Planul soluției (GSM8K)')
import os as _os
if _os.path.exists(_os.environ.get('FUSION_GW', '')):   # the GGUF text worlds exist only when their eye data is given (opt-in)
    register('gtext', lambda seed, size: GTextWorld(seed, 'train' if size == 0 else 'test', False), lambda w: GTextMind(w), [0], [1], 'Text GGUF (ochi deschiși)')
    register('gtextc', lambda seed, size: GTextWorld(seed, 'train' if size == 0 else 'test', True), lambda w: GTextMind(w), [0], [1], 'Text GGUF (ochi închiși)')
    register('gtext2', lambda seed, size: GTextWorld(seed, 'train' if size == 0 else 'test', False), lambda w: GTextMind2(w), [0], [1], 'Text GGUF v2 (ochi deschiși)')
    register('gtext3', lambda seed, size: GTextWorld(seed, 'train' if size == 0 else 'test', False), lambda w: GTextMind3(w), [0], [1], 'Text GGUF v3 (vede numere, cercuri, etapa)')
    register('gtextc2', lambda seed, size: GTextWorld(seed, 'train' if size == 0 else 'test', True), lambda w: GTextMind2(w), [0], [1], 'Text GGUF v2 (ochi închiși)')
if _os.environ.get('FUSION_LIVED'):   # opt-in: the organism's own lived writing with walls (gguf_prep/rlive.py)
    from .lived import LivedWorld, LivedMind, LivedMind2, LivedMind3
    _LM = {'semantic': LivedMind2, 'v3': LivedMind3}.get(_os.environ.get('FUSION_LIVED_WALLS'), LivedMind)
    register('glived', lambda seed, size: LivedWorld(seed, 'train'), lambda w: _LM(w), [0], [0], 'Text trăit singur, cu pereți (R)')
