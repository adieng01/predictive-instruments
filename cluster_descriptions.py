"""Cluster the collection's descriptions with the INFO 202 bag-of-words + K-means
pipeline (Clustering_BoW_Final.ipynb), and print/save the result.

Same settings as the notebook: CountVectorizer(stop_words="english", min_df=2),
rows L2-normalized, KMeans(n_clusters=10, random_state=0).

Usage:  python3 cluster_descriptions.py browser.tsv [index.html]
Passing index.html rewrites the site's embedded cluster data in place.
"""
import json, re, sys
from math import sqrt
import numpy as np
from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.preprocessing import normalize

NUM_CLUSTERS = 10

def read_tech_data(filename):
    data = []
    with open(filename, encoding="utf-8") as file:
        header = file.readline().rstrip("\r\n").split("\t")
        name_col, desc_col = header.index("item"), header.index("description")
        for line in file:
            cols = line.rstrip("\r\n").split("\t")
            if len(cols) > desc_col:
                data.append((cols[name_col], cols[desc_col]))
    return data

def cosine_similarity(one, two):
    norm = sqrt(np.dot(one, one)) * sqrt(np.dot(two, two))
    return 0 if norm == 0 else np.dot(one, two) / norm

def cluster(data, num_clusters=NUM_CLUSTERS):
    vectorizer = CountVectorizer(stop_words="english", min_df=2)
    X = normalize(vectorizer.fit_transform([doc for _, doc in data])).toarray()
    vocab = vectorizer.get_feature_names_out()
    kmeans = KMeans(n_clusters=num_clusters, random_state=0).fit(X)
    out = []
    for label in range(num_clusters):
        center = kmeans.cluster_centers_[label]
        members = [i for i, l in enumerate(kmeans.labels_) if l == label]
        sims = sorted(((cosine_similarity(center, X[i]), i) for i in members), reverse=True)
        out.append({
            "id": label,
            "words": [vocab[i] for i in np.argsort(center)[::-1][:10]],
            "closest": [data[i][0] for _, i in sims[:5]],
            "members": [data[i][0] for _, i in sims],   # closest to the center first
        })
    return out

if __name__ == "__main__":
    data = read_tech_data(sys.argv[1])
    clusters = cluster(data)
    for c in clusters:
        print(f"Cluster {c['id']} ({len(c['members'])}): {' '.join(c['words'])}")
        print("   closest:", " | ".join(c["closest"]))
    if len(sys.argv) > 2:
        page = open(sys.argv[2], encoding="utf-8").read()
        blob = json.dumps({"method": "Bag of words (stop words removed, min_df=2) + K-means, k=10, random_state=0",
                           "clusters": clusters}, ensure_ascii=False)
        new, n = re.subn(r'(<script type="application/json" id="cluster-data">)(.*?)(</script>)',
                         lambda m: m.group(1) + blob + m.group(3), page, flags=re.S)
        if n != 1: sys.exit("Couldn't find the cluster-data block in " + sys.argv[2])
        open(sys.argv[2], "w", encoding="utf-8").write(new)
        print("Updated", sys.argv[2])
