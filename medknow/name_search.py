"""Model 1: find a medicine name even when it is misspelled. Explained in notebooks/01_name_search.ipynb."""
from rapidfuzz.distance import DamerauLevenshtein
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel

from medknow.text_tools import clean_name


class NameSearch:
    def __init__(self, names, our_names):
        self.names = names
        self.our_names = set(our_names)
        self.vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4))
        self.name_vectors = self.vectorizer.fit_transform(names)

    def search(self, text, how_many=3):
        """The closest names, best first, each with a score from 0 to 1 (1 = exactly the same)."""
        text = clean_name(text)
        if not text:
            return []
        # Step 1: TF-IDF finds 100 possible names. We always add our own medicines too.
        scores = linear_kernel(self.vectorizer.transform([text]), self.name_vectors)[0]
        best = [i for i in scores.argsort()[::-1][:100] if scores[i] > 0]
        candidates = list(dict.fromkeys([self.names[i] for i in best] + sorted(self.our_names)))
        # Step 2: edit distance sorts them. If two names tie, the one on our own list comes first.
        candidates.sort(key=lambda name: (DamerauLevenshtein.distance(text, name), name not in self.our_names))
        return [(name, DamerauLevenshtein.normalized_similarity(text, name)) for name in candidates[:how_many]]
