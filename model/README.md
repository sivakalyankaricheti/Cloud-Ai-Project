# Sentiment model and dataset

## Data source and licence

`reviews.csv` is a two-column (`review`, `sentiment`) transformation of the UCI Sentiment Labelled Sentences dataset. It contains 3,000 short sentences: 1,000 each from Amazon, IMDb, and Yelp. The original source has tab-separated sentence/score files; `prepare_dataset.py` performs the conversion. Dataset size is below 1 MB.

UCI lists the licence as Creative Commons Attribution 4.0 International (CC BY 4.0). Attribute it as: Kotzias, D. (2015). *Sentiment Labelled Sentences* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C57604. UCI reports the 3,000 observations and the three source domains at https://archive.ics.uci.edu/dataset/331/sentiment+labelled+sentences.

The source sentences were selected for clearly positive or negative connotation. The dataset is balanced and is not representative of the true proportion of positive and negative reviews in a production customer population.

## Rebuild

Use the included CSV for offline training:

```powershell
python model/train.py
```

To recreate `reviews.csv` from the official ZIP archive:

```powershell
python model/prepare_dataset.py --archive path\to\sentiment-labelled-sentences.zip
```

Without `--archive`, the script downloads the official UCI archive. It writes the `review,sentiment` CSV and maps UCI score `1` to `positive` and `0` to `negative`.

## Training method and results

The split is stratified, 80/20, and uses seed 42. A scikit-learn Pipeline fits TF-IDF (maximum 10,000 features, unigrams and bigrams, English stop words) and Logistic Regression (maximum 1,000 iterations). The comparison model is `DummyClassifier(strategy="most_frequent")`. Metrics are accuracy, positive-class precision, positive-class recall, positive-class F1, and ROC AUC. The full run details and artifact size are in `metrics.json`.

Reproducibility requires the exact pinned versions in `requirements.txt`. Keep the model artifact below 100 MB. CPU latency should be measured on the deployment environment before reporting it as a guaranteed sub-second figure.
