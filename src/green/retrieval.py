"""Find the passages that answer a question: keywords, meaning, or both combined."""
import re

import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.preprocessing import normalize

TOKEN = r"(?u)[a-z]+(?=\d{2,4}\b)|\d+(?:\.\d+)?|[a-z]+"  # splits "FY19" into "fy" and "19"


def simplify(text):
    return re.sub(r"per ?cent", "%", text.lower())


class Retriever:
    def __init__(self, passages, dims=128, k1=1.2, b=0.75):
        self.passages = passages
        texts = [p.text for p in passages]
        self.counter = CountVectorizer(preprocessor=simplify, token_pattern=TOKEN, stop_words="english")
        tf = self.counter.fit_transform(texts).tocoo()
        n = len(texts)
        length = np.bincount(tf.row, tf.data, minlength=n)
        df = np.bincount(tf.col, minlength=tf.shape[1])
        idf = np.log(1 + (n - df + 0.5) / (df + 0.5))
        tf.data = idf[tf.col] * tf.data * (k1 + 1) / (tf.data + k1 * (1 - b + b * length[tf.row] / length.mean()))
        self.bm25 = tf.tocsr()
        # Latent semantic analysis: words used in the same passages get similar vectors.
        self.tfidf = TfidfVectorizer(preprocessor=simplify, token_pattern=TOKEN, stop_words="english", sublinear_tf=True)
        x = self.tfidf.fit_transform(texts)
        self.svd = TruncatedSVD(min(dims, min(x.shape) - 1), random_state=0)
        self.vectors = normalize(self.svd.fit_transform(x))

    def search(self, question, company=None, k=5, mode="keyword"):
        keyword = np.asarray((self.bm25 @ (self.counter.transform([question]) > 0).astype(float).T).todense()).ravel()
        meaning = self.vectors @ normalize(self.svd.transform(self.tfidf.transform([question])))[0]
        if mode == "keyword":
            score = keyword
        elif mode == "meaning":
            score = meaning
        else:
            score = sum(1 / (60 + np.argsort(np.argsort(-s, kind="stable"))) for s in (keyword, meaning))
        allowed = np.array([company is None or p.company == company for p in self.passages])
        order = np.argsort(-np.where(allowed, score, -np.inf), kind="stable")[:k]
        return [(self.passages[i], float(score[i])) for i in order if allowed[i]]
