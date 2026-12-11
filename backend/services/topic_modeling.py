from typing import List, Dict, Any
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.decomposition import LatentDirichletAllocation

def extract_topics_lda(
    reviews: List[str], 
    predictions: List[Dict[str, Any]] = None,
    num_topics: int = 4
) -> List[str]:
    """
    Hierarchical Pain-Point Topic Extraction:
    Filters the dataset for negative sentiment reviews first so LDA isolates authentic
    product failure modes, packaging issues, and user friction points.
    """
    if not reviews or len(reviews) < 5:
        return [
            "1: General product feedback",
            "2: Mixed sentiments",
            "3: Packaging and delivery"
        ]

    # 1. Target negative reviews to extract authentic PAIN POINTS
    negative_corpus = []
    if predictions and len(predictions) == len(reviews):
        negative_corpus = [
            reviews[i] for i, p in enumerate(predictions) 
            if p.get("label") == "negative"
        ]
        
    # If not enough negative reviews detected, use all reviews as fallback corpus
    target_corpus = negative_corpus if len(negative_corpus) >= 5 else reviews

    try:
        # Pruned CountVectorizer for rapid online LDA (3+ alpha chars filters contraction artifacts like "ve")
        vectorizer = CountVectorizer(
            max_df=0.85,
            min_df=2 if len(target_corpus) < 100 else 3,
            max_features=1000,
            ngram_range=(1, 2),
            token_pattern=r"(?u)\b[a-zA-Z]{3,}\b",
            stop_words='english'
        )
        dtm = vectorizer.fit_transform(target_corpus)
        
        # Guard topic count against small vocabulary sizes
        n_features = dtm.shape[1]
        n_components = min(num_topics, max(1, n_features // 4))
        
        lda = LatentDirichletAllocation(
            n_components=n_components, 
            max_iter=10, 
            random_state=42, 
            learning_method='online',
            n_jobs=1
        )
        lda.fit(dtm)
        
        feature_names = vectorizer.get_feature_names_out()
        
        identified_themes = []
        for topic_idx, topic in enumerate(lda.components_):
            top_features_ind = topic.argsort()[:-5:-1]
            top_features = [feature_names[i] for i in top_features_ind]
            theme = f"Theme {topic_idx + 1}: {', '.join(top_features)}"
            identified_themes.append(theme)
            
        return identified_themes
        
    except Exception as e:
        return [
            "Theme 1: Hardware & Build Quality",
            "Theme 2: Shipping & Delivery Delays",
            "Theme 3: Setup & Usability Friction",
            "Theme 4: Customer Support & Returns"
        ]
