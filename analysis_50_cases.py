"""
Grammar & Syntactic Analysis of a 50-Judgment Sample per Court Category
=======================================================================

Selects 50 judgments from each category (Civil, Criminal, Family,
Peshawar High Court judgments) with a fixed random seed, then measures:

  * Parts of speech (POS)              * Passive voice (agentive / agentless / reduced)
  * Nominalization (suffix based)      * Clauses (independent / subordinate)
  * Embedded clauses (relative / complement / non-finite)
  * Word frequency, words per sentence, overall word count

Outputs (new folder, existing results are NOT modified):
  Grammar_Analysis_50_Cases/
    Sample_Selection_List.csv
    Grammar_Analysis_50_Cases_Report.(md|html|docx)   <- complete document
    <Category>_Report/ ...                             <- per-category files + graphs
    Compiled_Corpus_Report/ ...                        <- all 200 judgments combined
"""

import os
import re
import sys
import math
import random
import time
import bisect
from collections import Counter, defaultdict

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOCAL_LIBS = os.path.join(BASE_DIR, ".pylibs")
if os.path.isdir(LOCAL_LIBS):
    sys.path.insert(0, LOCAL_LIBS)

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import nltk
from nltk.tokenize import sent_tokenize, word_tokenize

try:
    import docx
    from docx.shared import Pt, Inches
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    HAVE_DOCX = True
except ImportError:
    HAVE_DOCX = False

NLTK_DATA = os.path.join(BASE_DIR, ".nltk_data")
nltk.data.path.insert(0, NLTK_DATA)

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
SAMPLE_SIZE = 50
RANDOM_SEED = 42
OUT_DIR = os.path.join(BASE_DIR, "Grammar_Analysis_50_Cases")
COMPILED_DIR = os.path.join(OUT_DIR, "Compiled_Corpus_Report")

CATEGORIES = [
    {"name": "Civil", "short": "Civil", "dir": os.path.join(BASE_DIR, "Civil", "text")},
    {"name": "Criminal", "short": "Criminal", "dir": os.path.join(BASE_DIR, "Criminal", "text")},
    {"name": "Family", "short": "Family", "dir": os.path.join(BASE_DIR, "Family", "text")},
    {"name": "Peshawar High Court judgments", "short": "High Court",
     "dir": os.path.join(BASE_DIR, "Peshawar High Court judgments", "text")},
]
PALETTE = ["#2b5c8f", "#d95f02", "#7570b3", "#1b9e77"]

plt.rcParams.update({
    "font.family": "sans-serif", "font.size": 10, "axes.labelsize": 11,
    "axes.titlesize": 12, "xtick.labelsize": 9, "ytick.labelsize": 9,
    "legend.fontsize": 9, "axes.grid": True, "grid.alpha": 0.3,
})

# ---------------------------------------------------------------------------
# Word lists
# ---------------------------------------------------------------------------
STOPWORDS = {
    'i', 'me', 'my', 'myself', 'we', 'our', 'ours', 'ourselves', 'you', 'your', 'yours', 'yourself',
    'yourselves', 'he', 'him', 'his', 'himself', 'she', 'her', 'hers', 'herself', 'it', 'its', 'itself',
    'they', 'them', 'their', 'theirs', 'themselves', 'what', 'which', 'who', 'whom', 'this', 'that',
    'these', 'those', 'am', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had',
    'having', 'do', 'does', 'did', 'doing', 'a', 'an', 'the', 'and', 'but', 'if', 'or', 'because', 'as',
    'until', 'while', 'of', 'at', 'by', 'for', 'with', 'about', 'against', 'between', 'into', 'through',
    'during', 'before', 'after', 'above', 'below', 'to', 'from', 'up', 'down', 'in', 'out', 'on', 'off',
    'over', 'under', 'again', 'further', 'then', 'once', 'here', 'there', 'when', 'where', 'why', 'how',
    'all', 'any', 'both', 'each', 'few', 'more', 'most', 'other', 'some', 'such', 'no', 'nor', 'not',
    'only', 'own', 'same', 'so', 'than', 'too', 'very', 'can', 'will', 'just', 'should', 'now', 'shall',
    'may', 'would', 'could', 'must', 'also', 'said', 'upon', 'thus', 'hence', 'therefore', 'whereas',
}

NOM_EXCLUSIONS = {
    'station', 'nation', 'ration', 'portion', 'fraction', 'section', 'action', 'motion', 'condition',
    'position', 'city', 'party', 'county', 'property', 'liberty', 'faculty', 'poverty', 'security',
    'community', 'capacity', 'authority', 'witness', 'business', 'fitness', 'illness', 'darkness',
    'parent', 'monument', 'document', 'instrument', 'garment', 'moment', 'parliament', 'department',
    'apartment', 'distance', 'instance', 'substance', 'circumstance', 'importance', 'sentence',
    'silence', 'presence', 'absence', 'essence', 'science', 'patience', 'confidence', 'audience',
    'coal', 'goal', 'deal', 'meal', 'real', 'seal', 'zeal', 'appeal', 'repeal', 'signal', 'journal',
    'trial', 'evening', 'morning', 'thing', 'nothing', 'something', 'anything', 'everything',
    'during', 'king', 'ceiling', 'village', 'page', 'image', 'nature', 'future', 'picture',
}

# ---------------------------------------------------------------------------
# Regular expressions (documented in the report's methodology section)
# ---------------------------------------------------------------------------
RE_WORD_TOKEN = re.compile(r"[A-Za-z0-9]")          # a token counts as a word if it has a letter/digit
RE_CONTENT_WORD = re.compile(r"^[a-z]{3,}$")        # alphabetic word of 3+ letters (before stop-word filter)

NOM_SUFFIX_PATTERNS = [
    ("-tion/-sion", re.compile(r"^[a-z]{4,}(?:tion|sion|xion)s?$")),
    ("-ment", re.compile(r"^[a-z]{4,}ments?$")),
    ("-ance/-ence", re.compile(r"^[a-z]{4,}(?:ance|ence)s?$")),
    ("-ity", re.compile(r"^[a-z]{4,}(?:ity|ities)$")),
    ("-ness", re.compile(r"^[a-z]{4,}ness(?:es)?$")),
    ("-al", re.compile(r"^[a-z]{4,}als?$")),
    ("-ure/-age", re.compile(r"^[a-z]{4,}(?:ure|age)s?$")),
    ("-ing (nominal)", re.compile(r"^[a-z]{4,}ings?$")),
]
NOM_LABELS = [lbl for lbl, _ in NOM_SUFFIX_PATTERNS]

# Patterns applied to the POS-tagged sentence, written as "word/TAG word/TAG ..."
RE_PASSIVE = re.compile(
    r"(?<!\S)(?:be|is|am|are|was|were|been|being|got|gets|getting)/\S+ "
    r"(?:(?:\S+/RB[RS]?|not/\S+|n't/\S+) ){0,2}"
    r"\S+/VBN(?!\S)"
)
RE_REDUCED_PASSIVE = re.compile(
    r"(?<!\S)(?=(\S+)/NN\S* (\S+)/VBN (by|vide|under|in|on|before|against)/\S+(?!\S))"
)
RE_NONFINITE = re.compile(
    r"(?<!\S)(?=(\S+)/(?:VB\S*|NN\S*|JJ) to/TO (\S+)/VB(?!\S))"
)
RE_SPACE_BEFORE_PUNCT = re.compile(r"\s+([,.;:?!)\]}])")
RE_SPACE_AFTER_OPEN = re.compile(r"([(\[{])\s+")

# Clause marker lists
MULTI_SUBORDINATORS = ['provided that', 'providing that', 'even though', 'inasmuch as', 'as soon as',
                       'so long as', 'in order that', 'so that', 'in case']
SINGLE_SUBORDINATORS = {'although', 'though', 'while', 'whereas', 'because', 'since', 'as', 'if',
                        'unless', 'before', 'after', 'until', 'till', 'when', 'whenever', 'once',
                        'lest', 'where', 'wherever'}
AS_NON_CLAUSAL_NEXT = {'per', 'well', 'such', 'regards', 'to', 'compared', 'far', 'much', 'also', 'a', 'an'}
RELATIVE_MARKERS = {'who', 'whom', 'whose', 'which', 'that', 'whereby', 'wherein', 'whereof',
                    'whereunder', 'whereupon'}
COMPLEMENT_VERBS = {
    'held', 'hold', 'holds', 'observed', 'observe', 'observes', 'contended', 'contend', 'contends',
    'argued', 'argue', 'argues', 'stated', 'state', 'states', 'alleged', 'allege', 'alleges',
    'claimed', 'claim', 'claims', 'found', 'find', 'finds', 'opined', 'opine', 'ruled', 'rule',
    'decided', 'decide', 'averred', 'aver', 'avers', 'pleaded', 'plead', 'deposed', 'depose',
    'submitted', 'submit', 'submits', 'testified', 'admitted', 'admit', 'denied', 'deny', 'shows',
    'show', 'showed', 'shown', 'proved', 'prove', 'established', 'mentioned', 'reported', 'said',
    'says', 'urged', 'maintained', 'asserted', 'noted', 'concluded', 'believe', 'believed', 'means',
    'reveals', 'revealed', 'transpires', 'clear', 'evident', 'apparent', 'obvious', 'settled',
}
COMPLEMENT_NOUNS = {'fact', 'ground', 'plea', 'allegation', 'contention', 'view', 'finding', 'law',
                    'opinion', 'effect', 'conclusion', 'impression', 'stance', 'assertion', 'version'}
FINITE_TAGS = {'VBD', 'VBZ', 'VBP', 'MD'}
CLAUSE_STOP = {';', '.', ':', '?', '!'}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def ensure_nltk():
    for res, path in [('punkt', 'tokenizers/punkt'), ('punkt_tab', 'tokenizers/punkt_tab'),
                      ('averaged_perceptron_tagger', 'taggers/averaged_perceptron_tagger'),
                      ('averaged_perceptron_tagger_eng', 'taggers/averaged_perceptron_tagger_eng')]:
        try:
            nltk.data.find(path)
        except LookupError:
            nltk.download(res, download_dir=NLTK_DATA, quiet=True)


def is_word(tok):
    return bool(RE_WORD_TOKEN.search(tok))


def pos_category(tag):
    if tag.startswith('NN'):
        return 'NOUN'
    if tag.startswith('VB'):
        return 'VERB'
    if tag.startswith('JJ'):
        return 'ADJ'
    if tag.startswith('RB') or tag == 'WRB':
        return 'ADV'
    if tag in ('PRP', 'PRP$', 'WP', 'WP$'):
        return 'PRON'
    if tag in ('DT', 'PDT', 'WDT'):
        return 'DET'
    if tag == 'IN':
        return 'PREP'
    if tag == 'CC':
        return 'CONJ'
    if tag == 'CD':
        return 'NUM'
    if tag == 'MD':
        return 'MODAL'
    if tag in ('TO', 'RP', 'POS'):
        return 'PARTICLE'
    if tag in ('.', ',', ':', "''", '``', '(', ')', '$', '#', '--', ';', '?'):
        return 'PUNCT'
    return 'OTHER'


POS_ORDER = ['NOUN', 'VERB', 'PREP', 'DET', 'ADJ', 'ADV', 'PRON', 'CONJ', 'NUM', 'MODAL', 'PARTICLE']
POS_LABELS = {
    'NOUN': 'Nouns', 'VERB': 'Verbs', 'PREP': 'Prepositions', 'DET': 'Determiners/Articles',
    'ADJ': 'Adjectives', 'ADV': 'Adverbs', 'PRON': 'Pronouns', 'CONJ': 'Coordinating conjunctions',
    'NUM': 'Numbers/Dates', 'MODAL': 'Modal verbs', 'PARTICLE': 'Particles (to, possessive \'s, up...)',
}
POS_TAGS_TEXT = {
    'NOUN': 'NN, NNS, NNP, NNPS', 'VERB': 'VB, VBD, VBG, VBN, VBP, VBZ', 'PREP': 'IN',
    'DET': 'DT, PDT, WDT', 'ADJ': 'JJ, JJR, JJS', 'ADV': 'RB, RBR, RBS, WRB', 'PRON': 'PRP, PRP$, WP, WP$',
    'CONJ': 'CC', 'NUM': 'CD', 'MODAL': 'MD', 'PARTICLE': 'TO, RP, POS',
}


def tagged_string(tagged):
    """Builds 'word/TAG word/TAG ...' (lower-case words) and the start offset of every token."""
    parts, starts, pos = [], [], 0
    for w, t in tagged:
        s = f"{w.lower().replace('/', '|').replace(' ', '')}/{t}"
        starts.append(pos)
        parts.append(s)
        pos += len(s) + 1
    return " ".join(parts), starts


def char_to_token(starts, char_idx):
    return bisect.bisect_right(starts, char_idx) - 1


def clean_join(tokens):
    text = " ".join(tokens)
    text = RE_SPACE_BEFORE_PUNCT.sub(r"\1", text)
    text = RE_SPACE_AFTER_OPEN.sub(r"\1", text)
    return text.replace(" n't", "n't").replace(" 's", "'s")


def clause_span(tokens, start, max_len=25):
    out = []
    n = len(tokens)
    for j in range(start, min(n, start + max_len)):
        t = tokens[j]
        out.append(t)
        if t in (';', '.'):
            break
        if t == ',' and (j - start) >= 5 and j + 1 < n and tokens[j + 1].lower() in (
                'and', 'but', 'therefore', 'however', 'the', 'it', 'he', 'she', 'they', 'this'):
            out.pop()
            break
    return clean_join(out)


def verb_ahead(tags, tokens, i, window=8, finite_only=False, stop_at_comma=False):
    n = len(tags)
    for j in range(i + 1, min(n, i + 1 + window)):
        if tokens[j] in CLAUSE_STOP or (stop_at_comma and tokens[j] == ','):
            return False
        if finite_only:
            if tags[j] in FINITE_TAGS:
                return True
        elif tags[j].startswith('VB') or tags[j] == 'MD':
            return True
    return False


# ---------------------------------------------------------------------------
# Feature detectors (sentence level)
# ---------------------------------------------------------------------------
def detect_passives(tagged):
    """Returns list of (passive_type, phrase)."""
    tokens = [w for w, _ in tagged]
    s, starts = tagged_string(tagged)
    found = []
    for m in RE_PASSIVE.finditer(s):
        a = char_to_token(starts, m.start())
        b = char_to_token(starts, m.end() - 1)
        agentive = False
        end = b
        for k in range(b + 1, min(len(tagged), b + 5)):
            if tokens[k].lower() == 'by':
                agentive = True
                end = k
                for e in range(k + 1, min(len(tagged), k + 5)):
                    end = e
                    if tagged[e][1].startswith('NN') or tagged[e][1] == 'PRP':
                        break
                break
        phrase = clean_join(tokens[a:end + 1])
        found.append(("Agentive passive" if agentive else "Agentless passive", phrase))
    for m in RE_REDUCED_PASSIVE.finditer(s):
        a = char_to_token(starts, m.start())
        found.append(("Reduced passive", clean_join(tokens[a:a + 3])))
    return found


def detect_nominalizations(tagged):
    found = []
    for w, t in tagged:
        if t not in ('NN', 'NNS'):
            continue
        wl = w.lower()
        if len(wl) < 5 or wl in NOM_EXCLUSIONS or wl.rstrip('s') in NOM_EXCLUSIONS:
            continue
        for label, pat in NOM_SUFFIX_PATTERNS:
            if pat.match(wl):
                found.append((wl, label))
                break
    return found


def detect_clauses(tagged):
    """Returns (independent_clause_count, list_of_clause_records)."""
    tokens = [w for w, _ in tagged]
    low = [w.lower() for w in tokens]
    tags = [t for _, t in tagged]
    n = len(tokens)
    records = []
    used = set()  # token positions already used as a clause marker

    # --- Independent clauses: main clause + semicolon-joined + coordinated clauses with own subject
    independent = 1 + tokens.count(';')
    for i in range(n):
        if tags[i] == 'CC' and low[i] in ('and', 'but', 'or', 'so', 'yet'):
            saw_subject = False
            for j in range(i + 1, min(n, i + 6)):
                if tokens[j] in CLAUSE_STOP or tokens[j] == ',':
                    break
                if tags[j].startswith('NN') or tags[j] in ('PRP', 'DT', 'CD', 'EX'):
                    saw_subject = True
                elif tags[j] in FINITE_TAGS:
                    if saw_subject:
                        independent += 1
                    break

    # --- Subordinate (adverbial) clauses
    for sub in MULTI_SUBORDINATORS:
        words = sub.split()
        L = len(words)
        for i in range(n - L + 1):
            if low[i:i + L] == words and not used.intersection(range(i, i + L)):
                if verb_ahead(tags, tokens, i + L - 1, window=10):
                    used.update(range(i, i + L))
                    records.append(("Subordinate clause (adverbial)", sub, "Main clause of the sentence",
                                    clause_span(tokens, i)))
    for i in range(n):
        if i in used or low[i] not in SINGLE_SUBORDINATORS:
            continue
        if tags[i] not in ('IN', 'WRB', 'RB'):
            continue
        if low[i] == 'as' and i + 1 < n and low[i + 1] in AS_NON_CLAUSAL_NEXT:
            continue
        if low[i] == 'once' and i + 1 < n and low[i + 1] == 'again':
            continue
        # prepositional words (before/after/since/until/till/as) need a finite verb within 3 words
        finite = low[i] in ('before', 'after', 'since', 'until', 'till', 'as')
        win = 3 if finite else 8
        if verb_ahead(tags, tokens, i, window=win, finite_only=finite, stop_at_comma=True):
            used.add(i)
            records.append(("Subordinate clause (adverbial)", low[i], "Main clause of the sentence",
                            clause_span(tokens, i)))

    # --- Embedded relative & complement clauses
    for i in range(1, n):
        if i in used:
            continue
        w, prev, prev_tag = low[i], low[i - 1], tags[i - 1]
        if w == 'that' and (prev in COMPLEMENT_VERBS or prev in COMPLEMENT_NOUNS or
                            (prev_tag.startswith('VB') and prev_tag != 'VBG')):
            if verb_ahead(tags, tokens, i, window=8):
                used.add(i)
                records.append(("Embedded complement clause", f"{tokens[i - 1]} that",
                                f"Governing word: '{tokens[i - 1]}'", clause_span(tokens, i, 28)))
                continue
        if w in RELATIVE_MARKERS and prev_tag.startswith('NN'):
            if verb_ahead(tags, tokens, i, window=8):
                used.add(i)
                records.append(("Embedded relative clause", w, f"Antecedent noun: '{tokens[i - 1]}'",
                                clause_span(tokens, i)))

    # --- Embedded non-finite (to-infinitive) clauses
    s, starts = tagged_string(tagged)
    for m in RE_NONFINITE.finditer(s):
        a = char_to_token(starts, m.start())
        if a + 2 < n:
            records.append(("Embedded non-finite clause", f"to {tokens[a + 2]}",
                            f"Governing word: '{tokens[a]}'", clause_span(tokens, a + 1, 20)))
    return independent, records


CLAUSE_TYPES = ["Subordinate clause (adverbial)", "Embedded relative clause",
                "Embedded complement clause", "Embedded non-finite clause"]


# ---------------------------------------------------------------------------
# Document & aggregate analysis
# ---------------------------------------------------------------------------
def analyze_document(path, category):
    with open(path, 'r', encoding='utf-8', errors='ignore') as f:
        text = f.read().strip()
    fname = os.path.basename(path)
    sentences = [s for s in sent_tokenize(text) if s.strip()]

    words, sent_lengths = [], []
    pos_counts, penn_counts = Counter(), Counter()
    nom_words, nom_suffix = Counter(), Counter()
    passive_records, clause_records = [], []
    independent = 0

    for s_idx, sent in enumerate(sentences, 1):
        toks = word_tokenize(sent)
        if not toks:
            continue
        tagged = nltk.pos_tag(toks)
        sw = [t.lower() for t in toks if is_word(t)]
        if not sw:
            continue
        words.extend(sw)
        sent_lengths.append(len(sw))
        for _, t in tagged:
            penn_counts[t] += 1
            pos_counts[pos_category(t)] += 1
        for ptype, phrase in detect_passives(tagged):
            passive_records.append({'Category': category, 'File_Name': fname, 'Sentence_Number': s_idx,
                                    'Passive_Type': ptype, 'Passive_Phrase': phrase, 'Sentence_Text': sent})
        for wl, lbl in detect_nominalizations(tagged):
            nom_words[wl] += 1
            nom_suffix[lbl] += 1
        ind, recs = detect_clauses(tagged)
        independent += ind
        for ctype, marker, gov, span in recs:
            clause_records.append({'Category': category, 'File_Name': fname, 'Sentence_Number': s_idx,
                                   'Clause_Type': ctype, 'Clausal_Marker': marker,
                                   'Governing_or_Modified_Word': gov, 'Extracted_Clause_Span': span,
                                   'Sentence_Text': sent})
    return {
        'file': fname, 'category': category, 'words': words, 'sent_lengths': sent_lengths,
        'pos': pos_counts, 'penn': penn_counts, 'nom_words': nom_words, 'nom_suffix': nom_suffix,
        'passives': passive_records, 'clauses': clause_records, 'independent': independent,
    }


def doc_row(d):
    wc = len(d['words'])
    sc = max(1, len(d['sent_lengths']))
    ctype = Counter(r['Clause_Type'] for r in d['clauses'])
    ptype = Counter(r['Passive_Type'] for r in d['passives'])
    sub = ctype["Subordinate clause (adverbial)"]
    emb = ctype["Embedded relative clause"] + ctype["Embedded complement clause"] + ctype["Embedded non-finite clause"]
    passives = ptype["Agentive passive"] + ptype["Agentless passive"]
    total_cl = d['independent'] + sub + emb
    nom = sum(d['nom_suffix'].values())
    vocab = len(set(d['words']))
    row = {
        'Category': d['category'], 'File_Name': d['file'],
        'Word_Count': wc, 'Sentence_Count': len(d['sent_lengths']),
        'Avg_Words_Per_Sentence': round(wc / sc, 2),
        'Median_Words_Per_Sentence': float(np.median(d['sent_lengths'])) if d['sent_lengths'] else 0,
        'Max_Words_Per_Sentence': max(d['sent_lengths']) if d['sent_lengths'] else 0,
        'Unique_Words': vocab, 'TTR': round(vocab / wc, 4) if wc else 0,
        'Passive_Total': passives, 'Agentive_Passives': ptype["Agentive passive"],
        'Agentless_Passives': ptype["Agentless passive"], 'Reduced_Passives': ptype["Reduced passive"],
        'Passives_per_1000_Words': round(passives / wc * 1000, 2) if wc else 0,
        'Nominalizations_Total': nom, 'Nominalizations_per_1000_Words': round(nom / wc * 1000, 2) if wc else 0,
        'Total_Clauses': total_cl, 'Independent_Clauses': d['independent'], 'Subordinate_Clauses': sub,
        'Embedded_Clauses_Total': emb, 'Embedded_Relative': ctype["Embedded relative clause"],
        'Embedded_Complement': ctype["Embedded complement clause"],
        'Embedded_NonFinite': ctype["Embedded non-finite clause"],
        'Clauses_per_Sentence': round(total_cl / sc, 2),
    }
    for p in POS_ORDER:
        row[f'POS_{p}'] = d['pos'][p]
    for lbl in NOM_LABELS:
        row[f'Nom_{lbl}'] = d['nom_suffix'][lbl]
    return row


def aggregate(docs, name):
    words = [w for d in docs for w in d['words']]
    sl = [x for d in docs for x in d['sent_lengths']]
    wc, sc = len(words), max(1, len(sl))
    pos, penn, nomw, noms = Counter(), Counter(), Counter(), Counter()
    for d in docs:
        pos.update(d['pos']); penn.update(d['penn']); nomw.update(d['nom_words']); noms.update(d['nom_suffix'])
    passives = [r for d in docs for r in d['passives']]
    clauses = [r for d in docs for r in d['clauses']]
    ptype = Counter(r['Passive_Type'] for r in passives)
    ctype = Counter(r['Clause_Type'] for r in clauses)
    independent = sum(d['independent'] for d in docs)
    sub = ctype[CLAUSE_TYPES[0]]
    rel, comp, nonf = ctype[CLAUSE_TYPES[1]], ctype[CLAUSE_TYPES[2]], ctype[CLAUSE_TYPES[3]]
    emb = rel + comp + nonf
    total_cl = independent + sub + emb
    p_total = ptype["Agentive passive"] + ptype["Agentless passive"]
    nom_total = sum(noms.values())
    freq = Counter(words)
    content = Counter(w for w in words if RE_CONTENT_WORD.match(w) and w not in STOPWORDS)
    doc_wc = [len(d['words']) for d in docs]
    return {
        'name': name, 'files': len(docs), 'words': wc, 'sentences': len(sl),
        'avg_wps': wc / sc, 'median_wps': float(np.median(sl)), 'std_wps': float(np.std(sl)),
        'max_wps': int(max(sl)), 'min_wps': int(min(sl)),
        'vocab': len(freq), 'ttr': len(freq) / wc, 'rttr': len(freq) / math.sqrt(wc),
        'doc_mean_words': float(np.mean(doc_wc)), 'doc_min_words': int(min(doc_wc)),
        'doc_max_words': int(max(doc_wc)),
        'passives': p_total, 'agentive': ptype["Agentive passive"], 'agentless': ptype["Agentless passive"],
        'reduced': ptype["Reduced passive"], 'passive_rate': p_total / wc * 1000,
        'passive_per_sent': p_total / sc,
        'nom_total': nom_total, 'nom_rate': nom_total / wc * 1000, 'nom_suffix': noms, 'nom_words': nomw,
        'independent': independent, 'subordinate': sub, 'embedded': emb, 'relative': rel,
        'complement': comp, 'nonfinite': nonf, 'total_clauses': total_cl,
        'clause_density': total_cl / sc, 'subord_index': sub / total_cl if total_cl else 0,
        'embedded_per_sent': emb / sc, 'embedded_rate': emb / wc * 1000,
        'pos': pos, 'penn': penn, 'freq': freq, 'content': content, 'sent_lengths': sl, 'doc_wc': doc_wc,
        'passive_records': passives, 'clause_records': clauses,
    }


# ---------------------------------------------------------------------------
# Graphs
# ---------------------------------------------------------------------------
def _label_bars(ax, bars, fmt="{:,.0f}", horizontal=False):
    vals = [b.get_width() if horizontal else b.get_height() for b in bars]
    top = max(vals) if vals else 0
    for b, v in zip(bars, vals):
        if horizontal:
            ax.text(v + top * 0.01, b.get_y() + b.get_height() / 2, fmt.format(v), va='center', fontsize=8)
        else:
            ax.text(b.get_x() + b.get_width() / 2, v + top * 0.01, fmt.format(v), ha='center', va='bottom', fontsize=8)


def _save(fig, path):
    fig.tight_layout()
    fig.savefig(path, dpi=300)
    plt.close(fig)


def category_graphs(agg, out_dir, safe, color):
    paths = {}
    # 1 POS
    fig, ax = plt.subplots(figsize=(10, 5))
    vals = [agg['pos'][p] for p in POS_ORDER]
    bars = ax.bar([POS_LABELS[p].split(' (')[0].replace('Coordinating conjunctions', 'Conjunctions')
                   for p in POS_ORDER], vals, color=color, edgecolor='black', alpha=0.85)
    _label_bars(ax, bars)
    ax.set_title(f"Parts of Speech Distribution - {agg['name']}", fontweight='bold')
    ax.set_ylabel('Number of tokens')
    plt.setp(ax.get_xticklabels(), rotation=30, ha='right')
    paths['pos'] = os.path.join(out_dir, f"{safe}_pos_distribution.png"); _save(fig, paths['pos'])
    # 2 Passive breakdown
    fig, ax = plt.subplots(figsize=(7, 5))
    bars = ax.bar(['Agentless\npassive', 'Agentive\npassive (by...)', 'Reduced\npassive'],
                  [agg['agentless'], agg['agentive'], agg['reduced']],
                  color=['#2b5c8f', '#e41a1c', '#999999'], edgecolor='black', alpha=0.85, width=0.55)
    _label_bars(ax, bars)
    ax.set_title(f"Passive Voice Types - {agg['name']}", fontweight='bold'); ax.set_ylabel('Count')
    paths['passive'] = os.path.join(out_dir, f"{safe}_passive_voice.png"); _save(fig, paths['passive'])
    # 3 Nominalization suffix
    fig, ax = plt.subplots(figsize=(9, 5))
    bars = ax.barh(NOM_LABELS[::-1], [agg['nom_suffix'][l] for l in NOM_LABELS[::-1]],
                   color='#2ca02c', edgecolor='black', alpha=0.85)
    _label_bars(ax, bars, horizontal=True)
    ax.set_title(f"Nominalization by Suffix - {agg['name']}", fontweight='bold'); ax.set_xlabel('Count')
    paths['nom'] = os.path.join(out_dir, f"{safe}_nominalization_suffixes.png"); _save(fig, paths['nom'])
    # 4 Clauses
    fig, ax = plt.subplots(figsize=(9, 5))
    labels = ['Independent', 'Subordinate', 'Emb. relative', 'Emb. complement', 'Emb. non-finite']
    vals = [agg['independent'], agg['subordinate'], agg['relative'], agg['complement'], agg['nonfinite']]
    bars = ax.bar(labels, vals, color=['#4e79a7', '#f28e2b', '#e15759', '#b07aa1', '#76b7b2'],
                  edgecolor='black', alpha=0.85)
    _label_bars(ax, bars)
    ax.set_title(f"Clause Types - {agg['name']}", fontweight='bold'); ax.set_ylabel('Count')
    paths['clauses'] = os.path.join(out_dir, f"{safe}_clause_types.png"); _save(fig, paths['clauses'])
    # 5 Top words
    top = agg['content'].most_common(20)
    fig, ax = plt.subplots(figsize=(9, 6.5))
    if top:
        w, f = zip(*top)
        bars = ax.barh(list(w)[::-1], list(f)[::-1], color='#9467bd', edgecolor='black', alpha=0.85)
        _label_bars(ax, bars, horizontal=True)
    ax.set_title(f"Top 20 Content Words - {agg['name']}", fontweight='bold'); ax.set_xlabel('Frequency')
    paths['words'] = os.path.join(out_dir, f"{safe}_top_content_words.png"); _save(fig, paths['words'])
    # 6 Sentence length
    fig, ax = plt.subplots(figsize=(9, 5))
    sl = agg['sent_lengths']
    ax.hist([x for x in sl if x <= 100], bins=40, color='#17becf', edgecolor='black', alpha=0.75)
    ax.axvline(np.mean(sl), color='red', ls='--', lw=1.5, label=f"Mean: {np.mean(sl):.1f}")
    ax.axvline(np.median(sl), color='green', lw=1.5, label=f"Median: {np.median(sl):.1f}")
    ax.set_title(f"Sentence Length (words per sentence) - {agg['name']}", fontweight='bold')
    ax.set_xlabel('Words per sentence (sentences > 100 words not drawn)'); ax.set_ylabel('Number of sentences')
    ax.legend()
    paths['sentlen'] = os.path.join(out_dir, f"{safe}_sentence_length.png"); _save(fig, paths['sentlen'])
    return paths


def master_graphs(aggs, out_dir):
    names = [c['short'] for c in CATEGORIES]
    g = {}
    x = np.arange(len(aggs))

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 5))
    _label_bars(a1, a1.bar(names, [a['words'] for a in aggs], color=PALETTE, edgecolor='black'))
    a1.set_title('Overall Word Count', fontweight='bold'); a1.set_ylabel('Words')
    _label_bars(a2, a2.bar(names, [a['sentences'] for a in aggs], color=PALETTE, edgecolor='black'))
    a2.set_title('Total Sentences', fontweight='bold'); a2.set_ylabel('Sentences')
    g['totals'] = os.path.join(out_dir, "01_word_and_sentence_totals.png"); _save(fig, g['totals'])

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(14, 5.5))
    w = 0.38
    b1 = a1.bar(x - w / 2, [a['avg_wps'] for a in aggs], w, label='Mean', color='#1f77b4', edgecolor='black')
    b2 = a1.bar(x + w / 2, [a['median_wps'] for a in aggs], w, label='Median', color='#ff7f0e', edgecolor='black')
    _label_bars(a1, b1, "{:.1f}"); _label_bars(a1, b2, "{:.1f}")
    a1.set_xticks(x); a1.set_xticklabels(names); a1.legend()
    a1.set_title('Average Words per Sentence', fontweight='bold'); a1.set_ylabel('Words per sentence')
    data = [[v for v in a['sent_lengths'] if v <= 100] for a in aggs]
    try:
        bp = a2.boxplot(data, tick_labels=names, patch_artist=True, showmeans=True)
    except TypeError:
        bp = a2.boxplot(data, labels=names, patch_artist=True, showmeans=True)
    for p, c in zip(bp['boxes'], PALETTE):
        p.set_facecolor(c); p.set_alpha(0.7)
    a2.set_title('Sentence Length Distribution (<= 100 words)', fontweight='bold'); a2.set_ylabel('Words per sentence')
    g['sentlen'] = os.path.join(out_dir, "02_sentence_length.png"); _save(fig, g['sentlen'])

    fig, ax = plt.subplots(figsize=(14, 6))
    xp = np.arange(len(POS_ORDER)); bw = 0.2
    for i, a in enumerate(aggs):
        ax.bar(xp + (i - 1.5) * bw, [a['pos'][p] / a['words'] * 100 for p in POS_ORDER], bw,
               label=names[i], color=PALETTE[i], edgecolor='black')
    ax.set_xticks(xp)
    ax.set_xticklabels([POS_LABELS[p].split(' (')[0].replace('Coordinating conjunctions', 'Conjunctions')
                        for p in POS_ORDER], rotation=25, ha='right')
    ax.set_ylabel('% of all words'); ax.legend(title='Category')
    ax.set_title('Parts of Speech Distribution (% of words)', fontweight='bold')
    g['pos'] = os.path.join(out_dir, "03_pos_distribution.png"); _save(fig, g['pos'])

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(14, 5.5))
    _label_bars(a1, a1.bar(names, [a['passive_rate'] for a in aggs], color=PALETTE, edgecolor='black'), "{:.2f}")
    a1.set_title('Passive Voice per 1,000 Words', fontweight='bold'); a1.set_ylabel('Passives / 1,000 words')
    less = np.array([a['agentless'] / a['passives'] * 100 if a['passives'] else 0 for a in aggs])
    ag = 100 - less
    a2.bar(names, less, color='#2b5c8f', edgecolor='black', label='Agentless')
    a2.bar(names, ag, bottom=less, color='#e41a1c', edgecolor='black', label="Agentive ('by' phrase)")
    for i in range(len(aggs)):
        a2.text(i, less[i] / 2, f"{less[i]:.1f}%", ha='center', color='white', fontweight='bold')
        a2.text(i, less[i] + ag[i] / 2, f"{ag[i]:.1f}%", ha='center', color='white', fontweight='bold', fontsize=8)
    a2.set_ylim(0, 115); a2.legend(loc='upper right')
    a2.set_title('Agentless vs Agentive Passives (%)', fontweight='bold')
    g['passive'] = os.path.join(out_dir, "04_passive_voice.png"); _save(fig, g['passive'])

    fig, ax = plt.subplots(figsize=(14, 6))
    xn = np.arange(len(NOM_LABELS))
    for i, a in enumerate(aggs):
        ax.bar(xn + (i - 1.5) * bw, [a['nom_suffix'][l] / a['words'] * 1000 for l in NOM_LABELS], bw,
               label=names[i], color=PALETTE[i], edgecolor='black')
    ax.set_xticks(xn); ax.set_xticklabels(NOM_LABELS)
    ax.set_ylabel('Per 1,000 words'); ax.legend(title='Category')
    ax.set_title('Nominalization Suffixes per 1,000 Words', fontweight='bold')
    g['nom'] = os.path.join(out_dir, "05_nominalization.png"); _save(fig, g['nom'])

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(14, 5.5))
    _label_bars(a1, a1.bar(names, [a['clause_density'] for a in aggs], color=PALETTE, edgecolor='black'), "{:.2f}")
    a1.set_title('Clauses per Sentence', fontweight='bold'); a1.set_ylabel('Mean clauses / sentence')
    bw3 = 0.27
    for k, (key, lbl, col) in enumerate([('subordinate', 'Subordinate', '#f28e2b'),
                                         ('relative', 'Emb. relative', '#386cb0'),
                                         ('complement', 'Emb. complement', '#f0027f')]):
        a2.bar(x + (k - 1) * bw3, [a[key] / a['words'] * 1000 for a in aggs], bw3, label=lbl, color=col, edgecolor='black')
    a2.set_xticks(x); a2.set_xticklabels(names); a2.legend()
    a2.set_title('Subordinate & Embedded Clauses per 1,000 Words', fontweight='bold'); a2.set_ylabel('Per 1,000 words')
    g['clauses'] = os.path.join(out_dir, "06_clauses.png"); _save(fig, g['clauses'])

    fig, ax = plt.subplots(figsize=(11, 5.5))
    bottoms = np.zeros(len(aggs))
    for key, lbl, col in [('relative', 'Relative', '#386cb0'), ('complement', 'Complement', '#f0027f'),
                          ('nonfinite', 'Non-finite (to + verb)', '#bf5b17')]:
        vals = np.array([a[key] for a in aggs], dtype=float)
        ax.bar(names, vals, bottom=bottoms, label=lbl, color=col, edgecolor='black')
        bottoms += vals
    for i, v in enumerate(bottoms):
        ax.text(i, v * 1.01, f"{int(v):,}", ha='center', va='bottom', fontweight='bold')
    ax.set_ylabel('Count'); ax.legend(); ax.set_title('Embedded Clauses by Type', fontweight='bold')
    g['embedded'] = os.path.join(out_dir, "07_embedded_clauses.png"); _save(fig, g['embedded'])

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 5))
    _label_bars(a1, a1.bar(names, [a['vocab'] for a in aggs], color=PALETTE, edgecolor='black'))
    a1.set_title('Vocabulary Size (unique words)', fontweight='bold')
    _label_bars(a2, a2.bar(names, [a['rttr'] for a in aggs], color=PALETTE, edgecolor='black'), "{:.2f}")
    a2.set_title('Root Type-Token Ratio', fontweight='bold')
    g['lexical'] = os.path.join(out_dir, "08_lexical_richness.png"); _save(fig, g['lexical'])

    fig, axes = plt.subplots(2, 2, figsize=(15, 10))
    for i, (a, axx) in enumerate(zip(aggs, axes.flatten())):
        top = a['content'].most_common(10)
        if top:
            w_, f_ = zip(*top)
            bars = axx.barh(list(w_)[::-1], list(f_)[::-1], color=PALETTE[i], edgecolor='black')
            _label_bars(axx, bars, horizontal=True)
        axx.set_title(f"{names[i]} - Top 10 Content Words", fontweight='bold')
    g['words'] = os.path.join(out_dir, "09_top_words_by_category.png"); _save(fig, g['words'])

    fig, ax = plt.subplots(figsize=(10, 5.5))
    try:
        bp = ax.boxplot([a['doc_wc'] for a in aggs], tick_labels=names, patch_artist=True, showmeans=True)
    except TypeError:
        bp = ax.boxplot([a['doc_wc'] for a in aggs], labels=names, patch_artist=True, showmeans=True)
    for p, c in zip(bp['boxes'], PALETTE):
        p.set_facecolor(c); p.set_alpha(0.7)
    ax.set_ylabel('Words per judgment'); ax.set_title('Judgment Length (word count per file)', fontweight='bold')
    g['doclen'] = os.path.join(out_dir, "10_judgment_length.png"); _save(fig, g['doclen'])

    labels_r = ['Words / sentence', 'Passives / 1k', 'Nominalizations / 1k', 'Clauses / sentence',
                'Embedded / 1k', 'Root TTR']
    raw = np.array([[a['avg_wps'], a['passive_rate'], a['nom_rate'], a['clause_density'],
                     a['embedded_rate'], a['rttr']] for a in aggs])
    norm = raw / raw.max(axis=0) * 100
    ang = np.linspace(0, 2 * np.pi, len(labels_r), endpoint=False).tolist(); ang += ang[:1]
    fig, ax = plt.subplots(figsize=(8, 8), subplot_kw=dict(polar=True))
    for i in range(len(aggs)):
        v = norm[i].tolist(); v += v[:1]
        ax.plot(ang, v, color=PALETTE[i], lw=2, label=names[i]); ax.fill(ang, v, color=PALETTE[i], alpha=0.12)
    ax.set_theta_offset(np.pi / 2); ax.set_theta_direction(-1)
    ax.set_thetagrids(np.degrees(ang[:-1]), labels_r); ax.set_ylim(0, 110)
    ax.set_title('Style Profile (each axis scaled to highest category = 100)', y=1.08, fontweight='bold')
    ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.1))
    g['radar'] = os.path.join(out_dir, "11_style_profile_radar.png"); _save(fig, g['radar'])
    return g


# ---------------------------------------------------------------------------
# File exports
# ---------------------------------------------------------------------------
def write_table(df, path_no_ext, excel=True):
    df.to_csv(path_no_ext + ".csv", index=False, encoding='utf-8-sig')
    if excel:
        # Excel cells are limited to 32,767 characters
        df2 = df.copy()
        for c in df2.columns:
            if df2[c].dtype == object or pd.api.types.is_string_dtype(df2[c]):
                df2[c] = df2[c].astype(str).str.slice(0, 32000)
        df2.to_excel(path_no_ext + ".xlsx", index=False)


def export_group(agg, docs, out_dir, safe):
    os.makedirs(out_dir, exist_ok=True)
    write_table(pd.DataFrame([doc_row(d) for d in docs]), os.path.join(out_dir, f"{safe}_Per_File_Stats"))
    clause_cols = ['Category', 'File_Name', 'Sentence_Number', 'Clause_Type', 'Clausal_Marker',
                   'Governing_or_Modified_Word', 'Extracted_Clause_Span', 'Sentence_Text']
    dfc = pd.DataFrame(agg['clause_records'], columns=clause_cols)
    dfc.insert(0, 'Clause_ID', range(1, len(dfc) + 1))
    write_table(dfc, os.path.join(out_dir, f"{safe}_Extracted_Clauses_Detail"))
    dfp = pd.DataFrame(agg['passive_records'], columns=['Category', 'File_Name', 'Sentence_Number',
                                                        'Passive_Type', 'Passive_Phrase', 'Sentence_Text'])
    dfp.insert(0, 'Passive_ID', range(1, len(dfp) + 1))
    write_table(dfp, os.path.join(out_dir, f"{safe}_Passive_Voice_Detail"))
    tot = agg['words']
    pd.DataFrame([(w, c, round(c / tot * 1000, 3)) for w, c in agg['freq'].most_common()],
                 columns=['Word', 'Frequency', 'Per_1000_Words']).to_csv(
        os.path.join(out_dir, f"{safe}_Word_Frequency_All_Words.csv"), index=False, encoding='utf-8-sig')
    pd.DataFrame([(w, c, round(c / tot * 1000, 3)) for w, c in agg['content'].most_common(300)],
                 columns=['Word', 'Frequency', 'Per_1000_Words']).to_csv(
        os.path.join(out_dir, f"{safe}_Top_Content_Words.csv"), index=False, encoding='utf-8-sig')
    pd.DataFrame(agg['nom_words'].most_common(300), columns=['Nominalized_Word', 'Frequency']).to_csv(
        os.path.join(out_dir, f"{safe}_Top_Nominalizations.csv"), index=False, encoding='utf-8-sig')
    pd.DataFrame([(t, c, round(c / tot * 100, 3)) for t, c in agg['penn'].most_common()],
                 columns=['Penn_Treebank_Tag', 'Count', 'Percent_of_Words']).to_csv(
        os.path.join(out_dir, f"{safe}_POS_Penn_Tags.csv"), index=False, encoding='utf-8-sig')


# ---------------------------------------------------------------------------
# Report text
# ---------------------------------------------------------------------------
def fmt(n, d=2):
    return f"{n:,.{d}f}" if isinstance(n, float) else f"{n:,}"


def pct(a, b):
    return f"{(a / b * 100 if b else 0):.1f}%"


def rank_text(aggs, key, higher="highest", unit="", d=2):
    order = sorted(aggs, key=lambda a: a[key], reverse=True)
    return (f"{order[0]['name']} has the {higher} value ({order[0][key]:,.{d}f}{unit}) and "
            f"{order[-1]['name']} the lowest ({order[-1][key]:,.{d}f}{unit})")


def pick_example(records, key='Clause_Type', value=None, min_w=10, max_w=30):
    cands = [r for r in records if (value is None or r[key] == value)]
    good = [r for r in cands if min_w <= len(r['Sentence_Text'].split()) <= max_w
            and not re.search(r"[|\n_]", r['Sentence_Text'])
            and sum(ch.isupper() for ch in r['Sentence_Text']) < 0.15 * len(r['Sentence_Text'])]
    pool = good or cands
    if not pool:
        return None
    rnd = random.Random(7)
    return rnd.choice(pool)


def md_image(path, caption, rel_from):
    rel = os.path.relpath(path, rel_from).replace('\\', '/')
    return f"![{caption}]({rel})"


def overview_table(aggs, corpus):
    cols = aggs + [corpus]
    head = "| Measure | " + " | ".join(c['name'] if c is not corpus else '**All 200 judgments**' for c in cols) + " |"
    sep = "| :--- | " + " | ".join(":---" for _ in cols) + " |"
    rows = [
        ("Judgments analysed", 'files', 0), ("Overall word count", 'words', 0), ("Sentences", 'sentences', 0),
        ("Average words per sentence", 'avg_wps', 2), ("Median words per sentence", 'median_wps', 1),
        ("Longest sentence (words)", 'max_wps', 0), ("Average words per judgment", 'doc_mean_words', 1),
        ("Vocabulary (unique words)", 'vocab', 0), ("Type-token ratio", 'ttr', 4), ("Root type-token ratio", 'rttr', 2),
        ("Passive voice (total)", 'passives', 0), ("Passives per 1,000 words", 'passive_rate', 2),
        ("Nominalizations (total)", 'nom_total', 0), ("Nominalizations per 1,000 words", 'nom_rate', 2),
        ("Total clauses", 'total_clauses', 0), ("Independent clauses", 'independent', 0),
        ("Subordinate clauses", 'subordinate', 0), ("Embedded clauses (total)", 'embedded', 0),
        ("Embedded relative clauses", 'relative', 0), ("Embedded complement clauses", 'complement', 0),
        ("Embedded non-finite clauses", 'nonfinite', 0), ("Clauses per sentence", 'clause_density', 2),
        ("Subordination index", 'subord_index', 4),
    ]
    lines = [head, sep]
    for label, key, d in rows:
        vals = []
        for c in cols:
            v = c[key]
            vals.append(f"{v:,.{d}f}" if d else f"{int(v):,}")
        lines.append(f"| {label} | " + " | ".join(vals) + " |")
    return "\n".join(lines)


def build_methodology(corpus_sizes):
    sizes = ", ".join(f"{n} ({avail} files available)" for n, avail in corpus_sizes)
    return f"""## 2. Methodology

### 2.1 Data and sampling
The data are court judgments in four folders: **Civil**, **Criminal**, **Family** and **Peshawar High Court judgments**. Each folder already has a plain-text (`.txt`) version of every judgment, converted from the original PDF. We used these text files.

We took **{SAMPLE_SIZE} judgments from each folder**, so **{SAMPLE_SIZE * 4} judgments** in total. Folder sizes: {sizes}. The files were chosen at random with a fixed random seed ({RANDOM_SEED}), so the same sample comes out every time the analysis is run. The full list of selected files is in `Sample_Selection_List.csv`.

### 2.2 Libraries used
The analysis was written in **Python 3.11** and used the following libraries:

| Library | What it is | How we used it |
| :--- | :--- | :--- |
| **NLTK (Natural Language Toolkit)** | A widely used Python library for processing human language. | (1) The *Punkt* sentence tokenizer split each judgment into sentences. (2) The *Treebank word tokenizer* split each sentence into words and punctuation marks. (3) The *Averaged Perceptron tagger* gave every word a part-of-speech tag from the Penn Treebank tag set (for example NN = noun, VBD = past-tense verb, VBN = past participle). |
| **re (Regular Expressions)** | Python's built-in module for searching text with patterns. | Used to decide which tokens are words, to find nominalization suffixes, to detect passive voice, reduced passives and to-infinitive clauses in the tagged text, and to tidy the extracted clause text. |
| **collections (Counter)** | Built-in Python tool for counting items. | Counted word frequencies, part-of-speech tags, suffix types and clause types. |
| **random** | Built-in Python module for random selection. | Selected the 50 judgments per folder with a fixed seed, so the sample can be reproduced. |
| **pandas** | A library for working with tables of data. | Built the per-file and per-category tables and saved them as CSV and Excel files. |
| **NumPy** | A library for numerical calculations. | Calculated averages, medians and standard deviations (for example, of sentence length). |
| **Matplotlib** | A library for drawing charts. | Drew all bar charts, histograms, box plots and the radar chart (saved at 300 dpi). |
| **openpyxl** | A library for writing Excel files. | Used by pandas to save the `.xlsx` workbooks. |
| **python-docx** | A library for creating Word documents. | Produced the Word version of this report. |

### 2.3 Step-by-step procedure
1. **Read the text.** Each selected `.txt` file was opened and read.
2. **Split into sentences.** NLTK's Punkt tokenizer divided the text into sentences.
3. **Split into words.** Each sentence was split into tokens. A token counts as a **word** only if it contains at least one letter or digit, so punctuation marks are not counted as words.
4. **Tag parts of speech.** Every token was given a Penn Treebank part-of-speech tag, and the tags were grouped into the main word classes (nouns, verbs, adjectives and so on).
5. **Detect the grammatical features.** Regular expressions and simple pattern rules (Section 2.5) were applied to each tagged sentence to find passive voice, nominalizations, clauses and embedded clauses. Every detected clause and passive was saved together with the file name, sentence number and full sentence text.
6. **Count and normalise.** Results were added up for each file, each category and all 200 judgments together. Because the categories differ in size, counts were also expressed **per 1,000 words** so the categories can be compared fairly.
7. **Make tables, graphs and reports.** The results were saved as CSV/Excel tables, graphs and this report.

### 2.4 Regular expressions used
For the passive and infinitive patterns, each sentence was first written as a sequence of `word/TAG` pairs, for example `the/DT suit/NN was/VBD dismissed/VBN by/IN the/DT court/NN`. The regular expressions were then matched against this sequence.

1. **Word token**: `[A-Za-z0-9]`. A token is a word if it contains at least one letter or number.
2. **Content word**: `^[a-z]{{3,}}$`. Used for the frequency lists: a purely alphabetic word of three or more letters that is not a common function word (stop word such as *the, of, and, is*).
3. **Passive voice**: `(be|is|am|are|was|were|been|being|got|gets|getting)/TAG (adverb or not){{0,2}} word/VBN`. A form of *be* (or *get*), optionally followed by up to two adverbs or *not*, followed by a past participle (VBN). Example: *was dismissed*, *has been duly served*.
4. **Agent check**: if the word *by* appears within four words after the participle, the passive is **agentive** (*filed by the plaintiff*); otherwise it is **agentless** (*the suit was decreed*).
5. **Reduced passive**: `word/NN word/VBN (by|vide|under|in|on|before|against)/TAG`. A noun directly followed by a past participle and a preposition, without *be*. Example: *the order passed by the trial court*.
6. **Non-finite (to-infinitive) clause**: `word/(VB*|NN*|JJ) to/TO word/VB`. *to* plus a base verb, following a verb, noun or adjective. Example: *failed to produce*, *directed to deposit*.
7. **Nominalization suffixes** (applied to words tagged as common nouns NN/NNS):
   - `-tion/-sion`: `^[a-z]{{4,}}(tion|sion|xion)s?$` (*declaration, decision*)
   - `-ment`: `^[a-z]{{4,}}ments?$` (*judgment, statement*)
   - `-ance/-ence`: `^[a-z]{{4,}}(ance|ence)s?$` (*maintenance, evidence*)
   - `-ity`: `^[a-z]{{4,}}(ity|ities)$` (*validity, liability*)
   - `-ness`: `^[a-z]{{4,}}ness(es)?$` (*correctness*)
   - `-al`: `^[a-z]{{4,}}als?$` (*dismissal, acquittal*)
   - `-ure/-age`: `^[a-z]{{4,}}(ure|age)s?$` (*failure, marriage*)
   - `-ing (nominal)`: `^[a-z]{{4,}}ings?$` (*hearing, proceedings*). Only counted when the tagger marks the word as a noun.

   A short exclusion list removes common nouns that only look derived (for example *section, station, property, document, witness, sentence*).
8. **Text clean-up**: `\\s+([,.;:?!)\\]}}])` and `([(\\[{{])\\s+` remove extra spaces around punctuation in the extracted clause text.

### 2.5 How each feature was identified
- **Parts of speech**: Penn Treebank tags from NLTK, grouped into nouns, verbs, prepositions, determiners, adjectives, adverbs, pronouns, conjunctions, numbers, modal verbs and particles.
- **Passive voice**: regular expressions 3 to 5 above.
- **Nominalization**: regular expression 7 applied to nouns.
- **Independent clauses**: every sentence has one main clause. One more was counted for every semicolon, and for every coordinating conjunction (*and, but, or, so, yet*) that is followed by its own subject (noun, pronoun or determiner) and a finite verb, e.g. *... and the suit was dismissed*.
- **Subordinate (adverbial) clauses**: a subordinating conjunction followed by a verb in the same clause, i.e. before the next punctuation mark. Markers: *although, though, while, whereas, because, since, as, if, unless, before, after, until, till, when, whenever, once, lest, where, wherever, provided that, even though, inasmuch as, as soon as, so long as, so that, in order that, in case*. Words that can also be prepositions (*before, after, since, until, till, as*) were counted only when a finite verb follows within three words, so *before the court* is not counted as a clause. *As per, as well, as such* were excluded.
- **Embedded relative clauses**: a relative word (*who, whom, whose, which, that, whereby, wherein, whereof, whereunder, whereupon*) directly after a noun and followed by a verb, e.g. *the property **which was purchased** ...*.
- **Embedded complement clauses**: *that* after a reporting or thinking verb (*held, observed, contended, stated, deposed, ...*), after any verb, or after nouns such as *fact, ground, plea, view, law*, followed by a verb, e.g. *the court observed **that the evidence was insufficient***.
- **Embedded non-finite clauses**: regular expression 6.
- **Total clauses** = independent + subordinate + embedded clauses.
- Each marker word is used only once, so one word is never counted as two different clause types.

### 2.6 Measures and formulas
- **Overall word count** = number of word tokens.
- **Average words per sentence** = total words / total sentences.
- **Rate per 1,000 words** = (count / total words) x 1,000.
- **Type-token ratio (TTR)** = unique words / total words.
- **Root type-token ratio (RTTR)** = unique words / square root of total words. RTTR is less affected by text length than TTR.
- **Clauses per sentence** = total clauses / total sentences.
- **Subordination index** = subordinate clauses / total clauses.

### 2.7 Notes on accuracy
The features were found automatically with a statistical tagger and pattern rules, not by full syntactic parsing or manual annotation. Some text was converted from scanned PDFs and contains OCR errors, which can lead to occasional tagging mistakes. All results should therefore be read as close estimates. Every detected clause and passive is listed with its full sentence in the CSV/Excel files so that individual cases can be checked by hand.
"""


def build_feature_sections(aggs, corpus, gpaths, base):
    C = corpus
    names = [a['name'] for a in aggs]
    s = []
    # ---- 3.1 Word count & sentence length
    s.append(f"""## 3. Results

### 3.1 Overall word count and words per sentence
**Word count** is the total number of words in the texts. **Average words per sentence** shows how long the sentences are on average; long sentences are typical of formal legal writing.

The 200 judgments contain **{C['words']:,} words** in **{C['sentences']:,} sentences**. On average a sentence has **{C['avg_wps']:.2f} words** (median {C['median_wps']:.1f}) and a judgment has **{C['doc_mean_words']:,.0f} words**. The longest sentence has **{C['max_wps']:,} words**.

| Category | Words | Sentences | Avg. words / sentence | Median | Std. dev. | Longest sentence | Avg. words / judgment |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
""")
    for a in aggs + [C]:
        nm = a['name'] if a is not C else '**All 200 judgments**'
        s.append(f"| {nm} | {a['words']:,} | {a['sentences']:,} | {a['avg_wps']:.2f} | {a['median_wps']:.1f} | "
                 f"{a['std_wps']:.2f} | {a['max_wps']:,} | {a['doc_mean_words']:,.0f} |\n")
    s.append(f"""
**Finding:** for average sentence length, {rank_text(aggs, 'avg_wps', unit=' words')}. For overall size, {rank_text(aggs, 'words', 'largest word count', d=0)}.

{md_image(gpaths['totals'], 'Figure 1. Overall word count and number of sentences per category', base)}

{md_image(gpaths['sentlen'], 'Figure 2. Average words per sentence and sentence-length distribution', base)}

{md_image(gpaths['doclen'], 'Figure 3. Length of judgments (words per file)', base)}

### 3.2 Parts of speech
**Parts of speech** are the grammatical classes of words: nouns name things (*court, plaintiff*), verbs express actions or states (*filed, is*), adjectives describe nouns (*learned, impugned*), adverbs modify verbs or adjectives (*duly, wrongly*), prepositions show relations (*of, in, by*), determiners introduce nouns (*the, this*), pronouns replace nouns (*he, it*), conjunctions join words or clauses (*and, but*) and modal verbs express obligation or possibility (*shall, may, must*).

| Part of speech | Penn tags | """ + " | ".join(f"{n} (% of words)" for n in names) + " | All 200 (count) | All 200 (%) |\n")
    s.append("| :--- | :--- | " + " | ".join(":---" for _ in names) + " | :--- | :--- |\n")
    for p in POS_ORDER:
        s.append(f"| **{POS_LABELS[p]}** | {POS_TAGS_TEXT[p]} | " +
                 " | ".join(f"{a['pos'][p]:,} ({a['pos'][p] / a['words'] * 100:.2f}%)" for a in aggs) +
                 f" | {C['pos'][p]:,} | {C['pos'][p] / C['words'] * 100:.2f}% |\n")
    noun_p = C['pos']['NOUN'] / C['words'] * 100
    prep_p = C['pos']['PREP'] / C['words'] * 100
    verb_p = C['pos']['VERB'] / C['words'] * 100
    top3 = sorted(POS_ORDER, key=lambda p: C['pos'][p], reverse=True)[:3]
    t3 = [(POS_LABELS[p].split(' (')[0].lower(), C['pos'][p] / C['words'] * 100) for p in top3]
    modal_rank = sorted(aggs, key=lambda a: a['pos']['MODAL'] / a['words'], reverse=True)
    s.append(f"""
*Percentages are calculated against the number of words; punctuation tokens are tagged but not counted as words.*

**Finding:** the three largest word classes are {t3[0][0]} (**{t3[0][1]:.2f}%** of all words), {t3[1][0]} (**{t3[1][1]:.2f}%**) and {t3[2][0]} (**{t3[2][1]:.2f}%**). Nouns and prepositions together make up **{noun_p + prep_p:.2f}%** of all words. Such a high share of nouns and prepositions usually points to a dense, information-heavy style, which is typical of legal texts. Modal verbs are most frequent in **{modal_rank[0]['name']}** ({modal_rank[0]['pos']['MODAL'] / modal_rank[0]['words'] * 100:.2f}% of words) and least frequent in **{modal_rank[-1]['name']}** ({modal_rank[-1]['pos']['MODAL'] / modal_rank[-1]['words'] * 100:.2f}%).

{md_image(gpaths['pos'], 'Figure 4. Parts of speech in each category (% of words)', base)}
""")
    # ---- 3.3 Passive
    ex_less = pick_example(C['passive_records'], 'Passive_Type', 'Agentless passive')
    ex_ag = pick_example(C['passive_records'], 'Passive_Type', 'Agentive passive')
    ex_red = pick_example(C['passive_records'], 'Passive_Type', 'Reduced passive')
    s.append(f"""
### 3.3 Passive voice
In the **passive voice** the receiver of the action becomes the subject (*the suit **was dismissed***) instead of the doer (*the court dismissed the suit*). An **agentless** passive leaves out the doer; an **agentive** passive names it with *by* (*the order **was passed by** the trial court*). A **reduced passive** is a past participle placed straight after a noun without *be* (*the order **passed by** the court*).

Examples from the sample:
""")
    for lbl, ex in [("Agentless passive", ex_less), ("Agentive passive", ex_ag), ("Reduced passive", ex_red)]:
        if ex:
            s.append(f"- **{lbl}**: *\"{ex['Passive_Phrase']}\"*. Sentence: \"{ex['Sentence_Text']}\" ({ex['Category']}, `{ex['File_Name']}`)\n")
    s.append("""
| Category | Passives (total) | Per 1,000 words | Per sentence | Agentless | Agentive | Reduced passives |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
""")
    for a in aggs + [C]:
        nm = a['name'] if a is not C else '**All 200 judgments**'
        s.append(f"| {nm} | {a['passives']:,} | {a['passive_rate']:.2f} | {a['passive_per_sent']:.2f} | "
                 f"{a['agentless']:,} ({pct(a['agentless'], a['passives'])}) | {a['agentive']:,} ({pct(a['agentive'], a['passives'])}) | {a['reduced']:,} |\n")
    s.append(f"""
*Total passives = agentless + agentive. Reduced passives are counted separately.*

**Finding:** there are **{C['passive_rate']:.2f} passives per 1,000 words** across the 200 judgments; {rank_text(aggs, 'passive_rate', unit=' per 1,000 words')}. **{pct(C['agentless'], C['passives'])}** of all passives are agentless, so judgments usually report what was done (*was filed, was recorded, is dismissed*) without saying who did it. This keeps the writing impersonal and focused on the legal outcome.

{md_image(gpaths['passive'], 'Figure 5. Passive voice per 1,000 words and share of agentless vs agentive passives', base)}
""")
    # ---- 3.4 Nominalization
    s.append(f"""
### 3.4 Nominalization
**Nominalization** turns a verb or adjective into a noun, usually by adding a suffix: *decide becomes decision*, *judge becomes judgment*, *maintain becomes maintenance*, *dismiss becomes dismissal*. It packs a whole action into one noun phrase, which makes the text denser and more abstract (*the dismissal of the suit* rather than *the court dismissed the suit*).

| Suffix | """ + " | ".join(names) + " | All 200 | % of all nominalizations |\n")
    s.append("| :--- | " + " | ".join(":---" for _ in names) + " | :--- | :--- |\n")
    for l in NOM_LABELS:
        s.append(f"| `{l}` | " + " | ".join(f"{a['nom_suffix'][l]:,}" for a in aggs) +
                 f" | {C['nom_suffix'][l]:,} | {pct(C['nom_suffix'][l], C['nom_total'])} |\n")
    s.append("| **Total** | " + " | ".join(f"**{a['nom_total']:,}**" for a in aggs) + f" | **{C['nom_total']:,}** | 100% |\n")
    s.append("| **Per 1,000 words** | " + " | ".join(f"{a['nom_rate']:.2f}" for a in aggs) + f" | {C['nom_rate']:.2f} | |\n")
    top_suffix = max(NOM_LABELS, key=lambda l: C['nom_suffix'][l])
    s.append(f"""
**Most frequent nominalized words (all 200 judgments):** """ +
             ", ".join(f"*{w}* ({c:,})" for w, c in C['nom_words'].most_common(20)) + f"""

**Finding:** {C['nom_total']:,} nominalizations were found (**{C['nom_rate']:.2f} per 1,000 words**). The most common suffix is **{top_suffix}** ({pct(C['nom_suffix'][top_suffix], C['nom_total'])} of all nominalizations). By category, {rank_text(aggs, 'nom_rate', unit=' per 1,000 words')}.

{md_image(gpaths['nom'], 'Figure 6. Nominalization suffixes per 1,000 words', base)}
""")
    # ---- 3.5 Clauses
    ex_sub = pick_example(C['clause_records'], value=CLAUSE_TYPES[0])
    s.append(f"""
### 3.5 Clauses
A **clause** is a group of words with its own verb. An **independent (main) clause** can stand alone as a sentence (*The suit is dismissed.*). A **subordinate clause** depends on a main clause and starts with a subordinating conjunction such as *because, if, when, although, since*. It adds information about time, cause, condition or contrast (*the suit is dismissed **because the plaintiff failed to prove his case***).
""")
    if ex_sub:
        s.append(f"\nExample from the sample (subordinate clause, marker *{ex_sub['Clausal_Marker']}*): *\"{ex_sub['Extracted_Clause_Span']}\"*. Sentence: \"{ex_sub['Sentence_Text']}\" ({ex_sub['Category']}, `{ex_sub['File_Name']}`)\n")
    s.append("""
| Category | Total clauses | Independent | Subordinate | Embedded | Clauses per sentence | Subordinate per 1,000 words | Subordination index |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
""")
    for a in aggs + [C]:
        nm = a['name'] if a is not C else '**All 200 judgments**'
        s.append(f"| {nm} | {a['total_clauses']:,} | {a['independent']:,} | {a['subordinate']:,} | {a['embedded']:,} | "
                 f"{a['clause_density']:.2f} | {a['subordinate'] / a['words'] * 1000:.2f} | {a['subord_index']:.4f} |\n")
    sub_markers = Counter(r['Clausal_Marker'] for r in C['clause_records'] if r['Clause_Type'] == CLAUSE_TYPES[0])
    s.append(f"""
**Most frequent subordinating conjunctions:** """ + ", ".join(f"*{m}* ({c:,})" for m, c in sub_markers.most_common(10)) + f"""

**Finding:** sentences contain on average **{C['clause_density']:.2f} clauses**. {rank_text(aggs, 'clause_density', unit=' clauses per sentence')}. For the subordination index (share of subordinate clauses among all clauses), {rank_text(aggs, 'subord_index', d=4)}.

{md_image(gpaths['clauses'], 'Figure 7. Clauses per sentence and subordinate/embedded clauses per 1,000 words', base)}
""")
    # ---- 3.6 Embedded
    s.append("""
### 3.6 Embedded clauses
An **embedded clause** sits *inside* another phrase or clause and acts as a part of it:
- A **relative clause** describes a noun and starts with *who, which, that, whereby*, and so on (*the property **which was purchased by the plaintiff***).
- A **complement clause** completes a verb or noun, usually starting with *that* (*the court held **that the suit was time-barred***).
- A **non-finite clause** has a verb without tense, usually *to* + verb (*the defendant failed **to produce any evidence***).

Examples from the sample:
""")
    for ct in CLAUSE_TYPES[1:]:
        ex = pick_example(C['clause_records'], value=ct)
        if ex:
            s.append(f"- **{ct}** ({ex['Governing_or_Modified_Word']}): *\"{ex['Extracted_Clause_Span']}\"*. Sentence: \"{ex['Sentence_Text']}\" ({ex['Category']}, `{ex['File_Name']}`)\n")
    s.append("""
| Category | Embedded total | Relative | Complement | Non-finite | Embedded per sentence | Embedded per 1,000 words |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
""")
    for a in aggs + [C]:
        nm = a['name'] if a is not C else '**All 200 judgments**'
        s.append(f"| {nm} | {a['embedded']:,} | {a['relative']:,} ({pct(a['relative'], a['embedded'])}) | "
                 f"{a['complement']:,} ({pct(a['complement'], a['embedded'])}) | {a['nonfinite']:,} ({pct(a['nonfinite'], a['embedded'])}) | "
                 f"{a['embedded_per_sent']:.2f} | {a['embedded_rate']:.2f} |\n")
    gov = Counter(r['Clausal_Marker'] for r in C['clause_records'] if r['Clause_Type'] == CLAUSE_TYPES[2])
    rel_m = Counter(r['Clausal_Marker'] for r in C['clause_records'] if r['Clause_Type'] == CLAUSE_TYPES[1])
    inf = Counter(r['Clausal_Marker'] for r in C['clause_records'] if r['Clause_Type'] == CLAUSE_TYPES[3])
    biggest = max([('relative', C['relative']), ('complement', C['complement']), ('non-finite', C['nonfinite'])], key=lambda t: t[1])
    s.append(f"""
- **Most frequent relative markers:** """ + ", ".join(f"*{m}* ({c:,})" for m, c in rel_m.most_common(8)) + """
- **Most frequent complement patterns:** """ + ", ".join(f"*{m}* ({c:,})" for m, c in gov.most_common(10)) + """
- **Most frequent infinitives:** """ + ", ".join(f"*{m}* ({c:,})" for m, c in inf.most_common(10)) + f"""

**Finding:** {C['embedded']:,} embedded clauses were found (**{C['embedded_rate']:.2f} per 1,000 words**). The most common type is the **{biggest[0]}** clause ({pct(biggest[1], C['embedded'])}). For embedded clauses per 1,000 words, {rank_text(aggs, 'embedded_rate')}. The full text of every subordinate and embedded clause, with its file name and sentence, is in the `Extracted_Clauses_Detail` files.

{md_image(gpaths['embedded'], 'Figure 8. Embedded clauses by type', base)}
""")
    # ---- 3.7 Word frequency
    s.append(f"""
### 3.7 Word frequency and vocabulary
**Word frequency** shows which words are used most. Very common grammatical words (*the, of, and, to*) were counted too, but the list of **content words** excludes them so the typical legal vocabulary of each category stands out. **Vocabulary size** is the number of different words. The **type-token ratio** shows how varied the vocabulary is.

| Rank | """ + " | ".join(names) + " | All 200 judgments |\n")
    s.append("| :--- | " + " | ".join(":---" for _ in names) + " | :--- |\n")
    tops = [a['content'].most_common(25) for a in aggs] + [C['content'].most_common(25)]
    for i in range(25):
        cells = []
        for t in tops:
            cells.append(f"{t[i][0]} ({t[i][1]:,})" if i < len(t) else "")
        s.append(f"| {i + 1} | " + " | ".join(cells) + " |\n")
    s.append("\n**Most frequent words overall (including grammatical words):** " +
             ", ".join(f"*{w}* ({c:,})" for w, c in C['freq'].most_common(15)) + "\n")
    s.append("""
| Category | Vocabulary (unique words) | Type-token ratio | Root type-token ratio |
| :--- | :--- | :--- | :--- |
""")
    for a in aggs + [C]:
        nm = a['name'] if a is not C else '**All 200 judgments**'
        s.append(f"| {nm} | {a['vocab']:,} | {a['ttr']:.4f} | {a['rttr']:.2f} |\n")
    s.append(f"""
**Finding:** each category's top words reflect its subject matter (see table above). For vocabulary richness (RTTR), {rank_text(aggs, 'rttr')}. Complete frequency lists for every word are in the `Word_Frequency_All_Words.csv` files.

{md_image(gpaths['words'], 'Figure 9. Top 10 content words in each category', base)}

{md_image(gpaths['lexical'], 'Figure 10. Vocabulary size and root type-token ratio', base)}

### 3.8 Overall style profile
The radar chart puts the main measures side by side. On each axis the category with the highest value is set to 100 and the others are scaled relative to it.

{md_image(gpaths['radar'], 'Figure 11. Style profile of the four categories', base)}
""")
    return "".join(s)


def build_category_section(a, cpaths, base, number):
    top_nom = ", ".join(f"*{w}* ({c:,})" for w, c in a['nom_words'].most_common(12))
    top_cw = ", ".join(f"*{w}* ({c:,})" for w, c in a['content'].most_common(15))
    sub_m = Counter(r['Clausal_Marker'] for r in a['clause_records'] if r['Clause_Type'] == CLAUSE_TYPES[0])
    pos_line = ", ".join(f"{POS_LABELS[p].split(' (')[0].lower()} {a['pos'][p] / a['words'] * 100:.1f}%"
                         for p in ['NOUN', 'PREP', 'VERB', 'DET', 'ADJ', 'ADV', 'PRON', 'MODAL'])
    return f"""### {number} {a['name']}

| Measure | Value |
| :--- | :--- |
| Judgments | {a['files']} |
| Overall word count | {a['words']:,} |
| Sentences | {a['sentences']:,} |
| Average words per sentence | {a['avg_wps']:.2f} (median {a['median_wps']:.1f}, longest {a['max_wps']:,}) |
| Words per judgment | average {a['doc_mean_words']:,.0f} (min {a['doc_min_words']:,}, max {a['doc_max_words']:,}) |
| Vocabulary / TTR / RTTR | {a['vocab']:,} / {a['ttr']:.4f} / {a['rttr']:.2f} |
| Passive voice | {a['passives']:,} ({a['passive_rate']:.2f} per 1,000 words; agentless {pct(a['agentless'], a['passives'])}, agentive {pct(a['agentive'], a['passives'])}); reduced passives {a['reduced']:,} |
| Nominalizations | {a['nom_total']:,} ({a['nom_rate']:.2f} per 1,000 words) |
| Total clauses | {a['total_clauses']:,} ({a['clause_density']:.2f} per sentence) |
| Independent / subordinate clauses | {a['independent']:,} / {a['subordinate']:,} |
| Embedded clauses | {a['embedded']:,}: relative {a['relative']:,}, complement {a['complement']:,}, non-finite {a['nonfinite']:,} |

- **Parts of speech (% of words):** {pos_line}.
- **Top content words:** {top_cw}.
- **Top nominalizations:** {top_nom}.
- **Top subordinating conjunctions:** {", ".join(f"*{m}* ({c:,})" for m, c in sub_m.most_common(8))}.

{md_image(cpaths['pos'], f"{a['name']}: parts of speech", base)}

{md_image(cpaths['passive'], f"{a['name']}: passive voice types", base)}

{md_image(cpaths['nom'], f"{a['name']}: nominalization suffixes", base)}

{md_image(cpaths['clauses'], f"{a['name']}: clause types", base)}

{md_image(cpaths['words'], f"{a['name']}: top 20 content words", base)}

{md_image(cpaths['sentlen'], f"{a['name']}: sentence length distribution", base)}
"""


def build_conclusion(aggs, C):
    hi = lambda k: max(aggs, key=lambda a: a[k])['name']
    lo = lambda k: min(aggs, key=lambda a: a[k])['name']
    return f"""## 5. Conclusion
This study measured the grammar of {C['files']} court judgments ({SAMPLE_SIZE} from each of four categories, {C['words']:,} words). The main results are:

1. **Sentence length:** sentences have {C['avg_wps']:.2f} words on average. They are longest in **{hi('avg_wps')}** and shortest in **{lo('avg_wps')}**.
2. **Parts of speech:** nouns ({C['pos']['NOUN'] / C['words'] * 100:.1f}%) and prepositions ({C['pos']['PREP'] / C['words'] * 100:.1f}%) dominate, which points to a dense, information-heavy, formal register.
3. **Passive voice:** there are {C['passive_rate']:.2f} passives per 1,000 words, and {pct(C['agentless'], C['passives'])} of them leave out the doer. The rate is highest in **{hi('passive_rate')}**.
4. **Nominalization:** there are {C['nom_rate']:.2f} nominalizations per 1,000 words, the highest rate being in **{hi('nom_rate')}**.
5. **Clauses:** sentences have {C['clause_density']:.2f} clauses on average. **{hi('clause_density')}** has the most clauses per sentence and **{hi('subord_index')}** the highest share of subordinate clauses.
6. **Embedded clauses:** there are {C['embedded_rate']:.2f} embedded clauses per 1,000 words. Non-finite (*to*-infinitive) clauses are {pct(C['nonfinite'], C['embedded'])} of them, complement clauses {pct(C['complement'], C['embedded'])} and relative clauses {pct(C['relative'], C['embedded'])}.
"""


def build_files_section():
    return f"""## 6. Files produced
All files are in the folder `Grammar_Analysis_50_Cases`:

- `Sample_Selection_List.csv`: the 200 judgments that were analysed.
- `Grammar_Analysis_50_Cases_Report.docx / .html / .md`: this report.
- One folder per category (`Civil_Report`, `Criminal_Report`, `Family_Report`, `Peshawar_High_Court_judgments_Report`), each with:
  - `*_Report.md / .html / .docx`: category report
  - `*_Per_File_Stats.csv / .xlsx`: all measures for every judgment
  - `*_Extracted_Clauses_Detail.csv / .xlsx`: every subordinate, relative, complement and non-finite clause, with file name, sentence number, marker, governing word, clause text and full sentence
  - `*_Passive_Voice_Detail.csv / .xlsx`: every passive with its full sentence
  - `*_Word_Frequency_All_Words.csv`, `*_Top_Content_Words.csv`, `*_Top_Nominalizations.csv`, `*_POS_Penn_Tags.csv`
  - `graphs/`: 6 charts
- `Compiled_Corpus_Report`: the same files for all 200 judgments combined, plus `Category_Comparison_Summary.csv / .xlsx` and 11 comparison charts in `graphs/`.
"""


# ---------------------------------------------------------------------------
# Markdown -> HTML / DOCX converters
# ---------------------------------------------------------------------------
RE_INLINE = re.compile(r"(\*\*.+?\*\*|`[^`]+`|\*[^*\s][^*]*?\*)")


def html_inline(text):
    import html as _h
    out = []
    for part in RE_INLINE.split(text):
        if not part:
            continue
        if part.startswith('**') and part.endswith('**') and len(part) > 4:
            out.append(f"<strong>{html_inline(part[2:-2])}</strong>")
        elif part.startswith('`') and part.endswith('`'):
            out.append(f"<code>{_h.escape(part[1:-1])}</code>")
        elif part.startswith('*') and part.endswith('*') and len(part) > 2:
            out.append(f"<em>{html_inline(part[1:-1])}</em>")
        else:
            out.append(_h.escape(part))
    return "".join(out)


def split_row(line):
    return [c.strip() for c in line.strip().strip('|').split('|')]


def md_to_html(md, title):
    lines = md.split('\n')
    out, i = [], 0
    while i < len(lines):
        ln = lines[i]
        st = ln.strip()
        if st.startswith('```'):
            j = i + 1; buf = []
            while j < len(lines) and not lines[j].strip().startswith('```'):
                buf.append(lines[j]); j += 1
            import html as _h
            out.append("<pre><code>" + _h.escape("\n".join(buf)) + "</code></pre>"); i = j + 1; continue
        if st.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].strip().startswith('|'):
                rows.append(lines[i]); i += 1
            hdr = split_row(rows[0])
            h = "<table><thead><tr>" + "".join(f"<th>{html_inline(c)}</th>" for c in hdr) + "</tr></thead><tbody>"
            for r in rows[2:]:
                h += "<tr>" + "".join(f"<td>{html_inline(c)}</td>" for c in split_row(r)) + "</tr>"
            out.append(h + "</tbody></table>"); continue
        m = re.match(r"^(#{1,4}) (.*)$", st)
        if m:
            lvl = len(m.group(1)); out.append(f"<h{lvl}>{html_inline(m.group(2))}</h{lvl}>"); i += 1; continue
        m = re.match(r"^!\[(.*?)\]\((.*?)\)$", st)
        if m:
            out.append(f'<figure><img src="{m.group(2)}" alt="{m.group(1)}"><figcaption>{html_inline(m.group(1))}</figcaption></figure>')
            i += 1; continue
        if re.match(r"^\s*[-*] ", ln) or re.match(r"^\s*\d+\. ", ln):
            ordered = bool(re.match(r"^\s*\d+\. ", ln))
            tag = 'ol' if ordered else 'ul'
            items = []
            while i < len(lines) and (re.match(r"^\s*([-*]|\d+\.) ", lines[i]) or
                                      (lines[i].startswith('   ') and lines[i].strip())):
                cur = lines[i]
                if re.match(r"^\s{2,}[-*] ", cur) and items:
                    items[-1] += "<ul><li>" + html_inline(re.sub(r"^\s*[-*] ", "", cur)) + "</li></ul>"
                elif re.match(r"^\s*([-*]|\d+\.) ", cur):
                    items.append(html_inline(re.sub(r"^\s*([-*]|\d+\.) ", "", cur)))
                else:
                    items[-1] += " " + html_inline(cur.strip())
                i += 1
            out.append(f"<{tag}>" + "".join(f"<li>{it}</li>" for it in items).replace("</ul><ul>", "") + f"</{tag}>")
            continue
        if st == '---':
            out.append("<hr>"); i += 1; continue
        if not st:
            i += 1; continue
        buf = [st]; i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#|\||!\[|```|\s*[-*] |\s*\d+\. )", lines[i].strip()):
            buf.append(lines[i].strip()); i += 1
        out.append("<p>" + html_inline(" ".join(buf)) + "</p>")
    css = """body{font-family:'Segoe UI',Arial,sans-serif;line-height:1.6;color:#222;background:#f4f5f7;margin:0;padding:30px}
.doc{max-width:1100px;margin:auto;background:#fff;padding:45px 60px;border-radius:8px;box-shadow:0 3px 12px rgba(0,0,0,.08)}
h1{color:#0b3c5d;border-bottom:3px solid #0b3c5d;padding-bottom:10px}h2{color:#1d2731;border-bottom:1px solid #ddd;padding-bottom:6px;margin-top:40px}
h3{color:#2b6cb0;margin-top:28px}table{border-collapse:collapse;width:100%;margin:18px 0;font-size:13px}
th,td{border:1px solid #d0d7de;padding:7px 10px;text-align:left;vertical-align:top}th{background:#eef4fb}tr:nth-child(even){background:#fafbfc}
code{background:#f3f4f6;padding:1px 5px;border-radius:4px;font-size:90%;color:#b31d28}pre{background:#f6f8fa;padding:14px;border-radius:6px;overflow:auto}
figure{text-align:center;margin:28px 0}figure img{max-width:100%;border:1px solid #e1e4e8;border-radius:4px}figcaption{font-style:italic;color:#555;font-size:13px;margin-top:6px}"""
    return f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><title>{title}</title><style>{css}</style></head><body><div class='doc'>\n" + "\n".join(out) + "\n</div></body></html>"


def docx_add_inline(par, text, size=None):
    for part in RE_INLINE.split(text):
        if not part:
            continue
        if part.startswith('**') and part.endswith('**') and len(part) > 4:
            inner = part[2:-2]
            for sub in RE_INLINE.split(inner):
                if not sub:
                    continue
                r = par.add_run(sub.strip('*`') if (sub.startswith('*') or sub.startswith('`')) else sub)
                r.bold = True
                if sub.startswith('*') and not sub.startswith('**'):
                    r.italic = True
                if size: r.font.size = size
        elif part.startswith('`') and part.endswith('`'):
            r = par.add_run(part[1:-1]); r.font.name = 'Consolas'
            r.font.size = size or Pt(9)
        elif part.startswith('*') and part.endswith('*') and len(part) > 2:
            r = par.add_run(part[1:-1]); r.italic = True
            if size: r.font.size = size
        else:
            r = par.add_run(part)
            if size: r.font.size = size


def md_to_docx(md, out_path, base_dir):
    d = docx.Document()
    st = d.styles['Normal']; st.font.name = 'Calibri'; st.font.size = Pt(11)
    for sec in d.sections:
        sec.left_margin = sec.right_margin = Inches(0.9)
    lines = md.split('\n'); i = 0
    while i < len(lines):
        ln = lines[i]; s = ln.strip()
        if s.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].strip().startswith('|'):
                rows.append(lines[i]); i += 1
            hdr = split_row(rows[0]); body = [split_row(r) for r in rows[2:]]
            t = d.add_table(rows=1 + len(body), cols=len(hdr)); t.style = 'Table Grid'
            fsize = Pt(8) if len(hdr) > 5 else Pt(9)
            for c, txt in enumerate(hdr):
                cell = t.rows[0].cells[c]; cell.text = ''
                docx_add_inline(cell.paragraphs[0], f"**{txt.strip('*')}**" if txt else '', fsize)
            for r, row in enumerate(body, 1):
                for c in range(len(hdr)):
                    cell = t.rows[r].cells[c]; cell.text = ''
                    docx_add_inline(cell.paragraphs[0], row[c] if c < len(row) else '', fsize)
            d.add_paragraph(); continue
        m = re.match(r"^(#{1,4}) (.*)$", s)
        if m:
            lvl = len(m.group(1))
            h = d.add_heading(level=0 if lvl == 1 else lvl - 1); docx_add_inline(h, m.group(2)); i += 1; continue
        m = re.match(r"^!\[(.*?)\]\((.*?)\)$", s)
        if m:
            p = os.path.normpath(os.path.join(base_dir, m.group(2)))
            if os.path.exists(p):
                d.add_picture(p, width=Inches(6.4)); d.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
                cap = d.add_paragraph(); cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
                r = cap.add_run(m.group(1)); r.italic = True; r.font.size = Pt(9)
            i += 1; continue
        if re.match(r"^\s{2,}[-*] ", ln):
            p = d.add_paragraph(style='List Bullet 2'); docx_add_inline(p, re.sub(r"^\s*[-*] ", "", ln)); i += 1; continue
        if re.match(r"^\s*[-*] ", ln):
            p = d.add_paragraph(style='List Bullet'); docx_add_inline(p, re.sub(r"^\s*[-*] ", "", ln)); i += 1; continue
        if re.match(r"^\s*\d+\. ", ln):
            p = d.add_paragraph(style='List Number'); docx_add_inline(p, re.sub(r"^\s*\d+\. ", "", ln)); i += 1; continue
        if not s or s == '---':
            i += 1; continue
        buf = [s]; i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#|\||!\[|\s*[-*] |\s*\d+\. )", lines[i].strip()) \
                and not lines[i].startswith('   '):
            buf.append(lines[i].strip()); i += 1
        p = d.add_paragraph(); docx_add_inline(p, " ".join(buf))
    d.save(out_path)


def save_report(md, folder, stem, title):
    md_path = os.path.join(folder, stem + ".md")
    with open(md_path, 'w', encoding='utf-8') as f:
        f.write(md)
    with open(os.path.join(folder, stem + ".html"), 'w', encoding='utf-8') as f:
        f.write(md_to_html(md, title))
    if HAVE_DOCX:
        md_to_docx(md, os.path.join(folder, stem + ".docx"), folder)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    t0 = time.time()
    ensure_nltk()
    os.makedirs(COMPILED_DIR, exist_ok=True)
    rnd = random.Random(RANDOM_SEED)

    selection, cat_docs, sizes = [], [], []
    for cat in CATEGORIES:
        files = sorted(f for f in os.listdir(cat['dir']) if f.lower().endswith('.txt'))
        chosen = sorted(rnd.sample(files, min(SAMPLE_SIZE, len(files))))
        sizes.append((cat['name'], len(files)))
        print(f"[{cat['name']}] {len(chosen)} of {len(files)} files selected")
        docs = []
        for k, fn in enumerate(chosen, 1):
            selection.append({'Category': cat['name'], 'Sample_No': k, 'File_Name': fn,
                              'Source_Path': os.path.relpath(os.path.join(cat['dir'], fn), BASE_DIR)})
            docs.append(analyze_document(os.path.join(cat['dir'], fn), cat['name']))
        cat_docs.append(docs)
    pd.DataFrame(selection).to_csv(os.path.join(OUT_DIR, "Sample_Selection_List.csv"), index=False, encoding='utf-8-sig')

    aggs = [aggregate(docs, cat['name']) for cat, docs in zip(CATEGORIES, cat_docs)]
    all_docs = [d for docs in cat_docs for d in docs]
    corpus = aggregate(all_docs, "All 200 judgments")

    # per-category exports, graphs, reports
    cat_graphs = []
    for cat, a, docs, color in zip(CATEGORIES, aggs, cat_docs, PALETTE):
        safe = cat['name'].replace(' ', '_')
        folder = os.path.join(OUT_DIR, f"{safe}_Report")
        gdir = os.path.join(folder, "graphs"); os.makedirs(gdir, exist_ok=True)
        export_group(a, docs, folder, safe)
        cp = category_graphs(a, gdir, safe, color)
        cat_graphs.append(cp)
        md = (f"# Grammar Analysis Report: {cat['name']} ({a['files']} judgments)\n\n"
              f"This report covers the {a['files']} sampled judgments from the {cat['name']} folder. "
              f"The method is described in the main report (`Grammar_Analysis_50_Cases_Report`).\n\n"
              + build_category_section(a, cp, folder, "1."))
        save_report(md, folder, f"{safe}_Report", f"Grammar Analysis - {cat['name']}")
        print(f"  exported {cat['name']}")

    export_group(corpus, all_docs, COMPILED_DIR, "All_Categories")
    summary_rows = []
    for a in aggs + [corpus]:
        row = {k: (round(v, 4) if isinstance(v, float) else v) for k, v in a.items()
               if isinstance(v, (int, float)) and not isinstance(v, bool)}
        row = {'Category': a['name'], **row}
        for p in POS_ORDER:
            row[f'POS_{p}'] = a['pos'][p]
            row[f'POS_{p}_pct'] = round(a['pos'][p] / a['words'] * 100, 3)
        for l in NOM_LABELS:
            row[f'Nom_{l}'] = a['nom_suffix'][l]
        summary_rows.append(row)
    write_table(pd.DataFrame(summary_rows), os.path.join(COMPILED_DIR, "Category_Comparison_Summary"))
    gdir = os.path.join(COMPILED_DIR, "graphs"); os.makedirs(gdir, exist_ok=True)
    gpaths = master_graphs(aggs, gdir)

    # compiled report
    md = [f"# Grammatical and Syntactic Analysis of Court Judgments\n",
          f"## A Comparative Study of {SAMPLE_SIZE} Judgments from Each of Four Court Categories\n",
          f"""## 1. Introduction
This report describes the grammar of English court judgments from four categories: **Civil**, **Criminal**, **Family** and **Peshawar High Court judgments**. {SAMPLE_SIZE} judgments were taken from each category, **{corpus['files']} judgments** in total with **{corpus['words']:,} words** and **{corpus['sentences']:,} sentences**. Each judgment was analysed for:

1. Parts of speech
2. Passive voice
3. Nominalization
4. Clauses (independent and subordinate)
5. Embedded clauses (relative, complement and non-finite)
6. Word frequency
7. Average number of words per sentence
8. Overall word count

Results are given for each category separately and for all 200 judgments together.

### Summary of results

{overview_table(aggs, corpus)}
""",
          build_methodology(sizes),
          build_feature_sections(aggs, corpus, gpaths, OUT_DIR),
          "## 4. Category Reports\n\n"]
    for k, (a, cp) in enumerate(zip(aggs, cat_graphs), 1):
        md.append(build_category_section(a, cp, OUT_DIR, f"4.{k}") + "\n")
    md.append(build_conclusion(aggs, corpus) + "\n")
    md.append(build_files_section())
    full = "\n".join(md)
    save_report(full, OUT_DIR, "Grammar_Analysis_50_Cases_Report", "Grammatical Analysis of Court Judgments (50 per category)")
    # compiled folder copy of the report (same content, image paths relative to that folder)
    print(f"Done in {time.time() - t0:.1f}s. DOCX: {HAVE_DOCX}. Output: {OUT_DIR}")
    for a in aggs + [corpus]:
        print(f"  {a['name']:<32} words={a['words']:>7,} sents={a['sentences']:>5,} wps={a['avg_wps']:.2f} "
              f"pass={a['passives']:,} nom={a['nom_total']:,} sub={a['subordinate']:,} emb={a['embedded']:,} "
              f"(rel={a['relative']:,} comp={a['complement']:,} nonf={a['nonfinite']:,}) clauses={a['total_clauses']:,}")


if __name__ == '__main__':
    main()
