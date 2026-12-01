# Grammatical and Syntactic Analysis of Court Judgments

## A Comparative Study of 50 Judgments from Each of Four Court Categories

## 1. Introduction
This report describes the grammar of English court judgments from four categories: **Civil**, **Criminal**, **Family** and **Peshawar High Court judgments**. 50 judgments were taken from each category, **200 judgments** in total with **345,424 words** and **15,829 sentences**. Each judgment was analysed for:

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

| Measure | Civil | Criminal | Family | Peshawar High Court judgments | **All 200 judgments** |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Judgments analysed | 50 | 50 | 50 | 50 | 200 |
| Overall word count | 61,991 | 67,607 | 78,688 | 137,138 | 345,424 |
| Sentences | 3,329 | 3,379 | 3,625 | 5,496 | 15,829 |
| Average words per sentence | 18.62 | 20.01 | 21.71 | 24.95 | 21.82 |
| Median words per sentence | 15.0 | 16.0 | 18.0 | 21.0 | 18.0 |
| Longest sentence (words) | 125 | 173 | 198 | 267 | 267 |
| Average words per judgment | 1,239.8 | 1,352.1 | 1,573.8 | 2,742.8 | 1,727.1 |
| Vocabulary (unique words) | 5,667 | 6,641 | 6,721 | 9,431 | 18,048 |
| Type-token ratio | 0.0914 | 0.0982 | 0.0854 | 0.0688 | 0.0522 |
| Root type-token ratio | 22.76 | 25.54 | 23.96 | 25.47 | 30.71 |
| Passive voice (total) | 1,338 | 1,623 | 1,778 | 3,298 | 8,037 |
| Passives per 1,000 words | 21.58 | 24.01 | 22.60 | 24.05 | 23.27 |
| Nominalizations (total) | 2,737 | 3,326 | 3,859 | 7,664 | 17,586 |
| Nominalizations per 1,000 words | 44.15 | 49.20 | 49.04 | 55.89 | 50.91 |
| Total clauses | 5,335 | 5,635 | 6,210 | 10,844 | 28,024 |
| Independent clauses | 3,727 | 3,987 | 4,198 | 6,767 | 18,679 |
| Subordinate clauses | 243 | 343 | 376 | 1,161 | 2,123 |
| Embedded clauses (total) | 1,365 | 1,305 | 1,636 | 2,916 | 7,222 |
| Embedded relative clauses | 220 | 308 | 309 | 516 | 1,353 |
| Embedded complement clauses | 475 | 322 | 481 | 935 | 2,213 |
| Embedded non-finite clauses | 670 | 675 | 846 | 1,465 | 3,656 |
| Clauses per sentence | 1.60 | 1.67 | 1.71 | 1.97 | 1.77 |
| Subordination index | 0.0455 | 0.0609 | 0.0605 | 0.1071 | 0.0758 |

## 2. Methodology

### 2.1 Data and sampling
The data are court judgments in four folders: **Civil**, **Criminal**, **Family** and **Peshawar High Court judgments**. Each folder already has a plain-text (`.txt`) version of every judgment, converted from the original PDF. We used these text files.

We took **50 judgments from each folder**, so **200 judgments** in total. Folder sizes: Civil (53 files available), Criminal (58 files available), Family (56 files available), Peshawar High Court judgments (51 files available). The files were chosen at random with a fixed random seed (42), so the same sample comes out every time the analysis is run. The full list of selected files is in `Sample_Selection_List.csv`.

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
2. **Content word**: `^[a-z]{3,}$`. Used for the frequency lists: a purely alphabetic word of three or more letters that is not a common function word (stop word such as *the, of, and, is*).
3. **Passive voice**: `(be|is|am|are|was|were|been|being|got|gets|getting)/TAG (adverb or not){0,2} word/VBN`. A form of *be* (or *get*), optionally followed by up to two adverbs or *not*, followed by a past participle (VBN). Example: *was dismissed*, *has been duly served*.
4. **Agent check**: if the word *by* appears within four words after the participle, the passive is **agentive** (*filed by the plaintiff*); otherwise it is **agentless** (*the suit was decreed*).
5. **Reduced passive**: `word/NN word/VBN (by|vide|under|in|on|before|against)/TAG`. A noun directly followed by a past participle and a preposition, without *be*. Example: *the order passed by the trial court*.
6. **Non-finite (to-infinitive) clause**: `word/(VB*|NN*|JJ) to/TO word/VB`. *to* plus a base verb, following a verb, noun or adjective. Example: *failed to produce*, *directed to deposit*.
7. **Nominalization suffixes** (applied to words tagged as common nouns NN/NNS):
   - `-tion/-sion`: `^[a-z]{4,}(tion|sion|xion)s?$` (*declaration, decision*)
   - `-ment`: `^[a-z]{4,}ments?$` (*judgment, statement*)
   - `-ance/-ence`: `^[a-z]{4,}(ance|ence)s?$` (*maintenance, evidence*)
   - `-ity`: `^[a-z]{4,}(ity|ities)$` (*validity, liability*)
   - `-ness`: `^[a-z]{4,}ness(es)?$` (*correctness*)
   - `-al`: `^[a-z]{4,}als?$` (*dismissal, acquittal*)
   - `-ure/-age`: `^[a-z]{4,}(ure|age)s?$` (*failure, marriage*)
   - `-ing (nominal)`: `^[a-z]{4,}ings?$` (*hearing, proceedings*). Only counted when the tagger marks the word as a noun.

   A short exclusion list removes common nouns that only look derived (for example *section, station, property, document, witness, sentence*).
8. **Text clean-up**: `\s+([,.;:?!)\]}])` and `([(\[{])\s+` remove extra spaces around punctuation in the extracted clause text.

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

## 3. Results

### 3.1 Overall word count and words per sentence
**Word count** is the total number of words in the texts. **Average words per sentence** shows how long the sentences are on average; long sentences are typical of formal legal writing.

The 200 judgments contain **345,424 words** in **15,829 sentences**. On average a sentence has **21.82 words** (median 18.0) and a judgment has **1,727 words**. The longest sentence has **267 words**.

| Category | Words | Sentences | Avg. words / sentence | Median | Std. dev. | Longest sentence | Avg. words / judgment |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Civil | 61,991 | 3,329 | 18.62 | 15.0 | 15.80 | 125 | 1,240 |
| Criminal | 67,607 | 3,379 | 20.01 | 16.0 | 19.13 | 173 | 1,352 |
| Family | 78,688 | 3,625 | 21.71 | 18.0 | 17.92 | 198 | 1,574 |
| Peshawar High Court judgments | 137,138 | 5,496 | 24.95 | 21.0 | 22.06 | 267 | 2,743 |
| **All 200 judgments** | 345,424 | 15,829 | 21.82 | 18.0 | 19.48 | 267 | 1,727 |

**Finding:** for average sentence length, Peshawar High Court judgments has the highest value (24.95 words) and Civil the lowest (18.62 words). For overall size, Peshawar High Court judgments has the largest word count value (137,138) and Civil the lowest (61,991).

![Figure 1. Overall word count and number of sentences per category](Compiled_Corpus_Report/graphs/01_word_and_sentence_totals.png)

![Figure 2. Average words per sentence and sentence-length distribution](Compiled_Corpus_Report/graphs/02_sentence_length.png)

![Figure 3. Length of judgments (words per file)](Compiled_Corpus_Report/graphs/10_judgment_length.png)

### 3.2 Parts of speech
**Parts of speech** are the grammatical classes of words: nouns name things (*court, plaintiff*), verbs express actions or states (*filed, is*), adjectives describe nouns (*learned, impugned*), adverbs modify verbs or adjectives (*duly, wrongly*), prepositions show relations (*of, in, by*), determiners introduce nouns (*the, this*), pronouns replace nouns (*he, it*), conjunctions join words or clauses (*and, but*) and modal verbs express obligation or possibility (*shall, may, must*).

| Part of speech | Penn tags | Civil (% of words) | Criminal (% of words) | Family (% of words) | Peshawar High Court judgments (% of words) | All 200 (count) | All 200 (%) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Nouns** | NN, NNS, NNP, NNPS | 22,394 (36.12%) | 23,892 (35.34%) | 30,047 (38.18%) | 41,727 (30.43%) | 118,060 | 34.18% |
| **Verbs** | VB, VBD, VBG, VBN, VBP, VBZ | 9,765 (15.75%) | 10,785 (15.95%) | 11,961 (15.20%) | 22,627 (16.50%) | 55,138 | 15.96% |
| **Prepositions** | IN | 9,232 (14.89%) | 9,940 (14.70%) | 12,452 (15.82%) | 20,743 (15.13%) | 52,367 | 15.16% |
| **Determiners/Articles** | DT, PDT, WDT | 6,949 (11.21%) | 7,921 (11.72%) | 8,142 (10.35%) | 19,242 (14.03%) | 42,254 | 12.23% |
| **Adjectives** | JJ, JJR, JJS | 4,062 (6.55%) | 4,702 (6.95%) | 4,717 (5.99%) | 9,998 (7.29%) | 23,479 | 6.80% |
| **Adverbs** | RB, RBR, RBS, WRB | 2,257 (3.64%) | 2,143 (3.17%) | 2,845 (3.62%) | 6,110 (4.46%) | 13,355 | 3.87% |
| **Pronouns** | PRP, PRP$, WP, WP$ | 2,084 (3.36%) | 2,031 (3.00%) | 2,911 (3.70%) | 4,043 (2.95%) | 11,069 | 3.20% |
| **Coordinating conjunctions** | CC | 2,018 (3.26%) | 2,286 (3.38%) | 2,323 (2.95%) | 4,822 (3.52%) | 11,449 | 3.31% |
| **Numbers/Dates** | CD | 2,213 (3.57%) | 2,493 (3.69%) | 2,382 (3.03%) | 4,065 (2.96%) | 11,153 | 3.23% |
| **Modal verbs** | MD | 217 (0.35%) | 281 (0.42%) | 209 (0.27%) | 1,381 (1.01%) | 2,088 | 0.60% |
| **Particles (to, possessive 's, up...)** | TO, RP, POS | 1,573 (2.54%) | 1,782 (2.64%) | 1,936 (2.46%) | 3,483 (2.54%) | 8,774 | 2.54% |

*Percentages are calculated against the number of words; punctuation tokens are tagged but not counted as words.*

**Finding:** the three largest word classes are nouns (**34.18%** of all words), verbs (**15.96%**) and prepositions (**15.16%**). Nouns and prepositions together make up **49.34%** of all words. Such a high share of nouns and prepositions usually points to a dense, information-heavy style, which is typical of legal texts. Modal verbs are most frequent in **Peshawar High Court judgments** (1.01% of words) and least frequent in **Family** (0.27%).

![Figure 4. Parts of speech in each category (% of words)](Compiled_Corpus_Report/graphs/03_pos_distribution.png)

### 3.3 Passive voice
In the **passive voice** the receiver of the action becomes the subject (*the suit **was dismissed***) instead of the doer (*the court dismissed the suit*). An **agentless** passive leaves out the doer; an **agentive** passive names it with *by* (*the order **was passed by** the trial court*). A **reduced passive** is a past participle placed straight after a noun without *be* (*the order **passed by** the court*).

Examples from the sample:
- **Agentless passive**: *"are interlinked"*. Sentence: "OPD Both issues are interlinked, hence, taken up together for discussion." (Family, `CaseID_198670_clean.txt`)
- **Agentive passive**: *"was never effectively rebutied by the defense"*. Sentence: "He produced the list of dowry articles as part of record, which was never effectively rebutied by the defense." (Family, `CaseID_286289_clean.txt`)
- **Reduced passive**: *"facts stated in"*. Sentence: "The facts stated in the plaint are to be construed to determine whether they constitute a cause of action." (Criminal, `CaseID_800160_clean.txt`)

| Category | Passives (total) | Per 1,000 words | Per sentence | Agentless | Agentive | Reduced passives |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Civil | 1,338 | 21.58 | 0.40 | 1,197 (89.5%) | 141 (10.5%) | 171 |
| Criminal | 1,623 | 24.01 | 0.48 | 1,434 (88.4%) | 189 (11.6%) | 190 |
| Family | 1,778 | 22.60 | 0.49 | 1,606 (90.3%) | 172 (9.7%) | 147 |
| Peshawar High Court judgments | 3,298 | 24.05 | 0.60 | 2,928 (88.8%) | 370 (11.2%) | 416 |
| **All 200 judgments** | 8,037 | 23.27 | 0.51 | 7,165 (89.2%) | 872 (10.8%) | 924 |

*Total passives = agentless + agentive. Reduced passives are counted separately.*

**Finding:** there are **23.27 passives per 1,000 words** across the 200 judgments; Peshawar High Court judgments has the highest value (24.05 per 1,000 words) and Civil the lowest (21.58 per 1,000 words). **89.2%** of all passives are agentless, so judgments usually report what was done (*was filed, was recorded, is dismissed*) without saying who did it. This keeps the writing impersonal and focused on the legal outcome.

![Figure 5. Passive voice per 1,000 words and share of agentless vs agentive passives](Compiled_Corpus_Report/graphs/04_passive_voice.png)

### 3.4 Nominalization
**Nominalization** turns a verb or adjective into a noun, usually by adding a suffix: *decide becomes decision*, *judge becomes judgment*, *maintain becomes maintenance*, *dismiss becomes dismissal*. It packs a whole action into one noun phrase, which makes the text denser and more abstract (*the dismissal of the suit* rather than *the court dismissed the suit*).

| Suffix | Civil | Criminal | Family | Peshawar High Court judgments | All 200 | % of all nominalizations |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `-tion/-sion` | 1,300 | 1,528 | 1,296 | 3,579 | 7,703 | 43.8% |
| `-ment` | 575 | 623 | 601 | 1,023 | 2,822 | 16.0% |
| `-ance/-ence` | 412 | 466 | 974 | 1,325 | 3,177 | 18.1% |
| `-ity` | 102 | 153 | 105 | 433 | 793 | 4.5% |
| `-ness` | 9 | 14 | 19 | 153 | 195 | 1.1% |
| `-al` | 105 | 163 | 150 | 427 | 845 | 4.8% |
| `-ure/-age` | 51 | 135 | 491 | 244 | 921 | 5.2% |
| `-ing (nominal)` | 183 | 244 | 223 | 480 | 1,130 | 6.4% |
| **Total** | **2,737** | **3,326** | **3,859** | **7,664** | **17,586** | 100% |
| **Per 1,000 words** | 44.15 | 49.20 | 49.04 | 55.89 | 50.91 | |

**Most frequent nominalized words (all 200 judgments):** *evidence* (1,314), *statement* (731), *judgment* (459), *prosecution* (454), *marriage* (434), *maintenance* (351), *occurrence* (314), *possession* (312), *application* (308), *proceedings* (238), *agreement* (223), *ornaments* (216), *arguments* (214), *examination* (196), *jurisdiction* (196), *petition* (187), *allowance* (174), *statements* (173), *question* (165), *discussion* (164)

**Finding:** 17,586 nominalizations were found (**50.91 per 1,000 words**). The most common suffix is **-tion/-sion** (43.8% of all nominalizations). By category, Peshawar High Court judgments has the highest value (55.89 per 1,000 words) and Civil the lowest (44.15 per 1,000 words).

![Figure 6. Nominalization suffixes per 1,000 words](Compiled_Corpus_Report/graphs/05_nominalization.png)

### 3.5 Clauses
A **clause** is a group of words with its own verb. An **independent (main) clause** can stand alone as a sentence (*The suit is dismissed.*). A **subordinate clause** depends on a main clause and starts with a subordinating conjunction such as *because, if, when, although, since*. It adds information about time, cause, condition or contrast (*the suit is dismissed **because the plaintiff failed to prove his case***).

Example from the sample (subordinate clause, marker *as*): *"as the notice was issued in his name."*. Sentence: "He also stated that the receipts bear the signature of his father and not his own, but he appeared in respect thereof as the notice was issued in his name." (Family, `CaseID_841463_clean.txt`)

| Category | Total clauses | Independent | Subordinate | Embedded | Clauses per sentence | Subordinate per 1,000 words | Subordination index |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Civil | 5,335 | 3,727 | 243 | 1,365 | 1.60 | 3.92 | 0.0455 |
| Criminal | 5,635 | 3,987 | 343 | 1,305 | 1.67 | 5.07 | 0.0609 |
| Family | 6,210 | 4,198 | 376 | 1,636 | 1.71 | 4.78 | 0.0605 |
| Peshawar High Court judgments | 10,844 | 6,767 | 1,161 | 2,916 | 1.97 | 8.47 | 0.1071 |
| **All 200 judgments** | 28,024 | 18,679 | 2,123 | 7,222 | 1.77 | 6.15 | 0.0758 |

**Most frequent subordinating conjunctions:** *as* (423), *if* (327), *while* (324), *when* (270), *where* (240), *in case* (76), *although* (64), *before* (64), *unless* (61), *though* (47)

**Finding:** sentences contain on average **1.77 clauses**. Peshawar High Court judgments has the highest value (1.97 clauses per sentence) and Civil the lowest (1.60 clauses per sentence). For the subordination index (share of subordinate clauses among all clauses), Peshawar High Court judgments has the highest value (0.1071) and Civil the lowest (0.0455).

![Figure 7. Clauses per sentence and subordinate/embedded clauses per 1,000 words](Compiled_Corpus_Report/graphs/06_clauses.png)

### 3.6 Embedded clauses
An **embedded clause** sits *inside* another phrase or clause and acts as a part of it:
- A **relative clause** describes a noun and starts with *who, which, that, whereby*, and so on (*the property **which was purchased by the plaintiff***).
- A **complement clause** completes a verb or noun, usually starting with *that* (*the court held **that the suit was time-barred***).
- A **non-finite clause** has a verb without tense, usually *to* + verb (*the defendant failed **to produce any evidence***).

Examples from the sample:
- **Embedded relative clause** (Antecedent noun: 'jail'): *"who appeared sn custody while accused Shahid Ullah, Alif Noor, Muhammad Tariq Jan and Razal Ullah on bail appeared."*. Sentence: "Accused Rasheed was summoned from jail who appeared sn custody while accused Shahid Ullah, Alif Noor, Muhammad Tariq Jan and Razal Ullah on bail appeared." (Criminal, `CaseID_97692_clean.txt`)
- **Embedded complement clause** (Governing word: 'suggest'): *"that the whole proceedings have been conducted in the police station."*. Sentence: "It is incorrect to suggest that the whole proceedings have been conducted in the police station. ”" (Criminal, `CaseID_97692_clean.txt`)
- **Embedded non-finite clause** (Governing word: 'marriage'): *"to be fully recognized."*. Sentence: "Additionally, column 17 reflects a special condition that the plaintiff must complete her religious education for the marriage to be fully recognized." (Family, `263----fc-339864-5_1_1_clean.txt`)

| Category | Embedded total | Relative | Complement | Non-finite | Embedded per sentence | Embedded per 1,000 words |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Civil | 1,365 | 220 (16.1%) | 475 (34.8%) | 670 (49.1%) | 0.41 | 22.02 |
| Criminal | 1,305 | 308 (23.6%) | 322 (24.7%) | 675 (51.7%) | 0.39 | 19.30 |
| Family | 1,636 | 309 (18.9%) | 481 (29.4%) | 846 (51.7%) | 0.45 | 20.79 |
| Peshawar High Court judgments | 2,916 | 516 (17.7%) | 935 (32.1%) | 1,465 (50.2%) | 0.53 | 21.26 |
| **All 200 judgments** | 7,222 | 1,353 (18.7%) | 2,213 (30.6%) | 3,656 (50.6%) | 0.46 | 20.91 |

- **Most frequent relative markers:** *that* (623), *which* (398), *who* (168), *wherein* (99), *whereof* (25), *whose* (23), *whereby* (12), *whom* (5)
- **Most frequent complement patterns:** *stated that* (167), *held that* (111), *admitted that* (96), *contended that* (75), *reveals that* (75), *effect that* (64), *are that* (63), *is that* (54), *fact that* (52), *asserted that* (52)
- **Most frequent infinitives:** *to be* (408), *to prove* (222), *to produce* (117), *to have* (97), *to establish* (82), *to record* (70), *to mention* (58), *to pay* (58), *to sue* (47), *to substantiate* (45)

**Finding:** 7,222 embedded clauses were found (**20.91 per 1,000 words**). The most common type is the **non-finite** clause (50.6%). For embedded clauses per 1,000 words, Civil has the highest value (22.02) and Criminal the lowest (19.30). The full text of every subordinate and embedded clause, with its file name and sentence, is in the `Extracted_Clauses_Detail` files.

![Figure 8. Embedded clauses by type](Compiled_Corpus_Report/graphs/07_embedded_clauses.png)

### 3.7 Word frequency and vocabulary
**Word frequency** shows which words are used most. Very common grammatical words (*the, of, and, to*) were counted too, but the list of **content words** excludes them so the typical legal vocabulary of each category stands out. **Vocabulary size** is the number of different words. The **type-token ratio** shows how varied the vocabulary is.

| Rank | Civil | Criminal | Family | Peshawar High Court judgments | All 200 judgments |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | plaintiff (1,013) | plaintiff (660) | plaintiff (1,893) | court (1,196) | plaintiff (3,704) |
| 2 | suit (706) | accused (436) | defendant (1,263) | case (713) | defendant (2,328) |
| 3 | defendant (594) | defendant (423) | dower (484) | accused (537) | court (2,002) |
| 4 | plaintiffs (461) | court (347) | marriage (433) | evidence (493) | suit (1,671) |
| 5 | defendants (410) | suit (338) | suit (377) | learned (473) | evidence (1,320) |
| 6 | whether (320) | case (325) | maintenance (365) | appellant (449) | case (1,290) |
| 7 | record (311) | evidence (224) | gold (363) | section (445) | record (1,022) |
| 8 | property (288) | dated (208) | recovery (362) | deceased (444) | whether (986) |
| 9 | evidence (278) | trial (200) | articles (337) | prosecution (392) | accused (973) |
| 10 | statement (247) | peshawar (199) | evidence (325) | trial (377) | plaintiffs (881) |
| 11 | dated (247) | record (196) | entitled (314) | complainant (334) | dated (868) |
| 12 | court (232) | order (194) | dowry (289) | record (329) | statement (785) |
| 13 | issue (223) | plaintiffs (193) | house (274) | order (323) | defendants (766) |
| 14 | issues (207) | statement (183) | per (260) | judgment (314) | learned (762) |
| 15 | parties (184) | defendants (178) | whether (242) | dated (306) | order (751) |
| 16 | recorded (180) | whether (170) | issue (232) | petitioner (298) | parties (693) |
| 17 | produced (171) | khan (165) | parties (231) | appeal (291) | property (641) |
| 18 | legal (140) | learned (152) | court (227) | law (262) | recovery (635) |
| 19 | instant (139) | application (148) | ornaments (217) | whether (254) | trial (592) |
| 20 | birth (137) | file (139) | plaintiffs (206) | occurrence (252) | deceased (591) |
| 21 | decree (136) | recovery (139) | tola (199) | suit (250) | issue (579) |
| 22 | entitled (130) | produced (136) | statement (198) | present (237) | section (559) |
| 23 | case (121) | property (131) | claim (197) | time (216) | present (534) |
| 24 | name (120) | parties (130) | record (186) | muhammad (215) | khan (534) |
| 25 | plaint (118) | amount (130) | nikah (180) | however (207) | recorded (532) |

**Most frequent words overall (including grammatical words):** *the* (31,127), *of* (16,307), *and* (8,780), *to* (7,966), *in* (6,547), *that* (4,544), *is* (4,390), *as* (3,977), *plaintiff* (3,704), *was* (3,279), *a* (3,254), *for* (3,037), *on* (2,934), *by* (2,398), *defendant* (2,328)

| Category | Vocabulary (unique words) | Type-token ratio | Root type-token ratio |
| :--- | :--- | :--- | :--- |
| Civil | 5,667 | 0.0914 | 22.76 |
| Criminal | 6,641 | 0.0982 | 25.54 |
| Family | 6,721 | 0.0854 | 23.96 |
| Peshawar High Court judgments | 9,431 | 0.0688 | 25.47 |
| **All 200 judgments** | 18,048 | 0.0522 | 30.71 |

**Finding:** each category's top words reflect its subject matter (see table above). For vocabulary richness (RTTR), Criminal has the highest value (25.54) and Civil the lowest (22.76). Complete frequency lists for every word are in the `Word_Frequency_All_Words.csv` files.

![Figure 9. Top 10 content words in each category](Compiled_Corpus_Report/graphs/09_top_words_by_category.png)

![Figure 10. Vocabulary size and root type-token ratio](Compiled_Corpus_Report/graphs/08_lexical_richness.png)

### 3.8 Overall style profile
The radar chart puts the main measures side by side. On each axis the category with the highest value is set to 100 and the others are scaled relative to it.

![Figure 11. Style profile of the four categories](Compiled_Corpus_Report/graphs/11_style_profile_radar.png)

## 4. Category Reports


### 4.1 Civil

| Measure | Value |
| :--- | :--- |
| Judgments | 50 |
| Overall word count | 61,991 |
| Sentences | 3,329 |
| Average words per sentence | 18.62 (median 15.0, longest 125) |
| Words per judgment | average 1,240 (min 97, max 4,151) |
| Vocabulary / TTR / RTTR | 5,667 / 0.0914 / 22.76 |
| Passive voice | 1,338 (21.58 per 1,000 words; agentless 89.5%, agentive 10.5%); reduced passives 171 |
| Nominalizations | 2,737 (44.15 per 1,000 words) |
| Total clauses | 5,335 (1.60 per sentence) |
| Independent / subordinate clauses | 3,727 / 243 |
| Embedded clauses | 1,365: relative 220, complement 475, non-finite 670 |

- **Parts of speech (% of words):** nouns 36.1%, prepositions 14.9%, verbs 15.8%, determiners/articles 11.2%, adjectives 6.6%, adverbs 3.6%, pronouns 3.4%, modal verbs 0.4%.
- **Top content words:** *plaintiff* (1,013), *suit* (706), *defendant* (594), *plaintiffs* (461), *defendants* (410), *whether* (320), *record* (311), *property* (288), *evidence* (278), *statement* (247), *dated* (247), *court* (232), *issue* (223), *issues* (207), *parties* (184).
- **Top nominalizations:** *evidence* (276), *statement* (227), *possession* (106), *agreement* (105), *declaration* (67), *injunction* (67), *discussion* (58), *arguments* (51), *partition* (49), *findings* (46), *objection* (42), *correction* (41).
- **Top subordinating conjunctions:** *as* (59), *while* (54), *if* (40), *when* (22), *although* (12), *where* (9), *in case* (9), *unless* (8).

![Civil: parts of speech](Civil_Report/graphs/Civil_pos_distribution.png)

![Civil: passive voice types](Civil_Report/graphs/Civil_passive_voice.png)

![Civil: nominalization suffixes](Civil_Report/graphs/Civil_nominalization_suffixes.png)

![Civil: clause types](Civil_Report/graphs/Civil_clause_types.png)

![Civil: top 20 content words](Civil_Report/graphs/Civil_top_content_words.png)

![Civil: sentence length distribution](Civil_Report/graphs/Civil_sentence_length.png)


### 4.2 Criminal

| Measure | Value |
| :--- | :--- |
| Judgments | 50 |
| Overall word count | 67,607 |
| Sentences | 3,379 |
| Average words per sentence | 20.01 (median 16.0, longest 173) |
| Words per judgment | average 1,352 (min 333, max 5,246) |
| Vocabulary / TTR / RTTR | 6,641 / 0.0982 / 25.54 |
| Passive voice | 1,623 (24.01 per 1,000 words; agentless 88.4%, agentive 11.6%); reduced passives 190 |
| Nominalizations | 3,326 (49.20 per 1,000 words) |
| Total clauses | 5,635 (1.67 per sentence) |
| Independent / subordinate clauses | 3,987 / 343 |
| Embedded clauses | 1,305: relative 308, complement 322, non-finite 675 |

- **Parts of speech (% of words):** nouns 35.3%, prepositions 14.7%, verbs 16.0%, determiners/articles 11.7%, adjectives 7.0%, adverbs 3.2%, pronouns 3.0%, modal verbs 0.4%.
- **Top content words:** *plaintiff* (660), *accused* (436), *defendant* (423), *court* (347), *suit* (338), *case* (325), *evidence* (224), *dated* (208), *trial* (200), *peshawar* (199), *record* (196), *order* (194), *plaintiffs* (193), *statement* (183), *defendants* (178).
- **Top nominalizations:** *evidence* (222), *statement* (175), *application* (136), *judgment* (104), *agreement* (81), *prosecution* (69), *occurrence* (65), *proceedings* (61), *examination* (58), *statements* (57), *possession* (55), *arguments* (49).
- **Top subordinating conjunctions:** *as* (65), *while* (61), *if* (59), *where* (44), *when* (40), *before* (14), *unless* (12), *in case* (12).

![Criminal: parts of speech](Criminal_Report/graphs/Criminal_pos_distribution.png)

![Criminal: passive voice types](Criminal_Report/graphs/Criminal_passive_voice.png)

![Criminal: nominalization suffixes](Criminal_Report/graphs/Criminal_nominalization_suffixes.png)

![Criminal: clause types](Criminal_Report/graphs/Criminal_clause_types.png)

![Criminal: top 20 content words](Criminal_Report/graphs/Criminal_top_content_words.png)

![Criminal: sentence length distribution](Criminal_Report/graphs/Criminal_sentence_length.png)


### 4.3 Family

| Measure | Value |
| :--- | :--- |
| Judgments | 50 |
| Overall word count | 78,688 |
| Sentences | 3,625 |
| Average words per sentence | 21.71 (median 18.0, longest 198) |
| Words per judgment | average 1,574 (min 176, max 7,083) |
| Vocabulary / TTR / RTTR | 6,721 / 0.0854 / 23.96 |
| Passive voice | 1,778 (22.60 per 1,000 words; agentless 90.3%, agentive 9.7%); reduced passives 147 |
| Nominalizations | 3,859 (49.04 per 1,000 words) |
| Total clauses | 6,210 (1.71 per sentence) |
| Independent / subordinate clauses | 4,198 / 376 |
| Embedded clauses | 1,636: relative 309, complement 481, non-finite 846 |

- **Parts of speech (% of words):** nouns 38.2%, prepositions 15.8%, verbs 15.2%, determiners/articles 10.3%, adjectives 6.0%, adverbs 3.6%, pronouns 3.7%, modal verbs 0.3%.
- **Top content words:** *plaintiff* (1,893), *defendant* (1,263), *dower* (484), *marriage* (433), *suit* (377), *maintenance* (365), *gold* (363), *recovery* (362), *articles* (337), *evidence* (325), *entitled* (314), *dowry* (289), *house* (274), *per* (260), *whether* (242).
- **Top nominalizations:** *marriage* (400), *maintenance* (343), *evidence* (323), *ornaments* (206), *statement* (173), *allowance* (172), *dissolution* (122), *reconciliation* (69), *possession* (62), *discussion* (57), *proceedings* (48), *examination* (47).
- **Top subordinating conjunctions:** *as* (155), *while* (59), *if* (35), *when* (33), *where* (16), *since* (13), *in case* (11), *before* (8).

![Family: parts of speech](Family_Report/graphs/Family_pos_distribution.png)

![Family: passive voice types](Family_Report/graphs/Family_passive_voice.png)

![Family: nominalization suffixes](Family_Report/graphs/Family_nominalization_suffixes.png)

![Family: clause types](Family_Report/graphs/Family_clause_types.png)

![Family: top 20 content words](Family_Report/graphs/Family_top_content_words.png)

![Family: sentence length distribution](Family_Report/graphs/Family_sentence_length.png)


### 4.4 Peshawar High Court judgments

| Measure | Value |
| :--- | :--- |
| Judgments | 50 |
| Overall word count | 137,138 |
| Sentences | 5,496 |
| Average words per sentence | 24.95 (median 21.0, longest 267) |
| Words per judgment | average 2,743 (min 651, max 10,296) |
| Vocabulary / TTR / RTTR | 9,431 / 0.0688 / 25.47 |
| Passive voice | 3,298 (24.05 per 1,000 words; agentless 88.8%, agentive 11.2%); reduced passives 416 |
| Nominalizations | 7,664 (55.89 per 1,000 words) |
| Total clauses | 10,844 (1.97 per sentence) |
| Independent / subordinate clauses | 6,767 / 1,161 |
| Embedded clauses | 2,916: relative 516, complement 935, non-finite 1,465 |

- **Parts of speech (% of words):** nouns 30.4%, prepositions 15.1%, verbs 16.5%, determiners/articles 14.0%, adjectives 7.3%, adverbs 4.5%, pronouns 2.9%, modal verbs 1.0%.
- **Top content words:** *court* (1,196), *case* (713), *accused* (537), *evidence* (493), *learned* (473), *appellant* (449), *section* (445), *deceased* (444), *prosecution* (392), *trial* (377), *complainant* (334), *record* (329), *order* (323), *judgment* (314), *dated* (306).
- **Top nominalizations:** *evidence* (493), *prosecution* (385), *judgment* (312), *occurrence* (248), *statement* (156), *petition* (151), *application* (114), *jurisdiction* (112), *question* (107), *proceedings* (104), *possession* (89), *conviction* (83).
- **Top subordinating conjunctions:** *if* (193), *when* (175), *where* (171), *while* (150), *as* (144), *in case* (44), *though* (38), *although* (36).

![Peshawar High Court judgments: parts of speech](Peshawar_High_Court_judgments_Report/graphs/Peshawar_High_Court_judgments_pos_distribution.png)

![Peshawar High Court judgments: passive voice types](Peshawar_High_Court_judgments_Report/graphs/Peshawar_High_Court_judgments_passive_voice.png)

![Peshawar High Court judgments: nominalization suffixes](Peshawar_High_Court_judgments_Report/graphs/Peshawar_High_Court_judgments_nominalization_suffixes.png)

![Peshawar High Court judgments: clause types](Peshawar_High_Court_judgments_Report/graphs/Peshawar_High_Court_judgments_clause_types.png)

![Peshawar High Court judgments: top 20 content words](Peshawar_High_Court_judgments_Report/graphs/Peshawar_High_Court_judgments_top_content_words.png)

![Peshawar High Court judgments: sentence length distribution](Peshawar_High_Court_judgments_Report/graphs/Peshawar_High_Court_judgments_sentence_length.png)


## 5. Conclusion
This study measured the grammar of 200 court judgments (50 from each of four categories, 345,424 words). The main results are:

1. **Sentence length:** sentences have 21.82 words on average. They are longest in **Peshawar High Court judgments** and shortest in **Civil**.
2. **Parts of speech:** nouns (34.2%) and prepositions (15.2%) dominate, which points to a dense, information-heavy, formal register.
3. **Passive voice:** there are 23.27 passives per 1,000 words, and 89.2% of them leave out the doer. The rate is highest in **Peshawar High Court judgments**.
4. **Nominalization:** there are 50.91 nominalizations per 1,000 words, the highest rate being in **Peshawar High Court judgments**.
5. **Clauses:** sentences have 1.77 clauses on average. **Peshawar High Court judgments** has the most clauses per sentence and **Peshawar High Court judgments** the highest share of subordinate clauses.
6. **Embedded clauses:** there are 20.91 embedded clauses per 1,000 words. Non-finite (*to*-infinitive) clauses are 50.6% of them, complement clauses 30.6% and relative clauses 18.7%.


## 6. Files produced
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
